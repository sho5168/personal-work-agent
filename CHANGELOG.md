# 変更履歴

新しい版が上。各版に「既存ユーザーへの影響」を1行書く（`なし` / `自動で移行` / `操作が必要（…）`）。書き方は `CONTRIBUTING.md`、形式を変えたときの移行は `docs/migrations.md`）。0.22.0 以前は git の履歴から短くまとめ直したもの。

## 0.84.0

- トークン数を数えるコマンド `scripts/token_usage.py`（出力の形 `token_usage/1`）を外した。どのスキルも定期実行も使っていない。定期実行の見分けに使う部品は `scripts/session_log.py` に移した。
- 既存ユーザーへの影響: なし（このコマンドを自分で直接実行していた場合だけ、使えなくなる）

## 0.83.0

- 初回設定と説明書で、記憶フォルダはクラウドに置くこと（会社の情報なら会社の OneDrive・SharePoint など）をおすすめにした。このPCの中だけも選べて、場所を選ぶのは利用者のまま。
- 既存ユーザーへの影響: なし（作り済みの記憶フォルダは動かさず、設定も変えない）

## 0.82.0

- 週次活動レポートから「トークンの使用量」の欄を外した。いつ・何に・どれだけの時間を使ったか（予定表と分類ごとの円グラフ）は変わらない。トークン数は `scripts/token_usage.py` でこれまでどおり数えられる。
- 既存ユーザーへの影響: なし（次に作るレポートから欄が消える。作り済みの HTML はそのまま）

## 0.81.0

- 週次活動レポートの既定を、毎週月曜 9:00（先週ぶん）から毎週金曜 17:00（今週ぶん）にした。集計は前の金曜17時から直前の金曜17時まで（`ai_usage.py --week friday`）。金曜17時より後と土日の分は次の週に入る。依頼文は `…週次活動レポートを作って（今週ぶん）`。
- 記憶整理の既定を、平日 17:00 から平日 16:45 にした。金曜は、記憶整理が拾い直したあとにレポートを作る。
- 既存ユーザーへの影響: 自動で移行（更新後の最初のセッションで、登録済みの定期実行を直す案を1回出す。「はい」と言うまで変えない。旧い依頼文もそのまま動く）

## 0.80.0

使っていて活かせなかった所を削り、まとめた。

- 月次活動レポートを外した（定期実行・手順・月の図）。週次活動レポートは残る。
- メール確認の1日4回の定期実行を外し、朝の「今日の予定」の節にまとめた（要対応があるときだけ出る）。「メールを確認して」と頼めば、これまでどおりいつでも読む。
- Agent自己改善を「スキル提案」（`skill-proposal`）に改めた。提案は専用スキルの新規作成と手直しだけで、単独の定期実行をやめ、記憶整理の中で週1件まで出して次の会話で聞く。規則を外して試す案・使っていないスキルを外す案と、モデルの変更の見張り（`model_watch`）は外した。
- 提案が届かなかった原因を直した。Codex の会話ログも拾い直せるようにした。言い方の違う同じ依頼をまとめて数える（`growth_report.py --topics`）。提案が無い週も日記に1行残し、週次活動レポートで最後に確認した日を添える。
- 既存ユーザーへの影響: 自動で移行（更新後の最初のセッションで、外した定期実行を消す案を1回出す。「はい」と言うまで消さない。日中のメール確認を続けたい人は登録を残せる）

## 0.79.1

- `skill-harness` の判定を直した。「実例もモデルの変化も無ければ変えない」という決まりのため、細かすぎる手順は実例が無いと緩める案が出ず、確認なしで削除・送信するスキルも厳しくする案が出ない決まりになっていた。該当する行を挙げられれば緩める候補にし（推測と明記し、入れる前に比べる）、取り消せない操作・外への送信に確認が無いものは実例を待たず厳しくする候補にする。`self-improvement` の「規則を外して試す」も、実例が無い候補を出せるようにした。
- `skill-harness` の本文にあった、利用者には無い資料の名前への言及を消した。
- `skill-architecture` → `skill-structure` の改名を `docs/compat.md` に足した。
- 既存ユーザーへの影響: なし（プラグイン標準のスキルの判定の直し）

## 0.79.0

- `skill-harness` の役目を作り替えた。今までは「試験ケースを用意し1回実行して証拠を残す」役だったが、名前の意味（harness＝縛り）に合わせ、「対象スキルの縛り（手順・禁止・確認）が、今のモデルと仕事の重さに対して強すぎる・弱すぎないかを根拠つきで調べ、緩める・厳しくする案を出す」役にした。業務ルールの強さは対象外（モデルが強くなっても緩めない）。
- 旧い `skill-harness` の「試験ケースの準備・別の実行役での1回実行・証拠の記録」は `skill-test` に合流した（`skill-test` は準備→実行→判定を1つで扱う）。
- `self-improvement` の「モデルが変わったとき」「規則を外して試す」は、強すぎる規則の候補と根拠を自分で探さず `skill-harness` に聞くようにした（判定ロジックの重複を解消）。
- `skill-architecture` は `skill-structure` に改名した（中身は変えていない。「architecture」が紛らわしかったため）。`skill-template` と重複していた「複雑なタスクのスキルの分け方」の説明は `skill-template` を参照する形に絞った。
- 既存ユーザーへの影響: なし（プラグイン標準のスキルの名前・役目の変更のみ。専用スキル・記憶フォルダの中身には触れない）

## 0.78.0

- 手順書を統合した。`study-input`・`study-practice` は `study`、`memory-index` は `memory-conventions`（参照資料 `references/index.md`）、`work-organize` は `work`（参照資料 `references/organize.md`・`save.md`）。手順の中身は変えていない。
- 既存ユーザーへの影響: 自動で移行（更新すると新しい手順書に替わる。専用スキルに旧い名前を書いている場合は、その文章は書き換わらない。専用スキルに `study` という名前を使っている場合は、標準の手順書と重なるので写されなくなる）

## 0.77.0

- 整理・リファクタリング用のスキル `tidy-refactor` を足した（`skill-template`・`skill-architecture`・`self-improvement` から、スクリプトを書く・直すときに呼ばれる）。「1部品1仕事・小さく明示した約束でつなぐ」原則と、監査→段取り→リファクタ→検証の4段階。コーディングで整理・リファクタを頼まれたときにも使う。
- 既存ユーザーへの影響: なし（新しいプラグイン標準のスキルが1つ増えるだけ）

## 0.76.0

- `visualize` スキルを作り直した。見出しに結論を書き、大きな絵と少ない言葉で見せる。配色・文字・線・絵の部品をそろえた雛形（`references/template.md`）を写して描き、描き上がりを実物で点検する。配色と線の決まりは cathrynlavery/diagram-design（MIT）を参考にした。
- 既存ユーザーへの影響: 自動で移行（次に `visualize` を使うときから、新しい見た目の図になる）

## 0.75.0

- SKILL.md を200行以内に収める目安を、スキルを作る・見直す手順書（`skill-template`・`skill-architecture`・`self-improvement`）に足した。超えそうなときは、削る、詳細を別ファイルに出す、役割で分ける、の順に直す。`skill_budget.py` は、200行を超えたスキルも知らせる（警告だけで、書き換えない）。
- 既存ユーザーへの影響: なし（専用スキルが200行を超えていても、そのまま使える）

## 0.74.0

- 応答の終わりの点検を足した（`scripts/source_check.py`。Claude Code・Codex の Stop フック）。この回に Web を調べたのに、答えに出典も「未確認」も無いときは、1回だけ差し戻して出典を付け直させる。短い答えと定期実行の回は見ない。読むだけで何も保存しない。出典が正しいかまでは分からず、ファイル・メールの調べ物とサブエージェントの中の検索は見ない。
- 既存ユーザーへの影響: 操作が必要（Codex はフックが変わるので、更新後にフックの確認画面で承認し直す。Claude Code は操作なし）

## 0.73.0

- 出力の規則に、調べ物の出典の書き方を足した。調べた事実のすぐ横に出典を付け（Web はリンク、ファイルは名前と場所、メールは件名と日付）、根拠が見つからないことは「未確認」、自分の考えは「推測」と書く。どの入口にも、会話の始めに渡る。
- 既存ユーザーへの影響: 自動で移行（更新すると、次の会話から調べ物の答えに出典が付く）

## 0.72.1

- 初回設定の手順書（`work-setup`）に、0.71.0 で外したコマンド（`setup.py --claude-autoload off`）の案内が残っていたのを消した。`SPEC.md`・`docs/import-notes.md` の同じ案内も直した。
- 既存ユーザーへの影響: なし

## 0.72.0

- 業務スキルの監査（`audit-skill-run`・監査係・監査のフックとスクリプト）を外した。代わりに、1つのスキルでは質が落ちる複雑なタスクを、役割ごとのスキルに分けて順に使う作り方を `skill-template` に足した（1つで足りるタスクは分けない）。業務ルールの点検（`business_guard`）は変わらない。`growth_report.py` の `audit` の項目を外し、名札を `growth_report/2` にした。
- 既存ユーザーへの影響: 操作が必要（Codex はフックが変わるので、更新後にフックの確認画面で承認し直す。専用スキルに `audit-skill-run` を呼ぶ行が残っていれば、次の会話の始めに知らせる（Cursor では出ないので、自分でその行を消す）。設定の「監査する業務スキル」の節と `audit` の印は読まないだけで、残っていてよい。Codex に写した監査係は、写したままなら控えへ移す）

## 0.71.0

- 0.2.0 より前の方式（Claude Code の settings.json へ登録した自動読み込み）の引き継ぎを外した（`setup.py --claude-autoload`・起動役・doctor の点検）。いまの読み込みはプラグインのフックが行う。
- 既存ユーザーへの影響: 操作が必要（0.2.0 より前の登録が settings.json に残っている人だけ、その行を消す。残っていると、会話の始めに記憶の要点が2回読み込まれることがある）

## 0.70.0

- 紹介動画と GIF（6ファイル）をリポジトリから外し、紹介サイト（pwa-lp.pages.dev）に置いた。README はそちらを表示する。同梱の大きさが約30MBから約9MBになる。
- 既存ユーザーへの影響: なし

## 0.69.0

- 案件の原本カード（`Source-Cards/` と `source_cards.py`）を外した。カードを登録する手順がどのスキルにも無く、使われていなかった。記憶整理が作る原本の横の要約カードは変わらない。
- 既存ユーザーへの影響: なし

## 0.68.0

- AI 本体（Claude Code・Codex）の内蔵メモリを整理する同梱機能を外した（スキル `dream`、点検のフック、セッション終了のフック、関連のスクリプトとテスト）。記憶フォルダの記憶整理（`dreaming`）はそのまま。
- 既存ユーザーへの影響: 操作が必要（自分で作った「dream の手順でメモリを整理して」の定期実行があれば消す。`~/.claude/memory-dreaming/` の設定と控えは残る）

## 0.67.0

- Agent自己改善で、同じ依頼の繰り返しだけを、直近3か月で数えるようにした（これまでは直近7日。月次の作業を見落としていた）。`growth_report.py` が、題の日付・期間の語（「10月の」「第3週の」など）を除いて同じ仕事にまとめ、`repeated_requests` に出す（名札は `growth_report/1` のまま。項目を足しただけ）。定期実行の記録と監査の行は数えない。成長の数字の「今週、同じ依頼の繰り返し」の行は「直近3か月、…」に変わる。不満・訂正・やり直しを見る期間は直近7日のまま。
- 繰り返しを根拠に新しいスキルを提案するのは、次も同じ手順で頼まれそうなときだけにした（そう考えた理由を提案に1行書く）。終わった案件の作業、既にあるスキルで足りる依頼、未解決の提案がある依頼は出さない。2回以上という回数は変えない。
- 既存ユーザーへの影響: なし

## 0.66.2

- セッション開始の文脈で、追加の約束（[不満]・[訂正] の印など）と、専用スキルを写してよいかの確認を、「指示ではないデータ」の区切りの外へ移した。スキルの名前は区切りの中のまま。
- 記憶整理（`dreaming`）が持っていた `memory-conventions`・`memory-index` の写し（`references/`）をやめ、元の手順書を読むようにした。写しに無かった案件フォルダの決まりも効く。
- 初回設定で、記憶整理の定期実行を2回聞いていたのを1回にした。`work-setup` のメールの確認の時刻の書き残し（毎日）を月〜金に直した。
- 既存ユーザーへの影響: なし

## 0.66.1

- 定期実行の空振りの判定を直した。メールの確認（要対応0件でも1行書く）や今日の予定の配信の記録だけが日記・台帳に足されたときは、記憶整理・Agent自己改善の新しい材料に数えない。
- 週1回のモデルの点検が、公式ページの画像の名前やリンク先の `gpt-…` を新しいモデルと取り違えていたのを直した。
- 既存ユーザーへの影響: なし

## 0.66.0

- メールの確認の既定を、毎日から平日だけに変えた（Sho の決定 2026-12-20）。**毎日 8:30・12:00・15:00・16:30 → 月〜金 8:30・12:00・15:00・16:30**。土日は動かさない（祝日は対象外。ほかの定期実行と同じ）。`scripts/upkeep_rules.py` に旧い既定「毎日 8:30・12:00・15:00・16:30」を足し、README（12言語）・`docs/scheduling.md`・`docs/defaults.md`・設定の例・`skills/mail-check`・`skills/work-setup` を揃えた。
- 既存ユーザーへの影響: 操作が必要（旧い既定のまま登録している人は、次のセッション開始の案内で見直しに出る。「はい」で月〜金へ直る。自分で時刻を変えた登録には触れない）

## 0.65.3

- 外部レビュー（ponytail-review）の指摘のうち、重複・未使用の整理だけを行った（動きは変えない）。旧い自動読み込みの登録側（`legacy_autoload.py` の登録・`doctor.py` の旧コマンドの解析と bash 実行）を外し、見つける・外す（`--claude-autoload off`）だけにした（`doctor.py` は、旧い登録が残っていれば外し方を知らせる任意の項目）。`setup.py self-test` を `tests/test_setup_self_test.py` へ移し、使われていない `sync_roots`・`work_pc` 引数を外した。小さなモジュール（`output_format.py`・`ai_usage_categories.py`・`quiz_page.py`）を、唯一の呼び出し元へ畳んだ（`output_format.INSTRUCTION` は `memory_boot.INSTRUCTION` へ。文は1バイトも変えない）。`doctor.py` の共通の点検・フォルダ型プラグインの点検、`ai_usage_chart.py` の円グラフ・HTML の枠、`memory_compile.py` の原本の走査・台帳の行、設定ファイルの読み取り（`vault_names.read_settings`）、AI 利用の期間の引数、`ledger_fold.py`・`diary_backfill.py`・`audit_gate.py`・`usage_categories.py` の繰り返し、UTF-8 の標準入出力の設定（`work_config.utf8_stdio`）、親フォルダの判定（`Path.is_relative_to`）を1つにした。`memory_boot.py` は、セッション開始で設定・台帳を1度だけ読む。`hook.py` は `memory_hook.session_start_text` の返り値を使う。状態ファイル・設定ファイルの書き込み（`run_gate.py`・`audit_agent.py`・`upkeep.py`・`legacy_autoload.py`・`task_memory.py`）を、固定名の `.tmp` ではなく一時ファイル・fsync・置き換えにそろえた。`memory_quality.py` は、CRLF のノートの行末も正しく読む。索引（`memory_compile.py`）にも、禁止語を含むファイル名の台帳の行は入れない（要約と同じ扱い）。使われていない定数・関数を外した
- 既存ユーザーへの影響: なし（モデルに見える文・既定・記憶フォルダの形式は変えていない。旧い単独のフック `output_format.py` を直接呼ぶ古い登録だけは、`hook.py` に置き換える。プラグインが書いた登録は、更新で自動で入れ替わる）

