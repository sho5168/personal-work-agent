"""Plan a rolling review of histories and learned memory; acknowledge evidence-backed work."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path

from memory_quality import JST, lifecycle, within
from vault_memory import digest, inventory, save
from datetime import datetime

import work_config
from file_lock import file_lock


@contextmanager
def locked(folder):
    with file_lock(folder / 'dreaming.lock'):
        yield


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def scope(key):
    return '/'.join(Path(key).parts[:2])


def tokens(key):
    title = Path(key).stem[11:].casefold()
    return {title[i:i+3] for i in range(max(0, len(title)-2))}


def current_hash(vault, key):
    path = within(vault, key)
    return digest(path) if path.is_file() else None


def plan(vault):
    """Read the entire catalog, but return paths rather than full memory text."""
    vault = Path(vault).resolve()
    files = inventory(vault)
    meta = {}
    for path in (vault / work_config.rel('business_root', vault)).rglob('*.md'):
        within(vault, path)
        if '学び' in path.relative_to(vault).parts and path.name != '_索引.md':
            files[path.relative_to(vault).as_posix()] = digest(path)
    for key in files:
        text = (vault / key).read_text(encoding='utf-8-sig')
        meta[key] = dict(kind='learning' if '学び' in Path(key).parts else 'history',
                         chars=len(text), status=lifecycle(text)['status'])
    state_path = vault / work_config.rel('memory_review', vault) / 'dreaming-state.json'
    state = read(state_path) if state_path.exists() else {'reviews': {}}
    groups = {s: sorted(k for k in files if scope(k) == s) for s in {scope(k) for k in files}}
    tasks, complete = [], 0
    for key, checksum in sorted(files.items()):
        members = hashlib.sha256('\n'.join(groups[scope(key)]).encode()).hexdigest()
        previous = state['reviews'].get(key, {})
        unchanged = previous.get('anchor_hash') == checksum and previous.get('members_hash') == members
        unchanged &= previous.get('status') == meta[key]['status']
        unchanged &= all(current_hash(vault, p) == h for p, h in previous.get('inputs', {}).items())
        if unchanged:
            complete += 1
            continue
        peers = [k for k in groups[scope(key)] if k != key]
        peers.sort(key=lambda p: (-len(tokens(key) & tokens(p)), Path(p).parent != Path(key).parent, p))
        # Include both kinds even when all nearest titles are histories.
        related = []
        for kind in ('history', 'learning'):
            related += [p for p in peers if meta[p]['kind'] == kind][:4]
        tasks.append(dict(anchor=key, scope=scope(key), related=related, members_hash=members,
                          last_reviewed=previous.get('checked_at', ''), **meta[key]))
    # Alternate history and whole-store maintenance, oldest unfinished reviews first.
    queues = [sorted([t for t in tasks if t['kind'] == kind], key=lambda t: (t['last_reviewed'], t['anchor']))
              for kind in ('learning', 'history')]
    ordered = [q[i] for i in range(max(map(len, queues), default=0)) for q in queues if i < len(q)]
    return dict(version=1, files=files, groups=groups, tasks=ordered,
                complete=complete, total=len(files), created_at=datetime.now(JST).isoformat())


def review(vault, receipt):
    """Keep blocked or incomplete work pending; never edit source notes here."""
    vault = Path(vault).resolve()
    folder = vault / work_config.rel('memory_review', vault)
    with locked(folder):
        plan_path = folder / 'dreaming-plan.json'
        if receipt.get('plan_hash') != digest(plan_path):
            raise ValueError('整理計画が変わりました。最新の計画を確認してください')
        snapshot = read(plan_path)
        task = next((t for t in snapshot['tasks'] if t['anchor'] == receipt.get('anchor')), None)
        if not task or receipt.get('decision') not in ('updated', 'no_change') or not receipt.get('reason', '').strip():
            raise ValueError('対象・判断・理由を確認できません。未処理のまま保持します')
        inputs, outputs = receipt.get('inputs', []), receipt.get('outputs', {})
        if not inputs or task['anchor'] not in inputs or not set(inputs) <= snapshot['files'].keys():
            raise ValueError('確認した入力に対象と実在する根拠を指定してください')
        for key in inputs:
            if key not in outputs and digest(within(vault, key)) != snapshot['files'][key]:
                raise ValueError('確認中に根拠が変更されました')
        if receipt['decision'] == 'no_change' and (outputs or receipt.get('findings')):
            raise ValueError('反映不要の判断に更新結果があります')
        if receipt['decision'] == 'updated':
            if not outputs or not receipt.get('findings'):
                raise ValueError('更新内容と根拠が必要です')
            for key, checksum in outputs.items():
                path = within(vault, key)
                if '学び' not in path.relative_to(vault).parts or path.suffix != '.md' or digest(path) != checksum:
                    raise ValueError('学び・索引の保存結果を確認できません')
            for finding in receipt['findings']:
                evidence = finding.get('evidence', [])
                if finding.get('kind') not in ('pattern', 'correction', 'merge', 'split') or not evidence:
                    raise ValueError('発見の種類と引用根拠が必要です')
                sources = set()
                for item in evidence:
                    key, quote = item['path'], item['quote']
                    if key not in inputs or key in outputs or not quote.strip() or quote not in (vault / key).read_text(encoding='utf-8-sig'):
                        raise ValueError('引用は変更していない確認済み入力と一致させてください')
                    sources.add(key)
                if finding['kind'] == 'pattern' and sum('学び' not in Path(k).parts for k in sources) < 2:
                    raise ValueError('横断パターンには独立した履歴2件以上の根拠が必要です')
            quality = read(folder / '整合結果.json')
            checks = read(folder / '整合状態.json')['checks']
            if any(k in quality['issues'] or k not in quality['checked'] for k in outputs):
                raise ValueError('更新先の整合確認が未完了です')
            if any(checks.get(k, {}).get('hash') != h for k,h in outputs.items()):
                raise ValueError('整合確認後に保存結果が変わりました')
            evaluated = read(within(vault, receipt['evaluation']))
            comparison = evaluated['comparison']
            if comparison['after']['fail'] or comparison['after']['unknown'] or not comparison['after']['pass'] or comparison['regressions']:
                raise ValueError('行動評価が不合格・評価不能・悪化です')
            if any(evaluated['after_memory'].get(k) != h for k, h in outputs.items() if Path(k).name != '_索引.md'):
                raise ValueError('評価した学びと保存結果が一致しません')
        final = {k: digest(within(vault, k)) for k in set(inputs) | set(outputs)}
        if any(not value for value in final.values()):
            raise ValueError('確認対象が消失しました')
        state_path = folder / 'dreaming-state.json'
        state = read(state_path) if state_path.exists() else {'reviews': {}}
        record = dict(anchor_hash=final[task['anchor']], inputs=final, members_hash=task['members_hash'],
                      status=lifecycle((vault/task['anchor']).read_text(encoding='utf-8-sig'))['status'],
                      checked_at=datetime.now(JST).isoformat(), receipt=receipt)
        state['reviews'][task['anchor']] = record
        if any(digest(within(vault, k)) != h for k,h in final.items()):
            raise ValueError('確定直前に入力・出力が変更されました')
        save(state_path, state)
        if read(state_path)['reviews'][task['anchor']] != record:
            raise ValueError('整理状態の読戻しが一致しません')
        return dict(reviewed=task['anchor'], decision=receipt['decision'])


def prepare(vault):
    vault = Path(vault).resolve()
    folder = vault / work_config.rel('memory_review', vault)
    with locked(folder):
        result = plan(vault)
        save(folder / 'dreaming-plan.json', result)
        checksum = digest(folder / 'dreaming-plan.json')
    return dict(total=result['total'], complete=result['complete'], pending=len(result['tasks']),
                plan=str(folder/'dreaming-plan.json'), plan_hash=checksum, next=result['tasks'][:2])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['plan', 'review'])
    p.add_argument('--vault', type=Path, required=True)
    p.add_argument('--receipt', type=Path)
    args = p.parse_args()
    if args.action == 'plan':
        output = prepare(args.vault)
    else:
        if not args.receipt:
            p.error('--receipt が必要です')
        output = review(args.vault, read(args.receipt))
    print(json.dumps(output, ensure_ascii=False))


if __name__ == '__main__':
    main()
