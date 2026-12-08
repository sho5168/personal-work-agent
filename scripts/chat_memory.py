"""チャットの出来事を点検待ちに足し、増えた分だけ記憶へ見直す入口（会話の全文は写さない）。

    python scripts/chat_memory.py hook                       # Stop・Interrupt のフック（どの失敗でも会話を止めない）
    python scripts/chat_memory.py scan | pending | evidence <ID> | review <ID> ... | weekly

- 中身は1つの仕事ずつに分かれている: 置き場の土台 chat_queue.py、記録と走査 chat_events.py（hook・scan）、
  点検 chat_review.py（pending・evidence・review）、週の点検 chat_weekly.py（weekly）。このファイルは、サブコマンドを振り分ける入口で、
  これまでの名前（chat_memory.record_event・turn_key・vault_of など）もそのまま使える。
- 記録の置き場は、記憶フォルダの裏方の置き場 .agent/chat-changes/。記憶フォルダは、プラグインの設定（work_config）を使う。
- hook サブコマンドは、どの失敗でも会話を止めない（"{}" を出して終了コード 0 で終わる）。
"""
import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from chat_queue import (EVENTS, ID, encode, event_path, open_history, project_path, queue, read, scope,  # noqa: F401
                        turn_key, vault_of)
from chat_events import hook, record, record_event, scan  # noqa: F401
from chat_review import evidence, pending, review  # noqa: F401
from chat_weekly import weekly  # noqa: F401

CONFIG = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "work-followup-memory.json"


CONTRACT = 'chat_memory/1'   # scan・pending・evidence・review・weekly の JSON の名札（hook は対象外。docs/contracts.md）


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
    if isinstance(result, dict):
        result = dict(contract=CONTRACT, **result)
    print(json.dumps(result, ensure_ascii=False))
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