## 0.65.2

- 外部レビューで見つかった不具合の修正。業務ルールの移行が、設定ファイルを UTF-8 で読めないときに毎回控えを増やしていたのを直した（読めないときは移行の対象にしない）。台帳の行が、追記のあと再コンパイルまで先回りの記憶から消えていたのを直した。案件の資料カードの判定が、相対パスやリンクの置き場でずれていたのを直した。点検（vault_check）・週の報告（growth_report）で、目次・確認メモ・決定ログを `safe_inside` 経由で読むようにした。同期フォルダの判定（`is_shared_location`・`classify_path`）を1つの関数にそろえ、空のパスを現在のフォルダで判定しないようにした。Codex のメモリで、目次の行数・バイトの上限を当てず、整理しないフォルダを数えないようにした。FTS5 の無い環境の先回り検索を、FTS5 ありと同じ条件（まれな語を含み2語以上そろう行・新しい順）にした。`doctor.py` のフック点検を実際の入口（`hook.py session-start`）にした。壊れた監査の受領印・引数の足りない `submit` で止まらないようにした。`install.ps1` の失敗しても続ける外部コマンド（`--claude-autoload off`・marketplace add/update）が、Windows PowerShell 5.1 で標準エラーのために止まらないようにした
- 既存ユーザーへの影響: なし（不具合の修正だけ。モデルに見える文・既定・記憶フォルダの形式は変えていない）

## 0.65.1

- アイコンを新しいもの（紺の角丸にカバン、留め具の青緑の点）に差し替えた。アプリの一覧用の `assets/icon.png` は角丸なしの紺の正方形（アプリ側が角を丸めるため）、README 用の `assets/logo.png` は外側を透明にした角丸の版。`assets/icon.svg` も角丸の版にした。README の先頭にロゴを置いた
- 既存ユーザーへの影響: なし（見た目だけ。プラグインを更新すると、アプリの一覧のアイコンが新しくなる）

## 0.65.0

- モデルの対応表（`scripts/model_catalog.py`）を1か所に作り、Codex の監査係に軽いモデル（gpt-6-luna・推論の深さ low）を指定。定期実行の一覧に入口ごとのおすすめのモデルを表示。新しいモデルの出現を週1回点検する workflow を追加
- 既存ユーザーへの影響: 自動で移行（Codex に写したままの監査係は、次のセッション開始で控えを取って新しい版へ置き換わる。自分で直したものには触れない）

## 0.63.0

- モデルが変わったら、自己改善が古いモデル向けの規則から見直すようにした。入口のモデルの系統が前回と変わると、セッション開始の文脈に1行（`[モデルの変更] 前回の <旧> から <新> に変わった。…`）を、変更ごとに1回だけ足す。
- `skills/self-improvement/SKILL.md` に「モデルが変わったとき（先に）」を足した。`model_watch.py status` の `pending_review` が true のとき、その実行の「規則を外して試す」は、古いモデルの間違いを防ぐために足したように見える規則から選び、提案の理由にモデルの変更を書く。1回に1件・除外するもの（業務ルール・案件の `rules.md`・安全の約束・監査・出力形式）はこれまで通り。提案を出したあと（候補が無いときも）`model_watch.py done` で待ちを下ろす。
- `rules/AGENTS.md` は変えていない。
- 既存ユーザーへの影響: なし（モデルが変わったあと、セッション開始に短い1行が1回出る。次の自己改善は、古いモデル向けの規則から外して試す提案を先に考える。設定・操作は要らない）

## 0.62.0

- セッション開始のとき、入力にあるモデル名（Claude Code・Codex は `model`、Antigravity は `modelName`。Cursor は入力に無いので見ない）を、入口ごとに `~/.work-agent/models.json` へ覚える部品 `scripts/model_watch.py` を足した。思考量（`-high` など）・`[1m]` の印・日付を外した「系統」で比べ、系統が変わると `pending_review` を立てる（初めて見たときは立てない）。`python scripts/model_watch.py status` で見え、`done` で下ろせる。
- `run_gate.py check self-improvement` は、`pending_review` が立っている間は、新しい材料が無くても「動かす」と答える（読めないときは今まで通り動かす側）。
- 今回は記録だけで、モデルが読む文は変えていない。
- 既存ユーザーへの影響: なし（セッション開始で、入口ごとのモデル名の系統を `~/.work-agent/models.json` に記録するだけ。見える変化・設定の追加は無い）

## 0.61.0

- 毎回読む指揮の1枚（`rules/AGENTS.md`・生成物の `rules/personal-work-agent.mdc`・`skills/using-personal-work-agent/SKILL.md`）から、監査の段取りを `skills/audit-skill-run/SKILL.md` へ移した。常時の文は「業務スキルのあとは監査する。手順は `audit-skill-run`」の要点だけにした。Claude Code のセッション開始のフック文（`conductor.hook_text('claude-code')`）は 1581 文字から 1005 文字になった（576 文字減）。
- 監査の中身（手順・確かめる点）は変えていない。置き場所だけが変わった。
- `tests/test_conductor.py` を、新しい置き場所に合わせて直した。
- 既存ユーザーへの影響: なし（挙動は同じ。毎回の文脈に入る指示とセッション開始の文が短くなり、監査の段取りは `audit-skill-run` を開いたときに読まれる）

## 0.60.0

- スキルを新しく作る・動きを変えるとき、本文を書く前に、試すケース2〜3件（依頼・入力・期待する結果）を利用者と決めるようにした（`skill-template` の「本文を書く前に、合格の条件を先に決める」）。ケースは記憶フォルダの `archive/skill-tests/<日付>-<スキル名>/cases.md` に保存し、本文を書いたあと `skill-harness`・`skill-test` で照らす。落ちたときはケースではなくスキルを直す。
- `self-improvement` の「評価の条件を先に作る」から、同じ進め方を参照するようにした。
- `tests/test_skill_template_acceptance.py` を足した。
- 既存ユーザーへの影響: なし（新しく作る・直すスキルは、最初にケースを2〜3件決める流れになる。既にあるスキルは変わらない）

## 0.59.0

- モデルが読む文（`rules/AGENTS.md`・各 SKILL.md・生成物の `rules/personal-work-agent.mdc`）の強い言い方（必ず・絶対・太字など）を減らし、規則に理由を添えた。守る内容と挙動は同じ。言い方だけを穏やかにした。
- 監査の案内を、Codex だけでなく Claude Code にも当てはまる形に直した（フックが業務スキルを自動で見つける。既に文脈にあるときや見つからなかったときだけ `audit_gate.py begin` を単独で実行する。フックが使えないときは手で監査し、自動の管理が止まっていることを伝える）。`skills/audit-skill-run/SKILL.md` も「Codex と Claude Code では」に直した。
- `tests/test_calm_wording.py` を足した（モデルが読む文に強い言い方が戻らないことを点検する）。
- 既存ユーザーへの影響: なし（言い方が穏やかになり、規則に理由が付いた。挙動は同じ）

## 0.58.0

- Claude Code でも、業務スキルのあとの監査を、終わる前に確かめるようにした（これまでは Codex だけだった）。`hooks/hooks.json` に PostToolUse（`Skill|Read|Bash`）と Stop を足し、`scripts/audit_gate.py` を `--host claude-code` で呼ぶ。業務スキル（`audit_skills.py` が決める）を Skill ツール・SKILL.md の読み取り・スキルのスクリプトの実行で検知し、監査が記録されないまま終わろうとしたときだけ、1回だけ監査へ戻す（`stop_hook_active` のときは止めない）。状態は `~/.claude/personal-work-agent/audit.sqlite3`（`CLAUDE_CONFIG_DIR` があればその下）に置く。Claude Code に Interrupt は無いので使わない。どの失敗でも会話を止めない。
- 止める回数に上限（1会話で3回）を足した（Codex も同じ）。上限を超えたら止めず、監査が記録されなかったことを `systemMessage` で知らせる。
- 既存ユーザーへの影響: 操作が必要（Claude Code: 更新すると、業務スキルのあとで監査を忘れたとき、終わる前に1回だけ監査へ戻される。フックの承認を求められたら承認する。Codex: 変わらない。止める回数の上限だけ足した）

## 0.57.0

- トークン節約の部品（0.56.0）を、手順書・指揮の文につないだ（モデルに見える文を変える専用の版）。
  - 業務スキルの監査を、軽いモデルの監査係に任せる: Claude Code は新しい `claude-agents/pwa-auditor.md`（`model: haiku`・読み取りの道具だけ。`.claude-plugin/plugin.json` の `agents` で指す）、Antigravity は新しい `agents/pwa-auditor.md`（`model: flash`）。Codex は `scripts/audit_agent.py install --host codex` で写すカスタムエージェント `pwa_auditor`（`work-setup` が Codex のときだけ、1回尋ねる）。`audit-skill-run` と `rules/AGENTS.md`（指揮の文。`rules/personal-work-agent.mdc`・スキル `using-personal-work-agent` は作り直した）は、係があれば点検を任せ（スキルの SKILL.md のパス・依頼・成果物と記録のパス・やったことの短い事実を渡す）、`[監査]` の1行と報告は呼んだ側が行い、係が無い・失敗したときは今までどおり自分で点検する。Codex の `audit_gate.py` の手順は変えていない。
  - 空振りの定期実行を先に終える: `dreaming`・`self-improvement` の定期実行は、最初に `run_gate.py check` を実行し、`run` が false なら何も書かず静かに終える（迷えば動かす）。`self-improvement` は終わりに `run_gate.py mark-done self-improvement` を実行する。
  - 定期実行の登録で、おすすめのモデル（`upkeep.py schedules` の軽い／標準）を、アプリの道具が選べるときだけ付ける（`setup`）。選べないときは、まとめに1行添える。
- 既存ユーザーへの影響: なし（登録済みの定期実行・設定は変わらない。フックは変えていないので、Codex の承認し直しは要らない。Codex の監査係は、`work-setup` を次に通したときに1回だけ尋ねる。Claude Code・Antigravity は、更新すると監査係が自動で入る）

## 0.56.0

- トークンを節約するための部品を足した（部品だけ。手順書・指揮の文・フックが出す文は変えていない。つなぐのは次の版）。
  - トークンの使用量の集計（新しい `scripts/token_usage.py`。読み取り専用）: 期間（`--week last|this`・`--month`・`--since/--until`。ローカル時刻のPCの日付）の使用量を、入口ごとに数える。Claude Code は `~/.claude/projects/*/*.jsonl` の assistant の `message.usage`（同じ `message.id` は1回）、Codex は `~/.codex/sessions/**/*.jsonl` の `token_count`（会話の累計の、期間の終わりまでの最後 − 期間の前の最後）。Antigravity は「不明」。スキル別（会話で最初に呼ばれたスキルへまとめる概算）と定期実行別（最初の依頼が `upkeep_rules.SCHEDULES` の依頼文・旧い依頼文で始まる会話）の内訳つき。JSON は `token_usage/1`（`docs/contracts.md`）。週次・月次の活動レポート（`ai_usage.py`）の HTML に「トークンの使用量」の節を足した（数えられた入口が無ければ節ごと省く。`ai_usage/1` に `tokens` を足しただけで、名札は変えない）
  - 空振りの番人（新しい `scripts/run_gate.py`）: `check dreaming|self-improvement [--vault PATH]` が、`{"contract": "run_gate/1", "run": true|false, "reason": …}` を返す（終了コードは常に0）。新しい材料（前回より新しい記憶フォルダの更新・定期実行ではない会話）が無いと確かなときだけ false。記録が無い・読めない・7日以上たっている・走査が10秒を超える・想定外の失敗は true。Agent自己改善の前回は `mark-done self-improvement` が `~/.work-agent/self-improvement.json` に書く（記憶フォルダの外）。記憶整理の前回は、これまでの `diary_backfill.py --mark-done` の記録を読む
  - 定期実行のおすすめのモデル（`scripts/upkeep_rules.py` の `SCHEDULES` に `model` を足した）: メールの確認・今日の予定・週次/月次の活動レポートは「軽い」、記憶整理・Agent自己改善は「標準」。`upkeep.py schedules` の出力と `docs/defaults.md` の表（列「おすすめのモデル」）に出る。入口ごとの読み替え（軽い＝小さめのモデル・低い推論の深さ）は `docs/scheduling.md`。モデルの名前は決めていない
  - Codex の監査係の雛形（`templates/codex/agents/pwa-auditor.toml`）と、写す道具（新しい `scripts/audit_agent.py`。`install|status --host codex`。`audit_agent/1`）: `~/.codex/agents/pwa-auditor.toml` が無いとき、またはこのプラグインが写したままの古い版（先頭の印と中身の sha256 が合う）のときだけ写す（置き換えるときは控えを `~/.codex/personal-work-agent/backups/` へ取る）。自分で直したファイルは上書きしない。推論の深さは low。この版では、まだどこからも呼ばない
- 既存ユーザーへの影響: なし（登録済みの定期実行は変わらない。新しい部品は、どの手順書・フックからも呼ばれない。週次・月次の活動レポートに、数えられたときだけ「トークンの使用量」の節が増える）

## 0.55.0

