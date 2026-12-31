// What the houses hide from an eye between them. The skyline of the roofs round the eye is worked out for each frame, and whatever stands wholly behind and below it (blocks of far
// trees, squares of ground) is left out. It only ever errs towards drawing: house plans are taken a little too small, roofs only as high as their eaves, the skyline at its lower neighbour.
import { KINDS } from './worker-geo.js';

const X0 = -1600, Z0 = -1280, N = 2048, C = 1.5, BINS = 720, RINGS = [60, 120, 240], STEP = 1.4;
export function createHorizon({ records, heightAt }) {
  let grid = null; const sky = RINGS.map(() => new Float32Array(BINS)), raw = RINGS.map(() => new Float32Array(BINS)), cos = new Float32Array(BINS), sin = new Float32Array(BINS), eye = { x: 0, y: 0, z: 0 }, H = { on: false, hidden: 0 };
  for (let b = 0; b < BINS; b++) { const a = (b + 0.5) / BINS * Math.PI * 2 - Math.PI; cos[b] = Math.cos(a); sin[b] = Math.sin(a); }
  function raster() { grid = new Uint8Array(N * N); for (const L of records.values()) for (const r of L) { const k = KINDS[r.kind]; if (r.gone || k === 'arch' || k === 'loggia') continue; const top = Math.max(1, Math.min(255, Math.floor((r.y + r.H - 35) * 2)));
    for (const c of r.cells) { let a = 1e9, b = 1e9, d = -1e9, e = -1e9; for (const p of c) { a = Math.min(a, p.x); b = Math.min(b, p.z); d = Math.max(d, p.x); e = Math.max(e, p.z); } const i0 = Math.max(0, Math.ceil((a - X0) / C - 0.5)), i1 = Math.min(N - 1, Math.floor((d - X0) / C - 0.5)), j0 = Math.max(0, Math.ceil((b - Z0) / C - 0.5)), j1 = Math.min(N - 1, Math.floor((e - Z0) / C - 0.5));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = X0 + (i + 0.5) * C, z = Z0 + (j + 0.5) * C; let ok = true; for (const p of c) if ((x - p.x) * p.mx + (z - p.z) * p.mz < (p.t === 2 ? 0 : 0.4)) { ok = false; break; } const q = j * N + i; if (ok && grid[q] < top) grid[q] = top; } } } }
  H.prepare = raster;
  // once a frame; off as soon as the eye is above the roofs or outside the town
  H.look = (p) => { H.on = false; H.hidden = 0; if (!(p.x > X0 + 250 && p.x < X0 + N * C - 250 && p.z > Z0 + 250 && p.z < Z0 + N * C - 250)) return; if (p.y - heightAt(p.x, p.z) > 26) return; if (!grid) raster(); eye.x = p.x; eye.y = p.y; eye.z = p.z; H.on = true;
    for (let b = 0; b < BINS; b++) { let m = -9, k = 0; const dx = cos[b] * STEP, dz = sin[b] * STEP; let x = (p.x - X0) / C, z = (p.z - Z0) / C, d = 0; for (; k < 3; k++) { while (d < RINGS[k]) { d += STEP; x += dx / C; z += dz / C; const g = grid[(z | 0) * N + (x | 0)]; if (g) { const s = (g * 0.5 + 35 - p.y) / d; if (s > m) m = s; } } raw[k][b] = m; } }
    for (let k = 0; k < 3; k++) for (let b = 0; b < BINS; b++) sky[k][b] = Math.min(raw[k][b], raw[k][(b + 1) % BINS], raw[k][(b + BINS - 1) % BINS]); };
  // is the upright box wholly behind the skyline?
  H.hides = (x0, z0, x1, z1, top) => { if (!H.on) return false; const dx = Math.max(x0 - eye.x, 0, eye.x - x1), dz = Math.max(z0 - eye.z, 0, eye.z - z1), near = Math.hypot(dx, dz); if (near < RINGS[0]) return false; const far = Math.hypot(Math.max(eye.x - x0, x1 - eye.x), Math.max(eye.z - z0, z1 - eye.z)), S = sky[near >= RINGS[2] ? 2 : near >= RINGS[1] ? 1 : 0], s = (top - eye.y) / (top > eye.y ? near : far) + 0.012;
    const mid = Math.atan2((z0 + z1) / 2 - eye.z, (x0 + x1) / 2 - eye.x); let a = 0, b = 0; for (const x of [x0, x1]) for (const z of [z0, z1]) { let q = Math.atan2(z - eye.z, x - eye.x) - mid; if (q > Math.PI) q -= Math.PI * 2; else if (q < -Math.PI) q += Math.PI * 2; a = Math.min(a, q); b = Math.max(b, q); }
    const u = Math.floor((mid + a + Math.PI) / (Math.PI * 2) * BINS), v = Math.floor((mid + b + Math.PI) / (Math.PI * 2) * BINS); for (let i = u; i <= v; i++) if (S[((i % BINS) + BINS) % BINS] <= s) return false; H.hidden++; return true; };
  return H;
}
