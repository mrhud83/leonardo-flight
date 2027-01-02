// src/render/post.js — GLSL of the camera: sky picture, ambient occlusion, temporal resolve through the lens, depth of field, motion blur, bloom, meter, film.
import { UTIL, AERIAL, PARS } from './common.glsl.js';

// depth buffer value -> metres in front of the camera. uDepthP: near, far, mode (0 plain, 1 reversed, 2 logarithmic)
export const DEPTHFN = /* glsl */`
uniform highp sampler2D uDepth; uniform vec4 uDepthP;
float linZ(float d){ float n = uDepthP.x, f = uDepthP.y; if (uDepthP.z > 1.5) return exp2(d * log2(f + 1.0)) - 1.0; if (uDepthP.z > 0.5) return n * f / (d * (f - n) + n); return n * f / max(f - d * (f - n), 1e-6); }
`;
// lens: uLensO = half extents of the picture on the lens plane (xy), bend c (z); uLensB = half extents of the rendered buffer (tangents)
export const LENSFN = /* glsl */`
uniform vec4 uLensO; uniform vec2 uLensB;
vec2 toBuffer(vec2 uv){ vec2 q = (uv * 2.0 - 1.0) * uLensO.xy; q /= max(1.0 - uLensO.z * dot(q, q), 0.05); return q / uLensB * 0.5 + 0.5; }
vec2 toPicture(vec2 t){ float r2 = dot(t, t); vec2 q = t * 2.0 / (1.0 + sqrt(max(0.0, 1.0 + 4.0 * uLensO.z * r2))); return q / uLensO.xy * 0.5 + 0.5; }
`;

export const skyVert = /* glsl */`uniform float uFarZ; uniform mat4 uInvP; varying vec3 vD; void main(){ gl_Position = vec4(position.xy, uFarZ, 1.0); vec3 v = vec3(position.xy * vec2(uInvP[0][0], uInvP[1][1]) + vec2(uInvP[3][0], uInvP[3][1]), -1.0); vD = transpose(mat3(viewMatrix)) * v; }`;
export const skyFrag = UTIL + AERIAL + /* glsl */`
varying vec3 vD; uniform sampler2D uSkyView; uniform vec3 uL; uniform vec3 uGroundRad; uniform vec3 uNightSky; uniform vec3 uSkyLook; uniform vec3 uSunDir; uniform vec3 uSunDisc; uniform vec3 uMoonDir; uniform vec3 uMoonE; uniform float uMoonPhase; uniform float uStars;
uniform sampler2D uClouds; uniform vec2 uRes; uniform vec4 uFrameJit; uniform float uSpread;
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(nibHash(i), nibHash(i + vec2(1.0, 0.0)), f.x), mix(nibHash(i + vec2(0.0, 1.0)), nibHash(i + 1.0), f.x), f.y); }
vec3 stars(vec3 d){
  // cells on the faces of a cube, one star or none in each
  vec3 a = abs(d); vec2 p; float f; if (a.x > a.y && a.x > a.z) { p = d.zy / a.x; f = d.x > 0.0 ? 1.0 : 2.0; } else if (a.y > a.z) { p = d.xz / a.y; f = d.y > 0.0 ? 3.0 : 4.0; } else { p = d.xy / a.z; f = d.z > 0.0 ? 5.0 : 6.0; }
  vec3 c = vec3(0.0);
  for (int k = 0; k < 2; k++) {
    float n = k == 0 ? 46.0 : 120.0; vec2 q = p * n, i = floor(q), o = vec2(nibHash(i + f * 17.0), nibHash(i.yx + f * 31.0 + 5.0)) * 0.8 + 0.1; float h = nibHash(i * 1.7 + f * 7.0 + float(k) * 3.0);
    float r = length((q - i - o) / n), m = pow(h, k == 0 ? 70.0 : 16.0) * (k == 0 ? 1.6 : 0.09), tw = 0.8 + 0.2 * sin(uFrameJit.w * (3.0 + 5.0 * o.x) + h * 50.0);
    c += mix(vec3(1.0, 0.80, 0.62), vec3(0.72, 0.83, 1.0), o.y) * m * tw * exp(-r * r / (uSpread * uSpread * 0.6));
  }
  return c * 0.060;
}
void main(){
  vec3 d = normalize(vD); vec4 sv = texture(uSkyView, nibSkyUV(d, uL)); vec3 c = sv.rgb + uGroundRad * sv.a;       // where the world ends the hazy land goes on
  // the painter's sky: gold gathers towards a low sun, blue deepens overhead and away from it, a breath of rose opposite
  { float m = dot(d, uL), up = smoothstep(0.0, 0.42, d.y), to = pow(nibSat(m * 0.5 + 0.5), 4.0), off = nibSat(-m) * (1.0 - smoothstep(0.02, 0.22, d.y));
    c *= mix(vec3(1.0), vec3(1.10, 0.99, 0.76), uSkyLook.x * to * (1.0 - 0.75 * up)); c *= mix(vec3(1.0), vec3(0.72, 0.87, 1.08), uSkyLook.y * up * (1.0 - 0.7 * to)); c *= mix(vec3(1.0), vec3(1.06, 0.97, 1.01), uSkyLook.x * off); c *= mix(vec3(1.0), vec3(1.085, 0.955, 0.975), uSkyLook.x * (1.0 - smoothstep(0.0, 0.20, d.y)) * (1.0 - 0.6 * to));
    c = max(mix(vec3(nibLum(c)), c, 1.0 + uSkyLook.z), vec3(0.0));
    c = mix(c, mix(vec3(nibLum(c)), c, 0.62) * mix(0.50, 0.20, smoothstep(0.0, 0.55, d.y)), uStars); }      // moonlight: the eye sees little colour, and far less light overhead than a camera left open would
  if (d.y > -0.02) {
    vec3 ext = exp(-vec3(0.05, 0.10, 0.22) / max(d.y + 0.03, 0.03)); if (uStars > 0.0) c += stars(d) * uStars * ext;
    float mu = dot(d, uSunDir), r = acos(clamp(mu, -1.0, 1.0)); if (r < 0.02) { float x = nibSat(r / 0.00465), limb = 1.0 - 0.6 * (1.0 - sqrt(max(0.0, 1.0 - x * x))); c += min(uSunDisc, vec3(14000.0)) * limb * (1.0 - smoothstep(0.00465 - uSpread * 0.6, 0.00465 + uSpread * 0.6, r)); }
    float m = dot(d, uMoonDir); if (m > 0.99995) { vec3 u = normalize(cross(uMoonDir, vec3(0.0, 1.0, 0.0))), w = cross(u, uMoonDir); vec2 q = vec2(dot(d, u), dot(d, w)) / 0.0046; float r2 = dot(q, q);
      if (r2 < 1.0) { float z = sqrt(1.0 - r2); vec3 n = vec3(q, z); float pa = (1.0 - uMoonPhase) * 3.14159; float lit = smoothstep(-0.05, 0.35, dot(n, vec3(sin(pa), 0.0, cos(pa)))); float mare = 0.62 + 0.38 * smoothstep(0.35, 0.62, vn(q * 1.9 + 3.0) * 0.65 + vn(q * 5.0) * 0.35); c = mix(c, uMoonE * lit * mare * 0.55 + c * 0.3, 1.0 - smoothstep(0.90, 1.0, sqrt(r2))); } }
  }
  vec4 cl = texture(uClouds, gl_FragCoord.xy / uRes); c = c * cl.a + cl.rgb * mix(1.0, 0.35, uStars);
  float l = 90000.0; c = nibLowAir(c + uNightSky, cameraPosition.y, max(cameraPosition.y + d.y * l, 0.0), d.y < 0.0 ? min(l, cameraPosition.y / max(-d.y, 1e-4)) : l, d, vec2(170.0, 60.0));
  gl_FragColor = vec4(min(c, vec3(14000.0)), 0.0);
}`;

