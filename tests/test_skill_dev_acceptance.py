"""skill-dev が、本文を書く前に合格の条件を決める手順を持つことの確認。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / 'skills' / 'skill-dev' / 'SKILL.md').read_text(encoding='utf-8')


class SkillDevAcceptance(unittest.TestCase):
    def test_acceptance_step_exists(self):
        self.assertIn('合格の条件を先に決める', TEXT)

    def test_refers_to_existing_test_skills_and_location(self):
        for word in ('skill-create', 'skill-review', 'skill-test', '.agent/skill-tests/'):
            self.assertIn(word, TEXT)

    def test_case_fields_and_fix_skill_not_case(self):
        for word in ('依頼', '入力', '期待する結果', 'ケースは変えない'):
            self.assertIn(word, TEXT)


if __name__ == '__main__':
    unittest.main()
