// src/render/clouds.js — fair-weather cumulus (ray-marched) and high cirrus, plus the soft shadows they lay on the land.
import * as THREE from 'three';
import { UTIL, AERIAL } from './common.glsl.js';
import { makePass, runPass, makeRT, u } from './pass.js';

const BASE = 1450, TOP = 3250, PERIOD = 26000;                             // metres; the weather map repeats after 26 km, turned and summed at two unrelated sizes
const LEVELS = {
  low:    { on: true, scale: 0.2, steps: 34, light: 2, shadow: 256, every: 30 },
  medium: { on: true, scale: 0.25, steps: 56, light: 3, shadow: 256, every: 20 },
  high:   { on: true, scale: 0.34, steps: 84, light: 4, shadow: 512, every: 12 },
  ultra:  { on: true, scale: 0.5, steps: 120, light: 5, shadow: 512, every: 8 },
  max:    { on: true, scale: 0.67, steps: 200, light: 6, shadow: 1024, every: 6 },
  cine:   { on: true, scale: 1, steps: 720, light: 9, shadow: 1024, every: 1, film: true },
};
const NOISE = /* glsl */`
vec3 h3(vec3 p, float n){ p = mod(p, n); vec3 q = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6))); return fract(sin(q) * 43758.5453); }
float worley(vec3 p, float n){ p *= n; vec3 i = floor(p), f = fract(p); float d = 1.0; for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec3 o = vec3(float(x), float(y), float(z)); vec3 r = o + h3(i + o, n) - f; d = min(d, dot(r, r)); } return 1.0 - sqrt(d); }
float perlin(vec3 p, float n){ p *= n; vec3 i = floor(p), f = fract(p), w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); float r[8];
  for (int k = 0; k < 8; k++) { vec3 o = vec3(float(k & 1), float((k >> 1) & 1), float((k >> 2) & 1)); r[k] = dot(normalize(h3(i + o, n) * 2.0 - 1.0 + 1e-4), f - o); }
  return mix(mix(mix(r[0], r[1], w.x), mix(r[2], r[3], w.x), w.y), mix(mix(r[4], r[5], w.x), mix(r[6], r[7], w.x), w.y), w.z); }
`;
const shapeFrag = UTIL + NOISE + /* glsl */`uniform float uZ; void main(){ vec3 p = vec3(vUv, uZ);
  float pf = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { float f = 4.0 * exp2(float(i)); pf += a * perlin(p + float(i) * 0.13, f); a *= 0.55; } pf = nibSat(pf * 1.1 + 0.5);
  float w = worley(p, 4.0) * 0.6 + worley(p, 8.0) * 0.28 + worley(p, 16.0) * 0.12;
  float d = worley(p, 6.0) * 0.6 + worley(p, 12.0) * 0.28 + worley(p, 24.0) * 0.12;
  outColor = vec4(nibSat((pf - (w - 1.0)) / (2.0 - w)), w, d, 1.0); }`;
const weatherFrag = UTIL + NOISE + /* glsl */`void main(){ vec3 p = vec3(vUv, 0.37); float a = 0.0, k = 0.5; for (int i = 0; i < 5; i++) { a += k * perlin(p + float(i) * 0.21, 5.0 * exp2(float(i))); k *= 0.5; }
  float cells = worley(p + 0.4, 11.0) * 0.65 + worley(p + 0.7, 23.0) * 0.35, big = perlin(p + 0.6, 3.0) * 0.5 + 0.5;
  vec2 q = vec2(vUv.x, vUv.y); float c = 0.0; k = 0.5; vec3 w = vec3(perlin(vec3(q, 0.1), 4.0), perlin(vec3(q, 0.6), 4.0), 0.0) * 0.09;
  for (int i = 0; i < 6; i++) { float f = exp2(float(i)); vec3 s = vec3(q.x + w.x, q.y + w.y, 0.2 + 0.1 * float(i)); c += k * abs(perlin(s, 6.0 * f)) * 2.0; k *= 0.55; }
  outColor = vec4(nibSat(a * 0.9 + 0.5), cells, nibSat(1.0 - c * 1.25), big); }`;

