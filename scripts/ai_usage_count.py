"""週のAI利用を日記から数える（数えるだけ。図は作らない）。結果は素のデータ（帯の一覧・分類ごとの分）で返す。

    python scripts/ai_usage_count.py --json                        # 今日までの7日間を JSON で出す
    python scripts/ai_usage_count.py --week 2026-11-25 --json      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage_count.py --week last --json            # 先週（今日を含む週の、ひとつ前の月曜〜日曜）
    python scripts/ai_usage_count.py --start 2026-11-23            # その日からの7日間。短い文で出す
    python scripts/ai_usage_count.py --month last --json           # 先月（this・last・YYYY-MM）の1か月ぶん

- 元の記録は日記だけ（会話ログは読まない）。「ログ」節の「- HH:MM〜HH:MM（分類）話題 — 内容」の行を、1行1本の帯にする。
- 数えるのは、仕事と学びだけ。プライベート・定期実行・設定の「数えない」分類の行は数えない。分類は決まった規則（AIの推測にしない）。
- 重なった時間は、先に始まったほうに数える。図（SVG・HTML）は ai_usage_chart.py、2つをつなぐ入口は ai_usage.py。
- 何も書かない（読み取り専用）。標準ライブラリだけ。
"""
import argparse
import calendar
import json
import re
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import ledger
import vault_names
import vault_settings
import vault_tools
import work_config
from usage_categories import (DEFAULT_RULES, OTHER, PRIVATE, classify, clean_label, is_private, load_settings)  # noqa: F401

DIARY_BLOCK_MINUTES = 15    # 終わりの時刻が無い日記の行を何分の帯にするか

# 並べる順・定期実行の行の分類（自動）・日記の行の（分類）として認める名前（キーワードと設定の節の読み取りは usage_categories）
DEFAULT_ORDER = [name for name, _ in DEFAULT_RULES] + [OTHER]
AUTOMATED = '自動'          # 定期実行の行につける分類（数えない）


def known_categories(user_rules=None, uncounted=None):
    """日記の行の（分類）として認める名前。既定・利用者の分類・数えない分類・プライベート・自動。"""
    names = set(DEFAULT_ORDER) | {PRIVATE, AUTOMATED}
    names.update(name for name, _ in (user_rules or []))
    names.update(uncounted or [])
    return names


# ---- 日付・時間 -------------------------------------------------------------------

def parse_day(text):
    text = (text or '').strip().lower()
    if text == 'today':
        return date.today()
    if text == 'yesterday':
        return date.today() - timedelta(days=1)
    return date.fromisoformat(text)


def week_start(day):
    """その日を含む週の月曜。"""
    return day - timedelta(days=day.weekday())


def day_start(day):
    return datetime.combine(day, time.min).timestamp()


def clock(seconds):
    return datetime.fromtimestamp(seconds).strftime('%H:%M')


def duration_text(minutes):
    minutes = int(round(minutes))
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return '%d時間%d分' % (hours, rest)
    if hours:
        return '%d時間' % hours
    return '%d分' % rest


# ---- 帯を作る ---------------------------------------------------------------------

# 定期実行の行の目印（この語を含む日記の行は、AIを使った時間に数えない）
# 新しい名前（0.29.0 以降）と旧い名前を両方残す: 旧い名前で書かれた日記の行も、これからも数えない行として読む
AUTOMATED_PHRASES = ['週次活動レポート', '月次活動レポート', 'Agent自己改善', 'エージェント自己改善', '記憶整理',
                     'AI利用の図', '自己改善の点検', 'メールの確認', '夜間の整理', 'ブリーフィングの配信']
DIARY_LINE = re.compile(
    r'^\s*[-*]\s+(\d{1,2}):(\d{2})(?:\s*[〜~～]\s*(\d{1,2}):(\d{2})\s*（([^）\n]*)）)?\s*(.*)$')
TAG = re.compile(r'^\[(不満|訂正)\]\s*')


