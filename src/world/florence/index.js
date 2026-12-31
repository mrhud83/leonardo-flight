// Florence landmarks, April 1505. build(ctx) -> { group, replaces, colliders, update, setCine, settled }
// ctx: { heightAt(x,z), materials (createCityMaterials result) | null, quality:'low|medium|high|ultra|cine', base = './', camera?, waterLevel? }
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/meshopt_decoder.module.js';
import { fallbackMaterials } from './fallback.js';
import { readSet, unpack, geometry, oneMaterial } from './one.js';

// Levels: cine (films), near (all relief, named surfaces, some twelve draws), mid and far (one draw each, tools/florence/lod.mjs). A level is good enough while
// its measured error stays under SLIP pixels of a picture LINES high. FULL: how many places may be drawn in full at once.
const LINES = { low: 720, medium: 900, high: 1080, ultra: 1440, cine: 2160 }, SLIP = { low: 2.2, medium: 1.6, high: 1.25, ultra: 1, cine: 0.6 }, FULL = { low: 1, medium: 1, high: 2, ultra: 4, cine: 1e9 };
export async function loadManifest(base = './') { return (await fetch(base + 'data/florence/landmarks/index.json')).json(); }

export async function build(ctx) {
  const base = ctx.base ?? './', q = ctx.quality ?? 'high', man = ctx.manifest ?? await loadManifest(base);
  const group = new THREE.Group(); group.name = 'florence-landmarks';
  const mats = ctx.materials ?? fallbackMaterials(base, q);
  if (q !== 'cine') MeshoptDecoder.useWorkers?.(1); const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const H = ctx.heightAt, items = [], replaces = [], clear = [], colliders = [];
  let hero = null, jobs = 0, waiting = [];
  const done = () => { if (--jobs === 0) { waiting.forEach(f => f()); waiting = []; } };
  // ground under a landmark: the median of a few samples, so that one bad terrain texel cannot lift a building
  const ground = (e) => {
    if (e.water || e.abs || !H) return e.origin[1];
    const [x, , z] = e.origin, r = e.radius * 0.5, pts = e.samples?.length ? e.samples.map(s => [s[0], -s[1]]) : [[x, z], [x + r, z], [x - r, z], [x, z + r], [x, z - r]];
    const v = pts.map(p => H(p[0], p[1])).filter(Number.isFinite).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : e.origin[1];
  };
  async function load(it, lod) {
    if (it.lods[lod] || !it.e.files[lod]) return it.lods[lod];
    jobs++;
    it.lods[lod] = (async () => {
      try {
        const g = await loader.loadAsync(base + 'data/florence/landmarks/' + it.e.files[lod]);
        g.scene.traverse(o => {
          if (!o.isMesh) return;
          const name = o.material.name; o.name = ''; o.material = mats.get(name); o.castShadow = o.receiveShadow = true; o.userData.material = name;
          o.matrixAutoUpdate = false; o.updateMatrix();
        });
        g.scene.position.set(it.e.origin[0], it.y, it.e.origin[2]); g.scene.updateMatrixWorld(true); g.scene.visible = false; g.scene.name = it.name + ':' + lod; group.add(g.scene);
        it.ready[lod] = g.scene; return g.scene;
      } catch (err) { console.warn('landmark', it.name, lod, err); } finally { done(); }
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
  const place = (it, p, lod, m) => { const o = new THREE.Mesh(geometry(unpack(p)), m); o.name = it.name + (lod === 'far' ? ':far' : ':near'); o.position.set(it.e.origin[0], it.y, it.e.origin[2]); o.updateMatrixWorld(true); o.matrixAutoUpdate = false; o.receiveShadow = true; o.castShadow = lod !== 'far'; o.visible = false; o.userData.lod = lod; o.userData.err = p.err; group.add(o); it.ready[lod] = o; return o; };
  const show = (it, lod) => {
    if (it.shown === lod) return; for (const k in it.ready) it.ready[k].visible = k === lod; it.shown = lod; if (!one) return;
    const o = it.ready[lod], full = lod === 'near' || lod === 'cine'; o.traverse(m => { if (m.isMesh) { m.castShadow = true; if (full) m.userData.shadowCascades = [0, 1]; } }); if (it.twin) { it.twin.visible = it.twin.castShadow = full; }
  };
  const inHero = (e) => hero && hero.some(h => Math.hypot(e.origin[0] - h[0], e.origin[2] - h[1]) < h[2] + e.radius);
  const box = new THREE.Box3(), away = (it, c) => { const b = it.e.box, o = it.e.origin; box.min.set(o[0] + b[0][0], it.y + b[0][1], o[2] + b[0][2]); box.max.set(o[0] + b[1][0], it.y + b[1][1], o[2] + b[1][2]); return box.distanceToPoint(c); };
  const first = one ? readSet(base + 'data/florence/landmarks/far.bin').then(S => { for (const it of items) if (S[it.name] && it.e.files.far) { const f = place(it, S[it.name], 'far', one); it.lods.far = Promise.resolve(f); const w = it.twin = new THREE.Mesh(f.geometry, one); w.name = it.name + ':shadow'; w.matrixAutoUpdate = false; w.matrix.copy(f.matrix); w.matrixWorldNeedsUpdate = true; w.layers.set(shadowLayer); w.visible = false; w.userData = { shadowCascades: [2, 3], noMirror: true }; group.add(w); } }) : Promise.all(items.map(it => load(it, 'far')));
  const middle = (it) => { if (!it.lods.mid) { jobs++; it.lods.mid = readSet(`${base}data/florence/landmarks/mid/${it.name}.bin`).then(S => place(it, S.mid, 'mid', one)).catch(e => console.warn('middle level', it.name, e)).finally(done); } return it.lods.mid; };
  function pick(cam, fov = 50) {
    const f = (LINES[q] ?? 1080) / 2 / Math.tan(fov * Math.PI / 360) / (SLIP[q] ?? 1.25), L = items.filter(it => it.e.files.near).map(it => ({ it, d: away(it, cam) })).sort((a, b) => a.d - b.d); let full = 0;
    for (const { it, d } of L) {
      const e = it.e, was = it.shown; let want;
      if (!one) want = d < e.near ? 'near' : 'far';
      else {
        // the measured error is the worst corner of the model, so live play may cap it
        const film = q === 'cine', errF = Math.min(film ? 9 : 0.5, it.ready.far?.userData.err ?? 0.5), errM = Math.min(film ? 9 : 0.085, it.ready.mid?.userData.err ?? 0.085), lead = 1.5; if (d < errF * f * lead) middle(it);
        want = d < errF * f * (was === 'far' ? 1 : 1.12) ? 'mid' : 'far'; if (d < errM * f * (was === 'near' ? 1.12 : 1) && full < (FULL[q] ?? 2)) { want = 'near'; full++; }
        if (q === 'cine' && inHero(e) && e.files.cine) want = 'cine';
        if (d < errM * f * lead && full <= (FULL[q] ?? 2) && want !== 'cine') load(it, 'near');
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
  let t = 0, fresh = true; const cam = new THREE.Vector3();
  return {
    group, replaces, clear, colliders, items, trees, clearTrees, ready: first,
    update(dt = 0, camera = ctx.camera) { t += dt; if (fresh) { fresh = false; for (const p of parts) p.dressed?.(); } if (camera) { camera.getWorldPosition(cam); pick(cam, camera.fov); } for (const p of parts) p.update?.(dt, camera, t); },
    setTime(v) { t = v; for (const p of parts) p.setTime?.(v); },
    setCine(o) { hero = o?.hero ?? null; },
    async settled() { await first; if (jobs) await new Promise(r => waiting.push(r)); await Promise.all(parts.map(p => p.settled?.())); },
    async force(lod) { await first; for (const it of items) { if (!it.e.files.near) continue; const l = lod === 'mid' || it.e.files[lod] ? lod : 'near'; await (l === 'mid' ? middle(it) : load(it, l)); show(it, l); } },
  };
}
