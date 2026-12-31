// Flags in the light wind of the morning. The cloth was worked out beforehand (tools/florence/flags.py) as a loop of moving points; every flag starts at its own place in it,
// turns with the wind and shows both faces. Everything follows the passed time.
import * as THREE from 'three';

const h = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
// the red lily, as drawn in ../materials/stone.js
const LILY_GLSL = /* glsl */`
float lens(vec2 p, vec2 a, vec2 b, float w){ vec2 d=b-a; float l=length(d); d/=l; vec2 q=vec2(dot(p-a,vec2(-d.y,d.x)),dot(p-a,d)-l*0.5); float h=l*0.5, R=(h*h+w*w)/(2.0*w); return length(vec2(abs(q.x)+R-w,q.y))-R; }
float ring(vec2 p, vec2 c, float R, float a0, float a1, float w0, float w1){ vec2 q=p-c; float a=atan(q.y,q.x); a+=a<0.0?6.28318:0.0; float t=clamp((a-a0)/(a1-a0),0.0,1.0), b=mix(a0,a1,t); vec2 e=c+R*vec2(cos(b),sin(b)); return length(p-e)-mix(w0,w1,sin(t*3.14159)); }
float lily(vec2 p, float aa){ p.x=abs(p.x); float d=lens(p,vec2(0.0,-0.10),vec2(0.0,0.47),0.095);                    // middle
  d=min(d,ring(p,vec2(0.232,0.050),0.185,0.50,3.85,0.016,0.060)); d=min(d,length(p-vec2(0.385,0.128))-0.038);          // side leaf, its curl
  d=min(d,length(p-vec2(0.150,0.330))-0.026); d=min(d,abs(dot(p-vec2(0.085,0.10),normalize(vec2(-0.21,0.065))))-0.009+step(0.33,p.y)+step(p.y,0.02));          // stamens
  vec2 b=abs(p-vec2(0.0,-0.115))-vec2(0.175,0.026); d=min(d,max(b.x,b.y)); d=min(d,lens(p,vec2(0.0,-0.46),vec2(0.0,-0.08),0.060)); d=min(d,ring(p,vec2(0.175,-0.215),0.115,2.45,4.95,0.012,0.036)); return 1.0-smoothstep(-aa,aa,d); }`;
const MOVE = /* glsl */`in vec4 aF; in vec4 aG; uniform highp sampler2D tMove; uniform vec4 uGrid; uniform float uT; uniform vec2 uWind;
vec3 key(ivec2 g, int f){ return texelFetch(tMove, ivec2(g.y * int(uGrid.x) + g.x, f), 0).xyz; }
vec3 at(ivec2 g, int a, int b, float k){ g = clamp(g, ivec2(0), ivec2(uGrid.xy) - 1); return mix(key(g, a), key(g, b), k); }
// place and normal of a point; the pull of the wind turns the whole cloth round its staff, a bar on a wall stays put
void flag(out vec3 P, out vec3 N){ ivec2 g = ivec2(position.xy + 0.5); float t = mod(uT * uGrid.w * (0.92 + 0.16 * aG.y) + aG.x * uGrid.z, uGrid.z); int a = int(floor(t)), b = (a + 1) % int(uGrid.z); float k = t - floor(t);
  P = at(g, a, b, k); N = normalize(cross(at(g + ivec2(1, 0), a, b, k) - at(g - ivec2(1, 0), a, b, k), at(g - ivec2(0, 1), a, b, k) - at(g + ivec2(0, 1), a, b, k)) + vec3(0.0, 0.0, 1e-6));
  float r = aG.z > 90.0 ? atan(-uWind.y, uWind.x) + 0.16 * sin(uT * 0.21 + aG.x * 40.0) + 0.07 * sin(uT * 0.63 + aG.x * 90.0) : aG.z, c = cos(r), s = sin(r); mat3 M = mat3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c); P = aF.xyz + M * (P * aF.w); N = M * N; }`;
