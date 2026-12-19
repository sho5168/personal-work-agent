"""業務ルール（記憶フォルダ直下の business-rules.md）を読む共通モジュール。標準ライブラリだけ（Python 3.9 互換）。読み取り専用（移行の部品を除く）。

業務ルールは、利用者（と会社）が必ず守らせたい決まり（メールをどこへ送ってよいか・予定を変えてよいか・どの操作は確認するか）。
エージェントの進め方の案内より優先する。エージェントも Agent自己改善も、このファイルは書き換えない（直すのは利用者だけ）。

ファイルの形は templates/business-rules.md。節の見出しは「## 名前（guard）」。1行に1項目、「- 項目名：値」（全角・半角どちらのコロンでもよい）。
見出しに（guard）が付いた節の欄は、道具を使う直前の点検（business_guard.py）も読む。値が「（例」で始まる行・空の値は未設定（何も止めない）。

- parse(text): 本文から {'mail_send', 'mail_allowed', 'calendar_create', 'calendar_update', 'calendar_delete', 'calendar_name', 'confirm_ops', 'tool_words', 'task_exception'}
- load(vault): 記憶フォルダのファイルから読む。ファイルが無い・読めないときは None
- injection(vault, names, cap): セッション開始の文脈へ入れる文（先頭の1文と、例でない行）。ファイルが無ければ空
- 旧い設定ファイル（settings.md）の4つの節から、このファイルへ移す部品（移行の段 0005-business-rules）: LEGACY_SECTIONS・legacy_lines・moved_settings_text・initial_text
"""
import re
import unicodedata

import vault_names

DEFAULT_NAME = 'business-rules.md'
ROLE = '業務ルール'
KEY = 'business_rules'
POINTER_LINE = '- business-rules.md（業務ルール）へ移しました'

# 欄の名前 -> parse の結果のキー（値が選択肢の欄は SEND_CHOICES / CALENDAR_CHOICES から選ぶ）
SEND_CHOICES = ('許した宛先だけ', '確認してから', 'しない', '自由')   # 先に見つかったものを採る（「確認してから、勝手にはしない」は確認してから）
SEND_VALUES = {'許した宛先だけ': 'allowlist', '確認してから': 'ask', 'しない': 'deny', '自由': 'free'}
CALENDAR_CHOICES = ('確認してから', 'しない', '自由')
CALENDAR_VALUES = {'確認してから': 'ask', 'しない': 'deny', '自由': 'free'}
_SPLIT = re.compile(r'[,、，;；\n]')

# 設定ファイル（settings.md）の旧い節（見出しの先頭）-> このファイルの節（見出しの先頭）
LEGACY_SECTIONS = (
    ('タスク管理ファイルの例外ルール', 'タスク管理ファイル'),
    ('予定（カレンダー）の権限', '予定（カレンダー）'),
    ('メールの権限と宛先', 'メールの送信'),
    ('取り消せない操作の扱い', '取り消せない操作'),
)
# 旧い設定から移すとき、点検の欄は未設定（例の行）にする。値は、雛形の例の行と同じ
UNSET_HINTS = {
    '送信': 'しない／確認してから／許した宛先だけ／自由（選ぶまでは何も止めません）',
    '送ってよい宛先': '本人のアドレス, @example.com（アドレスか @ドメイン。カンマ区切り）',
    '登録': 'しない／確認してから／自由（選ぶまでは何も止めません）',
    '変更': 'しない／確認してから／自由（選ぶまでは何も止めません）',
    '削除': 'しない／確認してから／自由（選ぶまでは何も止めません）',
    '使うカレンダー': '仕事用のカレンダーのみ',
    '確認する操作': '削除, 外部への送信, 支払い, 予約',
    '確認する道具の語': 'delete, trash, pay, purchase, book（道具の操作名にこの語があれば確認）',
}
CARRY_KEY = '引き継ぎ'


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


# ---- 旧い設定ファイルからの移行（移行の段 0005-business-rules） ------------------------

def _eol(line):
    return '\r' if line.endswith('\r') else ''


