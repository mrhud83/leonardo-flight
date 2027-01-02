// ?stats: a small readout for a photograph of the real phone. Nothing of this is loaded without the switch.
// Top lines: how the flight runs now. "Measure": holds the flight for some seconds and times the same picture in several ways, waiting for the chip each time, so that it also tells what a 60 a second screen hides.
const P = WebGL2RenderingContext.prototype, held = new Map(), ids = new WeakMap(), now = {}; let next = 0;
const BYTES = { 0x8058: 4, 0x8C43: 4, 0x881A: 8, 0x8814: 16, 0x8C3A: 4, 0x8C3D: 4, 0x822B: 2, 0x8229: 1, 0x822D: 2, 0x822F: 4, 0x81A6: 4, 0x81A5: 2, 0x8CAC: 4, 0x88F0: 4, 0x822E: 4, 0x8230: 8, 0x9278: 1, 0x9279: 1, 0x9274: .5, 0x9275: .5, 0x93B0: 1, 0x93D0: 1, 0x8E8C: 1, 0x8E8D: 1 };
const key = (o) => { if (!o) return 0; if (!ids.has(o)) ids.set(o, ++next); return ids.get(o); }, after = (n, f) => { const o = P[n]; if (!o) return; P[n] = function (...a) { const r = o.apply(this, a); try { f(a); } catch {} return r; }; };
const mips = (n, w, h) => { let s = 0; for (let i = 0; i < n; i++) s += Math.max(1, w >> i) * Math.max(1, h >> i); return s; }, tex = (t, b) => { const k = key(now['t' + (t >= 0x8515 && t <= 0x851A ? 0x8513 : t)]); if (k) held.set(k, ['t', b]); };
after('bindTexture', (a) => { now['t' + a[0]] = a[1]; }); after('bindBuffer', (a) => { now['b' + a[0]] = a[1]; }); after('bindRenderbuffer', (a) => { now.r = a[1]; });
after('texStorage2D', (a) => tex(a[0], mips(a[1], a[3], a[4]) * (BYTES[a[2]] ?? 4) * (a[0] === 0x8513 ? 6 : 1))); after('texStorage3D', (a) => tex(a[0], mips(a[1], a[3], a[4]) * (BYTES[a[2]] ?? 4) * a[5]));
after('texImage2D', (a) => { if (a[1]) return; const w = a.length > 6 ? a[3] : a[5]?.width ?? 0, h = a.length > 6 ? a[4] : a[5]?.height ?? 0; tex(a[0], w * h * (BYTES[a[2]] ?? 4) * 1.33); });
after('bufferData', (a) => { const k = key(now['b' + a[0]]); if (k) held.set(k, ['b', typeof a[1] === 'number' ? a[1] : a[1]?.byteLength ?? 0]); });
after('renderbufferStorageMultisample', (a) => held.set(key(now.r), ['r', a[1] * a[3] * a[4] * (BYTES[a[2]] ?? 4)])); after('renderbufferStorage', (a) => held.set(key(now.r), ['r', a[2] * a[3] * (BYTES[a[1]] ?? 4)]));
for (const n of ['deleteTexture', 'deleteBuffer', 'deleteRenderbuffer']) after(n, (a) => held.delete(key(a[0])));
const MB = (k) => Math.round([...held.values()].reduce((s, [t, b]) => s + (t === k ? b : 0), 0) / 1e6);

