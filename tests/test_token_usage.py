"""トークンの使用量の集計（scripts/token_usage.py）と、活動レポートの節の確認（標準ライブラリだけ・仮の HOME）。"""
import contextlib
import io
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

import token_usage  # noqa: E402
import upkeep_rules  # noqa: E402

FIRST, LAST = date(2026, 11, 20), date(2026, 11, 30)
IN_RANGE = '2026-11-25T12:00:00Z'
BEFORE = '2026-11-01T12:00:00Z'


def jl(path, entries, garbage=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(e, ensure_ascii=False) for e in entries]
    if garbage:
        lines[1:1] = ['{ これは壊れた行', '[1, 2]', '']
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def claude_turn(stamp, message_id, inp, out, create=0, read=0, session='s1', tool=None):
    content = [{'type': 'text', 'text': '答え'}]
    if tool:
        content.append({'type': 'tool_use', 'name': 'Skill', 'input': {'skill': tool}})
    return {'type': 'assistant', 'sessionId': session, 'timestamp': stamp, 'requestId': 'r' + message_id,
            'message': {'id': message_id, 'content': content,
                        'usage': {'input_tokens': inp, 'output_tokens': out, 'cache_creation_input_tokens': create, 'cache_read_input_tokens': read}}}


def claude_prompt(text, session='s1'):
    return {'type': 'user', 'sessionId': session, 'timestamp': IN_RANGE, 'message': {'role': 'user', 'content': text}}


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


class ClaudeCounting(Base):
    def test_counts_dedupes_and_ignores_garbage_and_out_of_range(self):
        jl(self.claude / 'projects' / 'p' / 'a.jsonl', [
            claude_prompt('普通の依頼'),
            claude_turn(IN_RANGE, 'm1', 10, 20, 30, 40),
            claude_turn(IN_RANGE, 'm1', 10, 20, 30, 40),      # 同じ message.id（再開の写し）は1回
            claude_turn(BEFORE, 'm2', 1000, 1000),            # 期間の外
            claude_turn(IN_RANGE, 'm3', 1, 2),
        ])
        result = token_usage.collect(FIRST, LAST)
        host = result['hosts']['claude-code']
        self.assertEqual(result['contract'], 'token_usage/1')
        self.assertEqual(host['tokens'], {'input': 11, 'output': 22, 'cache_creation': 30, 'cache_read': 40, 'total': 103})
        self.assertEqual(host['sessions'], 1)
        self.assertEqual(host['scheduled'], [])
        self.assertEqual(result['hosts']['antigravity']['available'], False)
        self.assertIn('不明', result['hosts']['antigravity']['reason'])

    def test_skill_and_scheduled_attribution(self):
        jl(self.claude / 'projects' / 'p' / 'a.jsonl', [
            claude_prompt('<command-name>/weekly-report</command-name>', 'a'), claude_turn(IN_RANGE, 'a1', 100, 0, session='a')])
        jl(self.claude / 'projects' / 'p' / 'b.jsonl', [
            claude_prompt('普通', 'b'), claude_turn(IN_RANGE, 'b1', 50, 0, session='b', tool='mail-check')])
        jl(self.claude / 'projects' / 'p' / 'c.jsonl', [
            claude_prompt(upkeep_rules.SCHEDULES[0]['request'], 'c'), claude_turn(IN_RANGE, 'c1', 7, 0, session='c')])
        old = [o['value'] for o in upkeep_rules.SCHEDULES[0]['old'] if o['kind'] == 'request'][0]
        jl(self.claude / 'projects' / 'p' / 'd.jsonl', [claude_prompt(old, 'd'), claude_turn(IN_RANGE, 'd1', 3, 0, session='d')])
        jl(self.claude / 'projects' / 'p' / 'e.jsonl', [claude_prompt('<command-name>/clear</command-name>', 'e'), claude_turn(IN_RANGE, 'e1', 1, 0, session='e')])
        host = token_usage.collect(FIRST, LAST)['hosts']['claude-code']
        self.assertEqual({r['name']: r['tokens'] for r in host['skills']}, {'weekly-report': 100, 'mail-check': 50})
        self.assertEqual(host['scheduled'], [{'id': 'memory-tidy', 'name': '記憶整理', 'tokens': 10, 'runs': 2}])

    def test_old_files_are_not_opened(self):
        path = self.claude / 'projects' / 'p' / 'old.jsonl'
        jl(path, [claude_turn(IN_RANGE, 'x1', 5, 5)])
        os.utime(str(path), (1_000_000_000, 1_000_000_000))
        self.assertEqual(token_usage.collect(FIRST, LAST)['hosts']['claude-code']['tokens']['total'], 0)

    def test_missing_logs_are_reported_not_raised(self):
        result = token_usage.collect(FIRST, LAST)
        self.assertFalse(result['hosts']['claude-code']['available'])
        self.assertFalse(result['hosts']['codex']['available'])
        self.assertFalse(token_usage.has_data(result))
        self.assertEqual(token_usage.html_section(result), '')


