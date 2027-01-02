// The city as one object: terrain, buildings, river, trees, landmarks.
// createWorld({ engine, sky, city, quality, onProgress, base }) -> { ready, group, update(camera, dt), heightAt, surfaceAt, hit, spawn, windField, isWater, setCine, settled, setTime, stats, dispose }
import { oneMaterial } from './florence/one.js';
import { createHorizon } from './horizon.js';
import { lean, handOver } from './lean.js';
import * as THREE from 'three';
import { createCityMaterials } from './materials.js';
import { createTerrain, createBuildings, createClose, SKY, VIS_GLSL } from './tiles.js';
import { scatterTrees } from './scatter.js';
import { parse, cellHeight, inCell, overhang, jetty, KINDS, flues, rnd } from './worker-geo.js';
import { CLASSES } from './materials/ground.js';
import { riverLevel } from './materials/shore.glsl.js';
import { createWind } from '../flight/wind.js';
import { createBirds } from './birds.js';

const PLACE = {
  // off Monte Ceceri toward the dome (docs/HISTORY.md); position tested by the flight role
  florence: { spawn: { x: -420, z: 40, up: 105, heading: 1.4835, speed: 13 }, sills: [[972, 808, 828, 879], [985, 790, 972, 808], [-912, 229, -880, 300], [-958, 92, -912, 229]] },
};
const gunzip = async (b) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const undelta = (u, w, h) => { const o = new Uint8Array(w * h); for (let j = 0; j < h; j++) { let p = 0; for (let i = j * w; i < (j + 1) * w; i++) o[i] = p = (p + u[i]) & 255; } return o; };
const unhex = (id) => parseInt(String(id).slice(0, 8), 16) >>> 0;
const inPoly = (Q, x, z) => { let c = false; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) if ((Q[i][1] > z) !== (Q[j][1] > z) && x < (Q[j][0] - Q[i][0]) * (z - Q[i][1]) / (Q[j][1] - Q[i][1]) + Q[i][0]) c = !c; return c; };
// which side of a weir line x, z lies on: > 0 upstream (east)
const east = (s, x, z) => (x - s[0]) * (s[3] - s[1]) - (z - s[1]) * (s[2] - s[0]);

