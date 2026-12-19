"""Codex / Claude Code lifecycle gate. Only hooks write state; no transcript or shell history is stored."""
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
MAX_BLOCKS = 3  # 1会話で Stop を止める回数の上限。満たせない門で堂々巡りしない
STOP_REASON = '業務スキルの実行後の漏れ確認がまだ記録されていないため、終わる前に確認する。\n'
GIVE_UP = '業務スキルの実行後の漏れ確認が記録されないまま終わりました（停止は上限の%d回に達したため）。必要なら、あとで監査を行ってください。' % MAX_BLOCKS


def internal_names():
    # Skills shipped in this plugin are never business skills (derived at runtime from skills/).
    names = set(INTERNAL)
    try:
        names.update(p.name for p in (BASE / 'skills').iterdir() if p.is_dir())
    except OSError:
        pass
    return names


HELP = '"' + (sys.executable or 'python3') + '" -B -X utf8 "' + str(Path(__file__).resolve()) + '" '
SKILLS_HELP = '"' + (sys.executable or 'python3') + '" -B -X utf8 "' + str(Path(__file__).resolve().with_name('audit_skills.py')) + '" '


def split_by_audit(event, names):
    # (audit=true の名前, 未定の名前)。分類できないときは、どちらにも入れない（何も止めない）。
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import audit_skills
        args = event.get('tool_input')
        src = ' '.join(str(v) for v in args.values()).replace('\\', '/') if isinstance(args, dict) else ''
        audit, unknown = [], []
        for name in names:
            hint = re.search(r'([^\s"\']+/' + re.escape(name) + r'/SKILL\.md)', src)
            got = audit_skills.classify(name, os.path.expandvars(os.path.expanduser(hint[1])) if hint else None)
            if got.get('audit') is True:
                audit.append(name)
            elif got.get('audit') is None:
                unknown.append(name)
        return audit, unknown
    except Exception:
        return [], []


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
        skill = args.get('skill', args.get('name', ''))
        names = [skill.split(':')[-1]] if isinstance(skill, str) else []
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


REQUIRED = {'scope', 'checked', 'steps', 'finding', 'verdict'}
OPTIONAL = {'evidence', 'normal', 'abnormal', 'normal_passed', 'abnormal_rejected'}
STATUS = ('済み', '未済み', '確かめられない')


def assess(record):
    # Compare identifiers, not counts. 未済み needs concrete evidence; a failed audit is a finding, never a pass.
    def labels(key):
        items = record.get(key)
        if not isinstance(items,list) or not items or not all(isinstance(x,str) and x.strip() for x in items):
            raise ValueError(key)
        return items
    if not isinstance(record,dict) or not REQUIRED <= set(record) or set(record) - REQUIRED - OPTIONAL:
        raise ValueError('監査記録の項目を確認（scope・checked・steps・finding・verdict が必須）')
    want, got = labels('scope'), labels('checked')
    steps = record.get('steps')
    if not isinstance(steps,list) or not steps or not all(
            isinstance(s,dict) and set(s)=={'step','status','evidence'} and s['status'] in STATUS
            and all(isinstance(s[k],str) and s[k].strip() for k in ('step','evidence')) for s in steps):
        raise ValueError('steps は {step, status(済み/未済み/確かめられない), evidence} の一覧')
    if '対象ID' in want or any(s['step']=='手順の名前' for s in steps) or record.get('normal')=='正常例と結果':
        raise ValueError('テンプレートを実例に置換')
    if len(set(want)) != len(want):
        raise ValueError('scope IDs must be unique')
    reasons = []
    if set(want) != set(got) or len(set(got)) != len(got):
        reasons.append('対象の漏れ・重複・範囲外')
    if any(s['status']=='未済み' for s in steps):
        reasons.append('未済みの手順あり')
    for key in ('finding',) + tuple(k for k in ('evidence','normal','abnormal') if k in record):
        if not isinstance(record.get(key),str) or not record[key].strip():
            raise ValueError(key)
    if 'normal' in record and record.get('normal')==record.get('abnormal'):
        raise ValueError('テンプレートを実例に置換')
    for key in ('normal_passed','abnormal_rejected'):
        if key in record and not isinstance(record[key],bool):
            raise ValueError(key)
        if record.get(key) is False:
            reasons.append('正常・異常の判別未確認')
    if record.get('verdict') not in ('ok','issue','pending'):
        raise ValueError('verdict')
    if reasons and record['verdict']=='ok':
        raise ValueError('、'.join(dict.fromkeys(reasons)))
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
            'scopeは依頼から決めた全対象ID（件数の概念が無ければ["全体"]）、checkedは実際の確認ID。'
            'stepsは実行したスキルの手順・完了条件を1つずつ、statusは済み／未済み／確かめられない、evidenceは見た根拠。'
            '未済みは具体的な根拠があるときだけ。迷えば確かめられない（verdictはpending）。漏れが無ければverdictはok。'
            'normal・abnormal・normal_passed・abnormal_rejected・evidenceは、判定方法を試したときだけ足してよい。'
            '\n{"scope":["対象ID"],"checked":["対象ID"],"steps":[{"step":"手順の名前","status":"済み","evidence":"見た根拠"}],'
            '"finding":"確認結果","verdict":"ok"}\n次を単独実行し、監査記録を確認する。\n'
            + HELP + 'submit ' + rid + ' "<記録ファイルのパス>"')


