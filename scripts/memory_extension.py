"""personal-work-agent が、記憶の部分（one-memory と同系統の共有スクリプト）へ足す、このプラグインだけの機能。

このファイルは、このプラグインだけのもの（単体の one-memory には無い）。ここは、共有スクリプトが memory_hooks 経由で読む差し込み口を、
このプラグインの分だけ埋める。契約は docs/extension.md。足すのは次の7つ。
1. 専用スキルの写し（記憶フォルダの skills/ を PC の個人用スキルの置き場へ）: NAMES の「スキルフォルダ」・FOLDER_KEYS・context_sections・starter_folders・doctor_items
2. タスク管理ファイル（tasks.md）: NAMES の「タスク管理ファイル」・ROOT_FILE_KEYS・KEY_HEADINGS・starter_text（目次の行・設定の節）・starter_files（空の一覧を無いときだけ作る）
3. 接続先（services: チャット・メール・予定）: add_arguments・prepare_setup（setup.py --chat/--mail/--calendar）。実体は agent_services.py
4. AI利用の分類: 設定の節は旧い見出し「AI利用の分類」も読む（usage_categories の互換）。実体は ai_usage_count.py
5. 日記の不満・訂正の印: 追記の道具には足さず、行の頭に「[不満] 」「[訂正] 」を付けた文を渡す（手順書 agent-core）
6. 業務フォルダ（business_root）: 設定の paths.business_root があれば、それを案件の想起（recall_project）にも使う
7. フックの部品（hook_components）: セッション開始の案件の手順文（データの区切りの外）。入口は one-memory の hook.py
8. 業務ルール（business-rules.md）: NAMES の「業務ルール」・ROOT_FILE_KEYS・rules_sections（セッション開始の文脈へ。データの区切りの外）・replaced_headings（旧い設定の節の要点を、ファイルがあれば入れない）・
   starter_text（設定の表の行）・starter_files（新しい記憶フォルダだけ。既存の記憶フォルダは移行の段 0005-business-rules）。実体は business_rules.py。道具を使う直前の点検は business_guard.py

この module は import 時に標準ライブラリの re 以外を読み込まない（他の module と循環しないよう、必要なものは関数の中で import する）。
"""
import re

# 設定ファイルの「起点ファイルの実名」の表に足す行（役割名: (キー, 既定名)）
NAMES = {
    'タスク管理ファイル': ('tasks', 'tasks.md'),
    'スキルフォルダ': ('skills', 'skills'),
    '業務ルール': ('business_rules', 'business-rules.md'),
}
FOLDER_KEYS = ('skills',)        # 専用スキルの手順書は、記憶ではないので索引に入れない
ROOT_FILE_KEYS = ('tasks', 'business_rules')      # 直下に置いてよい（余計なファイルにしない）
# セッション開始の文脈に入れる設定の節
KEY_HEADINGS = ('タスク管理ファイルの例外', '予定', 'メールの権限')   # 業務ルールのファイルが無いときの代わり（replaced_headings）
BUSINESS_CAP = 2500          # セッション開始へ入れる業務ルールの文字数の上限
BUSINESS_CAP_CODEX = 1500    # Codex は文脈全体を短く切るので、業務ルールも短く
BUSINESS_MIN_CODEX = 700     # 約束や確認を足しても、業務ルールはこれより短くしない
VAULT_FOLDER_NAME = 'Agent Memory'   # 新しく作るときの既定。旧い PersonalAgent が同じ場所にあれば、setup が使う（名前は変えない）

CONNECTOR_SKILLS_NOTE = ('あなた専用のスキルは、記憶フォルダの skills/ フォルダの一覧をコネクタで読み、話題に合うものの SKILL.md を開いて使う'
                         '（PC には写せない）。')

TAG_NOTE = '     不満・訂正は（分類）の後ろに [不満]・[訂正] を付ける'


