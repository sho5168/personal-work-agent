"""記憶フォルダの中の置き場（paths）を決める共通モジュール（このプラグインだけのもの）。

記憶の部分（work_config.py など、one-memory から写したもの）は、記憶フォルダの場所・入口・端末の名前までを持つ。
ここは、それに加えて、このプラグインの仕事の道具（タスク・予定・資格学習など）が使う置き場だけを持つ。
接続先（services）は agent_services.py。旧い名前 agent_config.py は、両方を再公開する薄い互換の入口（docs/compat.md）。

- 記憶フォルダの中の置き場（paths）: 設定に書いたものが最優先。書いていないときは新しい既定（work/・tasks.md・.agent/）。
- 業務フォルダ（business_root）: 設定の表の「キー」の列（business）があればそれを使い、無い2列の表は、ラベルの言葉から推す。
"""
import os
import re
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
            # 表に「キー」の列があれば、キー business の行を使う（ラベルを変えた利用者でも決まる）
            keyed = vault_names.folder_for_key(names, 'business')
            if keyed:
                return keyed
            # 列が無い（旧い2列の表）ときは、ラベルの言葉から推す。「案件・業務」の行を先に探し、無ければ「仕事」の行。既定の表の「仕事の進め方・好み・関わる人 | profile/」を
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
