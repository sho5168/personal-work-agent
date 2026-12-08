"""試験別の出題記録から分野別進捗と復習対象を集計する。標準ライブラリのみ。"""
import argparse
import copy
import json
import os
import secrets
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import checked_storage
import work_config


def day(value):
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError('日付はYYYY-MM-DDにしてください')
    return result


def validate(data):
    if data.get('schema') != 1:
        raise ValueError('未対応の記録形式です')
    for key in ('exam', 'version'):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f'{key}が必要です')
    domains = data.get('domains')
    if not isinstance(domains, dict) or not domains or any(
        not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
        for k, v in domains.items()
    ):
        raise ValueError('公式出題分野のIDと名称が必要です')
    ids = set()
    for session in data['sessions']:
        sid = session['id']
        if not isinstance(sid, str) or not sid.strip() or sid in ids:
            raise ValueError('実施IDの重複または不足です')
        ids.add(sid)
        day(session['date'])
        if len(session['questions']) != 5:
            raise ValueError('1回の出題は5問です')
        for q in session['questions']:
            if q['domain'] not in domains:
                raise ValueError('未登録の出題分野です')
            for key in ('topic', 'prompt', 'explanation'):
                if not isinstance(q.get(key), str) or not q[key].strip():
                    raise ValueError(f'{key}が必要です')
            choices = q['choices']
            if not isinstance(choices, dict) or len(choices) < 2 or any(
                not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
                for k, v in choices.items()
            ):
                raise ValueError('選択肢が不正です')
            for key in ('answer', 'selected'):
                values = q[key]
                if key == 'selected' and values is None:
                    continue
                if (not isinstance(values, list) or not values
                        or any(not isinstance(v, str) for v in values)
                        or len(set(values)) != len(values) or not set(values) <= choices.keys()):
                    raise ValueError('回答・正答の選択肢が不正です')
            if q['selected'] is not None and len(q['selected']) != len(q['answer']):
                raise ValueError('回答の選択数が違います')
            if q['selected'] is not None:
                if day(q['answered_on']) < day(session['date']):
                    raise ValueError('回答日は出題日以降にしてください')
            elif q.get('answered_on') is not None:
                raise ValueError('未回答の回答日はnullにしてください')
            if not isinstance(q.get('sources'), list) or not q['sources'] or any(
                not isinstance(s, str) or not s.strip() for s in q['sources']
            ):
                raise ValueError('根拠が必要です')
            if 'review_of' in q and (not isinstance(q['review_of'], str) or not q['review_of'].strip()):
                raise ValueError('復習元IDが不正です')
    seen = {}
    for session in sorted(data['sessions'], key=lambda s: (s['date'], s['id'])):
        for i, q in enumerate(session['questions'], 1):
            if 'review_of' in q:
                old = seen.get(q['review_of'])
                if (old is None or old['selected'] is None
                        or set(old['selected']) == set(old['answer'])
                        or (old['domain'], old['topic']) != (q['domain'], q['topic'])
                        or old['prompt'] == q['prompt']
                        or date.fromisoformat(session['date']) <= date.fromisoformat(old['answered_on'])):
                    raise ValueError('復習元は同じ論点の誤答とし、問題文を変えてください')
            seen[f"{session['id']}/{i}"] = q
    if 'input_learning' in data:
        state = data['input_learning']
        if (state['current'] is not None and state['current'] not in domains
                or len(state['completed']) != len(set(state['completed']))
                or not set(state['completed']) <= domains.keys()
                or state['current'] in state['completed']):
            raise ValueError('インプット学習の分野状態が不正です')
        for domain, lesson in state['lessons'].items():
            if domain not in domains:
                raise ValueError('教材の分野が不正です')
            day(lesson['date'])
            for field in ('material', 'diagram'):
                if not isinstance(lesson[field], str) or not lesson[field].strip():
                    raise ValueError('教材と図解の参照が必要です')
            tests = [s for s in data['sessions'] if s['id'] == lesson['session_id']]
            if not tests or any(q['domain'] != domain for q in tests[0]['questions']):
                raise ValueError('確認テスト5問を同じ分野で先に登録してください')
        if not set(state['completed']) <= state['lessons'].keys():
            raise ValueError('未提示の分野を完了にできません')


def lesson(data, event):
    """開始・再開、セットの提示記録、明示指示による次分野への移動。"""
    validate(data)
    result = copy.deepcopy(data)
    state = result.setdefault('input_learning', {'current': None, 'completed': [], 'lessons': {}})
    action = event['action']
    if action == 'start':
        if state['current'] is None:
            state['current'] = next((d for d in result['domains'] if d not in state['completed']), None)
    elif action == 'present':
        domain = state['current']
        if domain is None:
            raise ValueError('先にインプット学習を開始してください')
        item = {k: event[k] for k in ('date', 'session_id', 'material', 'diagram')}
        if domain in state['lessons'] and state['lessons'][domain] != item:
            raise ValueError('提示済みセットは変更できません。同じ教材を再開してください')
        state['lessons'][domain] = item
    elif action == 'next':
        domain = state['current']
        if domain is None or domain not in state['lessons']:
            raise ValueError('現在分野のセットを提示してから次へ進めてください')
        state['completed'].append(domain)
        state['current'] = next((d for d in result['domains'] if d not in state['completed']), None)
    else:
        raise ValueError('未対応のインプット操作です')
    validate(result)
    return result


