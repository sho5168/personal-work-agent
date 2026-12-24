"""lesson_index.py（教訓カードの索引）と skill_budget.py（説明文の予算）の確認。仮のフォルダだけを使う。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import lesson_index  # noqa: E402
import skill_budget  # noqa: E402


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


class Lessons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        base = self.root / 'archive' / 'skill-tests'
        write(base / '2026-11-20-議事録' / 'lesson.md', '場面：会議のあとに決定事項だけ欲しいと言われる\nやること：議事録スキルの出力を決定事項から始める\n根拠：前後比較で条件3つ中3つ合格\n確からしさ：中（比べた実行が2回）\n')
        write(base / '2026-11-25-週報' / 'lesson.md', '場面: 週報の長さを指定される\nやること: 週報スキルに字数の確認を足す\n根拠: 不満の記録2件\n確からしさ: 低（1回きり）\nその後：効いた（2026-12-02）\n')
        write(base / '2026-11-26-要約' / 'lesson.md', '教訓なし\n')
        write(base / '2026-11-27-壊れ' / 'lesson.md', 'ただの文章\n')
        write(base / '2026-11-28-カード無し' / 'result.md', 'x')

    def tearDown(self):
        self.tmp.cleanup()

    def test_index_lists_newest_first_and_skips_empty(self):
        report = lesson_index.build(self.root)
        self.assertEqual([c['skill'] for c in report['cards']], ['週報', '議事録'])
        self.assertEqual(report['no_lesson'], 1)
        self.assertEqual(report['cards'][0]['after'], '効いた（2026-12-02）')
        self.assertIn('場面：週報の長さを指定される', lesson_index.render(report))

    def test_empty(self):
        self.assertEqual(lesson_index.render(lesson_index.build(self.root / 'none')), '教訓カードはまだありません。')

    def test_cli_json(self):
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'lesson_index.py'), '--vault', str(self.root), '--json'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        self.assertEqual(len(json.loads(done.stdout.decode('utf-8'))['cards']), 2)


class Budget(unittest.TestCase):
    def test_plugin_itself_is_within_budget_with_room(self):
        report = skill_budget.build()
        self.assertEqual(report['too_long'], [])
        self.assertFalse(report['over_total'])
        self.assertLess(report['total'], skill_budget.TOTAL - 1000, '利用者のスキルの余地を残す')

    def test_warns_on_long_and_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            write(vault / 'skills' / 'long' / 'SKILL.md', '---\nname: long\ndescription: ' + 'あ' * (skill_budget.PER_SKILL + 1) + '\n---\n本文')
            write(vault / 'skills' / 'ok' / 'SKILL.md', '---\nname: ok\ndescription: 短い説明\n---\n本文')
            report = skill_budget.build(vault / 'skills')
            self.assertEqual([i['name'] for i in report['too_long']], ['long'])
            self.assertIn('警告: long（PC）', skill_budget.render(report))
            report['total'] = skill_budget.TOTAL + 1
            report['over_total'] = True
            self.assertIn('合計が', skill_budget.render(dict(report, too_long=[])).split('\n')[-1])

    def test_manual_only_skills_are_not_counted_and_are_reported_apart(self):
        """`disable-model-invocation: true` のスキルは、モデルに渡す一覧に入らない。合計・1スキルの上限に数えず、別に報告する。"""
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            write(vault / 'skills' / 'manual' / 'SKILL.md',
                  '---\nname: manual\ndescription: ' + 'あ' * (skill_budget.PER_SKILL + 50) + '\ndisable-model-invocation: true\n---\n本文')
            write(vault / 'skills' / 'auto' / 'SKILL.md', '---\nname: auto\ndescription: 短い説明\n---\n本文')
            write(vault / 'skills' / 'off' / 'SKILL.md', '---\nname: off\ndescription: 短い\ndisable-model-invocation: false\n---\n本文')
            report = skill_budget.build(vault / 'skills')
            vault_total = sum(i['chars'] for i in report['skills'] if i['where'] == 'personal')
            self.assertEqual(report['manual_only'], ['manual'])
            self.assertEqual(report['too_long'], [])
            self.assertEqual(report['manual_total'], skill_budget.PER_SKILL + 50)
            self.assertEqual(report['total'], skill_budget.build()['total'] + len('短い説明') + len('短い'))
            self.assertGreater(vault_total, report['total'] - skill_budget.build()['total'])
            self.assertIn('人が呼ぶだけのスキル', skill_budget.render(report))
            self.assertIn('manual', skill_budget.render(report))

    def test_total_over_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            for n in range(14):
                write(vault / 'skills' / ('s%d' % n) / 'SKILL.md', '---\nname: s%d\ndescription: %s\n---\n' % (n, 'い' * 400))
            report = skill_budget.build(vault / 'skills')
            self.assertTrue(report['over_total'])
            self.assertEqual(report['too_long'], [])

    def test_warns_on_too_many_lines(self):
        """行数は front matter 込みのファイル全体。200行は内、201行から警告。人が呼ぶだけのスキルも数える。"""
        def skill(name, lines, extra='', body='本文'):
            head = ['---', 'name: ' + name, 'description: 短い説明'] + ([extra] if extra else []) + ['---']
            return '\n'.join(head + [body] * (lines - len(head))) + '\n'

        self.assertEqual(skill_budget.build()['too_many_lines'], [])
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            limit = skill_budget.MAX_LINES
            write(vault / 'skills' / 'ok' / 'SKILL.md', skill('ok', limit))
            self.assertIn('すべて目安の内。', skill_budget.render(skill_budget.build(vault / 'skills')))
            write(vault / 'skills' / 'big' / 'SKILL.md', skill('big', limit + 1, body='あ' * 200))     # 20000文字を超える
            write(vault / 'skills' / 'manual' / 'SKILL.md', skill('manual', limit + 1, 'disable-model-invocation: true'))
            report = skill_budget.build(vault / 'skills')
            lines = {i['name']: i['lines'] for i in report['skills'] if i['where'] == 'personal'}
            self.assertEqual(lines, {'big': limit + 1, 'manual': limit + 1, 'ok': limit})
            self.assertEqual(report['line_limit'], limit)
            self.assertEqual([i['name'] for i in report['too_many_lines']], ['big', 'manual'])
            text = skill_budget.render(report)
            self.assertIn('警告: big（PC）の SKILL.md が %d行で長い。' % (limit + 1), text)
            self.assertIn('警告: manual（PC）の SKILL.md', text)
            self.assertNotIn('目安の内。', text)


if __name__ == '__main__':
    unittest.main()
