// Low flight: over the roofs, down into the streets, a few metres above the paving. Wide streets are free; where the way ahead closes, the air begins to rise in time.
// Twenty times a second the machine's real path is flown ahead in thought: along the middle line of the street with its bends, or straight on, steered as the pilot steers it.
// If gliding on stays clear, nothing happens. If not, the same path is flown with a soft swell of rising air that starts now, or a little later. While a later start still clears
// everything the pilot is left alone; when it no longer does, the swell begins, no stronger than it has to be, and lets go over the roofs. It is air under the wings plus the pilot's own weight, never a hidden hand.
// Two quiet helpers: the air that piles up under wings close to the ground carries the glide along a street, and between two walls the pilot leans gently along its middle.
// createLow({ heightAt, half }) -> { update(dt, state, turn, pitch), reset(), out }. Plain numbers only: heightAt(x, z, y) is the top of what is solid there (y given: at that height, so open air under eaves).
const { sin, cos, tan, atan, atan2, abs, min, max, exp, hypot, floor, PI } = Math;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

export const LOW_TUNING = {
  side: 0.62,          // m of air wanted beyond each wing tip: 2 x (half span + side) = 7.8 m of clear street
  glide: 0.4,          // the same while simply gliding on along a street: what the steering wanders comes out of the rest
  below: 1.45, under: 0.75,      // m wanted under the middle of the machine and under a wing tip
  reserve: 1.1,        // m more than that over everything the swell carries it across
  ahead: 7.5, step: 0.2,         // s looked ahead, s a step
  plan: 6.0, top: 7.6, // m/s of rising air the plan counts on, and the most there is
  up: 4.5, fast: 7.0, down: 3.0, // m/s2: how fast it grows, grows when it is late, and fades
  sink: 1.4, lag: 0.42,          // m/s the machine sinks in still air, s it takes to follow the air (measured on the flight model)
  nose: [0.55, 0.38, 0.5], dive: 0.5, drag: 0.33,      // out of a dive the nose waits so many s, then comes up at so many rad/s; into one it goes down at the last; rad of dive at full stick; 1/s back to gliding speed (measured)
  bank: 0.72, roll: [0.35, 0.8], // rad of bank for swinging aside; s: how the machine takes up a bank (body, then wings; measured)
  aim: 12, lead: 0.9, keep: 0.42,     // m ahead that the pilot aims at along the street, from where he will be in this many s; rad of bank he uses for it
  free: [0.2, 0.7],   // stick: below, the pilot keeps to the street; above, the stick alone counts
  sure: 3, soon: 1.2,  // so many looks in a row must see the wall, unless it is nearer than this many s
  held: [0.7, 3.5],    // s a stick is taken to stay where it is: two guesses, both must come out well
  cushion: 1.75, skim: 2.4       // m/s and m: air piled up under the wings close to the ground
};
const WAYS = [5, -5, 11, -11, 20, -20, 35, -35, 60, -60, 95, -95].map((d) => d * PI / 180), LATER = [1, 1.6, 2.4, 3.4],  POWER = [0, 1.4, 2.6, 4.2, 6, 7.6], NEAR = [0, -1.5, 1.5, 4, 6.5];

