"""モデルの対応表（scripts/model_catalog.py）の確認。通信しない・仮の HOME。"""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import model_catalog  # noqa: E402
import upkeep  # noqa: E402

FIXTURE = """
# Models
Demanding: `gpt-6.3-astra`, gpt-6.2-astra and gpt-6-astra.
Everyday: gpt-6.2-sol, gpt-6.1-sol. Fast: gpt-6.1-terra.
Efficient: **gpt-6-luna**. See gpt-6.2-sol again. Not models: gpt-4 era, GPT-5.
"""


class Catalog(unittest.TestCase):
    def test_values(self):
        c = model_catalog
        self.assertEqual((c.get('claude-code', 'light'), c.get('claude-code', 'standard')), ('haiku', 'sonnet'))
        self.assertEqual((c.get('antigravity', 'light'), c.get('antigravity', 'standard')), ('flash', 'pro'))
        self.assertEqual((c.get('codex', 'light'), c.get('codex', 'standard'), c.TABLE['codex']['tiers']['light']['effort']), ('gpt-6-luna', 'gpt-6.2-sol', 'low'))
        self.assertIsNone(c.get('cursor', 'light'))
        self.assertIsNone(c.get('nowhere', 'light'))
        for host, entry in c.TABLE.items():
            self.assertRegex(entry['checked'], r'^\d{4}-\d{2}-\d{2}$')
            if entry['tiers']:
                self.assertTrue(entry['source'].startswith('https://'), host)

    def test_codex_values_are_known_models(self):
        for tier in model_catalog.TIERS:
            self.assertIn(model_catalog.get('codex', tier), model_catalog.KNOWN_CODEX)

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


class Schedules(unittest.TestCase):
    def test_schedules_show_concrete_models(self):
        report = upkeep.schedules_report('personal-work-agent')
        by_id = {s['id']: s for s in report['schedules']}
        self.assertEqual(by_id['briefing']['models'], {'Codex': 'gpt-6-luna', 'Claude': 'haiku', 'Antigravity': 'flash'})
        self.assertEqual(by_id['memory-tidy']['models']['Codex'], 'gpt-6.2-sol')
        lines = []
        upkeep.render_schedules(report, lines.append)
        self.assertTrue(any('おすすめのモデル: 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash）' in line for line in lines))
        self.assertTrue(any('おすすめのモデル: 標準（Codex: gpt-6.2-sol／Claude: sonnet／Antigravity: pro）' in line for line in lines))


if __name__ == '__main__':
    unittest.main()
