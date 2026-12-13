import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date

from helpers import HomeCase, topic
import memory_check as mh


class Check(HomeCase):
    def report(self, **kw):
        return mh.analyze(self.memory, today=date(2026, 12, 3), **kw)

    def test_clean_memory_has_no_issues(self):
        self.write('MEMORY.md', '- [A](a.md) — one\n')
        self.write('a.md', topic('a', 'about a', 'user', 'The user likes tea.'))
        r = self.report()
        self.assertEqual(r['counts']['issues'], 0)
        self.assertFalse(r['index']['over_limit'])
        self.assertIn('問題は見つからなかった', mh.render_text(r))

    def nested(self, name, typ):
        return '---\nname: %s\ndescription: d\nmetadata:\n  type: %s\n---\nbody\n' % (name, typ)

    def test_nested_metadata_type_accepted(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', self.nested('a', 'feedback'))
        self.assertEqual(self.report()['frontmatter_issues'], [])

    def test_nested_invalid_type_flagged(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', self.nested('a', 'bogus'))
        self.assertEqual([(m['problem'], m['type']) for m in self.report()['frontmatter_issues']],
                         [('invalid_type', 'bogus')])

    def test_top_level_and_mixed(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n- [C](c.md)\n')
        self.write('a.md', topic('a', 'about a', 'user', 'x'))
        self.write('b.md', self.nested('b', 'project'))
        self.write('c.md', '---\nname: c\nmetadata:\n  other: 1\n---\nx\n')
        issues = {m['file']: m for m in self.report()['frontmatter_issues']}
        self.assertEqual(list(issues), ['c.md'])
        self.assertEqual(issues['c.md']['fields'], ['description', 'type'])

    def test_index_over_limit_by_lines_and_bytes(self):
        self.write('MEMORY.md', ''.join('- [t](t%d.md)\n' % i for i in range(210)))
        r = self.report()
        self.assertTrue(r['index']['over_limit'])
        self.assertEqual(r['index']['dropped_lines'], 10)
        self.write('MEMORY.md', 'x' * 26000 + '\n')
        r = self.report()
        self.assertTrue(r['index']['over_limit'])
        self.assertEqual(r['index']['dropped_lines'], 1)  # 途中で切れる行も落ちる

    def test_near_limit(self):
        self.write('MEMORY.md', '\n'.join('line' for _ in range(170)))
        r = self.report()
        self.assertTrue(r['index']['near_limit'])
        self.assertFalse(r['index']['over_limit'])

    def test_broken_links_and_orphans(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [Gone](gone.md)\n- [Web](https://example.com)\n')
        self.write('a.md', topic())
        self.write('lonely.md', topic('l', 'l', 'project', 'alone'))
        r = self.report()
        self.assertEqual([b['target'] for b in r['broken_links']], ['gone.md'])
        self.assertEqual(r['orphans'], ['lonely.md'])

    def test_missing_frontmatter(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n- [C](c.md)\n')
        self.write('a.md', 'no frontmatter')
        self.write('b.md', '---\nname: b\n---\nbody\n')
        self.write('c.md', topic('c', 'c', 'bogus'))
        problems = {m['file']: m['problem'] for m in self.report()['frontmatter_issues']}
        self.assertEqual(problems, {'a.md': 'no_frontmatter', 'b.md': 'missing_fields', 'c.md': 'invalid_type'})

    def test_oversized(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', topic(body='word ' * 4000))
        self.assertEqual([o['file'] for o in self.report()['oversized']], ['a.md'])

    def test_old_dated(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n')
        self.write('a.md', topic(body='Deadline was 2025-01-15.'))
        self.write('b.md', topic(body='Review on 2026-11-30.'))
        old = self.report()['old_dated']
        self.assertEqual([o['file'] for o in old], ['a.md'])
        self.assertGreater(old[0]['age_days'], 180)

    def test_duplicates(self):
        text = 'The user prefers concise answers with short bullet lists and no extra preamble at all.'
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n- [C](c.md)\n')
        self.write('a.md', topic('a', 'style', 'feedback', text))
        self.write('b.md', topic('b', 'style', 'feedback', text))
        self.write('c.md', topic('c', 'build', 'project', 'Deploys run on Fridays through the staging cluster.'))
        dups = self.report()['duplicates']
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]['files'], ['a.md', 'b.md'])
        self.assertEqual(dups[0]['kind'], 'duplicate')

    def test_japanese_duplicates(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n')
        self.write('a.md', topic('a', '返信', 'feedback', '返信は短く、箇条書きで、前置きなしで書いてほしい。'))
        self.write('b.md', topic('b', '返信', 'feedback', '返信は短く、箇条書きで、前置きなしで書いてほしい！'))
        self.assertEqual(len(self.report()['duplicates']), 1)

    def test_contradiction_candidate(self):
        self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n')
        self.write('a.md', topic('a', 'tests', 'feedback', 'Always mock the database in the integration tests for the billing service.'))
        self.write('b.md', topic('b', 'tests', 'feedback', 'Never mock the database in the integration tests for the billing service, to avoid drift.'))
        r = self.report()
        self.assertEqual(len(r['contradiction_candidates']), 1)
        self.assertEqual(r['duplicates'], [])
        self.assertEqual(r['counts']['issues'], 1)

    def test_contradiction_same_text_with_negation(self):
        cases = [('Always mock the database in the integration tests for the billing service.',
                  'Never mock the database in the integration tests for the billing service.'),
                 ('結合テストではデータベースをモックする。請求サービスの検証では必ずそうする。',
                  '結合テストではデータベースをモックしない。請求サービスの検証では必ずそうする。')]
        for a, b in cases:
            with self.subTest(a=a):
                self.write('MEMORY.md', '- [A](a.md)\n- [B](b.md)\n')
                self.write('a.md', topic('a', 'tests', 'feedback', a))
                self.write('b.md', topic('b', 'tests', 'feedback', b))
                r = self.report()
                self.assertEqual([c['files'] for c in r['contradiction_candidates']], [['a.md', 'b.md']])
                self.assertEqual(r['duplicates'], [])
                self.assertEqual(r['counts']['issues'], 1)

    def test_non_string_frontmatter_values_do_not_crash(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', '---\nname: a\ndescription:\n  Note: x\ntype:\n  Note: y\n---\nbody text\n')
        self.write('b.md', topic('b', 'd', 'user', 'other body'))
        r = self.report()
        fields = {m['file']: m for m in r['frontmatter_issues']}
        self.assertEqual(fields['a.md']['problem'], 'missing_fields')
        self.assertEqual(fields['a.md']['fields'], ['description', 'type'])
        self.assertIn('a.md', mh.render_text(r))

    def test_issue_count_uses_truncated_contradictions(self):
        n = 25
        for i in range(n):
            self.write('p%d.md' % i, topic('p', 'tests', 'feedback', 'Always mock the database in integration tests for service.'))
        self.write('q.md', topic('q', 'tests', 'feedback', 'Never mock the database in integration tests for service.'))
        self.write('MEMORY.md', ''.join('- [x](p%d.md)\n' % i for i in range(n)) + '- [q](q.md)\n')
        r = self.report()
        self.assertEqual(len(r['contradiction_candidates']), 20)
        self.assertEqual(r['counts']['issues'], len(r['duplicates']) + 20)

    def test_active_detection_and_claude_md(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', topic(), old=False)
        claude_md = self.config / 'CLAUDE.md'
        claude_md.write_text('\n'.join('l' for _ in range(250)))
        r = self.report(claude_md=claude_md)
        self.assertTrue(r['active'])
        self.assertIn('a.md', r['recently_modified'])
        self.assertTrue(r['claude_md']['over_recommended'])
        self.assertIn('CLAUDE.md が長い', mh.render_text(r))

    def test_read_only(self):
        self.write('MEMORY.md', '- [A](missing.md)\n')
        before = sorted((p.name, p.stat().st_mtime) for p in self.memory.rglob('*'))
        self.report()
        self.assertEqual(before, sorted((p.name, p.stat().st_mtime) for p in self.memory.rglob('*')))

    def test_cli_json_and_text(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', topic())
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(mh.main(['--json']), 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data[0]['project'], 'demo')
        buf = io.StringIO()
        with redirect_stdout(buf):
            mh.main(['--project', 'demo'])
        self.assertIn('[demo]', buf.getvalue())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(mh.main(['--project', 'nope']), 2)

    def test_no_memory_message(self):
        import shutil
        shutil.rmtree(str(self.config))
        buf = io.StringIO()
        with redirect_stdout(buf):
            mh.main([])
        self.assertIn('見つからない', buf.getvalue())


if __name__ == '__main__':
    unittest.main()
