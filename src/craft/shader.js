// Nibbio craft: one vertex program moves every part of the machine from a small float texture that the CPU refreshes once per frame.
// Texture `uCraft`, 32 texels wide: rows 0-13 right cloth, 14-27 left cloth, 28-43 tail cloth, 44-47 bones (3 texels each, ten per row),
// 48/49 rope ends (xyz + sag / xyz + sway), 50/51 station values right/left (bend, slope, twist, slope), 52 misc.
import { STATION_X, AXIS_Y, AXIS_Z, AXIS_DY, AXIS_DZ, HINGE, TAIL, CLOTH_WING } from './rig.js';
export const ROW = { R: 0, L: 14, T: 28, bone: 44, ropeA: 48, ropeB: 49, stR: 50, stL: 51, misc: 52, count: 53, width: 32 };
const f = x => (+x).toFixed(6), arr = a => `float[9](${a.map(f).join(',')})`, J = HINGE.sweep.point, H = TAIL.hinge;

const COMMON = /* glsl */`
uniform highp sampler2D uCraft;
const float cSX[9] = ${arr(STATION_X)}; const float cAY[9] = ${arr(AXIS_Y)}; const float cAZ[9] = ${arr(AXIS_Z)}; const float cDY[9] = ${arr(AXIS_DY)}; const float cDZ[9] = ${arr(AXIS_DZ)};
vec4 cf(int x, int y){ return texelFetch(uCraft, ivec2(x, y), 0); }
vec3 crx(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x, p.y * c - p.z * s, p.y * s + p.z * c); }
vec3 crz(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z); }
vec3 csw(vec3 p, float a){ float c = cos(a), s = sin(a); return vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c); }          // sweep, + aft, right wing
vec4 cherm(float t){ float t2 = t * t, t3 = t2 * t; return vec4(2.0 * t3 - 3.0 * t2 + 1.0, t3 - 2.0 * t2 + t, -2.0 * t3 + 3.0 * t2, t3 - t2); }
// same maths as deformWing() in rig.js; p, n, t change together
void cWing(int side, inout vec3 p, inout vec3 n, inout vec3 t){
  float sg = side == 0 ? 1.0 : -1.0; vec4 m = cf(0, ${ROW.misc}); float flap = side == 0 ? m.x : m.z, sweep = side == 0 ? m.y : m.w; int row = ${ROW.stR} + side;
  p.x *= sg; n.x *= sg; t.x *= sg; float xs = max(p.x, 0.0); int i = 0; for (int k = 0; k < 7; k++) if (xs > cSX[k + 1]) i = k + 1;
  float h = cSX[i + 1] - cSX[i], u = clamp((xs - cSX[i]) / h, 0.0, 1.25); vec4 w = cherm(u), a = cf(i, row), b = cf(i + 1, row); w.yw *= h;
  float bend = w.x * a.x + w.y * a.y + w.z * b.x + w.w * b.y, tw = w.x * a.z + w.y * a.w + w.z * b.z + w.w * b.w;
  float ay = w.x * cAY[i] + w.y * cDY[i] + w.z * cAY[i + 1] + w.w * cDY[i + 1], az = w.x * cAZ[i] + w.y * cDZ[i] + w.z * cAZ[i + 1] + w.w * cDZ[i + 1];
  float u2 = u * u; vec4 d = vec4(6.0 * u2 - 6.0 * u, 3.0 * u2 - 4.0 * u + 1.0, 6.0 * u - 6.0 * u2, 3.0 * u2 - 2.0 * u); float slope = atan((d.x * a.x + d.z * b.x) / h + d.y * a.y + d.w * b.y);
  vec3 q = crx(vec3(0.0, p.y - ay, p.z - az), tw); p = vec3(p.x - bend * bend * 0.6 / max(xs, 0.5), ay + q.y + bend, az + q.z); n = crz(crx(n, tw), slope); t = crz(crx(t, tw), slope);
  float s = sweep * clamp((xs - 0.60) / 0.12, 0.0, 1.0); vec3 j = vec3(${f(J[0])}, 0.0, ${f(J[2])}); p = j + csw(p - j, s); n = csw(n, s); t = csw(t, s);
  vec3 o = vec3(0.0, ${f(HINGE.flap.point[1])}, 0.0); p = o + crz(p - o, flap); n = crz(n, flap); t = crz(t, flap); p.x *= sg; n.x *= sg; t.x *= sg;
}
vec4 ccr(float t){ float t2 = t * t, t3 = t2 * t; return 0.5 * vec4(-t3 + 2.0 * t2 - t, 3.0 * t3 - 5.0 * t2 + 2.0, -3.0 * t3 + 4.0 * t2 + t, t3 - t2); }
vec4 ccd(float t){ float t2 = t * t; return 0.5 * vec4(-3.0 * t2 + 4.0 * t - 1.0, 9.0 * t2 - 10.0 * t, -9.0 * t2 + 8.0 * t + 1.0, 3.0 * t2 - 2.0 * t); }
// smooth point of a cloth grid with its two slopes; runs on straight past the hem (bare rib ends)
void cSkin(int row0, int nu, int nv, vec2 g, out vec3 S, out vec3 Su, out vec3 Sv){
  float ex = max(g.y - float(nv - 1), 0.0), gy = min(g.y, float(nv - 1)); ivec2 i = ivec2(clamp(floor(vec2(g.x, gy)), vec2(0.0), vec2(float(nu - 2), float(nv - 2)))); vec2 t = vec2(g.x, gy) - vec2(i);
  vec4 wu = ccr(t.x), wv = ccr(t.y), du = ccd(t.x), dv = ccd(t.y); S = Su = Sv = vec3(0.0);
  for (int b = 0; b < 4; b++) { int r = i.y + b - 1; vec3 q = vec3(0.0), qu = vec3(0.0); int rc = clamp(r, 0, nv - 1);
    for (int a = 0; a < 4; a++) { if (wu[a] == 0.0 && du[a] == 0.0) continue; int c = i.x + a - 1, cc = clamp(c, 0, nu - 1); vec3 v = cf(cc, row0 + rc).xyz;
      if (c != cc) v = 2.0 * v - cf(cc == 0 ? 1 : nu - 2, row0 + rc).xyz; if (r != rc) v = 2.0 * v - cf(cc, row0 + (rc == 0 ? 1 : nv - 2)).xyz; q += v * wu[a]; qu += v * du[a]; }
    S += q * wv[b]; Su += qu * wv[b]; Sv += q * dv[b]; }
  S += Sv * ex;
}
void cTail(inout vec3 p, inout vec3 n, inout vec3 t){
  vec4 m = cf(1, ${ROW.misc}); vec3 h = vec3(${H.map(f).join(',')}), q = p - h; float w = clamp((p.z - 0.22) / 0.5, 0.0, 1.0), k = w * w * (3.0 - 2.0 * w), a = -m.x * k, b = m.y * k;
  q = crx(q, a); n = crx(n, a); t = crx(t, a); float c = cos(b), s = sin(b); mat3 r = mat3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c); p = h + r * q; n = r * n; t = r * t;
}
`;
// The air on small loose things. misc 3 = air past the machine in the body frame (m/s), time (s, 0-100); misc 4 = strength 0-1, gust 0-1, stall 0-1.
// In steady air things lie almost still, leaning back; they come alive only in a gust or a stall. All of it comes from the state, so a frame of film is the same every time; frequencies are multiples of 0.01 Hz, so nothing jumps when the time wraps.
const AIR = /* glsl */`
const float cRib[${CLOTH_WING.ribCols.length}] = float[${CLOTH_WING.ribCols.length}](${CLOTH_WING.ribCols.map(f).join(',')});
// quiver of the free edge: a small fast ripple between the ribs that runs outboard. x = height, y = slope per grid column
vec2 cQuiver(vec2 g, float side){
  float e = smoothstep(8.5, 13.0, g.y); if (e <= 0.0) return vec2(0.0); vec4 a = cf(3, ${ROW.misc}), b = cf(4, ${ROW.misc}); float w = 0.0;
  for (int i = 0; i < ${CLOTH_WING.ribCols.length - 1}; i++) if (g.x > cRib[i] && g.x < cRib[i + 1]) w = sin(3.14159265 * (g.x - cRib[i]) / (cRib[i + 1] - cRib[i]));
  float t = 6.2831853 * a.w, A = 0.0036 * e * e * w * (0.03 * b.x + 1.25 * b.y + 0.5 * b.z) * (0.65 + 0.35 * sin(g.x * 0.9 - t * 0.83 + side)), p1 = g.x * 4.7 - t * 7.31 + side * 2.0 + 0.5 * g.y, p2 = g.x * 8.3 - t * 11.87 + side * 5.0;
  return A * vec2(sin(p1) + 0.45 * sin(p2), 4.7 * cos(p1) + 3.7 * cos(p2));
}
// loose end: L = metres of free length up to this point, s = seed; a negative seed is a heavy thing (a peg) that only sways
vec3 cStream(float L, float s){
  vec4 a = cf(3, ${ROW.misc}), b = cf(4, ${ROW.misc}); vec3 g = cf(2, ${ROW.misc}).xyz, W = normalize(a.xyz + vec3(0.0, 0.0, 0.001)); float t = 6.2831853 * a.w, k = b.x, hv = s < 0.0 ? 0.28 : 1.0, S = abs(s) * 6.2831853, q = L * smoothstep(0.0, 0.045, L);
  vec3 lean = (W * 0.82 - g * 0.42) * k * k * hv; float tr = (0.006 * k + 0.22 * b.y + 0.08 * b.z) * hv, ph = L * 55.0;
  vec3 o = vec3(sin(t * 6.13 - ph + S) + 0.6 * sin(t * 9.71 - ph * 1.6 + S * 3.0), 0.8 * sin(t * 7.37 - ph + S * 2.0) + 0.5 * sin(t * 11.23 - ph * 1.5 + S), 0.3 * sin(t * 5.03 + S * 1.7)); if (s < 0.0) o = vec3(sin(t * 1.31 + S), 0.0, 0.7 * sin(t * 1.07 + S * 2.0)) * 1.6;
  return q * (lean + o * tr);
}
`;
export const SOLID_VERT_PARS = /* glsl */`
attribute vec4 aA; attribute vec4 aT; attribute vec4 aC; varying vec4 vCT; varying vec2 vCU; varying vec4 vCC; varying vec3 vCP;
${COMMON}${AIR}
vec3 cPos, cNor, cTan;
void cMove(vec3 p, vec3 n, vec3 t){
  int mode = int(aA.x + 0.5), id = int(aA.y + 0.5);
  if (mode == 0) { if (id > 0) { int x = (id % 10) * 3, y = ${ROW.bone} + id / 10; vec4 a = cf(x, y), b = cf(x + 1, y), c = cf(x + 2, y); mat3 m = transpose(mat3(a.xyz, b.xyz, c.xyz)); p = m * p + vec3(a.w, b.w, c.w); n = m * n; t = m * t; }
    #ifndef CRAFT_FIGURE
    if (aA.z > 0.0) p += cStream(aA.z, aA.w);
    #endif
  }
  else if (mode == 1) { cWing(id, p, n, t); if (aA.z > 0.0) p += cStream(aA.z, aA.w); }
  else if (mode == 2) {
    vec3 S, Su, Sv; cSkin(id == 0 ? ${ROW.R} : ${ROW.L}, 24, 14, aA.zw, S, Su, Sv); vec3 T = normalize(Sv), N = normalize(cross(Sv, Su)) * (id == 0 ? 1.0 : -1.0), X = cross(N, T);
    float hang = abs(aA.w - 12.98) < 0.002 ? max(p.z, 0.0) : 0.0; p = S + X * p.x + N * (p.y + cQuiver(aA.zw, float(id)).x) + T * p.z * (hang > 0.0 ? 1.0 - 0.85 * min(cf(4, ${ROW.misc}).x, 1.0) : 1.0); if (hang > 0.0)          // the thread turns into the wind, it does not grow
      p += cStream(hang, fract(aA.z * 7.31) + 0.01); n = X * n.x + N * n.y + T * n.z; t = X * t.x + N * t.y + T * t.z;
  } else if (mode == 3) cTail(p, n, t);
  else {
    vec4 A = cf(id, ${ROW.ropeA}), B = cf(id, ${ROW.ropeB}), g = cf(2, ${ROW.misc}); float s = aA.z, k = 4.0 * s * (1.0 - s); vec3 d = B.xyz - A.xyz, T = normalize(d);
    vec3 X = normalize(cross(T, abs(T.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))), Y = cross(T, X), o = g.xyz * A.w + X * B.w; T = normalize(d + o * 4.0 * (1.0 - 2.0 * s)); X = normalize(X - T * dot(X, T)); Y = cross(T, X);
    vec4 air = cf(3, ${ROW.misc}), str = cf(4, ${ROW.misc}); float hum = id < 14 ? 0.0011 * str.x * str.x * (0.06 + 1.5 * str.y) * sin(3.14159265 * s) * sin(6.2831853 * (air.w * (31.0 + 2.37 * float(id)) + float(id) * 0.37)) : 0.0;          // taut cords hum at their own pitch
    p = A.xyz + d * s + o * k + X * (p.x + hum) + Y * (p.y + hum * 0.6); n = X * n.x + Y * n.y + T * n.z; t = X * t.x + Y * t.y + T * t.z;
  }
  cPos = p; cNor = n; cTan = t;
}`;
export const SOLID_VERT_NORMAL = `cMove(position, normal, aT.xyz / 127.0); objectNormal = cNor; vCT = vec4(mat3(modelMatrix) * cTan, aT.w); vCU = uv; vCC = aC; vCP = vec3(aA.z, aA.w, aA.x * 8.0 - 1.0);`;
export const SOLID_VERT = `transformed = cPos;`;
export const SOLID_FRAG_PARS = /* glsl */`
precision highp sampler2DArray; uniform sampler2DArray uTexA, uTexN; uniform vec4 uCraftK; varying vec4 vCT; varying vec2 vCU; varying vec4 vCC; varying vec3 vCP;
#ifdef CRAFT_CINE
#define CRAFT_PILOT_ROUGH (M.b * 0.85 + 0.12)
#else
#define CRAFT_PILOT_ROUGH (M.b * 0.6 + 0.32)
#endif`;
// the sculpted pilot: three projections in the space of each part, blended by its own normal. vCU = (across, along the grain), vCP = (depth, normal across, sign of the depth normal), metres
export const PILOT_SURFACE = /* glsl */`
{ float L = floor(vCT.w + 0.5); bool wood = L < 2.0; vec3 G = normalize(vCT.xyz); float nt = dot(s.N, G), nx = vCP.y, sy = vCP.z < 0.0 ? -1.0 : 1.0, sx = nx < 0.0 ? -1.0 : 1.0;
  vec3 w = vec3(max(1.0 - nx * nx - nt * nt, 0.0), nx * nx, nt * nt * (wood ? 0.85 : 1.0)); w = w * w * (0.4 + 0.6 * w); w /= max(w.x + w.y + w.z, 1e-5); vec2 k = wood ? vec2(2.0, 1.0) : vec2(2.5);
  vec2 ua = vCU * k, ub = vec2(vCP.x, vCU.y + 0.31) * k + 0.23, uc = vec2(vCU.x, vCP.x) * k + 0.61; if (wood) { vec2 e = vec2(vCU.x - floor(vCU.x) + 0.35, vCP.x - floor(vCP.x) + 0.30); uc = vec2(length(e) * 2.6, atan(e.y, e.x) * 0.42) + 0.61; }
  vec4 A = texture(uTexA, vec3(ua, L)) * w.x + texture(uTexA, vec3(ub, L)) * w.y + texture(uTexA, vec3(uc, L)) * w.z, Ma = texture(uTexN, vec3(ua, L)), Mb = texture(uTexN, vec3(ub, L)), Mc = texture(uTexN, vec3(uc, L)), M = Ma * w.x + Mb * w.y + Mc * w.z;
  vec2 qa = (Ma.xy * 2.0 - 1.0) * w.x, qb = (Mb.xy * 2.0 - 1.0) * w.y; 
  #ifdef CRAFT_NEAR
  if (wood) { vec3 lo = texture(uTexA, vec3(ua, L), 2.5).rgb * w.x + texture(uTexA, vec3(ub, L), 2.5).rgb * w.y + texture(uTexA, vec3(uc, L), 2.5).rgb * w.z; A.rgb = clamp(A.rgb + (A.rgb - lo) * 1.1, A.rgb * 0.35, A.rgb * 1.6); }          // pores and fine lines of the grain, crisp
  { vec2 f = wood ? vec2(3.0, 4.0) : vec2(3.3); vec4 A2 = texture(uTexA, vec3(ua * f + 0.37, L)) * w.x + texture(uTexA, vec3(ub * f + 0.37, L)) * w.y + texture(uTexA, vec3(uc * f + 0.37, L)) * w.z, N2a = texture(uTexN, vec3(ua * f + 0.37, L)), N2b = texture(uTexN, vec3(ub * f + 0.37, L));
    float g = dot(A2.rgb, vec3(0.3, 0.5, 0.2)) / max(dot(textureLod(uTexA, vec3(ua * f, L), 7.0).rgb, vec3(0.3, 0.5, 0.2)), 1e-3); A.rgb *= mix(1.0, clamp(g, 0.35, 1.8), wood ? 0.70 : 0.62); float fd = wood ? 0.45 : 0.55; qa += (N2a.xy * 2.0 - 1.0) * w.x * fd; qb += (N2b.xy * 2.0 - 1.0) * w.y * fd; }
  #endif
  vec3 B = normalize(G - s.N * nt + 1e-5), T = cross(s.N, B); vec2 q = vec2(qa.x * sy - qb.x * sx, qa.y + qb.y) * uCraftK.x * (wood ? 1.0 : 0.75); q *= smoothstep(0.02, 0.35, dot(s.N, s.V));          // no streaks where the eye only grazes the surface
  if (wood) A.rgb *= vec3(1.16, 1.06, 0.97);          // the figure is paler and warmer than the weathered frame, so that he stands out from it also in the shade
  if (!wood) { float l = dot(A.rgb, vec3(0.3, 0.55, 0.15)); float rub = smoothstep(0.42, 0.85, vCC.r); A.rgb = mix(vec3(l), A.rgb, 0.40 + 0.12 * rub) * mix(vec3(1.95, 1.62, 1.22), vec3(2.90, 2.35, 1.74), rub); }          // dark brown hide, worn pale where it is rubbed
  s.albedo = A.rgb * vCC.rgb * 2.0; float cav = M.a; s.ao = vCC.a * mix(1.0, cav, 0.6); s.albedo *= mix(1.0, cav, 0.45) * mix(0.62, 1.0, vCC.a);
  s.rough = wood ? clamp(M.b * 0.55 + 0.44, 0.4, 1.0) : clamp(M.b * 0.42 + 0.30 - 0.25 * clamp(vCC.r - 0.42, 0.0, 0.5), 0.36, 0.90); s.spec = wood ? 0.036 : 0.042;
  s.N = normalize(s.N * sqrt(max(1.0 - dot(q, q), 0.05)) + T * q.x + B * q.y); }`;
