// The air on the crest and what it does to the machine: a breeze that wanders, gusts at odd moments that reach one wing before the other; springs for each wing, for the whole machine in its ropes, and the linen as real cloth.
import * as THREE from 'three';
import * as RIG from '../craft/rig.js';
import { createCloth } from '../flight/cloth.js';
import { LAYOUT as L, NV } from '../flight/take.js';
const { sin, cos, min, max, abs, exp, PI } = Math, clamp = (v, a, b) => v < a ? a : v > b ? b : v, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const noise = (t, s) => { const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f), h = (n) => { n = sin(n * 127.1 + s * 311.7) * 43758.5453; return n - Math.floor(n); }; return h(i) * (1 - u) + h(i + 1) * u; };

export const LIFT = 0.040, PIVOT = [-0.243, 0.135];      // metres the front may rise off the stone; it turns on its rear cross beam (height, place along the machine) and never leaves the rocks (the owner's wish)
export function createAir({ machine, yaw, uniforms, seed = 1505 }) {
  let q0 = seed; const rnd = () => { q0 = (q0 + 0x6D2B79F5) | 0; let t = Math.imul(q0 ^ (q0 >>> 15), 1 | q0); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const S = { t: 0, v: 3, gust: 0, y: 0, lift: 0 }, turn = yaw + 0.20, dir = [sin(turn), cos(turn)], A = uniforms.uHillAir.value, F = uniforms.uHillFront.value; A.set(dir[0], dir[1], 3, 0); let next = 2.5, slot = 0;
  const sweep = -RIG.REF_SWEEP, cloth = createCloth({ rig: RIG, sweep, tuning: { buzz: 4.5, chordSlack: 1.012, damping: 6 } }), D = new Float64Array(NV), SX = RIG.STATION_X, tip = SX[8];
  const wing = [0, 1].map(() => ({ bend: 0, bv: 0, flap: 0, fv: 0, tw: 0, tv: 0, v: 3 })), M = { y: 0, yv: 0, p: 0, pv: 0, r: 0, rv: 0, x: 0, xv: 0 }, tail = { p: 0, pv: 0, y: 0, yv: 0 };
  const pose = { wing: { R: { flapAngle: 0, sweep, stations: [] }, L: { flapAngle: 0, sweep, stations: [] } }, tail: { pitch: 0, yaw: 0 }, pilot: { lateral: 0, fore: 0, legPhase: 0.06, headYaw: 0, headPitch: 0 }, ropes: { tension: 1, L: 1, R: 1 }, load: 1, airspeed: 3, gust: 0, time: 0, cloth: cloth.out };
  for (const k of ['R', 'L']) pose.wing[k].stations = Array.from({ length: 9 }, () => ({ bend: 0, twist: 0, load: 0 }));
  // the same sum as airAt() in ground.js, at a point given in metres from the machine
  function speed(x, z, t) { const d = x * dir[0] + z * dir[1]; let v = S.base * (0.72 + 0.5 * noise(t * 0.7 + x * 0.3, 3)); for (const f of F) { const a = t - f.x - d / 9; if (a > 0) v += f.y * ss(0, f.z, a) * (1 - ss(f.z * 1.3, f.w, a)) * (0.86 + 0.28 * noise(t * 2.6 + x, 8)); } return v; }
  const spring = (o, x, v, to, w, z, h) => { o[v] += (w * w * (to - o[x]) - 2 * z * w * o[v]) * h; o[x] += o[v] * h; };
  const C = cos(yaw), N = sin(yaw);
  function step(h) {
    const t = S.t += h; S.base = 2.0 + 1.9 * noise(t * 0.11, 1) + 0.7 * noise(t * 0.43, 2); A.z = S.base; A.w = t;
    if (t > next && !S.calm) { const big = rnd(), k = F[slot++ % 4]; k.set(t + 0.3, 1.6 + 4.6 * big * big + 1.2 * rnd(), 0.5 + 0.9 * rnd(), 1.9 + 2.6 * rnd()); next = t + 1.6 + 6.5 * rnd() ** 1.6 + (big > 0.75 ? 2.5 : 0); if (rnd() < 0.25) next = t + 0.9; }
    let sum = 0; for (const s of [0, 1]) { const W = wing[s], g = s ? -1 : 1, x = g * 1.9, v = speed(x * C, -x * N, t), up = clamp((v - W.v) * 0.7, -2, 3); W.v += (v - W.v) * min(1, h * 7); const f = W.v * W.v / 64, k = f * (1 + 0.16 * up); W.lift = k; sum += k;
      spring(W, 'bend', 'bv', 0.005 + 0.165 * min(1.5, k) + 0.010 * sin(t * 8.3 + s * 2) * f, 8.2 - s * 0.35, 0.17, h); spring(W, 'flap', 'fv', -0.012 + 0.060 * min(1.5, k), 5.1 + s * 0.2, 0.24, h); spring(W, 'tw', 'tv', -0.055 * min(1.5, k) + 0.016 * sin(t * 11 + s * 1.7) * f, 13, 0.16, h); }
    const lift = sum / 2, diff = wing[0].lift - wing[1].lift, over = ss(0.24, 0.95, lift), air = ss(0.004, 0.05, M.y); S.lift = lift;
    spring(M, 'y', 'yv', -0.008 + 0.038 * over + 0.010 * sin(t * 2.3) * over, M.yv > 0 ? 3.4 : 3.0, M.yv > 0 ? 0.42 : 0.55, h); if (M.y < 0) { M.y = 0; if (M.yv < 0) M.yv *= -0.06; } if (M.y > LIFT) { M.y = LIFT; M.yv *= -0.1; }
    spring(M, 'r', 'rv', clamp(diff * 0.075, -0.032, 0.032) * (0.35 + 0.65 * air), 3.1, 0.24, h); M.p = Math.asin(min(0.5, M.y / 0.405));
    const q = S.v * S.v / 64; spring(tail, 'p', 'pv', 0.035 * q + 0.02 * sin(t * 5.3) * q, 6, 0.2, h); spring(tail, 'y', 'yv', 0.05 * (noise(t * 0.9, 6) - 0.5) * (0.5 + q), 4, 0.25, h); S.v += (speed(0, 0, t) - S.v) * min(1, h * 6);
  }
  const body = new THREE.Vector3(), e = new THREE.Euler(0, 0, 0, 'YXZ'), quat = new THREE.Quaternion();
  S.update = (dt) => {
    dt = min(dt, 0.05); const n = max(1, Math.ceil(dt * 240)); for (let i = 0; i < n; i++) step(dt / n);
    D.fill(0); D[L.quat + 3] = 1; D[L.fa + 1] = 9.81 + clamp(M.yv * 2, -3, 3); D[L.V] = 4 + S.v; D[L.tailP] = tail.p; D[L.tailY] = tail.y; D[L.tailLoad] = 0.6 * S.v * S.v * 0.45 * (0.7 + 0.6 * noise(S.t * 2.3, 11));
    for (const s of [0, 1]) { const W = wing[s], P = pose.wing[s ? 'L' : 'R'], o = L.wing + s * L.ws, l = L.slow + s * L.ss; D[o] = P.flapAngle = W.flap; for (let k = 0; k < 9; k++) { const u = SX[k] / tip, b = W.bend * u * u * (1.25 - 0.25 * u), w = W.tw * u; D[o + 4 + k] = P.stations[k].bend = b; D[o + 13 + k] = P.stations[k].twist = w;
        const local = W.v * (0.86 + 0.28 * noise(S.t * 2.1 - k * 0.55, 20 + s)), q = 0.6 * local * local, cl = 0.95 + 0.35 * sin(S.t * 1.9 + k * 0.8 + s); D[l + k] = P.stations[k].load = (q * cl + 2.0) * 0.95; D[l + 9 + k] = 0.1; D[l + 18 + k] = q * 1.5; D[l + 27 + k] = 0.10 * ss(5, 9, local); } }
    cloth.step(dt, D); const t = S.t; pose.tail.pitch = tail.p; pose.tail.yaw = tail.y; pose.time = t; pose.airspeed = 2.5 + S.v; pose.load = clamp(S.lift, 0, 1.5); pose.gust = clamp((S.v - 4) / 5, 0, 1); pose.strokePhase = t * 0.23;
    const tens = (k) => clamp(0.55 + 0.5 * k, 0, 1); pose.ropes.R = tens(wing[0].lift); pose.ropes.L = tens(wing[1].lift); pose.ropes.tension = max(pose.ropes.R, pose.ropes.L); const P = pose.pilot; P.headYaw = 0.55 * (ss(0.35, 0.65, noise(t * 0.17, 31)) - 0.5) + 0.05 * sin(t * 0.7); P.headPitch = 0.10 * (noise(t * 0.21, 33) - 0.4); P.lateral = clamp(-M.r * 5, -0.35, 0.35) + 0.04 * sin(t * 0.5); P.fore = 0.05 * sin(t * 0.37);
    machine.setPose(pose); S.gust = pose.gust; S.y = M.y; { const c = cos(M.p), s = sin(M.p), [a, b] = PIVOT; body.set(0, a - (a * c - b * s) + abs(M.r) * 0.15, b - (a * s + b * c)); } e.set(M.p, yaw, -M.r); quat.setFromEuler(e); S.body = body; S.quat = quat; return S;
  };
  S.dir = dir; S.wing = wing; S.M = M; S.cloth = cloth; S.blow = (v = 6) => { F[slot++ % 4].set(S.t, v, 0.7, 3.2); }; 
  S.warm = (sec = 4) => { step(1 / 240); S.update(0.001); cloth.settle(D); for (let t = 0; t < sec; t += 1 / 60) S.update(1 / 60); };
  return S;
}
