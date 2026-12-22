# 互換の一覧

古い形（名前・書式・方式）を読み続けるための処理を、ここに1か所で並べる。今は残しているが、いずれ外す。記憶まわりの共有スクリプト（`vault_names.py`・`usage_categories.py`・`plugin_identity.py`・`setup.py` など。one-memory とは別のリポジトリで、似た写しがあちらにもある）の行も、この表に含む（「入った版」は、共有スクリプトの行では one-memory の版番号。このプラグインの版とは別）。


| 何を読むか | どこ | 入った版 | 外す予定 |
|---|---|---|---|
| 旧名の設定ファイル `設定.md`（`settings.md` が先、無ければ読む） | `scripts/vault_names.py`（`SETTINGS_NAMES`）・`vault_settings.py`・`setup.py`（あれば設定ファイルを作らない）、`skills/memory-conventions` | 0.1.0（最初から） | 未定（移行の道具へ移したあと。`settings.md` へ名前を変える段として） |
| 旧いプラグイン名 `agent-memory-dreaming`（入っているとみなす・導入先の探索） | `scripts/plugin_identity.py`（`LEGACY`）・`doctor.py`・`work_host.py`・`setup.py`（`OLD_AUTOLOAD_DIR_NAMES`） | 0.9.0 | 未定（旧名の利用者がいなくなってから） |
| 旧名の導入先でも起動役が探す | `scripts/boot_launcher.py`（`OLD_NAME`） | 0.5.0 | 未定（旧い方式の登録 `--claude-autoload` をやめるときに一緒に） |
| 旧い方式の自動読み込み（利用者の settings.json への登録）の取り外し・二重にならない判定 | `scripts/setup.py`（`--claude-autoload on/off`）・`boot_launcher.py`・`doctor.py` | 0.2.0 | 未定（利用者の登録が残っていないと分かってから） |
| 日記のログの古い形の行（`- HH:MM 内容`。`--time` で書ける） | `scripts/memory_append.py` | 0.1.0（最初から） | 未定（記憶フォルダの古い行は書き換えないので、読む処理は残す） |
| 旧名の `now_jst`・`today_jst`（中身はローカル時刻） | `scripts/vault_tools.py` | 0.10.1（日付をローカル時刻にそろえたとき） | 未定（外側のプラグインが使わなくなってから） |
| 記憶フォルダの形式の印が無い（legacy）ものを形式 1 として読む | `scripts/vault_format.py`・`migrate.py` | 0.17.0 | 移行で印を足したあとも、印の無いフォルダは読めるまま残す |
| 設定ファイルの「テーマ別フォルダの構成」の表が2列（キーの列が無い）のとき、ラベルの言葉（好み・本人 など）から置き場所を推す | `scripts/vault_names.py`（`theme_hint`） | 0.18.0 | 3列目のキーが入る移行（`0002-theme-keys`）のあとも、2列の表は読めるまま残す（キーがある表はキーが先） |
| 設定ファイルの表のキー列が無い（2列の）とき、案件・業務のフォルダをラベルの言葉（案件・業務・仕事。進め方・好み・人の行は後回し）から推す | `scripts/vault_names.py`（`business_folder`） | 0.19.0（personal-work-agent の `agent_paths` から移した） | 0.18.0 の移行（`0002-theme-keys`）のあとも、2列の表は読めるまま残す（キーがある表はキーが先） |
| 旧い単独のフックの呼び方（`memory_boot.py`・`memory_recall.py` を、定義ファイルや古い登録が直接呼ぶ） | `scripts/memory_boot.py`・`memory_recall.py`・`boot_launcher.py` | 0.19.0（定義ファイルが `hook.py` に変わった版） | 未定（古い登録が残っていないと分かってから。当面は単独でも同じ出力で動く） |
| | 原本の横の要約カード | 案件の原本カード（`Source-Cards/`） |
| 置き場 | 原本の横の `<原本名>.<拡張子>.md`（例: `見積書.pdf.md`） | 案件フォルダの `Source-Cards/<資料ID>.md` |
| 作り手 | 記憶整理（dreaming）が作る。枠（`type: source`・`file:`・`kind:`）つきの Markdown | `source_cards.py` が登録する。行は `- 用途:`・`- 原本:`（記憶フォルダからの相対パス）・`- 版:`・`- シート:` か `- ページ:`・`- SHA256:` |
| 仕事 | 目次・検索が、md でない原本の中身を知るための要約（`vault_check` の `cards_*` が点検） | 頻用する設計 Excel・手順書 PDF の、指定シート・ページを開く前の確かめ（原本の SHA-256 が一致すれば `verified=true`。`recall_project.py search` が返す） |
| 実装 | `scripts/memory_compile.py`・`vault_check.py`・`vault_frontmatter.py` | `scripts/source_cards.py`・`recall_project.py`・`checked_storage.py` |
| 試験の記録の旧い置き場 `<業務フォルダ>/資格/学習データ`（新しい `exams/records` が無く、旧い方があるときだけ使う） | `scripts/agent_paths.py`（`LEGACY_UNDER_BUSINESS`・`rel()`） | 0.13.0 | 未定（移行の段で `exams/records` へ動かせるようにしてから。利用者の記録の置き場を動かすので、確認が要る段になる） |
| 設定ファイルの `paths` に旧い雛形が書いた既定値そのままの値があるとき、「未指定」とみなす | `scripts/agent_paths.py`（`rel()`） | 0.14.3 | 未定（旧い雛形で作った設定ファイルが残らなくなってから） |
| 新しく作る記憶フォルダの既定の名前を `Agent Memory` にした（旧い既定は one-memory の `AgentMemory`・PWA の `PersonalAgent`）。同じ場所に旧い名前のフォルダが既にあれば、候補の一覧でもそのフォルダを出す。既にある記憶フォルダは、名前を変えない・動かさない（フォルダの名前は設定の `vault` のパスが決めるので、更新で何も変わらない） （upkeep: vault-folder-name） | `scripts/setup.py`（`existing_or_default`・`LEGACY_FOLDER_NAMES`）・`scripts/upkeep_rules.py`（`LEGACY_VAULT_FOLDER_NAMES`） | 0.35.0 | 未定（旧い名前の記憶フォルダが残らなくなってから。利用者のフォルダなので、こちらからは動かさない） |
| 設定ファイルの旧い見出し「AI利用の分類」を、AI 利用の報告・分類の読み取りでも読む（「ログの分類」が無いときだけ）。移行の段 `0003-schedule-labels` が、見出しの行が `## AI利用の分類（ai-usage）` と一字一句同じときだけ、新しい見出しに直す （upkeep: settings-heading-log-categories） | `scripts/ai_usage_count.py`・`ai_usage.py`・`memory_extension.py`（読む処理の本体は写し側の `usage_categories.py`） | 0.9.0 より前（推測） | 未定（旧い見出しの設定ファイルが残らなくなってから） |
| タスク一覧の状態「中断」を「待ち」として読む（書き戻すときは「中断」のまま保つ） | `scripts/task_memory.py`（`STATES`） | 0.9.0 より前（推測） | 未定（利用者の tasks.md に「中断」が残らなくなってから） |
| 設定の `paths.business_root` を、案件の想起（one-memory の `recall_project`・`source_cards`）にも効かせる（差し込み口 `business_root`）。`agent_paths.rel('business_root')` は、設定の値が先、無ければ one-memory の `vault_names.business_folder` に任せる（旧い2列の表のラベル推定もそちら） | `scripts/memory_extension.py`（`business_root`）・`agent_paths.py` | 0.26.0 | 未定（`paths.business_root` を書く利用者がいなくなってから） |
| 旧い表示名の依頼文を、新しい依頼文と同じに扱う: `dreaming の手順で夜間の整理をして`・`self-improvement の手順で自己改善の点検をして`・`ai-usage の手順で今週のAI利用の図を作って`・`ai-usage の手順で今月のAI利用の図を作って（今月の最後の平日だけ）`。旧い依頼文で登録した定期実行はそのまま動く（`setup` の「古い登録の見直し」が新しい依頼文へ直す案を出す） （upkeep: memory-tidy, self-improve, weekly-report, monthly-report） | `skills/dreaming/SKILL.md`・`skills/self-improvement/SKILL.md`・`skills/ai-usage/SKILL.md`・`skills/setup/SKILL.md`・`docs/scheduling.md`。旧い名前の説明は各スキルの description にも呼び出しの言葉として残す | 0.29.0 | 未定（旧い依頼文の登録が残らなくなってから。0.30.0 より前には外さない） |
| 旧い既定の時刻（メールの確認 毎日 9:15・12:00・18:00 と 毎日 9:00・12:00・15:00・18:00 と 毎日 8:45・12:00・15:00・16:45 と 毎日 8:30・12:00・15:00・16:40 と 毎日 8:30・12:00・15:00・16:30、今日の予定 月〜金 9:00、Agent自己改善 月・水・金 10:00 と 月〜金 16:45、週次活動レポート 毎週金曜 16:15・16:30・16:50、月次活動レポート 毎月の最後の平日 16:30）で登録した定期実行を、新しい既定（メールの確認 月〜金 8:30・12:00・15:00・16:30、週次活動レポート 毎週月曜 9:00（先週ぶん）、月次活動レポート 毎月の最初の平日 9:10（先月ぶん）、Agent自己改善 月〜金 16:40、今日の予定 月〜金 8:45）へ直す案として見直しに出す。旧い時刻のままのものだけで、利用者が自分で変えた時刻には触れない（upkeep: mail, weekly-report, briefing, self-improve, monthly-report） | `scripts/upkeep_rules.py`（`SCHEDULES` の旧い形） | 0.35.5 | 未定（旧い時刻の登録が残らなくなってから） |
| 日次点検（月〜金16:45）を記憶整理（17:00）に統合した。旧い依頼文 `定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して` で登録した定期実行は、害なく動く（日記の拾い直しだけを行う。記憶整理と同じ手順）。`setup` の「古い登録の見直し」が、消す案を出す （upkeep: daily-check） | `docs/scheduling.md`（「旧い依頼文も動く」）・`skills/setup/SKILL.md` | 0.30.0 | 未定（日次点検で登録した定期実行が残らなくなってから）。0.31.0 でチャットの記録漏れの確認を外したので、動くのは拾い直しだけ |
| 日記のログの旧い名前の行（`夜間の整理`・`自己改善の点検`・`エージェント自己改善`・`AI利用の図`）を、新しい名前（`記憶整理`・`Agent自己改善`・`週次活動レポート`・`月次活動レポート`）と並べて、数えない行として読む （upkeep: diary-old-names） | `scripts/usage_categories.py`（`AUTOMATED_PHRASES`） | 0.29.0 | 未定（記憶フォルダの日記に旧い名前の行が残らなくなってから。日記は利用者のデータなので書き換えない） |
| 設定の旧い欄 `夜間の整理：` を、新しい欄 `記憶整理：` と同じ意味で読む（雛形の差し込みも、どちらの欄にも効く）。欄の名前だけを、移行の段 `0003-schedule-labels` が `記憶整理：` に直す（控えを取ってから。欄の値は変えない。新しい欄がすでにあるときは直さない。規則は `scripts/upkeep_rules.py`）。読む処理は、直す前の形も読み続ける （upkeep: settings-label-memory-tidy） | `scripts/memory_extension.py`（`starter_text`）・`skills/setup/SKILL.md` | 0.29.0 | 未定（旧い欄の設定ファイルが残らなくなってから） |
| 設定の旧い欄「残す日数」（古い定期実行の会話のアーカイブ）の既定を 2日から1日にした。雛形が書いた旧い既定の行 `- 残す日数：2（既定。これより新しい定期実行の会話は残す）` と一字一句同じときだけ、移行の段 `0003-schedule-labels` が1の行に直す（控えを取ってから。自分で変えた値・書き方を変えた行は直さない）（upkeep: settings-keep-days-default-1） | `scripts/run_chat_cleanup.py`（`DEFAULT_KEEP_DAYS`）・`skills/dreaming/SKILL.md`・`templates/settings.md` | 0.41.1 | 未定（旧い既定の行を持つ利用者が残らなくなったら） |
| 業務ルール（`business-rules.md`）が無い記憶フォルダでは、設定ファイルの旧い4つの節（予定（カレンダー）の権限・メールの権限と宛先・取り消せない操作の扱い・タスク管理ファイルの例外ルール）を、これまでどおり読む（セッション開始の要点・手順書）。移行の段 `0005-business-rules` が、`business-rules.md` を無いときだけ作り、4つの節の例でない行を「引き継ぎ」の行として移し、設定ファイルのその節を「移しました」の1行にする（控えは `archive/migrations/`。点検の欄は未設定のまま）。すでに `business-rules.md` があるときは触らない（upkeep: business-rules-created） | `scripts/memory_extension.py`（`rules_sections`・`replaced_headings`・`KEY_HEADINGS`）・`memory_boot.py`・`business_rules.py`・`migrate.py`、`skills/agent-core`・`briefing`・`mail-check`・`work-organize`・`work-setup` | 0.51.0 | 未定（旧い4つの節だけの設定ファイルが残らなくなってから） |
| 設定ファイルに節「監査する業務スキル（audit）」が無いとき、スキルを「未定」として読む（業務スキルかを、スキルの印 `metadata` の `audit`、次に節、の順で決める。どちらも無ければ初めて使うときに1回だけ尋ねて、節に書く）。0.54.1 までは、同梱でないスキルは全部、業務スキルとして点検した （upkeep: audit-settings-section） | `scripts/audit_skills.py`・`audit_gate.py` | 0.55.0 | 未定（既存のスキルに印か節の行がそろってから） |

