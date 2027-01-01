// The third circuit of walls (1284-1333) with its towers, ten gates and the ditch, draped over the ground.
import * as THREE from 'three';
import { createKit } from './kit.js';

export const RING = [[1000,748],[1040,640],[1105,480],[1180,296],[1197,264],[1205,130],[1140,-110],[1062,-320],[975,-470],[895,-540],[760,-745],[610,-985],[459,-1177],[300,-1150],[60,-1105],[-200,-1035],[-360,-960],[-504,-877],[-690,-795],[-890,-700],[-1110,-610],[-1292,-535],[-1431,-436],[-1222,135],[-1223,146],[-1243,211],[-1274,288],[-1313,437],[-1350,565],[-1289,632],[-1221,712],[-1161,1353],[-1135,1373],[-1030,1390],[-658,1349],[-473,1313],[-355,1263],[-250,1200],[-84,1131],[62,1091],[106,1123],[182,1120],[354,1083],[452,1038],[526,1008],[543,1023],[659,997],[712,957],[735,900],[757,846]];
// the wall along the north bank from the Torre della Serpe, on the line of today's Via Montebello, to the Porticciuola by the mills (docs/LANDMARK_REVIEW.md section 24; the last point is an estimate)
const BANK = [[-1431,-436],[-1419,-427],[-1329,-287],[-1218,-234],[-1147,-172],[-1086,-115],[-1112,-60]];
// the great towers where the circuit meets the river: Serpe, Santa Rosa, Zecca, San Niccolo: x, z, turn, height, breadth (outlines on the map; the height is an estimate)
const CORNER = [[-1431,-434.5,0.66,1,.80],[-1221.6,135.4,-0.37,1,.84],[997.7,747.2,-0.11,.86,.78],[757,846,-0.4,0.8,.78]];
export const GATES = { prato: [-1292, -535], faenza: [-570, -848], 'san gallo': [459, -1177], pinti: [904, -532], croce: [1197, 264], 'san niccolo': [713, 957], 'san miniato': [452, 1038], 'san giorgio': [-84, 1131], romana: [-1135, 1373], 'san frediano': [-1274, 288] };
// every gate is a landmark of its own (tools/florence/gate_table.py, gates.py) and brings so many metres of the ring before and behind it; the towers between two places are counted after Villani (section 24)
const OWN = [[1017, 702, 20, 20], [1111, 466, 20, 20], [1197, 264, 20, 20], [1147.6, -82, 20, 20], [904, -532, 20, 20], [723, -804, 20, 20], [459, -1177, 20, 20], [-570, -848, 20, 20], [-722, -780, 20, 20], [-1292, -535, 20, 20], [-1274, 288, 20, 20], [-1255, 672, 20, 20], [-1135, 1373, 20, 20], [-84, 1131, 20, 20], [452, 1038, 20, 20], [712, 957, 34, 34]], COUNT = [0, 1, 1, 3, 5, 1, 4, 9, 1, 5, 1];
const REPLACES = ['7b940aca', '52f40c5e', 'c1766746', '5be91630', '1a6a2a18', '19ecb145', 'b24422c5', '3a4578c4'];
const vary = (n) => { const s = Math.sin(n * 12.9898 + 4.1) * 43758.5453; return s - Math.floor(s); };      // no two stretches alike: spacing, breadth and height differ, some towers have lost their top
const PANEL = 12, TOWER = 117, BED = 1.2;                       // 117 m = 200 braccia; BED: the common beds of four courses on which every piece of the circuit stands (gate_table.py)

