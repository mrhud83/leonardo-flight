// The view from the crest as one picture all round, a little out of focus, with the distance of what it shows: the city costs one picture instead of a city.
// shootVista() makes it out of the whole built city (glider.html?city=real, tools page only); createVista() shows it.
import * as THREE from 'three';
const { PI, sin, cos, min, max, abs, hypot, floor, exp, tan, atan2, asin, sqrt } = Math, D = PI / 180, clamp = (v, a, b) => v < a ? a : v > b ? b : v;
// rows of the picture: 60 in a hundred for the 38 degrees round the horizon, the rest for the sky above
export const LO = -22, MID = 16, CUT = 0.6, elOf = (v) => (v < CUT ? LO + (MID - LO) * v / CUT : MID + (90 - MID) * (v - CUT) / (1 - CUT)) * D;
export const AZ = 320, EL = 120;      // points of the surface the picture lies on
const TOP = 65;      // the brightest light kept, in units of a well exposed white

const FRAG = /* glsl */`
precision highp float; uniform sampler2D tView; uniform float uGain; uniform vec3 uSunTo; uniform vec3 uSunE; uniform vec3 uEye0; uniform vec2 uTexel; uniform float uSoft; varying vec3 vFrom; varying vec3 vEye;
vec3 take(vec2 uv, vec2 dx, vec2 dy){ vec3 c=textureGrad(tView,uv,dx,dy).rgb; c=pow(c,vec3(2.2)); return c/max(1.0-c,1.0/${(TOP + 1).toFixed(1)}); }
void main(){
  vec3 d=normalize(vFrom); float a=atan(d.x,-d.z)/6.2831853, e=asin(clamp(d.y,-1.0,1.0))*57.29578; float u=fract(a), v=e<${MID.toFixed(1)}?(e-(${LO.toFixed(1)}))/${(MID - LO).toFixed(1)}*${CUT.toFixed(2)}:${CUT.toFixed(2)}+(e-${MID.toFixed(1)})/${(90 - MID).toFixed(1)}*${(1 - CUT).toFixed(2)};
  vec2 dx=vec2(dFdx(a),dFdx(v)), dy=vec2(dFdy(a),dFdy(v)); dx.x-=floor(dx.x+0.5); dy.x-=floor(dy.x+0.5); dx.x=abs(dx.x)>0.2?0.0:dx.x; dy.x=abs(dy.x)>0.2?0.0:dy.x; dx=clamp(dx,-uTexel*5.0,uTexel*5.0); dy=clamp(dy,-uTexel*5.0,uTexel*5.0); vec2 uv=vec2(u,clamp(v,0.0015,0.9985)), s=uTexel*uSoft;
  // five looks close together: the far city lies just behind the sharp zone of a long lens
  vec3 c=take(uv,dx,dy)*0.28+(take(uv+s*vec2(1.0,0.35),dx,dy)+take(uv+s*vec2(-0.35,1.0),dx,dy)+take(uv+s*vec2(-1.0,-0.35),dx,dy)+take(uv+s*vec2(0.35,-1.0),dx,dy))*0.18;
  float l=dot(c,vec3(0.25,0.62,0.13)), cool=smoothstep(1.05,1.9,c.b/max(c.r,1e-4)); c=mix(c,mix(vec3(l),c,0.58),cool);      // the blue of a real sky in a real lens: quieter
  c*=uGain; float m=dot(normalize(vEye),uSunTo); if(m>0.9999){ float r=acos(min(m,1.0)); c+=uSunE*9000.0*(1.0-smoothstep(0.0040,0.0052,r)); }
  gl_FragColor=vec4(min(c,vec3(14000.0)),0.0);
}`;

