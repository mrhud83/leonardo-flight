// A small camera drone: soft starts and stops, a level picture on a gimbal, slower the closer it is to the machine. Keys, mouse, touch. Without input it can fly a slow circle.
import { Vector3, Euler } from 'three';
const { sin, cos, tan, min, max, abs, hypot, exp, PI, atan2, sqrt } = Math, clamp = (v, a, b) => v < a ? a : v > b ? b : v, k1 = (dt, tau) => 1 - exp(-dt / tau), wrap = (a) => atan2(sin(a), cos(a)), ease = (x) => { x = clamp(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };

export function createDrone({ engine, canvas, spot, yaw: face, heightAt, near = () => 9, push = () => {}, reach = [46, 30] }) {
  const cam = engine.camera, S = { mode: 'free', pos: new Vector3(), vel: new Vector3(), yaw: 0, pitch: 0, fov: 42, t: 0 }, keys = new Set(), aim = { yaw: 0, pitch: 0, fov: 42 }, mid = new Vector3(), goal = new Vector3(), v = new Vector3(), e = new Euler(0, 0, 0, 'YXZ'), stick = { x: 0, y: 0, up: 0 };
  const C = cos(face), N = sin(face), world = (x, y, z, o = new Vector3()) => o.set(spot.x + x * C + z * N, spot.y + y, spot.z - x * N + z * C);      // the machine's own axes: x its right wing, -z its nose
  const PLACES = { // where the drone stands, what it looks at, the angle of the lens
    wing: [[2.9, 1.72, -1.75], [1.55, 1.16, -0.15], 38], pilot: [[-1.15, 1.32, -2.05], [0.05, 1.03, -0.25], 36], ropes: [[1.15, 1.42, -1.0], [0.22, 1.08, 0.02], 34], tail: [[-1.7, 1.62, 3.3], [0.1, 0.98, 1.2], 40], city: innerWidth < innerHeight ? [[0.75, 2.05, 6.6], [0.1, 1.15, -12], 41] : [[1.5, 1.95, 4.9], [0.1, 1.28, -12], 46] };
  let seen = null;      // a point of the tour: the place, and what it follows
  const lens = (f) => innerWidth < innerHeight ? min(64, f * 1.5) : f;      // a phone held upright sees as much to the sides
  let glide = null, circle = 0, touched = false; S.onMode = () => {};
  const set = (p, a, f) => { S.pos.copy(p); v.copy(a).sub(p); S.yaw = aim.yaw = atan2(-v.x, -v.z); S.pitch = aim.pitch = atan2(v.y, hypot(v.x, v.z)); S.fov = aim.fov = f; S.vel.set(0, 0, 0); };
  const mode = (m) => { S.mode = m; S.onMode(m); };
  function go(name) { if (name === 'circle') { const q = v.copy(S.pos).sub(spot); const x = q.x * C - q.z * N, z = q.x * N + q.z * C; circle = atan2(x, z); S.r = clamp(hypot(x, z), 3.4, 9); S.h = clamp(q.y, 0.7, 4); S.k = 0; return mode('circle'); }
    const [p, a, f0] = PLACES[name], f = lens(f0); glide = { from: S.pos.clone(), to: world(...p), a0: S.pos.clone().add(new Vector3(-sin(S.yaw) * cos(S.pitch), sin(S.pitch), -cos(S.yaw) * cos(S.pitch)).multiplyScalar(4)), a1: world(...a), f0: S.fov, f1: f, t: 0 }; glide.T = clamp(1.6 + glide.from.distanceTo(glide.to) * 0.42, 2.2, 6.5); mode(name); }
  // to a point of the machine: a slow arc, then the lens holds it beside the text and the camera barely drifts
  S.visit = (s, at) => { const tall = innerWidth < innerHeight, p = at(); seen = { s, at, p: p.clone(), t: 0, tall, fov: tall ? min(50, s.fov * 1.42) : s.fov, side: 1, from: S.pos.clone(), y0: S.yaw, p0: S.pitch, f0: S.fov, off: new Vector3(s.cam[0] * C + s.cam[2] * N, s.cam[1], -s.cam[0] * N + s.cam[2] * C) }; if (s.far) seen.p.copy(p); seen.T = clamp(1.9 + S.pos.distanceTo(v.copy(p).add(seen.off)) * 0.45, 2.4, 6); glide = null; mode('visit'); };
  function free() { touched = true; if (S.mode !== 'free') { aim.yaw = S.yaw; aim.pitch = S.pitch; aim.fov = S.fov; glide = null; mode('free'); } }

  const KEY = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r', KeyE: 'u', Space: 'u', KeyQ: 'd', KeyC: 'd', ShiftLeft: 'fast', ShiftRight: 'fast' };
  addEventListener('keydown', (k) => { const a = KEY[k.code]; if (!a || k.ctrlKey || k.metaKey) return; if (k.target.closest?.('button') && k.code === 'Space') return; k.preventDefault(); keys.add(a); if (a !== 'fast') free(); }); addEventListener('keyup', (k) => keys.delete(KEY[k.code])); addEventListener('blur', () => keys.clear());
  const fingers = new Map(); let pinch = 0;
  canvas.addEventListener('pointerdown', (p) => { fingers.set(p.pointerId, [p.clientX, p.clientY]); canvas.setPointerCapture(p.pointerId); pinch = 0; });
  canvas.addEventListener('pointermove', (p) => { const a = fingers.get(p.pointerId); if (!a) return; const dx = p.clientX - a[0], dy = p.clientY - a[1]; a[0] = p.clientX; a[1] = p.clientY; if (abs(dx) + abs(dy) < 0.01) return; free();
    if (fingers.size >= 2) { const [q, r] = [...fingers.values()], d = hypot(q[0] - r[0], q[1] - r[1]); if (pinch) aim.fov = clamp(aim.fov * pinch / d, 9, 62); pinch = d; return; }
    const k = S.fov * PI / 180 / canvas.clientHeight * (p.pointerType === 'touch' ? 1.5 : 1.15); aim.yaw += dx * k; aim.pitch = clamp(aim.pitch + dy * k, -1.5, 1.35); });
  const up = (p) => { fingers.delete(p.pointerId); pinch = 0; }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (w) => { w.preventDefault(); free(); aim.fov = clamp(aim.fov * exp(w.deltaY * 0.0009), 9, 62); }, { passive: false });
  const ring = document.getElementById('stick'); if (ring) { const nob = ring.querySelector('i'); const mv = (p) => { const b = ring.getBoundingClientRect(), x = clamp((p.clientX - b.left - b.width / 2) / (b.width / 2), -1, 1), y = clamp((p.clientY - b.top - b.height / 2) / (b.height / 2), -1, 1), l = max(1, hypot(x, y)); stick.x = x / l; stick.y = y / l; nob.style.transform = `translate(${stick.x * 42}px,${stick.y * 42}px)`; free(); }, end = () => { stick.x = stick.y = 0; nob.style.transform = ''; }; ring.addEventListener('pointerdown', (p) => { ring.setPointerCapture(p.pointerId); mv(p); }); ring.addEventListener('pointermove', (p) => { if (ring.hasPointerCapture(p.pointerId)) mv(p); }); ring.addEventListener('pointerup', end); ring.addEventListener('pointercancel', end); }
  for (const b of document.querySelectorAll('#lift button')) { const s = b.dataset.k === 'up' ? 1 : -1; b.addEventListener('pointerdown', (p) => { b.setPointerCapture(p.pointerId); stick.up = s; free(); }); for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, () => { stick.up = 0; }); }

  function clear() { // never into the ground, never through cloth or wood, never too far
    const g = heightAt(S.pos.x, S.pos.z) + 0.16; if (S.pos.y < g) { S.pos.y = g; if (S.vel.y < 0) S.vel.y = 0; } push(S.pos, S.vel);
    v.copy(S.pos).sub(spot); const r = hypot(v.x, v.z), R = reach[0]; if (r > R) { S.pos.x = spot.x + v.x * R / r; S.pos.z = spot.z + v.z * R / r; } S.pos.y = min(S.pos.y, spot.y + reach[1]); }
  S.update = (dt) => {
    S.t += dt;
    if (S.mode === 'free') {
      const d = near(S.pos), top = clamp(0.35 + 0.75 * d, 0.45, 9) * (keys.has('fast') ? 2 : 1), has = (k) => keys.has(k) ? 1 : 0, x = has('r') - has('l') + stick.x, z = has('b') - has('f') + stick.y, y = has('u') - has('d') + stick.up, l = max(1, hypot(x, y, z)), c = cos(S.yaw), s = sin(S.yaw);
      goal.set(x * c + z * s, y * 0.7, -x * s + z * c).multiplyScalar(top / l); const a = k1(dt, goal.lengthSq() ? 0.42 : 0.55); S.vel.lerp(goal, a); S.pos.addScaledVector(S.vel, dt); clear();
      const q = k1(dt, 0.11); S.yaw += wrap(aim.yaw - S.yaw) * q; S.pitch += (aim.pitch - S.pitch) * q; S.fov += (aim.fov - S.fov) * k1(dt, 0.18);
    } else if (S.mode === 'circle') {
      S.k = min(1, S.k + dt / 5); circle += dt * 0.085 * ease(S.k); const r = S.r + (5.6 + 1.1 * sin(circle * 0.7 + 1) - S.r) * ease(S.k), h = S.h + (1.75 + 0.95 * sin(circle * 0.9) - S.h) * ease(S.k); world(sin(circle) * r, h, cos(circle) * r, goal); S.pos.lerp(goal, k1(dt, 0.5)); clear();
      world(0, 0.98, 0.10, mid); v.copy(mid).sub(S.pos); const q = k1(dt, 0.9); S.yaw += wrap(atan2(-v.x, -v.z) - S.yaw) * q; S.pitch += (atan2(v.y, hypot(v.x, v.z)) + 0.045 - S.pitch) * q; S.fov += (lens(42) - S.fov) * q;
    } else if (S.mode === 'visit') { const G = seen; G.t += dt; G.p.lerp(G.at(), k1(dt, 0.35)); const u = ease(G.t / G.T), a = G.t * 0.16, back = G.tall ? 1.22 : 1, r = G.off.length();
      goal.copy(G.off).multiplyScalar(back).add(G.p); const sw = 0.045 * r * sin(a) * u; goal.x += sw * G.off.z / r; goal.z -= sw * G.off.x / r; goal.y += 0.02 * r * sin(a * 0.7 + 1) * u; S.pos.lerpVectors(G.from, goal, u); v.copy(S.pos).sub(spot); const h = hypot(v.x, v.z); S.pos.y += sin(PI * u) * 1.3 * clamp(1 - (h - 1.2) / 4, 0, 1) * clamp(G.from.distanceTo(goal) / 4, 0, 1); clear();
      S.fov = G.f0 + (G.fov - G.f0) * ease(G.t / G.T * 0.9 + 0.1); v.copy(G.p).sub(S.pos); const w = ease(G.t / G.T * 1.25), half = tan(S.fov * PI / 360), ox = G.tall ? 0 : Math.atan(half * cam.aspect * 0.22), oy = G.tall ? Math.atan(half * 0.30) : 0, y1 = atan2(-v.x, -v.z) + ox * G.side, p1 = atan2(v.y, hypot(v.x, v.z)) - oy; S.yaw = G.y0 + wrap(y1 - G.y0) * w; S.pitch = G.p0 + (p1 - G.p0) * w;
    } else if (glide) {
      glide.t += dt; const u = ease(glide.t / glide.T), G = glide; S.pos.lerpVectors(G.from, G.to, u); v.copy(S.pos).sub(spot); const r = hypot(v.x, v.z), lift = sin(PI * u) * 1.5 * clamp(1 - (r - 1.5) / 4, 0, 1) * clamp(G.from.distanceTo(G.to) / 5, 0, 1); S.pos.y += lift; clear();
      mid.lerpVectors(G.a0, G.a1, ease(glide.t / glide.T * 1.15)); v.copy(mid).sub(S.pos); S.yaw = atan2(-v.x, -v.z); S.pitch = atan2(v.y, hypot(v.x, v.z)); S.fov = G.f0 + (G.f1 - G.f0) * u;
    }
    const t = S.t, w = 0.0035; cam.position.set(S.pos.x + w * sin(t * 1.1), S.pos.y + w * sin(t * 0.83 + 1), S.pos.z + w * sin(t * 0.97 + 2));
    e.set(S.pitch + 0.0008 * sin(t * 0.7), S.yaw + 0.0008 * sin(t * 0.57), 0); cam.quaternion.setFromEuler(e); cam.up.set(0, 1, 0); cam.updateMatrixWorld(true); engine.setFocal(12 / tan(S.fov * PI / 360));
  };
  S.go = go; S.free = free; S.place = world; S.put = (p, a, f = 42) => { mode('free'); set(world(...p), world(...a), f); }; set(world(...PLACES.city[0]), world(...PLACES.city[1]), lens(PLACES.city[2]));
  return S;
}
