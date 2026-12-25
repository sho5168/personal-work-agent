"""道具を使う直前の点検（pre-tool-use の番人）。標準ライブラリだけ（Python 3.9 互換）。何も書かない・記録しない。

共通の決まりのうち機械で確かめられる部分を、MCP の道具（メール・予定など）の実行の直前に確かめる。
既定はプラグインが持つ（DEFAULT_RULES）。このPCだけ変えるときは、~/.work-agent/config.json の "guard" に DEFAULT_RULES と同じ名前の欄を書く（記憶フォルダには置かない）。
以前の版の business-rules.md が記憶フォルダに残っていれば、その内容だけを読む（これまでの動きを変えない）。
読むのは、設定と business-rules.md だけ（速く終わる）。会話の記憶フォルダの内容は読まない。

    python -X utf8 scripts/hook.py pre-tool --host claude-code|codex|cursor [--format cursor] < フックの入力(JSON)    （フックの入口。hooks/*.json が呼ぶ）
    python -X utf8 scripts/business_guard.py check --tool <道具の名前> --input '<JSON>' [--server <名前>] [--vault PATH]   （試験・確かめ用。判定を JSON で出す）

判定（値が空・書き間違いの欄は、何もしない）:
- メールの送信（道具の名前に gmail・outlook・mail のどれかがあり、操作名に send・reply・forward がある。下書きの作成は送信ではない）:
  「送信：しない」→ 止める（deny）／「確認してから」→ 確認を求める（ask）／「許した宛先だけ」→ 宛先（to・cc・bcc など）が「送ってよい宛先」に全部当たるときだけ通す。
  1つでも当たらなければ止める。宛先が見つからない（返信など）ときは確認を求める／「自由」→ 何もしない
- 予定（道具の名前に calendar があり、操作名が create・insert・add＝登録、update・patch・move・respond＝変更、delete・remove・cancel＝削除）:
  「登録：」「変更：」「削除：」の値（しない／確認してから／自由）に従う
- 取り消せない操作: メール・予定で決まらなかった道具のうち、操作名に「確認する道具の語」の語を含むものは、確認を求める
- 同じ道具が、メールか予定の欄で「自由」と決まっているときは、取り消せない操作の語では確認しない（利用者が選んだ値を優先する）

出力（入口ごと）:
- claude-code: {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny"|"ask", "permissionDecisionReason": 理由}}。決めないときは何も出さない
- codex: deny は同じ。ask は Codex が扱えず素通しになるので、{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": 理由と「承認が無ければ実行しない」}}（止めない）
- cursor（--format cursor）: {"permission": "deny"|"ask", "user_message": 理由, "agent_message": 理由}。決めないときは {}（Cursor のふだんの動きに任せる）
- Antigravity: 点検の入口が無いので、使わない

これは、うっかりを防ぐ手すりで、安全の境界のすべてではない。どんな失敗（記憶フォルダが無い・ファイルが読めない・入力が壊れている・例外）でも、何も決めずに終了コード 0（通す）。
宛先・本文は、出力にも記録にも書かない（理由の文は、守る規則の名前だけ）。
"""
import argparse
import json
import os
import re
import sys

CONTRACT = 'business_guard/1'
DENY, ASK, NONE = 'deny', 'ask', 'none'
EVENT_NAME = 'PreToolUse'

MAIL_WORDS = ('gmail', 'outlook', 'mail')
MAIL_SEND_WORDS = ('send', 'reply', 'forward')
CALENDAR_WORDS = ('calendar',)
CALENDAR_VERBS = (   # 先に見つかった行を採る（delete を先にして、「remove」などを登録と取り違えない）
    ('calendar_delete', '削除', ('delete', 'remove', 'cancel')),
    ('calendar_update', '変更', ('update', 'patch', 'move', 'respond')),
    ('calendar_create', '登録', ('create', 'insert', 'add')),
)
RECIPIENT_KEYS = ('to', 'cc', 'bcc', 'recipients', 'torecipients', 'ccrecipients', 'bccrecipients')
EMAIL = re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+')
DEFAULT_NAME = '既定の決まり'
# 値は mail_send: deny・ask・allowlist・free、calendar_*: deny・ask・free
DEFAULT_RULES = {
    'mail_send': 'ask', 'mail_allowed': [],
    'calendar_create': 'free', 'calendar_update': 'ask', 'calendar_delete': 'ask',
    'tool_words': ['delete', 'trash', 'pay', 'purchase', 'book'],
}


