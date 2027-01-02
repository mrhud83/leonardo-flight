// Page conductor: menu, loading, the frame loop, settings. The world, machine, flight and picture live in their own modules.
import * as THREE from 'three';
import { chooseQuality, LEVELS, LABEL, NOTE } from './ui/quality.js';
import { createSunpath, TIMES } from './ui/sunpath.js';
import { createInput } from './ui/input.js';
import { createAudio } from './audio/audio.js';

const $ = (id) => document.getElementById(id), P = new URLSearchParams(location.search), store = { get: (k, d) => { try { return localStorage.getItem('leo.' + k) ?? d; } catch { return d; } }, set: (k, v) => { try { localStorage.setItem('leo.' + k, v); } catch {} } };
const CITY = { florence: { lat: 43.7731, lon: 11.2560, name: 'Florence' }, rome: { lat: 41.8986, lon: 12.4769, name: 'Rome' }, venice: { lat: 45.4341, lon: 12.3388, name: 'Venice' } };
const READY = ['florence'];                    // places that have passed review
const S = { city: READY.includes(P.get('city')) ? P.get('city') : 'florence', time: TIMES.some(([k]) => k === P.get('time')) ? P.get('time') : 'golden', quality: null, view: P.get('view') === 'gopro' ? 'gopro' : 'chase', screen: 'loading' };
const canvas = $('view'), input = createInput(canvas), audio = createAudio();
let faded = 0, G = null, busy = false, raf = 0, last = 0, held = false;

const screen_ = (s) => { S.screen = s; document.body.dataset.screen = s; $('hud').inert = s !== 'fly'; input.setEnabled(s === 'fly'); if (s === 'fly') canvas.focus({ preventScroll: true }); };
function fail(msg, err) { if (err) console.error(err); $('failText').textContent = msg; $('fail').hidden = false; cancelAnimationFrame(raf); }
if (matchMedia('(pointer: coarse)').matches) { document.body.classList.add('touch'); $('tiltRow').hidden = false; }

// If a phone closes the page in mid-flight, the next visit still knows how far it came, and flies with a lighter picture. Leaving in the usual way clears the note
if (store.get('look', 0) !== 7) { store.set('look', 7); store.set('weak', 0); store.set('stage', ''); }      // a new picture for phones: try it once in full, whatever an older version remembered
const broke = store.get('stage', ''), mark = (s) => store.set('stage', s); mark(''); addEventListener('pagehide', () => mark('')); const TOUCH = document.body.classList.contains('touch'), WEAK = P.has('weak') ? +P.get('weak') : Math.min(2, +store.get('weak', 0) + (broke && TOUCH ? 1 : 0)); if (!P.has('weak')) store.set('weak', WEAK); if (broke && TOUCH) { $('stopped').textContent = `Last time it closed at: ${broke}. It now flies with a lighter picture.`; $('stopped').hidden = false; }

const HAND = TOUCH && !WEAK;      // phones that have never stopped: a sharper picture and the city's stored bounce light
if (TOUCH) $('btnWalk').hidden = true;      // no walking on phones: what it needed goes into the picture (the owner)

// --- choices
const suns = [createSunpath($('setSun'), setTime)];
function setTime(t) { S.time = t; suns.forEach((s) => s.set(t)); G?.sky.setTime(t); audio.setPlace(S.city, t); }
function pickCity(c) { if (!READY.includes(c)) return; S.city = c; }
function seg(host, v) { host.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.v === v)); }
$('setQuality').innerHTML = LEVELS.map((k) => `<button type="button" data-v="${k}">${LABEL[k]}</button>`).join('');
$('setQuality').addEventListener('click', async (e) => { const q = e.target.dataset?.v; if (!q || q === S.quality) return; S.quality = q; store.set('quality', q); showQuality(); $('settings').close(); await fly(true); });
const showQuality = () => { seg($('setQuality'), S.quality); $('qNote').textContent = [NOTE[S.quality] || '', broke ? `Last time the flight stopped at: ${broke}.` : ''].filter(Boolean).join(' '); };