def additional_rules(names=None):
    """このプラグインの追加の約束（記憶の書く規則に足す短い注意）。詳しくは skills/agent-core。"""
    names = names or {}
    return ('[追加の約束（%s）] 利用者のタスク管理ファイル（%s）は勝手に書き換えない（例外は業務ルール（%s）の「タスク管理ファイル」の例外だけ。無いときは設定の「タスク管理ファイルの例外」）。'
            '利用者が不満を言った・訂正した・やり直しを頼んだときは、日記のログの行の（分類）の後ろに [不満] か [訂正] を付ける'
            '（追記の道具には、文の頭に付けて渡す。夜の拾い直しでも同じ）。専用スキルは記憶フォルダの %s/ に置く。詳しくは agent-core'
            % (plugin_name(), names.get('tasks', 'tasks.md'), names.get('business_rules', 'business-rules.md'), names.get('skills', 'skills')))


def plugin_name():
    import plugin_identity
    return plugin_identity.name()


def context_sections(vault, names, host, side_effects):
    """データの区切りの中に足す文章: 専用スキルの一覧（と、写したもの）。約束と確認の依頼は rules_sections（区切りの外）。
    コネクタ経由（vault が None）は区切りが無いので、追加の約束と読み方を返す。"""
    if vault is None:
        return [additional_rules(), CONNECTOR_SKILLS_NOTE]
    import work_skills
    text = work_skills.skills_summary(vault, names, sync=side_effects, host=host)
    return [text] if text else []


CLOUD_LINE = re.compile(r'^\s*[-*]\s*定期実行の場所\s*[:：]\s*クラウド', re.M)
BACKFILL_EVERY = 2 * 60 * 60   # 拾い残しを確かめる間隔（秒）。依頼のたびには調べない
BACKFILL_WAIT = 1.5            # 調べる時間の上限（秒）。超えたら今回は黙る（先回りの記憶を止めない）


def backfill_note(vault, session_id='', now=None):
    """定期実行がクラウドのとき、記憶整理はこのPCの会話ログを読めない。日記に無い会話があれば、拾い直しを頼む文を返す。
    いまの会話は数えない。確かめるのは BACKFILL_EVERY に1回。どの失敗でも空。"""
    try:
        import json
        import time
        import diary_backfill
        import vault_names
        import work_config
        if not CLOUD_LINE.search(vault_names.read_settings(vault)[1] or ''):
            return ''
        now = time.time() if now is None else now
        stamp = work_config.config_path().parent / 'backfill-check.json'
        try:
            checked = float(json.loads(stamp.read_text(encoding='utf-8'))['checked'])
        except (OSError, ValueError, KeyError, TypeError):
            checked = 0.0
        if 0 <= now - checked < BACKFILL_EVERY:
            return ''
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps({'checked': now}), encoding='utf-8')
        report = diary_backfill.build_since_last_run(vault=str(vault))
        pending = [s for day in report.get('days', []) for s in day.get('sessions', []) if s.get('session_id') != session_id]
        if not pending:
            return ''
        return ('[拾い直し] このPCの会話のうち、日記に無いものが%d件ある（定期実行がクラウドなので、夜の記憶整理は読めない）。'
                'いまの依頼に答えたあと、dreaming の手順の「書き忘れの拾い直し」だけを行う（diary_backfill.py --since-last-run で出た帯を'
                'いまの会話を除いて日記へ足し、--mark-done）。足した行が前の週次活動レポートの期間に入るときは、ai-usage の手順でその週を作り直す' % len(pending))
    except Exception:
        return ''


def _backfill_prompt(ctx):
    """依頼ごとの部品。調べが長引いたら、今回は何も返さない。"""
    if not ctx.valid:
        return None
    import threading
    import memory_boot
    holder = {}

    def work():
        state, vault = memory_boot.setup_state()
        if state == 'ready' and vault is not None:
            session = ctx.payload.get('session_id') if isinstance(ctx.payload, dict) else ''
            holder['text'] = backfill_note(vault, str(session or ''))
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(BACKFILL_WAIT)
    return holder.get('text') or None


