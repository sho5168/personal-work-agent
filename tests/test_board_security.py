"""確認テスト画面の安全（URL の判定・ヘッダー・エラー文）の点検（標準ライブラリだけ・仮の保存先）。"""
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import quiz  # noqa: E402
from test_study_and_records import make_data, write  # noqa: E402


class Servers(unittest.TestCase):
    def request(self, server, path, body=None, headers=None):
        url = 'http://' + server.address + path
        hdr = {'Host': server.address}
        hdr.update(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            hdr['Content-Type'] = 'application/json'
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr)) as r:
                return r.status, dict(r.headers), r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode('utf-8')

    def serve(self, server):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))

    def test_quiz_headers_and_generic_errors(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = Path(d) / 'ledger.json'
            write(ledger, make_data())
            server = quiz.make_server(ledger, 's1')
            self.serve(server)
            prefix = '/' + server.url.rsplit('/', 2)[-2] + '/'
            status, headers, _ = self.request(server, prefix)
            self.assertEqual(status, 200)
            self.assertIn("form-action 'self'", headers['Content-Security-Policy'])
            self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
            wrong = 'y' if prefix[-2] == 'x' else 'x'   # 末尾を必ず違う文字に替える（偶然同じ文字だと 200 になる）
            status, _, _ = self.request(server, prefix[:-2] + wrong + '/quiz')
            self.assertEqual(status, 404)
            ledger.write_text('{"broken": %s' % str(ledger), encoding='utf-8')
            status, _, text = self.request(server, prefix + 'quiz')
            self.assertEqual(status, 400)
            self.assertNotIn(str(d), text)
            self.assertNotIn('Expecting', text)
            write(ledger, make_data())
            status, _, text = self.request(server, prefix + 'submit', {'selected': [['a']] * 5, 'x': 1}, headers={'Origin': 'http://' + server.address})
            self.assertEqual(status, 200)

    def test_public_message_hides_paths_and_details(self):
        self.assertEqual(quiz.public_message(ValueError('/home/x/ledger.json: bad'), 'G'), 'G')
        self.assertEqual(quiz.public_message(KeyError('secret'), 'G'), "'secret'")


if __name__ == '__main__':
    unittest.main()