const FRAG = /* glsl */`#include <common>\n#include <logdepthbuf_pars_fragment>\n#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vU; flat in vec2 vK; uniform vec4 uSize; out vec4 outColor; ${LILY_GLSL}
float fb(vec2 p){ return nibVN(p) * 0.5 + nibVN(p * 2.1 + 7.0) * 0.3 + nibVN(p * 4.3 + 19.0) * 0.2; }
void main(){
#include <logdepthbuf_fragment>
  vec2 m = vU * uSize.xy; float half_ = 0.5 * uSize.y * (1.0 - uSize.z * vU.x), y = m.y * (1.0 - uSize.z * vU.x), end = uSize.x, aa = max(fwidth(m.x) + fwidth(m.y), 1e-5);
  // swallow tail or three tongues at the free end, frayed
  if (uSize.w < 0.5) { float fr = (nibVN(vec2(y * 160.0, vK.y * 50.0)) - 0.5) * 0.02, q = abs(y) / max(half_, 0.05), cut = uSize.z > 0.0 ? (1.0 - q) * 0.45 : abs(sin(q * 3.14159 * 1.5)) * 0.0 + (1.0 - abs(fract(q * 1.5 + 0.5) * 2.0 - 1.0)) * 0.42; if (m.x > end - cut - fr) discard; }
  float big = fb(m * 1.7 + vK.y * 31.0), fine = fb(m * 23.0); vec3 white = vec3(0.60, 0.565, 0.47), red = vec3(0.30, 0.030, 0.022), c; float hoist = m.x;
  if (vK.x < 0.5) { vec2 p = vec2(uSize.w > 0.5 ? m.x - 0.5 * uSize.x : m.x - 0.62 * uSize.y, uSize.w > 0.5 ? m.y + 0.42 * uSize.y : m.y) / (uSize.w > 0.5 ? 1.12 * uSize.x : 0.92 * uSize.y); c = mix(white, red, lily(p, aa / uSize.y)); }
  else if (vK.x < 1.5) { vec2 p = uSize.w > 0.5 ? vec2(m.x - 0.5 * uSize.x, m.y + 0.40 * uSize.y) : vec2(m.x - 0.36 * uSize.x, m.y); float w = 0.095 * uSize.y; c = mix(white, red, 1.0 - smoothstep(-aa, aa, min(abs(p.x), abs(p.y)) - w)); }
  else if (vK.x < 2.5) { float d = uSize.w > 0.5 ? m.x - 0.5 * uSize.x : -y; c = mix(white, red, smoothstep(-aa, aa, d)); }
  else { c = vec3(0.028, 0.050, 0.135); float s = abs(y) - half_ * 0.72; c = mix(c, vec3(0.42, 0.27, 0.07), 1.0 - smoothstep(-aa, aa, abs(s) - 0.018)); }
  // sun and rain have bleached it unevenly; widths of cloth sewn together, the hem doubled, dirt where it beats against the staff
  float l = nibLum(c); c = mix(c, vec3(l) * 1.08, 0.16 + 0.20 * big); c *= 0.80 + 0.34 * big + 0.14 * (fine - 0.5); float seam = min(abs(fract(m.y / 0.58 + 0.5) - 0.5) * 0.58, abs(half_ - abs(y))); float hem = 1.0 - smoothstep(0.010, 0.026, half_ - abs(y));
  c *= 1.0 - 0.28 * (1.0 - smoothstep(0.0, 0.004 + aa, seam)) - 0.12 * hem; c = mix(c, vec3(0.16, 0.125, 0.085), 0.35 * smoothstep(0.55, 0.85, fb(m * 3.1 + 60.0)) + 0.25 * (1.0 - smoothstep(0.0, 0.25, uSize.w > 0.5 ? 1.0 : hoist)));
  vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; float wv = 1.0 - smoothstep(0.2, 0.6, aa * 900.0); if (wv > 0.0) { vec2 q = m * 900.0; c *= 1.0 + 0.10 * wv * (sin(q.x * 6.2832) * sin(q.y * 6.2832)); }
  Surface s = nibSurface(vP, N, cameraPosition); s.albedo = c; s.rough = 0.72; nibCloth(s, 0.18, 0.8); s.trans = c * (0.62 - 0.30 * hem); s.shadowSoft = 0.02; outColor = litSurface(s, cameraPosition); }`;
