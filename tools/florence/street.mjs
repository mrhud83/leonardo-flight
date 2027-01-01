// node tools/florence/street.mjs [x z heading length]  : dresses the streets for Monday 14 April 1505 (docs/STREET_LIFE.md). Without numbers the whole city inside the walls.
// Writes data/florence/landmarks/dress.json (what to draw: { kinds, src, rows: [kind, x, y, z, turn, size, dye] }, world metres, sorted by place) and
// street.json (for the crowd: { things: [[kind, x, z, turn, halfWidth, halfDepth, height]], places: [[role, x, z, turn, height]] }).
// Everything follows from the seeds of the houses, so the same city always gets the same street.
import fs from 'node:fs'; import { fronts, heightAt, classAt, bend, hash3, h01, rd, js, unzip } from './walls.mjs';
const OUT = new URL('../../data/florence/landmarks/', import.meta.url).pathname, A = process.argv.slice(2).map(Number), test = A.length >= 4, mix = (a, b, t) => a + (b - a) * t;
const SIZE = JSON.parse(fs.readFileSync(OUT + 'street/size.json')), NV = {}; for (const k of Object.keys(SIZE)) { const [n, v] = k.split('.'); NV[n] = Math.max(NV[n] ?? 0, +v + 1); }
const WJ = js('streets/wall.json'), WD = (() => { const u = unzip(rd('streets/wall.bin')), o = new Uint8Array(WJ.w * WJ.h); for (let j = 0; j < WJ.h; j++) { let p = 0; for (let i = j * WJ.w; i < (j + 1) * WJ.w; i++) o[i] = p = (p + u[i]) & 255; } return o; })(), wallDist = (x, z) => { const i = Math.floor((x - WJ.box[0]) / WJ.box[2] * WJ.w), j = Math.floor((z - WJ.box[1]) / WJ.box[3] * WJ.h); return i < 0 || j < 0 || i >= WJ.w || j >= WJ.h ? 0 : WD[j * WJ.w + i] / 32; };
// ---- streets: what was made and sold where (letters as in STREET_LIFE.md), busy 0..1, wool hung to dry 0..1, noble = quiet palace street
const MIXED = 'bread greens shoes wine pots wood iron cloth wool baskets candles cheese leather'.split(' ');
const S = (trades, busy, dry, noble = 0, src = 'E') => ({ trades: trades.split(' '), busy, dry, noble, src });
const STREETS = [
  [/^Calimala$|Calimaruzza/, S('cloth cloth cloth wool', .9, .35, 0, 'G')], [/Por Santa Maria/, S('cloth cloth candles leather', .95, .30, 0, 'G')], [/Vacchereccia/, S('iron leather cloth', .8, .15, 0, 'G')],
  [/Calzaiuoli/, S('cheese shoes cheese cloth spices shoes', .95, .25, 0, 'G')], [/Pellicceria|Porta Rossa/, S('leather cloth shoes spices', .85, .25, 0, 'G')], [/Via degli Strozzi|Ferrivecchi/, S('iron iron iron wood', .9, .25, 0, 'G')],
  [/Speziali/, S('spices spices candles bread', .95, .2, 0, 'G')], [/Arte della Lana|Orsanmichele|Lamberti/, S('wool cloth iron wool', .85, .5, 0, 'G')], [/Cimatori|Condotta|Tavolini|Cerchi|dello Studio|Cardatori/, S('wool cloth spices bread shoes', .8, .6, 0, 'G')],
  [/Corso dei Tintori|Vagellai|Mosca|Saponai|Neri/, S('wool wool pots wine', .75, .95, 0, 'G')], [/Caldaie|Tessitori|Serumido|Campuccio|Leone|Chiesa|Serragli|Ardiglione|Camaldoli/, S('wool wool greens bread', .55, .9, 0, 'G')],
  [/Cardatori|Fibbiai|Alfani|San Zanobi|San Gallo|Mandorlo|Santa Reparata|Guelfa|Taddea|Panicale/, S('wool bread greens wood shoes', .6, .6)], [/Borgo San Lorenzo|Borgo San Iacopo|Borgo la Noce|Ariento|Sant'Antonino/, S('greens cheese bread pots baskets wine', .9, .35)],
  [/Borgo San Frediano|Borgo la Croce|Pietrapiana|Via Romana|San Niccol/, S('greens baskets bread iron pots leather', .8, .5)], [/Tornabuoni|degli Albizi|Via Maggio|Santo Spirito|Proconsolo|Borgo Santi Apostoli|dei Bardi|Ghibellina|Ginori|Pandolfini/, S('cloth spices leather shoes bread', .5, .12, 1)],
  [/Camillo Cavour|Martelli/, S('bread leather shoes wine wood greens cloth candles iron', .85, .30, .35)], [/dei Servi|Ricasoli/, S('bread candles shoes wood wool spices', .75, .30, .2)], [/Chiasso|Vicolo|Volta/, S('greens bread wine', .45, .6)],
  [/Terme|Campidoglio|Brunelleschi|Vecchietti|Pecori|Tosinghi|Medici|Via Roma$|Repubblica/, S('greens cheese pots baskets leather wine cloth', .95, .3, 0, 'G')],
].map(([r, s]) => [r, s]), PLAIN = S(MIXED.join(' '), .5, .35);
const LINES = fs.existsSync('/home/user/data/florence/streets_named.json') ? JSON.parse(fs.readFileSync('/home/user/data/florence/streets_named.json')) : {}, GRID = new Map(), CELL = 40;
for (const [name, ls] of Object.entries(LINES)) for (const l of ls) for (let i = 0; i + 1 < l.length; i++) { const [a, b] = [l[i], l[i + 1]]; for (let u = Math.floor((Math.min(a[0], b[0]) - 20) / CELL); u <= Math.floor((Math.max(a[0], b[0]) + 20) / CELL); u++) for (let v = Math.floor((Math.min(a[1], b[1]) - 20) / CELL); v <= Math.floor((Math.max(a[1], b[1]) + 20) / CELL); v++) { const k = u + ',' + v; if (!GRID.has(k)) GRID.set(k, []); GRID.get(k).push([name, a, b]); } }
// the street a front looks on: the nearest named line that runs along it
function streetOf(x, z, rx, rz) { let best = '', bd = 22; for (const [n, a, b] of GRID.get(Math.floor(x / CELL) + ',' + Math.floor(z / CELL)) || []) { const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / l / l)), d = Math.hypot(a[0] + dx * t - x, a[1] + dz * t - z) + 9 * (1 - Math.abs(dx * rx + dz * rz) / l); if (d < bd) { bd = d; best = n; } } return best; }
const styleOf = (n) => STREETS.find(([r]) => r.test(n))?.[1] ?? PLAIN;
// ---- colours of cloth (albedo against the undyed cloth): natural wool most, then madder, woad, weld, walnut, green, black
const DYE = [[.95, .88, .74], [.84, .74, .58], [.62, .25, .16], [.55, .20, .14], [.27, .36, .47], [.20, .28, .40], [.74, .56, .20], [.36, .25, .17], [.25, .34, .20], [.15, .14, .15], [1.06, 1.0, .88]];
const SRC = { t_: 'G', h_: 'G', s_: 'L', tinflag: 'G', fall: 'G', fallx: 'G', skeins: 'G', wash: 'W', rug: 'G', cage: 'W', herbs: 'E', arms: 'G', leanto: 'W', canopy: 'G', chain: 'G', offering: 'G', barber: 'G', mound: 'G', casks: 'G', logs: 'G', planks: 'G', sacks: 'G', handcart: 'G', tubs: 'G', jars: 'E', heap: 'G', crates: 'E', bales: 'G', work: 'W', bench: 'W', bit: 'G', tools: 'E', coop: 'G', l_: 'G' };
const kinds = [], kid = new Map(), rows = [], things = [], places = [], puddles = []; const kindOf = (k) => { if (!kid.has(k)) { kid.set(k, kinds.length); kinds.push(k); } return kid.get(k); };
const r2 = (v, n = 100) => Math.round(v * n) / n;
class Rng { constructor(s) { this.s = s >>> 0; this.n = 0; } f() { return hash3(this.s, this.n++, 0x3d1) / 4294967296; } r(a, b) { return a + (b - a) * this.f(); } p(q) { return this.f() < q; } of(a) { return a[Math.min(a.length - 1, Math.floor(this.f() * a.length))]; } }
const recent = new Map();      // versions seen last in a street, so that no two equal things come near one another
function version(R, name, kind) { const n = NV[kind] ?? 1, q = recent.get(name + kind) ?? []; let v = Math.floor(R.f() * n); for (let i = 0; i < n && q.includes(v); i++) v = (v + 1) % n; q.push(v); if (q.length > Math.min(3, n - 1)) q.shift(); recent.set(name + kind, q); return v; }

