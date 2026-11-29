"""日記の拾い直し: その日の会話のうち、日記の「ログ」節にまだ行が無いものを、要約の材料として一覧にする。

    python scripts/diary_backfill.py                 # 昨日
    python scripts/diary_backfill.py 2026-11-20      # 日付を指定（today・yesterday も使える）
    python scripts/diary_backfill.py --project 名前   # 作業フォルダの名前に含まれる会話だけ

- host（work_config.host(): claude-code）のローカルの会話ログを、scripts/work_host.py の読み取り口で読む（読み取り専用）。
- 会話ごと（セッションごと）に、ID・時刻・最初の依頼（短く切る）・応答回の数を JSON で標準出力に出す。会話の全文は出さず、ファイルにも書かない。
- 要約して日記へ書くのは仕事・学びの会話だけ。私的な会話（体調・家族・趣味・私生活など）は要約せず飛ばす（呼び出し側の約束）。
- 日記の「ログ」節に「- HH:MM …」の行が会話の時間帯（始まりの5分前〜終わりの15分後）にある、または節に ID の先頭8文字があるものは、記録済みとして除く。
  拾い直して書く行の末尾に「（拾い直し: <IDの先頭8文字>）」と付けると、次の実行で確実に記録済みになる。
- 記憶フォルダがローカルのフォルダでないとき（コネクタ経由など）は日記を照合できないので、diary_checked を false にして全部を出す。照合は呼び出し側が行う。
- 会話ログを読めないときは ok を false にして、理由（reason）を出し、終了コード 1 で終わる。
"""
import argparse
import json
import re
import sqlite3
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import vault_names
import work_config
import work_host

LOG_HEADING = re.compile(r'^##\s*ログ\s*$')
LOG_TIME = re.compile(r'^\s*[-*]\s+(\d{1,2}):(\d{2})\b')
FIRST_MESSAGE_LIMIT = 80
BEFORE_MINUTES = 5
AFTER_MINUTES = 15


def parse_date(text):
    text = (text or 'yesterday').strip().lower()
    if text == 'today':
        return date.today()
    if text == 'yesterday':
        return date.today() - timedelta(days=1)
    return date.fromisoformat(text)


def log_section(diary_text):
    """日記の本文から「ログ」節の行を返す（見出しの次から、次の ## の手前まで）。"""
    lines, inside = [], False
    for line in diary_text.splitlines():
        if LOG_HEADING.match(line.strip()):
            inside = True
            continue
        if inside and line.startswith('## '):
            break
        if inside:
            lines.append(line)
    return lines


def logged_minutes(lines):
    found = []
    for line in lines:
        match = LOG_TIME.match(line)
        if match and int(match.group(1)) < 24 and int(match.group(2)) < 60:
            found.append(int(match.group(1)) * 60 + int(match.group(2)))
    return found


def is_logged(session, minutes, log_text):
    """会話の時間帯に日記のログの行がある、または ID の先頭8文字がログ節にあるとき True。"""
    if session['session_id'][:8] and session['session_id'][:8] in log_text:
        return True
    low, high = session['start_minute'] - BEFORE_MINUTES, session['end_minute'] + AFTER_MINUTES
    return any(low <= m <= high for m in minutes)


def short(text, limit=FIRST_MESSAGE_LIMIT):
    text = re.sub(r'\s+', ' ', text or '').strip()
    return text if len(text) <= limit else text[:limit - 1] + '…'


