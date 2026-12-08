"""フックの点検（仮の HOME。標準ライブラリだけ）。"""
import io
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import HomeCase, topic, ROOT

import memory_hook as hook


def healthy(case):
    case.write('MEMORY.md', '- [A](a.md) note\n')
    case.write('a.md', topic('a', 'desc a', 'user', 'unique alpha content'))


def broken(case):
    case.write('MEMORY.md', '- [Gone](gone.md) x\n')
    case.write('a.md', topic('a', 'd', 'user', 'alpha'))


def hard(case):
    case.write('MEMORY.md', ''.join('- [T%d](t%d.md) x\n' % (i, i) for i in range(230)))


class HookCase(HomeCase):
    sequence = 0

    def event(self, **extra):
        # 呼ぶたびに別の session_id（同じ session_id は二重実行の防止で2回目が黙るため）
        HookCase.sequence += 1
        data = {'cwd': '/work/demo', 'session_id': 's%d' % HookCase.sequence}
        data.update(extra)
        return data

    def setUp(self):
        HomeCase.setUp(self)
        # cwd /work/demo -> demo と対応させるため、フォルダ名を合わせる
        target = self.config / 'projects' / '-work-demo'
        (self.config / 'projects' / 'demo').rename(target)
        self.memory = target / 'memory'

    def run_hook(self, args, stdin, now=None):
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', io.StringIO(stdin)), mock.patch.object(sys, 'stdout', out):
            code = hook.main(args)
        self.assertEqual(code, 0)
        return out.getvalue()

    def start(self, event=None):
        return self.run_hook(['session-start'], json.dumps(event or self.event()))

    def state(self):
        return json.loads((self.config / 'memory-dreaming' / 'state.json').read_text(encoding='utf-8'))


