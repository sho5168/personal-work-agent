# 図の描き方（コードを使わない）

定期実行など、コードを実行しないときに、週次活動レポートの図（左が予定表、右が円グラフ）を HTML の文章として直接書く。プログラムは作らない・動かさない。下の雛形を写し、`{…}` の所と、繰り返しの行だけを差し替える。数値は表で数えたものをそのまま使い、図のために数え直さない。

## 雛形

```
<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>週次活動レポート {開始の月日}〜{終わりの月日}</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--sub:#555b66;--line:#d5d9e0;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--bg:#16181d;--fg:#e8e8e8;--sub:#a9b0bc;--line:#343a46}}
body{background:var(--bg);color:var(--fg);font-family:"Hiragino Sans","Noto Sans CJK JP",Meiryo,sans-serif;margin:0;padding:20px 16px}
main{max-width:1100px;margin:0 auto}
svg{display:block;width:100%;height:auto}
text{fill:var(--fg);font-size:12px}
.sub{fill:var(--sub)}
.ev text{fill:#fff;font-size:11px}
line{stroke:var(--line)}
circle{fill:none;stroke-width:42}
</style></head><body><main>
<h1>週次活動レポート {開始の月日}〜{終わりの月日}</h1>
<p>合計 {合計}。いちばん多いのは「{分類}」（{時間}、{割合}%）です。</p>
<svg viewBox="0 0 1100 {高さ}" role="img" aria-label="AIを使った時間">
<!-- 時刻の線：時ごとに1組 -->
<line x1="52" y1="{y}" x2="660" y2="{y}"/><text class="sub" x="46" y="{y+4}" text-anchor="end">{時}:00</text>
<!-- 日の見出し：日ごとに1組 -->
<text x="{中央x}" y="28" text-anchor="middle">{曜日}</text><text class="sub" x="{中央x}" y="44" text-anchor="middle">{月/日}</text>
<line x1="{左x}" y1="12" x2="{左x}" y2="{下端}"/>
<!-- 帯：1本ごとに1組 -->
<g class="ev"><title>{題} {始}〜{終} {分類}</title><rect x="{x}" y="{y}" width="{幅}" height="{長さ}" rx="4" fill="{色}"/><text x="{x+4}" y="{y+12}">{短い題}</text></g>
<!-- 円グラフ：分類ごとに1つ -->
<circle cx="884" cy="182" r="91" pathLength="100" stroke="{色}" stroke-dasharray="{割合} {100-割合}" stroke-dashoffset="-{前の分類までの割合の合計}" transform="rotate(-90 884 182)"/>
<text class="sub" x="884" y="174" text-anchor="middle">合計</text><text x="884" y="202" text-anchor="middle" style="font-size:22px;font-weight:700">{合計}</text>
<!-- 凡例：分類ごとに1組 -->
<rect x="694" y="{凡例y-12}" width="14" height="14" rx="3" fill="{色}"/><text x="716" y="{凡例y}" style="font-size:15px">{分類}</text><text class="sub" x="1090" y="{凡例y}" text-anchor="end">{時間}　{割合}%</text>
</svg>
<p class="sub">会話の中身は入れず、題は短く切ってあります。仕事と学びだけを数えています。</p>
</main></body></html>
```

## 置き方の計算

- 時刻の範囲：既定は 8時〜20時。それより早い・遅い行があれば、早いほうは時を切り捨て、遅いほうは切り上げて広げる（例: 22:15 なら 23時まで）
- 縦の位置は、1分が 1px：`y = 52 + (その時刻の分 − 開始の時 × 60)`。長さは分の数（3未満なら 3）。下端は `52 + (終了の時 − 開始の時) × 60`
- 横の位置：日の列は左から順に0番。列の幅は、7日なら 86、8日（金曜17時区切り）なら 76。列の左x は `52 + 列の幅 × 番号`、中央x は 左x + 幅の半分、帯の x は 左x + 2、帯の幅は 列の幅 − 5
- 8日のとき、最初の金曜は17時より後、最後の金曜は17時より前の行だけを描く（表と同じ）
- 同じ日に時間が重なる帯だけを横に並べる。幅は 帯の幅 ÷ 重なる本数（小数は切り捨て）、x は 帯の x + その幅 × 順番（0から、始まりの早い順）。重ならない帯の幅はそのまま
- 右端にも縦の線を1本引く（x = 52 + 列の幅 × 日の数）
- 帯の長さは日記の時刻のまま描く（表の数字は重なりを1回だけ数えるので、重なる帯は長さの合計が表より長くなる）
- 帯の中の文字：長さ14以上の帯だけ。幅に入る字数は、日本語なら 7日で6字、8日で5字（「…」も1字に数える。超える分は切る）。並べて狭くした帯には書かない
- 高さ（viewBox）：`下端 + 12` と `336 + 28 × 分類の数 + 8` の大きいほう
- 割合：分類の分 ÷ 合計の分 × 100 を四捨五入。合計が100にならなければ、いちばん大きい分類で合わせる
- 凡例y：上から `336 + 28 × 番号`。分類は時間の多い順で、円も同じ順。重なりで0分になった分類は、帯は描くが、円と凡例には入れない

## 色

開発 `#1f5fa8`／文章・資料 `#7a3b9a`／調べもの `#0b7a6e`／予定・タスク `#b4530a`／学習 `#2e7d32`／その他 `#5f6b7a`。利用者が足した分類は、順に `#a3264d`・`#00668f`・`#8a6d00`・`#5b3fa0`。

## 守ること

- 題は日記の行の「話題」の頭20字まで。会話の本文は入れない。設定の「禁止語」は書かない。題の `&` `<` `>` は `&amp;` `&lt;` `&gt;` に直す
- `<script>`、外部のファイル・画像・CDN は使わない
