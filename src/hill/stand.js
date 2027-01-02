// What the glider balances on: a few blocks of the hill's own sandstone that lie together; two carry it, the others lean on them. No source says how Leonardo would have held such a machine: our own idea.
// The shapes are carved by a script (sheets of points, packed), its stone and lichen are photographs laid from three sides.
import * as THREE from 'three';
import { PHOTO_GLSL, FRAG_TEX } from './ground.js';
export const REST = 0.50;      // height of the machine's middle over the ground while it lies on the stone

async function carved(url) { // sheets of points, each the step from its neighbour; the corners between them follow from the order
  const r = await fetch(url); if (!r.ok) throw new Error('boulder ' + r.status); let b = new Uint8Array(await r.arrayBuffer()); if (b[0] === 31 && b[1] === 139) b = new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const [count, n] = new Uint32Array(b.buffer.slice(0, 8)), S = new Uint32Array(b.buffer.slice(8, 8 + count * 12)), sheets = [], P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), I = []; let o = 8 + count * 12, k0 = 0; for (let i = 0; i < count; i++) { const [nx, nz, ny] = S.subarray(i * 3, i * 3 + 3); sheets.push([nx, nz], [nx, ny], [nx, ny], [nz, ny], [nz, ny]); }
  for (const [m, w] of sheets) { const W = w + 1, c = (m + 1) * W, lo = o, hi = o + c * 3, nn = new Int8Array(b.buffer, hi + c * 3, c * 2), ao = hi + c * 5; o = ao + c;
    for (let a = 0; a < 3; a++) for (let i = 0; i <= m; i++) for (let j = 0; j <= w; j++) { const k = i * W + j, q = a * c + k, z = b[lo + q] | (b[hi + q] << 8), d = ((z >>> 1) ^ -(z & 1)) * 1e-4, s = k0 + k; P[s * 3 + a] = d + (j ? P[(s - 1) * 3 + a] : i ? P[(s - W) * 3 + a] : 0); }
    for (let k = 0; k < c; k++) { let x = nn[k] / 127, z = nn[c + k] / 127, y = 1 - Math.abs(x) - Math.abs(z); if (y < 0) { const u = x; x = (1 - Math.abs(z)) * (u >= 0 ? 1 : -1); z = (1 - Math.abs(u)) * (z >= 0 ? 1 : -1); } const l = Math.hypot(x, y, z), s = k0 + k; N[s * 3] = x / l; N[s * 3 + 1] = y / l; N[s * 3 + 2] = z / l; A[s] = b[ao + k] / 255; }
    for (let i = 0; i < m; i++) for (let j = 0; j < w; j++) { const k = k0 + i * W + j, q = [k, k + W, k + W + 1, k + 1]; I.push(...[0, 1, 2, 0, 2, 3].map((t) => q[t])); } k0 += c; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('aShut', new THREE.BufferAttribute(A, 1));
  for (let i = 0; i < I.length; i += 3) { const [a, c, d] = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], ux = P[c] - P[a], uy = P[c + 1] - P[a + 1], uz = P[c + 2] - P[a + 2], vx = P[d] - P[a], vy = P[d + 1] - P[a + 1], vz = P[d + 2] - P[a + 2]; if ((uy * vz - uz * vy) * N[a] + (uz * vx - ux * vz) * N[a + 1] + (ux * vy - uy * vx) * N[a + 2] < 0) { const t = I[i + 1]; I[i + 1] = I[i + 2]; I[i + 2] = t; } }
  g.setIndex(I); return g;
}
// stone: weathered grey-brown, warmer where a sheet has come off, rust along the beds, lichen on what sees the sky, earth at the foot
export const STONE = /* glsl */`
  { vec3 a=abs(vRN); a=pow(a,vec3(5.0)); a/=a.x+a.y+a.z; vec3 w=vRP+0.02*(vec3(hN(vRP.yz*7.0),hN(vRP.zx*7.0),hN(vRP.xy*7.0))-0.5);
    HT X=hPhoto(3,w.zy+1.3,1.55), Y=hPhoto(3,w.xz+3.0,1.55), Z=hPhoto(3,w.xy+7.0,1.55), x=hPhoto(3,w.zy*1.0+21.0,0.47), y=hPhoto(3,w.xz+23.0,0.47), z=hPhoto(3,w.xy+27.0,0.47), L=hPhoto(4,w.xz+w.y*vec2(0.5,0.8),0.95);
    vec3 c=X.c*a.x+Y.c*a.y+Z.c*a.z, f=x.c*a.x+y.c*a.y+z.c*a.z; float h=X.h*a.x+Y.h*a.y+Z.h*a.z, e=x.h*a.x+y.h*a.y+z.h*a.z, lf=dot(f,vec3(0.3,0.59,0.11)), lc=dot(c,vec3(0.3,0.59,0.11)); c*=mix(1.0,clamp(lf/0.28,0.5,1.7),0.55);
    vec3 b=vec3(0.0,X.n.y,X.n.x)*a.x+vec3(Y.n.x,0.0,Y.n.y)*a.y+vec3(Z.n.x,Z.n.y,0.0)*a.z, d=vec3(0.0,x.n.y,x.n.x)*a.x+vec3(y.n.x,0.0,y.n.y)*a.y+vec3(z.n.x,z.n.y,0.0)*a.z;
    float l=dot(c,vec3(0.3,0.59,0.11)), big=hF(vRP.xz*1.1+vRP.y*0.9+4.0), bed=hN(vec2(vRP.x*0.7+vRP.z*0.9,vRP.y*17.0+2.0*hN(vRP.xz*2.1))), open=smoothstep(0.52,0.70,hF(vRP.xy*1.7+vRP.z*1.3+14.0)), flank=1.0-smoothstep(0.35,0.75,vRN.y);
    c=mix(c,l*vec3(1.065,1.0,0.90),0.82)*1.92; c*=mix(vec3(0.90,0.94,0.98),vec3(1.17,1.02,0.82),open)*mix(0.80,1.14,big); c=mix(c,c*vec3(1.22,0.90,0.62),flank*0.26*smoothstep(0.60,0.82,bed)); c*=1.0+(bed-0.5)*0.22*flank;
    float drip=flank*smoothstep(0.55,0.85,hN(vec2((vRP.x+vRP.z*1.1)*9.0,vRP.y*1.3)))*smoothstep(0.15,0.65,vRP.y); c*=1.0-0.26*drip;
    float m=smoothstep(0.50,0.66,hF(vRP.xz*2.3+vRP.y*1.9+2.0)+0.20*(vRN.y-0.35)+0.14*(L.h-0.5)), ll=dot(L.c,vec3(0.33)); c=mix(c,mix(vec3(ll)*vec3(1.02,1.0,0.90),L.c,0.50)*1.06,m*0.62); float gold=smoothstep(0.72,0.80,hF(vRP.xz*11.0+vRP.y*9.0+40.0)+0.10*(L.h-0.5))*smoothstep(0.45,0.6,hF(vRP.xz*1.9+60.0)); c=mix(c,vec3(0.30,0.225,0.095)*(0.5+1.0*ll/0.4),gold*0.42);
    float foot=1.0-smoothstep(0.0,0.07+0.12*hF(vRP.xz*6.0),vUp); c=mix(c,vec3(0.110,0.083,0.052),foot*0.75); c=mix(c*vec3(0.70,0.64,0.55),c,smoothstep(0.10,0.62,vShut));
    s.N=normalize(s.N+b*0.95+d*0.62); s.albedo=c; s.ao=clamp(vShut*1.12,0.0,1.0)*mix(0.72,1.0,h)*mix(0.80,1.0,e); s.rough=0.93; s.spec=0.022; }`;
