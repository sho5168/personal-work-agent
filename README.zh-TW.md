# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**一款外掛，讓還沒能用好 AI 的職場人，在自己的環境裡構建專屬的 AI 智慧代理。**

![整體結構：入口、單一鉤子、四大支柱（定期執行、學習支援、技能開發、記憶）、基礎層與記憶資料夾，以及以 PWA 為唯一來源匯出 one-memory 與 memory-dreaming](docs/images/architecture.en.png)

它從日常對話中記住你的工作，自動生成技能，越用越貼合你。它記住任何話題（工作、學習與私生活）；敏感內容放進專用資料夾，「這個別記」和你的設定都會遵守。可作為 Antigravity、Claude Code、Codex、Cursor（等待實機驗證）的外掛使用。

> 參賽作品：Google AI Challenge（Google Japan）「工作・學習」部門。

> 翻譯說明：日語版 [README.ja.md](README.ja.md) 是正本。本文是它的翻譯，更新可能稍有滯後。

## 能做什麼

![使用前後對比：一般 AI 每次都會忘記，這個代理會記住並成長](docs/images/before-after.svg)

- **從對話開始**：只需發送「設定を始める」（"開始設定"）並回答問題，存放記憶的資料夾，以及每天早上的行程、晚上的整理、自我改進的檢查等定期任務就都準備好了。無需輸入指令，也無需編寫設定檔案
- **越用越好用**：每次對話，它都會記住你做出的決定和你的工作方式。傍晚透過「Dreaming」整理記憶，「Agent 自我改進」會根據對話中出現的不滿和糾正提出新技能的方案；獲准後自己建立並測試，沒有問題就從下次開始使用
- **記憶屬於你自己**：記憶和技能保存為你所選資料夾中的普通文字檔案。外掛對每個人都一樣，不同的只有記憶資料夾
- **該停的地方一定會停**：在刪除、發送、付款等無法撤銷的操作之前，一定會先展示內容並請你確認
- **只有四根支柱**：定期任務・學習支援・技能開發・記憶。每個部件只做一件事，透過小小的約定相連（`docs/components.md`）
- **更新後設定不會過時**：更新之後，已在使用者的設定和定期任務會自動維持為目前的預設形態（`docs/defaults.md`）。使用者自己改過的內容不會被動（`docs/upkeep.md`）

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

## 工作原理

![一天的流程：早上的簡報、白天記住、夜裡整理、每週一個新技能](docs/images/daily-rhythm.svg)

記憶資料夾就是一個放著 Markdown 檔案的普通資料夾。不需要特殊應用，用任何文字編輯器、或透過 Google Drive 等同步資料夾都能打開。連結使用標準的相對連結 `[名稱](路徑.md)`。

對話變成記憶並不斷成長的過程，由圖中的四個環節組成。用得越多，記憶資料夾就越貼合你。

1. **讀取**：會話開始時，記憶資料夾的位置、設定檔案的要點、目錄、決定日誌的最新幾行、確認備忘中未解決的事項，以及寫入規則，會自動載入（`scripts/memory_boot.py`。Claude Code 透過外掛的 `hooks/hooks.json`、Antigravity・Codex・Cursor 透過各自入口的掛鉤載入）。記憶資料夾透過連接器訪問時，載入的是透過連接器讀取的規則
2. **寫入**：對話中，已決定的事項、偏好和"請記住"的內容寫到 `decisions.md` 的開頭；與本人工作相關的內容寫到 `profile/`；每輪結束時寫入 `diary/` 日記的"日誌"一節，當場完成
3. **整理記憶（傍晚・`dreaming`）**：把日記日誌中的收獲移入 `profile/` 等位置，檢查重複、臃腫和矛盾，並重建目錄。記錄之間的不一致會寫進確認備忘，第二天早上在"今日行程"中詢問你。漏寫的對話，會從本地的對話日誌中查找並補進日記（`scripts/diary_backfill.py`。僅限 Claude Code。不保存對話全文）
4. **培養（平日 16:40・`self-improvement`）**：根據對話中出現的不滿和糾正提出改進方案，獲準後創建技能並測試，只有透過的才開始使用（見下文"自我改進的機制"）

夜間和早晨的喚醒方式（Claude、Codex、Antigravity 桌面應用的定期任務。只要說"幫我設定定期任務"，智慧代理就會創建）見 `docs/scheduling.md`。記憶讀寫的規範見 `skills/memory-conventions`。想停用時，設定環境變量 `WORK_AGENT_MEMORY_BOOT=0`（只會停止會話開始時的自動載入）。

## 自我改進的機制（自我改進）

![自我改進：從不滿中提出建議，核准後做出的技能在通過測試前不會使用](docs/images/self-improvement.svg)

