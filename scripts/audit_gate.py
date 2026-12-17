"""Codex lifecycle gate. Only hooks write state; no transcript or shell history is stored."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import uuid

BASE = Path(__file__).resolve().parents[1]
AUDIT = BASE / 'skills' / 'audit-skill-run' / 'SKILL.md'
INTERNAL = {'audit-skill-run', 'using-personal-work-agent', 'agent-core',
            'memory-core', 'memory-conventions', 'memory-bootstrap', 'memory-index'}
NAME = r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}'
PATH = re.compile(r'(?:^|/)(?:skills|migrated-command-skills)/(\.system/)?(' + NAME +
                  r')/(SKILL\.md\b|scripts/[\w.-]+)', re.I)
MARK = 'PWA_AUDIT_RECEIPT:'


def internal_names():
    # Skills shipped in this plugin are never business skills (derived at runtime from skills/).
    names = set(INTERNAL)
    try:
        names.update(p.name for p in (BASE / 'skills').iterdir() if p.is_dir())
    except OSError:
        pass
    return names


HELP = '"' + (sys.executable or 'python3') + '" -B -X utf8 "' + str(Path(__file__).resolve()) + '" '


def detect(event):
    args = event.get('tool_input') or {}
    if not isinstance(args, dict):
        return []
    tool = event.get('tool_name', '').lower()
    cmd = args.get('command', args.get('cmd', ''))
    if isinstance(cmd, list):
        cmd = ' '.join(cmd)
    if not isinstance(cmd,str):
        cmd=''
    if tool == 'skill':
        names = [args.get('skill', '').split(':')[-1]]
    else:
        src = str(args.get('file_path') or args.get('path') or cmd).replace('\\', '/')
        if re.search(r'\baudit_gate\.py["\x27]?\s+submit\b', src):
            return []
        names = re.findall(r'\baudit_gate\.py["\x27]?\s+begin\s+(' + NAME + r')\b', src)
        if '/skills/' not in src and re.search(r'\b(?:Get-Content|cat|type|head|more)\b',src,re.I):
            names.extend(re.findall(r'(?:^|[/\s\x27"])([\w.-]+)/SKILL\.md\b',src,re.I))
        for system, name, part in PATH.findall(src):
            if system:
                continue  # Codex system skills are never business skills
            if part.lower() == 'skill.md' or re.search(r'\b(python[0-9.]*|py|node|bash|pwsh)\b',src,re.I):
                names.append(name)
    skip = internal_names()
    return list(dict.fromkeys(n for n in names if re.fullmatch(NAME,n) and n not in skip))


def assess(record):
    # Compare identifiers, not counts. A failed audit is recorded as a finding, never as a pass.
    def labels(key):
        items = record.get(key)
        if not isinstance(items,list) or not items or not all(isinstance(x,str) and x.strip() for x in items):
            raise ValueError(key)
        return items
    if not isinstance(record,dict) or set(record) != {'scope','checked','evidence','normal','abnormal','normal_passed','abnormal_rejected','finding','verdict'}:
        raise ValueError('監査記録の項目を確認')
    if record.get('scope')==['対象ID'] or record.get('normal')=='正常例と結果' or record.get('normal')==record.get('abnormal'):
        raise ValueError('テンプレートを実例に置換')
    want, got = labels('scope'), labels('checked')
    if len(set(want)) != len(want):
        raise ValueError('scope IDs must be unique')
    reasons = []
    if set(want) != set(got) or len(set(got)) != len(got):
        reasons.append('対象の漏れ・重複・範囲外')
    for key in ('evidence','normal','abnormal','finding'):
        if not isinstance(record.get(key),str) or not record[key].strip():
            raise ValueError(key)
    if record.get('normal_passed') is not True or record.get('abnormal_rejected') is not True:
        reasons.append('正常・異常の判別未確認')
    if record.get('verdict') not in ('ok','issue','pending'):
        raise ValueError('verdict')
    if reasons and record['verdict']=='ok':
        raise ValueError('、'.join(reasons))
    return record['verdict']


def context(event, msg):
    if event == 'Stop':
        return {'decision':'block','reason':msg}
    out = {'hookEventName':event}
    if event == 'PreToolUse':
        out.update(permissionDecision='deny',permissionDecisionReason=msg)
    else:
        out['additionalContext']=msg
    return {'hookSpecificOutput':out}


def instructions(row):
    rid, name = row
    return (f'未監査 {name} / {rid}。業務を終えたら次の業務・完了報告より先に以下を実施。'
            '同じIDは再監査せず途中から再開する。監査自体は対象外。\n'
            + AUDIT.read_text(encoding='utf-8-sig') +
            '\n秘密・個人情報を含めず、以下のJSONの例を実際の照合内容で置き換え、作業用ファイルに保存する。'
            'scopeは依頼から決めた全対象ID、checkedは実際の確認ID。異常例を見逃した場合や証拠不足はissueまたはpendingで報告する。'
            '\n{"scope":["対象ID"],"checked":["対象ID"],"evidence":"照合資料・版","normal":"正常例と結果",'
            '"abnormal":"異常例と結果","normal_passed":true,"abnormal_rejected":true,'
            '"finding":"確認結果","verdict":"ok"}\n次を単独実行し、監査記録を確認する。\n'
            + HELP + 'submit ' + rid + ' "<記録ファイルのパス>"')


def receipt(event):
    args = event.get('tool_input') or {}
    if not isinstance(args,dict) or not re.search(r'audit_gate\.py["\x27]?\s+submit\b',str(args.get('command') or args.get('cmd'))):
        return None
    out = event.get('tool_response')
    if isinstance(out,dict):
        out = out.get('output',out.get('stdout',out.get('text','')))
    if isinstance(out,str) and out.strip().startswith('{'):
        try:
            doc=json.loads(out)
            out=doc.get('output',doc.get('stdout',out))
        except ValueError:
            pass
    if not isinstance(out,str) or MARK not in out:
        return None
    match=re.search(MARK+r'([0-9a-f]+)',out)
    if not match:return None
    payload=match[1]
    return json.loads(bytes.fromhex(payload).decode())


def handle(e, directory):
    event=e['hook_event_name']
    if event=='Stop' and e.get('stop_hook_active') is True:
        return {}  # already continued by a Stop hook: never block twice in a row
    names=detect(e)
    data=receipt(e) if event=='PostToolUse' else None
    if event not in ('Stop','Interrupt') and not names and not data:
        return {}
    session=e.get('session_id')
    if not session:
        raise ValueError('session_id')
    if event in ('Stop','Interrupt') and not (directory/'audit.sqlite3').exists():
        return {}
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(directory/'audit.sqlite3',timeout=3)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,session TEXT,skill TEXT,status TEXT,record TEXT,created DEFAULT CURRENT_TIMESTAMP)')
        db.execute('CREATE TABLE IF NOT EXISTS seen(session TEXT,call TEXT,PRIMARY KEY(session,call))')
        db.execute('BEGIN IMMEDIATE')
        try:
            row=db.execute("SELECT id,skill FROM runs WHERE session=? AND status='open' ORDER BY rowid LIMIT 1",(session,)).fetchone()
            if event=='Interrupt':
                db.execute("UPDATE runs SET status='interrupted' WHERE session=? AND status='open'",(session,))
                return {}
            if event=='Stop':
                return context(event,instructions(row)) if row else {}
            explicit='audit_gate.py' in str(e.get('tool_input')) and 'begin' in str(e.get('tool_input'))
            if event=='PreToolUse':
                if len(names)>1:
                    return context(event,'業務スキルは1件ずつ開始する。')
                if row and names and (names[0]!=row[1] or explicit or e.get('tool_name')=='Skill'):
                    return context(event,instructions(row))
                return {}
            if event!='PostToolUse':
                return {}
            if data:
                rid,record=data
                if not row or row[0]!=rid:
                    return context(event,'対象外または記録済みの監査ID。追加の記録なし。')
                try:
                    verdict=assess(record)
                except ValueError as exc:
                    return context(event,'記録未受理。証拠を訂正して同じIDで再提出: '+str(exc))
                db.execute("UPDATE runs SET status=?, record=? WHERE id=? AND status='open'",
                           (verdict,json.dumps(record,ensure_ascii=False),rid))
                return context(event,f'監査記録済み {rid} {verdict}。指摘・未確認は必ず報告する。')
            resp=e.get('tool_response')
            if isinstance(resp,dict) and (resp.get('exit_code',0)!=0 or resp.get('isError')):
                return {}
            call=e.get('tool_use_id')
            if not call:
                raise ValueError('tool_use_id')
            if not db.execute('INSERT OR IGNORE INTO seen VALUES(?,?)',(session,call)).rowcount:
                return {}
            opened=[]
            for name in names:
                if db.execute("SELECT 1 FROM runs WHERE session=? AND skill=? AND status='open'",(session,name)).fetchone():
                    continue
                rid=uuid.uuid4().hex
                db.execute("INSERT INTO runs(id,session,skill,status) VALUES(?,?,?,'open')",(rid,session,name))
                opened.append((rid,name))
            if opened:
                return context(event,'業務を登録。完了時に監査する。\n'+instructions(opened[0]))
            return {}
        except Exception:
            db.rollback()
            raise
        finally:
            db.commit()
    finally:
        db.close()


def main():
    if sys.argv[1:2]==['begin']:
        if len(sys.argv)!=3 or not re.fullmatch(NAME,sys.argv[2]) or sys.argv[2] in internal_names():
            raise SystemExit('begin SKILL_NAME')
        print('監査登録リクエスト。フックからのID通知を確認する。')
    elif sys.argv[1:2]==['submit']:
        record=json.loads(Path(sys.argv[3]).read_text(encoding='utf-8-sig'))
        if not re.fullmatch('[0-9a-f]{32}',sys.argv[2]):
            raise SystemExit('invalid run ID')
        packet=json.dumps([sys.argv[2],record],ensure_ascii=False).encode().hex()
        if len(packet)>7500:
            raise SystemExit('記録が長すぎます。対象は範囲IDにまとめ、証拠は保存先と要点を記載してください。')
        print(MARK+packet)
    else:
        run_hook()


def safe_output(event):
    # A failure inside the hook must never block or deny: only PostToolUse may carry a note.
    if event == 'PostToolUse':
        return {'hookSpecificOutput':{'hookEventName':event,
                'additionalContext':'監査管理エラー。監査の登録を確認できませんでした。'}}
    return {}


def run_hook():
    event = None
    try:
        e = json.load(sys.stdin)
        if isinstance(e, dict):
            event = e.get('hook_event_name')
        folder = Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'personal-work-agent'
        out = handle(e, folder)
        if not isinstance(out, dict):
            out = safe_output(event)
    except BaseException:
        out = safe_output(event)
    try:
        print(json.dumps(out, ensure_ascii=False))
    except Exception:
        print('{}')
    sys.stdout.flush()


if __name__=='__main__':
    main()
