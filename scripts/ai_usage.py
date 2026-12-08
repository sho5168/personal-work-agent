"""週次のAI利用の図: 1週間にAIを使った時間を、予定表の形（左）と分類ごとの円グラフ（右）で、1枚のHTMLにする。

    python scripts/ai_usage.py --out ai-usage.html                 # 今日までの7日間
    python scripts/ai_usage.py --week 2026-11-25 --out x.html      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage.py --start 2026-11-23 --json           # その日からの7日間。要約を JSON で出す

- 元の記録は日記だけ（会話ログは読まない。会話ログの分は、夜の拾い直し（diary_backfill.py）が日記に写す）。
  日記の「ログ」節の「- HH:MM〜HH:MM（分類）話題 — 内容」の行を、1行1本の帯にする。終わりの時刻が無い古い形「- HH:MM 内容」は15分の帯、分類はキーワード。
- 数えるのは、仕事と学びだけ。「プライベート」（ランニング・睡眠・食事・家族など。内蔵の語に、設定の「- 除外: 語, 語」を足せる）に当たる行、
  定期実行の行（メールの確認・ブリーフィング・夜間の整理・自己改善・AI利用の図、または分類が「自動」）、
  分類が設定の「- 数えない: 分類名, …」にある行は数えない。古い形の行で分類できないものは、AIを使ったとは限らないので数えない。
- 行の（分類）が既知（既定・設定で足した分類）ならそれを使う。無い・未知なら、キーワードで決める（Python。毎回同じ答え）。
  設定ファイルの「## ログの分類（log-categories）」（旧い見出し「AI利用の分類」は新しい節が無いときだけ）の行（「- 経理: 請求書, 仕訳」）が先、次に既定。上から順に最初に合った分類になる。
- 図には、会話の中身を入れない。題は20字までに切る。ファイルは手元にだけ書く（外へは出さない）。
- 重なった時間は、先に始まったほうに数える（同じ分を2回数えない）。
- 標準ライブラリだけ。時刻は日記に書かれたとおり。
"""
import argparse
import html
import json
import math
import re
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import checked_storage
import ledger
import vault_format
import vault_names
import vault_settings
import vault_tools
import work_config
from ai_usage_categories import AUTOMATED, DEFAULT_ORDER, known_categories
from usage_categories import (DEFAULT_RULES, GAP_MINUTES, LABEL_LIMIT, MIN_BLOCK_MINUTES, OPEN_TURN_MINUTES,  # noqa: F401
                              OTHER, PRIVATE, PRIVATE_WORDS, SETTING_PRIVATE, SETTING_UNCOUNTED, SETTINGS_HEADING, _hit, classify,
                              clean_label, folder_name, is_private, load_settings, parse_options, parse_rules)

DIARY_BLOCK_MINUTES = 15    # 終わりの時刻が無い日記の行を何分の帯にするか
MIN_START_HOUR, MIN_END_HOUR = 8, 20
# 分類ごとの色。白文字を載せるので、ライト・ダークのどちらでも変えない濃い色。
FIXED_COLORS = {
    '開発': '#1f5fa8', '文章・資料': '#7a3b9a', '調べもの': '#0b7a6e', '予定・タスク': '#b4530a', '学習': '#2e7d32',
    OTHER: '#5f6b7a',
}
EXTRA_COLORS = ['#a3264d', '#00668f', '#8a6d00', '#5b3fa0', '#9c2f1b', '#2a6b3c', '#44546a', '#8f3b76']

WEEKDAYS = '月火水木金土日'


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


def md(day):
    return '%d月%d日' % (day.month, day.day)


# ---- 題・分類 ---------------------------------------------------------------------

# ---- 帯を作る ---------------------------------------------------------------------

# 定期実行の行の目印（この語を含む日記の行は、AIを使った時間に数えない）
AUTOMATED_PHRASES = ['AI利用の図', '自己改善の点検', 'メールの確認', '夜間の整理', 'ブリーフィングの配信']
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
            gone = ledger.superseded(ledger.read_atoms(root, names))
            for atom in ledger.unfolded(root, names, kind='log', since=start_day.isoformat()):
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


