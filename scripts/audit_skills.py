"""どのスキルが業務スキル（終わったあとに監査する）かを決める。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/audit_skills.py classify <スキル名> [--skill-md SKILL.md のパス] [--vault 記憶フォルダ]
    python -X utf8 scripts/audit_skills.py set <スキル名> on|off [--vault 記憶フォルダ]

決める順番（上が先）:
1. このプラグインに同梱のスキル・Codex のシステムスキル: 業務スキルではない（source=shipped）
2. スキル自身の SKILL.md の front matter の印: `metadata:` の下の `audit: true|false`（行頭の `audit: true|false` も読む）（source=marker）
3. 記憶フォルダの設定ファイルの節「## 監査する業務スキル（audit）」の行「- スキル名: する」「- スキル名: しない」（source=settings）
4. どれも無ければ未定（audit=null、source=unknown）。呼び出し側（エージェント）が利用者に1回だけ尋ね、`set` で3.へ記録する

classify は、読めない・見つからないときも失敗にせず unknown を返す（終了コード 0）。
set は、設定ファイルの節の1行だけを足す・直す（ほかの文は消さない）。書く前に archive/migrations/<日付>/ へ控えを取り、同じ内容なら何も書かない。
JSON の名札は audit_skills/1（docs/contracts.md）。
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

import migrate
import vault_names
import vault_tools
import work_config

CONTRACT = 'audit_skills/1'
HEADING = '監査する業務スキル'
SECTION_TITLE = '## 監査する業務スキル（audit）'
SECTION_NOTE = ('業務スキル（仕事の手順を毎回の成果物に変えるスキル）を終えたあとに、漏れの確認（`audit-skill-run`）をするかを、スキルごとに決める。'
                'スキル自身の SKILL.md に `metadata:` の `audit: true|false` があれば、そちらが先。無いスキルだけ、ここを見る。'
                '1行に「- スキル名: する」か「- スキル名: しない」。「（例」の行は使わない。'
                'ここにも無いスキルは、初めて使うときに1回だけ尋ねて、この節に書く（`scripts/audit_skills.py set`）。')
FRONT = re.compile(r'\A\ufeff?---\s*\n(.*?)\n---', re.S)
NAME_OK = re.compile(r'[^\s:：\[\]#|*`]([^\n:：\[\]#|*`]{0,118}[^\s:：\[\]#|*`])?')
ON = ('する', 'on', 'true', 'yes')
OFF = ('しない', 'off', 'false', 'no')
SHIPPED_EXTRA = {'audit-skill-run', 'using-personal-work-agent', 'agent-core',
                 'memory-core', 'memory-conventions', 'memory-bootstrap', 'memory-index'}
BASE = Path(__file__).resolve().parents[1]


def key(name):
    """名前の比べ用: NFKC・小文字・前後の空白と引用符なし。"""
    return unicodedata.normalize('NFKC', str(name or '')).strip().strip('"\'').strip().lower()


def shipped_dir_names():
    """このプラグインに同梱のスキルの名前（実行時に skills/ から読む。そのままの綴り）。"""
    names = set(SHIPPED_EXTRA)
    try:
        names.update(p.name for p in (BASE / 'skills').iterdir() if p.is_dir())
    except OSError:
        pass
    return names


def shipped_names():
    """同梱のスキルの名前（比べ用の形）。"""
    return {key(n) for n in shipped_dir_names()}


def _bool(value):
    value = key(re.split(r'\s#', value or '', maxsplit=1)[0])
    if value in ('true', 'yes', 'on'):
        return True
    if value in ('false', 'no', 'off'):
        return False
    return None


def marker_of(text):
    """SKILL.md の本文から印。True・False、無い・読めないときは None。`metadata:` の下の `audit:` が先、次に行頭の `audit:`。"""
    found = FRONT.match(text or '')
    if not found:
        return None
    top = nested = None
    in_metadata = False
    for line in found.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line[:1] not in (' ', '\t'):
            in_metadata = bool(re.match(r'^metadata[ \t]*:[ \t]*(#.*)?$', line))
            match = re.match(r'^audit[ \t]*:[ \t]*(.*)$', line)
            if match:
                top = _bool(match.group(1))
            continue
        if in_metadata:
            match = re.match(r'^[ \t]+audit[ \t]*:[ \t]*(.*)$', line)
            if match:
                nested = _bool(match.group(1))
    return nested if nested is not None else top


def _read(path):
    try:
        if path.is_symlink() or not path.is_file():
            return None
        return path.read_bytes()[:20000].decode('utf-8', 'replace')
    except OSError:
        return None


def skill_md_candidates(name, vault=None):
    """名前から SKILL.md を探す場所（記憶フォルダの skills/・各入口の個人用スキルの置き場）。"""
    home = Path(os.environ.get('HOME') or os.environ.get('USERPROFILE') or Path.home())
    codex = Path(os.environ.get('CODEX_HOME') or home / '.codex')
    folders = []
    if vault:
        try:
            folders.append(Path(vault) / vault_names.load(vault)['skills'])
        except Exception:
            pass
    folders += [home / '.claude' / 'skills', codex / 'skills', home / '.agents' / 'skills',
                home / '.cursor' / 'skills', home / '.gemini' / 'config' / 'skills']
    return [f / name / 'SKILL.md' for f in folders]


def settings_text(vault):
    path = vault_names.settings_file(vault) if vault else None
    if path is None:
        return ''
    try:
        return path.read_bytes().decode('utf-8', 'replace').lstrip('\ufeff')
    except OSError:
        return ''


def _entry(line):
    """設定の1行 → (名前, 真偽 or None)。節の行でない・「（例」の行は None。"""
    match = re.match(r'^\s*[-*]\s+([^:：]+?)\s*[:：]\s*(.*?)\s*$', line)
    if not match or match.group(1).startswith(('（例', '(例')):
        return None
    value = key(re.split(r'[（(。、,]', match.group(2), maxsplit=1)[0])
    return match.group(1), True if value in ON else False if value in OFF else None


def settings_value(text, name):
    """設定の節から、スキル名の真偽。無い・読めないときは None（同じ名前が複数あれば、後の行が勝つ）。"""
    result, inside = None, False
    for line in (text or '').replace('\r\n', '\n').split('\n'):
        if line.startswith('## '):
            inside = line[3:].strip().startswith(HEADING)
            continue
        entry = _entry(line) if inside else None
        if entry and entry[1] is not None and key(entry[0]) == key(name):
            result = entry[1]
    return result


def vault_or_none(arg=None):
    try:
        root = Path(arg).expanduser() if arg else work_config.vault_path()
        return root if root.is_dir() else None
    except Exception:
        return None


def classify(name, skill_md=None, vault=None):
    """{'name', 'audit': True|False|None, 'source': marker|settings|shipped|unknown}。例外は投げない。"""
    result = {'name': name, 'audit': None, 'source': 'unknown'}
    try:
        if key(name) in shipped_names():
            return dict(result, audit=False, source='shipped')
        root = vault_or_none(vault)
        paths = ([Path(skill_md).expanduser()] if skill_md else []) + skill_md_candidates(name, root)
        for path in paths:
            mark = marker_of(_read(path))
            if mark is not None:
                return dict(result, audit=mark, source='marker')
        value = settings_value(settings_text(root), name)
        if value is not None:
            return dict(result, audit=value, source='settings')
    except Exception:
        pass
    return result


def _section_bounds(lines):
    start = next((i for i, line in enumerate(lines) if line.startswith('## ') and line[3:].strip().startswith(HEADING)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ') or lines[i].strip() == '---'), len(lines))
    return start, end


def edit_text(text, name, on):
    """設定ファイルの本文に、1行を足す・直した本文（ほかは変えない）。"""
    word = 'する' if on else 'しない'
    new_line = '- %s: %s' % (name, word)
    lines = text.split('\n')
    bounds = _section_bounds(lines)
    if bounds is None:
        block = [SECTION_TITLE, '', SECTION_NOTE, '', new_line, '']
        rule = max((i for i, line in enumerate(lines) if line.strip() == '---'), default=None)   # 末尾の区切り線（設定の雛形の最後の注）の手前へ
        if rule is None:
            body = text.rstrip('\n')
            return (body + '\n\n' if body else '') + '\n'.join(block)
        return '\n'.join(lines[:rule] + block + lines[rule:])
    start, end = bounds
    found = False
    for i in range(start + 1, end):
        entry = _entry(lines[i])
        if entry and key(entry[0]) == key(name):
            lines[i] = new_line
            found = True
    if found:
        return '\n'.join(lines)
    last = max([i for i in range(start + 1, end) if _entry(lines[i]) is not None] or
               [i for i in range(start + 1, end) if lines[i].strip()] or [start])
    lines.insert(last + 1, new_line)
    return '\n'.join(lines)


def set_value(vault, name, on, today=None):
    """設定ファイルの節へ書く。{'name', 'audit', 'written', 'path', 'backup'}。"""
    if not NAME_OK.fullmatch(name or ''):
        raise ValueError('スキル名が使えません（改行・「:」・括弧などは使えません）: %r' % name)
    with vault_tools.locked(vault):
        path = vault_names.settings_file(vault)
        existing = path is not None
        if path is None:
            path = Path(vault) / vault_names.SETTINGS_NAMES[0]
        if existing:
            text, newline, bom = vault_tools.read_doc(path, strict=True)
        else:
            text, newline, bom = '# 設定\n', '\n', False
        new = edit_text(text, name, on)
        if not new.endswith('\n'):
            new += '\n'
        backup = []
        written = new != text
        if written:
            if existing:
                backup = migrate.backup_files(vault, [path], today or date.today().isoformat())
            vault_tools.write_doc(path, new, newline, bom)
    return {'name': name, 'audit': on, 'written': written, 'path': path.name, 'backup': backup}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    one = sub.add_parser('classify', help='業務スキルかどうかを決める（JSON）')
    one.add_argument('name')
    one.add_argument('--skill-md')
    one.add_argument('--vault')
    two = sub.add_parser('set', help='設定ファイルの節に「する」「しない」を書く')
    two.add_argument('name')
    two.add_argument('value', choices=('on', 'off'))
    two.add_argument('--vault')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    if args.action == 'classify':
        print(json.dumps(dict(contract=CONTRACT, **classify(args.name, args.skill_md, args.vault)), ensure_ascii=False))
        return 0
    root = vault_or_none(args.vault)
    if root is None:
        sys.stderr.write('エラー: 記憶フォルダを決められません（設定の記憶フォルダがローカルのフォルダか確かめてください）\n')
        return 2
    try:
        result = set_value(root, args.name, args.value == 'on')
    except (ValueError, OSError) as error:
        sys.stderr.write('エラー: %s\n' % error)
        return 2
    print(json.dumps(dict(contract=CONTRACT, **result), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
