# 道具の JSON の約束（contract）

このプラグインの道具のうち、JSON を出すものは、出力の一番上に `"contract": "<道具>/<番号>"` の名札を付ける。手順書や外のスクリプトは、名札を見て「どの約束の JSON か」を確かめてから、決まったキーを読む。表（「主なキー」は全角のかっこの前までが、道具ごとの最初の呼び方の出力に入るキー）は `tests/test_contracts.py` が読んで、コードと照合する（ずれると試験が落ちる）。

## 一覧

| ツール | 契約名 | 何のため | 主なキー | 終了コード |
|---|---|---|---|---|
| `scripts/task_board.py` | `task_board/1` | タスク一覧の読み取り（`--list`・`--query`・`--project`・`--status`）、今日・期限切れの一覧（`--due today`。読むだけ）、共通の保存（`--save`） | `tasks`・`version`・`checked_at`（`--due today` では `date`・`overdue`・`due_today`。`tasks` は出さない。`--save` では `task`・`version`・`written`） | 0=成功、2=記憶フォルダ未設定などの案内、1=タスク一覧の書式不正・版の不一致などの失敗（標準エラーに理由）。タスク一覧のファイルが無いとき、`--list`・`--query`・`--due today` は空の一覧（`tasks` が0件。`version` は空の一覧の版）を終了コード 0 で返し、何も作らない。`--save` は新規（`id` が null）のときだけ空の一覧を作ってから保存し（ロックと控えは通常どおり）、既存の `id` を直す保存は、一覧が無ければ1行の案内を出して終了コード 1 |
| `scripts/study_log.py` | `study_log/1` | 学習記録の集計（`report` のみ。`init`・`record`・`lesson` は `saved` と出すだけ） | `exam`・`version`・`as_of`・`domains`・`review_due` | 0=成功、2=新しい形式の記憶フォルダなどの案内、1=記録の書式不正 |
| `scripts/ai_usage.py` | `ai_usage/1` | 1週間（`--month` なら暦の1か月）の AI 利用の集計と、HTML の図の書き出し（`--json`） | `start`・`end`・`total_minutes`・`by_category`・`out`（`--month` では `month` も出る。`--if-last-weekday` で最後の平日でないとき、`--if-first-weekday` で最初の平日でないとき、`--if-missing`（`--week last` と使えば先週ぶんの週次）でそのHTMLがもうあるときは、書き出さず `skipped`=true と `reason` だけを出す） | 0=成功、1=書き出せない・新しい形式の記憶フォルダ、2=引数の誤り |
| `scripts/ai_usage_count.py` | `ai_usage_count/1` | 1週間（`--week last` なら先週。`--month` なら暦の1か月）の AI 利用の集計だけ（`--json`。ファイルは書かない。`--if-last-weekday` の挙動は `ai_usage.py` と同じ） | `start`・`end`・`total_minutes`・`by_category`・`blocks`・`notes` | 0=成功、2=引数の誤り |
| `scripts/growth_report.py` | `growth_report/1` | 週ごとの成長の数字（`--json`） | `ok`・`today`・`weeks`・`diary_days`・`audit`・`repeated_requests`（直近91日で2回以上の依頼。`topic`・`times`・`days`・`first`・`last`）（失敗のときは `ok`=false と `reason`） | 0=成功、1=記憶フォルダが無い・読めない（`--json` なら `ok`=false の JSON を出す） |
| `scripts/memory_quality.py` | `memory_quality/1` | 現行を優先した記憶の検索（`search`） | `matches`・`total`・`limit`・`truncated`・`scope` | 0=成功、2=記憶フォルダ未設定などの案内 |
| `scripts/recall_project.py` | `recall_project/1` | 案件の記憶の想起（`search`）と、確認事項の記録（`ask`・`resolve`） | `lessons`・`relations`・`source_cards`・`questions`・`pending`・`decisions`（`ask`・`resolve` では `ask`・`state`） | 0=成功、2=案件の指定・構成の誤りなど（標準エラーに「エラー: …」） |
| `scripts/project_folder.py` | `project_folder/1` | 案件のフォルダ（`<業務フォルダ>/projects/<案件名>/` の `context.md`・`rules.md`）の一覧（`list --json`）と作成（`new <案件名> --json`。既にあるファイルは上書きしない） | `business`・`folder`・`projects`（`new` では `folder`・`created`・`kept`・`copied_from`。`projects` の各要素は `name`・`kind`（`folder` か、旧い1ファイルの `note`）・`path`・`context`・`rules`） | 0=成功、2=案件名・構成の誤りなど（標準エラーに「エラー: …」）。`--json` なしは平易な日本語の文章を出す |
| `scripts/work_records.py` | `work_records/1` | 記憶・タスクの変更の計画（`prepare`）と承認つきの適用（`apply`） | `change`・`approval`（`apply` では `complete`・`task_id`・`journal` など、または `task`・`version`・`written`） | 0=成功、1=指定・承認の不一致などの失敗（標準エラーに理由） |
| `scripts/work_checkpoint.py` | `work_checkpoint/1` | 作業の区切りの保存（`--save`）と再開（状態ファイルを読む） | `next_action`・`units`・`version`・`pending` | 0=成功、2=記憶フォルダ未設定などの案内、1=証拠の不足・版の不一致などの失敗 |
| `scripts/diary_backfill.py` | `diary_backfill/1` | 日記の拾い直しのうち、前回の記憶整理の日から今日までをまとめて調べる `--since-last-run`（日ごとに、1日ぶんの出力と同じ中身）と、整理を終えた日を記録する `--mark-done`（1日ぶんの出力（`diary_backfill.py <日付>`）には名札を付けず、形も変えない） | `ok`・`dates`・`days`・`last_run`（`--mark-done` では `ok`・`last_run`、または `ok`=false と `reason`） | 0=成功、1=会話ログを読めない日がある・記録を書けない、2=引数の誤り |
| `scripts/business_guard.py` | `business_guard/1` | 道具（メール・予定など）の実行の直前の点検の判定（`check`。試験・確かめ用。フックの入口は `hook.py pre-tool` で、入口ごとの形式を出す） | `decision`・`reason`（`decision` は `deny`・`ask`・`none`。決まらないときの `reason` は null。宛先・本文は出さない） | 0（判定を出す。記憶フォルダが無い・ファイルが無い・読めないときも `none`）。引数の誤りは2 |
| `scripts/audit_skills.py` | `audit_skills/1` | 業務スキル（終わったあとに監査するスキル）かどうかの判定（`classify`。印 → 設定の節 → 未定の順）と、設定の節への書き込み（`set <名前> on` か `off`） | `name`・`audit`・`source`（`audit` は true・false・null（未定）。`source` は `marker`・`settings`・`shipped`・`unknown`。`set` では `name`・`audit`・`written`・`path`・`backup`） | 0=成功（`classify` は読めない・見つからないときも `unknown` で0）、2=`set` の記憶フォルダ未設定・名前が使えないなど（標準エラーに「エラー: …」） |
| `scripts/token_usage.py` | `token_usage/1` | 期間（`--week last` か `--week this`・`--month`・`--since/--until`。ローカル時刻のPCの日付）のトークン数を、入口ごとに数える（読み取り専用。Claude Code と Codex の会話ログから。Antigravity は「不明」）。スキル別・定期実行別の内訳つき | `start`・`end`・`hosts`・`notes`（`hosts` は入口名 `claude-code`・`codex`・`antigravity` をキーにし、数えられた入口は `available`=true・`sessions`・`tokens`（`input`・`output`・`cache_creation`・`cache_read`・`total`）・`skills`・`scheduled`、数えられない入口は `available`=false と `reason`） | 0=成功（ログが無い入口は `available`=false で、それでも0）、2=引数の誤り |
| `scripts/run_gate.py` | `run_gate/1` | 記憶整理・Agent自己改善の定期実行が、動く必要があるかの判定（`check dreaming`・`check self-improvement`。新しい材料が無いと確かなときだけ false。迷えば true）と、Agent自己改善の終わった時刻の記録（`mark-done self-improvement`） | `run`・`reason`（`mark-done` では `ok`・`last_run_at`、または `ok`=false と `reason`） | 常に0（失敗しても会話を止めない。判定できなければ `run`=true） |
| `scripts/audit_agent.py` | `audit_agent/1` | Codex の業務スキルの監査係（`templates/codex/agents/pwa-auditor.toml`）を `~/.codex/agents/` へ写す（`install`。無いときと、このプラグインが写したままの古い版のときだけ）・状態を見る（`status`） | `host`・`state`・`path`・`installed_version`・`template_version`（`install` では `action`・`backup`。`state` は `absent`・`current`・`outdated`・`modified`・`foreign`） | 0=成功・何もしない、1=書けない、2=引数の誤り |

