// One unbroken line from real tiles to a painted plane, chosen by the size of a tile on the screen and not by metres, so that a sharper picture gets more by itself.
//   row pitch over 14 px   real tiles, three meshes: full (thickness, chips, mortar), middle, light
//   14 .. 5 px             raised rows, one barrel after another with its course steps; then plain rows
//   below                  the roof plane itself with the relief shader (roof.js), rows as light and shade until two share a pixel
// Nothing is stored per tile but two integers: which plane, which column and course. The vertex shader works out the rest from the lattice (lattice.js), the same numbers that
// the relief shader reads, and every step is lit by that one shader. Steps change over by the noise of the frame, pixel by pixel, over a fifth of their range.
import * as THREE from 'three';
import { KINDS, RIDGE, coppo, pan, latticeGLSL } from './lattice.js';
import { facadeGLSL, hash3, h01 } from './facade.js';
import { ROOF_FRAG } from './roof.js';

const N = 16, HW = 1024, F = (x) => { const t = String(+x); return /[.e]/.test(t) ? t : t + '.0'; };
export const CHAIN_VERT = /* glsl */`
invariant gl_Position;
in vec4 aV; in vec3 aM; in uvec2 aI; uniform highp sampler2D tPlanes;
out vec3 vP; out vec3 vNb; flat out uint vPl; out vec3 vPz;
#if ROOF_CHAIN==1
centroid out vec2 vQ; centroid out vec3 vNr; centroid out float vWhere; flat out ivec4 vId;
#endif
${facadeGLSL.slice(facadeGLSL.indexOf('uint fHash'), facadeGLSL.indexOf('const vec4 FS_A'))}
${latticeGLSL}
vec4 planeTexel(int i, int k){ return texelFetch(tPlanes,ivec2((i&63)*16+k,i>>6),0); }
// the crooked town: bend() of worker-geo.js, and the slope of its height
vec3 townBend(vec3 p, out vec2 dy){ float a=sin(p.x*0.113+p.z*0.071+1.7)*1.9, b=sin(p.z*0.127-p.x*0.059+0.4)*1.9, u=p.x+a, w=p.z+b, y=p.y; vec3 k=vec3(u*0.33+w*0.24+2.7,u*0.42-w*0.61+0.6,u*1.13+w*0.97+1.1); vec3 c=cos(k)*vec3(0.085,0.045,0.012); dy=vec2(dot(c,vec3(0.33,0.42,1.13)),dot(c,vec3(0.24,-0.61,0.97)));
  return vec3(0.040*sin(u*0.31+w*0.67+y*0.29)+0.026*sin(w*1.13-u*0.41-y*0.47+2.1)+0.012*sin(u*1.9+w*2.3+y*0.9+4.0),dot(sin(k),vec3(0.085,0.045,0.012)),0.040*sin(u*0.71-w*0.27+y*0.33+3.3)+0.026*sin(u*1.21+w*0.37+y*0.41+0.9)+0.012*sin(u*2.2-w*1.7-y*0.8+5.2)); }
float sagAt(Lat l, vec2 p){ return 0.015+0.024*sin(p.x*1.45+l.wob.x)*sin(p.y*0.9+l.wob.y)+0.011*sin(p.x*3.1+p.y*0.4+l.wob.y); }
float driftSlope(Lat l, vec2 p){ return 0.03302*cos(p.y*1.27+p.x*0.37+l.wob.y)+0.029*cos(p.y*2.9-p.x*0.9+l.wob.x); }
struct Put { vec4 a; vec3 s; float chip; uint h; };      // a: across, up the slope, turn, height; s: width, rise, tilt
Put coppoAt(Lat l, int c, int r){ Put o; uint h=fHash(l.seed,uint(c),uint(r)), g=fHash(l.seed^0x5bd1u,uint(c),uint(r)), hc=fHash(l.seed,uint(c),90001u); float a=fByte(g,0); bool slip=a<0.040*l.age+0.005; o.chip=!slip&&a<0.085*l.age+0.008?(fByte(g,2)<0.6?0.055:0.12):0.0; o.h=h;
  o.a=vec4((float(c)+(fByte(hc,0)-0.5)*0.10)*l.A.x+(fByte(h,1)-0.5)*0.018,float(r)*l.A.y+(fByte(hc,1)-0.5)*0.14+(fByte(h,0)-0.5)*0.072-(slip?0.05+0.11*fByte(g,1):0.0)+lWob(l,float(c)*l.A.x),(fByte(h,2)-0.5)*(slip?0.30:0.105),l.B.z+0.016+fByte(h,3)*0.018);
  o.a.y=max(o.a.y,-0.02-0.03*fByte(h,2)); o.s=vec3(0.93+0.13*fByte(g,2),0.88+0.24*fByte(g,3),0.05); return o; }
void main(){
  int pi=int(aI.x&0xfffffu), part=int((aI.x>>21)&3u), c=int(aI.y>>16)-32768, r=int(aI.y&0xffffu)-32768; vec4 P0=planeTexel(pi,0), P1=planeTexel(pi,1), P2=planeTexel(pi,2), P3=planeTexel(pi,3); vPl=aI.x; Lat l=latticeOf(int(P2.w)&3,uint(P0.w+0.5),P1.w); vec3 q; float sag=0.0;
#if ROOF_CHAIN==1
  Put o; vec3 b=vec3(0.0), n=vec3(0.0,0.0,1.0); float rn=aV.w; vWhere=aV.z>0.5?(aV.z>1.8?2.0:1.0):0.0; bool inner=aV.z>1.25;      // aV: across -1..1, along 0..1, 0 outside 1 cut edge 1.5 its inner line 2 inside, a random number of this corner
  if(part==0){ uint h=fHash(l.seed^0x3a7du,uint(c),uint(r)); float k=fByte(h,3), slip=k>0.955?0.05+(k-0.955)*2.0:0.0; o.h=h; o.chip=0.0; o.s=vec3(1.0,1.0,0.055); o.a=vec4((float(c)+0.5)*l.A.x+(fByte(h,1)-0.5)*0.020,max(float(r)*l.A.y+(fByte(h,0)-0.5)*0.06-slip+lWob(l,(float(c)+0.5)*l.A.x)-0.11,-0.045),(fByte(h,2)-0.5)*(slip>0.0?0.16:0.055),0.004+0.007*fByte(h,1));
    b=vec3(aV.x*l.A.x*0.4925,aV.y*(0.44+slip),inner?-0.004:0.020+(fract(rn+fByte(h,0)*3.0)-0.5)*0.007+(abs(aV.x)>0.9?0.018:0.0)); vWhere=min(vWhere,1.0); vQ=vec2(aV.x,b.y/l.A.y); }
  else { float wa, wb, R, L, th; if(part==1){ o=coppoAt(l,c,r); wa=l.A.w; wb=l.B.x; R=l.B.y; L=l.A.z; th=0.014; vQ.y=L/l.A.y; } else { int id=int(P2.w)>>2; uint h=fHash(l.seed,uint(id*131+r),777u); float s0=-0.03+float(r)*${F(RIDGE.L)}; o.h=h; o.chip=0.0; bool bed=part==3; o.s=vec3(bed?0.86+0.26*fByte(h,3):1.0,1.0,0.045);
      o.a=vec4((fByte(h,2)-0.5)*0.02,s0,(fByte(h,0)-0.5)*0.05,(c>0?0.050:0.095)+0.024*fByte(h,1)+0.014*sin(s0*1.1+float(id))-(bed?0.062+0.012*fByte(h,3):0.0)); wa=bed?0.212:${F(RIDGE.w)}; wb=bed?0.198:${F(RIDGE.w * 0.87)}; R=bed?0.110:${F(RIDGE.R)}; L=${F(RIDGE.L)}+(bed?0.02:0.06); th=bed?0.03:0.018; vQ.y=L/${F(RIDGE.L)}; }
    rn=fract(rn+fByte(o.h,1)*5.0+fByte(o.h,2)*3.0); float w=mix(wa,wb,aV.y), k=inner?1.0-th/w:1.0, an=aV.x*1.5707963, sl=1.0+(rn-0.5)*(part==3?0.24:0.035), sx=sin(an), cz=cos(an), cut=(1.0-aV.y)*(rn*0.005+o.chip*max(0.0,rn-0.15+(abs(aV.x-0.6)<0.4?0.8:0.0)));
    b=vec3(sx*w*k*sl,L*aV.y+cut,cz*R*(w/wa)*k*sl-(inner?th*0.4:0.0)); n=normalize(vec3(sx/w,0.0,cz/R)+vec3(0.0,0.0,1e-4))*(aV.z>1.8?-1.0:1.0); vQ=vec2(sx,vQ.y*aV.y+cut/l.A.y); }
  if(dot(aM,aM)>0.0) n=aM; vec2 t0=o.a.xy; float tu=o.a.z; if(part<2){ t0.x+=lDrift(l,o.a.xy); tu-=driftSlope(l,o.a.xy); sag=sagAt(l,t0); } float cs=cos(tu), sn=sin(tu); b.x*=o.s.x; b.z*=o.s.y;
  q=vec3(t0.x+cs*b.x-sn*b.y,t0.y+sn*b.x+cs*b.y,o.a.w+b.z-o.s.z*b.y); vNr=vec3(cs*n.x-sn*n.y,sn*n.x+cs*n.y+o.s.z*n.z,n.z); vId=ivec4(part,c,r,int(o.h));
#else
  // rows: aV.x where on the row (-1 .. 1 on the barrel, 2 the foot of the next row), aV.y which course, aV.z its lower 0 or upper 1 end, aV.w plain rows
  int j=r+int(aV.y+0.5); bool nx=aV.x>1.5; int cc=nx?c+1:c; Put o=coppoAt(l,cc,j); float x=nx?-1.0:aV.x, w=mix(l.A.w,l.B.x,aV.z*(l.A.y+0.09)/l.A.z), an=x*1.5707963; if(aV.w>0.5){ uint hc=fHash(l.seed,uint(cc),90001u); o.a=vec4((float(cc)+(fByte(hc,0)-0.5)*0.10)*l.A.x,max(float(j)*l.A.y,-0.03),0.0,0.009); w=0.5*(l.A.w+l.B.x); } else o.a.w-=0.016+l.B.z;
  bool foot=abs(x)>0.99; float z=foot?0.014:(aV.w>0.5?l.B.z*0.6:l.B.z-0.05*aV.z*(l.A.y+0.09))+o.a.w+l.B.y*(w/l.A.w)*cos(an); vec2 t0=vec2(o.a.x+sin(an)*w,o.a.y+(aV.w>0.5?0.0:aV.z*(l.A.y+0.09))); t0.x+=lDrift(l,vec2(o.a.x,t0.y)); sag=sagAt(l,t0); q=vec3(t0,z);
#endif
  vPz=q; vec3 W=P0.xyz+P1.xyz*q.x+P2.xyz*q.y+P3.xyz*(q.z+sag); vec2 dy=vec2(0.0);
#ifdef TOWN_BEND
  W+=townBend(W,dy);
#endif
  vNb=normalize(P3.xyz-P3.y*(P1.xyz*dot(dy,P1.xz)+P2.xyz*dot(dy,P2.xz))); vP=W; gl_Position=projectionMatrix*viewMatrix*vec4(W,1.0); }`;