def rules_sections(vault, names, host):
    """規則の側（データの区切りの外）へ足す文章。追加の約束、専用スキルを写してよいかの確認（まだ答えていないときだけ。スキルの名前は
    データなので、ここには載せない）、業務ルール（business-rules.md。利用者本人のファイルで、エージェントは書き換えない）。"""
    import business_rules
    import vault_settings
    import work_skills
    found = [additional_rules(names)]
    question = work_skills.trust_question(vault, names, host)
    if question:
        found.append(question)
    # Codex は文脈全体が短いので、区切りの外に足した約束と確認の分だけ、業務ルールを短くする（記憶のデータの枠を減らさない）
    cap = max(BUSINESS_CAP_CODEX - sum(len(s) for s in found), BUSINESS_MIN_CODEX) if host == 'codex' else BUSINESS_CAP
    text = business_rules.injection(vault, names, cap=cap, plugin=plugin_name())
    if text:
        banned = vault_settings.load(vault)['banned']   # 禁止語は、ここでも伏せる
        found.append(vault_settings.mask(text, banned) if banned else text)
    return found


def replaced_headings(vault):
    """設定ファイルの節のうち、業務ルールのファイルがあるとき、要点を文脈へ入れない見出し（旧い設定の節は、ファイルが無いときの代わり）。"""
    import business_rules
    try:
        return KEY_HEADINGS + ('取り消せない操作',) if business_rules.path(vault) is not None else ()
    except Exception:
        return ()


def doctor_items(host):
    import doctor
    import work_skills
    label = 'あなた専用のスキル（記憶フォルダの skills/）'
    mode, vault, _ = doctor.vault_dir()
    if mode != 'local' or not vault.is_dir():
        return [doctor.item('skills', label, True, '記憶フォルダをこのPCで開けないため、ここでは確認しない', required=False)]
    skills = work_skills.vault_skills(vault)
    if not skills:
        return [doctor.item('skills', label, True, 'まだありません', required=False)]
    core = work_skills.core_skill_names()
    target = work_skills.skills_target(host)
    synced = [s['dir'] for s in skills if (target / s['dir'] / work_skills.SKILL_MARKER).is_file()]
    waiting = [s['dir'] for s in skills if s['dir'] not in synced and s['dir'] not in core]
    detail = '%d 件（PC に写し済み %d 件）' % (len(skills), len(synced))
    state = work_skills.trust_state(vault, target=target)
    if state == work_skills.UNDECIDED:
        detail += '。この記憶フォルダのスキルを信頼するか、まだ答えていない（次の会話の開始時に尋ねる。答えるまで写さない）'
    elif state == work_skills.DECLINED:
        detail += '。この記憶フォルダのスキルは「信頼しない」と答えてあるため、写さない'
    elif waiting:
        detail += '。次の会話の開始時に写される: ' + '・'.join(waiting)
    return [doctor.item('skills', label, True, detail, required=False)]


# ---- 業務フォルダ ------------------------------------------------------------------

def business_root(vault, names):
    """設定の paths.business_root（書いてあり、既定の work と違うとき）。無ければ None（one-memory の既定の決め方に任せる）。"""
    import work_config
    value = (work_config.load().get('paths') or {}).get('business_root')
    if not isinstance(value, str) or not value.strip() or value == 'work':
        return None
    return value.strip().replace('\\', '/').rstrip('/') or None


# ---- フックの部品（one-memory の scripts/hook.py が呼ぶ） --------------------------------

def project_rules_text():
    """案件の手順文。初回設定が済んでいない・WORK_AGENT_MEMORY_BOOT=0・コネクタ経由のときは None。"""
    import os
    import memory_boot
    import recall_project
    if os.environ.get('WORK_AGENT_MEMORY_BOOT', '').strip() == '0':
        return None
    state, vault = memory_boot.setup_state()
    if state != 'ready' or vault is None:
        return None
    if not recall_project.has_projects(vault):   # 案件が1つも無いなら、案件の手順文は要らない（毎回の文脈を軽く）
        return None
    return recall_project.project_rules()


