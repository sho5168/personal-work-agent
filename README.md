# Personal Work Agent

モデルを「自分専用」に育てるためのエージェント・ハーネス（プラグイン）の開発リポジトリ。

## すぐ使い始める（3分）

使うほど、あなた専用になる仕事のエージェント。難しい操作は要らない。端末（黒い画面）も要らない。Claude Code（デスクトップアプリでも CLI でも）を開いて、話すだけで始められる。

**手に入るもの**：あなたの好み・決めたこと・仕事の進め方を、フォルダ（保管庫）のメモとして覚えてくれるエージェント。会話するほど、そのメモが育つ。メモは自分のファイルなので、あとでモデルやサービスを変えても残る。

### 3ステップ

1. Claude Code に、次の2行を1行ずつ入力する

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Claude Code を開き直す（新しいセッションにする）
3. 「**はじめる**」と話しかける（`/personal-work-agent:start` でも同じ）

最初の会話で、エージェントがやさしい言葉で次のことをする。あなたが答えるだけでよい。

- 記憶を置くフォルダの場所を、おすすめつきで聞く。よければ「OK」と答える
- フォルダと最初のファイルを、エージェントが作る
- 仕事について5問ほど聞く（職種・よく使うツール・毎週の定例・呼び名と口調・覚えておいてほしいこと）。答えたくないものは「あとで」でよい
- 聞いた答えを、設定・目標・仕事のメモに書く
- 最後に「覚えて: 〜」で、記憶が働くのをその場で確かめる

非公開の間は、このリポジトリを読める GitHub アカウントでの認証が必要。

### 端末から入れる（上級者向け）

端末に1行貼ると、プラグインの追加・初回設定・点検までまとめて行う。保管庫の場所を対話で決められる。

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- 前提は Claude Code（`claude` コマンド）と Python 3.9 以上。無ければ、案内を出して止まる。管理者権限（sudo）は使わない
- クローン済みなら `bash install.sh --local`（Windows は `.\install.ps1 -Local`）で、そのクローンから入れる
- 対話なしで入れるときは `--yes`（おすすめの場所を使う）や `--vault <パス>`（Windows は `-Yes`・`-Vault`）。コネクタ経由の保管庫は `--connector "<場所の説明>"`
- クラウドの使い捨て環境やチームでの自動導入は [docs/cloud.md](docs/cloud.md)

### 点検（doctor）

入れたあと、うまく動かないときは、これを実行する。Python・`claude`・プラグイン・設定・保管庫・最初のファイル・フックを調べて、✓/✗ と直し方を出す。`--json` で機械向けの結果も出せる。

```
python3 -X utf8 scripts/doctor.py
```

プラグインを入れたあとの場所（`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<版>/scripts/doctor.py`）にもある。`install.sh` と `install.ps1` は、最後に自動で実行する。

### やめるとき

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

保管庫（記憶のフォルダ）と設定ファイル（`~/.work-agent/config.json`）は消えない。

## 考え方

- 下のモデル（GPT・Claude・Gemini など）はコモディティで、交換可能
- 差がつくのはハーネス側：記憶の持ち方、手順（スキル）、判断基準、道具への接続、検証のループ
- 個人化の蓄積（記憶・手順・判断基準）は**ユーザー側のファイル**に置く。サービスやモデルを乗り換えても、育った「型」は残る
- プラグイン自体がハーネスになる：使い込むほどその人に合っていく

## 構成（現時点）

