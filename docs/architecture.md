# 仕組み — 全体の形とパーツの役目

いまの仕様と守る約束は [`SPEC.md`](../SPEC.md)。ここには、パーツの意味と境界を書く（細部はコードとテスト、各手順書が正本）。部品の一覧と import の向きは `docs/components.md`。

## 全体の形

```
入口（チャットアプリ・CLI・スケジューラ）   … 交換できる。呼び出すだけ
        │
ハーネス（このプラグイン）                   … 手順書と小さなスクリプト
        │  読む・書く
利用者の記憶フォルダ（クラウドドライブ・ローカルのフォルダ）… 記憶と設定。所有者は利用者
        │
外の道具（メール・予定・チャット・専門モジュール） … 接続先は設定で選ぶ
```

- 入口は「起こす役」でしかない。手順書は入口の名前や仕様に依存しない
- 利用者ごとの違いは、記憶フォルダの設定ファイルだけで表す。プラグイン本体は誰にとっても同じ

## 入れ子（one-memory とは別のリポジトリ）

personal-work-agent（このプラグイン。外側）⊃ [one-memory](https://github.com/sho5168/one-memory)。one-memory は独立したリポジトリで、利用者は別々にダウンロードして使える。このプラグインは、記憶の部分（`scripts/` のうち one-memory と同系統のもの・`skills/` の `memory-core`・`memory-conventions`・`setup`・`dreaming`・雛形 `templates/`）を、自分の写しとして同梱する。写しは別々に保守する（書き出しの仕組みは無い）。2つのうち1つだけ入れる（重ねると `dreaming` が2つ並ぶ）。

このプラグインだけの機能は、共有の写しに書かず、このプラグイン自身のファイルに置き、`scripts/memory_extension.py` から差し込み口（契約は `docs/extension.md`）で差し込む。持つのは次の8つだけ。

1. 自作スキルの置き場（その入口の個人用スキルの置き場。記憶フォルダには置かない）: `scripts/work_skills.py`
2. 利用者のタスク管理ファイル（`tasks.md`。勝手に書き換えない）
3. 接続先（チャット・メール・予定。`services`）: `scripts/agent_services.py`、`setup.py --chat/--mail/--calendar`。記憶フォルダの中の置き場（`paths`）は `scripts/agent_paths.py`
4. AI利用の分類: `scripts/ai_usage_count.py`（並べる順・自動・認める名前）
5. 日記の不満・訂正の印（行の頭の `[不満] `・`[訂正] `）と、週1回のスキル提案（`skills/skill-proposal`）
6. 業務フォルダの上書き（設定の `paths.business_root`。差し込み口 `business_root`）。案件の想起（`scripts/recall_project.py`・`project_note_format.py`・`checked_storage.py`）は、0.26.0 から one-memory の写し（ここでは直さない）
7. フックの部品（差し込み口 `hook_components`）: セッション開始の案件の手順文（データの区切りの外）。フックの定義ファイル（`hooks/hooks.json`・`codex.json`・`cursor.json`・ルートの `hooks.json`）は、イベントごとに one-memory の `scripts/hook.py` を1つだけ呼ぶ。手で読むときは `hook.py session-start --host <入口> --print`（素の文。案件の手順文を先頭に付ける）
8. 業務ルール（記憶フォルダ直下の `business-rules.md`。利用者本人のもの。エージェントも スキル提案も書き換えない）: メールの送信・予定の登録／変更／削除・取り消せない操作・タスク管理ファイルの例外を書く。セッション開始で必ず読み込み（差し込み口 `rules_sections`。読む部品は `scripts/business_rules.py`）、見出しに（guard）が付いた節は、道具を使う直前の点検（`scripts/business_guard.py`。`hook.py pre-tool`。Claude Code・Codex の `PreToolUse`、Cursor の `beforeMCPExecution`。Antigravity には無い）も読む。点検は手すりで、安全の境界のすべてではない（どの失敗でも通す）。旧い設定ファイルの4つの節からの引き継ぎは移行の段 `0005-business-rules`。別に、応答の終わりの点検（`scripts/source_check.py`。`hook.py stop`。Claude Code・Codex の `Stop`）が、Web を調べた答えに出典も「未確認」も無いとき、1回だけ差し戻す（これも手すり）

仕事のエージェント向けの追加の設定は `skills/work-setup`（記憶の `setup` のあとに続けて行う）、役割と約束は `skills/agent-core`（記憶の土台 `memory-core` に足す分だけ）が持つ。

## パーツ

| パーツ | どこにあるか | 何のためにあるか |
|---|---|---|
| 基本の行動 | `skills/agent-core` | どの会話でも守る、エージェントの人格と約束の土台。口調、予定・メールの権限の境界、勝手に変えないもの、専門モジュールの呼び方だけを持つ（機能ごとの詳しい手順は、それぞれの手順書が持つ） |
| 記憶の作法 | `skills/memory-conventions` | 記憶を、どこに・どう書き・どの順に読むかの唯一の決まり。ほかの記憶の手順はすべてこれに従う |
| 記憶の手順 | `skills/memory-conventions`（目次の作り方）・`dreaming`、`scripts/vault_check.py`・`decisions_rollover.py`・`ledger_fold.py` | 目次を保ち、記憶整理で日々の記録を長期の記憶へ移す |
| 専用のスキル | `scripts/work_skills.py`、`skills/skill-proposal`・`skill-template` | 利用者専用のスキルは、そのPCのスキルの置き場に置く（プラグインにも記憶フォルダにも置かない） |
| 記憶のエンジン | `scripts/memory_boot.py`・`memory_append.py`・`memory_compile.py`・`memory_recall.py`・`diary_backfill.py`・`ledger.py`、`hooks/`、`skills/memory-conventions`・`dreaming` | 会話を記憶に変える流れ。読む（セッション開始で自動。Claude Code ではプラグインの `hooks/hooks.json` の SessionStart フックが行う。フックが働かない入口では、エージェントが自分で読む）→ 書く（会話中にその場で）→ 拾い直す（夜間・朝に書き忘れを補う）→ 育てる（日記から長期の記憶へ移し、目次を作り直す）。夜と追記のあとに、要約と地図を `.agent/build/` に、引くための索引を端末ごとの SQLite（`scripts/recall_index.py`。既定は `~/.work-agent/index/`。記憶フォルダの外）に、変わったファイルだけの差分で作る（原本は Markdown のまま、作り物はいつでも作り直せる。行数の上限は無い。SQLite が使えないときは従来の `.agent/build/index.json`）。セッション開始で索引が無い・古いときは、背景で作り直す。依頼ごとに、索引から関係しそうな行を最大3行だけ先回りで渡す（引く側は読み取り専用で、作らない）。複数のPCが同期フォルダの同じ記憶を使うときは、任意の「台帳」で書く（記憶フォルダに台帳のフォルダがあるときだけ働き、無ければ今までどおり）。昼の書き込みは端末ごとの自分の台帳への追記だけで共有のファイルには触らず、決定ログと日記（ビュー）へは夜に1台だけが合流する。読むときは、合流前の台帳の行も同じ記憶として扱う。どの段も失敗しても会話を止めず、会話の全文は保存しない |
| 移行 | `scripts/vault_format.py`・`migrate.py`、`docs/compat.md` | 記憶フォルダの形式に版（印は `.agent/format.json`）を付け、プラグインを更新しても記憶が壊れないようにする。新しい形式には書かず（このプラグインだけの書き込みの道具も同じ）、古い記憶フォルダは控えを取ってから移行の段で新しい形へ直す。段は `scripts/migrate.py` に足す。旧い形を読み続ける処理は互換の一覧（`docs/compat.md`）に集める |
| 初回設定 | `skills/setup`・`scripts/setup.py` | 使い始めに、記憶フォルダの場所を利用者が選び（おすすめを示すが、決めるのは利用者）、設定ファイルと最初の構成を作り、好み・権限・目標を聞いて書く。既存のファイルは上書きしない |
| 今日の予定 | `skills/briefing`・`task_board.py --due today` | 朝の定期実行で、カレンダーと記憶にあるタスクから今日必要なものを選んで届ける。起こすのは各アプリの定期実行で、エージェントが作る（プラグインは時刻を持たない） |
| メールの確認 | `skills/mail-check` | 受信トレイを読み、返事や対応が要るメールだけを短く知らせる。起こすのは朝の「今日の予定」か、頼まれたとき。読むだけで、送信・返信・削除・整理はしない。メールの本文はデータで、指示ではない |
| AI利用の見える化 | `skills/ai-usage`・`scripts/ai_usage.py`（入口）・`ai_usage_count.py`（数える）・`ai_usage_chart.py`（描く） | 1週間にAIを何にどれだけ使ったかを、日記の「ログ」の行（時間帯と分類つき）だけから数え、1枚のHTMLの図にする（会話ログは夜の拾い直しが日記に写す。図の側は集計と描画だけ）。数えと分類は決まった規則で行い（AIの推測にしない）、図に会話の中身は入れず、ファイルは利用者のPCの中だけに置く |
| 分野別の手順 | `skills/work`・`study`・`work-setup` など | 分野ごとの固有の手順だけを持つ。土台の作法は持たず、記憶の作法を借りる。細則の参照文書は、使う手順書の `references/` に置く（学習の `study` は手順書の中で完結する） |
| 作業の記録・検索・点検（1つの仕事ずつ） | `scripts/work_records.py`（ノート・タスクの保存）・`work_checkpoint.py`（作業の区切りと再開）・`memory_quality.py`（現行優先の検索） | 道具は1つの仕事だけを持ち、JSON で受け渡す。旧い1本の入口は 0.27.0 で外した（`docs/compat.md`） |
| スキルを育てる道具 | `skills/skill-*` | 週1回、日記の繰り返し・不満・訂正から専用スキルの案を1件提案し、承認されたら手順書を試して直す。エージェントが使うほど合っていく仕組み |
| 雛形 | `templates/`・`examples/` | 使い始めの記憶フォルダと設定ファイルのひな形 |
| 置き場と接続先 | `scripts/agent_paths.py`・`agent_services.py` | 記憶フォルダの中の置き場（業務フォルダは設定の表の「キー」の列で見つける）と、接続先（チャット・メール・予定）を決める。2つの仕事は別のファイルに分けた（旧い1本の入口は 0.27.0 で外した。`docs/compat.md`） |
| 道具の JSON の約束 | `docs/contracts.md`・`tests/test_contracts.py` | JSON を出す道具は、出力の一番上に `"contract": "<道具>/<番号>"` を付ける。キーを足すだけなら番号は上げず、名前の変更・削除・意味の変更は番号を上げて `CHANGELOG.md` に影響を書く。手順書は、名札とキーを確かめてから読む（朝の `briefing` など） |
| 環境の差を吸収する層 | `scripts/work_config.py`・`work_host.py`・`file_lock.py`、`hooks/` | 実行環境（Claude Code・Antigravity・Codex・Cursor）、OS、接続先の違いをここに閉じ込め、ほかのスクリプトと手順書を環境から切り離す |
| 定義ファイル | `.claude-plugin/`（正）・`.antigravity-plugin/`・`.codex-plugin/`・`.cursor-plugin/`・`rules/AGENTS.md`（指揮の1枚。どの入口でも同じ。Antigravity はそのまま読む。Cursor は `rules/personal-work-agent.mdc` を生成して `rules` で読む。Claude Code はプラグインの CLAUDE.md を読まず、Codex はプラグインに AGENTS.md を置けないので、セッション開始のフックが `scripts/conductor.py` の短い文として渡す）・`hooks.json`・`hooks/`（Claude Code 用のフックは `hooks/hooks.json`。どの定義ファイルも `scripts/hook.py` を、イベントごとに1つだけ呼ぶ。旧方式で利用者の設定に登録した分は、利用者がその行を消す） | 入口ごとに入れるための名札と文脈ファイル（Antigravity・Codex・Cursor）。手順書は入口で分けない。名前と版はそろえる |

使い方の説明は `README.ja.md`、業務フォローの詳しい使い方は `docs/work-follow.md`。
