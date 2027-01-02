// src/render/engine.js — the camera and everything between the scene and the screen.
//   sky tables -> cloud shadow + clouds -> sun shadow cascades -> scene (HDR, MSAA) + sky -> ambient occlusion -> temporal resolve through the lens curve
//   -> depth of field / shutter blur -> bloom -> light meter -> film.
// Film recording (quality `cine`): accumBegin(); { render(dt); accumAdd(); } x n; await accumRead(). Averaging is done in linear light before the film curve.
import * as THREE from 'three';
import { LOOK, gains, exposure } from './look.js';
import { createSky } from './sky.js';
import { createBounce } from './bounce.js';
import { createLight, LIGHT_UNIFORMS } from './light.js';
import { createClouds } from './clouds.js';
import { createShadows, SHADOW_LAYER } from './shadows.js';
import { patchMaterial, litShader, refreshMaterials, motionMaterialFor, depthMaterialFor } from './material.js';
import { makePass, runPass, makeRT, u } from './pass.js';
import * as G from './post.js';

export const QUALITY = {
  low:    { few: true, mp: 1.3, dpr: 1.5, scale: 1.0, min: 0.6, msaa: 2, taa: false, ao: false, taps: 4, pcss: false, dof: 0, blur: 0, wide: 1.0, mips: 5, dyn: true },
  medium: { mp: 2.3, dpr: 1.75, scale: 0.9, min: 0.6, msaa: 0, taa: true, ao: false, taps: 5, pcss: false, dof: 20, nearOnly: true, blur: 8, wide: 1.05, mips: 6, dyn: true, light: { most: 2300, reach: 500, start: 200 } },
  high:   { mp: 3.7, dpr: 2, scale: 0.7, min: 0.6, msaa: 0, taa: true, ao: true, taps: 7, pcss: true, dof: 36, blur: 12, wide: 1.2, mips: 6, dyn: true, contact: true, light: { most: 4600, reach: 900 } },
  ultra:  { mp: 8.4, dpr: 2, scale: 0.62, min: 0.6, msaa: 0, taa: true, ao: true, taps: 10, pcss: true, dof: 44, blur: 16, wide: 1.35, mips: 7, dyn: true, contact: true },
  max:    { mp: 14, dpr: 2, scale: 1.0, min: 0.7, msaa: 4, taa: true, ao: true, fineAO: true, taps: 16, pcss: true, dof: 56, blur: 16, wide: 1.5, mips: 8, dyn: true, bounce: 12, gi: 96 },      // the desktop app: 24 pictures a second on the best chips
  cine:   { mp: 40, dpr: 2, scale: 1.0, min: 1, msaa: 4, taa: true, ao: true, taps: 16, pcss: true, dof: 56, blur: 16, wide: 1.7, mips: 8, dyn: false, film: true, bounce: 24, gi: 160 },
};
const FAR = 60000, V2 = THREE.Vector2, V3 = THREE.Vector3, V4 = THREE.Vector4, M4 = THREE.Matrix4;
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
// colour of a light of k kelvin in linear sRGB, green = 1

