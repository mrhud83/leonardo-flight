// Building records -> geometry. Runs in the worker and (for surfaceAt / hit) on the main thread. No three.js here.
// Record layout and roof rules: docs/GEO.md. x east, y up, z south; metres.
import { floorSpan } from './materials/facade.js';
export const EAVE = 0, GABLE = 1, PARTY = 2, GUTTER = 3;
export const KINDS = ['house', 'palazzo', 'church', 'convent', 'tower', 'farm', 'villa', 'barn', 'shed', 'dovecote', 'loggia', 'arch'];
export function rnd(seed, k) { let h = (Math.imul(seed + 0x9E37, 0x9E3779B1) ^ Math.imul(k + 0x7F4B, 0x85EBCA6B)) >>> 0; h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D) >>> 0; h = Math.imul(h ^ (h >>> 12), 0x297A2D39) >>> 0; return ((h ^ (h >>> 15)) >>> 0) / 4294967296; }

// ---- decode one tile (already unzipped)
export function parse(buf, ox, oz) {
  const v = new DataView(buf), n = v.getUint32(0, true), hl = v.getUint32(4, true), np = v.getUint32(8, true), na = v.getUint32(12, true); let p = 20, q = 20 + hl, a = q + np * 4, c = a + na; const u = new Uint8Array(buf), xs = q, zs = q + np * 2; let i = 0, px = 0, pz = 0;
  const pt = () => { let d = (u[xs + i] | (u[xs + np + i] << 8)) << 16 >> 16; px = (px + d) << 16 >> 16; d = (u[zs + i] | (u[zs + np + i] << 8)) << 16 >> 16; pz = (pz + d) << 16 >> 16; i++; return { x: ox + px / 50, z: oz + pz / 50 }; };
  const out = [];
  for (let k = 0; k < n; k++) {
    const r = { id: v.getUint32(p, true), seed: v.getUint16(p + 4, true), y: v.getUint16(p + 6, true) / 50, H: v.getUint16(p + 8, true) / 100, pitch: u[p + 10] / 400, F: u[p + 11], style: u[p + 12], pal: u[p + 13], kind: u[p + 14], src: u[p + 15] & 15, flat: !!(u[p + 15] & 16), rings: [], cells: [] };
    const nr = u[p + 16], nc = u[p + 17]; p += 18; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
    for (let j = 0; j < nr; j++) { const m = u[p++], R = []; for (let e = 0; e < m; e++) { const w = pt(); w.g = (u[a++] - 128) / 8; const h = u[a++]; w.nh = h ? (h - 1) / 4 : null; R.push(w); if (w.x < x0) x0 = w.x; if (w.x > x1) x1 = w.x; if (w.z < z0) z0 = w.z; if (w.z > z1) z1 = w.z; } r.rings.push(R); }
    for (let j = 0; j < nc; j++) { const m = u[p++], C = []; for (let e = 0; e < m; e++) { const w = pt(); const t = u[c++]; w.t = t & 3; w.j = (t >> 2) / 20; if (w.j) r.jet = 1; C.push(w); } if (C.length > 2) r.cells.push(prep(C)); }
    r.box = [x0, z0, x1, z1]; r.cx = (x0 + x1) / 2; r.cz = (z0 + z1) / 2; if (r.kind === 4 && r.src !== 9) lowTower(r); r.sid = ((Math.round(r.cx * 2) + 32768) * 65536 + Math.round(r.cz * 2) + 32768) >>> 0; out.push(r);
  }
  return out;
}
// Private towers: cut down to 50 braccia (29.2 m) by the law of 1250 (Villani VI, 39), many of them lower still by 1505. A family tower is slender, 5 to 10 m on a side;
// a broader plot is no tower but a tall old house, a little above its neighbours. Heights of the single towers are not known: estimate. Town gates (src 9) keep their measured height
function lowTower(r) {
  const R = r.rings[0]; let a = 0; for (let j = 0; j < R.length; j++) { const p = R[j], q = R[(j + 1) % R.length]; a += p.x * q.z - q.x * p.z; } a = Math.abs(a) / 2; const t = rnd(r.seed, 171);
  const H = a > 118 ? 18.5 + 2.5 * t : a > 80 ? 20.5 + 3.5 * t : 22 + 7.2 * t; if (H >= r.H) return; r.H = H; r.F = Math.max(3, Math.min(r.F, Math.round(H / 3.9)));
}
// per edge: unit direction, inward normal
function prep(C) { const n = C.length; for (let j = 0; j < n; j++) { const a = C[j], b = C[(j + 1) % n], dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz) || 1e-6; a.dx = dx / L; a.dz = dz / L; a.L = L; a.mx = -a.dz; a.mz = a.dx; } return C; }
const dist = (e, x, z) => (x - e.x) * e.mx + (z - e.z) * e.mz;
export function cellHeight(r, C, x, z) { let h = 1e9; for (const e of C) if (e.t === EAVE || e.t === GUTTER) { const d = r.H + r.pitch * dist(e, x, z); if (d < h) h = d; } return h > 1e8 ? r.H : h; }
// how far the roof reaches out over the wall at the eaves
// houses: 0.25 to 1.35 m, every depth side by side as in Granacci's Via Larga; short on lanes, courts and poor houses, deeper on well-off ones and on those of the 15th century. standing and age: upper half of the palette byte (buildings.py)
const eaves = (r) => { const q = rnd(r.seed, 2), st = (r.pal >> 4) & 3, age = (r.pal >> 6) & 3; return st === 0 || r.style === 9 ? 0.25 + 0.35 * q : Math.min(1.35, Math.max(0.25, 0.35 + 0.68 * q + (st > 1 ? 0.17 : 0) + [-0.1, 0, 0.2, 0.05][age])); };
export const overhang = (r) => { const k = KINDS[r.kind]; return r.flat ? 0 : k === 'tower' ? 0.45 : k === 'palazzo' ? 1.15 + 0.5 * rnd(r.seed, 2) : k === 'shed' || k === 'barn' ? 0.35 : k === 'house' ? eaves(r) : 0.5 + 0.45 * rnd(r.seed, 2); };
// jet: the point is high enough for the floors that stand out over the lane (e.j metres)
const reach = (e, over) => (e.j ? Math.min(over, 0.5) + e.j : over);                      // eaves over floors that stand out: a short overhang before the new wall
export function inCell(C, x, z, pad = 0, over = 0.6, jet = 0) { for (const e of C) if (dist(e, x, z) < -(e.t === EAVE ? (jet ? reach(e, over) : over) : 0) - pad) return false; return true; }

const wallSeed = (r, k, j) => (r.seed + j * 131 + k * 1009) & 65535;
// height above the house's own ground (r.y) at which upper floors that stand out begin: the line between ground floor and first floor, as the windows know it
export function jetty(r) {
  if (!r.jet || r.F < 2) return 1e9; if (r.jy !== undefined) return r.jy; r.jy = 1e9;
  r.rings.forEach((R, k) => R.forEach((a, j) => { const b = R[(j + 1) % R.length], L = Math.hypot(b.x - a.x, b.z - a.z); if (a.nh !== null || L < 0.12) return; const e = eaveOf(r, a, b, (b.z - a.z) / L, (a.x - b.x) / L); if (e?.j) { const g = Math.min(a.g, b.g); r.jy = Math.min(r.jy, g + floorSpan(r.H - r.pitch * front(r) - g, r.F, 1, r.style, wallSeed(r, k, j))[0]); } })); return r.jy;
}
// how far a front stands before its plan line, 0 to 12 cm, each house by its own amount. Walls only: the plan, the roof edge and what is solid stay
const front = (r) => (r.kind < 2 && !r.flat ? 0.12 * rnd(r.seed, 91) : 0);
// the eaves edge of a roof cell that runs along the ring edge a -> b
function eaveOf(r, a, b, nx, nz) { const x = (a.x + b.x) / 2, z = (a.z + b.z) / 2; for (const C of r.cells) for (const e of C) if (e.t === EAVE && e.mx * nx + e.mz * nz < -0.998 && Math.abs((x - e.x) * e.mx + (z - e.z) * e.mz) < 0.08) { const s = (x - e.x) * e.dx + (z - e.z) * e.dz; if (s > 0 && s < e.L) return e; } return null; }