def sessions_of_day(day, project=None, home_dir=None, host=None):
    """その日（ローカル時間）に始まった応答回を、会話ごとにまとめる。(sessions, notes)。読めなければ work_host.HostError など。"""
    since = datetime.combine(day, time.min).timestamp()
    until = datetime.combine(day + timedelta(days=1), time.min).timestamp()
    turns, notes = work_host.activity_turns(since, until, home_dir, host)
    groups = {}
    for turn in turns:
        if not (since <= turn['started_at'] < until):
            continue
        groups.setdefault(turn['thread_id'], []).append(turn)
    result = []
    for thread_id, items in groups.items():
        items.sort(key=lambda t: t['started_at'])
        cwd = next((t.get('cwd') for t in items if isinstance(t.get('cwd'), str)), '') or ''
        folder = Path(cwd.replace('\\', '/')).name if cwd else ''
        if project and project not in folder and project not in cwd:
            continue
        first, last = items[0], items[-1]
        end = last['completed_at'] if last.get('completed_at') else last['started_at']
        start_at = datetime.fromtimestamp(first['started_at'])
        end_at = datetime.fromtimestamp(end)
        result.append({
            'session_id': thread_id,
            'start': start_at.strftime('%H:%M'),
            'end': end_at.strftime('%H:%M'),
            'start_minute': start_at.hour * 60 + start_at.minute,
            'end_minute': (end_at.hour * 60 + end_at.minute) if end_at.date() == start_at.date() else 24 * 60 + 14,
            'first_user_message': short(first.get('user_text') or first.get('title') or ''),
            'turns': len(items),
            'project': folder,
            'in_progress': any(t.get('status') == 'inprogress' for t in items),
        })
    result.sort(key=lambda s: (s['start'], s['session_id']))
    return result, notes


def build(day, project=None, home_dir=None, host=None, vault=None, diary_dir=None):
    report = {'date': day.isoformat(), 'ok': True}
    try:
        report['host'] = host or work_host.name()
        sessions, notes = sessions_of_day(day, project, home_dir, report['host'])
    except (work_host.HostError, sqlite3.Error, OSError, ValueError) as error:
        report.update(ok=False, sessions=[], reason='会話ログを読めません: %s' % error)
        return report
    report['notes'] = list(notes)
    diary_text, report['diary_checked'] = '', False
    try:
        root = Path(vault) if vault else work_config.vault_path()
    except work_config.VaultNotConfigured:
        root = None
        report['notes'].append('記憶フォルダがローカルのフォルダでないので、日記と照合していません（呼び出し側が日記のログ節と突き合わせてください）')
    if root is not None:
        diary = root / (diary_dir or vault_names.load(root)['diary']) / (day.isoformat() + '.md')
        report['diary'] = str(diary)
        report['diary_exists'] = diary.is_file()
        if diary.is_file():
            try:
                diary_text = diary.read_text(encoding='utf-8-sig', errors='replace')
                report['diary_checked'] = True
            except OSError as error:
                report['notes'].append('日記を読めません（%s）。照合していません' % type(error).__name__)
        else:
            report['diary_checked'] = True
    lines = log_section(diary_text)
    minutes, log_text = logged_minutes(lines), '\n'.join(lines)
    pending, logged = [], 0
    for session in sessions:
        if report['diary_checked'] and is_logged(session, minutes, log_text):
            logged += 1
            continue
        pending.append({k: v for k, v in session.items() if k not in ('start_minute', 'end_minute')})
    report['sessions_total'] = len(sessions)
    report['already_logged'] = logged
    report['sessions'] = pending
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('date', nargs='?', default='yesterday', help='YYYY-MM-DD・today・yesterday（既定は yesterday）')
    parser.add_argument('--project', help='作業フォルダの名前に含まれる文字。合う会話だけにする')
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    parser.add_argument('--diary-dir', default=None, help='記憶フォルダの中の日記フォルダ名（既定は設定ファイルの「日記フォルダ」、無ければ diary）')
    args = parser.parse_args(argv)
    try:
        day = parse_date(args.date)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD・today・yesterday で指定してください\n')
        return 2
    try:
        report = build(day, args.project, vault=args.vault, diary_dir=args.diary_dir)
    except Exception as error:  # 想定外でも、理由つきで JSON を返す
        report = {'date': day.isoformat(), 'ok': False, 'sessions': [], 'reason': '想定外の失敗: %s' % type(error).__name__}
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
