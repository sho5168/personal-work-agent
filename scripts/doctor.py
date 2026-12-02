"""使い始めの点検（doctor）。入れた状態と設定が正しいかを、✓/✗ と直し方で表示する。

    python3 -X utf8 scripts/doctor.py          # 点検して表示する
    python3 -X utf8 scripts/doctor.py --json   # 結果を JSON で表示する
    python3 -X utf8 scripts/doctor.py --host antigravity   # 入口を指定する（claude-code / antigravity / codex / cursor。既定は設定の host）

- 必須の点検がすべて通れば終了コード 0、1つでも落ちれば 1。任意の点検（gemini）は終了コードに影響しない。
- 何も書き換えない。記憶フォルダの中身は、ファイルがあるかだけを見る。
- 設定ファイルの場所は ~/.work-agent/config.json（環境変数 WORK_AGENT_CONFIG で変えられる）。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import memory_boot
import setup
import vault_names
import vault_settings
import work_config
import work_host

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ID = 'personal-work-agent@personal-work-agent'
MIN_PYTHON = (3, 9)
SETUP_COMMAND = 'python3 -X utf8 "%s"' % (ROOT / 'scripts' / 'setup.py')


def item(key, label, ok, detail='', hint='', required=True):
    return {'key': key, 'label': label, 'ok': bool(ok), 'required': required, 'detail': detail, 'hint': '' if ok else hint}


def check_python():
    version = sys.version_info
    text = '%d.%d.%d' % (version[0], version[1], version[2])
    return item('python', 'Python %d.%d 以上' % MIN_PYTHON, tuple(version[:2]) >= MIN_PYTHON, text,
                'Python %d.%d 以上を入れる（https://www.python.org/downloads/）' % MIN_PYTHON)


def run_quiet(command, timeout=30):
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return done


def check_claude():
    path = shutil.which('claude')
    return item('claude', 'Claude Code（claude コマンド）', path, path or '',
                'Claude Code を入れる（https://docs.claude.com/ja/docs/claude-code/setup ）。入れたあと、新しい端末を開く')


def installed_plugin(claude_path):
    """入っているプラグインの情報 {version, path}。claude が無い・入っていないときは None。"""
    if not claude_path:
        return None
    done = run_quiet([claude_path, 'plugin', 'list', '--json'])
    if done is None or done.returncode != 0:
        return None
    try:
        data = json.loads(done.stdout.decode('utf-8', 'replace'))
    except ValueError:
        return None
    for entry in data if isinstance(data, list) else []:
        if isinstance(entry, dict) and entry.get('id') == PLUGIN_ID:
            return {'version': str(entry.get('version') or ''), 'path': str(entry.get('readFromFolder') or entry.get('installPath') or ''),
                    'enabled': entry.get('enabled') is not False}
    return None


def check_plugin(claude_path):
    if not claude_path:
        return item('plugin', 'プラグインが入っている', False, '', 'Claude Code を入れてから、install.sh（Windows は install.ps1）を実行する')
    info = installed_plugin(claude_path)
    if info is None:
        return item('plugin', 'プラグインが入っている', False, '',
                    'claude plugin marketplace add sho5168/personal-work-agent && claude plugin install %s' % PLUGIN_ID)
    if not info['enabled']:
        return item('plugin', 'プラグインが入っている', False, 'v%s（無効）' % info['version'], 'claude plugin enable %s' % PLUGIN_ID)
    return item('plugin', 'プラグインが入っている', True, 'v%s' % info['version'])


def check_config():
    path = work_config.config_path()
    if not path.is_file():
        return item('config', '設定ファイル', False, str(path), '初回設定を行う: ' + SETUP_COMMAND)
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data, dict):
            raise ValueError('not an object')
    except (OSError, ValueError):
        return item('config', '設定ファイル', False, str(path), 'JSON として読めない。直すか、消して初回設定をやり直す: ' + SETUP_COMMAND)
    return item('config', '設定ファイル', True, str(path))


def vault_dir():
    """(モード, 記憶フォルダまたは None, 説明)。モードは local / connector / none。"""
    env = (os.environ.get('WORK_AGENT_VAULT') or '').strip()
    if env:
        return 'local', Path(env).expanduser(), '環境変数 WORK_AGENT_VAULT'
    configured = work_config.load().get('vault')
    if isinstance(configured, str) and configured.strip():
        return 'local', Path(configured).expanduser(), ''
    if work_config.vault_access() == 'connector':
        return 'connector', None, work_config.vault_hint()
    return 'none', None, ''


def check_vault():
    mode, vault, note = vault_dir()
    if mode == 'connector':
        return item('vault', '記憶フォルダ（コネクタ経由）', True, note or '場所の説明が未設定（vault_hint）')
    if mode == 'none':
        return item('vault', '記憶フォルダの場所が決まっている', False, '', '初回設定を行う: ' + SETUP_COMMAND)
    if not vault.is_dir():
        return item('vault', '記憶フォルダが開ける', False, str(vault),
                    '同期フォルダなら同期が終わっているか確認する。場所を変えるなら設定ファイルの "vault" を直す')
    return item('vault', '記憶フォルダが開ける', True, str(vault))


def check_starters():
    mode, vault, _ = vault_dir()
    if mode == 'connector':
        return item('starters', '最初のファイル', True, 'コネクタ経由のため、ここでは確認しない（会話の最初に読まれる）')
    if mode == 'none' or not vault.is_dir():
        return item('starters', '最初のファイル（目次・決定ログ・設定・日記）', False, '', '記憶フォルダを決めてから、初回設定を行う: ' + SETUP_COMMAND)
    names = vault_names.load(vault)
    missing = []
    if not (vault / names['index']).is_file():
        missing.append(names['index'])
    if not (vault / names['decisions']).is_file():
        missing.append(names['decisions'])
    if names['settings_file'] is None:
        missing.append('settings.md')
    if not (vault / names['diary']).is_dir():
        missing.append(names['diary'] + '/')
    label = '最初のファイル（目次・決定ログ・設定・日記）'
    if missing:
        return item('starters', label, False, '足りない: ' + '・'.join(missing),
                    '無いものだけ、設定の実名で作られる（既存は上書きしない。先に --dry-run で確認できる）: '
                    + SETUP_COMMAND + ' --vault "%s" --yes' % vault)
    return item('starters', label, True, '・'.join([names['index'], names['decisions'], names['settings_file'].name, names['diary'] + '/']))


def check_storage():
    """記憶フォルダの保存先の区分（設定の「保存先の区分」）と、実際の場所が合っているか。合わないときは警告（必須の点検ではない）。"""
    label = '記憶フォルダの保存先の区分'
    mode, vault, _ = vault_dir()
    if mode != 'local' or not vault.is_dir():
        return item('storage', label, True, 'この PC で開ける記憶フォルダが無いため、ここでは確認しない', required=False)
    settings = vault_settings.load(vault)
    if not settings['class']:
        return item('storage', label, True, '設定の「保存先の区分」は未設定（設定の「機密の扱い」に書くと、置き場所を点検できる）', required=False)
    warning = vault_settings.storage_warning(vault, settings)
    if warning:
        return item('storage', label, False, warning, '会社の保存先（会社の OneDrive など）へ記憶フォルダを移すか、設定ファイルの「保存先の区分」を見直す', required=False)
    return item('storage', label, True, {vault_settings.COMPANY: '会社のクラウド（設定どおり）', vault_settings.PERSONAL: 'このPC（設定どおり）'}[settings['class']], required=False)


def check_hooks():
    label = 'フック（SessionStart）が正しい JSON を返す'
    payload = json.dumps({'hook_event_name': 'SessionStart', 'session_id': 'doctor', 'source': 'startup'}).encode('utf-8')
    env = dict(os.environ)
    env['PYTHONUTF8'] = '1'
    env.pop('WORK_AGENT_MEMORY_BOOT', None)
    try:
        done = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / 'memory_boot.py')], input=payload,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=20)
        out = json.loads(done.stdout.decode('utf-8'))
        special = out['hookSpecificOutput']
        ok = special['hookEventName'] == 'SessionStart' and isinstance(special['additionalContext'], str) and special['additionalContext']
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        return item('hooks', label, False, '', 'scripts/memory_boot.py が動かない。Python のバージョンと、プラグインの入れ直しを試す')
    try:
        plugin_hook = json.loads((ROOT / 'hooks' / 'hooks.json').read_text(encoding='utf-8'))['hooks']['SessionStart'][0]['hooks'][0]['command']
        assert 'memory_boot.py' in plugin_hook
    except (OSError, ValueError, KeyError, IndexError, TypeError, AssertionError):
        return item('hooks', label, False, '', 'hooks/hooks.json（Claude Code 用のフック）が読めない。プラグインの入れ直しを試す')
    return item('hooks', label, True, 'additionalContext %d 文字（Claude Code 用のフックはプラグインの hooks/hooks.json）' % len(special['additionalContext']))


AUTOLOAD_FIX = ('旧方式の登録を外す: python3 -X utf8 "%s" --claude-autoload off' % (ROOT / 'scripts' / 'setup.py')
                + '（python3 が無い PC では python か py -3 で実行する）。外しても、プラグインのフックが会話の始めに記憶の要点を入れる')


def check_autoload(config_dir=None):
    """旧方式の自動読み込み（利用者の settings.json の登録）が残っていないか。残っていると、プラグインのフックと二重に入る。"""
    label = '旧方式の自動読み込み（settings.json の登録）'
    try:
        command = setup.registered_autoload_command(config_dir)
    except setup.SetupError as error:
        return item('autoload', label, True, 'Claude の設定ファイルを読めないので確認できない（%s）' % error, required=False)
    if command is None:
        return item('autoload', label, True, '残っていない（会話の始めの自動読み込みは、プラグインのフックが行う）', required=False)
    return item('autoload', label, False, '旧方式の自動読み込みが settings.json に残っています。プラグインのフックと二重に入ります', AUTOLOAD_FIX, required=False)


def check_skills(host=None):
    label = 'あなた専用のスキル（記憶フォルダの skills/）'
    mode, vault, _ = vault_dir()
    if mode != 'local' or not vault.is_dir():
        return item('skills', label, True, '記憶フォルダをこのPCで開けないため、ここでは確認しない', required=False)
    skills = memory_boot.vault_skills(vault)
    if not skills:
        return item('skills', label, True, 'まだありません', required=False)
    core = memory_boot.core_skill_names()
    target = memory_boot.skills_target(host)
    synced = [s['dir'] for s in skills if (target / s['dir'] / memory_boot.SKILL_MARKER).is_file()]
    waiting = [s['dir'] for s in skills if s['dir'] not in synced and s['dir'] not in core]
    detail = '%d 件（PC に写し済み %d 件）' % (len(skills), len(synced))
    if waiting:
        detail += '。次の会話の開始時に写される: ' + '・'.join(waiting)
    return item('skills', label, True, detail, required=False)


ANTIGRAVITY_PLUGIN_DIR = '~/.gemini/config/plugins/personal-work-agent'
ANTIGRAVITY_FIX = ('agy plugin install https://github.com/sho5168/personal-work-agent'
                   '（agy が無ければ git clone https://github.com/sho5168/personal-work-agent %s）。入れたあとアプリを開き直す'
                   % ANTIGRAVITY_PLUGIN_DIR)
CODEX_FIX = ('codex plugin marketplace add sho5168/personal-work-agent && codex plugin add %s'
             '（アプリなら /plugins から）。入れたあと新しい会話を開く' % PLUGIN_ID)


def check_antigravity_plugin():
    label = 'プラグインのフォルダがある（Antigravity）'
    dirs = work_host.plugin_dirs('antigravity')
    for folder in dirs:
        manifest = folder / '.antigravity-plugin' / 'plugin.json'
        if manifest.is_file():
            try:
                version = str(json.loads(manifest.read_text(encoding='utf-8-sig')).get('version') or '')
            except (OSError, ValueError, AttributeError):
                return item('plugin', label, False, str(manifest), 'plugin.json を読めない。入れ直す: ' + ANTIGRAVITY_FIX)
            return item('plugin', label, True, 'v%s  %s' % (version, folder))
    return item('plugin', label, False, '', ANTIGRAVITY_FIX)


CURSOR_PLUGIN_DIR = '~/.cursor/plugins/local/personal-work-agent'
CURSOR_FIX = ('git clone https://github.com/sho5168/personal-work-agent %s'
              '（Cursor はまだ公式の一覧に無いので、ローカルのフォルダに置く）。入れたあと Cursor を再起動するか「Developer: Reload Window」を実行する'
              % CURSOR_PLUGIN_DIR)


def check_cursor_plugin():
    label = 'プラグインのフォルダがある（Cursor）'
    if not (ROOT / '.cursor-plugin' / 'plugin.json').is_file():
        return item('plugin', label, False, str(ROOT), '.cursor-plugin/plugin.json が無い。入れ直す: ' + CURSOR_FIX)
    for folder in work_host.plugin_dirs('cursor'):
        manifest = folder / '.cursor-plugin' / 'plugin.json'
        if manifest.is_file():
            try:
                version = str(json.loads(manifest.read_text(encoding='utf-8-sig')).get('version') or '')
            except (OSError, ValueError, AttributeError):
                return item('plugin', label, False, str(manifest), 'plugin.json を読めない。入れ直す: ' + CURSOR_FIX)
            return item('plugin', label, True, 'v%s  %s' % (version, folder))
    return item('plugin', label, False, '', CURSOR_FIX)


def check_codex_cli():
    path = shutil.which('codex')
    return item('codex', 'Codex（codex コマンド）', path, path or '',
                'Codex を入れる（https://developers.openai.com/codex ）。入れたあと、新しい端末を開く')


def check_codex_plugin(codex_path):
    label = 'プラグインが入っている（Codex）'
    if not codex_path:
        return item('plugin', label, False, '', 'Codex を入れてから: ' + CODEX_FIX)
    done = run_quiet([codex_path, 'plugin', 'list'])
    text = done.stdout.decode('utf-8', 'replace') if done is not None and done.returncode == 0 else ''
    lines = [l for l in text.splitlines() if 'personal-work-agent@' in l]
    if not lines:
        return item('plugin', label, False, '', CODEX_FIX)
    lowered = lines[0].lower()
    if 'not installed' in lowered or 'available' in lowered and 'installed' not in lowered:
        return item('plugin', label, False, lines[0].strip(), CODEX_FIX)
    return item('plugin', label, True, lines[0].strip())


def check_optional(command, label):
    path = shutil.which(command)
    return item(command, label, path, path or '未インストール（使うときだけ入れる）', '', required=False)


def run_checks(host='claude-code'):
    if host == 'antigravity':
        return [
            check_python(),
            check_antigravity_plugin(),
            check_config(),
            check_vault(),
            check_starters(),
            check_storage(),
            check_skills(host),
            check_optional('agy', 'agy コマンド（任意。無くてもアプリだけで使える）'),
        ]
    if host == 'cursor':
        return [
            check_python(),
            check_cursor_plugin(),
            check_config(),
            check_vault(),
            check_starters(),
            check_storage(),
            check_skills(host),
        ]
    if host == 'codex':
        codex = shutil.which('codex')
        return [
            check_python(),
            check_codex_cli(),
            check_codex_plugin(codex),
            check_config(),
            check_vault(),
            check_starters(),
            check_storage(),
            check_skills(host),
        ]
    claude = shutil.which('claude')
    return [
        check_python(),
        check_claude(),
        check_plugin(claude),
        check_config(),
        check_vault(),
        check_starters(),
        check_storage(),
        check_hooks(),
        check_autoload(),
        check_skills(host),
        check_optional('gemini', 'Gemini CLI（任意）'),
    ]


def summarize(items):
    failed = [i for i in items if i['required'] and not i['ok']]
    return {'ok': not failed, 'failed': [i['key'] for i in failed], 'items': items}


def render(result, out):
    for i in result['items']:
        mark = '✓' if i['ok'] else ('✗' if i['required'] else '-')
        line = '%s %s' % (mark, i['label'])
        if i['detail']:
            line += '  ' + i['detail']
        out(line)
        if i['hint']:
            out('    → ' + i['hint'])
    out('')
    out('すべて通りました。「設定を始める」か「覚えて: 〜」と話しかけてください。' if result['ok'] else
        '直す必要のある項目があります（✗）。直したあと、もう一度 doctor を実行してください。')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--json', action='store_true', help='結果を JSON で表示する')
    parser.add_argument('--host', choices=work_config.HOSTS, help='点検する入口（既定は設定の host。無ければ claude-code）')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    host = args.host
    if not host:
        try:
            host = work_config.host()
        except ValueError:
            host = 'claude-code'
    result = summarize(run_checks(host))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        render(result, print)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