- `SPEC.md` — 設計（層・部品・データ配置・運用の流れ・ロードマップ）
- `.claude-plugin/plugin.json`・`marketplace.json` — Claude Code のプラグイン定義（正）。直下の `skills/` が自動で読み込まれる
- `gemini-extension.json`・`GEMINI.md` — Gemini CLI 用の定義と文脈ファイル（名前・版は上と同じ）
- `.codex-plugin/plugin.json` — Codex 用の定義（名前・説明・版は上と同じ。hooks は `hooks/codex-hooks.json`）。Claude Code 用の `.claude-plugin/plugin.json` には hooks を書かない（`hooks/hooks.json` が自動で読み込まれ、二重に書くとエラーになる）
- `skills/` — 手順書（1つのプラグインに統合済み）
  - 記憶（作法が正は `memory-conventions`）
    - `memory-conventions` — 記憶の読み書きの作法（設定ファイル、正本の決め方、読む順、書く先と形式、出どころと確かさ）。どの環境でも正
    - `memory-index` — 記憶全体の目次（index）の作り方と保ち方
    - `dreaming` — 夜間の記憶整理。クラウドドライブのコネクタで保管庫を読み書きする環境の実行手順
    - `memory-record`・`memory-recall`・`memory-consolidate` — 保管庫がローカルのフォルダで `scripts/` を実行できる環境の実装（保存・検索・差分整理）。作法は `memory-conventions` に従う。どちらを使うかは各手順書の冒頭に書いてある
  - `setup` — 初回設定（初期インタビュー）。保管庫の場所を利用者が選び（おすすめを出す）、最初の構成を作り、好み・権限・目標を聞いて設定ファイルに書く
  - `agent-core` — エージェントの役割と約束の土台（口調・予定・メール・取り消せない操作・外部の本文の扱い・分野モジュールの呼び出し・入口の交換可能性）
  - `morning-briefing` — 朝のまとめの骨組み
  - `date`・`training`・`work` — 分野別の手順（お店探し・運動の記録・仕事の記録）。固有の名前や場所は設定ファイルで決める
  - 業務フォロー（チャット・メール・予定の接続先は設定で選ぶ。Slack・Outlook は例の1つで、Google Chat・Gmail・Google カレンダーなども選べる）：`work-watch`・`work-weekly-report`・`work-reply-draft`・`work-organize`・`work-improvement`・`work-browser`
  - 資格学習：`study-input`・`study-practice`
  - スキル開発：`skill-architecture`・`skill-harness`・`skill-test`、雛形 `skill-template`
  - その他：`file-organization-guide`・`output-format`・`visualize`
- `scripts/` — 初回設定（`setup.py`）・セッション開始の読み込み（`memory_boot.py`）・日記の拾い直し（`diary_backfill.py`）・保存・検索・整合確認・週報・活動レポート・タスク画面などの Python。保管庫の場所・フォルダ名・活動の分類は `scripts/work_config.py` が設定から読む
- `references/` — 手順書から参照する細則（記憶の整理・学習・活動レポートなど）
- `commands/start.md` — スラッシュコマンド `/personal-work-agent:start`（初回設定を始める）
- `install.sh`・`install.ps1` — 端末から入れる1行インストーラ（プラグインの追加・初回設定・点検）。`scripts/doctor.py` は点検
- `hooks/` — フックの定義。Claude Code 用は `hooks.json`（プラグインを入れると自動で読み込まれる。SessionStart と Stop）、Codex 用は `codex-hooks.json`
- `examples/` — スクリプト用の設定の雛形（`config.example.json`）、評価用ケース、育った保管庫の見本（[sample-vault/](examples/sample-vault/README.md)。架空の人物の5日分）
- `templates/` — 記憶ファイルの雛形（目次・決定ログ・確認メモ・日記・目標・設定、フォルダごとの `README.md`）。設定の雛形 `settings.md` は、記憶・分野別の設定と業務フォロー・スクリプトの設定を1本にまとめてある
- `docs/` — 業務フォロー・資格学習の使い方（`work-follow.md`）、夜間・朝の定期実行の起こし方（`scheduling.md`）、クラウド・チームでの自動導入（`cloud.md`）、全体構成図（`architecture.html`）、取り込みメモ（`import-notes.md`）

## 記憶が育つ仕組み