## 要約カードは2種類ある（互換ではなく、別の仕事）

名前が似ているが、同じ概念ではない。どちらも読み書きを変えず、別々のまま残す（統合しない）。

| | 原本の横の要約カード | 案件の原本カード（`Source-Cards/`） |
|---|---|---|
| 置き場 | 原本の横の `<原本名>.<拡張子>.md`（例: `見積書.pdf.md`） | 案件フォルダの `Source-Cards/<資料ID>.md` |
| 作り手 | 記憶整理（dreaming）が作る。枠（`type: source`・`file:`・`kind:`）つきの Markdown | `source_cards.py` が登録する。行は `- 用途:`・`- 原本:`（記憶フォルダからの相対パス）・`- 版:`・`- シート:` か `- ページ:`・`- SHA256:` |
| 仕事 | 目次・検索が、md でない原本の中身を知るための要約（`vault_check` の `cards_*` が点検） | 頻用する設計 Excel・手順書 PDF の、指定シート・ページを開く前の確かめ（原本の SHA-256 が一致すれば `verified=true`。`recall_project.py search` が返す） |
| 実装 | `scripts/memory_compile.py`・`vault_check.py`・`vault_frontmatter.py` | `scripts/source_cards.py`・`recall_project.py`・`checked_storage.py` |

