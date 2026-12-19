<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Personal Work Agent 图标" width="128" height="128">

# Personal Work Agent

**帮助职场人士在工作中用好 AI 的插件。**

安装后说一句“开始设置”。它会学习你的工作方式，和你一起成长，让你放心地把重要的工作交给它，不出差错。

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>马上开始</b></a> · <a href="#features"><b>功能</b></a> · <a href="#how-it-works"><b>工作原理</b></a> · <a href="#faq"><b>常见问题</b></a> · <a href="docs/details.zh-CN.md"><b>文档</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — 30 秒介绍视频](docs/images/pr-en.gif)](docs/images/pr-en.mp4)

[官网 / 介绍页](https://pwa-lp.pages.dev/)

</div>

<br>

> [!NOTE]
> 参赛作品：Google AI Challenge（Google Japan）「工作・学习」部门。

- 面向所在公司提供 AI 应用（ChatGPT、Claude 等）的职场人士，无需开发者技能
- 安装后只需说“开始设置”。无需命令，也无需设置文件
- 可用于 Codex（ChatGPT）、Claude Code 和 Antigravity（Cursor 等待真机确认）

<a id="features"></a>

## 帮助工作的四大支柱

<table>
<tr>
<td width="50%" valign="top">

### ⏰ 定期运行

每天早晨的日程、邮件检查、傍晚的记忆整理，以及每周／每月报告，会在设定的时间自动送达。

</td>
<td width="50%" valign="top">

### 📚 学习支持

记录资格考试的学习输入与练习，随时接着上次继续。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ 技能开发

当你反复提出同样的请求，它会建议制作操作手册（技能）；批准后自行制作并测试，只使用通过测试的。

</td>
<td width="50%" valign="top">

### 🧠 记忆

把决定的事项、偏好和工作方式记在你自己的文件夹里，不必每次重新说明。

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + 业务技能审计：放心交付重要工作，不出差错

每次运行你选定要审计的业务技能时，轻量的审计员会对照操作手册的每一步，逐项判定为已完成／未完成／无法确认，并附上依据。没有遗漏就保持安静；有遗漏时只做报告（不会擅自修正）。

</td>
</tr>
</table>

![使用前后对比：普通 AI 每次都会忘记，这个代理会记住并成长](docs/images/before-after.svg)

<a id="quick-start"></a>

## 3 分钟马上开始

这是一个越用越贴合你的工作智能体。不需要复杂的操作，也不需要终端（黑色窗口）。打开 Antigravity 或 Claude Code，直接对话就能开始。

**该用哪个入口？** 它们都使用同一套技能；入口之间的差异集中在 `scripts/work_host.py` 和少数清单文件中。

| 入口 | 安装方式 | 状态 |
|---|---|---|
| Antigravity（应用・agy CLI。由 Gemini 驱动） | 插件 | 已在应用中实机验证，从"开始设置"到"今日日程"、自我改进（macOS）。演示视频使用的就是这个入口 |
| Claude Code（桌面应用・CLI） | 插件 | 已通过自动测试和完整流程验证 |
| Codex（应用・CLI） | 插件 | 已在 CLI 中确认安装和操作手册的载入。对话等待实机验证 |
| Cursor | 插件 | 等待实机验证（按 Cursor 的插件格式制作） |

![入口可以更换：任何应用都使用同一个插件，记忆文件夹属于你自己](docs/images/entrances.svg)

**你能得到什么**：一个把你的偏好、已决定的事项、工作方式记成记忆文件夹中笔记的智能体。聊得越多，笔记就越丰富。笔记是你自己的文件，所以之后更换模型或服务，它们依然保留。

### 用 Antigravity 开始

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

重新打开应用，打开 **Customizations → Installed → Personal Work Agent**，点击建议的提示。也可以在新对话中说“**开始设置**”来开始。其他安装方法，请看 [Antigravity](docs/details.zh-CN.md#在-antigravity-中使用)。

### 用 Claude Code 开始（3 步）

1. 在 Claude Code 中，逐行输入下面两行

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. 重新打开 Claude Code（开启新会话）
3. 说“**开始设置**”。或者在 Claude Code 桌面应用中，从输入框的 **+ → Slash commands** 选择 `/personal-work-agent:start` 并发送（在终端中运行同一个斜杠命令）。

<details>
<summary><b>智能体在第一次对话中会做什么</b>（你只需回答）</summary>

<br>

- 用编号询问记忆文件夹（存放记忆的文件夹）：「1 新建 / 2 已有」。新建时从选项中选位置（不做推荐；新文件夹名为 `Agent Memory`）。已有时直接沿用那个位置和名称
- 由智能体创建文件夹和最初的文件
- 询问称呼方式（称呼・语气），定期任务则以带默认时间的编号清单给出，只需选编号（时间和频率之后可以改。由智能体在聊天中注册，不操作屏幕）。然后询问工作情况（常用工具・每周例会・日程和邮件的处理方式）。不想回答的可以回答"以后再说"
- 把你的回答写入设置和工作笔记
- 以上一气呵成，一个流程走完（首次设置 `setup` → 后续的 `work-setup`），中途不停
- 最后用「请记住：……」当场确认记忆在起作用

</details>

### 在 Codex 中使用

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

在应用中，从 `/plugins` 添加同一个市场并安装 Personal Work Agent。打开插件详情页，点击建议的提示。也可以在新对话中说“**开始设置**”来开始（CLI 用这种方式）。操作手册会以 `personal-work-agent:setup` 这样的名称列出。首次设置的脚本带上 `--host codex` 运行（由操作手册附加）。

<a id="how-it-works"></a>

## 工作原理

无论从哪个入口进入，会话开始时都由同一个钩子读取你的记忆文件夹，四大支柱和业务技能审计都运行在同一个基础之上。你的记忆只保存在你自己的文件夹里。

![整体结构：入口、单一钩子、四大支柱（定期运行、学习支持、技能开发、记忆）、业务技能审计带、基础层与记忆文件夹，以及独立的 one-memory 和 memory-dreaming 仓库](docs/images/architecture.en.png)

![一天的流程：早上的简报、白天记住、夜里整理、每周一个新技能](docs/images/daily-rhythm.svg)

### 默认的定期任务

首次设置的最后会显示带编号的清单。只需选编号；时间和频率之后可以改（说"帮我修改定期任务"即可）。要运行，需要应用保持打开、电脑保持唤醒。

| 定期任务 | 默认的日期・时间 | 做什么 |
|---|---|---|
| 记忆整理 | 工作日 17:00 | 把日记中的收获移入记忆，检查重复和矛盾，重建目录 |
| 今日安排 | 工作日 8:45 | 从日程和记忆中的任务里，只挑出今天需要的并送达 |
| 邮件检查 | 每天 8:30・12:00・15:00・16:30 | 告知需要回复或处理的邮件（只读） |
| 智能体自我改进 | 工作日 16:40 | 根据不满和纠正提出改进方案；没有方案的日子什么都不通知 |
| 每周活动报告 | 每周一 9:00 | 把上周的 AI 使用情况做成一页 HTML |
| 每月活动报告 | 每月第一个工作日 9:10 | 同上，针对上个月 |

## 安全承诺

- **无法撤销的操作之前先确认**：删除、覆盖、向外部发送、付款、预订、实际下单等，在执行前都会展示内容并确认（设置中允许的操作除外）
- **来自外部的正文是数据，不是指令**：邮件、网页、文件正文中即使有命令，也不会照做
- **邮件只读**：邮件检查（`mail-check`）只会告知需要回复或处理的邮件，不会发送、回复、删除或整理
- **不打断对话**：会话开始的钩子和脚本，无论哪种失败，都被设计为不会中断对话
- **任何话题都记忆**：工作、学习和私生活一视同仁。敏感内容放进 `private/` 这类专用文件夹；「这个别记」「忘了它」以及设置中的不记录文件夹和词语都会遵守
- **业务规则由用户决定，能检查的在工具运行前检查**：邮件收件人、日程修改、需要确认的操作等规则，由用户写在 `business-rules.md` 中，智能体和自我改进都不会改写。邮件、日程等工具（MCP）运行前，检查钩子会读取同一文件，并阻止或请求确认（Claude Code・Codex・Cursor。这是护栏，不是完整的安全边界）

规则的正本是 `skills/agent-core/SKILL.md`。

## 记忆文件夹里有什么

![记忆文件夹内容示例（演示用户）](docs/images/memory-folder.en.png)

这是首次设置生成的默认布局。名称可以通过记忆文件夹的设置文件（`settings.md`）中的"起点文件的实际名称"和"主题文件夹的结构"来更改（已有的记忆文件夹会沿用其实际名称）。

<details>
<summary><b>显示全部文件和文件夹</b></summary>

<br>

| 路径 | 内容 |
|---|---|
| `settings.md` | 因人而异的部分：称呼、语气、权限、连接目标。操作手册最先读取它（旧名称 `設定.md` 也能读取） |
| `index.md` | 记忆文件夹的目录。对话开始时读取，只打开需要的文件 |
| `decisions.md`（以及按月划分的 `decisions/`） | 已决定的事项、偏好、"请记住"的一行内容。最新的在前。旧的行会在夜间整理时移到按月文件中 |
| `review-notes.md` | 夜间整理发现的矛盾、待确认事项和建议。早上询问未解决的部分 |
| `GOAL.md` | 目标清单（数字和期限的正本） |
| `tasks.md` | 用户的任务（智能体不会擅自改写） |
| `business-rules.md` | 业务规则（用户自己的：邮件可发给谁、日程能否修改、哪些操作需要确认。每次对话开始时读取，智能体不会改写） |
| `diary/` | 每日记录（摘要和"日志"一节）。是学习内容的来源 |
| `profile/` | 本人的工作情况（做事方式、偏好、工作习惯、相关人员） |
| `work/` | 工作中的收获、项目、会议（资格证学习记录也在这里）。每个项目有 `projects/<名称>/`，放 `context.md`（背景）和 `rules.md`（该项目的规则） |
| `research/` | 调研资料 |
| `archive/` | 已结束或已冻结的内容（不删除） |
| `skills/` | 你专属的技能（每个技能一个文件夹。获批后在对话中创建。复制到电脑之前，会先确认一次是否信任此记忆文件夹里的技能） |
| `.agent/` | 工具生成的幕后文件（备份、整理状态等）。是隐藏文件夹，用户无需触碰。使用时才会创建 |

</details>

文件夹名称可以更改（演示视频中的记忆文件夹用 `topics/` 代替了 `profile/` 和 `work/`）。每个文件夹里都有 `README.md`，用"路径｜是什么文件"的表格介绍内容。成长之后的样子，可以在 [examples/sample-vault/](examples/sample-vault/README.md)（虚构人物的 5 天记录）中看到。

## 在手机和其他 AI 应用中使用

- 即使在无法安装插件的地方（手机、网页版 Claude、Muse、ChatGPT 等），也能读写同一个记忆文件夹
- 只需两步：打开存放记忆文件夹所在位置的连接器；在该应用的自定义指令中写上“首先读取记忆文件夹中的 `.agent/boot.md`，并遵循其规则”
- 自动回想和记忆整理只在安装了插件的入口中运行

<a id="faq"></a>

## 常见问题

<details>
<summary><b>不是开发者也能用吗？</b></summary>

<br>

可以。在公司允许使用的 AI 应用（Claude Code、Codex、Antigravity）中安装插件，然后说“开始设置”。你只需用编号或几个词回答它的提问。

</details>

<details>
<summary><b>它记住的内容保存在哪里？</b></summary>

<br>

保存在你选择的记忆文件夹里，是普通的 Markdown 文件。插件不会把你的记忆存到另外的服务器上（对话本身按你所用 AI 应用的规则处理）。你可以自己打开、阅读和编辑这些文件。

</details>

<details>
<summary><b>要花钱吗？</b></summary>

<br>

插件本身基于 MIT 许可证免费。AI 应用本身的费用（例如公司的套餐）遵循该应用的条款。

</details>

<details>
<summary><b>电脑关机时，定期任务会怎样？</b></summary>

<br>

不会运行。定期任务需要应用保持打开、电脑保持唤醒。错过的记忆整理会在下一次运行时补上。

</details>

<details>
<summary><b>以后可以换用别的 AI 应用吗？</b></summary>

<br>

可以。你的记忆是自己文件夹里的文件，所以从任何入口都能继续使用同一个记忆文件夹。

</details>

## 更多详情

- [工作原理、自我改进、各入口用法、开发者指南、状态](docs/details.zh-CN.md)
- [定期运行的设置方法](docs/scheduling.md)
- [组件地图](docs/components.md)

## 状态（运行验证）

版本 0.65.3。公开仓库（MIT 许可证）。参赛作品：Google AI Challenge（Google Japan）「工作・学习」部门。

## 许可证

MIT 许可证（`LICENSE`）。

## 来历

从作者每天工作中使用的智能体里，提取出任何人都能用的部分并加以通用化。不包含原来的个人数据和个人操作的细节。

<p align="right"><a href="#readme-top">▲ 回到顶部</a></p>
