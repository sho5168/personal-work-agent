"""正本を直接読むローカルのタスク画面。予定は読取り専用で表示する。

予定は、スクリプトが外部サービスを呼ばない。手順書（エージェント）が接続先から予定を読み、
  JSON ファイル（既定は記憶フォルダの calendar_events。形式は calendar_file の説明）に置いたものを読む。
"""
import argparse
import hmac
import html
import ipaddress
import json
import re
import secrets
import threading
import sys
import unicodedata
import webbrowser
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import task_board_page
import task_memory
import agent_paths
import agent_services
import work_config
from task_memory import (STATES, PRIORITIES, select_tasks, now_local, VAULT, SOURCE, BACKUPS,
                         now, snapshot, line, save_task, _save_task)



def outlook_time(value, *, all_day=False):
    text = value['dateTime'].strip()
    if text.endswith(('Z', 'z')):
        text = text[:-1] + '+00:00'  # Python 3.9/3.10 の fromisoformat は Z を読めない
    # Outlook は 7 桁の小数秒を返す。fromisoformat が読めるのは 6 桁まで
    text = re.sub(r'(\.\d{6})\d+', r'\1', text)
    result = datetime.fromisoformat(text)
    if result.tzinfo is None:
        # shortcut: refuse unrecognised zones; add a verified mapping if Outlook returns another zone.
        # 明示されたゾーン名は正しく読む（Tokyo は +9 のまま）。'local' は利用者のローカル時刻。
        tokyo = timezone(timedelta(hours=9))
        zones = {'UTC': timezone.utc, 'Tokyo Standard Time': tokyo, 'Asia/Tokyo': tokyo}
        zone = value.get('timeZone')
        if zone == 'local':
            result = result.astimezone()  # 時刻だけの値はローカル時刻として扱う
        elif zone not in zones:
            raise ValueError('Unsupported Outlook timezone')
        else:
            result = result.replace(tzinfo=zones[zone])
    local = result.astimezone()
    if all_day:
        # 終日の 0:00 境界は予定の時刻ではなく、ローカルの暦の日付を表す。
        if not any((result.hour, result.minute, result.second, result.microsecond)):
            return datetime.combine(result.date(), datetime.min.time()).astimezone()
        if any((local.hour, local.minute, local.second, local.microsecond)):
            raise ValueError('All-day dates require midnight boundaries; refresh the source snapshot')
    return local


_LABEL = re.compile(r'^(?!-)[a-z0-9-]{1,63}(?<!-)$')


def valid_host(host):
    """正しい DNS ラベルの並び、または IP アドレスのときだけ True（ブラウザが別の宛先と読む形を通さない）。"""
    if not host or len(host) > 253:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    return all(_LABEL.match(label) for label in host.lower().rstrip('.').split('.'))