class SessionStart(HookCase):
    def test_silent_when_healthy(self):
        healthy(self)
        self.assertEqual(self.start(), '')

    def test_outputs_context_when_broken(self):
        broken(self)
        out = json.loads(self.start())
        spec = out['hookSpecificOutput']
        self.assertEqual(spec['hookEventName'], 'SessionStart')
        self.assertIn('リンク切れ', spec['additionalContext'])
        self.assertIn('dream', spec['additionalContext'])
        self.assertLessEqual(len(spec['additionalContext']), hook.MAX_CONTEXT_CHARS)

    def test_does_not_echo_memory_text(self):
        self.write('MEMORY.md', '- [SECRETTITLE](gone.md) x\n')
        self.assertNotIn('SECRETTITLE', self.start())

    def test_throttle(self):
        broken(self)
        self.assertNotEqual(self.start(), '')
        self.assertEqual(self.start(), '')
        state = self.state()
        state['projects']['-work-demo']['last_check'] = time.time() - 21 * 3600
        (self.config / 'memory-dreaming' / 'state.json').write_text(json.dumps(state), encoding='utf-8')
        self.assertNotEqual(self.start(), '')

    def test_healthy_check_is_also_throttled(self):
        healthy(self)
        self.start()
        broken(self)
        self.assertEqual(self.start(), '')

    def test_hard_problem_bypasses_throttle(self):
        healthy(self)
        self.start()
        hard(self)
        out = json.loads(self.start())
        self.assertIn('上限超過', out['hookSpecificOutput']['additionalContext'])

    def test_opt_out(self):
        broken(self)
        d = self.config / 'memory-dreaming'
        d.mkdir(parents=True)
        (d / 'settings.json').write_text('{"hooks": false}', encoding='utf-8')
        self.assertEqual(self.start(), '')
        self.assertFalse((d / 'state.json').exists())
        self.assertEqual(self.run_hook(['session-end'], json.dumps(self.event())), '')
        self.assertFalse((d / 'state.json').exists())

    def test_auto_mode_changes_instruction(self):
        broken(self)
        d = self.config / 'memory-dreaming'
        d.mkdir(parents=True)
        (d / 'settings.json').write_text('{"mode": "auto"}', encoding='utf-8')
        text = json.loads(self.start())['hookSpecificOutput']['additionalContext']
        self.assertIn('auto', text)
        self.assertIn('矛盾の解決はしない', text)

    def test_pending_plan_is_mentioned_and_bypasses_throttle(self):
        healthy(self)
        self.start()
        pend = self.config / 'memory-dreaming' / 'pending'
        pend.mkdir(parents=True)
        (pend / '-work-demo.json').write_text('{}', encoding='utf-8')
        text = json.loads(self.start())['hookSpecificOutput']['additionalContext']
        self.assertIn('承認待ち', text)

    def make_pending(self):
        pend = self.config / 'memory-dreaming' / 'pending'
        pend.mkdir(parents=True, exist_ok=True)
        (pend / '-work-demo.json').write_text('{}', encoding='utf-8')

    def test_pending_only_has_no_zero_findings_sentence(self):
        healthy(self)
        self.start()
        self.make_pending()
        text = json.loads(self.start())['hookSpecificOutput']['additionalContext']
        self.assertIn('承認待ち', text)
        self.assertNotIn('0 種類', text)
        self.assertNotIn('（）', text)

    def test_pending_in_auto_mode_asks_for_approval_not_auto_apply(self):
        broken(self)
        self.make_pending()
        (self.config / 'memory-dreaming' / 'settings.json').write_text('{"mode": "auto"}', encoding='utf-8')
        text = json.loads(self.start())['hookSpecificOutput']['additionalContext']
        self.assertIn('承認を取る', text)
        self.assertNotIn('安全な変更だけを適用する', text)

    def test_last_check_not_recorded_when_not_analyzed(self):
        healthy(self)
        self.start()
        first = self.state()['projects']['-work-demo']['last_check']
        self.make_pending()
        with mock.patch.object(hook.mc, 'analyze', side_effect=AssertionError('no analyze')):
            self.start()  # 点検は間引かれる。時刻は更新しない
        self.assertEqual(self.state()['projects']['-work-demo']['last_check'], first)

    def test_project_found_via_transcript_path(self):
        broken(self)
        tp = str(self.config / 'projects' / '-work-demo' / 'abc.jsonl')
        self.assertNotEqual(self.start({'cwd': '/elsewhere', 'transcript_path': tp}), '')

    def test_unknown_project_is_silent(self):
        broken(self)
        self.assertEqual(self.start({'cwd': '/nowhere'}), '')

    def test_huge_memory_only_checks_index(self):
        healthy(self)
        with mock.patch.object(hook, 'MAX_TOPIC_FILES', 0):
            self.assertEqual(self.start(), '')
            hard(self)
            os.remove(str(self.config / 'memory-dreaming' / 'state.json'))
            self.assertNotEqual(self.start(), '')