def save(path, data, expected):
    validate(data)
    path = Path(path)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない
    path.parent.mkdir(parents=True, exist_ok=True)
    current = path.read_bytes() if path.exists() else None
    if current != expected:
        raise ValueError('同時更新を検出しました。読み直してください')
    content = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if current == content:
        return
    if current is not None:
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        path.with_name(f'{path.stem}.{stamp}.bak').write_bytes(current)
    temp = path.with_name(f'{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp')  # 残骸があっても次の保存が失敗しない
    with temp.open('xb') as f:
        f.write(content)
    try:
        if (path.read_bytes() if path.exists() else None) != expected:
            raise ValueError('保存直前に同時更新を検出しました')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    if path.read_bytes() != content:
        raise ValueError('保存の読み戻しに失敗しました')


def record(data, session):
    result = copy.deepcopy(data)
    for i, old in enumerate(result['sessions']):
        if old['id'] == session['id']:
            def questions_only(s):
                s = copy.deepcopy(s)
                for q in s['questions']:
                    q.pop('selected')
                    q.pop('answered_on', None)
                return s
            if questions_only(old) != questions_only(session):
                raise ValueError('出題済みの問題・正答・日付は変更できません')
            for previous, new in zip(old['questions'], session['questions']):
                if previous['selected'] is not None and (
                    new['selected'] is None or set(previous['selected']) != set(new['selected'])
                ):
                    raise ValueError('採点済み回答は変更できません。新しい実施IDを使ってください')
                if previous['selected'] is not None and previous['answered_on'] != new['answered_on']:
                    raise ValueError('採点済みの回答日は変更できません')
            result['sessions'][i] = copy.deepcopy(session)
            break
    else:
        result['sessions'].append(copy.deepcopy(session))
    validate(result)
    return result


def report(data, today):
    validate(data)
    rows = {key: {'name': name, 'first': [0, 0], 'review': [0, 0]}
            for key, name in data['domains'].items()}
    weak = {}
    events = sorted((q['answered_on'], session['id'], i, q)
                    for session in data['sessions']
                    for i, q in enumerate(session['questions'], 1)
                    if q['selected'] is not None and date.fromisoformat(q['answered_on']) <= today)
    for answered_on, sid, i, q in events:
        correct = set(q['selected']) == set(q['answer'])
        bucket = rows[q['domain']]['review' if 'review_of' in q else 'first']
        bucket[0] += int(correct)
        bucket[1] += 1
        key = (q['domain'], q['topic'])
        if not correct:
            weak[key] = {'domain': q['domain'], 'topic': q['topic'],
                         'question_id': f"{sid}/{i}",
                         'due': (date.fromisoformat(answered_on) + timedelta(days=1)).isoformat()}
        elif 'review_of' in q and key in weak and q['review_of'] == weak[key]['question_id']:
            del weak[key]
    for key, row in rows.items():
        state = data.get('input_learning', {})
        row['input_status'] = ('完了' if key in state.get('completed', []) else
                               '学習中' if key == state.get('current') else '未開始')
        row['status'] = ('未学習' if row['first'][1] + row['review'][1] == 0 else
                         '要復習' if any(k[0] == key for k in weak) else '学習済み')
        for bucket in ('first', 'review'):
            correct, count = row[bucket]
            row[bucket] = {'correct': correct, 'answered': count,
                           'percent': round(correct / count * 100, 1) if count else None}
    return {'exam': data['exam'], 'version': data['version'], 'as_of': today.isoformat(),
            'domains': rows, 'review_due': sorted(
                (v for v in weak.values() if v['due'] <= today.isoformat()),
                key=lambda v: (v['due'], v['question_id'])),
            'unresolved_topics': len(weak),
            'input_current': data.get('input_learning', {}).get('current')}


CONTRACT = 'study_log/1'   # report の JSON の名札（docs/contracts.md）


def main():
    work_config.friendly_errors()   # 新しい形式の記憶フォルダなどは、トレースバックなしで案内だけを出す
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['init', 'record', 'report', 'lesson'])
    parser.add_argument('path', type=Path)
    parser.add_argument('input', type=Path, nargs='?')
    args = parser.parse_args()
    if args.command != 'report' and args.input is None:
        parser.error('init/record/lessonには入力JSONが必要です')
    raw = args.path.read_bytes() if args.path.exists() else None
    if args.command == 'init':
        if raw is not None:
            raise ValueError('記録が既に存在します。初期化を中止しました')
        data = json.loads(args.input.read_text(encoding='utf-8-sig'))
        validate(data)
    else:
        if raw is None:
            raise ValueError('先に公式分野で初期化してください')
        data = json.loads(raw)
        if args.command == 'record':
            data = record(data, json.loads(args.input.read_text(encoding='utf-8-sig')))
        elif args.command == 'lesson':
            data = lesson(data, json.loads(args.input.read_text(encoding='utf-8-sig')))
    if args.command == 'report':
        print(json.dumps(dict(contract=CONTRACT, **report(data, datetime.now().astimezone().date())), ensure_ascii=True))
    else:
        save(args.path, data, raw)
        print('saved')


if __name__ == '__main__':
    main()
