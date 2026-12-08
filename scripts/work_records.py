"""作業の記録（ノート・タスク）の保存。版つきの変更を「準備（prepare）→ 承認 → 適用（apply）」で行い、
ノートと索引・タスクをまとめて確定する finish もここ（途中で失敗しても同じ要求でやり直せる）。

    python scripts/work_records.py prepare --vault <記憶フォルダ> <要求JSON>
    python scripts/work_records.py apply --vault <記憶フォルダ> --approval <承認の印> <準備の結果JSON>

finish の呼び出しは agent_workflow.py の finish からも同じ（互換の入口。docs/compat.md）。検索は memory_quality.py、チェックポイントは work_checkpoint.py。
"""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

import task_memory as tasks
from checked_storage import digest, lock, write_checked
from task_memory import save_task, snapshot
import agent_paths
import vault_format


def inside(root, name):
    """記憶フォルダの中のパスにする（.. や symlink も解決して確認）。外なら ValueError。"""
    path = (Path(root) / name).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError('保存先が記憶フォルダ外です')
    return path


def finish(vault, request):
    """ノートと指定された索引・タスクを、ロックを取って確定する。"""
    vault_format.ensure_writable(vault)   # 新しい形式の記憶フォルダには書かない（ロックのフォルダも作らない）
    with lock(Path(vault) / agent_paths.rel('memory_batch', vault) / '.lock'):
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
    journal = vault / agent_paths.rel('memory_batch', vault) / (key + '.json')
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
    source = vault / agent_paths.rel('task_list', vault)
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
    backup = vault / agent_paths.rel('memory_backups', vault) / tasks.now_local().strftime('%Y%m%d_%H%M%S_%f') / key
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
        tasks.save_task(source, vault / agent_paths.rel('task_backups', vault), task)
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


def fingerprint(change):
    data = json.dumps(change, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def prepare(vault, request):
    change = {"vault": str(vault), "kind": request["kind"]}
    if request["kind"] == "note":
        path = inside(vault, request["path"])
        if path.suffix != ".md" or not request["content"].strip():
            raise ValueError("記憶の保存先とMarkdown本文を確認してください")
        change["note"] = {"path": path.relative_to(vault).as_posix(),
                          "expected": digest(path), "content": request["content"]}
    elif request["kind"] == "task":
        path = Path(request["path"])
        if not path.is_absolute():
            raise ValueError("タスク一覧の絶対パスを指定してください")
        path = inside(vault, path)  # note と同じく記憶フォルダの外は不可（.. や symlink も解決して確認）
        _, current = snapshot(path)
        values = {field: request["edit"][field]
                  for field in ("id", "title", "status", "priority", "due", "project", "source")}
        if "completed_on" in request["edit"]:
            values["completed_on"] = request["edit"]["completed_on"]
        values["version"] = current["version"]
        if values["id"] is not None:
            existing = next((t for t in current["tasks"] if t["id"] == values["id"]), None)
            if existing is None:
                raise ValueError("指定のタスクIDが見つかりません")
            if "completed_on" not in values and (values["status"] != "done" or existing["status"] != "done"):
                values["completed_on"] = None
            change["before"] = existing
        change.update(path=str(path), edit=values)
    else:
        raise ValueError("記憶またはタスクの変更を指定してください")
    return {"change": change, "approval": fingerprint(change)}


def apply(vault, change, approved):
    if change["vault"] != str(vault) or fingerprint(change) != approved:
        raise ValueError("承認時の保存先または変更内容と一致しません")
    vault_format.ensure_writable(vault)   # 新しい形式の記憶フォルダには書かない
    if change["kind"] == "note":
        return finish(vault, {"note": change["note"]})
    if change["kind"] == "task":
        raw = Path(change["path"])
        if not raw.is_absolute():
            raise ValueError("タスク一覧の絶対パスを指定してください")
        if raw.is_symlink():
            raise ValueError("リンクのタスク一覧には保存しません")
        path = inside(vault, raw)
        backups = inside(vault, agent_paths.rel("task_backups", vault))
        return save_task(path, backups, change["edit"])
    raise ValueError("未対応の変更です")


CONTRACT = 'work_records/1'   # prepare・apply の JSON の名札（docs/contracts.md）


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare", "apply"))
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--approval")
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        if not args.vault.is_absolute() or not args.vault.is_dir():
            raise ValueError("記憶フォルダの絶対パスを指定してください")
        vault = args.vault.resolve()
        request = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = (prepare(vault, request) if args.operation == "prepare"
                  else apply(vault, request["change"], args.approval))
        print(json.dumps(dict(contract=CONTRACT, **result), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
