"""入口ごとにモデル名（の系統）を覚え、モデルが変わったことを見分ける（標準ライブラリだけ。Python 3.9 互換）。

    python -X utf8 scripts/model_watch.py status    # 覚えている系統と、見直しの待ちを JSON で出す
    python -X utf8 scripts/model_watch.py done      # 見直しの待ちを下ろす（自己改善が見直しを終えたあとに呼ぶ）

- 記録は設定ファイルと同じフォルダの models.json（既定は ~/.work-agent/models.json。環境変数 WORK_AGENT_CONFIG があればその隣。記憶フォルダの外）。
- モデル名は「系統」にそろえて比べる。末尾の思考量（-low・-medium・-high・-xhigh・-max・-minimal）、[1m] のような角括弧の印、
  -20261201 のような日付を外す。思考量だけが変わっても、変更とは数えない。
- 入口ごとに前回の系統と比べる。系統が違えば pending_review を true にする。その入口で初めて見たときは true にしない。
- セッション開始のフックは、見直しの待ちがあるとき、変更ごとに1回だけ短い1行（NOTICE）を文脈へ足す（出したら notified を記録する）。
- どの失敗でも例外を出さず、何も出さない（record は失敗したら False。フックから呼んでも会話を止めない）。
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import file_lock
import work_config

FILE = 'models.json'
EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max', 'minimal')
_BRACKET = re.compile(r'\[[^\]]*\]\s*$')
_DATE = re.compile(r'-(?:20\d{6}|20\d{2}-\d{2}-\d{2})$')
_EFFORT = re.compile(r'-(?:%s)$' % '|'.join(EFFORTS))


def family(model):
    """モデル名を系統の名前にそろえる。文字列でない・空なら None。"""
    if not isinstance(model, str):
        return None
    name = model.strip().lower()
    for _ in range(6):
        before = name
        name = _BRACKET.sub('', name).strip()
        name = _DATE.sub('', name)
        name = _EFFORT.sub('', name)
        if name == before:
            break
    return name or None


def path():
    return work_config.config_path().parent / FILE


def _load(target=None):
    try:
        data = json.loads(Path(target or path()).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {'hosts': {}}
    hosts = data.get('hosts') if isinstance(data, dict) else None
    if not isinstance(hosts, dict):
        return {'hosts': {}}
    data['hosts'] = {k: v for k, v in hosts.items() if isinstance(k, str) and isinstance(v, dict)}
    return data


def _save(data, target):
    tmp = target.with_name(target.name + '.tmp')
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(str(tmp), 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    os.replace(str(tmp), str(target))


def _now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def record(host, model):
    """入口 host のモデル model を記録する。変わったか（見直しの待ちを立てたか）を返す。失敗・不明は False（例外は出さない）。"""
    try:
        key = family(model)
        if not key or not isinstance(host, str) or not host:
            return False
        target = path()
        with file_lock.file_lock(target.with_name(FILE + '.lock')):
            data = _load(target)
            entry = data['hosts'].get(host)
            if not isinstance(entry, dict) or not isinstance(entry.get('family'), str) or not entry['family']:
                data['hosts'][host] = {'family': key, 'previous': None, 'changed_at': None, 'pending_review': False}
                _save(data, target)
                return False
            if entry['family'] == key:
                return False
            data['hosts'][host] = {'family': key, 'previous': entry['family'], 'changed_at': _now(), 'pending_review': True}
            _save(data, target)
            return True
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise
        return False


NOTICE = '[モデルの変更] 前回の %s から %s に変わった。次の自己改善で、古いモデル向けの規則から外して試す。'


def notice(host):
    """入口 host のモデルが変わって見直しが待たれているとき、セッション開始に出す1行を返す（変更ごとに1回だけ。出したことを notified に記録する）。無ければ None。例外は出さない。"""
    try:
        target = path()
        with file_lock.file_lock(target.with_name(FILE + '.lock')):
            data = _load(target)
            entry = data['hosts'].get(host)
            if not isinstance(entry, dict) or entry.get('pending_review') is not True or entry.get('notified') is True:
                return None
            old, new = entry.get('previous'), entry.get('family')
            if not isinstance(old, str) or not isinstance(new, str) or not old or not new:
                return None
            entry['notified'] = True
            _save(data, target)
            return NOTICE % (old, new)
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise
        return None


def status():
    """{入口: {...}, 'pending_review': bool, 'changes': [{host, from, to, changed_at}]}。読めなければ空の状態。"""
    result = {}
    changes = []
    try:
        for host, entry in sorted(_load()['hosts'].items()):
            result[host] = entry
            if entry.get('pending_review') is True:
                changes.append({'host': host, 'from': entry.get('previous'), 'to': entry.get('family'), 'changed_at': entry.get('changed_at')})
    except Exception:
        result, changes = {}, []
    result['pending_review'] = bool(changes)
    result['changes'] = changes
    return result


def pending():
    try:
        return status()['pending_review']
    except Exception:
        return False


def done():
    """見直しの待ちをすべて下ろす。下ろせたら True。"""
    try:
        target = path()
        with file_lock.file_lock(target.with_name(FILE + '.lock')):
            data = _load(target)
            for entry in data['hosts'].values():
                entry['pending_review'] = False
            if target.exists():
                _save(data, target)
        return True
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise
        return False


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        command = argv[0] if argv else 'status'
        if command == 'done':
            result = {'ok': done()}
        else:
            result = status()
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    except Exception:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
