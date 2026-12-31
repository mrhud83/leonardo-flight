// Ground for headless flight tests and for recording takes: the city's own terrain files when present, a stand-in slope otherwise,
// plus simple shapes for the tall landmarks so the autopilot and the chase camera know about them.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url';
import { standInTerrain } from '../../src/flight/wind.js';
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export function loadLand(city = 'florence') {
  const dir = `${ROOT}/data/${city}/terrain`; if (!fs.existsSync(dir + '/terrain.json')) return { ...standInTerrain(), standIn: true };
  const L = JSON.parse(fs.readFileSync(dir + '/terrain.json')).levels.map(l => { const raw = zlib.gunzipSync(fs.readFileSync(`${dir}/${l.name}.bin`)), n = l.nx * l.nz, h = new Float32Array(n), a = new Int32Array(n);
    for (let j = 0, k = 0; j < l.nz; j++) for (let i = 0; i < l.nx; i++, k++) { let v = (raw[k] | raw[n + k] << 8) << 16 >> 16; if (i && j) v += a[k - 1] + a[k - l.nx] - a[k - l.nx - 1]; else if (i) v += a[k - 1]; else if (j) v += a[k - l.nx]; a[k] = v; h[k] = v * l.step; }
    return { ...l, h }; });
  const heightAt = (x, z) => { for (const l of L) { const u = (x - l.x0) / l.cell, v = (z - l.z0) / l.cell; if (u < 0 || v < 0 || u >= l.nx - 1 || v >= l.nz - 1) continue; const i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, k = j * l.nx + i, h = l.h; return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + l.nx] * (1 - f) + h[k + l.nx + 1] * f) * g; } return 50; };
  return { heightAt, standIn: false };
}
/** Height of the ordinary houses' roofs from the world's own building records: (x, z, reach) -> metres or -Infinity. Landmarks are checked as boxes instead. */
export async function loadRoofs(city = 'florence') {
  const d = `${ROOT}/data/${city}/tiles`; if (!fs.existsSync(d + '/index.json')) return null;
  const { parse, cellHeight, inCell } = await import('../../src/world/worker-geo.js'), I = JSON.parse(fs.readFileSync(d + '/index.json')), blob = fs.readFileSync(d + '/buildings.bin'), recs = [];
  for (const t of I.tiles) recs.push(...parse(new Uint8Array(zlib.gunzipSync(blob.subarray(t.at, t.at + t.size))).buffer, (t.i + 0.5) * I.tile, (t.j + 0.5) * I.tile));
  const one = (x, z) => { let y = -Infinity; for (const r of recs) { const q = r.box; if (x < q[0] - 1 || x > q[2] + 1 || z < q[1] - 1 || z > q[3] + 1) continue; for (const C of r.cells) if (inCell(C, x, z, 0)) y = Math.max(y, r.y + (r.flat ? r.H + 1.1 : cellHeight(r, C, x, z))); } return y; };
  return (x, z, e = 3.3) => Math.max(one(x, z), one(x + e, z), one(x - e, z), one(x, z + e), one(x, z - e));
}
