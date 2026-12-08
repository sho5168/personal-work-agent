"""スクリプトが使う記憶フォルダの中の置き場（agent_paths.rel）の点検（標準ライブラリだけ）。

新しい配置（work/・tasks.md・.agent/）が既定で、設定の paths が最優先。ホームの設定は触らず、一時の WORK_AGENT_CONFIG を使う。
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

import agent_paths  # noqa: E402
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
            'business_root': 'work', 'task_list': 'tasks.md',
            'exam_records': 'work/exams/records', 'task_backups': '.agent/backups/tasks',
            'memory_backups': '.agent/backups/memory', 'memory_batch': '.agent/batch', 'memory_review': '.agent/review',
            'memory_search': '.agent/search', 'calendar_events': '.agent/calendar.json',
        }
        self.assertEqual(sorted(expected), sorted(agent_paths.DEFAULT_PATHS))
        self.write_config({'vault': str(self.vault)})
        for key, value in expected.items():
            with self.subTest(key):
                self.assertEqual(agent_paths.rel(key), value)
                self.assertEqual(agent_paths.rel(key, self.vault), value)

    def test_no_vault_still_gives_new_defaults(self):
        for key, value in agent_paths.DEFAULT_PATHS.items():
            self.assertEqual(agent_paths.rel(key), value)

    def test_example_config_leaves_paths_empty(self):
        # paths を埋めると、settings.md の実名（タスクファイル名・仕事のフォルダ）より優先されて黙って無視される
        example = json.loads((ROOT / 'examples' / 'config.example.json').read_text(encoding='utf-8'))
        self.assertEqual(example['paths'], {})

    def test_config_made_by_setup_does_not_override_settings_names(self):
        vault = self.base / 'named'
        vault.mkdir()
        (vault / '設定.md').write_text('# 設定\n\n## 起点ファイルの実名\n\n| 役割 | 実名 |\n|---|---|\n| タスク管理ファイル | Tasks/やること.md |\n', encoding='utf-8')
        setup_module.write_config(self.config, vault, 'claude-code', assume_yes=True)
        saved = json.loads(self.config.read_text(encoding='utf-8'))
        self.assertEqual(saved['paths'], {})
        self.assertEqual(agent_paths.rel('task_list', vault), 'Tasks/やること.md')

    def _named_vault(self):
        vault = self.base / 'named2'
        vault.mkdir()
        (vault / '設定.md').write_text('# 設定\n\n## 起点ファイルの実名\n\n| 役割 | 実名 |\n|---|---|\n| タスク管理ファイル | Tasks/やること.md |\n', encoding='utf-8')
        return vault

    def test_old_config_with_default_paths_does_not_override_settings_names(self):
        vault = self._named_vault()
        self.write_config({'paths': dict(agent_paths.DEFAULT_PATHS)})
        self.assertEqual(agent_paths.rel('task_list', vault), 'Tasks/やること.md')
        # 設定ファイルに実名が無ければ、同じ既定値に戻る
        self.assertEqual(agent_paths.rel('task_list', self.vault), agent_paths.DEFAULT_PATHS['task_list'])

    def test_explicit_non_default_path_still_wins(self):
        vault = self._named_vault()
        self.write_config({'paths': {**agent_paths.DEFAULT_PATHS, 'task_list': 'my/tasks.md'}})
        self.assertEqual(agent_paths.rel('task_list', vault), 'my/tasks.md')

    def test_unknown_key_is_an_error(self):
        with self.assertRaises(KeyError):
            agent_paths.rel('nothing')

    def test_exam_records_helper_uses_the_vault(self):
        self.assertEqual(agent_paths.exam_records(self.vault), self.vault / 'work' / 'exams' / 'records')

    def test_exam_records_falls_back_to_the_old_japanese_folder(self):
        (self.vault / 'work' / '資格' / '学習データ').mkdir(parents=True)
        self.assertEqual(agent_paths.rel('exam_records', self.vault), 'work/資格/学習データ')
        (self.vault / 'work' / 'exams' / 'records').mkdir(parents=True)
        self.assertEqual(agent_paths.rel('exam_records', self.vault), 'work/exams/records')

    def test_setup_does_not_create_old_folders(self):
        vault = self.base / 'fresh'
        setup_module.run(str(vault), 'claude-code', assume_yes=True, out=lambda _t: None)
        names = {p.name for p in vault.iterdir()}
        self.assertNotIn('業務', names)
        self.assertNotIn('添付', names)
        self.assertIn('.agent', names)  # 初回設定の直後に boot.md（スマホ・claude.ai の入口）を作る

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
        self.assertEqual(agent_paths.rel('task_list'), 'Tasks/やること.md')
        self.assertEqual(agent_paths.rel('business_root'), 'Work')
        self.assertEqual(agent_paths.rel('exam_records'), 'Work/exams/records')
        self.assertEqual(agent_paths.rel('memory_review'), '.agent/review')


class DefaultNames(PathsBase):
    def test_template_table_picks_work_not_profile(self):
        # 雛形の表は「仕事の進め方・好み・関わる人 | profile/」が「仕事・案件 | work/」より先にある
        template = Path(__file__).resolve().parent.parent / 'templates' / 'settings.md'
        (self.vault / 'settings.md').write_text(template.read_text(encoding='utf-8'), encoding='utf-8')
        self.write_config({'vault': str(self.vault)})
        self.assertEqual(agent_paths.rel('business_root'), 'work')

    def test_new_default_names_are_used_even_if_old_folders_exist(self):
        self.write_config({'vault': str(self.vault)})
        self.touch('業務/タスク管理/タスク一覧.md')
        self.touch('添付/記憶整理/状態.json', '{}')
        self.assertEqual(agent_paths.rel('task_list'), 'tasks.md')
        self.assertEqual(agent_paths.rel('business_root'), 'work')
        self.assertEqual(agent_paths.rel('memory_review'), '.agent/review')

    def test_unset_vault_object_gives_new_defaults(self):
        self.assertEqual(agent_paths.rel('task_list', agent_paths.UnsetPath()), 'tasks.md')


class ConfigOverride(PathsBase):
    def test_explicit_paths_win_over_everything(self):
        self.touch('tasks.md')
        self.write_config({'vault': str(self.vault), 'paths': {'task_list': 'マイタスク.md', 'memory_review': 'ops/review',
                                                               'business_root': '  '}})
        self.assertEqual(agent_paths.rel('task_list'), 'マイタスク.md')
        self.assertEqual(agent_paths.rel('memory_review'), 'ops/review')
        self.assertEqual(agent_paths.rel('business_root'), 'work')  # 空白だけの値は書いていないのと同じ

    def test_explicit_business_root_moves_the_derived_defaults(self):
        self.write_config({'vault': str(self.vault), 'paths': {'business_root': 'Job'}})
        self.assertEqual(agent_paths.rel('exam_records'), 'Job/exams/records')


class BusinessRootByKey(PathsBase):
    def settings(self, rows, header='| 内容 | 置く先 | キー |\n|---|---|---|'):
        (self.vault / 'settings.md').write_text('# 設定\n\n## テーマ別フォルダの構成\n\n%s\n%s\n' % (header, rows), encoding='utf-8')
        self.write_config({'vault': str(self.vault)})

    def test_three_column_table_with_custom_labels_picks_by_key(self):
        # ラベルを自由に変えても、キー business の行を業務フォルダにする（「人」を含むラベルが先にあっても取り違えない）
        self.settings('| 取引先と人 | Clients/ | profile |\n| 顧客まわり | Ops/ | business |\n| 読みもの | Reads/ | research |')
        self.assertEqual(agent_paths.rel('business_root'), 'Ops')
        self.assertEqual(agent_paths.rel('exam_records'), 'Ops/exams/records')

    def test_two_column_legacy_table_still_uses_labels(self):
        self.settings('| 仕事の進め方・好み・関わる人 | profile/ |\n| 仕事・案件 | Cases/ |', header='| 内容 | 置く先 |\n|---|---|')
        self.assertEqual(agent_paths.rel('business_root'), 'Cases')

    def test_three_column_table_without_business_key_falls_back_to_labels(self):
        self.settings('| 仕事の進め方 | profile/ | profile |\n| 案件 | Jobs/ | |')
        self.assertEqual(agent_paths.rel('business_root'), 'Jobs')

    def test_template_with_keys_picks_work(self):
        template = Path(__file__).resolve().parent.parent / 'templates' / 'settings.md'
        (self.vault / 'settings.md').write_text(template.read_text(encoding='utf-8'), encoding='utf-8')
        self.write_config({'vault': str(self.vault)})
        self.assertIn('business', template.read_text(encoding='utf-8'))
        self.assertEqual(agent_paths.rel('business_root'), 'work')

    def test_explicit_paths_still_win_over_the_key(self):
        self.settings('| 顧客まわり | Ops/ | business |')
        self.write_config({'vault': str(self.vault), 'paths': {'business_root': 'Mine'}})
        self.assertEqual(agent_paths.rel('business_root'), 'Mine')


class OldImportName(unittest.TestCase):
    def test_agent_config_reexports_the_same_objects(self):
        import agent_config
        import agent_services
        for module in (agent_paths, agent_services):
            for name in dir(module):
                if name.startswith('__') or name in ('os', 're', 'Path', 'vault_names', 'work_config', 'FriendlyError', 'VaultNotConfigured'):
                    continue
                if name.startswith('_') and name not in ('_vault_or_none', '_service_name'):
                    continue
                self.assertTrue(hasattr(agent_config, name), name)
                self.assertIs(getattr(agent_config, name), getattr(module, name), name)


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


if __name__ == '__main__':
    unittest.main()
