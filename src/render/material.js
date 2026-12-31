// src/render/material.js — makes any three.js MeshStandard/Physical/Lambert-style material use litSurface(), and builds its matching depth variant.
import * as THREE from 'three';
import './common.glsl.js';

const W = /* glsl */`
	vec4 nibWP = vec4(transformed, 1.0);
	#ifdef USE_BATCHING
		nibWP = batchingMatrix * nibWP;
	#endif
	#ifdef USE_INSTANCING
		nibWP = instanceMatrix * nibWP;
	#endif
	nibWP = modelMatrix * nibWP;
`;
const THIN = /* glsl */`
	{ ${W}
	  float nibPx = uPixelTan * distance(nibWP.xyz, cameraPosition) * 0.75; transformed += normalize(objectNormal) * max(0.0, nibPx - NIB_THIN); }
`;
// opts:
//   surface      GLSL that edits `Surface s` just before lighting (vUv, diffuseColor, vNibW, vColor and your own varyings are in scope)
//   fragmentPars / vertexPars   GLSL declarations;  vertex   GLSL after <begin_vertex>: edit `transformed`
//   vertexNormal GLSL after <beginnormal_vertex>: edit `objectNormal`
//   uniforms     {name: {value}} added by reference;  defines {NAME: value}
//   vertexTint   vertex colour is the landmark convention: rgb = tint / 2, a = ambient occlusion
//   trans        [r,g,b] light let through from behind (linen about [0.42,0.36,0.26], leaves [0.10,0.16,0.03])
//   thin         radius in metres of a rope, wire or railing: widened to at least 1.5 px so it never breaks up
//   machine      true for every part of the flying machine and pilot (own motion in the temporal pass, stays sharp in depth of field)
//   spec         reflectance of non-metals at normal incidence (0.04)
export function patchMaterial(mat, opts = {}, uniforms) {
  if (Array.isArray(mat)) { mat.forEach((m) => patchMaterial(m, opts, uniforms)); return mat; }
  if (mat.userData.nib) return mat;
  mat.userData.nib = opts; mat.fog = false; mat.toneMapped = false; mat.dithering = false;
  const own = opts.uniforms || {}, key = 'nib|' + JSON.stringify([opts.surface, opts.fragmentPars, opts.vertexPars, opts.vertex, opts.vertexNormal, opts.defines, !!opts.vertexTint, opts.trans, opts.thin, !!opts.machine, opts.spec]);
  const defs = () => ({ ...uniforms.defines, ...(opts.defines || {}), ...(opts.machine ? { NIB_MACHINE: 1 } : {}), ...(opts.thin ? { NIB_THIN: (+opts.thin).toFixed(5) } : {}) });
  if (mat.transparent) {                                                            // blend colour, leave the data channel in alpha alone
    mat.blending = THREE.CustomBlending; mat.blendSrc = mat.premultipliedAlpha ? THREE.OneFactor : THREE.SrcAlphaFactor; mat.blendDst = THREE.OneMinusSrcAlphaFactor; mat.blendSrcAlpha = THREE.ZeroFactor; mat.blendDstAlpha = THREE.OneFactor;
  }
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = function (sh, r) {
    if (prev && prev !== THREE.Material.prototype.onBeforeCompile) prev.call(this, sh, r);
    Object.assign(sh.uniforms, uniforms.shared, own); sh.defines = Object.assign(sh.defines || {}, defs());
    sh.vertexShader = vertexCode(sh.vertexShader, opts, true);
    let f = sh.fragmentShader; const a = f.search(/#include <lights_(physical|lambert|phong|toon)_fragment>/), b = f.indexOf('#include <dithering_fragment>');
    if (a < 0 || b < 0) throw new Error('patchMaterial: needs a lit three.js material (MeshStandardMaterial), got ' + mat.type);
    const rough = /roughnessmap_fragment/.test(f), t = opts.trans;
    f = f.slice(0, a) + /* glsl */`
	vec3 nibN = normalize((vec4(normal, 0.0) * viewMatrix).xyz), nibG = normalize((vec4(nonPerturbedNormal, 0.0) * viewMatrix).xyz);
	Surface s = nibSurface(vNibW, nibN, cameraPosition);
	s.Ng = nibG; s.albedo = max(diffuseColor.rgb, vec3(0.0)); s.emissive = totalEmissiveRadiance;
	${rough ? 's.rough = roughnessFactor; s.metal = metalnessFactor;' : ''}
	${opts.spec !== undefined ? `s.spec = ${(+opts.spec).toFixed(4)};` : ''}
	#ifdef USE_AOMAP
		s.ao = (texture2D(aoMap, vAoMapUv).r - 1.0) * aoMapIntensity + 1.0;
	#endif
	${opts.vertexTint ? 's.ao *= vColor.a;' : ''}
	${t ? `s.trans = vec3(${t.map((x) => (+x).toFixed(4)).join(',')});` : ''}
	${opts.surface || ''}
	vec4 nibOut = litSurface(s, cameraPosition);
	${mat.transparent ? 'gl_FragColor = vec4(nibOut.rgb, diffuseColor.a);' : 'gl_FragColor = nibOut;'}
` + f.slice(b + '#include <dithering_fragment>'.length);
    if (opts.vertexTint) f = f.replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb * 2.0;');
    f = f.replace('void main() {', 'varying vec3 vNibW;\n#include <nib_pars>\n' + (opts.fragmentPars || '') + '\nvoid main() {');
    sh.fragmentShader = f; mat.userData.shader = sh;
  };
  mat.customProgramCacheKey = () => key + '|' + JSON.stringify(uniforms.defines) + '|' + (mat.transparent ? 1 : 0);
  mat.needsUpdate = true; uniforms.materials.add(new WeakRef(mat)); return mat;
}

// twin that writes where each point of the machine stood in the last frame: the material's own vertex program, run with the new pose and with the old one.
// A pose lives in float DataTextures read with texelFetch(name, ...); was(tex) gives the copy from the last frame.
export function motionMaterialFor(mat, uniforms, M, was) {
  if (mat.userData.nibMotion !== undefined) return mat.userData.nibMotion; const o = mat.userData.nib; if (!o || o.litShader || !o.machine) return (mat.userData.nibMotion = null);
  let pars = o.vertexPars || ''; const U = { ...uniforms.shared, ...(o.uniforms || {}), ...M }, then = [];
  for (const k in o.uniforms || {}) { const t = o.uniforms[k].value; if (!t || !t.isDataTexture || !new RegExp('texelFetch\\(\\s*' + k + '\\b').test(pars)) continue; U[k + 'Was'] = was(t); then.push(k); pars = pars.replace(new RegExp('texelFetch\\(\\s*' + k + '\\s*,((?:[^()]|\\([^()]*\\))*)\\)', 'g'), `(nibThen ? texelFetch(${k}Was,$1) : texelFetch(${k},$1))`); }
  const body = `{ vec3 objectNormal = normal, transformed = position;\n${o.vertexNormal || ''}\n${o.vertex || ''}\n${o.thin ? THIN : ''}`;
  const m = new THREE.ShaderMaterial({ name: 'motion', side: THREE.DoubleSide, toneMapped: false, fog: false, uniforms: U, defines: { ...(o.defines || {}), ...(o.thin ? { NIB_THIN: (+o.thin).toFixed(5) } : {}) },
    vertexShader: `#include <common>\n#include <logdepthbuf_pars_vertex>\nbool nibThen = false; uniform float uPixelTan; ${then.map((k) => `uniform highp sampler2D ${k}Was;`).join(' ')}\nuniform mat4 uMotNow; uniform mat4 uMotThen; varying vec4 vNow; varying vec4 vThen;\n${pars}\nvoid main(){ ${body} vNow = uMotNow * vec4(transformed, 1.0); gl_Position = projectionMatrix * vNow; }\n#include <logdepthbuf_vertex>\n nibThen = true; ${body} vThen = uMotThen * vec4(transformed, 1.0); } }`,
    fragmentShader: `#include <common>\n#include <logdepthbuf_pars_fragment>\nvarying vec4 vNow; varying vec4 vThen; void main(){\n#include <logdepthbuf_fragment>\n gl_FragColor = vec4(vThen.xy / max(-vThen.z, 1e-3) - vNow.xy / max(-vNow.z, 1e-3), 1.0, -vNow.z); }` });
  return (mat.userData.nibMotion = m);
}

function vertexCode(v, opts, varyings) {
  if (varyings) v = v.replace('void main() {', 'varying vec3 vNibW;\nuniform float uPixelTan;\n' + (opts.vertexPars || '') + '\nvoid main() {');
  else v = v.replace('void main() {', (opts.vertexPars || '') + '\nvoid main() {');
  if (opts.vertexNormal) v = v.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + opts.vertexNormal);
  if (opts.vertex) v = v.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + opts.vertex);
  if (varyings) v = v.replace('#include <project_vertex>', (opts.thin ? THIN : '') + '#include <project_vertex>\n{' + W + 'vNibW = nibWP.xyz; }');
  return v;
}