class DoubleRunGuard(HookCase):
    def claims(self):
        d = self.config / 'memory-dreaming' / 'claims'
        return sorted(p.name for p in d.iterdir()) if d.is_dir() else []

    def test_second_run_of_same_session_is_silent(self):
        broken(self)
        event = self.event(session_id='abc-123')
        self.assertNotEqual(self.start(event), '')
        self.assertEqual(self.start(event), '')
        self.assertEqual(self.claims(), ['abc-123.session-start'])

    def test_different_session_still_works(self):
        broken(self)
        self.assertNotEqual(self.start(self.event(session_id='one')), '')
        # 点検の間隔の制限を外して、別の session_id が動くことだけを見る
        os.remove(str(self.config / 'memory-dreaming' / 'state.json'))
        self.assertNotEqual(self.start(self.event(session_id='two')), '')

    def test_missing_or_empty_session_id_skips_guard(self):
        broken(self)
        state = self.config / 'memory-dreaming' / 'state.json'
        for sid in (None, '', '../'):
            event = self.event()
            event.pop('session_id')
            if sid is not None:
                event['session_id'] = sid
            if state.exists():
                os.remove(str(state))
            with self.subTest(session_id=sid):
                self.assertNotEqual(self.start(event), '')
        self.assertEqual(self.claims(), [])

    def test_session_id_is_sanitized(self):
        broken(self)
        self.start(self.event(session_id='../x/y z' + 'a' * 200))
        names = self.claims()
        self.assertEqual(len(names), 1)
        self.assertRegex(names[0], r'^[A-Za-z0-9_-]{1,100}\.session-start$')

    def test_session_end_is_guarded_separately(self):
        event = self.event(session_id='end1')
        self.run_hook(['session-end'], json.dumps(event))
        first = self.state()['projects']['-work-demo']['last_session_end']
        self.run_hook(['session-end'], json.dumps(event), now=None)
        self.assertEqual(self.state()['projects']['-work-demo']['last_session_end'], first)
        self.assertEqual(self.claims(), ['end1.session-end'])

    def test_old_claim_from_another_launch_does_not_block(self):
        broken(self)
        event = self.event(session_id='resumed')
        self.assertNotEqual(self.start(event), '')
        claim = self.config / 'memory-dreaming' / 'claims' / 'resumed.session-start'
        old = time.time() - 3600
        os.utime(str(claim), (old, old))
        os.remove(str(self.config / 'memory-dreaming' / 'state.json'))
        self.assertNotEqual(self.start(event), '')

    def test_old_claims_are_swept_when_many(self):
        claims = self.config / 'memory-dreaming' / 'claims'
        claims.mkdir(parents=True)
        old = time.time() - 5 * 24 * 3600
        for i in range(hook.CLAIM_SWEEP_THRESHOLD + 5):
            p = claims / ('old%d.session-start' % i)
            p.write_text('', encoding='utf-8')
            os.utime(str(p), (old, old))
        self.start(self.event(session_id='fresh'))
        self.assertEqual(self.claims(), ['fresh.session-start'])

    def test_claim_failure_falls_back_to_running(self):
        broken(self)
        with mock.patch.object(hook.os, 'open', side_effect=OSError('denied')):
            self.assertNotEqual(self.start(self.event(session_id='x1')), '')


class Robustness(HookCase):
    def test_malformed_stdin_is_silent(self):
        for bad in ('', 'not json', '[1,2]', '{"cwd": 5}'):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_hook(['session-start'], bad), '')
                self.assertEqual(self.run_hook(['session-end'], bad), '')

    def test_unknown_or_missing_command(self):
        self.assertEqual(self.run_hook([], '{}'), '')
        self.assertEqual(self.run_hook(['nope'], '{}'), '')

    def test_internal_error_is_swallowed(self):
        broken(self)
        with mock.patch.object(hook.mc, 'analyze', side_effect=RuntimeError('x')):
            self.assertEqual(self.start(), '')


class SessionEnd(HookCase):
    def test_records_time(self):
        healthy(self)
        before = time.time()
        self.assertEqual(self.run_hook(['session-end'], json.dumps(self.event())), '')
        ended = self.state()['projects']['-work-demo']['last_session_end']
        self.assertGreaterEqual(ended, before - 1)

    def test_keeps_other_fields(self):
        healthy(self)
        self.start()
        self.run_hook(['session-end'], json.dumps(self.event()))
        entry = self.state()['projects']['-work-demo']
        self.assertIn('last_check', entry)
        self.assertIn('last_session_end', entry)


class Script(unittest.TestCase):
    def test_runs_with_safe_path(self):
        import subprocess
        env = dict(os.environ, PYTHONSAFEPATH='1')
        p = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'memory_hook.py'), 'session-start'],
                           input=b'{"cwd": "/nowhere"}', stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=env, cwd=str(ROOT / 'tests'))
        self.assertEqual(p.returncode, 0)
        self.assertEqual(p.stderr, b'')
        code = ('import runpy, sys; sys.argv = ["memory_hook.py"]; '
                'runpy.run_path(%r, run_name="not_main"); print("imported")' % str(ROOT / 'scripts' / 'memory_hook.py'))
        q = subprocess.run([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=env, cwd=str(ROOT / 'tests'))
        self.assertEqual(q.stdout.strip(), b'imported', q.stderr)

    def test_runs_as_a_script_and_exits_zero(self):
        import subprocess
        p = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'memory_hook.py'), 'session-start'],
                           input=b'garbage', stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(p.stdout, b'')


if __name__ == '__main__':
    unittest.main()
