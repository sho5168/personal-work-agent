# 変更履歴

版ごとに、新しいものを上に書きます。どの版にも「既存ユーザーへの影響」の行を必ず付けます（`なし` / `自動で移行` / `操作が必要（…手順…）` のどれか）。点検は `tests/test_changelog.py` が行います。

## 1.5.0

- Codex のメモリ（`$CODEX_HOME` か `~/.codex` の下の `memories/`、無ければ `memories_v2/`）も整える対象にした。ホストごとの違いは `scripts/claude_memory.py` の `projects()`（`host` 欄）に集め、点検・控え・適用・承認の印は Claude Code と同じ仕組み。Codex のメモリは Codex が作る生成物なので、読むだけが基本。`rollout_summaries/`・`skills/`・`raw_memories.md`・`memory_summary.md` は触らない。frontmatter・目次の上限は当てない。適用は `auto` モードでも承認の印が毎回要る。控えは `backups/codex/`。`{"codex": false}`（`~/.claude/memory-dreaming/settings.json`）で対象から外せる。`memory_hook.py` の `session_start(event, host=)` が入口ごとのメモリを点検できるようにした（Codex 用の登録は personal-work-agent・one-memory の `hook.py` 側。単体のフックは Claude Code のまま）。Codex のメモリがある人は、点検の一覧に `codex` が増える
- 既存ユーザーへの影響: なし

## 1.4.0

- このリポジトリは、[personal-work-agent](https://github.com/sho5168/personal-work-agent) の `export/memory-dreaming/` から書き出す生成物になった。正本は personal-work-agent だけで、ここでは直さない（`EXPORTED_FROM.json` に全ファイルの sha256 を記録し、`tests/test_exported_from_pwa.py` が直接の変更を見つけて落とす）。これまでの「ここが正本で、one-memory へ同期する」は止めた
- `CLAUDE.md`・`CONTRIBUTING.md` を新しい向きに直した。スクリプトと手順書の中身・設定の場所は変わらない（作り方だけが変わった）
- 既存ユーザーへの影響: なし

## 1.3.0

- 更新の安全: 変更履歴（このファイル）と影響欄の点検、互換の一覧（`docs/compat.md`）、既存ユーザーの状態からの試験（`tests/test_upgrade.py`）を足した。
- 既存ユーザーへの影響: なし

## 1.2.2

- 監査の強化: 計画の project 欄・制御文字・Windows の末尾の点・承認の印の扱いを厳しくした。
- 既存ユーザーへの影響: なし

## 1.2.1

- 監査の指摘: 計画の対象フォルダを自動メモリに限った。
- 既存ユーザーへの影響: なし

## 1.2.0

- フックの二重実行を防ぎ、dream の説明を整えた。
- 既存ユーザーへの影響: なし
