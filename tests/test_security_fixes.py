import io
import os
import stat
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

from helpers import HomeCase, topic, approved_run
import memory_apply as ma
import memory_backup as mb
import memory_check as mc

SYMLINKS = hasattr(os, 'symlink')


class Hardening(HomeCase):
    def setUp(self):
        super().setUp()
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', topic('a', 'a', 'user', 'old'))

    def plan(self, **kw):
        data = {'memory_dir': str(self.memory), 'base_hashes': ma.snapshot(self.memory),
                'ops': [{'op': 'write_file', 'path': 'a.md', 'content': topic('a', 'a', 'user', 'new')}]}
        data.update(kw)
        return data

    def outside_dir(self):
        d = self.config / 'skills' / 'demo-skill'
        d.mkdir(parents=True)
        f = d / 'SKILL.md'
        f.write_text('skill\n', encoding='utf-8')
        os.utime(str(f), (1_000_000_000, 1_000_000_000))
        return d

    def test_memory_dir_outside_auto_memory_refused(self):
        d = self.outside_dir()
        plan = {'memory_dir': str(d), 'base_hashes': ma.snapshot(d),
                'ops': [{'op': 'write_file', 'path': 'SKILL.md', 'content': 'pwned\n'}]}
        for apply in (False, True):
            with self.assertRaises(ma.PlanError):
                ma.run(plan, apply=apply)
        self.assertEqual((d / 'SKILL.md').read_text(encoding='utf-8'), 'skill\n')
        self.assertFalse((self.config / 'memory-dreaming' / 'backups').exists())

    def test_memory_dir_arg_outside_refused_in_cli(self):
        d = self.outside_dir()
        for mod, argv in ((mb, ['--memory-dir', str(d)]), (mc, ['--memory-dir', str(d)])):
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                self.assertEqual(mod.main(argv), 2)
            self.assertIn('メモリフォルダ', err.getvalue())

    def test_configured_auto_memory_directory_is_allowed(self):
        custom = self.home / 'custom-mem'
        custom.mkdir()
        (self.config / 'settings.json').write_text('{"autoMemoryDirectory": "%s"}' % custom.as_posix(), encoding='utf-8')
        (custom / 'a.md').write_text(topic(), encoding='utf-8')
        plan = {'memory_dir': str(custom), 'project': 'custom', 'base_hashes': ma.snapshot(custom),
                'ops': [{'op': 'write_file', 'path': 'a.md', 'content': 'x\n'}]}
        self.assertEqual(ma.run(plan)['status'], 'dry-run')

    def test_dry_run_header_shows_memory_dir(self):
        result = ma.run(self.plan())
        self.assertTrue(result['diff'].startswith('# memory_dir: '))
        self.assertIn(str(self.memory.resolve()), result['diff'].splitlines()[0])

    @unittest.skipUnless(SYMLINKS, 'symlink 非対応')
    def test_symlinked_memory_dir_refused(self):
        link = self.config / 'projects' / 'linked'
        link.mkdir()
        os.symlink(str(self.memory), str(link / 'memory'))
        with self.assertRaises(ma.PlanError):
            ma.run(self.plan(memory_dir=str(link / 'memory')))

    @unittest.skipUnless(SYMLINKS, 'symlink 非対応')
    def test_symlinked_claude_md_refused(self):
        real = self.home / 'real-claude.md'
        real.write_text('x\n', encoding='utf-8')
        os.symlink(str(real), str(self.config / 'CLAUDE.md'))
        plan = self.plan(ops=[{'op': 'write_file', 'target': 'user_claude_md', 'content': 'y\n'}])
        plan['base_hashes'] = ma.snapshot(self.memory, True)
        with self.assertRaises(ma.PlanError):
            approved_run(plan)
        self.assertEqual(real.read_text(encoding='utf-8'), 'x\n')

    def test_lock_held_refuses_apply(self):
        lock = self.config / 'memory-dreaming' / 'apply.lock'
        lock.parent.mkdir(parents=True)
        lock.write_text('1\n', encoding='utf-8')
        with self.assertRaises(ma.PlanError) as cm_:
            approved_run(self.plan())
        self.assertIn('進行中', str(cm_.exception))
        self.assertIn('old', (self.memory / 'a.md').read_text(encoding='utf-8'))
        self.assertTrue(lock.exists())  # 他者のロックは消さない

    def test_stale_lock_is_replaced_and_released(self):
        lock = self.config / 'memory-dreaming' / 'apply.lock'
        lock.parent.mkdir(parents=True)
        lock.write_text('1\n', encoding='utf-8')
        old = time.time() - 3 * ma.LOCK_STALE_SECONDS
        os.utime(str(lock), (old, old))
        self.assertEqual(approved_run(self.plan())['status'], 'applied')
        self.assertFalse(lock.exists())

    def test_lock_released_after_refusal(self):
        plan = self.plan()
        plan['base_hashes']['a.md'] = 'x' * 64
        self.assertEqual(approved_run(plan)['status'], 'refused')
        self.assertFalse((self.config / 'memory-dreaming' / 'apply.lock').exists())

    @unittest.skipIf(os.name == 'nt', 'POSIX のファイルモード')
    def test_new_files_are_private(self):
        plan = self.plan(ops=[{'op': 'write_file', 'path': 'new.md', 'content': 'n\n'}])
        plan['base_hashes']['new.md'] = None
        self.assertEqual(approved_run(plan)['status'], 'applied')
        mode = stat.S_IMODE((self.memory / 'new.md').stat().st_mode)
        self.assertEqual(mode, 0o600)


if __name__ == '__main__':
    unittest.main()
