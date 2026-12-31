// src/render/bounce.js — sunlight thrown back by walls, roofs and paving, gathered into three grids of cells that lie still in the world.
// How: one depth picture from the sun finds every sunlit patch near the view, one from straight above tells what stands between a patch and a cell.
// Each cell adds up the patches it can see and keeps the colour and the main direction. Nothing is random from frame to frame and the grids move by whole cells, so nothing flickers.
// Materials read it with nibBounce() in common.glsl.js (needs the define NIB_GI).
import * as THREE from 'three';
import { UTIL } from './common.glsl.js';
import { makePass, runPass, u } from './pass.js';

const CELL = [0.6, 2.4, 7], NX = 96, NY = 32;                               // metres; grids of 96 x 32 x 96
const gather = UTIL + /* glsl */`
uniform highp sampler2D uD; uniform float uRev; uniform float uZ; uniform vec4 uO[3]; uniform vec3 uSunO[3]; uniform vec4 uSunP[3]; uniform vec4 uTopP[3]; uniform vec3 uE; uniform vec3 uF; uniform vec3 uL; uniform vec3 uKeyE; uniform float uTopY; uniform float uTopFar;
uniform sampler2D uCloudShadow; uniform vec4 uCloudShadowP; uniform vec4 uBasin;
float dep(int l, float row, vec2 uv){ uv = clamp(uv, 0.001, 0.999); float d = textureLod(uD, vec2((uv.x + float(l)) / 3.0, (uv.y + row) * 0.5), 0.0).r; return uRev > 0.5 ? 1.0 - d : d; }
float topAt(int l, vec2 xz){ vec2 q = (xz - uTopP[l].xy) * uTopP[l].z; if (max(abs(q.x), abs(q.y)) > 0.499) return -1e4; return uTopY - dep(l, 1.0, vec2(q.x, -q.y) + 0.5) * uTopFar; }
vec3 patchAt(int l, vec2 uv){ return uSunO[l] + uE * ((uv.x * 2.0 - 1.0) * uSunP[l].x) + uF * ((uv.y * 2.0 - 1.0) * uSunP[l].x) - uL * (dep(l, 0.0, uv) * uSunP[l].y); }
void main(){
  ivec2 g = ivec2(gl_FragCoord.xy); int l = g.y / ${NY}; float cell = uO[l].w; vec3 P = uO[l].xyz + (vec3(float(g.x % ${NX}), float(g.y % ${NY}), uZ) + 0.5) * cell; vec3 c0 = vec3(0.0), c1 = vec3(0.0);
  // a cell inside a house knows nothing: covered from above, and so are all places round it (under eaves one side is open)
  float w0 = max(1.25, cell * 0.55), lowest = topAt(l, P.xz); for (int k = 0; k < 8; k++) { float a = float(k) * 0.7853982; lowest = min(lowest, topAt(l, P.xz + vec2(cos(a), sin(a)) * w0)); } if (lowest > P.y + 0.3) { outColor = vec4(0.0); return; }
  vec3 id = floor(P / cell + 0.5); float ph = nibHash(id.xz + id.y * 17.31), u0 = nibHash(id.zy + id.x * 9.17 + 3.0), R = uSunP[l].x, tx = uSunP[l].z, r0 = max(cell * 0.4, 0.3), r1 = R * 0.8, lr = log(r1 / r0);
  vec3 rel = P - uSunO[l]; vec2 at = vec2(dot(rel, uE), dot(rel, uF)) / R * 0.5 + 0.5;
  for (int i = 0; i < RAYS; i++) {
    float r = r0 * exp(lr * (float(i) + u0) / float(RAYS)), a = (float(i) * 0.381966 + ph) * 6.2831853; vec2 uv = at + vec2(cos(a), sin(a)) * r / R * 0.5; if (uv.x < 0.005 || uv.y < 0.005 || uv.x > 0.995 || uv.y > 0.995) continue;
    if (dep(l, 0.0, uv) > 0.9995) continue; vec3 Q = patchAt(l, uv), v = Q - P; float d2 = dot(v, v); if (d2 > r1 * r1 * 4.0) continue;
    vec3 xa = patchAt(l, uv + vec2(tx, 0.0)) - Q, xb = Q - patchAt(l, uv - vec2(tx, 0.0)), ya = patchAt(l, uv + vec2(0.0, tx)) - Q, yb = Q - patchAt(l, uv - vec2(0.0, tx));
    vec3 n = normalize(cross(dot(xa, xa) < dot(xb, xb) ? xa : xb, dot(ya, ya) < dot(yb, yb) ? ya : yb) + vec3(1e-9)); if (dot(n, uL) < 0.0) n = -n;
    float d = sqrt(d2 + 1e-4); vec3 w = v / d; float cv = -dot(n, w); if (cv <= 0.02) continue;
    float hit = 0.0, near2 = max(1.2, cell * 0.5); near2 *= near2;                                                        // what stands between. Within a step of either end it is an eave, and light passes under it
    for (int k = 0; k < 8; k++) { vec3 X = mix(P, Q, (float(k) + 0.5) / 8.0); vec2 a0 = X.xz - P.xz, a1 = X.xz - Q.xz; if (dot(a0, a0) > near2 && dot(a1, a1) > near2) hit += step(X.y + 0.35, topAt(l, X.xz)); } float vis = max(0.0, 1.0 - hit * 0.55); if (vis <= 0.0) continue;
    float area = 6.2831853 * r * r * lr / float(RAYS);                                                                  // square to the sun
    vec3 alb = abs(n.y) < 0.55 ? vec3(0.50, 0.405, 0.29) : n.y > 0.985 ? vec3(0.34, 0.30, 0.245) : vec3(0.33, 0.185, 0.115);      // plaster, paving, tiles: means for the town
    vec2 cs = (Q.xz - uL.xz * (Q.y / max(uL.y, 0.03)) - uCloudShadowP.xy) * uCloudShadowP.z + 0.5; float cl = mix(1.0, textureLod(uCloudShadow, cs, 0.0).r, uCloudShadowP.w);
    vec3 low = exp(-(0.75 / max(uL.y, 0.02)) * vec3(0.86, 1.0, 1.26) * uBasin.x * uBasin.z * exp(-clamp((Q.y - uBasin.y) / uBasin.z, -0.3, 40.0)));
    vec3 e = uKeyE * low * alb * (cl * vis * cv / NIB_PI * min(area / (d2 + 0.05), 2.5)); c0 += e; c1 += w * nibLum(e);
  }
  c0 *= vec3(1.36, 1.30, 1.24); c1 *= 1.30;                                                                             // light that bounces a second time
  outColor = g.x >= ${NX} ? vec4(c1, 1.0) : vec4(c0, 1.0);
}`;

