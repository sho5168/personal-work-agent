---
name: visualize
description: 仕組み・手順・構造・関係性を図で説明したいときに使う。大きな絵と少ない言葉の図解を、1枚の自己完結HTML（インラインSVG）で作る。AIの利用時間の図（「活動レポート」など）は ai-usage を使い、ここでは描かない。
---

# 図解（visualize）

その話を知らない人が、眺めるだけで分かる図を1枚作る。大きな絵と少ない言葉を使い、コードやスクリプトは用意しない。

## 手順

1. 言いたいことを1文にして見出しにする。題（「督促の流れ」）ではなく結論（「良い客には優しく、遅れがちな客にははっきり」）を書く
2. 下の表から並べ方を選ぶ。箱が一列に並ぶだけになるなら、分岐・量・対比・くり返しがないか探し直す
3. 下の「雛形」の HTML を写し、配色・線・絵の部品はそのまま使って、座標と言葉を差し替える
4. 画像にして実物を見て、はみ出し・重なり・偏った空白を直す。画像にできないときは座標で確かめ（日本語1文字の幅は文字サイズと同じ）、見た目は未確認だと伝える

## 並べ方

| 伝えたいこと | 形 |
|---|---|
| 順番 | 横の流れ。番号を振り、やる人が変わるなら点線の枠で分ける |
| 条件で変わる | 分岐と合流。条件は線の上の札に書く |
| 違い | 左右の対比。同じ項目を同じ高さに並べる |
| 量・絞り込み | 幅か個数を量に比例させた段や束 |
| くり返し | 3〜5個の輪 |
| 全体の仕組み | 大きな枠の中に部品を置き、外との出入りを矢印にする |

## 決まり

- 箱は7個まで（超えるなら全体図と詳細図に分ける）。どの箱にも、文字より大きい線画を置く（絵文字は使わない）
- 抽象的な言葉は身近な物や数にする。名前は短い名詞、補足は1行まで。図の下の長い説明で補わない
- 強い色は伝えたい1〜2か所だけ。人の承認などの関門は、別の箱にして目立たせる
- 線は直角の折れ線で、いちばん追ってほしい1本だけ太い色線（`main-link`）にする。箱や文字の上を通さず、矢印の先を重ねない

## 渡し方

- 内容が分かる名前の HTML 1枚（外部ファイル・CDN なし）にして、保存先のパスを添える
- Antigravity では、組み込みの `generative_ui` の手順で artifact として置き、返答に `<agent-embed>` を入れる（ファイルへのリンクだけだとソースが開くため）

## 雛形（分岐の例）

下の HTML を複製し、`<style>` と `<symbol>` はそのまま使う。`<h1>` と `<svg>` の中身の座標・言葉を差し替える。

