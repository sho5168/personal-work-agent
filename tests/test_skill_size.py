"""同梱のスキルの大きさの確認: 説明文は毎回の文脈に入るので短く、SKILL.md は200行以内。"""
import re
import unittest
from pathlib import Path

SKILLS = sorted((Path(__file__).resolve().parent.parent / 'skills').glob('*/SKILL.md'))


class Size(unittest.TestCase):
    def test_bundled_skills_stay_small(self):
        total = 0
        for path in SKILLS:
            text = path.read_text(encoding='utf-8')
            with self.subTest(skill=path.parent.name):
                self.assertLessEqual(len(text.splitlines()), 200)
                description = re.search(r'^description:\s*(.*)$', text, re.M).group(1)
                self.assertLessEqual(len(description), 450)
                total += len(description)
        self.assertLess(total, 4000, '利用者のスキルの余地を残す')


if __name__ == '__main__':
    unittest.main()
