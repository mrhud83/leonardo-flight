// Windows, doors, shutters and awnings of one house, worked out beside the picture loop. Workers know no import map, so the name 'three' is put in by hand.
import { bend } from '../worker-geo.js';
const here = (f) => new URL(f, import.meta.url).href;
const kit = (async () => { const t = (await (await fetch(here('./kit.js'))).text()).replace("from 'three'", `from '${here('../../../vendor/three.module.js')}'`).replace(/from '(\.\/[^']+)'/g, (m, f) => `from '${here(f)}'`), u = URL.createObjectURL(new Blob([t], { type: 'text/javascript' })); const m = await import(u); URL.revokeObjectURL(u); return m; })();
const A = [0, 0, 0];
self.onmessage = async ({ data: { id, walls, vis } }) => { try { const { facadeShapes, matrixOf } = await kit; for (const w of walls) w.matrix = matrixOf(w.matrix); const s = facadeShapes(walls, (n) => vis[n]), T = [];
  for (const k in s) { const b = s[k], a = b.p; for (let i = 0; i < a.length; i += 3) { bend(a[i], a[i + 1], a[i + 2], A); a[i] += A[0]; a[i + 1] += A[1]; a[i + 2] += A[2]; } for (const q in b) if (b[q]) T.push(b[q].buffer); }      // joinery follows the crooked walls it belongs to
  self.postMessage({ id, s }, T); } catch (e) { self.postMessage({ id, error: String(e.stack || e) }); } };
