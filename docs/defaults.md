# この版の既定の形（手本）

<!-- このファイルは scripts/upkeep.py が作る。手で直さない（直すのは scripts/upkeep_rules.py と雛形。そのあと `python -X utf8 scripts/upkeep.py defaults --write`）。 -->

いまの版（personal-work-agent 0.68.0）の既定の形。すでに使っている人の設定・登録・記憶フォルダを、この手本と見比べて、旧い形だけを直す案にする（`docs/upkeep.md`）。機械で読む形は `python -X utf8 scripts/upkeep.py schedules --json`。

**利用者が自分で変えたもの（手本にも旧い形にも一致しないもの）は直さない。**

## 版

- プラグイン: personal-work-agent 0.68.0
- 記憶フォルダの形式: 1（`.agent/format.json` に記録。変えるときは `scripts/migrate.py` の移行の段）

## 記憶フォルダの既定の形

初回設定（`scripts/setup.py`）が、無いときだけ作る。名前は設定ファイルの「起点ファイルの実名」「テーマ別フォルダの構成」で変えてよい（変えたものは直さない）。

- ファイル: index.md・decisions.md・review-notes.md・GOAL.md・settings.md・tasks.md・business-rules.md
- フォルダ（それぞれに README.md と、日記には日付の例のファイル）: diary/・archive/・skills/・work/projects/・profile/・work/・research/

## 新しく作る記憶フォルダの名前

- 初回設定が**新しく**作る記憶フォルダの既定の名前は `Agent Memory`
- 同じ場所に旧い名前（`AgentMemory`・`PersonalAgent`・`agent-memory`）のフォルダが既にあれば、そのフォルダを使う。既にある記憶フォルダの名前は、変えない・動かさない（直す規則は無い）

## 設定ファイルの欄・見出し

設定ファイル（既定 `settings.md`）の、いまの見出し（`## `）:

- 起点ファイルの実名
- 分野の一覧
- テーマ別フォルダの構成
- ストレージ固有の書き込み手順
- 数値の既定の上書き
- 口調と呼び方
- 記憶の種類（types）
- ログの分類（log-categories）
- 定期実行（scheduling）
- 機密の扱い（confidentiality）
- 監査する業務スキル（audit）
- 今日の予定（briefing）
- メールの確認（mail-check）
- work（仕事）

旧い欄・見出しから、いまの名前へ直す規則（移行の段 `0003-schedule-labels`。値は変えない。新しい名前がすでにあれば直さない）:

| 旧い行 | いまの行 | 変えた版 |
|---|---|---|
| - 夜間の整理： | - 記憶整理： | 0.29.0 |
| ## AI利用の分類（ai-usage） | ## ログの分類（log-categories） | 0.9.0 |
| - 残す日数：2（既定。これより新しい定期実行の会話は残す） | - 残す日数：1（既定。これより新しい定期実行の会話は残す） | 0.41.1 |

無いときだけ作るファイル（移行の段 `0004-starter-files`・`0005-business-rules`・`0006-project-folders`。既にあるファイルには触らない・上書きしない）:

| id | ファイル | 役割 | 中身 | 足した版 |
|---|---|---|---|---|
| task-list-created | tasks.md | タスク管理ファイル（設定の「起点ファイルの実名」で名前を変えてよい） | 空のタスク一覧（先頭の行が `<!-- task-memory:v1 -->` の形式と、短い説明） | 0.40.0 |
| business-rules-created | business-rules.md | 業務ルール（設定の「起点ファイルの実名」で名前を変えてよい） | 業務ルールの雛形。更新で作るときは、点検（guard）の欄を未設定にし、設定ファイルの旧い4つの節の中身を「引き継ぎ」の行として移す（欄の値は推し量らない）。設定ファイルのその4つの節は、「business-rules.md（業務ルール）へ移しました」の1行にする | 0.51.0 |
| project-folders-readme-created | work/projects/README.md | 案件のフォルダの置き場の案内（業務フォルダの projects/。業務フォルダの名前は設定の表のキー business で変えてよい） | 案件ごとのフォルダの構成の案内（雛形 templates/folders/projects/README.md）。1案件のフォルダは context.md（案件の文脈）と rules.md（案件のルール）と meetings/。すでにあるファイル・フォルダには触らない。業務フォルダが無い記憶フォルダには、フォルダを新しく作らない | 0.52.0 |

## 設定ファイル（~/.work-agent/config.json）の項目

| id | 項目 | 形 | 足した版 | 更新のときの扱い |
|---|---|---|---|---|
| vault-skills-trust | vault_skills_trust | {"<記憶フォルダの絶対パス>": "trusted" \| "declined"} | 0.47.0 | 記憶フォルダの skills/ を PC のスキルの置き場へ写してよいか、利用者が答えた記録（答えるまで写さない）。項目が無くても、写したスキル（印 .from-vault）が PC に既にある人は、更新前から使っていたとみなして信頼済み（尋ねない。次の会話の開始時に自動で記録する）。記録した値は、更新で書き換えない・消さない |

## 定期実行の既定

依頼文が同じなら、名前が利用者の言葉でも同じ定期実行とみなす（依頼文は後ろに宛先などが続いてよい）。

