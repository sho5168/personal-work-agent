# 部品の地図（柱と依存の決まり）

このプラグインの中の部品（`scripts/*.py` と `skills/*/`）を、**柱**で分けた地図です。考え方は UNIX の哲学で、1つの部品は1つの仕事だけをし、部品どうしは小さな約束（JSON・ファイル・関数）でつなぎます。

## 柱

| 柱 | 意味 |
|---|---|
| 入口 | 利用者・フック・ほかのプラグインから呼ばれる玄関と、部品をつなぐ糊。どの柱の部品も使ってよい |
| 土台 | どの柱も使う共通の部品（設定・名前・書き込みの安全・形式・雛形・差し込み口）。土台は土台だけを使う |
| 記憶関連 | 記憶フォルダを読む・書く・整える・探す部品 |
| 定期実行 | 決まった時刻に動く仕事の部品（朝の予定・メール・AI利用の見える化） |
| 学習支援 | 資格試験などの学びを支える部品 |
| スキル開発 | スキルを試し、育てる部品 |

## 依存の決まり

`import` は、次の向きにだけ許します（`tests/test_components.py` が、関数の中の `import` も含めて点検します）。

- 入口は、何を使ってもよい
- 土台は、土台だけを使う
- 記憶関連は、土台と記憶関連を使う
- 定期実行・学習支援・スキル開発は、土台・記憶関連・自分の柱を使う。**この3つの柱どうしは使い合わない**
- 新しい `scripts/*.py`・`skills/*/` を足したら、この表に柱つきで足す（足さないとテストが落ちる）

### 許す例外

例外は、ここに書いたものだけです（テストはこの表を読みます。足すときは理由を書く）。

| 使う側 | 使われる側 | 理由 |
|---|---|---|
| memory_hooks | memory_extension | 外側のプラグインが足す機能の差し込み口そのもの。土台は差し込み口を通してだけ入口の機能を呼び、無ければ何もしない（one-memory には memory_extension が無い） |

## スクリプト（scripts/）