保管庫は、Markdown のファイルを入れただけの普通のフォルダ。特別なアプリは要らず、どのテキストエディターでも、Google Drive などの同期フォルダからでも開ける。リンクは標準の相対リンク `[名前](パス.md)` で書く。

会話が保管庫の記憶になる流れ（記憶のエンジン）は、4つの段でできている。使い込むほど、保管庫が利用者に合っていく。

1. **読む**：セッションを始めると、保管庫の場所・設定ファイルの要点・目次・決定ログの新しい行・確認メモの未解決・書く規則が、自動で入る（`scripts/memory_boot.py`。Claude Code・Codex）。Gemini CLI は、`GEMINI.md` に従って会話の最初に自分で読む。保管庫がコネクタ経由のときは、コネクタで読む規則が入る
2. **書く**：会話中に、決まったこと・好み・「覚えて」は `decisions.md` の先頭へ、本人のことは `profile/` へ、ターンの終わりに `diary/` の日記の「ログ」節へ、その場で書く
3. **拾い直す**：書き忘れた会話を、夜間と朝に、ローカルの会話ログから探して日記に補う（`scripts/diary_backfill.py`。ログ節に行が無い会話を一覧にし、要約はエージェントが書く。会話の全文は保存しない）
4. **育てる**：夜間の整理（`dreaming`）が、日記のログから学びを `profile/` などへ移し、重複・肥大・矛盾を点検して、目次を作り直す

夜間・朝の起こし方（launchd・cron・タスク スケジューラ・アプリの定期実行）は `docs/scheduling.md`。記憶の読み書きの作法は `skills/memory-conventions`。止めたいときは、環境変数 `WORK_AGENT_MEMORY_BOOT=0`（セッション開始の自動の読み込みだけ止まる）。

## 保管庫の中身

初回設定が作る既定の配置。名前は、保管庫の設定ファイル（`設定.md`）の「起点ファイルの実名」「テーマ別フォルダの構成」で変えられる（既にある保管庫は、その実名に従う）。

| パス | 何が入っているか |
|---|---|
| `設定.md`（または `settings.md`） | その人の違い：呼び名・口調・権限・接続先・朝のまとめ。手順書が最初に読む |
| `index.md` | 保管庫の目次。会話の最初に読み、必要なファイルだけ開く |
| `decisions.md`（と月別の `decisions/`） | 決めたこと・好み・「覚えて」の1行。新しい順。古い行は夜間の整理で月別へ移る |
| `review-notes.md` | 夜間の整理が見つけた矛盾・確認・提案。未解決を朝に聞く |
| `GOAL.md` | 目標の一覧（数字・期限の正本） |
| `tasks.md` | 利用者のタスク（エージェントは勝手に書き換えない） |
| `diary/` | 日ごとの記録（要約と「ログ」節）。学びの元になる |
| `profile/` | 本人のこと（好み・価値観・習慣・体調・人） |
| `work/` | 仕事の学び・案件・会議（活動報告・資格の学習記録もここ） |
| `research/` | 調べもの |
| `private/` | センシティブなこと（ほかと分けて置く） |
| `archive/` | 終わった・凍結したもの（消さない） |
| `.agent/` | 道具が作る裏方のファイル（バックアップ・整理の状態・予定ファイルなど）。隠しフォルダで、利用者は触らなくてよい。使うときに作られる |

各フォルダには `README.md` があり、「パス｜何のファイルか」の表で中身を案内する。育った後の姿は [examples/sample-vault/](examples/sample-vault/README.md)（架空の人物の5日分）で見られる。

## 使い始め（Claude Code）

流れは「入れる → 初回設定を行う（保管庫の場所を選ぶ）」。

入れ方は、上の「すぐ使い始める」（プラグインとして入れる。おすすめ）か、次の方法B の**どちらか一方**にする（両方入れると同じ手順書が二重になる）。Claude アプリでは、自作プラグインとして同じリポジトリを追加できる。

### 方法B：シンボリックリンクで入れる（プラグインを使わない場合）

