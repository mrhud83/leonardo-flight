// One material for every surface of the light landmark levels and the small parts: the numbers of materials/stone.js sit in a small table, each vertex names
// its row. So a whole landmark, or a whole crowd, is one draw. Files come from tools/florence/lod.mjs.
import * as THREE from 'three';
import { surfGLSL, slot } from '../materials/surf.glsl.js';
import { masonryGLSL } from '../materials/masonry.glsl.js';
import { NAMED, SWAY_GLSL } from '../materials/stone.js';
import { NAMES, CLAY } from './surfaces.js';
import { FAR_ROOF_GLSL } from '../materials/roof.js';
import { CLAY_GLSL, LEAD_GLSL, COSTLY_GLSL } from './own.js';
import { MeshoptDecoder } from 'three/addons/meshopt_decoder.module.js';

const W = 6, OWN_KIND = { marble_painted: 5, glass_dark: 6, gold: 7, stone_porphyry: 8, ember: 9 };
function table() {      // rows of 6 texels: layer, colour | block | jitter, tone, weather, normal | rough, spec, kind | second layer, amount | light through
  const d = new Float32Array(NAMES.length * W * 4); NAMES.forEach((n, i) => { const s = NAMED[n === 'marble_painted' ? 'marble_white' : n], o = i * W * 4, roof = !s && n !== 'stone_porphyry' && n !== 'ember'; const j = s?.j; let lay = 0, two = [0, 0]; try { if (s) { lay = slot(s.l); if (s.two && s.two[0] !== s.l) two = [slot(s.two[0]), s.two[1]]; } } catch { /* a layer that went away: plain colour */ }
    d.set([lay, ...(s?.c ?? CLAY), ...(j ? j.slice(0, 4) : [0, 0, 0, 0]), j?.[4] ?? 0, s?.tone ?? 0, s?.w ?? 0, s?.nrm ?? 0.8, ...(s?.r ?? [0.85, 0]), s?.spec ?? 0.04, OWN_KIND[n] ?? (roof ? (n.startsWith('tile_flat') ? 4 : 1) : s?.metal ? 2 : s?.trans ? 3 : 0), two[0], two[1], s?.k ?? 1, i * 37 + 11, ...(s?.trans ?? [0, 0, 0]), s?.transMul ? 1 : 0], o); });
  const t = new THREE.DataTexture(d, W, NAMES.length, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
const VERT = /* glsl */`
// aMat: row of the table; 1 = takes the colour of its instance (HANGS: which way the cloth swings, 0..255 round the compass); 0..255 how far the surface is frayed away here; HANGS: how far it may swing, 1/200 m
#ifdef HANGS
in vec4 aMat; uniform vec4 uBreeze;
${SWAY_GLSL}
#else
in vec3 aMat;
#endif
out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC; flat out ivec2 vM; out float vF;
void main(){ vF=aMat.z/255.0; vec4 p=vec4(position,1.0); vec3 nn=normal; vC=vec4(1.0); vM=ivec2(int(aMat.x+0.5),0);
#if defined(USE_COLOR_ALPHA)
  vC=vec4(color.rgb*2.0,color.a);
#endif
#ifdef USE_INSTANCING
  p=instanceMatrix*p; nn=mat3(instanceMatrix)*nn; vM.y=gl_InstanceID;
#endif
#ifdef USE_INSTANCING_COLOR
  if(aMat.y>0.5) vC.rgb*=instanceColor;
#endif
  vec4 w=modelMatrix*p; vN=normalize(mat3(modelMatrix)*nn);
#ifdef HANGS
 if(aMat.w>0.5){ float b=aMat.y*0.0246399; vec3 o=clothSway(w.xyz,vec4(0.0,aMat.w*0.005,sin(b),cos(b))); w.xyz+=o; vN=normalize(vN+o*0.6); }
#endif
  vP=w.xyz; vT=uv; gl_Position=projectionMatrix*viewMatrix*w; }`;
const FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; flat in ivec2 vM; in float vF;
uniform sampler2D tSurf;
#ifndef HANGS
uniform sampler2D tPaint;      // the coloured marbles of the churches, laid flat (tools/florence/paint.py)
#endif
layout(location=0) out vec4 outColor;
${surfGLSL}
${FAR_ROOF_GLSL}
${masonryGLSL}
${CLAY_GLSL}
${LEAD_GLSL}
${COSTLY_GLSL}
void main(){
  if(vF>0.004){ float e=mask(vP.xz,2.9).r*0.42+mask(vP.zx,0.83).g*0.33+mask(vP.xz,0.29).b*0.25; if(e<0.18+vF*0.62) discard; }
  vec4 A=texelFetch(tSurf,ivec2(0,vM.x),0), J=texelFetch(tSurf,ivec2(1,vM.x),0), K=texelFetch(tSurf,ivec2(2,vM.x),0), R=texelFetch(tSurf,ivec2(3,vM.x),0), T2=texelFetch(tSurf,ivec2(4,vM.x),0), Tr=texelFetch(tSurf,ivec2(5,vM.x),0);
  int kind=int(R.w+0.5), id=int(A.x+0.5); vec3 N=normalize(vN), V=normalize(cameraPosition-vP); if(!gl_FrontFacing&&(TWO_SIDED||kind==3)) N=-N;
  vec4 g=vec4(dFdx(vT),dFdy(vT)); float fw=max(max(length(g.xy),length(g.zw)),1e-5); mat3 M=frameOf(N,vP,vT); Surface s=nibSurface(vP,N,cameraPosition);
  vec2 wp=abs(N.y)>0.6?vP.xz:vec2(dot(vP.xz,vec2(M[0].x,M[0].z)),vP.y); vec4 m1=mask(wp,13.0), m2=mask(rot2(wp,0.7),4.7); float ao=vC.a, wear=sat((ao-0.35)*1.5); vec3 c, n=vec3(0.0,0.0,1.0);
  if(kind==1){ uint seed=uint(dot(floor(N*20.0+20.5),vec3(1.0,41.0,1681.0)))&65535u; farRoof(s,vP,N,M,vT,g,vC,seed); outColor=litSurface(s,cameraPosition); return; }      // the town's own far roof, so that both look alike
  if(kind==4){ clayDome(s,vP,N,M,vT,g,vC); outColor=litSurface(s,cameraPosition); return; }      // the great dome
  if(kind==9){ float a=nibVN(wp*31.0+vP.zx*3.0), b=nibVN(wp*9.0+vec2(uFrameJit.w*0.55,-uFrameJit.w*0.35)), hot=smoothstep(0.30,0.85,a*0.6+b*0.55); s.albedo=mix(vec3(0.16,0.145,0.135),vec3(0.02),hot); s.rough=0.95; s.N=N; s.ao=ao; s.emissive=mix(vec3(0.10,0.010,0.0),vec3(1.0,0.30,0.045),hot)*hot*min(vC.r,1.3)*max(0.20*uKeyE.g,0.04); outColor=litSurface(s,cameraPosition); return; }      // live coals: they breathe slowly with the draught
#ifndef HANGS
  if(kind>=7){ if(kind==7) gilt(s,vP,N,M,vT,g,vC); else porphyry(s,vP,N,M,vT,g,vC); outColor=litSurface(s,cameraPosition); return; }
  if(kind==6){ leadGlass(s,vP,N,M,vT,g,vC); outColor=litSurface(s,cameraPosition); return; }
  if(kind==5){ vec4 gw=vec4(dFdx(wp),dFdy(wp)); Tex t=surf(id,wp,gw); c=texture(tPaint,vT*0.01).rgb*vC.rgb; float dark=1.0-sat(dot(c,vec3(1.1))); c*=mix(pat(id,t,1.0),vec3(1.0),dark*0.6)*mix(0.90,1.10,m1.r)*mix(0.95,1.05,m2.g);
    float run=smoothstep(0.50,0.85,mask(wp*vec2(1.0,0.16)+2.0,3.3).r*0.6+m2.r*0.4); c=mix(c,c*vec3(0.60,0.585,0.54),sat(run*0.75+(1.0-wear)*0.6)*K.z*0.5); s.albedo=max(c,vec3(0.003)); s.N=N; s.rough=clamp(R.x+R.y*t.r,0.05,1.0); s.spec=R.z; s.ao=ao; outColor=litSurface(s,cameraPosition); return; }
#endif
  vec2 q=vT; float tone=0.0, joint=0.0, cav=1.0; vec2 bn=vec2(0.0);
  if(J.x>0.0){ Block bk=ashlar(vT,uint(T2.w+0.5),J.xy,K.x); Face fc=faceOf(bk,vT,J.z,J.w,fw); q=vT+fc.off; tone=fc.tone; joint=fc.joint; bn=fc.n; cav=fc.cav; }
  Tex t=surf(id,q,g); c=A.yzw*pat(id,t,T2.z)*(1.0+tone*K.y); float r=t.r;
  if(T2.y>0.0&&fw<0.25){ int i2=int(T2.x+0.5); Tex t2=surf(i2,q*0.83+3.0,g*0.83); float w=smoothstep(0.42,0.66,m2.r*0.6+m1.g*0.4+(t2.h-0.5)*0.12)*T2.y; c=mix(c,A.yzw*0.92*pat(i2,t2,0.9),w); t.n=normalize(mix(t.n,t2.n,w)); t.h=mix(t.h,t2.h,w); r=mix(r,t2.r,w); }
  c*=mix(0.86,1.13,m1.r)*mix(0.94,1.06,m2.g); c=mix(c,c*0.45,joint);
  if(K.z>0.0){ float up=sat(N.y*1.4), run=smoothstep(0.50,0.85,mask(wp*vec2(1.0,0.16)+2.0,3.3).r*0.6+m2.r*0.4)*(1.0-up), k=sat(run*0.75+(1.0-wear)*0.6+up*0.45*m1.g)*K.z; c=mix(c,c*vec3(0.60,0.585,0.54),k*0.62); c=mix(c,vec3(0.075,0.068,0.058),smoothstep(0.62,0.9,(1.0-wear)*0.55+run*0.35)*0.40*K.z); }
  n=normalize(vec3(t.n.xy*K.w+bn*0.7,1.0)); s.albedo=max(c*vC.rgb,vec3(0.003)); s.N=normalize(M*n); s.rough=clamp(R.x+R.y*r,0.05,1.0); s.spec=R.z; s.ao=ao*cav; if(kind==2) s.metal=1.0; if(kind==3) s.trans=Tr.rgb*(Tr.w>0.5?s.albedo:vec3(1.0));
  outColor=litSurface(s,cameraPosition);
}`;
// the same swing for the shadow, for meshes laid together that hold hanging cloth
export const swayDepth = (mats) => new THREE.ShaderMaterial({ name: 'florence-one-depth', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { uBreeze: mats.air ?? { value: new THREE.Vector4(1.2, 0.5, 0.3, 0) } }, vertexShader: `in vec4 aMat; uniform vec4 uBreeze;\n${SWAY_GLSL}\nvoid main(){ vec4 w=modelMatrix*vec4(position,1.0); if(aMat.w>0.5){ float b=aMat.y*0.0246399; w.xyz+=clothSway(w.xyz,vec4(0.0,aMat.w*0.005,sin(b),cos(b))); } gl_Position=projectionMatrix*viewMatrix*w; }`, fragmentShader: 'layout(location=0) out vec4 c; void main(){ c=vec4(1.0); }' });
const paint = { value: new THREE.DataTexture(new Uint8Array([188, 182, 168, 255]), 1, 1) }; paint.value.colorSpace = THREE.SRGBColorSpace; paint.value.needsUpdate = true; let painting = null;
// the picture of the marbles; small = half the size
export const loadPaint = (base, small = false, aniso = 8) => painting ??= new THREE.TextureLoader().loadAsync(`${base}data/florence/landmarks/paint${small ? '_s' : ''}.webp`).then((t) => { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; paint.value = t; }).catch((e) => console.warn('painted marbles', e));
let last = null, table_ = null;
// hangs: the variant for things in the street, where cloth swings and leaves and rags are seen from behind
export function oneMaterial(mats, hangs = false) {
  if (last?.of !== mats) last = { of: mats }; const k = hangs ? 'h' : 'm'; if (last[k]) return last[k]; table_ ??= table();
  return (last[k] = mats.make({ name: hangs ? 'florence-one-hangs' : 'florence-one', vertexShader: VERT, fragmentShader: FRAG, vertexColors: true, side: THREE.DoubleSide, defines: { TWO_SIDED: hangs ? 'true' : 'false', ...(hangs ? { HANGS: 1 } : {}) }, uniforms: { tSurf: { value: table_ }, ...(hangs ? { uBreeze: mats.air ?? { value: new THREE.Vector4(1.2, 0.5, 0.3, 0) } } : { tPaint: paint }) } }));
}
export async function readSet(url) { const r = await fetch(url); if (!r.ok) return null; /* not there: the caller stays with the next lower model */ const b = new Uint8Array(await r.arrayBuffer()), n = new DataView(b.buffer).getUint32(4, true), H = JSON.parse(new TextDecoder().decode(b.subarray(8, 8 + n))); await MeshoptDecoder.ready; const out = {}; for (const [k, p] of Object.entries(H.parts)) out[k] = { ...p, bytes: b.subarray(8 + n + p.vo, 8 + n + p.vo + p.vl), index: b.subarray(8 + n + p.io, 8 + n + p.io + p.il) }; return out; }
const DYED = new Set(['cloth_awning', 'cloth_dyed'].map((n) => NAMES.indexOf(n)));
// -> plain arrays in metres, so that parts can also be laid together in one mesh
export function unpack(p) {
  const v = new Uint8Array(p.v * 20), I = new Uint32Array(p.i); MeshoptDecoder.decodeVertexBuffer(v, p.v, 20, p.bytes); MeshoptDecoder.decodeIndexBuffer(new Uint8Array(I.buffer), p.i, 4, p.index); const u = new Uint16Array(v.buffer), s = new Int16Array(v.buffer), b = new Int8Array(v.buffer), P = new Float32Array(p.v * 3), U = new Float32Array(p.v * 2), N = new Int8Array(p.v * 4), C = new Uint8Array(p.v * 4), M = new Uint8Array(p.v * 4);
  for (let i = 0; i < p.v; i++) { const o = i * 20, h = i * 10; for (let q = 0; q < 3; q++) { P[i * 3 + q] = p.lo[q] + u[h + q] * p.s; N[i * 4 + q] = b[o + 12 + q]; } M[i * 4] = u[h + 3]; M[i * 4 + 1] = DYED.has(u[h + 3]) ? 1 : 0; U[i * 2] = s[h + 4] * p.us; U[i * 2 + 1] = s[h + 5] * p.us; C.set(v.subarray(o + 16, o + 20), i * 4); }
  return { P, U, N, C, M, I };
}
export function geometry(a) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a.P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(a.N, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(a.U, 2)); g.setAttribute('color', new THREE.BufferAttribute(a.C, 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(a.M, 4)); g.setIndex(new THREE.BufferAttribute(a.I, 1)); g.computeBoundingSphere(); return g;
}
