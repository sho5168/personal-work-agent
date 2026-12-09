"""docs/components.md（部品の地図）が、実際の scripts/・skills/ と合っていて、柱ごとの import の決まりが守られていること。

- scripts/*.py と skills/*/ が、1つずつ表にある（足りない・二重・知らない柱はエラー）
- import（関数の中も含む）が、依存の決まりに合う。例外は docs/components.md の「許す例外」の表だけ
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / 'docs' / 'components.md'
PILLARS = ('入口', '土台', '記憶関連', '定期実行', '学習支援', 'スキル開発')
OWN_PILLAR = ('定期実行', '学習支援', 'スキル開発')


def parse():
    """(scripts の表, skills の表, 例外の表)。表は {部品: 柱}、例外は {(使う側, 使われる側)}。"""
    tables = {'scripts': {}, 'skills': {}}
    duplicates, exceptions = [], set()
    section = None
    for line in DOC.read_text(encoding='utf-8').splitlines():
        if line.startswith('#'):
            section = ('scripts' if 'スクリプト' in line else 'skills' if 'スキル（' in line
                       else 'exceptions' if '許す例外' in line else None)
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.startswith('|') or section is None or cells[0] in ('部品', '使う側') or set(cells[0]) <= set('-'):
            continue
        if section == 'exceptions':
            exceptions.add((cells[0], cells[1]))
        elif len(cells) == 3:
            if cells[0] in tables[section]:
                duplicates.append(cells[0])
            tables[section][cells[0]] = cells[1]
    return tables['scripts'], tables['skills'], exceptions, duplicates


def imports_of(path):
    """スクリプトが import する、同じ scripts/ の中のモジュール名（関数の中の import も含む）。"""
    names = {p.stem for p in (ROOT / 'scripts').glob('*.py')}
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            found.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split('.')[0])
    return {n for n in found if n in names}


class Components(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scripts, cls.skills, cls.exceptions, cls.duplicates = parse()

    def test_every_part_is_listed_once(self):
        self.assertEqual(self.duplicates, [], '表に二重に載っている')
        real_scripts = {p.stem for p in (ROOT / 'scripts').glob('*.py')}
        real_skills = {p.name for p in (ROOT / 'skills').iterdir() if p.is_dir()}
        self.assertEqual(sorted(real_scripts - set(self.scripts)), [], 'docs/components.md に無いスクリプト')
        self.assertEqual(sorted(set(self.scripts) - real_scripts), [], '表にあるが実在しないスクリプト')
        self.assertEqual(sorted(real_skills - set(self.skills)), [], 'docs/components.md に無いスキル')
        self.assertEqual(sorted(set(self.skills) - real_skills), [], '表にあるが実在しないスキル')

    def test_pillars_are_known(self):
        for table in (self.scripts, self.skills):
            for name, pillar in table.items():
                self.assertIn(pillar, PILLARS, '%s の柱が不明: %s' % (name, pillar))

    def test_exceptions_are_real(self):
        for user, used in self.exceptions:
            self.assertIn(used, imports_of(ROOT / 'scripts' / (user + '.py')), '使われていない例外: %s -> %s' % (user, used))

    def test_dependency_rule(self):
        problems = []
        for name, pillar in sorted(self.scripts.items()):
            if pillar == '入口':
                continue
            allowed = {'土台'} if pillar == '土台' else {'土台', '記憶関連'} | ({pillar} if pillar in OWN_PILLAR else set())
            for used in sorted(imports_of(ROOT / 'scripts' / (name + '.py'))):
                if used == name or (name, used) in self.exceptions:
                    continue
                if self.scripts.get(used) not in allowed:
                    problems.append('%s（%s）が %s（%s）を import している' % (name, pillar, used, self.scripts.get(used)))
        self.assertEqual(problems, [])


if __name__ == '__main__':
    unittest.main()