// Depth first: tiles overlap three and four deep, and the surface shader is dear. This pass only decides which tile owns a pixel (bands, cut edges); then each pixel is shaded once
export const CHAIN_PRE = /* glsl */`
#include <nib_pars>
in vec3 vP; flat in uint vPl; in vec3 vPz; uniform highp sampler2D tPlanes; uniform vec4 uBand; layout(location=0) out vec4 outColor;
float sat1(float x){ return clamp(x,0.0,1.0); }
void main(){ float d=distance(cameraPosition,vP), no=NIB_NOISE; if((uBand.y>0.0&&sat1((d-uBand.x)/max(uBand.y-uBand.x,1e-3))<=no)||sat1((d-uBand.z)/max(uBand.w-uBand.z,1e-3))>no) discard;
  if((vPl&0x100000u)!=0u){ int i=int(vPl&0xfffffu); for(int k=8;k<15;k++){ vec4 e=texelFetch(tPlanes,ivec2((i&63)*16+k,i>>6),0); if(dot(e.xyz,vec3(vPz.xy,1.0))<-0.01) discard; } }
  outColor=vec4(0.0); }`;

// ---- base meshes: corners only say where on a tile they are
function mesh(V, M, I) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('aV', new THREE.Float32BufferAttribute(V, 4)); g.setAttribute('aM', new THREE.Float32BufferAttribute(M, 3)); g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(V.length / 4 * 3), 3)); g.setIndex(I); return g; }
const rnd = (a, b) => h01(hash3(a, b, 4711), 1);
function barrel(seg, rows, thick) {
  const V = [], M = [], I = [], n = seg + 1, put = (x, y, w, m = [0, 0, 0], i = 0) => { V.push(x, y, w, rnd(i, Math.round(y * 9))); M.push(...m); return V.length / 4 - 1; };
  const sheet = (w) => { const b = V.length / 4; for (let j = 0; j <= rows; j++) for (let i = 0; i <= seg; i++) put(i / seg * 2 - 1, j / rows, w, undefined, i); for (let j = 0; j < rows; j++) for (let i = 0; i < seg; i++) { const q = b + j * n + i; w ? I.push(q, q + n, q + 1, q + 1, q + n, q + n + 1) : I.push(q, q + 1, q + n, q + 1, q + n + 1, q + n); } }; sheet(0);
  if (thick) { sheet(2); for (let i = 0; i < seg; i++) { const m = [0, -1, 0], a = put(i / seg * 2 - 1, 0, 1, m, i), b = put((i + 1) / seg * 2 - 1, 0, 1, m, i + 1), c = put(i / seg * 2 - 1, 0, 1.5, m, i), d = put((i + 1) / seg * 2 - 1, 0, 1.5, m, i + 1); I.push(a, c, b, b, c, d); }
    for (const x of [-1, 1]) for (let j = 0; j < rows; j++) { const m = [0, 0, -1], i = x < 0 ? 0 : seg, a = put(x, j / rows, 1, m, i), b = put(x, (j + 1) / rows, 1, m, i), c = put(x, j / rows, 1.5, m, i), d = put(x, (j + 1) / rows, 1.5, m, i); x > 0 ? I.push(a, b, c, b, d, c) : I.push(a, c, b, b, c, d); } }
  return mesh(V, M, I); }