// ---- fronts that look on a street
let walls; if (test) { const [x, z, h, l] = A, d = [Math.sin(h * Math.PI / 180), -Math.cos(h * Math.PI / 180)], X = [x, x + d[0] * l], Z = [z, z + d[1] * l]; walls = fronts(Math.min(...X) - 12, Math.min(...Z) - 12, Math.max(...X) + 12, Math.max(...Z) + 12).walls.filter((w) => { const a = w.x + w.rx * w.L / 2 - x, b = w.z + w.rz * w.L / 2 - z, t = a * d[0] + b * d[1], q = Math.abs(a * d[1] - b * d[0]); return t > -8 && t < l + 8 && q < 13; }); } else walls = fronts(-1700, -1400, 1500, 1750).walls;
const rows0 = [];
for (const w of walls) {
  if (w.L < 1.6 || !w.style) continue; const mx = w.x + w.rx * w.L / 2, mz = w.z + w.rz * w.L / 2; let paved = false; for (const d of [.8, 1.6, 2.6]) { const c = classAt(mx + w.nx * d, mz + w.nz * d); if (c >= 2 && c <= 5) paved = true; } if (!paved) continue;
  let W = 30; for (let d = 1.5; d < 30; d += .5) if (wallDist(mx + w.nx * d, mz + w.nz * d) < .2) { W = d; break; } if (W < 1.6) continue;
  const name = streetOf(mx, mz, w.rx, w.rz); rows0.push({ w, W, name, st: styleOf(name), key: Math.round((mx * .6 + mz * .8) * 10) });
}
rows0.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : a.key - b.key));
// what already stands there (life.json) keeps its place
const LIFE = JSON.parse(fs.readFileSync(OUT + 'life.json')).inst, HALF = { stall: [2, 1.2], stall_big: [2.5, 1.4], cart: [1.1, 3.2], mule: [.8, 1.2], barrels: [.7, .6], wood: [2, .8], well: [1.2, 1.2], dryline: [5.4, .8], rack: [3, .9], vat: [1, 1], tenter: [6, 1] }, stands = [];
for (const [k, v] of Object.entries(LIFE)) { const s = HALF[k.replace(/\d$/, '')]; if (s) for (const r of v) stands.push([r[0], r[1], Math.hypot(...s) + .3, k.replace(/\d$/, ''), r[2], ...s]); }
if (!test) for (const s of stands) things.push([s[3], r2(s[0]), r2(s[1]), r2(s[4]), s[5], s[6], 2]);

