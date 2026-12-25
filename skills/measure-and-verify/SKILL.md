---
name: measure-and-verify
description: Make an agent prove game quality with measurements and replays - foot sliding, frame hitches, blown-out frames, collision holes - and use a second agent to try to break the build. Use when something looks wrong, before claiming a fix, and before publishing.
---

# Measure, break, measure again

## Turn a complaint into a number

**Foot sliding.** Take the lowest vertices at the front and back of each boot and track them in world space every tick. A contact starts when a point stays within 10 mm of the ground for three ticks. Report the furthest it travels until lift-off.

```
python scripts/foot_slide.py --test
python scripts/foot_slide.py track.json
```

Track toe and heel separately: checking only the whole sole misses a toe dragging while the heel lifts. In one project the worst slide went from 831 mm to 4 mm over 7,440 ticks per build. Add checks for what a fix can break: hip height, time in the air, maximum ankle travel.

**Frame hitches.** Look at the slowest frame, not the median. One build had a median of 16.7 ms and a single frame of 784 ms; after the fix the slowest was 18.5 ms. A frame-by-frame video capture hides this, so also run under the browser's own clock.

**White frames.** Do not guess the cause. Render the bad frame again with scene objects hidden one at a time. In one case it was smooth puddles reflecting the key light. `scripts/scan.py` finds blown-out frames.

## Use a second agent as tester

1. Give an independent agent a playable file and a destination. Ask for the shortest reproducible failure it can find.
2. Get coordinates, inputs and the worst frame before editing. Keep a separate copy of the build.
3. Check the reported failure and a legitimate trip through the same area, including save, reload and reward.

One such tester walked the hero up a cliff by holding one key.

## Report honestly

- Say which build a number came from.
- A sampled check does not certify every vertex or every route. Say what was not covered.
- A number that passes can still look wrong. Look at the replay.