function tray(nx, ny, lip) { const V = [], M = [], I = []; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { V.push(i / nx * 2 - 1, j / ny, 0, rnd(i, j)); M.push(0, 0, 0); } for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = j * (nx + 1) + i; I.push(q, q + 1, q + nx + 1, q + 1, q + nx + 2, q + nx + 1); }
  if (lip) for (let i = 0; i < nx; i++) { const s = V.length / 4; for (const k of [i, i + 1]) for (const w of [1, 1.5]) { V.push(k / nx * 2 - 1, 0, w, rnd(k, 0)); M.push(0, -1, 0); } I.push(s, s + 1, s + 2, s + 1, s + 3, s + 2); } return mesh(V, M, I); }
function rows(across, rings, plain) { const V = [], M = [], I = [], n = across.length; for (const [j, e] of rings) for (const x of across) { V.push(x, j, e, plain ? 1 : 0); M.push(0, 0, 0); } for (let j = 0; j < rings.length - 1; j++) for (let i = 0; i < n - 1; i++) { const q = j * n + i; I.push(q, q + 1, q + n, q + 1, q + n + 1, q + n); } return mesh(V, M, I); }

// px: row pitch on the screen where each step ends: full, middle, light tiles, stepped rows, plain rows
const PX = { low: null, medium: [120, 60, 26, 14, 9], high: [94, 41, 14, 9, 5], ultra: [94, 41, 13, 8, 4.5], cine: [94, 41, 14, 9, 5] };
const CAP = { medium: 0.5, high: 1, ultra: 2, cine: 8 };
const LIST = [['full', 6000], ['middle', 12000], ['light', 40000], ['trayF', 9000], ['trayL', 48000], ['ridgeF', 2500], ['ridgeL', 14000], ['bed', 2500], ['bedL', 14000], ['step', 26000], ['plain', 34000]];

