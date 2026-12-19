"""週次のAI利用の図（scripts/ai_usage.py）の点検（標準ライブラリだけ）。図は日記だけから作る。

架空の記憶フォルダだけを使う（会話ログは HostCwd の1件だけ）。利用者の実際の記録には触らない。
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import ai_usage  # noqa: E402
import ai_usage_count  # noqa: E402
import usage_categories  # noqa: E402
import work_host  # noqa: E402

START = date(2026, 11, 23)  # 月曜


def at(day, hour, minute=0):
    return datetime(2026, 11, day, hour, minute).timestamp()


def turn(thread, start, end=None, text='依頼', cwd='/work/sample', title=None):
    return {'thread_id': thread, 'turn_id': str(start), 'started_at': start, 'completed_at': end, 'status': 'completed',
            'title': title or text, 'user_text': text, 'assistant_text': '答え', 'cwd': cwd}


def block(day, hour, minutes, category='開発', label='x', source='log', minute=0):
    start = at(day, hour, minute)
    return {'start': start, 'end': start + minutes * 60, 'category': category, 'label': label, 'source': source,
            'thread_id': ''}


def iso(day, hour, minute=0):
    return datetime(2026, 11, day, hour, minute).astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def log_lines(session, cwd, items):
    """items は [(日, 時, 分, 依頼文)]。依頼の1分後に答えが付く。"""
    lines = []
    for index, (day, hour, minute, text) in enumerate(items):
        lines.append({'type': 'user', 'timestamp': iso(day, hour, minute), 'sessionId': session, 'uuid': 'u%d' % index,
                      'cwd': cwd, 'message': {'role': 'user', 'content': text}})
        lines.append({'type': 'assistant', 'timestamp': iso(day, hour, minute + 1), 'sessionId': session,
                      'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'はい'}]}})
    return '\n'.join(json.dumps(line, ensure_ascii=False) for line in lines) + '\n'


class Blocks(unittest.TestCase):
    def build(self, turns):
        groups = {}
        for item in turns:
            groups.setdefault(item['thread_id'], []).append(item)
        return [r for items in groups.values() for r in usage_categories.merge_turns(items)]

    def test_turns_closer_than_the_gap_are_merged(self):
        runs = self.build([turn('a', at(24, 10, 0), at(24, 10, 4)), turn('a', at(24, 10, 15), at(24, 10, 20))])
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]['start'], at(24, 10, 0))
        self.assertEqual(runs[0]['end'], at(24, 10, 20))

    def test_a_gap_of_fifteen_minutes_or_more_splits(self):
        self.assertEqual(len(self.build([turn('a', at(24, 10, 0), at(24, 10, 5)), turn('a', at(24, 10, 20), at(24, 10, 25))])), 2)

    def test_open_turn_lasts_five_minutes_and_short_blocks_are_stretched(self):
        runs = self.build([turn('a', at(24, 10, 0), None), turn('b', at(24, 12, 0), at(24, 12, 1))])
        self.assertEqual([r['end'] - r['start'] for r in runs], [300, 300])

    def test_overlap_is_counted_once_for_the_earlier_block(self):
        rows, total = ai_usage.totals([block(24, 10, 60, '開発'), block(24, 10, 20, '調べもの', minute=20), block(24, 10, 60, '学習', minute=30)])
        self.assertEqual(dict(rows), {'開発': 60, '学習': 30})
        self.assertEqual(total, 90)

    def test_label_is_short_and_has_no_tags(self):
        long_text = '<command-message>x</command-message> ' + '長い依頼の文章' * 10
        label = ai_usage.clean_label(long_text)
        self.assertLessEqual(len(label), ai_usage.LABEL_LIMIT)
        self.assertNotIn('<', label)


class Classification(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(ai_usage.classify(['ログイン画面のバグを直して']), '開発')
        self.assertEqual(ai_usage.classify(['議事録を要約して']), '文章・資料')
        self.assertEqual(ai_usage.classify(['競合の違いを調べて']), '調べもの')
        self.assertEqual(ai_usage.classify(['今日の予定を教えて']), '予定・タスク')
        self.assertEqual(ai_usage.classify(['試験の復習をしたい']), '学習')
        self.assertEqual(ai_usage.classify(['こんにちは']), 'その他')
        self.assertEqual(ai_usage.classify(['']), 'その他')

    def test_english_words_match_whole_words_only(self):
        self.assertEqual(ai_usage.classify(['my prompt about projects']), 'その他')
        self.assertEqual(ai_usage.classify(['open a PR for review']), '開発')

    def test_user_rules_come_first(self):
        rules = ai_usage.parse_rules('## AI利用の分類（ai-usage）\n\n- 投資: 株, 銘柄\n- 家事：レシピ、買い物\n')
        self.assertEqual(rules, [('投資', ['株', '銘柄']), ('家事', ['レシピ', '買い物'])])
        self.assertEqual(ai_usage.classify(['株のテストを書いて'], rules), '投資')
        self.assertEqual(ai_usage.classify(['レシピの予定'], rules), '家事')
        self.assertEqual(ai_usage.classify(['株のテストを書いて']), '開発')

    def test_log_categories_heading_is_the_documented_one(self):
        # SKILL.md・docstring が案内する「ログの分類（log-categories）」で書いた行が効く。旧い見出しは新しい節が無いときだけ
        new = '## ログの分類（log-categories）\n\n- 投資: 株, 銘柄\n- 除外: 送迎\n'
        self.assertEqual(ai_usage.parse_rules(new), [('投資', ['株', '銘柄'])])
        both = new + '\n## AI利用の分類（ai-usage）\n\n- 家事: レシピ\n'
        self.assertEqual(ai_usage.parse_rules(both), [('投資', ['株', '銘柄'])])
        legacy = '## AI利用の分類（ai-usage）\n\n- 家事: レシピ\n'
        self.assertEqual(ai_usage.parse_rules(legacy), [('家事', ['レシピ'])])
        for path in ((ROOT / 'skills' / 'ai-usage' / 'SKILL.md'), (ROOT / 'scripts' / 'ai_usage.py')):
            with self.subTest(path=path.name):
                self.assertIn('ログの分類（log-categories）', path.read_text(encoding='utf-8'))

    def test_example_lines_in_the_template_are_ignored(self):
        import memory_extension
        import vault_names
        text = (ROOT / 'templates' / 'settings.md').read_text(encoding='utf-8')
        text = memory_extension.starter_text('settings.md', text, vault_names.parse(''))   # このプラグインの雛形（記憶の雛形＋足した節）
        self.assertIn('## ログの分類（log-categories）', text)
        self.assertIn('（例）数えない: 家事', text)
        self.assertEqual(ai_usage.parse_rules(text), [])
        self.assertEqual(ai_usage.parse_options(text), ([], []))

    def test_title_beats_the_body(self):
        run = usage_categories.merge_turns([turn('a', at(24, 10, 0), at(24, 10, 5), text='バグを直して'),
                                            turn('a', at(24, 10, 6), at(24, 10, 9), text='調べて')])[0]
        self.assertEqual(usage_categories.classify_run(run), '開発')

    def test_cwd_folder_name_is_a_clue(self):
        run = usage_categories.merge_turns([turn('a', at(24, 10, 0), at(24, 10, 5), text='見て', cwd='C:\\x\\my-portfolio')])[0]
        self.assertEqual(usage_categories.classify_run(run, [('投資', ['portfolio'])]), '投資')


class Diary(unittest.TestCase):
    TEXT = ('# 2026-11-24\n\n## ログ\n\n'
            '- 10:05〜10:50（開発）バグ修正 — 画面の直し（拾い直し: abcd1234）\n'
            '- 14:00〜14:30（文章・資料）[訂正] 資料の下書き — 週報\n'
            '- 14:40 調べもの — 料金\n'
            '- 20:00 AI利用の図 — 週次\n'
            '- 25:00 時刻がおかしい行\n\n## メモ\n- 11:00 ログの外\n')
    DAY = date(2026, 11, 24)

    def blocks(self, text=None, **kwargs):
        return ai_usage.build_diary_blocks(self.DAY, ai_usage.diary_lines(text or self.TEXT), **kwargs)

    def test_new_format_has_times_category_and_tag(self):
        lines = ai_usage.diary_lines(self.TEXT)
        self.assertEqual([l['start'] for l in lines], [605, 840, 880, 1200])
        first, second = lines[0], lines[1]
        self.assertEqual((first['end'], first['category'], first['tag']), (650, '開発', ''))
        self.assertEqual((second['end'], second['category'], second['tag'], second['body']), (870, '文章・資料', '訂正', '資料の下書き — 週報'))
        self.assertNotIn('拾い直し', first['body'])

    def test_old_format_has_no_end_and_no_category(self):
        old = ai_usage.diary_lines(self.TEXT)[2]
        self.assertEqual((old['end'], old['category']), (None, ''))

    def test_blocks_use_the_written_times_and_category(self):
        blocks = self.blocks()
        self.assertEqual([ai_usage.clock(b['start']) + '-' + ai_usage.clock(b['end']) for b in blocks],
                         ['10:05-10:50', '14:00-14:30', '14:40-14:55'])
        self.assertEqual([b['category'] for b in blocks], ['開発', '文章・資料', '調べもの'])
        self.assertTrue(all(b['source'] == 'diary' for b in blocks))

    def test_old_format_is_fifteen_minutes_and_unclassified_old_lines_are_dropped(self):
        blocks = self.blocks('## ログ\n- 09:00 こんにちは\n- 10:00 バグ修正\n')
        self.assertEqual([(b['label'], (b['end'] - b['start']) / 60) for b in blocks], [('バグ修正', 15)])

    def test_automated_lines_are_excluded(self):
        text = ('## ログ\n- 07:00 メールの確認 — 要対応2件\n- 07:10 ブリーフィングの配信 — 届けた\n- 20:00 AI利用の図 — 合計1時間\n'
                '- 03:00 自己改善の点検 — 提案1件\n- 03:10 夜間の整理 — 完了\n- 09:00〜09:10（自動）何かの定期実行 — x\n'
                '- 10:00〜10:30（開発）本物の作業 — y\n')
        self.assertEqual([b['label'] for b in self.blocks(text)], ['本物の作業'])

    def test_new_and_old_names_are_both_automated_lines(self):
        for phrase in ('記憶整理', 'Agent自己改善', '週次活動レポート', '月次活動レポート',
                       '夜間の整理', '自己改善の点検', 'AI利用の図'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, ai_usage_count.AUTOMATED_PHRASES)
        text = ('## ログ\n- 03:10 記憶整理 — 完了\n- 03:00 Agent自己改善 — 提案1件\n- 20:00 週次活動レポート — 合計1時間\n'
                '- 20:10 月次活動レポート — 今月 合計9時間\n- 03:20 夜間の整理 — 完了\n- 03:30 自己改善の点検 — 提案0件\n'
                '- 20:20 AI利用の図 — 合計1時間\n- 10:00〜10:30（開発）本物の作業 — y\n')
        self.assertEqual([b['label'] for b in self.blocks(text)], ['本物の作業'])

    def test_settings_template_anchor_accepts_the_new_and_the_old_label(self):
        import memory_extension
        import vault_names
        base = (ROOT / 'templates' / 'settings.md').read_text(encoding='utf-8')
        for label in ('記憶整理：', '夜間の整理：'):
            text = base.replace('- 記憶整理：', '- ' + label)
            out = memory_extension.starter_text('settings.md', text, vault_names.parse(''))
            with self.subTest(label=label):
                self.assertIn('- 受け取るもの：（例）記憶整理・今日の予定・Agent自己改善', out)
                self.assertIn('週次活動レポート・月次活動レポート', out)

    def test_private_lines_are_excluded_even_in_the_new_format(self):
        text = '## ログ\n- 07:00〜07:40（その他）ランニングの記録 — 5km\n- 10:00〜10:30（開発）実装 — a\n'
        self.assertEqual([b['label'] for b in self.blocks(text)], ['実装'])
        self.assertEqual([b['label'] for b in self.blocks('## ログ\n- 08:00〜08:30（開発）子どもの送迎 — a\n', private_words=['子どもの送迎'])], [])

    def test_user_category_is_honored_and_unknown_falls_back_to_keywords(self):
        text = '## ログ\n- 10:00〜10:30（投資）銘柄の整理 — a\n- 11:00〜11:30（でたらめ）バグ修正 — b\n'
        rules = [('投資', ['株'])]
        self.assertEqual([b['category'] for b in self.blocks(text, user_rules=rules)], ['投資', '開発'])
        self.assertEqual([b['category'] for b in self.blocks(text)], ['その他', '開発'])

    def test_other_in_the_new_format_counts_and_end_before_start_falls_back(self):
        blocks = self.blocks('## ログ\n- 10:00〜10:20（その他）雑談 — a\n- 11:00〜10:00（開発）逆 — b\n')
        self.assertEqual([(b['category'], (b['end'] - b['start']) / 60) for b in blocks], [('その他', 20), ('開発', 15)])

    def test_uncounted_category_is_dropped(self):
        text = '## ログ\n- 10:00〜10:30（家事）メモ — a\n- 11:00〜11:30（開発）実装 — b\n'
        blocks = self.blocks(text, user_rules=[('家事', ['レシピ'])])
        self.assertEqual([b['category'] for b in blocks if ai_usage.counts(b, ['家事'])], ['開発'])


class Svg(unittest.TestCase):
    def setUp(self):
        self.blocks = [block(23, 9, 60, '開発', '実装'), block(24, 10, 30, '調べもの', '比較'), block(24, 10, 45, '学習', '演習'),
                       block(29, 21, 40, '予定・タスク', '予定'), block(26, 6, 20, 'その他', '雑談'), block(27, 9, 25, '投資', '株')]

    def test_output_is_unchanged_by_refactors(self):
        """図と HTML の出力が、整理の前後で1文字も変わらないこと（重複を畳んだときの回帰の確認）。"""
        outs = [ai_usage.build_svg(self.blocks, START), ai_usage.build_svg([], START),
                ai_usage.build_html(self.blocks, START, 7, ['注<記>']), ai_usage.build_html([], START),
                ai_usage.build_month_svg(self.blocks, START, 30), ai_usage.build_month_svg([], START, 30),
                ai_usage.build_month_html(self.blocks, START, 30, ['注']), ai_usage.build_month_html([], START, 30)]
        self.assertEqual([hashlib.sha256(o.encode('utf-8')).hexdigest()[:16] for o in outs],
                         ['83d4f41f38154687', 'b4feeeb197c830d2', '0a00e1e9eeeac74e', '205fb36915ac06aa',
                          'aae31609961dd732', '8a87c52122f3c4d0', '428fbf57bb4ca507', 'adb2aeac25268b3d'])

    def test_seven_day_columns_and_one_slice_per_category(self):
        svg = ai_usage.build_svg(self.blocks, START)
        self.assertEqual(svg.count('class="day"'), 7)
        self.assertEqual(len(re.findall(r'<path class="slice"', svg)), 6)
        self.assertEqual(svg.count('class="block"'), 6)
        self.assertEqual(svg.count('<svg'), 1)
        self.assertIn('合計', svg)

    def test_hour_range_is_trimmed_and_widened(self):
        self.assertEqual(ai_usage.hour_range([block(23, 9, 60)], [START]), (8, 20))
        self.assertEqual(ai_usage.hour_range(self.blocks, [START + timedelta(days=i) for i in range(7)]), (6, 22))

    def test_overlapping_blocks_sit_side_by_side(self):
        segments = [(600, 630, None), (610, 655, None), (700, 710, None)]
        lanes = ai_usage._lanes(segments)
        self.assertEqual(lanes[0], (0, 2))
        self.assertEqual(lanes[1], (1, 2))
        self.assertEqual(lanes[2], (0, 1))

    def test_single_category_is_a_full_ring(self):
        svg = ai_usage.build_svg([block(24, 9, 60)], START)
        self.assertEqual(len(re.findall(r'<path class="slice"', svg)), 1)

    def test_empty_week_still_draws(self):
        page = ai_usage.build_html([], START)
        self.assertIn('記録はありません', page)
        self.assertIn('slice empty', page)

    def test_html_is_self_contained_and_follows_the_color_scheme(self):
        page = ai_usage.build_html(self.blocks, START, notes=['会話ログを読めないので、日記だけで描きました（理由）'])
        self.assertIn('AIを使った時間 11月23日〜11月29日', page)
        self.assertIn('<h1>週次活動レポート 11月23日〜11月29日</h1>', page)
        self.assertIn('prefers-color-scheme: dark', page)
        self.assertNotIn('http', page)
        for attribute in re.findall(r'(?:src|href)="([^"]*)"', page):
            self.assertFalse(attribute.startswith(('http', '//')), attribute)
        self.assertNotIn('<script', page)
        self.assertNotIn('<link', page)
        self.assertIn('注記：', page)
        self.assertIn('合計', page.split('<svg', 1)[0])

    def test_text_on_blocks_is_white_on_fixed_dark_fills(self):
        self.assertIn('.evtext { fill:#ffffff', ai_usage.CSS)
        for color in list(ai_usage.FIXED_COLORS.values()) + ai_usage.EXTRA_COLORS:
            channels = [int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
            linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
            self.assertGreaterEqual(1.05 / (luminance + 0.05), 4.5, color)

    def test_labels_are_escaped(self):
        page = ai_usage.build_html([block(24, 9, 60, '開発', '<b>&</b>')], START)
        self.assertNotIn('<b>&</b>', page)


class DiaryOnly(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        (self.vault / 'diary' / '2026-11-24.md').write_text(
            '# x\n\n## ログ\n\n- 14:50〜15:20（開発）バグ修正 — a（拾い直し: aaaa1111）\n- 15:00 文章の下書き — 週報\n', encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def test_only_the_diary_is_read_and_overlap_counts_once(self):
        blocks, notes, sources = ai_usage.collect(START, vault=self.vault, user_rules=[])
        self.assertEqual(sources, {'diary': 2})
        rows, total = ai_usage.totals(blocks)
        self.assertEqual(total, 30)  # 15:00 の15分は先に始まった開発の中
        self.assertEqual(dict(rows), {'開発': 30})
        self.assertTrue(any('終わりの時刻が無い' in n for n in notes))
        self.assertFalse(any('会話ログ' in n for n in notes))


class Cli(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        (self.vault / 'reports').mkdir()
        (self.vault / 'settings.md').write_text('# 設定\n\n## AI利用の分類（ai-usage）\n\n- 家計: 家計簿\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-11-24.md').write_text(
            '# x\n\n## ログ\n\n- 10:00〜10:30（開発）バグ修正 — a\n- 10:40〜10:50（家計）家計簿の整理 — b\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-11-25.md').write_text('# x\n\n## ログ\n\n- 09:00 今日の予定 — 朝\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-11-26.md').write_text('# x\n\n## ログ\n\n- 13:00〜13:20（文章・資料）議事録 — c\n', encoding='utf-8')
        self.claude = self.base / 'claude-is-a-file'  # 会話ログは読まない。CLAUDE_CONFIG_DIR が使えない場所でも動く
        self.claude.write_text('x', encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def run_cli(self, *args):
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', CLAUDE_CONFIG_DIR=str(self.claude),
                   WORK_AGENT_VAULT=str(self.vault), WORK_AGENT_CONFIG=str(self.base / 'none.json'),
                   HOME=str(self.base), USERPROFILE=str(self.base))
        env.pop('WORK_AGENT_HOST', None)
        return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'ai_usage.py')] + [str(a) for a in args],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)

    def test_writes_the_html_and_prints_a_json_summary(self):
        out = self.base / 'out' / 'week.html'
        done = self.run_cli('--start', '2026-11-23', '--out', out, '--json')
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        summary = json.loads(done.stdout.decode('utf-8'))
        self.assertTrue(out.is_file())
        self.assertEqual(summary['start'], '2026-11-23')
        self.assertEqual(summary['end'], '2026-11-29')
        self.assertEqual(summary['sources'], {'diary': 4})
        self.assertEqual(summary['total_minutes'], 30 + 10 + 15 + 20)
        self.assertEqual(sum(summary['by_category'].values()), summary['total_minutes'])
        self.assertIn('開発', summary['by_category'])
        self.assertIn('文章・資料', summary['by_category'])
        self.assertIn('予定・タスク', summary['by_category'])
        self.assertIn('AIを使った時間 11月23日〜11月29日', out.read_text(encoding='utf-8'))

    def test_week_option_starts_on_monday_and_default_folder_is_the_reports_folder(self):
        done = self.run_cli('--week', '2026-11-27', '--json')
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        summary = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(summary['start'], '2026-11-23')
        self.assertEqual(Path(summary['out']), self.vault / 'reports' / 'ai-usage-2026-11-23.html')
        self.assertTrue(Path(summary['out']).is_file())

    def test_default_folder_without_a_reports_folder(self):
        (self.vault / 'reports').rmdir()
        done = self.run_cli('--start', '2026-11-23', '--json')
        summary = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(Path(summary['out']), self.base / '.work-agent' / 'reports' / 'ai-usage-2026-11-23.html')

    def test_user_rules_from_the_settings_file_apply(self):
        done = self.run_cli('--start', '2026-11-23', '--out', self.base / 'a.html', '--json')
        summary = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(summary['by_category']['家計'], 10)

    def test_conversation_logs_are_never_read(self):
        done = subprocess.run([sys.executable, '-X', 'utf8', '-c',
                               'import sys; sys.path.insert(0, %r); import ai_usage; print("work_host" in sys.modules)' % str(SCRIPTS)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str(ROOT), timeout=60)
        self.assertEqual(done.stdout.decode().strip(), 'False')
        self.assertFalse(hasattr(ai_usage, 'work_host'))
        self.assertEqual(self.run_cli('--start', '2026-11-23', '--out', self.base / 'b.html').returncode, 0)

    def test_bad_date_and_conflicting_options(self):
        self.assertEqual(self.run_cli('--week', 'xx').returncode, 2)
        self.assertEqual(self.run_cli('--week', '2026-11-23', '--start', '2026-11-23').returncode, 2)

    def test_previous_week_total_is_read_when_available(self):
        out_dir = self.base / 'out'
        self.assertEqual(self.run_cli('--start', '2026-11-16', '--out', out_dir / 'ai-usage-2026-11-16.html').returncode, 0)
        done = self.run_cli('--start', '2026-11-23', '--out', out_dir / 'ai-usage-2026-11-23.html', '--json')
        self.assertIn('previous_total_minutes', json.loads(done.stdout.decode('utf-8')))


class MonthAndLastWeekday(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        (self.vault / 'reports').mkdir()
        (self.vault / 'diary' / '2026-11-02.md').write_text('# x\n\n## ログ\n\n- 10:00〜10:30（開発）月の頭 — a\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-11-30.md').write_text('# x\n\n## ログ\n\n- 13:00〜13:20（調べもの）月の終わり — b\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-12-01.md').write_text('# x\n\n## ログ\n\n- 13:00〜14:00（開発）来月 — c\n', encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def run_main(self, today, *args):
        class Day(date):
            @classmethod
            def today(cls):
                return today
        import io
        import contextlib
        import ai_usage_count
        out, err = io.StringIO(), io.StringIO()
        old_a, old_c = ai_usage.date, ai_usage_count.date
        ai_usage.date = ai_usage_count.date = Day
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = ai_usage.main(['--vault', str(self.vault)] + [str(a) for a in args])
        finally:
            ai_usage.date, ai_usage_count.date = old_a, old_c
        return code, out.getvalue(), err.getvalue()

    def test_month_range(self):
        self.assertEqual(ai_usage.parse_month('2026-11'), date(2026, 11, 1))
        self.assertEqual(ai_usage.parse_month('this', date(2026, 12, 9)), date(2026, 12, 1))
        self.assertEqual(ai_usage.parse_month('last', date(2026, 1, 15)), date(2025, 12, 1))
        self.assertEqual(ai_usage.period_from_args(None, None, '2026-02'), (date(2026, 2, 1), 28))
        self.assertEqual(ai_usage.period_from_args(None, None, '2028-02'), (date(2028, 2, 1), 29))
        self.assertEqual(ai_usage.period_from_args(None, '2026-11-23', None), (date(2026, 11, 23), 7))
        for bad in ('2026-13', '2026-1', 'next', ''):
            with self.assertRaises(ValueError):
                ai_usage.parse_month(bad or 'x')

    def test_last_weekday_of_month(self):
        self.assertEqual(ai_usage.last_weekday_of_month(date(2026, 11, 3)), date(2026, 11, 30))   # 月末が月曜
        self.assertEqual(ai_usage.last_weekday_of_month(date(2026, 10, 3)), date(2026, 10, 30))   # 月末が土曜 -> 金曜
        self.assertEqual(ai_usage.last_weekday_of_month(date(2026, 5, 3)), date(2026, 5, 29))     # 月末が日曜 -> 金曜
        self.assertEqual(ai_usage.last_weekday_of_month(date(2026, 7, 1)), date(2026, 7, 31))     # 月末が金曜
        self.assertTrue(ai_usage.is_last_weekday(date(2026, 10, 30)))
        self.assertFalse(ai_usage.is_last_weekday(date(2026, 10, 29)))
        self.assertFalse(ai_usage.is_last_weekday(date(2026, 10, 31)))
        self.assertTrue(ai_usage.is_last_weekday(date(2026, 12, 31)))   # 木曜

    def test_month_summary_counts_the_whole_calendar_month(self):
        code, out, _ = self.run_main(date(2026, 12, 9), '--month', '2026-11', '--json', '--out', self.base / 'm.html')
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertEqual(summary['contract'], 'ai_usage/1')
        self.assertEqual((summary['start'], summary['end'], summary['month']), ('2026-11-01', '2026-11-30', '2026-11'))
        self.assertEqual(summary['total_minutes'], 30 + 20)
        html = (self.base / 'm.html').read_text(encoding='utf-8')
        self.assertIn('AIを使った時間 2026年11月', html)
        self.assertIn('<h1>月次活動レポート 2026年11月</h1>', html)
        self.assertEqual(html.count('class="day"'), 30)
        self.assertIn('class="slice"', html)

    def test_month_default_file_name(self):
        code, out, _ = self.run_main(date(2026, 12, 9), '--month', 'last', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(Path(json.loads(out)['out']), self.vault / 'reports' / 'ai-usage-month-2026-11.html')

    def test_month_conflicts_and_bad_values(self):
        self.assertEqual(self.run_main(date(2026, 12, 9), '--month', 'this', '--week', '2026-11-23')[0], 2)
        self.assertEqual(self.run_main(date(2026, 12, 9), '--month', 'this', '--start', '2026-11-23')[0], 2)
        self.assertEqual(self.run_main(date(2026, 12, 9), '--month', '2026-13')[0], 2)

    def test_if_last_weekday_skips_on_other_days_and_writes_nothing(self):
        code, out, _ = self.run_main(date(2026, 11, 27), '--if-last-weekday', '--json')   # 金曜。最後の平日は30日（月）
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {'contract': 'ai_usage/1', 'skipped': True, 'reason': '今月の最後の平日ではありません'})
        self.assertEqual(list((self.vault / 'reports').iterdir()), [])
        code, out, _ = self.run_main(date(2026, 11, 28), '--month', '2026-11', '--if-last-weekday')
        self.assertEqual((code, out), (0, '今月の最後の平日ではありません\n'))
        self.assertEqual(list((self.vault / 'reports').iterdir()), [])

    def test_if_last_weekday_runs_on_the_last_weekday_with_month_this(self):
        code, out, _ = self.run_main(date(2026, 11, 30), '--if-last-weekday', '--json')
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertNotIn('skipped', summary)
        self.assertEqual(summary['month'], '2026-11')
        self.assertEqual(summary['total_minutes'], 50)
        self.assertTrue((self.vault / 'reports' / 'ai-usage-month-2026-11.html').is_file())

    def test_first_weekday_of_month(self):
        self.assertEqual(ai_usage.first_weekday_of_month(date(2026, 12, 20)), date(2026, 12, 1))   # 火曜
        self.assertEqual(ai_usage.first_weekday_of_month(date(2026, 8, 20)), date(2026, 8, 3))     # 1日が土曜 -> 月曜
        self.assertEqual(ai_usage.first_weekday_of_month(date(2026, 11, 20)), date(2026, 11, 2))   # 1日が日曜 -> 月曜
        self.assertTrue(ai_usage.is_first_weekday(date(2026, 8, 3)))
        self.assertFalse(ai_usage.is_first_weekday(date(2026, 8, 4)))

    def test_if_first_weekday_skips_on_other_days_and_writes_nothing(self):
        code, out, _ = self.run_main(date(2026, 12, 2), '--if-first-weekday', '--json')   # 水曜。最初の平日は1日（火）
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {'contract': 'ai_usage/1', 'skipped': True, 'reason': '今月の最初の平日ではありません'})
        self.assertEqual(list((self.vault / 'reports').iterdir()), [])

    def test_if_first_weekday_makes_last_months_report(self):
        code, out, _ = self.run_main(date(2026, 12, 1), '--if-first-weekday', '--json')
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertNotIn('skipped', summary)
        self.assertEqual(summary['month'], '2026-11')
        self.assertEqual(summary['total_minutes'], 50)
        self.assertTrue((self.vault / 'reports' / 'ai-usage-month-2026-11.html').is_file())

    def test_if_missing_makes_last_months_report_on_a_later_weekday(self):
        code, out, _ = self.run_main(date(2026, 12, 2), '--if-missing', '--json')   # 最初の平日（1日）が抜けた次の日
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertNotIn('skipped', summary)
        self.assertEqual(summary['month'], '2026-11')
        self.assertTrue((self.vault / 'reports' / 'ai-usage-month-2026-11.html').is_file())

    def test_if_missing_skips_and_writes_nothing_when_the_file_exists(self):
        target = self.vault / 'reports' / 'ai-usage-month-2026-11.html'
        target.write_text('done', encoding='utf-8')
        code, out, _ = self.run_main(date(2026, 12, 3), '--if-missing', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {'contract': 'ai_usage/1', 'skipped': True, 'reason': '先月ぶんの月次レポートはもう作ってあります'})
        self.assertEqual(target.read_text(encoding='utf-8'), 'done')
        self.assertEqual([p.name for p in (self.vault / 'reports').iterdir()], ['ai-usage-month-2026-11.html'])
        code, out, _ = self.run_main(date(2026, 12, 3), '--if-missing')
        self.assertEqual(out.strip(), '先月ぶんの月次レポートはもう作ってあります')

    def test_week_yesterday_on_monday_is_last_week(self):
        code, out, _ = self.run_main(date(2026, 11, 30), '--week', 'yesterday', '--json')   # 月曜の朝。きのう（日曜）を含む週
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertEqual((summary['start'], summary['end']), ('2026-11-23', '2026-11-29'))

    def test_week_last_on_a_tuesday_is_the_previous_monday_to_sunday(self):
        code, out, _ = self.run_main(date(2026, 12, 1), '--week', 'last', '--json')   # 火曜。追いつき実行
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertEqual((summary['start'], summary['end']), ('2026-11-23', '2026-11-29'))
        self.assertEqual(self.run_main(date(2026, 12, 6), '--week', 'last', '--json')[0], 0)   # 日曜でも、今週の月曜の前の週
        self.assertEqual(ai_usage.start_from_args('last', None), date.today() - timedelta(days=date.today().weekday() + 7))

    def test_if_missing_with_week_last_makes_the_weekly_report_when_missing(self):
        code, out, _ = self.run_main(date(2026, 12, 1), '--week', 'last', '--if-missing', '--json')
        self.assertEqual(code, 0)
        summary = json.loads(out)
        self.assertNotIn('skipped', summary)
        self.assertNotIn('month', summary)
        self.assertEqual((summary['start'], summary['end']), ('2026-11-23', '2026-11-29'))
        self.assertTrue((self.vault / 'reports' / 'ai-usage-2026-11-23.html').is_file())

    def test_if_missing_with_week_last_skips_and_writes_nothing_when_the_file_exists(self):
        target = self.vault / 'reports' / 'ai-usage-2026-11-23.html'
        target.write_text('done', encoding='utf-8')
        code, out, _ = self.run_main(date(2026, 12, 2), '--week', 'last', '--if-missing', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {'contract': 'ai_usage/1', 'skipped': True, 'reason': '先週ぶんの週次レポートはもう作ってあります'})
        self.assertEqual(target.read_text(encoding='utf-8'), 'done')
        self.assertEqual([p.name for p in (self.vault / 'reports').iterdir()], ['ai-usage-2026-11-23.html'])
        code, out, _ = self.run_main(date(2026, 12, 2), '--week', 'last', '--if-missing')
        self.assertEqual(out.strip(), '先週ぶんの週次レポートはもう作ってあります')
        # 月次の番人は、週次のファイルがあっても動く（月を指すため）
        code, out, _ = self.run_main(date(2026, 12, 2), '--if-missing', '--json')
        self.assertNotIn('skipped', json.loads(out))

    def test_count_script_supports_month_and_guard(self):
        import ai_usage_count
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ai_usage_count.main(['--vault', str(self.vault), '--month', '2026-11', '--json'])
        self.assertEqual(code, 0)
        summary = json.loads(out.getvalue())
        self.assertEqual((summary['contract'], summary['end'], summary['total_minutes']), ('ai_usage_count/1', '2026-11-30', 50))

    def test_weekly_output_is_unchanged(self):
        blocks = [block(24, 10, 30, '開発', 'a'), block(26, 13, 20, '文章・資料', 'b')]
        weekly = ai_usage.build_html(blocks, START, 7, [])
        self.assertIn('AIを使った時間 11月23日〜11月29日', weekly)
        self.assertEqual(weekly.count('class="day"'), 7)
        self.assertNotIn('class="bar"', weekly)
        code, out, _ = self.run_main(date(2026, 12, 9), '--start', '2026-11-23', '--json', '--out', self.base / 'w.html')
        summary = json.loads(out)
        self.assertNotIn('month', summary)
        self.assertNotIn('skipped', summary)
        self.assertEqual(Path(summary['out']).name, 'w.html')
        self.assertEqual((self.base / 'w.html').read_text(encoding='utf-8'), ai_usage.build_html(
            ai_usage.collect(START, 7, vault=str(self.vault))[0], START, 7,
            ai_usage.collect(START, 7, vault=str(self.vault))[1]))


class WorkAndLearningOnly(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)

    def tearDown(self):
        self.folder.cleanup()

    def diary(self, lines, settings=None):
        body = '# x\n\n## ログ\n\n' + '\n'.join(lines) + '\n'
        (self.vault / 'diary' / '2026-11-24.md').write_text(body, encoding='utf-8')
        if settings is not None:
            (self.vault / 'settings.md').write_text(settings, encoding='utf-8')
        return ai_usage.collect(START, vault=self.vault)[0]

    def test_banned_words_are_masked_in_the_html_export(self):
        settings = '# 設定\n\n## 機密の扱い（confidentiality）\n\n- 禁止語：顧客A, SecretCo\n'
        blocks = self.diary(['- 10:00〜11:00（開発） 顧客Aの請求書を直す — 作業', '- 13:00〜14:00（開発） SecretCo の移行 — 作業'], settings)
        page = ai_usage.build_html(blocks, START)
        for word in ('顧客A', 'SecretCo'):
            self.assertNotIn(word, page)
        self.assertIn('■', page)

    def test_private_diary_lines_are_not_counted(self):
        blocks = self.diary(['- 07:00 ランニング 5km', '- 10:00 提案書の構成を相談', '- 23:30 就寝'])
        self.assertEqual([b['label'] for b in blocks], ['提案書の構成を相談'])

    def test_unclassified_diary_lines_are_not_counted(self):
        self.assertEqual(self.diary(['- 11:00 こんにちは']), [])

    def test_user_private_words_and_uncounted_categories(self):
        settings = '## AI利用の分類（ai-usage）\n\n- 家事: レシピ\n- 除外: 子どもの送迎\n- 数えない: 家事\n'
        blocks = self.diary(['- 08:00 子どもの送迎の予定', '- 09:00 レシピを調べる', '- 10:00 バグ修正'], settings)
        self.assertEqual([b['label'] for b in blocks], ['バグ修正'])
        self.assertEqual(ai_usage.parse_options(settings), (['子どもの送迎'], ['家事']))

    def test_no_records_still_makes_the_figure_and_exits_zero(self):
        out = self.base / 'empty.html'
        env = dict(os.environ, PYTHONUTF8='1', WORK_AGENT_VAULT=str(self.vault), WORK_AGENT_CONFIG=str(self.base / 'none.json'),
                   CLAUDE_CONFIG_DIR=str(self.base / 'nothing'), HOME=str(self.base), USERPROFILE=str(self.base))
        env.pop('WORK_AGENT_HOST', None)
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'ai_usage.py'), '--start', '2026-11-23', '--out', str(out)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        text = out.read_text(encoding='utf-8')
        self.assertIn('記録はありませんでした', text)
        self.assertIn('プライベートな活動は数えていません', text)


class HostCwd(unittest.TestCase):
    def test_activity_turns_carry_cwd(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'projects' / 'p'
            project.mkdir(parents=True)
            path = project / 's.jsonl'
            path.write_text(log_lines('s1', '/work/app', [(24, 10, 0, 'こんにちは')]), encoding='utf-8')
            os.utime(str(path), (at(30, 0), at(30, 0)))
            turns, _ = work_host.activity_turns(at(23, 0), at(30, 0), folder, 'claude-code')
            self.assertEqual(turns[0]['cwd'], '/work/app')


if __name__ == '__main__':
    unittest.main()
