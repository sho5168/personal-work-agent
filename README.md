# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**A plugin that lets business people who can't yet get the most out of AI build their own dedicated AI agent, in their own environment.**

![Architecture: entry points, a single hook, four pillars (scheduled runs, learning support, skill development, memory), the foundation and the memory folder, plus PWA as the single source exported to one-memory and memory-dreaming](docs/images/architecture.en.png)

It learns your work from everyday conversations, builds its own skills, and becomes more yours the more you use it. It remembers every topic (work, learning and private life); sensitive content goes into a dedicated folder, and "don't remember this" and your settings are respected. It works as a plugin for Antigravity, Claude Code, Codex, and Cursor (awaiting real-device check).

> An entry to the Google AI Challenge (Google Japan), Work & Learning category.

## What it does

![Before and after: ordinary AI forgets every chat; this agent remembers and grows](docs/images/before-after.svg)

- **Starts with a conversation**: send "設定を始める" (start setup) and answer a few questions. The memory folder and the scheduled runs — the morning plan, memory tidying, Agent self-improvement — are set up for you. No commands, no settings files to write
- **Grows as you use it**: every conversation records decisions and how you work. In the evening, "dreaming" tidies memory, and "Agent self-improvement" proposes new skills from complaints and corrections in your conversations; once you approve, it builds and tests them, and uses them from then on only if they pass
- **Your memory is yours**: memory and skills live as plain text files in a folder you choose. The plugin is the same for everyone; the only difference is the memory folder
- **Stops where it should**: before anything irreversible — deleting, sending, paying — it always shows what it will do and asks first
- **Four pillars only**: scheduled runs, learning support, skill building, and memory. Each part does one job and they connect through small contracts (`docs/components.md`)
- **Updates do not leave your settings stale**: after an update, the settings and scheduled runs of people already using it are kept in the current default shape (`docs/defaults.md`) automatically. Anything you changed yourself is never touched (`docs/upkeep.md`)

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

## How it works

![A day with the agent: morning briefing, remembering during the day, tidying at night, a new skill every week](docs/images/daily-rhythm.svg)

A memory folder is an ordinary folder of Markdown files. No special app is needed — any text editor can open it, including from a sync folder such as Google Drive. Links are standard relative links, written as `[name](path.md)`.

The flow by which conversations become memory, and memory grows, has the four stages in the diagram. The more you use it, the better the memory folder fits you.

