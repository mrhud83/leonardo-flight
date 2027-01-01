// Facade layout shared by three readers: this function (instanced near windows, colliders), and `facadeGLSL` (the wall shader at
// mid and far distance). Same integers in, same windows out. Metres. u runs along the wall from its LEFT end seen from outside,
// v runs up from the wall's own ground line.
//
// wall = { L: length, H: height from ground line to eaves, floors: 1..15, seed: 0..65535 integer, style: row of STYLES }

// name, bay pitch, window w, h, ground-floor share, top-floor share, sill above floor, trim width, blank chance, shutter chance, round head, ground kind
// ground kind: 0 windows and one door, 1 shop arches, 2 small high openings only. shop: chance that a ground-floor bay of kind 1 is a shop, .55 when left out
export const STYLES = [
  { id: 'blank',        pitch: 0,   w: 0,    h: 0,    ground: 1,    top: 1,    sill: 0,    trim: 0,    blank: 1,    shut: 0,    arch: 0, gkind: 0 },
  { id: 'house_fi',     pitch: 2.2, w: 1.10, h: 2.05, ground: 1.2,  top: 0.82, sill: 0.80, trim: 0.13, blank: 0.01, shut: 0, arch: 0, gkind: 1 },
  { id: 'palazzo_fi',   pitch: 4.2, w: 1.35, h: 2.35, ground: 1.4,  top: 0.8,  sill: 1.0,  trim: 0.42, blank: 0.02, shut: 0.35, arch: 1, gkind: 2 },
  { id: 'house_rome',   pitch: 3.0, w: 1.05, h: 1.9,  ground: 1.25, top: 0.85, sill: 0.9,  trim: 0.17, blank: 0.08, shut: 0.92, arch: 0, gkind: 1 },
  { id: 'palazzo_rome', pitch: 3.9, w: 1.35, h: 2.45, ground: 1.35, top: 0.72, sill: 1.0,  trim: 0.3,  blank: 0.02, shut: 0.45, arch: 0, gkind: 2 },
  { id: 'house_venice',  pitch: 3.6, w: 0.95, h: 1.5,  ground: 1.1,  top: 0.95, sill: 0.9,  trim: 0.0,  blank: 0.22, shut: 0.85, arch: 0, gkind: 0 },
  { id: 'rural',        pitch: 4.0, w: 0.85, h: 1.15, ground: 1.1,  top: 0.85, sill: 1.0,  trim: 0.1,  blank: 0.03, shut: 0.8,  arch: 0, gkind: 0 },
  { id: 'church',       pitch: 6.5, w: 1.2,  h: 3.2,  ground: 1.6,  top: 0.7,  sill: 2.6,  trim: 0.2,  blank: 0.15, shut: 0.0,  arch: 1, gkind: 2 },
  // the house of row 1 once more, in a trading street and in a back lane (shares estimated after docs/STREET_LIFE.md)
  { id: 'bottega_fi',   pitch: 2.2, w: 1.10, h: 2.05, ground: 1.2,  top: 0.82, sill: 0.80, trim: 0.13, blank: 0.01, shut: 0, arch: 0, gkind: 1, shop: 0.88 },
  { id: 'vicolo_fi',    pitch: 2.5, w: 1.00, h: 1.90, ground: 1.2,  top: 0.82, sill: 0.85, trim: 0.13, blank: 0.02, shut: 0, arch: 0, gkind: 1, shop: 0.12 },
];
const SHOP = (s) => s.shop ?? 0.55;
export const STYLE_ID = Object.fromEntries(STYLES.map((s, i) => [s.id, i]));

// 32-bit integer hash, same in GLSL (uint maths)
export function hash3(a, b, c) {
  let h = (Math.imul(a, 0x9E3779B1) ^ Math.imul(b + 0x7F4A7C15, 0x85EBCA6B) ^ Math.imul(c + 0x165667B1, 0xC2B2AE35)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D) >>> 0; h = Math.imul(h ^ (h >>> 12), 0x297A2D39) >>> 0; return (h ^ (h >>> 15)) >>> 0;
}
const mixN = (a, b, t) => a + (b - a) * t;
export const h01 = (h, byte) => ((h >>> (byte * 8)) & 255) / 255;

