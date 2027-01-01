// The things of a working day in the streets: shop tables and goods, signs, barrels, hand carts, wool hung to dry, washing, straw on the ground.
// What stands where is data (data/florence/landmarks/dress.json, from tools/florence/street.mjs), the parts are street.bin and, for films, street_cine.bin.
// The town is cut in squares of 24 m; the parts of a square are laid together in one mesh, so a street is a few draws. Far off, 4 x 4 squares share one light mesh.
import * as THREE from 'three';
import { readSet, unpack, geometry, oneMaterial, swayDepth } from './one.js';
import { NAMES } from './surfaces.js';

const CELL = 24, MANY = 4;
const REACH = { low: [0, 16, 45, 160], medium: [0, 24, 70, 260], high: [0, 34, 105, 420], ultra: [14, 50, 150, 600], cine: [60, 150, 420, 1500] }, LEVEL = ['@', '', '_mid', '_far'];
const SOFT = /cloth|wool|linen|canvas|rope/, SWING = { fall: ['z', .055, .34], fallx: ['x', .060, .30], wash: ['x', .13, .22], skeins: ['x', .05, .08], h_cloth: ['z', .07, .08], rug: ['z', .03, .05], canopy: ['y', .05, .07] };      // which way, metres of swing for each metre below the fixing, at most
export async function createStreet({ base = './', mats, quality = 'high', dress = 'data/florence/landmarks/dress.json' }) {
  const r = await fetch(base + dress); if (!r.ok) return null; const D = await r.json(); mats.setSpills?.(D.puddles ?? []); const group = new THREE.Group(); group.name = 'florence-street'; const mat = oneMaterial(mats, true), depth = swayDepth(mats), R = REACH[quality] ?? REACH.high, film = quality === 'cine', soft = NAMES.map((n) => SOFT.test(n)), DYE = D.dye;
  const live = await readSet(base + 'data/florence/landmarks/street.bin'), full = R[0] ? await readSet(base + 'data/florence/landmarks/street_cine.bin') : null, plain = new Map(); if (!live) return null;
  const part = (k, l) => { const id = k + l; if (!plain.has(id)) { const p = l === 0 ? (full ?? live)[k] : live[k + LEVEL[l]], a = p ? unpack(p) : null, w = SWING[k.split('.')[0]]; if (a && w) for (let i = 0; i < a.P.length / 3; i++) { const y = a.P[i * 3 + 1], z = a.P[i * 3 + 2]; if (!soft[a.M[i * 4]] || (y > -.03 && w[0] !== 'y')) continue; const s = w[0] === 'y' ? Math.min(w[2], w[1] * Math.max(0, z)) : Math.min(w[2], -y * w[1], w[0] === 'z' ? Math.max(0, z - .01) * 1.1 : 9); a.M[i * 4 + 3] = Math.round(s * 200); } plain.set(id, a); } return plain.get(id); };
  const cells = new Map(), squares = new Map(), box = () => new THREE.Box3();
  for (const q of D.rows) { const i = Math.floor(q[1] / CELL), j = Math.floor(q[3] / CELL), key = i + ',' + j; let c = cells.get(key); if (!c) { const sk = Math.floor(i / MANY) + ',' + Math.floor(j / MANY); let s = squares.get(sk); if (!s) squares.set(sk, s = { cells: [], box: box(), mesh: null, level: 3 }); cells.set(key, c = { rows: [], box: box(), s, made: [], shown: 3, want: 3, from: 0, n: 0 }); s.cells.push(c); } c.rows.push(q); c.box.expandByPoint(v0.set(q[1], q[2], q[3])); }
  for (const c of cells.values()) { c.box.expandByScalar(1); c.s.box.union(c.box); }
  const turnOf = (k) => (SWING[k.split('.')[0]]?.[0] === 'x' ? Math.PI / 2 : 0);

  // lays rows together at one level; a generator, so that the work can be spread over frames
  function* lay(list, l) {
    let nv = 0, ni = 0; const ps = []; for (const q of list) { const p = part(D.kinds[q[0]], l); ps.push(p); if (p) { nv += p.P.length / 3; ni += p.I.length; } yield 1; } if (!ni) return null;
    const a = { P: new Float32Array(nv * 3), U: new Float32Array(nv * 2), N: new Int8Array(nv * 4), C: new Uint8Array(nv * 4), M: new Uint8Array(nv * 4), I: new Uint32Array(ni) }; let v = 0, i = 0, moves = false; const ends = [], lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let k = 0; k < list.length; k++) { const p = ps[k], q = list[k]; if (p) {
      const n = p.P.length / 3, co = Math.cos(q[4]) * 1, si = Math.sin(q[4]), s = q[5], dye = q[6] >= 0 ? DYE[q[6]] : null, swing = Math.round(((q[4] + turnOf(D.kinds[q[0]])) / 6.283185 % 1 + 1) % 1 * 255); let wild = (Math.imul(Math.round(q[1] * 100) ^ Math.imul(Math.round(q[3] * 100), 73856093), 2654435761) >>> 24) / 255; wild = .86 + .26 * wild;
      for (let m = 0; m < n; m++) { const x = p.P[m * 3] * s, y = p.P[m * 3 + 1] * s, z = p.P[m * 3 + 2] * s, o = (v + m) * 4, b = (v + m) * 3, X = a.P[b] = co * x + si * z + q[1], Y = a.P[b + 1] = y + q[2], Z = a.P[b + 2] = co * z - si * x + q[3], nx = p.N[m * 4], nz = p.N[m * 4 + 2]; if (X < lo[0]) lo[0] = X; if (Y < lo[1]) lo[1] = Y; if (Z < lo[2]) lo[2] = Z; if (X > hi[0]) hi[0] = X; if (Y > hi[1]) hi[1] = Y; if (Z > hi[2]) hi[2] = Z;
        a.N[o] = co * nx + si * nz; a.N[o + 1] = p.N[m * 4 + 1]; a.N[o + 2] = co * nz - si * nx; const d = dye && p.M[m * 4 + 1], g = d ? 1 : wild; a.C[o] = Math.min(255, p.C[m * 4] * (d ? dye[0] : g)); a.C[o + 1] = Math.min(255, p.C[m * 4 + 1] * (d ? dye[1] : g)); a.C[o + 2] = Math.min(255, p.C[m * 4 + 2] * (d ? dye[2] : g)); a.C[o + 3] = p.C[m * 4 + 3]; a.M[o] = p.M[m * 4]; a.M[o + 2] = p.M[m * 4 + 2]; if (p.M[m * 4 + 3]) { a.M[o + 1] = swing; a.M[o + 3] = p.M[m * 4 + 3]; moves = true; } }
      a.U.set(p.U, v * 2); for (let m = 0; m < p.I.length; m++) a.I[i + m] = p.I[m] + v; v += n; i += p.I.length; } ends.push(i); yield 1; }
    const g = geometry(a), o = new THREE.Mesh(g, mat); g.boundingSphere = new THREE.Sphere(); g.boundingBox = new THREE.Box3(new THREE.Vector3(...lo), new THREE.Vector3(...hi)); g.boundingBox.expandByScalar(.4).getBoundingSphere(g.boundingSphere); o.name = 'street' + LEVEL[l]; o.castShadow = l < 3 || film; o.receiveShadow = true; o.matrixAutoUpdate = false; o.visible = false; if (moves) o.customDepthMaterial = depth; o.userData.ends = ends; if (l === 2) o.userData.shadowCascades = [0, 1]; group.add(o); return o;
  }
  const drop = (o) => { o.geometry.dispose(); o.removeFromParent(); };
  function show(c, l) { if (c.shown === l) return; for (let i = 0; i < 3; i++) if (c.made[i]) c.made[i].visible = i === l; c.shown = l; const m = c.s.mesh; if (m && c.n) { const ix = m.geometry.index; if (l < 3) ix.array.fill(0, c.from, c.from + c.n); else ix.array.set(m.userData.full.subarray(c.from, c.from + c.n), c.from); ix.addUpdateRange(c.from, c.n); ix.needsUpdate = true; } }
  let job = null, last = new THREE.Vector3(1e9, 0, 0), stale = true, waiting = []; const cam = new THREE.Vector3();
  const todo = () => { let best = null, bd = 1e9; for (const s of squares.values()) { if (!s.mesh && !s.empty && s.d < R[3] + 40 && s.d + 30 < bd) { bd = s.d + 30; best = { s }; } if (s.d > R[2] + 10) continue; for (const c of s.cells) if (c.want < 3 && !c.made[c.want] && !(c.none?.[c.want]) && c.d < bd) { bd = c.d; best = { c, l: c.want }; } } return best; };
  function begin(j) { if (j.c) return { ...j, g: lay(j.c.rows, j.l) }; const list = []; for (const c of j.s.cells) { c.at = [list.length, list.length + c.rows.length]; list.push(...c.rows); } return { ...j, g: lay(list, 3) }; }
  function done(j, o) {
    if (j.c) { if (!o) (j.c.none ??= [])[j.l] = true; else { j.c.made[j.l] = o; if (j.c.want === j.l) show(j.c, j.l); } return; } const s = j.s; if (!o) { s.empty = true; return; } s.mesh = o; const e = o.userData.ends; o.userData.full = o.geometry.index.array.slice(); o.geometry.index.setUsage(THREE.DynamicDrawUsage); o.visible = s.d < R[3]; for (const c of s.cells) { c.from = c.at[0] ? e[c.at[0] - 1] : 0; c.n = e[c.at[1] - 1] - c.from; if (c.shown < 3) o.geometry.index.array.fill(0, c.from, c.from + c.n); }
  }
  // one piece of work after the other, `ms` at a time; the order follows from the places alone, and a film waits until all is there
  function work(ms) { const t0 = performance.now(); for (;;) { if (!job) { const j = todo(); if (!j) { waiting.splice(0).forEach((f) => f()); return true; } job = begin(j); } const s = job.g.next(); if (s.done) { done(job, s.value); job = null; } if (performance.now() - t0 > ms) return false; } }
  function sort() {
    for (const s of squares.values()) { s.d = s.box.distanceToPoint(last); if (s.mesh) { s.mesh.visible = s.d < R[3]; if (s.d > R[3] + 300 && !s.cells.some((c) => c.shown < 3)) { drop(s.mesh); s.mesh = null; } }
      if (s.d > R[2] + 60 && s.cells.every((c) => c.shown === 3 && !c.made.length)) continue;
      for (const c of s.cells) { c.d = c.box.distanceToPoint(last); let w = 3; for (let l = 2; l >= 0; l--) if (R[l] && c.d < R[l] + (c.shown <= l ? 5 : 0)) w = l; c.want = w; if (w === 3 || c.made[w]) show(c, w); else if (c.none?.[w]) c.want = 3; for (let l = 0; l < 3; l++) if (c.made[l] && l !== c.shown && c.d > R[l] + 40) { drop(c.made[l]); c.made[l] = undefined; } if (!c.made.some(Boolean)) c.made.length = 0; } }
  }
  return { group, steam: D.steam ?? [], update(dt, camera) { if (camera) { camera.getWorldPosition(cam); if (cam.distanceToSquared(last) > 4 || stale) { last.copy(cam); stale = false; sort(); } } if (last.x < 1e8) work(film ? 1e9 : 1.4); }, setTime() {}, settled: async () => { if (last.x < 1e8) while (!work(30)) await new Promise((f) => setTimeout(f)); },
    stats: () => { let tris = 0, calls = 0; group.traverse((o) => { if (o.isMesh && o.visible) { calls++; tris += o.geometry.index.count / 3; } }); return { tris, calls, rows: D.rows.length }; } };
}
const v0 = new THREE.Vector3();
