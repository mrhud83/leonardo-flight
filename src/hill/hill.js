// The glider by itself on a hilltop south of the Arno, tied down in the wind, seen from a small drone. Everything fine is near the machine; the city is the view.
// Assumed: the crest behind San Giorgio, because the whole city lies before it. The flight itself is told of Monte Ceceri, 5 km off, from where the city is lost in the haze.
import * as THREE from 'three';
import { createEngine } from '../render/engine.js';
import { createSky, TIMES } from '../render/sky.js';
import { createWorld } from '../world/world.js';
import { createMachine } from '../craft/machine.js';
import { chooseQuality } from '../ui/quality.js';
import { createDrone } from './drone.js';
import { createHillGround } from './ground.js';
import { createStand, REST } from './stand.js';
import { createAir } from './air.js';

const $ = (id) => document.getElementById(id), P = new URLSearchParams(location.search), canvas = $('view'), touch = matchMedia('(pointer: coarse)').matches;
if (touch) document.body.classList.add('touch');
const fail = (m, e) => { console.error(e); $('failText').textContent = m; $('fail').hidden = false; };
const H = window.__leo = { THREE }; let last = 0; const SPOT = [-188, 1040], HOURS = [['golden', 'Evening'], ['dawn', 'Dawn'], ['morning', 'Morning'], ['midday', 'Noon']];
for (const k in TIMES) Object.assign(TIMES[k], { sat: (TIMES[k].sat ?? 1) * (k === 'midday' ? 0.80 : 0.88), con: (TIMES[k].con ?? 1) * 0.95, ev: (TIMES[k].ev ?? 0) - (k === 'midday' ? 0.55 : 0) });      // finer, quieter light than in flight
export const DOME = [77, 110, -2];
async function start() {
  const { level } = await chooseQuality(P.get('quality')); if (!level) return fail('This needs a browser with WebGL 2. Try the latest Chrome, Safari, Firefox or Edge.');
  const engine = createEngine({ canvas, quality: level }), sky = createSky({ lat: 43.7731, lon: 11.2560, engine }); engine.setSky(sky); let hour = Math.max(0, HOURS.findIndex((h) => h[0] === P.get('time'))); sky.setTime(HOURS[hour][0]); $('btnTime').textContent = HOURS[hour][1];
  const at = (P.get('spot') ?? SPOT.join()).split(',').map(Number), yaw = Math.atan2(-(DOME[0] - at[0]), -(DOME[2] - at[1])), phone = touch || level === 'low' || level === 'medium', ground = createHillGround({ engine, spot: { x: at[0], z: at[1] }, quality: level, yaw, phone: touch });
  const world = createWorld({ engine, sky, city: 'florence', quality: level, hill: ground, onProgress: (v) => { $('loadBar').value = typeof v === 'number' ? v : v?.done ?? 0; } }), machine = createMachine({ engine, billow: 3.4, hero: level !== 'low', pilot: false, quality: P.get('mq') ?? (phone ? level : 'cine') });
  await Promise.all([world.ready, machine.ready]); await ground.build(); const stand = createStand({ engine, ground, yaw, fine: !phone }); ground.group.add(stand.group); engine.scene.add(world.group, ground.group, machine.group);
  const spot = new THREE.Vector3(at[0], ground.top, at[1]), air = createAir({ machine, yaw, uniforms: ground.uniforms }); air.warm(phone ? 1.5 : 4);

  // what the drone may not touch, in the machine's axes: body and legs, two wings, tail, trestles
  const C = Math.cos(yaw), N = Math.sin(yaw), loc = new THREE.Vector3(), BOX = [[[0, REST - 0.10, 0.25], [0.44, 0.42, 1.0]], [[1.9, REST + 0.24, -0.05], [1.5, 0.15, 0.85]], [[-1.9, REST + 0.24, -0.05], [1.5, 0.15, 0.85]], [[0, REST - 0.05, 1.15], [0.42, 0.18, 0.9]], [[0, 0.36, -0.07], [0.62, 0.38, 0.42]]];
  const toBox = (p, out) => { loc.set((p.x - spot.x) * C - (p.z - spot.z) * N, p.y - spot.y, (p.x - spot.x) * N + (p.z - spot.z) * C); let best = 1e9; BOX.forEach(([c, h], i) => { const y = i < 4 ? air.y : 0, q = [loc.x - c[0], loc.y - c[1] - y, loc.z - c[2]], o = q.map((v, k) => Math.max(0, Math.abs(v) - h[k])), d = Math.hypot(...o) || Math.max(...q.map((v, k) => Math.abs(v) - h[k])); if (d < best) { best = d; if (out) { out.q = q; out.o = o; out.h = h; } } }); return best; };
  const hit = {}, GAP = 0.13, push = (p, v) => { for (let n = 0; n < 2; n++) { const d = toBox(p, hit); if (d >= GAP) break; let x = 0, y = 0, z = 0; if (d > 1e-4) { const k = (GAP - d) / d; x = hit.o[0] * Math.sign(hit.q[0]) * k; y = hit.o[1] * Math.sign(hit.q[1]) * k; z = hit.o[2] * Math.sign(hit.q[2]) * k; } else { const g = hit.q.map((q, k) => hit.h[k] - Math.abs(q)), k = g.indexOf(Math.min(...g)), m = (g[k] + GAP) * (Math.sign(hit.q[k]) || 1); if (k === 0) x = m; else if (k === 1) y = m; else z = m; }
    const wx = x * C + z * N, wz = -x * N + z * C, l = Math.hypot(x, y, z) || 1, into = (v.x * wx + v.y * y + v.z * wz) / l; p.x += wx; p.y += y; p.z += wz; if (into < 0) { v.x -= wx / l * into; v.y -= y / l * into; v.z -= wz / l * into; } } };
  const floor = (x, z) => { let y = world.heightAt(x, z); for (const r of ground.rocks) { const d = Math.hypot(x - r[0], z - r[1]) / (r[2] + 0.12); if (d < 1) y = Math.max(y, r[3] - 0.25 * d * d); } return y; };
  const drone = createDrone({ engine, canvas, spot, yaw, heightAt: floor, near: (p) => Math.max(0.05, toBox(p)), push }); Object.assign(H, { engine, sky, world, machine, drone, spot, yaw, air, ground, stand });

  // the lens draws what lies in the middle of the picture, and far things go a little soft when it is close
  engine.lens = 'chase'; const ray = new THREE.Vector3(), p = new THREE.Vector3(); let sharp = 6; const look = (dt) => { ray.set(0, 0, -1).applyQuaternion(engine.camera.quaternion); let d = 0.12, k = 0; for (; k < 48 && d < 60; k++) { p.copy(engine.camera.position).addScaledVector(ray, d); const m = Math.min(Math.max(0, toBox(p)), Math.max(0, (p.y - floor(p.x, p.z)) * 0.8)); if (m < 0.02) break; d += m; } const to = Math.min(60, d); sharp *= Math.exp(Math.log(to / sharp) * (1 - Math.exp(-dt / 0.28))); engine.chaseFocus = sharp; engine.chaseStop = 16 + 30 * Math.exp(-sharp / 1.1); };
  // close things deserve every pixel the card can give: the drawing is made nearly as large as the picture, up to about four million points
  const size = () => { if (phone) return; const w = canvas.clientWidth * Math.min(devicePixelRatio, 2), h = canvas.clientHeight * Math.min(devicePixelRatio, 2); engine.tune({ size: Math.min(1, Math.max(0.62, Math.sqrt(4.0e6 / (w * h)))) }); }; addEventListener('resize', () => setTimeout(size, 50)); size();
  const craft = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), quat: machine.group.quaternion }, place = new THREE.Vector3(), rest = new THREE.Vector3();
  const move = (dt) => { air.update(dt); rest.set(air.body.x, REST + air.body.y, air.body.z); place.set(rest.x * C + rest.z * N, rest.y, -rest.x * N + rest.z * C).add(spot); machine.group.position.copy(place); machine.group.quaternion.copy(air.quat); craft.pos.copy(place); stand.update(dt, rest, air.quat, air.v / 3, air.t); world.greens()?.setWind?.(air.dir[0] * air.v * 0.5, air.dir[1] * air.v * 0.5, 0.2 + 0.5 * air.gust); };
  H.tick = (dt) => { move(dt); machine.update(dt); drone.update(dt); look(dt); sky.update?.(dt, engine.camera); world.update(engine.camera, dt, craft); engine.render(dt); breathe(dt); };

  // a light breeze to hear, only if wanted
  let sound = null; const btnS = $('btnSound'), breathe = (dt) => { if (sound?.gain) sound.gain.gain.setTargetAtTime(sound.on ? 0.35 + 0.5 * Math.min(1.3, Math.max(0, air.v - 2) / 5) : 0, sound.ac.currentTime, 0.6); };
  btnS.onclick = async () => { const on = btnS.getAttribute('aria-pressed') !== 'true'; btnS.setAttribute('aria-pressed', on); btnS.textContent = on ? 'Sound on' : 'Sound off'; if (!sound) { const ac = new AudioContext(); sound = { ac, on }; try { const b = await ac.decodeAudioData(await (await fetch('./audio/breeze.m4a')).arrayBuffer()), g = ac.createGain(), s = ac.createBufferSource(); g.gain.value = 0; s.buffer = b; s.loop = true; s.loopStart = 0.1; s.loopEnd = b.duration - 0.1; s.connect(g).connect(ac.destination); s.start(); sound.gain = g; } catch (e) { console.warn('sound', e); } } sound.on = on; if (on) sound.ac.resume(); };
  const nav = [...document.querySelectorAll('#places button')], mark = (m) => nav.forEach((b) => b.setAttribute('aria-pressed', b.dataset.to === m)); nav.forEach((b) => b.onclick = () => { drone.go(b.dataset.to); canvas.focus({ preventScroll: true }); }); drone.onMode = (m) => { mark(m); if (m === 'free') setTimeout(() => $('hint').classList.add('off'), 2500); };
  $('btnTime').onclick = () => { hour = (hour + 1) % HOURS.length; sky.setTime(HOURS[hour][0]); $('btnTime').textContent = HOURS[hour][1]; canvas.focus({ preventScroll: true }); };
  $('hint').textContent = touch ? 'Left thumb flies, drag to look, pinch to zoom' : 'W A S D to fly, E and Q up and down, drag to look, wheel to zoom';

  move(0.001); drone.update(0.001); look(0.001); world.update(engine.camera, 0.001, craft); await world.settled?.(); await engine.warm?.();
  for (let i = 0; i < 60; i++) { await new Promise((r) => { setTimeout(r, 60); requestAnimationFrame(r); }); H.tick(1 / 60); }
  document.body.dataset.screen = 'fly'; window.__ready = true; canvas.focus({ preventScroll: true }); if (!P.has('still')) drone.go('circle');
  const frame = (t) => { requestAnimationFrame(frame); const dt = Math.min(0.1, Math.max(0.001, (t - last) / 1000)); last = t; if (!H.held) H.tick(dt); }; last = performance.now(); requestAnimationFrame(frame);
}
addEventListener('resize', () => H.engine?.resize()); start().catch((e) => fail('The hill could not be loaded. Check your connection and try again.', e));
