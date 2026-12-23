"""トークンの使用量の集計（読み取り専用）: このPCの会話ログから、入口ごとのトークン数を期間で数える。標準ライブラリだけ（Python 3.9 互換）。

    python scripts/token_usage.py --week last              # 先週（月曜〜日曜）。--week this は今週
    python scripts/token_usage.py --month last             # 先月（YYYY-MM・this も使える）
    python scripts/token_usage.py --since 2026-11-01 --until 2026-11-07   # 期間を日付で（ローカル時刻のPCの日付。両端を含む）
    python scripts/token_usage.py --week last --json       # JSON（契約 token_usage/1）で出す。省略すると短い日本語

- 数える元（どれも読むだけ。書かない・会話の中身は出さない）:
    - Claude Code: <CLAUDE_CONFIG_DIR か ~/.claude>/projects/*/*.jsonl の assistant の行の message.usage
      （input_tokens・output_tokens・cache_creation_input_tokens・cache_read_input_tokens）。同じ message.id の行は1回だけ数える（再開した会話の写しで二重にしない）。
    - Codex: <CODEX_HOME か ~/.codex>/sessions/**/*.jsonl の event_msg の token_count（payload.info.total_token_usage は会話の累計）。
      期間の分は「期間の終わりまでの最後の累計 − 期間の前の最後の累計」。形式は公開仕様ではないので、読めない行は読み飛ばす。
      input は「キャッシュを除く入力」、cache_read は cached_input_tokens、output は output_tokens（推論の分を含む）に分け、total はその合計。
    - Antigravity: ログから数えられないので「不明」と出す。
- 内訳: スキル別（会話の中で最初に呼ばれたスキルに、その会話の分をまとめる概算。Claude Code は Skill の道具の呼び出しと <command-name>、
  Codex は <skill> の印とスキルの SKILL.md を読んだ呼び出し）と、定期実行別（会話の最初の依頼が、scripts/upkeep_rules.py の既定の依頼文
  （旧い依頼文を含む）で始まるもの）。
- 大きなログは1行ずつ流し読みし、期間より前に更新が止まったファイルは開かない。壊れた行・知らない形の行は読み飛ばす。
- 入口の同士の数え方は同じではないので、合計は入口ごとに見る（足し合わせない）。
"""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import ai_usage_count
import upkeep_rules
import work_config
import work_host

CONTRACT = 'token_usage/1'
FIELDS = ('input', 'output', 'cache_creation', 'cache_read', 'total')
UNKNOWN = '不明（ログから数えられません）'
TOP = 5
HOST_LABELS = {'claude-code': 'Claude Code', 'codex': 'Codex', 'antigravity': 'Antigravity'}
COMMAND_NAME = re.compile(r'<command-name>\s*/?([^<\s]+)\s*</command-name>')
CODEX_SKILL_TAG = re.compile(r'<skill>\s*<name>\s*([^<\s]+)\s*</name>')
CODEX_SKILL_FILE = re.compile(r'skills[/\\]([A-Za-z0-9._:-]+)[/\\]SKILL\.md')
BUILTIN_COMMANDS = frozenset('clear compact help model exit quit resume config login logout init cost context status usage mcp plugin plugins agents '
                             'memory permissions terminal-setup ide vim doctor review bug add-dir hooks output-style rewind export copy theme'.split())


# ---- 期間 ------------------------------------------------------------------------

def period(week=None, month=None, since=None, until=None, today=None):
    """期間の指定から (始まりの日, 終わりの日（含む）)。おかしければ ValueError。何も無ければ先週。"""
    today = today or date.today()
    if since or until:
        first = ai_usage_count.parse_day(since) if since else date(1970, 1, 1)
        last = ai_usage_count.parse_day(until) if until else today
        if last < first:
            raise ValueError('until が since より前です')
        return first, last
    if month:
        first = ai_usage_count.parse_month(month, today)
        return first, first + timedelta(days=ai_usage_count.month_days(first) - 1)
    week = (week or 'last').strip().lower()
    monday = ai_usage_count.week_start(today)
    if week == 'last':
        monday -= timedelta(days=7)
    elif week != 'this':
        monday = ai_usage_count.week_start(ai_usage_count.parse_day(week))
    return monday, monday + timedelta(days=6)


def _local_day(stamp):
    """ISO の時刻（UTC の Z つきなど）を、このPCのローカルの日付にする。読めなければ None。"""
    if not isinstance(stamp, str):
        return None
    try:
        parsed = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone().date()


