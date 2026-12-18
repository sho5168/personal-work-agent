"""Stage C（0.26.0）の確認: 記憶の部品を one-memory に寄せたあとも、出力と登録が変わらないこと（標準ライブラリだけ・一時フォルダだけ）。

- 設定の paths.business_root が、案件の想起（one-memory の recall_project）の業務フォルダにも効く（差し込み口 business_root）
- 案件の手順文（project_rules）は、hook.py の部品として、記憶の要点の前（データの区切りの外）に、これまでと同じ条件で渡る
- hook.py の出力が、これまでの別々のコマンド（work_memory_boot.py・memory_recall.py）の出力と同じ。`hook.py session-start --print` は、手での読み込みの出力（0.27.0 で外した work_memory_boot.py --print と同じ）
- Codex の Stop・Interrupt は、hook.py 経由で点検待ちに記録を残す
- 前の版（0.25.0）の定義ファイルから、イベントごとに hook.py のコマンド1つへ。イベントも部品も1つも欠けていない（更新の試験）
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
SAMPLE = ROOT / 'examples' / 'sample-vault'
sys.path.insert(0, str(SCRIPTS))

import agent_paths  # noqa: E402
import conductor  # noqa: E402
import hook  # noqa: E402
import helpers  # noqa: E402,F401
import memory_boot  # noqa: E402
import memory_compile  # noqa: E402
import memory_extension  # noqa: E402
import recall_project  # noqa: E402
import upkeep  # noqa: E402

# 前の版（0.25.0）の定義ファイル。イベントごとの部品が、新しい版でも1つも欠けていないことを確かめるために、そのまま埋め込む
PREVIOUS_CLAUDE = r'''{
  "description": "セッション開始で、記憶フォルダの要点と書く規則と出力形式の規則を入れ、案件の手順をデータの境界の外で渡す。初回設定が済んでいなければ、設定を始めるか利用者に尋ねる文脈を入れる。依頼ごとに、関係しそうな記憶を最大3行だけ先回りで渡す。あわせて、同梱の memory-dreaming が Claude Code 自身のメモリを読み取り専用で点検し、気になる点があるときだけ案内する（セッション終了では時刻を記録するだけ。止めるときは ~/.claude/memory-dreaming/settings.json に {\"hooks\": false}）（Claude Code 用。どの失敗でも会話を止めない）。",
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host claude-code 2>/dev/null || py -3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host claude-code 2>/dev/null || python -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host claude-code 2>/dev/null || true",
            "timeout": 10
          }
        ]
      },
      {
        "matcher": "startup|resume",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-start 2>/dev/null || py -3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-start 2>/dev/null || python -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-start 2>/dev/null || true",
            "timeout": 10
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_recall.py\" --host claude-code 2>/dev/null || py -3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_recall.py\" --host claude-code 2>/dev/null || python -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_recall.py\" --host claude-code 2>/dev/null || true",
            "timeout": 5
          }
        ]
      }
    ],
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-end 2>/dev/null || py -3 -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-end 2>/dev/null || python -X utf8 \"${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py\" session-end 2>/dev/null || true",
            "timeout": 5
          }
        ]
      }
    ]
  }
}'''

PREVIOUS_CODEX = r'''{
  "description": "セッション開始で、記憶フォルダの要点と書く規則と出力形式の規則を入れる。依頼ごとに、関係しそうな記憶を最大3行だけ先回りで渡す。応答の終了・中断で、記憶の点検待ちに応答回を記録する（Codex 用。どの失敗でも会話を止めない）。",
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host codex || py -3 -X utf8 \"${PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host codex || python -X utf8 \"${PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host codex || true",
            "timeout": 10
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -X utf8 \"${PLUGIN_ROOT}/scripts/memory_recall.py\" --host codex || py -3 -X utf8 \"${PLUGIN_ROOT}/scripts/memory_recall.py\" --host codex || python -X utf8 \"${PLUGIN_ROOT}/scripts/memory_recall.py\" --host codex || true",
            "timeout": 5
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || py -3 -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || python -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || true",
            "timeout": 3
          }
        ]
      }
    ],
    "Interrupt": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || py -3 -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || python -B -X utf8 \"${PLUGIN_ROOT}/scripts/chat_memory.py\" hook || true",
            "timeout": 3
          }
        ]
      }
    ]
  }
}'''

PREVIOUS_CURSOR = r'''{
  "version": 1,
  "hooks": {
    "sessionStart": [
      {
        "command": "python3 -X utf8 \"${CURSOR_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host cursor --format cursor 2>/dev/null || py -3 -X utf8 \"${CURSOR_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host cursor --format cursor 2>/dev/null || python -X utf8 \"${CURSOR_PLUGIN_ROOT}/scripts/work_memory_boot.py\" --host cursor --format cursor 2>/dev/null || echo {}",
        "timeout": 10
      }
    ]
  }
}'''

PREVIOUS_ANTIGRAVITY = r'''{
  "personal-work-agent-memory": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python3 -X utf8 ./scripts/work_memory_boot.py --host antigravity --format antigravity 2>/dev/null || py -3 -X utf8 ./scripts/work_memory_boot.py --host antigravity --format antigravity 2>/dev/null || python -X utf8 ./scripts/work_memory_boot.py --host antigravity --format antigravity 2>/dev/null || echo {}",
        "timeout": 10
      }
    ]
  }
}'''

class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.home = self.base / 'home'
        self.home.mkdir()
        self.vault = self.base / 'vault'
        shutil.copytree(str(SAMPLE), str(self.vault))
        self.config = self.base / 'config.json'
        self.write_config({'vault': str(self.vault)})
        self.codex = self.base / 'codex'
        self.codex.mkdir()
        self.env = {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config),
                    'WORK_AGENT_VAULT': str(self.vault), 'WORK_AGENT_DEVICE': 'pc-test', 'CODEX_HOME': str(self.codex),
                    'CLAUDE_CONFIG_DIR': str(self.home / '.claude'), 'PYTHONUTF8': '1'}
        patcher = mock.patch.dict(os.environ, self.env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ('WORK_AGENT_MEMORY_BOOT', 'WORK_AGENT_HOST'):
            os.environ.pop(name, None)
        for host in ('claude-code', 'codex', 'cursor', 'antigravity'):   # 専用スキルの写し（最初の1回だけ文脈が変わる）を済ませておく
            memory_boot.combined(host=host)
        upkeep.write_seen()   # 更新のあとの見直しの案内（upkeep。試験は tests/test_upkeep.py）は、ここでは出ない形にしておく

    def write_config(self, data):
        self.config.write_text(json.dumps(data), encoding='utf-8')

    def run_script(self, script, args, stdin=''):
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / script)] + list(args), input=stdin, capture_output=True,
                              text=True, encoding='utf-8', env=dict(os.environ))
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def context(self, out):
        return json.loads(out)['hookSpecificOutput']['additionalContext']


class BusinessRootTests(Base):
    def test_configured_business_root_reaches_recall_project(self):
        self.write_config({'vault': str(self.vault), 'paths': {'business_root': 'Jobs/'}})
        lessons = self.vault / 'Jobs' / 'alpha' / 'Lessons'
        lessons.mkdir(parents=True)
        self.assertEqual(agent_paths.rel('business_root'), 'Jobs/')   # 設定の値は、これまでどおりそのまま返る
        self.assertEqual(memory_extension.business_root(self.vault, None), 'Jobs')
        self.assertEqual(recall_project.project_root(self.vault, 'Jobs/alpha'), (self.vault / 'Jobs' / 'alpha').resolve())
        (self.vault / 'work' / 'alpha').mkdir(parents=True, exist_ok=True)
        with self.assertRaises(recall_project.ProjectError):
            recall_project.project_root(self.vault, 'work/alpha')

    def test_default_or_blank_value_is_not_an_override(self):
        for value in ('work', '  ', None, 3):
            with self.subTest(value=value):
                self.write_config({'vault': str(self.vault), 'paths': {'business_root': value}})
                self.assertIsNone(memory_extension.business_root(self.vault, None))
                self.assertEqual(agent_paths.rel('business_root'), 'work')

    def test_without_config_the_vault_settings_decide(self):
        self.assertEqual(agent_paths.rel('business_root'), 'work')
        (self.vault / 'work' / 'alpha').mkdir(parents=True, exist_ok=True)
        self.assertTrue(recall_project.project_root(self.vault, 'work/alpha').is_dir())

    def test_agent_paths_follows_vault_names(self):
        import vault_names
        names = vault_names.load(self.vault)
        self.assertEqual(agent_paths.rel('business_root'), vault_names.business_folder(self.vault, names))


class ProjectRulesComponentTests(Base):
    def setUp(self):
        super().setUp()
        (self.vault / 'work' / 'demo' / 'Lessons').mkdir(parents=True)   # 案件が1つ（案件の手順文は、案件があるときだけ渡る）

    def test_components_are_registered_in_order(self):
        self.assertEqual(hook.registered('session-start', 'cursor'), ['project_rules', 'memory_boot', 'upkeep', 'recall_index'])
        self.assertEqual(hook.registered('session-start', 'claude-code'), ['project_rules', 'conductor', 'memory_boot', 'upkeep', 'recall_index', 'model_watch', 'memory_hook:session-start'])
        self.assertEqual(hook.registered('session-start', 'codex')[-1], 'memory_hook:session-start')   # Codex 自身のメモリの点検
        self.assertNotIn('memory_hook:session-start', hook.registered('session-start', 'antigravity'))
        self.assertEqual(hook.registered('prompt', 'claude-code'), ['memory_recall'])
        self.assertEqual(hook.registered('session-end', 'claude-code'), ['memory_hook:session-end'])
        self.assertEqual(hook.registered('stop', 'codex'), [])    # 0.31.0 でチャットの記録漏れの確認を外した
        self.assertEqual(hook.registered('interrupt', 'codex'), [])
        self.assertEqual(hook.registered('stop', 'claude-code'), [])

    def test_rules_come_first_and_equal_the_old_prefix(self):
        for host in ('claude-code', 'codex'):
            with self.subTest(host=host):
                text = self.context(self.run_script('hook.py', ['session-start', '--host', host], json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup'})))
                head = recall_project.project_rules() + '\n\n' + conductor.hook_text() + '\n\n'   # 案件の手順文 → 指揮 → 記憶
                self.assertTrue(text.startswith(head + memory_boot.combined(host=host)[:40]), host)
                self.assertEqual(text, head + memory_boot.combined(host=host))

    def test_cursor_and_antigravity_match_the_old_output(self):
        out = json.loads(self.run_script('hook.py', ['session-start', '--host', 'cursor', '--format', 'cursor']))
        self.assertEqual(out, {'additional_context': recall_project.project_rules() + '\n\n' + memory_boot.combined(host='cursor')})
        text = json.loads(self.run_script('hook.py', ['session-start', '--host', 'antigravity', '--format', 'antigravity']))['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertEqual(text, recall_project.project_rules() + '\n\n' + memory_boot.combined(host='antigravity', wrap=True))
        self.assertLess(text.index('案件が特定できたら'), text.index(memory_boot.DATA_BEGIN))

    def test_not_ready_disabled_or_wrong_event_has_no_rules(self):
        os.environ['WORK_AGENT_MEMORY_BOOT'] = '0'
        text = self.context(self.run_script('hook.py', ['session-start', '--host', 'claude-code'], json.dumps({'hook_event_name': 'SessionStart'})))
        self.assertNotIn('案件が特定できたら', text)
        del os.environ['WORK_AGENT_MEMORY_BOOT']
        self.assertEqual(self.run_script('hook.py', ['session-start', '--host', 'claude-code'], json.dumps({'hook_event_name': 'UserPromptSubmit'})), '')
        self.assertEqual(self.run_script('hook.py', ['session-start', '--host', 'claude-code'], ''), '')
        (self.vault / 'settings.md').unlink()   # 設定ファイルが無い（初回設定が済んでいない）
        text = self.context(self.run_script('hook.py', ['session-start', '--host', 'claude-code'], json.dumps({'hook_event_name': 'SessionStart'})))
        self.assertNotIn('案件が特定できたら', text)

    def test_hook_py_prints_rules_then_boot_text(self):
        payload = json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup'})
        old = recall_project.project_rules() + '\n\n' + conductor.hook_text() + '\n\n' + memory_boot.combined(host='claude-code')
        new = self.context(self.run_script('hook.py', ['session-start', '--host', 'claude-code'], payload))
        self.assertTrue(new.startswith(old))
        self.assertEqual(new[len(old):], '')    # Claude のメモリの点検は、案内が要るときだけ足される（ここでは無い）

    def test_dream_notice_is_appended_after_the_boot_text(self):
        old = recall_project.project_rules() + '\n\n' + conductor.hook_text() + '\n\n' + memory_boot.combined(host='claude-code')
        with mock.patch.object(hook, 'run_dream_start', return_value='DREAM'):
            texts = hook.collect('session-start', 'claude-code', 'claude', {'hook_event_name': 'SessionStart', 'source': 'startup'})
        self.assertEqual('\n\n'.join(texts), old + '\n\nDREAM')

    def test_print_has_rules_then_memory(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(hook.main(['session-start', '--host', 'claude-code', '--print']), 0)
        self.assertEqual(out.getvalue(), recall_project.project_rules() + '\n\n' + memory_boot.memory_context(host='claude-code', side_effects=False) + '\n')

    def test_prompt_hook_matches_memory_recall(self):
        with contextlib.redirect_stdout(io.StringIO()):
            memory_compile.main(['--vault', str(self.vault)])
        payload = json.dumps({'hook_event_name': 'UserPromptSubmit', 'prompt': '案件の学びを教えて'})
        old = self.run_script('memory_recall.py', ['--host', 'claude-code'], payload)
        new = self.run_script('hook.py', ['prompt', '--host', 'claude-code'], payload)
        self.assertEqual(old, new)


class OldCodexHookTests(Base):
    """0.31.0: 旧い Codex のフックの定義が hook.py stop|interrupt を呼んでも、何もせず静かに終わる（記憶フォルダへ書かない）。"""

    def test_stop_and_interrupt_do_nothing(self):
        workdir = self.base / 'repo'
        workdir.mkdir()
        payload = json.dumps({'hook_event_name': 'Stop', 'session_id': 'chat-1', 'turn_id': 'turn-1', 'cwd': str(workdir)})
        for event in ('stop', 'interrupt'):
            for stdin in (payload, '', '{not json', '[]'):
                with self.subTest(event=event, stdin=stdin):
                    self.assertEqual(self.run_script('hook.py', [event, '--host', 'codex'], stdin), '')
        self.assertFalse((self.vault / '.agent' / 'chat-changes').exists())


def commands(data, nested=True):
    """{イベント: [コマンド, …]}（Claude・Codex は hooks[イベント][群]['hooks'][コマンド]、Cursor・Antigravity は直接のコマンド）。"""
    found = {}
    top = data.get('hooks', data) if 'hooks' in data else data
    if len(top) == 1 and isinstance(next(iter(top.values())), dict):
        top = next(iter(top.values()))      # Antigravity のルートの hooks.json は、プラグイン名の下にイベントが並ぶ
    for event, groups in top.items():
        if not isinstance(groups, list):
            continue
        for group in groups:
            for item in group.get('hooks', [group]):
                if isinstance(item, dict) and 'command' in item:
                    found.setdefault(event, []).append(item)
    return found


class UpgradeHookFilesTests(unittest.TestCase):
    CURRENT = {'claude': 'hooks/hooks.json', 'codex': 'hooks/codex.json', 'cursor': 'hooks/cursor.json', 'antigravity': 'hooks.json'}
    PREVIOUS = {'claude': PREVIOUS_CLAUDE, 'codex': PREVIOUS_CODEX, 'cursor': PREVIOUS_CURSOR, 'antigravity': PREVIOUS_ANTIGRAVITY}
    # 前の版のスクリプト → 新しい版でそれを担う hook.py のイベント
    DUTY = {'work_memory_boot.py': 'session-start', 'memory_recall.py': 'prompt', 'chat_memory.py': None}

    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding='utf-8'))

    def test_exactly_one_hook_py_command_per_event(self):
        for name, relative in self.CURRENT.items():
            with self.subTest(name):
                found = commands(self.load(relative))
                self.assertTrue(found)
                for event, items in found.items():
                    if name == 'claude' and event in ('PostToolUse', 'Stop'):
                        self.assertEqual(len(items), 1)
                        self.assertIn('scripts/audit_gate.py', items[0]['command'])
                        self.assertIn('--host claude-code', items[0]['command'])
                        self.assertEqual(items[0]['timeout'], 5)
                        continue
                    if name == 'codex' and event in ('PreToolUse', 'PostToolUse', 'Stop', 'Interrupt'):
                        self.assertEqual(len(items), 2 if event == 'PreToolUse' else 1)
                        self.assertIn('scripts/audit_gate.py', items[-1]['command'])
                        self.assertEqual(items[-1]['timeout'], 3 if event == 'Interrupt' else 5)
                        if event != 'PreToolUse':
                            continue
                        items = items[:-1]
                    self.assertEqual(len(items), 1, (name, event))
                    command = items[0]['command']
                    self.assertEqual(len(re.findall(r'scripts/hook\.py', command)), 3, command)   # python3・py -3・python の3つの言い方
                    for old in ('work_memory_boot.py', 'memory_boot.py', 'memory_recall.py', 'memory_hook.py', 'chat_memory.py'):
                        self.assertNotIn(old, command)
                    self.assertIn('python3 ', command)
                    self.assertTrue(command.index('python3 ') < command.index('py -3 ') < command.index(' || python '))

    def test_no_event_is_lost_and_timeouts_are_kept(self):
        for name, relative in self.CURRENT.items():
            with self.subTest(name):
                before, after = commands(json.loads(self.PREVIOUS[name])), commands(self.load(relative))
                dropped = {'Stop', 'Interrupt'} if name == 'codex' else set()   # 0.31.0 で Codex の Stop・Interrupt を外した
                added = {'claude': {'PreToolUse', 'PostToolUse', 'Stop'}, 'codex': {'PreToolUse', 'PostToolUse', 'Stop', 'Interrupt'}, 'cursor': {'beforeMCPExecution'}}.get(name, set())   # 0.51.0 で道具の直前の点検を足した
                self.assertEqual(set(before) - dropped, set(after) - added)
                for event, items in before.items():
                    if event in dropped:
                        continue
                    self.assertLessEqual(after[event][0]['timeout'], max(i['timeout'] for i in items))
                    self.assertGreaterEqual(after[event][0]['timeout'], min(i['timeout'] for i in items))

    def test_codex_registers_audit_events_and_keeps_start_and_prompt(self):
        before, after = commands(json.loads(PREVIOUS_CODEX)), commands(self.load('hooks/codex.json'))
        self.assertEqual(sorted(before), ['Interrupt', 'SessionStart', 'Stop', 'UserPromptSubmit'])
        self.assertEqual(sorted(after), ['Interrupt', 'PostToolUse', 'PreToolUse', 'SessionStart', 'Stop', 'UserPromptSubmit'])   # 0.51.0 で PreToolUse（道具の直前の点検）を足した
        for event, arg in (('SessionStart', 'session-start'), ('UserPromptSubmit', 'prompt')):
            self.assertIn('hook.py" %s --host codex' % arg, after[event][0]['command'])

    def test_claude_matchers_are_kept_and_every_duty_has_a_component(self):
        before, after = json.loads(PREVIOUS_CLAUDE)['hooks'], self.load('hooks/hooks.json')['hooks']
        self.assertEqual(before['SessionStart'][0]['matcher'], after['SessionStart'][0]['matcher'])
        self.assertEqual(len(after['SessionStart']), 1)
        # 前の版の2つ目（startup|resume の memory_hook）は、hook.py の部品 memory_hook:session-start が、起動の種類で絞って担う
        self.assertEqual(before['SessionStart'][1]['matcher'], 'startup|resume')
        self.assertEqual(hook.DREAM_SOURCES, ('startup', 'resume'))
        names = hook.registered('session-start', 'claude-code') + hook.registered('prompt', 'claude-code') + hook.registered('session-end', 'claude-code')
        for needed in ('memory_boot', 'memory_hook:session-start', 'memory_recall', 'memory_hook:session-end', 'project_rules'):
            self.assertIn(needed, names)
        self.assertEqual(hook.registered('stop', 'codex') + hook.registered('interrupt', 'codex'), [])

    def test_hosts_in_commands(self):
        for relative, host in (('hooks/hooks.json', 'claude-code'), ('hooks/codex.json', 'codex'), ('hooks/cursor.json', 'cursor'), ('hooks.json', 'antigravity')):
            for event, items in commands(self.load(relative)).items():
                if host == 'codex' and event in ('PostToolUse', 'Stop', 'Interrupt'):
                    self.assertIn('${PLUGIN_ROOT}/scripts/audit_gate.py', items[0]['command'])
                elif host == 'claude-code' and event in ('PostToolUse', 'Stop'):
                    self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/audit_gate.py', items[0]['command'])
                else:
                    self.assertIn('--host ' + host, items[0]['command'])

    def test_antigravity_key_is_kept(self):
        self.assertEqual(list(self.load('hooks.json')), ['personal-work-agent-memory'])
        self.assertEqual(list(json.loads(PREVIOUS_ANTIGRAVITY)), ['personal-work-agent-memory'])


if __name__ == '__main__':
    unittest.main()
