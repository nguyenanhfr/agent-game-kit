---
name: architecture
tiers: 2 3
owner: no
check: yes
---
# Phase 3 · Architecture and plan

**Goal:** a skeleton that can grow without rotting, and an ordered plan.

**Roles:** tech-lead (lead), producer.
**Read:** `studio/STANDARD.md`, `studio/TEAM.md`.

## Do

1. Rebuild on the standard skeleton; carry over only the keep list from the prototype. Do not copy prototype code into it.
2. Set module boundaries, data shapes, save format, seed and the frame budget. Record hard-to-reverse choices and what was rejected.
3. Add project checks to `check.json`: at least a bot or scripted playthrough.
4. Order the backlog: core quality before content. Write criteria for milestone 1, including motion and look.

## Deliverables

- `docs/DECISIONS.md` with at least one `## ` entry.
- `docs/BACKLOG.md`, `docs/milestones/1.md`.
- `check.py` passes on the skeleton.

## Gate

`check.py` passes and the plan is filled. Tell the owner the plan; no approval needed unless the stack or scope changed.
