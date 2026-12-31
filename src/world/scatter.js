// Tree rows for src/world/plants.js (which draws them): [x, y, z, scale, turn, species] per ground square. Placement: tools/geo/ground.py; species order: data/common/trees/trees_mesh.json.
// open sight lines of the chosen shots: [x, z] polygons without scatter
const SIGHT = { florence: [[[-267, 632], [-259, 640], [-178, 512], [-160, 420], [-190, 405], [-222, 488]]] };         // street view, south end of Ponte Vecchio
const inPoly = (Q, x, z) => { let c = false; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) if ((Q[i][1] > z) !== (Q[j][1] > z) && x < (Q[j][0] - Q[i][0]) * (z - Q[i][1]) / (Q[j][1] - Q[i][1]) + Q[i][0]) c = !c; return c; };
function without(rows, areas) {
  if (!rows.length) return rows; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let i = 0; i < rows.length; i += 6) { x0 = Math.min(x0, rows[i]); x1 = Math.max(x1, rows[i]); z0 = Math.min(z0, rows[i + 2]); z1 = Math.max(z1, rows[i + 2]); }
  const A = areas.filter((a) => a[0] < x1 && a[2] > x0 && a[1] < z1 && a[3] > z0); if (!A.length) return rows; let n = 0; const o = new Float32Array(rows.length);
  for (let i = 0; i < rows.length; i += 6) { const x = rows[i], z = rows[i + 2]; if (A.some((a) => x > a[0] && x < a[2] && z > a[1] && z < a[3] && inPoly(a[4], x, z))) continue; o.set(rows.subarray(i, i + 6), n); n += 6; } return o.slice(0, n);
}
const KEEP = { low: 0.4, medium: 0.7 };
export async function scatterTrees({ plants, base, city, call, quality, bin, clear = [], extra }) {
  const areas = [...clear, ...(SIGHT[city] || [])].map((Q) => [Math.min(...Q.map((p) => p[0])), Math.min(...Q.map((p) => p[1])), Math.max(...Q.map((p) => p[0])), Math.max(...Q.map((p) => p[1])), Q]);
  let total = 0; for (const [name, merge] of [['trees', 2], ['clumps', 1]]) { if (name === 'clumps' && quality === 'low') continue;
    const [index, blob] = await Promise.all([fetch(`${base}data/${city}/trees/${name}.json`).then((r) => r.json()), bin(`data/${city}/trees/${name}.bin`)]), r = await call({ cmd: 'trees', blob, index, merge, keep: KEEP[quality] ?? 1 });
    for (let i = 0; i < r.count; i++) { const rows = without(r['g' + i].rows, areas); if (rows.length) plants.add(rows); total += rows.length / 6; } }
  if (extra?.length) { plants.add(extra); total += extra.length / 6; }
  return total;
}
