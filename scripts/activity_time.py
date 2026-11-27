"""実行環境（Codex／Claude Code）の会話の経過時間を取得し、案件を確認後に保管庫へ日別保存する。

読み取り元と指標名・日次ノートの呼び名は host（work_config.host()）で切り替える（work_host.py）。
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
import json
import math
from pathlib import Path

import agent_workflow as storage
import work_config
import work_host
from task_memory import VAULT, JST

METRIC = work_host.metric()
LABEL = work_host.label()
DISPLAY = work_host.display()


def data_dir(vault):
    return Path(work_config.rel('activity_data', vault))


def notes_dir(vault):
    return Path(work_config.rel('activity_notes', vault))


def allocate(intervals):
    events = defaultdict(Counter)
    for start, end, project in intervals:
        if end <= start:
            raise ValueError('開始・終了時刻が不正です')
        events[start][project] += 1
        events[end][project] -= 1
    active, totals, previous = Counter(), Counter(), None
    for at, changes in sorted(events.items()):
        projects = [p for p, n in active.items() if n > 0]
        if previous is not None and projects:
            for project in projects:
                totals[project] += (at - previous) / len(projects)
        active.update(changes)
        if any(n < 0 for n in active.values()):
            raise ValueError('時間区間の集計状態が不正です')
        previous = at
    return dict(totals)


def midnight(day):
    return datetime.combine(day, time(), JST).timestamp()


def days(first, last):
    while first <= last:
        yield first
        first += timedelta(days=1)


def read_index(vault):
    path = Path(vault) / data_dir(vault) / 'index.json'
    if not path.exists():
        return dict(metric=METRIC, turns={}, dates={}, pending=[], last_success_at=None)
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['metric'] != METRIC:
        raise ValueError('計測方法の異なる記録を混ぜられません')
    return data


def collect(vault=VAULT, home=None, now=None):
    now = now or datetime.now(JST)
    old = read_index(vault)
    since = datetime.fromisoformat(old['last_success_at']).astimezone(JST).date() - timedelta(days=1) if old['last_success_at'] else now.date() - timedelta(days=1)
    if old['pending']:
        since = min(since, min(datetime.fromtimestamp(p['start'], JST).date() for p in old['pending']))
    home = Path(home) if home else work_host.home()
    rows, notes = work_host.activity_turns(midnight(since), now.timestamp(), home)
    candidates, pending, excluded = [], [], Counter()
    for r in rows:
        tid, turn, start, completed, ms, status = r['thread_id'], r['turn_id'], r['started_at'], r['completed_at'], r['duration_ms'], r['status']
        source, title, request, final = r['source'], r['title'], r['user_text'], r['assistant_text']
        if 'guardian' in source:
            excluded['approval_review'] += 1
            continue
        if title.startswith('Automation:') or request.startswith('Automation:') or request.lstrip().startswith('<heartbeat>') or any(marker in request for marker in ('ACTIVITY_TIME_DAILY', 'ACTIVITY_REPORT_AUTOMATION')):
            excluded['scheduled'] += 1
            continue
        if completed is None or ms is None:
            if status.lower().replace('_', '') == 'inprogress':
                pending.append(dict(thread_id=tid, turn_id=turn, start=start))
            else:
                excluded['missing_duration'] += 1
            continue
        if ms <= 0:
            excluded['empty_duration'] += 1
            continue
        key = tid + ':' + turn
        if key in old.get('excluded', {}):
            continue
        row = dict(thread_id=tid, turn_id=turn, start=start, end=start + ms / 1000,
                   duration_ms=ms, status=status)
        previous = old['turns'].get(key)
        if previous and all(previous[k] == v for k, v in row.items()):
            continue
        row.update(title=title[:160], request_excerpt=request, result_excerpt=final,
                   project=previous['project'] if previous else None,
                   evidence=previous['evidence'] if previous else None, exclude_reason=None)
        candidates.append(row)
    return dict(metric=METRIC, base_hash=storage.digest(Path(vault) / data_dir(vault) / 'index.json'),
                captured_at=now.isoformat(), since=str(since), turns=candidates, pending=pending,
                excluded=dict(excluded), sources=work_host.source_paths(home), notes=notes, host=work_host.name())


def validate(row, vault):
    project, evidence = row.get('project'), row.get('evidence')
    if not isinstance(project, str) or not project.strip() or project != project.strip() or len(project) > 60 or any(c in project for c in '\r\n|'):
        raise ValueError('各ターンの案件を確認してください。不明は未分類です')
    if evidence == 'chat:' + row['thread_id']:
        pass
    elif isinstance(evidence, str) and evidence.startswith(work_config.rel('business_root', vault) + '/'):
        target = (Path(vault) / evidence).resolve()
        if not target.is_relative_to(Path(vault).resolve()) or not target.is_file():
            raise ValueError('案件分類の根拠ノートが存在しません')
    else:
        raise ValueError('案件の根拠は実在ノートまたは元チャットIDを指定してください')
    if any(type(row[k]) not in (int, float) or not math.isfinite(row[k]) for k in ('start', 'end', 'duration_ms')) or row['end'] <= row['start']:
        raise ValueError('時間区間が不正です')
    if abs(row['end'] - row['start'] - row['duration_ms'] / 1000) > .001:
        raise ValueError('取得した時刻と経過時間が一致しません')


def intervals_for(index, first, last):
    start, end = midnight(first), midnight(last + timedelta(days=1))
    return [(max(r['start'], start), min(r['end'], end), r['project']) for r in index['turns'].values()
            if r['end'] > start and r['start'] < end]


def summary(first, last, vault=VAULT):
    if first > last:
        raise ValueError('集計の開始日が終了日より後です')
    index = read_index(vault)
    totals = allocate(intervals_for(index, first, last))
    missing = [str(d) for d in days(first, last) if str(d) not in index['dates']]
    partial = [str(d) for d in days(first, last) if index['dates'].get(str(d), {}).get('partial')]
    for d in days(first, last):
        entry = index['dates'].get(str(d))
        if entry and storage.digest(Path(vault) / notes_dir(vault) / (str(d) + '_' + LABEL + '活動時間.md')) != entry['note_hash']:
            raise ValueError('日次記録と内部状態が一致しません: ' + str(d))
    return dict(metric=METRIC, start=str(first), end=str(last), seconds_by_project=totals,
                total_seconds=sum(totals.values()), missing_dates=missing, partial_dates=partial,
                unclassified_seconds=totals.get('未分類', 0), last_capture=index['last_success_at'],
                source_index=str(Path(vault) / data_dir(vault) / 'index.json'))


def save_capture(capture, vault=VAULT):
    vault = Path(vault)
    index_path = vault / data_dir(vault) / 'index.json'
    with storage.lock(vault / data_dir(vault) / '.lock'):
        if storage.digest(index_path) != capture['base_hash'] or capture['metric'] != METRIC:
            raise ValueError('活動時間記録が更新されています。取得し直してください')
        index = read_index(vault)
        index.setdefault('excluded', {})
        affected = set(days(date.fromisoformat(capture['since']), datetime.fromisoformat(capture['captured_at']).date()))
        seen = set()
        for row in capture['turns']:
            key = row['thread_id'] + ':' + row['turn_id']
            if key in seen:
                raise ValueError('同じターンが重複しています')
            seen.add(key)
            if row.get('exclude_reason'):
                reason = row['exclude_reason']
                if not isinstance(reason, str) or len(reason) > 120 or '\n' in reason:
                    raise ValueError('除外理由を短い1行で指定してください')
                if key in index['turns']:
                    raise ValueError('保存済みの時間を除外する場合は別途訂正してください')
                index['excluded'][key] = dict(thread_id=row['thread_id'], turn_id=row['turn_id'], reason=reason)
                continue
            validate(row, vault)
            clean = {k: row[k] for k in ('thread_id', 'turn_id', 'start', 'end', 'duration_ms', 'status', 'project', 'evidence')}
            index['turns'][key] = clean
            affected.update(days(datetime.fromtimestamp(row['start'], JST).date(), datetime.fromtimestamp(row['end'] - .001, JST).date()))
        for row in capture['pending']:
            affected.update(days(datetime.fromtimestamp(row['start'], JST).date(), datetime.fromisoformat(capture['captured_at']).date()))
        stamp = datetime.now(JST).strftime('%Y%m%d_%H%M%S_%f')
        backup = vault / data_dir(vault) / 'バックアップ' / stamp

        def write(path, raw):
            if path.exists() and path.read_bytes() == raw:
                return
            expected = storage.digest(path)
            if expected:
                copied = backup / path.relative_to(vault)
                copied.parent.mkdir(parents=True, exist_ok=True)
                copied.write_bytes(path.read_bytes())
                if storage.digest(copied) != expected:
                    raise ValueError('バックアップが一致しません')
            storage.write_checked(path, raw, expected)

        today = datetime.fromisoformat(capture['captured_at']).date()
        for day in sorted(affected):
            values = allocate(intervals_for(index, day, day))
            pending = any(p['start'] < midnight(day + timedelta(days=1)) for p in capture['pending'])
            partial = day == today or pending
            rows = '\n'.join(f'| {p} | {seconds / 60:.1f} |' for p, seconds in sorted(values.items())) or '| ログ上の実行なし | — |'
            body = (f'# {day} {DISPLAY}活動時間\n\n- 状態: ' + ('途中・未終了の実行あり' if partial else '取得済みログの集計') +
                    '\n- 単位: ターンの経過時間（待ち時間込み）。本人の工数ではない。\n'
                    '- 並列: 同一案件は統合し、異なる案件の重複区間は等分。\n\n'
                    '| 案件 | 調整後の分（概数） |\n|---|---:|\n' + rows +
                    '\n\n- 根拠: [index.json](' + data_dir(vault).as_posix() + '/index.json)。実行なしは本人の活動ゼロを意味しない。\n')
            path = vault / notes_dir(vault) / (str(day) + '_' + LABEL + '活動時間.md')
            previous = index['dates'].get(str(day))
            if previous and storage.digest(path) != previous['note_hash'] and path.read_bytes() != body.encode('utf-8'):
                raise ValueError('日次記録が手動更新されています: ' + str(day))
            write(path, body.encode('utf-8'))
            index['dates'][str(day)] = dict(partial=partial, note_hash=storage.digest(path))
        index.update(last_success_at=capture['captured_at'], pending=capture['pending'], sources=capture['sources'], source_exclusions=capture['excluded'])
        write(index_path, json.dumps(index, ensure_ascii=False, indent=2).encode('utf-8'))
        return dict(saved=True, dates=[str(d) for d in sorted(affected)], turns=len(index['turns']),
                    unclassified=sum(r['project'] == '未分類' for r in index['turns'].values()), pending=len(index['pending']))


if __name__ == '__main__':
    work_config.friendly_errors()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, default=VAULT)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('collect', 'record'):
        part = sub.add_parser(command)
        part.add_argument('file', type=Path)
    part = sub.add_parser('summary')
    part.add_argument('start', type=date.fromisoformat)
    part.add_argument('end', type=date.fromisoformat)
    part.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.command == 'record':
        result = save_capture(json.loads(args.file.read_text(encoding='utf-8-sig')), vault=args.vault)
    else:
        result = collect(vault=args.vault) if args.command == 'collect' else summary(args.start, args.end, vault=args.vault)
        args.file.parent.mkdir(parents=True, exist_ok=True)
        args.file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        result = dict(file=str(args.file.resolve()), count=len(result.get('turns', [])), metric=METRIC)
    print(json.dumps(result, ensure_ascii=False))
