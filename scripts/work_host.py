"""実行環境（host）ごとの違いを閉じ込める層。

host は work_config.host()（環境変数 WORK_AGENT_HOST／設定の "host"。claude-code のみ）。
次の処理をこの層に閉じ込める。呼び出し側（chat_memory.py・diary_backfill.py・improvement.py）は host を意識しない。

- 会話の記録の読み取り: 完了した応答回の一覧（scan_turns）、その日に始まった応答回（activity_turns）、
  1つの応答回の依頼と最終回答（turn_evidence）
- 環境の表示名（display）
- 導入済みプラグインの場所（plugin_root・find_installed）

会話ログ: ~/.claude/projects/<プロジェクト>/*.jsonl（JSON Lines）を読む。環境変数 CLAUDE_CONFIG_DIR があればそこを使う。
  形式は公開仕様ではなく推測を含む。読めない形（時刻や種別が1件も読み取れない等）に当たったときは、
  理由つきの HostError で止まる。一部の行だけ読めないときは読み飛ばし、notes に件数を返す。
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import time

import work_config

ID = re.compile(r'[A-Za-z0-9_-]{1,128}')
INTERRUPT_PREFIX = '[Request interrupted by user'
IN_PROGRESS_SECONDS = 300


class HostError(ValueError):
    """この環境の会話ログ・導入先を読み取れないとき（理由つき）。"""


# ---- 名前・指標 ------------------------------------------------------------------

def name():
    return work_config.host()


def display(host=None):
    return 'Claude Code'


def home(host=None):
    """host の設定フォルダ（CLAUDE_CONFIG_DIR か ~/.claude）。"""
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude')


def followup_config(host=None):
    """会話の記録の設定ファイル（vault・projects・exclude_chats）の既定の場所。"""
    return home(host) / 'work-followup-memory.json'


def source_paths(home_dir=None, host=None):
    base = Path(home_dir or home(host))
    return [str(base / 'projects')]


# ---- 会話の記録（Claude Code） ---------------------------------------------------

def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def _message_text(entry):
    message = entry.get('message')
    content = message.get('content') if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(block['text'] for block in content
                         if isinstance(block, dict) and block.get('type') == 'text' and isinstance(block.get('text'), str))
    return ''


def _is_prompt(entry):
    """利用者が打った依頼か（ツールの結果・メタ情報・要約・割り込みの印・子エージェントの発言は除く）。"""
    if entry.get('type') != 'user' or entry.get('isSidechain') or entry.get('isMeta') or entry.get('isCompactSummary'):
        return False
    text = _message_text(entry).strip()
    return bool(text) and not text.startswith(INTERRUPT_PREFIX) and not text.startswith('<local-command')


def _claude_files(base, since):
    root = Path(base) / 'projects'
    if not root.is_dir():
        raise HostError('Claude Code の会話ログの場所が見つかりません: %s（CLAUDE_CONFIG_DIR を確認してください）' % root)
    files = []
    for path in root.glob('*/*.jsonl'):
        try:
            if path.stat().st_mtime >= since:
                files.append(path)
        except OSError:
            continue
    return sorted(files)


def _claude_parse(path):
    """1つの会話ログから応答回の一覧を作る。戻り値は (turns, 読めなかった行数, 時刻と種別を読めた行数)。"""
    entries, bad = [], 0
    with path.open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if isinstance(value, dict):
                entries.append(value)
            else:
                bad += 1
    try:
        modified = path.stat().st_mtime
    except OSError:
        modified = 0
    turns, current, valid, title = [], None, 0, ''
    for entry in entries:
        stamp = _timestamp(entry.get('timestamp'))
        if stamp is None or not isinstance(entry.get('type'), str):
            continue
        valid += 1
        if _is_prompt(entry):
            text = _message_text(entry).strip()
            title = title or text[:160]
            current = dict(thread_id=str(entry.get('sessionId') or path.stem), turn_id=str(entry.get('uuid') or ''),
                           started_at=stamp, end=stamp, cwd=entry.get('cwd'), user_text=text, assistant_text='',
                           interrupted=False, answered=False)
            turns.append(current)
            continue
        if current is None:
            continue
        if entry['type'] in ('user', 'assistant', 'system'):
            current['end'] = max(current['end'], stamp)
        if entry['type'] == 'user' and _message_text(entry).strip().startswith(INTERRUPT_PREFIX):
            current['interrupted'] = True
        if entry['type'] == 'assistant' and not entry.get('isSidechain'):
            text = _message_text(entry).strip()
            if text:
                current['assistant_text'] = text
                current['answered'] = True
    fallback = next((e.get('cwd') for e in entries if isinstance(e.get('cwd'), str)), None)
    for turn in turns:
        turn['title'] = title
        turn['cwd'] = turn['cwd'] or fallback
    if turns and time.time() - modified < IN_PROGRESS_SECONDS and not turns[-1]['answered'] and not turns[-1]['interrupted']:
        turns[-1]['status'] = 'inprogress'
    for turn in turns:
        turn.setdefault('status', 'interrupted' if turn['interrupted'] else 'completed' if turn['answered'] else 'failed')
    return turns, bad, valid


def _claude_turns(base, since):
    """since 以降に更新された会話ログの全応答回と、読み取りの注記。形式が読めなければ HostError。"""
    files = _claude_files(base, since)
    turns, notes, unreadable, bad_lines = [], [], [], 0
    for path in files:
        try:
            found, bad, valid = _claude_parse(path)
        except OSError as error:
            unreadable.append('%s（%s）' % (path.name, type(error).__name__))
            continue
        if valid == 0:
            unreadable.append('%s（時刻と種別を読み取れる行がありません）' % path.name)
            continue
        bad_lines += bad
        turns.extend(found)
    if files and len(unreadable) == len(files):
        raise HostError('Claude Code の会話ログの形式を読み取れません（形式が変わった可能性）: ' + '、'.join(unreadable[:3]))
    if unreadable:
        notes.append('読み取れない会話ログを %d 件読み飛ばしました: %s' % (len(unreadable), '、'.join(unreadable[:3])))
    if bad_lines:
        notes.append('JSON として読めない行を %d 行読み飛ばしました' % bad_lines)
    return turns, notes


def _claude_scan(base, since, until):
    turns, notes = _claude_turns(base, since)
    rows = []
    for turn in turns:
        done = turn['end']
        if (turn['status'] == 'inprogress' or not since <= done < until
                or not ID.fullmatch(turn['thread_id']) or not ID.fullmatch(turn['turn_id'])):
            continue
        if not isinstance(turn['cwd'], str) or not turn['cwd']:
            notes.append('作業フォルダ不明の応答回を飛ばしました: %s' % turn['turn_id'])
            continue
        rows.append(dict(thread_id=turn['thread_id'], turn_id=turn['turn_id'], status=turn['status'], cwd=turn['cwd']))
    return rows, notes


def _claude_activity(base, since, until):
    found, notes = _claude_turns(base, since)
    turns = []
    for turn in found:
        pending = turn['status'] == 'inprogress'
        if turn['started_at'] >= until or (not pending and turn['end'] < since):
            continue
        turns.append(dict(thread_id=turn['thread_id'], turn_id=turn['turn_id'], started_at=turn['started_at'],
                          completed_at=None if pending else turn['end'],
                          duration_ms=None if pending else int(round((turn['end'] - turn['started_at']) * 1000)),
                          status=turn['status'], source='claude-code', title=turn['title'],
                          user_text=turn['user_text'][:500], assistant_text=turn['assistant_text'][:500]))
    turns.sort(key=lambda t: (t['started_at'], t['turn_id']))
    return turns, notes


def _claude_evidence(base, chat, turn):
    if not ID.fullmatch(chat):
        raise HostError('チャットのIDが無効です')
    root = Path(base) / 'projects'
    if not root.is_dir():
        raise HostError('Claude Code の会話ログの場所が見つかりません: %s' % root)
    for path in root.glob('*/%s.jsonl' % chat):
        found, _, _ = _claude_parse(path)
        for item in found:
            if item['turn_id'] == turn:
                return dict(cwd=item['cwd'], status=item['status'], user_text=item['user_text'],
                            assistant_text=item['assistant_text'])
    return None


def current_turn_id(payload):
    """フックの入力から応答回のIDを得る。会話ログ（transcript_path）の最後の利用者の依頼の uuid を使う（scan が作る ID と同じ）。"""
    path = payload.get('transcript_path')
    if not isinstance(path, str) or not path:
        raise HostError('応答回のIDも会話ログの場所もフックの入力にありません')
    last = None
    with Path(path).open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            if '"type":"user"' not in line.replace('": ', '":'):
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and _is_prompt(entry) and isinstance(entry.get('uuid'), str):
                last = entry['uuid']
    if not last or not ID.fullmatch(last):
        raise HostError('会話ログから応答回のIDを読み取れません')
    return last


# ---- 会話の記録（切り替え） ------------------------------------------------------

def scan_turns(since, until, home_dir=None, host=None):
    """完了・失敗・中断した応答回 [{thread_id, turn_id, status, cwd}] と注記の一覧。時刻は UNIX 秒。"""
    return _claude_scan(home_dir or home(host), since, until)


def activity_turns(since, until, home_dir=None, host=None):
    """日記の拾い直しの元になる応答回（since 以降に終わった・まだ終わっていない・until より前に始まった）と注記。"""
    return _claude_activity(home_dir or home(host), since, until)


def turn_evidence(chat, turn, home_dir=None, host=None):
    """応答回 1 つの {cwd, status, user_text, assistant_text}。見つからなければ None。"""
    return _claude_evidence(home_dir or home(host), chat, turn)


# ---- 導入済みプラグイン・定期実行 ------------------------------------------------

def plugin_names(host=None):
    """導入先フォルダの親の名前として認める値。"""
    return ('personal-work-agent', 'work-agent')


def plugin_root(home_dir=None, host=None):
    return Path(home_dir or home(host)) / 'plugins'


def configured_install():
    """設定の plugin_install_dir（導入先を自動で見つけられないときの指定）。"""
    value = work_config.load().get('plugin_install_dir')
    return Path(value).expanduser() if isinstance(value, str) and value.strip() else None


def _install_paths(data):
    if isinstance(data, dict):
        if isinstance(data.get('installPath'), str):
            yield Path(data['installPath'])
        for value in data.values():
            yield from _install_paths(value)
    elif isinstance(data, list):
        for value in data:
            yield from _install_paths(value)


def find_installed(home_dir=None, host=None):
    """導入済みのこのプラグインのフォルダの候補（新しい順）。設定の plugin_install_dir があればそれだけ。
    plugins/installed_plugins.json の installPath と plugins/cache/<市場>/<名前>/<版> を探す。"""
    explicit = configured_install()
    if explicit is not None:
        return [explicit] if explicit.is_dir() else []
    root = plugin_root(home_dir, host)
    names = plugin_names(host)
    found = []
    registry = root / 'installed_plugins.json'
    try:
        for path in _install_paths(json.loads(registry.read_text(encoding='utf-8-sig'))):
            if path.is_dir() and path.parent.name in names:
                found.append(path)
    except (OSError, ValueError):
        pass
    for plugin in names:
        for pattern in ('*/%s/*', '%s/*', 'cache/*/%s/*', 'cache/%s/*'):
            found.extend(p for p in root.glob(pattern % plugin) if p.is_dir())
    unique = {}
    for path in found:
        unique[str(path)] = path
    return sorted(unique.values(), key=lambda p: p.stat().st_mtime, reverse=True)
