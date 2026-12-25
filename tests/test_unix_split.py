"""中を1つの仕事ずつに分けた境界の点検（0.24.0。標準ライブラリだけ）。

- 新しい module は、単独で読み込める（記憶フォルダが未設定でも）
- 新しい module は、入口（ai_usage）を読み込まない（循環しない）
- 互換の入口は、これまでと同じ名前・同じ呼び方・同じ出力を保つ（一時の記憶フォルダで、新しい入口と古い入口を突き合わせる）
"""
import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import ai_usage  # noqa: E402
import ai_usage_chart  # noqa: E402
import ai_usage_count  # noqa: E402
import work_records  # noqa: E402

NEW_MODULES = ('work_records', 'ai_usage_count', 'ai_usage_chart')
ENTRY_MODULES = ('ai_usage',)


def imported_names(path):
    """ファイルが import しているモジュール名の集合（関数の中の import も含む）。"""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split('.')[0])
    return found


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.vault = self.base / 'vault'
        (self.vault / 'work' / '案件').mkdir(parents=True)
        (self.vault / 'work' / '案件' / 'メモ.md').write_text('# メモ\n\n週次定例の議題は予算の確認。\n', encoding='utf-8')
        self.env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', HOME=str(self.base), USERPROFILE=str(self.base),
                        WORK_AGENT_CONFIG=str(self.base / 'none.json'), WORK_AGENT_VAULT=str(self.vault),
                        CODEX_HOME=str(self.base / 'codex'))

        patcher = mock.patch.dict(os.environ, {'WORK_AGENT_VAULT': str(self.vault), 'WORK_AGENT_CONFIG': str(self.base / 'none.json'),
                                               'HOME': str(self.base), 'USERPROFILE': str(self.base)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_script(self, name, *args, stdin=None):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / name)] + [str(a) for a in args],
                              input=stdin, capture_output=True, text=True, encoding='utf-8', env=self.env, cwd=str(self.base), timeout=120)

    def ok(self, name, *args, **kwargs):
        done = self.run_script(name, *args, **kwargs)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout


class Boundaries(unittest.TestCase):
    def test_each_new_module_imports_alone_without_a_vault(self):
        env = dict(os.environ, PYTHONPATH=str(SCRIPTS), WORK_AGENT_CONFIG=str(SCRIPTS / 'none.json'), PYTHONUTF8='1')
        env.pop('WORK_AGENT_VAULT', None)
        for name in NEW_MODULES:
            with self.subTest(module=name):
                done = subprocess.run([sys.executable, '-B', '-c', 'import ' + name], env=env, capture_output=True, text=True,
                                      encoding='utf-8', cwd=str(ROOT), timeout=60)
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_new_modules_do_not_import_the_compatibility_entries(self):
        for name in NEW_MODULES:
            with self.subTest(module=name):
                found = imported_names(SCRIPTS / (name + '.py'))
                for entry in ENTRY_MODULES:
                    self.assertNotIn(entry, found)

    def test_inner_dependencies_run_one_way(self):
        # 数える側は描く側を知らない。描く側は入口の ai_usage を知らない。
        self.assertNotIn('ai_usage_chart', imported_names(SCRIPTS / 'ai_usage_count.py'))
        self.assertNotIn('ai_usage', imported_names(SCRIPTS / 'ai_usage_chart.py'))

    def test_compatibility_entries_keep_their_names(self):
        for name in ('collect', 'diary_lines', 'build_diary_blocks', 'counts', 'totals', 'parse_day', 'week_start', 'day_start',
                     'clock', 'duration_text'):
            self.assertIs(getattr(ai_usage, name), getattr(ai_usage_count, name), name)
        for name in ('build_svg', 'build_html', 'hour_range', 'day_segments', 'color_map', 'summary_text', 'md', 'esc', 'fit',
                     'CSS', '_lanes', '_arc_path'):
            self.assertIs(getattr(ai_usage, name), getattr(ai_usage_chart, name), name)