| 部品 | 柱 | 役目 |
|---|---|---|
| hook | 入口 | 記憶と業務ルールを扱うフック。失敗しても会話を止めない |
| audit_gate | 入口 | Codex・Claude Codeの業務スキル（audit_skills が決める）の開始と監査記録を照合し、未監査のまま次の業務や完了報告に進むのを防ぐ。未定のスキルは尋ねるよう促すだけ |
| setup | 入口 | 初回設定。記憶フォルダの場所を決め、設定ファイルを書く |
| doctor | 入口 | 使い始めの点検。入れた状態と設定を ✓/✗ と直し方で見せる |
| upkeep | 入口 | 更新のあと、既存の利用者の設定・登録を、いまの既定の形に保つ |
| conductor | 入口 | 指揮の1枚（rules/AGENTS.md）を、Cursor の常時ルール・スキル using-personal-work-agent・フックの短い文にする |
| memory_extension | 入口 | このプラグインだけの機能を、記憶の部分へ足す差し込み先 |
| business_guard | 入口 | 道具（メール・予定など）の実行の直前の点検。業務ルールの（guard）の欄を読み、止める・確認を求める |
| work_config | 土台 | 利用者ごとの設定（記憶フォルダの場所・入口）を読む |
| agent_paths | 土台 | 記憶フォルダの中の置き場（paths）を決める |
| agent_services | 土台 | 接続先（チャット・メール・予定）を読む |
| plugin_identity | 土台 | 入れているプラグインの名前を、実行時に読む |
| work_host | 土台 | 入口（host）ごとの違いを閉じ込める |
| model_watch | 土台 | 入口ごとにモデル名の系統を覚え、モデルが変わったことと見直しの待ちを記録する（フック・run_gate・自己改善が共有） |
| file_lock | 土台 | プロセス間のファイルロック |
| checked_storage | 土台 | 版を確かめてから書く、安全な書き込み |
| vault_tools | 土台 | 点検・追記の道具が共有する小さな部品 |
| vault_names | 土台 | 設定ファイルから、起点ファイルとフォルダの実名を読む |
| business_rules | 土台 | 業務ルール（business-rules.md）を読む・旧い設定の節から引き継ぐ |
| vault_settings | 土台 | 設定ファイルの「機密の扱い」などの節を読む |
| vault_format | 土台 | 記憶フォルダの形式の版を、1か所で決める |
| vault_text | 土台 | 記憶フォルダの文章を読む・切る・囲む小さな道具 |
| migrate | 土台 | 記憶フォルダの形式を、新しい版に合わせる移行 |
| upkeep_rules | 土台 | 形を保つ規則（データだけ） |
| model_catalog | 土台 | 入口ごとの「軽い／標準」に当てるモデルの対応表（1か所）。点検した日・根拠の URL つき。保守者向けに、公式の一覧との照合（`check-docs`）もある |
| storage_roots | 土台 | PC にある同期フォルダを見つけ、会社のものか個人のものかを分ける |
| output_format | 土台 | 出力の三つの見出しの規則を、毎回渡す |
| boot_launcher | 土台 | 旧い登録から、プラグインの読み込み役を探して動かす起動役 |
| memory_hooks | 土台 | 外側のプラグインが、記憶のスクリプトへ足すための差し込み口 |
| starters | 土台 | 記憶フォルダの雛形を、無いときだけ写す |
| legacy_autoload | 土台 | 0.2.0 より前の自動読み込みの登録を、見つける・外す・登録し直す |
| memory_boot | 記憶関連 | セッション開始で、記憶フォルダの要点と書く規則を渡す |
| memory_append | 記憶関連 | 決定ログ・日記へ1行を、安全に追記する |
| memory_compile | 記憶関連 | 記憶の原本から、引くための索引（端末ごとの SQLite。使えないときは .agent/build/index.json）と要約・地図（.agent/build/）を作る |
| recall_index | 記憶関連 | 端末ごとの SQLite の索引（記憶フォルダの外）。memory_compile が差分で作り、memory_recall が読み取り専用で引く。無い・古いときの背景での作り直しの起動 |
| memory_recall | 記憶関連 | 依頼ごとに、索引から関係しそうな行を最大3行だけ渡す |
| memory_quality | 記憶関連 | 現行の記憶を先に返す検索（読み取り専用） |
| ledger | 記憶関連 | 端末ごとの追記台帳の読み方と行の形 |
| ledger_fold | 記憶関連 | 台帳の行を、決定ログ・日記へ合流する |
| conflict_merge | 記憶関連 | 同期の競合コピーを見つけて、合流の材料にする |
| decisions_rollover | 記憶関連 | 古い決定ログの行を、月別ファイルへ移す |
| diary_backfill | 記憶関連 | 日記にまだ無い会話を、拾い直しの材料として一覧にする |
| vault_check | 記憶関連 | 記憶フォルダの構造の点検（読み取り専用） |
| vault_frontmatter | 記憶関連 | テーマ別ファイルの冒頭の枠から、種類と関係を読む |
| vault_graph | 記憶関連 | 関係の地図（graph.json・map.md）を作る |
| project_folder | 記憶関連 | 案件のフォルダ（context.md・rules.md）を作る・一覧する |
| recall_project | 記憶関連 | 案件内の学びと確認事項を探す |
| source_cards | 記憶関連 | 頻用する原本の要約カードを登録する |
| project_note_format | 記憶関連 | 案件ノートの書式 |
| usage_categories | 記憶関連 | 日記のログの分類（日記を読む部品が共有する） |
| task_memory | 記憶関連 | タスクの一覧（Markdown の正本）を読み、版つきで書く |
| work_records | 記憶関連 | ノート・タスクの保存（準備→承認→適用） |
| work_checkpoint | 記憶関連 | 作業の区切りの保存と再開 |
| claude_memory | 記憶関連 | エージェント自身のメモリ（Claude Code の auto memory・Codex のメモリ）の場所と中身を読む |
| memory_check | 記憶関連 | Claude Code・Codex のメモリの点検（読み取り専用） |
| memory_backup | 記憶関連 | Claude Code・Codex のメモリの控えを取る |
| memory_apply | 記憶関連 | 承認された計画を、Claude Code・Codex のメモリへ適用する |
| memory_hook | 記憶関連 | Claude Code・Codex のメモリ整理のフックの入口（時刻の記録と案内） |
| task_board | 定期実行 | タスクを JSON で読み書きする道具（画面は 0.34.0 で外した） |
| ai_usage | 定期実行 | 週のAI利用レポートの入口（数える部品と描く部品をつなぐ） |
| run_chat_cleanup | 定期実行 | 古い定期実行の会話を、Codex の公式の app-server でアーカイブする（一覧が既定。削除しない） |
| token_usage | 定期実行 | 会話ログ（Claude Code・Codex）から、期間のトークン数を入口ごと・スキル別・定期実行別に数える（読み取り専用。週次・月次の活動レポートが節として載せる） |
| run_gate | 定期実行 | 記憶整理・Agent自己改善の定期実行が、新しい材料が無く動かなくてよいと確かなときだけ false と答える（fail-open。読み取り専用） |
| ai_usage_count | 定期実行 | 日記から週のAI利用を数える（数えるだけ） |
| ai_usage_chart | 定期実行 | 数えた結果から予定表と円グラフの HTML を描く（描くだけ） |
| ai_usage_categories | 定期実行 | AI利用の分類（このプラグインだけの分類の部品） |
| study_log | 学習支援 | 出題記録から、分野別の進捗と復習対象を集計する |
| quiz | 学習支援 | 確認テストをローカル画面で出し、回答を検証して保存する |
| quiz_page | 学習支援 | 確認テストの画面の HTML |
| work_skills | スキル開発 | あなた専用のスキルを、入口ごとの置き場へ写す |
| growth_report | スキル開発 | 日記と決定ログから、週ごとの成長の数字を出す |
| lesson_index | スキル開発 | 試験の記録にある教訓カード（lesson.md）を一覧にする（読み取り専用） |
| audit_skills | スキル開発 | どのスキルが業務スキル（終わったあとに監査する）かを、スキルの印・設定の一覧の順で決め、設定の一覧へ答えを書く |
| audit_agent | スキル開発 | Codex の業務スキルの監査係（カスタムエージェント）の雛形を、無いときと自分が写した古い版のときだけ `~/.codex/agents/` へ写す |
| skill_budget | スキル開発 | スキルの説明文の長さと合計を数え、多すぎれば警告する（読み取り専用） |

