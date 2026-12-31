// One bird: body, bill, eyes, legs, a feathered arm and hand, and every flight, tail and covert feather as its own bent blade. Built in code from data/florence/birds/species.json.
// All joints move in the vertex program: the wing is a real linkage (upper arm, forearm, hand); each feather hangs on its place along the bones and turns with them, so the wing opens, shuts and spreads as one.
// Bird space: x right, y up, z back (nose at -z), metres. A bird's pose is one row of the float texture uBird, 8 texels (see POSE).
import * as THREE from 'three';
const { PI, sin, cos, sqrt, abs, min, max, pow, tanh } = Math, clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, RAD = PI / 180;
const rnd = (n) => { const s = sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
export const POSE = { width: 8 };        // 0 place, size | 1 turn | 2 lift of arm L R, of hand L R | 3 shut L R (0 open, 1 folded), swept L R | 4 twist L R, load -1..1, slats | 5 tail: fan, pitch, yaw, roll | 6 head turn (axis * angle), feet out | 7 seed, head shift up, shoulder pitch, bank of light
const KIND = { body: 0, head: 1, vane: 2, arm: 3, tail: 4, leg: 5, bare: 6 };

class Bag {
  constructor() { this.p = []; this.n = []; this.k = []; this.f = []; this.t = []; this.c = []; this.i = []; }
  get count() { return this.p.length / 3; }
  v(p, n, k, f, t, c) { this.p.push(...p); this.n.push(...n); this.k.push(...k); this.f.push(...f); this.t.push(...t); this.c.push(...c); return this.count - 1; }
  // rows x cols of vertices made by at(i, j) -> [p, n|null, k, f, t, c]; n null = worked out from the grid
  grid(R, C, at, flip = false) {
    const o = this.count, need = []; for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) { const a = at(i, j); if (!a[1]) { need.push([i, j]); a[1] = [0, 1, 0]; } this.v(...a); }
    const P = (i, j) => { const q = (o + clamp(i, 0, R - 1) * C + clamp(j, 0, C - 1)) * 3; return [this.p[q], this.p[q + 1], this.p[q + 2]]; };
    for (const [i, j] of need) { const a = P(i - 1, j), b = P(i + 1, j), c = P(i, j - 1), d = P(i, j + 1), u = b.map((x, k) => x - a[k]), v = d.map((x, k) => x - c[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1, s = flip ? -1 : 1; for (let k = 0; k < 3; k++) this.n[(o + i * C + j) * 3 + k] = n[k] / l * s; }
    for (let i = 0; i < R - 1; i++) for (let j = 0; j < C - 1; j++) { const a = o + i * C + j, b = a + 1, c = a + C, d = c + 1; flip ? this.i.push(a, b, c, b, d, c) : this.i.push(a, c, b, b, c, d); }
  }
  finish(R) {
    const g = new THREE.InstancedBufferGeometry(), F = (a, n) => new THREE.BufferAttribute(new Float32Array(a), n); g.setAttribute('position', F(this.p, 3)); g.setAttribute('normal', F(this.n, 3)); g.setAttribute('aK', F(this.k, 4)); g.setAttribute('aF', F(this.f, 4)); g.setAttribute('aT', F(this.t, 4)); g.setAttribute('aC', F(this.c, 4));
    g.setIndex(new THREE.BufferAttribute(this.count > 65535 ? new Uint32Array(this.i) : new Uint16Array(this.i), 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), R); return g;
  }
}
const spline = (rows, t) => { let i = 0; while (i < rows.length - 2 && t > rows[i + 1][0]) i++; const a = rows[max(i - 1, 0)], b = rows[i], c = rows[i + 1], d = rows[min(i + 2, rows.length - 1)], u = clamp((t - b[0]) / (c[0] - b[0]), 0, 1), h = c[0] - b[0]; return b.map((_, k) => { if (!k) return t; const m0 = (c[k] - a[k]) / (c[0] - a[0]) * h, m1 = (d[k] - b[k]) / (d[0] - b[0]) * h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * b[k] + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * c[k] + (u3 - u2) * m1; }); };
const LOD = [{ T: 60, A: 32, u: 15, v: [-1, -.62, -.25, 0, .5, 1], s: 34, c: 9, cov: true, step: 1 }, { T: 26, A: 16, u: 7, v: [-1, -.3, 0, 1], s: 14, c: 5, cov: true, step: 1 }, { T: 10, A: 7, u: 4, v: [-1, 1], s: 6, c: 3, cov: false, step: 3 }];
export const LODS = LOD.length;

export function buildBird(S, lod) {
  const Q = LOD[lod], B = new Bag(), m = .001, W = S.wing, cg = S.cg, z = (t) => (t - cg) * m, body = S.body, T0 = body[0][0], T1 = body[body.length - 1][0], head = (t) => ss(S.head.t1, S.head.t0, t) , WHITE = [1, 1, 1, 0];
  // ---- body and head: one skin, the neck turns by weight
  { const R = Q.T, C = Q.A * 2 + 1, ts = Array.from({ length: R }, (_, i) => { const u = i / (R - 1); return mix(T0, T1, mix(u, u * u * (3 - 2 * u), .35)); }), rows = ts.map((t) => spline(body, t));
    B.grid(R, C, (i, j) => { const [t, w, hu, hd, yc] = rows[i], a = (j / (C - 1) * 2 - 1) * PI, s = sin(a), c = cos(a), e = S.square ?? .92, q = 1 + .012 * sin(t * .31 + a * 3) * ss(T0 + 20, T0 + 60, t) + (S.ruffle ?? .010) * (rnd(i * 7.3 + (j % (C - 1)) * 3.1) - .5) * 2 * ss(T0, T0 + 12, t), x = max(w, .2) * Math.sign(s) * pow(abs(s), e) * q, y = yc + (c > 0 ? hu : hd) * Math.sign(c) * pow(abs(c), e) * q; const g = head(t); return [[x * m, y * m, z(t)], null, [KIND.head, 1, g, 0], [0, 0, 0, 0], [(t - T0) / (T1 - T0) , abs(a) / PI * .25, (t - T0) / (T1 - T0), abs(a) / PI * .25], WHITE]; }, false); }
  // ---- things without feathers: aC = colour and gloss. The sheet is not read there
  const bare = (R, C, at, col, gloss, k = KIND.head, w = 1, flip = false) => B.grid(R, C, (i, j) => [at(i / (R - 1), j / (C - 1)), null, [k, 1, w, 0], [0, 0, 0, 1], [0, 0, 0, 0], [...(typeof col === 'function' ? col(i / (R - 1), j / (C - 1)) : col), gloss]], flip);
  { const b = S.bill, t0 = b.t ?? 0, base = spline(body, t0), y0 = base[4] + (b.y ?? 0), n = [12, 6, 3][lod], k = [14, 8, 5][lod];
    const half = (up) => bare(n, k, (u, v) => { const a = (v * 2 - 1) * PI * .5, L = b.len * (up ? 1 : (b.low ?? .93)), q = pow(1 - pow(u, b.point ?? 1.25), .75), w = b.w * q + .05, h = (up ? b.h * .58 : b.h * .42) * q + .04, drop = (b.hook ?? 0) * b.len * pow(u, 3.2) + (b.tilt ?? 0) * b.len * u, s = up ? 1 : -1; return [w * sin(a) * m, (y0 + s * h * cos(a) - drop * (up ? 1 : .55)) * m, z(t0 - u * L)]; }, (u) => { const c = b.col, d = b.tipcol ?? c, f = ss(.55, .9, u); return [0, 1, 2].map((i) => mix(c[i], d[i], f)); }, b.gloss ?? .45, KIND.head, 1, up);
    half(true); half(false);
    if (b.cere && lod < 2) bare(8, 12, (u, v) => { const a = v * 2 * PI, r = 1.16 - .3 * u; return [b.w * .92 * r * sin(a) * m, (y0 + b.h * .55 * r * cos(a)) * m, z(t0 + .5 - u * b.len * b.cereLen)]; }, b.cere, .5, KIND.head, 1, false);
    if (lod < 2) { const e = S.eye, row = spline(body, e.t); const f = clamp((e.y - 0) / (row[2]), -.9, .9), x = row[1] * sqrt(1 - f * f) - e.r * (e.in ?? .62), y = row[4] + e.y;
      for (const s of [1, -1]) { const nu = [12, 7][lod], nv = [20, 10][lod]; bare(nu, nv, (u, v) => { const th = u * PI * .62, a = v * 2 * PI, r = e.r; return [s * (x + r * cos(th)) * m, (y + r * sin(th) * cos(a)) * m, z(e.t + r * sin(th) * sin(a) - r * .12)]; }, (u) => (u < .36 ? [.004, .004, .004] : e.iris), .96, KIND.head, 1, s > 0); if (e.ring) bare(3, nv, (u, v) => { const a = v * 2 * PI, r = e.r * (1.02 + .22 * u); return [s * (x + e.r * (.42 - .22 * u)) * m, (y + r * cos(a)) * m, z(e.t + r * sin(a) - e.r * .12)]; }, e.ring, .3, KIND.head, 1, s > 0); } } }
  // ---- single feathers
  const nP = W.P.length, nS = W.S.length, nT = S.tail.len.length, rowY = (r) => 1 - 0, place = (i) => i < nP ? 2 + .06 + .90 * pow((i + .3) / (nP - .3), .92) : 2 - .06 - (i - nP) / (nS - 1) * 1.55;     // where along the bones (0 shoulder, 1 elbow, 2 wrist, 3 finger tip) a flight feather sits
  const lengthAt = (s) => { let a = null, b = null; for (let i = 0; i < nP + nS; i++) { const p = place(i), L = i < nP ? W.P[i] : W.S[i - nP]; if (p <= s && (!a || p > a[0])) a = [p, L]; if (p >= s && (!b || p < b[0])) b = [p, L]; } return !a ? b[1] : !b ? a[1] : a[0] === b[0] ? a[1] : mix(a[1], b[1], (s - a[0]) / (b[0] - a[0])); };
  // row: line of the sheet; f: place in the fan; L length, w breadth, all mm
  function feather({ kind, side, s, row, L, w, sharp, curve = 0, flex = 0, h0 = .4, h1 = 0, tilt = .10, lead = .34, notch = 0, from = 0, seed = 0, camber = .05, wide = 1, ao = 1, vary = .02 }) {
    const vs = Q.v, U = Q.u, y = (768 + row * 32 + 16) / 2048, len = L * (1 + vary * (rnd(seed) - .5)), bow = .012 * (rnd(seed + 3) - .5), turn = (.02 + vary * .3) * (rnd(seed + 5) - .5), gap = rnd(seed + 7) < .35 ? .35 + .5 * rnd(seed + 9) : -1, stem = lod === 0;
    B.grid(U, vs.length, (i, j) => { let u = i / (U - 1); u = 1 - pow(1 - u, 1.35); u = from + (1 - from) * u; const v = vs[j], tip = pow(max(0, 1 - pow(u, sharp)), .62), rise = min(1, .35 + u * 5), cut = notch ? 1 - notch * ss(.36, .52, u) : 1; let e = (v > 0 ? w * lead * 2 * (notch ? 1 - notch * .75 * ss(.28, .46, u) : 1) : w * (1 - lead) * 2 * cut) * .5 * wide * rise * tip;
      e *= 1 + .05 * sin(u * 23 + seed) * abs(v) * (u > .3 ? 1 : 0); if (gap > 0 && v === -1 && stem) e *= 1 - .22 * Math.exp(-(((u - gap) / .035) ** 2));
      const x = v * e - (curve + bow) * len * u * u + turn * len * u, tl = tilt * v * e, hh = mix(h0, h1, ss(0, .8, u)) + tl - camber * v * v * w * .5 + .0 * u, nn = [-(tilt - 2 * camber * v * .5), 1, 0], l = Math.hypot(...nn);
      const vv = (v * 15 + 0) / 2048; return [[x * m, hh * m, u * len * m], nn.map((q) => q / l), [kind, side, s, u], [len * m, flex, 0, 0], [u * .498 + .001, y + vv, u * .498 + .501, y + vv], [ao, ao, ao, 0]]; }, side < 0);
  }
  for (const side of [1, -1]) {
    const q = side > 0 ? 0 : 50;
    for (let i = 0; i < nP + nS; i += Q.step) { const P = i < nP, k = P ? i : i - nP, f = P ? i / (nP - 1) : 0, L = P ? W.P[k] : W.S[k], cut = P && W.notch && i >= nP - (W.fingers ?? 5) ? W.notch * (.55 + .45 * ss(nP - (W.fingers ?? 5) - 1, nP - 2, i)) : 0;
      feather({ kind: KIND.vane, side, s: place(i), row: i, L, w: P ? W.wP * mix(1.08, .92, f) : W.wS, sharp: P ? mix(W.sharpS * .6, W.sharpP, ss(0, .45, f)) : W.sharpS, curve: P ? W.curve * mix(.4, 1, f) : .03, flex: P ? W.flexP * mix(.5, 1, f) : W.flexP * .28, h0: 0, h1: 0, tilt: P ? .13 : .11, lead: P ? mix(.40, .24, f) : .42, notch: cut, seed: i * 3.7 + q, wide: Q.step > 1 ? 2.3 : 1 });
      if (Q.cov) for (const up of [1, -1]) { const c = (W.cover[up > 0 ? 0 : 1]) * (P ? .62 : 1); feather({ kind: KIND.vane, side, s: place(i), row: nP + nS + nT + (P ? 0 : 1), L: L * c, w: (P ? W.wP * .85 : W.wS * .95), sharp: 3.2, curve: P ? W.curve * .3 : .02, flex: W.flexP * .3, h0: up * W.thick * mix(.42, .10, max(0, place(i) - 1) / 2), h1: up * (up > 0 ? .95 : .7) * W.wS * .055, tilt: .10, lead: .42, seed: i * 5.1 + 7 * up + q, from: .12, camber: up * .05, vary: S.vary ?? .26 }); }
    }
    // shoulder feathers: they close the step between the back and the wing
    if (Q.cov) for (let i = 0; i < 5; i++) for (const up of [1, -1]) { const s = .02 + .085 * i, L = W.S[nS - 1] * (up > 0 ? 1.15 - .05 * i : .8); feather({ kind: KIND.vane, side, s, row: nP + nS + nT + 1, L, w: W.wS * 1.15, sharp: 3, h0: up * W.thick * (.50 - .03 * i), h1: up * W.wS * .05, tilt: .06, lead: .45, seed: 60 + i * 3.3 + 9 * up + q, from: .04, camber: up * .07, vary: .22 }); }
    // the feathered arm: a rounded front edge, thinning back over the roots of the flight feathers; above and below
    const R = Q.s, C = Q.c * 2 - 1, yAt = (s, b, up) => { const th = W.thick * mix(1.05, .16, ss(.2, 3, s)) * (1 + .7 * ss(.5, 0, s)), nose = pow(clamp(b / .34, 0, 1), .5), prof = b < .34 ? nose * (1 - .12 * nose) : .88 * pow(max(0, 1 - (b - .34) / .66), .8); return ((up ? 1 : -.62) * th * .5 * prof + (up ? .5 : -.42) * W.wS * .06 * ss(.5, 1, b)) * mix(.35, 1, ss(3.04, 2.8, s)); };
    B.grid(R, C, (i, j) => { const s = 3.02 * i / (R - 1), a = j / (C - 1) * 2 - 1, up = a >= 0, b = abs(a), L = lengthAt(clamp(s, .4, 2.95)), back = L * (up ? W.cover[0] : W.cover[1]) * (s > 2 ? .40 : .62), front = b < .34 ? 1 - b / .34 : 0, u = b < .34 ? 0 : (b - .34) / .66 * back, k = b < .34 ? 0 : (yAt(s, min(1, b + .02), up) - yAt(s, max(.34, b - .02), up)) / ((min(1, b + .02) - max(.34, b - .02)) / .66 * back), l = Math.hypot(1, k), g = up ? 1 : -1;
      const sx = s / 3 * .496 + (up ? .001 : .501), sy = .2505 + .123 * b; return [[0, yAt(s, b, up) * m, u * m], [0, g / l, -g * k / l], [KIND.arm, side, s, front], [L * m, W.flexP * .3, 0, 0], [sx, sy, sx, sy], [1, 1, 1, 0]]; }, side > 0);
    if (Q.cov) for (let i = 0; i < 3; i++) feather({ kind: KIND.vane, side, s: 2.12 + .09 * i, row: nP + nS + nT, L: W.P[0] * (.34 + .09 * i), w: W.wP * .75, sharp: 2.6, h0: W.thick * .42, h1: W.thick * .36, seed: 90 + i + q, lead: .4, from: .1 });      // the thumb feathers
    // tail: laid from the outside in, the middle pair on top
    for (let i = 0; i < nT; i++) { if (lod === 2 && i % 2 && i !== nT - 1) continue; const g = (i + .5) / nT, tl = S.tail; feather({ kind: KIND.tail, side, s: g, row: nP + nS + i, L: tl.len[i], w: tl.w * (i === nT - 1 ? .9 : 1), sharp: tl.sharp, curve: -tl.curve * g * (tl.out ?? 1), flex: .06, h0: 1.2 - i * .25, h1: .9 - i * .28, tilt: -.05, lead: i ? .36 : .5, seed: 120 + i * 2.3 + q, wide: lod === 2 ? 1.7 : 1, notch: i === nT - 1 ? tl.notch ?? 0 : 0 }); }
    if (S.legs) legs(B, S, side, bare, z, lod);
  }
  return B.finish(S.span * m * .75);
}
// legs and toes, drawn up or trailing; aF.w = 1 keeps the sheet away
function legs(B, S, side, bare, z, lod) {
  const l = S.legs, m = .001, tube = (a, b, r0, r1) => { const d = b.map((x, i) => x - a[i]), L = Math.hypot(...d) || 1, u = d.map((x) => x / L), p = abs(u[1]) < .9 ? [0, 1, 0] : [1, 0, 0], e = [u[1] * p[2] - u[2] * p[1], u[2] * p[0] - u[0] * p[2], u[0] * p[1] - u[1] * p[0]], k = Math.hypot(...e), E = e.map((x) => x / k), F = [u[1] * E[2] - u[2] * E[1], u[2] * E[0] - u[0] * E[2], u[0] * E[1] - u[1] * E[0]]; bare([7, 4, 2][lod], [9, 6, 4][lod], (s, v) => { const t = v * 2 * PI, r = mix(r0, r1, s) * (1 + .10 * sin(s * 19) * (lod ? 0 : 1)) * (s > .98 ? .55 : 1); return a.map((x, i) => (x + d[i] * s + (E[i] * cos(t) + F[i] * sin(t)) * r) * m); }, l.col, .35, KIND.leg, side); };
  const K = l.pts.map((p) => [p[0] * side, p[1], p[2] - S.cg]); for (let i = 0; i < K.length - 1; i++) tube(K[i], K[i + 1], l.r * (i ? 1 : (l.thigh ?? 1.6)), l.r * (i === K.length - 2 ? .9 : 1)); const e = K[K.length - 1], f = K[K.length - 2], d = e.map((x, i) => x - f[i]), L = Math.hypot(...d), u = d.map((x) => x / L);
  if (lod < 2) for (const [ang, len] of l.toes ?? [[-.35, 1], [0, 1.15], [.35, 1], [2.9, .5]]) { const c = l.curl ?? .35; let p = e, r = l.r * .75, a = [u[0] + sin(ang) * .9 * side, u[1] * cos(ang), u[2] * cos(ang)]; for (let k = 0; k < 3; k++) { const q = l.toe * len / 3, n = [p[0] + a[0] * q, p[1] + a[1] * q - c * q * (k + .3) * .6, p[2] + a[2] * q]; tube(p, n, r, r * .8); r *= .8; p = n; } }
}

// ---------------------------------------------------------------- shader
const PARS = /* glsl */`
attribute vec4 aK; attribute vec4 aF; attribute vec4 aT; attribute vec4 aC; attribute float aId; uniform highp sampler2D uBird;
uniform vec4 uBone; uniform vec4 uAng[4]; uniform vec4 uRootP; uniform vec4 uTail; uniform vec4 uNeck; uniform vec4 uMore;
varying vec4 vT; varying vec4 vC; varying vec4 vB;
vec3 bQ(vec4 q, vec3 v){ return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
vec3 bTurn(vec3 a, vec3 v){ float t = length(a); if (t < 1e-5) return v; vec3 k = a / t; return v * cos(t) + cross(k, v) * sin(t) + k * dot(k, v) * (1.0 - cos(t)); }
vec2 bDir(float a){ return vec2(cos(a), sin(a)); }
void birdBend(vec3 P0, inout vec3 N, out vec3 P){
  int row = int(aId + 0.5), kind = int(aK.x + 0.5); vec4 A = texelFetch(uBird, ivec2(0, row), 0), Q = texelFetch(uBird, ivec2(1, row), 0), W0 = texelFetch(uBird, ivec2(2, row), 0), W1 = texelFetch(uBird, ivec2(3, row), 0), W2 = texelFetch(uBird, ivec2(4, row), 0), TL = texelFetch(uBird, ivec2(5, row), 0), HD = texelFetch(uBird, ivec2(6, row), 0), MO = texelFetch(uBird, ivec2(7, row), 0);
  P = P0; float side = aK.y, thin = 0.0, under = 1.0;
  if (kind <= 1) { float w = aK.z; vec3 o = vec3(0.0, uNeck.x, uNeck.y); P = o + bTurn(HD.xyz * w, P - o); N = bTurn(HD.xyz * w, N); P.y += MO.y * w; }
  else if (kind == 2 || kind == 3) {
    bool R = side > 0.0; float lift = R ? W0.y : W0.x, hand = R ? W0.w : W0.z, shut = R ? W1.y : W1.x, swept = R ? W1.w : W1.z, tw = R ? W2.y : W2.x, load = W2.z;
    vec4 a = mix(uAng[0], uAng[1], shut), d = mix(uAng[2], uAng[3], shut); a.x += swept * 0.6; a.y += swept * 0.2; a.z += swept; d.z += swept * 0.9; d.y += swept * 0.25;      // bones; and the feathers' lie at body, wrist and tip
    vec2 p1 = uBone.x * bDir(a.x), p2 = p1 + uBone.y * bDir(a.y), p3 = p2 + uBone.z * bDir(a.z); float s = aK.z;
    vec2 r = s < 1.0 ? p1 * s : s < 2.0 ? mix(p1, p2, s - 1.0) : mix(p2, p3, s - 2.0); float g = s < 2.0 ? mix(d.x, d.y, s * 0.5) : mix(d.y, d.z, 1.0 - pow(max(3.0 - s, 0.0), uMore.w)); vec2 D = bDir(g), E = vec2(D.y, -D.x), q; float h = P0.y, u = P0.z, bend = 0.0;
    if (kind == 2) { float k = P0.z / aF.x; bend = aF.y * (load * 0.55 + 0.12); h += bend * k * k * aF.x; q = r + D * u + E * P0.x; vec3 n = normalize(vec3(N.x, N.y, -2.0 * bend * k)); N = vec3(E.x * n.x + D.x * n.z, n.y, E.y * n.x + D.y * n.z); thin = 1.0; }
    else { vec2 f0 = vec2(uRootP.x * -0.2, -uBone.w * 1.15), f2 = p2 + vec2(uBone.w * 0.25, -uBone.w * 0.75), F = s < 2.0 ? mix(f0, f2, s * 0.5) + vec2(0.0, uBone.w * 0.55 * sin(s * 1.5708)) : r + bDir(a.z - 1.5708) * uBone.w * mix(0.79, 0.25, s - 2.0); q = mix(r, F, aK.w) + D * u; vec3 n = N; N = normalize(vec3(D.x * n.z, n.y, D.y * n.z) + vec3(0.0)); if (aK.w > 0.0) { vec2 o = normalize(F - r); N = normalize(mix(N, vec3(o.x, 0.0, o.y), aK.w * aK.w)); } }
    float x = max(q.x, 0.0), semi = uMore.x, th = MO.z + tw * x / semi, zq = r.y, c = cos(th), sn = sin(th), dz = q.y - zq; float h2 = h * c - dz * sn, z2 = zq + dz * c + h * sn; N = vec3(N.x, N.y * c - N.z * sn, N.z * c + N.y * sn);
    float xa = p2.x * 0.55, xb = p2.x * 1.25 + 0.15 * semi, X = 0.0, Y = 0.0, ang = lift; 
    for (int i = 0; i < 4; i++) { float t = x * (float(i) + 0.5) * 0.25, b = lift + hand * smoothstep(xa, xb, t) + load * uMore.y * t * t / (semi * semi); X += cos(b); Y += sin(b); } ang = lift + hand * smoothstep(xa, xb, x) + load * uMore.y * x * x / (semi * semi); float cA = cos(ang), sA = sin(ang);
    P = vec3(X * x * 0.25 + min(q.x, 0.0) - sA * h2, Y * x * 0.25 + cA * h2, z2); N = vec3(N.x * cA - N.y * sA, N.x * sA + N.y * cA, N.z); { float f = smoothstep(0.55, 1.0, shut); P.x += uRootP.x + uRootP.w * f; P.yz += uRootP.yz + vec2(uRootP.w * 0.35 * f, 0.0); } P.x *= side; N.x *= side; under = mix(0.62, 1.0, smoothstep(0.0, 0.22, x / semi));
  } else if (kind == 4) {
    float k = P0.z / aF.x, g = 1.5708 - aK.z * TL.x, bend = aF.y * TL.y * 0.8 + 0.02; vec2 D = bDir(g), E = vec2(D.y, -D.x), q = D * P0.z + E * P0.x; float h = P0.y + bend * k * k * aF.x; vec3 n = normalize(vec3(N.x, N.y, -2.0 * bend * k)); N = vec3(E.x * n.x + D.x * n.z, n.y, E.y * n.x + D.y * n.z);
    q.x += uTail.z * aK.z; h -= abs(q.x) * abs(q.x) * uTail.w; P = vec3(q.x * side, h, q.y); N.x *= side; vec3 t = vec3(-TL.y, -TL.z, TL.w); P = bTurn(t, P) + vec3(0.0, uTail.x, uTail.y); N = bTurn(t, N); thin = 1.0;
  } else if (kind == 5) { vec3 o = vec3(P.x, uNeck.zw), t = vec3(HD.w * 1.35, 0.0, 0.0); P = o + bTurn(t, P - o); N = bTurn(t, N); }
  vT = aT; vC = vec4(aC.rgb * under, aC.w); vB = vec4(aF.w, thin, MO.x, kind == 0 || kind == 1 ? aT.x : -1.0);
  P = A.xyz + bQ(Q, P * A.w); N = bQ(Q, normalize(N));
}`;
const FPARS = /* glsl */`
varying vec4 vT; varying vec4 vC; varying vec4 vB; uniform sampler2D uFea; uniform sampler2D uFeaN; uniform vec4 uGlow[3];
vec3 birdSlope(vec3 P, vec3 N, vec2 uv, vec2 s){ vec3 a = dFdx(P), b = dFdy(P); vec2 c = dFdx(uv), d = dFdy(uv); vec3 p = cross(b, N), q = cross(N, a), T = p * c.x + q * d.x, B = p * c.y + q * d.y; float k = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-24)); return normalize(N + (T * s.x + B * s.y) * k); }`;
const SURFACE = /* glsl */`
  bool birdUp = gl_FrontFacing; vec2 bt = birdUp ? vT.xy : vT.zw; float seed = vB.z;
  if (vB.x > 0.5) { s.albedo = vC.rgb; s.rough = mix(0.75, 0.10, vC.a); s.spec = 0.04; s.coat = vC.a > 0.9 ? 1.0 : 0.0; s.coatRough = 0.06; s.trans = vec3(0.0); }
  else {
    vec3 c = texture2D(uFea, bt).rgb; vec3 t = texture2D(uFeaN, bt).xyz; float near = 1.0 / (1.0 + dot(s.P - cameraPosition, s.P - cameraPosition) * 0.6); vec2 k = (vec2(0.5) - t.xy) * (0.25 + 0.95 * near); s.N = birdSlope(s.P, s.N, bt, k); s.albedo = c * vC.rgb * (0.92 + 0.16 * fract(seed * 7.31)) * mix(vec3(1.0), vec3(1.02, 1.0, 0.97), fract(seed * 3.77));
    if (uMat.z > 0.5) {      // town doves are not all alike. seed < 0.58 blue grey with two bars, then dark checkered, from 0.86 reddish brown
      float L = nibLum(s.albedo); s.albedo *= 0.86 + 0.28 * fract(seed * 13.7);
      if (seed >= 0.86) s.albedo = (L * 0.62 + 0.006) * vec3(1.28, 0.95, 0.80);
      else if (seed >= 0.58) { float dark = L > 0.16 ? 0.85 : 0.52; if (bt.y > 0.25 && bt.y < 0.375 && bt.x < 0.5) { vec2 q = vec2(bt.x * 27.0, (bt.y - 0.25) * 36.0); q.x += 0.5 * mod(floor(q.y), 2.0); vec2 r = fract(q) - vec2(0.5, 0.6); float n = fract(sin(dot(floor(q), vec2(12.9898, 78.233))) * 437.5); dark = mix(0.42, 1.15, smoothstep(0.30, 0.16, abs(r.x) * (0.7 + 0.5 * n) + abs(r.y) * 0.8) * step(0.18, n)); } s.albedo *= dark; }
    }
    s.rough = 0.88; s.spec = 0.018; s.sheen = (vec3(nibLum(s.albedo)) * 0.16 + 0.0012) * uMat.x; s.sheenRough = 0.75; s.trans = vec3(0.0);
    if (vB.y > 0.5) { s.trans = (s.albedo * 0.60 + vec3(0.010, 0.008, 0.006)) * t.z * uMat.y; s.rough = mix(0.70, 0.80, t.z); } else s.ao *= t.z;
    if (vB.w >= 0.0 && uGlow[0].w > 0.0) { float a = smoothstep(uGlow[0].x, uGlow[0].x + uGlow[0].z, vB.w) * (1.0 - smoothstep(uGlow[0].y - uGlow[0].z, uGlow[0].y, vB.w)) * uGlow[0].w, f = dot(s.N, normalize(s.V + uKeyDir)) * 0.6 + dot(s.N, s.V) * 0.5, w = smoothstep(0.45, 0.85, f + 0.10 * sin(vB.w * 60.0)); s.sheen += mix(uGlow[1].rgb, uGlow[2].rgb, w) * a; s.sheenRough = mix(s.sheenRough, 0.55, a); s.albedo *= mix(vec3(1.0), mix(uGlow[1].rgb, uGlow[2].rgb, w) * 3.0 + 0.35, a * 0.6); }
  }`;

export function birdMaterial(engine, S, pose, textures) {
  const m = .001, W = S.wing, r = (a) => new THREE.Vector4(...a.map((x) => x * RAD), 0, 0).set(a[0] * RAD, a[1] * RAD, a[2] * RAD, 0), V = (...a) => new THREE.Vector4(...a), g = S.glow;
  const U = { uBird: { value: pose }, uBone: { value: V(W.bone[0] * m, W.bone[1] * m, W.bone[2] * m, W.lead * m) }, uAng: { value: [r(W.spread), r(W.fold), r(W.dir), r(W.dirFold)] }, uRootP: { value: V(W.at[0] * m, W.at[1] * m, (W.at[2] - S.cg) * m, (Math.max(...S.body.map((b) => b[1])) - W.at[0]) * .7 * m) }, uTail: { value: V(S.tail.y * m, (S.tail.t - S.cg) * m, (S.tail.root ?? 3) * m, S.tail.arch ?? 2) }, uNeck: { value: V(S.head.y * m, (S.head.t - S.cg) * m, S.legs ? S.legs.pts[0][1] * m : 0, S.legs ? (S.legs.pts[0][2] - S.cg) * m : 0) }, uMore: { value: V(S.span * m * .5 - W.at[0] * m, S.bow ?? .25, S.legs ? 1 : 0, W.spreadp ?? 1.3) },
    uFea: textures.c, uFeaN: textures.n, uMat: { value: V(S.sheen ?? .5, S.through ?? 1, S.morphs ? 1 : 0, 0) }, uGlow: { value: g ? [V(...g.at), V(...g.a, 0), V(...g.b, 0)] : [V(0, 0, 1, 0), V(0, 0, 0, 0), V(0, 0, 0, 0)] } };
  const mat = engine.patchMaterial(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), { vertexPars: PARS, vertexNormal: 'vec3 birdP; birdBend(position, objectNormal, birdP);', vertex: 'transformed = birdP;', fragmentPars: FPARS + '\nuniform vec4 uMat;', surface: SURFACE, uniforms: U, machine: !!engine.addMover });
  mat.userData.bird = U; return mat;
}

// one row of the pose texture. p: place, q: turn, and the joints; all angles in radians, positive lift = wing up, L and R as [left, right]
export function writePose(d, row, p, q, o) {
  let i = row * POSE.width * 4; const w = (a, b, c, e) => { d[i++] = a; d[i++] = b; d[i++] = c; d[i++] = e; };
  w(p.x, p.y, p.z, o.size); w(q.x, q.y, q.z, q.w); w(o.liftL, o.liftR, o.handL, o.handR); w(o.shutL, o.shutR, o.sweptL, o.sweptR); w(o.twistL, o.twistR, o.load, o.slat); w(o.fan, o.tailPitch, o.tailYaw, o.tailRoll); w(o.headX, o.headY, o.headZ, o.feet); w(o.seed, o.headUp, o.pitch, 0);
}
export const restPose = () => ({ size: 1, liftL: 0, liftR: 0, handL: 0, handR: 0, shutL: 0, shutR: 0, sweptL: 0, sweptR: 0, twistL: 0, twistR: 0, load: 0, slat: 0, fan: .2, tailPitch: 0, tailYaw: 0, tailRoll: 0, headX: 0, headY: 0, headZ: 0, feet: 0, seed: 0, headUp: 0, pitch: 0 });
export function poseTexture(rows) { const t = new THREE.DataTexture(new Float32Array(rows * POSE.width * 4), POSE.width, rows, THREE.RGBAFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.needsUpdate = true; return t; }
export function loadSheet(base, name, fine, aniso = 8) {
  const L = new THREE.TextureLoader(), get = (n, srgb) => { const u = { value: null }; u.ready = L.loadAsync(`${base}data/florence/birds/${fine ? 'cine/' : ''}${n}.webp`).then((t) => { t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; u.value = t; }); return u; };
  const c = get(name, true), n = get(name + '_n', false); return { c, n, ready: Promise.all([c.ready, n.ready]) };
}
