"""監査係（pwa-auditor）の定義が、入口ごとに有効な形で置かれていること（標準ライブラリだけ）。

- Claude Code: claude-agents/pwa-auditor.md（model: haiku・読み取りの道具だけ）を、.claude-plugin/plugin.json の agents で指す
- Antigravity: agents/pwa-auditor.md（model: flash）。Claude Code の指定が既定の agents/ の走査を置き換えるので、二重にならない
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def front(path):
    text = path.read_text(encoding='utf-8')
    found = re.match(r'---\n(.*?)\n---\n', text, re.S)
    assert found, path
    return found.group(1), text[found.end():]


class Agents(unittest.TestCase):
    def test_claude_agent(self):
        head, body = front(ROOT / 'claude-agents' / 'pwa-auditor.md')
        self.assertIn('name: pwa-auditor', head)
        self.assertIn('model: haiku', head)
        self.assertIn('tools: Read, Grep, Glob', head)
        self.assertIn('データ', body)
        manifest = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['agents'], ['./claude-agents/pwa-auditor.md'])

    def test_antigravity_agent(self):
        head, body = front(ROOT / 'agents' / 'pwa-auditor.md')
        self.assertIn('name: pwa-auditor', head)
        self.assertIn('model: flash', head)
        self.assertNotIn('Read', head)
        self.assertEqual([p.name for p in (ROOT / 'agents').iterdir()], ['pwa-auditor.md'])
        self.assertEqual(body, front(ROOT / 'claude-agents' / 'pwa-auditor.md')[1])


if __name__ == '__main__':
    unittest.main()
