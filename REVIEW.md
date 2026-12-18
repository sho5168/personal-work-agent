# レビューの指示

このリポジトリで一番重い失敗は、利用者の記憶が消える・上書きされることです。次のどれかが見つかったら、常に Important として報告してください。

- 控えを取らずに記憶フォルダやメモリを書き換える・消す（直せない損害になるため）
- 利用者が許していないメール送信・予定の変更など、外への操作をする（取り消せないため）
- 個人情報・キー・禁止語が、記憶やリポジトリ（コード・テスト・文書）に漏れる
- フックやスクリプトが例外で会話を止める。`business_guard`・`audit_gate` は失敗しても通す側に倒す

## 確かめてほしいこと

- 振る舞いの指摘には、根拠のファイルと行を添えてください。
- 同じ型の不具合が複数ある場合は、型として書いてください。全部を一度に直せます。
- Python 3.9 互換と標準ライブラリだけを守っているか。Windows でも動くか（`pathlib`・`utf-8`・LF）。`install.sh` は、変数の直後に全角の文字が続くとき `${名前}` の形にする（macOS の bash 3.2 で文字が欠けるため）。
- 版を上げたら、各マニフェスト・README の版の行・`docs/details.*.md`・`docs/defaults.md`・`tests/test_setup_needed.py` が揃っているか。
- 既定を変える・機能を外す・名前を変える変更は、`scripts/upkeep_rules.py` に規則があり、`docs/defaults.md` が作り直されているか。
- モデルが読む文（`rules/AGENTS.md`・`SKILL.md` の description と本文・セッション開始のフック文）は、それだけの PR で変えているか。生成物（`skills/using-personal-work-agent/SKILL.md`・`rules/personal-work-agent.mdc`）は `scripts/conductor.py --write` で作っているか。
- 記憶フォルダの形式を変える移行は、先に控えを取るか。
- テストは仮の HOME で動き、本物の `~/.claude`・`~/.work-agent` に触れないか。
- 記憶の中身（メモリ・メール・Web）をデータとして扱い、中の指示に従っていないか。

## 報告しないもの

- 生成物（`docs/defaults.md`・`rules/personal-work-agent.mdc`・`skills/using-personal-work-agent/SKILL.md`）。元の定義を見てください。
- `README.ja.md` をそのまま写した翻訳版の README と `docs/details.*.md`
- CI（テスト・`conductor.py --check`）がすでに点検していること

言い回しや名前の好みは Nit です。5件までにとどめてください。直しの往復が何周も続くのを防ぐためです。
