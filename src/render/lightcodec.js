// src/render/lightcodec.js — how baked light is stored. Used by tools/light/run.mjs (writes) and light.js (reads, in a worker: this same file is the worker).
// A piece holds some bricks of 9 x 5 x 9 probes with six colours each. Neighbouring bricks share the probes on their common faces: each is stored once.
// Green is kept as a logarithm, 10 steps a stop; red and blue as their distance from it, 8 steps a stop: no value moves by more than 4.5 % (or a thousandth of the brightest light).
// Every plane is written as differences along x, and the whole is gzipped. File: brightest value (float), then 6 planes green, 6 red, 6 blue, one byte a probe.
export const NX = 9, NY = 5, NZ = 9, BN = NX * NY * NZ; const SG = 10, SC = 8, ZERO = 225, EPS = 0.001;
// at: brick corners in bricks (4 numbers each, the last unused). Returns for every probe of every brick its place in the piece
export function layout(at) {
  const n = at.length / 4, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { const v = at[i * 4 + k]; lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); }
  const gx = (hi[0] - lo[0] + 1) * 8 + 1, gy = (hi[1] - lo[1] + 1) * 4 + 1, gz = (hi[2] - lo[2] + 1) * 8 + 1, id = new Int32Array(gx * gy * gz).fill(-1), place = new Int32Array(n * BN); let count = 0;
  const each = (f) => { for (let i = 0; i < n; i++) { const o = ((at[i * 4 + 1] - lo[1]) * 4 * gz + (at[i * 4 + 2] - lo[2]) * 8) * gx + (at[i * 4] - lo[0]) * 8; let p = i * BN; for (let z = 0; z < NZ; z++) for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) f(p++, o + (y * gz + z) * gx + x); } };
  each((p, g) => { id[g] = 0; }); for (let g = 0; g < id.length; g++) if (id[g] === 0) id[g] = count++; each((p, g) => { place[p] = id[g]; }); return { place, count, n };
}
const P2 = Float64Array.from({ length: 32 }, (_, e) => 2 ** (e - 24));
export const unpack = (v, o) => { const s = P2[v >>> 27]; o[0] = (v & 511) * s; o[1] = (v >>> 9 & 511) * s; o[2] = (v >>> 18 & 511) * s; };
export function pack(r, g, b) { const m = Math.max(r, g, b); if (!(m > 0)) return 0; let e = Math.max(-16, Math.floor(Math.log2(m))) + 1, s = 2 ** (e - 9); if (Math.floor(m / s + 0.5) > 511) { e++; s *= 2; } return (Math.min(511, Math.round(r / s)) | Math.min(511, Math.round(g / s)) << 9 | Math.min(511, Math.round(b / s)) << 18 | (e + 15) << 27) >>> 0; }
// get(brick) -> Uint32Array(6 * BN), colours as RGB9E5 in the order direction, z, y, x
export function encode(at, get) {
  const L = layout(at), N = L.count, v = new Uint32Array(N * 6), c = [0, 0, 0]; let top = 1e-9; for (let i = 0; i < L.n; i++) { const s = get(i); for (let k = 0; k < 6; k++) for (let p = 0; p < BN; p++) v[k * N + L.place[i * BN + p]] = s[k * BN + p]; }
  for (const x of v) { unpack(x, c); if (c[1] > top) top = c[1]; } const out = new Uint8Array(4 + 18 * N), e = EPS * top; new DataView(out.buffer).setFloat32(0, top, true); const lim = (x, a, b) => Math.min(b, Math.max(a, Math.round(x)));
  for (let k = 0; k < 6; k++) { let a = 0, b = 0, d = 0; for (let p = 0; p < N; p++) { unpack(v[k * N + p], c); let g = 0, r = 0, l = 0; if (c[0] + c[1] + c[2] > 0) { g = lim(Math.log2((c[1] + e) / top) * SG + ZERO, 1, 255); const G = top * 2 ** ((g - ZERO) / SG); r = lim(Math.log2((c[0] + e) / G) * SC, -100, 100); l = lim(Math.log2((c[2] + e) / G) * SC, -100, 100); }
    out[4 + k * N + p] = g - a; out[4 + (6 + k) * N + p] = r - b; out[4 + (12 + k) * N + p] = l - d; a = g; b = r; d = l; } }
  return out;
}
// -> one box of 54 x 5 x 9 colours a brick (the six directions side by side), ready for the texture
export function decode(at, bytes) {
  const L = layout(at), N = L.count; if (bytes.length !== 4 + 18 * N) throw new Error('baked light: a piece does not fit its plan'); const top = new DataView(bytes.buffer, bytes.byteOffset).getFloat32(0, true), e = EPS * top, G = Float64Array.from({ length: 256 }, (_, i) => top * 2 ** ((i - ZERO) / SG)), C = Float64Array.from({ length: 256 }, (_, i) => 2 ** ((i << 24 >> 24) / SC)), v = new Uint32Array(N * 6), out = new Uint32Array(L.n * BN * 6);
  for (let k = 0; k < 6; k++) { let a = 0, b = 0, d = 0; const o = 4 + k * N; for (let p = 0; p < N; p++) { a = a + bytes[o + p] & 255; b = b + bytes[o + 6 * N + p] & 255; d = d + bytes[o + 12 * N + p] & 255; if (a) v[k * N + p] = pack(Math.max(0, G[a] * C[b] - e), Math.max(0, G[a] - e), Math.max(0, G[a] * C[d] - e)); } }
  for (let i = 0; i < L.n; i++) for (let z = 0; z < NZ; z++) for (let y = 0; y < NY; y++) for (let k = 0; k < 6; k++) { const o = (i * NZ * NY + z * NY + y) * NX * 6 + k * NX, p = i * BN + (z * NY + y) * NX; for (let x = 0; x < NX; x++) out[o + x] = v[k * N + L.place[p + x]]; }
  return out;
}
export async function fetchPiece(url, at) { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); let b = new Uint8Array(await r.arrayBuffer()); const bytes = b.length; if (b[0] === 0x1f && b[1] === 0x8b) b = new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); return { bytes, data: decode(at, b) }; }
if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) self.onmessage = async ({ data: m }) => { try { const o = await fetchPiece(m.url, m.at); self.postMessage({ id: m.id, ...o }, [o.data.buffer]); } catch (e) { self.postMessage({ id: m.id, error: e.message }); } };
