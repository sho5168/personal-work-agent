"""道具を使う直前の点検（business_guard.py・hook.py pre-tool）の試験（標準ライブラリだけ）。仮の HOME・設定・記憶フォルダだけを使う。"""
import json
import os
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


def rules_with(**changes):
    return dict(business_guard.DEFAULT_RULES, **changes)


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

    def make_vault(self, guard=None):
        self.vault.mkdir(exist_ok=True)
        if guard is not None:
            self.config.write_text(json.dumps({'vault': str(self.vault), 'guard': guard}), encoding='utf-8')

    def run_hook(self, args, payload, raw=None):
        env = dict(os.environ)
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'hook.py')] + args,
                              input=raw if raw is not None else json.dumps(payload), capture_output=True, text=True, encoding='utf-8',
                              env=env, cwd=str(self.base), timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout


class Decide(unittest.TestCase):
    def decide(self, tool, tool_input=None, server='', **rules):
        return business_guard.decide(tool, tool_input or {}, rules_with(**rules), server)[0]

    def test_defaults(self):
        expected = {'mcp__gmail__send_message': 'ask', 'mcp__Gmail__reply': 'ask', 'mcp__Gmail__forward': 'ask', 'mcp__outlook__send_mail': 'ask',
                    'mcp__plugin_x_mail__sendEmail': 'ask', 'mcp__Gmail__create_draft': 'none', 'mcp__Gmail__search_threads': 'none',
                    'mcp__slack__send_message': 'none', 'mcp__Google_Calendar__create_event': 'none', 'mcp__Google_Calendar__update_event': 'ask',
                    'mcp__calendar__patch_event': 'ask', 'mcp__calendar__move_event': 'ask', 'mcp__Google_Calendar__respond_to_event': 'ask',
                    'mcp__Google_Calendar__delete_event': 'ask', 'mcp__calendar__remove_event': 'ask', 'mcp__Google_Calendar__list_events': 'none',
                    'mcp__Gmail__trash_message': 'ask', 'mcp__Google_Drive__trash_file': 'ask', 'mcp__shop__pay_invoice': 'ask',
                    'mcp__Google_Drive__read_file_content': 'none', 'mcp__x__list_bookmarks': 'none'}
        for tool, want in expected.items():
            with self.subTest(tool=tool):
                self.assertEqual(self.decide(tool), want)

    def test_modes(self):
        self.assertEqual(self.decide('mcp__gmail__send_message', mail_send='deny'), 'deny')
        self.assertEqual(self.decide('mcp__gmail__send_message', mail_send='free'), 'none')
        self.assertEqual(self.decide('mcp__calendar__insert', calendar_create='ask'), 'ask')
        self.assertEqual(self.decide('mcp__calendar__add_event', calendar_create='deny'), 'deny')
        # 予定の欄で「自由」と決めた操作は、取り消せない操作の語では確認しない
        self.assertEqual(self.decide('mcp__Google_Calendar__delete_event', calendar_delete='free'), 'none')

    def test_cursor_server_name(self):
        self.assertEqual(self.decide('send_message', server='gmail'), 'ask')
        self.assertEqual(self.decide('send_message', server='slack'), 'none')


class Allowlist(unittest.TestCase):
    RULES = rules_with(mail_send='allowlist', mail_allowed=['me@example.com', '@example.org'])

    def decide(self, tool_input, tool='mcp__gmail__send_message'):
        return business_guard.decide(tool, tool_input, self.RULES)[0]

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
        rules = rules_with(mail_send='allowlist')
        self.assertEqual(business_guard.decide('mcp__gmail__send_message', {'to': 'me@example.com'}, rules)[0], 'deny')

    def test_reason_never_echoes_addresses(self):
        decision, reason = business_guard.decide('mcp__gmail__send_message', {'to': 'secret@example.jp', 'body': 'ひみつの本文'}, self.RULES)
        self.assertEqual(decision, 'deny')
        self.assertNotIn('secret', reason)
        self.assertNotIn('ひみつ', reason)
        self.assertTrue(reason.startswith('既定の決まり'))


class Output(unittest.TestCase):
    REASON = '既定の決まり: テスト'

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

    def decision(self, tool='mcp__gmail__send_message'):
        out = self.run_hook(['pre-tool', '--host', 'claude-code'], self.payload(tool=tool))
        return json.loads(out)['hookSpecificOutput']['permissionDecision'] if out else 'none'

    def test_defaults_and_config_override(self):
        self.make_vault()
        self.assertEqual(self.decision(), 'ask')
        self.assertEqual(self.decision('mcp__gmail__create_draft'), 'none')
        self.make_vault({'mail_send': 'deny', 'tool_words': 'こわれた値'})   # 型の違う欄は既定のまま
        self.assertEqual(self.decision(), 'deny')
        self.assertEqual(self.decision('mcp__drive__delete_file'), 'ask')

    def test_codex_ask_is_context_only(self):
        self.make_vault()
        out = json.loads(self.run_hook(['pre-tool', '--host', 'codex'], self.payload()))['hookSpecificOutput']
        self.assertNotIn('permissionDecision', out)
        self.assertIn('additionalContext', out)

    def test_cursor_string_input_and_empty_object(self):
        self.make_vault({'mail_send': 'allowlist', 'mail_allowed': ['me@example.com']})
        args = ['pre-tool', '--host', 'cursor', '--format', 'cursor']
        payload = {'tool_name': 'send_message', 'mcp_server_name': 'gmail', 'tool_input': json.dumps({'to': ['someone@example.jp']})}
        self.assertEqual(json.loads(self.run_hook(args, payload))['permission'], 'deny')
        payload['tool_input'] = json.dumps({'to': ['me@example.com']})
        self.assertEqual(self.run_hook(args, payload).strip(), '{}')

    def test_no_vault_or_broken_input_decides_nothing(self):
        self.assertEqual(self.decision(), 'none')   # 記憶フォルダがまだ無い
        self.make_vault()
        self.assertEqual(self.run_hook(['pre-tool', '--host', 'claude-code'], None, raw='こわれた入力'), '')


if __name__ == '__main__':
    unittest.main()
