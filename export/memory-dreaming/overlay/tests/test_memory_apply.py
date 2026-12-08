import io
import json
import os
import time
import unittest
from datetime import datetime
from unittest import mock
from contextlib import redirect_stderr, redirect_stdout

from helpers import HomeCase, topic, approved_run
import memory_apply as ma
import memory_backup as mb


class Apply(HomeCase):
    def setUp(self):
        super().setUp()
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n')
        self.write('a.md', topic('a', 'a', 'user', 'old text'))
        self.write('b.md', topic('b', 'b', 'user', 'stale'))

    def plan(self, ops, **kw):
        base = ma.snapshot(self.memory)
        for op in ops:
            if op.get('path') and op['path'] not in base:
                base[op['path']] = None
        data = {'memory_dir': str(self.memory), 'base_hashes': base, 'ops': ops}
        data.update(kw)
        return data

    OPS = [
        {'op': 'write_file', 'path': 'a.md', 'content': topic('a', 'a', 'user', 'new text')},
        {'op': 'write_file', 'path': 'c.md', 'content': topic('c', 'c', 'project', 'fresh')},
        {'op': 'archive_file', 'path': 'b.md', 'reason': 'stale'},
        {'op': 'update_index', 'content': '- [A](a.md)\n- [C](c.md)\n'},
    ]

    def test_dry_run_writes_nothing_and_shows_diff(self):
        before = ma.snapshot(self.memory)
        result = ma.run(self.plan(self.OPS))
        self.assertEqual(result['status'], 'dry-run')
        self.assertIn('-old text', result['diff'])
        self.assertIn('+new text', result['diff'])
        self.assertIn('# archive: b.md -> archive/', result['diff'])
        self.assertEqual(ma.snapshot(self.memory), before)
        self.assertEqual(mb.list_backups('demo'), [])

    def test_apply_backs_up_then_writes_and_never_deletes(self):
        b_text = (self.memory / 'b.md').read_text(encoding='utf-8')
        result = approved_run(self.plan(self.OPS))
        self.assertEqual(result['status'], 'applied')
        self.assertIn('new text', (self.memory / 'a.md').read_text(encoding='utf-8'))
        self.assertTrue((self.memory / 'c.md').is_file())
        self.assertEqual((self.memory / 'MEMORY.md').read_text(encoding='utf-8'), '- [A](a.md)\n- [C](c.md)\n')
        self.assertFalse((self.memory / 'b.md').exists())
        archived = list((self.memory / 'archive').rglob('b.md'))
        self.assertEqual(len(archived), 1)
        text = archived[0].read_text(encoding='utf-8')
        self.assertTrue(text.startswith('<!-- archived by memory-dreaming'))
        self.assertTrue(text.endswith(b_text))
        backup = ma.Path(result['backup'])
        self.assertIn('old text', (backup / 'memory' / 'a.md').read_text(encoding='utf-8'))
        self.assertTrue((backup / 'memory' / 'b.md').is_file())
        self.assertEqual(list(self.memory.glob('*.dream-tmp')), [])

    def test_refuses_when_file_changed_since_plan(self):
        plan = self.plan(self.OPS)
        self.write('a.md', topic('a', 'a', 'user', 'edited meanwhile'))
        result = approved_run(plan)
        self.assertEqual(result['status'], 'refused')
        self.assertIn('a.md', result['reason'])
        self.assertIn('edited meanwhile', (self.memory / 'a.md').read_text(encoding='utf-8'))
        self.assertEqual(mb.list_backups('demo'), [])

    def test_refuses_when_new_file_appeared(self):
        plan = self.plan([{'op': 'write_file', 'path': 'c.md', 'content': 'x'}])
        self.write('c.md', 'someone made it')
        self.assertEqual(approved_run(plan)['status'], 'refused')

    def test_refuses_when_recently_modified(self):
        plan = self.plan(self.OPS)
        os.utime(str(self.memory / 'a.md'), (time.time(), time.time()))
        plan['base_hashes'].update(ma.snapshot(self.memory))
        result = approved_run(plan)
        self.assertEqual(result['status'], 'refused')
        self.assertIn('10', result['reason'])
        self.assertEqual(approved_run(plan, idle_minutes=0)['status'], 'applied')

    def test_requires_base_hashes(self):
        plan = self.plan(self.OPS)
        del plan['base_hashes']['a.md']
        with self.assertRaises(ma.PlanError):
            approved_run(plan)
        plan['base_hashes'] = None
        with self.assertRaises(ma.PlanError):
            approved_run(plan)

    def test_rejects_unsafe_paths_and_ops(self):
        for bad in ('../x.md', '/etc/x.md', 'a/../../x.md', 'archive/x.md', 'x.txt', 'c:/x.md', 'a\\b.md', ''):
            with self.subTest(path=bad), self.assertRaises(ma.PlanError):
                ma.run(self.plan([{'op': 'write_file', 'path': bad, 'content': 'x'}]))
        for ops in ([{'op': 'delete_file', 'path': 'a.md'}], [], [{'op': 'write_file', 'path': 'a.md'}],
                    [{'op': 'archive_file', 'path': 'MEMORY.md'}], [{'op': 'archive_file', 'path': 'nope.md'}],
                    [{'op': 'write_file', 'path': 'a.md', 'content': 'x'}] * 2):
            with self.subTest(ops=ops), self.assertRaises(ma.PlanError):
                ma.run(self.plan(ops))

    def test_archive_name_collision(self):
        today = datetime.now().strftime('%Y-%m-%d')
        self.write('archive/%s/b.md' % today, 'already archived')
        self.write('b-2.md', 'second')
        ops = [{'op': 'archive_file', 'path': 'b.md'}, {'op': 'archive_file', 'path': 'b-2.md'}]
        result = approved_run(self.plan(ops))
        self.assertEqual(result['status'], 'applied')
        found = {p.name: p.read_text(encoding='utf-8') for p in (self.memory / 'archive' / today).glob('*.md')}
        self.assertEqual(len(found), 3)
        self.assertEqual(found['b.md'], 'already archived')
        self.assertTrue(any('stale' in t for t in found.values()))
        self.assertTrue(any(t.endswith('second') for t in found.values()))

    def test_snapshot_with_claude_md_allows_user_claude_md_plan(self):
        claude_md = self.config / 'CLAUDE.md'
        claude_md.write_text('before', encoding='utf-8')
        os.utime(str(claude_md), (1_000_000_000, 1_000_000_000))
        self.assertNotIn(ma.CLAUDE_MD_KEY, ma.snapshot(self.memory))
        snap = ma.snapshot(self.memory, with_claude_md=True)
        self.assertEqual(snap[ma.CLAUDE_MD_KEY], ma.sha256_file(claude_md))
        plan = {'memory_dir': str(self.memory), 'base_hashes': snap,
                'ops': [{'op': 'write_file', 'target': 'user_claude_md', 'content': 'after'}]}
        self.assertEqual(approved_run(plan)['status'], 'applied')
        self.assertEqual(claude_md.read_text(encoding='utf-8'), 'after')
        claude_md.unlink()
        self.assertIsNone(ma.snapshot(self.memory, with_claude_md=True)[ma.CLAUDE_MD_KEY])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(ma.main(['snapshot', '--memory-dir', str(self.memory), '--with-claude-md']), 0)
        self.assertIn(ma.CLAUDE_MD_KEY, json.loads(out.getvalue()))

    def test_bad_project_name_rejected(self):
        for bad in ('/abs/path', '..', '.', '../x', 'a/b', 'a\\b', 'c:x', '', '   ', 5):
            with self.subTest(project=bad):
                plan = self.plan(self.OPS)
                plan['project'] = bad
                if bad == '':
                    continue  # 空は memory_dir の親フォルダ名に戻る
                with self.assertRaises(ma.PlanError):
                    approved_run(plan)
        self.assertEqual(mb.list_backups('demo'), [])
        self.assertFalse((self.config / 'memory-dreaming' / 'backups').exists())

    def test_default_project_from_relative_memory_dir(self):
        old = os.getcwd()
        os.chdir(str(self.memory))
        try:
            plan = self.plan(self.OPS)
            del plan['memory_dir']
            result = approved_run(plan, memory_dir='.')
        finally:
            os.chdir(old)
        self.assertEqual(result['status'], 'applied')
        self.assertEqual(len(mb.list_backups('demo')), 1)

    def test_missing_memory_dir_value(self):
        for plan_dir in (None, '', '   ', 5):
            with self.subTest(value=plan_dir), self.assertRaises(ma.PlanError):
                ma.run({'memory_dir': plan_dir, 'ops': [], 'base_hashes': {}})
        old = os.getcwd()
        os.chdir(str(self.memory))  # 空文字が '.' にならないこと
        try:
            with self.assertRaises(ma.PlanError):
                ma.run(self.plan(self.OPS, memory_dir=''))
        finally:
            os.chdir(old)

    @unittest.skipIf(os.name == 'nt', 'シンボリックリンクは権限が要る')
    def test_symlinks_refused(self):
        outside = self.home / 'outside'
        outside.mkdir()
        (outside / 'secret.md').write_text('s', encoding='utf-8')
        os.symlink(str(outside), str(self.memory / 'link'))
        os.symlink(str(outside / 'secret.md'), str(self.memory / 'file.md'))
        for op in ({'op': 'write_file', 'path': 'link/new.md', 'content': 'x'},
                   {'op': 'write_file', 'path': 'file.md', 'content': 'x'},
                   {'op': 'archive_file', 'path': 'file.md'},
                   {'op': 'archive_file', 'path': 'link/secret.md'}):
            with self.subTest(op=op), self.assertRaises(ma.PlanError):
                ma.run(self.plan([op]))
        self.assertEqual((outside / 'secret.md').read_text(encoding='utf-8'), 's')
        self.assertEqual(list(outside.iterdir()), [outside / 'secret.md'])

    @unittest.skipIf(os.name == 'nt', 'シンボリックリンクは権限が要る')
    def test_symlinked_archive_dir_refused(self):
        outside = self.home / 'outside'
        outside.mkdir()
        os.symlink(str(outside), str(self.memory / 'archive'))
        with self.assertRaises(ma.PlanError):
            ma.run(self.plan([{'op': 'archive_file', 'path': 'b.md'}]))
        self.assertEqual(list(outside.iterdir()), [])

    def test_case_variants_of_archive_and_index_refused(self):
        for bad in ('Archive/x.md', 'ARCHIVE/x.md', 'memory.md', 'Memory.MD'):
            with self.subTest(path=bad), self.assertRaises(ma.PlanError):
                ma.run(self.plan([{'op': 'write_file', 'path': bad, 'content': 'x'}]))
        with self.assertRaises(ma.PlanError):
            ma.run(self.plan([{'op': 'archive_file', 'path': 'memory.md'}]))
        with self.assertRaises(ma.PlanError):  # update_index と大文字小文字違いの write_file
            ma.run(self.plan([{'op': 'update_index', 'content': 'x'}, {'op': 'write_file', 'path': 'MEMORY.MD', 'content': 'y'}]))
        with self.assertRaises(ma.PlanError):  # 大文字小文字違いの二重指定
            ma.run(self.plan([{'op': 'write_file', 'path': 'c.md', 'content': 'x'},
                              {'op': 'write_file', 'path': 'C.md', 'content': 'y'}]))

    def test_plan_must_be_object(self):
        for text in ('[1, 2]', '"x"', 'null', '5'):
            with self.subTest(text=text):
                p = self.home / 'plan.json'
                p.write_text(text, encoding='utf-8')
                err = io.StringIO()
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    self.assertEqual(ma.main([str(p), '--memory-dir', str(self.memory)]), 2)
                self.assertNotIn('Traceback', err.getvalue())

    def test_write_atomic_unique_temp_and_cleanup(self):
        target = self.memory / 'a.md'
        with mock.patch.object(ma.os, 'replace', side_effect=OSError('boom')):
            with self.assertRaises(OSError):
                ma.write_atomic(target, 'new')
        self.assertEqual(list(self.memory.glob('*.dream-tmp')), [])
        self.assertIn('old text', target.read_text(encoding='utf-8'))
        ma.write_atomic(target, 'ok')
        self.assertEqual(target.read_text(encoding='utf-8'), 'ok')
        self.assertEqual(list(self.memory.glob('*.dream-tmp')), [])

    def test_user_claude_md_is_backed_up_and_written(self):
        claude_md = self.config / 'CLAUDE.md'
        claude_md.write_text('before', encoding='utf-8')
        os.utime(str(claude_md), (1_000_000_000, 1_000_000_000))
        plan = self.plan([{'op': 'write_file', 'target': 'user_claude_md', 'content': 'after'}])
        plan['base_hashes'][ma.CLAUDE_MD_KEY] = ma.sha256_file(claude_md)
        result = approved_run(plan)
        self.assertEqual(result['status'], 'applied')
        self.assertEqual(claude_md.read_text(encoding='utf-8'), 'after')
        self.assertEqual((ma.Path(result['backup']) / 'extra' / 'CLAUDE.md').read_text(), 'before')

    def test_cli(self):
        plan_path = self.home / 'plan.json'
        plan_path.write_text(json.dumps(self.plan(self.OPS)), encoding='utf-8')
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(ma.main([str(plan_path)]), 0)
        self.assertIn('dry-run', out.getvalue())
        token = [l for l in out.getvalue().splitlines() if l.startswith('# approval: ')][0].split(': ')[1]
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(ma.main([str(plan_path), '--apply']), 2)  # 印なしは拒否
        self.assertIn('承認の印', err.getvalue())
        self.assertTrue((self.memory / 'b.md').exists())
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(ma.main([str(plan_path), '--apply', '--approval', token]), 0)
        self.assertIn('適用した', out.getvalue())
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(ma.main([str(plan_path), '--apply', '--approval', token]), 2)  # 2回目は計画と食い違う
            self.assertEqual(ma.main([str(self.home / 'nope.json')]), 2)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(ma.main(['snapshot', '--memory-dir', str(self.memory)]), 0)
        self.assertIn('MEMORY.md', json.loads(out.getvalue()))

    def test_plan_project_must_match_memory_dir(self):
        plan = self.plan(self.OPS, project='other')
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaises(ma.PlanError) as cm_:
                ma.run(plan, apply=apply, approval='x')
            self.assertIn('project', str(cm_.exception))
        self.assertEqual(mb.list_backups('demo'), [])
        self.assertFalse((self.config / 'memory-dreaming' / 'backups').exists())
        self.assertEqual(ma.run(self.plan(self.OPS, project='demo'))['status'], 'dry-run')

    def test_dry_run_shows_backup_project_and_approval(self):
        diff = ma.run(self.plan(self.OPS))['diff']
        lines = diff.splitlines()
        self.assertEqual(lines[1], '# backup project: demo')
        self.assertTrue(lines[0].startswith('# memory_dir: '))
        self.assertEqual(sum(l.startswith('# approval: ') for l in lines), 1)

    def test_control_chars_and_trailing_dot_space_rejected(self):
        bad = ['a\nb.md', 'a\x00.md', 'a\x1b.md', 'a\x7f.md', 'a\rb.md', 'x\n+++ b/MEMORY.md.md',
               'archive./x.md', 'archive /x.md', 'archive../x.md', 'ARCHIVE./x.md', 'sub./x.md', 'x. .md ', 'a.md.', 'a. ']
        for path in bad:
            for op in ('write_file', 'archive_file'):
                with self.subTest(path=path, op=op), self.assertRaises(ma.PlanError):
                    ma.run(self.plan([{'op': op, 'path': path, 'content': 'x'}]))
        self.assertFalse((self.memory / 'archive').exists())

    def test_apply_requires_matching_approval(self):
        plan = self.plan(self.OPS)
        token = ma.run(plan)['approval']
        before = ma.snapshot(self.memory)
        for bad in (None, '', '   ', 'x' * 16, token[:-1] + ('0' if token[-1] != '0' else '1'), token[:8]):
            with self.subTest(approval=bad):
                result = ma.run(plan, apply=True, approval=bad)
                self.assertEqual(result['status'], 'refused')
                self.assertIn('承認の印', result['reason'])
        self.assertEqual(ma.snapshot(self.memory), before)
        self.assertEqual(mb.list_backups('demo'), [])
        self.assertEqual(ma.run(plan, apply=True, approval=token)['status'], 'applied')

    def test_approval_is_bound_to_the_diff(self):
        token = ma.run(self.plan(self.OPS))['approval']
        ops = [dict(op) for op in self.OPS]
        ops[0]['content'] = topic('a', 'a', 'user', 'different text')
        result = ma.run(self.plan(ops), apply=True, approval=token)
        self.assertEqual(result['status'], 'refused')
        self.assertIn('合わない', result['reason'])
        self.assertIn('old text', (self.memory / 'a.md').read_text(encoding='utf-8'))

    def test_valid_approval_still_hits_hash_and_idle_checks(self):
        plan = self.plan(self.OPS)
        token = ma.run(plan)['approval']
        plan['base_hashes']['a.md'] = 'x' * 64  # 差分の本文には出ない食い違い
        result = ma.run(plan, apply=True, approval=token)
        self.assertEqual(result['status'], 'refused')
        self.assertIn('変わった', result['reason'])
        plan = self.plan(self.OPS)
        self.write('recent.md', topic('r', 'r', 'user', 'now'), old=False)
        plan['base_hashes']['recent.md'] = ma.sha256_file(self.memory / 'recent.md')
        result = ma.run(plan, apply=True, approval=token)
        self.assertEqual(result['status'], 'refused')
        self.assertIn('直近', result['reason'])

    def test_auto_mode_applies_without_approval(self):
        settings = self.config / 'memory-dreaming' / 'settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text('{"mode": "auto"}', encoding='utf-8')
        self.assertEqual(ma.run(self.plan(self.OPS), apply=True)['status'], 'applied')

    def test_auto_mode_still_rejects_wrong_approval(self):
        settings = self.config / 'memory-dreaming' / 'settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text('{"mode": "auto"}', encoding='utf-8')
        self.assertEqual(ma.run(self.plan(self.OPS), apply=True, approval='0' * 16)['status'], 'refused')


if __name__ == '__main__':
    unittest.main()
