// Low flight: over the roofs, down into the streets, a few metres above the paving. Nothing interferes until the very last moment.
// Twenty times a second the ways out are flown ahead in thought: a strong gust from below, straight on or while swinging to one side. As long as one of them clears
// everything, the pilot is free. When the last one is about to close, that gust comes. It is air under the wings plus the pilot's own weight, never a hidden hand.
// Two quiet helpers: the air that piles up under wings close to the ground carries the glide along a street, and between two walls the pilot leans a little towards the middle.
// createLow({ heightAt, half }) -> { update(dt, state, turn), reset(), out }
const { sin, cos, tan, atan2, abs, min, max, exp, hypot, floor, PI } = Math;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

export const LOW_TUNING = { below: 1.45, side: 0.42, lag: 0.45, pull: 5.0, climb: 4.6, margin: 0.7, gust: 6.4, bank: 0.78, ahead: 6.6, step: 0.24, cushion: 1.75, skim: 2.4, keep: 0.42, kOff: 0.03, kSt: 1.3 };
const WAYS = [0, 5, -5, 11, -11, 20, -20, 35, -35, 60, -60, 95, -95].map((d) => d * PI / 180);

export function createLow({ heightAt, half = 3.28, seed = 1505, ...tune } = {}) {
  const T = { ...LOW_TUNING, ...tune }, out = { f: 0, lift: 0, u: 0, w: 0, tip: 0, lean: 0, hold: 0, keep: 0, street: 0, margin: 9, way: 0 };
  // H: top of what stands there; B: what is still solid a metre lower. Under wide eaves only the wall is in the way, and streets are as wide as they are.
  // surface heights on a 1 m grid, looked up once: the city does not move. A new city or late tiles: entries live 20 s
  const N = 512, H = new Float32Array(N * N), KX = new Int32Array(N * N).fill(1 << 30), KZ = new Int32Array(N * N), AT = new Float32Array(N * N), B = new Float32Array(N * N); let clock = 0;
  function top(x, z, y) { const i = floor(x), j = floor(z), c = (j & N - 1) * N + (i & N - 1); if (KX[c] !== i || KZ[c] !== j || clock - AT[c] > 20) { KX[c] = i; KZ[c] = j; AT[c] = clock; H[c] = heightAt(i + 0.5, j + 0.5); B[c] = NaN; }
    if (y === undefined || y > H[c] - 1) return H[c]; if (B[c] !== B[c]) B[c] = heightAt(i + 0.5, j + 0.5, H[c] - 1); return B[c]; }
  const reach = half + T.side, X = [0, -reach, reach, -reach / 2, reach / 2], wide = reach + 5, XW = [0, -wide, wide, -wide / 2, wide / 2];      // swinging aside needs room to spare: counted as open only with 5 m more on each side

  let on = false;
  // flies one way out ahead. rise: with the gust, or gliding on as now. Returns the smallest room left under the wings, metres
  function room(s, way, rise, time, lane = null) {
    const P = !on && abs(way) > 0.3 ? XW : X; let x = s.x, z = s.z, y = s.y, a = s.a, r = s.r, vy = s.vy, m = 99, want = s.a + way, off = lane ? lane.off : 0; const V = s.v, rm = 9.81 * tan(T.bank * 0.86) / max(V, 9), roll = !lane && abs(way) > 0.3 ? 1.0 : 0.5, h = T.step;
    for (let t = h; t <= time; t += h) {
      if (lane) { want = s.a + lane.st + clamp(off * 0.07, -0.3, 0.3); off -= sin(a - s.a - lane.st) * V * h; }      // to the middle of the street, then along it
      r += (clamp((want - a) / 0.55, -rm, rm) - r) * (1 - exp(-h / roll)); a += r * h; const c = cos(a), n = sin(a); x += n * V * h; z -= c * V * h;
      if (rise) { if (t > T.lag) vy = min(T.climb, vy + T.pull * min(1, 0.45 + 0.8 * (t - T.lag)) * h); else vy += s.az * h; } else vy += (-1.4 - vy) * (1 - exp(-h / 1.2)); y += vy * h;
      const dip = min(0.75, abs(r * V / 9.81)); let g = -1e9;
      for (let k = 0; k < 5; k++) { const q = P[k], low = r * q > 0 ? abs(q) * dip * 0.9 : 0; g = max(g, top(x + c * q, z + n * q, y) + (k ? 0.75 + low : T.below)); }
      if (y - g < m) { m = y - g; if (m < -12) return m; }
    }
    return m;
  }

  const lane = { on: false, off: 0, st: 0, mid: 0, w: 0 }, S = { x: 0, y: 0, z: 0, a: 0, r: 0, v: 12, vy: 0, az: 0 }; let age = 0, n = 0, wait = 0, way = 0, power = 0, over = 0, base = 9, keep = 0, street = 0, aside = 0;
  function reset() { on = false; aside = lane.mid = lane.w = 0; age = wait = power = way = over = keep = street = 0; base = 9; KX.fill(1 << 30); Object.assign(out, { f: 0, lift: 0, u: 0, w: 0, tip: 0, lean: 0, hold: 0, keep: 0, street: 0, margin: 9, way: 0 }); }

  // walls to the left and right, from a point ahead on the way; capped at 14 m
  function sides(x, z, c, n, y) { let l = 14, r = 14; for (let q = 1; q < 14; q += 1) { if (l === 14 && top(x - c * q, z - n * q, y + 0.4) > y + 0.4) l = q; if (r === 14 && top(x + c * q, z + n * q, y + 0.4) > y + 0.4) r = q; } sides.l = l; sides.r = r; }

  function think(state, stick) {
    const p = state.com ?? state.pos, v = state.vel, vh = hypot(v.x, v.z); S.x = p.x; S.y = p.y; S.z = p.z; S.v = max(8, vh); S.vy = v.y; S.az = clamp(((state.gLoad ?? 1) - 1) * 9.81, -7, 0);      // a nose still going down goes on falling faster until the gust bites
    S.a = vh > 3 ? atan2(v.x, -v.z) : state.heading; S.r = 9.81 * tan(clamp(state.bank, -1.1, 1.1)) / S.v;
    // the street: how far off its middle, and where it leads
    { const c = cos(S.a), k = sin(S.a); let sw = 0, st = 0, off = 0, m0 = 0, m1 = 0, w0 = 0, w1 = 0;
      for (const d of [2, 7, 13, 20, 28]) { const x = S.x + k * d, z = S.z - c * d; sides(x, z, c, k, S.y); const l = sides.l, r = sides.r, W = lane.w; let o;
        if (W && l + r > W + 3 && min(l, r) < W) o = l < r ? W / 2 - l : r - W / 2;                      // a side street or a small square opens: hold the distance to the wall that goes on
        else { if (l >= 14 || r >= 14 || l + r < 6) continue; o = (r - l) / 2; lane.w = W ? W + (min(l + r, 16) - W) * 0.03 : min(l + r, 16); } sw += 1; if (d < 10) { m0 += o; w0++; } else { m1 += o; w1++; } }
      const both = sw / 5; if (w0) off = m0 / w0; if (w0 && w1) st = (m1 / w1 - off) / 16; else st = 0;
      lane.on = w0 > 0 && w1 > 0; lane.off = off; lane.st = clamp(st, -0.35, 0.35);
      const g = both * (1 - ss(0.35, 0.9, abs(stick))); street += (both - street) * 0.12; if (street < 0.1) lane.w = 0; keep = g * clamp(off * T.kOff + st * T.kSt, -T.keep, T.keep); }
    // cornices reach out over the street: whoever rises beside a wall has to come away from it first. aside: metres to the right that are wanted
    { const c = cos(S.a), k = sin(S.a), need = half + 2; let l = need, r = need; for (const d of [0, 5, 10]) { const x = S.x + k * d, z = S.z - c * d; for (let q = 1; q < need; q += 1) { if (q < l && top(x - c * q, z - k * q) > S.y - 1) l = q; if (q < r && top(x + c * q, z + k * q) > S.y - 1) r = q; } } aside = l < need && r < need ? (r - l) / 2 : r - l; }
    // the ways out
    if (S.y - top(S.x, S.z) > 75 && S.vy > -8 && !on) { let hi = -1e9; for (let d = 10; d <= S.v * T.ahead; d += 9) hi = max(hi, top(S.x + sin(S.a) * d, S.z - cos(S.a) * d)); if (S.y - hi > 40) { out.margin = 40; return; } }
    let best, bw, bm; const choose = () => { best = -1e9; bw = bm = 0; const turned = on && way !== 0;
    if (lane.on) { bm = room(S, 0, true, T.ahead, lane); best = min(bm, 3) + 0.5; bw = 0; out.lane = bm; } if (bm < 1.5) for (const w of WAYS) { const m = room(S, w, true, T.ahead), real = m - max(0, abs(w) - 0.2) * 2.2, score = min(real, 3) - abs(w) * 0.8 + (on && abs(w - way) < 0.2 ? 1 : 0) + (turned && w * way > 0 ? 0.6 : 0) + (stick * w > 0 ? 0.25 : 0); if (score > best) { best = score; bw = w; bm = real; } if (w === 0 && m > 3) break; } }; choose();
    if (bm < -4) bw = way;                          // no way out is clean: keep to the one begun, and off the wall if it comes to that
    out.margin = bm; out.way = bw; lane.mid = lane.on && bw === 0 ? clamp(lane.off * T.kOff + lane.st * T.kSt, -0.55, 0.55) : 0;      // the gust up the middle of the street was reckoned with a pilot who steers there
    if (!on) { if (bm < T.margin && S.v > 4) { on = true; age = 0; over = 0; n++; way = 0; choose(); way = bm < -4 ? 0 : bw; out.margin = bm; out.way = way; } }
    else { way = bw; }
    // gone when gliding on would be safe for a while
    if (on) { const calm = room(S, 0, false, 2.6); over = calm > 0.6 && S.vy > -1.5 ? over + 0.05 : 0; const need = clamp((2.2 - bm) / 3, 0, 1); power += (0.72 + 0.5 * need - power) * 0.35; if (over > 0.2 && age > 0.7) on = false; }
  }

  // which way a wall faces at p, from the ring of heights around it; null in the open
  const face = { x: 0, z: 0 };
  function wall(p, y, r = 3) { let x = 0, z = 0; for (let k = 0; k < 20; k++) { const a = k * PI / 10, c = cos(a), n = sin(a); for (const q of [r * 0.5, r]) if (top(p.x + c * q, p.z + n * q, y) > y) { x -= c; z -= n; } } const l = hypot(x, z); if (l < 0.6) return null; face.x = x / l; face.z = z / l; return face; }

  function update(dt, state, stick = 0) {
    clock += dt; wait -= dt; if (wait <= 0) { wait = max(0, wait + 0.05); think(state, stick); }
    const p = state.com ?? state.pos, V = state.airspeed; age += dt;
    // the swell: quick to come, slow to go, never even
    const want = on ? 1 : 0, f = out.f + (want - out.f) * (1 - exp(-dt / (on ? 0.24 : 0.75))), surge = 1 + 0.13 * sin(age * 3.1 + n) + 0.07 * sin(age * 7.3 + 2 * n);
    out.f = f < 0.004 && !on ? 0 : f;
    // air piled up under the wings close to the ground or to a roof: carries the glide, but gives way to a lowered nose
    let g = -1e9; const c = cos(S.a), k = sin(S.a); for (const d of [0, 5, 10]) g = max(g, top(p.x + k * d, p.z - c * d, p.y)); base += (p.y - g - base) * (1 - exp(-dt / 0.3));
    const pad = T.cushion * ss(T.skim + 3.2, T.skim, base) * ss(6, 10, V) * (1 - ss(0.6, 1.8, state.vel.y));
    out.lift = max(pad, out.f * T.gust * power * surge);
    const ahead = out.f * 1.2 * surge; out.u = -k * ahead; out.w = c * ahead; { const q = out.f * clamp(aside * 0.8, -2.4, 2.4); out.u += c * q; out.w += k * q; }                          // it comes up from in front, over the obstacle's edge
    out.tip = out.f * (0.55 * sin(age * 2.4 + 1.7 * n) - clamp(way, -1, 1) * 1.5 * exp(-age / 1.4));      // one wing first
    out.lean = (way ? clamp(way * 1.6, -1, 1) : lane.mid) * T.bank; out.hold += ((on ? 1 : 0) - out.hold) * (1 - exp(-dt / (on ? 0.16 : 0.5))); out.keep += (keep - out.keep) * (1 - exp(-dt / 0.15)); out.street = street; return out;
  }
  return { update, reset, out, wall, room: (w, rise = true, t = T.ahead) => room(S, w, rise, t), top, tuning: T };
}
