// node lod.mjs in.bin out.bin  : lighter copies that use a part of the same points, and an order that packs well (meshoptimizer, MIT)
// in: JSON line, then blocks. { n, m, targets: [[triangles, error], ...] } P f32 n*3, A f32 n*5 (normal, uv), I u32 m
import fs from 'node:fs'; const NPM = '/home/user/data/florence/npm/node_modules/meshoptimizer/'; const { MeshoptSimplifier: S } = await import(NPM + 'meshopt_simplifier.js'), { MeshoptEncoder: E } = await import(NPM + 'meshopt_encoder.js'); await S.ready; await E.ready; S.useExperimentalFeatures = true;
const b = fs.readFileSync(process.argv[2]), e = b.indexOf(10), h = JSON.parse(b.subarray(0, e)); let o = e + 1; const take = (T, n) => { const r = new T(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * 4)); o += n * 4; return r; };
const P = take(Float32Array, h.n * 3), A = take(Float32Array, h.n * 5), I = take(Uint32Array, h.m), out = [], head = [];
let cur = I; for (const [t, err] of h.targets) {
  let J = cur; if (t < cur.length / 3) { let r = S.simplifyWithAttributes(cur, P, 3, A, 5, [.35, .35, .35, .15, .15], null, t * 3, err, []); J = r[0]; if (J.length / 3 > t * 1.25) { r = S.simplifySloppy ? S.simplifySloppy(J, P, 3, null, t * 3, err * 2) : r; if (r[0].length) J = r[0]; } }
  const L = J.slice(), [remap, u] = E.reorderMesh(L, true, true), src = new Uint32Array(u); for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) src[remap[i]] = i; head.push({ u, m: L.length }); out.push(Buffer.from(src.buffer), Buffer.from(L.buffer, L.byteOffset, L.byteLength)); cur = J.length ? J : cur; }
fs.writeFileSync(process.argv[3], Buffer.concat([Buffer.from(JSON.stringify(head) + '\n'), ...out])); console.log(head.map((x) => x.m / 3).join(' '));