// --- building a flight
let stats = null;      // ?stats: a readout to photograph on a phone (src/ui/stats.js)
async function build(keep) {
  if (P.has('stats')) stats ??= (await import('./ui/stats.js')).createStats({ get: () => G, weak: WEAK, stopped: broke, hold(v) { held = v; cancelAnimationFrame(raf); if (!v) { last = performance.now(); raf = requestAnimationFrame(frame); } } });
  const [{ createEngine }, { createSky, TIMES }, { createWorld }, { createMachine }, rig, { createFlight }, { createCameras }] = await Promise.all([import('./render/engine.js'), import('./render/sky.js'), import('./world/world.js'), import('./craft/machine.js'), import('./craft/rig.js'), import('./flight/flight.js'), import('./flight/cameras.js')]), { createWalker } = await import('./flight/walk.js');
  const c = CITY[S.city], old = G; let from = null;
  if (old) { if (keep && old.city === S.city) from = { pos: old.flight.state.pos.clone(), quat: old.flight.state.quat.clone(), vel: old.flight.state.vel.clone() }; old.world.dispose?.(); old.machine.dispose?.(); }
  mark('starting the picture'); const engine = old?.engine ?? createEngine({ canvas, quality: S.quality, weak: WEAK, over: HAND ? { mp: 2.3, dpr: 2.25, scale: 0.9, min: 0.65, msaa: 0, taa: true, taps: 5, mips: 6, light: { most: 1100, reach: 320, start: 120 } } : null }); if (old) engine.setQuality(S.quality);
  if (!TIMES.calm) { Object.defineProperty(TIMES, 'calm', { value: true }); for (const k in TIMES) Object.assign(TIMES[k], { sat: (TIMES[k].sat ?? 1) * 0.86, con: (TIMES[k].con ?? 1) * 0.97 }); }      // finer, quieter colours, as in the films
  const sky = createSky({ lat: c.lat, lon: c.lon, engine }); engine.setSky?.(sky); sky.setTime(S.time);
  const world = createWorld({ engine, sky, city: S.city, quality: S.quality, onProgress: progress }), machine = createMachine({ engine, quality: S.quality });
  mark('building the city'); await Promise.all([world.ready, machine.ready]);
  engine.scene.add(world.group, machine.group); const glow = S.quality !== 'low' || HAND ? engine.loadLight?.(`data/${S.city}/light/`) : null;      // baked bounce light, when the city has it; it comes in while one is already flying
  const flight = createFlight({ rig: rig.RIG ?? rig, heightAt: world.surfaceAt ?? world.heightAt, windField: world.windField, hit: world.hit, sunDir: sky.sunDir, city: S.city, edge: true, tuning: S.quality === 'low' ? { hz: 120 } : {} });
  if (P.has('at')) { const [x, y, z, h = 0, v = 13] = P.get('at').split(',').map(Number); world.spawn = { x, y, z, heading: h * Math.PI / 180, speed: v }; } flight.reset(from ?? world.spawn); const cams = createCameras({ engine, machine, flight, surfaceAt: world.surfaceAt }); cams.setView(S.view);
  cams.update(0.001, {}); world.update(engine.camera, 0.001, flight.state); await world.settled?.(); mark('preparing the surfaces'); engine.onBuilt = (p) => mark(`preparing the surfaces, ${Math.round(p * 100)} %`); await Promise.race([Promise.resolve(glow).then(() => engine.lightReady?.()).catch(() => {}), new Promise((r) => setTimeout(r, 9000))]); await engine.warm?.();      // every shader and the light near the start are ready before the first picture, so flight does not begin with a freeze
  if (flight.setAssist) flight.setAssist($('optAssist').checked);
  G = { city: S.city, engine, sky, world, machine, flight, cams, walker: createWalker({ engine, world }) }; setWalk(false);
}
let shown = 0; const lines = ['Lashing the wings', 'Tarring the rope', 'Raising the walls', 'Tiling the roofs', 'Waiting on the wind'];
function progress(p) { shown = Math.max(shown, Math.min(1, p)); $('loadBar').value = shown; $('loadText').textContent = D3D && shown > .5 ? 'Chrome on Windows needs several minutes for the first start. "Fly over Florence.cmd" starts at once.' : lines[Math.min(lines.length - 1, Math.floor(shown * lines.length))]; }
// Chrome's usual way on Windows translates the surfaces very slowly
const D3D = (() => { try { const g = document.createElement('canvas').getContext('webgl2'), e = g?.getExtension('WEBGL_debug_renderer_info'), r = e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; g?.getExtension('WEBGL_lose_context')?.loseContext(); return /Direct3D/.test(r); } catch { return false; } })();
async function fly(keep) {
  if (busy) return; busy = true; if (navigator.userActivation?.hasBeenActive) audio.start(); shown = 0; progress(0); screen_('loading'); cancelAnimationFrame(raf);
  try { S.quality ??= (await picked).level; if (!S.quality) return fail('This needs a browser with WebGL 2. Try the latest Chrome, Safari, Firefox or Edge.'); showQuality(); await build(keep); }
  catch (e) { return fail('The flight could not be loaded. Check your connection and try again.', e); } finally { busy = false; }
  mark('the first pictures'); for (let i = 0, t = performance.now(); i < 130 && performance.now() - t < 4000; i++) { await new Promise((r) => { setTimeout(r, 60); requestAnimationFrame(r); });      /* never waits on the screen alone */ G.sky.update?.(1 / 60, G.engine.camera); G.world.update(G.engine.camera, 1 / 60, G.flight.state); G.engine.render(1 / 60); }      // what still arrives in the first two seconds arrives behind the title
  const since = performance.now(); clearInterval(fly.t); fly.t = setInterval(() => { if (S.screen === 'fly' && !document.hidden) mark(`${Math.round((performance.now() - since) / 1000)} seconds in the air`); }, 2000); G.engine.targetFps = FPS; due = 0; audio.setPlace(S.city, S.time); viewLabel(); last = performance.now(); screen_('fly'); window.__ready = true; if (!held) raf = requestAnimationFrame(frame); hints();
}