def diary_lines(text, extra=()):
    """日記の本文から「ログ」節の行を読み、[{'start': 分, 'end': 分 or None, 'category': 分類 or '', 'tag': 印, 'body': 内容}, …]。
    形は「- HH:MM〜HH:MM（分類）[不満|訂正] 話題 — 内容」。古い形「- HH:MM 内容」は end・category が空。時刻のおかしい行は読み飛ばす。
    extra は、日記へまだ合流していない台帳のログの行（台帳モード）。"""
    found = []
    for line in list(vault_tools.log_lines(text or '')) + list(extra):
        match = DIARY_LINE.match(line)
        if not match:
            continue
        start = int(match.group(1)) * 60 + int(match.group(2))
        if int(match.group(1)) >= 24 or int(match.group(2)) >= 60:
            continue
        end = None
        if match.group(3) is not None:
            hour, minute = int(match.group(3)), int(match.group(4))
            if hour < 24 and minute < 60:
                end = hour * 60 + minute
        body = re.sub(r'（拾い直し:[^）]*）', '', match.group(6)).strip()
        tag = TAG.match(body)
        if tag:
            body = body[tag.end():].strip()
        if not body:
            continue
        found.append({'start': start, 'end': end if end is not None and end > start else None,
                      'category': (match.group(5) or '').strip() if match.group(3) is not None else '', 'tag': tag.group(1) if tag else '',
                      'body': body})
    return found


def is_automated(entry):
    """定期実行の行か（分類が「自動」、または手順書の記録の言い回しを含む）。"""
    return entry['category'] == AUTOMATED or any(p in entry['body'] for p in AUTOMATED_PHRASES)


def build_diary_blocks(day, entries, user_rules=None, private_words=None, known=None):
    """1日分の日記の行から帯を作る。定期実行の行・プライベートの行は作らない。
    古い形の行は15分の帯で、分類できなければ作らない。新しい形の行は、既知の（分類）をそのまま使う。"""
    base = day_start(day)
    known = known if known is not None else known_categories(user_rules)
    blocks = []
    for entry in sorted(entries, key=lambda e: e['start']):
        if is_automated(entry) or is_private([entry['body']], private_words):
            continue
        end_minute = entry['end'] if entry['end'] is not None else entry['start'] + DIARY_BLOCK_MINUTES
        if entry['category'] in known:
            category = entry['category']
        else:
            category = classify([entry['body']], user_rules)
            if category == OTHER and entry['end'] is None:  # 古い形で分類できない行は、AIを使ったとは限らない
                continue
        title = entry['body'].split(' — ')[0].split('—')[0]
        blocks.append({'start': base + entry['start'] * 60, 'end': base + end_minute * 60, 'category': category,
                       'label': clean_label(title) or category, 'source': 'diary', 'thread_id': '',
                       'open_ended': entry['end'] is None})
    return blocks


def counts(block, uncounted=()):
    """AIを仕事か学びに使った帯として数えるか。プライベート・自動・「数えない」の分類は数えない。"""
    category = block['category']
    return not (category in (PRIVATE, AUTOMATED) or category in uncounted)


def collect(start_day, days=7, vault=None, user_rules=None, private_words=None, uncounted=None):
    """期間の日記から帯と注記を集める（会話ログは読まない）。戻り値は (blocks, notes, sources)。"""
    notes = []
    root = None
    try:
        root = Path(vault) if vault else work_config.vault_path()
    except work_config.VaultNotConfigured:
        notes.append('記憶フォルダをローカルで読めないので、日記を読めていません')
    private_words, uncounted = list(private_words or []), list(uncounted or [])
    if user_rules is None:
        user_rules, more_private, more_uncounted, found = load_settings(root)
        private_words += more_private
        uncounted += more_uncounted
        notes.extend(found)
    known = known_categories(user_rules, uncounted)
    blocks = []
    if root is not None:
        names = vault_names.load(root)
        diary_dir = root / names['diary']
        waiting = {}   # 台帳モード: 日記へまだ合流していないログの行（日付ごと）
        if ledger.enabled(root, names):
            every = ledger.read_atoms(root, names)
            gone = ledger.superseded(every)
            for atom in ledger.unfolded(root, names, kind='log', since=start_day.isoformat(), atoms=every):
                if atom['id'] not in gone:
                    waiting.setdefault(atom['date'], []).append(ledger.view_line(atom))
        for offset in range(days):
            day = start_day + timedelta(days=offset)
            path = diary_dir / (day.isoformat() + '.md')
            try:
                text = path.read_text(encoding='utf-8-sig', errors='replace') if path.is_file() else ''
            except OSError:
                notes.append('日記を読めない日があります（%s）' % day.isoformat())
                continue
            blocks.extend(build_diary_blocks(day, diary_lines(text, waiting.get(day.isoformat(), ())), user_rules, private_words, known))
    blocks = [b for b in blocks if counts(b, uncounted)]
    banned = vault_settings.load(root)['banned'] if root is not None else []
    if banned:      # 禁止語は、書き出す HTML の題（帯の名前・ツールチップ）にも出さない
        for b in blocks:
            b['label'] = vault_settings.mask(b['label'], banned)
    blocks.sort(key=lambda b: (b['start'], b['end']))
    open_ended = len([b for b in blocks if b['open_ended']])
    if open_ended:
        notes.append('終わりの時刻が無い日記の行が%d件あります（%d分で数えました）' % (open_ended, DIARY_BLOCK_MINUTES))
    return blocks, notes, {'diary': len(blocks)}


