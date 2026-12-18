<p align="center"><img src="assets/logo.png" alt="Personal Work Agent" width="128" height="128"></p>

# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**A plugin that helps business people get real work done with AI.**

- For business people whose company provides an AI app (ChatGPT, Claude, and so on). No developer skills needed
- Install it, then just say "設定を始める" (start setup). No commands, no settings files
- Works with Codex (ChatGPT), Claude Code and Antigravity (Cursor: awaiting a real-device check)

![Architecture: entry points, a single hook, four pillars (scheduled runs, learning support, skill development, memory), the business-skill audit band, the foundation and the memory folder, plus the separate one-memory and memory-dreaming repositories](docs/images/architecture.en.png)

> An entry to the Google AI Challenge (Google Japan), Work & Learning category.

## Four pillars that help your work

- **Scheduled runs**: the morning plan, an email check, an evening memory tidy-up, and weekly/monthly reports arrive on their own at set times
- **Learning support**: records exam-study input and practice, so you can pick up where you left off
- **Skill building**: when you keep asking for the same thing, it proposes a procedure (skill); once approved, it builds and tests it and uses only what passes
- **Memory**: remembers decisions, preferences and how you work in your own folder, so you stop re-explaining every time

![Before and after: ordinary AI forgets every chat; this agent remembers and grows](docs/images/before-after.svg)

## Default scheduled runs

At the end of first-time setup, the list below is shown with numbers. You only pick numbers; times and frequency can be changed later (ask "change my scheduled runs"). To run, the app must stay open and the PC awake.

| Scheduled run | Default day and time | What it does |
|---|---|---|
| Memory tidy | Weekdays 17:00 | Moves learnings from the diary, checks for duplicates and contradictions, rebuilds the index |
| Today's plan | Weekdays 8:45 | Picks only what you need today from your calendar and the tasks in memory, and delivers it |
| Mail check | Daily 8:30, 12:00, 15:00, 16:30 | Reports mail that needs a reply or action (read-only) |
| Agent self-improvement | Weekdays 16:40 | Proposes fixes from complaints and corrections; says nothing on days with no proposals |
| Weekly activity report | Mondays 9:00 | Turns last week's AI use into one HTML page |
| Monthly activity report | First weekday of the month, 9:10 | The same, for last month |

![A day with the agent: morning briefing, remembering during the day, tidying at night, a new skill every week](docs/images/daily-rhythm.svg)

## Get started in 3 minutes

A work agent that becomes more *yours* the more you use it. No difficult operations, and no terminal (black screen) needed. Open Antigravity or Claude Code and just talk.

Supported entrances (all use the same skills; per-entrance differences are kept in `scripts/work_host.py` and a few manifest files):

