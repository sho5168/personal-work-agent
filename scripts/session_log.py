"""会話ログの読み方と、定期実行の会話の見分け。標準ライブラリだけ（Python 3.9 互換）。書かない・会話の中身は出さない。

run_gate.py と source_check.py が使う部品。定期実行の会話は、最初の依頼が scripts/upkeep_rules.py の依頼文（旧い依頼文を含む）で始まるもの。
"""
import json

import upkeep_rules


def _norm(text):
    return ''.join(str(text or '').split())


def schedule_requests():
    """[(空白を除いた依頼文, 定期実行の id, 名前)]。いまの依頼文と旧い依頼文。長い順（長いほうを先に当てる）。"""
    found = []
    for item in upkeep_rules.SCHEDULES:
        found.append((_norm(item['request']), item['id'], item['name']))
        for old in item.get('old', []):
            if old.get('kind') == 'request':
                found.append((_norm(old['value']), item['id'], item['name']))
    for item in upkeep_rules.REMOVED_SCHEDULES:   # 外した定期実行の会話も、定期実行として見分ける（まだ登録が残る人がいる）
        for request in item['request_equals']:
            found.append((_norm(request), item['id'], (item['names'] or (item['id'],))[0]))
    return sorted(found, key=lambda row: -len(row[0]))


def match_schedule(first_prompt, requests=None):
    """最初の依頼が、定期実行の依頼文で始まるときだけ (id, 名前)。それ以外は None。"""
    text = _norm(first_prompt)
    if not text:
        return None
    for request, sid, name in (requests or schedule_requests()):
        if request and text.startswith(request):
            return sid, name
    return None


def prompt_text(message):
    content = message.get('content') if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content):
            return None   # ツールの結果は、利用者の依頼ではない
        return '\n'.join(b['text'] for b in content if isinstance(b, dict) and b.get('type') == 'text' and isinstance(b.get('text'), str))
    return None


def json_lines(path):
    """JSON の行を1つずつ流す（壊れた行・辞書でない行は読み飛ばす）。読めないファイルは何も出さない。"""
    try:
        with path.open(encoding='utf-8', errors='replace') as stream:
            for line in stream:
                line = line.strip()
                if not line.startswith('{'):
                    continue
                try:
                    value = json.loads(line)
                except ValueError:
                    continue
                if isinstance(value, dict):
                    yield value
    except OSError:
        return
