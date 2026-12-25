---
name: motion-and-look
description: Review checklist for character motion and visual quality - gait, weight, turning, foot sliding, attacks, cloth, necks and hands, placeholders, reference comparison, UI. Use when building or reviewing any character, enemy, NPC, animation, scene or HUD, and before showing it to anyone.
---

# Motion and look

## Before building

- Collect 2-5 reference images or a clip. Note in `docs/art/REFERENCES.md` what makes each good, as visible behaviours.
- Pick the camera distance the player will really see. Judge there first, then close up.

## Motion, every moving character

| Check | How |
|---|---|
| Feet do not slide | `skills/measure-and-verify/scripts/foot_slide.py`, toe and heel separately |
| Gait width natural | front view: feet under hips, not spread |
| Arms swing against legs, elbows bent, not stiff | side view strip of a run cycle |
| Weight shifts | hips lead, trunk follows, landing compresses |
| Turning, including 180° at full speed | play it; watch the planted foot and the pelvis |
| Attack reads | wind-up long enough, fast strike, follow-through, recovery |
| Transitions | draw and sheathe, start and stop: no pops |
| Contact | hands stay on grips, weapons do not pass through body or cloth |
| NPC and side characters | the same list; idle and work animations do not fight each other |

Capture a frame strip per move and look at it. A passing number with an ugly strip is a fail.

## Look

- Side by side with the reference, same angle.
- Anatomy basics: a neck, hands with fingers that read, hair and cloth not clipping.
- Nothing on screen is a placeholder. Cut it from the shot or finish it.
- Each class or enemy type has its own silhouette and moves, not only a colour.
- Effects: no washed-out frames, the hero stays visible.
- UI: real art or clean type, no emoji, no placeholder icons, readable on a phone, labels not covering characters.
- World: connected, landmarks visible, a reason to go to each place.
