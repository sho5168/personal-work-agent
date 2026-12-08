"""作業の区切り（チェックポイント）の保存と再開。入力と証拠のファイルの内容（ハッシュ）を覚え、変わった作業単位を「未了」に戻す。

    python scripts/work_checkpoint.py <状態ファイル>                                  # 再開: 変わった作業単位を調べて返す
    python scripts/work_checkpoint.py <状態ファイル> --save <入力JSON> [--expected <更新前の version>]   # 保存してから再開と同じ結果を返す

結果は JSON を1行で出す（agent_workflow.py の checkpoint と同じ）。1つの仕事だけ: 記憶・タスクの保存は work_records.py、検索は memory_quality.py。
"""
import argparse
import hashlib
import json
from pathlib import Path

import work_config
from checked_storage import digest, write_checked


def checkpoint(path, data, expected):
    """作業単位の一覧を検証して状態ファイルに保存し、再開の結果を返す。"""
    if not isinstance(data.get('next_action'), str) or not data['next_action'].strip():
        raise ValueError('次の行動が必要です')
    units = data['units']
    if not units or len({u['id'] for u in units}) != len(units):
        raise ValueError('作業単位がないかIDが重複しています')
    result = dict(next_action=data['next_action'], units=[])
    for unit in units:
        if unit['status'] not in ('done', 'pending') or not unit['inputs']:
            raise ValueError('作業状態または入力が不正です')
        item = dict(unit)
        for key in ('inputs', 'evidence'):
            item[key] = {str(Path(p).resolve()): digest(p) for p in unit.get(key, [])}
            if any(v is None for v in item[key].values()):
                raise ValueError('入力または証拠が存在しません')
        if unit['status'] == 'done' and not item['evidence']:
            raise ValueError('完了した作業には証拠が必要です')
        result['units'].append(item)
    write_checked(path, json.dumps(result, ensure_ascii=False, indent=2).encode('utf-8'), expected)
    return resume(path)


def resume(path):
    """状態ファイルを読み、入力か証拠が変わった作業単位を未了に戻して返す。"""
    raw = Path(path).read_bytes()
    result = json.loads(raw)
    pending = []
    for unit in result['units']:
        changed = [p for key in ('inputs', 'evidence') for p, value in unit[key].items() if digest(p) != value]
        unit['changed'] = changed
        if changed:
            unit['status'] = 'pending'
        if unit['status'] == 'pending':
            pending.append(unit['id'])
    result.update(version=hashlib.sha256(raw).hexdigest(), pending=pending)
    return result


CONTRACT = 'work_checkpoint/1'   # JSON の名札（docs/contracts.md）


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('state', type=Path)
    parser.add_argument('--save', type=Path)
    parser.add_argument('--expected', help='更新前のversion。新規作成は省略')
    args = parser.parse_args(argv)
    if args.save:
        result = checkpoint(args.state, json.loads(args.save.read_text(encoding='utf-8-sig')), args.expected)
    else:
        result = resume(args.state)
    print(json.dumps(dict(contract=CONTRACT, **result), ensure_ascii=False))


if __name__ == '__main__':
    work_config.friendly_errors()
    main()
