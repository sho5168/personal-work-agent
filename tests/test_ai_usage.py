"""週次のAI利用の図（scripts/ai_usage.py）の点検（標準ライブラリだけ）。

架空の会話ログ・架空の記憶フォルダだけを使う。利用者の実際の記録には触らない。
"""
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
        return ai_usage.build_log_blocks(turns, at(23, 0), at(30, 0))

    def test_turns_closer_than_the_gap_are_merged(self):
        blocks = self.build([turn('a', at(24, 10, 0), at(24, 10, 4)), turn('a', at(24, 10, 15), at(24, 10, 20))])
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]['start'], at(24, 10, 0))
        self.assertEqual(blocks[0]['end'], at(24, 10, 20))

    def test_a_gap_of_fifteen_minutes_or_more_splits(self):
        blocks = self.build([turn('a', at(24, 10, 0), at(24, 10, 5)), turn('a', at(24, 10, 20), at(24, 10, 25))])
        self.assertEqual(len(blocks), 2)

    def test_other_threads_are_not_merged(self):
        blocks = self.build([turn('a', at(24, 10, 0), at(24, 10, 5)), turn('b', at(24, 10, 6), at(24, 10, 9))])
        self.assertEqual(len(blocks), 2)

    def test_open_turn_lasts_five_minutes_and_short_blocks_are_stretched(self):
        blocks = self.build([turn('a', at(24, 10, 0), None), turn('b', at(24, 12, 0), at(24, 12, 1))])
        self.assertEqual(blocks[0]['end'] - blocks[0]['start'], 300)
        self.assertEqual(blocks[1]['end'] - blocks[1]['start'], 300)

    def test_blocks_are_clipped_to_the_range(self):
        blocks = ai_usage.build_log_blocks([turn('a', at(22, 23, 50), at(23, 0, 20))], at(23, 0), at(30, 0))
        self.assertEqual(blocks[0]['start'], at(23, 0))

    def test_label_is_short_and_has_no_tags(self):
        long_text = '<command-message>x</command-message> ' + '長い依頼の文章' * 10
        blocks = self.build([turn('a', at(24, 10, 0), at(24, 10, 4), text=long_text)])
        self.assertLessEqual(len(blocks[0]['label']), ai_usage.LABEL_LIMIT)
        self.assertNotIn('<', blocks[0]['label'])

    def test_overlap_is_counted_once_for_the_earlier_block(self):
        rows, total = ai_usage.totals([block(24, 10, 60, '開発'), block(24, 10, 20, '調べもの', minute=20), block(24, 10, 60, '学習', minute=30)])
        self.assertEqual(dict(rows), {'開発': 60, '学習': 30})
        self.assertEqual(total, 90)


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

    def test_example_lines_in_the_template_are_ignored(self):
        text = (ROOT / 'templates' / 'settings.md').read_text(encoding='utf-8')
        self.assertIn('## AI利用の分類（ai-usage）', text)
        self.assertEqual(ai_usage.parse_rules(text), [])

    def test_title_beats_the_body(self):
        blocks = ai_usage.build_log_blocks(
            [turn('a', at(24, 10, 0), at(24, 10, 5), text='バグを直して'), turn('a', at(24, 10, 6), at(24, 10, 9), text='調べて')],
            at(23, 0), at(30, 0))
        self.assertEqual(blocks[0]['category'], '開発')

    def test_cwd_folder_name_is_a_clue(self):
        rules = [('投資', ['portfolio'])]
        blocks = ai_usage.build_log_blocks([turn('a', at(24, 10, 0), at(24, 10, 5), text='見て', cwd='C:\\x\\my-portfolio')],
                                           at(23, 0), at(30, 0), rules)
        self.assertEqual(blocks[0]['category'], '投資')


class Diary(unittest.TestCase):
    TEXT = ('# 2026-11-24\n\n## ログ\n\n- 10:05 バグ修正 — 画面の直し（拾い直し: abcd1234）\n- 14:00 資料の下書き — 週報\n'
            '- 14:10 調べもの — 料金\n- 20:00 AI利用の図 — 週次\n- 25:00 時刻がおかしい行\n\n## メモ\n- 11:00 ログの外\n')

    def test_lines_are_read_from_the_log_section_only(self):
        lines = ai_usage.diary_lines(self.TEXT)
        self.assertEqual([m for m, _ in lines], [10 * 60 + 5, 14 * 60, 14 * 60 + 10])
        self.assertNotIn('拾い直し', lines[0][1])

    def test_lines_inside_a_log_block_are_skipped(self):
        existing = [block(24, 10, 30)]
        blocks = ai_usage.build_diary_blocks(date(2026, 11, 24), ai_usage.diary_lines(self.TEXT), existing)
        self.assertEqual([clock for clock in (ai_usage.clock(b['start']) for b in blocks)], ['14:00', '14:10'])
        self.assertTrue(all(b['source'] == 'diary' for b in blocks))

    def test_diary_blocks_are_cut_at_the_next_line(self):
        blocks = ai_usage.build_diary_blocks(date(2026, 11, 24), ai_usage.diary_lines(self.TEXT), [])
        self.assertEqual(blocks[1]['end'] - blocks[1]['start'], 10 * 60)
        self.assertEqual(blocks[2]['end'] - blocks[2]['start'], ai_usage.DIARY_BLOCK_MINUTES * 60)