export function bayCount(L, style) { const s = STYLES[style]; return s.pitch > 0 && L >= s.w + 1.1 ? Math.max(1, Math.floor((L - 0.6) / s.pitch + 0.5)) : 0; }
export function defaultFloors(H, style) { const s = STYLES[style]; return Math.max(1, Math.min(15, Math.round(H / (style === 2 || style === 4 ? 4.6 : 3.35)))); }

// how tall the ground floor and the top floor are, in ordinary storeys: every house has its own, a shop below or a low attic above
export function storeys(style, seed) { const s = STYLES[style]; if (seed === undefined) return [s.ground, s.top]; const h = hash3(seed, 913, 5), old = s.arch === 0; return [s.ground * mixN(old ? .90 : .95, old ? 1.32 : 1.12, h01(h, 0)), s.top * mixN(old ? .68 : .85, 1.06, h01(h, 1))]; }
// floor f of F: [bottom, height]. The seed of the wall belongs to it
export function floorSpan(H, F, f, style, seed) {
  if (F <= 1) return [0, H];
  const [g, t] = storeys(style, seed), unit = H / (g + t + (F - 2));
  if (f === 0) return [0, g * unit];
  if (f === F - 1) return [H - t * unit, t * unit];
  return [(g + f - 1) * unit, unit];
}
// What the city's data say about a house, in the upper half of the palette byte: standing 0 poor, 1 ordinary, 2 well-off, 3 great or a cut-down tower; age 0 before about 1330,
// 1 14th century, 2 15th century, 3 new or redone lately. A wall that says nothing is an ordinary house of the 14th century.
export const houseOf = (palette) => palette === undefined ? { finish: 0, standing: 1, age: 1 } : { finish: palette & 15, standing: (palette >> 4) & 3, age: (palette >> 6) & 3 };
const ROUGH = [1, .72, .30, .15], STONY = [7, 9, 10, 11];      // how far windows stray from row and axis
// how the openings of one house are made: frame 0 of cut stone standing proud, 1 an arch of bricks, 2 nothing but the plaster, 3 an arch of stone blocks flush with the wall, 4 timber. door, head: rise of the arch as a part of its width, 0 straight, .5 round
export function houseKind(wall) { const { seed, style } = wall, { finish, standing, age } = houseOf(wall.palette); if (STYLES[style].arch) return { frame: 0, door: .5, standing, age, hh: 0 };
  const g = hash3(seed, 917, 2), q = h01(g, 0); let frame = age === 3 ? 0 : age === 2 ? (q < .6 ? 0 : q < .8 ? 1 : 3) : age === 1 ? (q < .12 ? 0 : q < .5 ? 3 : q < .82 ? 1 : 2) : q < .35 ? 3 : q < .65 ? 1 : 2;
  if (standing === 0 && frame === 0) frame = 1; if (STONY.includes(finish) && frame) frame = 3; if (finish === 12 && frame) frame = 1;
  const d = h01(g, 1), lim = [.70, .60, .45, .20][age]; return { frame, door: d < lim ? .5 : d < lim + .2 ? .17 : 0, standing, age, hh: hash3(seed, 916, 1) }; }
// scratched (1) or painted (2) front, 0 none. finish of the palette row: plaster 0, stone below 3, sgraffito 7. About one front in fifteen on the main streets (estimate)
const LIMED = [0, 1, 2, 3, 4, 5, 6, 8, 13, 14, 15];
export function paintKind(wall) { const { seed, style } = wall, { finish, standing, age } = houseOf(wall.palette); if (!style || style === 7 || !LIMED.includes(finish)) return 0; const h = hash3(seed, 931, 2), ch = (finish === 14 ? 2 : [0, .015, .115, .09][standing]) * (age === 0 ? .3 : 1); return h01(h, 0) < ch ? (h01(h, 1) < .72 ? 1 : 2) : 0; }
// a moulding that runs along the front at floor f (1 and up): null or { y, h, out, plaster }. Palaces have one under every row of sills, houses of the 15th century often, old ones seldom (shares estimated)
const MOULD = [0, .14, .62, .42];
export function stringCourse(wall, f) {
  const { H, floors: F, seed, style } = wall, s = STYLES[style]; if (f < 1 || f >= F || !s.pitch || style === 7) return null; const [fy, fh] = floorSpan(H, F, f, style, seed); if (style === 2 || style === 4) return { y: fy + .65, h: .20, out: .085, plaster: false };
  const h = hash3(seed, 914, 3), a = h01(h, 0), all = h01(h, 1) < .4; if (a >= MOULD[houseOf(wall.palette).age] || (f > 1 && !all)) return null; const t = mixN(.08, .15, h01(h, 2)), out = mixN(.045, .085, h01(h, 3)), plaster = h01(h, 2) * 7 % 1 < .45;
  return { y: fy - t * .5, h: t, out, plaster };
}
// a top floor left open behind timber posts, for drying cloth and wool: height of its rail, or 0
export function gallery(wall) { const { H, floors: F, seed, style } = wall; if (F < 3 || style === 7 || !STYLES[style].pitch) return 0; const k = houseKind(wall); if (STYLES[style].arch || h01(k.hh, 3) >= [.20, .17, .09, .0][k.standing]) return 0; const fh = floorSpan(H, F, F - 1, style, seed)[1]; return fh > 2.1 ? .85 : 0; }

