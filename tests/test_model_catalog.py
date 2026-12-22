"""モデルの対応表（scripts/model_catalog.py）の確認。通信しない・仮の HOME。"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import audit_agent  # noqa: E402
import model_catalog  # noqa: E402
import upkeep  # noqa: E402

FIXTURE = """
# Models
Demanding: `gpt-6.3-astra`, gpt-6.2-astra and gpt-6-astra.
Everyday: gpt-6.2-sol, gpt-6.1-sol. Fast: gpt-6.1-terra.
Efficient: **gpt-6-luna**. See gpt-6.2-sol again. Not models: gpt-4 era, GPT-5.
"""


def front_model(path):
    return re.search(r'(?m)^model:\s*(\S+)\s*$', Path(path).read_text(encoding='utf-8')).group(1)


class Catalog(unittest.TestCase):
    def test_values(self):
        c = model_catalog
        self.assertEqual((c.get('claude-code', 'light'), c.get('claude-code', 'standard')), ('haiku', 'sonnet'))
        self.assertEqual((c.get('antigravity', 'light'), c.get('antigravity', 'standard')), ('flash', 'pro'))
        self.assertEqual((c.get('codex', 'light'), c.get('codex', 'standard'), c.effort('codex', 'light')), ('gpt-6-luna', 'gpt-6.2-sol', 'low'))
        self.assertIsNone(c.get('cursor', 'light'))
        self.assertIsNone(c.get('nowhere', 'light'))
        for host, entry in c.TABLE.items():
            self.assertRegex(entry['checked'], r'^\d{4}-\d{2}-\d{2}$')
            if entry['tiers']:
                self.assertTrue(entry['source'].startswith('https://'), host)

    def test_codex_values_are_known_models(self):
        for tier in model_catalog.TIERS:
            self.assertIn(model_catalog.get('codex', tier), model_catalog.KNOWN_CODEX)

    def test_agent_files_match_the_catalog(self):
        self.assertEqual(front_model(ROOT / 'claude-agents' / 'pwa-auditor.md'), model_catalog.get('claude-code', 'light'))
        self.assertEqual(front_model(ROOT / 'agents' / 'pwa-auditor.md'), model_catalog.get('antigravity', 'light'))

    def test_show_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(model_catalog.main(['show', '--host', 'codex']), 0)
        data = json.loads(out.getvalue())
        self.assertEqual(list(data['hosts']), ['codex'])
        self.assertEqual(data['hosts']['codex']['tiers']['light']['model'], 'gpt-6-luna')

    def test_extract_slugs_skips_asset_names(self):
        page = 'gpt-6-luna gpt-6-luna-block gpt-6.2-sol-texture'
        self.assertEqual(model_catalog.extract_slugs(page), ['gpt-6-luna'])

    def test_extract_slugs(self):
        self.assertEqual(model_catalog.extract_slugs(FIXTURE),
                         ['gpt-6.3-astra', 'gpt-6.2-astra', 'gpt-6-astra', 'gpt-6.2-sol', 'gpt-6.1-sol', 'gpt-6.1-terra', 'gpt-6-luna', 'gpt-4'])

    def test_links_and_images_are_not_model_names(self):
        page = ('![a](/images/gpt-6.3-astra-block.png) [b](#gpt-55-retirement) <img src="/x/gpt-61-sol.webp"> '
                '## Retirement {#gpt-6-astra-texture} https://example.com/gpt-61-terra and gpt-6-luna')
        self.assertEqual(model_catalog.extract_slugs(page), ['gpt-6-luna'])

    def test_diff_reports_new_and_removed(self):
        listed = [s for s in model_catalog.extract_slugs(FIXTURE) if s != 'gpt-4']
        self.assertEqual(model_catalog.diff(listed), ([], []))
        new, gone = model_catalog.diff(listed + ['gpt-7-nova'])
        self.assertEqual((new, gone), (['gpt-7-nova'], []))
        new, gone = model_catalog.diff([s for s in listed if s != 'gpt-6-luna'])
        self.assertEqual((new, gone), ([], ['gpt-6-luna']))

    def test_check_docs_exit_codes(self):
        lines = []
        listed_ok = FIXTURE.replace('gpt-4', 'x')
        self.assertEqual(model_catalog.check_docs(strict=True, text=listed_ok, out=lines.append), 0)
        changed = listed_ok + ' gpt-7-nova'
        self.assertEqual(model_catalog.check_docs(strict=False, text=changed, out=lines.append), 0)
        self.assertEqual(model_catalog.check_docs(strict=True, text=changed, out=lines.append), 1)
        self.assertTrue(any('gpt-7-nova' in line for line in lines))
        self.assertEqual(model_catalog.check_docs(strict=True, text=listed_ok.replace('gpt-6-luna', ''), out=lines.append), 1)
        # ページから名前が取れないときは、落とさない
        self.assertEqual(model_catalog.check_docs(strict=True, text='nothing here', out=lines.append), 0)

    def test_network_error_does_not_fail(self):
        with mock.patch.object(model_catalog, 'fetch', side_effect=OSError('offline')):
            self.assertEqual(model_catalog.check_docs(strict=True, out=lambda line: None), 0)


class Installed(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.home = Path(self.folder.name).resolve() / 'home'
        self.codex = self.home / '.codex'
        patcher = mock.patch.dict(os.environ, {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'CODEX_HOME': str(self.codex)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.target = self.codex / 'agents' / 'pwa-auditor.toml'

    def v1_file(self):
        body = 'name = "pwa_auditor"\nmodel_reasoning_effort = "low"\n'
        text = '# pwa-managed: pwa-auditor v1 sha256=%s\n%s' % (audit_agent.digest(body), body)
        self.target.parent.mkdir(parents=True)
        self.target.write_text(text, encoding='utf-8')
        return text

    def test_install_writes_the_catalog_model(self):
        self.assertEqual(audit_agent.install()['action'], 'installed')
        text = self.target.read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# pwa-managed: pwa-auditor v2 sha256='))
        self.assertRegex(text, r'(?m)^model = "gpt-6-luna"$')
        self.assertRegex(text, r'(?m)^model_reasoning_effort = "low"$')
        self.assertNotIn('{{', text)

    def test_v1_is_replaced_with_a_backup(self):
        old = self.v1_file()
        report = audit_agent.install()
        self.assertEqual(report['action'], 'updated')
        self.assertEqual(Path(report['backup']).read_text(encoding='utf-8'), old)
        self.assertIn('model = "gpt-6-luna"', self.target.read_text(encoding='utf-8'))

    def test_catalog_change_updates_a_managed_copy(self):
        audit_agent.install()
        tiers = {'light': {'model': 'gpt-6.2-luna', 'effort': 'low'}, 'standard': {'model': 'gpt-6.2-sol', 'effort': None}}
        with mock.patch.dict(model_catalog.TABLE['codex'], {'tiers': tiers}):
            self.assertEqual(audit_agent.classify()[0], 'outdated')
            self.assertTrue(audit_agent.refresh())
            self.assertIn('model = "gpt-6.2-luna"', self.target.read_text(encoding='utf-8'))
        self.assertEqual(len(list((self.codex / 'personal-work-agent' / 'backups').glob('*.toml'))), 1)

    def test_refresh_never_touches_user_files_or_installs(self):
        self.assertFalse(audit_agent.refresh())
        self.assertFalse(self.target.exists())
        self.target.parent.mkdir(parents=True)
        self.target.write_text('name = "mine"\n', encoding='utf-8')
        self.assertFalse(audit_agent.refresh())
        self.assertEqual(self.target.read_text(encoding='utf-8'), 'name = "mine"\n')
        self.target.write_text('# pwa-managed: pwa-auditor v1 sha256=%s\nname = "edited"\n' % ('0' * 64), encoding='utf-8')
        before = self.target.read_text(encoding='utf-8')
        self.assertFalse(audit_agent.refresh())
        self.assertEqual(self.target.read_text(encoding='utf-8'), before)

    def test_refresh_does_not_raise(self):
        with mock.patch.object(audit_agent, 'classify', side_effect=RuntimeError('boom')):
            self.assertFalse(audit_agent.refresh())

    def test_session_start_refreshes_only_for_codex(self):
        old = self.v1_file()
        with mock.patch('memory_boot.setup_state', return_value=('ready', None)), mock.patch.object(upkeep, 'enabled', return_value=True), \
                mock.patch.object(upkeep, 'run', return_value={'vault_steps': {'applied': []}, 'config': {'removed': [], 'backup': None}}):
            upkeep.session_start_text(host='claude-code', source='clear')
            self.assertEqual(self.target.read_text(encoding='utf-8'), old)
            upkeep.session_start_text(host='codex', source='clear')
        self.assertIn('model = "gpt-6-luna"', self.target.read_text(encoding='utf-8'))


class Schedules(unittest.TestCase):
    def test_schedules_show_concrete_models(self):
        report = upkeep.schedules_report('personal-work-agent')
        by_id = {s['id']: s for s in report['schedules']}
        self.assertEqual(by_id['mail']['models'], {'Codex': 'gpt-6-luna', 'Claude': 'haiku', 'Antigravity': 'flash'})
        self.assertEqual(by_id['memory-tidy']['models']['Codex'], 'gpt-6.2-sol')
        lines = []
        upkeep.render_schedules(report, lines.append)
        self.assertTrue(any('おすすめのモデル: 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash）' in line for line in lines))
        self.assertTrue(any('おすすめのモデル: 標準（Codex: gpt-6.2-sol／Claude: sonnet／Antigravity: pro）' in line for line in lines))


if __name__ == '__main__':
    unittest.main()
