// The fronts of the ordinary houses as the live city builds them, with their doors, shops and windows, and the ground under them. Used by street.mjs.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { register } from 'node:module'; import { pathToFileURL, fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), url = (p) => pathToFileURL(path.join(root, p)).href, D = path.join(root, 'data/florence');
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s,c,n){ if(s==='three') return {url:${JSON.stringify(url('vendor/three.module.js'))},shortCircuit:true}; if(s.startsWith('three/addons/')) return {url:${JSON.stringify(url('vendor/addons/'))}+s.slice(13),shortCircuit:true}; return n(s,c); } export async function load(u,c,n){ if(u.startsWith('file:')&&u.endsWith('.js')) return n(u,{...c,format:'module'}); return n(u,c); }`));
globalThis.self = globalThis;
const { parse, buildBatch, bend } = await import(url('src/world/worker-geo.js')), { facadeLayout, hash3, h01 } = await import(url('src/world/materials/facade.js'));
export { bend, hash3, h01, facadeLayout };
export const rd = (p) => fs.readFileSync(path.join(D, p)), js = (p) => JSON.parse(rd(p)), unzip = (b) => zlib.gunzipSync(b), ab = (u) => u.buffer.slice(u.byteOffset, u.byteOffset + u.length);
const undelta = (u, w, h) => { const o = new Uint8Array(w * h); for (let j = 0; j < h; j++) { let p = 0; for (let i = j * w; i < (j + 1) * w; i++) o[i] = p = (p + u[i]) & 255; } return o; };
const L = js('terrain/terrain.json').levels.map((l) => { const u = unzip(rd(`terrain/${l.name}.bin`)), w = l.nx, n = w * l.nz, h = new Float32Array(n), q = new Int32Array(n); for (let i = 0; i < n; i++) { const d = ((u[i] | u[n + i] << 8) << 16) >> 16, a = i % w ? q[i - 1] : 0, b = i >= w ? q[i - w] : 0, c = i % w && i >= w ? q[i - w - 1] : 0; q[i] = ((d + a + b - c) << 16) >> 16; h[i] = q[i] * l.step; } return { ...l, h }; });
export const heightAt = (x, z) => { for (const l of L) { const u = (x - l.x0) / l.cell, v = (z - l.z0) / l.cell; if (u < 0 || v < 0 || u >= l.nx - 1 || v >= l.nz - 1) continue; const i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, q = j * l.nx + i; return (l.h[q] * (1 - f) + l.h[q + 1] * f) * (1 - g) + (l.h[q + l.nx] * (1 - f) + l.h[q + l.nx + 1] * f) * g; } return 50; };
const SJ = js('streets/streets.json'), maps = ['class_core', 'class_mid'].map((k) => ({ w: SJ[k].w, h: SJ[k].h, box: SJ[k].box, d: undelta(unzip(rd(`streets/${k}.bin`)), SJ[k].w, SJ[k].h) }));
// 1 rough ground, 2 flagstones, 3 cobbles ... (the order of ground.js)
export const classAt = (x, z) => { for (const m of maps) { const u = Math.floor((x - m.box[0]) / m.box[2] * m.w), v = Math.floor((z - m.box[1]) / m.box[3] * m.h); if (u >= 0 && v >= 0 && u < m.w && v < m.h) return m.d[v * m.w + u]; } return 0; };
const inPoly = (Q, x, z) => { let c = false; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) if ((Q[i][1] > z) !== (Q[j][1] > z) && x < (Q[j][0] - Q[i][0]) * (z - Q[i][1]) / (Q[j][1] - Q[i][1]) + Q[i][0]) c = !c; return c; };
// landmarks take houses away: same rule as tools/film/export.mjs
const IX = js('landmarks/index.json'), drop = new Set(), polys = []; for (const v of Object.values(IX)) { for (const i of v.replaces || []) Array.isArray(i) ? polys.push(i) : drop.add(parseInt(String(i).slice(0, 8), 16) >>> 0); polys.push(...(v.clear || [])); }
// fronts inside the box x0,z0,x1,z1: { x,y,z start seen from outside, rx,rz along, nx,nz outward, L,H,floors,seed,style,palette,jetty, open:[...], rec }
export function fronts(x0, z0, x1, z1) {
  const BI = js('tiles/index.json'), blob = rd('tiles/buildings.bin'), T = BI.tile, W = [], R = [];
  for (const t of BI.tiles) { const X = t.i * T, Z = t.j * T; if (X > x1 + 30 || Z > z1 + 30 || X + T < x0 - 30 || Z + T < z0 - 30) continue; const u = unzip(blob.subarray(t.at, t.at + t.size));
    for (const r of parse(ab(u), X + T / 2, Z + T / 2)) { if (r.box[0] > x1 || r.box[2] < x0 || r.box[1] > z1 || r.box[3] < z0 || (r.id && drop.has(r.id)) || polys.some((p) => inPoly(p, r.cx, r.cz))) continue; R.push(r);
      const B = buildBatch([r], 0, 0, 0, 0, { facades: true }); for (const f of B.facades) { f.rec = r; f.open = facadeLayout(f); W.push(f); } } }
  return { walls: W, recs: R };
}
