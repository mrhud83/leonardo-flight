// People: skin, eyes, hair, cloth, leather. One material for a whole person; the kind of surface is a number at each point.
// The body moves by bones; what bones alone cannot do (cloth) comes from a few correction shapes per movement, read from a texture.
import * as THREE from 'three';

const MOVE = /* glsl */`
in vec4 aCol; in vec4 aKind; in vec4 aMore; in vec4 aNor; in vec4 aJoint; in vec4 aWeight; in vec2 aUv;
in vec4 iPos; in vec4 iAnim; in vec4 iLook; in vec4 iTint1; in vec4 iTint2; in vec4 iTint3;   // place + turn | row of the movement, size, mirror, fade | head yaw, pitch, wear, seed | colours of the clothes, and in their fourth numbers: second row, its share, way of the eyes
uniform highp sampler2D tMove; uniform highp sampler2D tShape; uniform vec4 uBox; uniform int uK, uVerts, uShapeW; uniform float uSm[28];
ivec2 at2(int i){ return ivec2(i % uShapeW, i / uShapeW); }
// a movement flows into another: two places in the table of movements (iAnim.x and iTint1.w, whole rows and the way between them), and the share of the second (iTint2.w)
vec4 row(int x, ivec2 a, ivec2 b, vec2 f, float w){ vec4 r = mix(texelFetch(tMove, ivec2(x, a.x), 0), texelFetch(tMove, ivec2(x, a.y), 0), f.x); return w > 0.0 ? mix(r, mix(texelFetch(tMove, ivec2(x, b.x), 0), texelFetch(tMove, ivec2(x, b.y), 0), f.y), w) : r; }
void person(out vec3 P, out vec3 N, out vec3 L){
  ivec2 fa = ivec2(int(iAnim.x), int(iAnim.x) + 1), fb = ivec2(int(iTint1.w), int(iTint1.w) + 1); vec2 f = vec2(fract(iAnim.x), fract(iTint1.w)); float bw = iTint2.w; P = uBox.x + position * uBox.y; N = aNor.xyz;
  for (int k = 0; k < uK; k++) { float c = row(k, fa, fb, f, bw).r; int o = (k * uVerts + gl_VertexID) * 2; P += texelFetch(tShape, at2(o), 0).xyz * (c * uSm[k]); N += texelFetch(tShape, at2(o + 1), 0).xyz * (c * uSm[k + MAXK]); }
  vec4 r0 = vec4(0.0), r1 = r0, r2 = r0; float hd = 0.0;
  for (int j = 0; j < 4; j++) { float w = aWeight[j]; if (w <= 0.0) continue; int b = int(aJoint[j] + 0.5), x = MAXK + b * 3; r0 += w * row(x, fa, fb, f, bw); r1 += w * row(x + 1, fa, fb, f, bw); r2 += w * row(x + 2, fa, fb, f, bw); if (b == HEAD) hd += w; else if (b == NECK) hd += w * 0.45; else if (b == NECK2) hd += w * 0.75; else if (b >= EARS) hd += w; else if (b == CHEST) hd += w * 0.10; }
  vec4 q = vec4(P, 1.0); P = vec3(dot(r0, q), dot(r1, q), dot(r2, q)); N = vec3(dot(r0.xyz, N), dot(r1.xyz, N), dot(r2.xyz, N));
  if (hd > 0.0 && (iLook.x != 0.0 || iLook.y != 0.0)) {                      // the head turned towards something: about the root of the neck
    int x = MAXK + NECK * 3; vec4 j = vec4(uNeck, 1.0); vec3 c = vec3(dot(row(x, fa, fb, f, bw), j), dot(row(x + 1, fa, fb, f, bw), j), dot(row(x + 2, fa, fb, f, bw), j));
    float a = iLook.x * hd, b = iLook.y * hd, ca = cos(a), sa = sin(a), cb = cos(b), sb = sin(b); vec3 d = P - c; d.yz = mat2(cb, -sb, sb, cb) * d.yz; N.yz = mat2(cb, -sb, sb, cb) * N.yz; d.xz = mat2(ca, -sa, sa, ca) * d.xz; N.xz = mat2(ca, -sa, sa, ca) * N.xz; P = c + d; }
  L = aKind.x * 255.0 > 9.5 ? uBox.x + position * uBox.y : P; P.x *= iAnim.z;          // the coat of an animal keeps to its skin, so it is drawn by the place at rest N.x *= iAnim.z; float ca = cos(iPos.w), sa = sin(iPos.w); mat2 R = mat2(ca, -sa, sa, ca); P.xz = R * P.xz; N.xz = R * N.xz; P = P * iAnim.y + iPos.xyz; N = normalize(N);
}`;
const HEAD = (d) => `uniform vec3 uNeck;\n#define MAXK 14\n#define HEAD ${d.head}\n#define NECK ${d.neck}\n#define CHEST ${d.chest}\n#define NECK2 ${d.neck2}\n#define EARS ${d.ears}\n`;
export const PEOPLE_VERT = (d) => /* glsl */`${HEAD(d)}${MOVE}
out vec3 vP; centroid out vec3 vN; centroid out vec3 vL; centroid out vec2 vT; centroid out vec4 vC; centroid out vec4 vM; flat out vec3 vTint; flat out ivec3 vKind; flat out vec4 vI;
void main(){ vec3 P, N, L; person(P, N, L); vP = P; vN = N; vL = L; vT = aUv * uBox.z; if (aKind.x * 255.0 > 2.5 && aKind.x * 255.0 < 3.5) { float e = iTint3.w; vT -= (vec2(floor(e) / 128.0, fract(e) * 2.0) - 1.0) * 0.94; } vC = vec4(aCol.rgb * aCol.rgb * uBox.w, aCol.a); vM = aMore; ivec3 k = ivec3(aKind.xyz * 255.0 + 0.5); vKind = k; vTint = k.z == 1 ? iTint1.rgb : k.z == 2 ? iTint2.rgb : k.z == 3 ? iTint3.rgb : vec3(1.0); vI = vec4(iLook.w, iLook.z, iAnim.w, iAnim.z); P += normalize(P - cameraPosition) * (aKind.w * 0.255); gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0); }`;          // an under layer keeps its place on the screen but gives way in depth
const HAIR = /* glsl */`
float h1(float n){ return fract(sin(n * 127.1 + 11.7) * 43758.5453); }
float n1(float x){ float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h1(i), h1(i + 1.0), f); }
// share of the strip covered by strands; tilt: which way the strand under the point faces
float strands(vec2 uv, float seed, out float tilt){ float card = floor(uv.x * 8.0 - 1e-4), x = fract(uv.x * 8.0), y = uv.y, s = card * 17.0 + 3.0; float wv = (n1(y * 3.0 + s) - 0.5) * 0.10, c = (x + wv) * 29.0 + s; float a = n1(c * 1.7) * 0.6 + n1(c * 4.3 + 7.0) * 0.4, w = fwidth(uv.x * 8.0) * 50.0; tilt = (n1(c * 2.1 + 31.0) - 0.5) * 2.0 / (1.0 + w);
  float len = 0.58 + 0.44 * h1(floor(c * 1.4) + 5.0), edge = smoothstep(0.0, 0.22, x) * (1.0 - smoothstep(0.78, 1.0, x)), body = smoothstep(0.30, 0.52, a + 0.42 * edge - 0.58 * y * y * y - 0.06); body = mix(body, 0.72 * edge, clamp(w * 0.5 - 0.5, 0.0, 0.7)); return clamp(body * (1.0 - smoothstep(len - 0.26, len, y)) * smoothstep(0.0, 0.12, y + 0.06 * a - 0.17 * h1(floor(c * 1.4) + 9.0)) * smoothstep(0.0, 0.10, edge + 0.02), 0.0, 1.0); }`;
