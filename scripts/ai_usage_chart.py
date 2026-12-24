"""週の活動レポートを描く（描くだけ。数えない）。帯の一覧（素のデータ）から、予定表＋円グラフの SVG と、1枚完結の HTML を作る。

- 入力は ai_usage_count.py が返す帯の一覧 [{'start', 'end', 'category', 'label', 'source', …}]。日記は読まない・ファイルも書かない。
- 図には、会話の中身を入れない。外部のファイルは使わない。標準ライブラリだけ。
"""
import html
import math
from datetime import timedelta

from ai_usage_count import clock, day_start, duration_text, totals
from usage_categories import OTHER

MIN_START_HOUR, MIN_END_HOUR = 8, 20
# 分類ごとの色。白文字を載せるので、ライト・ダークのどちらでも変えない濃い色。
FIXED_COLORS = {
    '開発': '#1f5fa8', '文章・資料': '#7a3b9a', '調べもの': '#0b7a6e', '予定・タスク': '#b4530a', '学習': '#2e7d32',
    OTHER: '#5f6b7a',
}
EXTRA_COLORS = ['#a3264d', '#00668f', '#8a6d00', '#5b3fa0', '#9c2f1b', '#2a6b3c', '#44546a', '#8f3b76']

WEEKDAYS = '月火水木金土日'


def md(day):
    return '%d月%d日' % (day.month, day.day)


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

    # 円グラフと凡例
    _pie_and_legend(out, rows, total, colors, panel_x, cx, cy, outer, inner, legend_y, width)
    out.append('</svg>')
    return '\n'.join(out)


# ---- 円グラフと凡例 --------------------------------------------------------------

def _pie_and_legend(out, rows, total, colors, panel_x, cx, cy, outer, inner, legend_y, width):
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


FOOT = ('<p class="foot">このファイルはこのパソコンの中だけにあります。会話の中身は入れず、題は短く切ってあります。'
        '重なった時間は、先に始まったほうに数えています。仕事と学びだけを数え、プライベートな活動は数えていません。</p>')


def _wrap_html(title, rows, total, svg, notes):
    """1つで完結したHTML（外部ファイルなし）。"""
    parts = ['<!DOCTYPE html>', '<html lang="ja">', '<head>', '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>%s</title>' % esc(title), '<style>%s</style>' % CSS, '</head>', '<body>', '<main>',
             '<h1>%s</h1>' % esc(title), '<p class="summary">%s</p>' % esc(summary_text(rows, total))]
    for note in notes or []:
        parts.append('<p class="note">注記：%s</p>' % esc(note))
    parts.append(svg)
    parts.append(FOOT)
    parts.extend(['</main>', '</body>', '</html>', ''])
    return '\n'.join(parts)


def build_html(blocks, start_day, days=7, notes=None):
    """1つで完結したHTML（外部ファイルなし）。"""
    last = start_day + timedelta(days=days - 1)
    rows, total = totals(blocks)
    return _wrap_html('週次活動レポート %s〜%s' % (md(start_day), md(last)), rows, total, build_svg(blocks, start_day, days), notes)