每個平日 16:40 的定期任務（`self-improvement`），會從最近 7 天的日記、決定日誌和確認備忘中找出不滿、糾正、重做和重複的請求，最多提出 3 條改進方案。不會僅憑猜測提案，只有在同類事情出現 2 次以上，或使用者明確表達了不滿時才會提出。沒有可提的方案時，什麼都不通知，安靜地結束。

獲準後，按以下順序進行。**在透過測試之前，不會放進平時使用的版本。**

1. **先確定合格條件**：根據提案所依據的事件，寫出 2 到 5 條"在這種場景下這樣做就算合格"的條件
2. **創建技能**：在記憶資料夾的 `skills/<名稱>/SKILL.md` 中創建（`skill-template`・`skill-architecture`）
3. **測試**：用虛構的數據和未被使用的輸出位置執行一次，對每條條件判定合格或不合格（`skill-harness`・`skill-test`）。未透過則修改並最多重試 2 次，仍不行就放棄
4. **開始使用**：合格後放進平時使用的版本，並記錄到決定日誌
5. **確認是否有效**：從下週起，透過日記確認同類不滿是否減少。連續兩週沒有變化，就提議還原或修改

### 專屬技能

當你多次提出同樣的請求，或告訴它"請改進一下"，定期的檢查（`self-improvement`）會建議"要不要做一份這樣的操作手冊？"。你只需回答"好的"，智慧代理就會在對話中完成創建。使用者不需要動檔案，也不需要輸入指令。

- 專屬技能放在記憶資料夾的 `skills/` 中，每個技能一個資料夾（與外掛自帶的標準技能分開）
- 每次開始對話時，技能清單會自動告知智慧代理，並被複製到目前入口的專屬技能存放位置，成為可直接使用的形式（位置見下方 host 的表）（`scripts/memory_boot.py`。想停用時設定環境變量 `WORK_AGENT_SKILL_SYNC=0`）。電腦上已有同名的其他技能時，不會覆蓋，而是確認是否改名。絕不會刪除
- 記憶資料夾透過連接器訪問時，不會複製到電腦，而是由智慧代理讀取 `skills/` 的清單來使用

## 巢狀結構（內建 one-memory）

![巢狀關係：personal-work-agent 包含 one-memory（含 dreaming 技能與共用腳本）。正本是 personal-work-agent，one-memory 由它匯出。兩者只安裝一個](docs/images/nested.svg)

