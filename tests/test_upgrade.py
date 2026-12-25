"""古い版で作った記憶フォルダ（tests/fixtures/vaults/<版>/）を、今のコードで開いても壊れないことの点検（標準ライブラリだけ）。

- 各版の見本を一時フォルダへ写し、移行・セッション開始の文脈（hook.py session-start と memory_boot）・索引・検索・案件の検索・点検・追記・タスクの読み書きを順に行う。
- 見本に書いてあった行（空でない行）が、どのファイルからも減らないこと。形式の印が 1 になること。2回目の移行は何もしないこと。
- 新しい形式の記憶フォルダには書かない（読むだけ）。personal-work-agent だけの書き込みの道具（タスク・案件・学習記録・AI 利用の報告など）も、新しい形式では書かずに案内して止まる。
- ホーム・設定ファイルは一時フォルダ。実際の ~/.claude や設定には触れない。
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'vaults'
sys.path.insert(0, str(SCRIPTS))

import ai_usage  # noqa: E402
import checked_storage  # noqa: E402
import memory_append  # noqa: E402
import memory_boot  # noqa: E402
import memory_compile  # noqa: E402
import memory_recall  # noqa: E402
import migrate  # noqa: E402
import recall_project  # noqa: E402
import study_log  # noqa: E402
import task_memory  # noqa: E402
import upkeep_rules  # noqa: E402
import vault_check  # noqa: E402
import vault_format  # noqa: E402
import vault_tools  # noqa: E402
import work_config  # noqa: E402
import hook  # noqa: E402
import work_records  # noqa: E402


def fixture_names():
    return sorted(p.name for p in FIXTURES.iterdir() if p.is_dir())


def user_lines(vault):
    """{相対パス: 空でない行の一覧}（利用者の .md。.agent/ と archive/migrations/ は除く。引き上げた旧い台帳 .agent/backups/ledger/ は数える）。"""
    found = {}
    for path in sorted(Path(vault).rglob('*.md')):
        relative = path.relative_to(vault)
        if (relative.parts[0] == '.agent' and relative.parts[:3] != ('.agent', 'backups', 'ledger')) or relative.parts[:2] == ('archive', 'migrations'):
            continue
        found[relative.as_posix()] = [l.strip() for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
    return found


def moved_lines(lines):
    """設定ファイルの空でない行から、業務ルールへ移った旧い4つの節の中身（見出しは含まない）。"""
    import business_rules
    found, inside = [], False
    for line in lines:
        if line.startswith('## '):
            inside = any(line[3:].strip().startswith(old) for old, _ in business_rules.LEGACY_SECTIONS)
        elif inside and line != '---':
            found.append(line)
    return found


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.base = Path(self.folder.name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.vault = self.base / 'vault'
        self.config = self.base / 'config.json'
        env = {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'WORK_AGENT_CONFIG': str(self.config), 'WORK_AGENT_VAULT': str(self.vault),
               'WORK_AGENT_DEVICE': 'pc-test', 'CLAUDE_CONFIG_DIR': str(self.home / '.claude')}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop('WORK_AGENT_MEMORY_BOOT', None)
        self.config.write_text(json.dumps({'vault': str(self.vault)}), encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def copy_fixture(self, name):
        shutil.copytree(str(FIXTURES / name), str(self.vault))

    def append(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = memory_append.main(['--vault', str(self.vault)] + list(args))
        return code, json.loads(out.getvalue())

    def session_start(self):
        """Claude Code のセッション開始のフックと同じ入口（hook.main session-start）。additionalContext を返す。"""
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', io.StringIO(json.dumps({'hook_event_name': 'SessionStart'}))), contextlib.redirect_stdout(out):
            code = hook.main(['session-start', '--host', 'claude-code'])
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())['hookSpecificOutput']['additionalContext']

    def print_mode(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hook.main(['session-start', '--host', 'claude-code', '--print'])
        self.assertEqual(code, 0)
        return out.getvalue()

    def make_newer(self, name=None):
        self.copy_fixture(name or fixture_names()[-1])
        (self.vault / '.agent').mkdir(exist_ok=True)
        (self.vault / '.agent' / 'format.json').write_text(json.dumps({'format': vault_format.FORMAT + 5, 'written_by': 'future 9.0.0'}), encoding='utf-8')


class UpgradeFromOldVersions(Base):
    def test_fixtures_exist_for_three_or_more_versions(self):
        self.assertGreaterEqual(len(fixture_names()), 3)
        self.assertTrue({'0.16.1', '0.20.1', '0.22.0'} <= set(fixture_names()))

    def test_every_fixture_upgrades_without_losing_data(self):
        for name in fixture_names():
            with self.subTest(version=name):
                shutil.rmtree(str(self.vault), ignore_errors=True)
                self.copy_fixture(name)
                before = user_lines(self.vault)
                self.assertTrue(before)
                self.assertEqual(vault_format.status(self.vault), vault_format.LEGACY)

                first = migrate.run(self.vault)
                self.assertTrue(first['ok'], first)
                self.assertEqual(first['applied'], ['0001-format-marker', '0002-theme-keys', '0003-schedule-labels', '0005-business-rules', '0006-project-folders', '0007-entry-in-index'])
                self.assertEqual(vault_format.read_format(self.vault), 1)
                data = json.loads((self.vault / '.agent' / 'format.json').read_text(encoding='utf-8'))
                self.assertEqual(data['format'], 1)
                self.assertIn('0001-format-marker', (self.vault / '.agent' / 'migrations.log').read_text(encoding='utf-8'))
                second = migrate.run(self.vault)
                self.assertEqual(second['applied'], [])
                self.assertEqual(second['pending'], [])

                # セッション開始（フックの入口）と memory_boot。静かに終わり、読むだけの案内は出ない
                text = self.session_start()
                self.assertIn(str(self.vault), text)
                self.assertNotIn('読むだけ', text)
                self.assertIn(str(self.vault), memory_boot.combined(host='claude-code'))
                self.assertIn(str(self.vault), self.print_mode())

                result = memory_compile.compile_vault(self.vault)
                self.assertTrue(result.get('ok'), result)
                self.assertTrue(memory_recall.recall(self.vault, '週次の定例は火曜の午前'))
                report = vault_check.build(self.vault, vault_tools.today_local())
                self.assertTrue(report.get('ok', True))

                code, added = self.append('decision', '--field', '仕事', '--text', '移行後に足した決定（試験）')
                self.assertEqual(code, 0, added)
                code, added = self.append('log', '--text', '移行後の確認 — 試験', '--start', '10:00', '--end', '10:10', '--category', 'その他')
                self.assertEqual(code, 0, added)

                # タスク一覧の読み書き（見本の tasks.md は、その版の task_memory が書いたもの）
                tasks_path = self.vault / 'tasks.md'
                tasks = task_memory.read_tasks(tasks_path)
                self.assertEqual(len(tasks), 2)
                _, current = task_memory.snapshot(tasks_path)
                saved = task_memory.save_task(tasks_path, self.vault / '.agent' / 'backups' / 'tasks', dict(
                    version=current['version'], title='移行後に足したタスク（試験）', status='todo', priority='normal', due=None, project=None, source='試験'))
                self.assertIn('task', saved)
                self.assertEqual(len(task_memory.read_tasks(tasks_path)), 3)

                # 案件の検索（0.22.0 の見本だけ案件フォルダの構成）
                project = self.vault / 'work' / 'sample-project'
                if project.is_dir():
                    found = recall_project.recall(self.vault, 'work/sample-project', '締め処理')
                    self.assertTrue(found['lessons'])

                self.assertEqual(vault_format.read_format(self.vault), 1)
                after = user_lines(self.vault)
                # 0.51.0: 設定ファイルの旧い4つの節は業務ルールへ移った。例でない行は business-rules.md に残り、例の行（雛形の見本）だけが消える
                moved = moved_lines(before['settings.md'])
                carried = after['business-rules.md']
                for line in moved:
                    if '（例' not in line:
                        item = line.lstrip('-* ').strip()
                        self.assertTrue('- 引き継ぎ：' + item in carried or '- ' + item in carried, '業務ルールへ引き継がれていない: %s' % line)   # 雛形に同じ行があれば、重ねない
                for relative, lines in before.items():
                    if relative.startswith('ledger/') and relative not in after:   # 0.91.0: 台帳は .agent/backups/ledger/ へ移る
                        relative_after = '.agent/backups/' + relative
                    else:
                        relative_after = relative
                    self.assertIn(relative_after, after, relative)
                    remaining = list(after[relative_after])
                    for line in lines:
                        if relative == 'settings.md' and line in moved:
                            remaining = [r for r in remaining if r != line]
                            continue
                        if line not in remaining and line.startswith('|'):
                            # 設定の表は「キー」の列が足される。元の行が、足された行の前半として残っていればよい
                            head = line.rstrip('|').rstrip()
                            line = next((r for r in remaining if r.startswith(head)), line)
                        for rule in upkeep_rules.SETTINGS_RULES:   # 旧い欄の名前は、規則（upkeep_rules）のとおり新しい名前に直る。値は残る
                            if rule['kind'] == 'line-prefix' and line.startswith(rule['old']) and line not in remaining:
                                line = rule['new'] + line[len(rule['old']):]
                        self.assertIn(line, remaining, '%s の行が消えた: %s' % (relative, line))
                        remaining.remove(line)

    def test_migration_backups_do_not_lose_files(self):
        self.copy_fixture('0.22.0')
        before = sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob('*') if p.is_file())
        migrate.run(self.vault)
        after = {p.relative_to(self.vault).as_posix() for p in self.vault.rglob('*') if p.is_file()}
        for relative in before:
            self.assertIn(relative, after)

    def test_session_start_migrates_automatically_and_stays_quiet(self):
        self.copy_fixture(fixture_names()[0])
        text = self.session_start()
        self.assertEqual(vault_format.status(self.vault), vault_format.CURRENT)
        self.assertNotIn('migrate.py', text)

    def test_print_mode_does_not_write(self):
        self.copy_fixture(fixture_names()[0])
        self.print_mode()
        self.assertFalse((self.vault / '.agent').exists())

    def test_migration_failure_does_not_stop_boot(self):
        self.copy_fixture(fixture_names()[0])
        with mock.patch.object(migrate, 'run', side_effect=RuntimeError('壊れた')):
            text = self.session_start()
        self.assertIn(str(self.vault), text)


class NewerFormat(Base):
    def test_boot_says_read_only_and_migrate_does_nothing(self):
        self.make_newer()
        text = self.session_start()
        self.assertIn('読むだけ', text)
        self.assertIn('更新', text)
        self.assertIn('読むだけ', self.print_mode())
        report = migrate.run(self.vault)
        self.assertTrue(report['read_only'])
        self.assertEqual(vault_format.read_format(self.vault), vault_format.FORMAT + 5)

    def test_vendored_append_refuses(self):
        self.make_newer()
        before = user_lines(self.vault)
        code, report = self.append('decision', '--field', '仕事', '--text', '書かれてはいけない')
        self.assertEqual(code, 1)
        self.assertIn('更新', report['reason'])
        self.assertEqual(user_lines(self.vault), before)

    def test_task_save_refuses_with_friendly_error(self):
        self.make_newer()
        path = self.vault / 'tasks.md'
        original = path.read_bytes()
        _, current = task_memory.snapshot(path)
        with self.assertRaises(work_config.FriendlyError) as caught:
            task_memory.save_task(path, self.vault / '.agent' / 'backups' / 'tasks', dict(
                version=current['version'], title='書かれてはいけない', status='todo', priority='normal', due=None, project=None, source='試験'))
        self.assertIn('更新', str(caught.exception))
        self.assertIsInstance(caught.exception, ValueError)   # 既存の呼び出し側（画面・work_records）の失敗の報告に載る
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((self.vault / '.agent' / 'backups').exists())

    def test_checked_writes_refuse(self):
        self.make_newer()
        target = self.vault / 'work' / 'sample-project.md'
        target.parent.mkdir(parents=True, exist_ok=True)
        with self.assertRaises(vault_format.FormatTooNew):
            checked_storage.write_checked(target, b'x', None)
        self.assertFalse(target.exists())

    def test_project_issue_transition_refuses(self):
        self.make_newer('0.22.0')
        self.config.write_text(json.dumps({'vault': str(self.vault), 'paths': {'business_root': 'work/'}}), encoding='utf-8')
        note = self.vault / 'work' / 'sample-project' / 'Lessons' / 'closing.md'
        original = note.read_bytes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            recall_project.main(['--vault', str(self.vault), 'ask', '--project', 'work/sample-project', '--note', 'work/sample-project/Lessons/closing.md', '--id', 'Q1'])
        self.assertIn('更新', err.getvalue())
        self.assertEqual(note.read_bytes(), original)

    def test_work_records_apply_refuses(self):
        self.make_newer()
        change = {'vault': str(self.vault), 'kind': 'note', 'note': {}}
        with self.assertRaises(vault_format.FormatTooNew):
            work_records.apply(self.vault, change, work_records.fingerprint(change))

    def test_work_records_finish_refuses(self):
        self.make_newer()
        with self.assertRaises(vault_format.FormatTooNew):
            work_records.finish(self.vault, {})
        self.assertFalse((self.vault / '.agent' / 'batch').exists())

    def test_study_log_save_refuses(self):
        self.make_newer()
        record = self.vault / 'work' / 'exams' / 'records' / 'sample.json'
        with mock.patch.object(study_log, 'validate'), self.assertRaises(vault_format.FormatTooNew):
            study_log.save(record, {}, None)
        self.assertFalse(record.exists())

    def test_ai_usage_report_refuses_to_write_into_the_vault(self):
        self.make_newer()
        (self.vault / 'reports').mkdir()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = ai_usage.main(['--vault', str(self.vault), '--start', '2026-11-20'])
        self.assertEqual(code, 1)
        self.assertIn('更新', err.getvalue())
        self.assertEqual(list((self.vault / 'reports').iterdir()), [])

    def test_older_marker_or_missing_marker_does_not_block_writers(self):
        self.copy_fixture('0.22.0')
        path = self.vault / 'tasks.md'
        _, current = task_memory.snapshot(path)
        task_memory.save_task(path, self.vault / '.agent' / 'backups' / 'tasks', dict(
            version=current['version'], title='印が無くても書ける', status='todo', priority='normal', due=None, project=None, source='試験'))


if __name__ == '__main__':
    unittest.main()
