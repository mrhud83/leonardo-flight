// Everything the wall shader decides about one front before it looks at a single point, as plain numbers: for the exports (films, Unreal). Linear colours, metres. Written beside wall.js: change both or neither.
import { hash3, h01, houseOf, houseKind, paintKind, storeys } from './facade.js';
import { FLORENCE, houseTint } from './wall.js';
import { pentOf } from './kit.js';
const mix = (a, b, t) => a + (b - a) * t, FIN = ['plaster', 'stone_small', 'rubble', 'stone_below', 'rusticated', 'ashlar', 'brick', 'plaster'], SOUND = [6, 1, 0, 5, 7, 2, 3, 4], NEAREST = (x) => Math.max(0, Math.min(7, Math.trunc(x))), piece = (i) => `wall_${String(i).padStart(2, '0')}`;
// wall = { L, H, floors, seed, style, palette, jetty? }
export function houseLook(wall) {
  const { seed, H, style } = wall, { finish: row, standing, age } = houseOf(wall.palette), P = FLORENCE[row], fin = P.finish, b = (a, c) => { const h = hash3(seed, a, c); return (i) => h01(h, i); }, s = b(55, 1), f = b(91, 3), t = hash3((seed & 0xff7f) >>> 0, 77, 2), d = b(931, 2), e = b(932, 2), r = b(933, 2), k = houseKind(wall);
  const ruin = s(3) > .90, wear = ruin ? Math.max(P.wear, .75) : P.wear * .22, plaster = piece(SOUND[NEAREST(wear * 6.2)]), stone = piece(s(2) < .62 ? 9 : 10), split = fin === 3 || fin === 4 ? Math.min(4.4 + s(2) * .6, H * .42) : 0;      // height of the stone ground floor, 0 none
  const body = fin === 0 || fin === 7 ? [plaster, plaster] : fin === 1 ? [stone, stone] : fin === 2 ? ['wall_11', 'wall_11'] : fin === 3 ? [stone, plaster] : fin === 4 ? ['bossage', 'wall_13'] : fin === 5 ? ['wall_13', 'wall_13'] : ['wall_12', 'wall_12'], serena = h01(t, 2) < .28, paint = paintKind(wall);
  return { finish: FIN[fin], low: body[0], high: body[1], split, tint: houseTint(wall.palette, seed), standing, age, ruin, wear, seed,
    loss: ruin ? 'all over' : s(0) < .45 ? 'where water works' : 'none', lossShows: s(2) < .45 ? 'wall_13' : 'wall_10', plinth: f(0) < .55 ? { h: mix(.38, 1.0, f(1)), skin: f(2) < .40 ? 'wall_12' : f(2) < .75 ? 'wall_10' : 'wall_11', lime: [mix(.27, .36, f(3)), mix(.235, .32, f(3)), mix(.18, .25, f(3))] } : null,
    eavesRuns: { u: h01(t, 2) * 8, length: mix(.7, 1.7, h01(t, 3)), strength: mix(wall.style ? .35 : .7, 1, h01(t, 1)) * .8 }, oldPlaster: (fin === 1 || fin === 2) && s(0) < .70, trim: serena ? 'trim_serena' : 'trim_pietraforte', trimTint: serena ? [.225, .217, .198] : [.31, .245, .165], frame: ['cut stone', 'bricks', 'none', 'stone blocks', 'timber'][k.frame], storeys: storeys(style, seed), pent: pentOf(wall),
    paint: paint ? { kind: paint === 1 ? 'scratched' : 'painted', strength: mix(.42, .90, r(0)), band: mix(.34, .48, d(2)), blocks: e(3) < .72 ? mix(.78, 1.25, d(3)) : 0, dark: paint === 1 ? [.118, .108, .096] : e(0) < .6 ? [.265, .095, .058] : [.120, .155, .150], pale: paint === 1 ? houseTint(wall.palette, seed).map((v, j) => Math.max(v, [.36, .32, .245][j])) : [.465, .380, .225], eavesBand: e(1) <= .6, shield: (e(0) * 7) % 1 < .6 } : null };
}
// The 8 x 8 m pieces of photographed wall on a front, as pieceAt() and skinAt() in skin.glsl.js choose them: panels 6.7 m wide and 4.9 m high (the lowest 6.1 m), neighbours overlap by about 0.7 m along a ragged line.
// part 'low' or 'high' of houseLook. u = (x * flip) / 8 + du, v = (y - base) / 8; flip -1: the green channel stays, the red of the normal turns
export function wallPanels(wall, part = 'high', look = houseLook(wall)) {
  const name = look[part], sc = /^wall_(\d+)$/.exec(name); if (!sc) return []; const no = +sc[1], kind = no > 8 ? no : 0, seed = wall.seed, wear = look.wear, phase = h01(seed, 1) * 3, out = [];
  for (let j = 0; j === 0 || 1.2 + 4.9 * j < wall.H + .7; j++) for (let i = Math.floor(phase); i <= Math.floor(wall.L / 6.7 + phase) + 1; i++) { const h = hash3((i + 64) * 31 + j, seed, 71), q = Math.trunc(wear * 6.2 + (h01(h, 1) - .5) * (wear > .4 ? 5 : 3) + (j ? -1 : 0));
    out.push({ x0: (i - phase) * 6.7, y0: j ? 1.2 + 4.9 * j : 0, w: 6.7, h: j ? 4.9 : 6.1, scan: kind ? name : piece(SOUND[Math.max(0, Math.min(7, q))]), flip: h01(h, 0) < .5 ? -1 : 1, du: h01(h, 2) * 7.31 + h01(h, 3) * .37, base: j ? j * 4.9 + 1.2 - 3 : 0 }); }
  return out; }
