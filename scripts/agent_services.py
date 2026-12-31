"""接続先（services: チャット・メール・予定）を読む共通モジュール（このプラグインだけのもの）。

置き場（paths）は agent_paths.py。

- 接続先（services）: 設定の "services" に chat・mail・calendar を書く（例: {"chat": "slack", "mail": "outlook",
  "calendar": "google-calendar"}）。値は名前の文字列か、その配列。既定は未設定（""）。
"""
import work_config

# 接続先の種類ごとの既定は「未設定」（空）。名前は小文字・ハイフン区切り。
DEFAULT_SERVICES = {'chat': [], 'mail': [], 'calendar': []}
# 初回設定（setup.py --chat --mail --calendar）で選べる名前
SERVICE_CHOICES = {
    'chat': ('slack', 'google-chat', 'teams'),
    'mail': ('gmail', 'outlook'),
    'calendar': ('google-calendar', 'outlook'),
}
SERVICE_KINDS_JA = {'chat': 'チャット', 'mail': 'メール', 'calendar': '予定'}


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