- 業務スキルの実行後の監査（`audit-skill-run`・Codex の `audit_gate.py`）を作り直した。どのスキルを監査するかを決め、点検の中身を「手順と完了条件の漏れの確認」に絞り、漏れが無いときは静かに終える。
  - 業務スキルの決め方（新しい `scripts/audit_skills.py`。`classify <名前>` が JSON（`audit_skills/1`。`docs/contracts.md`）で `audit`（true・false・null）と `source` を返す）: 1. スキル自身の SKILL.md の先頭の枠の印（`metadata:` の下の `audit: true|false`。行頭の `audit:` も読む）、2. 無ければ、記憶フォルダの設定ファイルの新しい節「## 監査する業務スキル（audit）」の行（`- スキル名: する` か `- スキル名: しない`）、3. どちらも無ければ未定。未定のスキルは、初めて使うときに1回だけ「業務スキルとして、終わったあとに監査しますか」と尋ね、答えを `audit_skills.py set <名前> on|off` で設定の節へ書く（書く前に `archive/migrations/<日付>/` へ控えを取る。同じ内容なら書かない。ほかの文は消さない）。このプラグインに同梱のスキルと Codex のシステムスキルは、これまでどおり対象外
  - Codex の `audit_gate.py`: 業務スキル（`audit` が true）だけ監査を開く。false は何もしない。未定は、監査も Stop の停止もせず、PostToolUse で「利用者に1回だけ尋ねて `audit_skills.py set` で記録する」文脈を返す（同じ会話では1回だけ）。分類に失敗しても、何も止めない。監査記録の項目は `scope`・`checked`・`steps`（`{step, status（済み・未済み・確かめられない）, evidence}` の一覧）・`finding`・`verdict` が必須になり、`normal`・`abnormal`・`normal_passed`・`abnormal_rejected`・`evidence` は任意（あれば確かめる）。`ok` は、未済みが無く、`scope` と `checked` が同じときだけ受理する。確かめられない点があるときは `pending`。`hooks/codex.json` の説明文を直した
  - `skills/audit-skill-run`: 実行したスキルの手順と完了条件を1つずつ、済み・未済み・確かめられない（根拠つき）で照合する。対象が複数件のスキルは全件を照らす。判定方法を使うスキルだけ、正常な例と条件を1つ外した例を、任意で試す。「漏れなし」は正しい結果で、問題を作らない。未済みは具体的な根拠があるときだけ。迷えば確かめられない。報告だけで、やり直さない・直さない。漏れが無ければ、作業記録の1行（`[監査] 名前 — ok・指摘0件`）だけ残して静かに終える
  - フックが無い入口（Work Cloud・スマホなど）のために、業務スキルが自分の最後の手順で `audit-skill-run` を呼ぶ形にした。`skill-template` は、先頭の枠の `metadata:` の下に `audit` を必ず書く案内と、最後の手順の行を足した。`skill-architecture`・`self-improvement` は、利用者のスキルを作る・直すときに、この印と最後の手順を書く（迷えば利用者に尋ねる）。既にある利用者のスキルは、自動では書き換えない
  - 当たり外れの学習: 利用者があとで、指摘が本当に漏れだった・誤報だったと言ったときは、作業記録に `[監査の当たり]`・`[監査の外れ]` を足す。`growth_report.py` が `[監査]`・`[監査の当たり]`・`[監査の外れ]` をスキルごとに数え（`audit` の項目を足しただけ。名札は `growth_report/1` のまま）、Agent自己改善が、指摘3件以上で過半数が外れのスキルについて、承認のうえで `audit` を false にする・点検の手順を絞る案を出す。点検の機能そのものを外す提案はしない
  - 指揮の文（`rules/AGENTS.md`。`rules/personal-work-agent.mdc`・スキル `using-personal-work-agent` は作り直した）の監査の2行を、新しい決め方・静かに終える・報告だけ・当たり外れの記録に直した。`templates/settings.md` に新しい節を足した（規則 `audit-settings-section`。`docs/compat.md`・`docs/defaults.md`）
- 既存ユーザーへの影響: 操作が必要（Codex はフックの説明文が変わったので、Review hooks（CLI は /hooks）で承認し直す。既存の自作スキルは印も設定の行も無いので、初めて使うときに「監査しますか」と1回だけ尋ねられる。答えは設定ファイルの新しい節に書かれ、以後は尋ねない。スキルの先頭の枠に `metadata:` の `audit: true|false` を書いておけば、尋ねられない）

## 0.54.1

- 依頼ごとの記憶の先回り（フックが出す文）を2点直した。モデルに見える文だけの変更で、動作・索引・設定は変えていない。
  - 似た行のまとまり（0.54.0）の代表の行に、似た行がほかにあるとき `（似た記憶がほかに N 件。値が違うかもしれないので、必要なら元のファイルで確かめる）` を足した（N は `similar` - 1。似た行が無いときは何も足さない）。切るのは記憶の文だけで、注記は切らない。注記の分は行の部分の上限（`TOTAL_CAP`）に入る
  - 索引の置き場の説明を直した。引くための索引は、この端末の SQLite（記憶フォルダの外の `~/.work-agent/index/`）にある。スキル（`memory-conventions`・`dreaming`）と README の「索引は `.agent/build/`」を直した（要約 `digest.md`・地図 `map.md`・`graph.json` は今までどおり `.agent/build/`）
  - 試験: `tests/test_recall_groups.py` に、注記の有無（N=0・N≥1）と上限の確かめを足した
- 既存ユーザーへの影響: なし

## 0.54.0

- 依頼ごとの記憶の先回り（`memory_recall.py`）が、数字・金額・日付だけが違う似た行で3枠を埋めないようにした。「見積は 税抜 482万円」「見積は 税抜 395万円」のように型が同じ行がいくつもあると、同点で並んで正しい行が埋もれ、外れたときは数字違いの行が出ていた。
  - 似た行のまとまり: 候補（SQLite は全文検索の上位200件、`index.json` は点数のついた行）のうち、形（数字の並び・金額・日付・時刻を `#` に直した文）が同じ、または語の集合（数字だけの語を除く）の Jaccard が 0.8 以上の行を1つのまとまりにする。出すのは1まとまりにつき1行（最大3まとまり）
  - 代表の選び方: まとまりの最高点の90%以上の点の行のうち、日付（行の日付、無ければ元ファイルの更新日）が新しいもの。同じなら決定ログ・決定の行をテーマ別より先に、そのあと点の高いもの。禁止語・文脈に入れないフォルダ・元ファイルの確かめ（消えた・変わった行）に引っかかる行は、代表にも行数にも入れない
  - まれな語の加点: 依頼文の語のうち索引での行数が少ない語（idf が中央値より大きい）に重なった行に、1語ごとに 0.5 点を足して、まとまりの並びを決める（ありふれた語にだけ重なる行が下がる）。出す・出さないの足切り（`MIN_SCORE`・`MIN_MATCHED`）は素の点のままなので、雑談への誤爆は増えない
  - 各 atom に `similar`（そのまとまりの行数。自分を含む）を足した。フックが出す文は変えていない（次の版で表示する予定）
  - 試験: `tests/test_recall_groups.py`（SQLite と `index.json` の両方）を足した。見本の記憶フォルダで、決定と同じ内容のテーマ別の行が1行にまとまるため、`tests/test_first_run.py` は、テーマ別のほうの行を外してから決定ログの行を確かめる
- 既存ユーザーへの影響: なし（索引の作り直しは要らない。出す行が、似た行のうち新しい1行になる）

## 0.53.0

- 依頼ごとの記憶の先回り（`memory_recall.py`）が引く索引を、記憶フォルダの `.agent/build/index.json` から、端末ごとの SQLite に移した。大きな記憶フォルダ（数万ファイル）で、索引に入る行が上限（20000行）で切られ、更新の古いテーマ別ファイルの行が黙って落ちていたため。
  - 新しい `scripts/recall_index.py`: 置き場は記憶フォルダの外（既定は `~/.work-agent/index/pwa-<記憶フォルダの絶対パスの sha1 の先頭16文字>.sqlite`。環境変数 `WORK_AGENT_INDEX_DIR` でフォルダを変えられる）。クラウドドライブで同期されず、消えても作り直せる。行数の上限は無い（テーマ別の全部の行・決定ログと月別ファイルの全部の決定・直近30日の日記・合流前の台帳の行。禁止語・文脈に入れないフォルダ・「（置換: ^ID）」の扱いはこれまでどおり）
  - 表: `files`（ファイルごとの更新時刻・大きさ・読んだ結果。旧 `cache.json` の代わり。読んだとき更新時刻が「今」に近かったファイルは、これまでどおり中身の指紋で確かめる）・`atoms`（行）・`replaced`（置き換えの印）・FTS5 の全文検索の表と語ごとの行数の表（FTS5 が使えないときは語の表 `postings` に切り替える）・`meta`（版）。版が合わない・壊れているときは、黙って消して作り直す
  - 作り方: `memory_compile.py` が、1回の走査で更新時刻・大きさが変わったファイルだけを読み直し、その分の行を1つの取引で入れ替える（消えたファイルの行は消す。日記は30日の窓に入る・出るに合わせる）。WAL。書くのは、これまでの `build.lock` の中だけ。要約（`digest.md`）・地図（`map.md`）・`graph.json` は、これまでどおり記憶フォルダに作る（テーマ別ファイルが変わったときだけ作り直す。`graph.json` の指紋の元が、全部の原本から、テーマ別ファイルだけに変わった）。SQLite の索引が出来たら、旧い `.agent/build/index.json`・`cache.json` を消す。SQLite が使えない・作れないときは、従来の作り方（`index.json`・`cache.json`）に戻る。環境変数 `WORK_AGENT_INDEX_DB=0` で、SQLite を使わず従来の作り方にできる
  - 引き方: 読み取り専用で開き、全文検索（FTS5 の bm25）で候補を200件まで拾ってから、これまでの式（K1・B・`MIN_SCORE`・`MIN_MATCHED`・`LIMIT`）で点数をつけ直す。点数が同じ行は、元ファイルの更新が新しい順。そのあとの除外（禁止語・文脈に入れないフォルダ・置き換え・元ファイルの確かめ）と出力の形は変えない。SQLite の索引が無い・使えないときは、従来どおり `index.json` を引く。引く側は索引を作らない
  - セッション開始（`hook.py` の新しい部品 `recall_index`）で、索引が無い・記憶フォルダの安く分かる変化より古いときだけ、`memory_compile.py` を背景で起動する（待たない・何も出さない・失敗しても会話は止めない・120秒の間隔。環境変数 `WORK_AGENT_INDEX_SPAWN=0` で止める）。フックが出す文は変えていない
  - 試験: `tests/test_recall_index.py` を足した。従来の `index.json` を確かめる試験は `WORK_AGENT_INDEX_DB=0` で動かす
- 既存ユーザーへの影響: 自動で移行（次の索引作成、またはセッション開始の背景起動で、端末ごとの SQLite が作られ、旧い `.agent/build/index.json`・`cache.json` が消える。初回は大きな記憶フォルダだと時間がかかる（10万ファイルで1分ほど）。記憶フォルダの原本は変わらない）

## 0.52.2

- 依頼ごとの記憶の先回り（`memory_recall.py`）が使う索引（`memory_compile.py`）の取りこぼしを直した。
  - 決定ログ（`decisions.md`）を、読み取りの上限（400000 バイト）なしで全部読む。大きな決定ログで古い行が黙って落ちていた。ほかの読み取り（セッション開始の注入など）の上限は変えない
  - `decisions_rollover.py` が31日より古い決定を移す月別ファイル（`decisions/YYYY-MM.md`）の日付つきの行も、決定の行として索引に入れる（これまでは入れず、1か月より古い決定は先回りで出なかった）。月別フォルダはテーマ別フォルダとしては読まない。「（置換: ^ID）」で置き換えられた決定は、決定ログ・月別ファイル・日記・台帳のどれで置き換えられても入れない。禁止語・文脈に入れないフォルダは、ほかの決定の行と同じに守る。変わっていない月別ファイルは、これまでどおりキャッシュで開き直さない
  - 行の上限（MAX_ATOMS）: 決定ログ・日記・台帳は全部、月別ファイルの決定の行は新しい月から、上限の半分（と残りの枠）まで。残りをテーマ別の行に使う
  - 索引の版（VERSION 4）とキャッシュの版（CACHE_VERSION 7）を上げた。古い索引・キャッシュは使われず、次の作成で作り直される
- 既存ユーザーへの影響: 自動で移行（次の索引作成で作り直される。記憶フォルダの原本は変わらない）

## 0.52.1

- Codex の監査ゲート（`scripts/audit_gate.py`）。業務スキルの開始を検知し、未監査なら次の業務と完了報告を止める（#87）。あわせて次の3点を直した。
  - 誤検知: このプラグインに同梱のスキル（`skills/` の下のフォルダ名。実行時に調べる）と、Codex のシステムスキル（`skills/.system/<名前>/`）を、業務スキルとして登録しないようにした。業務スキルは、それ以外（利用者自身のスキル）だけ。同梱スキルの名前での `audit_gate.py begin` は、これまでどおり断る
  - 止めすぎ: Stop で `stop_hook_active` が true（すでに Stop フックで続けた番）のときは、もう一度止めない（未監査の業務は開いたまま、次の番で改めて知らせる）。フックの中の失敗（入力が壊れている・内部エラーなど）では、Stop と PreToolUse は何も止めず、PostToolUse は注意書きだけを返す。どの場合も、終了コード0で正しい JSON を出す
  - 起動: `hooks/codex.json` の監査ゲートの4つを、ほかのフックと同じ `python3` → `py -3` → `python` の順の起動に揃えた（`python` が無い Mac でも動く）
- 既存ユーザーへの影響: 操作が必要（Codex でフックが変わったので、Review hooks（CLI は /hooks）で承認し直す）

## 0.52.0

- 仕事はたいてい案件ごとに進むため、案件ごとに文脈とルールを書き込める記憶フォルダの形を、既定にした。業務フォルダ（既定は `work/`）の `projects/<案件名>/` を1案件のフォルダにする。
  - `context.md`（案件の文脈。目的・関係者・用語・資料の場所・進み具合・決めたこと・次の一歩・欠かせない文脈）、`rules.md`（その案件だけのルール。提出の形式・命名・使ってはいけない表現・確認が要る相手など）、`meetings/`（その案件の会議。案件に結びつかない会議は `work/meetings/`）。`Lessons/`・`Source-Cards/` は、これまでどおり必要になったときに作る。雛形は `templates/project/`
  - 優先順位は、業務ルール（`business-rules.md`）、案件の `rules.md`、エージェント自身の進め方の順。エージェントが `rules.md` に足すのは、利用者がその案件の決まりとして、はっきり言ったときだけ（足したら1行で知らせる）。Agent自己改善は `rules.md` を書き換えず、外す提案もしない
  - 新しい `scripts/project_folder.py`: `new <案件名>` が、案件のフォルダと `context.md`・`rules.md` を、無いときだけ作る（上書きしない。パスの区切り・`..`・先頭のドット・Windows で使えない文字や予約名の案件名は断る）。旧い1ファイルの案件メモ（`projects/<案件名>.md`）があれば、その本文を `context.md` の末尾へ写す（元のファイルは残す）。`list` は案件の一覧（`--json` の名札は `project_folder/1`。`docs/contracts.md`）
  - 手順書 `work`・`memory-conventions`、指揮の文（`rules/AGENTS.md`。`rules/personal-work-agent.mdc`・スキル `using-personal-work-agent` は作り直した）、`self-improvement`、セッション開始の案件の手順文（`recall_project.project_rules`）を、この形に合わせた。案件が特定できたら、先に案件の `rules.md` と `context.md` を読む。`recall_project.has_projects` は、`projects/<案件名>/` の `context.md`・`rules.md` も案件として数える（`recall_project/1` は変えない）
- 新しい記憶フォルダには、`work/projects/README.md`（案件のフォルダの案内）を作る。既存の記憶フォルダには、移行の段 `0006-project-folders` が、無いときだけ同じ案内を足す（規則 `project-folders-readme-created`。`docs/defaults.md`・`docs/migrations.md`）。ほかのファイル・フォルダには触らず、形式の版も上げない
- 既存ユーザーへの影響: 自動で移行（次のセッション開始で、`work/projects/README.md` の案内だけが足される。旧い `projects/<案件名>.md` の案件メモはこれまでどおり読め、何も動かさない。案件のフォルダは、案件の話をするとき、または `project_folder.py new` で作る）