## スキル（skills/）

front matter に `disable-model-invocation: true` を書いたスキルは、人が呼ぶだけ（モデルに毎回渡す一覧に入らない。`skill_budget` も合計に数えない）。ほかのスキル・指揮・フック・定期実行がモデルに呼ばせるスキルには付けない（`tests/test_manual_skills.py` が点検する）。いまの同梱のスキルには付けていない。

| 部品 | 柱 | 役目 |
|---|---|---|
| agent-core | 土台 | どの会話でも守る役割と約束（口調・権限・安全） |
| using-personal-work-agent | 入口 | 指揮の1枚（rules/AGENTS.md）から作る、フックが働かない入口向けの手順（生成物） |
| setup | 入口 | 初回設定と定期実行の設定の手順 |
| work-setup | 入口 | 初回設定のあとに続く、仕事向けの追加の設定の手順 |
| memory-core | 記憶関連 | 会話の最初に記憶フォルダを読み、決まったことを書く土台の手順 |
| memory-conventions | 記憶関連 | 記憶の読み書きのルール（何をどこへ書くか） |
| memory-index | 記憶関連 | 目次（index）を作る・更新する手順 |
| memory-bootstrap | 記憶関連 | 「覚えて」「前に決めたこと」など記憶の話題の入口 |
| dreaming | 記憶関連 | 記憶フォルダの整理（記憶整理）の手順 |
| dream | 記憶関連 | エージェント自身のメモリ（Claude Code・Codex）の整理の手順 |
| work | 記憶関連 | 仕事の記録・案件・会議の準備の手順 |
| work-organize | 記憶関連 | 確認した対応候補を、タスク一覧と記憶へ反映する手順 |
| briefing | 定期実行 | 朝の「今日の予定」をまとめる手順 |
| mail-check | 定期実行 | 受信トレイを読み、対応が要るメールだけを知らせる手順（読むだけ） |
| ai-usage | 定期実行 | 1週間のAI利用を見える化する手順 |
| study-input | 学習支援 | 資料を集め、分野ごとに説明・図解・確認テストで学ぶ手順 |
| study-practice | 学習支援 | 問題の出題・採点・誤答復習・進捗確認の手順 |
| visualize | 学習支援 | 仕組みや手順を、図で説明する手順 |
| self-improvement | スキル開発 | 日記から不満・訂正・繰り返しを見つけ、直し所を提案する手順 |
| skill-architecture | スキル開発 | スキルの分割・統合・削除を設計する手順 |
| skill-harness | スキル開発 | スキルの試験ケースを用意し、1回実行して証拠を残す手順 |
| skill-template | スキル開発 | あなた専用のスキルを作るときの雛形 |
| skill-test | スキル開発 | スキルの実行結果を、期待値と照合して合否を返す手順 |
| audit-skill-run | 土台 | 実行済みの業務スキルの手順と完了条件の漏れを点検する手順（漏れなしは静かに終える。報告だけ） |

## 監査係（エージェントの定義）

入口ごとに別のファイルを置く（モデルの名前が入口で違うため）。どれも本文は同じ（`audit-skill-run` の要約）。

| 入口 | ファイル | モデル | 見つけ方 |
| --- | --- | --- | --- |
| Claude Code | `claude-agents/pwa-auditor.md` | `haiku`（対応表と同じ。`tests/test_model_catalog.py` が点検） | `.claude-plugin/plugin.json` の `agents`（既定の `agents/` の走査は、この指定で置き換わる） |
| Antigravity | `agents/pwa-auditor.md` | `flash`（同上） | `plugins/<プラグイン名>/agents/` の既定の走査（1階層） |
| Codex | `templates/codex/agents/pwa-auditor.toml` | 対応表（`scripts/model_catalog.py`）の軽いモデル・推論の深さ low | `scripts/audit_agent.py install --host codex` が `~/.codex/agents/` へ写す |
