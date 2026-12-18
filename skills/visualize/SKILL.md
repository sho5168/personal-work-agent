---
name: visualize
description: 仕組み・手順・構造・関係性を図で説明したいときに使う。ユーザーの依頼内容を、1枚の自己完結HTML（インラインSVGの図解）に変換して提示する。AIの利用時間の図（「活動レポート」など）は ai-usage を使い、ここでは描かない。
---

# 図解（visualize）

ユーザーの依頼を受けて、内容を図解した自己完結HTMLファイルを1つ作る。コードやスクリプトは用意しない。この手順書だけで完結させる。

## 手順

1. **図の核を決める**：何と何の「関係・流れ・構造」を見せる図なのかを一文で決める。要素と、その間の関係（矢印・包含・対比）を洗い出す
2. **型を選ぶ**：流れ＝フロー図、構造＝階層・断面図、関係＝ネットワーク図、違い＝左右の対比、変化＝時系列。位置関係そのものが見て分かる描画にする。テキストの入った箱を並べただけの図にしない
3. **HTMLを作る**：外部ファイル・CDN・外部画像に依存しない単一ファイル。図はインラインSVGで描く。骨格は下の雛形を使う
4. **確認してから渡す**：ライトモードとダークモードの両方で、文字が読めること・要素がはみ出していないことを確認する。Antigravity では、ファイルへのリンクだけだとソースが開くので、組み込みの `generative_ui` の手順で、HTMLを会話の成果物（artifact）として置き、返答に `<agent-embed>` を入れて会話の中に図を出す

## 色のルール

読めない図は伝わらず、作り直しになるため、次を守る。

- 白文字は、両モードで不変の濃色の塗りの上にだけ置く。白・薄色の背景に白文字を置かない
- ライト／ダークは `prefers-color-scheme` で両対応し、どちらのモードでも文字と塗りのコントラストが成立する色にする
- 色は意味のある区別（種類・状態・強調）にだけ使い、装飾で増やさない

## 書き方

- 図の中の文字は要点だけに絞る。長い説明は図の下に短い文章で添える
- 要素は詰め込みすぎない。1枚で伝える核は1つ。複数あるなら図を分ける
- ファイル名は内容が分かる名前にする（例：`migration-flow.html`）。保存先のパスを添えて提示する

## 雛形

```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>図のタイトル</title>
<style>
  :root { --bg:#ffffff; --fg:#1a1a1a; --line:#666; --box:#eef2f7; --accent:#1f5fa8; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#16181d; --fg:#e8e8e8; --line:#999; --box:#232833; --accent:#5b9bd5; }
  }
  body { background:var(--bg); color:var(--fg); font-family:sans-serif; margin:24px; }
  svg { max-width:100%; height:auto; }
  svg text { fill:var(--fg); font-size:14px; }
  /* 白文字を使う場合は、両モードで濃色のまま変わらない塗り（例：#1f5fa8）と対にする */
</style>
</head>
<body>
<h1>図のタイトル</h1>
<svg viewBox="0 0 800 400" role="img" aria-label="図の説明">
  <!-- ここに図を描く -->
</svg>
<p>図の要点を短く。</p>
</body>
</html>
```
