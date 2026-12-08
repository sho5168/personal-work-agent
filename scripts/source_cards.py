"""頻用原本の要約カード。原本を更新したら同じカードを再登録する。"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from work_config import vault_path
from project_storage import digest, lock, write_checked


def fingerprint(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def register(root, key, source, version, location, summary):
    if not re.fullmatch(r'[\w-]+', key) or any(not v.strip() or '\n' in v or '\r' in v for v in (summary, version, location)):
        raise ValueError('資料IDと1行の版・参照箇所・用途を指定してください')
    path = source.resolve(strict=True)
    suffix = path.suffix.lower()
    if suffix not in ('.xlsx', '.xlsm', '.xls', '.pdf'):
        raise ValueError('設計Excelまたは手順書PDFを指定してください')
    if suffix == '.pdf' and not re.fullmatch('[1-9][0-9]*', location):
        raise ValueError('PDFは先頭を1とするページ番号を指定してください')
    folder = root / 'Source-Cards'
    card = folder / (key + '.md')
    if not card.resolve().is_relative_to(root):
        raise ValueError('案件フォルダ外のカードです')
    with lock(folder / '.register.lock'):
        previous = digest(card)
        fields = dict(用途=summary, 原本=str(path), 版=version, **({'ページ':location} if suffix=='.pdf' else {'シート':location}), SHA256=fingerprint(path))
        content = '# ' + key + '\n\n' + ''.join(f'- {k}: {v}\n' for k,v in fields.items())
        write_checked(card, content.encode(), previous)
    return str(card)


def search_cards(root, terms):
    found = []
    for card in sorted((root / 'Source-Cards').glob('*.md')):
        if not card.resolve().is_relative_to(root):
            continue
        fields = dict(re.findall(r'^- (用途|原本|版|ページ|シート|SHA256): (.+)$', card.read_text(encoding='utf-8-sig'), re.M))
        score = sum(t in (card.stem + ' ' + fields.get('用途','') + ' ' + fields.get('シート','')).casefold() for t in terms)
        if not score:
            continue
        found.append((score, str(card), fields))
    results = []
    for _, name, fields in sorted(found,key=lambda x:(-x[0],x[1]))[:3]:
        path = Path(fields.get('原本',''))
        try:
            verified = path.is_absolute() and path.is_file() and fingerprint(path) == fields.get('SHA256')
        except OSError:
            verified = False
        results.append(dict(card=name, verified=verified, **fields))
    return results


if __name__ == '__main__':
    from recall_project import project_root
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('project','key','source','version','location','summary'):
        parser.add_argument('--'+field,required=True)
    parser.add_argument('--vault',type=Path)
    args = parser.parse_args()
    root = project_root((args.vault or vault_path()).resolve(),args.project)
    print(register(root,args.key,Path(args.source),args.version,args.location,args.summary))