class AgentWorkflowSplit(Base):
    def test_finish_saves_the_note(self):
        request = self.base / 'request.json'
        request.write_text(json.dumps({'note': {'path': 'work/案件/新規.md', 'content': '# 新規\n\n本文\n', 'expected': None}}),
                           encoding='utf-8')
        result = work_records.finish(self.vault, json.loads(request.read_text(encoding='utf-8')))
        self.assertTrue(result['complete'])
        self.assertIsNone(result['task_id'])
        self.assertEqual((self.vault / 'work' / '案件' / '新規.md').read_text(encoding='utf-8'), '# 新規\n\n本文\n')
        self.assertTrue(Path(result['journal']).is_file())
        # 同じ要求のやり直しは、同じ結果で通る
        self.assertEqual(work_records.finish(self.vault, json.loads(request.read_text(encoding='utf-8'))), result)

    def test_work_records_finish_refuses_outside_the_vault(self):
        with self.assertRaises(ValueError):
            work_records.finish(self.vault, {'note': {'path': '../out.md', 'content': 'x', 'expected': None}})
        self.assertFalse((self.base / 'out.md').exists())


class AiUsageSplit(Base):
    DIARY = ('# 2026-11-24\n\n## ログ\n'
             '- 09:00〜10:30（開発） ログイン修正 — バグ対応\n'
             '- 10:15〜11:00（調べもの） 競合調査 — 比較\n'
             '- 14:00 議事録を要約して\n'
             '- 15:00〜15:30（プライベート） ジム\n')

    def setUp(self):
        super().setUp()
        (self.vault / 'diary').mkdir()
        (self.vault / 'diary' / '2026-11-24.md').write_text(self.DIARY, encoding='utf-8')
        (self.vault / 'reports').mkdir()

    def test_count_cli_gives_plain_data(self):
        result = json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--start', '2026-11-23', '--json'))
        self.assertEqual(result['start'], '2026-11-23')
        self.assertEqual(result['end'], '2026-11-29')
        self.assertEqual(result['total_minutes'], 135)
        self.assertEqual(result['by_category'], {'開発': 90, '調べもの': 30, '文章・資料': 15})
        self.assertEqual(result['blocks'], 3)
        self.assertEqual(result['sources'], {'diary': 3})
        self.assertEqual(len(result['notes']), 1)
        self.assertNotIn('out', result)
        self.assertFalse(list((self.vault / 'reports').iterdir()))   # 数えるだけで、何も書かない

    def test_count_cli_text_and_week_option(self):
        text = self.ok('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26')
        self.assertIn('合計 2時間15分', text)
        self.assertEqual(json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26', '--json'))['start'], '2026-11-23')
        bad = self.run_script('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26', '--start', '2026-11-23')
        self.assertEqual(bad.returncode, 2)
        bad = self.run_script('ai_usage_count.py', '--vault', self.vault, '--start', 'あした')
        self.assertEqual(bad.returncode, 2)

    def test_entry_cli_composes_count_and_chart_with_the_same_numbers(self):
        out = self.base / 'chart.html'
        entry = json.loads(self.ok('ai_usage.py', '--vault', self.vault, '--start', '2026-11-23', '--out', out, '--json'))
        count = json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--start', '2026-11-23', '--json'))
        self.assertEqual(entry.pop('out'), str(out))
        self.assertEqual((entry.pop('contract'), count.pop('contract')), ('ai_usage/1', 'ai_usage_count/1'))
        self.assertEqual(entry, count)
        self.assertEqual(list(json.loads(out.with_suffix('.json').read_text(encoding='utf-8'))), list(entry) + ['out'])
        page = out.read_text(encoding='utf-8')
        self.assertTrue(page.startswith('<!DOCTYPE html>'))
        self.assertIn('AIを使った時間 11月23日〜11月29日', page)
        self.assertIn('<svg', page)
        self.assertNotIn('ログイン修正 — バグ対応', page)   # 会話の中身（行の後半）は入れない

    def test_entry_html_equals_chart_of_the_counted_blocks(self):
        start = date(2026, 11, 23)
        blocks, notes, _ = ai_usage_count.collect(start, vault=self.vault)
        out = self.base / 'x.html'
        ai_usage.run(start, out, vault=self.vault)
        self.assertEqual(out.read_text(encoding='utf-8'), ai_usage_chart.build_html(blocks, start, 7, notes))
        self.assertEqual(ai_usage.build_svg(blocks, start), ai_usage_chart.build_svg(blocks, start))

    def test_text_output_of_the_entry_keeps_its_shape(self):
        text = self.ok('ai_usage.py', '--vault', self.vault, '--start', '2026-11-23', '--out', self.base / 'y.html')
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith('合計 2時間15分（開発 1時間30分 / 調べもの 30分 / 文章・資料 15分）'))
        self.assertTrue(lines[1].startswith('書き出し先: '))
        self.assertTrue(lines[2].startswith('注記: '))


if __name__ == '__main__':
    unittest.main()