export function createBounce({ renderer, reversed, shared, getSky, rays = 160, size = 1024 }) {
  const V3 = THREE.Vector3, n = Math.min(size, Math.floor(renderer.capabilities.maxTextureSize / 3)), dt = new THREE.DepthTexture(n * 3, n * 2, THREE.FloatType); dt.format = THREE.DepthFormat; dt.minFilter = dt.magFilter = THREE.NearestFilter;
  const rt = new THREE.WebGLRenderTarget(n * 3, n * 2, { format: THREE.RedFormat, type: THREE.UnsignedByteType, depthBuffer: true, depthTexture: dt, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const vol = new THREE.WebGL3DRenderTarget(NX * 2, NY * 3, NX, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false }), t = vol.texture; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.generateMipmaps = false;
  const v4 = () => Array.from({ length: 3 }, () => new THREE.Vector4()), O = v4(), I = { uD: u(dt), uRev: u(reversed ? 1 : 0), uZ: u(0), uO: u(O), uSunO: u(Array.from({ length: 3 }, () => new V3())), uSunP: u(v4()), uTopP: u(v4()), uE: u(new V3()), uF: u(new V3()), uL: u(null), uKeyE: u(null), uTopY: u(0), uTopFar: u(1), uCloudShadow: shared.uCloudShadow, uCloudShadowP: shared.uCloudShadowP, uBasin: u(null) };
  const mat = makePass('bounce-volume', gather, I, { RAYS: rays }), cams = Array.from({ length: 6 }, () => { const c = new THREE.OrthographicCamera(); if (reversed) c._reversedDepth = true; return c; }), c = new V3(), f = new V3(), q = new V3();
  const B = { uniforms: { uGI: u(t), uGIO: u(v4()) }, calls: 0, ready: false };
  function aim(cam, r, far, up) { cam.left = cam.bottom = -r; cam.right = cam.top = r; cam.near = 0; cam.far = far; cam.up.copy(up); cam.updateProjectionMatrix(); }
  // view: camera with matrixWorld; reach: distance (m) at which the widest grid is centred
  B.update = (scene, view, machine, uniforms, shadows, reach) => {
    const sky = getSky(), out = B.uniforms.uGIO.value, L = sky.keyDir, on = sky.keyColor.y > 1e-4 && L.y > 0.02; if (!on) { out.forEach((o) => { o.w = 0; }); B.ready = true; return; }
    I.uL.value = L; I.uKeyE.value = sky.keyColor; I.uBasin.value = sky.uniforms.uBasin.value;
    const e = I.uE.value, g = I.uF.value; g.set(0, 1, 0); if (L.y > 0.98) g.set(0, 0, -1); e.crossVectors(g, L).normalize(); g.crossVectors(L, e).normalize(); view.getWorldDirection(f); const h = Math.hypot(f.x, f.z) || 1; f.set(f.x / h, 0, f.z / h);
    const base = sky.basin.base, y = [Math.max(view.position.y, base + 4), Math.min(Math.max(view.position.y - 10, base + 32), base + 90), base + 88], ahead = [16, 78, reach], jobs = []; I.uTopY.value = base + 230; I.uTopFar.value = 320;
    for (let l = 0; l < 3; l++) {
      const k = CELL[l], half = NX * k / 2; c.copy(view.position).addScaledVector(f, ahead[l]); c.y = y[l]; const i = (v, m) => Math.round(v / k - m / 2) * k; O[l].set(i(c.x, NX), i(c.y, NY), i(c.z, NX), k); out[l].copy(O[l]); c.set(O[l].x + half, O[l].y + NY * k / 2, O[l].z + half);
      const r = half * 1.5, tx = 2 * r / n, back = Math.min(2600, r + 500 / Math.max(0.12, L.y)), far = back + r * 1.6 + 200, X = Math.round(c.dot(e) / tx) * tx, Y = Math.round(c.dot(g) / tx) * tx, Z = Math.round(c.dot(L) / 8) * 8;
      q.set(0, 0, 0).addScaledVector(e, X).addScaledVector(g, Y).addScaledVector(L, Z + back); let cam = cams[l]; aim(cam, r, far, g); cam.position.copy(q); cam.lookAt(q.x - L.x, q.y - L.y, q.z - L.z); cam.updateMatrixWorld(true); I.uSunO.value[l].copy(q); I.uSunP.value[l].set(r, far, 1 / n, 0); jobs.push({ cam, rt, x: l * n, y: 0, n, least: tx * 1.2 });
      const R = half * 1.4, s = 2 * R / n, cx = Math.round(c.x / s) * s, cz = Math.round(c.z / s) * s; cam = cams[3 + l]; aim(cam, R, I.uTopFar.value, new V3(0, 0, -1)); cam.position.set(cx, I.uTopY.value, cz); cam.lookAt(cx, I.uTopY.value - 1, cz); cam.updateMatrixWorld(true); I.uTopP.value[l].set(cx, cz, 0.5 / R, 0); jobs.push({ cam, rt, x: l * n, y: n, n, least: s * 1.2 });
    }
    B.calls = shadows.depths(scene, machine, uniforms, jobs); const auto = renderer.autoClear; renderer.autoClear = false; for (let z = 0; z < NX; z++) { I.uZ.value = z; runPass(renderer, mat, vol, z); } renderer.autoClear = auto; B.ready = true;
  };
  B.mat = mat; B.rt = rt;
  B.dispose = () => { dt.dispose(); rt.dispose(); vol.dispose(); mat.dispose(); };
  return B;
}
