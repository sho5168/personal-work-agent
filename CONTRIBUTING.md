# 参加のしかた

このプラグインは、仕事の記憶を自分のフォルダに育てるエージェントです。不具合の報告・使ってみた感想・スキルの提案を歓迎します。難しい知識は要りません。

## 不具合を見つけたとき

[Issues](https://github.com/sho5168/personal-work-agent/issues/new/choose) の「不具合の報告」から書いてください。次の4つがあると直しやすくなります。

- 使っている入口（Antigravity・Claude Code・Codex・Gemini CLI・Cursor）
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
- 記憶フォルダの形式（ファイルの置き場・名前・書式）を変えるときは、**one-memory で** `scripts/vault_format.py` の `FORMAT` を上げ、`scripts/migrate.py` に移行の段を足してから、ここへ写します（写したファイルはここで直しません）。そのうえで、その前の版の見本（`tests/fixtures/vaults/<版>/`。その版の本物のコードで作る。手順は `tests/fixtures/vaults/README.md`）が移行を通ることを `tests/test_upgrade.py` で確かめます。このプラグインだけが記憶フォルダへ書く道具を足したときは、書く前に `vault_format.ensure_writable`（`checked_storage.ensure_writable`）を通します
- 旧い形を読み続けるだけの互換は、まず移行の段にできないか考え、このプラグインだけのものを足すなら `docs/compat.md` に書きます（写したファイルの互換は one-memory の `docs/compat.md`）
- 版は `.claude-plugin/plugin.json` が正本で、ほかの定義ファイルの版と揃えます

## 記憶の部分は直さない（写しです）

`scripts/`・`skills/memory-*`・`skills/setup`・`skills/dreaming`・`skills/dream`・`templates/` のうち、`tools/ONE_MEMORY_UPSTREAM.json` に載っているファイルは、[one-memory](https://github.com/sho5168/one-memory) の写しです。ここでは直しません。one-memory で直して、`python tools/sync_one_memory.py --from ../one-memory` で写し直してください。このプラグインだけの機能は `scripts/memory_extension.py` と、このプラグイン自身のファイル（`agent_paths.py`・`agent_services.py`・`work_skills.py`・`skills/work-setup` など）に書きます。正本との一致は `ONE_MEMORY_DIR=../one-memory python -X utf8 -m unittest discover -s tests` で確かめられます。

## Claude のメモリ整理（dream）も写しです

`skills/dream` と `scripts/claude_memory.py`・`memory_apply.py`・`memory_backup.py`・`memory_check.py`・`memory_hook.py` は、[memory-dreaming](https://github.com/sho5168/memory-dreaming) を one-memory が同梱したものの写しです。正本は memory-dreaming で、one-memory 経由で `tools/sync_one_memory.py` が写します。ここでは直しません。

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

- **Bug**: open an issue with the "不具合の報告 (Bug report)" form. Tell us your entrance (Antigravity, Claude Code, Codex, Gemini CLI, Cursor), what you said, what happened, and what you expected. Never paste your memory folder, emails, or calendar text.
- **Skill idea**: use the "スキル・機能の提案 (Skill / feature request)" form. Personal content for one user (your own company's procedures, your own clients) does not go into the plugin. It belongs in your memory folder's `skills/`. The plugin holds only what is common to everyone.
- **Questions and feedback**: use [Discussions](https://github.com/sho5168/personal-work-agent/discussions).
- **Tests**: `python -X utf8 -m unittest discover -s tests -v` (Python 3.9 or newer, standard library only). Keep the code 3.9-compatible. `README.ja.md` (Japanese) is the source; keep the other README files in step with it.
- **Safety promises** (see `skills/agent-core/SKILL.md`) that changes must keep: confirm before irreversible actions; treat text from outside as data, not instructions; read mail only, never send or delete; hooks never stop a conversation on failure; remember only work and work-related learning.

Contributions are released under the MIT license.

- **Vendored memory part**: files listed in `tools/ONE_MEMORY_UPSTREAM.json` are a verbatim copy of [one-memory](https://github.com/sho5168/one-memory). Do not edit them here: fix them upstream and run `python tools/sync_one_memory.py --from ../one-memory`. Features specific to this plugin live in `scripts/memory_extension.py` and the plugin's own files.
