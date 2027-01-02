// src/render/common.glsl.js — GLSL shared by every material and pass (WebGL 2, GLSL ES 3.00).
// Everything that is lit calls litSurface(Surface); everything see-through or self-made calls nibAerial() so that air matches.
// Units: metres, seconds; radiance is relative (sun outside the air = 20). World axes: +x east, +y up, +z south.
import { ShaderChunk } from 'three';

export const E_SUN = 20.0;          // irradiance of the sun above the atmosphere, in scene units
export const MAX_CASCADES = 6;

// ---------------------------------------------------------------- small helpers
export const UTIL = /* glsl */`
#ifndef NIB_UTIL
#define NIB_UTIL
#define NIB_PI 3.14159265359
float nibSat(float x){ return clamp(x, 0.0, 1.0); }
float nibLum(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float nibHash(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float nibIGN(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
vec2 nibVogel(int i, int n, float phi){ float r = sqrt((float(i) + 0.5) / float(n)), a = float(i) * 2.39996323 + phi; return r * vec2(cos(a), sin(a)); }
// direction <-> texture mapping used by the sky-view and aerial tables: azimuth from the light (squared, dense near it), elevation (root, dense at the horizon)
vec2 nibSkyUV(vec3 d, vec3 L){
  vec2 a = d.xz, b = L.xz; float la = length(a), lb = length(b);
  float c = (la > 1e-5 && lb > 1e-5) ? clamp(dot(a, b) / (la * lb), -1.0, 1.0) : 1.0;
  float az = acos(c) / NIB_PI, el = asin(clamp(d.y, -1.0, 1.0)) / (0.5 * NIB_PI);
  return vec2(sqrt(az), 0.5 + 0.5 * sign(el) * sqrt(abs(el)));
}
vec3 nibSkyDir(vec2 uv, vec3 L){
  float az = uv.x * uv.x * NIB_PI, e = uv.y * 2.0 - 1.0, el = sign(e) * e * e * 0.5 * NIB_PI;
  float base = length(L.xz) > 1e-5 ? atan(L.z, L.x) : 0.0; float a = base + az;
  return vec3(cos(el) * cos(a), sin(el), cos(el) * sin(a));
}
#endif
`;

