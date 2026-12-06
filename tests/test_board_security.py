"""タスク画面・確認テスト画面の安全（URL の判定・ヘッダー・エラー文）の点検（標準ライブラリだけ・仮の保存先）。"""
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
import task_board  # noqa: E402
import task_board_page  # noqa: E402
from test_study_and_records import make_data, write  # noqa: E402


def event(**extra):
    base = dict(id='e1', subject='会議', isAllDay=False,
                start=dict(dateTime='2026-12-01T10:00:00', timeZone='UTC'),
                end=dict(dateTime='2026-12-01T11:00:00', timeZone='UTC'))
    base.update(extra)
    return base


class SafeUrl(unittest.TestCase):
    def test_ok_urls(self):
        for url in ('https://zoom.us/j/123', 'http://example.com/a?b=1#c', 'https://[2001:db8::1]/x', 'https://127.0.0.1:8080/'):
            with self.subTest(url=url):
                self.assertEqual(task_board.safe_url(url), url)

    def test_ambiguous_or_unsafe_urls_are_refused(self):
        for url in ('https://attacker.example\\.zoom.us/j/123', 'https://a.example\\@zoom.us/j/1', 'https://ex ample.com/',
                    'https://example.com/\n', 'https://example.com/\u202e', 'https://example.com/\u200b',
                    'https://exa_mple.com/', 'https://-a.example/', 'https://a..example/', 'javascript:alert(1)',
                    'https://user:pw@example.com/', 'https://example.com:99999/', 'https:///x', '', None, 5):
            with self.subTest(url=url):
                self.assertIsNone(task_board.safe_url(url))

    def test_backslash_host_is_not_promoted_as_a_zoom_join_link(self):
        shortcut = task_board.event_shortcut(event(body=dict(contentType='text',
                                                              content='参加: https://attacker.example\\.zoom.us/j/123')))
        self.assertEqual(shortcut['links'], [])
        shortcut = task_board.event_shortcut(event(onlineMeeting=dict(joinUrl='https://attacker.example\\.zoom.us/j/123')))
        self.assertEqual(shortcut['links'], [])
        good = task_board.event_shortcut(event(onlineMeeting=dict(joinUrl='https://us02web.zoom.us/j/123')))
        self.assertEqual([(l['label'], l['kind']) for l in good['links']], [('Zoomに参加', 'join')])
        fake = task_board.event_shortcut(event(body=dict(contentType='text', content='https://zoom.us.evil.example/j/123')))
        self.assertEqual([l['label'] for l in fake['links']], ['zoom.us.evil.example'])
        self.assertEqual([l['kind'] for l in fake['links']], ['related'])


class Page(unittest.TestCase):
    def test_link_survives_an_unparsable_url(self):
        self.assertIn('try{p=new URL(url);}catch', task_board_page.PAGE)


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
            status, _, _ = self.request(server, prefix[:-2] + 'x/quiz')
            self.assertEqual(status, 404)
            ledger.write_text('{"broken": %s' % str(ledger), encoding='utf-8')
            status, _, text = self.request(server, prefix + 'quiz')
            self.assertEqual(status, 400)
            self.assertNotIn(str(d), text)
            self.assertNotIn('Expecting', text)
            write(ledger, make_data())
            status, _, text = self.request(server, prefix + 'submit', {'selected': [['a']] * 5, 'x': 1}, headers={'Origin': 'http://' + server.address})
            self.assertEqual(status, 200)

    def test_task_board_headers_and_generic_errors(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / 'tasks.md'
            source.write_text('', encoding='utf-8')
            calendar = Path(d) / 'cal.json'
            calendar.write_text(json.dumps({'events': []}), encoding='utf-8')
            server = task_board.make_server(source=source, backups=Path(d) / 'b', calendar_source=calendar)
            self.serve(server)
            prefix = server.url[len('http://' + server.address):]
            status, headers, _ = self.request(server, prefix)
            self.assertEqual(status, 200)
            self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
            self.assertIn("form-action 'self'", headers['Content-Security-Policy'])
            status, _, text = self.request(server, prefix + 'save', {'edit': 1}, headers={'Origin': 'http://' + server.address})
            self.assertEqual(status, 409)
            self.assertNotIn(str(d), json.loads(text)['error'])
            self.assertEqual(self.request(server, prefix[:-1] + 'x/tasks')[0], 404)

    def test_public_message_hides_paths_and_details(self):
        self.assertEqual(quiz.public_message(ValueError('/home/x/ledger.json: bad'), 'G'), 'G')
        self.assertEqual(quiz.public_message(KeyError('secret'), 'G'), "'secret'")
        self.assertEqual(task_board.public_message(ValueError('C:\\Users\\x\\tasks.md'), 'G'), 'G')
        self.assertEqual(task_board.public_message(ValueError('期限が不正です')), '期限が不正です')


class CalendarLabel(unittest.TestCase):
    def test_label_regex_uses_horizontal_whitespace_only(self):
        import re
        self.assertEqual(re.sub(r'[^\w \t\-・]', '', 'A\nB\r\tC D'), 'AB\tC D')
        source = Path(task_board.__file__).read_text(encoding='utf-8')
        self.assertNotIn("[^\\w\\s\\-・]", source)


if __name__ == '__main__':
    unittest.main()