export const SOLID_SURFACE = /* glsl */`
{ float L = floor(vCT.w + 0.5); vec4 A, M; vec2 j0 = vec2(0.0), j1 = vec2(0.0); float jw = 0.0; vec2 gx = dFdx(vCU), gy = dFdy(vCU);
  #ifdef CRAFT_CINE
  // every stretch of a pole takes its grain from another place in the picture; the joins wander with the grain
  if (L < 1.5) { float g = vCU.y * 3.1 + 0.55 * sin(vCU.x * 9.0 + vCU.y * 4.0), k = floor(g); jw = smoothstep(0.70, 1.0, fract(g)); j0 = fract(vec2(0.754877, 0.569840) * k + 0.13 * sin(k * 1.7)); j1 = fract(vec2(0.754877, 0.569840) * (k + 1.0) + 0.13 * sin((k + 1.0) * 1.7)); }
  A = textureGrad(uTexA, vec3(vCU + j0, L), gx, gy); M = textureGrad(uTexN, vec3(vCU + j0, L), gx, gy);
  if (jw > 0.0) { vec4 Aj = textureGrad(uTexA, vec3(vCU + j1, L), gx, gy), Mj = textureGrad(uTexN, vec3(vCU + j1, L), gx, gy); jw = smoothstep(0.0, 1.0, clamp(jw * 1.6 - 0.3 + (Mj.a - M.a) * 0.6, 0.0, 1.0)); A = mix(A, Aj, jw); M = mix(M, Mj, jw); }
  #else
  A = texture(uTexA, vec3(vCU, L)); M = texture(uTexN, vec3(vCU, L));
  #endif
  if (L == 0.0 && vCP.y > 0.95 && abs(vCP.x) < 1e-4) {          // end grain of a sawn board and turned wood: rings round the heart of the tree (vCP.y = 1 + distance from it), early wood pale and porous, late wood dark
    float r = vCP.y - 1.0, l = dot(A.rgb, vec3(0.3, 0.55, 0.15)) / 0.070, q = r * 350.0 + 1.1 * sin(r * 83.0) + 0.10 * (clamp(l, 0.0, 2.0) - 1.0), w = fwidth(r) * 350.0, k = fract(q), late = smoothstep(0.35, 0.90, k) * (1.0 - smoothstep(0.93, 1.0, k)); late = mix(late, 0.33, smoothstep(0.30, 0.90, w));
    A.rgb = mix(A.rgb, vec3(dot(A.rgb, vec3(0.3, 0.55, 0.15))) * vec3(1.2, 1.0, 0.75), 0.4) * mix(1.22, 0.52, late); M.a *= mix(1.0, 0.82, late); }
  if (L == 0.0) A.rgb *= vec3(1.12, 1.08, 1.25); else if (L == 4.0) A.rgb *= vec3(1.00, 1.01, 1.25);          // dry, grey: the low sun brings the yellow
  #ifdef CRAFT_HERO
  if (L == 3.0) { float l = dot(A.rgb, vec3(0.3, 0.55, 0.15)); A.rgb = l * vec3(1.22, 0.96, 0.70); } else          // oak-tanned cowhide gone brown, without the red
  #endif
  if (L == 3.0) { float l = dot(A.rgb, vec3(0.3, 0.55, 0.15)); A.rgb = mix(vec3(l), A.rgb, 0.55) * 0.92; }           // straps and iron have gone brown-grey
  vec3 B = normalize(vCT.xyz - s.N * dot(vCT.xyz, s.N)), T = cross(B, s.N); vec2 q = (M.xy * 2.0 - 1.0) * uCraftK.x * (L == 2.0 ? 0.90 : L == 1.0 ? 0.7 : L == 0.0 && vCP.y > 0.95 && abs(vCP.x) < 1e-4 ? 0.35 : 1.0);
  #ifdef CRAFT_NEAR
  // second look at the same photograph, finer and shifted: keeps grain, pores and scale crisp at half a metre
  if (L < 3.5) { vec2 uk = L < 1.5 ? vec2(3.0, 5.0) : vec2(3.7), u2 = vCU * uk + 0.37 + (jw > 0.5 ? j1 : j0) * 1.7; vec4 A2 = textureGrad(uTexA, vec3(u2, L), gx * uk, gy * uk), M2 = textureGrad(uTexN, vec3(u2, L), gx * uk, gy * uk); float g = dot(A2.rgb, vec3(0.3, 0.5, 0.2)) / max(dot(textureLod(uTexA, vec3(u2, L), 7.0).rgb, vec3(0.3, 0.5, 0.2)), 1e-3);
    A.rgb *= mix(1.0, clamp(g, 0.35, 1.8), L == 1.0 ? 0.22 : 0.42); q += (M2.xy * 2.0 - 1.0) * uCraftK.x * (L == 2.0 ? 0.25 : L == 1.0 ? 0.22 : 0.55); M.a *= mix(1.0, M2.a, 0.6); M.b = clamp(M.b + (M2.b - 0.6) * 0.35, 0.0, 1.0); }
  #endif
  vec3 vt = vCC.rgb; if (L == 2.0) { vt.b = min(vt.b, vt.g); float l = clamp(dot(A.rgb, vec3(0.3, 0.55, 0.15)) / 0.050, 0.25, 2.4); A.rgb = mix(A.rgb * 2.3, vec3(0.200, 0.100, 0.068) * mix(1.0, l, 0.85), 0.80); }          // hammered iron gone dull red-brown
  #ifdef CRAFT_HERO
  if (L == 2.0) { float l = clamp(dot(A.rgb, vec3(0.3, 0.55, 0.15)) * 4.5, 0.35, 1.9); A.rgb = vec3(0.082, 0.068, 0.058) * l; A.rgb += vec3(0.050, 0.022, 0.008) * smoothstep(0.55, 0.9, A.a) * l; vt = vec3(dot(vt, vec3(0.4, 0.4, 0.2))); }          // forge-black iron, rust only in its pits
  #endif
  s.albedo = A.rgb * vt * 2.0;
  if (L == 0.0) { float l = dot(s.albedo, vec3(0.2126, 0.7152, 0.0722)), am = 1.0 - smoothstep(0.50, 0.72, vt.b / max(vt.r, 1e-3)); s.albedo = mix(s.albedo, l * mix(vec3(1.335, 0.935, 0.640), vec3(1.480, 0.905, 0.500), am), 0.86) * 1.42 * mix(1.55, 1.12, smoothstep(0.07, 0.30, l * 1.42)); }      // old ash and poplar: warm grey brown, never olive; amber only where hands, ropes and leather have polished it (told by the blue missing from the vertex tint)
  float cav = M.a; s.rough = clamp(L == 1.0 ? CRAFT_PILOT_ROUGH : M.b, 0.2, 1.0); s.ao = vCC.a * mix(1.0, cav, 0.6); s.albedo *= mix(1.0, cav, 0.35) * mix(0.72, 1.0, vCC.a);
  #ifdef CRAFT_LOBES
  if (L == 4.0) { float a = 3.14159265 * 3.0 * vCU.x, c = cos(a), k = abs(c); float fw = 1.0 - smoothstep(0.15, 0.6, fwidth(vCU.x)); q.x += sin(a) * sign(c) * 0.75 * (0.35 + 0.65 * sqrt(k)) * fw; float d = mix(0.78, 0.46 + 0.54 * sqrt(k), fw); s.albedo *= mix(1.0, d, 0.75); s.ao *= d; q *= min(1.0, 0.92 / max(length(q), 1e-4)); }
  #endif
  s.N = normalize(s.N * sqrt(max(1.0 - dot(q, q), 0.05)) + T * q.x + B * q.y);
  if (L == 2.0) { float bare = smoothstep(0.45, 1.05, smoothstep(0.62, 1.0, vCC.b) * 0.80 + (A.a - 0.5) * 0.55); s.albedo = mix(s.albedo, vec3(0.172, 0.128, 0.104) * (0.7 + 0.6 * A.a), bare * 0.55); s.metal = bare * 0.20; s.rough = mix(max(s.rough, 0.62), 0.50, bare); s.spec = 0.038; } else if (L == 1.0) s.spec = 0.040; else if (L > 3.5) s.spec = 0.025; else if (L == 3.0) { s.rough = max(s.rough, 0.50); s.spec = 0.035; }
  float dust = smoothstep(0.35, 0.95, s.N.y) * (0.5 + 0.5 * cav) * smoothstep(0.2, 0.7, vCC.a) * (L == 4.0 || L == 1.0 ? 0.06 : 0.13); s.albedo = mix(s.albedo, vec3(0.30, 0.262, 0.205), dust); s.rough = mix(s.rough, 0.95, dust * 2.0);
  // a sunlit sail glows onto its own poles, ribs and stitches: sun x what the linen lets through x the share of the view the sheet fills (it lies over the poles)
  float mode = floor((vCP.z + 1.0) / 8.0 + 0.5); if (mode > 0.5 && mode < 3.5) s.emissive += s.albedo * uKeyE * nibSunLow(s.P.y) * nibCloudShadow(s.P) * vec3(0.40, 0.33, 0.21) * ((0.22 + 0.78 * max(uKeyDir.y, 0.0)) * (0.20 + 0.36 * clamp(0.5 + 0.5 * s.N.y, 0.0, 1.0)) * vCC.a / NIB_PI); }`;          // dust lies on what looks up

