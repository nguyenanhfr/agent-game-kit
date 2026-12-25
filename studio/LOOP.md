# The work loop and independent QA

The games got better through repeated loops and a second agent that did not build the thing. It costs tokens and it works.

## One milestone

```
brief with acceptance criteria -> build -> python check.py -> independent QA -> fix -> QA again -> owner plays
```

1. **Criteria first.** Write measurable or visible criteria in `docs/milestones/<n>.md` before building ("the boss telegraphs for 0.5 s", "no foot slides more than 10 mm"). Without them QA has nothing to fail.
2. **Build** in small units. Run `check.py` after each; do not stack work on a red check.
3. **QA** by a fresh agent (below). It reports findings and does not fix.
4. **Fix** only the findings. Then QA again, a fresh session.
5. **Stop** when there is no blocking or major finding.

Limits: at most 3 QA rounds per milestone. If findings remain, stop and show the owner the list; do not lower the bar or edit the report. If the same finding returns twice, stop tuning and find a way to measure it (`skills/measure-and-verify`).

## Making QA independent

- A **different session**, preferably a **different model** (Claude builds, Codex reviews, or the reverse).
- It gets the brief, the criteria, the build and the way to run it. **Not** the builder's explanations, notes or self-assessment.
- A neutral prompt: ask what fails, not whether it is good.
- It must run the game and open screenshots. Reading code is not playing.

```
python studio/qa.py <project> --milestone 1                  # reviewer: codex
python studio/qa.py <project> --milestone 1 --reviewer claude
```

The reviewer works on a throwaway copy without the builder's handoff notes, `docs/STATE.md`, old reports or git history. The report is `docs/qa/m<milestone>-YYYYMMDD-HHMMSS[-who].md` and its first line is exactly `VERDICT: PASS` or `VERDICT: FAIL`; a reviewer started by hand must follow the same two rules. `phase.py` runs the kit's `check.py`, not the project's copy, so put project checks in `check.json` `commands`. The runner runs `check.py` on that copy first and hands over the output and screenshots, because a sandboxed reviewer often cannot start a browser. For live play (keyboard, retry, feel) use `--reviewer claude`, which can, or play it yourself. The report lands in `docs/qa/`. QA sessions use tokens or subscription quota: say so before launching several in a row.

## Owner critique

When the owner comments on a screenshot or clip:

1. Show the exact frame back and restate both what they **like** (keep it safe) and what they dislike.
2. For look, UI or game feel, offer **3 options** side by side, at the smallest target screen. For a plain bug, just fix it.
3. Apply the chosen one, capture the same view again, compare. Then the smaller details.
4. A complaint that comes back twice needs a measurement or a criterion, not another guess.

## Autonomous runs ("keep looping")

Take the top item of `docs/BACKLOG.md`, run the milestone loop, update `docs/STATE.md`, commit, take the next. Never pass an owner gate on your own. Stop and report when: the backlog is empty, the same item fails twice, a decision or money is needed, 3 QA rounds still leave findings, or quota or context is running low.

## Roles for a bigger project

See `TEAM.md`: nine role cards, write scopes and handoffs.

## After the milestone

Write down what was learned: the bug, its cause and how to check for it next time.
