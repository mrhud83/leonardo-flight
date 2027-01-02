// Two cameras. gopro: an action camera worn at the wooden pilot's eyes. It sees his own arms on the bar, turns all the way round with the look,
// leans with his weight, shakes with the wood and levels its horizon only part way. His head is not drawn meanwhile. It focuses on what the look rests on:
// the far city with the machine soft, or his hands, the bar, the wood or a wing with the city soft.
// chase: straight behind and overhead, on a spring, sharing some of the bank, keeping clear of ground and walls.
// Deterministic: motion comes only from flight.state and dt. Works from a live flight or a replayed take.
import { RIG } from '../craft/rig.js';
import { Vector3, Quaternion, Matrix4, Euler } from '../../vendor/three.core.js';
const { sin, cos, tan, atan, min, max, exp, abs, PI } = Math, clamp = (v, a, b) => v < a ? a : v > b ? b : v, k1 = (dt, tau) => 1 - exp(-dt / tau), ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

export function createCameras({ engine = null, camera = null, machine = null, flight = null, heightAt = null, surfaceAt = null, hit = null, view = 'chase' } = {}) {
  heightAt = surfaceAt || heightAt || flight.heightAt; hit = hit || flight.hit;
  const cam = camera || engine?.camera, S = flight.state, up = new Vector3(0, 1, 0);
  const cfg = { gopro: { neck: [0, 0.07, -0.535], reach: 0.02, nod: 0.20, down: 0.16, fov: 84, aperture: 0.004, rack: 0.13, level: 0.12, yaw: 2.4, pitchUp: 1.35, pitchDown: 1.15, shake: 1, weight: 1 }, chase: { back: 6.6, up: 4.3, ahead: 3.5, bank: 0.28, lag: 0.13, lagUp: 0.45, turn: 0.14, clear: 2.5, fov: 48 }, blend: 0.9 };
  const g = { pos: new Vector3(), q: new Quaternion(), fov: 84, roll: 0, t: 0, lat: 0, fore: 0, near: -1, foc: 0, sag: 0, nod: 0, puff: 0, dt: 1 / 60 }, c = { pos: new Vector3(), vel: new Vector3(), q: new Quaternion(), dir: new Vector3(0, 0, -1), look: new Vector3(), roll: 0, dist: 1, climb: 0, low: 0, init: false, fov: 48 };
  let mode = view === 'gopro' ? 'gopro' : 'chase', mix = 1, from = null; const a = new Vector3(), b = new Vector3(), d = new Vector3(), m = new Matrix4(), e = new Euler(0, 0, 0, 'YXZ'), q1 = new Quaternion(), q2 = new Quaternion();

  // a tone faster than half the picture rate would strobe: it fades out as it gets there (24 fps shows up to 12 Hz; the small steps of a blurred film frame show it all)
  const shown = f => clamp(2 - 2 * f * g.dt / PI, 0, 1);
  // a knock against wood or stone: the neck gives and swings back, about five times a second, gone within one
  const kn = { x: 0, v: 0, s: 1, last: 0 };
  function knock(dt) { const b = S.bump || 0; if (b > 0.3 && b > kn.last + 0.2) { kn.v += min(b, 9) * 0.32; kn.s = S.bumpSide || 1; } kn.last = max(b, kn.last - dt * 12); for (let i = 0, h = dt / 8; i < 8 && dt > 0; i++) { kn.v += (-kn.x * 900 - kn.v * 13) * h; kn.x += kn.v * h; } }
  function gopro(dt, look) {
    const G = cfg.gopro, P = S.pilot, V = S.airspeed; g.t += dt; if (dt > 0) g.dt = dt; const t = g.t;
    // vibration: rigging hum with speed, wood creak with the load changing, a thump at the end of each stroke, buffet when stalled
    const hum = 0.0007 * clamp((V - 8) / 18, 0, 1.5), cr = 0.0045 * S.creak, bu = 0.006 * S.stall, A = G.shake, n = (f, p) => sin(f * t + p) * 0.6 * shown(f) + sin(f * 1.73 * t + p * 2.1) * 0.4 * shown(f * 1.73);
    const vx = (hum * n(143, 0) + cr * n(37, 1) + bu * n(52, 2)) * A, vy = (hum * n(167, 3) + cr * n(41, 4) + bu * n(47, 5)) * A;
    // the mount follows the frame; the picture keeps a little of the true horizon, and that share lags, which gives the wobble
    g.roll += (S.bank * G.level - g.roll) * k1(dt, 0.35);
    // the head has weight: it sinks when the wings pull and floats when they let go, a little late; it breathes; the gaze is never quite still; gusts push it
    const pull = clamp(S.gLoad - 1, -0.7, 0.9) * G.weight; g.sag += (pull - g.sag) * k1(dt, 0.16); g.nod += (g.sag - g.nod) * k1(dt, 0.12); g.puff += ((S.gust || 0) - g.puff) * k1(dt, 0.25);
    const br = sin(t * 1.62) + 0.3 * sin(t * 0.61 + 1), gx = 0.0055 * sin(t * 0.83 + 0.4) * sin(t * 0.31) + 0.0035 * sin(t * 1.37 + 2), gy = 0.0045 * sin(t * 0.67 + 1.9) + 0.003 * sin(t * 1.13), px = 0.007 * g.puff * (sin(t * 9.1) + 0.6 * sin(t * 14.3 + 1)), py = 0.006 * g.puff * (sin(t * 7.7 + 2) + 0.6 * sin(t * 12.1));
    const ly = clamp(look?.yaw || 0, -G.yaw, G.yaw), lp = clamp(look?.pitch || 0, -G.pitchDown, G.pitchUp);
    // the eyes ride on the neck: turning the head swings them round it, shifting the weight carries them along
    g.lat += ((P?.lateral || 0) - g.lat) * k1(dt, 0.08); g.fore += ((P?.fore || 0) - g.fore) * k1(dt, 0.08);
    a.set(G.neck[0] + clamp(g.lat * 0.092, -0.062, 0.062) - sin(ly) * G.reach + vx * 0.6, G.neck[1] + vy * 0.8 - g.nod * 0.055 + br * 0.0016 - kn.x * 0.5, G.neck[2] - g.fore * 0.09 - cos(ly) * G.reach + G.nod * ss(0.25, 1.1, -lp) * cos(ly) ** 2); g.pos.copy(a).applyQuaternion(S.quat).add(S.pos);
    e.set(-kn.x * 0.8 - G.down * cos(ly) ** 2 + lp + vy * 1.6 - g.nod * 0.055 + br * 0.0011 + gy + py, ly + vx * 1.6 + gx + px, g.roll + vx * 1.2 + px * 0.5 + kn.s * kn.x * 1.1); g.q.copy(S.quat).multiply(q1.setFromEuler(e)); g.fov = G.fov;
    // focus, in dioptres as an eye does it: two easings in a row, so it starts and lands softly
    const want = 1 / rests(a, d.set(0, 0, -1).applyQuaternion(q1)), k = k1(dt, G.rack); if (g.near < 0) g.near = g.foc = want; g.near += (want - g.near) * k; g.foc += (g.near - g.foc) * k;
  }

  // What the look rests on, in metres. Body parts are rods [a, b, radius, pull]: pull is how far off centre (radians) one still draws the eye; thin wood only when looked at, and his own arms and hands win over what stands in front of them.
  const Jt = RIG.PILOT.joints, Fr = RIG.FRAME, rods = [];
  for (const s of [1, -1]) { const p = q => [q[0] * s, q[1], q[2]]; rods.push([p(Jt.shoulder), p(Jt.elbow), 0.05, 0.2, 1], [p(Jt.elbow), p(Jt.wrist), 0.045, 0.3, 1], [p(Jt.wrist), p(Fr.grips.R), 0.055, 0.4, 1], [p(Jt.hip), p(Jt.knee), 0.07, 0.1], [p(Jt.knee), p(Jt.ankle), 0.05, 0.1],
    [p(Fr.uprights.top), p(Fr.uprights.bottom), 0.02, 0.05], [[0.18 * s, 0.10, Fr.hoop.z], [0.18 * s, Fr.hoop.footY, Fr.hoop.z], 0.015, 0.05], [p(Fr.crossbar.halfLength ? [Fr.crossbar.halfLength, Fr.crossbar.y, Fr.crossbar.z] : Fr.grips.R), [0, Fr.crossbar.y, Fr.crossbar.z], 0.03, 0.1]); }
  rods.push([Jt.chest, Jt.pelvis, 0.15, 0.1], [[0, Fr.centreStirrup.y, Fr.centreStirrup.z[0]], [0, Fr.centreStirrup.y, Fr.centreStirrup.z[1]], 0.07, 0.06], [[-0.9, 0.205, -0.40], [0.9, 0.205, -0.40], 0.05, 0.05]);
  function rests(o, r) {
    let best = 1 / 400, own = 0, ownD = 0;
    for (const [A, B, R, pull, arm] of rods) {                                       // nearest approach of the look to each rod
      let gap = 9, dist = 1; for (let i = 0; i <= 6; i++) { const u = i / 6, x = A[0] + (B[0] - A[0]) * u - o.x, y = A[1] + (B[1] - A[1]) * u - o.y, z = A[2] + (B[2] - A[2]) * u - o.z, l = Math.hypot(x, y, z), an = Math.acos(clamp((x * r.x + y * r.y + z * r.z) / l, -1, 1)) - atan(R / l); if (an < gap) { gap = an; dist = l; } }
      const w = ss(pull, pull * 0.4, gap), D = 1 / max(0.12, dist - R); if (!arm) best = max(best, w * D); else if (w > own) { own = w; ownD = D; }
    }
    // the wings and the tail as flat sheets, the wings standing at their present angle
    for (const s of [1, -1]) { const W = s > 0 ? S.wing?.R : S.wing?.L, f = W?.flapAngle || 0, nx = -sin(f) * s, ny = cos(f), k = (0.23 - o.y) * ny / (r.x * nx + r.y * ny || 1e-6); if (k > 0.2) { const x = (o.x + r.x * k) * s, z = o.z + r.z * k; if (x > 0.6 && x < 4.6 && z > -0.75 && z < 1.0) best = max(best, 1 / k); } }
    if (r.z > 0.1) { const k = (0.05 - o.y) / (r.y || 1e-6); if (k > 0.2 && abs(o.x + r.x * k) < 0.9 && o.z + r.z * k > 0.6 && o.z + r.z * k < 2.6) best = max(best, 1 / k); }
    { const B = Fr.board, k = (B.topY - o.y) / (r.y || 1e-6), z = o.z + r.z * k; if (k > 0 && abs(o.x + r.x * k) < B.halfWidth + 0.02 && z > B.frontZ - 0.02 && z < B.backZ) best = max(best, 1 / max(0.12, k)); }
    return 1 / (best + (ownD - best) * own);
  }

  const q3 = new Vector3();
  const free = p => !(heightAt && p.y < heightAt(p.x, p.z) + cfg.chase.clear * (1 - 0.55 * c.low)) && !(hit && hit(p, 1.2));
  function chase(dt, look) {
    const C = cfg.chase, V = max(4, S.airspeed); d.copy(S.vel); if (d.lengthSq() < 4) d.set(0, 0, -1).applyQuaternion(S.quat); d.y *= 0.65; d.normalize();
    // blend path direction with where the nose points, so slips and flaps do not swing the picture
    a.set(0, 0, -1).applyQuaternion(S.quat); a.y *= 0.5; d.lerp(a, 0.6).normalize();
    if (!c.init) c.dir.copy(d); c.dir.lerp(d, k1(dt, C.turn)).normalize();
    const ly = look?.yaw || 0, lp = look?.pitch || 0; e.set(0, Math.atan2(-c.dir.x, -c.dir.z) + ly, 0); const pitch = Math.asin(clamp(c.dir.y, -1, 1)) * 0.7 + clamp(-lp, -0.9, 0.9) * -1;
    // down between houses the follower comes down too: lower, a little further back, and looks along the street instead of at the paving
    { const h = heightAt ? S.pos.y - heightAt(S.pos.x, S.pos.z) : 99; c.low += (ss(16, 6, h) - c.low) * k1(dt, 0.8); } const lo = c.low, clear = C.clear * (1 - 0.55 * lo);
    const back = C.back * (1 + 0.012 * (V - 12)) * (1 + 0.12 * lo) * c.dist, cp = cos(pitch), sp = sin(pitch); b.set(sin(e.y) * cp, -sp, cos(e.y) * cp).multiplyScalar(back); b.y += C.up * (1 - 0.62 * lo) * c.dist * (1 + 0.5 * abs(ly) / PI * 0);
    q3.set(0.16 * sin(g.t * 0.47) + 0.07 * sin(g.t * 1.21 + 1), 0.11 * sin(g.t * 0.38 + 2) + 0.05 * sin(g.t * 0.97), 0.12 * sin(g.t * 0.29 + 4)).multiplyScalar(c.dist); b.add(q3);      // the follower floats in the same air
    a.copy(S.pos).add(b);                                                    // wanted place
    // move closer when something is in the way, ease out again afterwards
    let ok = 1; for (let i = 6; i >= 1; i--) { q3.copy(S.pos).lerp(a, i / 6); q3.y += (1 - i / 6) * 0.4; if (!free(q3)) ok = min(ok, max(0.45, (i - 1) / 6)); } const want = clamp(ok < 1 ? c.dist * ok : 1, 0.45, 1); c.dist += (want - c.dist) * k1(dt, want < c.dist ? 0.12 : 1.4);
    if (heightAt) { const gh = heightAt(a.x, a.z) + clear; if (a.y < gh) a.y = gh; }
    if (!c.init) { c.pos.copy(a); c.vel.copy(S.vel); c.climb = S.vel.y; c.init = true; }
    // critically damped spring in the machine's moving frame, solved exactly so any time step gives the same path
    // sideways and along it is carried with the machine; up and down it is carried with the smoothed climb and follows slowly, so the machine is seen to rise and sink with each beat
    c.climb += (S.vel.y - c.climb) * k1(dt, 1.2); q3.set(S.vel.x, c.climb, S.vel.z);
    for (const ax of ['x', 'y', 'z']) { const w = 1 / (ax === 'y' ? C.lagUp : C.lag), x0 = c.pos[ax] + q3[ax] * dt - a[ax], n = c.vel[ax] - q3[ax] + x0 * w, ex = exp(-w * dt); c.pos[ax] = a[ax] + (x0 + n * dt) * ex; c.vel[ax] = q3[ax] + (n - w * (x0 + n * dt)) * ex; }      // x(t) = (x0 + n t) e^-wt
    if (heightAt) { const gh = heightAt(c.pos.x, c.pos.z) + clear * 0.7; if (c.pos.y < gh) { c.pos.y = gh; if (c.vel.y < 0) c.vel.y = 0; } }
    // aim: near the machine, a little ahead of it into the turn
    const lead = C.ahead * clamp(1 - abs(ly) / 1.2, 0, 1); b.copy(S.pos).addScaledVector(d, lead * 0.55); b.y += 0.35 + 1.1 * lo; a.set(cos(S.heading), 0, sin(S.heading)); b.addScaledVector(a, sin(S.bank) * 0.7 * clamp(1 - abs(ly), 0, 1)); b.sub(S.pos); if (c.look.lengthSq() === 0) c.look.copy(b); c.look.lerp(b, k1(dt, 0.3)); a.copy(S.pos).add(c.look);
    m.lookAt(c.pos, a, up); c.q.setFromRotationMatrix(m); c.roll += (-S.bank * C.bank * clamp(1 - abs(ly) / 1.5, 0, 1) - c.roll) * k1(dt, 0.4); c.q.multiply(q1.setFromAxisAngle(q3.set(0, 0, 1), c.roll + kn.s * kn.x * 0.12)); c.fov = C.fov + clamp((V - 13) * 0.35, 0, 6);
  }

  // look: { yaw, pitch } in radians (left and up positive), or an input object with .look, or with lookX, lookY (right and down positive). dt may be 0 (re-pose without moving on)
  const was = new Vector3(), reset = () => { c.init = false; c.dist = 1; c.roll = 0; c.look.set(0, 0, 0); g.roll = 0; g.near = -1; mix = 1; };
  const lk = { yaw: 0, pitch: 0 };
  function update(dt, look) {
    if (look?.look && typeof look.look === 'object') look = look.look; else if (look && look.lookX !== undefined) { lk.yaw = -look.lookX; lk.pitch = -(look.lookY || 0); look = lk; }
    if (c.init && was.distanceTo(S.pos) > 30 + 2 * dt * S.airspeed) { reset(); engine?.resetHistory?.(); } was.copy(S.pos);
    knock(dt); gopro(dt, mode === 'gopro' ? look : null); chase(dt, mode === 'chase' ? look : null); if (!cam) return; const v = mode === 'gopro' ? g : c;
    if (mix < 1) { mix = min(1, mix + dt / cfg.blend); const s = mix * mix * (3 - 2 * mix); cam.position.copy(from.rel).add(S.pos).lerp(v.pos, s); cam.quaternion.copy(from.q).slerp(v.q, s); setFov(from.fov + (v.fov - from.fov) * s, s < 0.5 ? from.lens : mode); } else { cam.position.copy(v.pos); cam.quaternion.copy(v.q); setFov(v.fov, mode); }
    if (engine) engine.focusAt = v === g ? { m: 1 / g.foc, aperture: cfg.gopro.aperture } : null; machine?.setHead?.(cam.position.distanceToSquared(g.pos) > 0.36);      // follows the camera itself, so it is right during the glide between the views too
    cam.updateMatrixWorld?.();
  }
  // Lens. f is the height of the picture in degrees on a wide screen; upright phones see half as much again (the engine does the same).
  // The engine owns camera.fov, so the angle goes in as a focal length, as the half angle of its wide lens, or as film settings while a film is set.
  let lensF = -1, lensT = '', lensFilm = false, asked = 0;
  function setFov(f, type = 'chase') {
    asked = f; const t = tan(f * PI / 360);
    if (!engine?.setLens) { if (!cam.isPerspectiveCamera) return; const asp = cam.aspect || 1.6, w = asp < 1 ? 2 * atan(t * min(1.5, 1 / asp)) * 180 / PI : f; if (abs(cam.fov - w) > 1e-3) { cam.fov = w; cam.updateProjectionMatrix(); } return; }
    const film = engine.film, filming = !!film; if (type === lensT && engine.lens === type && filming === lensFilm && abs(f - lensF) < 0.01) return;
    if (type === 'gopro') engine.goproHalf = 2 * atan(tan(f * PI / 720) * 16 / 9) * 180 / PI;                        // same picture height on a 16:9 screen
    if (filming) { const asp = cam.aspect; engine.setFilm({ focalMm: (film.sensorMm ?? 36) / 2 / (t * (asp >= 1 ? asp : 1.5)), lens: type === 'gopro' ? 'gopro' : film.lens === 'gopro' ? 'spherical' : film.lens }); }
    if (type !== lensT || engine.lens !== type) engine.setLens(type);                                                  // costs a reset of the picture history: only on a change of lens
    if (!filming) engine.setFocal(type === 'gopro' ? 40 : 12 / t);                                                     // also makes the engine read goproHalf again
    lensF = f; lensT = type; lensFilm = filming;
  }
  // before the first frame, and after a jump (reset, relaunch), there is nothing to glide from
  function setView(v, instant = false) { if (v === mode) return; const cut = instant || !cam || !c.init; if (!cut) from = { rel: cam.position.clone().sub(S.pos), q: cam.quaternion.clone(), fov: asked || cam.fov, lens: mode }; mode = v; mix = cut ? 1 : 0; }
  return { update, setView, toggle: () => setView(mode === 'gopro' ? 'chase' : 'gopro'), get view() { return mode; }, forget() { lensT = ''; lensF = -1; }, config: cfg, reset, get fov() { return asked; }, gopro: g, chase: c };
}