export async function createWalls(ctx) {
  const { heightAt, mats, quality } = ctx, group = new THREE.Group(); group.name = 'florence-walls'; const H = heightAt ?? (() => 50), kit = createKit({ ...ctx, group });
  const curtain = [], towers = [], gates = [], colliders = [], up = new THREE.Vector3(0, 1, 0), at = (x, z) => { const y = H(x, z); return Number.isFinite(y) ? y : 48; };
  const mtx = (x, y, z, ry, sx = 1, sy = 1, shear = 0) => { const c = Math.cos(ry), s = Math.sin(ry); return new THREE.Matrix4().set(c * sx, 0, s, x, shear * sx, sy, 0, y, -s * sx, 0, c, z, 0, 0, 0, 1); };
  // the two places where the river goes through are left open: between San Niccolo's bank and the Zecca, and at Santa Rosa
  const open = (i) => i === RING.length - 1 || i === 22, len = RING.map((a, i) => { const b = RING[(i + 1) % RING.length]; return Math.hypot(b[0] - a[0], b[1] - a[1]); }), from = []; len.reduce((s, l, i) => (from[i] = s, s + l), 0);
  const arc = (x, z) => { let best = [1e9, 0]; RING.forEach((a, i) => { if (open(i)) return; const b = RING[(i + 1) % RING.length], t = Math.min(1, Math.max(0, ((x - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / len[i] ** 2)), d = Math.hypot(a[0] + (b[0] - a[0]) * t - x, a[1] + (b[1] - a[1]) * t - z); if (d < best[0]) best = [d, from[i] + t * len[i]]; }); return best[1]; };
  const own = OWN.map(([x, z, p, q]) => { const s = arc(x, z); return [s - p, s + q, s]; }).sort((a, b) => a[0] - b[0]), south = (x, z) => z > 130 && x < 860;
  const side = (i, a, b) => { let nx = -(b[1] - a[1]), nz = b[0] - a[0]; const l = Math.hypot(nx, nz), cx = (a[0] + b[0]) / 2 + 80, cz = (a[1] + b[1]) / 2 - 60; nx /= l; nz /= l; return (i >= 100 ? nz < 0 : nx * cx + nz * cz < 0) ? [-nx, -nz] : [nx, nz]; };
  const put = (a, b, i, no) => {      // twelve-metre pieces from a to b, each on the common beds, so that the top goes down in steps and the courses run on
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < .3) return; const dx = (b[0] - a[0]) / L, dz = (b[1] - a[1]) / L, [nx, nz] = side(i, a, b), ry = Math.atan2(nx, nz), n = Math.max(1, Math.round(L / PANEL)), w = L / n;
    for (let j = 0; j < n; j++) {
      const s = (j + .5) * w, x = a[0] + dx * s, z = a[1] + dz * s, y0 = at(x - dx * w / 2, z - dz * w / 2), y1 = at(x + dx * w / 2, z + dz * w / 2), y = Math.round(at(x, z) / BED) * BED, k = 1 + Math.floor(vary(curtain.length + 7) * 2.999), S = south(x, z);
      curtain.push({ k: (S ? 'curtain_s' : 'curtain') + k, m: mtx(x, y, z, ry, w / PANEL) }); colliders.push({ a: [x - dx * w / 2, z - dz * w / 2], b: [x + dx * w / 2, z + dz * w / 2], r: 1.1, y0: Math.min(y0, y1) - 3, y1: y + 11.7 });
    }
  };
  // at a bend two straight pieces would leave a slit on the outside: each is longer by half the thickness times the tangent of half the angle
  const more = (p, q, r) => { const a = Math.atan2(q[1] - p[1], q[0] - p[0]), b = Math.atan2(r[1] - q[1], r[0] - q[0]); let d = Math.abs(a - b) % (2 * Math.PI); if (d > Math.PI) d = 2 * Math.PI - d; return d > 1.9 ? 0 : 1.02 * Math.tan(d / 2); }, near = (i) => RING[(i + RING.length) % RING.length];
  RING.forEach((a, i) => { if (open(i)) return; const b = RING[(i + 1) % RING.length], e0 = open((i + RING.length - 1) % RING.length) ? 0 : more(near(i - 1), a, b), e1 = open((i + 1) % RING.length) ? 0 : more(a, b, near(i + 2)), s0 = from[i], s1 = s0 + len[i], P = (s) => [a[0] + (b[0] - a[0]) * (s - s0) / len[i], a[1] + (b[1] - a[1]) * (s - s0) / len[i]]; let s = s0; const S0 = (v) => P(v === s0 ? s0 - e0 : v); for (const [p, q] of own) { if (q <= s || p >= s1) continue; if (p > s) put(S0(s), P(Math.min(p, s1)), i); s = Math.max(s, q); } if (s < s1) put(S0(s), P(s1 + e1), i); });
  BANK.slice(1).forEach((b, i) => { const a = BANK[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], e = i ? more(BANK[i - 1], a, b) : 0, g = i < BANK.length - 2 ? more(a, b, BANK[i + 2]) : 0; put([a[0] - u[0] * e, a[1] - u[1] * e], [b[0] + u[0] * g, b[1] + u[1] * g], 100 + i); });
  { // towers: on the north the numbers that Villani gives for each stretch, on the south one every 200 braccia
    const ends = [0, ...own.map((o) => o[2]).filter((s) => s < from[22]), from[22]], spot = (s) => { let i = from.length - 1; while (from[i] > s) i--; const a = RING[i], b = RING[(i + 1) % RING.length], t = (s - from[i]) / len[i]; return { i, a, b, x: a[0] + (b[0] - a[0]) * t, z: a[1] + (b[1] - a[1]) * t }; };
    const tower = (s, low) => { const { i, a, b, x, z } = spot(s), [nx, nz] = side(i, a, b), v = vary(towers.length + 40), sx = .94 + .16 * vary(towers.length + 80), y = Math.round(at(x, z) / BED) * BED; towers.push({ m: mtx(x, y, z, Math.atan2(nx, nz), sx, low && v < .3 ? .74 : .96 + .08 * v) }); colliders.push({ a: [x, z], b: [x, z], r: 4.4, y0: at(x, z) - 3, y1: at(x, z) + 25 }); };
    ends.slice(1).forEach((e, i) => { const n = COUNT[i] ?? 0, a = ends[i]; for (let k = 1; k <= n; k++) tower(a + (e - a) * (k + (vary(i * 9 + k) - .5) * .12) / (n + 1), false); });
    const S = [from[23], ...own.map((o) => o[2]).filter((s) => s > from[23]), from[RING.length - 1]]; S.slice(1).forEach((e, i) => { const a = S[i], n = Math.max(0, Math.round((e - a) / TOWER) - 1); for (let k = 1; k <= n; k++) tower(a + (e - a) * (k + (vary(i * 13 + k) - .5) * .14) / (n + 1), true); });
  }
  const tops = [[1017, 702, 40], [1111, 466, 36], [1197, 264, 36], [1147.6, -82, 36], [904, -532, 36], [723, -804, 21], [459, -1177, 36], [-570, -848, 36], [-722, -780, 36], [-1292, -535, 36], [-1274, 288, 32], [-1135, 1373, 38], [-84, 1131, 11], [712, 957, 46.5]]; for (const [x, z, h] of tops) colliders.push({ a: [x, z], b: [x, z], r: 7, y0: at(x, z) - 3, y1: at(x, z) + h });
  const corners = CORNER.map(([x, z, r, k, w]) => { const y = at(x, z); colliders.push({ a: [x, z], b: [x, z], r: 7, y0: y - 6, y1: y + 38 * k }); return { m: new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(up, r), new THREE.Vector3(w, k, w)) }; });
  kit.add('wcorner', corners, { tiers: [['', 110], ['_mid', 800], ['_far', Infinity]] }); for (const k of ['curtain1', 'curtain2', 'curtain3', 'curtain_s1', 'curtain_s2', 'curtain_s3']) { const L = curtain.filter((c) => c.k === k); if (L.length) kit.add(k, L, { tiers: [['', 70], ['_mid', 420], ['_far', Infinity]] }); } kit.add('wtower', towers, { tiers: [['', 80], ['_mid', 520], ['_far', Infinity]] });
  // the ditch itself is cut into the heights of the ground (tools/florence/ditch.py writes its outline); nothing is laid over the meadow here
  const ids = Object.values(ctx.buildingIds ?? {}); void ids; void REPLACES;
  return { group, colliders, replaces: [], replacesPrefix: REPLACES, update(dt, camera) { kit.update(camera); }, settled: kit.settled, counts: { curtain: curtain.length, towers: towers.length, gates: gates.length } };
}
