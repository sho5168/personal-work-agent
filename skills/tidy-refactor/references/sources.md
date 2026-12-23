# 出典と批判

原文の確認日：2026-12-09。引用は原文のまま、説明は要約。

## 一次資料

### M. D. McIlroy, E. N. Pinson, B. A. Tague, "UNIX Time-Sharing System: Foreword", *Bell System Technical Journal* 57(6), 1978, pp.1899–1904
UNIX の作り手・使い手の間で広まった4つの格言（「Style」の節）。このスキルの土台。
1. "Make each program do one thing well. To do a new job, build afresh rather than complicate old programs by adding new "features.""
2. "Expect the output of every program to become the input to another, as yet unknown, program. Don't clutter output with extraneous information. Avoid stringently columnar or binary input formats. Don't insist on interactive input."
3. "Design and build software, even operating systems, to be tried early, ideally within weeks. Don't hesitate to throw away the clumsy parts and rebuild them."
4. "Use tools in preference to unskilled help to lighten a programming task, even if you have to detour to build the tools and expect to throw some of them out after you've finished using them."
- 原本スキャン: https://archive.org/details/bstj57-6-1899
- 本文: https://danluu.com/mcilroy-unix/

→ スキルでの使い方：1＝何でも屋の分割、2＝出力の約束と静かな出力、3＝段階に分けた変更、4＝境界テストや移行の道具を作る。

### P. H. Salus, *A Quarter Century of UNIX*, Addison-Wesley, 1994（McIlroy の要約）
"This is the Unix philosophy: Write programs that do one thing and do it well. Write programs to work together. Write programs to handle text streams, because that is a universal interface."
（Raymond 第1章に引用あり）

### R. Pike, "Notes on Programming in C", 1989（1987 年の Princeton の講義配布資料が元）
複雑さの節の規則（要約）：
- Rule 1–2：どこが遅いかは予測できない。測るまで速さのために調整しない。
- Rule 3–4：n は大抵小さい。凝ったアルゴリズムは遅く、バグも多い。単純なアルゴリズムと単純なデータ構造を使う。
- Rule 5："Data dominates." 正しいデータ構造を選べば、アルゴリズムは自明になる。
- Rule 6："There is no Rule 6."
- 本文: https://www.cs.princeton.edu/courses/archive/spr01/cs217/pike.html

→ 原則5（測ってから）と、規則をデータに寄せる設計の根拠。

### B. W. Kernighan, R. Pike, "Program Design in the UNIX Environment", *AT&T Bell Laboratories Technical Journal* 63(8), 1984（通称 "cat -v Considered Harmful"）
`cat` に表示用のオプション（`-v` など）が足されていく例を使い、「特別な場合の処理は既存の道具に足さず、別の道具にすべき」と論じる。機能を足すたびに道具の役目がぼやける問題の古典的な指摘。
- 本文PDF: https://www.ratfactor.com/papers/unix_prog_design.pdf
- 同著者 *The UNIX Programming Environment*（1984）、*The Practice of Programming*（1999、第4章「Interfaces」：実装を隠す・小さく直交した基本操作・どこでも同じやり方）

→ 「既存の道具にオプションを足す前に、別部品にできないか」の判断基準。

### M. Gancarz, *The UNIX Philosophy*, Digital Press, 1995（2003 年に *Linux and the Unix Philosophy* として改訂）
9つの主要な教え：Small is beautiful／Make each program do one thing well／Build a prototype as soon as possible／Choose portability over efficiency／Store data in flat text files／Use software leverage to your advantage／Use shell scripts to increase leverage and portability／Avoid captive user interfaces／Make every program a filter。
→ 「対話を強いる入口を作らない（captive UI を避ける）」は、他のプログラムから非対話で呼べる入口設計（機械可読の出力・終了コード）に効く。

### E. S. Raymond, *The Art of Unix Programming*, Addison-Wesley, 2003, 第1章 "Basics of the Unix Philosophy"
17の規則（原文の1行要約）：
- Modularity: Write simple parts connected by clean interfaces.
- Clarity: Clarity is better than cleverness.
- Composition: Design programs to be connected to other programs.
- Separation: Separate policy from mechanism; separate interfaces from engines.
- Simplicity: Design for simplicity; add complexity only where you must.
- Parsimony: Write a big program only when it is clear by demonstration that nothing else will do.
- Transparency: Design for visibility to make inspection and debugging easier.
- Robustness: Robustness is the child of transparency and simplicity.
- Representation: Fold knowledge into data so program logic can be stupid and robust.
- Least Surprise: In interface design, always do the least surprising thing.
- Silence: When a program has nothing surprising to say, it should say nothing.
- Repair: When you must fail, fail noisily and as soon as possible.
- Economy: Programmer time is expensive; conserve it in preference to machine time.
- Generation: Avoid hand-hacking; write programs to write programs when you can.
- Optimization: Prototype before polishing. Get it working before you optimize it.
- Diversity: Distrust all claims for "one true way".
- Extensibility: Design for the future, because it will be here sooner than you think.
- 本文: http://www.catb.org/~esr/writings/taoup/html/ch01s06.html （ミラー: https://cscie2x.dce.harvard.edu/hw/ch01s06.html）

→ 対応：Modularity/Composition＝境界の明文化と出力の約束、Separation/Representation＝規則のデータ化、Generation＝文書の自動生成、Least Surprise＝旧い名前の転送、Repair＝撤去した入口は案内＋非0終了、Extensibility＝データ形式の版と移行。

## 批判と限界（スキルの原則6・安全策の根拠）

- **R. P. Gabriel, "Lisp: Good News, Bad News, How to Win Big"（1989–91）の「Worse is Better」節**：UNIX/C 流は実装の単純さを正しさ・完全さより優先する、と特徴づけた（半ば戯画として）。→ 単純さのために正しさ（データ保全・移行）を削らない。https://www.dreamsongs.com/WorseIsBetter.html
- **S. Garfinkel, D. Weise, S. Strassmann (eds.), *The UNIX-HATERS Handbook*, IDG, 1994**：型の無いテキストの受け渡し、道具ごとに不揃いなオプションや出力形式への批判。→ 機械が読む出力には、構造と版を持たせる理由。
- **D. Luu, "The growth of command line options, 1979-Present"（2020）**：`ls` のオプションは v7 (1979) の 11 個から Ubuntu 17 (2017) の 58 個へ増え、減ることはなかった。「1つのことをうまく」は放っておくと守られない。→ 境界テストで機械的に守らせる理由。https://danluu.com/cli-complexity/
- **J. Ousterhout, *A Philosophy of Software Design*, 2018**：インターフェースの割に機能の少ない「浅いモジュール」は複雑さを増やす。→ 分けすぎない（原則6）。
- **Hyrum's Law**（H. Wright）："With a sufficient number of users of an API, it does not matter what you promise in the contract: all observable behaviors of your system will be depended on by somebody." → 出力・終了コード・旧い名前は暗黙の契約。シムと互換一覧で守る。https://www.hyrumslaw.com/

## 手法の補助資料（UNIX 以外）

- M. Fowler, *Refactoring*（第2版, 2018）：振る舞いを変えない小さな変更の積み重ね。→ 「移動だけの差分」。
- M. Fowler, "StranglerFigApplication"（2004）：旧い入口を残したまま新しい部品へ少しずつ置き換える。→ シム→撤去の段取り。https://martinfowler.com/bliki/StranglerFigApplication.html
- M. Feathers, *Working Effectively with Legacy Code*（2004）：変更前に現状の振る舞いを固定する characterization test。→ テストが薄いリポジトリで、構造を変える前に足すテスト。

