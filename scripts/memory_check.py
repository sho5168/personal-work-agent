"""覚え忘れの点検（Stop の番人）。標準ライブラリだけ（Python 3.9 互換）。読むだけで、何も書かない・残さない。

この回の依頼に、決定・好み・訂正・「覚えて」らしい言葉があるのに、記憶フォルダへ書いた跡が無いときだけ、答えを1回だけ差し戻す。
言葉の一致は候補を絞るためだけで、残す価値があるかは差し戻された AI が決める（雑談の回は差し戻さない）。

    python -X utf8 scripts/hook.py stop --host claude-code|codex < フックの入力(JSON)    （フックの入口。hooks/*.json が呼ぶ）

「書いた跡」は、記憶フォルダの中を指す書き込み（編集の道具・追記のスクリプト・リダイレクト）か、ストレージのコネクタの作成・更新。
迷うときは書いたとみなす（余計な差し戻しを避ける）。取りこぼしは、これまでどおり日記の拾い直しと記憶整理が拾う。
限り: 見るのは Claude Code と Codex だけ。どんな失敗（記録が無い・壊れている・知らない形・例外）でも、何も決めない（通す）。
"""
import json
import os
import re

import source_check

MAX_PROMPT = 2000   # これより長い依頼は貼り付けが主なので、終わりの部分だけ見る
OPT_OUT = re.compile(r'覚えないで|覚えなくて|記憶しないで|記録しないで|忘れて|(?i:don\'t remember|do not remember|forget (this|that|it))')
SIGNAL = re.compile(
    # はっきり頼んだ
    r'(覚えて|覚えといて|記憶して)(おいて|ください|くれ|ほしい|欲しい|ね|よ)*(?=[。！!、,\s」]|$)|忘れないで'
    # 決めた
    r'|(これ|それ|こっち)(で|に)(決定|決まり|決め|いこう|いきます)|に(決めた|決定|します|する(?=[。！!\s]|$))|ことに(した|する|します)|(案|方向)でいこう'
    # 好み・これからの進め方
    r'|今後は|これからは|次(回)?から|毎回|いつも|(が|は)(好き|嫌い|苦手)|好みは'
    # 訂正
    r'|じゃなくて|ではなくて?[、,]|そうじゃな|違(う|います)(よ|ね)?(?=[。！!、\s]|$)|やめて(ほしい|ください|ね|よ)?(?=[。！!\s]|$)'
    r'|(?i:\b(please remember|remember (this|that)\b(?! \?)|from now on|i prefer|i(\'ve)? decided|let\'s go with)\b)')
FILE_TOOLS = ('Write', 'Edit', 'MultiEdit', 'NotebookEdit', 'apply_patch', 'FileChange')
SHELL_WRITE = re.compile(r'>|\btee\b|\bmv\b|\bcp\b|Set-Content|Add-Content|Out-File|apply_patch|write_text|\.write\(')
CONNECTOR_WRITE = re.compile(r'(?i)(create|update|write|append|upload|insert|edit|save)')
NOT_STORAGE = re.compile(r'(?i)(calendar|gmail|mail|slack|event|draft|message|label)')
REASON = ('[覚え忘れの点検] この回の利用者の言葉に、残す価値があるかもしれないこと（決定・好み・訂正・「覚えて」）がありましたが、記憶フォルダに書いた跡がありません。'
          '残す価値があれば、記憶の書く規則どおりに記憶フォルダへ書いて、何を記録したかを1行で伝えてください。'
          'その場かぎりの指示・雑談・質問、記録しないと言われたこと、もう書いてあること、アプリの好み設定に入れる決まりなら、何も書かないでください。'
          'どちらの場合も、直前の答えは繰り返さないでください（書かないときは「記録することはありません」の1行だけ）。')


def has_signal(prompt):
    text = prompt.strip()
    if len(text) > MAX_PROMPT:
        text = text[-300:]
    if OPT_OUT.search(text):
        return False
    return any(SIGNAL.search(part) for part in re.split(r'(?<=[。．！？!?\n])', text) if not part.rstrip().endswith(('？', '?')))


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield str(key)   # Codex の FileChange は、パスがキー
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def vault_marks(vault):
    """記憶フォルダを指す書き方（絶対パスと ~/ 始まり）。区切りは / にそろえる。"""
    if vault is None:
        return []
    full = str(vault).replace('\\', '/').rstrip('/').lower()
    home = os.path.expanduser('~').replace('\\', '/').rstrip('/').lower()
    marks = [full]
    if full.startswith(home + '/'):
        marks.append('~' + full[len(home):])
    return marks


def wrote(calls, vault):
    marks = vault_marks(vault)
    for name, data in calls:
        text = '\n'.join(_strings(data)).replace('\\', '/').lower()
        if 'memory_append' in text:
            return True
        inside = any(mark in text for mark in marks)
        if inside and (name in FILE_TOOLS or SHELL_WRITE.search(text)):
            return True
        if (name.startswith('mcp__') or isinstance(data, dict) and data.get('type') == 'McpToolCall') \
                and CONNECTOR_WRITE.search(name) and not NOT_STORAGE.search(name):
            return True
    return False


def hook_output(host, payload):
    """差し戻すときは、フックの出力（JSON の文字列）。それ以外は None。"""
    try:
        if host not in source_check.HOSTS or not isinstance(payload, dict) or payload.get('stop_hook_active') is not False:
            return None
        calls, prompt = source_check.turn(host, payload)
        if not prompt or prompt.lstrip().startswith('<') or not has_signal(prompt):   # < で始まるのは、入口が差し込んだ文
            return None
        import session_log
        if session_log.match_schedule(prompt) is not None:
            return None
        import memory_boot
        state, vault = memory_boot.setup_state()
        if state != 'ready' or wrote(calls, vault):
            return None
        return json.dumps({'decision': 'block', 'reason': REASON}, ensure_ascii=False)
    except Exception:
        return None
