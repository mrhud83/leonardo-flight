// src/render/light.js — baked light (tools/light): bounced sunlight and the shade of the sky, held in bricks of probes near every surface, and in wide bricks for the air above.
// One 3D texture carries it all: each probe has six colours, the light on a small surface facing +x -x +y -y +z -z; the last slices say where each brick stands.
// The wide bricks come first, then the close ones in squares of 256 m, nearest to the eye first. A place without a brick keeps the light of the sky as before.
import * as THREE from 'three';
import { NX, NY, NZ, BN, fetchPiece } from './lightcodec.js';
const W = NX * 6;
export const LIGHT_UNIFORMS = () => ({ uBake: { value: null }, uBakeO: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uBakeD: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uBakeS: { value: new THREE.Vector4(1, 1, 1, 0) }, uBakeK: { value: 0 } });
const small = (n) => (n >>> 0) | (24 << 27);                                                    // a whole number below 512 as a packed colour channel

export function createLight({ renderer, uniforms, onReady = () => {} }) {
  let base = '', sets = null, square = 256, want = null, cur = null, next = null, worker = null, seq = 0, limit = Infinity, reach = Infinity, start = 320, dead = false; const U = uniforms, L = { time: null, ready: false, bytes: 0, active: true }, asked = new Map(), eye = new THREE.Vector3();
  const get = async (u, kind) => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r[kind](); };
  const piece = (url, at) => {
    if (worker === null) try { worker = new Worker(new URL('./lightcodec.js', import.meta.url), { type: 'module' }); worker.onmessage = ({ data: m }) => { const a = asked.get(m.id); asked.delete(m.id); if (a) m.error ? a.no(new Error(m.error)) : a.yes(m); }; worker.onerror = () => { worker = false; for (const a of asked.values()) fetchPiece(a.url, a.at).then(a.yes, a.no); asked.clear(); }; } catch { worker = false; }
    return worker ? new Promise((yes, no) => { const id = ++seq; asked.set(id, { yes, no, url, at }); worker.postMessage({ id, url, at }); }) : fetchPiece(url, at);
  };
  // most: bricks held at once (9.7 kB each on the card) · reach: metres round the eye that are fetched · start: metres that must be there before the light is switched on
  L.setBudget = (o) => { const was = limit; ({ most: limit = Infinity, reach = Infinity, start = 320 } = o); if (limit !== was && cur && sets) { next?.t.dispose(); next = make(want); } };
  L.open = async (dir) => {
    base = new URL(dir.endsWith('/') ? dir : dir + '/', document.baseURI).href; const p = await get(base + 'plan.json', 'json'); square = p.square; const S = [];
    for (const n of ['near', 'air']) { if (!p[n]) continue; const at = new Int16Array(await get(`${base}${n}.bricks`, 'arrayBuffer')), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < at.length; i++) { const k = i % 4; if (k < 3) { lo[k] = Math.min(lo[k], at[i]); hi[k] = Math.max(hi[k], at[i]); } }
      const s = { n, cell: p[n].cell, lo, dim: hi.map((v, k) => v - lo[k] + 1), pieces: [], from: S.length ? S[0].from + S[0].dim[0] * S[0].dim[1] * S[0].dim[2] : 0 }; let f = 0;
      for (const [k, c] of p[n].pieces) { const [i, j] = k.split('_').map(Number); s.pieces.push({ set: s, key: k, i, j, count: c, at: at.slice(f * 4, (f + c) * 4) }); f += c; } S.push(s); }
    if (dead) return L; sets = S; if (want) L.setTime(want); return L;
  };
  // one hour's light on the card
  function make(time) {
    const max = Math.min(2048, renderer.getContext().getParameter(0x8073)), all = sets.reduce((a, s) => a + s.pieces.reduce((b, p) => b + p.count, 0), 0), air = sets.find((s) => s.n === 'air')?.pieces[0]?.count ?? 0, total = Math.min(all, limit + air), cx = Math.min(Math.floor(max / W), 37), cy = Math.min(64, Math.ceil(total / cx)), w = cx * W, h = cy * NY, deep = Math.ceil(total / (cx * cy)) * NZ;
    const cells = sets.reduce((a, s) => Math.max(a, s.from + s.dim[0] * s.dim[1] * s.dim[2]), 0), rows = Math.ceil(cells / w), d = deep + Math.ceil(rows / h); if (d > max) throw new Error('too many bricks');
    const t = new THREE.Data3DTexture(null, w, h, d); t.format = THREE.RGBFormat; t.type = THREE.UnsignedInt5999Type; t.internalFormat = 'RGB9_E5'; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.unpackAlignment = 4; t.source.dataReady = false; t.needsUpdate = true; renderer.initTexture(t);      // room only; every brick is sent on its own
    return { time, t, w, h, d, cx, cy, deep, table: new Uint32Array(w * h * (d - deep)), rows, free: Array.from({ length: total }, (_, i) => total - 1 - i), state: new Map(), queue: [], busy: 0, on: false };
  }
  let pbo = null;      // bricks go through a buffer on the card: the driver need not wait for pictures that still read the texture
  const fill = (data) => { const gl = renderer.getContext(); pbo ??= gl.createBuffer(); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, pbo); gl.bufferData(gl.PIXEL_UNPACK_BUFFER, data, gl.STREAM_DRAW); };
  const empty = () => { const gl = renderer.getContext(); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); };
  function send(V, x, y, z, w, h, d, data) {
    const gl = renderer.getContext(), st = renderer.state, tex = renderer.properties.get(V.t).__webglTexture; st.activeTexture(gl.TEXTURE0); st.bindTexture(gl.TEXTURE_3D, tex); for (const [k, v] of [[gl.UNPACK_FLIP_Y_WEBGL, false], [gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false], [gl.UNPACK_ALIGNMENT, 4], [gl.UNPACK_ROW_LENGTH, 0], [gl.UNPACK_IMAGE_HEIGHT, 0], [gl.UNPACK_SKIP_PIXELS, 0], [gl.UNPACK_SKIP_ROWS, 0], [gl.UNPACK_SKIP_IMAGES, 0]]) st.pixelStorei ? st.pixelStorei(k, v) : gl.pixelStorei(k, v);
    gl.texSubImage3D(gl.TEXTURE_3D, 0, x, y, z, w, h, d, gl.RGB, gl.UNSIGNED_INT_5_9_9_9_REV, data);
  }
  const cellOf = (p, i) => { const s = p.set, a = p.at; return s.from + ((a[i * 4 + 2] - s.lo[2]) * s.dim[1] + a[i * 4 + 1] - s.lo[1]) * s.dim[0] + a[i * 4] - s.lo[0]; };
  // the list of bricks: only the rows from a to b
  function list(V, a = 0, b = V.rows - 1) { while (a <= b) { const k = Math.floor(a / V.h), y = a % V.h, n = Math.min(b - a + 1, V.h - y); send(V, 0, y, V.deep + k, V.w, n, 1, V.table.subarray(a * V.w, (a + n) * V.w)); a += n; } }
  const rowsOf = (V, p) => { let a = 1e9, b = -1; for (let i = 0; i < p.count; i++) { const y = Math.floor(cellOf(p, i) / V.w); a = Math.min(a, y); b = Math.max(b, y); } return [a, b]; };
  // sends up to `most` bricks of a piece; the piece counts once the last one is there. Returns how many went
  function put(V, job, most) {
    const { p, data } = job, S = V.state.get(p); if (!S.slots) S.slots = Array.from({ length: p.count }, () => V.free.pop()); const from = job.n, to = Math.min(p.count, from + most); fill(data.subarray(from * BN * 6, to * BN * 6));
    for (let i = from; i < to; i++) { const b = S.slots[i], X = b % V.cx, Y = Math.floor(b / V.cx) % V.cy, Z = Math.floor(b / V.cx / V.cy); send(V, X * W, Y * NY, Z * NZ, W, NY, NZ, (i - from) * BN * 24); } empty(); job.n = to;
    if (to === p.count) { S.slots.forEach((b, i) => { V.table[cellOf(p, i)] = small(b % V.cx + 1) | small(Math.floor(b / V.cx) % V.cy) << 9 | small(Math.floor(b / V.cx / V.cy)) << 18; }); list(V, ...rowsOf(V, p)); S.done = true; } return to - from;
  }
  function drop(V, p) { const S = V.state.get(p); if (S?.slots) { S.slots.forEach((b, i) => { V.free.push(b); V.table[cellOf(p, i)] = 0; }); if (S.done) list(V, ...rowsOf(V, p)); V.queue = V.queue.filter((x) => x.p !== p); } V.state.delete(p); }
  const far = (p) => p.set.n === 'air' ? -1 : Math.hypot(Math.max(0, Math.abs(eye.x - (p.i + .5) * square) - square / 2), Math.max(0, Math.abs(eye.z - (p.j + .5) * square) - square / 2));
  // which pieces should be here, nearest first
  function wish(V) { const l = sets.flatMap((s) => s.pieces).map((p) => [far(p), p]).filter(([d]) => d < reach).sort((a, b) => a[0] - b[0]), out = []; let room = V.free.length + [...V.state].reduce((a, [p, S]) => a + (S.slots ? p.count : 0), 0); for (const [d, p] of l) { if (p.count > room) break; room -= p.count; out.push([d, p]); } return out; }
  function feed(V, most) {
    const w = wish(V); if (V.state.size) { const keep = new Set(w.map((x) => x[1])); for (const p of [...V.state.keys()]) if (!keep.has(p) && V.state.get(p).slots && w.some(([, q]) => !V.state.has(q))) drop(V, p); }
    for (const [, p] of w) { if (V.busy >= 4) break; if (V.state.has(p)) continue; V.state.set(p, {}); V.busy++; piece(`${base}${V.time}/${p.key}.lgt`, p.at).then((m) => { L.bytes += m.bytes; V.queue.push({ p, data: m.data, n: 0 }); }, (e) => { V.state.get(p).done = true; if (!L.told) { L.told = true; console.warn('baked light', e.message); } }).finally(() => { V.busy--; }); }
    for (let n = 0; n < most && V.queue.length; ) { const o = V.queue[0], S = V.state.get(o.p); if (!S || (!S.slots && V.free.length < o.p.count)) { V.queue.shift(); V.state.delete(o.p); continue; } n += put(V, o, most - n); if (S.done) V.queue.shift(); }
    V.full = w.every(([, p]) => V.state.get(p)?.done); return V.full || w.every(([d, p]) => d > start || V.state.get(p)?.done);
  }
  function show(V) {
    const old = cur; cur = V; next = null; U.uBake.value = V.t; U.uBakeS.value.set(V.w, V.h, V.d, V.deep); for (let l = 0; l < 2; l++) { const s = sets[l]; if (s) { U.uBakeO.value[l].set(...s.lo, s.cell); U.uBakeD.value[l].set(...s.dim, s.from); } else U.uBakeO.value[l].set(0, 0, 0, 0); }
    old?.t.dispose(); L.time = V.time; L.ready = true; onReady(L);
  }
  L.setTime = (time) => { want = time; if (!sets || (next ?? cur)?.time === time) return; next?.t.dispose(); next = null; if (cur?.time === time) return; try { next = make(time); } catch (e) { console.warn('baked light', e.message); sets = null; } };
  // once a picture: 32 bricks of 9.7 kB at most, 64 while a new hour is being fetched. all: finish everything that has arrived
  L.update = (at, dt = 0, all = false) => { if (at) eye.copy(at); if (!sets) return; if (next) { if (feed(next, all ? 1e9 : 64)) show(next); } else if (cur) feed(cur, all ? 1e9 : 32); if (L.ready && U.uBakeK.value < 1) U.uBakeK.value = all || !(dt > 0) ? 1 : Math.min(1, U.uBakeK.value + dt / 1.5); };
  // least: only what must be there before the light is switched on
  L.wait = async (at, least) => { if (at) eye.copy(at); for (;;) { L.update(null, 0, true); if (!sets || (!next && cur && (least || (cur.full && !cur.queue.length))) || dead) break; await new Promise((k) => setTimeout(k, 15)); } };
  L.dispose = () => { dead = true; worker && worker.terminate(); cur?.t.dispose(); next?.t.dispose(); cur = next = sets = null; if (pbo) { renderer.getContext().deleteBuffer(pbo); pbo = null; } U.uBake.value = null; U.uBakeK.value = 0; L.active = L.ready = false; };
  return L;
}
