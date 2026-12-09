"""外した古い入口（0.27.0。docs/compat.md の「外した入口」）の確認（標準ライブラリだけ）。

- 外したスクリプトが、リポジトリに無い
- リポジトリの中（変更履歴・docs/compat.md・この試験以外）が、外した名前を参照していない
- 移した先は動く（旧い入口の代わりに案内している先が、実在する）
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REMOVED = ('agent_workflow', 'agent_config', 'chat_memory', 'chat_events', 'chat_queue', 'chat_review', 'chat_weekly', 'chat_record',
           'chat-changes', 'work-followup-memory', 'news_freshness', 'work_memory_boot')
# test_stage_c.py は、0.25.0 の定義ファイル（古い名前を呼んでいた）をそのまま埋め込んだ更新の試験（歴史の見本）
ALLOWED = {'CHANGELOG.md', 'docs/compat.md', 'tests/test_removed_entries.py', 'tests/test_stage_c.py', 'tests/test_repo.py'}
SKIP_DIRS = {'.git', '__pycache__'}


def tracked_and_new_files():
    done = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=str(ROOT),
                          capture_output=True, text=True, encoding='utf-8')
    if done.returncode == 0 and done.stdout.strip():
        return [ROOT / line for line in done.stdout.splitlines() if (ROOT / line).is_file()]
    return [p for p in ROOT.rglob('*') if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS)]


class RemovedEntries(unittest.TestCase):
    def test_scripts_are_gone(self):
        for name in ('agent_workflow.py', 'agent_config.py', 'work_memory_boot.py', 'chat_memory.py', 'chat_events.py', 'chat_queue.py',
                     'chat_review.py', 'chat_weekly.py', 'news_freshness.py'):
            self.assertFalse((ROOT / 'scripts' / name).exists(), name)

    def test_no_file_refers_to_the_removed_names(self):
        for path in tracked_and_new_files():
            relative = path.relative_to(ROOT).as_posix()
            if relative in ALLOWED or relative.startswith('export/'):  # export/ は子の持ち物。子のテストが見る
                continue
            try:
                text = path.read_text(encoding='utf-8')
            except (UnicodeDecodeError, OSError):
                continue
            for name in REMOVED:
                self.assertFalse(name in text, '%s が外した入口 %s を参照している（docs/compat.md の「外した入口」の代わりを使う）' % (relative, name))

    def test_replacements_exist(self):
        for name in ('memory_quality.py', 'work_records.py', 'work_checkpoint.py', 'agent_paths.py', 'agent_services.py', 'hook.py'):
            self.assertTrue((ROOT / 'scripts' / name).is_file(), name)

    def test_compat_lists_the_removed_entries_with_the_version(self):
        text = (ROOT / 'docs' / 'compat.md').read_text(encoding='utf-8')
        self.assertIn('## 外した入口', text)
        for name in ('agent_workflow.py', 'agent_config.py', 'chat_memory.py hook', 'work_memory_boot.py'):
            self.assertIn(name, text)
        self.assertIn('0.27.0', text.split('## 外した入口', 1)[1])


if __name__ == '__main__':
    unittest.main()
