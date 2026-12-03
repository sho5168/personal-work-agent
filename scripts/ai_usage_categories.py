"""AI利用の分類（週次のAI利用の図 ai_usage.py が使う、このプラグインだけの分類の部品）。標準ライブラリだけ。

分類のキーワード・設定の節の読み取り・帯の作り方は、記憶の部分の usage_categories.py（one-memory から写したもの）が持つ。
設定の節は「ログの分類（log-categories）」。旧い見出し「AI利用の分類（ai-usage）」の節も、新しい節が無いときは usage_categories が読む。
ここは、図のための分だけを足す: 並べる順・定期実行の行の分類（自動）・日記の行の（分類）として認める名前。
"""
from usage_categories import DEFAULT_RULES, OTHER, PRIVATE

DEFAULT_ORDER = [name for name, _ in DEFAULT_RULES] + [OTHER]
AUTOMATED = '自動'          # 定期実行の行につける分類（数えない）


def known_categories(user_rules=None, uncounted=None):
    """日記の行の（分類）として認める名前。既定・利用者の分類・数えない分類・プライベート・自動。"""
    names = set(DEFAULT_ORDER) | {PRIVATE, AUTOMATED}
    names.update(name for name, _ in (user_rules or []))
    names.update(uncounted or [])
    return names
