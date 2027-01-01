// node tools/florence/lod.mjs [name ...]  : middle and far levels of the landmarks and the light set of the small parts.
// Reads the GLBs written by make.py and kit.py; every level comes out as ONE mesh (surface number per vertex), see src/world/florence/one.js.
import fs from 'node:fs'; import { execFileSync } from 'node:child_process'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const NPM = '/home/user/data/florence/npm/node_modules/meshoptimizer/', ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), DIR = ROOT + '/data/florence/landmarks/';
const { MeshoptDecoder: D } = await import(NPM + 'meshopt_decoder.mjs'), { MeshoptSimplifier: S } = await import(NPM + 'meshopt_simplifier.js'), { MeshoptEncoder: E } = await import(NPM + 'meshopt_encoder.js');
await Promise.all([D.ready, S.ready, E.ready]);
const { ALBEDO, NAMES } = await import(ROOT + '/src/world/florence/surfaces.js');

const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
export function readGlb(file) {
  const b = fs.readFileSync(file), n = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n), views = J.bufferViews.map((v) => {
    const c = v.extensions?.EXT_meshopt_compression; if (!c) return new Uint8Array(bin.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength)); const o = new Uint8Array(c.count * c.byteStride); D.decodeGltfBuffer(o, c.count, c.byteStride, new Uint8Array(bin.subarray(c.byteOffset || 0, (c.byteOffset || 0) + c.byteLength)), c.mode, c.filter); return o; });
  const get = (i) => { const a = J.accessors[i], T = TYPES[a.componentType], k = SIZE[a.type], v = views[a.bufferView], st = J.bufferViews[a.bufferView].byteStride || k * T.BYTES_PER_ELEMENT, o = new Float64Array(a.count * k), dv = new DataView(v.buffer, v.byteOffset), rd = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType], mx = a.normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[a.componentType] : 1; for (let q = 0; q < a.count; q++) for (let e = 0; e < k; e++) o[q * k + e] = dv[rd]((a.byteOffset || 0) + q * st + e * T.BYTES_PER_ELEMENT, true) / mx; return o; };
  const prims = [], walk = (i, M) => { const nd = J.nodes[i], t = nd.translation || [0, 0, 0], s = nd.scale || [1, 1, 1]; if (nd.rotation || nd.matrix) throw new Error('turned node'); const W = { t: M.t.map((v, q) => v + M.s[q] * t[q]), s: M.s.map((v, q) => v * s[q]) };
    if (nd.mesh !== undefined) for (const p of J.meshes[nd.mesh].primitives) { const P = get(p.attributes.POSITION); for (let q = 0; q < P.length; q++) P[q] = P[q] * W.s[q % 3] + W.t[q % 3]; prims.push({ mat: J.materials[p.material].name, P, N: get(p.attributes.NORMAL), U: p.attributes.TEXCOORD_0 !== undefined ? get(p.attributes.TEXCOORD_0) : null, C: p.attributes.COLOR_0 !== undefined ? get(p.attributes.COLOR_0) : null, ck: p.attributes.COLOR_0 !== undefined ? SIZE[J.accessors[p.attributes.COLOR_0].type] : 0, I: Uint32Array.from(get(p.indices)) }); }
    for (const c of nd.children || []) walk(c, W); };
  for (const r of J.scenes[J.scene || 0].nodes) walk(r, { t: [0, 0, 0], s: [1, 1, 1] }); return prims;
}
export function join(prims, names) {      // -> { n, P f32, A f32 (normal 3, colour 4, uv 2, id 1), I }
  let n = 0, m = 0; for (const p of prims) { n += p.P.length / 3; m += p.I.length; } const P = new Float32Array(n * 3), A = new Float32Array(n * 10), I = new Uint32Array(m); let o = 0, k = 0;
  for (const p of prims) { let id = names.indexOf(p.mat); if (id < 0) id = names.push(p.mat) - 1; const c = p.P.length / 3; P.set(p.P, o * 3); for (let i = 0; i < c; i++) { const a = (o + i) * 10; A[a] = p.N[i * 3]; A[a + 1] = p.N[i * 3 + 1]; A[a + 2] = p.N[i * 3 + 2]; for (let q = 0; q < 4; q++) A[a + 3 + q] = p.C ? (q < p.ck ? p.C[i * p.ck + q] : 1) : q < 3 ? 0.5 : 1; A[a + 7] = p.U ? p.U[i * 2] : 0; A[a + 8] = p.U ? p.U[i * 2 + 1] : 0; A[a + 9] = id; } for (let i = 0; i < p.I.length; i++) I[k + i] = p.I[i] + o; o += c; k += p.I.length; }
  return { n, P, A, I };
}
// tint and shade averaged over cells of a wall face, so that what was baked at the corners of small stones does not stain large faces. blend: the coloured marbles become one mean tone
const MARBLE = ['marble_white', 'marble_green', 'marble_pink', 'marble_aged'];
const axis = (x, y, z) => { const a = Math.abs(x), b = Math.abs(y), c = Math.abs(z); return b > a && b > c ? (y > 0 ? 1 : 2) : Math.round(Math.atan2(x, z) * 1.2732 + 8) % 8 + 3; };      // up, down or one of eight sides
export function calm(g, names, cell, blend) {
  const white = names.indexOf('marble_white'), aw = ALBEDO.marble_white, sum = new Map(), n = g.n, key = new Array(n), A = Float32Array.from(g.A), fam = MARBLE.map((m) => names.indexOf(m)), wt = new Float32Array(n);
  for (let t = 0; t < g.I.length; t += 3) { const [a, b, c] = [g.I[t], g.I[t + 1], g.I[t + 2]], u = [0, 1, 2].map((q) => g.P[b * 3 + q] - g.P[a * 3 + q]), v = [0, 1, 2].map((q) => g.P[c * 3 + q] - g.P[a * 3 + q]), s = Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) + 1e-6; wt[a] += s; wt[b] += s; wt[c] += s; }
  for (let i = 0; i < n; i++) { const o = i * 10; let id = A[o + 9]; if (blend && fam.includes(id)) { const al = ALBEDO[names[id]]; for (let q = 0; q < 3; q++) A[o + 3 + q] *= al[q] / aw[q]; id = A[o + 9] = white; } const k = key[i] = [id, Math.floor(g.P[i * 3] / cell), Math.floor(g.P[i * 3 + 1] / cell), Math.floor(g.P[i * 3 + 2] / cell), axis(A[o], A[o + 1], A[o + 2])].join(); let s = sum.get(k); if (!s) sum.set(k, s = [0, 0, 0, 0, 0]); for (let q = 0; q < 4; q++) s[q] += A[o + 3 + q] * wt[i]; s[4] += wt[i]; }
  for (let i = 0; i < n; i++) { const s = sum.get(key[i]), o = i * 10; if (s[4] > 0) for (let q = 0; q < 4; q++) A[o + 3 + q] = s[q] / s[4]; } return { ...g, A };
}
// fewer triangles: err in metres. still: err is a hard limit, so an opening keeps its corners; detail then only goes by whole small parts (prune). Corners may be crossed; faces get their own normal and one surface each afterwards
export function reduce(g, names, target, err, { weightN = 0.35, prune = err, dye = 7, still = false } = {}) {
  const W = new Float32Array(g.n * 7); for (let i = 0; i < g.n; i++) { const a = i * 10, al = ALBEDO[names[g.A[a + 9]]] || [.3, .3, .3]; W[i * 7] = g.A[a]; W[i * 7 + 1] = g.A[a + 1]; W[i * 7 + 2] = g.A[a + 2]; for (let q = 0; q < 3; q++) W[i * 7 + 3 + q] = Math.sqrt(al[q] * g.A[a + 3 + q] * 2); W[i * 7 + 6] = g.A[a + 6]; }
  // each surface is thinned on its own: the edge between two marbles stays a straight edge, and no triangle can lie across it
  const by = new Map(); for (let t = 0; t < g.I.length; t += 3) { const id = g.A[g.I[t] * 10 + 9]; if (!by.has(id)) by.set(id, []); by.get(id).push(g.I[t], g.I[t + 1], g.I[t + 2]); }
  const w = [weightN * err, weightN * err, weightN * err, err * dye, err * dye, err * dye, err * 0.3], fl = ['ErrorAbsolute', 'Permissive', 'Prune'], scale = S.getScale(g.P, 3); let parts = [...by.values()].map((v) => S.simplifyPrune(Uint32Array.from(v), g.P, 3, prune / scale)).filter((v) => v.length), e = err, I;
  const thin = (v, goal, lim) => { for (let k = 0; k < 4; k++) { const r = S.simplifyWithAttributes(v, g.P, 3, W, 7, w, null, Math.max(3, Math.min(v.length, Math.floor(goal / 3) * 3)), lim, fl)[0]; if (r.length >= Math.min(v.length, 24) || lim < err * 0.5) return r.length ? r : v; lim *= 0.72; } return v; };      // a limit that would wipe a surface out is stepped back
  for (let k = 0; k < 9; k++) { const sum = parts.reduce((a, v) => a + v.length, 0), f = Math.min(1, target * 3 / sum); const r = parts.map((v) => thin(v, k < 8 ? v.length * f * 0.6 : v.length * f, e)), n = r.reduce((a, v) => a + v.length, 0); parts = r; if (still || n <= target * 3 * 1.06) break; e *= 1.3; }
  { const n = parts.reduce((a, v) => a + v.length, 0); I = new Uint32Array(n); let o = 0; for (const v of parts) { I.set(v, o); o += v.length; } }
  return { ...facets(g, I), err: e };
}
const soft = (a) => 0.18 + 0.82 * a;      // shade baked at the corners of small faces would lie as a stain over the large ones
function facets(g, I) {
  const map = new Map(), P = [], A = [], J = [], X = new Float64Array(3);
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t], I[t + 1], I[t + 2]], p = v.map((i) => [g.P[i * 3], g.P[i * 3 + 1], g.P[i * 3 + 2]]), a = [0, 1, 2].map((q) => p[1][q] - p[0][q]), b = [0, 1, 2].map((q) => p[2][q] - p[0][q]); X[0] = a[1] * b[2] - a[2] * b[1]; X[1] = a[2] * b[0] - a[0] * b[2]; X[2] = a[0] * b[1] - a[1] * b[0]; const l = Math.hypot(...X); if (l < 1e-6) continue; const f = [X[0] / l, X[1] / l, X[2] / l];
    const ids = v.map((i) => g.A[i * 10 + 9]), id = ids[0] === ids[1] || ids[0] === ids[2] ? ids[0] : ids[1] === ids[2] ? ids[1] : ids[0];
    for (const i of v) { const n = [g.A[i * 10], g.A[i * 10 + 1], g.A[i * 10 + 2]], flat = n[0] * f[0] + n[1] * f[1] + n[2] * f[2] < 0.97, N = flat ? f : n, key = i + ':' + id + (flat ? ':' + f.map((x) => Math.round(x * 24)).join() : ''); let k = map.get(key); if (k === undefined) { k = P.length / 3; map.set(key, k); P.push(g.P[i * 3], g.P[i * 3 + 1], g.P[i * 3 + 2]); A.push(...N, g.A[i * 10 + 3], g.A[i * 10 + 4], g.A[i * 10 + 5], soft(g.A[i * 10 + 6]), g.A[i * 10 + 7], g.A[i * 10 + 8], id); } J.push(k); }
  }
  return { n: P.length / 3, P: Float32Array.from(P), A: Float32Array.from(A), I: Uint32Array.from(J) };
}
// one binary: 'NIBL', header length, header, then meshopt streams. 24 bytes a vertex: position u16 x3 + surface, uv i16 x2 (cm or finer), normal i8 x3, colour u8 x4
export function pack(g) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < g.P.length; i++) { const q = i % 3; lo[q] = Math.min(lo[q], g.P[i]); hi[q] = Math.max(hi[q], g.P[i]); } const s = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 65535 || 1e-6; let um = 1; for (let i = 0; i < g.n; i++) um = Math.max(um, Math.abs(g.A[i * 10 + 7]), Math.abs(g.A[i * 10 + 8])); const us = um / 32767;
  const V = new ArrayBuffer(g.n * 20), d = new DataView(V), B = (x) => Math.max(-127, Math.min(127, Math.round(x * 127)));
  for (let i = 0; i < g.n; i++) { const o = i * 20, a = i * 10; for (let q = 0; q < 3; q++) d.setUint16(o + q * 2, Math.round((g.P[i * 3 + q] - lo[q]) / s), true); d.setUint16(o + 6, g.A[a + 9], true); d.setInt16(o + 8, Math.round(g.A[a + 7] / us), true); d.setInt16(o + 10, Math.round(g.A[a + 8] / us), true); for (let q = 0; q < 3; q++) d.setInt8(o + 12 + q, B(Math.round(g.A[a + q] * 28) / 28)); for (let q = 0; q < 4; q++) d.setUint8(o + 16 + q, Math.max(0, Math.min(255, Math.round(g.A[a + 3 + q] * 51) * 5))); }
  const [re, u] = E.reorderMesh(new Uint32Array(g.I), true, true), src = new Uint8Array(V), out = new Uint8Array(u * 20); for (let i = 0; i < g.n; i++) if (re[i] !== 0xffffffff) out.set(src.subarray(i * 20, i * 20 + 20), re[i] * 20); const J = new Uint32Array(g.I.length); for (let i = 0; i < J.length; i++) J[i] = re[g.I[i]];
  const box = [lo, hi].map((v) => v.map((x) => +x.toFixed(3))); return { head: { err: +(g.err ?? 0).toFixed(3), v: u, i: J.length, lo, s, us, box }, vb: E.encodeVertexBuffer(out, u, 20), ib: E.encodeIndexBuffer(new Uint8Array(J.buffer), J.length, 4) };
}
export function writeSet(file, parts) {      // parts: { key: packed }
  const H = { parts: {} }; let o = 0; const chunks = []; for (const [k, p] of Object.entries(parts)) { H.parts[k] = { ...p.head, vo: o, vl: p.vb.length }; o += p.vb.length; chunks.push(p.vb); H.parts[k].io = o; H.parts[k].il = p.ib.length; o += p.ib.length; chunks.push(p.ib); }
  const h = Buffer.from(JSON.stringify(H)), b = Buffer.alloc(8); b.write('NIBL'); b.writeUInt32LE(h.length, 4); fs.writeFileSync(file, Buffer.concat([b, h, ...chunks])); return 8 + h.length + o;
}
export function readSet(file) { const b = fs.readFileSync(file), n = b.readUInt32LE(4), H = JSON.parse(b.subarray(8, 8 + n)), out = {}; for (const [k, p] of Object.entries(H.parts)) { const { vo, vl, io, il, ...head } = p; out[k] = { head, vb: new Uint8Array(b.subarray(8 + n + vo, 8 + n + vo + vl)), ib: new Uint8Array(b.subarray(8 + n + io, 8 + n + io + il)) }; } return out; }
// the lightest person: a gown of five sides, shoulders, a head, and what he carries. Reads as a figure with its shadow from 60 m and more
function dot(kind, names) {
  const P = [], A = [], I = [], cl = names.indexOf('cloth_awning'), sk = names.indexOf('wall_plaster_rose'), wd = names.indexOf('rope'), S = 4, sit = kind === 'p_sit';
  const lathe = (id, prof, c, ox = 0, oz = 0, flat = 0.72) => { const o = P.length / 3; prof.forEach(([r, y], k) => { for (let i = 0; i <= S; i++) { const a = i / S * 6.28319, dy = (prof[Math.min(k + 1, prof.length - 1)][1] - prof[Math.max(k - 1, 0)][1]) || 1e-3, dr = prof[Math.min(k + 1, prof.length - 1)][0] - prof[Math.max(k - 1, 0)][0], l = Math.hypot(dy, dr); P.push(ox + Math.sin(a) * r, y, oz + Math.cos(a) * r * flat); A.push(Math.sin(a) * dy / l, -dr / l, Math.cos(a) * dy / l, ...c, y < 0.25 ? 0.6 : 1, i / S, y, id); } }); for (let k = 0; k < prof.length - 1; k++) for (let i = 0; i < S; i++) { const a = o + k * (S + 1) + i, b = a + S + 1; if (prof[k][0] > 0) I.push(a, a + 1, b); if (prof[k + 1][0] > 0) I.push(a + 1, b + 1, b); } };
  const long = /gown|woman|friar|basket/.test(kind), d = sit ? -0.42 : 0, w = [.5, .5, .5]; if (sit) lathe(cl, [[.33, 0], [.25, .60]], w, 0, 0.12, 1); else lathe(cl, long ? [[.27, 0], [.20, 1.0]] : [[.13, 0], [.22, 1.0]], w); lathe(cl, [[.20, 1.0 + d], [.25, 1.36 + d], [0, 1.52 + d]], [.47, .47, .47]);
  const veil = kind === 'p_woman' || kind === 'p_basket'; lathe(veil ? names.indexOf('cloth_canvas') : sk, [[0, 1.46 + d], [.115, 1.61 + d], [0, 1.77 + d]], veil ? [.5, .5, .5] : [.46, .38, .32], 0, .02, 1);
  if (kind === 'p_porter') lathe(wd, [[0, 1.66], [.31, 1.88], [0, 2.12]], [.62, .55, .42], 0, 0, .8); if (kind === 'p_basket') lathe(wd, [[0, 1.76], [.28, 1.95], [0, 2.0]], [.55, .42, .28], 0, 0, 1);
  return { n: P.length / 3, P: Float32Array.from(P), A: Float32Array.from(A), I: Uint32Array.from(I), err: 0.1 };
}
const KITMID = { curtain: [900, .04], curtain_s: [1000, .04], wtower: [2400, .05], wgate: [4500, .06], wcorner: [9000, .05], tiratoio: [4500, .06], beccherie: [6500, .04], lions: [1100, .05], dovizia: [2600, .03] }, KITFAR = { tiratoio: 700, scaffold: 420, crane: 420, cart: 260, mule: 170, barrels: 90, dovizia: 420, beccherie: 1100, lions: 260, shrine: 60, boat: 240, boat_sand: 280, washline: 60, tenter: 60, well: 90, vat: 120, steps: 110, raft: 60, boat_up: 220, dryline: 64, rack: 60, curtain: 60, curtain_s: 70, wgate: 1200, wcorner: 1500, stall: 300, stall_big: 360, wood: 90 },
  KITNEAR = { beccherie: 52000, dovizia: 9000, stall: 2600, stall_big: 3200, cart: 3200, mule: 1500, barrels: 900, wood: 1300, boat: 1800, boat_sand: 1500, boat_up: 1600 };      // live play; films take the glb itself close to the lens
