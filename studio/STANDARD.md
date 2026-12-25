# Indie studio standard

Rules for a game project built by AI agents.

## Phases and tiers

One lifecycle: **phases** give the order (`phases/`, moved with `phase.py`), the **tier** decides which phases apply and how strict they are.

Pick the tier with the owner at the start. Move up when the project earns it; never skip straight to tier 3. An agreed tier can be raised in `check.json`; lowering it means going back to phase 0 and asking.

| | 1 · Spike | 2 · Production | 3 · Release |
|---|---|---|---|
| Question | is this fun? | build it properly | ship it |
| Time | hours to 2 days | weeks | before any publish |
| `check` must pass | build, tests if any | all checks | all checks + platform builds |
| Independent QA | once, at the end | every milestone | full pass, plus a second model |
| Owner plays | at the end | every milestone | release candidate |
| Docs | the brief | brief, decisions, lessons | plus licence register and release notes |

A spike may be messy and is thrown away or rebuilt on the tier 2 skeleton. Do not grow a spike into the product.

## Start of a project

Follow `phases/0-idea.md`. Stack is never fixed in advance: recommend one and let the owner decide.

## Architecture rules

Projects rot when everything can reach everything. These are enforced by `check.py` where a script can see them. Its checks are static heuristics: they catch ordinary mistakes, not a determined bypass, so QA still reads the code. Running `check.py` runs the project's own code and commands: never run it on a project you do not trust.

1. **Rules apart from pictures.** Simulation code imports no rendering, DOM, scene tree or assets. Fixed tick, seeded randomness, emits events. This is what makes tests, bots, replays and saves possible.
2. **Content is data.** Numbers, moves, levels and text live in data files, one place each. A balance change is a data diff.
3. **One direction of dependency.** `sim` <- `view`/`ui` <- `app`. Never the other way.
4. **Small files.** Soft limit 500 lines, hard limit 800. Split by responsibility before adding to a long file.
5. **Folders by responsibility** from day one. No source files piling up in the project root.
6. **Assets have a source.** Every generated or bought asset records tool, prompt or script, date and licence in `assets/REGISTER.md`. Scripts that build assets are committed.
7. **Git from the first hour.** One commit per finished unit of work. No secrets, no file over 50 MB. No push without the owner saying so.
8. **A decision that is hard to reverse gets an entry** in `docs/DECISIONS.md`: what, why, what was rejected.
9. **Refactor when `check` warns**, not "later". A warning that is ignored twice becomes the next task.

## Quality rules

- **References before building.** Put them in `docs/art/REFERENCES.md`; reviews compare side by side.
- **Core before content.** No new class, map or item while motion, look or the loop fail their criteria.
- **Motion is a criterion from milestone 1**, not polish for later (`skills/motion-and-look`).
- **No placeholder in anything shown.** Loop milestones may use simple shapes when the criteria say so; from the art milestone on, finish it or remove it.
- **Deliver what was asked**, without extra packages or files.
- **Stay resumable.** `docs/STATE.md` and a commit at every checkpoint; write them before credit or context runs out.

## Evidence

- "Done" or "pass" comes with the command and its real output. Otherwise write UNVERIFIED.
- Visual work: render it, **open the image**, compare with the reference, then report.
- Numbers that pass can still look wrong. The owner's eyes overrule every score.
- The person or agent who built something does not grade it.

## Cost and safety

- Paid tools: list them with how to call them and what they cost. Make one sample, get it approved, then batch.
- Cheapest route that reaches the bar: code or existing asset before generation.
- Secrets stay where they are (`.env.local`, the tool's own login). Never copy, print or commit them.
- Do not delete the owner's work: move it to `archive/<date>-<reason>/`.
- Long commands run with a timeout; stop only processes you started.

## Talking to the owner

A new direction gets a short plan and a yes before any work. Answer the owner briefly, in their language: what was done, proof, what is next. Ask before spending, publishing, installing software or anything hard to undo.
