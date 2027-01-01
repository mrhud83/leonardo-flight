// Open flames from dusk to dawn: oil lamps of street shrines, torches, iron baskets of burning pine. createFlames({ engine, rows, mats }) -> { group, update(camera), dispose }
// rows: data/florence/streets/lamps.json, made by tools/geo/lamps.mjs: [x, y, z, strength, nx, nz, holder]. The light they throw is the engine's (setLamps); here are only the flame itself and the arm and basket of the larger ones.
import * as THREE from 'three';
const VERT = /* glsl */`in vec4 aLamp; in float aSeed; out vec2 vT; flat out float vS; flat out float vK; flat out float vF; out vec3 vP; uniform vec4 uBreeze; uniform float uPixelTan;
void main(){ float k=clamp((aLamp.w-0.8)/2.6,0.0,1.0), h=mix(0.085,0.62,k), w=mix(0.045,0.40,k); vT=position.xy; vS=aSeed; vK=k;
  vec3 to=cameraPosition-aLamp.xyz; float d=length(to); vec3 R=normalize(cross(vec3(0.0,1.0,0.0),to)+vec3(1e-5,0.0,0.0)); float fat=max(1.0,uPixelTan*d*1.6/w);      // never thinner than a pixel and a half; dimmed for it below
  vP=aLamp.xyz+R*(position.x*w*fat)+vec3(0.0,1.0,0.0)*((position.y*1.25-0.15)*h*max(1.0,fat*0.7)); vP+=vec3(uBreeze.x,0.0,uBreeze.y)*0.05*k*max(position.y,0.0)*h; vP+=to/d*0.05*k; vF=1.0/(fat*max(1.0,fat*0.7)); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.0); }`;
const FRAG = /* glsl */`in vec2 vT; flat in float vS; flat in float vK; flat in float vF; in vec3 vP; layout(location=0) out vec4 outColor;
#include <nib_pars>
void main(){ float t=uFrameJit.w*mix(5.0,7.5,vK), y=vT.y, id=vS*57.0;
  float n=nibVN(vec2(vT.x*2.2+id,y*2.0-t*0.55))-0.5, m=nibVN(vec2(vT.x*5.0-id,y*4.5-t*1.1))-0.5, lean=mix(0.10,0.55,vK)*y*(nibVN(vec2(id,t*0.35))-0.5);
  float x=vT.x+lean+(n*0.55+m*0.35)*mix(0.10,0.85,vK)*smoothstep(0.0,0.6,y), top=mix(0.96,0.72,vK)+0.22*vK*nibVN(vec2(t*0.7,id))+m*0.3*vK;
  float body=smoothstep(0.0,0.16,y)*pow(clamp(1.0-y/top,0.0,1.0),mix(0.55,0.75,vK)), e=body*0.62, a=1.0-smoothstep(e*0.35,e+0.04,abs(x)); if(a<0.004) discard;
  float core=clamp(a*1.3-y*0.55,0.0,1.0); vec3 c=mix(vec3(1.0,0.26,0.035),vec3(1.0,0.62,0.22),core)*mix(0.35,1.0,core);      // about 1900 K, redder at the edge and the tip
  float flick=0.86+0.14*sin(uFrameJit.w*9.1+id)*sin(uFrameJit.w*5.3+id*1.7); outColor=vec4(c*a*flick*vF*uNight*FLAME,0.0); }`;
export function createFlames({ engine, rows, mats }) {
  const group = new THREE.Group(); group.name = 'flames'; const n = rows.length, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const a = new Float32Array(n * 4), s = new Float32Array(n); rows.forEach((r, i) => { a.set(r.slice(0, 4), i * 4); s[i] = (i * 0.61803) % 1; }); g.setAttribute('aLamp', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(s, 1)); g.instanceCount = n;
  const mat = engine.litShader({ glslVersion: THREE.GLSL3, name: 'flames', vertexShader: VERT, fragmentShader: FRAG, defines: { FLAME: '0.9' }, uniforms: { uBreeze: mats.air ?? { value: new THREE.Vector4(1, 0.5, 0.3, 0) } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const fire = new THREE.Mesh(g, mat); fire.name = 'flames'; fire.frustumCulled = false; fire.castShadow = false; fire.renderOrder = 5; group.add(fire);
  // arm, ring and bars of an iron basket, with charred wood in it; origin at the flame, z away from the wall, 0.62 m out
  const held = rows.filter((r) => r[6]); let iron = null; if (held.length) {
    const P = [], N = [], U = [], C = [], X = [], tube = (pts, r, seg = 6, v = 0.9) => { const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, 'catmullrom', 0.1), t = new THREE.TubeGeometry(c, Math.max(2, pts.length * 2), r, seg), b = P.length / 3; P.push(...t.attributes.position.array); N.push(...t.attributes.normal.array); U.push(...t.attributes.uv.array); for (let i = 0; i < t.attributes.position.count; i++) C.push(0.5 * v, 0.5 * v, 0.5 * v, 1); for (const i of t.index.array) X.push(b + i); };
    tube([[0, -0.55, -0.64], [0, -0.46, -0.3], [0, -0.38, 0]], 0.018); tube([[0, -0.95, -0.64], [0, -0.72, -0.36], [0, -0.45, -0.12]], 0.014); tube([[0, -1.02, -0.63], [0, -0.45, -0.63]], 0.022);
    const ring = (y, R, r) => tube(Array.from({ length: 13 }, (_, i) => [Math.cos(i / 6 * Math.PI) * R, y, Math.sin(i / 6 * Math.PI) * R]), r); ring(-0.36, 0.09, 0.012); ring(-0.20, 0.17, 0.010); ring(-0.02, 0.22, 0.014);
    for (let i = 0; i < 9; i++) { const q = i / 9 * 2 * Math.PI, c = Math.cos(q), t = Math.sin(q); tube([[c * 0.09, -0.36, t * 0.09], [c * 0.17, -0.2, t * 0.17], [c * 0.22, -0.02, t * 0.22], [c * 0.25, 0.07, t * 0.25]], 0.009, 5); }
    for (let i = 0; i < 7; i++) { const q = i * 2.4, c = Math.cos(q), t = Math.sin(q), l = 0.1 + 0.04 * (i % 3); tube([[-c * l, -0.27 + i * 0.03, -t * l], [c * l, -0.22 + i * 0.035, t * l]], 0.028, 5, 0.25); }
    const b = new THREE.BufferGeometry(); for (const [k, v, m] of [['position', P, 3], ['normal', N, 3], ['uv', U, 2], ['color', C, 4]]) b.setAttribute(k, new THREE.Float32BufferAttribute(v, m)); b.setIndex(X);
    iron = new THREE.InstancedMesh(b, mats.get('iron'), held.length); iron.name = 'fire-baskets'; iron.castShadow = true; iron.frustumCulled = false; const m = new THREE.Matrix4(); held.forEach(([x, y, z, , nx, nz], i) => { iron.setMatrixAt(i, m.set(nz, 0, nx, x, 0, 1, 0, y - 0.02, -nx, 0, nz, z, 0, 0, 0, 1)); iron.setColorAt(i, new THREE.Color(1, 1, 1)); }); group.add(iron);
  }
  engine.setLamps?.(rows.map(([x, y, z, p]) => [x, y + 0.06 + 0.06 * p, z, p]));
  const update = () => { fire.visible = (engine.sky?.sunEl ?? 90) < 2; }; update();
  return { group, update, dispose() { engine.setLamps?.([]); g.dispose(); mat.dispose(); iron?.geometry.dispose(); } };
}