export function createLow({ heightAt, half = 3.28, seed = 1505, ...tune } = {}) {
  const T = { ...LOW_TUNING, ...tune }, out = { f: 0, lift: 0, u: 0, w: 0, tip: 0, lean: 0, hold: 0, keep: 0, street: 0, margin: 9, way: 0, lane: 9, width: 0 };
  // H: top of what stands there; B: what is still solid a metre lower. Under wide eaves only the wall is in the way, and streets are as wide as they are.
  // surface heights on a 1 m grid, looked up once: the city does not move. A new city or late tiles: entries live 20 s
  const N = 512, H = new Float32Array(N * N), KX = new Int32Array(N * N).fill(1 << 30), KZ = new Int32Array(N * N), AT = new Float32Array(N * N), B = new Float32Array(N * N); let clock = 0;
  function top(x, z, y) { const i = floor(x), j = floor(z), c = (j & N - 1) * N + (i & N - 1); if (KX[c] !== i || KZ[c] !== j || clock - AT[c] > 20) { KX[c] = i; KZ[c] = j; AT[c] = clock; H[c] = heightAt(i + 0.5, j + 0.5); B[c] = NaN; }
    if (y === undefined || y > H[c] - 1) return H[c]; if (B[c] !== B[c]) B[c] = heightAt(i + 0.5, j + 0.5, H[c] - 1); return B[c]; }
  const reach = half + T.side, X = [0, -reach, reach, -reach / 2, reach / 2], slim = half + T.glide, XG = [0, -slim, slim, -slim / 2, slim / 2], wide = reach + 4, XW = [0, -wide, wide, -wide / 2, wide / 2];      // swinging aside needs room to spare
  const S = { x: 0, y: 0, z: 0, a: 0, r: 0, v: 12, vy: 0, w: 0, nose: 0, stick: 0, push: 0, q: 0, hold: 0.7 };

  // ---- the middle line of the street ahead, followed round its bends ------------------------------------
  const M = 24, LEG = 4, px = new Float64Array(M + 1), pz = new Float64Array(M + 1), lane = { on: false, W: 0, seen: 0 }; let sl = 14, sr = 14;
  // free metres to the left and right, over the stretch of street in NEAR: one jagged cell does not shift the middle, and the line stays out of pockets that end at a corner
  const blocked = (x, z, c, n, y) => { for (const d of NEAR) if (top(x + n * d, z - c * d, y) > y) return true; return false; };
  function sides(x, z, c, n, y) { sl = sr = 14; for (let q = 0.5; q < 14 && (sl === 14 || sr === 14); q += 0.5) { if (sl === 14 && blocked(x - c * q, z - n * q, c, n, y)) sl = q; if (sr === 14 && blocked(x + c * q, z + n * q, c, n, y)) sr = q; } }
  function trace() {
    const y = S.y + 0.4; let x = S.x, z = S.z, a = S.a, W = lane.W, seen = 0; px[0] = x; pz[0] = z;
    for (let i = 1; i <= M; i++) {
      const c = cos(a), n = sin(a); let qx = x + n * LEG, qz = z - c * LEG, o = 0; sides(qx, qz, c, n, y); const l = sl, r = sr;
      if (top(qx, qz, y) > y) { for (let k = i; k <= M; k++) { x += n * LEG; z -= c * LEG; px[k] = x; pz[k] = z; } break; }      // the street ends at a house
      if (W && l + r > W + 3 && min(l, r) < W) o = l < r ? W / 2 - l : r - W / 2;                       // a side street or a small square opens: hold the distance to the wall that goes on
      else if (l < 14 && r < 14) { o = (r - l) / 2; W = W ? W + (min(l + r, 16) - W) * 0.2 : min(l + r, 16); }
      if (i <= 7 && (l < 14 && r < 14 || lane.on && W && min(l, r) < W)) seen++; if (i === 1 && W) lane.W = W;
      o = clamp(o, -1.1, 1.1); qx += c * o; qz += n * o; const b = atan2(qx - x, -(qz - z)); a += clamp(atan2(sin(b - a), cos(b - a)), -0.3, 0.3) * 0.7; x = qx; z = qz; px[i] = x; pz[i] = z;
    }
    lane.seen = seen / 7; lane.on = seen >= 3; if (!seen) lane.W = 0;
  }
  // bank that takes the machine from x, z on course a (turning at r) to the line, aiming a fixed way ahead
  function follow(x, z, a, r, v, from) { const m = a + r * T.lead / 2; x += sin(m) * v * T.lead; z -= cos(m) * v * T.lead; a += r * T.lead; let i = from; while (i < M && (px[i] - x) * sin(a) - (pz[i] - z) * cos(a) < T.aim) i++; follow.i = max(from, i - 5); const dx = px[i] - x, dz = pz[i] - z, L = hypot(dx, dz) || 1, e = atan2(dx, -dz) - a; return clamp(atan(2 * v * v * sin(e) / (L * 9.81)), -T.keep, T.keep); }

  const grip = (w) => ss(0.5, 3, w);                                                                     // a weak swell only carries; a strong one takes the steering as well

  // ---- one way flown ahead ------------------------------------------------------------------------------
  // way: null along the street, else a change of course. start: when the swell begins (99: never). power: how strong it gets. Returns the smallest room left, metres; fail.t: when
  const fail = { t: 99 };
  function fly(way, start, power, time = T.ahead) {
    const P = way === null ? XG : abs(way) > 0.3 ? XW : X, h = T.step, want = S.a + (way || 0); let x = S.x, z = S.z, y = S.y, a = S.a, r = S.r, b = S.q, vy = S.vy, w = S.w, nose = S.nose, V = S.v, m = 9, idx = 0; fail.t = 99;
    const kb = 1 - exp(-h / T.roll[0]), kr = 1 - exp(-h / T.roll[1]), kv = 1 - exp(-h / T.lag);
    for (let t = h; t <= time; t += h) {
      const swell = t > start, stick = S.stick * exp(-((t / S.hold) ** 2)), give = swell ? grip(w) : 0; let q;
      const hand = ss(T.free[0], T.free[1], abs(stick)) * (1 - give);                                      // how much of the steering is the stick's
      if (way === null) { const l = follow(x, z, a, r, V, idx); idx = follow.i; q = l + (stick * 0.84 - l) * hand; }
      else { q = give ? clamp(1.5 * (want - a - r * 0.5), -T.bank, T.bank) : 0; q += (stick * 0.84 - q) * (1 - give); }
      b += (q - b) * kb; r += (9.81 * tan(b) / V - r) * kr; a += r * h; const c = cos(a), n = sin(a); { const d = V * cos(nose) * h; x += n * d; z -= c * d; }
      w = swell ? (w < power ? min(power, w + T.up * h) : max(power, w - T.down * h)) : max(0, w - T.down * h); const nt = swell ? 0 : T.dive * S.push; nose += clamp(nt - nose, swell && t < start + T.nose[0] ? 0 : -T.nose[1] * h, T.nose[2] * h); if (V > 12 || nose > 0.05) V += (9.81 * sin(nose) - T.drag * (V - 12)) * h;
      const dip = min(0.75, abs(r * V / 9.81)), mid = top(x, z, y); let lo = mid, hi = mid, g = mid + T.below;
      for (let k = 1; k < 5; k++) { const o = P[k], e = top(x + c * o, z + n * o, y); lo = min(lo, e); hi = max(hi, e); g = max(g, e + T.under + (r * o > 0 ? abs(o) * dip * 0.9 : 0)); }
      vy += (w - T.sink - V * sin(nose) + (swell ? 0 : T.cushion * ss(T.skim + 3.2, T.skim, y - mid)) - vy) * kv; y += vy * h;
      let room = y - g; if (hi - lo < 1.5 && y - hi > 1.2) room = max(room, T.reserve + 0.2);              // level ground close below is no obstacle
      if (room < m) { m = room; if (m < 0 && fail.t > 98) fail.t = t; if (m < -12) return m; }
    }
    return m;
  }

  // the same with the stick let go soon and with the stick held
  function safest(way, start, power, time) { S.hold = T.held[0]; let m = fly(way, start, power, time); if (abs(S.stick) > 0.12) { S.hold = T.held[1]; m = min(m, fly(way, start, power, time)); S.hold = T.held[0]; } return m; }

  let on = false, late = false, seen = 0, age = 0, n = 0, wait = 0, way = null, course = 0, power = 0, wind = 0, base = 9, keep = 0, street = 0, lean = 0;
  function reset() { on = late = false; lane.on = false; lane.W = 0; age = seen = wait = power = wind = keep = street = lean = 0; S.q = 0; way = null; base = 9; KX.fill(1 << 30); Object.assign(out, { f: 0, lift: 0, u: 0, w: 0, tip: 0, lean: 0, hold: 0, keep: 0, street: 0, margin: 9, way: 0, lane: 9, width: 0 }); }

  // the best course for a swell of this strength starting now: along the street if that clears, else straight on, else aside
  let bw = null, bm = 0;
  function choose(p) {
    let best = -1e9; bm = -1e9; bw = null; const put = (w, m, cost) => { const s = min(m, 3) - cost + (on && way !== null && w !== null && abs(w - way) < 0.2 ? 1 : 0); if (s > best) { best = s; bw = w; bm = m; } };
    if (lane.on) { const m = fly(null, 0, p); out.lane = m; put(null, m, 0); if (m >= T.reserve) return; }
    { const m = fly(0, 0, p); put(0, m, 0.3); if (m >= T.reserve) return; }
    for (const w of WAYS) put(w, fly(w, 0, p), 0.3 + abs(w) * 1.4 + (on && way && w * way < 0 ? 0.6 : 0) - (S.stick * w > 0 ? 0.25 : 0));
  }

  function think(state, stick, pitch) {
    const p = state.com ?? state.pos, v = state.vel, vh = hypot(v.x, v.z); S.x = p.x; S.y = p.y; S.z = p.z; S.v = max(9, hypot(vh, v.y)); S.vy = v.y; S.w = wind; S.stick = stick; S.push = max(0, -pitch);
    S.a = vh > 3 ? atan2(v.x, -v.z) : state.heading; S.r = 9.81 * tan(clamp(state.bank, -1.1, 1.1)) / S.v; S.nose = clamp(-0.085 - (state.pitch ?? 0), 0, 0.9);
    trace(); street += (lane.seen - street) * 0.12; const b = lane.on ? follow(S.x, S.z, S.a, S.r, S.v, 0) : 0; keep = lane.on ? (b / 0.84 - stick) * (1 - ss(T.free[0], T.free[1], abs(stick))) : 0;      // instead of the stick, not on top of it
    S.q += ((clamp(stick + keep, -1, 1) * 0.84 * (1 - out.hold) + lean * out.hold) - S.q) * (1 - exp(-0.05 / T.roll[0])); S.hold = T.held[0];
    // high over everything
    if (!on && S.y - top(S.x, S.z) > 75 && S.vy > -8) { let hi = -1e9; for (let d = 10; d <= S.v * T.ahead; d += 9) hi = max(hi, top(S.x + sin(S.a) * d, S.z - cos(S.a) * d)); if (S.y - hi > 40) { out.margin = 40; return; } }
    const path = lane.on ? null : 0;
    if (!on) {
      let safe = true, t = 99; out.margin = 9;
      const along = lane.on && stick * b > 0 && abs(stick) * 0.84 < abs(b) + 0.2;                          // a stick that goes with the bend will be let go after it
      for (const hold of abs(stick) > 0.12 && !along ? T.held : [T.held[0]]) {
        S.hold = hold; const m = fly(path, 99, 0), f = fail.t; out.margin = min(out.margin, m); t = min(t, f); if (m >= 0.3) continue;
        let ok = false; for (const d of LATER) { if (d > f || ok) break; ok = fly(path, d, T.plan) >= T.reserve; } if (!ok) safe = false;      // a later start still does: there is time
      }
      S.hold = T.held[0]; if (safe) { seen = 0; return; } if (++seen < T.sure && t > T.soon) return; seen = 0;
      choose(T.plan); if (t > 2.5 && fly(path, 0.5, T.plan) > bm + 0.5) return;                            // better past the next cornice
      on = true; age = 0; n++; way = bw; course = S.a + (bw || 0); power = T.plan; late = bm < 0;
    } else {
      if (way !== null && grip(wind) < 0.6) course = S.a; if (way !== null) way = atan2(sin(course - S.a), cos(course - S.a));
      if (wind < 1 && safest(path, 99, 0) >= 0.8) { on = false; out.margin = 9; return; }                  // a false alarm, hardly begun
      // the weakest swell that clears; none when gliding on is safe
      let k = 0, done = false; for (; k < POWER.length && !done; k++) { const m = safest(way === null && !lane.on ? 0 : way, 0, POWER[k]); if (m >= T.reserve * (k ? 1 : 1.4)) { done = true; power = POWER[k]; bm = m; if (way === null && !lane.on) { way = 0; course = S.a; } } }
      if (!done) { choose(T.top); way = bw; course = S.a + (bw || 0); power = T.top; late = bm < 0; } else late = false;
      if (power === 0) { S.push = max(0, -pitch); if (safest(path, 99, 0, 4) > 0.3 && age > 0.6) on = false; else power = T.sink; }
    }
    out.margin = bm; out.way = way ?? 0; lean = way === null ? b : clamp(1.5 * (way - S.r * 0.5), -T.bank, T.bank);
  }

  // which way a wall faces at p, from the ring of heights around it; null in the open
  const face = { x: 0, z: 0 };
  function wall(p, y, r = 3) { let x = 0, z = 0; for (let k = 0; k < 20; k++) { const a = k * PI / 10, c = cos(a), n = sin(a); for (const q of [r * 0.5, r]) if (top(p.x + c * q, p.z + n * q, y) > y) { x -= c; z -= n; } } const l = hypot(x, z); if (l < 0.6) return null; face.x = x / l; face.z = z / l; return face; }

  function update(dt, state, stick = 0, pitch = 0) {
    clock += dt; wait -= dt; if (wait <= 0) { wait = max(0, wait + 0.05); think(state, stick, pitch); }
    const p = state.com ?? state.pos, V = state.airspeed, c = cos(S.a), k = sin(S.a); age += dt;
    // the swell grows and fades at a steady rate, so it is never felt as a blow; a little unevenness on top
    const goal = on ? power : 0; wind += clamp(goal - wind, -T.down * dt, (late ? T.fast : T.up) * min(1, 12 / max(V, 9)) * dt); out.f = clamp(wind / T.plan, 0, 1.2);
    // air piled up under the wings close to the ground or to a roof: carries the glide, but gives way to a lowered nose
    let g = -1e9; for (const d of [0, 5, 10]) g = max(g, top(p.x + k * d, p.z - c * d, p.y)); base += (p.y - g - base) * (1 - exp(-dt / 0.3));
    const pad = T.cushion * ss(T.skim + 3.2, T.skim, base) * ss(6, 10, V) * (1 - ss(0.6, 1.8, state.vel.y));
    out.lift = max(pad, wind * (1 + 0.05 * sin(age * 3.1 + n) + 0.03 * sin(age * 7.3 + 2 * n)));
    out.u = out.w = 0; out.tip = out.f * 0.35 * sin(age * 2.4 + 1.7 * n);                                  // one wing first
    out.lean = lean; out.hold += ((on ? grip(wind) : 0) - out.hold) * (1 - exp(-dt / 0.2)); out.keep += (keep - out.keep) * (1 - exp(-dt / 0.12)); out.street = street; out.width = lane.W; return out;
  }
  return { update, reset, out, wall, fly, top, tuning: T, line: { x: px, z: pz } };
}
