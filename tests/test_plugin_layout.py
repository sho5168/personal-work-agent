"""公式一覧の検証に合わせた配置の点検（標準ライブラリだけ）。

- Claude Code のフックは、プラグインの hooks/hooks.json に置く（SessionStart・matcher startup|resume|clear|compact・${CLAUDE_PLUGIN_ROOT}）。追加プラグイン（plugins/）は作らない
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
        # 0.26.0: イベントごとに hook.py を1つだけ（記憶の読み込み・Claude のメモリの点検・案件の手順文は、hook.py が部品として順に動かす）
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]['matcher'], 'startup|resume|clear|compact')
        hook = groups[0]['hooks'][0]
        self.assertEqual(hook['type'], 'command')
        self.assertLessEqual(hook['timeout'], 10)
        command = hook['command']
        self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/hook.py" session-start', command)
        self.assertIn('--host claude-code', command)
        self.assertNotIn('${PLUGIN_ROOT}', command)
        self.assertTrue(command.endswith('|| true'))
        self.assertTrue(command.index('python3 -X utf8') < command.index('py -3 -X utf8') < command.index('python -X utf8'))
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
        for name in ('study_log.py', 'quiz.py'):
            self.assertTrue((ROOT / 'scripts' / name).is_file(), name)




if __name__ == '__main__':
    unittest.main()
