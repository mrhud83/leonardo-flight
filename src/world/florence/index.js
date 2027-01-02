// Florence landmarks, April 1505. build(ctx) -> { group, replaces, colliders, update, setCine, settled }
// ctx: { heightAt(x,z), materials (createCityMaterials result) | null, quality:'low|medium|high|ultra|cine', base = './', camera?, waterLevel? }
import { glassSurface } from './glass.js';
import { ownSurface } from './own.js';
import * as THREE from 'three';
import { lean, handOver } from '../lean.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/meshopt_decoder.module.js';
import { fallbackMaterials } from './fallback.js';
import { readSet, unpack, geometry, oneMaterial, loadPaint } from './one.js';
import { age, bend } from './age.js';
import { loadStones, layStones, stoneSurface } from './stones.js';

// Levels: cine (films), near (all relief, named surfaces, some twelve draws), mid and far (one draw each, tools/florence/lod.mjs). A level is good enough while
// its measured error stays under SLIP pixels of a picture LINES high. FULL: triangles that places drawn in full may use together (the nearest one always is). FETCH: metres from which the full model is loaded ahead.
const LINES = { low: 720, medium: 900, high: 1080, ultra: 1440, cine: 2160 }, SLIP = { low: 2.2, medium: 1.6, high: 1.25, ultra: 1, cine: 0.6 }, FULL = { low: 0, medium: 3.5e5, high: 1.5e6, ultra: 1.6e6, cine: 1e12 }, FETCH = { low: 90, medium: 180, high: 250, ultra: 320, cine: 400 };
export async function loadManifest(base = './') { return (await fetch(base + 'data/florence/landmarks/index.json')).json(); }

