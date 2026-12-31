// Bench for dev-surface.html. __view({ at:[x,y,z], from:[x,y,z] , time, focal }) sets a shot; __set(name) picks the test scene.
import * as THREE from 'three';
import { createEngine } from '../../render/engine.js';
import { createCityMaterials } from '../materials.js';
import { createPlants } from '../plants.js';
import { town } from './devtown.js';
const q = new URLSearchParams(location.search), canvas = document.getElementById('c');
window.__ready = (async () => {
  const engine = createEngine({ canvas, quality: q.get('q') || 'high', still: q.has('shoot') }), { scene, camera } = engine;
  const mats = createCityMaterials({ engine, city: 'florence' }), sets = {}; window.THREE = THREE; window.mats = mats; window.engine = engine;
  const t = town({ n: +(q.get('n') || 12) }); const roofs = t.roofs.build(mats.roof), walls = t.walls.build(mats.wall || new THREE.MeshStandardMaterial({ color: 0xb8aa90 }));
  if (!mats.wall) engine.patchMaterial(walls.material);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000, 60, 60).rotateX(-Math.PI / 2), mats.ground || new THREE.MeshStandardMaterial({ color: 0x8a7a60 })); if (!mats.ground) engine.patchMaterial(ground.material);
  { const n = 256, d = new Uint8Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = i - n / 2, z = j - n / 2, r = Math.hypot(x, z); d[j * n + i] = r < 26 ? (Math.abs(x) < 5 && Math.abs(z) < 5 ? 4 : 2) : [0, 6, 7, 8, 9, 14, 15, 1, 13, 7, 0, 12][(Math.floor((i + 40 * Math.sin(j * 0.03)) / 18) * 7 + Math.floor(j / 13) * 5) % 12]; } if (mats.setGroundClasses) mats.setGroundClasses(d, n, n, [-512, -512, 1024, 1024]); }
  // a stretch of river north of the town: 110 m wide, houses on its south bank
  if (q.has('river')) { const w = new THREE.Mesh(new THREE.PlaneGeometry(1200, 110, 40, 4).rotateX(-Math.PI / 2), mats.water); w.position.set(0, 0.4, -(+(q.get('n') || 12)) * 7.6 - 62); mats.river.track(w); mats.river.setWeirs([[-160, w.position.z - 55, -120, w.position.z + 55]]); scene.add(w); window.river = w; }
  // samples of every named material: balls on a rack, 2 m across
  { const G = sets.balls = new THREE.Group(), g = new THREE.SphereGeometry(1, 48, 32), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 6.28, uv.getY(i) * 3.14); const box = new THREE.BoxGeometry(2, 2, 2); { const u = box.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 2, u.getY(i) * 2); }
    const names = q.get('mats') ? q.get('mats').split(',') : mats.names; names.forEach((n, i) => { const m = new THREE.Mesh(i % 1 ? g : box, mats.get(n)), b = new THREE.Mesh(g, mats.get(n)); const x = (i % 9) * 2.6 - 10.4, y = 1.3 + Math.floor(i / 9) * 2.6; m.position.set(x, y, 0); b.position.set(x, y, 0); b.scale.setScalar(0); m.rotation.set(0.15, 0.6, 0); G.add(m); engine.addShadowCaster(m); }); G.position.y = 500; scene.add(G); }
  sets.town = new THREE.Group(); sets.town.add(roofs, walls, ground); for (const m of [roofs, walls]) engine.addShadowCaster(m); scene.add(sets.town); window.town = t;
  // sixteen ground classes as 40 m squares
  window.__classes = (cell = 10) => { const n = 4 * cell, d = new Uint8Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) d[j * n + i] = Math.floor(j / cell) * 4 + Math.floor(i / cell); mats.setGroundClasses(d, n, n, [-2 * cell * 4, 1000 - 2 * cell * 4, 16 * cell, 16 * cell]); };
  // real tiles on every plane whose centre lies within r of (x, z)
  let near = null; window.__near = (x, z, r) => { if (near) { sets.town.remove(near); near.userData.dispose(); } const L = t.planes.filter((p) => { const c = new THREE.Vector3(); p.pts.forEach((q) => c.addScaledVector(q, 1 / p.pts.length)); return Math.hypot(c.x - x, c.z - z) < r; }); near = mats.buildRoofTiles(L); sets.town.add(near); return near.userData.tiles; };
  let kit = null; window.__kit = (x, z, r) => { if (kit) { sets.town.remove(kit); kit.userData.dispose(); } const W = t.wallRows.filter((w) => { const e = w.matrix.elements; return Math.hypot(e[12] + e[0] * w.L / 2 - x, e[14] + e[2] * w.L / 2 - z) < r; }); const a = walls.geometry.attributes.aWall; for (const w of W) for (let i = w.first; i < w.first + w.count; i++) a.setW(i, 1); a.needsUpdate = true; kit = mats.buildFacades(W); sets.town.add(kit); return [W.length, kit.userData.triangles]; };
  // ?trees: one row of every species at z 1000, and an orchard, a vineyard and a wood behind it
  let plants = null; if (q.has('trees')) { plants = window.plants = createPlants({ engine, mats }); await plants.ready; const L = [], r = (i, k) => { const v = Math.sin(i * 91.7 + k * 37.1) * 4375.85; return v - Math.floor(v); };
    for (let i = 0; i < 12; i++) if (i !== 10) L.push((i - 5.5) * 13, 0, 1000, 1, r(i, 1) * 6.28, i); for (let i = 0; i < 900; i++) { const x = (i % 30) * 7 - 100 + r(i, 2) * 2, z = 960 - Math.floor(i / 30) * 7 + r(i, 3) * 2; L.push(x, 0, z, 0.8 + r(i, 4) * 0.5, r(i, 5) * 6.28, x < -40 ? 0 : x < 40 ? (i % 9 ? 7 : 2) : [4, 11, 4, 9][i % 4]); }
    for (let i = 0; i < 60; i++) L.push(-130 + (i % 2) * 7, 0, 1030 - i * 4, 0.8 + r(i, 6) * 0.4, r(i, 7) * 6.28, 1); for (let i = 0; i < 3000; i++) L.push(-900 + r(i, 8) * 1800, 0, 720 - r(i, 9) * 900, 0.7 + r(i, 10) * 0.6, r(i, 11) * 6.28, [0, 4, 11, 3, 1, 8, 9, 5][Math.floor(r(i, 12) * 8)]); plants.add(new Float32Array(L)); scene.add(plants.group); }
  window.__set = (n) => { for (const k in sets) sets[k].visible = k === n || (n === 'bare' && k === 'town'); roofs.visible = walls.visible = n !== 'bare'; }; window.sets = sets;
  window.__view = ({ at = [0, 12, 0], from = [20, 30, 40], time = 'midday', focal = 35, film = false, ev } = {}) => {
    engine.sky.setTime(time); camera.position.set(...from); camera.lookAt(...at); if (film) engine.setFilm({ focalMm: focal, exposureEV: ev }); else engine.setFocal(focal * 24 / 24); engine.resetHistory(); };
  // a landmark model on its own, dressed with the city's surfaces, standing at the middle: await __land('palazzo_medici') or 'cine/bridgehead'
  window.__land = async (name) => { const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('three/addons/meshopt_decoder.module.js')]); const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); const g = await l.loadAsync('./data/florence/landmarks/' + name + '.glb'); g.scene.traverse((o) => { if (o.isMesh) { o.material = mats.get(o.material.name); o.castShadow = o.receiveShadow = true; } }); sets.land = g.scene; scene.add(g.scene); engine.addShadowCaster(g.scene); window.__set('land'); sets.town.visible = true; roofs.visible = walls.visible = false; const b = new THREE.Box3().setFromObject(g.scene); return [b.min.toArray(), b.max.toArray()].flat().map((v) => +v.toFixed(1)); };
  // textures each compiled program really uses
  window.__samplers = () => { const gl = engine.renderer.getContext(), o = {}; for (const p of engine.renderer.info.programs) { const n = gl.getProgramParameter(p.program, gl.ACTIVE_UNIFORMS); let k = 0; for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p.program, i); if ([35678, 35680, 35682, 36289, 35679, 36298, 36299, 36300, 36306, 36307, 36308, 36292, 36293].includes(a.type)) k += a.size; } o[p.name] = Math.max(o[p.name] || 0, k); } return o; };
  window.__view({}); await mats.ready; engine.installShoot((dt) => { mats.update(dt, camera); plants?.update(camera, dt); });
  if (!q.has('shoot')) { let l = 0; const loop = (n) => { const dt = Math.min(0.1, (n - l) / 1000); l = n; mats.update(dt, camera); plants?.update(camera, dt); engine.render(dt); requestAnimationFrame(loop); }; requestAnimationFrame(loop); }
})();