def split_tool(tool_name, server=''):
    """(入口の名前と道具の名前をつないだ小文字の文字列, 操作名の小文字)。操作名は、最後の「__」より後ろ（無ければ道具の名前そのもの）。"""
    tool = str(tool_name or '')
    operation = tool.rsplit('__', 1)[-1]
    rest = tool.rsplit('__', 1)[0] if '__' in tool else ''
    return ('%s %s %s' % (server or '', rest, operation)).lower(), operation.lower()


def recipients(value):
    """道具の入力から宛先のアドレス（小文字）を集める。to・cc・bcc・recipients・toRecipients・ccRecipients・bccRecipients の値を、文字列・配列・辞書のどれでも読む（どの深さでも）。"""
    found = []

    def take(item):
        if isinstance(item, str):
            found.extend(m.lower() for m in EMAIL.findall(item))
        elif isinstance(item, dict):
            for inner in item.values():
                take(inner)
        elif isinstance(item, (list, tuple)):
            for inner in item:
                take(inner)

    def walk(item):
        if isinstance(item, dict):
            for key, inner in item.items():
                if str(key).lower() in RECIPIENT_KEYS:
                    take(inner)
                else:
                    walk(inner)
        elif isinstance(item, (list, tuple)):
            for inner in item:
                walk(inner)

    walk(value)
    return list(dict.fromkeys(found))


def allowed(address, entries):
    """宛先が、許した宛先（アドレスそのもの、または @ドメイン）に当たるか。大文字小文字は区別しない。"""
    address = address.lower()
    for entry in entries:
        entry = entry.strip().lower()
        if not entry:
            continue
        if entry.startswith('@'):
            if address.endswith(entry):
                return True
        elif address == entry:
            return True
    return False


def _reason(name, text):
    return '%s: %s' % (name if name == DEFAULT_NAME else '業務ルール（%s）' % name, text)


def _tokens(operation):
    """操作名を語に分ける（_ - . 空白と camelCase で区切り、小文字）。"""
    spaced = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', operation or '')
    return [t for t in re.split(r'[^A-Za-z0-9]+', spaced.lower()) if t]


def _has_word(operation, words):
    """操作名の語のどれかが、words の語そのもの（-s・-es・-ed・-ing の形も）か。部分一致はしない（bookmarks を book と取らない）。"""
    tokens = _tokens(operation)
    for word in words:
        word = (word or '').strip().lower()
        if not word:
            continue
        forms = (word, word + 's', word + 'es', word + 'ed', word + 'd', word + 'ing', word.rstrip('e') + 'ing')
        if any(t in forms for t in tokens):
            return word
    return None


def decide(tool_name, tool_input, rules, server='', name=DEFAULT_NAME):
    """(判定, 理由)。判定は deny・ask・none。rules は business_rules.parse の結果。"""
    text, _ = split_tool(tool_name, server)
    operation = str(tool_name or '').rsplit('__', 1)[-1]   # 語に分けるので、camelCase の形のまま
    if any(w in text for w in MAIL_WORDS) and _has_word(operation, MAIL_SEND_WORDS):
        mode = rules.get('mail_send')
        if mode == 'deny':
            return DENY, _reason(name, 'メールの送信は「しない」です。送らずに、下書きか案として利用者に見せてください。')
        if mode == 'ask':
            return ASK, _reason(name, 'メールの送信は「確認してから」です。宛先と本文を利用者に見せて承認を得てください。')
        if mode == 'allowlist':
            found = recipients(tool_input)
            if not found:
                return ASK, _reason(name, 'メールの送信は「許した宛先だけ」ですが、宛先を確かめられません。宛先と本文を利用者に見せて承認を得てください。')
            entries = rules.get('mail_allowed') or []
            if not all(allowed(a, entries) for a in found):
                return DENY, _reason(name, 'メールの送信は「許した宛先だけ」です。許していない宛先が含まれるため送りません。利用者に伝えて、指示を待ってください。')
            return NONE, ''
        if mode == 'free':
            return NONE, ''
    elif any(w in text for w in CALENDAR_WORDS):
        for key, label, verbs in CALENDAR_VERBS:
            if _has_word(operation, verbs):
                mode = rules.get(key)
                if mode == 'deny':
                    return DENY, _reason(name, '予定の%sは「しない」です。実行せずに、提案として利用者に見せてください。' % label)
                if mode == 'ask':
                    return ASK, _reason(name, '予定の%sは「確認してから」です。内容を利用者に見せて承認を得てください。' % label)
                if mode == 'free':
                    return NONE, ''
                break
    word = _has_word(operation, rules.get('tool_words') or [])
    if word:
        return ASK, _reason(name, '取り消せない操作（操作名に「%s」を含む道具）です。実行の前に、内容を利用者に見せて承認を得てください。' % word)
    return NONE, ''


