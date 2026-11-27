"""接続先（チャット・メール・予定）が既定で未設定であることの点検（標準ライブラリだけ）。

Slack・Outlook を前提にしない。未設定のまま接続先が要る道具は、案内を出して止まる。一時の WORK_AGENT_CONFIG を使う。
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import setup as setup_module  # noqa: E402
import work_config  # noqa: E402

MESSAGE = '接続先が未設定です。初回設定（はじめる）か設定ファイルの services で選んでください'


class ServicesBase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.config = self.base / 'cfg' / 'config.json'
        self.saved = {k: os.environ.get(k) for k in ('WORK_AGENT_CONFIG', 'WORK_AGENT_VAULT')}
        os.environ['WORK_AGENT_CONFIG'] = str(self.config)
        os.environ.pop('WORK_AGENT_VAULT', None)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.folder.cleanup()

    def write_config(self, data):
        self.config.parent.mkdir(parents=True, exist_ok=True)
        self.config.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def run_script(self, name, args):
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', WORK_AGENT_CONFIG=str(self.config))
        env.pop('WORK_AGENT_VAULT', None)
        return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / name)] + list(args), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)


class Defaults(ServicesBase):
    def test_nothing_is_presumed(self):
        self.assertEqual(work_config.services(), {'chat': [], 'mail': [], 'calendar': []})
        self.write_config({'services': {'chat': '', 'mail': '  ', 'calendar': None}})
        self.assertEqual(work_config.services(), {'chat': [], 'mail': [], 'calendar': []})
        self.assertIsNone(work_config.calendar_url())

    def test_example_config_has_empty_services(self):
        example = json.loads((ROOT / 'examples' / 'config.example.json').read_text(encoding='utf-8'))
        self.assertEqual(example['services'], {'chat': '', 'mail': '', 'calendar': ''})

    def test_configured_names_are_normalised(self):
        self.write_config({'services': {'chat': 'Google_Chat', 'mail': ['gmail', 'outlook'], 'calendar': 'google-calendar'}})
        self.assertEqual(work_config.services(), {'chat': ['google-chat'], 'mail': ['gmail', 'outlook'],
                                                  'calendar': ['google-calendar']})
        self.assertEqual(work_config.require_service('chat'), ['google-chat'])
        self.assertTrue(work_config.calendar_url().startswith('https://calendar.google.com'))
        self.assertEqual(work_config.watch_sources()['all'], ['google-chat', 'gmail', 'outlook'])

    def test_require_service_stops_with_guidance(self):
        for kind in ('chat', 'mail', 'calendar'):
            with self.subTest(kind):
                with self.assertRaises(work_config.ServicesNotSet) as caught:
                    work_config.require_service(kind)
                self.assertIn(MESSAGE, str(caught.exception))
        self.write_config({'services': {'mail': 'gmail'}})
        self.assertEqual(work_config.require_service('mail'), ['gmail'])
        with self.assertRaises(work_config.ServicesNotSet):
            work_config.require_service('chat')

    def test_watch_sources_need_chat_or_mail(self):
        with self.assertRaises(work_config.ServicesNotSet) as caught:
            work_config.watch_sources()
        self.assertIn(MESSAGE, str(caught.exception))
        self.write_config({'services': {'calendar': 'outlook'}})
        with self.assertRaises(work_config.ServicesNotSet):
            work_config.watch_sources()
        self.write_config({'services': {'mail': 'gmail'}})
        self.assertEqual(work_config.watch_sources(), {'chat': [], 'mail': ['gmail'], 'all': ['gmail']})


class ScriptsStop(ServicesBase):
    def test_work_watch_stops_with_the_message(self):
        state, config, until = self.base / 'state.json', self.base / 'c.json', self.base / 'u.json'
        config.write_text(json.dumps({'targets': [{'target': ['slack', 'T1', 'C1'], 'since': '2026-11-01T00:00:00+09:00'}]}),
                          encoding='utf-8')
        until.write_text(json.dumps({'until': '2026-11-02T00:00:00+09:00'}), encoding='utf-8')
        done = self.run_script('work_watch.py', ['plan', '--state', state, '--config', config, until])
        self.assertEqual(done.returncode, 2)
        self.assertIn(MESSAGE, done.stderr.decode('utf-8'))
        self.assertNotIn('Traceback', done.stderr.decode('utf-8'))
        self.write_config({'services': {'chat': 'slack'}})
        done = self.run_script('work_watch.py', ['plan', '--state', state, '--config', config, until])
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))

    def test_task_board_calendar_needs_a_calendar_service(self):
        import task_board
        with self.assertRaises(work_config.ServicesNotSet) as caught:
            task_board.make_server(source=self.base / 't.md', backups=self.base / 'b')
        self.assertIn(MESSAGE, str(caught.exception))
        # 予定ファイルを指定すれば、接続先が未設定でも画面は開ける（ラベルは「予定」）
        server = task_board.make_server(source=self.base / 't.md', backups=self.base / 'b',
                                        calendar_source=self.base / 'calendar.json')
        server.server_close()
        self.assertEqual(task_board.calendar_label(), '予定')
        self.write_config({'services': {'calendar': 'google-calendar'}})
        work_config.require_service('calendar')
        task_board.make_server(source=self.base / 't.md', backups=self.base / 'b', calendar_reader=lambda: {}).server_close()
        self.assertEqual(task_board.calendar_label(), 'Google カレンダー')

    def test_friendly_errors_hook_prints_only_the_message(self):
        code = ('import work_config; work_config.friendly_errors(); work_config.require_service("mail")')
        done = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=dict(os.environ, PYTHONPATH=str(SCRIPTS), WORK_AGENT_CONFIG=str(self.config), PYTHONUTF8='1'),
                              cwd=str(ROOT), timeout=60)
        self.assertEqual(done.returncode, 2)
        self.assertIn(MESSAGE, done.stderr.decode('utf-8'))
        self.assertNotIn('Traceback', done.stderr.decode('utf-8'))


class SetupWritesServices(ServicesBase):
    def test_parse_services_validates_choices(self):
        self.assertEqual(setup_module.parse_services('google-chat', 'Gmail,outlook', 'google-calendar'),
                         {'chat': ['google-chat'], 'mail': ['gmail', 'outlook'], 'calendar': ['google-calendar']})
        self.assertEqual(setup_module.parse_services(None, '', None), {'mail': []})
        for kind, bad in (('chat', 'line'), ('mail', 'slack'), ('calendar', 'gmail')):
            with self.subTest(kind):
                with self.assertRaises(setup_module.SetupError):
                    setup_module.parse_services(**{kind: bad})
        for name in ('slack', 'google-chat', 'teams'):
            self.assertIn(name, work_config.SERVICE_CHOICES['chat'])
        for name in ('gmail', 'outlook'):
            self.assertIn(name, work_config.SERVICE_CHOICES['mail'])
        for name in ('google-calendar', 'outlook'):
            self.assertIn(name, work_config.SERVICE_CHOICES['calendar'])

    def test_setup_without_options_leaves_services_unset(self):
        vault = self.base / 'v'
        setup_module.run(str(vault), 'claude-code', assume_yes=True, out=lambda _t: None)
        self.assertEqual(work_config.services(), {'chat': [], 'mail': [], 'calendar': []})

    def test_cli_writes_services_and_keeps_other_settings(self):
        vault = self.base / 'v'
        done = self.run_script('setup.py', ['--vault', vault, '--yes', '--chat', 'google-chat', '--mail', 'gmail',
                                            '--calendar', 'google-calendar'])
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        data = json.loads(self.config.read_text(encoding='utf-8'))
        self.assertEqual(data['services'], {'chat': 'google-chat', 'mail': 'gmail', 'calendar': 'google-calendar'})
        self.assertEqual(data['vault'], str(vault))
        self.assertIn('paths', data)
        # 保管庫がもうあっても、接続先だけを書き直せる（指定しなかった種類は変えない）
        done = self.run_script('setup.py', ['--vault', vault, '--yes', '--mail', 'outlook,gmail'])
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        data = json.loads(self.config.read_text(encoding='utf-8'))
        self.assertEqual(data['services'], {'chat': 'google-chat', 'mail': ['outlook', 'gmail'], 'calendar': 'google-calendar'})
        self.assertEqual(work_config.services()['mail'], ['outlook', 'gmail'])

    def test_cli_rejects_an_unknown_name(self):
        done = self.run_script('setup.py', ['--vault', self.base / 'v', '--yes', '--chat', 'line'])
        self.assertEqual(done.returncode, 1)
        self.assertIn('slack', done.stderr.decode('utf-8'))
        self.assertFalse(self.config.exists())

    def test_connector_mode_can_write_services(self):
        done = self.run_script('setup.py', ['--connector', 'テストのドライブ', '--yes', '--chat', 'teams'])
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        data = json.loads(self.config.read_text(encoding='utf-8'))
        self.assertEqual(data['vault_access'], 'connector')
        self.assertEqual(data['services']['chat'], 'teams')

    def test_setup_skill_mentions_the_options(self):
        text = (ROOT / 'skills' / 'setup' / 'SKILL.md').read_text(encoding='utf-8')
        for word in ('--chat', '--mail', '--calendar', 'services', MESSAGE):
            self.assertIn(word, text)


if __name__ == '__main__':
    unittest.main()
