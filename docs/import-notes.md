# 取り込みメモ

業務フォロー・資格学習・スキル開発・記憶管理の17スキルと土台のスクリプト群は、別の環境で運用していたプラグイン（Work Agent v0.9.14）から取り込み、2026-11-21 に `skills/`・`scripts/`・`references/`・`hooks/`・`examples/` へ統合した（1つのプラグインにした）。

## 取り込まなかったもの

- 特定の組織・環境に固有のスキル（クラウド構成の操作・設定差分レビュー、および配色と作例がその環境向けの図解スキル）。図解の仕組み自体は汎用なので、必要なら別途作る
- 他のリポジトリ由来のスキル（コード実装・差分レビュー・日本語の推敲）。必要なら各自で別に入れる

## 取り込んだもの（17スキル＋土台）

- 記憶管理：memory-record、memory-recall、memory-consolidate（作法は memory-conventions が正。使い分けは各手順書の冒頭）
- 業務フォロー：work-watch、work-weekly-report、work-reply-draft、work-organize、work-improvement、work-browser
- 資格学習：study-input、study-practice
- スキル開発：skill-architecture、skill-harness、skill-test
- その他：file-organization-guide、output-format、visualize
- 土台：`scripts/`（記憶・タスク・週報の Python と、設定を読む `work_config.py`）、`references/`（記憶と学習の参照文書）、`hooks/`、`examples/`

## 今後の課題

- ~~Codex 専用の部分（会話の記録・経過時間・Outlook 接続・hooks の形式）を、差し替えられる層にして Claude Code 用を実装する~~（済み。2026-11-22、`scripts/work_host.py`・`hooks/hooks.json`）
- ~~Slack・Outlook・Teams・Zoom の決め打ちを設定で選べる形にする（Gmail・Google カレンダーも選べるように）~~（済み。2026-11-22、設定の `services`）
