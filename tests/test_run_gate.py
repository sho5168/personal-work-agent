"""空振りの番人（scripts/run_gate.py）の確認（標準ライブラリだけ・仮の HOME・仮の記憶フォルダ）。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import diary_backfill  # noqa: E402
import run_gate  # noqa: E402
import upkeep_rules  # noqa: E402

HOUR = 3600


def touch(path, text='x\n', when=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    if when is not None:
        os.utime(str(path), (when, when))
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.home = self.base / 'home'
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        self.config = self.home / '.work-agent' / 'config.json'
        self.claude = self.home / '.claude'
        patcher = mock.patch.dict(os.environ, {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config),
                                               'WORK_AGENT_VAULT': str(self.vault), 'WORK_AGENT_HOST': 'claude-code', 'CLAUDE_CONFIG_DIR': str(self.claude)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.now = time.time()
        self.before = self.now - 5 * HOUR      # 前回の実行
        self.old = self.before - 2 * HOUR      # 前回より前の更新

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run_gate.main(list(args))
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())


class Dreaming(Base):
    def mark(self, at=None):
        state = self.config.parent / 'dreaming.json'
        at = at if at is not None else self.before
        diary_backfill.mark_done(datetime.fromtimestamp(at).date(), state)
        os.utime(str(state), (at, at))
        return state

    def test_no_record_runs(self):
        result = self.run_cli('check', 'dreaming')
        self.assertEqual((result['contract'], result['run']), ('run_gate/1', True))
        self.assertIn('記録が無い', result['reason'])

    def test_nothing_new_skips(self):
        touch(self.vault / 'diary' / '2026-12-01.md', when=self.old)
        touch(self.vault / 'index.md', when=self.old)
        touch(self.vault / '.agent' / 'build' / 'map.md')          # 作り物は見ない
        touch(self.vault / 'archive' / 'x.md')                      # 掃除の移し先は見ない
        self.mark()
        self.assertFalse(self.run_cli('check', 'dreaming')['run'])

    def test_new_diary_or_ledger_runs(self):
        self.mark()
        touch(self.vault / 'diary' / '2026-12-02.md', when=self.now)
        self.assertTrue(self.run_cli('check', 'dreaming')['run'])
        (self.vault / 'diary' / '2026-12-02.md').unlink()
        touch(self.vault / 'ledger' / '2026-12' / 'pc.md', when=self.now - 600)
        self.assertTrue(self.run_cli('check', 'dreaming')['run'])

    def diary(self, *rows):
        day = datetime.fromtimestamp(self.now - 60)
        line = ['- %s %s' % (day.strftime('%H:%M'), row) if not row.startswith('- ') else row for row in rows]
        touch(self.vault / 'diary' / (day.strftime('%Y-%m-%d') + '.md'), '## ログ\n' + '\n'.join(line) + '\n', when=self.now)

    def test_scheduled_run_records_are_not_new_material(self):
        self.mark()
        self.diary('メールの確認 — 要対応0件', 'ブリーフィングの配信 — 予定2件')
        self.assertFalse(self.run_cli('check', 'dreaming')['run'])
        for row in ('記憶整理の仕組みを相談した話', '[不満] メールの確認が遅い'):
            self.diary('メールの確認 — 要対応0件', row if row.startswith('[') else '週報 — ' + row)
            self.assertTrue(self.run_cli('check', 'dreaming')['run'], row)

    def test_ledger_run_records_are_not_new_material(self):
        self.mark()
        stamp = datetime.fromtimestamp(self.now - 60).strftime('%Y-%m-%d %H:%M')
        row = '- %s log %s メールの確認 — 要対応0件 ^abc123\n' % (stamp, stamp[11:])
        touch(self.vault / 'ledger' / '2026-12' / 'pc.md', row, when=self.now)
        self.assertFalse(self.run_cli('check', 'dreaming')['run'])
        touch(self.vault / 'ledger' / '2026-12' / 'pc.md', row + '- %s decision [仕事] 火曜に変更 ^def456\n' % stamp, when=self.now)
        self.assertTrue(self.run_cli('check', 'dreaming')['run'])

    def test_own_writes_just_after_the_last_run_do_not_count(self):
        self.mark()
        touch(self.vault / 'diary' / '2026-12-02.md', when=self.before + 60)
        self.assertFalse(self.run_cli('check', 'dreaming')['run'])

    def test_new_conversation_runs_but_scheduled_ones_do_not(self):
        self.mark()
        log = self.claude / 'projects' / 'p' / 's.jsonl'
        entry = {'type': 'user', 'sessionId': 's', 'timestamp': '2026-12-01T00:00:00Z', 'message': {'role': 'user', 'content': upkeep_rules.SCHEDULES[0]['request']}}
        touch(log, json.dumps(entry, ensure_ascii=False) + '\n', when=self.now)
        self.assertFalse(self.run_cli('check', 'dreaming')['run'])
        entry['message']['content'] = '普通の依頼'
        touch(log, json.dumps(entry, ensure_ascii=False) + '\n', when=self.now)
        self.assertTrue(self.run_cli('check', 'dreaming')['run'])

    def test_a_week_without_running_forces_a_run(self):
        self.mark(at=self.now - 8 * 24 * HOUR)
        self.assertTrue(self.run_cli('check', 'dreaming')['run'])

    def test_unreadable_or_missing_vault_runs(self):
        self.mark()
        self.assertTrue(self.run_cli('check', 'dreaming', '--vault', str(self.base / 'nothing'))['run'])

    def test_slow_scan_runs(self):
        self.mark()
        touch(self.vault / 'diary' / 'a.md', when=self.old)
        with mock.patch.object(run_gate, 'SCAN_SECONDS', -1):
            self.assertTrue(self.run_cli('check', 'dreaming')['run'])

    def test_unexpected_failure_runs_and_exit_is_zero(self):
        with mock.patch.object(run_gate, 'check_dreaming', side_effect=RuntimeError('boom')):
            self.assertTrue(self.run_cli('check', 'dreaming')['run'])
        self.assertTrue(self.run_cli('check', 'nonsense')['run'])    # 引数の誤りでも落とさない

    def test_does_not_write_into_the_vault_or_state(self):
        self.mark()
        touch(self.vault / 'diary' / 'a.md', when=self.old)
        snapshot = sorted(str(p) for p in self.base.rglob('*'))
        self.run_cli('check', 'dreaming')
        self.assertEqual(sorted(str(p) for p in self.base.rglob('*')), snapshot)


class SelfImprovement(Base):
    def test_no_marker_runs_then_mark_done_then_skips_until_new_material(self):
        self.assertTrue(self.run_cli('check', 'self-improvement')['run'])
        touch(self.vault / 'diary' / 'a.md', when=self.old)
        touch(self.vault / 'archive' / 'old' / 'x.md')          # skill-tests 以外の archive は見ない
        result = self.run_cli('mark-done', 'self-improvement')
        self.assertTrue(result['ok'])
        state = self.config.parent / 'self-improvement.json'
        self.assertTrue(state.is_file())
        self.assertFalse((self.vault / 'self-improvement.json').exists())   # 記憶フォルダには書かない
        data = json.loads(state.read_text(encoding='utf-8'))
        stamp = datetime.fromisoformat(data['last_run_at'].replace('Z', '+00:00')).timestamp() - 3600
        data['last_run_at'] = datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        state.write_text(json.dumps(data), encoding='utf-8')
        os.utime(str(self.vault / 'diary' / 'a.md'), (stamp - 600, stamp - 600))
        self.assertFalse(self.run_cli('check', 'self-improvement')['run'])
        touch(self.vault / 'archive' / 'skill-tests' / '2026-12-01-x' / 'result.md', when=self.now)
        self.assertTrue(self.run_cli('check', 'self-improvement')['run'])

    def test_pending_model_review_runs_even_without_new_material(self):
        import model_watch
        run_gate.mark_self_improvement(now=datetime.fromtimestamp(self.before).astimezone())
        self.assertFalse(self.run_cli('check', 'self-improvement')['run'])
        model_watch.record('claude-code', 'claude-opus-5-5')
        model_watch.record('claude-code', 'claude-fable-5-2')
        result = self.run_cli('check', 'self-improvement')
        self.assertTrue(result['run'])
        self.assertIn('モデル', result['reason'])
        model_watch.done()
        self.assertFalse(self.run_cli('check', 'self-improvement')['run'])
        (self.config.parent / 'models.json').write_text('{broken', encoding='utf-8')   # 壊れていても止めない
        self.assertFalse(self.run_cli('check', 'self-improvement')['run'])

    def test_new_review_note_runs(self):
        run_gate.mark_self_improvement(now=datetime.fromtimestamp(self.before).astimezone())
        touch(self.vault / 'review-notes.md', when=self.now)
        self.assertTrue(self.run_cli('check', 'self-improvement')['run'])

    def test_broken_marker_or_old_marker_runs(self):
        state = self.config.parent / 'self-improvement.json'
        touch(state, '{ 壊れた')
        self.assertTrue(self.run_cli('check', 'self-improvement')['run'])
        run_gate.mark_self_improvement(now=datetime.fromtimestamp(self.now - 9 * 24 * HOUR).astimezone())
        self.assertTrue(self.run_cli('check', 'self-improvement')['run'])


if __name__ == '__main__':
    unittest.main()
