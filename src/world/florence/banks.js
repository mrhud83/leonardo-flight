// The shores of the Arno before the embankments: bars of gravel and sand, mud, rough grass, laid over the ground along bank.json (tools/florence/life.py).
import * as THREE from 'three';
import { geometry, oneMaterial } from './one.js';
import { NAMES } from './surfaces.js';

const id = (n) => NAMES.indexOf(n), GRAVEL = id('gravel'), SAND = id('sand'), EARTH = id('earth'), GRASS = id('grass');
const h = (n) => { const s = Math.sin(n * 91.73 + 3.1) * 47453.5453; return s - Math.floor(s); };
export async function createBanks({ base = './', mats, heightAt, group }) {
  const B = await (await fetch(base + 'data/florence/landmarks/bank.json')).json(), cells = new Map(), RINGS = [0.55, 1], SEG = 11;
  B.forEach(([x, z, nx, nz, pool], i) => {
    const wide = 0.5 + 0.5 * Math.sin(i * 0.071) * Math.sin(i * 0.023 + 1);                      // stretches with broad shoals, stretches with hardly any
    const lay = [[GRAVEL, -0.4 + 1.6 * h(i), 4 + 7 * h(i + .1), 1.3 + 3.2 * wide * h(i + .2), 0.20, h(i + .3) < 0.30 + 0.5 * wide], [SAND, 0.4 + 2 * h(i + .4), 3 + 6 * h(i + .5), 0.9 + 1.8 * wide, 0.12, h(i + .6) < 0.16 + 0.3 * wide], [EARTH, 3 + 5 * h(i + .7), 3 + 6 * h(i + .8), 1.2 + 2.2 * h(i + .9), 0.10, h(i + 1.1) < 0.45], [GRASS, 4 + 10 * h(i + 1.2), 2.5 + 5 * h(i + 1.3), 1.3 + 2.2 * h(i + 1.4), 0.14, h(i + 1.5) < 0.75], [GRASS, 7 + 9 * h(i + 1.6), 2 + 5 * h(i + 1.7), 1.2 + 2 * h(i + 1.8), 0.14, h(i + 1.9) < 0.6]];
    lay.forEach(([m, o, a, b, up, on], q) => {
      if (!on) return; const cx = x + nx * o, cz = z + nz * o, key = Math.floor(cx / 800) + ',' + Math.floor(cz / 800); if (!cells.has(key)) cells.set(key, { P: [], N: [], U: [], C: [], M: [], I: [] }); const G = cells.get(key), v0 = G.P.length / 3, s = i * 7.7 + q * 31.3, tone = 0.8 + 0.4 * h(s);
      const put = (r, k) => { const t = k / SEG * 6.28319, e = 1 + 0.16 * Math.sin(t * 2 + s) + 0.12 * Math.sin(t * 3 + s * 1.7) + 0.10 * Math.sin(t * 5 + s * 2.3), u = Math.cos(t) * a * r * e, w = Math.sin(t) * b * r * e, X = cx - nz * u + nx * w, Z = cz + nx * u + nz * w, g = heightAt(X, Z), y = g + (r > 0.99 ? 0.03 : up * (1 - r * r) + 0.03 + 0.05 * h(s + k + r * 9)), d = 0.6, wet = Math.min(1, Math.max(0, (y - pool - 0.05) / 0.55)), c = 128 * tone * (0.45 + 0.55 * wet) * (0.86 + 0.28 * h(s + k * 1.3 + r * 5)), sx = (heightAt(X + d, Z) - heightAt(X - d, Z)) / (2 * d), sz = (heightAt(X, Z + d) - heightAt(X, Z - d)) / (2 * d), l = Math.hypot(sx, 1, sz);
        G.P.push(X, y, Z); G.N.push(-sx / l * 127, 127 / l, -sz / l * 127, 0); G.U.push(X, Z); G.C.push(...(m === GRASS ? [c * (0.62 + 0.22 * h(s + 2)), c * 0.80, c * 0.50] : [c, c * 0.97, c * 0.92]).map((e2) => Math.min(255, e2)), 255); G.M.push(m === GRASS ? EARTH : m, 0, r > 0.99 ? 255 : r > 0 ? (m === GRASS ? 130 : 60) : 20, 0); };
      put(0, 0); for (const r of RINGS) for (let k = 0; k < SEG; k++) put(r, k);
      for (let k = 0; k < SEG; k++) { const n = (k + 1) % SEG; G.I.push(v0, v0 + 1 + n, v0 + 1 + k); for (let r = 0; r < RINGS.length - 1; r++) { const p = v0 + 1 + r * SEG, w = p + SEG; G.I.push(p + k, p + n, w + k, p + n, w + n, w + k); } }
    });
  });
  const mat = oneMaterial(mats), out = []; let tris = 0;
  for (const G of cells.values()) { const g = geometry({ P: new Float32Array(G.P), N: new Int8Array(G.N), U: new Float32Array(G.U), C: new Uint8Array(G.C), M: new Uint8Array(G.M), I: new Uint32Array(G.I) }), m = new THREE.Mesh(g, mat); m.name = 'shore'; m.receiveShadow = true; m.castShadow = false; m.userData.noCast = true; m.matrixAutoUpdate = false; group.add(m); out.push(m); tris += G.I.length / 3; }
  return { meshes: out, tris };
}
