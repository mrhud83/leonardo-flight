// Grass and herbs standing near the camera: strips of turf photographed from the side (tools/art/bake_plants.py meadow), cut into narrow pieces that stand apart and lean, set out by numbers alone. Crops stand in the rows that ground.js draws.
// Two rings: dense tufts near, wide ones farther out. What grows follows the class of the ground; bare patches, tall stands and flowers come in drifts.
// createMeadow({ engine, uniforms (wind, eye), base, quality, heightAt, classAt }) -> { group, ready, update(eye, instant), dispose() }
import * as THREE from 'three';

// per ring: tile in m, spacing, reach, size of a tuft
const RINGS = { medium: [[16, 0.95, 22, 1.0]], high: [[16, 0.62, 40, 1.0], [48, 1.45, 120, 1.7]], ultra: [[16, 0.52, 56, 1.0], [48, 1.25, 180, 1.7]], cine: [[16, 0.40, 72, 0.9], [48, 0.95, 280, 1.6]] };
// class: how much of the ground is grown over, height, and which strips with their shares
const GROWS = { 0: [0.92, 0.62, [0, 0.58, 1, 0.76, 2, 0.94, 3, 1]], 1: [0.10, 0.45, [0, 0.4, 5, 0.7, 3, 1]], 6: [0.05, 0.4, [3, 0.6, 0, 1]], 7: [1.0, 0.62, [4, 0.94, 2, 1]], 8: [0.50, 0.55, [0, 0.45, 3, 0.65, 6, 0.85, 1, 1]], 9: [0.80, 0.62, [0, 0.50, 2, 0.68, 1, 0.82, 6, 0.92, 3, 1]], 11: [0.16, 0.6, [3, 0.6, 1, 1]], 12: [0.85, 0.95, [9, 0.46, 1, 0.66, 5, 0.82, 3, 1]], 13: [0.55, 0.7, [7, 0.5, 6, 0.75, 5, 1]], 14: [0.97, 0.62, [8, 0.90, 3, 0.97, 0, 1]], 15: [0.40, 0.55, [5, 0.3, 6, 0.6, 0, 1]] };
const VERT = /* glsl */`
in vec4 iPos; in vec4 iDat; in vec3 aCut; uniform vec4 uGale; uniform vec3 uEye; uniform float uReach;
out vec3 vP; out vec2 vT; out vec4 vD; flat out vec3 vF;
float mH(float n){ return fract(sin(n*12.9898)*43758.5453); }
void main(){ float d=distance(iPos.xz,uEye.xz), gone=smoothstep(0.62+0.34*iDat.w,0.66+0.34*iDat.w,d/uReach); float c=iDat.x, s=iDat.y, H=iPos.w*(1.0-gone); vec3 p=position; p.xz*=mix(1.0,1.15,iDat.w); p=vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c); vec3 n=vec3(normal.x*c-normal.z*s,0.0,normal.x*s+normal.z*c);
  float W=iDat.z-floor(iDat.z), up=p.y*p.y, t=uGale.w, v=length(uGale.xy)+uGale.z; vec2 dir=uGale.xy/max(length(uGale.xy),0.1); vec3 w=iPos.xyz+vec3(p.x,p.y*H,p.z)*vec3(mix(0.7,1.3,W),1.0,mix(0.7,1.3,W))*uTuft();
  float wave=sin(dot(w.xz,dir)*0.55-t*2.3)*0.5+sin(dot(w.xz,dir.yx*vec2(1.0,-1.0))*0.9+t*1.7)*0.2+0.6; w.xz+=(dir*wave*v*0.028+vec2(sin(t*4.1+iDat.w*40.0),cos(t*3.7+iDat.w*31.0))*0.008*min(v,6.0))*up*H;
  vP=w; vF=n; float pc=mH(iDat.w*91.0+aCut.x*7.31), u0=pc*(1.0-aCut.y); vT=vec2(u0+aCut.y*(mH(pc*57.0)<0.5?uv.x:1.0-uv.x),uv.y); w.y-=(1.0-mix(0.55,1.0,mH(pc*33.0+2.0)))*p.y*H*uTuft();      // every piece its own photograph, side and height
   vD=vec4(floor(iDat.z),p.y,iDat.w,W); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0); if(gone>=1.0) gl_Position=vec4(2.0,2.0,2.0,1.0); }`;
const FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec2 vT; in vec4 vD; flat in vec3 vF; layout(location=0) out vec4 outColor; uniform sampler2D tMeadow; uniform sampler2D tMeadowN;
void main(){ float k=vD.x; bool cut=k==8.0, tall=k==9.0; k=cut?3.0:tall?1.0:k; vec3 V=normalize(cameraPosition-vP), face=normalize(cross(dFdx(vP),dFdy(vP))); if(abs(dot(face,V))<mix(0.05,0.34,NIB_NOISE)) discard;      // a piece seen on its edge fades out
  vec2 uv=(vec2(mod(k,2.0),floor(k*0.5))+vec2(clamp(vT.x,0.003,0.997),clamp(1.0-vT.y*(cut?0.30:1.0),0.004,0.996)))/vec2(2.0,4.0); float lod=max(length(dFdx(uv)),length(dFdy(uv)))*2048.0; vec4 a=texture(tMeadow,uv); if(a.a<mix(0.38,0.06+0.62*fract(NIB_NOISE*3.71+vD.z),smoothstep(0.8,3.0,log2(max(lod,1.0))))) discard;
  vec3 q=texture(tMeadowN,uv).xyz*2.0-1.0, F=normalize(vF); if(dot(F,V)<0.0) F=-F; vec3 S=normalize(cross(vec3(0.0,1.0,0.0),F)); Surface s=nibSurface(vP,vec3(0.0,1.0,0.0),cameraPosition); s.N=normalize(vec3(0.0,0.85,0.0)+(S*q.x+F*max(q.z,0.2)+vec3(0.0,q.y,0.0))*0.55); s.Ng=vec3(0.0,1.0,0.0); s.N=normalize(s.N+V*max(0.0,0.35-dot(s.N,V)));
  float l=dot(a.rgb,vec3(0.3,0.55,0.15)); bool bloom=a.r>a.g*1.25||a.b>a.g*0.9; vec3 c=bloom&&k!=3.0?a.rgb:mix(vec3(l)*(k==3.0?vec3(1.12,0.99,0.70):vec3(0.98,1.02,0.58)),a.rgb,k==3.0?0.30:k==4.0?0.40:0.52); c*=mix(vec3(0.70,0.80,0.74),vec3(1.12,1.02,0.90),vD.z)*(k==3.0?0.58:0.80);
  if(cut) c=vec3(l)*vec3(1.16,1.0,0.72)*1.05; s.albedo=c*mix(0.66,1.02,smoothstep(0.0,0.55,vD.y)); s.trans=s.albedo*(k==3.0?vec3(0.55,0.48,0.32):vec3(0.62,0.70,0.28)); s.rough=0.80; s.spec=0.010; s.shadowSoft=0.02; s.ao=mix(0.50,1.0,smoothstep(0.0,0.6,vD.y)); outColor=litSurface(s,cameraPosition); }`;
const hash = (i, j, k) => { let h = Math.imul(i, 0x27d4eb2d) ^ Math.imul(j, 0x165667b1) ^ Math.imul(k + 7, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const noise = (x, z, s) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), a = hash(i, j, s), b = hash(i + 1, j, s), c = hash(i, j + 1, s), d = hash(i + 1, j + 1, s); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; };

// Pieces of a tuft. row 0: strewn over the whole patch, each leaning its own way. row 1: along x, as corn stands in its row. row 2: the same, stiff and close, for stubble
function tuft(row) {
  const P = [], N = [], U = [], C = [], I = [], n = [9, 8, 10][row]; for (let k = 0; k < n; k++) { const h = (q) => hash(k, row, q), a = row ? (h(1) - 0.5) * 1.5 : (k + 0.8 * h(1)) / n * 12.5664, c = Math.cos(a), s = Math.sin(a), w = [0.30, 0.26, 0.20][row] * (0.7 + 0.6 * h(2)), R = 0.46 * Math.sqrt((k + 0.3) / n), t = k * 2.39996 + h(3), cx = row ? (k + 0.5) / n - 0.5 : R * Math.cos(t), cz = row ? (h(4) - 0.5) * [0, 0.17, 0.07][row] : R * Math.sin(t), L = [0.07 + 0.16 * h(5), 0.03 + 0.10 * h(5), 0.012][row], d = h(6) < 0.5 ? 1 : -1, o = P.length / 3;
    for (const [u, y] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const e = (u - 0.5) * w * (1 + 0.25 * y); P.push(cx + e * c - d * y * L * s, y, cz + e * s + d * y * L * c); N.push(-s, 0, c); U.push(u, y); C.push(k + 1, w * 1.05, 0); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.Float32BufferAttribute(N, 3), uv: new THREE.Float32BufferAttribute(U, 2), aCut: new THREE.Float32BufferAttribute(C, 3), index: new THREE.Uint16BufferAttribute(I, 1) };
}
// the same fields and furrows as fieldAt() in ground.js: along the furrow, across it, direction
const hsi = (h, v) => { h = Math.imul(h ^ v, 16777619); h ^= h >>> 13; h = Math.imul(h, 0x5bd1e995); return (h ^ (h >>> 15)) >>> 0; }, hs3 = (a, b, c) => (hsi(hsi(hsi(2166136261, a), b), c) >>> 8) / 16777216, { sin, cos, floor } = Math;
export function fieldAt(px, pz, plain) {
  const x = px + 26 * sin(pz / 148) + 11 * sin(px / 61 + pz / 83), z = pz + 24 * sin(px / 163 + 2) + 10 * sin(pz / 57 - px / 71), ci = floor(x / 420), cj = floor(z / 420); let bi = ci, bj = cj, best = 1e18;
  for (let i = ci - 1; i <= ci + 1; i++) for (let j = cj - 1; j <= cj + 1; j++) { const a = x - (i + 0.1 + 0.8 * hs3(i, j, 21)) * 420, b = z - (j + 0.1 + 0.8 * hs3(i, j, 22)) * 420, q = a * a + b * b; if (q < best) { best = q; bi = i; bj = j; } }
  const a = plain ? -0.3839724 + (hs3(bi, bj, 3) - 0.5) * 0.30 : (hs3(bi, bj, 4) - 0.5) * 2.6, yx = px + 4.2 * sin(pz / 71 + 1) + 2.4 * sin((px + pz) / 47 + 0.3) + 0.8 * sin(pz / 19 - px / 27), yz = pz + 4.2 * sin(px / 83 + 2) + 2.4 * sin((px - pz) / 53 + 1.7) + 0.8 * sin(px / 21 + pz / 31), ca = cos(a), sa = sin(a); return [yx * ca + yz * sa, yz * ca - yx * sa, a];
}
const fh = (a, b, c) => { let h = Math.imul(a, 0x9E3779B1) ^ Math.imul(b + 0x7F4A7C15, 0x85EBCA6B) ^ Math.imul(c + 0x165667B1, 0xC2B2AE35); h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D); h = Math.imul(h ^ (h >>> 12), 0x297A2D39); return ((h ^ (h >>> 15)) >>> 0) & 255; };
const vn = (x, z, s) => { const i = floor(x), j = floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return ((fh(i, j, s) * (1 - u) + fh(i + 1, j, s) * u) * (1 - v) + (fh(i, j + 1, s) * (1 - u) + fh(i + 1, j + 1, s) * u) * v) / 255; };
const ROW = { 7: 0.92, 14: 0.92 / 3 };      // metres from row to row

export function createMeadow({ engine, uniforms, base = './', quality = engine.quality, heightAt, classAt }) {
  const R = RINGS[quality], group = new THREE.Group(); group.name = 'meadow'; const M = { group, tufts: 0, settled: true, update() {}, dispose() {}, ready: Promise.resolve() }; if (!R) return M;
  const blank = () => { const t = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; return t; }, tex = { tMeadow: { value: blank() }, tMeadowN: { value: blank() } }, G = [tuft(0), tuft(1), tuft(2)], rings = R.map(([T, st, reach, size], q) => ({ T, st, reach, size, q, tiles: new Map(), mat: engine.litShader({ glslVersion: THREE.GLSL3, name: 'meadow-' + q, vertexShader: VERT.replaceAll('uTuft()', size.toFixed(2)), fragmentShader: FRAG, side: THREE.DoubleSide, uniforms: { uGale: uniforms.uGale, uEye: uniforms.uEye, uReach: { value: reach }, ...tex } }) }));
  const load = async (f, srgb) => { const r = await fetch(base + 'data/plants/' + f); if (!r.ok) throw new Error('meadow: ' + f + ' ' + r.status); const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; };
  M.ready = Promise.all([load('meadow_c.webp', true), load('meadow_n.webp')]).then(([a, b]) => { tex.tMeadow.value = a; tex.tMeadowN.value = b; });
  function sow(r, i, j) {
    const n = Math.round(r.T / r.st), sets = [[[], []], [[], []], [[], []]], x0 = i * r.T, z0 = j * r.T; let lo = 1e9, hi = -1e9;
    for (let b = 0; b < n; b++) for (let a = 0; a < n; a++) { const gi = i * n + a, gj = j * n + b, h = (k) => hash(gi, gj, k + r.q * 40); let x = x0 + (a + h(0)) * r.st * (r.T / (n * r.st)), z = z0 + (b + h(1)) * r.st * (r.T / (n * r.st)); const cls = classAt(x, z), g = GROWS[cls]; if (!g) continue; let form = 0, turn = h(5) * 6.2832;
      if (ROW[cls]) { const p = ROW[cls], f = fieldAt(x, z, heightAt(x, z) < 72), q = (f[1] + (cls === 7 ? (vn(f[0] / 5.1, f[1] / 2.3, 44) - 0.5) * 0.34 + (vn(x / 0.8, z / 0.8, 45) - 0.5) * 0.16 : 0)) / p, m = (Math.round(q) - q) * p + (h(8) - 0.5) * p * 0.16; x -= sin(f[2]) * m; z += cos(f[2]) * m; turn = f[2] + (h(9) < 0.5 ? Math.PI : 0) + (h(10) - 0.5) * 0.16; form = cls === 7 ? 1 : 2; }
      const patch = noise(x / 5.3, z / 5.3, 1) * 0.55 + noise(x / 1.7, z / 1.7, 2) * 0.45, tall = noise(x / 13, z / 13, 3) * 0.65 + noise(x / 3.1, z / 3.1, 4) * 0.35; if (h(2) > g[0] * Math.min(1, Math.max(0, cls === 12 ? (patch - 0.50) * 7 : ROW[cls] ? (patch - 0.08) * 4 : (patch - 0.20) * 3.4))) continue; const y = heightAt(x, z), dx = heightAt(x + 0.8, z) - y, dz = heightAt(x, z + 0.8) - y; if (!Number.isFinite(y) || Math.hypot(dx, dz) > 0.8) continue;
      const pick = (noise(x / 7.7, z / 7.7, 5) * 0.75 + h(3) * 0.55 - 0.15), L = g[2]; let kind = L[L.length - 2]; for (let q = 0; q < L.length; q += 2) if (pick < L[q + 1]) { kind = L[q]; break; } if (form === 2 && kind !== 8) form = 0; const low = kind === 8 ? 0.17 : kind === 9 ? 1.35 : kind === 0 || kind === 6 ? 0.30 : 0.42, H = (kind === 8 ? 1 : g[1]) * low * (kind === 8 ? 0.8 : 0.45 + 1.25 * Math.max(0, tall - 0.15)) * (0.75 + 0.5 * h(4)) , t = turn, [pos, dat] = sets[form];
      pos.push(x, y - 0.03 - 0.25 * Math.hypot(dx, dz), z, H); dat.push(Math.cos(t), Math.sin(t), kind + 0.02 + 0.96 * h(6), h(7)); lo = Math.min(lo, y); hi = Math.max(hi, y); }
    const all = new THREE.Group(); sets.forEach(([pos, dat], form) => { if (!pos.length) return; const G_ = G[form], g = new THREE.InstancedBufferGeometry(); g.setIndex(G_.index); for (const k of ['position', 'normal', 'uv', 'aCut']) g.setAttribute(k, G_[k]); g.setAttribute('iPos', new THREE.InstancedBufferAttribute(new Float32Array(pos), 4)); g.setAttribute('iDat', new THREE.InstancedBufferAttribute(new Float32Array(dat), 4)); g.instanceCount = pos.length / 4; g.boundingBox = new THREE.Box3(new THREE.Vector3(x0 - 1.5, lo - 0.5, z0 - 1.5), new THREE.Vector3(x0 + r.T + 1.5, hi + 2.4, z0 + r.T + 1.5)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(g, r.mat); m.name = 'meadow'; m.receiveShadow = true; all.add(m); }); if (!all.children.length) return null; group.add(all); return all;
  }
  M.update = (eye, instant) => {
    const up = eye.y - heightAt(eye.x, eye.z); let left = instant ? 1e9 : 2; M.settled = true; M.tufts = 0;
    for (const r of rings) { const reach = r.reach * r.reach - up * up, d = reach > 0 ? Math.sqrt(reach) : 0, i0 = Math.floor((eye.x - d) / r.T), i1 = Math.floor((eye.x + d) / r.T), j0 = Math.floor((eye.z - d) / r.T), j1 = Math.floor((eye.z + d) / r.T);
      if (d > 0) for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const k = i + ',' + j; if (r.tiles.has(k)) continue; const ex = Math.max(i * r.T - eye.x, 0, eye.x - (i + 1) * r.T), ez = Math.max(j * r.T - eye.z, 0, eye.z - (j + 1) * r.T); if (Math.hypot(ex, ez) > r.reach) continue; if (left-- <= 0) { M.settled = false; continue; } r.tiles.set(k, sow(r, i, j)); }
      for (const [k, m] of r.tiles) { const [i, j] = k.split(',').map(Number), far = Math.hypot((i + 0.5) * r.T - eye.x, (j + 0.5) * r.T - eye.z); if (far > r.reach + r.T * 1.8 || up > r.reach * 1.2) { if (m) { group.remove(m); for (const c of m.children) c.geometry.dispose(); } r.tiles.delete(k); } else if (m) { m.visible = far < r.reach + r.T; if (m.visible) for (const c of m.children) M.tufts += c.geometry.instanceCount; } } }
  };
  M.dispose = () => { for (const r of rings) { for (const m of r.tiles.values()) if (m) for (const c of m.children) c.geometry.dispose(); r.mat.dispose(); } tex.tMeadow.value.dispose(); tex.tMeadowN.value.dispose(); group.removeFromParent(); };
  return M;
}
