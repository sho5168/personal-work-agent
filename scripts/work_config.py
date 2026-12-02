"""利用者ごとの設定（記憶フォルダの場所・フォルダ名）を読む共通モジュール。

設定の優先順位: 環境変数 > 設定ファイル（JSON）> 既定値。
- 設定ファイル: 環境変数 WORK_AGENT_CONFIG のパス。無ければ ~/.work-agent/config.json（あれば）。
- 記憶フォルダ: 環境変数 WORK_AGENT_VAULT、または設定ファイルの "vault"。どちらも無いときは既定の場所を決めずに
  VaultNotConfigured で止まる（初回設定: python -X utf8 scripts/setup.py、または setup 手順書）。
- 記憶フォルダがクラウドドライブにあり、コネクタ経由でしか読み書きできないときは、設定に "vault_access": "connector" と
  "vault_hint"（場所の説明。例: "Google Drive の PersonalAgent/"）を書く（scripts/setup.py --connector で書ける）。
  このときスクリプトはローカルのフォルダを持たないので vault_path() は VaultNotConfigured になる。
- 雛形は examples/config.example.json。書いた項目だけが既定値を上書きする。
- 実行環境（host）: 環境変数 WORK_AGENT_HOST、または設定の "host"（"claude-code"・"antigravity"・"codex"・"cursor" のどれか。既定は claude-code）。
  会話の記録・経過時間・導入済みプラグインの場所・予定の取得は scripts/work_host.py がこの値で切り替える。
- 接続先（services）: 設定の "services" に chat・mail・calendar を書く（例: {"chat": "slack", "mail": "outlook",
  "calendar": "google-calendar"}）。値は名前の文字列か、その配列。既定は未設定（""）。未設定の接続先が要る道具は、
  「接続先が未設定です。…」と案内して止まる（ServicesNotSet）。
- 端末の名前（台帳の書き先のファイル名。記憶フォルダに ledger/ があるときだけ使う）: 環境変数 WORK_AGENT_DEVICE、または設定の "device"。
  どちらも無いときは、このPCのホスト名を小文字の英数字とハイフンだけ・24文字までにしたもの（取れなければ "device"）。
- 記憶フォルダの中の置き場（paths）: 設定に書いたものが最優先。書いていないときは新しい既定（work/・tasks.md・.agent/）。
"""
import json
import os
import re
import socket
import sys
from pathlib import Path

import vault_names

# 既定値（キー名の意味は examples/config.example.json を参照）。記憶フォルダからの相対パス。
# 仕事のデータは記憶フォルダの work/、道具が作る裏方のファイルは隠しフォルダ .agent/ に集める。
DEFAULT_PATHS = {
    'business_root': 'work',
    'task_list': 'tasks.md',
    'exam_records': 'work/exams/records',
    'task_backups': '.agent/backups/tasks',
    'memory_backups': '.agent/backups/memory',
    'memory_batch': '.agent/batch',
    'memory_review': '.agent/review',
    'memory_search': '.agent/search',
    'calendar_events': '.agent/calendar.json',
}

# 既定の置き場が business_root の下にあるもの（business_root を変えたら一緒に動く）
UNDER_BUSINESS = {'exam_records': 'exams/records'}
# 旧い既定名（既存の記憶フォルダにあるときだけ読む）
LEGACY_UNDER_BUSINESS = {'exam_records': '資格/学習データ'}

HOSTS = ('claude-code', 'antigravity', 'codex', 'cursor')
DEFAULT_HOST = 'claude-code'

# 接続先の種類ごとの既定は「未設定」（空）。名前は小文字・ハイフン区切り。
DEFAULT_SERVICES = {'chat': [], 'mail': [], 'calendar': []}
# 初回設定（setup.py --chat --mail --calendar）で選べる名前
SERVICE_CHOICES = {
    'chat': ('slack', 'google-chat', 'teams'),
    'mail': ('gmail', 'outlook'),
    'calendar': ('google-calendar', 'outlook'),
}
SERVICE_KINDS_JA = {'chat': 'チャット', 'mail': 'メール', 'calendar': '予定'}
SERVICES_NOT_SET = '接続先が未設定です。初回設定（設定を始める）か設定ファイルの services で選んでください'
DISPLAY_NAMES = {
    'slack': 'Slack', 'teams': 'Teams', 'google-chat': 'Google Chat', 'outlook': 'Outlook', 'gmail': 'Gmail',
    'google-calendar': 'Google カレンダー', 'zoom': 'Zoom',
}
CALENDAR_URLS = {
    'outlook': 'https://outlook.office.com/calendar/',
    'google-calendar': 'https://calendar.google.com/calendar/',
}


