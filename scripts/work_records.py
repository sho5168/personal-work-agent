"""Prepare and apply a versioned task or memory change."""
import argparse
import hashlib
import json
from pathlib import Path

from agent_workflow import digest, finish, inside
from task_memory import save_task, snapshot
import agent_config
import vault_format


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
        backups = inside(vault, agent_config.rel("task_backups", vault))
        return save_task(path, backups, change["edit"])
    raise ValueError("未対応の変更です")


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
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
