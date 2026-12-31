// Nibbio craft: loads the sculpted wooden pilot (tools/craft/sculpt.py) and lays it out for the machine's vertex program.
// Colour comes from the same photographs, projected along three axes of each part, so the grain runs straight through a limb as in a piece cut from a plank.
import { BONE } from './parts.js';
// the wanted level first, then the nearest one: a file that is not there yet must not stop the page
const LEVELS = ['low', 'medium', 'high', 'ultra', 'cine'];
const nearest = q => { const i = Math.max(0, LEVELS.indexOf(q)); return [...LEVELS].sort((a, b) => Math.abs(LEVELS.indexOf(a) - i) - Math.abs(LEVELS.indexOf(b) - i)); };
export async function loadPilot(THREE, quality, base = new URL('../../tex/craft/pilot/', import.meta.url).href) {
  let buf = null; for (const q of nearest(quality)) { const r = await fetch(`${base}pilot-${q}.bin`).catch(() => null); if (r?.ok) { buf = await r.arrayBuffer(); break; } } if (!buf) throw new Error('no pilot file in ' + base); const m = new Uint8Array(buf, 0, 2);
  if (m[0] === 0x1f && m[1] === 0x8b) buf = await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const hl = new Uint32Array(buf, 0, 1)[0], H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))); let o = 4 + hl, nv = 0, nt = 0; for (const p of H) { nv += p.nv; nt += p.nt; }
  const P = new Float32Array(nv * 3), N = new Int8Array(nv * 3), T = new Int8Array(nv * 4), U = new Float32Array(nv * 2), C = new Uint8Array(nv * 4), A = new Float32Array(nv * 4), I = new Uint32Array(nt * 3), take = (K, n) => { const a = new K(buf, o, n); o += Math.ceil(n * K.BYTES_PER_ELEMENT / 4) * 4; return a; }; let v = 0, q = 0;
  for (const h of H) {
    const n = h.nv, p = take(Uint16Array, n * 3), nr = take(Int8Array, n * 3), c = take(Uint8Array, n * 4), t = take(h.wide ? Uint32Array : Uint16Array, h.nt * 3), id = Array.isArray(BONE[h.part]) ? BONE[h.part][h.side] : BONE[h.part]; let [X, Y, G] = h.frame;
    if (X[0] * (Y[1] * G[2] - Y[2] * G[1]) + X[1] * (Y[2] * G[0] - Y[0] * G[2]) + X[2] * (Y[0] * G[1] - Y[1] * G[0]) < 0) X = X.map(x => -x);
    const ox = h.seed * 1.7, ot = h.seed * 2.9;
    for (let i = 0; i < n; i++) {
      const k = v + i, w = [0, 1, 2].map(a => h.lo[a] + (h.hi[a] - h.lo[a]) * p[a * n + i] / 65535), d = [0, 1, 2].map(a => w[a] - h.origin[a]), m = [nr[i] / 127, nr[n + i] / 127, nr[2 * n + i] / 127], dot = e => d[0] * e[0] + d[1] * e[1] + d[2] * e[2], nd = e => m[0] * e[0] + m[1] * e[1] + m[2] * e[2];
      for (let a = 0; a < 3; a++) { P[k * 3 + a] = w[a]; N[k * 3 + a] = nr[a * n + i]; T[k * 4 + a] = Math.round(G[a] * 127); C[k * 4 + a] = c[a * n + i]; } T[k * 4 + 3] = h.layer; C[k * 4 + 3] = c[3 * n + i];
      U[k * 2] = dot(X) + ox; U[k * 2 + 1] = dot(G) + ot; A[k * 4] = nd(Y) >= 0 ? .25 : 0; A[k * 4 + 1] = id; A[k * 4 + 2] = dot(Y) + ox * 1.3; A[k * 4 + 3] = nd(X);
    }
    for (let i = 0; i < h.nt; i++) for (let a = 0; a < 3; a++) I[q++] = v + t[a * h.nt + i]; v += n;
  }
  const g = new THREE.BufferGeometry(); for (const [k, a, s, z] of [['position', P, 3], ['normal', N, 3, true], ['aT', T, 4], ['uv', U, 2], ['aC', C, 4, true], ['aA', A, 4]]) g.setAttribute(k, new THREE.BufferAttribute(a, s, !!z)); g.setIndex(new THREE.BufferAttribute(I, 1));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, .3), 5); g.boundingBox = new THREE.Box3(new THREE.Vector3(-4, -1, -2), new THREE.Vector3(4, 2, 3)); return g;
}
