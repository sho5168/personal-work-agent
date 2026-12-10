"""タスクを JSON で読み書きする道具（--list・--query・--project・--status・--due・--save）。

読むだけの道具（--list・--query・--due）と、共通の保存経路を通す --save がある。
タスク一覧がまだ無いときは、読む道具は空の一覧（タスク0件）を返す（何も作らない）。--save は新規（id が null）のときだけ空の一覧を作ってから保存する。ブラウザのタスク画面（--port・--open）は 0.34.0 で外した。
古い呼び方（JSON の指定なし・--open・--port・--calendar-file）は、案内を1行出して終了コード2で止まる。
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

import task_memory
import work_config
from task_memory import (STATES, PRIORITIES, select_tasks, now_local, VAULT, SOURCE, BACKUPS,  # noqa: F401
                         now, snapshot, line, save_task, _save_task)

CONTRACT = 'task_board/1'   # --list・--query・--due・--save の JSON の名札（docs/contracts.md）


REMOVED_NOTICE = ('タスクの画面（ブラウザで開く画面）は 0.34.0 で外しました。タスクは変わらず記憶フォルダにあります。'
                  '見るときは、エージェントに「タスクを見せて」と頼むか、--list（一覧）・--due today（今日が期限と期限切れ）を使ってください。')


def removed_notice():
    """外した画面の旧い呼び方への案内を stderr に出し、終了コード 2 を返す。"""
    print(REMOVED_NOTICE, file=sys.stderr)
    return 2


if __name__ == '__main__':
    work_config.friendly_errors()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--backups', type=Path, default=BACKUPS)
    parser.add_argument('--calendar-file', type=Path, help=argparse.SUPPRESS)  # 外した画面の旧い指定（案内を出す）
    parser.add_argument('--port', type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument('--save', type=Path, help='AIから共通保存経路を使う編集JSON')
    parser.add_argument('--list', action='store_true', help='正本と保存時に必要な版をJSONで読む')
    parser.add_argument('--query', help='題名・案件・根拠・IDを空白区切りの語で絞る')
    parser.add_argument('--project', help='案件名の完全一致')
    parser.add_argument('--status', choices=sorted(set(STATES.values())))
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--due', choices=['today'], help='読むだけ。未完了のうち、期限切れ（overdue）と今日が期限（due_today）をJSONで出す')
    parser.add_argument('--open', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.open or args.port is not None or args.calendar_file is not None:
        sys.exit(removed_notice())
    if args.due:
        data = snapshot(args.source, missing_ok=True)[1]
        data.update(task_memory.due_buckets(data.pop('tasks'), date.today()))
        data = dict(contract=CONTRACT, **data)
        print(json.dumps(data, ensure_ascii=False))
    elif args.list or args.query is not None or args.project is not None or args.status is not None:
        data = snapshot(args.source, missing_ok=True)[1]
        data = dict(contract=CONTRACT, **data)
        if args.query is not None or args.project is not None or args.status is not None:
            data.update(select_tasks(data['tasks'], query=args.query or '', project=args.project,
                                     status=args.status, limit=args.limit))
        print(json.dumps(data, ensure_ascii=False))
    elif args.save:
        try:
            saved = save_task(args.source, args.backups, json.loads(args.save.read_text(encoding='utf-8-sig')))
        except task_memory.TaskListMissing as error:
            print(error, file=sys.stderr)
            sys.exit(1)
        print(json.dumps(dict(contract=CONTRACT, **saved), ensure_ascii=False))
    else:
        sys.exit(removed_notice())
