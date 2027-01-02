// Looking at the glider: one turns round it by dragging, comes closer with the wheel or two fingers, towards whatever lies under the pointer, and shifts the picture with the second button or two fingers.
// Never into the ground, never through cloth or wood, never high above the hill. Left alone, the view turns slowly by itself.
import { Vector3, Euler } from 'three';
const { sin, cos, tan, min, max, abs, hypot, exp, PI, atan2, asin } = Math, clamp = (v, a, b) => v < a ? a : v > b ? b : v, k1 = (dt, tau) => 1 - exp(-dt / tau), wrap = (a) => atan2(sin(a), cos(a)), ease = (x) => { x = clamp(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };

export function createDrone({ engine, canvas, spot, yaw: face, heightAt, push = () => {}, pick = () => null, ceiling = 2.5, far = 7.2 }) {
  const cam = engine.camera, S = { mode: 'turn', pos: new Vector3(), vel: new Vector3(), yaw: 0, pitch: 0, fov: 38, t: 0 }, v = new Vector3(), q = new Vector3(), e = new Euler(0, 0, 0, 'YXZ'), C = cos(face), N = sin(face), world = (x, y, z, o = new Vector3()) => o.set(spot.x + x * C + z * N, spot.y + y, spot.z - x * N + z * C);      // the machine's own axes: x its right wing, -z its nose
  const tall = () => innerWidth < innerHeight, lens = (f) => tall() ? min(60, f * 1.45) : f, MID = [0.1, 0.60, 0.0], home = () => tall() ? 5.3 : 5.5, turn0 = tall() ? 0.52 : 0.30;
  // az, el, r round the point at (the machine's axes); the first is where one wants to be, the second where the camera is
  const want = { az: turn0, el: 0.13, r: home(), at: new Vector3(...MID) }, now = { az: turn0, el: 0.13, r: home(), at: new Vector3(...MID) }; let spin = 1, idle = 0, seen = null, come = null, shift = [0, 0]; S.onMode = () => {};
  const mode = (m) => { if (S.mode !== m) { S.mode = m; S.onMode(m); } };
  const toLocal = (p, o) => { v.copy(p).sub(spot); return o.set(v.x * C - v.z * N, v.y, v.x * N + v.z * C); };
  function limits(o) { // how low and how high one may stand at this distance
    o.r = clamp(o.r, 0.55, far); o.at.x = clamp(o.at.x, -3.3, 3.3); o.at.y = clamp(o.at.y, 0.25, 1.9); o.at.z = clamp(o.at.z, -1.6, 2.1); const top = asin(clamp((ceiling - o.at.y) / o.r, -0.2, 0.92)), low = asin(clamp((0.24 - o.at.y) / o.r, -0.75, 0.9)); o.el = clamp(o.el, low, max(low, min(top, 1.05))); }
  const seat = (o, p) => world(o.at.x + sin(o.az) * cos(o.el) * o.r, o.at.y + sin(o.el) * o.r, o.at.z + cos(o.az) * cos(o.el) * o.r, p);
  // from wherever the camera is now, without a jump, back to turning round the machine (or round the point one has just read about)
  function turn(at = null) { const p = at ?? new Vector3(...MID); if (at) { toLocal(S.pos, q); q.sub(at); want.r = q.length(); want.az = atan2(q.x, q.z); want.el = asin(clamp(q.y / want.r, -1, 1)); } else { toLocal(S.pos, q); want.az = atan2(q.x - p.x, q.z - p.z); want.r = home(); want.el = 0.13; } want.at.copy(p); limits(want); Object.assign(now, { az: want.az, el: want.el, r: want.r }); now.at.copy(want.at); come = { from: S.pos.clone(), y0: S.yaw, p0: S.pitch, f0: S.fov, t: 0, T: at ? 0.9 : 3.2 }; seen = null; mode('turn'); }
  function touched() { idle = 0; spin = 0; if (S.mode === 'visit') { const s = seen; turn(s.s.far ? null : toLocal(s.p, new Vector3())); } }

  // the hand
  const fingers = new Map(); let two = null, fling = [0, 0], lastMove = 0, tap = null, lastTap = null;
  const zoom = (k, x, y) => { touched(); const r0 = want.r; want.r = clamp(want.r * k, 0.55, far); const f = 1 - want.r / r0; if (f > 0) { const h = pick(x / canvas.clientWidth * 2 - 1, 1 - y / canvas.clientHeight * 2); if (h) want.at.lerp(toLocal(h, q), min(1, f * 1.15)); } else want.at.lerp(q.set(...MID), clamp((want.r / r0 - 1) * 0.9 * want.r / far, 0, 1)); limits(want); };
  const slide = (dx, dy) => { touched(); const k = 2 * tan(S.fov * PI / 360) * want.r / canvas.clientHeight, c = cos(want.az), s = sin(want.az); want.at.x -= dx * k * c; want.at.z += dx * k * s; want.at.y += dy * k; limits(want); };
  canvas.addEventListener('contextmenu', (p) => p.preventDefault());
  canvas.addEventListener('pointerdown', (p) => { fingers.set(p.pointerId, [p.clientX, p.clientY]); canvas.setPointerCapture(p.pointerId); two = null; fling = [0, 0]; tap = fingers.size === 1 ? [p.clientX, p.clientY, performance.now()] : null; canvas.classList.add('held'); });
  canvas.addEventListener('pointermove', (p) => { const a = fingers.get(p.pointerId); if (!a) return; const dx = p.clientX - a[0], dy = p.clientY - a[1]; if (abs(dx) + abs(dy) < 0.01) return; a[0] = p.clientX; a[1] = p.clientY;
    if (fingers.size >= 2) { const [g, h] = [...fingers.values()], d = hypot(g[0] - h[0], g[1] - h[1]), x = (g[0] + h[0]) / 2, y = (g[1] + h[1]) / 2; const g2 = atan2(h[1] - g[1], h[0] - g[0]); if (two) { zoom(two[0] / d, x, y); slide(x - two[1], y - two[2]); want.az += wrap(g2 - two[3]); } two = [d, x, y, g2]; return; }      // pinch for size, two fingers together to shift, turned to turn
    if (p.buttons & 6 || p.shiftKey) return slide(dx, dy); touched(); const k = (p.pointerType === 'touch' ? 3.6 : 3.3) / min(900, canvas.clientHeight) * clamp(0.45 + want.r / 6, 0.5, 1.2); want.az -= dx * k; want.el += dy * k * 0.8; limits(want); const t = performance.now(), ms = clamp(t - lastMove, 4, 60), w = 1 - exp(-ms / 40); lastMove = t; fling[0] += (-dx * k / ms * 1000 - fling[0]) * w; fling[1] += (dy * k * 0.8 / ms * 1000 - fling[1]) * w; });
  // a second tap on the same place comes close to it; when already close, back to the whole machine
  const twice = (x, y) => { const h = pick(x / canvas.clientWidth * 2 - 1, 1 - y / canvas.clientHeight * 2); touched(); if (want.r < 1.5 || !h) { want.at.set(...MID); want.r = home(); want.el = max(want.el, 0.13); } else { want.at.copy(toLocal(h, q)); want.r = max(0.9, want.r * 0.32); } limits(want); };
  const up = (p) => { const t = performance.now(); if (fingers.size > 1 || t - lastMove > 70) fling = [0, 0]; if (p.type === 'pointerup' && tap && fingers.size === 1 && hypot(p.clientX - tap[0], p.clientY - tap[1]) < 8 && t - tap[2] < 260) { if (lastTap && t - lastTap[2] < 340 && hypot(p.clientX - lastTap[0], p.clientY - lastTap[1]) < 30) { twice(p.clientX, p.clientY); lastTap = null; } else lastTap = [p.clientX, p.clientY, t]; } fingers.delete(p.pointerId); two = null; if (!fingers.size) canvas.classList.remove('held'); }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (w) => { w.preventDefault(); zoom(exp(clamp(w.deltaY * (w.deltaMode ? 18 : 1), -240, 240) * 0.0013), w.clientX, w.clientY); }, { passive: false });
  canvas.addEventListener('keydown', (k) => { const d = { ArrowLeft: [-0.22, 0], ArrowRight: [0.22, 0], ArrowUp: [0, 0.10], ArrowDown: [0, -0.10] }[k.code]; if (d) { k.preventDefault(); touched(); want.az += d[0]; want.el += d[1]; limits(want); } if (k.key === '+' || k.key === '-') zoom(k.key === '+' ? 0.85 : 1.18, canvas.clientWidth / 2, canvas.clientHeight / 2); });

  function clear() { const g = heightAt(S.pos.x, S.pos.z) + 0.16; if (S.pos.y < g) S.pos.y = g; push(S.pos, S.vel); S.pos.y = min(S.pos.y, spot.y + ceiling + 0.1); S.vel.set(0, 0, 0); }
  const look = (p) => { v.copy(p).sub(S.pos); return [atan2(-v.x, -v.z), atan2(v.y, hypot(v.x, v.z))]; };
  // to a point of the machine: a slow arc, then the lens holds it beside the text and the camera barely drifts
  S.visit = (s, at) => { const up = tall(), p = at(); seen = { s, at, p: p.clone(), t: 0, up, fov: up ? min(50, s.fov * 1.42) : s.fov, from: S.pos.clone(), y0: S.yaw, p0: S.pitch, f0: S.fov, off: new Vector3(s.cam[0] * C + s.cam[2] * N, s.cam[1], -s.cam[0] * N + s.cam[2] * C) }; seen.T = clamp(1.9 + S.pos.distanceTo(v.copy(p).add(seen.off)) * 0.40, 2.4, 5); come = null; mode('visit'); };
  const over = (G, goal, u) => { S.pos.lerpVectors(G.from, goal, u); v.copy(S.pos).sub(spot); S.pos.y += sin(PI * u) * 1.1 * clamp(1 - (hypot(v.x, v.z) - 1.2) / 4, 0, 1) * clamp(G.from.distanceTo(goal) / 4, 0, 1); };
  const goal = new Vector3(), aim = new Vector3();
  S.update = (dt) => {
    S.t += dt;
    if (S.mode === 'turn') {
      idle += dt; if (idle > 14 && !fingers.size) spin = min(1, spin + dt / 6); want.az += dt * 0.055 * ease(spin); if (!fingers.size && abs(fling[0]) + abs(fling[1]) > 0.004) { want.az += fling[0] * dt; want.el += fling[1] * dt; const d = exp(-dt / 0.30); fling[0] *= d; fling[1] *= d; limits(want); } const a = k1(dt, 0.13); now.az += (want.az - now.az) * a; now.el += (want.el - now.el) * a; now.r *= exp(Math.log(want.r / now.r) * a); now.at.lerp(want.at, a);
      seat(now, goal); world(now.at.x, now.at.y, now.at.z, aim); const f = lens(now.r < 2 ? 33 + 2.5 * now.r : 38);
      if (come) { come.t += dt; const u = ease(come.t / come.T); over(come, goal, u); clear(); const [y, p] = look(aim), w = ease(come.t / come.T * 1.1); S.yaw = come.y0 + wrap(y - come.y0) * w; S.pitch = come.p0 + (p - come.p0) * w; S.fov = come.f0 + (f - come.f0) * u; if (u >= 1) come = null; }
      else { S.pos.copy(goal); clear(); [S.yaw, S.pitch] = look(aim); S.fov += (f - S.fov) * k1(dt, 0.3); }
      if (tall()) S.pitch -= 0.0;
    } else if (S.mode === 'visit') { const G = seen; G.t += dt; G.p.lerp(G.at(), k1(dt, 0.35)); const u = ease(G.t / G.T), a = G.t * 0.16, r = G.off.length(), sw = 0.045 * r * sin(a) * u;
      goal.copy(G.off).multiplyScalar(G.up ? 1.22 : 1).add(G.p); goal.x += sw * G.off.z / r; goal.z -= sw * G.off.x / r; goal.y += 0.02 * r * sin(a * 0.7 + 1) * u; over(G, goal, u); clear();
      S.fov = G.f0 + (G.fov - G.f0) * ease(G.t / G.T * 0.9 + 0.1); const [y, p] = look(G.p), w = ease(G.t / G.T * 1.25), half = tan(S.fov * PI / 360), ox = G.up ? 0 : Math.atan(half * cam.aspect * 0.22), oy = G.up ? Math.atan(half * 0.30) : 0; S.yaw = G.y0 + wrap(y + ox - G.y0) * w; S.pitch = G.p0 + (p - oy - G.p0) * w; }
    const t = S.t, w = 0.0025; cam.position.set(S.pos.x + w * sin(t * 1.1), S.pos.y + w * sin(t * 0.83 + 1), S.pos.z + w * sin(t * 0.97 + 2));
    e.set(S.pitch + 0.0006 * sin(t * 0.7), S.yaw + 0.0006 * sin(t * 0.57), 0); cam.quaternion.setFromEuler(e); cam.up.set(0, 1, 0); cam.updateMatrixWorld(true); engine.setFocal(12 / tan(S.fov * PI / 360));
  };
  const set = (p, a, f) => { S.pos.copy(p); [S.yaw, S.pitch] = look(a); S.fov = f; };
  S.home = () => { spin = 0.2; turn(); }; S.place = world; S.put = (p, a, f = 42) => { S.mode = 'still'; set(world(...p), world(...a), f); }; S.want = want; S.reading = () => seen; limits(want); seat(now, goal); set(goal, world(...MID), lens(38));
  return S;
}
