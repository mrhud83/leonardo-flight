// src/render/light.js — baked light (tools/light): bounced sunlight and the shade of the sky, held in bricks of probes near every surface, and in wide bricks for the air above.
// One 3D texture carries it all: each probe has six colours, the light on a small surface facing +x -x +y -y +z -z; the last slices say where each brick stands.
import * as THREE from 'three';
const BX = 8, BY = 4, BZ = 8, NX = BX + 1, NY = BY + 1, NZ = BZ + 1, BN = NX * NY * NZ, W = NX * 6;
export const LIGHT_UNIFORMS = () => ({ uBake: { value: null }, uBakeO: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uBakeD: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uBakeS: { value: new THREE.Vector4(1, 1, 1, 0) } });
const small = (n) => (n >>> 0) | (24 << 27);                                                    // a whole number below 512 as a packed colour channel

export function createLight({ renderer, uniforms, onReady = () => {} }) {
  const get = async (u, kind) => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r[kind](); };
  let base = '', sets = null, plan = null, want = null, job = null; const U = uniforms, L = { time: null, ready: false, bytes: 0, active: false };
  // the city's list of bricks: which exist and where they go in the texture
  L.open = async (dir) => {
    base = dir.endsWith('/') ? dir : dir + '/'; sets = []; for (const n of ['near', 'air']) try { const j = await get(`${base}${n}.json`, 'json'); sets.push({ n, ...j, at: new Int16Array(await get(`${base}${n}.bricks`, 'arrayBuffer')) }); } catch (e) { if (n === 'near') { sets = null; throw e; } }
    const max = Math.min(2048, renderer.capabilities.max3DTextureSize ?? renderer.getContext().getParameter(0x8073)), total = sets.reduce((a, s) => a + s.bricks, 0), cx = Math.min(Math.floor(max / W), 37), cy = Math.min(64, Math.ceil(total / cx)), w = cx * W, h = cy * NY; let deep = Math.ceil(total / (cx * cy)) * NZ, first = deep, cells = 0;
    for (const s of sets) { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < s.bricks; i++) for (let k = 0; k < 3; k++) { const v = s.at[i * 4 + k]; lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); } s.lo = lo; s.dim = hi.map((v, k) => v - lo[k] + 1); s.from = cells; cells += s.dim[0] * s.dim[1] * s.dim[2]; }
    const d = deep + Math.ceil(cells / (w * h)); if (d > max) throw new Error('baked light: too many bricks'); const data = new Uint32Array(w * h * d); let b = 0;
    for (const s of sets) { s.first = b; for (let i = 0; i < s.bricks; i++, b++) { const x = s.at[i * 4] - s.lo[0], y = s.at[i * 4 + 1] - s.lo[1], z = s.at[i * 4 + 2] - s.lo[2]; data[first * w * h + s.from + (z * s.dim[1] + y) * s.dim[0] + x] = small(b % cx + 1) | small(Math.floor(b / cx) % cy) << 9 | small(Math.floor(b / cx / cy)) << 18; } }
    plan = { cx, cy, w, h, d, first, data }; if (want) await L.setTime(want); return L;
  };
  L.setTime = (time) => {
    want = time; if (!plan || L.time === time && L.ready) return job ?? Promise.resolve(); const P = plan;
    return job = (async () => {
      const parts = await Promise.all(sets.map((s) => get(`${base}${s.n}.${time}.bin`, 'arrayBuffer'))); if (want !== time || plan !== P) return job; const { cx, cy, w, h, data } = P; L.bytes = 0;
      sets.forEach((s, si) => { const src = new Uint32Array(parts[si]); L.bytes += parts[si].byteLength; for (let i = 0; i < s.bricks; i++) { const b = s.first + i, X = b % cx * W, Y = Math.floor(b / cx) % cy * NY, Z = Math.floor(b / cx / cy) * NZ; for (let k = 0; k < 6; k++) for (let z = 0; z < NZ; z++) for (let y = 0; y < NY; y++) { const o = (i * 6 + k) * BN + (z * NY + y) * NX; data.set(src.subarray(o, o + NX), ((Z + z) * h + Y + y) * w + X + k * NX); } } });
      const old = U.uBake.value, t = new THREE.Data3DTexture(data, w, h, P.d); t.format = THREE.RGBFormat; t.type = THREE.UnsignedInt5999Type; t.internalFormat = 'RGB9_E5'; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.unpackAlignment = 4; t.needsUpdate = true;
      U.uBake.value = t; U.uBakeS.value.set(w, h, P.d, P.first); for (let l = 0; l < 2; l++) { const s = sets[l]; if (s) { U.uBakeO.value[l].set(...s.lo, s.cell); U.uBakeD.value[l].set(...s.dim, s.from); } else U.uBakeO.value[l].set(0, 0, 0, 0); }
      old?.dispose(); L.time = time; L.ready = true; if (!L.active) { L.active = true; } onReady(L);
    })().catch((e) => { console.warn('baked light', e.message); });
  };
  L.wait = async () => { let j; while (job !== j) { j = job; await j; } };
  L.dispose = () => { U.uBake.value?.dispose(); U.uBake.value = null; L.active = L.ready = false; plan = sets = null; };
  return L;
}
