"""学習記録の保存・確認テストの回答、記憶・タスク変更の保存先の境界の点検（標準ライブラリだけ）。"""
import copy
import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import quiz  # noqa: E402
import study_log  # noqa: E402
import work_records  # noqa: E402


def make_data(answered=False):
    questions = []
    for i in range(5):
        questions.append(dict(
            domain='d1', topic='t%d' % i, prompt='問%d' % i, explanation='説明',
            choices={'a': 'A', 'b': 'B'}, answer=['a'],
            selected=['a'] if answered else None,
            answered_on='2026-12-01' if answered else None, sources=['src']))
    return dict(schema=1, exam='試験', version='1', domains={'d1': '分野1'},
                sessions=[dict(id='s1', date='2026-12-01', questions=questions)])


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


class SaveTempName(unittest.TestCase):
    def test_leftover_tmp_does_not_block_saving(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = Path(d) / 'ledger.json'
            write(ledger, make_data())
            (Path(d) / 'ledger.json.tmp').write_bytes(b'stale')   # 旧版の固定名の残骸
            raw = ledger.read_bytes()
            new = make_data(answered=True)
            study_log.save(ledger, new, raw)
            self.assertEqual(json.loads(ledger.read_text(encoding='utf-8')), new)
            self.assertEqual([p.name for p in Path(d).glob('*.tmp')], ['ledger.json.tmp'])  # 自分の一時ファイルは残らない


class QuizSubmit(unittest.TestCase):
    def test_submit_when_answered_on_key_is_missing(self):
        data = make_data()
        for q in data['sessions'][0]['questions']:
            del q['answered_on']          # validate は未回答ならキー無しも通す
        with tempfile.TemporaryDirectory() as d:
            ledger = Path(d) / 'ledger.json'
            write(ledger, data)
            server = quiz.make_server(ledger, 's1')
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                req = urllib.request.Request(
                    server.url + 'submit', data=json.dumps({'selected': [['a']] * 5}).encode(),
                    headers={'Content-Type': 'application/json', 'Host': server.address}, method='POST')
                with urllib.request.urlopen(req) as r:
                    body = json.loads(r.read())
                self.assertEqual(body['score'], 5)
            finally:
                server.shutdown()
                server.server_close()
            saved = json.loads(ledger.read_text(encoding='utf-8'))
            self.assertTrue(all(q['answered_on'] for q in saved['sessions'][0]['questions']))


class TaskBoundary(unittest.TestCase):
    def request(self, path):
        return dict(kind='task', path=str(path), edit=dict(
            id=None, title='x', status='todo', priority='medium', due=None, project=None, source=None))

    def test_task_path_outside_vault_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            vault = Path(d) / 'vault'
            vault.mkdir()
            outside = Path(d) / 'other' / 'tasks.md'
            outside.parent.mkdir()
            outside.write_text('', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, "記憶フォルダ外"):
                work_records.prepare(vault.resolve(), self.request(outside))
            with self.assertRaisesRegex(ValueError, "記憶フォルダ外"):
                work_records.prepare(vault.resolve(), self.request(vault / '..' / 'other' / 'tasks.md'))
            link = vault / 'tasks.md'
            link.symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "記憶フォルダ外"):
                work_records.prepare(vault.resolve(), self.request(link))

    def test_apply_refuses_outside_and_relative_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            vault = (Path(d) / 'vault')
            vault.mkdir()
            vault = vault.resolve()
            outside = Path(d) / 'other' / 'tasks.md'
            outside.parent.mkdir()
            outside.write_text('', encoding='utf-8')
            edit = self.request(outside)['edit']
            edit['version'] = 'x'

            def forged(path):
                change = {'vault': str(vault), 'kind': 'task', 'path': str(path), 'edit': edit}
                return change, work_records.fingerprint(change)

            for path in (outside, 'tasks.md', vault / '..' / 'other' / 'tasks.md'):
                change, approval = forged(path)
                with self.assertRaises(ValueError):
                    work_records.apply(vault, change, approval)
            self.assertEqual(outside.read_text(encoding='utf-8'), '')
            self.assertFalse(outside.with_suffix('.lock').exists())
            link = vault / 'tasks.md'
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                return
            change, approval = forged(link)
            with self.assertRaises(ValueError):
                work_records.apply(vault, change, approval)
            self.assertFalse(outside.with_suffix('.lock').exists())


if __name__ == '__main__':
    unittest.main()
