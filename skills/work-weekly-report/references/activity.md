# 週次・月次の活動レポート

指定された記憶フォルダと日本時間の対象期間を使う。週次は前週月曜から日曜、月次は前月の暦月を使う。

1. 週次は [activity_time.py](../../../scripts/activity_time.py) を `--vault <記憶フォルダの絶対パス> collect <候補JSON>` で実行する。関連する短い根拠から行ごとの `project` と `evidence` を埋める。案件不明は「未分類」。その結果を `--vault <同じフォルダ> record <分類済みJSON>` で保存する。月次は保存済みの日次記録を使う。
2. 同じスクリプトの `--vault <記憶フォルダ> summary <開始日> <終了日> <時間集計JSON>` で期間を集計する。未取得や未終了の時間はゼロに換算しない。
3. PNG作成にはPillowを利用できるPythonで [activity_report.py](../../../scripts/activity_report.py) に画像入力JSONと未使用の出力フォルダを渡す。入力には `kind`（weeklyまたはmonthly）、`period_end`、`generated_on`、`activity_time`（時間集計JSONの全体）、`coverage`（過去8週または6か月の各末日と確認状態）、`items`（成果と根拠）、`highlights`、`progress`、`priorities`、`limits`、`undated_count`、`image_note` を入れる。文字数・件数・期間の検証結果に従って整える。
4. PNGと時間集計の一致、未取得の表示、見切れを確認する。保存の依頼がある場合は、指定先に保存して読み戻す。
