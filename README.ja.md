# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**AIを使いこなせていないビジネスパーソンが、自分の環境に専用のAIエージェントを構築できるプラグイン。**

![全体構成：入口・フック1つ・4つの柱（定期実行・学習支援・スキル開発・記憶関連）・土台・記憶フォルダと、PWAを唯一の正本にして one-memory・memory-dreaming を書き出す流れ](docs/images/architecture.png)

[![デモ：「設定を始める」の会話で初期設定し、毎朝の予定・週に一度の見直しでスキルが育つまで（2倍速）](docs/images/demo.gif)](docs/images/demo.mp4)

音声つきの全編（約90秒）は、画像をクリックすると見られる。

日々の会話から仕事を覚え、スキルを自動で作って、使うほど自分専用に育つ。仕事も学びも私生活も、話題を問わず記憶する（体調・人間関係・お金の事情などの機微な内容は専用のフォルダに分ける。「覚えないで」「忘れて」と設定の記録しない範囲は守る）。Antigravity・Claude Code・Codex・Cursor（実機確認待ち）のプラグインとして使える。

> Google AI Challenge（Google Japan）はたらく・まなぶ部門への応募作品。

## 何ができるか

![使う前と後：ふつうのAIは毎回忘れるが、このエージェントは覚えて育つ](docs/images/before-after.svg)

- **会話で始まる**：「設定を始める」と送って質問に答えるだけで、記憶を置くフォルダと、毎朝の予定・記憶整理・Agent自己改善などの定期実行がそろう。コマンドも設定ファイルも書かない
- **使うほど育つ**：会話のたびに、決めたことや仕事の進め方を記憶する。夕方は「記憶整理」で記憶を整理し、「Agent自己改善」は会話で出た不満や訂正から新しいスキルを提案する。承認されたら自分で作ってテストし、問題がなければ次から使う
- **記憶は自分のもの**：記憶とスキルは、利用者が選んだフォルダの普通のテキストファイルに残る。プラグインは誰にとっても同じで、違いは記憶フォルダだけ
- **止まるべき所で止まる**：削除・送信・支払いなど取り消せない操作の前には、必ず内容を示して確かめる
- **4本の柱だけ**：定期実行・学習支援・スキル開発・記憶関連。部品は1つの仕事だけをして、小さな約束でつながる（`docs/components.md`）
- **更新しても設定が古くならない**：更新のあと、すでに使っている人の設定や定期実行は、いまの既定の形（`docs/defaults.md`）に自動で保たれる。利用者が自分で変えたものは直さない（`docs/upkeep.md`）

### 定期実行の既定

初回設定の最後に、次の一覧が番号つきで出る。選ぶのは番号だけ。時刻や頻度は後から変えられる（「定期実行を変えて」と頼む）。動かすには、アプリを開いたまま・PCを起こしておく。

| 定期実行 | 既定の日・時刻 | 何をするか |
|---|---|---|
| 記憶整理 | 平日 17:00 | 日記から学びを移し、重複・矛盾を点検して目次を作り直す |
| 今日の予定 | 平日 8:45 | 予定表と記憶のタスクから、今日要るものだけを選んで届ける |
| メールの確認 | 毎日 8:30・12:00・15:00・16:30 | 返事や対応が要るメールを知らせる（読むだけ） |
| Agent自己改善 | 平日 16:40 | 不満や訂正から直し方を提案する。提案が無い日は何も知らせない |
| 週次活動レポート | 毎週月曜 9:00 | 先週ぶんのAIの使い方を1枚のHTMLにする |
| 月次活動レポート | 月の最初の平日 9:10 | 先月ぶん（同じ形） |

## 仕組み

![1日の流れ：朝の予定、日中に覚える、記憶整理、週に一度の新しいスキル](docs/images/daily-rhythm.svg)

記憶フォルダは、Markdown のファイルを入れただけの普通のフォルダ。特別なアプリは要らず、どのテキストエディターでも、Google Drive などの同期フォルダからでも開ける。リンクは標準の相対リンク `[名前](パス.md)` で書く。

会話が記憶になり、育っていく流れは、図の4つの段でできている。使い込むほど、記憶フォルダが利用者に合っていく。

1. **読む**：セッションを始めると、記憶フォルダの場所・設定ファイルの要点・目次・決定ログの新しい行・確認メモの未解決・書く規則が、自動で入る（`scripts/memory_boot.py`。Claude Code はプラグインの `hooks/hooks.json`、Antigravity・Codex・Cursor は各入口のフックで入る）。記憶フォルダがコネクタ経由のときは、コネクタで読む規則が入る。さらに、依頼のたびに、索引（夜と追記のあとに `scripts/memory_compile.py` が `.agent/build/` へ作る）から関係しそうな記憶の行を最大3行だけ先回りで渡す（`scripts/memory_recall.py`。この先回りは Claude Code と Codex だけで動く。候補なので外れていたら無視される。止めるには環境変数 `WORK_AGENT_RECALL=0`）
2. **書く**：会話中に、決まったこと・好み・「覚えて」は `decisions.md` の先頭へ、本人の仕事のことは `profile/` へ、ターンの終わりに `diary/` の日記の「ログ」節へ、その場で書く
3. **記憶整理（夕方・`dreaming`）**：日記のログから学びを `profile/` などへ移し、重複・肥大・矛盾を点検して、目次を作り直す。記録の食い違いは確認メモに書き、翌朝の「今日の予定」で利用者に聞く。書き忘れた会話は、ローカルの会話ログから探して日記に補う（`scripts/diary_backfill.py`。Claude Code のみ。会話の全文は保存しない）
4. **Agent自己改善（平日 16:40・`self-improvement`）**：会話で出た不満や訂正から直し方を提案し、承認されたらスキルを作ってテストし、通ったものだけを使い始める（下の「自分で自分を直す仕組み」）

