"""チャットの点検待ちの確認（一覧・証拠・確認済みの印）。履歴は読むだけで、記録の書き換えは確認済みの印だけ。

- evidence: 応答回の本文の抜粋（最大6000字）を履歴から読む。対象外の作業フォルダ・除外したチャットは読まない。
- pending: まだ確認していない（または改善が保留の）記録を古い順に返す。壊れた記録は数えて報告する。
- review: 確認済みの印（saved・no-change）と改善の判定を、記録に付ける。同じ判定の繰り返しは何もしない。
- 置き場・設定の読み込みは chat_queue.py、記録は chat_events.py、週の点検は chat_weekly.py。
"""
import json
import re
from datetime import datetime, timezone
from hashlib import sha256

from checked_storage import lock, write_checked
from chat_queue import ID, encode, event_path, open_history, queue, read, scope


def evidence(config, home, key):
    """記録IDの応答回について、利用者と返答の本文の抜粋（最大6000字）を履歴から読む。"""
    item = read(event_path(queue(config), key))
    with open_history(home) as database:
        row = database.execute("""
            SELECT s.cwd, t.status, u.item_json, f.item_json
            FROM thread_turns t JOIN s.threads s ON s.id = t.thread_id
            LEFT JOIN thread_items u ON u.thread_id = t.thread_id AND u.item_id = t.first_user_item_id
            LEFT JOIN thread_items f ON f.thread_id = t.thread_id AND f.item_id = t.final_agent_item_id
            WHERE t.thread_id = ? AND t.turn_id = ?
        """, (item["chat"], item["turn"])).fetchone()
    if row is None or not scope(config, row[0]) or item["chat"] in config.get("exclude_chats", []):
        raise ValueError("対象の応答回を読み取れません")

    def excerpt(raw):
        if not raw:
            return None
        message = json.loads(raw)
        text = message.get("text") or "\n".join(
            part["text"] for part in message.get("content", [])
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
        return {"text": text[:6000], "truncated": len(text) > 6000}

    _, status, user, assistant = row
    return {**item, "status": status, "user": excerpt(user), "assistant": excerpt(assistant)}


def pending(root, limit, after=None):
    """未確認（または改善が保留）の記録を古い順に返す。after はその記録IDより後だけ。"""
    items, unreadable = [], []
    last_review = None
    for path in sorted(root.glob("*.json")):
        try:
            item = read(path)
            if item["id"] != path.stem or not re.fullmatch(r"[0-9a-f]{64}", path.stem):
                raise ValueError("記録IDとファイル名が一致しません")
            datetime.fromisoformat(item["recorded_at"])
            if not all(isinstance(item.get(k), str) and ID.fullmatch(item[k]) for k in ("chat", "turn")):
                raise ValueError("チャットまたは応答回のIDが無効です")
            if "review" not in item or item.get("improvement") == "pending":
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
        anchor_path = event_path(root, after)
        if not anchor_path.is_file():
            raise ValueError("--after の記録IDが見つかりません")
        anchor = read(anchor_path)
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


def review(root, key, disposition, improvement=None, reference=None):
    """記録に確認済みの印（と改善の判定）を付ける。付けた記録を返す。"""
    if improvement not in (None, "none", "observed", "pending"):
        raise ValueError("改善判定が無効です")
    if improvement == "observed" and not (reference and reference.strip()):
        raise ValueError("改善の観測を保存した参照先が必要です")
    if reference and improvement != "observed":
        raise ValueError("参照先は観測登録時に指定してください")
    path = event_path(root, key)
    with lock(root / f"{key}.lock"):
        original = path.read_bytes()
        item = json.loads(original)
        if "review" in item:
            if item["review"] != disposition:
                raise ValueError("すでに別の判定で確認済みです")
            if improvement is None or (item.get("improvement") == improvement
                                       and item.get("improvement_ref") == reference):
                return item
            if item.get("improvement") not in (None, "pending"):
                raise ValueError("すでに別の改善判定で確認済みです")
        if improvement is not None:
            item["improvement"] = improvement
            if reference:
                item["improvement_ref"] = reference
        item["review"] = disposition
        item.setdefault("reviewed_at", datetime.now(timezone.utc).isoformat())
        write_checked(path, encode(item), sha256(original).hexdigest())
    return item
