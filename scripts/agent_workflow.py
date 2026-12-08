"""関連記憶の検索、記録の一括保存、入力と証拠に基づく作業再開。"""
import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path

import task_memory as tasks
import agent_config
import vault_format
import work_config
from checked_storage import digest, lock, write_checked


def inside(root, name):
    path = (Path(root) / name).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError('保存先が記憶フォルダ外です')
    return path


def search_memory(vault, query, scope=None, limit=10, include_inactive=False):
    from memory_quality import search
    return search(vault, query, scope or agent_config.rel('business_root', vault), limit, include_inactive)


def finish(vault, request):
    vault_format.ensure_writable(vault)   # 新しい形式の記憶フォルダには書かない（ロックのフォルダも作らない）
    with lock(Path(vault) / agent_config.rel('memory_batch', vault) / '.lock'):
        return _finish(vault, request)


def _finish(vault, request):
    """ノートと指定された索引・タスクを確定。途中失敗は同じ要求で再開できる。"""
    vault = Path(vault).resolve()
    task = request.get('task')
    if task is not None and not task.get('id'):
        raise ValueError('既存タスクの固定IDが必要です')
    note = request['note']
    path = inside(vault, note['path'])
    if path.suffix != '.md' or not note['content'].strip():
        raise ValueError('本文のあるMarkdownノートが必要です')
    if task is not None and not re.fullmatch(r'[A-Za-z0-9-]+', task['id']):
        raise ValueError('タスクIDが不正です')
    key = task['id'] if task is not None else 'ノート/' + hashlib.sha256(str(path).encode()).hexdigest()
    journal = vault / agent_config.rel('memory_batch', vault) / (key + '.json')
    fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    previous = json.loads(journal.read_text(encoding='utf-8')) if journal.exists() else None
    outputs = [(path, note['content'].encode('utf-8'), note['expected'])]
    note_link = '[[' + path.relative_to(vault).with_suffix('').as_posix() + ']]'
    for index in request.get('indexes', []):
        p = inside(vault, index['path'])
        rel_note = path.relative_to(vault).as_posix()
        linked = note_link in index['content'] or rel_note in index['content'] or '(' + path.name + ')' in index['content']
        if p.name not in ('_index.md', '_索引.md') or not linked:
            raise ValueError('索引に対象ノートのリンクが必要です')
        outputs.append((p, index['content'].encode('utf-8'), index['expected']))
    if len({p for p, _, _ in outputs}) != len(outputs):
        raise ValueError('保存先が重複しています')
    targets = sorted(str(p) for p, _, _ in outputs)
    if previous and not previous['complete'] and previous['request_hash'] != fingerprint and previous['targets'] != targets:
        raise ValueError('未完了保存と異なる保存先です。先に元の対象を解決してください')
    source = vault / agent_config.rel('task_list', vault)
    if source in {p for p, _, _ in outputs}:
        raise ValueError('タスク正本は共通保存経路を使います')
    resuming = previous is not None and previous['request_hash'] == fingerprint
    already_saved = True
    if task is not None:
        _, current = tasks.snapshot(source)
        existing = next((t for t in current['tasks'] if t['id'] == task['id']), None)
        if existing is None:
            raise ValueError('タスクがありません')
        desired = {k: task[k] for k in ('title', 'status', 'priority', 'due', 'project', 'source')}
        already_saved = all(existing[k] == value for k, value in desired.items())
        if current['version'] != task['version'] and not (resuming and already_saved):
            raise ValueError('タスク正本が変更されています')
    for p, content, expected in outputs:
        if digest(p) != expected and not (resuming and p.is_file() and p.read_bytes() == content):
            raise ValueError(f'同時更新を検出しました: {p}')
    # 書込み前にタスク項目も検証する。実正本は共通保存経路だけで変更する。
    if not already_saved:
        with tempfile.TemporaryDirectory() as d:
            trial = Path(d) / source.name
            trial.write_bytes(source.read_bytes())
            tasks.save_task(trial, Path(d) / 'backups', task)
    backup = vault / agent_config.rel('memory_backups', vault) / tasks.now_local().strftime('%Y%m%d_%H%M%S_%f') / key
    for p, _, expected in outputs:
        if p.is_file() and digest(p) == expected:
            b = backup / p.relative_to(vault)
            if not b.exists():
                b.parent.mkdir(parents=True, exist_ok=True)
                b.write_bytes(p.read_bytes())
                if digest(b) != expected:
                    raise ValueError('バックアップ不一致')
    state = dict(request_hash=fingerprint, targets=targets, complete=False)
    write_checked(journal, json.dumps(state).encode(), digest(journal))
    for p, content, expected in outputs:
        if p.is_file() and p.read_bytes() == content:
            continue
        write_checked(p, content, expected)
    if not already_saved:
        tasks.save_task(source, vault / agent_config.rel('task_backups', vault), task)
    if any(p.read_bytes() != content for p, content, _ in outputs):
        raise ValueError('終了前の読戻し不一致')
    if task is not None:
        _, current = tasks.snapshot(source)
        actual = next(t for t in current['tasks'] if t['id'] == task['id'])
        if not all(actual[k] == value for k, value in desired.items()):
            raise ValueError('タスクの読戻し不一致')
    state['complete'] = True
    write_checked(journal, json.dumps(state).encode(), digest(journal))
    return dict(complete=True, task_id=task['id'] if task is not None else None, note=str(path), journal=str(journal))


