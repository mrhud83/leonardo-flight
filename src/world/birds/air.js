// How the birds fly. Each bird is a body in the air that carries the machine: it can only push where a wing can (lift square to its path through the air, thrust from beating, drag),
// it banks at a limited rate, and it beats in bouts or glides as its kind does. What it wants (circle a tower, meet the machine, sit down) is only a wish for acceleration.
// Everything steps on a grid of 1/60 s of the passed time and is drawn between two steps with the step's own formula, so sub-frames of 1/768 s and any frame rate see one path. Seeded; no clock, no Math.random.
const { PI, sin, cos, sqrt, abs, min, max, exp, hypot, floor, atan2, acos } = Math, TAU = PI * 2, G = 9.81, H = 1 / 60, clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
export const STEP = H;
export const hash = (a, b = 0, c = 0) => { let h = Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul(b | 0, 0x165667b1) ^ Math.imul(c | 0, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

// V cruising speed through the air m/s; top; slow: speed at which the wings just carry the bird; g: largest load; roll rad/s; ld best glide ratio; hz beat (cruise, hard work); amp half stroke rad (cruise, hard); mid: mean lift of the wing while beating;
// dihedral while gliding; on, off: seconds of beating and gliding in turn; push: largest thrust in g; droop of the hand and fold of the arm on the way up. Sources of the numbers: docs/SOURCES.md, Birds
export const FLY = {
  swift:   { V: 10.5, top: 24, slow: 5.2, g: 5.0, roll: 9, ld: 12, hz: [7.6, 8.4], amp: [.72, .95], mid: .10, dihedral: -.02, hand: -.10, on: [.6, 1.8], off: [2.2, 6.5], push: .9, droop: .28, fold: .10, level: .35, tuck: .30 },
  swallow: { V: 9.5, top: 18, slow: 4.2, g: 4.5, roll: 10, ld: 8, hz: [7.2, 9.0], amp: [.75, 1.1], mid: .12, dihedral: .02, hand: -.10, on: [.5, 1.4], off: [.25, .9], push: .9, droop: .55, fold: .38, level: .7, tuck: .42 },
  dove:    { V: 14.5, top: 22, slow: 7.5, g: 3.2, roll: 6, ld: 7, hz: [6.4, 8.8], amp: [.78, 1.25], mid: .14, dihedral: .30, hand: .0, on: [6, 16], off: [.6, 1.6], push: 1.1, droop: .65, fold: .42, level: .8, tuck: .30 },
  kestrel: { V: 9.5, top: 18, slow: 5.6, g: 3, roll: 5, ld: 9.5, hz: [5.0, 5.8], amp: [.62, .80], mid: .10, dihedral: .04, hand: -.06, on: [1.5, 4], off: [1, 3.5], push: .7, droop: .55, fold: .30, level: 1, tuck: .25 },
  buzzard: { V: 10.5, top: 20, slow: 7.2, g: 2.2, roll: 1.8, ld: 13, hz: [2.9, 3.4], amp: [.50, .72], mid: .06, dihedral: .13, hand: .03, on: [1.2, 2.6], off: [12, 40], push: .5, droop: .45, fold: .22, level: .9, tuck: .20, lazy: .5 },
  jackdaw: { V: 11.5, top: 18, slow: 6, g: 3, roll: 5.5, ld: 8, hz: [4.6, 5.8], amp: [.62, .95], mid: .08, dihedral: .05, hand: -.06, on: [2, 6], off: [.6, 2.4], push: .8, droop: .5, fold: .30, level: .8, tuck: .28 },
  gull:    { V: 10, top: 17, slow: 5.6, g: 2.6, roll: 3.6, ld: 10.5, hz: [3.3, 4.0], amp: [.55, .80], mid: .10, dihedral: .08, hand: -.20, on: [2.5, 7], off: [1.5, 8], push: .6, droop: .50, fold: .26, level: .9, tuck: .20 },
  heron:   { V: 9.8, top: 14, slow: 6.5, g: 1.8, roll: 1.4, ld: 9, hz: [2.3, 2.7], amp: [.52, .70], mid: .08, dihedral: -.02, hand: -.16, on: [14, 40], off: [1, 3], push: .5, droop: .55, fold: .24, level: 1, tuck: .1 },
};
const NAMES = ['amp', 'shut', 'fan', 'slow', 'load', 'feet', 'gust', 'roll'], len = (a) => hypot(a[0], a[1], a[2]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], norm = (a) => { const l = len(a) || 1e-9; a[0] /= l; a[1] /= l; a[2] /= l; return a; };

/** env: { windField, heightAt, surfaceAt }.  craft(t, out) fills out.p, out.v, out.f (level heading, unit) for the machine at time t */
export function createAir({ windField, heightAt, surfaceAt, craft, seed = 1505 }) {
  const W = { x: 0, y: 0, z: 0 }, birds = [], C = { p: [0, 0, 0], v: [0, 0, 0], f: [0, 0, -1], on: false }; let camera = null, posts = [];
  const wind = (p, t) => { if (!windField) { W.x = W.y = W.z = 0; return W; } windField(p[0], p[1], p[2], t, W); return W; };

  function add(kind, o = {}) {
    const F = FLY[kind], id = o.id ?? birds.length + 1, r = (k) => hash(id, k, seed), b = { kind, F, id, p: [0, 100, 0], v: [0, 0, -F.V], a: [0, 0, 0], up: [0, 1, 0], du: [0, 0, 0], w: [0, 0, 0], dw: [0, 0, 0], nw: null, phase: r(1) * TAU, hz: F.hz[0] * (.94 + .12 * r(2)), n: 1,
      x: { amp: 0, shut: 0, fan: .1, slow: 0, load: .5, feet: 0, gust: 0, roll: 0 }, r: { amp: 0, shut: 0, fan: 0, slow: 0, load: 0, feet: 0, gust: 0, roll: 0 }, beat: r(3) < .5, bout: r(4) * 2, floor: 0, e: 0, still: false, want: null, look: null, hard: 0, size: .95 + .10 * r(5), seed: r(6), age: 0, ...o };
    birds.push(b); return b;
  }
  const A = [0, 0, 0], q = [0, 0, 0], L = [0, 0, 0], d = [0, 0, 0], va = [0, 0, 0];

  // one bird, from t to t + H. b.want(b, t, A) writes the wished acceleration (m/s2, without gravity) and may return { hard: 0..1 (no lazy gliding), power: 0..1 (hang on the wings) }
  // Far birds take four grid steps in one; h: time since this bird's last step, nh: until its next
  function step(b, k, t) {
    const F = b.F, dx = b.p[0] - C.p[0], dy = b.p[1] - C.p[1], dz = b.p[2] - C.p[2], stride = b.guest || !C.on || dx * dx + dy * dy + dz * dz < 19600 ? 1 : 4; b.k ??= k - 1; if (k - b.k < stride || (stride > 1 && (k + b.id) % 4)) return; const h = (k - b.k) * H, nh = stride * H, tick = floor(k / stride), every = (n) => stride > 1 ? tick % max(1, n >> 2) === b.id % max(1, n >> 2) : (k + b.id) % n === 0; b.k = k; b.age += h; { const X = b.x, R = b.r; for (let i = 0; i < NAMES.length; i++) X[NAMES[i]] += R[NAMES[i]] * h; }
    if (b.still) { b.a.fill(0); b.v.fill(0); for (let i = 0; i < NAMES.length; i++) b.r[NAMES[i]] = 0; b.want?.(b, t, A); return; }
    for (let i = 0; i < 3; i++) { b.p[i] += b.v[i] * h + .5 * b.a[i] * h * h; b.v[i] += b.a[i] * h; b.up[i] += b.du[i] * h; b.w[i] += b.dw[i] * h; } norm(b.up); b.phase += TAU * b.hz * h;
    // the air: read ten times a second for each bird, joined by straight lines
    const wp = stride > 1 ? 20 : 6, wh = wp * H; if (!b.nw || (stride > 1 ? every(20) : (k + b.id) % 6 === 0)) { q[0] = b.p[0] + b.v[0] * wh; q[1] = b.p[1] + b.v[1] * wh; q[2] = b.p[2] + b.v[2] * wh; const w = wind(q, t + wh); b.wEnd = t + wh; if (!b.nw) { b.nw = 1; b.w[0] = w.x; b.w[1] = w.y; b.w[2] = w.z; b.dw.fill(0); } else { b.dw[0] = (w.x - b.w[0]) / wh; b.dw[1] = (w.y - b.w[1]) / wh; b.dw[2] = (w.z - b.w[2]) / wh; } b.e = windField?.gustAt ? min(1.2, windField.gustAt(q[0], q[2], t + wh, max(2, q[1] - (b.floorAt ?? 60))).e) : 0; }
    else if (t > b.wEnd + H) b.dw.fill(0);
    if (surfaceAt && (b.floorAt === undefined || every(b.p[1] > b.floorAt + 45 ? 80 : 20))) { b.floorAt = max(surfaceAt(b.p[0], b.p[2]), surfaceAt(b.p[0] + b.v[0] * .7, b.p[2] + b.v[2] * .7), surfaceAt(b.p[0] + b.v[0] * 1.6, b.p[2] + b.v[2] * 1.6)); }
    A[0] = A[1] = A[2] = 0; const o = b.want(b, t, A) || 0, power = o.power ?? 0; let hard = o.hard ?? 0;
    // calm air: a clean line. In a gust the bird is tipped and slides, and puts itself right again
    if (b.e > .02) { const s = b.id * 2.3, m = b.e * (F.V < 10.6 ? 5.5 : 4); A[0] += m * (sin(t * 5.3 + s) + .5 * sin(t * 11.1 + s * 2)); A[2] += m * (cos(t * 4.7 + s * 1.3) + .5 * sin(t * 9.7 + s)); A[1] += m * .7 * sin(t * 6.1 + s * 1.7); }
    // never slower than the wings can carry it (unless it hangs on them on purpose)
    { const s0 = hypot(b.v[0] - b.w[0], b.v[1] - b.w[1], b.v[2] - b.w[2]), lack = F.slow * 1.3 - s0; if (lack > 0 && !power) { const e = max(s0, 1); A[0] += (b.v[0] - b.w[0]) / e * lack * 5; A[2] += (b.v[2] - b.w[2]) / e * lack * 5; hard = 1; } }
    // round the great towers, not through them
    if (posts.length && !o.land) for (const q of posts) { const x = b.p[0] + b.v[0] * .9 - q.x, z = b.p[2] + b.v[2] * .9 - q.z, m = q.r + 5; if (x * x + z * z < m * m || (b.p[0] - q.x) ** 2 + (b.p[2] - q.z) ** 2 < m * m) { const y0 = q.y + q.h; if (b.p[1] < y0 + 3) { const px = b.p[0] - q.x, pz = b.p[2] - q.z, l = hypot(px, pz) || 1, s = (px * b.v[2] - pz * b.v[0]) > 0 ? 1 : -1; A[0] += px / l * 26 - pz / l * s * 6; A[2] += pz / l * 26 + px / l * s * 6; hard = max(hard, .5); } } }
    // keep off the ground, the roofs and the towers
    if (!o.land && b.floorAt !== undefined) { const c = b.p[1] + b.v[1] * .6 - b.floorAt - (o.clear ?? 5); if (c < 0) { A[1] += min(28, -c * 5) - min(0, b.v[1]) * 1.5; if (c < -8 && F.V > 0) { q[0] = b.v[2]; q[2] = -b.v[0]; const h = hypot(q[0], q[2]) || 1, s = hash(b.id, 77) < .5 ? 1 : -1; A[0] += q[0] / h * s * 14; A[2] += q[2] / h * s * 14; } hard = 1; } }
    // never through the machine, its pilot or the camera that follows it
    if (C.on) hard = max(hard, shun(b, C.p, 0, 5.2, 3.2, A), shun(b, C.p, 1, 3.4, 2.4, A)); if (camera) hard = max(hard, shun(b, camera, 0, 2.6, 2.4, A));
    // what a wing can do of it
    for (let i = 0; i < 3; i++) va[i] = b.v[i] - b.w[i]; let sp = max(len(va), .3); for (let i = 0; i < 3; i++) d[i] = va[i] / sp; A[1] += G; let ft = dot(A, d); for (let i = 0; i < 3; i++) L[i] = A[i] - ft * d[i];
    const hang = power * (1 - ss(F.slow * .8, F.V, sp)), most = min(F.g * G, G * (sp / F.slow) ** 2 + hang * 2.3 * G), l = len(L), n = min(l, most) / G; for (let i = 0; i < 3; i++) L[i] = l > 1e-6 ? L[i] / l : b.up[i];
    // roll: the lift can only point where the back points, and the back turns at a limited rate
    { const c = clamp(dot(b.up, d), -1, 1); for (let i = 0; i < 3; i++) q[i] = b.up[i] - c * d[i]; norm(q); let e = acos(clamp(dot(q, L), -1, 1)); const rate = min(F.roll * (.35 + .65 * min(1, sp / F.V)), e * 7), m = [L[0] - dot(q, L) * q[0], L[1] - dot(q, L) * q[1], L[2] - dot(q, L) * q[2]]; norm(m);
      const cx = b.up[1] * d[2] - b.up[2] * d[1], cy = b.up[2] * d[0] - b.up[0] * d[2], cz = b.up[0] * d[1] - b.up[1] * d[0]; b.rollRate = rate * (m[0] * cx + m[1] * cy + m[2] * cz);
      for (let i = 0; i < 3; i++) b.du[i] = m[i] * rate - c * d[i] * 6; for (let i = 0; i < 3; i++) L[i] = q[i] * max(.15, cos(e)) * n + (1 - max(.15, cos(e))) * 0; b.n = n; }
    // drag, thrust, and beat or glide
    const x = sp / F.V, brake = clamp(-ft / G - .08, 0, .55) * (sp > F.slow * .6 ? 1 : .3), D = G / F.ld * (.5 * x * x + .5 * n * n / max(.2, x * x)) + max(0, sp - F.top) * 3, ask = ft / G + D / G; b.bout -= nh; b.hard = hard;
    if (b.bout < 0) { b.beat = !b.beat; const e = b.beat ? F.on : F.off, m = floor(t * 7); b.bout = mix(e[0], e[1], hash(b.id, m, 5)); if (b.beat && !hard && ask < .03) { b.beat = false; b.bout *= .6; } }
    if ((hard > .3 && ask > .10) || hang > .3 || ask > (F.lazy ?? .22)) { if (!b.beat) { b.beat = true; b.bout = max(b.bout, .5); } } else if (b.beat && ask < -.12 && b.bout < 1e9) { b.beat = false; b.bout = max(b.bout, .5); }
    const T = b.beat ? clamp(ask, .02, F.push * (1 + power)) : 0, work = b.beat ? clamp(T / F.push * 1.1 + hang * .9, 0, 1) : 0; const amp = b.beat ? mix(F.amp[0] * .82, F.amp[1], work) : 0;
    b.hz += (mix(F.hz[0], F.hz[1], work) * (.96 + .08 * hash(b.id, 2)) - b.hz) * .1 * stride;
    for (let i = 0; i < 3; i++) b.a[i] = L[i] * G + (T * G - D - brake * G) * d[i] + b.dw[i] * .55; b.a[1] -= G;
    // the pose: each part eases to its aim
    const X = b.x, R = b.r, to = (s, v, tau) => { R[s] = (v - X[s]) / tau * (1 - exp(-nh / tau)) / (nh / tau); }, slow = max(ss(F.V * .75, F.slow * .55, sp), o.flare ?? 0);
    to('amp', amp, b.beat ? .09 : .13); to('slow', slow, .16); to('shut', F.tuck * ss(F.V * 1.05, F.top, sp) * (1 - slow) + (o.shut ?? 0), .15); to('fan', clamp(.10 + slow * .9 + ss(1.2, 2.6, n) * .35 + brake * 1.2 + (o.fan ?? 0), 0, 1), .12); to('load', clamp(n * .5, -.2, 1.6), .08); to('feet', o.feet ?? 0, .2); to('gust', clamp((b.dw[1]) * .05, -.25, .25), .12); to('roll', clamp(b.rollRate / F.roll, -1, 1), .07);
  }
  // push away from a point (or, along = 1, from the seat of the following camera, 6.6 m behind and 4.3 m above the machine) when nearer than r + soft and closing
  function shun(b, P, along, r, soft, A) {
    let x = b.p[0] - P[0], y = b.p[1] - P[1], z = b.p[2] - P[2]; if (along) { x += C.f[0] * 6.6; z += C.f[2] * 6.6; y -= 4.3; } const vx = b.v[0] - C.v[0], vy = b.v[1] - C.v[1], vz = b.v[2] - C.v[2]; let D = hypot(x, y, z) || 1e-6; if (D > 60) return 0; const vv = vx * vx + vy * vy + vz * vz, tc = vv > .5 ? clamp(-(x * vx + y * vy + z * vz) / vv, 0, 1.6) : 0;      // where will it be when it is nearest?
    const cx = x + vx * tc, cy = y + vy * tc, cz = z + vz * tc, c = hypot(cx, cy, cz) || 1e-6; let k = 0; if (c < r + soft * .5 && tc > 0) { const m = min(40, 2.2 * (r + soft * .5 - c) / max(.12, tc * tc)), u = c < .3 ? [vz, 0, -vx] : [cx, cy, cz], l = len(u) || 1; A[0] += u[0] / l * m; A[1] += u[1] / l * m; A[2] += u[2] / l * m; k = 1; }
    if (D < r + soft) { const m = 38 * ((r + soft - D) / soft); A[0] += x / D * m; A[1] += y / D * m; A[2] += z / D * m; k = 1; } if (D < r) { const e = (r - D) * .25; b.p[0] += x / D * e; b.p[1] += y / D * e; b.p[2] += z / D * e; } return k;
  }

  // the pose at tau seconds after the last step, for the drawing. out: { p, x right, y up, z back (unit vectors), and the joints of model.js }
  const O = { p: [0, 0, 0], X: [1, 0, 0], Y: [0, 1, 0], Z: [0, 0, 1], v: [0, 0, 0] }, u = [0, 0, 0];
  function pose(b, tau, t, o, k = 0) {
    if (b.k !== undefined) tau += (k - b.k) * H; const F = b.F, s = (k) => b.x[k] + b.r[k] * tau, S = b.still; for (let i = 0; i < 3; i++) { O.p[i] = b.p[i] + (S ? 0 : b.v[i] * tau + .5 * b.a[i] * tau * tau); O.v[i] = b.v[i] + b.a[i] * tau; u[i] = b.up[i] + b.du[i] * tau; va[i] = O.v[i] - b.w[i] - b.dw[i] * tau; }
    const amp = s('amp'), slow = s('slow'), ph = b.phase + TAU * b.hz * tau, sn = sin(ph), cs = cos(ph), load = s('load'), w = TAU * b.hz, part = min(1, amp / F.amp[0]);
    if (S) { d[0] = sin(b.yaw); d[1] = 0; d[2] = cos(b.yaw); u[0] = u[2] = 0; u[1] = 1; } else if (b.face && slow > .02) { const l = max(len(va), .3); for (let i = 0; i < 3; i++) d[i] = mix(va[i] / l, b.face[i], slow); norm(d); } else { const l = max(len(va), .3); for (let i = 0; i < 3; i++) d[i] = va[i] / l; }
    { const c = dot(u, d); for (let i = 0; i < 3; i++) u[i] -= c * d[i]; norm(u); }
    const nose = S ? (b.nose ?? .45) : .05 + .05 * load + slow * (b.stand ?? .75) + .05 * part * sn * .5, cn = cos(nose), s2 = sin(nose); for (let i = 0; i < 3; i++) { O.Z[i] = -(d[i] * cn + u[i] * s2); O.Y[i] = u[i] * cn - d[i] * s2; } O.X[0] = O.Y[1] * O.Z[2] - O.Y[2] * O.Z[1]; O.X[1] = O.Y[2] * O.Z[0] - O.Y[0] * O.Z[2]; O.X[2] = O.Y[0] * O.Z[1] - O.Y[1] * O.Z[0];
    const heave = S ? 0 : -.75 * G * part * (.5 + .5 * min(1.4, amp / F.amp[0])) / (w * w) * sn; for (let i = 0; i < 3; i++) O.p[i] += O.Y[i] * heave;      // the body rises while the wings go down
    // the wings: down with a stiff flat hand, up with the wrist bent and the hand trailing. sn > 0 = down stroke
    const g = 1 - part, up = max(0, -sn) ** 1.3, dn = max(0, sn), roll = s('roll'), gust = s('gust'), dih = F.dihedral * (1 - slow) + .06 * load, mean = (F.mid + slow * .25) * part + dih * g, shut = S ? 1 : clamp(s('shut') + (F.fold + slow * .22) * up * part, 0, 1);
    const wob = (.010 + .11 * b.e) * sin(t * 5.1 + b.id * 3) * sin(t * 2.3 + b.id) * g, lift = mean + amp * cs + gust * g; o.size = b.size; o.seed = b.seed;
    o.liftL = S ? -1.5 : lift - roll * .10 + wob; o.liftR = S ? -1.5 : lift + roll * .10 - wob; const hand = (F.hand * g - F.droop * amp * up + .12 * amp * dn); o.handL = o.handR = S ? -.12 : hand; if (!S) { o.handL -= roll * .06; o.handR += roll * .06; }
    o.shutL = clamp(shut - roll * .06 * g, 0, 1); o.shutR = clamp(shut + roll * .06 * g, 0, 1); o.sweptL = o.sweptR = S ? 0 : (.14 * cs * amp + .10 * s('shut')) - slow * .10; const tw = part * (-.34 * dn * amp / .8 + .42 * up * amp / .8) - .05 * g - slow * .1; o.twistL = tw - roll * .10; o.twistR = tw + roll * .10; o.load = S ? 0 : g * load * 1.0 + part * (.35 + 1.0 * dn - .75 * up) * (.6 + .4 * load); o.slat = up * part * .5;
    o.fan = S ? .0 : s('fan'); o.tailPitch = S ? 0 : -.10 * load + slow * .35 - .06 * part * sn; o.tailYaw = roll * .10; o.tailRoll = -roll * .5; o.feet = S ? .75 : s('feet'); o.pitch = S ? -.04 : slow * .15; if (S) o.twistL = o.twistR = 0; o.headUp = -heave / b.size;
    // the head keeps the horizon: turned back against bank and pitch, as far as the neck allows
    { const lv = F.level, bank = atan2(-O.X[1], O.Y[1]), pt = Math.asin(clamp(-O.Z[1], -1, 1)); const aim = b.look, c = clamp(bank * lv, -1.1, 1.1); let yaw = clamp((b.a[0] * O.X[0] + b.a[2] * O.X[2]) * -.018 * lv, -.35, .35); if (S || aim) { const a = t * .37 + b.id; yaw = .9 * sin(floor(a) * 7.7 + b.id) * ss(0, .12, a % 1) * (1 - ss(.88, 1, a % 1)); } o.headX = clamp(-pt * lv * (S ? .9 : 1), -.9, .7); o.headY = yaw; o.headZ = -c; }
    return O;
  }
  return { birds, add, step, pose, craft: C, setCamera(c) { camera = c; }, setWind(f) { windField = f; posts = (f?.obstacles ?? []).map((q) => ({ x: q.x, z: q.z, r: q.r, h: q.h, y: heightAt(q.x, q.z) })); }, wind, heightAt, surfaceAt, windField, clear() { birds.length = 0; }, updateCraft(t) { craft(t, C); } };
}
export { clamp, mix, ss, len, dot, norm, G, TAU };