案件の原本カードの形式（行の名前・`Source-Cards/` の置き場）は、personal-work-agent が作った既存のカードをそのまま読み書きする。変えない。

## 外した機能

| 外したもの | 利用者の設定に残っていたとき | 外した版 |
|---|---|---|
| チャットの記録漏れの確認（Codex だけ。`scripts/chat_memory.py`・`chat_events.py`・`chat_queue.py`・`chat_review.py`・`chat_weekly.py`、`hooks/codex.json` の Stop・Interrupt、`hook.py` の部品 `chat_record`、`dreaming` の Codex の手順、`docs/scheduling.md` の手順、旧い日次点検の定期実行） （upkeep: daily-check） | 記憶フォルダの `.agent/chat-changes/` と、Codex の設定フォルダの `work-followup-memory.json` は、使われなくなるだけで、消してよい（害はない）。旧い Codex のフックの定義が `hook.py stop` や `hook.py interrupt` を呼んでいても、何もせず静かに終わる（終了コード 0）。旧い日次点検の定期実行（`定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して`）は、日記の拾い直しだけを行うので害はなく、`setup` の「古い登録の見直し」が消す案を出す | 0.31.0 |
| ニュース（`briefing` のニュースの節・`scripts/news_freshness.py`・設定の「今日の予定」欄のニュースの指定）。`briefing` は、カレンダーと記憶のタスクから今日必要なものだけを届ける （upkeep: removed-news） | 設定に残ったニュースの欄は読まないだけ（消さなくてよい） | 0.31.0 |
| 定期のタスク完了確認（`work-organize` の `references/completion.md`）。タスク管理（`task_board.py`）は残り、朝の今日の予定に今日のタスクを渡す役になる （upkeep: task-completion-check） | 承認済みの定期完了確認の定期実行が残っていても、手順が無いので、消してよい | 0.31.0 |
| タスクの画面（`scripts/task_board.py` を引数なしで動かす／`--port`・`--open`・`--calendar-file` で開くブラウザの画面。`scripts/task_board_server.py`・`task_board_page.py`、設定の `calendar_url` と `paths.calendar_events`、予定ファイルの形式の節）。タスクの読み書き（`--list`・`--query`・`--project`・`--status`・`--due`・`--save`）・`task_memory.py`・`work_records.py` は残り、朝の今日の予定に今日のタスクを渡す役は変わらない。旧い呼び方は、案内を1行出して終了コード 2 で止まる（上の4つの指定は、案内を出すために受け付けるだけ） （upkeep: removed-task-screen） | 記憶フォルダの予定ファイル（`.agent/calendar.json` など、設定 `paths.calendar_events` の置き場）は、読まれなくなるだけで消されない（消してよい。利用者のファイルなので、こちらでは消さない）。設定ファイル（`~/.work-agent/config.json`）の最上位の `calendar_url` は、更新のあとの自動の直し（`upkeep`）が、控えを取ってから外す。`paths` の中の `calendar_events` は読まれないだけで、残ってよい（害はない）。タスク一覧（`tasks.md`）は何も変わらない | 0.34.0 |
| 分野モジュール（設定の「分野モジュールの一覧」の表、`agent-core` の呼び出し、`briefing` の分野ごとの別便）と、初期インタビューの職種・担当業務の質問 （upkeep: removed-domain-modules） | 表も職種の行も読まないだけで、消さなくてよい（害はない。スクリプトはどちらも読んでいなかった）。`briefing` は「今日の予定」だけを届ける | 0.31.0 |
| AI 本体のメモリの整理（`dream` スキルと点検のフック）。記憶フォルダの記憶整理（`dreaming`）は残る （upkeep: agent-memory-tidy） | 自分で作った「dream の手順でメモリを整理して」の定期実行は、手順が無いので消すか、単体の memory-dreaming を入れて使う。`~/.claude/memory-dreaming/` の設定と控えはそのまま残る | 0.68.0 |
| タスク一覧（`tasks.md`）が記憶フォルダに無い状態を、読むときは「タスク0件」として扱う（`task_board.py --list`・`--query`・`--due today`。何も作らない）。0.40.0 より前の版は初回設定で作らなかったため、既存の記憶フォルダには無いことがある。無いときだけ、更新のあとの自動の直し（移行の段 `0004-starter-files`）が空の一覧を作る（既にあるファイルは読みも書きもしない。エージェントが利用者の一覧を書き換えない約束は、この作成には当たらない。空の新規作成だけ） （upkeep: task-list-created） | `scripts/task_memory.py`（`snapshot` の `missing_ok`・`EMPTY_TEXT`）・`scripts/memory_extension.py`（`starter_files`）・`scripts/migrate.py` | 0.40.0 | 未定（既存の記憶フォルダに空の一覧が行き渡ってから。読む側の「無いときは0件」は残してよい） |
| 設定の `vault_skills_trust`（記憶フォルダのスキルを写してよいかの答え）が無くても、写したスキル（印 `.from-vault`）が PC に既にある人は、更新前から使っていたとみなして信頼済みにする（尋ねない。次の会話の開始時に `trusted` を記録する）（upkeep: vault-skills-trust） | `scripts/work_skills.py`（`trust_state`・`has_legacy_copies`） | 0.47.0 | 未定（更新前から使っている人が、みな答えを記録してから） |

