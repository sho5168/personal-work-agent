# 定期実行の配線（夜の整理・朝の今日の予定・週次の自己改善・メールの確認・週次のAI利用の図）

記憶のエンジンの「拾い直す」「育てる」は、夜間と週次に、入口から手順書を呼んで動かす。プラグインは時刻を持たない。起こす役（スケジューラ）は、環境のものを使う。

## 起こす内容

| いつ | 依頼文 | 動く手順書 |
|---|---|---|
| 夜（例: 毎日 3:00） | `dreaming の手順で夜間の整理をして` | `dreaming`（日記の拾い直し → 学びを `profile/` などへ移す → 掃除 → 目次の作り直し） |
| 朝（例: 毎日 7:20、着く時刻の少し前） | `briefing の手順で今日の予定を作って届けて` | `briefing`（記憶フォルダと設定から今日の予定を組み、分野モジュールの朝の節は別便。届け方は設定の「今日の予定」欄） |
| 週（例: 毎週土曜 8:00） | `self-improvement の手順で週次の自己改善の点検をして` | `self-improvement`（直近7日の日記から不満・訂正・繰り返しを見つけ、最大3件を `review-notes.md` に提案する。直すのは承認のあと） |
| 日中（例: 毎日 12:00 と 18:00） | `mail-check の手順でメールを確認して` | `mail-check`（前回の確認から今までの受信トレイを読み、返事や対応が要るメールだけを最大5行で知らせる。読むだけ。メールのコネクタが要る。届け方は設定の「メールの確認」欄） |
| 週（例: 毎週日曜 20:00） | `ai-usage の手順で今週のAI利用の図を作って` | `ai-usage`（会話ログと日記から、1週間のAIの使い方を予定表と円グラフの1枚のHTMLにする。ファイルはこのPCの中だけ） |

## 前提

- プラグインを入れた環境で、記憶フォルダを設定済みにしておく（`python -X utf8 scripts/setup.py`）。**どのフォルダで起動しても同じ記憶フォルダを使う**ので、起動するフォルダは、プラグインが有効なユーザー設定の下ならどこでもよい。迷うときは、ホームフォルダ直下の空のフォルダ（例: `~/agent`）にする
- 日記の拾い直し（`scripts/diary_backfill.py`）は、**そのPCのローカルの会話ログ**を読む。別のPCやスマホでの会話は、そちらで書いた日記のログだけが頼り。夜の整理は、普段の会話をするPCで動かす
- `claude -p` の無人実行では、確認の画面に答えられない。記憶フォルダの読み書きやコネクタの道具を、`~/.claude/settings.json` の `permissions.allow` に入れておく（コネクタ経由の記憶フォルダは `README.md` の「記憶フォルダがクラウドドライブにあるとき」を参照）
- PCが寝ている・電源が切れている時間は動かない。次の「PCが起きている時刻」に合わせる

## macOS: launchd

`~/Library/LaunchAgents/jp.example.personal-agent.dreaming.plist`（名前は自由）に、次を置く。`<ユーザー名>` は自分のものに置き換える。`claude` の場所は `which claude` で確かめる。

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>jp.example.personal-agent.dreaming</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/zsh</string>
    <string>-lc</string>
    <string>claude -p "dreaming の手順で夜間の整理をして" >> "$HOME/.work-agent/dreaming.log" 2>&1</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/<ユーザー名>/agent</string>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>3</integer><key>Minute</key><integer>0</integer></dict>
