"""覚え忘れの点検（memory_check.py）の試験。仮の記憶フォルダ・仮の記録で動かす。"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_source_check import Base, codex_rows, event, upkeep_rules, user  # noqa: E402

import memory_boot  # noqa: E402
import memory_check  # noqa: E402

VAULT = Path('/tmp/Agent Memory')


def call(name, **data):
    return {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': name, 'input': data}]}}


class MemoryCheckTests(Base):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(memory_boot, 'setup_state', return_value=('ready', VAULT))
        patch.start()
        self.addCleanup(patch.stop)

    def blocked(self, prompt, *calls, host='claude-code', **changes):
        rows = [user(prompt)] + list(calls) if host == 'claude-code' else codex_rows(prompt, search=False) + list(calls)
        out = memory_check.hook_output(host, self.payload(rows, **changes))
        if out is None:
            return False
        self.assertEqual(json.loads(out), {'decision': 'block', 'reason': memory_check.REASON})
        return True

    def test_signals(self):
        for text in ('これ覚えておいて', '覚えて。', '打ち合わせは火曜にします', 'それで決定', '今後は敬語なしで', 'パクチーは苦手',
                     'A社じゃなくてB社だよ', 'それは違うよ', 'Please remember I work remotely', 'from now on reply in English',
                     '来週は休むことにした。ところで天気は？'):
            with self.subTest(text):
                self.assertTrue(memory_check.has_signal(text))
        for text in ('おはよう', '前に話したこと覚えてる？', '今後はどうなる？', 'この2つの違いを教えて', 'これは覚えないで。今後は使わない',
                     'このファイルを直して', 'Do you remember that?'):
            with self.subTest(text):
                self.assertFalse(memory_check.has_signal(text))

    def test_blocks_only_without_a_write(self):
        inside = str(VAULT / 'decisions.md')
        for host in ('claude-code', 'codex'):
            with self.subTest(host):
                self.assertTrue(self.blocked('今後は朝に送って', host=host))
                self.assertFalse(self.blocked('こんにちは', host=host))
        self.assertTrue(self.blocked('覚えて', call('Read', file_path=inside)))
        self.assertTrue(self.blocked('覚えて', call('Write', file_path='/tmp/other.md')))
        self.assertTrue(self.blocked('覚えて', call('Bash', command='cat "%s"' % inside)))
        self.assertTrue(self.blocked('覚えて', call('mcp__Google_Calendar__create_event', title='x')))
        for written in (call('Edit', file_path=inside), call('Bash', command='echo x >> "%s"' % inside),
                        call('Bash', command='python scripts/memory_append.py decision --text x'),
                        call('mcp__Google_Drive__create_file', title='decisions.md')):
            with self.subTest(written=written):
                self.assertFalse(self.blocked('覚えて', written))
        patch = event('item_completed', 't1', item={'type': 'FileChange', 'changes': {inside: {'type': 'update'}}})
        self.assertFalse(self.blocked('覚えて', patch, host='codex'))

    def test_passes(self):
        self.assertFalse(self.blocked('覚えて', stop_hook_active=True))
        self.assertFalse(self.blocked('覚えて', transcript_path=None))
        self.assertFalse(self.blocked(upkeep_rules.SCHEDULES[0]['request'] + ' 今後はこの形で'))
        with mock.patch.object(memory_boot, 'setup_state', return_value=('not_configured', None)):
            self.assertFalse(self.blocked('覚えて'))


if __name__ == '__main__':
    unittest.main()
