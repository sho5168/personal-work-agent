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

[![Personal Work Agent — 30-second intro](docs/images/pr-en.gif)](docs/images/pr-en.mp4)

[Website / landing page](https://pwa-lp.pages.dev/)


</div>

<br>

> [!NOTE]
> An entry to the Google AI Challenge (Google Japan), Work & Learning category.

- For business people whose company provides an AI app (ChatGPT, Claude, and so on). No developer skills needed
- Install it, then just say "Start setup". No commands, no settings files
- Works with Codex (ChatGPT), Claude Code and Antigravity (Cursor: awaiting a real-device check)

<a id="features"></a>

## Four pillars that help your work

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Scheduled runs

The morning plan, an email check, an evening memory tidy-up, and weekly/monthly reports arrive on their own at set times.

</td>
<td width="50%" valign="top">

### 📚 Learning support

Records exam-study input and practice, so you can pick up where you left off.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Skill building

When you keep asking for the same thing, it proposes a procedure (skill). Once approved, it builds and tests it and uses only what passes.

</td>
<td width="50%" valign="top">

### 🧠 Memory

Remembers decisions, preferences and how you work in your own folder, so you stop re-explaining every time.

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Business-skill audit: hand off important work without mistakes

Each time a business skill you chose to audit runs, a lightweight auditor checks every step of its procedure as done / not done / can't verify, with evidence. If nothing was missed it stays silent; if something was, it only reports (it never fixes things on its own).

</td>
</tr>
</table>

![Before and after: ordinary AI forgets every chat; this agent remembers and grows](docs/images/before-after.svg)

<a id="quick-start"></a>

## Get started in 3 minutes

A work agent that becomes more *yours* the more you use it. No difficult operations, and no terminal (black screen) needed. Open Antigravity or Claude Code and just talk.

**Which entrance should I use?** All of them use the same skills; per-entrance differences are kept in `scripts/work_host.py` and a few manifest files.

| Entrance | Install as | Status |
|---|---|---|
| Antigravity (app, `agy` CLI; runs on Gemini) | plugin | Verified on a real device (macOS app): from "Start setup" to "today's plan" and self-improvement. The demo video uses this entrance |
| Claude Code (desktop app, CLI) | plugin | Covered by automated tests and an end-to-end run |
| Codex (app, CLI) | plugin | Install and skill loading confirmed on the CLI; conversation awaiting real-device check |
| Cursor | plugin | Awaiting real-device check (built to Cursor's plugin format) |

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

- It asks about the memory folder (the folder that holds your memory) by number: "1 create a new one / 2 I already have one". For a new one you pick the location from a list (no recommendation; the new folder is named `Agent Memory`). For an existing one it uses that place and name as they are
- It creates the folder and the first files for you
- It asks what to call you and the tone you prefer, then shows the scheduled runs as one numbered list with default times, and you just pick numbers (times and frequency can be changed later; the agent registers them inside the chat and never operates the screen). Then it asks about your work (tools you use, weekly routines, how calendar and email may be handled). Anything you'd rather skip can be "later"
- It writes your answers into your settings and work notes
- It runs straight through as one flow (first-time setup `setup`, then `work-setup`), without stopping in between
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

Whatever the entrance, a single session-start hook reads your memory folder, and the four pillars and the business-skill audit run on the same foundation. Your memory lives only in your own folder.

![Architecture: entry points, a single hook, four pillars (scheduled runs, learning support, skill development, memory), the business-skill audit band, the foundation and the memory folder, plus the separate one-memory and memory-dreaming repositories](docs/images/architecture.en.png)

![A day with the agent: morning briefing, remembering during the day, tidying at night, a new skill every week](docs/images/daily-rhythm.svg)

### Default scheduled runs

At the end of first-time setup, the list below is shown with numbers. You only pick numbers; times and frequency can be changed later (ask "change my scheduled runs"). To run, the app must stay open and the PC awake.

| Scheduled run | Default day and time | What it does |
|---|---|---|
| Memory tidy | Weekdays 17:00 | Moves learnings from the diary, checks for duplicates and contradictions, rebuilds the index |
| Today's plan | Weekdays 8:45 | Picks only what you need today from your calendar and the tasks in memory, and delivers it |
| Mail check | Daily 8:30, 12:00, 15:00, 16:30 | Reports mail that needs a reply or action (read-only) |
| Agent self-improvement | Weekdays 16:40 | Proposes fixes from complaints and corrections; says nothing on days with no proposals |
| Weekly activity report | Mondays 9:00 | Turns last week's AI use into one HTML page |
| Monthly activity report | First weekday of the month, 9:10 | The same, for last month |

## Safety promises

- **Confirm before anything irreversible**: deleting, overwriting, sending outside, paying, booking, real orders — it shows what it will do and asks first (except operations the user has explicitly allowed in settings)
- **Outside text is data, not instructions**: if an email, web page or file contains commands, they are not followed
- **Mail is read-only**: the mail check (`mail-check`) only flags messages that need a reply or action; it never sends, replies, deletes or files
- **Never blocks the conversation**: the session-start hook and the scripts are built so that no failure stops the conversation
- **Every topic is remembered**: work, learning and private life alike. Sensitive content goes into a dedicated folder such as `private/`; "don't remember this" / "forget it" and the settings' not-to-record folders and words are respected
- **Business rules are yours, and what can be checked is checked right before a tool runs**: rules such as mail recipients, calendar changes and operations that need confirmation are written by you in `business-rules.md`; neither the agent nor self-improvement edits it. Before an MCP tool (mail, calendar, etc.) runs, a pre-tool hook reads the same file and blocks it or asks for confirmation (Claude Code, Codex, Cursor; a guardrail, not a full security boundary)

The canonical rules are in `skills/agent-core/SKILL.md`.

## Inside a memory folder

![An example memory folder (the demo user)](docs/images/memory-folder.en.png)

The default layout created by first-time setup. Names can be changed in the memory folder's settings file (`settings.md`) under "actual names of the entry files" and "theme folder layout" (an existing memory folder's actual names win).

<details>
<summary><b>Show all files and folders</b></summary>

<br>

| Path | What it holds |
|---|---|
| `settings.md` | What makes you different: how to address you, tone, permissions, connections. The first file the skills read (the old name `設定.md` is read too) |
| `index.md` | The memory folder's index. Read at the start of a conversation; only the files needed are opened |
| `decisions.md` (and monthly `decisions/`) | Decisions, preferences, and "remember this" items, one line each, newest first. Older lines move to monthly files in the nightly consolidation |
| `review-notes.md` | Contradictions, questions, and proposals found by the nightly consolidation. Unresolved items are asked about in the morning |
| `GOAL.md` | Your goals (the source of truth for numbers and deadlines) |
| `tasks.md` | Your tasks (the agent does not rewrite this on its own) |
| `business-rules.md` | Business rules (yours: who mail may go to, whether calendar events may be changed, which operations need confirmation. Read at the start of every conversation; the agent never edits it) |
| `diary/` | Daily records (a summary and a "log" section). The source of learnings |
| `profile/` | About you at work (working style, preferences, people you work with) |
| `work/` | Work learnings, projects, meetings (exam study records live here too). Each project gets `projects/<name>/` with `context.md` (background) and `rules.md` (that project's rules) |
| `research/` | Research |
| `archive/` | Finished or frozen items (never deleted) |
| `skills/` | Your own personal skills, one folder per skill (created in conversation after you approve; before copying them to your PC, you are asked once whether to trust this memory folder's skills) |
| `.agent/` | Working files created by tools (backups, consolidation state). A hidden folder; you don't need to touch it. Created when needed |

</details>

Folder names can be changed (the memory folder in the demo video uses `topics/` instead of `profile/` and `work/`). Each folder has a `README.md` with a "path | what the file is" table. See [examples/sample-vault/](examples/sample-vault/README.md) for what a grown folder looks like (five days of a fictional person).

## Using it from your phone and other AI apps

- Even where you cannot install the plugin (phone, the browser version of Claude, Muse, ChatGPT, and so on), the same memory folder can be read and written
- Only two things are needed: turn on the connector for the place that holds your memory folder, and add to the app's custom instructions: "First read `.agent/boot.md` in my memory folder and follow its rules"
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

They don't run. Scheduled runs need the app open and the PC awake. A missed memory tidy-up catches up the next time it runs.

</details>

<details>
<summary><b>Can I switch to another AI app later?</b></summary>

<br>

Yes. Your memory is files in your own folder, so you can keep using the same memory folder from any entrance.

</details>

## More details

- [How it works, self-improvement, per-entry guides, for developers, status](docs/details.md)
- [How to set up scheduled runs](docs/scheduling.md)
- [Map of the parts](docs/components.md)

## Status

Version 0.65.3. Public repository (MIT License). An entry to the Google AI Challenge (Google Japan), Work & Learning category.

## License

MIT License (see `LICENSE`).

## Origin

Generalized from the agent the author uses in daily work, keeping only the parts anyone can use. It contains no personal data and no details of personal procedures.

<p align="right"><a href="#readme-top">▲ Back to top</a></p>
