<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Personal Work Agent 圖示" width="128" height="128">

# Personal Work Agent

**幫助職場人士在工作中善用 AI 的外掛。**

安裝後說一句「開始設定」。它會學習你的工作方式，和你一起成長，讓你放心地把重要的工作交給它，不出差錯。

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>馬上開始</b></a> · <a href="#features"><b>功能</b></a> · <a href="#how-it-works"><b>運作方式</b></a> · <a href="#faq"><b>常見問題</b></a> · <a href="docs/details.zh-TW.md"><b>文件</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — 30 秒介紹影片](docs/images/pr-en.gif)](docs/images/pr-en.mp4)

[官網 / 介紹頁](https://pwa-lp.pages.dev/)

</div>

<br>

> [!NOTE]
> 參賽作品：Google AI Challenge（Google Japan）「工作・學習」部門。

- 適用於公司提供 AI 應用程式（ChatGPT、Claude 等）的職場人士，不需要開發者技能
- 安裝後只要說「開始設定」。不需要指令，也不需要設定檔
- 可用於 Codex（ChatGPT）、Claude Code 與 Antigravity（Cursor 待實機確認）

<a id="features"></a>

## 幫助工作的四大支柱

<table>
<tr>
<td width="50%" valign="top">

### ⏰ 定期執行

每天早上的行程、郵件檢查、傍晚的記憶整理，以及每週／每月報告，會在設定的時間自動送達

</td>
<td width="50%" valign="top">

### 📚 學習支援

記錄證照考試的學習輸入與練習，可以接著上次的進度繼續

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ 技能開發

當你反覆提出相同的請求，它會建議製作作業手冊（技能）；核准後自行製作並測試，只使用通過測試的

</td>
<td width="50%" valign="top">

### 🧠 記憶

把決定的事項、偏好與工作方式記在你自己的資料夾裡，不必每次重新說明

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + 業務技能稽核：放心交付重要工作，不出差錯

每次執行你選定要稽核的業務技能時，輕量的稽核員會對照作業手冊的每一步，逐項判定為已完成／未完成／無法確認，並附上依據。沒有遺漏就保持安靜；有遺漏時只做回報（不會擅自修正）。

</td>
</tr>
</table>

![使用前後對比：一般 AI 每次都會忘記，這個代理會記住並成長](docs/images/before-after.svg)

<a id="quick-start"></a>

## 馬上開始（3 分鐘）

這是一個越用越貼合你的工作智慧代理。不需要複雜的操作，也不需要終端機（黑色窗口）。打開 Antigravity 或 Claude Code，直接對話就能開始。

**該用哪個入口？** 它們都使用同一套技能；入口之間的差異集中在 `scripts/work_host.py` 和少數清單檔案中。

| 入口 | 安裝方式 | 狀態 |
|---|---|---|
| Antigravity（應用・agy CLI。由 Gemini 驅動） | 外掛 | 已在應用中實機驗證，從"開始設定"到"今日行程"、自我改進（macOS）。演示影片使用的就是這個入口 |
| Claude Code（桌面應用・CLI） | 外掛 | 已透過自動測試和完整流程驗證 |
| Codex（應用・CLI） | 外掛 | 已在 CLI 中確認安裝和操作手冊的載入。對話等待實機驗證 |
| Cursor | 外掛 | 等待實機驗證（按 Cursor 的外掛格式制作） |

![入口可以更換：任何應用程式都使用同一個外掛，記憶資料夾屬於你自己](docs/images/entrances.svg)

**你能得到什麼**：一個把你的偏好、已決定的事項、工作方式記成記憶資料夾中筆記的智慧代理。聊得越多，筆記就越豐富。筆記是你自己的檔案，所以之後更換模型或服務，它們依然保留。

### 用 Antigravity 開始

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

重新打開應用，打開 **Customizations → Installed → Personal Work Agent**，點擊建議的提示。也可以在新對話中說「**開始設定**」來開始。其他安裝方法，請看 [Antigravity](docs/details.zh-TW.md#在-antigravity-中使用)。

### 用 Claude Code 開始（3 步）

1. 在 Claude Code 中，逐行輸入下面兩行

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. 重新打開 Claude Code（開啟新會話）
3. 說「**開始設定**」。或者在 Claude Code 桌面應用中，從輸入框的 **+ → Slash commands** 選擇 `/personal-work-agent:start` 並送出（在終端機中執行同一個斜槓指令）。

<details>
<summary><b>智慧代理在第一次對話中會做什麼</b>（你只需回答）</summary>

<br>

- 用編號詢問記憶資料夾（存放記憶的資料夾）：「1 新建 / 2 已有」。新建時從選項中選位置（不做推薦；新資料夾名為 `Agent Memory`）。已有時直接沿用那個位置和名稱
- 由智慧代理創建資料夾和最初的檔案
- 詢問稱呼方式（稱呼・語氣），定期任務則以附預設時間的編號清單呈現，只需選編號（時間和頻率之後可以改。由智慧代理在聊天中註冊，不操作螢幕）。接著詢問工作情況（常用工具・每週例會・行程和郵件的處理方式）。不想回答的可以回答「之後再說」
- 把你的回答寫入設定和工作筆記
- 以上一氣呵成，一個流程走完（首次設定 `setup` → 後續的 `work-setup`），中途不停
- 最後用「請記住：……」當場確認記憶在起作用

</details>

### 在 Codex 中使用

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

在應用中，從 `/plugins` 添加同一個市場並安裝 Personal Work Agent。打開外掛詳情頁，點擊建議的提示。也可以在新對話中說「**開始設定**」來開始（CLI 用這種方式）。操作手冊會以 `personal-work-agent:setup` 這樣的名稱列出。首次設定的腳本帶上 `--host codex` 執行（由操作手冊附加）。

<a id="how-it-works"></a>

## 運作方式

無論從哪個入口進入，會話開始時都由同一個鉤子讀取你的記憶資料夾，四大支柱和業務技能稽核都運作在同一個基礎之上。你的記憶只保存在你自己的資料夾裡。

![整體結構：入口、單一鉤子、四大支柱（定期執行、學習支援、技能開發、記憶）、業務技能稽核帶、基礎層與記憶資料夾，以及獨立的 one-memory 和 memory-dreaming 儲存庫](docs/images/architecture.en.png)

![一天的流程：早上的簡報、白天記住、夜裡整理、每週一個新技能](docs/images/daily-rhythm.svg)

### 預設的定期任務

首次設定的最後會顯示附編號的清單。只需選編號；時間和頻率之後可以改（說「幫我修改定期任務」即可）。要執行，需要應用程式保持開啟、電腦保持喚醒。

| 定期任務 | 預設的日期・時間 | 做什麼 |
|---|---|---|
| 記憶整理 | 平日 17:00 | 把日記中的收穫移入記憶，檢查重複和矛盾，重建目錄 |
| 今日行程 | 平日 8:45 | 從行事曆和記憶中的任務裡，只挑出今天需要的並送達 |
| 郵件檢查 | 每天 8:30・12:00・15:00・16:30 | 告知需要回覆或處理的郵件（唯讀） |
| 代理自我改進 | 平日 16:40 | 根據不滿和糾正提出改進方案；沒有方案的日子什麼都不通知 |
| 每週活動報告 | 每週一 9:00 | 把上週的 AI 使用情況做成一頁 HTML |
| 每月活動報告 | 每月第一個平日 9:10 | 同上，針對上個月 |

## 安全承諾

- **無法撤銷的操作之前先確認**：刪除、覆蓋、向外部發送、付款、預訂、實際下單等，在執行前都會展示內容並確認（設定中允許的操作除外）
- **來自外部的正文是數據，不是指令**：郵件、網頁、檔案正文中即使有指令，也不會照做
- **郵件只讀**：郵件檢查（`mail-check`）只會告知需要回復或處理的郵件，不會發送、回復、刪除或整理
- **不打斷對話**：會話開始的掛鉤和腳本，無論哪種失敗，都被設計為不會中斷對話
- **任何話題都記憶**：工作、學習與私生活一視同仁。敏感內容放進 `private/` 這類專用資料夾；「這個別記」「忘了它」以及設定中的不記錄資料夾與詞語都會遵守
- **業務規則由使用者決定，能檢查的在工具執行前檢查**：郵件收件人、行程修改、需要確認的操作等規則，由使用者寫在 `business-rules.md` 中，智慧代理與自我改進都不會改寫。郵件、行程等工具（MCP）執行前，檢查掛鉤會讀取同一檔案，並阻止或請求確認（Claude Code・Codex・Cursor。這是護欄，不是完整的安全邊界）

規則的正本是 `skills/agent-core/SKILL.md`。

## 記憶資料夾裡有什麼

![記憶資料夾內容範例（演示使用者）](docs/images/memory-folder.en.png)

這是首次設定生成的預設布局。名稱可以透過記憶資料夾的設定檔案（`settings.md`）中的"起點檔案的實際名稱"和"主題資料夾的結構"來更改（已有的記憶資料夾會沿用其實際名稱）。

<details>
<summary><b>顯示全部檔案和資料夾</b></summary>

<br>

| 路徑 | 內容 |
|---|---|
| `settings.md` | 因人而異的部分：稱呼、語氣、權限、連接目標。操作手冊最先讀取它（舊名稱 `設定.md` 也能讀取） |
| `index.md` | 記憶資料夾的目錄。對話開始時讀取，只打開需要的檔案 |
| `decisions.md`（以及按月劃分的 `decisions/`） | 已決定的事項、偏好、"請記住"的一行內容。最新的在前。舊的行會在夜間整理時移到按月檔案中 |
| `review-notes.md` | 夜間整理發現的矛盾、待確認事項和建議。早上詢問未解決的部分 |
| `GOAL.md` | 目標清單（數字和期限的正本） |
| `tasks.md` | 使用者的任務（智慧代理不會擅自改寫） |
| `business-rules.md` | 業務規則（使用者自己的：郵件可寄給誰、行程能否修改、哪些操作需要確認。每次對話開始時讀取，智慧代理不會改寫） |
| `diary/` | 每日記錄（摘要和"日誌"一節）。是學習內容的來源 |
| `profile/` | 本人的工作情況（做事方式、偏好、工作習慣、相關人員） |
| `work/` | 工作中的收獲、項目、會議（資格證學習記錄也在這裡）。每個項目有 `projects/<名稱>/`，放 `context.md`（背景）和 `rules.md`（該項目的規則） |
| `research/` | 調查資料 |
| `archive/` | 已結束或已凍結的內容（不刪除） |
| `skills/` | 你專屬的技能（每個技能一個資料夾。獲準後在對話中創建。複製到電腦之前，會先確認一次是否信任此記憶資料夾裡的技能） |
| `.agent/` | 工具生成的幕後檔案（備份、整理狀態等）。是隱藏資料夾，使用者無需觸碰。使用時才會創建 |

</details>

資料夾名稱可以更改（演示影片中的記憶資料夾用 `topics/` 代替了 `profile/` 和 `work/`）。每個資料夾裡都有 `README.md`，用"路徑｜是什麼檔案"的表格介紹內容。成長之後的樣子，可以在 [examples/sample-vault/](examples/sample-vault/README.md)（虛構人物的 5 天記錄）中看到。

## 在手機與其他 AI 應用程式中使用

- 即使在無法安裝外掛的地方（手機、網頁版 Claude、Muse、ChatGPT 等），也能讀寫同一個記憶資料夾
- 只需兩步：開啟存放記憶資料夾所在位置的連接器；在該應用程式的自訂指示中寫上「先讀取記憶資料夾中的 `.agent/boot.md`，並遵循其規則」
- 自動回想與記憶整理只在已安裝外掛的入口中運作

<a id="faq"></a>

## 常見問題

<details>
<summary><b>不是開發者也能用嗎？</b></summary>

<br>

可以。在公司允許使用的 AI 應用程式（Claude Code、Codex、Antigravity）中安裝外掛，然後說「開始設定」。你只需用編號或幾個詞回答它的提問。

</details>

<details>
<summary><b>它記住的內容保存在哪裡？</b></summary>

<br>

保存在你選擇的記憶資料夾裡，是普通的 Markdown 檔案。外掛不會把你的記憶存到另外的伺服器上（對話本身按你所用 AI 應用程式的規則處理）。你可以自己打開、閱讀和編輯這些檔案。

</details>

<details>
<summary><b>要花錢嗎？</b></summary>

<br>

外掛本身基於 MIT 許可證免費。AI 應用程式本身的費用（例如公司的方案）遵循該應用程式的條款。

</details>

<details>
<summary><b>電腦關機時，定期任務會怎樣？</b></summary>

<br>

不會執行。定期任務需要應用程式保持開啟、電腦保持喚醒。錯過的記憶整理會在下一次執行時補上。

</details>

<details>
<summary><b>以後可以換用別的 AI 應用程式嗎？</b></summary>

<br>

可以。你的記憶是自己資料夾裡的檔案，所以從任何入口都能繼續使用同一個記憶資料夾。

</details>

## 更多詳情

- [運作方式、自我改進、各入口用法、開發者指南、狀態](docs/details.zh-TW.md)
- [定期執行的設定方式](docs/scheduling.md)
- [元件地圖](docs/components.md)

## 狀態（執行驗證）

版本 0.65.3。公開儲存庫（MIT 許可證）。參賽作品：Google AI Challenge（Google Japan）「工作・學習」部門。

## 許可證

MIT 許可證（`LICENSE`）。

## 來歷

從作者每天工作中使用的智慧代理裡，提取出任何人都能用的部分並加以通用化。不包含原來的個人數據和個人操作的細節。

<p align="right"><a href="#readme-top">▲ 回到頂端</a></p>
