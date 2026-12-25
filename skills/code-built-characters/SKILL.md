---
name: code-built-characters
description: Build rigged game characters and monsters with Blender Python scripts instead of hand modelling - named skeleton, rings and a few primitive shapes, vertex colours, variants that reuse a builder. Use when an agent has to create or change characters and every change must be repeatable.
---

# Characters as code

Starting point: `scripts/ring_character.py` (tested with Blender 5.3). It builds a rigged, coloured figure and writes `.blend` and `.glb`:

```
blender -b --factory-startup -P scripts/ring_character.py -- out
```

## Method

1. **Bones first.** Declare every joint as a named point in metres. The game finds bones by name, so the names are a contract.
2. **A few primitives.** A ring-based `tube` covers bodies, limbs, horns and cloth. Add `orb`, `rod`, `loop`, `tip` (tapered spike) and `rib` (curved strip) as thin wrappers, and most of a monster is calls to those.
3. **Weights at creation.** Give each vertex its bone weight as you make it. There is no separate skinning step to repair.
4. **Clothes are rings.** A skirt, coat or hood is a list of rings with height, width, depth and colour. Changing a hem is changing a number.
5. **Vertex colours** instead of image textures for stylised models. Vary brightness per ring and per side so surfaces do not look flat.
6. **Assert the rig:** at most four weights per vertex, summing to 1.
7. **Variants call the old builder**, then add a crown, antlers or new colours. Do not copy the code.
8. **Keep detail passes separate**, so ornament can be redone without touching the base body.

## Matching a reference picture

Make or choose a front and back reference in a neutral pose. Measure every joint on it, wrap rings around the body at those heights, then project the picture back on as the texture. Record where the picture came from and whether you may use it.

## Changing a model safely

Keep the skeleton, replace the mesh. Existing poses and attacks keep working. Run the new script on a copy first and compare renders from the same camera.

## Reviewing

Render front, side and three-quarter views after every change and look at them. An agent's description of its own model is not evidence.

