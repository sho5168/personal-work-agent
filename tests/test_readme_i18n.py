"""README の多言語版が、日本語版（正本）と同じ骨組みかを点検する（標準ライブラリだけ）。

日本語版 README.ja.md を更新して他の言語を直し忘れたとき、ここで落ちて気づける。
見るのは骨組みだけ（言語切り替えの行・見出しの階層・コードブロックの命令・リンク先・表の行数・数字）。
文章の中身が合っているかは見ない。

    python -m unittest discover -s tests
"""
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = 'README.ja.md'
TRANSLATIONS = (
    'README.md', 'README.zh-CN.md', 'README.zh-TW.md', 'README.ko.md', 'README.es.md',
    'README.pt-BR.md', 'README.fr.md', 'README.de.md', 'README.vi.md', 'README.id.md', 'README.hi.md',
)
ALL = (SOURCE,) + TRANSLATIONS
# 日本語版だけに置くリンク先（デモ動画は日本語の音声なので、翻訳版には載せない）
SOURCE_ONLY_LINKS = ('https://pwa-lp.pages.dev/readme/demo.gif', 'https://pwa-lp.pages.dev/readme/demo.mp4')
# 翻訳版では、日本語の文字入りの図を英語の図に替える（正本のリンク先 → 翻訳版のリンク先）
TRANSLATED_LINKS = {'docs/images/architecture.png': 'docs/images/architecture.en.png',
                    'docs/images/memory-folder.png': 'docs/images/memory-folder.en.png',
                    # 紹介動画は日本語版だけ日本語の音声・字幕。翻訳版は英語版の動画を使う
                    'https://pwa-lp.pages.dev/readme/pr-ja.gif': 'https://pwa-lp.pages.dev/readme/pr-en.gif',
                    'https://pwa-lp.pages.dev/readme/pr-ja.mp4': 'https://pwa-lp.pages.dev/readme/pr-en.mp4'}
# 詳しい説明（README から移した節）は、言語ごとに docs/details*.md に置く（日本語版 → 各翻訳版）
SOURCE_DETAILS = 'docs/details.ja.md'


def details_name(readme):
    """README.<言語>.md → docs/details.<言語>.md（英語の README.md は docs/details.md）。"""
    stem = readme[len('README'):-len('.md')]
    return 'docs/details%s.md' % stem


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def lines_outside_fences(text):
    """コードブロックの外の行。言語切り替えの行と、翻訳版だけにある「正本はREADME.ja.md」の注記は除く。"""
    inside = False
    for line in text.splitlines():
        if line.startswith('[English](README.md)') or (line.startswith('>') and '(README.ja.md)' in line):
            continue
        if line.lstrip().startswith('```'):
            inside = not inside
            continue
        if not inside:
            yield line


def heading_levels(text):
    return [len(m.group(1)) for m in (re.match(r'(#+) ', l) for l in lines_outside_fences(text)) if m]


def code_blocks(text):
    """コードブロックごとの、コメント行・空行・<…>の置き場を除いた中身。"""
    blocks = []
    for m in re.finditer(r'```[^\n]*\n(.*?)```', text, re.S):
        rows = []
        for line in m.group(1).splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            rows.append(re.sub(r'<[^>\n]*>', '<>', line))
        blocks.append(rows)
    return blocks


def link_targets(text):
    """リンク先。「[名前](パス.md)」のような書き方の説明（実在しない例）は数えない。"""
    targets = re.findall(r'\]\(([^)]+)\)', '\n'.join(lines_outside_fences(text)))
    return Counter(t for t in targets if (ROOT / t).exists() or t.startswith('http'))


def table_rows(text):
    return sum(1 for l in lines_outside_fences(text) if l.startswith('|'))


def numbers(text):
    found = re.findall(r'\d+(?:[.,]\d+)+|(?<![\d.,])\d{3,}(?![\d])', ''.join(lines_outside_fences(text)))
    return Counter(n.replace(',', '') for n in found)


class ReadmeLanguages(unittest.TestCase):
    def test_files_exist(self):
        for name in ALL:
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).is_file())

    def test_language_switch_is_same_in_every_file_and_lists_all(self):
        switch = None
        for name in ALL:
            with self.subTest(name=name):
                line = next(l for l in read(name).splitlines() if l.startswith('[English](README.md)'))
                for other in ALL:
                    self.assertIn('(%s)' % other, line)
                if switch is None:
                    switch = line
                self.assertEqual(line, switch)


class TranslationsFollowSource(unittest.TestCase):
    def test_structure_matches_japanese_source(self):
        source = read(SOURCE)
        for name in TRANSLATIONS:
            text = read(name)
            with self.subTest(name=name, part='headings'):
                self.assertEqual(heading_levels(text), heading_levels(source))
            with self.subTest(name=name, part='code'):
                self.assertEqual(code_blocks(text), code_blocks(source))
            with self.subTest(name=name, part='tables'):
                self.assertEqual(table_rows(text), table_rows(source))
            with self.subTest(name=name, part='numbers'):
                self.assertEqual(numbers(text), numbers(source))
            with self.subTest(name=name, part='links'):
                expected = link_targets(source)
                for only in SOURCE_ONLY_LINKS:
                    expected.pop(only, None)
                for src, dst in dict(TRANSLATED_LINKS, **{SOURCE_DETAILS: details_name(name)}).items():
                    if src in expected:
                        expected[dst] = expected.pop(src)
                self.assertEqual(link_targets(text), expected)

    def test_details_files_exist_and_link_back(self):
        for name in ALL:
            with self.subTest(name=name):
                path = details_name(name)
                self.assertTrue((ROOT / path).is_file(), path)
                self.assertIn('(../%s)' % name, read(path))

    def test_no_scheduler_words(self):
        for name in TRANSLATIONS:
            text = read(name) + read(details_name(name))
            with self.subTest(name=name):
                self.assertNotIn('launchd', text)
                self.assertNotIn('claude -p', text)


if __name__ == '__main__':
    unittest.main()
