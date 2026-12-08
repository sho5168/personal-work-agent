"""案件の記憶（recall_project・source_cards・project_note_format）と、Codex の点検待ちの記録（chat_memory）・
起動の手順文（work_memory_boot）の確認（標準ライブラリだけ）。

- Python の版による失敗（hashlib.file_digest は 3.11 以上）
- 確認事項の状態の移り変わり（未質問 → 回答待ち → 解決済み）
- 改行コード CRLF のノート
- フックの失敗の吸収（どの失敗でも会話を止めない）
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import chat_memory  # noqa: E402
from file_lock import file_lock  # noqa: E402
import project_note_format  # noqa: E402
import recall_project  # noqa: E402
import source_cards  # noqa: E402
import work_memory_boot  # noqa: E402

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


def can_symlink(folder):
    target = Path(folder) / 'probe-target'
    target.write_text('x')
    try:
        os.symlink(str(target), str(Path(folder) / 'probe-link'))
        return True
    except (OSError, NotImplementedError):
        return False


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

    def transition(self, action, note, issue='Q1', answer=None, condition=None):
        args = Namespace(project='work/alpha', note=str(note.relative_to(self.vault)), id=issue,
                         action=action, answer=answer, condition=condition)
        return recall_project.transition(self.vault, args)


class SourceCardTests(Base):
    def test_fingerprint_works_without_file_digest(self):
        # hashlib.file_digest が無い 3.9・3.10 と同じ状況にして、分けて読んでも同じ値になることを確かめる
        data = os.urandom(5000)
        path = self.base / 'blob.bin'
        path.write_bytes(data)
        fake = types.SimpleNamespace(sha256=hashlib.sha256)
        with mock.patch.object(source_cards, 'hashlib', fake), mock.patch.object(source_cards, 'CHUNK', 7):
            self.assertEqual(source_cards.fingerprint(path), hashlib.sha256(data).hexdigest())

    def test_register_stores_vault_relative_path_and_verifies(self):
        source = self.project / 'docs' / 'spec.xlsx'
        source.parent.mkdir()
        source.write_bytes(b'v1')
        card = Path(source_cards.register(self.project, 'spec', source, '第3版', '一覧', '帳票の設計書', self.vault))
        text = card.read_text(encoding='utf-8')
        self.assertIn('- 原本: work/alpha/docs/spec.xlsx\n', text)
        self.assertNotIn(str(self.base), text)
        found = source_cards.search_cards(self.project, {'設計書'}, self.vault)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]['verified'])
        source.write_bytes(b'v2')
        self.assertFalse(source_cards.search_cards(self.project, {'設計書'}, self.vault)[0]['verified'])

    def test_register_rejects_source_outside_vault(self):
        outside = self.base / 'outside.pdf'
        outside.write_bytes(b'%PDF')
        with self.assertRaises(ValueError):
            source_cards.register(self.project, 'manual', outside, '1', '3', '手順書', self.vault)

    def test_card_pointing_outside_vault_is_not_verified(self):
        outside = self.base / 'outside.xlsx'
        outside.write_bytes(b'x')
        cards = self.project / 'Source-Cards'
        cards.mkdir()
        sha = hashlib.sha256(b'x').hexdigest()
        for key, value in (('abs', str(outside)), ('up', '../outside.xlsx'), ('up2', 'work/../../outside.xlsx')):
            (cards / (key + '.md')).write_text(f'# {key}\n\n- 用途: 設計書\n- 原本: {value}\n- SHA256: {sha}\n',
                                               encoding='utf-8')
        for item in source_cards.search_cards(self.project, {'設計書'}, self.vault):
            self.assertFalse(item['verified'], item)

    def test_crlf_card_fields(self):
        source = self.project / 'spec.xls'
        source.write_bytes(b'abc')
        cards = self.project / 'Source-Cards'
        cards.mkdir()
        sha = hashlib.sha256(b'abc').hexdigest()
        (cards / 'spec.md').write_bytes(
            f'# spec\r\n\r\n- 用途: 設計書\r\n- 原本: work/alpha/spec.xls\r\n- SHA256: {sha}\r\n'.encode('utf-8'))
        item = source_cards.search_cards(self.project, {'設計書'}, self.vault)[0]
        self.assertEqual(item['原本'], 'work/alpha/spec.xls')
        self.assertTrue(item['verified'])


class IssueTransitionTests(Base):
    def test_ask_then_resolve(self):
        note = self.note()
        self.assertEqual(self.transition('ask', note), {'ask': True, 'state': '回答待ち'})
        self.assertIn('- 確認事項[Q1] 回答待ち 締め処理の承認者が二通りある\n', note.read_text(encoding='utf-8'))
        # 回答待ちを再び質問しない
        self.assertEqual(self.transition('ask', note), {'ask': False})
        with self.assertRaises(ValueError):
            self.transition('resolve', note, answer='課長', condition=None)
        self.assertEqual(self.transition('resolve', note, answer='課長', condition='月末の締め'),
                         {'ask': False, 'state': '解決済み'})
        text = note.read_text(encoding='utf-8')
        self.assertRegex(text, r'- 確認事項\[Q1\] 解決済み 締め処理の承認者が二通りある ／ 回答: 課長 ／ 適用条件: 月末の締め ／ \d{4}-\d{2}-\d{2}\n')
        with self.assertRaises(ValueError):
            self.transition('resolve', note, answer='部長', condition='月末の締め')
        # ロックはプラグイン既定の .agent/ の下。保管庫の Attachments/ は作らない
        self.assertTrue((self.vault / '.agent' / 'locks' / 'project-issues.lock').is_file())
        self.assertFalse((self.vault / 'Attachments').exists())

    def test_resolve_rejects_multiline_answer(self):
        note = self.note()
        with self.assertRaises(ValueError):
            self.transition('resolve', note, answer='課長\n部長', condition='月末')
        self.assertEqual(note.read_text(encoding='utf-8'), NOTE)

    def test_unknown_issue(self):
        with self.assertRaises(ValueError):
            self.transition('ask', self.note(), issue='Q9')

    def test_search_buckets_issues_by_state(self):
        self.note()
        result = recall_project.recall(self.vault, 'work/alpha', '締め処理')
        self.assertEqual(result['lessons'], ['work/alpha/Lessons/締め処理.md'.replace('/', os.sep)])
        self.assertEqual([x['id'] for x in result['questions']], ['Q1'])
        self.assertEqual([x['id'] for x in result['pending']], ['Q2'])
        self.assertEqual(result['decisions'], [])
        self.assertNotIn('notice', result)


class CrlfTests(Base):
    def test_transition_keeps_crlf(self):
        note = self.note(newline='\r\n')
        self.transition('ask', note)
        self.transition('resolve', note, answer='課長', condition='月末')
        raw = note.read_bytes()
        self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'))
        self.assertNotIn(b'\r \xef\xbc\x8f', raw)   # 回答の追記が CR の後ろに付かない
        self.assertRegex(raw.decode('utf-8'), r'解決済み 締め処理の承認者が二通りある ／ 回答: 課長 ／ 適用条件: 月末 ／ [\d-]+\r\n')

    def test_search_details_have_no_cr(self):
        self.note(newline='\r\n')
        result = recall_project.recall(self.vault, 'work/alpha', '締め処理')
        self.assertTrue(result['lessons'])
        for item in result['questions'] + result['pending']:
            self.assertFalse(item['detail'].endswith('\r'))

    def test_lifecycle_ignores_cr(self):
        self.assertEqual(project_note_format.lifecycle('# x\r\n- 記憶状態: 現行\r\n')['status'], '現行')
        self.assertEqual(project_note_format.lifecycle('# x\r\n- 記憶状態: 廃止\r\n- 後継: なし\r\n')['status'], '廃止')


class LayoutTests(Base):
    def test_standard_layout_file_gets_guidance(self):
        projects = self.vault / 'work' / 'projects'
        projects.mkdir()
        (projects / '案件A.md').write_text('# 案件A\n', encoding='utf-8')
        for name in ('work/projects/案件A.md', 'work/projects/案件A'):
            with self.assertRaises(recall_project.ProjectError) as caught:
                recall_project.project_root(self.vault, name)
            self.assertIn('Lessons/', str(caught.exception))
            self.assertIn('対応していません', str(caught.exception))

    def test_cli_error_is_friendly(self):
        (self.vault / 'work' / 'projects').mkdir()
        (self.vault / 'work' / 'projects' / 'b.md').write_text('# b\n', encoding='utf-8')
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'recall_project.py'), 'search',
                               '--project', 'work/projects/b.md', '--query', 'x'],
                              capture_output=True, text=True, encoding='utf-8', env={**os.environ, **self.env})
        self.assertEqual(done.returncode, 2)
        self.assertIn('エラー:', done.stderr)
        self.assertNotIn('Traceback', done.stderr)

    def test_folder_without_lessons_returns_notice(self):
        (self.vault / 'work' / 'beta').mkdir()
        result = recall_project.recall(self.vault, 'work/beta', 'x')
        self.assertIn('notice', result)

    def test_outside_business_root(self):
        (self.vault / 'diary').mkdir()
        with self.assertRaises(recall_project.ProjectError):
            recall_project.project_root(self.vault, 'diary')

    def test_symlinked_note_outside_project_is_skipped(self):
        if not can_symlink(self.base):
            self.skipTest('シンボリックリンクを作れない環境')
        self.note()
        outside = self.base / 'outside.md'
        outside.write_text(NOTE, encoding='utf-8')
        os.symlink(str(outside), str(self.project / 'Lessons' / 'link.md'))
        result = recall_project.recall(self.vault, 'work/alpha', '締め処理')
        self.assertEqual(len(result['lessons']), 1)
        self.assertTrue(result['lessons'][0].endswith('締め処理.md'))


class ChatMemoryTests(Base):
    def setUp(self):
        super().setUp()
        self.codex = self.base / 'codex'
        self.codex.mkdir()
        self.workdir = self.base / 'repo'
        self.workdir.mkdir()
        self.config = self.codex / 'work-followup-memory.json'
        self.config.write_text(json.dumps({'projects': [str(self.workdir)]}), encoding='utf-8')
        self.queue = self.vault / '.agent' / 'chat-changes'

    def payload(self, event='Stop', **extra):
        data = {'hook_event_name': event, 'session_id': 'chat-1', 'turn_id': 'turn-1', 'cwd': str(self.workdir)}
        data.update(extra)
        return data

    def run_cli(self, *args, stdin='', env=None):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'chat_memory.py'), *args],
                              input=stdin, capture_output=True, text=True, encoding='utf-8',
                              env={**os.environ, **self.env, **(env or {})}, timeout=60)

    def hook(self, stdin, env=None):
        done = self.run_cli('hook', stdin=stdin if isinstance(stdin, str) else json.dumps(stdin), env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), '{}')
        self.assertNotIn('Traceback', done.stderr)
        return done

    def records(self):
        return sorted(self.queue.glob('*.json')) if self.queue.is_dir() else []

    def test_hook_records_under_agent_folder(self):
        self.hook(self.payload())
        self.assertEqual(len(self.records()), 1)
        self.assertFalse((self.vault / 'Attachments').exists())

    def test_stop_and_interrupt_of_one_turn_are_one_record(self):
        self.hook(self.payload('Stop'))
        self.hook(self.payload('Interrupt'))
        config = json.loads(self.config.read_text(encoding='utf-8'))
        key, created = chat_memory.record_event(config, self.payload('History'))
        self.assertFalse(created)
        self.assertEqual([p.stem for p in self.records()], [key])

    def test_hook_without_config(self):
        self.config.unlink()
        self.hook(self.payload())
        self.assertEqual(self.records(), [])

    def test_hook_absorbs_failures(self):
        cases = {
            'turn_id が無い': json.dumps({k: v for k, v in self.payload().items() if k != 'turn_id'}),
            'イベント名が無い': json.dumps({k: v for k, v in self.payload().items() if k != 'hook_event_name'}),
            '壊れた JSON': '{not json',
            '空の入力': '',
            '配列の入力': '[]',
            '不正なID': json.dumps(self.payload(turn_id='../x')),
        }
        for label, stdin in cases.items():
            with self.subTest(label):
                self.hook(stdin)
        self.assertEqual(self.records(), [])

    def test_hook_absorbs_missing_vault_and_broken_config(self):
        self.hook(self.payload(), env={'WORK_AGENT_VAULT': str(self.base / 'missing')})
        self.config.write_text('{broken', encoding='utf-8')
        self.hook(self.payload())
        self.config.write_text(json.dumps({'projects': [str(self.workdir)], 'vault': str(self.base)}), encoding='utf-8')
        self.hook(self.payload())   # 記憶フォルダの食い違い
        self.assertEqual(self.records(), [])

    def test_hook_absorbs_busy_lock(self):
        key = chat_memory.turn_key('chat-1', 'turn-1')
        with file_lock(self.queue / f'{key}.lock'):
            self.hook(self.payload())
        self.assertEqual(self.records(), [])

    def test_record_event_without_turn_id(self):
        payload = self.payload()
        del payload['turn_id']
        self.assertEqual(chat_memory.record_event({'projects': [str(self.workdir)]}, payload), (None, False))

    def test_vault_mismatch(self):
        other = self.base / 'other'
        other.mkdir()
        with self.assertRaises(ValueError):
            chat_memory.vault_of({'vault': str(other)})
        self.assertEqual(chat_memory.vault_of({'vault': str(self.vault)}), self.vault)
        self.assertEqual(chat_memory.vault_of({}), self.vault)

    def test_pending_and_review(self):
        self.hook(self.payload())
        listing = json.loads(self.run_cli('--config', str(self.config), 'pending').stdout)
        self.assertEqual(listing['total_pending'], 1)
        key = listing['pending'][0]['id']
        done = self.run_cli('--config', str(self.config), 'review', key, 'no-change', '--improvement', 'none')
        self.assertEqual(done.returncode, 0, done.stderr)
        listing = json.loads(self.run_cli('--config', str(self.config), 'pending').stdout)
        self.assertEqual(listing['total_pending'], 0)

    def test_pending_after_unknown_id_is_friendly(self):
        self.hook(self.payload())
        done = self.run_cli('--config', str(self.config), 'pending', '--after', 'f' * 64)
        self.assertEqual(done.returncode, 2)
        self.assertIn('--after', done.stderr)
        self.assertNotIn('Traceback', done.stderr)


class HookWiringTests(unittest.TestCase):
    def test_stop_and_interrupt_hooks_fall_back_and_never_fail(self):
        data = json.loads((ROOT / 'hooks' / 'codex.json').read_text(encoding='utf-8'))
        for event in ('Stop', 'Interrupt'):
            with self.subTest(event):
                command = data['hooks'][event][0]['hooks'][0]['command']
                parts = [x.strip() for x in command.split('||')]
                self.assertEqual([p.split(' ')[0] for p in parts[:3]], ['python3', 'py', 'python'])
                self.assertTrue(parts[1].startswith('py -3 '))
                self.assertEqual(parts[-1], 'true')
                for part in parts[:3]:
                    self.assertIn('"${PLUGIN_ROOT}/scripts/chat_memory.py" hook', part)


class WorkMemoryBootTests(unittest.TestCase):
    def run_main(self, **patches):
        out = io.StringIO()
        with mock.patch.object(work_memory_boot.memory_boot, 'read_payload', return_value={'hook_event_name': 'SessionStart'}), \
                mock.patch.multiple(work_memory_boot.memory_boot, **patches), redirect_stdout(out):
            code = work_memory_boot.main()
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
        self.assertIn(work_memory_boot.shell_quote(sys.executable), context)
        self.assertTrue(context.endswith('BASE'))

    def test_shell_quote(self):
        if os.name == 'nt':
            self.assertEqual(work_memory_boot.shell_quote("C:/a b/$work/O'Brien"), "'C:/a b/$work/O''Brien'")
        else:
            self.assertEqual(work_memory_boot.shell_quote("/a b/it's"), "'/a b/it'\"'\"'s'")

    @unittest.skipUnless(os.name == 'nt', 'PowerShell startup command on Windows')
    def test_startup_command_runs_project_search_in_powershell(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            lessons = vault / 'work' / 'demo' / 'Lessons'
            lessons.mkdir(parents=True)
            (lessons / 'closing.md').write_text(NOTE, encoding='utf-8')
            command = work_memory_boot.project_rules().split('案件が特定できたら ', 1)[1].split(' --project ', 1)[0]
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
        with mock.patch.object(work_memory_boot.memory_boot, 'read_payload', return_value=payload), \
                mock.patch.object(work_memory_boot.memory_boot, 'setup_state', state), \
                mock.patch.object(work_memory_boot.memory_boot, 'combined', mock.Mock(return_value='BASE')) as combined, \
                mock.patch.object(work_memory_boot.memory_boot, 'memory_context', mock.Mock(return_value='MEM')), \
                mock.patch.object(sys.stdin, 'isatty', return_value=False), \
                mock.patch.dict(os.environ, env), redirect_stdout(out):
            code = work_memory_boot.main(argv)
        self.assertEqual(code, 0)
        return out.getvalue(), combined

    def test_claude_code_gets_rules(self):
        out, combined = self.run_main(['--host', 'claude-code'], payload={'hook_event_name': 'SessionStart'})
        inner = json.loads(out)['hookSpecificOutput']
        self.assertEqual(inner['hookEventName'], 'SessionStart')
        self.assertTrue(inner['additionalContext'].startswith(work_memory_boot.project_rules()))
        self.assertTrue(inner['additionalContext'].endswith('\n\nBASE'))
        combined.assert_called_with(host='claude-code')

    def test_claude_code_ignores_other_events_and_camel_case(self):
        for payload in ({'hook_event_name': 'Stop'}, {'hookEventName': 'SessionStart'}, None):
            out, _ = self.run_main(['--host', 'claude-code'], payload=payload)
            self.assertEqual(out, '')

    def test_cursor_gets_rules_in_additional_context(self):
        out, _ = self.run_main(['--host', 'cursor', '--format', 'cursor'], payload={})
        text = json.loads(out)['additional_context']
        self.assertEqual(text, work_memory_boot.project_rules() + '\n\nBASE')

    def test_antigravity_rules_are_outside_the_data_wrap(self):
        out, combined = self.run_main(['--host', 'antigravity', '--format', 'antigravity'], payload={})
        text = json.loads(out)['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertTrue(text.startswith(work_memory_boot.project_rules()))
        combined.assert_called_with(host='antigravity', wrap=True)

    def test_antigravity_rules_come_before_the_real_data_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            (vault / 'settings.md').write_text('# 設定\n- 呼び方: テスト\n', encoding='utf-8')
            (vault / 'decisions.md').write_text('# 決定ログ\n- 2026-11-01 [生活] テスト\n', encoding='utf-8')
            out = io.StringIO()
            with mock.patch.object(work_memory_boot.memory_boot, 'read_payload', return_value={}), \
                    mock.patch.dict(os.environ, {'WORK_AGENT_VAULT': folder, 'WORK_AGENT_MEMORY_BOOT': '1',
                                                  'HOME': folder, 'USERPROFILE': folder}), redirect_stdout(out):
                work_memory_boot.main(['--host', 'antigravity', '--format', 'antigravity'])
            text = json.loads(out.getvalue())['injectSteps'][0]['systemMessage']['systemMessage']
            self.assertIn(work_memory_boot.project_rules(), text)
            if work_memory_boot.memory_boot.DATA_BEGIN in text:
                self.assertLess(text.index('案件が特定できたら'), text.index(work_memory_boot.memory_boot.DATA_BEGIN))

    def test_print_has_rules_then_memory(self):
        out, _ = self.run_main(['--print', '--host', 'codex'])
        self.assertEqual(out, work_memory_boot.project_rules() + '\n\nMEM\n')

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
            with mock.patch.object(work_memory_boot.memory_boot, 'read_payload', return_value={}), \
                    mock.patch.object(work_memory_boot.memory_boot, 'combined', mock.Mock(side_effect=RuntimeError('x'))), \
                    redirect_stdout(out):
                self.assertEqual(work_memory_boot.main(['--host', fmt, '--format', fmt]), 0)
            self.assertEqual(json.loads(out.getvalue()), {})

    def test_hook_files_call_work_memory_boot(self):
        for name in ('hooks/hooks.json', 'hooks/cursor.json', 'hooks.json'):
            text = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('scripts/work_memory_boot.py', text, name)
            self.assertNotIn('scripts/memory_boot.py', text, name)


if __name__ == '__main__':
    unittest.main()
