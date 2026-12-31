// The tile lattice: where every coppo and embrice of a roof lies. One set of numbers and hashes for two readers, the far roof shader
// (latticeGLSL) and the real near tiles (rooftiles.js), so that both show the same roof. Metres; u along the eave, v up the slope.
import { hash3, h01 } from './facade.js';

// pitch across, course length up the slope, coppo length, half width at the butt and at the head, rise of the barrel, lap lift, pan rim
export const KINDS = [
  { id: 'tuscan',  P: 0.300, E: 0.355, L: 0.455, wb: 0.094, wh: 0.077, R: 0.070, lap: 0.019, pan: 0 },   // coppi over flat embrici
  { id: 'roman',   P: 0.225, E: 0.330, L: 0.440, wb: 0.092, wh: 0.070, R: 0.068, lap: 0.018, pan: 1 },   // coppi over coppi laid hollow side up
  { id: 'new',     P: 0.300, E: 0.355, L: 0.455, wb: 0.094, wh: 0.077, R: 0.070, lap: 0.019, pan: 0 },
];
export const RIDGE = { w: 0.125, R: 0.105, L: 0.40 };
const TAU = Math.PI * 2;
// slow waviness of the courses, per building
export function wobble(seed, u) { const h = hash3(seed, 17, 3); return 0.034 * Math.sin(u * 0.83 + h01(h, 0) * TAU) + 0.018 * Math.sin(u * 2.31 + h01(h, 1) * TAU); }
// rows drift sideways on their way up, neighbours together: [shift, its slope along v]
export function drift(seed, u, v) { const h = hash3(seed, 17, 3), a = v * 1.27 + u * 0.37 + h01(h, 1) * TAU, b = v * 2.9 - u * 0.9 + h01(h, 0) * TAU; return [0.026 * Math.sin(a) + 0.010 * Math.sin(b), 0.026 * 1.27 * Math.cos(a) + 0.010 * 2.9 * Math.cos(b)]; }
// the boards sink between the rafters and trusses, 0 .. 7 cm
export function sag(seed, u, v) { const h = hash3(seed, 17, 3); return 0.035 + 0.024 * Math.sin(u * 1.45 + h01(h, 0) * TAU) * Math.sin(v * 0.9 + h01(h, 1) * TAU) + 0.011 * Math.sin(u * 3.1 + v * 0.4 + h01(h, 1) * TAU); }
export function column(kind, seed, c) { const K = KINDS[kind], h = hash3(seed, c, 90001); return { x: (c + (h01(h, 0) - 0.5) * 0.10) * K.P, phase: (h01(h, 1) - 0.5) * 0.14 }; }
// one coppo: v of its butt end, sideways shift, turn, extra lift, state 0 normal 1 slipped 2 missing 3 broken butt
export function coppo(kind, seed, c, r, age = 0.6) {
  const K = KINDS[kind], h = hash3(seed, c, r), g = hash3(seed ^ 0x5bd1, c, r), a = h01(g, 0), col = column(kind, seed, c);
  let state = a < 0.004 * age * 1.5 ? 2 : a < 0.040 * age + 0.005 ? 1 : a < 0.085 * age + 0.008 ? 3 : 0;
  return { h, g, state, v: r * K.E + col.phase + (h01(h, 0) - 0.5) * 0.072 - (state === 1 ? 0.05 + 0.11 * h01(g, 1) : 0) + wobble(seed, c * K.P), x: col.x + (h01(h, 1) - 0.5) * 0.018, turn: (h01(h, 2) - 0.5) * (state === 1 ? 0.30 : 0.105), lift: h01(h, 3) * 0.018 };
}
export function pan(kind, seed, c, r) { const K = KINDS[kind], h = hash3(seed ^ 0x3a7d, c, r), k = h01(h, 3), slip = k > 0.955 ? 0.05 + (k - 0.955) * 2 : 0; return { h, v: r * K.E + (h01(h, 0) - 0.5) * 0.06 - slip + wobble(seed, (c + 0.5) * K.P) - 0.11, x: (c + 0.5) * K.P + (h01(h, 1) - 0.5) * 0.020, turn: (h01(h, 2) - 0.5) * (slip ? 0.16 : 0.055), lift: 0.007 * h01(h, 1), slip }; }      // one in twenty has slid down