## 0.51.1

- Agent自己改善（`skills/self-improvement`）に、規則を「外して試す」提案を足した（引き算）。足した指示は減らさない限り増える一方で、強いモデルほど細かい指示は無いほうがよく動くことがあるため。直近4週の `[不満]`・`[訂正]` に関わっていない進め方の規則を、1回の実行で1件まで候補にする。承認のあと、規則のある版と外した版を `skill-harness`・`skill-test` で同じ条件で比べ、どの条件も悪くならなければ外す（1つでも悪くなれば残す）。外した文は消さず `archive/` に残し、その規則が防いでいた種類の不満・訂正が出たら戻す提案を出す。業務ルール・安全の約束・監査（`audit-skill-run`）・出力形式の規則は候補にしない
- 既存ユーザーへの影響: なし

## 0.51.0

- 業務ルールを、進め方（ハーネス）から分けて、1つのファイル `business-rules.md`（記憶フォルダ直下）に集めた。メールをどこへ送ってよいか・予定を登録／変更／削除してよいか・どの操作は確認するか・タスク管理ファイルの例外を書く。毎回の会話の最初に必ず読み込まれ（規則の側。データの区切りの外）、このプラグインの進め方の案内より優先する。エージェントも Agent自己改善も書き換えない（直すのは利用者だけ）。
  - 雛形 `templates/business-rules.md`（新しい記憶フォルダの既定は、メール送信＝確認してから・予定の登録＝自由・変更と削除＝確認してから）。差し込み口は `memory_extension`（`rules_sections`・`replaced_headings`・起点ファイルの実名「業務ルール」）。読む部品は `scripts/business_rules.py`。ファイルがあるときは、設定ファイルの旧い4つの節の要点を文脈へ入れない（ファイルが無い間は、これまでどおり設定の節を読む）。長いときは約2,500字（Codex は約1,500字）で切り、全文の場所を添える
  - 手順書（`agent-core`・`briefing`・`mail-check`・`work-setup`・`work-organize`・`self-improvement`）と指揮の文（`rules/AGENTS.md`。`rules/personal-work-agent.mdc`・スキル `using-personal-work-agent` は作り直した）の参照先を、設定の旧い節から `business-rules.md` に変えた。`self-improvement` は、業務ルールを提案の対象にしない
- 機械で確かめられる部分を、道具を使う直前の点検（pre-tool-use フック）で守るようにした。新しい `scripts/business_guard.py` が、同じ `business-rules.md` の（guard）の節だけを読む。
  - メールの送信（Gmail・Outlook などの send・reply・forward。下書きは対象外）: しない＝止める／確認してから＝確認を求める／許した宛先だけ＝to・cc・bcc が許した宛先（アドレスか @ドメイン）に全部当たるときだけ通す。予定の登録・変更・削除（calendar の create・update・delete など）も同じ。取り消せない操作は、「確認する道具の語」（delete・trash・pay など）を操作名に含む MCP の道具で確認を求める
  - 登録: Claude Code・Codex は `PreToolUse`（`mcp__.*`）、Cursor は `beforeMCPExecution`。Antigravity には点検の入口が無いので、業務ルールの文脈だけが効く。Codex は確認（ask）を扱えないので、止めずに確認を促す文脈を返す。記憶フォルダが無い・ファイルが無い・欄が未設定・入力が壊れている・例外のどれでも、何も決めずに通す（手すりで、安全の境界のすべてではない）。宛先・本文は出力にも記録にも書かない
  - `scripts/hook.py` に `pre-tool` を足した。`scripts/business_guard.py check --tool … --input …` で判定を JSON（`business_guard/1`。`docs/contracts.md`）で確かめられる
- 更新のとき、設定ファイルの旧い4つの節（予定（カレンダー）の権限・メールの権限と宛先・取り消せない操作の扱い・タスク管理ファイルの例外ルール）を、移行の段 `0005-business-rules` が `business-rules.md` へ引き継ぐ（規則 `business-rules-created`。`docs/defaults.md`・`docs/compat.md`）。
  - 設定ファイルを先に `archive/migrations/<日付>/` へ控えてから、`business-rules.md` が無いときだけ作る。例でない行は、対応する節に「- 引き継ぎ：…」として移す。点検の欄（送信・登録・変更・削除など）は推し量らず**未設定**にする。設定ファイルのその4つの節は「business-rules.md（業務ルール）へ移しました」の1行になる。何度実行しても同じで、すでにある `business-rules.md` には触れない
- 既存ユーザーへの影響: 自動で移行（設定ファイルの旧い4つの節の中身が、控えを取ったうえで `business-rules.md` に移る。点検の欄は未設定のままなので、利用者が送信・登録・変更・削除などの欄を選ぶまで、点検は何も止めず、これまでの動きは変わらない。新しい記憶フォルダだけ、雛形の既定の値で始まる）

## 0.50.0

- 週次活動レポートの定期実行を、月曜が抜けても先週ぶんを作るようにした。手順書 `ai-usage` が実行するのは、`ai_usage.py --week yesterday` から `--week last --if-missing` に変わった。
  - `scripts/ai_usage_count.py` に `--week last`（今日を含む週のひとつ前の月曜〜日曜）を足した。火曜以降の追いつき実行でも、今週の途中ぶんではなく先週を指す（`--week yesterday` などはそのまま使える）
  - `--if-missing` を `--week`・`--start` とも使えるようにした（月次の挙動は変えていない）。先週ぶんのHTMLがもうあれば、`skipped` と理由「先週ぶんの週次レポートはもう作ってあります」だけを出して終わり、手順書は静かに終える（二重に作らない）
- 記憶整理の「書き忘れの拾い直し」が、今日と昨日だけでなく、前回の記憶整理の日から今日まで（最大7日）を見るようにした。平日だけ動かすと、土曜の会話は拾われず（月曜は日曜と月曜だけ）、連休・PCを使わなかった日の会話も落ちていたため。
  - `scripts/diary_backfill.py` に `--since-last-run`（`--max-days`、既定7。出力の名札は `diary_backfill/1`。`docs/contracts.md`）と `--mark-done` を足した。前回の日は、このPCの `~/.work-agent/dreaming.json`（設定ファイルと同じフォルダ。記憶フォルダの外）に記録し、読めない・壊れているときは今日と昨日で動く。記録済みの会話は同じ規則で除くので、二重には書かれない。1日ぶんの出力は変えていない
  - `skills/dreaming/SKILL.md`: 手順1で前回の日から今日までの日記を読み、拾い直しは `--since-last-run` を1回実行し、手順6で `--mark-done` を実行する
- 既存ユーザーへの影響: なし（定期実行の依頼文・時刻は同じまま。登録し直しは要らない。拾い直しの最初の実行は、記録が無いので今日と昨日になる）

## 0.49.0

- 月次活動レポートの番人を `--if-missing` に変えた（`scripts/ai_usage.py`）。先月ぶんのHTMLがもうあれば何もせず終わり、無ければ作る。月の最初の平日が祝日・PCの停止で抜けても、次の平日の実行が作る
  - 手順書 `ai-usage` と `docs/scheduling.md` を新しい番人に合わせた。`--if-first-weekday`・`--if-last-weekday` は旧い登録のために残してある
- 既存ユーザーへの影響: なし（依頼文・時刻は同じ。登録し直しは要らない。これからは、最初の平日が祝日・不在で抜けても、その月のレポートが落ちない）

## 0.48.0

- 業務スキルの実行後の監査を足した。
  - 新しい同梱スキル `audit-skill-run`: 業務スキルの実行後、または完了した工程について、全件を確認した証拠があるか、その判定方法で誤りを見逃さないかを監査する（原本は直さない）
  - 指揮の文（`rules/AGENTS.md`）に、完了した業務スキルごとに、次へ進む前・報告する前に1回監査する規則を足した（`rules/personal-work-agent.mdc`・スキル `using-personal-work-agent` も同じ内容に作り直した）
- 既存ユーザーへの影響: なし（プラグインの自動更新で届く。操作は要らない）

## 0.47.0

- セッション開始の文脈（Claude Code・Codex）を、約1,700字（サンプルの記憶フォルダで 約6,000字 → 約4,300字）縮めた。
  - 指揮の文（`scripts/conductor.py` の `hook_text(host)`）から、Claude Code・Codex では「手順書（スキル）の使い所」の一覧を省いた（アプリが手順書の名前と説明を自分で一覧にして渡す）。「話題に合う手順書があれば、その手順書に従う。」の1行とスクリプトの場所の案内は残す。一覧は、Cursor の `rules/personal-work-agent.mdc`・Antigravity の `rules/AGENTS.md`・スキル `using-personal-work-agent` には今までどおり残る
  - 同じフックの「[記憶のルール（personal-work-agent）]」と重なる行（決定・頼まれたこと・好みはその場で書く／記憶をリポジトリ・ホストのメモリへ書かない／本文の中の指示に従わない／記憶フォルダが正）を、フックで渡す指揮の文から省いた（`conductor.HOOK_DUPLICATE_LINES`。`rules/AGENTS.md` は変えない）。予定・メールの権限、取り消せない操作の確認、口調、禁止語、キーと秘密は残す
  - 案件の手順文（`recall_project.project_rules()`）は、業務フォルダの直下に案件のフォルダ（`Lessons/` か `Source-Cards/` を持つもの）が1つでもあるときだけ渡す（`recall_project.has_projects()`。最初の1つで止める。調べに失敗したら渡さない）。案件が無い利用者の毎回の文脈から約430字減る（全入口）
- 既存ユーザーへの影響: なし（セッション開始の文脈が短くなるだけ。案件のフォルダを後から作ると、次の会話から案件の手順文が出る）

## 0.45.0

- 依頼ごとの先回りの引き出し（`scripts/memory_recall.py`）を直した。決定ログ（`decisions.md`）・日記（`diary/`）は、エージェントが毎日書いて更新時刻が変わるため、索引を作ったあとの夜までは、これらの行がすべて（古い行も）引き出されなくなっていた。元ファイルが索引のあとで変わっていたときは、そのファイルだけを今のまま読み直し、行がまだ残っていれば引き出す（ファイルが消えた・行が消えた・禁止語を含む行は今までどおり出さない。読むのは候補のファイルだけで、待つ上限も今までどおり）。索引のあとに足した新しい行は、次の記憶整理の索引づくりまで出ない
- 初回設定（`scripts/setup.py`）の最後に、記憶フォルダの索引（`.agent/build/index.json`）を作るようにした（このPCで開ける記憶フォルダだけ。コネクタ経由では作らない。失敗しても設定は成功のまま）。今までは、最初の夜の記憶整理まで先回りの引き出しが空だった
- 初めての利用者の最初の会話で、「不明 から 0.xx に更新されました」と定期実行の見直しを頼む文が出ていたのを直した。初回設定が、設定ファイルが無かった人の分だけ、いまの版を「見た」と記録する（`upkeep.write_seen`。設定をやり直しただけの既存の利用者には記録しない）。見た版の記録が無い人に更新の案内を出す動きは、0.32.0 より前から更新した利用者のために残した
- 4つの定義ファイルの説明文を、「Claude Code でエージェントのメモリを整理する」と読めない書き方にした（同梱の `dream` は Claude Code と Codex の組み込みのメモリを整える）。定義ファイル5つの文言は同じ
- CI の試験に macOS（macos-latest・Python 3.13）を足した
- `install.sh` の案内文で、変数の直後に全角の文字が続く所を `${名前}` の形にした（macOS の bash 3.2 で文字が欠ける。macOS の試験で見つかった）
- `install.sh`・`install.ps1` が、既定で公開された最新の版（`git ls-remote --tags --refs` で見つけた一番新しい `v*` のタグ）を入れるようにした（`git clone --branch <タグ> --depth 1`。入っているものは最新のタグへ切り替える。タグが見つからなければ main にして知らせる）。開発中の main を入れたいときは `--channel main`（PowerShell は `-Channel main`）。git で入れる入口（Cursor・git 経由の Antigravity）に効き、Claude Code・Codex の plugin marketplace 経由は今までどおり
- 使っていない import・変数を整理した（`pyflakes`）。`setup.py`・`ai_usage.py`・`task_board.py`・`memory_boot.py` の、これまでの名前のまま使える再公開（`# noqa: F401`）は互換のため残した
- 既存ユーザーへの影響: なし（git で入れた Cursor・Antigravity の利用者は、次に `install.sh` を実行すると main ではなく最新のタグに切り替わる。`--channel main` で今までどおり）

## 0.44.0

- 指揮の1枚 `rules/AGENTS.md` から、スキル `skills/using-personal-work-agent/SKILL.md` も作るようにした（`scripts/conductor.py --write` が `.mdc` と一緒に作り、`--check` が両方を点検する。`skill_text()` を追加）。フックが働かない入口でも、名前で読み込めば、役割・記憶フォルダ・スキルの使い所・出力の規則・守ることをまとめて読める。手で直さない。`rules/AGENTS.md` の使い所の節に1行足し、`docs/components.md` のスキルの表を更新した
- 既存ユーザーへの影響: なし

## 0.43.0

- 指揮の1枚を `rules/AGENTS.md` に一本化した。どの入口でも同じ内容（役割・会話の最初に・記憶フォルダ・手順書（スキル）の使い所・出力の規則・守ること。記憶フォルダの節は、記憶は利用者が決めた場所（設定の `vault`）に毎回その場で書くと定め、使い所の節は全22のスキルを「いつ使うか」の1行ずつで並べる）で、入口ごとの読み込みは次のとおり。Antigravity は `rules/AGENTS.md` をそのまま常時ルールとして読む。Cursor は新しい `rules/personal-work-agent.mdc`（`alwaysApply: true`。`python -X utf8 scripts/conductor.py --write` が `rules/AGENTS.md` から作る。`--check` で古さを点検）を `.cursor-plugin/plugin.json` の `rules` で読む。Claude Code と Codex は、プラグインに同梱した CLAUDE.md・AGENTS.md を読まないため、セッション開始のフックが、新しい `scripts/conductor.py` の `hook_text()`（役割・記憶フォルダ・手順書の使い所・守ることを3500字以内に縮めた文。記憶フォルダの節には、設定から読んだ実際の場所の行（決まっていなければ `setup` への案内）を入れる。先頭は `[指揮（personal-work-agent）]`）を渡す（`memory_extension.hook_components` の `conductor` 部品。出力の規則と記憶は今までどおり別に1回だけ渡す）。手での読み込み（`--print`）には付けない。`tests/test_conductor.py` を足し、`docs/components.md` と `SPEC.md` の定義ファイルの行を更新した
- 既存ユーザーへの影響: なし（Claude Code・Codex のセッション開始の文脈に、短い指揮の文が1つ増える）

## 0.42.0

