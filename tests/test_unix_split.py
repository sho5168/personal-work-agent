"""中を1つの仕事ずつに分けた境界の点検（0.24.0。標準ライブラリだけ）。

- 新しい module は、単独で読み込める（記憶フォルダが未設定でも）
- 新しい module は、互換の入口（agent_workflow・ai_usage・chat_memory）を読み込まない（循環しない）
- 互換の入口は、これまでと同じ名前・同じ呼び方・同じ出力を保つ（一時の記憶フォルダで、新しい入口と古い入口を突き合わせる）
"""
import ast
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import agent_workflow  # noqa: E402
import ai_usage  # noqa: E402
import ai_usage_chart  # noqa: E402
import ai_usage_count  # noqa: E402
import chat_events  # noqa: E402
import chat_memory  # noqa: E402
import chat_queue  # noqa: E402
import chat_review  # noqa: E402
import chat_weekly  # noqa: E402
import memory_quality  # noqa: E402
import work_checkpoint  # noqa: E402
import work_records  # noqa: E402

NEW_MODULES = ('memory_quality', 'work_records', 'work_checkpoint', 'ai_usage_count', 'ai_usage_chart',
               'chat_queue', 'chat_events', 'chat_review', 'chat_weekly')
ENTRY_MODULES = ('agent_workflow', 'ai_usage', 'chat_memory')


def imported_names(path):
    """ファイルが import しているモジュール名の集合（関数の中の import も含む）。"""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split('.')[0])
    return found


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.vault = self.base / 'vault'
        (self.vault / 'work' / '案件').mkdir(parents=True)
        (self.vault / 'work' / '案件' / 'メモ.md').write_text('# メモ\n\n週次定例の議題は予算の確認。\n', encoding='utf-8')
        self.env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', HOME=str(self.base), USERPROFILE=str(self.base),
                        WORK_AGENT_CONFIG=str(self.base / 'none.json'), WORK_AGENT_VAULT=str(self.vault),
                        CODEX_HOME=str(self.base / 'codex'))

        patcher = mock.patch.dict(os.environ, {'WORK_AGENT_VAULT': str(self.vault), 'WORK_AGENT_CONFIG': str(self.base / 'none.json'),
                                               'HOME': str(self.base), 'USERPROFILE': str(self.base)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_script(self, name, *args, stdin=None):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / name)] + [str(a) for a in args],
                              input=stdin, capture_output=True, text=True, encoding='utf-8', env=self.env, cwd=str(self.base), timeout=120)

    def ok(self, name, *args, **kwargs):
        done = self.run_script(name, *args, **kwargs)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout


