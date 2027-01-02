// The sandstone quarries of Monte Ceceri as real rock. Broken blocks lie along the height lines of the steep faces, bed upon bed, as the terrain gives them; spoil and
// fallen pieces gather at the foot. The terrain itself is the city engineer's: buildQuarry only reads heightAt. Everything from seeds, nothing from the clock.
import * as THREE from 'three';
import { surfGLSL } from './surf.glsl.js';
import { hash3, h01 } from './facade.js';

// x, z, radius: the same places as QUARRIES in tools/geo/terrain.py
export const QUARRIES = [[3790, -3090, 62], [3905, -3010, 74], [4030, -3050, 55], [3725, -3230, 48], [3990, -2890, 50], [4170, -3000, 58]];
const BUDGET = { low: null, medium: { n: 2, near: 60, fallen: 160, pits: 2, far: 900 }, high: { n: 5, near: 110, fallen: 420, pits: 3, far: 1500 }, ultra: { n: 4, near: 200, fallen: 900, pits: 6, far: 2600 }, cine: { n: 12, near: 170, fallen: 2200, pits: 6, far: 9000 } };

const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0), ((s ^ (s >>> 13)) >>> 0) / 4294967296);
const vn = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), h = (a, b) => h01(hash3(a | 0, b | 0, s), 1); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
// one broken block, about 1 x 1 x 1, y up along the beds: a box cut by a few planes of fracture, stepped along its beds, creased where it broke
export function block(seed, n, round) {
  const r = rng(seed * 7919 + 13), cuts = []; for (let i = 0; i < 9; i++) { const v = new THREE.Vector3(r() * 2 - 1, (r() * 2 - 1) * 0.6, r() * 2 - 1).normalize(); const reach = (Math.abs(v.x) + Math.abs(v.y) + Math.abs(v.z)) * 0.5; cuts.push([v, reach * (round ? 0.60 + 0.18 * r() : 0.70 + 0.24 * r())]); }
  const g = new THREE.BoxGeometry(1, 1, 1, n, n, n), P = g.attributes.position, v = new THREE.Vector3(), beds = Array.from({ length: 6 }, () => (r() - 0.5) * 0.07), off = r() * 50;
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const b = Math.min(5, Math.max(0, Math.floor((v.y + 0.5) * 6 + (vn(v.x * 3 + off, v.z * 3, seed) - 0.5)))), k = 1 + beds[b]; v.x *= k; v.z *= k;
    for (const [c, d] of cuts) { const e = v.dot(c) - d; if (e > 0) v.addScaledVector(c, -e); }
    const q = 0.085, a = vn(v.x * 3.1 + off, v.y * 4 + v.z * 3.3, seed + 1) - 0.5, b2 = vn(v.z * 3.1 + off, v.y * 4 - v.x * 3.3, seed + 2) - 0.5, c2 = vn(v.x * 2.7 + 9, v.z * 2.7 + off, seed + 3) - 0.5; v.x += a * q; v.z += b2 * q; v.y += c2 * q * 0.8; P.setXYZ(i, v.x, v.y, v.z); }
  // creased normals: faces that meet at more than 32 degrees keep their edge
  const s = g.toNonIndexed(), Q = s.attributes.position, m = new Map(), F = [], A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), key = (i) => Math.round(Q.getX(i) * 4e3) + ',' + Math.round(Q.getY(i) * 4e3) + ',' + Math.round(Q.getZ(i) * 4e3);
  for (let i = 0; i < Q.count; i += 3) { A.fromBufferAttribute(Q, i); B.fromBufferAttribute(Q, i + 1).sub(A); C.fromBufferAttribute(Q, i + 2).sub(A); const f = B.clone().cross(C), l = f.length(); F.push([f, l > 1e-12 ? f.clone().divideScalar(l) : new THREE.Vector3(0, 1, 0)]); for (let k = 0; k < 3; k++) { const t = key(i + k); (m.get(t) || m.set(t, []).get(t)).push(i / 3); } }
  const N = new Float32Array(Q.count * 3), cos = Math.cos(0.56); for (let i = 0; i < Q.count; i++) { const f = F[(i / 3) | 0]; A.set(0, 0, 0); for (const t of m.get(key(i))) if (F[t][1].dot(f[1]) > cos) A.add(F[t][0]); if (A.lengthSq() < 1e-16) A.copy(f[1]); A.normalize().toArray(N, i * 3); }
  s.setAttribute('normal', new THREE.BufferAttribute(N, 3)); s.deleteAttribute('uv'); g.dispose(); return s;
}
export const ROCK_VERT = /* glsl */`
in vec4 aRock; out vec3 vP; out vec3 vN; out vec3 vL; flat out vec4 vR;
void main(){ mat3 m=mat3(instanceMatrix); vec4 w=modelMatrix*(instanceMatrix*vec4(position,1.0)); vP=w.xyz; vN=normalize(m*(normal/vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2])))); vL=position; vR=aRock; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const ROCK_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec3 vL; flat in vec4 vR; layout(location=0) out vec4 outColor;
${surfGLSL}
void main(){
  vec3 N=normalize(vN), dx=dFdx(vP), dy=dFdy(vP), w=pow(abs(N),vec3(6.0)), P=vP+vR.x*17.0; w/=w.x+w.y+w.z; float fw=max(length(dx),length(dy)); vec3 c=vec3(0.0), n=vec3(0.0); float h=0.0, r=0.0;
  for(int i=0;i<3;i++){ float k=w[i]; if(k<0.06) continue; vec2 uv=i==0?P.zy:i==1?P.xz:P.xy; vec4 g=i==0?vec4(dx.zy,dy.zy):i==1?vec4(dx.xz,dy.xz):vec4(dx.xy,dy.xy); 
    Tex a=surf2(L_STONE_HEWN,uv*0.62,g*0.62,0.0,i==1?1.0:3.1416,1.0), b=surf(L_STONE_FINE,uv*1.7+3.0,g*1.7); vec2 t=a.n.xy*1.15+b.n.xy*0.55; n+=k*(i==0?vec3(0.0,t.y,t.x):i==1?vec3(t.x,0.0,t.y):vec3(t.x,t.y,0.0)); c+=k*pat(L_STONE_HEWN,a,1.05)*pat(L_STONE_FINE,b,0.8); h+=k*(a.h*0.6+b.h*0.4); r+=k*b.r; }
  // blue-grey where freshly split, tan where weather has opened it, rust along the beds
  float fresh=vR.y, m1=vn(P.xz/2.3+P.y*0.4,81u), m2=vn(vec2(P.x+P.z,P.y*2.6)/0.8,82u), bed=vn(vec2((P.x+P.z)*0.5,P.y*15.0+vn(P.xz*1.7,83u)*2.0),84u); vec3 tint=mix(vec3(0.262,0.232,0.178),vec3(0.202,0.198,0.186),smoothstep(0.45,0.8,fresh+(m1-0.5)*0.4))*mix(0.78,1.18,vR.z);
  c*=tint*mix(vec3(1.0),vec3(1.18,0.93,0.70),0.6*smoothstep(0.58,0.78,m2)); c*=1.0+(bed-0.5)*0.24*(1.0-w.y)*(1.0-smoothstep(0.01,0.05,fw));
  float run=smoothstep(0.52,0.78,vn(vec2(dot(P.xz,vec2(1.0,0.7))*2.3,P.y*0.30),85u))*(1.0-smoothstep(0.3,0.7,N.y)); c=mix(c,vec3(0.050,0.049,0.045)*(0.8+0.5*h),run*0.60);                    // black runs of algae where water comes down
  float up=smoothstep(0.45,0.85,N.y+(h-0.5)*0.3), lm=smoothstep(0.50,0.66,vn(P.xz/0.37+P.y,86u)*0.55+vn(P.xz/0.11,87u)*0.25+m1*0.25)*mix(0.25,0.9,up)*(1.0-0.7*fresh); if(lm>0.01){ vec2 lu=(P.xz+P.yy*vec2(0.7,0.3))*1.3; Tex l=surf(L_LICHEN,lu,vec4(dx.xz+dx.yy*vec2(0.7,0.3),dy.xz+dy.yy*vec2(0.7,0.3))*1.3); c=mix(c,l.c*vec3(1.05,1.0,0.92),lm*0.75*smoothstep(0.3,0.6,l.h)); }
  float soil=smoothstep(0.60,0.92,N.y)*smoothstep(0.44,0.66,vn(P.xz/0.9,88u)*0.6+(0.5-h)*0.35+m1*0.3); if(soil>0.01){ Tex e=surf(L_GRASS_DRY,P.xz,vec4(dx.xz,dy.xz)), d=surf(L_ROAD,P.xz,vec4(dx.xz,dy.xz)); c=mix(c,mix(d.c*0.9,e.c*0.85,smoothstep(0.4,0.7,m2)),soil); n=mix(n,vec3(e.n.x,0.0,e.n.y),soil); }
  float foot=smoothstep(-0.52,-0.15,vL.y+(h-0.5)*0.2); c=mix(c*vec3(0.70,0.66,0.58),c,foot);
  Surface s=nibSurface(vP,N,cameraPosition); s.N=normalize(N+(n-N*dot(n,N))*mix(1.0,0.5,smoothstep(0.02,0.2,fw))); s.albedo=max(c,vec3(0.004)); s.rough=clamp(0.70+0.25*r-0.12*run,0.5,1.0); s.spec=0.035; s.ao=mix(0.45,1.0,foot)*mix(0.62,1.0,smoothstep(0.12,0.55,h)); outColor=litSurface(s,cameraPosition); }`;

