// Seventeen low flights along real streets, many of them from a wide street into one that narrows: does the lift gust come early and smoothly enough?   node tools/flight/narrow.mjs [-v] [part of a name]
// Same ground, roofs, walls and counting as low.mjs. The pilot holds the line between two points gently. FREE=1: hands off the bar. Streets and widths: docs/GEO.md
import fs from 'node:fs'; import zlib from 'node:zlib';
import { createFlight } from '../../src/flight/flight.js'; import { createWind } from '../../src/flight/wind.js'; import { parse, cellHeight, inCell, overhang } from '../../src/world/worker-geo.js'; import { loadLand, ROOT } from './land.mjs';
const L = loadLand(), v = process.argv.includes('-v'), only = process.argv.slice(2).filter((a) => a !== '-v'), dt = 1 / 24, deg = 57.29578;
// one metre grid of all roofs; tall landmarks as boxes
const X0 = -1500, Z0 = -1200, W = 3000, D = 2600, G = new Float32Array(W * D), d = `${ROOT}/data/florence/tiles`, I = JSON.parse(fs.readFileSync(d + '/index.json')), blob = fs.readFileSync(d + '/buildings.bin');
for (let j = 0; j < D; j++) for (let i = 0; i < W; i++) G[j * W + i] = L.heightAt(X0 + i + .5, Z0 + j + .5); const land = G.slice(), body = new Uint8Array(W * D);      // body: 1 where a wall stands below, 0 where only the eaves reach out
const put = (x0, z0, x1, z1, f, solid = true) => { for (let j = Math.max(0, Math.floor(z0 - Z0)); j <= Math.min(D - 1, z1 - Z0); j++) for (let i = Math.max(0, Math.floor(x0 - X0)); i <= Math.min(W - 1, x1 - X0); i++) { const y = f(X0 + i + .5, Z0 + j + .5); if (y > G[j * W + i]) G[j * W + i] = y; if (solid && y > -1e8) body[j * W + i] = 1; } };
for (const t of I.tiles) for (const r of parse(new Uint8Array(zlib.gunzipSync(blob.subarray(t.at, t.at + t.size))).buffer, (t.i + .5) * I.tile, (t.j + .5) * I.tile)) { const o = overhang(r), q = r.box, on = (out) => (x, z) => { let y = -1e9; for (const C of r.cells) if (inCell(C, x, z, 0, out)) y = Math.max(y, r.y + (r.flat ? r.H + 1.1 : cellHeight(r, C, x, z))); return y; }; put(q[0] - 2, q[1] - 2, q[2] + 2, q[3] + 2, on(o), false); put(...q, on(0)); }
const disc = (x, z, r, h) => put(x - r, z - r, x + r, z + r, (a, b) => Math.hypot(a - x, b - z) < r ? 50 + h : -1e9); disc(0, 0, 27, 90); disc(0, 0, 12, 112); put(-85, -22, 0, 22, () => 92); put(-90, 25, -75, 40, () => 135); put(40, 330, 52, 342, () => 144);
const at = (A, x, z) => { const i = Math.floor(x - X0), j = Math.floor(z - Z0); return i < 0 || j < 0 || i >= W || j >= D ? L.heightAt(x, z) : A[j * W + i]; }, heightAt = (x, z, y) => { const g = at(G, x, z), l = at(land, x, z); return g > l + .5 && (y === undefined || y > g - .6 || at(body, x, z) === 1) ? g : L.heightAt(x, z); };
const hit = (p, r) => { const c = heightAt(p.x, p.z, p.y), g = L.heightAt(p.x, p.z); if (c + r > p.y) return { depth: Math.min(2, c + r - p.y), normal: { x: 0, y: 1, z: 0 }, kind: c > g + .5 ? 'roof' : 'ground' }; let b = null; for (let k = 0; k < 8; k++) { const ca = Math.cos(k * Math.PI / 4), sa = Math.sin(k * Math.PI / 4); for (let q = r * .25; q <= r; q += r * .25) if (heightAt(p.x + ca * q, p.z + sa * q, p.y) > p.y) { if (!b || r - q + .05 > b.depth) b = { depth: r - q + .05, normal: { x: -ca, y: 0, z: -sa }, kind: 'wall' }; break; } } return b; };
const out = []; function fly(name, start, pilot, T = 30) {
  const f = createFlight({ heightAt, hit, windField: createWind({ heightAt: L.heightAt, city: 'florence', sun: [.3, .75, .55] }), cloth: false, edge: true }), s = f.state; f.reset(start); let R = { name, low: 99, brush: 0, bumps: 0, ground: 0, gust: 0, g: [9, -9], bank: 0, rise: 0, street: 0, below: 0, faded: 0, first: null }, was = false, t = 0, y0 = 0;
  for (; t < T; t += dt) { f.step(dt, pilot(s, t, f) || {}); const o = f.low.out, on = f.pilot.s.danger > .3, a = s.com.y - L.heightAt(s.com.x, s.com.z), over = s.com.y - heightAt(s.com.x, s.com.z); R.low = Math.min(R.low, over); if (a < 12 && a - over < 1) R.street += dt; if (over < 6) R.below += dt; if (s.bump > .3) { if (t - (R.lb ?? -9) > .6) R.brush++; (R.at ??= []).push([t.toFixed(1), s.com.x.toFixed(0), s.com.z.toFixed(0), a.toFixed(1), s.bump.toFixed(1), o.margin.toFixed(1), (o.lane ?? 9).toFixed(1), (o.way*deg).toFixed(0), o.f.toFixed(1), s.vario?.toFixed(1), (s.bank*deg).toFixed(0)].join(' ')); R.lb = t; R.bumps++; R.hard = Math.max(R.hard || 0, s.bump); } R.slow = Math.min(R.slow ?? 99, s.airspeed); if (s.grounded) R.ground += dt; R.faded = Math.max(R.faded, s.fade || 0); R.g[0] = Math.min(R.g[0], s.gLoad); R.g[1] = Math.max(R.g[1], s.gLoad); R.bank = Math.max(R.bank, Math.abs(s.bank) * deg);
    if (on && !was) { R.gust++; y0 = s.com.y; R.first ??= t; } if (R.gust && (on || o.f > .1)) R.rise = Math.max(R.rise, s.com.y - y0); was = on; if (v && Math.round(t / dt) % 6 === 0) console.log(s.com.x.toFixed(0), s.com.z.toFixed(0), 'hd', (s.heading * deg).toFixed(0), t.toFixed(1), 'agl', a.toFixed(1), 'over', over.toFixed(1), 'V', s.airspeed.toFixed(1), 'vy', s.vario?.toFixed(1), 'm', o.margin.toFixed(1), 'lane', (o.lane ?? 0).toFixed(1), 'way', (o.way * deg).toFixed(0), 'f', o.f.toFixed(2), 'lift', o.lift.toFixed(1), 'keep', o.keep.toFixed(2), 'st', o.street.toFixed(2), 'bank', (s.bank * deg).toFixed(0), 'g', s.gLoad.toFixed(2), 'bump', s.bump.toFixed(1)); }
  out.push(R); if (R.at) console.log('   ', R.at.join(' | ')); console.log(name.padEnd(16), 'lowest', R.low.toFixed(1).padStart(5), ' street s', R.street.toFixed(0).padStart(3), ' under 6 m s', R.below.toFixed(0).padStart(3), ' gusts', R.gust, ' first', R.first?.toFixed(1) ?? '-', ' rise', R.rise.toFixed(0).padStart(3), ' g', R.g.map((q) => q.toFixed(1)).join('..'), ' bank', R.bank.toFixed(0), ' knocks', R.brush, ' hardest', (R.hard || 0).toFixed(1), ' slowest', R.slow.toFixed(1), ' ground', R.ground.toFixed(1), R.faded > .5 ? 'RESCUED' : ''); return R; }