## 外した入口

| 外したもの | 代わりに使うもの | 外した版 |
|---|---|---|
| `scripts/agent_workflow.py`（`search`・`finish`・`checkpoint`） | 記憶の検索は `memory_quality.py search`、記録の一括保存は `work_records.py`、作業の区切りと再開は `work_checkpoint.py`（出力と名札は同じ） | 0.27.0 |
| `scripts/agent_config.py`（`import agent_config`） | 記憶フォルダの中の置き場は `agent_paths.py`、接続先は `agent_services.py`（名前は同じ） | 0.27.0 |
| `scripts/chat_memory.py hook` | 0.27.0 では Codex の Stop・Interrupt を `hook.py stop|interrupt --host codex` へ移した。0.31.0 で `chat_memory.py` ごと外した（下の「外した機能」） | 0.27.0 |
| `scripts/work_memory_boot.py`（`--print --host …`・`--format`・`--write-file`・`shell_quote`・`project_rules`） | 手で読むときは `hook.py session-start --host <入口> --print`（案件の手順文を先頭に付けた記憶の要点。出力は同じ）。フックは 0.26.0 から `hook.py <イベント> --host <入口>`。`shell_quote`・`project_rules` は `recall_project.py` | 0.27.0 |
| `scripts/output_format.py`（SessionStart で出力形式の規則を出すだけの旧い単独のフック。`INSTRUCTION`）・`setup.py self-test` | フックは `hook.py session-start --host <入口>`（出力形式の規則は `memory_boot.INSTRUCTION` に移した。文は同じ）。`setup.py` の自己点検は `tests/test_setup_self_test.py` | 0.65.3 |

