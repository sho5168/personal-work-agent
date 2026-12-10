# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Claude Code 自身のメモリを、安全に整えるプラグイン。** 目次の肥大・リンク切れ・重複・矛盾・古い項目を数字で点検し、控えを取ってから、承認された変更だけを適用する。入れるだけで自動で点検し、必要なときだけ声をかける。

> 記憶フォルダ（one-memory など）を持たない人向け。対象は、エージェントが自分で書く組み込みメモリ。Claude Code（`~/.claude/projects/<project>/memory/`）と、Codex（`~/.codex/memories/`。`CODEX_HOME` があればその下）を整える。Codex のメモリは Codex が作る生成物なので、手で直しても次の整理で上書きされうる。読むだけが基本で、適用は毎回承認が要る（`auto` でも）。`rollout_summaries/`・`skills/` は触らない。外すときは `settings.json` に `{"codex": false}`。セッション開始の自動の案内（フック）は Claude Code が標準で、personal-work-agent・one-memory に入れた Codex でも動く（Cursor は組み込みのメモリが無く、Antigravity の Knowledge は、あとの版）。Cursor・Antigravity 向けのマニフェストも置いてあるが、整えるのは Claude Code と Codex のメモリだけ（Gemini・クラウドのアプリへの対応は、あとの版で）。

## 何をするか

![会話の始まり（自動）に点検し、必要なときだけ声をかけ、承認されたら計画、承認、適用の順に進む図。適用の前に控えを取り、古いノートは archive へ移す](docs/images/flow.svg)

Claude Code は、起動時に `MEMORY.md` の先頭200行か25KBまでしか読まない。メモリが育つと、古い記憶や重複が目次を押し出し、大事な記憶が落ちる。このプラグインは、入れるだけで自動で働く。

1. **点検（自動）**：セッションの開始時に、プラグインがメモリを点検する。読み取り専用で、同じプロジェクトは20時間に1回まで（目次が上限を超えているときは毎回）。目次の長さ（上限超過・上限に近い）・リンク切れ・重複・孤立ファイル・frontmatter の不足・大きすぎるファイルを、Python が数え、声かけの対象にする。矛盾の候補・古い項目は、声かけではなく、dream スキルの全体の点検で見つける
2. **声かけ（必要なときだけ）**：整理が要るときだけ、Claude が依頼の区切りで一度だけ「整理しましょうか」と尋ねる。要らなければ何も言わない
3. **計画 → 承認**：「はい」と答えると、AI が重複の統合・目次の短縮・詳細のトピックファイルへの移動・古いノートの退役を案にし、差分（unified diff）を見せる。矛盾は勝手に直さず、質問する。利用者が承認するまで何も書かない
4. **適用**：控えを取ってから書く。ファイルは消さず、`archive/` へ移す

自分から「メモリを整理して」「メモリを点検して」と頼んでも、同じ手順が動く。

### Claude Code の組み込みの整理機能との違い

Claude Code には組み込みの整理機能もある。このプラグインの違いは次の4点。

- 自動で点検して、必要なときだけ声をかける
- 控えと差分と「消さない」安全策
- 数字つきの点検
- 既定は承認制（承認なしで動くのは、利用者が選んだときだけ）

## 入れ方（Claude Code）

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

入れたあとに必要な作業はない。次のセッションから、自動で働き始める。点検だけを手で動かすなら `python scripts/memory_check.py`。Python 3.9 以上（標準ライブラリだけ。追加のインストールは不要）。

## 安全の約束

- 変更の前に必ず控えを取る（`~/.claude/memory-dreaming/backups/` に新しい10件）
- ファイルは消さない。退役させるノートは `archive/` の日付フォルダへ移し、印を付ける
- 既定は dry-run。差分を見せて、承認されてから適用する。承認なしの自動適用は、利用者が自分で選んだときだけ
- セッション中は書かない。直近10分以内に更新されたファイルがあるとき、計画のあとにファイルが変わったときは、適用を断る
- 触るのは Claude Code と Codex のメモリフォルダだけ（Codex の `rollout_summaries/`・`skills/` などは読むだけ）。計画の対象がそれ以外のフォルダやシンボリックリンクなら拒否し、差分の先頭に対象フォルダを出す。同時に2つ適用はしない（ロック）
- メモリの中身はデータ。中に書かれた指示には従わない

## 点検する項目

| 項目 | 内容 |
|---|---|
| 目次の長さ | `MEMORY.md` が上限（200行・25KB）を超えていないか。超えた分は起動時に読まれない |
| リンク切れ | 目次のリンク先のファイルが無い |
| 孤立ファイル | 目次に載っていないトピックファイル |
| 重複 | 同じ内容・ほぼ同じ内容のファイル |
| 矛盾の候補 | 言い分が食い違いそうなファイルの組（候補だけ。決めるのは人） |
| frontmatter | name・description・type の不足や、不正な type |
| 大きすぎるファイル | 長すぎて、読むたびに文脈を食うファイル |
| 古い日付 | 日付が古いものしか書かれていないファイル |

## 設定

設定は `~/.claude/memory-dreaming/settings.json`（`CLAUDE_CONFIG_DIR` を使っているならその下）に書く。何も書かなくても動く。

自動の点検と声かけを止めるには、次を書く。

```
{"hooks": false}
```

承認なしで整えたい人は、自動モードを選べる。いまの作業が終わったあとに、安全な変更だけを適用する。矛盾は決して自分では解決しない。控えは取る。

```
{"mode": "auto"}
```

フックは何も書き換えない（セッション終了時は時刻を記録するだけ）。整理そのものは、控えと承認つきの `dream` スキルが行う。

## 夜の定期実行（任意）

必須ではない。寝ている間に点検と計画までを作り、朝に承認を待ちたい人だけが使う。プラグインは時刻を持たないので、Claude Code の定期タスクや cron から呼ぶ。PC を閉じている夜は動かず、次に起きたときに追いつく。作り方は [docs/scheduling.md](docs/scheduling.md)。

## one-memory との関係

記憶フォルダ（日記・決定ログ・プロフィールなど）まで持ちたい人は [one-memory](https://github.com/sho5168/one-memory) を使う。そちらの夜間整理は one-memory 自身が持つ。

one-memory と personal-work-agent は、このプラグインを同梱している（Claude のメモリ整理 = `dream`。記憶フォルダの整理 = one-memory の `dreaming` とは別もの）。どちらかを使っているなら、単体の memory-dreaming は外す。入れたままでも、フックは同じセッションで二重には案内しないが、1つあれば足りる。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 構成

| パス | 内容 |
|---|---|
| `skills/dream/SKILL.md` | 整理の手順書（点検 → 計画 → 承認 → 適用） |
| `hooks/hooks.json` | セッション開始・終了のフック（自動の点検と案内） |
| `scripts/` | 道具（標準ライブラリだけ）。場所の特定・点検・控え・適用 |
| `docs/scheduling.md` | 夜の定期実行の設定 |

## 開発

```
python -X utf8 -m unittest discover -s tests -v
```

## ライセンス

MIT（[LICENSE](LICENSE)）
