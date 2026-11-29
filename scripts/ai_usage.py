"""週次のAI利用の図: 1週間にAIを使った時間を、予定表の形（左）と分類ごとの円グラフ（右）で、1枚のHTMLにする。

    python scripts/ai_usage.py --out ai-usage.html                 # 今日までの7日間
    python scripts/ai_usage.py --week 2026-11-25 --out x.html      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage.py --start 2026-11-23 --json           # その日からの7日間。要約を JSON で出す

- 元の記録は2つ。(1) 会話ログ（scripts/work_host.py の activity_turns。読めるのは claude-code だけ）。同じ会話の応答回を、
  すき間が15分未満ならひとつの帯にまとめる。(2) 日記の「ログ」節の「- HH:MM 内容」の行（1行を15分の帯にする）。
  会話ログの帯の中にある日記の行は、二重に数えないので除く。会話ログを読めないときは日記だけで描き、注記を出す。
- 数えるのは、仕事と学びだけ。どの帯も先に分類し、「プライベート」（ランニング・睡眠・食事・家族など。内蔵の語に、設定の「- 除外: 語, 語」を足せる）に
  当たる帯は、会話ログでも日記でも数えない。日記の行は、仕事・学びの分類に当たったものだけ数える（分類できない日記の行は、AIを使ったとは限らないので数えない）。
  会話ログの帯は、分類できなくても「その他」として数える。設定の「- 数えない: 分類名, …」で、足した分類を数えないこともできる。
- 分類は、キーワードで決める（Python。毎回同じ答え）。設定ファイルの「## AI利用の分類（ai-usage）」の行（「- 投資: 株, 銘柄」）が先、
  次に下の既定。上から順に最初に合った分類になる。
- 図には、会話の中身を入れない。題は20字までに切る。ファイルは手元にだけ書く（外へは出さない）。
- 重なった時間は、先に始まったほうに数える（同じ分を2回数えない）。
- 標準ライブラリだけ。時刻はその PC のローカル時間。
"""
import argparse
import html
import json
import math
import re
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import diary_backfill
import vault_names
import work_config
import work_host

GAP_MINUTES = 15            # 同じ会話で、これ未満のすき間なら同じ帯にする
MIN_BLOCK_MINUTES = 5       # 帯の最短
OPEN_TURN_MINUTES = 5       # 終わりの時刻が無い応答回の長さ
DIARY_BLOCK_MINUTES = 15    # 日記の1行を何分の帯にするか
DIARY_TOLERANCE_MINUTES = 5  # 会話の帯の前後これだけの間にある日記の行は、同じ作業とみなす
LABEL_LIMIT = 20            # 題の最大の長さ
MIN_START_HOUR, MIN_END_HOUR = 8, 20
SETTINGS_HEADING = 'AI利用の分類'
OTHER = 'その他'

# 既定の分類（上から順。最初に合ったもの）。英字だけの語は単語の切れ目で照合する。
DEFAULT_RULES = [
    ('予定・タスク', ['予定', 'スケジュール', 'カレンダー', 'タスク', 'やること', 'todo', 'リマインド', '日程', 'ブリーフィング',
                  'メール', 'schedule', 'calendar', 'task', 'inbox']),
    ('開発', ['コード', 'バグ', '実装', 'テスト', 'スクリプト', 'プログラム', 'エラー', '関数', 'デプロイ', 'リファクタ', 'ビルド',
            'python', 'git', 'github', 'commit', 'pr', 'pull request', 'bug', 'fix', 'refactor', 'build', 'deploy', 'test',
            'api', 'npm', 'sql', 'script', 'code', 'error', 'repo']),
    ('文章・資料', ['文章', '資料', '議事録', '要約', '下書き', '添削', '翻訳', 'スライド', 'メモ', '企画書', '報告書', '提案書', '清書',
                'draft', 'summary', 'summarize', 'slide', 'document', 'proposal', 'report', 'translate', 'memo']),
    ('調べもの', ['調べ', '調査', '比較', 'ニュース', '検索', 'とは', '違い', 'おすすめ', '教えて', 'research', 'search', 'compare',
              'news', 'what is']),
    ('学習', ['勉強', '学習', '試験', '資格', '問題', '演習', '復習', '講座', '読書', 'study', 'exam', 'quiz', 'learn', 'course']),
]
PRIVATE = 'プライベート'
# 数えない活動の内蔵の語（英字だけの語は単語の切れ目で照合する。run のような他の意味で使う語は入れない）。
PRIVATE_WORDS = ['ランニング', 'ジョギング', '散歩', '睡眠', '就寝', '起床', '食事', '夕食', '昼食', '朝食', '風呂', '買い物', '家族', '趣味',
                 '映画', 'ゲーム', '筋トレ', 'ジム', '体重', '通院', '病院', '旅行', 'デート', '飲み会',
                 'running', 'jogging', 'sleep', 'gym']
