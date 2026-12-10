"""growth_report.py（週ごとの成長の数字）の確認。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import growth_report  # noqa: E402

TODAY = date(2026, 11, 30)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


class Growth(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # 今週（11-24〜11-30）
        write(self.root / 'diary' / '2026-11-29.md', '# x\n\n## ログ\n- 10:00〜10:30（文章）[訂正] 議事録の直し — 口調\n'
              '- 11:00〜11:30（文章） 週報の下書き — 作成\n- 14:00〜14:30（文章） 週報の下書き — 別の週\n')
        write(self.root / 'diary' / '2026-11-27.md', '# x\n\n## ログ\n- 09:00 [不満] 要約が長い\n- 10:00〜10:20（調べもの） 週報の下書き — 3回目\n')
        # 先週（11-17〜11-23）
        write(self.root / 'diary' / '2026-11-20.md', '# x\n\n## ログ\n- 10:00 [訂正] a\n- 10:10 [訂正] b\n- 10:20 [不満] c\n')
        write(self.root / 'decisions.md', '# 決定ログ\n\n- 2026-11-29 [仕事] 週次は火曜\n- 2026-11-28 [仕事] 自己改善: 議事録スキルを新しく作った\n'
              '- 2026-11-27 [仕事] 自己改善の効果: 議事録スキル — 効いた\n- 2026-11-26 [仕事] 自己改善の効果: 週報の規則とスキル — 混ざっていて分からない\n- 2026-11-20 [仕事] 古い決定\n')
        write(self.root / 'decisions' / '2026-10.md', '# decisions 2026-10\n\n- 2026-10-20 [仕事] 月別へ移った行\n')

    def tearDown(self):
        self.tmp.cleanup()

    def test_counts_and_trend(self):
        report = growth_report.build(self.root, TODAY, 4)
        this, last = report['weeks'][0], report['weeks'][1]
        self.assertEqual((this['corrections'], this['complaints']), (1, 1))
        self.assertEqual((last['corrections'], last['complaints']), (2, 1))
        self.assertEqual(this['decisions'], 4)
        self.assertEqual(this['new_skills'], 1)
        self.assertEqual(this['effect']['効いた'], 1)
        self.assertEqual(this['effect']['混ざっていて分からない'], 1)
        self.assertEqual(last['decisions'], 1)
        self.assertEqual(this['repeated'], [{'topic': '週報の下書き', 'times': 3}])
        self.assertEqual(report['weeks'][3]['decisions'], 0)
        self.assertEqual(report['diary_days'], 3)

    def test_banned_words_are_masked_in_repeated_topics(self):
        write(self.root / 'settings.md', '# 設定\n\n## 機密の扱い（confidentiality）\n\n- 禁止語：週報\n')
        report = growth_report.build(self.root, TODAY, 4)
        topics = [r['topic'] for week in report['weeks'] for r in week['repeated']]
        self.assertTrue(topics)
        self.assertTrue(all('週報' not in t for t in topics))
        self.assertNotIn('週報', json.dumps(report, ensure_ascii=False))
        self.assertNotIn('週報', growth_report.render(report))

    def test_render_is_plain_japanese(self):
        text = growth_report.render(growth_report.build(self.root, TODAY, 4))
        self.assertIn('「訂正」の印: 今週 1件、先週 2件 → 減りました（よい動きです）', text)
        self.assertIn('「不満」の印: 今週 1件、先週 1件 → 変わりません', text)
        self.assertIn('決定ログに足した行: 今週 4件、先週 1件 → 増えました', text)
        self.assertIn('効いた 1', text)
        self.assertIn('混ざっていて分からない 1', text)
        self.assertIn('週報の下書き 3回', text)

    def test_empty_vault(self):
        with tempfile.TemporaryDirectory() as empty:
            text = growth_report.render(growth_report.build(Path(empty), TODAY, 2))
        self.assertIn('日記がまだありません', text)
        self.assertIn('今週 0件', text)

    def test_command_line(self):
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'growth_report.py'), '--vault', str(self.root), '--today', '2026-11-30', '--json'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(json.loads(done.stdout.decode('utf-8'))['ok'])
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'growth_report.py'), '--vault', str(self.root / 'none')],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertEqual(done.returncode, 1)
        self.assertIn('出せません', done.stdout.decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
