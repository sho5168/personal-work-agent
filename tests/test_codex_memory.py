"""Codex のメモリ（host: codex）の対象化。仮の HOME だけを使い、実際の ~/.codex には触れない。"""
import json
import os
import unittest
from unittest import mock

from helpers import HomeCase, topic, OLD
import claude_memory as cm
import memory_apply as ma
import memory_backup as mb
import memory_check as mc
import memory_hook as mh


class CodexCase(HomeCase):
    def setUp(self):
        super().setUp()
        os.environ.pop('CODEX_HOME', None)
        self.codex = self.home / '.codex' / 'memories'
        self.codex.mkdir(parents=True)
        self.put('MEMORY.md', '# Memory\n- a fact\n')
        self.put('memory_summary.md', 'summary\n')
        self.put('raw_memories.md', 'raw\n')
        self.put('rollout_summaries/t1.md', 'evidence\n')
        self.put('skills/x/SKILL.md', 'skill\n')
        self.put('notes.md', 'notes one\n')
        self.put('notes2.md', 'notes one\n')

    def put(self, rel, text):
        p = self.codex / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(str(p), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        os.utime(str(p), (OLD, OLD))
        return p

    def plan(self, ops):
        base = ma.snapshot(self.codex)
        for op in ops:
            if op.get('path') and op['path'] not in base:
                base[op['path']] = None
        return {'memory_dir': str(self.codex), 'base_hashes': base, 'ops': ops}


class Discover(CodexCase):
    def test_codex_listed_after_claude_with_host(self):
        names = [(p['name'], cm.host_of(p)) for p in cm.projects()]
        self.assertEqual(names, [('demo', 'claude'), ('codex', 'codex')])

    def test_codex_home_env_and_v2(self):
        other = self.home / 'ch'
        (other / 'memories_v2').mkdir(parents=True)
        with mock.patch.dict(os.environ, {'CODEX_HOME': str(other)}):
            self.assertEqual([p['name'] for p in cm.codex_projects()], ['codex-v2'])

    def test_can_be_turned_off(self):
        d = self.config / 'memory-dreaming'
        d.mkdir(parents=True)
        (d / 'settings.json').write_text(json.dumps({'codex': False}), encoding='utf-8')
        self.assertEqual(cm.codex_projects(), [])
        self.assertIsNotNone(cm.memory_dir_problem(self.codex))

    def test_unrelated_dir_still_refused(self):
        self.assertIsNotNone(cm.memory_dir_problem(self.home / '.codex'))


class Check(CodexCase):
    def test_protected_files_not_analyzed_and_no_claude_rules(self):
        r = mc.analyze(self.codex, host='codex')
        self.assertEqual(sorted(r['frontmatter_issues']), [])
        self.assertEqual(r['orphans'], [])
        self.assertFalse(r['index']['over_limit'])
        self.assertEqual(r['counts']['topic_files'], 2)  # notes.md と notes2.md だけ
        self.assertEqual(len(r['duplicates']), 1)
        self.assertIn('Codex', mc.render_text(r))


class Apply(CodexCase):
    def test_protected_paths_refused(self):
        for rel in ('raw_memories.md', 'memory_summary.md', 'rollout_summaries/t1.md', 'Skills/x/SKILL.md'):
            with self.assertRaises(ma.PlanError, msg=rel):
                ma.run(self.plan([{'op': 'archive_file', 'path': rel}]))

    def test_claude_md_target_refused(self):
        with self.assertRaises(ma.PlanError):
            ma.run(self.plan([{'op': 'write_file', 'target': 'user_claude_md', 'content': 'x'}]))

    def test_auto_mode_still_needs_approval_for_codex(self):
        d = self.config / 'memory-dreaming'
        d.mkdir(parents=True)
        (d / 'settings.json').write_text(json.dumps({'mode': 'auto'}), encoding='utf-8')
        plan = self.plan([{'op': 'archive_file', 'path': 'notes2.md', 'reason': 'dup'}])
        result = ma.run(plan, apply=True)
        self.assertEqual(result['status'], 'refused')
        self.assertTrue((self.codex / 'notes2.md').is_file())

    def test_approved_apply_backs_up_and_archives(self):
        plan = self.plan([{'op': 'archive_file', 'path': 'notes2.md', 'reason': 'dup'}])
        dry = ma.run(plan)
        self.assertIn('# host: codex', dry['diff'])
        self.assertIn('# backup project: codex', dry['diff'])
        result = ma.run(plan, apply=True, approval=dry['approval'])
        self.assertEqual(result['status'], 'applied')
        self.assertFalse((self.codex / 'notes2.md').exists())
        self.assertTrue((mb.backup_root() / 'codex').is_dir())
        self.assertTrue((self.codex / 'rollout_summaries' / 't1.md').is_file())


class Hook(CodexCase):
    n = 0

    def event(self):
        Hook.n += 1
        return {'session_id': 'cx%d' % Hook.n, 'cwd': '/work/x'}

    def run_hook(self, host):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            mh.session_start(self.event(), host=host)
        return buf.getvalue()

    def test_codex_host_nudges_on_duplicates_then_throttles(self):
        out = self.run_hook('codex')
        self.assertIn('Codex のメモリ', json.loads(out)['hookSpecificOutput']['additionalContext'])
        self.assertIn('重複', out)
        self.assertEqual(self.run_hook('codex'), '')  # 20時間は黙る（重複が残っていても。いまは「重い」問題ではない）

    def test_codex_host_quiet_when_tidy(self):
        (self.codex / 'notes2.md').unlink()
        self.assertEqual(self.run_hook('codex'), '')

    def test_other_hosts_have_no_target(self):
        for host in ('cursor', 'antigravity'):
            self.assertEqual(self.run_hook(host), '')

    def test_claude_host_ignores_codex_memory(self):
        self.assertEqual(self.run_hook('claude-code'), '')

    def test_hooks_off_stops_codex_too(self):
        d = self.config / 'memory-dreaming'
        d.mkdir(parents=True)
        (d / 'settings.json').write_text(json.dumps({'hooks': False}), encoding='utf-8')
        self.assertEqual(self.run_hook('codex'), '')


if __name__ == '__main__':
    unittest.main()
