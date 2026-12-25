---
name: release
tiers: 2 3
owner: yes
check: yes
---
# Phase 6 · Release and feedback

**Goal:** real players, and their problems turned into the next plan.

**Roles:** producer, qa.

## Do

1. Build the package; test that artefact itself on the target platform.
2. Check licences: every file in `assets/REGISTER.md`, notices for reused code.
3. Ask the owner before publishing anything, anywhere.
4. Collect notes, clips and logs in one folder. Group them by what players **saw**. Rank by how many it affects and whether it can be reproduced. Drop what fights the game's intent, and say why.
5. A round of feedback fixes is a new milestone with criteria, back in phase 4.

## Deliverables

- `docs/RELEASE.md`: a line `Artifact: <path>` pointing at the built package, what changed, known problems.
- `docs/FEEDBACK.md` (may start empty apart from its heading and the folder for notes).
- `docs/gates/phase-6.md` with the owner's permission to publish.

## Gate (owner)

The owner allows publishing.
