"""Read the shared Markdown checklist as the task source of truth."""
import hashlib
import json
import os
import secrets
import tempfile
from datetime import date, datetime, timedelta, timezone
import re
from pathlib import Path

import agent_paths
import work_config
from file_lock import file_lock
import checked_storage

STATES = {'未着手': 'todo', '進行中': 'doing', '待ち': 'waiting', '完了': 'done', '中止': 'cancelled', '中断': 'waiting'}
PRIORITIES = {'高': 'high', '通常': 'normal', '低': 'low'}
FIELDS = {'状態', '優先度', '期限', '案件', '確認日', '根拠'}
MARKER = '<!-- task-memory:v1 -->'
# 空のタスク一覧の本文。初回設定・定期の直し（upkeep）・--save が、無いときだけ作る。説明の行は「- [」や行頭の空白＋「- 」で始めない（タスクと読まれる）
EMPTY_TEXT = (MARKER + '\n\n# タスク\n\n'
              'あなたのタスク一覧です。まだタスクはありません。エージェントは、頼まれたときだけ書き足します（勝手には書き換えません）。\n'
              '1つのタスクは、チェック欄・題名・固定ID（^で始める）の行と、その下の状態・優先度・期限・案件・確認日・根拠の6項目です。'
              '先頭の行（task-memory:v1 の印）は消さないでください。\n')


class TaskListMissing(ValueError):
    """タスク一覧が無く、既存のタスクを直そうとしたとき（新規の保存だけが一覧を作る）。"""


def now_local():
    """利用者のローカル時刻（タイムゾーン付き）。"""
    return datetime.now().astimezone()


def vault_path(home):
    return work_config.vault_path(home)


try:
    VAULT = vault_path(Path.home())
    SOURCE = VAULT / agent_paths.rel('task_list', VAULT)
    BACKUPS = VAULT / agent_paths.rel('task_backups', VAULT)
except work_config.VaultNotConfigured as _error:
    # 未設定でも読み込みは通す。パスとして使った時点で、初回設定を案内して止まる。
    VAULT = SOURCE = BACKUPS = agent_paths.UnsetPath(_error)



def select_tasks(tasks, *, query='', project=None, status=None, limit=20):
    if not 1 <= limit <= 200:
        raise ValueError('件数は1〜200で指定してください')
    if status is not None and status not in set(STATES.values()):
        raise ValueError('状態が不正です')
    terms = query.casefold().split()
    matches = [t for t in tasks
               if (project is None or (t['project'] or '').casefold() == project.casefold())
               and (status is None or t['status'] == status)
               and all(term in ' '.join(str(t.get(k) or '') for k in ('id', 'title', 'project', 'source')).casefold()
                       for term in terms)]
    return dict(tasks=matches[:limit], total=len(matches), truncated=len(matches) > limit)


def due_buckets(tasks, today):
    """未完了（完了・中止でない）のタスクを、期限切れ（今日より前）と今日が期限に分ける。読むだけ。

    today は日付（date）か 'YYYY-MM-DD'。期限が未設定のタスクはどちらにも入れない。
    """
    today = today.isoformat() if isinstance(today, date) else str(today)
    open_tasks = [t for t in tasks if t['status'] not in ('done', 'cancelled') and t.get('due')]
    overdue = sorted((t for t in open_tasks if t['due'] < today), key=lambda t: (t['due'], t['id']))
    due_today = [t for t in open_tasks if t['due'] == today]
    return dict(date=today, overdue=overdue, due_today=due_today)


def task_revision(task):
    values = [task.get(key) for key in ('title', 'status', 'priority', 'due')]
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode('utf-8')).hexdigest()


