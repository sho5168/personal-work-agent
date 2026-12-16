"""リポジトリ全体の点検（標準ライブラリだけ）。

    python -m unittest discover -s tests          # unittest
    python -m pytest tests                        # pytest でも動く
"""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))


def tracked_files():
    """git の管理下のファイル。git が使えないときは、フォルダを歩いて集める。"""
    try:
        out = subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-files'], cwd=str(ROOT), check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode('utf-8')
        files = [ROOT / line for line in out.splitlines() if line]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    skip = {'.git', '__pycache__', '.pytest_cache'}
    return [p for p in ROOT.rglob('*') if p.is_file() and not skip.intersection(p.relative_to(ROOT).parts)]


def python_files():
    return sorted(set(SCRIPTS.glob('*.py')) | set(ROOT.glob('skills/*/scripts/*.py')))


def work_settings():
    """新しい記憶フォルダに写される設定ファイルの本文（記憶の雛形に、このプラグインの節を足したもの）。"""
    import setup
    return setup._read_template('settings.md')


def run_script(args, stdin='', env_extra=None, remove=()):
    env = dict(os.environ)
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    for key in remove:
        env.pop(key, None)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, '-X', 'utf8'] + [str(a) for a in args], input=stdin.encode('utf-8'),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)


class Python39Syntax(unittest.TestCase):
    def test_every_script_parses_as_python39(self):
        files = python_files()
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=path.name):
                source = path.read_text(encoding='utf-8')
                ast.parse(source, filename=str(path), feature_version=(3, 9))


