// Keyframe sampling that does not look stiff. keys: [[tick, [values...]], ...]
// Between ordinary keys velocity carries through; into a key listed in `strikes` it
// accelerates (the snap), and out of it it decelerates (the follow-through).
export function curve(keys, j, t, strikes = []) {
  t = Math.max(keys[0][0], Math.min(keys.at(-1)[0], t))
  let i = 0
  while (i < keys.length - 2 && keys[i + 1][0] <= t) i++
  const [t0, a] = keys[i], [t1, b] = keys[i + 1], span = t1 - t0, u = (t - t0) / span
  if (strikes.includes(t1)) return a[j] + (b[j] - a[j]) * u ** 2.2
  if (strikes.includes(t0)) return a[j] + (b[j] - a[j]) * (1 - (1 - u) ** 2.6)
  const slope = (k) => {
    if (k <= 0 || k >= keys.length - 1) return 0
    if (strikes.includes(keys[k - 1][0]) || strikes.includes(keys[k + 1][0])) return 0
    const l = (keys[k][1][j] - keys[k - 1][1][j]) / (keys[k][0] - keys[k - 1][0])
    const r = (keys[k + 1][1][j] - keys[k][1][j]) / (keys[k + 1][0] - keys[k][0])
    return l * r <= 0 ? 0 : (2 * l * r) / (l + r)
  }
  const u2 = u * u, u3 = u2 * u
  return (2 * u3 - 3 * u2 + 1) * a[j] + (u3 - 2 * u2 + u) * span * slope(i) + (-2 * u3 + 3 * u2) * b[j] + (u3 - u2) * span * slope(i + 1)
}
