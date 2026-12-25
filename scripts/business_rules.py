"""以前の版の業務ルール（記憶フォルダ直下の business-rules.md）を読むモジュール。標準ライブラリだけ（Python 3.9 互換）。読み取り専用。

0.96.0 から、このプラグインは業務ルールのファイルを記憶フォルダに作らない（共通の決まりはプラグイン本体、利用者ごとの決まりはアプリの好み設定）。
すでにファイルがある記憶フォルダでは、利用者が移し終えて消すまで、これまでどおり読む（決まりを黙って失わないため）。

ファイルの形: 節の見出しは「## 名前（guard）」。1行に1項目、「- 項目名：値」（全角・半角どちらのコロンでもよい）。
見出しに（guard）が付いた節の欄は、道具を使う直前の点検（business_guard.py）も読む。値が「（例」で始まる行・空の値は未設定（何も止めない）。

- parse(text): 本文から {'mail_send', 'mail_allowed', 'calendar_create', 'calendar_update', 'calendar_delete', 'calendar_name', 'confirm_ops', 'tool_words', 'task_exception'}
- load(vault): 記憶フォルダのファイルから読む。ファイルが無い・読めないときは None
- injection(vault, names, cap): セッション開始の文脈へ入れる文（先頭の1文と、例でない行）。ファイルが無ければ空
"""
import re
import unicodedata

import vault_names

DEFAULT_NAME = 'business-rules.md'
ROLE = '業務ルール'
KEY = 'business_rules'

# 欄の名前 -> parse の結果のキー（値が選択肢の欄は SEND_CHOICES / CALENDAR_CHOICES から選ぶ）
SEND_CHOICES = ('許した宛先だけ', '確認してから', 'しない', '自由')   # 先に見つかったものを採る（「確認してから、勝手にはしない」は確認してから）
SEND_VALUES = {'許した宛先だけ': 'allowlist', '確認してから': 'ask', 'しない': 'deny', '自由': 'free'}
CALENDAR_CHOICES = ('確認してから', 'しない', '自由')
CALENDAR_VALUES = {'確認してから': 'ask', 'しない': 'deny', '自由': 'free'}
_SPLIT = re.compile(r'[,、，;；\n]')

def _split(value):
    return [w.strip() for w in _SPLIT.split(value or '') if w.strip()]


def _norm(text):
    return unicodedata.normalize('NFKC', text or '')


def _choice(value, choices, values):
    for word in choices:
        if word in (value or ''):
            return values[word]
    return ''


def _field(line):
    """「- 項目名：値」の行から (項目名, 値)。当てはまらない・値が空・値が「（例」で始まる行は None。"""
    match = re.match(r'^\s*[-*]\s+([^:：]+)[:：]\s*(.*)$', line)
    if not match:
        return None
    key, value = match.group(1).strip(), match.group(2).strip()
    if not value or value.startswith(('（例', '(例')):
        return None
    return key, value


def parse(text):
    """本文から、点検が読む欄を取り出す。選べない値（書き間違い）は空（未設定）。"""
    result = {'mail_send': '', 'mail_allowed': [], 'calendar_create': '', 'calendar_update': '', 'calendar_delete': '',
              'calendar_name': '', 'confirm_ops': [], 'tool_words': [], 'task_exception': ''}
    section = ''
    for line in (text or '').lstrip('﻿').splitlines():
        if line.startswith('## '):
            heading = line[3:].strip()
            section = next((s for s in ('メールの送信', '予定（カレンダー）', '取り消せない操作', 'タスク管理ファイル') if heading.startswith(s)), '')
            continue
        field = _field(line) if section else None
        if field is None:
            continue
        key, value = field
        if section == 'メールの送信':
            if key == '送信':
                result['mail_send'] = _choice(value, SEND_CHOICES, SEND_VALUES)
            elif key == '送ってよい宛先':
                result['mail_allowed'] = [_norm(w).lower() for w in _split(value)]
        elif section == '予定（カレンダー）':
            names = {'登録': 'calendar_create', '変更': 'calendar_update', '削除': 'calendar_delete'}
            if key in names:
                result[names[key]] = _choice(value, CALENDAR_CHOICES, CALENDAR_VALUES)
            elif key == '使うカレンダー':
                result['calendar_name'] = value
        elif section == '取り消せない操作':
            if key == '確認する操作':
                result['confirm_ops'] = _split(value)
            elif key == '確認する道具の語':
                result['tool_words'] = [_norm(w).lower() for w in _split(value)]
        elif section == 'タスク管理ファイル' and key == '例外':
            result['task_exception'] = value
    return result


def path(vault, names=None):
    """business-rules.md の場所（設定の実名に従う）。記憶フォルダの外を指すとき・無いときは None。"""
    names = names or vault_names.load(vault)
    name = names.get(KEY) or DEFAULT_NAME
    real = vault_names.safe_inside(vault, name)
    return real if real is not None and real.is_file() else None


def read(vault, names=None):
    """ファイルの本文。無い・読めないときは None。"""
    found = path(vault, names)
    if found is None:
        return None
    try:
        with open(str(found), 'rb') as stream:
            return stream.read(200000).decode('utf-8', 'replace').lstrip('﻿')
    except OSError:
        return None


def load(vault, names=None):
    """記憶フォルダの business-rules.md から parse の結果。ファイルが無い・読めないときは None。"""
    text = read(vault, names)
    return None if text is None else parse(text)


# ---- セッション開始の文脈 ----------------------------------------------------------

INTRO = ('[業務ルール（%s）] 利用者（と会社）の業務ルール。このプラグインの進め方の案内より優先して守る。'
         '自分では書き換えない（変えたいときは案を示し、利用者がはっきり承認してから）。（guard）の項目は、道具を使う直前の点検も読む。')
CUT_NOTE = '（以下略。全文は %s）'


def body_lines(text):
    """最初の「## 」より後の、例でない行（見出しと、中身のある行）。空の節の見出しは出さない。"""
    out, heading, started = [], None, False
    for line in (text or '').lstrip('﻿').splitlines():
        stripped = line.strip()
        if line.startswith('## '):
            heading, started = stripped, True
            continue
        if not started or not stripped or stripped.startswith('<!--') or '（例' in stripped:
            continue
        if heading is not None:
            out.append(heading)
            heading = None
        out.append(stripped)
    return out


def injection(vault, names=None, cap=2500, plugin=None):
    """セッション開始の文脈へ入れる文。ファイルが無い・読めないときは空の文字列。cap 文字を超えるときは切って、全文の場所を添える。"""
    names = names or vault_names.load(vault)
    text = read(vault, names)
    if text is None:
        return ''
    if plugin is None:
        import plugin_identity
        plugin = plugin_identity.name()
    name = names.get(KEY) or DEFAULT_NAME
    head = INTRO % plugin
    body = '\n'.join(body_lines(text))
    note = CUT_NOTE % name
    room = max(cap - len(head) - 1, 0)
    if len(body) > room:
        body = body[:max(room - len(note) - 1, 0)].rstrip() + '\n' + note
    return head + ('\n' + body if body else '')