export async function createFlags({ base = './', engine, mats, list }) {
  const group = new THREE.Group(); group.name = 'florence-flags'; if (!engine?.litShader) return { group, update() {}, setWind() {} };
  const raw = await new Response((await fetch(base + 'data/florence/landmarks/flags.bin')).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), n = new DataView(raw).getUint32(0, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))), T = { value: 0 }, wind = { value: new THREE.Vector2(1.5, -1.1) };
  for (const kind in H) {
    const k = H[kind], mine = list.filter((f) => f.kind === kind); if (!mine.length) continue; const np = k.nx * k.ny, q = new Uint16Array(raw, 4 + n + k.at, k.frames * np * 4), d = new Float32Array(k.frames * np * 4); for (let i = 0; i < k.frames * np; i++) for (let c = 0; c < 3; c++) d[i * 4 + c] = k.lo[c] + q[i * 4 + c] / 65535 * (k.hi[c] - k.lo[c]);
    const tex = new THREE.DataTexture(d, np, k.frames, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
    const S = 3, g = new THREE.InstancedBufferGeometry(), p = [], uv = [], ix = []; for (let j = 0; j < k.ny; j++) for (let i = 0; i < k.nx; i++) { p.push(i, j, 0); uv.push(i / (k.nx - 1), k.hang ? -j / (k.ny - 1) : 0.5 - j / (k.ny - 1)); if (i && j) { const a = j * k.nx + i; ix.push(a - k.nx - 1, a - 1, a - k.nx, a - k.nx, a - 1, a); } }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); const F = [], G = [], K = []; mine.forEach((f, i) => { const s = h(f.x * 0.37 + f.z * 0.11 + i); F.push(f.x, f.y, f.z, f.size ?? 1); G.push(s, h(s * 91), f.turn ?? 99, 0); K.push(f.arms ?? 0, s); });
    g.setAttribute('aF', new THREE.InstancedBufferAttribute(new Float32Array(F), 4)); g.setAttribute('aG', new THREE.InstancedBufferAttribute(new Float32Array(G), 4)); g.setAttribute('aK', new THREE.InstancedBufferAttribute(new Float32Array(K), 2)); g.instanceCount = mine.length;
    const uniforms = { tMove: { value: tex }, uGrid: { value: new THREE.Vector4(k.nx, k.ny, k.frames, k.fps) }, uSize: { value: new THREE.Vector4(k.size[0], k.size[1], k.taper, k.hang ? 1 : 0) }, uT: T, uWind: wind };
    const mat = engine.litShader({ name: 'flag', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms, vertexShader: `#include <common>\n#include <logdepthbuf_pars_vertex>\n${MOVE}\nin vec2 aK; out vec3 vP; out vec3 vN; out vec2 vU; flat out vec2 vK; void main(){ flag(vP, vN); vU = uv; vK = aK; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);\n#include <logdepthbuf_vertex>\n}`, fragmentShader: FRAG });
    const m = new THREE.Mesh(g, mat); m.userData.depthMaterial = mat.userData.depthMaterial = new THREE.ShaderMaterial({ name: 'flag-cast', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms, vertexShader: `${MOVE}\nvoid main(){ vec3 P, N; flag(P, N); gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0); }`, fragmentShader: 'void main(){}', colorWrite: false });
    m.frustumCulled = false; m.castShadow = m.receiveShadow = true; group.add(m);
  }
  // staffs of ash with an iron foot and a gilt ball, none quite straight; bars for the hanging ones
  const bins = {}, add = (mat, geo, M) => { const g = geo.toNonIndexed().applyMatrix4(M); (bins[mat] ??= []).push(g); };
  for (const f of list) { const s = f.size ?? 1, r = h(f.x + f.z * 3), W = H[f.kind].size;
    if (f.turn !== undefined && f.kind === 'gonfalon') { const c = new THREE.CylinderGeometry(0.028, 0.03, W[0] * s + 0.24, 8, 1); add('wood_dark', c, new THREE.Matrix4().makeRotationX(Math.PI / 2).premultiply(new THREE.Matrix4().makeRotationY(f.turn)).setPosition(f.x, f.y + 0.03, f.z)); continue; }
    const top = f.y + W[1] * 0.5 * s + 0.16, L = f.pole ?? 5.5, c = new THREE.CylinderGeometry(0.030, 0.052, L, 9, 8), a = c.attributes.position; for (let i = 0; i < a.count; i++) { const t = a.getY(i) / L + 0.5; a.setX(i, a.getX(i) + Math.sin(t * 3.0) * 0.05 * (r - 0.5) - 0.05 * 1.0); }
    c.computeVertexNormals(); add('wood_grey', c, new THREE.Matrix4().makeTranslation(f.x, top - L / 2, f.z)); add('gold', new THREE.SphereGeometry(0.085, 14, 10), new THREE.Matrix4().makeTranslation(f.x - 0.05, top + 0.07, f.z)); }
  for (const name in bins) { let n = 0; for (const g of bins[name]) n += g.attributes.position.count; const P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2); let o = 0; for (const g of bins[name]) { P.set(g.attributes.position.array, o * 3); N.set(g.attributes.normal.array, o * 3); U.set(g.attributes.uv.array, o * 2); o += g.attributes.position.count; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 4).map((_, i) => (i % 4 === 3 ? 1 : 0.5)), 4)); const m = new THREE.Mesh(g, mats.get(name)); m.castShadow = m.receiveShadow = true; group.add(m); }
  return { group, update(t) { T.value = t; }, setWind(x, z) { if (x || z) wind.value.set(x, z); } };
}
