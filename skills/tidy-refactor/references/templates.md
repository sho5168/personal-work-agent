# 雛形

`techniques.md` で選んだ手法の分だけ使う。リポジトリに既にある文書・テストの形があれば、そちらに合わせる。

## 部品の地図（境界の明文化を選んだとき）

```markdown
# 部品の地図

## 層（または機能のまとまり）
| 名前 | 意味 | 使ってよい相手 |
|---|---|---|
| 入口 | 外から呼ばれる玄関 | すべて |
| 共通 | どこからも使う基礎部品 | 共通だけ |
| <機能A> | ... | 共通・<機能A> |

### 許す例外
| 使う側 | 使われる側 | 理由 |
|---|---|---|

## 部品
| 部品 | 層 | 役目（1文。「と」が要るなら分割を疑う） |
|---|---|---|
```

## 境界テスト（言語に仕組みが無いとき。Python の例）

```python
import ast
from pathlib import Path

def imports_of(path, local_names):
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):  # 関数の中の import も拾う
        if isinstance(node, ast.Import):
            found.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split('.')[0])
    return found & local_names

# 点検：表の抜け・二重・実在しない行・未知の層、決まりに反する依存（例外表にあるものは除く）
```

## 出力の約束の一覧（機械が読む出力を選んだとき）

```markdown
| 道具 | 版 | 何のため | 主なキー | 終了コード |
|---|---|---|---|---|
| `foo` | `foo/1` | ... | `items`・`version` | 0=成功、1=失敗、2=使い方の誤り |
```

## 変更履歴の1版

```markdown
## X.Y.Z
- 何を変えたか（変えなかったことも）
- 既存ユーザーへの影響: なし / 自動で移行 / 操作が必要（誰が・何を）
```

## 互換の一覧

```markdown
| 旧い形 | どこで読んでいるか | 入れた版 | 外す条件 |
|---|---|---|---|
```

## 撤去した CLI の入口

```text
$ old-command --flag
この機能は X.Y.Z で外しました。代わりに `new-command --list` を使ってください。   # stderr に1行
(exit 2)
```