def color_map(names):
    colors, extra = {}, 0
    for name in names:
        if name in FIXED_COLORS:
            colors[name] = FIXED_COLORS[name]
        else:
            colors[name] = EXTRA_COLORS[extra % len(EXTRA_COLORS)]
            extra += 1
    return colors


def day_segments(blocks, day):
    """その日にかかる部分だけを切り出す。(開始の分, 終わりの分, 帯)。"""
    low, high = day_start(day), day_start(day + timedelta(days=1))
    out = []
    for block in blocks:
        start, end = max(block['start'], low), min(block['end'], high)
        if end > start:
            out.append(((start - low) / 60.0, (end - low) / 60.0, block))
    return out


def hour_range(blocks, days):
    low, high = MIN_START_HOUR * 60, MIN_END_HOUR * 60
    for day in days:
        for start, end, _ in day_segments(blocks, day):
            low, high = min(low, start), max(high, end)
    return int(low // 60), min(24, int(math.ceil(high / 60.0)))


# ---- 図 ---------------------------------------------------------------------------

def text_width(text, size):
    return sum(size * (1.0 if ord(c) > 0x2E7F else 0.58) for c in text)


def fit(text, width, size):
    """width に収まるように、末尾を … で切る。"""
    if text_width(text, size) <= width:
        return text
    while text and text_width(text + '…', size) > width:
        text = text[:-1]
    return text + '…' if text else ''


def esc(value):
    return html.escape(str(value), quote=True)


def _lanes(segments):
    """重なる帯を横に並べる位置 {番号: (レーン番号, 同時に重なる本数)} を決める。"""
    order = sorted(range(len(segments)), key=lambda i: (segments[i][0], segments[i][1]))
    placed, cluster, ends, cluster_end = {}, [], [], None

    def close():
        for member in cluster:
            placed[member] = (placed[member][0], len(ends))

    for index in order:
        start, end, _ = segments[index]
        if cluster and start >= cluster_end:
            close()
            cluster, ends, cluster_end = [], [], None
        lane = next((n for n, e in enumerate(ends) if e <= start), None)
        if lane is None:
            ends.append(end)
            lane = len(ends) - 1
        else:
            ends[lane] = end
        placed[index] = (lane, 0)
        cluster.append(index)
        cluster_end = end if cluster_end is None else max(cluster_end, end)
    close()
    return placed


def _arc_path(cx, cy, outer, inner, a0, a1):
    """ドーナツの1切れ（角度は上から時計回り、ラジアン）。全周のときは外円と内円の2つの輪にする。"""
    def point(radius, angle):
        return cx + radius * math.sin(angle), cy - radius * math.cos(angle)
    if a1 - a0 >= 2 * math.pi - 1e-6:
        return ('M %.2f %.2f a %.2f %.2f 0 1 0 %.2f 0 a %.2f %.2f 0 1 0 %.2f 0 Z '
                'M %.2f %.2f a %.2f %.2f 0 1 1 %.2f 0 a %.2f %.2f 0 1 1 %.2f 0 Z'
                % (cx - outer, cy, outer, outer, 2 * outer, outer, outer, -2 * outer,
                   cx - inner, cy, inner, inner, 2 * inner, inner, inner, -2 * inner))
    large = 1 if a1 - a0 > math.pi else 0
    x0, y0 = point(outer, a0)
    x1, y1 = point(outer, a1)
    x2, y2 = point(inner, a1)
    x3, y3 = point(inner, a0)
    return ('M %.2f %.2f A %.2f %.2f 0 %d 1 %.2f %.2f L %.2f %.2f A %.2f %.2f 0 %d 0 %.2f %.2f Z'
            % (x0, y0, outer, outer, large, x1, y1, x2, y2, inner, inner, large, x3, y3))


def build_svg(blocks, start_day, days=7):
    """帯の一覧から、予定表＋円グラフの1枚のSVG（文字列）を作る。外部のファイルは使わない。"""
    day_list = [start_day + timedelta(days=i) for i in range(days)]
    rows, total = totals(blocks)
    names = [n for n, _ in rows]
    for block in blocks:
        if block['category'] not in names:
            names.append(block['category'])
    colors = color_map(names)
    first_hour, last_hour = hour_range(blocks, day_list)

    axis_w, col_w, hour_h, top, left = 44, 86, 44, 52, 8
    grid_x = left + axis_w
    grid_w = col_w * days
    grid_h = (last_hour - first_hour) * hour_h
    panel_x = grid_x + grid_w + 40
    width = 1100
    cx, cy, outer, inner = panel_x + 190, top + 130, 112, 70
    legend_y = cy + outer + 34
    height = max(top + grid_h + 12, legend_y + 28 * max(1, len(rows)) + 8)

    def y_of(minute):
        return top + (minute / 60.0 - first_hour) * hour_h

    out = []
    title = 'AIを使った時間 %s〜%s' % (md(day_list[0]), md(day_list[-1]))
    out.append('<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="%s">' % (width, height, esc(title)))
    out.append('<title>%s</title>' % esc(title))
    # 時間の目盛りと罫線
    for hour in range(first_hour, last_hour + 1):
        y = top + (hour - first_hour) * hour_h
        out.append('<line class="grid" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (grid_x, y, grid_x + grid_w, y))
        out.append('<text class="axis" x="%d" y="%.1f" text-anchor="end">%d:00</text>' % (grid_x - 6, y + 4, hour))
    for index, day in enumerate(day_list):
        x = grid_x + index * col_w
        weekend = day.weekday() >= 5
        out.append('<g class="day" data-date="%s">' % day.isoformat())
        out.append('<line class="grid" x1="%d" y1="%d" x2="%d" y2="%.1f"/>' % (x, top - 40, x, top + grid_h))
        out.append('<text class="dayname%s" x="%.1f" y="%d" text-anchor="middle">%s</text>'
                   % (' weekend' if weekend else '', x + col_w / 2.0, top - 24, WEEKDAYS[day.weekday()]))
        out.append('<text class="daydate" x="%.1f" y="%d" text-anchor="middle">%d/%d</text>'
                   % (x + col_w / 2.0, top - 8, day.month, day.day))
        segments = day_segments(blocks, day)
        lanes = _lanes(segments)
        for number, (start, end, block) in enumerate(segments):
            lane, count = lanes[number]
            count = max(count, 1)
            bx = x + 2 + lane * (col_w - 4) / float(count)
            bw = (col_w - 4) / float(count) - 1
            by = y_of(start)
            bh = max(y_of(end) - by, 3.0)
            tip = '%s %s〜%s %s' % (block['label'], clock(block['start']), clock(block['end']), block['category'])
            clip = 'c%d-%d' % (index, number)
            out.append('<g class="block" data-cat="%s" data-source="%s"><title>%s</title>'
                       % (esc(block['category']), block['source'], esc(tip)))
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="%s" class="ev"/>'
                       % (bx, by, bw, bh, colors.get(block['category'], FIXED_COLORS[OTHER])))
            if bh >= 14 and bw >= 26:
                size = 11
                label = fit(block['label'], bw - 8, size)
                if label:
                    out.append('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>'
                               % (clip, bx, by, bw, bh))
                    out.append('<text class="evtext" clip-path="url(#%s)" x="%.1f" y="%.1f">%s</text>'
                               % (clip, bx + 4, by + (12 if bh >= 18 else 11), esc(label)))
                    if bh >= 34 and block['label'] != block['category']:
                        sub = fit(block['category'], bw - 8, 10)
                        out.append('<text class="evtext sub" clip-path="url(#%s)" x="%.1f" y="%.1f">%s</text>'
                                   % (clip, bx + 4, by + 25, esc(sub)))
            out.append('</g>')
        out.append('</g>')
    x_end = grid_x + grid_w
    out.append('<line class="grid" x1="%d" y1="%d" x2="%d" y2="%.1f"/>' % (x_end, top - 40, x_end, top + grid_h))

    # 円グラフ
    if rows:
        angle = 0.0
        for name, minutes in rows:
            sweep = 2 * math.pi * minutes / float(total)
            out.append('<path class="slice" data-cat="%s" fill="%s" fill-rule="evenodd" d="%s"><title>%s %s</title></path>'
                       % (esc(name), colors[name], _arc_path(cx, cy, outer, inner, angle, angle + sweep), esc(name),
                          duration_text(minutes)))
            angle += sweep
    else:
        out.append('<path class="slice empty" fill-rule="evenodd" d="%s"/>' % _arc_path(cx, cy, outer, inner, 0, 2 * math.pi))
    out.append('<text class="center-label" x="%d" y="%d" text-anchor="middle">合計</text>' % (cx, cy - 8))
    out.append('<text class="center-total" x="%d" y="%d" text-anchor="middle">%s</text>' % (cx, cy + 20, esc(duration_text(total))))
    # 凡例
    out.append('<g class="legend">')
    for index, (name, minutes) in enumerate(rows):
        y = legend_y + index * 28
        percent = 100.0 * minutes / total
        out.append('<rect x="%d" y="%d" width="14" height="14" rx="3" fill="%s"/>' % (panel_x, y - 12, colors[name]))
        out.append('<text class="legend-name" x="%d" y="%d">%s</text>' % (panel_x + 22, y, esc(name)))
        out.append('<text class="legend-value" x="%d" y="%d" text-anchor="end">%s　%d%%</text>'
                   % (width - 10, y, esc(duration_text(minutes)), int(round(percent))))
    if not rows:
        out.append('<text class="legend-name" x="%d" y="%d">この期間の記録はありません</text>' % (panel_x, legend_y))
    out.append('</g>')
    out.append('</svg>')
    return '\n'.join(out)


CSS = """
:root { --bg:#ffffff; --fg:#1a1a1a; --sub:#555b66; --line:#d5d9e0; --soft:#f2f4f8; --empty:#e3e6ec; }
:root { color-scheme: light dark; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#16181d; --fg:#e8e8e8; --sub:#a9b0bc; --line:#343a46; --soft:#1e222a; --empty:#2b303a; }
}
body { background:var(--bg); color:var(--fg); font-family:"Hiragino Sans","Noto Sans CJK JP","Yu Gothic",Meiryo,sans-serif;
  margin:0; padding:20px 16px 28px; }
main { max-width:1100px; margin:0 auto; }
h1 { font-size:1.35rem; margin:0 0 6px; }
p { margin:4px 0; line-height:1.6; }
.summary { font-size:1.02rem; }
.note { color:var(--sub); font-size:.9rem; }
.foot { color:var(--sub); font-size:.85rem; margin-top:12px; }
svg { display:block; max-width:100%; height:auto; margin-top:12px; }
svg text { fill:var(--fg); font-size:12px; }
svg .grid { stroke:var(--line); stroke-width:1; }
svg .axis { fill:var(--sub); font-size:11px; }
svg .dayname { font-size:13px; font-weight:600; }
svg .dayname.weekend { fill:var(--sub); }
svg .daydate { fill:var(--sub); font-size:11px; }
svg .ev { stroke:var(--bg); stroke-width:1; }
svg .evtext { fill:#ffffff; font-size:11px; }
svg .evtext.sub { font-size:10px; opacity:.85; }
svg .slice { stroke:var(--bg); stroke-width:2; }
svg .slice.empty { fill:var(--empty); }
svg .center-label { fill:var(--sub); font-size:13px; }
svg .center-total { font-size:22px; font-weight:700; }
svg .legend-name { font-size:15px; }
svg .legend-value { font-size:14px; fill:var(--sub); }
"""


def summary_text(rows, total):
    if not rows:
        return 'この期間のAIの利用の記録はありませんでした。'
    top, minutes = rows[0]
    return '合計 %s。いちばん多いのは「%s」（%s、%d%%）です。' % (duration_text(total), top, duration_text(minutes),
                                                    int(round(100.0 * minutes / total)))


def build_html(blocks, start_day, days=7, notes=None):
    """1つで完結したHTML（外部ファイルなし）。"""
    last = start_day + timedelta(days=days - 1)
    rows, total = totals(blocks)
    title = 'AIを使った時間 %s〜%s' % (md(start_day), md(last))
    parts = ['<!DOCTYPE html>', '<html lang="ja">', '<head>', '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>%s</title>' % esc(title), '<style>%s</style>' % CSS, '</head>', '<body>', '<main>',
             '<h1>%s</h1>' % esc(title), '<p class="summary">%s</p>' % esc(summary_text(rows, total))]
    for note in notes or []:
        parts.append('<p class="note">注記：%s</p>' % esc(note))
    parts.append(build_svg(blocks, start_day, days))
    parts.append('<p class="foot">このファイルはこのパソコンの中だけにあります。会話の中身は入れず、題は短く切ってあります。'
                 '重なった時間は、先に始まったほうに数えています。仕事と学びだけを数え、プライベートな活動は数えていません。</p>')
    parts.extend(['</main>', '</body>', '</html>', ''])
    return '\n'.join(parts)


# ---- 実行 -------------------------------------------------------------------------

def default_out(start_day, vault=None):
    name = 'ai-usage-%s.html' % start_day.isoformat()
    try:
        root = Path(vault) if vault else work_config.vault_path()
    except work_config.VaultNotConfigured:
        root = None
    if root is not None:
        configured = (work_config.load().get('paths') or {}).get('reports')
        folder = root / configured if isinstance(configured, str) and configured.strip() else root / 'reports'
        if folder.is_dir():
            return folder / name
    return Path.home() / '.work-agent' / 'reports' / name


def run(start_day, out=None, days=7, vault=None):
    blocks, notes, sources = collect(start_day, days, vault=vault)
    rows, total = totals(blocks)
    path = Path(out) if out else default_out(start_day, vault)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない（FormatTooNew は ValueError）
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_html(blocks, start_day, days, notes), encoding='utf-8')
    summary = {'start': start_day.isoformat(), 'end': (start_day + timedelta(days=days - 1)).isoformat(),
               'total_minutes': total, 'by_category': dict(rows), 'blocks': len(blocks),
               'sources': {'diary': sources['diary']}, 'notes': notes, 'out': str(path)}
    previous = path.parent / ('ai-usage-%s.json' % (start_day - timedelta(days=days)).isoformat())
    try:
        if previous.is_file():
            summary['previous_total_minutes'] = int(json.loads(previous.read_text(encoding='utf-8'))['total_minutes'])
        path.with_suffix('.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--week', help='この日を含む週（月曜〜日曜）。YYYY-MM-DD・today・yesterday')
    parser.add_argument('--start', help='この日からの7日間。YYYY-MM-DD・today・yesterday（--week と同時には使えない）')
    parser.add_argument('--out', help='書き出すHTMLのパス（省略時は記憶フォルダの reports/、無ければ ~/.work-agent/reports/）')
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    parser.add_argument('--json', action='store_true', help='結果を JSON で出す（省略すると短い文）')
    args = parser.parse_args(argv)
    if args.week and args.start:
        sys.stderr.write('--week と --start は同時に使えません\n')
        return 2
    try:
        if args.week:
            start = week_start(parse_day(args.week))
        elif args.start:
            start = parse_day(args.start)
        else:
            start = date.today() - timedelta(days=6)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD・today・yesterday で指定してください\n')
        return 2
    try:
        summary = run(start, args.out, vault=args.vault)
    except vault_format.FormatTooNew as error:
        sys.stderr.write(str(error) + '\n')
        return 1
    except OSError as error:
        sys.stderr.write('HTML を書けませんでした: %s\n' % error)
        return 1
    if args.json:
        sys.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    else:
        rows = ' / '.join('%s %s' % (n, duration_text(m)) for n, m in summary['by_category'].items())
        sys.stdout.write('合計 %s（%s）\n書き出し先: %s\n' % (duration_text(summary['total_minutes']), rows or '記録なし', summary['out']))
        for note in summary['notes']:
            sys.stdout.write('注記: %s\n' % note)
    return 0


if __name__ == '__main__':
    sys.exit(main())