function kit(names) {
  const J = JSON.parse(fs.readFileSync(DIR + 'kit/kit.json')), out = {}, say = [];
  for (const k of Object.keys(J)) {
    if (k === 'pigeon' || k === 'swift') continue; const kind = k.replace(/\d$/, ''), full = join(readGlb(`${DIR}kit/${k}.glb`), names), near = KITNEAR[kind] && full.I.length / 3 > KITNEAR[kind] ? reduce(full, names, KITNEAR[kind], .03, { weightN: .25 }) : full; out[k] = pack(near); const far = join(readGlb(`${DIR}kit/${k}_far.glb`), names), f = KITFAR[kind] && far.I.length / 3 > KITFAR[kind] ? reduce(far, names, KITFAR[kind], .05, { weightN: .2 }) : far; out[k + '_far'] = pack(f);
    if (KITMID[kind]) out[k + '_mid'] = pack(reduce(near, names, KITMID[kind][0], KITMID[kind][1], { weightN: .25 })); if (k.startsWith('p_')) out[k + '_dot'] = pack(dot(k, names)); say.push(`${k} ${near.I.length / 3}/${out[k + '_mid'] ? out[k + '_mid'].head.i / 3 + '/' : ''}${f.I.length / 3}${out[k + '_dot'] ? '/' + out[k + '_dot'].head.i / 3 : ''}`);
  }
  console.log(say.join('  ')); console.log('kit.bin', (writeSet(DIR + 'kit.bin', out) / 1e6).toFixed(2), 'MB');
}
// the marble facets of a level take their place in the painted picture (paint.py): surface marble_painted, uv = place in the picture x 100
const PAINTED = ['duomo', 'campanile', 'baptistery', 'santa_maria_novella', 'san_miniato', 'santa_croce'], RAW = '/home/user/data/florence/lod/paint/';
const dump = (f, g) => { const h = Buffer.from(JSON.stringify({ n: g.P.length / 3, m: g.I.length }).padEnd(60)), n = Buffer.alloc(4); n.writeUInt32LE(h.length); fs.writeFileSync(f, Buffer.concat([n, h, ...[g.P, g.A, g.I].map((a) => Buffer.from(a.buffer, a.byteOffset, a.byteLength))])); };
function undump(f) { const b = fs.readFileSync(f), n = b.readUInt32LE(0), h = JSON.parse(b.subarray(4, 4 + n)), c = (T, k, o) => new T(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + k * 4)); let o = 4 + n; const P = c(Float32Array, h.n * 3, o); o += h.n * 12; const A = c(Float32Array, h.n * 10, o); o += h.n * 40; return { n: h.n, P, A, I: c(Uint32Array, h.m, o) }; }
function painted(name, lv, names) {
  const g = undump(`${RAW}${name}.${lv}.raw`), b = fs.readFileSync(`${RAW}${name}.${lv}.uv`), n = b.readUInt32LE(0), id = names.indexOf('marble_painted'), P = Array.from(g.P), A = Array.from(g.A), I = g.I.slice(), map = new Map();
  for (let k = 0; k < n; k++) { const t = b.readUInt32LE(4 + k * 4); for (let c = 0; c < 3; c++) { const o = 4 + n * 4 + (k * 6 + c * 2) * 4, u = b.readFloatLE(o) * 100, v = b.readFloatLE(o + 4) * 100, i = I[t * 3 + c], key = i + ',' + u.toFixed(4) + ',' + v.toFixed(4); let j = map.get(key); if (j === undefined) { j = P.length / 3; map.set(key, j); P.push(g.P[i * 3], g.P[i * 3 + 1], g.P[i * 3 + 2]); for (let q = 0; q < 10; q++) A.push(g.A[i * 10 + q]); const a = j * 10; A[a + 3] = A[a + 4] = A[a + 5] = .5; A[a + 7] = u; A[a + 8] = v; A[a + 9] = id; } I[t * 3 + c] = j; } }
  { const b = fs.readFileSync(`${RAW}${name}.${lv}.tone`), n = b.readUInt32LE(0), w = names.indexOf('marble_white'), map = new Map(); for (let k = 0; k < n; k++) { const t = b.readUInt32LE(4 + k * 4), c3 = [0, 1, 2].map((q) => Math.min(1, Math.round(b.readFloatLE(4 + n * 4 + (k * 3 + q) * 4) * 51) / 51)); for (let c = 0; c < 3; c++) { const i = I[t * 3 + c], key = i + ',' + c3; let j = map.get(key); if (j === undefined) { j = P.length / 3; map.set(key, j); P.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); for (let q = 0; q < 10; q++) A.push(A[i * 10 + q]); const a = j * 10; A[a + 3] = c3[0]; A[a + 4] = c3[1]; A[a + 5] = c3[2]; A[a + 9] = w; } I[t * 3 + c] = j; } } }
  const use = new Int32Array(P.length / 3).fill(-1), P2 = [], A2 = []; let m = 0; for (let q = 0; q < I.length; q++) { const i = I[q]; if (use[i] < 0) { use[i] = m++; P2.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); for (let w = 0; w < 10; w++) A2.push(A[i * 10 + w]); } I[q] = use[i]; } return { n: m, P: Float32Array.from(P2), A: Float32Array.from(A2), I };
}
if (import.meta.url === 'file://' + process.argv[1]) {
  const man = JSON.parse(fs.readFileSync(DIR + 'index.json')), only = process.argv.slice(2), names = NAMES.slice(), CACHE = '/home/user/data/florence/lod/', all = {}, n0 = names.length; let again = false; fs.mkdirSync(DIR + 'mid', { recursive: true });
  if (!only.length || only.includes('kit')) kit(names); if (names.length !== n0) throw new Error('new surface: add it to surfaces.js: ' + names.slice(n0));
  for (const [name, e] of Object.entries(man)) {
    if (!only.length || only.includes(name)) {
      const t0 = Date.now(), g = join(readGlb(DIR + e.files.far), names); if (names.length !== n0) throw new Error('new surface: add it to surfaces.js: ' + names.slice(n0));
      // both levels come from the plain model that make.py draws with square openings and no loose stones; nothing here may pull a corner of a window
      const pt = PAINTED.includes(name), M = { ...reduce(calm(g, names, 1.3), names, 1, 0.012, { still: true, prune: .10, dye: 3 }), err: .15 }, F = { ...reduce(calm(g, names, 3, true), names, 1, 0.045, { still: true, prune: .45, weightN: 0.2, dye: 0.6 }), err: .28 }, by = pt ? 0 : writeSet(DIR + `mid/${name}.bin`, { mid: pack(M) }); if (!pt) writeSet(CACHE + name + '.bin', { far: pack(F) }); else { fs.mkdirSync(RAW, { recursive: true }); { const all_ = names.slice(), N = join(readGlb(DIR + e.files.near), all_), to = all_.map((m) => Math.max(0, names.indexOf(m.replace(/__.*/, '')))); for (let i = 0; i < N.n; i++) N.A[i * 10 + 9] = to[N.A[i * 10 + 9]]; dump(`${RAW}${name}.near.raw`, N); } dump(`${RAW}${name}.mid.raw`, M); dump(`${RAW}${name}.far.raw`, F); again = true; }
      console.log(`${name.padEnd(20)} plain ${g.I.length / 3}  mid ${M.I.length / 3} (${M.err.toFixed(3)} m, ${(by / 1e3).toFixed(0)} kB)  far ${F.I.length / 3} (${F.err.toFixed(2)} m)  ${((Date.now() - t0) / 1e3).toFixed(1)} s`);
    }
  }
  if (again) {
    fs.writeFileSync(RAW + 'names.json', JSON.stringify({ places: PAINTED, albedo: names.map((n) => ALBEDO[n] ?? [.3, .3, .3]), marble: MARBLE.map((m) => names.indexOf(m)), rock: ['stone_rubble', 'brick_medieval', 'stone_pietraforte'].map((m) => names.indexOf(m)) })); execFileSync('python3', [path.join(path.dirname(fileURLToPath(import.meta.url)), 'paint.py')], { stdio: 'inherit' });
    for (const name of PAINTED) { const M = { ...painted(name, 'mid', names), err: .15 }, F = { ...painted(name, 'far', names), err: .28 }; writeSet(DIR + `mid/${name}.bin`, { mid: pack(M) }); writeSet(CACHE + name + '.bin', { far: pack(F) }); console.log(name, 'painted, mid', M.n, 'points', M.I.length / 3, 'tris, far', F.I.length / 3); }
  }
  for (const name of Object.keys(man)) {
    if (fs.existsSync(CACHE + name + '.bin')) all[name] = readSet(CACHE + name + '.bin').far;
  }
  console.log('far.bin', Object.keys(all).length, 'places', (writeSet(DIR + 'far.bin', all) / 1e6).toFixed(2), 'MB', Object.values(all).reduce((s, p) => s + p.head.i / 3, 0), 'tris');
}
