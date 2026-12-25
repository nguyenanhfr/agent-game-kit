---
name: prototype
tiers: 1 2 3
owner: yes
check: yes
---
# Phase 2 · Prototype and the fun gate

**Goal:** find out whether the core is fun before spending on it.

**Roles:** designer, programmer.
**Read:** `skills/deterministic-combat`, `studio/roles/designer.md`.

## Do

1. Name the loop at three depths: the **core action** (about 15 seconds), the **round goal** (3-5 minutes, clear win or loss, fast retry), and **what stays between sessions**.
2. Build the smallest playable loop with simple shapes. Controls learnable in 10 seconds.
3. Play it many times. Ask plainly: am I about to polish a boring game?
4. Before showing the owner, write what would carry forward (findings, tuned numbers, tests) and what will be thrown away.

## Deliverables

- `docs/PROTOTYPE.md`: how to run, the three loop depths, keep list, discard list.
- `check.py` passes.
- `docs/gates/phase-2.md` with the owner's decision.
- Tier 1 only, where this is the last phase: a passing QA report for each milestone (`studio/LOOP.md`).

## Gate (owner plays)

**Keep** (approve), **change** (stay in this phase) or **kill** (stop, start another idea). Do not argue for a loop the owner finds dull, and do not add content to save it.
