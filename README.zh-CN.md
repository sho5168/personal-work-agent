# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**一款插件，让还没能用好 AI 的职场人，在自己的环境里构建专属的 AI 智能体。**

![整体结构：入口、单一钩子、四大支柱（定期运行、学习支持、技能开发、记忆）、基础层与记忆文件夹，以及以 PWA 为唯一源头导出 one-memory 与 memory-dreaming](docs/images/architecture.en.png)

它从日常对话中记住你的工作，自动生成技能，越用越贴合你。它记住任何话题（工作、学习和私生活）；敏感内容放进专用文件夹，「这个别记」和你的设置都会遵守。可作为 Antigravity、Claude Code、Codex、Cursor（等待实机验证）的插件使用。

> 参赛作品：Google AI Challenge（Google Japan）「工作・学习」部门。

> 翻译说明：日语版 [README.ja.md](README.ja.md) 是正本。本文是它的翻译，更新可能稍有滞后。

## 能做什么

![使用前后对比：普通 AI 每次都会忘记，这个代理会记住并成长](docs/images/before-after.svg)

- **从对话开始**：只需发送「設定を始める」（"开始设置"）并回答问题，存放记忆的文件夹，以及每天早上的日程、晚上的整理、自我改进的检查等定期任务就都准备好了。无需输入命令，也无需编写设置文件
- **越用越好用**：每次对话，它都会记住你做出的决定和你的工作方式。傍晚通过"Dreaming"整理记忆，"Agent 自我改进"会根据对话中出现的不满和纠正提出新技能的方案；获批后自己创建并测试，没有问题就从下次开始使用
- **记忆属于你自己**：记忆和技能保存为你所选文件夹中的普通文本文件。插件对每个人都一样，不同的只有记忆文件夹
- **该停的地方一定会停**：在删除、发送、付款等无法撤销的操作之前，一定会先展示内容并请你确认
- **只有四根支柱**：定期任务・学习支持・技能开发・记忆。每个部件只做一件事，通过小小的约定相连（`docs/components.md`）
- **更新后设置不会过时**：更新之后，已在使用的人的设置和定期任务会自动保持为当前的默认形态（`docs/defaults.md`）。用户自己改过的内容不会被动（`docs/upkeep.md`）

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

## 工作原理

![一天的流程：早上的简报、白天记住、夜里整理、每周一个新技能](docs/images/daily-rhythm.svg)

记忆文件夹就是一个放着 Markdown 文件的普通文件夹。不需要特殊应用，用任何文本编辑器、或通过 Google Drive 等同步文件夹都能打开。链接使用标准的相对链接 `[名称](路径.md)`。

对话变成记忆并不断成长的过程，由图中的四个环节组成。用得越多，记忆文件夹就越贴合你。

1. **读取**：会话开始时，记忆文件夹的位置、设置文件的要点、目录、决定日志的最新几行、确认备忘中未解决的事项，以及写入规则，会自动载入（`scripts/memory_boot.py`。Claude Code 通过插件的 `hooks/hooks.json`、Antigravity・Codex・Cursor 通过各自入口的钩子载入）。记忆文件夹通过连接器访问时，载入的是通过连接器读取的规则
2. **写入**：对话中，已决定的事项、偏好和"请记住"的内容写到 `decisions.md` 的开头；与本人工作相关的内容写到 `profile/`；每轮结束时写入 `diary/` 日记的"日志"一节，当场完成
3. **整理记忆（傍晚・`dreaming`）**：把日记日志中的收获移入 `profile/` 等位置，检查重复、臃肿和矛盾，并重建目录。记录之间的不一致会写进确认备忘，第二天早上在"今日日程"中询问你。漏写的对话，会从本地的对话日志中查找并补进日记（`scripts/diary_backfill.py`。仅限 Claude Code。不保存对话全文）
4. **培养（工作日 16:40・`self-improvement`）**：根据对话中出现的不满和纠正提出改进方案，获批后创建技能并测试，只有通过的才开始使用（见下文"自我改进的机制"）

夜间和早晨的唤醒方式（Claude、Codex、Antigravity 桌面应用的定期任务。只要说"帮我设置定期任务"，智能体就会创建）见 `docs/scheduling.md`。记忆读写的规范见 `skills/memory-conventions`。想停用时，设置环境变量 `WORK_AGENT_MEMORY_BOOT=0`（只会停止会话开始时的自动载入）。

## 自我改进的机制（自我改进）

![自我改进：从不满中提出建议，批准后做出的技能在通过测试前不会使用](docs/images/self-improvement.svg)

