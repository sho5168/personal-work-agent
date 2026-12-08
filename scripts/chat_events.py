"""チャットの記録と履歴の走査（点検待ちの置き場へ、応答回ごとの印を1件ずつ足す）。会話の全文は写さない。

- hook: Stop・Interrupt のフックの入口。どの失敗でも会話を止めない（"{}" を出して終了コード 0 で終わる）。
- scan: 履歴から、フックが受け取れなかった応答回を拾い直す。
- 置き場・設定の読み込みは chat_queue.py、点検は chat_review.py。
"""
import json
import sys
from datetime import datetime, timezone
from hashlib import sha256

from checked_storage import lock, write_checked
from chat_queue import EVENTS, ID, encode, open_history, queue, read, scope, turn_key


def record(config, payload):
    """フックの入力を点検待ちに1件足す。足した記録のID（足さなければ None）を返す。"""
    return record_event(config, payload)[0]


def record_event(config, payload):
    """(記録ID, 新しく作ったか)。対象外・IDの無い入力は (None, False)。"""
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

def scan(config, home):
    """履歴の最近の応答回を点検待ちへ足す（すでにあるものは数えるだけ）。前回の走査から1日分は重ねて読む。"""
    root = queue(config)
    cursor = root / "scan.state"
    with lock(root / "scan.lock"):
        original = cursor.read_bytes() if cursor.exists() else None
        now = int(datetime.now(timezone.utc).timestamp())
        previous = json.loads(original) if original else now
        # 前回の走査のあとに届いた索引の更新を拾うため、1日分は重ねて読む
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


def hook_payload(config_path, payload):
    """Stop・Interrupt のフックの入力（payload。dict）を点検待ちへ足す。設定ファイルが無い・対象外のときは何もしない。失敗は呼ぶ側が飲み込む。"""
    if config_path.is_file():
        config = read(config_path)
        if isinstance(config, dict):
            record(config, payload)


def hook(config_path):
    """Stop・Interrupt のフック。どの失敗でも会話を止めない（"{}" を出して 0 で終わる）。"""
    try:
        if config_path.is_file():
            hook_payload(config_path, json.load(sys.stdin))
    except Exception:
        pass
    try:
        print("{}")
        sys.stdout.flush()
    except Exception:
        pass
    return 0
