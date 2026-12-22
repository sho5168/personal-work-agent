"""モデル名の記録（scripts/model_watch.py と hook.py の session-start の配線）の確認（標準ライブラリだけ・仮の HOME）。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import hook  # noqa: E402
import model_watch  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.config = self.home / '.work-agent' / 'config.json'
        patcher = mock.patch.dict(os.environ, {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.file = self.config.parent / 'models.json'

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(model_watch.main(list(args)), 0)
        return json.loads(out.getvalue())


class Family(unittest.TestCase):
    def test_table(self):
        same = [('claude-opus-5-5', 'claude-opus-5-5-high'), ('claude-opus-5-5-low', 'claude-opus-5-5-xhigh'),
                ('claude-opus-5-5[1m]', 'claude-opus-5-5'), ('claude-opus-5-5-20261201', 'claude-opus-5-5'),
                ('gemini-3.6-flash-medium', 'gemini-3.6-flash-high'), ('gemini-3.6-flash-minimal', 'gemini-3.6-flash'),
                ('claude-opus-5-5-20261201-max[1m]', 'claude-opus-5-5'), ('GPT-6-High', 'gpt-6')]
        for a, b in same:
            self.assertEqual(model_watch.family(a), model_watch.family(b), (a, b))
        different = [('claude-opus-5-5', 'claude-fable-5-2'), ('gemini-3.6-flash-medium', 'gemini-3.6-pro-medium'), ('gpt-6', 'gpt-6-mini')]
        for a, b in different:
            self.assertNotEqual(model_watch.family(a), model_watch.family(b), (a, b))
        self.assertEqual(model_watch.family('gemini-3.6-flash-medium'), 'gemini-3.6-flash')
        self.assertEqual(model_watch.family('gpt-6'), 'gpt-6')
        for bad in (None, '', '  ', 5, ['x']):
            self.assertIsNone(model_watch.family(bad))


class Record(Base):
    def test_first_sight_does_not_flag(self):
        self.assertFalse(model_watch.record('claude-code', 'claude-opus-5-5'))
        state = self.cli('status')
        self.assertFalse(state['pending_review'])
        self.assertEqual(state['claude-code']['family'], 'claude-opus-5-5')
        self.assertIsNone(state['claude-code']['previous'])

    def test_effort_change_is_not_a_change_but_model_change_is(self):
        model_watch.record('antigravity', 'gemini-3.6-flash-medium')
        self.assertFalse(model_watch.record('antigravity', 'gemini-3.6-flash-high'))
        self.assertFalse(self.cli('status')['pending_review'])
        self.assertTrue(model_watch.record('antigravity', 'gemini-3.6-pro-high'))
        state = self.cli('status')
        self.assertTrue(state['pending_review'])
        self.assertEqual(state['changes'][0]['host'], 'antigravity')
        self.assertEqual((state['changes'][0]['from'], state['changes'][0]['to']), ('gemini-3.6-flash', 'gemini-3.6-pro'))
        self.assertTrue(state['changes'][0]['changed_at'])

    def test_hosts_are_separate(self):
        model_watch.record('claude-code', 'claude-opus-5-5')
        model_watch.record('codex', 'gpt-6')    # 別の入口で初めて見ても、変更ではない
        self.assertFalse(self.cli('status')['pending_review'])
        model_watch.record('codex', 'gpt-6.1')
        state = self.cli('status')
        self.assertEqual([c['host'] for c in state['changes']], ['codex'])
        self.assertFalse(state['claude-code']['pending_review'])

    def test_done_clears_and_keeps_family(self):
        model_watch.record('codex', 'gpt-6')
        model_watch.record('codex', 'gpt-6.1')
        self.assertTrue(self.cli('done')['ok'])
        state = self.cli('status')
        self.assertFalse(state['pending_review'])
        self.assertEqual(state['codex']['family'], 'gpt-6.1')
        self.assertFalse(model_watch.record('codex', 'gpt-6.1'))

    def test_corrupt_file_does_not_crash(self):
        self.file.parent.mkdir(parents=True)
        for text in ('{broken', '[]', '{"hosts": 3}', '{"hosts": {"codex": "x"}}', ''):
            self.file.write_text(text, encoding='utf-8')
            self.assertFalse(model_watch.record('codex', 'gpt-6'))
            self.assertFalse(self.cli('status')['pending_review'])
            self.assertTrue(self.cli('done')['ok'])
            self.file.write_text(text, encoding='utf-8')

    def test_bad_input_and_failures_are_silent(self):
        self.assertFalse(model_watch.record('codex', None))
        self.assertFalse(model_watch.record('', 'gpt-6'))
        self.assertFalse(self.file.exists())
        with mock.patch.object(model_watch.os, 'replace', side_effect=OSError('boom')):
            self.assertFalse(model_watch.record('codex', 'gpt-6'))
        self.assertFalse(self.cli('bogus')['pending_review'])

    def test_file_is_utf8_lf_and_stays_in_temp_home(self):
        model_watch.record('codex', 'gpt-6')
        raw = self.file.read_bytes()
        self.assertNotIn(b'\r', raw)
        self.assertTrue(str(self.file).startswith(str(self.home)))
        self.assertFalse(list(self.file.parent.glob('*.tmp')))


class HookWiring(Base):
    def run_hook(self, host, payload, fmt=None):
        args = ['session-start', '--host', host] + (['--format', fmt] if fmt else [])
        stdin = io.StringIO(json.dumps(payload))
        stdin.isatty = lambda: False
        with mock.patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(hook.main(args), 0)

    def family_of(self, host):
        return self.cli('status').get(host, {}).get('family')

    def test_each_host_reads_its_own_field(self):
        base = {'hook_event_name': 'SessionStart', 'source': 'startup'}
        self.run_hook('claude-code', dict(base, model='claude-opus-5-5'))
        self.run_hook('codex', dict(base, model='gpt-6-high'))
        self.run_hook('antigravity', {'modelName': 'gemini-3.6-flash-medium'}, 'antigravity')
        self.assertEqual(self.family_of('claude-code'), 'claude-opus-5-5')
        self.assertEqual(self.family_of('codex'), 'gpt-6')
        self.assertEqual(self.family_of('antigravity'), 'gemini-3.6-flash')
        self.run_hook('antigravity', {'modelName': 'gemini-3.6-pro-medium'}, 'antigravity')
        self.run_hook('claude-code', dict(base, model='claude-fable-5-2'))
        state = self.cli('status')
        self.assertEqual(sorted(c['host'] for c in state['changes']), ['antigravity', 'claude-code'])

    def test_missing_wrong_field_cursor_and_bad_payload_skip(self):
        base = {'hook_event_name': 'SessionStart', 'source': 'startup'}
        self.run_hook('claude-code', base)
        self.run_hook('claude-code', dict(base, model=5))
        self.run_hook('codex', {'modelName': 'x'})              # 欄の名前が違う
        self.run_hook('antigravity', {'model': 'x'}, 'antigravity')
        self.run_hook('cursor', {'model': 'x', 'modelName': 'y'}, 'cursor')
        self.assertFalse(self.file.exists())

    def test_hook_adds_no_output_of_its_own(self):
        ctx = hook.Context('session-start', 'claude-code', 'claude', {'model': 'claude-opus-5-5'})
        self.assertIsNone(hook.run_model_watch(ctx))
        self.assertIn('model_watch', hook.registered('session-start', 'codex'))

    def test_hook_survives_model_watch_failure(self):
        with mock.patch.object(model_watch, 'record', side_effect=RuntimeError('boom')):
            self.run_hook('claude-code', {'hook_event_name': 'SessionStart', 'model': 'claude-opus-5-5'})


class Notice(HookWiring):
    def run_hook_text(self, host, payload):
        args = ['session-start', '--host', host, '--format', 'claude']
        stdin = io.StringIO(json.dumps(payload))
        stdin.isatty = lambda: False
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(out):
            hook.main(args)
        return out.getvalue()

    def test_notice_text_and_once_only(self):
        self.assertIsNone(model_watch.notice('codex'))
        model_watch.record('codex', 'gpt-6')
        self.assertIsNone(model_watch.notice('codex'))        # 初めて見ただけでは出さない
        model_watch.record('codex', 'gpt-6.1')
        text = model_watch.notice('codex')
        self.assertEqual(text, '[モデルの変更] 前回の gpt-6 から gpt-6.1 に変わった。次の自己改善で、古いモデル向けの規則から外して試す。')
        self.assertIsNone(model_watch.notice('codex'))        # 同じ変更では1回だけ
        self.assertTrue(self.cli('status')['pending_review'])   # 待ちは notice では下りない
        model_watch.record('codex', 'gpt-7')                  # 新しい変更はもう一度出る
        self.assertIn('gpt-6.1 から gpt-7', model_watch.notice('codex'))

    def test_no_notice_after_done_or_for_other_host(self):
        model_watch.record('codex', 'gpt-6')
        model_watch.record('codex', 'gpt-7')
        self.assertIsNone(model_watch.notice('claude-code'))
        model_watch.done()
        self.assertIsNone(model_watch.notice('codex'))

    def test_session_start_shows_it_once(self):
        payload = {'hook_event_name': 'SessionStart', 'source': 'startup'}
        self.assertNotIn('モデルの変更', self.run_hook_text('claude-code', dict(payload, model='claude-opus-5-5')))
        first = self.run_hook_text('claude-code', dict(payload, model='claude-opus-5-5-high'))
        self.assertNotIn('モデルの変更', first)                  # 思考量だけの違いでは出さない
        shown = self.run_hook_text('claude-code', dict(payload, model='claude-fable-5-2'))
        self.assertIn('[モデルの変更] 前回の claude-opus-5-5 から claude-fable-5-2 に変わった', shown)
        again = self.run_hook_text('claude-code', dict(payload, model='claude-fable-5-2'))
        self.assertNotIn('モデルの変更', again)

    def test_notice_failure_is_silent(self):
        with mock.patch.object(model_watch, 'notice', side_effect=RuntimeError('boom')):
            self.run_hook('claude-code', {'hook_event_name': 'SessionStart', 'model': 'claude-opus-5-5'})


class SkillText(unittest.TestCase):
    def test_self_improvement_uses_model_watch(self):
        text = (ROOT / 'skills' / 'self-improvement' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('model_watch.py status', text)
        self.assertIn('model_watch.py done', text)
        self.assertIn('pending_review', text)
        for keep in ('業務ルール', 'rules.md', '安全の約束', '確かめるスキル', '出力形式'):
            self.assertIn(keep, text.split('## モデルが変わったとき')[1].split('## 読む')[0] + text.split('## 提案する')[1])


if __name__ == '__main__':
    unittest.main()