| id | 名前 | 日・時刻 | 依頼文 | おすすめのモデル | 作るプラグイン |
|---|---|---|---|---|---|
| memory-tidy | 記憶整理 | 月〜金 17:00 | dreaming の手順で記憶整理をして | 標準（Codex: gpt-6.2-sol／Claude: sonnet／Antigravity: pro） | personal-work-agent・one-memory |
| briefing | 今日の予定 | 月〜金 8:45 | briefing の手順で今日の予定を作って届けて | 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash） | personal-work-agent |
| self-improve | Agent自己改善 | 月〜金 16:40 | self-improvement の手順でAgent自己改善をして | 標準（Codex: gpt-6.2-sol／Claude: sonnet／Antigravity: pro） | personal-work-agent |
| mail | メールの確認 | 月〜金 8:30・12:00・15:00・16:30 | mail-check の手順でメールを確認して | 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash） | personal-work-agent |
| weekly-report | 週次活動レポート | 毎週月曜 9:00 | ai-usage の手順で週次活動レポートを作って（先週ぶん） | 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash） | personal-work-agent |
| monthly-report | 月次活動レポート | 毎月の最初の平日 9:10 | ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ） | 軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash） | personal-work-agent |

## 外した定期実行（残っていれば消す案）

| id | 名前 | 依頼文の見分け方 | 外した版 | 理由 |
|---|---|---|---|---|
| daily-check | 日次点検・Daily record check | 一字一句 定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して | 0.31.0 | 日次点検は記憶整理に統合され（0.30.0）、チャットの記録漏れの確認は外した（0.31.0）。動くのは日記の拾い直しだけで、記憶整理が同じことをする |
| task-completion-check | 定期完了確認 | 「定期完了確認」を含む | 0.31.0 | 定期のタスク完了確認は外した（手順が無い）。タスク管理は残り、朝の今日の予定に今日のタスクを渡す |
| agent-memory-tidy |  | 一字一句 dream の手順でメモリを整理して | 0.68.0 | AI 本体のメモリの整理（dream）は、このプラグインから外した。使い続けるときは単体の memory-dreaming を入れて、この定期実行は残す |

## 旧い形（一字一句同じときだけ、いまの形に直す案）

| id | 種類 | 旧い値 | 直した先 | 変えた版 |
|---|---|---|---|---|
| memory-tidy | 名前 | 夜間の整理 | 記憶整理 | 0.29.0 |
| memory-tidy | 依頼文 | dreaming の手順で夜間の整理をして | dreaming の手順で記憶整理をして | 0.29.0 |
| briefing | 時刻 | 月〜金 9:00 | 月〜金 8:45 | 0.35.8 |
| self-improve | 名前 | エージェント自己改善 | Agent自己改善 | 0.35.2 |
| self-improve | 依頼文 | self-improvement の手順でエージェント自己改善をして | self-improvement の手順でAgent自己改善をして | 0.35.2 |
| self-improve | 名前 | 自己改善の点検 | Agent自己改善 | 0.29.0 |
| self-improve | 依頼文 | self-improvement の手順で自己改善の点検をして | self-improvement の手順でAgent自己改善をして | 0.29.0 |
| self-improve | 依頼文 | self-improvement の手順で週次の自己改善の点検をして | self-improvement の手順でAgent自己改善をして | 0.29.0 |
| self-improve | 時刻 | 毎週土曜 8:00 | 月〜金 16:40 | 0.29.0 |
| self-improve | 時刻 | 月〜金 16:45 | 月〜金 16:40 | 0.36.1 |
| self-improve | 時刻 | 月・水・金 10:00 | 月〜金 16:40 | 0.35.9 |
| mail | 時刻 | 毎日 8:30・12:00・15:00・16:30 | 月〜金 8:30・12:00・15:00・16:30 | 0.65.3 |
| mail | 時刻 | 毎日 8:30・12:00・15:00・16:40 | 月〜金 8:30・12:00・15:00・16:30 | 0.36.1 |
| mail | 時刻 | 毎日 9:15・12:00・18:00 | 月〜金 8:30・12:00・15:00・16:30 | 0.35.5 |
| mail | 時刻 | 毎日 9:00・12:00・15:00・18:00 | 月〜金 8:30・12:00・15:00・16:30 | 0.35.6 |
| mail | 時刻 | 毎日 8:45・12:00・15:00・16:45 | 月〜金 8:30・12:00・15:00・16:30 | 0.35.8 |
| weekly-report | 名前 | AI利用の図 | 週次活動レポート | 0.29.0 |
| weekly-report | 依頼文 | ai-usage の手順で今週のAI利用の図を作って | ai-usage の手順で週次活動レポートを作って（先週ぶん） | 0.29.0 |
| weekly-report | 時刻 | 毎週日曜 20:00 | 毎週月曜 9:00 | 0.29.0 |
| weekly-report | 時刻 | 毎週金曜 16:15 | 毎週月曜 9:00 | 0.35.5 |
| weekly-report | 時刻 | 毎週金曜 16:30 | 毎週月曜 9:00 | 0.35.7 |
| weekly-report | 時刻 | 毎週金曜 16:50 | 毎週月曜 9:00 | 0.36.0 |
| weekly-report | 依頼文 | ai-usage の手順で週次活動レポートを作って | ai-usage の手順で週次活動レポートを作って（先週ぶん） | 0.36.0 |
| monthly-report | 名前 | AI利用の図 | 月次活動レポート | 0.29.0 |
| monthly-report | 依頼文 | ai-usage の手順で今月のAI利用の図を作って（今月の最後の平日だけ） | ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ） | 0.29.0 |
| monthly-report | 依頼文 | ai-usage の手順で月次活動レポートを作って（今月の最後の平日だけ） | ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ） | 0.36.0 |
| monthly-report | 時刻 | 毎月の最後の平日 16:30 | 毎月の最初の平日 9:10 | 0.36.0 |

- 重複: 同じ依頼文の定期実行が2つ以上ある（このプラグインが重ねて作ったもの）→ 1つにする案（消すほうは、利用者に選んでもらう）
- 旧い形と一字一句同じでないもの（利用者が自分で変えた名前・時刻・依頼文）は、直さない・一覧にも入れない
