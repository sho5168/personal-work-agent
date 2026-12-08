import json
import os
import time
import unittest

from helpers import HomeCase, topic
import claude_memory as cm


class Locate(HomeCase):
    def test_default_and_projects(self):
        self.assertEqual(cm.config_dir(), self.config)
        (self.config / 'projects' / 'empty').mkdir()
        names = [p['name'] for p in cm.projects()]
        self.assertEqual(names, ['demo'])

    def test_config_dir_env(self):
        other = self.home / 'other'
        (other / 'projects' / 'x' / 'memory').mkdir(parents=True)
        os.environ['CLAUDE_CONFIG_DIR'] = str(other)
        self.assertEqual([p['name'] for p in cm.projects()], ['x'])

    def test_auto_memory_directory_override(self):
        custom = self.home / 'mine'
        custom.mkdir()
        self.config.joinpath('settings.json').write_text(json.dumps({'autoMemoryDirectory': str(custom)}))
        self.assertEqual(cm.projects(), [{'name': 'custom', 'memory_dir': custom}])

    def test_bad_settings_ignored(self):
        self.config.joinpath('settings.json').write_text('{oops')
        self.assertIsNone(cm.auto_memory_override())
        self.assertEqual(len(cm.projects()), 1)

    def test_no_memory(self):
        os.environ['CLAUDE_CONFIG_DIR'] = str(self.home / 'nothing')
        self.assertEqual(cm.projects(), [])

    def test_mode(self):
        self.assertEqual(cm.dream_mode(), 'propose')
        p = cm.dream_settings_path()
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({'mode': 'auto'}))
        self.assertEqual(cm.dream_mode(), 'auto')
        p.write_text(json.dumps({'mode': 'whatever'}))
        self.assertEqual(cm.dream_mode(), 'propose')


class Parse(HomeCase):
    def test_frontmatter(self):
        front, body = cm.parse_frontmatter(topic('a', 'desc: with colon', 'feedback', 'hello'))
        self.assertEqual(front, {'name': 'a', 'description': 'desc: with colon', 'type': 'feedback'})
        self.assertEqual(body.strip(), 'hello')
        self.assertEqual(cm.parse_frontmatter('no front'), (None, 'no front'))

    def test_frontmatter_nested_metadata(self):
        text = '\ufeff---\r\nname: "slug"\r\n# comment\r\ndescription: one line\r\nmetadata:\r\n  type: \'feedback\'\r\n  tags:\r\n    - x\r\nlist:\r\n- a\r\n---\r\nbody'
        front, body = cm.parse_frontmatter(text)
        self.assertEqual(front['name'], 'slug')
        self.assertEqual(front['type'], 'feedback')
        self.assertEqual(front['metadata']['type'], 'feedback')
        self.assertEqual(body, 'body')

    def test_frontmatter_top_level_wins_over_metadata(self):
        front, _ = cm.parse_frontmatter('---\nname: a\ntype: user\nmetadata:\n  type: project\n---\nx')
        self.assertEqual(front['type'], 'user')

    def test_index_entries(self):
        text = '# Memory\n- [A](a.md) — note\n* [B](sub/b.md)\nplain\n'
        entries = cm.parse_index(text)
        self.assertEqual([(e['line'], e['target']) for e in entries], [(2, 'a.md'), (3, 'sub/b.md')])
        self.assertTrue(cm.is_external('https://x.y'))
        self.assertEqual(cm.normalize_target('./a.md#sec'), 'a.md')

    def test_topic_files_skip_index_and_archive(self):
        self.write('MEMORY.md', '- [A](a.md)\n')
        self.write('a.md', topic())
        self.write('archive/2026-01-01/old.md', 'x')
        self.write('sub/b.md', 'plain')
        self.assertEqual(sorted(cm.topic_files(self.memory)), ['a.md', 'sub/b.md'])

    def test_recently_modified(self):
        old = self.write('a.md', 'x')
        new = self.write('b.md', 'y', old=False)
        self.assertEqual(cm.recently_modified([old, new]), [str(new)])

    def test_future_mtime_is_not_recent(self):
        p = self.write('f.md', 'x')
        future = time.time() + 3600
        os.utime(str(p), (future, future))
        self.assertEqual(cm.recently_modified([p]), [])


if __name__ == '__main__':
    unittest.main()
