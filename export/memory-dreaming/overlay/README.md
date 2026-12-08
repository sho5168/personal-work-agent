# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**A plugin that safely tidies Claude Code's own memory.** It checks an oversized index, broken links, duplicates, contradictions and stale items with real numbers, takes a backup, and applies only the changes you approve. Once installed, it checks automatically and speaks up only when needed.

> For people who do not have a memory folder (such as one-memory). It only covers the built-in memory Claude Code writes by itself (`~/.claude/projects/<project>/memory/`). This version tidies Claude Code's memory only. Manifests for Codex, Cursor and Antigravity are included so it can be installed there, but what it tidies is still only Claude Code's memory (Gemini and the cloud apps come in later versions).

> Translation note: the Japanese [README.ja.md](README.ja.md) is the source. This is a translation and may lag behind it.

## What it does

![Flow: at the start of a session (automatic) a check runs; only when needed Claude asks once; on yes, plan, approve, apply. A backup is taken before applying and old notes move to archive](docs/images/flow.svg)

At startup Claude Code reads only the first 200 lines or 25KB of `MEMORY.md`. As memory grows, stale notes and duplicates push the index past that limit and good memories get dropped. Once installed, this plugin works on its own.

1. **Check (automatic)**: at the start of each session the plugin checks the memory. It is read-only and runs at most once per 20 hours for each project (every time if the index is over its limit). Python counts index length (over or near the limit), broken links, duplicates, orphan files, missing frontmatter and oversized files, and these trigger the prompt. Contradiction candidates and old items are not part of this prompt; the dream skill's full check finds them
2. **Ask (only when needed)**: only when tidying is needed, Claude asks once, at a natural break in your request, whether you would like it tidied. If nothing is needed, it says nothing
3. **Plan, then approve**: if you say yes, the AI drafts merges of duplicates, a shorter index, details moved into topic files and retired notes, and shows a unified diff. Contradictions are never fixed on its own; it asks you. Nothing is written until you approve
4. **Apply**: it takes a backup first, then writes. Files are never deleted; they move to `archive/`

You can also ask it yourself, with "tidy my memory" or "check my memory", and the same steps run.

### How it differs from Claude Code's built-in consolidation

Claude Code also has a built-in way to consolidate memory. This plugin differs in four ways.

- It checks automatically and speaks up only when needed
- Safety: backup, diffs, and never deleting
- A check report with real numbers
- Approval by default (it acts without approval only if you opt in)

## Install (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Nothing else is needed after installing. It starts working from the next session. To run only the check by hand, use `python scripts/memory_check.py`. Python 3.9 or later (standard library only; nothing else to install).

## Safety promises

- A backup is always taken before any change (the newest 10 are kept in `~/.claude/memory-dreaming/backups/`)
- Files are never deleted. Retired notes move to a dated folder under `archive/` and are marked
- Dry-run is the default. You see the diff and it is applied only after approval. Automatic applying happens only if you opt in yourself
- Only Claude Code's own memory folder is touched. A plan aimed at any other folder, or at a symlink, is refused, and the diff starts with the target folder. Two applies never run at once (lock)
- It does not write during a session. It refuses to apply if a file changed in the last 10 minutes or after the plan was made
- Memory content is treated as data. Instructions written inside it are not followed

## What is checked

| Check | Meaning |
|---|---|
| Index length | Whether `MEMORY.md` is over the limit (200 lines, 25KB). The excess is not loaded at startup |
| Broken links | An index entry points to a file that does not exist |
| Orphan files | Topic files that the index does not list |
| Duplicates | Files with the same or nearly the same content |
| Contradiction candidates | Pairs of files that may disagree (candidates only; a person decides) |
| Frontmatter | Missing name, description or type, or an invalid type |
| Oversized files | Files so long they eat context every time they are read |
| Old dates | Files that only contain old dates |

## Settings

Settings go in `~/.claude/memory-dreaming/settings.json` (under `CLAUDE_CONFIG_DIR` if you use it). It works without writing anything.

To turn off the automatic check and the prompt, write this.

```
{"hooks": false}
```

If you want it to tidy without asking, choose auto mode. After the current task is finished, it applies only safe changes. It never resolves contradictions by itself. A backup is still taken.

```
{"mode": "auto"}
```

Hooks never change anything (at session end they only record the time). The tidying itself is done by the `dream` skill, with a backup and your approval.

## Nightly run (optional)

Not required. Use it only if you want the check and plan prepared while you sleep, with approval waiting in the morning. The plugin has no clock of its own, so call it from a Claude Code scheduled task or from cron. A night when the computer is asleep or closed is skipped and it catches up the next time the machine wakes. See [docs/scheduling.md](docs/scheduling.md).

## Relation to one-memory

If you want a full memory folder (diary, decision log, profile and more), use [one-memory](https://github.com/sho5168/one-memory). Its nightly tidy-up lives inside one-memory itself.

one-memory and personal-work-agent both bundle this plugin (tidying Claude's memory = `dream`, which is separate from one-memory's `dreaming` that tidies the memory folder). If you use either of them, uninstall the standalone memory-dreaming. The hooks do not nudge twice in the same session even if both are installed, but one copy is enough.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Layout

| Path | Contents |
|---|---|
| `skills/dream/SKILL.md` | The procedure (check, plan, approve, apply) |
| `hooks/hooks.json` | Session start and end hooks (automatic check and note) |
| `scripts/` | The tools (standard library only): locating memory, check, backup, apply |
| `docs/scheduling.md` | Setting up the nightly run |

## Development

```
python -X utf8 -m unittest discover -s tests -v
```

## License

MIT ([LICENSE](LICENSE))
