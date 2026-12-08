"""案件内の学びと個別の確認事項を検索する。"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from agent_config import rel
from work_config import vault_path
from project_storage import lock, write_checked
from source_cards import search_cards
from project_note_format import JST, lifecycle, links, within

ISSUE = re.compile(r'^- 確認事項\[([\w-]+)\] (未質問|回答待ち|解決済み) (.+)$', re.M)


def project_root(vault, project):
    root = within(vault, project)
    business = within(vault, rel('business_root', vault))
    if business not in root.parents or not root.is_dir():
        raise ValueError('業務配下の実在する案件フォルダを指定してください')
    return root


def related_notes(root, vault, source, body, catalog, retired):
    """明示された根拠・後継だけを案件内で1段解決する。"""
    found = []
    section = ''
    for line in re.sub(r'(?ms)^```[^\n]*\n.*?^```[^\n]*', '', body).splitlines():
        if line.startswith('#'):
            section = line.lstrip('# ').strip()
        label = re.sub(r'^[-*\s]+', '', line).split('：')[0].split(':')[0].strip()
        category = next((key for key in ('根拠', '後継') if label.startswith(key) or section.startswith(key)), '')
        if not category or (retired and category != '後継'):
            continue
        for target in links(line):
            part = Path(target)
            if part.drive or part.root or ':' in target or part.suffix not in ('', '.md'):
                continue
            if not part.suffix:
                part = part.with_suffix('.md')
            candidates = [(base / part).resolve() for base in (source.parent, vault)]
            matches = [x for x in candidates if x.is_relative_to(root) and x.is_file()]
            if not matches and len(part.parts) == 1:
                matches = catalog.get(part.name, [])
            if len(set(matches)) != 1:
                continue
            dest = matches[0]
            if dest == source or not dest.is_relative_to(root):
                continue
            if category == '後継':
                if 'Lessons' not in dest.relative_to(root).parts or lifecycle(dest.read_text(encoding='utf-8-sig'))['status'] != '現行':
                    continue
            item = dict(source=str(source.relative_to(vault)), relation=category, target=str(dest.relative_to(vault)))
            if item not in found:
                found.append(item)
    return found


def recall(vault, project, query):
    root = project_root(vault, project)
    terms = set(query.casefold().split())
    lessons, questions, pending, decisions = [], [], [], []
    paths = sorted(root.rglob('*.md'))
    catalog = {}
    retired_matches = []
    for path in paths:
        if path.resolve().is_relative_to(root):
            catalog.setdefault(path.name, []).append(path.resolve())
    for path in paths:
        if 'Lessons' not in path.relative_to(root).parts or path.name.startswith('_'):
            continue
        within(root, path)
        body = path.read_text(encoding='utf-8-sig')
        status = lifecycle(body)['status']
        if status == '廃止':
            hits = sum(t in (path.stem + ' ' + body.splitlines()[0]).casefold() for t in terms)
            if hits:
                retired_matches.append((hits, str(path.relative_to(vault))))
            continue
        name = str(path.relative_to(vault))
        for key, state, detail in ISSUE.findall(body):
            if any(t in (path.stem + detail).casefold() for t in terms):
                bucket = {'未質問': questions, '回答待ち': pending, '解決済み': decisions}[state]
                item = dict(note=name, id=key, status=state, detail=detail)
                if state == '未質問':
                    item['next_action'] = '今回の依頼に直接関係する矛盾ならaskを実行し、ask=trueのとき双方の根拠を示して、どの条件を採用するか本人に質問する。'
                bucket.append(item)
        if status != '現行':
            continue
        lines = ISSUE.sub('', body).splitlines()
        title = (path.stem + ' ' + ' '.join(x for x in lines if x.startswith('# '))).casefold()
        conditions = ' '.join(x for x in lines if '適用条件' in x).casefold()
        score = sum(4 * (t in title) + 3 * (t in conditions) + (t in '\n'.join(lines).casefold()) for t in terms)
        if score:
            lessons.append((score, name))
    selected = [n for _, n in sorted(lessons, key=lambda x: (-x[0], x[1]))[:3]]
    redirects = [n for _, n in sorted(retired_matches, key=lambda x: (-x[0], x[1]))[:3]]
    relations = []
    for name in selected + redirects:
        source = vault / name
        relations.extend(related_notes(root, vault, source, source.read_text(encoding='utf-8-sig'), catalog, name in redirects))
    return dict(lessons=selected, relations=relations, source_cards=search_cards(root, terms),
                questions=questions, pending=pending, decisions=decisions)


def transition(vault, args):
    root = project_root(vault, args.project)
    path = within(root, within(vault, args.note))
    if path.suffix != '.md' or 'Lessons' not in path.relative_to(root).parts:
        raise ValueError('案件の学びノートを指定してください')
    with lock(vault / 'Attachments/Memory-Management/確認事項.lock'):
        raw = path.read_bytes()
        body = raw.decode('utf-8')
        hits = [m for m in ISSUE.finditer(body) if m[1] == args.id]
        if len(hits) != 1:
            raise ValueError('確認事項を一意に特定できません')
        m = hits[0]
        state = '回答待ち' if args.action == 'ask' else '解決済み'
        if args.action == 'ask' and m[2] != '未質問':
            return {'ask': False}
        if args.action == 'resolve' and (m[2] == '解決済み' or not args.answer or not args.condition):
            raise ValueError('未解決の事項、明示回答、適用条件が必要です')
        suffix = '' if args.action == 'ask' else f' ／ 回答: {args.answer} ／ 適用条件: {args.condition} ／ {datetime.now(JST).date()}'
        if '\n' in suffix or '\r' in suffix:
            raise ValueError('回答と条件は1行で指定してください')
        end = m.end(3) - int(m[3].endswith('\r'))
        updated = body[:m.start(2)] + state + body[m.end(2):end] + suffix + body[end:]
        write_checked(path, updated.encode(), hashlib.sha256(raw).hexdigest())
        return {'ask': args.action == 'ask', 'state': state}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['search', 'ask', 'resolve'])
    parser.add_argument('--vault', type=Path)
    parser.add_argument('--project', required=True)
    parser.add_argument('--query', default='')
    for field in ('note', 'id', 'answer', 'condition'):
        parser.add_argument('--' + field)
    args = parser.parse_args()
    vault = (args.vault or vault_path()).resolve()
    result = recall(vault, args.project, args.query) if args.action == 'search' else transition(vault, args)
    print(json.dumps(result, ensure_ascii=False))
