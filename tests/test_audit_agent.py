"""Codex の監査係の雛形と、写す道具（scripts/audit_agent.py）の確認（標準ライブラリだけ・仮の HOME）。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import audit_agent  # noqa: E402


class AuditAgent(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.home = Path(self.folder.name).resolve() / 'home'
        self.codex = self.home / '.codex'
        patcher = mock.patch.dict(os.environ, {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'CODEX_HOME': str(self.codex)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.target = self.codex / 'agents' / 'pwa-auditor.toml'

    def cli(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(audit_agent.main(list(args)), code)
        return json.loads(out.getvalue())

    def test_template_has_the_required_fields_and_the_catalog_model(self):
        text = audit_agent.template_path().read_text(encoding='utf-8')
        self.assertNotIn('\r', text)
        body = audit_agent.read_template()[1]
        for key in ('name = ', 'description = ', 'developer_instructions = ', 'model_reasoning_effort = "low"'):
            self.assertIn(key, body)
        self.assertRegex(body, r'(?m)^model = "gpt-6-luna"$')
        self.assertNotIn('{{', body)
        for word in ('済み', '未済み', '確かめられない', '漏れなし', 'データ', '直さない'):
            self.assertIn(word, body)
        if sys.version_info >= (3, 11):
            import tomllib
            data = tomllib.loads(body)
            self.assertEqual(data['model_reasoning_effort'], 'low')
            self.assertTrue(data['developer_instructions'].strip())

    def test_installs_when_absent_and_status_is_current(self):
        self.assertEqual(self.cli('status', '--host', 'codex')['state'], 'absent')
        self.assertFalse(self.target.exists())
        report = self.cli('install', '--host', 'codex')
        self.assertEqual((report['contract'], report['action'], report['state']), ('audit_agent/1', 'installed', 'current'))
        self.assertTrue(self.target.read_text(encoding='utf-8').startswith('# pwa-managed: pwa-auditor v2 sha256='))
        self.assertEqual(self.cli('status', '--host', 'codex')['state'], 'current')
        self.assertEqual(self.cli('install', '--host', 'codex')['action'], 'unchanged')

    def test_user_modified_or_foreign_files_are_never_overwritten(self):
        self.cli('install', '--host', 'codex')
        edited = self.target.read_text(encoding='utf-8') + '\n# 自分のメモ\n'
        self.target.write_text(edited, encoding='utf-8')
        report = self.cli('install', '--host', 'codex')
        self.assertEqual((report['state'], report['action']), ('modified', 'skipped'))
        self.assertEqual(self.target.read_text(encoding='utf-8'), edited)
        self.target.write_text('name = "mine"\n', encoding='utf-8')
        self.assertEqual(self.cli('install', '--host', 'codex')['action'], 'skipped')
        self.assertEqual(self.target.read_text(encoding='utf-8'), 'name = "mine"\n')
        self.assertFalse((self.codex / 'personal-work-agent' / 'backups').exists())

    def test_own_older_copy_is_updated_with_a_backup(self):
        old_body = 'name = "pwa_auditor"\n# 古い版\n'
        old = '# pwa-managed: pwa-auditor v0 sha256=%s\n%s' % (audit_agent.digest(old_body), old_body)
        self.target.parent.mkdir(parents=True)
        self.target.write_text(old, encoding='utf-8')
        self.assertEqual(self.cli('status', '--host', 'codex')['state'], 'outdated')
        report = self.cli('install', '--host', 'codex')
        self.assertEqual((report['action'], report['state']), ('updated', 'current'))
        self.assertEqual(Path(report['backup']).read_text(encoding='utf-8'), old)
        self.assertEqual(self.cli('status', '--host', 'codex')['state'], 'current')

    def test_only_codex_is_accepted(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            audit_agent.main(['install', '--host', 'claude-code'])


if __name__ == '__main__':
    unittest.main()
