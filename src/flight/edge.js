// The end of the city. Nobody meets a wall in the sky: near the edge the air grows restless, then a front rolls down from the hills. It lifts the outer wing,
// the pilot goes with it, and the machine swings round until it looks at the city again. Real air on the wings and the pilot's own weight, no force from nowhere.
// createEdge({ bounds, seed }) -> { update(dt, state), reset(), at(x, z), out }
// bounds: { rounds: [[x, z, rx, rz], ...], roads: [[x0, z0, x1, z1, r], ...], blend }  ellipses and broad corridors in city metres; inside any of them is free flight.
// out: { f 0..1 strength, u, v, w wind added everywhere (m/s), tip: extra rising air at the right wing tip (the left gets the opposite), lean -1..1 and hold 0..1 for the pilot }
const { sin, cos, sqrt, abs, min, max, exp, hypot } = Math;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const hash = (n, k) => { const s = sin(n * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };

export const EDGE_TUNING = { warn: 340, start: -50, head: 2.4, rise: 1.3, tip: 2.3, bank: 0.5, swell: 2.1, fade: 3.4 };

export function createEdge({ bounds, seed = 1505, ...tune } = {}) {
  const T = { ...EDGE_TUNING, ...tune }, B = { rounds: [], roads: [], blend: 260, ...bounds }, out = { f: 0, u: 0, v: 0, w: 0, tip: 0, lean: 0, hold: 0, d: -1e4 };
  // metres beyond the edge, negative inside
  function dist(x, z) {
    let s = 0; const k = B.blend, add = (d) => { s += exp(-d / k); };
    for (const [cx, cz, rx, rz] of B.rounds) { const a = (x - cx) / rx, b = (z - cz) / rz, q = hypot(a, b), g = hypot(a / rx, b / rz); add(q > 1e-3 ? (q - 1) * q / max(g, 1e-9) : -min(rx, rz)); }
    for (const [x0, z0, x1, z1, r] of B.roads) { const dx = x1 - x0, dz = z1 - z0, t = clamp(((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz), 0, 1); add(hypot(x - x0 - t * dx, z - z0 - t * dz) - r); }
    return -k * Math.log(max(s, 1e-30));
  }
  const place = { d: 0, nx: 0, nz: 1 };
  function at(x, z) { const e = 20, gx = dist(x + e, z) - dist(x - e, z), gz = dist(x, z + e) - dist(x, z - e), l = hypot(gx, gz) || 1; place.d = dist(x, z); place.nx = gx / l; place.nz = gz / l; return place; }

  let n = 0, age = -1, off = 0, side = 1, power = 1, rest = 0, t = 0, gone = 0, tired = 0;      // tired: whoever keeps flying at the edge meets longer, softer pushes, not a beating
  function reset() { age = -1; off = rest = gone = tired = 0; Object.assign(out, { f: 0, u: 0, v: 0, w: 0, tip: 0, lean: 0, hold: 0 }); }
  function update(dt, state) {
    const p = state.com ?? state.pos, v = state.vel, E = at(p.x, p.z), h = hypot(v.x, v.z) || 1, away = (v.x * E.nx + v.z * E.nz) / h; t += dt; rest = max(0, rest - dt); tired = max(0, tired - dt / 40); out.d = E.d;
    const crossing = E.d > T.start && away > clamp(0.12 - E.d / 500, -0.6, 0.12), alive = state.agl > 3 && !state.grounded;
    if (age < 0 && alive && crossing && rest <= 0) {        // a new front. Which way round: the shorter one; flying straight at the edge, the way the wings already lean
      age = off = gone = 0; n++; const cr = v.x * E.nz - v.z * E.nx; side = abs(cr) / h > 0.22 ? (cr > 0 ? -1 : 1) : abs(state.bank) > 0.05 ? Math.sign(state.bank) : hash(n + seed, 1) < 0.5 ? -1 : 1; power = (0.85 + 0.3 * hash(n + seed, 2)) * (1 - 0.4 * min(1, tired)); tired = min(1.5, tired + 0.6);
    }
    let f = 0, hold = 0;
    if (age >= 0) {
      age += dt; if (away < -0.62 || !alive) gone = 1; if (gone) off += dt; const s = ss(0, T.swell, age), e = 1 - ss(0, T.fade, off); f = s * e; hold = ss(0.5, 0.5 + T.swell, age) * (1 - ss(0, T.fade * 0.8, off));
      if (off > T.fade) { age = -1; rest = 1.5; f = hold = 0; }
    }
    // the breath before it: small uneven puffs from ahead, only when flying outwards
    const near = ss(-T.warn, T.start, E.d) * ss(-0.1, 0.5, away) * (alive ? 1 : 0), breath = near * (0.5 + 0.5 * sin(t * 1.9 + 1.3 * sin(t * 0.7))) * 0.45;
    // surges: no real gust blows evenly
    const surge = 1 + 0.22 * sin(age * 2.3 + n) + 0.12 * sin(age * 5.1 + 2 * n), far = 1 + 0.5 * ss(60, 400, E.d), a = f * power * surge * far, push = a * T.head + breath * 1.5 * (1 - f);
    out.u = -E.nx * push; out.w = -E.nz * push; out.v = a * T.rise * (age < 2.6 ? 1 : 0.6 + 0.4 * exp(-(age - 2.6))) + breath * 0.5 * sin(t * 2.7);
    // the lifted wing: hard in the first two seconds, then only as much as keeps it up
    out.tip = -side * a * T.tip * (0.32 + 0.68 * exp(-((age - 1.6) ** 2) / 1.5)) + breath * 0.55 * sin(t * 1.55 + 0.8 * sin(t * 0.9));
    out.lean = side * T.bank * (0.92 + 0.12 * hash(n + seed, 3)) * min(1.25, far); out.hold = hold; out.f = max(f, breath * 0.6); return out;
  }
  return { update, reset, at, out, bounds: B };
}