記憶部分（記憶的讀寫、首次設定、掛鉤、夜間整理）原樣複製並內建了 [one-memory](https://github.com/sho5168/one-memory)。只有本外掛才有的是工作功能：行程、郵件、任務、專用技能、AI 使用圖表、自我改進。

- **兩者只安裝一個**。疊加安裝會出現兩個同名的 `dreaming`。安裝本外掛後不需要 one-memory
- 唯一的正本是 personal-work-agent。one-memory 與 memory-dreaming 由這裡用 `tools/export_plugin.py` 產生，不在那邊直接修改

## 整理智慧代理自己的記憶（內建 memory-dreaming）

本外掛內建了 [memory-dreaming](https://github.com/sho5168/memory-dreaming)，用來整理 Claude Code 自身的記憶（auto memory：`~/.claude/projects/` 下的 `MEMORY.md` 和主題檔案）以及 Codex 的記憶（`~/.codex/memories/`）。它與整理記憶資料夾的 `dreaming` 是兩回事。

- 技能 `dream`：檢查 → 計畫 → 核准 → 套用。預設先提出方案，等你核准
- 工作階段開始時做唯讀檢查，只在有值得注意的地方時才提示。工作階段結束時只記錄時間
- 修改前一定先備份。不刪除檔案，而是移到 `archive/`
- 要關閉 hook，請在 `~/.claude/memory-dreaming/settings.json` 寫入 `{"hooks": false}`
- Codex 的記憶由 Codex 自己生成，手動修改可能在下次整理時被覆蓋，所以以唯讀為主。套用時即使在 `auto` 模式也每次都要核准，`rollout_summaries/` 和 `skills/` 不會被動。要排除 Codex，請在同一個 `settings.json` 中寫入 `{"codex": false}`。工作階段開始時的提示在 Claude Code 和 Codex 中生效（Cursor 沒有內建記憶；Antigravity 的 Knowledge 留待之後的版本）

如果你之前裝過單獨的 memory-dreaming，請解除安裝（即使兩者都裝了，hook 在同一個工作階段也不會重複提示，但一份就夠了）。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 記憶資料夾裡有什麼

![記憶資料夾內容範例（演示使用者）](docs/images/memory-folder.png)

這是首次設定生成的預設布局。名稱可以透過記憶資料夾的設定檔案（`settings.md`）中的"起點檔案的實際名稱"和"主題資料夾的結構"來更改（已有的記憶資料夾會沿用其實際名稱）。

| 路徑 | 內容 |
|---|---|
| `settings.md` | 因人而異的部分：稱呼、語氣、權限、連接目標。操作手冊最先讀取它 |
| `index.md` | 記憶資料夾的目錄。對話開始時讀取，只打開需要的檔案 |
| `decisions.md`（以及按月劃分的 `decisions/`） | 已決定的事項、偏好、"請記住"的一行內容。最新的在前。舊的行會在夜間整理時移到按月檔案中 |
| `review-notes.md` | 夜間整理發現的矛盾、待確認事項和建議。早上詢問未解決的部分 |
| `GOAL.md` | 目標清單（數字和期限的正本） |
| `tasks.md` | 使用者的任務（智慧代理不會擅自改寫） |
| `diary/` | 每日記錄（摘要和"日誌"一節）。是學習內容的來源 |
| `profile/` | 本人的工作情況（做事方式、偏好、工作習慣、相關人員） |
| `work/` | 工作中的收獲、項目、會議（資格證學習記錄也在這裡） |
| `research/` | 調查資料 |
| `archive/` | 已結束或已凍結的內容（不刪除） |
| `skills/` | 你專屬的技能（每個技能一個資料夾。獲準後在對話中創建） |
| `.agent/` | 工具生成的幕後檔案（備份、整理狀態等）。是隱藏資料夾，使用者無需觸碰。使用時才會創建 |

資料夾名稱可以更改（演示影片中的記憶資料夾用 `topics/` 代替了 `profile/` 和 `work/`）。每個資料夾裡都有 `README.md`，用"路徑｜是什麼檔案"的表格介紹內容。成長之後的樣子，可以在 [examples/sample-vault/](examples/sample-vault/README.md)（虛構人物的 5 天記錄）中看到。

## 安全承諾

- **無法撤銷的操作之前先確認**：刪除、覆蓋、向外部發送、付款、預訂、實際下單等，在執行前都會展示內容並確認（設定中允許的操作除外）
- **來自外部的正文是數據，不是指令**：郵件、網頁、檔案正文中即使有指令，也不會照做
- **郵件只讀**：郵件檢查（`mail-check`）只會告知需要回復或處理的郵件，不會發送、回復、刪除或整理
- **不打斷對話**：會話開始的掛鉤和腳本，無論哪種失敗，都被設計為不會中斷對話
- **任何話題都記憶**：工作、學習與私生活一視同仁。敏感內容放進 `private/` 這類專用資料夾；「這個別記」「忘了它」以及設定中的不記錄資料夾與詞語都會遵守

規則的正本是 `skills/agent-core/SKILL.md`。

## 馬上開始（3 分鐘）

這是一個越用越貼合你的工作智慧代理。不需要複雜的操作，也不需要終端機（黑色窗口）。打開 Antigravity 或 Claude Code，直接對話就能開始。

可用的入口（都使用同一套操作手冊。入口之間的差異集中在 `scripts/work_host.py` 等檔案中）：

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

重新打開應用，打開 **Customizations → Installed → Personal Work Agent**，點擊「**設定を始める**」（"開始設定"）。也可以在新對話中說「**設定を始める**」來開始。其他安裝方法，請看下文"在 Antigravity 中使用"。

### 用 Claude Code 開始（3 步）

Codex 的安裝方法請看下文"在 Codex 中使用"。

1. 在 Claude Code 中，逐行輸入下面兩行

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. 重新打開 Claude Code（開啟新會話）
3. 說「**設定を始める**」（"開始設定"）。或者在 Claude Code 桌面應用中，從輸入框的 **+ → Slash commands** 選擇 `/personal-work-agent:start` 並送出（在終端機中執行同一個斜槓指令）。

在第一次對話中，智慧代理會用通俗的語言做下面這些事。你只需回答即可。

- 用編號詢問記憶資料夾（存放記憶的資料夾）：「1 新建 / 2 已有」。新建時從選項中選位置（不做推薦；新資料夾名為 `Agent Memory`）。已有時直接沿用那個位置和名稱
- 由智慧代理創建資料夾和最初的檔案
- 詢問稱呼方式（稱呼・語氣），定期任務則以附預設時間的編號清單呈現，只需選編號（時間和頻率之後可以改。由智慧代理在聊天中註冊，不操作螢幕）。接著詢問工作情況（常用工具・每週例會・行程和郵件的處理方式）。不想回答的可以回答「之後再說」
- 把你的回答寫入設定和工作筆記
- 以上一氣呵成，一個流程走完（首次設定 `setup` → 後續的 `work-setup`），中途不停
- 最後用「覚えて: 〜」（"請記住：……"）當場確認記憶在起作用



### 其他智慧代理（GitHub Copilot 等）

如果只需要技能（操作手冊），可以用 [skills.sh](https://skills.sh) 的方式安裝到其他智慧代理。

```
npx skills add sho5168/personal-work-agent
```

但這種方式只會安裝技能，不會安裝 `scripts/`（讀寫記憶的工具），所以包括載入記憶在內的許多技能無法完整運作。它只適合試用技能；要使用全部功能，請選擇上表中「外掛」方式的入口。

### 從終端機安裝（高級使用者）

在終端機粘貼一行指令，就會一並完成外掛添加、首次設定和檢查。記憶資料夾的位置可以透過交互方式決定。

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- 前提是 Python 3.9 以上，以及要安裝的入口的指令（預設是 Claude Code 的 `claude`；用 `--host` 選擇時，Codex 是 `codex`，Antigravity 是 `agy` 或 git，Cursor 是 git）。缺少時會給出提示並停止。不使用管理員權限（sudo）
- Claude Code 在對話開始時的自動讀取，由外掛的 `hooks/hooks.json` 完成。如果舊版本曾把它登錄在你自己的設定（`~/.claude/settings.json`）中，`install.sh` / `install.ps1` 會把它移除，以免重複載入（想自己移除時用 `setup.py --claude-autoload off`）
- 已複製的話，用 `bash install.sh --local`（Windows 為 `.\install.ps1 -Local`），從該複製安裝
- 不使用交互方式安裝時，用 `--vault <路徑>`（只加 `--yes` 不會選擇位置）（Windows 為 `-Yes`・`-Vault`）。安裝到 Antigravity・Codex・Cursor 時用 `--host antigravity`・`--host codex`・`--host cursor`（Windows 為 `-Entrance`。Cursor 放在 `~/.cursor/plugins/local/personal-work-agent`）。透過連接器訪問的記憶資料夾用 `--connector "<位置說明>"`
- 雲端一次性環境或團隊的自動部署，請看 [docs/cloud.md](docs/cloud.md)

### 檢查（doctor）

安裝後執行不順利時，請執行它。它會檢查 Python、`claude`、外掛、設定、記憶資料夾、最初的檔案和掛鉤，並給出 ✓/✗ 和修復方法。加上 `--json` 也可輸出供機器讀取的結果。

```
python3 -X utf8 scripts/doctor.py
```

安裝外掛後，它也位於 `~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<版本>/scripts/doctor.py`。`install.sh` 和 `install.ps1` 會在最後自動執行它。

### 卸載

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

記憶資料夾和設定檔案（`~/.work-agent/config.json`）不會被刪除。

## 理念

**一款面向不太會用 AI 的職場人的外掛。讓個性化變得簡單，再交到你手中。**

- 讓任何人都不需要複雜操作，就能構建"自己專屬的智慧代理"。靠對話成長，而不是靠設定和指令
- 外掛裡只放對每個人都通用的核心（記憶機制・培養機制・基本約定）
- 只屬於個人的東西（記憶・專屬技能），在下載之後，會在這個人所選的記憶資料夾和電腦中逐步生成
- 展示給使用者的語言，不使用專業術語

## 設計思路

- 重要的是智慧代理週圍的機制：記憶的保存方式、操作手冊（技能）、判斷標準、與工具的連接、驗證的循環
- 個性化的積累（記憶・操作手冊・判斷標準）放在**使用者一側的檔案**中。成長起來的"型"，留在使用者手邊
- 外掛本身就是 harness（執行框架）：用得越多，越貼合這個人

## 各入口的使用方法

### 在 Antigravity 中使用

可作為 Google Antigravity（應用或 `agy` CLI 均可）的外掛使用。定義檔案是 `.antigravity-plugin/plugin.json`，會話開始時的掛鉤是根目錄的 `hooks.json`，常駐規則是 `rules/AGENTS.md`。操作手冊（`skills/`）會被自動發現。

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

沒有 `agy` 時，複製到外掛存放位置，然後重新打開應用。

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

在應用中，打開 **Customizations → Installed → Personal Work Agent**，點擊「**設定を始める**」（"開始設定"）。也可以在新對話中說「**設定を始める**」來開始（使用 CLI 或看不到按鈕時）。首次設定的腳本帶上 `--host antigravity` 執行（由操作手冊附加）。手動執行的話：

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

不同之處：

- 透過會話開始的掛鉤（`hooks.json`）載入記憶要點（已確認可在應用中執行）。沒有載入時，智慧代理按照 `rules/AGENTS.md`，自己執行 `hook.py session-start --host antigravity --print` 來讀取
- 專屬技能的複製目標是 `~/.gemini/config/skills`
- 記憶資料夾在工作區之外時，每次讀寫檔案都會詢問許可。選擇"始終允許"，之後就不會再問
- 首次設定的腳本因安全功能無法寫入設定檔案時，由智慧代理直接寫入顯示出來的內容
- 檢查用 `python3 -X utf8 scripts/doctor.py --host antigravity`

做不到的事：對話日誌的補讀（`diary_backfill.py`）僅限 Claude Code。

### 在 Claude Code 中使用

流程是"安裝 → 進行首次設定（選擇記憶資料夾的位置）"。

安裝方法，請在上面的"馬上開始"（作為外掛安裝。推薦）和下面的方法 B 中**二選一**（兩個都裝會導致同一套操作手冊重複）。在 Claude 應用中，可以把同一個儲存庫作為自制外掛添加。

#### 方法 B：用符號連結安裝（不使用外掛的情況）

複製儲存庫，把 `skills/` 下的各個資料夾連結到 `~/.claude/skills/`。

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### 首次設定（選擇記憶資料夾的位置）

安裝後，只需進行一次。記憶資料夾（存放記憶和設定的資料夾）的位置由使用者決定。在決定之前，使用記憶資料夾的腳本會引導進行首次設定並停止。

```
python -X utf8 scripts/setup.py
```

- 會顯示位置候選清單。找到的同步資料夾（公司的 OneDrive、SharePoint 同步資料夾、個人 OneDrive、iCloud Drive、Google Drive、Dropbox、Box，macOS・Windows・Linux 皆可）會各自寫明是什麼，最後是「僅限本機」的 `~/Documents/Agent Memory`（沒有 `Documents` 時為 `~/Agent Memory`；不與其他電腦共用）和「輸入其他位置」。不做推薦，也不自動選擇；輸入編號或任意資料夾路徑即可。
- 如何決定：如果處理公司資訊，位置是否符合公司規定由你自己判斷。
- 資料夾不存在時，確認後再創建
- 參照 `examples/config.example.json` 創建 `~/.work-agent/config.json`（可用環境變量 `WORK_AGENT_CONFIG` 更改位置）。已有的設定不經確認不會改寫
- 在記憶資料夾中創建最初的結構。只創建缺少的，已有的檔案不會覆蓋
  - 根目錄：`settings.md`（已有 `設定.md` 時不創建 `settings.md`）・`index.md`・`decisions.md`・`review-notes.md`・`GOAL.md`
  - 資料夾（每個都有 `README.md`，附"路徑｜是什麼檔案"的表格和一句說明放什麼）：`diary/`（附今天的日記）・`profile/`（本人的工作情況）・`work/`（工作）・`research/`（調查）・`archive/`（已結束的內容）・`skills/`（你專屬的技能）
  - 範本在 `templates/`（資料夾的 `README.md` 在 `templates/folders/<名稱>/`）
- 不使用交互方式時，執行 `python -X utf8 scripts/setup.py --vault <路徑> --host claude-code --yes`。只加 `--yes` 而不加 `--vault`，則會停下而不是替你選位置（位置由你決定）

之後對智慧代理說「設定を始める」（「開始設定」），`setup` 操作手冊會確認記憶資料夾，接著 `work-setup` 操作手冊會詢問稱呼・語氣、定期任務、使用的工具、行程和郵件的處理方式，並寫入設定檔和 `decisions.md`。

#### 記憶資料夾在雲盤上時

在無法直接打開資料夾、只能透過連接器讀寫的環境中，`setup.py` 不會創建記憶資料夾。`setup` 操作手冊會讓使用者選擇記憶資料夾的位置（名稱預設為 `Agent Memory/`，位置由使用者選擇），並透過連接器創建上述結構。位置可以用 `python -X utf8 scripts/setup.py --connector "Google Drive 中的 Agent Memory/" --yes` 寫入設定（`vault_access` 和 `vault_hint`）。


1. 在 claude.ai 中添加該雲盤的連接器（例：Google Drive）
2. 使用以該 claude.ai 帳號登入的 Claude Code（使用 `CLAUDE_CODE_OAUTH_TOKEN` 的認證方式不會加載 claude.ai 的連接器）
3. 用 `claude mcp list` 確認連接器已連接
4. 定期任務（無人值守的執行）無法回答確認提示，所以要事先允許該連接器的工具（先手動或測試執行一次，允許彈出的確認。詳見 `docs/scheduling.md`）

#### 放置設定檔案

在記憶資料夾根目錄的設定檔案（`settings.md`。首次設定時由 `templates/settings.md` 生成）中，填入你自己的語氣、行程和郵件的權限等欄目。操作手冊最先讀取這個檔案。

腳本（`scripts/`）使用的記憶資料夾位置、資料夾名稱、執行環境（`host`）、連接目標（`services`），在 `~/.work-agent/config.json`（首次設定時創建。範本是 `examples/config.example.json`）中修改（存放位置可用環境變量 `WORK_AGENT_CONFIG` 指定，只指定記憶資料夾的話也可以用 `WORK_AGENT_VAULT`）。只有記憶資料夾的位置沒有預設值，必須決定。其他不寫的項目按預設值執行。腳本使用的資料夾名稱（工作是 `work/…`，任務是 `tasks.md`，備份・批量保存・整理狀態等幕後檔案放在隱藏資料夾 `.agent/…`）是此設定中 `paths` 的預設值，可以配合記憶資料夾更改。連接目標（`services`）預設未設定。目錄・決定日誌・日記等核心檔案，由操作手冊（透過連接器）和腳本（本地）共用。

#### 執行環境（host）

對話日誌的讀取（用於補讀日記）和行程的獲取，由 `scripts/work_host.py` 負責。設定中的 `host`（也可用環境變量 `WORK_AGENT_HOST` 指定）有 `claude-code`（預設）・`antigravity`・`codex`・`cursor`。各入口的差異如下。

| host | 專屬技能的複製目標 | 會話開始時的上下文 | 對話日誌的補讀 |
|---|---|---|---|
| `claude-code` | `~/.claude/skills`（有 `CLAUDE_CONFIG_DIR` 時在其下） | 外掛的 `hooks/hooks.json`。掛鉤沒有執行時，按照 `agent-core` 自己讀取 | 可以 |
| `antigravity` | `~/.gemini/config/skills` | 根目錄的 `hooks.json`（已確認。macOS 應用程式）。沒有時按照 `rules/AGENTS.md` 自己讀取 | 不可以 |
| `codex` | `~/.agents/skills` | `hooks/codex.json`（僅在使用者信任一次後生效）。沒有時按照 `agent-core` 自己讀取 | 不可以 |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json`（尚未實機驗證）。沒有時按 `agent-core` 自己讀取 | 不能 |

`memory_boot.py` 接受 `--host <入口>` 和 `--format <claude|antigravity|cursor>`（省略時用設定中的 host）。對話日誌的讀取只有 Claude Code 能做，其他入口會附上理由停止（`diary_backfill.py` 返回 `ok: false`），以對話中的寫入為基本方式。

- 對話記錄的讀取來源（僅 claude-code）：`~/.claude/projects/<項目>/*.jsonl`（有 `CLAUDE_CONFIG_DIR` 時在其下）
- 行程的獲取：操作手冊（智慧代理）從行程的連接目標讀取，放進 JSON 檔案（設定 `paths.calendar_events`）。腳本不調用外部服務

##### Claude Code 的 hooks（`hooks/hooks.json`）

- `SessionStart`：每次會話開始時，把記憶資料夾的要點（設定檔案・目錄・決定日誌的最新幾行・確認備忘中未解決的事項・有無日記）、寫入記憶的規則、輸出格式的規則（正本是 `scripts/output_format.py`），匯總成一份載入（`scripts/hook.py`）。如果記憶資料夾尚未確定，會載入一行指示，要求在對話開頭開始首次設定（setup 手冊）；如果是透過連接器的設定，則載入讀寫規則。輸出最多約 6000 個字符。用環境變量 `WORK_AGENT_MEMORY_BOOT=0` 可以只停止記憶部分（輸出格式的規則仍會載入）
- 設定了 `timeout`，腳本一側會捕獲異常並始終正常退出，所以即使失敗也不會中斷對話
- 指令的寫法是使用 `python3`，沒有的話用 `python`（`python3 ... || python ... || true`）。在 Windows 上，以 Claude Code 透過 Git for Windows 的 bash 執行 hooks 為前提，並用 `-X utf8` 適配日語的輸入輸出。在先找到 Microsoft Store 的 `python3` 替身（沒有實體的啟動用別名）的環境中，會切換為 `python`。`${CLAUDE_PLUGIN_ROOT}` 會被取代為外掛所在位置。如果舊方式登錄在 `~/.claude/settings.json` 中的內容還留著，記憶要點會被載入兩次，請用 `setup.py --claude-autoload off` 移除（`doctor.py` 會提示）。

經過時間的指標名和每日筆記的名稱因 host 而異（記錄不混用）。實現在 `scripts/work_host.py`。Claude Code 的對話日誌格式不是公開規範，所以遇到無法讀取的格式時，會附上理由停止。

工作跟進・資格學習的用法見 `docs/work-follow.md`。在 Windows 上啟動腳本時，為適配日語的輸入輸出，請使用 `python -X utf8`。

### 在 Codex 中使用

可作為 OpenAI Codex（應用或 CLI 均可）的外掛使用。Claude Code 用的 `.claude-plugin/marketplace.json` 也能直接讀取，同時也放置了 Codex 用的 `.codex-plugin/plugin.json` 和 `.agents/plugins/marketplace.json`。

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

在應用中，從 `/plugins` 添加同一個市場並安裝 Personal Work Agent。打開外掛詳情頁，點擊「**設定を始める**」（"開始設定"）。也可以在新對話中說「**設定を始める**」來開始（CLI 用這種方式）。操作手冊會以 `personal-work-agent:setup` 這樣的名稱列出。首次設定的腳本帶上 `--host codex` 執行（由操作手冊附加）。

不同之處：

- 會話開始的掛鉤（`hooks/codex.json`），只有在 Codex 桌面應用中手動安裝時才起作用，並且需要在 `/hooks` 中回答一次"信任"。不信任或使用 CLI 時，智慧代理按照 `agent-core` 操作手冊，自己執行 `memory_boot.py --print --host codex` 來讀取。透過掛鉤載入的上下文會被截斷到約 3000 個字符
- 專屬技能的複製目標是 `~/.agents/skills`
- 檢查用 `python3 -X utf8 scripts/doctor.py --host codex`
- 會話開始的掛鉤會執行 `scripts/hook.py`，把專案的操作手冊等必須放在記憶資料夾資料邊界之外的指示，與資料夾內容分開送達。Claude Code、Cursor、Antigravity 和手動的 `--print` 路徑也一樣

做不到的事：對話日誌的補讀（`diary_backfill.py`）僅限 Claude Code。

### 在 Cursor 中使用

可以作為 Cursor 的外掛使用。儲存庫根目錄的 `.cursor-plugin/plugin.json` 是定義檔案，技能讀取 `skills/`，會話開始的掛鉤讀取 `hooks/cursor.json`。目前還沒有上架 Cursor 的外掛市場，所以放到本地資料夾中使用。

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

重新打開 Cursor（或執行"Developer: Reload Window"），在新對話中說"**開始設定**"。

不同之處：

- 會話開始的掛鉤（`hooks/cursor.json`）會把記憶資料夾的要點作為 `additional_context` 傳入。Cursor 一側的行為尚未實機驗證。如果沒有傳入，智慧代理會按 `agent-core` 的操作手冊自己執行 `hook.py session-start --host cursor --print` 來讀取
- 專屬技能的複製目標是 `~/.cursor/skills`
- 重新讀取對話日誌（`diary_backfill.py`）僅限 Claude Code

## 面向開發者

### 結構

- `SPEC.md` — 構想・各部分的含義・必須遵守的約定
- `.claude-plugin/plugin.json`・`marketplace.json` — Claude Code 的外掛定義（正本）。根目錄的 `skills/` 會被自動載入
- `.antigravity-plugin/plugin.json`・`hooks.json`・`rules/AGENTS.md` — Antigravity 用的定義・會話開始的掛鉤・常駐規則（名稱・版本與上面相同）
- `.codex-plugin/plugin.json`・`.agents/plugins/marketplace.json`・`hooks/codex.json` — Codex 用的定義・市場・會話開始的掛鉤（名稱・版本與上面相同）。會話開始時執行 `hook.py`。
- `skills/` — 操作手冊（已整合為一個外掛）
  - 記憶（規範以 `memory-conventions` 為準）
    - `memory-conventions` — 記憶讀寫的規範（設定檔案、正本的確定方式、閱讀順序、寫入位置和格式、出處和可信度）。在任何環境中都以它為準
    - `memory-index` — 記憶整體目錄（index）的制作和維護方法
    - `dreaming` — 夜間記憶整理
    - `dream` — 整理 Claude Code・Codex 自身的記憶（auto memory 等；memory-dreaming 的副本，與記憶資料夾的 `dreaming` 不同）
  - `briefing` — 根據記憶資料夾和設定，生成並送達早上的"今日行程"。喚醒由入口的定期任務負責（`docs/scheduling.md`）
  - `mail-check` — 讀取收件箱，只用最多 5 行告知需要回復或處理的郵件（只讀。不發送・回復・刪除・整理）。也可以插入早上的"今日行程"。喚醒由入口的定期任務負責
  - `ai-usage` — 把一週內在什麼事上花了多少 AI 的情況，做成行程表形式加按類別的餅圖的一頁 HTML（`scripts/ai_usage.py`。不包含對話內容，檔案只留在這台電腦內）
  - `setup` — 首次設定（初始訪談）。確認記憶資料夾是「新建」還是「已有」，由使用者選擇位置（把找到的位置中立地列出），建立最初的結構，並選擇記憶整理的定期任務
  - `work-setup` — 接在 `setup` 之後的設定（稱呼・定期任務清單・工具・行程和郵件的處理方式）。從 `setup` 不停頓地接續
  - `agent-core` — 智慧代理的角色和約定的基礎（語氣・行程・郵件・無法撤銷的操作・外部正文的處理・入口的可替換性）
  - `work` — 按領域劃分的操作手冊（工作記錄）。專有名稱和位置由設定檔案決定。還會檢索專案的記憶，並確認有沒有矛盾。
  - 工作跟進（聊天・郵件・行程的連接目標在設定中選擇。Slack・Outlook 只是例子之一，也可以選 Google Chat・Gmail・Google 日歷等）：`work-organize`
  - 資格學習：`study-input`・`study-practice`
  - 自我改進：`self-improvement`（每個平日 16:40 根據日記提出需要改進之處；沒有方案的日子保持安靜）
  - 技能開發：`skill-architecture`・`skill-harness`・`skill-test`，範本 `skill-template`
  - 其他：`visualize`
- `scripts/` — 首次設定（`setup.py`）・會話開始的載入（`memory_boot.py`）・日記補讀（`diary_backfill.py`）・每週 AI 使用圖（`ai_usage.py`）・搜索等 Python。記憶資料夾的位置和資料夾名稱由 `scripts/work_config.py` 從設定中讀取
- `scripts/` 裡還有：專案記憶的檢索與矛盾確認（`recall_project.py`）和 Excel／PDF 的原件卡片（`source_cards.py`）
- `skills/*/references/` — 操作手冊引用的細則（記憶整理・學習等）
- `commands/start.md` — 斜槓指令 `/personal-work-agent:start`（開始首次設定）
- `install.sh`・`install.ps1` — 從終端機安裝的一行安裝器（添加外掛・首次設定・檢查）。`scripts/doctor.py` 用於檢查
- `hooks/` — 掛鉤的定義。`codex.json`（Codex 用）和 `cursor.json`（Cursor 用）。`hooks.json`（Claude Code 用，安裝外掛後會自動讀取）。Antigravity 用的是根目錄的 `hooks.json`
- `examples/` — 腳本用的設定範本（`config.example.json`），以及成長之後的記憶資料夾範例（[sample-vault/](examples/sample-vault/README.md)。虛構人物的 5 天記錄）
- `templates/` — 記憶檔案的範本（目錄・決定日誌・確認備忘・日記・目標・設定，以及各資料夾的 `README.md`）。設定的範本 `settings.md`，把記憶・各領域的設定和工作跟進・腳本的設定合並成了一份
- `docs/` — 工作跟進・資格學習的用法（`work-follow.md`），夜間・早晨定期任務的喚醒方式（`scheduling.md`），雲端・團隊的自動部署（`cloud.md`），整體結構圖（`images/architecture.png`），導入筆記（`import-notes.md`） 另有：現行預設形態的範本（`defaults.md`）、部件地圖（`components.md`）、更新後維持設定的機制（`upkeep.md`）。

### 測試

`scripts/` 的 Python（只用標準庫，約 13,700 行），由 649 個自動測試來驗證。透過 GitHub Actions，每次都在 Linux（Python 3.9・3.13）和 Windows（Python 3.13）這 3 個環境中執行。

```
python3 -X utf8 -m unittest discover -s tests
```

## 狀態（執行驗證）

版本 0.37.0。公開儲存庫（MIT 許可證）。參賽作品：Google AI Challenge（Google Japan）「工作・學習」部門。

**可以執行的部分**（由自動測試驗證。測試在 Linux 的 Python 3.9・3.13 和 Windows 的 Python 3.13 上執行）

- 首次設定（`setup.py`・"開始設定"）：選擇記憶資料夾位置、創建最初的檔案、沿用已有記憶資料夾的實際名稱、設定連接目標（`--chat`・`--mail`・`--calendar`）
- 檢查（`doctor.py`）和一行安裝器（`install.sh`）：語法・選項・輸出已由自動測試確認
- 記憶引擎：會話開始時讀取（`memory_boot.py`）、日記補讀（`diary_backfill.py`）、搜索・夜間整理的狀態管理
- 工作跟進・資格學習的記錄（連接目標在設定中選擇。預設未設定）
- 範例記憶資料夾 [examples/sample-vault/](examples/sample-vault/README.md)（是檢查・記憶載入自動測試的對象）
- 記憶資料夾內位置的預設值（`work/`・`tasks.md`・`.agent/`）

**尚未經過實機驗證的部分**

- Windows 的安裝器（`install.ps1`）：只檢查到語法和選項。在真實 Windows 上的完整執行尚未驗證
- Antigravity：在 macOS 應用上，已確認外掛的載入・"開始設定"・會話開始的掛鉤・"今日行程"・自我改進・AI 使用圖・圖解（演示影片的拍攝）。透過 `agy plugin install` 安裝以及 Windows 尚未驗證
- Codex 中的對話：在 CLI 中已確認安裝和操作手冊的載入，但實際對話・掛鉤的信任・在應用中的安裝尚未驗證
- Cursor：外掛的載入、會話開始的掛鉤和對話均未驗證（僅按 Cursor 的文檔制作）
- 定期任務（夜間整理）：`docs/scheduling.md` 中寫了 Claude・Codex・Antigravity 應用的定期任務創建方法，但實機的完整執行尚未驗證
- Claude Code 對話日誌的讀取：因為格式不是公開規範，遇到無法讀取的格式時，被設計為附上理由停止

**今後**：由本人以外的使用者試用，以及對上面尚未驗證的入口進行實機驗證。工作跟進・資格學習・技能開發的操作手冊，是從作者以前使用的另一個外掛中提取通用部分導入的（`docs/import-notes.md`）。

## 許可證

MIT 許可證（`LICENSE`）。

## 來歷

從作者每天工作中使用的智慧代理裡，提取出任何人都能用的部分並加以通用化。不包含原來的個人數據和個人操作的細節。