</dict>
</plist>
```

```
launchctl load ~/Library/LaunchAgents/jp.example.personal-agent.dreaming.plist
```

launchd は、時刻にPCが寝ていても、起きたあとに1回動かす。メールの確認の依頼文（`mail-check の手順でメールを確認して`）は、`StartCalendarInterval` を配列にして `Hour` を `12` と `18` の2つにした plist で同じ形にする。週次のAI利用の図の依頼文（`ai-usage の手順で今週のAI利用の図を作って`）は、`Weekday` を `0`（日曜）、`Hour` を `20` にした plist で同じ形にする。週次の依頼文（`self-improvement の手順で週次の自己改善の点検をして`）も、別の plist（`StartCalendarInterval` に `Weekday` を `6`、`Hour` を `8` で足す）で同じ形にする。

朝の今日の予定の依頼文（`briefing の手順で今日の予定を作って届けて`）も、別の plist（`Hour` を `7`、`Minute` を `20`）で同じ形にする。

## Linux・macOS: cron

`crontab -e` に1行足す。

```
0 3 * * * cd "$HOME/agent" && claude -p "dreaming の手順で夜間の整理をして" >> "$HOME/.work-agent/dreaming.log" 2>&1
20 7 * * * cd "$HOME/agent" && claude -p "briefing の手順で今日の予定を作って届けて" >> "$HOME/.work-agent/briefing.log" 2>&1
0 8 * * 6 cd "$HOME/agent" && claude -p "self-improvement の手順で週次の自己改善の点検をして" >> "$HOME/.work-agent/self-improvement.log" 2>&1
0 12,18 * * * cd "$HOME/agent" && claude -p "mail-check の手順でメールを確認して" >> "$HOME/.work-agent/mail-check.log" 2>&1
0 20 * * 0 cd "$HOME/agent" && claude -p "ai-usage の手順で今週のAI利用の図を作って" >> "$HOME/.work-agent/ai-usage.log" 2>&1
```

cron は PATH が短い。`claude` が見つからないときは、`which claude` の絶対パスを書く。PCが寝ていた時刻の分は、あとから動かない。

## Windows: タスク スケジューラ

PowerShell で、毎日 3:00 のタスクを作る例。

```
$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument '/c cd /d "%USERPROFILE%\agent" && claude -p "dreaming の手順で夜間の整理をして" >> "%USERPROFILE%\.work-agent\dreaming.log" 2>&1'
$trigger = New-ScheduledTaskTrigger -Daily -At 3:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName "PersonalAgentDreaming" -Action $action -Trigger $trigger -Settings $settings
```

毎週土曜 8:00 の自己改善の点検は、`-Daily -At 3:00am` を `-Weekly -DaysOfWeek Saturday -At 8:00am` に、依頼文を `self-improvement の手順で週次の自己改善の点検をして` に、タスク名を `PersonalAgentSelfImprovement` に変えて同じ形で作る。

`-StartWhenAvailable` は、時刻にPCが寝ていたときも、起きたあとに動かす設定（GUI なら、タスクの「設定」タブの「スケジュールされた時刻を逃した場合、できるだけ早くタスクを実行する」）。朝の今日の予定は、`-Daily -At 7:20am`、依頼文を `briefing の手順で今日の予定を作って届けて`、タスク名を `PersonalAgentBriefing` に変えて、同じ形で作る。

メールの確認は、`-Daily -At 12:00pm` のタスクと `-Daily -At 6:00pm` のタスク（2つ）を、依頼文を `mail-check の手順でメールを確認して`、タスク名を `PersonalAgentMailCheck` に変えて同じ形で作る。週次のAI利用の図は、`-Weekly -DaysOfWeek Sunday -At 8:00pm`、依頼文を `ai-usage の手順で今週のAI利用の図を作って`、タスク名を `PersonalAgentAiUsage` に変えて作る。

`.work-agent` フォルダが無ければ先に作る。

## 朝の今日の予定をメールで届けるとき

届け方を設定の「今日の予定」欄でメールにしたときは、宛先を**定期実行の依頼文**に書く（例: `briefing の手順で今日の予定を作って届けて。宛先は本人のアドレス <ここに自分のアドレス> だけ`）。あわせて、設定の「メールの権限と宛先」にも、朝の今日の予定を送ってよい用途として書く。アドレスそのものは、手順書や設定には書かない。

## メールの確認をメールで届けるとき

届け方を設定の「メールの確認」欄でメールにしたときも、宛先は定期実行の依頼文に書く（例: `mail-check の手順でメールを確認して。宛先は本人のアドレス <ここに自分のアドレス> だけ`）。設定の「メールの権限と宛先」にも、要対応の知らせを送ってよい用途として書く。メールの確認そのものは読むだけで、返信・削除・整理はしない。

## 週次のAI利用の図

`scripts/ai_usage.py` が、そのPCの会話ログと日記から図を作る。**普段の会話をするPCで動かす**（別のPCの会話は、日記のログに書いた分だけが頼り）。図は、記憶フォルダの `reports/`（無ければ `~/.work-agent/reports/`）にHTMLで残る。

## アプリの定期実行

Claude アプリの定期実行（スケジュール実行・自動化）の機能が使えるときは、同じ依頼文（`dreaming の手順で夜間の整理をして`、`self-improvement の手順で週次の自己改善の点検をして`、`briefing の手順で今日の予定を作って届けて`、`mail-check の手順でメールを確認して`、`ai-usage の手順で今週のAI利用の図を作って`）と時刻を、そのアプリの画面で登録する。コネクタ経由の記憶フォルダのときは、アプリ側で、そのコネクタを使えるようにしておく。

## うまく動いているかの確かめ方

- 翌朝、記憶フォルダの `diary/` の前日の日記に、「ログ」節の行が増えているか
- `review-notes.md` に、整理で見つけた確認・提案が足されているか（週次の点検は `[提案] 自己改善:` の行）
- 朝は、着く時刻のあとに、チャットかメールに「今日の予定」が届いているか。分野モジュールがあれば「<分野>ブリーフ」の別便も届くか。届いていなければ `briefing.log` を見る
- 昼と夕方に、チャットに（または本人宛てのメールで）要対応のメールの知らせが届いているか。日記のログに「メールの確認 — 要対応N件」の行が増えているか（次の確認はこの行の時刻から始まる）
- 日曜の夜に、`reports/` に `ai-usage-<日付>.html` ができているか
- 動かなかったときは、上のログファイル（`dreaming.log`）を見る。会話ログを読めないときは、`python -X utf8 scripts/diary_backfill.py yesterday` の `reason` に理由が出る
