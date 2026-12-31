// Everything that stands still in a city, as plain triangles with their mean colour, for bake.cpp.
// usage: node tools/light/export.mjs <city> <out dir> [x0 z0 x1 z1] [margin]     box: where light is wanted (metres); margin: how much of the city round it is kept (900)
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { register } from 'node:module'; import { pathToFileURL, fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), url = (p) => pathToFileURL(path.join(root, p)).href;
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s,c,n){ if(s==='three') return {url:${JSON.stringify(url('vendor/three.module.js'))},shortCircuit:true}; if(s.startsWith('three/addons/')) return {url:${JSON.stringify(url('vendor/addons/'))}+s.slice(13),shortCircuit:true}; return n(s,c); } export async function load(u,c,n){ if(u.startsWith('file:')&&u.endsWith('.js')) return n(u,{...c,format:'module'}); return n(u,c); }`));
globalThis.self = globalThis; globalThis.ProgressEvent ??= class {};
const THREE = await import('three'), { parse, buildBatch } = await import(url('src/world/worker-geo.js')), { GLTFLoader } = await import(url('vendor/addons/loaders/GLTFLoader.js')), { MeshoptDecoder } = await import(url('vendor/addons/meshopt_decoder.module.js'));
const { FLORENCE } = await import(url('src/world/materials/wall.js')), { NAMED } = await import(url('src/world/materials/stone.js')); await MeshoptDecoder.ready;
const [city = 'florence', out = '/tmp/light', ...n] = process.argv.slice(2), box = n.length >= 4 ? n.slice(0, 4).map(Number) : [-2048, -1700, 2048, 1700], margin = +(n[4] ?? 900), D = path.join(root, 'data', city), rd = (p) => fs.readFileSync(path.join(D, p)), js = (p) => JSON.parse(rd(p)), unzip = (b) => zlib.gunzipSync(b);
const keep = [box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin], near = (x, z, r = 0) => x + r > keep[0] && x - r < keep[2] && z + r > keep[1] && z - r < keep[3];

// growing lists. col: linear colour as square roots in bytes, 4th byte 0 solid, 1 leaves, 2 water, 3 roof (its underside counts as a real surface)
let np = 0, nt = 0, P = new Float32Array(3e6), I = new Uint32Array(3e6), C = new Uint8Array(4e6); const grow = (a, n) => { if (n <= a.length) return a; const b = new a.constructor(Math.max(n, a.length * 2)); b.set(a); return b; }, count = {};
const col = (c, f = 0) => [...c.map((v) => Math.round(Math.sqrt(Math.min(1, Math.max(0, v))) * 255)), f];
function add(what, pos, idx, color, m) {                                      // color: [r,g,b,flag] or (triangle, first corner) => that
  const v = pos.length / 3, t = idx.length / 3; P = grow(P, (np + v) * 3); I = grow(I, (nt + t) * 3); C = grow(C, (nt + t) * 4); count[what] = (count[what] ?? 0) + t; const e = m?.elements;
  for (let i = 0; i < v; i++) { const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2], q = (np + i) * 3; if (e) { P[q] = e[0] * x + e[4] * y + e[8] * z + e[12]; P[q + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; P[q + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; } else { P[q] = x; P[q + 1] = y; P[q + 2] = z; } }
  for (let i = 0; i < t; i++) { for (let k = 0; k < 3; k++) I[(nt + i) * 3 + k] = np + idx[i * 3 + k]; C.set(typeof color === 'function' ? color(i, idx[i * 3]) : color, (nt + i) * 4); } np += v; nt += t;
}

// ---- ground: every level, the finer one where it reaches
const undelta = (u, w, h) => { const o = new Uint8Array(w * h); for (let j = 0; j < h; j++) { let p = 0; for (let i = j * w; i < (j + 1) * w; i++) o[i] = p = (p + u[i]) & 255; } return o; };
const L = js('terrain/terrain.json').levels.map((l) => { const u = unzip(rd(`terrain/${l.name}.bin`)), w = l.nx, N = w * l.nz, h = new Float32Array(N), q = new Int32Array(N); for (let i = 0; i < N; i++) { const d = ((u[i] | u[N + i] << 8) << 16) >> 16, a = i % w ? q[i - 1] : 0, b = i >= w ? q[i - w] : 0, c = i % w && i >= w ? q[i - w - 1] : 0; q[i] = ((d + a + b - c) << 16) >> 16; h[i] = q[i] * l.step; } return { ...l, h, x1: l.x0 + (l.nx - 1) * l.cell, z1: l.z0 + (l.nz - 1) * l.cell }; }).sort((a, b) => a.cell - b.cell || a.nx - b.nx);
const SJ = js('streets/streets.json'), maps = ['class_core', 'class_mid', 'class_far'].map((k) => ({ ...SJ[k], d: undelta(unzip(rd(`streets/${k}.bin`)), SJ[k].w, SJ[k].h) }));
const classAt = (x, z) => { for (const m of maps) { const u = Math.floor((x - m.box[0]) / m.box[2] * m.w), v = Math.floor((z - m.box[1]) / m.box[3] * m.h); if (u >= 0 && v >= 0 && u < m.w && v < m.h) return m.d[v * m.w + u]; } return 0; };
const heightAt = (x, z) => { for (const l of L) { const u = (x - l.x0) / l.cell, v = (z - l.z0) / l.cell; if (u < 0 || v < 0 || u >= l.nx - 1 || v >= l.nz - 1) continue; const i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, q = j * l.nx + i; return (l.h[q] * (1 - f) + l.h[q + 1] * f) * (1 - g) + (l.h[q + l.nx] * (1 - f) + l.h[q + l.nx + 1] * f) * g; } return 50; };
//            grass            earth            slabs            setts            brick            gravel           ploughed          green corn        vines             olives            sand             rock             bank              litter           stubble          garden
const GROUND = [[.12, .13, .05], [.25, .20, .135], [.225, .195, .155], [.21, .185, .15], [.21, .13, .087], [.27, .22, .155], [.17, .12, .078], [.085, .10, .042], [.15, .125, .068], [.15, .14, .068], [.30, .25, .175], [.27, .23, .18], [.23, .19, .14], [.14, .10, .055], [.23, .185, .10], [.105, .105, .05]].map((c) => col(c));
L.forEach((l, li) => {
  const pos = [], idx = [], id = new Map(), w = l.nx, wide = l.cell > 15, fine = L.slice(0, li), inside = (x, z) => fine.some((f) => x >= f.x0 && z >= f.z0 && x + l.cell <= f.x1 && z + l.cell <= f.z1);
  const vtx = (q) => { let k = id.get(q); if (k === undefined) { id.set(q, k = pos.length / 3); pos.push(l.x0 + (q % w) * l.cell, l.h[q], l.z0 + Math.floor(q / w) * l.cell); } return k; };
  const far = 9000; for (let j = 0; j < l.nz - 1; j++) for (let i = 0; i < w - 1; i++) { const x = l.x0 + i * l.cell, z = l.z0 + j * l.cell; if (inside(x, z) || (wide ? Math.hypot(x, z) > far * (l.cell > 50 ? 3 : 1) : !near(x, z, l.cell + 1500))) continue; const q = j * w + i, a = vtx(q), b = vtx(q + 1), c = vtx(q + w), d = vtx(q + w + 1); idx.push(a, c, d, a, d, b); }
  add('ground', pos, idx, (t, a) => GROUND[classAt(pos[a * 3] + l.cell / 2, pos[a * 3 + 2] + l.cell / 2) & 15]);
});
const groundT = nt;
const NC = (name) => { const s = NAMED[name.split('__')[0]]; return s?.c ? col(s.c, /roof|coppo|wood|cloth/.test(name) ? 3 : 0) : /glass|iron/.test(name) ? col([.03, .03, .03]) : /roof|tile|coppo/.test(name) ? col([.30, .175, .11], 3) : /wood/.test(name) ? col([.12, .08, .05]) : col([.30, .25, .18]); };
// ---- river and quays
const flat = (name, k) => { const u = unzip(rd(`terrain/${name}.bin`)), b = u.buffer.slice(u.byteOffset, u.byteOffset + u.length), v = new DataView(b), nv = v.getUint32(0, true), nf = v.getUint32(4, true), a = Array.from({ length: k }, (_, i) => new Float32Array(b, 8 + i * nv * 4, nv)), p = new Float32Array(nv * 3); for (let i = 0; i < nv; i++) for (let c = 0; c < 3; c++) p[i * 3 + c] = a[c][i]; return [p, new Uint32Array(b, 8 + k * nv * 4, nf * 3)]; };
try { add('water', ...flat('water', 7), col([.055, .06, .042], 2)); } catch (e) { console.warn('no river:', e.message); }
if (fs.existsSync(path.join(D, 'terrain/quay.json'))) { const u = unzip(rd('terrain/quay.bin')), b = u.buffer.slice(u.byteOffset, u.byteOffset + u.length), pad = (n) => (n + 3) & ~3;      // the shore: walls, feet, stones, reeds (layout: water() in src/world/world.js)
  for (const m of js('terrain/quay.json')) if (near(m.o[0], m.o[2], 200)) add('shore', new Float32Array(b, m.at, m.nv * 3), new Uint32Array(b, m.at + m.nv * 24 + pad(m.nv * 3), m.nt * 3), /grass|reed/.test(m.mat) ? col([.12, .13, .05], 3) : NC(m.mat), new THREE.Matrix4().setPosition(...m.o)); }

// ---- landmarks: the far models, colours by the name of the material
const man = js('landmarks/index.json'), drop = new Set(), polys = [], loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
for (const [name, e] of Object.entries(man)) {
  for (const r of e.replaces || []) if (Array.isArray(r)) polys.push(r); else drop.add(parseInt(String(r).slice(0, 8), 16) >>> 0); polys.push(...(e.clear || []));
  const file = e.files.far ?? e.files.near; if (!file || !near(e.origin[0], e.origin[2], e.radius)) continue; const b = rd('landmarks/' + file), g = await loader.parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '');
  const [x, , z] = e.origin, r = e.radius * .5, S = e.samples?.length ? e.samples.map((s) => [s[0], -s[1]]) : [[x, z], [x + r, z], [x - r, z], [x, z + r], [x, z - r]], h = S.map((p) => heightAt(...p)).sort((p, q) => p - q), y = e.water || e.abs ? e.origin[1] : h[h.length >> 1];
  g.scene.position.set(x, y, z); g.scene.updateMatrixWorld(true); g.scene.traverse((o) => { if (!o.isMesh) return; const a = o.geometry.attributes.position, p = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { p[i * 3] = a.getX(i); p[i * 3 + 1] = a.getY(i); p[i * 3 + 2] = a.getZ(i); } add('landmarks', p, o.geometry.index.array, NC(o.material.name), o.matrixWorld); });
}
// ---- houses, built by the city's own code
const inPoly = (Q, x, z) => { let c = false; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) if ((Q[i][1] > z) !== (Q[j][1] > z) && x < (Q[j][0] - Q[i][0]) * (z - Q[i][1]) / (Q[j][1] - Q[i][1]) + Q[i][0]) c = !c; return c; }, dropAt = (x, z) => polys.some((p) => inPoly(p, x, z));
const BI = js('tiles/index.json'), blob = rd('tiles/buildings.bin'), T = BI.tile, WALL = FLORENCE.map((p) => col(p.tint.map((v) => v * .88)));
for (const t of BI.tiles) { const cx = (t.i + .5) * T, cz = (t.j + .5) * T; if (!near(cx, cz, T)) continue; const u = unzip(blob.subarray(t.at, t.at + t.size)), R = parse(u.buffer.slice(u.byteOffset, u.byteOffset + u.length), cx, cz), B = buildBatch(R, 1, cx, 60, cz, { drop, dropAt }), m = new THREE.Matrix4().setPosition(cx, 60, cz);
  if (B.wall.n) add('walls', B.wall.position, B.wall.index, (k, a) => WALL[B.wall.aStyle[a * 4 + 3] & 15], m); if (B.roof.n) add('roofs', B.roof.position, B.roof.index, (k, a) => { const age = B.roof.aRoof[a * 4 + 3] / 255; return col([.33 - .05 * age, .19 - .015 * age, .115 + .005 * age], 3); }, m); if (B.wood.n) add('wood', B.wood.position, B.wood.index, col([.12, .085, .055], 3), m); }
// ---- trees: leafy balls that let part of the light through
const SP = JSON.parse(fs.readFileSync(path.join(root, 'data/common/trees/trees_mesh.json'))), ico = new THREE.IcosahedronGeometry(1, 0), ip = ico.attributes.position.array, ii = [...ip.keys()].filter((i) => i % 3 === 0).map((i) => i / 3);
for (const name of ['trees', 'clumps']) { let X; try { X = js(`trees/${name}.json`); } catch { continue; } const bin = rd(`trees/${name}.bin`), S = X.tile; for (const [i, j, k, a, size, y0] of X.tiles) { if (!near((i + .5) * S, (j + .5) * S, S * .5)) continue; const u = unzip(bin.subarray(a, a + size)); for (let q = 0; q < k; q++) { const x = i * S + (u[q] | u[k + q] << 8) / X.quant, z = j * S + (u[k * 2 + q] | u[k * 3 + q] << 8) / X.quant, y = y0 + (u[k * 4 + q] | u[k * 5 + q] << 8) / 16, sc = u[k * 7 + q] / 128, s = SP.species[SP.order[u[k * 9 + q]]] ?? SP.species.olive, thin = /cypress|poplar/.test(SP.order[u[k * 9 + q]]), r = thin ? s.h * .13 : Math.min(s.half, s.h * .5) * .82;
  add('trees', ip, ii, col(SP.order[u[k * 9 + q]] === 'olive' ? [.13, .145, .085] : [.065, .085, .03], 1), new THREE.Matrix4().makeScale(r * sc, s.h * sc * .40, r * sc).setPosition(x, y + s.h * sc * .57, z)); } } }

fs.mkdirSync(out, { recursive: true }); const head = Buffer.alloc(16); head.writeUInt32LE(np, 0); head.writeUInt32LE(nt, 4); head.writeUInt32LE(groundT, 8); const f = fs.openSync(path.join(out, 'geo.bin'), 'w'), w = (a, n) => { const b = Buffer.from(a.buffer, 0, n * a.BYTES_PER_ELEMENT); for (let i = 0; i < b.length; i += 1 << 28) fs.writeSync(f, b, i, Math.min(1 << 28, b.length - i)); }; fs.writeSync(f, head); w(P, np * 3); w(I, nt * 3); w(C, nt * 4); fs.closeSync(f);
console.log(JSON.stringify({ points: np, triangles: nt, ...count, MB: +((16 + np * 12 + nt * 16) / 1e6).toFixed(0) }));
