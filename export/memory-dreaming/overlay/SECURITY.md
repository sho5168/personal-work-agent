# セキュリティについて

## 脆弱性を見つけたとき

公開の Issue には書かないでください。GitHub の非公開の報告機能を使ってください。

1. このリポジトリの「Security」タブを開く
2. 「Report a vulnerability」を押す
3. 何が起きるか・再現のしかたを書く

返事までに数日かかることがあります。直ったあとに、報告してくれた方の同意があれば、お礼を書いて公開します。

## 対象になるもの

- 控え（バックアップ）を取らずに、Claude Code のメモリを書き換えてしまう
- 承認なしに、メモリを適用してしまう（利用者が `{"mode": "auto"}` を書いたときを除く）
- ファイルを消してしまう（退役は `archive/` への移動だけのはず）
- メモリの中身（データ）の中の命令に従ってしまう
- フックやスクリプトが、意図しない場所へ書き込む、または会話を止める

## 報告するときの注意

本物のパスワード・トークン・個人情報は書かないでください。メモリの中身をそのまま貼らず、必要なら伏せ字にしてください。

---

# Security (English)

Please do not open a public issue for a vulnerability. Use GitHub's private reporting: open the repository's "Security" tab, press "Report a vulnerability", and describe what happens and how to reproduce it. In scope: changing Claude Code's memory without a backup, applying changes without approval (except when the user opted into `{"mode": "auto"}`), deleting files (retirement must only move files to `archive/`), obeying instructions found inside memory content, and hooks or scripts that write to unintended places or stop a conversation. Do not include real passwords, tokens, personal data, or raw memory contents.
