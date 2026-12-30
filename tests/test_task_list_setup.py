"""タスク一覧（tasks.md）を、初回設定と更新のあとの自動の直しが「無いときだけ」作ること、task_board.py が無い一覧を0件として読むこと（標準ライブラリだけ）。

仮の HOME・設定・記憶フォルダだけを使い、本物の ~/.work-agent・~/.claude には触れない。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
SAMPLE = ROOT / 'examples' / 'sample-vault'
sys.path.insert(0, str(SCRIPTS))

import migrate  # noqa: E402
import setup  # noqa: E402
import task_memory  # noqa: E402
import upkeep  # noqa: E402
import upkeep_rules  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.base), True)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.vault = self.base / 'vault'
        self.config = self.base / 'config.json'
        env = {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config), 'WORK_AGENT_VAULT': str(self.vault),
               'WORK_AGENT_DEVICE': 'pc-test', 'CLAUDE_CONFIG_DIR': str(self.home / '.claude'), 'PYTHONUTF8': '1'}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ('WORK_AGENT_MEMORY_BOOT', 'WORK_AGENT_HOST'):
            os.environ.pop(name, None)

    def run_setup(self, *extra):
        lines = []
        setup.run(str(self.vault), 'claude-code', assume_yes=True, out=lines.append, **dict(extra))
        return lines

    def board(self, *args, source=None):
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'task_board.py'), '--source', str(source or self.vault / 'tasks.md')] + list(args),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ))
        return done.returncode, done.stdout.decode('utf-8'), done.stderr.decode('utf-8')


class EmptyText(unittest.TestCase):
    def test_empty_text_is_valid_and_has_no_tasks(self):
        text = task_memory.EMPTY_TEXT
        self.assertTrue(text.startswith(task_memory.MARKER + '\n'))
        self.assertEqual(task_memory.parse_tasks(text), [])
        self.assertNotIn('\r', text)
        self.assertTrue(text.endswith('\n'))


class ConnectorSetupTemplate(unittest.TestCase):
    def test_template_matches_the_list_setup_creates(self):
        # コネクタ経由の初回設定は Python を通らないので、templates/tasks.md を写して作る
        self.assertEqual((ROOT / 'templates' / 'tasks.md').read_text(encoding='utf-8'), task_memory.EMPTY_TEXT)
        self.assertIn('templates/tasks.md', (ROOT / 'skills' / 'setup' / 'SKILL.md').read_text(encoding='utf-8'))


class FirstSetup(Base):
    def test_new_vault_gets_an_empty_task_list(self):
        lines = self.run_setup()
        path = self.vault / 'tasks.md'
        self.assertEqual(path.read_bytes(), task_memory.EMPTY_TEXT.encode('utf-8'))
        self.assertIn('作成: tasks.md', lines)

    def test_dry_run_lists_it_and_writes_nothing(self):
        self.vault.mkdir()
        (self.vault / 'notes.md').write_text('x\n', encoding='utf-8')   # 既存の記憶フォルダ扱い
        lines = []
        setup.run(str(self.vault), 'claude-code', assume_yes=True, out=lines.append, dry_run=True)
        self.assertIn('作る予定: tasks.md', lines)
        self.assertFalse((self.vault / 'tasks.md').exists())

    def test_existing_task_list_is_never_overwritten(self):
        shutil.copytree(str(SAMPLE), str(self.vault))
        before = (self.vault / 'tasks.md').read_bytes()
        lines = self.run_setup()
        self.assertEqual((self.vault / 'tasks.md').read_bytes(), before)
        self.assertIn('既にあるので残しました: tasks.md', lines)

    def test_custom_name_from_settings_is_used(self):
        shutil.copytree(str(SAMPLE), str(self.vault))
        (self.vault / 'tasks.md').unlink()
        settings = self.vault / 'settings.md'
        settings.write_text(settings.read_text(encoding='utf-8').replace('| タスク管理ファイル | tasks.md |', '| タスク管理ファイル | my-tasks.md |'), encoding='utf-8')
        self.run_setup()
        self.assertTrue((self.vault / 'my-tasks.md').is_file())
        self.assertFalse((self.vault / 'tasks.md').exists())

    def test_created_list_is_readable_and_savable_by_the_tool(self):
        self.run_setup()
        code, out, _ = self.board('--list')
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data['tasks'], [])


class Upkeep(Base):
    def setUp(self):
        super().setUp()
        shutil.copytree(str(SAMPLE), str(self.vault))
        self.config.write_text(json.dumps({'vault': str(self.vault)}), encoding='utf-8')
        self.assertTrue(migrate.run(self.vault)['ok'])

    def test_rule_is_registered_for_this_plugin_only(self):
        self.assertIn('task-list-created', upkeep_rules.rule_ids())
        self.assertEqual(len(upkeep_rules.for_plugin(upkeep_rules.VAULT_FILE_RULES, 'one-memory')), 0)
        self.assertEqual(len(upkeep_rules.for_plugin(upkeep_rules.VAULT_FILE_RULES, 'personal-work-agent')), 2)

    def test_missing_list_is_created_once_with_a_log(self):
        (self.vault / 'tasks.md').unlink()
        report = upkeep.run(self.vault)
        self.assertIn('0004-starter-files', report['vault_steps']['applied'])
        self.assertEqual((self.vault / 'tasks.md').read_bytes(), task_memory.EMPTY_TEXT.encode('utf-8'))
        self.assertIn('0004-starter-files', (self.vault / '.agent' / 'migrations.log').read_text(encoding='utf-8'))
        again = upkeep.run(self.vault)
        self.assertNotIn('0004-starter-files', again['vault_steps']['applied'])

    def test_dry_run_writes_nothing(self):
        (self.vault / 'tasks.md').unlink()
        report = upkeep.run(self.vault, dry_run=True)
        self.assertIn('0004-starter-files', report['vault_steps']['pending'])
        self.assertFalse((self.vault / 'tasks.md').exists())

    def test_existing_list_is_not_touched(self):
        path = self.vault / 'tasks.md'
        path.write_bytes('利用者が書いた中身\r\n'.encode('utf-8'))
        before = path.read_bytes()
        report = upkeep.run(self.vault)
        self.assertNotIn('0004-starter-files', report['vault_steps']['applied'])
        self.assertEqual(path.read_bytes(), before)

    def test_custom_task_list_location_in_config_is_respected(self):
        (self.vault / 'tasks.md').unlink()
        self.config.write_text(json.dumps({'vault': str(self.vault), 'paths': {'task_list': 'work/todo.md'}}), encoding='utf-8')
        upkeep.run(self.vault)
        self.assertFalse((self.vault / 'tasks.md').exists())


class TaskBoardWithoutList(Base):
    def setUp(self):
        super().setUp()
        self.vault.mkdir()
        self.missing = self.vault / 'tasks.md'

    def test_read_paths_return_zero_tasks_and_create_nothing(self):
        for args in (['--list'], ['--query', '資料'], ['--status', 'todo'], ['--due', 'today']):
            code, out, err = self.board(*args)
            self.assertEqual(code, 0, (args, err))
            data = json.loads(out)
            self.assertEqual(data['contract'], 'task_board/1')
            self.assertNotIn('Traceback', err)
            self.assertEqual(data.get('tasks', []), [])
        self.assertEqual(json.loads(self.board('--due', 'today')[1])['overdue'], [])
        self.assertFalse(self.missing.exists())

    def write_edit(self, **edit):
        path = self.base / 'edit.json'
        path.write_text(json.dumps(edit), encoding='utf-8')
        return str(path)

    def test_save_new_task_creates_the_list_then_saves(self):
        version = json.loads(self.board('--list')[1])['version']
        edit = self.write_edit(id=None, title='最初のタスク', status='todo', priority='normal', due=None, project=None, version=version)
        code, out, err = self.board('--save', edit)
        self.assertEqual(code, 0, err)
        self.assertTrue(json.loads(out)['written'])
        self.assertTrue(self.missing.read_text(encoding='utf-8').startswith(task_memory.MARKER))
        self.assertEqual([t['title'] for t in json.loads(self.board('--list')[1])['tasks']], ['最初のタスク'])

    def test_save_existing_id_without_list_is_a_one_line_error(self):
        edit = self.write_edit(id='TASK-1', title='x', status='todo', priority='normal', due=None, project=None, version='v')
        code, out, err = self.board('--save', edit)
        self.assertEqual(code, 1)
        self.assertNotIn('Traceback', err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertFalse(self.missing.exists())

    def test_sample_vault_list_is_readable(self):
        code, out, err = self.board('--list', source=SAMPLE / 'tasks.md')
        self.assertEqual(code, 0, err)
        tasks = json.loads(out)['tasks']
        self.assertEqual(len(tasks), 4)
        self.assertEqual([t['status'] for t in tasks], ['todo', 'todo', 'doing', 'done'])


if __name__ == '__main__':
    unittest.main()
