"""利用者ごとの設定（保管庫の場所・フォルダ名・活動の分類）を読む共通モジュール。

設定の優先順位: 環境変数 > 設定ファイル（JSON）> 既定値。
- 設定ファイル: 環境変数 WORK_AGENT_CONFIG のパス。無ければ ~/.work-agent/config.json（あれば）。
- 保管庫: 環境変数 WORK_AGENT_VAULT、または設定ファイルの "vault"。どちらも無いときは既定の場所を決めずに
  VaultNotConfigured で止まる（初回設定: python -X utf8 scripts/setup.py、または setup 手順書）。
- 保管庫がクラウドドライブにあり、コネクタ経由でしか読み書きできないときは、設定に "vault_access": "connector" と
  "vault_hint"（場所の説明。例: "Google Drive の PersonalAgent/"）を書く（scripts/setup.py --connector で書ける）。
  このときスクリプトはローカルのフォルダを持たないので vault_path() は VaultNotConfigured になる。
- 雛形は examples/config.example.json。書いた項目だけが既定値を上書きする。"font"（日本語フォントのファイル）も置ける。
- 実行環境（host）: 環境変数 WORK_AGENT_HOST、または設定の "host"（"claude-code" か "codex"。既定は claude-code）。
  会話の記録・経過時間・導入済みプラグインの場所・予定の取得は scripts/work_host.py がこの値で切り替える。
- 接続先（services）: 設定の "services" に chat・mail・calendar を書く（例: {"chat": "slack", "mail": "outlook",
  "calendar": "google-calendar"}）。値は名前の文字列か、その配列。既定は slack・outlook・outlook。
"""
import json
import os
import sys
from pathlib import Path

# 既定値（キー名の意味は examples/config.example.json を参照）。保管庫からの相対パス。
DEFAULT_PATHS = {
    'business_root': '業務',
    'task_list': '業務/タスク管理/タスク一覧.md',
    'activity_notes': '業務/活動報告/共通/履歴',
    'exam_records': '業務/資格試験/共通/履歴/学習データ',
    'task_backups': '添付/タスク管理/バックアップ',
    'memory_backups': '添付/記憶管理/バックアップ',
    'memory_batch': '添付/記憶管理/一括保存',
    'memory_review': '添付/記憶整理',
    'memory_search': '添付/記憶検索',
    'activity_data': '添付/活動報告/活動時間',
    'calendar_events': '添付/タスク管理/予定.json',
}

HOSTS = ('claude-code', 'codex')
DEFAULT_HOST = 'claude-code'

# 接続先の種類ごとの既定（名前は小文字・ハイフン区切り。例: slack・google-chat・outlook・gmail・google-calendar）。
DEFAULT_SERVICES = {'chat': ['slack'], 'mail': ['outlook'], 'calendar': ['outlook']}
DISPLAY_NAMES = {
    'slack': 'Slack', 'teams': 'Teams', 'google-chat': 'Google Chat', 'outlook': 'Outlook', 'gmail': 'Gmail',
    'google-calendar': 'Google カレンダー', 'zoom': 'Zoom',
}
CALENDAR_URLS = {
    'outlook': 'https://outlook.office.com/calendar/',
    'google-calendar': 'https://calendar.google.com/calendar/',
}

# 活動の分類（最後の1件は、どれにも当てはまらない活動の受け皿）。name は案件名と照合する。
DEFAULT_GROUPS = [
    {'name': '点検', 'short': '点検', 'color': '#3378C4'},
    {'name': '運用', 'short': '運用', 'color': '#159A8C'},
    {'name': '開発', 'short': '開発', 'color': '#D79525'},
    {'name': '案件A', 'short': '案件A', 'color': '#9363B8'},
    {'name': '学習', 'short': '学習', 'color': '#568B45'},
    {'name': '案件B', 'short': '案件B', 'color': '#D46862'},
    {'name': '連絡', 'short': '連絡', 'color': '#55869C'},
    {'name': 'その他', 'short': 'その他', 'color': '#8B919B'},
]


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


SETUP_HINT = ('保管庫の場所がまだ決まっていません。初回設定を行ってください: '
              'python -X utf8 scripts/setup.py（または setup 手順書）。'
              '環境変数 WORK_AGENT_VAULT か、設定ファイルの "vault" でも指定できます。')


CONNECTOR_HINT = ('保管庫はコネクタ経由で読み書きする設定です（設定の vault_access）。このスクリプトはローカルのフォルダが要ります。'
                  '手順書（memory-index・dreaming など）の側で扱ってください。')


