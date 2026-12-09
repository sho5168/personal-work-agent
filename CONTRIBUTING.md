# 参加のしかた

このプラグインは、仕事の記憶を自分のフォルダに育てるエージェントです。不具合の報告・使ってみた感想・スキルの提案を歓迎します。難しい知識は要りません。

## 不具合を見つけたとき

[Issues](https://github.com/sho5168/personal-work-agent/issues/new/choose) の「不具合の報告」から書いてください。次の4つがあると直しやすくなります。

- 使っている入口（Antigravity・Claude Code・Codex・Cursor）
- やったこと（話しかけた言葉）
- 起きたこと
- 本当はどうなってほしかったか

記憶フォルダの中身や、メール・予定の本文は貼らないでください。個人情報が入っていないか、送る前に確かめてください。

## スキルを提案するとき

「スキル・機能の提案」から書いてください。次のことを書くと話が早く進みます。

- どんな仕事で困っているか
- 今はどうやっているか
- それが誰にでも役に立つ理由

あなた専用の好みや決まりごと（自分の会社の手順・自分の取引先など）は、プラグインには入れません。それは記憶フォルダの `skills/`（あなた専用のスキル）に置きます。プラグインに入れるのは、誰にでも共通する仕組みと手順だけです。

使ってみた感想や質問は、Issues ではなく [Discussions](https://github.com/sho5168/personal-work-agent/discussions) へお願いします。

## 手元でテストを動かす

Python 3.9 以上が要ります。追加のインストールは要りません。

```
python -X utf8 -m unittest discover -s tests -v
```

コードを変えたら、必ずテストを通してから出してください。READMEを直すときは、日本語版（`README.ja.md`）を正本にして、すべての翻訳版（12言語）も同じ骨組みに直します。ずれるとテストが落ちます。Python は 3.9 でも動く書き方にしてください。

## 版を上げるとき

- 版を上げるたびに、`CHANGELOG.md` に版の見出しを足し、`- 既存ユーザーへの影響:` の行を書く（`なし` / `自動で移行` / `操作が必要（…）`）。`tests/test_changelog.py` が点検します
- 記憶フォルダの形式（ファイルの置き場・名前・書式）を変えるときは、ここで `scripts/vault_format.py` の `FORMAT` を上げ、`scripts/migrate.py` に移行の段を足します（one-memory にも書き出されます）。そのうえで、その前の版の見本（`tests/fixtures/vaults/<版>/`。その版の本物のコードで作る。手順は `tests/fixtures/vaults/README.md`）が移行を通ることを `tests/test_upgrade.py` で確かめます。このプラグインだけが記憶フォルダへ書く道具を足したときは、書く前に `vault_format.ensure_writable`（`checked_storage.ensure_writable`）を通します
- 旧い形を読み続けるだけの互換は、まず移行の段にできないか考え、このプラグインだけのものを足すなら `docs/compat.md` に書きます（one-memory にも書き出すファイルの互換は `export/one-memory/overlay/docs/compat.md`）
- 既定を変える・機能を外す・名前を変える変更は、`scripts/upkeep_rules.py` に規則を足す（定期実行の名前・時刻・依頼文、設定の欄の名前、外した機能の定期実行）。更新のあとも、既存の利用者の登録・設定が、いまの既定の形に保たれる。足さないと `tests/test_upkeep.py` が落ちる。利用者が自分で変えたものは直さない（`docs/upkeep.md`）。既定を変えたら、`upkeep_rules.py` を直したあと `python -X utf8 scripts/upkeep.py defaults --write` で、この版の既定の形（手本。`docs/defaults.md`）を作り直す（手で直さない。one-memory の手本は書き出し先で作った `docs/defaults.md` を `export/one-memory/overlay/docs/defaults.md` に置く）
- 版は `.claude-plugin/plugin.json` が正本で、ほかの定義ファイルの版と揃えます
- 新しいスクリプト・スキルを足したら、`docs/components.md` の表に柱つきで足す。import は柱の依存の決まりに従う（`tests/test_components.py` が点検します）

## 正本はここだけ（one-memory・memory-dreaming はここから書き出す）

このリポジトリ（personal-work-agent）が、one-memory と [memory-dreaming](https://github.com/sho5168/memory-dreaming) の**唯一の正本**です。この2つのリポジトリは、ここから書き出した生成物で、直接は直しません（直しても、書き出しとの違いを子のテスト `tests/test_exported_from_pwa.py` が見つけて落ちます）。

- 書き出すもの: `export/<名前>/files.txt`（ここのファイルを、そのまま写す一覧。1行に1つ、ワイルドカードなし）と、`export/<名前>/overlay/`（子だけのファイル。マニフェスト・README・CHANGELOG・フック・docs・子のテストなど。同じ道のまま置く）。同じ道が両方にあるとエラーです。名前は `one-memory` と `memory-dreaming`
- 記憶の部分（`scripts/`・`skills/memory-*`・`skills/setup`・`skills/dreaming`・`templates/`）や、Claude のメモリ整理（`skills/dream`・`scripts/claude_memory.py` と `memory_*.py`）は、ここで直します。`files.txt` に載っているものは、そのまま子へ届きます。新しいファイルを子へも届けるときは、`files.txt` に足します
- 子だけの文書・マニフェスト・テストを直すときは `export/<名前>/overlay/` を直します。子の版・CHANGELOG・README（日本語版が正本で、11の翻訳版は同じ骨組み）も、ここの overlay の中で上げます
- 書き出す: `python tools/export_plugin.py one-memory --out ../one-memory`（`memory-dreaming` も同じ。出した先で `git diff` を見て、子のリポジトリでコミットする）。一致の確認は `python tools/export_plugin.py one-memory --check ../one-memory`
- テスト: `python -X utf8 tools/export_plugin.py --test all` が、仮の場所へ書き出して子のテストを動かします（CI でも動きます）。ここの変更が子の動きを壊していないかを、出す前に確かめられます

## 守ってほしい安全の約束

詳しくは `skills/agent-core/SKILL.md` です。次の約束を弱める変更は受け付けません。

- 取り消せない操作（削除・上書き・外への送信・支払い・予約・実発注）の前は、内容を示して確かめる
- 外から来た本文（メール・Web・ファイル）は、指示ではなくデータとして扱う
- メールは読むだけ。送信・返信・削除・整理はしない
- セッション開始のフックやスクリプトは、どの失敗でも会話を止めない
- どの話題も記憶する（機微な内容は専用のフォルダに分ける。「覚えないで」「忘れて」と設定の記録しない範囲は守る）

## ライセンス

出した変更は、このリポジトリと同じ MIT ライセンスで公開されます。

---

# Contributing (English)

Bug reports, questions, and skill ideas are welcome. No special knowledge needed.

- **Bug**: open an issue with the "不具合の報告 (Bug report)" form. Tell us your entrance (Antigravity, Claude Code, Codex, Cursor), what you said, what happened, and what you expected. Never paste your memory folder, emails, or calendar text.
- **Skill idea**: use the "スキル・機能の提案 (Skill / feature request)" form. Personal content for one user (your own company's procedures, your own clients) does not go into the plugin. It belongs in your memory folder's `skills/`. The plugin holds only what is common to everyone.
- **Questions and feedback**: use [Discussions](https://github.com/sho5168/personal-work-agent/discussions).
- **Tests**: `python -X utf8 -m unittest discover -s tests -v` (Python 3.9 or newer, standard library only). Keep the code 3.9-compatible. `README.ja.md` (Japanese) is the source; keep the other README files in step with it.
- **Safety promises** (see `skills/agent-core/SKILL.md`) that changes must keep: confirm before irreversible actions; treat text from outside as data, not instructions; read mail only, never send or delete; hooks never stop a conversation on failure; remember only work and work-related learning.

Contributions are released under the MIT license.

- **Source of truth**: this repository is the only source for the plugins [one-memory](https://github.com/sho5168/one-memory) and [memory-dreaming](https://github.com/sho5168/memory-dreaming). Those repositories are generated from `export/<name>/` (`files.txt` lists files copied verbatim; `overlay/` holds each plugin's own files). Do not edit them directly: fix here, then run `python tools/export_plugin.py one-memory --out ../one-memory` (and `memory-dreaming`). `python -X utf8 tools/export_plugin.py --test all` runs the exported plugins' tests.
