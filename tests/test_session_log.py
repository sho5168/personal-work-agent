"""会話ログの読み方（scripts/session_log.py）の確認と、活動レポートにトークンの欄を載せないことの確認（標準ライブラリだけ・仮の HOME）。"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import session_log  # noqa: E402
import upkeep_rules  # noqa: E402

def jl(path, entries, garbage=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(e, ensure_ascii=False) for e in entries]
    if garbage:
        lines[1:1] = ['{ これは壊れた行', '[1, 2]', '']
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def claude_prompt(text, session='s1'):
    return {'type': 'user', 'sessionId': session, 'timestamp': '2026-11-25T12:00:00Z', 'message': {'role': 'user', 'content': text}}


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.home = Path(self.folder.name).resolve() / 'home'
        self.claude = self.home / '.claude'
        self.codex = self.home / '.codex'
        patcher = mock.patch.dict(os.environ, {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'CLAUDE_CONFIG_DIR': str(self.claude),
                                               'CODEX_HOME': str(self.codex), 'WORK_AGENT_CONFIG': str(self.home / 'none.json')})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.home.mkdir(parents=True)


class Helpers(unittest.TestCase):
    def test_scheduled_request_is_recognised_including_old_text(self):
        item = upkeep_rules.SCHEDULES[0]
        old = [o['value'] for o in item['old'] if o['kind'] == 'request'][0]
        for request in (item['request'], old):
            self.assertEqual(session_log.match_schedule(request + ' 続き'), (item['id'], item['name']))
        self.assertIsNone(session_log.match_schedule('普通の依頼'))
        self.assertIsNone(session_log.match_schedule(None))

    def test_prompt_text_skips_tool_results(self):
        self.assertEqual(session_log.prompt_text({'content': [{'type': 'text', 'text': '依頼'}]}), '依頼')
        self.assertIsNone(session_log.prompt_text({'content': [{'type': 'tool_result'}]}))


class JsonLines(Base):
    def test_broken_lines_and_missing_files_are_skipped(self):
        path = self.home / 'a.jsonl'
        jl(path, [{'a': 1}, {'a': 2}])
        self.assertEqual([e['a'] for e in session_log.json_lines(path)], [1, 2])
        self.assertEqual(list(session_log.json_lines(self.home / 'none.jsonl')), [])


class Report(Base):
    def test_activity_report_has_no_token_section(self):
        import ai_usage
        vault = self.home / 'vault'
        (vault / 'diary').mkdir(parents=True)
        out = self.home / 'r' / 'report.html'
        jl(self.claude / 'projects' / 'p' / 'a.jsonl', [claude_prompt('依頼', 'a')])
        summary = ai_usage.run(date(2026, 11, 23), out=out, vault=str(vault))
        self.assertNotIn('トークン', out.read_text(encoding='utf-8'))
        self.assertNotIn('tokens', summary)


if __name__ == '__main__':
    unittest.main()
