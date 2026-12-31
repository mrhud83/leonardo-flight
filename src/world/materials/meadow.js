// Grass and herbs standing near the camera: strips of turf photographed from the side (tools/art/bake_plants.py meadow), three crossed strips a tuft, set out by numbers alone.
// Two rings: dense tufts near, wide ones farther out. What grows follows the class of the ground; bare patches, tall stands and flowers come in drifts.
// createMeadow({ engine, uniforms (wind, eye), base, quality, heightAt, classAt }) -> { group, ready, update(eye, instant), dispose() }
import * as THREE from 'three';

// per ring: tile in m, spacing, reach, size of a tuft
const RINGS = { medium: [[16, 0.95, 22, 1.0]], high: [[16, 0.62, 40, 1.0], [48, 1.9, 110, 1.9]], ultra: [[16, 0.52, 56, 1.0], [48, 1.6, 170, 1.9]], cine: [[16, 0.40, 72, 0.9], [48, 1.15, 260, 1.8]] };
// class: how much of the ground is grown over, height, and which strips with their shares
const GROWS = { 0: [0.92, 0.62, [0, 0.58, 1, 0.76, 2, 0.94, 3, 1]], 1: [0.10, 0.45, [0, 0.4, 5, 0.7, 3, 1]], 6: [0.05, 0.4, [3, 0.6, 0, 1]], 7: [1.0, 0.62, [4, 0.94, 2, 1]], 8: [0.50, 0.55, [0, 0.45, 3, 0.65, 6, 0.85, 1, 1]], 9: [0.80, 0.62, [0, 0.50, 2, 0.68, 1, 0.82, 6, 0.92, 3, 1]], 11: [0.16, 0.6, [3, 0.6, 1, 1]], 12: [0.75, 0.95, [1, 0.5, 5, 0.75, 3, 1]], 13: [0.55, 0.7, [7, 0.5, 6, 0.75, 5, 1]], 14: [0.85, 0.62, [3, 0.62, 1, 0.80, 0, 1]], 15: [0.40, 0.55, [5, 0.3, 6, 0.6, 0, 1]] };
const VERT = /* glsl */`
in vec4 iPos; in vec4 iDat; uniform vec4 uGale; uniform vec3 uEye; uniform float uReach;
out vec3 vP; out vec2 vT; out vec4 vD; flat out vec3 vF;
void main(){ float d=distance(iPos.xz,uEye.xz), gone=smoothstep(0.62+0.34*iDat.w,0.66+0.34*iDat.w,d/uReach); float c=iDat.x, s=iDat.y, H=iPos.w*(1.0-gone); vec3 p=position; p.xz*=mix(1.0,1.15,iDat.w); p=vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c); vec3 n=vec3(normal.x*c-normal.z*s,0.0,normal.x*s+normal.z*c);
  float W=iDat.z-floor(iDat.z), up=p.y*p.y, t=uGale.w, v=length(uGale.xy)+uGale.z; vec2 dir=uGale.xy/max(length(uGale.xy),0.1); vec3 w=iPos.xyz+vec3(p.x,p.y*H,p.z)*vec3(mix(0.7,1.3,W),1.0,mix(0.7,1.3,W))*uTuft();
  float wave=sin(dot(w.xz,dir)*0.55-t*2.3)*0.5+sin(dot(w.xz,dir.yx*vec2(1.0,-1.0))*0.9+t*1.7)*0.2+0.6; w.xz+=(dir*wave*v*0.028+vec2(sin(t*4.1+iDat.w*40.0),cos(t*3.7+iDat.w*31.0))*0.008*min(v,6.0))*up*H;
  vP=w; vF=n; vT=uv; vD=vec4(floor(iDat.z),p.y,iDat.w,W); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0); if(gone>=1.0) gl_Position=vec4(2.0,2.0,2.0,1.0); }`;
const FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec2 vT; in vec4 vD; flat in vec3 vF; layout(location=0) out vec4 outColor; uniform sampler2D tMeadow; uniform sampler2D tMeadowN;
void main(){ float k=vD.x; vec2 uv=(vec2(mod(k,2.0),floor(k*0.5))+vec2(clamp(vT.x,0.003,0.997),clamp(1.0-vT.y,0.004,0.996)))/vec2(2.0,4.0); float lod=max(length(dFdx(uv)),length(dFdy(uv)))*2048.0; vec4 a=texture(tMeadow,uv); if(a.a<mix(0.38,0.06+0.62*fract(NIB_NOISE*3.71+vD.z),smoothstep(0.8,3.0,log2(max(lod,1.0))))) discard;
  vec3 V=normalize(cameraPosition-vP), q=texture(tMeadowN,uv).xyz*2.0-1.0, F=normalize(vF); if(dot(F,V)<0.0) F=-F; vec3 S=normalize(cross(vec3(0.0,1.0,0.0),F)); Surface s=nibSurface(vP,vec3(0.0,1.0,0.0),cameraPosition); s.N=normalize(vec3(0.0,0.85,0.0)+(S*q.x+F*max(q.z,0.2)+vec3(0.0,q.y,0.0))*0.55); s.Ng=vec3(0.0,1.0,0.0);
  float l=dot(a.rgb,vec3(0.3,0.55,0.15)); bool bloom=a.r>a.g*1.25||a.b>a.g*0.9; vec3 c=bloom&&k!=3.0?a.rgb:mix(vec3(l)*(k==3.0?vec3(1.12,0.99,0.70):vec3(0.98,1.02,0.58)),a.rgb,k==3.0?0.30:0.62); c*=mix(vec3(0.70,0.80,0.74),vec3(1.12,1.02,0.90),vD.z)*(k==3.0?0.58:0.80);
  s.albedo=c*mix(0.50,1.05,smoothstep(0.0,0.55,vD.y)); s.trans=s.albedo*(k==3.0?vec3(0.55,0.48,0.32):vec3(0.62,0.70,0.28)); s.rough=0.72; s.spec=0.03; s.shadowSoft=0.02; s.ao=mix(0.34,1.0,smoothstep(0.0,0.7,vD.y)); outColor=litSurface(s,cameraPosition); }`;
const hash = (i, j, k) => { let h = Math.imul(i, 0x27d4eb2d) ^ Math.imul(j, 0x165667b1) ^ Math.imul(k + 7, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const noise = (x, z, s) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), a = hash(i, j, s), b = hash(i + 1, j, s), c = hash(i, j + 1, s), d = hash(i + 1, j + 1, s); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; };

function tuft() {                                                                     // three strips through the middle at 60 degrees, bent a little
  const P = [], N = [], U = [], I = []; for (let k = 0; k < 3; k++) { const a = k * Math.PI / 3 + 0.2, c = Math.cos(a), s = Math.sin(a), off = (k - 1) * 0.13; for (let y = 0; y < 2; y++) for (let x = 0; x < 3; x++) { const u = x / 2, w = u - 0.5, b = (x === 1 ? 0.07 : 0) + off + y * (k - 1) * 0.10; P.push(w * c - b * s, y, w * s + b * c); N.push(-s, 0, c); U.push(k === 1 ? 1 - u : u, y); }
    const o = k * 6; for (let x = 0; x < 2; x++) I.push(o + x, o + x + 1, o + x + 4, o + x, o + x + 4, o + x + 3); } return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.Float32BufferAttribute(N, 3), uv: new THREE.Float32BufferAttribute(U, 2), index: new THREE.Uint16BufferAttribute(I, 1) };
}

export function createMeadow({ engine, uniforms, base = './', quality = engine.quality, heightAt, classAt }) {
  const R = RINGS[quality], group = new THREE.Group(); group.name = 'meadow'; const M = { group, tufts: 0, settled: true, update() {}, dispose() {}, ready: Promise.resolve() }; if (!R) return M;
  const blank = () => { const t = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; return t; }, tex = { tMeadow: { value: blank() }, tMeadowN: { value: blank() } }, G = tuft(), rings = R.map(([T, st, reach, size], q) => ({ T, st, reach, size, q, tiles: new Map(), mat: engine.litShader({ glslVersion: THREE.GLSL3, name: 'meadow-' + q, vertexShader: VERT.replace('uTuft()', size.toFixed(2)), fragmentShader: FRAG, side: THREE.DoubleSide, uniforms: { uGale: uniforms.uGale, uEye: uniforms.uEye, uReach: { value: reach }, ...tex } }) }));
  const load = async (f, srgb) => { const r = await fetch(base + 'data/plants/' + f); if (!r.ok) throw new Error('meadow: ' + f + ' ' + r.status); const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; };
  M.ready = Promise.all([load('meadow_c.webp', true), load('meadow_n.webp')]).then(([a, b]) => { tex.tMeadow.value = a; tex.tMeadowN.value = b; });
  function sow(r, i, j) {
    const n = Math.round(r.T / r.st), pos = [], dat = [], x0 = i * r.T, z0 = j * r.T; let lo = 1e9, hi = -1e9;
    for (let b = 0; b < n; b++) for (let a = 0; a < n; a++) { const gi = i * n + a, gj = j * n + b, h = (k) => hash(gi, gj, k + r.q * 40), x = x0 + (a + h(0)) * r.st * (r.T / (n * r.st)), z = z0 + (b + h(1)) * r.st * (r.T / (n * r.st)), g = GROWS[classAt(x, z)]; if (!g) continue;
      const patch = noise(x / 5.3, z / 5.3, 1) * 0.55 + noise(x / 1.7, z / 1.7, 2) * 0.45, tall = noise(x / 13, z / 13, 3) * 0.65 + noise(x / 3.1, z / 3.1, 4) * 0.35; if (h(2) > g[0] * Math.min(1, Math.max(0, (patch - 0.20) * 3.4))) continue; const y = heightAt(x, z), dx = heightAt(x + 0.8, z) - y, dz = heightAt(x, z + 0.8) - y; if (!Number.isFinite(y) || Math.hypot(dx, dz) > 0.8) continue;
      const pick = (noise(x / 7.7, z / 7.7, 5) * 0.75 + h(3) * 0.55 - 0.15), L = g[2]; let kind = L[L.length - 2]; for (let q = 0; q < L.length; q += 2) if (pick < L[q + 1]) { kind = L[q]; break; } const low = kind === 0 || kind === 6 ? 0.30 : 0.42, H = low * g[1] * (0.45 + 1.25 * Math.max(0, tall - 0.15)) * (0.75 + 0.5 * h(4)) * (r.q ? 1.05 : 1), t = h(5) * 6.2832;
      pos.push(x, y - 0.03 - 0.25 * Math.hypot(dx, dz), z, H); dat.push(Math.cos(t), Math.sin(t), kind + 0.02 + 0.96 * h(6), h(7)); lo = Math.min(lo, y); hi = Math.max(hi, y); }
    if (!pos.length) return null; const g = new THREE.InstancedBufferGeometry(); g.setIndex(G.index); for (const k of ['position', 'normal', 'uv']) g.setAttribute(k, G[k]); g.setAttribute('iPos', new THREE.InstancedBufferAttribute(new Float32Array(pos), 4)); g.setAttribute('iDat', new THREE.InstancedBufferAttribute(new Float32Array(dat), 4)); g.instanceCount = pos.length / 4; g.boundingBox = new THREE.Box3(new THREE.Vector3(x0 - 1.5, lo - 0.5, z0 - 1.5), new THREE.Vector3(x0 + r.T + 1.5, hi + 1.2, z0 + r.T + 1.5)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(g, r.mat); m.name = 'meadow'; m.receiveShadow = true; group.add(m); return m;
  }
  M.update = (eye, instant) => {
    const up = eye.y - heightAt(eye.x, eye.z); let left = instant ? 1e9 : 2; M.settled = true; M.tufts = 0;
    for (const r of rings) { const reach = r.reach * r.reach - up * up, d = reach > 0 ? Math.sqrt(reach) : 0, i0 = Math.floor((eye.x - d) / r.T), i1 = Math.floor((eye.x + d) / r.T), j0 = Math.floor((eye.z - d) / r.T), j1 = Math.floor((eye.z + d) / r.T);
      if (d > 0) for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const k = i + ',' + j; if (r.tiles.has(k)) continue; const ex = Math.max(i * r.T - eye.x, 0, eye.x - (i + 1) * r.T), ez = Math.max(j * r.T - eye.z, 0, eye.z - (j + 1) * r.T); if (Math.hypot(ex, ez) > r.reach) continue; if (left-- <= 0) { M.settled = false; continue; } r.tiles.set(k, sow(r, i, j)); }
      for (const [k, m] of r.tiles) { const [i, j] = k.split(',').map(Number), far = Math.hypot((i + 0.5) * r.T - eye.x, (j + 0.5) * r.T - eye.z); if (far > r.reach + r.T * 1.8 || up > r.reach * 1.2) { if (m) { group.remove(m); m.geometry.dispose(); } r.tiles.delete(k); } else if (m) { m.visible = far < r.reach + r.T; if (m.visible) M.tufts += m.geometry.instanceCount; } } }
  };
  M.dispose = () => { for (const r of rings) { for (const m of r.tiles.values()) if (m) m.geometry.dispose(); r.mat.dispose(); } tex.tMeadow.value.dispose(); tex.tMeadowN.value.dispose(); group.removeFromParent(); };
  return M;
}