リポジトリをクローンし、`skills/` の各フォルダを `~/.claude/skills/` にリンクする。

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

### 初回設定（保管庫の場所を選ぶ）

入れたあと、最初に1回だけ行う。保管庫（記憶と設定を置くフォルダ）の場所は、利用者が決める。決まっていないうちは、保管庫を使うスクリプトが初回設定を案内して止まる。

```
python -X utf8 scripts/setup.py
```

- 保管庫の場所の候補が出る。**おすすめは、同期フォルダの中の `PersonalAgent/`**。見つかった順に Google Drive（デスクトップ版）・iCloud Drive・OneDrive・Dropbox で、どれも無ければ `~/Documents/PersonalAgent`（`Documents` が無ければ `~/PersonalAgent`）。Enter でおすすめを選べる。番号か、好きなフォルダのパスを入力してもよい
- おすすめの理由：同期フォルダなら、スマホや別のPC、クラウドのコネクタからも同じ記憶が使える
- フォルダが無ければ、確認してから作る
- `~/.work-agent/config.json`（環境変数 `WORK_AGENT_CONFIG` で場所を変えられる）を、`examples/config.example.json` をもとに作る。既存の設定は、確認なしに書き換えない
- 保管庫に、最初の構成を作る。無いものだけ作り、既存のファイルは上書きしない
  - 直下：`設定.md`（`設定.md` が既にあれば `settings.md` は作らない）・`index.md`・`decisions.md`・`review-notes.md`・`GOAL.md`
  - フォルダ（それぞれに `README.md`。「パス｜何のファイルか」の表と、何を置くかの一文つき）：`diary/`（今日の日記つき）・`profile/`（本人のこと）・`work/`（仕事）・`research/`（調べもの）・`private/`（センシティブなこと）・`archive/`（終わったもの）
  - 雛形は `templates/`（フォルダの `README.md` は `templates/folders/<名前>/`）
- 対話なしで行うときは `python -X utf8 scripts/setup.py --vault <パス> --host claude-code --yes`。`--vault` を付けずに `--yes` だけなら、おすすめの場所を使う

そのあと、エージェントに「初期設定をして」と話しかけると、`setup` 手順書が呼び名・口調、予定とメールの権限、朝のまとめ、使う分野、目標を聞いて、設定ファイルと `GOAL.md`・`decisions.md` に書く。

### 保管庫がクラウドドライブにあるとき

フォルダを直接開けず、コネクタだけで読み書きする環境では、`setup.py` で保管庫のフォルダは作らない。`setup` 手順書が、保管庫の場所を利用者に選んでもらい（おすすめは、ドライブの一番上の `PersonalAgent/` フォルダ）、コネクタ経由で上の構成を作る。場所は `python -X utf8 scripts/setup.py --connector "Google Drive の PersonalAgent/" --yes` で設定に書いておける（`vault_access` と `vault_hint`）。


1. claude.ai で、そのドライブのコネクタ（例：Google Drive）を追加する
2. claude.ai アカウントでログインした Claude Code から使う（`CLAUDE_CODE_OAUTH_TOKEN` を使う認証では、claude.ai のコネクタは読み込まれない）
3. `claude mcp list` で、コネクタが接続済みか確かめる
4. `claude -p` の無人実行（定期実行）では、`~/.claude/settings.json` の `permissions.allow` に、そのコネクタの道具を入れる。例は `mcp__claude_ai_Google_Drive__*` のような形。実際の名前は `claude mcp list` で確かめる

### 設定ファイルを置く

保管庫の直下の設定ファイル（`設定.md` または `settings.md`。初回設定で `templates/settings.md` から作られる）に、口調、予定とメールの権限、朝のまとめ、分野モジュールの一覧、分野別の欄、業務フォローの対象を自分の値で埋める。手順書はこのファイルを最初に読む。