// --- the loop
const AWAY = { pos: new THREE.Vector3(0, 2000, 0), vel: new THREE.Vector3() }, IDLE = { roll: 0, pitch: 0, flap: 0, hard: false, lookX: 0, lookY: 0 };
function tick(dt) {
  const { engine, sky, world, machine, flight, cams, walker } = G, inp = input.poll(dt), foot = walker.on, leaving = foot && walker.glide;
  if (!foot || leaving) { flight.step(dt, foot ? IDLE : inp); machine.setPose(flight.state); machine.update(dt); } machine.group.visible = !foot || !!leaving;      // one sees the machine glide on while sinking into the street
  if (foot) walker.update(dt, inp); else { cams.update(dt, inp); walker.carry(dt, cams.fov); }
  sky.update?.(dt, engine.camera); world.update(engine.camera, dt, foot && !leaving ? AWAY : flight.state); engine.render(dt);
  const s = foot ? { ...flight.state, pos: walker.pos, vel: walker.vel, airspeed: walker.speed, creak: 0, gust: 0, stall: 0, fade: 0, bump: 0, flap: 0, wing: null } : flight.state; if (s.fade !== faded) $('fade').style.opacity = faded = s.fade; const g = world.heightAt(s.pos.x, s.pos.z), agl = s.pos.y - Math.max(0, g); audio.update(s, dt, { foot, view: foot ? 'chase' : S.view, agl, camera: engine.camera, calls: world.calls });
  if (document.body.classList.contains('gauge')) { $('gAlt').textContent = `${Math.round(agl)} m up`; $('gSpd').textContent = `${Math.round(s.airspeed * 3.6)} km/h`; }
}
// Flying by hand wants 60 pictures a second (?fps=24 gives the film cadence back). Pictures are due on an even clock and shown at the first screen refresh after they fall due.
const FPS = Math.max(20, Math.min(240, +P.get('fps') || 60)), FILM = 1000 / FPS; let due = 0;
// ?meter: writes down how long every picture took, and shows it in the corner. window.__meter.report() sums up
const meter = P.has('meter') ? { t: [], cpu: [], at: [], report() { const a = [...this.t].sort((x, y) => x - y), q = (p) => +(a[Math.floor((a.length - 1) * p)] ?? 0).toFixed(1); return { pictures: a.length, mean: +(a.reduce((x, y) => x + y, 0) / Math.max(1, a.length)).toFixed(1), middle: q(.5), p95: q(.95), p99: q(.99), worst: q(1), over34: a.filter((v) => v > 34).length, over60: a.filter((v) => v > 60).length, over150: a.filter((v) => v > 150).length, cpu: +(this.cpu.reduce((x, y) => x + y, 0) / Math.max(1, this.cpu.length)).toFixed(1) }; }, clear() { this.t.length = this.cpu.length = this.at.length = 0; } } : null; if (meter) window.__meter = meter; let meterAt = 0, meterBox = null;
function frame(t) {
  if (S.screen !== 'fly') return; raf = requestAnimationFrame(frame);
  if (t < due - 1.5) return; if (t - due > FILM) due = t;                       // first picture, or fell behind: start the clock again
  const dt = Math.min(.1, Math.max(FILM, t - last > FILM * 1.3 ? t - last : FILM) / 1000); due += FILM; last = t;
  if (!$('settings').open) { const c0 = performance.now(); if (meter) { if (meterAt) { meter.t.push(t - meterAt); if (t - meterAt > 45) meter.at.push([Math.round(t), Math.round(t - meterAt), ...G.flight.state.pos.toArray().map(Math.round)]); } meterAt = t; } try { tick(dt); stats?.frame(t, performance.now() - c0); if (meter) { meter.cpu.push(performance.now() - c0); if (meter.t.length % 30 === 0) { meterBox ??= Object.assign(document.body.appendChild(document.createElement('pre')), { style: 'position:fixed;left:8px;top:8px;margin:0;color:#fff;background:#0008;font:12px monospace;padding:4px;z-index:99' }); const m = meter.t.slice(-60).reduce((x, y) => x + y, 0) / Math.min(60, meter.t.length || 1); meterBox.textContent = `${(1000 / m).toFixed(0)} a second, scale ${G.engine.stats.scale}, ${G.engine.stats.width}x${G.engine.stats.height}, ${G.engine.stats.calls} calls, ${(G.engine.stats.triangles / 1e6).toFixed(1)} M`; } } } catch (e) { cancelAnimationFrame(raf); return fail('Something broke in mid-air. Reload to fly again.', e); } }
}
document.addEventListener('visibilitychange', () => { if (document.hidden) { mark(''); audio.suspend(); } else { audio.resume(); last = performance.now(); } });
addEventListener('resize', () => G?.engine.resize());
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('The graphics chip ran out of room. Reload and pick a lighter picture quality.'); });

