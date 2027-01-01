// src/render/look.js — the look of the camera in one place, as plain numbers: exposure, white balance and curve for each hour, and what the lens and the film add.
// The renderer reads it (sky.js, engine.js); anything else that makes pictures of the same city (path traced films) can import it and call develop() for the same colours.
export const LOOK = {
  // ev: stops from the standard exposure (see exposure()). wb: colour temperature the camera is set to, blue / tint: extra gain on blue / green. con: contrast, sat: colour.
  // shade: how much colour the dark parts keep (1 all), toe: 1 = shade leans from blue to neutral
  hours: {
    dawn:    { ev: -0.10, wb: 5000, blue: 1.10, con: 1.04, shade: 0.50, toe: 0.6 },
    morning: { ev: 0.30, wb: 5600, con: 1.10 },
    midday:  { ev: 1.15, wb: 6100, blue: 1.07, con: 1.15, sat: 1.04, shade: 0.5, toe: 0.3 },
    golden:  { ev: 0.20, wb: 5200, blue: 1.10, con: 1.08, shade: 0.7, toe: 0.45 },
    dusk:    { ev: -0.60, wb: 6000, blue: 0.90, tint: 1.055, sat: 0.95, con: 0.90 },
    night:   { ev: -1.60, wb: 4800, tint: 0.965, con: 0.94 },
  },
  // y = white * x^p / (x^p + half), p = contrast * con; above knee every further stop counts less, so sunlit walls keep their drawing; floor: the film base, never quite black
  curve: { contrast: 1.50, half: 0.41, white: 1.02, knee: 1.5, floor: 0.0025 },
  // Amounts of 0..1 round 1 = natural. glare: light of the sun spread inside the lens (needs the sun in the picture or just outside, and unhidden); star: streaks at the sun; ghosts: its pale images;
  // bloom: soft light round what is truly bright; grain; vignette; fringe: colour at the corners; soft: softer corners; halation: red glow of film at hard bright edges
  lens: {
    gopro: { glare: 1.25, star: 0.8, ghosts: 1.0, bloom: 1.2, grain: 0.85, vignette: 0.32, fringe: 1.0, soft: 1.0, halation: 0 },
    chase: { glare: 0.8, star: 0.6, ghosts: 0.5, bloom: 0.9, grain: 0.7, vignette: 0.20, fringe: 0.3, soft: 0.4, halation: 0 },
    film:  { glare: 1.0, star: 0.8, ghosts: 0.6, bloom: 1.0, grain: 0.85, vignette: 0.18, fringe: 0.25, soft: 0.5, halation: 0.5 },      // setFilm({ glare: .4, ... }) sets any of them for a shot; flat: true starts from 0
  },
  lamp: 0.35,      // light of one small flame at 1 m, in the units of the sky (the full moon gives about 0.06)
  meter: { up: 1.1, down: 0.9 },      // seconds the automatic exposure takes, into the dark and into the light
};
const Y = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
// colour of a black body as linear sRGB, green = 1
export function kelvin(k) { const t = k / 100, s = (x) => Math.pow(clamp(x, 0, 255) / 255, 2.2); const r = t <= 66 ? 255 : 329.7 * Math.pow(t - 60, -0.1332), g = t <= 66 ? 99.47 * Math.log(t) - 161.12 : 288.12 * Math.pow(t - 60, -0.0755), b = t >= 66 ? 255 : t <= 19 ? 0 : 138.52 * Math.log(t - 10) - 305.04; const c = [s(r), s(g), s(b)]; return c.map((x) => x / c[1]); }
// the white balance as gains on linear red, green, blue
export function gains(h) { const w = kelvin(h.wb ?? 6500), d = kelvin(6500), g = w.map((x, i) => d[i] / x); g[1] *= h.tint ?? 1; g[2] *= h.blue ?? 1; const l = Y(g); return g.map((x) => x / l); }
// Standard exposure: sky = light of the whole sky on flat ground, sun = light of the sun on a surface facing it (both linear rgb, any unit), sunY = height of the sun as sine. Multiply radiance by this and by 2^ev.
export const exposure = (sky, sun, sunY) => 1.2 * Math.PI / Math.max(1e-5, Y(sky) + Y(sun) * (0.25 + 0.45 * Math.max(0, sunY)));
// exposed linear sRGB -> display sRGB 0..1, the same sums as the shader in post.js (without the lens)
export function develop(rgb, hour = 'golden') {
  const h = typeof hour === 'string' ? LOOK.hours[hour] : hour, C = LOOK.curve, p = C.contrast * (h.con ?? 1), half = C.half * Math.pow(0.3, p - 1.5), f = (x) => { x = Math.max(x, 1e-7); x = Math.pow(x > C.knee ? C.knee + C.knee * Math.log(x / C.knee) : x, p); return C.white * x / (x + half); };
  const A = [0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104], B = [1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116], mul = (M, v) => [0, 1, 2].map((r) => M[r] * v[0] + M[3 + r] * v[1] + M[6 + r] * v[2]);
  const g = gains(h), v = rgb.map((x, i) => Math.max(0, x * g[i])), y0 = Math.max(Y(v), 1e-7), y = f(y0), a = mul(B, mul(A, v).map(f)), t = h.toe ?? 0, tint = [1 + 0.05 * t, 1, 1 - 0.17 * t], k = smooth(0.015, 0.10, y), sd = h.shade ?? 0.6;
  let c = v.map((x, i) => { const s = y * (1 + (x / y0 - 1) * sd) * tint[i]; return s + (a[i] - s) * k; }); const l = Y(c); c = c.map((x) => clamp(Math.max(0, l + (x - l) * (h.sat ?? 1)) * (1 - C.floor) + C.floor, 0, 1));
  return c.map((x) => x <= 0.0031308 ? x * 12.92 : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
}
