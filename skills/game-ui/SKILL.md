---
name: game-ui
description: Design game UI from references instead of inventing it - screen list, one style anchor, layout rules, build, screenshot, compare. Use for any HUD, menu, inventory, map, settings, dialogue or result screen, and when UI looks cheap or generic.
---

# Game UI from references

Agent-made UI tends to end up with emoji, placeholders and generic icons. Do not design a screen from memory.

## Steps

1. **List the screens** the milestone needs (title, HUD, pause, result, inventory...). Build only those.
2. **Find references**, with `scripts/ui_refs.py`:
   ```
   python scripts/ui_refs.py types
   python scripts/ui_refs.py sets dark fantasy --style dark-and-gritty --genre rpg
   python scripts/ui_refs.py get <set> --out <project>/docs/art/refs
   ```
3. **Pick one set as the style anchor.** Mixing sets gives a mixed interface. Show the owner 2-3 candidates and let them choose.
4. **Open the pictures and write the rules** in `docs/art/REFERENCES.md`: where each element sits, sizes as a share of the screen, type (weight, case), colours, frame and panel style, icon style, spacing, what is hidden during combat.
5. **Make the art**: panels, frames and icons as real images (Codex image generation, one sample first) or clean CSS or engine themes. Record them in `assets/REGISTER.md`.
6. **Build with live data.** Text stays text, never baked into a picture.
7. **Screenshot and compare** side by side with the anchor, at each target size. Fix, repeat.

## Starting values
A new web project has `src/ui/theme.css` (tokens), `src/ui/hud.mjs` (HUD and result screen), icons in `assets/ui/icons/`. Build on them; change tokens to match the style anchor.

| Token | Start with |
|---|---|
| text | 16 px desktop, 18 px phone |
| title | 28 px desktop, 30 px phone; weight 700 |
| spacing | 4, 8, 16, 24 px; nothing in between |
| radius | one value for panels and buttons (8 px) |
| colours | background, panel, line, text, one accent; red only for danger |
| touch target | at least 44 px high |

For more icons and a font, take one set and one family with a licence that allows your use, and record them in `assets/REGISTER.md`.

## Evidence the gates ask for
`UI-SHOTS.md` rows `| screen | size | screenshot | reference |`: phase 1 in `docs/art/`, polish in `docs/qa/` at two or more sizes. `tools/smoke.mjs` writes screenshots to `out/ui/`; `out/` is not committed, so copy the ones you cite into `docs/`.

## Pass criteria

- The player, enemies and warnings stay uncovered in play. Big panels open only when the player asks and pause or dim the game.
- Health and the main resource readable at a glance on the smallest target screen.
- One type family for text plus at most one display face; text at least 16 px on desktop, larger on phones.
- One icon style. No emoji, no placeholder, no default browser controls, no scrollbars.
- Every button has hover, focus, pressed and disabled states; menus work with keyboard or gamepad.
- Nothing overlaps at 16:9, 20:9 and phone portrait if the game supports it.

## About the references

They are AI generated and imitate real games closely. Learn layout and mood from them; do not copy a known game's art, icons or marks, and do not put the pictures in the game. They are not user tested: a screen can look good and still be bad to use.