def config_path():
    env = os.environ.get('WORK_AGENT_CONFIG')
    return Path(env).expanduser() if env else Path.home() / '.work-agent' / 'config.json'


def load():
    """設定ファイルを辞書で返す。無い・壊れているときは空（既定値で動く）。"""
    path = config_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


SETUP_HINT = ('記憶フォルダの場所がまだ決まっていません。初回設定を行ってください: '
              'python -X utf8 scripts/setup.py（または setup 手順書）。'
              '環境変数 WORK_AGENT_VAULT か、設定ファイルの "vault" でも指定できます。')


CONNECTOR_HINT = ('記憶フォルダはコネクタ経由で読み書きする設定です（設定の vault_access）。このスクリプトはローカルのフォルダが要ります。'
                  '手順書（memory-index・dreaming など）の側で扱ってください。')


class VaultNotConfigured(RuntimeError):
    """記憶フォルダの場所が環境変数にも設定ファイルにも無いとき。"""

    def __init__(self, message=SETUP_HINT):
        super().__init__(message)


class ServicesNotSet(RuntimeError):
    """チャット・メール・予定の接続先が未設定のとき。"""

    def __init__(self, kind=None):
        label = SERVICE_KINDS_JA.get(kind)
        super().__init__(SERVICES_NOT_SET + ('（未設定: %s）' % label if label else ''))


class UnsetPath(os.PathLike):
    """記憶フォルダが未設定のときの代わりの値。読み込みだけなら通り、パスとして使った時点で VaultNotConfigured になる。"""

    def __init__(self, error=None):
        self.error = error or VaultNotConfigured()

    def __fspath__(self):
        raise self.error

    def __truediv__(self, other):
        raise self.error

    def __str__(self):
        return '<記憶フォルダが未設定>'

    __repr__ = __str__


def friendly_errors():
    """コマンドの入口で呼ぶ。記憶フォルダが未設定のときは、トレースバックなしで案内だけを出して止まる。"""
    previous = sys.excepthook

    def hook(kind, value, trace):
        if isinstance(value, (VaultNotConfigured, ServicesNotSet)):
            sys.stderr.write(str(value) + '\n')
            raise SystemExit(2)
        previous(kind, value, trace)
    sys.excepthook = hook


def vault_path(home=None):
    """記憶フォルダ。環境変数 > 設定ファイルの "vault"。無ければ VaultNotConfigured（既定の場所は持たない）。"""
    env = os.environ.get('WORK_AGENT_VAULT')
    if env and env.strip():
        return Path(env).expanduser()
    configured = load().get('vault')
    if isinstance(configured, str) and configured.strip():
        return Path(configured).expanduser()
    if vault_access() == 'connector':
        raise VaultNotConfigured(CONNECTOR_HINT)
    raise VaultNotConfigured()


def vault_access():
    """記憶フォルダの読み書きの方法。"connector"（コネクタ経由）か "local"（ローカルのフォルダ。既定）。"""
    value = load().get('vault_access')
    return 'connector' if isinstance(value, str) and value.strip().lower() == 'connector' else 'local'


def vault_hint():
    """コネクタ経由の記憶フォルダの場所の説明（無ければ空文字）。"""
    value = load().get('vault_hint')
    return value.strip() if isinstance(value, str) else ''


def _vault_or_none(vault=None):
    if isinstance(vault, UnsetPath):
        return None
    if vault is not None:
        return Path(vault)
    try:
        return vault_path()
    except VaultNotConfigured:
        return None