SETTING_PRIVATE = ('除外', 'プライベート')
SETTING_UNCOUNTED = ('数えない',)
DEFAULT_ORDER = [name for name, _ in DEFAULT_RULES] + [OTHER]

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

def clean_label(text, limit=LABEL_LIMIT):
    """図に出す短い題。タグ・改行を除き、limit 字までに切る（会話の中身は出さない）。"""
    text = re.sub(r'<[^>]*>', ' ', text or '')
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= limit else text[:limit - 1] + '…'


def parse_rules(settings_text):
    """設定ファイルの「## AI利用の分類（ai-usage）」の節から、[(分類, [キーワード, …]), …] を読む。「（例」の行は無視。"""
    rules, inside = [], False
    for line in (settings_text or '').splitlines():
        if line.startswith('## '):
            inside = line[3:].strip().startswith(SETTINGS_HEADING)
            continue
        if not inside:
            continue
        match = re.match(r'^\s*[-*]\s+(.+)$', line)
        if not match or '（例' in line or '(例' in line:
            continue
        body = match.group(1).strip()
        parts = re.split(r'[:：]', body, maxsplit=1)
        if len(parts) != 2:
            continue
        name = parts[0].strip()
        words = [w.strip().lower() for w in re.split(r'[,、，]', parts[1]) if w.strip()]
        if name in SETTING_PRIVATE or name in SETTING_UNCOUNTED:
            continue
        if name and words:
            rules.append((name, words))
    return rules


def parse_options(settings_text):
    """同じ節から、(足すプライベートの語, 数えない分類名) を読む。「- 除外: 語, 語」「- 数えない: 分類名, 分類名」。「（例」の行は無視。"""
    private, uncounted, inside = [], [], False
    for line in (settings_text or '').splitlines():
        if line.startswith('## '):
            inside = line[3:].strip().startswith(SETTINGS_HEADING)
            continue
        match = re.match(r'^\s*[-*]\s+(.+)$', line)
        if not inside or not match or '（例' in line or '(例' in line:
            continue
        parts = re.split(r'[:：]', match.group(1).strip(), maxsplit=1)
        if len(parts) != 2:
            continue
        words = [w.strip() for w in re.split(r'[,、，]', parts[1]) if w.strip()]
        if parts[0].strip() in SETTING_PRIVATE:
            private.extend(w.lower() for w in words)
        elif parts[0].strip() in SETTING_UNCOUNTED:
            uncounted.extend(words)
    return private, uncounted


def is_private(texts, extra_words=None):
    """手がかりのどれかが、プライベートの語に当たるか。"""
    words = PRIVATE_WORDS + list(extra_words or [])
    for text in texts:
        low = (text or '').lower()
        if low.strip() and any(_hit(w, low) for w in words):
            return True
    return False


def _hit(word, text):
    if re.fullmatch(r'[a-z0-9 .\-_]+', word):
        return re.search(r'(?<![a-z0-9])' + re.escape(word) + r'(?![a-z0-9])', text) is not None
    return word in text