// ---------------------------------------------------------------- the air between eye and thing
export const AERIAL = /* glsl */`
#ifndef NIB_AERIAL
#define NIB_AERIAL
precision highp sampler3D;
uniform sampler3D uAerial;        // in-scattered light: (azimuth from the light, elevation, distance)
uniform vec3 uKeyDir;             // towards the sun, or the moon at night
uniform vec3 uKeyE;               // its irradiance at the ground
uniform vec4 uAir;                // aerosol extinction /m at sea level (green), its scale height (m), table range (m), -
uniform vec4 uMist;               // low white mist: extinction /m, base height (m), scale height (m), forward glow
uniform vec4 uBasin;              // haze lying in the basin: extinction /m (green), base height (m), scale height (m), -
uniform vec3 uMistCol;            // light arriving from all round, per unit of scattering
const vec3 NIB_BETA_R = vec3(7.4e-6, 13.6e-6, 29.8e-6);
const vec3 NIB_ANG = vec3(0.86, 1.0, 1.26);        // fine summer aerosol scatters blue more than red: distant ridges turn blue, the low sun turns gold
// mean of exp(-(y - base) / H) along a segment from height y0 to y1
float nibSlab(float y0, float y1, float H){ float a = clamp(y0 / H, -1.0, 80.0), b = clamp(y1 / H, -1.0, 80.0), d = b - a; return abs(d) < 1e-3 ? exp(-0.5 * (a + b)) : (exp(-a) - exp(-b)) / d; }
vec3 nibTransmit(vec3 a, vec3 b){
  float l = distance(a, b);
  return exp(-l * (NIB_BETA_R * nibSlab(a.y, b.y, 8000.0) + NIB_ANG * (uAir.x * nibSlab(a.y, b.y, uAir.y) + uBasin.x * nibSlab(a.y - uBasin.y, b.y - uBasin.y, uBasin.z))));
}
// what is left of the key light at height y after its slanting way down through the two low layers: a low sun reaches the towers before the streets
vec3 nibSunLow(float y){ float k = 0.75 / max(uKeyDir.y, 0.02); return exp(-k * (NIB_ANG * (uBasin.x * uBasin.z * exp(-clamp((y - uBasin.y) / uBasin.z, -0.3, 40.0))) + uMist.x * uMist.z * exp(-clamp((y - uMist.y) / uMist.z, -1.0, 40.0)))); }
float nibHG(float mu, float g){ return (1.0 - g * g) / (4.0 * NIB_PI * pow(max(1.0 + g * g - 2.0 * g * mu, 1e-4), 1.5)); }
vec3 nibAirTr = vec3(1.0);         // set by nibAerial: the share of the surface's own light that arrives (mist left out)
// the two layers near the ground: basin haze, then mist
float nibVN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(nibHash(i), nibHash(i + vec2(1.0, 0.0)), f.x), mix(nibHash(i + vec2(0.0, 1.0)), nibHash(i + 1.0), f.x), f.y); }
vec3 nibLowAir(vec3 col, float y0, float y1, float l, vec3 v, vec2 at){
  float mu = dot(v, uKeyDir), yl = min(y0, y1), lb = l * l / (l + 700.0);      // the valley's haze gathers in the distance; houses near by keep their blacks
  if (uBasin.x > 0.0) { vec3 sunE = uKeyE * nibSunLow(max(yl, uBasin.y) + 0.35 * uBasin.z), t = exp(-lb * uBasin.x * NIB_ANG * nibSlab(y0 - uBasin.y, y1 - uBasin.y, uBasin.z)); nibAirTr *= t; col = col * t + (uMistCol + sunE * (0.86 * nibHG(mu, 0.74) + 0.012)) * 0.93 * (1.0 - t); }
  if (uMist.x > 0.0) { vec3 sunM = uKeyE * nibSunLow(max(yl, uMist.y) + 0.4 * uMist.z); float bank = 0.25 + 1.9 * smoothstep(0.25, 0.8, nibVN(at * 0.0021) * 0.65 + nibVN(at.yx * 0.0062 + 7.0) * 0.35);      // it lies in banks
    float t = exp(-l * uMist.x * bank * nibSlab(y0 - uMist.y, y1 - uMist.y, uMist.z)); col = mix((uMistCol + sunM * (nibHG(mu, 0.70) * uMist.w + 0.02)) * 0.98, col, t); }
  return col;
}
// col: radiance leaving P towards the eye at cam. Returns what arrives.
vec3 nibAerial(vec3 col, vec3 P, vec3 cam){
  vec3 d = P - cam; float l = length(d); vec3 v = d / max(l, 1e-3);
  float w = sqrt(clamp(l / uAir.z, 0.0, 1.0)), n0 = 0.5 / 32.0;
  vec3 ins = texture(uAerial, vec3(nibSkyUV(v, uKeyDir), w)).rgb; if (w < n0) ins *= (w * w) / (n0 * n0);      // the first slice sits half a texel in: fade to nothing at the eye
  nibAirTr = exp(-l * (NIB_BETA_R * nibSlab(cam.y, P.y, 8000.0) + NIB_ANG * uAir.x * nibSlab(cam.y, P.y, uAir.y))); col = col * nibAirTr + ins;
  return nibLowAir(col, cam.y, P.y, l, v, P.xz);
}
#endif
`;

