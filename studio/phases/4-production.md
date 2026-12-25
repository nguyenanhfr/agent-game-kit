---
name: production
tiers: 2 3
owner: no
check: yes
qa: yes
---
# Phase 4 · Production

**Goal:** the game, milestone by milestone.

**Roles:** all builders; qa.
**Read:** `studio/LOOP.md`, `studio/TEAM.md`, and the guide for the task (`SKILL.md` table).

## Do, per milestone

1. Criteria first in `docs/milestones/<n>.md`.
2. Build in small units; `check.py` green before stacking more.
3. Independent QA: `python studio/qa.py <project> --milestone <n>`. Fix, then QA again in a fresh session. At most 3 rounds, then show the owner what is left.
4. Show the owner screenshots or a clip; take comments as in `studio/LOOP.md` ("Owner critique").
5. Mass art only after the look has been seen in the playable game.

## Deliverables

- `docs/milestones/<n>.md` for each milestone.
- `docs/qa/`: for **every** milestone, its newest report `m<n>-YYYYMMDD-HHMMSS[-who].md` starts with the line `VERDICT: PASS`.
- `check.py` passes.

## Gate

All planned milestones pass QA.