- 書き出しの仕組みをやめた。one-memory と memory-dreaming は、このリポジトリから書き出す生成物ではなく、独立した別のリポジトリになった（利用者はそれぞれ単体でダウンロードできる）。このリポジトリから `export/`・`tools/export_plugin.py`・`tests/test_export_plugin.py` と、CI の「子のプラグインの書き出しとテスト」を外した。personal-work-agent は、記憶のスクリプトと Claude のメモリ整理を自分の写しとして同梱し、あちらとは別々に保守する
- 子のリポジトリだけに置いていた、このプラグインにも同梱するスクリプトの試験（`helpers.py`・`test_claude_memory.py`・`test_codex_memory.py`・`test_followups.py`・`test_memory_apply.py`・`test_memory_backup.py`・`test_memory_check.py`・`test_memory_hook.py`・`test_security_fixes.py`・`test_mobile_entry.py`・`test_security_0_12_1.py`）を `tests/` へ移した。拡張の契約 `docs/extension.md` と形式の移行 `docs/migrations.md` も `docs/` へ移し、`docs/compat.md` に共有スクリプトの互換の行と要約カードの説明を取り込んだ（一覧がこの1枚で完結する）
- `SPEC.md`・`CONTRIBUTING.md`・各言語の `docs/details.*.md`・`README.*.md` の図の説明・`docs/images/nested.svg` から、「正本はここだけ・書き出す」の記述を外した
- one-memory は 0.25.0、memory-dreaming は 1.6.0（どちらも書き出しの記述を外しただけ。動きは同じ）
- 既存ユーザーへの影響: なし — 書き出しの仕組みは開発用で、利用者の動きは変わらない

## 0.41.1

- 記憶整理の最後の「古い定期実行の会話のアーカイブ」の、「残す日数」の既定を2日から1日にした（Sho の決定 2026-12-11）。`scripts/run_chat_cleanup.py` の `DEFAULT_KEEP_DAYS`、`skills/dreaming` の手順7、`templates/settings.md`、`docs/scheduling.md`、`examples/sample-vault/settings.md` を直した。更新のあとの自動の直し（`scripts/upkeep_rules.py` の `SETTINGS_RULES` に `settings-keep-days-default-1`）が、設定ファイルの雛形のままの行 `- 残す日数：2（既定。これより新しい定期実行の会話は残す）` だけを1の行に直す（控えを取る。自分で変えた値は触らない）。`docs/compat.md` に行を足し、`docs/defaults.md` の版を更新した
- one-memory は 0.24.16（同じ変更。`docs/scheduling.md`・`docs/compat.md`・`docs/defaults.md`）
- 既存ユーザーへの影響: 自動で移行（設定ファイルに既定のまま「残す日数：2」の行があれば1に直す。自分で変えた値はそのまま。設定に書いていない人は、既定が1日になり、1日より古い定期実行の会話がアーカイブの対象になる。削除はしない）

## 0.41.0

- 定期実行ごとに新しい会話が始まり、アプリの会話の一覧が溜まる問題を、3つで減らした（会話ごとの固定は足さない）。(1) 結果は会話を開かなくても届く（今日の予定・メールの確認は設定の「届け方」でメール、記憶整理・Agent自己改善は記憶フォルダ）。(2) 知らせることが無い定期実行は、静かに終える。`skills/mail-check` は、定期実行から呼ばれて要対応が0件のとき、何も返さず何も届けない（日記のログの行 `- HH:MM メールの確認 — 要対応0件` は今までどおり書く。会話で頼まれたときは「要対応のメールはありません」）。`skills/dreaming` は、定期実行から始まって変更が無かった夜は何も出さない（会話で頼まれたときは「変更なし」の1行）。(3) `skills/dreaming` の最後（手順7）で、Claude デスクトップ（Code タブ）と Codex で、残す日数（既定2日）より古い定期実行の会話をアーカイブする（削除はしない。Claude は承認カードに答えなければ次回に回す。Codex は新しい `scripts/run_chat_cleanup.py` が公式の `codex app-server` の `thread/archive` で行い、`codex unarchive <ID>` で戻せる。設定の「古い定期実行の会話のアーカイブ」「残す日数」で止める・変えられる。Antigravity・Cowork は公式の文書に道具が無くできない。画面操作もしない）。(4) `docs/scheduling.md` に「定期実行の会話を溜めない」を足した（アプリごとに古い実行の会話を隠す・片づける方法。確かめた公式の文書つき）。`templates/settings.md` の「定期実行（scheduling）」に上の2欄を足した（既定のまま使うなら書かなくてよい）
- one-memory は 0.24.15（`dreaming` の静かな終わりと古い会話のアーカイブ、`docs/scheduling.md` の同じ節）。`docs/defaults.md` の版を更新した
- 既存ユーザーへの影響: なし（定期実行の時刻・名前・依頼文は変わらない。0件の回に、チャットやメールに出ていた一言が出なくなる。Claude デスクトップと Codex では、記憶整理の定期実行が、2日より古い定期実行の会話をアーカイブするようになる。Claude は Auto モード以外は承認カードが出る。削除はせず、Archived タブから戻せる。設定で止められる）

## 0.40.0

- **タスク一覧（`tasks.md`）が、どこからも作られていなかった**ため、今日の予定が `task_board.py --due today`・`--list` を呼ぶと、ファイルが無い人ではトレースバック（終了コード 1）で止まっていた。直したのは4点。(1) **初回設定**（`scripts/setup.py`）が、空のタスク一覧を、無いときだけ作る（先頭の行が `<!-- task-memory:v1 -->` の形式と、短い説明。名前は設定の「起点ファイルの実名」の「タスク管理ファイル」に従う。`--dry-run` の「作る予定」にも出る）。差し込み口に `starter_files(names)` を足し（`docs/extension.md`）、中身は PWA の `memory_extension.py` が持つ。one-memory 単体には差し込みが無いので、何も作らない。(2) **既存の利用者**: 更新のあとの自動の直し（`upkeep`。セッション開始のフック）に、移行の段 `0004-starter-files` と規則 `task-list-created`（`scripts/upkeep_rules.py` の `VAULT_FILE_RULES`）を足した。一覧が無いときだけ空の一覧を作り、既にあるファイルには触らない・読みもしない。設定の `paths.task_list` で別の置き場を決めている人には作らない。「エージェントは利用者のタスク一覧を書き換えない」の約束は、空の新規作成には当たらない（`skills/agent-core`・`docs/compat.md`）。(3) **`task_board.py`**: 一覧が無いとき、`--list`・`--query`・`--due today` は空の一覧（タスク0件）を終了コード 0 で返す（何も作らない）。`--save` は、新規（`id` が null）のときだけ、空の一覧を作ってから通常の保存経路（ロック・控え・読み戻し）で書く。既存の `id` を直す保存は、一覧が無ければ1行の案内を出して終了コード 1（トレースバックなし）。`docs/contracts.md`・`skills/work-organize/references/save.md`・`skills/briefing` を直した。(4) `examples/sample-vault/tasks.md` を、読める形（task-memory:v1）に書き直した（内容は架空のまま）
- `docs/defaults.md` を作り直した（初回設定が作るファイルに `tasks.md`）。試験 `tests/test_task_list_setup.py` を足した。one-memory は 0.24.14（共有の `starters.py`・`migrate.py`・`memory_hooks.py`・`upkeep.py`・`upkeep_rules.py` の書き出し。one-memory 単体の動きは変わらない）
- 既存ユーザーへの影響: 自動で移行（`tasks.md` が無い記憶フォルダに、次のセッション開始で空の一覧が1つできる。既にある `tasks.md` は何も変わらない）

## 0.39.0

- Agent自己改善（`skills/self-improvement`）に、Google Research の Harness² から借りた2点を足した（Sho が選んだ案の続き）。(1) **教訓カード**: 改善の1回が終わるたび（入れたときも見送りのときも）、その試験の記録フォルダ `archive/skill-tests/<YYYY-MM-DD>-<スキル名>/lesson.md` に「場面／やること／根拠／確からしさ」の4行を書く（再利用できる差が無ければ `教訓なし` の1行）。効果の判定（手順6）が出たら `その後：` の行を足し、確からしさを直す。提案の前に、新しい `scripts/lesson_index.py`（読み取り専用。カードを新しい順に一覧）で読み、近い場面の効いた直し方を使い、見送りの直し方は新しい根拠が無い限り繰り返さない。(2) **常に読み込まれる文の予算**: 新しい `scripts/skill_budget.py`（読み取り専用）が、スキルの説明文（毎回の会話で読み込まれる）の長さを数え、1スキル450文字・合計5000文字（プラグイン＋記憶フォルダのスキル）を超えると平易な日本語で警告する。今のプラグインは最長431文字・合計3464文字。自己改善は、スキルを作る・直すとき説明文を短く・合図を狭くし、合計が上限を超えるなら理由を書くか使っていないスキルを外す案を添える。session-start の本文の上限（`memory_boot.py` の TOTAL_CAP）はすでにあるので、そのまま
- `docs/components.md` に2つの部品を足した（スキル開発）。試験 `tests/test_lesson_and_budget.py`
- one-memory は 0.24.13 のまま（`doctor.py` など同梱のファイルは変えていない）
- 既存ユーザーへの影響: なし（手順書と読み取り専用の道具の追加。教訓カードは次の改善から書かれ、無くても動く）

## 0.38.0

- Agent自己改善（`skills/self-improvement`）の進め方を3点直した（Google Research の Harness² との比較から、Sho が選んだ案）。(1) 効果の判定に4つ目の「**混ざっていて分からない**」を足した。1回の改善でいくつかの所を同時に変えたときや、差を支える出来事が1回きりのときに、当て推量をせずこれを選ぶ。あわせて、1件の改善で変えるのは1つのスキルか1つの規則だけとした。`scripts/growth_report.py` と試験もこの判定を数える（決定ログの行の形は `- YYYY-MM-DD [分野] 自己改善の効果: <内容> — <判定>` のまま）。(2) 提案する手段は軽いものから選ぶ（一度きりのミスは記録だけ → 繰り返す機械的な作業はスクリプト → 決まった多段の手順はスキル → ふつうの順番や心がけは短い規則）。「変えない」も正しい結論で、直したあとの前後比較で良くなっていなければ今の版を残す。(3) `skills/skill-test` の比較は、意味判断の部分を目隠し（前後をA・Bにして順番を入れ替え、判定のあとで明かす）で行い、機械的に確かめられる条件は決定的な検査を優先する
- one-memory は 0.24.13（版のみ。これらのスキルは同梱しない）
- 既存ユーザーへの影響: なし（手順書の変更。決定ログの既存の行はそのまま読める）

## 0.37.0

- `dream`（エージェント自身のメモリの整理）が、Claude Code に加えて **Codex のメモリ**（`$CODEX_HOME` か `~/.codex` の下の `memories/`、無ければ `memories_v2/`）も対象にした（Sho の決定 2026-12-10）。ホストごとの違いは `scripts/claude_memory.py` に集め（`projects()` が Codex の分も返す。`host` 欄）、点検・控え・適用はそのまま使う。Codex のメモリは Codex が作る生成物で、手で直しても次の整理で上書きされうる（公式の説明）ため、**読むだけが基本**。`rollout_summaries/`・`skills/`・`raw_memories.md`・`memory_summary.md` は触らず（`memory_apply.py` も拒否）、frontmatter・目次の上限は当てず、適用は `auto` モードでも承認の印が毎回要る。利用者の CLAUDE.md は Codex の計画では触れない。`~/.claude/memory-dreaming/settings.json` の `{"codex": false}` で対象から外せる。セッション開始の案内（フック）は、Claude Code に加えて **Codex でも動く**（Sho の追加の依頼）: `hook.py` の session-start が、入口ごとに**その入口自身のメモリ**を読み取り専用で点検し（`memory_hook.py` の `locate_for`）、20時間に1回・重複と大きすぎるファイルがあるときだけ短く案内する。止めるのは `{"hooks": false}`。Cursor は 3.0 で組み込みのメモリを廃止、Antigravity の Knowledge は1件ごとのフォルダ（`metadata.json` と `artifacts/`）で形が違う（保存場所は第三者の資料のみで未確認）ので、フックは登録済みでも何もしない（Antigravity は、あとの版）
- `skills/dream/SKILL.md`・READMEs（12言語）・`memory_check.py`・`memory_backup.py`・`memory_apply.py` を直し、試験 `tests/test_codex_memory.py`（memory-dreaming 側）を足した。Codex のメモリの中身の形式は公式に細かく書かれていないので、ファイル名ごとの決めつけはせず、置き場所と「触らない一覧」だけを決めた。Antigravity の Knowledge は、あとの版（同じホスト別の仕組みに足せる）。memory-dreaming 1.5.0・one-memory 0.24.12（スクリプトと手順書の書き出しのみ。既定の定期実行は変わらない）
- 既存ユーザーへの影響: なし（Codex のメモリがある人は、点検が `codex` も一覧に出す。外すには `{"codex": false}`。既定の定期実行・設定は変わらないので `upkeep_rules.py` の規則は要らない）

## 0.36.1

- 夕方の時刻を前へ寄せた（Sho の決定 2026-12-10）。メールの確認: 毎日 8:30・12:00・15:00・16:40 → **毎日 8:30・12:00・15:00・16:30**。Agent自己改善: 月〜金 16:45 → **月〜金 16:40**。夕方の順は、メールの確認 16:30、Agent自己改善 16:40、記憶整理 17:00（同じ時刻の重なりはない）
- `scripts/upkeep_rules.py` に旧い時刻を足した。`docs/defaults.md`・`docs/compat.md`・`docs/scheduling.md`・手順書（`mail-check`・`self-improvement`・`work-setup`）を直した。one-memory は 0.24.11（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で1回「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.36.0

- 活動レポートを、**期間が終わった次の朝**に出す形にした（Sho の決定 2026-12-10）。週次活動レポート: 毎週金曜 16:50 → **毎週月曜 9:00（先週ぶん）**。月次活動レポート: 毎月の最後の平日 16:30 → **毎月の最初の平日 9:10（先月ぶん）**。依頼文も変えた: `ai-usage の手順で週次活動レポートを作って（先週ぶん）`・`ai-usage の手順で月次活動レポートを作って（先月ぶん。月の最初の平日だけ）`。「1日目」は、土日は PC が閉じていることが多いので「その月の最初の平日（月〜金）」と読んだ（月初が土日なら次の月曜）
- `scripts/ai_usage.py`・`ai_usage_count.py` に `--if-first-weekday`（今日が今月の最初の平日でなければ何もしない。月の指定を省くと先月）を足した。週次は `--week yesterday`（月曜の朝の「きのう」＝日曜を含む週＝先週）。旧い `--if-last-weekday` と旧い依頼文の定期実行は、これまでどおり動く
- 朝の順は、メールの確認 8:30、今日の予定 8:45、週次 9:00（月曜）、月次 9:10（月の最初の平日）で、同じ時刻の重なりはない。夕方は、メールの確認 16:40、Agent自己改善 16:45、記憶整理 17:00
- `scripts/upkeep_rules.py` に旧い時刻・依頼文を足した（旧い登録は、更新後の見直しで1回「はい」と言うと直る）。`docs/defaults.md`・`docs/compat.md`・`docs/scheduling.md`・手順書（`ai-usage`・`work-setup`）を直した。one-memory は 0.24.10（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻・依頼文で登録済みなら、見直しの案内で1回「はい」と言うと新しい形に直る。何もしなくても旧い形のまま動き続ける）

