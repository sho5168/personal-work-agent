"""短い見出し・進み具合・円グラフだけの活動図解。"""
from collections import Counter
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import work_config
import work_host

GROUP_CONFIG = work_config.groups()
COLORS = [g['color'] for g in GROUP_CONFIG]
FONT_ENV = 'WORK_AGENT_FONT'


def font_candidates():
    """日本語を描けるフォントの候補（先頭ほど優先）。指定（環境変数・設定の font）があれば最優先。"""
    home = Path.home()
    found = []
    configured = os.environ.get(FONT_ENV) or work_config.load().get('font')
    if configured:
        found.append(Path(configured).expanduser())
    windows = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    found += [windows / name for name in ('YuGothM.ttc', 'YuGothR.ttc', 'meiryo.ttc', 'msgothic.ttc')]
    mac = [Path('/System/Library/Fonts') / name for name in ('ヒラギノ角ゴシック W3.ttc', 'ヒラギノ角ゴシック W4.ttc', 'Hiragino Sans GB.ttc')]
    mac += [Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf'), Path('/Library/Fonts/Arial Unicode.ttf')]
    found += mac
    for base in (Path('/usr/share/fonts'), Path('/usr/local/share/fonts'), home / '.local/share/fonts', home / '.fonts'):
        for pattern in ('**/NotoSansCJK*-Regular.ttc', '**/NotoSansCJK*.ttc', '**/NotoSansJP*.[ot]tf', '**/ipag.ttf', '**/IPAGothic*.ttf',
                        '**/TakaoGothic*.ttf', '**/*gothic*.ttf', '**/*Gothic*.[ot]t[cf]'):
            try:
                found += sorted(base.glob(pattern))
            except OSError:
                pass
    return found


def font_path():
    for candidate in font_candidates():
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError('日本語フォントが見つかりません。環境変数 %s か設定ファイルの "font" にフォントファイルのパスを指定してください' % FONT_ENV)
SHORT_NAMES = [g['short'] for g in GROUP_CONFIG]


def duration_label(seconds):
    if not seconds:
        return '0分'
    if seconds < 60:
        return '1分未満'
    if seconds < 3600:
        return f'{seconds / 60:.1f}'.rstrip('0').rstrip('.') + '分'
    return f'{seconds / 3600:.1f}h'


def pie_segments(model):
    groups = model['groups']
    counts = Counter()
    for project, seconds in model['activity_time']['seconds_by_project'].items():
        counts[project if project in groups else groups[-1]] += seconds
    if abs(sum(counts.values()) - model['activity_time']['total_seconds']) > .001:
        raise ValueError('円グラフと保存済み時間の合計が一致しません')
    return [(SHORT_NAMES[i], counts[g], COLORS[i]) for i, g in enumerate(groups) if counts[g]]


def draw(model, output, data):
    page = Image.new('RGB', (1600, 1250), '#F4F7FB')
    canvas = ImageDraw.Draw(page)

    def paragraph(value, box, size=26, color='#243247'):
        x, y, width, height = box
        font = ImageFont.truetype(font_path(), size)
        lines, current = [], ''
        for character in str(value):
            if current and canvas.textlength(current + character, font=font) > width:
                lines.append(current)
                current = character
            else:
                current += character
        if current:
            lines.append(current)
        if len(lines) * (size + 7) > height:
            raise ValueError('枠に収まりません。短い言葉に要約してください: ' + str(value)[:30])
        for n, line in enumerate(lines):
            canvas.text((x, y + n * (size + 7)), line, font=font, fill=color)

    def panel(box):
        canvas.rounded_rectangle(box, radius=22, fill='white', outline='#DFE5ED', width=2)

    title = '週の積み上げ' if model['kind'] == 'weekly' else '月の積み上げ'
    paragraph(title, (50, 30, 1000, 65), 44)
    paragraph(model['label'], (50, 93, 1400, 38), 24, '#546579')
    paragraph('できたこと', (50, 145, 1400, 42), 29)
    for i in range(3):
        x = 50 + i * 510
        panel((x, 198, x + 480, 410))
        if i >= len(data['highlights']):
            paragraph('追加の記録なし', (x + 25, 245, 430, 70), 27, '#657487')
            continue
        entry = data['highlights'][i]
        canvas.rounded_rectangle((x + 25, 220, x + 33, 370), radius=4, fill='#159A8C')
        paragraph(entry['topic'], (x + 50, 222, 405, 80), 29)
        paragraph(entry['action'], (x + 50, 300, 405, 65), 23, '#546579')
        paragraph(entry['result'], (x + 50, 365, 405, 36), 26, '#247653')

    paragraph('今 → 次の一手', (50, 448, 1400, 45), 29)
    panel((50, 505, 920, 1140))
    for label, x, width in [('取り組み', 75, 200), ('今', 300, 255), ('次', 635, 255)]:
        paragraph(label, (x, 525, width, 40), 23, '#3378C4')
    for i, entry in enumerate(data['progress']):
        y = 592 + i * 130
        if i:
            canvas.line((75, y - 24, 895, y - 24), fill='#E1E7EF', width=1)
        paragraph(entry['topic'], (75, y, 200, 70), 25)
        status = {'完了': '完了', '進行中': '進行中', 'ユーザー対応待ち': '確認待ち', '中断': '中断'}[entry['status']]
        paragraph(status, (75, y + 75, 200, 28), 18, '#946421')
        paragraph(entry['stage'], (300, y + 12, 255, 85), 25)
        paragraph('→', (566, y + 25, 55, 55), 34, '#3378C4')
        paragraph(entry['remaining'], (635, y + 12, 255, 85), 25)
    if not data['progress']:
        paragraph('記録なし', (80, 630, 800, 70), 28, '#657487')

    panel((960, 505, 1550, 1140))
    paragraph(work_host.display() + '時間の内訳', (990, 525, 520, 45), 28)
    total = model['activity_time']['total_seconds']
    caption = '約' + duration_label(total) + '（取得分）' if total else '取得できた時間なし'
    paragraph(caption, (990, 575, 520, 45), 28, '#546579')
    segments = pie_segments(model)
    angle = -90
    for _, count, color in segments:
        end = angle + 360 * count / total
        canvas.pieslice((1075, 620, 1435, 980), angle, end, fill=color, outline='white', width=4)
        angle = end
    if not segments:
        canvas.ellipse((1075, 620, 1435, 980), fill='#E6EBF2')
    # shortcut: 凡例は固定8分類、分類を増やす際に配置を見直す。
    for i, (name, count, color) in enumerate(segments):
        x = 990 + (i % 2) * 275
        y = 1000 + (i // 2) * 34
        canvas.rectangle((x, y, x + 13, y + 13), fill=color)
        paragraph(f'{name} {duration_label(count)}', (x + 23, y - 6, 250, 30), 20)
    paragraph('時間は待ち込み・並列案件を等分した' + work_host.display() + '経過時間。本人の工数ではありません。', (50, 1172, 1500, 30), 20, '#546579')
    paragraph(data['image_note'], (50, 1212, 1500, 30), 18, '#546579')
    page.save(output)