// clip a convex polygon [{x,z,l}] (l = label of the edge that starts at the vertex) by f(x,z) = A x + B z + D >= 0
function clip(P, A, B, D, lab) {
  const out = [], n = P.length; for (let i = 0; i < n; i++) { const a = P[i], b = P[(i + 1) % n], fa = A * a.x + B * a.z + D, fb = A * b.x + B * b.z + D, ia = fa >= -1e-6, ib = fb >= -1e-6;
    if (ia) { if (ib) out.push(a); else { out.push(a); const t = fa / (fa - fb); out.push({ x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t, l: lab }); } } else if (ib) { const t = fa / (fa - fb); out.push({ x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t, l: a.l }); } }
  // drop doubled points
  const r = []; for (let i = 0; i < out.length; i++) { const a = out[i], b = out[(i + 1) % out.length]; if (Math.abs(a.x - b.x) + Math.abs(a.z - b.z) > 2e-3) r.push(a); } return r;
}
// roof planes of one cell. returns { hull, faces:[{ e, poly }] }
export function roofFaces(r, C, over, verge) {
  const n = C.length; let P = [{ x: r.cx - 400, z: r.cz - 400, l: -1 }, { x: r.cx + 400, z: r.cz - 400, l: -1 }, { x: r.cx + 400, z: r.cz + 400, l: -1 }, { x: r.cx - 400, z: r.cz + 400, l: -1 }];
  const off = C.map((e) => e.t === EAVE ? reach(e, over) : e.t === GABLE ? verge : 0);
  for (let j = 0; j < n; j++) { const e = C[j]; P = clip(P, e.mx, e.mz, off[j] - e.x * e.mx - e.z * e.mz, j); if (P.length < 3) return { hull: [], faces: [], off }; }
  const pl = []; for (let j = 0; j < n; j++) if (C[j].t === EAVE || C[j].t === GUTTER) pl.push(j); const faces = [];
  if (!pl.length || r.pitch === 0) { faces.push({ e: 0, poly: P, flat: true }); return { hull: P, faces, off }; }
  for (const j of pl) { let Q = P; const a = C[j]; for (const k of pl) { if (k === j) continue; const b = C[k]; Q = clip(Q, b.mx - a.mx, b.mz - a.mz, -(b.x * b.mx + b.z * b.mz) + (a.x * a.mx + a.z * a.mz), 100 + k); if (Q.length < 3) break; } if (Q.length > 2) faces.push({ e: j, poly: Q }); }
  return { hull: P, faces, off };
}

// ---- growing typed buffers, positions as int16 steps of 1 cm around the tile centre
// Nothing stands straight: one smooth, uneven field bends every vertex of the town (walls, roofs, joinery, tiles, shadow), so that neighbours keep the same crooked party wall.
// Plan corners move up to 9 cm, walls bulge with height, eaves and ridges rise and fall 5 to 18 cm between the trusses. out = [dx, dy, dz]
const S_ = Math.sin;
export function bend(x, y, z, o = [0, 0, 0]) {
  const a = S_(x * 0.113 + z * 0.071 + 1.7) * 1.9, b = S_(z * 0.127 - x * 0.059 + 0.4) * 1.9, u = x + a, w = z + b;      // the waves themselves wander, so that none repeats
  o[0] = 0.040 * S_(u * 0.31 + w * 0.67 + y * 0.29) + 0.026 * S_(w * 1.13 - u * 0.41 - y * 0.47 + 2.1) + 0.012 * S_(u * 1.9 + w * 2.3 + y * 0.9 + 4.0);
  o[2] = 0.040 * S_(u * 0.71 - w * 0.27 + y * 0.33 + 3.3) + 0.026 * S_(u * 1.21 + w * 0.37 + y * 0.41 + 0.9) + 0.012 * S_(u * 2.2 - w * 1.7 - y * 0.8 + 5.2);
  o[1] = 0.085 * S_(u * 0.33 + w * 0.24 + 2.7) + 0.045 * S_(u * 0.42 - w * 0.61 + 0.6) + 0.012 * S_(u * 1.13 + w * 0.97 + 1.1); return o;
}
const T0 = [0, 0, 0], T1 = [0, 0, 0], T2 = [0, 0, 0];
// cut a convex polygon with uv into pieces no larger than `st` in u and v
function pieces(P, st, get, mixv) {
  let L = [P]; for (const ax of [0, 1]) { const R = []; for (const Q of L) { let lo = 1e9, hi = -1e9; for (const q of Q) { const v = get(q, ax); if (v < lo) lo = v; if (v > hi) hi = v; } const n = Math.ceil((hi - lo) / st - 0.15); if (n < 2) { R.push(Q); continue; }
    let rest = Q; for (let k = 1; k < n; k++) { const c = lo + (hi - lo) * k / n, A = [], B = []; for (let i = 0; i < rest.length; i++) { const a = rest[i], b = rest[(i + 1) % rest.length], fa = get(a, ax) - c, fb = get(b, ax) - c; if (fa <= 1e-7) A.push(a); if (fa >= -1e-7) B.push(a); if ((fa < -1e-7 && fb > 1e-7) || (fa > 1e-7 && fb < -1e-7)) { const m = mixv(a, b, fa / (fa - fb)); A.push(m); B.push(m); } } if (A.length > 2) R.push(A); rest = B; if (rest.length < 3) break; } if (rest.length > 2) R.push(rest); } L = R; }
  return L;
}
class Buf {
  constructor(attrs) { this.at = attrs; this.n = 0; this.cap = 4096; this.ix = new Uint32Array(8192); this.ni = 0; this.d = {}; for (const k in attrs) this.d[k] = new attrs[k][0](this.cap * attrs[k][1]); }
  room(m) { if (this.n + m > this.cap) { while (this.n + m > this.cap) this.cap *= 2; for (const k in this.at) { const o = this.d[k]; this.d[k] = new this.at[k][0](this.cap * this.at[k][1]); this.d[k].set(o); } } }
  idx(...a) { if (this.ni + a.length > this.ix.length) { const o = this.ix; this.ix = new Uint32Array(o.length * 2); this.ix.set(o); } for (const v of a) this.ix[this.ni++] = v; }
  done() { const o = { n: this.n, index: this.n < 65536 ? new Uint16Array(this.ix.subarray(0, this.ni)) : this.ix.slice(0, this.ni) }; for (const k in this.at) o[k] = this.d[k].slice(0, this.n * this.at[k][1]); return o; }
}
const F = Float32Array, U8 = Uint8Array, I16 = Int16Array;
export function newBatch(ox, oy, oz) {
  const pos = { position: [F, 3], normal: [Int8Array, 4], uv: [F, 2] };
  return { ox, oy, oz, roof: new Buf({ ...pos, aRoof: [U8, 4], aEdge: [F, 4] }), wall: new Buf({ ...pos, aWall: [F, 4], aStyle: [U8, 4] }), wood: new Buf({ ...pos, color: [U8, 4] }), facades: [], planes: [] };
}
function vert(B, b, x, y, z, nx, ny, nz, u, v) {
  const i = b.n++, d = b.d; bend(x, y, z, T0); d.position[i * 3] = x + T0[0] - B.ox; d.position[i * 3 + 1] = y + T0[1] - B.oy; d.position[i * 3 + 2] = z + T0[2] - B.oz;
  if (B.sub) {                                                                          // the bent face catches the light differently from place to place
    const h = 0.4; let ax, ay, az; if (Math.abs(ny) > 0.8) { const l = Math.hypot(nx, ny); ax = ny / l; ay = -nx / l; az = 0; } else { const l = Math.hypot(nx, nz); ax = nz / l; ay = 0; az = -nx / l; } const bx = ny * az - nz * ay, by = nz * ax - nx * az, bz = nx * ay - ny * ax;
    bend(x + ax * h, y + ay * h, z + az * h, T1); bend(x + bx * h, y + by * h, z + bz * h, T2); const g = ((T1[0] - T0[0]) * nx + (T1[1] - T0[1]) * ny + (T1[2] - T0[2]) * nz) / h, k = ((T2[0] - T0[0]) * nx + (T2[1] - T0[1]) * ny + (T2[2] - T0[2]) * nz) / h; nx -= g * ax + k * bx; ny -= g * ay + k * by; nz -= g * az + k * bz; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l; }
  d.normal[i * 4] = Math.round(nx * 127); d.normal[i * 4 + 1] = Math.round(ny * 127); d.normal[i * 4 + 2] = Math.round(nz * 127); d.uv[i * 2] = u; d.uv[i * 2 + 1] = v; return i; }