class Boundaries(unittest.TestCase):
    def test_each_new_module_imports_alone_without_a_vault(self):
        env = dict(os.environ, PYTHONPATH=str(SCRIPTS), WORK_AGENT_CONFIG=str(SCRIPTS / 'none.json'), PYTHONUTF8='1')
        env.pop('WORK_AGENT_VAULT', None)
        for name in NEW_MODULES:
            with self.subTest(module=name):
                done = subprocess.run([sys.executable, '-B', '-c', 'import ' + name], env=env, capture_output=True, text=True,
                                      encoding='utf-8', cwd=str(ROOT), timeout=60)
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_new_modules_do_not_import_the_compatibility_entries(self):
        for name in NEW_MODULES:
            with self.subTest(module=name):
                found = imported_names(SCRIPTS / (name + '.py'))
                for entry in ENTRY_MODULES:
                    self.assertNotIn(entry, found)

    def test_inner_dependencies_run_one_way(self):
        # 数える側は描く側を知らない。描く側は入口の ai_usage を知らない。チャットの土台は上の段を知らない。
        self.assertNotIn('ai_usage_chart', imported_names(SCRIPTS / 'ai_usage_count.py'))
        self.assertNotIn('ai_usage', imported_names(SCRIPTS / 'ai_usage_chart.py'))
        for upper in ('chat_events', 'chat_review', 'chat_weekly'):
            self.assertNotIn(upper, imported_names(SCRIPTS / 'chat_queue.py'))
        for peer in ('chat_review', 'chat_weekly'):
            self.assertNotIn(peer, imported_names(SCRIPTS / 'chat_events.py'))
        self.assertNotIn('chat_weekly', imported_names(SCRIPTS / 'chat_review.py'))
        # 保存・検索・再開は互いを知らない
        for name, others in (('memory_quality', ('work_records', 'work_checkpoint')), ('work_checkpoint', ('work_records', 'memory_quality')),
                             ('work_records', ('work_checkpoint', 'memory_quality'))):
            for other in others:
                self.assertNotIn(other, imported_names(SCRIPTS / (name + '.py')))

    def test_compatibility_entries_keep_their_names(self):
        for name in ('digest', 'finish', 'inside', 'search_memory', 'checkpoint', 'resume'):
            self.assertTrue(callable(getattr(agent_workflow, name)), name)
        self.assertIs(agent_workflow.finish, work_records.finish)
        self.assertIs(agent_workflow.inside, work_records.inside)
        self.assertIs(agent_workflow.checkpoint, work_checkpoint.checkpoint)
        self.assertIs(agent_workflow.resume, work_checkpoint.resume)
        for name in ('collect', 'diary_lines', 'build_diary_blocks', 'counts', 'totals', 'parse_day', 'week_start', 'day_start',
                     'clock', 'duration_text'):
            self.assertIs(getattr(ai_usage, name), getattr(ai_usage_count, name), name)
        for name in ('build_svg', 'build_html', 'hour_range', 'day_segments', 'color_map', 'summary_text', 'md', 'esc', 'fit',
                     'CSS', '_lanes', '_arc_path'):
            self.assertIs(getattr(ai_usage, name), getattr(ai_usage_chart, name), name)
        for name in ('record', 'record_event', 'scan', 'hook'):
            self.assertIs(getattr(chat_memory, name), getattr(chat_events, name), name)
        for name in ('evidence', 'pending', 'review'):
            self.assertIs(getattr(chat_memory, name), getattr(chat_review, name), name)
        self.assertIs(chat_memory.weekly, chat_weekly.weekly)
        for name in ('turn_key', 'vault_of', 'queue', 'scope', 'read', 'EVENTS', 'ID'):
            self.assertIs(getattr(chat_memory, name), getattr(chat_queue, name), name)


