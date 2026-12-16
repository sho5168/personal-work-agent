"""起動の手順文（hook.py session-start と memory_extension の部品 project_rules）の確認（標準ライブラリだけ）。

- 案件の想起（recall_project・source_cards・project_note_format）の試験は、one-memory が持つ（0.19.0 で部品ごと移った）。ここには、このプラグインだけの
  確認（設定の paths.business_root・案件の手順文の差し込み）を tests/test_stage_c.py に置く
- フックの失敗の吸収（どの失敗でも会話を止めない）
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import conductor  # noqa: E402
import hook  # noqa: E402
import memory_boot  # noqa: E402
import recall_project  # noqa: E402

NOTE = (
    '# 帳票の締め処理\n'
    '- 記憶状態: 現行\n'
    '- 適用条件: 月末の締め\n'
    '\n'
    '## 内容\n'
    '締め処理は前日までに承認を取る。\n'
    '- 確認事項[Q1] 未質問 締め処理の承認者が二通りある\n'
    '- 確認事項[Q2] 回答待ち 締め処理の期限\n'
)


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.vault = self.base / 'vault'
        self.project = self.vault / 'work' / 'alpha'
        (self.project / 'Lessons').mkdir(parents=True)
        self.env = {
            'WORK_AGENT_VAULT': str(self.vault),
            'WORK_AGENT_CONFIG': str(self.base / 'no-config.json'),
            'CODEX_HOME': str(self.base / 'codex'),
            'PYTHONUTF8': '1',
        }
        patcher = mock.patch.dict(os.environ, self.env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def note(self, name='締め処理.md', text=NOTE, newline='\n'):
        path = self.project / 'Lessons' / name
        path.write_bytes(text.replace('\n', newline).encode('utf-8'))
        return path



class HookWiringTests(unittest.TestCase):
    def test_codex_hooks_are_session_start_prompt_and_pre_tool(self):
        # 0.31.0: チャットの記録漏れの確認を外し、Stop・Interrupt は登録しない。0.51.0: 道具の直前の点検（PreToolUse）を足した
        data = json.loads((ROOT / 'hooks' / 'codex.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(data['hooks']), ['PreToolUse', 'SessionStart', 'UserPromptSubmit'])
        for event, arg in (('SessionStart', 'session-start'), ('UserPromptSubmit', 'prompt'), ('PreToolUse', 'pre-tool')):
            with self.subTest(event):
                command = data['hooks'][event][0]['hooks'][0]['command']
                parts = [x.strip() for x in command.split('||')]
                self.assertEqual([p.split(' ')[0] for p in parts[:3]], ['python3', 'py', 'python'])
                self.assertTrue(parts[1].startswith('py -3 '))
                self.assertEqual(parts[-1], 'true')
                for part in parts[:3]:
                    self.assertIn('"${PLUGIN_ROOT}/scripts/hook.py" %s --host codex' % arg, part)


class WorkMemoryBootTests(unittest.TestCase):
    def run_main(self, **patches):
        out = io.StringIO()
        with mock.patch.object(hook, 'read_payload', return_value={'hook_event_name': 'SessionStart'}), \
                mock.patch.object(hook, 'run_dream_start', return_value=None), \
                mock.patch.object(hook, 'run_upkeep', return_value=None), \
                mock.patch.object(recall_project, 'has_projects', return_value=True), \
                mock.patch.object(conductor, 'hook_text', return_value=''), \
                mock.patch.multiple(memory_boot, **patches), redirect_stdout(out):
            code = hook.main(['session-start', '--host', 'claude-code'])
        self.assertEqual(code, 0)
        return out.getvalue()

    def test_failure_in_context_is_absorbed(self):
        self.assertEqual(self.run_main(combined=mock.Mock(side_effect=RuntimeError('boom'))), '')

    def test_failure_in_project_rules_keeps_memory_context(self):
        with mock.patch.dict(os.environ, {'WORK_AGENT_MEMORY_BOOT': '1'}):
            out = self.run_main(combined=mock.Mock(return_value='BASE'),
                                setup_state=mock.Mock(side_effect=OSError('x')))
        self.assertEqual(json.loads(out)['hookSpecificOutput']['additionalContext'], 'BASE')

    def test_project_rules_do_not_embed_vault_and_use_running_interpreter(self):
        with mock.patch.dict(os.environ, {'WORK_AGENT_MEMORY_BOOT': '1'}):
            out = self.run_main(combined=mock.Mock(return_value='BASE'),
                                setup_state=mock.Mock(return_value=('ready', Path('/v"; rm -rf ~; "'))))
        context = json.loads(out)['hookSpecificOutput']['additionalContext']
        self.assertNotIn('rm -rf', context)
        self.assertNotIn('--vault', context)
        self.assertIn(recall_project.shell_quote(sys.executable), context)
        self.assertTrue(context.endswith('BASE'))

    def test_project_rules_only_when_the_business_folder_has_a_project(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            (vault / 'settings.md').write_text('# 設定\n- 呼び方: テスト\n', encoding='utf-8')
            env = {'WORK_AGENT_VAULT': folder, 'WORK_AGENT_MEMORY_BOOT': '1', 'HOME': folder, 'USERPROFILE': folder}

            def context():
                out = io.StringIO()
                with mock.patch.object(hook, 'read_payload', return_value={'hook_event_name': 'SessionStart'}), \
                        mock.patch.object(hook, 'run_dream_start', return_value=None), \
                        mock.patch.object(hook, 'run_upkeep', return_value=None), \
                        mock.patch.dict(os.environ, env), redirect_stdout(out):
                    hook.main(['session-start', '--host', 'claude-code'])
                return json.loads(out.getvalue())['hookSpecificOutput']['additionalContext']
            self.assertNotIn('案件が特定できたら', context())      # 業務フォルダが無い
            (vault / 'work').mkdir()
            (vault / 'work' / 'memo.md').write_text('x', encoding='utf-8')
            (vault / 'work' / 'plain').mkdir()
            self.assertFalse(recall_project.has_projects(vault))
            self.assertNotIn('案件が特定できたら', context())      # 案件の形のフォルダが無い
            (vault / 'work' / 'demo' / 'Lessons').mkdir(parents=True)
            self.assertTrue(recall_project.has_projects(vault))
            self.assertIn('案件が特定できたら', context())
            self.assertTrue(context().startswith(recall_project.project_rules()))

    def test_has_projects_swallows_errors_and_accepts_source_cards(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            (vault / 'work' / 'demo' / 'Source-Cards').mkdir(parents=True)
            self.assertTrue(recall_project.has_projects(vault))
            with mock.patch.object(recall_project.vault_names, 'business_folder', side_effect=OSError('x')):
                self.assertFalse(recall_project.has_projects(vault))
        self.assertFalse(recall_project.has_projects(Path('/nonexistent-vault-for-test')))

    def test_shell_quote(self):
        if os.name == 'nt':
            self.assertEqual(recall_project.shell_quote("C:/a b/$work/O'Brien"), "'C:/a b/$work/O''Brien'")
        else:
            self.assertEqual(recall_project.shell_quote("/a b/it's"), "'/a b/it'\"'\"'s'")

    @unittest.skipUnless(os.name == 'nt', 'PowerShell startup command on Windows')
    def test_startup_command_runs_project_search_in_powershell(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            lessons = vault / 'work' / 'demo' / 'Lessons'
            lessons.mkdir(parents=True)
            (lessons / 'closing.md').write_text(NOTE, encoding='utf-8')
            command = recall_project.project_rules().split('案件が特定できたら ', 1)[1].split(' --project ', 1)[0]
            done = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                                   '[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); '
                                   + command + ' --project work/demo --query closing; exit $LASTEXITCODE'],
                                  env={**os.environ, 'WORK_AGENT_VAULT': folder, 'PYTHONIOENCODING': 'utf-8'},
                                  capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual([Path(n).name for n in json.loads(done.stdout)['lessons']], ['closing.md'])


class WorkMemoryBootEntranceTests(unittest.TestCase):
    """Claude Code・Cursor・Antigravity・--print でも案件の手順を渡す（データの囲みの外）。"""

    def run_main(self, argv, ready=True, payload=None, **env):
        out = io.StringIO()
        state = mock.Mock(return_value=('ready', Path('/v')) if ready else ('not_configured', None))
        env = dict({'WORK_AGENT_MEMORY_BOOT': '1'}, **env)
        with mock.patch.object(hook, 'read_payload', return_value=payload), \
                mock.patch.object(hook, 'run_dream_start', return_value=None), \
                mock.patch.object(hook, 'run_upkeep', return_value=None), \
                mock.patch.object(recall_project, 'has_projects', return_value=True), \
                mock.patch.object(memory_boot, 'setup_state', state), \
                mock.patch.object(memory_boot, 'combined', mock.Mock(return_value='BASE')) as combined, \
                mock.patch.object(memory_boot, 'memory_context', mock.Mock(return_value='MEM')), \
                mock.patch.object(sys.stdin, 'isatty', return_value=False), \
                mock.patch.dict(os.environ, env), redirect_stdout(out):
            code = hook.main(['session-start'] + list(argv))
        self.assertEqual(code, 0)
        return out.getvalue(), combined

    def test_claude_code_gets_rules(self):
        out, combined = self.run_main(['--host', 'claude-code'], payload={'hook_event_name': 'SessionStart'})
        inner = json.loads(out)['hookSpecificOutput']
        self.assertEqual(inner['hookEventName'], 'SessionStart')
        self.assertTrue(inner['additionalContext'].startswith(recall_project.project_rules()))
        self.assertTrue(inner['additionalContext'].endswith('\n\nBASE'))
        combined.assert_called_with(host='claude-code', wrap=False)

    def test_claude_code_ignores_other_events_and_camel_case(self):
        for payload in ({'hook_event_name': 'Stop'}, {'hookEventName': 'SessionStart'}, None):
            out, _ = self.run_main(['--host', 'claude-code'], payload=payload)
            self.assertEqual(out, '')

    def test_cursor_gets_rules_in_additional_context(self):
        out, _ = self.run_main(['--host', 'cursor', '--format', 'cursor'], payload={})
        text = json.loads(out)['additional_context']
        self.assertEqual(text, recall_project.project_rules() + '\n\nBASE')

    def test_antigravity_rules_are_outside_the_data_wrap(self):
        out, combined = self.run_main(['--host', 'antigravity', '--format', 'antigravity'], payload={})
        text = json.loads(out)['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertTrue(text.startswith(recall_project.project_rules()))
        combined.assert_called_with(host='antigravity', wrap=True)

    def test_antigravity_rules_come_before_the_real_data_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            (vault / 'settings.md').write_text('# 設定\n- 呼び方: テスト\n', encoding='utf-8')
            (vault / 'decisions.md').write_text('# 決定ログ\n- 2026-11-01 [生活] テスト\n', encoding='utf-8')
            (vault / 'work' / 'demo' / 'Lessons').mkdir(parents=True)   # 案件が1つ（無ければ案件の手順文は渡らない）
            out = io.StringIO()
            with mock.patch.object(hook, 'read_payload', return_value={}), \
                    mock.patch.dict(os.environ, {'WORK_AGENT_VAULT': folder, 'WORK_AGENT_MEMORY_BOOT': '1',
                                                  'HOME': folder, 'USERPROFILE': folder}), redirect_stdout(out):
                hook.main(['session-start', '--host', 'antigravity', '--format', 'antigravity'])
            text = json.loads(out.getvalue())['injectSteps'][0]['systemMessage']['systemMessage']
            self.assertIn(recall_project.project_rules(), text)
            if memory_boot.DATA_BEGIN in text:
                self.assertLess(text.index('案件が特定できたら'), text.index(memory_boot.DATA_BEGIN))

    def test_print_has_rules_then_memory(self):
        out, _ = self.run_main(['--print', '--host', 'codex'])
        self.assertEqual(out, recall_project.project_rules() + '\n\nMEM\n')

    def test_not_ready_or_disabled_has_no_rules(self):
        cases = (({'ready': False}, {}), ({}, {'WORK_AGENT_MEMORY_BOOT': '0'}))
        for kwargs, env in cases:
            for argv, payload in ((['--host', 'claude-code'], {'hook_event_name': 'SessionStart'}),
                                  (['--host', 'cursor', '--format', 'cursor'], {}),
                                  (['--host', 'antigravity', '--format', 'antigravity'], {}),
                                  (['--print'], None)):
                with self.subTest(kwargs=kwargs, env=env, argv=argv):
                    out, _ = self.run_main(argv, ready=kwargs.get('ready', True), payload=payload, **env)
                    self.assertNotIn('案件が特定できたら', out)
                    self.assertIn('BASE' if '--print' not in argv else 'MEM', out)

    def test_failure_prints_empty_json_for_cursor_and_antigravity(self):
        for fmt in ('cursor', 'antigravity'):
            out = io.StringIO()
            with mock.patch.object(hook, 'read_payload', return_value={}), \
                    mock.patch.object(memory_boot, 'combined', mock.Mock(side_effect=RuntimeError('x'))), \
                    redirect_stdout(out):
                self.assertEqual(hook.main(['session-start', '--host', fmt, '--format', fmt]), 0)
            self.assertEqual(json.loads(out.getvalue()), {})

    def test_hook_files_call_hook_py_only(self):
        # 0.26.0: 定義ファイルは one-memory の scripts/hook.py をイベントごとに1つだけ呼ぶ
        for name in ('hooks/hooks.json', 'hooks/cursor.json', 'hooks.json', 'hooks/codex.json'):
            text = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('scripts/hook.py', text, name)
            for old in ('scripts/memory_boot.py', 'scripts/memory_recall.py', 'scripts/memory_hook.py'):
                self.assertNotIn(old, text, (name, old))


if __name__ == '__main__':
    unittest.main()
