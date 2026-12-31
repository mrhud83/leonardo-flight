// Tree rows for src/world/plants.js (which draws them): [x, y, z, scale, turn, species] per ground square. Placement: tools/geo/ground.py; species order: data/common/trees/trees_mesh.json.
const KEEP = { low: 0.4, medium: 0.7 };
export async function scatterTrees({ plants, base, city, call, quality, bin }) {
  let total = 0; for (const [name, merge] of [['trees', 2], ['clumps', 1]]) { if (name === 'clumps' && quality === 'low') continue;
    const [index, blob] = await Promise.all([fetch(`${base}data/${city}/trees/${name}.json`).then((r) => r.json()), bin(`data/${city}/trees/${name}.bin`)]), r = await call({ cmd: 'trees', blob, index, merge, keep: KEEP[quality] ?? 1 });
    for (let i = 0; i < r.count; i++) { plants.add(r['g' + i].rows); total += r['g' + i].n; } }
  return total;
}