const Q_HIDE = typeof location === 'undefined' || new URLSearchParams(location.search).get('hide') !== '0';      // ?hide=0 draws everything, to compare
// phones: the houses of a square are unfolded when something asks for them, and only the last squares asked for stay open
function foldedMap(most = 30) { const F = new Map(), M = new Map(); return { fold(k, f) { F.set(k, f); }, get(k) { let L = M.get(k); if (L) return L; const f = F.get(k); if (!f) return undefined; L = f(); if (M.size >= most) M.delete(M.keys().next().value); M.set(k, L); return L; }, *values() { for (const f of F.values()) yield f(); }, has: (k) => F.has(k), get size() { return F.size; }, clear() { M.clear(); } }; }
export function createWorld({ engine, sky, city = 'florence', quality = engine.quality, onProgress = () => {}, base = './', landmarks = true, trees: wantTrees = true, materials } = {}) {
  const group = new THREE.Group(); group.name = 'world-' + city; const place = PLACE[city] || PLACE.florence, mats = materials || createCityMaterials({ engine, quality, city });
  const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }), wait = new Map(); let nid = 0; worker.onmessage = ({ data }) => { const w = wait.get(data.id); wait.delete(data.id); if (data.error) w[1](new Error(data.error)); else w[0](data); }; worker.onerror = (e) => console.error('world worker', e.message);
  const call = (m, tr) => new Promise((a, b) => { const id = ++nid; wait.set(id, [a, b]); worker.postMessage({ ...m, id }, tr || []); });
  let bytes = 0, steps = 0; const step = (n) => onProgress(Math.min(1, ++steps / 17), n), get = async (p) => { const r = await fetch(base + p); if (!r.ok) throw new Error(p + ' ' + r.status); return r; }, bin = async (p) => { const b = await (await get(p)).arrayBuffer(); bytes += b.byteLength; return b; }, json = async (p) => (await get(p)).json();
  let terrain = null, buildings = null, close = null, plants = null, marks = null, fields = null, birds = null, flames = null, cine = null, hero = null, TILE = 256, dead = false; const LITE = quality === 'low', recs = LITE ? foldedMap() : new Map(), mark = (L) => { for (const r of L) r.gone = (r.id && dropIds.has(r.id)) || dropPolys.some((Q) => inPoly(Q, r.cx, r.cz)); }, dropIds = new Set(), dropPolys = [], tops = [], P = new THREE.Vector3(), D = `data/${city}/`, W = { group, mats, spawn: { x: 0, y: 200, z: 0, heading: 0, speed: 12 } };

  W.heightAt = (x, z) => (terrain ? terrain.heightAt(x, z) : 50);
  // level of the Arno: three pools between two weirs (estimates, docs/GEO.md)
  W.waterAt = riverLevel;                                                   // within 3 cm of the river mesh over the middle 6 km of the river
  W.isWater = (x, z) => !!terrain && terrain.classAt(x, z) === 12 && W.heightAt(x, z) < W.waterAt(x, z) - 0.05;
  const solid = (x, z) => { const h = W.heightAt(x, z); return terrain && terrain.classAt(x, z) === 12 ? Math.max(h, W.waterAt(x, z)) : h; };
  function roofAt(x, z, pad = 0, py = 1e9) { let y = -1e9; const i = Math.floor(x / TILE), j = Math.floor(z / TILE); for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const L = recs.get((i + a) + ',' + (j + b)); if (!L || x < L.box[0] - 2 || x > L.box[2] + 2 || z < L.box[1] - 2 || z > L.box[3] + 2) continue; for (const r of L) { const q = r.box; if (r.gone || (r.kind === 11 && py < r.y + 1.2) || x < q[0] - 1.7 || x > q[2] + 1.7 || z < q[1] - 1.7 || z > q[3] + 1.7) continue; const out = overhang(r), ov = py < r.y + r.H - out * r.pitch - 0.3 ? 0 : out; const jet = r.jet && py > r.y + jetty(r) ? 1 : 0; for (const C of r.cells) if (inCell(C, x, z, pad, ov, jet)) {        // below the eaves only the wall is solid
      const h = r.y + (r.flat ? r.H + 1.1 : cellHeight(r, C, x, z)); if (h > y) y = h; } } } return y; }
  function markAt(x, z, y) { let t = -1e9; for (const g of tops) { const i = Math.floor(x - g.x0), j = Math.floor(z - g.z0); if (i < 0 || j < 0 || i >= g.w || j >= g.h) continue; const c = j * g.w + i, v = g.d[c]; if (v > t && !(y !== undefined && y < g.lo[c] - 0.3)) t = v; } return t; }       // y given: only what is solid at that height
  // top of whatever is solid at (x, z): ground, water, roof, landmark
  W.surfaceAt = (x, z, y) => Math.max(solid(x, z), roofAt(x, z, 0, y), markAt(x, z, y));      // y given: only what is solid at that height (open air under eaves)
  const nrm = (f, x, z, y) => { const e = 0.6, k = (v) => Math.max(y - 3, Math.min(y + 3, v)); return new THREE.Vector3(k(f(x - e, z)) - k(f(x + e, z)), 2 * e, k(f(x, z - e)) - k(f(x, z + e))).normalize(); };
  // sphere against the city: null, or { depth, normal, kind }
  W.hit = (p, r = 1) => {
    let best = null; const g = solid(p.x, p.z), put = (depth, normal, kind) => { if (depth > 0 && (!best || depth > best.depth)) best = { depth, normal, kind }; }, top = (x, z) => Math.max(roofAt(x, z, 0, p.y), markAt(x, z, p.y)); if (g + r > p.y) put(g + r - p.y, nrm(solid, p.x, p.z, p.y), W.isWater(p.x, p.z) ? 'water' : 'ground');
    if (p.y - r > g + 130) return best; const c = top(p.x, p.z); if (c + r > p.y) put(Math.min(c + r - p.y, 2), nrm((u, v) => Math.max(top(u, v), g), p.x, p.z, p.y), 'roof');
    else for (let k = 0; k < 8; k++) { const ca = Math.cos(k * 0.7853982), sa = Math.sin(k * 0.7853982); if (top(p.x + ca * r, p.z + sa * r) <= p.y) continue; let w = r; for (let q = r * 0.75; q > 0; q -= r * 0.25) if (top(p.x + ca * q, p.z + sa * q) > p.y) w = q; put(r - w + 0.05, new THREE.Vector3(-ca, 0, -sa), 'wall'); }
    return best;
  };
  // height of a landmark read from its own far model, 1 m grid. Air that runs in from outside under eaves, arches and loggias stays open (lo = underside there)
  function raster(o) {
    o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o); if (b.isEmpty() || b.max.x - b.min.x > 900) return; const x0 = Math.floor(b.min.x) - 1, z0 = Math.floor(b.min.z) - 1, w = Math.ceil(b.max.x - x0) + 2, h = Math.ceil(b.max.z - z0) + 2, d = new Float32Array(w * h).fill(-1e9), lo = new Float32Array(w * h).fill(1e9), wall = new Uint8Array(w * h), G = new Float32Array(w * h), V3 = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], [A, B, C] = V3;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) G[j * w + i] = solid(x0 + i + 0.5, z0 + j + 0.5);
    o.traverse((m) => { if (!m.isMesh) return; const p = m.geometry.attributes.position, ix = m.geometry.index, n = ix ? ix.count : p.count;
      for (let i = 0; i < n; i += 3) { V3.forEach((v, k) => v.fromBufferAttribute(p, ix ? ix.getX(i + k) : i + k).applyMatrix4(m.matrixWorld)); const D2 = (B.x - A.x) * (C.z - A.z) - (C.x - A.x) * (B.z - A.z), ux = B.x - A.x, uy = B.y - A.y, uz = B.z - A.z, vx = C.x - A.x, vy = C.y - A.y, vz = C.z - A.z, area = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx); if (area < 1e-6) continue;
        if (Math.abs(D2) < 0.12 * area) {                                                   // upright: walk along its plan line
          let e = [A, B], L = 0; for (const [s, t] of [[A, B], [B, C], [C, A]]) { const l = Math.hypot(t.x - s.x, t.z - s.z); if (l > L) { L = l; e = [s, t]; } } const top = Math.max(A.y, B.y, C.y), low = Math.min(A.y, B.y, C.y); if (top - low < 1.2) continue; const k = Math.max(1, Math.ceil(L / 0.5));
          for (let s = 0; s <= k; s++) { const x = e[0].x + (e[1].x - e[0].x) * s / k, z = e[0].z + (e[1].z - e[0].z) * s / k, q = Math.floor(z - z0) * w + Math.floor(x - x0); if (top > d[q]) d[q] = top; if (low < G[q] + 2.2 && top > G[q] + 1.5) wall[q] = 1; else if (low > G[q] + 2.2 && low < lo[q]) lo[q] = low; } continue; }
        const xa = Math.max(0, Math.floor(Math.min(A.x, B.x, C.x) - x0)), xb = Math.min(w - 1, Math.floor(Math.max(A.x, B.x, C.x) - x0)), za = Math.max(0, Math.floor(Math.min(A.z, B.z, C.z) - z0)), zb = Math.min(h - 1, Math.floor(Math.max(A.z, B.z, C.z) - z0));
        for (let j = za; j <= zb; j++) for (let q = xa; q <= xb; q++) { const x = x0 + q + 0.5, z = z0 + j + 0.5, s = ((x - A.x) * vz - vx * (z - A.z)) / D2, t = (ux * (z - A.z) - (x - A.x) * uz) / D2; if (s < -0.02 || t < -0.02 || s + t > 1.02) continue; const y = A.y + uy * s + vy * t, c = j * w + q; if (y > d[c]) d[c] = y; if (y > G[c] + 2.2 && y < lo[c]) lo[c] = y; } } });
    const S = [], out = new Uint8Array(w * h), go = (c) => { if (!out[c] && !wall[c] && lo[c] > G[c] + 2.2) { out[c] = 1; S.push(c); } }; for (let i = 0; i < w; i++) { go(i); go((h - 1) * w + i); } for (let j = 0; j < h; j++) { go(j * w); go(j * w + w - 1); }
    while (S.length) { const c = S.pop(), i = c % w; if (i) go(c - 1); if (i < w - 1) go(c + 1); if (c >= w) go(c - w); if (c < w * (h - 1)) go(c + w); } for (let c = 0; c < w * h; c++) if (!out[c]) lo[c] = -1e9;
    tops.push({ x0, z0, w, h, d, lo, name: o.name });
  }

  W.ready = (async () => {
    const [TJ, SJ, BI] = await Promise.all([json(D + 'terrain/terrain.json'), json(D + 'streets/streets.json'), json(D + 'tiles/index.json')]);
    const lv = TJ.levels.map(async (l) => { const u = await gunzip(await bin(`${D}terrain/${l.name}.bin`)), w = l.nx, n = w * l.nz, h = new Float32Array(n), q = new Int32Array(n); for (let i = 0; i < n; i++) { const d = ((u[i] | u[n + i] << 8) << 16) >> 16, a = i % w ? q[i - 1] : 0, b = i >= w ? q[i - w] : 0, c = i % w && i >= w ? q[i - w - 1] : 0; q[i] = ((d + a + b - c) << 16) >> 16; h[i] = q[i] * l.step; } step('terrain'); return { ...l, h }; });
    const map = async (n) => { const m = SJ[n], u = undelta(await gunzip(await bin(`${D}streets/${n}.bin`)), m.w, m.h); step('streets'); return { data: u, w: m.w, h: m.h, box: m.box }; };
    const [levels, core, mid, far, vis, roofh, blob] = await Promise.all([Promise.all(lv), map('class_core'), map('class_mid'), map('class_far'), map('skyvis'), map('roofh'), bin(D + 'tiles/buildings.bin')]); if (dead) return;
    terrain = createTerrain({ levels, classes: [core, mid, far], mats, engine, group, detail: { low: 0.9, medium: 1, cine: 3 }[quality] ?? 1.15, tol: quality === 'cine' ? 0.0003 : 0.0011 }); const T = levels.find((l) => l.name === 'core');
    call({ cmd: 'sky', vis: vis.data, roof: roofh.data, w: vis.w, h: vis.h, box: vis.box, terrain: { x0: T.x0, z0: T.z0, cell: T.cell, nx: T.nx, h: T.h } }).then((r) => { if (dead) return; const t = new THREE.DataTexture(r.data, vis.w, vis.h, THREE.RGBAFormat); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true; SKY.tSkyVis.value = t; SKY.uSkyBox.value.set(...vis.box); step('light'); });
    TILE = BI.tile; const open = (t, u) => { const L = parse(u, (t.i + 0.5) * TILE, (t.j + 0.5) * TILE); L.box = [1e9, 1e9, -1e9, -1e9]; for (const r of L) { L.box[0] = Math.min(L.box[0], r.box[0]); L.box[1] = Math.min(L.box[1], r.box[1]); L.box[2] = Math.max(L.box[2], r.box[2]); L.box[3] = Math.max(L.box[3], r.box[3]); } if (recs.fold) mark(L); return L; }; for (const t of BI.tiles) { const u = (await gunzip(blob.slice(t.at, t.at + t.size))).buffer; if (recs.fold) recs.fold(t.i + ',' + t.j, () => open(t, u)); else recs.set(t.i + ',' + t.j, open(t, u)); } step('houses');
    if (landmarks) try { const { build } = await import(`./${city}/index.js`); marks = await build({ heightAt: W.heightAt, materials: mats, quality, base, camera: engine.camera, engine, waterLevel: W.waterAt, birds: true }); group.add(marks.group); engine.addShadowCaster(marks.group); for (const r of marks.replaces || []) if (Array.isArray(r)) dropPolys.push(r); else dropIds.add(unhex(r)); dropPolys.push(...(marks.clear || [])); } catch (e) { console.warn('landmarks', e); } step('landmarks');
    if (recs.fold) recs.clear(); else { const F = []; for (const L of recs.values()) { mark(L); for (const r of L) { const d = Math.hypot(r.cx + 60, r.cz - 120); if (r.gone || d > 1100) continue; for (const p of flues(r)) F.push([rnd(r.seed, 172) + d / 2200, p]); } } marks?.setFlues?.(F.sort((a, b) => a[0] - b[0]).slice(0, 260).map((f) => f[1])); }      // fires burn in some of the houses, and their smoke leaves by a chimney
    await call({ cmd: 'records', blob, index: BI, small: LITE }); await call({ cmd: 'drop', ids: [...dropIds], polys: dropPolys });
    const nearWater = (b) => { for (let x = b[0] - 260; x <= b[3] + 260; x += 60) for (let z = b[2] - 260; z <= b[5] + 260; z += 60) if (terrain.classAt(x, z) === 12) return true; return false; };        // only these can show in the river
    buildings = createBuildings({ index: BI, call, mats, engine, group, quality, nearWater }); close = createClose({ buildings, mats, engine, group, quality }); if (hero) W.setCine({ hero });
    await water(); try { await hills(); } catch (e) { console.warn('fields', e); } narrowSky(); step('river');
    if (wantTrees) try { const { createPlants } = await import('./plants.js'); plants = await createPlants({ engine, mats, base, quality }); await plants.ready; group.add(plants.group); W.treeCount = await scatterTrees({ plants, base, city, call, quality, bin, clear: marks?.clearTrees, extra: marks?.trees }); } catch (e) { console.warn('trees', e); }
    const wire = (n, f) => { try { f(); } catch (e) { console.warn(n, e); } };
    try { const m = await json(D + 'streets/dir.json'), b = await gunzip(await bin(D + 'streets/dir.bin')); const q = await json(D + 'streets/wall.json'), v = await gunzip(await bin(D + 'streets/wall.bin')); wire('paving', () => mats.setStreetDirection?.(b, m.w, m.h, m.box, { data: v, w: q.w, h: q.h })); } catch (e) { console.warn("paving", e); }
    engine.groundAt = W.heightAt; // shadows near the eye follow the crowd in low flight
    wire('classes', () => mats.setGroundClasses?.(mid.data, mid.w, mid.h, mid.box)); wire('land', () => mats.setLand?.({ heightAt: W.heightAt })); wire('meadow', () => plants?.meadow?.({ groundAt: fields?.groundAt ?? W.heightAt, classAt: terrain.classAt })); if (city === 'florence') wire('quarry', () => mats.buildQuarry && group.add(mats.buildQuarry({ heightAt: W.heightAt }))); step('trees');
    if (marks) { await marks.ready; for (const it of marks.items || []) { const o = it.ready?.far || it.ready?.near; if (o) raster(o); } }
    if (LITE) { const L = new Set(), take = (o) => o.traverse((m) => { const g = m.geometry; if (!m.isMesh || !g || m.isInstancedMesh || g.isInstancedBufferGeometry || Object.keys(g.morphAttributes).length || Object.values(g.attributes).some((a) => a.isInterleavedBufferAttribute)) return; g.boundingSphere ?? g.computeBoundingSphere(); g.boundingBox ?? g.computeBoundingBox(); L.add(g); }); for (const it of marks?.items || []) for (const o of [it.ready?.far, it.ready?.near]) if (o) take(o); for (const o of group.children) if (/^shore-/.test(o.name)) take(o); for (const g of L) lean(g); handOver(engine.renderer, [...L]); }      // phones: what the chip has is not kept twice
    const s = place.spawn; W.spawn = { x: s.x, y: W.heightAt(s.x, s.z) + s.up, z: s.z, heading: s.heading, speed: s.speed }; W.windField = createWind({ heightAt: W.heightAt, city, sun: sky?.sunDir });       // bare ground, not roofs
    { const [bx, bz] = W.windField.breeze(12); mats.setWind?.(bx, bz, 0.3); plants?.setWind?.(bx, bz, 0.25); marks?.setWind?.(...W.windField.breeze(25)); marks?.setAir?.({ windField: W.windField, surfaceAt: W.surfaceAt }); }      // one air: everything below leans with the wind the machine flies in
    try { birds = createBirds({ engine, quality, windField: W.windField, surfaceAt: W.surfaceAt, heightAt: W.heightAt, base }); await birds.ready; if (cine) birds.setCine(cine); group.add(birds.group); } catch (e) { console.warn('birds', e); birds = null; }
    if (city === 'florence') try { const { createFlames } = await import('./flames.js'); flames = createFlames({ engine, rows: await json(D + 'streets/lamps.json'), mats }); group.add(flames.group); } catch (e) { console.warn('flames', e); }      // shrine lamps, torches, fire baskets: dusk to dawn
    if (Q_HIDE) (W.horizon = createHorizon({ records: recs, heightAt: W.heightAt })).prepare();
    await mats.ready; engine.standIns = () => 'trim_serena room cloth_dyed cloth_oiled rope cloth_canvas majolica cured cloth_banner glass_dark glass_window wood_grey grass marble_white marble_pink marble_green tile_flat_field stone_serena roof_coppo wall_plaster_white'.split(' ').map((n) => mats.get(n)).concat(mats.make ? oneMaterial(mats, true) : []).filter(Boolean);      // surfaces that first appear in flight: their shaders are built behind the loading screen
    W.bytes = bytes; step('ready');
  })();

  // tiles, joinery and stone near the eye get the same narrow sky as the walls they belong to
  function narrowSky() { const LIT = /outColor=litSurface\(\s*(\w+)\s*,\s*cameraPosition\s*\);/, names = ['wood_dark', 'stone_serena', 'stone_pietraforte', 'stone_rubble', 'iron', 'cloth_dyed', 'earth', 'glass_dark', 'wall_plaster_white']; for (const m of [mats.tiles, ...names.filter((n) => mats.names.includes(n)).map((n) => mats.get(n))]) { if (!m?.fragmentShader || m.userData.cityVis || !LIT.test(m.fragmentShader)) continue; m.userData.cityVis = true; m.fragmentShader = m.fragmentShader.replace('#include <nib_pars>', '#include <nib_pars>\n' + VIS_GLSL).replace(LIT, (a, s) => `${s}.open=cityVis(${s}.P,${s}.Ng); ${a}`); Object.assign(m.uniforms, SKY); m.needsUpdate = true; } }
  async function water() {
    const read = async (n, k) => { const u = await gunzip(await bin(`${D}terrain/${n}.bin`)), v = new DataView(u.buffer), nv = v.getUint32(0, true), nf = v.getUint32(4, true); return { nv, nf, a: Array.from({ length: k }, (_, i) => new Float32Array(u.buffer, 8 + i * nv * 4, nv)), f: new Uint32Array(u.buffer, 8 + k * nv * 4, nf * 3) }; };
    const geo = (A) => { const p = new Float32Array(A.nv * 3); for (let i = 0; i < A.nv; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = A.a[k][i]; return new THREE.BufferAttribute(p, 3); };
    const A = await read('water', 7), g = new THREE.BufferGeometry(); g.setAttribute('position', geo(A)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from({ length: A.nv * 3 }, (_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setIndex(new THREE.BufferAttribute(A.f, 1));
    const river = new THREE.Mesh(g, mats.water); river.name = 'river'; if (mats.river) { mats.river.track(river); mats.river.setWeirs(place.sills); const w = 1024, h = 640, box = [-1900, -500, 3072, 1920], d = new Uint8Array(w * h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = box[0] + (i + 0.5) * 3, z = box[1] + (j + 0.5) * 3; d[j * w + i] = Math.max(0, Math.min(255, (W.waterAt(x, z) - W.heightAt(x, z)) * 25.5)); } mats.river.setDepth(d, w, h, box); } group.add(river); W.river = river;
    // walls, feet, stones, reeds of the shore: tools/geo/banks.py
    const Q = JSON.parse(new TextDecoder().decode(await bin(`${D}terrain/quay.json`))), b = (await gunzip(await bin(`${D}terrain/quay.bin`))).buffer, pad = (n) => (n + 3) & ~3;
    for (const m of Q) { const n = m.nv, a = m.at, g = new THREE.BufferGeometry(), at = [a, a + n * 12, a + n * 20, a + n * 20 + pad(n * 3), a + n * 24 + pad(n * 3)], N = new Int8Array(n * 4), s = new Int8Array(b, at[2], n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) N[i * 4 + k] = s[i * 3 + k]; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b, at[0], n * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(b, at[1], n * 2), 2)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(b, at[3], n * 4), 4, true)); const I = new Uint32Array(b, at[4], m.nt * 3); g.setIndex(new THREE.BufferAttribute(n < 65536 ? Uint16Array.from(I) : I, 1)); const o = new THREE.Mesh(g, mats.get(m.mat)); o.position.set(...m.o); o.name = 'shore-' + m.mat; engine.addShadowCaster(o); group.add(o); }
  }

  const eye = (c) => (c.getWorldPosition ? c.getWorldPosition(P) : P.copy(c));
  async function hills() { if (quality === 'low') return; const { parseLines, createFields } = await import('./fields.js'); fields = createFields({ lines: parseLines((await gunzip(await bin(`${D}terrain/lines.bin`))).buffer), heightAt: W.heightAt, mats, engine, quality }); if (fields) group.add(fields.group); }
  // low between the houses: far trees, ground and streets that the roofs all round hide are not drawn. What throws a shadow stays
  function behind() { const H = W.horizon; if (!H) return; H.look(P); if (!H.on) return; terrain.hide(H); buildings.hide(H); if (plants) for (const m of plants.group.children) if (m.visible && m.name === 'trees-far' && !m.castShadow && m.geometry.boundingBox) { const { min: a, max: b } = m.geometry.boundingBox; if (H.hides(a.x, a.z, b.x, b.z, b.y)) m.visible = false; } }
  W.update = (camera, dt = 0, craft = null) => { if (!buildings) return; const c = camera || engine.camera; eye(c); const now = quality === 'cine' || !!hero; terrain.update(P); buildings.update(P, dt, now); close.update(P, now, c); buildings.chain?.update(c); fields?.update(P, now, c); plants?.update(c, dt); if (Q_HIDE) behind(); if (craft) { marks?.setCraft?.(craft.pos, craft.vel); birds?.setCraft(craft.pos, craft.vel); } marks?.update?.(dt, c); birds?.update(dt, c); flames?.update(); mats.update?.(dt, c); if (mats.river) mats.river.level = W.waterAt(P.x, P.z); };
  W.crowd = () => marks?.crowd?.() ?? [];      // who stands or walks where: { x, z, drawn }
  W.setTime = (t) => { birds?.setTime(t); mats.setTime?.(t); plants?.setTime?.(t); marks?.setTime?.(t); };
  W.setCine = (o) => { cine = o; birds?.setCine(o ?? null); hero = o?.hero?.length ? o.hero : null; buildings?.setHero(hero); close?.setHero(hero); marks?.setCine?.(o); plants?.setCine?.(o); };
  // everything that belongs in view is there
  W.settled = async () => { await W.ready; for (let i = 0; i < 4000; i++) { eye(engine.camera); terrain.update(P); buildings.update(P, 0, true); close.update(P, true, engine.camera); fields?.update(P, true, engine.camera); if (buildings.settled() && close.settled && SKY.tSkyVis.value) break; await new Promise((r) => setTimeout(r, 15)); } W.update(engine.camera, 0); await marks?.settled?.(); await plants?.settled?.(); buildings.update(P, 0, true); };
  // birds alone, without a picture: the recorder flies them from the start of a shot, so that any part of it shows the same flight
  W.flyBirds = (dt, craft, camera, clock) => { if (!birds) return; if (clock !== undefined) birds.setTime(clock); birds.setCraft(craft.pos, craft.vel); birds.update(dt, camera); };
  W.stats = () => { const s = { near: 0, mid: 0, far: 0, tris: 0, close: close?.live.size, bytes }; buildings?.units.forEach((m, k) => { for (const u of m.values()) if (u.vis && u.meshes) { s[['near', 'mid', 'far'][k]]++; s.tris += u.tris; } }); return s; };
  W.nameAt = (x, z) => { for (const L of recs.values()) if (x > L.box[0] && x < L.box[2] && z > L.box[1] && z < L.box[3]) for (const r of L) if (!r.gone) for (const C of r.cells) if (inCell(C, x, z)) return { kind: KINDS[r.kind], H: r.H, y: r.y, floors: r.F, src: r.src, pal: r.pal }; return CLASSES[terrain.classAt(x, z)]; };
  Object.defineProperties(W, { terrain: { get: () => terrain }, buildings: { get: () => buildings }, plants: { get: () => plants }, landmarks: { get: () => marks }, records: { get: () => recs }, close: { get: () => close }, fields: { get: () => fields }, birds: { get: () => birds }, calls: { get: () => birds?.calls }, tops: { get: () => tops } });
  W.dispose = () => { dead = true; worker.terminate(); buildings?.dispose(); close?.dispose(); fields?.dispose(); terrain?.dispose(); plants?.dispose?.(); marks?.dispose?.(); birds?.dispose(); mats.dispose?.(); SKY.tSkyVis.value?.dispose(); SKY.tSkyVis.value = null; SKY.uSkyBox.value.set(0, 0, 0, 0); group.removeFromParent(); };
  return W;
}
