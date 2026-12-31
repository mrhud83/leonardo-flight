// What you hear up there, made in the browser: air in both ears, cords that sing with speed, linen, timber, rope, the stroke of the wings, and the city
// far below, each sound from its own place, later and duller the further it is. Everything follows the flight state. Randomness is seeded, so the
// same code gives a film its sound track (tools/cine/sound.mjs hands in an offline context).
// createAudio({ context, seed }) -> { start, setOn, setPlace(city, time), suspend, resume, update(state, dt, { view, agl, camera, calls }) }
const PI = Math.PI, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), hyp = Math.hypot;
// Florence, city metres: bells by height of the bell chamber and pitch of the strike note; steady places; work
const FLORENCE = {
  bells: [['duomo', -24, 118, 28, 116, 1], ['signoria', 8, 128, 400, 98, .9], ['badia', 127, 100, 289, 196, .5], ['santa_croce', 545, 90, 500, 165, .6], ['novella', -536, 100, -124, 147, .7], ['spirito', -600, 80, 628, 220, .45], ['lorenzo', -155, 72, -200, 185, .5], ['miniato', 720, 150, 1500, 156, .6], ['annunziata', 432, 72, -440, 233, .4]],
  beds: [['water', 905, 41, 842, 1.1, 60], ['water', -915, 38, 215, 1.2, 70], ['water', -230, 42, 566, .28, 40], ['folk', -160, 48, 145, .8, 45], ['folk', 0, 50, 470, .55, 50], ['folk', 560, 48, 440, .4, 60], ['folk', -230, 52, 566, .45, 30], ['folk', 20, 48, 30, .4, 45]],
  work: [['stone', 130, 50, -20], ['stone', -330, 50, 210], ['iron', -90, 50, 330], ['iron', -420, 48, 560], ['wood', -650, 45, 330], ['wood', 380, 48, 700]]
};
export function createAudio({ context = null, seed = 1505 } = {}) {
  let ac = context, master, on = true, N = null, place = null, time = 'golden', clock = 0, s0 = seed; const rnd = () => (s0 = (s0 * 16807) % 2147483647) / 2147483647, last = { rel: 0, v: 0, stroke: 0, creak: 1, bell: 4, bird: 3, work: 2, pull: 1 }, ear = { x: 0, y: 0, z: 0, rx: 1, rz: 0, fx: 0, fz: -1 };
  const white = [], node = (t, p = {}) => { const n = ac['create' + t](); for (const k in p) n[k] instanceof AudioParam ? n[k].value = p[k] : n[k] = p[k]; return n; }, chain = (...n) => { for (let i = 0; i < n.length - 1; i++) n[i].connect(n[i + 1]); return n[n.length - 1]; };
  const ramp = (p, v, t = .1) => p.setTargetAtTime(v, ac.currentTime, t);
  function noise(sec, pink) { const L = Math.floor(ac.sampleRate * sec), b = ac.createBuffer(1, L, ac.sampleRate), d = b.getChannelData(0); let a = 0, p = 0, q = 0; for (let i = 0; i < L; i++) { const w = rnd() * 2 - 1; if (pink) { a = .997 * a + w * .03; p = .96 * p + w * .1; q = .6 * q + w * .3; d[i] = (a + p + q) * .7; } else d[i] = w; }
    const f = Math.floor(L * .08); for (let i = 0; i < f; i++) { const k = i / f; d[i] = d[i] * Math.sqrt(k) + d[L - f + i] * Math.sqrt(1 - k); } b.end = (L - f) / ac.sampleRate; return b; }
  const run = (buf) => { const s = node('BufferSource', { buffer: buf, loop: true, loopEnd: buf.end }); s.start(0, rnd() * buf.end * .9); return s; };
  const band = (type, frequency, Q) => node('BiquadFilter', { type, frequency, Q }), gain = (g = 0) => node('Gain', { gain: g }), pan = (x) => node('StereoPanner', { pan: clamp(x, -1, 1) });

  function build() {
    master = gain(0); const lim = node('DynamicsCompressor', { threshold: -12, ratio: 4, attack: .006, release: .25 }); chain(master, lim, ac.destination); N = { pink: noise(9.7, true), pink2: noise(7.3, true), white: noise(5.1, false) };
    // each ear has its own air: that is what makes wind sound like wind and not like a radio
    N.ears = [-1, 1].map((side) => { const low = band('lowpass', 220, .3), g = gain(), hi = band('bandpass', 1100, .5), h = gain(), buf = band('lowpass', 70, .6), b = gain(), out = pan(side * .85); chain(run(side < 0 ? N.pink : N.pink2), low, g, out); chain(run(side < 0 ? N.pink2 : N.pink), hi, h, out); chain(run(side < 0 ? N.pink : N.pink2), buf, b, out); out.connect(master); return { side, low, g, hi, h, b }; });
    // cords of 3 to 6 mm hum at 0.2 V / d
    N.cords = [3.2, 3.9, 4.8, 6.0].map((d, i) => { const f = band('bandpass', 500, 34), f2 = band('bandpass', 500, 20), g = gain(), p = pan([-.7, .5, -.3, .75][i]); chain(run(N.white), f, f2, g, p, master); return { d: d / 1000, f, f2, g }; });
    N.wings = [-1, 1].map((side) => { const f = band('lowpass', 300, .5), g = gain(), c = band('bandpass', 170, .9), cg = gain(), fl = band('bandpass', 540, .7), fg = gain(), p = pan(side * .6); chain(run(side < 0 ? N.pink : N.pink2), f, g, p); chain(run(N.pink), c, cg, p); chain(run(N.white), fl, fg, p); p.connect(master); return { side, f, g, c, cg, fl, fg, ph: rnd() * 6 }; });
    // open air
    const L = Math.floor(ac.sampleRate * 3.4), ir = ac.createBuffer(2, L, ac.sampleRate); for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); let lp = 0; for (let i = 0; i < L; i++) { const k = i / L; lp += (rnd() * 2 - 1 - lp) * (.65 - .5 * k); d[i] = lp * Math.pow(1 - k, 3) * (i < 900 ? i / 900 : 1); } }
    N.rev = node('Convolver', { buffer: ir }); const rg = gain(.5); chain(N.rev, rg, master);
    N.hush = gain(); chain(run(N.pink), band('lowpass', 260, .4), N.hush, master); N.beds = []; ground(); setOn(on);
  }
  function ground() { if (!N) return; for (const b of N.beds) b.src.forEach((s) => s.stop()); N.beds = (place?.beds ?? []).map(([kind, x, y, z, lv, size]) => { const g = gain(), far = band('lowpass', 2000, .3), p = pan(0), src = []; if (kind === 'water') { const s = run(N.pink), s2 = run(N.white); src.push(s, s2); chain(s, band('lowpass', 900, .3), far); chain(s2, band('bandpass', 1900, .4), gain(.16), far); }
      else for (const [f, q, a] of [[330, 1.6, .9], [610, 2.2, .7], [1150, 2.4, .32]]) { const s = run(N.pink2), m = gain(.5), lfo = node('Oscillator', { type: 'triangle', frequency: 2.3 + rnd() * 2.6 }), lg = gain(.3), l2 = node('Oscillator', { type: 'sine', frequency: .31 + rnd() * .5 }), g2 = gain(.2); chain(s, band('bandpass', f, q), m, gain(a), far); chain(lfo, lg, m.gain); chain(l2, g2, m.gain); lfo.start(); l2.start(); src.push(s, lfo, l2); }      // many voices, no words
      chain(far, g, p, master); return { x, y, z, lv: lv * (kind === 'water' ? 1 : .55), size, g, far, p, src }; }); }
  const setOn = (v) => { on = v; if (master) ramp(master.gain, on ? .9 : 0, .3); };
  // how a sound at a place reaches the ear
  function reach(x, y, z, size = 60) { const dx = x - ear.x, dy = y - ear.y, dz = z - ear.z, d = hyp(dx, dy, dz) || 1; return { d, late: d / 343, lv: size / (size + d), dull: 300 + 9000 * Math.exp(-d / 420), pan: clamp((dx * ear.rx + dz * ear.rz) / d, -1, 1) * .85 }; }
  function send(R, wet) { const f = band('lowpass', R.dull, .3), p = pan(R.pan); f.connect(p); p.connect(master); if (wet) { const w = gain(wet); chain(p, w, N.rev); } return f; }
  const hit = (out, at, freq, lv, dec) => { const o = node('Oscillator', { frequency: freq }), g = gain(0); g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(lv, at + .0015); g.gain.exponentialRampToValueAtTime(1e-5, at + dec); chain(o, g, out); o.start(at); o.stop(at + dec + .02); };
  const puff = (out, at, freq, q, lv, dec, type = 'bandpass') => { const s = node('BufferSource', { buffer: N.white }), g = gain(0); g.gain.setValueAtTime(lv, at); g.gain.exponentialRampToValueAtTime(1e-5, at + dec); chain(s, band(type, freq, q), g, out); s.start(at, rnd() * 4, dec + .02); };

  function creak(force, side) {            // stick-slip in a wooden joint: small knocks that speed up or slow down, through the body of a pole
    const t = ac.currentTime + rnd() * .03, n = 6 + (rnd() * 16 | 0), f0 = 115 + rnd() * 170, out = pan(side * .6), bend = rnd() < .5 ? .97 : 1.035; let at = t, gap = .016 + rnd() * .03; out.connect(master);
    const body = [[2.3, 9], [5.1, 12], [8.7, 10]].map(([r, q], i) => { const b = band('bandpass', f0 * r, q); chain(b, gain([1, .6, .25][i]), out); return b; });
    for (let i = 0; i < n; i++) { at += gap * (.8 + rnd() * .4); gap *= bend; const s = node('BufferSource', { buffer: N.white }), g = gain(0); g.gain.setValueAtTime(force * (.2 + rnd() * .6) * Math.sin(PI * (i + 1) / (n + 1)), at); g.gain.exponentialRampToValueAtTime(1e-4, at + .012); s.connect(g); for (const b of body) g.connect(b); s.start(at, rnd() * 4, .02); }
  }
  function tread(force, side) { const t = ac.currentTime, p = pan(side * .4); p.connect(master); puff(p, t, 260, .6, force * .5, .13, 'lowpass'); hit(p, t, 72 + rnd() * 10, force * .55, .2); }
  function bell(b, lv) { const [, x, y, z, f, big] = b, R = reach(x, y, z, 130), out = send(R, .5), n = 4 + (rnd() * 7 | 0), gap = 1.5 + 1.1 * big; for (let h = 0; h < n; h++) { const at = ac.currentTime + R.late + h * gap * (1 + (rnd() - .5) * .03), k = 3.6 * lv * R.lv * big * (.75 + rnd() * .25); for (const [r, a, d] of [[.5, .55, 9], [1, 1, 5.5], [1.183, .6, 4], [1.506, .4, 3], [2, .75, 2.6], [2.51, .22, 1.5], [2.66, .25, 1.3], [3.01, .2, 1], [4.17, .16, .6]]) { hit(out, at, f * 2 * r, k * a * .1, d * (.6 + .4 * big)); hit(out, at, f * 2 * r * 1.0017, k * a * .06, d * (.6 + .4 * big)); } } }
  function labour(w) { const [kind, x, y, z] = w, R = reach(x, y, z, 40), lv = R.lv * .5; if (lv < .012) return; const out = send(R, .35), n = 4 + (rnd() * 9 | 0), f = kind === 'iron' ? 1750 + rnd() * 500 : kind === 'stone' ? 2500 + rnd() * 900 : 420 + rnd() * 160; let at = ac.currentTime + R.late; for (let i = 0; i < n; i++) { const k = lv * (.5 + rnd() * .5); if (kind === 'iron') for (const [r, d] of [[1, .5], [2.31, .32], [3.87, .2]]) hit(out, at, f * r, k * .16 / r, d); else if (kind === 'stone') { hit(out, at, f, k * .1, .05); puff(out, at, f * 1.3, 3, k * .3, .03); } else { hit(out, at, f, k * .2, .07); puff(out, at, 800, 1, k * .35, .04); } at += (kind === 'iron' ? .62 : kind === 'stone' ? .36 : .48) * (.85 + rnd() * .3); } }
  function swift(c) { const R = c ? reach(c.position.x, c.position.y, c.position.z, 9) : { d: 60, late: .17, lv: .1 + rnd() * .08, dull: 7000, pan: rnd() * 1.6 - .8 }, out = send(R, .2), t = ac.currentTime + R.late, d = .5 + rnd() * .5, f = 5200 + rnd() * 700; for (const k of [1, 1.034]) { const o = node('Oscillator', { type: 'triangle' }), g = gain(0), v = node('Oscillator', { type: 'sine', frequency: 88 + rnd() * 20 }), vg = gain(260); chain(v, vg, o.frequency); o.frequency.setValueAtTime(f * k * .94, t); o.frequency.linearRampToValueAtTime(f * k * 1.05, t + d * .35); o.frequency.linearRampToValueAtTime(f * k * .9, t + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(R.lv * .05, t + d * .3); g.gain.linearRampToValueAtTime(0, t + d); chain(o, g, out); o.start(t); v.start(t); o.stop(t + d); v.stop(t + d); } }

  function update(s, dt, info = {}) {
    if (!ac || !N || (!context && ac.state !== 'running') || !on || !(dt > 0)) return; clock += dt; const t = clock, own = info.view === 'gopro' ? 1 : .42, cam = info.camera, e = cam?.matrixWorld?.elements;
    if (e) { ear.x = e[12]; ear.y = e[13]; ear.z = e[14]; ear.rx = e[0]; ear.rz = e[2]; ear.fx = -e[8]; ear.fz = -e[10]; } else { ear.x = s.pos.x; ear.y = s.pos.y; ear.z = s.pos.z; ear.rx = Math.cos(s.heading || 0); ear.rz = Math.sin(s.heading || 0); }
    // the air as it meets the head
    const v = s.airspeed || 0, q = v / 12, ax = s.vel ? s.vel.x - (s.wind?.x || 0) : 0, az = s.vel ? s.vel.z - (s.wind?.z || 0) : -1, al = hyp(ax, az) || 1, across = (ax * ear.rx + az * ear.rz) / al, puffy = clamp((s.gust || 0) * 1.6, 0, 1), dv = clamp((v - last.v) / dt / 4, -1, 1); last.v = v;
    for (const E of N.ears) { const face = clamp(.62 + .5 * across * E.side, .15, 1.15), slow = 1 + .16 * Math.sin(t * .53 + E.side) * Math.sin(t * .21 + 2) + .11 * Math.sin(t * 1.27 + E.side * 2) + .07 * Math.sin(t * 3.1 + E.side * 4) + .3 * puffy + .12 * dv, k = own * face * slow;      // the ear turned to the wind hears more of it, and brighter
      ramp(E.g.gain, .34 * k * Math.pow(q, 2.1)); ramp(E.low.frequency, 140 + 300 * q * face); ramp(E.h.gain, .05 * k * Math.pow(q, 3)); ramp(E.hi.frequency, 600 + 800 * q); ramp(E.b.gain, own * (.05 * q * q + .5 * puffy * q) * face, .05); }
    for (const c of N.cords) { const f = clamp(.2 * v / c.d, 60, 3000); ramp(c.f.frequency, f, .08); ramp(c.f2.frequency, f, .08); ramp(c.g.gain, own * .085 * clamp((v - 9) / 9, 0, 1.4) ** 1.6 * (.7 + .3 * Math.sin(t * (1.1 + c.d * 90)))); }
    // linen and wings
    let load = 0; for (const W of N.wings) { const w = s.wing?.[W.side < 0 ? 'L' : 'R']; let l = 0; for (const st of w?.stations || []) l += Math.abs(st.load || 0); load += l; const r = l / 1100, rate = Math.abs(w?.flapRate || 0), slack = clamp(.75 - r, 0, 1) + (s.stall || 0) * .8 + clamp(q - 1.7, 0, 1); W.ph += dt * (5 + 7 * q) * 2 * PI;
      ramp(W.g.gain, (.5 * own + .2) * .3 * Math.pow(rate, 1.5) * clamp(r, .3, 1.6), .06); ramp(W.f.frequency, 170 + 380 * rate, .06); ramp(W.cg.gain, own * .07 * clamp(r, 0, 2) * q); ramp(W.fg.gain, own * .05 * slack * q * (.55 + .45 * Math.sin(W.ph) * Math.sin(W.ph * .37)), .012); }
    // timber: speaks when the load changes, not by itself
    const rel = load / 2200, dl = Math.abs(rel - last.rel) / dt; last.rel += (rel - last.rel) * Math.min(1, dt * 6); last.creak -= dt * (.35 + dl * .5 + 1.2 * (s.creak || 0)); if (last.creak < 0) { creak(own * .055 * clamp(.4 + dl * .3 + (s.creak || 0), 0, 1.3), rnd() * 2 - 1); last.creak = .5 + rnd() * 2.2; }
    const ph = s.strokePhase || 0; if ((s.flap || 0) > .05 && Math.floor(ph * 2) !== Math.floor(last.stroke * 2)) { tread(own * .11 * s.flap, ph % 1 < .5 ? -1 : 1); creak(own * .035 * s.flap, ph % 1 < .5 ? -.5 : .5); } last.stroke = ph;
    // the city
    const agl = info.agl ?? s.agl ?? 100, low = clamp(1 - agl / 420, 0, 1), awake = time === 'night' ? .12 : time === 'dawn' ? .5 : 1; ramp(N.hush.gain, .035 * low, .4);
    for (const b of N.beds) { const R = reach(b.x, b.y, b.z, b.size); ramp(b.g.gain, b.lv * R.lv ** 1.25 * (b.src.length === 2 ? 1 : awake) * .5, .2); ramp(b.far.frequency, R.dull, .2); ramp(b.p.pan, R.pan, .15); }
    if (place) { last.bell -= dt; last.work -= dt; if (last.bell < 0) { const B = place.bells, b = B[rnd() * B.length | 0]; bell(b, time === 'night' ? .5 : 1); if (rnd() < .5) bell(B[rnd() * B.length | 0], .8); last.bell = 34 + rnd() * 60; } if (last.work < 0 && awake > .3) { let best = null, w = -1; for (const p of place.work) { const k = reach(p[1], p[2], p[3], 40).lv * (.4 + rnd()); if (k > w) { w = k; best = p; } } labour(best); last.work = 3.5 + rnd() * 7; } }
    if (info.calls) for (const c of info.calls) { if (c.kind === 'swift') swift(c); } else { last.bird -= dt; if (last.bird < 0 && time !== 'night' && low > 0) { swift(null); last.bird = 6 + rnd() * 12; } }
  }
  if (context) build();
  return { start() { if (ac) { ac.resume?.(); return; } const AC = globalThis.AudioContext || globalThis.webkitAudioContext; if (!AC) return; ac = new AC(); build(); }, setOn, setPlace(c, t) { time = t; const p = c === 'florence' ? FLORENCE : null; if (p !== place) { place = p; ground(); } }, suspend() { ac?.suspend(); }, resume() { ac?.resume(); }, update };
}
