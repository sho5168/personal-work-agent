"""公式一覧の検証に合わせた配置の点検（標準ライブラリだけ）。

- 本体のプラグインに Claude Code の command 型フックを置かない（任意の追加プラグイン plugins/memory-boot に分ける）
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
COMPANION = ROOT / 'plugins' / 'memory-boot'


def tracked_or_present(folder):
    return [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts]


class Layout(unittest.TestCase):
    def test_no_claude_hooks_file_at_plugin_root(self):
        self.assertFalse((ROOT / 'hooks' / 'hooks.json').exists())
        # 他の入口のフックは残す
        for relative in ('hooks/codex.json', 'hooks/cursor.json', 'hooks.json'):
            self.assertTrue((ROOT / relative).is_file(), relative)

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


class CompanionPlugin(unittest.TestCase):
    def load(self, path):
        return json.loads(path.read_text(encoding='utf-8'))

    def test_manifest_matches_main_plugin(self):
        main = self.load(ROOT / '.claude-plugin' / 'plugin.json')
        data = self.load(COMPANION / '.claude-plugin' / 'plugin.json')
        self.assertEqual(data['name'], 'personal-work-agent-memory-boot')
        for key in ('version', 'license', 'author', 'repository'):
            self.assertEqual(data[key], main[key], key)
        self.assertTrue(data['description'])

    def test_listed_in_marketplace_with_same_version(self):
        market = self.load(ROOT / '.claude-plugin' / 'marketplace.json')['plugins']
        entry = {p['name']: p for p in market}['personal-work-agent-memory-boot']
        self.assertEqual(entry['source'], './plugins/memory-boot')
        self.assertEqual(entry['version'], self.load(ROOT / '.claude-plugin' / 'plugin.json')['version'])

    def test_hook_runs_the_launcher(self):
        hook = self.load(COMPANION / 'hooks' / 'hooks.json')['hooks']['SessionStart'][0]['hooks'][0]
        self.assertEqual(hook['type'], 'command')
        self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/boot.py', hook['command'])
        self.assertTrue((COMPANION / 'scripts' / 'boot.py').is_file())

    def run_boot(self, env_extra, stdin=b''):
        env = dict(os.environ)
        for key in ('WORK_AGENT_ROOT', 'CLAUDE_CONFIG_DIR'):
            env.pop(key, None)
        env.update(env_extra)
        return subprocess.run([sys.executable, '-X', 'utf8', str(COMPANION / 'scripts' / 'boot.py')], input=stdin,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)

    def test_exits_zero_silently_when_main_plugin_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = self.run_boot({'CLAUDE_CONFIG_DIR': tmp, 'HOME': tmp, 'USERPROFILE': tmp})
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stdout, b'')

    def test_passes_through_main_plugin_output_via_env_root(self):
        done = self.run_boot({'WORK_AGENT_ROOT': str(ROOT), 'WORK_AGENT_VAULT': '', 'WORK_AGENT_MEMORY_BOOT': '0'},
                             stdin=json.dumps({'hook_event_name': 'SessionStart'}).encode('utf-8'))
        self.assertEqual(done.returncode, 0)
        out = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(out['hookSpecificOutput']['hookEventName'], 'SessionStart')

    def test_finds_newest_cached_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            for version, text in (('0.9.0', 'old'), ('0.10.0', 'new')):
                scripts = Path(tmp) / 'plugins' / 'cache' / 'mk' / 'personal-work-agent' / version / 'scripts'
                scripts.mkdir(parents=True)
                (scripts / 'memory_boot.py').write_text('print(%r)\n' % text, encoding='utf-8')
            done = self.run_boot({'CLAUDE_CONFIG_DIR': tmp})
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stdout.decode('utf-8').strip(), 'new')

    def test_finds_marketplace_checkout_only_when_it_is_the_main_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'plugins' / 'marketplaces'
            for folder, name, text in (('a', 'other', 'wrong'), ('b', 'personal-work-agent', 'right')):
                (base / folder / 'scripts').mkdir(parents=True)
                (base / folder / '.claude-plugin').mkdir()
                (base / folder / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'name': name}), encoding='utf-8')
                (base / folder / 'scripts' / 'memory_boot.py').write_text('print(%r)\n' % text, encoding='utf-8')
            done = self.run_boot({'CLAUDE_CONFIG_DIR': tmp})
        self.assertEqual(done.stdout.decode('utf-8').strip(), 'right')


if __name__ == '__main__':
    unittest.main()