const F = (x) => { const t = String(+x); return /[.e]/.test(t) ? t : t + '.0'; };
export const latticeGLSL = /* glsl */`
const vec4 LK_A[3]=vec4[](${KINDS.map(k => `vec4(${[k.P, k.E, k.L, k.wb].map(F)})`).join(',')});
const vec4 LK_B[3]=vec4[](${KINDS.map(k => `vec4(${[k.wh, k.R, k.lap, k.pan].map(F)})`).join(',')});
const float TAU=6.28318530718;
struct Lat { vec4 A; vec4 B; uint seed; vec2 wob; float age; };
Lat latticeOf(int kind, uint seed, float age){ Lat l; l.A=LK_A[kind]; l.B=LK_B[kind]; l.seed=seed; uint h=fHash(seed,17u,3u); l.wob=vec2(fByte(h,0),fByte(h,1))*TAU; l.age=age; return l; }
float lWob(Lat l,float u){ return 0.034*sin(u*0.83+l.wob.x)+0.018*sin(u*2.31+l.wob.y); }
float lDrift(Lat l,vec2 p){ return 0.026*sin(p.y*1.27+p.x*0.37+l.wob.y)+0.010*sin(p.y*2.9-p.x*0.9+l.wob.x); }
vec2 lSag(Lat l,vec2 p){ return vec2(0.0348*cos(p.x*1.45+l.wob.x)*sin(p.y*0.9+l.wob.y)+0.0341*cos(p.x*3.1+p.y*0.4+l.wob.y),0.0216*sin(p.x*1.45+l.wob.x)*cos(p.y*0.9+l.wob.y)); }   // slope of the sunken boards
struct Tile { float z; vec2 q; float part; int c; int r; uint h; };   // z height, q position on the tile (-1..1 across, 0..1 from the butt up), part 0 pan 1 coppo 2 ridge
// height of the roof at p; fills the tile that shows there
float lHeight(Lat l, vec2 p, inout Tile t){
  p.x-=lDrift(l,p); float P=l.A.x,E=l.A.y,L=l.A.z; int c=int(floor(p.x/P+0.5)); uint hc=fHash(l.seed,uint(c),90001u);
  float cx=(float(c)+(fByte(hc,0)-0.5)*0.10)*P, base=(fByte(hc,1)-0.5)*0.14+lWob(l,float(c)*P);
  int r0=int(floor((p.y-base)/E)); t.part=0.0; t.z=0.0;
  for(int k=1;k>-2;k--){ int r=r0+k; uint h=fHash(l.seed,uint(c),uint(r)), g=fHash(l.seed^0x5bd1u,uint(c),uint(r)); float a=fByte(g,0);
    if(a<0.006*l.age) continue; float slip=a<0.040*l.age+0.005?1.0:0.0;
    float vb=float(r)*E+base+(fByte(h,0)-0.5)*0.072-slip*(0.05+0.11*fByte(g,1)), s=p.y-vb;
    if(a<0.085*l.age+0.008&&slip<0.5) s-=0.05*step(0.0,sin(p.x*70.0+a*900.0))*fByte(g,2)+0.02*fByte(g,3);
    if(s<0.0||s>L) continue;
    float w=mix(l.A.w,l.B.x,s/L), x=p.x-cx-(fByte(h,1)-0.5)*0.018-(fByte(h,2)-0.5)*(slip>0.5?0.30:0.105)*(s-0.2), q=x/w;
    if(abs(q)<1.0){ t.q=vec2(q,s/E); t.c=c; t.r=r; t.h=h; t.part=1.0; t.z=l.B.z*(1.0-0.75*s/E)+fByte(h,3)*0.018+l.B.y*(w/l.A.w)*sqrt(1.0-q*q); return t.z; } 
    break; }
  int cp=int(floor(p.x/P)); float bp=lWob(l,(float(cp)+0.5)*P)-0.11; int rp=int(floor((p.y-bp)/E)); uint hp=fHash(l.seed^0x3a7du,uint(cp),uint(rp));
  float s=0.0; int rq=rp; for(int k=1;k>-2;k--){ rp=rq+k; hp=fHash(l.seed^0x3a7du,uint(cp),uint(rp)); float kk=fByte(hp,3); s=p.y-(float(rp)*E+bp+(fByte(hp,0)-0.5)*0.06-(kk>0.955?0.05+(kk-0.955)*2.0:0.0)); if(s>=0.0) break; } s=max(s,0.0);
  float x=(p.x-(float(cp)+0.5)*P-(fByte(hp,1)-0.5)*0.020)/(P*0.5)-(fByte(hp,2)-0.5)*0.055*(s-0.2)/(P*0.5); t.q=vec2(x,s/E); t.c=cp; t.r=rp; t.h=hp;
  t.z=0.016*(1.0-0.8*clamp(s/E,0.0,1.0))+0.007*fByte(hp,1)+(l.B.w>0.5?0.045*x*x:0.010*smoothstep(0.8,1.0,abs(x))); return t.z; }
`;