// wall polygon: pts [{x,y,z,u,v}] in order, seen from outside counter clockwise
function wallPoly(B, pts, nx, nz, L, H, fl, near, seed, style, pal) {
  const b = B.wall, big = B.sub && (L > B.sub * 1.2 || H > B.sub * 1.7), L_ = big ? pieces(pts, B.sub, (p, i) => (i ? p.v * 0.7 : p.u), (p, q, s) => ({ x: p.x + (q.x - p.x) * s, y: p.y + (q.y - p.y) * s, z: p.z + (q.z - p.z) * s, u: p.u + (q.u - p.u) * s, v: p.v + (q.v - p.v) * s, ny: p.ny })) : [pts];
  for (const pts of L_) { const k = b.n; b.room(pts.length); for (const p of pts) { const i = vert(B, b, p.x, p.y, p.z, nx, p.ny || 0, nz, p.u, p.v); b.d.aWall[i * 4] = L; b.d.aWall[i * 4 + 1] = H; b.d.aWall[i * 4 + 2] = fl; b.d.aWall[i * 4 + 3] = near; b.d.aStyle[i * 4] = seed & 255; b.d.aStyle[i * 4 + 1] = seed >> 8 & 255; b.d.aStyle[i * 4 + 2] = style; b.d.aStyle[i * 4 + 3] = pal; }
  for (let i = 1; i < pts.length - 1; i++) b.idx(k, k + i, k + i + 1); }
}
function woodPoly(B, pts, nx, ny, nz, t, ao) { const b = B.wood, k = b.n; b.room(pts.length); for (const p of pts) { const i = vert(B, b, p[0], p[1], p[2], nx, ny, nz, p[3], p[4]); b.d.color[i * 4] = b.d.color[i * 4 + 1] = b.d.color[i * 4 + 2] = Math.min(255, 127 * t); b.d.color[i * 4 + 3] = 255 * ao; } for (let i = 1; i < pts.length - 1; i++) b.idx(k, k + i, k + i + 1); }
// upright box with its own axes. faces: 4 sides (+ top), walls of style 0
function box(B, cx, cz, ax, az, hx, hz, y0, y1, seed, pal, top = true) {
  const c = [[-hx, hz], [hx, hz], [hx, -hz], [-hx, -hz]].map(([a, b]) => [cx + ax * a - az * b, cz + az * a + ax * b]);
  for (let j = 0; j < 4; j++) { const a = c[j], b = c[(j + 1) % 4], L = Math.hypot(b[0] - a[0], b[1] - a[1]), rx = (b[0] - a[0]) / L, rz = (b[1] - a[1]) / L; wallPoly(B, [{ x: a[0], y: y0, z: a[1], u: 0, v: 0 }, { x: b[0], y: y0, z: b[1], u: L, v: 0 }, { x: b[0], y: y1, z: b[1], u: L, v: y1 - y0 }, { x: a[0], y: y1, z: a[1], u: 0, v: y1 - y0 }], -rz, rx, L, y1 - y0, 1, 0, seed, 0, pal); }
  if (top) { const w = c.map((p, i) => ({ x: p[0], y: y1, z: p[1], u: i % 3 ? 2 * hx : 0, v: i < 2 ? 0 : 2 * hz, ny: 1 })); wallPoly(B, w, 0, 0, 2 * hx, 1, 1, 0, seed, 0, pal); }
}
// inside of an open loft: inner faces of the parapet, its coping, and a floor of boards
function rim(B, cx, cz, ax, az, hx, hz, y0, y1, seed, pal, floor) {
  const ring = (w) => [[-hx + w, hz - w], [hx - w, hz - w], [hx - w, -hz + w], [-hx + w, -hz + w]].map(([a, b]) => [cx + ax * a - az * b, cz + az * a + ax * b]), o = ring(-0.03), c = ring(0.17);
  for (let j = 0; j < 4; j++) { const k = (j + 1) % 4, a = c[j], b = c[k], L = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = (b[1] - a[1]) / L, nz = -(b[0] - a[0]) / L;
    wallPoly(B, [{ x: b[0], y: y0, z: b[1], u: 0, v: 0 }, { x: a[0], y: y0, z: a[1], u: L, v: 0 }, { x: a[0], y: y1, z: a[1], u: L, v: y1 - y0 }, { x: b[0], y: y1, z: b[1], u: 0, v: y1 - y0 }], nx, nz, L, y1 - y0, 1, 0, seed, 0, pal);
    woodPoly(B, [[o[j][0], y1 + 0.02, o[j][1], 0, 0], [o[k][0], y1 + 0.02, o[k][1], L, 0], [b[0], y1 + 0.02, b[1], L, 0.2], [a[0], y1 + 0.02, a[1], 0, 0.2]], 0, 1, 0, 0.9, 0.45); }
  if (floor) woodPoly(B, [...c].map((p, i) => [p[0], y0, p[1], i % 3 ? 2 * hx : 0, i < 2 ? 0 : 2 * hz]), 0, 1, 0, 0.8, 0.3);
}