class Hooks(unittest.TestCase):
    def test_output_format_emits_hook_json_on_session_start(self):
        result = run_script([SCRIPTS / 'output_format.py'], json.dumps({'hook_event_name': 'SessionStart'}))
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout.decode('utf-8'))
        inner = data['hookSpecificOutput']
        self.assertEqual(inner['hookEventName'], 'SessionStart')
        self.assertIn('結論', inner['additionalContext'])

    def test_output_format_is_silent_for_other_events_and_garbage(self):
        for stdin in (json.dumps({'hook_event_name': 'Stop'}), json.dumps({}), '', 'not json', '[1, 2]'):
            with self.subTest(stdin=stdin):
                result = run_script([SCRIPTS / 'output_format.py'], stdin)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b'')

    def test_hooks_do_not_need_a_vault(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {'WORK_AGENT_CONFIG': str(Path(folder) / 'none.json')}
            result = run_script([SCRIPTS / 'output_format.py'], json.dumps({'hook_event_name': 'SessionStart'}), env,
                                remove=('WORK_AGENT_VAULT',))
            self.assertEqual(result.returncode, 0)
            self.assertTrue(result.stdout)


class VaultNotConfigured(unittest.TestCase):
    def setUp(self):
        import work_config
        self.work_config = work_config
        self.folder = tempfile.TemporaryDirectory()
        self.saved = {k: os.environ.get(k) for k in ('WORK_AGENT_CONFIG', 'WORK_AGENT_VAULT')}
        os.environ['WORK_AGENT_CONFIG'] = str(Path(self.folder.name) / 'config.json')
        os.environ.pop('WORK_AGENT_VAULT', None)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.folder.cleanup()

    def test_error_when_nothing_is_configured(self):
        with self.assertRaises(self.work_config.VaultNotConfigured) as caught:
            self.work_config.vault_path()
        message = str(caught.exception)
        self.assertIn('setup.py', message)
        self.assertIn('初回設定', message)

    def test_blank_values_do_not_count(self):
        Path(os.environ['WORK_AGENT_CONFIG']).write_text(json.dumps({'vault': '  '}), encoding='utf-8')
        os.environ['WORK_AGENT_VAULT'] = ' '
        with self.assertRaises(self.work_config.VaultNotConfigured):
            self.work_config.vault_path()

    def test_env_and_config_are_used(self):
        Path(os.environ['WORK_AGENT_CONFIG']).write_text(json.dumps({'vault': '/from/config'}), encoding='utf-8')
        self.assertEqual(self.work_config.vault_path(), Path('/from/config'))
        os.environ['WORK_AGENT_VAULT'] = '/from/env'
        self.assertEqual(self.work_config.vault_path(), Path('/from/env'))

    def test_modules_import_without_a_vault_and_stop_with_guidance_on_use(self):
        env = {'WORK_AGENT_CONFIG': str(Path(self.folder.name) / 'none.json')}
        code = 'import task_memory, task_board, memory_quality, work_records'
        # -c は scripts/ をパスに持たないので、PYTHONPATH で渡す
        env['PYTHONPATH'] = str(SCRIPTS)
        result = run_script(['-c', code], env_extra=env, remove=('WORK_AGENT_VAULT',))
        self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', 'replace'))
        result = run_script([SCRIPTS / 'memory_quality.py', 'search', 'x'], env_extra=env, remove=('WORK_AGENT_VAULT',))
        self.assertEqual(result.returncode, 2)
        self.assertIn('setup.py', result.stderr.decode('utf-8'))
        self.assertNotIn('Traceback', result.stderr.decode('utf-8'))


class SelfTests(unittest.TestCase):
    def check(self, *args):
        result = run_script(list(args))
        self.assertEqual(result.returncode, 0, (result.stdout + result.stderr).decode('utf-8', 'replace'))
        return result.stdout.decode('utf-8')

    def test_setup_self_test(self):
        self.assertIn('ok', self.check(SCRIPTS / 'setup.py', 'self-test'))

    def test_file_lock_self_test(self):
        self.assertIn('passed', self.check(SCRIPTS / 'file_lock.py'))


FRONT = re.compile(r'\A---\r?\n(.*?)\r?\n---\r?\n', re.S)


def front_matter(path):
    match = FRONT.match(path.read_text(encoding='utf-8'))
    if not match:
        return None
    fields = {}
    for line in match.group(1).splitlines():
        if ':' in line and not line.startswith((' ', '\t')):
            key, value = line.split(':', 1)
            fields[key.strip()] = value.strip()
    return fields


class Skills(unittest.TestCase):
    def test_every_skill_has_name_and_description(self):
        skills = sorted(ROOT.glob('skills/*/SKILL.md'))
        self.assertTrue(skills)
        for path in skills:
            with self.subTest(skill=path.parent.name):
                fields = front_matter(path)
                self.assertIsNotNone(fields, '先頭の --- で囲んだ front matter がありません')
                self.assertEqual(fields.get('name', '').strip('"\''), path.parent.name)
                self.assertTrue(fields.get('description', '').strip('"\''), 'description がありません')

    def test_skills_follow_agent_skills_spec(self):
        """Agent Skills 仕様（agentskills.io）の上限。skills.sh など他のエージェントの取り込みで必要。"""
        for path in sorted(ROOT.glob('skills/*/SKILL.md')):
            with self.subTest(skill=path.parent.name):
                fields = front_matter(path)
                name = fields.get('name', '').strip('"\'')
                description = fields.get('description', '').strip('"\'')
                self.assertRegex(name, r'^[a-z0-9]+(-[a-z0-9]+)*$')
                self.assertLessEqual(len(name), 64)
                self.assertEqual(name, path.parent.name)
                self.assertTrue(description)
                self.assertLessEqual(len(description), 1024)
                raw = fields.get('description', '')
                if not raw.startswith(('"', "'")):
                    # 「: 」や「 #」を引用符なしで書くと、厳密な YAML では読めずスキルが飛ばされる
                    self.assertNotIn(': ', raw)
                    self.assertNotIn(' #', raw)

    def test_gemini_cli_extension_removed(self):
        for name in ('gemini-extension.json', 'GEMINI.md'):
            self.assertFalse((ROOT / name).exists())


LINK = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)\)')


class SelfImprovementSkill(unittest.TestCase):
    def test_weekly_skill_exists_and_names_the_review_notes_format(self):
        path = ROOT / 'skills' / 'self-improvement' / 'SKILL.md'
        self.assertTrue(path.is_file())
        text = path.read_text(encoding='utf-8')
        head = text.split('\n---', 1)[0]
        self.assertIn('name: self-improvement', head)
        self.assertIn('週次', head)
        self.assertIn('[提案] 自己改善:', head)
        self.assertIn('— 未解決', text)
        self.assertFalse((ROOT / 'skills' / 'work-improvement').exists())