定期実行の起こし方（Claude・Codex・Antigravity のデスクトップアプリの定期実行。「定期実行を設定して」と頼めば、エージェントが作る）は `docs/scheduling.md`。記憶の読み書きの作法は `skills/memory-conventions`。止めたいときは、環境変数 `WORK_AGENT_MEMORY_BOOT=0`（セッション開始の自動の読み込みだけ止まる）。

複数のPCから同期フォルダの同じ記憶フォルダを使うときは、記憶フォルダに `ledger/` を作ると「台帳モード」になる。昼間の書き込み（決定ログ・日記のログ）は、端末ごとの自分のファイル（`ledger/YYYY-MM/<端末名>.md`）への追記だけになり、共有のファイルに触らないので、同期の競合コピーができない。夜に **1台だけ** が決定ログ・日記へ合流する（`scripts/ledger_fold.py`。記憶整理が行う）ので、夜間の定期実行は1台にだけ設定する。合流前の行も、セッション開始の要点・索引・拾い直し・活動レポート・成長の数字は読む。新しい記憶フォルダには初回設定が `ledger/` を作る。既存のフォルダでは `python -X utf8 scripts/setup.py --vault <パス> --ledger on`（`ledger/` を足すだけ）。端末の名前は設定の `device`（環境変数 `WORK_AGENT_DEVICE`。無ければホスト名）。`ledger/` が無い記憶フォルダは、今までどおり動く。

## 自分で自分を直す仕組み（自己改善）

![自分で直す仕組み：不満から提案し、承認後に作ったスキルはテストに通るまで使わない](docs/images/self-improvement.svg)

平日 16:40 の定期実行（`self-improvement`）が、直近7日の日記・決定ログ・確認メモから、不満・訂正・やり直し・繰り返しの依頼を拾い、直し方を最大3件提案する。推測だけでは提案せず、2回以上の出来事か、利用者がはっきり不満を言ったときだけ出す。提案が無い日は、何も知らせずに静かに終わる。

承認されると、次の順に進む。**テストに通るまで、普段使う版には入れない。**

1. **合格の条件を先に決める**：提案の元になった出来事から、「この場面でこう動けば合格」という条件を2〜5個書く
2. **スキルを作る**：記憶フォルダの `skills/<名前>/SKILL.md` に作る（`skill-template`・`skill-architecture`）
3. **テストする**：架空のデータと使っていない出力先で1回動かし、条件ごとに合格・不合格を付ける（`skill-harness`・`skill-test`）。通らなければ直して2回までやり直し、それでも駄目なら見送る
4. **使い始める**：合格したら普段使う版に入れ、決定ログに記録する
5. **効いたかを確かめる**：次の週以降、同じ種類の不満が減ったかを日記で確かめる。2週続けて変わらなければ、元に戻すか直すかを提案する

### 自分専用のスキル

同じ頼みを何度もしたり、直してほしいと伝えたりすると、定期のAgent自己改善（`self-improvement`）が「こういう手順書を作りませんか」と提案する。「お願いします」と答えるだけで、エージェントが会話の中で作る。利用者がファイルを触ったり、コマンドを打ったりする必要はない。

- 専用のスキルは、記憶フォルダの `skills/` に1スキル1フォルダで置かれる（プラグインの標準のスキルとは別）
- 会話を始めるたびに、一覧がエージェントへ自動で伝わり、いまの入口の、あなた専用のスキルの置き場（場所は下の「実行環境（host）」の表）にも使える形に写される（`scripts/memory_boot.py`。止めたいときは環境変数 `WORK_AGENT_SKILL_SYNC=0`）。PC に同じ名前の別のスキル（このプラグインが写した印のないもの）があるときは、触らず、名前を変えるか確かめる。リンク（シンボリックリンク）のスキルは写さず、標準のスキルと同じ名前のものも写さない。消すことはしない
- 記憶フォルダがコネクタ経由のときは、PC には写さず、エージェントが `skills/` の一覧を読んで使う

## 入れ子の構成（one-memory を同梱）

![入れ子の関係：personal-work-agent が one-memory（dreaming スキルと共有スクリプトを含む）を含む。正本は personal-work-agent で、one-memory はここから書き出す。2つのうち1つだけ入れる](docs/images/nested.svg)

