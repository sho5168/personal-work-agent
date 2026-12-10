"""教訓カードの索引: 試験の記録フォルダにある lesson.md を一覧にする。読み取り専用。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/lesson_index.py                  # 平易な日本語の一覧（新しい順）
    python -X utf8 scripts/lesson_index.py --json
    python -X utf8 scripts/lesson_index.py --vault <記憶フォルダ>

教訓カード（Agent自己改善が、改善の1回が終わるたびに `archive/skill-tests/<YYYY-MM-DD>-<スキル名>/lesson.md` へ書く）:
    場面：<どんな形の場面に当てはまるか。この件の固有の事実は書かない>
    やること：<どのスキル・規則をどう直すか。部品の名前を書く>
    根拠：<どの観察された差に基づくか>
    確からしさ：高／中／低（理由）
    その後：<効いた／変わらない／…>（YYYY-MM-DD）    ← 任意。効果の判定のあとに足す
または、再利用できる具体的な差が無いときは、1行だけ `教訓なし`。

数えて並べるのはここ（Python）、カードの中身の判断と使い方は呼び出し側（Agent自己改善）。
"""
import argparse
import json
import re
import sys
from pathlib import Path

import vault_names
import vault_tools

FIELDS = ('場面', 'やること', '根拠', '確からしさ', 'その後')
NO_LESSON = '教訓なし'
FOLDER = re.compile(r'^(\d{4}-\d{2}-\d{2})-(.+)$')
LINE = re.compile(r'^\s*(?:[-*]\s*)?(場面|やること|根拠|確からしさ|その後)\s*[:：]\s*(.*)$')


def parse_card(text):
    """({項目: 値} または None, 教訓なしか)。読めない行は無視する。"""
    body = [l.strip() for l in (text or '').splitlines() if l.strip()]
    if body and all(l.rstrip('。') == NO_LESSON for l in body):
        return None, True
    fields = {}
    for line in body:
        found = LINE.match(line)
        if found:
            fields[found.group(1)] = found.group(2).strip()
    return fields, False


def build(root, archive_name='archive'):
    base = Path(root) / archive_name / 'skill-tests'
    cards, none_count = [], 0
    try:
        folders = sorted((p for p in base.iterdir() if p.is_dir() and not p.is_symlink()), key=lambda p: p.name, reverse=True)
    except OSError:
        folders = []
    for folder in folders:
        found = FOLDER.match(folder.name)
        path = folder / 'lesson.md'
        if not found or path.is_symlink() or not path.is_file():
            continue
        try:
            fields, nothing = parse_card(vault_tools.read_doc(path)[0])
        except OSError:
            continue
        if nothing:
            none_count += 1
            continue
        if not fields or not fields.get('場面') or not fields.get('やること'):
            continue
        cards.append({'date': found.group(1), 'skill': found.group(2), 'folder': folder.name,
                      'cue': fields['場面'], 'lesson': fields['やること'], 'evidence': fields.get('根拠', ''),
                      'confidence': fields.get('確からしさ', ''), 'after': fields.get('その後', '')})
    return {'cards': cards, 'no_lesson': none_count}


def render(report):
    cards = report['cards']
    if not cards:
        return '教訓カードはまだありません。'
    lines = ['教訓カード %d件（新しい順）' % len(cards)]
    for c in cards:
        tail = '／確からしさ：%s' % c['confidence'] if c['confidence'] else ''
        if c['after']:
            tail += '／その後：%s' % c['after']
        lines.append('- %s %s — 場面：%s／やること：%s%s' % (c['date'], c['skill'], c['cue'], c['lesson'], tail))
    if report['no_lesson']:
        lines.append('（教訓なし %d件は省略）' % report['no_lesson'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    parser.add_argument('--json', action='store_true', help='JSON で出す')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    root, reason = vault_tools.resolve_vault(args.vault)
    if root is None:
        print(json.dumps(dict(**vault_tools.fail(reason)), ensure_ascii=False) if args.json else '教訓カードを読めません: ' + reason)
        return 1
    report = build(root, vault_names.load(root).get('archive') or 'archive')
    print(json.dumps(dict(ok=True, **report), ensure_ascii=False, indent=2) if args.json else render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