def classify(texts, user_rules=None):
    """texts は優先順の文字列のリスト（先頭ほど強い手がかり。題・作業フォルダ名 → 依頼文）。
    手がかりごとに、利用者の規則 → 既定の規則の順で最初に合った分類を返す。どれも合わなければ「その他」。"""
    rules = list(user_rules or []) + DEFAULT_RULES
    for text in texts:
        low = (text or '').lower()
        if not low.strip():
            continue
        for name, words in rules:
            if any(_hit(w, low) for w in words):
                return name
    return OTHER


def folder_name(cwd):
    return Path(cwd.replace('\\', '/')).name if isinstance(cwd, str) and cwd else ''


# ---- 帯を作る ---------------------------------------------------------------------

def build_log_blocks(turns, since, until, user_rules=None, private_words=None):
    """応答回（work_host.activity_turns の形）から、会話ごとに帯を作る。"""
    groups = {}
    for turn in turns:
        groups.setdefault(turn['thread_id'], []).append(turn)
    blocks = []
    for thread_id, items in groups.items():
        items.sort(key=lambda t: t['started_at'])
        runs = []
        for turn in items:
            end = turn.get('completed_at') or turn['started_at'] + OPEN_TURN_MINUTES * 60
            end = max(end, turn['started_at'])
            if runs and turn['started_at'] - runs[-1]['end'] < GAP_MINUTES * 60:
                runs[-1]['end'] = max(runs[-1]['end'], end)
                runs[-1]['turns'].append(turn)
            else:
                runs.append({'start': turn['started_at'], 'end': end, 'turns': [turn]})
        for run in runs:
            end = max(run['end'], run['start'] + MIN_BLOCK_MINUTES * 60)
            start = max(run['start'], since)
            end = min(end, until)
            if end <= start:
                continue
            first = run['turns'][0]
            cwd = next((t.get('cwd') for t in run['turns'] if isinstance(t.get('cwd'), str)), '') or ''
            label = clean_label(first.get('user_text') or first.get('title') or '')
            near = [label, folder_name(cwd)]
            deep = [' '.join((t.get('user_text') or '') for t in run['turns']), first.get('title') or '']
            if is_private([' '.join(near), first.get('title') or ''], private_words):
                category = PRIVATE
            else:
                category = classify([' '.join(near)] + deep, user_rules)
            blocks.append({'start': start, 'end': end, 'category': category, 'label': label or category, 'source': 'log',
                           'thread_id': thread_id})
    blocks.sort(key=lambda b: (b['start'], b['end']))
    return blocks


def diary_lines(text):
    """日記の本文から [(分, 内容), …]（「ログ」節の「- HH:MM 内容」）。"""
    found = []
    for line in diary_backfill.log_section(text):
        match = re.match(r'^\s*[-*]\s+(\d{1,2}):(\d{2})\s*(.*)$', line)
        if not match or int(match.group(1)) >= 24 or int(match.group(2)) >= 60:
            continue
        body = re.sub(r'（拾い直し:[^）]*）', '', match.group(3)).strip()
        if not body or 'AI利用' in body:  # この図を作った行そのものは数えない
            continue
        found.append((int(match.group(1)) * 60 + int(match.group(2)), body))
    return found


def build_diary_blocks(day, lines, existing, user_rules=None, private_words=None):
    """1日分の日記の行から帯を作る。existing（会話ログの帯）の中にある行は除く。次の行が近ければ、そこで切る。"""
    base = day_start(day)
    tolerance = DIARY_TOLERANCE_MINUTES * 60
    kept = []
    for minute, body in sorted(lines):
        at = base + minute * 60
        if any(b['start'] - tolerance <= at < b['end'] + tolerance for b in existing):
            continue
        kept.append((at, body))
    blocks = []
    for index, (at, body) in enumerate(kept):
        end = at + DIARY_BLOCK_MINUTES * 60
        if index + 1 < len(kept):
            end = max(min(end, kept[index + 1][0]), at + MIN_BLOCK_MINUTES * 60)
        title = body.split(' — ')[0].split('—')[0]
        category = PRIVATE if is_private([body], private_words) else classify([body], user_rules)
        blocks.append({'start': at, 'end': end, 'category': category, 'label': clean_label(title) or category,
                       'source': 'diary', 'thread_id': ''})
    return blocks