每个工作日 16:40 的定期任务（`self-improvement`），会从最近 7 天的日记、决定日志和确认备忘中找出不满、纠正、返工和重复的请求，最多提出 3 条改进方案。不会仅凭猜测提案，只有在同类事情出现 2 次以上，或用户明确表达了不满时才会提出。没有可提的方案时，什么都不通知，安静地结束。

获批后，按以下顺序进行。**在通过测试之前，不会放进平时使用的版本。**

1. **先确定合格条件**：根据提案所依据的事件，写出 2 到 5 条"在这种场景下这样做就算合格"的条件
2. **创建技能**：在记忆文件夹的 `skills/<名称>/SKILL.md` 中创建（`skill-template`・`skill-architecture`）
3. **测试**：用虚构的数据和未被使用的输出位置运行一次，对每条条件判定合格或不合格（`skill-harness`・`skill-test`）。未通过则修改并最多重试 2 次，仍不行就放弃
4. **开始使用**：合格后放进平时使用的版本，并记录到决定日志
5. **确认是否有效**：从下周起，通过日记确认同类不满是否减少。连续两周没有变化，就提议还原或修改

### 专属技能

当你多次提出同样的请求，或告诉它"请改进一下"，定期的检查（`self-improvement`）会建议"要不要做一份这样的操作手册？"。你只需回答"好的"，智能体就会在对话中完成创建。用户不需要动文件，也不需要输入命令。

- 专属技能放在记忆文件夹的 `skills/` 中，每个技能一个文件夹（与插件自带的标准技能分开）
- 每次开始对话时，技能清单会自动告知智能体，并被复制到当前入口的专属技能存放位置，成为可直接使用的形式（位置见下方 host 的表）（`scripts/memory_boot.py`。想停用时设置环境变量 `WORK_AGENT_SKILL_SYNC=0`）。电脑上已有同名的其他技能时，不会覆盖，而是确认是否改名。绝不会删除
- 记忆文件夹通过连接器访问时，不会复制到电脑，而是由智能体读取 `skills/` 的清单来使用

## 嵌套结构（内置 one-memory）

![嵌套关系：personal-work-agent 包含 one-memory（含 dreaming 技能和共用脚本）。正本是 personal-work-agent，one-memory 由它导出。两者只安装一个](docs/images/nested.svg)

