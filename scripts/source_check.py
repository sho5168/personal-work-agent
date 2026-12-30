"""応答の終わりの点検（Stop の番人）。標準ライブラリだけ（Python 3.9 互換）。読むだけで、何も書かない・残さない。

この回に Web を調べたのに、最後の答えに出典（リンク・Codex の引用の印）も「未確認」も無いときだけ、答えを1回だけ差し戻す。
調べたかどうかは、会話の記録（transcript_path）の終わりの部分で見る。短い答えと、定期実行の回は見ない。

    python -X utf8 scripts/hook.py stop --host claude-code|codex < フックの入力(JSON)    （フックの入口。hooks/*.json が呼ぶ）

これは、うっかりを防ぐ手すりで、出典が正しいかまでは分からない。どんな失敗（記録が無い・壊れている・知らない形・例外）でも、何も決めない（通す）。
限り: 見るのは Claude Code と Codex の Web の調べ物だけ。ファイル・メールを調べた答えと、サブエージェントの中の検索は見ない。
"""
import json
import os
import re

HOSTS = ('claude-code', 'codex')
MIN_ANSWER = 100   # これより短い答え（短い問い返し・雑談・何も言わない定期実行）は見ない
TAIL_BYTES = 8 * 1024 * 1024   # 会話の記録は、終わりのこの大きさだけ読む
SOURCE = re.compile('https?://|\ue200cite|【[^】]*†[^】]*】|未確認|(?i:unverified)')
RESEARCH_TOOLS = {'tool_use': ('WebSearch', 'WebFetch'), 'server_tool_use': ('web_search', 'web_fetch')}
REASON = ('Web で調べた答えに、出典が付いていません。調べた事実のすぐ横に、実際に開いて読んだページへのリンクを付けて、答えの全文を出し直してください。'
          '根拠が見つからないことは「未確認」と書いてください。リンクを思い出しで作らないでください。'
          '調べた事実を述べていない答えなら、直さずに同じ答えを出してください。前置きは付けず、答えだけを出してください。')


def tail_rows(path):
    """会話の記録の終わりの部分の行（辞書）。壊れた行は読み飛ばす。"""
    with open(path, 'rb') as stream:
        start = max(0, stream.seek(0, os.SEEK_END) - TAIL_BYTES)
        stream.seek(start)
        if start:
            stream.readline()   # 途中から始まる行は捨てる
        data = stream.read()
    for line in data.split(b'\n'):
        try:
            row = json.loads(line.decode('utf-8', 'replace'))
        except ValueError:
            continue
        if isinstance(row, dict):
            yield row


def claude_turn(rows):
    """(この回の道具の呼び出し [(名前, 入力)], この回の依頼)。回の始まりが読んだ範囲の外なら、範囲の全部をこの回とみなす。"""
    import session_log
    calls, prompt, prompt_id = [], None, None
    for row in rows:
        if row.get('isSidechain'):
            continue
        message = row.get('message')
        if row.get('type') == 'user' and not row.get('isMeta'):
            text = session_log.prompt_text(message)
            if text is None:
                continue
            if prompt_id and row.get('promptId') == prompt_id:   # 回の途中で足された言葉
                continue
            calls, prompt, prompt_id = [], text, row.get('promptId')
        elif row.get('type') == 'assistant' and isinstance(message, dict) and isinstance(message.get('content'), list):
            for block in message['content']:
                if isinstance(block, dict) and block.get('type') in ('tool_use', 'server_tool_use'):
                    calls.append((str(block.get('name')), block.get('input')))
    return calls, prompt


def codex_turn(rows, turn_id):
    """(この回の道具の呼び出し [(種類や名前, 中身)], この回の依頼)。この回の番号が記録に無ければ ([], None)（知らない形は推し量らない）。"""
    calls, prompt, inside = [], None, False
    for row in rows:
        data = row.get('payload')
        if not isinstance(data, dict):
            continue
        if data.get('turn_id'):
            inside = data['turn_id'] == turn_id
        item = data.get('item') if data.get('type') == 'item_completed' else None
        item = item if isinstance(item, dict) else {}
        if not inside:
            continue
        if item.get('type') == 'UserMessage':
            if prompt is None:
                import session_log
                prompt = session_log.prompt_text(item)
        elif prompt is None and data.get('type') == 'user_message' and isinstance(data.get('message'), str):
            prompt = data['message']
        elif item and (item.get('type') != 'WebSearch' or data.get('turn_id') == turn_id):
            calls.append((str(item.get('tool') or item.get('type')), item))
        elif str(data.get('type')).endswith('_call'):
            calls.append((str(data.get('name') or data.get('type')), data))
    return calls, prompt


def turn(host, payload):
    rows = tail_rows(payload['transcript_path'])
    return claude_turn(rows) if host == 'claude-code' else codex_turn(rows, payload['turn_id'])


def searched(calls):
    names = RESEARCH_TOOLS['tool_use'] + RESEARCH_TOOLS['server_tool_use'] + ('WebSearch', 'web_search_call')
    return any(name in names for name, _ in calls)


def hook_output(host, payload):
    """差し戻すときは、フックの出力（JSON の文字列）。それ以外は None。"""
    try:
        if host not in HOSTS or not isinstance(payload, dict) or payload.get('stop_hook_active') is not False:   # 差し戻しは1回だけ
            return None
        answer = payload.get('last_assistant_message')
        if not isinstance(answer, str) or len(answer.strip()) < MIN_ANSWER or SOURCE.search(answer):
            return None
        calls, prompt = turn(host, payload)
        if not searched(calls):
            return None
        import session_log
        if session_log.match_schedule(prompt) is not None:
            return None
        return json.dumps({'decision': 'block', 'reason': REASON}, ensure_ascii=False)
    except Exception:
        return None