def checkpoint(path, data, expected):
    if not isinstance(data.get('next_action'), str) or not data['next_action'].strip():
        raise ValueError('次の行動が必要です')
    units = data['units']
    if not units or len({u['id'] for u in units}) != len(units):
        raise ValueError('作業単位がないかIDが重複しています')
    result = dict(next_action=data['next_action'], units=[])
    for unit in units:
        if unit['status'] not in ('done', 'pending') or not unit['inputs']:
            raise ValueError('作業状態または入力が不正です')
        item = dict(unit)
        for key in ('inputs', 'evidence'):
            item[key] = {str(Path(p).resolve()): digest(p) for p in unit.get(key, [])}
            if any(v is None for v in item[key].values()):
                raise ValueError('入力または証拠が存在しません')
        if unit['status'] == 'done' and not item['evidence']:
            raise ValueError('完了した作業には証拠が必要です')
        result['units'].append(item)
    write_checked(path, json.dumps(result, ensure_ascii=False, indent=2).encode('utf-8'), expected)
    return resume(path)


def resume(path):
    raw = Path(path).read_bytes()
    result = json.loads(raw)
    pending = []
    for unit in result['units']:
        changed = [p for key in ('inputs', 'evidence') for p, value in unit[key].items() if digest(p) != value]
        unit['changed'] = changed
        if changed:
            unit['status'] = 'pending'
        if unit['status'] == 'pending':
            pending.append(unit['id'])
    result.update(version=hashlib.sha256(raw).hexdigest(), pending=pending)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, default=tasks.VAULT)
    sub = parser.add_subparsers(dest='command', required=True)
    search = sub.add_parser('search')
    search.add_argument('query')
    search.add_argument('--scope', default=None, help='検索の範囲（記憶フォルダからの相対パス。省略すると仕事のフォルダ）')
    search.add_argument('--limit', type=int, default=10)
    search.add_argument('--include-inactive', action='store_true', help='廃止した記憶も確認する')
    final = sub.add_parser('finish')
    final.add_argument('request', type=Path)
    check = sub.add_parser('checkpoint')
    check.add_argument('state', type=Path)
    check.add_argument('--save', type=Path)
    check.add_argument('--expected', help='更新前のversion。新規作成は省略')
    args = parser.parse_args()
    if args.command == 'search':
        result = search_memory(args.vault, args.query, args.scope, args.limit, args.include_inactive)
    elif args.command == 'finish':
        result = finish(args.vault, json.loads(args.request.read_text(encoding='utf-8-sig')))
    else:
        result = checkpoint(args.state, json.loads(args.save.read_text(encoding='utf-8-sig')), args.expected) if args.save else resume(args.state)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    work_config.friendly_errors()
    main()
