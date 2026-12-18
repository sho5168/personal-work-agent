"""Exercise the shipped Codex commands with isolated hook events and actual subprocesses."""
import concurrent.futures
from contextlib import closing
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
GATE=ROOT/'scripts/audit_gate.py'
HOOKS=json.loads((ROOT/'hooks/codex.json').read_text(encoding='utf8'))['hooks']
A='Get-Content "$HOME/.codex/skills/review-example/SKILL.md"'
B='python "$HOME/.codex/skills/simulate-example/scripts/dry_run.py"'
STEPS=[dict(step='read rows',status='済み',evidence='fixture v1 rows a,b'),
       dict(step='write summary',status='済み',evidence='summary.md has both rows')]
GOOD=dict(scope=['a','b'],checked=['a','b'],steps=STEPS,finding='2 rows covered',verdict='ok')
SETTINGS=('# 設定\n\n## 監査する業務スキル（audit）\n\n- （例）sample: する\n- review-example: する\n'
          '- simulate-example: する\n- custom-job: する\n- quiet-tool: しない\n')


class AuditGate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.vault=self.base/'vault'
        self.vault.mkdir()
        (self.vault/'settings.md').write_text(SETTINGS,encoding='utf8')
        home=self.base/'home'
        home.mkdir()
        self.env=dict(os.environ,CODEX_HOME=str(self.base/'codex'),HOME=str(home),USERPROFILE=str(home),
                      WORK_AGENT_VAULT=str(self.vault),WORK_AGENT_CONFIG=str(self.base/'none.json'))
        self.session='s'

    def call(self,command,stdin=''):
        return subprocess.run(command,env=self.env,cwd=self.base,input=stdin,
                              capture_output=True,encoding='utf8',check=True).stdout

    @staticmethod
    def argv(entry):
        # Run the real hook: first alternative of the launcher chain, with this interpreter.
        first=entry['hooks'][0]['command'].split(' 2>/dev/null ||')[0]
        argv=shlex.split(first)
        argv=[v.replace('$'+'{PLUGIN_ROOT}',str(ROOT)) for v in argv]
        assert argv[0]=='python3',argv
        return [sys.executable]+argv[1:]

    def raw(self,event,stdin):
        entry,=[v for v in HOOKS[event] if 'audit_gate.py' in str(v)]
        proc=subprocess.run(self.argv(entry),env=self.env,cwd=self.base,input=stdin,
                            capture_output=True,encoding='utf8')
        self.assertEqual(proc.returncode,0)
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    def event(self,event='PostToolUse',cmd=A,call='1',output='',tool='Bash',**extra):
        entry,=[v for v in HOOKS[event] if 'audit_gate.py' in str(v)]
        self.assertTrue(re.match(entry.get('matcher','.*'),tool))
        argv=self.argv(entry)
        body=dict(session_id=self.session,turn_id='turn',hook_event_name=event,
                  tool_name=tool,tool_input={'command':cmd},tool_use_id=call,
                  tool_response=output)
        body.update(extra)
        return json.loads(self.call(argv,json.dumps(body)))

    def rows(self):
        with closing(sqlite3.connect(self.base/'codex/personal-work-agent/audit.sqlite3')) as db:
            return db.execute('SELECT id,skill,status FROM runs ORDER BY rowid').fetchall()

    def submit(self,rid,record=GOOD):
        f=self.base/'proof.json'
        f.write_text(json.dumps(record),encoding='utf8')
        argv=[sys.executable,'-B','-X','utf8',str(GATE),'submit',rid,str(f)]
        receipt=self.call(argv)
        return self.event(cmd=subprocess.list2cmdline(argv),call='submit',
                          output={'output':receipt,'exit_code':0})

    def test_two_jobs_actual_commands(self):
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.event()
        first=self.rows()[0][0]
        self.assertEqual(self.event('Stop',cmd='')['decision'],'block')
        self.assertEqual(self.event('Stop',cmd='',stop_hook_active=True),{})
        self.assertEqual(self.rows()[0][2],'open')
        self.assertEqual(self.event('PreToolUse',B)['hookSpecificOutput']['permissionDecision'],'deny')
        self.assertIn('記録済み',str(self.submit(first)))
        self.submit(first)
        self.event(call='1')
        self.assertEqual(self.event('PreToolUse',B),{})
        self.event(cmd=B,call='2')
        second=self.rows()[-1][0]
        self.assertNotEqual(first,second)
        self.submit(second)
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.assertEqual([x[2] for x in self.rows()],['ok','ok'])

    def test_incomplete_or_failed_check(self):
        self.event()
        rid=self.rows()[0][0]
        missed=[dict(STEPS[0]),dict(step='write summary',status='未済み',evidence='no summary.md')]
        for patch in [dict(checked=['a','a']),dict(checked=['a']),dict(abnormal_rejected=False),
                      dict(normal='n',abnormal='n'),dict(normal_passed=False),dict(finding=''),dict(scope=['対象ID']),
                      dict(steps=missed),dict(steps=[]),dict(steps=[dict(STEPS[0],status='?')]),
                      dict(steps=[dict(STEPS[0],evidence='')]),dict(extra=1),dict(verdict='fine')]:
            self.assertIn('未受理',str(self.submit(rid,dict(GOOD,**patch))),patch)
            self.assertEqual(self.rows()[0][2],'open')
        for key in ('steps','scope','checked','finding','verdict'):
            bad={k:v for k,v in GOOD.items() if k!=key}
            self.assertIn('未受理',str(self.submit(rid,bad)),key)
        self.assertEqual(self.rows()[0][2],'open')
        self.submit(rid,dict(GOOD,verdict='issue',steps=missed,finding='summary missing'))
        self.assertEqual(self.rows()[0][2],'issue')

    def test_new_record_schema(self):
        # no findings is a normal outcome; judgement-method keys are optional but checked when present
        optional=dict(GOOD,evidence='v1',normal='direct accepted',abnormal='piped rejected',normal_passed=True,abnormal_rejected=True)
        unsure=[STEPS[0],dict(step='send',status='確かめられない',evidence='no log to read')]
        for index,(record,state) in enumerate([(GOOD,'ok'),(optional,'ok'),(dict(GOOD,steps=unsure,verdict='pending'),'pending')]):
            self.event(call='c%d'%index,cmd=A if index==0 else B)
            rid=self.rows()[-1][0]
            self.assertIn('監査記録済み',str(self.submit(rid,record)))
            self.assertEqual(self.rows()[-1][2],state)
        # 済み・確かめられないだけなら ok でもよい。pending は未済みを含んでもよい
        self.event(call='c9',cmd=A)
        rid=self.rows()[-1][0]
        missed=[dict(STEPS[0],status='未済み')]
        self.assertIn('記録済み',str(self.submit(rid,dict(GOOD,steps=missed,verdict='pending'))))

    def test_concurrent_and_repeated(self):
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda n:self.event(call=str(n)),range(3)))
        self.assertEqual(len(self.rows()),1)
        rid=self.rows()[0][0]
        self.submit(rid)
        self.event(call='next')
        self.assertEqual(len(self.rows()),2)
        self.assertEqual(self.rows()[1][2],'open')

    def test_interrupt_and_isolation(self):
        self.event()
        rid=self.rows()[0][0]
        self.session='other'
        self.submit(rid)
        self.assertEqual(self.rows()[0][2],'open')
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.session='s'
        self.event('Interrupt',cmd='')
        self.assertEqual(self.rows()[0][2],'interrupted')
        self.assertEqual(self.event('Stop',cmd=''),{})

    def test_recursion_and_explicit_start(self):
        self.assertEqual(self.event(cmd=A.replace('review-example','audit-skill-run')),{})
        self.assertEqual(self.event(cmd='echo hello'),{})
        self.assertEqual(self.event(output={'exit_code':1}),{})
        cmd='python "'+str(GATE)+'" begin custom-job'
        self.event(cmd=cmd,call='start')
        self.assertEqual(self.rows()[0][1],'custom-job')
        self.assertIn('deny',str(self.event('PreToolUse',cmd)))
        self.assertIn('deny',str(self.event('PreToolUse',A+'; '+B)))

    def test_real_skill_read_and_replayed_receipt(self):
        path=self.base/'skills/custom-brief/SKILL.md'
        path.parent.mkdir(parents=True)
        path.write_text('---\nname: custom-brief\nmetadata:\n  audit: true\n---\ncustom-brief\n',encoding='utf8')
        argv=['powershell.exe','-NoProfile','-Command',f'Get-Content -LiteralPath "{path}" -Encoding UTF8'] if os.name=='nt' else ['cat',str(path)]
        out=subprocess.run(argv,capture_output=True,check=True).stdout.decode('utf8','replace')
        self.assertIn('custom-brief',out)
        self.event(cmd=argv[-1] if os.name=='nt' else 'cat '+str(path),output=out)
        rid,name,state=self.rows()[0]
        self.assertEqual((name,state),('custom-brief','open'))
        self.event(cmd=A.replace('review-example','audit-skill-run'),call='audit')
        self.assertEqual(len(self.rows()),1)
        self.submit(rid)
        self.event(cmd=B,call='second')
        self.submit(rid)
        self.assertEqual([x[2] for x in self.rows()],['ok','open'])

    def test_two_submissions_concurrent(self):
        self.event()
        rid=self.rows()[0][0]
        f=self.base/'test.json'
        f.write_text(json.dumps(GOOD),encoding='utf8')
        argv=[sys.executable,str(GATE),'submit',rid,str(f)]
        packet=self.call(argv)
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            outputs=list(pool.map(lambda n:self.event(cmd=subprocess.list2cmdline(argv),call=str(n),output=packet),[2,3]))
        self.assertEqual(sum('監査記録済み' in str(o) for o in outputs),1)
        self.assertEqual(len(self.rows()),1)

    def test_launcher_chain_like_other_hooks(self):
        found=[h['command'] for event in HOOKS.values() for entry in event
               for h in entry['hooks'] if 'audit_gate.py' in h['command']]
        self.assertEqual(len(found),4)
        for command in found:
            self.assertRegex(command,r'^python3 -B -X utf8 .* 2>/dev/null \|\| py -3 -B -X utf8 .* 2>/dev/null \|\| python -B -X utf8 .* 2>/dev/null \|\| true$')

    def test_shipped_skills_are_not_business_runs(self):
        for name in ('setup','briefing','dream','mail-check','study-input','work','self-improvement','skill-template'):
            cmd="sed -n '1,200p' ~/.codex/plugins/pwa/skills/%s/SKILL.md"%name
            self.event(cmd=cmd,call=name)
        self.assertFalse((self.base/'codex/personal-work-agent/audit.sqlite3').exists())
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.assertEqual(self.event('PreToolUse',cmd="cat ~/x/skills/setup/SKILL.md"),{})
        self.event(cmd=A,call='mine')
        self.assertEqual([x[1] for x in self.rows()],['review-example'])

    def test_system_skills_are_not_business_runs(self):
        self.event(cmd='cat ~/.codex/skills/.system/skill-creator/SKILL.md',call='sys')
        self.event(cmd='python ~/.codex/skills/.system/other/scripts/run.py',call='sys2')
        self.assertFalse((self.base/'codex/personal-work-agent/audit.sqlite3').exists())
        self.assertEqual(self.event('Stop',cmd=''),{})

    def test_explicit_begin_of_shipped_skill_is_refused(self):
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(GATE),'begin','setup'],
                            env=self.env,capture_output=True,encoding='utf8')
        self.assertNotEqual(proc.returncode,0)
        self.event(cmd='python "'+str(GATE)+'" begin setup',call='b')
        self.assertFalse((self.base/'codex/personal-work-agent/audit.sqlite3').exists())

    def test_stop_hook_active_never_blocks_again(self):
        self.event()
        self.assertEqual(self.event('Stop',cmd='')['decision'],'block')
        self.assertEqual(self.event('Stop',cmd='',stop_hook_active=True),{})
        self.assertEqual(self.event('Stop',cmd='',stop_hook_active=False)['decision'],'block')
        self.assertEqual(self.rows()[0][2],'open')

    def test_errors_never_block(self):
        self.event()
        for event in ('Stop','PreToolUse'):
            for stdin in ('not json','','[]','{}',json.dumps({'hook_event_name':event}),
                          json.dumps({'hook_event_name':event,'session_id':'zz','tool_input':5})):
                self.assertEqual(self.raw(event,stdin),{},(event,stdin))
        out=self.raw('PostToolUse','not json')
        self.assertNotIn('decision',out)
        self.assertNotIn('permissionDecision',str(out))
        # a corrupt state database must not block either
        (self.base/'codex/personal-work-agent/audit.sqlite3').write_bytes(b'garbage'*100)
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.assertEqual(self.event('PreToolUse',B),{})

    def test_only_audit_true_skills_open_a_run(self):
        db=self.base/'codex/personal-work-agent/audit.sqlite3'
        # settings 「しない」・印 false は何も開かない
        self.assertEqual(self.event(cmd='cat ~/.codex/skills/quiet-tool/SKILL.md',call='q'),{})
        marked=self.base/'home/.codex/skills/pdf-maker/SKILL.md'
        marked.parent.mkdir(parents=True)
        marked.write_text('---\nname: pdf-maker\nmetadata:\n  audit: false\n---\n',encoding='utf8')
        self.assertEqual(self.event(cmd='cat '+str(marked),call='m'),{})
        self.assertFalse(db.exists())
        self.assertEqual(self.event('Stop',cmd=''),{})
        # 印は設定より先: 設定が「する」でも、印が false なら開かない
        (self.vault/'settings.md').write_text(SETTINGS+'- pdf-maker: する\n',encoding='utf8')
        self.assertEqual(self.event(cmd='cat '+str(marked),call='m2'),{})
        self.assertFalse(db.exists())
        self.event(cmd=A,call='mine')
        self.assertEqual([x[1] for x in self.rows()],['review-example'])

    def test_unknown_skill_asks_once_and_never_blocks(self):
        cmd='cat ~/.codex/skills/new-report/SKILL.md'
        out=self.event(cmd=cmd,call='u1')
        text=out['hookSpecificOutput']['additionalContext']
        self.assertIn('new-report',text)
        self.assertIn('audit_skills.py',text)
        self.assertIn('1回だけ',text)
        self.assertNotIn('decision',out)
        self.assertEqual(self.event('PreToolUse',cmd),{})
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.assertEqual(self.event(cmd=cmd,call='u2'),{})   # 同じ会話では、もう促さない
        self.assertFalse((self.base/'codex/personal-work-agent/audit.sqlite3').exists() and self.rows())
        self.assertEqual(self.event('Stop',cmd=''),{})
        # 答えが「する」で記録されると、次から開く
        argv=[sys.executable,'-B','-X','utf8',str(ROOT/'scripts/audit_skills.py'),'set','new-report','on']
        self.call(argv)
        self.event(cmd=cmd,call='u3')
        self.assertEqual([x[1:] for x in self.rows()],[('new-report','open')])

    def test_unreadable_settings_or_no_vault_never_blocks(self):
        (self.vault/'settings.md').write_bytes(b'\xff\xfe garbage')
        out=self.event(cmd=A,call='x')
        self.assertNotIn('decision',out)
        self.assertEqual(self.rows() if (self.base/'codex/personal-work-agent/audit.sqlite3').exists() else [],[])
        self.env['WORK_AGENT_VAULT']=str(self.base/'missing')
        self.assertNotIn('decision',self.event(cmd=B,call='y'))
        self.assertEqual(self.event('Stop',cmd=''),{})
        self.assertEqual(self.event('PreToolUse',B),{})