export const aoFrag = UTIL + DEPTHFN + /* glsl */`
uniform vec2 uLensB; uniform vec2 uTexel; uniform vec4 uFrameJit; uniform float uRad;
// the point is taken where the depth was drawn, in the middle of its pixel: half a pixel beside it, a wall seen at a slant would shade itself in stripes.
// A half-size pass stands exactly on the line between two pixels: the 0.02 keeps rounding from giving two neighbours the same pixel, which left a surface without a direction
vec3 vp(vec2 uv){ vec2 k = vec2(textureSize(uDepth, 0)), q = clamp(floor(uv * k + 0.02), vec2(0.0), k - 1.0); float z = linZ(texelFetch(uDepth, ivec2(q), 0).r); return vec3(((q + 0.5) / k * 2.0 - 1.0) * uLensB * z, z); }
void main(){
  vec3 p = vp(vUv); if (p.z > 2500.0) { outColor = vec4(1.0, p.z, 0.0, 1.0); return; }
  vec3 r = vp(vUv + vec2(uTexel.x, 0.0)) - p, l = p - vp(vUv - vec2(uTexel.x, 0.0)), t = vp(vUv + vec2(0.0, uTexel.y)) - p, b = p - vp(vUv - vec2(0.0, uTexel.y));
  vec3 dx = abs(r.z) < abs(l.z) ? r : l, dy = abs(t.z) < abs(b.z) ? t : b, n = normalize(cross(dx, dy)); if (dot(n, p) > 0.0) n = -n;
  float R = uRad * (1.0 + p.z * 0.012), px = clamp(R / (p.z * uLensB.y) * 0.5, uTexel.y * 3.0, 0.12), asp = uTexel.x / uTexel.y; R = px * 2.0 * uLensB.y * p.z;
  float o = 0.0, ph = nibIGN(gl_FragCoord.xy + uFrameJit.xy) * 6.2832; const int N = AO_N;
  for (int i = 0; i < N; i++) { vec2 k = nibVogel(i, N, ph) * px; k.x *= asp; vec3 v = vp(vUv + k) - p; float d2 = dot(v, v), c = dot(v, n) * inversesqrt(d2 + 1e-6); o += max(0.0, c - 0.08 - 0.0008 * p.z / R) * nibSat(1.0 - d2 / (R * R)); }
  float a = nibSat(1.0 - o / float(N) * 2.6); outColor = vec4(mix(a, 1.0, smoothstep(900.0, 2500.0, p.z)), p.z, 0.0, 1.0);
}`;
// Film: light thrown from one surface to another, gathered from the picture itself. Each sample is a small lit patch: how much of it this point sees, and how squarely.
// Written as a share of the sky light falling on the same point, so the resolve can scale the point's own ambient light with it.
export const bounceFrag = UTIL + DEPTHFN + /* glsl */`
uniform vec2 uLensB; uniform vec4 uCurSize; uniform vec4 uFrameJit; uniform sampler2D uCur; uniform vec3 uSH[9]; uniform mat4 uCamWorld; uniform vec3 uKeyDir;
// the point is taken where the depth was drawn, in the middle of its pixel: half a pixel beside it, a wall seen at a slant would shade itself in stripes.
// A half-size pass stands exactly on the line between two pixels: the 0.02 keeps rounding from giving two neighbours the same pixel, which left a surface without a direction
vec3 vp(vec2 uv){ vec2 k = vec2(textureSize(uDepth, 0)), q = clamp(floor(uv * k + 0.02), vec2(0.0), k - 1.0); float z = linZ(texelFetch(uDepth, ivec2(q), 0).r); return vec3(((q + 0.5) / k * 2.0 - 1.0) * uLensB * z, z); }
vec3 nrm(vec2 uv, vec3 p){ vec2 e = uCurSize.zw; vec3 r = vp(uv + vec2(e.x, 0.0)) - p, l = p - vp(uv - vec2(e.x, 0.0)), t = vp(uv + vec2(0.0, e.y)) - p, b = p - vp(uv - vec2(0.0, e.y)); vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(t.z) < abs(b.z) ? t : b) + 1e-20); return dot(n, p) > 0.0 ? -n : n; }
// the last centimetres: a short walk towards the sun through the depth picture. 1 = open, 0 = something stands close by
float contact(vec3 p, vec3 n){
  vec3 L = uKeyDir * mat3(uCamWorld); L.z = -L.z; if (uKeyDir.y < 0.01 || dot(n, L) < 0.10 || p.z > 900.0) return 1.0; float len = clamp(p.z * 0.022, 0.10, 2.2), j = nibHash(gl_FragCoord.xy + uFrameJit.xy * 2.71 + 4.0); vec3 o = p + n * (p.z * uCurSize.w * uLensB.y * 3.0);
  for (int i = 0; i < 16; i++) { float t = (float(i) + j) / 16.0; vec3 q = o + L * (len * t * t); if (q.z < 0.06) break; vec2 uv = q.xy / q.z / uLensB * 0.5 + 0.5; if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) break; float z = linZ(textureLod(uDepth, uv, 0.0).r), g = q.z - z; if (g > q.z * 0.0006 + 0.004 && g < len * 0.35 + 0.02) return 0.0; }
  return 1.0;
}
void main(){
  outColor = vec4(0.0, 0.0, 0.0, 1.0); vec3 p = vp(vUv); if (p.z > 2500.0) return; vec3 n = nrm(vUv, p); float open = contact(p, n); outColor.a = open;
#if BOUNCE > 0
  const float REACH = 6.0;      // farther light comes from the grids of bounce.js
  float r0 = 3.0 * uCurSize.w * 2.0 * uLensB.y, r1 = min(REACH / p.z, 0.8 * uLensB.y); if (r1 < r0 * 2.0) return;                 // radii on the lens plane
  float ph = nibHash(gl_FragCoord.xy + uFrameJit.xy * 3.17), u0 = nibHash(gl_FragCoord.yx + uFrameJit.yx * 5.03 + 9.0), lr = log(r1 / r0); vec3 E = vec3(0.0);
  for (int i = 0; i < BOUNCE; i++) {
    float r = r0 * exp(lr * (float(i) + u0) / float(BOUNCE)), a = (float(i) * 0.381966 + ph) * 6.2831853; vec2 uv = vUv + vec2(cos(a), sin(a)) * r / uLensB * 0.5; if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) continue;
    vec3 q = vp(uv), v = q - p; float d2 = dot(v, v); if (d2 > REACH * REACH * 1.5 || d2 < 1e-6) continue; vec3 w = v * inversesqrt(d2); float cr = dot(n, w); if (cr <= 0.02) continue;
    vec3 m = nrm(uv, q); float cs = -dot(m, w); if (cs <= 0.02) continue; float face = max(-dot(m, normalize(q)), 0.12);
    float area = q.z * q.z * 6.2831853 * r * r * lr / float(BOUNCE) / face; E += min(texture(uCur, uv).rgb, vec3(60.0)) * min(cr * cs * area / max(d2, area * 0.5), 0.5) * (1.0 - smoothstep(REACH * 0.6, REACH * 1.2, sqrt(d2)));
  }
  vec3 N = mat3(uCamWorld) * vec3(n.xy, -n.z), sky = max(uSH[0] + uSH[1] * N.y + uSH[2] * N.z + uSH[3] * N.x + uSH[4] * (N.x * N.y) + uSH[5] * (N.y * N.z) + uSH[6] * (3.0 * N.z * N.z - 1.0) + uSH[7] * (N.x * N.z) + uSH[8] * (N.x * N.x - N.y * N.y), vec3(1e-4));
  outColor = vec4(min(E / sky, vec3(4.0)) * (1.0 - smoothstep(1200.0, 2500.0, p.z)), open);
#endif
}`;
export const aoBlurFrag = /* glsl */`uniform sampler2D uTex; uniform vec2 uTexel; void main(){ ivec2 p = ivec2(gl_FragCoord.xy), mx = textureSize(uTex, 0) - 1; vec4 c = texelFetch(uTex, p, 0); float s = 0.0, w = 0.0;
  // the depth a flat surface would have next to this point: without it a wall seen at a slant keeps its noise as upright stripes
  float l = c.y - texelFetch(uTex, max(p - ivec2(1, 0), ivec2(0)), 0).y, r = texelFetch(uTex, min(p + ivec2(1, 0), mx), 0).y - c.y, d = c.y - texelFetch(uTex, max(p - ivec2(0, 1), ivec2(0)), 0).y, u = texelFetch(uTex, min(p + ivec2(0, 1), mx), 0).y - c.y; vec2 g = vec2(abs(l) < abs(r) ? l : r, abs(d) < abs(u) ? d : u);
  for (int j = -1; j <= 2; j++) for (int i = -1; i <= 2; i++) { vec4 t = texelFetch(uTex, clamp(p + ivec2(i, j), ivec2(0), mx), 0); float k = exp(-abs(t.y - c.y - dot(g, vec2(float(i), float(j)))) / (0.02 * c.y + 0.05)); s += t.x * k; w += k; } outColor = vec4(s / max(w, 1e-4), c.y, 0.0, 1.0); }`;