class CodexCounting(Base):
    def usage(self, stamp, inp, cached, out):
        return {'timestamp': stamp, 'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {
            'total_token_usage': {'input_tokens': inp, 'cached_input_tokens': cached, 'output_tokens': out, 'reasoning_output_tokens': 0, 'total_tokens': inp + out}}}}

    def test_takes_the_last_total_and_subtracts_the_part_before_the_period(self):
        user = {'timestamp': BEFORE, 'type': 'event_msg', 'payload': {'type': 'user_message', 'message': upkeep_rules.SCHEDULES[2]['request']}}
        jl(self.codex / 'sessions' / '2026' / '11' / '25' / 'rollout-a.jsonl', [
            user, self.usage(BEFORE, 100, 40, 10), self.usage(IN_RANGE, 300, 100, 50), self.usage(IN_RANGE, 500, 200, 80),
            {'timestamp': IN_RANGE, 'type': 'event_msg', 'payload': {'type': 'token_count', 'info': None}}])
        jl(self.codex / 'sessions' / '2026' / '11' / '25' / 'rollout-b.jsonl', [
            {'timestamp': IN_RANGE, 'type': 'event_msg', 'payload': {'type': 'user_message', 'message': 'x <skill><name>pdf-fill</name></skill>'}},
            self.usage(IN_RANGE, 50, 0, 5)])
        host = token_usage.collect(FIRST, LAST)['hosts']['codex']
        # a: 最後の累計（キャッシュを除く入力 300・キャッシュ 200・出力 80）から、期間の前（同 60・40・10）を引く。b は全部が期間の中
        self.assertEqual(host['tokens'], {'input': 300 - 60 + 50, 'output': 80 - 10 + 5, 'cache_creation': 0, 'cache_read': 200 - 40, 'total': 290 + 75 + 160})
        self.assertEqual(host['scheduled'][0]['id'], 'self-improve')
        self.assertEqual(host['skills'][0]['name'], 'pdf-fill')


class Period(unittest.TestCase):
    def test_periods(self):
        today = date(2026, 12, 16)   # 水曜
        self.assertEqual(token_usage.period('last', today=today), (date(2026, 12, 7), date(2026, 12, 13)))
        self.assertEqual(token_usage.period('this', today=today), (date(2026, 12, 14), date(2026, 12, 20)))
        self.assertEqual(token_usage.period(month='last', today=today), (date(2026, 11, 1), date(2026, 11, 30)))
        self.assertEqual(token_usage.period(since='2026-12-01', until='2026-12-03', today=today), (date(2026, 12, 1), date(2026, 12, 3)))
        with self.assertRaises(ValueError):
            token_usage.period(since='2026-12-05', until='2026-12-03')
        with self.assertRaises(ValueError):
            token_usage.period(since='ひどい')


class Report(Base):
    def test_text_and_html_section_and_cli(self):
        jl(self.claude / 'projects' / 'p' / 'a.jsonl', [claude_prompt('<command-name>/x<y</command-name>', 'a'), claude_turn(IN_RANGE, 'a1', 12000, 0, session='a')])
        result = token_usage.collect(FIRST, LAST)
        text = token_usage.render_text(result)
        self.assertIn('Claude Code: 合計 1.2万', text)
        self.assertIn('Antigravity', text)
        section = token_usage.html_section(result)
        self.assertIn('トークンの使用量', section)
        self.assertNotIn('<y', section)   # 値は HTML として出さない
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(token_usage.main(['--since', '2026-11-20', '--until', '2026-11-30', '--json']), 0)
        self.assertEqual(json.loads(out.getvalue())['contract'], 'token_usage/1')

    def test_activity_report_gets_the_section_only_when_data_exists(self):
        import ai_usage
        vault = self.home / 'vault'
        (vault / 'diary').mkdir(parents=True)
        out = self.home / 'r' / 'report.html'
        summary = ai_usage.run(date(2026, 11, 23), out=out, vault=str(vault))
        self.assertNotIn('トークンの使用量', out.read_text(encoding='utf-8'))
        self.assertNotIn('tokens', summary)
        jl(self.claude / 'projects' / 'p' / 'a.jsonl', [claude_prompt('依頼', 'a'), claude_turn(IN_RANGE, 'a1', 5, 5, session='a')])
        summary = ai_usage.run(date(2026, 11, 23), out=out, vault=str(vault))
        html = out.read_text(encoding='utf-8')
        self.assertIn('トークンの使用量', html)
        self.assertLess(html.index('トークンの使用量'), html.index('class="foot"'))
        self.assertEqual(summary['tokens'], {'claude-code': 10})


if __name__ == '__main__':
    unittest.main()
