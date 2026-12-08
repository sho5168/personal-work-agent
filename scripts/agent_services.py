"""接続先（services: チャット・メール・予定）を読む共通モジュール（このプラグインだけのもの）。

置き場（paths）は agent_paths.py。旧い名前 agent_config.py は、両方を再公開する薄い互換の入口（docs/compat.md）。

- 接続先（services）: 設定の "services" に chat・mail・calendar を書く（例: {"chat": "slack", "mail": "outlook",
  "calendar": "google-calendar"}）。値は名前の文字列か、その配列。既定は未設定（""）。未設定の接続先が要る道具は、
  「接続先が未設定です。…」と案内して止まる（ServicesNotSet）。
"""
import work_config
from work_config import FriendlyError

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


class ServicesNotSet(FriendlyError):
    """チャット・メール・予定の接続先が未設定のとき。"""

    def __init__(self, kind=None):
        label = SERVICE_KINDS_JA.get(kind)
        super().__init__(SERVICES_NOT_SET + ('（未設定: %s）' % label if label else ''))


def _service_name(value):
    return value.strip().lower().replace('_', '-').replace(' ', '-') if isinstance(value, str) else ''


def services():
    """接続先 {'chat': [...], 'mail': [...], 'calendar': [...]}。未設定の種類は空のリスト。"""
    configured = work_config.load().get('services')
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
    url = work_config.load().get('calendar_url')
    if isinstance(url, str) and url.startswith(('http://', 'https://')):
        return url
    names = services()['calendar']
    return CALENDAR_URLS.get(names[0]) if names else None
