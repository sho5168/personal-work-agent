# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**安全地整理 Claude Code 內建記憶的外掛。** 以數字檢查索引過長、連結失效、重複、矛盾與過時的項目，先做備份，只套用你核准的修改。 安裝後會自動檢查，只在需要時才出聲提醒。

> 適合沒有記憶資料夾（如 one-memory）的使用者。處理代理自己寫入的內建記憶：Claude Code（`~/.claude/projects/<project>/memory/`）與 Codex（`~/.codex/memories/`，設定了 `CODEX_HOME` 則在其下）。Codex 的記憶由 Codex 產生，手動修改可能在它下次整合時被覆蓋：以讀取為主，套用每次都需要你的核准（`auto` 模式也一樣）。`rollout_summaries/` 與 `skills/` 絕不碰。要排除它，請在 `settings.json` 寫入 `{"codex": false}`。工作階段開始時的自動提示（hook）只適用於 Claude Code。也附有 Cursor、Antigravity 的資訊清單，但整理的對象只有 Claude Code 與 Codex 的記憶（Gemini 與雲端應用程式將在之後的版本支援）。

> 翻譯說明：以日文版 [README.ja.md](README.ja.md) 為準。本文為譯文，可能落後於原文。

## 功能

![流程：工作階段開始時（自動）進行檢查；僅在需要時詢問一次；回答是則依序計畫、核准、套用。套用前先備份，舊筆記移入 archive](docs/images/flow.svg)

Claude Code 啟動時只讀取 `MEMORY.md` 的前200行或25KB。記憶越積越多，過時的筆記和重複內容會把索引擠出上限，重要的記憶就會遺失。這個外掛裝好後會自動運作。

1. **檢查（自動）**：每次工作階段開始時，外掛檢查記憶。唯讀，同一專案最多每20小時一次（索引超出上限時每次都檢查）。由 Python 統計索引長度（超出或接近上限）、失效連結、重複、孤立檔案、frontmatter 缺項與過大的檔案，並據此決定是否提示。矛盾候選與過時項目不在這次提示之內，而是由 dream 技能的完整檢查來發現
2. **詢問（僅在需要時）**：只有需要整理時，Claude 才會在你的請求告一段落時問一次「要整理嗎？」。不需要就什麼也不說
3. **計畫，然後核准**：回答「是」後，AI 擬定重複合併、索引縮短、把細節移入主題檔案、舊筆記退役的方案，並顯示 unified diff。矛盾絕不擅自修改，而是向你提問。你核准之前不會寫入任何內容
4. **套用**：先備份再寫入。檔案絕不刪除，而是移入 `archive/`

你也可以主動說「整理記憶」或「檢查記憶」，執行的是同樣的步驟。

### 與 Claude Code 內建整理功能的差異

Claude Code 也有內建的記憶整理功能。本外掛的差異有四點。

- 自動檢查，只在需要時才出聲提醒
- 安全措施：備份、差異、絕不刪除
- 附數字的檢查報告
- 預設需要核准（只有你主動選擇時才會不經核准執行）

## 安裝（Claude Code）

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

安裝後不需要任何其他操作，從下一次工作階段起自動開始運作。只想手動執行檢查時，用 `python scripts/memory_check.py`。需要 Python 3.9 或更高版本（僅用標準函式庫，無需額外安裝）。

## 安全承諾

- 任何修改之前一定先備份（在 `~/.claude/memory-dreaming/backups/` 保留最新10份）
- 絕不刪除檔案。淘汰的筆記移入 `archive/` 下的日期資料夾並加上標記
- 預設是 dry-run。先顯示差異，核准後才套用。只有你自己選擇開啟時，才會不經核准自動套用
- 工作階段進行中不寫入。最近10分鐘內有檔案被更新，或計畫制定後檔案有變動時，拒絕套用
- 記憶內容只當作資料。其中寫的指示一律不執行

## 檢查項目

| 項目 | 內容 |
|---|---|
| 索引長度 | `MEMORY.md` 是否超過上限（200行、25KB）。超出的部分啟動時不會被讀取 |
| 連結失效 | 索引指向的檔案不存在 |
| 孤立檔案 | 索引中沒有列出的主題檔案 |
| 重複 | 內容相同或幾乎相同的檔案 |
| 矛盾候選 | 可能互相矛盾的檔案組合（僅為候選，由人判斷） |
| frontmatter | 缺少 name、description 或 type，或 type 不合法 |
| 過大的檔案 | 太長、每次讀取都佔用上下文的檔案 |
| 過時日期 | 只含有舊日期的檔案 |

## 設定

設定寫在 `~/.claude/memory-dreaming/settings.json`（若使用 `CLAUDE_CONFIG_DIR`，則在其下）。什麼都不寫也能運作。

要關閉自動檢查與提醒，請寫入以下內容。

```
{"hooks": false}
```

如果希望不經詢問就整理，可以選擇自動模式。目前的任務結束後，只套用安全的修改。絕不自行解決矛盾。仍會先做備份。

```
{"mode": "auto"}
```

鉤子不會修改任何內容（工作階段結束時只記錄時間）。整理本身由帶備份與核准流程的 `dream` 技能完成。

## 每晚執行（選用）

不是必需的。只有想在睡眠時準備好檢查與計畫、早上等你核准的人才需要。外掛沒有自己的時鐘，請從 Claude Code 的排程任務或 cron 呼叫。電腦闔上或休眠的夜晚不會執行，下次喚醒時補上。做法見 [docs/scheduling.md](docs/scheduling.md)。

## 與 one-memory 的關係

如果你想要完整的記憶資料夾（日記、決策紀錄、個人檔案等），請使用 [one-memory](https://github.com/sho5168/one-memory)。它的夜間整理由 one-memory 自己負責。

one-memory 和 personal-work-agent 都內建了本外掛（整理 Claude 的記憶 = `dream`，與 one-memory 整理記憶資料夾的 `dreaming` 是兩回事）。如果你在用其中任何一個，請解除安裝單獨安裝的 memory-dreaming。即使兩者都裝了，hook 在同一個工作階段也不會重複提示，但一份就夠了。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 結構

| 路徑 | 內容 |
|---|---|
| `skills/dream/SKILL.md` | 整理流程（檢查、計畫、核准、套用） |
| `hooks/hooks.json` | 工作階段開始與結束的鉤子（自動檢查與提示） |
| `scripts/` | 工具（僅標準函式庫）：定位記憶、檢查、備份、套用 |
| `docs/scheduling.md` | 夜間排程的設定 |

## 開發

```
python -X utf8 -m unittest discover -s tests -v
```

## 授權

MIT ([LICENSE](LICENSE))
