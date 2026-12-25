---
name: look
tiers: 2 3
owner: yes
---
# Phase 1 · Look

**Goal:** one visual direction the owner chose, for the world, characters and UI. Never ship the first look an agent makes.

**Roles:** world-artist, character-artist, ui-audio.
**Read:** `skills/motion-and-look`, `skills/game-ui`.

## Do

1. Gather 3-5 references. For each write what to borrow and what **not** to copy.
2. Make **3 variations of the same scene**, same camera and layout, so they compare fairly. View them at the smallest target screen.
3. The owner picks, and may mix parts. Refine once or twice.
4. Do the same for one key character and one UI screen.
5. Keep it cheap and reversible: concept images and quick scenes, no mass production.
6. Who writes what: artists put their variations in `docs/art/world/`, `docs/art/characters/` and `docs/art/ui/` and add rows to `docs/art/REFERENCES.md`; the **producer** writes `docs/art/DIRECTION.md` and the approval from the owner's choice.

A grey-box prototype (phase 2) may run at the same time. The chosen look is proven only once it has been seen inside the playable loop.

## Deliverables

- `docs/art/REFERENCES.md` with at least 2 reference rows.
- `docs/art/DIRECTION.md`: the chosen variation, the rejected ones and why, rules for colour, light, shape and type, with image paths.
- `docs/art/UI-SHOTS.md`: `| screen | size | screenshot | reference |`, at least one row. The screenshot is our UI screen, the reference is the image it is judged against; both are png, jpg or webp files, with paths from the project root (keep ours in `docs/art/shots/`). Written by ui-audio.
- `docs/gates/phase-1.md` with the owner's approval.

## Gate (owner)

The owner picks the direction.