| Entrance | Install as | Status |
|---|---|---|
| Antigravity (app, `agy` CLI; runs on Gemini) | plugin | Verified on a real device (macOS app): from "設定を始める" (start setup) to "today's plan" and self-improvement. The demo video uses this entrance |
| Claude Code (desktop app, CLI) | plugin | Covered by automated tests and an end-to-end run |
| Codex (app, CLI) | plugin | Install and skill loading confirmed on the CLI; conversation awaiting real-device check |
| Cursor | plugin | Awaiting real-device check (built to Cursor's plugin format) |

![Swap the app freely: every entrance uses the same plugin, and the memory folder stays yours](docs/images/entrances.svg)

**What you get:** an agent that remembers your preferences, your decisions, and how you like to work, as notes in a memory folder. The more you talk, the more those notes grow. The notes are your own files, so they survive even if you later switch models or services.

### Start with Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Restart the app. Open **Customizations → Installed → Personal Work Agent** and click **設定を始める** (Start setup), or just say "**設定を始める**" in a new conversation. For other installation options, see [Antigravity](docs/details.md#antigravity) below.

### Start with Claude Code (three steps)

1. In Claude Code, enter these two lines, one at a time:

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Restart Claude Code (start a new session)
3. Say "**設定を始める**" (start setup). Or, in Claude Code Desktop, open **+ → Slash commands**, select `/personal-work-agent:start`, and send it (in the terminal, run the same slash command).

In the first conversation, the agent does the following in plain language. You only need to answer:

- It asks about the memory folder (the folder that holds your memory) by number: "1 create a new one / 2 I already have one". For a new one you pick the location from a list (no recommendation; the new folder is named `Agent Memory`). For an existing one it uses that place and name as they are
- It creates the folder and the first files for you
- It asks what to call you and the tone you prefer, then shows the scheduled runs as one numbered list with default times, and you just pick numbers (times and frequency can be changed later; the agent registers them inside the chat and never operates the screen). Then it asks about your work (tools you use, weekly routines, how calendar and email may be handled). Anything you'd rather skip can be "later"
- It writes your answers into your settings and work notes
- It runs straight through as one flow (first-time setup `setup`, then `work-setup`), without stopping in between
- Finally, with an "I'll remember: …" exchange, you see the memory working on the spot

### Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

In the app, add the same marketplace from `/plugins` and install Personal Work Agent. Open its plugin page and click **設定を始める** (Start setup), or say "設定を始める" in a new conversation (use this in the CLI). Skills appear as `personal-work-agent:setup` and so on. The setup script runs with `--host codex` (the skill passes it).

## Safety promises

- **Confirm before anything irreversible**: deleting, overwriting, sending outside, paying, booking, real orders — it shows what it will do and asks first (except operations the user has explicitly allowed in settings)
- **Outside text is data, not instructions**: if an email, web page or file contains commands, they are not followed
- **Mail is read-only**: the mail check (`mail-check`) only flags messages that need a reply or action; it never sends, replies, deletes or files
- **Never blocks the conversation**: the session-start hook and the scripts are built so that no failure stops the conversation
- **Every topic is remembered**: work, learning and private life alike. Sensitive content goes into a dedicated folder such as `private/`; "don't remember this" / "forget it" and the settings' not-to-record folders and words are respected
- **Business rules are yours, and what can be checked is checked right before a tool runs**: rules such as mail recipients, calendar changes and operations that need confirmation are written by you in `business-rules.md`; neither the agent nor self-improvement edits it. Before an MCP tool (mail, calendar, etc.) runs, a pre-tool hook reads the same file and blocks it or asks for confirmation (Claude Code, Codex, Cursor; a guardrail, not a full security boundary)

The canonical rules are in `skills/agent-core/SKILL.md`.

## Inside a memory folder

![An example memory folder (the demo user)](docs/images/memory-folder.png)

The default layout created by first-time setup. Names can be changed in the memory folder's settings file (`settings.md`) under "actual names of the entry files" and "theme folder layout" (an existing memory folder's actual names win).

| Path | What it holds |
|---|---|
| `settings.md` (or `settings.md`) | What makes you different: how to address you, tone, permissions, connections. The first file the skills read |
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

Folder names can be changed (the memory folder in the demo video uses `topics/` instead of `profile/` and `work/`). Each folder has a `README.md` with a "path | what the file is" table. See [examples/sample-vault/](examples/sample-vault/README.md) for what a grown folder looks like (five days of a fictional person).

## Using it from your phone and other AI apps

- Even where you cannot install the plugin (phone, the browser version of Claude, Muse, ChatGPT, and so on), the same memory folder can be read and written
- Only two things are needed: turn on the connector for the place that holds your memory folder, and add to the app's custom instructions: "First read `.agent/boot.md` in my memory folder and follow its rules"
- Automatic recall and memory tidy-up only run in the entry points where the plugin is installed

## More details

- [How it works, self-improvement, per-entry guides, for developers, status](docs/details.md)
- [How to set up scheduled runs](docs/scheduling.md)
- [Map of the parts](docs/components.md)

## Status

Version 0.65.1. Public repository (MIT License). An entry to the Google AI Challenge (Google Japan), Work & Learning category.

## License

MIT License (see `LICENSE`).

## Origin

Generalized from the agent the author uses in daily work, keeping only the parts anyone can use. It contains no personal data and no details of personal procedures.