def _day_start_epoch(day):
    return datetime(day.year, day.month, day.day).timestamp()


# ---- 共通の小物 ------------------------------------------------------------------

def _zero():
    return dict.fromkeys(FIELDS, 0)


def _add(into, other):
    for key in FIELDS:
        into[key] += other.get(key, 0)


def _int(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _norm(text):
    return ''.join(str(text or '').split())


def schedule_requests():
    """[(空白を除いた依頼文, 定期実行の id, 名前)]。いまの依頼文と旧い依頼文。長い順（長いほうを先に当てる）。"""
    found = []
    for item in upkeep_rules.SCHEDULES:
        found.append((_norm(item['request']), item['id'], item['name']))
        for old in item.get('old', []):
            if old.get('kind') == 'request':
                found.append((_norm(old['value']), item['id'], item['name']))
    for item in upkeep_rules.REMOVED_SCHEDULES:   # 外した定期実行の会話も、定期実行として見分ける（まだ登録が残る人がいる）
        for request in item['request_equals']:
            found.append((_norm(request), item['id'], (item['names'] or (item['id'],))[0]))
    return sorted(found, key=lambda row: -len(row[0]))


def match_schedule(first_prompt, requests=None):
    """最初の依頼が、定期実行の依頼文で始まるときだけ (id, 名前)。それ以外は None。"""
    text = _norm(first_prompt)
    if not text:
        return None
    for request, sid, name in (requests or schedule_requests()):
        if request and text.startswith(request):
            return sid, name
    return None


class _Session(object):
    def __init__(self):
        self.tokens = _zero()
        self.first_prompt = None
        self.skill = None

    def note_skill(self, name):
        if not self.skill and isinstance(name, str) and name.strip():
            self.skill = name.strip()


def prompt_text(message):
    content = message.get('content') if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content):
            return None   # ツールの結果は、利用者の依頼ではない
        return '\n'.join(b['text'] for b in content if isinstance(b, dict) and b.get('type') == 'text' and isinstance(b.get('text'), str))
    return None


def json_lines(path):
    """JSON の行を1つずつ流す（壊れた行・辞書でない行は読み飛ばす）。読めないファイルは何も出さない。"""
    try:
        with path.open(encoding='utf-8', errors='replace') as stream:
            for line in stream:
                line = line.strip()
                if not line.startswith('{'):
                    continue
                try:
                    value = json.loads(line)
                except ValueError:
                    continue
                if isinstance(value, dict):
                    yield value
    except OSError:
        return


def _recent(paths, since_epoch):
    for path in paths:
        try:
            if path.stat().st_mtime >= since_epoch:
                yield path
        except OSError:
            continue


# ---- Claude Code -----------------------------------------------------------------

def claude_usage(first, last, base=None):
    """Claude Code の会話ログから数える。(入口ごとの結果の辞書)。ログの置き場が無ければ available=false。"""
    base = Path(base) if base else work_host.home('claude-code')
    root = base / 'projects'
    if not root.is_dir():
        return {'available': False, 'reason': 'Claude Code の会話ログが見つかりません'}
    sessions, seen = {}, set()
    for path in _recent(sorted(root.glob('*/*.jsonl')), _day_start_epoch(first)):
        for entry in json_lines(path):
            sid = str(entry.get('sessionId') or path.stem)
            session = sessions.setdefault(sid, _Session())
            message = entry.get('message') if isinstance(entry.get('message'), dict) else {}
            kind = entry.get('type')
            if kind == 'user' and not entry.get('isSidechain') and not entry.get('isMeta'):
                text = prompt_text(message)
                if text is not None and text.strip():
                    if session.first_prompt is None:
                        session.first_prompt = text.strip()
                    for name in COMMAND_NAME.findall(text):
                        if name.lower() not in BUILTIN_COMMANDS:
                            session.note_skill(name)
            elif kind == 'assistant':
                content = message.get('content')
                for block in content if isinstance(content, list) else []:
                    if isinstance(block, dict) and block.get('type') == 'tool_use' and block.get('name') == 'Skill':
                        inputs = block.get('input')
                        session.note_skill(inputs.get('skill') if isinstance(inputs, dict) else None)
                usage = message.get('usage')
                if not isinstance(usage, dict):
                    continue
                day = _local_day(entry.get('timestamp'))
                if day is None or day < first or day > last:
                    continue
                key = '%s:%s' % (message.get('id') or '', entry.get('requestId') or '')
                if key != ':':
                    if key in seen:
                        continue
                    seen.add(key)
                one = {'input': _int(usage.get('input_tokens')), 'output': _int(usage.get('output_tokens')),
                       'cache_creation': _int(usage.get('cache_creation_input_tokens')), 'cache_read': _int(usage.get('cache_read_input_tokens'))}
                one['total'] = one['input'] + one['output'] + one['cache_creation'] + one['cache_read']
                _add(session.tokens, one)
    return _summarize(sessions)


