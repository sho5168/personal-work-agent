"""【互換の入口】全入口の SessionStart。0.26.0 から、フックの定義ファイルは scripts/hook.py（one-memory）を1つ呼ぶ。
案件の手順文は、hook.py の部品 project_rules（memory_extension.hook_components）として、記憶の要点の前（データの区切りの外）に渡す。

このファイルは、古い登録・手での実行（--print）・旧い名前（shell_quote・project_rules）のために、これまでと同じ出力で動く。
どの失敗でも会話を止めない（memory_boot.main と同じく、例外を飲み込んで終了コード 0 で終わる）。docs/compat.md。
"""
import json
import os
import sys

import memory_boot


from recall_project import project_rules, shell_quote  # noqa: F401  （旧い名前。正本は one-memory の recall_project.py）


def rules_prefix():
    """案件の手順文（記憶フォルダの外＝データの境界の外で渡す）。初回設定が済んでいない・WORK_AGENT_MEMORY_BOOT=0 のときは空。
    条件は memory_extension.project_rules_text（hook.py の部品 project_rules と同じ）。"""
    try:
        import memory_extension
        text = memory_extension.project_rules_text()
        if text:
            return text + '\n\n'
    except Exception:
        pass   # 案件の手順文が作れなくても、記憶の要点は渡す
    return ''


def emit(out):
    print(json.dumps(out, ensure_ascii=False))
    sys.stdout.flush()


def main_print(host):
    sys.stdout.write(rules_prefix() + memory_boot.memory_context(host=host, side_effects=False) + '\n')
    return 0


def main_antigravity(host):
    memory_boot.read_payload()
    try:
        # 手順文はデータの囲みの外（systemMessage の先頭）、記憶フォルダの内容は囲みの中
        text = rules_prefix() + memory_boot.combined(host=host, wrap=True)
        out = {'injectSteps': [{'systemMessage': {'systemMessage': text}}]}
    except Exception:
        out = {}
    emit(out)
    return 0


def main_cursor(host):
    memory_boot.read_payload()
    try:
        out = {'additional_context': rules_prefix() + memory_boot.combined(host=host)}
    except Exception:
        out = {}
    emit(out)
    return 0


def main_claude(host):
    if sys.stdin is None or sys.stdin.isatty():
        return 0
    payload = memory_boot.read_payload()
    if not isinstance(payload, dict):
        return 0
    event = payload.get('hook_event_name')
    if host == 'codex':
        event = event or payload.get('hookEventName') or 'SessionStart'
    if event != 'SessionStart':
        return 0
    context = memory_boot.combined(host=host)
    context = rules_prefix() + context
    emit({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': context}})
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = memory_boot.parse_args(argv)
        host = memory_boot.resolve_host(args)
        if args.show:
            return main_print(host)
        if args.write_file:
            return memory_boot.main(argv)
        if args.fmt == 'antigravity':
            return main_antigravity(host)
        if args.fmt == 'cursor':
            return main_cursor(host)
        return main_claude(host)
    except Exception:
        if '--format' in argv and ('antigravity' in argv or 'cursor' in argv):
            try:
                print('{}')
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    code = main()
    try:
        sys.stdout.flush()
    except Exception:
        pass
    os._exit(code)
