# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**安全地整理 Claude Code 自带记忆的插件。** 用数字检查索引过长、链接失效、重复、矛盾和过时的条目，先做备份，只应用你批准的修改。 安装后会自动检查，只在需要时才出声提醒。

> 面向没有记忆文件夹（如 one-memory）的用户。处理智能体自己写入的内置记忆：Claude Code（`~/.claude/projects/<project>/memory/`）和 Codex（`~/.codex/memories/`，设置了 `CODEX_HOME` 则在其下）。Codex 的记忆由 Codex 生成，手动修改可能在它下次整合时被覆盖：以读取为主，应用每次都需要你的批准（`auto` 模式也一样）。`rollout_summaries/` 和 `skills/` 绝不触碰。要排除它，在 `settings.json` 中写 `{"codex": false}`。会话开始时的自动提示（钩子）只对 Claude Code 生效。也附带了面向 Cursor、Antigravity 的清单，但整理的对象只有 Claude Code 和 Codex 的记忆（Gemini 和云端应用将在以后的版本中支持）。

> 翻译说明：以日文版 [README.ja.md](README.ja.md) 为准。本文是译文，可能落后于原文。

## 功能

![流程：会话开始时（自动）进行检查；仅在需要时询问一次；回答是则依次计划、批准、应用。应用前先备份，旧笔记移入 archive](docs/images/flow.svg)

Claude Code 启动时只读取 `MEMORY.md` 的前200行或25KB。记忆越积越多，过时的笔记和重复内容会把索引挤出上限，重要的记忆就会丢失。这个插件装好后会自动工作。

1. **检查（自动）**：每次会话开始时，插件检查记忆。只读，同一项目最多每20小时一次（索引超出上限时每次都检查）。由 Python 统计索引长度（超出或接近上限）、失效链接、重复、孤立文件、frontmatter 缺项和过大的文件，并据此决定是否提示。矛盾候选和过时条目不在这次提示之内，而是由 dream 技能的完整检查来发现
2. **询问（仅在需要时）**：只有需要整理时，Claude 才会在你的请求告一段落时问一次“要整理吗？”。不需要就什么也不说
3. **计划，然后批准**：回答“是”后，AI 起草重复合并、索引缩短、把细节移入主题文件、旧笔记退役的方案，并展示 unified diff。矛盾绝不擅自修改，而是向你提问。你批准之前不会写入任何内容
4. **应用**：先备份再写入。文件绝不删除，而是移入 `archive/`

你也可以主动说“整理记忆”或“检查记忆”，执行的是同样的步骤。

### 与 Claude Code 内置整理功能的区别

Claude Code 也有内置的记忆整理功能。本插件的区别有四点。

- 自动检查，只在需要时才出声提醒
- 安全措施：备份、差异、绝不删除
- 带数字的检查报告
- 默认需要批准（只有你主动选择时才会不经批准运行）

## 安装（Claude Code）

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

安装后无需任何其他操作，从下一次会话起自动开始工作。只想手动运行检查时，用 `python scripts/memory_check.py`。需要 Python 3.9 或更高版本（仅用标准库，无需额外安装）。

## 安全承诺

- 任何修改之前一定先备份（在 `~/.claude/memory-dreaming/backups/` 保留最新10份）
- 绝不删除文件。淘汰的笔记移入 `archive/` 下的日期文件夹并加上标记
- 默认是 dry-run。先展示差异，批准后才应用。只有你自己选择开启时，才会不经批准自动应用
- 会话进行中不写入。最近10分钟内有文件被更新，或计划制定后文件发生了变化时，拒绝应用
- 记忆内容只当作数据。其中写的指示一律不执行

## 检查项目

| 项目 | 内容 |
|---|---|
| 索引长度 | `MEMORY.md` 是否超过上限（200行、25KB）。超出部分启动时不会被读取 |
| 链接失效 | 索引指向的文件不存在 |
| 孤立文件 | 索引中没有列出的主题文件 |
| 重复 | 内容相同或几乎相同的文件 |
| 矛盾候选 | 可能互相矛盾的文件组合（仅为候选，由人判断） |
| frontmatter | 缺少 name、description 或 type，或 type 不合法 |
| 过大的文件 | 太长、每次读取都占用上下文的文件 |
| 过时日期 | 只含有旧日期的文件 |

## 设置

设置写在 `~/.claude/memory-dreaming/settings.json`（如果使用 `CLAUDE_CONFIG_DIR`，则在其下）。什么都不写也能运行。

要关闭自动检查和提醒，请写入以下内容。

```
{"hooks": false}
```

如果希望不经询问就整理，可以选择自动模式。当前任务结束后，只应用安全的修改。绝不自行解决矛盾。仍会先做备份。

```
{"mode": "auto"}
```

钩子不会修改任何内容（会话结束时只记录时间）。整理本身由带备份和批准流程的 `dream` 技能完成。

## 每晚运行（可选）

不是必需的。只有想在睡眠时准备好检查和计划、早上等你批准的人才需要。插件没有自己的时钟，请从 Claude Code 的定时任务或 cron 调用。电脑合盖或休眠的夜晚不会运行，下次唤醒时补上。做法见 [docs/scheduling.md](docs/scheduling.md)。

## 与 one-memory 的关系

如果你想要完整的记忆文件夹（日记、决策记录、个人资料等），请使用 [one-memory](https://github.com/sho5168/one-memory)。它的夜间整理由 one-memory 自己负责。

one-memory 和 personal-work-agent 都内置了本插件（整理 Claude 的记忆 = `dream`，与 one-memory 整理记忆文件夹的 `dreaming` 是两回事）。如果你在用其中任何一个，请卸载单独安装的 memory-dreaming。即使两者都装了，钩子在同一会话里也不会重复提示，但一份就够了。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 结构

| 路径 | 内容 |
|---|---|
| `skills/dream/SKILL.md` | 整理流程（检查、计划、批准、应用） |
| `hooks/hooks.json` | 会话开始与结束的钩子（自动检查和提示） |
| `scripts/` | 工具（仅标准库）：定位记忆、检查、备份、应用 |
| `docs/scheduling.md` | 夜间定时运行的设置 |

## 开发

```
python -X utf8 -m unittest discover -s tests -v
```

## 许可证

MIT ([LICENSE](LICENSE))
