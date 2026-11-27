"""スクリプトが使う保管庫の中の置き場（work_config.rel）の点検（標準ライブラリだけ）。

新しい配置（work/・tasks.md・.agent/）が既定で、設定の paths が最優先、旧い配置（業務/・添付/）は
「旧いフォルダが既にあって新しいものがまだ無いとき」だけ使う。ホームの設定は触らず、一時の WORK_AGENT_CONFIG を使う。
"""
import json
import os
import re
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


class PathsBase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.vault = self.base / 'vault'
        self.vault.mkdir()
        self.config = self.base / 'config.json'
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
        self.config.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def touch(self, relative, text='x\n'):
        path = self.vault / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path


class NewDefaults(PathsBase):
    def test_defaults_live_under_the_new_layout(self):
        expected = {
            'business_root': 'work', 'task_list': 'tasks.md', 'activity_notes': 'work/活動報告',
            'exam_records': 'work/資格/学習データ', 'task_backups': '.agent/backups/tasks',
            'memory_backups': '.agent/backups/memory', 'memory_batch': '.agent/batch', 'memory_review': '.agent/review',
            'memory_search': '.agent/search', 'activity_data': '.agent/activity', 'calendar_events': '.agent/calendar.json',
            'chat_queue': '.agent/chat-queue',
        }
        self.assertEqual(sorted(expected), sorted(work_config.DEFAULT_PATHS))
        self.write_config({'vault': str(self.vault)})
        for key, value in expected.items():
            with self.subTest(key):
                self.assertEqual(work_config.rel(key), value)
                self.assertEqual(work_config.rel(key, self.vault), value)

    def test_no_vault_still_gives_new_defaults(self):
        for key, value in work_config.DEFAULT_PATHS.items():
            self.assertEqual(work_config.rel(key), value)

    def test_example_config_matches_defaults(self):
        example = json.loads((ROOT / 'examples' / 'config.example.json').read_text(encoding='utf-8'))
        self.assertEqual(example['paths'], work_config.DEFAULT_PATHS)

    def test_unknown_key_is_an_error(self):
        with self.assertRaises(KeyError):
            work_config.rel('nothing')

    def test_exam_records_helper_uses_the_vault(self):
        self.assertEqual(work_config.exam_records(self.vault), self.vault / 'work' / '資格' / '学習データ')

    def test_setup_does_not_create_old_folders(self):
        vault = self.base / 'fresh'
        setup_module.run(str(vault), 'claude-code', assume_yes=True, out=lambda _t: None)
        names = {p.name for p in vault.iterdir()}
        self.assertNotIn('業務', names)
        self.assertNotIn('添付', names)
        self.assertNotIn('.agent', names)  # 裏方のフォルダは、道具が使うときに作る

    def test_scripts_do_not_hardcode_old_folders(self):
        pattern = re.compile(r'添付|業務/')
        for path in sorted(SCRIPTS.glob('*.py')):
            if path.name == 'work_config.py':
                continue
            with self.subTest(path.name):
                self.assertIsNone(pattern.search(path.read_text(encoding='utf-8')))

    def test_vault_settings_name_the_task_file_and_work_folder(self):
        self.touch('設定.md', '''# 設定

## 起点ファイルの実名

| 役割 | 実名 |
|---|---|
| タスク管理ファイル | Tasks/やること.md |

## テーマ別フォルダの構成

| 内容 | 置く先 |
|---|---|
| 仕事・案件 | Work/ |
''')
        self.write_config({'vault': str(self.vault)})
        self.assertEqual(work_config.rel('task_list'), 'Tasks/やること.md')
        self.assertEqual(work_config.rel('business_root'), 'Work')
        self.assertEqual(work_config.rel('activity_notes'), 'Work/活動報告')
        self.assertEqual(work_config.rel('exam_records'), 'Work/資格/学習データ')
        self.assertEqual(work_config.rel('memory_review'), '.agent/review')


