"""scripts/run_chat_cleanup.py の点検。仮の app-server（Python の小さなスクリプト）と仮の記憶フォルダだけを使い、実際の ~/.codex には触れない。"""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'run_chat_cleanup.py'
sys.path.insert(0, str(ROOT / 'scripts'))
import upkeep_rules  # noqa: E402

FAKE = r'''
import json, sys
state = json.load(open(sys.argv[1], encoding='utf-8'))
log = sys.argv[1] + '.log'
initialized = False
def out(m):
    sys.stdout.write(json.dumps(m) + '\n'); sys.stdout.flush()
for raw in sys.stdin:
    msg = json.loads(raw)
    method, mid = msg.get('method'), msg.get('id')
    with open(log, 'a', encoding='utf-8') as f:
        f.write(method + '\n')
    if method == 'initialize':
        out({'method': 'noise/notification', 'params': {}})
        out({'id': mid, 'result': {'userAgent': 'fake'}})
    elif method == 'initialized':
        initialized = True
    elif method == 'thread/list':
        if not initialized:
            out({'id': mid, 'error': {'code': -32002, 'message': 'Not initialized'}}); continue
        params = msg['params']
        assert params.get('archived') is False
        pages = state['pages']
        index = int(params.get('cursor') or 0)
        out({'id': mid, 'result': {'data': pages[index], 'nextCursor': str(index + 1) if index + 1 < len(pages) else None}})
    elif method == 'thread/archive':
        with open(log, 'a', encoding='utf-8') as f:
            f.write('archived ' + msg['params']['threadId'] + '\n')
        out({'id': mid, 'result': {}})
        out({'method': 'thread/archived', 'params': {'threadId': msg['params']['threadId']}})
'''


def thread(tid, preview, days_old, status=None, ephemeral=False):
    t = {'id': tid, 'preview': preview, 'ephemeral': ephemeral, 'name': None,
         'createdAt': int(time.time() - days_old * 86400), 'updatedAt': int(time.time() - days_old * 86400)}
    if status:
        t['status'] = {'type': status}
    return t


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / 'fake.py').write_text(FAKE, encoding='utf-8')
        self.vault = self.dir / 'vault'
        self.vault.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def current(self):
        return [s for s in upkeep_rules.SCHEDULES if s['id'] == 'memory-tidy'][0]['request']

    def old(self):
        return [o['value'] for o in [s for s in upkeep_rules.SCHEDULES if s['id'] == 'memory-tidy'][0]['old'] if o['kind'] == 'request'][0]

    def run_script(self, pages, *args, command=None):
        state = self.dir / 'state.json'
        state.write_text(json.dumps({'pages': pages}), encoding='utf-8')
        log = Path(str(state) + '.log')
        if log.exists():
            log.unlink()
        cmd = command or [sys.executable, str(self.dir / 'fake.py'), str(state)]
        proc = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), '--vault', str(self.vault), '--codex-cmd', json.dumps(cmd)] + list(args),
                              capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        log_lines = log.read_text(encoding='utf-8').splitlines() if log.exists() else []
        return json.loads(proc.stdout), log_lines


class Cleanup(Base):
    def pages(self):
        return [[
            thread('a-current', self.current() + '。', 5, 'notLoaded'),
            thread('b-old-text', self.old(), 9, 'idle'),
            thread('c-fresh', self.current(), 0, 'notLoaded'),
            thread('d-active', self.current(), 9, 'active'),
            thread('e-user-chat', 'この設計を見て', 9, 'notLoaded'),
            thread('f-ephemeral', self.current(), 9, 'notLoaded', ephemeral=True),
            thread('g-nostatus', '  ' + self.current(), 9),
        ]]

    def test_dry_run_lists_matches_and_archives_nothing(self):
        report, log = self.run_script(self.pages())
        self.assertTrue(report['ok'])
        self.assertFalse(report['applied'])
        self.assertEqual(sorted(m['id'] for m in report['matched']), ['a-current', 'b-old-text', 'g-nostatus'])
        self.assertEqual(report['archived'], [])
        self.assertNotIn('thread/archive', log)
        self.assertEqual(log[:2], ['initialize', 'initialized'])   # 握手が先

    def test_apply_archives_only_matches(self):
        report, log = self.run_script(self.pages(), '--apply')
        self.assertTrue(report['applied'])
        self.assertEqual(sorted(report['archived']), ['a-current', 'b-old-text', 'g-nostatus'])
        self.assertEqual(sorted(l for l in log if l.startswith('archived')), ['archived a-current', 'archived b-old-text', 'archived g-nostatus'])

    def test_keep_days_cutoff(self):
        report, _ = self.run_script(self.pages(), '--keep-days', '7')
        self.assertEqual(sorted(m['id'] for m in report['matched']), ['b-old-text', 'g-nostatus'])
        report, _ = self.run_script(self.pages(), '--keep-days', '0')
        self.assertIn('c-fresh', [m['id'] for m in report['matched']])

    def test_pagination(self):
        pages = [[thread('p1', self.current(), 5, 'idle')], [thread('p2', self.current(), 5, 'idle')]]
        report, _ = self.run_script(pages, '--apply')
        self.assertEqual(sorted(report['archived']), ['p1', 'p2'])

    def test_one_memory_plugin_filter(self):
        other = [s for s in upkeep_rules.SCHEDULES if s['id'] == 'briefing'][0]['request']
        pages = [[thread('m', self.current(), 5, 'idle'), thread('b', other, 5, 'idle')]]
        report, _ = self.run_script(pages, '--plugin', 'one-memory')
        self.assertEqual([m['id'] for m in report['matched']], ['m'])
        report, _ = self.run_script(pages, '--plugin', 'personal-work-agent')
        self.assertEqual(sorted(m['id'] for m in report['matched']), ['b', 'm'])

    def test_setting_off_skips(self):
        (self.vault / 'settings.md').write_text('# 設定\n\n- 古い定期実行の会話のアーカイブ：しない\n', encoding='utf-8')
        report, log = self.run_script(self.pages(), '--apply')
        self.assertTrue(report['ok'])
        self.assertTrue(report['skipped'])
        self.assertEqual(log, [])

    def test_setting_keep_days_is_read_and_cli_overrides(self):
        (self.vault / 'settings.md').write_text('# 設定\n\n- 残す日数：7\n', encoding='utf-8')
        report, _ = self.run_script(self.pages())
        self.assertEqual(report['keep_days'], 7)
        self.assertEqual(sorted(m['id'] for m in report['matched']), ['b-old-text', 'g-nostatus'])
        report, _ = self.run_script(self.pages(), '--keep-days', '2')
        self.assertEqual(report['keep_days'], 2)

    def test_missing_codex_is_not_fatal(self):
        proc = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), '--vault', str(self.vault), '--codex', 'no-such-codex-binary'],
                              capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(proc.returncode, 0)
        report = json.loads(proc.stdout)
        self.assertFalse(report['ok'])
        self.assertTrue(report['reason'])

    def test_server_that_exits_is_not_fatal(self):
        report, _ = self.run_script([], command=[sys.executable, '-c', 'import sys; sys.exit(1)'])
        self.assertFalse(report['ok'])

    def test_bad_arguments_exit_2(self):
        proc = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), '--keep-days', '-1'], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 2)


if __name__ == '__main__':
    unittest.main()