class VaultNotConfigured(RuntimeError):
    """保管庫の場所が環境変数にも設定ファイルにも無いとき。"""

    def __init__(self, message=SETUP_HINT):
        super().__init__(message)


class UnsetPath(os.PathLike):
    """保管庫が未設定のときの代わりの値。読み込みだけなら通り、パスとして使った時点で VaultNotConfigured になる。"""

    def __init__(self, error=None):
        self.error = error or VaultNotConfigured()

    def __fspath__(self):
        raise self.error

    def __truediv__(self, other):
        raise self.error

    def __str__(self):
        return '<保管庫が未設定>'

    __repr__ = __str__


def friendly_errors():
    """コマンドの入口で呼ぶ。保管庫が未設定のときは、トレースバックなしで案内だけを出して止まる。"""
    previous = sys.excepthook

    def hook(kind, value, trace):
        if isinstance(value, VaultNotConfigured):
            sys.stderr.write(str(value) + '\n')
            raise SystemExit(2)
        previous(kind, value, trace)
    sys.excepthook = hook


def vault_path(home=None):
    """保管庫のフォルダ。環境変数 > 設定ファイルの "vault"。無ければ VaultNotConfigured（既定の場所は持たない）。"""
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
    """保管庫の読み書きの方法。"connector"（コネクタ経由）か "local"（ローカルのフォルダ。既定）。"""
    value = load().get('vault_access')
    return 'connector' if isinstance(value, str) and value.strip().lower() == 'connector' else 'local'


def vault_hint():
    """コネクタ経由の保管庫の場所の説明（無ければ空文字）。"""
    value = load().get('vault_hint')
    return value.strip() if isinstance(value, str) else ''


def rel(key):
    """保管庫からの相対パス（文字列、/区切り）。"""
    if key not in DEFAULT_PATHS:
        raise KeyError(key)
    value = (load().get('paths') or {}).get(key)
    return value if isinstance(value, str) and value.strip() else DEFAULT_PATHS[key]


def groups():
    """活動の分類 [{name, short, color}]。設定が不正なら既定値。"""
    items = load().get('activity_groups')
    if (isinstance(items, list) and 2 <= len(items) <= len(DEFAULT_GROUPS) + 8
            and all(isinstance(g, dict) and isinstance(g.get('name'), str) and g['name'].strip() for g in items)):
        return [{'name': g['name'], 'short': g.get('short') or g['name'],
                 'color': g.get('color') or DEFAULT_GROUPS[i % len(DEFAULT_GROUPS)]['color']}
                for i, g in enumerate(items)]
    return [dict(g) for g in DEFAULT_GROUPS]


def exam_records(vault=None):
    return Path(vault or vault_path()) / rel('exam_records')


def host():
    """実行環境の名前（claude-code か codex）。環境変数 WORK_AGENT_HOST > 設定の host > 既定。"""
    value = os.environ.get('WORK_AGENT_HOST') or load().get('host') or DEFAULT_HOST
    value = str(value).strip().lower().replace('_', '-').replace(' ', '-')
    if value not in HOSTS:
        raise ValueError('host には %s のどちらかを指定してください（指定値: %s）' % (' か '.join(HOSTS), value))
    return value


def _service_name(value):
    return value.strip().lower().replace('_', '-').replace(' ', '-') if isinstance(value, str) else ''


def services():
    """接続先 {'chat': [...], 'mail': [...], 'calendar': [...]}。設定が無い・不正な種類は既定値。"""
    configured = load().get('services')
    configured = configured if isinstance(configured, dict) else {}
    result = {}
    for kind, default in DEFAULT_SERVICES.items():
        value = configured.get(kind)
        names = [_service_name(v) for v in (value if isinstance(value, list) else [value])]
        result[kind] = [n for n in names if n] or list(default)
    return result


def display_name(name):
    name = _service_name(name)
    return DISPLAY_NAMES.get(name) or name


def watch_sources():
    """確認ログ・タスク画面が受け付ける source 名（設定の接続先。既存の slack・outlook は常に受け付ける）。"""
    configured = services()
    chat = list(dict.fromkeys([*configured['chat'], 'slack']))
    mail = list(dict.fromkeys([*configured['mail'], 'outlook']))
    return {'chat': chat, 'mail': mail, 'all': [*chat, *mail]}


def calendar_url():
    """予定を開くページのURL。設定の calendar_url、無ければ接続先ごとの既定（無ければ None）。"""
    url = load().get('calendar_url')
    if isinstance(url, str) and url.startswith(('http://', 'https://')):
        return url
    return CALENDAR_URLS.get(services()['calendar'][0])