スクリプト（`scripts/`）が使う保管庫の場所・フォルダ名・活動の分類・実行環境（`host`）・接続先（`services`）は、`~/.work-agent/config.json`（初回設定で作られる。雛形は `examples/config.example.json`）で直す（置き場は環境変数 `WORK_AGENT_CONFIG`、保管庫だけなら `WORK_AGENT_VAULT` でも指定できる）。保管庫の場所だけは既定値が無く、必ず決める。それ以外の書かない項目は既定値で動く。スクリプトが使うフォルダ名（仕事は `work/…`、タスクは `tasks.md`、バックアップ・一括保存・整理の状態などの裏方は隠しフォルダ `.agent/…`）は、この設定の `paths` の既定値で、保管庫に合わせて変えられる（旧い配置の `業務/…`・`添付/…` が既にあって新しい配置がまだ無いときは、旧いほうを使う）。接続先（`services`）は既定で未設定。目次・決定ログ・日記などの核になるファイルは、手順書（コネクタ経由）とスクリプト（ローカル）で共通。活動レポートの画像に使う日本語フォントは、環境変数 `WORK_AGENT_FONT` か設定の `font` で指定できる（指定が無ければ、Windows の游ゴシック・macOS のヒラギノ・Linux の Noto Sans CJK／IPA ゴシックなどを順に探す）。

### 実行環境（host）

会話の記録・経過時間・導入済みプラグインの場所・予定の取得は、実行環境ごとに違う。設定の `host`（環境変数 `WORK_AGENT_HOST` でも指定できる）で切り替える。

| host | 会話の記録の読み取り元 | 導入済みプラグインの場所 | 予定の取得 |
|---|---|---|---|
| `claude-code`（既定） | `~/.claude/projects/<プロジェクト>/*.jsonl`（`CLAUDE_CONFIG_DIR` があればその下） | `~/.claude/plugins/` 配下（見つからなければ設定の `plugin_install_dir`） | 手順書（エージェント）が予定の接続先から読み、JSON ファイル（設定 `paths.calendar_events`）に置く。スクリプトは外部サービスを呼ばない |
| `codex` | Codex のローカル履歴（`CODEX_HOME`、既定 `~/.codex`） | Codex の導入キャッシュ | 予定の接続先が outlook のときは Codex の既存の Outlook 接続を呼ぶ |

Codex で使ってきた人は、設定で `"host": "codex"` にすれば従来どおり動く。

#### Claude Code の hooks（`hooks/hooks.json`）

- `SessionStart`: 毎回のセッション開始で、保管庫の要点（設定ファイル・目次・決定ログの新しい行・確認メモの未解決・日記の有無）と記憶を書く規則、出力形式の規則（`output-format`）を、1つにまとめて入れる（`scripts/memory_boot.py`）。保管庫が決まっていなければ初回設定の提案を1行、コネクタ経由の設定なら読む・書く規則を入れる。出力は約6000文字まで。環境変数 `WORK_AGENT_MEMORY_BOOT=0` で記憶の部分だけ止められる（出力形式の規則は入る）
- `Stop`: 応答回を会話の差分点検用に記録する（`chat_memory.py hook`）。記録するのは ID と時刻だけで、会話本文は保存しない。`~/.claude/work-followup-memory.json`（`CLAUDE_CONFIG_DIR` があればその下。`vault`・`projects`・`exclude_chats` を持つ。`skills/work-improvement/references/daily.md`）が無ければ何もしない。Claude Code には Interrupt のフックが無いので、中断した応答回は日次の `chat_memory.py scan` が会話ログから拾う
- どちらも `timeout` を付け、スクリプト側で例外を握って常に正常終了するので、失敗しても会話は止まらない
- コマンドは `python3`、無ければ `python` を使う書き方（`python3 ... || python ... || true`）。Windows では Claude Code が hooks を Git for Windows の bash で実行する前提で、`-X utf8` で日本語の入出力に合わせている。Microsoft Store の `python3` の代替（実体のない起動用の別名）が先に見つかる環境では、`python` に切り替わる。それでも動かないときは、`hooks/hooks.json` のコマンドを使う Python の絶対パスに書き換える。

