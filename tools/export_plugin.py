#!/usr/bin/env python3
"""personal-work-agent（PWA）から、子のプラグイン（one-memory・memory-dreaming）のリポジトリを作る。

PWA だけが正本。子のリポジトリは、次の2つから作る生成物で、子では直接直さない。
  export/<名前>/files.txt     PWA の中のファイルを、そのまま子へ写す一覧（1行に1つ。リポジトリ直下からの / 区切りの道。
                              # から始まる行と空行は無視。ワイルドカードは使わない）
  export/<名前>/overlay/**    子だけのファイル（マニフェスト・README・CHANGELOG・フック・docs・子のテストなど）。
                              同じ道のまま子へ置く

使い方:
  python tools/export_plugin.py <名前> --out DIR          DIR の中身を書き出しと同じにする（無いファイルは消す。DIR/.git は触らない）
  python tools/export_plugin.py <名前> --check DIR        DIR が書き出しと同じか調べる（違えば終了コード1）
  python tools/export_plugin.py --test <名前>|all         仮の場所へ書き出して、子のテストを動かす

DIR に書く EXPORTED_FROM.json は、元のコミット・版・ファイルごとの sha256 を持つ（子のテストが改変を見つける）。
Python 3.9 互換、標準ライブラリだけ。
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT_DIR = 'export'
MANIFEST_NAME = 'EXPORTED_FROM.json'
SOURCE_NAME = 'sho5168/personal-work-agent'
NAME_RE = re.compile(r'^[a-z0-9][a-z0-9-]*$')


class ExportError(Exception):
    pass


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def clean_rel(rel):
    """子の中の道として安全か確かめて、/ 区切りの文字列で返す。"""
    if not isinstance(rel, str) or not rel or rel != rel.strip():
        raise ExportError('道が空、または前後に空白がある: %r' % (rel,))
    if '\\' in rel or ':' in rel or rel.startswith('/') or any(ord(c) < 32 for c in rel):
        raise ExportError('絶対パス・区切り・制御文字を含む道は使えない: %r' % (rel,))
    parts = rel.split('/')
    if any(p in ('', '.', '..') for p in parts):
        raise ExportError('".." や空の部分を含む道は使えない: %r' % (rel,))
    if any(c in rel for c in '*?[]'):
        raise ExportError('ワイルドカードは使えない: %r' % (rel,))
    if rel == MANIFEST_NAME or '__pycache__' in parts or parts[0] == '.git':
        raise ExportError('書き出せない道: %r' % (rel,))
    return rel


def _inside(base, path):
    """path が、リンクでなく、実体も base の中にあるファイルか。"""
    try:
        if path.is_symlink() or not path.is_file():
            return False
        real, root = path.resolve(), Path(base).resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return root in real.parents


def read_list(root, name):
    path = Path(root) / EXPORT_DIR / name / 'files.txt'
    if not path.is_file():
        raise ExportError('%s が無い' % path.as_posix())
    rels = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        rel = clean_rel(line)
        if rel.split('/')[0] == EXPORT_DIR:
            raise ExportError('export/ の中のファイルは files.txt に書けない（overlay に置く）: ' + rel)
        if rel in rels:
            raise ExportError('files.txt に同じ道が2回ある: ' + rel)
        rels.append(rel)
    return rels


def overlay_files(root, name):
    base = Path(root) / EXPORT_DIR / name / 'overlay'
    if not base.is_dir() or base.is_symlink():
        raise ExportError('%s が無い' % base.as_posix())
    rels = []
    for path in sorted(base.rglob('*')):
        rel_parts = path.relative_to(base).parts
        if '__pycache__' in rel_parts or path.is_dir() or path.is_symlink():
            continue  # リンクは辿らない
        if not _inside(base, path):
            continue
        rels.append(clean_rel('/'.join(rel_parts)))
    return rels


def plan(root, name):
    """書き出すファイルの表 {子の中の道: 元のファイル}。"""
    root = Path(root)
    if not NAME_RE.match(name or ''):
        raise ExportError('名前が正しくない: %r' % (name,))
    if not (root / EXPORT_DIR / name).is_dir():
        raise ExportError('export/%s が無い' % name)
    listed = read_list(root, name)
    over = overlay_files(root, name)
    both = sorted(set(listed) & set(over))
    if both:
        raise ExportError('files.txt と overlay の両方にある: ' + ', '.join(both))
    table = {}
    for rel in listed:
        src = root / rel
        if not _inside(root, src):
            raise ExportError('files.txt のファイルが無い、またはリポジトリの外・リンク: ' + rel)
        table[rel] = src
    base = root / EXPORT_DIR / name / 'overlay'
    for rel in over:
        table[rel] = base / rel
    if '.claude-plugin/plugin.json' not in table:
        raise ExportError('.claude-plugin/plugin.json が無い')
    return dict(sorted(table.items()))


def source_commit(root):
    try:
        out = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=20)
        sha = out.stdout.decode('ascii', 'replace').strip()
        if out.returncode == 0 and re.match(r'^[0-9a-f]{40}$', sha):
            return sha
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def build(root, name):
    """(ファイルの表, 中身 {道: bytes}, EXPORTED_FROM.json の dict)。"""
    table = plan(root, name)
    blobs = {rel: src.read_bytes() for rel, src in table.items()}
    version = json.loads(blobs['.claude-plugin/plugin.json'].decode('utf-8'))['version']
    manifest = {
        'source': SOURCE_NAME,
        'commit': source_commit(root),
        'plugin': name,
        'version': version,
        'files': {rel: sha256_bytes(blobs[rel]) for rel in sorted(blobs)},
    }
    return table, blobs, manifest


def manifest_bytes(manifest):
    return (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')


def _walk(out):
    """out の中のファイル・リンクの道（.git と __pycache__ は除く）。"""
    found = []
    for dirpath, dirnames, filenames in os.walk(str(out)):
        dirnames[:] = [d for d in dirnames if d not in ('.git', '__pycache__')]
        for fn in filenames:
            found.append(Path(dirpath, fn).relative_to(out).as_posix())
        for d in dirnames:
            if Path(dirpath, d).is_symlink():
                found.append(Path(dirpath, d).relative_to(out).as_posix())
    return sorted(found)


def check_target(out, name):
    out = Path(out)
    if not out.exists():
        return
    if not out.is_dir() or out.is_symlink():
        raise ExportError('%s はフォルダではない' % out)
    marker = out / MANIFEST_NAME
    plugin = None
    if marker.is_file():
        try:
            plugin = json.loads(marker.read_text(encoding='utf-8')).get('plugin')
        except (OSError, ValueError, AttributeError):
            plugin = None
    if plugin is not None and plugin != name:
        raise ExportError('%s は別のプラグイン（%s）の書き出し先' % (out, plugin))
    if (out / '.git').exists() or plugin == name:
        return  # 子のリポジトリ、または前に同じ名前で書き出したフォルダ
    if any(out.iterdir()):
        raise ExportError('%s は空ではなく、.git も無い。別のフォルダの可能性があるので書かない' % out)


def write_export(root, name, out, check_dir=True):
    root, out = Path(root), Path(out)
    table, blobs, manifest = build(root, name)
    if check_dir:
        check_target(out, name)
    out.mkdir(parents=True, exist_ok=True)
    keep = set(blobs) | {MANIFEST_NAME}
    for rel in _walk(out):
        if rel not in keep:
            (out / rel).unlink()
    for rel, data in blobs.items():
        dest = out / rel
        if dest.is_symlink():
            dest.unlink()
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not (dest.is_file() and dest.read_bytes() == data):
            dest.write_bytes(data)
        if os.name != 'nt':
            mode = dest.stat().st_mode
            if table[rel].stat().st_mode & 0o111:
                dest.chmod(mode | 0o111)
            elif mode & 0o111:
                dest.chmod(mode & ~0o111)
    (out / MANIFEST_NAME).write_bytes(manifest_bytes(manifest))
    # 空になったフォルダを消す（.git は触らない）
    for dirpath, dirnames, _ in os.walk(str(out), topdown=False):
        p = Path(dirpath)
        if p == out or '.git' in p.relative_to(out).parts:
            continue
        if not any(p.iterdir()):
            p.rmdir()
    return manifest


def diff(root, name, out):
    """書き出しと out の違いの文（無ければ空）。EXPORTED_FROM.json の commit は見ない。"""
    out = Path(out)
    _, blobs, manifest = build(root, name)
    if not out.is_dir():
        return ['%s が無い' % out]
    problems = []
    for rel in sorted(blobs):
        path = out / rel
        if not path.is_file() or path.is_symlink():
            problems.append('無い: ' + rel)
        elif path.read_bytes() != blobs[rel]:
            problems.append('違う: ' + rel)
    for rel in _walk(out):
        if rel not in blobs and rel != MANIFEST_NAME:
            problems.append('余分: ' + rel)
    marker = out / MANIFEST_NAME
    if not marker.is_file():
        problems.append('無い: ' + MANIFEST_NAME)
    else:
        try:
            have = json.loads(marker.read_text(encoding='utf-8'))
        except ValueError:
            have = None
        if not isinstance(have, dict):
            problems.append('読めない: ' + MANIFEST_NAME)
        else:
            for key in ('source', 'plugin', 'version', 'files'):
                if have.get(key) != manifest[key]:
                    problems.append('違う: %s の %s' % (MANIFEST_NAME, key))
    return problems


def run_tests(root, name):
    with tempfile.TemporaryDirectory(prefix='export-%s-' % name) as tmp:
        write_export(root, name, tmp, check_dir=False)
        env = dict(os.environ)
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        print('== %s のテスト（%s）' % (name, tmp), flush=True)
        result = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests'],
                                cwd=tmp, env=env)
        return result.returncode


def all_names(root):
    base = Path(root) / EXPORT_DIR
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir() if p.is_dir() and (p / 'files.txt').is_file())


def main(argv=None):
    parser = argparse.ArgumentParser(description='PWA から子のプラグインのリポジトリを書き出す')
    parser.add_argument('name', nargs='?', help='プラグインの名前（export/ の下のフォルダ名）')
    parser.add_argument('--out', metavar='DIR', help='書き出し先（.git があるフォルダ、または空・無いフォルダ）')
    parser.add_argument('--check', metavar='DIR', help='DIR が書き出しと同じか調べる')
    parser.add_argument('--test', metavar='NAME', help='仮の場所へ書き出して子のテストを動かす（all で全部）')
    args = parser.parse_args(argv)
    try:
        if args.test:
            names = all_names(ROOT) if args.test == 'all' else [args.test]
            if not names:
                raise ExportError('書き出すプラグインが無い')
            for name in names:
                plan(ROOT, name)
            failed = [n for n in names if run_tests(ROOT, n) != 0]
            if failed:
                print('失敗: ' + ', '.join(failed), file=sys.stderr)
                return 1
            return 0
        if not args.name:
            parser.error('名前が要る（--test の場合は --test NAME）')
        if args.check:
            problems = diff(ROOT, args.name, args.check)
            if problems:
                print('%s は書き出しと違う（PWA で直して、書き出し直す）:' % args.check, file=sys.stderr)
                for line in problems:
                    print('  ' + line, file=sys.stderr)
                return 1
            print('一致: %s' % args.check)
            return 0
        if not args.out:
            parser.error('--out DIR か --check DIR が要る')
        manifest = write_export(ROOT, args.name, args.out)
        print('書き出した: %s（%s %s、%d ファイル）' % (args.out, args.name, manifest['version'], len(manifest['files'])))
        return 0
    except ExportError as exc:
        print('エラー: %s' % exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
