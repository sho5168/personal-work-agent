"""開発用の道具（スキル点検）がリポジトリの外へ出ないことの点検（標準ライブラリだけ）。"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def load_analyzer():
    spec = importlib.util.spec_from_file_location('analyze_skill_under_test', ROOT / 'skills' / 'skill-architecture' / 'scripts' / 'analyze_skill.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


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
