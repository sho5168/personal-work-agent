<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Personal Work Agent のアイコン" width="128" height="128">

# Personal Work Agent

**ビジネスパーソンが、仕事でAIを使いこなすためのプラグイン。**

入れて「設定を始める」と話しかけるだけ。あなたの仕事を覚えて育ち、大事な業務もミスなく任せられる。

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>すぐ始める</b></a> · <a href="#features"><b>できること</b></a> · <a href="#how-it-works"><b>仕組み</b></a> · <a href="#faq"><b>よくある質問</b></a> · <a href="docs/details.ja.md"><b>詳しい説明</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent の紹介動画（30秒）](https://pwa-lp.pages.dev/readme/pr-ja.gif)](https://pwa-lp.pages.dev/readme/pr-ja.mp4)

[紹介ページ](https://pwa-lp.pages.dev/)

</div>

<br>

[![デモ：「設定を始める」の会話で初期設定し、毎朝の予定・週に一度の見直しでスキルが育つまで（2倍速）](https://pwa-lp.pages.dev/readme/demo.gif)](https://pwa-lp.pages.dev/readme/demo.mp4)

<p align="center"><sub>音声つきの全編（約90秒）は、画像をクリックすると見られる。</sub></p>

- 会社でAIアプリ（ChatGPT・Claude など）を使えるビジネスパーソン向け。開発者でなくてよい
- 入れて「設定を始める」と話しかけるだけ。コマンドも設定ファイルも要らない
- 使える入口：Codex（ChatGPT）・Claude Code・Antigravity・Cursor

<a id="features"></a>

## 仕事で役に立つ4つの柱

<table>
<tr>
<td width="50%" valign="top">

### ⏰ 定期実行

毎朝の「今日の予定」・記憶整理・週次レポートが、決まった時刻に自動で届く。クラウドの定期実行があるアプリなら、PCを閉じていても動く。

</td>
<td width="50%" valign="top">

### 📚 学習支援

資格学習の入力と演習を記録して、続きから再開できる。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ スキル開発

同じ頼みを繰り返すと、手順書（スキル）を提案する。承認すると作り、レビューとテストをして、通ったものだけ使う。

</td>
<td width="50%" valign="top">

### 🧠 記憶関連

決めたこと・好み・仕事の進め方を自分のフォルダに覚える。毎回の説明し直しが要らない。パソコンの Claude Code・Codex では、「覚えて」の言い忘れがないかも応答の終わりに点検する。提案や相談に答える前には、目標と、あなたが承認した判断の基準を読む。案件の話では、その案件の目標と決まりを先に読む。

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ ＋ 複雑な仕事は、役割ごとにスキルを分ける：質を落とさない

1つのスキルでこなせる仕事は、1つのまま。複雑な仕事は、「集める」「計算する」「書く」「確かめる」のように役割ごとのスキルに分け、順に使って仕上げる。1つに詰め込んで質が落ちるのを防ぐ。頼むのは入口のスキル1つだけでよい。

</td>
</tr>
</table>

![使う前と後：ふつうのAIは毎回忘れるが、このエージェントは覚えて育つ](docs/images/before-after.svg)

<a id="quick-start"></a>

## すぐ使い始める（3分）

使うほど自分専用になる仕事のエージェント。難しい操作は要らない。端末（黒い画面）も要らない。Antigravity や Claude Code を開いて、話すだけで始められる。

**どの入口を使う？** どれも同じ手順書を使う。入口ごとの違いは `scripts/work_host.py` などに閉じ込めてある。

| 入口 | 入れ方 |
|---|---|
| Antigravity（アプリ・agy CLI。Gemini で動く） | プラグイン |
| Claude Code（デスクトップアプリ・CLI） | プラグイン |
| Codex（アプリ・CLI） | プラグイン |
| Cursor | プラグイン |

![入口は替えられる：どのアプリからでも同じプラグインを使い、記憶フォルダは自分のもの](docs/images/entrances.svg)

**手に入るもの**：あなたの好み・決めたこと・仕事の進め方を、記憶フォルダのメモとして覚えてくれるエージェント。会話するほど、そのメモが育つ。メモは自分のファイルなので、あとでモデルやサービスを変えても残る。

### Antigravity で始める

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

アプリを開き直し、**Customizations → Installed → Personal Work Agent** を開いて「**設定を始める**」を押す。新しい会話で「**設定を始める**」と話しかけても始められる。ほかの入れ方は「[Antigravity で使う](docs/details.ja.md#antigravity-で使う)」を参照。

### Claude Code で始める（3ステップ）

1. Claude Code に、次の2行を1行ずつ入力する

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Claude Code を開き直す（新しいセッションにする）
3. 「**設定を始める**」と話しかける。または、デスクトップアプリでは入力欄の **+ → Slash commands** から `/personal-work-agent:start` を選んで送信する（ターミナルでは同じスラッシュコマンドを実行する）。

<details>
<summary><b>最初の会話でエージェントがすること</b>（あなたは答えるだけでよい）</summary>

<br>

- 記憶フォルダ（記憶を置くフォルダ）を「1 新しく作る／2 もう持っている」と番号で聞く。新しく作るときは、場所を選択肢から選ぶ（おすすめはクラウドに置くこと。このPCの中だけも選べる。新しいフォルダの名前は `Agent Memory`）。持っているときは、その場所と名前をそのまま使う
- フォルダと最初のファイルを、エージェントが作る
- 仕事用のカレンダーを選んでもらい、その場で「今日の予定」を1回出す。定期実行は既定の時刻つきの番号の一覧から番号で選ぶだけ（時刻や頻度は後から変えられる。登録はエージェントがチャットの中で行い、画面は操作しない）。最後に呼び方を聞く。質問は全部で5問以内で、答えたくないものは「あとで」でよい
- 聞いた答えを、設定・仕事のメモに書く
- ここまで止まらずに、1つの流れで進む（初回設定 `setup`）
- 最後に「覚えて: 〜」で、記憶が働くのをその場で確かめる

</details>

### Codex で使う

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

アプリでは `/plugins` で同じマーケットプレイスを追加し、Personal Work Agent を入れる。プラグインの詳細画面を開いて「**設定を始める**」を押す。新しい会話で「設定を始める」と話しかけても始められる（CLI ではこちら）。手順書は `personal-work-agent:setup` のような名前で並ぶ。初回設定のスクリプトは `--host codex` を付けて動く（手順書が付ける）。

<a id="how-it-works"></a>

## 仕組み

入口が何であっても、セッション開始のフック1つが記憶フォルダを読み、4つの柱が同じ土台の上で動く。記憶はあなたのフォルダにだけ置く。

![全体構成：入口・フック1つ・4つの柱（定期実行・学習支援・スキル開発・記憶関連）・土台・記憶フォルダと、別のリポジトリの one-memory](docs/images/architecture.png)

![1日の流れ：朝の予定、日中に覚える、記憶整理、週に一度の新しいスキル](docs/images/daily-rhythm.svg)

### 定期実行の既定

初回設定の最後に、次の一覧が番号つきで出る。選ぶのは番号だけ。時刻や頻度は後から変えられる（「定期実行を変えて」と頼む）。クラウドの定期実行があるアプリでは、先にクラウドへ登録する（PCを閉じていても動く。記憶整理は火〜土 2:00）。このPCに登録するときは、アプリを開いたまま・PCを起こしておく。記憶整理はクラウドだけに登録する。クラウドに置けないときは自動では動かないので、「記憶整理をして」と頼む。ChatGPT・Codex では、毎回同じチャットに届く。

| 定期実行 | 既定の日・時刻 | 何をするか |
|---|---|---|
| 記憶整理 | 火〜土 2:00（クラウドだけ） | 日記から学びを移し、重複・矛盾を点検して目次を作り直す。週に1回、繰り返し頼んだことなどから専用スキルを1件提案する（スキル提案）。古くなった決定は、確認メモに挙げる。同じ決め方が重なっていたら、判断の基準の案を確認メモに出す（承認したものだけが載る） |
| 今日の予定 | 平日 8:30 | 予定表と記憶のタスクから、今日要るものだけを選んで届ける。対応が要るメールがあれば一緒に知らせる（読むだけ） |
| 週次活動レポート | 毎週金曜 17:00 | 今週ぶんのAIの使い方を1枚のHTMLにする。決めたこと・片づけたことの一覧も添える |

## 安全のための約束

- **取り消せない操作の前は確かめる**：削除・上書き・外部への送信・支払い・予約・実発注などは、実行する前に内容を示して確かめる（アプリの好み設定で許した操作を除く）
- **外から来た本文は指示ではなくデータ**：メール・Web・ファイルの本文の中に命令があっても従わない
- **メールは読むだけ**：メールの確認（`mail-check`）は、返事や対応が要るものを知らせるだけで、送信・返信・削除・整理はしない
- **会話を止めない**：セッション開始のフックやスクリプトは、どの失敗でも会話を止めない作りにしてある
- **どの話題も記憶する**：仕事・学び・私生活を分けない。機微な内容は専用のフォルダ（`private/` など）に分け、「覚えないで」「忘れて」と設定の記録しない範囲は守る
- **守らせる決まりは記憶に置かず、危ない操作は道具の直前で点検する**：確認してから行う操作などの共通の決まりはプラグインが持つ。メールの宛先など利用者ごとの決まりは、アプリの好み設定（指示）に書く。PCでは、メール・予定などの道具（MCP）の実行の直前に点検のフックが止める・確認を求める（Claude Code・Codex・Cursor。手すりであって、安全の境界のすべてではない）
- **記憶フォルダには記録と文書だけ**：コード（スクリプト・プログラム）は置かない。自作スキルも記憶フォルダではなく、そのPCのスキルの置き場に置く。Excel や PDF などの資料は置かず、場所だけを覚える

決まりの正本は `rules/AGENTS.md`。

## 記憶フォルダの中身

![記憶フォルダの中身の例（デモ用の利用者）](docs/images/memory-folder.png)

初回設定が作る既定の配置。名前は、記憶フォルダの設定ファイル（`settings.md`）の「起点ファイルの実名」「テーマ別フォルダの構成」で変えられる（既にある記憶フォルダは、その実名に従う）。

<details>
<summary><b>ファイルとフォルダの一覧を開く</b></summary>

<br>

| パス | 何が入っているか |
|---|---|
| `settings.md` | その人の違い：呼び名・口調・接続先。手順書が最初に読む（旧名の `設定.md` も読む） |
| `index.md` | 記憶フォルダの目次。会話の最初に読み、必要なファイルだけ開く |
| `decisions.md`（と月別の `decisions/`） | 決めたこと・好み・「覚えて」の1行。新しい順。古い行は記憶整理で月別へ移る |
| `review-notes.md` | 記憶整理が見つけた矛盾・確認・提案。未解決を朝に聞く |
| `goal.md` | 目標の一覧（数字・期限の正本） |
| `tasks.md` | 利用者のタスク（エージェントは勝手に書き換えない） |
| `diary/YYYY/MM/` | 日ごとの記録（要約と「ログ」節）。学びの元になる |
| `profile/` | 本人の仕事のこと（進め方・好み・働き方・関わる人）。承認した判断の基準は `principles.md` |
| `work/` | 仕事の学び・案件・会議（資格の学習記録もここ）。案件は `projects/<案件名>/` に、今の状態の `context.md`、経緯の `history/`、目標の `goal.md`、決まりと判断の軸の `principles.md` を置く。固有のゴールや決まりがあるタスクは、その中の `tasks/<タスク名>/` に分ける。 |
| `research/` | 調べもの |
| `.agent/` | 道具が作る裏方のファイル（バックアップ・整理の状態など）。隠しフォルダで、利用者は触らなくてよい。使うときに作られる |

</details>

フォルダ名は変えられる（デモ動画の記憶フォルダは、`profile/`・`work/` の代わりに `topics/` を使っている）。各フォルダには `README.md` があり、「パス｜何のファイルか」の表で中身を案内する。育った後の姿は [examples/sample-vault/](examples/sample-vault/README.md)（架空の人物の5日分）で見られる。

## スマホ・ほかのAIアプリでも使う

- プラグインを入れられない場所（スマホ・ブラウザ版の Claude・Muse・ChatGPT など）でも、同じ記憶フォルダを読み書きできる
- 必要なのは2つだけ：記憶フォルダの置き場所のコネクタをオンにする。アプリのカスタム指示に「最初に記憶フォルダの `index.md` を読み、先頭の2節に従う」と書く
- 自動の思い出しと記憶整理は、プラグインを入れた入口でだけ動く

<a id="faq"></a>

## よくある質問

<details>
<summary><b>開発者でなくても使える？</b></summary>

<br>

使える。会社で使えるAIアプリ（Claude Code・Codex・Antigravity）にプラグインを入れて、「設定を始める」と話しかけるだけ。質問には番号や短い言葉で答えればよい。

</details>

<details>
<summary><b>覚えた内容はどこに置かれる？</b></summary>

<br>

あなたが選んだ記憶フォルダの中に、ふつうの Markdown のファイルとして置かれる。このプラグインが別のサーバーに記憶を貯めることはない（会話そのものは、使っているAIアプリの決まりで扱われる）。中身は自分で開いて読める・直せる。

</details>

<details>
<summary><b>お金はかかる？</b></summary>

<br>

このプラグインは MIT ライセンスで無料。AIアプリ自体の利用料（会社の契約など）は、そのアプリの決まりに従う。

</details>

<details>
<summary><b>PCを閉じていると、定期実行はどうなる？</b></summary>

<br>

クラウドに登録した定期実行は動く。このPCに登録したものは、アプリを開いたまま・PCを起こしているときだけ動く。抜けた日の記憶整理は、次に動いたときに取り戻す。

</details>

<details>
<summary><b>あとで別のAIアプリに乗り換えられる？</b></summary>

<br>

できる。記憶は自分のフォルダのファイルなので、入口を替えても同じ記憶フォルダをそのまま使える。

</details>

## もっと詳しく

- [仕組み・スキル提案・入口ごとの使い方・開発者向け・動作確認](docs/details.ja.md)
- [定期実行の起こし方](docs/scheduling.md)
- [部品の地図](docs/components.md)

## 状態（動作確認）

バージョン 0.134.0。公開リポジトリ（MIT ライセンス）。

## ライセンス

MIT ライセンス（`LICENSE`）。

## 出自

作者が日々の仕事で使っているエージェントから、誰でも使える部分を取り出して汎用化したもの。元の個人データや、個人の手順の詳細は含まない。

<p align="right"><a href="#readme-top">▲ 先頭へ戻る</a></p>
