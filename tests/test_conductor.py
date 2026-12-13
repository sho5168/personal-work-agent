"""指揮の1枚（rules/AGENTS.md）が、入口ごとに正しい形で渡ること。仮の HOME で動かし、実際の ~ には触れない。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import conductor  # noqa: E402
import output_format  # noqa: E402

MARK = '[指揮（'


def run_hook(args, stdin, env):
    full = dict(os.environ)
    full.update(env)
    return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'hook.py')] + args, input=stdin.encode('utf-8'),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=full, cwd=str(ROOT))


class Conductor(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        base = Path(self.folder.name)
        self.env = {'WORK_AGENT_CONFIG': str(base / 'none.json'), 'HOME': str(base), 'USERPROFILE': str(base)}

    def tearDown(self):
        self.folder.cleanup()

    def context(self, args, payload):
        done = run_hook(args, json.dumps(payload) if payload is not None else '', self.env)
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        return done.stdout.decode('utf-8')

    def test_mdc_is_in_sync_and_always_applied(self):
        self.assertTrue(conductor.is_current(), '`python -X utf8 scripts/conductor.py --write` で作り直す')
        text = (ROOT / 'rules' / 'personal-work-agent.mdc').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\ndescription: '))
        head = text.split('---')[1]
        self.assertIn('alwaysApply: true', head)
        self.assertEqual(len(head.strip().splitlines()), 2)
        self.assertIn(conductor.source_text().strip(), text)
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'conductor.py'), '--check'], cwd=str(ROOT))
        self.assertEqual(done.returncode, 0)

    def test_cursor_manifest_loads_rules(self):
        data = json.loads((ROOT / '.cursor-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(data.get('rules'), './rules/')

    def test_hook_text_is_compact_and_has_no_duplicated_sections(self):
        text = conductor.hook_text()
        self.assertTrue(text.startswith(MARK))
        self.assertLessEqual(len(text), 1500)
        self.assertNotIn(output_format.INSTRUCTION, text)
        self.assertNotIn('会話の最初に', text)
        for word in ('守ること', '手順書', 'setup'):
            self.assertIn(word, text)

    def test_claude_code_and_codex_get_conductor_and_output_rule_once(self):
        for host, payload in (('claude-code', {'hook_event_name': 'SessionStart'}), ('codex', {'hookEventName': 'SessionStart'})):
            with self.subTest(host=host):
                out = json.loads(self.context(['session-start', '--host', host], payload))
                text = out['hookSpecificOutput']['additionalContext']
                self.assertIn(MARK, text)
                self.assertEqual(text.count(output_format.INSTRUCTION), 1)

    def test_other_entrances_and_print_do_not_get_it(self):
        for host, fmt in (('antigravity', 'antigravity'), ('cursor', 'cursor')):
            with self.subTest(host=host):
                out = self.context(['session-start', '--host', host, '--format', fmt], {})
                self.assertNotIn(MARK, out)
                self.assertIn('出力形式の規則', out)
        for host in ('claude-code', 'codex', 'antigravity', 'cursor'):
            with self.subTest(print=host):
                self.assertNotIn(MARK, self.context(['session-start', '--host', host, '--print'], None))


if __name__ == '__main__':
    unittest.main()