# ---- 集計 -------------------------------------------------------------------------

def totals(blocks):
    """分類ごとの分。重なった時間は、先に始まった帯に数える。戻り値は (順に並べた [(分類, 分)], 合計の分)。"""
    seconds = {}
    covered = None
    for block in sorted(blocks, key=lambda b: (b['start'], b['end'])):
        begin = block['start'] if covered is None else max(block['start'], covered)
        if block['end'] > begin:
            seconds[block['category']] = seconds.get(block['category'], 0) + (block['end'] - begin)
        covered = block['end'] if covered is None else max(covered, block['end'])
    ordered = sorted(seconds.items(), key=lambda kv: (-kv[1], kv[0]))
    rows = [(name, int(round(sec / 60.0))) for name, sec in ordered]
    rows = [(n, m) for n, m in rows if m > 0]
    return rows, sum(m for _, m in rows)



# ---- 結果のまとめ・実行 -----------------------------------------------------------

def summarize(start_day, days, blocks, notes, sources):
    """帯の一覧から、素のデータの要約（日付・合計の分・分類ごとの分・帯の数・出どころ・注記）を作る。"""
    rows, total = totals(blocks)
    return {'start': start_day.isoformat(), 'end': (start_day + timedelta(days=days - 1)).isoformat(),
            'total_minutes': total, 'by_category': dict(rows), 'blocks': len(blocks),
            'sources': {'diary': sources['diary']}, 'notes': notes}


def start_from_args(week, start):
    """--week / --start の指定から、始まりの日を決める。どちらも無ければ今日までの7日間。日付がおかしければ ValueError。
    --week last は、今日を含む週のひとつ前の週（月曜〜日曜）。追いつき実行が火曜以降になっても、先週を指す。"""
    if week and week.strip().lower() == 'last':
        return week_start(date.today()) - timedelta(days=7)
    if week:
        return week_start(parse_day(week))
    if start:
        return parse_day(start)
    return date.today() - timedelta(days=6)


MONTH_FORMAT = re.compile(r'^(\d{4})-(\d{2})$')


def parse_month(text, today=None):
    """this・last・YYYY-MM から、その月の1日を返す。おかしければ ValueError。"""
    text = (text or '').strip().lower()
    today = today or date.today()
    if text == 'this':
        return today.replace(day=1)
    if text == 'last':
        return (today.replace(day=1) - timedelta(days=1)).replace(day=1)
    match = MONTH_FORMAT.match(text)
    if not match:
        raise ValueError(text)
    return date(int(match.group(1)), int(match.group(2)), 1)   # 月が1〜12でなければ ValueError


def month_days(first):
    """その月の日数。"""
    return calendar.monthrange(first.year, first.month)[1]


def last_weekday_of_month(day):
    """その日の月の、最後の平日（月〜金）。"""
    last = day.replace(day=month_days(day))
    while last.weekday() >= 5:
        last -= timedelta(days=1)
    return last


def is_last_weekday(day):
    """その日が、その月の最後の平日（月〜金）か。"""
    return day == last_weekday_of_month(day)


def first_weekday_of_month(day):
    """その日の月の、最初の平日（月〜金）。"""
    first = day.replace(day=1)
    while first.weekday() >= 5:
        first += timedelta(days=1)
    return first


def is_first_weekday(day):
    """その日が、その月の最初の平日（月〜金）か。"""
    return day == first_weekday_of_month(day)


SKIP_REASON = '今月の最後の平日ではありません'
SKIP_REASON_FIRST = '今月の最初の平日ではありません'
SKIP_REASON_HAVE = '先月ぶんの月次レポートはもう作ってあります'
SKIP_REASON_HAVE_WEEK = '先週ぶんの週次レポートはもう作ってあります'


