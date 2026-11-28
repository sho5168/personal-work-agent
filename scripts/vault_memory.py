"""List changed history notes; acknowledge them only after verified consolidation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import work_config
from datetime import datetime, timezone


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(vault):
    business = vault / work_config.rel("business_root", vault)
    if not business.is_dir():
        raise ValueError("業務フォルダ（%s）がありません" % work_config.rel("business_root", vault))
    result = {}
    for path in sorted(business.rglob("*.md")):
        relative = path.relative_to(vault)
        if path.name == "_索引.md" or "学び" in relative.parts:
            continue
        if "履歴" not in relative.parts and not re.match(r"\d{4}-\d{2}-\d{2}_", path.name):
            continue
        if not path.resolve().is_relative_to(vault.resolve()):
            raise ValueError(f"記憶フォルダ外へのリンク: {relative}")
        result[relative.as_posix()] = digest(path)
    return result


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run(vault, action, reviewed=None):
    state_dir = vault / work_config.rel("memory_review", vault)
    state = state_dir / "状態.json"
    pending = state_dir / "候補.json"
    current = inventory(vault)
    if action == "init":
        if state.exists():
            raise ValueError("初期化済みです。既存状態は保持します")
        save(state, {"files": current, "checked_at": datetime.now(timezone.utc).isoformat()})
        return {"initialized": len(current)}
    previous = json.loads(state.read_text(encoding="utf-8"))
    if action == "scan":
        changes = {key: value for key, value in current.items() if previous["files"].get(key) != value}
        removed = sorted(set(previous["files"]) - set(current))
        save(pending, {"state_hash": digest(state), "files": changes, "removed": removed})
        return {"changed": list(changes), "removed": removed, "snapshot": str(pending)}
    snapshot = json.loads(pending.read_text(encoding="utf-8"))
    selected = set(reviewed or [])
    if not selected or not selected <= (set(snapshot["files"]) | set(snapshot["removed"])):
        raise ValueError("commitには候補内の確認済み相対パスを--reviewedで指定してください")
    if digest(state) != snapshot["state_hash"]:
        raise ValueError("別の実行が状態を更新しました。再走査してください")
    for key, expected in snapshot["files"].items():
        if key in selected and current.get(key) != expected:
            raise ValueError(f"整理中に履歴が変更されました。未処理のまま保持します: {key}")
    if any(key in current for key in selected & set(snapshot["removed"])):
        raise ValueError("消失候補が再出現しました。再走査してください")
    confirmed = {key: value for key, value in snapshot["files"].items() if key in selected}
    removed = selected & set(snapshot["removed"])
    previous["files"].update(confirmed)
    for key in removed:
        previous["files"].pop(key, None)
    previous["checked_at"] = datetime.now(timezone.utc).isoformat()
    save(state, previous)
    # 状態保存後に中断しても、次回scanで未処理分を復元できる。
    snapshot["files"] = {key: value for key, value in snapshot["files"].items() if key not in selected}
    snapshot["removed"] = [key for key in snapshot["removed"] if key not in selected]
    snapshot["state_hash"] = digest(state)
    save(pending, snapshot)
    return {"acknowledged": len(confirmed), "removed_reviewed": len(removed),
            "remaining": len(snapshot["files"]) + len(snapshot["removed"])}


def self_test():
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder)
        base = vault / work_config.rel("business_root", vault) / "案件" / "共通"
        base.mkdir(parents=True)
        legacy = base / "2026-10-24_旧記録.md"
        legacy.write_text("既存", encoding="utf-8")
        run(vault, "init")
        assert run(vault, "scan")["changed"] == []
        history = base / "履歴" / "2026-10-24_実行.md"
        history.parent.mkdir()
        history.write_text("確認", encoding="utf-8")
        history_key = history.relative_to(vault).as_posix()
        learning = base / "学び" / "2026-10-24_知識.md"
        learning.parent.mkdir()
        learning.write_text("知識", encoding="utf-8")
        assert len(run(vault, "scan")["changed"]) == 1
        history.write_text("同時更新", encoding="utf-8")
        try:
            run(vault, "commit", [history_key])
        except ValueError:
            pass
        else:
            raise AssertionError("同時更新を見逃しました")
        assert len(run(vault, "scan")["changed"]) == 1
        run(vault, "commit", [history_key])
        assert run(vault, "scan")["changed"] == []
        legacy.unlink()
        assert len(run(vault, "scan")["removed"]) == 1
        run(vault, "commit", [legacy.relative_to(vault).as_posix()])
        assert run(vault, "scan")["removed"] == []
        assert history.read_text(encoding="utf-8") == "同時更新"
        other = history.with_name("2026-10-25_未処理.md")
        history.write_text("更新", encoding="utf-8")
        other.write_text("未処理", encoding="utf-8")
        other_key = other.relative_to(vault).as_posix()
        run(vault, "scan")
        state = vault / work_config.rel("memory_review", vault) / "状態.json"
        before = digest(state)
        for invalid in (None, ["候補外.md"]):
            try:
                run(vault, "commit", invalid)
            except ValueError:
                pass
            else:
                raise AssertionError("未確認の一括commitを許可しました")
            assert digest(state) == before
        other.write_text("処理待ち中に更新", encoding="utf-8")
        assert run(vault, "commit", [history_key]) == {
            "acknowledged": 1, "removed_reviewed": 0, "remaining": 1}
        assert run(vault, "scan")["changed"] == [other_key]
        run(vault, "commit", [other_key])
        assert run(vault, "scan")["changed"] == []
        history.write_text("連続確定1", encoding="utf-8")
        other.write_text("連続確定2", encoding="utf-8")
        run(vault, "scan")
        assert run(vault, "commit", [history_key])["remaining"] == 1
        assert run(vault, "commit", [other_key])["remaining"] == 0
        assert run(vault, "scan")["changed"] == []
    return {"self_test": "passed"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "scan", "commit", "self-test"])
    parser.add_argument("--vault", type=Path)
    parser.add_argument("--reviewed", action="append", help="確認済み候補の記憶フォルダ相対パス。複数指定可")
    args = parser.parse_args()
    if args.action != "self-test" and args.vault is None:
        parser.error("--vault が必要です")
    result = self_test() if args.action == "self-test" else run(args.vault, args.action, args.reviewed)
    if args.action == "scan":
        from memory_quality import audit, retrieval_check
        quality = audit(args.vault, result['changed'])
        result['integrity'] = dict(checked=len(quality['checked']), uninspected=quality['uninspected'],
                                 issue_notes=len(quality['issues']), new_or_changed=len(quality['new_or_changed']),
                                 resolved=len(quality['resolved']), report=str(args.vault/work_config.rel('memory_review', args.vault)/'整合結果.json'))
        cases = args.vault/work_config.rel('memory_search', args.vault)/'検索ケース.json'
        if cases.exists():
            retrieval = retrieval_check(args.vault, json.loads(cases.read_text(encoding='utf-8-sig')))
            save(args.vault/work_config.rel('memory_search', args.vault)/'検索結果.json', retrieval)
            result['retrieval'] = retrieval
        else:
            result['retrieval'] = dict(status='NOT_CONFIGURED')
        from memory_dreaming import prepare
        result['dreaming'] = prepare(args.vault)
    print(json.dumps(result, ensure_ascii=False))
    if result.get('retrieval', {}).get('status') == 'FAIL':
        raise SystemExit(1)