class AgentWorkflowSplit(Base):
    def test_search_cli_is_the_same_in_both_entries(self):
        old = self.ok('agent_workflow.py', '--vault', self.vault, 'search', '予算')
        new = self.ok('memory_quality.py', '--vault', self.vault, 'search', '予算')
        self.assertEqual(old, new)
        found = json.loads(new)
        self.assertEqual(found['total'], 1)
        self.assertTrue(found['matches'][0]['path'].endswith('メモ.md'))
        self.assertEqual(found['scope'], str(self.vault / 'work'))

    def test_search_options_are_the_same(self):
        (self.vault / 'work' / '案件' / '古い.md').write_text('# 古い\n- 記憶状態: 廃止\n- 後継: なし\n予算\n', encoding='utf-8')
        for extra in (['--include-inactive'], ['--limit', '1'], ['--scope', 'work/案件']):
            with self.subTest(extra=extra):
                self.assertEqual(self.ok('agent_workflow.py', '--vault', self.vault, 'search', '予算', *extra),
                                 self.ok('memory_quality.py', '--vault', self.vault, 'search', '予算', *extra))
        self.assertEqual(json.loads(self.ok('memory_quality.py', '--vault', self.vault, 'search', '予算'))['total'], 1)
        self.assertEqual(json.loads(self.ok('memory_quality.py', '--vault', self.vault, 'search', '予算', '--include-inactive'))['total'], 2)

    def test_search_without_a_vault_stops_with_guidance(self):
        env = dict(self.env)
        env.pop('WORK_AGENT_VAULT')
        for name in ('agent_workflow.py', 'memory_quality.py'):
            with self.subTest(name=name):
                done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / name), 'search', 'x'], env=env,
                                      capture_output=True, text=True, encoding='utf-8', cwd=str(self.base), timeout=60)
                self.assertEqual(done.returncode, 2)
                self.assertIn('setup.py', done.stderr)
                self.assertNotIn('Traceback', done.stderr)

    def test_finish_cli_saves_the_note_through_the_compatibility_entry(self):
        request = self.base / 'request.json'
        request.write_text(json.dumps({'note': {'path': 'work/案件/新規.md', 'content': '# 新規\n\n本文\n', 'expected': None}}),
                           encoding='utf-8')
        result = json.loads(self.ok('agent_workflow.py', '--vault', self.vault, 'finish', request))
        self.assertTrue(result['complete'])
        self.assertIsNone(result['task_id'])
        self.assertEqual((self.vault / 'work' / '案件' / '新規.md').read_text(encoding='utf-8'), '# 新規\n\n本文\n')
        self.assertTrue(Path(result['journal']).is_file())
        # 同じ要求のやり直しは、同じ結果で通る
        self.assertEqual(json.loads(self.ok('agent_workflow.py', '--vault', self.vault, 'finish', request)), result)

    def test_work_records_finish_refuses_outside_the_vault(self):
        with self.assertRaises(ValueError):
            work_records.finish(self.vault, {'note': {'path': '../out.md', 'content': 'x', 'expected': None}})
        self.assertFalse((self.base / 'out.md').exists())

    def test_checkpoint_cli_is_the_same_in_both_entries(self):
        source, proof = self.base / 'in.txt', self.base / 'proof.txt'
        source.write_text('a', encoding='utf-8')
        proof.write_text('b', encoding='utf-8')
        data = self.base / 'data.json'
        data.write_text(json.dumps({'next_action': '続き', 'units': [
            {'id': 'u1', 'status': 'done', 'inputs': [str(source)], 'evidence': [str(proof)]},
            {'id': 'u2', 'status': 'pending', 'inputs': [str(source)]}]}), encoding='utf-8')
        old = self.ok('agent_workflow.py', 'checkpoint', self.base / 'old-state.json', '--save', data)
        new = self.ok('work_checkpoint.py', self.base / 'new-state.json', '--save', data)
        self.assertEqual(old, new)
        saved = json.loads(new)
        self.assertEqual(saved['pending'], ['u2'])
        self.assertEqual(saved['units'][0]['changed'], [])
        source.write_text('changed', encoding='utf-8')
        old = self.ok('agent_workflow.py', 'checkpoint', self.base / 'old-state.json')
        new = self.ok('work_checkpoint.py', self.base / 'new-state.json')
        self.assertEqual(old, new)
        resumed = json.loads(new)
        self.assertEqual(resumed['pending'], ['u1', 'u2'])
        self.assertEqual(resumed['units'][0]['changed'], [str(source.resolve())])

    def test_checkpoint_requires_evidence_for_done_units(self):
        source = self.base / 'in.txt'
        source.write_text('a', encoding='utf-8')
        with self.assertRaises(ValueError):
            work_checkpoint.checkpoint(self.base / 's.json', {'next_action': 'x', 'units': [
                {'id': 'u1', 'status': 'done', 'inputs': [str(source)]}]}, None)
        self.assertFalse((self.base / 's.json').exists())