// This frame's jittered, wide buffer -> the picture, through the lens curve; blended with history that is moved by camera (or machine) motion.
export const resolveFrag = UTIL + DEPTHFN + LENSFN + /* glsl */`
uniform sampler2D uCur; uniform sampler2D uAO; uniform vec4 uCurSize; uniform vec2 uJit; uniform float uEx; uniform float uAOk; uniform vec4 uOutSize; uniform float uSharpK;
#ifdef BOUNCED
uniform sampler2D uBounce;
#endif
#ifdef HISTORY
uniform sampler2D uHist; uniform sampler2D uMotion; uniform mat4 uReproj; uniform mat4 uReprojM; uniform float uKeep;
uniform int uSoftN; uniform vec4 uSoft[12]; uniform vec2 uSoftK[12];      // places where a model was just changed for a finer or plainer one: centre as the eye sees it, radius; how far the old picture may stay, and its share
#endif
vec3 tm(vec3 c){ return c / (1.0 + max(max(c.r, c.g), c.b) * uEx); }
vec3 itm(vec3 c){ return c / max(1.0 - max(max(c.r, c.g), c.b) * uEx, 1e-4); }
vec3 ycc(vec3 c){ return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 unycc(vec3 c){ float t = c.x - c.z; return vec3(t + c.y, c.x + c.z, t - c.y); }
#ifdef HISTORY
vec3 cubic(vec2 uv){
  vec2 s = uOutSize.xy, p = uv * s, c = floor(p - 0.5) + 0.5, f = p - c, f2 = f * f, f3 = f2 * f; vec2 w0 = -0.5 * f3 + f2 - 0.5 * f, w1 = 1.5 * f3 - 2.5 * f2 + 1.0, w3 = 0.5 * f3 - 0.5 * f2, w2 = 1.0 - w0 - w1 - w3, w12 = w1 + w2;
  vec2 t0 = (c - 1.0) / s, t3 = (c + 2.0) / s, t12 = (c + w2 / w12) / s; vec3 r = texture(uHist, vec2(t12.x, t0.y)).rgb * w12.x * w0.y + texture(uHist, vec2(t0.x, t12.y)).rgb * w0.x * w12.y + texture(uHist, t12).rgb * w12.x * w12.y + texture(uHist, vec2(t3.x, t12.y)).rgb * w3.x * w12.y + texture(uHist, vec2(t12.x, t3.y)).rgb * w12.x * w3.y;
  float w = w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y; return max(r / w, vec3(0.0));
}
#endif
void main(){
  vec2 b = toBuffer(vUv), px = b * uCurSize.xy + uJit; ivec2 i0 = ivec2(floor(px)), mx = ivec2(uCurSize.xy) - 1;
  vec3 sum = vec3(0.0), m1 = vec3(0.0), m2 = vec3(0.0); float w = 0.0, best = 0.0, near = 1e9, a = 0.0, dir = uDepthP.z > 0.5 && uDepthP.z < 1.5 ? -1.0 : 1.0; ivec2 ni = i0;
  vec2 fp = fwidth(b) * uCurSize.xy; float sharp = uSharpK;
#ifdef HISTORY
  sharp *= clamp(1.0 / max(max(fp.x, fp.y), 1e-3), 1.0, 1.7);                          // where the buffer is stretched (middle of the wide lens) let the history find the detail
#endif
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    ivec2 q = clamp(i0 + ivec2(i, j), ivec2(0), mx); vec4 s = texelFetch(uCur, q, 0); vec2 o = vec2(i0 + ivec2(i, j)) + 0.5 - px;
    vec3 c = tm(s.rgb); float k = exp(-dot(o, o) * sharp); sum += c * k; w += k; best = max(best, k); a += s.a * k; vec3 y = ycc(c); m1 += y; m2 += y * y;
    float z = texelFetch(uDepth, q, 0).r * dir; if (z < near) { near = z; ni = q; }
  }
  near = linZ(near * dir); vec3 cur = sum / w; a /= w; float mach = texelFetch(uCur, ni, 0).a > 1.0 ? 1.0 : 0.0, amb = a > 1.0 ? a - 2.0 : a;
  if (uAOk > 0.0) { float ao = mix(1.0, texture(uAO, b).r, uAOk * clamp(amb, 0.0, 1.0)); 
#ifdef BOUNCED
    vec3 lin = itm(cur); float k = clamp(amb, 0.0, 1.0); vec4 bo = texture(uBounce, b); cur = tm(lin * (1.0 - k) * mix(bo.a, 1.0, 0.08) + lin * k * (mix(1.0, texture(uAO, b).r, uAOk) + bo.rgb * 0.7));
#else
    cur = tm(itm(cur) * ao);
#endif
    m1 *= ao; m2 *= ao * ao; }
#ifdef HISTORY
  vec2 t = (b * 2.0 - 1.0) * uLensB; vec4 v = vec4(t * near, -near, 1.0), o = (mach > 0.5 ? uReprojM : uReproj) * v; vec4 mo = mach > 0.5 ? texelFetch(uMotion, ni, 0) : vec4(0.0); vec2 pv = toPicture(mo.z > 0.5 ? t + mo.xy : o.xy / max(-o.z, 1e-3));
  if (uKeep > 0.0 && o.z < 0.0 && pv.x > 0.0 && pv.y > 0.0 && pv.x < 1.0 && pv.y < 1.0) {
    m1 /= 9.0; vec3 sd = sqrt(max(m2 / 9.0 - m1 * m1, vec3(0.0))); float speed = length((pv - vUv) * uOutSize.xy); float g = mix(1.35, 0.9, nibSat(speed / 12.0));
    vec2 hold = vec2(0.0); if (mach < 0.5) for (int i = 0; i < uSoftN; i++) hold = max(hold, uSoftK[i] * (1.0 - smoothstep(0.92, 1.0, distance(v.xyz, uSoft[i].xyz) / uSoft[i].w)));
    vec3 h = ycc(tm(cubic(pv))), cy = ycc(cur), lo = min(m1 - sd * g, cy) - hold.x, hi = max(m1 + sd * g, cy) + hold.x;
    vec3 e = 0.5 * (hi - lo) + 1e-5, mid = 0.5 * (hi + lo), dv = h - mid, au = abs(dv / e); float mm = max(au.x, max(au.y, au.z)); if (mm > 1.0) h = mid + dv / mm;
    float k = mix(1.0 - uKeep, 0.16, nibSat(speed / 60.0)); k *= mix(0.45, 1.0, nibSat(best)) * mix(1.0, clamp(fp.x * fp.y * 1.4, 0.45, 1.0), nibSat(speed / 4.0));       // a small buffer needs more pictures to fill in the detail
    vec2 hp = 1.0 / uOutSize.xy; float h0 = texture(uHist, pv).a, h1 = texture(uHist, pv + hp).a, h2 = texture(uHist, pv - hp).a, h3 = texture(uHist, pv + vec2(hp.x, -hp.y)).a, h4 = texture(uHist, pv + vec2(-hp.x, hp.y)).a; float off = mach > 0.5 ? 1.0 - max(h0, max(max(h1, h2), max(h3, h4))) : min(h0, min(min(h1, h2), min(h3, h4))); k = max(k, smoothstep(0.3, 0.8, off) * 0.92);      // the machine has just left (or covered) this point: the past is of no use
    if (hold.y > 0.0 && off < 0.5) k = min(k, mix(k, 0.07, hold.y));
    cur = unycc(mix(h, cy, k));
  }
#endif
  outColor = vec4(min(itm(max(cur, vec3(0.0))), vec3(14000.0)), mach);
}`;

