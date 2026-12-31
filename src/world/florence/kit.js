// Repeated parts (city wall, people, stalls, cloth, boats). Everything uses the one shared surface (one.js), so a kind costs one draw per level.
//   add(part, items, {tiers})   instanced, sorted into levels by distance. tiers: [[name of the level, metres], ...], '' = full, '_mid', '_far'
//   settle()                    everything that stands still is also laid down once as a light copy, in squares of 400 m, for the eye far off. What is near is cut out of it
//   tier '@'                    the original model with the named surfaces (relief, swinging cloth): only right in front of the lens
import * as THREE from 'three';
import { readSet, unpack, geometry, oneMaterial } from './one.js';

const SCALE = { low: 0.5, medium: 0.7, high: 1, ultra: 1.6, cine: 4 }, SQUARE = 640;
let shared = null;
export function createKit({ base = './', mats, loader, quality = 'high', group }) {
  const flocks = [], squares = [], still = [], k = SCALE[quality] ?? 1, mat = oneMaterial(mats); let jobs = 0, waiting = [];
  const end = () => { if (--jobs === 0) { waiting.forEach((f) => f()); waiting = []; } }, set = (shared ??= readSet(base + 'data/florence/landmarks/kit.bin')), plain = new Map(), geos = new Map();
  const raw = async (id) => { const S = await set; if (!plain.has(id)) plain.set(id, S[id] ? unpack(S[id]) : null); return plain.get(id); }, geo = async (id) => { if (!geos.has(id)) { const r = await raw(id); geos.set(id, r && geometry(r)); } return geos.get(id); };
  const named = new Map(), glb = (part) => { if (!named.has(part)) named.set(part, loader.loadAsync(`${base}data/florence/landmarks/kit/${part}.glb`).then((g) => { const o = []; g.scene.updateMatrixWorld(true); g.scene.traverse((m) => { if (m.isMesh) o.push({ geometry: m.geometry, pre: m.matrixWorld.clone(), name: m.material.name }); }); return o; }).catch((e) => { console.warn('part', part, e); return []; })); return named.get(part); };
  const M = new THREE.Matrix4(), V = new THREE.Vector3(), I4 = new THREE.Matrix4();

  // items: [{ m: Matrix4, c: Color | null }]; lay: name of the light copy laid down for the distance, seen up to `laid` metres
  function add(part, items, { tiers = [['', 90]], lay = null, dye = [], swap = {}, prep, always = false, shadow = 1e9 } = {}) {
    if (!items.length) return null; const f = { part, items, tiers: tiers.map(([n, d]) => [n, d === Infinity ? 1e9 : d * k]), sets: [], ready: false, lay, always, at: new Int8Array(items.length).fill(-2) }; flocks.push(f); if (lay !== null) still.push(f); f.sets = f.tiers.map(() => null);
    f.load = (t) => { if (f.sets[t]) return; f.sets[t] = []; jobs++; const [n] = f.tiers[t], add1 = (g, m, pre, dyed, far) => { const o = new THREE.InstancedMesh(g, m, items.length); o.name = part; o.frustumCulled = false; o.receiveShadow = true; o.castShadow = !far; o.count = 0; o.visible = false; o.userData = { pre, dye: dyed }; if (dyed) o.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(items.length * 3).fill(1), 3); group.add(o); f.sets[t].push(o); };
      (n === '@' ? glb(part).then((ps) => { for (const p of ps) { const nm = swap[p.name] ?? p.name, m = mats.get(nm); let g = p.geometry; if (prep) g = prep(g.clone(), p) ?? g; if (m.isShaderMaterial && !m.vertexShader.includes('USE_INSTANCING')) continue; add1(g, m, p.pre, dye.includes(p.name), false); } }) : geo(part + n).then((g) => { if (g) add1(g, mat, I4, items.some((i) => i.c), f.tiers[t][1] > shadow * k); })).finally(() => { f.dirty = true; end(); }); };
    f.dirty = true; return f;
  }
  // which level an item takes at distance squared d; beyond the last level the laid copy shows it
  const tier = (f, d, t0 = 0) => { for (let t = t0; t < f.tiers.length; t++) if (d < f.tiers[t][1] ** 2) return t; return -1; };
  function fill(f, cam) {
    const n = f.tiers.map(() => 0); f.moved = false;
    for (let i = 0; i < f.items.length; i++) {
      const it = f.items[i], e = it.m.elements, d = (e[12] - cam.x) ** 2 + (e[13] - cam.y) ** 2 + (e[14] - cam.z) ** 2; let t = tier(f, d); if (t >= 0) { f.load(t); while (t < f.tiers.length && !f.sets[t].length) { t++; if (t < f.tiers.length) f.load(t); } if (t === f.tiers.length) t = -1; }
      if (f.at[i] !== t) { if (it.laid && (f.at[i] < 0) !== (t < 0)) cut(it, t >= 0); f.at[i] = t; } if (t < 0) continue; const j = n[t]++;
      for (const o of f.sets[t]) { M.multiplyMatrices(it.m, o.userData.pre).toArray(o.instanceMatrix.array, j * 16); if (o.userData.dye) (it.c ?? white).toArray(o.instanceColor.array, j * 3); }
    }
    f.sets.forEach((s, t) => s?.forEach((o) => { o.count = n[t]; o.visible = n[t] > 0; o.instanceMatrix.needsUpdate = true; if (o.instanceColor) o.instanceColor.needsUpdate = true; })); f.dirty = false;
  }
  const white = new THREE.Color(1, 1, 1);
  function cut(it, out) { for (const l of it.laid) { const ix = l.sq.geometry.index; if (out) ix.array.fill(0, l.i0, l.i0 + l.n); else ix.array.set(l.sq.userData.full.subarray(l.i0, l.i0 + l.n), l.i0); ix.addUpdateRange(l.i0, l.n); ix.needsUpdate = true; } }
  async function settle(laid = 1000) {
    jobs++; try {
      const parts = new Map(); for (const f of still) parts.set(f, await raw(f.part + f.lay)); const cell = new Map();
      for (const f of still) { const p = parts.get(f); if (!p) continue; for (const it of f.items) { const key = Math.floor(it.m.elements[12] / SQUARE) + ',' + Math.floor(it.m.elements[14] / SQUARE); if (!cell.has(key)) cell.set(key, []); cell.get(key).push([it, p]); } }
      for (const list of cell.values()) {
        let nv = 0, ni = 0; for (const [, p] of list) { nv += p.P.length / 3; ni += p.I.length; } const a = { P: new Float32Array(nv * 3), U: new Float32Array(nv * 2), N: new Int8Array(nv * 4), C: new Uint8Array(nv * 4), M: new Uint8Array(nv * 4), I: new Uint32Array(ni) }; let v = 0, i = 0; const marks = [];
        for (const [it, p] of list) { const e = it.m.elements, n = p.P.length / 3, s = Math.hypot(e[0], e[1], e[2]) || 1, c = it.c;
          for (let q = 0; q < n; q++) { const x = p.P[q * 3], y = p.P[q * 3 + 1], z = p.P[q * 3 + 2], nx = p.N[q * 4], ny = p.N[q * 4 + 1], nz = p.N[q * 4 + 2], o = (v + q) * 4; for (let r = 0; r < 3; r++) { a.P[(v + q) * 3 + r] = e[r] * x + e[4 + r] * y + e[8 + r] * z + e[12 + r]; a.N[o + r] = Math.max(-127, Math.min(127, (e[r] * nx + e[4 + r] * ny + e[8 + r] * nz) / s)); } const dy = c && p.M[q * 4 + 1]; a.C[o] = Math.min(255, p.C[q * 4] * (dy ? c.r : 1)); a.C[o + 1] = Math.min(255, p.C[q * 4 + 1] * (dy ? c.g : 1)); a.C[o + 2] = Math.min(255, p.C[q * 4 + 2] * (dy ? c.b : 1)); a.C[o + 3] = p.C[q * 4 + 3]; a.M[o] = p.M[q * 4]; }
          a.U.set(p.U, v * 2); for (let q = 0; q < p.I.length; q++) a.I[i + q] = p.I[q] + v; marks.push([it, i, p.I.length]); v += n; i += p.I.length; }
        const g = geometry(a), sq = new THREE.Mesh(g, mat); g.computeBoundingBox(); g.index.setUsage(THREE.DynamicDrawUsage); sq.name = 'laid'; sq.castShadow = sq.receiveShadow = true; sq.matrixAutoUpdate = false; sq.userData.full = a.I.slice(); sq.userData.reach = laid * Math.min(k, 2); sq.userData.shadowCascades = [0, 1]; group.add(sq); squares.push(sq); for (const [it, i0, n] of marks) (it.laid ??= []).push({ sq, i0, n });
      }
      for (const f of still) { f.at.fill(-2); f.dirty = true; }
    } finally { end(); }
  }
  const last = new THREE.Vector3(1e9, 0, 0);
  return {
    add, settle, flocks, squares,
    // sorted again only when the camera has moved 5 m, so a held frame never changes
    update(camera, force) { if (camera) { camera.getWorldPosition(V); if (V.distanceToSquared(last) > 25) { last.copy(V); force = true; } } for (const f of flocks) if (force || f.dirty) fill(f, last); if (force) for (const s of squares) s.visible = s.geometry.boundingBox.distanceToPoint(last) < s.userData.reach; },
    settled: () => (jobs === 0 ? Promise.resolve() : new Promise((r) => waiting.push(r))),
  };
}