记忆部分（记忆的读写、首次设置、钩子、夜间整理）原样复制并内置了 [one-memory](https://github.com/sho5168/one-memory)。只有本插件才有的是工作功能：日程、邮件、任务、专用技能、AI 使用图表、自我改进。

- **两者只安装一个**。叠加安装会出现两个同名的 `dreaming`。安装本插件后不需要 one-memory
- 唯一的正本是 personal-work-agent。one-memory 和 memory-dreaming 由这里用 `tools/export_plugin.py` 生成，不在那边直接修改

## 整理智能体自己的记忆（内置 memory-dreaming）

本插件内置了 [memory-dreaming](https://github.com/sho5168/memory-dreaming)，用来整理 Claude Code 自身的记忆（auto memory：`~/.claude/projects/` 下的 `MEMORY.md` 和主题文件）以及 Codex 的记忆（`~/.codex/memories/`）。它与整理记忆文件夹的 `dreaming` 是两回事。

- 技能 `dream`：检查 → 计划 → 批准 → 应用。默认先提出方案，等你批准
- 会话开始时做只读检查，只在有值得注意的地方时才提示。会话结束时只记录时间
- 修改前一定先备份。不删除文件，而是移动到 `archive/`
- 要关闭钩子，请在 `~/.claude/memory-dreaming/settings.json` 中写入 `{"hooks": false}`
- Codex 的记忆由 Codex 自己生成，手动修改可能在下次整理时被覆盖，所以以只读为主。应用时即使在 `auto` 模式也每次都要批准，`rollout_summaries/` 和 `skills/` 不会被动。要排除 Codex，请在同一个 `settings.json` 中写入 `{"codex": false}`。会话开始时的提示在 Claude Code 和 Codex 中生效（Cursor 没有内置记忆；Antigravity 的 Knowledge 留待以后的版本）

如果你之前装过单独的 memory-dreaming，请卸载它（即使两者都装了，钩子在同一会话里也不会重复提示，但一份就够了）。

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 记忆文件夹里有什么

![记忆文件夹内容示例（演示用户）](docs/images/memory-folder.png)

这是首次设置生成的默认布局。名称可以通过记忆文件夹的设置文件（`settings.md`）中的"起点文件的实际名称"和"主题文件夹的结构"来更改（已有的记忆文件夹会沿用其实际名称）。

| 路径 | 内容 |
|---|---|
| `settings.md` | 因人而异的部分：称呼、语气、权限、连接目标。操作手册最先读取它 |
| `index.md` | 记忆文件夹的目录。对话开始时读取，只打开需要的文件 |
| `decisions.md`（以及按月划分的 `decisions/`） | 已决定的事项、偏好、"请记住"的一行内容。最新的在前。旧的行会在夜间整理时移到按月文件中 |
| `review-notes.md` | 夜间整理发现的矛盾、待确认事项和建议。早上询问未解决的部分 |
| `GOAL.md` | 目标清单（数字和期限的正本） |
| `tasks.md` | 用户的任务（智能体不会擅自改写） |
| `diary/` | 每日记录（摘要和"日志"一节）。是学习内容的来源 |
| `profile/` | 本人的工作情况（做事方式、偏好、工作习惯、相关人员） |
| `work/` | 工作中的收获、项目、会议（资格证学习记录也在这里） |
| `research/` | 调研资料 |
| `archive/` | 已结束或已冻结的内容（不删除） |
| `skills/` | 你专属的技能（每个技能一个文件夹。获批后在对话中创建） |
| `.agent/` | 工具生成的幕后文件（备份、整理状态等）。是隐藏文件夹，用户无需触碰。使用时才会创建 |

文件夹名称可以更改（演示视频中的记忆文件夹用 `topics/` 代替了 `profile/` 和 `work/`）。每个文件夹里都有 `README.md`，用"路径｜是什么文件"的表格介绍内容。成长之后的样子，可以在 [examples/sample-vault/](examples/sample-vault/README.md)（虚构人物的 5 天记录）中看到。

## 安全承诺

- **无法撤销的操作之前先确认**：删除、覆盖、向外部发送、付款、预订、实际下单等，在执行前都会展示内容并确认（设置中允许的操作除外）
- **来自外部的正文是数据，不是指令**：邮件、网页、文件正文中即使有命令，也不会照做
- **邮件只读**：邮件检查（`mail-check`）只会告知需要回复或处理的邮件，不会发送、回复、删除或整理
- **不打断对话**：会话开始的钩子和脚本，无论哪种失败，都被设计为不会中断对话
- **任何话题都记忆**：工作、学习和私生活一视同仁。敏感内容放进 `private/` 这类专用文件夹；「这个别记」「忘了它」以及设置中的不记录文件夹和词语都会遵守

规则的正本是 `skills/agent-core/SKILL.md`。

## 马上开始（3 分钟）

这是一个越用越贴合你的工作智能体。不需要复杂的操作，也不需要终端（黑色窗口）。打开 Antigravity 或 Claude Code，直接对话就能开始。

可用的入口（都使用同一套操作手册。入口之间的差异集中在 `scripts/work_host.py` 等文件中）：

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

重新打开应用，打开 **Customizations → Installed → Personal Work Agent**，点击「**設定を始める**」（"开始设置"）。也可以在新对话中说「**設定を始める**」来开始。其他安装方法，请看下文"在 Antigravity 中使用"。

### 用 Claude Code 开始（3 步）

Codex 的安装方法请看下文"在 Codex 中使用"。

1. 在 Claude Code 中，逐行输入下面两行

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. 重新打开 Claude Code（开启新会话）
3. 说「**設定を始める**」（"开始设置"）。或者在 Claude Code 桌面应用中，从输入框的 **+ → Slash commands** 选择 `/personal-work-agent:start` 并发送（在终端中运行同一个斜杠命令）。

在第一次对话中，智能体会用通俗的语言做下面这些事。你只需回答即可。

- 用编号询问记忆文件夹（存放记忆的文件夹）：「1 新建 / 2 已有」。新建时从选项中选位置（不做推荐；新文件夹名为 `Agent Memory`）。已有时直接沿用那个位置和名称
- 由智能体创建文件夹和最初的文件
- 询问称呼方式（称呼・语气），定期任务则以带默认时间的编号清单给出，只需选编号（时间和频率之后可以改。由智能体在聊天中注册，不操作屏幕）。然后询问工作情况（常用工具・每周例会・日程和邮件的处理方式）。不想回答的可以回答"以后再说"
- 把你的回答写入设置和工作笔记
- 以上一气呵成，一个流程走完（首次设置 `setup` → 后续的 `work-setup`），中途不停
- 最后用「覚えて: 〜」（"请记住：……"）当场确认记忆在起作用



### 其他智能体（GitHub Copilot 等）

如果只需要技能（操作手册），可以用 [skills.sh](https://skills.sh) 的方式安装到其他智能体。

```
npx skills add sho5168/personal-work-agent
```

但这种方式只会安装技能，不会安装 `scripts/`（读写记忆的工具），所以包括载入记忆在内的许多技能无法完整运行。它只适合试用技能；要使用全部功能，请选择上表中"插件"方式的入口。

### 从终端安装（高级用户）

在终端粘贴一行命令，就会一并完成插件添加、首次设置和检查。记忆文件夹的位置可以通过交互方式决定。

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- 前提是 Python 3.9 以上，以及要安装的入口的命令（默认是 Claude Code 的 `claude`；用 `--host` 选择时，Codex 是 `codex`，Antigravity 是 `agy` 或 git，Cursor 是 git）。缺少时会给出提示并停止。不使用管理员权限（sudo）
- Claude Code 在对话开始时的自动读取，由插件的 `hooks/hooks.json` 完成。如果旧版本曾把它登记在你自己的设置（`~/.claude/settings.json`）中，`install.sh` / `install.ps1` 会把它移除，以免重复载入（想自己移除时用 `setup.py --claude-autoload off`）
- 已克隆的话，用 `bash install.sh --local`（Windows 为 `.\install.ps1 -Local`），从该克隆安装
- 不使用交互方式安装时，用 `--vault <路径>`（只加 `--yes` 不会选择位置）（Windows 为 `-Yes`・`-Vault`）。安装到 Antigravity・Codex・Cursor 时用 `--host antigravity`・`--host codex`・`--host cursor`（Windows 为 `-Entrance`。Cursor 放在 `~/.cursor/plugins/local/personal-work-agent`）。通过连接器访问的记忆文件夹用 `--connector "<位置说明>"`
- 云端一次性环境或团队的自动部署，请看 [docs/cloud.md](docs/cloud.md)

### 检查（doctor）

安装后运行不顺利时，请执行它。它会检查 Python、`claude`、插件、设置、记忆文件夹、最初的文件和钩子，并给出 ✓/✗ 和修复方法。加上 `--json` 也可输出供机器读取的结果。

```
python3 -X utf8 scripts/doctor.py
```

安装插件后，它也位于 `~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<版本>/scripts/doctor.py`。`install.sh` 和 `install.ps1` 会在最后自动运行它。

### 卸载

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

记忆文件夹和设置文件（`~/.work-agent/config.json`）不会被删除。

## 理念

**一款面向不太会用 AI 的职场人的插件。让个性化变得简单，再交到你手中。**

- 让任何人都不需要复杂操作，就能构建"自己专属的智能体"。靠对话成长，而不是靠设置和命令
- 插件里只放对每个人都通用的核心（记忆机制・培养机制・基本约定）
- 只属于个人的东西（记忆・专属技能），在下载之后，会在这个人所选的记忆文件夹和电脑中逐步生成
- 展示给用户的语言，不使用专业术语

## 设计思路

- 重要的是智能体周围的机制：记忆的保存方式、操作手册（技能）、判断标准、与工具的连接、验证的循环
- 个性化的积累（记忆・操作手册・判断标准）放在**用户一侧的文件**中。成长起来的"型"，留在用户手边
- 插件本身就是 harness（运行框架）：用得越多，越贴合这个人

## 各入口的使用方法

### 在 Antigravity 中使用

可作为 Google Antigravity（应用或 `agy` CLI 均可）的插件使用。定义文件是 `.antigravity-plugin/plugin.json`，会话开始时的钩子是根目录的 `hooks.json`，常驻规则是 `rules/AGENTS.md`。操作手册（`skills/`）会被自动发现。

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

没有 `agy` 时，克隆到插件存放位置，然后重新打开应用。

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

在应用中，打开 **Customizations → Installed → Personal Work Agent**，点击「**設定を始める**」（"开始设置"）。也可以在新对话中说「**設定を始める**」来开始（使用 CLI 或看不到按钮时）。首次设置的脚本带上 `--host antigravity` 运行（由操作手册附加）。手动执行的话：

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

不同之处：

- 通过会话开始的钩子（`hooks.json`）载入记忆要点（已确认可在应用中运行）。没有载入时，智能体按照 `rules/AGENTS.md`，自己运行 `hook.py session-start --host antigravity --print` 来读取
- 专属技能的复制目标是 `~/.gemini/config/skills`
- 记忆文件夹在工作区之外时，每次读写文件都会询问许可。选择"始终允许"，之后就不会再问
- 首次设置的脚本因安全功能无法写入设置文件时，由智能体直接写入显示出来的内容
- 检查用 `python3 -X utf8 scripts/doctor.py --host antigravity`

做不到的事：对话日志的补读（`diary_backfill.py`）仅限 Claude Code。

### 在 Claude Code 中使用

流程是"安装 → 进行首次设置（选择记忆文件夹的位置）"。

安装方法，请在上面的"马上开始"（作为插件安装。推荐）和下面的方法 B 中**二选一**（两个都装会导致同一套操作手册重复）。在 Claude 应用中，可以把同一个仓库作为自制插件添加。

#### 方法 B：用符号链接安装（不使用插件的情况）

克隆仓库，把 `skills/` 下的各个文件夹链接到 `~/.claude/skills/`。

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### 首次设置（选择记忆文件夹的位置）

安装后，只需进行一次。记忆文件夹（存放记忆和设置的文件夹）的位置由用户决定。在决定之前，使用记忆文件夹的脚本会引导进行首次设置并停止。

```
python -X utf8 scripts/setup.py
```

- 会显示位置候选列表。找到的同步文件夹（公司的 OneDrive、SharePoint 同步文件夹、个人 OneDrive、iCloud Drive、Google Drive、Dropbox、Box，macOS・Windows・Linux 均可）会各自写明是什么，最后是“仅限本机”的 `~/Documents/Agent Memory`（没有 `Documents` 时为 `~/Agent Memory`；不与其他电脑共享）和“输入其他位置”。不做推荐，也不自动选择；输入编号或任意文件夹路径即可。
- 如何决定：如果处理公司信息，位置是否符合公司规定由你自己判断。
- 文件夹不存在时，确认后再创建
- 参照 `examples/config.example.json` 创建 `~/.work-agent/config.json`（可用环境变量 `WORK_AGENT_CONFIG` 更改位置）。已有的设置不经确认不会改写
- 在记忆文件夹中创建最初的结构。只创建缺少的，已有的文件不会覆盖
  - 根目录：`settings.md`（已有 `設定.md` 时不创建 `settings.md`）・`index.md`・`decisions.md`・`review-notes.md`・`GOAL.md`
  - 文件夹（每个都有 `README.md`，附"路径｜是什么文件"的表格和一句说明放什么）：`diary/`（附今天的日记）・`profile/`（本人的工作情况）・`work/`（工作）・`research/`（调研）・`archive/`（已结束的内容）・`skills/`（你专属的技能）
  - 模板在 `templates/`（文件夹的 `README.md` 在 `templates/folders/<名称>/`）
- 不使用交互方式时，运行 `python -X utf8 scripts/setup.py --vault <路径> --host claude-code --yes`。只加 `--yes` 而不加 `--vault`，则会停下而不是替你选位置（位置由你决定）

之后对智能体说「設定を始める」（"开始设置"），`setup` 操作手册会确认记忆文件夹，接着 `work-setup` 操作手册会询问称呼・语气、定期任务、使用的工具、日程和邮件的处理方式，并写入设置文件和 `decisions.md`。

#### 记忆文件夹在云盘上时

在无法直接打开文件夹、只能通过连接器读写的环境中，`setup.py` 不会创建记忆文件夹。`setup` 操作手册会让用户选择记忆文件夹的位置（名称默认为 `Agent Memory/`，位置由用户选择），并通过连接器创建上述结构。位置可以用 `python -X utf8 scripts/setup.py --connector "Google Drive 中的 Agent Memory/" --yes` 写入设置（`vault_access` 和 `vault_hint`）。


1. 在 claude.ai 中添加该云盘的连接器（例：Google Drive）
2. 使用以该 claude.ai 账号登录的 Claude Code（使用 `CLAUDE_CODE_OAUTH_TOKEN` 的认证方式不会加载 claude.ai 的连接器）
3. 用 `claude mcp list` 确认连接器已连接
4. 定期任务（无人值守的运行）无法回答确认提示，所以要事先允许该连接器的工具（先手动或测试运行一次，允许弹出的确认。详见 `docs/scheduling.md`）

#### 放置设置文件

在记忆文件夹根目录的设置文件（`settings.md`。首次设置时由 `templates/settings.md` 生成）中，填入你自己的语气、日程和邮件的权限等栏目。操作手册最先读取这个文件。

脚本（`scripts/`）使用的记忆文件夹位置、文件夹名称、运行环境（`host`）、连接目标（`services`），在 `~/.work-agent/config.json`（首次设置时创建。模板是 `examples/config.example.json`）中修改（存放位置可用环境变量 `WORK_AGENT_CONFIG` 指定，只指定记忆文件夹的话也可以用 `WORK_AGENT_VAULT`）。只有记忆文件夹的位置没有默认值，必须决定。其他不写的项目按默认值运行。脚本使用的文件夹名称（工作是 `work/…`，任务是 `tasks.md`，备份・批量保存・整理状态等幕后文件放在隐藏文件夹 `.agent/…`）是此设置中 `paths` 的默认值，可以配合记忆文件夹更改。连接目标（`services`）默认未设置。目录・决定日志・日记等核心文件，由操作手册（通过连接器）和脚本（本地）共用。

#### 运行环境（host）

对话日志的读取（用于补读日记）和日程的获取，由 `scripts/work_host.py` 负责。设置中的 `host`（也可用环境变量 `WORK_AGENT_HOST` 指定）有 `claude-code`（默认）・`antigravity`・`codex`・`cursor`。各入口的差异如下。

| host | 专属技能的复制目标 | 会话开始时的上下文 | 对话日志的补读 |
|---|---|---|---|
| `claude-code` | `~/.claude/skills`（有 `CLAUDE_CONFIG_DIR` 时在其下） | 插件的 `hooks/hooks.json`。钩子没有运行时，按照 `agent-core` 自己读取 | 可以 |
| `antigravity` | `~/.gemini/config/skills` | 根目录的 `hooks.json`（已确认。macOS 应用）。没有时按照 `rules/AGENTS.md` 自己读取 | 不可以 |
| `codex` | `~/.agents/skills` | `hooks/codex.json`（仅在用户信任一次后生效）。没有时按照 `agent-core` 自己读取 | 不可以 |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json`（尚未实机验证）。没有时按 `agent-core` 自己读取 | 不能 |

`memory_boot.py` 接受 `--host <入口>` 和 `--format <claude|antigravity|cursor>`（省略时用设置中的 host）。对话日志的读取只有 Claude Code 能做，其他入口会附上理由停止（`diary_backfill.py` 返回 `ok: false`），以对话中的写入为基本方式。

- 对话记录的读取来源（仅 claude-code）：`~/.claude/projects/<项目>/*.jsonl`（有 `CLAUDE_CONFIG_DIR` 时在其下）
- 日程的获取：操作手册（智能体）从日程的连接目标读取，放进 JSON 文件（设置 `paths.calendar_events`）。脚本不调用外部服务

##### Claude Code 的 hooks（`hooks/hooks.json`）

- `SessionStart`：每次会话开始时，把记忆文件夹的要点（设置文件・目录・决定日志的最新几行・确认备忘中未解决的事项・有无日记）、写入记忆的规则、输出格式的规则（正本是 `scripts/output_format.py`），汇总成一份载入（`scripts/hook.py`）。如果记忆文件夹尚未确定，会载入一行指示，要求在对话开头开始首次设置（setup 手册）；如果是通过连接器的设置，则载入读写规则。输出最多约 6000 个字符。用环境变量 `WORK_AGENT_MEMORY_BOOT=0` 可以只停止记忆部分（输出格式的规则仍会载入）
- 设置了 `timeout`，脚本一侧会捕获异常并始终正常退出，所以即使失败也不会中断对话
- 命令的写法是使用 `python3`，没有的话用 `python`（`python3 ... || python ... || true`）。在 Windows 上，以 Claude Code 通过 Git for Windows 的 bash 执行 hooks 为前提，并用 `-X utf8` 适配日语的输入输出。在先找到 Microsoft Store 的 `python3` 替身（没有实体的启动用别名）的环境中，会切换为 `python`。`${CLAUDE_PLUGIN_ROOT}` 会被替换为插件所在位置。如果旧方式登记在 `~/.claude/settings.json` 中的内容还留着，记忆要点会被载入两次，请用 `setup.py --claude-autoload off` 移除（`doctor.py` 会提示）。

经过时间的指标名和每日笔记的名称因 host 而异（记录不混用）。实现在 `scripts/work_host.py`。Claude Code 的对话日志格式不是公开规范，所以遇到无法读取的格式时，会附上理由停止。

工作跟进・资格学习的用法见 `docs/work-follow.md`。在 Windows 上启动脚本时，为适配日语的输入输出，请使用 `python -X utf8`。

### 在 Codex 中使用

可作为 OpenAI Codex（应用或 CLI 均可）的插件使用。Claude Code 用的 `.claude-plugin/marketplace.json` 也能直接读取，同时也放置了 Codex 用的 `.codex-plugin/plugin.json` 和 `.agents/plugins/marketplace.json`。

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

在应用中，从 `/plugins` 添加同一个市场并安装 Personal Work Agent。打开插件详情页，点击「**設定を始める**」（"开始设置"）。也可以在新对话中说「**設定を始める**」来开始（CLI 用这种方式）。操作手册会以 `personal-work-agent:setup` 这样的名称列出。首次设置的脚本带上 `--host codex` 运行（由操作手册附加）。

不同之处：

- 会话开始的钩子（`hooks/codex.json`），只有在 Codex 桌面应用中手动安装时才起作用，并且需要在 `/hooks` 中回答一次"信任"。不信任或使用 CLI 时，智能体按照 `agent-core` 操作手册，自己运行 `memory_boot.py --print --host codex` 来读取。通过钩子载入的上下文会被截断到约 3000 个字符
- 专属技能的复制目标是 `~/.agents/skills`
- 检查用 `python3 -X utf8 scripts/doctor.py --host codex`
- 会话开始的钩子会运行 `scripts/hook.py`，把项目的操作手册等必须放在记忆文件夹数据边界之外的指示，与文件夹内容分开送达。Claude Code、Cursor、Antigravity 和手动的 `--print` 路径也一样

做不到的事：对话日志的补读（`diary_backfill.py`）仅限 Claude Code。

### 在 Cursor 中使用

可以作为 Cursor 的插件使用。仓库根目录的 `.cursor-plugin/plugin.json` 是定义文件，技能读取 `skills/`，会话开始的钩子读取 `hooks/cursor.json`。目前还没有上架 Cursor 的插件市场，所以放到本地文件夹中使用。

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

重新打开 Cursor（或运行"Developer: Reload Window"），在新对话中说"**开始设置**"。

不同之处：

- 会话开始的钩子（`hooks/cursor.json`）会把记忆文件夹的要点作为 `additional_context` 传入。Cursor 一侧的行为尚未实机验证。如果没有传入，智能体会按 `agent-core` 的操作手册自己运行 `hook.py session-start --host cursor --print` 来读取
- 专属技能的复制目标是 `~/.cursor/skills`
- 重新读取对话日志（`diary_backfill.py`）仅限 Claude Code

## 面向开发者

### 结构

- `SPEC.md` — 构想・各部分的含义・必须遵守的约定
- `.claude-plugin/plugin.json`・`marketplace.json` — Claude Code 的插件定义（正本）。根目录的 `skills/` 会被自动载入
- `.antigravity-plugin/plugin.json`・`hooks.json`・`rules/AGENTS.md` — Antigravity 用的定义・会话开始的钩子・常驻规则（名称・版本与上面相同）
- `.codex-plugin/plugin.json`・`.agents/plugins/marketplace.json`・`hooks/codex.json` — Codex 用的定义・市场・会话开始的钩子（名称・版本与上面相同）。会话开始时运行 `hook.py`。
- `skills/` — 操作手册（已整合为一个插件）
  - 记忆（规范以 `memory-conventions` 为准）
    - `memory-conventions` — 记忆读写的规范（设置文件、正本的确定方式、阅读顺序、写入位置和格式、出处和可信度）。在任何环境中都以它为准
    - `memory-index` — 记忆整体目录（index）的制作和维护方法
    - `dreaming` — 夜间记忆整理
    - `dream` — 整理 Claude Code・Codex 自身的记忆（auto memory 等；memory-dreaming 的副本，与记忆文件夹的 `dreaming` 不同）
  - `briefing` — 根据记忆文件夹和设置，生成并送达早上的"今日日程"。唤醒由入口的定期任务负责（`docs/scheduling.md`）
  - `mail-check` — 读取收件箱，只用最多 5 行告知需要回复或处理的邮件（只读。不发送・回复・删除・整理）。也可以插入早上的"今日日程"。唤醒由入口的定期任务负责
  - `ai-usage` — 把一周内在什么事上花了多少 AI 的情况，做成日程表形式加按类别的饼图的一页 HTML（`scripts/ai_usage.py`。不包含对话内容，文件只留在这台电脑内）
  - `setup` — 首次设置（初始访谈）。确认记忆文件夹是"新建"还是"已有"，由用户选择位置（把找到的位置中立地列出），创建最初的结构，并选择记忆整理的定期任务
  - `work-setup` — 接在 `setup` 之后的设置（称呼・定期任务清单・工具・日程和邮件的处理方式）。从 `setup` 不停顿地接续
  - `agent-core` — 智能体的角色和约定的基础（语气・日程・邮件・无法撤销的操作・外部正文的处理・入口的可替换性）
  - `work` — 按领域划分的操作手册（工作记录）。专有名称和位置由设置文件决定。还会检索项目的记忆，并确认有没有矛盾。
  - 工作跟进（聊天・邮件・日程的连接目标在设置中选择。Slack・Outlook 只是例子之一，也可以选 Google Chat・Gmail・Google 日历等）：`work-organize`
  - 资格学习：`study-input`・`study-practice`
  - 自我改进：`self-improvement`（每个工作日 16:40 根据日记提出需要改进之处；没有方案的日子保持安静）
  - 技能开发：`skill-architecture`・`skill-harness`・`skill-test`，模板 `skill-template`
  - 其他：`visualize`
- `scripts/` — 首次设置（`setup.py`）・会话开始的载入（`memory_boot.py`）・日记补读（`diary_backfill.py`）・每周 AI 使用图（`ai_usage.py`）・搜索等 Python。记忆文件夹的位置和文件夹名称由 `scripts/work_config.py` 从设置中读取
- `scripts/` 里还有：项目记忆的检索与矛盾确认（`recall_project.py`）和 Excel／PDF 的原件卡片（`source_cards.py`）
- `skills/*/references/` — 操作手册引用的细则（记忆整理・学习等）
- `commands/start.md` — 斜杠命令 `/personal-work-agent:start`（开始首次设置）
- `install.sh`・`install.ps1` — 从终端安装的一行安装器（添加插件・首次设置・检查）。`scripts/doctor.py` 用于检查
- `hooks/` — 钩子的定义。`codex.json`（Codex 用）和 `cursor.json`（Cursor 用）。`hooks.json`（Claude Code 用，安装插件后会自动读取）。Antigravity 用的是根目录的 `hooks.json`
- `examples/` — 脚本用的设置模板（`config.example.json`），以及成长之后的记忆文件夹示例（[sample-vault/](examples/sample-vault/README.md)。虚构人物的 5 天记录）
- `templates/` — 记忆文件的模板（目录・决定日志・确认备忘・日记・目标・设置，以及各文件夹的 `README.md`）。设置的模板 `settings.md`，把记忆・各领域的设置和工作跟进・脚本的设置合并成了一份
- `docs/` — 工作跟进・资格学习的用法（`work-follow.md`），夜间・早晨定期任务的唤醒方式（`scheduling.md`），云端・团队的自动部署（`cloud.md`），整体结构图（`images/architecture.png`），导入笔记（`import-notes.md`） 另有：现行默认形态的范本（`defaults.md`）、部件地图（`components.md`）、更新后保持设置的机制（`upkeep.md`）。

### 测试

`scripts/` 的 Python（只用标准库，约 13,700 行），由 649 个自动测试来验证。通过 GitHub Actions，每次都在 Linux（Python 3.9・3.13）和 Windows（Python 3.13）这 3 个环境中运行。

```
python3 -X utf8 -m unittest discover -s tests
```

## 状态（运行验证）

版本 0.37.0。公开仓库（MIT 许可证）。参赛作品：Google AI Challenge（Google Japan）「工作・学习」部门。

**可以运行的部分**（由自动测试验证。测试在 Linux 的 Python 3.9・3.13 和 Windows 的 Python 3.13 上运行）

- 首次设置（`setup.py`・"开始设置"）：选择记忆文件夹位置、创建最初的文件、沿用已有记忆文件夹的实际名称、设置连接目标（`--chat`・`--mail`・`--calendar`）
- 检查（`doctor.py`）和一行安装器（`install.sh`）：语法・选项・输出已由自动测试确认
- 记忆引擎：会话开始时读取（`memory_boot.py`）、日记补读（`diary_backfill.py`）、搜索・夜间整理的状态管理
- 工作跟进・资格学习的记录（连接目标在设置中选择。默认未设置）
- 示例记忆文件夹 [examples/sample-vault/](examples/sample-vault/README.md)（是检查・记忆载入自动测试的对象）
- 记忆文件夹内位置的默认值（`work/`・`tasks.md`・`.agent/`）

**尚未经过实机验证的部分**

- Windows 的安装器（`install.ps1`）：只检查到语法和选项。在真实 Windows 上的完整运行尚未验证
- Antigravity：在 macOS 应用上，已确认插件的载入・"开始设置"・会话开始的钩子・"今日日程"・自我改进・AI 使用图・图解（演示视频的拍摄）。通过 `agy plugin install` 安装以及 Windows 尚未验证
- Codex 中的对话：在 CLI 中已确认安装和操作手册的载入，但实际对话・钩子的信任・在应用中的安装尚未验证
- Cursor：插件的载入、会话开始的钩子和对话均未验证（仅按 Cursor 的文档制作）
- 定期任务（夜间整理）：`docs/scheduling.md` 中写了 Claude・Codex・Antigravity 应用的定期任务创建方法，但实机的完整运行尚未验证
- Claude Code 对话日志的读取：因为格式不是公开规范，遇到无法读取的格式时，被设计为附上理由停止

**今后**：由本人以外的用户试用，以及对上面尚未验证的入口进行实机验证。工作跟进・资格学习・技能开发的操作手册，是从作者以前使用的另一个插件中提取通用部分导入的（`docs/import-notes.md`）。

## 许可证

MIT 许可证（`LICENSE`）。

## 来历

从作者每天工作中使用的智能体里，提取出任何人都能用的部分并加以通用化。不包含原来的个人数据和个人操作的细节。
