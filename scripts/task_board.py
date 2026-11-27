"""正本を直接読むローカルのタスク画面。予定は読取り専用で表示する。

予定の取り方は実行環境（work_config.host()）と予定の接続先（services.calendar）で切り替える。
- host=codex かつ予定が outlook: Codex の既存の Outlook 接続を呼ぶ（calendar_codex）。
- それ以外（Claude Code など）: スクリプトは外部サービスを呼ばない。手順書（エージェント）が接続先から予定を読み、
  JSON ファイル（既定は保管庫の calendar_events。形式は calendar_file の説明）に置いたものを読む。
"""
import argparse
import html
from hashlib import sha256
import json
import re
import secrets
import queue
import shutil
import subprocess
import threading
import sys
import webbrowser
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import work_config
import work_host
from task_memory import (STATES, PRIORITIES, select_tasks, JST, VAULT, SOURCE, BACKUPS,
                         now, snapshot, line, save_task, _save_task)



def outlook_time(value, *, all_day=False):
    result = datetime.fromisoformat(value['dateTime'])
    if result.tzinfo is None:
        # shortcut: refuse unrecognised zones; add a verified mapping if Outlook returns another zone.
        zones = {'UTC': timezone.utc, 'Tokyo Standard Time': JST, 'Asia/Tokyo': JST}
        if value.get('timeZone') not in zones:
            raise ValueError('Unsupported Outlook timezone')
        result = result.replace(tzinfo=zones[value['timeZone']])
    local = result.astimezone(JST)
    if all_day:
        # All-day midnight boundaries represent calendar dates, not a 09:00 JST appointment.
        if not any((result.hour, result.minute, result.second, result.microsecond)):
            return datetime.combine(result.date(), datetime.min.time(), tzinfo=JST)
        if any((local.hour, local.minute, local.second, local.microsecond)):
            raise ValueError('All-day dates require midnight boundaries; refresh the source snapshot')
    return local