def ask_text(names):
    return ('、'.join(names) + ' は業務スキルかどうか未設定（スキルの印も設定の一覧も無い）。報告より先に、利用者へ1回だけ'
            '「このスキルを業務スキルとして、終わったあとに監査しますか」と尋ねる（スキルごと）。答えは次で記録し、二度と尋ねない（する=on、しない=off）。\n'
            + SKILLS_HELP + 'set "<スキル名>" on|off\n'
            '「する」なら、記録のあと ' + HELP + 'begin "<スキル名>" を単独実行して、今回の実行を監査する。')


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
    try:
        data = json.loads(bytes.fromhex(payload).decode())
    except (ValueError, UnicodeDecodeError):   # 壊れた記録は無視する（フックは止めない）
        return None
    return data if isinstance(data, list) and len(data) == 2 else None


def handle(e, directory, host='codex'):
    event=e['hook_event_name']
    if event=='Stop' and e.get('stop_hook_active') is True:
        return {}  # already continued by a Stop hook: never block twice in a row
    names=detect(e)
    unknown=[]
    if names and event in ('PreToolUse','PostToolUse'):
        names,unknown=split_by_audit(e,names)  # 業務スキル(audit=true)だけ監査する。未定は尋ねるだけ
    data=receipt(e) if event=='PostToolUse' else None
    if event not in ('Stop','Interrupt') and not names and not data and not (unknown and event=='PostToolUse'):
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
        db.execute('CREATE TABLE IF NOT EXISTS asked(session TEXT,skill TEXT,PRIMARY KEY(session,skill))')
        db.execute('CREATE TABLE IF NOT EXISTS stops(session TEXT PRIMARY KEY,n INTEGER)')
        db.execute('BEGIN IMMEDIATE')
        try:
            row=db.execute("SELECT id,skill FROM runs WHERE session=? AND status='open' ORDER BY rowid LIMIT 1",(session,)).fetchone()
            if event=='Interrupt':
                db.execute("UPDATE runs SET status='interrupted' WHERE session=? AND status='open'",(session,))
                return {}
            if event=='Stop':
                if not row:
                    return {}
                done=db.execute('SELECT n FROM stops WHERE session=?',(session,)).fetchone()
                done=done[0] if done else 0
                if done>=MAX_BLOCKS:
                    db.execute("UPDATE runs SET status='unrecorded' WHERE session=? AND status='open'",(session,))
                    return {'systemMessage':GIVE_UP}
                db.execute('INSERT OR REPLACE INTO stops VALUES(?,?)',(session,done+1))
                return context(event,STOP_REASON+instructions(row))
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
                tail='指摘・確かめられない点だけ短く報告する。' if verdict!='ok' else '指摘が無ければ利用者へ追加の報告はしない。'
                return context(event,f'監査記録済み {rid} {verdict}。作業記録に[監査]の1行を残す。'+tail)
            resp=e.get('tool_response')
            if isinstance(resp,dict) and (resp.get('exit_code',0)!=0 or resp.get('isError')):
                return {}
            call=e.get('tool_use_id')
            if not call and host=='claude-code':  # 古い Claude Code は tool_use_id を渡さない
                call=hashlib.sha256(json.dumps([e.get('tool_name'),e.get('tool_input')],sort_keys=True,default=str).encode()).hexdigest()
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
            ask=[n for n in unknown if db.execute('INSERT OR IGNORE INTO asked VALUES(?,?)',(session,n)).rowcount]
            notes=[]
            if opened:
                notes.append('業務を登録。完了時に監査する。\n'+instructions(opened[0]))
            if ask:
                notes.append(ask_text(ask))
            return context(event,'\n'.join(notes)) if notes else {}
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
        if len(sys.argv)!=4:
            raise SystemExit('submit RUN_ID RECORD_FILE')
        if not re.fullmatch('[0-9a-f]{32}',sys.argv[2]):
            raise SystemExit('invalid run ID')
        record=json.loads(Path(sys.argv[3]).read_text(encoding='utf-8-sig'))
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
        host = 'claude-code' if sys.argv[1:3] == ['--host', 'claude-code'] else 'codex'
        if host == 'claude-code':
            base = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home()/'.claude')
        else:
            base = Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
        out = handle(e, base/'personal-work-agent', host)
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
