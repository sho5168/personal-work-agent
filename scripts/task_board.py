"""正本を直接読むローカルのタスク画面と、タスクを JSON で読み書きする道具。

JSON の道具（--list・--query・--project・--status・--due・--save）はここ、画面（--port・--open の HTTP サーバー）は task_board_server.py。
予定は、スクリプトが外部サービスを呼ばない。手順書（エージェント）が接続先から予定を読み、
JSON ファイル（既定は記憶フォルダの calendar_events。形式は task_board_server.calendar_file の説明）に置いたものを読む。
"""
import argparse
import json
import sys
import webbrowser
from datetime import date
from pathlib import Path

import task_memory
import work_config
# 画面の部分は task_board_server.py へ移した。これまでの名前（task_board.make_server など）のまま使える
from task_board_server import (BodyLinks, calendar_file, calendar_label, default_calendar_reader, event_shortcut,  # noqa: F401
                               make_server, neutral_event, outlook_time, public_message, safe_url, same_route, valid_host)
from task_memory import (STATES, PRIORITIES, select_tasks, now_local, VAULT, SOURCE, BACKUPS,  # noqa: F401
                         now, snapshot, line, save_task, _save_task)

CONTRACT = 'task_board/1'   # --list・--query・--due・--save の JSON の名札（docs/contracts.md）


if __name__ == '__main__':
    work_config.friendly_errors()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--backups', type=Path, default=BACKUPS)
    parser.add_argument('--calendar-file', type=Path, help='予定のJSON（既定は記憶フォルダの calendar_events）')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--save', type=Path, help='AIから共通保存経路を使う編集JSON')
    parser.add_argument('--list', action='store_true', help='正本と保存時に必要な版をJSONで読む')
    parser.add_argument('--query', help='題名・案件・根拠・IDを空白区切りの語で絞る')
    parser.add_argument('--project', help='案件名の完全一致')
    parser.add_argument('--status', choices=sorted(set(STATES.values())))
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--due', choices=['today'], help='読むだけ。未完了のうち、期限切れ（overdue）と今日が期限（due_today）をJSONで出す')
    parser.add_argument('--open', action='store_true', help='ブラウザで画面を開く')
    args = parser.parse_args()
    if args.due:
        data = snapshot(args.source)[1]
        data.update(task_memory.due_buckets(data.pop('tasks'), date.today()))
        data = dict(contract=CONTRACT, **data)
        print(json.dumps(data, ensure_ascii=False))
    elif args.list or args.query is not None or args.project is not None or args.status is not None:
        data = snapshot(args.source)[1]
        data = dict(contract=CONTRACT, **data)
        if args.query is not None or args.project is not None or args.status is not None:
            data.update(select_tasks(data['tasks'], query=args.query or '', project=args.project,
                                     status=args.status, limit=args.limit))
        print(json.dumps(data, ensure_ascii=False))
    elif args.save:
        saved = save_task(args.source, args.backups, json.loads(args.save.read_text(encoding='utf-8-sig')))
        print(json.dumps(dict(contract=CONTRACT, **saved), ensure_ascii=False))
    else:
        server = make_server(args.source, args.backups, args.port, calendar_source=args.calendar_file)
        if sys.stdout:
            print(server.url, flush=True)
        if args.open:
            webbrowser.open(server.url)
        server.serve_forever()