`recall_project.py`（案件の想起）は、one-memory にも似た写しがある（別のリポジトリ。名札 `recall_project/1` は、どちらも変えない）。

## 約束

- 名札は、出力の JSON の一番上のキー `contract`（`<道具>/<番号>`）。道具の名前はスクリプトの名前（`.py` なし）
- **キーを足すだけなら、番号は上げない。** 読む側は、知らないキーを無視する
- **キーの名前を変える・消す・意味を変える・形（文字列を配列にするなど）を変えるときは、番号を上げる**（`/1` → `/2`）。そのときは `CHANGELOG.md` に「既存ユーザーへの影響」を書き、手順書（`skills/`）の読み方も直す。名札と表は同じ変更で直す（`tests/test_contracts.py` が照合する）
- `ok` は、道具がもともと成功・失敗を JSON で出すものだけが持つ（`growth_report.py`・`diary_backfill.py`）。値は真偽。ほかの道具は、成功は終了コード 0、失敗は 0 以外と標準エラーで表す（意味を足さない）
- 失敗の理由は、標準エラーか `reason`・`message` に書き、記憶フォルダの中身を入れない

## 名札を付けないもの（例外）

- `scripts/task_memory.py`: 読み書きの部品（ライブラリ）で、コマンドは持たない。JSON の入口は `task_board.py`
- `scripts/quiz.py`: 画面の URL を出すだけで、JSON は出さない
- `scripts/hook.py`: 入口（Claude Code・Antigravity・Cursor・Codex）が決めた形のフックの出力で、こちらでは変えない。`--print` は文章。`hook.py stop|interrupt` は何も出さず、終了コード 0（会話を止めないための決まり）。`hook.py pre-tool`（道具の実行の直前の点検。Claude Code・Codex は `permissionDecision`、Cursor は `permission`）も入口が決めた形で、判定の中身は `business_guard.py check` の `business_guard/1` で確かめる
- 先頭が配列の JSON を出す道具は、今は無い。出すことになったら、配列を包まず例外としてここに書く