// depth of field (real circle of confusion) and shutter blur of the passing world; the machine rides with the camera and stays crisp
export const lensFrag = UTIL + DEPTHFN + LENSFN + /* glsl */`
uniform sampler2D uTex; uniform vec4 uOutSize; uniform vec4 uDof; uniform vec4 uFrameJit; // uDof: focus m, 0.5 * aperture diameter / half picture height on the lens plane, squeeze, max radius px
float zAt(vec2 uv){ return linZ(texture(uDepth, toBuffer(uv)).r); }
float coc(float z){ float r = uDof.y * (1.0 / uDof.x - 1.0 / z) * uOutSize.y * 0.5; return clamp(sign(r) * max(abs(r) - 0.6, 0.0), -uDof.w, uDof.w); }      // radius in pixels; behind the focus > 0
void main(){
  vec4 c0 = texture(uTex, vUv); vec3 sum = c0.rgb; float z0 = zAt(vUv), n = nibIGN(gl_FragCoord.xy + uFrameJit.xy);
#ifdef DOF
  { float r0 = coc(z0), R = abs(r0), nearest = max(-r0, 0.0), turn = n * 6.2832; bool front = r0 < -1.0;
    for (int i = 0; i < 24; i++) { vec2 k = nibVogel(i, 24, turn) * uDof.w / uOutSize.xy; nearest = max(nearest, -coc(zAt(vUv + k))); }                // something nearer and out of focus may spill over here
    if (nearest > 1.0) R = max(R, nearest);
    if (R > 0.35) {
      // two layers: what stands out of focus in front spreads its light over its whole circle, and lets as much of the scene behind show through as its circle leaves free
      float base = front ? 0.0 : 1.0 / max(1.0, r0 * r0), tot = base, fs = 0.0, cover = 0.0; vec3 fore = vec3(0.0); sum = c0.rgb * base;
      for (int i = 0; i < DOF; i++) { vec2 k = nibVogel(i, DOF, turn) * R; float l = length(k); k.x *= uDof.z; vec2 uv = vUv + k / uOutSize.xy; float z = zAt(uv), r = coc(z); vec3 q = min(texture(uTex, uv).rgb, vec3(3000.0));
        if (r < -1.0) { float m = min(-r, R), w = smoothstep(-0.6, 0.6, m - l) / (m * m); fore += q * w; fs += w; cover += w * R * R / float(DOF); }
        else { float reach = front ? R : z > z0 ? min(abs(r), abs(r0)) : abs(r), w = smoothstep(-0.6, 0.6, reach - l) / max(1.0, r * r); sum += q * w; tot += w; } }      // a blurred background never bleeds over what is sharp in front of it
      cover = clamp(cover, 0.0, 1.0); if (tot <= 0.0) cover = 1.0; if (fs <= 0.0) { if (front) { fore = c0.rgb; fs = 1.0; } else cover = 0.0; }
      sum = mix(sum / max(tot, 1e-6), fore / max(fs, 1e-6), cover);
    } }
#endif
  outColor = vec4(sum, c0.a);
}`;

