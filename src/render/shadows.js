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
  high:   { size: 2048, radii: [9, 130, 1500], age: [1, 20, 240], forward: [0, 0.5, 0.5] },
  ultra:  { size: 2048, radii: [8, 70, 420, 2800], age: [1, 12, 40, 240], forward: [0, 0.45, 0.5, 0.45] },
  cine:   { size: 4096, radii: [7, 80, 520, 4000], age: [1, 1, 1, 1], forward: [0, 0.45, 0.5, 0.45] },
};
const SLICE = 56;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export function createShadows({ renderer, quality, reversed, sky }) {
  let set, rt, dist = null, distMat, cleared = false; const V3 = THREE.Vector3, V4 = THREE.Vector4;
  const U = {
    uShadowMap: u(null), uShadowDist: u(null), uShadowM: u(Array.from({ length: 4 }, () => new THREE.Matrix4())), uShadowTile: u(Array.from({ length: 4 }, () => new V4())),
    uShadowInfo: u(Array.from({ length: 4 }, () => new V4())), uShadowMeta: u(new V4(reversed ? 1 : 0, 0, 0.0047, 1)),
  };
  const cams = Array.from({ length: 5 }, () => { const c = new THREE.OrthographicCamera(); c.layers.set(SHADOW_LAYER); if (reversed) c._reversedDepth = true; return c; });
  const machinePos = new V3(), right = new V3(), up = new V3(), fwd = new V3(), c = new V3(), q = new V3(), lastDir = new V3(), at = Array.from({ length: 4 }, () => new V3()), age = [0, 0, 0, 0]; let frame = 0, job = null, tileOf = [0, 1, 2, 3], spare = -1; const range = [1, 1, 1, 1], stage = { m: new THREE.Matrix4(), info: new V4() }, frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(), near = new WeakMap(), pt = new V3();
  const S = { uniforms: U, cascades: 0, calls: 0, tick: 0, enabled: true };

  S.setQuality = (id) => {
    set = { ...SETS[id] }; const max = renderer.capabilities.maxTextureSize; if (set.size * 2 > max) set.size = max / 2;
    S.cascades = set.radii.length; if (rt) { rt.depthTexture.dispose(); rt.dispose(); } if (dist) dist.dispose();
    const n = set.size, two = set.radii.length > 2, w = n * 2, h = two ? n * 2 : n;
    const dt = new THREE.DepthTexture(w, h, THREE.FloatType); dt.format = THREE.DepthFormat; dt.compareFunction = reversed ? THREE.GreaterEqualCompare : THREE.LessEqualCompare; dt.minFilter = dt.magFilter = THREE.LinearFilter;
    rt = new THREE.WebGLRenderTarget(w, h, { format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, depthTexture: dt, generateMipmaps: false });
    job = null; tileOf = [0, 1, 2, 3]; spare = two && set.radii.length === 3 ? 3 : -1; U.uShadowMap.value = dt; U.uShadowMeta.value.y = 1 / w; S.softBlockers = id !== 'low' && id !== 'medium';
    for (let i = 0; i < 4; i++) { U.uShadowTile.value[i].set((i % 2) * 0.5, two ? (i >> 1) * 0.5 : 0, 0.5, two ? 0.5 : 1); U.uShadowInfo.value[i].set(1, 1, 1, i < set.radii.length ? 1 : 0); }
    if (S.softBlockers) {
      dist = makeRT(w / 4, h / 4, { type: THREE.FloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
      distMat = makePass('shadow-dist', /* glsl */`uniform sampler2D uD; uniform vec4 uRange; uniform float uRev; void main(){ ivec2 p = ivec2(gl_FragCoord.xy) * 4; float m = 1.0; for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { float d = texelFetch(uD, p + ivec2(i, j), 0).r; if (uRev > 0.5) d = 1.0 - d; m = min(m, d); } outColor = vec4(m * (vUv.y < 0.5 ? (vUv.x < 0.5 ? uRange.x : uRange.y) : (vUv.x < 0.5 ? uRange.z : uRange.w)), 0.0, 0.0, 1.0); }`, { uD: u(dt), uRange: u(new V4()), uRev: u(reversed ? 1 : 0) });
      U.uShadowDist.value = dist.texture;
    } else { dist = null; U.uShadowDist.value = null; }
    frame = 0; cleared = false;
  };
  S.setQuality(quality);

  function centre(i, view, machine) {
    c.copy(i === 0 && machine ? machine : view.position); if (i > 0) { view.getWorldDirection(fwd); fwd.y *= 0.3; c.addScaledVector(fwd, set.radii[i] * set.forward[i]); } return c;
  }
  // has the view left the middle of this cascade? (measured across the light)
  function moved(i, view, machine) { centre(i, view, machine).sub(at[i]); const k = c.dot(sky.keyDir); return Math.sqrt(Math.max(0, c.lengthSq() - k * k)) / set.radii[i]; }
  function place(i, view, machine, cam = cams[i], m = U.uShadowM.value[i], info = U.uShadowInfo.value[i]) {
    const r = set.radii[i], dir = sky.keyDir, n = set.size, texel = 2 * r / n; at[i].copy(centre(i, view, machine)); age[i] = 0;
    up.set(0, 1, 0); if (Math.abs(dir.y) > 0.98) up.set(0, 0, -1); right.crossVectors(up, dir).normalize(); up.crossVectors(dir, right).normalize();
    const back = i === 0 ? 60 : Math.min(2600, r + 700 / Math.max(0.12, dir.y)), far = back + (i === 0 ? clamp(c.y / Math.max(0.08, dir.y), 40, 900) + 24 : r * 1.3 + 250);
    const x = Math.round(c.dot(right) / texel) * texel, y = Math.round(c.dot(up) / texel) * texel, z = Math.round(c.dot(dir) / 8) * 8;
    q.set(0, 0, 0).addScaledVector(right, x).addScaledVector(up, y).addScaledVector(dir, z + back);
    cam.left = -r; cam.right = r; cam.top = r; cam.bottom = -r; cam.near = 0; cam.far = far; cam.position.copy(q); cam.up.copy(up); cam.lookAt(q.x - dir.x, q.y - dir.y, q.z - dir.z); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    const e = right, f = up, k = 0.5 / r;       // world -> (0..1, 0..1, metres from the near plane)
    m.set(e.x * k, e.y * k, e.z * k, 0.5 - q.dot(e) * k, f.x * k, f.y * k, f.z * k, 0.5 - q.dot(f) * k, -dir.x, -dir.y, -dir.z, q.dot(dir), 0, 0, 0, 1);
    info.set(texel, 1 / (2 * r), far, 1);
  }
  S.add = (o) => o.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.layers.enable(SHADOW_LAYER); } });

  // scene matrices must be up to date. machine: the flying machine's group, or null; it casts into cascade 0 only
  const list = []; let machineIn = null;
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
  S.render = (scene, view, machine, uniforms, fresh) => {
    const active = S.enabled && sky.keyColor.y > 1e-4, count = set.radii.length; for (let i = 0; i < 4; i++) U.uShadowInfo.value[i].w = active && i < count ? 1 : 0;
    S.calls = 0; if (!cleared) { cleared = true; const a = renderer.autoClear; renderer.autoClear = false; rt.scissorTest = false; rt.viewport.set(0, 0, rt.width, rt.height); renderer.setRenderTarget(rt); renderer.clear(true, true, false); if (dist) { dist.scissorTest = false; dist.viewport.set(0, 0, dist.width, dist.height); renderer.setRenderTarget(dist); renderer.clear(true, false, false); } renderer.autoClear = a; }      // materials sample the atlas even when no sun is up
    if (!active) return;
    if (lastDir.distanceToSquared(sky.keyDir) > 1e-9) frame = 0; lastDir.copy(sky.keyDir);
    if (machine && machine !== machineIn) { machine.traverse((o) => { o.userData.nibInMachine = machine; }); machineIn = machine; } const mp = machine ? machinePos.setFromMatrixPosition(machine.matrixWorld) : null;
    const all = frame === 0 || fresh || set.age[count - 1] === 1, todo = [0]; let begin = 0; S.tick++;
    if (all) { job = null; for (let i = 1; i < count; i++) todo.push(i); }
    else {
      let best = 0; for (let i = 1; i < count; i++) { age[i]++; if (job && job.i === i) continue; const need = Math.max(age[i] / set.age[i], moved(i, view, mp) / 0.12); if (need >= 1 && need > best) { best = need; begin = i; } }
      if (job) begin = 0; else if (begin && spare < 0) { todo.push(begin); begin = 0; }
    }
    const before = renderer.info.render.calls, auto = renderer.autoClear; renderer.autoClear = false; rt.scissorTest = true; list.length = 0;
    scene.traverseVisible((o) => { if (!o.isMesh) return; if (o.castShadow) list.push(o, o.material, o.customDepthMaterial || (Array.isArray(o.material) ? o.material.map((x) => depthMaterialFor(x, uniforms)) : depthMaterialFor(o.material, uniforms))); else o.layers.disable(SHADOW_LAYER); });      // a mesh that stopped casting must leave the layer, or it is drawn here in its full dress
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 2];
    S.perCascade = [0, 0, 0, 0]; const n = set.size, done = [];
    const shoot = (cam, tile, clear, i) => { const x = (tile % 2) * n, y = (tile >> 1) * n, b = renderer.info.render.calls; rt.viewport.set(x, y, n, n); rt.scissor.set(x, y, n, n); renderer.setRenderTarget(rt); if (clear) renderer.clear(true, true, false); renderer.render(scene, cam); S.perCascade[i] += renderer.info.render.calls - b; };
    for (const i of todo) {
      place(i, view, mp); for (let k = 0; k < list.length; k += 3) { if (wants(list[k], i)) list[k].layers.enable(SHADOW_LAYER); else list[k].layers.disable(SHADOW_LAYER); }
      shoot(cams[i], tileOf[i], true, i); range[tileOf[i]] = U.uShadowInfo.value[i].z; done.push(tileOf[i]);
    }
    if (begin) {                                                                       // start a redraw in the spare tile: choose its meshes once
      place(begin, view, mp, cams[4], stage.m, stage.info); frustum.setFromProjectionMatrix(pv.multiplyMatrices(cams[4].projectionMatrix, cams[4].matrixWorldInverse), cams[4].coordinateSystem, reversed); const pick = [];
      for (let k = 0; k < list.length; k += 3) { const o = list[k]; if (wants(o, begin) && (!o.frustumCulled || !o.geometry.boundingSphere || frustum.intersectsSphere(ball.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld)))) pick.push(o); } job = { i: begin, pick, k: 0 };
    }
    if (job) {
      const part = new Set(job.pick.slice(job.k, job.k + SLICE)); for (let k = 0; k < list.length; k += 3) { if (part.has(list[k])) list[k].layers.enable(SHADOW_LAYER); else list[k].layers.disable(SHADOW_LAYER); }
      shoot(cams[4], spare, job.k === 0, job.i); job.k += SLICE;
      if (job.k >= job.pick.length) { const i = job.i, old = tileOf[i]; U.uShadowM.value[i].copy(stage.m); U.uShadowInfo.value[i].copy(stage.info); range[spare] = stage.info.z; done.push(spare); tileOf[i] = spare; spare = old; U.uShadowTile.value[i].set((tileOf[i] % 2) * 0.5, (tileOf[i] >> 1) * 0.5, 0.5, 0.5); job = null; }
    }
    for (let k = 0; k < list.length; k += 3) list[k].material = list[k + 1]; list.length = 0;
    S.calls = renderer.info.render.calls - before;
    if (dist) {                                                                  // read the same depths without comparison to find how far away the blocker is
      const gl = renderer.getContext(), t = renderer.properties.get(U.uShadowMap.value).__webglTexture, q4 = n / 4;
      const mode = (cmp, f) => { renderer.state.activeTexture(gl.TEXTURE0); renderer.state.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, cmp); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f); };
      distMat.uniforms.uRange.value.fromArray(range); mode(gl.NONE, gl.NEAREST); dist.scissorTest = true;
      for (const i of done) { dist.scissor.set((i % 2) * q4, (i >> 1) * q4, q4, q4); runPass(renderer, distMat, dist); } mode(gl.COMPARE_REF_TO_TEXTURE, gl.LINEAR);
    }
    renderer.autoClear = auto; frame++;
  };
  S.refresh = () => { frame = 0; };
  S.dispose = () => { rt.depthTexture.dispose(); rt.dispose(); if (dist) dist.dispose(); };
  return S;
}