const last = {};
for (const { w, W, name, st } of rows0) {
  const R = new Rng(hash3(w.seed, Math.round(w.x * 10) & 65535, Math.round(w.z * 10) & 65535)), turn = Math.atan2(w.nx, w.nz), cob = (x, d, y = 0) => [w.x + w.rx * x + w.nx * d, w.z + w.rz * x + w.nz * d], free = W > 9 ? 1.75 : W > 5.5 ? Math.min(1.35, (W - 3.2) / 2) : W > 3.4 ? .62 : 0, busy = Math.min(1, st.busy * (W < 3.4 ? .35 : W < 5 ? .7 : 1)), old = w.style !== 2, L = w.L, J = w.jetty;
  // a thing on the ground or on the wall. x along the front, d out from it, y null = on the ground
  const put = (kind, x, d = 0, y = null, { dye = null, s = 1, tw = 0, v = null } = {}) => { const k = `${kind}.${v ?? version(R, name, kind)}`, [X, Z] = cob(x, d), B = y === null ? [0, 0, 0] : bend(X, w.y + y, Z, [0, 0, 0]), Y = y === null ? heightAt(X, Z) : w.y + y; if (!SIZE[k]) throw new Error('no part ' + k); rows.push([kindOf(k), r2(X + B[0]), r2(Y + (y === null ? 0 : B[1])), r2(Z + B[2]), r2(turn + tw, 1000), r2(s), dye ?? -1]); return SIZE[k]; };
  const thing = (k, x, B, hh) => { const c = (B[0][0] + B[1][0]) / 2, d = (Math.max(0, B[0][2]) + B[1][2]) / 2, [X, Z] = cob(x + c, d); things.push([k, r2(X), r2(Z), r2(turn, 1000), r2((B[1][0] - B[0][0]) / 2), r2((B[1][2] - Math.max(0, B[0][2])) / 2), r2(hh ?? B[1][1])]); };
  const place = (role, x, d, look = 0, h = 0) => { const [X, Z] = cob(x, d); places.push([role, r2(X), r2(Z), r2(turn + look, 1000), r2(h)]); };
  const open = w.open, low = open.filter((o) => o.floor === 0), door = low.find((o) => o.kind === 'door'), shops = low.filter((o) => o.kind === 'shop'), taken = [];      // taken: [from, to] along the foot of the wall
  const clash = (a, b, m = .12) => a < .15 || b > L - .15 || taken.some(([p, q]) => a - m < q && b + m > p) || stands.some((s) => { for (const t of [a, (a + b) / 2, b]) { const [X, Z] = cob(t, .6); if (Math.hypot(X - s[0], Z - s[1]) < s[2] + .5) return true; } return false; });
  if (door) taken.push([door.x - door.w / 2 - .18, door.x + door.w / 2 + .18]);
  // stone seats and guard stones that the joinery already has (same numbers as materials/kit.js)
  { const c12 = (sd, k) => { const f = [0, 1, 2].map((i) => hash3(sd, k + i * 4099, 0x51)); return (b) => h01(f[b >> 2], b & 3); }, c4 = (sd, k) => { const h = hash3(sd, k, 0x51); return (b) => h01(h, b); };
    if (!old && w.floors > 1) { const r = c4(w.seed, 3); if (r(0) < .6) { let a = .15; const g = low.filter((o) => o.kind === 'door' || o.kind === 'shop').map((o) => [o.x - o.w / 2 - .5, o.x + o.w / 2 + .5]).sort((u, v) => u[0] - v[0]); g.push([L - .15, L]); for (const [u, v] of g) { if (u - a > .8) { taken.push([a, u]); things.push(['seat', ...cob((a + u) / 2, .24).map((q) => r2(q)), r2(turn, 1000), r2((u - a) / 2), .24, .5]); for (let x = a + .5; x < u - .4; x += R.r(.7, 2.4)) if (R.p(.35)) place('sit', x, .30, 0, .50); } a = v; } } }
    else { const h = c12(hash3(w.seed, 61, 7) & 65535, 9), g = low.filter((o) => o.kind !== 'window' || o.y < .7).map((o) => [o.x - o.w / 2 - .4, o.x + o.w / 2 + .4]).sort((u, v) => u[0] - v[0]); g.push([L - .3, L]); if (h(0) < .22) { let a = .3; for (const [u, v] of g) { if (u - a > 1.3) { const w1 = Math.min(u - a, mix(1.1, 2.1, h(1))), x = a + (u - a - w1) * h(2); taken.push([x, x + w1]); things.push(['seat', ...cob(x + w1 / 2, .2).map((q) => r2(q)), r2(turn, 1000), r2(w1 / 2), .2, .47]); if (R.p(.6)) place('sit', x + w1 * R.r(.3, .7), .26, 0, .47); break; } a = v; } } if (h(6) < .24) taken.push(h(7) < .5 ? [0, .35] : [L - .35, L]); } }
  // ---- shops: a trade for each, the same one often next door
  for (const o of shops) {
    let t = last[name]; if (!t || !R.p(.38)) { t = R.of(st.trades); if (t === last[name]) t = R.of(st.trades); } last[name] = t; const wide = o.w / 2, aw = h01(hash3(w.seed, o.bay, 77), 1) < .42;
    if (free < .6) { taken.push([o.x - wide, o.x + wide]); } else {
      const k = `t_${t}`, v = version(R, name, k), B = SIZE[`${k}.${v}`], room = []; for (const s of R.p(.5) ? [1, -1] : [-1, 1]) for (const keep of [.95, .8]) { const x = s > 0 ? o.x - wide + keep - B[0][0] : o.x + wide - keep - B[1][0], a = x + B[0][0], b = x + B[1][0]; if (!clash(a, b, .05)) { room.push([x, a, b, s]); break; } }
      if (room.length && R.p(.35 + busy * .6)) { const [x, a, b, s] = room[0]; put(k, x, 0, null, { v }); thing(k, x, B); taken.push([a, b]); const gate = s > 0 ? o.x - wide + .42 : o.x + wide - .42; place('seller', gate, .12, s * .25, .8); if (B[1][2] + .5 < free + .25) for (const q of [R.r(-.5, .1), R.r(.35, .8)]) if (R.p(.55)) place('buyer', x + q, B[1][2] + .30, Math.PI + R.r(-.3, .3), .8); taken.push([gate - .4, gate + .4]); } else { const g = o.x + R.r(-.4, .4); taken.push([g - .48, g + .48]); place('seller', o.x + R.r(-.4, .4), .15, 0, .9); }
      if (R.p(.5)) put(t === 'wood' ? 'l_chips' : t === 'greens' ? 'l_leaves' : R.of(['l_straw', 'l_rags', 'l_leaves']), o.x + R.r(-.8, .8), R.r(.1, .5)); }
    const H = { cheese: 'ham', greens: 'garlic', shoes: 'shoes', iron: 'pans', wool: 'skein', candles: 'candles', wood: 'baskets', baskets: 'baskets', leather: 'straps', cloth: 'cloth', wine: 'garlic', bread: 'baskets', pots: 'rope', spices: 'candles' }[t]; put('h_' + H, o.x, .02, Math.min(o.h - .12, o.arch ? o.h - o.w * .32 : o.h) - .02, { s: Math.min(1, o.w / 1.85) });
    // a roof or cloth over the front where the joinery has none
    const head = J ? J.y : (open.find((q) => q.floor === 1)?.y ?? 4.4); if (!aw && o.arch && !J && free > 1 && head > 3.55 && R.p(.55)) { const k2 = R.p(.45) ? 'leanto' : 'canopy'; if (k2 === 'canopy' || head > 3.7) put(k2, Math.max(1.4, Math.min(L - 1.4, o.x)), .0, k2 === 'canopy' ? 3.15 : 3.02, { s: 1 }); }
    // sign boards
    if (R.p(.28 + .3 * busy) && !J) { const s = { spices: ['mortar', 'star', 'moon'], shoes: ['boot'], cloth: ['shears', 'lion'], iron: ['key'], cheese: ['hen'], greens: ['hen'] }[t] ?? ['lion', 'stag', 'unicorn', 'wolf', 'moon', 'camel', 'star'], x = o.x + (R.p(.5) ? 1 : -1) * (wide + .48); if (x > .2 && x < L - .2 && head > 3.3) put(t === 'spices' && R.p(.5) ? 'tinflag' : 's_' + R.of(s), x, .01, Math.min(head - .12, 3.55), t === 'spices' ? {} : { v: 0 }); }
  }
  // ---- groups along the foot of the wall, with gaps
  if (free >= .55) {
    const noble = st.noble > R.f() || !old, tall = new Set(['planks', 'work', 'barber', 'tools']), deep = free < 1, pool = noble ? ['bench', 'bench', 'tools', 'jars', 'mound', 'logs'] : deep ? ['heap', 'sacks', 'jars', 'tools', 'bench', 'crates', 'mound', 'bales'] : ['sacks', 'heap', 'crates', 'planks', 'jars', 'tubs', 'handcart', 'bench', 'work', 'tools', 'mound', 'casks', 'logs', 'bales', 'coop', 'casks', 'barber', 'heap', 'work'];
    const want = Math.round(L / mix(7.5, 2.5, busy) + R.f() - .5); let got = 0; for (let i = 0; i < 44 && got < want; i++) {
      let k = i > 14 ? 'bit' : R.of(pool); if (noble && k === 'bit' && !R.p(.3)) continue; if (st.dry > .8 && R.p(.3)) k = 'tubs'; if (k === 'barber' && !R.p(.35)) continue; const v = version(R, name, k), B = SIZE[`${k}.${v}`], dep = B[1][2]; if (dep > free + .05) continue; const wd = B[1][0] - B[0][0]; if (wd > L - .4) continue; const x = R.r(.2, L - .2 - wd) - B[0][0], a = x + B[0][0], b = x + B[1][0];
      if (clash(a, b, R.r(.1, i > 24 ? .2 : .7))) continue; if (B[1][1] > 1.5 && open.some((o) => o.floor === 0 && o.kind === 'window' && a < o.x + o.w / 2 && b > o.x - o.w / 2)) continue;
      const long = taken.filter(([p, q]) => q > a - 8 && p < b + 8).reduce((u, [p, q]) => u + q - p, 0) + wd; if (long > 15) continue;      // a gap for people to step aside
      put(k, x, 0, null, { v, tw: 0 }); thing(k, x, B); taken.push([a, b]); got++;
      if (k === 'barber') { const s = v % 2 ? 1 : -1; place('barber', x - .35 * s, .80 + .15, s * (.5 + .3 * v), .46); } if (k === 'bench') { for (const q of v === 0 ? [-.45, .05] : v === 1 ? [-.1, .85] : [.1, .5]) if (R.p(.6)) place('sit', x + q, .30, 0, .43); } if (k === 'work') place('work', x + (v === 1 ? .1 : 0), v === 3 ? .5 : v === 2 ? 1.15 : .95, v === 3 ? 0 : Math.PI, v === 3 ? .42 : .85); if (k === 'coop') place('coop', x + (v === 2 ? -.45 : 0), .36, 0, .48);
      if (R.p(.75)) put({ work: 'l_chips', planks: 'l_chips', logs: 'l_chips', heap: 'l_leaves', coop: 'l_straw', bales: 'l_rags' }[k] ?? 'l_straw', x + R.r(-.6, .9), R.r(.2, .7));
      if (k === 'tubs' || (k === 'mound' && R.p(.4))) puddles.push([...cob(x + .3, dep + .25).map((q) => r2(q)), r2(R.r(.3, .8))]);      // for the ground's wet places
    }
    // a horse or a mule at the ring; a man leaning, one with a broom
    if (free > 1 && R.p(noble ? .22 : .05 * busy + .03)) for (let i = 0; i < 8; i++) { const x = R.r(1.5, L - 1.5); if (L > 3.2 && !clash(x - 1.25, x + 1.25, .1)) { const s = R.p(.5) ? 1 : -1; place(noble || R.p(.4) ? 'horse' : 'mule', x, .72, s * Math.PI / 2, 1.3); things.push(['animal', ...cob(x, .72).map((q) => r2(q)), r2(turn, 1000), 1.2, .4, 1.5]); taken.push([x - 1.25, x + 1.25]); put('l_dung', x - s * 1.0, .25); put('l_straw', x + s * .6, .1); break; } }
    for (let i = 0; i < 3; i++) { const x = R.r(.4, L - .4); if (R.p(.5 * busy + .1) && !clash(x - .3, x + .3, .05)) { place('lean', x, .285, R.r(-.4, .4)); taken.push([x - .3, x + .3]); } } if (door && R.p(.10)) place('sweep', door.x + R.r(-.5, .5), 1.0, R.r(-3, 3));
  } else if (free > 0 && R.p(.3)) put('tools', R.r(.8, Math.max(.9, L - .8)));
  for (let x = R.r(.5, 3); x < L - .6; x += R.r(1.6, 6.5) / (.35 + busy)) put(R.of(['l_straw', 'l_straw', 'l_leaves', 'l_rags', 'l_straw', 'l_chips']), x, R.r(-.25, Math.min(W * .3, 1.6)), null, { s: R.r(.8, 1.3), tw: R.p(.5) ? Math.PI : 0 });
  if (R.p(.16 * busy)) put('l_dung', R.r(.5, L - .5), W * R.r(.2, .45)); if (R.p(.06 * busy)) place(R.of(['dog', 'hen', 'cat', 'hen']), R.r(.6, L - .6), Math.min(W * .35, 2.0), R.r(-3, 3));
  if (!old && R.p(.5)) put('arms', R.p(.5) ? .75 : L - .75, (J?.out ?? 0) + .01, Math.min(w.H * .55, 6.4)); else if (old && w.floors > 2 && R.p(.05)) { const y = J ? J.y - 1 : 4.0; put('arms', door ? door.x : L / 2, .01, y, { s: .7 }); }
  // ---- above: windows
  const up = open.filter((o) => o.kind === 'window' && o.floor > 0), busyW = new Set(), c12 = (sd, k) => { const f = [0, 1, 2].map((i) => hash3(sd, k + i * 4099, 0x51)); return (b) => h01(f[b >> 2], b & 3); };
  for (const o of up) { if (c12(hash3(w.seed, o.bay, o.floor + 50) & 65535, 9)(0) <= .09 || c12(hash3(w.seed, o.bay, o.floor + 130) & 65535, 9)(7) <= .02) busyW.add(o.bay + ',' + o.floor); if (o.shutter !== 3 && o.tone >= .62 && R.p(.10)) { const [X, Z] = cob(o.x, (J && o.floor ? J.out : 0) - .45); places.push(['window', r2(X), r2(Z), r2(turn, 1000), r2(w.y + o.y - .95)]); } }
  const out = (o) => (J && o.y > J.y - .05 ? J.out : 0), least = W > 8 ? 4.1 : 3.3, hung = [];      // hung: bays with a long fall, [from, to, lowest y]
  const covered = (x0, x1, y) => hung.some(([a, b, lo, hi]) => x0 < b && x1 > a && y > lo - .6 && y < hi + .4);
  for (const o of up) if (o.floor >= w.floors - 2 && o.floor >= 1 && !busyW.has(o.bay + ',' + o.floor) && R.p(st.dry * (o.floor === w.floors - 1 ? .52 : .22) * (old ? 1 : .15))) {
    const across = W > 4.6 && R.p(.45), k = across ? 'fallx' : 'fall', y = o.y - (across ? -.05 : .18); let v = version(R, name, k), B = SIZE[`${k}.${v}`]; for (let i = 0; i < 6 && (y + B[0][1] < Math.max(least, across ? 5.2 : 0) || (i < 3 && !old)); i++) { v = (v + 1) % 6; B = SIZE[`${k}.${v}`]; } if (y + B[0][1] < least) continue; const x = o.x + (across ? (R.p(.5) ? 1 : -1) * (o.w / 2 + .16) : 0), a = x + B[0][0], b = x + B[1][0]; if (a < .1 || b > L - .1 || covered(a - .15, b + .15, y)) continue;
    if (B[1][2] > W * .32) continue; hung.push([a, b, y + B[0][1], y]); put(k, x, out(o), y, { v, dye: R.p(.42) ? R.of([0, 1, 10]) : 2 + Math.floor(R.f() * 8) }); busyW.add(o.bay + ',' + o.floor);
  }
  for (const o of up) { if (busyW.has(o.bay + ',' + o.floor) || covered(o.x - .5, o.x + .5, o.y)) continue; const q = R.f(), z = out(o), y = o.y, lane = W < 7 ? 1 : .45;
    if (q < .10 * lane * (old ? 1 : .2) && W > 3.0 && o.shutter !== 3 && y > least - .1 + 1.3) { const B = SIZE['wash.0']; if (1.6 < W * .5) put('wash', o.x + R.r(-.2, .2), z, y + .25, { tw: R.r(-.18, .18) }); }
    else if (q < .10 * lane + .07 * st.dry && y > least + .9) put('skeins', o.x, z, y + .1);
    else if (q < .15) put('rug', o.x + R.r(-.1, .1), z, y, { v: old ? null : 0 }); else if (q < .25 && o.shutter !== 3) put('herbs', o.x, z + .02, y + .01); else if (q < .28) put('cage', o.x + (R.p(.5) ? 1 : -1) * (o.w / 2 + .22), z + .01, y + o.h * .75); }
  // street chains where a front ends at a wide crossing
  if (W > 6 && R.p(.10)) { const [X, Z] = cob(-1.2, 1); if (wallDist(X, Z) > 1.5) put('chain', .25, .03, null, { v: 0 }); }
}
// shrines on corners already in life.json get a lamp and flowers
for (const r of LIFE.shrine || []) if (!test || rows0.some(({ w }) => Math.hypot(w.x - r[0], w.z - r[1]) < 30)) { const y = heightAt(r[0], r[1]) + (r[7] ?? 0) + 2.9; rows.push([kindOf('offering.' + (rows.length & 1)), r2(r[0] + Math.sin(r[2]) * .25), r2(y), r2(r[1] + Math.cos(r[2]) * .25), r2(r[2], 1000), 1, -1]); }
rows.sort((a, b) => Math.floor(a[1] / 32) - Math.floor(b[1] / 32) || Math.floor(a[3] / 32) - Math.floor(b[3] / 32));
const src = kinds.map((k) => SRC[k.split('.')[0]] ?? SRC[k.slice(0, 2)] ?? 'E'), save = (f, o, lists) => fs.writeFileSync(OUT + f, '{' + Object.entries(o).map(([k, v]) => JSON.stringify(k) + ':' + (lists.includes(k) ? '[\n' + v.map((r) => JSON.stringify(r)).join(',\n') + ']' : JSON.stringify(v))).join(',\n') + '}\n');
save('dress.json', { kinds, src, dye: DYE, puddles, rows }, ['rows']); save('street.json', { note: 'metres, world x z (z south); things: kind x z turn halfWidth halfDepth height; places: role x z turn height', things, places }, ['things', 'places']);
const c = {}; for (const r of rows) { const k = kinds[r[0]].split('.')[0]; c[k] = (c[k] || 0) + 1; } const pr = {}; for (const p of places) pr[p[0]] = (pr[p[0]] || 0) + 1; console.log(rows0.length, 'fronts', [...new Set(rows0.map((r) => r.name))].slice(0, 8).join(', '), rows.length, 'rows', things.length, 'things', places.length, 'places'); console.log(JSON.stringify(c)); console.log(JSON.stringify(pr)); for (const f of ['dress.json', 'street.json']) console.log(f, (fs.statSync(OUT + f).size / 1e6).toFixed(2), 'MB');