export function createEngine({ canvas, quality = 'high', sky = null, still = false, forceLogDepth = false, weak = 0, over = null } = {}) {      // over: single settings of the level put in place of its own (the hilltop on a phone)
  const level = (id) => (weak && id === 'low' ? { ...QUALITY.low, ...[{}, { mp: 0.65 }, { mp: 0.45, msaa: 0, mips: 4 }][weak] } : { ...QUALITY[id], ...(over && id === quality ? over : {}) });      // weak 1, 2: phones on which an earlier visit ended too early
  if (!QUALITY[quality]) quality = 'high';
  const probe = document.createElement('canvas').getContext('webgl2'); if (!probe) throw new Error('WebGL 2 is not available');
  const canReverse = !forceLogDepth && !!probe.getExtension('EXT_clip_control'); probe.getExtension('WEBGL_lose_context')?.loseContext();
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', reversedDepthBuffer: canReverse, logarithmicDepthBuffer: !canReverse, preserveDrawingBuffer: still });
  const gl = renderer.getContext(), reversed = !!renderer.capabilities.reversedDepthBuffer; renderer.autoClear = false; renderer.info.autoReset = false; renderer.shadowMap.enabled = false; renderer.toneMapping = THREE.NoToneMapping; renderer.debug.checkShaderErrors = true;
  const floatLinear = !!gl.getExtension('OES_texture_float_linear'), timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 1, 0.1, FAR); camera.rotation.order = 'YXZ'; if (reversed) camera._reversedDepth = true; scene.add(camera);
  const shared = { uFrameJit: u(new V4()), uPixelTan: u(0.001), uLamps: u(Array.from({ length: 12 }, () => new V4())), uLampC: u(new V4(1, 0.50, 0.17, 0)), uLampN: u(0), ...LIGHT_UNIFORMS() }, uniforms = { shared, defines: {}, materials: new Set() };
  let seenSky = -1, seenNom = 1;
  const E = { renderer, scene, camera, sky: null, quality, weak, time: 0, frame: 0, jitter: true, lens: 'chase', vibration: new V2(), vibrationHz: 0, fade: 1, uniforms: shared, defines: uniforms.defines, exposure: { ev: 0 }, machine: null, shutter: 0.5, dynamic: true };
  E.stats = { gpuMs: null, cpuMs: 0, frameMs: 0, scale: 1, calls: 0, triangles: 0, shadowCalls: 0, width: 0, height: 0, bufferWidth: 0, bufferHeight: 0, passes: {}, timer: !!timer };
  let q, shadows, clouds, own = null, film = null, outW = 0, outH = 0, cssW = 0, cssH = 0, bufW = 0, bufH = 0, scale = 1, T = {}, hist = 0, keep = false, seq = 0, accum = null, gi = null, light = null, seen = false, subStep = 0, resW = 0, resH = 0;

  // ---- lens: half extents on the lens plane; bend 0.25 = stereographic wide lens
  const lensO = new V4(1, 1, 0, 0), lensB = new V2(1, 1); let near = 0.1, wide = false, focal = 40;
  function applyLens() {
    const asp = outW && outH ? outW / outH : 16 / 9; let rx, ry, c = 0; const f = film, mode = f?.lens ?? E.lens;
    if (mode === 'gopro') { const R = 2 * Math.tan((E.goproHalf ?? 59) * Math.PI / 360); if (asp >= 1) { rx = R; ry = R / asp; } else { ry = R; rx = R * asp; } c = 0.25; near = 0.008; wide = true; }
    else {
      const half = f ? (f.sensorMm ?? 36) / 2 / (f.focalMm ?? 35) : null; wide = false; near = f ? 0.1 : 0.25;
      if (half) { if (asp >= 1) { rx = half; ry = half / asp; } else { ry = half; rx = half * asp; } } else { ry = (asp >= 1 ? 12 : 18) / focal; rx = ry * asp; }
      c = mode === 'anamorphic' ? 0.045 : 0.006;
    }
    const k = 1 / (1 - c * (rx * rx + ry * ry)); lensO.set(rx, ry, c, 0); lensB.set(rx * k, ry * k);
    camera.near = near; camera.far = FAR; camera.fov = 2 * Math.atan(lensB.y) * 180 / Math.PI; camera.aspect = lensB.x / lensB.y; camera.zoom = 1; camera.clearViewOffset(); camera.updateProjectionMatrix();
  }
  E.setLens = (mode) => { E.lens = mode === 'gopro' ? 'gopro' : 'chase'; applyLens(); alloc(); keep = false; };
  // a model was just changed for a finer or plainer one inside this ball (world metres): for half a second the old picture melts into the new one there
  const softs = []; E.soften = (x, y, z, r) => { if (!q?.taa || film || accum || !keep) return; const s = softs.find((s) => s.p.x === x && s.p.y === y && s.p.z === z); if (s) { s.r = r; s.t = 0; return; } if (softs.length >= 12) softs.shift(); softs.push({ p: new V3(x, y, z), r, t: 0 }); };
  E.setFocal = (mm) => { focal = clamp(mm, 12, 200); applyLens(); };

  // ---- uniforms of the passes
  const P = {
    uDepth: u(null), uDepthP: u(new V4(near, FAR, reversed ? 1 : 2, 0)), uLensO: u(lensO), uLensB: u(lensB), uCur: u(null), uCurSize: u(new V4()), uOutSize: u(new V4()), uJit: u(new V2()), uEx: u(0.1), uAO: u(null), uAOk: u(0), uSharpK: u(3.2),
    uHist: u(null), uReproj: u(new M4()), uReprojM: u(new M4()), uKeep: u(0), uFrameJit: shared.uFrameJit, uDof: u(new V4(10, 0, 1, 12)), uBlur: u(new V2(0, 40)), uMotion: u(null), uTile: u(null), uVel: u(null), uBounce: u(null), uHalo: u(0), uHaloTex: u(null), uCamWorld: u(new M4()), uTex: u(null), uTexel: u(new V2()), uFirst: u(0), uPrev: u(null), uMix: u(new V4(0.5, 1, 1, 0)), uRad: u(1.6),
    uPrevE: u(null), uExpo: u(null), uMeter: u(new V4(1, 0, 0, 0)), uRate: u(new V2(1, 1)), uBloom: u(null), uFilm: u(new V4(0.03, 0.02, 0.25, 1)), uGrade: u(new V4(1.50, 1.0, 0.41, 1.02)), uWB: u(new V3(1, 1, 1)), uManual: u(new V4()), uSeed: u(0), uSharp: u(0.25), uShadeTint: u(new V3(1, 1, 1)), uShadeSat: u(0.6), uFarSoft: u(new V3(260, 1100, 0)), uSoftN: u(0), uSoft: u(Array.from({ length: 12 }, () => new V4())), uSoftK: u(Array.from({ length: 12 }, () => new V2())), uFade: u(1), uShake: u(new V4()),
    uSum: u(null), uK: u(new V2(1, 0)), uThr: u(1), uSunV: u(new V4()), uSunVis: u(null), uGlare: u(new V4()), uSunCol: u(new V3()), uFloor: u(new V2(LOOK.curve.floor, LOOK.curve.knee)), uCamPos: u(new V3()), uSunRate: u(1), uSunDiscL: u(1),
  };
  E.post = P;
  let mAO = null, mBounce = null; const mAOb = makePass('ao-blur', G.aoBlurFrag, P), mDown = makePass('bloom-down', G.bloomDownFrag, P), mUp = makePass('bloom-up', G.bloomUpFrag, P), mMeter = makePass('meter', G.meterFrag, P), mFinal = makePass('film', G.finalFrag, P), mAdd = makePass('accumulate', G.addFrag, P);
  const mTaa = makePass('resolve-history', G.resolveFrag, P, { HISTORY: 1 }), mRes = makePass('resolve', G.resolveFrag, P), mResB = makePass('resolve-film', G.resolveFrag, P, { BOUNCED: 1 }), mTaaB = makePass('resolve-history-contact', G.resolveFrag, P, { HISTORY: 1, BOUNCED: 1 }); const mVel = makePass('shutter-speed', G.velFrag, P), mVelT = makePass('shutter-tiles', G.velTileFrag, P), mVelN = makePass('shutter-near', G.velNearFrag, P); let mLens = null, mShut = null;
  // ---- the sky as part of the scene, so its edges against roofs are as clean as any other edge
  const skyU = { uClouds: u(null), uRes: u(new V2()), uFarZ: u(reversed ? 0 : 1), uInvP: u(new M4()), uSpread: u(0.001), uFrameJit: shared.uFrameJit };
  const skyGeo = new THREE.BufferGeometry(); skyGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const skyMesh = new THREE.Mesh(skyGeo, null); skyMesh.name = 'sky'; skyMesh.frustumCulled = false; skyMesh.renderOrder = 1e6; skyMesh.raycast = () => {}; scene.add(skyMesh);

  // baked light of a city: dir holds plan.json and its files (tools/light). Follows the time of day; await lightReady() before filming
  let lightOpens = null;
  E.loadLight = async (dir) => {
    const l = light ?? (light = createLight({ renderer, uniforms: shared })); E.light = l; l.setBudget(q?.light ?? {}); if (!uniforms.defines.NIB_BAKE) { defs(); keep = false; }      // the shaders make room for it at once, so that nothing is built again in flight
    l.setTime(E.sky.time); const opens = l.open(dir); lightOpens = opens.catch(() => {}); try { await opens; } catch (e) { console.warn('no baked light', e.message); if (light === l) { light = E.light = null; l.dispose(); defs(); } return null; } return l;
  };
  E.lightReady = async () => { if (light) { light.setTime(E.sky.time); await light.wait(camera.getWorldPosition(new V3())); } };
  E.setSky = (s) => {
    if (s === E.sky && shadows) return s;                         // createSky({engine}) has already done it
    if (E.sky && E.sky !== s) E.sky.dispose(); if (own !== s) own = null; E.sky = s; if (shadows) shadows.dispose(); if (clouds) clouds.dispose();
    const link = (o) => { for (const k in o) { if (shared[k]) { shared[k].value = o[k].value; o[k] = shared[k]; } else shared[k] = o[k]; } };       // keep the {value} objects materials already hold
    s.setFine?.(!!q?.film); link(s.uniforms); shadows = createShadows({ renderer, quality: E.quality, reversed, sky: s }); link(shadows.uniforms); clouds = createClouds({ renderer, sky: s, quality: E.quality, shared }); link(clouds.uniforms); E.shadows = shadows; E.clouds = clouds; s.invalidate();
    if (skyMesh.material) skyMesh.material.dispose();
    skyMesh.material = new THREE.ShaderMaterial({ vertexShader: G.skyVert, fragmentShader: G.skyFrag, uniforms: Object.assign({}, s.pictureUniforms, s.uniforms, skyU), depthWrite: false, depthTest: true, depthFunc: THREE.LessEqualDepth, toneMapped: false, fog: false }); keep = false; return s;
  };

  // ---- materials
  E.patchMaterial = (mat, opts) => patchMaterial(mat, opts, uniforms);
  E.litShader = (params) => litShader(params, uniforms);
  E.groundAt = null;      // (x, z) => height of the ground; the world sets it, so that shadows near the eye follow the crowd when the machine flies low
  E.addShadowCaster = (o) => shadows.add(o); E.SHADOW_LAYER = SHADOW_LAYER;
  E.setMachine = (o) => { E.machine = o; };
  // other things with a movement of their own (birds). Their meshes stand in the space of the object given here (no places of their own below it); their materials are patched with machine: true. A pose held in a float DataTexture is kept from frame to frame like the machine's
  const movers = new Map(); E.addMover = (o) => { if (o && !movers.has(o)) movers.set(o, new M4().copy(o.matrixWorld)); return o; }; E.removeMover = (o) => { movers.delete(o); };

  // ---- sizes and quality
  function alloc() {
    if (!outW) return; applyLens(); const k = q.scale * scale * (wide ? q.wide : 1), w = Math.max(16, Math.round(outW * k)), h = Math.max(16, Math.round(outH * k)); if (T.hdr && w === bufW && h === bufH && resW === outW && resH === outH && T.q === q) return;
    if (T.hdr) { T.hdr.depthTexture.dispose(); T.hdr.dispose(); T.ao?.dispose(); T.aoB?.dispose(); T.gi?.dispose(); T.gi = null; T.mot?.dispose(); T.mot = null; } bufW = w; bufH = h;
    const dt = new THREE.DepthTexture(w, h, THREE.FloatType); dt.minFilter = dt.magFilter = THREE.NearestFilter;
    T.hdr = makeRT(w, h, { depthBuffer: true, depthTexture: dt, samples: q.msaa, name: 'hdr', minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    if (q.ao) { const o = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGFormat }; const d = q.film || q.fineAO ? 0 : 1; T.ao = makeRT(w >> d, h >> d, o); T.aoB = makeRT(w >> d, h >> d, o); } else T.ao = T.aoB = null; if (q.bounce) T.gi = makeRT(w, h); else if (q.contact && q.ao) T.gi = makeRT(w >> 1, h >> 1);
    P.uDepth.value = dt; P.uCur.value = T.hdr.texture; P.uCurSize.value.set(w, h, 1 / w, 1 / h); P.uAO.value = T.aoB ? T.aoB.texture : null;
    if (resW !== outW || resH !== outH || T.q !== q) {
      T.h?.forEach((t) => t.dispose()); T.lens?.dispose(); T.mb?.dispose(); T.vel?.dispose(); T.vt?.dispose(); T.vn?.dispose(); T.bloom?.forEach((t) => t.dispose()); T.up?.forEach((t) => t.dispose()); dropAccum(); resW = outW; resH = outH; keep = false;
      T.h = (q.taa ? [0, 1] : [0]).map(() => makeRT(outW, outH, { name: 'history' })); T.lens = q.dof ? makeRT(outW, outH) : null; T.mb = T.vel = T.vt = T.vn = null; if (q.blur) { const o = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }, tw = Math.ceil(outW / 32), th = Math.ceil(outH / 32); T.mb = makeRT(outW, outH); T.vel = makeRT(outW >> 1, outH >> 1, o); T.vt = makeRT(tw, th, o); T.vn = makeRT(tw, th, o); } hist = 0;
      T.bloom = []; T.up = []; let bw = outW, bh = outH; for (let i = 0; i < q.mips; i++) { bw = Math.max(2, bw >> 1); bh = Math.max(2, bh >> 1); T.bloom.push(makeRT(bw, bh)); if (i < q.mips - 1) T.up.push(makeRT(bw, bh)); }
      P.uOutSize.value.set(outW, outH, 1 / outW, 1 / outH);
    }
    if (!T.e) T.e = [0, 1].map(() => makeRT(1, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter })); T.q = q;
    Object.assign(E.stats, { width: outW, height: outH, bufferWidth: w, bufferHeight: h, scale });
  }
  E.setSize = (w, h, dpr = 1) => { cssW = w; cssH = h; E.fixedSize = true; size(Math.round(w * dpr), Math.round(h * dpr)); };
  function size(w, h) { w = Math.max(16, w); h = Math.max(16, h); if (w === outW && h === outH) return; outW = w; outH = h; renderer.setPixelRatio(1); renderer.setSize(w, h, false); alloc(); }
  E.resize = () => { E.fixedSize = false; cssW = canvas.clientWidth || innerWidth; cssH = canvas.clientHeight || innerHeight; const d = Math.min(devicePixelRatio || 1, q.dpr, Math.sqrt(q.mp * 1e6 / (cssW * cssH))); size(Math.round(cssW * d), Math.round(cssH * d)); };
  function grids() { if (gi) { gi.dispose(); gi = null; } if (q.gi) { gi = createBounce({ renderer, reversed, shared, getSky: () => E.sky, rays: q.gi }); Object.assign(shared, gi.uniforms); } E.bounce = gi; }
  function defs() {
    for (const k in uniforms.defines) delete uniforms.defines[k];
    Object.assign(uniforms.defines, { NIB_CASCADES: shadows.cascades, NIB_TAPS: q.taps }, q.pcss ? { NIB_PCSS: 1 } : {}, q.taa ? (q.film ? {} : { NIB_BIAS: (q.scale * 0.9).toFixed(2) }) : { NIB_STILL: 1 }, q.fewTaps === false ? { NIB_FULLTAPS: 1 } : {}, q.film ? { NIB_FILM: 1 } : {}, light?.active ? { NIB_BAKE: 1 } : gi ? { NIB_GI: 1 } : {}); refreshMaterials(uniforms); mSun?.dispose(); mSun = null;
  }
  function passes() { [mLens, mShut, mAO, mBounce].forEach((m) => m?.dispose()); mLens = mShut = mAO = mBounce = null; mAO = makePass('ao', G.aoFrag, P, { AO_N: q.film || q.fineAO ? 24 : 12 }); if (q.bounce || q.contact) mBounce = makePass('bounce', G.bounceFrag, { ...P, uSH: shared.uSH, uKeyDir: shared.uKeyDir }, { BOUNCE: q.bounce || 0 }); if (q.dof) mLens = makePass('lens-dof', G.lensFrag, P, { DOF: q.dof }); if (q.blur) mShut = makePass('shutter', G.shutterFrag, P, { BLUR: q.blur }); }
  E.setQuality = (id) => {
    if (!QUALITY[id]) return; q = level(id); E.quality = id; scale = 1;
    E.sky?.setFine?.(!!q.film); if (shadows) { shadows.setQuality(id); clouds.setQuality(id); clouds.tune(true); } else E.setSky(sky || (own = createSky()));
    light?.setBudget(q.light ?? {}); grids(); defs(); passes(); keep = false; if (E.fixedSize || !outW) alloc(); else E.resize();
  };
  // Switch single parts of the picture live, to time them. Only the keys given change; tune(null) goes back to the level's own settings; returns what is in force.
  // msaa 0|2|4 · ao true|false · taps (soft shadow samples) · pcss true|false · clouds true|false|size 0.1..1 · dof, blur: samples, 0 = off · bloom true|false (off holds the exposure)
  // contact true|false: the last centimetres of sun shadow · for the lens set E.lensLook = { glare: 0, star: 0, ghosts: 0, bloom: 0, grain: 0, soft: 0 }, null = back to look.js
  // scale 0.4..1: size of the drawing buffer against the picture (set E.dynamic = false, or it moves on by itself)
  // fewTaps: spend all shadow samples only on shadow edges · order: draw front to back, land last · motion: the machine's own motion picture
  E.tune = (o = {}) => {
    const base = QUALITY[E.quality], was = q; if (o === null) { q = { ...base }; o = { clouds: true }; } else { q = { ...q }; for (const k of ['msaa', 'ao', 'taps', 'pcss', 'dof', 'blur', 'bloom', 'fewTaps', 'order', 'motion', 'contact']) if (o[k] !== undefined) q[k] = o[k] === true && typeof base[k] === 'number' ? base[k] : o[k] === false && typeof base[k] === 'number' ? 0 : o[k]; }
    q.taps = Math.max(1, q.taps | 0); if (o.clouds !== undefined) { if (o.clouds === true) clouds.setQuality(E.quality); clouds.tune(o.clouds); q.clouds = o.clouds; }
    if (was.taps !== q.taps || was.pcss !== q.pcss || was.fewTaps !== q.fewTaps) defs(); if (was.dof !== q.dof || was.blur !== q.blur || was.contact !== q.contact) passes(); if (o.size) { q.scale = clamp(o.size, 0.5, 1); defs(); } if (o.scale) scale = clamp(o.scale, 0.4, 1); alloc();
    return { scale, msaa: q.msaa, ao: q.ao, taps: q.taps, pcss: q.pcss, clouds: q.clouds ?? true, dof: q.dof, blur: q.blur, bloom: q.bloom ?? true, fewTaps: q.fewTaps ?? true, order: q.order ?? true, motion: q.motion ?? true, contact: !!(q.contact || q.bounce) };
  };
  // Nearly every material of the town cuts holes, which stops the chip from sorting out hidden surfaces by itself: draw near things first whatever their material, and the wide land last.
  const far = (i) => { const b = i.geometry.boundingSphere, r = b ? b.radius : 0; return r > 1500 ? 1e9 + i.z : i.z; }, nearFirst = (a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || far(a) - far(b) || a.material.id - b.material.id || a.id - b.id;

  // ---- film controls
  // focalMm, sensorMm (long side of the picture), fstop, focusM, exposureEV (stops from the standard exposure for this sun; leave out to let the meter decide), lens, grain 0..1, bloom 0..1, flat, vignette
  E.setFilm = (o) => { if (!o) { film = null; applyLens(); return; } const l = film?.lens; film = { sensorMm: 36, focalMm: 35, lens: 'spherical', ...(film || {}), ...o }; applyLens(); if (l !== film.lens) alloc(); };
  Object.defineProperty(E, 'film', { get: () => film });
  // forget the past (cut, teleport, start of a take). While filming the clock goes back too, so the same calls give the same pixels
  E.resetHistory = () => { keep = seen = false; subStep = 0; seq = 0; clouds.reset(); shadows.refresh(); E.expoReset = true; if (film) E.setClock(E.clockStart ?? 0); };
  E.setClock = (t) => { E.time = t; clouds.time = t; };
  E.nominalExposure = () => { const s = E.sky; return exposure(s.skyIrradiance.toArray(), s.keyColor.toArray(), s.keyDir.y); };

  // ---- timing. One query spans a whole frame, now and then. Queries per pass overlap on tile-based chips (Apple, phones), so their sum means nothing:
  // E.profile = true fills stats.passes for comparing passes with each other, and no more. A frame time longer than the frames really take is thrown away.
  const names = [], pending = []; let turn = 0, open = false;
  E.profile = false; E.stats.gpuMs = null;                       // null = not known on this chip
  function timed(name, f) {
    if (!timer || still || !E.profile || open) return f(); let i = names.indexOf(name); if (i < 0) { names.push(name); i = names.length - 1; }
    if (i !== turn % names.length || pending.length > 8) return f(); const id = gl.createQuery(); gl.beginQuery(timer.TIME_ELAPSED_EXT, id); f(); gl.endQuery(timer.TIME_ELAPSED_EXT); pending.push([name, id]);
  }
  function beginFrame() { if (timer && !still && !E.profile && !accum && turn % 15 === 0 && pending.length < 3) { const id = gl.createQuery(); gl.beginQuery(timer.TIME_ELAPSED_EXT, id); pending.push(['', id]); open = true; } }
  function endFrame() { if (open) { gl.endQuery(timer.TIME_ELAPSED_EXT); open = false; } }
  function collect() {
    while (pending.length && gl.getQueryParameter(pending[0][1], gl.QUERY_RESULT_AVAILABLE)) {
      const [n, id] = pending.shift(); if (!gl.getParameter(timer.GPU_DISJOINT_EXT)) {
        const ms = gl.getQueryParameter(id, gl.QUERY_RESULT) / 1e6, p = E.stats.passes;
        if (n) p[n] = p[n] === undefined ? ms : p[n] * 0.8 + ms * 0.2; else E.stats.gpuMs = ms > 0 && ms < E.stats.frameMs * 1.15 ? (E.stats.gpuMs ? E.stats.gpuMs * 0.7 + ms * 0.3 : ms) : null;
      } gl.deleteQuery(id);
    } turn++;
  }
  // Resolution follows the time between frames, the one number that is true everywhere. A step down that does not help is taken back (then the load is geometry, not pixels);
  // a step up that costs frames is taken back and tried again later and later.
  let slow = 0, wait = 0, tried = null, hold = 0, upHold = 3000;
  let fps = 60; Object.defineProperty(E, 'targetFps', { get: () => fps, set: (v) => { v = clamp(+v || 60, 10, 240); if (v === fps) return; fps = v; slow = wait = hold = 0; tried = null; upHold = 3000; if (scale !== 1) { scale = 1; alloc(); } } });      // the page's own cadence; the scaler keeps to it
  function adapt(ms) {
    if (!q.dyn || !E.dynamic || film || accum || still || ms > 250) return; slow = slow ? slow + (ms - slow) * 0.06 : ms; wait += ms; hold -= ms; if (wait < 800) return; wait = 0;
    const set = (v) => { scale = clamp(Math.round(v * 10) / 10, q.min, 1); alloc(); }, period = 1000 / fps, late = slow > period * 1.11;
    if (tried) { const t = tried; tried = null; if (t.dir < 0 && slow > t.was * 0.95) { set(scale + 0.1); hold = 20000; return; } if (t.dir > 0) { if (late) { set(scale - 0.1); upHold = Math.min(upHold * 2, 120000); hold = upHold; return; } upHold = 3000; } }
    if (hold > 0) return;
    if (late && scale > q.min) { tried = { dir: -1, was: slow }; set(scale - (slow > period * 1.3 ? 0.2 : 0.1)); }      // far behind: a bigger step at once, so that it is over sooner
    else if (slow < period * 1.045 && scale < 1) { tried = { dir: 1, was: slow }; set(scale + 0.1); }
  }

  // ---- one frame
  const eye = new M4(), eyeInv = new M4(), prevView = new M4(), prevMach = new M4(), baseP = new M4(), tmp = new M4(), tmp2 = new M4(), viewer = { position: new V3(), matrixWorld: new M4(), matrixWorldInverse: new M4() }, jitT = new V2(), machPos = new V3(), side = new V3(), upv = new V3(); let lastWall = 0, findIn = 0;
  const ofMover = (o) => { if (movers.size) for (; o; o = o.parent) if (movers.has(o)) return true; return false; };
  function findMachine() { let hit = null; scene.traverse((o) => { if (hit || !o.isMesh) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (m?.userData?.nib?.machine && !ofMover(o)) hit = o; }); while (hit && hit.parent && hit.parent !== scene) hit = hit.parent; E.machine = hit; }

  // the machine's own movement: new pose against the pose of the last frame, as a step on the lens plane
  const olds = new Map(), motU = { uMotNow: u(new M4()), uMotThen: u(new M4()) }, was = (t) => { let o = olds.get(t); if (!o) { const c = new THREE.DataTexture(t.image.data.slice(), t.image.width, t.image.height, t.format, t.type); c.minFilter = c.magFilter = THREE.NearestFilter; c.needsUpdate = true; olds.set(t, o = u(c)); } return o; }, blank = new THREE.DataTexture(new Uint8Array(4), 1, 1); blank.needsUpdate = true;
  const swap = [];
  function motion(mach, on) {
    P.uMotion.value = blank; if (!on) return; let clean = false;
    const one = (root, then) => {
      swap.length = 0; let any = false; root.traverse((o) => { if (!o.isMesh || (root === mach && ofMover(o))) return; const m = Array.isArray(o.material) ? null : motionMaterialFor(o.material, uniforms, motU, was); swap.push(o, o.material, o.visible); if (m) { o.material = m; if (o.visible && o.count !== 0 && o.geometry.instanceCount !== 0) any = true; } else o.visible = false; });
      if (any) {
        if (!T.mot) T.mot = makeRT(bufW, bufH, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, name: 'motion' });
        motU.uMotNow.value.copy(eyeInv).multiply(root.matrixWorld); motU.uMotThen.value.copy(prevView).multiply(then); renderer.setRenderTarget(T.mot); if (!clean) { renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false); clean = true; } renderer.render(root, camera); P.uMotion.value = T.mot.texture;
      }
      for (let i = 0; i < swap.length; i += 3) { swap[i].material = swap[i + 1]; swap[i].visible = swap[i + 2]; }
    };
    if (mach) one(mach, prevMach); for (const [o, then] of movers) if (shown(o)) one(o, then);
  }
  const shown = (o) => { for (; o; o = o.parent) { if (!o.visible) return false; if (o === scene) return true; } return false; };
  // Call once behind the loading screen, after everything stands in the scene and the camera is in place: builds all shaders side by side, puts the light near the eye on the card
  // and draws two pictures, so that the first seconds of flight do not stop for it. Returns what it cost.
  // shaders that were still built after warm(), by the name of their material: [name, clock, kind]. Each one is a possible stop in flight
  let told = null;
  function lateOnes() {
    const all = renderer.info.programs; if (!told || all.length === told.size) return; const fresh = new Set(all.filter((p) => !told.has(p))); told = new Set(all); if (!fresh.size) return; const own = new Map();
    const look = (m, o) => { const l = renderer.properties.get(m).programs; if (l) for (const p of l.values()) if (fresh.has(p) && !own.has(p)) own.set(p, (m.name || m.type) + (o ? ` (${o.isInstancedMesh ? 'instanced' + (o.instanceColor ? ' coloured' : '') : o.type}: ${Object.entries(o.geometry.attributes).map(([k, a]) => k + a.itemSize).join(' ')})` : '')); };
    scene.traverse((o) => { if (o.isMesh) for (const m of [o.material, o.customDepthMaterial].flat()) if (m) { look(m, o); if (m.userData.nibDepth) look(m.userData.nibDepth, o); } }); for (const w of uniforms.materials) { const m = w.deref(); if (m) look(m); }
    for (const p of fresh) E.stats.late.push([own.get(p) ?? '?', +E.time.toFixed(2), p.name]);
  }
  // E.standIns, set by the world: () => [materials] that come into view only later (things in the street, windows, grass). Each is built here on a mesh that is never drawn.
  E.standIns = null;
  // Looking for stops: E.probe(150) notes in stats.spikes every picture that came more than 150 ms after the last one, with what was sent to the card since: megabytes and milliseconds of buffers and textures,
  // new meshes, textures and shaders, and how long render() itself took. E.probe(0) ends it. Costs nothing when off.
  let stops = null;
  E.probe = (ms = 150) => {
    if (stops) { for (const k in stops.was) delete gl[k]; stops = null; } if (!(ms > 0)) return; const c = { ms, was: {}, buf: 0, bufMs: 0, tex: 0, texMs: 0, sub: 0, subMs: 0, link: 0, geo: 0, img: 0, prog: 0, last: 0, cpu: 0 }; stops = c; E.stats.spikes = [];
    const size = (a) => { for (let i = a.length; i--;) { const v = a[i]; if (ArrayBuffer.isView(v) || v instanceof ArrayBuffer) return v.byteLength; if (v && v.width) return v.width * v.height * 4; } return 0; }, wrap = (k, n) => { const f = gl[k]; c.was[k] = f; gl[k] = function (...a) { const t = performance.now(), o = f.apply(gl, a); c[n] += size(a) / 1e6; c[n + 'Ms'] += performance.now() - t; return o; }; };
    for (const [k, n] of [['bufferData', 'buf'], ['bufferSubData', 'buf'], ['texImage2D', 'tex'], ['texImage3D', 'tex'], ['texSubImage2D', 'sub'], ['texSubImage3D', 'sub'], ['compressedTexSubImage2D', 'sub'], ['compressedTexSubImage3D', 'sub'], ['getProgramParameter', 'link']]) wrap(k, n); c.linkMs = 0;
  };
  function probed(now) {
    const c = stops, i = renderer.info, one = (x) => +x.toFixed(1); if (c.last && now - c.last > c.ms) E.stats.spikes.push({ clock: +E.time.toFixed(2), ms: Math.round(now - c.last), render: Math.round(c.cpu), buffersMB: one(c.buf), buffersMs: one(c.bufMs), texturesMB: one(c.tex + c.sub), texturesMs: one(c.texMs + c.subMs), shadersMs: one(c.linkMs), meshes: i.memory.geometries - c.geo, textures: i.memory.textures - c.img, shaders: i.programs.length - c.prog, shadowCalls: E.stats.shadowCalls });
    c.last = now; for (const k of ['buf', 'bufMs', 'tex', 'texMs', 'sub', 'subMs', 'link', 'linkMs', 'cpu']) c[k] = 0; c.geo = i.memory.geometries; c.img = i.memory.textures; c.prog = i.programs.length;
  }
  const spare = () => { const g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 4], ['aSway', 4]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * 3), n)); return g; };
  E.warm = async (at = null) => {
    const t0 = performance.now(), count = () => renderer.info.programs.length, n0 = count(); if (lightOpens) { await lightOpens; await new Promise((k) => setTimeout(k)); } if (!outW) E.resize(); scene.updateMatrixWorld(); const t1 = performance.now(), back = renderer.getRenderTarget();
    const g = spare(), extra = new THREE.Group(); for (const m of new Set(E.standIns?.() ?? [])) { if (!m?.isMaterial) continue; const o = new THREE.Mesh(g, m); o.castShadow = true; extra.add(o); } extra.visible = false; scene.add(extra);
    // phones: a few surfaces at a time, each finished before the next, so that the chip's compiler never holds them all at once
    const few = async () => { const seen = new Set(), L = []; scene.traverse((o) => { if (!o.isMesh) return; const k = (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m?.uuid).join() + (o.isInstancedMesh ? 'i' + !!o.instanceColor : '') + Object.keys(o.geometry.attributes).sort().join(); if (!seen.has(k)) { seen.add(k); L.push(o); } }); for (let i = 0; i < L.length; i += 3) { renderer.setRenderTarget(T.hdr); const p = L.slice(i, i + 3).map((o) => renderer.compileAsync(new Proxy(o, { get: (t, n) => (n === 'traverse' ? (f) => f(t) : n === 'traverseVisible' ? () => {} : Reflect.get(t, n, t)) }), camera, scene)); renderer.setRenderTarget(back); await Promise.all(p); E.onBuilt?.(Math.min(1, (i + 3) / L.length)); } };
    const build = () => { if (q.few) return few(); renderer.setRenderTarget(T.hdr); const p = renderer.compileAsync(scene, camera); renderer.setRenderTarget(back); return p; }, own = [], jobs = [q.few ? await few() : build()];
    scene.traverse((o) => { if (o.isMesh && o.castShadow) own.push(o, o.material, o.customDepthMaterial || (Array.isArray(o.material) ? o.material.map((m) => depthMaterialFor(m, uniforms)) : depthMaterialFor(o.material, uniforms))); });
    for (let i = 0; i < own.length; i += 3) own[i].material = own[i + 2]; try { jobs.push(q.few ? await few() : build()); } finally { for (let i = 0; i < own.length; i += 3) own[i].material = own[i + 1]; scene.remove(extra); }
    await Promise.all(jobs); const t2 = performance.now(), n1 = count(); if (light) await light.wait(at ?? camera.getWorldPosition(new V3()), true); const t3 = performance.now(), time = E.time; E.render(1 / 24); E.render(1 / 24); E.time = clouds.time = time; E.resetHistory(); gl.finish(); lastWall = 0; told = new Set(renderer.info.programs); E.stats.late = [];
    return (E.stats.warm = { before: n0, scene: n1 - n0, rest: count() - n1, planMs: Math.round(t1 - t0), buildMs: Math.round(t2 - t1), lightMs: Math.round(t3 - t2), drawMs: Math.round(performance.now() - t3) });
  };
  // Open flames: a list of [x, y, z, strength] (1 = an oil lamp or a small torch, 4 = an iron basket of burning pine). They burn from dusk to dawn; the nearest twelve light what stands round them.
  // The flame itself belongs to whoever places it. Farther ones fade out before another takes their place, so nothing jumps.
  let lamps = []; const lampU = shared.uLamps.value;
  E.setLamps = (l) => { lamps = (l ?? []).map(([x, y, z, p = 1]) => ({ x, y, z, p, d: 0 })); };
  function light_(at) {
    const on = clamp((2 - (E.sky?.sunEl ?? 90)) / 4, 0, 1); if (!lamps.length || !(on > 0)) { shared.uLampN.value = 0; return; }
    for (const l of lamps) l.d = Math.hypot(l.x - at.x, l.y - at.y, l.z - at.z); const near = lamps.filter((l) => l.d < 260).sort((a, b) => a.d - b.d), end = Math.min(260, near[12]?.d ?? 260); let n = 0;
    for (const l of near.slice(0, 12)) lampU[n++].set(l.x, l.y, l.z, l.p * LOOK.lamp * on * clamp((end - l.d) / (end * 0.25), 0, 1)); shared.uLampN.value = n; shared.uLampC.value.w = E.time;
  }
  E.render = (dt = 0) => {
    const wall = performance.now(); if (lastWall && !accum) { E.stats.frameMs += ((wall - lastWall) - E.stats.frameMs) * 0.1; adapt(wall - lastWall); } lastWall = wall;      // statistics and live resolution only
    lateOnes(); if (stops) probed(wall);
    if (!outW) E.resize(); renderer.info.reset(); if (timer && !still) collect();
    E.time += dt; E.frame++; const s = E.sky, sub = accum ? accum.n : seq++, taa = q.taa && !accum;
    // where the shutter opens: sub-pixel shift, and when filming a point on the lens
    let jx = 0, jy = 0; const jit = E.jitter; if (Array.isArray(jit)) [jx, jy] = jit; else if (jit !== false && accum) { jx = (0.5 + (sub + 1) * 0.7548776662) % 1 - 0.5; jy = (0.5 + (sub + 1) * 0.5698402910) % 1 - 0.5; } else if (jit !== false && taa) { const i = (accum ? sub : sub % 32) + 1; jx = halton(i, 2) - 0.5; jy = halton(i, 3) - 0.5; }
    P.uJit.value.set(jx, jy); shared.uFrameJit.value.set((sub % 64) * 5.588238, (sub % 64) * 3.12397, sub, E.time);
    beginFrame(); applyLens(); if (camera.parent !== scene) camera.updateWorldMatrix(true, false);
    baseP.copy(camera.projectionMatrix); const F = film, I = E.focusAt && (F ? F.lens === 'gopro' : wide) ? E.focusAt : null, ap = I ? I.aperture : F && F.lens !== 'gopro' && F.fstop && F.focusM ? F.focalMm / 1000 / F.fstop : (!F && !wide && E.lens === 'chase' && E.chaseFocus ? focal / 1000 / (E.chaseStop ?? 8) : 0), focus = I ? I.m : F?.focusM ?? E.chaseFocus ?? 10;      // focusAt { m, aperture }: the pilot's eyes, set by the flight cameras
    const keepPos = camera.position.clone(); let shx = 0, shy = 0; camera.updateMatrixWorld(true); eye.copy(camera.matrixWorld); eyeInv.copy(eye).invert();
    if (accum && ap > 0) {                                                         // true lens blur: each sub-frame looks through another point of the aperture, turned about the plane of focus
      const a = 2 * Math.PI * ((sub * 0.7548776662466927 + 0.31) % 1), r = Math.sqrt((sub * 0.5698402909980532 + 0.5) % 1) * ap * 0.5, ox = Math.cos(a) * r * (F.lens === 'anamorphic' ? 0.55 : 1), oy = Math.sin(a) * r;
      camera.updateMatrixWorld(true); side.setFromMatrixColumn(camera.matrixWorld, 0); upv.setFromMatrixColumn(camera.matrixWorld, 1); camera.position.addScaledVector(side, ox).addScaledVector(upv, oy); shx = ox / (focus * lensB.x); shy = oy / (focus * lensB.y);
    }
    camera.projectionMatrix.elements[8] -= 2 * jx / bufW + shx; camera.projectionMatrix.elements[9] -= 2 * jy / bufH + shy; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    scene.updateMatrixWorld(); scene.matrixWorldAutoUpdate = false; camera.matrixWorldAutoUpdate = false; camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
    if (!E.machine && findIn-- <= 0) { findMachine(); findIn = 90; } const mach = E.machine; if (mach) machPos.setFromMatrixPosition(mach.matrixWorld);
    viewer.position.setFromMatrixPosition(camera.matrixWorld); viewer.matrixWorld.copy(camera.matrixWorld); viewer.matrixWorldInverse.copy(camera.matrixWorldInverse);
    light_(viewer.position); const pxTan = 2 * lensB.y / bufH; shared.uPixelTan.value = Math.max(pxTan, 2 * lensO.y / outH); skyU.uSpread.value = pxTan; skyU.uRes.value.set(bufW, bufH); skyU.uInvP.value.copy(camera.projectionMatrixInverse); P.uDepthP.value.set(near, FAR, reversed ? 1 : 2, 0);

    timed('sky', () => { s.renderTables(renderer, viewer); if (s.version !== seenSky) { const n = E.nominalExposure(); if (seenSky >= 0 && Math.abs(Math.log2(n / seenNom)) > 0.3) { keep = false; clouds.reset(); shadows.refresh(); E.expoReset = true; } seenSky = s.version; seenNom = n; }      // a jump in time of day: start clean, or the meter and the clouds drag the old light along
      clouds.render(viewer, lensB, jitT.set((-2 * jx / bufW - shx) * lensB.x, (-2 * jy / bufH - shy) * lensB.y), bufW, bufH, dt, accum); }); skyU.uClouds.value = clouds.view.value;
    timed('shadows', () => { shadows.groundAt = E.groundAt; shadows.render(scene, camera, mach, uniforms, !!accum || !!film, !!accum && accum.n > 0); }); E.stats.shadowCalls = shadows.calls;
    if (light) { light.setTime(s.time); light.update(viewer.position, accum && accum.n > 0 ? 0 : dt); }
    if (gi && !light?.active && (accum ? accum.n === 0 : !gi.ready || E.frame % 24 === 0)) timed('grids', () => gi.update(scene, camera, mach, uniforms, shadows, clamp((F?.focalMm ?? 35) / 50 * 330, 330, 900)));
    timed('scene', () => { renderer.setOpaqueSort(q.order === false ? null : nearFirst); renderer.setRenderTarget(T.hdr); renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false); renderer.render(scene, camera); renderer.setOpaqueSort(null); });
    timed('motion', () => motion(mach, q.motion !== false && seen && (keep || !!accum) && dt > 0 && (taa || !!T.mb)));
    const nom = E.nominalExposure(); P.uEx.value = nom;
    if (q.ao) timed('ao', () => { P.uTexel.value.set(1 / T.ao.width, 1 / T.ao.height); runPass(renderer, mAO, T.ao); P.uTex.value = T.ao.texture; runPass(renderer, mAOb, T.aoB); }); P.uAOk.value = q.ao ? 0.85 : 0;
    if (T.gi && q.ao) timed('bounce', () => { P.uCamWorld.value.copy(camera.matrixWorld); runPass(renderer, mBounce, T.gi); P.uBounce.value = T.gi.texture; });

    // motion since the last frame, camera space to camera space
    P.uReproj.value.multiplyMatrices(prevView, eye);
    if (mach) { tmp2.copy(mach.matrixWorld).invert(); P.uReprojM.value.copy(prevView).multiply(prevMach).multiply(tmp2).multiply(eye); } else P.uReprojM.value.copy(P.uReproj.value);
    let out; const o = hist; hist = taa ? 1 - hist : 0;
    timed('resolve', () => { P.uSharpK.value = taa ? 3.3 : accum ? 4.4 : 3.2; P.uKeep.value = keep && taa ? 0.93 : 0; for (let i = softs.length - 1; i >= 0; i--) if ((softs[i].t += dt) > 0.9) softs.splice(i, 1); P.uSoftN.value = softs.length; softs.forEach((s, i) => { const k = 1 - clamp((s.t - 0.5) / 0.4, 0, 1); sv.copy(s.p).applyMatrix4(eyeInv); P.uSoft.value[i].set(sv.x, sv.y, sv.z, s.r); P.uSoftK.value[i].set(0.9 * k, k); }); if (taa) P.uHist.value = T.h[o].texture; runPass(renderer, taa ? (T.gi && q.ao ? mTaaB : mTaa) : T.gi && q.ao ? mResB : mRes, T.h[hist]); }); out = T.h[hist];
    // depth of field: full circle in live view, only the gaps between lens points when filming
    let dof = q.dof && ap > 0 && (I || !q.nearOnly); const blur = T.mb && seen && dt > 0 && E.shutter > 0 && (accum || (!F && keep));
    if (dof) { const k = accum ? 1.35 / Math.sqrt(accum.samples) : 1, px = ap * 0.5 / lensO.y * k, max = I ? Math.min(outH * 0.056, 120) : Math.min(outH * 0.05, 64); P.uDof.value.set(focus, px, F?.lens === 'anamorphic' ? 0.55 : 1, max); if (px * (1 / (I ? Math.min(focus, .2) : focus)) * outH * 0.5 < (accum ? 0.4 : F ? 0.35 : 0.7)) dof = false; }      // a blur nobody can see is not worth a pass
    if (dof) timed('lens', () => { P.uTex.value = out.texture; runPass(renderer, mLens, T.lens); out = T.lens; });
    if (blur) timed('shutter', () => {                                               // 180 degrees: open for half a frame of the film cadence, whatever this frame took
      if (accum && accum.n > 0) subStep = dt; const open = accum ? (accum.n > 0 ? dt : subStep || dt / accum.samples) : E.shutter * (E.sky.sunEl > 0 ? 0.5 : 1) / (E.targetFps * dt) * dt;      // while filming every moment is smeared over its own share of the shutter, so the moments join up
      P.uBlur.value.set(clamp(open / dt, 0, 1), outH * 0.045); P.uTexel.value.set(32 / outW, 32 / outH); runPass(renderer, mVel, T.vel); P.uVel.value = T.vel.texture; runPass(renderer, mVelT, T.vt); P.uTex.value = T.vt.texture; runPass(renderer, mVelN, T.vn);
      P.uTile.value = T.vn.texture; P.uTex.value = out.texture; runPass(renderer, mShut, T.mb); out = T.mb;
    });
    prevView.copy(eyeInv); seen = true; if (mach) prevMach.copy(mach.matrixWorld); for (const [o, m] of movers) m.copy(o.matrixWorld); for (const [t, o] of olds) { o.value.image.data.set(t.image.data); o.value.needsUpdate = true; } keep = true; T.out = out;

    camera.position.copy(keepPos); camera.projectionMatrix.copy(baseP); camera.projectionMatrixInverse.copy(baseP).invert(); scene.matrixWorldAutoUpdate = true; camera.matrixWorldAutoUpdate = true;
    if (!accum) develop(out, dt, null);
    endFrame(); renderer.setRenderTarget(null); E.stats.calls = renderer.info.render.calls; E.stats.triangles = renderer.info.render.triangles; E.stats.cpuMs += ((performance.now() - wall) - E.stats.cpuMs) * 0.1; if (stops) stops.cpu = performance.now() - wall;
  };

  // ---- from linear light to a picture. target null = the canvas
  function develop(src, dt, target) {
    const F = film, flat = !!F?.flat, s = E.sky, p = s.preset, noBloom = q.bloom === false, G0 = LOOK.lens[F ? 'film' : wide ? 'gopro' : 'chase'], wideFilm = F?.lens === 'gopro', L = E.look = {}; for (const k in G0) L[k] = F?.[k] ?? E.lensLook?.[k] ?? (flat ? 0 : wideFilm ? LOOK.lens.gopro[k] : G0[k]);
    const bl = noBloom ? 0 : L.bloom * 0.075, ev = (F?.exposureEV ?? 0) + (E.exposure.ev || 0) + p.ev, nom = E.nominalExposure(), ex = nom * Math.pow(2, ev);
    timed('bloom', () => {
      if (bl <= 0 && L.halation <= 0 && (noBloom || F?.exposureEV !== undefined)) return;
      let from = src; for (let i = 0; i < T.bloom.length; i++) { P.uTex.value = from.texture; P.uTexel.value.set(1 / from.width, 1 / from.height); P.uFirst.value = i === 0 ? 260 / nom : 0; runPass(renderer, mDown, T.bloom[i]); from = T.bloom[i]; }
      if (bl > 0) for (let i = T.up.length - 1; i >= 0; i--) { const last = i === T.up.length - 1, t = last ? T.bloom[i + 1] : T.up[i + 1]; P.uTex.value = t.texture; P.uPrev.value = T.bloom[i].texture; P.uTexel.value.set(1 / t.width, 1 / t.height); P.uThr.value = 1.5 / ex; P.uMix.value.set(0.66, 1, 1, last ? 1 : 0); runPass(renderer, mUp, T.up[i]); }
    });
    P.uBloom.value = T.up[0].texture; sunSeen(L, flat, dt, !!target || !!F);
    if (F?.exposureEV !== undefined) P.uManual.value.x = ex;
    else {
      P.uManual.value.x = 0; if (noBloom && T.eOk) return finish(); T.ei = 1 - (T.ei ?? 0); if (E.expoReset || !T.eOk) { P.uRate.value.set(1, 1); E.expoReset = false; T.eOk = true; } else P.uRate.value.set(1 - Math.exp(-dt / LOOK.meter.up), 1 - Math.exp(-dt / LOOK.meter.down));
      P.uTex.value = T.bloom[Math.min(3, T.bloom.length - 1)].texture; P.uPrevE.value = T.e[1 - T.ei].texture; P.uMeter.value.set(nom, ev, 2.6 * (1 - clamp((s.keyDir.y - 0.2) / 0.4, 0, 1)), 0); runPass(renderer, mMeter, T.e[T.ei]); P.uExpo.value = T.e[T.ei].texture;
    }
    finish();
    function finish() {
    const C = LOOK.curve, con = C.contrast * (p.con ?? 1); P.uGrade.value.set(con, p.sat ?? 1, C.half * Math.pow(0.3, con - 1.50), C.white);      // hard sun, hard film: the curve turns about the middle of the picture
    P.uWB.value.fromArray(gains(p)); const toe = p.toe ?? 0; P.uShadeTint.value.set(1 + 0.05 * toe, 1, 1 - 0.17 * toe); P.uShadeSat.value = p.shade ?? 0.6;      // the camera's white balance, for the flat recording too
    P.uFilm.value.set(bl, L.grain, L.vignette, L.fringe); P.uManual.value.y = flat ? 1 : 0; P.uManual.value.z = target ? 1 : 0; P.uManual.value.w = L.soft;
    P.uSharp.value = flat ? 0 : q.taa ? Math.min(1.5, 0.6 * Math.pow(q.scale * scale, -1.7)) : 0.25; P.uSeed.value = still || F ? (E.frame % 97) / 97 : (E.frame * 0.618034) % 1; P.uFade.value = E.fade; if (F) P.uSeed.value = ((E.shotFrame ?? Math.round(E.time * 48)) * 0.618034) % 1;
    P.uFarSoft.value.z = F ? 0 : 0.85;
    P.uShake.value.set(wide && !F ? E.vibration.x / outW : 0, wide && !F ? E.vibration.y / outH : 0, E.vibrationHz * 0.02 * 6.283, E.time * E.vibrationHz * 6.283);
    P.uHalo.value = bl > 0 ? L.halation : 0; P.uHaloTex.value = T.bloom[1].texture; P.uTex.value = src.texture; timed('film', () => runPass(renderer, mFinal, target));
    }
  }
  // Where the sun stands for the lens, and how much of its disc the camera sees past roofs, wing and cloud: from the picture itself while it is in it, from the shadow maps when it is just outside.
  let sunN = 0; const sv = new V3(), sc = new V3();
  function sunSeen(L, flat, dt, film) {
    const s = E.sky, S = P.uSunV.value; if (!T.sun) T.sun = [0, 1].map(() => makeRT(1, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }));
    sv.copy(s.keyDir).transformDirection(eyeInv); S.set(sv.x, sv.y, sv.z, 0); let out = 9;
    if (sv.z < -0.05) { const x = sv.x / -sv.z, y = sv.y / -sv.z; sc.set(clamp(x, -lensO.x, lensO.x), clamp(y, -lensO.y, lensO.y), -1).normalize(); out = Math.acos(clamp(sc.dot(sv), -1, 1)); }      // radians outside the frame
    const near_ = s.sunEl < -1 ? 0 : 1 - clamp(out / 0.32, 0, 1), k = near_ * near_ * (3 - 2 * near_); S.w = k; P.uGlare.value.set(L.glare * k, out > 0.02 ? 0 : L.star, out > 0.02 ? 0 : L.ghosts, 0); P.uSunCol.value.copy(s.keyColor);
    P.uSunVis.value = T.sun[sunN].texture; if (!(k > 0) || L.glare + L.star + L.ghosts <= 0) { P.uGlare.value.set(0, 0, 0, 0); return; }
    if (!mSun || mSun.rev !== uniforms.defines) { mSun?.dispose(); mSun = makePass('sun-seen', G.sunFrag, { ...shared, ...P }, { ...uniforms.defines }); mSun.rev = uniforms.defines; }
    P.uCamPos.value.setFromMatrixPosition(eye); P.uPrevE.value = T.sun[sunN].texture; P.uSunRate.value = film || !(dt > 0) ? 1 : 1 - Math.exp(-dt / 0.10); sunN = 1 - sunN; runPass(renderer, mSun, T.sun[sunN]); P.uSunVis.value = T.sun[sunN].texture;
  }
  let mSun = null;

  // ---- film accumulation
  function dropAccum() { T.sum?.forEach((t) => t.dispose()); T.avg?.dispose(); T.read?.dispose(); T.sum = T.avg = T.read = null; }
  E.accumBegin = ({ samples = 16 } = {}) => {
    if (!outW) E.resize(); if (!T.sum) { const o = { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }; T.sum = [makeRT(outW, outH, o), makeRT(outW, outH, o)]; T.avg = makeRT(outW, outH, { type: floatLinear ? THREE.FloatType : THREE.HalfFloatType }); T.read = makeRT(outW, outH, o); }
    accum = { n: 0, i: 0, samples }; E.shotFrame = (E.shotFrame ?? -1) + 1;
  };
  E.accumAdd = () => { if (!accum) throw new Error('accumBegin first'); const t = T.sum[1 - accum.i]; P.uTex.value = T.out.texture; P.uSum.value = T.sum[accum.i].texture; P.uK.value.set(E.nominalExposure() * Math.pow(2, (film?.exposureEV ?? 0) + E.sky.preset.ev), accum.n ? 1 : 0); runPass(renderer, mAdd, t); accum.i = 1 - accum.i; accum.n++; renderer.setRenderTarget(null); };
  async function pixels(src, dt) {
    develop(src, dt, T.read); const w = outW, h = outH, f = new Float32Array(w * h * 4); await renderer.readRenderTargetPixelsAsync(T.read, 0, 0, w, h, f);
    const data = new Uint16Array(w * h * 4); for (let i = 0; i < f.length; i++) { const x = f[i]; data[i] = x <= 0 ? 0 : x >= 1 ? 65535 : x * 65535 + 0.5; } return { data, width: w, height: h };
  }
  // -> { data: Uint16Array RGBA, width, height }, top-left first. flat: ACEScct curve on linear sRGB primaries, exposure applied
  E.accumRead = async () => { if (!accum || !accum.n) throw new Error('nothing accumulated'); P.uTex.value = T.sum[accum.i].texture; P.uK.value.set(-1, 0); runPass(renderer, mAdd, T.avg); accum = null; keep = false; const r = await pixels(T.avg, 0); develop(T.avg, 0, null); renderer.setRenderTarget(null); return r; };
  E.readFrame = async () => { if (!T.read) T.read = makeRT(outW, outH, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); return pixels(T.out, 0); };

  // one clean picture in plain linear light times the standard exposure, rgb, and the distance in front of the camera in a; rows from the bottom up (for src/hill/vista.js)
  E.shotLinear = async (n = 16) => {
    const o = { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }, S = [makeRT(outW, outH, o), makeRT(outW, outH, o)], U = { ...P, uTex: u(null), uPrevS: u(null), uN: u(0) }, m = makePass('shot-linear', G.DEPTHFN + G.LENSFN + 'uniform sampler2D uTex; uniform sampler2D uPrevS; uniform float uN; uniform float uEx; void main(){ ivec2 p = ivec2(gl_FragCoord.xy); vec3 c = min(max(texelFetch(uTex, p, 0).rgb * uEx, 0.0), vec3(80.0)); vec4 o = texelFetch(uPrevS, p, 0); float z = linZ(texture(uDepth, toBuffer(vUv)).r); outColor = uN < 0.5 ? vec4(c, z) : vec4(o.rgb + c, min(o.a, z)); }', U);
    E.accumBegin({ samples: n }); for (let i = 0; i < n; i++) { E.render(1 / 48 / n); U.uTex.value = T.out.texture; U.uPrevS.value = S[1 - i % 2].texture; U.uN.value = i; P.uEx.value = E.nominalExposure(); runPass(renderer, m, S[i % 2]); accum.n++; } accum = null; keep = false;
    const f = new Float32Array(outW * outH * 4); await renderer.readRenderTargetPixelsAsync(S[(n - 1) % 2], 0, 0, outW, outH, f); renderer.setRenderTarget(null); S.forEach((t) => t.dispose()); m.dispose(); for (let i = 0; i < f.length; i += 4) { f[i] /= n; f[i + 1] /= n; f[i + 2] /= n; } return f;
  };

  // what the meter reads now: {exposure, average, peak} (slow, for checks)
  E.meter = () => { const b = new Float32Array(4), t = T.e[T.ei ?? 0]; renderer.readRenderTargetPixels(t, 0, 0, 1, 1, b); return { exposure: b[0], average: b[1], peak: b[2], nominal: E.nominalExposure() }; };
  // stills for tools/shoot.mjs:  page calls installShoot(engine, step) then sets window.__ready = true.  step(dt) moves the page's own things
  E.installShoot = (step = () => {}) => { window.__canvas = canvas; window.__engine = E; window.__shoot = (n = 1, dt = 0.05) => { for (let i = 0; i < n; i++) { step(dt); E.render(dt); } }; };
  E.dispose = () => { dropAccum(); for (const k of ['h', 'bloom', 'up', 'e']) T[k]?.forEach((t) => t.dispose()); T.hdr?.dispose(); T.lens?.dispose(); T.ao?.dispose(); T.aoB?.dispose(); shadows.dispose(); clouds.dispose(); E.sky.dispose(); renderer.dispose(); };
  E.setQuality(quality); applyLens();
  return E;
}
export function installShoot(engine, step) { engine.installShoot(step); }
