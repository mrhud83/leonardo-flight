// Facade layout shared by three readers: this function (instanced near windows, colliders), and `facadeGLSL` (the wall shader at
// mid and far distance). Same integers in, same windows out. Metres. u runs along the wall from its LEFT end seen from outside,
// v runs up from the wall's own ground line.
//
// wall = { L: length, H: height from ground line to eaves, floors: 1..15, seed: 0..65535 integer, style: row of STYLES }

// name, bay pitch, window w, h, ground-floor share, top-floor share, sill above floor, trim width, blank chance, shutter chance, round head, ground kind
// ground kind: 0 windows and one door, 1 shop arches, 2 small high openings only. shop: chance that a ground-floor bay of kind 1 is a shop, .55 when left out
export const STYLES = [
  { id: 'blank',        pitch: 0,   w: 0,    h: 0,    ground: 1,    top: 1,    sill: 0,    trim: 0,    blank: 1,    shut: 0,    arch: 0, gkind: 0 },
  { id: 'house_fi',     pitch: 2.7, w: 0.95, h: 1.65, ground: 1.2,  top: 0.82, sill: 0.95, trim: 0.13, blank: 0.03, shut: 0.75, arch: 0, gkind: 1 },
  { id: 'palazzo_fi',   pitch: 4.2, w: 1.35, h: 2.35, ground: 1.4,  top: 0.8,  sill: 1.0,  trim: 0.42, blank: 0.02, shut: 0.35, arch: 1, gkind: 2 },
  { id: 'house_rome',   pitch: 3.0, w: 1.05, h: 1.9,  ground: 1.25, top: 0.85, sill: 0.9,  trim: 0.17, blank: 0.08, shut: 0.92, arch: 0, gkind: 1 },
  { id: 'palazzo_rome', pitch: 3.9, w: 1.35, h: 2.45, ground: 1.35, top: 0.72, sill: 1.0,  trim: 0.3,  blank: 0.02, shut: 0.45, arch: 0, gkind: 2 },
  { id: 'house_venice',  pitch: 3.6, w: 0.95, h: 1.5,  ground: 1.1,  top: 0.95, sill: 0.9,  trim: 0.0,  blank: 0.22, shut: 0.85, arch: 0, gkind: 0 },
  { id: 'rural',        pitch: 4.0, w: 0.85, h: 1.15, ground: 1.1,  top: 0.85, sill: 1.0,  trim: 0.1,  blank: 0.03, shut: 0.8,  arch: 0, gkind: 0 },
  { id: 'church',       pitch: 6.5, w: 1.2,  h: 3.2,  ground: 1.6,  top: 0.7,  sill: 2.6,  trim: 0.2,  blank: 0.15, shut: 0.0,  arch: 1, gkind: 2 },
  // the house of row 1 once more, in a trading street and in a back lane (shares estimated after docs/STREET_LIFE.md)
  { id: 'bottega_fi',   pitch: 2.7, w: 0.95, h: 1.65, ground: 1.2,  top: 0.82, sill: 0.95, trim: 0.13, blank: 0.03, shut: 0.75, arch: 0, gkind: 1, shop: 0.80 },
  { id: 'vicolo_fi',    pitch: 2.7, w: 0.95, h: 1.65, ground: 1.2,  top: 0.82, sill: 0.95, trim: 0.13, blank: 0.03, shut: 0.75, arch: 0, gkind: 1, shop: 0.12 },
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
// a moulding that runs along the front at floor f (1 and up): null or { y, h, out, plaster }. Palaces have one under every row of sills; a good third of the houses have one at the floor line or as one long sill (share estimated)
export function stringCourse(wall, f) {
  const { H, floors: F, seed, style } = wall, s = STYLES[style]; if (f < 1 || f >= F || !s.pitch || style === 7) return null; const [fy, fh] = floorSpan(H, F, f, style, seed); if (style === 2 || style === 4) return { y: fy + .65, h: .20, out: .085, plaster: false };
  const h = hash3(seed, 914, 3), a = h01(h, 0), all = h01(h, 1) < .4; if (a > .40 || (f > 1 && !all)) return null; const t = mixN(.08, .15, h01(h, 2)), out = mixN(.045, .085, h01(h, 3)), plaster = h01(h, 2) * 7 % 1 < .45;
  if (a < .26 || fh < s.sill + s.h * .8 + .4) return { y: fy - t * .5, h: t, out, plaster }; const l = hash3(seed, 0, f + 64); return { y: fy + s.sill + (h01(l, 1) - .35) * .20 - .135, h: .11, out, plaster };
}

// one opening, or null. kind: 'window' | 'door' | 'shop' | 'vent'. shutter: 0 none, 1 open flat on the wall, 2 half open, 3 closed.
export function opening(wall, bay, floor) {
  const { L, H, floors: F, seed, style } = wall, s = STYLES[style], n = bayCount(L, style); if (!n || bay < 0 || bay >= n) return null;
  const h = hash3(seed, bay, floor), p = L / n, [fy, fh] = floorSpan(H, F, floor, style, seed), cx = (bay + 0.5) * p;
  if (floor === 0 && F > 1) {
    const door = hash3(seed, 911, 7) % n;
    if (bay === door) return { kind: 'door', x: cx, y: 0, w: Math.min(s.arch ? 1.9 : 1.25, p - 0.7), h: Math.min(fh - 0.45, s.arch ? 3.3 : 2.45), arch: s.arch, shutter: 0, lit: 0, tone: h01(h, 2) };
    if (s.gkind === 1 && h01(h, 0) < SHOP(s)) return { kind: 'shop', x: cx, y: 0, w: Math.min(2.1, p - 0.7), h: Math.min(fh - 0.4, 2.75), arch: h01(h, 1) < 0.5 ? 1 : 0, shutter: 0, lit: h01(h, 3), tone: h01(h, 2) };
    if (s.gkind === 2) return { kind: 'vent', x: cx, y: Math.max(1.6, fh - 1.75), w: Math.min(1.0, s.w), h: 0.95, arch: 0, shutter: 0, lit: h01(h, 3), tone: h01(h, 2) };
  }
  const old = s.arch === 0, k = hash3(seed, bay, floor + 64), a = hash3(seed, bay, 64), l = hash3(seed, 0, floor + 64), v = hash3(seed, 912, 9);        // windows stand over one another on every floor and level in their row; axes are not evenly spaced, a few openings are walled up
  if (h01(h, 0) < s.blank || (old && n > 2 && h01(a, 1) < 0.06)) return null;
  let wh = s.h, y = fy + s.sill; if (floor === F - 1 && F > 2) wh *= 0.72;
  const room = fh - s.sill - 0.4; if (room < wh) { const cut = wh - room; y -= Math.min(cut * 0.5, s.sill * 0.4); wh = Math.min(wh, fy + fh - 0.35 - y); }
  if (old) { wh *= mixN(0.80, 1.03, h01(l, 3)); y += (h01(l, 1) - 0.35) * 0.20 + (h01(k, 1) - 0.5) * 0.05; }
  if (wh < 0.45) return null;
  const ww = Math.min(s.w, p - 0.5) * (old ? mixN(0.78, 1.06, h01(v, 2)) : 1), dx = old ? (h01(a, 0) - 0.5) * Math.min(0.7, (p - ww) * 0.35) + (h01(k, 0) - 0.5) * 0.06 : 0;
  const r = h01(h, 1), shutter = r > s.shut ? 0 : r < s.shut * 0.55 ? 1 : r < s.shut * 0.7 ? 2 : 3;
  return { kind: 'window', x: cx + dx, y, w: ww, h: wh, arch: s.arch, shutter, lit: h01(h, 3), tone: h01(h, 2) };
}
export function facadeLayout(wall) {
  const out = [], n = bayCount(wall.L, wall.style);
  for (let f = 0; f < wall.floors; f++) for (let b = 0; b < n; b++) { const o = opening(wall, b, f); if (o) out.push({ ...o, bay: b, floor: f, trim: STYLES[wall.style].trim }); }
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
struct Opening { float kind; vec4 rect; float arch; float shutter; float lit; float tone; float trim; uint h; };   // rect: centre x, bottom y, w, h. kind 0 none 1 window 2 door 3 shop 4 vent
Opening facadeAt(vec2 uv, float L, float H, int F, uint seed, int style){
  Opening o; o.kind=0.0; o.rect=vec4(0.0); o.arch=0.0; o.shutter=0.0; o.lit=0.0; o.tone=0.0; o.trim=0.0; o.h=0u;
  vec4 A=FS_A[style], B=FS_B[style]; vec4 C=FS_C[style]; if(A.x<=0.0||L<A.y+1.1||uv.y<0.0||uv.y>H) return o;
  int n=max(1,int(floor((L-0.6)/A.x+0.5))); float p=L/float(n); int bay=clamp(int(floor(uv.x/p)),0,n-1);
  { uint hs=fHash(seed,913u,5u); bool old=C.y<0.5; B.x*=mix(old?0.90:0.95,old?1.32:1.12,fByte(hs,0)); B.y*=mix(old?0.68:0.85,1.06,fByte(hs,1)); }
  float unit=H/(B.x+B.y+float(max(F-2,0))); int fl=0; float fy=0.0, fh=H;
  if(F>1){ if(uv.y<B.x*unit){ fh=B.x*unit; } else if(uv.y>=H-B.y*unit){ fl=F-1; fh=B.y*unit; fy=H-fh; } else { fl=clamp(1+int(floor((uv.y-B.x*unit)/unit)),1,F-2); fy=(B.x+float(fl-1))*unit; fh=unit; } }
  uint h=fHash(seed,uint(bay),uint(fl)); float cx=(float(bay)+0.5)*p; o.h=h; o.tone=fByte(h,2); o.lit=fByte(h,3); o.trim=B.z;
  if(fl==0&&F>1){ int door=int(fHash(seed,911u,7u)%uint(n));
    if(bay==door){ o.kind=2.0; o.lit=0.0; o.arch=C.y; o.rect=vec4(cx,0.0,min(C.y>0.5?1.9:1.25,p-0.7),min(fh-0.45,C.y>0.5?3.3:2.45)); return o; }
    if(C.z>0.5&&C.z<1.5&&fByte(h,0)<C.w){ o.kind=3.0; o.arch=fByte(h,1)<0.5?1.0:0.0; o.rect=vec4(cx,0.0,min(2.1,p-0.7),min(fh-0.4,2.75)); return o; }
    if(C.z>1.5){ o.kind=4.0; o.rect=vec4(cx,max(1.6,fh-1.75),min(1.0,A.y),0.95); return o; } }
  bool old=C.y<0.5; uint k=fHash(seed,uint(bay),uint(fl)+64u), a=fHash(seed,uint(bay),64u), l=fHash(seed,0u,uint(fl)+64u), v=fHash(seed,912u,9u); if(fByte(h,0)<B.w||(old&&n>2&&fByte(a,1)<0.06)) return o;
  float wh=A.z, y=fy+A.w; if(fl==F-1&&F>2) wh*=0.72; float room=fh-A.w-0.4;
  if(room<wh){ y-=min((wh-room)*0.5,A.w*0.4); wh=min(wh,fy+fh-0.35-y); }
  if(old){ wh*=mix(0.80,1.03,fByte(l,3)); y+=(fByte(l,1)-0.35)*0.20+(fByte(k,1)-0.5)*0.05; } if(wh<0.45) return o;
  float ww=min(A.y,p-0.5)*(old?mix(0.78,1.06,fByte(v,2)):1.0), dx=old?(fByte(a,0)-0.5)*min(0.7,(p-ww)*0.35)+(fByte(k,0)-0.5)*0.06:0.0;
  float r=fByte(h,1); o.shutter=r>C.x?0.0:(r<C.x*0.55?1.0:(r<C.x*0.7?2.0:3.0)); o.kind=1.0; o.arch=C.y; o.rect=vec4(cx+dx,y,ww,wh); return o; }
// moulding along the front nearest to height v: bottom, height, how far it stands out (0 none), 1 = of plaster. As stringCourse()
vec4 courseAt(float v, float H, int F, uint seed, int style){ vec4 A=FS_A[style], B=FS_B[style]; vec4 C=FS_C[style]; vec4 no=vec4(-9.0,0.0,0.0,0.0); if(F<2||A.x<=0.0||style==7) return no; uint hs=fHash(seed,913u,5u); bool old=C.y<0.5; float g=B.x*mix(old?0.90:0.95,old?1.32:1.12,fByte(hs,0)), t=B.y*mix(old?0.68:0.85,1.06,fByte(hs,1)), unit=H/(g+t+float(F-2)), up=style==2||style==4?0.65:0.0; uint h=fHash(seed,914u,3u); float a=fByte(h,0); bool pal=up>0.0, sill=!pal&&a>=0.26; if(!pal&&a>0.40) return no;
  float best=9.0; vec4 r=no; for(int k=0;k<2;k++){ int f=clamp(int(floor(v/unit-g+1.0))+k,1,F-1); float fy=f==F-1?H-t*unit:(g+float(f-1))*unit, fh=f==F-1?t*unit:unit; if(!pal&&f>1&&fByte(h,1)>=0.4) f=1, fy=F==2?H-t*unit:g*unit, fh=F==2?t*unit:unit; vec4 q; if(pal) q=vec4(fy+0.65,0.20,0.085,0.0); else { float th=mix(0.08,0.15,fByte(h,2)); q=vec4(fy-th*0.5,th,mix(0.045,0.085,fByte(h,3)),fract(fByte(h,2)*7.0)<0.45?1.0:0.0); if(sill&&fh>=A.w+A.z*0.8+0.4){ uint l=fHash(seed,0u,uint(f)+64u); q.x=fy+A.w+(fByte(l,1)-0.35)*0.20-0.135; q.y=0.11; } }
    float e=abs(v-q.x-q.y*0.5); if(e<best){ best=e; r=q; } } return r; }
`;