class AiUsageSplit(Base):
    DIARY = ('# 2026-11-24\n\n## ログ\n'
             '- 09:00〜10:30（開発） ログイン修正 — バグ対応\n'
             '- 10:15〜11:00（調べもの） 競合調査 — 比較\n'
             '- 14:00 議事録を要約して\n'
             '- 15:00〜15:30（プライベート） ジム\n')

    def setUp(self):
        super().setUp()
        (self.vault / 'diary').mkdir()
        (self.vault / 'diary' / '2026-11-24.md').write_text(self.DIARY, encoding='utf-8')
        (self.vault / 'reports').mkdir()

    def test_count_cli_gives_plain_data(self):
        result = json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--start', '2026-11-23', '--json'))
        self.assertEqual(result['start'], '2026-11-23')
        self.assertEqual(result['end'], '2026-11-29')
        self.assertEqual(result['total_minutes'], 135)
        self.assertEqual(result['by_category'], {'開発': 90, '調べもの': 30, '文章・資料': 15})
        self.assertEqual(result['blocks'], 3)
        self.assertEqual(result['sources'], {'diary': 3})
        self.assertEqual(len(result['notes']), 1)
        self.assertNotIn('out', result)
        self.assertFalse(list((self.vault / 'reports').iterdir()))   # 数えるだけで、何も書かない

    def test_count_cli_text_and_week_option(self):
        text = self.ok('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26')
        self.assertIn('合計 2時間15分', text)
        self.assertEqual(json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26', '--json'))['start'], '2026-11-23')
        bad = self.run_script('ai_usage_count.py', '--vault', self.vault, '--week', '2026-11-26', '--start', '2026-11-23')
        self.assertEqual(bad.returncode, 2)
        bad = self.run_script('ai_usage_count.py', '--vault', self.vault, '--start', 'あした')
        self.assertEqual(bad.returncode, 2)

    def test_entry_cli_composes_count_and_chart_with_the_same_numbers(self):
        out = self.base / 'chart.html'
        entry = json.loads(self.ok('ai_usage.py', '--vault', self.vault, '--start', '2026-11-23', '--out', out, '--json'))
        count = json.loads(self.ok('ai_usage_count.py', '--vault', self.vault, '--start', '2026-11-23', '--json'))
        self.assertEqual(entry.pop('out'), str(out))
        self.assertEqual((entry.pop('contract'), count.pop('contract')), ('ai_usage/1', 'ai_usage_count/1'))
        self.assertEqual(entry, count)
        self.assertEqual(list(json.loads(out.with_suffix('.json').read_text(encoding='utf-8'))), list(entry) + ['out'])
        page = out.read_text(encoding='utf-8')
        self.assertTrue(page.startswith('<!DOCTYPE html>'))
        self.assertIn('AIを使った時間 11月23日〜11月29日', page)
        self.assertIn('<svg', page)
        self.assertNotIn('ログイン修正 — バグ対応', page)   # 会話の中身（行の後半）は入れない

    def test_entry_html_equals_chart_of_the_counted_blocks(self):
        start = date(2026, 11, 23)
        blocks, notes, _ = ai_usage_count.collect(start, vault=self.vault)
        out = self.base / 'x.html'
        ai_usage.run(start, out, vault=self.vault)
        self.assertEqual(out.read_text(encoding='utf-8'), ai_usage_chart.build_html(blocks, start, 7, notes))
        self.assertEqual(ai_usage.build_svg(blocks, start), ai_usage_chart.build_svg(blocks, start))

    def test_text_output_of_the_entry_keeps_its_shape(self):
        text = self.ok('ai_usage.py', '--vault', self.vault, '--start', '2026-11-23', '--out', self.base / 'y.html')
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith('合計 2時間15分（開発 1時間30分 / 調べもの 30分 / 文章・資料 15分）'))
        self.assertTrue(lines[1].startswith('書き出し先: '))
        self.assertTrue(lines[2].startswith('注記: '))


