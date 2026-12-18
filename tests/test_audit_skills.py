"""audit_skills.py（業務スキルかどうかの判定と、設定の節への書き込み）の確認。仮の HOME・仮の記憶フォルダで動かす。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'audit_skills.py'
sys.path.insert(0, str(ROOT / 'scripts'))

import audit_skills  # noqa: E402

SECTION = '## 監査する業務スキル（audit）'


class AuditSkills(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.vault = self.base / 'vault'
        self.vault.mkdir()
        self.home = self.base / 'home'
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.base / 'codex'),
                        WORK_AGENT_VAULT=str(self.vault), WORK_AGENT_CONFIG=str(self.base / 'none.json'))
        self.settings = self.vault / 'settings.md'

    def run_tool(self, *args, expect=0):
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPT)] + [str(a) for a in args],
                              capture_output=True, text=True, encoding='utf-8', env=self.env, cwd=str(self.base), timeout=60)
        self.assertEqual(done.returncode, expect, done.stderr)
        return json.loads(done.stdout) if expect == 0 else done.stderr

    def skill(self, name, front):
        path = self.home / '.claude' / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\nname: %s\n%s---\n本文\n' % (name, front), encoding='utf-8')
        return path

    def test_unknown_when_nothing_decides(self):
        got = self.run_tool('classify', 'weekly-report')
        self.assertEqual(got, {'contract': 'audit_skills/1', 'name': 'weekly-report', 'audit': None, 'source': 'unknown'})

    def test_marker_nested_and_top_level(self):
        for front, want in (('metadata:\n  audit: true\n', True), ('metadata:\n  # 汎用の道具は false\n  audit: false\n', False),
                            ('audit: true\n', True), ('audit: "false"  # 汎用\n', False)):
            with self.subTest(front=front):
                self.skill('mine', front)
                got = self.run_tool('classify', 'mine')
                self.assertEqual((got['audit'], got['source']), (want, 'marker'))

    def test_explicit_path_and_unreadable_marker(self):
        path = self.base / 'elsewhere' / 'SKILL.md'
        path.parent.mkdir()
        path.write_text('---\nname: x\nmetadata:\n  audit: true\n---\n', encoding='utf-8')
        self.assertEqual(self.run_tool('classify', 'x', '--skill-md', path)['source'], 'marker')
        path.write_text('---\nname: x\nmetadata:\n  audit: maybe\n---\n', encoding='utf-8')
        self.assertEqual(self.run_tool('classify', 'x', '--skill-md', path)['source'], 'unknown')
        self.assertEqual(self.run_tool('classify', 'x', '--skill-md', self.base / 'nothing.md')['source'], 'unknown')

    def test_order_marker_then_settings_then_unknown(self):
        self.settings.write_text('# 設定\n\n%s\n\n- （例）sample: する\n- monthly: する\n- tool: しない\n- both: しない\n' % SECTION, encoding='utf-8')
        got = self.run_tool('classify', 'monthly')
        self.assertEqual((got['audit'], got['source']), (True, 'settings'))
        got = self.run_tool('classify', 'tool')
        self.assertEqual((got['audit'], got['source']), (False, 'settings'))
        self.assertEqual(self.run_tool('classify', 'sample')['source'], 'unknown')   # 「（例」の行は使わない
        self.skill('both', 'metadata:\n  audit: true\n')
        got = self.run_tool('classify', 'both')
        self.assertEqual((got['audit'], got['source']), (True, 'marker'))   # 印が先

    def test_vault_skills_folder_is_searched(self):
        path = self.vault / 'skills' / 'in-vault' / 'SKILL.md'
        path.parent.mkdir(parents=True)
        path.write_text('---\nname: in-vault\nmetadata:\n  audit: true\n---\n', encoding='utf-8')
        self.assertEqual(self.run_tool('classify', 'in-vault')['source'], 'marker')

    def test_shipped_skills_are_never_business_skills(self):
        for name in ('setup', 'work', 'skill-template', 'audit-skill-run', 'dream'):
            got = self.run_tool('classify', name)
            self.assertEqual((got['audit'], got['source']), (False, 'shipped'), name)
        self.settings.write_text('%s\n\n- setup: する\n' % SECTION, encoding='utf-8')
        self.assertEqual(self.run_tool('classify', 'setup')['source'], 'shipped')

    def test_no_vault_is_unknown_not_an_error(self):
        self.env['WORK_AGENT_VAULT'] = str(self.base / 'missing')
        self.assertEqual(self.run_tool('classify', 'weekly-report')['source'], 'unknown')

    def test_set_creates_the_section_and_is_idempotent(self):
        original = '# 設定\n\n## 口調と呼び方\n\n- 口調：簡潔\n\n---\n\n注意書き\n'
        self.settings.write_text(original, encoding='utf-8')
        first = self.run_tool('set', 'monthly', 'on')
        self.assertEqual((first['audit'], first['written']), (True, True))
        self.assertEqual(first['contract'], 'audit_skills/1')
        text = self.settings.read_text(encoding='utf-8')
        self.assertIn(SECTION + '\n', text)
        self.assertIn('- monthly: する\n', text)
        self.assertLess(text.index(SECTION), text.index('\n---\n'))   # 末尾の区切り線の手前
        self.assertIn('- 口調：簡潔\n', text)
        backups = list((self.vault / 'archive' / 'migrations').rglob('settings.md'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding='utf-8'), original)
        second = self.run_tool('set', 'monthly', 'on')
        self.assertFalse(second['written'])
        self.assertEqual(self.settings.read_text(encoding='utf-8'), text)
        self.assertEqual(len(list((self.vault / 'archive' / 'migrations').rglob('settings.md'))), 1)

    def test_set_updates_and_adds_lines_without_touching_the_rest(self):
        self.settings.write_text('# 設定\n\n%s\n\n説明の文。\n\n- （例）sample: する\n- a: する\n- b: しない\n\n## 次の節\n\n- a: 関係ない\n' % SECTION,
                                 encoding='utf-8', newline='\n')
        self.run_tool('set', 'a', 'off')
        self.run_tool('set', 'c', 'on')
        text = self.settings.read_text(encoding='utf-8')
        self.assertIn('- a: しない\n- b: しない\n- c: する\n\n## 次の節', text)
        self.assertIn('- a: 関係ない', text)
        self.assertIn('説明の文。', text)
        self.assertEqual(text.count('- a: '), 2)
        self.assertEqual(self.run_tool('classify', 'a')['audit'], False)
        self.assertEqual(self.run_tool('classify', 'c')['audit'], True)

    def test_set_without_settings_file_and_keeps_crlf(self):
        self.run_tool('set', 'first', 'off')
        self.assertIn('- first: しない', self.settings.read_text(encoding='utf-8'))
        self.assertFalse((self.vault / 'archive').exists())   # 控える元が無い
        self.settings.write_bytes(('# 設定\r\n\r\n%s\r\n\r\n- a: する\r\n' % SECTION).encode('utf-8'))
        self.run_tool('set', 'b', 'on')
        raw = self.settings.read_bytes().decode('utf-8')
        self.assertIn('- b: する\r\n', raw)
        self.assertNotIn('\r\r', raw)
        self.assertEqual(raw.count('\n'), raw.count('\r\n'))

    def test_set_rejects_bad_names_and_missing_vault(self):
        self.run_tool('set', 'bad:name', 'on', expect=2)
        self.run_tool('set', '', 'on', expect=2)
        self.env['WORK_AGENT_VAULT'] = str(self.base / 'missing')
        self.run_tool('set', 'x', 'on', expect=2)

    def test_japanese_names(self):
        self.run_tool('set', '月次報告', 'on')
        got = self.run_tool('classify', '月次報告')
        self.assertEqual((got['audit'], got['source']), (True, 'settings'))


if __name__ == '__main__':
    unittest.main()