def rel(key, vault=None):
    """記憶フォルダからの相対パス（文字列、/区切り）。

    優先順位: 設定の paths > 記憶フォルダの設定ファイル（タスク管理ファイルの実名・仕事のフォルダ）> 新しい既定。
    vault を省くと設定の記憶フォルダを見る（決まらないときは新しい既定）。
    """
    if key not in DEFAULT_PATHS:
        raise KeyError(key)
    explicit = (load().get('paths') or {}).get(key)
    if isinstance(explicit, str) and explicit.strip():
        return explicit
    root = _vault_or_none(vault)
    names = vault_names.load(root) if root is not None else None
    if key in UNDER_BUSINESS:
        base = rel('business_root', root)
        new = base + '/' + UNDER_BUSINESS[key]
        old = base + '/' + LEGACY_UNDER_BUSINESS[key]
        if root is not None and not (Path(root) / new).exists() and (Path(root) / old).exists():
            new = old
    else:
        new = DEFAULT_PATHS[key]
        if names is not None and key == 'task_list' and 'tasks' in names['declared']:
            new = names['tasks']
        elif names is not None and key == 'business_root':
            for label, folders in names.get('theme_rows') or []:
                if re.search(r'仕事|業務|work', label, re.I):
                    new = folders[0]
                    break
    return new


def exam_records(vault=None):
    vault = Path(vault or vault_path())
    return vault / rel('exam_records', vault)


def host():
    """実行環境（入口）の名前（claude-code / antigravity / codex / cursor）。環境変数 WORK_AGENT_HOST > 設定の host > 既定。"""
    value = os.environ.get('WORK_AGENT_HOST') or load().get('host') or DEFAULT_HOST
    value = str(value).strip().lower().replace('_', '-').replace(' ', '-')
    if value not in HOSTS:
        raise ValueError('host には %s のどれかを指定してください（指定値: %s）' % (' / '.join(HOSTS), value))
    return value


DEVICE_MAX = 24
DEVICE_FALLBACK = 'device'


def sanitize_device(name):
    """端末名を、ファイル名に使える形（小文字の英数字とハイフンだけ・24文字まで）にする。空になるときは空文字。"""
    text = re.sub(r'[^a-z0-9]+', '-', str(name or '').strip().lower()).strip('-')
    return text[:DEVICE_MAX].strip('-')


def device():
    """この端末の名前。環境変数 WORK_AGENT_DEVICE > 設定の device > ホスト名。どれも使えなければ "device"。"""
    candidates = [os.environ.get('WORK_AGENT_DEVICE'), load().get('device')]
    try:
        candidates.append(socket.gethostname().split('.')[0])
    except OSError:
        pass
    for value in candidates:
        if isinstance(value, str) and sanitize_device(value):
            return sanitize_device(value)
    return DEVICE_FALLBACK


def _service_name(value):
    return value.strip().lower().replace('_', '-').replace(' ', '-') if isinstance(value, str) else ''


def services():
    """接続先 {'chat': [...], 'mail': [...], 'calendar': [...]}。未設定の種類は空のリスト。"""
    configured = load().get('services')
    configured = configured if isinstance(configured, dict) else {}
    result = {}
    for kind, default in DEFAULT_SERVICES.items():
        value = configured.get(kind)
        names = [_service_name(v) for v in (value if isinstance(value, list) else [value])]
        result[kind] = [n for n in names if n] or list(default)
    return result


def require_service(kind):
    """kind（chat・mail・calendar）の接続先の名前のリスト。未設定なら ServicesNotSet で案内して止まる。"""
    if kind not in DEFAULT_SERVICES:
        raise KeyError(kind)
    names = services()[kind]
    if not names:
        raise ServicesNotSet(kind)
    return names


def display_name(name):
    name = _service_name(name)
    return DISPLAY_NAMES.get(name) or name


def calendar_url():
    """予定を開くページのURL。設定の calendar_url、無ければ接続先ごとの既定（無ければ None）。"""
    url = load().get('calendar_url')
    if isinstance(url, str) and url.startswith(('http://', 'https://')):
        return url
    names = services()['calendar']
    return CALENDAR_URLS.get(names[0]) if names else None
