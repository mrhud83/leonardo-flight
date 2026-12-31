// Five centuries of hands and weather, for the film models. Takes a model with ruler edges and gives back one whose walls lean and swell a little, whose
// roof lines sag, and whose sharp outer corners are worn round and chipped, as real vertices. Nothing is random at run time: the same place always wears alike.
//   age(geometry, matrix, { eye: Vector3 | null, at: Vector3, kind: name of the surface, warp, sag, seed }) -> BufferGeometry in the space after `matrix`
import * as THREE from 'three';

// width of the worn edge in metres, share of it that is chipped, fresh stone showing at the edge
const WEAR = { stone_pietraforte: [.022, .85, 1.16], trim_pietraforte: [.018, .7, 1.12], stone_serena: [.016, .7, 1.10], trim_serena: [.013, .6, 1.08], stone_travertine: [.018, .7, 1.1], stone_rubble: [.03, .9, 1.1], brick_medieval: [.016, .8, 1.12], marble_white: [.009, .45, 1.05], marble_aged: [.010, .5, 1.05], marble_green: [.007, .5, 1.12], marble_pink: [.007, .5, 1.1], wood_dark: [.010, .35, 1.25], wood_grey: [.010, .35, 1.2], terracotta: [.008, .5, 1.1], roof_coppo: [.006, .6, 1.1], bronze_verdigris: [.004, .1, 1.2], iron: [.003, .1, 1] };
const PLASTER = [.024, .55, 1.03];
const wearOf = (n) => WEAR[n] ?? (n.startsWith('wall_plaster') ? PLASTER : /cloth|rope|glass|interior|gravel|earth|grass|water|sand|gold/.test(n) ? null : [.012, .5, 1.08]);

const h3 = (x, y, z) => { let n = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1440662683)) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export function noise(x, y, z) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
  const a = h3(i, j, k), b = h3(i + 1, j, k), c = h3(i, j + 1, k), d = h3(i + 1, j + 1, k), e = h3(i, j, k + 1), f = h3(i + 1, j, k + 1), g = h3(i, j + 1, k + 1), h = h3(i + 1, j + 1, k + 1);
  return ((a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v) * (1 - w) + ((e + (f - e) * u) * (1 - v) + (g + (h - g) * u) * v) * w; }
const swell = (x, y, z, s) => (noise(x / 7.3 + s, y / 5.1, z / 7.3) - .5) * 1.4 + (noise(x / 2.7, y / 2.1 + s, z / 2.7) - .5) * .6;
/** slow lean, swelling and sagging: a function of place alone, so that parts which touch stay together. out += offset */
export function bend(P, i, o, base) {
  const x = P[i], y = P[i + 1], z = P[i + 2], up = Math.min(1, Math.max(0, (y - base) / 5)), a = o.warp * up, s = o.seed ?? 0;
  P[i] = x + swell(x, y, z, s + 3.1) * a; P[i + 2] = z + swell(x, y, z, s + 91.7) * a; P[i + 1] = y + ((noise(x / 4.3 + s, y / 9, z / 4.3) - .5) * 1.5 + (noise(x / 1.7, y / 5 + s, z / 1.7) - .5) * .5) * o.sag * up;
}
const read = (a, n) => { if (!a) return null; const c = a.itemSize, out = new Float32Array(a.count * n); for (let i = 0; i < a.count; i++) { out[i * n] = a.getX(i); if (n > 1) out[i * n + 1] = a.getY(i); if (n > 2) out[i * n + 2] = a.getZ(i); if (n > 3) out[i * n + 3] = c > 3 ? a.getW(i) : 1; } return out; };
class Buf { constructor(T, n) { this.a = new T(n); this.n = 0; } need(k) { if (this.n + k > this.a.length) { const b = new this.a.constructor(Math.max(this.a.length * 1.7 | 0, this.n + k)); b.set(this.a); this.a = b; } } }

