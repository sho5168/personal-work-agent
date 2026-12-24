"""スキル提案の材料: Codex の会話ログの読み取り・依頼の一覧（--topics）・確認メモの出し方の確認（標準ライブラリだけ）。

    python -m unittest discover -s tests
"""
import json
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import growth_report  # noqa: E402
import memory_boot  # noqa: E402
import work_host  # noqa: E402

START = datetime(2026, 11, 20, 1, 0, tzinfo=timezone.utc).timestamp()


def row(seconds, kind, **payload):
    stamp = datetime.fromtimestamp(START + seconds, timezone.utc).isoformat().replace('+00:00', 'Z')
    if kind in ('session_meta', 'turn_context'):
        return {'timestamp': stamp, 'type': kind, 'payload': payload}
    return {'timestamp': stamp, 'type': 'event_msg', 'payload': dict(payload, type=kind)}


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()

    def write(self, relative, rows):
        path = self.base / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


class CodexLog(Folder):
    def turns(self):
        return work_host.activity_turns(START - 60, START + 3600, self.base, 'codex')[0]

    def test_reads_requests_and_answers_and_skips_subagents(self):
        self.write('sessions/2026/11/20/rollout-a.jsonl', [
            row(0, 'session_meta', id='t-1', cwd='/w/x'),
            row(1, 'user_message', message='# Context from my IDE setup:\n...\n## My request for Codex:\n提案書の下書き'),
            row(30, 'agent_message', message='作りました'),
            row(31, 'task_complete')])
        self.write('archived_sessions/rollout-b.jsonl', [
            row(100, 'session_meta', id='t-2', cwd='/w/y'), row(101, 'user_message', message='見積もりの確認')])
        self.write('sessions/2026/11/20/rollout-c.jsonl', [
            row(5, 'session_meta', id='t-3', source={'subagent': 'review'}), row(6, 'user_message', message='内部の依頼')])
        found = self.turns()
        self.assertEqual([(t['thread_id'], t['title'], t['source']) for t in found],
                         [('t-1', '提案書の下書き', 'codex'), ('t-2', '見積もりの確認', 'codex')])
        self.assertEqual((found[0]['status'], found[0]['cwd'], found[0]['assistant_text']), ('completed', '/w/x', '作りました'))

    def test_unknown_format_is_reported(self):
        self.write('sessions/rollout-z.jsonl', [{'kind': 'something'}])
        with self.assertRaises(work_host.HostError):
            self.turns()


class Topics(Folder):
    def test_topics_include_one_off_requests(self):
        self.write_diary('2026-11-18', '- 10:00〜10:30（文章・資料） A社向けの提案資料 — 作成')
        self.write_diary('2026-11-19', '- 10:00〜10:30（文章・資料） 提案書の下書き — 作成')
        today = date(2026, 11, 20)
        self.assertNotIn('topics', growth_report.build(self.base, today))
        report = growth_report.build(self.base, today, topics=True)
        self.assertEqual([t['topic'] for t in report['topics']], ['提案書の下書き', 'A社向けの提案資料'])
        self.assertEqual(report['repeated_requests'], [])

    def write_diary(self, day, line):
        path = self.base / 'diary' / (day + '.md')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# %s\n\n## ログ\n%s\n' % (day, line), encoding='utf-8')


class ReviewNotes(Folder):
    def test_the_weekly_proposal_is_not_pushed_out(self):
        notes = ''.join('- 2026-11-20 [確認] 件%d — 未解決\n' % i for i in range(5))
        notes += '- 2026-11-13 [提案] スキル提案: 新しく作る — 提案書の下書き — 未解決\n'
        (self.base / 'review-notes.md').write_text(notes, encoding='utf-8')
        text = memory_boot.review_summary(self.base)
        self.assertIn('未解決 6 件', text)
        self.assertIn('[提案] スキル提案', text)


if __name__ == '__main__':
    unittest.main()