def skipped_summary(contract, reason=None):
    return {'contract': contract, 'skipped': True, 'reason': reason or SKIP_REASON}


def period_from_args(week, start, month, today=None):
    """期間の指定から (始まりの日, 日数) を決める。--month は暦の1か月、無ければ7日間。日付がおかしければ ValueError。"""
    if month:
        first = parse_month(month, today)
        return first, month_days(first)
    return start_from_args(week, start), 7


def add_period_arguments(parser):
    """期間の引数（--week・--start・--month・--if-last-weekday・--if-first-weekday・--if-missing・--vault）を足す。ai_usage.py と共有。"""
    parser.add_argument('--week', help='この日を含む週（月曜〜日曜）。YYYY-MM-DD・today・yesterday。last は先週（今日を含む週のひとつ前）')
    parser.add_argument('--start', help='この日からの7日間。YYYY-MM-DD・today・yesterday（--week と同時には使えない）')
    parser.add_argument('--month', help='暦の1か月ぶん。YYYY-MM・this・last（--week・--start と同時には使えない）')
    parser.add_argument('--if-last-weekday', action='store_true', dest='if_last_weekday',
                        help='今日が今月の最後の平日（月〜金）でなければ、何もせず終わる（--month を省くと this）')
    parser.add_argument('--if-first-weekday', action='store_true', dest='if_first_weekday',
                        help='今日が今月の最初の平日（月〜金）でなければ、何もせず終わる（--month を省くと last。先月ぶんを月初に作る定期実行のため）')
    parser.add_argument('--if-missing', action='store_true', dest='if_missing',
                        help='書き出し先のレポート（HTML）がもうあれば、何もせず終わる（--week・--start が無ければ月次で、--month を省くと last。月初の最初の平日が祝日・不在でも、次の平日に作れる。--week last と使えば週次。ai_usage.py だけの番人で、ai_usage_count.py は月を last にするだけ）')
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')


def resolve_period(args, contract):
    """add_period_arguments の引数から、期間 (開始日, 日数) を決める。ai_usage.py と共有。
    戻り値は (開始日, 日数, 終了コード)。終了コードが None でなければ、そこで終わる（2: 引数の誤り、0: 今日は対象外で何もしない）。"""
    if args.month is None and args.if_last_weekday:
        args.month = 'this'
    if args.month is None and (args.if_first_weekday or (args.if_missing and not (args.week or args.start))):
        args.month = 'last'
    if (args.week and args.start) or (args.month and (args.week or args.start)):
        sys.stderr.write('--week・--start・--month は同時に使えません\n')
        return None, None, 2
    try:
        start, days = period_from_args(args.week, args.start, args.month)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD・today・yesterday、月は YYYY-MM・this・last で指定してください\n')
        return None, None, 2
    for wanted, check, reason in ((args.if_last_weekday, is_last_weekday, SKIP_REASON), (args.if_first_weekday, is_first_weekday, SKIP_REASON_FIRST)):
        if wanted and not check(date.today()):
            if args.json:
                sys.stdout.write(json.dumps(skipped_summary(contract, reason), ensure_ascii=False, indent=2) + '\n')
            else:
                sys.stdout.write(reason + '\n')
            return start, days, 0
    return start, days, None


CONTRACT = 'ai_usage_count/1'   # --json の名札（docs/contracts.md）


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_period_arguments(parser)
    parser.add_argument('--json', action='store_true', help='結果を JSON で出す（省略すると短い文）')
    args = parser.parse_args(argv)
    start, days, code = resolve_period(args, CONTRACT)
    if code is not None:
        return code
    blocks, notes, sources = collect(start, days, vault=args.vault)
    summary = summarize(start, days, blocks, notes, sources)
    if args.month:
        summary['month'] = start.strftime('%Y-%m')
    if args.json:
        sys.stdout.write(json.dumps(dict(contract=CONTRACT, **summary), ensure_ascii=False, indent=2) + '\n')
    else:
        rows = ' / '.join('%s %s' % (n, duration_text(m)) for n, m in summary['by_category'].items())
        sys.stdout.write('合計 %s（%s）\n' % (duration_text(summary['total_minutes']), rows or '記録なし'))
        for note in summary['notes']:
            sys.stdout.write('注記: %s\n' % note)
    return 0


if __name__ == '__main__':
    sys.exit(main())
