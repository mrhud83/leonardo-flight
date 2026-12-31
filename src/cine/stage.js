// Film stage: loads a city at film quality and renders any moment of a shot on demand. tools/cine/shoot.mjs drives it.
// By hand: cine.html?shot=dome plays that shot as a rough preview; &t=3.5 holds one moment; &tall for the phone frame.
import * as THREE from 'three';
import SHOTS from './shots.js';
import { createMove } from './path.js';

const P = new URLSearchParams(location.search), canvas = document.getElementById('view'), CITY = { florence: [43.7731, 11.2560], rome: [41.8986, 12.4769], venice: [45.4341, 12.3388] };
const FRAME = { wide: [3840, 2024], tall: [1440, 3072] }, YAW_T = 0.8;     // seconds the camera plane takes to come round with the machine
let set = null, cur = null;

async function build(place, quality) {
  if (set?.place === place) return set;
  if (set) throw new Error('one city per page load');
  const [{ createEngine }, { createSky }, { createWorld }, { createMachine }, rig, { createFlight }, { createCameras }] = await Promise.all([import('../render/engine.js'), import('../render/sky.js'), import('../world/world.js'), import('../craft/machine.js'), import('../craft/rig.js'), import('../flight/flight.js'), import('../flight/cameras.js')]);
  const [lat, lon] = CITY[place], engine = createEngine({ canvas, quality }), sky = createSky({ lat, lon, engine }); engine.setSky?.(sky);
  const world = createWorld({ engine, sky, city: place, quality, onProgress() {} }), machine = createMachine({ engine, quality });
  await Promise.all([world.ready, machine.ready]); engine.scene.add(world.group, machine.group); await engine.loadLight?.(`data/${place}/light/`);
  const flight = createFlight({ rig: rig.RIG ?? rig, heightAt: world.surfaceAt ?? world.heightAt, windField: world.windField, hit: world.hit, sunDir: sky.sunDir });
  return set = { place, engine, sky, world, machine, flight, cams: createCameras({ engine, machine, flight, surfaceAt: world.surfaceAt }), takes: {} };
}

const e = new THREE.Euler(), yawOf = (q) => e.setFromQuaternion(q, 'YXZ').y;
// heading eased over time, worked out once for the whole take so that any moment can be asked for in any order
function headings(flight, take, t0, t1) {
  const dt = 1 / 60, out = []; let y = null, prev = 0, un = 0;
  for (let t = Math.max(0, t0 - 4); t <= t1 + dt; t += dt) { flight.play(take, t); const r = yawOf(flight.state.quat); if (y === null) { y = un = r; } else { un += Math.atan2(Math.sin(r - prev), Math.cos(r - prev)); y += (un - y) * (1 - Math.exp(-dt / YAW_T)); } prev = r; out.push([t, y]); }
  return (t) => { const i = Math.min(out.length - 2, Math.max(0, (t - out[0][0]) / dt)), k = Math.floor(i), f = i - k; return out[k][1] + (out[k + 1][1] - out[k][1]) * f; };
}

