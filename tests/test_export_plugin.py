"""tools/export_plugin.py（子のプラグインの書き出し）と、export/ の中身の点検（標準ライブラリだけ）。

- files.txt と overlay に重なりがなく、files.txt のファイルが全部ある
- 書き出しは、同じ入力から同じものができる
- --check が、直されたファイルと余分なファイルを見つける
- `..`・絶対パス・リンク・別のフォルダへの書き出しを断る
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import export_plugin  # noqa: E402

NAMES = ('one-memory', 'memory-dreaming')
SCRIPT = ROOT / 'tools' / 'export_plugin.py'


def write(path, text, binary=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if binary:
        path.write_bytes(text)
    else:
        path.write_text(text, encoding='utf-8', newline='\n')


def make_root(base, files_txt, overlay=None, sources=None):
    """小さな偽のリポジトリ（export/demo と、元のファイル）を作る。"""
    root = Path(base) / 'repo'
    write(root / 'export' / 'demo' / 'files.txt', files_txt)
    overlay = {'.claude-plugin/plugin.json': json.dumps({'name': 'demo', 'version': '1.2.3'})} if overlay is None else overlay
    for rel, text in overlay.items():
        write(root / 'export' / 'demo' / 'overlay' / rel, text)
    for rel, text in (sources if sources is not None else {'scripts/a.py': 'print(1)\n'}).items():
        write(root / rel, text)
    return root


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(Path(folder).rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(folder).parts}


class RealExportDefinitions(unittest.TestCase):
    def test_no_overlap_and_all_listed_files_exist(self):
        for name in NAMES:
            with self.subTest(name=name):
                listed = export_plugin.read_list(ROOT, name)
                overlay = export_plugin.overlay_files(ROOT, name)
                self.assertEqual(set(listed) & set(overlay), set())
                self.assertEqual(len(listed), len(set(listed)))
                for rel in listed:
                    self.assertTrue((ROOT / rel).is_file(), rel + ' が無い')
                export_plugin.plan(ROOT, name)

    def test_files_txt_is_sorted_and_has_no_wildcards(self):
        for name in NAMES:
            lines = [l.strip() for l in (ROOT / 'export' / name / 'files.txt').read_text(encoding='utf-8').splitlines()]
            lines = [l for l in lines if l and not l.startswith('#')]
            self.assertEqual(lines, sorted(lines))
            for line in lines:
                self.assertFalse(re.search(r'[*?\[\]]', line), line)

    def test_names_are_ascii_and_versions_match(self):
        for name in NAMES:
            table = export_plugin.plan(ROOT, name)
            for rel in table:
                self.assertTrue(rel.isascii(), rel)
            version = json.loads(table['.claude-plugin/plugin.json'].read_text(encoding='utf-8'))['version']
            for rel in ('.codex-plugin/plugin.json', '.cursor-plugin/plugin.json', '.antigravity-plugin/plugin.json'):
                self.assertEqual(json.loads(table[rel].read_text(encoding='utf-8'))['version'], version, name + ' ' + rel)
            self.assertIn('tests/test_exported_from_pwa.py', table)
            self.assertIn('.github/workflows/ci.yml', table)

    def test_retired_sync_machinery_is_gone(self):
        for name in NAMES:
            table = export_plugin.plan(ROOT, name)
            for rel in table:
                self.assertFalse(rel.startswith('tools/sync_'), rel)
                self.assertFalse(rel.endswith('_UPSTREAM.json'), rel)
        for rel in ('tools/sync_one_memory.py', 'tools/ONE_MEMORY_UPSTREAM.json', 'tests/test_one_memory_vendor.py'):
            self.assertFalse((ROOT / rel).exists(), rel)

    def test_export_is_deterministic(self):
        for name in NAMES:
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                export_plugin.write_export(ROOT, name, a)
                export_plugin.write_export(ROOT, name, b)
                self.assertEqual(tree(a), tree(b))
                data = json.loads((Path(a) / 'EXPORTED_FROM.json').read_text(encoding='utf-8'))
                self.assertEqual(data['source'], 'sho5168/personal-work-agent')
                self.assertEqual(data['plugin'], name)
                self.assertEqual(sorted(data['files']), sorted(p for p in tree(a) if p != 'EXPORTED_FROM.json'))
                self.assertNotIn(b'\r\n', (Path(a) / 'EXPORTED_FROM.json').read_bytes())

    def test_real_export_passes_its_own_guard_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_plugin.write_export(ROOT, 'memory-dreaming', tmp)
            done = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_exported_from_pwa.py'],
                                  cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            self.assertEqual(done.returncode, 0, done.stdout.decode('utf-8', 'replace'))
            target = Path(tmp) / 'scripts' / 'memory_check.py'
            target.write_bytes(target.read_bytes() + b'\n# edited\n')
            done = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_exported_from_pwa.py'],
                                  cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            self.assertNotEqual(done.returncode, 0)


class ExportBehaviour(unittest.TestCase):
    def test_check_detects_edit_missing_and_extra(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n')
            out = Path(base) / 'out'
            export_plugin.write_export(root, 'demo', out)
            self.assertEqual(export_plugin.diff(root, 'demo', out), [])
            (out / 'scripts' / 'a.py').write_text('print(2)\n', encoding='utf-8')
            self.assertEqual(export_plugin.diff(root, 'demo', out), ['違う: scripts/a.py'])
            export_plugin.write_export(root, 'demo', out)
            (out / 'extra.txt').write_text('x', encoding='utf-8')
            self.assertEqual(export_plugin.diff(root, 'demo', out), ['余分: extra.txt'])
            (out / 'extra.txt').unlink()
            (out / 'scripts' / 'a.py').unlink()
            self.assertEqual(export_plugin.diff(root, 'demo', out), ['無い: scripts/a.py'])

    def test_check_command_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_plugin.write_export(ROOT, 'memory-dreaming', tmp)
            run = lambda: subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), 'memory-dreaming', '--check', tmp],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(run().returncode, 0)
            (Path(tmp) / 'stray.txt').write_text('x', encoding='utf-8')
            done = run()
            self.assertEqual(done.returncode, 1)
            self.assertIn('stray.txt', done.stderr.decode('utf-8'))

    def test_check_ignores_the_commit_field(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n')
            out = Path(base) / 'out'
            export_plugin.write_export(root, 'demo', out)
            marker = out / 'EXPORTED_FROM.json'
            data = json.loads(marker.read_text(encoding='utf-8'))
            data['commit'] = '0' * 40
            marker.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(export_plugin.diff(root, 'demo', out), [])

    def test_out_removes_files_not_in_the_export_but_keeps_git(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n')
            out = Path(base) / 'out'
            write(out / '.git' / 'HEAD', 'ref: refs/heads/main\n')
            write(out / 'old' / 'gone.txt', 'x')
            export_plugin.write_export(root, 'demo', out)
            self.assertTrue((out / '.git' / 'HEAD').is_file())
            self.assertFalse((out / 'old').exists())
            self.assertTrue((out / 'scripts' / 'a.py').is_file())

    def test_binary_files_are_copied_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'assets/x.bin\n')
            blob = bytes(range(256)) + b'\r\n\x00'
            write(root / 'assets' / 'x.bin', blob, binary=True)
            out = Path(base) / 'out'
            manifest = export_plugin.write_export(root, 'demo', out)
            self.assertEqual((out / 'assets' / 'x.bin').read_bytes(), blob)
            self.assertEqual(manifest['files']['assets/x.bin'], export_plugin.sha256_bytes(blob))
            self.assertEqual(manifest['version'], '1.2.3')

    def test_refuses_a_folder_that_is_not_the_target_repo(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n')
            other = Path(base) / 'other'
            write(other / 'important.txt', 'keep')
            with self.assertRaises(export_plugin.ExportError):
                export_plugin.write_export(root, 'demo', other)
            self.assertTrue((other / 'important.txt').is_file())
            git_other = Path(base) / 'git-other'
            write(git_other / '.git' / 'HEAD', 'x')
            write(git_other / 'EXPORTED_FROM.json', json.dumps({'plugin': 'someone-else'}))
            with self.assertRaises(export_plugin.ExportError):
                export_plugin.write_export(root, 'demo', git_other)
            empty = Path(base) / 'empty'
            empty.mkdir()
            export_plugin.write_export(root, 'demo', empty)

    def test_refuses_overlap_between_files_and_overlay(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n', overlay={'.claude-plugin/plugin.json': '{"version": "1"}', 'scripts/a.py': 'x'})
            with self.assertRaises(export_plugin.ExportError):
                export_plugin.plan(root, 'demo')

    def test_refuses_unsafe_paths(self):
        for bad in ('../secret.txt', 'scripts/../../secret.txt', '/etc/passwd', 'C:/x', 'a\\b', 'scripts/*.py', './scripts/a.py',
                    'EXPORTED_FROM.json', '.git/config', 'export/demo/files.txt'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as base:
                root = make_root(base, bad + '\n')
                write(Path(base) / 'secret.txt', 'secret')
                with self.assertRaises(export_plugin.ExportError):
                    export_plugin.plan(root, 'demo')

    def test_refuses_a_listed_file_that_is_missing_or_a_symlink_out_of_the_root(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/missing.py\n')
            with self.assertRaises(export_plugin.ExportError):
                export_plugin.plan(root, 'demo')
            secret = Path(base) / 'secret.txt'
            write(secret, 'secret')
            root = make_root(Path(base) / 'two', 'scripts/link.py\n')
            try:
                os.symlink(str(secret), str(root / 'scripts' / 'link.py'))
            except (OSError, NotImplementedError):
                self.skipTest('symlink unavailable')
            with self.assertRaises(export_plugin.ExportError):
                export_plugin.plan(root, 'demo')

    def test_symlinks_in_overlay_are_skipped(self):
        with tempfile.TemporaryDirectory() as base:
            root = make_root(base, 'scripts/a.py\n')
            secret = Path(base) / 'secret.txt'
            write(secret, 'secret')
            try:
                os.symlink(str(secret), str(root / 'export' / 'demo' / 'overlay' / 'link.txt'))
            except (OSError, NotImplementedError):
                self.skipTest('symlink unavailable')
            self.assertNotIn('link.txt', export_plugin.plan(root, 'demo'))

    def test_refuses_bad_names(self):
        for bad in ('../one-memory', 'One', '', 'a/b'):
            with self.subTest(bad=bad), self.assertRaises(export_plugin.ExportError):
                export_plugin.plan(ROOT, bad)

    def test_cli_refuses_unknown_name_with_error_code(self):
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), 'nope', '--out', tempfile.gettempdir() + '/nope-out'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 2)


class ChildrenKeepAConsistentShape(unittest.TestCase):
    def test_no_personal_values_in_export(self):
        email = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}\b')
        allowed = ('example.com', 'example.org', 'example.jp', 'anthropic.com')
        for path in (ROOT / 'export').rglob('*'):
            if path.is_file():
                try:
                    text = path.read_text(encoding='utf-8')
                except UnicodeDecodeError:
                    continue
                for found in email.findall(text):
                    self.assertTrue(found.lower().endswith(allowed), '%s: %s' % (path, found))

    def test_children_do_not_describe_themselves_as_the_source(self):
        for name in NAMES:
            for rel in ('CONTRIBUTING.md',) + (('CLAUDE.md',) if name == 'memory-dreaming' else ()):
                text = (ROOT / 'export' / name / 'overlay' / rel).read_text(encoding='utf-8')
                self.assertIn('personal-work-agent', text, name + ' ' + rel)
                self.assertIn('export_plugin.py', text, name + ' ' + rel)
                self.assertNotIn('sync_memory_dreaming', text)
                self.assertNotIn('sync_one_memory', text)


if __name__ == '__main__':
    unittest.main()
