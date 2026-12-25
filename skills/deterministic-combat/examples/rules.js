// Deterministic combat at 60 ticks a second. No rendering here: the same commands always
// give the same fight, which is what lets a bot record it and the camera replay it.
export const HERO = { cut: { wind: 8, end: 24, reach: 2.6, pow: 45 }, dash: { end: 20, safe: [3, 15], dist: 3 } }
export const BOSS = {
  sweep: { wind: 34, end: 72, reach: 3.2, arc: 1.6, pow: 30 },
  slam: { wind: 50, end: 96, reach: 3.4, arc: Math.PI, pow: 55, throws: 2.4 },
}
const ORDER = ["sweep", "sweep", "slam"]
export const DOWN = { land: 26, end: 70 }

export function create() {
  return {
    tick: 0, over: null, events: [],
    hero: { x: -3, z: 0, r: Math.PI / 2, hp: 200, cap: 200, act: null, age: 0, down: null },
    boss: { x: 2.5, z: 0, r: -Math.PI / 2, hp: 900, cap: 900, act: null, age: 0, cool: 40, turn: 0 },
  }
}
const angle = (a, b) => Math.atan2(b.x - a.x, b.z - a.z)
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z)
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a))
function move(a, x, z) {
  a.x += x
  a.z += z
  const out = Math.hypot(a.x, a.z)
  if (out > 6) {
    a.x *= 6 / out
    a.z *= 6 / out
  }
}
export function step(g, cmd = {}) {
  g.events = []
  if (g.over) return
  g.tick++
  const p = g.hero, b = g.boss
  const emit = (kind, at, more) => g.events.push({ kind, tick: g.tick, x: at.x, z: at.z, r: at.r, ...more })
  const hurt = (who, pow, move_) => {
    who.hp = Math.max(0, who.hp - pow)
    emit("hit", who, { who: who === p ? "hero" : "boss", pow, move: move_ })
    if (!who.hp) g.over = who === p ? "lost" : "won"
  }
  if (p.down && ++p.down.age >= DOWN.end) p.down = null
  if (p.down) {
    const out = (a) => 1 - (1 - Math.min(1, a / DOWN.land)) ** 2
    const far = p.down.far * (out(p.down.age) - out(p.down.age - 1))
    move(p, -Math.sin(p.r) * far, -Math.cos(p.r) * far)
    if (p.down.age === DOWN.land) emit("thud", p)
    cmd = {}
  }
  if (p.act && ++p.age >= HERO[p.act].end) p.act = null
  if (!p.act && !p.down) {
    if (cmd.dash) {
      p.r = cmd.x || cmd.z ? Math.atan2(cmd.x || 0, cmd.z || 0) : p.r
      p.act = "dash"
      p.age = 0
    } else if (cmd.attack) {
      p.r = angle(p, b)
      p.act = "cut"
      p.age = 0
      emit("swing", p)
    } else if (cmd.x || cmd.z) {
      const len = Math.hypot(cmd.x || 0, cmd.z || 0)
      p.r = Math.atan2(cmd.x || 0, cmd.z || 0)
      move(p, ((cmd.x || 0) / len) * 0.075, ((cmd.z || 0) / len) * 0.075)
    }
  }
  if (p.act === "dash" && p.age < 12) move(p, Math.sin(p.r) * HERO.dash.dist / 12, Math.cos(p.r) * HERO.dash.dist / 12)
  if (p.act === "cut" && p.age === HERO.cut.wind && dist(p, b) <= HERO.cut.reach) hurt(b, HERO.cut.pow, "cut")
  if (g.over) return
  if (b.act) {
    const m = BOSS[b.act]
    b.age++
    if (b.age < m.wind - 12) b.r += Math.max(-0.05, Math.min(0.05, wrap(angle(b, p) - b.r)))
    if (b.age === m.wind) {
      emit("strike", b, { move: b.act, reach: m.reach })
      const safe = p.down || (p.act === "dash" && p.age >= HERO.dash.safe[0] && p.age <= HERO.dash.safe[1])
      if (!safe && dist(b, p) <= m.reach && Math.abs(wrap(angle(b, p) - b.r)) <= m.arc) {
        hurt(p, m.pow, b.act)
        if (m.throws && p.hp) {
          p.r = angle(p, b)
          p.act = null
          p.down = { age: 0, far: m.throws }
          emit("thrown", p)
        }
      }
    }
    if (b.age >= m.end) {
      b.act = null
      b.cool = 24
    }
  } else if (b.cool > 0) b.cool--
  else if (dist(b, p) > 2.6) {
    b.r = angle(b, p)
    move(b, Math.sin(b.r) * 0.045, Math.cos(b.r) * 0.045)
  } else {
    b.act = ORDER[b.turn++ % ORDER.length]
    b.age = 0
    b.r = angle(b, p)
    emit("windup", b, { move: b.act, wind: BOSS[b.act].wind, reach: BOSS[b.act].reach })
  }
}
