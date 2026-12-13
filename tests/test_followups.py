"""1.1.5 の直し（UTF-8・改行・リンク先・上限超過・場所の判定・frontmatter）の回帰テスト。"""
import unittest
from pathlib import Path

from helpers import HomeCase, topic
import claude_memory as cm
import memory_apply as ma
import memory_backup as mb
import memory_check as mc
import memory_hook as hook


class Utf8Guard(HomeCase):
    def plan(self, ops):
        base = ma.snapshot(self.memory)
        return {'memory_dir': str(self.memory), 'base_hashes': base, 'ops': ops}

    def test_non_utf8_file_is_not_touched_on_write_and_archive(self):
        (self.memory / 'bad.md').write_bytes(b'\xff\xfe\x80 not utf8')
        for op in ({'op': 'write_file', 'path': 'bad.md', 'content': 'x'},
                   {'op': 'archive_file', 'path': 'bad.md', 'reason': 'r'}):
            with self.assertRaises(ma.PlanError) as cm_:
                ma.run(self.plan([op]))
            self.assertIn('UTF-8 として読めないので触らない: bad.md', str(cm_.exception))
        self.assertEqual((self.memory / 'bad.md').read_bytes(), b'\xff\xfe\x80 not utf8')


class Newlines(HomeCase):
    def test_write_atomic_normalizes_crlf(self):
        p = self.memory / 'x.md'
        ma.write_atomic(p, 'a\r\nb\r\n')
        self.assertEqual(p.read_bytes(), b'a\nb\n')

    def test_manifest_uses_lf(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        dest = mb.backup(self.memory, 'demo')
        self.assertNotIn(b'\r', (dest / 'manifest.json').read_bytes())


class Links(HomeCase):
    def test_normalize_backslash_then_dot_slash(self):
        self.assertEqual(cm.normalize_target('.\\a\\b.md'), 'a/b.md')
        self.assertEqual(cm.normalize_target('./a.md#x'), 'a.md')

    def test_drive_letter_is_not_external(self):
        self.assertFalse(cm.is_external('C:/x/a.md'))
        self.assertTrue(cm.is_external('https://example.com/a.md'))

    def test_link_outside_memory_dir_is_broken(self):
        (self.memory.parent / 'secret.md').write_text('x', encoding='utf-8')
        self.write('MEMORY.md', '- [S](../secret.md)\n- [Abs](%s)\n' % (self.memory.parent / 'secret.md').as_posix())
        r = mc.analyze(self.memory)
        self.assertEqual(len(r['broken_links']), 2)
        self.assertTrue(all(b.get('outside') for b in r['broken_links']))


class OverLimit(HomeCase):
    def test_byte_over_reports_dropped_lines_and_bytes(self):
        line = '- [A](a.md) ' + 'x' * 988 + '\n'  # 約 1KB
        self.write('MEMORY.md', line * 40)
        r = mc.analyze(self.memory)
        ix = r['index']
        self.assertTrue(ix['over_limit'])
        self.assertLess(ix['lines'], cm.INDEX_MAX_LINES)
        self.assertGreater(ix['dropped_lines'], 0)
        self.assertGreater(ix['dropped_bytes'], 0)
        self.assertIn('バイト超過', mc.render_text(r))
        self.assertIn('バイト超過', hook.findings(r)[0][0][1])

    def test_line_over_has_no_bytes(self):
        self.write('MEMORY.md', '- [A](a.md)\n' * 210)
        ix = mc.analyze(self.memory)['index']
        self.assertEqual(ix['dropped_lines'], 10)
        self.assertEqual(ix['dropped_bytes'], 0)


class Locate(HomeCase):
    def test_rejects_dot_names_and_resolves(self):
        root = self.config / 'projects'
        self.assertIsNone(hook.locate({'transcript_path': str(root / 'demo' / 'memory' / 'x.jsonl')}))
        self.assertEqual(hook.locate({'transcript_path': str(root / 'demo' / 's.jsonl')})['name'], 'demo')
        self.assertIsNone(hook.locate({'transcript_path': str(root / 'demo' / '..' / 's.jsonl')}))
        self.assertIsNone(hook.locate({'transcript_path': str(root / '.' / 's.jsonl')}))

    def test_quick_scan_only_excludes_top_level(self):
        self.write('MEMORY.md', 'x\n')
        self.write('a.md', 'a')
        self.write('sub/MEMORY.md', 'b')
        self.write('sub/archive/c.md', 'c')
        self.write('archive/d.md', 'd')
        self.assertEqual(hook.quick_scan(self.memory)[2], 3)  # a.md, sub/MEMORY.md, sub/archive/c.md


class Frontmatter(unittest.TestCase):
    def parse(self, body):
        return cm.parse_frontmatter('---\n%s\n---\nbody\n' % body)[0]

    def test_trailing_comment_stripped_only_when_unquoted(self):
        d = self.parse('name: abc # note\ndescription: "a # b"\ntype: user#x')
        self.assertEqual(d['name'], 'abc')
        self.assertEqual(d['description'], 'a # b')
        self.assertEqual(d['type'], 'user#x')

    def test_one_sided_quote_kept(self):
        self.assertEqual(self.parse("name: 'abc")['name'], "'abc")

    def test_deeper_nested_keys_do_not_overwrite(self):
        d = self.parse('metadata:\n  type: user\n  extra:\n    type: bogus\n  name: n')
        self.assertEqual(d['metadata']['type'], 'user')
        self.assertEqual(d['type'], 'user')
        self.assertEqual(d['name'], 'n')


if __name__ == '__main__':
    unittest.main()
