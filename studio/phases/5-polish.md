---
name: polish
tiers: 2 3
owner: no
check: yes
qa: yes
polish: yes
---
# Phase 5 · Polish and performance

**Goal:** nothing feels sloppy. Polish is measured area by area, never as one average score that can hide a bad failure.

**Roles:** tech-lead, ui-audio, artists, qa (grades).
**Read:** `skills/motion-and-look`, `skills/game-ui`, `skills/measure-and-verify`.

## Bars

| Area | Passes when | Tier |
|---|---|---|
| clarity | a new player understands what to do within 10 seconds, without a wall of text | 2 3 |
| motion | the motion and look checklist passes, with strips or captures | 2 3 |
| ui | the game-ui pass criteria, with screenshots at each target size | 2 3 |
| performance | slowest frame within budget during real play on the target machine, not only the median | 2 3 |
| stability | no stuck state, broken reset, overlapping label or dead-end menu | 2 3 |
| audio | every key event has a sound; no clipping in the busiest scene; playable with sound off | 3 |
| soak | 15 minutes of play (bot or person) without memory growing steadily or timers piling up | 3 |
| devices | runs on an older laptop and a phone (or the named targets), touch if supported | 3 |

Speed habits: reuse bullets, sparks and sounds instead of creating them each frame; cut off-screen work; same movement speed at any frame rate.

## Deliverables

- `docs/qa/POLISH.md`: one row per area, `| area | pass or fail | evidence file |`. The evidence file must exist.
- `docs/qa/UI-SHOTS.md`: `| screen | size | screenshot | reference |` from the real build, at two or more screen sizes, each with its own screenshot; paths from the project root. Written by qa. The `ui` row of `POLISH.md` names a screenshot.
- A QA pass made during this phase (an older one does not count), every milestone still passing, and `check.py` passing.

## Gate

Every area of the tier is `pass` with evidence.