class LegacyFallback(PathsBase):
    def setUp(self):
        super().setUp()
        self.write_config({'vault': str(self.vault)})

    def test_old_layout_is_used_when_it_exists_and_the_new_one_does_not(self):
        self.touch('業務/タスク管理/タスク一覧.md')
        self.touch('業務/活動報告/共通/履歴/2026-10-01_Codex活動時間.md')
        self.touch('添付/記憶整理/状態.json', '{}')
        self.touch('添付/タスク管理/バックアップ/a.md')
        self.assertEqual(work_config.rel('task_list'), '業務/タスク管理/タスク一覧.md')
        self.assertEqual(work_config.rel('business_root'), '業務')
        self.assertEqual(work_config.rel('activity_notes'), '業務/活動報告/共通/履歴')
        self.assertEqual(work_config.rel('memory_review'), '添付/記憶整理')
        self.assertEqual(work_config.rel('task_backups'), '添付/タスク管理/バックアップ')
        # 旧いものが無い種類は新しい既定のまま（キーごとに判断する）
        self.assertEqual(work_config.rel('memory_search'), '.agent/search')
        self.assertEqual(work_config.rel('calendar_events'), '.agent/calendar.json')

    def test_new_layout_wins_when_it_is_in_use(self):
        self.touch('業務/タスク管理/タスク一覧.md')
        self.touch('tasks.md')
        self.touch('添付/記憶整理/状態.json', '{}')
        self.touch('.agent/review/状態.json', '{}')
        self.assertEqual(work_config.rel('task_list'), 'tasks.md')
        self.assertEqual(work_config.rel('memory_review'), '.agent/review')

    def test_a_template_only_work_folder_does_not_hide_the_old_one(self):
        self.touch('業務/案件/メモ.md')
        self.touch('work/README.md')  # 初回設定の雛形だけ
        self.assertEqual(work_config.rel('business_root'), '業務')
        self.touch('work/学び.md')
        self.assertEqual(work_config.rel('business_root'), 'work')

    def test_explicit_vault_argument_is_used(self):
        other = self.base / 'other'
        (other / '添付' / '記憶整理').mkdir(parents=True)
        (other / '添付' / '記憶整理' / 'x.json').write_text('{}', encoding='utf-8')
        self.assertEqual(work_config.rel('memory_review', other), '添付/記憶整理')
        self.assertEqual(work_config.rel('memory_review', self.vault), '.agent/review')

    def test_unset_vault_object_gives_new_defaults(self):
        self.assertEqual(work_config.rel('task_list', work_config.UnsetPath()), 'tasks.md')


class ConfigOverride(PathsBase):
    def test_explicit_paths_win_over_everything(self):
        self.touch('業務/タスク管理/タスク一覧.md')
        self.touch('tasks.md')
        self.write_config({'vault': str(self.vault), 'paths': {'task_list': 'マイタスク.md', 'memory_review': 'ops/review',
                                                               'business_root': '  '}})
        self.assertEqual(work_config.rel('task_list'), 'マイタスク.md')
        self.assertEqual(work_config.rel('memory_review'), 'ops/review')
        self.assertEqual(work_config.rel('business_root'), '業務')  # 空白だけの値は書いていないのと同じ（旧い配置が残っている）

    def test_explicit_business_root_moves_the_derived_defaults(self):
        self.write_config({'vault': str(self.vault), 'paths': {'business_root': 'Job'}})
        self.assertEqual(work_config.rel('activity_notes'), 'Job/活動報告')
        self.assertEqual(work_config.rel('exam_records'), 'Job/資格/学習データ')


class ScriptsFollowTheLayout(PathsBase):
    def run_script(self, name, args):
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', WORK_AGENT_CONFIG=str(self.config))
        env.pop('WORK_AGENT_VAULT', None)
        return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / name)] + list(args), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)

    def test_search_defaults_to_the_work_folder(self):
        self.write_config({'vault': str(self.vault)})
        self.touch('work/案件/メモ.md', '# メモ\n\n週次定例の議題は予算の確認。\n')
        done = self.run_script('agent_workflow.py', ['--vault', str(self.vault), 'search', '予算'])
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        self.assertIn('メモ.md', done.stdout.decode('utf-8'))

    def test_chat_queue_follows_the_layout(self):
        import chat_memory
        self.write_config({'vault': str(self.vault)})
        self.assertEqual(chat_memory.queue({'vault': str(self.vault)}), self.vault / '.agent' / 'chat-queue')
        self.touch('添付/記憶管理/チャット差分/a.json', '{}')
        self.assertEqual(chat_memory.queue({'vault': str(self.vault)}), self.vault / '添付' / '記憶管理' / 'チャット差分')


if __name__ == '__main__':
    unittest.main()