export function createVista({ engine, base = './tex/hill/vista/', soft = 1 }) {
  const V = { group: new THREE.Group(), eye: null, land: null }; V.group.name = 'vista'; let plan = null, hour = null, turn = 0;
  const U = { tView: { value: null }, uGain: { value: 1 }, uSunTo: { value: new THREE.Vector3(0, 1, 0) }, uSunE: { value: new THREE.Vector3() }, uEye0: { value: new THREE.Vector3() }, uTexel: { value: new THREE.Vector2() }, uSoft: { value: soft } };
  const m = new THREE.ShaderMaterial({ uniforms: U, toneMapped: false, fog: false, side: THREE.DoubleSide, vertexShader: 'varying vec3 vFrom; varying vec3 vEye; uniform vec3 uEye0; void main(){ vec4 w=modelMatrix*vec4(position,1.0); vFrom=w.xyz-uEye0; vEye=w.xyz-cameraPosition; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: FRAG });
  V.ready = (async () => { const r = await fetch(base + 'vista.json'); if (!r.ok) throw new Error('vista ' + r.status); plan = await r.json(); const raw = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer; V.land = { ...plan.land, h: new Float32Array(raw(plan.land.h)) }; V.eye = new THREE.Vector3(...plan.eye); V.far = new Float32Array(raw(plan.far)); U.uEye0.value.copy(V.eye); surface(); return V; })();
  function surface() {
    const P = new Float32Array((AZ + 1) * EL * 3), I = []; for (let j = 0; j < EL; j++) for (let i = 0; i <= AZ; i++) { const a = i / AZ * 2 * PI, e = elOf(j / (EL - 1)), r = V.far[j * AZ + i % AZ], k = (j * (AZ + 1) + i) * 3; P[k] = sin(a) * cos(e) * r; P[k + 1] = sin(e) * r; P[k + 2] = -cos(a) * cos(e) * r; if (j && i) { const q = j * (AZ + 1) + i; const R4 = [[j - 1, i - 1], [j - 1, i], [j, i - 1], [j, i]].map(([b, c]) => V.far[b * AZ + c % AZ]); if (max(...R4) < 1.5 * min(...R4)) I.push(q - AZ - 2, q - AZ - 1, q - 1, q - AZ - 1, q, q - 1); /* no wall between near and far: the ball behind shows through there */ } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(I); const front = m.clone(); front.uniforms = U; front.depthWrite = false;      /* drawn over the ball: where the surface is seen edge on the ball stays visible, no black dashes */ const o = new THREE.Mesh(g, front); o.name = 'vista'; o.position.copy(V.eye); o.frustumCulled = false; o.renderOrder = 9e5; V.group.add(o);
    const back = new THREE.Mesh(new THREE.SphereGeometry(V.far.reduce((a, b) => max(a, b), 0) * 1.02, 96, 48), m); back.name = 'vista-back'; back.position.copy(V.eye); back.frustumCulled = false; back.renderOrder = 9e5 - 1; V.group.add(back);      // behind it a plain ball with the same picture: a hairline between two far triangles then shows sky, not black
  }
  V.setTime = async (name) => {
    await V.ready; const t = ++turn, r = await fetch(`${base}${name}.webp`); if (!r.ok) throw new Error(name + ' ' + r.status); const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'flipY' }); if (t !== turn) return b.close();
    const x = new THREE.Texture(b); x.flipY = false; x.colorSpace = THREE.NoColorSpace; x.wrapS = THREE.RepeatWrapping; x.minFilter = THREE.LinearMipmapLinearFilter; x.magFilter = THREE.LinearFilter; x.anisotropy = 2; x.generateMipmaps = true; x.needsUpdate = true; engine.renderer.initTexture(x); U.tView.value?.dispose(); U.tView.value = x; U.uTexel.value.set(1 / b.width, 1 / b.height); b.close(); hour = name; V.light();
  };
  V.light = () => { if (!hour) return; const s = engine.sky, n = plan.nominal[hour]; U.uGain.value = 1 / n; U.uSunTo.value.copy(s.keyDir); U.uSunE.value.copy(s.sunEl > 0 && !(s.preset.veil > 0.5) ? s.keyColor : new THREE.Color(0, 0, 0)); };
  V.uniforms = U; return V;
}

// ---- making it
export async function shootVista({ engine, sky, world, ground, hide, hours, yaw, W = 8192, H = 1536, N = 20, size = 2048, say = () => {} }) {
  const cam = engine.camera, eye = new THREE.Vector3(ground.spot[0], ground.top + 2.6, ground.spot[1]), out = { files: {}, nominal: {} }, fovHalf = 34 * D, half = tan(fovHalf), c = 0.006; hide(); engine.setSize(size, size, 1); engine.setFilm({ lens: 'spherical', sensorMm: 36, focalMm: 18 / half, exposureEV: 0, fstop: 0 });
  const views = [...Array(8)].map((_, i) => [i * 45, 6]).concat([...Array(6)].map((_, i) => [i * 60 + 20, 58])), E = new THREE.Euler(0, 0, 0, 'YXZ'); let far = null;
  for (const name of hours) {
    sky.setTime(name); const sum = new Float32Array(W * H * 4), deep = new Float32Array(AZ * EL).fill(1e9), _ = 0; let nom0 = null;
    for (let n = 0; n < views.length; n++) {
      const [az, el] = views[n]; cam.position.copy(eye); cam.quaternion.setFromEuler(E.set(el * D, -az * D, 0)); cam.updateMatrixWorld(true); for (let k = 0; k < (n ? 6 : 30); k++) { world.update(cam, 1 / 24, { pos: eye, vel: new THREE.Vector3(), quat: cam.quaternion }); engine.render(1 / 24); await new Promise((r) => setTimeout(r, 5)); } await world.settled?.(); await engine.warm?.(); for (let k = 0; k < 8; k++) { engine.render(1 / 24); await new Promise((r) => setTimeout(r, 15)); }
      nom0 ??= engine.nominalExposure(); const px = await engine.shotLinear(N), q = new THREE.Vector3(), R = new THREE.Matrix4().makeRotationFromQuaternion(cam.quaternion).transpose().elements;
      const plane = (x, y, z) => { const a = R[0] * x + R[4] * y + R[8] * z, b = R[1] * x + R[5] * y + R[9] * z, w = -(R[2] * x + R[6] * y + R[10] * z); if (w < 0.3) return null; const s = a / w, t = b / w; let k = 1; for (let i = 0; i < 4; i++) k = 1 - c * (s * s + t * t) * k * k; const u = s * k / half, v = t * k / half; return max(abs(u), abs(v)) < 0.995 ? [u, v, w] : null; };
      for (let j = 0; j < H; j++) { const e = elOf((j + 0.5) / H), ce = cos(e), se = sin(e); if (abs(e / D - el) > 52) continue; for (let i = 0; i < W; i++) { const a = (i + 0.5) / W * 2 * PI, p = plane(sin(a) * ce, se, -cos(a) * ce); if (!p) continue; const X = clamp((p[0] * 0.5 + 0.5) * size - 0.5, 0, size - 1.001), Y = clamp((p[1] * 0.5 + 0.5) * size - 0.5, 0, size - 1.001), x0 = floor(X), y0 = floor(Y), f = X - x0, g = Y - y0, b = min(1, (1 - max(abs(p[0]), abs(p[1]))) * 4) ** 2 + 1e-4, o = (j * W + i) * 4, k = (y0 * size + x0) * 4; for (let h = 0; h < 3; h++) sum[o + h] += b * ((px[k + h] * (1 - f) + px[k + 4 + h] * f) * (1 - g) + (px[k + size * 4 + h] * (1 - f) + px[k + size * 4 + 4 + h] * f) * g); sum[o + 3] += b; } }
      if (!far) for (let j = 0; j < EL; j++) for (let i = 0; i < AZ; i++) for (const [di, dj] of [[0, 0], [-0.4, 0], [0.4, 0], [0, -0.3], [0, 0.3]]) { const e = elOf(clamp((j + dj) / (EL - 1), 0, 1)), a = (i + di) / AZ * 2 * PI, x = sin(a) * cos(e), y = sin(e), z = -cos(a) * cos(e), p = plane(x, y, z); if (!p) continue; const k = (floor((p[1] * 0.5 + 0.5) * (size - 1)) * size + floor((p[0] * 0.5 + 0.5) * (size - 1))) * 4, r = px[k + 3] / p[2]; if (r < deep[j * AZ + i]) deep[j * AZ + i] = r; }
      say(`${name} ${n + 1} of ${views.length}`); }
    if (!far) far = flat(deep);
    const c2 = new OffscreenCanvas(W, H), x = c2.getContext('2d'), im = x.createImageData(W, H); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const o = (j * W + i) * 4, t = ((H - 1 - j) * W + i) * 4, w = sum[o + 3] || 1; for (let h = 0; h < 3; h++) { const v = min(TOP, max(0, sum[o + h] / w)); im.data[t + h] = (v / (1 + v)) ** (1 / 2.2) * 255 + Math.random(); } im.data[t + 3] = 255; }
    x.putImageData(im, 0, 0); out.files[name + '.png'] = new Uint8Array(await (await c2.convertToBlob({ type: 'image/png' })).arrayBuffer()); out.nominal[name] = nom0;
  }
  const b64 = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode(...u.subarray(i, i + 8192)); return btoa(s); }, T = ground.land; out.files['vista.json'] = new TextEncoder().encode(JSON.stringify({ eye: eye.toArray(), spot: ground.spot, nominal: out.nominal, land: { x0: T.x0, z0: T.z0, c: T.c, n: T.n, h: b64(T.h) }, far: b64(far) })); return out;
}
// what lies in the picture is put on a smooth wall: the ground where it is, then a wall at the nearest tall thing of that direction, so that nothing tears when the eye moves
function flat(deep) {
  const wall = new Float32Array(AZ), rowOf = (e) => { let j = 0; while (j < EL - 1 && elOf(j / (EL - 1)) < e * D) j++; return j; }, a = rowOf(0.6), b = rowOf(9); for (let i = 0; i < AZ; i++) { let m = 170; for (let j = a; j <= b; j++) m = min(m, deep[j * AZ + i]); wall[i] = clamp(m, 42, 170); }
  const near = wall.map((_, i) => { let m = 1e9; for (let k = -7; k <= 7; k++) m = min(m, wall[(i + k + AZ) % AZ]); return m; }), W = near.map((_, i) => { let s = 0, w = 0; for (let k = -16; k <= 16; k++) { const g = exp(-k * k / 90); s += Math.log(near[(i + k + AZ) % AZ]) * g; w += g; } return exp(s / w); });
  const F = new Float32Array(AZ * EL); for (let j = 0; j < EL; j++) for (let i = 0; i < AZ; i++) { let s = 0, w = 0; for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) { const q = deep[clamp(j + y, 0, EL - 1) * AZ + (i + x + AZ) % AZ], g = exp(-(x * x + y * y) / 3); s += g / min(q, W[i]); w += g; } const e = elOf(j / (EL - 1)); F[j * AZ + i] = min(w / s, W[i]) * (e < 0 ? 1.02 : 1); }
  for (let j = 1; j < EL; j++) for (let i = 0; i < AZ; i++) F[j * AZ + i] = max(F[j * AZ + i], F[(j - 1) * AZ + i]); return F;
}
