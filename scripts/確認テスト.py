"""学習正本の5問をローカル画面に表示し、回答を検証して保存する。"""
import argparse
import copy
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import 学習記録 as study


def outcome(session):
    if any(q['selected'] is None for q in session['questions']):
        return None
    results = [dict(correct=set(q['selected']) == set(q['answer']),
                    selected=q['selected'], answer=q['answer'], explanation=q['explanation'], sources=q['sources'])
               for q in session['questions']]
    return {'score': sum(r['correct'] for r in results), 'results': results}


def make_server(ledger, session_id, port=0):
    ledger = Path(ledger)
    token = secrets.token_urlsafe(24)
    prefix = '/' + token + '/'
    lock = threading.Lock()

    def read():
        raw = ledger.read_bytes()
        data = json.loads(raw)
        study.validate(data)
        session = next((s for s in data['sessions'] if s['id'] == session_id), None)
        if session is None:
            raise ValueError('指定の確認テストがありません')
        return raw, data, session

    read()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, value, content_type='application/json; charset=utf-8'):
            content = value.encode('utf-8') if isinstance(value, str) else json.dumps(value, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get('Host') != self.server.address:
                return self.send(403, {'error':'アクセス元が不正です'})
            path = urlsplit(self.path).path
            try:
                if path == prefix:
                    return self.send(200, Path(__file__).with_suffix('.html').read_text(encoding='utf-8'), 'text/html; charset=utf-8')
                if path == prefix + 'quiz':
                    _, data, session = read()
                    questions = [dict(prompt=q['prompt'], choices=q['choices'], count=len(q['answer']), selected=q['selected'])
                                 for q in session['questions']]
                    domains = list(dict.fromkeys(q['domain'] for q in session['questions']))
                    public = dict(id=session_id, exam=data['exam'], version=data['version'],
                                  domain=' / '.join(data['domains'][d] for d in domains), questions=questions)
                    result = outcome(session)
                    if result:
                        public['result'] = result
                    return self.send(200, public)
                self.send(404, {'error':'ページがありません'})
            except (ValueError, KeyError, OSError) as exc:
                self.send(400, {'error':str(exc)})

        def do_POST(self):
            origin = self.headers.get('Origin')
            if (self.headers.get('Host') != self.server.address
                    or origin not in (None, 'http://' + self.server.address)
                    or self.path != prefix + 'submit'
                    or self.headers.get('Content-Type') != 'application/json'):
                return self.send(403, {'error':'アクセス元が不正です'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 8192:
                    raise ValueError('回答サイズが不正です')
                selected = json.loads(self.rfile.read(length))['selected']
                if not isinstance(selected, list) or len(selected) != 5:
                    raise ValueError('5問すべて回答してください')
                with lock:
                    raw, data, session = read()
                    updated = copy.deepcopy(session)
                    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
                    for q, values in zip(updated['questions'], selected):
                        q['selected'] = values
                        q['answered_on'] = q['answered_on'] or today
                    new = study.record(data, updated)
                    study.save(ledger, new, raw)
                    self.send(200, outcome(updated))
            except (ValueError, KeyError, TypeError, OSError) as exc:
                self.send(400, {'error':str(exc)})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.address = f'127.0.0.1:{server.server_port}'
    server.url = 'http://' + server.address + prefix
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    parser.add_argument('session_id')
    args = parser.parse_args()
    server = make_server(args.ledger, args.session_id)
    print(server.url, flush=True)
    server.serve_forever()
