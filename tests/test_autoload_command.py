"""doctor が旧方式の自動読み込み（settings.json の登録）の残りを知らせること、各入口のフックの py -3 の確認。"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import doctor  # noqa: E402
import setup  # noqa: E402


class DoctorAutoload(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / 'claude config'
        self.config.mkdir()
        self.saved = dict(os.environ)
        os.environ['WORK_AGENT_CONFIG'] = str(Path(self.tmp.name) / 'none.json')
        os.environ.pop('WORK_AGENT_VAULT', None)
        os.environ['HOME'] = self.tmp.name
        os.environ['USERPROFILE'] = self.tmp.name
        self.addCleanup(self.restore)

    def restore(self):
        os.environ.clear()
        os.environ.update(self.saved)

    def settings(self, command):
        (self.config / 'settings.json').write_text(json.dumps({'hooks': {'SessionStart': [{'hooks': [
            {'type': 'command', 'command': command}]}]}}), encoding='utf-8')

    def test_not_registered_is_ok(self):
        found = doctor.check_autoload(self.config)
        self.assertTrue(found['ok'])
        self.assertIn('残っていない', found['detail'])

    def test_old_registration_is_reported_with_fix(self):
        self.settings('python3 -X utf8 "%s/personal-work-agent/boot.py" 2>/dev/null || true' % self.config.as_posix())
        found = doctor.check_autoload(self.config)
        self.assertFalse(found['ok'])
        self.assertFalse(found['required'])  # 旧い登録の残りで「導入失敗」にはしない
        self.assertIn('settings.json に残っています', found['detail'])
        self.assertIn('--claude-autoload off', found['hint'])

    def test_unreadable_settings_does_not_fail(self):
        (self.config / 'settings.json').write_text('{ not json', encoding='utf-8')
        found = doctor.check_autoload(self.config)
        self.assertTrue(found['ok'])

    def test_plugin_hook_is_checked_by_doctor(self):
        found = doctor.check_hooks()
        self.assertTrue(found['ok'], found)
        self.assertIn('hooks/hooks.json', found['detail'])


class OtherHosts(unittest.TestCase):
    def test_every_host_hook_tries_py_launcher_and_keeps_posix_fallback(self):
        for name in ('hooks.json', 'hooks/hooks.json', 'hooks/codex.json', 'hooks/cursor.json'):
            text = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('py -3 -X utf8', text, name)
            self.assertTrue(text.index('python3 -X utf8') < text.index('py -3 -X utf8') < text.index('python -X utf8'), name)
            json.loads(text)


if __name__ == '__main__':
    unittest.main()
