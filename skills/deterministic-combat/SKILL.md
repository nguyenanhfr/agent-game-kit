---
name: deterministic-combat
description: Build action combat that can be tested and replayed - fixed 60 Hz rules without rendering, moves as data, events for sight and sound, weighty keyframe motion and code-drawn effects. Use for melee or boss fights, and when attacks feel stiff or effects look crude.
---

# Combat you can replay

Example code to adapt: `examples/rules.js` (deterministic combat), `examples/pose-curve.js` (keyframes with weight), `examples/impact-fx.js` (effects drawn in code, needs Three.js).

## Rules

- Fixed 60 ticks a second. No randomness and no rendering inside the rules.
- The same commands must give the same fight. That makes tests, bots, slow motion and re-shoots cheap.
- A move is data: wind-up, hit ticks, length, reach, arc, damage, cost.
- The rules emit events (`windup`, `strike`, `hit`, `thrown`). Effects and sound only read them.
- Give each enemy a readable warning before it hits.

```js
{ id: "breaker", wind: 27, end: 52, hits: [{ at: 27, reach: 2.7, arc: 2.1, power: 27, stun: true }] }
```

## Motion with weight

Stiffness comes from easing to a stop on every key. `examples/pose-curve.js` samples keys like this:

- carry velocity through ordinary keys;
- accelerate into the hit, decelerate out of it;
- hips lead by a few ticks, hands trail;
- add a short damped shake after impact;
- lift the stepping foot when the stance changes;
- hold the wind-up long enough to read.

## Effects, one layer at a time

Blade arcs, sparks, shockwave, cracked floor, dust. Judge each layer before the next. `examples/impact-fx.js` draws them in code.

Flat rings, glass spheres and solid red discs look cheap. Broken soft shockwaves, billowing dust and a trail sampled from the real blade look better. Clamp shader `pow` inputs: bloom spreads one NaN pixel across a large area.

## A bot that plays

A scripted bot dodges and punishes by rule. A list of blows it deliberately takes makes the enemy look dangerous. Label it as a bot, not a player.