const H = (x, z, h) => L.heightAt(x, z) + h;

// name, from [x, z], to [x, z], seconds
const LIST = [
  ['Larga N', [-14, -188], [169, -517], 26],
  ['Larga S to Martelli', [150, -480], [-20, -190], 40],
  ['Ginori-SGallo N', [49, -510], [173, -731], 20],
  ['Ognissanti W', [-660, 220], [-842, 61], 20],
  ['Ognissanti E', [-1052, -133], [-852, 53], 34],
  ['Tornabuoni N narrow', [-425, 370], [-379, 174], 32],
  ['Tornabuoni S', [-379, 174], [-433, 399], 20],
  ['Scala NW', [-611, -50], [-769, -205], 18],
  ['Agnolo E', [484, 264], [691, 319], 18],
  ['Agnolo W', [691, 319], [484, 264], 28],
  ['Croce E', [386, 432], [574, 496], 16],
  ['Lung.Soderini W', [-500, 500], [-1204, 159], 30],
  ['Lung.Grazie E', [244, 695], [483, 719], 18],
  ['Calzaiuoli N narr', [-58, 321], [-54, 175], 26],
  ['PorSMaria N', [-218, 530], [-198, 505], 20],
  ['Proconsolo N', [154, 182], [146, 58], 18],
  ['Cerretani W', [-130, -42], [-250, -37], 20]];
for (const [name, a, b, T, h] of LIST.filter((l) => !only.length || only.some((o) => l[0].toLowerCase().includes(o.toLowerCase())))) { const hd = Math.atan2(b[0] - a[0], -(b[1] - a[1])), x = a[0], z = a[1];
  fly(name, { x, z, y: H(x, z, h ?? 5), heading: hd }, (S) => { if (process.env.FREE) return {}; const ux = Math.sin(hd), uz = -Math.cos(hd), off = (S.com.x - x) * -uz + (S.com.z - z) * ux, want = hd - Math.max(-.25, Math.min(.25, off * .05)); return { roll: Math.max(-.7, Math.min(.7, 1.6 * Math.atan2(Math.sin(want - S.heading), Math.cos(want - S.heading)))) }; }, T ?? 22); }
console.log('hard>3', out.filter((r) => r.hard > 3).length, ' sum of hardest', out.reduce((a, r) => a + (r.hard || 0), 0).toFixed(0), ' flights with knocks', out.filter((r) => r.brush).length);
const sum = (f) => out.reduce((a, r) => a + f(r), 0); console.log('flights', out.length, ' knocks', sum((r) => r.brush), ' ground s', sum((r) => r.ground).toFixed(1), ' rescued', sum((r) => r.faded > .5 ? 1 : 0), ' max g', Math.max(...out.map((r) => r.g[1])).toFixed(1));