// one roof cell -> roof triangles. detail: 0 near (planes handed out, eave underside), 1 mid, 2 far
function roofCell(B, r, C, detail, over, verge) {
  const { hull, faces, off } = roofFaces(r, C, over, verge), y = r.y, k = Math.sqrt(1 + r.pitch * r.pitch), lo = r.seed & 255, hi = r.seed >> 8, age = 70 + Math.floor(rnd(r.seed, 31) * 185);
  for (const f of faces) {
    const e = C[f.e], P = f.poly, b = B.roof, ex = e.x + e.dx * e.L, ez = e.z + e.dz * e.L, o = f.flat ? 0 : off[f.e];
    let ny = 1 / k, nx = -e.mx * r.pitch / k, nz = -e.mz * r.pitch / k; if (f.flat) { nx = nz = 0; ny = 1; } const uv = P.map((p) => [-((p.x - ex) * e.dx + (p.z - ez) * e.dz), f.flat ? dist(e, p.x, p.z) : (dist(e, p.x, p.z) + o) * k]);
    let um = 0; for (const w of uv) um += w[0]; um /= uv.length;
    const E = [null, null, null, null], n = P.length;                                    // ridge, hip left, hip right, verge: the longest border of each sort
    for (let i = 0; i < n; i++) { const l = P[i].l, a = uv[i], c = uv[(i + 1) % n], len = Math.hypot(c[0] - a[0], c[1] - a[1]); if (len < 0.05) continue; let s = -1;
      if (l >= 100) { const q = C[l - 100]; s = q.mx * e.mx + q.mz * e.mz < -0.7 ? 0 : (a[0] + c[0]) / 2 < um ? 1 : 2; } else if (l >= 0 && l !== f.e && C[l].t === GABLE) s = 3; if (s >= 0 && (!E[s] || len > E[s][4])) E[s] = [a[0], a[1], (c[0] - a[0]) / len, (c[1] - a[1]) / len, len]; }
    const Q0 = P.map((p, i) => ({ x: p.x, z: p.z, a: uv[i][0], b: uv[i][1] })), cut = B.sub && r.pitch > 0 ? pieces(Q0, B.sub, (q, i) => (i ? q.b : q.a), (p, q, s) => ({ x: p.x + (q.x - p.x) * s, z: p.z + (q.z - p.z) * s, a: p.a + (q.a - p.a) * s, b: p.b + (q.b - p.b) * s })) : [Q0];
    for (const Q of cut) { const base = b.n, m = Q.length; b.room(m);
      for (const q of Q) { const d = dist(e, q.x, q.z), v = vert(B, b, q.x, y + r.H + (f.flat ? 0 : r.pitch * d), q.z, nx, ny, nz, q.a, q.b); b.d.aRoof[v * 4] = lo; b.d.aRoof[v * 4 + 1] = hi; b.d.aRoof[v * 4 + 2] = f.flat ? 5 : B.wantPlanes && detail === 0 ? 128 : 0;        // 128: this plane is handed to the roof chain
        b.d.aRoof[v * 4 + 3] = age;
        for (let s = 0; s < 4; s++) { const w = E[s]; b.d.aEdge[v * 4 + s] = w ? Math.min(60, Math.abs((q.a - w[0]) * w[3] - (q.b - w[1]) * w[2])) : 60; } }
      for (let i = 1; i < m - 1; i++) b.idx(base, base + i + 1, base + i); }                  // counter clockwise from above: x right, z down flips the order
    if (B.wantPlanes && !f.flat && detail === 0) B.planes.push({ cx: r.cx, cz: r.cz, pts: P.map((p) => [p.x, y + r.H + r.pitch * dist(e, p.x, p.z), p.z]), uv, seed: r.seed, kind: 0, age: age / 255, eave: e.t === EAVE });
  }
  // ridge and hips: a raised row of tiles, half of it on each face
  if (detail < 2 && r.pitch > 0 && over > 0.2) for (const f of faces) { if (f.flat) continue; const e = C[f.e], P = f.poly, b = B.roof, ex = e.x + e.dx * e.L, ez = e.z + e.dz * e.L; let qx = 0, qz = 0; for (const p of P) { qx += p.x / P.length; qz += p.z / P.length; }
    for (let i = 0; i < P.length; i++) { if (P[i].l < 100) continue; const a = P[i], c = P[(i + 1) % P.length], dx = c.x - a.x, dz = c.z - a.z, L = Math.hypot(dx, dz); if (L < 0.5) continue; let mx = -dz / L, mz = dx / L; if ((qx - a.x) * mx + (qz - a.z) * mz < 0) { mx = -mx; mz = -mz; }
      const w = 0.15, n = B.sub ? Math.max(1, Math.round(L / 1.6)) : 1, Y = (x, z) => y + r.H + r.pitch * dist(e, x, z), top = 0.085; let hx = mx * top, hz = mz * top, hy = w; const l = Math.hypot(hx, hy, hz); hx /= l; hy /= l; hz /= l; const base = b.n; b.room(2 * n + 2);
      for (let s = 0; s <= n; s++) for (let k = 0; k < 2; k++) { const x = a.x + dx * s / n + mx * w * k, z = a.z + dz * s / n + mz * w * k, v = vert(B, b, x, Y(x, z) + (k ? 0.012 : top), z, hx, hy, hz, -((x - ex) * e.dx + (z - ez) * e.dz), (dist(e, x, z) + off[f.e]) * Math.sqrt(1 + r.pitch * r.pitch)); b.d.aRoof[v * 4] = lo; b.d.aRoof[v * 4 + 1] = hi; b.d.aRoof[v * 4 + 2] = B.wantPlanes && detail === 0 ? 128 : 0; b.d.aRoof[v * 4 + 3] = age; b.d.aEdge[v * 4] = k * w; b.d.aEdge[v * 4 + 1] = b.d.aEdge[v * 4 + 2] = b.d.aEdge[v * 4 + 3] = 60; }
      const flip = dx * mz - dz * mx > 0; for (let s = 0; s < n; s++) { const o = base + 2 * s; if (flip) b.idx(o, o + 1, o + 3, o, o + 3, o + 2); else b.idx(o, o + 3, o + 1, o, o + 2, o + 3); } } }
  let round = 0; for (let i = 0; i < hull.length; i++) { const p = hull[i], q = hull[(i + 1) % hull.length]; round += Math.hypot(p.x - q.x, p.z - q.z); } const small = round < 24;      // open lofts, chimneyed lean-tos: a lath, not a board
  if (detail < 2 && r.pitch > 0) for (let i = 0; i < hull.length; i++) {                   // boards under the eaves and the edge board; over a gable they follow the roof up to the ridge and down again
    const l = hull[i].l, e = C[l]; if (l < 0 || !e || !(e.t === EAVE || e.t === GABLE)) continue; const A = hull[i], Z = hull[(i + 1) % hull.length], cuts = [A];
    if (e.t === GABLE) { const X = Z.x - A.x, Y = Z.z - A.z, M = Math.hypot(X, Y) || 1, on = []; for (const f of faces) for (const p of f.poly) { const s = ((p.x - A.x) * X + (p.z - A.z) * Y) / M; if (s > 0.1 && s < M - 0.1 && Math.abs((p.x - A.x) * Y - (p.z - A.z) * X) / M < 0.01) on.push([s, p]); } on.sort((a, b) => a[0] - b[0]); let was = 0; for (const [s, p] of on) if (s - was > 0.1) { cuts.push(p); was = s; } }
    cuts.push(Z); for (let cut = 1; cut < cuts.length; cut++) { const a = cuts[cut - 1], c = cuts[cut], th = small ? 0.05 : 0.13, ha = y + r.H - th + (e.t === EAVE ? -r.pitch * off[l] : cellHeight(r, C, a.x, a.z) - r.H), hc = y + r.H - th + (e.t === EAVE ? -r.pitch * off[l] : cellHeight(r, C, c.x, c.z) - r.H);
    const o = off[l] + 0.02, ia = [a.x + e.mx * o, a.z + e.mz * o], ic = [c.x + e.mx * o, c.z + e.mz * o], len = Math.hypot(c.x - a.x, c.z - a.z), t = 0.55 + 0.5 * rnd(r.seed, 33); if (len < 0.05) continue;
    const up = e.t === EAVE ? r.pitch * o : 0; woodPoly(B, [[a.x, ha, a.z, 0, 0], [ia[0], ha + up, ia[1], 0, o], [ic[0], hc + up, ic[1], len, o], [c.x, hc, c.z, len, 0]].reverse(), e.mx * r.pitch / k, -1 / k, e.mz * r.pitch / k, t, 0.55);
    woodPoly(B, [[c.x, hc, c.z, 0, 0], [a.x, ha, a.z, len, 0], [a.x, ha + th, a.z, len, th], [c.x, hc + th, c.z, 0, th]], -e.mx, 0, -e.mz, t * 1.1, 0.95);
    if (B.rafters && e.t === EAVE && over > 0.3) {                                         // rafter ends under the overhang
      const m = Math.max(1, Math.round(len / (0.52 + 0.12 * rnd(r.seed, 34)))), ux = (c.x - a.x) / len, uz = (c.z - a.z) / len, w = 0.045 + 0.015 * rnd(r.seed, 35), d = 0.11 + 0.03 * rnd(r.seed, 36), q = off[l] - 0.05, nx = -e.mx, nz = -e.mz;
      for (let s = 0; s < m; s++) { const g = len * (s + 0.5 + 0.22 * (rnd(r.seed + s, 131) - 0.5)) / m, x = a.x + ux * g - nx * 0.05, z = a.z + uz * g - nz * 0.05, h0 = ha + r.pitch * 0.05, h1 = h0 + r.pitch * q, T = t * (0.75 + 0.5 * rnd(r.seed + s, 132)), R = (k, o, v) => [x + ux * k - nx * o, (o ? h1 : h0) + v, z + uz * k - nz * o, k + o, v];
        woodPoly(B, [R(w, 0, -d), R(-w, 0, -d), R(-w, 0, 0), R(w, 0, 0)], nx, 0, nz, T * 1.1, 0.8); woodPoly(B, [R(w, q, -d), R(w, 0, -d), R(w, 0, 0), R(w, q, 0)], ux, 0, uz, T, 0.5); woodPoly(B, [R(-w, 0, -d), R(-w, q, -d), R(-w, q, 0), R(-w, 0, 0)], -ux, 0, -uz, T, 0.5); woodPoly(B, [R(-w, 0, -d), R(w, 0, -d), R(w, q, -d), R(-w, q, -d)], 0, -1, 0, T * 0.8, 0.4); } } }
  }
}
// upright triangles and strips between the eaves level and the roof along gable, party and cut edges
// walls: what stands below (from the plan edges), so that a gable carries on with the same tint, courses and plaster
function gables(B, r, C, detail, walls) {
  if (r.pitch === 0) return; const n = C.length, pl = C.filter((e) => e.t === EAVE || e.t === GUTTER);
  for (let j = 0; j < n; j++) {
    const e = C[j]; if (e.t === EAVE || e.t === GUTTER || e.L < 0.4) continue; const at = (t) => { let h = 1e9; for (const q of pl) h = Math.min(h, r.pitch * dist(q, e.x + e.dx * t, e.z + e.dz * t)); return Math.max(0, h); };
    const T = [0, e.L]; for (let a = 0; a < pl.length; a++) for (let b = a + 1; b < pl.length; b++) { const f = (t) => dist(pl[a], e.x + e.dx * t, e.z + e.dz * t) - dist(pl[b], e.x + e.dx * t, e.z + e.dz * t), f0 = f(0), f1 = f(e.L); if (f0 * f1 < 0) T.push(e.L * f0 / (f0 - f1)); }
    T.sort((a, b) => b - a); const S = T.map((t) => [t, at(t)]); let mx = 0; for (const s of S) mx = Math.max(mx, s[1]); if (mx < (detail > 1 ? 0.7 : 0.12)) continue;
    const P = (t, h) => ({ x: e.x + e.dx * t, y: r.y + r.H + h, z: e.z + e.dz * t, u: e.L - t, v: r.H + h }), pts = [P(e.L, 0), P(0, 0)]; for (let i = S.length - 1; i >= 0; i--) if (S[i][1] > 0.01) pts.push(P(S[i][0], S[i][1])); if (pts.length < 3) continue;
    const cx = e.x + e.dx * e.L / 2, cz = e.z + e.dz * e.L / 2, w = walls?.find((w) => w.dx * e.dx + w.dz * e.dz > 0.98 && Math.abs((cx - w.x) * e.mx + (cz - w.z) * e.mz) < 0.2 && ((u) => u > -0.2 && u < w.L + 0.2)((w.x - cx) * w.dx + (w.z - cz) * w.dz));
    if (w) { for (const p of pts) { p.u = (w.x - p.x) * w.dx + (w.z - p.z) * w.dz; p.v -= w.v0; } wallPoly(B, pts, -e.mx, -e.mz, w.L, w.H, w.F, 0, w.seed, w.st, r.pal); } else wallPoly(B, pts, -e.mx, -e.mz, e.L, r.H, r.F, 0, r.seed, e.t === GABLE ? r.style : 0, r.pal);
  }
}
const mini = (r, cx, cz, ax, az, hx, hz, H, pitch, t = EAVE) => ({ ...r, cx, cz, H, pitch, flat: false, cells: [prep([[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]].map(([a, b]) => ({ x: cx + ax * a - az * b, z: cz + az * a + ax * b, t })))] });

