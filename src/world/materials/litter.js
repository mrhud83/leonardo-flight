// What lies loose in the streets near the camera: stalks of straw standing off the ground where ground.js lays its drifts, and the droppings of horses and mules. Set out by numbers alone, so every film sees the same street.
// createLitter({ engine, uniforms (eye), quality, heightAt, classAt }) -> { group, update(eye, instant), dispose(), stats }
import * as THREE from 'three';
import { vn } from './meadow.js';
import { GROUND_FRAG, strawAt, wallAt, beastsAt } from './ground.js';

const REACH = { high: [13, 34, 45], ultra: [20, 50, 70], cine: [34, 75, 160] };      // stalks seen to, stalks on a square metre of thick straw, droppings seen to
const CELL = 4, HEAP = 12;
const hash = (i, j, k) => { let h = Math.imul(i, 0x27d4eb2d) ^ Math.imul(j, 0x165667b1) ^ Math.imul(k + 7, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const RING = [...GROUND_FRAG.slice(GROUND_FRAG.indexOf('RING[28]=')).split(';')[0].matchAll(/vec2\((-?[\d.]+),(-?[\d.]+)\)/g)].map((m) => [+m[1], +m[2]]);
export const inWalls = (x, z) => { let o = false; for (let i = 0, k = RING.length - 1; i < RING.length; k = i++) { const a = RING[i], b = RING[k]; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) o = !o; } return o; };
// the streets with most traffic, as busyAt() in masonry.glsl.js has them
const WAYS = [[-235, 640, -205, 470], [-205, 470, -145, 355], [-145, 355, -161, 189], [-62, 45, -58, 265], [-58, 265, -8, 400], [-112, -30, -140, -170]], seg = (x, z, [a, b, c, d]) => { const ex = c - a, ez = d - b, t = Math.max(0, Math.min(1, ((x - a) * ex + (z - b) * ez) / (ex * ex + ez * ez))); return Math.hypot(x - a - ex * t, z - b - ez * t); };
export const busy = (x, z) => 0.38 + 0.62 * Math.exp(-Math.pow(Math.min(...WAYS.map((w) => seg(x, z, w))) / 95, 1.5));

const VERT = /* glsl */`
in vec4 iPos; in vec4 iDat; uniform vec3 uEye; uniform float uReach; out vec3 vP; out vec3 vN; out vec3 vQ; flat out float vR;
float mH(float n){ return fract(sin(n*12.9898)*43758.5453); }
void main(){ float r=abs(iDat.w), far=distance(iPos.xz,uEye.xz)/uReach, keep=1.0-smoothstep(0.70+0.24*r,0.76+0.24*r,far); vec3 p=position, n=normal; vR=iDat.w;
#ifdef STALK
  // position.x 0 to 1 along the stalk, y and z on a ring of 1. Bent a little, and two of three broken
  float l=iPos.w, x=p.x, k=(mH(r*31.0)-0.5)*0.5, t0=mix(0.25,0.8,mH(r*47.0)), a=mH(r*59.0)<0.35?0.0:(mH(r*61.0)-0.5)*1.5, b=max(x-t0,0.0), up=(mH(r*71.0)-0.35)*0.5, w=mix(0.0009,0.0021,mH(r*83.0))*keep*(1.0-0.45*x)*(l<0.05?0.8:1.0);
  p=vec3((min(x,t0)+b*cos(a))*l,0.0,(k*x*(x-1.0)+b*sin(a))*l); p.y=l*(iDat.z*x+b*up*0.5)+0.0015; p+=vec3(0.0,position.y*0.7,position.z)*w; p.y=max(p.y,0.0006);
#else
  // one dropping: a ball pressed flat, lumpy
  float l=iPos.w*keep; float f=1.0+0.16*sin(p.x*3.1+r*40.0)*sin(p.y*3.7+r*23.0)+0.10*sin(p.z*5.3+r*31.0); p*=f*vec3(mix(0.9,1.3,mH(r*17.0)),mix(0.62,0.85,mH(r*19.0)),1.0)*l;
#endif
  vQ=position; vec3 w3=vec3(p.x*iDat.x-p.z*iDat.y,p.y,p.x*iDat.y+p.z*iDat.x)+iPos.xyz; vN=vec3(n.x*iDat.x-n.z*iDat.y,n.y,n.x*iDat.y+n.z*iDat.x); vP=w3; gl_Position=projectionMatrix*viewMatrix*vec4(w3,1.0); if(keep<=0.0) gl_Position=vec4(2.0,2.0,2.0,1.0); }`;
const FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec3 vQ; flat in float vR; layout(location=0) out vec4 outColor;
float mH(float n){ return fract(sin(n*12.9898)*43758.5453); }
float tV(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); vec4 a=vec4(0.0,1.0,57.0,58.0)+dot(i,vec3(1.0,57.0,113.0)), b=a+113.0; vec4 u=fract(sin(mod(a,6283.0))*4375.85), v=fract(sin(mod(b,6283.0))*4375.85), w=mix(u,v,f.z); vec2 q=mix(w.xy,w.zw,f.y); return mix(q.x,q.y,f.x); }
void main(){ vec3 N=normalize(vN); Surface s=nibSurface(vP,N,cameraPosition);
#ifdef STALK
  float fresh=smoothstep(0.25,0.85,mH(vR*13.0)), t=mix(0.62,1.22,tV(vec3(vQ.x*9.0,vQ.yz*2.5)+vR*90.0))*mix(0.72,1.22,mH(vR*29.0)); t*=mix(1.0,0.60,smoothstep(0.035,0.0,abs(fract(vQ.x*2.0+vR*7.0)-0.5)));      // the knot of the stalk
  s.albedo=mix(vec3(0.125,0.104,0.073),vec3(0.285,0.236,0.150),vR<0.0?0.10*fresh:fresh)*t; s.rough=0.62; s.spec=0.03; s.trans=s.albedo*0.15; s.ao=0.85;
#else
  float a=tV(vQ*3.0+vR*70.0), b=tV(vec3(vQ.xy*9.0,vQ.z*26.0)+vR*130.0), c=tV(vec3(vQ.x*30.0,vQ.yz*11.0)+vR*60.0), dry=mH(floor(vR*7.0)*3.3); s.N=normalize(N+(vec3(b,c,a)-0.5)*0.9); vec3 m=mix(vec3(0.066,0.050,0.025),vec3(0.118,0.088,0.050),dry);      // chewed straw shows in it
  s.albedo=mix(m*(0.55+0.9*a),vec3(0.175,0.140,0.080),smoothstep(0.62,0.80,max(b,c))*0.55); s.rough=mix(0.62,0.92,dry); s.spec=0.03; s.ao=mix(0.45,1.0,smoothstep(-0.9,0.3,vQ.y));
#endif
  outColor=litSurface(s,cameraPosition); }`;

function stalkShape(rings, sides) {
  const P = [], N = [], I = []; for (let i = 0; i <= rings; i++) for (let k = 0; k < sides; k++) { const a = k / sides * 6.28318 + 0.5; P.push(i / rings, Math.cos(a), Math.sin(a)); N.push(0, Math.cos(a), Math.sin(a)); if (i < rings) { const o = i * sides + k, q = i * sides + (k + 1) % sides; I.push(o, q, o + sides, q, q + sides, o + sides); } }
  return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.Float32BufferAttribute(N, 3), index: new THREE.Uint16BufferAttribute(I, 1) };
}
function ballShape(detail) {       // shared corners, smooth normals
  const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position, by = new Map(), P = [], I = []; for (let i = 0; i < p.count; i++) { const v = [p.getX(i), p.getY(i), p.getZ(i)], k = v.map((q) => Math.round(q * 1e4)).join(); if (!by.has(k)) { by.set(k, P.length / 3); P.push(...v); } I.push(by.get(k)); } g.dispose();
  return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.Float32BufferAttribute(P, 3), index: new THREE.Uint16BufferAttribute(I, 1) };
}

export function createLitter({ engine, uniforms, quality = engine.quality, heightAt, classAt }) {
  const R = REACH[quality], group = new THREE.Group(); group.name = 'litter'; const M = { group, stats: { stalks: 0, droppings: 0 }, update() {}, dispose() {} }; if (!R) return M;
  const cine = quality === 'cine', mk = (name, reach, defines, side) => { const u = { uEye: uniforms.uEye, uReach: { value: reach } }, m = engine.litShader({ glslVersion: THREE.GLSL3, name, vertexShader: VERT, fragmentShader: FRAG, uniforms: u, defines, side }); m.userData.depthMaterial = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, name: name + '-cast', uniforms: u, defines, side, vertexShader: VERT, fragmentShader: 'layout(location=0) out vec4 o; void main(){ o=vec4(1.0); }' }); return m; };
  const kinds = [{ T: CELL, reach: R[0], mat: mk('litter-straw', R[0], { STALK: 1 }, THREE.DoubleSide), shape: stalkShape(cine ? 9 : 6, cine ? 5 : 3), cast: cine, tiles: new Map(), sow: straw }, { T: HEAP, reach: R[2], mat: mk('litter-dung', R[2], {}, THREE.FrontSide), shape: ballShape(cine ? 3 : 1), cast: true, tiles: new Map(), sow: dung }];
  const street = (x, z) => { const c = classAt(x, z); if (c < 1 || c > 4 || !inWalls(x, z)) return null; const w = wallAt(x, z); return w !== null && w > 0.06 ? w : null; };
  function straw(x0, z0, i, j, pos, dat) {
    const n = Math.round(R[1] * CELL * CELL); for (let k = 0; k < n; k++) { const h = (q) => hash(i * 4099 + k, j, q + 300), x = x0 + h(0) * CELL, z = z0 + h(1) * CELL, w = street(x, z); if (w === null) continue; const d = strawAt(x, z, w); if (d < 0.03 || h(2) > d * 0.95) continue; const y = heightAt(x, z); if (!Number.isFinite(y)) continue;
      const a = h(3) * 6.2832, l = Math.min(0.30, 0.03 + 0.075 * -Math.log(1 - 0.985 * h(4)) * (0.6 + 0.8 * d)); pos.push(x, y + 0.004 * d * h(5), z, l); dat.push(Math.cos(a), Math.sin(a), h(6) < 0.25 ? 0.22 * h(7) : 0.03 * h(7), h(9) > 1.5 * Math.exp(-Math.max(w - 0.1, 0) / 0.45) + 0.8 * beastsAt(x, z) ? -0.001 - h(8) : h(8)); }
  }
  function dung(x0, z0, i, j, pos, dat) {
    for (let k = 0; k < 2; k++) { const h = (q) => hash(i * 31 + k, j, q + 500), x = x0 + h(0) * HEAP, z = z0 + h(1) * HEAP, w = street(x, z); if (w === null || w < 0.7) continue; if (h(2) * (w > 5.5 ? 3 : 1) > 0.05 + 0.34 * Math.pow(busy(x, z), 2) * (0.5 + vn(x / 31, z / 31, 190)) + 0.6 * beastsAt(x, z)) continue;
      const n = 6 + Math.floor(h(3) * 8), way = h(4) * 6.2832, run = h(5) < 0.3 ? 0.5 + h(6) : 0.10, dry = Math.floor(h(7) * 7);      // some were dropped on the walk, in a line
      for (let q = 0; q < n; q++) { const g = (e) => hash(i * 31 + k, j * 17 + q, e + 700), r = 0.021 + 0.013 * g(0), top = run < 0.2 && q >= n * 0.62, a = g(1) * 6.2832, s = run < 0.2 ? (top ? 0.030 : 0.085) * Math.sqrt(g(2)) : 0.05 * g(2), t = run < 0.2 ? 0 : (q / n - 0.5) * run, X = x + Math.cos(a) * s + Math.cos(way) * t, Z = z + Math.sin(a) * s + Math.sin(way) * t, y = heightAt(X, Z); if (!Number.isFinite(y)) continue; pos.push(X, y + r * (top ? 1.75 : 0.45), Z, r); dat.push(Math.cos(a * 3), Math.sin(a * 3), 0, (dry + 0.02 + 0.96 * g(3)) / 7); } }
  }
  function lay(K, i, j) {
    const pos = [], dat = [], x0 = i * K.T, z0 = j * K.T; K.sow(x0, z0, i, j, pos, dat); if (!pos.length) return null; let lo = 1e9, hi = -1e9; for (let k = 1; k < pos.length; k += 4) { lo = Math.min(lo, pos[k]); hi = Math.max(hi, pos[k]); }
    const g = new THREE.InstancedBufferGeometry(); g.setIndex(K.shape.index); g.setAttribute('position', K.shape.position); g.setAttribute('normal', K.shape.normal); g.setAttribute('iPos', new THREE.InstancedBufferAttribute(new Float32Array(pos), 4)); g.setAttribute('iDat', new THREE.InstancedBufferAttribute(new Float32Array(dat), 4)); g.instanceCount = pos.length / 4; g.boundingBox = new THREE.Box3(new THREE.Vector3(x0 - 1, lo - 0.1, z0 - 1), new THREE.Vector3(x0 + K.T + 1, hi + 0.2, z0 + K.T + 1)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(g, K.mat); m.name = 'litter'; m.castShadow = K.cast; m.receiveShadow = true; m.matrixAutoUpdate = false; group.add(m); return m;
  }
  M.update = (eye, instant) => {
    const up = eye.y - heightAt(eye.x, eye.z); let left = instant ? 1e9 : 3; M.stats.stalks = M.stats.droppings = 0;
    kinds.forEach((K, q) => { const r2 = K.reach * K.reach - up * up, d = r2 > 0 ? Math.sqrt(r2) : 0;
      if (d > 0) for (let j = Math.floor((eye.z - d) / K.T); j <= Math.floor((eye.z + d) / K.T); j++) for (let i = Math.floor((eye.x - d) / K.T); i <= Math.floor((eye.x + d) / K.T); i++) { const k = i + ',' + j; if (K.tiles.has(k)) continue; const ex = Math.max(i * K.T - eye.x, 0, eye.x - (i + 1) * K.T), ez = Math.max(j * K.T - eye.z, 0, eye.z - (j + 1) * K.T); if (Math.hypot(ex, ez) > d) continue; if (left-- <= 0) return; K.tiles.set(k, lay(K, i, j)); }
      for (const [k, m] of K.tiles) { const [i, j] = k.split(',').map(Number); if (d <= 0 || Math.hypot((i + 0.5) * K.T - eye.x, (j + 0.5) * K.T - eye.z) > d + K.T * 2) { if (m) { group.remove(m); m.geometry.dispose(); } K.tiles.delete(k); } else if (m) M.stats[q ? 'droppings' : 'stalks'] += m.geometry.instanceCount; } });
  };
  M.clear = () => { for (const K of kinds) { for (const m of K.tiles.values()) if (m) { group.remove(m); m.geometry.dispose(); } K.tiles.clear(); } };      // the places have changed
  M.dispose = () => { M.clear(); for (const K of kinds) { K.mat.userData.depthMaterial.dispose(); K.mat.dispose(); } group.removeFromParent(); };
  return M;
}
