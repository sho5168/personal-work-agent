"""公式一覧の検証に合わせた配置の点検（標準ライブラリだけ）。

- Claude Code のフックは、プラグインの hooks/hooks.json に置く（SessionStart・matcher startup|resume|clear|compact・${CLAUDE_PLUGIN_ROOT}）。追加プラグイン（plugins/）は作らない
- 旧方式（利用者の settings.json への登録）の移行: setup.py --claude-autoload off で外せる（他の設定は残す・何度でも同じ）
- HTML ファイルと、scripts/ の日本語のファイル名を置かない
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = str(ROOT / 'scripts')


def tracked_or_present(folder):
    return [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts]


class Layout(unittest.TestCase):
    def test_claude_hooks_file_in_plugin(self):
        data = json.loads((ROOT / 'hooks' / 'hooks.json').read_text(encoding='utf-8'))
        groups = data['hooks']['SessionStart']
        # 1つ目は記憶の読み込み、2つ目は同梱の memory-dreaming（Claude のメモリの点検）
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0]['matcher'], 'startup|resume|clear|compact')
        hook = groups[0]['hooks'][0]
        self.assertEqual(hook['type'], 'command')
        self.assertLessEqual(hook['timeout'], 10)
        command = hook['command']
        self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/work_memory_boot.py', command)
        self.assertIn('--host claude-code', command)
        self.assertNotIn('${PLUGIN_ROOT}', command)
        self.assertTrue(command.endswith('|| true'))
        self.assertTrue(command.index('python3 -X utf8') < command.index('py -3 -X utf8') < command.index('python -X utf8'))
        dream = groups[1]
        self.assertEqual(dream['matcher'], 'startup|resume')
        self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py', dream['hooks'][0]['command'])
        self.assertIn('session-start', dream['hooks'][0]['command'])
        self.assertTrue(dream['hooks'][0]['command'].endswith('|| true'))
        ends = data['hooks']['SessionEnd'][0]['hooks'][0]
        self.assertIn('memory_hook.py', ends['command'])
        self.assertIn('session-end', ends['command'])
        self.assertTrue(ends['command'].endswith('|| true'))
        # 既定の場所（hooks/hooks.json）は自動で読まれる。plugin.json に二重に書かない
        manifest = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertNotIn('hooks', manifest)
        # 他の入口は、自分のフックを明示して読む（hooks/hooks.json は読まない）
        self.assertEqual(json.loads((ROOT / '.codex-plugin' / 'plugin.json').read_text(encoding='utf-8'))['hooks'], './hooks/codex.json')
        self.assertEqual(json.loads((ROOT / '.cursor-plugin' / 'plugin.json').read_text(encoding='utf-8'))['hooks'], './hooks/cursor.json')
        # 他の入口のフックは残す
        for relative in ('hooks/codex.json', 'hooks/cursor.json', 'hooks.json'):
            self.assertTrue((ROOT / relative).is_file(), relative)

    def test_no_plugins_folder_and_single_marketplace_entry(self):
        self.assertFalse((ROOT / 'plugins').exists())
        market = json.loads((ROOT / '.claude-plugin' / 'marketplace.json').read_text(encoding='utf-8'))
        self.assertEqual([p['name'] for p in market['plugins']], ['personal-work-agent'])
        self.assertEqual(market['plugins'][0]['source'], './')
        main = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(market['plugins'][0]['version'], main['version'])

    def test_no_html_files_in_the_plugin(self):
        found = [str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower() in ('.html', '.htm')
                 and '.git' not in p.relative_to(ROOT).parts]
        self.assertEqual(found, [])

    def test_scripts_have_ascii_names_only(self):
        for path in tracked_or_present(ROOT / 'scripts'):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertTrue(str(path.relative_to(ROOT)).isascii())

    def test_renamed_scripts_exist(self):
        for name in ('study_log.py', 'quiz.py', 'quiz_page.py', 'task_board_page.py'):
            self.assertTrue((ROOT / 'scripts' / name).is_file(), name)


OLD_COMMAND = 'WORK_AGENT_ROOT="/x/personal-work-agent" python3 -X utf8 "%s/personal-work-agent/boot.py" 2>/dev/null || true'


class OldAutoloadMigration(unittest.TestCase):
    """旧方式（利用者の settings.json の登録）が残っていると二重に入るので、外せること。"""

    def setUp(self):
        sys.path.insert(0, SCRIPTS)
        import setup  # noqa: E402
        self.setup = setup
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / 'claude config'
        self.config.mkdir()
        self.settings = self.config / 'settings.json'
        self.lines = []

    def load(self):
        return json.loads(self.settings.read_text(encoding='utf-8'))

    def write_old(self, extra=None):
        data = json.loads(json.dumps(extra or {}))
        hooks = data.setdefault('hooks', {})
        hooks.setdefault('SessionStart', []).append({'hooks': [{'type': 'command', 'command': OLD_COMMAND % self.config.as_posix(), 'timeout': 5}]})
        self.settings.write_text(json.dumps(data), encoding='utf-8')
        boot = self.config / 'personal-work-agent' / 'boot.py'
        boot.parent.mkdir()
        boot.write_text('print(1)\n', encoding='utf-8')
        return data

    def test_status_detects_old_entry(self):
        self.assertFalse(self.setup.autoload_status(self.config))
        self.write_old()
        self.assertTrue(self.setup.autoload_status(self.config))

    def test_remove_restores_other_settings_and_deletes_copy(self):
        original = {'model': 'opus', '日本語': 'そのまま',
                    'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'echo hi'}]}],
                              'SessionStart': [{'hooks': [{'type': 'command', 'command': 'echo mine'}]}]}}
        self.settings.write_text(json.dumps(original), encoding='utf-8')
        self.write_old(original)
        self.assertTrue(self.setup.disable_autoload(self.config, out=self.lines.append))
        self.assertEqual(self.load(), original)
        self.assertFalse((self.config / 'personal-work-agent').exists())
        self.assertFalse(self.setup.autoload_status(self.config))
        self.assertFalse(self.setup.disable_autoload(self.config, out=self.lines.append))

    def test_remove_drops_empty_hooks_when_nothing_else_there(self):
        self.write_old()
        self.setup.disable_autoload(self.config, out=self.lines.append)
        self.assertEqual(self.load(), {})

    def test_broken_settings_file_is_left_alone(self):
        self.settings.write_text('{ not json', encoding='utf-8')
        with self.assertRaises(self.setup.SetupError):
            self.setup.disable_autoload(self.config, out=self.lines.append)
        self.assertEqual(self.settings.read_text(encoding='utf-8'), '{ not json')

    def test_on_does_nothing(self):
        # 記憶の部分（one-memory から写したもの）に、旧方式の登録の部品は残っているが、--claude-autoload on は何もしない
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config))
        done = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / 'setup.py'), '--claude-autoload', 'on'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(self.settings.exists())
        self.assertFalse((self.config / 'personal-work-agent').exists())

    def test_cli_off_uses_claude_config_dir(self):
        self.write_old()
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config))
        for _ in range(2):  # 2回目は何も無くても成功する
            done = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / 'setup.py'), '--claude-autoload', 'off'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertFalse(self.setup.autoload_status(self.config))


if __name__ == '__main__':
    unittest.main()
