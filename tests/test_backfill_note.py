"""定期実行がクラウドのときだけ、PC の会話の拾い直しを頼む（scripts/memory_extension.py の backfill_note）。"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))

import diary_backfill  # noqa: E402
import memory_extension  # noqa: E402

NOW = 1_800_000_000.0


class BackfillNote(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.vault = Path(folder.name) / 'vault'
        self.vault.mkdir()
        patcher = mock.patch.dict(os.environ, {'WORK_AGENT_CONFIG': str(Path(folder.name) / 'config.json')})
        patcher.start()
        self.addCleanup(patcher.stop)

    def settings(self, value):
        (self.vault / 'settings.md').write_text('## 定期実行（scheduling）\n\n- 定期実行の場所：%s\n' % value, encoding='utf-8')

    def pending(self, *ids):
        report = {'days': [{'sessions': [{'session_id': i} for i in ids]}]}
        return mock.patch.object(diary_backfill, 'build_since_last_run', return_value=report)

    def test_only_when_scheduled_runs_are_in_the_cloud(self):
        with self.pending('a'):
            self.assertEqual(memory_extension.backfill_note(self.vault, now=NOW), '')
            for value in ('このPC', '（例）クラウド／このPC'):
                self.settings(value)
                self.assertEqual(memory_extension.backfill_note(self.vault, now=NOW), '')
            self.settings('クラウド')
            self.assertIn('--since-last-run', memory_extension.backfill_note(self.vault, now=NOW))

    def test_checked_again_only_after_two_hours(self):
        self.settings('クラウド')
        with self.pending('a'):
            self.assertNotEqual(memory_extension.backfill_note(self.vault, now=NOW), '')
            self.assertEqual(memory_extension.backfill_note(self.vault, now=NOW + 60), '')
            self.assertNotEqual(memory_extension.backfill_note(self.vault, now=NOW + memory_extension.BACKFILL_EVERY), '')

    def test_current_conversation_is_not_counted(self):
        self.settings('クラウド')
        with self.pending('now'):
            self.assertEqual(memory_extension.backfill_note(self.vault, 'now', now=NOW), '')


if __name__ == '__main__':
    unittest.main()