// --- in the air
const viewLabel = () => { $('btnView').textContent = S.view === 'gopro' ? 'Overhead view' : 'GoPro view'; };
input.on.view = $('btnView').onclick = () => { S.view = S.view === 'gopro' ? 'chase' : 'gopro'; G?.cams.setView(S.view); viewLabel(); canvas.focus({ preventScroll: true }); };
// down into the nearest street, and up again
function setWalk(v) { document.body.classList.toggle('walk', v); input.setWalk(v); $('btnWalk').textContent = v ? 'Fly' : 'Walk'; $('flapBtn').textContent = v ? 'Run' : 'Flap'; }
input.on.walk = $('btnWalk').onclick = () => {
  if (!G || S.screen !== 'fly' || G.walker.glide) return; const { walker, flight, cams } = G, s = flight.state;
  if (walker.on) { const l = walker.launch(); walker.rise(); setWalk(false); flight.reset(l); cams.reset(); cams.forget(); }
  else if (walker.drop(s.pos.x, s.pos.z, -s.heading, S.view === 'gopro' ? 70 : cams.fov)) { setWalk(true); walkHints(); }
  canvas.focus({ preventScroll: true });
};
const onAir = () => { if (G?.walker.on) { G.walker.on = false; G.walker.glide = null; setWalk(false); G.cams.reset(); G.cams.forget(); } };
input.on.time = () => setTime(TIMES[(TIMES.findIndex(([k]) => k === S.time) + 1) % TIMES.length][0]);
$('settings').addEventListener('close', () => input.centreTilt());      // however the phone is held now is level
input.on.reset = () => { onAir(); input.centreTilt(); G?.flight.reset(G.world.spawn); }; input.on.clean = () => document.body.classList.toggle('clean');
input.on.menu = $('btnMenu').onclick = () => { if (document.pointerLockElement) document.exitPointerLock(); $('settings').showModal(); };
$('settings').addEventListener('close', () => { last = performance.now(); canvas.focus({ preventScroll: true }); });
$('toMenu').onclick = () => { onAir(); $('settings').close(); input.centreTilt(); G?.flight.reset(G.world.spawn); };
// browsers allow sound only after a touch, a click or a key
for (const e of ['pointerup', 'touchend', 'click', 'keydown']) addEventListener(e, () => audio.start(), { once: true, capture: true });
$('optAssist').onchange = (e) => G?.flight.setAssist?.(e.target.checked); $('optInvert').onchange = (e) => { input.opt.invert = e.target.checked; }; $('optSound').onchange = (e) => audio.setOn(e.target.checked); $('optGauge').onchange = (e) => document.body.classList.toggle('gauge', e.target.checked);
$('optTilt').onchange = async (e) => { if (!await input.setTilt(e.target.checked)) e.target.checked = false; };
let walked = false; function walkHints() { if (walked) return; walked = true; say(document.body.classList.contains('touch') ? ['Walk with the ring, hold Run to run', 'Drag the picture to look around', 'Fly lifts you back into the air'] : ['Walk with W A S D, hold Shift to run', 'Click the picture to look with the mouse', 'F lifts you back into the air'], 3200); }
let saying = 0; function say(L, wait) { const el = $('hint'), me = ++saying; let i = 0; el.classList.remove('on'); const next = () => { if (me !== saying) return; if (i >= L.length) return el.classList.remove('on'); el.textContent = L[i++]; el.classList.add('on'); setTimeout(() => { if (me !== saying) return; el.classList.remove('on'); setTimeout(next, 900); }, 4600); }; setTimeout(next, wait); }
let hinted = false; function hints() { if (hinted) return; hinted = true; const t = document.body.classList.contains('touch'), L = t ? ['Lean with the ring', 'Hold Flap to climb', 'Drag the sky to look around'] : ['Lean left and right with A and D', 'Hold Space to beat the wings and climb', 'Drag to look around. C changes view', 'F drops you into the nearest street']; say(L, 1500); }

// --- start
const picked = chooseQuality(P.get('quality') ?? store.get('quality', null)); picked.then((q) => { S.quality ??= q.level; showQuality(); });
pickCity(S.city); setTime(S.time); screen_('loading');
// checks: hold the loop, step it by hand
window.__leo = { S, get G() { return G; }, tick: (dt = 1 / 60, n = 1) => { for (let i = 0; i < n; i++) tick(dt); }, hold(v = true) { held = v; if (v) cancelAnimationFrame(raf); }, fly, setTime, THREE, input };
if (P.has('hold')) held = true; fly(false);
