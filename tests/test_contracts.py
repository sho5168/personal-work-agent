"""道具の JSON の名札（contract）の点検（標準ライブラリだけ）。

- 各道具を、一時の記憶フォルダ・仮のホームで実際に動かし、出力の JSON に `contract` があり、docs/contracts.md の表と同じことを確かめる。
- 文書の表を読んで照合するので、文書とコードがずれると落ちる（表にある名札はコードにあり、コードにある名札は表にある）。
- 表の「主なキー」（全角のかっこの前まで）に書いたキーが、実際の出力に入っていること。
- 実際の ~/.claude・設定ファイルには触れない。
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
DOC = ROOT / 'docs' / 'contracts.md'

TASKS = '''<!-- task-memory:v1 -->
# タスク一覧

- [ ] 期限切れの確認 ^TASK-1
  - 状態: 未着手
  - 優先度: 高
  - 期限: 2020-01-01
  - 案件: 未設定
  - 確認日: 2020-01-01
  - 根拠: 試験
'''
DIARY = '# 2026-11-24\n\n## ログ\n- 09:00〜10:30（開発） ログイン修正 — バグ対応\n- 10:00 [訂正] 口調 — 直し\n'
NOTE = '# 案件メモ\n- 記憶状態: 現行\n- 適用条件: 月末の締め\n\n## 内容\n締め処理は前日までに承認を取る。\n- 確認事項[Q1] 未質問 承認者が二通りある\n'


def doc_rows():
    """文書の表を読む。{契約名: {'tool': スクリプト名, 'keys': [キー…], 'text': 行の全文}}。"""
    rows = {}
    for line in DOC.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 5 or not re.fullmatch(r'`scripts/\w+\.py`', cells[0]):
            continue
        name = cells[1].strip('`')
        rows[name] = {'tool': cells[0].strip('`').split('/')[1], 'keys': re.findall(r'`([^`]+)`', cells[3].split('（')[0]), 'text': line}
    return rows


def code_contracts():
    found = {}
    for path in sorted(SCRIPTS.glob('*.py')):
        for match in re.finditer(r'^CONTRACT = [\'"]([^\'"]+)[\'"]', path.read_text(encoding='utf-8'), re.M):
            found[match.group(1)] = path.name
    return found


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name).resolve()
        self.home = self.base / 'home'
        self.home.mkdir()
        self.vault = self.base / 'vault'
        (self.vault / 'work' / 'alpha' / 'Lessons').mkdir(parents=True)
        (self.vault / 'work' / 'alpha' / 'Lessons' / '締め処理.md').write_text(NOTE, encoding='utf-8')
        (self.vault / 'work' / '案件').mkdir()
        (self.vault / 'work' / '案件' / 'メモ.md').write_text('# メモ\n\n週次定例の議題は予算の確認。\n', encoding='utf-8')
        (self.vault / 'diary').mkdir()
        (self.vault / 'diary' / '2026-11-24.md').write_text(DIARY, encoding='utf-8')
        (self.vault / 'reports').mkdir()
        self.tasks = self.base / 'tasks.md'
        self.tasks.write_text(TASKS, encoding='utf-8')
        self.env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', HOME=str(self.home), USERPROFILE=str(self.home),
                        WORK_AGENT_CONFIG=str(self.base / 'none.json'), WORK_AGENT_VAULT=str(self.vault),
                        CODEX_HOME=str(self.base / 'codex'), CLAUDE_CONFIG_DIR=str(self.home / '.claude'))
        self.env.pop('WORK_AGENT_NEWS_FEEDS', None)

    def run_tool(self, script, *args, expect=0):
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / script)] + [str(a) for a in args],
                              capture_output=True, text=True, encoding='utf-8', env=self.env, cwd=str(self.base), timeout=120)
        self.assertEqual(done.returncode, expect, done.stderr)
        return json.loads(done.stdout)

    def codex_history(self):
        codex = self.base / 'codex'
        codex.mkdir()
        work = self.base / 'repo'
        work.mkdir()
        config = codex / 'work-followup-memory.json'
        config.write_text(json.dumps({'projects': [str(work)]}), encoding='utf-8')
        now = int(time.time())
        history = sqlite3.connect(str(codex / 'thread_history_1.sqlite'))
        history.executescript('''
            CREATE TABLE thread_turns (thread_id TEXT, turn_id TEXT, status TEXT, completed_at INTEGER, root_turn_id TEXT,
                                       first_user_item_id TEXT, final_agent_item_id TEXT);
            CREATE TABLE thread_items (thread_id TEXT, item_id TEXT, item_json TEXT);''')
        history.execute("INSERT INTO thread_turns VALUES ('chat-1', 'turn-1', 'completed', ?, NULL, 'u1', 'a1')", (now - 3600,))
        history.executemany('INSERT INTO thread_items VALUES (?, ?, ?)', [
            ('chat-1', 'u1', json.dumps({'text': '予算の件を直して'})), ('chat-1', 'a1', json.dumps({'text': '直しました'}))])
        history.commit()
        history.close()
        state = sqlite3.connect(str(codex / 'state_5.sqlite'))
        state.execute('CREATE TABLE threads (id TEXT, cwd TEXT, source TEXT, thread_source TEXT)')
        state.execute("INSERT INTO threads VALUES ('chat-1', ?, 'cli', 'user')", (str(work),))
        state.commit()
        state.close()
        return config, codex

    def cases(self):
        """[(契約名, 出力の JSON)]。道具ごとの最初の1件が、文書の「主なキー」の照合に使われる。"""
        out = []
        out.append(('task_board/1', self.run_tool('task_board.py', '--source', self.tasks, '--list')))
        out.append(('task_board/1', self.run_tool('task_board.py', '--source', self.tasks, '--due', 'today')))
        ledger = self.base / 'ledger.json'
        questions = [dict(domain='d1', topic='t%d' % i, prompt='問', explanation='説', choices={'a': 'A', 'b': 'B'}, answer=['a'],
                          selected=['a'], answered_on='2026-12-01', sources=['s']) for i in range(5)]
        ledger.write_text(json.dumps(dict(schema=1, exam='試験', version='1', domains={'d1': '分野1'},
                                          sessions=[dict(id='s1', date='2026-12-01', questions=questions)]), ensure_ascii=False), encoding='utf-8')
        out.append(('study_log/1', self.run_tool('study_log.py', 'report', ledger)))
        out.append(('ai_usage/1', self.run_tool('ai_usage.py', '--vault', self.vault, '--start', '2026-11-23', '--json',
                                                '--out', self.base / 'chart.html')))
        out.append(('ai_usage_count/1', self.run_tool('ai_usage_count.py', '--vault', self.vault, '--start', '2026-11-23', '--json')))
        out.append(('growth_report/1', self.run_tool('growth_report.py', '--vault', self.vault, '--today', '2026-11-30', '--json')))
        out.append(('memory_quality/1', self.run_tool('memory_quality.py', '--vault', self.vault, 'search', '予算')))
        out.append(('recall_project/1', self.run_tool('recall_project.py', 'search', '--project', 'work/alpha', '--query', '締め処理')))
        request = self.base / 'request.json'
        request.write_text(json.dumps({'kind': 'note', 'path': 'work/案件/新規.md', 'content': '# 新規\n\n本文\n'}), encoding='utf-8')
        out.append(('work_records/1', self.run_tool('work_records.py', 'prepare', '--vault', self.vault, request)))
        state = self.base / 'state.json'
        source = self.base / 'in.txt'
        source.write_text('a', encoding='utf-8')
        data = self.base / 'data.json'
        data.write_text(json.dumps({'next_action': '続き', 'units': [{'id': 'u1', 'status': 'pending', 'inputs': [str(source)]}]}), encoding='utf-8')
        out.append(('work_checkpoint/1', self.run_tool('work_checkpoint.py', state, '--save', data)))
        config, codex = self.codex_history()
        out.append(('chat_memory/1', self.run_tool('chat_memory.py', '--config', config, 'scan', '--codex-home', codex)))
        out.append(('chat_memory/1', self.run_tool('chat_memory.py', '--config', config, 'pending')))
        out.append(('news_freshness/1', self.run_tool('news_freshness.py')))
        return out


class Contracts(Base):
    def test_every_tool_outputs_the_contract_named_in_the_doc(self):
        rows = doc_rows()
        first = {}
        for name, result in self.cases():
            self.assertIsInstance(result, dict, name)
            self.assertEqual(result.get('contract'), name)
            self.assertIn(name, rows, '%s が docs/contracts.md の表に無い' % name)
            first.setdefault(name, result)
        self.assertEqual(sorted(first), sorted(rows), '表にあって試験していない契約がある')
        for name, result in first.items():
            for key in rows[name]['keys']:
                self.assertIn(key, result, '%s の主なキー %s が出力に無い' % (name, key))

    def test_doc_and_code_name_the_same_contracts(self):
        rows, code = doc_rows(), code_contracts()
        self.assertEqual(sorted(rows), sorted(code))
        for name, row in rows.items():
            self.assertEqual(code[name], row['tool'], name)
            self.assertEqual(name, row['tool'][:-3] + '/1', '番号を上げたときは、この試験の期待も直す（CHANGELOG に影響を書く）')

    def test_doc_states_the_rule_and_the_exceptions(self):
        text = DOC.read_text(encoding='utf-8')
        for word in ('番号は上げない', 'CHANGELOG', '既存ユーザーへの影響', '例外', 'quiz.py', 'work_memory_boot.py'):
            self.assertIn(word, text)

    def test_ok_is_a_boolean_where_the_tool_reports_success(self):
        for name, result in self.cases():
            if 'ok' in result:
                self.assertIsInstance(result['ok'], bool, name)
        failed = self.run_tool('growth_report.py', '--vault', self.base / 'nothing', '--json', expect=1)
        self.assertEqual((failed['contract'], failed['ok']), ('growth_report/1', False))


class DueBuckets(Base):
    def test_due_lists_overdue_and_today_and_never_writes(self):
        before = self.tasks.read_bytes()
        result = self.run_tool('task_board.py', '--source', self.tasks, '--due', 'today')
        self.assertEqual([t['id'] for t in result['overdue']], ['TASK-1'])
        self.assertEqual(result['due_today'], [])
        self.assertNotIn('tasks', result)
        self.assertEqual(self.tasks.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