// one opening, or null. kind: 'window' | 'door' | 'shop' | 'vent' (small, high up, barred). arch: rise of the head as a part of its width, 0 straight, .17 flat arch, .5 round.
// fill of a window (shares estimated, see docs/HISTORY.md): 0 open and dark, 1 one inside board shut, 2 inside boards shut, 3 oiled linen (glass in some palaces), 4 linen torn or swung in, 5 linen with one flap propped out, 6 boards outside.
// shutter, only with fill 6: 1 one leaf hanging open, 2 a flap hinged at the top and propped out, 3 shut. tone >= .62: one can look in.
const BLANK = [.07, .04, .02, .01], COLUMN = [.05, .03, .01, .01], FILL = [[.32, .54, .69, .76, .88, .90], [.22, .40, .52, .74, .87, .92], [.15, .30, .40, .76, .88, .94], [.18, .33, .43, .80, .90, .94]];
export function opening(wall, bay, floor) {
  const { L, H, floors: F, seed, style } = wall, s = STYLES[style], n = bayCount(L, style); if (!n || bay < 0 || bay >= n) return null;
  const h = hash3(seed, bay, floor), p = L / n, [fy, fh] = floorSpan(H, F, floor, style, seed), cx = (bay + 0.5) * p, old = s.arch === 0, K = houseKind(wall), I = old ? ROUGH[K.age] : 0, m = hash3(seed, bay, floor + 200), trim = K.frame === 0 ? s.trim : 0;
  const base = { shutter: 0, fill: 0, lit: 0, tone: h01(h, 2), frame: K.frame, trim, sill: 0 };
  if (floor === 0 && F > 1) {
    const door = hash3(seed, 911, 7) % n;
    if (bay === door) return { ...base, kind: 'door', x: cx, y: 0, w: Math.min(s.arch ? 1.9 : mixN(1.0, 1.35, h01(m, 0)), p - 0.7), h: Math.min(fh - 0.45, s.arch ? 3.3 : mixN(2.15, 2.6, h01(m, 1))), arch: K.door };
    if (s.gkind === 1) { if (h01(h, 0) < SHOP(s)) return { ...base, kind: 'shop', x: cx, y: 0, w: Math.min(mixN(1.85, 2.7, h01(m, 0)), p - 0.42), h: Math.min(fh - 0.4, mixN(2.5, 2.95, h01(m, 1))), arch: h01(h, 1) < [.55, .5, .4, .25][K.age] ? .5 : h01(h, 1) < .72 ? .17 : 0, lit: h01(h, 3) };
      const w = Math.min(mixN(.42, .85, h01(m, 0)), p - .6), vh = mixN(.45, .85, h01(m, 1)); if (h01(m, 2) < .34) return null; return { ...base, kind: 'vent', x: cx + (h01(m, 3) - .5) * (p - w - .5) * .6, y: Math.max(1.2, Math.min(fh - vh - .45, mixN(1.45, 2.1, h01(h, 1)))), w, h: vh, arch: 0, lit: h01(h, 3) }; }
    if (s.gkind === 2) return { ...base, kind: 'vent', x: cx, y: Math.max(1.6, fh - 1.75), w: Math.min(1.0, s.w), h: 0.95, arch: 0, lit: h01(h, 3) };
  }
  const k = hash3(seed, bay, floor + 64), a = hash3(seed, bay, 64), l = hash3(seed, 0, floor + 64), v = hash3(seed, 912, 9), top = floor === F - 1 && F > 2, e = hash3(seed, bay, floor + 300), rail = top ? gallery(wall) : 0; let c = h01(e, 0), fill;
  const T = FILL[K.standing]; fill = c < T[0] ? 0 : c < T[1] ? 1 : c < T[2] ? 2 : c < T[3] ? 3 : c < T[4] ? 4 : c < T[5] ? 5 : 6;
  const shutter = fill < 6 ? 0 : h01(e, 1) < .45 ? 1 : h01(e, 1) < .78 ? 2 : 3, tone = fill < 2 ? .62 + .38 * h01(h, 2) : .61 * h01(h, 2), W = { ...base, kind: 'window', shutter, fill, lit: h01(h, 3), tone, arch: s.arch ? .5 : 0 };
  if (rail) return { ...W, x: cx, y: fy + rail, w: p - .17, h: fh - rail - .30, arch: 0, shutter: 0, fill: 0, tone: .62 + .38 * h01(h, 2), frame: 4, trim: 0, gallery: 1 };
  if (old && floor > 0 && n > 2 && h01(K.hh, 0) < .36 && bay === (h01(K.hh, 1) < .5 ? 0 : n - 1)) { const w = mixN(.30, .50, h01(K.hh, 2)), wh = Math.min(fh * .6, mixN(.50, .90, h01(v, 0))); return { ...W, x: cx, y: fy + Math.min(fh - wh - .25, fh * mixN(.12, .62, h01(v, 1))), w, h: wh, arch: 0, shutter: 0, fill: fill > 4 ? 0 : fill, tone: fill > 4 ? .8 : tone, trim: 0, frame: K.frame === 0 ? 2 : K.frame, small: 1 }; }      // lights of the stairs, half a floor out of step
  if (h01(h, 0) < s.blank + (old ? BLANK[K.age] : 0) || (old && n > 2 && h01(a, 1) < COLUMN[K.age])) return null;      // some of these were walled up: the wall shader draws them
  let wh = s.h, y = fy + s.sill; if (top) wh *= old ? mixN(.45, .80, h01(l, 2)) : 0.72;
  const room = fh - s.sill - 0.4; if (room < wh) { const cut = wh - room; y -= Math.min(cut * 0.5, s.sill * 0.4); wh = Math.min(wh, fy + fh - 0.35 - y); }
  const odd = old && h01(m, 0) < [.07, .05, .02, .02][K.age]; let ww = Math.min(s.w, p - 0.5), dx = 0, arch = s.arch ? .5 : 0;
  if (old) { ww *= mixN(.86, 1.10, h01(v, 2)) * mixN(1 - .15 * I, 1 + .08 * I, h01(k, 2)); wh *= mixN(.90, 1.05, h01(l, 3)) * mixN(1 - .15 * I, 1 + .03 * I, h01(k, 3)); if (odd) { ww *= .62; wh *= .52; } y += (h01(l, 1) - .35) * .22 + (h01(k, 1) - .42) * .50 * I + (odd ? .3 : 0);
    ww = Math.max(.34, Math.min(ww, p - .5)); const hd = h01(l, 0), lim = [.35, .58, .74, .30][K.age]; arch = odd ? 0 : hd < lim ? .5 : hd < lim + .16 ? .17 : 0; if (!odd && h01(m, 1) < .16 * I) arch = arch ? 0 : .5; y = Math.max(fy + .30, Math.min(y, fy + fh - .28 - wh)); const go = Math.max(0, (p - ww) * .5 - trim - .16); dx = Math.max(-go, Math.min(go, (h01(a, 0) - .5) * 1.3 * (.25 + .75 * I) + (h01(k, 0) - .5) * 1.0 * I)); }
  if (wh < 0.45) return null;
  return { ...W, x: cx + dx, y, w: ww, h: wh, arch, trim: odd ? 0 : trim, frame: odd && K.frame === 0 ? 2 : K.frame, sill: h01(m, 2) < (K.frame === 0 ? .85 : [.25, .40, .7, .8][K.age]) ? 1 : h01(m, 2) > .93 ? 0 : 2 };
}
export function facadeLayout(wall) {
  const out = [], n = bayCount(wall.L, wall.style);
  for (let f = 0; f < wall.floors; f++) for (let b = 0; b < n; b++) { const o = opening(wall, b, f); if (o) out.push({ ...o, bay: b, floor: f }); }
  return out;
}