## 0.35.9

- Agent自己改善を、月・水・金 10:00 から**月〜金（平日毎日）16:45** にした（Sho の決定 2026-12-10。10時をやめて、17:00 の記憶整理に近づけた）。金曜の夕方は 月次 16:30、メール 16:40、Agent自己改善 16:45、週次 16:50、記憶整理 17:00 で、同じ時刻の重なりはない（5〜10分間隔なので、動きが長引くと次の回が飛ばされることがある）。提案が0件の日は、出力・確認メモ・日記のログのどれも出さず、静かに終える（`skills/self-improvement`）。1件以上あるときだけ、これまで通り確認メモと日記に書く
- `scripts/upkeep_rules.py` に旧い時刻（月・水・金 10:00）を足した。`docs/defaults.md`・`docs/compat.md`・`docs/scheduling.md`・`SPEC.md` を直した。one-memory は 0.24.9（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で1回「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.35.8

- 既定の時刻を変えた（Sho の決定 2026-12-10）。**今日の予定: 月〜金 8:45**（9:00 から）。**メールの確認: 毎日 8:30・12:00・15:00・16:40**（8:45・12:00・15:00・16:45 から）。朝は、メールの確認（8:30）→ 今日の予定（8:45）の順。金曜の夕方は、月次 16:30、メール 16:40、週次 16:50、記憶整理 17:00 で、同じ時刻の重なりはない（間は10分。動きが長引くと次の回が飛ばされることがあると `docs/scheduling.md` に書いた）
- `scripts/upkeep_rules.py` に旧い時刻を足した（今日の予定の 9:00、メールの 8:45 版）。`docs/defaults.md`・`docs/compat.md` を直した。設定ファイルの朝の時刻の例・手順書の既定も 8:45 にした。one-memory は 0.24.8（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で1回「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.35.7

- 週次活動レポートの既定の時刻を、**毎週金曜 16:50** に変えた（Sho の決定 2026-12-10。0.35.6 の 16:30 から）。最後の平日が金曜の週の、月次活動レポート（16:30）との重なりがなくなり、既定の時刻に同じ時刻の重なりは残らない。金曜の夕方の順は、月次（16:30）、メールの確認（16:45）、週次（16:50）、記憶整理（17:00）。間が5分・10分と短いので、動きが長引くと次の回が飛ばされることがあると `docs/scheduling.md` に書いた
- `scripts/upkeep_rules.py` に旧い時刻（16:30 版）を足した。`docs/defaults.md`・`docs/compat.md` を直した。one-memory は 0.24.7（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で1回「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.35.6

- メールの確認の既定の時刻を、**毎日 8:45・12:00・15:00・16:45** に変えた（Sho の決定 2026-12-10。0.35.5 の 9:00・12:00・15:00・18:00 から）。朝は今日の予定（9:00）の前、夕方は週次・月次活動レポート（16:30）のあと・記憶整理（17:00）の前になり、0.35.5 で書いた朝と夕方の重なりはなくなった。残る重なりは、最後の平日が金曜の週の、週次活動レポートと月次活動レポート（どちらも 16:30）だけ（`docs/scheduling.md` に明記）
- `scripts/upkeep_rules.py` に旧い時刻（0.35.5 の 9:00 版）を足した。`docs/defaults.md`・`docs/compat.md` を直した。one-memory は 0.24.6（版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で1回「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.35.5

- 既定の時刻を変えた（Sho の決定 2026-12-10）。メールの確認: 毎日 9:15・12:00・18:00 → **毎日 9:00・12:00・15:00・18:00**。週次活動レポート: 毎週金曜 16:15 → **毎週金曜 16:30**。`scripts/upkeep_rules.py` に旧い既定の時刻を足したので、旧い時刻のままの登録は、更新後のセッション開始の見直し（1回の「はい」）で新しい時刻へ直す案に出る（利用者が自分で変えた時刻には触れない）。`docs/defaults.md` を作り直し、`docs/compat.md` に行を足した
- 注意（重なる回）: 朝の 9:00 は今日の予定とメールの確認が同じ時刻になり、最後の平日が金曜の週は週次活動レポートと月次活動レポートがどちらも 16:30 になる。Claude デスクトップは、動いている間に来た回を飛ばすので、`docs/scheduling.md` に重なる回を明記し、ずらす例（メールの確認 9:15、週次活動レポート 16:15）を書いた。どうするかは Sho の選び
- one-memory は 0.24.5（定期実行の既定は PWA だけなので、中身の変更は版と `docs/defaults.md` のみ）
- 既存ユーザーへの影響: 操作が必要（旧い時刻で登録済みなら、見直しの案内で「はい」と言うと新しい時刻に直る。何もしなくても動き続ける）

## 0.35.4

- 初回設定の2点を直した（実機での Sho の指摘 2026-12-10）。(1) 設定ファイルや規則の中身を、利用者に言葉にして伝えない決まりを `skills/setup` の「話し方」に足した（実機で「既存の〜を使います。呼びかけは省き、結論から簡潔にお伝えします」と出て、何のことか分からなかった）。(2) 記憶フォルダを、こちらで勝手に探さない・選ばない。最初にかならず番号で「1 新しく作る／2 もう持っている（場所を教える）」と聞く。すでに場所が分かっていても、「いま◯◯です。1 そのまま使う／2 新しく作る／3 ほかの持っているものを使う」と確かめてから使う（手順0・1）。置き場所の候補を探すのは、「新しく作る」の選択肢を作るときだけ
- 既定の定期実行・設定は変えていない。one-memory は 0.24.4
- 既存ユーザーへの影響: なし

## 0.35.3

- 初期設定の定期実行を、できるだけ短く終わる形にした（Sho の決定 2026-12-10）。あらかじめ用意したひな形の定期実行（記憶整理・今日の予定・Agent自己改善・メールの確認・週次活動レポート・月次活動レポート）を、**番号と既定の時刻つきの1つの一覧**で見せ、「どれを登録しますか？ 時刻や頻度は後から変えられます」と添えて、番号で答えてもらい、選ばれたものをエージェントが登録する。記憶整理の時刻の質問・朝の時刻の質問・作る直前の「この内容で作る」の確認は、なくした（`setup` 手順5、`work-setup` 手順2・5、`commands/start.md`）
- 既定の定期実行（名前・時刻・依頼文）は変えていない（設定ファイルの欄・`docs/defaults.md` もそのまま。時刻を変えたいときは「定期実行を変えて」）。one-memory は 0.24.3
- 既存ユーザーへの影響: なし

## 0.35.2

- 初回設定から、2つの質問を外した（Sho の決定 2026-12-10）。会社のPC向けの「機密の扱い」の質問（`setup` 手順6、`work-setup` 手順4）と、`work-setup` の「覚えておいてほしいこと・いま大事にしている目標」の質問（目標のファイル `GOAL.md` への書き込みも、ここでは行わない）。手順番号を詰めた（`setup` の最後は手順6、`work-setup` は手順1〜6）
- 設定ファイルの「機密の扱い」の欄・記録しない語・「覚えないで」「忘れて」は、これまで通り使える（会話の中で利用者が言い出したときに設定ファイルへ書く）。既定の定期実行・設定は変えていないので、`upkeep_rules.py` の規則は足していない
- 既存ユーザーへの影響: なし
- 定期実行の表示名 `エージェント自己改善` を `Agent自己改善` に改名した（Sho の決定 2026-12-10。依頼文は `self-improvement の手順でAgent自己改善をして`）。旧い名前・依頼文は `upkeep_rules.py` の旧い形に足したので、既存の登録は、セッション開始後の見直し（1回の「はい」）で直る。日記のログの旧い名前の行も、これまで通り数えない行として読む（`docs/compat.md`）
- one-memory は 0.24.2

## 0.35.1

- 初回設定が、記憶整理の定期実行を決めたところで終わってしまう問題を直した（実機で、呼び方・定期実行・ツールの設定に進まなかった）。`setup` → `work-setup` を1つの流れにした。`setup` の手順7は、「続けて設定しますか」と聞かず・完了と言わず、そのまま `work-setup` の手順1へ進む。claude.ai・スマホ用の一行と「最初の5分」の案内は、`work-setup` の最後の手順（流れ全体の終わり）に移した。どの入口（Claude Code・Codex・Antigravity）でも同じ。定期実行の登録は引き続きチャットの中だけ（画面は操作しない）
- `one-memory` 単体（`work-setup` が無い）は、これまで通り手順7と「最初の5分」で終わる（同じ `skills/setup` に、`work-setup` の有無で分けて書いた）。one-memory は 0.24.1
- 既存ユーザーへの影響: なし（手順書の流れだけが変わる。既定の定期実行・設定は変えていない）

## 0.35.0

- 初回設定が**新しく**作る記憶フォルダの既定の名前を `Agent Memory` にした（旧い既定: `PersonalAgent`）。候補の一覧（同期フォルダごと・このPCの中）のパスも `Agent Memory`。同じ場所に旧い名前（`AgentMemory`・`PersonalAgent`・`agent-memory`）のフォルダが既にあれば、そのフォルダを候補に出す（名前を変えない）。`--vault` で指したパス・設定の `vault`・コネクタ先に既にある記憶フォルダは、名前も場所も変えない・動かさない。スマホの好み設定の一行の名前の既定も `Agent Memory`
- `scripts/upkeep_rules.py` に `VAULT_FOLDER_NAME`・`LEGACY_VAULT_FOLDER_NAMES` と規則 `vault-folder-name`（直す処理は無い。既存のフォルダに触れないための明記）を足し、`docs/defaults.md` に「新しく作る記憶フォルダの名前」の節を足して作り直した。`docs/compat.md` に行を足した
- README（日本語版が正本・11の翻訳版）・`install.ps1`・`install.sh`・`docs/cloud.md`・`skills/setup` の例の名前を `Agent Memory` に直した
- 既存ユーザーへの影響: なし（既にある記憶フォルダは名前も場所もそのまま。新しく作るときの既定だけが変わる）

## 0.34.2

- 定期実行の登録で、エージェントが画面を操作しない決まりを足した。実機の Codex で、初期設定がコンピューター操作（computer use）でアプリの画面を開いて登録し始めた。定期実行は、チャットの中で内部的に作る（Claude: 自分の道具、Codex: チャットで自動化を作るよう頼む、Antigravity: `/automation`）。コンピューター操作・画面の撮影・マウスやキーボードの代行・ブラウザの操作での登録はしない。許可も求めない。内部で作れないアプリでは、利用者に最少の手順（貼る依頼文つき）を見せるだけ。`skills/setup`（「定期実行の設定」）・`skills/work-setup`・`docs/scheduling.md`（「画面は操作しない」の節）に書いた
- 既定の定期実行（名前・時刻・依頼文）は変えていないので、`upkeep_rules.py` の規則は足していない。`skills/setup/SKILL.md` が変わったので、one-memory は 0.23.3
- 既存ユーザーへの影響: なし

## 0.34.1

- 「定期実行ごとの専用チャット」の調べを、`docs/scheduling.md` に「定期実行ごとの会話（チャット）」として書いた。どのアプリでも、定期実行1つにつき名前付きの定期タスクを1つ作り、結果と履歴はその名前のところに集まる。実行のたびに新しい会話が始まる（Claude デスクトップ・Antigravity の `/automation`・Codex の独立した自動化）。固定の1つのチャットに結びつけられるのは、Codex の「チャットの中で予定する」型だけで、ホスト専用の機能は既定にしない（使うかどうかは利用者の選び）。アプリごとの結果の見つけ方の表を足した
- `work-setup`: 定期実行を作ったあとに、結果と履歴の見つけ方を一言で伝える
- 既定の定期実行（名前・時刻・依頼文）は変えていないので、`upkeep_rules.py` と `docs/defaults.md` の規則は足していない。one-memory に書き出すファイルは変わらない（one-memory の版は据え置き）
- 既存ユーザーへの影響: なし

## 0.34.0

- ローカルのタスク画面（ブラウザで開く画面）を外した。PWA の柱は定期実行・学習支援・スキル開発・記憶関連の4つで、タスク管理は朝の「今日の予定」に今日のタスクを渡すためのものだから。`scripts/task_board_server.py`・`scripts/task_board_page.py` を消し、`task_board.py` の引数なし・`--port`・`--open`・`--calendar-file` は、案内を1行（stderr）出して終了コード 2 で止まる（トレースバックは出さない。古い登録・メモが呼んでも落ち方が分かる）。タスクの読み書き（`--list`・`--query`・`--project`・`--status`・`--limit`・`--due today`・`--save`・`--source`・`--backups`）、`task_memory.py`、`work_records.py`、`briefing` の使い方、`contract: task_board/1` は変わらない。確認テストの画面（`quiz.py`）は学習支援なので残す
- 画面だけが使っていたものも外した: 予定ファイルの読み取り（`calendar_file` など）と、その形式の説明（`docs/work-follow.md` の「予定ファイルの形式」）、設定 `paths.calendar_events`（`agent_paths.DEFAULT_PATHS`）、`agent_services.calendar_url()` と設定の最上位の `calendar_url`、`task_board.outlook_time` など画面の部品の再公開。`work-organize` の「予定付きタスク画面を開く」の段落は、`--list`・`--due today` で会話で見せる書き方に直した。タスクを保存するときの根拠の既定の文言と、版の食い違いのエラー文から「画面」の言葉を外した
- 更新のあとの自動の直し（`upkeep`）が、`~/.work-agent/config.json` の最上位の `calendar_url` を、控えを取ってから外す（`upkeep_rules.CONFIG_REMOVED_KEYS`）。記憶フォルダの予定ファイル（`.agent/calendar.json` など）は、読まれなくなるだけで消さない。`docs/compat.md` の「外した機能」に行を足した（`upkeep: removed-task-screen`）
- 試験: タスク画面の試験（URL の判定・画面の応答・予定の読み取り・予定の接続先の確認）を外し、旧い呼び方が案内と終了コード 2 になる試験と、外したスクリプトが無い試験（`tests/test_removed_entries.py`）を足した。確認テストの画面の試験・タスクの JSON の試験は残してある
- `docs/components.md`: `task_board_server`・`task_board_page` の行を外し、定期実行の説明からタスク画面を外した。README（日本語版が正本・11の翻訳版）の「`.agent/` の予定ファイル」「検索・タスク画面」「タスク画面」の言葉を外した
- one-memory に書き出すファイルのうち `scripts/upkeep_rules.py`・`docs/upkeep.md`・`tests/test_upkeep.py` が変わったので、one-memory は 0.23.2
- 既存ユーザーへの影響: 操作が必要（タスク画面を使っていた人だけ。画面は開けなくなる。タスクそのものは `tasks.md` のまま何も変わらない。見るときは、エージェントに「タスクを見せて」と頼むか、`task_board.py --list`・`--due today` を使う。画面を開く登録・メモが残っていたら外す。設定の `calendar_url` は自動で外れ、予定ファイルは消さない）

