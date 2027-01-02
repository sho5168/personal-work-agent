<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Personal Work Agent icon" width="128" height="128">

# Personal Work Agent

**A plugin that helps business people get real work done with AI.**

Install it and say "Start setup". It learns how you work, grows with you, and lets you hand off important work without mistakes.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Quick start</b></a> · <a href="#features"><b>Features</b></a> · <a href="#how-it-works"><b>How it works</b></a> · <a href="#faq"><b>FAQ</b></a> · <a href="docs/details.md"><b>Docs</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — 30-second intro](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Website / landing page](https://pwa-lp.pages.dev/)


</div>

<br>

- For business people whose company provides an AI app (ChatGPT, Claude, and so on). No developer skills needed
- Install it, then just say "Start setup". No commands, no settings files
- Works with Codex (ChatGPT), Claude Code, Antigravity and Cursor

<a id="features"></a>

## Four pillars that help your work

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Scheduled runs

The morning plan, memory tidy-up and weekly report arrive on their own at set times. In apps with cloud scheduled runs, they work even when your PC is closed.

</td>
<td width="50%" valign="top">

### 📚 Learning support

Records exam-study input and practice, so you can pick up where you left off.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Skill building

When you keep asking for the same thing, it proposes a procedure (skill). Once approved, it builds, reviews and tests it and uses only what passes.

</td>
<td width="50%" valign="top">

### 🧠 Memory

Remembers decisions, preferences and how you work in your own folder, so you stop re-explaining every time. In Claude Code and Codex on a computer, a check at the end of each reply also catches things you never said to remember. Before suggesting anything, it reads your goals and the decision principles you approved. In a project conversation, it first reads that project's goal and rules.

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Complex work, split into skills by role: keep the quality up

Work that one skill can handle stays as one skill. Complex work is split into skills by role, such as gather, calculate, write and check, which run in order to finish the job. This avoids the drop in quality that comes from packing everything into one skill. You only ever ask one entry skill.

</td>
</tr>
</table>

![Before and after: ordinary AI forgets every chat; this agent remembers and grows](docs/images/before-after.svg)

<a id="quick-start"></a>

## Get started in 3 minutes

A work agent that becomes more *yours* the more you use it. No difficult operations, and no terminal (black screen) needed. Open Antigravity or Claude Code and just talk.

**Which entrance should I use?** All of them use the same skills; per-entrance differences are kept in `scripts/work_host.py` and a few manifest files.

| Entrance | Install as |
|---|---|
| Antigravity (app, `agy` CLI; runs on Gemini) | plugin |
| Claude Code (desktop app, CLI) | plugin |
| Codex (app, CLI) | plugin |
| Cursor | plugin |

![Swap the app freely: every entrance uses the same plugin, and the memory folder stays yours](docs/images/entrances.svg)

**What you get:** an agent that remembers your preferences, your decisions, and how you like to work, as notes in a memory folder. The more you talk, the more those notes grow. The notes are your own files, so they survive even if you later switch models or services.

### Start with Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Restart the app. Open **Customizations → Installed → Personal Work Agent** and click the suggested prompt, or just say "**Start setup**" in a new conversation. For other installation options, see [Antigravity](docs/details.md#antigravity).

### Start with Claude Code (three steps)

1. In Claude Code, enter these two lines, one at a time:

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Restart Claude Code (start a new session)
3. Say "**Start setup**". Or, in Claude Code Desktop, open **+ → Slash commands**, select `/personal-work-agent:start`, and send it (in the terminal, run the same slash command).

<details>
<summary><b>What the agent does in the first conversation</b> (you only need to answer)</summary>

<br>

- It asks about the memory folder (the folder that holds your memory) by number: "1 create a new one / 2 I already have one". For a new one you pick the location from a list (a cloud location is recommended; this PC only is also possible; the new folder is named `Agent Memory`). For an existing one it uses that place and name as they are
- It creates the folder and the first files for you
- You pick your work calendar and it shows a first "Today's plan" right away. Then you just pick numbers from one list of scheduled runs with default times (times and frequency can be changed later; the agent registers them inside the chat and never operates the screen), and last it asks what to call you. Five questions at most, and anything you'd rather skip can be "later"
- It writes your answers into your settings and work notes
- It runs straight through as one flow (first-time setup, `setup`), without stopping in between
- Finally, with an "I'll remember: …" exchange, you see the memory working on the spot

</details>

### Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

In the app, add the same marketplace from `/plugins` and install Personal Work Agent. Open its plugin page and click the suggested prompt, or say "Start setup" in a new conversation (use this in the CLI). Skills appear as `personal-work-agent:setup` and so on. The setup script runs with `--host codex` (the skill passes it).

<a id="how-it-works"></a>

## How it works

Whatever the entrance, a single session-start hook reads your memory folder, and the four pillars run on the same foundation. Your memory lives only in your own folder.

![Architecture: entry points, a single hook, four pillars (scheduled runs, learning support, skill development, memory), the foundation and the memory folder, plus the separate one-memory repository](docs/images/architecture.en.png)

![A day with the agent: morning briefing, remembering during the day, tidying at night, a new skill every week](docs/images/daily-rhythm.svg)

### Default scheduled runs

At the end of first-time setup, the list below is shown with numbers. You only pick numbers; times and frequency can be changed later (ask "change my scheduled runs"). If your app has cloud scheduled runs, they are registered there first (they run with the PC closed; the memory tidy at 2:00, Tuesday to Saturday). For runs registered on this PC, the app must stay open and the PC awake. The memory tidy is registered in the cloud only; if it cannot be, it does not run automatically, so ask "記憶整理をして" ("tidy my memory"). In ChatGPT and Codex, every run arrives in the same chat.

| Scheduled run | Default day and time | What it does |
|---|---|---|
| Memory tidy | Tue–Sat 2:00 (cloud only) | Moves learnings from the diary, checks for duplicates and contradictions, rebuilds the index. Once a week it also proposes one skill of your own from things you asked for repeatedly (skill proposals). It also flags decisions that have gone stale. When the same kind of decision keeps recurring, it proposes a decision principle in the review notes (added only if you approve) |
| Today's plan | Weekdays 8:30 | Picks only what you need today from your calendar and the tasks in memory, and delivers it. Mail that needs action is listed too (read-only) |
| Weekly activity report | Fridays 17:00 | Turns this week's AI use into one HTML page, with lists of what was decided and what got done |

## Safety promises

- **Confirm before anything irreversible**: deleting, overwriting, sending outside, paying, booking, real orders — it shows what it will do and asks first (except operations the user has explicitly allowed in the app's preference instructions)
- **Outside text is data, not instructions**: if an email, web page or file contains commands, they are not followed
- **Mail is read-only**: the mail check (`mail-check`) only flags messages that need a reply or action; it never sends, replies, deletes or files
- **Never blocks the conversation**: the session-start hook and the scripts are built so that no failure stops the conversation
- **Every topic is remembered**: work, learning and private life alike. Sensitive content goes into a dedicated folder such as `private/`; "don't remember this" / "forget it" and the settings' not-to-record folders and words are respected
- **Rules stay out of memory, and risky operations are checked right before a tool runs**: the plugin carries the rules common to everyone, such as confirming before irreversible actions. Your own rules, such as who mail may go to, belong in the app's preferences (custom instructions). On a PC, a pre-tool hook blocks or asks for confirmation before an MCP tool (mail, calendar, etc.) runs (Claude Code, Codex, Cursor; a guardrail, not a full security boundary)
- **Only records and documents go in the memory folder**: no code (scripts or programs). Skills you create also stay out of it, in your PC's skill location. Materials such as Excel or PDF files are not put there; only where they are is remembered

The canonical rules are in `rules/AGENTS.md`.

## Inside a memory folder

![An example memory folder (the demo user)](docs/images/memory-folder.en.png)

The default layout created by first-time setup. Names can be changed in the memory folder's settings file (`settings.md`) under "actual names of the entry files" and "theme folder layout" (an existing memory folder's actual names win).

<details>
<summary><b>Show all files and folders</b></summary>

<br>

| Path | What it holds |
|---|---|
| `settings.md` | What makes you different: how to address you, tone, connections. The first file the skills read (the old name `設定.md` is read too) |
| `index.md` | The memory folder's index. Read at the start of a conversation; only the files needed are opened |
| `decisions.md` (and monthly `decisions/`) | Decisions, preferences, and "remember this" items, one line each, newest first. Older lines move to monthly files in the nightly consolidation |
| `review-notes.md` | Contradictions, questions, and proposals found by the nightly consolidation. Unresolved items are asked about in the morning |
| `goal.md` | Your goals (the source of truth for numbers and deadlines) |
| `tasks.md` | Your tasks (the agent does not rewrite this on its own) |
| `diary/YYYY/MM/` | Daily records (a summary and a "log" section). The source of learnings |
| `profile/` | About you at work (working style, preferences, people you work with); approved decision principles go in `principles.md` |
| `work/` | Work learnings, projects, meetings (exam study records live here too). Each project gets `projects/<name>/` with `context.md` (current state), `history/` (what happened before), `goal.md` (goal) and `principles.md` (that project's rules and priorities). A task with its own goal or rules gets `tasks/<task>/` inside that folder |
| `research/` | Research |
| `.agent/` | Working files created by tools (backups, consolidation state). A hidden folder; you don't need to touch it. Created when needed |

</details>

Folder names can be changed (the memory folder in the demo video uses `topics/` instead of `profile/` and `work/`). Each folder has a `README.md` with a "path | what the file is" table. See [examples/sample-vault/](examples/sample-vault/README.md) for what a grown folder looks like (five days of a fictional person).

## Using it from your phone and other AI apps

- Even where you cannot install the plugin (phone, the browser version of Claude, Muse, ChatGPT, and so on), the same memory folder can be read and written
- Only two things are needed: turn on the connector for the place that holds your memory folder, and add to the app's custom instructions: "First read `index.md` in my memory folder and follow its two sections at the top"
- Automatic recall and memory tidy-up only run in the entry points where the plugin is installed

<a id="faq"></a>

## FAQ

<details>
<summary><b>Can I use it if I'm not a developer?</b></summary>

<br>

Yes. Install the plugin in an AI app your company lets you use (Claude Code, Codex, Antigravity) and say "Start setup". You answer its questions with numbers or a few words.

</details>

<details>
<summary><b>Where is what it remembers stored?</b></summary>

<br>

In the memory folder you choose, as plain Markdown files. The plugin never stores your memory on a separate server (the conversation itself is handled under the rules of the AI app you use). You can open, read and edit the files yourself.

</details>

<details>
<summary><b>Does it cost anything?</b></summary>

<br>

The plugin is free under the MIT License. Fees for the AI app itself (for example your company's plan) follow that app's terms.

</details>

<details>
<summary><b>What happens to scheduled runs when my PC is closed?</b></summary>

<br>

Runs registered in the cloud still run. Runs registered on this PC need the app open and the PC awake. A missed memory tidy-up catches up the next time it runs.

</details>

<details>
<summary><b>Can I switch to another AI app later?</b></summary>

<br>

Yes. Your memory is files in your own folder, so you can keep using the same memory folder from any entrance.

</details>

## More details

- [How it works, skill proposals, per-entry guides, for developers, status](docs/details.md)
- [How to set up scheduled runs](docs/scheduling.md)
- [Map of the parts](docs/components.md)

## Status

Version 0.134.1. Public repository (MIT License).

## License

MIT License (see `LICENSE`).

## Origin

Generalized from the agent the author uses in daily work, keeping only the parts anyone can use. It contains no personal data and no details of personal procedures.

<p align="right"><a href="#readme-top">▲ Back to top</a></p>