def _project_rules(ctx):
    """セッション開始の案件の手順文。記憶の要点の前（データの区切りの外）に付ける。初回設定が済んでいない・WORK_AGENT_MEMORY_BOOT=0 のときは付けない。"""
    if not ctx.valid:
        return None
    return project_rules_text()


def _conductor(ctx):
    """指揮の短い文（rules/AGENTS.md から）。Claude Code・Codex はプラグインの CLAUDE.md・AGENTS.md を読まないので、ここで渡す。手での読み込み（--print）には付けない。"""
    if not ctx.valid or ctx.fmt == 'print':
        return None
    import conductor
    return conductor.hook_text(ctx.host) or None


CONDUCTOR_HOSTS = ('claude-code', 'codex')   # Antigravity・Cursor は rules/ のファイルを自分で読むので、フックでは渡さない（二重にしない）


def hook_components(event, host):
    if event == 'session-start':
        found = [{'name': 'project_rules', 'where': 'first', 'run': _project_rules}]
        if host in CONDUCTOR_HOSTS:   # 案件の手順文の次（案件の手順文が先頭、という既存の約束を保つ）
            found.append({'name': 'conductor', 'where': 'first', 'run': _conductor})
        return found
    if event == 'prompt':
        return [{'name': 'backfill', 'run': _backfill_prompt}]
    return []


# ---- setup.py: 接続先（チャット・メール・予定） ------------------------------------

def add_arguments(parser):
    import agent_services
    for kind in ('chat', 'mail', 'calendar'):
        parser.add_argument('--' + kind, metavar='名前', help='%sの接続先を設定の services に書く（%s。複数はカンマ区切り）'
                            % (agent_services.SERVICE_KINDS_JA[kind], ' / '.join(agent_services.SERVICE_CHOICES[kind])))


def parse_services(chat=None, mail=None, calendar=None):
    """--chat・--mail・--calendar の値を {種類: [名前, …]} にする（指定した種類だけ）。選べない名前は SetupError。"""
    import agent_services
    import setup
    result = {}
    for kind, value in (('chat', chat), ('mail', mail), ('calendar', calendar)):
        if value is None:
            continue
        names = [n.strip().lower().replace('_', '-').replace(' ', '-') for n in value.split(',') if n.strip()]
        for name in names:
            if name not in agent_services.SERVICE_CHOICES[kind]:
                raise setup.SetupError('%s の接続先には %s のどれかを指定してください（指定値: %s）'
                                       % (agent_services.SERVICE_KINDS_JA[kind], '・'.join(agent_services.SERVICE_CHOICES[kind]), name))
        result[kind] = list(dict.fromkeys(names))
    return result


def write_services(path, services):
    """設定ファイルの services に、指定した種類だけを書く（ほかの項目・種類は変えない）。結果の文字列を返す。"""
    import json
    import agent_services
    import setup
    if not services:
        return None
    data = setup.read_config(path)
    if data is None:
        data = json.loads(setup.EXAMPLE_CONFIG.read_text(encoding='utf-8'))
        data.pop('vault', None)
    current = data.get('services') if isinstance(data.get('services'), dict) else {}
    for kind, names in services.items():
        current[kind] = names[0] if len(names) == 1 else (names if names else '')
    data['services'] = current
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return '接続先を書きました: ' + '・'.join('%s=%s' % (agent_services.SERVICE_KINDS_JA[k], '、'.join(v) or '未設定') for k, v in services.items())


def prepare_setup(args):
    """引数を検査し、設定ファイルを書いたあとに呼ぶ関数（config_file, out）を返す。"""
    services = parse_services(getattr(args, 'chat', None), getattr(args, 'mail', None), getattr(args, 'calendar', None))

    def after(config_file, out):
        import agent_services
        if services:
            out(write_services(config_file, services))
        elif not any(agent_services.services().values()):
            out('チャット・メール・予定の接続先は未設定です（使うときに選べます。例: --chat google-chat --mail gmail --calendar google-calendar）。')
    return after


# ---- setup.py: 雛形 ------------------------------------------------------------

