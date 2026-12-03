"""記憶の現行優先検索。"""
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

import agent_config

WIKI = re.compile(r'\[\[([^\]\n]+)\]\]')
JST = timezone(timedelta(hours=9))


def within(vault, name):
    p = (vault / name).resolve()
    if not p.is_relative_to(vault.resolve()):
        raise ValueError('記憶フォルダ外の対象です')
    return p


def lifecycle(text, today=None):
    top = text.split('\n## ', 1)[0]
    fields = {k: re.findall(r'^- ' + k + r': (.+)$', top, re.M) for k in ('記憶状態', '後継', '再確認日')}
    status = fields['記憶状態'][0] if fields['記憶状態'] else '未分類'
    errors = []
    if status not in ('現行', '廃止', '要再確認', '未分類') or any(len(v) > 1 for v in fields.values()):
        status = '要再確認'
        errors.append('記憶メタデータが不正または重複')
    if fields['再確認日']:
        try:
            due = datetime.strptime(fields['再確認日'][0], '%Y-%m-%d').date()
            if due <= (today or datetime.now(JST).date()) and status == '現行':
                status = '要再確認'
        except ValueError:
            status = '要再確認'
            errors.append('再確認日が不正')
    successor = fields['後継'][0] if fields['後継'] else None
    if status == '廃止' and not successor:
        errors.append('廃止した学びに後継または「なし」の記載がない')
    elif successor and not (successor.startswith('なし') or WIKI.fullmatch(successor)):
        errors.append('後継はノートリンクまたは「なし」で指定する')
    if errors and status != '廃止':
        status = '要再確認'
    return dict(status=status, successor=successor, errors=errors)


def search(vault, query, scope=None, limit=10, include_inactive=False):
    vault = Path(vault).resolve()
    root = within(vault, scope or agent_config.rel('business_root', vault))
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
        meta = lifecycle(text)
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