async function open(name, { tall = false, scale = 1, quality = 'cine', flat = true, film = {} } = {}) {
  const shot = SHOTS[name]; if (!shot) throw new Error('no shot called ' + name);
  const S = await build(shot.place, quality), take = S.takes[shot.take] ??= await (await fetch(`data/${shot.place}/takes/${shot.take}.json`)).json();
  const [w, h] = FRAME[tall ? 'tall' : 'wide'].map((v) => Math.round(v * scale / 2) * 2);
  S.engine.setSize(w, h, 1); S.engine.camera.aspect = w / h; S.sky.setTime(shot.time); S.world.setCine?.({ hero: shot.hero ?? [], birds: shot.birds });
  cur = { name, shot, take, w, h, last: null, heading: headings(S.flight, take, shot.from, shot.from + shot.seconds), move: shot.view ? null : createMove(shot, { tall }), film: { sensorMm: 36, fstop: shot.fstop ?? 4, exposureEV: shot.ev ?? 0, lens: shot.lens ?? 'spherical', bloom: .35, grain: 0, flat, ...film } };
  if (shot.view) { S.cams.setView(shot.view, true); S.engine.setFilm({ ...cur.film, fstop: shot.view === 'gopro' ? 0 : cur.film.fstop, lens: shot.view === 'gopro' ? 'gopro' : cur.film.lens }); }
  await settle(0); return { w, h, seconds: shot.seconds / (shot.pace ?? 1) };
}
// The two views of the live flight, recorded: a shot with `view: 'gopro'` (through the pilot's eyes) or `view: 'chase'` (behind and overhead) uses the
// flight's own cameras. look: [[t, yaw, pitch], ...] in degrees, left and up positive, turns the head.
function lookAt(t) {
  const K = cur.shot.look; if (!K) return null; let i = 0; while (i < K.length - 2 && t > K[i + 1][0]) i++; const [A, B = A] = [K[i], K[i + 1]], u = Math.min(1, Math.max(0, (t - A[0]) / (B[0] - A[0] || 1))), k = u * u * u * (u * (u * 6 - 15) + 10), r = Math.PI / 180;
  return { yaw: (A[1] + (B[1] - A[1]) * k) * r, pitch: (A[2] + (B[2] - A[2]) * k) * r };
}
// their springs need a past: four seconds of flight without drawing, so that a moment looks the same wherever the recording starts
function ride(T, t) { const { cams, flight } = set; cams.reset(); let q = Math.max(0, T - 4); cams.gopro.t = q; flight.play(cur.take, q); cams.update(0, lookAt(t)); for (; q + 1 / 60 < T; q += 1 / 60) { flight.play(cur.take, q + 1 / 60); cams.update(1 / 60, lookAt(t + q - T)); } }
// put everything where it is at shot time t, then draw it
function draw(t) {
  const { engine, sky, world, machine, flight } = set, T = cur.shot.from + t, dt = cur.last === null ? 0 : Math.max(0, T - cur.last); cur.last = T;
  const view = cur.shot.view; if (view && !dt) ride(T, t); flight.play(cur.take, T); const s = flight.state; machine.setHead?.(view !== 'gopro'); machine.setPose(s); machine.update(dt);
  if (view) set.cams.update(dt, lookAt(t));
  else { engine.focusAt = null; const lens = cur.move(engine.camera, t, { pos: s.pos, quat: s.quat, heading: cur.heading(T) });
  engine.setFilm({ ...cur.film, ...lens }); }
  sky.update?.(dt, engine.camera); world.update(engine.camera, dt, s); engine.render(dt);
}
// run up to the first frame so the air, cloth and light have a past, and let everything in view finish loading
async function settle(t) { cur.last = null; engineReset(); draw(t); await set.world.settled?.(); await set.engine.lightReady?.(); worldClock(t - 1); birdsUpTo(t - 1); cur.last = null; for (let i = 24; i >= 0; i--) draw(t - i / 24); engineReset(); }
// one clock for river, leaves, smoke and people: the same moment of a shot looks the same wherever the recording starts
const worldClock = (t) => set.world.setTime?.(t);
// the birds have a memory: they always fly from one second before the shot, whatever moment the recording starts at
function birdsUpTo(t, heard = null) {
  const { world, flight, cams, engine } = set, d = 1 / 24, view = cur.shot.view; if (!world.flyBirds) return; let q = -1; if (view) ride(cur.shot.from + q, q);
  const step = (dt, clock) => { const T = cur.shot.from + q; flight.play(cur.take, T); const s = flight.state; if (view) cams.update(dt, lookAt(q)); else cur.move(engine.camera, q, { pos: s.pos, quat: s.quat, heading: cur.heading(T) }); world.flyBirds(dt, s, engine.camera, clock); if (heard) for (const c of world.calls ?? []) heard.push({ t: +q.toFixed(3), kind: c.kind, call: c.call, p: c.position.toArray().map((v) => +v.toFixed(1)) }); };
  step(0, q); while (q + d <= t + 1e-6) { q += d; step(d); }
}
// every bird call of the shot, for its sound track
function calls() { const L = []; birdsUpTo(cur.shot.seconds, L); cur.last = null; return L; }
const engineReset = () => set.engine.resetHistory?.();
// one finished frame: `subs` moments spread over the open part of the shutter, averaged in light by the engine
async function frame(i, { fps = 24, subs = 16, shutter = 180 } = {}) {
  const pace = cur.shot.pace ?? 1, open_ = shutter / 360 / fps * pace; set.engine.accumBegin({ samples: subs });
  for (let k = 0; k < subs; k++) { draw(i / fps * pace + open_ * (k + .5) / subs); set.engine.accumAdd(); }
  return set.engine.accumRead();
}
async function post(i, opt) { const f = await frame(i, opt); const r = await fetch('/frame', { method: 'POST', body: new Uint8Array(f.data.buffer, f.data.byteOffset, f.data.byteLength) }); if (!r.ok) throw new Error('the recorder did not take frame ' + i); return [f.width, f.height]; }

window.__cine = { SHOTS, open, calls, draw, frame, post, settle: (t) => settle(t * (cur.shot.pace ?? 1)), get set() { return set; } };
if (P.has('shot')) {
  const tall = P.has('tall'), name = P.get('shot'), { seconds } = await open(name, { tall, scale: +(P.get('scale') ?? .5), quality: P.get('quality') ?? 'cine', flat: false });
  if (P.has('t')) draw(+P.get('t'));
  else { const t0 = performance.now(); (function loop() { const t = (performance.now() - t0) / 1000 % seconds * (cur.shot.pace ?? 1); if (cur.last !== null && cur.shot.from + t < cur.last) { cur.last = null; engineReset(); } draw(t); requestAnimationFrame(loop); })(); }   // preview only: this clock is never used when recording
}
window.__cineReady = true;