# ---- Codex -----------------------------------------------------------------------

def _codex_totals(usage):
    """token_count の total_token_usage から、入力（キャッシュを除く）・キャッシュ・出力・合計を作る。読めなければ None。"""
    if not isinstance(usage, dict):
        return None
    cached = _int(usage.get('cached_input_tokens'))
    raw_input = _int(usage.get('input_tokens'))
    one = {'input': max(0, raw_input - cached), 'output': _int(usage.get('output_tokens')), 'cache_creation': _int(usage.get('cache_write_input_tokens')),
           'cache_read': cached}
    one['total'] = one['input'] + one['output'] + one['cache_creation'] + one['cache_read']
    return one


def codex_usage(first, last, base=None):
    base = Path(base) if base else Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    root = base / 'sessions'
    if not root.is_dir():
        return {'available': False, 'reason': 'Codex の会話ログが見つかりません'}
    sessions = {}
    for path in _recent(sorted(root.glob('**/*.jsonl')), _day_start_epoch(first)):
        session = sessions.setdefault(str(path), _Session())
        before, final = None, None   # 期間の前の最後の累計・期間の終わりまでの最後の累計
        for entry in json_lines(path):
            payload = entry.get('payload') if isinstance(entry.get('payload'), dict) else {}
            kind = payload.get('type')
            if entry.get('type') == 'event_msg' and kind == 'user_message':
                text = payload.get('message')
                if isinstance(text, str) and text.strip():
                    if session.first_prompt is None:
                        session.first_prompt = text.strip()
                    for name in CODEX_SKILL_TAG.findall(text):
                        session.note_skill(name)
            elif entry.get('type') == 'response_item' and kind in ('function_call', 'local_shell_call', 'custom_tool_call'):
                found = CODEX_SKILL_FILE.search(json.dumps(payload, ensure_ascii=False))
                if found:
                    session.note_skill(found.group(1))
            elif entry.get('type') == 'event_msg' and kind == 'token_count':
                info = payload.get('info')
                totals = _codex_totals(info.get('total_token_usage') if isinstance(info, dict) else None)
                day = _local_day(entry.get('timestamp'))
                if totals is None or day is None:
                    continue
                if day < first:
                    before = totals
                elif day <= last:
                    final = totals
        if final is not None:
            base_totals = before or _zero()
            session.tokens = {key: max(0, final[key] - base_totals[key]) for key in FIELDS}
    return _summarize(sessions)


# ---- まとめ ----------------------------------------------------------------------

def _summarize(sessions):
    requests = schedule_requests()
    total, skills, scheduled, counted = _zero(), {}, {}, 0
    for session in sessions.values():
        if not session.tokens['total']:
            continue
        counted += 1
        _add(total, session.tokens)
        if session.skill:
            row = skills.setdefault(session.skill, {'name': session.skill, 'tokens': 0, 'sessions': 0})
            row['tokens'] += session.tokens['total']
            row['sessions'] += 1
        hit = match_schedule(session.first_prompt, requests)
        if hit:
            row = scheduled.setdefault(hit[0], {'id': hit[0], 'name': hit[1], 'tokens': 0, 'runs': 0})
            row['tokens'] += session.tokens['total']
            row['runs'] += 1
    order = lambda rows: sorted(rows.values(), key=lambda r: (-r['tokens'], r['name']))
    return {'available': True, 'sessions': counted, 'tokens': total, 'skills': order(skills)[:TOP], 'scheduled': order(scheduled)}


def collect(first, last, claude_base=None, codex_base=None):
    """期間（first〜last。含む）の使用量。どの失敗でも例外は出さず、その入口を available=false にする。"""
    hosts = {}
    for name, func, base in (('claude-code', claude_usage, claude_base), ('codex', codex_usage, codex_base)):
        try:
            hosts[name] = func(first, last, base)
        except Exception as error:   # 想定外でも、ほかの入口の数え方は続ける
            hosts[name] = {'available': False, 'reason': '読み取れませんでした（%s）' % type(error).__name__}
    hosts['antigravity'] = {'available': False, 'reason': UNKNOWN}
    return {'contract': CONTRACT, 'start': first.isoformat(), 'end': last.isoformat(), 'hosts': hosts,
            'notes': ['スキル別は、会話の中で最初に呼ばれたスキルにその会話の分をまとめた概算です。', '入口ごとの数え方は同じではないので、合計は足し合わせず入口ごとに見てください。']}


