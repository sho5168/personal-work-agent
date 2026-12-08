# 取り込みメモ

業務フォロー・資格学習・スキル開発・記憶管理のスキルと土台のスクリプト群は、作者が以前から使っていた別のプラグインから汎用部分を取り込み、2026-11-21 に `skills/`・`scripts/`・`references/`・`hooks/`・`examples/` へ統合した（1つのプラグインにした）。

現在の状態：Codex は入口として戻した（`.codex-plugin/`）。`hooks/` は Claude Code（`hooks.json`）・Codex（`codex.json`）・Cursor（`cursor.json`）用で、Claude Code の自動読み込みはプラグインの `hooks/hooks.json` が行う（旧方式で利用者の設定に登録した分は `setup.py --claude-autoload off` で外す）。

## 取り込まなかったもの

- 特定の組織・環境に固有のスキル
- 他のリポジトリ由来のスキル（コード実装・差分レビュー・日本語の推敲）。必要なら各自で別に入れる

## 取り込んだもの（7スキル＋土台）

- 業務フォロー：work-organize
- 資格学習：study-input、study-practice
- スキル開発：skill-architecture、skill-harness、skill-test
- その他：visualize
- 土台：`scripts/`（記憶・タスクの Python と、設定を読む `work_config.py`）、`skills/*/references/`（各手順書が持つ参照文書。記憶と学習）、`hooks/`、`examples/`

## 今後の課題

- ~~Codex 専用の部分を差し替えられる層にして Claude Code 用を実装する~~（済み。2026-11-22、`scripts/work_host.py`・`hooks/hooks.json`）。その後 Codex 用の部分は外した
- ~~Slack・Outlook・Teams・Zoom の決め打ちを設定で選べる形にする（Gmail・Google カレンダーも選べるように）~~（済み。2026-11-22、設定の `services`）