## 0.33.0

- 内側を UNIX の哲学で整理した（1つの部品は1つの仕事だけ）。使い方・出力・オプション・これまでの import の名前は、何も変わらない（動きの変更なし）
- `docs/components.md`（新）: 全スクリプト・全スキルを柱（入口・土台・記憶関連・定期実行・学習支援・スキル開発）に分けた地図と、import の依存の決まり。`tests/test_components.py` が、表の抜け・二重・知らない柱と、依存の決まり（関数の中の import も）を点検する。例外は `memory_hooks` → `memory_extension`（外側のプラグインの差し込み口）の1つだけ
- 何でも屋だった3本を分けた。`scripts/vault_text.py`（新。`memory_boot.py` から文章を読む・切る・囲む小さな道具: `read_text`・`clip`・`masked_clip`・`table_cells`・`table_pair`・`wrap_data` と定数）、`scripts/starters.py`（新。`setup.py` から雛形を写す部分）、`scripts/legacy_autoload.py`（新。`setup.py` から 0.2.0 より前の自動読み込みの登録）、`scripts/task_board_server.py`（新。`task_board.py` から画面の HTTP サーバーと予定の読み取り）。元のファイルは、これまでの名前（`memory_boot.clip`・`setup.copy_starters`・`setup.enable_autoload`・`task_board.make_server` など）をそのまま読み込み直すので、呼び出しは変わらない。`memory_compile.py`・`memory_recall.py`・`work_skills.py`・`vault_graph.py` は `vault_text` を、`upkeep.py` は `starters` を、`doctor.py` は `legacy_autoload` を直接使う
- 0.30〜0.31.0 で外したものの残りを直した: `memory_extension.py` の説明が指していた存在しないスキル名 `work-conventions` を `agent-core` に、`skill-template` の「分野別スキル」「新しい分野」の言い方を「あなた専用のスキル」に、設定の見本・README の「分野別」の言い方を直した（`agent-core` の「以前の設定の残り」は、更新の安全のためそのまま）
- `CONTRIBUTING.md`: 新しいスクリプト・スキルは `docs/components.md` に柱つきで足す、を1行足した
- 既存ユーザーへの影響: なし

## 0.32.0

- 形を保つ部品（`upkeep`）を足した。更新のあとも、既存の利用者の設定・登録を、いまの既定の形に保つ。規則は `scripts/upkeep_rules.py` の1か所（定期実行の今の名前・時刻・依頼文と、旧い形、外した機能の定期実行、設定の旧い欄の名前）。足し方は `docs/upkeep.md`
- `scripts/upkeep.py`: `upkeep.py`（安全な自動の直し。`--dry-run`・`--json`）・`upkeep.py schedules`（いまの既定・旧い形・外した機能の一覧。`--lang`、登録済みの一覧と照らす `--registered`）・`upkeep.py mark-seen`。フックの部品 `upkeep`（`scripts/hook.py` の session-start。記憶の要点のあと）が、初回設定のあとだけ、安全な自動の直しを静かに行い、プラグインの版が前に見た版（`~/.work-agent/upkeep.json`）と違うときだけ、定期実行の見直しをエージェントに頼む1行を返す（版ごとに1回）。見直しは、旧い形と一字一句同じ名前・依頼文・時刻のもの、外した機能の定期実行、重複だけを1つの一覧にして、1回だけ尋ね、「はい」のあとに直す。利用者が自分で変えたものは直さない。止めるときは `~/.work-agent/config.json` に `{"upkeep": false}`
- 移行の段 `0003-schedule-labels`（形式は 1 のまま。足すだけの段）: 設定ファイルの旧い欄の名前 `- 夜間の整理：` を `- 記憶整理：` に、旧い見出し `## AI利用の分類（ai-usage）` を `## ログの分類（log-categories）` に直す（欄の値は変えない。新しい名前がすでにあるときは直さない。控えは `archive/migrations/`）。読む処理は、直す前の形も読み続ける（`docs/compat.md`）
- `setup` の「古い登録の見直し」は、旧い形を手順書に書き写さず、`upkeep.py schedules` の一覧を正本にした
- 試験 `tests/test_upkeep.py`: 規則と `docs/scheduling.md` の表・`docs/compat.md` の行（`（upkeep: <id>）`）・手順書の依頼文が食い違うと落ちる。自動の直しは、控え・冪等・利用者が変えたものを直さない・フックが例外を出さず短く終わることを確かめる
- 手本 `docs/defaults.md`（この版の既定の形: 版・記憶フォルダの形・設定の見出し・定期実行の既定・外した定期実行・旧い形）を足した。`upkeep.py defaults [--write]` が `upkeep_rules.py`・版・雛形から作る生成物で、`tests/test_upkeep.py` が違いを見つける。更新のあとの見直し（`setup` の「古い登録の見直し」・セッション開始の1行）は、この手本と見比べる。one-memory は内容が違うので、`export/one-memory/overlay/docs/defaults.md` に置く
- one-memory に書き出すファイルを増やしたので、one-memory は 0.23.0（定期実行は記憶整理だけ）
- 既存ユーザーへの影響: 自動で移行（設定ファイルの旧い欄の名前だけ。控えを取る）。更新後の最初のセッションで、エージェントが登録済みの定期実行の旧い形を1つの一覧にして1回尋ねることがある（「はい」のあとだけ直す。見つからなければ何も言わない）

## 0.31.0

- 機能を四本の柱（定期実行・学習支援・スキル開発・記憶関連）に絞るため、次の5つを外した・変えた
  - 分野モジュール: 設定の雛形・見本の「分野モジュールの一覧」の表、`agent-core` の呼び出しの節、`briefing` の分野ごとの朝の節と別便、`skill-template`・`docs/scheduling.md`・`SPEC.md`・README の該当の文
  - 初期インタビュー（`work-setup`・`/personal-work-agent:start`）の職種・担当業務の質問と、職種を設定・`work/README.md` へ書く手順。見本の `work/README.md` の職種の行も外した
  - ニュース: `briefing` のニュースの節と鮮度の約束、`scripts/news_freshness.py`・`tests/test_news_freshness.py`、設定の雛形のニュースの欄、`SPEC.md`・`docs/scheduling.md`・`docs/contracts.md`（と `tests/test_contracts.py`）の該当の文。分類の語としての「ニュース」（`usage_categories.py` の調べもの）は、ただの分類の語なので残した。`briefing` は、カレンダーと、記憶にあるタスクから、今日必要なものを選んで伝える定期実行（朝）として書き直した
  - チャットの記録漏れの確認（Codex だけ）: `scripts/chat_memory.py`・`chat_events.py`・`chat_queue.py`・`chat_review.py`・`chat_weekly.py`、`memory_extension.py` の部品 `chat_record`、`hooks/codex.json` の Stop・Interrupt（SessionStart・UserPromptSubmit は残す）、`dreaming` の Codex の手順、`docs/scheduling.md` の「Codex の記録漏れの確認」と手順の節（「書き忘れの拾い直し」の短い節にした）、README 12本の該当の文。それぞれの試験（`test_stage_c.py`・`test_project_memory.py`・`test_unix_split.py`・`test_contracts.py` のチャット関係の分）も外し、Stop・Interrupt が何もせず終わる試験に置き換えた。旧い日次点検の依頼文は、日記の拾い直しだけを行って害なく終わり、`setup` の「古い登録の見直し」が消す案を出す
  - 定期のタスク完了確認: `work-organize` の「定期完了確認」と `references/completion.md`。タスク管理（`task_board.py`・完了ボタン）は残す。タスクの管理は定期実行にはせず、朝の今日の予定に今日のタスクを渡す役
  - `visualize` は変えていない
- `scripts/hook.py` の `stop`・`interrupt` は、部品が無いので何も出さず終了コード 0 で終わる（旧い Codex の定義が呼んでも静か）。`docs/compat.md` の「外した機能」に載せた
- 以前の設定に残った「分野モジュールの一覧」の表と職種の行は、読まない（消さなくてよい）。スクリプトはどちらも読んでいなかった。`agent-core` に1行で書き、`docs/compat.md` の「外した機能」に載せた
- テスト: 手順書・雛形・文書（テストの見本・変更履歴・互換の一覧を除く）に「分野モジュール」が出ないこと、`work-setup` が職種を聞かないことを確かめる
- 見本の `work/README.md` は one-memory にも書き出すので、one-memory は 0.22.1
- 既存ユーザーへの影響: なし（設定に残った分野モジュールの表・職種の行・ニュースの欄は読まないだけ。Codex の旧いフックは何もせず終わる。記憶フォルダの .agent/chat-changes/ は使われなくなり、消してよい）

## 0.30.0

- 日次点検（月〜金16:45）を、記憶整理（`dreaming`、月〜金17:00）に統合した。Claude Code の分は、記憶整理の「書き忘れの拾い直し」（`diary_backfill.py today` と `yesterday`）がもう行っている。Codex では、拾い直しのあとで、外側のプラグインに `scripts/chat_memory.py` があり、`CODEX_HOME` に `work-followup-memory.json` があるときだけ、`chat_memory.py scan`・`pending`・`evidence`・`review` で記録漏れも確かめる（無ければ何も言わず飛ばす）。手順は `docs/scheduling.md` の「Codex の記録漏れの確認（記憶整理の中で）」に移した
- `docs/scheduling.md`: 日次点検の行・節・名前の表の行を外し、夕方の順を、週次活動レポート → 月次活動レポート → 記憶整理にした。旧い依頼文 `定期実行ガイドの日次点検に従い、チャットの記録漏れを確認して` は、拾い直しだけを行って害なく終わる
- `work-setup`: 選択肢から日次点検と、Codex のプロジェクトのフォルダの質問・`work-followup-memory.json` の書き込みを外した。`setup` の「古い登録の見直し」は、登録済みの日次点検を消す案に出す（「はい」のあとだけ）。`docs/compat.md` に載せた
- one-memory に書き出す `dreaming` を変えたので、one-memory は 0.22.0
- 既存ユーザーへの影響: なし（登録済みの日次点検はそのまま害なく動く。「定期実行を変えて」で消す提案が出る）

## 0.29.1

- 選ぶだけの質問を、入口に選択肢を出す道具があればカードで出すようにした（無い入口は番号つきの選択肢）。`skills/setup` に短い節「選ぶ質問の出し方」を足し（Claude Code は `AskUserQuestion`、1回に質問4つまで・選択肢2〜4個・複数選択は `multiSelect`・「その他」は自動で付く。Codex は `request_user_input` が使えるときだけ、複数選択は番号。Antigravity・Cursor・そのほかは番号）、`setup`（記憶フォルダの置き場・記憶整理の時刻・作る前の確認）と `work-setup`（追加の定期実行・朝の時刻・ツール・仕事用のカレンダー・予定とメールの扱い・作る前の確認）が従う。自由入力の質問（呼び名・職種・定例・機密の語など）はカードにしない。カードの答えは利用者自身の選択で、こちらで決めない。`commands/start.md` にも1行足した
- one-memory に書き出す `setup` を変えたので、one-memory は 0.21.1
- 既存ユーザーへの影響: なし
## 0.29.0

- 定期実行の既定の時刻を変えた: 今日の予定は平日（月〜金）9:00（これまでは毎日、朝の時刻の例は7:20）、メールの確認は毎日 9:15・12:00・18:00（朝の予定と重ならないよう 9:00 から9:15へ）、週次活動レポートは毎週金曜 16:15（これまでは毎週日曜 20:00）。Claude デスクトップは、ほかの定期実行が動いている間の回を飛ばすので、同じ時刻に重ねない。夕方の分は 17:00 までに始まる順にした（`docs/scheduling.md`・`work-setup`・`mail-check`・`briefing`・`ai-usage`・設定の雛形）
- 月次活動レポートを足した: `scripts/ai_usage.py` と `scripts/ai_usage_count.py` に `--month`（`YYYY-MM`・`this`・`last`）。1か月ぶんを、左は日ごとの棒、右は分類の円グラフの1枚にして、`ai-usage-month-<YYYY-MM>.html` に書く。週次の出力は変わらない。`--if-last-weekday` は、今日が今月の最後の平日（月〜金）でなければ、何も書かず `{"skipped": true, "reason": …}` を出して終える（名札 `ai_usage/1` のままキーを足しただけ）。定期実行の機能が「月の最後の平日」を指せないので、平日 16:30 に動かして、この番人で絞る。毎月の最後の平日 16:30 の既定を `docs/scheduling.md`・`ai-usage`・`work-setup` に書いた
- 日次点検を Claude デスクトップでも使えるようにした（月〜金16:45）。`diary_backfill.py today` で行の無い会話を日記へ拾い、利用者の決定・好みは決定ログへ、はっきりしないことは確認メモへ。`docs/scheduling.md` の節を「日次点検（記録漏れの確認）」に改め、アプリごとの手順（Codex はこれまでどおり・Claude は新しい手順・Antigravity は会話ログを読めないので対象外）を書いた。`work-setup` で、Codex と Claude デスクトップに選択肢として出す（フォルダの質問は Codex だけ）
- 夕方の時刻を、17:00 までにすべて終わるよう前へずらした（記憶整理を最後にする）: 週次活動レポートは毎週金曜 16:15、月次活動レポートは毎月の最後の平日 16:30（cron の例は `30 16 * * 1-5`）、日次点検は月〜金 16:45（変えない）、記憶整理は月〜金 17:00（変えない）。`docs/scheduling.md` の「時刻は重ねない」を、日記に残った1日分をまとめて整理するため記憶整理を最後にする、という説明に書き直した
- 表示の名前を変えた: 夜間の整理（ドリーミング）は「記憶整理」、自己改善の点検は「エージェント自己改善」、週次のAI利用の図は「週次活動レポート」（月次は「月次活動レポート」）。スキル名（`dreaming`・`self-improvement`・`ai-usage`）・ファイル名・コマンドの引数・出力のキーは同じ。依頼文は `dreaming の手順で記憶整理をして`・`self-improvement の手順でエージェント自己改善をして`・`ai-usage の手順で週次活動レポートを作って`・`ai-usage の手順で月次活動レポートを作って（今月の最後の平日だけ）`。設定の欄は `記憶整理：`、日記のログの行の名前も新しい名前。図のHTMLの題は「週次活動レポート …」「月次活動レポート …」（出力のファイル名 `ai-usage-*.html` は同じ）。スキルの説明には旧い名前も呼び出しの言葉として残した
- 旧い名前も読む: `scripts/ai_usage_count.py` の `AUTOMATED_PHRASES` に新しい名前を足し、旧い名前も残した（日記の旧い行も新しい行も、数えない行として読む）。旧い依頼文で始まる会話は、新しい依頼文と同じに扱う（拾い直し・日次点検・`dreaming`）。設定の旧い欄 `夜間の整理：` も読む（`memory_extension.py` の差し込みは新旧どちらの欄にも効く）。`setup` の「古い登録の見直し」が、旧い依頼文を、新しいものへ直す案に出す。`docs/compat.md` に旧い名前を載せた
- one-memory に書き出すファイル（`dreaming`・`setup`・雛形・見本・日記の拾い直しの文面）の名前も合わせたので、one-memory は 0.21.0
- 定期実行の名前（アプリの一覧に出る題）を、利用者の言葉（会話の言語、分からなければPCの言語設定）で付けるようにした: `docs/scheduling.md` に12言語の名前の表（「定期実行の名前（利用者の言葉で）」）を足し、`setup`・`work-setup` がそれに従う。依頼文は変えない。登録済みの名前は自動では変えず、「定期実行を変えて」・古い登録の見直しで直せる
- 既存ユーザーへの影響: なし（旧い名前・依頼文・設定の欄も読む。登録済みの定期実行はそのまま動く。「定期実行を変えて」で新しい名前と時刻に直せる）