def safe_url(value):
    """http/https で、空白・制御文字・バックスラッシュが無く、ホスト名が正しい URL だけ返す。"""
    if not isinstance(value, str) or not value:
        return None
    if any(ord(c) <= 32 or c == '\\' or c.isspace() or unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp') for c in value):
        return None
    try:
        parsed = urlsplit(value)
        parsed.port
        if (parsed.scheme.lower() in ('http', 'https') and valid_host(parsed.hostname)
                and not parsed.username and not parsed.password):
            return value
    except ValueError:
        pass
    return None


def public_message(exc, fallback='処理できませんでした。内容を確認してください'):
    """画面へ返す文。パス・区切りを含む例外の文は返さない（固定の短い文だけ通す）。"""
    text = str(exc)
    return text if text and len(text) <= 120 and not re.search(r'[/\\:]', text) else fallback


def same_route(route, expected):
    return hmac.compare_digest(str(route).encode('utf-8', 'replace'), expected.encode('utf-8'))


class BodyLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls, self.text = [], []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'a':
            self.urls.extend(v for k, v in attrs if k.lower() == 'href' and v)

    def handle_data(self, data):
        self.text.append(data)


def event_shortcut(event):
    parser = BodyLinks()
    body = event.get('body') or {}
    content = body.get('content') or ''
    if str(body.get('contentType', '')).lower() == 'html':
        parser.feed(content)
        content = ' '.join(parser.text)
    location = (event.get('location') or {}).get('displayName') or ''
    join = (event.get('onlineMeeting') or {}).get('joinUrl')
    plain_urls = re.findall(r'https?://[^\s<>"\u3000、。「」]+', html.unescape(content + ' ' + location))
    for i, value in enumerate(plain_urls):
        value = value.rstrip('.,;')
        for opening, closing in [('(', ')'), ('[', ']')]:
            while value.endswith(closing) and value.count(closing) > value.count(opening):
                value = value[:-1]
        plain_urls[i] = value
    urls = [join, event.get('onlineMeetingUrl'), *parser.urls, *plain_urls]
    links, seen = [], set()
    for value in urls:
        url = safe_url(value)
        if not url:
            continue
        parsed = urlsplit(url)
        host = parsed.hostname.lower()
        zoom = any(host == d or host.endswith('.' + d) for d in ('zoom.us', 'zoom.com'))  # 解析済みのホスト名だけで比べる
        if zoom and parsed.path.startswith('/static/'):
            continue
        zoom_join = zoom and re.match(r'^/(?:j|my|w|s)/[^/]+', parsed.path)
        teams = host in ('teams.microsoft.com', 'teams.live.com')
        is_join = url in (join, event.get('onlineMeetingUrl')) or bool(zoom_join) or (teams and parsed.path.startswith(('/l/meetup-join/', '/meet/')))
        key = url
        if zoom_join:
            # 比較から追跡値だけを外す。実際に開く元URLとパスコードは変更しない。
            parameters = tuple(sorted((k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                                      if k not in ('from', 'omn') and not k.startswith('utm_')))
            key = (host, parsed.path, parameters, parsed.fragment)
        if key in seen:
            continue
        seen.add(key)
        label = ('Zoomに参加' if zoom and is_join else 'Teamsに参加' if teams and is_join else
                 '会議に参加' if is_join else 'Zoomの接続情報' if zoom and parsed.path.startswith('/u/') else host)
        links.append(dict(label=label, url=url, kind='join' if is_join else 'related'))
    return dict(id=event['id'], title=event.get('subject') or '（件名なし）',
                start=outlook_time(event['start'], all_day=bool(event.get('isAllDay'))).isoformat(),
                end=outlook_time(event['end'], all_day=bool(event.get('isAllDay'))).isoformat(),
                all_day=bool(event.get('isAllDay')), links=links,
                links_checked=all(k in event for k in ('body', 'location', 'onlineMeeting')),
                outlook_url=safe_url(event.get('webLink')), event_url=safe_url(event.get('webLink')))


def neutral_event(raw):
    """接続先に依らない予定1件（id・title・start・end・all_day・url・join_url・location・description）を画面の形にする。
    start・end は ISO 8601。時刻にタイムゾーンが無ければローカル時刻、終日は日付（YYYY-MM-DD）でもよい。"""
    if not isinstance(raw, dict):
        raise ValueError('予定の形式が不正です')
    event = dict(id=raw.get('id'), subject=raw.get('title'), isAllDay=bool(raw.get('all_day')),
                 webLink=raw.get('url'))
    for key in ('start', 'end'):
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError('予定の開始・終了時刻がありません')
        event[key] = dict(dateTime=value.strip(), timeZone='local')
    if 'description' in raw:
        event['body'] = dict(contentType='text', content=raw.get('description') or '')
    if 'location' in raw:
        event['location'] = dict(displayName=raw.get('location') or '')
    if 'join_url' in raw:
        event['onlineMeeting'] = dict(joinUrl=raw.get('join_url'))
    return event_shortcut(event)


def calendar_file(path):
    """エージェントが置いた予定の JSON を読む。形式:
    {"fetched_at": "<取得時刻 ISO 8601>", "start": "<範囲の開始>", "end": "<範囲の終了>",
     "events": [{"id", "title", "start", "end", "all_day", "url", "join_url", "location", "description"}]}
    取り消された予定・辞退した予定は、置く側で除いておく。"""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        raise ValueError('予定のファイルを読めません')
    if not isinstance(data, dict) or not isinstance(data.get('events'), list):
        raise ValueError('予定のファイルの形式が不正です')
    events, ids = [], set()
    for raw in data['events']:
        if not isinstance(raw, dict) or not isinstance(raw.get('id'), str) or not raw['id'] or raw['id'] in ids:
            raise ValueError('予定の識別子を確認できません')
        ids.add(raw['id'])
        events.append(neutral_event(raw))
    events.sort(key=lambda e: e['start'])
    today = now_local().replace(hour=0, minute=0, second=0, microsecond=0)
    fetched = data.get('fetched_at')
    return dict(events=events, checked_at=fetched if isinstance(fetched, str) and fetched else now(),
                start=data.get('start') or today.isoformat(), end=data.get('end') or (today + timedelta(days=7)).isoformat())


def calendar_label():
    """画面に出す予定の接続先の名前（記号などは除く）。"""
    names = agent_services.services()['calendar']
    return (re.sub(r'[^\w \t\-・]', '', agent_services.display_name(names[0])) if names else '') or '予定'


def default_calendar_reader(source=None):
    path = Path(source) if source else Path(VAULT) / agent_paths.rel('calendar_events', VAULT)
    return lambda: calendar_file(path)


def make_server(source=SOURCE, backups=BACKUPS, port=0, calendar_reader=None, calendar_source=None):
    if calendar_reader is None and calendar_source is None:
        agent_services.require_service('calendar')  # 予定の接続先が未設定なら、案内を出して止まる
    calendar_reader = calendar_reader or default_calendar_reader(calendar_source)
    label, cal_url = calendar_label(), safe_url(agent_services.calendar_url())
    page_link = ('<a href="%s" target="_blank" rel="noopener noreferrer">%sを開く</a>' % (html.escape(cal_url, quote=True), html.escape(label))
                 if cal_url else '')
    prefix = '/' + secrets.token_urlsafe(24) + '/'
    write_lock, calendar_lock = threading.Lock(), threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, value, kind='application/json; charset=utf-8'):
            content = (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)).encode('utf-8')
            self.send_response(status)
            for key, val in [('Content-Type', kind), ('Content-Length', str(len(content))), ('Cache-Control', 'no-store'),
                             ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'),
                             ('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")]:
                self.send_header(key, val)
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get('Host') != self.server.address:
                return self.send(403, {'error': 'アクセス元が不正です'})
            route = urlsplit(self.path).path
            try:
                if same_route(route, prefix):
                    page = task_board_page.PAGE
                    page = page.replace('{{CAL_LINK}}', page_link).replace('{{CAL}}', html.escape(label))
                    return self.send(200, page, 'text/html; charset=utf-8')
                if same_route(route, prefix + 'tasks'):
                    return self.send(200, snapshot(source)[1])
                if same_route(route, prefix + 'calendar'):
                    if not calendar_lock.acquire(blocking=False):
                        raise ValueError(label + 'を取得中です。少し待って更新してください')
                    try:
                        return self.send(200, dict(calendar_reader(), source_label=label))
                    finally:
                        calendar_lock.release()
                return self.send(404, {'error': 'ページがありません'})
            except (OSError, ValueError, KeyError, TypeError):
                # ローカルパス・予定本文・認証の詳細をブラウザやログへ出さない。
                message = ((label + 'の予定を取得できません。エージェントに予定を取得して予定ファイルへ保存してもらってから、更新してください。')
                           if route.endswith('/calendar')
                           else '正本を読み込めません。ファイルと記入形式を確認してください。')
                return self.send(503, {'error': message})

        def do_POST(self):
            if (self.headers.get('Host') != self.server.address or
                    self.headers.get('Origin') not in (None, 'http://' + self.server.address) or
                    self.headers.get('Content-Type') != 'application/json'):
                return self.send(403, {'error': 'アクセス元が不正です'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 16384:
                    raise ValueError('保存内容が大きすぎます')
                data = json.loads(self.rfile.read(length))
                if same_route(self.path, prefix + 'save'):
                    with write_lock:
                        return self.send(200, save_task(source, backups, data))
                return self.send(404, {'error': 'ページがありません'})
            except (ValueError, TypeError, KeyError) as exc:
                return self.send(409, {'error': public_message(exc)})
            except OSError:
                return self.send(503, {'error': '正本へ保存できません。権限・使用中の状態を確認してください'})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.address = f'127.0.0.1:{server.server_port}'
    server.url = 'http://' + server.address + prefix
    return server


CONTRACT = 'task_board/1'   # --list・--query・--due・--save の JSON の名札（docs/contracts.md）


if __name__ == '__main__':
    work_config.friendly_errors()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--backups', type=Path, default=BACKUPS)
    parser.add_argument('--calendar-file', type=Path, help='予定のJSON（既定は記憶フォルダの calendar_events）')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--save', type=Path, help='AIから共通保存経路を使う編集JSON')
    parser.add_argument('--list', action='store_true', help='正本と保存時に必要な版をJSONで読む')
    parser.add_argument('--query', help='題名・案件・根拠・IDを空白区切りの語で絞る')
    parser.add_argument('--project', help='案件名の完全一致')
    parser.add_argument('--status', choices=sorted(set(STATES.values())))
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--due', choices=['today'], help='読むだけ。未完了のうち、期限切れ（overdue）と今日が期限（due_today）をJSONで出す')
    parser.add_argument('--open', action='store_true', help='ブラウザで画面を開く')
    args = parser.parse_args()
    if args.due:
        data = snapshot(args.source)[1]
        data.update(task_memory.due_buckets(data.pop('tasks'), date.today()))
        data = dict(contract=CONTRACT, **data)
        print(json.dumps(data, ensure_ascii=False))
    elif args.list or args.query is not None or args.project is not None or args.status is not None:
        data = snapshot(args.source)[1]
        data = dict(contract=CONTRACT, **data)
        if args.query is not None or args.project is not None or args.status is not None:
            data.update(select_tasks(data['tasks'], query=args.query or '', project=args.project,
                                     status=args.status, limit=args.limit))
        print(json.dumps(data, ensure_ascii=False))
    elif args.save:
        saved = save_task(args.source, args.backups, json.loads(args.save.read_text(encoding='utf-8-sig')))
        print(json.dumps(dict(contract=CONTRACT, **saved), ensure_ascii=False))
    else:
        server = make_server(args.source, args.backups, args.port, calendar_source=args.calendar_file)
        if sys.stdout:
            print(server.url, flush=True)
        if args.open:
            webbrowser.open(server.url)
        server.serve_forever()
