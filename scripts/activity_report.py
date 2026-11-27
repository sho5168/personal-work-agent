"""固定形式の活動図解PNGを1枚生成する（集計の意味判断・正本更新は行わない）。"""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
import math
from pathlib import Path

import work_config
import work_host

GROUPS = [g['name'] for g in work_config.groups()]
FALLBACK = GROUPS[-1]  # 最後の分類は、どれにも当てはまらない活動の受け皿
STATES = {'complete': '集計済み', 'partial': '確認済みの下限', 'uncollected': '未集計'}


def period(end, kind):
    if kind == 'weekly':
        if end.weekday() != 6:
            raise ValueError('週末は日曜を指定してください')
        return end - timedelta(days=6), end
    first = end.replace(day=1)
    next_month = (first + timedelta(days=32)).replace(day=1)
    if end != next_month - timedelta(days=1):
        raise ValueError('月末日を指定してください')
    return first, end


def text(value):
    if not isinstance(value, str) or not value.strip() or '\n' in value or '\r' in value:
        raise ValueError('文字項目は空でない1行にしてください')
    return value


def prepare(data):
    kind = data['kind']
    if kind not in ('weekly', 'monthly'):
        raise ValueError('kindはweeklyまたはmonthlyです')
    end = date.fromisoformat(data['period_end'])
    start, end = period(end, kind)
    date.fromisoformat(data['generated_on'])
    activity = data['activity_time']
    if activity['metric'] != work_host.metric() or activity['start'] != str(start) or activity['end'] != str(end):
        raise ValueError('活動時間の計測方法・対象期間が一致しません')
    values = list(activity['seconds_by_project'].values()) + [activity['total_seconds']]
    if any(type(n) not in (int, float) or not math.isfinite(n) or n < 0 for n in values):
        raise ValueError('活動時間は有限の非負数にしてください')
    if abs(sum(activity['seconds_by_project'].values()) - activity['total_seconds']) > .001:
        raise ValueError('活動時間の内訳と合計が一致しません')
    if activity['missing_dates'] and '未取得' not in data['image_note']:
        raise ValueError('時間の未取得を注意書きへ明記してください')
    if activity['unclassified_seconds'] and '未分類' not in data['image_note']:
        raise ValueError('時間の未分類を注意書きへ明記してください')
    windows = []
    cursor = end
    for _ in range(8 if kind == 'weekly' else 6):
        first, last = period(cursor, kind)
        windows.insert(0, (first, last))
        cursor = first - timedelta(days=1)
    coverage = data['coverage']
    if not isinstance(coverage, dict) or set(coverage) != {b.isoformat() for _, b in windows}:
        raise ValueError('coverageには比較期間すべての末日を指定してください')
    if any(state not in STATES for state in coverage.values()):
        raise ValueError('coverageの状態が不正です')
    if coverage[end.isoformat()] == 'uncollected':
        raise ValueError('対象期間が未集計です')
    text(data['image_note'])
    if len(data['image_note']) > 60:
        raise ValueError('枠に収まりません。注意書きは60文字以内です')
    if len(data['progress']) > 4:
        raise ValueError('画像の主要な取組は最大4つにまとめてください')
    keys = set()
    for item in data['items']:
        for name in ('key', 'project', 'title', 'note'):
            text(item[name])
        if item['key'] in keys:
            raise ValueError('同じ成果キーが重複しています: ' + item['key'])
        keys.add(item['key'])
        completed = date.fromisoformat(item['date'])
        match = next((b for a, b in windows if a <= completed <= b), None)
        if match is None or coverage[match.isoformat()] == 'uncollected':
            raise ValueError('成果の日付が比較期間外、または未集計区間です')
        if not isinstance(item['evidence'], list) or not item['evidence']:
            raise ValueError('各成果に根拠が必要です')
        for evidence in item['evidence']:
            text(evidence)
    for name in ('priorities', 'limits'):
        if not isinstance(data[name], list):
            raise ValueError(name + 'は配列です')
        for value in data[name]:
            text(value)
    for name, fields in (
        ('highlights', ('topic', 'purpose', 'action', 'result', 'remaining')),
        ('progress', ('topic', 'action', 'stage', 'status', 'remaining')),
    ):
        if not isinstance(data[name], list):
            raise ValueError(name + 'は具体的な内容を持つオブジェクトの配列です')
        for entry in data[name]:
            if not isinstance(entry, dict):
                raise ValueError(name + 'は見出しだけでなく具体的な内容を指定してください')
            for field in fields:
                text(entry[field])
            if not isinstance(entry['evidence'], list) or not entry['evidence']:
                raise ValueError('達成・到達点に根拠が必要です')
            for evidence in entry['evidence']:
                text(evidence)
            if name == 'progress' and entry['status'] not in ('完了', '進行中', 'ユーザー対応待ち', '中断'):
                raise ValueError('進捗の状態が不正です')
            lengths = {'topic': 14, 'action': 28, 'result': 14} if name == 'highlights' else {'topic': 12, 'stage': 18, 'remaining': 18}
            if any(len(entry[field]) > limit for field, limit in lengths.items()):
                raise ValueError('枠に収まりません。見出しと短い言葉だけに要約してください')
    if len(data['highlights']) > 3 or len(data['priorities']) > 3:
        raise ValueError('主な成果・優先候補は最大3件です')
    visible = data['image_note'] + ''.join(e[k] for e in data['highlights'] for k in ('topic', 'action', 'result'))
    visible += ''.join(e[k] for e in data['progress'] for k in ('topic', 'stage', 'remaining'))
    if len(visible) > 260:
        raise ValueError('枠に収まりません。表示文は合計260文字以内にしてください')
    if not data['limits']:
        raise ValueError('集計範囲・限界を記載してください')
    if data['undated_count'] is not None and (type(data['undated_count']) is not int or data['undated_count'] < 0):
        raise ValueError('日付不明件数は非負整数またはnullです')
    items = sorted(data['items'], key=lambda i: (i['date'], i['project'], i['key']))
    selected = [i for i in items if start <= date.fromisoformat(i['date']) <= end]
    buckets = []
    running = 0
    for first, last in windows:
        rows = [i for i in items if first <= date.fromisoformat(i['date']) <= last]
        counts = Counter(i['project'] if i['project'] in GROUPS else FALLBACK for i in rows)
        state = coverage[last.isoformat()]
        running += len(rows)
        buckets.append(dict(label=(first.strftime('%m/%d') + '～' + last.strftime('%m/%d')) if kind == 'weekly' else first.strftime('%Y/%m'),
                            end=last.isoformat(), state=state,
                            counts=[counts[g] for g in GROUPS],
                            total=None if state == 'uncollected' else len(rows),
                            cumulative=None if state == 'uncollected' else running))
    title = '週次活動図解' if kind == 'weekly' else '月次活動図解'
    label = f'{start}～{end}' if kind == 'weekly' else start.strftime('%Y-%m')
    basename = f'{end}_{title}_{label}'
    return dict(kind=kind, title=title, label=label, basename=basename,
                start=start.isoformat(), end=end.isoformat(), comparison_start=windows[0][0].isoformat(),
                generated_on=data['generated_on'], total=len(selected),
                state=STATES[coverage[end.isoformat()]], groups=GROUPS, buckets=buckets,
                selected=selected, activity_time=activity)


def generate(data, output):
    model = prepare(data)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    png = output / (model['basename'] + '.png')
    from activity_report_chart import draw
    draw(model, png, data)
    raw = png.read_bytes()
    if raw[:8] != b'\x89PNG\r\n\x1a\n' or len(raw) < 1000:
        raise ValueError('PNG生成に失敗しました')
    return dict(image=str(png.resolve()), total=model['total'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path, help='新規の一時出力フォルダ。正本への保存は共通保存手順を使う')
    args = parser.parse_args()
    print(json.dumps(generate(json.loads(args.input.read_text(encoding='utf-8-sig')), args.output), ensure_ascii=False))
