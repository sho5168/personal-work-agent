# タスクと記憶の確定

Windowsでは [同梱スクリプト](../../../scripts/work_records.py)を使う。操作ごとに一時JSONを作り、`python -X utf8 <work_records.py> prepare --vault <記憶フォルダの絶対パス> <入力.json>` で変更を用意する。

- タスク入力は `kind: "task"`、タスク一覧の絶対パス `path`、`edit` を持つ。編集項目は `id`、`title`、`status`（todo/doing/waiting/done/cancelled）、`priority`（high/normal/low）、`due`（日付またはnull）、`project`（案件またはnull）、`source`（根拠）。新規は `id: null` と確認ログの `candidate_id` を渡す。タスク一覧は現行の `task-memory:v1` 形式を使う。未作成の場合は利用者が保存先と書式を確認してから初期化する。
- 記憶入力は `kind: "note"`、保管庫からの相対パス `path`、最終Markdown本文 `content` を持つ。

完了日が確認済みなら、タスクの `edit.completed_on` に日付を入れる。現行の完了日を取り消す場合は `null` を指定する。

出力の変更対象と差分を利用者に提示する。利用者がその内容を確定したら `prepare` の出力をそのまま一時ファイルに渡し、`python -X utf8 <work_records.py> apply --vault <記憶フォルダの絶対パス> --approval <prepareのapproval> <準備出力.json>` を実行する。承認値は提示した内容・パス・版を照合するために使う。承認の根拠は利用者の実際の発言とする。

同じ候補を同じ内容で再実行した場合は同じタスクIDを返す。対象や内容が既存タスクと異なる場合は差分を示し、既存IDで編集を提案する。保存失敗、版違い、読み戻し不一致の場合は状態を確認し、成功した範囲を伝える。
