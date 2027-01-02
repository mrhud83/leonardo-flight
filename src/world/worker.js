// Off the main thread: building geometry at every level of detail, the sky-visibility map, tree lists. Messages: { id, cmd, ... } -> { id, ...result }
import { parse, buildBatch } from './worker-geo.js';
export async function gunzip(buf) { return new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
let recs = new Map(), folded = false, TILE = 256, drop = new Set(), polys = [];
const inPoly = (P, x, z) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) if ((P[i][1] > z) !== (P[j][1] > z) && x < (P[j][0] - P[i][0]) * (z - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) c = !c; return c; };
const at = (x, z) => polys.some((p) => inPoly(p, x, z));
const buffers = (o, L = []) => { for (const k in o) { const v = o[k]; if (ArrayBuffer.isView(v)) L.push(v.buffer); else if (v && typeof v === 'object' && !Array.isArray(v)) buffers(v, L); } return L; };

// positions as 16-bit steps of one scale for roof and wall together (under 2 cm in the far squares, under 5 mm near); far: the metres along the surface as 16-bit floats too
function pack(r, far) {
  let S = 1; for (const d of [r.roof, r.wall]) for (const v of d.position) { const a = Math.abs(v); if (a > S) S = a; }
  for (const d of [r.roof, r.wall]) { const p = d.position, n = p.length / 3, q = new Int16Array(n * 4), k = 32767 / S; for (let i = 0; i < n; i++) { q[i * 4] = Math.round(p[i * 3] * k); q[i * 4 + 1] = Math.round(p[i * 3 + 1] * k); q[i * 4 + 2] = Math.round(p[i * 3 + 2] * k); } d.position = q; if (far && typeof Float16Array !== 'undefined') for (const a of ['uv', 'aEdge'])      /* not aWall: it holds whole numbers beyond what 16-bit floats can count */ if (d[a]) d[a] = new Float16Array(d[a]); }
  r.scale = S; return r;
}

const CMD = {
  async records({ blob, index, small }) { TILE = index.tile; folded = !!small; for (const t of index.tiles) { const u = await gunzip(blob.slice(t.at, t.at + t.size)); recs.set(t.i + ',' + t.j, small ? u.buffer : parse(u.buffer, (t.i + 0.5) * TILE, (t.j + 0.5) * TILE)); } return { n: recs.size }; },
  drop(m) { drop = new Set(m.ids); polys = m.polys; return {}; },
  // span: how many tiles on a side
  build({ i, j, span, detail, facades, planes, rafters, sub, small }) { const L = []; for (let b = 0; b < span; b++) for (let a = 0; a < span; a++) { const r = recs.get((i + a) + ',' + (j + b)); if (r) L.push(...(folded ? parse(r, (i + a + 0.5) * TILE, (j + b + 0.5) * TILE) : r)); } const ox = (i + span / 2) * TILE, oz = (j + span / 2) * TILE, oy = 60; const r = { ox, oy, oz, ...buildBatch(L, detail, ox, oy, oz, { drop, dropAt: at, facades, planes, rafters, sub }) }; return small ? pack(r, detail > 0) : r; },
  // R sky visibility, G roof height round about / 4 per metre, B ground - 35 m, 2 per metre
  sky({ vis, roof, w, h, box, terrain: T }) { const o = new Uint8Array(w * h * 4), cx = box[2] / w, cz = box[3] / h; for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = (box[0] + (i + 0.5) * cx - T.x0) / T.cell, z = (box[1] + (j + 0.5) * cz - T.z0) / T.cell, a = Math.floor(x), b = Math.floor(z), f = x - a, g = z - b, q = b * T.nx + a, H = (T.h[q] * (1 - f) + T.h[q + 1] * f) * (1 - g) + (T.h[q + T.nx] * (1 - f) + T.h[q + T.nx + 1] * f) * g, k = j * w + i; o[k * 4] = vis[k]; o[k * 4 + 1] = roof[k]; o[k * 4 + 2] = Math.max(0, Math.min(255, (H - 35) * 2)); o[k * 4 + 3] = 255; } return { data: o }; },
  // tree rows [x, y, z, scale, turn, species] grouped into bigger squares; keep: share of trees shown
  async trees({ blob, index, merge, keep }) {
    const G = new Map(), S = index.tile, Q = index.quant;
    for (const [i, j, n, a, size, y0] of index.tiles) { const u = await gunzip(blob.slice(a, a + size)), k = Math.floor(i / merge) + ',' + Math.floor(j / merge); if (!G.has(k)) G.set(k, []); const L = G.get(k); for (let q = 0; q < n; q++) { if (keep < 1 && (Math.imul(q, 2654435761) >>> 0) / 4294967296 > keep) continue; L.push(i * S + (u[q] | u[n + q] << 8) / Q, y0 + (u[n * 4 + q] | u[n * 5 + q] << 8) / 16, j * S + (u[n * 2 + q] | u[n * 3 + q] << 8) / Q, u[n * 7 + q] / 128, u[n * 8 + q] / 256 * 6.2831853, u[n * 6 + q]); } }
    const r = { count: 0 }; for (const L of G.values()) if (L.length) r['g' + r.count++] = { rows: Float32Array.from(L), n: L.length / 6 }; return r;
  },
};
self.onmessage = async ({ data: m }) => { try { const r = await CMD[m.cmd](m); self.postMessage({ id: m.id, ...r }, buffers(r)); } catch (e) { self.postMessage({ id: m.id, error: String(e.stack || e) }); } };