def load_rules(vault=None):
    """(決まりの辞書, 出どころの名前)。初回設定が済んでいない（記憶フォルダが決まっていない・無い）ときは (None, '')。
    順は、残っている business-rules.md、無ければ既定に config.json の "guard" を重ねたもの。"""
    import business_rules
    import vault_names
    import work_config
    if vault is None:
        try:
            vault = work_config.vault_path()
        except work_config.VaultNotConfigured:
            if work_config.vault_access() != 'connector':
                return None, ''
    if vault is not None:
        if not os.path.isdir(str(vault)):
            return None, ''
        names = vault_names.load(vault)
        rules = business_rules.load(vault, names)
        if rules is not None:
            return rules, names.get(business_rules.KEY) or business_rules.DEFAULT_NAME
    rules = dict(DEFAULT_RULES)
    local = work_config.load().get('guard')
    if isinstance(local, dict):
        for key, value in local.items():
            if key in rules and isinstance(value, type(rules[key])):
                rules[key] = value
    return rules, DEFAULT_NAME


def evaluate(tool_name, tool_input, server='', vault=None):
    """(判定, 理由)。どんな失敗でも (none, '')。"""
    try:
        rules, name = load_rules(vault)
        if rules is None:
            return NONE, ''
        return decide(tool_name, tool_input, rules, server, name)
    except Exception:
        return NONE, ''


def render(host, fmt, decision, reason):
    """入口が期待する出力の文字列。出さないときは None。"""
    if fmt == 'cursor':
        if decision not in (DENY, ASK):
            return '{}'
        return json.dumps({'permission': decision, 'user_message': reason, 'agent_message': reason}, ensure_ascii=False)
    if decision not in (DENY, ASK):
        return None
    if host == 'codex' and decision == ASK:   # Codex は ask を扱えず素通しになる。止めずに、確認を促す文脈だけ渡す
        return json.dumps({'hookSpecificOutput': {'hookEventName': EVENT_NAME,
                                                  'additionalContext': reason + ' 利用者の承認が無ければ、この操作は実行しない。'}}, ensure_ascii=False)
    return json.dumps({'hookSpecificOutput': {'hookEventName': EVENT_NAME, 'permissionDecision': decision, 'permissionDecisionReason': reason}}, ensure_ascii=False)


def tool_input_of(payload):
    """フックの入力から道具の入力（辞書）。Cursor は JSON の文字列で来るので読む。読めなければ空。"""
    value = payload.get('tool_input') if isinstance(payload, dict) else None
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, (dict, list)) else {}


def hook_output(host, fmt, payload):
    """フックの入口（hook.py pre-tool）。出力の文字列か None。例外は出さない（失敗は「決めない」）。"""
    try:
        if not isinstance(payload, dict) or not isinstance(payload.get('tool_name'), str):
            return '{}' if fmt == 'cursor' else None
        server = payload.get('mcp_server_name') or payload.get('server_name') or ''
        decision, reason = evaluate(payload['tool_name'], tool_input_of(payload), server if isinstance(server, str) else '')
        return render(host, fmt, decision, reason)
    except Exception:
        return '{}' if fmt == 'cursor' else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check',))
    parser.add_argument('--tool', required=True, help='道具の名前（例: mcp__gmail__send_message）')
    parser.add_argument('--input', default='{}', help='道具の入力（JSON）')
    parser.add_argument('--server', default='', help='入口の名前（Cursor の mcp_server_name など）')
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    args = parser.parse_args(argv)
    try:
        value = json.loads(args.input)
    except ValueError:
        value = {}
    decision, reason = evaluate(args.tool, value, args.server, args.vault)
    print(json.dumps({'contract': CONTRACT, 'decision': decision, 'reason': reason or None}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        code = main()
    except SystemExit as error:
        code = error.code if isinstance(error.code, int) else 0
    except Exception:
        code = 0
    try:
        sys.stdout.flush()
    except Exception:
        pass
    os._exit(code)