// battlements along the top of a wall edge
function merlons(B, r, a, b, y, far) {
  const L = Math.hypot(b.x - a.x, b.z - a.z); if (L < 2.4) return; const dx = (b.x - a.x) / L, dz = (b.z - a.z) / L, n = Math.max(1, Math.round((L + 0.9) / 2.2)), s = L / n;
  for (let i = 0; i < n; i++) { const t = (i + 0.5) * s; box(B, a.x + dx * t - dz * 0.24, a.z + dz * t + dx * 0.24, dx, dz, s * 0.29, 0.24, y - 0.05, y + 1.35, r.seed, r.pal, !far); }
}
// a room over a lane, or the arch of an outer gate: two pierced faces and the vault between them. y = springing
function archRoom(B, r, detail, over, verge) {
  const R = r.rings[0]; if (!R || R.length !== 4) return; const n = detail > 1 ? 4 : 10, y = r.y, par = r.flat ? 1.1 : 0, W = Math.hypot(R[1].x - R[0].x, R[1].z - R[0].z), up = Math.min(W / 2, r.H - 0.6), top = r.H + par, mid = Math.min(top, up + 0.25);
  const h = (t) => { const s = 2 * t - 1; return up * Math.sqrt(Math.max(0, 1 - s * s)); }, at = (a, b, t) => ({ x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t });
  for (const j of [0, 2]) { const a = R[j], b = R[j + 1], L = Math.hypot(b.x - a.x, b.z - a.z), nx = (b.z - a.z) / L, nz = -(b.x - a.x) / L, q = (t, v) => { const p = at(a, b, t); return { x: p.x, y: y + v, z: p.z, u: L * (1 - t), v }; };
    for (let i = 0; i < n; i++) { const c = (1 - Math.cos(i / n * Math.PI)) / 2, d = (1 - Math.cos((i + 1) / n * Math.PI)) / 2; wallPoly(B, [q(d, h(d)), q(c, h(c)), q(c, mid), q(d, mid)], nx, nz, L, mid, 1, 0, r.seed, 0, r.pal); }
    if (top > mid + 0.05) wallPoly(B, [q(1, mid), q(0, mid), q(0, top), q(1, top)].map((p) => ({ ...p, v: p.v - mid })), nx, nz, L, top - mid, r.F, 0, (r.seed + j * 131) & 65535, r.style, r.pal);
    if (r.src === 9) merlons(B, r, a, b, y + top, detail > 1); }
  const [a, b, c, d] = R, D = Math.hypot(c.x - b.x, c.z - b.z);
  for (let i = 0; i < n; i++) { const s = (1 - Math.cos(i / n * Math.PI)) / 2, t = (1 - Math.cos((i + 1) / n * Math.PI)) / 2, m = (s + t) / 2, k = 2 * m - 1, ny = -Math.sqrt(1 - k * k), ux = (b.x - a.x) / W, uz = (b.z - a.z) / W, P = (e, f, w, v) => { const p = at(e, f, w); return { x: p.x, y: y + h(w), z: p.z, u: v, v: W * w, ny }; };
    wallPoly(B, [P(a, b, s, 0), P(a, b, t, 0), P(d, c, t, D), P(d, c, s, D)], -ux * k, -uz * k, D, W, 1, 0, r.seed, 0, r.pal); }
  for (const C of r.cells) { roofCell(B, r, C, detail, over, verge); gables(B, r, C, detail); }
}
// chimneys of several kinds: four stubs under a small tiled roof; a stone slab on two bricks; a shaft with a spreading head; a plain flue with a tile leant on it
function chimney(B, r, x, z, ax, az, s, y0, h, pal, detail, i) {
  const k = rnd(r.seed, 101 + i), near = detail === 0, sq = 1 + 0.5 * rnd(r.seed, 105 + i), p = (hx, hz, a, b, ya, yb, top, pl = pal) => box(B, x + ax * a - az * b, z + az * a + ax * b, ax, az, hx, hz, ya, yb, r.seed + i * 7, pl, top);
  if (k < 0.40) { p(s, s * sq, 0, 0, y0 - 0.7, y0 + h, false); if (near) for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) p(0.06, 0.06, a * s * 0.72, b * s * sq * 0.78, y0 + h - 0.02, y0 + h + 0.2, false, 12); const q = mini(r, x, z, ax, az, s + 0.02, s * sq + 0.02, y0 - r.y + h + (near ? 0.18 : 0), 0.5); roofCell(B, q, q.cells[0], 1, 0.07, 0); }
  else if (k < 0.62) { const w = s * 1.5, H = h * 0.72; p(w, s * 0.8, 0, 0, y0 - 0.7, y0 + H, true); if (near) { for (const a of [-1, 0, 1]) p(0.055, s * 0.7, a * w * 0.82, 0, y0 + H - 0.02, y0 + H + 0.17, false, 12); p(w + 0.09, s * 0.8 + 0.09, 0, 0, y0 + H + 0.17, y0 + H + 0.25, true, 7); } }
  else if (k < 0.84) { const w = s * 0.82, H = h * 1.12; p(w, w, 0, 0, y0 - 0.7, y0 + H, false); if (near) { p(w * 1.22, w * 1.22, 0, 0, y0 + H - 0.03, y0 + H + 0.10, true); p(w * 1.45, w * 1.45, 0, 0, y0 + H + 0.10, y0 + H + 0.30, true); p(w * 1.02, w * 1.02, 0, 0, y0 + H + 0.30, y0 + H + 0.52, true); } else p(w * 1.4, w * 1.4, 0, 0, y0 + H, y0 + H + 0.4, true); }
  else { p(s * 0.85, s * 0.85 * sq, 0, 0, y0 - 0.7, y0 + h * 0.62, true, 12); if (near) p(s * 0.8, 0.03, 0, s * 0.3, y0 + h * 0.62, y0 + h * 0.62 + 0.28, true, 12); }
}
// where the smoke leaves the chimneys of a house: [x, y, z] ... The same places as in addBuilding
const LIVED = new Set(['house', 'palazzo', 'farm', 'villa', 'convent']);
function biggest(r) { let best = null, ba = 0; for (const C of r.cells) { let s = 0; for (let j = 1; j < C.length - 1; j++) s += Math.abs((C[j].x - C[0].x) * (C[j + 1].z - C[0].z) - (C[j + 1].x - C[0].x) * (C[j].z - C[0].z)); if (s > ba) { ba = s; best = C; } } return [best, ba / 2]; }
function chimneys(r, best, ba) {
  const out = [], kind = KINDS[r.kind]; if (!LIVED.has(kind) || !best) return out; let mx = 0, mz = 0; for (const p of best) { mx += p.x; mz += p.z; } mx /= best.length; mz /= best.length; let ax = 1, az = 0, al = 0; for (const e of best) if (e.L > al) { al = e.L; ax = e.dx; az = e.dz; }
  const nc = (rnd(r.seed, 51) < 0.62 ? 1 : 0) + (ba > 90 && rnd(r.seed, 52) < 0.45 ? 1 : 0) + (kind === 'palazzo' ? 1 : 0);
  for (let i = 0; i < nc; i++) { const t = (rnd(r.seed, 53 + i) - 0.5) * al * 0.62, w = (rnd(r.seed, 57 + i) - 0.5) * 2.4, x = mx + ax * t - az * w, z = mz + az * t + ax * w; if (!inCell(best, x, z, -0.6)) continue; out.push({ i, x, z, ax, az, y: r.y + cellHeight(r, best, x, z), h: 1.1 + 1.1 * rnd(r.seed, 61 + i), s: 0.27 + 0.14 * rnd(r.seed, 65 + i) }); } return out;
}
export function flues(r) { return chimneys(r, ...biggest(r)).map((c) => { const k = rnd(r.seed, 101 + c.i), y = c.y + (k < 0.40 ? c.h + 0.12 : k < 0.62 ? c.h * 0.72 + 0.10 : k < 0.84 ? c.h * 1.12 + 0.48 : c.h * 0.62 + 0.05), o = bend(c.x, y, c.z); return [c.x + o[0], y + o[1], c.z + o[2]]; }); }
// hatch to the roof, purlin ends under the verge
function trimmings(B, r, best, area, lived) {
  const n = best.length, eaves = best.filter((e) => e.t === EAVE && e.L > 3.2);
  if (lived && eaves.length && area > 34 && rnd(r.seed, 111) < 0.11) { const e = eaves[Math.floor(rnd(r.seed, 112) * eaves.length)], t = e.L * (0.25 + 0.5 * rnd(r.seed, 113)), o = 2.0 + 0.8 * rnd(r.seed, 114), x = e.x + e.dx * t + e.mx * o, z = e.z + e.dz * t + e.mz * o, hx = 0.55 + 0.2 * rnd(r.seed, 115), hz = 0.75;
    if (inCell(best, x, z, -0.9)) { const h = cellHeight(r, best, x - e.mx * hz, z - e.mz * hz), top = h + 1.15; box(B, x, z, e.dx, e.dz, hx, hz, r.y + h - 0.5, r.y + top, r.seed, r.pal, false); const q = { ...r, cx: x, cz: z, H: top, pitch: 0.2, flat: false, cells: [prep([[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]].map(([a, b], i) => ({ x: x + e.dx * a + e.mx * b, z: z + e.dz * a + e.mz * b, t: i === 0 ? EAVE : GABLE })))] }; roofCell(B, q, q.cells[0], 1, 0.16, 0.1); gables(B, q, q.cells[0], 0);
      const f = hz + 0.02, w = hx * 0.72, P = (a, b) => [x + e.dx * a - e.mx * f, r.y + b, z + e.dz * a - e.mz * f, a, b]; woodPoly(B, [P(-w, h + 0.12), P(w, h + 0.12), P(w, top - 0.12), P(-w, top - 0.12)], -e.mx, 0, -e.mz, 0.5 + 0.4 * rnd(r.seed, 116), 0.8); } }
  for (const e of best) { if (e.t !== GABLE || e.L < 2.5) continue; const m = Math.max(2, Math.round(e.L / 1.5)), nx = -e.mx, nz = -e.mz; for (let i = 0; i <= m; i++) { const t = 0.12 + (e.L - 0.24) * i / m, x = e.x + e.dx * t, z = e.z + e.dz * t, h = r.y + cellHeight(r, best, x + e.mx * 0.05, z + e.mz * 0.05) - 0.13, w = 0.07, d = 0.15, o = 0.17 + 0.04 * rnd(r.seed + i, 117), c = 0.7 + 0.5 * rnd(r.seed + i, 118);
    const P = (a, b, y) => [x + e.dx * a + nx * b, y, z + e.dz * a + nz * b, a + b, y]; woodPoly(B, [P(w, o, h - d), P(-w, o, h - d), P(-w, o, h), P(w, o, h)], nx, 0, nz, c * 1.1, 0.9); woodPoly(B, [P(w, 0, h - d), P(w, o, h - d), P(w, o, h), P(w, 0, h)], e.dx, 0, e.dz, c, 0.7); woodPoly(B, [P(-w, o, h - d), P(-w, 0, h - d), P(-w, 0, h), P(-w, o, h)], -e.dx, 0, -e.dz, c, 0.7); woodPoly(B, [P(-w, 0, h - d), P(-w, o, h - d), P(w, o, h - d), P(w, 0, h - d)], 0, -1, 0, c * 0.8, 0.5); } }
}
export function addBuilding(B, r, detail) {
  const kind = KINDS[r.kind], y = r.y, far = detail > 1, over = overhang(r), verge = 0.22;
  if (kind === 'arch') { archRoom(B, r, detail, over, verge); return; }
  const par = r.flat ? 1.1 : 0;                                                        // parapet of a flat tower
  const walls = []; if (kind !== 'loggia') r.rings.forEach((R, k) => { const n = R.length, own = far ? 0 : front(r);
    const E = R.map((a, j) => { const b = R[(j + 1) % n], dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz); if (L < 0.12 || a.nh !== null) return { out: false, d: 0, j: 0 }; const nx = dz / L, nz = -dx / L, e = far ? null : eaveOf(r, a, b, nx, nz); return { nx, nz, L, eave: !!e, out: true, d: e ? own : 0, j: e && r.F > 1 ? e.j || 0 : 0 }; });
    const corner = (p, A, B) => { if (!A.out || !B.out || A.L < 0.4 || B.L < 0.4) return null; const c = A.nx * B.nz - A.nz * B.nx; if (Math.abs(c) < 0.3) return A.d === B.d ? { x: p.x + B.nx * B.d, z: p.z + B.nz * B.d } : null; return { x: p.x + (A.d * B.nz - B.d * A.nz) / c, z: p.z + (A.nx * B.d - B.nx * A.d) / c }; };       // where the moved walls of one house meet
    for (let j = 0; j < n; j++) {
    const a = R[j], b = R[(j + 1) % n], dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz); if (L < 0.12) continue; const nx = dz / L, nz = -dx / L, top = r.H + par;
    if (a.nh === null) { const f = E[j], cs = corner(a, E[(j + n - 1) % n], f), ce = corner(b, f, E[(j + 1) % n]), s = cs || { x: a.x + nx * f.d, z: a.z + nz * f.d }, t = ce || { x: b.x + nx * f.d, z: b.z + nz * f.d }, W = Math.hypot(t.x - s.x, t.z - s.z), g0 = Math.min(a.g, b.g), h = r.H - r.pitch * f.d - g0, st = L > 1.7 ? r.style : 0, seed = wallSeed(r, k, j), near = detail === 0 && B.wantFacades && st ? 1 : 0, vi = B.wall.n;
      if (!f.eave) walls.push({ x: t.x, z: t.z, dx: dx / L, dz: dz / L, L: W, H: h, v0: g0, F: r.F, seed, st });
      const plane = (o, v0, v1) => wallPoly(B, [{ x: t.x + nx * o, y: y + g0 + v0, z: t.z + nz * o, u: 0, v: v0 }, { x: s.x + nx * o, y: y + g0 + v0, z: s.z + nz * o, u: W, v: v0 }, { x: s.x + nx * o, y: y + g0 + v1, z: s.z + nz * o, u: W, v: v1 }, { x: t.x + nx * o, y: y + g0 + v1, z: t.z + nz * o, u: 0, v: v1 }], nx, nz, W, h, r.F, 0, seed, st, r.pal);
      const cheek = (p, i, o, v0, v1, m, vb = v1) => { const q = [{ x: p.x + nx * i, z: p.z + nz * i, v: vb }, { x: p.x + nx * o, z: p.z + nz * o, v: v1 }]; if (m < 0) q.reverse(); wallPoly(B, [[0, v0], [1, v0], [1, q[1].v], [0, q[0].v]].map(([w, v]) => ({ x: q[w].x, y: y + g0 + v, z: q[w].z, u: w * (o - i), v })), m * dx / L, m * dz / L, o - i, v1 - v0, 1, 0, seed, 0, r.pal); };        // m: 1 at the end of the ring edge, -1 at its start
      const jy = f.j ? floorSpan(h, r.F, 1, r.style, seed)[0] : 0, jo = f.j - f.d, head = h + par - (f.eave && !par ? 0.08 : 0); let jt = null;
      if (f.j && jo > 0.2 && h - jy > 1.8) { const v1 = head - r.pitch * jo; jt = { y: jy, out: jo }; plane(0, -0.8, jy); plane(jo, jy, v1); cheek(t, 0, jo, jy, v1, 1, head); cheek(s, 0, jo, jy, v1, -1, head);
        const U = [[s, 0], [s, jo], [t, jo], [t, 0]].map(([p, o]) => ({ x: p.x + nx * o, z: p.z + nz * o, o, u: p === s ? W : 0 })); wallPoly(B, U.map((p) => ({ x: p.x, y: y + g0 + jy, z: p.z, u: p.u, v: p.o, ny: -1 })), 0, 0, W, 1, 1, 0, seed, 0, r.pal); if (detail === 0) woodPoly(B, U.map((p) => [p.x, y + g0 + jy - 0.03, p.z, p.u, p.o]), 0, -1, 0, 0.8, 0.5); }
      else plane(0, -0.8, head);
      if (f.d > 0.02) { if (!ce) cheek(t, -f.d, 0, -0.8, jt ? jy : head, 1); if (!cs) cheek(s, -f.d, 0, -0.8, jt ? jy : head, -1); }
      if (near) B.facades.push({ cx: r.cx, cz: r.cz, over: !f.eave ? 0 : jt ? Math.min(over, 0.5) : over - f.d, slope: r.pitch, kind: r.kind, vi, vn: B.wall.n - vi, x: t.x, y: y + g0, z: t.z, rx: -dx / L, rz: -dz / L, nx, nz, L: W, H: h, floors: r.F, seed, style: st, palette: r.pal, jetty: jt });
    } else { const foot = Math.min(0, a.g, b.g) - 0.8, h0 = a.nh === 0 ? foot : Math.max(a.nh - 0.6, -1), up = top - a.nh - 0.5;
      // the side towards the neighbour: a front may stand back, or a joint gape by a hand, so the wall goes down to the ground, and 0.9 m behind the corner a piece of wall closes the joint. Both lie unseen inside the neighbour where the houses touch
      if (!far) { const low = foot, lid = Math.min(h0, top), piece = (p, q, mx, mz, y1, w) => wallPoly(B, [{ x: q.x, y: y + low, z: q.z, u: 0, v: low }, { x: p.x, y: y + low, z: p.z, u: w, v: low }, { x: p.x, y: y + y1, z: p.z, u: w, v: y1 }, { x: q.x, y: y + y1, z: q.z, u: 0, v: y1 }], mx, mz, w, r.H, r.F, 0, (r.seed + j * 131) & 65535, 0, r.pal);
        if (lid > low + 0.2) piece(a, b, nx, nz, lid, L);
        const X = dx / L, Z = dz / L, hs = Math.min(top, a.nh), wide = 0.6; if (L > 1.3 && hs > 1) { if (E[(j + n - 1) % n].out) { const p = { x: a.x + X * 0.9, z: a.z + Z * 0.9 }; piece(p, { x: p.x + nx * wide, z: p.z + nz * wide }, -X, -Z, hs, wide); } if (E[(j + 1) % n].out) { const p = { x: b.x - X * 0.9, z: b.z - Z * 0.9 }; piece({ x: p.x + nx * wide, z: p.z + nz * wide }, p, X, Z, hs, wide); } } }
      if (up > 2.1 && L > 2.4 && (kind === 'house' || kind === 'palazzo') && rnd(r.seed + j, 21) < 0.78) {      // a wall that stands clear above the neighbour's roof has a few small windows
      const s0 = h0, o = a.nh + 0.5; walls.push({ x: b.x, z: b.z, dx: dx / L, dz: dz / L, L, H: top - o, v0: o, F: Math.max(1, Math.round((top - o) / 3.3)), seed: (r.seed + j * 131) & 65535, st: 6 }); wallPoly(B, [{ x: b.x, y: y + s0, z: b.z, u: 0, v: s0 - o }, { x: a.x, y: y + s0, z: a.z, u: L, v: s0 - o }, { x: a.x, y: y + top, z: a.z, u: L, v: top - o }, { x: b.x, y: y + top, z: b.z, u: 0, v: top - o }], nx, nz, L, top - o, Math.max(1, Math.round((top - o) / 3.3)), 0, (r.seed + j * 131) & 65535, 6, r.pal);
    } else { walls.push({ x: b.x, z: b.z, dx: dx / L, dz: dz / L, L, H: r.H, v0: 0, F: r.F, seed: (r.seed + j * 131) & 65535, st: 0 }); if (h0 < top - (far ? 1.6 : 0.15)) wallPoly(B, [{ x: b.x, y: y + h0, z: b.z, u: 0, v: h0 }, { x: a.x, y: y + h0, z: a.z, u: L, v: h0 }, { x: a.x, y: y + top, z: a.z, u: L, v: top }, { x: b.x, y: y + top, z: b.z, u: 0, v: top }], nx, nz, L, r.H, r.F, 0, (r.seed + j * 131) & 65535, 0, r.pal); } }
    if (par && !far) { const s = (p) => { const vx = r.cx - p.x, vz = r.cz - p.z, l = Math.hypot(vx, vz) || 1, w = 0.62 / l; return { x: p.x + vx * w, z: p.z + vz * w }; }, ia = s(a), ib = s(b);      // parapet with a real thickness: inner face and coping
      wallPoly(B, [{ x: ia.x, y: y + r.H - 0.1, z: ia.z, u: 0, v: 0 }, { x: ib.x, y: y + r.H - 0.1, z: ib.z, u: L, v: 0 }, { x: ib.x, y: y + top, z: ib.z, u: L, v: par }, { x: ia.x, y: y + top, z: ia.z, u: 0, v: par }], -nx, -nz, L, par, 1, 0, r.seed, 0, r.pal);
      wallPoly(B, [{ x: b.x, y: y + top, z: b.z, u: 0, v: 0, ny: 1 }, { x: a.x, y: y + top, z: a.z, u: L, v: 0, ny: 1 }, { x: ia.x, y: y + top, z: ia.z, u: L, v: 0.45, ny: 1 }, { x: ib.x, y: y + top, z: ib.z, u: 0, v: 0.45, ny: 1 }], 0, 0, L, 1, 1, 0, r.seed, 0, r.pal); }
  } });
  if (r.src === 9) for (const R of r.rings) for (let j = 0; j < R.length; j++) merlons(B, r, R[j], R[(j + 1) % R.length], y + r.H + par, far);
  for (const C of r.cells) { roofCell(B, r, C, detail, over, verge); gables(B, r, C, detail, walls); }
  let best = null, ba = 0; for (const C of r.cells) { let s = 0; for (let j = 1; j < C.length - 1; j++) s += Math.abs((C[j].x - C[0].x) * (C[j + 1].z - C[0].z) - (C[j + 1].x - C[0].x) * (C[j].z - C[0].z)); if (s > ba) { ba = s; best = C; } } ba /= 2;
  if (!best) return; let mx = 0, mz = 0; for (const p of best) { mx += p.x; mz += p.z; } mx /= best.length; mz /= best.length; let ax = 1, az = 0, al = 0; for (const e of best) if (e.L > al) { al = e.L; ax = e.dx; az = e.dz; }
  if (kind === 'loggia') { const c = r.cells[0]; for (const p of c) box(B, p.x + (mx - p.x) * 0.05, p.z + (mz - p.z) * 0.05, ax, az, 0.35, 0.35, y - 0.5, y + r.H, r.seed, 7, false); return; }
  const lived = kind === 'house' || kind === 'palazzo' || kind === 'farm' || kind === 'villa' || kind === 'convent';
  // altana: a small covered loggia riding on the roof
  const alt = (kind === 'house' && r.F > 1 && ba > 42 && rnd(r.seed, 41) < 0.12) || (kind === 'palazzo' && rnd(r.seed, 41) < 0.16);
  if (alt) { const hx = 1.7 + 2.3 * rnd(r.seed, 42) ** 1.5, hz = 1.5 + 0.9 * rnd(r.seed, 43), ry = cellHeight(r, best, mx, mz), h0 = r.H - 0.2, top = ry + 2.35; box(B, mx, mz, ax, az, hx, hz, y + h0, y + ry + 0.75, r.seed, r.pal, far); if (!far) rim(B, mx, mz, ax, az, hx, hz, y + ry + 0.06, y + ry + 0.75, r.seed, r.pal, true);
    if (far) box(B, mx, mz, ax, az, hx * 0.96, hz * 0.96, y + ry + 0.7, y + top, r.seed, 3, false);
    else { for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 1], [0, -1]]) { const a1 = a * (hx - 0.17), b1 = b * (hz - 0.17); box(B, mx + ax * a1 - az * b1, mz + az * a1 + ax * b1, ax, az, 0.16, 0.16, y + ry + 0.7, y + top, r.seed, r.pal, false); } }
    const q = mini(r, mx, mz, ax, az, hx, hz, top, 0.34); roofCell(B, q, q.cells[0], detail, 0.5, 0); }
  // a room set up later on one half of the roof: walls with windows, or an open loft on posts, under its own low roof
  const up = kind === 'house' && !alt && r.F > 1 && ba > 62 && al > 6.5 ? rnd(r.seed, 141) : 1;
  if (up < 0.24) { const open = up < 0.055, hx = Math.min(al * 0.36, 1.9 + 2.0 * rnd(r.seed, 142)), hz = 1.5 + 1.0 * rnd(r.seed, 143), sx = (rnd(r.seed, 144) - 0.5) * (al * 0.8 - 2 * hx), sz = (rnd(r.seed, 145) < 0.5 ? -1 : 1) * (0.6 + 1.2 * rnd(r.seed, 146)), x = mx + ax * sx - az * sz, z = mz + az * sx + ax * sz;
    if ([[-1, -1], [1, -1], [1, 1], [-1, 1]].every(([a, b]) => inCell(best, x + ax * a * hx - az * b * hz, z + az * a * hx + ax * b * hz, -0.35, 0))) {
      let lo = 1e9, hi = -1e9; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 0]]) { const h = cellHeight(r, best, x + ax * a * hx - az * b * hz, z + az * a * hx + ax * b * hz); lo = Math.min(lo, h); hi = Math.max(hi, h); } const top = Math.max(hi + 0.9, lo + 2.3 + 0.5 * rnd(r.seed, 147)), sill = open && !far ? hi + 0.25 : top;
      const c = [[-hx, hz], [hx, hz], [hx, -hz], [-hx, -hz]].map(([a, b]) => [x + ax * a - az * b, z + az * a + ax * b]);
      for (let j = 0; j < 4; j++) { const a = c[j], b = c[(j + 1) % 4], L = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / L, nz = (b[0] - a[0]) / L, H = sill - hi; wallPoly(B, [{ x: a[0], y: y + lo - 0.3, z: a[1], u: 0, v: lo - 0.3 - hi }, { x: b[0], y: y + lo - 0.3, z: b[1], u: L, v: lo - 0.3 - hi }, { x: b[0], y: y + sill, z: b[1], u: L, v: H }, { x: a[0], y: y + sill, z: a[1], u: 0, v: H }], nx, nz, L, Math.max(H, 0.3), 1, 0, (r.seed + j * 37) & 65535, !open && H > 1.7 ? 6 : 0, r.pal); }
      if (open && !far) rim(B, x, z, ax, az, hx, hz, y + lo - 0.05, y + sill, r.seed, r.pal, false);
      if (open && !far) { const m = Math.max(1, Math.round(hx / 1.1)); for (let i = 0; i <= m; i++) for (const b of [-1, 1]) { const a1 = (2 * i / m - 1) * (hx - 0.13), b1 = b * (hz - 0.13); box(B, x + ax * a1 - az * b1, z + az * a1 + ax * b1, ax, az, 0.11, 0.11, y + sill - 0.02, y + top + 0.05, r.seed, 7, false); } }
      const q = mini(r, x, z, ax, az, hx, hz, top, 0.3); if (rnd(r.seed, 148) < 0.55) { const s = sz > 0 ? 0 : 2; q.cells[0].forEach((e, i) => { e.t = i === s ? EAVE : GABLE; }); } roofCell(B, q, q.cells[0], detail, 0.32, 0.15); if (detail < 2) gables(B, q, q.cells[0], detail); } }
  // few chimneys, tall ones
  if (!far && lived) for (const c of chimneys(r, best, ba)) chimney(B, r, c.x, c.z, c.ax, c.az, c.s, c.y, c.h, rnd(r.seed, 69 + c.i) < 0.4 ? 12 : r.pal, detail, c.i);
  if (detail === 0 && r.pitch > 0 && !r.flat) trimmings(B, r, best, ba, lived);
}
export function buildBatch(recs, detail, ox, oy, oz, { drop, dropAt, facades = false, planes = false, rafters = false, sub = 0 } = {}) {
  const B = newBatch(ox, oy, oz); B.wantFacades = facades; B.wantPlanes = planes; B.rafters = rafters; B.sub = sub; let n = 0;
  for (const r of recs) { if ((r.id && drop && drop.has(r.id)) || (dropAt && dropAt(r.cx, r.cz))) continue; addBuilding(B, r, detail); n++; }
  return { count: n, roof: B.roof.done(), wall: B.wall.done(), wood: B.wood.done(), facades: B.facades, planes: B.planes };
}
