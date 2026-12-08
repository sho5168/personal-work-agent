"""このプラグイン（personal-work-agent）の設定を読む共通モジュール: 記憶フォルダの中の置き場（paths）と、接続先（services）。

記憶の部分（work_config.py など、one-memory から写したもの）は、記憶フォルダの場所・入口・端末の名前までを持つ。
ここは、それに加えて、このプラグインの仕事の道具（タスク・予定・資格学習など）が使う設定だけを持つ。

- 接続先（services）: 設定の "services" に chat・mail・calendar を書く（例: {"chat": "slack", "mail": "outlook",
  "calendar": "google-calendar"}）。値は名前の文字列か、その配列。既定は未設定（""）。未設定の接続先が要る道具は、
  「接続先が未設定です。…」と案内して止まる（ServicesNotSet）。
- 記憶フォルダの中の置き場（paths）: 設定に書いたものが最優先。書いていないときは新しい既定（work/・tasks.md・.agent/）。
"""
import os
import re
from pathlib import Path

import vault_names
import work_config
from work_config import FriendlyError, VaultNotConfigured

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


def _vault_or_none(vault=None):
    if isinstance(vault, UnsetPath):
        return None
    if vault is not None:
        return Path(vault)
    try:
        return work_config.vault_path()
    except VaultNotConfigured:
        return None


def rel(key, vault=None):
    """記憶フォルダからの相対パス（文字列、/区切り）。

    優先順位: 設定の paths > 記憶フォルダの設定ファイル（タスク管理ファイルの実名・仕事のフォルダ）> 新しい既定。
    vault を省くと設定の記憶フォルダを見る（決まらないときは新しい既定）。
    """
    if key not in DEFAULT_PATHS:
        raise KeyError(key)
    explicit = (work_config.load().get('paths') or {}).get(key)
    # 旧い雛形が既定値をそのまま書いていたため、既定値と同じ値は「未指定」とみなす
    if isinstance(explicit, str) and explicit.strip() and explicit != DEFAULT_PATHS[key]:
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
            # 「案件・業務」の行を先に探し、無ければ「仕事」の行。既定の表の「仕事の進め方・好み・関わる人 | profile/」を
            # 業務フォルダと取り違えないように、本人のこと（進め方・好み・人）の行は後回しにする
            rows = names.get('theme_rows') or []
            for pattern in (r'案件|業務|work', r'仕事'):
                hit = [f for label, f in rows if re.search(pattern, label, re.I) and not re.search(r'進め方|好み|価値観|習慣|本人|人', label)]
                hit = hit or [f for label, f in rows if re.search(pattern, label, re.I)]
                if hit:
                    new = hit[0][0]
                    break
    return new


def exam_records(vault=None):
    vault = Path(vault or work_config.vault_path())
    return vault / rel('exam_records', vault)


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