// wrap(fragment): the city's own additions to a surface shader (tiles.js withCity). bend: houses follow the crooked town
export function createRoofChain({ mats, engine, quality = 'high', group, wrap = (f) => f, uniforms = {}, bend = true, px = PX[quality], cap = CAP[quality] ?? 1 }) {
  if (!px) return null;
  const K = KINDS[0], P = K.P, planesU = { value: null }, free = [], units = new Map(); let rowsN = 32, data = new Float32Array(HW * rowsN * 4), tex = null, top = 0, sig = 0, hash = 0;
  const newTex = () => { tex?.dispose(); tex = new THREE.DataTexture(data, HW, rowsN, THREE.RGBAFormat, THREE.FloatType); tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true; planesU.value = tex; }; newTex();
  const slot = () => { if (free.length) return free.pop(); if (top >= rowsN * 64) { rowsN *= 2; const d = new Float32Array(HW * rowsN * 4); d.set(data); data = d; newTex(); } return top++; };
  const band = { value: new THREE.Vector4() }, frag = wrap(ROOF_FRAG), mat = (k, pre) => mats.make({ name: (k === 1 ? 'chain-tiles' : 'chain-rows') + (pre ? '-depth' : ''), vertexShader: CHAIN_VERT, fragmentShader: pre ? CHAIN_PRE : frag, side: THREE.DoubleSide, colorWrite: !pre, depthWrite: !!pre, depthFunc: pre ? THREE.LessEqualDepth : THREE.EqualDepth, uniforms: { ...uniforms, tPlanes: planesU, uBand: band }, defines: { ROOF_CHAIN: k, ROOF_PRE: 1, ...(bend ? { TOWN_BEND: 1 } : {}) } }), tiles = mat(1), strips = mat(2), tilesD = mat(1, true), stripsD = mat(2, true);
  const four = [[0, 0], [0, 1], [1, 0], [1, 1], [2, 0], [2, 1], [3, 0], [3, 1]], geo = { full: barrel(12, 4, true), middle: barrel(6, 2, false), light: barrel(4, 1, false), trayF: tray(4, 3, true), trayL: tray(1, 1, false), ridgeF: barrel(12, 4, true), ridgeL: barrel(4, 1, false), bed: barrel(12, 6, false), bedL: barrel(4, 1, false), step: rows([-1, -0.45, 0.45, 1, 2], four, false), plain: rows([-1, 0, 1, 2], [[0, 0], [4, 0], [8, 0]], true) };
  const G = group || new THREE.Group(), lists = {}, order = [];
  for (const [name, n] of LIST) { const size = Math.ceil(n * cap), a = new THREE.InstancedBufferAttribute(new Uint32Array(size * 2), 2); a.setUsage(THREE.DynamicDrawUsage); a.gpuType = THREE.IntType; geo[name].setAttribute('aI', a); geo[name].instanceCount = 0; const m = new THREE.Mesh(geo[name], name === 'step' || name === 'plain' ? strips : tiles), L = { name, a, arr: a.array, n: 0, size, m, band: new THREE.Vector4(), tris: geo[name].index.count / 3 };
    m.name = 'roof-' + name; m.frustumCulled = false; m.matrixAutoUpdate = false; m.userData.noMirror = true; m.visible = false; m.onBeforeRender = (r, s, c, g, mt) => { if (!mt.uniforms?.uBand) return; mt.uniforms.uBand.value = L.band; mt.uniformsNeedUpdate = true; }; G.add(m); const z = L.z = new THREE.Mesh(geo[name], m.material === strips ? stripsD : tilesD); z.name = m.name + '-depth'; z.frustumCulled = false; z.matrixAutoUpdate = false; z.userData.noMirror = true; z.visible = false; z.renderOrder = -5; z.onBeforeRender = m.onBeforeRender; G.add(z); lists[name] = L; order.push(L); }

  const V3 = (p) => (p.isVector3 ? p.clone() : new THREE.Vector3(p[0], p[1], p[2]));
  function record(i, org, T, B, U, seed, age, tag, lines, clip) { const d = data, q = ((i >> 6) * HW + (i & 63) * 16) * 4, w = (k, a, b, c, e) => { d[q + k * 4] = a; d[q + k * 4 + 1] = b; d[q + k * 4 + 2] = c; d[q + k * 4 + 3] = e; };
    w(0, org.x, org.y, org.z, seed); w(1, T.x, T.y, T.z, age); w(2, B.x, B.y, B.z, tag); w(3, U.x, U.y, U.z, 0); for (let k = 0; k < 4; k++) lines[k] ? w(4 + k, ...lines[k], 0) : w(4 + k, 0, 0, 60, 0); for (let k = 0; k < 7; k++) clip[k] ? w(8 + k, ...clip[k], 0) : w(8 + k, 0, 0, 1e3, 0); }
  // planes: as buildRoofTiles takes them: { pts, uv, seed, kind, age, cx, cz }
  function add(key, planes) { if (units.has(key)) return; const U = { P: [], c: new THREE.Vector3(), r: 0 }, box = new THREE.Box3(), houses = new Map();
    for (const pl of planes) { const pts = pl.pts.map(V3), uv = pl.uv, n = pts.length; if (n < 3) continue; const nrm = new THREE.Vector3(); for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % n]; nrm.x += (a.y - b.y) * (a.z + b.z); nrm.y += (a.z - b.z) * (a.x + b.x); nrm.z += (a.x - b.x) * (a.y + b.y); } if (nrm.y < 0) nrm.negate(); nrm.normalize();
      let bi = 2, bd = 0; const [u0, v0] = uv[0], du1 = uv[1][0] - u0, dv1 = uv[1][1] - v0; for (let i = 2; i < n; i++) { const e = Math.abs(du1 * (uv[i][1] - v0) - (uv[i][0] - u0) * dv1); if (e > bd) { bd = e; bi = i; } } if (bd < 0.05) continue;
      const ab = pts[1].clone().sub(pts[0]), ac = pts[bi].clone().sub(pts[0]), du2 = uv[bi][0] - u0, dv2 = uv[bi][1] - v0, det = du1 * dv2 - du2 * dv1, T = ab.clone().multiplyScalar(dv2 / det).addScaledVector(ac, -dv1 / det), B = ac.clone().multiplyScalar(du1 / det).addScaledVector(ab, -du2 / det), org = pts[0].clone().addScaledVector(T, -u0).addScaledVector(B, -v0);
      let area = 0, u1 = 1e9, u2 = -1e9, v1 = 1e9, v2 = -1e9; for (let i = 0; i < n; i++) { const [a, b] = uv[i], [c, d] = uv[(i + 1) % n]; area += a * d - c * b; u1 = Math.min(u1, a); u2 = Math.max(u2, a); v1 = Math.min(v1, b); v2 = Math.max(v2, b); } const sg = area < 0 ? -1 : 1, age = Math.min(0.99, pl.age ?? 0.6), edges = [];
      for (let i = 0; i < n; i++) { const a = uv[i], b = uv[(i + 1) % n], len = Math.hypot(b[0] - a[0], b[1] - a[1]); if (len < 0.05) continue; const nx = -(b[1] - a[1]) / len * sg, ny = (b[0] - a[0]) / len * sg, flat = Math.abs(b[1] - a[1]) < 0.02 * len; edges.push({ l: [nx, ny, -(nx * a[0] + ny * a[1])], len, eave: flat && ny > 0 && a[1] < v1 + 0.05, flat, a: pts[i], b: pts[(i + 1) % n], um: (a[0] + b[0]) / 2, two: false }); }
      const p = { i: slot(), org, T, B, N: nrm, seed: pl.seed, age, kind: pl.kind > 1 ? 0 : pl.kind || 0, edges, uv: [u1, u2, v1, v2], cl: null, c: new THREE.Vector3(), r: 0, line: 0 }; pts.forEach((q) => { p.c.addScaledVector(q, 1 / n); box.expandByPoint(q); }); pts.forEach((q) => { p.r = Math.max(p.r, q.distanceTo(p.c)); }); U.P.push(p); const hk = pl.seed + ',' + (pl.cx ?? 0).toFixed(1) + ',' + (pl.cz ?? 0).toFixed(1); (houses.get(hk) || houses.set(hk, []).get(hk)).push(p); }
    // where one slope goes on, or two make a valley, no covers lie
    // ridges and hips are where two planes of one house meet; an open upper edge gets its row of covers too
    for (const H of houses.values()) { const done = []; let id = 0; for (const p of H) for (const e of p.edges) if (!e.eave) { const q = done.find((x) => Math.min(x.e.a.distanceTo(e.a) + x.e.b.distanceTo(e.b), x.e.a.distanceTo(e.b) + x.e.b.distanceTo(e.a)) < 0.25); if (q) { q.e.two = e.two = true; const off = p.c.clone().sub(q.p.c).dot(q.p.N); if (!e.flat && (p.N.dot(q.p.N) > 0.995 || off > 0)) q.e.none = e.none = true; q.n.add(p.N); } else done.push({ e, p, n: p.N.clone() }); }
      for (const p of H) { const lines = [null, null, null, null], um = (p.uv[0] + p.uv[1]) / 2, put = (k, e) => { if (!lines[k] || lines[k].len < e.len) { lines[k] = e.l; lines[k].len = e.len; } }; for (const e of p.edges) if (!e.eave && !e.none) put(e.flat ? 0 : e.two ? (e.um < um ? 1 : 2) : 3, e); record(p.i, p.org, p.T, p.B, p.N, p.seed, p.age, p.kind, lines, p.edges.filter((e) => !e.eave).map((e) => e.l)); }
      for (const d of done) { const e = d.e, lo = e.a.y <= e.b.y ? e.a : e.b, hi = lo === e.a ? e.b : e.a, D = hi.clone().sub(lo), len = D.length(); if (len < 0.5 || e.none) continue; D.multiplyScalar(1 / len); const up = d.n.clone().normalize(); up.addScaledVector(D, -up.dot(D)).normalize(); const side = new THREE.Vector3().crossVectors(D, up).normalize(), rake = !e.two && !e.flat, i = slot(); id++; record(i, lo, side, D, up, d.p.seed, d.p.age, id * 4, [], []);
        const cnt = Math.max(1, Math.round((len - 0.1) / RIDGE.L)), w = new Uint32Array(cnt * 2), wb = new Uint32Array(rake ? 0 : cnt * 2); for (let k = 0; k < cnt; k++) { w[k * 2] = (i | 2 << 21) >>> 0; w[k * 2 + 1] = ((32768 + (rake ? 1 : 0)) << 16 | (32768 + k)) >>> 0; if (!rake) { wb[k * 2] = (i | 3 << 21) >>> 0; wb[k * 2 + 1] = w[k * 2 + 1]; } } U.P.push({ i, line: 1, c: lo.clone().add(hi).multiplyScalar(0.5), r: len / 2 + 0.3, w, wb }); } }
    if (!box.isEmpty()) { box.getCenter(U.c); U.r = box.min.distanceTo(box.max) / 2 + 1; } tex.needsUpdate = true; units.set(key, U); sig = 0; }
  function remove(key) { const U = units.get(key); if (!U) return; for (const p of U.P) free.push(p.i); units.delete(key); sig = 0; }

  // ---- 16 x 16 tiles
  const inside = (p, u, v) => { let d = 1e9; for (const e of p.edges) if (!e.eave) d = Math.min(d, e.l[0] * u + e.l[1] * v + e.l[2]); return d; }, buf = new Uint32Array(N * N * 2 + 64), word = (c, r) => ((c + 32768) << 16 | (r + 32768)) >>> 0;
  function clusters(p) { const [u1, u2, , v2] = p.uv, L = [], c1 = Math.floor(u1 / P) - 1, c2 = Math.ceil(u2 / P) + 1, r1 = -1, r2 = Math.ceil(v2 / K.E) + 1; for (let c = Math.floor(c1 / N) * N; c <= c2; c += N) for (let r = Math.floor(r1 / N) * N; r <= r2; r += N) { const a = Math.max(c, c1), b = Math.min(c + N, c2 + 1), s = Math.max(r, r1), t = Math.min(r + N, r2 + 1); if (b <= a || t <= s) continue; const u = (a + b) / 2 * P, v = (s + t) / 2 * K.E, R = Math.hypot((b - a) * P, (t - s) * K.E) / 2 + 0.35; if (inside(p, u, v) < -R) continue; L.push({ a, b, s, t, r: R, eave: s <= 0, c: p.org.clone().addScaledVector(p.T, u).addScaledVector(p.B, v), tiles: null, trays: null, step: null, plain: null }); } return L; }
  function fill(p, q, what) { let n = 0; const id = p.i, put = (d, part, c, r) => { buf[n++] = (id | (d < 0.75 ? 1 << 20 : 0) | part << 21) >>> 0; buf[n++] = word(c, r); };
    if (what === 'tiles') { for (let c = q.a; c < q.b; c++) for (let r = q.s; r < q.t; r++) { const t = coppo(p.kind, p.seed, c, r, p.age); if (t.state === 2 || t.v < -K.E * 0.62) continue; const d = inside(p, t.x, t.v + 0.2); if (d > -0.25) put(d, 1, c, r); } }
    else if (what === 'trays') { for (let c = q.a; c < q.b; c++) for (let r = q.s; r < q.t; r++) { const t = pan(p.kind, p.seed, c, r); if (t.v < -K.E * 0.75) continue; const d = inside(p, t.x, t.v + 0.2); if (d > -0.28) put(d, 0, c, r); } }
    else { const st = what === 'step' ? 4 : 8, h = st * K.E / 2; for (let c = q.a; c < q.b; c++) for (let r = Math.floor(q.s / st) * st; r < q.t; r += st) { const d = inside(p, (c + 0.5) * P, r * K.E + h); if (d > -h - 0.4) put(d - h - 0.4, 0, c, r); } }
    return (q[what] = buf.slice(0, n)); }

  const eye = new THREE.Vector3(), M4 = new THREE.Matrix4(), view = new THREE.Frustum(), ball = new THREE.Sphere(), D = [0, 0, 0, 0, 0], size = new THREE.Vector2(), S = { triangles: 0, tiles: 0, squeeze: 1, focal: 0, width: 0 };
  const seen = (c, r) => { ball.center.copy(c); ball.radius = r; return view.intersectsSphere(ball); };
  const push = (L, w) => { if (L.n + w.length / 2 > L.size) return false; L.arr.set(w, L.n * 2); L.n += w.length / 2; return true; };
  function choose(k) { for (const L of order) L.n = 0; hash = 17; for (let i = 0; i < 5; i++) D[i] = P * S.focal / px[i] * k; const far = D[4], A = 1.1, Z = 0.9;
    for (const U of units.values()) { if (U.c.distanceTo(eye) - U.r > far || !seen(U.c, U.r)) continue;
      for (const p of U.P) { const pd = p.c.distanceTo(eye); if (pd - p.r > far || !seen(p.c, p.r + 0.4)) continue;
        if (p.line) { const n = Math.max(0, pd - p.r), f = pd + p.r; if (n < D[1] * A && (!push(lists.ridgeF, p.w) || !push(lists.bed, p.wb))) return false; if (f > D[1] * Z && (!push(lists.ridgeL, p.w) || (n < D[2] * A && !push(lists.bedL, p.wb)))) return false; hash = Math.imul(hash, 31) + p.i * 8 + (n < D[1] * A ? 1 : 0) + (f > D[1] * Z ? 2 : 0) + (n < D[2] * A ? 4 : 0) | 0; continue; }
        const side = (eye.x - p.org.x) * p.N.x + (eye.y - p.org.y) * p.N.y + (eye.z - p.org.z) * p.N.z; p.cl || (p.cl = clusters(p));
        for (const q of p.cl) { const d = q.c.distanceTo(eye), n = Math.max(0, d - q.r), f = d + q.r; if (n > far || (side < -0.3 && !(q.eave && n < D[1])) || !seen(q.c, q.r)) continue; let m = 0;
          if (n < D[0] * A) { m |= 1; if (!push(lists.full, q.tiles || fill(p, q, 'tiles'))) return false; } if (n < D[1] * A && f > D[0] * Z) { m |= 2; if (!push(lists.middle, q.tiles || fill(p, q, 'tiles'))) return false; } if (n < D[2] * A && f > D[1] * Z) { m |= 4; if (!push(lists.light, q.tiles || fill(p, q, 'tiles'))) return false; }
          if (n < D[0] * A) { if (!push(lists.trayF, q.trays || fill(p, q, 'trays'))) return false; } if (n < D[2] * A && f > D[0] * Z) { if (!push(lists.trayL, q.trays || fill(p, q, 'trays'))) return false; }
          if (n < D[3] * A && f > D[2] * Z) { m |= 8; if (!push(lists.step, q.step || fill(p, q, 'step'))) return false; } if (n < D[4] && f > D[3] * Z) { m |= 16; if (!push(lists.plain, q.plain || fill(p, q, 'plain'))) return false; }
          hash = Math.imul(hash, 31) + (p.i * 64 + q.a * 7 + q.s) * 32 + m | 0; } } } return true; }
  let ease = 1;      // share of the distances that the lists have room for; it moves by less than a hundredth a picture, so that no roof is ever seen to change
  const setBand = (n, a, c) => lists[n].band.set(a < 0 ? 0 : D[a] * 0.9, a < 0 ? 0 : D[a] * 1.1, c < 4 ? D[c] * 0.9 : D[c] * 0.85, c < 4 ? D[c] * 1.1 : D[c]);
  // call before every frame with the camera that draws it
  function update(camera) { camera.updateMatrixWorld(); eye.setFromMatrixPosition(camera.matrixWorld); view.setFromProjectionMatrix(M4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); engine.renderer.getDrawingBufferSize(size); S.focal = camera.projectionMatrix.elements[0] * (S.width || size.x) / 2;
    let k = ease, ok = choose(k); while (!ok && k > 0.05) { k *= 0.97; ok = choose(k); } let full = 0; for (const L of order) full = Math.max(full, L.n / L.size); ease = !ok || full > 0.93 ? k * 0.994 : full < 0.82 ? Math.min(1, k * 1.004) : k; S.squeeze = k;
    setBand('full', -1, 0); setBand('middle', 0, 1); setBand('light', 1, 2); setBand('trayF', -1, 0); setBand('trayL', 0, 2); setBand('ridgeF', -1, 1); setBand('bed', -1, 1); setBand('ridgeL', 1, 4); setBand('bedL', 1, 2); setBand('step', 2, 3); setBand('plain', 3, 4); mats.uniforms.uChain.value.set(D[4] * 0.85, D[4], units.size ? 1 : 0, 0); mats.uniforms.uChainEye.value.copy(eye);
    if (hash !== sig || !sig) { sig = hash; S.triangles = S.tiles = 0; for (const L of order) { L.m.visible = L.z.visible = L.n > 0; L.m.geometry.instanceCount = L.n; L.a.clearUpdateRanges(); if (L.n) { L.a.addUpdateRange(0, L.n * 2); L.a.needsUpdate = true; } S.triangles += L.n * L.tris; if (L.name !== 'step' && L.name !== 'plain') S.tiles += L.n; } } return S; }
  return { group: G, add, remove, has: (k) => units.has(k), update, stats: S, lists, materials: [tiles, strips, tilesD, stripsD], get distances() { return [...D]; }, setWidth(w) { S.width = w; }, dispose() { mats.uniforms.uChain.value.z = 0; for (const L of order) { G.remove(L.m, L.z); L.m.geometry.dispose(); } for (const m of [tiles, strips, tilesD, stripsD]) m.dispose(); tex.dispose(); units.clear(); } };
}
