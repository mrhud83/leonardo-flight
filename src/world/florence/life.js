// 14 April 1505, seen close: people, market, cloth works, boats, building sites, smoke (the birds are ../birds.js). Every motion comes from the passed time.
import * as THREE from 'three';
import { createKit } from './kit.js';
import { createFlags } from './flags.js';
import { createNotice } from './notice.js';
import { createStreet } from './street.js';

// Flags of an ordinary working day (places estimated): the lily of the Commune, the red cross of the People, the white and red halves, on the gates, the Podesta's tower and beside the palace door. arms: 0 lily, 1 cross, 2 halves, 3 blue
const GATES = [[-1292, -535, 0], [-504, -877, 1], [459, -1177, 0], [935, -505, 2], [1197, 264, 0], [713, 957, 1], [452, 1038, 2], [-84, 1131, 0], [-1135, 1373, 0], [-1274, 288, 1]];
const FLAGS = [{ kind: 'pennant', x: 148.2, y: 109.3, z: 312.0, arms: 0, pole: 6.4 }, { kind: 'gonfalon', x: -5.16, y: 60.6, z: 414.6, arms: 0, turn: 2.95 }, { kind: 'gonfalon', x: -5.92, y: 60.55, z: 418.5, arms: 1, turn: 2.95 }];

const PEOPLE = /^p_/, POOL = 41.8;
// how far off each kind is drawn as its own model (metres); farther away the light copy laid down once by kit.settle() stands for it
const NEAR = { stall: 90, stall_big: 90, barrels: 60, wood: 60, cart: 90, mule: 70, tenter: 110, hang: 80, washline: 70, scaffold: 150, crane: 150, shrine: 50, dovizia: 200, well: 60, rack: 70, boat_up: 90, vat: 60, dryline: 90, reed: 28, steps: 90, raft: 60 };
const RIVER = /^boat(_sand|_line)?\d?$/;
const h = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };

export async function createLife(ctx) {
  const { base = './', mats, heightAt, quality = 'high', engine } = ctx, group = new THREE.Group(); group.name = 'florence-life'; const H = heightAt ?? (() => 50), at = (x, z) => { const y = H(x, z); return Number.isFinite(y) ? y : 48; };
  const D = await (await fetch(base + 'data/florence/landmarks/life.json')).json(), kit = createKit({ ...ctx, group }), dyed = mats.names?.includes('cloth_dyed') ? { cloth_awning: 'cloth_dyed' } : {}, thin = { low: 0.35, medium: 0.6 }[quality] ?? 1;
  mats.setSpills?.(D.inst);      // wet, strawy, littered ground round wells, stalls and carts (materials/ground.js)
  // the crowd of people.js: only people whose models are finished (data/florence/people/ready.json); nobody stands in for the others
  let people = null; if (ctx.people !== false && engine?.litShader) try { const { createPeople } = await import('./people.js'); const c = await createPeople(ctx); await (quality === 'cine' || new URLSearchParams(globalThis.location?.search ?? '').has('shoot') ? c.settled() : c.first ?? c.settled()); const who = new Set((c.folk ?? []).map((f) => f.who)), have = [...who].filter((n) => c.models?.[n]).length; if (have) { people = c; group.add(c.group); } else { c.dispose?.(); if (who.size) console.info('crowd: only', have, 'of', who.size, 'models yet'); } } catch (e) { console.warn('crowd', e); }
  const notice = people ? createNotice({ people, heightAt: at, sunDir: () => engine.sky?.sunDir ?? engine.uniforms?.uKeyDir?.value ?? null }) : null; let craft = null, flags = null, flagsReady = null;
  const q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), boats = [];
  // hanging cloth: how far each point may swing grows with its distance below the line it hangs from
  const swing = (geo, p, still) => { if (!mats.names?.includes('cloth_dyed') || p.name !== 'cloth_awning') return geo; if (still === 'still') { geo.setAttribute('aSway', new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 2), 2)); return geo; } const a = geo.attributes.position, v = new THREE.Vector3(), s = new Float32Array(a.count * 2); for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(p.pre); s[i * 2] = v.z * 0.8; s[i * 2 + 1] = Math.max(0, -v.y) * 0.05; } geo.setAttribute('aSway', new THREE.BufferAttribute(s, 2)); return geo; };
  for (const [kind, rows] of Object.entries(D.inst)) {
    if (PEOPLE.test(kind) && (people || engine?.litShader)) continue;
    const person = PEOPLE.test(kind), sort = person ? kind : kind.replace(/\d$/, ''), items = [];     // hang, hang1, hang2 ... are versions of one kind
    rows.forEach((r, i) => {
      if (person && h(i * 3.1 + kind.length) > thin) return; const [x, z, ry, s, cr, cg, cb, y] = r, water = RIVER.test(kind), g = water ? 0 : at(x, z);
      const inRiver = y !== undefined && !/^(hang|washline|shrine)$/.test(sort), Y = inRiver ? POOL + y : g + (y ?? 0);
      const m = new THREE.Matrix4().compose(new THREE.Vector3(x, Y, z), q.setFromAxisAngle(up, ry), new THREE.Vector3(s, s, s)), it = { m, c: new THREE.Color().setRGB(cr, cg, cb), base: m.clone(), i }; items.push(it); if (water) boats.push(it);
    });
    const dye = person || /^(stall|stall_big|tenter|hang|rack)$/.test(sort) ? ['cloth_awning'] : [], film = quality === 'cine' ? 60 : 14, swap = person || /^(tenter|hang|tiratoio|washline|dryline|rack)$/.test(sort) ? dyed : {}, prep = /^(hang|washline|dryline)$/.test(sort) ? (g, p) => swing(g, p) : person || /^(tenter|tiratoio|rack)$/.test(sort) ? (g, p) => swing(g, p, 'still') : undefined;
    if (RIVER.test(kind)) kit.add(kind, items, { tiers: [['@', film], ['', 110], ['_far', 1700]] });
    else if (/^(tiratoio|beccherie|lions|dovizia)$/.test(kind)) kit.add(kind, items, { tiers: [...(kind === 'beccherie' || kind === 'dovizia' ? [['@', film]] : []), ['', 90], ['_mid', 420], ['_far', Infinity]], shadow: 1e9 });
    else { const n = person ? 42 : NEAR[sort] ?? 80; kit.add(kind, items, { tiers: [['@', film], ['', n], ...(person ? [['_far', 110]] : [])], lay: person ? '_dot' : '_far', dye, swap, prep }); }
  }
  const street = ctx.street !== true ? null /* on once the test street has been seen */ : await createStreet({ base, mats, quality }).catch((e) => { console.warn('street', e); return null; }); if (street) group.add(street.group);
  const laid = kit.settle({ low: 600, medium: 800 }[quality] ?? 1000);
  const R = new THREE.Matrix4(), E = new THREE.Matrix4();
  // smoke from chimneys and the dyers' vats: one thin veil a source, 10 to 40 m long, bent over by the wind and torn apart as it goes. The veil is a strip that turns its breadth to the eye
  let smoke = null, flue = null; if (engine?.litShader && !['low'].includes(quality)) {
    const src = [], FL = 260; for (let i = 0; i < FL; i++) src.push(0, -900, 0, h(i + 130.5));      // filled by setFlues once the houses stand: each veil leaves a chimney that is really there
    // steam over the dyers' coppers and the thin smoke of the forges (street.mjs): short and low, marked by a size below 0
    for (const q of street?.steam ?? []) src.push(q[0], q[1], q[2], -q[3]);
    const N = quality === 'cine' ? 40 : 18, g = new THREE.InstancedBufferGeometry(), p = [], ix = []; for (let j = 0; j <= N; j++) { p.push(j / N, -1, 0, j / N, 1, 0); if (j < N) ix.push(j * 2, j * 2 + 1, j * 2 + 2, j * 2 + 2, j * 2 + 1, j * 2 + 3); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.setAttribute('aSrc', new THREE.InstancedBufferAttribute(new Float32Array(src), 4)); g.instanceCount = src.length / 4;
    const mat = engine.litShader({ name: 'smoke', glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uSmokeT: { value: 0 }, uSmokeW: { value: new THREE.Vector2(1.6, 0.5) } },
      vertexShader: `#include <common>\n#include <logdepthbuf_pars_vertex>\nin vec4 aSrc; out vec3 vQ; out float vS; out float vK; out vec3 vP; out float vW; uniform float uSmokeT; uniform vec2 uSmokeW;
vec3 way(float s, float L){ float w=length(uSmokeW); vec2 d=uSmokeW/max(w,0.01), o=vec2(-d.y,d.x); float a=s/L, f=uSmokeT*0.45*max(w,0.4), q=aSrc.x*0.7+aSrc.z*0.3; vec3 c=aSrc.xyz; c.y+=4.5*(1.0-exp(-s/3.5))+s*0.10+sin(s*0.33-f*0.9+q)*1.1*a; c.xz+=d*(s-2.2*(1.0-exp(-s/2.2)))+o*(sin(s*0.21-f*0.6+q)*2.6+sin(s*0.57-f+q*1.7)*0.8)*a; return c; }
vec3 rise(float s){ float f=uSmokeT*1.1, q=aSrc.x*0.7+aSrc.z*0.3, a=s/3.2; vec3 c=aSrc.xyz; c.y+=s*0.85; c.xz+=uSmokeW*0.16*s*a+vec2(sin(s*1.9-f+q),cos(s*1.5-f*0.8+q*1.3))*0.22*a; return c; }
#define way(s,L) (aSrc.w<0.0?rise(s):way(s,L))
void main(){ vW=step(aSrc.w,0.0); float L=aSrc.w<0.0?3.2:10.0+30.0*aSrc.w*aSrc.w, a=position.x*position.x*0.7+position.x*0.3, s=a*L; vec3 c=way(s,L), t=normalize(way(s+0.4,L)-c+vec3(0.0,1e-4,0.0)), v=normalize(cameraPosition-c), e=cross(t,v); e/=max(length(e),0.25);
 float r=aSrc.w<0.0?0.34+0.20*s:0.2+0.10*s*(0.8+0.5*aSrc.w); vP=c+e*position.y*r; vQ=vec3(a,position.y,s); vS=aSrc.x*0.37+aSrc.z*0.11; vK=aSrc.w<0.0?-0.85*aSrc.w:0.5+0.5*aSrc.w; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.0);\n#include <logdepthbuf_vertex>\n}`,
      fragmentShader: `#include <common>\n#include <logdepthbuf_pars_fragment>\n#include <nib_pars>\nin vec3 vQ; in float vS; in float vK; in vec3 vP; in float vW; out vec4 outColor; uniform float uSmokeT; uniform vec2 uSmokeW; void main(){\n#include <logdepthbuf_fragment>\n float a=vQ.x, y=vQ.y, f=uSmokeT*max(length(uSmokeW),0.4)*0.55; vec2 q=vec2(vQ.z*mix(0.30,1.25,vW)-f*mix(0.30,1.3,vW),y*(0.7+1.5*a)+vS);
 float n=nibVN(q+vec2(vS,0.0))*0.5+nibVN(q*2.3+vec2(vS*3.0,f*0.05))*0.3+nibVN(q*5.1+vec2(vS*7.0,0.0))*0.2, tear=mix(0.12,0.62,sqrt(a)), body=smoothstep(tear-0.16,tear+0.22,n), edge=1.0-smoothstep(0.25,1.0,abs(y)+(n-0.5)*0.7);
 float k=vK*body*edge*smoothstep(0.0,0.02,a)*pow(max(1.0-a,0.0),1.1)*0.62; if(!(k>0.004)) discard; vec3 V=normalize(cameraPosition-vP); float mu=dot(-V,uKeyDir);
 vec3 c=mix(vec3(0.40,0.46,0.55),vec3(0.80,0.83,0.86),vW)*(nibIrradiance(vec3(0.0,1.0,0.0))/6.2832*1.1+uKeyE*(0.30*nibHG(mu,0.5)+0.35/12.566)*nibCloudShadow(vP)); outColor=vec4(min(nibAerial(c,vP,cameraPosition),vec3(2000.0)),k); }` });
    flue = (list) => { const A = g.attributes.aSrc; for (let i = 0; i < FL; i++) { const p = list[i]; A.setXYZ(i, p ? p[0] : 0, p ? p[1] - 0.15 : -900, p ? p[2] : 0); } A.needsUpdate = true; };
    smoke = new THREE.Mesh(g, mat); smoke.frustumCulled = false; smoke.renderOrder = 2e6; smoke.castShadow = false; group.add(smoke);
  }
  let now = 0, wind = [1.5, -1.1];
  function pose(t) {
    now = t;
    for (const b of boats) { const s = b.i * 2.7 + b.base.elements[12]; R.makeRotationZ(Math.sin(t * 0.9 + s) * 0.018); E.makeTranslation(0, Math.sin(t * 0.7 + s) * 0.03, 0); b.m.multiplyMatrices(b.base, R).premultiply(E); }
    if (smoke) smoke.material.uniforms.uSmokeT.value = t;
  }
  pose(0);
  const boatSets = kit.flocks.filter((f) => f.part.startsWith('boat'));
  return { group, update(dt, camera, t = now + dt) { pose(t); for (const f of boatSets) f.dirty = true; flags?.update(t); if (people) { if (notice && craft) notice.step(t, craft); people.update(dt, camera, t); } kit.update(camera); street?.update(dt, camera); }, setTime(t) { pose(t); flags?.update(t); people?.setTime(t); }, setFlues(l) { flue?.(l); }, crowd: () => people?.folk,  settled: async () => { await laid; await kit.settled(); await street?.settled(); await flagsReady; await people?.settled(); }, async dressed() { if (smoke) smoke.castShadow = false; }, setWind(x, z) { wind = [x, z]; smoke?.material.uniforms.uSmokeW.value.set(x, z); flags?.setWind(x, z); }, setCraft(p) { (craft ??= new THREE.Vector3()).copy(p); },
    setAir({ surfaceAt } = {}) { if (flagsReady || !engine?.litShader || quality === 'low') return; const top = surfaceAt ?? at;
      const list = FLAGS.concat(GATES.map(([x, z, arms], i) => { let y = -1e9, X = x, Z = z; for (let a = -7; a <= 7; a += 1.75) for (let b = -7; b <= 7; b += 1.75) { const v = top(x + a, z + b); if (v > y + 0.05) { y = v; X = x + a; Z = z + b; } } if (!Number.isFinite(y)) y = at(x, z) + 14; return { kind: i % 3 ? 'vexillum' : 'vexillum_b', x: X, y: y + 4.4, z: Z, arms, pole: 6.2 }; }));
      flagsReady = createFlags({ base, engine, mats, list }).then((f) => { flags = f; group.add(f.group); f.setWind(...wind); f.update(now); }).catch((e) => console.warn('flags', e)); } };
}
