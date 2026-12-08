"""Queue chat events for incremental memory review without copying conversations.

記録の置き場は、記憶フォルダの裏方の置き場 .agent/chat-changes/（プラグインの既定 .agent/ に揃える）。
記憶フォルダは、プラグインの設定（work_config: 環境変数 WORK_AGENT_VAULT か設定ファイルの "vault"）を使う。
work-followup-memory.json の "vault" は省略できる。書くときはプラグインの記憶フォルダと同じ場所にする（違えば止める）。
hook サブコマンドは、どの失敗でも会話を止めない（"{}" を出して終了コード 0 で終わる）。
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

from checked_storage import lock, write_checked
import vault_names
import work_config


CONFIG = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "work-followup-memory.json"
EVENTS = {"Stop", "Interrupt", "History"}
ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scope(config, cwd):
    if not isinstance(cwd, str) or not cwd:
        return False
    path = project_path(cwd)
    if not path.is_absolute():
        return False
    projects = config.get("projects")
    if not isinstance(projects, list):
        return False
    return any(isinstance(root, str) and path.is_relative_to(project_path(root)) for root in projects)


def project_path(value):
    if os.name == "nt":
        if value.upper().startswith("\\\\?\\UNC\\"):
            value = "\\\\" + value[8:]
        elif value.startswith("\\\\?\\"):
            value = value[4:]
    path = Path(value)
    return path.resolve() if path.is_absolute() else path


def vault_of(config):
    """記憶フォルダ。プラグインの設定を正とし、この設定の "vault" は同じ場所のときだけ受け付ける。"""
    try:
        plugin = work_config.vault_path()
    except work_config.VaultNotConfigured:
        plugin = None
    configured = config.get("vault")
    if configured is not None and not (isinstance(configured, str) and configured.strip()):
        raise ValueError("設定の vault が無効です")
    vault = Path(configured).expanduser() if configured else plugin
    if vault is None or not vault.is_absolute() or not vault.is_dir():
        raise ValueError("エージェント記憶フォルダが見つかりません")
    if plugin is not None and configured and plugin.expanduser().resolve() != vault.resolve():
        raise ValueError("work-followup-memory.json の vault がプラグインの記憶フォルダと食い違っています")
    return vault


def queue(config):
    root = vault_names.agent_path(vault_of(config), "chat-changes")
    if root is None:
        raise ValueError("記憶フォルダの裏方の置き場（.agent/）を使えません")
    return root


def turn_key(chat, turn):
    """応答回ごとの記録ID。どのイベント（Stop・Interrupt・履歴の走査）から来ても同じ応答回は同じID。"""
    return sha256(f"{chat}\n{turn}".encode()).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def record(config, payload):
    return record_event(config, payload)[0]


def record_event(config, payload):
    if not isinstance(payload, dict):
        raise ValueError("フックの入力が無効です")
    event = payload.get("hook_event_name")
    if event not in EVENTS:
        raise ValueError("未対応のイベントです")
    if not scope(config, payload.get("cwd")):
        return None, False
    chat = payload.get("session_id")
    turn = payload.get("turn_id")
    if turn is None:
        # 入力に応答回のIDが無い入口では記録しない（取りこぼしは scan が履歴から拾う）
        return None, False
    if any(not isinstance(value, str) or not ID.fullmatch(value) for value in (chat, turn)):
        raise ValueError("チャットまたは応答回のIDが無効です")
    if chat in config.get("exclude_chats", []):
        return None, False
    key = turn_key(chat, turn)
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


def open_history(home):
    history = (home / "thread_history_1.sqlite").resolve().as_uri() + "?mode=ro"
    threads = (home / "state_5.sqlite").resolve().as_uri() + "?mode=ro"
    database = sqlite3.connect(history, uri=True)
    try:
        database.execute("ATTACH DATABASE ? AS s", (threads,))
    except sqlite3.Error:
        database.close()
        raise
    return closing(database)


def scan(config, home):
    root = queue(config)
    cursor = root / "scan.state"
    with lock(root / "scan.lock"):
        original = cursor.read_bytes() if cursor.exists() else None
        now = int(datetime.now(timezone.utc).timestamp())
        previous = json.loads(original) if original else now
        # Overlap catches index updates that arrived after the preceding scan.
        since = min(previous, now) - 86400
        with open_history(home) as database:
            rows = database.execute("""
                SELECT t.thread_id, t.turn_id, t.status, s.cwd
                FROM thread_turns t JOIN s.threads s ON s.id = t.thread_id
                WHERE t.completed_at >= ? AND t.completed_at < ?
                    AND t.status IN ('completed', 'failed', 'interrupted')
                    AND (t.root_turn_id IS NULL OR t.root_turn_id = t.turn_id)
                    AND s.source NOT LIKE '%guardian%'
                    AND (s.thread_source IS NULL OR s.thread_source = 'user')
            """, (since, now)).fetchall()
        matched = created = 0
        for chat, turn, status, cwd in rows:
            key, added = record_event(config, {
                "session_id": chat, "turn_id": turn, "cwd": cwd,
                "hook_event_name": "Interrupt" if status == "interrupted" else "History",
            })
            matched += key is not None
            created += added
        write_checked(cursor, encode(now), sha256(original).hexdigest() if original else None)
    return {"matched": matched, "new": created, "duplicates": matched - created,
            "since": since, "until": now}


def event_path(root, key):
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("記録IDが無効です")
    return root / f"{key}.json"


def evidence(config, home, key):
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


def weekly(config, home, until, offset, limit):
    """Read original user turns, including turns never received by the hooks."""
    start = until - 7 * 86400
    sql = """
        SELECT t.thread_id, t.turn_id, s.cwd, t.status, u.item_json
        FROM thread_turns t JOIN s.threads s ON s.id=t.thread_id
        LEFT JOIN thread_items u ON u.thread_id=t.thread_id AND u.item_id=t.first_user_item_id
        WHERE t.completed_at >= ? AND t.completed_at < ?
          AND (t.root_turn_id IS NULL OR t.root_turn_id=t.turn_id)
          AND s.source NOT LIKE '%guardian%'
          AND (s.thread_source IS NULL OR s.thread_source='user')
        ORDER BY t.completed_at, t.thread_id, t.turn_id"""
    root = queue(config)
    rows = []
    total = 0
    with open_history(home) as database:
        for chat, turn, cwd, status, raw in database.execute(sql, (start, until)):
            if not cwd or not scope(config, cwd) or chat in config.get("exclude_chats", []):
                continue
            total += 1
            if not offset < total <= offset + limit:
                continue
            path = event_path(root, turn_key(chat, turn))
            daily = read(path) if path.exists() else {}
            message = json.loads(raw) if raw else {}
            text = message.get("text") or "\n".join(
                part["text"] for part in message.get("content", [])
                if isinstance(part, dict) and isinstance(part.get("text"), str))
            rows.append({"chat": chat, "turn": turn, "user": text[:1200],
                         "truncated": len(text) > 1200, "review": daily.get("review"),
                         "improvement": daily.get("improvement"),
                         "reference": daily.get("improvement_ref")})
    return {"since": start, "until": until, "total": total, "turns": rows,
            "next_offset": offset + limit if offset + limit < total else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("hook")
    scanner = commands.add_parser("scan")
    scanner.add_argument("--codex-home", type=Path, default=CONFIG.parent)
    reader = commands.add_parser("evidence")
    reader.add_argument("id")
    reader.add_argument("--codex-home", type=Path, default=CONFIG.parent)
    listing = commands.add_parser("pending")
    listing.add_argument("--limit", type=int, default=60)
    listing.add_argument("--after")
    mark = commands.add_parser("review")
    mark.add_argument("id")
    mark.add_argument("disposition", choices=("saved", "no-change"))
    mark.add_argument("--improvement", choices=("none", "observed", "pending"), required=True)
    mark.add_argument("--reference")
    audit = commands.add_parser("weekly")
    audit.add_argument("--codex-home", type=Path, default=CONFIG.parent)
    audit.add_argument("--until", type=int, default=None)
    audit.add_argument("--offset", type=int, default=0)
    audit.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()
    if args.command == "hook":
        return hook(args.config)
    try:
        result = run(parser, args)
    except (ValueError, OSError, KeyError, TypeError, sqlite3.Error) as error:
        sys.stderr.write(f"エラー: {error}\n")
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


def hook(config_path):
    """Stop・Interrupt のフック。どの失敗でも会話を止めない（"{}" を出して 0 で終わる）。"""
    try:
        if config_path.is_file():
            config = read(config_path)
            if isinstance(config, dict):
                record(config, json.load(sys.stdin))
    except Exception:
        pass
    try:
        print("{}")
        sys.stdout.flush()
    except Exception:
        pass
    return 0


def run(parser, args):
    config = read(args.config)
    if not isinstance(config, dict):
        raise ValueError("設定ファイルが無効です")
    if args.command == "scan":
        result = scan(config, args.codex_home)
    elif args.command == "evidence":
        result = evidence(config, args.codex_home, args.id)
    elif args.command == "pending":
        if args.limit < 1:
            parser.error("--limit must be positive")
        result = pending(queue(config), args.limit, args.after)
    elif args.command == "weekly":
        if args.offset < 0 or args.limit < 1 or (args.offset and args.until is None):
            parser.error("続きのページは同じ --until と正の --limit を指定してください")
        until = args.until if args.until is not None else int(datetime.now(timezone.utc).timestamp())
        result = weekly(config, args.codex_home, until, args.offset, args.limit)
    else:
        result = review(queue(config), args.id, args.disposition, args.improvement, args.reference)
    return result


if __name__ == "__main__":
    try:
        code = main()
    except SystemExit as error:   # argparse の使い方の誤り（hook では起きない）
        code = error.code if isinstance(error.code, int) else 2
    except Exception:
        code = 0 if "hook" in sys.argv[1:] else 1
    try:
        sys.stdout.flush()
    except Exception:
        pass
    os._exit(code or 0)
