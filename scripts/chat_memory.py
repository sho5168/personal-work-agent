"""Queue chat events for incremental memory review without copying conversations.

The conversation source depends on the host (work_config.host(): claude-code or codex); see work_host.py.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

if not Path(__file__).with_name("checked_storage.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from checked_storage import lock, write_checked
import work_config
import work_host


EVENTS = {"Stop", "Interrupt", "History"}
ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scope(config, cwd):
    path = project_path(cwd)
    if not path.is_absolute():
        return False
    return any(path.is_relative_to(project_path(root)) for root in config["projects"])


def project_path(value):
    if os.name == "nt":
        if value.upper().startswith("\\\\?\\UNC\\"):
            value = "\\\\" + value[8:]
        elif value.startswith("\\\\?\\"):
            value = value[4:]
    path = Path(value)
    return path.resolve() if path.is_absolute() else path


def queue(config):
    vault = Path(config["vault"])
    if not vault.is_absolute() or not vault.is_dir():
        raise ValueError("記憶フォルダが見つかりません")
    return vault / work_config.rel("chat_queue", vault)


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def record(config, payload):
    return record_event(config, payload)[0]


def record_event(config, payload):
    event = payload["hook_event_name"]
    if event not in EVENTS:
        raise ValueError("未対応のイベントです")
    if not scope(config, payload["cwd"]):
        return None, False
    chat = payload["session_id"]
    turn = payload["turn_id"]
    if any(not isinstance(value, str) or not ID.fullmatch(value) for value in (chat, turn)):
        raise ValueError("チャットまたは応答回のIDが無効です")
    if chat in config.get("exclude_chats", []):
        return None, False
    category = "Interrupt" if event == "Interrupt" else "Stop"
    key = sha256(f"{chat}\n{turn}\n{category}".encode()).hexdigest()
    root = queue(config)
    path = root / f"{key}.json"
    with lock(root / f"{key}.lock"):
        created = not path.exists()
        if created:
            write_checked(path, encode({
                "id": key, "chat": chat, "turn": turn, "event": event,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }), None)
    return key, created


def scan(config, home):
    root = queue(config)
    cursor = root / "scan.state"
    with lock(root / "scan.lock"):
        original = cursor.read_bytes() if cursor.exists() else None
        now = int(datetime.now(timezone.utc).timestamp())
        previous = json.loads(original) if original else now
        # Overlap catches index updates that arrived after the preceding scan.
        since = min(previous, now) - 86400
        rows, notes = work_host.scan_turns(since, now, home)
        matched = created = 0
        for row in rows:
            key, added = record_event(config, {
                "session_id": row["thread_id"], "turn_id": row["turn_id"], "cwd": row["cwd"],
                "hook_event_name": "Interrupt" if row["status"] == "interrupted" else "History",
            })
            matched += key is not None
            created += added
        write_checked(cursor, encode(now), sha256(original).hexdigest() if original else None)
    return {"matched": matched, "new": created, "duplicates": matched - created,
            "since": since, "until": now, "host": work_host.name(), "notes": notes}


def event_path(root, key):
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("記録IDが無効です")
    return root / f"{key}.json"


def evidence(config, home, key):
    item = read(event_path(queue(config), key))
    row = work_host.turn_evidence(item["chat"], item["turn"], home)
    if (row is None or not isinstance(row["cwd"], str) or not scope(config, row["cwd"])
            or item["chat"] in config.get("exclude_chats", [])):
        raise ValueError("対象の応答回を読み取れません")

    def excerpt(text):
        if not text:
            return None
        return {"text": text[:6000], "truncated": len(text) > 6000}

    return {**item, "status": row["status"], "user": excerpt(row["user_text"]),
            "assistant": excerpt(row["assistant_text"])}


def pending(root, limit, after=None):
    items, unreadable = [], []
    last_review = None
    for path in sorted(root.glob("*.json")):
        try:
            item = read(path)
            if item["id"] != path.stem or not re.fullmatch(r"[0-9a-f]{64}", path.stem):
                raise ValueError("記録IDとファイル名が一致しません")
            datetime.fromisoformat(item["recorded_at"])
            if "review" not in item:
                items.append(item)
            elif item.get("reviewed_at"):
                reviewed = datetime.fromisoformat(item["reviewed_at"])
                last_review = max(last_review, reviewed) if last_review else reviewed
        except (OSError, ValueError, TypeError, KeyError) as error:
            unreadable.append({"file": path.name, "error": type(error).__name__})
    items.sort(key=lambda item: (item["recorded_at"], item["id"]))
    oldest = items[0]["recorded_at"] if items else None
    total = len(items)
    if after:
        anchor = read(event_path(root, after))
        items = [item for item in items
                 if (item["recorded_at"], item["id"]) > (anchor["recorded_at"], anchor["id"])]
    try:
        last_scan = datetime.fromtimestamp(read(root / "scan.state"), timezone.utc).isoformat()
        scan_status = "ok"
    except FileNotFoundError:
        last_scan, scan_status = None, "never"
    except (OSError, ValueError, TypeError, OverflowError):
        last_scan, scan_status = None, "unreadable"
    return {"pending": items[:limit], "remaining": max(0, len(items) - limit),
            "total_pending": total, "oldest_pending": oldest,
            "unreadable_count": len(unreadable), "unreadable": unreadable[:limit],
            "last_successful_scan": last_scan, "scan_cursor_status": scan_status,
            "last_successful_review": last_review.isoformat() if last_review else None}


def review(root, key, disposition):
    path = event_path(root, key)
    with lock(root / f"{key}.lock"):
        original = path.read_bytes()
        item = json.loads(original)
        if "review" in item:
            if item["review"] != disposition:
                raise ValueError("すでに別の判定で確認済みです")
            return item
        item["review"] = disposition
        item["reviewed_at"] = datetime.now(timezone.utc).isoformat()
        write_checked(path, encode(item), sha256(original).hexdigest())
    return item


def hook(config_path):
    """フックの入口。どんな失敗でも会話を止めない（常に {} を出して正常終了）。"""
    try:
        path = config_path or work_host.followup_config()
        if path.is_file():
            payload = json.load(sys.stdin)
            if isinstance(payload, dict):
                payload["turn_id"] = work_host.current_turn_id(payload)
                record(read(path), payload)
    except Exception:
        pass
    print("{}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="既定は host の設定フォルダの work-followup-memory.json")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("hook")
    scanner = commands.add_parser("scan")
    scanner.add_argument("--home", "--codex-home", dest="home", type=Path, help="host の設定フォルダ（既定は host ごと）")
    reader = commands.add_parser("evidence")
    reader.add_argument("id")
    reader.add_argument("--home", "--codex-home", dest="home", type=Path, help="host の設定フォルダ（既定は host ごと）")
    listing = commands.add_parser("pending")
    listing.add_argument("--limit", type=int, default=60)
    listing.add_argument("--after")
    mark = commands.add_parser("review")
    mark.add_argument("id")
    mark.add_argument("disposition", choices=("saved", "no-change"))
    args = parser.parse_args()
    if args.command == "hook":
        hook(args.config)
        return
    try:
        config = read(args.config or work_host.followup_config())
        if args.command == "scan":
            result = scan(config, args.home)
        elif args.command == "evidence":
            result = evidence(config, args.home, args.id)
        elif args.command == "pending":
            if args.limit < 1:
                parser.error("--limit must be positive")
            result = pending(queue(config), args.limit, args.after)
        else:
            result = review(queue(config), args.id, args.disposition)
    except work_host.HostError as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