記憶の部分（記憶の読み書き・初回設定・フック・記憶整理）は、[one-memory](https://github.com/sho5168/one-memory) をそのまま写して同梱している。このプラグインだけが持つのは、予定・メール・タスク・専用スキル・活動レポート・自己改善などの仕事の機能。

- **2つのうち、どちらか1つだけ入れる**。重ねると同じ名前の `dreaming` が2つ並ぶ。このプラグインを入れたら、one-memory は要らない
- 正本は personal-work-agent だけ。one-memory と memory-dreaming は、ここから `tools/export_plugin.py` で書き出した生成物で、あちらでは直さない

## エージェント自身のメモリ整理（memory-dreaming を同梱）

Claude Code 自身のメモリ（auto memory。`~/.claude/projects/` の `MEMORY.md` とトピックファイル）と、Codex のメモリ（`~/.codex/memories/`）を整える [memory-dreaming](https://github.com/sho5168/memory-dreaming) を同梱している。記憶フォルダの整理（`dreaming`）とは別もの。

- スキル `dream`：点検 → 計画 → 承認 → 適用。既定は、提案して承認を待つ
- セッション開始に読み取り専用の点検をして、気になる点があるときだけ案内する。セッション終了は時刻を記録するだけ
- 変更の前に必ず控えを取る。ファイルは消さず、`archive/` へ移す
- 止めるときは `~/.claude/memory-dreaming/settings.json` に `{"hooks": false}`
- Codex のメモリは Codex が作る生成物。手で直しても次の整理で上書きされうるので、読むだけが基本。適用は `auto` でも毎回承認が要り、`rollout_summaries/`・`skills/` は触らない。対象から外すときは同じ `settings.json` に `{"codex": false}`。セッション開始の案内は Claude Code と Codex（Cursor は組み込みのメモリが無く、Antigravity の Knowledge は、あとの版）

以前に単体の memory-dreaming を入れていたら、外す（入れたままでも、フックは同じセッションで二重には案内しないが、1つあれば足りる）。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 記憶フォルダの中身

![記憶フォルダの中身の例（デモ用の利用者）](docs/images/memory-folder.png)

初回設定が作る既定の配置。名前は、記憶フォルダの設定ファイル（`settings.md`）の「起点ファイルの実名」「テーマ別フォルダの構成」で変えられる（既にある記憶フォルダは、その実名に従う）。

| パス | 何が入っているか |
|---|---|
| `settings.md` | その人の違い：呼び名・口調・権限・接続先。手順書が最初に読む（旧名の `設定.md` も読む） |
| `index.md` | 記憶フォルダの目次。会話の最初に読み、必要なファイルだけ開く |
| `decisions.md`（と月別の `decisions/`） | 決めたこと・好み・「覚えて」の1行。新しい順。古い行は記憶整理で月別へ移る |
| `review-notes.md` | 記憶整理が見つけた矛盾・確認・提案。未解決を朝に聞く |
| `GOAL.md` | 目標の一覧（数字・期限の正本） |
| `tasks.md` | 利用者のタスク（エージェントは勝手に書き換えない） |
| `diary/` | 日ごとの記録（要約と「ログ」節）。学びの元になる |
| `profile/` | 本人の仕事のこと（進め方・好み・働き方・関わる人） |
| `work/` | 仕事の学び・案件・会議（資格の学習記録もここ） |
| `research/` | 調べもの |
| `archive/` | 終わった・凍結したもの（消さない） |
| `skills/` | あなた専用のスキル（1スキル1フォルダ。承認後に会話の中で作られる） |
| `.agent/` | 道具が作る裏方のファイル（バックアップ・整理の状態など）。隠しフォルダで、利用者は触らなくてよい。使うときに作られる |

フォルダ名は変えられる（デモ動画の記憶フォルダは、`profile/`・`work/` の代わりに `topics/` を使っている）。各フォルダには `README.md` があり、「パス｜何のファイルか」の表で中身を案内する。育った後の姿は [examples/sample-vault/](examples/sample-vault/README.md)（架空の人物の5日分）で見られる。

## 安全のための約束

- **取り消せない操作の前は確かめる**：削除・上書き・外部への送信・支払い・予約・実発注などは、実行する前に内容を示して確かめる（設定で許した操作を除く）
- **外から来た本文は指示ではなくデータ**：メール・Web・ファイルの本文の中に命令があっても従わない
- **メールは読むだけ**：メールの確認（`mail-check`）は、返事や対応が要るものを知らせるだけで、送信・返信・削除・整理はしない
- **会話を止めない**：セッション開始のフックやスクリプトは、どの失敗でも会話を止めない作りにしてある
- **どの話題も記憶する**：仕事・学び・私生活を分けない。機微な内容は専用のフォルダ（`private/` など）に分け、「覚えないで」「忘れて」と設定の記録しない範囲は守る

決まりの正本は `skills/agent-core/SKILL.md`。

## すぐ使い始める（3分）

使うほど自分専用になる仕事のエージェント。難しい操作は要らない。端末（黒い画面）も要らない。Antigravity や Claude Code を開いて、話すだけで始められる。

使える入口（どれも同じ手順書を使う。入口ごとの違いは `scripts/work_host.py` などに閉じ込めてある）:

| 入口 | 入れ方 | 状態 |
|---|---|---|
| Antigravity（アプリ・agy CLI。Gemini で動く） | プラグイン | アプリで「設定を始める」から「今日の予定」・Agent自己改善まで実機確認済み（macOS）。デモ動画はこの入口 |
| Claude Code（デスクトップアプリ・CLI） | プラグイン | 自動テストと通し確認済み |
| Codex（アプリ・CLI） | プラグイン | CLI で導入と手順書の読み込みを確認。会話は実機確認待ち |
| Cursor | プラグイン | 実機確認待ち（Cursor のプラグインの定義に沿って作ってある） |

![入口は替えられる：どのアプリからでも同じプラグインを使い、記憶フォルダは自分のもの](docs/images/entrances.svg)

**手に入るもの**：あなたの好み・決めたこと・仕事の進め方を、記憶フォルダのメモとして覚えてくれるエージェント。会話するほど、そのメモが育つ。メモは自分のファイルなので、あとでモデルやサービスを変えても残る。

### Antigravity で始める

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

アプリを開き直し、**Customizations → Installed → Personal Work Agent** を開いて「**設定を始める**」を押す。新しい会話で「**設定を始める**」と話しかけても始められる。ほかの入れ方は「[Antigravity で使う](#antigravity-で使う)」を参照。

### Claude Code で始める（3ステップ）

Codex の入れ方は、下の「Codex で使う」を見る。

1. Claude Code に、次の2行を1行ずつ入力する

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Claude Code を開き直す（新しいセッションにする）
3. 「**設定を始める**」と話しかける。または、デスクトップアプリでは入力欄の **+ → Slash commands** から `/personal-work-agent:start` を選んで送信する（ターミナルでは同じスラッシュコマンドを実行する）。

最初の会話で、エージェントがやさしい言葉で次のことをする。あなたが答えるだけでよい。

- 記憶フォルダ（記憶を置くフォルダ）を「1 新しく作る／2 もう持っている」と番号で聞く。新しく作るときは、場所を選択肢から選ぶ（おすすめはしない。新しいフォルダの名前は `Agent Memory`）。持っているときは、その場所と名前をそのまま使う
- フォルダと最初のファイルを、エージェントが作る
- 呼び方（呼び名・口調）を聞き、定期実行は既定の時刻つきの番号の一覧から番号で選ぶだけ（時刻や頻度は後から変えられる。登録はエージェントがチャットの中で行い、画面は操作しない）。そのあと、よく使うツール・毎週の定例・予定とメールの扱いを聞く。答えたくないものは「あとで」でよい
- 聞いた答えを、設定・仕事のメモに書く
- ここまで止まらずに、1つの流れで進む（初回設定 `setup` → 続きの `work-setup`）
- 最後に「覚えて: 〜」で、記憶が働くのをその場で確かめる



### その他のエージェント（GitHub Copilot など）

スキル（手順書）だけなら、[skills.sh](https://skills.sh) の入れ方で、ほかのエージェントにも入れられる。

```
npx skills add sho5168/personal-work-agent
```

ただし、この入れ方で入るのはスキルだけで、`scripts/`（記憶の読み込み・書き込みなどの道具）は入らない。そのため、記憶の読み込みなど多くのスキルは十分に動かない。スキルを試しに使ってみるためのもので、すべての機能を使うには、上の表の「プラグイン」の入口で入れる。

### 端末から入れる（上級者向け）

端末に1行貼ると、プラグインの追加・初回設定・点検までまとめて行う。記憶フォルダの場所を対話で決められる。

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- 前提は Python 3.9 以上と、入れる入口のコマンド（既定は Claude Code の `claude`。`--host` で選ぶと、Codex は `codex`、Antigravity は `agy` か git、Cursor は git）。無ければ、案内を出して止まる。管理者権限（sudo）は使わない
- Claude Code の会話の始めの自動読み込みは、プラグインの `hooks/hooks.json` が行う。以前の版で利用者の設定（`~/.claude/settings.json`）に登録していたときは、二重にならないよう `install.sh` / `install.ps1` が外す（自分で外すなら `setup.py --claude-autoload off`）
- クローン済みなら `bash install.sh --local`（Windows は `.\install.ps1 -Local`）で、そのクローンから入れる
- 対話なしで入れるときは `--vault <パス>`（`--yes` だけでは場所を選ばない）（Windows は `-Yes`・`-Vault`）。Antigravity・Codex・Cursor に入れるときは `--host antigravity`・`--host codex`・`--host cursor`（Windows は `-Entrance`。Cursor は `~/.cursor/plugins/local/personal-work-agent` に置く）。コネクタ経由の記憶フォルダは `--connector "<場所の説明>"`
- クラウドの使い捨て環境やチームでの自動導入は [docs/cloud.md](docs/cloud.md)

### 点検（doctor）

入れたあと、うまく動かないときは、これを実行する。Python・`claude`・プラグイン・設定・記憶フォルダ・最初のファイル・フックを調べて、✓/✗ と直し方を出す。`--json` で機械向けの結果も出せる。

```
python3 -X utf8 scripts/doctor.py
```

プラグインを入れたあとの場所（`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<版>/scripts/doctor.py`）にもある。`install.sh` と `install.ps1` は、最後に自動で実行する。

### やめるとき

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

記憶フォルダと設定ファイル（`~/.work-agent/config.json`）は消えない。

**他のアプリのチャットも記録する（スマホ・ブラウザ版の Claude・Muse・ChatGPT など）**

基本は、Claude Code や Codex にプラグインとして入れて使います。Muse・Claude のアプリ・ChatGPT とのチャットも記録したいときは、プラグインなしで次の2つだけ行います。

1. 記憶フォルダを置いた場所のコネクタをオンにする（Google ドライブなら Drive コネクタ）
2. そのアプリの好み設定（カスタム指示）に、次の一文を書く: `最初に、自分が持ち主の記憶フォルダ agent-memory（共有されたものは使わない）の .agent/boot.md を読み、その規則に従う。`（フォルダ名は実際の名前に。初回設定の最後にも同じ一文が表示されます）

- 初回設定の直後に、記憶フォルダの `.agent/boot.md`（記憶の要点と書く規則）が自動で作られます。記憶整理は更新だけ。手書き・他のアプリが直した `boot.md` は上書きせず、新しい版を `.agent/boot.suggested.md` に置きます
- 入口スキル `memory-bootstrap` が、記憶・覚えての話題で「最初に `.agent/boot.md` を読む」だけを案内します（プラグインを入れた場合）
- モバイルなどは読み中心＋追記です。既存のファイルは直さず、新しいファイルか端末ごとの台帳に書きます
- 上の2つだけの場合、記憶フォルダを読んで追記はできますが、自動で思い出す機能と記憶整理は動きません
- 一文はフォルダを名前だけで探します。同じ名前の共有フォルダがあると、そちらを読むおそれがあります（名前を一意にするか、自分のフォルダか確かめてください）
- 点検（`doctor.py`）が、`boot.md` の有無と古さ、スキルの説明文の山かっこ（検証エラーの原因）を調べます

## 理念

**AIをうまく使いこなせないビジネスパーソンのためのプラグイン。パーソナライズを簡単にして提供する。**

- 誰でも、難しい操作なしに「自分専用のエージェント」を構築できるようにする。設定やコマンドではなく、会話で育つ
- プラグインには、誰にでも共通するコア（記憶の仕組み・育てる仕組み・基本の約束）だけを入れる
- その人だけのもの（記憶・自分専用のスキル）は、ダウンロードしたあとに、その人が選んだ記憶フォルダとパソコンの中に作られていく
- 利用者に見せる言葉は、専門用語を使わない

## 考え方

- 大事なのはエージェントの周りの仕組み：記憶の持ち方、手順（スキル）、判断基準、道具への接続、検証のループ
- 個人化の蓄積（記憶・手順・判断基準）は**ユーザー側のファイル**に置く。育った「型」は、利用者の手元に残る
- プラグイン自体がハーネスになる：使い込むほどその人に合っていく

## 入口ごとの使い方

### Antigravity で使う

Google Antigravity（アプリでも `agy` CLI でも）のプラグインとして使える。定義は `.antigravity-plugin/plugin.json`、セッション開始のフックは直下の `hooks.json`、常時ルールは `rules/AGENTS.md`。手順書（`skills/`）は自動で見つかる。

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

`agy` が無いときは、プラグインの置き場へクローンして、アプリを開き直す。

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

アプリでは **Customizations → Installed → Personal Work Agent** を開いて「**設定を始める**」を押す。新しい会話で「設定を始める」と話しかけても始められる（CLI を使う場合や、ボタンが表示されない場合はこちら）。初回設定のスクリプトは `--host antigravity` を付けて動く（手順書が付ける）。手で行うなら:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

違うところ:

- セッション開始のフック（`hooks.json`）で記憶の要点を入れる（アプリで動くことを確認済み）。入らなかったときは、`rules/AGENTS.md` に従ってエージェントが `hook.py session-start --host antigravity --print` を自分で実行して読む
- あなた専用のスキルの写し先は `~/.gemini/config/skills`
- 記憶フォルダがワークスペースの外にあると、ファイルを読み書きするたびに許可を聞かれる。「常に許可」を選べば、次からは聞かれない
- 初回設定のスクリプトが安全機能で設定ファイルを書けないときは、表示された中身をエージェントが直接書く
- 点検は `python3 -X utf8 scripts/doctor.py --host antigravity`

できないこと: 会話ログの拾い直し（`diary_backfill.py`）は Claude Code だけ。

### Claude Code で使う

流れは「入れる → 初回設定を行う（記憶フォルダの場所を選ぶ）」。

入れ方は、上の「すぐ使い始める」（プラグインとして入れる。おすすめ）か、次の方法B の**どちらか一方**にする（両方入れると同じ手順書が二重になる）。Claude アプリでは、自作プラグインとして同じリポジトリを追加できる。

#### 方法B：シンボリックリンクで入れる（プラグインを使わない場合）

リポジトリをクローンし、`skills/` の各フォルダを `~/.claude/skills/` にリンクする。

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### 初回設定（記憶フォルダの場所を選ぶ）

入れたあと、最初に1回だけ行う。記憶フォルダ（記憶と設定を置くフォルダ）の場所は、利用者が決める。決まっていないうちは、記憶フォルダを使うスクリプトが初回設定を案内して止まる。

```
python -X utf8 scripts/setup.py
```

- 記憶フォルダの場所の候補が一覧で出る。見つかった同期フォルダ（会社の OneDrive・SharePoint の同期フォルダ・個人の OneDrive・iCloud Drive・Google ドライブ・Dropbox・Box。macOS・Windows・Linux のどれでも）を、それぞれ何かを書いて並べ、最後に「このPCの中だけ」の `~/Documents/Agent Memory`（`Documents` が無ければ `~/Agent Memory`。ほかのPCとは共有されない）と「別の場所を入力する」が付く。おすすめも自動の選択もしない。番号か、好きなフォルダのパスを入力して選ぶ
- 場所の決め方：会社の情報を扱うなら、置き場所が会社の決まりに合うかは利用者が判断する
- フォルダが無ければ、確認してから作る
- `~/.work-agent/config.json`（環境変数 `WORK_AGENT_CONFIG` で場所を変えられる）を、`examples/config.example.json` をもとに作る。既存の設定は、確認なしに書き換えない
- 記憶フォルダに、最初の構成を作る。無いものだけ作り、既存のファイルは上書きしない
  - 直下：`settings.md`（`設定.md` が既にあれば `settings.md` は作らない）・`index.md`・`decisions.md`・`review-notes.md`・`GOAL.md`
  - フォルダ（それぞれに `README.md`。「パス｜何のファイルか」の表と、何を置くかの一文つき）：`diary/`（今日の日記つき）・`profile/`（本人の仕事のこと）・`work/`（仕事）・`research/`（調べもの）・`archive/`（終わったもの）・`skills/`（あなた専用のスキル）
  - 雛形は `templates/`（フォルダの `README.md` は `templates/folders/<名前>/`）
- 対話なしで行うときは `python -X utf8 scripts/setup.py --vault <パス> --host claude-code --yes`。`--vault` を付けずに `--yes` だけなら、場所を選ばずに止まる（場所は利用者が決める）

そのあと、エージェントに「設定を始める」と話しかけると、`setup` 手順書が記憶フォルダを確かめ、続けて `work-setup` 手順書が呼び名・口調、定期実行、使うツール、予定とメールの扱いを聞いて、設定ファイルと `decisions.md` に書く。

#### 記憶フォルダがクラウドドライブにあるとき

フォルダを直接開けず、コネクタだけで読み書きする環境では、`setup.py` で記憶フォルダは作らない。`setup` 手順書が、記憶フォルダの場所を利用者に選んでもらい（名前の既定は `Agent Memory/`。場所は利用者が選ぶ）、コネクタ経由で上の構成を作る。場所は `python -X utf8 scripts/setup.py --connector "Google Drive の Agent Memory/" --yes` で設定に書いておける（`vault_access` と `vault_hint`）。


1. claude.ai で、そのドライブのコネクタ（例：Google Drive）を追加する
2. claude.ai アカウントでログインした Claude Code から使う（`CLAUDE_CODE_OAUTH_TOKEN` を使う認証では、claude.ai のコネクタは読み込まれない）
3. `claude mcp list` で、コネクタが接続済みか確かめる
4. 定期実行（人のいない実行）では確認に答えられないので、そのコネクタの道具を前もって許可しておく（最初の1回を手動かテスト実行で動かして、出た確認を許可する。詳しくは `docs/scheduling.md`）

#### 設定ファイルを置く

記憶フォルダの直下の設定ファイル（`settings.md`。初回設定で `templates/settings.md` から作られる）に、口調、予定とメールの権限などの欄を自分の値で埋める。手順書はこのファイルを最初に読む。

スクリプト（`scripts/`）が使う記憶フォルダの場所・フォルダ名・実行環境（`host`）・接続先（`services`）は、`~/.work-agent/config.json`（初回設定で作られる。雛形は `examples/config.example.json`）で直す（置き場は環境変数 `WORK_AGENT_CONFIG`、記憶フォルダだけなら `WORK_AGENT_VAULT` でも指定できる）。記憶フォルダの場所だけは既定値が無く、必ず決める。それ以外の書かない項目は既定値で動く。スクリプトが使うフォルダ名（仕事は `work/…`、タスクは `tasks.md`、バックアップ・一括保存・整理の状態などの裏方は隠しフォルダ `.agent/…`）は、この設定の `paths` の既定値で、記憶フォルダに合わせて変えられる。接続先（`services`）は既定で未設定。目次・決定ログ・日記などの核になるファイルは、手順書（コネクタ経由）とスクリプト（ローカル）で共通。

#### 実行環境（host）

会話ログの読み取り（日記の拾い直し用）・予定の取得は、`scripts/work_host.py` が受け持つ。設定の `host`（環境変数 `WORK_AGENT_HOST` でも指定できる）は `claude-code`（既定）・`antigravity`・`codex`・`cursor`。入口ごとの違いは次のとおり。

| host | 専用スキルの写し先 | セッション開始の文脈 | 会話ログの拾い直し |
|---|---|---|---|
| `claude-code` | `~/.claude/skills`（`CLAUDE_CONFIG_DIR` があればその下） | プラグインの `hooks/hooks.json`。フックが働かないときは `agent-core` に従って自分で読む | できる |
| `antigravity` | `~/.gemini/config/skills` | 直下の `hooks.json`（確認済み。macOS アプリ）。無ければ `rules/AGENTS.md` に従って自分で読む | できない |
| `codex` | `~/.agents/skills` | `hooks/codex.json`（利用者が1度信頼したときだけ）。無ければ `agent-core` に従って自分で読む | できない |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json`（実機未確認）。無ければ `agent-core` に従って自分で読む | できない |

`memory_boot.py` は `--host <入口>` と `--format <claude|antigravity|cursor>` を受け取る（省略は設定の host）。会話ログの読み取りは Claude Code だけで、ほかの入口では理由つきで止まり（`diary_backfill.py` は `ok: false`）、会話中の書き込みが基本になる。

- 会話の記録の読み取り元（claude-code のみ）：`~/.claude/projects/<プロジェクト>/*.jsonl`（`CLAUDE_CONFIG_DIR` があればその下）
- 予定の取得：手順書（エージェント）が予定の接続先から読み、JSON ファイル（設定 `paths.calendar_events`）に置く。スクリプトは外部サービスを呼ばない

##### Claude Code の hooks（`hooks/hooks.json`）

- `SessionStart`: 毎回のセッション開始で、記憶フォルダの要点（設定ファイル・目次・決定ログの新しい行・確認メモの未解決・日記の有無）と記憶を書く規則、出力形式の規則（`scripts/output_format.py` が正本）を、1つにまとめて入れる（`scripts/hook.py`）。記憶フォルダが決まっていなければ、会話の始めに初回設定（setup 手順書）を始めるよう指示する1行、コネクタ経由の設定なら読む・書く規則を入れる。出力は約6000文字まで。環境変数 `WORK_AGENT_MEMORY_BOOT=0` で記憶の部分だけ止められる（出力形式の規則は入る）
- `timeout` を付け、スクリプト側で例外を握って常に正常終了するので、失敗しても会話は止まらない
- コマンドは `python3`、無ければ `python` を使う書き方（`python3 ... || python ... || true`）。Windows では Claude Code が hooks を Git for Windows の bash で実行する前提で、`-X utf8` で日本語の入出力に合わせている。Microsoft Store の `python3` の代替（実体のない起動用の別名）が先に見つかる環境では、`python` に切り替わる。`${CLAUDE_PLUGIN_ROOT}` はプラグインの場所に置き換わる。旧方式で `~/.claude/settings.json` に登録した分が残ると記憶の要点が二重に入るので、`setup.py --claude-autoload off` で外す（`doctor.py` が知らせる）。

経過時間の指標名と日次ノートの名前は host ごとに別（記録は混ぜない）。実装は `scripts/work_host.py`。Claude Code の会話ログの形式は公開仕様ではないため、読めない形に当たったときは理由つきで止まる。

業務フォロー・資格学習の使い方は `docs/work-follow.md`。Windows でスクリプトを起動するときは、日本語の入出力に合わせて `python -X utf8` を使う。

### Codex で使う

OpenAI Codex（アプリでも CLI でも）のプラグインとして使える。Claude Code 用の `.claude-plugin/marketplace.json` もそのまま読めるが、Codex 用に `.codex-plugin/plugin.json` と `.agents/plugins/marketplace.json` も置いてある。

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

アプリでは `/plugins` で同じマーケットプレイスを追加し、Personal Work Agent を入れる。プラグインの詳細画面を開いて「**設定を始める**」を押す。新しい会話で「設定を始める」と話しかけても始められる（CLI ではこちら）。手順書は `personal-work-agent:setup` のような名前で並ぶ。初回設定のスクリプトは `--host codex` を付けて動く（手順書が付ける）。

違うところ:

- セッション開始のフック（`hooks/codex.json`）は、Codex のデスクトップアプリで手動で入れたときだけ働き、`/hooks` で1度「信頼する」と答える必要がある。信頼しない・CLI のときは、`agent-core` の手順書に従ってエージェントが `memory_boot.py --print --host codex` を自分で実行して読む。フックで入る文脈は約3000文字までに切る
- あなた専用のスキルの写し先は `~/.agents/skills`
- 点検は `python3 -X utf8 scripts/doctor.py --host codex`
- セッション開始のフックは `scripts/hook.py` を呼ぶ。案件の手順など、記憶フォルダの外（データの境界の外）で渡すべき指示を、記憶フォルダの中身とは分けて届ける。Claude Code・Cursor・Antigravity・手動の `--print` でも、どの入口でも同じ手順を同じ形で渡す

できないこと: 会話ログの拾い直し（`diary_backfill.py`）は Claude Code だけ。

### Cursor で使う

Cursor のプラグインとして使える。リポジトリ直下の `.cursor-plugin/plugin.json` が定義で、スキルは `skills/`、セッション開始のフックは `hooks/cursor.json` を読む。Cursor のマーケットプレイスにはまだ載っていないので、手元のフォルダに置いて使う。

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Cursor を開き直す（またはコマンドで「Developer: Reload Window」）。新しい会話で「**設定を始める**」と話しかける。

違うところ:

- セッション開始のフック（`hooks/cursor.json`）は、記憶フォルダの要点を `additional_context` として渡す。Cursor 側の動きは実機で未確認。入らないときは、`agent-core` の手順書に従ってエージェントが `hook.py session-start --host cursor --print` を自分で実行して読む
- あなた専用のスキルの写し先は `~/.cursor/skills`
- 会話ログの拾い直し（`diary_backfill.py`）は Claude Code だけ

## 開発者向け

### 構成

- `SPEC.md` — 構想・パーツの意味・守る約束
- `.claude-plugin/plugin.json`・`marketplace.json` — Claude Code のプラグイン定義（正）。直下の `skills/` が自動で読み込まれる
- `.antigravity-plugin/plugin.json`・`hooks.json`・`rules/AGENTS.md` — Antigravity 用の定義・セッション開始のフック・常時ルール（名前・版は上と同じ）
- `.codex-plugin/plugin.json`・`.agents/plugins/marketplace.json`・`hooks/codex.json` — Codex 用の定義・マーケットプレイス・フック（セッション開始と依頼ごとは `hook.py`。名前・版は上と同じ）
- `skills/` — 手順書（1つのプラグインに統合済み）
  - 記憶（作法が正は `memory-conventions`）
    - `memory-conventions` — 記憶の読み書きの作法（設定ファイル、正本の決め方、読む順、書く先と形式、出どころと確かさ）。どの環境でも正
    - `memory-index` — 記憶全体の目次（index）の作り方と保ち方
    - `dreaming` — 記憶整理（旧名は夜間の整理）
    - `dream` — Claude Code・Codex 自身のメモリ（auto memory など）の整理（memory-dreaming の写し。記憶フォルダの `dreaming` とは別）
  - `briefing` — 朝の「今日の予定」を記憶フォルダと設定から組み立てて届ける。起こすのは入口の定期実行（`docs/scheduling.md`）
  - `mail-check` — 受信トレイを読み、返事や対応が要るメールだけを最大5行で知らせる（読むだけ。送信・返信・削除・整理はしない）。朝の「今日の予定」にも差し込める。起こすのは入口の定期実行
  - `ai-usage` — 週次・月次の活動レポート（旧名はAI利用の図）。1週間（月次は1か月）にAIを何にどれだけ使ったかを、予定表の形（月次は日ごとの棒）と分類ごとの円グラフの1枚のHTMLにする（`scripts/ai_usage.py`。会話の中身は入れず、ファイルはこのPCの中だけ）
  - `setup` — 初回設定（初期インタビュー）。記憶フォルダを「新しく作る／もう持っている」で確かめ、場所を利用者が選び（見つかった場所を並べて選んでもらう）、最初の構成を作る。記憶整理の定期実行を選ぶところまで
  - `work-setup` — `setup` に続く設定（呼び方・定期実行の一覧・使うツール・予定とメールの扱い）。`setup` から止まらずにつながる
  - `agent-core` — エージェントの役割と約束の土台（口調・予定・メール・取り消せない操作・外部の本文の扱い・入口の交換可能性）
  - `work` — 分野別の手順（仕事の記録）。固有の名前や場所は設定ファイルで決める。案件の記憶も検索し、矛盾があれば確かめる
  - 業務フォロー（チャット・メール・予定の接続先は設定で選ぶ。Slack・Outlook は例の1つで、Google Chat・Gmail・Google カレンダーなども選べる）：`work-organize`
  - 資格学習：`study-input`・`study-practice`
  - Agent自己改善：`self-improvement`（平日 16:40 に日記から直し所を提案する。提案が無い日は静か）
  - スキル開発：`skill-architecture`・`skill-harness`・`skill-test`、雛形 `skill-template`
  - その他：`visualize`
- `scripts/` — 初回設定（`setup.py`）・セッション開始の読み込み（`memory_boot.py`）・日記の拾い直し（`diary_backfill.py`）・週次活動レポート（`ai_usage.py`）・案件の記憶検索と矛盾確認（`recall_project.py`）・Excel／PDF の原本カード（`source_cards.py`）・検索などの Python。記憶フォルダの場所・フォルダ名は `scripts/work_config.py` が設定から読む
- `skills/*/references/` — 手順書から参照する細則（記憶の整理・学習など）
- `commands/start.md` — スラッシュコマンド `/personal-work-agent:start`（初回設定を始める）
- `install.sh`・`install.ps1` — 端末から入れる1行インストーラ（プラグインの追加・初回設定・点検）。`scripts/doctor.py` は点検
- `hooks/` — フックの定義。`hooks.json`（Claude Code 用。プラグインを入れると自動で読まれる）・`codex.json`（Codex 用）・`cursor.json`（Cursor 用）。Antigravity 用は直下の `hooks.json`
- `examples/` — スクリプト用の設定の雛形（`config.example.json`）、育った記憶フォルダの見本（[sample-vault/](examples/sample-vault/README.md)。架空の人物の5日分）
- `templates/` — 記憶ファイルの雛形（目次・決定ログ・確認メモ・日記・目標・設定、フォルダごとの `README.md`）。設定の雛形 `settings.md` は、記憶・分野別の設定と業務フォロー・スクリプトの設定を1本にまとめてある
- `docs/` — 業務フォロー・資格学習の使い方（`work-follow.md`）、定期実行の起こし方（`scheduling.md`）、クラウド・チームでの自動導入（`cloud.md`）、全体構成図（`images/architecture.png`）、いまの既定の形の手本（`defaults.md`）、部品の地図（`components.md`）、更新のあとに設定を保つしくみ（`upkeep.md`）、取り込みメモ（`import-notes.md`）

### テスト

`scripts/` の Python（標準ライブラリだけ、約13,700行）を、自動テスト649件で確かめている。GitHub Actions で、Linux（Python 3.9・3.13）と Windows（Python 3.13）の3つの環境で毎回動かす。

```
python3 -X utf8 -m unittest discover -s tests
```

## 状態（動作確認）

バージョン 0.37.0。公開リポジトリ（MIT ライセンス）。Google AI Challenge（Google Japan）はたらく・まなぶ部門への応募作品。

**動くもの**（自動テストで確かめている。テストは Linux の Python 3.9・3.13 と Windows の Python 3.13 で動く）

- 初回設定（`setup.py`・「設定を始める」）：記憶フォルダの場所選び、最初のファイルの作成、既存の記憶フォルダの実名への追従、接続先（`--chat`・`--mail`・`--calendar`）の設定
- 点検（`doctor.py`）と1行インストーラ（`install.sh`）：構文・選択肢・出力を自動テストで確認
- 記憶のエンジン：セッション開始で読む（`memory_boot.py`）、日記の拾い直し（`diary_backfill.py`）、検索・記憶整理の状態管理
- 業務フォロー・資格学習の記録（接続先は設定で選ぶ。既定は未設定）
- 見本の記憶フォルダ [examples/sample-vault/](examples/sample-vault/README.md)（点検・記憶の読み込みの自動テストの対象）
- 記憶フォルダの置き場の既定（`work/`・`tasks.md`・`.agent/`）

**まだ実機で確かめていないもの**

- Windows のインストーラ（`install.ps1`）：構文と選択肢の点検まで。実際の Windows での通し実行は未確認
- Antigravity：macOS のアプリで、プラグインの読み込み・「設定を始める」・セッション開始のフック・「今日の予定」・Agent自己改善・活動レポート・図解までは確認済み（デモ動画の撮影）。`agy plugin install` での導入と Windows は未確認
- Codex での会話：CLI で導入と手順書の読み込みまでは確認したが、実際の会話・フックの信頼・アプリでの導入は未確認
- Cursor：プラグインの読み込み・セッション開始のフック・会話は未確認（Cursor のドキュメントに沿って作っただけ）
- 定期実行（記憶整理）：`docs/scheduling.md` に Claude・Codex・Antigravity のアプリの定期実行の作り方を書いたが、実機での通し実行は未確認
- Claude Code の会話ログの読み取り：形式が公開仕様でないため、読めない形に当たったときは理由つきで止まる作りにしてある

**これから**：自分以外の利用者での試用と、上の未確認の入口の実機確認。業務フォロー・資格学習・スキル開発の手順書は、作者が以前から使っていた別のプラグインから汎用部分を取り込んだもの（`docs/import-notes.md`）。

## ライセンス

MIT ライセンス（`LICENSE`）。

## 出自

作者が日々の仕事で使っているエージェントから、誰でも使える部分を取り出して汎用化したもの。元の個人データや、個人の手順の詳細は含まない。