1. **Read**: when a session starts, the memory folder location, the key points of the settings file, the index, the newest decision-log lines, unresolved review notes, and the writing rules are loaded automatically (`scripts/memory_boot.py`; Claude Code loads it through the plugin's `hooks/hooks.json`, and Antigravity, Codex, and Cursor load it through their own hooks). When the memory folder is connector-based, connector read/write rules are loaded instead. On top of that, for each request, up to 3 lines of possibly related memory are handed over in advance from an index that `scripts/memory_compile.py` builds into `.agent/build/` (at night and after each append) (`scripts/memory_recall.py`; they are only candidates, so wrong ones are ignored; set the environment variable `WORK_AGENT_RECALL=0` to stop it)
2. **Write**: during a conversation, decisions, preferences, and anything you say "remember" go to the top of `decisions.md`; facts about you go to `profile/`; and at the end of a turn, a log line goes into that day's `diary/` — all written on the spot
3. **Tidy memory (evening, `dreaming`)**: moves learnings from diary logs into `profile/` and elsewhere, checks for duplication, bloat, and contradictions, and rebuilds the index. Contradictions between records go into the review notes and are asked about in the next morning's "today's plan". Conversations whose writing was missed are found in the local conversation logs and added to the diary (`scripts/diary_backfill.py`; Claude Code only; full conversation text is never stored)
4. **Grow (Agent self-improvement, weekdays 16:40, `self-improvement`)**: proposes fixes from complaints and corrections that came up in conversation; once approved, it builds a skill, tests it, and starts using it only if it passes (see "How it fixes itself" below)

How to schedule the runs (the desktop apps' schedules: Claude, Codex, Antigravity — just ask the agent to "set up scheduled runs" and it creates them) is in `docs/scheduling.md`. The rules for reading and writing memory are in `skills/memory-conventions`. To stop just the automatic session-start loading, set the environment variable `WORK_AGENT_MEMORY_BOOT=0`.

When one memory folder in a synced drive is used from several computers, create a `ledger/` folder inside it to turn on "ledger mode": daytime writes (decision-log lines and diary logs) become append-only to this device's own file (`ledger/YYYY-MM/<device>.md`) and never touch a shared file, so no sync-conflict copies appear. At night **one machine only** folds the ledger into the decision log and the diary (`scripts/ledger_fold.py`, run by the nightly pass), so schedule the nightly job on a single machine. Ledger lines that have not been folded yet are also read by the session-start context, the search index, the backfill, the AI-usage chart and the growth numbers. Setup creates `ledger/` for a new memory folder; for an existing one run `python -X utf8 scripts/setup.py --vault <path> --ledger on` (it only adds `ledger/`). The device name is `device` in the settings (or the environment variable `WORK_AGENT_DEVICE`; the host name by default). A memory folder without `ledger/` works exactly as before.

## How it fixes itself (self-improvement)

![How it fixes itself: complaints become proposals, and an approved skill is not used until it passes a test](docs/images/self-improvement.svg)

On weekdays at 16:40, a scheduled run (`self-improvement`) looks through the last 7 days of diary, decision log and review notes for complaints, corrections, redos and repeated requests, and proposes up to three fixes. It never proposes on a guess alone: only for something that happened at least twice, or that the user clearly complained about. On a day with nothing to propose, it ends quietly and tells you nothing.

Once approved, it proceeds in this order. **Nothing enters the version you use every day until it passes its tests.**

1. **Define passing criteria first**: from the events behind the proposal, write 2–5 conditions of the form "in this situation, behaving like this passes"
2. **Build the skill**: in the memory folder, at `skills/<name>/SKILL.md` (`skill-template`, `skill-architecture`)
3. **Test it**: run it once with fictional data and an unused output location, and mark each condition pass/fail (`skill-harness`, `skill-test`). If it fails, fix and retry up to twice; if it still fails, it is set aside
4. **Start using it**: once it passes, it goes into everyday use and is recorded in the decision log
5. **Check that it worked**: in the following weeks, check the diary for whether the same kind of complaint went down. If nothing changes for two weeks in a row, it proposes reverting or fixing it

### Your own personal skills

If you find yourself asking for the same thing repeatedly, or correcting the agent, the regular review (`self-improvement`) will propose: "Shall I turn this into a skill for you?" Just say yes, and the agent creates it inside the conversation. You never touch a file or type a command.

- Personal skills live in the memory folder's `skills/`, one folder per skill (separate from the plugin's built-in skills)
- At the start of each conversation, their list is automatically passed to the agent, and they are also copied into a form the current entrance can use directly, in its personal-skills location (see the host table below) (`scripts/memory_boot.py`; stop this with the environment variable `WORK_AGENT_SKILL_SYNC=0`). If a different skill with the same name exists on the PC (one without this plugin's copy marker), it is never touched — the agent renames or asks. Symlinked skills are not copied, nor are skills named like a built-in one. Skills are never deleted
- When the memory folder is accessed through a connector, nothing is copied to the PC; the agent reads the `skills/` list and uses it directly

## Nested layout (bundles one-memory)

![Nested relationship: personal-work-agent contains one-memory (the dreaming skill and shared scripts included). personal-work-agent is the source of truth and one-memory is exported from it. Install only one of the two](docs/images/nested.svg)

The memory part (reading and writing memory, first-time setup, hooks, memory tidying) is a verbatim copy of [one-memory](https://github.com/sho5168/one-memory). What only this plugin has is the work features: calendar, mail, tasks, personal skills, the AI-usage chart, self-improvement.

- **Install only one of the two.** Stacking them puts two `dreaming` skills with the same name side by side. With this plugin installed you do not need one-memory
- The only source of truth is personal-work-agent. one-memory and memory-dreaming are generated from it with `tools/export_plugin.py` and are not edited there

## Tidying the agent's own memory (memory-dreaming included)

This plugin bundles [memory-dreaming](https://github.com/sho5168/memory-dreaming), which tidies Claude Code's own memory (auto memory: `MEMORY.md` and topic files under `~/.claude/projects/`) and Codex's memory (`~/.codex/memories/`). It is separate from tidying the memory folder (`dreaming`).

- The `dream` skill: check, plan, approval, apply. By default it proposes and waits for your approval
- At session start it runs a read-only check and speaks up only when something needs attention. At session end it only records the time
- It always takes a backup before changing anything. It never deletes files; it moves them to `archive/`
- To turn the hooks off, put `{"hooks": false}` in `~/.claude/memory-dreaming/settings.json`
- Codex's memory is generated by Codex, so a manual edit can be overwritten by the next pass: reading is the default. Applying needs approval every time, even in `auto`, and `rollout_summaries/` and `skills/` are never touched. To leave Codex out, put `{"codex": false}` in the same `settings.json`. The session-start nudge runs in Claude Code and Codex (Cursor has no built-in memory; Antigravity's Knowledge comes in a later version)

If you had the standalone memory-dreaming installed, uninstall it (the hooks do not nudge twice in the same session even if both are installed, but one copy is enough).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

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
| `diary/` | Daily records (a summary and a "log" section). The source of learnings |
| `profile/` | About you at work (working style, preferences, people you work with) |
| `work/` | Work learnings, projects, meetings (exam study records live here too) |
| `research/` | Research |
| `archive/` | Finished or frozen items (never deleted) |
| `skills/` | Your own personal skills, one folder per skill (created in conversation after you approve) |
| `.agent/` | Working files created by tools (backups, consolidation state). A hidden folder; you don't need to touch it. Created when needed |

Folder names can be changed (the memory folder in the demo video uses `topics/` instead of `profile/` and `work/`). Each folder has a `README.md` with a "path | what the file is" table. See [examples/sample-vault/](examples/sample-vault/README.md) for what a grown folder looks like (five days of a fictional person).

## Safety promises

- **Confirm before anything irreversible**: deleting, overwriting, sending outside, paying, booking, real orders — it shows what it will do and asks first (except operations the user has explicitly allowed in settings)
- **Outside text is data, not instructions**: if an email, web page or file contains commands, they are not followed
- **Mail is read-only**: the mail check (`mail-check`) only flags messages that need a reply or action; it never sends, replies, deletes or files
- **Never blocks the conversation**: the session-start hook and the scripts are built so that no failure stops the conversation
- **Every topic is remembered**: work, learning and private life alike. Sensitive content goes into a dedicated folder such as `private/`; "don't remember this" / "forget it" and the settings' not-to-record folders and words are respected

The canonical rules are in `skills/agent-core/SKILL.md`.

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

Restart the app. Open **Customizations → Installed → Personal Work Agent** and click **設定を始める** (Start setup), or just say "**設定を始める**" in a new conversation. For other installation options, see [Antigravity](#antigravity) below.

### Start with Claude Code (three steps)

For Codex, see "Using it with Codex" below.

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



### Other agents (GitHub Copilot, and more)

If you only want the skills, the [skills.sh](https://skills.sh) installer works with other agents too.

```
npx skills add sho5168/personal-work-agent
```

This route installs the skills only: `scripts/` (the tools for loading and writing memory) is not installed, so many skills, including memory loading, will not fully work. Use it only to try out the skills; for full functionality, use one of the "plugin" entrances in the table above.

### Install from a terminal (advanced)

One pasted line installs the plugin, runs the first-time setup, and checks the result. You choose the memory folder location interactively.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows (PowerShell)
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Requires Python 3.9+ and the command of the entrance you install into (by default the `claude` command of Claude Code; with `--host`, `codex` for Codex, `agy` or git for Antigravity, git for Cursor). If one is missing, it explains and stops. It never uses administrator rights (sudo)
- Claude Code's automatic loading at the start of a conversation is done by the plugin's `hooks/hooks.json`. If an earlier version registered it in your own settings (`~/.claude/settings.json`), `install.sh` / `install.ps1` remove it so it is not loaded twice (to remove it yourself: `setup.py --claude-autoload off`)
- If you already have a clone, use `bash install.sh --local` (Windows: `.\install.ps1 -Local`) to install from that clone
- Non-interactive options: `--vault <path>` (`--yes` alone never picks a location) (Windows: `-Yes`, `-Vault`). For a connector-based memory folder, use `--connector "<description of the location>"`. To install into Antigravity, Codex, or Cursor, use `--host antigravity`, `--host codex`, or `--host cursor` (Windows: `-Entrance`; Cursor is placed in `~/.cursor/plugins/local/personal-work-agent`)
- For disposable cloud environments and team rollouts, see [docs/cloud.md](docs/cloud.md)

### Health check (doctor)

If something doesn't work after installing, run this. It checks Python, `claude`, the plugin, settings, the memory folder, the initial files, and hooks, and reports ✓/✗ with how to fix each problem. `--json` gives machine-readable output.

```
python3 -X utf8 scripts/doctor.py
```

A copy also exists where the plugin was installed (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<version>/scripts/doctor.py`). `install.sh` and `install.ps1` run it automatically at the end.

### Uninstalling

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

Your memory folder and your settings file (`~/.work-agent/config.json`) are *not* deleted.

**Recording chats in other apps too (phone, the browser version of Claude, Muse, ChatGPT, and so on)**

The basic way is to install it as a plugin in Claude Code or Codex. If you also want chats with Muse, the Claude app, or ChatGPT recorded, you need no plugin; do just these two things:

1. Turn on the connector for wherever your memory folder lives (the Drive connector for Google Drive)
2. Write this one line in that app's preferences (custom instructions): `First, read .agent/boot.md in agent-memory, the memory folder that I own (never one shared with me), and follow its rules.` (use your real folder name; the same line is shown at the end of first setup)

- Right after first setup, `.agent/boot.md` (the key points and writing rules) is created automatically. The nightly pass only updates it. A `boot.md` that was written by hand or edited by another app is never overwritten; the new version goes to `.agent/boot.suggested.md`
- The entry skill `memory-bootstrap` only says "read `.agent/boot.md` first" when memory or remembering comes up (when the plugin is installed)
- Mobile and similar apps are read-mostly plus append: existing files are not edited; write new files or the per-device ledger
- With only the two steps above, the memory folder can be read and appended to, but automatic recall and the nightly pass do not run
- The line finds the folder by name only. If a shared folder has the same name, it may read that one by mistake (keep the name unique and check that it is your folder)
- The check (`doctor.py`) looks for `boot.md` and its age, and for angle brackets in skill descriptions (which cause validation errors)

## Philosophy

**A plugin for business people who can't get the most out of AI. It makes personalization easy.**

- Anyone should be able to build "their own agent" without difficult operations. It grows through conversation, not settings files or commands
- The plugin itself contains only the common core: how memory works, how the agent improves itself, and the basic promises it keeps
- What is unique to you — your memory and your own personal skills — is created after installation, in a memory folder and on a computer that *you* choose
- Words shown to users avoid jargon

## The idea

- What matters is the system around the agent: how memory is kept, the skills (procedures), the decision criteria, the connections to tools, and the verification loop
- The accumulated personalization (memory, procedures, criteria) lives in **the user's own files**. The "type" you have grown stays with you
- The plugin itself becomes the harness: the more you use it, the better it fits you

## Using it with each entrance

### Antigravity

It works as a Google Antigravity plugin (app or `agy` CLI). The definition is `.antigravity-plugin/plugin.json`, the session-start hook is the root `hooks.json`, and the always-on rules are `rules/AGENTS.md`. Skills under `skills/` are discovered automatically.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Without `agy`, clone into the plugin folder and restart the app:

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

In the app, open **Customizations → Installed → Personal Work Agent** and click **設定を始める** (Start setup), or say "設定を始める" in a new conversation (use this in the CLI, or if you don't see the button). The setup script runs with `--host antigravity` (the skill passes it). By hand:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Differences:

- The session-start hook (`hooks.json`) injects the memory summary. Confirmed working in the app. If nothing is injected, the agent follows `rules/AGENTS.md` and runs `hook.py session-start --host antigravity --print` itself
- Personal skills are synced to `~/.gemini/config/skills`
- If the memory folder is outside the workspace, Antigravity asks for permission on each file read or write. Choose "Always allow" and it stops asking
- If the setup script cannot write the config file because of the app's safety sandbox, the agent writes the printed contents directly
- Health check: `python3 -X utf8 scripts/doctor.py --host antigravity`

Not available: conversation-log backfill (`diary_backfill.py`) is Claude Code only.

### Claude Code

The flow is: install → run first-time setup (choose the memory folder location).

Use **either** the "Get started in 3 minutes" method above (install as a plugin — recommended) **or** Method B below, not both (using both loads the same skills twice). In the Claude app, you can add the same repository as a custom plugin.

#### Method B: install with symbolic links (without the plugin system)

Clone the repository and link each folder in `skills/` into `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### First-time setup (choosing the memory folder location)

Done once, right after installing. You decide where the memory folder (your memory and settings) lives. Until you do, scripts that need it will guide you to setup and stop.

```
python -X utf8 scripts/setup.py
```

- A list of candidate locations is shown. Detected sync folders (company OneDrive, SharePoint synced folders, personal OneDrive, iCloud Drive, Google Drive, Dropbox, Box — on macOS, Windows or Linux) are listed with a plain description of what each is, followed by "this PC only" `~/Documents/Agent Memory` (`~/Agent Memory` if there is no `Documents`; not shared with other PCs) and "enter another location". Nothing is recommended or chosen automatically; you type a number or any folder path.
- How to decide: if you handle company information, you judge whether the location fits your company's rules.
- If the folder doesn't exist, it is created after confirming with you
- It creates `~/.work-agent/config.json` (location changeable via `WORK_AGENT_CONFIG`) from `examples/config.example.json`. Existing settings are never overwritten without confirmation
- It creates the initial structure in the memory folder — only what is missing; existing files are never overwritten
  - Top level: `settings.md` (if `設定.md` already exists, `settings.md` is not created), `index.md`, `decisions.md`, `review-notes.md`, `GOAL.md`
  - Folders (each with a `README.md` containing a "path | what the file is" table and a line on what belongs there): `diary/` (with today's diary), `profile/`, `work/`, `research/`, `archive/`, `skills/`
  - Templates live in `templates/` (folder READMEs in `templates/folders/<name>/`)
- Non-interactive: `python -X utf8 scripts/setup.py --vault <path> --host claude-code --yes`. With `--yes` alone and no `--vault`, it stops instead of choosing a location (you decide where)

Afterwards, say "設定を始める" ("start setup") to the agent and the `setup` skill confirms the memory folder, and the `work-setup` skill that follows asks about how to address you, tone, scheduled runs, the tools you use, and how calendar and email may be handled, and writes them to the settings file and `decisions.md`.

#### When the memory folder is in a cloud drive

In an environment that cannot open the folder directly and can only read/write through a connector, `setup.py` does not create the memory folder. The `setup` skill has you choose the location (the default name is `Agent Memory/`; you choose the location) and creates the structure above through the connector. The location can be recorded in settings with `python -X utf8 scripts/setup.py --connector "Agent Memory/ in Google Drive" --yes` (`vault_access` and `vault_hint`).

1. Add the drive's connector (e.g. Google Drive) in claude.ai
2. Use Claude Code signed in with that claude.ai account (with `CLAUDE_CODE_OAUTH_TOKEN` authentication, claude.ai connectors are not loaded)
3. Check with `claude mcp list` that the connector is connected
4. For scheduled (unattended) runs, which cannot answer approval prompts, allow the connector's tools beforehand (run once by hand or as a test run and approve the prompts; see `docs/scheduling.md`)

#### The settings file

In the settings file at the top of the memory folder (`settings.md`, created from `templates/settings.md` at setup), fill in your tone, calendar and email permissions, and other fields. The skills read this file first.

What the scripts use — memory folder location, folder names, the runtime environment (`host`), and connections (`services`) — is set in `~/.work-agent/config.json` (created at setup; template: `examples/config.example.json`). Locations can also be given by environment variables (`WORK_AGENT_CONFIG`, or `WORK_AGENT_VAULT` for just the memory folder). The memory folder location has no default and must always be chosen; anything you don't write uses defaults. Folder names used by scripts (work under `work/…`, tasks in `tasks.md`, working files in the hidden `.agent/…`) have defaults under `paths` in the settings and can be adapted to your memory folder. Connections (`services`) are unset by default. Core files such as the index, decision log, and diary are shared between the skills (via connector) and the scripts (local).

#### Runtime environment (host)

Reading conversation logs (for diary backfill) and fetching calendar events are handled by `scripts/work_host.py`. The `host` setting (also settable via `WORK_AGENT_HOST`) supports `claude-code` (the default), `antigravity`, `codex`, and `cursor`. The differences:

| host | Where personal skills are synced | Session-start context | Conversation-log backfill |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (under `CLAUDE_CONFIG_DIR` if set) | the plugin's `hooks/hooks.json`; if the hook does not run, the agent reads it itself following `agent-core` | Yes |
| `antigravity` | `~/.gemini/config/skills` | root `hooks.json` (confirmed; macOS app); otherwise the agent reads it itself following `rules/AGENTS.md` | No |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (only after the user trusts it once); otherwise the agent reads it itself following `agent-core` | No |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (unverified on a real machine); otherwise the agent follows `agent-core` and reads it itself | No |

`memory_boot.py` accepts `--host <entrance>` and `--format <claude|antigravity|cursor>` (default: the configured host). Reading conversation logs works on Claude Code only; on other entrances it stops with a reason (`diary_backfill.py` returns `ok: false`) and writing during the conversation is the baseline.

- Conversation logs (claude-code only) are read from `~/.claude/projects/<project>/*.jsonl` (under `CLAUDE_CONFIG_DIR` if set)
- Calendar events: a skill (the agent) reads them from the connected calendar service and places them in a JSON file (the `paths.calendar_events` setting). The scripts never call external services themselves

##### Claude Code hooks (`hooks/hooks.json`)

- `SessionStart`: at the start of every session, loads in one bundle the memory essentials (settings file, index, newest decision-log lines, unresolved review notes, whether today's diary exists), the rules for writing memory, and the output-format rules (canonical source: `scripts/output_format.py`), via `scripts/hook.py`. If no memory folder has been chosen, it loads a one-line instruction to start the initial setup (the setup guide) at the beginning of the conversation; if the folder is connector-based, it loads the connector read/write rules instead. Output is capped at about 6,000 characters. `WORK_AGENT_MEMORY_BOOT=0` stops only the memory part (the output-format rules still load)
- A `timeout` is set, and the scripts swallow exceptions and always exit normally, so a failure never stops a conversation
- Commands are written as `python3`, falling back to `python` (`python3 ... || python ... || true`). On Windows, Claude Code runs hooks through Git for Windows bash, with `-X utf8` for Japanese input/output. Where the Microsoft Store `python3` stub (a launcher with no real interpreter) is found first, it falls back to `python`. `${CLAUDE_PLUGIN_ROOT}` is replaced with the plugin's location. If an entry registered in `~/.claude/settings.json` by the old method remains, the memory essentials are loaded twice, so remove it with `setup.py --claude-autoload off` (`doctor.py` tells you).

Elapsed-time metric names and daily note names differ per host (records are not mixed). Implementation: `scripts/work_host.py`. The Claude Code conversation log format is not a public specification, so if an unreadable shape is encountered, the code stops with a reason.

See `docs/work-follow.md` for work follow-up and exam study. On Windows, run scripts with `python -X utf8` for Japanese input/output.

### Codex

It works as an OpenAI Codex plugin (app or CLI). The Claude Code `.claude-plugin/marketplace.json` is readable as-is, and `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json` are provided for Codex.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

In the app, add the same marketplace from `/plugins` and install Personal Work Agent. Open its plugin page and click **設定を始める** (Start setup), or say "設定を始める" in a new conversation (use this in the CLI). Skills appear as `personal-work-agent:setup` and so on. The setup script runs with `--host codex` (the skill passes it).

Differences:

- The session-start hook (`hooks/codex.json`) only runs for manual installs in the Codex desktop app, and the user must trust it once in `/hooks`. Otherwise (or on the CLI) the agent follows the `agent-core` skill and runs `memory_boot.py --print --host codex` itself. Context injected by the hook is capped at about 3000 characters
- Personal skills are synced to `~/.agents/skills`
- Health check: `python3 -X utf8 scripts/doctor.py --host codex`
- The session-start hook runs `scripts/hook.py`, which delivers project procedures and other instructions that must sit outside the memory folder's data boundary, separately from the folder's contents. The same applies to Claude Code, Cursor, Antigravity and the manual `--print` path

Not available: conversation-log backfill (`diary_backfill.py`) is Claude Code only.

### Cursor

It works as a Cursor plugin. `.cursor-plugin/plugin.json` at the repository root is the definition; it loads the skills from `skills/` and the session-start hook from `hooks/cursor.json`. It is not in the Cursor Marketplace yet, so you place it in a local folder.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Restart Cursor (or run "Developer: Reload Window"), then start a new chat and say "**Start setup**" (設定を始める).

Differences:

- The session-start hook (`hooks/cursor.json`) passes the memory folder's key points as `additional_context`. How Cursor handles it is unverified on a real machine. If nothing is injected, the agent follows the `agent-core` skill and runs `hook.py session-start --host cursor --print` itself
- Your own personal skills are copied to `~/.cursor/skills`
- Re-reading conversation logs (`diary_backfill.py`) works only on Claude Code

## For developers

### Layout

- `SPEC.md` — the concept, what each part is for, and the promises kept
- `.claude-plugin/plugin.json` / `marketplace.json` — the Claude Code plugin definition (canonical). The `skills/` directory is loaded automatically
- `.antigravity-plugin/plugin.json`, `hooks.json`, `rules/AGENTS.md` — the Antigravity definition, session-start hook, and always-on rules (same name and version)
- `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `hooks/codex.json` — the Codex definition, marketplace, and session-start hook (same name and version). Session start and each prompt run `hook.py`.
- `skills/` — the procedures, integrated into a single plugin
  - Memory (the canonical rules are `memory-conventions`)
    - `memory-conventions` — how memory is read and written (the settings file, deciding the source of truth, reading order, where and in what form to write, provenance and certainty). Canonical in every environment
    - `memory-index` — how to build and maintain the memory folder's index
    - `dreaming` — memory tidying (formerly the nightly tidy)
    - `dream` — tidying Claude Code's and Codex's own memory (auto memory and the like; a copy of memory-dreaming, separate from the memory folder's `dreaming`)
  - `briefing` — builds the morning "today's plan" from the memory folder and settings and delivers it. The scheduled run that wakes it is set up by the entry point (`docs/scheduling.md`)
  - `mail-check` — reads the inbox and reports only the mails that need your action, in at most 5 lines (read-only: never sends, replies, deletes, or files). It can also be inserted into the morning plan. Woken by the entrance's scheduled run
  - `ai-usage` — turns a week of AI use into one HTML figure: a calendar-style week view and a per-category pie chart (`scripts/ai_usage.py`; no conversation content in the figure, and the file stays on this PC)
  - `setup` — first-time setup (the initial interview). The user picks the memory folder location (detected locations are listed neutrally), the initial structure is created, and the memory-tidying schedule is chosen (a new folder is named `Agent Memory`)
  - `work-setup` — the setup that follows `setup` (how to address you, the numbered list of scheduled runs, tools, how calendar and email are handled). It continues from `setup` without stopping
  - `agent-core` — the foundation of the agent's role and promises (tone, calendar, email, irreversible actions, how to treat external text, interchangeable entry points)
  - `work` — domain procedures (keeping work records). Names and places specific to you come from the settings file. It also searches project memory and checks for conflicts.
  - Work follow-up (chat, email, and calendar connections are chosen in settings — Slack and Outlook are just examples; Google Chat, Gmail, and Google Calendar work too): `work-organize`
  - Exam study: `study-input`, `study-practice`
  - Self-improvement: `self-improvement` (a review on weekdays at 16:40 that proposes fixes from your diary; quiet when there is nothing to propose)
  - Skill development: `skill-architecture`, `skill-harness`, `skill-test`, and the `skill-template` template
  - Other: `visualize`
- `scripts/` — Python for first-time setup (`setup.py`), session-start loading (`memory_boot.py`), diary backfill (`diary_backfill.py`), the weekly AI-use figure (`ai_usage.py`), search, and more. The memory folder location and folder names are read from settings by `scripts/work_config.py`
- Also in `scripts/`: project memory search and conflict check (`recall_project.py`), and Excel/PDF source cards (`source_cards.py`)
- `skills/*/references/` — detailed rules referenced from the skills (memory consolidation, study, …)
- `commands/start.md` — the slash command `/personal-work-agent:start` (starts first-time setup)
- `install.sh` / `install.ps1` — one-line terminal installers (add the plugin, run setup, run the health check). `scripts/doctor.py` is the health check
- `hooks/` — hook definitions. `codex.json` (for Codex) and `cursor.json` (for Cursor). `hooks.json` (for Claude Code; read automatically when the plugin is installed). The Antigravity hook is the root `hooks.json`
- `examples/` — a sample script config (`config.example.json`) and a sample grown memory folder ([sample-vault/](examples/sample-vault/README.md) — five days of a fictional person)
- `templates/` — templates for memory files (index, decision log, review notes, diary, goals, settings, plus a `README.md` per folder). The `settings.md` template combines memory/domain settings and work-follow-up/script settings in one file
- `docs/` — how to use work follow-up and exam study (`work-follow.md`), how to schedule the runs (`scheduling.md`), automated rollout for cloud and teams (`cloud.md`), an architecture diagram (`images/architecture.png`), the model of the current default shape (`defaults.md`), the map of parts (`components.md`), how settings are kept in shape after an update (`upkeep.md`), and import notes (`import-notes.md`)

### Tests

The Python in `scripts/` (standard library only, about 13,700 lines) is covered by 649 automated tests. GitHub Actions runs them on every push in three environments: Linux (Python 3.9, 3.13) and Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Status

Version 0.37.0. Public repository (MIT License). An entry to the Google AI Challenge (Google Japan), Work & Learning category.

**Working** (verified by automated tests, which run on Linux with Python 3.9 and 3.13, and on Windows with Python 3.13):

- First-time setup (`setup.py`, "設定を始める"): choosing the memory folder location, creating the initial files, following an existing memory folder's actual file names, and configuring connections (`--chat`, `--mail`, `--calendar`)
- The health check (`doctor.py`) and the one-line installer (`install.sh`): syntax, options, and output are covered by automated tests
- The memory engine: session-start loading (`memory_boot.py`), diary backfill (`diary_backfill.py`), search, and nightly-consolidation state management
- Work follow-up and exam study records (connections are chosen in settings; unset by default)
- The sample memory folder [examples/sample-vault/](examples/sample-vault/README.md) (used by the automated tests for the health check and memory loading)
- The default memory folder layout (`work/`, `tasks.md`, `.agent/`)

**Not yet verified on real machines:**

- The Windows installer (`install.ps1`): syntax and options are checked, but a full run on real Windows is unverified
- Antigravity: on the macOS app, plugin loading, "設定を始める", the session-start hook, "today's plan", self-improvement, the weekly AI-usage chart and diagrams are verified (while recording the demo video). Installing with `agy plugin install` and Windows are unverified
- Codex conversations: install and skill loading were confirmed on the CLI, but real conversations, hook trust, and app installation are unverified
- Cursor: plugin loading, the session-start hook, and conversations are unverified (built only from Cursor's documentation)
- Scheduled runs (nightly consolidation): `docs/scheduling.md` explains how to set up the Claude, Codex and Antigravity app schedules, but a full run on a real machine is unverified
- Reading Claude Code conversation logs: the format is not a public specification, so the code is built to stop with a reason if it meets an unreadable shape

**Next**: trial use by people other than the author, and real-device checks of the unverified entrances above. The work follow-up, exam study, and skill development skills bring in the general-purpose parts of another plugin the author had been using (see `docs/import-notes.md`).

## License

MIT License (see `LICENSE`).

## Origin

Generalized from the agent the author uses in daily work, keeping only the parts anyone can use. It contains no personal data and no details of personal procedures.
