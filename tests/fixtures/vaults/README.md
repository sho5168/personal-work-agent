# 古い版の記憶フォルダの見本

`tests/test_upgrade.py` が、ここにある見本を一時フォルダへ写して、今のコードで移行・読み込み・追記までできること（行が1つも減らないこと）を確かめる。

## 作り方

- 各フォルダ名は、その版のプラグイン（`.claude-plugin/plugin.json` の `version`）。**その版の本物のコード**（`git worktree add /tmp/pwa-<版> <コミット>`）で作った
- 手順: 偽のホーム・設定ファイル（`WORK_AGENT_CONFIG`）・端末名（`WORK_AGENT_DEVICE=pc-a`）を指定し、その版の `scripts/setup.py --vault <一時フォルダ> --host claude-code --yes` で記憶フォルダを作る → その版の `scripts/memory_append.py` で決定2件・日記のログ3行（うち1行は「[不満] 」で始まる行）を足す → タスク一覧（`tasks.md`）を作り、その版の `task_memory.save_task` で1件足す → 案件のノートを足す（0.22.0 は `work/sample-project/Lessons/closing.md`、それ以前は1ファイルの `work/sample-project.md`）→ その版の `memory_compile.py` を動かす
- 中身は、作り物の一般的な文だけ（個人の値は入れない）
- `.agent/`（ロック・boot.md・索引・タスクの控え。一時フォルダの絶対パスが入るうえ、作り直せる）と `*.lock` は入れていない。形式の印も、この見本には無い（古い記憶フォルダの再現）
- one-memory 側の見本（`one-memory/tests/fixtures/vaults/`）は、写していない。ここは personal-work-agent の版で作る

| フォルダ | コミット | 補足 |
|---|---|---|
| `0.16.1/` | `b9c23f9` | `setup.py --ledger off`（台帳なし。決定ログ・日記へ直接書く形）。案件は1ファイルのメモ |
| `0.20.1/` | `a21837f` | 台帳あり（新しい記憶フォルダの既定）。案件は1ファイルのメモ |
| `0.22.0/` | `1f50712` | 台帳あり。案件フォルダ（Lessons/）あり（0.23.0 の直前） |

## 版を出すたびに

版を上げるたびに、その版のコードで見本を1つ足す（`tests/fixtures/vaults/<版>/`）。形式を変える版（`FORMAT` を上げる版）では、必ずその前の版の見本が移行を通ることを確かめる（`docs/migrations.md`）。形式の変更は one-memory で行い、ここへ写す。