export function age(g, matrix, o) {
  const P = read(g.attributes.position, 3), N = read(g.attributes.normal, 3), U = read(g.attributes.uv, 2), C = read(g.attributes.color, 4), I = g.index.array, nv = P.length / 3, nt = I.length / 3, w = wearOf(o.kind), eye = o.eye, reach = o.reach ?? 110;
  { const e = matrix.elements, v = new THREE.Vector3(), nm = new THREE.Matrix3().getNormalMatrix(matrix); for (let i = 0; i < nv; i++) { v.fromArray(P, i * 3).applyMatrix4(matrix).toArray(P, i * 3); v.fromArray(N, i * 3).applyMatrix3(nm).normalize().toArray(N, i * 3); } }
  const base = o.base ?? 0, finish = (pos, nor, uv, col, idx) => {
    for (let i = 0; i < pos.length; i += 3) bend(pos, i, o, base); const q = new THREE.BufferGeometry(), n16 = new Int16Array(nor.length); for (let i = 0; i < nor.length; i++) n16[i] = Math.max(-1, Math.min(1, nor[i])) * 32767;
    q.setAttribute('position', new THREE.BufferAttribute(pos, 3)); q.setAttribute('normal', new THREE.BufferAttribute(n16, 3, true)); if (uv) q.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); if (col) { const c8 = new Uint8Array(col.length); for (let i = 0; i < col.length; i++) c8[i] = Math.max(0, Math.min(1, col[i])) * 255 + .5; q.setAttribute('color', new THREE.BufferAttribute(c8, 4, true)); } q.setIndex(new THREE.BufferAttribute(idx, 1)); q.computeBoundingSphere(); q.computeBoundingBox(); return q; };
  if (!w || !C || !U || !eye) return finish(P, N, U, C, new Uint32Array(I));
  // one number for each place
  const size = 1 << Math.ceil(Math.log2(nv * 2.2 + 16)), slot = new Int32Array(size).fill(-1), W = new Int32Array(nv), rep = [], K = 2500; let nw = 0; const wp = new Int32Array(nv);
  for (let i = 0; i < nv; i++) { const a = Math.round(P[i * 3] * K), b = Math.round(P[i * 3 + 1] * K), c = Math.round(P[i * 3 + 2] * K); let h = (Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791)); h ^= h >>> 15; h &= size - 1; for (;;) { const s = slot[h]; if (s < 0) { slot[h] = i; W[i] = nw; wp[nw++] = i; break; } if (Math.round(P[s * 3] * K) === a && Math.round(P[s * 3 + 1] * K) === b && Math.round(P[s * 3 + 2] * K) === c) { W[i] = W[s]; break; } h = (h + 1) & (size - 1); } }
  // flat normals, twins across each edge
  const fn = new Float32Array(nt * 3), area = new Float32Array(nt); for (let t = 0; t < nt; t++) { const a = I[t * 3] * 3, b = I[t * 3 + 1] * 3, c = I[t * 3 + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2]; const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z) || 1e-9; fn[t * 3] = x / l; fn[t * 3 + 1] = y / l; fn[t * 3 + 2] = z / l; area[t] = l; }
  const es = 1 << Math.ceil(Math.log2(nt * 3.4 + 16)), eh = new Int32Array(es).fill(-1), twin = new Int32Array(nt * 3).fill(-1);      // -1 alone, -2 more than two
  for (let e = 0; e < nt * 3; e++) { const t = e / 3 | 0, a = W[I[e]], b = W[I[t * 3 + (e + 1) % 3]]; if (a === b) continue; const lo = Math.min(a, b), hi = Math.max(a, b); let h = Math.imul(lo, 73856093) ^ Math.imul(hi, 19349663); h ^= h >>> 14; h &= es - 1;
    for (;;) { const f = eh[h]; if (f < 0) { eh[h] = e; break; } const t2 = f / 3 | 0, c = W[I[f]], d = W[I[t2 * 3 + (f + 1) % 3]]; if ((c === lo && d === hi) || (c === hi && d === lo)) { if (twin[f] === -1) { twin[f] = e; twin[e] = f; } else { if (twin[f] >= 0) twin[twin[f]] = -2; twin[f] = twin[e] = -2; } break; } h = (h + 1) & (es - 1); } }
  // sharp outer edges in reach of the lens
  const wide = new Float32Array(nw), sharp = new Float32Array(nt * 3), ax = new Float32Array(nw * 3), far = (x, y, z) => Math.hypot(x - eye.x, y - eye.y, z - eye.z);
  for (let e = 0; e < nt * 3; e++) {
    const f = twin[e]; if (f < e) continue; const t = e / 3 | 0, t2 = f / 3 | 0, d = fn[t * 3] * fn[t2 * 3] + fn[t * 3 + 1] * fn[t2 * 3 + 1] + fn[t * 3 + 2] * fn[t2 * 3 + 2]; if (d > .82) continue;
    const ia = I[e], ib = I[t * 3 + (e + 1) % 3], ic = I[t * 3 + (e + 2) % 3], ja = I[f], jc = I[t2 * 3 + (f + 2) % 3], a = ia * 3, b = ib * 3, c = jc * 3;
    if ((P[c] - P[a]) * fn[t * 3] + (P[c + 1] - P[a + 1]) * fn[t * 3 + 1] + (P[c + 2] - P[a + 2]) * fn[t * 3 + 2] > -.0008) continue;      // an inner corner
    { const s = W[ia] === W[ja] ? ja : I[t2 * 3 + (f + 1) % 3], q = ia * 3, r = s * 3; if (N[q] * N[r] + N[q + 1] * N[r + 1] + N[q + 2] * N[r + 2] > .93) continue; }      // already round
    const L = Math.hypot(P[a] - P[b], P[a + 1] - P[b + 1], P[a + 2] - P[b + 2]); if (L < .03) continue; const D = far((P[a] + P[b]) / 2, (P[a + 1] + P[b + 1]) / 2, (P[a + 2] + P[b + 2]) / 2); if (D > reach) continue;
    let r = Math.max(w[0], Math.min(D * .00045, w[0] * 2)); r = Math.min(r, .28 * area[t] / L, .28 * area[t2] / L); if (r < .0015) continue; sharp[e] = sharp[f] = r;
    for (const i of [W[ia], W[ib]]) { wide[i] = wide[i] ? Math.min(wide[i], r) : r; for (let k = 0; k < 3; k++) ax[i * 3 + k] += fn[t * 3 + k] + fn[t2 * 3 + k]; }
  }
  // plaster corners where two walls meet that were drawn apart: each side takes half of the same round, so that they meet again
  const lone = new Map(); if (o.kind.startsWith('wall_plaster')) for (let e = 0; e < nt * 3; e++) { if (twin[e] !== -1) continue; const t = e / 3 | 0, a = I[e] * 3, b = I[t * 3 + (e + 1) % 3] * 3, dy = P[b + 1] - P[a + 1], dx = P[b] - P[a], dz = P[b + 2] - P[a + 2], L = Math.hypot(dx, dy, dz); if (L < .25 || Math.abs(dy) < .96 * L || Math.abs(fn[t * 3 + 1]) > .1) continue; if (far((P[a] + P[b]) / 2, (P[a + 1] + P[b + 1]) / 2, (P[a + 2] + P[b + 2]) / 2) > reach) continue; const r = Math.min(w[0], .28 * area[t] / L); if (r < .004) continue;
    const ox = (dy * fn[t * 3 + 2] - dz * fn[t * 3 + 1]) / L, oy = (dz * fn[t * 3] - dx * fn[t * 3 + 2]) / L, oz = (dx * fn[t * 3 + 1] - dy * fn[t * 3]) / L; sharp[e] = r; const m = [fn[t * 3] + ox, fn[t * 3 + 1] + oy, fn[t * 3 + 2] + oz]; lone.set(e, m); for (const i of [W[I[e]], W[I[t * 3 + (e + 1) % 3]]]) { wide[i] = wide[i] ? Math.min(wide[i], r) : r; for (let k = 0; k < 3; k++) ax[i * 3 + k] += m[k]; } }
  const p = new Buf(Float32Array, nv * 4), n = new Buf(Float32Array, nv * 4), u = new Buf(Float32Array, nv * 3), c = new Buf(Float32Array, nv * 5), ix = new Buf(Uint32Array, nt * 5); let m = 0;
  const put = (x, y, z, nx, ny, nz, s, q, r, gg, b, al) => { p.need(3); n.need(3); u.need(2); c.need(4); p.a[p.n++] = x; p.a[p.n++] = y; p.a[p.n++] = z; const l = Math.hypot(nx, ny, nz) || 1; n.a[n.n++] = nx / l; n.a[n.n++] = ny / l; n.a[n.n++] = nz / l; u.a[u.n++] = s; u.a[u.n++] = q; c.a[c.n++] = r; c.a[c.n++] = gg; c.a[c.n++] = b; c.a[c.n++] = al; return m++; };
  const face = (a, b, d) => { ix.need(3); ix.a[ix.n++] = a; ix.a[ix.n++] = b; ix.a[ix.n++] = d; };
  // how far the edge has gone at a place: worn everywhere a little, broken away here and there
  const gone = (x, y, z, r) => { const k = noise(x * 5.3, y * 5.3, z * 5.3), f = noise(x * 19, y * 19, z * 19), big = noise(x * 1.1 + 7, y * 1.1, z * 1.1); return r * (.28 + .25 * f + Math.max(0, k - (1 - w[1] * .55)) * 5.5 * (.4 + big)); };
  const keep = new Int32Array(nv).fill(-1), same = (i) => (keep[i] < 0 ? keep[i] = put(P[i * 3], P[i * 3 + 1], P[i * 3 + 2], N[i * 3], N[i * 3 + 1], N[i * 3 + 2], U[i * 2], U[i * 2 + 1], C[i * 4], C[i * 4 + 1], C[i * 4 + 2], C[i * 4 + 3]) : keep[i]);
  // a point of the triangle by its shares of the three corners, moved and shaded as told
  let T = [0, 0, 0]; const pt = (a, b, d, dx, dy, dz, nx, ny, nz, mixN, light) => { const i = T[0], j = T[1], k = T[2], v = (A, s, q) => A[i * s + q] * a + A[j * s + q] * b + A[k * s + q] * d; return put(v(P, 3, 0) + dx, v(P, 3, 1) + dy, v(P, 3, 2) + dz, v(N, 3, 0) * (1 - mixN) + nx * mixN, v(N, 3, 1) * (1 - mixN) + ny * mixN, v(N, 3, 2) * (1 - mixN) + nz * mixN, v(U, 2, 0), v(U, 2, 1), v(C, 4, 0) * light, v(C, 4, 1) * light, v(C, 4, 2) * light, v(C, 4, 3)); };
  const bary = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  for (let t = 0; t < nt; t++) {
    T = [I[t * 3], I[t * 3 + 1], I[t * 3 + 2]]; const S = [sharp[t * 3], sharp[t * 3 + 1], sharp[t * 3 + 2]], w0 = [W[T[0]], W[T[1]], W[T[2]]], fl = w0.map((q) => wide[q]);
    if (!fl[0] && !fl[1] && !fl[2]) { face(same(T[0]), same(T[1]), same(T[2])); continue; }
    const len = [0, 1, 2].map((e) => { const a = T[e] * 3, b = T[(e + 1) % 3] * 3; return Math.hypot(P[a] - P[b], P[a + 1] - P[b + 1], P[a + 2] - P[b + 2]) || 1e-6; }), H = [0, 1, 2].map((e) => area[t] / len[e]);
    // the outer corner itself
    const corner = [0, 1, 2].map((k) => { if (!fl[k]) return same(T[k]); const q = w0[k] * 3, l = Math.hypot(ax[q], ax[q + 1], ax[q + 2]) || 1, i = T[k] * 3, r = gone(P[i], P[i + 1], P[i + 2], fl[k]) * 1.25; return pt(...bary[k], -ax[q] / l * r, -ax[q + 1] / l * r, -ax[q + 2] / l * r, ax[q] / l, ax[q + 1] / l, ax[q + 2] / l, .8, w[2]); });
    const inner = [0, 1, 2].map((k) => {            // first and last point of this corner on the flat inside
      const out = k, inn = (k + 2) % 3, so = S[out], si = S[inn]; if (!fl[k]) return [corner[k], corner[k], bary[k], bary[k]]; const nxt = bary[(k + 1) % 3], prv = bary[(k + 2) % 3], me = bary[k], cut = (to, L) => { const f = Math.min(.33, fl[k] / L), b = lerp3(me, to, f); return [pt(...b, 0, 0, 0, 0, 0, 0, 0, 1), b]; };
      if (so && si) { const b = [0, 0, 0]; b[(k + 1) % 3] = Math.min(.3, si / H[inn]); b[(k + 2) % 3] = Math.min(.3, so / H[out]); b[k] = 1 - b[(k + 1) % 3] - b[(k + 2) % 3]; const i = pt(...b, 0, 0, 0, 0, 0, 0, 0, 1); return [i, i, b, b]; }
      if (so) { const [i, b] = cut(prv, len[inn]); return [i, i, b, b]; } if (si) { const [i, b] = cut(nxt, len[out]); return [i, i, b, b]; }
      const [i, b] = cut(prv, len[inn]), [j, d] = cut(nxt, len[out]); face(corner[k], j, i); return [i, j, b, d]; });
    const ring = []; let rows = 0;
    for (let k = 0; k < 3; k++) {
      ring.push(inner[k][0]); if (inner[k][1] !== inner[k][0]) ring.push(inner[k][1]); const q = (k + 1) % 3; if (!S[k]) continue; rows++;
      const L = len[k], a = T[k] * 3, b = T[q] * 3, D = far((P[a] + P[b]) / 2, (P[a + 1] + P[b + 1]) / 2, (P[a + 2] + P[b + 2]) / 2), n1 = Math.max(1, Math.min(160, Math.round(L / Math.max(.035, D * .0032)))), f = twin[t * 3 + k], t2 = f / 3 | 0, al = lone.get(t * 3 + k); let mx = al ? al[0] : fn[t * 3] + fn[t2 * 3], my = al ? al[1] : fn[t * 3 + 1] + fn[t2 * 3 + 1], mz = al ? al[2] : fn[t * 3 + 2] + fn[t2 * 3 + 2]; const l = Math.hypot(mx, my, mz) || 1; mx /= l; my /= l; mz /= l;
      let o0 = corner[k], i0 = inner[k][1]; const turn = w0[k] > w0[q];
      for (let s = 1; s <= n1; s++) {
        let o1, i1; if (s === n1) { o1 = corner[q]; i1 = inner[q][0]; } else {
          const h = turn ? 1 - s / n1 : s / n1, z = turn ? 1 - h : h, X = turn ? b : a, Y = turn ? a : b, x = P[X] + (P[Y] - P[X]) * h, y = P[X + 1] + (P[Y + 1] - P[X + 1]) * h, zz = P[X + 2] + (P[Y + 2] - P[X + 2]) * h, r = gone(x, y, zz, S[k]);
          const j = noise(x * 23 + 5, y * 23, zz * 23) - .5, jj = noise(x * 23, y * 23 + 9, zz * 23) - .5; o1 = pt(...lerp3(bary[k], bary[q], z), -mx * r, -my * r, -mz * r, mx + j * .5, my + jj * .5, mz - j * .4, .85, 1 + (w[2] - 1) * (.5 + r / S[k]));
          const ib = lerp3(inner[k][3], inner[q][2], z), deep = (noise(x * 11, y * 11, zz * 11 + t % 7) - .35) * .8, c3 = (k + 2) % 3, bb = [...ib]; bb[c3] = Math.max(.004, bb[c3] * (1 + deep)); const su = bb[k] + bb[q], ss = (1 - bb[c3]) / (su || 1); bb[k] *= ss; bb[q] *= ss; i1 = pt(...bb, 0, 0, 0, 0, 0, 0, 0, 1);      // the plate's own normal: any tilt here would spread over the whole plate as a star of rays
          ring.push(i1); }
        face(o0, o1, i1); face(o0, i1, i0); o0 = o1; i0 = i1; }
    }
    if (ring.length === 3) face(ring[0], ring[1], ring[2]); else if (rows < 2 && ring.length < 60) { let k0 = 0; if (S[0]) k0 = ring.length - 1; else if (S[1]) k0 = 0; else if (S[2]) k0 = ring.indexOf(inner[1][0]); for (let s = 1; s < ring.length - 1; s++) face(ring[k0], ring[(k0 + s) % ring.length], ring[(k0 + s + 1) % ring.length]); }
    else { const s = [0, 0, 0]; for (let k = 0; k < 3; k++) for (let q = 0; q < 3; q++) s[q] += (inner[k][2][q] + inner[k][3][q]) / 6; const mid = pt(...s, 0, 0, 0, 0, 0, 0, 0, 1); for (let k = 0; k < ring.length; k++) face(mid, ring[k], ring[(k + 1) % ring.length]); }
  }
  return finish(p.a.slice(0, p.n), n.a.slice(0, n.n), u.a.slice(0, u.n), c.a.slice(0, c.n), ix.a.slice(0, ix.n));
}
