"""記憶フォルダの中の置き場（paths）を決める共通モジュール（このプラグインだけのもの）。

記憶の部分（work_config.py など、one-memory から写したもの）は、記憶フォルダの場所・入口・端末の名前までを持つ。
ここは、それに加えて、このプラグインの仕事の道具（タスク・予定・資格学習など）が使う置き場だけを持つ。
接続先（services）は agent_services.py。旧い名前 agent_config.py は、両方を再公開する薄い互換の入口（docs/compat.md）。

- 記憶フォルダの中の置き場（paths）: 設定に書いたものが最優先。書いていないときは新しい既定（work/・tasks.md・.agent/）。
- 業務フォルダ（business_root）: 設定の paths.business_root が先。無ければ vault_names.business_folder（one-memory）に任せる（表のキー business → ラベルの言葉からの推定 → work）。
"""
import os
from pathlib import Path

import vault_names
import work_config
from work_config import VaultNotConfigured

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
            # 置き場の決め方は one-memory の vault_names.business_folder（キー business → ラベルの推定 → work）。
            # 設定の paths.business_root は、上で先に返している（memory_extension.business_root も同じ値を差し込み口で返す）
            return vault_names.business_folder(root, names)
    return new


def exam_records(vault=None):
    vault = Path(vault or work_config.vault_path())
    return vault / rel('exam_records', vault)