export function createStats({ get, weak, stopped, hold }) {
  const box = document.body.appendChild(document.createElement('div')), text = box.appendChild(document.createElement('pre')), btn = box.appendChild(document.createElement('button')); btn.textContent = 'Measure'; btn.type = 'button';
  Object.assign(box.style, { position: 'fixed', left: '50%', top: 'max(6px, env(safe-area-inset-top))', transform: 'translateX(-50%)', zIndex: 99, color: '#fff', background: '#000a', padding: '5px 8px', borderRadius: '6px', pointerEvents: 'none', width: 'max-content', maxWidth: '96vw' });
  Object.assign(text.style, { margin: 0, font: '11px/1.35 ui-monospace, Menlo, monospace', whiteSpace: 'pre-wrap' }); Object.assign(btn.style, { pointerEvents: 'auto', marginTop: '5px', font: '13px sans-serif', padding: '6px 14px', color: '#111', background: '#f3ead8', border: 0, borderRadius: '5px' });
  const t = [], cpu = [], minute = []; let last = 0, start = 0, shown = 0, screenHz = 0, results = '', peak = 0, seen = 0, gone = 0;
  { const a = []; let p = 0; const f = (x) => { if (p) a.push(x - p); p = x; if (a.length < 40) requestAnimationFrame(f); else screenHz = Math.round(1000 / a.sort((x, y) => x - y)[12]); }; requestAnimationFrame(f); }      // how often this screen asks for a picture at all (30 in low power mode)
  const one = (x) => x.toFixed(1), chip = () => { const gl = get().engine.renderer.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?'; }, os = /OS (\d+[_\d]*) like/.exec(navigator.userAgent)?.[1]?.replace(/_/g, '.'), safari = /Version\/([\d.]+)/.exec(navigator.userAgent)?.[1]; let name = '';
  function write() {
    const G = get(), s = G.engine.stats, a = t.slice(-120), sum = a.reduce((x, y) => x + y, 0), sorted = [...t].sort((x, y) => x - y), secs = Math.round((last - start) / 1000), p = G.flight.state.pos, c = cpu.slice(-120); name ||= chip(); peak = Math.max(peak, MB('t') + MB('b') + MB('r'));
    text.textContent = [`${one(1000 * a.length / sum)} pictures/s   slowest ${Math.round(Math.max(...a))} ms   own work ${one(c.reduce((x, y) => x + y, 0) / c.length)} ms`,
      `since start (${secs} s): 99 of 100 under ${Math.round(sorted[Math.floor(sorted.length * .99)] ?? 0)} ms, ${gone} stops over 100 ms`, `per half minute: ${minute.slice(-8).map((m) => Math.round(m)).join(' ') || '-'}`,
      `draws ${s.bufferWidth}x${s.bufferHeight}, shows ${s.width}x${s.height} (scale ${one(s.scale)})`, `${s.calls} parts, ${one(s.triangles / 1e6)} M triangles`, `chip memory ${MB('t') + MB('b') + MB('r')} MB (pictures ${MB('t')}, shapes ${MB('b')}, other ${MB('r')}), most ${peak}`,
      `level ${G.engine.quality}${weak ? ', lighter ' + weak : ''}${stopped ? ', stopped before: ' + stopped : ''}`, `${innerWidth}x${innerHeight} @${devicePixelRatio}, screen ${screenHz || '?'}/s, ${os ? 'iOS ' + os : ''}${safari ? ' Safari ' + safari : ''} ${name.slice(0, 34)}`, `at ${Math.round(p.x)}, ${Math.round(p.y)}, ${Math.round(p.z)}`, results].filter(Boolean).join('\n');
  }
  const nap = (ms) => new Promise((r) => setTimeout(r, ms));
  btn.onclick = async () => {
    const G = get(), E = G?.engine; if (!G || btn.disabled) return; btn.disabled = true; btn.textContent = 'Measuring, about 15 seconds'; hold(true); await nap(300);
    const R = E.renderer, gl = R.getContext(), { MeshBasicMaterial } = await import('three'), plain = new MeshBasicMaterial({ color: 0x8a7a66 }), dyn = E.dynamic, sc = E.stats.scale, px = new Uint8Array(4); E.dynamic = false; E.tune({ scale: 1 });
    const swap = (re) => { const back = []; E.scene.traverse((o) => { const m = Array.isArray(o.material) ? o.material[0] : o.material; if (o.isMesh && re.test(m?.name || '')) { back.push([o, o.material]); o.material = plain; } }); return () => back.forEach(([o, m]) => { o.material = m; }); }, size = (v) => { E.tune({ scale: v }); return () => E.tune({ scale: 1 }); }, all = () => { E.scene.overrideMaterial = plain; return () => { E.scene.overrideMaterial = null; }; };
    const wait = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }, out = [];
    for (const [n, f] of [['as is', () => () => {}], ['smaller picture', () => size(.5)], ['plain walls', () => swap(/^city-wall/)], ['plain roofs', () => swap(/^city-roof/)], ['plain ground', () => swap(/^city-ground/)], ['all plain', all]]) {
      const back = f(); try { for (let i = 0; i < 3; i++) { E.render(1 / 60); wait(); } await nap(60); let k = 0; const t0 = performance.now(); while (k < 6 || (k < 40 && performance.now() - t0 < 1500)) { E.render(1 / 60); wait(); k++; } out.push(`${n} ${one((performance.now() - t0) / k)}`); } catch (e) { out.push(n + ' failed'); } back(); results = 'ms a picture: ' + out.join(', '); write(); await nap(60);
    }
    E.tune({ scale: sc }); E.dynamic = dyn; plain.dispose(); btn.disabled = false; btn.textContent = 'Measure again'; last = 0; hold(false);
  };
  return { frame(at, ms) { if (last && at > last) { const d = at - last; if (d < 1500) { t.push(d); if (t.length > 20000) t.splice(0, 10000); if (d > 100) gone++; cpu.push(ms); if (cpu.length > 600) cpu.splice(0, 300); } } else start ||= at; last = at; seen++; if (at - (minute.at ?? (minute.at = at)) > 30000) { minute.push(1000 * (seen - (minute.n ?? 0)) / (at - minute.at)); minute.at = at; minute.n = seen; } if (t.length > 20 && at - shown > 1000) { shown = at; write(); } } };
}
