"""開発用の道具（写しの同期・スキル点検）がリポジトリの外へ出ないことの点検（標準ライブラリだけ）。"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import sync_one_memory  # noqa: E402


def load_analyzer():
    spec = importlib.util.spec_from_file_location('analyze_skill_under_test', ROOT / 'skills' / 'skill-architecture' / 'scripts' / 'analyze_skill.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SyncContainment(unittest.TestCase):
    def test_stale_files_never_leave_the_root(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            root = base / 'repo'
            (root / 'tools').mkdir(parents=True)
            outside = base / 'outside.txt'
            outside.write_text('x', encoding='utf-8')
            (root / 'scripts').mkdir()
            (root / 'scripts' / 'old.py').write_text('x', encoding='utf-8')
            manifest = {'files': {'scripts/old.py': 'h', '../outside.txt': 'h', str(outside): 'h'}}
            (root / 'tools' / 'ONE_MEMORY_UPSTREAM.json').write_text(json.dumps(manifest), encoding='utf-8')
            src = base / 'src'
            (src / 'skills').mkdir(parents=True)
            with mock.patch.object(sync_one_memory, 'ROOT', root):
                stale = sync_one_memory.stale_files(src, [])
                self.assertEqual(stale, ['scripts/old.py'])
                self.assertFalse(sync_one_memory._removable('../outside.txt'))
                self.assertFalse(sync_one_memory._removable(str(outside)))
                try:
                    (root / 'linked').symlink_to(base, target_is_directory=True)
                except (OSError, NotImplementedError):
                    return
                self.assertFalse(sync_one_memory._removable('linked/outside.txt'))
            self.assertTrue(outside.exists())

    def test_symlinks_in_the_source_are_not_copied(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            secret = base / 'secret.txt'
            secret.write_text('s', encoding='utf-8')
            src = base / 'src'
            (src / 'scripts').mkdir(parents=True)
            (src / 'scripts' / 'ok.py').write_text('x', encoding='utf-8')
            try:
                (src / 'scripts' / 'evil.py').symlink_to(secret)
                (src / 'templates').symlink_to(base, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('symlink unavailable')
            self.assertEqual(sync_one_memory.source_files(src), ['scripts/ok.py'])


class AnalyzerContainment(unittest.TestCase):
    def test_symlinks_leaving_the_skill_are_skipped(self):
        analyzer = load_analyzer()
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            outside = base / 'outside'
            outside.mkdir()
            (outside / 'secret.md').write_text('s', encoding='utf-8')
            skill = base / 'skill'
            (skill / 'scripts').mkdir(parents=True)
            (skill / 'SKILL.md').write_text('x', encoding='utf-8')
            try:
                (skill / 'scripts' / 'leak.md').symlink_to(outside / 'secret.md')
                (skill / 'refdir').symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('symlink unavailable')
            self.assertEqual([p.as_posix() for p in analyzer.relative_files(skill)], ['SKILL.md'])


class Workflows(unittest.TestCase):
    def test_every_workflow_limits_the_token_to_read(self):
        for path in sorted((ROOT / '.github' / 'workflows').glob('*.yml')):
            with self.subTest(path=path.name):
                self.assertRegex(path.read_text(encoding='utf-8'), r'(?m)^permissions:\n  contents: read$')


if __name__ == '__main__':
    unittest.main()