```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>良い客には優しく、遅れがちな客にははっきり</title>
<!-- 配色と線の決まりは cathrynlavery/diagram-design（MIT）を参考にした。絵の部品はこのプラグインの自作 -->
<style>
  :root {
    --paper:#f7f5f0; --card:#ffffff; --ink:#22263a; --muted:#5b6478; --line:#c9c6bd;
    --accent:#b8431f; --accent-soft:#fbe9e2; --cool:#2e5aa8; --cool-soft:#e6edf8;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --paper:#1d2030; --card:#272b3f; --ink:#f3f2ee; --muted:#b9bece; --line:#4a5068;
      --accent:#f08a59; --accent-soft:#41302c; --cool:#85ace8; --cool-soft:#2a3450;
    }
  }
  body { margin:0; padding:32px 24px; background:var(--paper); color:var(--ink);
         font-family:system-ui,-apple-system,"Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI",Meiryo,sans-serif; }
  main { max-width:960px; margin:0 auto; }
  h1 { font-size:28px; line-height:1.35; margin:0 0 24px; }
  .wrap { overflow-x:auto; }
  svg.figure { display:block; width:100%; min-width:720px; height:auto; }

  text { fill:var(--ink); text-anchor:middle; }
  .name { font-size:20px; font-weight:700; }
  .sub  { font-size:14px; fill:var(--muted); }
  .tag  { font-size:14px; font-weight:700; fill:var(--muted); }

  .card  { fill:var(--card); stroke:var(--line); stroke-width:2; }
  .focal { fill:var(--accent-soft); stroke:var(--accent); stroke-width:3; }
  .cool  { fill:var(--cool-soft); stroke:var(--cool); stroke-width:2; }
  .zone  { fill:none; stroke:var(--line); stroke-width:1.5; stroke-dasharray:6 6; }
  .pill  { fill:var(--paper); stroke:var(--line); stroke-width:1.5; }

  .link  { fill:none; stroke:var(--muted); stroke-width:2.5; marker-end:url(#tip); }
  .main-link { fill:none; stroke:var(--accent); stroke-width:4; marker-end:url(#tip-accent); }

  .icon        { fill:none; stroke:var(--ink); stroke-width:2.6; stroke-linecap:round; stroke-linejoin:round; }
  .icon.on     { stroke:var(--accent); }
  .icon.calm   { stroke:var(--cool); }
</style>
</head>
<body>
<main>
<h1>良い客には優しく、遅れがちな客にははっきり</h1>
<div class="wrap">
<svg class="figure" viewBox="0 0 960 440" role="img" aria-label="支払いの履歴で文面を2通りに分け、人が確認してから送る">
  <defs>
    <marker id="tip" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 Z" fill="var(--muted)"/></marker>
    <marker id="tip-accent" markerWidth="14" markerHeight="14" refX="11" refY="7" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L14,7 L0,14 Z" fill="var(--accent)"/></marker>

    <!-- 絵の部品。要るものだけ残して <use href="#i-…" x y width="56" height="56" class="icon"/> で置く。足りない絵は同じ48×48の線画で足す -->
    <symbol id="i-person" viewBox="0 0 48 48"><circle cx="24" cy="15" r="9"/><path d="M7,43 C7,32 14,28 24,28 C34,28 41,32 41,43"/></symbol>
    <symbol id="i-people" viewBox="0 0 48 48"><circle cx="18" cy="17" r="7"/><path d="M5,41 C5,32 10,29 18,29 C26,29 31,32 31,41"/><circle cx="34" cy="14" r="6"/><path d="M33,25 C40,25 44,29 44,36"/></symbol>
    <symbol id="i-ai" viewBox="0 0 48 48"><rect x="8" y="14" width="32" height="27" rx="8"/><path d="M24,14 V7 M16,33 H32"/><circle cx="24" cy="6" r="2"/><circle cx="17" cy="25" r="2.5"/><circle cx="31" cy="25" r="2.5"/></symbol>
    <symbol id="i-doc" viewBox="0 0 48 48"><path d="M11,5 H29 L38,14 V43 H11 Z M29,5 V14 H38 M17,23 H32 M17,30 H32 M17,37 H26"/></symbol>
    <symbol id="i-folder" viewBox="0 0 48 48"><path d="M5,11 H19 L23,16 H43 V39 H5 Z"/></symbol>
    <symbol id="i-mail" viewBox="0 0 48 48"><rect x="5" y="11" width="38" height="27" rx="3"/><path d="M6,13 L24,27 L42,13"/></symbol>
    <symbol id="i-chat" viewBox="0 0 48 48"><path d="M6,9 H42 V34 H22 L12,42 V34 H6 Z M14,18 H34 M14,25 H27"/></symbol>
    <symbol id="i-money" viewBox="0 0 48 48"><circle cx="24" cy="24" r="19"/><path d="M16,14 L24,24 L32,14 M24,24 V36 M17,25 H31 M17,31 H31"/></symbol>
    <symbol id="i-calendar" viewBox="0 0 48 48"><rect x="6" y="10" width="36" height="32" rx="4"/><path d="M6,20 H42 M15,5 V14 M33,5 V14"/></symbol>
    <symbol id="i-clock" viewBox="0 0 48 48"><circle cx="24" cy="24" r="19"/><path d="M24,13 V24 L32,29"/></symbol>
    <symbol id="i-moon" viewBox="0 0 48 48"><path d="M31,6 C16,8 9,20 13,31 C17,42 31,46 41,36 C27,37 20,21 31,6 Z"/></symbol>
    <symbol id="i-search" viewBox="0 0 48 48"><circle cx="20" cy="20" r="13"/><path d="M30,30 L42,42"/></symbol>
    <symbol id="i-check" viewBox="0 0 48 48"><circle cx="24" cy="24" r="19"/><path d="M15,25 L22,32 L34,17"/></symbol>
    <symbol id="i-warn" viewBox="0 0 48 48"><path d="M24,6 L44,41 H4 Z M24,19 V29 M24,35 V36"/></symbol>
    <symbol id="i-lock" viewBox="0 0 48 48"><rect x="9" y="21" width="30" height="22" rx="4"/><path d="M15,21 V15 C15,3 33,3 33,15 V21 M24,29 V35"/></symbol>
    <symbol id="i-send" viewBox="0 0 48 48"><path d="M5,22 L43,6 L32,42 L23,29 Z M23,29 L43,6"/></symbol>
  </defs>

  <!-- 線を先に描き、箱を後に重ねる。直角の折れ線（角の丸み12）で、斜めの線は使わない -->
  <path class="link" d="M196,220 H244 Q256,220 256,208 V108 Q256,96 268,96 H334"/>
  <path class="link" d="M196,220 H244 Q256,220 256,232 V332 Q256,344 268,344 H334"/>
  <path class="link" d="M536,96 H584 Q596,96 596,108 V176 Q596,188 608,188 H638"/>
  <path class="link" d="M536,344 H584 Q596,344 596,332 V264 Q596,252 608,252 H638"/>
  <path class="main-link" d="M804,220 H850"/>

  <rect class="card" x="16" y="140" width="180" height="160" rx="16"/>
  <use href="#i-money" x="78" y="164" width="56" height="56" class="icon"/>
  <text class="name" x="106" y="254">未入金</text>
  <text class="sub" x="106" y="278">支払い履歴を見る</text>

  <rect class="cool" x="340" y="24" width="196" height="144" rx="16"/>
  <use href="#i-mail" x="410" y="40" width="56" height="56" class="icon calm"/>
  <text class="name" x="438" y="128">やんわり</text>
  <text class="sub" x="438" y="152">お忘れでは？</text>

  <rect class="card" x="340" y="272" width="196" height="144" rx="16"/>
  <use href="#i-warn" x="410" y="288" width="56" height="56" class="icon on"/>
  <text class="name" x="438" y="376">はっきり</text>
  <text class="sub" x="438" y="400">期日を明記</text>

  <!-- 分岐の条件は線の上の札に書く。凡例に逃がさない -->
  <rect class="pill" x="208" y="124" width="96" height="30" rx="15"/><text class="tag" x="256" y="144">いつも期日</text>
  <rect class="pill" x="208" y="286" width="96" height="30" rx="15"/><text class="tag" x="256" y="306">遅れがち</text>

  <!-- 主役は1つだけ（focal）。人の関門のような、いちばん伝えたい所に使う -->
  <rect class="focal" x="644" y="130" width="160" height="180" rx="16"/>
  <use href="#i-person" x="692" y="152" width="64" height="64" class="icon on"/>
  <text class="name" x="724" y="252">人が確認</text>
  <text class="sub" x="724" y="278">OKまで送らない</text>

  <rect class="card" x="856" y="170" width="88" height="100" rx="16"/>
  <use href="#i-send" x="876" y="184" width="48" height="48" class="icon"/>
  <text class="name" x="900" y="258">送信</text>
</svg>
</div>
</main>
</body>
</html>
```
