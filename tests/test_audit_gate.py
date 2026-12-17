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
GOOD=dict(scope=['a','b'],checked=['a','b'],evidence='fixture v1 rows a,b',
          normal='direct status accepted',abnormal='piped status rejected',
          normal_passed=True,abnormal_rejected=True,finding='2 rows covered',verdict='ok')


class AuditGate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.env=dict(os.environ,CODEX_HOME=tmp.name)
        self.session='s'

    def call(self,command,stdin=''):
        return subprocess.run(command,env=self.env,cwd=self.base,input=stdin,
                              capture_output=True,encoding='utf8',check=True).stdout

    def event(self,event='PostToolUse',cmd=A,call='1',output='',tool='Bash',**extra):
        entry,=[v for v in HOOKS[event] if 'audit_gate.py' in str(v)]
        self.assertTrue(re.match(entry.get('matcher','.*'),tool))
        argv=shlex.split(entry['hooks'][0]['command'])
        argv=[v.replace('$'+'{PLUGIN_ROOT}',str(ROOT)) for v in argv]
        body=dict(session_id=self.session,turn_id='turn',hook_event_name=event,
                  tool_name=tool,tool_input={'command':cmd},tool_use_id=call,
                  tool_response=output)
        body.update(extra)
        return json.loads(self.call(argv,json.dumps(body)))

    def rows(self):
        with closing(sqlite3.connect(self.base/'personal-work-agent/audit.sqlite3')) as db:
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
        self.assertIn(first,self.event('Stop',cmd='',stop_hook_active=True)['reason'])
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
        for patch in [dict(checked=['a','a']),dict(checked=['a']),dict(abnormal_rejected=False),
                      dict(normal_passed=False),dict(evidence=''),dict(scope=['対象ID'])]:
            self.assertIn('未受理',str(self.submit(rid,dict(GOOD,**patch))))
            self.assertEqual(self.rows()[0][2],'open')
        self.submit(rid,dict(GOOD,verdict='issue',abnormal_rejected=False,finding='missed pipe'))
        self.assertEqual(self.rows()[0][2],'issue')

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
        path=ROOT/'skills/briefing/SKILL.md'
        argv=['powershell.exe','-NoProfile','-Command',f'Get-Content -LiteralPath "{path}" -Encoding UTF8'] if os.name=='nt' else ['cat',str(path)]
        out=subprocess.run(argv,capture_output=True,check=True).stdout.decode('utf8','replace')
        self.assertIn('briefing',out)
        self.event(cmd=argv[-1] if os.name=='nt' else 'cat '+str(path),output=out)
        rid,name,state=self.rows()[0]
        self.assertEqual((name,state),('briefing','open'))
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
