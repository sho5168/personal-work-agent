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

    def test_audit_hit_rate_per_skill(self):
        write(self.root / 'diary' / '2026-11-25.md', '# x\n\n## ログ\n- 09:00〜09:05（その他）[監査] monthly — issue・指摘2件\n'
              '- 09:10〜09:15（その他）[監査] monthly — issue・指摘1件\n- 09:20〜09:25（その他）[監査] monthly — ok・指摘0件\n'
              '- 10:00 [監査の外れ] monthly\n- 10:01 [監査の外れ] monthly\n- 10:02 [監査の当たり] monthly\n'
              '- 11:00〜11:05（その他）[監査] sales — issue・指摘3件\n- 11:10 [監査の当たり] sales\n- 11:11 [監査の外れ] sales\n'
              '- 12:00〜12:05（その他）[監査] tiny — issue・指摘1件\n- 12:10 [監査の外れ] tiny\n')
        report = growth_report.build(self.root, TODAY, 4)
        rows = {r['skill']: r for r in report['audit']}
        self.assertEqual((rows['monthly']['runs'], rows['monthly']['findings'], rows['monthly']['hits'], rows['monthly']['misses']), (3, 3, 1, 2))
        self.assertTrue(rows['monthly']['lighten'])     # 指摘3件以上で、外れが過半数
        self.assertFalse(rows['sales']['lighten'])      # 外れは過半数でない
        self.assertFalse(rows['tiny']['lighten'])       # 指摘が3件に満たない
        self.assertIn('monthly', growth_report.render(report))
        # [監査] の行は「同じ依頼の繰り返し」に数えない
        self.assertEqual(report['weeks'][0]['repeated'], [{'topic': '週報の下書き', 'times': 3}])
        self.assertEqual(growth_report.build(Path(self.root / 'diary'), TODAY, 2)['audit'], [])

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

    def diary(self, day, *lines):
        write(self.root / 'diary' / (day + '.md'), '# x\n\n## ログ\n' + ''.join(line + '\n' for line in lines))

    def repeated(self, weeks=4):
        return {r['topic']: r for r in growth_report.build(self.root, TODAY, weeks)['repeated_requests']}

    def test_monthly_work_is_found_across_three_months(self):
        self.diary('2026-09-30', '- 10:00〜10:30（文章） 9月の月次報告 — 作成')
        self.diary('2026-10-30', '- 10:00〜10:30（文章） 10月の月次報告 — 作成')
        self.diary('2026-11-30', '- 10:00〜10:30（文章） 月次報告（11月分） — 作成')
        report = growth_report.build(self.root, TODAY, 4)
        rows = {r['topic']: r for r in report['repeated_requests']}
        self.assertEqual(rows['月次報告（11月分）'], {'topic': '月次報告（11月分）', 'times': 3, 'days': 3,
                                                'first': '2026-09-30', 'last': '2026-11-30'})
        self.assertNotIn('月次報告', json.dumps(report['weeks'], ensure_ascii=False))
        self.assertIn('直近3か月、同じ依頼の繰り返し: 2 種類（', growth_report.render(report))
        self.assertIn('月次報告（11月分） 3回・最後は 11-30', growth_report.render(report))

    def test_repeat_window_is_91_days(self):
        # 2026-11-30 を含む91日は、2026-09-01 から
        self.diary('2026-08-31', '- 10:00 境界の外の仕事 — a', '- 10:00 境界をまたぐ仕事 — a')
        self.diary('2026-09-01', '- 10:00 境界の内の仕事 — a', '- 10:00 境界をまたぐ仕事 — a')
        self.diary('2026-09-02', '- 10:00 境界の内の仕事 — a', '- 10:00 境界の外の仕事 — a')
        rows = self.repeated()
        self.assertEqual(rows['境界の内の仕事']['first'], '2026-09-01')
        self.assertNotIn('境界の外の仕事', rows)
        self.assertNotIn('境界をまたぐ仕事', rows)
        self.assertIn('境界の内の仕事', self.repeated(weeks=1))

    def test_topic_key_drops_periods_only(self):
        for same in (['10月の月次報告', '11月の月次報告', '2026年12月 月次報告', '月次報告（11月分）', '先月の月次報告', '月次報告 2026-11'],
                     ['第3週の週報', '週報 12/5', '週報（12/1〜12/5）', '今週分の週報', '週報 １２月５日（金）', '2026/11/27 週報'],
                     ['Q3の売上まとめ', '第4四半期の売上まとめ', '第2回売上まとめ']):
            self.assertEqual(len({growth_report.topic_key(t) for t in same}), 1, [growth_report.topic_key(t) for t in same])
        for first, second in (('案件A1の見積り', '案件A2の見積り'), ('3社比較の表', '5社比較の表'), ('10月分析の資料', '10月の資料'),
                              ('3か月計画', '6か月計画'), ('3日間研修の準備', '5日間研修の準備')):
            self.assertNotEqual(growth_report.topic_key(first), growth_report.topic_key(second), (first, second))
        self.assertEqual(growth_report.topic_key('3月の会'), '3月の会')     # 短くなりすぎる題は、元のまま

    def test_run_records_and_audit_lines_are_not_requests(self):
        for day in ('2026-10-01', '2026-10-02'):
            self.diary(day, '- 08:30 メールの確認 — 要対応0件', '- 08:45 ブリーフィングの配信 — 予定',
                       '- 16:40 Agent自己改善 — 提案1件', '- 17:00 記憶整理 — 古い定期実行の会話を1件アーカイブ',
                       '- 09:00〜09:05（自動）自動の仕事 — a', '- 09:10〜09:15（その他）[監査] monthly — ok・指摘0件',
                       '- 10:00〜10:30（開発）記憶整理の手順の相談 — a')
        self.assertEqual(sorted(t for t, r in self.repeated().items() if r['last'] < '2026-11'), ['記憶整理の手順の相談'])

    def test_repeated_requests_are_sorted_and_cut_in_text(self):
        for day in ('2026-10-01', '2026-10-02'):
            self.diary(day, *['- 10:00 仕事その%s — a' % c for c in 'ABCDEF'])
        report = growth_report.build(self.root, TODAY, 4)
        self.assertEqual([r['topic'] for r in report['repeated_requests']],
                         ['週報の下書き'] + ['仕事その%s' % c for c in 'ABCDEF'])
        self.assertIn('ほか 2 種類）', growth_report.render(report))

    def test_banned_words_are_masked_in_repeated_requests(self):
        write(self.root / 'settings.md', '# 設定\n\n## 機密の扱い（confidentiality）\n\n- 禁止語：秘密社\n')
        self.diary('2026-09-10', '- 10:00 秘密社の請求書 — a')
        self.diary('2026-10-10', '- 10:00 秘密社の請求書 — a')
        report = growth_report.build(self.root, TODAY, 4)
        self.assertIn('■■の請求書', [r['topic'] for r in report['repeated_requests']])
        self.assertNotIn('秘密社', json.dumps(report, ensure_ascii=False))
        self.assertNotIn('秘密社', growth_report.render(report))

    def test_older_diaries_do_not_change_window_counts(self):
        before = growth_report.build(self.root, TODAY, 4)
        self.diary('2026-10-01', '- 10:00 [訂正] 古い直し — a', '- 10:00 [監査] old — issue・指摘3件')
        after = growth_report.build(self.root, TODAY, 4)
        for key in ('weeks', 'audit', 'diary_days'):
            self.assertEqual(after[key], before[key], key)

    def test_no_repeats_in_text(self):
        with tempfile.TemporaryDirectory() as empty:
            text = growth_report.render(growth_report.build(Path(empty), TODAY, 2))
        self.assertIn('直近3か月、同じ依頼の繰り返し: ありません', text)


if __name__ == '__main__':
    unittest.main()