const DENSITY = /* glsl */`
uniform sampler3D uShape; uniform sampler2D uWeather; uniform vec4 uCov;   // cover, density, cirrus, time drift (m)
const float SIGMA = 0.034;   // extinction per metre at density 1
const float PERIOD = ${PERIOD.toFixed(1)}; const float CB = ${BASE.toFixed(1)}, CT = ${TOP.toFixed(1)};
// Spring cumulus as the plain of Florence breeds them: one flat condensation level, heaps gathered into groups, tops that boil up where the group is strongest.
// field: x = height of the heap (0..1 of the layer), y = how strong the group is
vec2 heap(vec2 xz){
  vec2 p = (xz + vec2(uCov.w, uCov.w * 0.35)) / PERIOD; vec4 a = textureLod(uWeather, p, 0.0), b = textureLod(uWeather, vec2(p.y, -p.x) * 0.617 + 0.31, 0.0);   // explicit level: derivatives are undefined inside the march
  float grp = smoothstep(0.62 - uCov.x * 0.55, 0.86 - uCov.x * 0.45, b.a * 0.55 + a.a * 0.45), cell = b.g * 0.62 + a.g * 0.38 + (a.r - 0.5) * 0.35 + (b.r - 0.5) * 0.30;      // the second noise breaks the round outline of the cells
  float m = nibSat((cell - 0.66 + grp * 0.34) * 2.6 - 0.10) * smoothstep(0.16, 0.50, grp);                       // no lone puffs in clear sky: a heap needs its group
  return vec2(sqrt(m) * mix(0.24, 1.0, grp) * step(0.001, m), grp);
}
float dens(vec3 p, float lod, bool fine){
  float h = (p.y - CB) / (CT - CB); if (h <= 0.0 || h >= 1.0) return 0.0;
  vec2 k = heap(p.xz); if (k.x <= 0.01) return 0.0;
  vec3 q = p + vec3(uCov.w + 260.0 * h, uCov.w * -0.05, uCov.w * 0.35); float up = smoothstep(0.0, 0.30, h);
  float big = textureLod(uShape, q / vec3(5200.0, 4200.0, 5200.0), 0.0).g;                                     // billows 1300, 650 and 325 m across
  float f = k.x * (0.42 + 0.95 * big) - h - 0.08 * k.x + (big - 0.55) * 0.75 * up; if (f <= -0.10) return 0.0;
  float base = smoothstep(0.0, 0.045, h + (big - 0.5) * 0.02);                                                  // the flat floor
  if (fine) {
    vec4 e = textureLod(uShape, q.zxy / 1700.0 + 0.2, 0.0), w = textureLod(uShape, q / 410.0, 0.0);              // knobs of 280 to 70 m, then shreds
#ifdef CLOUD_FILM
    float near = 1.0 - smoothstep(9000.0, 22000.0, lod);                                                        // lod carries the distance here
    if (near > 0.0 && abs(f) < 0.30) {                                                                           // crumbs of 25 to 5 m, stirred by the larger eddies
      vec3 s = q + (vec3(e.g, w.g, e.r) - 0.5) * vec3(150.0, 90.0, 150.0); vec4 a = textureLod(uShape, s.yzx / 163.0, 0.0), b = textureLod(uShape, s.zxy / 47.0 + 0.37, 0.0);
      f += near * ((a.b - 0.5) * 0.085 + (b.b - 0.5) * 0.040 * smoothstep(0.0, 0.5, near)); }
#endif
    f += (e.b - 0.52) * 0.36 * (0.35 + 0.65 * up) + (w.b - 0.5) * 0.11; base = smoothstep(0.0, 0.05, h - 0.035 + (e.g - 0.5) * 0.07 + (w.g - 0.5) * 0.02); float thin = nibSat(1.0 - f * 7.0); f -= thin * nibSat(0.75 - e.g) * 0.16;
  } else f -= 0.02;
  return nibSat(f * 11.0) * base * uCov.y * mix(0.65, 1.2, h);
}
`;
const marchFrag = UTIL + AERIAL + DENSITY + /* glsl */`
uniform mat4 uCamW; uniform vec2 uTan; uniform vec2 uJitTan; uniform vec3 uCam; uniform vec3 uCloudE; uniform vec3 uSkyIrr; uniform vec3 uGroundRad; uniform vec4 uFrameJit;
uniform sampler2D uHist; uniform mat4 uPrevV; uniform vec2 uPrevTan; uniform float uKeep;
#define hg nibHG
void main(){
  vec3 dv = normalize(vec3((vUv * 2.0 - 1.0) * uTan + uJitTan, -1.0)), d = normalize(mat3(uCamW) * dv); outColor = vec4(0.0, 0.0, 0.0, 1.0);
  vec3 acc = vec3(0.0); float T = 1.0, dist = 0.0, dw = 0.0, mu = dot(d, uKeyDir);
  if (d.y > 0.004) {
    float RE = 6371000.0, y0 = uCam.y, b = d.y;      // spherical shells, so the layer bends down to the horizon
    float t0 = -(RE + y0) * b + sqrt((RE + y0) * (RE + y0) * b * b + (CB - y0) * (2.0 * RE + CB + y0)), t1 = -(RE + y0) * b + sqrt((RE + y0) * (RE + y0) * b * b + (CT - y0) * (2.0 * RE + CT + y0));
    float tMax = 52000.0;
    if (t0 < tMax) {
      t1 = min(t1, min(tMax, t0 + 15000.0)); float len = t1 - t0, fine = clamp(len / float(CLOUD_STEPS) * 0.3, 14.0, 46.0), t = t0; float jit = nibIGN(gl_FragCoord.xy + uFrameJit.xy);
      float ph0 = hg(mu, 0.70) * 0.42 + hg(mu, 0.30) * 0.40 + hg(mu, -0.18) * 0.18, ph1 = hg(mu, 0.42) * 0.8 + hg(mu, -0.1) * 0.2, ph2 = hg(mu, 0.16);
      
#ifdef CLOUD_FILM
      jit = nibHash(gl_FragCoord.xy + uFrameJit.xy * 7.31); fine = clamp(t0 * 0.0024, 5.0, 46.0); float skip = max(fine * 4.0, len / 240.0);      // no pattern in the noise: the sub-frames average it away
#else
      float skip = max(fine * 3.0, len / float(CLOUD_STEPS) * 1.3);
#endif
      bool in_ = false; int empty = 0; float seen = t0; t += skip * jit;
      for (int i = 0; i < CLOUD_STEPS; i++) {                                                          // stride through clear air, small steps inside cloud
        if (t > t1 || T < 0.012) break;
        vec3 p = uCam + d * t; p.y += t * t / (2.0 * RE); 
#ifdef CLOUD_FILM
        if (in_) fine = clamp(t * 0.0024, 5.0, 46.0); float fd = dens(p, t, in_);
#else
        float fd = dens(p, 0.0, in_ && t < 30000.0);
#endif
       
        if (!in_) { if (fd > 0.0) { in_ = true; empty = 0; t -= skip * (1.0 - jit * fine / skip); t = max(t, seen); } else t += skip; continue; }
        if (fd > 0.002) {
          empty = 0;
#ifdef CLOUD_FILM
          float od = 0.0, s = 14.0, a = 0.0; for (int j = 0; j < CLOUD_LIGHT; j++) { vec3 q = p + uKeyDir * (a + s * 0.5); od += dens(q, t, j < 4) * s; a += s; s *= 1.75; }
#else
          float od = 0.0, s = 55.0, a = 0.0; for (int j = 0; j < CLOUD_LIGHT; j++) { vec3 q = p + uKeyDir * (a + s * 0.5); od += dens(q, 0.0, j < 2) * s; a += s; s *= 1.9; }
#endif
         
          od *= SIGMA; float st = fd * SIGMA * fine, tr = exp(-st), h = nibSat((p.y - CB) / (CT - CB));
          // three orders of scattering: each deeper one sees thinner cloud and a rounder lobe
          float sun = exp(-od) * ph0 * 1.15 + 0.62 * exp(-od * 0.36) * ph1 + 0.62 * exp(-od * 0.10) * ph2;
          sun *= mix(1.0, 1.0 - 0.75 * exp(-fd * SIGMA * 220.0 - od * 1.2), nibSat(0.75 - mu));        // thin edges darker away from the sun, silver towards it
          vec3 L = uCloudE * sun * 2.4 + uSkyIrr / (4.0 * NIB_PI) * (0.30 + 1.6 * sqrt(h)) * 1.4 + uGroundRad * 0.22 * (1.0 - h);
          acc += T * (1.0 - tr) * L; dist += t * T * (1.0 - tr); dw += T * (1.0 - tr); T *= tr;
        } else if (++empty > 4) { in_ = false; seen = t + fine; }              // never step back over what has been searched
        t += fine;
      }
    }
    // cirrus, 9 km up: two sheets of drawn-out ice, brightest near the sun
    float tc = -(RE + y0) * b + sqrt((RE + y0) * (RE + y0) * b * b + (9000.0 - y0) * (2.0 * RE + 9000.0 + y0));
    vec2 c = (uCam.xz + d.xz * tc + vec2(uCov.w * 2.5, 0.0)); float ca = cos(0.5), sa = sin(0.5); c = mat2(ca, sa, -sa, ca) * c;
    float s1 = texture(uWeather, c / vec2(98000.0, 21000.0)).b, s2 = texture(uWeather, c.yx / vec2(9000.0, 57000.0) + 0.4).b, m = texture(uWeather, c / 71000.0 + 0.17).r;
    float ci = nibSat(s1 * 0.75 + s2 * 0.35 - 0.42) * smoothstep(0.62 - uCov.z * 0.42, 0.95 - uCov.z * 0.3, m + s1 * 0.25) * uCov.z * smoothstep(0.012, 0.13, d.y);
    ci *= 0.72 + 0.56 * texture(uWeather, c / vec2(17000.0, 2900.0) + 0.6).b;                                   // fibres in the sheets
    // a broad veil 5 km up, thick in one quarter of the sky and gone in another, its edge combed out by the wind
    float ta = -(RE + y0) * b + sqrt((RE + y0) * (RE + y0) * b * b + (5200.0 - y0) * (2.0 * RE + 5200.0 + y0)); vec2 v2 = uCam.xz + d.xz * ta + vec2(uCov.w * 1.6, uCov.w * 0.4); v2 = mat2(0.891, 0.454, -0.454, 0.891) * v2;
    float vb = textureLod(uWeather, v2 / 118000.0 + 0.23, 1.0).a, vm = texture(uWeather, v2 / vec2(47000.0, 31000.0) + 0.71).r, vf = texture(uWeather, v2 / vec2(13000.0, 8000.0) + 0.13).b, vg = texture(uWeather, v2.yx / vec2(5200.0, 3900.0)).g;
    float veil = smoothstep(0.50, 0.92, vb * 0.75 + vm * 0.45) * (0.45 + 0.55 * vf) * (0.72 + 0.42 * vg); ci += veil * uCov.z * 0.75 * smoothstep(0.02, 0.16, d.y);
    float ct = 1.0 - exp(-ci * 1.15); vec3 cl = uCloudE * (hg(mu, 0.75) * 0.30 + 0.074) + uSkyIrr * 0.095;
    float far = min(tc, 60000.0); vec3 cp = uCam + d * far; cl = cl * nibTransmit(uCam, vec3(cp.x, 9000.0, cp.z));
    if (dw > 0.0) {
      dist /= dw; vec3 P = uCam + d * dist; vec3 air = nibAerial(acc / dw, P, uCam); float fade = 1.0 - smoothstep(24000.0, 50000.0, dist);
      acc = air * dw; acc *= fade; T = 1.0 - (1.0 - T) * fade;
    }
    acc += T * ct * cl; T *= 1.0 - ct;
    if (dw < 0.02) dist = 30000.0;
  } else dist = 30000.0;
  vec4 cur = vec4(min(acc, vec3(400.0)), T);
  if (uKeep > 0.0) {
    vec4 pv = uPrevV * vec4(uCam + d * dist, 1.0); vec2 pt = pv.xy / max(-pv.z, 1e-3) / uPrevTan * 0.5 + 0.5;
    if (pv.z < 0.0 && pt.x > 0.0 && pt.y > 0.0 && pt.x < 1.0 && pt.y < 1.0) { vec4 h = texture(uHist, pt); cur = mix(cur, h, uKeep); }
  }
  outColor = cur;
}`;
const shadowFrag = UTIL + DENSITY + /* glsl */`uniform vec4 uCS; uniform vec3 uKeyDir; void main(){ vec2 g = uCS.xy + (vUv - 0.5) / uCS.z; float ly = max(uKeyDir.y, 0.03), od = 0.0; const int N = 14;
  for (int i = 0; i < N; i++) { float y = mix(CB, CT, (float(i) + 0.5) / float(N)); vec3 p = vec3(g.x + uKeyDir.x / ly * y, y, g.y + uKeyDir.z / ly * y); od += dens(p, 0.0, false) * (CT - CB) / float(N) / max(ly, 0.12); }
  outColor = vec4(0.10 + 0.90 * exp(-od * SIGMA * 0.55)); }`;