def has_data(report):
    return any(h.get('available') and h.get('tokens', {}).get('total') for h in report.get('hosts', {}).values())


def tokens_text(number):
    """大きな数を読みやすく（1.2万・3.4億）。"""
    if number >= 100000000:
        return '%.1f億' % (number / 100000000.0)
    if number >= 10000:
        return '%.1f万' % (number / 10000.0)
    return '%d' % number


def render_text(report):
    lines = ['トークンの使用量（%s〜%s）' % (report['start'], report['end'])]
    for name, host in report['hosts'].items():
        label = HOST_LABELS.get(name, name)
        if not host.get('available'):
            lines.append('- %s: %s' % (label, host.get('reason') or UNKNOWN))
            continue
        tokens = host['tokens']
        lines.append('- %s: 合計 %s（入力 %s・出力 %s・キャッシュ書き込み %s・キャッシュ読み込み %s。会話 %d 件）' % (
            label, tokens_text(tokens['total']), tokens_text(tokens['input']), tokens_text(tokens['output']),
            tokens_text(tokens['cache_creation']), tokens_text(tokens['cache_read']), host['sessions']))
        if host['skills']:
            lines.append('    多いスキル: ' + '・'.join('%s %s' % (r['name'], tokens_text(r['tokens'])) for r in host['skills']))
        if host['scheduled']:
            lines.append('    多い定期実行: ' + '・'.join('%s %s（%d回）' % (r['name'], tokens_text(r['tokens']), r['runs']) for r in host['scheduled']))
    lines.extend(report['notes'])
    return '\n'.join(lines)


def html_section(report):
    """週次活動レポートに足す節（HTML）。数えられた入口が1つも無ければ空の文字列（何も足さない）。"""
    import html
    if not has_data(report):
        return ''
    esc = lambda v: html.escape(str(v), quote=True)
    rows = ['<tr><th>入口</th><th>合計</th><th>入力</th><th>出力</th><th>キャッシュ</th><th>多いスキル</th><th>多い定期実行</th></tr>']
    for name, host in report['hosts'].items():
        label = HOST_LABELS.get(name, name)
        if not host.get('available'):
            rows.append('<tr><td>%s</td><td colspan="6">%s</td></tr>' % (esc(label), esc(host.get('reason') or UNKNOWN)))
            continue
        t = host['tokens']
        skills = '・'.join('%s %s' % (r['name'], tokens_text(r['tokens'])) for r in host['skills'][:3])
        scheduled = '・'.join('%s %s' % (r['name'], tokens_text(r['tokens'])) for r in host['scheduled'][:3])
        rows.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            esc(label), esc(tokens_text(t['total'])), esc(tokens_text(t['input'])), esc(tokens_text(t['output'])),
            esc(tokens_text(t['cache_creation'] + t['cache_read'])), esc(skills or '—'), esc(scheduled or '—')))
    return ('<section class="tokens"><h2>トークンの使用量</h2>'
            '<style>.tokens table{border-collapse:collapse;font-size:.9rem}.tokens th,.tokens td{border:1px solid var(--line,#d5d9e0);padding:4px 8px;text-align:left}</style>'
            '<table>%s</table><p class="note">%s</p></section>' % ('\n'.join(rows), esc(' '.join(report['notes']))))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--week', help='last（先週。既定）・this（今週）・その日を含む週の日付 YYYY-MM-DD')
    parser.add_argument('--month', help='YYYY-MM・this・last')
    parser.add_argument('--since', help='この日から（YYYY-MM-DD。ローカル時刻のPCの日付）')
    parser.add_argument('--until', help='この日まで（含む。省略すると今日）')
    parser.add_argument('--json', action='store_true', help='JSON（token_usage/1）で出す')
    args = parser.parse_args(argv)
    if (args.since or args.until) and (args.week or args.month) or (args.week and args.month):
        sys.stderr.write('--week・--month・--since/--until は同時に使えません\n')
        return 2
    try:
        first, last = period(args.week, args.month, args.since, args.until)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD、週は last・this、月は YYYY-MM・this・last で指定してください\n')
        return 2
    work_config.utf8_stdio()
    report = collect(first, last)
    sys.stdout.write((json.dumps(report, ensure_ascii=False, indent=2) if args.json else render_text(report)) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
