"""旧い名前の互換の入口（docs/compat.md）。中身は agent_paths.py（記憶フォルダの中の置き場）と
agent_services.py（接続先）に分けた。これまでの `import agent_config` で使えた名前は、すべて同じものを再公開する。
新しく書くコードは、置き場は agent_paths、接続先は agent_services から読む。
"""
from work_config import FriendlyError, VaultNotConfigured  # noqa: F401
from agent_paths import (  # noqa: F401
    DEFAULT_PATHS, LEGACY_UNDER_BUSINESS, UNDER_BUSINESS, UnsetPath, _vault_or_none, exam_records, rel,
)
from agent_services import (  # noqa: F401
    CALENDAR_URLS, DEFAULT_SERVICES, DISPLAY_NAMES, SERVICE_CHOICES, SERVICE_KINDS_JA, SERVICES_NOT_SET,
    ServicesNotSet, _service_name, calendar_url, display_name, require_service, services,
)
