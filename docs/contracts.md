# 道具の JSON の約束（contract）

このプラグインの道具のうち、JSON を出すものは、出力の一番上に `"contract": "<道具>/<番号>"` の名札を付ける。手順書や外のスクリプトは、名札を見て「どの約束の JSON か」を確かめてから、決まったキーを読む。表（「主なキー」は全角のかっこの前までが、道具ごとの最初の呼び方の出力に入るキー）は `tests/test_contracts.py` が読んで、コードと照合する（ずれると試験が落ちる）。

## 一覧

| ツール | 契約名 | 何のため | 主なキー | 終了コード |
|---|---|---|---|---|
| `scripts/task_board.py` | `task_board/1` | タスク一覧の読み取り（`--list`・`--query`・`--project`・`--status`）、今日・期限切れの一覧（`--due today`。読むだけ）、共通の保存（`--save`） | `tasks`・`version`・`checked_at`（`--due today` では `date`・`overdue`・`due_today`。`tasks` は出さない。`--save` では `task`・`version`・`written`） | 0=成功、2=記憶フォルダ未設定などの案内、1=タスク一覧の書式不正・版の不一致などの失敗（標準エラーに理由） |
| `scripts/study_log.py` | `study_log/1` | 学習記録の集計（`report` のみ。`init`・`record`・`lesson` は `saved` と出すだけ） | `exam`・`version`・`as_of`・`domains`・`review_due` | 0=成功、2=新しい形式の記憶フォルダなどの案内、1=記録の書式不正 |
| `scripts/ai_usage.py` | `ai_usage/1` | 1週間の AI 利用の集計と、HTML の図の書き出し（`--json`） | `start`・`end`・`total_minutes`・`by_category`・`out` | 0=成功、1=書き出せない・新しい形式の記憶フォルダ、2=引数の誤り |
| `scripts/ai_usage_count.py` | `ai_usage_count/1` | 1週間の AI 利用の集計だけ（`--json`。ファイルは書かない） | `start`・`end`・`total_minutes`・`by_category`・`blocks`・`notes` | 0=成功、2=引数の誤り |
| `scripts/growth_report.py` | `growth_report/1` | 週ごとの成長の数字（`--json`） | `ok`・`today`・`weeks`・`diary_days`（失敗のときは `ok`=false と `reason`） | 0=成功、1=記憶フォルダが無い・読めない（`--json` なら `ok`=false の JSON を出す） |
| `scripts/memory_quality.py` | `memory_quality/1` | 現行を優先した記憶の検索（`search`） | `matches`・`total`・`limit`・`truncated`・`scope` | 0=成功、2=記憶フォルダ未設定などの案内 |
| `scripts/recall_project.py` | `recall_project/1` | 案件の記憶の想起（`search`）と、確認事項の記録（`ask`・`resolve`） | `lessons`・`relations`・`source_cards`・`questions`・`pending`・`decisions`（`ask`・`resolve` では `ask`・`state`） | 0=成功、2=案件の指定・構成の誤りなど（標準エラーに「エラー: …」） |
| `scripts/work_records.py` | `work_records/1` | 記憶・タスクの変更の計画（`prepare`）と承認つきの適用（`apply`） | `change`・`approval`（`apply` では `complete`・`task_id`・`journal` など、または `task`・`version`・`written`） | 0=成功、1=指定・承認の不一致などの失敗（標準エラーに理由） |
| `scripts/work_checkpoint.py` | `work_checkpoint/1` | 作業の区切りの保存（`--save`）と再開（状態ファイルを読む） | `next_action`・`units`・`version`・`pending` | 0=成功、2=記憶フォルダ未設定などの案内、1=証拠の不足・版の不一致などの失敗 |
| `scripts/chat_memory.py` | `chat_memory/1` | チャットの点検待ち（`scan`・`pending`・`evidence`・`review`・`weekly`。`hook` は対象外） | `matched`・`new`・`duplicates`（`scan` の場合。`pending` では `pending`・`remaining`・`total_pending`） | 0=成功、2=設定・引数の誤り（標準エラーに「エラー: …」） |
| `scripts/news_freshness.py` | `news_freshness/1` | ニュースの鮮度判定（公開日で判定） | `ok`・`kept`・`rejected`（`ok`=false のときは `reason`・`message`） | 常に 0（定期実行を失敗扱いにしない。呼び出し側は `ok` を見る） |

`recall_project.py`（案件の想起）は、0.26.0 から one-memory の写し（正本は one-memory。名札 `recall_project/1` は変えない）。

旧い入口 `scripts/agent_workflow.py`（`search`・`finish`・`checkpoint`）は、移した先と同じ名札（`memory_quality/1`・`work_records/1`・`work_checkpoint/1`）を出す。

## 約束

- 名札は、出力の JSON の一番上のキー `contract`（`<道具>/<番号>`）。道具の名前はスクリプトの名前（`.py` なし）
- **キーを足すだけなら、番号は上げない。** 読む側は、知らないキーを無視する
- **キーの名前を変える・消す・意味を変える・形（文字列を配列にするなど）を変えるときは、番号を上げる**（`/1` → `/2`）。そのときは `CHANGELOG.md` に「既存ユーザーへの影響」を書き、手順書（`skills/`）の読み方も直す。名札と表は同じ変更で直す（`tests/test_contracts.py` が照合する）
- `ok` は、道具がもともと成功・失敗を JSON で出すものだけが持つ（`growth_report.py`・`news_freshness.py`）。値は真偽。ほかの道具は、成功は終了コード 0、失敗は 0 以外と標準エラーで表す（意味を足さない）
- 失敗の理由は、標準エラーか `reason`・`message` に書き、記憶フォルダの中身を入れない

## 名札を付けないもの（例外）

- `scripts/task_memory.py`: 読み書きの部品（ライブラリ）で、コマンドは持たない。JSON の入口は `task_board.py`
- `scripts/quiz.py`: 画面の URL を出すだけで、JSON は出さない
- `scripts/hook.py`・`scripts/work_memory_boot.py`: 入口（Claude Code・Antigravity・Cursor・Codex）が決めた形のフックの出力で、こちらでは変えない。`--print` は文章
- `scripts/chat_memory.py hook`: フックの出力（常に `{}` で終了コード 0。`hook.py stop|interrupt` は何も出さず、終了コード 0）。会話を止めないための決まり
- 先頭が配列の JSON を出す道具は、今は無い。出すことになったら、配列を包まず例外としてここに書く