// ---- the shutter. Movement of every point of the picture in pixels while the shutter is open: the machine from its own motion picture, all else from the camera.
// uBlur: share of the frame the shutter is open, longest streak in pixels
const VELFN = /* glsl */`
uniform sampler2D uMotion; uniform mat4 uReproj; uniform vec2 uBlur; uniform vec4 uOutSize;
vec2 vel(vec2 uv, out float z){
  vec2 b = toBuffer(uv), t = (b * 2.0 - 1.0) * uLensB; vec4 m = texture(uMotion, b); z = linZ(texture(uDepth, b).r); vec2 w;
  if (m.z > 0.5 && m.w < z * 1.03 + 0.08) w = t + m.xy; else { vec4 o = uReproj * vec4(t * z, -z, 1.0); w = o.xy / max(-o.z, 1e-3); }
  vec2 v = (uv - toPicture(w)) * uBlur.x * uOutSize.xy; float l = length(v); return l > uBlur.y ? v * (uBlur.y / l) : v;
}
// edge pixels hold a little of both sides: they go with whatever stands in front
vec2 velEdge(vec2 uv, out float z){ vec2 e = 1.25 / uOutSize.xy, at = uv, mv = uv; float n = linZ(texture(uDepth, toBuffer(uv)).r), own = texture(uMotion, toBuffer(uv)).z, mw = 1e9;
  for (int i = 0; i < 4; i++) { vec2 q = uv + e * vec2(i < 2 ? -1.0 : 1.0, (i & 1) == 0 ? -1.0 : 1.0), b = toBuffer(q); float d = linZ(texture(uDepth, b).r); if (d < n * 0.97) { n = d; at = q; } vec4 m = texture(uMotion, b); if (own < 0.5 && m.z > 0.5 && m.w < mw && m.w < d * 1.03 + 0.08) { mw = m.w; mv = q; } }
  return vel(mw < n * 1.03 + 0.08 ? mv : at, z); }`;
