// On foot. One can drop out of the air to the nearest open street, walk or run through the town, and rise again.
// The eye moves like a small drone at head height: it starts and stops softly, follows steps and slopes on a spring, and hardly bobs.
import { Vector3, Quaternion, Euler } from '../../vendor/three.core.js';
import { CLASSES } from '../world/materials/ground.js';
const { sin, cos, tan, min, max, abs, hypot, exp, PI } = Math, clamp = (v, a, b) => v < a ? a : v > b ? b : v, k1 = (dt, tau) => 1 - exp(-dt / tau), ease = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };
const EYE = 1.64, BODY = 0.42, STEP = 0.55, WALK = 1.75, RUN = 4.8, FOV = 56, PAVED = new Set(['paving_flag', 'sampietrini', 'paving_brick']), OPEN = new Set([...PAVED, 'earth', 'gravel', 'sand', 'grass', 'garden', 'rock']);

export function createWalker({ engine, world: W }) {
  const cam = engine.camera, pos = new Vector3(), vel = new Vector3(), q = new Quaternion(), e = new Euler(0, 0, 0, 'YXZ'), eye = new Vector3(), v = new Vector3(), S = { on: false, glide: null, pos, vel, yaw: 0, pitch: 0, speed: 0 };
  let yawTo = 0, pitchTo = 0, y = 0, vy = 0, phase = 0, t = 0, fovNow = FOV;

  // the floor one would stand on at x, z coming from height f; null: a wall, water, or an edge too high to step off
  const floor = (x, z, f) => { const s = W.surfaceAt(x, z, f + 1); if (s > f + STEP || s < f - 2.2) return null; if (W.isWater(x, z) && s < W.waterAt(x, z) + 0.25) return null; return s; };
  const RING = Array.from({ length: 12 }, (_, i) => [cos(i * PI / 6), sin(i * PI / 6)]);
  // what stands in the way round x, z: null, or the direction out of it
  const blocked = (x, z, f) => { let n = 0, a = 0, b = 0; for (const [c, s] of RING) if (floor(x + c * BODY, z + s * BODY, f) === null) { n++; a -= c; b -= s; } if (floor(x, z, f) === null) n += 12; if (!n) return null; const l = hypot(a, b) || 1; return [a / l, b / l]; };

  // the nearest open place that can be reached from the air and is not a closed yard. Streets first, then any firm ground
  function landing(x0, z0) {
    const good = (x, z, set) => { if (!set.has(CLASSES[W.terrain.classAt(x, z)]) || W.isWater(x, z)) return false; const g = W.heightAt(x, z); if (W.surfaceAt(x, z) > g + 0.5) return false; for (const [c, s] of RING) if (W.surfaceAt(x + c * 1.5, z + s * 1.5) > W.heightAt(x + c * 1.5, z + s * 1.5) + 0.6) return false; return true; };
    const wide = (x, z) => { const seen = new Set(['0,0']), L = [[0, 0]]; while (L.length && seen.size < 420) { const [a, b] = L.shift(); for (const [c, s] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const i = a + c, j = b + s, k = i + ',' + j; if (seen.has(k)) continue; const X = x + i * 1.2, Z = z + j * 1.2, g = W.heightAt(X, Z); if (W.surfaceAt(X, Z, g + 1) > g + STEP || W.isWater(X, Z)) continue; seen.add(k); L.push([i, j]); } } return seen.size >= 420; };
    const folk = W.crowd().filter((f) => f.drawn && hypot(f.x - x0, f.z - z0) < 300), apart = (x, z) => folk.every((f) => abs(f.x - x) > 5.5 || abs(f.z - z) > 5.5 || hypot(f.x - x, f.z - z) > 5.5);
    for (const [set, far] of [[PAVED, 260], [OPEN, 1500]]) for (let r = 0; r <= far; r += r < 60 ? 2 : r < 260 ? 4 : 12) { const n = max(1, Math.round(r * 2 * PI / (r < 60 ? 3 : r < 260 ? 6 : 24))); for (let i = 0; i < n; i++) { const a = i / n * 2 * PI, x = x0 + cos(a) * r, z = z0 + sin(a) * r; if (apart(x, z) && good(x, z, set) && wide(x, z)) return [x, z]; } }
    return null;
  }
  // look along the street, as near as may be to the way one was flying
  function openYaw(x, z, yaw) { let best = yaw, most = -1; const g = W.heightAt(x, z); for (let i = 0; i < 24; i++) { const a = yaw + i * PI / 12, dx = -sin(a), dz = -cos(a); let d = 1; while (d < 60) { const X = x + dx * d, Z = z + dz * d; if (W.surfaceAt(X, Z, W.heightAt(X, Z) + 1.5) > W.heightAt(X, Z) + 0.8) break; d += 1.5; } const w = min(d, 60) * (0.72 + 0.28 * cos(a - yaw)) + (abs(g - W.heightAt(x + dx * 8, z + dz * 8)) > 3 ? -30 : 0); if (w > most) { most = w; best = a; } } return best; }

  function lens(f) { fovNow = f; engine.focusAt = null; engine.setFocal(12 / tan(f * PI / 360)); }
  let lift = 0; const ev0 = engine.exposure.ev || 0, adapt = (dt, to) => { lift += (to - lift) * k1(dt, 0.9); if (abs(to - lift) < 0.002) lift = to; engine.exposure.ev = ev0 + lift; };      // in the shade of a street the eye opens
  function pose() { const br = sin(t * 1.3) * 0.0016 + sin(t * 0.53 + 1) * 0.0018, bob = sin(phase) * (0.006 + 0.0022 * S.speed) * min(1, S.speed / 1.2); eye.set(pos.x, y + EYE + br + bob, pos.z); e.set(S.pitch + sin(t * 0.61) * 0.0012, S.yaw + sin(t * 0.47 + 2) * 0.0014, 0); q.setFromEuler(e); }

  // from the camera where it is now down to the street. Returns false when there is nowhere to stand
  function drop(x, z, yaw, fov = 52) {
    const p = landing(x, z); if (!p) return false; pos.set(p[0], W.heightAt(p[0], p[1]), p[1]); y = pos.y; vy = 0; vel.set(0, 0, 0); S.speed = 0; S.yaw = yawTo = openYaw(p[0], p[1], yaw); S.pitch = pitchTo = 0.02; S.on = true;
    const from = cam.position.clone(), h = max(0, from.y - pos.y), far = hypot(from.x - pos.x, from.z - pos.z); S.glide = { up: false, t: 0, T: clamp(2.2 + h / 60 + far / 90, 2.4, 5), from, q: cam.quaternion.clone(), fov }; if (engine.lens !== 'chase') engine.setLens('chase'); lens(fov); return true;
  }
  // and back into the air: the flight's own camera leads, this only carries the eye up to it
  function rise() { S.on = false; S.glide = { up: true, t: 0, T: 2.6, from: cam.position.clone(), q: cam.quaternion.clone(), fov: fovNow }; }
  function carry(dt, fov) {      // after the flight's camera has been set
    if (lift) adapt(dt, 0); const G = S.glide; if (!G?.up) return; G.t += dt; const u = G.t / G.T; if (u >= 1) { S.glide = null; if (engine.lens === 'chase') lens(fov); return; }
    v.copy(cam.position); cam.position.set(G.from.x + (v.x - G.from.x) * ease(0.25, 1, u), G.from.y + (v.y - G.from.y) * ease(0, 0.8, u), G.from.z + (v.z - G.from.z) * ease(0.25, 1, u)); q.copy(cam.quaternion); cam.quaternion.copy(G.q).slerp(q, ease(0.05, 1, u)); if (engine.lens === 'chase') lens(G.fov + (fov - G.fov) * ease(0, 1, u)); cam.updateMatrixWorld();
  }
  function update(dt, inp) {
    t += dt; const k = k1(dt, 0.055); adapt(dt, !S.glide || S.glide.t > S.glide.T * 0.5 ? 0.75 : 0); yawTo -= inp.turnX; pitchTo = clamp(pitchTo - inp.turnY, -1.35, 1.4); inp.turnX = inp.turnY = 0; S.yaw += (yawTo - S.yaw) * k; S.pitch += (pitchTo - S.pitch) * k;
    const G = S.glide, hold = G && !G.up, run = inp.hard || inp.flap > 0.5, sp = run ? RUN : WALK; let fx = hold ? 0 : inp.roll, fz = hold ? 0 : -inp.ahead; const l = hypot(fx, fz); if (l > 1) { fx /= l; fz /= l; }
    const c = cos(S.yaw), s = sin(S.yaw), wx = (fx * c + fz * s) * sp, wz = (-fx * s + fz * c) * sp; const a = k1(dt, l > 0.05 ? 0.26 : 0.20); vel.x += (wx - vel.x) * a; vel.z += (wz - vel.z) * a;
    const n = max(1, Math.ceil(hypot(vel.x, vel.z) * dt / 0.12)), h = dt / n;
    for (let i = 0; i < n; i++) {
      let X = pos.x + vel.x * h, Z = pos.z + vel.z * h, b = blocked(X, Z, pos.y);
      if (b) { const into = vel.x * b[0] + vel.z * b[1]; if (into < 0) { vel.x -= b[0] * into; vel.z -= b[1] * into; } X = pos.x + vel.x * h + b[0] * 0.012; Z = pos.z + vel.z * h + b[1] * 0.012; if (blocked(X, Z, pos.y)) { const out = blocked(pos.x, pos.z, pos.y); if (out) { X = pos.x + out[0] * 0.03; Z = pos.z + out[1] * 0.03; if (floor(X, Z, pos.y) === null) continue; } else { vel.multiplyScalar(0.8); continue; } } }      // slide along the wall
      const f = floor(X, Z, pos.y); if (f === null) continue; pos.set(X, f, Z);
    }
    // people are walked round, not through: whoever comes within an arm's length presses one gently aside
    if (!hold) for (const f of W.crowd()) { const dx = pos.x - f.x, dz = pos.z - f.z; if (!f.drawn || abs(dx) > 1.15 || abs(dz) > 1.15) continue; const d = hypot(dx, dz) || 0.01; if (d > 1.15) continue; const m = (1.15 - d) * k1(dt, 0.12), X = pos.x + dx / d * m, Z = pos.z + dz / d * m; if (blocked(X, Z, pos.y)) continue; pos.x = X; pos.z = Z; const into = (vel.x * dx + vel.z * dz) / d; if (into < 0) { vel.x -= dx / d * into * 0.8; vel.z -= dz / d * into * 0.8; } }
    S.speed = hypot(vel.x, vel.z); phase += S.speed * dt * 2 * PI / (1.3 + 0.16 * S.speed);
    { const w = 1 / 0.16, x0 = y - pos.y, m = vy + x0 * w, ex = exp(-w * dt); y = pos.y + (x0 + m * dt) * ex; vy = (vy - w * m * dt) * ex; }
    pose();
    if (hold) { G.t += dt; const u = G.t / G.T; if (u >= 1) S.glide = null; cam.position.set(G.from.x + (eye.x - G.from.x) * ease(0, 0.62, u), G.from.y + (eye.y - G.from.y) * ease(0.18, 1, u), G.from.z + (eye.z - G.from.z) * ease(0, 0.62, u)); cam.quaternion.copy(G.q).slerp(q, ease(0.1, 0.95, u)); lens(G.fov + (FOV - G.fov) * ease(0.2, 1, u)); }
    else { cam.position.copy(eye); cam.quaternion.copy(q); }
    cam.updateMatrixWorld();
  }
  // where to take off: clear of every roof near by
  function launch() { let top = -1e9; for (let r = 0; r <= 70; r += 7) for (const [c, s] of RING) top = max(top, W.surfaceAt(pos.x + c * r, pos.z + s * r)); return { x: pos.x, y: top + 16, z: pos.z, heading: -S.yaw, speed: 13 }; }
  return Object.assign(S, { drop, rise, carry, update, launch, landing });
}