def read_tasks(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    return parse_tasks(text, path)


def parse_tasks(text, path='タスク一覧', *, annotations=False):
    if not text.startswith(MARKER):
        raise ValueError('タスク一覧の識別子がありません')
    tasks, current, fields = [], None, {}

    def finish():
        if current is None:
            return
        if fields.keys() != FIELDS or fields['状態'] not in STATES or fields['優先度'] not in PRIORITIES:
            raise ValueError(f'{current["id"]}: タスクの記入項目が不足または不正です')
        status = STATES[fields['状態']]
        current.update(status='done' if current.pop('checked') else ('todo' if status == 'done' else status),
                       priority=PRIORITIES[fields['優先度']], due=None if fields['期限'] == '未設定' else fields['期限'],
                       project=None if fields['案件'] == '未設定' else fields['案件'],
                       verified_on=fields['確認日'], source=fields['根拠'], provider='task-memory')
        current['revision'] = task_revision(current)
        if fields['状態'] == '中断' and current['status'] == 'waiting':
            current['paused'] = True
        tasks.append(current)

    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r'^\s*- \[', line):
            match = re.fullmatch(r'- \[([ xX])\] (.+) \^([A-Za-z0-9-]+)', line)
            if not match:
                raise ValueError(f'{path}:{number}: タスクにはチェック欄・題名・固定IDが必要です')
            finish()
            current = {'id': match[3], 'title': match[2].strip(), 'checked': match[1].lower() == 'x'}
            fields = {}
        elif line.startswith('  - '):
            field = re.fullmatch(r'  - ([^:：]+): (.+)', line)
            if annotations and current is not None and field and field[1] not in FIELDS:
                current.setdefault('annotations', []).append(field[1] + ': ' + field[2])
                continue
            if current is None or not field or field[1] not in FIELDS or field[1] in fields:
                raise ValueError(f'{path}:{number}: タスクの記入項目が不正です')
            fields[field[1]] = field[2].strip()
    finish()
    if len({task['id'] for task in tasks}) != len(tasks):
        raise ValueError('タスク一覧のIDが重複しています')
    return tasks


def now():
    return now_local().isoformat(timespec='seconds')


def snapshot(path, missing_ok=False):
    """一覧を読む。missing_ok=True でファイルが無いときは、空の一覧（EMPTY_TEXT）として読む（何も書かない）。"""
    path = Path(path)
    if missing_ok and not path.exists():
        raw = EMPTY_TEXT.encode('utf-8')
    else:
        raw = path.read_bytes()
    tasks = parse_tasks(raw.decode('utf-8-sig'), path, annotations=True)
    return raw, dict(tasks=tasks, version=hashlib.sha256(raw).hexdigest(), checked_at=now())


def line(value, label, limit=300):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(label + 'が不正です')
    return value.strip()


def save_task(path, backup_root, edit):
    """UIとAIの共通保存経路。版の不一致では書き込まない。"""
    path = Path(path)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない（FormatTooNew は ValueError）
    if not path.exists():
        if not isinstance(edit, dict) or edit.get('id') is not None:
            raise TaskListMissing('タスク一覧がまだありません（%s）。新しいタスク（id は null）から保存してください' % path)
        path.parent.mkdir(parents=True, exist_ok=True)   # ロックの置き場（同じフォルダ）を先に用意する
    # プロセス間ロックで、この保存経路の同時更新を直列化する。
    with file_lock(path.with_suffix('.lock'), busy_message='他の保存処理が実行中です。更新してから再試行してください'):
        if not path.exists():
            _create_empty(path, edit)
        return _save_task(path, backup_root, edit)


def _create_empty(path, edit):
    """一覧が無いとき、新規（id が null）の保存に限り、空の一覧を作る（ロックの中。既にあれば上書きしない）。"""
    try:
        with open(str(path), 'xb') as handle:   # x: 既にあれば作らない
            handle.write(EMPTY_TEXT.encode('utf-8'))
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError:
        pass


