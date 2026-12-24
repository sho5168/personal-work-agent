# タスクと記憶の確定

[同梱スクリプト](../../../scripts/work_records.py)を使う（OSを問わず同じ）。操作ごとに一時JSONを作り、`python -X utf8 <work_records.py> prepare --vault <記憶フォルダの絶対パス> <入力.json>` で変更を用意する。

- タスク入力は `kind: "task"`、タスク一覧の絶対パス `path`、`edit` を持つ。編集項目は `id`、`title`、`status`（todo/doing/waiting/done/cancelled）、`priority`（high/normal/low）、`due`（日付またはnull）、`project`（案件またはnull）、`source`（根拠）。新規は `id: null` を渡す。タスク一覧は現行の `task-memory:v1` 形式を使う。初回設定（と更新のあとの自動の直し）が、空の一覧を無いときだけ作るので、ふつうは既にある。無いままのときは、新規（`id: null`）の保存が空の一覧を作ってから書く（`task_board.py --save` の場合。保存先は設定の「タスク管理ファイル」）。既存の一覧は、作り直さず上書きしない。
- 記憶入力は `kind: "note"`、記憶フォルダからの相対パス `path`、最終Markdown本文 `content` を持つ。

完了日が確認済みなら、タスクの `edit.completed_on` に日付を入れる。現行の完了日を取り消す場合は `null` を指定する。

出力の変更対象と差分を利用者に提示する。利用者がその内容を確定したら `prepare` の出力をそのまま一時ファイルに渡し、`python -X utf8 <work_records.py> apply --vault <記憶フォルダの絶対パス> --approval <prepareのapproval> <準備出力.json>` を実行する。承認値は提示した内容・パス・版を照合するために使う。承認の根拠は利用者の実際の発言とする。

対象や内容が既存タスクと異なる場合は差分を示し、既存IDで編集を提案する。保存失敗、版違い、読み戻し不一致の場合は状態を確認し、成功した範囲を伝える。

`scripts/` を実行できない環境では、同じ順で手で行う。最新の内容を読み、変更の対象と差分を見せ、利用者が確定したら書き（既存の行は消さない。上書きできないコネクタでは `memory-conventions` の手順）、読み戻して確かめる。