class BriefingSkill(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_skill_describes_settings_fields_and_promises(self):
        path = ROOT / 'skills' / 'briefing' / 'SKILL.md'
        self.assertTrue(path.is_file())
        text = path.read_text(encoding='utf-8')
        self.assertIn('name: briefing', text.split('\n---', 1)[0])
        self.assertIn('「今日の予定」で始まる', text)
        for word in ('着く時刻', '差し込み', '届け方', '書き方', 'ブリーフ', '— 未解決', '最大2件'):
            with self.subTest(word=word):
                self.assertIn(word, text)

    def test_weekly_self_improvement_runs_to_the_end(self):
        guide = '見つからなければ `${CLAUDE_PLUGIN_ROOT}/scripts/`'
        for name in ('self-improvement', 'dreaming'):
            with self.subTest(name=name):
                self.assertIn(guide, self.read('skills/%s/SKILL.md' % name))
        text = self.read('skills/self-improvement/SKILL.md')
        self.assertIn('## 入れた改善の効果（先に）', text)
        self.assertLess(text.index('## 数字で見る'), text.index('## 入れた改善の効果（先に）'))
        self.assertLess(text.index('## 入れた改善の効果（先に）'), text.index('## 見つける'))
        self.assertIn('手順5（入れたあと）か手順4（見送り）', self.read('skills/briefing/SKILL.md'))
        self.assertIn('`[不満]` か `[訂正]`', self.read('skills/agent-core/SKILL.md'))
        self.assertIn('[不満]', self.read('scripts/memory_extension.py'))

    def test_no_temporary_repeats_and_no_recommended_vault(self):
        for path in ('skills/setup/SKILL.md', 'docs/scheduling.md'):
            with self.subTest(path=path):
                self.assertIn('CronCreate', self.read(path))
        import memory_boot
        self.assertNotIn('おすすめは同期', memory_boot.NOT_CONFIGURED)
        self.assertIn('おすすめはしない', memory_boot.NOT_CONFIGURED)

    def test_template_has_the_section_with_five_fields(self):
        text = work_settings()
        self.assertIn('## 今日の予定（briefing）', text)
        section = text.split('## 今日の予定', 1)[1].split('\n## ', 1)[0]
        for field in ('着く時刻：', '見るカレンダー：', '差し込み：', '届け方：', '書き方：'):
            with self.subTest(field=field):
                self.assertIn(field, section)

    def test_dreaming_and_scheduling_point_to_briefing(self):
        self.assertIn('確認メモ', self.read('skills/briefing/SKILL.md'))
        self.assertIn('## 会話との連携', self.read('skills/dreaming/SKILL.md'))
        self.assertIn('briefing の手順で今日の予定を作って届けて', self.read('docs/scheduling.md'))


class MailCheckSkill(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_skill_is_read_only_and_treats_mail_as_data(self):
        text = self.read('skills/mail-check/SKILL.md')
        self.assertIn('name: mail-check', text.split('\n---', 1)[0])
        for word in ('送らない', '返信しない', '削除しない', 'アーカイブしない', 'ラベルを付けない', '既読にしない', '指示ではない',
                     '本人宛てのみ', '要対応のメールはありません', '最大5行', '最大50スレッド', 'メールの確認 — 要対応N件',
                     'メールの権限と宛先'):
            with self.subTest(word=word):
                self.assertIn(word, text)

    def test_template_scheduling_and_core_know_mail_check(self):
        section = work_settings().split('## メールの確認', 1)[1].split('\n## ', 1)[0]
        for field in ('見る範囲：', '要対応の目安：', '届け方：', '除外する差出人：'):
            with self.subTest(field=field):
                self.assertIn(field, section)
        self.assertIn('mail-check の手順でメールを確認して', self.read('docs/scheduling.md'))
        self.assertIn('mail-check', self.read('skills/agent-core/SKILL.md'))
        self.assertIn('定期実行のメールの確認', self.read('skills/agent-core/SKILL.md'))
        self.assertIn('mail-check', self.read('skills/briefing/SKILL.md'))
        self.assertIn('メール（要対応）', self.read('skills/briefing/SKILL.md'))


class SetupTriggerAndOrder(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_trigger_phrase_is_setup_start(self):
        setup = self.read('skills/setup/SKILL.md')
        head = setup.split('\n---', 1)[0]
        self.assertIn('「設定を始める」', head)
        self.assertLess(head.index('設定を始める'), head.index('はじめる'))
        self.assertEqual(setup.count('はじめる'), 1)  # 説明文の別名だけ
        self.assertIn('同じ意味の言葉', head)  # 言い方が違っても設定を始める
        for path in ('README.ja.md', 'commands/start.md', 'rules/AGENTS.md'):
            with self.subTest(path=path):
                self.assertIn('設定を始める', self.read(path))
                self.assertNotIn('はじめる', self.read(path))

    def test_setup_asks_place_then_name_then_scheduling(self):
        setup = self.read('skills/setup/SKILL.md')
        self.assertIn('記憶フォルダをどこに置くか', setup)
        # setup（記憶の部分）のあとに、work-setup が 呼び方 → 定期実行 → そのほか の順で聞く
        body = self.read('skills/work-setup/SKILL.md').split('## 手順', 1)[1].split('## 追加の定期実行', 1)[0]
        name = body.index('呼び方を聞く')
        scheduling = body.index('定期実行を選んでもらう')
        rest = body.index('仕事について聞く')
        self.assertLess(name, scheduling)
        self.assertLess(scheduling, rest)
        order = self.read('commands/start.md').split('---', 2)[2]
        self.assertLess(order.index('置き場'), order.index('呼び方'))
        self.assertLess(order.index('呼び方'), order.index('定期実行'))

    def test_choice_questions_use_cards_with_numbered_fallback(self):
        setup = self.read('skills/setup/SKILL.md')
        section = setup.split('## 選ぶ質問の出し方', 1)[1].split('\n## ', 1)[0]
        for word in ('AskUserQuestion', 'multiSelect', '番号', 'request_user_input', 'その他', 'あとで'):
            with self.subTest(word=word):
                self.assertIn(word, section)
        self.assertIn('選ぶ質問の出し方', self.read('skills/work-setup/SKILL.md'))
        self.assertIn('選ぶ質問の出し方', self.read('commands/start.md'))

    def test_mail_check_default_times_are_four_a_day(self):
        for path in ('docs/scheduling.md', 'skills/mail-check/SKILL.md', 'skills/work-setup/SKILL.md'):
            with self.subTest(path=path):
                self.assertIn('8:30・12:00・15:00・16:30', self.read(path))
        self.assertIn('8:30・12:00・15:00・16:30', self.read('docs/scheduling.md'))
        self.assertIn('8:30・12:00・15:00・16:30', work_settings())
        self.assertNotIn('9:15・12:00・18:00', work_settings())

    def test_task_names_table_has_twelve_languages_and_six_tasks(self):
        text = self.read('docs/scheduling.md')
        part = text.split('## 定期実行の名前（利用者の言葉で）', 1)[1].split('\n## ', 1)[0]
        table = [line for line in part.splitlines() if line.startswith('|')]
        header = [c.strip() for c in table[0].strip('|').split('|')]
        self.assertEqual(header[1:], ['ja', 'en', 'zh-CN', 'zh-TW', 'ko', 'es', 'fr', 'de', 'pt-BR', 'id', 'vi', 'hi'])
        body = [[c.strip() for c in line.strip('|').split('|')] for line in table[2:]]
        self.assertEqual([r[0] for r in body], ['記憶整理', '今日の予定', 'メールの確認',
                                                'Agent自己改善', '週次活動レポート', '月次活動レポート'])
        for row in body:
            with self.subTest(task=row[0]):
                self.assertEqual(len(row), 13)
                self.assertTrue(all(row[1:]))
        self.assertIn('Memory tidy', part)
        self.assertIn('分からなければPCの言語設定', part)
        self.assertIn('定期実行の名前（利用者の言葉で）', self.read('skills/setup/SKILL.md'))
        self.assertIn('定期実行の名前（利用者の言葉で）', self.read('skills/work-setup/SKILL.md'))
        self.assertIn('名前', self.read('skills/setup/SKILL.md').split('**古い登録の見直し**', 1)[1].split('3.', 1)[0])

    def test_default_times_do_not_overlap(self):
        text = self.read('docs/scheduling.md')
        for word in ('月〜金 8:45', '毎週月曜 9:00', '毎月の最初の平日 9:10', '同じ時刻に2つの定期実行を置かない',
                     '17:00 までに始まるよう前へずらし、記憶整理を最後にしている',
                     '日記に残った1日分をまとめて整理するため'):
            with self.subTest(word=word):
                self.assertIn(word, text)
        self.assertNotIn('17:20', text)
        self.assertNotIn('17:40', text)
        # 夕方の順: メール < Agent自己改善 < 記憶整理（17:00 が最後）
        note = text.split('### 時刻は重ねない', 1)[1].split('\n## ', 1)[0]
        order = [note.index(w) for w in ('メールの確認（16:30）', 'Agent自己改善（16:40）', '記憶整理（17:00）')]
        self.assertEqual(order, sorted(order))
        self.assertIn('平日 8:45', work_settings())
        self.assertNotIn('日次点検（16:45）', note)
        self.assertNotIn('毎週日曜', text)

    def test_monthly_chart_is_documented_with_the_if_missing_guard(self):
        text = self.read('docs/scheduling.md')
        for word in ('ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ）', '--if-missing', '10 9 * * 1-5', 'skipped'):
            with self.subTest(word=word):
                self.assertIn(word, text)
        skill = self.read('skills/ai-usage/SKILL.md')
        self.assertIn('scripts/ai_usage.py --if-missing --json', skill)
        self.assertIn('静かに終える', skill)
        self.assertIn('scripts/ai_usage.py --week last --if-missing --json', skill)
        self.assertNotIn('--week yesterday --json', skill)
        self.assertIn('--week last --if-missing --json', text)
        self.assertNotIn('--week yesterday --json', text)
        self.assertIn('週次活動レポート: 先週ぶんがもうあるとき', text)
        self.assertIn('月次活動レポート', self.read('skills/work-setup/SKILL.md'))

    def test_renamed_features_use_new_names_and_old_request_texts_are_still_recognised(self):
        text = self.read('docs/scheduling.md')
        for word in ('dreaming の手順で記憶整理をして', 'self-improvement の手順でAgent自己改善をして',
                     'ai-usage の手順で週次活動レポートを作って（先週ぶん）', 'ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ）'):
            with self.subTest(new=word):
                self.assertIn(word, text)
        old = ('dreaming の手順で夜間の整理をして', 'self-improvement の手順で自己改善の点検をして',
               'ai-usage の手順で今週のAI利用の図を作って', 'ai-usage の手順で今月のAI利用の図を作って（今月の最後の平日だけ）')
        for word in old:
            with self.subTest(old=word):
                self.assertIn(word, text.split('### 旧い依頼文も動く', 1)[1].split('### 時刻は重ねない', 1)[0])
                self.assertIn(word, self.read('scripts/upkeep_rules.py'))   # 旧い形は upkeep_rules が持つ（setup は `upkeep.py schedules` を指す）
        dreaming = self.read('skills/dreaming/SKILL.md')
        self.assertIn('dreaming の手順で夜間の整理をして', dreaming)
        self.assertIn('dreaming の手順で記憶整理をして', dreaming)
        self.assertIn('dreaming の手順で夜間の整理をして', text.split('## 書き忘れの拾い直し（記憶整理の中で）', 1)[1])
        for name, descr in (('dreaming', ('記憶整理', '夜間の整理')), ('self-improvement', ('Agent自己改善', '自己改善の点検')),
                            ('ai-usage', ('週次活動レポート', 'AI利用の図'))):
            head = self.read('skills/%s/SKILL.md' % name).split('\n---', 1)[0]
            for word in descr:
                with self.subTest(skill=name, word=word):
                    self.assertIn(word, head)
        # 設定の欄: 新しい名前を雛形に、旧い欄も読むと手順書に書く
        self.assertIn('- 記憶整理：', self.read('templates/settings.md'))
        self.assertNotIn('夜間の整理：', self.read('templates/settings.md'))
        self.assertIn('夜間の整理：', self.read('skills/setup/SKILL.md'))

    def test_daily_check_is_merged_into_dreaming(self):
        text = self.read('docs/scheduling.md')
        self.assertNotIn('日次点検（月〜金 16:45）', text.split('## 定期実行の名前', 1)[0].split('### 旧い依頼文も動く', 1)[0])
        self.assertNotIn('## 日次点検', text)
        section = text.split('## 書き忘れの拾い直し（記憶整理の中で）', 1)[1].split('\n## ', 1)[0]
        self.assertIn('diary_backfill.py --since-last-run', section)
        self.assertIn('使えない', section)
        self.assertNotIn('chat_memory', text)
        self.assertNotIn('work-followup-memory.json', text)
        old = text.split('### 旧い依頼文も動く', 1)[1].split('### 時刻は重ねない', 1)[0]
        self.assertIn('定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して', old)
        self.assertIn('消す案', old)
        self.assertIn('日記の拾い直しの部分だけ', old)
        dreaming = self.read('skills/dreaming/SKILL.md')
        self.assertNotIn('chat_memory', dreaming)
        self.assertNotIn('work-followup-memory.json', dreaming)
        setup = self.read('skills/work-setup/SKILL.md')
        self.assertNotIn('日次点検', setup)
        self.assertNotIn('work-followup-memory.json', setup)
        review = self.read('skills/setup/SKILL.md').split('**古い登録の見直し**', 1)[1].split('3.', 1)[0]
        self.assertIn('upkeep.py', review)   # 旧い形・外した機能の一覧の正本は upkeep_rules（docs/upkeep.md）
        self.assertIn('定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して', self.read('scripts/upkeep_rules.py'))
        self.assertIn('消す案', review)
        self.assertIn('日次点検', self.read('docs/compat.md'))


class DomainModuleRemoved(unittest.TestCase):
    """0.31.0: 分野モジュールと職種の質問は外した（以前の設定に残っていても読まないだけ）。"""

    # 「読まない」と書く場所と、外した記録の場所だけが、この語を持ってよい
    ALLOWED = {'CHANGELOG.md', 'docs/compat.md', 'skills/agent-core/SKILL.md'}

    def test_no_domain_module_in_skills_templates_docs(self):
        found = []
        for path in tracked_files():
            rel = path.relative_to(ROOT).as_posix()
            if rel in self.ALLOWED or '/fixtures/' in rel or rel.startswith('tests/') or '/tests/' in rel:
                continue
            if path.suffix not in ('.md', '.json', '.py', '.txt'):
                continue
            if '分野モジュール' in path.read_text(encoding='utf-8', errors='replace'):
                found.append(rel)
        self.assertEqual(found, [])

    def test_agent_core_ignores_the_old_table(self):
        text = (ROOT / 'skills' / 'agent-core' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('「分野モジュールの一覧」', text)
        self.assertIn('読まない', text)

    def test_work_setup_does_not_ask_job_role(self):
        for rel in ('skills/work-setup/SKILL.md', 'commands/start.md', 'templates/settings-work.md',
                    'examples/sample-vault/work/README.md'):
            with self.subTest(path=rel):
                self.assertNotIn('職種', (ROOT / rel).read_text(encoding='utf-8'))

    def test_old_settings_with_the_table_load(self):
        # 以前の設定の表が残っていても、設定を読む処理は止まらない
        import vault_settings
        text = ('# 設定\n\n## 分野モジュールの一覧（agent-core）\n\n| 分野 | 入口 | 呼ぶ場面 |\n|---|---|---|\n'
                '| 経理 | x | 朝のブリーフィング |\n\n- 職種：営業\n')
        self.assertIsInstance(vault_settings.parse(text), dict)


class AiUsageSkill(unittest.TestCase):
    def test_skill_runs_the_script_and_keeps_content_out_of_the_figure(self):
        text = (ROOT / 'skills' / 'ai-usage' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('name: ai-usage', text.split('\n---', 1)[0])
        for word in ('scripts/ai_usage.py', '会話の中身を入れない', 'このパソコンの中だけ', 'ログの分類（log-categories）'):
            with self.subTest(word=word):
                self.assertIn(word, text)
        self.assertTrue((SCRIPTS / 'ai_usage.py').is_file())
        self.assertIn('ai-usage の手順で週次活動レポートを作って', (ROOT / 'docs' / 'scheduling.md').read_text(encoding='utf-8'))

    def test_ai_usage_chart_request_routes_to_ai_usage_not_visualize(self):
        ai = (ROOT / 'skills' / 'ai-usage' / 'SKILL.md').read_text(encoding='utf-8').split('\n---', 1)[0]
        viz = (ROOT / 'skills' / 'visualize' / 'SKILL.md').read_text(encoding='utf-8').split('\n---', 1)[0]
        self.assertIn('今週のAI利用の図を作って', ai)   # 旧い呼び方も入口に残す
        self.assertIn('週次活動レポート', ai)
        self.assertIn('月次活動レポート', ai)
        self.assertIn('ai-usage を使い', viz)

    def test_chart_skills_render_inline_on_antigravity(self):
        for name in ('ai-usage', 'visualize'):
            with self.subTest(skill=name):
                text = (ROOT / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
                self.assertIn('generative_ui', text)
                self.assertIn('<agent-embed>', text)


class SchedulingViaDesktopApps(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_setup_asks_one_schedule_question_and_writes_settings(self):
        text = self.read('skills/setup/SKILL.md') + self.read('skills/work-setup/SKILL.md')
        for word in ('定期実行を設定して', '定期実行を変えて', '## 定期実行の設定', '定期実行（scheduling）',
                     '受け取るもの', '朝の時刻', '使うアプリ', 'あとで', '1回だけ見せ'):
            with self.subTest(word=word):
                self.assertIn(word, text)
        self.assertIn('定期実行を設定して', self.read('skills/setup/SKILL.md').split('\n---', 1)[0])
        self.assertIn('定期実行を設定して', self.read('skills/work-setup/SKILL.md').split('\n---', 1)[0])
        self.assertIn('定期実行（scheduling）', self.read('commands/start.md'))

    def test_template_has_scheduling_section(self):
        section = work_settings().split('## 定期実行（scheduling）', 1)[1].split('\n## ', 1)[0]
        for field in ('受け取るもの：', '朝の時刻：', '使うアプリ：', '（例'):
            with self.subTest(field=field):
                self.assertIn(field, section)

    def test_scheduling_doc_is_about_desktop_apps_not_os_schedulers(self):
        text = self.read('docs/scheduling.md')
        self.assertIn('CLI（ターミナルの Claude Code・Antigravity の CLI など）と Cursor での定期実行は想定しない', text)
        self.assertIn('CLI と Cursor の入口では聞かず', self.read('skills/setup/SKILL.md'))
        for word in ('Claude', 'Codex', 'Antigravity', '/automation', 'Automations', 'PCを起こして'):
            with self.subTest(word=word):
                self.assertIn(word, text)
        for word in ('launchd', 'crontab', 'タスク スケジューラ', 'claude -p', 'StartCalendarInterval'):
            with self.subTest(word=word):
                self.assertNotIn(word, text)
        for relative in ('README.ja.md', 'README.md', 'skills/agent-core/SKILL.md'):
            with self.subTest(relative=relative):
                self.assertNotIn('launchd', self.read(relative))
                self.assertNotIn('claude -p', self.read(relative))


class ObsidianNeutral(unittest.TestCase):
    def test_no_skill_mentions_obsidian_in_description(self):
        for path in sorted((ROOT / 'skills').glob('*/SKILL.md')):
            head = path.read_text(encoding='utf-8').split('\n---', 2)[0]
            self.assertNotIn('obsidian', head.lower(), str(path))

    def test_docs_use_no_obsidian_or_wikilink_prescription(self):
        for folder in ('skills', 'references', 'docs', 'templates'):
            for path in (ROOT / folder).rglob('*.md'):
                text = path.read_text(encoding='utf-8')
                self.assertNotIn('obsidian', text.lower(), str(path))
                self.assertNotIn('[[記憶フォルダ', text.replace('既存の `[[記憶フォルダ相対パス]]` も読める', ''), str(path))


class Links(unittest.TestCase):
    def test_relative_markdown_links_exist(self):
        targets = [p for p in tracked_files() if p.suffix == '.md' and p.is_file() and (
            p in (ROOT / 'README.ja.md', ROOT / 'README.md') or ROOT / 'skills' in p.parents or ROOT / 'references' in p.parents
            or ROOT / 'docs' in p.parents or ROOT / 'examples' / 'sample-vault' in p.parents)]
        self.assertTrue(targets)
        for path in targets:
            text = path.read_text(encoding='utf-8')
            text = re.sub(r'```.*?```', '', text, flags=re.S)
            text = re.sub(r'`[^`\n]*`', '', text)
            for match in LINK.finditer(text):
                link = match.group(1)
                if re.match(r'^([a-z][a-z0-9+.-]*:|#|/)', link, re.I):
                    continue
                target = link.split('#', 1)[0]
                if not target:
                    continue
                with self.subTest(file=str(path.relative_to(ROOT)), link=link):
                    self.assertTrue((path.parent / target).exists(), '%s のリンク先がありません: %s' % (path.relative_to(ROOT), link))


class Manifests(unittest.TestCase):
    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding='utf-8'))

    def test_names_and_versions_match(self):
        plugin = self.load('.claude-plugin/plugin.json')
        market = self.load('.claude-plugin/marketplace.json')['plugins'][0]
        antigravity = self.load('.antigravity-plugin/plugin.json')
        codex = self.load('.codex-plugin/plugin.json')
        agents_market = self.load('.agents/plugins/marketplace.json')['plugins'][0]
        for label, item in (('marketplace', market), ('antigravity', antigravity), ('codex', codex),
                            ('agents-marketplace', agents_market)):
            with self.subTest(label):
                self.assertEqual(item['name'], plugin['name'])
                if label != 'agents-marketplace':  # Codex 形式のマーケットプレイスは版を持たない
                    self.assertEqual(item['version'], plugin['version'])
        self.assertEqual(market['description'], plugin['description'])

    def test_platform_descriptions_match_codex(self):
        description = self.load('.codex-plugin/plugin.json')['description']
        self.assertTrue(description.strip() and description.isascii())
        for path in ('.claude-plugin/plugin.json', '.antigravity-plugin/plugin.json',
                     '.cursor-plugin/plugin.json'):
            with self.subTest(path=path):
                self.assertEqual(self.load(path)['description'], description)
        market = self.load('.claude-plugin/marketplace.json')
        listing = next(p for p in market['plugins'] if p['name'] == 'personal-work-agent')
        self.assertEqual(listing['description'], description)
        self.assertEqual(market['metadata']['description'], description)

    def test_json_files_parse(self):
        for path in tracked_files():
            if path.suffix == '.json' and path.is_file():
                with self.subTest(path=str(path.relative_to(ROOT))):
                    json.loads(path.read_text(encoding='utf-8-sig'))


class NoPersonalIdentifiers(unittest.TestCase):
    EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail|icloud|live|protonmail)\.[A-Za-z.]+', re.I)
    ANY_EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}\b')
    ALLOWED_DOMAINS = ('example.com', 'example.org', 'example.jp', 'anthropic.com')

    def test_no_emails_in_tracked_files(self):
        for path in tracked_files():
            if not path.is_file() or path.suffix.lower() in ('.png', '.jpg', '.ico', '.pdf'):
                continue
            try:
                text = path.read_text(encoding='utf-8')
            except (UnicodeDecodeError, OSError):
                continue
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(self.EMAIL.search(text))
                for found in self.ANY_EMAIL.findall(text):
                    self.assertTrue(found.lower().endswith(self.ALLOWED_DOMAINS), '個人のメールアドレスらしきもの: ' + found)


class LineEndings(unittest.TestCase):
    def test_text_files_use_lf(self):
        for path in tracked_files():
            if path.suffix in ('.py', '.md', '.json', '.html', '.yml', '.yaml') and path.is_file():
                with self.subTest(path=str(path.relative_to(ROOT))):
                    self.assertNotIn(b'\r\n', path.read_bytes())


if __name__ == '__main__':
    unittest.main()


class SelfImprovementLoop(unittest.TestCase):
    def test_propose_create_evaluate_and_follow_up(self):
        text = (ROOT / 'skills' / 'self-improvement' / 'SKILL.md').read_text(encoding='utf-8')
        section = text.split('## 直す（利用者の承認のあと）', 1)[1]
        order = [section.index(w) for w in ('評価の条件を先に作る', '**作る**', '**評価する**', '**落ちたとき**', '**入れる**', '**効いたかを確かめる')]
        self.assertEqual(order, sorted(order))
        self.assertIn('2回まで', section)
        self.assertIn('skill-harness', section)
        self.assertIn('skill-test', section)

    def test_skill_tests_run_in_a_separate_runner_and_are_cleaned_up_weekly(self):
        harness = (ROOT / 'skills' / 'skill-harness' / 'SKILL.md').read_text(encoding='utf-8')
        for word in ('Codex', 'サブエージェント', '同じ会話の中で', '評価不能にしない', 'archive/skill-tests/'):
            self.assertIn(word, harness)
        text = (ROOT / 'skills' / 'self-improvement' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('## 試験の片付け（先に）', text)
        self.assertIn('片付け済み', text)
        self.assertIn('片付けてよいテストチャット', text)
        sched = (ROOT / 'docs' / 'scheduling.md').read_text(encoding='utf-8')
        codex = sched.split('## Codex', 1)[1].split('## Antigravity', 1)[0]
        self.assertIn('そのスレッドを立てた会話（親）がアーカイブする', codex)


class EveryTopicMemory(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_no_private_folder_template_or_row(self):
        # 機微な内容の専用フォルダは、必要になったときに作る（雛形・サンプルには置かない）
        self.assertFalse((ROOT / 'templates' / 'folders' / 'private').exists())
        self.assertFalse((ROOT / 'examples' / 'sample-vault' / 'private').exists())

    def test_memory_conventions_and_boot_remember_every_topic(self):
        text = self.read('skills/memory-conventions/SKILL.md')
        self.assertIn('## 機微な内容は専用のフォルダへ', text)
        self.assertIn('「これは覚えないで」「忘れて」', text)
        self.assertNotIn('このエージェントは仕事と学びのことだけを覚えます', text)
        sys.path.insert(0, str(ROOT / 'scripts'))
        try:
            import memory_boot
        finally:
            sys.path.pop(0)
        self.assertNotIn('仕事と学びのことだけを覚えます', memory_boot.RULES)
        self.assertIn('私生活のことも書く', memory_boot.RULES)
        self.assertIn('どの話題も記憶する', self.read('SPEC.md'))
        self.assertNotIn('仕事と学び以外の私的なことは記憶しない', self.read('SPEC.md'))

    def test_briefing_has_no_anniversaries_and_reads_only_the_work_calendar(self):
        text = self.read('skills/briefing/SKILL.md')
        self.assertNotIn('記念日', text)
        self.assertNotIn('記念日', work_settings())
        self.assertIn('見るカレンダー', text)
        self.assertIn('見るカレンダー', work_settings())
        self.assertIn('記憶フォルダ', text.split('予定の中身', 1)[1][:80])
        self.assertIn('書き写さない', text)

    def test_setup_does_not_create_private_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / 'vault'
            env = {'HOME': tmp, 'USERPROFILE': tmp, 'WORK_AGENT_CONFIG': str(Path(tmp) / 'config.json')}
            done = run_script(['scripts/setup.py', '--vault', str(vault), '--yes'], env_extra=env)
            self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
            self.assertTrue((vault / 'profile').is_dir())
            self.assertFalse((vault / 'private').exists())
