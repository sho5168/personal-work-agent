"""Codex startup: separate trusted project procedures from retrieved vault text."""
import json
import os
import sys

import memory_boot


def project_rules(vault):
    from pathlib import Path
    project_tool = Path(__file__).resolve().with_name('recall_project.py')
    return (f'案件が特定できたら python -X utf8 "{project_tool}" search --vault "{vault}" '
                 '--project 案件の相対パス --query 作業名 を実行する。別案件の記憶は混ぜない。'
                 'lessons と relations の根拠・後継を1段読み、適用条件の合う事実を回答に使う。'
                 '必要な矛盾は ask --vault ... --project ... --note ... --id ... で記録し、ask=trueなら本人に質問する。'
                 '明示回答は resolve に同じ引数と --answer 回答 --condition 適用条件を渡して保存する。'
                 'pending は再質問せず、decisions は条件を確認して再利用する。'
                 'source_cards は verified=true の原本を開き、指定シートまたはページを確認して回答に使う。')


def main():
    payload = memory_boot.read_payload()
    if not isinstance(payload, dict):
        return
    event = payload.get('hook_event_name') or payload.get('hookEventName') or 'SessionStart'
    if event != 'SessionStart':
        return
    context = memory_boot.combined(host='codex')
    if os.environ.get('WORK_AGENT_MEMORY_BOOT', '').strip() != '0':
        state, vault = memory_boot.setup_state()
        if state == 'ready' and vault is not None:
            context = project_rules(vault) + '\n\n' + context
    print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': context}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