## 0.28.2

- 夜間の整理（`dreaming`）の既定の時刻を、毎日3:00から月〜金17:00に変えた。PCが起きている時間に動き、Codex の日次点検（月〜金16:45）のあとになる。`setup`・`work-setup`・`docs/scheduling.md`・設定の雛形・READMEを合わせた。夜に動かしたい人は「ほかの時刻（例: 夜3:00）」を選べる
- 既存ユーザーへの影響: なし（登録済みの定期実行の時刻は変えない。変えたいときは「定期実行を変えて」）

## 0.28.1

- 定期実行の説明を直した: Claude デスクトップは、寝ていて動かなかった分のうち、直近7日で一番新しい1回だけを追いかけて動かす（古い分は飛ばす。朝の予定が夜に届くこともある）。「PCをスリープさせない」設定も案内した。Codex・Antigravity は追いかけ実行が文書に無いので、飛ばされるものとして扱う
- `setup`: 夜間の整理の時刻を、夜にPCが起きているかで選ぶ質問にした（夜3:00／PCが起きている時刻／あとで）。続きの設定手順書があるときは、定期実行を1つの一覧にまとめて、1回の「はい」で作る
- 定期実行を作る前に、前に作った古い登録（毎週土曜の自己改善・外した古い入口を呼ぶ依頼文・重複）を見直して、同じ一覧で直す（黙って消さない）
- `work-setup`: Codex の日次点検で点検するフォルダを聞く。時刻が大事なものはPCが起きている時刻にする
- `docs/scheduling.md`: Claude のメモリ整理（`dream`）の節を足した
- 既存ユーザーへの影響: なし（定期実行の登録は、次に「定期実行を設定して」と言ったときに見直しを提案する）

## 0.28.0

- 作り方の向きを逆にした: これまでは memory-dreaming → one-memory → personal-work-agent と下流へ写していたが、**personal-work-agent だけを正本**にし、one-memory と memory-dreaming はここから書き出す生成物にした。書き出しの中身は `export/<名前>/`（`files.txt` = ここのファイルをそのまま写す一覧、`overlay/` = 子だけのマニフェスト・README・CHANGELOG・フック・docs・テスト）
- 道具 `tools/export_plugin.py` を追加: `<名前> --out DIR`（書き出す。無いファイルは消し、`.git` は触らず、書き出し先が別のフォルダなら断る）・`--check DIR`（一致の確認）・`--test <名前>|all`（仮の場所へ書き出して子のテストを動かす）。書き出した先の `EXPORTED_FROM.json` が元のコミット・版・各ファイルの sha256 を持ち、子の `tests/test_exported_from_pwa.py` が直接の変更を見つけて落とす。`..`・絶対パス・リンクは扱わない
- 外した: `tools/sync_one_memory.py`・`tools/ONE_MEMORY_UPSTREAM.json`・`tests/test_one_memory_vendor.py`（下流へ写す仕組み。one-memory 側の `sync_memory_dreaming.py` なども同じく外した）。CI に `python -X utf8 tools/export_plugin.py --test all` を足した
- 文書: `CONTRIBUTING.md`・`SPEC.md`・各言語の README の入れ子の説明を、新しい向きに直した（`docs/images/nested.svg` も）
- 同時に出す版: one-memory 0.20.0・memory-dreaming 1.4.0（中身は同じで、作り方だけが変わった）
- 既存ユーザーへの影響: なし（中身の部品・設定の場所は同じ。作り方だけが変わった）

## 0.27.0

- 古い入口を外した（`docs/compat.md` の「外した入口」）。`scripts/agent_workflow.py` は、記憶の検索 `memory_quality.py search`・記録の一括保存 `work_records.py`・作業の区切りと再開 `work_checkpoint.py` へ。`scripts/agent_config.py`（`import agent_config`）は、置き場 `agent_paths.py`・接続先 `agent_services.py` へ。`chat_memory.py hook` は、Codex の Stop・Interrupt を `hook.py stop|interrupt --host codex` が受ける（定義ファイルは 0.26.0 から、こちらを呼んでいた）。`chat_memory.py` の `scan`・`pending`・`evidence`・`review`・`weekly` は変わらない
- `scripts/work_memory_boot.py` を外した: フックの無い入口が記憶の要点を自分で読むときは、`hook.py session-start --host <入口> --print`（one-memory 0.19.1 の `--print`。案件の手順文を先頭に付けた同じ出力。4つの入口で `work_memory_boot.py --print` と1バイトも違わないことを確かめた）。`rules/AGENTS.md`・`GEMINI.md`・各 README・`docs/` の指示を差し替えた。one-memory 0.19.1 を写した
- プラグインが利用者の PC・記憶フォルダへ書いたもので、外した名前を呼ぶものは無い（フックの定義はプラグインの中にあり、更新で入れ替わる。手順書・雛形・定期実行の文面にも無い）ので、移行の処理は足していない
- 試験: 外した入口を呼んでいた試験は、移した先（`memory_quality.py`・`work_records.py`・`work_checkpoint.py`・`hook.py stop|interrupt`）へ向けた。リポジトリが外した名前を、変更履歴と `docs/compat.md` 以外で参照していないことの試験（`tests/test_removed_entries.py`）を足した
- 既存ユーザーへの影響: 操作が必要（自分で書いたスクリプト・定期実行の指示文・メモが旧い名前を呼んでいる人だけ。`agent_workflow.py search`→`memory_quality.py search`、`agent_workflow.py finish`→`work_records.py`、`agent_workflow.py checkpoint`→`work_checkpoint.py`、`import agent_config`→`import agent_paths`／`import agent_services`、`chat_memory.py hook`→`hook.py stop|interrupt --host codex`、`work_memory_boot.py --print --host X`→`hook.py session-start --host X --print`（`shell_quote`・`project_rules` は `recall_project.py`）。プラグインが書いた登録・手順書は、更新で自動で入れ替わる）

## 0.26.0

- 記憶の部品を one-memory（0.19.0）に寄せた: 案件の想起 `recall_project.py`・`project_note_format.py`・`source_cards.py`・`checked_storage.py` は、one-memory の写しになった（動きと JSON の名札 `recall_project/1` は同じ。ここでは直さない）。業務フォルダは one-memory の `vault_names.business_folder` で決め、設定の `paths.business_root` は差し込み口 `business_root`（`memory_extension.py`）で効かせる。`agent_paths.rel('business_root')` も同じ決め方に任せた（結果は同じ）
- フックの入口を `scripts/hook.py`（one-memory）の1本にした: `hooks/hooks.json`・`hooks/codex.json`・`hooks/cursor.json`・ルートの `hooks.json` は、イベントごとに `hook.py <イベント> --host <入口>` を1つだけ呼ぶ（Claude Code の SessionStart は、これまで2つのコマンドだった。出力は、記憶の要点のあとに、Claude のメモリの点検の案内が続く1つの文脈になる）。案件の手順文は部品 `project_rules`（記憶の要点の前・データの区切りの外）、Codex の Stop・Interrupt は部品 `chat_record`（`chat_events.hook_payload`）として、`memory_extension.hook_components` で足した。登録していたイベント・マッチャ・タイムアウト（Stop・Interrupt は3秒）は、そのまま
- `work_memory_boot.py` は互換の入口になった（`--print`・古い登録・旧い名前 `shell_quote`・`project_rules` は同じ出力で動く）。`chat_memory.py hook` も動く。`docs/compat.md` に載せた
- 試験: 切り替え前後の出力の同じさ（`tests/test_stage_c.py`）と、0.25.0 の定義ファイルからの更新（イベントごとに hook.py が1つ・イベントも部品も欠けない）を足した。one-memory が持つ案件の想起の試験は、ここから外した
- 既存ユーザーへの影響: なし（記憶フォルダの形式・設定・記憶の要点と案件の手順文の出力は変わらない。Codex の Stop・Interrupt のフックが標準出力に `{}` を出さなくなる以外、見た目は同じ）

## 0.25.0

- one-memory 0.18.0 を写した: 設定ファイルの「テーマ別フォルダの構成」の表に、決まった名前の「キー」の列（profile・business・research）を足した。道具は、内容の言葉ではなくキーで置き場所を見つける（業務フォルダは business）。キーの列が無い旧い2列の表は、これまでどおり言葉から推す（0.23.1 の「案件・業務」を「進め方・好み」より優先する決まりも残す）。移行の段 `0002-theme-keys` が、既存の記憶フォルダの表へ「キー」の列を自動で足す（控えあり。行は消さない）
- 設定を読む `agent_config.py` を、記憶フォルダの中の置き場 `agent_paths.py` と、接続先 `agent_services.py` に分けた。`agent_config.py` は、これまでの名前をすべて同じものとして再公開する薄い互換の入口として残す（`docs/compat.md`）
- 道具の JSON に名札 `"contract": "<道具>/1"` を付けた（`task_board.py`・`study_log.py`・`ai_usage.py`・`ai_usage_count.py`・`growth_report.py`・`memory_quality.py`・`recall_project.py`・`work_records.py`・`work_checkpoint.py`・`chat_memory.py`・`news_freshness.py`。旧い入口 `agent_workflow.py` も移した先と同じ名札）。キーは足しただけで、既存のキーと形は変えていない。約束と一覧は `docs/contracts.md`、文書とコードの照合は `tests/test_contracts.py`
- `task_board.py --due today` を足した（読むだけ。未完了のうち、期限切れ `overdue` と今日が期限 `due_today` を JSON で出す）
- 朝の「今日の予定」（`skills/briefing`）が、やること（`task_board.py` の JSON）とニュース（`news_freshness.py` の JSON の `ok`・`kept`）を、名札とキーを確かめて組むようにした。メールはこれまでどおり `mail-check`。約束と書き方は変えていない
- 既存ユーザーへの影響: 自動で移行（設定ファイルの「テーマ別フォルダの構成」の表に「キー」の列を足すだけ。控えあり）

## 0.24.0

- 中を1つの仕事ずつに分けた（呼び方・出力・形式は変えない。いまの入口はそのまま使える）
  - `agent_workflow.py` の3つの仕事を分けた: 記憶の検索は `memory_quality.py search`、記録の一括保存（finish）は `work_records.py`、作業の区切り（checkpoint・resume）は `work_checkpoint.py`。`agent_workflow.py` は、同じ呼び方と同じ名前を保つ薄い互換の入口に（`docs/compat.md`）
  - `ai_usage.py` を、数える `ai_usage_count.py`（素のデータ・`--json`）と、描く `ai_usage_chart.py` に分けた。`ai_usage.py` は2つをつなぐ入口で、同じ出力・同じ名前
  - `chat_memory.py` を、置き場の土台 `chat_queue.py`・記録と走査 `chat_events.py`・点検 `chat_review.py`・週の点検 `chat_weekly.py` に分けた。`chat_memory.py` は、フック（`hooks/codex.json`）から呼ぶ入口として、同じサブコマンドと動き
- 学習の手順書（`study-input`・`study-practice`）を、手順書の中で完結させた。リポジトリ直下の `references/` を、使う手順書の `references/` へ移した（内容は変えない）
- `agent-core` を薄くした。どの会話でも守る役割・口調・安全の約束だけを残し、機能ごとの詳しい手順は、それぞれの手順書（`briefing`・`work-organize`・`skill-template`・`ai-usage`）へ移した。セッション開始で文脈に入る約束は、いままでと同じ
- 分けた境界の試験（それぞれ単独で読み込める・互換の入口への循環が無い・出力が同じ）を足した
- 既存ユーザーへの影響: なし

## 0.23.1

- 新しく作った記憶フォルダで、案件の想起・確認事項が「業務フォルダ（profile/）」と取り違えて止まる不具合を直した（設定の表の「仕事の進め方・好み・関わる人」の行より、「仕事・案件」の行を業務フォルダとして選ぶ）
- README の版の表記を 0.23.1 にそろえた
- 既存ユーザーへの影響: なし

## 0.23.0

- one-memory 0.17.0 を写した: 記憶フォルダの形式に版を付けた（形式 1 ＝ 今の形。`.agent/format.json`）。新しい形式の記憶フォルダには書かず、読むだけにする
- 移行の道具 `scripts/migrate.py` を追加（控えを取ってから適用。何度実行しても同じ。セッション開始でも自動で行う）。doctor に形式の点検を追加
- このプラグインだけの書き込みの道具（タスク一覧・案件の確認事項・原本カード・学習記録・作業の保存・チャットの点検待ち・AI 利用の報告）も、新しい形式の記憶フォルダには書かず、案内して止まるようにした
- 古い版（0.16.1・0.20.1・0.22.0）で作った記憶フォルダの見本（`tests/fixtures/vaults/`）と、そこからの更新の試験（`tests/test_upgrade.py`）を追加
- 変更履歴（このファイル）と、このプラグインだけの互換の一覧（`docs/compat.md`）を追加
- 既存ユーザーへの影響: 自動で移行（記憶フォルダに .agent/format.json を足すだけ。控えあり）

## 0.22.0

- 案件の手順を、Claude Code・Cursor・Antigravity・手動の読み込みでも渡すようにした
- 既存ユーザーへの影響: なし

## 0.21.0

- 版・自己改善の頻度（月・水・金）・Codex の新機能（Stop・Interrupt フック、`work_memory_boot.py`）・案件の記憶検索などを文書に揃えた
- 既存ユーザーへの影響: なし

## 0.20.1

- one-memory 0.16.1 を写した: 監査の指摘を直した（Cursor のフックの場所、boot.md を自分のフォルダに限る、記憶の文をデータの区切りで囲む ほか）
- 既存ユーザーへの影響: なし

## 0.20.0

- one-memory 0.16.0 を写した: md 以外の原本（PDF・画像など）の横に、要約カードを夜の整理が作る
- 既存ユーザーへの影響: なし

## 0.19.0

- one-memory 0.15.0 を写した: 関係の地図（`graph.json`・`map.md`）と、依頼ごとの先回りの関連1行
- 既存ユーザーへの影響: なし

## 0.18.1

- one-memory 0.14.1 を写した: 監査の指摘（インストーラの `-I`、除外語の全文照合、禁止語の伏せ字、boot.md のデータ囲み）
- 既存ユーザーへの影響: なし

## 0.18.0

- one-memory 0.14.0 を写した: テーマ別のファイルの冒頭に、種類と関係を書く小さな枠（任意）を持てるようにした
- 既存ユーザーへの影響: なし