export function buildQuarry({ heightAt, make, engine, quality = 'high', start = [3850, -3150] }) {
  const root = new THREE.Group(), B = BUDGET[quality]; root.name = 'quarry'; root.userData.blocks = 0; if (!B) return root;
  const mat = make({ name: 'quarry-rock', vertexShader: ROCK_VERT, fragmentShader: ROCK_FRAG }), VAR = quality === 'cine' ? 12 : 7, geo = [B.n, Math.max(2, B.n >> 1)].map((n) => Array.from({ length: VAR }, (_, i) => block(i + 1, n, i >= VAR - 3)));
  const pits = QUARRIES.map((q, i) => [q, i, Math.hypot(q[0] - start[0], q[1] - start[1])]).sort((a, b) => a[2] - b[2]).slice(0, B.pits), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), O = new THREE.Vector3(), Z = new THREE.Vector3();
  for (const [[cx, cz, R0], id] of pits) {
    const R = R0 * 1.3, g = 1.4, n = Math.ceil(2 * R / g) + 3, H = new Float32Array(n * n), r = rng(id * 977 + 5), at = (i, j) => H[j * n + i]; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) H[j * n + i] = heightAt(cx - R + i * g, cz - R + j * g);
    const list = [[], []], out = (big, x, y, z, w, h, d, yaw, px, pz) => { E.set(px, yaw, pz); Q.setFromEuler(E); M.compose(O.set(x - cx, y, z - cz), Q, Z.set(w, h, d)); const near = Math.hypot(x - start[0], z - start[1]) < B.near ? 0 : 1; list[near].push([M.clone(), (r() * VAR) | 0, r(), r() < 0.35 ? 0.5 + 0.5 * r() : 0.4 * r(), r(), big]); };
    const beds = []; let lo = 1e9, hi = -1e9; for (const h of H) { lo = Math.min(lo, h); hi = Math.max(hi, h); } for (let y = lo, k = 0; y < hi + 1; k++) { const t = 0.50 + 2.1 * h01(hash3(id, k, 71), 0) ** 1.7; beds.push([y, t]); y += t; }
    const used = new Map(), foot = [], j0 = h01(hash3(id, 5, 9), 0) * 1.57;
    for (let j = 1; j < n - 2; j++) for (let i = 1; i < n - 2; i++) {
      const x = cx - R + i * g, z = cz - R + j * g, dc = Math.hypot(x - cx, z - cz) / R; if (dc > 1) continue; const gx = (at(i + 1, j) - at(i - 1, j)) / (2 * g), gz = (at(i, j + 1) - at(i, j - 1)) / (2 * g), sl = Math.hypot(gx, gz), h = at(i, j), dip = x * 0.045 - z * 0.03 + (vn(x / 23, z / 23, 7) - 0.5) * 1.6, dip0 = cx * 0.045 - cz * 0.03;
      if (sl < 0.10) continue; const face = vn(x / 9.5, z / 9.5, 11 + id) * 0.6 + vn(x / 3.7, z / 3.7, 12) * 0.4; if (sl < 0.42 + 0.35 * (face - 0.5)) { if (sl > 0.12) foot.push([x, z, h, sl, gx / sl, gz / sl]); continue; }
      const half = sl * g * 0.72, yy = h - (dip - dip0);
      for (let k = 0; k < beds.length; k++) { const [y0, t] = beds[k]; if (Math.abs(y0 - yy) > half) continue; if (vn(x / 5.3 + k * 1.7, z / 5.3, 21 + id) < 0.27) continue; const s = (y0 - yy) / (sl * sl), px = x + gx * s + (r() - 0.5) * 0.5, pz = z + gz * s + (r() - 0.5) * 0.5, w = 1.0 + 4.6 * r() ** 2.0 + t * 0.5;
        const ck = (a, b) => k + ':' + a + ':' + b, ci = Math.floor(px / 5.2), cj = Math.floor(pz / 5.2); let hit = false; for (let a = -1; a < 2 && !hit; a++) for (let b = -1; b < 2 && !hit; b++) for (const u of used.get(ck(ci + a, cj + b)) || []) if (Math.hypot(u[0] - px, u[1] - pz) < (u[2] + w) * 0.385) { hit = true; break; } if (hit) continue;
        const key = ck(ci, cj); (used.get(key) || used.set(key, []).get(key)).push([px, pz, w]); const d = 1.5 + 2.0 * r(), dir = Math.atan2(-gx, -gz), jt = j0 + Math.round((dir - j0) / 1.0472) * 1.0472, yaw = dir + (jt - dir) * 0.45 + (r() - 0.5) * 0.17, stand = 0.12 + 0.50 * r() * r() + (r() < 0.10 ? 0.45 : 0), inn = d * 0.5 - stand;       // blocks follow the joints of the hill more than its slope
        out(1, px + gx / sl * inn, heightAt(px, pz) + t * 0.5 - 0.10, pz + gz / sl * inn, w * 1.06, t * (1.04 + 0.22 * r()), d, yaw, (r() - 0.5) * 0.06 - 0.02, (r() - 0.5) * 0.05 + 0.03); }
    }
    for (let i = 0, c = 0; i < B.fallen * 6 && c < B.fallen && foot.length; i++) { const f = foot[(r() * foot.length) | 0], x = f[0] + (r() - 0.5) * 2, z = f[1] + (r() - 0.5) * 2; if (vn(x / 6.1, z / 6.1, 31 + id) * 0.6 + vn(x / 2.2, z / 2.2, 32) * 0.4 < 0.50) continue; c++; const s = Math.min(2.3, 0.10 / Math.max(0.018, r()) ** 0.80), y = heightAt(x, z); out(0, x, y + s * 0.16, z, s * (0.8 + 0.7 * r()), s * (0.45 + 0.35 * r()), s * (0.7 + 0.5 * r()), r() * 6.28, (r() - 0.5) * 0.7, (r() - 0.5) * 0.7); }
    const lod = new THREE.LOD(), grp = new THREE.Group(); lod.position.set(cx, 0, cz); lod.name = 'quarry-' + id;
    for (const near of [0, 1]) for (let v = 0; v < VAR; v++) { const L = list[near].filter((e) => e[1] === v); if (!L.length) continue; const G = new THREE.InstancedBufferGeometry(), S = geo[near][v]; for (const a in S.attributes) G.setAttribute(a, S.attributes[a]); const A = new Float32Array(L.length * 4), im = new THREE.InstancedMesh(G, mat, L.length); L.forEach((e, i) => { im.setMatrixAt(i, e[0]); A.set([e[2], e[3], e[4], e[5]], i * 4); }); G.setAttribute('aRock', new THREE.InstancedBufferAttribute(A, 4)); im.computeBoundingSphere(); im.name = 'rock'; grp.add(im); root.userData.blocks += L.length; root.userData.tris = (root.userData.tris || 0) + L.length * S.attributes.position.count / 3; }
    lod.addLevel(grp, 0); lod.addLevel(new THREE.Object3D(), B.far); root.add(lod);
  }
  engine?.addShadowCaster(root); root.userData.dispose = () => { root.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.dispose?.(); } }); geo.flat().forEach((q) => q.dispose()); mat.dispose(); }; return root;
}