def counts(block, uncounted=()):
    """AIを仕事か学びに使った帯として数えるか。プライベートは数えない。分類できない日記の行も数えない。"""
    category = block['category']
    if category == PRIVATE or category in uncounted:
        return False
    return not (category == OTHER and block['source'] == 'diary')


def collect(start_day, days=7, vault=None, home_dir=None, host=None, user_rules=None, settings_text=None,
            private_words=None, uncounted=None):
    """期間の帯と注記を集める。戻り値は (blocks, notes, sources)。"""
    notes = []
    since = day_start(start_day)
    until = day_start(start_day + timedelta(days=days))
    root = None
    try:
        root = Path(vault) if vault else work_config.vault_path()
    except work_config.VaultNotConfigured:
        notes.append('記憶フォルダをローカルで読めないので、日記は使っていません')
    private_words, uncounted = list(private_words or []), list(uncounted or [])
    if user_rules is None:
        user_rules = []
        if root is not None:
            path = vault_names.settings_file(root)
            if path is not None:
                try:
                    text = path.read_bytes().decode('utf-8', 'replace').lstrip('﻿')
                    user_rules = parse_rules(text)
                    more_private, more_uncounted = parse_options(text)
                    private_words += more_private
                    uncounted += more_uncounted
                except OSError:
                    notes.append('設定ファイルを読めないので、既定の分類で数えました')
    blocks, log_ok = [], False
    try:
        turns, found = work_host.activity_turns(since, until, home_dir, host)
        notes.extend(found)
        blocks = build_log_blocks(turns, since, until, user_rules, private_words)
        log_ok = True
    except (work_host.HostError, OSError, ValueError) as error:
        notes.append('会話ログを読めないので、日記だけで描きました（%s）' % error)
    diary_count = 0
    if root is not None:
        diary_dir = root / vault_names.load(root)['diary']
        log_blocks = list(blocks)
        for offset in range(days):
            day = start_day + timedelta(days=offset)
            path = diary_dir / (day.isoformat() + '.md')
            try:
                text = path.read_text(encoding='utf-8-sig', errors='replace') if path.is_file() else ''
            except OSError:
                notes.append('日記を読めない日があります（%s）' % day.isoformat())
                continue
            added = build_diary_blocks(day, diary_lines(text), log_blocks, user_rules, private_words)
            blocks.extend(added)
    blocks = [b for b in blocks if counts(b, uncounted)]
    diary_count = len([b for b in blocks if b['source'] == 'diary'])
    blocks.sort(key=lambda b: (b['start'], b['end']))
    return blocks, notes, {'log': len([b for b in blocks if b['source'] == 'log']), 'diary': diary_count,
                           'log_readable': log_ok}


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


def run(start_day, out=None, days=7, vault=None, home_dir=None, host=None):
    blocks, notes, sources = collect(start_day, days, vault=vault, home_dir=home_dir, host=host)
    rows, total = totals(blocks)
    path = Path(out) if out else default_out(start_day, vault)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_html(blocks, start_day, days, notes), encoding='utf-8')
    summary = {'start': start_day.isoformat(), 'end': (start_day + timedelta(days=days - 1)).isoformat(),
               'total_minutes': total, 'by_category': dict(rows), 'blocks': len(blocks),
               'sources': {'log': sources['log'], 'diary': sources['diary']}, 'notes': notes, 'out': str(path)}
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