def _save_task(path, backup_root, edit):
    if not isinstance(edit, dict):
        raise ValueError('保存内容が不正です')
    before, data = snapshot(path)
    stale = edit.get('version') != data['version']
    if stale:
        raise ValueError('正本が変更されています。読み直してから編集し直してください')
    title = line(edit.get('title'), 'タスク名')
    status, priority = edit.get('status'), edit.get('priority')
    if status not in STATES.values() or priority not in PRIORITIES.values():
        raise ValueError('状態または優先度が不正です')
    due = edit.get('due')
    if due is not None:
        if not isinstance(due, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', due):
            raise ValueError('期限が不正です')
        date.fromisoformat(due)
    project = line(edit.get('project') or '未設定', '案件')
    task_id = edit.get('id')
    task = next((t for t in data['tasks'] if t['id'] == task_id), None)
    if task_id is not None and task is None:
        raise ValueError('対象タスクがありません')
    stamp = now_local()
    task_id = task_id or 'TASK-' + stamp.strftime('%Y%m%d-') + secrets.token_hex(4)
    source = line(edit.get('source') or (task['source'] if task else 'ユーザーが登録'), '根拠', 4000)
    values = dict(title=title, status=status, priority=priority, due=due, project=None if project == '未設定' else project)
    completion_prefix = '完了日: '
    old_completion = [item for item in (task or {}).get('annotations', [])
                      if item.startswith(completion_prefix)]
    new_completion = old_completion
    if status != 'done' and task and task['status'] == 'done':
        new_completion = []
    if 'completed_on' in edit:
        completed_on = edit['completed_on']
        if completed_on is not None and (status != 'done' or not isinstance(completed_on, str)
                or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', completed_on)):
            raise ValueError('完了日が不正です')
        if completed_on is not None:
            date.fromisoformat(completed_on)
        new_completion = [completion_prefix + completed_on] if completed_on else []
    if task and all(task[k] == v for k, v in values.items()) and source == task['source'] and new_completion == old_completion:
        return dict(task=task, version=data['version'], written=False)
    state_label = '中断' if task and task.get('paused') and status == task['status'] else next(k for k, v in STATES.items() if v == status)
    priority_label = next(k for k, v in PRIORITIES.items() if v == priority)
    block = (f'- [{"x" if status == "done" else " "}] {title} ^{task_id}\n'
             f'  - 状態: {state_label}\n  - 優先度: {priority_label}\n'
             f'  - 期限: {due or "未設定"}\n  - 案件: {project}\n'
             f'  - 確認日: {stamp.date().isoformat()}\n  - 根拠: {source}\n')
    text = before.decode('utf-8-sig').replace('\r\n', '\n')
    if task:
        match = re.search(r'(?m)^- \[[ xX]\] .* \^' + re.escape(task_id) + r'\r*$', text)
        if not match:
            raise ValueError('対象タスクの書式を確認してください')
        following = re.search(r'(?m)^(?:- \[[ xX]\]|#{1,6} )', text[match.end():])
        end = match.end() + following.start() if following else len(text)
        old_block = text[match.start():end]
        updated = block.splitlines()[0] + old_block[match.end() - match.start():]
        for new_line in block.splitlines()[1:]:
            key = new_line.split(': ', 1)[0]
            updated, count = re.subn(r'(?m)^' + re.escape(key) + r': .*$', lambda _: new_line, updated)
            if count != 1:
                raise ValueError('対象タスクの項目が一意ではありません')
        if new_completion != old_completion:
            updated = re.sub(r'(?m)^  - 完了日: [^\n]*\n?', '', updated)
            if new_completion:
                updated = updated.rstrip('\n') + '\n  - ' + new_completion[0] + '\n'
        text = text[:match.start()] + updated + text[end:]
    else:
        if new_completion:
            block += '  - ' + new_completion[0] + '\n'
        text = text.rstrip('\n') + '\n\n' + block
    parse_tasks(text, path, annotations=True)
    content = text.replace('\n', '\r\n' if b'\r\n' in before else '\n').encode('utf-8')
    if before.startswith(b'\xef\xbb\xbf'):
        content = b'\xef\xbb\xbf' + content
    backup = Path(backup_root) / stamp.strftime('%Y%m%d_%H%M%S_%f') / path.name
    backup.parent.mkdir(parents=True, exist_ok=False)
    backup.write_bytes(before)
    if backup.read_bytes() != before:
        raise ValueError('バックアップを確認できませんでした')
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            staged = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if path.read_bytes() != before:
            raise ValueError('保存直前に正本が変更されました')
        os.replace(staged, path)
    finally:
        if staged and staged.exists():
            staged.unlink()
    actual, data = snapshot(path)
    if actual != content:
        raise ValueError('保存後に正本が変わりました。更新して確認してください')
    saved = next(t for t in data['tasks'] if t['id'] == task_id)
    if (any(saved[k] != v for k, v in values.items()) or
            [item for item in saved.get('annotations', []) if item.startswith(completion_prefix)] != new_completion):
        raise ValueError('保存後のタスクが一致しません')
    return dict(task=saved, version=data['version'], written=True)


