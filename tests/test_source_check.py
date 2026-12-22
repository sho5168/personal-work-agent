"""応答の終わりの出典の点検（source_check.py）の試験（標準ライブラリだけ）。仮の HOME・仮の記録で動かす。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import source_check  # noqa: E402
import upkeep_rules  # noqa: E402

ANSWER = '調べた結果、この製品の価格は来月から上がります。' * 6
HOSTS = ('claude-code', 'codex')


def user(text, prompt_id='p1'):
    return {'type': 'user', 'promptId': prompt_id, 'message': {'role': 'user', 'content': text}}


def tool(name='WebSearch', kind='tool_use', **extra):
    row = {'type': 'assistant', 'message': {'content': [{'type': kind, 'name': name, 'input': {}}]}}
    row.update(extra)
    return row


def event(kind, turn=None, **data):
    data['type'] = kind
    if turn:
        data['turn_id'] = turn
    return {'type': 'event_msg', 'payload': data}


def codex_rows(prompt='価格を調べて', turn='t1', search=True):
    rows = [event('task_started', turn),
            event('item_completed', turn, item={'type': 'UserMessage', 'content': [{'type': 'text', 'text': prompt}]})]
    if search:
        rows.append(event('item_completed', turn, item={'type': 'WebSearch', 'id': 'ws1'}))
    return rows


def rows_for(host, prompt='価格を調べて', search=True):
    if host == 'codex':
        return codex_rows(prompt, search=search)
    return [user(prompt)] + ([tool()] if search else [])


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def payload(self, rows, **changes):
        path = self.base / 'transcript.jsonl'
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        data = {'hook_event_name': 'Stop', 'stop_hook_active': False, 'last_assistant_message': ANSWER,
                'transcript_path': str(path), 'turn_id': 't1'}
        data.update(changes)
        return data

    def blocked(self, host, rows, **changes):
        out = source_check.hook_output(host, self.payload(rows, **changes))
        if out is None:
            return False
        self.assertEqual(json.loads(out), {'decision': 'block', 'reason': source_check.REASON})
        return True


class SourceCheckTests(Base):
    def test_blocks_research_without_source(self):
        self.assertGreaterEqual(len(ANSWER), source_check.MIN_ANSWER)
        for host in HOSTS:
            with self.subTest(host):
                self.assertTrue(self.blocked(host, rows_for(host)))

    def test_passes(self):
        cases = {
            'link': {'last_assistant_message': ANSWER + ' https://example.com/a'},
            'codex cite': {'last_assistant_message': ANSWER + '\ue200cite\ue202turn0search0\ue201'},
            'bracket cite': {'last_assistant_message': ANSWER + '【3†L1-L4】'},
            '未確認': {'last_assistant_message': ANSWER + '発売日は未確認。'},
            'unverified': {'last_assistant_message': ANSWER + ' Unverified.'},
            'short': {'last_assistant_message': 'どの製品ですか？'},
            'no message': {'last_assistant_message': None},
            'already sent back': {'stop_hook_active': True},
            'missing transcript': {'transcript_path': str(self.base / 'none.jsonl')},
            'no transcript path': {'transcript_path': None},
        }
        for host in HOSTS:
            for name, changes in cases.items():
                with self.subTest(host=host, case=name):
                    self.assertFalse(self.blocked(host, rows_for(host), **changes))
            with self.subTest(host=host, case='stop_hook_active missing'):
                data = self.payload(rows_for(host))
                del data['stop_hook_active']
                self.assertIsNone(source_check.hook_output(host, data))
            with self.subTest(host=host, case='no search'):
                self.assertFalse(self.blocked(host, rows_for(host, search=False)))
            with self.subTest(host=host, case='broken transcript'):
                data = self.payload([])
                Path(data['transcript_path']).write_bytes(b'{broken\n[1]\n\xff\xfe\n')
                self.assertIsNone(source_check.hook_output(host, data))
        for host in ('cursor', 'antigravity'):
            with self.subTest(host):
                self.assertFalse(self.blocked(host, rows_for('claude-code')))
        self.assertIsNone(source_check.hook_output('codex', None))

    def test_search_only_in_an_earlier_turn(self):
        self.assertFalse(self.blocked('claude-code', rows_for('claude-code') + [user('ありがとう', 'p2')]))
        self.assertFalse(self.blocked('codex', codex_rows(turn='t0') + codex_rows(search=False)))

    def test_scheduled_run(self):
        request = upkeep_rules.SCHEDULES[0]['request']
        for host in HOSTS:
            with self.subTest(host):
                self.assertFalse(self.blocked(host, rows_for(host, prompt=request)))

    def test_claude_rows(self):
        start = [user('調べて')]
        result = user([{'type': 'tool_result', 'content': 'x'}], 'p1')
        self.assertTrue(self.blocked('claude-code', start + [tool('WebFetch'), result]))
        self.assertTrue(self.blocked('claude-code', start + [tool('web_search', 'server_tool_use')]))
        self.assertFalse(self.blocked('claude-code', start + [tool(isSidechain=True)]))
        self.assertFalse(self.blocked('claude-code', start + [tool('Read')]))
        self.assertTrue(self.blocked('claude-code', start + [tool(), user('価格もね', 'p1')]))   # 回の途中で足された言葉

    def test_codex_rows(self):
        call = {'type': 'response_item', 'payload': {'type': 'web_search_call'}}
        old = [event('task_started', 't1'), event('user_message', message='調べて'), call]
        self.assertTrue(self.blocked('codex', old))
        self.assertFalse(self.blocked('codex', old, turn_id='t9'))
        self.assertFalse(self.blocked('codex', old, turn_id=None))
        self.assertFalse(self.blocked('codex', old + [event('task_started', 't2')], turn_id='t2'))

    def test_turn_start_beyond_the_tail(self):
        filler = {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'x' * 500}]}}
        with mock.patch.object(source_check, 'TAIL_BYTES', 1000):
            self.assertTrue(self.blocked('claude-code', [user(upkeep_rules.SCHEDULES[0]['request']), filler, filler, tool()]))
            self.assertFalse(self.blocked('claude-code', [user('調べて'), tool(), filler, filler, filler]))


class HookEndToEndTests(Base):
    def test_hook_py_stop(self):
        env = dict(os.environ, HOME=str(self.base), USERPROFILE=str(self.base))
        for name in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME'):
            env.pop(name, None)
        for host in HOSTS:
            for changes, expected in (({}, True), ({'stop_hook_active': True}, False)):
                with self.subTest(host=host, expected=expected):
                    done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'hook.py'), 'stop', '--host', host],
                                          input=json.dumps(self.payload(rows_for(host), **changes)).encode('utf-8'),
                                          stdout=subprocess.PIPE, env=env, timeout=30)
                    self.assertEqual(done.returncode, 0)
                    out = done.stdout.decode('utf-8')
                    if expected:
                        self.assertEqual(json.loads(out)['decision'], 'block')
                    else:
                        self.assertEqual(out, '')


if __name__ == '__main__':
    unittest.main()