どれも、プラグインが利用者の PC や記憶フォルダへ書いたものは無い（フックの定義はプラグインの中にあり、更新で入れ替わる。手順書・雛形・定期実行の文面にも名前は無かった）。自分で書いたスクリプト・定期実行の指示文・メモが旧い名前を呼んでいるときだけ、上の表のとおり直す。

## 規則

- 旧い形を持つもの（定期実行の名前・時刻・依頼文、設定の欄の名前）を変える、または機能を外すときは、`scripts/upkeep_rules.py` に規則を足し、この表の行の頭に `（upkeep: <規則の id>）` を付ける（利用者の文章・日記など、規則が要らないときは、`NO_RULE` に理由を足して、その id を書く）。足さないと `tests/test_upkeep.py` が落ちる（`docs/upkeep.md`）
- 新しい互換（旧い形を読み続ける処理）は、この表に足す。足す前に、**移行の段として実装できないか**を考える。段にすれば、控えを取って新しい形へ直せるので、互換の処理を外せる。形式を変える段は `scripts/migrate.py` に足す（`CONTRIBUTING.md`）
- 表の「入った版」は `git log -S` で調べた版。確かでないものは「推測」と書く
- one-memory の同じスクリプトにも同じ互換があるときは、one-memory のリポジトリ側の一覧にも別に書く（このリポジトリと one-memory は、別々に直す）