def safe_url(value):
    if not isinstance(value, str) or any(ord(c) <= 32 for c in value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() in ('http', 'https') and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return None



def task_changes(tasks, logs, *, after=None, now_at=None):
    """Read recent signals tied to existing tasks. Re-fetching a log preserves candidate IDs."""
    now_at = now_at or datetime.now(timezone.utc)
    cutoff = after or now_at - timedelta(days=7)
    active = {task['id']: task for task in tasks if task['status'] not in {'done', 'cancelled'}}
    by_link = {}
    for task in active.values():
        for url in re.findall(r'https?://[^\s<>()]+', task.get('source') or ''):
            by_link.setdefault(url, set()).add(task['id'])
    found, unavailable = {}, 0
    for path in logs:
        try:
            log = json.loads(path.read_text(encoding='utf-8-sig'))
            if log['version'] != 1 or not isinstance(log['candidates'], dict):
                raise ValueError('Unsupported watch log format')
        except (OSError, ValueError, KeyError, TypeError):
            unavailable += 1
            continue
        for candidate in log['candidates'].values():
            if not isinstance(candidate, dict) or candidate.get('task_exemption'):
                continue
            try:
                timestamp = datetime.fromisoformat(candidate['time'])
                if timestamp.tzinfo is None or not cutoff < timestamp <= now_at:
                    continue
                identity = candidate['id']
                channel = candidate['target'][0]
                if not isinstance(identity, str) or channel not in work_config.watch_sources()['all']:
                    continue
            except (ValueError, KeyError, TypeError, IndexError):
                continue
            url = safe_url(candidate.get('link'))
            task_id = candidate.get('task_id')
            if not task_id and url:
                matches = by_link.get(url, set())
                if len(matches) == 1:
                    task_id = next(iter(matches))
            if not isinstance(task_id, str) or task_id not in active:
                continue
            signal = candidate.get('signal')
            kind = ('回答あり' if signal == 'reply-received' else
                    '期限・担当の変更' if candidate.get('kind') == '期限や担当の変更' else candidate.get('kind'))
            if kind not in ('回答あり', '期限・担当の変更', '要返信', '新規依頼'):
                continue
            key = task_id, identity
            seen = found.get(key)
            if not seen or timestamp > seen[0]:
                revision = [task_id, identity, timestamp.isoformat(), kind, candidate.get('due'), url]
                found[key] = timestamp, {
                    'id': sha256(json.dumps(revision).encode()).hexdigest(),
                    'kind': kind, 'source': work_config.display_name(channel),
                    'url': url, 'suggested_due': candidate.get('due') if kind == '期限・担当の変更' else None,
                    'time': timestamp.isoformat(),
                }
    grouped = {}
    for (task_id, _), (timestamp, event) in sorted(found.items(), key=lambda item: item[1][0], reverse=True):
        row = grouped.setdefault(task_id, {'id': task_id, 'title': active[task_id]['title'],
                                           'project': active[task_id].get('project'),
                                           'due': active[task_id].get('due'), 'events': []})
        row['events'].append(event)
    return {'items': list(grouped.values()), 'total': len(grouped),
            'unavailable': unavailable, 'checked_at': now_at.isoformat()}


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
        zoom = any(host == d or host.endswith('.' + d) for d in ('zoom.us', 'zoom.com'))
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
    start・end は ISO 8601。時刻にタイムゾーンが無ければ日本時間、終日は日付（YYYY-MM-DD）でもよい。"""
    if not isinstance(raw, dict):
        raise ValueError('予定の形式が不正です')
    event = dict(id=raw.get('id'), subject=raw.get('title'), isAllDay=bool(raw.get('all_day')),
                 webLink=raw.get('url'))
    for key in ('start', 'end'):
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError('予定の開始・終了時刻がありません')
        event[key] = dict(dateTime=value.strip(), timeZone='Asia/Tokyo')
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
    today = datetime.now(JST).replace(hour=0, minute=0, second=0, microsecond=0)
    fetched = data.get('fetched_at')
    return dict(events=events, checked_at=fetched if isinstance(fetched, str) and fetched else now(),
                start=data.get('start') or today.isoformat(), end=data.get('end') or (today + timedelta(days=7)).isoformat())


def calendar_label():
    """画面に出す予定の接続先の名前（記号などは除く）。"""
    names = work_config.services()['calendar']
    return (re.sub(r'[^\w\s\-・]', '', work_config.display_name(names[0])) if names else '') or '予定'


def default_calendar_reader(source=None):
    if work_host.name() == 'codex' and work_config.services()['calendar'][:1] == ['outlook']:
        return calendar_codex
    path = Path(source) if source else Path(VAULT) / work_config.rel('calendar_events', VAULT)
    return lambda: calendar_file(path)


def calendar_codex():
    """公式app-serverの既存コネクタを使う。turn/startも認証情報の読出しもしない。"""
    executable = shutil.which('codex.exe') or shutil.which('codex')
    if not executable:
        raise ValueError('既存のOutlook接続を呼ぶCodexが見つかりません')
    process = subprocess.Popen([executable, 'app-server', '--stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), cwd=Path(__file__).parent)
    messages = queue.Queue()

    def read():
        try:
            for value in process.stdout:
                messages.put(json.loads(value))
        except (ValueError, OSError):
            pass
        finally:
            messages.put(None)

    threading.Thread(target=read, daemon=True).start()

    def request(request_id, method, params):
        process.stdin.write(json.dumps(dict(id=request_id, method=method, params=params)) + '\n')
        process.stdin.flush()
        while True:
            try:
                value = messages.get(timeout=50)
            except queue.Empty:
                raise ValueError('Outlook接続が時間内に応答しませんでした')
            if value is None:
                raise ValueError('Outlook接続が終了しました')
            # 認証・許可要求を自動承認しない。既存許可で完了する読取りだけを使う。
            if 'method' in value and 'id' in value:
                raise ValueError('Outlook接続にユーザーの確認が必要です。Codexの接続設定を確認してください')
            if value.get('id') == request_id:
                if 'error' in value:
                    raise ValueError('既存のOutlook接続を呼び出せませんでした')
                return value['result']

    today = datetime.now(JST).replace(hour=0, minute=0, second=0, microsecond=0)
    start, end = today.isoformat(), (today + timedelta(days=7)).isoformat()
    try:
        request(1, 'initialize', dict(clientInfo=dict(name='task_board', version='0.1.0'), capabilities=dict(experimentalApi=True)))
        process.stdin.write('{"method":"initialized"}\n')
        process.stdin.flush()
        # 保存されるチャットを作らず、ツールの呼出しに必要な一時状態だけ確保する。
        context = request(2, 'thread/start', dict(ephemeral=True, cwd=str(Path(__file__).parent)))
        result = request(3, 'mcpServer/tool/call', dict(threadId=context['thread']['id'], server='codex_apps',
                         tool='microsoft_outlook_calendar.list_events', arguments=dict(start_datetime=start, end_datetime=end,
                         top=1000, select=['body', 'location', 'online_meeting', 'web_link'])))
        if result.get('isError'):
            raise ValueError('Outlook接続がエラーを返しました')
        data = result.get('structuredContent')
        if not isinstance(data, dict) or not isinstance(data.get('value'), list) or 'next_link' not in data:
            raise ValueError('Outlookの取得結果を確認できません')
        # shortcut: 1000件を超え未取得分がある場合は失敗。必要時に期間分割を追加する。
        if data.get('next_link'):
            raise ValueError('予定の全件取得が完了していません')
        events, ids = [], set()
        for raw in data['value']:
            if not isinstance(raw.get('id'), str) or not raw['id'] or raw['id'] in ids or raw.get('type') == 'seriesMaster':
                raise ValueError('予定の識別子または繰返し展開を確認できません')
            ids.add(raw['id'])
            if raw.get('is_cancelled') or (raw.get('response_status') or {}).get('response') == 'declined':
                continue
            event = dict(raw, isAllDay=raw.get('is_all_day'), webLink=raw.get('web_link'))
            if 'online_meeting' in raw:
                event['onlineMeeting'] = dict(joinUrl=(raw['online_meeting'] or {}).get('join_url'))
            events.append(event_shortcut(event))
        events.sort(key=lambda e: e['start'])
        return dict(events=events, checked_at=now(), start=start, end=end)
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdin.close()
        process.stdout.close()


def make_server(source=SOURCE, backups=BACKUPS, port=0, calendar_reader=None, watch_logs=(), calendar_source=None):
    if calendar_reader is None and calendar_source is None:
        work_config.require_service('calendar')  # 予定の接続先が未設定なら、案内を出して止まる
    calendar_reader = calendar_reader or default_calendar_reader(calendar_source)
    label, cal_url = calendar_label(), work_config.calendar_url()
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
                if route == prefix:
                    page = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
                    page = page.replace('{{CAL_LINK}}', page_link).replace('{{CAL}}', html.escape(label))
                    return self.send(200, page, 'text/html; charset=utf-8')
                if route == prefix + 'tasks':
                    return self.send(200, snapshot(source)[1])
                if route == prefix + 'changes':
                    if not watch_logs:
                        return self.send(200, {'configured': False})
                    query = dict(parse_qsl(urlsplit(self.path).query))
                    after = datetime.fromisoformat(query['after']) if 'after' in query else None
                    if after and (after.tzinfo is None or after > datetime.now(timezone.utc)):
                        raise ValueError('Invalid change cutoff')
                    return self.send(200, {'configured': True,
                                           **task_changes(snapshot(source)[1]['tasks'], watch_logs, after=after)})
                if route == prefix + 'calendar':
                    if not calendar_lock.acquire(blocking=False):
                        raise ValueError(label + 'を取得中です。少し待って更新してください')
                    try:
                        return self.send(200, dict(calendar_reader(), source_label=label))
                    finally:
                        calendar_lock.release()
                return self.send(404, {'error': 'ページがありません'})
            except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
                # ローカルパス・予定本文・認証の詳細をブラウザやログへ出さない。
                message = ((label + 'の予定を取得できません。' + ('Codexの既存Outlook接続を確認して、再度更新してください。' if calendar_reader is calendar_codex else
                            'エージェントに予定を取得して予定ファイルへ保存してもらってから、更新してください。')) if route.endswith('/calendar')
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
                if self.path == prefix + 'save':
                    with write_lock:
                        return self.send(200, save_task(source, backups, data))
                return self.send(404, {'error': 'ページがありません'})
            except (ValueError, TypeError, KeyError) as exc:
                return self.send(409, {'error': str(exc)})
            except OSError:
                return self.send(503, {'error': '正本へ保存できません。権限・使用中の状態を確認してください'})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.address = f'127.0.0.1:{server.server_port}'
    server.url = 'http://' + server.address + prefix
    return server


if __name__ == '__main__':
    work_config.friendly_errors()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--backups', type=Path, default=BACKUPS)
    parser.add_argument('--watch-log-config', type=Path, help='確認ログの一覧を指定するJSON')
    parser.add_argument('--watch-log', action='append', type=Path, default=[], help='タスクの変化に使う確認ログ。複数指定可')
    parser.add_argument('--calendar-file', type=Path, help='予定のJSON（既定は保管庫の calendar_events。host=codex かつ outlook のときは Codex から取得）')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--save', type=Path, help='AIから共通保存経路を使う編集JSON')
    parser.add_argument('--list', action='store_true', help='正本と保存時に必要な版をJSONで読む')
    parser.add_argument('--query', help='題名・案件・根拠・IDを空白区切りの語で絞る')
    parser.add_argument('--project', help='案件名の完全一致')
    parser.add_argument('--status', choices=sorted(set(STATES.values())))
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--open', action='store_true', help='ブラウザで画面を開く')
    args = parser.parse_args()
    if args.list or args.query is not None or args.project is not None or args.status is not None:
        data = snapshot(args.source)[1]
        if args.query is not None or args.project is not None or args.status is not None:
            data.update(select_tasks(data['tasks'], query=args.query or '', project=args.project,
                                     status=args.status, limit=args.limit))
        print(json.dumps(data, ensure_ascii=False))
    elif args.save:
        print(json.dumps(save_task(args.source, args.backups, json.loads(args.save.read_text(encoding='utf-8-sig'))), ensure_ascii=False))
    else:
        watch_logs = args.watch_log
        if args.watch_log_config:
            try:
                paths = json.loads(args.watch_log_config.read_text(encoding='utf-8-sig'))['watch_logs']
                if not isinstance(paths, list) or not all(isinstance(path, str) and Path(path).is_absolute() for path in paths):
                    raise ValueError('watch_logsには確認ログの絶対パスの一覧を指定してください')
                watch_logs = [*watch_logs, *map(Path, paths)]
            except (OSError, KeyError, TypeError, ValueError) as error:
                parser.error(str(error))
        server = make_server(args.source, args.backups, args.port, watch_logs=watch_logs, calendar_source=args.calendar_file)
        if sys.stdout:
            print(server.url, flush=True)
        if args.open:
            webbrowser.open(server.url)
        server.serve_forever()