class Svg(unittest.TestCase):
    def setUp(self):
        self.blocks = [block(23, 9, 60, '開発', '実装'), block(24, 10, 30, '調べもの', '比較'), block(24, 10, 45, '学習', '演習'),
                       block(29, 21, 40, '予定・タスク', '予定'), block(26, 6, 20, 'その他', '雑談'), block(27, 9, 25, '投資', '株')]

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


class LogFallback(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        (self.vault / 'diary' / '2026-11-24.md').write_text('# x\n\n## ログ\n\n- 15:00 文章の下書き — 週報\n', encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def test_other_hosts_use_the_diary_only_and_say_so(self):
        blocks, notes, sources = ai_usage.collect(START, vault=self.vault, host='codex', user_rules=[])
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]['source'], 'diary')
        self.assertFalse(sources['log_readable'])
        self.assertTrue(any('日記だけ' in n for n in notes))

    def test_log_and_diary_are_combined_without_double_counting(self):
        claude = self.base / 'claude'
        project = claude / 'projects' / 'p'
        project.mkdir(parents=True)
        path = project / 's.jsonl'
        path.write_text(log_lines('s1', '/work/app', [(24, 14, 50, 'バグを直して'), (24, 15, 3, 'もう一度')]), encoding='utf-8')
        os.utime(str(path), (at(30, 0), at(30, 0)))
        blocks, notes, sources = ai_usage.collect(START, vault=self.vault, home_dir=claude, host='claude-code', user_rules=[])
        self.assertEqual(sources['log'], 1)
        self.assertEqual(sources['diary'], 0)  # 15:00 の行は会話の帯の中
        self.assertEqual(blocks[0]['category'], '開発')


class Cli(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        (self.vault / 'diary').mkdir(parents=True)
        (self.vault / 'reports').mkdir()
        (self.vault / 'settings.md').write_text('# 設定\n\n## AI利用の分類（ai-usage）\n\n- 家計: 家計簿\n', encoding='utf-8')
        (self.vault / 'diary' / '2026-11-25.md').write_text('# x\n\n## ログ\n\n- 09:00 今日の予定 — 朝\n', encoding='utf-8')
        self.claude = self.base / 'claude'
        project = self.claude / 'projects' / 'p'
        project.mkdir(parents=True)
        path = project / 's.jsonl'
        path.write_text(log_lines('s1', '/work/app', [(24, 10, 0, 'バグを直して'), (24, 10, 8, '家計簿の整理'), (26, 13, 0, '議事録を要約して')]),
                        encoding='utf-8')
        os.utime(str(path), (at(30, 0), at(30, 0)))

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
        self.assertEqual(summary['sources'], {'log': 2, 'diary': 1})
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
        self.assertNotIn('家計', summary['by_category'])  # 同じ会話の帯の題は最初の依頼（バグ）で決まる

    def test_bad_date_and_conflicting_options(self):
        self.assertEqual(self.run_cli('--week', 'xx').returncode, 2)
        self.assertEqual(self.run_cli('--week', '2026-11-23', '--start', '2026-11-23').returncode, 2)

    def test_previous_week_total_is_read_when_available(self):
        out_dir = self.base / 'out'
        self.assertEqual(self.run_cli('--start', '2026-11-16', '--out', out_dir / 'ai-usage-2026-11-16.html').returncode, 0)
        done = self.run_cli('--start', '2026-11-23', '--out', out_dir / 'ai-usage-2026-11-23.html', '--json')
        self.assertIn('previous_total_minutes', json.loads(done.stdout.decode('utf-8')))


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
        return ai_usage.collect(START, vault=self.vault, host='codex')[0]

    def test_private_diary_lines_are_not_counted(self):
        blocks = self.diary(['- 07:00 ランニング 5km', '- 10:00 提案書の構成を相談', '- 23:30 就寝'])
        self.assertEqual([b['label'] for b in blocks], ['提案書の構成を相談'])

    def test_unclassified_diary_lines_are_not_counted(self):
        self.assertEqual(self.diary(['- 11:00 こんにちは']), [])

    def test_private_log_block_is_excluded_but_unclassified_log_block_counts(self):
        turns = [turn('a', at(24, 9, 0), at(24, 9, 5), text='睡眠の記録を整理して'),
                 turn('b', at(24, 11, 0), at(24, 11, 5), text='こんにちは')]
        blocks = ai_usage.build_log_blocks(turns, at(23, 0), at(30, 0))
        self.assertEqual([b['category'] for b in blocks], [ai_usage.PRIVATE, 'その他'])
        self.assertEqual([ai_usage.counts(b) for b in blocks], [False, True])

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