経過時間の指標名と日次ノートの名前は host ごとに別（記録は混ぜない）。実装は `scripts/work_host.py`。Claude Code の会話ログの形式は公開仕様ではないため、読めない形に当たったときは理由つきで止まる。

業務フォロー・資格学習の使い方と定期実行の依頼文は `docs/work-follow.md`。Windows でスクリプトを起動するときは、日本語の入出力に合わせて `python -X utf8` を使う。

## Gemini CLI で使う

Gemini CLI の拡張機能としても使える。リポジトリ直下の `gemini-extension.json` と `GEMINI.md`（文脈ファイル）が定義で、手順書（`skills/<名前>/SKILL.md`）は、話題が合うときに Gemini がファイルを読む道具で読んで従う。

```
gemini extensions install https://github.com/sho5168/personal-work-agent
```

クローン済みなら、リンクして使える。

```
gemini extensions link <クローンしたフォルダのパス>
```

入れたあとは、保管庫の場所を選ぶ初回設定（`python -X utf8 scripts/setup.py`）を行う。`scripts/` はモデルに依存しない（標準ライブラリだけ）ので、そのまま動く。ただし、hooks（`hooks/`）と会話ログの読み取り（`chat_memory.py`・`activity_time.py` など。`host` は `claude-code` か `codex`）は Claude Code と Codex 用で、Gemini CLI では使えない。

## ライセンス

MIT ライセンス（`LICENSE`）。

## 出自

運用中の個人エージェント基盤から、特定用途（投資分析）に依存しない部分だけを切り出して汎用化したもの。元の個人データや、個人の手順の詳細は含まない。

## 状態

バージョン 0.3.2。非公開（private）のリポジトリで、いずれ公開予定。

**動くもの**（自動テストで確かめている。テストは Linux の Python 3.9・3.13 と Windows の Python 3.13 で動く）

- 初回設定（`setup.py`・「はじめる」）：保管庫の場所選び、最初のファイルの作成、既存の保管庫の実名への追従、接続先（`--chat`・`--mail`・`--calendar`）の設定
- 点検（`doctor.py`）と1行インストーラ（`install.sh`）：構文・選択肢・出力を自動テストで確認
- 記憶のエンジン：セッション開始で読む（`memory_boot.py`）、日記の拾い直し（`diary_backfill.py`）、保存・検索・整合確認・夜間の整理の状態管理
- 業務フォロー・週報・資格学習の記録、タスク画面、活動時間の集計（接続先は設定で選ぶ。既定は未設定）
- 見本の保管庫 [examples/sample-vault/](examples/sample-vault/README.md)（点検・記憶の読み込みの自動テストの対象）
- 保管庫の置き場の既定（`work/`・`tasks.md`・`.agent/`）と、旧い配置（`業務/`・`添付/`）の保管庫の引き続きの利用

**まだ実機で確かめていないもの**

- Windows のインストーラ（`install.ps1`）：構文と選択肢の点検まで。実際の Windows での通し実行は未確認
- Gemini CLI での実機動作：`GEMINI.md` に従って手順書を読む流れは、実際の Gemini CLI で未確認
- 定期実行（夜の整理・朝のまとめ）：`docs/scheduling.md` に launchd・cron・タスク スケジューラ・アプリの例を書いたが、実機での通し実行は未確認
- Claude Code の会話ログの読み取り：形式が公開仕様でないため、読めない形に当たったときは理由つきで止まる作りにしてある

**これから**：公開の準備（過去の履歴に残る固有情報の整理、自分以外の利用者での試用）。Google AI Challenge（Google Japan）の Work & Learning 部門への応募を予定（締切 2026-11-30）。業務フォロー・資格学習・スキル開発の手順書は、別の環境で運用していたプラグインから取り込み済み（`docs/import-notes.md`）。
