"""互換の入口: 関連記憶の検索・記録の一括保存・作業の再開。中身は1つの仕事ずつ別のファイルに移した（0.24.0）。

    python scripts/agent_workflow.py [--vault V] search <語句> ...      →  memory_quality.py search
    python scripts/agent_workflow.py [--vault V] finish <要求JSON>      →  work_records.py（finish）
    python scripts/agent_workflow.py [--vault V] checkpoint <状態> ...   →  work_checkpoint.py

呼び方も出力も、これまでと同じ。新しく使うときは、移した先を直接呼ぶ（docs/compat.md）。
"""
import argparse
import json
from pathlib import Path

import agent_paths
import memory_quality
import task_memory as tasks
import work_checkpoint
import work_config
import work_records
from checked_storage import digest  # noqa: F401  # これまでの名前（agent_workflow.digest）を残す
from memory_quality import search
from work_checkpoint import checkpoint, resume  # noqa: F401
from work_records import finish, inside  # noqa: F401


def search_memory(vault, query, scope=None, limit=10, include_inactive=False):
    return search(vault, query, scope or agent_paths.rel('business_root', vault), limit, include_inactive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, default=tasks.VAULT)
    sub = parser.add_subparsers(dest='command', required=True)
    search = sub.add_parser('search')
    search.add_argument('query')
    search.add_argument('--scope', default=None, help='検索の範囲（記憶フォルダからの相対パス。省略すると仕事のフォルダ）')
    search.add_argument('--limit', type=int, default=10)
    search.add_argument('--include-inactive', action='store_true', help='廃止した記憶も確認する')
    final = sub.add_parser('finish')
    final.add_argument('request', type=Path)
    check = sub.add_parser('checkpoint')
    check.add_argument('state', type=Path)
    check.add_argument('--save', type=Path)
    check.add_argument('--expected', help='更新前のversion。新規作成は省略')
    args = parser.parse_args()
    # 出力は移した先と同じ（名札 contract も同じ。docs/contracts.md）
    if args.command == 'search':
        result = dict(contract=memory_quality.CONTRACT, **search_memory(args.vault, args.query, args.scope, args.limit, args.include_inactive))
    elif args.command == 'finish':
        result = dict(contract=work_records.CONTRACT, **finish(args.vault, json.loads(args.request.read_text(encoding='utf-8-sig'))))
    else:
        result = checkpoint(args.state, json.loads(args.save.read_text(encoding='utf-8-sig')), args.expected) if args.save else resume(args.state)
        result = dict(contract=work_checkpoint.CONTRACT, **result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    work_config.friendly_errors()
    main()