CLAUDE=json.loads((ROOT/'hooks/hooks.json').read_text(encoding='utf8'))['hooks']


class AuditGateClaudeCode(unittest.TestCase):
    """Claude Code の PostToolUse・Stop を、仮の HOME で本物のコマンドとして動かす。"""
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.vault=self.base/'vault'
        self.vault.mkdir()
        (self.vault/'settings.md').write_text(SETTINGS,encoding='utf8')
        home=self.base/'home'
        home.mkdir()
        self.env=dict(os.environ,CLAUDE_CONFIG_DIR=str(self.base/'claude'),CODEX_HOME=str(self.base/'codex'),
                      HOME=str(home),USERPROFILE=str(home),
                      WORK_AGENT_VAULT=str(self.vault),WORK_AGENT_CONFIG=str(self.base/'none.json'))
        self.session='cc'
        self.db=self.base/'claude/personal-work-agent/audit.sqlite3'

    def entry(self,event):
        entry,=[v for v in CLAUDE[event] if 'audit_gate.py' in str(v)]
        return entry

    def run_hook(self,event,stdin):
        first=self.entry(event)['hooks'][0]['command'].split(' 2>/dev/null ||')[0]
        argv=[v.replace('$'+'{CLAUDE_PLUGIN_ROOT}',str(ROOT)) for v in shlex.split(first)]
        proc=subprocess.run([sys.executable]+argv[1:],env=self.env,cwd=self.base,input=stdin,
                            capture_output=True,encoding='utf8')
        self.assertEqual(proc.returncode,0)
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    def post(self,tool,tool_input,response=None,call=None):
        self.assertTrue(re.match(self.entry('PostToolUse')['matcher'],tool))
        body=dict(hook_event_name='PostToolUse',session_id=self.session,transcript_path='x',cwd=str(self.base),
                  tool_name=tool,tool_input=tool_input,tool_response=response or {})
        if call:
            body['tool_use_id']=call
        return self.run_hook('PostToolUse',json.dumps(body))

    def stop(self,**extra):
        body=dict(hook_event_name='Stop',session_id=self.session,transcript_path='x',cwd=str(self.base),stop_hook_active=False)
        body.update(extra)
        return self.run_hook('Stop',json.dumps(body))

    def rows(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute('SELECT id,skill,status FROM runs ORDER BY rowid').fetchall()

    def submit(self,rid):
        f=self.base/'proof.json'
        f.write_text(json.dumps(GOOD),encoding='utf8')
        argv=[sys.executable,'-B','-X','utf8',str(GATE),'submit',rid,str(f)]
        packet=subprocess.run(argv,env=self.env,capture_output=True,encoding='utf8',check=True).stdout
        return self.post('Bash',{'command':subprocess.list2cmdline(argv)},
                         {'stdout':packet,'stderr':'','interrupted':False},call='sub')

    def test_skill_tool_then_stop_blocks_until_receipt(self):
        out=self.post('Skill',{'skill':'review-example'},call='t1')
        self.assertIn('additionalContext',out['hookSpecificOutput'])
        self.assertEqual(self.rows()[0][1:],('review-example','open'))
        blocked=self.stop()
        self.assertEqual(blocked['decision'],'block')
        self.assertIn('漏れ確認がまだ記録されていない',blocked['reason'])
        self.assertNotIn('絶対',blocked['reason'])
        self.assertIn('記録済み',str(self.submit(self.rows()[0][0])))
        self.assertEqual(self.rows()[0][2],'ok')
        self.assertEqual(self.stop(),{})

    def test_plugin_qualified_skill_and_read_and_script(self):
        self.post('Skill',{'skill':'some-plugin:review-example'},call='a')
        self.assertEqual(self.rows()[-1][1],'review-example')
        self.post('Read',{'file_path':str(self.base/'home/.claude/skills/custom-job/SKILL.md')},call='b')
        self.assertEqual(self.rows()[-1][1],'custom-job')
        self.post('Bash',{'command':'python "$HOME/.claude/skills/simulate-example/scripts/dry_run.py"'},call='c')
        self.assertEqual(self.rows()[-1][1],'simulate-example')

    def test_stop_hook_active_passes(self):
        self.post('Skill',{'skill':'review-example'},call='t1')
        self.assertEqual(self.stop(stop_hook_active=True),{})
        self.assertEqual(self.rows()[0][2],'open')

    def test_retry_cap_lets_it_stop_with_message(self):
        self.post('Skill',{'skill':'review-example'},call='t1')
        for _ in range(3):
            self.assertEqual(self.stop()['decision'],'block')
        out=self.stop()
        self.assertNotIn('decision',out)
        self.assertIn('記録されないまま',out['systemMessage'])
        self.assertEqual(self.rows()[0][2],'unrecorded')
        self.assertEqual(self.stop(),{})

    def test_shipped_internal_skill_never_blocks(self):
        for name in ('setup','briefing','audit-skill-run'):
            self.assertEqual(self.post('Skill',{'skill':name},call=name),{})
        self.assertEqual(self.post('Skill',{'skill':'personal-work-agent:dream'},call='d'),{})
        self.assertFalse(self.db.exists())
        self.assertEqual(self.stop(),{})

    def test_not_a_business_skill_or_no_skill(self):
        self.assertEqual(self.post('Skill',{'skill':'quiet-tool'},call='q'),{})
        self.assertEqual(self.post('Bash',{'command':'ls'},call='l'),{})
        self.assertFalse(self.db.exists())
        self.assertEqual(self.stop(),{})

    def test_without_tool_use_id_still_opens_once(self):
        self.post('Skill',{'skill':'review-example'})
        self.post('Skill',{'skill':'review-example'})
        self.assertEqual(len(self.rows()),1)

    def test_malformed_input_gives_no_block(self):
        self.post('Skill',{'skill':'review-example'},call='t1')
        for stdin in ('not json','','[]','{}',json.dumps({'hook_event_name':'Stop'}),
                      json.dumps({'hook_event_name':'Stop','session_id':'zz','stop_hook_active':'x'})):
            self.assertEqual(self.run_hook('Stop',stdin),{},stdin)
        out=self.run_hook('PostToolUse','not json')
        self.assertNotIn('decision',out)
        self.db.write_bytes(b'garbage'*100)
        self.assertEqual(self.stop(),{})

    def test_claude_state_is_separate_from_codex(self):
        self.post('Skill',{'skill':'review-example'},call='t1')
        self.assertTrue(self.db.exists())
        self.assertFalse((self.base/'codex').exists())
