# Agent Game Kit

![Agent Game Kit: small robots assembling a miniature game world on a workbench](docs/assets/cover.jpg)

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
![Tested on Windows](https://img.shields.io/badge/tested%20on-Windows-blue.svg)

**A working process for building games with AI agents like a small studio:** phases with gates, eight roles, an architecture check, independent QA, and the skills to back them.

A prompt gets you a playable demo in an hour. This kit is about what comes after: deciding early whether it is fun, keeping the code from rotting, and not letting the builder grade its own work. The method comes from building real games with agents; no game is included.

**Contents:** [Quick start](#quick-start) · [Lifecycle](#lifecycle) · [Team](#team) · [Quality loop](#quality-loop) · [Skills](#skills) · [Requirements](#requirements) · [Limits](#limits)

## Quick start

```powershell
git clone https://github.com/nguyenanhfr/agent-game-kit
cd agent-game-kit

python studio/scaffold.py C:\work\mygame --stack web --tier 2   # or --stack godot
python studio/phase.py status C:\work\mygame                    # which phase, and what to read
cd C:\work\mygame
python check.py                                                 # the gate: exit code 1 means not done
```

The scaffold gives you a running page with a themed HUD and result screen, a test, a git repository, a passing check and Claude Code subagents for each role.

Then hand it to your agent (Claude Code, Codex, Kiro or another):

> Read `studio/STANDARD.md`, `studio/LOOP.md` and `studio/TEAM.md` in `<path>/agent-game-kit`. The project is in `C:\work\mygame`. Run `studio/phase.py status`, follow the phase file it names, and stop at every gate that needs my approval. I want to make: *describe your game*.

## Lifecycle

`studio/phase.py` will not move a project forward until the phase's evidence exists. `python studio/test_studio.py` tests the gates themselves.

| Phase | What happens | Moves on when |
|---|---|---|
| [0 · Idea](studio/phases/0-idea.md) | brief, scope, stack recommendation | **you approve** |
| [1 · Look](studio/phases/1-look.md) | references, three style variations, UI anchor | **you pick** |
| [2 · Prototype](studio/phases/2-prototype.md) | smallest playable loop in simple shapes | **you play: keep, change or kill** |
| [3 · Architecture](studio/phases/3-architecture.md) | module boundaries, data, backlog, criteria | the check passes |
| [4 · Production](studio/phases/4-production.md) | one milestone at a time | QA passes |
| [5 · Polish](studio/phases/5-polish.md) | motion, UI, frame time, sound, devices, each with evidence | every area passes |
| [6 · Release](studio/phases/6-release.md) | package, licences, player feedback | **you allow publishing** |

A **tier** scales the process: `1` is a throwaway spike (idea and prototype, then one QA review), `2` is production, `3` adds sound, soak and device checks before release. Details in [STANDARD.md](studio/STANDARD.md).

## Team

One agent can play several roles in turn. Every file has one owning role, and `studio/team.py scope` reports writes outside it.

| Role | Owns |
|---|---|
| [producer](studio/roles/producer.md) | brief, backlog, state, gates, talking to you |
| [designer](studio/roles/designer.md) | game loop, enemies, levels, numbers in `data/` |
| [tech-lead](studio/roles/tech-lead.md) | architecture, the check, code review |
| [programmer](studio/roles/programmer.md) | game code and tests |
| [character-artist](studio/roles/character-artist.md) | characters, rigs, animation |
| [world-artist](studio/roles/world-artist.md) | environment, textures, effects |
| [ui-audio](studio/roles/ui-audio.md) | interface and sound |
| [qa](studio/roles/qa.md) | tries to break it, reports only |

Handoffs and write scopes are described in [TEAM.md](studio/TEAM.md).

## Quality loop

```mermaid
flowchart LR
    A[Write acceptance criteria] --> B[Build a small unit]
    B --> C{check.py}
    C -- fails --> B
    C -- passes --> D{Independent QA}
    D -- findings --> B
    D -- pass --> E[Show the owner]
```

- **`check.py`** looks at file size, keeps the simulation apart from rendering, searches for secrets, runs tests and boots the game in a browser.
- **`studio/qa.py`** sends a fresh Codex or Claude session to review a copy of the project: `python <kit>/studio/qa.py . --milestone 1`. It uses your Codex or Claude quota.
- At most three QA rounds per milestone, then you see what is left. More in [LOOP.md](studio/LOOP.md).

## Skills

| Skill | Use it for | Script |
|---|---|---|
| [ai-game-dev](skills/ai-game-dev/SKILL.md) | from one request to a playable, measured build | |
| [deterministic-combat](skills/deterministic-combat/SKILL.md) | fixed-tick rules, moves as data, motion, effects, bot | `examples/` |
| [code-built-characters](skills/code-built-characters/SKILL.md) | rigged characters from Blender scripts | `ring_character.py` |
| [code-built-world](skills/code-built-world/SKILL.md) | map as data, painted textures, room-graph layouts | `paint_stone.py` |
| [game-ui](skills/game-ui/SKILL.md) | interface design from reference screens | `ui_refs.py` |
| [motion-and-look](skills/motion-and-look/SKILL.md) | review checklist for movement and visuals | |
| [measure-and-verify](skills/measure-and-verify/SKILL.md) | measurements, replays, a second agent as tester | `foot_slide.py`, `scan.py` |

To install them on their own, copy the folders in `skills/` into your agent's skill folder:

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Kiro | `.kiro/skills/` in your project |

Some skills point to `studio/`, so keep the clone.

## Requirements

| Needed for | Install |
|---|---|
| everything | Windows, Git, Python 3 (tested with 3.12) |
| web projects | Node.js (tested with 26), Edge or Chrome (`BROWSER_PATH` overrides) |
| Godot projects | Godot 4, with the `GODOT` environment variable set |
| model scripts | Blender (tested with 5.3) |
| independent QA | Codex CLI or Claude Code |

## Limits

- A script can check that evidence exists. It cannot tell whether the game is fun, whether QA was honest, or whether you really approved.
- The architecture check is a set of heuristics. It catches ordinary mistakes, not a determined bypass.
- Tested on Windows only.
- The phase process is new and has not yet carried a full game from idea to release.

## Licence and credits

Original material is under the [MIT licence](LICENSE). [CREDITS.md](CREDITS.md) lists the ideas and libraries it relies on.
