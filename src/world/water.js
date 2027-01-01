// River water: the Arno in April 1505, slow and brown-green, with light airs on it. All motion comes from the passed time.
// createWater({ engine, quality, flow, level }) -> { material, track(mesh), setDepth(), setWeirs(), update(dt), setTime(t), setWind(), dispose() }
import * as THREE from 'three';
import { hash3, h01 } from './materials/facade.js';
import { surfGLSL } from './materials/surf.glsl.js';
import { SHORE_GLSL, RIVER_GLSL, riverLevel } from './materials/shore.glsl.js';

// one square of water, tileable: slopes in x and z, and their square for the ripples too small to see. 40 waves with whole numbers of crests per side
function waveTexture() {
  const n = 256, sx = new Float32Array(n * n), sz = new Float32Array(n * n); let sum = 0;
  for (let k = 0; k < 40; k++) { const h = hash3(k, 31, 7), g = hash3(k, 5, 91), m = 3 + 27 * (k / 40) ** 1.5, a = (h01(h, 0) + h01(h, 1) - 1) * 1.5, kx = Math.round(Math.cos(a) * m), kz = Math.round(Math.sin(a) * m), ph = h01(g, 0) * 6.2832, amp = m ** -0.35 * (0.6 + 0.8 * h01(g, 1)), len = Math.hypot(kx, kz) || 1, cs = Float32Array.from({ length: n }, (_, i) => Math.cos(6.283185 * kx * i / n + ph)), sn = Float32Array.from({ length: n }, (_, i) => Math.sin(6.283185 * kx * i / n + ph));
    for (let j = 0; j < n; j++) { const b = 6.283185 * kz * j / n, c = Math.cos(b), s = Math.sin(b); for (let i = 0; i < n; i++) { const w = (cs[i] * c - sn[i] * s) * amp, q = j * n + i; sx[q] += w * kx / len; sz[q] += w * kz / len; } } }
  for (let q = 0; q < n * n; q++) sum += sx[q] ** 2 + sz[q] ** 2; const r = Math.sqrt(sum / (n * n)), d = new Uint8Array(n * n * 4); // slopes scaled to rms 1, stored / 8
  for (let q = 0; q < n * n; q++) { const x = Math.max(-4, Math.min(4, sx[q] / r)), z = Math.max(-4, Math.min(4, sz[q] / r)); d[q * 4] = Math.round((x / 8 + 0.5) * 255); d[q * 4 + 1] = Math.round((z / 8 + 0.5) * 255); d[q * 4 + 2] = Math.min(255, Math.round((x * x + z * z) / 12 * 255)); d[q * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
export const WATER_VERT = /* glsl */`
out vec3 vP; void main(){ vec4 p=vec4(position,1.0);
#ifdef USE_INSTANCING
  p=instanceMatrix*p;
#endif
  vec4 w=modelMatrix*p; vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const WATER_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; layout(location=0) out vec4 outColor;
uniform sampler2D tWave; uniform sampler2D tMirror; uniform sampler2D tDepth; uniform vec4 uDepthBox; uniform mat4 uMirrorM; uniform float uMirrorOn; uniform float uReach; uniform vec4 uBreeze; uniform vec4 uFlow; uniform vec4 uWeir[4]; uniform vec3 uDeep; uniform vec3 uShallow; uniform float uCalm;
#ifdef BED
${surfGLSL}
${RIVER_GLSL}
${SHORE_GLSL}
uniform sampler2D tShore; uniform vec4 uShoreBox;
#endif
uint wH(uvec2 q){ uint h=(q.x*0x9E3779B1u)^((q.y+0x7F4A7C15u)*0x85EBCA6Bu); h=(h^(h>>15))*0x2C1B3C6Du; h=(h^(h>>12))*0x297A2D39u; return h^(h>>15); }
float wN(vec2 p){ vec2 i=floor(p), f=p-i; f=f*f*f*(f*(f*6.0-15.0)+10.0); ivec2 c=ivec2(i); vec4 h=vec4(float(wH(uvec2(c))&65535u),float(wH(uvec2(c+ivec2(1,0)))&65535u),float(wH(uvec2(c+ivec2(0,1)))&65535u),float(wH(uvec2(c+1))&65535u))/65535.0; return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y); }
float wF(vec2 p){ return wN(p)*0.5+wN(p*2.03+17.1)*0.3+wN(p*4.1+5.7)*0.2; }
mat2 wR(vec2 d){ return mat2(d.x,-d.y,d.y,d.x); }                                      // world -> along and across d
// one layer: period L metres, travelling along d at its own speed; adds slope to s and leftover variance to v
void layer(vec2 p, float L, vec2 d, float speed, float amp, vec2 off, inout vec2 s, inout float v){ mat2 R=wR(d); vec2 q=(R*p-vec2(speed*uBreeze.w,0.0))/L+off; vec4 t=texture(tWave,q); vec2 a=(t.xy-0.50196)*8.0; s+=(a*R)*amp; v+=max(t.z*12.0-dot(a,a),0.0)*amp*amp; }
void main(){
  vec3 V=cameraPosition-vP; float dist=length(V); V/=dist; vec2 p=vP.xz, fl=uFlow.xy, q=wR(fl)*p; float t=uBreeze.w; vec2 drift=fl*uFlow.z*t, pp=p-drift;
  float wind=length(uBreeze.xy)+uBreeze.z*0.6; vec2 wd=normalize(uBreeze.xy+vec2(1e-3,0.0));
  // airs: dark ruffled patches that wander over calm water; long slicks along the current
  float cat=wF((p-wd*wind*0.8*t)/83.0), cat2=wF((p-wd*wind*0.6*t)/21.0+40.0), slick=wF(vec2(q.x/140.0,q.y/6.5)-vec2(uFlow.z*t/140.0,0.0)); float air=smoothstep(0.38,0.66,cat*0.65+cat2*0.35)*smoothstep(0.30,0.52,slick+0.10); 
  float A=mix(0.013,0.050,air)*clamp(0.55+wind*0.25,0.4,2.2)*uCalm, B=0.012+0.010*slick;
  vec2 s=vec2(0.0); float v=0.00003; vec2 w2=normalize(wd+vec2(-wd.y,wd.x)*0.55), w3=normalize(wd-vec2(-wd.y,wd.x)*0.8);
  layer(pp,1.7,wd,0.35,A*0.75,vec2(0.0),s,v); layer(pp,4.9,w2,0.62,A*0.80,vec2(0.37,0.11),s,v); layer(pp,13.7,w3,1.05,A*0.55,vec2(0.71,0.43),s,v); layer(pp,37.0,fl,0.25,B*0.6,vec2(0.13,0.87),s,v); layer(p*vec2(1.0,1.0)-drift*1.35,9.1,vec2(-fl.y,fl.x),0.06,B*0.7,vec2(0.53,0.29),s,v);
  float depth=6.0; if(uDepthBox.z>0.0){ vec2 uv=(p-uDepthBox.xy)/uDepthBox.zw; if(all(greaterThan(uv,vec2(0.0)))&&all(lessThan(uv,vec2(1.0)))) depth=texture(tDepth,uv).r*10.0; }
#ifdef BED
  // near the land the ground itself, metre by metre: the edge is ragged, and what the water leaves bare is the same wet shore that ground.js draws
  if(uShoreBox.z>0.0){ vec2 uv=(p-uShoreBox.xy)/uShoreBox.zw; if(all(greaterThan(uv,vec2(0.0)))&&all(lessThan(uv,vec2(1.0)))){ float e=texture(tShore,uv).r*2.0-0.5; if(e<1.4){ e+=clamp(vP.y-riverAt(p),-0.15,0.20); depth=mix(e,depth,smoothstep(0.9,1.4,e)); float near=1.0-smoothstep(60.0,260.0,dist); if(e+((wN(p/1.9)-0.5)*0.060+(wN(p/0.41+7.0)-0.5)*0.034+(wN(p/0.11+3.0)-0.5)*0.012)*near<0.004*near){ vec2 o=vec2(1.6,0.0)/uShoreBox.zw; if(max(max(texture(tShore,uv+o.xy).r,texture(tShore,uv-o.xy).r),max(texture(tShore,uv+vec2(0.0,1.6/uShoreBox.w)).r,texture(tShore,uv-vec2(0.0,1.6/uShoreBox.w)).r))<0.70) discard; } }      // steep banks and quay walls cut the water themselves
     } }
#endif
  // weirs (pescaie): white water below the sill, foam lines carried down the river
  float foam=0.0; for(int i=0;i<4;i++){ vec4 w=uWeir[i]; vec2 a=w.zw-w.xy; float l=length(a); if(l<1.0) continue; a/=l; vec2 r=p-w.xy, nn=vec2(-a.y,a.x); if(dot(nn,fl)<0.0) nn=-nn; float al=dot(r,a), dn=dot(r,nn); if(al<-3.0||al>l+3.0||dn<-1.0||dn>140.0) continue; 
    float churn=exp(-max(dn,0.0)/7.0), lines=exp(-max(dn,0.0)/45.0); vec2 fp=p-fl*(uFlow.z*2.0)*t; float n1=wF(fp/1.1), n2=wF(vec2(dot(fp,a)+(wF(fp/7.0)-0.5)*5.0,dot(fp,nn)*0.11)/0.9)*0.62+wF(fp/0.31+4.0)*0.38; foam=max(foam,smoothstep(0.62-0.5*churn,0.80-0.35*churn,n1+0.12*churn)*churn+smoothstep(0.60,0.80,n2*0.6+n1*0.4)*lines*0.55); s+=(vec2(n1,n2)-0.5)*0.5*churn; v+=0.02*churn; }
  if(dist<220.0){ vec2 fq=vec2(q.x-uFlow.z*t,q.y); float mw=(wF(fq/vec2(23.0,9.0)+17.0)-0.5)*3.2+(wF(fq/vec2(5.1,2.3)+3.0)-0.5)*0.9, th=abs(wF(vec2(fq.x/71.0,(fq.y+mw)/5.3)+5.0)-0.5), bub=wF(fq/0.23)*0.5+wF(fq/0.071+9.0)*0.5; foam=max(foam,(1.0-smoothstep(0.0,0.060,th))*smoothstep(0.50,0.72,wF(fq/vec2(19.0,7.0)+31.0))*smoothstep(0.42,0.66,bub)*0.13*(1.0-smoothstep(40.0,160.0,dist))); }      // threads of scum where two currents meet: long, meandering, full of holes
  vec3 N=normalize(vec3(-s.x,1.0,-s.y)); float rough=clamp(pow(2.0*v,0.25),0.05,0.75);
  // river water carries silt: brown where shallow and in fresh streaks, green over the deep
  // In April the snow water of the Casentino makes it opaque: the bed shows only in the last hand's breadth, and shoals only as a paler, ragged stain drawn out down stream
  float silt=wF(vec2(q.x/210.0,q.y/19.0)+vec2(wF(p/47.0+9.0)*0.5,wF(p/23.0+4.0)*0.35)-vec2(uFlow.z*t/210.0,0.0)), boil=wF((p-drift)/7.3+31.0), rag=wF(vec2(q.x/31.0,q.y/4.6)-vec2(uFlow.z*t/31.0,0.0))*0.65+boil*0.35; 
  float dd=max(0.0,depth+(rag-0.5)*1.3*smoothstep(0.02,0.5,depth)); vec3 body=mix(mix(uDeep,uShallow,mix(0.18,0.85,smoothstep(0.38,0.66,rag))),uDeep,1.0-exp(-dd*1.9))*mix(0.84,1.18,silt)*mix(vec3(1.0),vec3(1.12,0.98,0.80),smoothstep(0.45,0.7,silt)*0.55)*mix(0.93,1.07,boil);
  body=mix(body,vec3(0.62,0.60,0.55),clamp(foam,0.0,1.0)*0.85); rough=mix(rough,0.7,clamp(foam,0.0,1.0)*0.8);
#ifdef BED
  // the last half metre: stones of the bed through brown water, shifted by the bending of light; lace of foam and floating bits along the edge
  if(depth<0.95&&dist<420.0){ float d0=max(depth+(boil-0.5)*0.05,0.0); vec4 bg=vec4(dFdx(p),dFdy(p)); vec2 pb=p-V.xz/max(V.y,0.25)*d0*0.5-s*d0*1.6; Tex bd=shore(pb,bg,-d0,max(length(bg.xy),length(bg.zw))); float ca=wF((pp-s*0.8)/0.31+t*0.13); vec3 through=exp(-d0*vec3(3.4,3.7,4.9)); body=mix(body,bd.c*(0.90+0.35*smoothstep(0.45,0.75,ca)*(1.0-exp(-d0*9.0))),through);
    float eb=wF(pp/0.9+3.0), lace=(1.0-smoothstep(0.0,0.020+0.05*eb,abs(d0-0.05-0.09*eb)))*smoothstep(0.44,0.66,wF(pp/0.10)*0.55+wF(pp/0.37+8.0)*0.45)*smoothstep(0.40,0.62,wF(p/5.3+21.0)); foam=max(foam,lace*0.55*(1.0-smoothstep(40.0,120.0,dist)));
    float bits=smoothstep(0.70,0.76,wF(pp/vec2(0.13,0.07)))*exp(-pow((d0-0.12)/0.10,2.0))*smoothstep(0.45,0.65,eb); body=mix(body,vec3(0.050,0.037,0.022),bits*0.8*(1.0-smoothstep(20.0,60.0,dist))); s*=mix(0.35,1.0,smoothstep(0.02,0.30,d0)); N=normalize(vec3(-s.x,1.0,-s.y)); body=mix(body,vec3(0.52,0.49,0.42),clamp(lace*0.55,0.0,1.0)*0.8*(1.0-smoothstep(40.0,120.0,dist))); }
#endif
  vec3 mir=vec3(0.0); float mk=0.0;
#ifdef MIRROR
  if(uMirrorOn>0.004){ float sg=sqrt(v*0.5), n0=NIB_NOISE; for(int i=0;i<MIRROR;i++){ float a=6.2832*(n0+float(i)*0.618034), r=sg*sqrt(-2.0*log(1.0-min(0.96,(float(i)+fract(n0*7.3))/float(MIRROR)))); vec3 n=normalize(N+vec3(cos(a)*r,0.0,sin(a)*r)), R=reflect(-V,n); R.y=max(abs(R.y),0.012); vec4 c=uMirrorM*vec4(vP+R*26.0,1.0); vec2 uv=c.xy/c.w; vec4 m=textureLod(tMirror,clamp(uv,0.002,0.998),0.0); float hit=step(-0.5,m.a); mir+=min(m.rgb,vec3(60.0))*hit; mk+=hit; } mir/=max(mk,1.0); mk/=float(MIRROR); mk*=uMirrorOn*(1.0-smoothstep(uReach*0.6,uReach*0.95,distance(cameraPosition,vP))); }
#endif
  outColor=litWater(vP,N,rough,body,cameraPosition,mir,mk*(1.0-clamp(foam,0.0,1.0)));
}`;
const ROOF = /^city-roof/, WALLS = /^city-wall/, FOOT = /^shore-(stone|trim|brick|wall|interior)/;      // FOOT: quay walls and the feet of the houses in the water
const MIR = { low: 0, medium: 0, high: 3, ultra: 4, cine: 8 }, MSIZE = { high: 0.34, ultra: 0.5, cine: 1 };
// What the reflection may cost. reach: how far from the eye the water still mirrors the town (m); things: how far a mirrored thing may be (m); calls and triangles per pass;
// age: frames one picture may be reused while the view moves less than move (m) and turn (radians). Films have no limits and get a new picture every frame.
const COST = { high: { reach: 700, things: 1500, calls: 110, tris: 5.5e5, age: 3, move: 1.2, turn: 0.015 }, ultra: { reach: 1300, things: 3000, calls: 160, tris: 1.2e6, age: 2, move: 0.6, turn: 0.008 }, cine: { reach: 1e9, things: 1e9, calls: 1e9, tris: 1e12, age: 1, move: 0, turn: 0 } };
export function createWater({ engine, quality = engine.quality, flow = [-0.97, -0.24], speed = 0.45, level = null, calm = 1, textures = null, river = null } = {}) {
  const f = new THREE.Vector2(...flow).normalize(), taps = MIR[quality] ?? 3, blank = new THREE.DataTexture(new Uint8Array([153]), 1, 1, THREE.RedFormat); blank.needsUpdate = true;
  const U = { tWave: { value: waveTexture() }, tMirror: { value: null }, tDepth: { value: blank }, uDepthBox: { value: new THREE.Vector4() }, uMirrorM: { value: new THREE.Matrix4() }, uMirrorOn: { value: 0 }, uReach: { value: (COST[quality] || COST.high).reach }, uBreeze: { value: new THREE.Vector4(1.4, 0.4, 0.2, 0) }, uFlow: { value: new THREE.Vector4(f.x, f.y, speed, 0) }, uWeir: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, uDeep: { value: new THREE.Color().setRGB(0.069, 0.063, 0.037) }, uShallow: { value: new THREE.Color().setRGB(0.092, 0.079, 0.049) }, uCalm: { value: calm }, tShore: { value: blank }, uShoreBox: { value: new THREE.Vector4() }, uRiver: river || { value: new THREE.Vector3() } };
  const material = engine.litShader({ name: 'water', glslVersion: THREE.GLSL3, vertexShader: WATER_VERT, fragmentShader: WATER_FRAG, uniforms: { ...(textures || {}), ...U }, defines: { ...(taps ? { MIRROR: taps } : {}), ...(textures && quality !== 'low' ? { BED: 1 } : {}), ...(quality === 'cine' ? { WALL_MARCH: 32 } : {}) } });
  const W = { material, uniforms: U, mirror: taps > 0, mirrorHeight: quality === 'cine' ? 1e9 : 160, level };
  // ---- the town in the water: the scene drawn once more from below the surface
  let rt = null, busy = false, last = -1; const cam = new THREE.PerspectiveCamera(), pos = new THREE.Vector3(), m = new THREE.Matrix4(), flip = new THREE.Matrix4(), plane = new THREE.Vector4(), Q = new THREE.Vector4(), size = new THREE.Vector4(), old = new THREE.Color(), bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3();
  // is any water in the picture close enough to mirror the town? points about 30 m apart, taken once from the mesh
  const fr = new THREE.Frustum(), ball = new THREE.Sphere(new THREE.Vector3(), 30), cost = COST[quality] || COST.high, far = new THREE.Sphere(), eye0 = new THREE.Vector3(1e9, 0, 0), dir0 = new THREE.Vector3(), dir = new THREE.Vector3(); let age = 0, chosen = new Set(); W.cost = cost; W.stats = { calls: 0, triangles: 0, cover: 0, drawn: 0 };
  function points(mesh) { const g = mesh.geometry, p = g.attributes.position, ix = g.index, n = ix ? ix.count : p.count, seen = new Set(), out = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), at = (i, v) => v.fromBufferAttribute(p, ix ? ix.getX(i) : i).applyMatrix4(mesh.matrixWorld); for (let i = 0; i + 2 < n; i += 3) { at(i, a); at(i + 1, b); at(i + 2, c); const k = Math.min(400, Math.max(1, Math.ceil(Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a)) / 30))); for (let u = 0; u <= k; u++) for (let v = 0; v <= k - u; v++) { const w = k - u - v, x = (a.x * u + b.x * v + c.x * w) / k, y = (a.y * u + b.y * v + c.y * w) / k, z = (a.z * u + b.z * v + c.z * w) / k, key = Math.round(x / 30) * 65536 + Math.round(z / 30); if (!seen.has(key)) { seen.add(key); out.push(x, y, z); } } } return new Float32Array(out); }
  // share of the picture covered by mirroring water, 0..1, before anything stands in the way
  function cover(mesh, camera, reach) { if (reach > 1e8) return 1; const L = mesh.userData.waterPoints || (mesh.userData.waterPoints = points(mesh)); m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); fr.setFromProjectionMatrix(m, camera.coordinateSystem, camera.reversedDepth); const e = camera.matrixWorld.elements, p = camera.projectionMatrix.elements, r2 = reach * reach, k = 900 * p[0] * p[5] / 4; let sum = 0; for (let i = 0; i < L.length; i += 3) { const x = L[i] - e[12], y = L[i + 1] - e[13], z = L[i + 2] - e[14], d2 = x * x + y * y + z * z; if (d2 < r2 && fr.intersectsSphere(ball.set(X.set(L[i], L[i + 1], L[i + 2]), 15))) { sum += k * Math.abs(y) / Math.pow(d2 + 200, 1.5); if (sum > 0.2) break; } } return Math.min(1, sum); }
  // house walls first, then the largest things in the mirror's view, until the allowance is spent; what is strewn over the whole town (people, goods, leaves) has a circle as wide as the town and comes last. Roofs face up, from under the water none is seen. What was drawn last time goes first, so that nothing flickers in and out
  function choose(scene, undo) {
    fr.setFromProjectionMatrix(m, cam.coordinateSystem, cam.reversedDepth); const L = [], all = cost.calls > 1e8, off = (o) => { o.visible = false; undo.push(o); };
    if (!all) scene.traverseVisible((o) => { if (typeof o.name === 'string' && o.name.endsWith(':near') && o.parent) { const f = o.parent.children.find((c) => c.name === o.name.slice(0, -4) + 'far'); if (f && f !== o) L.push([o, f]); } });
    const back = []; for (const [n, f] of L) { off(n); if (!f.visible) { f.visible = true; back.push(f); } } L.length = 0;
    scene.traverseVisible((o) => { if (o.name === 'sky' || o.material === material || o.userData.noMirror || ROOF.test(o.material?.name) || (!all && o.name === 'plants')) { L.push([o, -1, 0]); return; } if (all || !o.isMesh) return; const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); far.copy(g.boundingSphere).applyMatrix4(o.matrixWorld); const d = far.distanceToPoint(pos), n = (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : g.isInstancedBufferGeometry && g.instanceCount < 1e9 ? g.instanceCount : 1); const many = o.isInstancedMesh || g.isInstancedBufferGeometry || o.isBatchedMesh, size = far.radius / Math.max(20, d + far.radius * 0.5); L.push([o, d > cost.things || !fr.intersectsSphere(far) ? -1 : (many ? 0.02 * Math.min(1, size) : FOOT.test(o.name) ? (d < 320 ? 7 : 3) + size : WALLS.test(o.material?.name) ? 4 + size : size) * (chosen.has(o) ? 1.4 : 1), n]); });
    L.sort((a, b) => b[1] - a[1]); let calls = 0, tris = 0; const next = new Set(); for (const [o, w, n] of L) { if (w > 0 && calls < cost.calls && tris + n <= cost.tris) { calls++; tris += n; next.add(o); } else off(o); } chosen = next; if (W.debug) W.stats.list = L.map(([o, w, n]) => [o.name || o.material?.name || o.type, +w.toFixed(3), n, next.has(o) ? 1 : 0]); W.stats.calls = calls; W.stats.triangles = tris; return back;
  }
  function drawMirror(renderer, scene, camera, mesh) {
    if (busy || !W.mirror || camera !== engine.camera || last === engine.uniforms.uFrameJit.value.z + engine.frame * 1024) return; pos.setFromMatrixPosition(camera.matrixWorld); const y = U.uRiver.value.x > 0 && Math.abs(pos.x) < 2000 ? riverLevel(pos.x, pos.z) : W.level ?? X.setFromMatrixPosition(mesh.matrixWorld).y; if (pos.y <= y + 0.02 || pos.y - y > W.mirrorHeight) { U.uMirrorOn.value = 0; return; } const cov = cover(mesh, camera, cost.reach), on = cost.reach > 1e8 ? 1 : Math.min(1, Math.max(0, (cov - 0.012) / 0.02)); W.stats.cover = cov; U.uMirrorOn.value = on; if (!on) { eye0.x = 1e9; return; }
    camera.getWorldDirection(dir); if (rt && ++age < cost.age && eye0.distanceTo(pos) < cost.move && dir0.angleTo(dir) < cost.turn) { last = engine.uniforms.uFrameJit.value.z + engine.frame * 1024; return; } age = 0; eye0.copy(pos); dir0.copy(dir); W.stats.drawn++;
    last = engine.uniforms.uFrameJit.value.z + engine.frame * 1024; const cur = renderer.getRenderTarget(); if (!cur) return; const k = MSIZE[quality] ?? 0.5, w = Math.max(8, Math.round(cur.width * k)), h = Math.max(8, Math.round(cur.height * k));
    if (!rt || rt.width !== w || rt.height !== h) { rt?.dispose(); age = 1e9; rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true }); }
    // mirrored eye: flip about the water, then turn the x axis so that faces keep their winding
    camera.matrixWorld.extractBasis(X, Y, Z); X.y *= -1; Y.y *= -1; Z.y *= -1; X.negate(); cam.matrixAutoUpdate = false; cam.matrixWorldAutoUpdate = false; cam.matrixWorld.makeBasis(X, Y, Z).setPosition(pos.x, 2 * y - pos.y, pos.z); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); cam.near = camera.near; cam.far = camera.far; cam._reversedDepth = camera._reversedDepth; cam.layers.mask = camera.layers.mask; cam.projectionMatrix.copy(camera.projectionMatrix); cam.projectionMatrix.elements[8] *= -1;
    m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); U.uMirrorM.value.multiplyMatrices(bias, m);
    // cut everything below the water with a slanted near plane
    const n = Y.set(0, 1, 0).transformDirection(cam.matrixWorldInverse), d = -(X.set(pos.x, y + 0.01, pos.z).applyMatrix4(cam.matrixWorldInverse).dot(n)); plane.set(n.x, n.y, n.z, d); const e = cam.projectionMatrix.elements, rev = !!camera._reversedDepth;
    if (rev) { Q.set((Math.sign(plane.x) + e[8]) / e[0], (Math.sign(plane.y) + e[9]) / e[5], -1, 1 / cam.far); const a = 1 / plane.dot(Q); e[2] = -plane.x * a; e[6] = -plane.y * a; e[10] = -1 - plane.z * a; e[14] = -plane.w * a; }
    else { Q.set((Math.sign(plane.x) + e[8]) / e[0], (Math.sign(plane.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); const a = 2 / plane.dot(Q); e[2] = plane.x * a; e[6] = plane.y * a; e[10] = plane.z * a + 1; e[14] = plane.w * a; }
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); busy = true; const hid = [], shown = choose(scene, hid), auto = scene.matrixWorldAutoUpdate; scene.matrixWorldAutoUpdate = false;
    renderer.getClearColor(old); const oa = renderer.getClearAlpha(), ac = renderer.autoClear; renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 1); renderer.autoClear = false; renderer.clear(true, true, false); { const gl = renderer.getContext(); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, -1]); } U.uMirrorOn.value = 0; renderer.render(scene, cam); renderer.setRenderTarget(cur); renderer.setClearColor(old, oa); renderer.autoClear = ac;
    scene.matrixWorldAutoUpdate = auto; for (const o of shown) o.visible = false; for (const o of hid) o.visible = true; W.target = rt; U.tMirror.value = rt.texture; U.uMirrorOn.value = on; busy = false;
  }
  // give the river mesh to track(): it draws the reflections before itself
  W.track = (mesh) => { mesh.material = material; mesh.castShadow = false; mesh.onBeforeRender = (r, s, c) => drawMirror(r, s, c, mesh); mesh.renderOrder = 10; return mesh; };
  Object.defineProperty(material.userData, 'water', { value: W, enumerable: false });
  // depth of water, one byte = depth / 10 m, first row = smallest z, box = [minX, minZ, sizeX, sizeZ]
  W.setDepth = (data, w, h, box) => { const t = new THREE.DataTexture(data, w, h, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; U.tDepth.value.dispose(); U.tDepth.value = t; U.uDepthBox.value.fromArray(box); };
  // the last hand's breadth of water needs the ground closer than every 3 m: height of the water over the ground, -0.5 .. 1.5 m in a byte, every 1.25 m, read only along the edge
  W.setShore = (heightAt) => { const u = U.tDepth.value.image, b = U.uDepthBox.value; if (!(U.uRiver.value.x > 0) || !(b.z > 0) || !material.defines.BED) return; const c = 1.25, x0 = -1700, z0 = -260, w = 2560, h = 1096, d = new Uint8Array(w * h), cw = b.z / u.width, ch = b.w / u.height, D = u.data;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = x0 + (i + 0.5) * c, z = z0 + (j + 0.5) * c, q = Math.floor((x - b.x) / cw), r = Math.floor((z - b.y) / ch); let lo = 255, hi = 0; if (q < 1 || r < 1 || q >= u.width - 1 || r >= u.height - 1) { lo = 0; hi = 1; } else for (let k = -1; k < 2; k++) for (let m = -1; m < 2; m++) { const v = D[(r + k) * u.width + q + m]; if (v < lo) lo = v; if (v > hi) hi = v; }
      d[j * w + i] = lo > 44 ? 255 : hi === 0 ? 0 : Math.max(0, Math.min(255, Math.round((riverLevel(x, z) - heightAt(x, z) + 0.5) * 127.5))); }
    const t = new THREE.DataTexture(d, w, h, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; if (U.tShore.value !== blank) U.tShore.value.dispose(); U.tShore.value = t; U.uShoreBox.value.set(x0, z0, w * c, h * c); };
  W.setWeirs = (L) => U.uWeir.value.forEach((v, i) => (L[i] ? v.fromArray(L[i]) : v.set(0, 0, 0, 0)));       // up to four sills [x0, z0, x1, z1]
  W.setTime = (t) => { U.uBreeze.value.w = t; }; W.update = (dt = 0) => { U.uBreeze.value.w += dt; }; W.setWind = (x, z, gust = 0) => { U.uBreeze.value.x = x; U.uBreeze.value.y = z; U.uBreeze.value.z = gust; };
  W.dispose = () => { rt?.dispose(); U.tWave.value.dispose(); U.tDepth.value.dispose(); U.tShore.value.dispose(); material.dispose(); };
  return W;
}
