"""CHANGELOG.md が、いまの版の項目を持ち、どの版にも「既存ユーザーへの影響」があるかを点検する（標準ライブラリだけ）。"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = ('なし', '自動で移行', '操作が必要（')
IMPACT = re.compile(r'^- 既存ユーザーへの影響:\s*(.+)$', re.M)


def sections():
    text = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    parts = re.split(r'^## ', text, flags=re.M)[1:]
    return {p.splitlines()[0].strip(): p for p in parts}


class Changelog(unittest.TestCase):
    def test_current_version_has_a_section(self):
        version = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
        self.assertIn(version, sections(), 'CHANGELOG.md に「## %s」が無い' % version)

    def test_every_section_states_the_impact(self):
        found = sections()
        self.assertTrue(found)
        for version, body in found.items():
            with self.subTest(version=version):
                m = IMPACT.search(body)
                self.assertIsNotNone(m, '%s に「- 既存ユーザーへの影響:」の行が無い' % version)
                value = m.group(1).strip()
                ok = value in ('なし', '自動で移行') or (value.startswith('操作が必要（') and value.endswith('）'))
                self.assertTrue(ok, '%s の影響欄の値が不正: %s' % (version, value))


if __name__ == '__main__':
    unittest.main()
