// src/render/shadows.js — cascaded sun shadows in one depth atlas, snapped to texels so nothing crawls.
// Cascade 0 follows the machine and is drawn every frame; its long box also reaches the ground below, so the machine's own shadow on the roofs is sharp.
// The others are kept until the view has moved a good way (or they are old), at most one at a time,
// and where the atlas has a spare tile the redraw is spread over several frames (SLICE meshes each) and shown when it is whole.
// Hints for casters: mesh.userData.shadowCascades = [first, last] limits a mesh to those cascades (a coarse stand-in: [1, 3]; fine parts: [0, 1]). Parts smaller than a texel or two are left out by themselves.
import * as THREE from 'three';
import { makePass, runPass, makeRT, u } from './pass.js';
import { depthMaterialFor } from './material.js';

export const SHADOW_LAYER = 1;
// radius in metres of each cascade; the first follows the machine closely
const SETS = {
  low:    { size: 1024, radii: [9, 420], age: [1, 60], forward: [0, 0.55] },
  medium: { size: 2048, radii: [12, 600], age: [1, 45], forward: [0, 0.55] },
  high:   { size: 2048, radii: [9, 130, 1500], age: [1, 20, 240], forward: [0, 0.5, 0.5], street: 26 },      // street: radius of the first map when the machine flies low among people: everybody near casts a shadow that walks with him
  ultra:  { size: 2048, radii: [8, 70, 420, 2800], age: [1, 12, 40, 240], forward: [0, 0.45, 0.5, 0.45], street: 24 },
  max:    { size: 4096, cols: 3, street: 20, radii: [7, 24, 80, 260, 1000, 4500], age: [1, 6, 16, 40, 120, 360], forward: [0, 0.45, 0.45, 0.5, 0.5, 0.4] },
  cine:   { size: 4096, cols: 3, radii: [7, 1, 1, 1, 1, 1], ends: [0, 9, 42, 195, 900, 4200], age: [1, 1, 1, 1, 1, 1], forward: [0, 0, 0, 0, 0, 0] },      // fitted to the lens: each tile holds one slice of what the camera sees
};
const SLICE = 56;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export function createShadows({ renderer, quality, reversed, sky }) {
  let set, rt, dist = null, distMat, cleared = false; const V3 = THREE.Vector3, V4 = THREE.Vector4;
  const U = {
    uShadowMap: u(null), uShadowDist: u(null), uShadowM: u(Array.from({ length: 6 }, () => new THREE.Matrix4())), uShadowTile: u(Array.from({ length: 6 }, () => new V4())),
    uShadowInfo: u(Array.from({ length: 6 }, () => new V4())), uShadowMeta: u(new V4(reversed ? 1 : 0, 0, 0.0047, 1)),
  };
  const cams = Array.from({ length: 7 }, () => { const c = new THREE.OrthographicCamera(); c.layers.set(SHADOW_LAYER); if (reversed) c._reversedDepth = true; return c; });
  const machinePos = new V3(), right = new V3(), up = new V3(), fwd = new V3(), c = new V3(), q = new V3(), lastDir = new V3(), at = Array.from({ length: 6 }, () => new V3()), age = [0, 0, 0, 0, 0, 0]; let frame = 0, job = null, tileOf = [0, 1, 2, 3, 4, 5], spare = -1, cols = 2; const range = [1, 1, 1, 1, 1, 1], mid = [0, 0, 0, 0, 0, 0], stage = { m: new THREE.Matrix4(), info: new V4() }, frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(), near = new WeakMap(), pt = new V3();
  const S = { uniforms: U, cascades: 0, calls: 0, tick: 0, enabled: true };

  S.setQuality = (id) => {
    set = { ...SETS[id] }; const max = renderer.capabilities.maxTextureSize; cols = set.cols ?? 2; set.radii = [...set.radii]; if (set.size * cols > max) set.size = Math.floor(max / cols / 8) * 8;
    S.cascades = set.radii.length; if (rt) { rt.depthTexture.dispose(); rt.dispose(); } if (dist) dist.dispose();
    const n = set.size, two = set.radii.length > 2, w = n * cols, h = two ? n * 2 : n;
    const dt = new THREE.DepthTexture(w, h, THREE.FloatType); dt.format = THREE.DepthFormat; dt.compareFunction = reversed ? THREE.GreaterEqualCompare : THREE.LessEqualCompare; dt.minFilter = dt.magFilter = THREE.LinearFilter;
    rt = new THREE.WebGLRenderTarget(w, h, { format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, depthTexture: dt, generateMipmaps: false });
    job = null; tileOf = [0, 1, 2, 3, 4, 5]; spare = two && set.radii.length === 3 ? 3 : -1; U.uShadowMap.value = dt; U.uShadowMeta.value.y = 1 / w; S.softBlockers = id !== 'low' && id !== 'medium';
    for (let i = 0; i < 6; i++) { U.uShadowTile.value[i].set((i % cols) / cols, two ? Math.floor(i / cols) * 0.5 : 0, 1 / cols, two ? 0.5 : 1); U.uShadowInfo.value[i].set(1, 1, 1, i < set.radii.length ? 1 : 0); }
    if (S.softBlockers) {
      dist = makeRT(w / 4, h / 4, { type: THREE.FloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
      distMat = makePass('shadow-dist', /* glsl */`uniform sampler2D uD; uniform float uRange; uniform float uRev; void main(){ ivec2 p = ivec2(gl_FragCoord.xy) * 4; float m = 1.0; for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { float d = texelFetch(uD, p + ivec2(i, j), 0).r; if (uRev > 0.5) d = 1.0 - d; m = min(m, d); } outColor = vec4(m * uRange, 0.0, 0.0, 1.0); }`, { uD: u(dt), uRange: u(1), uRev: u(reversed ? 1 : 0) });
      U.uShadowDist.value = dist.texture;
    } else { dist = null; U.uShadowDist.value = null; }
    frame = 0; cleared = false;
  };
  S.setQuality(quality);

  function centre(i, view, machine) {
    c.copy(i === 0 && machine ? machine : view.position); if (i === 0 && low) { view.getWorldDirection(fwd); fwd.y = 0; return c.addScaledVector(fwd, set.radii[0] * 0.5); } if (set.ends && i > 0) { view.getWorldDirection(fwd); return c.addScaledVector(fwd, mid[i]); } if (i > 0) { view.getWorldDirection(fwd); fwd.y *= 0.3; c.addScaledVector(fwd, set.radii[i] * set.forward[i]); } return c;
  }
  // sphere round the slice of the view between two distances; its size moves in steps so that a slow zoom does not make the edges swim
  function fit(view) { const p = view.projectionMatrix.elements, k2 = 1 / (p[0] * p[0]) + 1 / (p[5] * p[5]); for (let i = 1; i < set.radii.length; i++) { const a = set.ends[i - 1], b = set.ends[i], m = Math.min(b, (a + b) / 2 * (1 + k2)), r = Math.sqrt((b - m) ** 2 + b * b * k2) * 1.06; mid[i] = m; set.radii[i] = 2 ** (Math.ceil(Math.log2(r) * 6) / 6); } }
  // has the view left the middle of this cascade? (measured across the light)
  function moved(i, view, machine) { centre(i, view, machine).sub(at[i]); const k = c.dot(sky.keyDir); return Math.sqrt(Math.max(0, c.lengthSq() - k * k)) / set.radii[i]; }
  function place(i, view, machine, cam = cams[i], m = U.uShadowM.value[i], info = U.uShadowInfo.value[i]) {
    const r = set.radii[i], dir = sky.keyDir, n = set.size, texel = 2 * r / n; at[i].copy(centre(i, view, machine)); age[i] = 0;
    up.set(0, 1, 0); if (Math.abs(dir.y) > 0.98) up.set(0, 0, -1); right.crossVectors(up, dir).normalize(); up.crossVectors(dir, right).normalize();
    const back = i === 0 ? (low ? Math.min(700, 30 + 40 / Math.max(0.06, dir.y)) : 60) : Math.min(2600, r + 700 / Math.max(0.12, dir.y)), far = back + (i === 0 ? clamp(c.y / Math.max(0.08, dir.y), 40, 900) + 24 : r * 1.3 + 250);
    const x = Math.round(c.dot(right) / texel) * texel, y = Math.round(c.dot(up) / texel) * texel, z = Math.round(c.dot(dir) / 8) * 8;
    q.set(0, 0, 0).addScaledVector(right, x).addScaledVector(up, y).addScaledVector(dir, z + back);
    cam.left = -r; cam.right = r; cam.top = r; cam.bottom = -r; cam.near = 0; cam.far = far; cam.position.copy(q); cam.up.copy(up); cam.lookAt(q.x - dir.x, q.y - dir.y, q.z - dir.z); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    const e = right, f = up, k = 0.5 / r;       // world -> (0..1, 0..1, metres from the near plane)
    m.set(e.x * k, e.y * k, e.z * k, 0.5 - q.dot(e) * k, f.x * k, f.y * k, f.z * k, 0.5 - q.dot(f) * k, -dir.x, -dir.y, -dir.z, q.dot(dir), 0, 0, 0, 1);
    info.set(texel, 1 / (2 * r), far, 1);
  }
  S.add = (o) => o.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.layers.enable(SHADOW_LAYER); } });

  // scene matrices must be up to date. machine: the flying machine's group, or null; it casts into cascade 0 only
  const list = []; let machineIn = null, low = false;
  function wants(o, i) {
    const h = o.userData.shadowCascades; if (h && (i < h[0] || i > h[1])) return false; if (o.isInstancedMesh && o.count === 0) return false; const mine = machineIn && o.userData.nibInMachine === machineIn;
    if (mine) return i === 0; const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); const R = (g.boundingSphere ? g.boundingSphere.radius : 0) * o.matrixWorld.getMaxScaleOnAxis();
    if (i > 0 && !h && R > 0 && R <= 2 * set.radii[i] / set.size * 1.6) return false;
    return !(o.isInstancedMesh && !o.frustumCulled && R > 0) || reaches(o, i, R);
  }
  // sets of parts spread over the city switch culling off: look whether any one of them stands in the light's beam
  function reaches(o, i, R) {
    let c0 = near.get(o); if (!c0) near.set(o, c0 = { t: -99, n: -1, hit: true }); if (i === 0 && S.tick - c0.t < 12 && c0.n === o.count) return c0.hit;
    const a = o.instanceMatrix.array, d = sky.keyDir, lim = (set.radii[i] + R * 1.5 + 4) ** 2; let hit = false;
    for (let k = 0; k < o.count && !hit; k++) { pt.set(a[k * 16 + 12], a[k * 16 + 13], a[k * 16 + 14]).applyMatrix4(o.matrixWorld).sub(at[i]); const s = pt.dot(d); hit = pt.lengthSq() - s * s < lim; }
    if (i === 0) { c0.t = S.tick; c0.n = o.count; c0.hit = hit; } return hit;
  }
  S.render = (scene, view, machine, uniforms, fresh, hold = false) => {      // fresh: redraw all; hold: later moments of one film frame, only the machine has moved
    if (set.street) {                                                                  // the first map widens near the ground, a few percent a picture
      const g = S.groundAt?.(view.position.x, view.position.z), h = Number.isFinite(g) ? view.position.y - g : 1e9; set.wide ??= set.radii[0]; if (fresh) low = h < 42; else if (low ? h > 48 : h < 36) low = !low;
      const to = low ? set.street : set.wide, r0 = set.radii[0], k = to / r0; if (k !== 1) set.radii[0] = fresh || frame === 0 || Math.abs(k - 1) < 0.05 ? to : r0 * (k > 1 ? 1.05 : 0.95);
    }
    const active = S.enabled && sky.keyColor.y > 1e-4, count = set.radii.length; for (let i = 0; i < 6; i++) U.uShadowInfo.value[i].w = active && i < count ? 1 : 0;
    S.calls = 0; if (!cleared) { cleared = true; const a = renderer.autoClear; renderer.autoClear = false; rt.scissorTest = false; rt.viewport.set(0, 0, rt.width, rt.height); renderer.setRenderTarget(rt); renderer.clear(true, true, false); if (dist) { dist.scissorTest = false; dist.viewport.set(0, 0, dist.width, dist.height); renderer.setRenderTarget(dist); renderer.clear(true, false, false); } renderer.autoClear = a; }      // materials sample the atlas even when no sun is up
    if (!active) return;
    if (lastDir.distanceToSquared(sky.keyDir) > 1e-9) frame = 0; lastDir.copy(sky.keyDir);
    if (machine && machine !== machineIn) { machine.traverse((o) => { o.userData.nibInMachine = machine; }); machineIn = machine; } const mp = machine ? machinePos.setFromMatrixPosition(machine.matrixWorld) : null;
    const all = frame === 0 || (!hold && (fresh || set.age[count - 1] === 1)), todo = [0]; let begin = 0; S.tick++; if (low && !all && !hold && set.age[count - 1] > 1 && S.tick % 2) todo.length = 0;      // low among the houses the wide first map holds hundreds of meshes: every second picture is enough
    if (all) { job = null; if (set.ends) fit(view); for (let i = 1; i < count; i++) todo.push(i); }
    else if (!hold) {
      let best = 0; for (let i = 1; i < count; i++) { age[i]++; if (job && job.i === i) continue; const need = Math.max(age[i] / set.age[i], moved(i, view, mp) / 0.12); if (need >= 1 && need > best) { best = need; begin = i; } }
      if (job) begin = 0; else if (begin && spare < 0) { todo.push(begin); begin = 0; }
    }
    const before = renderer.info.render.calls, auto = renderer.autoClear; renderer.autoClear = false; rt.scissorTest = true; list.length = 0;
    scene.traverseVisible((o) => { if (!o.isMesh) return; if (o.castShadow) list.push(o, o.material, o.customDepthMaterial || (Array.isArray(o.material) ? o.material.map((x) => depthMaterialFor(x, uniforms)) : depthMaterialFor(o.material, uniforms))); else o.layers.disable(SHADOW_LAYER); });      // a mesh that stopped casting must leave the layer, or it is drawn here in its full dress
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 2];
    S.perCascade = [0, 0, 0, 0, 0, 0]; const n = set.size, done = [];
    const shoot = (cam, tile, clear, i) => { const x = (tile % cols) * n, y = Math.floor(tile / cols) * n, b = renderer.info.render.calls; rt.viewport.set(x, y, n, n); rt.scissor.set(x, y, n, n); renderer.setRenderTarget(rt); if (clear) renderer.clear(true, true, false); renderer.render(scene, cam); S.perCascade[i] += renderer.info.render.calls - b; };
    for (const i of todo) {
      place(i, view, mp); for (let k = 0; k < list.length; k += 3) { if (wants(list[k], i)) list[k].layers.enable(SHADOW_LAYER); else list[k].layers.disable(SHADOW_LAYER); }
      shoot(cams[i], tileOf[i], true, i); range[tileOf[i]] = U.uShadowInfo.value[i].z; done.push(tileOf[i]);
    }
    if (begin) {                                                                       // start a redraw in the spare tile: choose its meshes once
      place(begin, view, mp, cams[6], stage.m, stage.info); frustum.setFromProjectionMatrix(pv.multiplyMatrices(cams[6].projectionMatrix, cams[6].matrixWorldInverse), cams[6].coordinateSystem, reversed); const pick = [];
      for (let k = 0; k < list.length; k += 3) { const o = list[k]; if (wants(o, begin) && (!o.frustumCulled || !o.geometry.boundingSphere || frustum.intersectsSphere(ball.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld)))) pick.push(o); } job = { i: begin, pick, k: 0 };
    }
    if (job) {
      const part = new Set(job.pick.slice(job.k, job.k + SLICE)); for (let k = 0; k < list.length; k += 3) { if (part.has(list[k])) list[k].layers.enable(SHADOW_LAYER); else list[k].layers.disable(SHADOW_LAYER); }
      shoot(cams[6], spare, job.k === 0, job.i); job.k += SLICE;
      if (job.k >= job.pick.length) { const i = job.i, old = tileOf[i]; U.uShadowM.value[i].copy(stage.m); U.uShadowInfo.value[i].copy(stage.info); range[spare] = stage.info.z; done.push(spare); tileOf[i] = spare; spare = old; U.uShadowTile.value[i].set((tileOf[i] % 2) * 0.5, (tileOf[i] >> 1) * 0.5, 0.5, 0.5); job = null; }
    }
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 1]; list.length = 0;
    S.calls = renderer.info.render.calls - before;
    if (dist) {                                                                  // read the same depths without comparison to find how far away the blocker is
      const gl = renderer.getContext(), t = renderer.properties.get(U.uShadowMap.value).__webglTexture, q4 = n / 4;
      const mode = (cmp, f) => { renderer.state.activeTexture(gl.TEXTURE0); renderer.state.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, cmp); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f); };
      mode(gl.NONE, gl.NEAREST); dist.scissorTest = true;
      for (const i of done) { distMat.uniforms.uRange.value = range[i]; dist.scissor.set((i % cols) * q4, Math.floor(i / cols) * q4, q4, q4); runPass(renderer, distMat, dist); } mode(gl.COMPARE_REF_TO_TEXTURE, gl.LINEAR);
    }
    renderer.autoClear = auto; frame++;
  };
  // plain depth pictures of the scene without the machine, from any camera, into parts of a target. jobs: { cam, rt, x, y, n, least: smallest part drawn (m) }
  S.depths = (scene, machine, uniforms, jobs) => {
    const before = renderer.info.render.calls, auto = renderer.autoClear; renderer.autoClear = false; list.length = 0; if (machine && machine !== machineIn) { machine.traverse((o) => { o.userData.nibInMachine = machine; }); machineIn = machine; }
    scene.traverseVisible((o) => { if (!o.isMesh) return; if (o.castShadow && !(machineIn && o.userData.nibInMachine === machineIn)) list.push(o, o.material, o.customDepthMaterial || (Array.isArray(o.material) ? o.material.map((x) => depthMaterialFor(x, uniforms)) : depthMaterialFor(o.material, uniforms))); else o.layers.disable(SHADOW_LAYER); });
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 2];
    for (const j of jobs) {
      j.cam.layers.set(SHADOW_LAYER); for (let k = 0; k < list.length; k += 3) { const o = list[k], g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); const R = (g.boundingSphere ? g.boundingSphere.radius : 0) * o.matrixWorld.getMaxScaleOnAxis(); if (R > j.least && !(o.isInstancedMesh && o.count === 0)) o.layers.enable(SHADOW_LAYER); else o.layers.disable(SHADOW_LAYER); }
      j.rt.scissorTest = true; j.rt.viewport.set(j.x, j.y, j.n, j.n); j.rt.scissor.set(j.x, j.y, j.n, j.n); renderer.setRenderTarget(j.rt); renderer.clear(true, true, false); renderer.render(scene, j.cam);
    }
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 1]; list.length = 0; renderer.autoClear = auto; return renderer.info.render.calls - before;
  };
  S.refresh = () => { frame = 0; };
  S.dispose = () => { rt.depthTexture.dispose(); rt.dispose(); if (dist) dist.dispose(); };
  return S;
}
