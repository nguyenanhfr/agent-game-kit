---
name: code-built-world
description: Build a game map and its textures from data and code - one list that drives collision, travel map and road mesh, tileable or decal textures painted with noise in Python, and stable frame time in Three.js. Use when adding areas, roads, arenas, floors or walls.
---

# World as data, textures as code

## One list, many readers

Store a road as five numbers: start x, start z, end x, end z, width.

```js
export const roads = [
  [0, 0, 30, 0, 1.9], [30, -16, 30, 14, 1.9],
]
```

Collision, the travel map and the road mesh all read that list, so they cannot disagree. Do the same for arenas, water, spawn points and stations.

When you add terrain that blocks movement, walk both the blocked spot and a route that used to work. One fix for a climbable cliff also cut off a camp and broke a quest replay.

## Painted textures

`scripts/paint_stone.py` writes tileable colour, normal and roughness maps with no source images:

```
python scripts/paint_stone.py textures 60 7
```

| Image | Purpose |
|---|---|
| colour | the pattern you see |
| normal | fake depth for grooves |
| roughness | where it looks wet or polished |
| emissive | what gives off light (add for runes, embers) |

Recipe: draw the layout (cells, rings, joints) with code, add FFT noise for grain so it wraps, derive the normal map from a height field, and keep roughness and glow as separate masks. For a one-off arena floor, draw the pattern as a single disc instead of a tile.

Mirror-smooth wet patches can blow out to white at some camera angles. Check the floor from every camera you plan to use.

Borrowed materials, even CC0 ones such as [Poly Haven](https://polyhaven.com/license), belong in your credits.

## Keeping frame time flat

In Three.js the number of lights selects the shader program, so a change in active lights can stall a frame for hundreds of milliseconds. Keep a fixed number of light slots, move the nearest lights into them, and compile materials before play.