export function createClouds({ renderer, sky, quality, shared }) {
  let L, size = [0, 0], cur = 0, hist = null, frame = 0, keep = false, tex = null, shadow = null; const V3 = THREE.Vector3;
  const C = {
    uShape: u(null), uWeather: u(null), uCov: u(new THREE.Vector4(0.35, 1, 0.3, 0)), uCS: u(new THREE.Vector4(0, 0, 1 / 18000, 1)), uKeyDir: sky.uniforms.uKeyDir, uKeyE: sky.uniforms.uKeyE, uAerial: sky.uniforms.uAerial, uAir: sky.uniforms.uAir, uMist: u(new THREE.Vector4()), uBasin: u(new THREE.Vector4()), uMistCol: sky.uniforms.uMistCol,
    uCamW: u(new THREE.Matrix4()), uTan: u(new THREE.Vector2()), uJitTan: u(new THREE.Vector2()), uCam: u(new V3()), uCloudE: u(sky.cloudE), uSkyIrr: u(sky.skyIrradiance), uGroundRad: u(sky.groundRadiance), uFrameJit: shared.uFrameJit,
    uHist: u(null), uPrevV: u(new THREE.Matrix4()), uPrevTan: u(new THREE.Vector2(1, 1)), uKeep: u(0),
  };
  const white = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); white.needsUpdate = true; const lit = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); lit.needsUpdate = true;
  const K = { uniforms: { uCloudShadow: u(lit), uCloudShadowP: u(new THREE.Vector4(0, 0, 1 / 18000, 1)) }, view: u(white), time: 0, wind: 7, enabled: true, march: true };
  let mMarch, mShadow;

  function noise() {
    tex = { n: L.scale > 0.3 ? 128 : 64 }; const n = tex.n; tex.shape = new THREE.WebGL3DRenderTarget(n, n, n, { type: n > 64 ? THREE.HalfFloatType : THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false }); const t = tex.shape.texture; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter;
    const z = u(0), m = makePass('cloud-shape', shapeFrag, { uZ: z }); for (let i = 0; i < n; i++) { z.value = (i + 0.5) / n; runPass(renderer, m, tex.shape, i); }
    tex.weather = makeRT(512, 512, { type: THREE.HalfFloatType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const w = makePass('cloud-weather', weatherFrag, {}); runPass(renderer, w, tex.weather); m.dispose(); w.dispose(); C.uShape.value = t; C.uWeather.value = tex.weather.texture;
  }
  K.setQuality = (id) => {
    L = LEVELS[id]; frame = 0; keep = false; if (shadow) shadow.dispose(); shadow = makeRT(L.shadow, L.shadow, { type: THREE.UnsignedByteType }); size = [0, 0];
    if (mMarch) mMarch.dispose(); mMarch = L.on ? makePass('clouds', marchFrag, C, { CLOUD_STEPS: L.steps, CLOUD_LIGHT: L.light, ...(L.film ? { CLOUD_FILM: 1 } : {}) }) : null; if (!mShadow) mShadow = makePass('cloud-shadow', shadowFrag, C);
    if (!L.on) K.view.value = white;
  };
  K.setQuality(quality);
  K.tune = (v) => { K.march = v !== false; if (typeof v === 'number') L = { ...L, scale: v }; if (!K.march) K.view.value = white; };
  K.reset = () => { keep = false; frame = 0; };
  // view: {matrixWorld, matrixWorldInverse, position}, tan: half extents, jit: jitter in tangent units, w/h: internal size, accum: the film frame being gathered, or null; no history while filming
  K.render = (view, tan, jit, w, h, dt, accum) => {
    const want = L.scale > 0.3 ? 128 : 64; if (tex && tex.n < want) { tex.shape.dispose(); tex.weather.dispose(); tex = null; } if (!tex) noise(); K.time += dt; const p = sky.preset; C.uCov.value.set(K.enabled ? p.cover * (K.coverScale ?? 1) : 0, p.dens, K.enabled ? p.cirrus : 0, K.time * K.wind);
    if ((accum ? accum.n === 0 : frame % L.every === 0) || frame === 0 || K.skyVersion !== sky.version) {
      K.skyVersion = sky.version; const W = 18000, g = W / L.shadow, cs = K.uniforms.uCloudShadowP.value; cs.set(Math.round(view.position.x / g) * g, Math.round(view.position.z / g) * g, 1 / W, clampf((sky.keyDir.y - 0.01) / 0.05) * 0.9); C.uCS.value.copy(cs); runPass(renderer, mShadow, shadow); K.uniforms.uCloudShadow.value = shadow.texture;
    }
    frame++; if (!L.on || !K.march) return;
    const cw = Math.max(8, Math.round(w * Math.min(1, L.scale))), ch = Math.max(8, Math.round(h * Math.min(1, L.scale)));
    if (cw !== size[0] || ch !== size[1]) { if (hist) hist.forEach((t) => t.dispose()); hist = [0, 1].map(() => makeRT(cw, ch)); size = [cw, ch]; keep = false; }
    C.uCamW.value.copy(view.matrixWorld); C.uTan.value.copy(tan); C.uJitTan.value.copy(jit); C.uCam.value.copy(view.position);
    const o = cur; cur = 1 - cur; C.uHist.value = hist[o].texture; C.uKeep.value = keep && !accum ? 0.90 : 0; runPass(renderer, mMarch, hist[cur]); K.view.value = hist[cur].texture;
    C.uPrevV.value.copy(view.matrixWorldInverse); C.uPrevTan.value.copy(tan); keep = true;
  };
  K.dispose = () => { if (hist) hist.forEach((t) => t.dispose()); if (tex) { tex.shape.dispose(); tex.weather.dispose(); } shadow.dispose(); };
  return K;
}
const clampf = (x) => Math.min(1, Math.max(0, x));
