// node tools/florence/street_pack.mjs : packs data/florence/landmarks/street/*.glb (wares.py) into street.bin, three levels a part, and street_cine.bin with everything for films
import fs from 'node:fs'; import { readGlb, join, reduce, pack, writeSet } from './lod.mjs';
const D = new URL('../../data/florence/landmarks/', import.meta.url).pathname, { NAMES } = await import('../../src/world/florence/surfaces.js'), names = NAMES.slice(), n0 = names.length;
// triangles near (0 to 30 m), middle (to 90 m), far
const LIM = { t_: [3200, 520, 70], h_: [1700, 260, 36], s_: [400, 120, 24], l_: [420, 90, 0], r_: [3600, 700, 0], cart: [3600, 620, 110], trestle: [3000, 560, 80], heapbaskets: [2600, 460, 70], winch: [700, 160, 30], fall: [2100, 420, 44], fallx: [1600, 360, 36], wash: [1100, 260, 36], skeins: [1100, 220, 30], rug: [400, 90, 12], cage: [520, 120, 20], herbs: [800, 160, 24], canopy: [1700, 200, 34], leanto: [1500, 300, 40], handcart: [2400, 480, 80], barber: [2200, 480, 70], coop: [1500, 300, 40] }, STD = [2200, 420, 60];
const out = {}, cine = {}, sum = [0, 0, 0, 0], files = fs.readdirSync(D + 'street').filter((f) => f.endsWith('.glb') && !f.endsWith('_far.glb')).map((f) => f.slice(0, -4)).sort();
for (const k of files) {
  const kind = k.split('.')[0], L = LIM[kind] ?? LIM[kind.slice(0, 2)] ?? STD, full = join(readGlb(`${D}street/${k}.glb`), names), far = join(readGlb(`${D}street/${k}_far.glb`), names), cut = (g, n, e) => (g.I.length / 3 > n ? reduce(g, names, n, e, { weightN: .22 }) : g);
  cine[k] = pack(full); const a = out[k] = pack(cut(full, L[0], .006)); const fb = far.I.length / 3, b = out[k + '_mid'] = pack(fb > L[1] * .5 ? cut(far, L[1], .012) : cut(full, L[1], .02)); let c = null; if (L[2]) c = out[k + '_far'] = pack(cut(far, L[2], .05)); [full.I.length, a.head.i, b.head.i, c ? c.head.i : 0].forEach((v, i) => { sum[i] += v / 3; });
}
if (names.length !== n0) throw new Error('new surface: ' + names.slice(n0)); console.log(files.length, 'parts, triangles', sum.map(Math.round).join(' / '), ' street.bin', (writeSet(D + 'street.bin', out) / 1e6).toFixed(2), 'MB  street_cine.bin', (writeSet(D + 'street_cine.bin', cine) / 1e6).toFixed(2), 'MB');
