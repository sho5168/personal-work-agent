"""記憶の現行優先検索、差分整合確認、固定ケースによる検索確認。"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import unquote

from vault_memory import save
import work_config
from file_lock import file_lock

WIKI = re.compile(r'\[\[([^\]\n]+)\]\]')
MARKDOWN = re.compile(r'(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)')
JST = timezone(timedelta(hours=9))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def within(vault, name):
    p = (vault / name).resolve()
    if not p.is_relative_to(vault.resolve()):
        raise ValueError('保管庫外の対象です')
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
    root = within(vault, scope or work_config.rel('business_root', vault))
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
                path.name != '_索引.md', '学び' not in path.parts, relative)
        found.append((rank, dict(path=str(path), status=meta['status'], successor=meta['successor'], snippets=snippets)))
    found.sort(key=lambda x:x[0])
    return dict(matches=[x[1] for x in found[:limit]], total=len(found), limit=limit,
                truncated=len(found) > limit, scope=str(root))


def links(text):
    # サンプルコード中のリンクは本文の根拠として検査しない。
    text = re.sub(r'(?ms)^```[^\n]*\n.*?^```\s*$', '', text)
    result = [x.split('|', 1)[0] for x in WIKI.findall(text)]
    result += [x.strip('<>').split(' "', 1)[0] for x in MARKDOWN.findall(text)]
    return [unquote(x).split('#', 1)[0] for x in result if x and not x.startswith('#')]


def resolve(vault, source, target, catalog):
    if re.match(r'^(https?|mailto|obsidian|codex|visualize|library-file|project-file):', target):
        return [], None
    if target.startswith('file:///'):
        target = target[8:]
    target = re.sub(r':\d+$', '', target)
    p = Path(target)
    if p.is_absolute():
        present = p.exists()
        return ([str(p)] if present else []), None if present else 'リンク先が存在しない'
    options = [source.parent / target, vault / target]
    if not target.endswith('.md'):
        options += [Path(str(x)+'.md') for x in options]
    direct = list(dict.fromkeys(str(x.resolve()) for x in options if x.exists()))
    if direct:
        return direct[:1], None
    bare = '/' not in target and '\\' not in target
    candidates = (catalog.get(p.name, []) or catalog.get(p.name+'.md', [])) if bare else []
    if len(candidates) == 1:
        return candidates, None
    return candidates, 'リンク先が曖昧' if candidates else 'リンク先が存在しない'


def inspect_note(vault, path, catalog):
    text = path.read_text(encoding='utf-8-sig')
    meta = lifecycle(text)
    issues = [dict(kind='metadata', detail=e) for e in meta['errors']]
    targets = []
    for link in links(text):
        resolved, error = resolve(vault, path, link, catalog)
        targets += resolved
        if error:
            issues.append(dict(kind='link', detail=error, target=link))
    if '学び' in path.parts and path.name != '_索引.md':
        if meta['status'] == '未分類':
            issues.append(dict(kind='metadata', detail='記憶状態が未分類'))
        if not any(line.startswith('- 根拠:') or line.startswith('- 根拠：') for line in text.splitlines()) and not links(text):
            issues.append(dict(kind='evidence', detail='根拠の記載・リンクがない'))
    return dict(hash=sha(path), targets=sorted(set(targets)), issues=issues)


def audit(vault, paths=()):
    vault = Path(vault).resolve()
    folder = vault / work_config.rel('memory_review', vault)
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / '整合状態.json'
    # 既存のタスク保存と同じプロセス間ロックを使う。
    with file_lock(folder / '整合確認.lock'):
        return _audit(vault, paths, state_path)


def _audit(vault, paths, state_path):
    files = {p.relative_to(vault).as_posix():sha(p) for p in (vault/work_config.rel('business_root', vault)).rglob('*.md') if within(vault,p)}
    old = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else None
    previous = old['files'] if old else files
    checks = dict(old.get('checks', {})) if old else {}
    changed = {k for k,v in files.items() if previous.get(k) != v}
    selected = {within(vault, p).relative_to(vault).as_posix() for p in paths}
    if not selected <= files.keys():
        raise ValueError('指定対象のMarkdownが業務フォルダ内にありません')
    selected |= changed
    removed = previous.keys() - files.keys()
    removed_absolute = {str(vault/p) for p in removed}
    catalog = {}
    for p in vault.rglob('*'):
        if not p.is_file():
            continue
        within(vault,p)
        catalog.setdefault(p.name, []).append(str(p.resolve()))
    for key, check in checks.items():
        # 索引掲載の旧必須条件による問題は、次の差分確認で再判定する。
        if any(i['kind'] == 'index' for i in check['issues']): selected.add(key)
        if removed_absolute.intersection(check['targets']): selected.add(key)
        if any(not Path(target).exists() for target in check['targets']): selected.add(key)
        if (removed or files.keys()-previous.keys()) and any(i['kind']=='link' for i in check['issues']): selected.add(key)
        for issue in check['issues']:
            if issue['kind'] == 'link':
                _, error = resolve(vault, vault/key, issue['target'], catalog)
                if error != issue['detail']: selected.add(key)
    selected &= files.keys()
    old_issues = {k: v['issues'] for k,v in checks.items() if v['issues']}
    for key in sorted(selected): checks[key] = inspect_note(vault, vault/key, catalog)
    checks = {k:v for k,v in checks.items() if k in files}
    if any(sha(vault/k) != files[k] for k in selected):
        raise ValueError('検査中に対象が変更されました。状態は確定しません')
    issues = {k:v['issues'] for k,v in checks.items() if v['issues']}
    result = dict(baseline=old is None, checked=sorted(selected), removed=sorted(removed),
                  uninspected=len(files.keys()-checks.keys()), issues=issues,
                  new_or_changed={k:v for k,v in issues.items() if old_issues.get(k)!=v},
                  resolved=sorted((old_issues.keys() & files.keys())-issues.keys()), checked_at=datetime.now(JST).isoformat())
    save(state_path.with_name('整合結果.json'), result)
    state = dict(files=files, checks=checks)
    save(state_path, state)
    if json.loads(state_path.read_text(encoding='utf-8')) != state:
        raise ValueError('状態の読戻し不一致')
    return result


def retrieval_check(vault, cases):
    results = []
    for case in cases:
        found = search(vault, case['query'], case['scope'], case.get('limit', 5))['matches']
        names = [Path(x['path']).relative_to(Path(vault).resolve()).as_posix() for x in found]
        passed = case['expected'] in names and not set(case.get('forbidden', [])).intersection(names)
        if case.get('expected_status'):
            passed &= any(n == case['expected'] and x['status'] == case['expected_status'] for n,x in zip(names, found))
        results.append(dict(question=case['question'], passed=passed, found=names))
    if not results: raise ValueError('検索ケースがありません')
    return dict(status='PASS' if all(x['passed'] for x in results) else 'FAIL', cases=results)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['audit','test-search'])
    p.add_argument('--vault',type=Path,required=True)
    p.add_argument('--path',action='append',default=[])
    p.add_argument('--cases',type=Path)
    args=p.parse_args()
    if args.action=='audit':
        result=audit(args.vault,args.path)
        print(json.dumps(dict(baseline=result['baseline'],checked=len(result['checked']),uninspected=result['uninspected'],
                              issue_notes=len(result['issues']),new_or_changed=list(result['new_or_changed'])[:20],
                              resolved=result['resolved'][:20],report=str(args.vault/work_config.rel('memory_review', args.vault)/'整合結果.json')),ensure_ascii=False))
    else:
        if not args.cases: p.error('--cases が必要です')
        result=retrieval_check(args.vault,json.loads(args.cases.read_text(encoding='utf-8-sig')))
        print(json.dumps(result,ensure_ascii=False))
        raise SystemExit(result['status']!='PASS')