export const PEOPLE_FRAG = /* glsl */`
#include <nib_pars>
// a triangle smaller than a pixel is shaded at a point outside itself: without centroid and the clamps below its values overshoot, and far figures come out black or glowing on a real graphics card
in vec3 vP; centroid in vec3 vN; centroid in vec3 vL; centroid in vec2 vT; centroid in vec4 vC; centroid in vec4 vM; flat in vec3 vTint; flat in ivec3 vKind; flat in vec4 vI; out vec4 outColor;
uniform sampler2D tHead, tHeadN, tHand, tHandN; uniform vec3 uBlood; uniform float uAge;
${HAIR}
float n3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 a = vec4(dot(i, vec3(1.0, 57.0, 113.0))) + vec4(0.0, 57.0, 113.0, 170.0); vec4 x = fract(sin(a * 0.1031 + 0.37) * 43758.5453), y = fract(sin((a + 1.0) * 0.1031 + 0.37) * 43758.5453); vec4 m = mix(x, y, f.x); return mix(mix(m.x, m.y, f.y), mix(m.z, m.w, f.y), f.z); }
float n2(vec2 p){ return nibVN(p); }
float fbm(vec2 p){ return n2(p) * 0.5 + n2(p * 2.07 + 3.1) * 0.27 + n2(p * 4.3 + 7.7) * 0.15 + n2(p * 8.9 + 1.3) * 0.08; }
mat3 frame(vec3 N, vec2 uv){ vec3 a = dFdx(vP), b = dFdy(vP); vec2 c = dFdx(uv), d = dFdy(uv); vec3 p = cross(b, N), q = cross(N, a), T = p * c.x + q * d.x, B = p * c.y + q * d.y; float m = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return mat3(T * m, B * m, N); }
vec3 bump(vec3 N, float h){ vec3 a = dFdx(vP), b = dFdy(vP), r1 = cross(b, N), r2 = cross(N, a); float d = dot(a, r1); vec3 g = sign(d) * (dFdx(h) * r1 + dFdy(h) * r2); return normalize(abs(d) * N - g + N * 1e-12); }
void main(){
  int mat = vKind.x, fab = vKind.y; if (vI.z < 1.0) { float k = NIB_NOISE; if (vI.z >= 0.0 ? k >= vI.z : k < -vI.z) discard; }
  vec4 col4 = clamp(vC, 0.0, 1.0), more = clamp(vM, 0.0, 1.0);
  float tilt = 0.0; if (mat == 8 || mat == 9) { float a = mat == 8 ? strands(vT, vI.x, tilt) : smoothstep(0.45, 0.8, n1(vT.x * 150.0) - vT.y * 0.45) * 0.5; if (a <= NIB_NOISE) discard; }
  vec3 N = dot(vN, vN) > 1e-8 ? normalize(vN) : vec3(0.0, 1.0, 0.0); vec3 Ng = cross(dFdx(vP), dFdy(vP)); Ng = dot(Ng, Ng) > 1e-20 ? normalize(Ng) : N; bool back = !gl_FrontFacing; if (vI.w < 0.0) back = !back; if (dot(Ng, cameraPosition - vP) < 0.0) Ng = -Ng; if (mat >= 10) { if (dot(N, Ng) < 0.0) N = -N; } else if (mat >= 4 && mat != 6 && mat < 8) { if (back) N = -N; vec3 V0 = normalize(cameraPosition - vP); float nv = dot(N, V0); if (nv < 0.04) N = normalize(N + V0 * (0.04 - nv)); } else if (mat >= 8 && dot(N, Ng) < 0.0) N = -N; 
  Surface s = nibSurface(vP, N, cameraPosition); s.Ng = normalize(mix(N, Ng, 0.25)); s.albedo = col4.rgb * vTint; s.ao = col4.a; float seed = vI.x, foot = length(fwidth(vP)) * 0.7;
  if (mat <= 2) {
    vec3 t; vec4 c; if (mat == 0) { c = texture(tHead, vec2(vT.x, 1.0 - vT.y)); t = texture(tHeadN, vec2(vT.x, 1.0 - vT.y)).xyz; } else if (mat == 1) { c = texture(tHand, vec2(vT.x, 1.0 - vT.y)); t = texture(tHandN, vec2(vT.x, 1.0 - vT.y)).xyz; } else { float a = n3(vL * 26.0), b = n3(vL * 90.0), e = n3(vL * 420.0); c = vec4(col4.rgb * (0.78 + 0.20 * a + 0.16 * b + 0.10 * e) * mix(vec3(1.0), vec3(1.05, 0.9, 0.86), a), 1.0); t = vec3(0.5, 0.5, 0.52); }
    { float ex = max(0.0, c.r - 1.66 * c.g); c.rgb += vec3(-0.62, 0.05, 0.05) * ex; }          // cheeks, nose and ears stay warm without glowing
    s.albedo = c.rgb; vec2 b = (t.xy - 0.5) * 2.0; if (mat < 2) { mat3 F = frame(N, mat == 0 ? vT * vec2(0.36, 0.42) : vT * vec2(0.4, 0.2)); s.N = normalize(F * vec3(b * 1.15, 1.0)); } s.rough = max(t.z, 0.3); { float nv = dot(s.N, s.V); if (!(nv > 0.12)) s.N = normalize(s.N * 0.5 + s.V * (0.6 - min(nv, 0.0))); }          // seen from the side a fingertip is one pixel: no highlight from a normal that looks away
    float ear = more.y; s.ao = mix(1.0, s.ao, 0.92); nibSkin(s, mat == 1 ? 34.0 : 22.0 + 50.0 * ear, ear * 0.7); s.scatter *= vec3(0.38, 0.62, 0.80); s.shadowSoft = 0.004;
    s.albedo *= mix(vec3(1.0), vec3(1.0, 0.86, 0.80), (1.0 - s.ao) * 0.5);
  } else if (mat == 3) {
    float r = length(vT), a = atan(vT.y, vT.x), fib = n2(vec2(a * 14.0, r * 9.0)) * 0.6 + n2(vec2(a * 34.0, r * 14.0 + 5.0)) * 0.4, iris = 1.0 - smoothstep(0.50, 0.545, r), pup = 1.0 - smoothstep(0.155, 0.185, r);
    vec3 scl = vec3(0.50, 0.44, 0.39) * (0.92 + 0.12 * n2(vT * 7.0)); float v = n2(vec2(a * 9.0 + n2(vT * 9.0) * 2.0, r * 2.2)); scl *= mix(vec3(1.0), vec3(1.0, 0.70, 0.62), smoothstep(0.55, 0.85, v) * smoothstep(0.6, 1.3, r) * 0.8 + smoothstep(0.9, 1.35, r) * 0.45);
    vec3 ir = col4.rgb * (0.38 + 1.2 * fib) * mix(1.35, 0.8, smoothstep(0.2, 0.42, r)) * (1.0 - 0.75 * smoothstep(0.42, 0.53, r)); s.albedo = mix(scl, ir, iris) * (1.0 - 0.985 * pup); s.ao = min(s.ao, 1.0) * mix(1.0, 0.45, smoothstep(0.20, 0.60, vT.y)); s.rough = 0.35; s.spec = 0.02; s.coat = 1.0; s.coatRough = 0.06; s.scatter = vec3(0.18, 0.08, 0.06) * (1.0 - iris); s.sunVis = mix(1.0, 0.35, smoothstep(0.30, 0.55, vT.y)); s.albedo *= mix(1.0, 0.6, smoothstep(0.30, 0.60, vT.y));
  } else if (mat == 10) {          // short coat of an animal: hairs of a millimetre that lie along the flow (vM), clumps, old stains; glossy where it lies flat
    vec3 F = more.xyz * 2.0 - 1.0; F = normalize(F + vec3(1e-4)); vec3 w = F * F, p = vL; float f1 = 1.0 - smoothstep(0.0006, 0.0024, foot), f2 = 1.0 - smoothstep(0.003, 0.012, foot);
    float h1_ = f1 > 0.0 ? w.x * n3(p * vec3(75.0, 820.0, 820.0)) + w.y * n3(p * vec3(820.0, 75.0, 820.0)) + w.z * n3(p * vec3(820.0, 820.0, 75.0)) : 0.5, h2 = f2 > 0.0 ? w.x * n3(p * vec3(26.0, 190.0, 190.0)) + w.y * n3(p * vec3(190.0, 26.0, 190.0)) + w.z * n3(p * vec3(190.0, 190.0, 26.0)) : 0.5, big = n3(p * 5.0 + seed), mid = n3(p * 17.0);
    float hh = mix(0.5, h1_, f1), cl = mix(0.5, h2, f2); s.albedo *= (0.62 + 0.38 * hh + 0.26 * cl) * (0.82 + 0.26 * big + 0.16 * mid); float wr = vI.y * smoothstep(0.35, 0.0, vL.y + 0.10 * (mid - 0.5)); s.albedo = mix(s.albedo, vec3(0.20, 0.155, 0.11), wr * 0.45);
    vec3 B = normalize(cross(N, F) + 1e-5); s.N = normalize(N + B * ((hh - 0.5) * 0.9 + (cl - 0.5) * 0.55) + F * (cl - 0.5) * 0.25); { float nv = dot(s.N, s.V); if (nv < 0.08) s.N = normalize(s.N + s.V * (0.08 - nv)); }
    s.rough = mix(0.44, 0.80, more.w) + 0.10 * (hh - 0.5); s.spec = mix(0.034, 0.020, more.w); s.sheen = s.albedo * (0.10 + 0.25 * more.w) + 0.006; s.sheenRough = 0.45; s.scatter = vec3(0.06); s.shadowSoft = 0.006;
  } else if (mat == 11) {          // hoof, horn, beak, bare skin of the nose: fine growth lines along the flow
    vec3 F = normalize(more.xyz * 2.0 - 1.0 + 1e-4), p = vL; float a = dot(p, F), ln = n2(vec2(a * 420.0, n3(p * 40.0) * 3.0)), sc = n3(p * 160.0), fd = 1.0 - smoothstep(0.001, 0.005, foot); s.albedo *= 0.72 + 0.30 * mix(0.5, ln, fd) + 0.26 * mix(0.5, sc, fd); s.N = bump(N, ((ln - 0.5) * 0.0005 + (sc - 0.5) * 0.0005) * fd); s.rough = mix(0.45, 0.75, more.w); s.spec = 0.035; s.scatter = vec3(0.10, 0.07, 0.05) * (1.0 - more.w);
  } else if (mat == 8 || mat == 9) {
    vec3 a = dFdx(vP), b = dFdy(vP); vec2 c = dFdx(vT), d = dFdy(vT); vec3 T = a * d.x - b * c.x; T = normalize(T * sign(c.y * d.x - c.x * d.y + 1e-12) + 1e-9); vec3 B = normalize(cross(N, T) + 1e-6); if (mat == 8) { s.N = normalize(N + B * tilt * 1.15); s.albedo *= (0.72 + 0.5 * n1(vT.x * 232.0)) * mix(0.50, 1.0, smoothstep(0.02, 0.42, vT.y)); s.albedo = mix(s.albedo, vec3(nibLum(s.albedo)), 0.22); }
    { float nv = dot(s.N, s.V); if (nv < 0.45) s.N = normalize(s.N + s.V * (0.45 - nv)); } s.rough = 0.54; s.spec = 0.022; s.trans = mat == 8 ? s.albedo * 0.16 : vec3(0.0); s.scatter = vec3(0.10); s.shadowSoft = 0.012; if (mat == 9) s.ao *= 0.6;
  } else {
    vec2 uv = vT; float thread = fab == 2 ? 1500.0 : fab == 3 ? 620.0 : fab == 5 ? 900.0 : 1000.0, fade = 1.0 - smoothstep(0.12, 0.38, foot * thread); vec2 o = seed * vec2(17.3, 41.7) + float(vKind.z) * 9.1; uv += o;
    float big = fbm(uv * 3.1), mid = fbm(uv * 17.0), fine = fbm(uv * 95.0), h = 0.0, wv = 0.5;
    if (fab != 4 && fade > 0.0) { vec2 q = uv * thread + (vec2(n2(uv * 60.0), n2(uv * 60.0 + 9.0)) - 0.5) * 3.0, i = floor(q), f = fract(q) - 0.5; float tw = fab == 2 || fab == 3 ? mod(i.x + i.y, 2.0) : step(mod(i.x + i.y, 4.0), 1.5), y1 = 1.0 - 3.2 * f.y * f.y, y2 = 1.0 - 3.2 * f.x * f.x; wv = mix(y1 * 0.8, y2, tw) * (0.75 + 0.5 * mix(nibHash(vec2(i.y, 3.0)), nibHash(vec2(i.x, 7.0)), tw)); wv = mix(0.5, clamp(wv, 0.0, 1.0), fade); }
    float slub = n2(uv * vec2(14.0, 610.0) + mid) * 0.5 + n2(uv * vec2(730.0, 14.0) + 31.0 + mid) * 0.5;
    float nap = fab == 0 ? 0.40 : fab == 1 ? 0.45 : fab == 5 ? 0.35 : fab == 3 ? 0.25 : 0.05; vec3 col = s.albedo; float lu = nibLum(col);
    // dye: never even; washed out and sun-bleached where the cloth stands out, worn at edges and elbows, dusty near the ground
    float worn = vI.y; col *= 0.80 + 0.34 * big + 0.12 * (mid - 0.5); col = mix(col, vec3(lu) * 1.05 + col * 0.35, clamp(0.10 + 0.30 * worn * smoothstep(0.4, 0.75, big) + 0.20 * worn * (1.0 - more.w) * mid, 0.0, 0.5)); col *= 1.0 + (slub - 0.5) * (fab == 2 || fab == 3 ? 0.20 : 0.10) * n2(uv * 7.0) * (1.0 - smoothstep(0.001, 0.006, foot)) + (wv - 0.5) * 0.35 * fade;
    float stain = smoothstep(0.62, 0.80, fbm(uv * 5.3 + 40.0)) * worn; col *= 1.0 - 0.28 * stain;
    float hy = vL.y, dust = clamp(max(more.x, (1.0 - smoothstep(0.0, 0.26, hy + 0.20 * (big - 0.5) + 0.06 * (mid - 0.5)))) * (0.35 + 0.65 * worn) * (0.4 + 0.9 * mid), 0.0, 0.75); col = mix(col, vec3(0.20, 0.155, 0.11), dust * 0.62);
    // seams and hems: a dent with puckers on both sides, a ridge at the fold
    float se = clamp(1.0 - more.z, 0.0, 1.0), hm = 1.0 - more.w; h += -se * se * 0.0011 + se * (n2(uv * vec2(130.0, 130.0)) - 0.5) * 0.0016 * (fab == 4 ? 0.3 : 1.0) + hm * (n2(uv * 90.0) - 0.5) * 0.0012; col *= 1.0 - 0.30 * se * se * se;
    float cr = fab == 2 ? 0.0032 : fab == 4 ? 0.0012 : fab == 1 ? 0.0022 : fab == 3 ? 0.0030 : 0.0027; float r1 = abs(fbm(uv * 13.0 + 5.0) - 0.47), r2 = abs(fbm(uv * vec2(31.0, 23.0) + 15.0) - 0.47); h += cr * (1.0 - smoothstep(0.0, 0.10, r1)) * 0.35 + cr * 0.6 * (mid - 0.5) + cr * 0.16 * (1.0 - smoothstep(0.0, 0.12, r2)); float fuzz = fbm(uv * 260.0 + 3.0); h += (fine - 0.5) * (fab == 4 ? 0.0004 : 0.0011) * (1.0 - smoothstep(0.0015, 0.006, foot)) + (fuzz - 0.5) * (fab == 4 ? 0.0 : 0.0005) * (1.0 - smoothstep(0.0006, 0.0022, foot)); if (fab != 4) col *= 1.0 + (fine - 0.5) * 0.24 * (1.0 - smoothstep(0.002, 0.008, foot)) + (fuzz - 0.5) * 0.30 * (1.0 - smoothstep(0.0008, 0.003, foot)); h += wv * 0.00022 * fade + slub * 0.00012 * (1.0 - smoothstep(0.0005, 0.002, foot));
    col += max(0.0, 0.034 - nibLum(col)) * (0.7 + 0.6 * mid);          // black of 1505 is galls and iron, or woad under walnut: a very dark brown or blue, never a hole
    s.albedo = col; s.N = bump(N, h);
    if (fab == 4) { s.rough = 0.55 + 0.25 * mid - 0.10 * big + 0.2 * dust; s.spec = 0.04; s.albedo *= 0.8 + 0.4 * fine; } else { s.rough = 0.93 - 0.05 * wv; nibCloth(s, nap, more.y); s.spec = 0.014; { float dk = 1.0 - smoothstep(0.035, 0.11, nibLum(col)); if (fab != 2 && fab != 3) s.sheen += (col * 0.8 + 0.045) * dk; } s.sheen *= 0.8 + 0.4 * fine; if (more.y > 0.0) s.trans = col * more.y * 0.8; }
    if (mat == 6) { s.metal = 1.0; s.rough = 0.35; }
    s.ao *= mix(1.0, 0.80, se * se); if (back) s.ao *= 0.6; s.ao *= min(1.0, 0.16 + 1.3 * s.ao);          // the hollows of the folds, so that they read in the shade too
  }
  outColor = litSurface(s, cameraPosition); { vec3 top = (uKeyE + nibIrradiance(vec3(0.0, 1.0, 0.0))) * 0.42; if (mat != 3) outColor.rgb = min(outColor.rgb, top); if (!(dot(outColor, outColor) < 1e30)) outColor = vec4(clamp(vTint, 0.0, 1.0) * top * 0.2, 1.0); outColor.a = clamp(outColor.a, 0.0, 1.0); }          // cloth and skin never shine brighter than white paper in the same light
}`;
const CAST_FRAG = /* glsl */`
#include <common>
in vec2 vT; flat in float vK; flat in float vF; ${HAIR}
void main(){ if (vF < 0.0) discard; if (vK > 7.5 && vK < 9.5) { float t; if (strands(vT, 0.0, t) < fract(sin(dot(floor(gl_FragCoord.xy), vec2(12.9898, 78.233))) * 43758.5453) * 0.9 + 0.05) discard; } }`;
const CAST_VERT = (d) => /* glsl */`${HEAD(d)}${MOVE}
out vec2 vT; flat out float vK; flat out float vF; void main(){ vec3 P, N, L; person(P, N, L); vT = aUv * uBox.z; vK = aKind.x * 255.0; vF = iAnim.w; gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0); }`;
export function personMaterial(engine, bones, uniforms, defines = {}) {
  const d = { head: bones.indexOf('head'), neck: bones.indexOf('neck'), chest: bones.indexOf('spine3'), neck2: bones.indexOf('neck2') < 0 ? 98 : bones.indexOf('neck2'), ears: bones.indexOf('earL') < 0 ? 99 : bones.indexOf('earL') }, m = engine.litShader({ name: 'people', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, vertexShader: PEOPLE_VERT(d), fragmentShader: PEOPLE_FRAG, uniforms, defines });
  m.userData.depthMaterial = new THREE.ShaderMaterial({ name: 'people-cast', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, vertexShader: CAST_VERT(d), fragmentShader: CAST_FRAG, uniforms, colorWrite: false }); return m;
}