const F1 = x => { const t = String(+x); return /[.e]/.test(t) ? t : t + '.0'; };
export const facadeGLSL = /* glsl */`
uint fHash(uint a, uint b, uint c){ uint h=(a*0x9E3779B1u)^((b+0x7F4A7C15u)*0x85EBCA6Bu)^((c+0x165667B1u)*0xC2B2AE35u);
  h=(h^(h>>15))*0x2C1B3C6Du; h=(h^(h>>12))*0x297A2D39u; return h^(h>>15); }
float fByte(uint h,int b){ return float((h>>uint(b*8))&255u)/255.0; }
const vec4 FS_A[${STYLES.length}]=vec4[](${STYLES.map(s => `vec4(${[s.pitch, s.w, s.h, s.sill].map(F1)})`).join(',')});
const vec4 FS_B[${STYLES.length}]=vec4[](${STYLES.map(s => `vec4(${[s.ground, s.top, s.trim, s.blank].map(F1)})`).join(',')});
const vec4 FS_C[${STYLES.length}]=vec4[](${STYLES.map(s => `vec4(${[s.shut, s.arch, s.gkind, SHOP(s)].map(F1)})`).join(',')});
struct Opening { float kind; vec4 rect; float arch; float shutter; float lit; float tone; float trim; uint h; float fill; float frame; float sill; float gal; };   // rect: centre x, bottom y, w, h. kind 0 none 1 window 2 door 3 shop 4 vent 5 walled up. The rest as in opening() above
const vec4 FH_ROUGH=vec4(1.0,0.72,0.30,0.15), FH_BLANK=vec4(0.07,0.04,0.02,0.01), FH_COL=vec4(0.05,0.03,0.01,0.01), FH_MOULD=vec4(0.0,0.14,0.62,0.42), FH_GAL=vec4(0.20,0.17,0.09,0.0);
const vec4 FH_F0=vec4(0.32,0.22,0.15,0.18), FH_F1=vec4(0.54,0.40,0.30,0.33), FH_F2=vec4(0.69,0.52,0.40,0.43), FH_F3=vec4(0.76,0.74,0.76,0.80), FH_F4=vec4(0.88,0.87,0.88,0.90), FH_F5=vec4(0.90,0.92,0.94,0.94);
Opening facadeAt(vec2 uv, float L, float H, int F, uint seed, int style, int val){
  Opening o; o.kind=0.0; o.rect=vec4(0.0); o.arch=0.0; o.shutter=0.0; o.lit=0.0; o.tone=0.0; o.trim=0.0; o.h=0u; o.fill=0.0; o.frame=0.0; o.sill=0.0; o.gal=0.0;
  vec4 A=FS_A[style]; vec4 B=FS_B[style]; vec4 C=FS_C[style]; if(A.x<=0.0||L<A.y+1.1||uv.y<0.0||uv.y>H) return o;
  int n=max(1,int(floor((L-0.6)/A.x+0.5))); float p=L/float(n); int bay=clamp(int(floor(uv.x/p)),0,n-1); bool old=C.y<0.5; int stand=(val>>4)&3; int age=(val>>6)&3; int fin=val&15; float I=old?FH_ROUGH[age]:0.0;
  { uint hs=fHash(seed,913u,5u); B.x*=mix(old?0.90:0.95,old?1.32:1.12,fByte(hs,0)); B.y*=mix(old?0.68:0.85,1.06,fByte(hs,1)); }
  float unit=H/(B.x+B.y+float(max(F-2,0))); int fl=0; float fy=0.0; float fh=H;
  if(F>1){ if(uv.y<B.x*unit){ fh=B.x*unit; } else if(uv.y>=H-B.y*unit){ fl=F-1; fh=B.y*unit; fy=H-fh; } else { fl=clamp(1+int(floor((uv.y-B.x*unit)/unit)),1,F-2); fy=(B.x+float(fl-1))*unit; fh=unit; } }
  float frame=0.0; float door=0.5; uint hh=0u;
  if(old){ uint hg=fHash(seed,917u,2u); float q=fByte(hg,0); frame=age==3?0.0:age==2?(q<0.6?0.0:q<0.8?1.0:3.0):age==1?(q<0.12?0.0:q<0.5?3.0:q<0.82?1.0:2.0):(q<0.35?3.0:q<0.65?1.0:2.0); if(stand==0&&frame<0.5) frame=1.0; if((fin==7||fin==9||fin==10||fin==11)&&frame>0.5) frame=3.0; if(fin==12&&frame>0.5) frame=1.0;
    float d=fByte(hg,1); float lim=age==0?0.70:age==1?0.60:age==2?0.45:0.20; door=d<lim?0.5:d<lim+0.2?0.17:0.0; hh=fHash(seed,916u,1u); }
  uint h=fHash(seed,uint(bay),uint(fl)); uint m=fHash(seed,uint(bay),uint(fl)+200u); float cx=(float(bay)+0.5)*p; o.h=h; o.tone=fByte(h,2); o.lit=fByte(h,3); o.frame=frame; o.trim=frame<0.5?B.z:0.0;
  if(fl==0&&F>1){ int dr=int(fHash(seed,911u,7u)%uint(n));
    if(bay==dr){ o.kind=2.0; o.lit=0.0; o.arch=door; o.rect=vec4(cx,0.0,min(C.y>0.5?1.9:mix(1.0,1.35,fByte(m,0)),p-0.7),min(fh-0.45,C.y>0.5?3.3:mix(2.15,2.6,fByte(m,1)))); return o; }
    if(C.z>0.5&&C.z<1.5){ if(fByte(h,0)<C.w){ o.kind=3.0; float r=fByte(h,1); o.arch=r<(age==0?0.55:age==1?0.5:age==2?0.4:0.25)?0.5:r<0.72?0.17:0.0; o.rect=vec4(cx,0.0,min(mix(1.85,2.7,fByte(m,0)),p-0.42),min(fh-0.4,mix(2.5,2.95,fByte(m,1)))); return o; }
      float w=min(mix(0.42,0.85,fByte(m,0)),p-0.6); float vh=mix(0.45,0.85,fByte(m,1)); o.kind=fByte(m,2)<0.34?0.0:4.0; if(o.kind<0.5){ if(fByte(m,2)<0.16) o.kind=5.0; else return o; } o.rect=vec4(cx+(fByte(m,3)-0.5)*(p-w-0.5)*0.6,max(1.2,min(fh-vh-0.45,mix(1.45,2.1,fByte(h,1)))),w,vh); return o; }
    if(C.z>1.5){ o.kind=4.0; o.rect=vec4(cx,max(1.6,fh-1.75),min(1.0,A.y),0.95); return o; } }
  uint k=fHash(seed,uint(bay),uint(fl)+64u); uint a=fHash(seed,uint(bay),64u); uint l=fHash(seed,0u,uint(fl)+64u); uint v=fHash(seed,912u,9u); uint e=fHash(seed,uint(bay),uint(fl)+300u); bool top=fl==F-1&&F>2; float c=fByte(e,0);
  float fill=c<FH_F0[stand]?0.0:c<FH_F1[stand]?1.0:c<FH_F2[stand]?2.0:c<FH_F3[stand]?3.0:c<FH_F4[stand]?4.0:c<FH_F5[stand]?5.0:6.0; float tb=fByte(h,2); o.kind=1.0; o.arch=old?0.0:0.5;
  if(top&&old&&style!=7&&fh>2.1&&fByte(hh,3)<FH_GAL[stand]){ o.rect=vec4(cx,fy+0.85,p-0.17,fh-0.85-0.30); o.tone=0.62+0.38*tb; o.frame=4.0; o.trim=0.0; o.gal=1.0; return o; }
  if(old&&fl>0&&n>2&&fByte(hh,0)<0.36&&bay==(fByte(hh,1)<0.5?0:n-1)){ float w=mix(0.30,0.50,fByte(hh,2)); float sh=min(fh*0.6,mix(0.50,0.90,fByte(v,0))); o.rect=vec4(cx,fy+min(fh-sh-0.25,fh*mix(0.12,0.62,fByte(v,1))),w,sh); o.fill=fill>4.0?0.0:fill; o.tone=fill>4.0?0.8:fill<2.0?0.62+0.38*tb:0.61*tb; o.trim=0.0; o.frame=frame<0.5?2.0:frame; return o; }
  bool none=fByte(h,0)<B.w+(old?FH_BLANK[age]:0.0)||(old&&n>2&&fByte(a,1)<FH_COL[age]); if(none&&!(old&&fByte(m,3)<0.55)){ o.kind=0.0; return o; }
  float wh=A.z; float y=fy+A.w; if(top) wh*=old?mix(0.45,0.80,fByte(l,2)):0.72; float room=fh-A.w-0.4;
  if(room<wh){ y-=min((wh-room)*0.5,A.w*0.4); wh=min(wh,fy+fh-0.35-y); }
  bool odd=old&&fByte(m,0)<(age==0?0.07:age==1?0.05:0.02); float ww=min(A.y,p-0.5); float dx=0.0;
  if(old){ ww*=mix(0.86,1.10,fByte(v,2))*mix(1.0-0.15*I,1.0+0.08*I,fByte(k,2)); wh*=mix(0.90,1.05,fByte(l,3))*mix(1.0-0.15*I,1.0+0.03*I,fByte(k,3)); if(odd){ ww*=0.62; wh*=0.52; } y+=(fByte(l,1)-0.35)*0.22+(fByte(k,1)-0.42)*0.50*I+(odd?0.3:0.0);
    ww=max(0.34,min(ww,p-0.5)); float hd=fByte(l,0); float lim=age==0?0.35:age==1?0.58:age==2?0.74:0.30; o.arch=odd?0.0:hd<lim?0.5:hd<lim+0.16?0.17:0.0; if(!odd&&fByte(m,1)<0.16*I) o.arch=o.arch>0.0?0.0:0.5; y=max(fy+0.30,min(y,fy+fh-0.28-wh)); float go=max(0.0,(p-ww)*0.5-o.trim-0.16); dx=max(-go,min(go,(fByte(a,0)-0.5)*1.3*(0.25+0.75*I)+(fByte(k,0)-0.5)*1.0*I)); }
  if(wh<0.45){ o.kind=0.0; return o; }
  o.rect=vec4(cx+dx,y,ww,wh); if(odd){ o.trim=0.0; if(frame<0.5) o.frame=2.0; } if(none){ o.kind=5.0; return o; }
  o.fill=fill; float e1=fByte(e,1); o.shutter=fill<5.5?0.0:e1<0.45?1.0:e1<0.78?2.0:3.0; o.tone=fill<1.5?0.62+0.38*tb:0.61*tb; float sq=fByte(m,2); o.sill=sq<(frame<0.5?0.85:age==0?0.25:age==1?0.40:age==2?0.7:0.8)?1.0:sq>0.93?0.0:2.0; return o; }
// moulding along the front nearest to height v: bottom, height, how far it stands out (0 none), 1 = of plaster. As stringCourse()
vec4 courseAt(float v, float H, int F, uint seed, int style, int val){ vec4 A=FS_A[style], B=FS_B[style]; vec4 C=FS_C[style]; vec4 no=vec4(-9.0,0.0,0.0,0.0); if(F<2||A.x<=0.0||style==7) return no; uint hs=fHash(seed,913u,5u); bool old=C.y<0.5; float g=B.x*mix(old?0.90:0.95,old?1.32:1.12,fByte(hs,0)), t=B.y*mix(old?0.68:0.85,1.06,fByte(hs,1)), unit=H/(g+t+float(F-2)), up=style==2||style==4?0.65:0.0; uint h=fHash(seed,914u,3u); float a=fByte(h,0); bool pal=up>0.0; if(!pal&&a>=FH_MOULD[(val>>6)&3]) return no;
  float best=9.0; vec4 r=no; for(int k=0;k<2;k++){ int f=clamp(int(floor(v/unit-g+1.0))+k,1,F-1); float fy=f==F-1?H-t*unit:(g+float(f-1))*unit; if(!pal&&f>1&&fByte(h,1)>=0.4) f=1, fy=F==2?H-t*unit:g*unit; vec4 q; if(pal) q=vec4(fy+0.65,0.20,0.085,0.0); else { float th=mix(0.08,0.15,fByte(h,2)); q=vec4(fy-th*0.5,th,mix(0.045,0.085,fByte(h,3)),fract(fByte(h,2)*7.0)<0.45?1.0:0.0); }
    float e=abs(v-q.x-q.y*0.5); if(e<best){ best=e; r=q; } } return r; }
`;
