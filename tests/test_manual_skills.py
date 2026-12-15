"""人が呼ぶだけのスキル（front matter の `disable-model-invocation: true`）の確認。仮のフォルダだけを使う。

- キーを読む・写しても消えない
- プラグインの標準のスキルのうち、キーを付けてよいのは「人がわざわざ始めるだけ」のもの。ほかのスキル・指揮の1枚・フック・定期実行が
  モデルに呼ばせているスキルに付けると、モデルが呼べなくなる。名前の言及を点検して、付けたら落とす。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import work_skills  # noqa: E402

# 入口の約束・フック・定期実行・ほかの手順書がモデルに呼ばせるスキルは、必ずモデルから見える
MUST_STAY_VISIBLE = ('using-personal-work-agent', 'setup', 'work-setup', 'dream', 'dreaming', 'briefing', 'mail-check',
                     'self-improvement', 'ai-usage', 'memory-core', 'memory-conventions', 'memory-bootstrap', 'agent-core')
# モデルに見せる文（指揮・フック・定期実行の依頼文）
MODEL_TEXT_FILES = ('rules/AGENTS.md', 'scripts/memory_hook.py', 'scripts/memory_boot.py', 'scripts/conductor.py',
                    'scripts/upkeep_rules.py', 'scripts/memory_extension.py')


def mention(name, text):
    return re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(name), text) is not None


class ManualKey(unittest.TestCase):
    def test_key_values(self):
        for value, expected in (('true', True), ('True', True), ('"true"', True), ('false', False), ('', False), ('no', False)):
            text = '---\nname: x\ndescription: y\ndisable-model-invocation: %s\n---\n' % value
            self.assertEqual(work_skills.is_manual_only(text), expected, value)
        self.assertFalse(work_skills.is_manual_only('---\nname: x\n---\n'))
        self.assertFalse(work_skills.is_manual_only('本文だけ'))
        # 本文の中の同じ文字列は、キーではない
        self.assertFalse(work_skills.is_manual_only('---\nname: x\n---\ndisable-model-invocation: true\n'))

    def test_front_matter_still_reads_name_and_description(self):
        text = '---\nname: x\ndescription: y\ndisable-model-invocation: true\n---\n'
        self.assertEqual(work_skills.front_matter(text), {'name': 'x', 'description': 'y'})

    def test_vault_skill_reports_manual_and_copy_keeps_the_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            vault = base / 'vault'
            (vault / 'skills' / 'only-me').mkdir(parents=True)
            body = '---\nname: only-me\ndescription: 人が呼ぶ\ndisable-model-invocation: true\n---\n手順\n'
            (vault / 'skills' / 'only-me' / 'SKILL.md').write_text(body, encoding='utf-8')
            (vault / 'settings.md').write_text('# 設定\n', encoding='utf-8')
            skills = work_skills.vault_skills(vault)
            self.assertTrue(skills[0]['manual'])
            target = base / 'target'
            target.mkdir()
            self.assertEqual(work_skills.sync_skills(skills, target)[0], ['only-me'])
            self.assertEqual((target / 'only-me' / 'SKILL.md').read_text(encoding='utf-8'), body)


class BundledSkills(unittest.TestCase):
    def skills(self):
        found = {}
        for path in sorted((ROOT / 'skills').glob('*/SKILL.md')):
            found[path.parent.name] = path.read_text(encoding='utf-8')
        return found

    def test_required_skills_stay_model_visible(self):
        skills = self.skills()
        for name in MUST_STAY_VISIBLE:
            if name in skills:
                self.assertFalse(work_skills.is_manual_only(skills[name]), '%s はモデルが呼ぶので disable-model-invocation を付けない' % name)

    def test_manual_skills_are_not_referenced_by_model_text(self):
        skills = self.skills()
        manual = [n for n, t in skills.items() if work_skills.is_manual_only(t)]
        for name in manual:
            for other, text in skills.items():
                if other != name:
                    self.assertFalse(mention(name, text), '%s を %s の手順書が呼んでいる。モデルが呼べなくなる' % (name, other))
            for relative in MODEL_TEXT_FILES:
                text = (ROOT / relative).read_text(encoding='utf-8')
                self.assertFalse(mention(name, text), '%s を %s が呼んでいる。モデルが呼べなくなる' % (name, relative))


if __name__ == '__main__':
    unittest.main()