export const velFrag = DEPTHFN + LENSFN + VELFN + /* glsl */`void main(){ float z; vec2 v = velEdge(vUv, z); outColor = vec4(v, z, 1.0); }`;      // half size: the taps of the shutter read this instead of working it out each time
export const velTileFrag = /* glsl */`uniform sampler2D uVel; uniform vec2 uTexel; void main(){ vec2 m = vec2(0.0); float b = 0.0; for (int j = 0; j < 6; j++) for (int i = 0; i < 6; i++) { vec2 v = texture(uVel, vUv + (vec2(float(i), float(j)) - 2.5) / 6.0 * uTexel).xy; float d = dot(v, v); if (d > b) { b = d; m = v; } } outColor = vec4(m, 0.0, 1.0); }`;
export const velNearFrag = /* glsl */`uniform sampler2D uTex; void main(){ ivec2 p = ivec2(gl_FragCoord.xy), mx = textureSize(uTex, 0) - 1; vec2 m = vec2(0.0); float b = -1.0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 v = texelFetch(uTex, clamp(p + ivec2(i, j), ivec2(0), mx), 0).xy; float d = dot(v, v); if (d > b) { b = d; m = v; } } outColor = vec4(m, 0.0, 1.0); }`;
// gather along the strongest movement near by; each sample counts as far as it (if in front) or this point (if it is behind) really moved. What stands still to the camera stays sharp.
export const shutterFrag = UTIL + DEPTHFN + LENSFN + VELFN + /* glsl */`
uniform sampler2D uTex; uniform sampler2D uTile; uniform sampler2D uVel; uniform vec4 uFrameJit;
float cyl(float d, float v){ return 1.0 - smoothstep(0.95 * v, 1.05 * v + 1e-3, d); }
void main(){
  vec4 c0 = texture(uTex, vUv); vec2 px = 1.0 / uOutSize.xy; float n = nibIGN(gl_FragCoord.xy + uFrameJit.xy); vec2 T = texture(uTile, vUv + (vec2(n, fract(n * 7.13)) - 0.5) * 12.0 * px).xy; float L = length(T);
  if (L < 0.75) { outColor = c0; return; }
  float z0, v0 = length(velEdge(vUv, z0)) * 0.5; vec3 own = min(c0.rgb, vec3(3000.0)), s = vec3(0.0);
  for (int i = 0; i < BLUR; i++) {                                                  // every moment shows what passed here in front, or else what stands here
    float t = (float(i) + n) / float(BLUR) - 0.5; vec2 uv = clamp(vUv + T * t * px, px, 1.0 - px); float d = abs(t) * L; vec3 q = texture(uVel, uv).xyz; float front = clamp(1.0 - (q.z - z0) / (0.02 * min(q.z, z0) + 0.05), 0.0, 1.0);
    s += mix(own, min(texture(uTex, uv).rgb, vec3(3000.0)), mix(cyl(d, v0), cyl(d, length(q.xy) * 0.5), front));
  }
  outColor = vec4(s / float(BLUR), c0.a);
}`;
export const bloomDownFrag = /* glsl */`uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst; vec4 s(float x, float y){ vec4 c = texture(uTex, vUv + vec2(x, y) * uTexel); if (uFirst > 0.0) { float m = max(c.r, max(c.g, c.b)); c.rgb *= min(1.0, uFirst / max(m, 1e-4)); c.a = m; } return c; }
void main(){ vec4 a = s(-1.0, -1.0) + s(1.0, -1.0) + s(-1.0, 1.0) + s(1.0, 1.0), b = s(-2.0, -2.0) + s(2.0, -2.0) + s(-2.0, 2.0) + s(2.0, 2.0), c = s(0.0, -2.0) + s(-2.0, 0.0) + s(2.0, 0.0) + s(0.0, 2.0); outColor = a * 0.125 + b * 0.03125 + c * 0.0625 + s(0.0, 0.0) * 0.125; }`;
// only what is brighter than a sunlit white wall gives light away (uThr); uMix.w: 1 for the first, smallest level, which has not been through this yet
export const bloomUpFrag = /* glsl */`uniform sampler2D uTex; uniform sampler2D uPrev; uniform vec2 uTexel; uniform vec4 uMix; uniform float uThr; vec3 br(vec3 c){ float m = max(c.r, max(c.g, c.b)), k = max(0.0, 1.0 - uThr / max(m, 1e-6)); return c * k; }
void main(){ vec2 t = uTexel * uMix.yz; vec3 c = texture(uTex, vUv).rgb * 4.0;
  c += (texture(uTex, vUv + vec2(-t.x, 0.0)).rgb + texture(uTex, vUv + vec2(t.x, 0.0)).rgb + texture(uTex, vUv + vec2(0.0, -t.y)).rgb + texture(uTex, vUv + vec2(0.0, t.y)).rgb) * 2.0;
  c += texture(uTex, vUv - t).rgb + texture(uTex, vUv + t).rgb + texture(uTex, vUv + vec2(-t.x, t.y)).rgb + texture(uTex, vUv + vec2(t.x, -t.y)).rgb; c /= 16.0; if (uMix.w > 0.5) c = br(c); outColor = vec4(mix(br(texture(uPrev, vUv).rgb), c, uMix.x), 1.0); }`;
// how much of the sun's disc reaches the camera, 0..1
export const sunFrag = 'uniform vec3 uCamPos;\n#define cameraPosition uCamPos\n' + PARS + DEPTHFN + LENSFN + /* glsl */`uniform vec4 uSunV; uniform sampler2D uCur; uniform sampler2D uPrevE; uniform float uSunRate;
void main(){ float v = 0.0, sh = nibSunShadow(uCamPos, uKeyDir, 0.05, 0.004) * nibCloudShadow(uCamPos); vec2 p = uSunV.xy / max(-uSunV.z, 0.05); vec2 uv = p / uLensB * 0.5 + 0.5; float e = max(abs(uv.x - 0.5), abs(uv.y - 0.5)), in_ = uSunV.z < -0.05 ? 1.0 - smoothstep(0.485, 0.5, e) : 0.0;
  if (in_ > 0.0) { for (int i = 0; i < 32; i++) { vec2 q = clamp(uv + nibVogel(i, 32, 0.4) * 0.0058 / uLensB * 0.5, 0.0, 1.0); float z = linZ(texture(uDepth, q).r); if (z > 20000.0) v += smoothstep(0.0, 0.5, nibLum(texture(uCur, q).rgb) / max(nibLum(uKeyE) * 60.0, 1e-4)); } v = min(v / 24.0, 1.0); }
  float o = mix(sh, v, in_), was = texture(uPrevE, vec2(0.5)).r; outColor = vec4(uSunRate >= 1.0 ? o : mix(was, o, uSunRate), sh, v, 1.0); }`;

// light meter: centre-weighted log average, held back by the brightest part of the frame; r = adapted exposure
export const meterFrag = UTIL + /* glsl */`uniform sampler2D uTex; uniform sampler2D uPrevE; uniform vec4 uMeter; uniform vec2 uRate; uniform sampler2D uSunVis; uniform vec4 uSunV; uniform vec4 uGlare;    // uMeter: nominal exposure, EV bias;  uRate: up, down (0..1, 1 = at once)
void main(){ float s = 0.0, w = 0.0, hi = 0.0, hw = 0.0; for (int j = 0; j < 14; j++) for (int i = 0; i < 24; i++) { vec2 p = (vec2(float(i), float(j)) + 0.5) / vec2(24.0, 14.0); float l = nibLum(texture(uTex, p).rgb), x = l * uMeter.x; vec2 q = p - vec2(0.5, 0.55); float k = exp(-dot(q, q) * 3.0); s += log(max(min(l, 1.6 / uMeter.x), 1e-6)) * k; w += k; x = min(x, 3.0); hi += x * x * x * x; hw += 1.0; }      // a burnt out sky counts no more than a white wall, as in a small action camera
  float avg = exp(s / w), peak = pow(hi / hw, 0.25); float e = 0.30 / max(avg, 1e-6), rel = clamp(log2(e / uMeter.x) * 0.75, -0.25, uMeter.z);      // stops; stays near what a hand-held meter would say for this sun: opens up in a shaded lane by uMeter.z at most
  float t = uMeter.x * exp2(uMeter.y + rel + 0.55 * texture(uSunVis, vec2(0.5)).r * uSunV.w * step(0.001, uGlare.x)), o = texture(uPrevE, vec2(0.5)).r; float r = t > o ? uRate.x : uRate.y; if (!(o > 0.0)) r = 1.0; outColor = vec4(exp(mix(log(max(o, 1e-9)), log(t), r)), avg, peak, 1.0); }`;

