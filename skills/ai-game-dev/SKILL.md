---
name: ai-game-dev
description: Take a game from one request to a playable, measured build with AI agents, in small verified steps. Use when starting a new game, or when a prototype has stalled, feels flat, or grows without direction.
---

# AI game development, one verified step at a time

## Order of work

| # | Step | Done when | Skill |
|---|------|-----------|-------|
| 1 | Ask for a plan, then the smallest loop: move, fight, win or lose, retry, save | It plays from start to finish | `deterministic-combat` |
| 2 | Give the agent a target: a reference picture or clip, and a written list of what makes it good | The list names visible behaviours, not adjectives | |
| 3 | Characters from scripts | Preview renders from three angles look right | `code-built-characters` |
| 4 | World and textures from data and code | The same data drives rules and picture | `code-built-world` |
| 5 | Combat feel: poses, then effects, one layer at a time | You judged each layer before adding the next | `deterministic-combat` |
| 6 | Measure, then send a second agent to break it | Numbers before and after, and a replay for each bug | `measure-and-verify` |

Do not start step 3 before step 1 plays. Art added to a loop that does not work gets thrown away.

## What to ask the agent for

- **Scripts that build things**, not finished files. When something looks wrong you change a line and run it again.
- **One source of truth per thing.** Moves, roads and hit ranges are data that rules and visuals both read.
- **Change the model, keep the skeleton.** A boss can get a new body on the old bones and every old attack still works.
- **A preview before any long render or capture.**

## Example prompts

- "Write a plan first. Then build a browser action game in Three.js with one map, four enemies, win, lose, retry and save. Run the rules at a fixed 60 ticks a second."
- "Write a Blender Python script that builds this character from cross-section rings, with a skeleton, and exports a .glb."
- "Replay the same inputs, track the toe and heel of each boot every tick, and report the longest slide while the foot is on the ground."

## Habits that save time

- Make a screenshot sheet after every visual change. Passing numbers do not mean it looks good.
- When the same complaint comes back twice, stop tuning and find a way to measure it.
- Play it yourself. People still find things the agents miss.
- Say what is staged, borrowed or generated.