class ChatMemorySplit(Base):
    def setUp(self):
        super().setUp()
        self.codex = self.base / 'codex'
        self.codex.mkdir()
        self.work = self.base / 'repo'
        self.work.mkdir()
        self.config = self.codex / 'work-followup-memory.json'
        self.config.write_text(json.dumps({'projects': [str(self.work)]}), encoding='utf-8')
        self.now = int(time.time())
        history = sqlite3.connect(str(self.codex / 'thread_history_1.sqlite'))
        history.executescript('''
            CREATE TABLE thread_turns (thread_id TEXT, turn_id TEXT, status TEXT, completed_at INTEGER, root_turn_id TEXT,
                                       first_user_item_id TEXT, final_agent_item_id TEXT);
            CREATE TABLE thread_items (thread_id TEXT, item_id TEXT, item_json TEXT);''')
        history.execute("INSERT INTO thread_turns VALUES ('chat-1', 'turn-1', 'completed', ?, NULL, 'u1', 'a1')", (self.now - 3600,))
        history.execute("INSERT INTO thread_turns VALUES ('chat-2', 'turn-2', 'completed', ?, NULL, 'u2', 'a2')", (self.now - 1800,))
        history.executemany('INSERT INTO thread_items VALUES (?, ?, ?)', [
            ('chat-1', 'u1', json.dumps({'text': '予算の件を直して'})), ('chat-1', 'a1', json.dumps({'text': '直しました'})),
            ('chat-2', 'u2', json.dumps({'text': '別の作業'})), ('chat-2', 'a2', json.dumps({'text': 'これは対象外'}))])
        history.commit()
        history.close()
        state = sqlite3.connect(str(self.codex / 'state_5.sqlite'))
        state.execute('CREATE TABLE threads (id TEXT, cwd TEXT, source TEXT, thread_source TEXT)')
        state.execute("INSERT INTO threads VALUES ('chat-1', ?, 'cli', 'user')", (str(self.work),))
        state.execute("INSERT INTO threads VALUES ('chat-2', ?, 'cli', 'user')", (str(self.base / 'elsewhere'),))
        state.commit()
        state.close()

    def cli(self, *args):
        return json.loads(self.ok('chat_memory.py', '--config', self.config, *args))

    def test_scan_pending_evidence_review_weekly_flow(self):
        scanned = self.cli('scan', '--codex-home', self.codex)
        self.assertEqual((scanned['matched'], scanned['new'], scanned['duplicates']), (1, 1, 0))
        again = self.cli('scan', '--codex-home', self.codex)
        self.assertEqual((again['matched'], again['new'], again['duplicates']), (1, 0, 1))   # 重ねて読んでも二重にしない
        listing = self.cli('pending')
        self.assertEqual(listing['total_pending'], 1)
        self.assertEqual(listing['scan_cursor_status'], 'ok')
        item = listing['pending'][0]
        self.assertEqual((item['chat'], item['turn'], item['event']), ('chat-1', 'turn-1', 'History'))
        self.assertEqual(item['id'], chat_queue.turn_key('chat-1', 'turn-1'))
        evidence = self.cli('evidence', item['id'], '--codex-home', self.codex)
        self.assertEqual(evidence['user'], {'text': '予算の件を直して', 'truncated': False})
        self.assertEqual(evidence['assistant'], {'text': '直しました', 'truncated': False})
        self.assertEqual(evidence['status'], 'completed')
        weekly = self.cli('weekly', '--codex-home', self.codex, '--until', str(self.now))
        self.assertEqual(weekly['total'], 1)
        self.assertEqual(weekly['turns'][0]['user'], '予算の件を直して')
        self.assertIsNone(weekly['turns'][0]['review'])
        self.assertIsNone(weekly['next_offset'])
        reviewed = self.cli('review', item['id'], 'saved', '--improvement', 'none')
        self.assertEqual((reviewed['review'], reviewed['improvement']), ('saved', 'none'))
        self.assertEqual(self.cli('pending')['total_pending'], 0)
        self.assertEqual(self.cli('weekly', '--codex-home', self.codex, '--until', str(self.now))['turns'][0]['review'], 'saved')

    def test_modules_give_the_same_answers_as_the_entry(self):
        config = json.loads(self.config.read_text(encoding='utf-8'))
        self.assertEqual(chat_events.scan(config, self.codex)['matched'], 1)
        root = chat_queue.queue(config)
        self.assertEqual(root, self.vault / '.agent' / 'chat-changes')
        def plain(result):
            self.assertEqual(result.pop('contract'), 'chat_memory/1')   # 名札だけが加わる（docs/contracts.md）
            return result
        self.assertEqual(plain(self.cli('pending')), chat_review.pending(root, 60))
        self.assertEqual(plain(self.cli('weekly', '--codex-home', self.codex, '--until', str(self.now))),
                         chat_weekly.weekly(config, self.codex, self.now, 0, 30))

    def test_hook_never_stops_the_conversation(self):
        payload = {'hook_event_name': 'Stop', 'session_id': 'chat-9', 'turn_id': 'turn-9', 'cwd': str(self.work)}
        done = self.run_script('chat_memory.py', '--config', self.config, 'hook', stdin=json.dumps(payload))
        self.assertEqual((done.returncode, done.stdout.strip()), (0, '{}'))
        self.assertTrue((chat_queue.queue({'projects': [str(self.work)]}) / (chat_queue.turn_key('chat-9', 'turn-9') + '.json')).is_file())
        for broken in ('{not json', '', '[]'):
            done = self.run_script('chat_memory.py', '--config', self.config, 'hook', stdin=broken)
            self.assertEqual((done.returncode, done.stdout.strip()), (0, '{}'), broken)

    def test_review_refuses_a_different_disposition_later(self):
        self.cli('scan', '--codex-home', self.codex)
        key = self.cli('pending')['pending'][0]['id']
        self.cli('review', key, 'saved', '--improvement', 'none')
        bad = self.run_script('chat_memory.py', '--config', self.config, 'review', key, 'no-change', '--improvement', 'none')
        self.assertEqual(bad.returncode, 2)
        self.assertIn('エラー', bad.stderr)


if __name__ == '__main__':
    unittest.main()
