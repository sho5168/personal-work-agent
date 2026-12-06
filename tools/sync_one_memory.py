#!/usr/bin/env python3
"""one-memory の記憶の部分（スクリプト・手順書・雛形）を、このプラグインへそのまま写す（正本は one-memory）。

入れ子: personal-work-agent ⊃ one-memory の2段。one-memory が dreaming と共有の scripts/ を含めた正本で、ここはその写し。
写したあとのファイルは、ここでは直さない（直すのは one-memory）。

使い方:
  python tools/sync_one_memory.py [--from ../one-memory]          写して tools/ONE_MEMORY_UPSTREAM.json を書く
  python tools/sync_one_memory.py [--from ../one-memory] --check  写さずに差を出す（差があれば終了コード1）

写すもの（one-memory の中の）:
  scripts/*.py の全部
  skills/<名前>/** の全部                 （memory-core・memory-conventions・memory-index・setup・dreaming。dreaming の references も）
  templates/** の全部
写さないもの: hooks・commands・rules・docs・README・マニフェストなど、このプラグイン自身のもの。
このプラグイン自身のファイルが、写すものと同じ階層に並んでよい（scripts/memory_extension.py や skills/work-setup など）。
manifest（tools/ONE_MEMORY_UPSTREAM.json）に載るのは写したファイルだけで、版・コミット・ファイルごとの sha256 を持つ。
Python 3.9 互換、標準ライブラリだけ。
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = Path('tools') / 'ONE_MEMORY_UPSTREAM.json'
SOURCE_NAME = 'sho5168/one-memory'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _inside(base, path):
    """path が、リンクでなく、実体も base の中にあるファイルか（外を指すリンクは辿らない）。"""
    try:
        if Path(path).is_symlink() or not Path(path).is_file():
            return False
        real, root = Path(path).resolve(), Path(base).resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return real == root or root in real.parents


def _tree(base, rel):
    folder = base / rel
    if not folder.is_dir() or folder.is_symlink():
        return []
    return [p.relative_to(base).as_posix() for p in sorted(folder.rglob('*'))
            if '__pycache__' not in p.parts and _inside(base, p)]


def skill_names(src):
    folder = src / 'skills'
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_dir() and (p / 'SKILL.md').is_file())


def source_files(src):
    """写す対象（src からの相対パス、/ 区切り）。"""
    files = []
    scripts = src / 'scripts'
    if scripts.is_dir():
        files += [p.relative_to(src).as_posix() for p in sorted(scripts.glob('*.py')) if _inside(src, p)]
    for name in skill_names(src):
        files += _tree(src, 'skills/' + name)
    files += _tree(src, 'templates')
    return files


def source_version(src):
    data = json.loads((src / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
    return data['version']


def source_commit(src):
    try:
        out = subprocess.run(['git', '-C', str(src), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True)
        return out.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def previous_files():
    """前に写したファイルの一覧（manifest）。無ければ空。"""
    try:
        return sorted(json.loads((ROOT / MANIFEST).read_text(encoding='utf-8')).get('files', {}))
    except (OSError, ValueError):
        return []


def _removable(rel):
    """消してよい写しか: ROOT の中の相対パスで、親の実体も ROOT の中のファイル（絶対パス・.. ・外へ出るリンクは不可）。"""
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or '..' in Path(rel).parts:
        return False
    path = ROOT / rel
    try:
        root = ROOT.resolve()
        parent = path.parent.resolve()
        if not (parent == root or root in parent.parents):
            return False
        return path.is_file() or path.is_symlink()
    except (OSError, RuntimeError, ValueError):
        return False


def stale_files(src, files):
    """ここにあって、もう正本に無い写したファイル。前の manifest にあるもの、と、写すスキルのフォルダの中の余分なファイル。"""
    keep = set(files)
    found = [rel for rel in previous_files() if rel not in keep and _removable(rel)]
    for name in skill_names(src):
        for rel in _tree(ROOT, 'skills/' + name):
            if rel not in keep and rel not in found:
                found.append(rel)
    return sorted(found)


def differences(src, files):
    diffs = []
    for rel in files:
        dst = ROOT / rel
        if not dst.is_file():
            diffs.append('missing: ' + rel)
        elif sha256(dst) != sha256(src / rel):
            diffs.append('differs: ' + rel)
    diffs += ['extra: ' + rel for rel in stale_files(src, files)]
    return diffs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='src', default=str(ROOT.parent / 'one-memory'),
                    help='one-memory のチェックアウト（既定: ../one-memory）')
    ap.add_argument('--check', action='store_true', help='写さずに比べる（差があれば終了コード1）')
    args = ap.parse_args(argv)
    src = Path(args.src).resolve()
    if not (src / 'skills' / 'memory-core' / 'SKILL.md').is_file():
        print('one-memory のチェックアウトではない: ' + str(src), file=sys.stderr)
        return 2
    files = source_files(src)
    diffs = differences(src, files)
    if args.check:
        if diffs:
            print('\n'.join(diffs))
            return 1
        print('ok: %d files match' % len(files))
        return 0
    for rel in stale_files(src, files):
        if _removable(rel):
            (ROOT / rel).unlink()
    for rel in files:
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(src / rel), str(dst))
    manifest = {
        'source': SOURCE_NAME,
        'version': source_version(src),
        'commit': source_commit(src),
        'files': {rel: sha256(ROOT / rel) for rel in files},
    }
    (ROOT / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print('synced %d files from %s (version %s)' % (len(files), SOURCE_NAME, manifest['version']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