// ---- cloth: position = (grid column, grid row, 0); uv = atlas; aW = weave coordinates (tiles)
export const CLOTH_VERT_PARS = /* glsl */`
attribute vec4 aW; varying vec4 vCW; varying vec2 vCU; uniform highp sampler2DArray uCloH;
${COMMON}${AIR}
vec3 cPos, cNor;
void cSheet(){
  vec3 S, Su, Sv; int id = int(aW.z + 0.5); vec2 g = position.xy; cSkin(id == 0 ? ${ROW.R} : id == 1 ? ${ROW.L} : ${ROW.T}, id == 2 ? 9 : 24, id == 2 ? 16 : 14, g, S, Su, Sv);
  vec3 N = normalize(cross(Sv, Su)) * (id == 1 ? -1.0 : 1.0); float laced = 1.0; if (id < 2) { float k = 9.0; for (int i = 0; i < ${CLOTH_WING.ribCols.length}; i++) k = min(k, abs(g.x - cRib[i])); laced = mix(0.15, 1.0, smoothstep(0.14, 0.60, k)); }          // drawn tight where it is sewn to a rib
  vec2 qv = id < 2 ? cQuiver(g, float(id)) : vec2(0.0); cPos = S + N * (aW.w + position.z + qv.x + (textureLod(uCloH, vec3(uv, float(id)), 0.0).a - 0.5) * 0.016 * laced); cNor = normalize(N - Su * qv.y / max(dot(Su, Su), 1e-8));
}`;
export const CLOTH_VERT_NORMAL = `cSheet(); objectNormal = cNor; vCW = aW; vCU = uv;`;
export const CLOTH_VERT = `transformed = cPos;`;
export const CLOTH_FRAG_PARS = /* glsl */`
precision highp sampler2DArray; uniform sampler2DArray uTexA, uTexN, uCloA, uCloN; uniform vec4 uCraftK; varying vec4 vCW; varying vec2 vCU;
#ifdef CRAFT_CINE
// the weave photograph without a repeat: three patches on a hexagonal net, each from another place in the picture
vec2 cHash(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
void cWeave(vec2 uv, out vec4 W, out vec4 Q){
  vec2 st = uv * 1.35, sk = vec2(st.x - 0.57735027 * st.y, 1.15470054 * st.y), id = floor(sk), f = fract(sk), dx = dFdx(uv), dy = dFdy(uv); float z = 1.0 - f.x - f.y; vec2 a, b, c; vec3 w;
  if (z > 0.0) { w = vec3(z, f.y, f.x); a = id; b = id + vec2(0.0, 1.0); c = id + vec2(1.0, 0.0); } else { w = vec3(-z, 1.0 - f.y, 1.0 - f.x); a = id + 1.0; b = id + vec2(1.0, 0.0); c = id + vec2(0.0, 1.0); }
  vec2 u1 = uv + cHash(a), u2 = uv + cHash(b), u3 = uv + cHash(c); vec4 A = textureGrad(uTexA, vec3(u1, 5.0), dx, dy), B = textureGrad(uTexA, vec3(u2, 5.0), dx, dy), C = textureGrad(uTexA, vec3(u3, 5.0), dx, dy);
  w = w * w * w * w * (0.15 + vec3(A.g, B.g, C.g)); w *= w; w /= max(w.x + w.y + w.z, 1e-6); W = A * w.x + B * w.y + C * w.z;
  Q = textureGrad(uTexN, vec3(u1, 5.0), dx, dy) * w.x + textureGrad(uTexN, vec3(u2, 5.0), dx, dy) * w.y + textureGrad(uTexN, vec3(u3, 5.0), dx, dy) * w.z;
}
#endif
#ifdef CRAFT_HERO
float cHh(vec2 p){ p = mod(p, 1021.0); vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cVn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(cHh(i), cHh(i + vec2(1.0, 0.0)), f.x), mix(cHh(i + vec2(0.0, 1.0)), cHh(i + 1.0), f.x), f.y); }
#endif
vec3 cBump(vec3 P, vec3 N, vec2 uv, vec2 q){                          // tangent frame from the picture itself: the sheet has no fixed grain
  vec3 a = dFdx(P), b = dFdy(P); vec2 c = dFdx(uv), d = dFdy(uv); vec3 e = cross(b, N), f = cross(N, a), T = e * c.x + f * d.x, B = e * c.y + f * d.y; float m = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return (T * q.x + B * q.y) * m;
}`;
export const CLOTH_SURFACE = /* glsl */`
{ float id = floor(vCW.z + 0.5); vec4 A = texture(uCloA, vec3(vCU, id)), M = texture(uCloN, vec3(vCU, id)), W, Q;
  #ifdef CRAFT_HERO
  vec2 wv = vCW.xy * 1.6;          // finer yarn: about 9 threads to the centimetre
  #else
  vec2 wv = vCW.xy;
  #endif
  #ifdef CRAFT_CINE
  cWeave(wv, W, Q);
  #else
  W = texture(uTexA, vec3(wv, 5.0)); Q = texture(uTexN, vec3(wv, 5.0));
  #endif
  float fine = 1.0 - smoothstep(0.55, 2.4, max(length(dFdx(wv)), length(dFdy(wv))) * 130.0); W.rgb = mix(vec3(0.440, 0.352, 0.212), W.rgb, 0.30 + 0.70 * fine);          // threads thinner than a pixel melt into one tone: no stripes when the sheet is seen edge-on
  float face = gl_FrontFacing ? 1.0 : -1.0, thick = A.a * 4.0; vec3 tint = A.rgb * 2.0; tint = mix(vec3(dot(tint, vec3(0.35, 0.5, 0.15))), tint, 0.80); tint = pow(max(tint, vec3(0.01)) / 1.1, vec3(1.45)) * 1.1; vec3 up = s.N * face;                  // up = the upper face of the sheet
  vec3 b_ = cBump(vNibW, up, vCU, (M.xy * 2.0 - 1.0) * uCraftK.y) + cBump(vNibW, up, wv, (Q.xy * 2.0 - 1.0) * uCraftK.z * (0.12 + 0.88 * fine)); vec3 nn = normalize(up + b_); s.N = nn * face; s.Ng = up * face;
  float under = 0.5 - 0.5 * face; tint *= mix(vec3(1.0), vec3(0.93, 0.90, 0.84), under);
  s.albedo = W.rgb * tint * 1.02; s.albedo = mix(vec3(dot(s.albedo, vec3(0.2126, 0.7152, 0.0722))), s.albedo, 0.84) * vec3(0.690, 0.618, 0.565);          // old flax gone yellow-brown
  s.rough = 0.92; s.spec = 0.022; s.ao = M.z * mix(1.0, Q.a, 0.5); s.shadowSoft = 0.030; s.scatter = vec3(0.10, 0.070, 0.038);          // light spreads in the threads: no cut-out shadows
  float yarn = 1.0;
  #ifdef CRAFT_HERO
  { // spun by hand: single threads thick and thin for a hand's length, bands where a new spool was begun; hollows between threads; loose fibres that catch the light at the rim
    float px = max(length(dFdx(wv)), length(dFdy(wv))), k = 1.0 - smoothstep(0.25, 1.1, px * 100.0); vec2 c = wv + 50.0 + 0.004 * (vec2(cVn(wv * 9.0 + 90.0), cVn(wv.yx * 9.0 + 97.0)) - 0.5);
    float a = cVn(vec2(c.x * 100.0, c.y * 4.0)), b = cVn(vec2(c.y * 100.0 + 31.0, c.x * 4.0)), d = cVn(vec2(c.y * 17.0, c.x * 0.7)) + cVn(vec2(c.x * 13.0 + 9.0, c.y * 0.6)) - 1.0;
    float slub = smoothstep(0.72, 1.0, a) + smoothstep(0.72, 1.0, b); yarn = 1.0 + k * (0.20 * (a + b - 1.0) + 0.16 * slub) + 0.085 * d; yarn *= mix(1.0, mix(0.66, 1.07, smoothstep(0.12, 0.62, W.a)), fine);
    s.albedo *= vec3(1.120, 1.285, 1.600) * yarn; s.shadowSoft = 0.060; float rim = pow(1.0 - clamp(abs(dot(normalize(up + b_ * 0.35), s.V)), 0.0, 1.0), 3.0); s.albedo = mix(s.albedo, s.albedo * 1.35 + vec3(0.045, 0.042, 0.037), rim * 0.65); }
  #endif
  s.emissive += s.albedo * vec3(1.0, 0.80, 0.56) * uKeyE * nibSunLow(s.P.y) * nibCloudShadow(s.P) * (0.15 * s.ao / NIB_PI);          // what the sunlit rest of the sheet sends on: the shaded side stays warm
  float open = mix(0.75, 1.35, 1.0 - W.a);
  #ifdef CRAFT_HERO
  open = mix(1.0, mix(0.42, 2.1, smoothstep(0.75, 0.10, W.a)), 0.25 + 0.75 * fine) / max(yarn * yarn, 0.3);          // against the sun every gap between two threads is a point of light
  #endif
  vec3 flax = vec3(0.475, 0.398, 0.270);
  #ifdef CRAFT_HERO
  flax = vec3(0.490, 0.440, 0.352);          // washed linen: the light that comes through is pale, not orange
  #endif
  s.trans = flax * mix(vec3(1.0), W.rgb / vec3(0.440, 0.352, 0.212), 0.6) * tint * mix(vec3(1.0), tint, 0.35) * open / pow(max(thick, 1.0), 0.95) * uCraftK.w; }`;