export const finalFrag = UTIL + DEPTHFN + LENSFN + /* glsl */`
uniform sampler2D uTex; uniform sampler2D uBloom; uniform sampler2D uExpo; uniform vec4 uOutSize; uniform vec4 uFilm;   // bloom, grain, vignette, fringe
uniform vec4 uGrade; uniform vec3 uWB; uniform vec4 uManual; uniform float uSeed; uniform float uSharp; uniform vec3 uShadeTint; uniform float uShadeSat; uniform float uFade; uniform vec4 uShake; uniform float uHalo; uniform sampler2D uHaloTex; uniform vec3 uFarSoft;      // from, to (metres), how much
// uGrade: contrast, saturation, half-way point, white; uManual: exposure (0 = metered), flat, flip
uniform vec2 uFloor; uniform vec4 uSunV; uniform vec4 uGlare; uniform vec3 uSunCol; uniform sampler2D uSunVis;
float press(float x){ return x > uFloor.y ? uFloor.y + uFloor.y * log(x / uFloor.y) : x; }      // stops over the middle are pressed together, so a sunlit wall keeps its drawing when the shade is exposed
float curve(float x){ x = pow(press(max(x, 1e-7)), uGrade.x); return uGrade.w * x / (x + uGrade.z); }
vec3 film(vec3 v){
  const mat3 A = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
  const mat3 B = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
  // lit parts: inset primaries, so bright colours drift to white as film does. Shade: the curve works on brightness alone and lets colour fade; a curve on each channel would double the colour of everything dark
  v = max(v, vec3(0.0)); float y0 = max(nibLum(v), 1e-7), y = curve(y0); vec3 a = A * v; a = B * vec3(curve(a.r), curve(a.g), curve(a.b));
  vec3 c = mix(y * mix(vec3(1.0), v / y0, uShadeSat) * uShadeTint, a, smoothstep(0.015, 0.10, y)); return max(mix(vec3(nibLum(c)), c, uGrade.y), vec3(0.0));
}
float cct(float x){ return x <= 0.0078125 ? 10.5402377416545 * x + 0.0729055341958355 : (log2(x) + 9.72) / 17.52; }
vec3 srgb(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c)); }
float gr(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec2 o = vec2(uSeed * 61.7, uSeed * 37.1); return mix(mix(nibHash(i + o), nibHash(i + o + vec2(1.0, 0.0)), f.x), mix(nibHash(i + o + vec2(0.0, 1.0)), nibHash(i + o + 1.0), f.x), f.y) - 0.5; }
// light of the sun that goes astray between the glasses. e: exposure
vec3 glare(vec2 uv, float asp, float e){
  float see = texture(uSunVis, vec2(0.5)).r; if (see <= 0.002) return vec3(0.0); vec3 E = uSunCol * e * see, S = uSunV.xyz, d = normalize(vec3((toBuffer(uv) * 2.0 - 1.0) * uLensB, -1.0)); float th = degrees(acos(clamp(dot(d, S), -1.0, 1.0)));
  vec3 c = E * uGlare.x * (1.25 / (th * th + 38.0) + 0.0007);                        // the veil: falls with the square of the angle, as measured in real lenses
  if (uGlare.y + uGlare.z > 0.0 && S.z < -0.05) {
    vec2 su = toPicture(S.xy / -S.z), q = (uv - su) * vec2(asp, 1.0); float r = length(q), px = uOutSize.w, st = 0.0;
    for (int i = 0; i < 3; i++) { float a = 0.42 + float(i) * 1.0472; vec2 k = vec2(cos(a), sin(a)); float al = abs(dot(q, k)), pe = abs(q.x * k.y - q.y * k.x), w = px * 1.5 + 0.0025 + al * 0.06; st += exp(-pe * pe / (w * w)) * exp(-al * al / (0.0025 + 0.0010 * float(i))); }
    c += E * uGlare.y * (st * 0.45 + 0.60 * exp(-r / 0.010));
    vec2 ax = vec2(0.5) - su; float edge = 1.0 - smoothstep(0.42, 0.5, max(abs(su.x - 0.5), abs(su.y - 0.5)));
    for (int i = 0; i < 5; i++) { float f = float(i), k = i == 0 ? 0.55 : i == 1 ? 1.28 : i == 2 ? 1.62 : i == 3 ? 2.05 : 0.80, R = i == 0 ? 0.018 : i == 1 ? 0.034 : i == 2 ? 0.060 : i == 3 ? 0.095 : 0.011, g = length((uv - su - ax * k) * vec2(asp, 1.0)) / R;
      vec3 t = i == 0 ? vec3(1.0, 0.72, 0.40) : i == 1 ? vec3(0.45, 1.0, 0.65) : i == 2 ? vec3(0.95, 0.55, 0.75) : i == 3 ? vec3(0.45, 0.70, 1.0) : vec3(1.0, 0.95, 0.7);
      c += E * uGlare.z * edge * t * (0.0075 * (1.0 - smoothstep(0.82, 1.06, g)) * (0.55 + 0.45 * g * g)) * (0.018 / R + 0.35); }
  }
  return c;
}
void main(){
  vec2 uv = uManual.z > 0.5 ? vec2(vUv.x, 1.0 - vUv.y) : vUv, px = 1.0 / uOutSize.xy, q = uv * 2.0 - 1.0; float asp = uOutSize.x / uOutSize.y; vec2 qa = q * vec2(asp, 1.0) / length(vec2(asp, 1.0)); float r2 = dot(qa, qa);
  if (uShake.x + uShake.y != 0.0) { float a = sin(uShake.w + uv.y * uShake.z), b = sin(uShake.w * 1.27 + uv.y * uShake.z * 1.1 + 1.3); uv = (uv - 0.5) * (1.0 - 2.0 * max(abs(uShake.x), abs(uShake.y))) + 0.5 + uShake.xy * vec2(a, b); }      // read-out runs down the picture, so a shudder bends it
  vec3 c; float fr = uFilm.w * r2;
  if (fr > 0.0) { c.r = texture(uTex, uv + q * fr * 0.0008).r; c.g = texture(uTex, uv).g; c.b = texture(uTex, uv - q * fr * 0.0007).b; } else c = texture(uTex, uv).rgb;
  if (uManual.w > 0.0) { float k = smoothstep(0.45, 1.0, r2) * uManual.w; if (k > 0.0) { vec2 o = px * 1.5; vec3 b = texture(uTex, uv + o).rgb + texture(uTex, uv - o).rgb + texture(uTex, uv + vec2(o.x, -o.y)).rgb + texture(uTex, uv + vec2(-o.x, o.y)).rgb; c = mix(c, b * 0.25, 0.55 * k); } }      // no lens is as sharp in the corners
  float e = uManual.x > 0.0 ? uManual.x : texture(uExpo, vec2(0.5)).r, sharpen = uSharp;
  if (uFarSoft.z > 0.0) {      // far things melt a little, as air and glass make them; they are never sharpened into steps
    float k = smoothstep(uFarSoft.x, uFarSoft.y, linZ(texture(uDepth, toBuffer(uv)).r)); sharpen *= 1.0 - k; k *= uFarSoft.z;
    if (k > 0.01) { vec2 o = px * (0.6 + 0.5 * k); vec3 b = texture(uTex, uv + o).rgb + texture(uTex, uv - o).rgb + texture(uTex, uv + vec2(o.x, -o.y)).rgb + texture(uTex, uv + vec2(-o.x, o.y)).rgb; c = mix(c, b * 0.25, 0.8 * k); } }
  if (sharpen > 0.0) { vec3 n = texture(uTex, uv + vec2(0.0, px.y)).rgb * e, s = texture(uTex, uv - vec2(0.0, px.y)).rgb * e, w = texture(uTex, uv - vec2(px.x, 0.0)).rgb * e, x = texture(uTex, uv + vec2(px.x, 0.0)).rgb * e;
    float k = nibLum(c) * e, tc = k / (1.0 + k), ln = nibLum(n), ls = nibLum(s), lw = nibLum(w), lx = nibLum(x), lm = min(min(ln, ls), min(lw, lx)), lM = max(max(ln, ls), max(lw, lx)), av = (ln / (1.0 + ln) + ls / (1.0 + ls) + lw / (1.0 + lw) + lx / (1.0 + lx)) * 0.25;
    float sh = clamp(tc + clamp((tc - av) * sharpen, -0.08, 0.08), min(tc, lm / (1.0 + lm)), min(max(tc, lM / (1.0 + lM)), 0.9998));      // brightness only, so fine rows never turn green and magenta; never beyond its neighbours: no outlines
    c *= sh / (1.0 - sh) / max(k, 1e-6); }
  c = (c + texture(uBloom, uv).rgb * uFilm.x) * e; if (uGlare.x + uGlare.y + uGlare.z > 0.0) c += glare(uv, asp, e);
  if (uHalo > 0.0) c += max(texture(uHaloTex, uv).rgb * e - c - 0.6, vec3(0.0)) * vec3(0.060, 0.016, 0.004) * uHalo;      // light that went through the film, came back from its base and glowed red round the brightest edges
  if (uManual.y > 0.5) { c *= uWB * (1.0 - 0.10 * r2); float l = max(nibLum(c), 1e-7); c = mix(vec3(l) * uShadeTint, c, mix(uShadeSat * 0.7, 1.0, smoothstep(0.025, 0.21, l))) * (press(l) / l);      // the same two things for the recording: calm shade, held highlights
    outColor = vec4(cct(c.r), cct(c.g), cct(c.b), 1.0); return; }
  c *= uWB; c *= 1.0 - uFilm.z * r2 * (0.35 + 0.65 * r2);
  c = film(c) * (1.0 - uFloor.x) + uFloor.x; float l;
  c = srgb(clamp(c, 0.0, 1.0));
  if (uFilm.y > 0.0) {                                                              // silver grain: a new pattern each frame, sized to the picture, strongest in the darker middle, gone in the light
    vec2 p = gl_FragCoord.xy / max(uOutSize.y / 1000.0, 1.0); l = nibLum(c); float g = gr(p * 0.93) * 0.62 + gr(p.yx * 0.47 + 91.0) * 0.50, w = (0.30 + 0.70 * exp(-pow((l - 0.30) / 0.22, 2.0))) * (1.0 - smoothstep(0.42, 0.85, l) * 0.90);
    c += (vec3(g) + vec3(gr(p + 17.0), gr(p + 43.0), gr(p + 71.0)) * 0.22) * uFilm.y * 0.085 * w; }
  if (uManual.z < 0.5) c += (nibHash(gl_FragCoord.xy + 3.7 + uSeed) - 0.5) / 255.0;
  outColor = vec4(clamp(c * uFade, 0.0, 1.0), 1.0);
}`;
// the moments of one film frame. A bright sky behind a dark edge counts a little less, or the steps of the edge would stay (uK.x: weight by exposure; below 0: the end, divide by what was counted)
export const addFrag = /* glsl */`uniform sampler2D uTex; uniform sampler2D uSum; uniform vec2 uK; void main(){ vec4 a = texelFetch(uTex, ivec2(gl_FragCoord.xy), 0); if (uK.x < 0.0) { outColor = vec4(a.rgb / max(a.a, 1e-6), 0.0); return; }
  float w = max(1.0 / (1.0 + 0.25 * uK.x * max(max(a.r, a.g), a.b)), 0.2); a = vec4(a.rgb * w, w); outColor = uK.y > 0.0 ? a + texelFetch(uSum, ivec2(gl_FragCoord.xy), 0) : a; }`;
