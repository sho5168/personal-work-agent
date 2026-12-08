"""全入口の SessionStart: separate trusted project procedures from retrieved vault text.

どの失敗でも会話を止めない（memory_boot.main と同じく、例外を飲み込んで終了コード 0 で終わる）。
"""
import json
import os
from pathlib import Path
import shlex
import sys

import memory_boot


def shell_quote(value):
    """Windows は PowerShell、ほかの環境は POSIX シェル用に1語を囲む。"""
    value = str(value)
    if os.name == 'nt':
        # PowerShell の単一引用符内では $ やバッククォートがそのまま渡る。
        quotes = "'\u2018\u2019\u201a\u201b"
        return "'" + ''.join("'" + ch if ch in quotes else ch for ch in value) + "'"
    return shlex.quote(value)


def project_rules():
    # 記憶フォルダのパスは手順文に埋め込まない（recall_project.py はプラグインの設定から記憶フォルダを読む）。
    # インタプリタは、このフックを動かしているもの（python3・py -3・python のどれで起動しても実在する）。
    command = '%s -X utf8 %s' % (shell_quote(sys.executable or 'python3'),
                                 shell_quote(Path(__file__).resolve().with_name('recall_project.py')))
    if os.name == 'nt':
        command = '& ' + command
    return (f'案件が特定できたら {command} search '
            '--project 案件の相対パス --query 作業名 を実行する。別案件の記憶は混ぜない。'
            'lessons と relations の根拠・後継を1段読み、適用条件の合う事実を回答に使う。'
            '必要な矛盾は ask --project ... --note ... --id ... で記録し、ask=trueなら本人に質問する。'
            '明示回答は resolve に同じ引数と --answer 回答 --condition 適用条件を渡して保存する。'
            'pending は再質問せず、decisions は条件を確認して再利用する。'
            'source_cards は verified=true の原本を開き、指定シートまたはページを確認して回答に使う。')


def rules_prefix():
    """案件の手順文（記憶フォルダの外＝データの境界の外で渡す）。初回設定が済んでいない・WORK_AGENT_MEMORY_BOOT=0 のときは空。"""
    try:
        if os.environ.get('WORK_AGENT_MEMORY_BOOT', '').strip() != '0':
            state, vault = memory_boot.setup_state()
            if state == 'ready' and vault is not None:
                return project_rules() + '\n\n'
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
