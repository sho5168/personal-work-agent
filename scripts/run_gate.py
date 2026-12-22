"""定期実行の空振りの番人: 新しい材料が無いと確かなときだけ「今回は動かなくてよい」と答える（読み取り専用。標準ライブラリだけ。Python 3.9 互換）。

    python -X utf8 scripts/run_gate.py check dreaming [--vault PATH]          # 記憶整理
    python -X utf8 scripts/run_gate.py check self-improvement [--vault PATH]  # Agent自己改善
    python -X utf8 scripts/run_gate.py mark-done self-improvement             # Agent自己改善が終わったので、いまの時刻をこのPCに記録する

- 出力は JSON（契約 run_gate/1）: {"contract": "run_gate/1", "run": true|false, "reason": "…"}。終了コードは、どの場合も 0（会話・定期実行を止めない）。
- run が false なのは、新しい材料が無いと確かなときだけ。迷う・読めない・記録が無い・想定外の失敗は、すべて true（fail-open）。
- 新しい材料の見方（前回の時刻より新しい更新があるか）:
    - 記憶整理（dreaming）: 前回の記憶整理の記録（~/.work-agent/dreaming.json。diary_backfill.py --mark-done が書く。時刻はそのファイルの更新時刻）より新しい、
      記憶フォルダの中の更新（日記・台帳・決定ログ・テーマ別ファイルなど。`.agent/`・`archive/` は除く）、または、定期実行ではない Claude Code の会話ログの更新。
      記憶整理は、古い定期実行の会話の片づけ・決定ログの月送り（日数で決まる）などの掃除もするので、前回から7日以上たっていれば、材料が無くても true にする。
    - Agent自己改善（self-improvement）: 前回の記録（~/.work-agent/self-improvement.json。mark-done が書く）より新しい、記憶フォルダの中の更新
      （日記・台帳・決定ログ・確認メモなど。`.agent/`・`archive/` は除くが、試験の記録 `archive/skill-tests/` は見る）。記録が無ければ true。こちらも7日以上たっていれば true。モデルが変わって見直しが済んでいない（model_watch の pending_review）ときも true。
- 前回の直後（5分以内）の更新は、前回の実行自身の書き込みとみなして、新しい材料に数えない。
- 定期実行の記録の行（メールの確認・今日の予定の配信など）が足されただけの日記・台帳は、新しい材料に数えない（要対応0件でも1行書くため）。
  定期実行の行が前回より新しく、ほかの行に前回より新しいものが無いと分かるときだけ除く（[不満]・[訂正] の行と決定は、いつでも材料）。
- 判定の記録は、このPCの状態ファイル（設定ファイルと同じフォルダ。記憶フォルダの外）だけ。記憶フォルダには書かない。
- 大きな記憶フォルダの走査は10秒で打ち切り、数えきれなければ true にする。
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import ai_usage_count
import diary_backfill
import ledger
import token_usage
import vault_names
import vault_tools
import work_config
import work_host

CONTRACT = 'run_gate/1'
SELF_STATE = 'self-improvement.json'
SLACK_SECONDS = 300          # 前回の直後の更新は、前回の実行自身の書き込み
MAX_IDLE_DAYS = 7            # これ以上あいたら、材料が無くても動かす（掃除・月送り・片づけのため）
SCAN_SECONDS = 10
TARGETS = ('dreaming', 'self-improvement')
# 記憶フォルダの中で、新しい材料として見ないもの（先頭の名前。フォルダの実名は設定で変わるので、見るものでなく除くものを決める）
DREAMING_SKIP = ('.agent', 'archive', '.git', '.obsidian', '.trash')
SELF_IMPROVEMENT_ARCHIVE = ('archive', 'skill-tests')


class _TooSlow(Exception):
    pass


def answer(run, reason):
    return {'contract': CONTRACT, 'run': bool(run), 'reason': reason}


def _state_dir():
    return work_config.config_path().parent


def _read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _local_midnight(day):
    return datetime(day.year, day.month, day.day).timestamp()


def dreaming_last(path=None):
    """前回の記憶整理の時刻（epoch 秒）。記録が無い・読めない・壊れているときは None。"""
    path = Path(path or diary_backfill.state_path())
    last = diary_backfill.read_last_run(path)
    if last is None:
        return None
    try:
        stamp = path.stat().st_mtime
    except OSError:
        return None
    if datetime.fromtimestamp(stamp).date() != last:
        return _local_midnight(last)   # 記録の日付と更新時刻が合わない（コピーなど）ときは、その日の始まりから見る（多めに拾う）
    return stamp


def self_improvement_last(path=None):
    data = _read_json(path or _state_dir() / SELF_STATE)
    value = data.get('last_run_at')
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    stamp = parsed.timestamp()
    return stamp if stamp <= time.time() + 60 else None   # 未来の時刻は信じない


def mark_self_improvement(path=None, now=None):
    """いまの時刻を、前回の Agent自己改善として記録する（temp に書いて置き換える）。書けなければ OSError。"""
    path = Path(path or _state_dir() / SELF_STATE)
    data = _read_json(path)
    moment = now or datetime.now(timezone.utc)
    data['last_run'] = moment.astimezone().date().isoformat()
    data['last_run_at'] = moment.astimezone(timezone.utc).isoformat(timespec='seconds')
    path.parent.mkdir(parents=True, exist_ok=True)
    vault_tools.write_doc(path, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    return data['last_run_at']


def _is_run_record(entry):
    """定期実行が日記へ残す行か。話の中で手順の名前に触れただけの行は、材料に残す（時刻の範囲・分類のある行は会話の記録）。"""
    if entry['tag']:
        return False
    if entry['category'] == ai_usage_count.AUTOMATED:
        return True
    return entry['end'] is None and not entry['category'] and entry['body'].startswith(tuple(ai_usage_count.AUTOMATED_PHRASES))


def only_run_records(path, parts, names, since):
    """この日記・台帳の更新が、定期実行の記録の行だけだと言えるか。言えないとき（形が違う・読めない）は False（材料とみなす）。"""
    diary = names['diary'].replace('\\', '/').strip('/').split('/')
    books = names['ledger'].replace('\\', '/').strip('/').split('/')
    if not parts[-1].endswith('.md') or parts[-1].lower() == 'readme.md':
        return False
    try:
        text = vault_tools.read_doc(path)[0]
        rows = []   # (行の時刻の epoch 秒, 定期実行の記録か)
        if parts[:-1] == diary:
            day = date.fromisoformat(parts[-1][:-3])
            for entry in ai_usage_count.diary_lines(text):
                minute = entry['end'] if entry['end'] is not None else entry['start']
                stamp = datetime(day.year, day.month, day.day, minute // 60, minute % 60).timestamp()
                rows.append((stamp, _is_run_record(entry)))
        elif parts[:len(books)] == books:
            for line in text.split('\n'):
                atom = ledger.parse_line(line)
                if atom is None:
                    continue
                stamp = datetime.fromisoformat('%s %s' % (atom['date'], atom['time'])).timestamp()
                found = ai_usage_count.diary_lines('## ログ\n- ' + atom['text']) if atom['kind'] == 'log' else []
                rows.append((stamp, bool(found) and _is_run_record(found[0])))
    except (OSError, ValueError, OverflowError):
        return False
    fresh = [record for stamp, record in rows if stamp > since + SLACK_SECONDS]
    return bool(fresh) and all(fresh)


def newer_in_vault(root, since, skip=(), also=(), deadline=None):
    """記憶フォルダの中に、since（+ 前回の直後の猶予）より新しい更新があれば、その相対パス。無ければ None。
    skip: 先頭の名前がこれのものは見ない。also: skip の中でも見る、先頭からのパス（例 ('archive', 'skill-tests')）。
    フォルダの名前は設定で変えられるので、見る範囲は名前で決めない（除くものだけを決める）。"""
    names = vault_names.load(root)
    root = str(root)
    also = list(also)
    for folder, dirs, files in os.walk(root):
        if deadline is not None and time.time() > deadline:
            raise _TooSlow()
        rel = os.path.relpath(folder, root)
        parts = [] if rel == '.' else rel.split(os.sep)
        if not parts:
            dirs[:] = [d for d in dirs if d not in skip or (also and d == also[0])]
        elif also and parts == also[:1]:
            dirs[:] = [d for d in dirs if len(also) > 1 and d == also[1]]
        for name in files:
            if parts and parts[0] in skip and parts[:len(also)] != also:
                continue
            if name.startswith('.') or name.endswith('.tmp'):
                continue
            try:
                path = os.path.join(folder, name)
                if os.stat(path).st_mtime > since + SLACK_SECONDS and not only_run_records(Path(path), parts + [name], names, since):
                    return '/'.join(parts + [name])
            except OSError:
                continue
    return None


def _first_prompt(path):
    """Claude Code の会話ログの最初の利用者の依頼（読めなければ None）。"""
    for entry in token_usage.json_lines(path):
        if entry.get('type') == 'user' and not entry.get('isSidechain') and not entry.get('isMeta'):
            text = token_usage.prompt_text(entry.get('message') if isinstance(entry.get('message'), dict) else {})
            if text is not None and text.strip():
                return text.strip()
    return None


def newer_conversation(since, base=None):
    """前回より新しい、定期実行ではない Claude Code の会話ログがあれば True。ログの置き場が無ければ False（会話ログの無い入口）。"""
    root = Path(base or work_host.home('claude-code')) / 'projects'
    if not root.is_dir():
        return False
    requests = token_usage.schedule_requests()
    for path in root.glob('*/*.jsonl'):
        try:
            if path.stat().st_mtime <= since + SLACK_SECONDS:
                continue
        except OSError:
            continue
        prompt = _first_prompt(path)
        if prompt is None or token_usage.match_schedule(prompt, requests) is None:
            return True   # 定期実行の会話だけを、材料から外す。読めない・依頼が無い会話は、念のため材料とみなす
    return False


def _too_old(last, today):
    return (today - datetime.fromtimestamp(last).date()).days >= MAX_IDLE_DAYS


def check_dreaming(vault_arg=None, today=None, claude_base=None, state=None):
    today = today or date.today()
    root, reason = vault_tools.resolve_vault(vault_arg)
    if root is None:
        return answer(True, '記憶フォルダを確かめられないので動かします（%s）' % reason)
    last = dreaming_last(state)
    if last is None:
        return answer(True, '前回の記憶整理の記録が無いので動かします')
    if _too_old(last, today):
        return answer(True, '前回の記憶整理から%d日以上たっているので、掃除のために動かします' % MAX_IDLE_DAYS)
    try:
        found = newer_in_vault(root, last, skip=DREAMING_SKIP, deadline=time.time() + SCAN_SECONDS)
    except _TooSlow:
        return answer(True, '記憶フォルダが大きく、10秒では新しい更新の有無を確かめきれないので動かします')
    if found:
        return answer(True, '前回の記憶整理のあとに、記憶フォルダの中が更新されています')
    if newer_conversation(last, claude_base):
        return answer(True, '前回の記憶整理のあとに、日記に写していない会話があるかもしれないので動かします')
    return answer(False, '前回の記憶整理のあとに、日記・台帳・記憶フォルダの更新も新しい会話も無く、掃除の期限も来ていません')


def check_self_improvement(vault_arg=None, today=None, state=None):
    today = today or date.today()
    root, reason = vault_tools.resolve_vault(vault_arg)
    if root is None:
        return answer(True, '記憶フォルダを確かめられないので動かします（%s）' % reason)
    try:
        import model_watch
        if model_watch.pending():
            return answer(True, 'モデルが変わったあとの、規則の見直しが済んでいないので動かします')
    except Exception:
        pass
    last = self_improvement_last(state)
    if last is None:
        return answer(True, '前回のAgent自己改善の記録が無いので動かします')
    if _too_old(last, today):
        return answer(True, '前回のAgent自己改善から%d日以上たっているので動かします' % MAX_IDLE_DAYS)
    try:
        found = newer_in_vault(root, last, skip=DREAMING_SKIP, also=SELF_IMPROVEMENT_ARCHIVE, deadline=time.time() + SCAN_SECONDS)
    except _TooSlow:
        return answer(True, '記憶フォルダが大きく、10秒では新しい更新の有無を確かめきれないので動かします')
    if found:
        return answer(True, '前回のAgent自己改善のあとに、記憶フォルダの中（日記・決定ログ・確認メモ・試験の記録など）が更新されています')
    return answer(False, '前回のAgent自己改善のあとに、日記・台帳・決定ログ・確認メモ・試験の記録の更新が無く、見直しの期限も来ていません')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command')
    check = sub.add_parser('check', help='動かす必要があるかを判定する')
    check.add_argument('target', choices=TARGETS)
    check.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    mark = sub.add_parser('mark-done', help='Agent自己改善が終わった時刻を、このPCに記録する')
    mark.add_argument('target', choices=('self-improvement',))
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            args = parser.parse_args(argv)
    except SystemExit:
        sys.stdout.write(json.dumps(answer(True, '引数を読めなかったので動かします'), ensure_ascii=False, indent=2) + '\n')
        return 0   # 引数の誤りでも止めない
    if args.command == 'check':
        try:
            result = check_dreaming(args.vault) if args.target == 'dreaming' else check_self_improvement(args.vault)
        except Exception as error:   # どの失敗でも、動かす側に倒す
            result = answer(True, '判定できなかったので動かします（%s）' % type(error).__name__)
    elif args.command == 'mark-done':
        try:
            result = {'contract': CONTRACT, 'ok': True, 'last_run_at': mark_self_improvement()}
        except Exception as error:
            result = {'contract': CONTRACT, 'ok': False, 'reason': '記録できませんでした: %s' % type(error).__name__}
    else:
        result = answer(True, '引数がないので動かします')
    work_config.utf8_stdio()
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