export async function createStand({ engine, ground, yaw, size = 'a' }) {      // ground: createHillGround(); all in the machine's axes at rest, x right wing, -z nose
  const group = new THREE.Group(); group.name = 'stand'; group.rotation.y = yaw; const C = Math.cos(yaw), S = Math.sin(yaw), sp = ground.uniforms.uHillSpot.value, top = ground.top, g = await carved(new URL(`../../tex/hill/boulder/${size}.bin`, import.meta.url).href), p = g.attributes.position, H = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); H[i] = p.getY(i) - (ground.ground(sp.x + x * C + z * S, sp.y - x * S + z * C) - top); } g.setAttribute('aUp', new THREE.BufferAttribute(H, 1)); g.computeBoundingSphere();
  const m = engine.patchMaterial(new THREE.MeshStandardMaterial({ roughness: 0.93 }), { uniforms: ground.uniforms, vertexPars: 'attribute float aUp; attribute float aShut; varying float vUp; varying float vShut; varying vec3 vRP; varying vec3 vRN;', vertex: 'vUp=aUp; vShut=aShut; vRP=position; vRN=normal;', fragmentPars: PHOTO_GLSL + FRAG_TEX + 'varying float vUp; varying float vShut; varying vec3 vRP; varying vec3 vRN;', surface: STONE.replaceAll('open', 'opn') });
  const o = new THREE.Mesh(g, m); o.name = 'boulder'; o.castShadow = o.receiveShadow = true; group.add(o); return { group, update() {} };
}
