# 互換の一覧（personal-work-agent だけのもの）

古い形（名前・書式・方式）を読み続けるための処理のうち、**このプラグインだけが持つもの**を、ここに1か所で並べる。今は残しているが、いずれ外す。

one-memory から写したスクリプト（`vault_names.py`・`usage_categories.py`・`plugin_identity.py`・`setup.py` など）の互換は、**one-memory の `docs/compat.md`** に載っている。写したファイルはここで直さない（正本は one-memory）ので、一覧もそちらを見る。

| 何を読むか | どこ | 入った版 | 外す予定 |
|---|---|---|---|
| 試験の記録の旧い置き場 `<業務フォルダ>/資格/学習データ`（新しい `exams/records` が無く、旧い方があるときだけ使う） | `scripts/agent_paths.py`（`LEGACY_UNDER_BUSINESS`・`rel()`） | 0.13.0 | 未定（移行の段で `exams/records` へ動かせるようにしてから。利用者の記録の置き場を動かすので、確認が要る段になる） |
| 設定ファイルの `paths` に旧い雛形が書いた既定値そのままの値があるとき、「未指定」とみなす | `scripts/agent_paths.py`（`rel()`） | 0.14.3 | 未定（旧い雛形で作った設定ファイルが残らなくなってから） |
| 設定ファイルの旧い見出し「AI利用の分類」を、AI 利用の報告・分類の読み取りでも読む（「ログの分類」が無いときだけ） | `scripts/ai_usage_categories.py`・`ai_usage_count.py`・`ai_usage.py`・`memory_extension.py`（読む処理の本体は写し側の `usage_categories.py`） | 0.9.0 より前（推測） | one-memory が外すとき（`docs/compat.md` の同じ行）に合わせる |
| タスク一覧の状態「中断」を「待ち」として読む（書き戻すときは「中断」のまま保つ） | `scripts/task_memory.py`（`STATES`） | 0.9.0 より前（推測） | 未定（利用者の tasks.md に「中断」が残らなくなってから） |
| 旧い入口 `scripts/agent_workflow.py`（記憶の検索・記録の一括保存・作業の再開の3つを1本で持っていた）。同じ呼び方（`search`・`finish`・`checkpoint`）と、`finish`・`inside`・`digest`・`search_memory`・`checkpoint`・`resume` の名前を、薄い入口として残す（実体は `memory_quality.py`・`work_records.py`・`work_checkpoint.py`） | `scripts/agent_workflow.py` | 0.24.0 | 未定（記憶フォルダの手順書・定期実行の指示文・利用者のメモが `agent_workflow.py` を呼ばなくなってから） |
| 旧い入口 `scripts/agent_config.py`（置き場と接続先を1本で持っていた）。`import agent_config` で使えた名前（`rel`・`DEFAULT_PATHS`・`LEGACY_UNDER_BUSINESS`・`UnsetPath`・`exam_records`・`services`・`require_service`・`ServicesNotSet`・`display_name`・`calendar_url` など）を、同じものとして再公開する薄い入口として残す（実体は `agent_paths.py`・`agent_services.py`） | `scripts/agent_config.py` | 0.25.0 | 未定（利用者の手順書・個人のスクリプトが `agent_config` を読み込まなくなってから） |
| 旧い入口 `scripts/work_memory_boot.py`（セッション開始の記憶の要点に、案件の手順文を足して出していた）。`--print`・`--host … --format …`・`--write-file` と、`shell_quote`・`project_rules`・`rules_prefix` の名前を、これまでと同じ出力で残す。フックの定義ファイルは、0.26.0 から one-memory の `scripts/hook.py` を呼ぶ（案件の手順文は部品 `project_rules`。`memory_extension.hook_components`）。古い登録・手での実行・`rules/AGENTS.md` の `--print` が使う | `scripts/work_memory_boot.py`（`project_rules`・`shell_quote` の正本は one-memory の `recall_project.py`） | 0.26.0 | 未定（古い登録が残っていないと分かってから。`--print` は残す） |
| 旧い呼び方 `scripts/chat_memory.py hook`（Codex の Stop・Interrupt のフック）。定義ファイルは `hook.py stop|interrupt --host codex` に変わったが、`chat_memory.py hook` も同じ記録を残す（違い: こちらは `{}` を出し、`hook.py` は何も出さない）。中身は `chat_events.hook_payload` を共有する | `scripts/chat_memory.py`・`chat_events.py` | 0.26.0 | 未定（古い登録が残っていないと分かってから） |
| 設定の `paths.business_root` を、案件の想起（one-memory の `recall_project`・`source_cards`）にも効かせる（差し込み口 `business_root`）。`agent_paths.rel('business_root')` は、設定の値が先、無ければ one-memory の `vault_names.business_folder` に任せる（旧い2列の表のラベル推定もそちら） | `scripts/memory_extension.py`（`business_root`）・`agent_paths.py` | 0.26.0 | 未定（`paths.business_root` を書く利用者がいなくなってから） |

## 規則

- 新しい互換（旧い形を読み続ける処理）は、この表に足す。足す前に、**移行の段として実装できないか**を考える。段にすれば、控えを取って新しい形へ直せるので、互換の処理を外せる。形式を変える段は one-memory の `scripts/migrate.py` に足し、ここへ写す（`CONTRIBUTING.md`）
- 表の「入った版」は `git log -S` で調べた版。確かでないものは「推測」と書く
- 写したファイル（`tools/ONE_MEMORY_UPSTREAM.json` に載るもの）の互換は、ここに書かず one-memory の一覧に任せる
