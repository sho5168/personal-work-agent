"""業務ルール（business-rules.md）と、道具を使う直前の点検（business_guard.py）の試験（標準ライブラリだけ）。

- 読み取り（parse）・分類・宛先の許可・入口ごとの出力・フックの入口（hook.py pre-tool）・壊れた入力でも止めない
- 更新のときの移行（旧い設定の4つの節 → business-rules.md。控え・引き継ぎ・何度でも同じ）
- セッション開始の文脈（ファイルがあるとき・無いとき）、フックの登録
- 仮の HOME・設定・記憶フォルダだけを使う。実際の ~/.claude・~/.work-agent には触れない。
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import business_guard  # noqa: E402
import business_rules  # noqa: E402
import hook  # noqa: E402
import memory_boot  # noqa: E402
import migrate  # noqa: E402
import setup  # noqa: E402
import upkeep  # noqa: E402
import upkeep_rules  # noqa: E402

TEMPLATE = (ROOT / 'templates' / 'business-rules.md').read_text(encoding='utf-8')
FIXTURE = ROOT / 'tests' / 'fixtures' / 'vaults' / '0.22.0'

RULES = """# 業務ルール

## メールの送信（guard）

- 送信：{send}
- 送ってよい宛先：{allowed}

## 予定（カレンダー）（guard）

- 登録：{create}
- 変更：{update}
- 削除：{delete}

## 取り消せない操作（guard）