// ---------------------------------------------------------------- sun, shadow, sky, surface
export const LIGHTING = /* glsl */`
#ifndef NIB_LIGHTING
#define NIB_LIGHTING
precision highp sampler2DShadow;
#ifndef NIB_CASCADES
#define NIB_CASCADES 3
#endif
#ifdef NIB_STILL
#define NIB_NOISE 0.37
#else
#define NIB_NOISE nibIGN(gl_FragCoord.xy + uFrameJit.xy)
#endif
#ifndef NIB_TAPS
#define NIB_TAPS 8
#endif
uniform sampler2DShadow uShadowMap;       // all cascades in one atlas, 2 x 2 or 3 x 2
#ifdef NIB_PCSS
uniform highp sampler2D uShadowDist;      // same layout, quarter size: metres from the light's near plane to the nearest caster
#endif
uniform mat4 uShadowM[6];                 // world -> tile (0..1, 0..1, metres from the near plane)
uniform vec4 uShadowTile[6];              // atlas offset xy, scale xy
uniform vec4 uShadowInfo[6];              // texel (m), 1 / world width, depth range (m), 1 = in use
uniform vec4 uShadowMeta;                 // reversed depth (1/0), atlas texel, softness tan, strength
uniform sampler2D uCloudShadow; uniform vec4 uCloudShadowP;   // centre xz, 1 / width, strength
uniform vec3 uSH[9];                      // irradiance of sky and lit ground (cosine-convolved, L2)
uniform samplerCube uSkyEnv; uniform float uSkyEnvLod;
uniform vec4 uFrameJit;                   // noise offset xy, frame, time
uniform float uNight;                     // 0 day … 1 night
uniform vec3 uBounceAlb;                  // mean albedo of the ground round about
uniform float uPixelTan;                  // width of a pixel at 1 m
uniform vec4 uLamps[12]; uniform vec4 uLampC; uniform int uLampN;      // flames near the eye: place and strength; colour and clock: engine.setLamps()
#ifdef NIB_BAKE
uniform highp sampler3D uBake; uniform vec4 uBakeO[2]; uniform vec4 uBakeD[2]; uniform vec4 uBakeS; uniform float uBakeK;      // baked light: light.js
#endif
#ifdef NIB_GI
uniform highp sampler3D uGI; uniform vec4 uGIO[3];      // bounce grids: origin and cell size (bounce.js)
#endif

struct Surface {
  vec3 P;         // world position
  vec3 N;         // shading normal (world, unit)
  vec3 Ng;        // geometric normal (world, unit)
  vec3 V;         // towards the eye
  vec3 albedo;    // linear
  float rough;    // perceptual roughness
  float metal;
  float spec;     // reflectance at normal incidence for non-metals (0.04)
  float ao;       // sky visibility, 0..1
  vec3 trans;     // light let through from behind (cloth, leaves), tinted; 0 = opaque
  vec3 emissive;
  float sunVis;   // the surface's own shading of the sun (tile rolls, stone relief), 0..1, direct light only
  float shadowSoft; // extra softening of the sun's shadow in metres (0)
  vec3 scatter;     // light that spreads under the surface: how far it wraps round the form, per colour (0 = none; skin about 0.35, 0.12, 0.06). Use the helpers below
  vec3 sheen; float sheenRough;   // soft rim of raised fibres: wool, velvet
  float open;       // share of the sky this place sees as a rule of thumb (1); only used where no light has been baked
  vec3 fill;        // stand-in for light thrown back by sunlit things near by (radiance, albedo included); fades out wherever that light has been baked
  float coat; float coatRough;    // clear layer on top: water, varnish, glaze (0..1)
};
Surface nibSurface(vec3 P, vec3 N, vec3 cam){
  Surface s; s.P = P; s.N = N; s.Ng = N; s.V = normalize(cam - P); s.albedo = vec3(0.5); s.rough = 0.8; s.metal = 0.0; s.spec = 0.04; s.ao = 1.0; s.trans = vec3(0.0); s.emissive = vec3(0.0); s.shadowSoft = 0.0; s.sunVis = 1.0; s.open = 1.0; s.fill = vec3(0.0); s.scatter = vec3(0.0); s.sheen = vec3(0.0); s.sheenRough = 0.5; s.coat = 0.0; s.coatRough = 0.1; return s;
}
// ---- living and clear things. Set albedo, N, P first, then call one of these, then litSurface().
// skin. curve: how tightly the form bends, 1/m (cheek 15, nose 60, ear or finger 100). thin: 0 solid, 1 an ear or a web of fingers with the sun behind
void nibSkin(inout Surface s, float curve, float thin){ float k = nibSat(curve * 0.012); s.scatter = vec3(0.42, 0.15, 0.07) * (0.35 + 0.65 * k); s.spec = 0.028; s.rough = clamp(s.rough, 0.32, 0.75); s.trans = max(s.trans, vec3(0.55, 0.10, 0.035) * nibSat(thin)); s.coat = max(s.coat, 0.12); s.coatRough = 0.28; }
// marble, alabaster, wax. polish: 0 weathered, 1 polished
void nibMarble(inout Surface s, float polish){ s.scatter = vec3(0.16, 0.135, 0.10) * (0.6 + 0.4 * polish); s.shadowSoft = max(s.shadowSoft, 0.004); s.spec = 0.045; s.rough = mix(s.rough, min(s.rough, 0.22), polish); }
// leaves and grass. thick: 0 young, 1 laurel or ilex
void nibLeaf(inout Surface s, float thick){ vec3 t = s.albedo * vec3(1.15, 1.55, 0.45); s.trans = t * mix(1.05, 0.40, nibSat(thick)); s.scatter = vec3(0.10, 0.14, 0.05); s.coat = 0.35 * nibSat(thick); s.coatRough = 0.34; }
// cloth. nap: 0 linen, 0.4 wool, 1 velvet. open: how much light the weave lets through (shift linen 0.5, wool 0.05)
void nibCloth(inout Surface s, float nap, float open){ s.sheen = mix(vec3(nibLum(s.albedo)), s.albedo, 0.6) * (0.5 * nap) + vec3(0.02 * nap); s.sheenRough = mix(0.65, 0.30, nap); s.scatter = max(s.scatter, vec3(0.10 + 0.12 * nap)); s.spec = 0.03; s.rough = max(s.rough, 0.75); s.trans = max(s.trans, s.albedo * nibSat(open)); }
// a film of water, 0..1: darkens what is porous and adds a clear top layer
void nibWet(inout Surface s, float wet){ wet = nibSat(wet); s.albedo *= mix(1.0, 0.55, wet * s.rough); s.coat = max(s.coat, wet); s.coatRough = mix(0.30, 0.06, wet); }
// roughness that makes up for a normal map blurred by distance: pass the filtered normal before normalising
float nibToksvig(vec3 meanN, float rough){ float l = clamp(length(meanN), 0.05, 1.0), a = rough * rough; return sqrt(sqrt(clamp(a * a + (1.0 - l) / l * 0.5, 0.0, 1.0))); }
vec3 nibIrradiance(vec3 n){
  vec3 r = uSH[0] + uSH[1] * n.y + uSH[2] * n.z + uSH[3] * n.x + uSH[4] * (n.x * n.y) + uSH[5] * (n.y * n.z) + uSH[6] * (3.0 * n.z * n.z - 1.0) + uSH[7] * (n.x * n.z) + uSH[8] * (n.x * n.x - n.y * n.y);
  return max(r, vec3(0.0));
}
#ifdef NIB_BAKE
// baked light on a surface at P facing N: sky and all bounces, without the sun itself. a = 1 where a brick exists. Np: the plain normal, to step off the wall
vec4 nibBaked(vec3 P, vec3 N, vec3 Np){
  float n2 = dot(N, N), g2 = dot(Np, Np); Np = g2 > 1e-8 && g2 < 1e8 ? Np * inversesqrt(g2) : vec3(0.0, 1.0, 0.0); N = n2 > 1e-8 && n2 < 1e8 ? N * inversesqrt(n2) : Np;      // small parts packed for phones may bring no direction at all
  for (int l = 0; l < 2; l++) {
    float h = uBakeO[l].w; if (h <= 0.0) continue; vec3 q = (P + Np * h * 0.40) / h, B = vec3(8.0, 4.0, 8.0), b = floor(q / B), i = b - uBakeO[l].xyz; if (any(lessThan(i, vec3(0.0))) || any(greaterThanEqual(i, uBakeD[l].xyz))) continue;
    int n = int(uBakeD[l].w) + (int(i.z) * int(uBakeD[l].y) + int(i.y)) * int(uBakeD[l].x) + int(i.x), w = int(uBakeS.x), a = w * int(uBakeS.y); vec3 e = texelFetch(uBake, ivec3(n % w, (n % a) / w, int(uBakeS.w) + n / a), 0).rgb; if (e.x < 0.5) continue;
    vec3 t = vec3((e.x - 1.0) * 54.0, e.y * 5.0, e.z * 9.0) + (q - b * B) + 0.5, k = N * N; vec3 s = vec3(uBakeS.xyz);
    return vec4(textureLod(uBake, (t + vec3(N.x < 0.0 ? 9.0 : 0.0, 0.0, 0.0)) / s, 0.0).rgb * k.x + textureLod(uBake, (t + vec3(N.y < 0.0 ? 27.0 : 18.0, 0.0, 0.0)) / s, 0.0).rgb * k.y + textureLod(uBake, (t + vec3(N.z < 0.0 ? 45.0 : 36.0, 0.0, 0.0)) / s, 0.0).rgb * k.z, uBakeK);
  }
  return vec4(0.0);
}
#endif
#ifdef NIB_GI
// sunlight thrown back by the town: rgb = irradiance on a surface at P facing N, a = how far the grids know this place
vec4 nibBounce(vec3 P, vec3 N){
  vec3 E = vec3(0.0); float left = 1.0;
  for (int l = 0; l < 3; l++) {
    float c = uGIO[l].w; if (c <= 0.0) continue; vec3 q = (P + N * c * 0.75 - uGIO[l].xyz) / c, e = abs(q / vec3(96.0, 32.0, 96.0) - 0.5) * 2.0; float w = left * (1.0 - smoothstep(0.78, 0.96, max(e.x, max(e.y, e.z)))); if (w <= 0.0) continue;
    q = clamp(q, vec3(0.5), vec3(95.5, 31.5, 95.5)); vec3 a = vec3(q.x / 192.0, (q.y + 32.0 * float(l)) / 96.0, q.z / 96.0), c1; vec4 c0 = textureLod(uGI, a, 0.0); w *= smoothstep(0.02, 0.20, c0.a); if (w <= 0.0) continue; c0.rgb /= c0.a; c1 = textureLod(uGI, a + vec3(0.5, 0.0, 0.0), 0.0).rgb / c0.a;
    E += w * c0.rgb * max(0.25 + 0.5 * dot(N, c1) / max(nibLum(c0.rgb), 1e-6), 0.02); left -= w; if (left < 0.01) break;
  }
  return vec4(E, 1.0 - left);
}
#endif
float nibCloudShadow(vec3 P){
  float ly = max(uKeyDir.y, 0.03); vec2 uv = (P.xz - uKeyDir.xz * (P.y / ly) - uCloudShadowP.xy) * uCloudShadowP.z + 0.5;
  float e = max(abs(uv.x - 0.5), abs(uv.y - 0.5)); float s = texture(uCloudShadow, uv).r;
  float d = length(P - cameraPosition);                                            // near by, shade from a cloud outside the picture reads as a fault: it stays faint there and full on the hills
  return mix(1.0, s, uCloudShadowP.w * (1.0 - smoothstep(0.42, 0.5, e)) * mix(0.15, 1.0, smoothstep(900.0, 3500.0, d)));
}
float nibShadowTap(int c, vec2 uv, float zm){
  float z = zm / uShadowInfo[c].z; z = uShadowMeta.x > 0.5 ? 1.0 - z : z;
  return texture(uShadowMap, vec3(uShadowTile[c].xy + clamp(uv, 0.0008, 0.9992) * uShadowTile[c].zw, clamp(z, 0.0, 1.0)));
}
// 0 = in shade, 1 = in the sun. lift: metres to raise the point towards the light first (thin cloth lit from behind)
float nibSunShadow(vec3 P, vec3 Ng, float lift, float soft){
  float noise = NIB_NOISE; int c = -1; vec3 s = vec3(0.0); float edge = 0.0;
  float ndl = dot(Ng, uKeyDir); vec3 Nf = ndl < 0.0 ? -Ng : Ng; ndl = abs(ndl);
  for (int i = 0; i < NIB_CASCADES; i++) {
    if (uShadowInfo[i].w < 0.5) continue;
    float tx = uShadowInfo[i].x;
    vec3 Q = P + uKeyDir * (lift + tx * 0.6) + Nf * tx * (0.7 + 1.6 * (1.0 - ndl));
    s = (uShadowM[i] * vec4(Q, 1.0)).xyz; edge = max(abs(s.x - 0.5), abs(s.y - 0.5));
    if (edge < 0.49 - 0.05 * noise * noise && s.z > 0.0) { c = i; break; }
  }
  if (c < 0) return 1.0;
  vec4 info = uShadowInfo[c]; float r = info.x * 1.1 + soft; int taps = NIB_TAPS; const mat2 GA = mat2(-0.737369, 0.675490, -0.675490, -0.737369);      // the golden angle, turned step by step
#if NIB_TAPS < 16 && !defined(NIB_FULLTAPS)
  if (c > 1) taps = min(taps, 4);                                                  // far tiles are coarser than any penumbra
#endif
#ifdef NIB_PCSS
#ifdef NIB_FILM
#define NIB_SEEK 14
  if (c < 5) {                                                                     // film: the true half shadow of a sun half a degree wide, for casters up to 200 m off
    float sr = clamp(uShadowMeta.z * 200.0, info.x * 2.0, info.x * 64.0),
#else
#define NIB_SEEK 6
  if (c < max(2, NIB_CASCADES - 3)) {
    float sr = clamp(uShadowMeta.z * 40.0, info.x * 2.0, info.x * 24.0),
#endif
          bd = 0.0, bn = 0.0; vec2 k = vec2(cos(noise * 6.2832), sin(noise * 6.2832)) * sr * info.y;
    for (int i = 0; i < NIB_SEEK; i++) { float d = texture(uShadowDist, uShadowTile[c].xy + clamp(s.xy + k * sqrt((float(i) + 0.5) / float(NIB_SEEK)), 0.002, 0.998) * uShadowTile[c].zw).r; if (d < s.z - info.x * 2.0) { bd += d; bn += 1.0; } k = GA * k; }
    if (bn > 0.5) r = clamp((s.z - bd / bn) * uShadowMeta.z, r, max(r, sr));
#if NIB_TAPS < 16 && !defined(NIB_FULLTAPS)
    if (bn < 0.5 || bn > 5.5) taps = min(taps, 3);                                 // open sun or deep shade: only the edges need them all
#endif
  }
#endif
  float sum = 0.0, zr = s.z - info.x * 0.35 - r * (1.0 - ndl) * 0.8, nt = float(taps); vec2 q = vec2(cos(noise * 6.2832 + 1.7), sin(noise * 6.2832 + 1.7)) * r * info.y;
  for (int i = 0; i < taps; i++) { sum += nibShadowTap(c, s.xy + q * sqrt((float(i) + 0.5) / nt), zr); q = GA * q; }
  float v = sum / nt;
  if (c == NIB_CASCADES - 1) v = mix(v, 1.0, smoothstep(0.40, 0.49, edge));
  return v;
}
float nibGGX(float NdH, float a){ float a2 = a * a, d = NdH * NdH * (a2 - 1.0) + 1.0; return a2 / (NIB_PI * d * d + 1e-7); }
vec3 nibSpec(vec3 N, vec3 V, vec3 L, float rough, vec3 F0){
  vec3 H = normalize(V + L); float NdH = nibSat(dot(N, H)), NdV = max(dot(N, V), 1e-3), NdL = max(dot(N, L), 1e-3), VdH = nibSat(dot(V, H));
  float a = max(rough * rough, 0.004), k = a * 0.5, vis = 1.0 / ((NdV * (1.0 - k) + k) * (NdL * (1.0 - k) + k) * 4.0);
  return min(nibGGX(NdH, a) * vis, 400.0) * (F0 + (1.0 - F0) * pow(1.0 - VdH, 5.0));
}
vec3 nibEnvBRDF(vec3 F0, float rough, float NdV){
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a004 = min(r.x * r.x, exp2(-9.28 * NdV)) * r.x + r.y; vec2 AB = vec2(-1.04, 1.04) * a004 + r.zw; return F0 * AB.x + AB.y;
}
// the sky (with its clouds, sun glow and the hazy ground below) as seen in direction R, blurred by roughness
vec3 nibSkyReflect(vec3 R, float rough){ return textureLod(uSkyEnv, R, clamp(log2(max(rough * rough, 0.008) * 128.0), 0.0, uSkyEnvLod)).rgb; }
// radiance of a candle- or oil-lit window (about 1900 K), scaled to the night exposure; use as s.emissive. seed picks which are lit and how they waver
vec3 nibLampGlow(float seed, float share){
  float on = step(fract(seed * 7.13), share), f = 0.86 + 0.14 * sin(uFrameJit.w * (5.0 + 4.0 * fract(seed * 3.7)) + seed * 40.0) * sin(uFrameJit.w * 2.3 + seed * 11.0);
  return vec3(0.030, 0.0125, 0.0028) * (uNight * on * f * (0.4 + fract(seed * 5.31)));
}
// Outgoing light at the surface, before the air. ambientShare: how much of it comes from sky and bounce (screen-space occlusion acts on that part).
vec3 nibShade(Surface s, out float ambientShare){
  vec3 dN = dFdx(s.N), dM = dFdy(s.N); float ks = min(0.30, 0.6 * (dot(dN, dN) + dot(dM, dM))), foot = uPixelTan * distance(s.P, cameraPosition);      // fast-turning normals -> rougher, no sparkle
  s.rough = mix(s.rough, max(s.rough, 0.62), 0.85 * smoothstep(0.015, 0.22, foot)); s.coatRough = mix(s.coatRough, 0.5, smoothstep(0.01, 0.15, foot));      // relief finer than a pixel has become roughness
  float rough = sqrt(sqrt(clamp(pow(max(s.rough, 0.045), 4.0) + ks, 0.0, 1.0)));
  vec3 F0 = mix(vec3(s.spec), s.albedo, s.metal), diff = s.albedo * (1.0 - s.metal);
  float ndl = dot(s.N, uKeyDir), gdl = dot(s.Ng, uKeyDir), NdV = max(dot(s.N, s.V), 1e-3);
  bool through = dot(s.trans, vec3(1.0)) > 1e-4;
  vec3 direct = vec3(0.0);
  vec3 sunHere = uKeyE * nibSunLow(s.P.y);
  if (uKeyE.g > 1e-5) {
    float cs = nibCloudShadow(s.P) * clamp(s.sunVis, 0.0, 1.0);
    float mw = max(s.scatter.r, max(s.scatter.g, s.scatter.b));
    if (ndl > -mw && gdl > -0.05 - mw) {
      float sh = nibSunShadow(s.P, s.Ng, through ? 0.09 : mw * 0.03, through ? max(s.shadowSoft, 0.010) : s.shadowSoft) * smoothstep(-0.05 - mw, 0.12, gdl);
      vec3 wr = s.scatter, nl = mw > 0.0 ? max((ndl + wr) / ((1.0 + wr) * (1.0 + wr)), vec3(0.0)) : vec3(max(ndl, 0.0)), sh3 = mw > 0.0 ? pow(vec3(sh), 1.0 / (1.0 + 2.2 * wr)) : vec3(sh); float nls = max(ndl, 0.0);      // light creeps past the edge of shade, red furthest
      direct += sunHere * cs * (nl * sh3 * diff / NIB_PI + min(nls * sh * nibSpec(s.N, s.V, uKeyDir, rough, F0), vec3(1.6)));      // five times a white wall at most: small curved things far off would glitter
      if (s.sheen.r + s.sheen.g + s.sheen.b > 0.0) { vec3 H = normalize(s.V + uKeyDir); float sn = sqrt(max(1.0 - pow(nibSat(dot(s.N, H)), 2.0), 0.0)), ia = 1.0 / max(s.sheenRough, 0.08); direct += sunHere * cs * s.sheen * (nls * sh * (2.0 + ia) * pow(sn, ia) / (2.0 * NIB_PI) / (4.0 * (nls + NdV - nls * NdV) + 1e-3)); }
      if (s.coat > 0.0) direct += sunHere * cs * nibSpec(normalize(mix(s.N, s.Ng, 0.6)), s.V, uKeyDir, max(s.coatRough, 0.05), vec3(0.04)) * (nls * sh * s.coat);
    }
    if (through && gdl < 0.15) {                                                  // sun on the far face, glowing through the weave
      float sh = nibSunShadow(s.P, s.Ng, 0.03, max(s.shadowSoft, 0.004)) * cs, back = nibSat(-ndl * 0.92 + 0.08);
      float fw = pow(nibSat(dot(-s.V, uKeyDir)), 12.0);                          // a little brighter when you look towards the sun
      direct += sunHere * s.trans * (sh * (back / NIB_PI) * (1.0 + 1.6 * fw));
    }
  }
  vec3 irr = nibIrradiance(s.N); float known = 0.0; vec3 amb = vec3(0.0);
#ifdef NIB_BAKE
  vec4 bk = nibBaked(s.P, s.N, s.Ng); known = bk.a; irr = mix(irr, bk.rgb, known);
#endif
  float ao = clamp(s.ao * mix(pow(clamp(s.open, 0.0, 1.0), 1.35), 1.0, known), 0.0, 1.0);      // open: share of the sky a lane leaves; the walls opposite are dark at their feet too, so it falls faster than the sky alone
  vec3 a = 2.0404 * diff - 0.3324, b = -4.7951 * diff + 0.6417, c = 2.7552 * diff + 0.6903;       // light between surfaces brightens creases of pale stone
  vec3 aoc = max(vec3(ao), ((ao * a + b) * ao + c) * ao);
#if defined(NIB_GI) && !defined(NIB_BAKE)
  { vec4 g = nibBounce(s.P, s.N); known = g.a; irr = max(irr - uBounceAlb * uKeyE * (known * max(uKeyDir.y, 0.0) * 0.31 * (1.0 - s.N.y)), irr * 0.3);       // the sky map's own idea of sunlit ground makes way for the real thing
    amb += g.rgb * diff / NIB_PI * (0.40 + 0.60 * ao); if (through) { vec4 gb = nibBounce(s.P, -s.N); amb += gb.rgb * s.trans / NIB_PI * (0.40 + 0.60 * ao); } }
#endif
  amb += irr * (diff / NIB_PI) * aoc;
  if (through) { vec3 far = nibIrradiance(-s.N);
#ifdef NIB_BAKE
    vec4 bf = nibBaked(s.P, -s.N, -s.Ng); far = mix(far, bf.rgb, bf.a);
#endif
    amb += far * (s.trans / NIB_PI) * aoc; }
  // sunlit walls and paving opposite throw their warm light into closed-in places: strongest on walls that face away from the sun and on undersides
  vec2 Lh = uKeyDir.xz / max(length(uKeyDir.xz), 1e-3); float opp = nibSat(-dot(s.N.xz, Lh)) * length(uKeyDir.xz) * 0.55 + nibSat(0.35 - 0.65 * s.N.y) * max(uKeyDir.y, 0.0) * 0.5;
  opp *= mix(0.25, 1.0, smoothstep(0.10, 0.70, uKeyDir.y)) * (1.0 - known);      // strengths measured from the baked light in streets: 7 % of the sun at noon, 1 to 2 % when it is low
#ifdef NIB_MACHINE
  opp *= 0.15;                                                                                       // up in the air no wall stands opposite; the light from below is in the sky's own map
#endif
  amb += sunHere * uBounceAlb * (diff + s.trans) * (opp * (0.18 + 0.82 * (1.0 - clamp(s.open, 0.0, 1.0))) * clamp(s.ao, 0.0, 1.0) * 0.95 / NIB_PI);      // a shut lane catches more of it, a crack or a reveal less
  vec3 R = reflect(-s.V, s.N); float hor = nibSat(1.0 + dot(R, s.Ng)); hor *= hor;
  float so = nibSat(pow(NdV + ao, exp2(-16.0 * rough - 1.0)) - 1.0 + ao) * hor;
  vec3 mir = nibSkyReflect(R, rough);
#ifdef NIB_BAKE
  { vec4 br = nibBaked(s.P, R, s.Ng); vec3 free = nibIrradiance(R); float see = nibSat(nibLum(br.rgb) / max(nibLum(free), 1e-6)); mir = mix(mir, mix(br.rgb / NIB_PI, mir, see * see), br.a); }      // in a lane the shine shows the lit wall opposite, not the open sky
#endif
  amb += mir * nibEnvBRDF(F0, rough, NdV) * so;
  if (s.sheen.r + s.sheen.g + s.sheen.b > 0.0) amb += irr / NIB_PI * s.sheen * (pow(1.0 - NdV, 3.0) * 0.9 * ao);
  if (s.coat > 0.0) { vec3 nc = normalize(mix(s.N, s.Ng, 0.6)); float fc = (0.04 + 0.96 * pow(1.0 - max(dot(nc, s.V), 0.0), 5.0)) * s.coat; amb = amb * (1.0 - fc) + nibSkyReflect(reflect(-s.V, nc), s.coatRough) * fc * so; direct *= 1.0 - fc * 0.5; }
  vec3 sum = direct + amb; ambientShare = nibLum(amb) / max(nibLum(sum), 1e-6);
  for (int i = 0; i < uLampN; i++) { vec3 v = uLamps[i].xyz - s.P; float d2 = dot(v, v); if (d2 > 196.0) continue; v *= inversesqrt(d2 + 1e-4);      // no shadow: a flame that stands off its wall lights only what faces it
    float w = 1.0 - d2 / 196.0, fl = 0.86 + 0.14 * sin(uLampC.w * 9.1 + float(i) * 2.4) * sin(uLampC.w * 5.3 + float(i) * 4.1), nl = nibSat(dot(s.N, v)) * smoothstep(-0.05, 0.1, dot(s.Ng, v)) * 0.9 + 0.1 * nibSat(0.5 + 0.5 * dot(s.Ng, v));
    sum += uLampC.rgb * uLamps[i].w * fl * w * w * nl * mix(ao, 1.0, 0.3) / (d2 + 0.12) * (diff + s.trans * 0.5) / NIB_PI; }
  return sum + s.emissive + s.fill * (1.0 - known);
}
// THE call for every opaque surface: light, shadow, sky, bounce and air. rgb = radiance at the eye.
// alpha carries data for the post passes: ambient share (0..1), plus 2 when NIB_MACHINE is defined. Write it to the frame buffer unchanged.
vec4 litSurface(Surface s, vec3 cam){
  float amb; vec3 c = nibShade(s, amb); float l0 = nibLum(c);
  c = nibAerial(c, s.P, cam);
  amb *= nibSat(l0 * nibAirTr.g / max(nibLum(c), 1e-6));
#ifdef NIB_MACHINE
  amb += 2.0;
#endif
  return vec4(min(c, vec3(2000.0)), amb);
}
// Water: sky mirror + sun glitter + body colour. N may be rippled; rough grows with distance as ripples fall below a pixel.
vec4 litWater(vec3 P, vec3 N, float rough, vec3 body, vec3 cam, vec3 mirror, float mirrorMix){
  vec3 V = normalize(cam - P); float NdV = max(dot(N, V), 0.02), F = 0.02 + 0.98 * pow(1.0 - NdV, 5.0) / (1.0 + 5.0 * rough * rough);
  vec3 R = reflect(-V, N); R.y = abs(R.y); vec3 sky = mix(nibSkyReflect(R, rough), mirror, mirrorMix);
  float sh = uKeyE.g > 1e-5 ? nibSunShadow(P, vec3(0.0, 1.0, 0.0), 0.0, 0.0) * nibCloudShadow(P) : 0.0;
  vec3 fill = nibIrradiance(vec3(0.0, 1.0, 0.0));
#ifdef NIB_BAKE
  { vec4 b = nibBaked(P, vec3(0.0, 1.0, 0.0), vec3(0.0, 1.0, 0.0)); fill = mix(fill, b.rgb, b.a); }
#endif
  vec3 c = sky * F + body * (fill + uKeyE * (max(uKeyDir.y, 0.0) * sh)) / NIB_PI * (1.0 - F);
  c += uKeyE * nibSunLow(P.y) * (max(dot(N, uKeyDir), 0.0) * sh) * nibSpec(N, V, uKeyDir, max(rough, 0.06), vec3(0.02));
  return vec4(min(nibAerial(c, P, cam), vec3(2000.0)), 0.0);
}
#endif
`;

// the picture is built up from several smaller ones, each shifted by a part of a pixel: surfaces are read as fine as the finished picture can show them
const BIAS = /* glsl */`
#ifdef NIB_BIAS
#define textureGrad(s,p,a,b) textureGrad(s,p,(a)*NIB_BIAS,(b)*NIB_BIAS)
#endif
`;
export const PARS = UTIL + AERIAL + LIGHTING + BIAS;

// `#include <nib_pars>` works in any ShaderMaterial / patched material once this module is loaded.
ShaderChunk.nib_util = UTIL; ShaderChunk.nib_aerial = UTIL + AERIAL; ShaderChunk.nib_pars = PARS;