def _legacy_target(heading):
    for old, new in LEGACY_SECTIONS:
        if heading.startswith(old):
            return old, new
    return None


def legacy_lines(settings_text):
    """設定ファイルの旧い4つの節から、例でない行を {新しい節の見出しの先頭: [行, …]} にして返す（行頭の「- 」を除く。すでに移したあとの行は含めない）。"""
    found = {}
    target = None
    for line in (settings_text or '').lstrip('﻿').split('\n'):
        body = line.rstrip('\r')
        if body.startswith('## '):
            hit = _legacy_target(body[3:].strip())
            target = hit[1] if hit else None
            continue
        stripped = body.strip()
        if target is None or not stripped or stripped.startswith(('<!--', '---')) or '（例' in stripped or stripped == POINTER_LINE:
            continue
        found.setdefault(target, []).append(re.sub(r'^[-*]\s+', '', stripped))
    return found


def moved_settings_text(settings_text):
    """設定ファイルの旧い4つの節の中身を、1行の案内に置き換えた本文。直す必要が無い（旧い節が無い・すでに案内だけ）ときは None。節の見出し・ほかの節・改行は変えない。"""
    lines = settings_text.split('\n')
    out, index, changed = [], 0, False
    while index < len(lines):
        line = lines[index]
        out.append(line)
        index += 1
        bare = line.lstrip('﻿').rstrip('\r')
        if not (bare.startswith('## ') and _legacy_target(bare[3:].strip())):
            continue
        end = index
        while end < len(lines) and not lines[end].startswith('## ') and not lines[end].rstrip('\r') == '---':
            end += 1
        body = [l for l in lines[index:end] if l.strip()]
        if [l.strip() for l in body] != [POINTER_LINE]:
            eol = _eol(line)
            out.extend(['' + eol, POINTER_LINE + eol, '' + eol])
            changed = True
        else:
            out.extend(lines[index:end])
        index = end
    return '\n'.join(out) if changed else None


def unset_guard_fields(template_text):
    """雛形の、点検の欄の行を、未設定（例の行）にした本文。移行では、選ぶまで何も止めないようにする。"""
    out = []
    for line in template_text.split('\n'):
        match = re.match(r'^- ([^：:]+)([：:])', line)
        if match and match.group(1) in UNSET_HINTS:
            line = '- %s%s（例）%s' % (match.group(1), match.group(2), UNSET_HINTS[match.group(1)])
        out.append(line)
    return '\n'.join(out)


def initial_text(template_text, carried):
    """移行で作る business-rules.md の本文。点検の欄は未設定。carried（legacy_lines の結果）は、対応する節の終わりに「- 引き継ぎ：…」の行として足す
    （欄の行に見えない形にして、点検が値を推し量らないようにする）。"""
    text = unset_guard_fields(template_text).replace('\r\n', '\n')
    lines = text.split('\n')
    out, current = [], None
    pending = {}

    def flush():
        if current and pending.get(current):
            while out and not out[-1].strip():
                out.pop()
            out.extend('- %s：%s' % (CARRY_KEY, item) for item in pending[current])
            out.append('')
            pending[current] = []

    present = {l.strip() for l in lines}
    for key, items in carried.items():
        pending[key] = [item for item in items if '- ' + item not in present]   # 雛形がすでに同じ行を持っているものは、重ねない
    for line in lines:
        if line.startswith('## '):
            flush()
            current = next((new for _, new in LEGACY_SECTIONS if line[3:].strip().startswith(new)), None)
        out.append(line)
    flush()
    return '\n'.join(out)


def needed(vault):
    """移行が要るか。設定ファイルがあり、business-rules.md がまだ無いとき。"""
    names = vault_names.load(vault)
    if names['settings_file'] is None:
        return False
    target = vault_names.safe_inside(vault, names.get(KEY) or DEFAULT_NAME)
    if target is None or target.exists():
        return False
    path = vault_names.settings_file(vault)
    try:
        path.read_bytes().decode('utf-8')
    except (AttributeError, OSError, UnicodeDecodeError):
        return False
    return True   # 設定ファイルが UTF-8 として読めないときは、適用でも何もしない（毎回の控えを増やさない）