- 確認する道具の語：{words}
"""


def rules_text(send='', allowed='', create='', update='', delete='', words=''):
    return RULES.format(send=send, allowed=allowed, create=create, update=update, delete=delete, words=words)


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.home = self.base / 'home'
        self.home.mkdir()
        self.vault = self.base / 'vault'
        self.config = self.base / 'config.json'
        self.config.write_text(json.dumps({'vault': str(self.vault)}), encoding='utf-8')
        env = {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config), 'WORK_AGENT_VAULT': str(self.vault),
               'WORK_AGENT_DEVICE': 'pc-test', 'CLAUDE_CONFIG_DIR': str(self.home / '.claude'), 'PYTHONUTF8': '1'}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ('WORK_AGENT_MEMORY_BOOT', 'WORK_AGENT_HOST'):
            os.environ.pop(name, None)

    def make_vault(self, text=None):
        self.vault.mkdir(exist_ok=True)
        (self.vault / 'settings.md').write_text('# 設定\n', encoding='utf-8')
        if text is not None:
            (self.vault / 'business-rules.md').write_text(text, encoding='utf-8')

    def run_hook(self, args, payload, raw=None):
        env = dict(os.environ)
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'hook.py')] + args,
                              input=raw if raw is not None else json.dumps(payload), capture_output=True, text=True, encoding='utf-8',
                              env=env, cwd=str(self.base), timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout


class Parse(unittest.TestCase):
    def test_template_defaults(self):
        rules = business_rules.parse(TEMPLATE)
        self.assertEqual((rules['mail_send'], rules['calendar_create'], rules['calendar_update'], rules['calendar_delete']),
                         ('ask', 'free', 'ask', 'ask'))
        self.assertEqual(rules['mail_allowed'], [])            # 例の行は未設定
        self.assertEqual(rules['calendar_name'], '')
        self.assertEqual(rules['task_exception'], '')
        self.assertIn('delete', rules['tool_words'])
        self.assertIn('支払い', rules['confirm_ops'])

    def test_values_and_allowlist(self):
        rules = business_rules.parse(rules_text(send='許した宛先だけ', allowed='Me@Example.com、@example.org, ', create='しない', update='確認してから', delete='自由', words='Delete, TRASH'))
        self.assertEqual(rules['mail_send'], 'allowlist')
        self.assertEqual(rules['mail_allowed'], ['me@example.com', '@example.org'])
        self.assertEqual((rules['calendar_create'], rules['calendar_update'], rules['calendar_delete']), ('deny', 'ask', 'free'))
        self.assertEqual(rules['tool_words'], ['delete', 'trash'])

    def test_fullwidth_and_halfwidth_colon_and_typo(self):
        text = '## メールの送信（guard）\n\n- 送信:しない\n\n## 予定（カレンダー）（guard）\n\n- 登録：たぶん確認\n- 変更：（例）しない\n'
        rules = business_rules.parse(text)
        self.assertEqual(rules['mail_send'], 'deny')
        self.assertEqual((rules['calendar_create'], rules['calendar_update']), ('', ''))   # 書き間違い・例の行は未設定

    def test_fields_outside_a_section_are_ignored(self):
        self.assertEqual(business_rules.parse('- 送信：しない\n')['mail_send'], '')

    def test_unset_template_has_no_guard_values(self):
        rules = business_rules.parse(business_rules.unset_guard_fields(TEMPLATE))
        self.assertEqual({k: v for k, v in rules.items() if v}, {})

    def test_injection_skips_examples_and_cuts(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(base), True)
        (base / 'settings.md').write_text('# 設定\n', encoding='utf-8')
        (base / 'business-rules.md').write_text(TEMPLATE, encoding='utf-8')
        text = business_rules.injection(base, cap=2500, plugin='personal-work-agent')
        self.assertTrue(text.startswith('[業務ルール（personal-work-agent）]'))
        self.assertIn('- 送信：確認してから', text)
        self.assertNotIn('（例', text)
        self.assertNotIn('<!--', text)
        self.assertLess(len(text), 1200)
        cut = business_rules.injection(base, cap=300, plugin='personal-work-agent')
        self.assertLessEqual(len(cut), 300)
        self.assertIn('（以下略。全文は business-rules.md）', cut)
        self.assertEqual(business_rules.injection(base / 'none', cap=300), '')


class Classify(unittest.TestCase):
    def decide(self, tool, rules, tool_input=None, server=''):
        return business_guard.decide(tool, tool_input or {}, business_rules.parse(rules), server)[0]

    def test_gmail_send_and_draft(self):
        rules = rules_text(send='確認してから')
        for tool in ('mcp__gmail__send_message', 'mcp__Gmail__reply', 'mcp__Gmail__forward', 'mcp__outlook__send_mail', 'mcp__plugin_x_mail__sendEmail'):
            with self.subTest(tool=tool):
                self.assertEqual(self.decide(tool, rules), 'ask')
        for tool in ('mcp__gmail__create_draft', 'mcp__Gmail__update_draft', 'mcp__Gmail__search_threads', 'mcp__slack__send_message'):
            with self.subTest(tool=tool):
                self.assertEqual(self.decide(tool, rules), 'none')

    def test_send_modes(self):
        self.assertEqual(self.decide('mcp__gmail__send_message', rules_text(send='しない')), 'deny')
        self.assertEqual(self.decide('mcp__gmail__send_message', rules_text(send='自由')), 'none')
        self.assertEqual(self.decide('mcp__gmail__send_message', rules_text()), 'none')   # 未設定は何もしない

    def test_calendar_operations(self):
        rules = rules_text(create='確認してから', update='しない', delete='確認してから')
        expected = {'mcp__Google_Calendar__create_event': 'ask', 'mcp__calendar__insert': 'ask', 'mcp__calendar__add_event': 'ask',
                    'mcp__Google_Calendar__update_event': 'deny', 'mcp__calendar__patch_event': 'deny', 'mcp__calendar__move_event': 'deny',
                    'mcp__Google_Calendar__respond_to_event': 'deny', 'mcp__Google_Calendar__delete_event': 'ask',
                    'mcp__calendar__remove_event': 'ask', 'mcp__Notion__notion-calendar-cancel-events': 'ask',
                    'mcp__Google_Calendar__list_events': 'none', 'mcp__Google_Calendar__get_event': 'none', 'mcp__Google_Calendar__suggest_time': 'none'}
        for tool, want in expected.items():
            with self.subTest(tool=tool):
                self.assertEqual(self.decide(tool, rules), want)

    def test_irreversible_words(self):
        rules = rules_text(words='delete, trash, pay')
        self.assertEqual(self.decide('mcp__Gmail__trash_message', rules), 'ask')
        self.assertEqual(self.decide('mcp__Google_Drive__trash_file', rules), 'ask')
        self.assertEqual(self.decide('mcp__shop__pay_invoice', rules), 'ask')
        self.assertEqual(self.decide('mcp__Google_Drive__read_file_content', rules), 'none')
        self.assertEqual(self.decide('mcp__Gmail__delete_draft', rules_text()), 'none')   # 語が未設定なら何もしない
        # メール・予定で「自由」と決めた道具は、語では確認しない
        self.assertEqual(self.decide('mcp__Google_Calendar__delete_event', rules_text(delete='自由', words='delete')), 'none')
        # メール・予定の欄が未設定なら、語で確認する
        self.assertEqual(self.decide('mcp__Google_Calendar__delete_event', rules_text(words='delete')), 'ask')

    def test_cursor_server_name(self):
        rules = rules_text(send='しない')
        self.assertEqual(self.decide('send_message', rules, server='gmail'), 'deny')
        self.assertEqual(self.decide('send_message', rules, server='slack'), 'none')


class Allowlist(unittest.TestCase):
    RULES = rules_text(send='許した宛先だけ', allowed='me@example.com, @example.org')

    def decide(self, tool_input, tool='mcp__gmail__send_message'):
        return business_guard.decide(tool, tool_input, business_rules.parse(self.RULES))[0]

    def test_exact_and_domain(self):
        self.assertEqual(self.decide({'to': 'me@example.com'}), 'none')
        self.assertEqual(self.decide({'to': 'ME@Example.COM'}), 'none')
        self.assertEqual(self.decide({'to': ['a@example.org', 'b@example.org']}), 'none')
        self.assertEqual(self.decide({'to': 'someone@example.com'}), 'deny')
        self.assertEqual(self.decide({'to': 'a@evil-example.org'}), 'deny')
        self.assertEqual(self.decide({'to': 'a@sub.' + 'example.org'}), 'deny')   # 下位のドメインは @example.org に当たらない

    def test_cc_bcc_and_shapes(self):
        self.assertEqual(self.decide({'to': 'me@example.com', 'cc': 'x@example.jp'}), 'deny')
        self.assertEqual(self.decide({'to': 'me@example.com', 'bcc': ['x@example.jp']}), 'deny')
        self.assertEqual(self.decide({'toRecipients': [{'emailAddress': {'address': 'me@example.com'}}],
                                      'ccRecipients': [{'emailAddress': {'address': 'x@example.jp'}}]}), 'deny')
        self.assertEqual(self.decide({'message': {'to': 'Me <me@example.com>'}}), 'none')
        self.assertEqual(self.decide({'recipients': [{'email': 'me@example.com'}, {'address': 'a@example.org'}]}), 'none')

    def test_no_recipients_asks(self):
        self.assertEqual(self.decide({'message_id': 'x', 'body': 'ok'}, tool='mcp__Gmail__reply'), 'ask')
        self.assertEqual(self.decide({}), 'ask')

    def test_body_addresses_are_not_recipients(self):
        self.assertEqual(self.decide({'to': 'me@example.com', 'body': '転送先は stranger@example.jp です'}), 'none')

    def test_empty_allowlist_denies_all(self):
        rules = business_rules.parse(rules_text(send='許した宛先だけ'))
        self.assertEqual(business_guard.decide('mcp__gmail__send_message', {'to': 'me@example.com'}, rules)[0], 'deny')

    def test_reason_never_echoes_addresses(self):
        decision, reason = business_guard.decide('mcp__gmail__send_message', {'to': 'secret@example.jp', 'body': 'ひみつの本文'}, business_rules.parse(self.RULES))
        self.assertEqual(decision, 'deny')
        self.assertNotIn('secret', reason)
        self.assertNotIn('ひみつ', reason)
        self.assertTrue(reason.startswith('業務ルール（business-rules.md）'))


class Output(unittest.TestCase):
    REASON = '業務ルール（business-rules.md）: テスト'

    def test_claude_code(self):
        out = json.loads(business_guard.render('claude-code', 'claude', 'deny', self.REASON))
        self.assertEqual(out, {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': self.REASON}})
        self.assertEqual(json.loads(business_guard.render('claude-code', 'claude', 'ask', self.REASON))['hookSpecificOutput']['permissionDecision'], 'ask')
        self.assertIsNone(business_guard.render('claude-code', 'claude', 'none', ''))

    def test_codex_ask_does_not_block(self):
        out = json.loads(business_guard.render('codex', 'claude', 'ask', self.REASON))['hookSpecificOutput']
        self.assertNotIn('permissionDecision', out)
        self.assertEqual(out['hookEventName'], 'PreToolUse')
        self.assertIn(self.REASON, out['additionalContext'])
        self.assertIn('承認が無ければ', out['additionalContext'])
        deny = json.loads(business_guard.render('codex', 'claude', 'deny', self.REASON))['hookSpecificOutput']
        self.assertEqual(deny['permissionDecision'], 'deny')
        self.assertIsNone(business_guard.render('codex', 'claude', 'none', ''))

    def test_cursor(self):
        out = json.loads(business_guard.render('cursor', 'cursor', 'ask', self.REASON))
        self.assertEqual(out, {'permission': 'ask', 'user_message': self.REASON, 'agent_message': self.REASON})
        self.assertEqual(json.loads(business_guard.render('cursor', 'cursor', 'deny', self.REASON))['permission'], 'deny')
        self.assertEqual(business_guard.render('cursor', 'cursor', 'none', ''), '{}')

    def test_cursor_tool_input_is_a_json_string(self):
        payload = {'tool_name': 'send_message', 'mcp_server_name': 'gmail', 'tool_input': json.dumps({'to': ['x@example.jp']})}
        self.assertEqual(business_guard.tool_input_of(payload), {'to': ['x@example.jp']})
        self.assertEqual(business_guard.tool_input_of({'tool_input': 'not json'}), {})
        self.assertEqual(business_guard.tool_input_of({'tool_input': {'to': 'a'}}), {'to': 'a'})


class Hook(Base):
    def payload(self, tool='mcp__gmail__send_message', **extra):
        data = {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': {'to': 'someone@example.jp', 'body': '本文'}}
        data.update(extra)
        return data

    def test_claude_code_denies_and_asks(self):
        self.make_vault(rules_text(send='しない'))
        out = json.loads(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()))['hookSpecificOutput']
        self.assertEqual((out['hookEventName'], out['permissionDecision']), ('PreToolUse', 'deny'))
        (self.vault / 'business-rules.md').write_text(rules_text(send='確認してから'), encoding='utf-8')
        out = json.loads(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()))['hookSpecificOutput']
        self.assertEqual(out['permissionDecision'], 'ask')

    def test_codex_ask_is_context_only(self):
        self.make_vault(rules_text(send='確認してから'))
        out = json.loads(self.run_hook(['pre-tool', '--host', 'codex'], self.payload()))['hookSpecificOutput']
        self.assertNotIn('permissionDecision', out)
        self.assertIn('additionalContext', out)

    def test_cursor_string_input_and_empty_object(self):
        self.make_vault(rules_text(send='許した宛先だけ', allowed='me@example.com'))
        payload = {'tool_name': 'send_message', 'mcp_server_name': 'gmail', 'tool_input': json.dumps({'to': ['someone@example.jp']})}
        out = json.loads(self.run_hook(['pre-tool', '--host', 'cursor', '--format', 'cursor'], payload))
        self.assertEqual(out['permission'], 'deny')
        payload['tool_input'] = json.dumps({'to': ['me@example.com']})
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'cursor', '--format', 'cursor'], payload).strip(), '{}')

    def test_nothing_to_say_prints_nothing(self):
        self.make_vault(rules_text(send='自由'))
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()), '')
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload(tool='mcp__gmail__create_draft')), '')

    def test_missing_file_vault_or_config_is_silent(self):
        self.make_vault()   # business-rules.md が無い
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()), '')
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'cursor', '--format', 'cursor'], self.payload()).strip(), '{}')
        shutil.rmtree(str(self.vault))   # 記憶フォルダが無い
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()), '')

    def test_garbage_input_exits_zero_without_output(self):
        self.make_vault(rules_text(send='しない'))
        for raw in ('', 'not json', '[1, 2]', '{"tool_name": 5}', '{"tool_name": "mcp__gmail__send_message", "tool_input": 7}'):
            with self.subTest(raw=raw):
                out = self.run_hook(['pre-tool', '--host', 'claude-code'], None, raw=raw)
                if raw.startswith('{"tool_name": "mcp__gmail'):
                    self.assertIn('deny', out)   # 入力が壊れていても、道具の名前だけで決まる
                else:
                    self.assertEqual(out, '')
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'cursor', '--format', 'cursor'], None, raw='not json').strip(), '{}')

    def test_unreadable_rules_fail_open(self):
        self.make_vault()
        (self.vault / 'business-rules.md').write_bytes(b'\xff\xfe\x00broken')
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload()), '')

    def test_guard_does_not_write_anything(self):
        self.make_vault(rules_text(send='しない'))
        before = sorted(p.relative_to(self.base).as_posix() for p in self.base.rglob('*'))
        self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload())
        self.assertEqual(sorted(p.relative_to(self.base).as_posix() for p in self.base.rglob('*')), before)

    def test_standalone_check_prints_the_contract(self):
        self.make_vault(rules_text(send='しない'))
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'business_guard.py'), 'check', '--tool', 'mcp__gmail__send_message',
                               '--input', '{"to": "x@example.jp"}'], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ), timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((out['contract'], out['decision']), ('business_guard/1', 'deny'))
        self.assertNotIn('other.test', done.stdout)

    def test_registrations(self):
        claude = json.loads((ROOT / 'hooks' / 'hooks.json').read_text(encoding='utf-8'))['hooks']['PreToolUse']
        codex = json.loads((ROOT / 'hooks' / 'codex.json').read_text(encoding='utf-8'))['hooks']['PreToolUse']
        cursor = json.loads((ROOT / 'hooks' / 'cursor.json').read_text(encoding='utf-8'))['hooks']['beforeMCPExecution']
        for entry, host in ((claude, 'claude-code'), (codex, 'codex')):
            self.assertEqual(entry[0]['matcher'], 'mcp__.*')
            item = entry[0]['hooks'][0]
            self.assertEqual(item['timeout'], 5)
            self.assertEqual(len(item['command'].split('||')), 4)
            self.assertIn('hook.py" pre-tool --host %s' % host, item['command'])
            self.assertTrue(item['command'].rstrip().endswith('|| true'))
        self.assertIn('pre-tool --host cursor --format cursor', cursor[0]['command'])
        self.assertTrue(cursor[0]['command'].rstrip().endswith('|| echo {}'))
        self.assertNotIn('PreToolUse', json.loads((ROOT / 'hooks.json').read_text(encoding='utf-8'))['personal-work-agent-memory'])   # Antigravity には無い

    def test_hook_main_is_in_process_safe(self):
        self.make_vault(rules_text(send='しない'))
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', io.StringIO(json.dumps(self.payload()))), contextlib.redirect_stdout(out):
            self.assertEqual(hook.main(['pre-tool', '--host', 'claude-code']), 0)
        self.assertIn('"deny"', out.getvalue())


class Migration(Base):
    def copy_old_vault(self, settings_extra=''):
        shutil.copytree(str(FIXTURE), str(self.vault))
        if settings_extra:
            path = self.vault / 'settings.md'
            path.write_text(path.read_text(encoding='utf-8') + settings_extra, encoding='utf-8')

    def put_legacy(self, calendar='- 登録：確認せずに登録してよい\n- 変更・削除：しない\n', mail='- 送ってよい宛先と用途：本人宛てだけ\n', ops='- 必ず確認する操作：削除、支払い\n', tasks='- 例外：「推奨」の行だけ\n'):
        path = self.vault / 'settings.md'
        text = path.read_text(encoding='utf-8')
        for heading, body in (('## 予定（カレンダー）の権限（agent-core）', calendar), ('## メールの権限と宛先（agent-core）', mail),
                              ('## タスク管理ファイルの例外ルール', tasks), ('## 取り消せない操作の扱い', ops)):
            a = text.index(heading)
            b = text.index('\n## ', a + 3) + 1
            text = text[:a] + heading + '\n\n' + body + '\n' + text[b:]
        path.write_text(text, encoding='utf-8')

    def test_creates_file_carries_over_and_leaves_guard_unset(self):
        self.copy_old_vault()
        self.put_legacy()
        original = (self.vault / 'settings.md').read_bytes()
        report = upkeep.run(self.vault)
        self.assertIn('0005-business-rules', report['vault_steps']['applied'])
        text = (self.vault / 'business-rules.md').read_text(encoding='utf-8')
        for line in ('- 引き継ぎ：登録：確認せずに登録してよい', '- 引き継ぎ：変更・削除：しない', '- 引き継ぎ：送ってよい宛先と用途：本人宛てだけ',
                     '- 引き継ぎ：必ず確認する操作：削除、支払い', '- 引き継ぎ：例外：「推奨」の行だけ'):
            self.assertIn(line, text)
        rules = business_rules.parse(text)
        self.assertEqual({k: v for k, v in rules.items() if v}, {}, '移行した直後は、点検の欄は未設定（これまでの動きのまま）')
        self.assertEqual(business_guard.decide('mcp__gmail__send_message', {'to': 'x@example.jp'}, rules)[0], 'none')
        # 設定ファイルの旧い4つの節は1行の案内になり、控えが元と同じ
        settings = (self.vault / 'settings.md').read_text(encoding='utf-8')
        self.assertEqual(settings.count(business_rules.POINTER_LINE), 4)
        self.assertNotIn('本人宛てだけ', settings)
        backups = list((self.vault / '.agent' / 'backups' / 'migrations').rglob('settings*.md'))
        self.assertTrue(any(p.read_bytes() == original for p in backups))
        self.assertIn('0005-business-rules', (self.vault / '.agent' / 'migrations.log').read_text(encoding='utf-8'))

    def test_idempotent_and_never_overwrites(self):
        self.copy_old_vault()
        self.put_legacy()
        upkeep.run(self.vault)
        first = ((self.vault / 'business-rules.md').read_bytes(), (self.vault / 'settings.md').read_bytes())
        second = upkeep.run(self.vault)
        self.assertEqual(second['vault_steps']['applied'], [])
        self.assertEqual(((self.vault / 'business-rules.md').read_bytes(), (self.vault / 'settings.md').read_bytes()), first)
        # 利用者が書いたファイルは、設定ファイルに旧い節が残っていても触らない
        (self.vault / 'business-rules.md').write_text(rules_text(send='しない'), encoding='utf-8')
        settings = (self.vault / 'settings.md').read_bytes()
        upkeep.run(self.vault)
        self.assertEqual((self.vault / 'business-rules.md').read_text(encoding='utf-8'), rules_text(send='しない'))
        self.assertEqual((self.vault / 'settings.md').read_bytes(), settings)

    def test_existing_file_is_not_replaced_even_with_old_sections(self):
        self.copy_old_vault()
        self.put_legacy()
        (self.vault / 'business-rules.md').write_text('# 自分で書いた\n', encoding='utf-8')
        upkeep.run(self.vault)   # ほかの移行の段を先に済ませる
        before = (self.vault / 'settings.md').read_bytes()
        report = upkeep.run(self.vault)
        self.assertNotIn('0005-business-rules', report['vault_steps']['applied'])
        self.assertEqual((self.vault / 'business-rules.md').read_text(encoding='utf-8'), '# 自分で書いた\n')
        self.assertEqual((self.vault / 'settings.md').read_bytes(), before)

    def test_dry_run_writes_nothing(self):
        self.copy_old_vault()
        before = (self.vault / 'settings.md').read_bytes()
        report = upkeep.run(self.vault, dry_run=True)
        self.assertIn('0005-business-rules', report['vault_steps']['pending'])
        self.assertFalse((self.vault / 'business-rules.md').exists())
        self.assertEqual((self.vault / 'settings.md').read_bytes(), before)

    def test_example_only_sections_carry_nothing(self):
        self.copy_old_vault()
        upkeep.run(self.vault)
        text = (self.vault / 'business-rules.md').read_text(encoding='utf-8')
        self.assertTrue((self.vault / 'business-rules.md').is_file())
        self.assertFalse([l for l in text.splitlines() if l.startswith('- 引き継ぎ：') and '（例' in l])   # 雛形の例の行は、引き継がない

    def test_crlf_settings_keep_their_line_endings(self):
        self.copy_old_vault()
        path = self.vault / 'settings.md'
        path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        upkeep.run(self.vault)
        data = path.read_bytes()
        self.assertNotIn(b'\n', data.replace(b'\r\n', b''))
        self.assertIn(business_rules.POINTER_LINE.encode('utf-8'), data)

    def test_moved_settings_text_is_exact_and_idempotent(self):
        text = '## タスク管理ファイルの例外ルール\n\n- 例外：x\n\n## 別の節\n\n- 残る：y\n'
        out = business_rules.moved_settings_text(text)
        self.assertEqual(out, '## タスク管理ファイルの例外ルール\n\n%s\n\n## 別の節\n\n- 残る：y\n' % business_rules.POINTER_LINE)
        self.assertIsNone(business_rules.moved_settings_text(out))
        self.assertIsNone(business_rules.moved_settings_text('## 別の節\n\n- 残る：y\n'))

    def test_rule_is_registered_and_file_defaults_for_a_new_vault(self):
        self.assertIn('business-rules-created', upkeep_rules.rule_ids())
        self.assertEqual(len(upkeep_rules.for_plugin(upkeep_rules.VAULT_FILE_RULES, 'one-memory')), 0)
        self.vault.mkdir()
        setup.copy_starters(self.vault)
        rules = business_rules.parse((self.vault / 'business-rules.md').read_text(encoding='utf-8'))
        self.assertEqual((rules['mail_send'], rules['calendar_update'], rules['calendar_delete'], rules['calendar_create']), ('ask', 'ask', 'ask', 'free'))
        settings = (self.vault / 'settings.md').read_text(encoding='utf-8')
        self.assertIn('| 業務ルール | business-rules.md |', settings)
        self.assertNotIn('## メールの権限と宛先', settings)
        self.assertNotIn('## 予定（カレンダー）の権限', settings)
        # 作り直しても上書きしない
        (self.vault / 'business-rules.md').write_text('自分の\n', encoding='utf-8')
        setup.copy_starters(self.vault)
        self.assertEqual((self.vault / 'business-rules.md').read_text(encoding='utf-8'), '自分の\n')


class SessionStart(Base):
    def context(self, side_effects=True):
        if side_effects:
            return memory_boot.combined(host='claude-code')
        return memory_boot.memory_context(host='claude-code', side_effects=False)   # 手での読み込み（--print）。自動の移行をしない

    def test_block_replaces_the_old_settings_sections(self):
        shutil.copytree(str(FIXTURE), str(self.vault))
        path = self.vault / 'settings.md'
        path.write_text(path.read_text(encoding='utf-8').replace('- 登録：（例）確認せずに登録してよい ／ 登録前に確認する', '- 登録：旧い設定の登録の値'), encoding='utf-8')
        old = self.context(side_effects=False)
        self.assertIn('旧い設定の登録の値', old)                    # ファイルが無いときは、これまでどおり設定の節を入れる
        self.assertNotIn('[業務ルール（', old)
        (self.vault / 'business-rules.md').write_text(rules_text(send='確認してから', delete='しない'), encoding='utf-8')
        text = self.context()
        self.assertIn('[業務ルール（personal-work-agent）]', text)
        self.assertIn('- 送信：確認してから', text)
        self.assertIn('自分では書き換えない', text)
        self.assertNotIn('旧い設定の登録の値', text)               # 旧い節の要点は、もう入れない
        self.assertNotIn('予定（カレンダー）の権限', text)
        # 規則の側（データの区切りの外）にある
        self.assertLess(text.index('[業務ルール（'), text.index('<<<記憶フォルダのデータ ここから>>>'))

    def test_codex_and_cap_keep_the_size_small(self):
        shutil.copytree(str(FIXTURE), str(self.vault))
        (self.vault / 'business-rules.md').write_text(rules_text(send='確認してから') + '\n## そのほかの業務ルール\n\n' + '\n'.join('- 規則%d：%s' % (i, 'あ' * 80) for i in range(80)), encoding='utf-8')
        full = memory_boot.combined(host='claude-code')
        self.assertIn('（以下略。全文は business-rules.md）', full)
        self.assertLessEqual(len(full), memory_boot.TOTAL_CAP + 200)
        codex = memory_boot.combined(host='codex')
        self.assertIn('（以下略。全文は business-rules.md）', codex)
        self.assertLessEqual(len(codex), memory_boot.CODEX_CAP + 200)

    def test_banned_words_are_masked(self):
        shutil.copytree(str(FIXTURE), str(self.vault))
        path = self.vault / 'settings.md'
        path.write_text(path.read_text(encoding='utf-8') + '\n## 機密の扱い（confidentiality）\n\n- 禁止語：ダミー社外秘語\n', encoding='utf-8')
        (self.vault / 'business-rules.md').write_text(rules_text(send='確認してから') + '\n## そのほかの業務ルール\n\n- ダミー社外秘語は社外へ出さない\n', encoding='utf-8')
        self.assertNotIn('ダミー社外秘語は', self.context())

    def test_missing_file_gives_no_block_until_the_migration_runs(self):
        self.make_vault()
        self.assertNotIn('[業務ルール（', self.context(side_effects=False))
        self.assertIn('[業務ルール（', self.context())   # セッション開始は、旧い記憶フォルダに業務ルールを自動で作ってから読む


class WordMatchTest(unittest.TestCase):
    """操作名は語で見る。部分一致で、関係ない道具を止めない。"""

    RULES = {'mail_send': 'ask', 'calendar_create': 'free', 'calendar_update': 'ask',
             'calendar_delete': 'ask', 'tool_words': ['delete', 'trash', 'pay', 'book']}

    def decision(self, tool):
        return business_guard.decide(tool, {}, self.RULES)[0]

    def test_words(self):
        self.assertEqual(self.decision('mcp__outlook__sendMail'), 'ask')
        self.assertEqual(self.decision('mcp__gmail__get_sender_info'), 'none')
        self.assertEqual(self.decision('mcp__drive__list_bookmarks'), 'none')
        self.assertEqual(self.decision('mcp__x__get_display_settings'), 'none')
        self.assertEqual(self.decision('mcp__google_calendar__get_address'), 'none')
        self.assertEqual(self.decision('mcp__shop__booking'), 'ask')
        self.assertEqual(self.decision('mcp__drive__trash_file'), 'ask')
        self.assertEqual(self.decision('mcp__x__deleteItems'), 'ask')
