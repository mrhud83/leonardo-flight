// Bakes the bounced light and the shade of the sky for a whole city, or for a part of it, at every time of day, and writes what src/render/light.js reads.
//   PLAYWRIGHT=... node tools/light/run.mjs <city> [--box x0,z0,x1,z1] [--cell 4] [--rays 128] [--threads 2] [--part 512] [--fresh]
// Needs: g++ with C++20, Embree 4 (apt install libembree-dev, brew install embree), and once a browser for the sky (PLAYWRIGHT=path of the playwright package).
// The city is done in square parts so that memory stays the same however large it is. Finished parts are kept in data/<city>/light/parts: a stopped run goes on where it was,
// and after a change in one street only the parts that hold it need to be deleted. --fresh starts again. --box bakes only the parts it touches and joins them with those that are there.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url'; import os from 'node:os';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '../..'), A = process.argv.slice(2).flatMap((a) => /^--\w+=/.test(a) ? [a.slice(0, a.indexOf('=')), a.slice(a.indexOf('=') + 1)] : [a]), city = A[0]?.startsWith('--') ? 'florence' : A[0] ?? 'florence', opt = (n, d) => { const i = A.indexOf('--' + n); return i < 0 ? d : A[i + 1]; };
const cell = +opt('cell', 4), rays = opt('rays', '128'), threads = opt('threads', '2'), part = +opt('part', 512), out = path.join(root, 'data', city, 'light'), parts = path.join(out, 'parts'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'light-')), t0 = Date.now();
const say = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(0).padStart(5) + ' s', ...a), run = (c, a) => execFileSync(c, a, { stdio: ['ignore', 'pipe', 'inherit'], maxBuffer: 1 << 26 }).toString();
if (A.includes('--fresh')) fs.rmSync(parts, { recursive: true, force: true }); fs.mkdirSync(parts, { recursive: true });
const B = 8, wide = 16, BI = JSON.parse(fs.readFileSync(path.join(root, 'data', city, 'tiles/index.json'))); const box = opt('box', '').split(',').map(Number);
if (part % (B * wide) || part % (B * cell)) throw new Error(`--part must be a multiple of ${B * wide} and of ${B * cell}`);
const bin = path.join(tmp, 'bake'), inc = fs.existsSync('/opt/homebrew/include') ? ['-I/opt/homebrew/include', '-L/opt/homebrew/lib'] : []; run('g++', ['-O3', '-march=native', '-ffast-math', '-std=c++20', ...inc, '-o', bin, path.join(here, 'bake.cpp'), '-lembree4', '-lpthread']);
const skyFile = path.join(parts, 'sky.bin'); if (!fs.existsSync(skyFile)) { run('node', [path.join(here, 'sky.mjs'), parts]); say('sky of every time of day taken from src/render/sky.js'); }
// Close probes stand where the town is dense (or in the box that was asked for); wide ones also in a ring round it, for the first hills and the air. Beyond that the live sky is good enough.
const size = new Map(), id = (i, j) => i + '_' + j; for (const t of BI.tiles) { const k = id(Math.floor((t.i + .5) * BI.tile / part), Math.floor((t.j + .5) * BI.tile / part)); size.set(k, (size.get(k) ?? 0) + t.size); }
const J = new Map(), boxed = box.length === 4; if (boxed) { for (let j = Math.floor(box[1] / part); j * part < box[3]; j++) for (let i = Math.floor(box[0] / part); i * part < box[2]; i++) J.set(id(i, j), size.has(id(i, j)) ? 'near' : 'air'); }
else for (const [k, v] of size) if (v > 10000 * (part / 512) ** 2) { const [i, j] = k.split('_').map(Number); J.set(k, 'near'); for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) if (!J.has(id(i + a, j + b))) J.set(id(i + a, j + b), 'air'); }
say(`${J.size} parts of ${part} m, ${[...J.values()].filter((v) => v === 'near').length} of them with close probes`); let n = 0;
const mid = ([k]) => Math.hypot(...k.split('_').map((v) => (+v + .5) * part)), order = [...J].sort((a, b) => mid(a) - mid(b));      // the middle of the town first
for (const [k, kind] of order) { const [i, j] = k.split('_').map(Number); n++; const d = path.join(parts, k); if (fs.existsSync(path.join(d, 'done'))) continue; fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d); const b = [i * part, j * part, (i + 1) * part, (j + 1) * part], geo = path.join(tmp, 'geo'); fs.mkdirSync(geo, { recursive: true }); fs.copyFileSync(skyFile, path.join(geo, 'sky.bin'));
  run('node', [path.join(here, 'export.mjs'), city, geo, ...b.map(String), '600']); const grow = (s) => [b[0] - s + .01, b[1] - s + .01, b[2] + s - .01, b[3] + s - .01].map(String); let L = '';      // one brick more on every side: its probes agree with those of the next part
  if (kind === 'near') L = run(bin, [geo, d, String(cell), ...grow(B * cell), rays, threads]).trim().split('\n').pop(); L += ' | ' + run(bin, [geo, d, String(wide), ...grow(0), rays, threads, '1']).trim().split('\n').pop(); fs.writeFileSync(path.join(d, 'done'), ''); say(`part ${n} of ${J.size} (${k}): ${L}`); }
fs.rmSync(tmp, { recursive: true, force: true });
// ---- join
const P = fs.readdirSync(parts).filter((f) => fs.existsSync(path.join(parts, f, 'done')));
for (const name of ['near', 'air']) {
  const at = [], from = []; let head; for (const f of P) { if (!fs.existsSync(path.join(parts, f, name + '.json'))) continue; const [i, j] = f.split('_').map(Number), h = JSON.parse(fs.readFileSync(path.join(parts, f, name + '.json'))); if (head && (head.cell !== h.cell)) throw new Error(`${f} was baked with another cell size; run with --fresh`); head = h; const S = B * h.cell, r = fs.readFileSync(path.join(parts, f, name + '.bricks')), v = new Int16Array(r.buffer.slice(r.byteOffset, r.byteOffset + r.length));
    for (let k = 0; k < h.bricks; k++) if (Math.floor(v[k * 4] * S / part) === i && Math.floor(v[k * 4 + 2] * S / part) === j) { at.push(v[k * 4], v[k * 4 + 1], v[k * 4 + 2], 0); from.push([f, k]); } }
  if (!head) continue; const N = 9 * 5 * 9 * 24; fs.writeFileSync(path.join(out, name + '.bricks'), Buffer.from(Int16Array.from(at).buffer)); fs.writeFileSync(path.join(out, name + '.json'), JSON.stringify({ ...head, bricks: from.length }));
  for (const t of head.times) { const o = fs.openSync(path.join(out, `${name}.${t}.bin`), 'w'); let last = null, b; for (const [f, k] of from) { if (f !== last) { b = fs.readFileSync(path.join(parts, f, `${name}.${t}.bin`)); last = f; } fs.writeSync(o, b, k * N, N); } fs.closeSync(o); }
  say(`${name}: ${from.length} bricks, ${(from.length * N / 1e6).toFixed(1)} MB for each of ${head.times.length} times`);
}
