"""記憶の現行優先検索。記憶の状態（現行・要再確認・廃止）を見て、現行の記憶を先に返す。読み取り専用。

    python scripts/memory_quality.py [--vault <記憶フォルダ>] search <語句> [--scope <相対パス>] [--limit 10] [--include-inactive]

結果は JSON を1行で出す。
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

import agent_paths
import work_config
from project_note_format import lifecycle, within


def search(vault, query, scope=None, limit=10, include_inactive=False):
    vault = Path(vault).resolve()
    root = within(vault, scope or agent_paths.rel('business_root', vault))
    if not root.is_dir() or not query.strip() or not 1 <= limit <= 100:
        raise ValueError('検索範囲・語句・件数が不正です')
    terms = query.casefold().split()
    found = []
    for path in root.rglob('*.md'):
        within(vault, path)
        text = path.read_text(encoding='utf-8-sig')
        relative = path.relative_to(vault).as_posix()
        if not all(t in (relative + '\n' + text).casefold() for t in terms):
            continue
        meta = lifecycle(text, today=datetime.now().astimezone().date())   # 再確認日は、この PC の今日で見る
        if meta['status'] == '廃止' and not include_inactive:
            continue
        snippets = [dict(line=n, text=line[:240]) for n, line in enumerate(text.splitlines(), 1)
                    if any(t in line.casefold() for t in terms)][:3]
        rank = ({'現行':0, '未分類':1, '要再確認':2, '廃止':3}[meta['status']],
                path.name not in ('_index.md', '_索引.md'), not ({'learnings', '学び'} & set(path.parts)), relative)
        found.append((rank, dict(path=str(path), status=meta['status'], successor=meta['successor'], snippets=snippets)))
    found.sort(key=lambda x:x[0])
    return dict(matches=[x[1] for x in found[:limit]], total=len(found), limit=limit,
                truncated=len(found) > limit, scope=str(root))


def default_vault():
    """設定から記憶フォルダ。未設定でも読み込みは通し、パスとして使った時点で初回設定を案内して止まる。"""
    try:
        return work_config.vault_path(Path.home())
    except work_config.VaultNotConfigured as error:
        return agent_paths.UnsetPath(error)


CONTRACT = 'memory_quality/1'   # search の JSON の名札（docs/contracts.md）


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--vault', type=Path, default=default_vault())
    sub = parser.add_subparsers(dest='command', required=True)
    found = sub.add_parser('search')
    found.add_argument('query')
    found.add_argument('--scope', default=None, help='検索の範囲（記憶フォルダからの相対パス。省略すると仕事のフォルダ）')
    found.add_argument('--limit', type=int, default=10)
    found.add_argument('--include-inactive', action='store_true', help='廃止した記憶も確認する')
    args = parser.parse_args(argv)
    result = search(args.vault, args.query, args.scope, args.limit, args.include_inactive)
    print(json.dumps(dict(contract=CONTRACT, **result), ensure_ascii=False))


if __name__ == '__main__':
    work_config.friendly_errors()
    main()