def starter_folders(names):
    """作るフォルダ [(実名, 雛形のフォルダ名)]。専用スキルの置き場と、案件のフォルダの置き場（<業務フォルダ>/projects/。案件ごとの context.md・rules.md は project_folder.py が作る）。"""
    import vault_names
    found = [(names.get('skills', 'skills'), 'skills')]
    try:
        found.append(('%s/projects' % vault_names.business_folder(None, names), 'projects'))
    except Exception:
        pass
    return found


def starter_files(names):
    """直下に、無いときだけ作るファイル [(実名, 本文)]。空のタスク一覧（task-memory:v1 の形式）と、新しい記憶フォルダの業務ルール。既にあるファイルは、共有の側が上書きしない。"""
    import agent_paths
    import task_memory
    import work_config
    found = starter_files_new(names)
    explicit = (work_config.load().get('paths') or {}).get('task_list')
    if isinstance(explicit, str) and explicit.strip() and explicit != agent_paths.DEFAULT_PATHS['task_list']:
        return found   # 設定の paths.task_list で別の置き場を決めている人には、タスク一覧はこちらでは作らない
    return [(names.get('tasks', 'tasks.md'), task_memory.EMPTY_TEXT)] + found


def starter_files_new(names):
    """新しい記憶フォルダ（設定ファイルがまだ無い）にだけ作るファイル。業務ルールの雛形。
    すでに設定ファイルがある記憶フォルダには、ここでは作らない（旧い設定の4つの節を引き継ぐ、移行の段 0005-business-rules が作る）。"""
    if names.get('settings_file') is not None:
        return []
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / 'templates' / 'business-rules.md').read_bytes().decode('utf-8')
    return [(names.get('business_rules', 'business-rules.md'), text)]


def _after_line(text, prefix, new_lines):
    """prefix（文字列、または候補のタプル）で始まる最初の行の次に new_lines を入れる（見つからなければそのまま）。"""
    lines = text.split('\n')
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            return '\n'.join(lines[:index + 1] + list(new_lines) + lines[index + 1:])
    return text


def starter_text(template_name, text, names):
    """記憶の雛形に、このプラグインの分を足す（記憶の部分の雛形は、そのままの写し）。"""
    tasks, skills = names.get('tasks', 'tasks.md'), names.get('skills', 'skills')
    if template_name == 'index.md':
        text = _after_line(text, '| review-notes.md |', ['| %s | 利用者のタスク（エージェントは書き換えない。例外は許可された範囲だけ） |' % tasks])
        text = _after_line(text, '| archive/ |', ['| %s/ | あなた専用のスキル（1フォルダ1スキル）。一覧は README |' % skills])
        text = _after_line(text, '| %s |' % tasks, ['| %s | 業務ルール（利用者のもの。エージェントは書き換えない。点検が読む） |' % names.get('business_rules', 'business-rules.md')])
    elif template_name == 'settings.md':
        text = _after_line(text, '| アーカイブフォルダ |', ['| タスク管理ファイル | %s |' % tasks, '| スキルフォルダ | %s/ |' % skills,
                                                  '| 業務ルール | %s |' % names.get('business_rules', 'business-rules.md')])
        text = _after_line(text, '- （例）除外:', ['- （例）数えない: 家事（足した分類のうち、仕事・学びでないもの）',
                                              '', '足した分類は、仕事・学びとして数える。数えるのは仕事と学びだけで、仕事・学びでない活動は図に入れない。'])
        text = _after_line(text, ('- 記憶整理：', '- 夜間の整理：'), ['- 受け取るもの：（例）記憶整理・今日の予定（ほかに、週次活動レポート。「なし」でもよい）',
                                              '- 朝の時刻：（例）平日 8:30'])
        from pathlib import Path
        extra = (Path(__file__).resolve().parent.parent / 'templates' / 'settings-work.md').read_bytes().decode('utf-8')
        text = text.rstrip('\n') + '\n\n' + extra
    elif template_name == 'diary.md':
        text = text.replace('（設定で足した分類も可）\n', '（設定で足した分類も可）。週次のAI利用の図は、この行だけから数える\n' + TAG_NOTE + '\n', 1)
    return text
