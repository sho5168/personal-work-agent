"""memory_append.py（決定ログ・日記への安全な追記）の確認（標準ライブラリだけ）。"""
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

import memory_append  # noqa: E402

DAY = date(2026, 11, 28)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode('utf-8'))


class Decision(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def text(self, rel):
        return (self.root / rel).read_bytes().decode('utf-8')

    def test_creates_from_template_then_inserts_on_top(self):
        result = memory_append.append_decision(self.root, '仕事', '最初の決定 スペース入り', DAY)
        self.assertTrue(result['ok'] and result['created'])
        self.assertIn('- 2026-11-28 [仕事] 最初の決定 スペース入り', self.text('decisions.md'))
        memory_append.append_decision(self.root, '家', '二つ目', date(2026, 11, 29))
        lines = [l for l in self.text('decisions.md').split('\n') if l.startswith('- 2026')]
        self.assertEqual(lines, ['- 2026-11-29 [家] 二つ目', '- 2026-11-28 [仕事] 最初の決定 スペース入り'])
        self.assertIn('形式：', self.text('decisions.md'))

    def test_duplicate_is_skipped(self):
        memory_append.append_decision(self.root, '仕事', '同じ', DAY)
        before = self.text('decisions.md')
        result = memory_append.append_decision(self.root, '仕事', '同じ', DAY)
        self.assertTrue(result['duplicate'])
        self.assertEqual(self.text('decisions.md'), before)

    def test_keeps_existing_lines_and_crlf(self):
        original = '# 決定ログ\r\n\r\n- 2026-11-01 [家] 前の行\r\n'
        write(self.root / 'decisions.md', original)
        memory_append.append_decision(self.root, '仕事', '追加', DAY)
        data = self.text('decisions.md')
        self.assertEqual(data, '# 決定ログ\r\n\r\n- 2026-11-28 [仕事] 追加\r\n- 2026-11-01 [家] 前の行\r\n')

    def test_rejects_multiline(self):
        with self.assertRaises(ValueError):
            memory_append.append_decision(self.root, '仕事', '1行目\n2行目', DAY)


class Log(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def diary(self):
        return (self.root / 'diary' / '2026-11-28.md').read_bytes().decode('utf-8')

    def test_creates_diary_from_template(self):
        result = memory_append.append_log(self.root, '話題 — やったこと', '09:05', DAY, None)
        self.assertTrue(result['created'])
        text = self.diary()
        self.assertTrue(text.startswith('# 2026-11-28\n'))
        self.assertTrue(text.rstrip().endswith('- 09:05 話題 — やったこと'))

    def test_appends_to_end_of_log_section_with_tag(self):
        write(self.root / 'diary' / '2026-11-28.md', '# 2026-11-28\n\n要約\n\n## ログ\n- 08:00 a — b\n\n## メモ\n別の節\n')
        memory_append.append_log(self.root, '直して — 訂正された', '10:00', DAY, '訂正')
        self.assertEqual(self.diary(), '# 2026-11-28\n\n要約\n\n## ログ\n- 08:00 a — b\n- 10:00 [訂正] 直して — 訂正された\n\n## メモ\n別の節\n')

    def test_adds_section_when_missing_and_skips_duplicate(self):
        write(self.root / 'diary' / '2026-11-28.md', '# 2026-11-28\n\n要約\n')
        memory_append.append_log(self.root, 'x — y', '7:30', DAY, None)
        self.assertEqual(self.diary(), '# 2026-11-28\n\n要約\n\n## ログ\n- 07:30 x — y\n')
        self.assertTrue(memory_append.append_log(self.root, 'x — y', '07:30', DAY, None)['duplicate'])

    def test_real_diary_folder_name_and_bad_time(self):
        write(self.root / '設定.md', '## 起点ファイルの実名\n\n| 役割 | 実名 |\n|---|---|\n| 日記フォルダ | 日記/ |\n')
        memory_append.append_log(self.root, 'a — b', '01:00', DAY, None)
        self.assertTrue((self.root / '日記' / '2026-11-28.md').is_file())
        with self.assertRaises(ValueError):
            memory_append.append_log(self.root, 'a — b', '25:00', DAY, None)


class CommandLine(unittest.TestCase):
    def test_cli_with_japanese_and_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
            result = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'memory_append.py'), '--vault', folder, 'decision',
                                     '--field', '仕事', '--text', '日本語 と スペース', '--date', '2026-11-28'],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', 'replace'))
            report = json.loads(result.stdout.decode('utf-8'))
            self.assertEqual(report['line'], '- 2026-11-28 [仕事] 日本語 と スペース')
            bad = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'memory_append.py'), '--vault', folder + '/none',
                                  'log', '--text', 'a'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            self.assertEqual(bad.returncode, 1)


if __name__ == '__main__':
    unittest.main()
