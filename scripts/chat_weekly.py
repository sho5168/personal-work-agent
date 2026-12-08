"""チャットの週の点検（直近1週間の利用者の発言を、フックが受け取れなかった分も含めて履歴から読む）。読み取り専用。

- 点検待ちの記録（chat_events.py が足し、chat_review.py が確認する）の確認状況を、各発言に添える。
- 続きは同じ --until と offset で読む。置き場・設定の読み込みは chat_queue.py。
"""
import json

from chat_queue import event_path, open_history, queue, read, scope, turn_key


def weekly(config, home, until, offset, limit):
    """直近1週間の利用者の元の発言（フックが受け取れなかった応答回も含む）を、offset から limit 件読む。"""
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