export async function build(ctx) {
  const base = ctx.base ?? './', q = ctx.quality ?? 'high', PHONE = q === 'low' && !!ctx.engine, man = ctx.manifest ?? await loadManifest(base);
  const group = new THREE.Group(); group.name = 'florence-landmarks';
  const mats = ctx.materials ?? fallbackMaterials(base, q);
  if (q !== 'cine') MeshoptDecoder.useWorkers?.(1); const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const H = ctx.heightAt, items = [], replaces = [], clear = [], colliders = [];
  let hero = null, jobs = 0, waiting = []; const seen = new THREE.Vector3(0, 100, 0);
  const done = () => { if (--jobs === 0) { waiting.forEach(f => f()); waiting = []; } };
  // ground under a landmark: the median of a few samples, so that one bad terrain texel cannot lift a building
  const ground = (e) => {
    if (e.water || e.abs || !H) return e.origin[1];
    const [x, , z] = e.origin, r = e.radius * 0.5, pts = e.samples?.length ? e.samples.map(s => [s[0], -s[1]]) : [[x, z], [x + r, z], [x - r, z], [x, z + r], [x, z - r]];
    const v = pts.map(p => H(p[0], p[1])).filter(Number.isFinite).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : e.origin[1];
  };
  // films: every tile of a landmark's roof on its own when the lens comes within TILED metres; the plain eaves and ridges of the model then go
  const TILED = 120;
  async function tiles(it, scene, eye, warp, sag) {
    const all = await (await fetch(`${base}data/florence/landmarks/cine/${it.name}.roofs.json`)).json(), P = new THREE.Vector3(), c = new THREE.Vector3(), t = new THREE.Triangle(), o = it.e.origin;
    const near = all.filter(p => { let d = 1e9; for (let i = 1; i < p.pts.length - 1; i++) { t.a.fromArray(p.pts[0]); t.b.fromArray(p.pts[i]); t.c.fromArray(p.pts[i + 1]); d = Math.min(d, t.closestPointToPoint(eye, c).distanceTo(eye)); } return d < TILED; }); if (!near.length) return;
    const g = mats.buildRoofTiles(near.map((p, i) => ({ pts: p.pts.map(q => new THREE.Vector3(q[0] + o[0], q[1] + it.y, q[2] + o[2])), uv: p.uv, seed: (i * 7919 + 13) & 65535, kind: 0, age: .45 + .5 * ((i * 37 % 11) / 11), hip: p.hip })));
    const b = { warp, sag, seed: o[0] % 7 }, v = new Float32Array(3); g.traverse(m => { if (!m.isInstancedMesh) return; m.frustumCulled = false; const a = m.instanceMatrix.array; for (let i = 0; i < a.length; i += 16) { v[0] = a[i + 12] - o[0]; v[1] = a[i + 13] - it.y; v[2] = a[i + 14] - o[2]; bend(v, 0, b, it.e.abs || it.e.water ? it.e.box[0][1] : 0); a[i + 12] = v[0] + o[0]; a[i + 13] = v[1] + it.y; a[i + 14] = v[2] + o[2]; } });
    g.position.set(-o[0], -it.y, -o[2]); scene.add(g); if (near.length > all.length * .5) for (const m of [...scene.children]) if (m.name === 'edge') m.removeFromParent();
  }
  async function load(it, lod) {
    if (it.lods[lod] || !it.e.files[lod]) return it.lods[lod];
    jobs++;
    it.lods[lod] = (async () => {
      try {
        const g = await loader.loadAsync(base + 'data/florence/landmarks/' + it.e.files[lod]);
        g.scene.traverse(o => {
          if (!o.isMesh) return;
          const [name, part] = o.material.name.split('__'); o.name = part ?? ''; if (part === 'fig') { o.userData.fig = true; const n = o.geometry.attributes.position.count, a = new Float32Array(n * 4); for (let i = 0; i < n; i++) { a[i * 4] = 9; a[i * 4 + 1] = 9; a[i * 4 + 2] = 0.37; } o.geometry.setAttribute('aStone', new THREE.BufferAttribute(a, 4)); } o.material = part === 'fig' && mats.make ? stoneSurface(mats, name) : name === 'glass_dark' && lod === 'cine' && mats.make ? glassSurface(mats) : ownSurface(mats, name) ?? mats.get(name) /* a figure is cut from one block: no joints */; o.castShadow = o.receiveShadow = true; o.userData.material = name;
          o.matrixAutoUpdate = false; o.updateMatrix();
        });
        // films: worn edges, leaning walls, sagging roofs (age.js). WARP, SAG in metres for this place, from the registry
        if (q === 'cine' && ctx.age !== false) { g.scene.updateMatrixWorld(true); const eye = seen.clone().sub(new THREE.Vector3(it.e.origin[0], it.y, it.e.origin[2])), [warp, sag] = it.e.age ?? [0.05, 0.10]; const L = [], keep = []; g.scene.traverse(o => { if (o.isMesh) L.push(o); }); for (const o of L) { if (o.userData.fig) continue; const old = o.geometry, was = old.index.count / 3; o.geometry = age(old, o.matrixWorld, { eye, kind: o.userData.material, warp, sag, base: it.e.abs || it.e.water ? it.e.box[0][1] : 0, seed: it.e.origin[0] % 7 }); if (ctx.log) console.warn('aged', it.name, o.userData.material, was | 0, o.geometry.index.count / 3 | 0); old.dispose(); o.removeFromParent(); g.scene.add(o); o.matrix.identity(); await new Promise(r => setTimeout(r)); } g.scene.traverse(c => { if (c.userData.fig) keep.push(c); }); for (const c of keep) { const W = c.matrixWorld.clone(); g.scene.add(c); c.matrix.copy(W); } g.scene.children.filter(c => !c.isMesh && !c.userData.tiles).forEach(c => c.removeFromParent());
          if (lod === 'cine' && it.e.planes && mats.buildRoofTiles) await tiles(it, g.scene, eye, warp, sag);
          if (lod === 'cine' && it.e.stones) for (const p of layStones(await loadStones(base + 'data/florence/landmarks/cine/' + it.name + '.stones'), { eye, warp, sag, base: it.e.abs || it.e.water ? it.e.box[0][1] : 0, seed: it.e.origin[0] % 7 })) { if (ctx.log) console.warn('stones', it.name, p.name, p.geometry.index.count / 3 | 0); const o = new THREE.Mesh(p.geometry, mats.make ? stoneSurface(mats, p.name) : mats.get(p.name)); o.castShadow = o.receiveShadow = true; o.userData.material = p.name; o.matrixAutoUpdate = false; g.scene.add(o); } }
        g.scene.position.set(it.e.origin[0], it.y, it.e.origin[2]); g.scene.updateMatrixWorld(true); g.scene.visible = false; g.scene.name = it.name + ':' + lod; group.add(g.scene);
        it.ready[lod] = g.scene; return g.scene;
      } catch (err) { if (lod === 'cine') { delete it.e.files.cine; delete it.lods.cine; } /* a copy without the film models: the near one stands in */ else console.warn('landmark', it.name, lod, err); } finally { done(); }
    })();
    return it.lods[lod];
  }
  for (const [name, e] of Object.entries(man)) {
    const it = { name, e, y: ground(e), lods: {}, ready: {}, shown: null }; items.push(it); replaces.push(...e.replaces); clear.push(...(e.clear ?? []));
    colliders.push({ name, min: [e.origin[0] + e.box[0][0], it.y + e.box[0][1], e.origin[2] + e.box[0][2]], max: [e.origin[0] + e.box[1][0], it.y + e.box[1][1], e.origin[2] + e.box[1][2]] });
  }
  // The far mesh always exists. While a finer level is shown it stays in the group unseen: the river mirrors it in place of the finer one (water.js looks for
  // 'x:near' beside 'x:far', so the middle level carries the name ':near' too), and a twin of it on the shadow layer throws the wide shadows.
  const shadowLayer = ctx.engine?.SHADOW_LAYER ?? 1, one = mats.make ? oneMaterial(mats) : null;
  const place = (it, p, lod, m) => { const o = new THREE.Mesh(geometry(unpack(p)), m); o.name = it.name + (lod === 'far' ? ':far' : ':near'); o.position.set(it.e.origin[0], it.y, it.e.origin[2]); o.updateMatrixWorld(true); o.matrixAutoUpdate = false; o.receiveShadow = true; o.castShadow = lod !== 'far'; o.visible = false; o.userData.lod = lod; o.userData.err = p.err; if (PHONE && lod === 'mid') { o.geometry.computeBoundingSphere(); o.geometry.computeBoundingBox(); lean(o.geometry); handOver(ctx.engine.renderer, [o.geometry]); } group.add(o); it.ready[lod] = o; return o; };
  const show = (it, lod) => {
    if (it.shown === lod) return; if (it.shown) { const b = it.e.box, o = it.e.origin; ctx.engine?.soften?.(o[0] + (b[0][0] + b[1][0]) / 2, it.y + (b[0][1] + b[1][1]) / 2, o[2] + (b[0][2] + b[1][2]) / 2, Math.hypot(b[1][0] - b[0][0], b[1][1] - b[0][1], b[1][2] - b[0][2]) / 2 + 1); } for (const k in it.ready) it.ready[k].visible = k === lod; it.shown = lod; if (!one) return;
    const o = it.ready[lod], full = lod === 'near' || lod === 'cine'; o.traverse(m => { if (m.isMesh) { m.castShadow = true; if (full) m.userData.shadowCascades = [0, 1]; } }); if (it.twin) { it.twin.visible = it.twin.castShadow = full; }
  };
  const inHero = (e) => hero && hero.some(h => Math.hypot(e.origin[0] - h[0], e.origin[2] - h[1]) < h[2] + e.radius);
  const box = new THREE.Box3(), away = (it, c) => { const b = it.e.box, o = it.e.origin; box.min.set(o[0] + b[0][0], it.y + b[0][1], o[2] + b[0][2]); box.max.set(o[0] + b[1][0], it.y + b[1][1], o[2] + b[1][2]); return box.distanceToPoint(c); };
  if (one) { jobs++; loadPaint(base, q === 'low').finally(done); }
  const first = one ? readSet(base + 'data/florence/landmarks/far.bin').then(S => { for (const it of S ? items : []) if (S[it.name] && it.e.files.far) { const f = place(it, S[it.name], 'far', one); it.lods.far = Promise.resolve(f); const w = it.twin = new THREE.Mesh(f.geometry, one); w.name = it.name + ':shadow'; w.matrixAutoUpdate = false; w.matrix.copy(f.matrix); w.matrixWorldNeedsUpdate = true; w.layers.set(shadowLayer); w.visible = false; w.userData = { shadowCascades: [2, 3], noMirror: true }; group.add(w); } }) : Promise.all(items.map(it => load(it, 'far')));
  const middle = (it) => { if (!it.lods.mid) { jobs++; it.lods.mid = readSet(`${base}data/florence/landmarks/mid/${it.name}.bin`).then(S => S?.mid ? place(it, S.mid, 'mid', one) : null).catch(e => console.warn('middle level', it.name, e)).finally(done); } return it.lods.mid; };
  function pick(cam, fov = 50) {
    const f = (LINES[q] ?? 1080) / 2 / Math.tan(fov * Math.PI / 360) / (SLIP[q] ?? 1.25), L = items.filter(it => it.e.files.near).map(it => ({ it, d: away(it, cam) })).sort((a, b) => a.d - b.d); let full = 0, first_ = true, ahead = 0;
    for (const { it, d } of L) {
      const e = it.e, was = it.shown; let want;
      if (PHONE && one) {      // phones: the middle model is the finest, and it goes again once one has flown on. The full Duomo alone unpacks to 140 MB
        const r = Math.min(0.5, it.ready.far?.userData.err ?? 0.5) * f; if (d < r * 1.3) middle(it); else if (d > r * 1.9 + 30 && it.ready.mid) { const o = it.ready.mid; show(it, 'far'); o.removeFromParent(); o.geometry.dispose(); delete it.ready.mid; delete it.lods.mid; }
        want = d < r * (was === 'far' ? 1 : 1.12) && it.ready.mid ? 'mid' : 'far'; if (it.ready[want]) show(it, want); continue;
      }
      if (!one) want = d < e.near ? 'near' : 'far';
      else {
        // the measured error is the worst corner of the model, so live play may cap it
        const film = q === 'cine', errF = Math.min(film ? 9 : 0.5, it.ready.far?.userData.err ?? 0.5), errM = Math.min(film ? 9 : 0.085, it.ready.mid?.userData.err ?? 0.085), lead = 1.5; if (d < errF * f * lead) middle(it);
        want = d < errF * f * (was === 'far' ? 1 : 1.12) ? 'mid' : 'far'; if (d < errM * f * (was === 'near' ? 1.12 : 1) && (first_ || (d < 45 && q !== 'low') || full + (e.tris?.near ?? 1e5) < (FULL[q] ?? 7e5))) { want = 'near'; full += e.tris?.near ?? 1e5; first_ = false; }
        if (q === 'cine' && e.files.cine && (inHero(e) || want === 'near')) want = 'cine';
        if (d < Math.max(FETCH[q] ?? 250, errM * f * lead) && ahead++ < 9 && want !== 'cine') load(it, 'near');      // on its way long before it is wanted: at street height a palace comes round the corner at 15 m
      }
      if (want === 'near' || want === 'cine' || !one) load(it, want);
      if (it.ready[want]) show(it, want); else if (!it.ready[was]) { const any = ['mid', 'far', 'near'].find(k => it.ready[k]); if (any) show(it, any); }
    }
  }
  const parts = [];
  if (ctx.life !== false && mats.make) { const { createLife } = await import('./life.js').catch(() => ({})); if (createLife) { const life = await createLife({ ...ctx, base, mats, loader, manifest: man }); group.add(life.group); parts.push(life); } }
  if (ctx.walls !== false && mats.make) { const { createWalls } = await import('./walls.js').catch(() => ({})); if (createWalls) { const w = await createWalls({ ...ctx, base, mats, loader }); group.add(w.group); replaces.push(...w.replaces); colliders.push(...w.colliders.map(c => ({ ...c, name: 'city wall' }))); parts.push(w); } }
  // trees that belong to the terrace at Costa San Giorgio: rows for plants.add (x, y, z, scale, turn, species)
  const tj = await fetch(`${base}data/florence/landmarks/terrace_trees.json`).then(r => r.ok ? r.json() : null).catch(() => null), trees = new Float32Array((tj?.trees ?? []).flat()), clearTrees = tj?.clear ?? [];   // clearTrees: polygons [x, z] where scattered trees must not stand
  let t = 0, fresh = true, stale = false; const cam = new THREE.Vector3();
  return {
    group, replaces, clear, colliders, items, trees, clearTrees, ready: first,
    update(dt = 0, camera = ctx.camera) { t += dt; if (stale && camera) { stale = false; if (camera.getWorldPosition(cam).distanceTo(seen) > 12) for (const it of items) for (const l of ['cine', 'near']) { const o = it.ready[l]; if (q !== 'cine' || !it.lods[l] || (o && !o.isGroup)) continue; if (o) { o.traverse(m => { if (m.isMesh && !m.isInstancedMesh) m.geometry.dispose(); m.userData.dispose?.(); }); o.removeFromParent(); } delete it.ready[l]; delete it.lods[l]; if (it.shown === l) it.shown = null; } } if (fresh) { fresh = false; for (const p of parts) p.dressed?.(); } if (camera) { camera.getWorldPosition(cam); seen.copy(cam); pick(cam, camera.fov); } for (const p of parts) p.update?.(dt, camera, t); },
    setTime(v) { t = v; for (const p of parts) p.setTime?.(v); },
    // the air, the flying machine and the wind: world.js tells them, life.js uses them
    setAir(a) { for (const p of parts) p.setAir?.(a); }, setCraft(p, v) { for (const q of parts) q.setCraft?.(p, v); }, setWind(x, z) { for (const p of parts) p.setWind?.(x, z); }, setFlues(l) { for (const p of parts) p.setFlues?.(l); }, crowd() { for (const p of parts) { const f = p.crowd?.(); if (f) return f; } return []; },
    setCine(o) { hero = o?.hero ?? null; stale = true; }     /* a new shot: the worn models are cut again for the new place of the lens */,
    async settled() { await first; if (jobs) await new Promise(r => waiting.push(r)); await Promise.all(parts.map(p => p.settled?.())); },
    async force(lod) { await first; for (const it of items) { if (!it.e.files.near) continue; const l = lod === 'mid' || it.e.files[lod] ? lod : 'near'; await (l === 'mid' ? middle(it) : load(it, l)); show(it, l); } },
  };
}
