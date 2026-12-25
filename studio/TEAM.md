# The team

Roles are contracts: what a role owns, which skills it reads, and what "done" means. One agent may play several roles in turn. QA is always a different session from the builder.

## Roles

| Role | Owns | Card |
|---|---|---|
| producer | brief, backlog, state, decisions, talking to the owner | `roles/producer.md` |
| designer | loop, combat and enemy design, levels, numbers in `data/` | `roles/designer.md` |
| tech-lead | stack, architecture, the gate, code review, performance | `roles/tech-lead.md` |
| programmer | game code and tests | `roles/programmer.md` |
| character-artist | characters, rigs, animation | `roles/character-artist.md` |
| world-artist | environment, textures, lighting, effects | `roles/world-artist.md` |
| ui-audio | HUD, menus, sound and music | `roles/ui-audio.md` |
| qa | tries to break it; reports only | `roles/qa.md` |

## Who is on the team

| Tier | Team |
|---|---|
| 1 spike | producer + one builder playing `programmer,designer`; qa once at the end |
| 2 production | producer, designer, programmer, the artists the game needs, qa every milestone; tech-lead reviews each milestone |
| 3 release | all roles |

Do not staff a role that has no work. More agents cost more tokens and more coordination.

## One milestone

```
producer: brief + criteria  ->  designer: rules and numbers  ->  tech-lead: shape of the code
  ->  builders (programmer, artists, ui-audio)  ->  python check.py
  ->  qa  ->  fixes  ->  qa again  ->  producer: show the owner
```

## Working together

- **Write scope.** Every file has one owning role; `docs/handoff/`, `docs/art/REFERENCES.md` and `assets/REGISTER.md` are shared and append-only. Run `python studio/team.py start <project>` before a role begins (`prompt --project` does it), then `scope <project> <role>` when it ends. It counts commits as well as uncommitted files. One agent playing several roles passes them together: `programmer,designer`.
- **Parallel work** needs separate folders or git worktrees, and one owner per file.
- **Handoff.** Each role ends with `docs/handoff/<milestone>-<role>.md`: done, proof (command and output, images), open problems, next. Ten lines is enough.
- **State.** Only the producer edits `docs/STATE.md`: what works, what is broken, next step. Any new agent reads it first.
- **Dispatch neutrally.** Give a role the task and files, not the answer you expect. Give QA the criteria and the build, not the builder's account.

## Starting a role

```
python studio/team.py roles
python studio/team.py prompt programmer --project <folder> --task "..."    # paste into any agent, or pipe to codex exec / claude -p
python studio/team.py install <folder>      # Claude Code subagents in .claude/agents/ (scaffold does this)
python studio/team.py check                 # every skill named by a role still exists
```