// a ShaderMaterial written by hand: `#include <nib_pars>` in its fragment shader gives litSurface(), nibAerial() …
export function litShader(params, uniforms) {
  const m = new THREE.ShaderMaterial({ ...params, uniforms: {}, fog: false, toneMapped: false });
  m.uniforms = Object.assign(params.uniforms || {}, uniforms.shared); m.userData.ownDefines = params.defines || {}; m.defines = { ...uniforms.defines, ...m.userData.ownDefines };
  m.userData.nib = { litShader: true }; uniforms.materials.add(new WeakRef(m)); return m;
}
export function refreshMaterials(uniforms) {
  for (const r of uniforms.materials) { const m = r.deref(); if (!m) { uniforms.materials.delete(r); continue; } if (m.userData.nib.litShader) m.defines = { ...uniforms.defines, ...m.userData.ownDefines }; m.needsUpdate = true; }
}

// depth-only twin used for the shadow maps: same vertex motion, same cut-outs
let plain = null;
export function depthMaterialFor(mat, uniforms) {
  if (mat.userData.nibDepth) return mat.userData.nibDepth;
  if (mat.userData.depthMaterial) return (mat.userData.nibDepth = mat.userData.depthMaterial);
  const o = mat.userData.nib || {}, cut = mat.alphaTest > 0 && (mat.map || mat.alphaMap), moves = o.vertex || o.vertexNormal || mat.displacementMap;
  if (!cut && !moves) return (mat.userData.nibDepth = plain || (plain = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide })));
  const d = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); d.vertexColors = mat.vertexColors; if (cut) { d.map = mat.map; d.alphaMap = mat.alphaMap; d.alphaTest = mat.alphaTest; }
  if (mat.displacementMap) { d.displacementMap = mat.displacementMap; d.displacementScale = mat.displacementScale; d.displacementBias = mat.displacementBias; }
  if (o.vertex) {
    d.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, uniforms.shared, o.uniforms || {}); sh.defines = Object.assign(sh.defines || {}, o.defines || {}); sh.vertexShader = vertexCode(sh.vertexShader, { vertexPars: o.vertexPars, vertex: 'vec3 objectNormal = vec3(normal);\n' + (o.vertexNormal || '') + '\n' + o.vertex }, false); };
    d.customProgramCacheKey = () => 'nibdepth|' + JSON.stringify([o.vertexPars, o.vertex, o.vertexNormal, o.defines]);
  }
  return (mat.userData.nibDepth = d);
}
