"""既存ユーザーの状態（旧い版が書いた ~/.claude/memory-dreaming/ とメモリ）で、いまの版が壊さないかを点検する。

仮の HOME だけを使う。フックと点検は別プロセスで動かし、終了コード 0・利用者のファイルが変わらないことを確かめる。
フックが書いてよいのは、state.json（時刻の記録）と claims/（二重実行の印）だけ。
"""
import json
import os
import subprocess
import sys
import tempfile
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / 'scripts' / 'memory_hook.py'
CHECK = ROOT / 'scripts' / 'memory_check.py'
CWD = '/work/demo'
PROJECT = '-work-demo'
SETTINGS_VARIANTS = {
    'auto': b'{"mode": "auto"}\n',
    'hooks_off': b'{"hooks": false}\n',
    'broken': b'{"mode": "auto", \n',
    'unknown_keys': b'{"mode": "propose", "future_key": {"a": [1, 2]}, "theme": "x"}\n',
}


def snapshot(root):
    snap = {}
    for p in sorted(Path(root).rglob('*')):
        if p.is_file():
            snap[p.relative_to(root).as_posix()] = p.read_bytes()
    return snap


class UpgradeCase(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.home), True)
        self.config = self.home / '.claude'
        self.dream = self.config / 'memory-dreaming'
        memory = self.config / 'projects' / PROJECT / 'memory'
        memory.mkdir(parents=True)
        (memory / 'MEMORY.md').write_bytes('- [A](a.md) note\n- [Gone](gone.md) x\n'.encode('utf-8'))
        (memory / 'a.md').write_bytes('---\nname: a\ndescription: d\ntype: user\n---\nbody\n'.encode('utf-8'))
        (memory / 'archive' / '2020-01-01').mkdir(parents=True)
        (memory / 'archive' / '2020-01-01' / 'old.md').write_bytes(b'old\n')
        (self.config / 'CLAUDE.md').write_bytes('# mine\n'.encode('utf-8'))
        self.memory = memory
        # 旧い版が残した状態
        (self.dream / 'claims').mkdir(parents=True)
        (self.dream / 'claims' / 'old_session.session-start').write_bytes(b'')
        (self.dream / 'backups' / PROJECT / '20200101-000000' / 'memory').mkdir(parents=True)
        (self.dream / 'backups' / PROJECT / '20200101-000000' / 'memory' / 'a.md').write_bytes(b'old backup\n')
        (self.dream / 'pending').mkdir()
        (self.dream / 'pending' / 'other.json').write_bytes(b'{"ops": []}\n')
        (self.dream / 'notes.json').write_bytes(b'{broken')

    def env(self):
        env = dict(os.environ)
        env.update({'HOME': str(self.home), 'USERPROFILE': str(self.home)})
        env.pop('CLAUDE_CONFIG_DIR', None)
        return env

    def run_script(self, script, args, event=None):
        proc = subprocess.run([sys.executable, '-X', 'utf8', str(script)] + args, input=json.dumps(event or {}),
                              capture_output=True, text=True, env=self.env(), cwd=str(self.home), timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        return proc

    def assert_only_hook_writes(self, before, after):
        for rel, data in before.items():
            if rel == 'memory-dreaming/state.json' or rel.startswith('memory-dreaming/claims/'):
                continue
            self.assertIn(rel, after, '消えた: %s' % rel)
            self.assertEqual(after[rel], data, '変わった: %s' % rel)
        for rel in after:
            if rel not in before:
                self.assertTrue(rel == 'memory-dreaming/state.json' or rel.startswith('memory-dreaming/claims/'),
                                '増えた: %s' % rel)

    def test_hooks_with_each_old_settings(self):
        for name, raw in SETTINGS_VARIANTS.items():
            with self.subTest(settings=name):
                (self.dream / 'settings.json').write_bytes(raw)
                before = snapshot(self.config)
                for i, kind in enumerate(('session-start', 'session-end')):
                    self.run_script(HOOK, [kind], {'cwd': CWD, 'session_id': '%s-%d' % (name, i)})
                after = snapshot(self.config)
                self.assertEqual(after['memory-dreaming/settings.json'], raw)
                self.assert_only_hook_writes(before, after)
                state = self.dream / 'state.json'
                if name == 'hooks_off':
                    self.assertFalse(state.exists())
                else:
                    self.assertIn(PROJECT, json.loads(state.read_text(encoding='utf-8'))['projects'])
                    state.unlink()

    def test_hook_keeps_unknown_keys_in_existing_state(self):
        (self.dream / 'state.json').write_bytes(
            json.dumps({'projects': {'other': {'last_check': 1, 'extra': 'x'}}, 'future': [1]}).encode('utf-8'))
        self.run_script(HOOK, ['session-end'], {'cwd': CWD, 'session_id': 'keep'})
        state = json.loads((self.dream / 'state.json').read_text(encoding='utf-8'))
        self.assertEqual(state['projects']['other'], {'last_check': 1, 'extra': 'x'})
        self.assertEqual(state['future'], [1])
        self.assertIn('last_session_end', state['projects'][PROJECT])

    def test_hook_with_broken_state_does_not_stop(self):
        (self.dream / 'state.json').write_bytes(b'{broken')
        before = snapshot(self.config)
        self.run_script(HOOK, ['session-end'], {'cwd': CWD, 'session_id': 'brk'})
        self.assert_only_hook_writes(before, snapshot(self.config))

    def test_hook_with_garbage_input_exits_zero(self):
        for text in ('', 'not json', '[]'):
            proc = subprocess.run([sys.executable, '-X', 'utf8', str(HOOK), 'session-start'], input=text,
                                  capture_output=True, text=True, env=self.env(), timeout=60)
            self.assertEqual(proc.returncode, 0)

    def test_check_is_read_only(self):
        (self.dream / 'settings.json').write_bytes(SETTINGS_VARIANTS['unknown_keys'])
        before = snapshot(self.config)
        proc = self.run_script(CHECK, ['--json'])
        self.assertEqual(snapshot(self.config), before)
        self.assertTrue(proc.stdout.strip())


if __name__ == '__main__':
    unittest.main()
