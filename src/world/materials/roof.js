// Ordinary roofs: Tuscan embrici and coppi as true tiles. The layout comes from lattice.js, the look of every tile from a photographed one
// (forty coppi and eight pans cut from roof scans). Near: relief marching, self shadow. Far: relief fades into its measured mean.
import * as THREE from 'three';
import { latticeGLSL, KINDS, RIDGE, coppo, pan } from './lattice.js';
import { surfGLSL } from './surf.glsl.js';

export const roofColourGLSL = /* glsl */`
uniform sampler2DArray tKC, tKD;
const float KN=40.0;
// photograph of one tile: cell 0 blackest with lichen ... 39 clean; 40..47 pans. q.x -1..1, q.y 0 at the butt
void tilePhoto(float cell, vec2 q, vec4 g, float flip, out vec3 c, out vec2 n, out float r){
  vec2 cs=vec2(1.0/8.0,1.0/6.0), id=vec2(mod(cell,8.0),5.0-floor(cell/8.0)); q.x*=flip; g.xz*=flip;
  vec2 uv=vec2(0.5+0.5*q.x*0.95, clamp(q.y,0.0,1.0)*0.95+0.025); vec4 gg=vec4(g.x*0.475,g.y*0.95,g.z*0.475,g.w*0.95)*cs.xyxy;
  float m=max(length(gg.xy*vec2(2048.0,3072.0)),length(gg.zw*vec2(2048.0,3072.0))); float lim=m>48.0?48.0/m:1.0; gg*=lim;     // stay inside the cell at the small mips
  vec3 p=vec3((id+uv)*cs,0.0); c=textureGrad(tKC,p,gg.xy,gg.zw).rgb; vec4 d=textureGrad(tKD,p,gg.xy,gg.zw); n=(d.xy*2.0-1.0)*vec2(flip,1.0); r=d.z; c*=vec3(0.92,0.80,0.74); c.g=min(c.g,c.r*0.74); c.b=min(c.b,c.g*0.72); }      // fired clay is never blue; grey scans are pulled to dust
struct RoofTone { vec3 tint; float age; float patchy; float fresh; float north; };
// one town, one clay: tan, terracotta, ochre brown. Houses differ by about 15 percent, by age and by kiln
vec3 houseClay(uint seed){ uint h=fHash(seed,733u,5u); float a=fByte(h,0), b=fByte(h,1); vec3 c=mix(vec3(1.05,0.97,0.92),vec3(0.98,1.01,0.98),b);
  if(a<0.20) c*=vec3(1.08,1.08,1.04); else if(a<0.36) c*=vec3(0.88,0.87,0.86); return c*mix(0.95,1.06,fByte(h,2)); }
// town-scale and roof-scale variation: each roof has its own clay and age, with repaired patches of newer tile
RoofTone roofTone(uint seed, float age, vec2 uv, vec3 Nw){ RoofTone t; uint h=fHash(seed,401u,9u), g=fHash(seed,402u,11u);
  t.tint=mix(vec3(0.98,1.0,0.99),vec3(1.02,1.0,0.96),fByte(h,0))*mix(0.80,0.90,fByte(h,1)); 
  vec2 o=vec2(fByte(h,3),fByte(g,0))*61.0; vec4 m=mask(uv+o,17.0), m2=mask(uv*vec2(1.0,0.55)+o.yx,6.3);
  t.patchy=(m.r-0.5)*0.75+(m2.r-0.5)*0.55; t.north=sat(-Nw.z*1.6+0.35); t.age=sat(age+0.16*(t.north-0.5));
  t.fresh=fByte(g,2)<0.42?smoothstep(0.66,0.70,mask(floor(uv/vec2(0.3,0.355))*vec2(0.3,0.355)+o*1.7,11.0).r+0.05*fByte(g,3)):0.0; t.tint*=houseClay(seed); return t; }
// The pans carry the water, and everything it leaves: earth and leaves against the cover tiles and behind every lap, lichen on some, moss where silt stays wet, a cracked one here and there.
// q place on the pan (-1..1, 0..1 from the butt), p roof in metres, gm its derivatives; fine 1 near .. 0 when a pan is a few pixels
void panDirt(inout vec3 c, inout vec2 nd, inout float moss, inout float ao, vec2 q, vec2 p, vec4 gm, uint h, uint gg, RoofTone tone, vec4 mm, vec4 mb, float fine){
  Tex so=surf(L_SOIL,p*1.9+float(h&31u)*0.37,gm*1.9), li=surf(L_LICHEN,rot2(p,fByte(gg,2)*6.28)*2.3+float(h&63u)*0.21,gm*2.3); float side=abs(q.x), wet=mm.g*0.55+mb.r*0.45+tone.north*0.16;
  c*=mix(0.52,0.80,fByte(gg,3))*mix(vec3(1.10,0.97,0.86),vec3(1.02,1.0,0.95),fByte(gg,0)); 
  float crust=fByte(gg,1)*0.75+tone.age*0.35+(mb.g-0.5)*0.5; c=mix(c,li.c*vec3(0.95,0.76,0.80),sat(crust)*0.55*smoothstep(0.42,0.66,li.h+(crust-0.5)*0.30)*(1.0-0.6*tone.fresh));
  float bank=smoothstep(0.42,0.86,side+(so.h-0.5)*0.34+(mm.r-0.5)*0.35)*0.85, lap=smoothstep(0.62,1.0,q.y+(so.h-0.5)*0.35+(mm.b-0.5)*0.25)*0.75, silt=sat(max(bank,lap)*mix(0.45,1.25,fByte(h,1))); c=mix(c,so.c*vec3(0.86,0.80,0.74)*(0.5+0.7*so.h),silt); nd=mix(nd,so.n.xy*1.4,silt); ao*=mix(1.0,0.55+0.45*so.h,silt*fine);
  moss=sat(smoothstep(0.50,0.72,wet+silt*0.20+(so.h-0.5)*0.30))*mix(0.25,1.0,silt);
  if(fByte(gg,2)>0.93&&fine>0.0){ float a=(fByte(h,2)-0.5)*1.6, k=q.y-0.45-q.x*a*0.5-0.05*sin(q.x*9.0+float(h&7u))-0.02*sin(q.x*31.0), cr=1.0-smoothstep(0.006,0.022,abs(k)); c*=1.0-0.78*cr*fine; ao*=1.0-0.5*cr*fine; c*=k>0.0?1.10:0.94; } }
// two centuries of soot, dust and lichen: a thin warm brown film, thinner on new tile. k 0..1
vec3 aged(vec3 c, RoofTone t, float k){ float l=dot(c,vec3(0.30,0.55,0.15)); vec3 f=0.9*mix(vec3(0.106,0.060,0.037),vec3(0.246,0.134,0.077),sat(l*5.2-0.2)); return mix(c,f,sat((0.18+0.20*t.age+0.25*t.patchy)*k*(1.0-0.7*t.fresh))); }
// what settles where the wind drops: wide soft clouds of soot under the ridge and wherever a flue has smoked. 1 clean .. 0.62
float sootCloud(vec4 mm, vec4 mb, float toRidge){ float r=exp(-toRidge*0.55); return 1.0-0.38*smoothstep(0.42,0.80,mb.g*0.60+mm.g*0.22+r*0.30)*(0.75+0.5*mm.r); }
vec3 mossBrown(float k){ return mix(vec3(0.086,0.064,0.040),vec3(0.165,0.122,0.074),k); }
float tileCell(RoofTone t, uint h, uint g){ float a=fByte(h,1)*0.62+fByte(g,3)*0.38; float x=a*0.95+0.10-t.patchy*0.42-(t.age-0.55)*0.24; 
  x=mix(x,0.66+0.34*a,t.fresh); return clamp(floor(sat(x)*KN),5.0,KN-1.0); }
// the mean of all tiles that tileCell can choose here
vec3 meanClay(RoofTone t){ float x=mix(0.575-t.patchy*0.42-(t.age-0.55)*0.24,0.80,t.fresh); return mix(vec3(0.143,0.079,0.049),vec3(0.332,0.154,0.084),sat(x)); }
vec3 tileTint(uint h, uint g){ float a=fByte(g,0), b=mix(0.84,1.16,fByte(g,2)); vec3 c=a<0.45?vec3(1.06,1.0,0.93):a<0.66?vec3(1.05,0.96,0.94):a<0.84?vec3(1.10,1.16,1.10):vec3(0.84,0.82,0.79); return mix(vec3(1.0),c,0.55+0.45*fByte(h,3))*b; }   // orange, pink, straw, brown, tile by tile
`;
export const ROOF_VERT = /* glsl */`
#ifndef ROOF_PLAIN
in vec4 aRoof; in vec4 aEdge;
#endif
out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vEdge; flat out vec4 vRoof; out vec4 vC;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vT=uv; vC=vec4(1.0);
#ifdef ROOF_PLAIN
  vEdge=vec4(60.0); vRoof=vec4(77.0,3.0,ROOF_PLAIN,ROOF_AGE);      // landmark roofs: uv in metres with v up the slope is enough
#ifdef USE_COLOR_ALPHA
  if(dot(color.rgb,vec3(1.0))>0.0) vC=vec4(color.rgb*2.0,color.a);
#endif
#else
  vEdge=aEdge; vRoof=aRoof;
#endif
  gl_Position=projectionMatrix*viewMatrix*w; }`;
export const ROOF_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vEdge; flat in vec4 vRoof; in vec4 vC;
uniform sampler2D tRoofSun;
layout(location=0) out vec4 outColor;
${surfGLSL}
${latticeGLSL}
${roofColourGLSL}
const float TOP=0.128;
// Value noise, soft between its cells
float vnoise(uint s, vec2 p){ vec2 i=floor(p), f=p-i; f=f*f*(3.0-2.0*f); uvec2 q=uvec2(ivec2(i)); return mix(mix(fByte(fHash(s,q.x,q.y),1),fByte(fHash(s,q.x+1u,q.y),1),f.x),mix(fByte(fHash(s,q.x,q.y+1u),1),fByte(fHash(s,q.x+1u,q.y+1u),1),f.x),f.y); }
// how much of a pixel (centre y, height w) lies in the last part b of every period E
float boxLine(float y, float w, float E, float b){ float a0=y-w*0.5, a1=y+w*0.5, f0=floor(a0/E), f1=floor(a1/E); return sat((f1*b+clamp(a1-f1*E-(E-b),0.0,b)-f0*b-clamp(a0-f0*E-(E-b),0.0,b))/w); }
// Rows of cover tiles seen from any distance, solved exactly instead of marched: every sample goes down the line of sight to a barrel or to the pan behind it, and from there to the sun past the next barrel.
// The pixel is averaged across the rows only as wide as it really is, so rows stand until two of them share a pixel. light: sun on it (dot(N,L), shadow included), sky it sees, albedo against a cover tile. id: the tile in the middle
void rowsAt(Lat l, vec2 p, vec2 foot, vec3 L, vec3 v, out vec3 light, out ivec2 id, out float lost){
  float P=l.A.x, E=l.A.y, w=0.5*(l.A.w+l.B.x), R=l.B.y, z0=0.022; lost=smoothstep(0.45*P,0.90*P,foot.x); float wide=mix(clamp(foot.x,0.010,P),P,smoothstep(0.50*P,0.85*P,foot.x)); 
  vec2 s=v.xy/v.z; p-=s*(TOP-z0); float dr=lDrift(l,p); p.x-=dr; float M=s.x*R/w, sv=s.x<0.0?-1.0:1.0, W=w*sqrt(1.0+M*M), Lz=max(L.z,0.02), S=L.x/Lz*R/w, ss=L.x<0.0?-1.0:1.0, cs=1.0/sqrt(1.0+S*S), ym=0.0, tops=0.0; vec3 sum=vec3(0.0); id=ivec2(0);
  for(int i=0;i<8;i++){ float x=p.x+((float(i)+0.5)/8.0-0.5)*wide, j=sv>0.0?floor((x+W)/P):ceil((x-W)/P); uint hc=fHash(l.seed,uint(int(j)),90001u); float X=(x-(j+(fByte(hc,0)-0.5)*0.10)*P)/w, dd=X*X*M*M-(1.0+M*M)*(X*X-1.0), q=0.0, h=0.0; bool top=false;
    if(dd>0.0){ h=(-X*M+sqrt(dd))/(1.0+M*M); q=X+M*h; top=h>0.0&&(X*sv<0.0||abs(X)<1.0); }
    vec3 n=vec3(0.0,0.0,1.0); float c=j, al=1.0, sky=1.0, sh; if(top){ n=normalize(vec3(q/w,0.0,h/R)); sky=mix(0.30,1.0,h); al=mix(0.46,1.0,smoothstep(0.0,0.85,h)); }
    else { h=0.0; c=floor(x/P+0.5); q=(x-c*P)/w; al=0.31; sky=0.28; }
    float nx=top?c+ss:(ss>0.0?ceil(x/P):floor(x/P)); sh=smoothstep(-0.10,0.16,abs((c-nx)*P/w+q-S*h)*cs-1.0);
    sum+=vec3(max(dot(n,L),0.0)*sh*al,sky*al,al); tops+=top?1.0:0.0; if(i==4){ id.x=int(c); ym=h; } }
  sum/=8.0; tops/=8.0; light=vec3(sum.xy/sum.z,sum.z);
  // the butt of every tile stands over the one below: a line of shade when the sun comes over the ridge, the dark mouth seen from below, a lit edge when the sun is in front
  uint h0=fHash(l.seed,uint(id.x),90001u); float y=p.y+s.y*R*ym-(fByte(h0,1)-0.5)*0.14-lWob(l,float(id.x)*P), fy=mix(clamp(foot.y,0.008,E),E,smoothstep(0.6*E,1.1*E,foot.y)); id.y=int(floor(y/E));
  float mouth=min(0.036*max(-s.y,0.0),E*0.4), run=L.y>0.0?min(0.036*L.y/Lz,E*0.55):0.0, dk=boxLine(y,fy,E,min(mouth+run,E*0.7)); 
  if(L.y>0.0){ light.x*=1.0-0.86*dk; light.y*=1.0-0.45*dk; } else { light.x*=1.0+dk*(min(0.7*-L.y/Lz,1.2)*0.6-0.35); light.y*=1.0-0.30*dk; }
  light.yz*=1.0; }
const float RW=${RIDGE.w}, RR=${RIDGE.R}, RL=${RIDGE.L};
// tiles over the ridge, the hips and the open gable edge
float edgeHeight(Lat l, vec2 p, vec4 e, inout Tile t, float z){
  float d=e.x, along=p.x; int k=1; if(e.y<d){ d=e.y; along=p.y*1.25+7.0; k=2; } if(e.z<d){ d=e.z; along=p.y*1.25+13.0; k=3; }
  if(d<RW){ float a=along/RL; int i=int(floor(a)); uint h=fHash(l.seed,uint(k*4000+i),777u); float s=fract(a), w=RW*(1.0-0.13*s)-0.012*fByte(h,1); float q=(d+0.01*(fByte(h,2)-0.5))/w;
    float y=0.035*(1.0-s)+RR*sqrt(max(0.0,1.0-q*q)); if(q<1.0&&y>z){ t.part=2.0; t.q=vec2(q,s); t.h=h; t.c=i; t.r=k; t.z=y; return y; } }
  else if(d<RW+0.05&&z<0.05){ t.z=mix(0.05,z,smoothstep(RW,RW+0.05,d)); return t.z; }                       // mortar bed
  return z; }
float H(Lat l, vec2 p, vec4 e, vec2 dp, inout Tile t){ float z=lHeight(l,p,t); return min(min(e.x,e.y),e.z)<RW+0.05?edgeHeight(l,p,e,t,z):z; }
void main(){
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP); mat3 M=frameOf(N,vP,vT); vec4 g=vec4(dFdx(vT),dFdy(vT)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP);
  int kind=int(vRoof.z+0.5); uint seed=uint(vRoof.x+0.5)+uint(vRoof.y+0.5)*256u; float age=vRoof.w/255.0; vec4 e=vEdge, ea=dFdx(e), eb=dFdy(e), fe=max(sqrt(ea*ea+eb*eb),vec4(1e-3));
  Surface s=nibSurface(vP,N,cameraPosition); s.Ng=N;
  vec3 v=vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.06)), L=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N));
  if(kind<3){
    Lat l=latticeOf(kind,seed,age); Tile t; t.q=vec2(0.0); t.h=0u; t.c=0; t.r=0; vec2 p=vT, foot=vec2(length(vec2(g.x,g.z)),length(vec2(g.y,g.w))); float rel=(1.0-smoothstep(0.045,0.095,foot.x))*(1.0-smoothstep(0.055,0.140,foot.y)), z=0.0;
    vec4 ed=vec4(0.0); // how the edge distances change with p, from the derivatives of the interpolants
    mat2 J=mat2(g.x,g.y,g.z,g.w); float dj=J[0][0]*J[1][1]-J[1][0]*J[0][1]; vec2 ex=vec2(0.0),ey=vec2(0.0),ez=vec2(0.0);
    if(abs(dj)>1e-14&&min(min(e.x,e.y),e.z)<1.6){ mat2 I=inverse(J); ex=vec2(ea.x,eb.x)*I; ey=vec2(ea.y,eb.y)*I; ez=vec2(ea.z,eb.z)*I; }
    #define EDGE(q) vec4(e.x+dot(ex,(q)-vT),e.y+dot(ey,(q)-vT),e.z+dot(ez,(q)-vT),e.w)
#ifdef ROOF_MARCH
    if(rel>0.02&&dist<90.0){                                                       // the drawn plane is the top of the tiles; walk down the line of sight
      vec2 dir=-v.xy/v.z*TOP; float n=mix(float(ROOF_MARCH),6.0,sat(dist/90.0)), dt=1.0/n, a=0.0, za=TOP; bool hit=false;
      for(int i=0;i<ROOF_MARCH;i++){ a+=dt; if(a>1.0) break; vec2 q=vT+dir*a; z=H(l,q,EDGE(q),q-vT,t); if(z>=TOP*(1.0-a)){ hit=true; break; } }
      float lo=a-dt, hi=a; for(int i=0;i<5;i++){ float m=0.5*(lo+hi); vec2 q=vT+dir*m; z=H(l,q,EDGE(q),q-vT,t); if(z>=TOP*(1.0-m)) hi=m; else lo=m; } p=vT+dir*hi; }
#endif
    z=H(l,p,EDGE(p),p-vT,t); Tile hitT=t; float eps=clamp(fw*0.7,0.0025,0.05); Tile q1=t; q1.q=t.q; 
    float zx=H(l,p+vec2(eps,0.0),EDGE(p+vec2(eps,0.0)),p-vT,q1)-H(l,p-vec2(eps,0.0),EDGE(p-vec2(eps,0.0)),p-vT,q1), zy=H(l,p+vec2(0.0,eps),EDGE(p+vec2(0.0,eps)),p-vT,q1)-H(l,p-vec2(0.0,eps),EDGE(p-vec2(0.0,eps)),p-vT,q1);
    vec3 nr=normalize(vec3(-clamp(vec2(zx,zy)/(2.0*eps),-3.5,3.5),1.0)); t=hitT;
    uint gg=fHash(seed^0x5bd1u,uint(t.c),uint(t.r)); RoofTone tone=roofTone(seed,age,p,N);
    // colour of this very tile
    vec3 c; vec2 nd; float rr; float w=t.part<0.5?l.A.x*0.5:l.A.w; vec4 gq=vec4(g.x/w,g.y/l.A.y,g.z/w,g.w/l.A.y); float flip=fByte(t.h,2)<0.5?-1.0:1.0;
    float cell=t.part<0.5?40.0+floor(fByte(t.h,3)*7.99):tileCell(tone,t.h,gg); tilePhoto(cell,t.q,gq,flip,c,nd,rr); vec3 tt=tileTint(t.h,gg);
    // dirt and leaves in the pans, moss where it stays damp
    vec4 mm=mask(p+float(seed&255u)*0.37,2.3), mb=mask(p+float(seed>>8u)*0.53,9.0);
    float ao=1.0, moss=0.0, ag=1.0-rel, ridge=min(min(e.x,e.y),e.z), soot=sootCloud(mm,mb,e.x);
    if(t.part<0.5){ float side=smoothstep(1.0,0.35,1.0)*0.0+smoothstep(0.30,0.72,abs(t.q.x)); ao=mix(0.62,0.26,side); if(ag<1.0) panDirt(c,nd,moss,ao,t.q,p,g,t.h,gg,tone,mm,mb,1.0-smoothstep(0.02,0.06,fw)); }
    else { float side=abs(t.q.x); ao=mix(1.0,0.55,side*side*side); ao*=mix(0.62,1.0,smoothstep(0.0,0.09,1.0-t.q.y+0.01)); moss=smoothstep(0.80,0.92,mm.g*0.55+mb.r*0.45+tone.north*0.14)*smoothstep(0.2,0.7,side+0.2)*0.55; }
    if(t.part>0.5) c*=tt; vec3 fl=vec3(0.0,0.8,1.0); 
    // far: the same tile, by its row and course, in the mean of its photograph; when tiles are smaller than a pixel, the mean of them all
    if(rel<0.999){ ivec2 id; float lost; rowsAt(l,vT,foot,L,v,fl,id,lost); uint h=fHash(seed,uint(id.x),uint(id.y)), g2=fHash(seed^0x5bd1u,uint(id.x),uint(id.y)); vec3 ct, mean=meanClay(tone); vec2 n0; float r0; 
      float one=(1.0-lost)*(1.0-smoothstep(0.5,1.2,foot.y/l.A.y)); if(one>0.0){ tilePhoto(tileCell(tone,h,g2),vec2(0.0,0.5),vec4(1.0,0.0,0.0,1.0),1.0,ct,n0,r0); mean=mix(mean,ct*tileTint(h,g2),one*0.85); }
      // no two rows are alike: rain, dust and sagging battens draw soft streaks down the slope, never narrower than two pixels
      float lk=clamp(log2(max(foot.x*2.2,l.A.x)/l.A.x),0.0,5.0), k0=floor(lk), sn=0.0; for(int i=0;i<2;i++){ float cw=l.A.x*exp2(k0+float(i)); sn+=(i==0?1.0-(lk-k0):lk-k0)*(vnoise(seed+uint(i+int(k0))*31u,vec2(vT.x/cw+0.5,vT.y/max(cw*12.0,foot.y*2.0)+float(i)*3.7))-0.5); }
      float amp=mix(0.30,0.65,lost); fl.x*=max(1.0+sn*amp,0.1); fl.y*=1.0+sn*amp*0.4; mean*=1.0+sn*0.22; c=mix(c,mean,ag); moss=mix(moss,smoothstep(0.55,0.85,mm.g*0.5+mb.r*0.45+tone.north*0.14)*0.22,ag); }
    c*=tone.tint*soot; c=aged(c,tone,mix(0.72+0.75*mm.r*fByte(gg,1),1.0,ag)); float mh=rel>0.0?surf(L_LICHEN,p*3.1+float(t.h&31u),g*3.1).h:0.5; c=mix(c,mossBrown(mm.b)*(0.6+0.8*mh),moss*0.7*mix(0.6,smoothstep(0.35,0.75,moss*0.5+mh*0.7),1.0-ag));
    // crusts of lichen, from a photograph, warmed by the dust in them
    float lm=smoothstep(0.56,0.80,mb.g*0.55+mm.r*0.40+tone.age*0.18-0.06)*(1.0-tone.fresh); if(lm>0.01&&rel>0.0){ Tex lt=surf(L_LICHEN,p*1.7+float(seed&63u),g*1.7); c=mix(c,lt.c*vec3(1.05,0.84,0.86),lm*0.40*rel*smoothstep(0.35,0.62,lt.h)); }
    vec4 eh=EDGE(p); float butt=t.part>0.5?(1.0-smoothstep(0.0,0.035,t.q.y))*rel:0.0; c=mix(c,vec3(0.200,0.118,0.078)*(0.75+0.5*mm.b)*tone.tint,butt);      // the sawn edge of the clay
    float mortar=t.part<0.5&&min(min(eh.x,eh.y),eh.z)<RW+0.05?1.0:0.0; c=mix(c,vec3(0.35,0.28,0.195)*(0.7+0.5*mm.b),mortar*rel);
    // light
    float aoFar=0.8, sv=1.0; vec3 Nfar=N;
    if(rel<0.999){ float D=fl.x, A=fl.z;
      // ridge, hips and open gable: a raised line of tiles bedded in pale mortar, with its own shadow, as wide as it is and never less than the pixel sees of it
      vec2 dn=ridge==e.x?ex:ridge==e.y?ey:ez; float fr=ridge==e.x?fe.x:ridge==e.y?fe.y:fe.z, cov=sat((0.175-ridge)/fr+0.5), toward=-dot(L.xy,dn), thrown=toward>0.0?min(0.115*toward/max(L.z,0.05),1.2):0.0, dark=sat((0.175+thrown-ridge)/fr+0.5)-cov;
      D*=1.0-0.92*sat(dark); fl.y*=1.0-0.35*sat(dark); float al=ridge==e.x?p.x:p.y*1.25+7.0; uint hr=fHash(seed,uint(int(floor(al/RL))),777u); vec3 rc=mix(mix(vec3(0.36,0.285,0.195),meanClay(tone)*1.15,0.30+0.45*fByte(hr,1)),vec3(0.330,0.228,0.146),smoothstep(0.3,1.0,max(foot.x,foot.y)/RL)); 
      float cg=sat((0.11-e.w)/fe.w+0.5)*0.8; rc*=0.80+0.4*mm.b; A=mix(A,1.0,max(cov,cg)); c=mix(c,rc,cov*ag); D=mix(D,max(L.z,0.0)*0.85+0.10*step(0.0,L.z),max(cov,cg)); fl.y=mix(fl.y,1.0,max(cov,cg));
      // the eave: a line of open tile ends, pale and lit from the front
      float ce=sat((0.075-vT.y)/max(foot.y,1e-3)+0.5)*step(-0.5,vT.y); c=mix(c,c*1.22,ce*ag); D=mix(D,max(max(L.z*0.8-L.y*0.45,0.0),D),ce*0.8);
      D=clamp(D,0.0,0.98); aoFar=fl.y; c*=mix(1.0,A,ag); if(L.z>0.0&&L.z<0.995){ vec3 side=normalize(N-uKeyDir*L.z); Nfar=normalize(uKeyDir*D+side*sqrt(1.0-D*D)); } }
#ifdef ROOF_SHADOW
    if(rel>0.02&&dist<140.0&&L.z>0.01){ float vis=1.0, st=0.0; vec2 dl=L.xy/L.z; float need=TOP-z; for(int i=1;i<=ROOF_SHADOW;i++){ float f=(float(i)-0.35)/float(ROOF_SHADOW); f*=f; float up=need*f+0.002; vec2 q=p+dl*need*f; if(length(dl*need*f)>1.4) break; Tile tq=t; float hz=H(l,q,EDGE(q),q-vT,tq); vis=min(vis,1.0-smoothstep(0.0,0.006+0.03*f,hz-(z+up))); if(vis<0.02) break; } sv=mix(sv,vis,rel); }
#endif
    { vec2 sg=lSag(l,p); nr.xy-=sg; Nfar=normalize(Nfar-M[0]*sg.x-M[1]*sg.y); } nr.xy+=nd*0.9*(1.0-ag); nr=normalize(nr); s.N=normalize(mix(Nfar,normalize(M*nr),rel)); s.sunVis=sv; s.ao=mix(aoFar,ao,rel); s.albedo=c; s.rough=clamp(mix(0.86,rr*0.35+0.58,1.0-ag),0.5,1.0); s.spec=0.035;
    if(rel>0.5) s.Ng=N;
  } else {
    int id=kind==3?L_METAL:kind==4?L_PLASTER_C:L_PAVING_BRICK; vec2 o=vec2(float(seed&255u),float(seed>>8u))*0.31; vec4 m=mask(vT+o,7.0); Tex t=surf2(id,vT+o,g,m.r,1.1,0.83); s.albedo=t.c*(0.75+0.5*m.g); 
    if(kind==3){ s.albedo=t.c*vec3(0.95,1.0,1.06); s.metal=0.0; } s.N=normalize(M*normalize(vec3(t.n.xy,t.n.z))); s.rough=t.r; }
  s.albedo*=vC.rgb; s.ao*=vC.a; outColor=litSurface(s,cameraPosition);
}`;

// Mean share of direct sun that a tiled roof returns, against a flat one, by sun direction (r), and how much of the sky it sees (g). Measured on the lattice itself.
export function roofSunTable(n = 24) {
  const K = KINDS[0], G = 28, NX = G, NY = 20, W = K.P * 2, D = K.E * 2, z = new Float32Array(NX * NY);
  const hAt = (u, v) => {                                       // same shapes as lHeight, no accidents
    const c = Math.round(u / K.P), r = Math.floor(v / K.E), s = v - r * K.E, w = K.wb + (K.wh - K.wb) * s / K.L, q = (u - c * K.P) / w;
    return Math.abs(q) < 1 ? K.lap * (1 - 0.75 * s / K.E) + 0.005 + K.R * w / K.wb * Math.sqrt(1 - q * q) : 0.016 * (1 - 0.8 * s / K.E); };
  const at = (u, v) => hAt(((u % W) + W) % W, ((v % D) + D) % D), e = 0.003; const pts = [];
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const u = (i + 0.5) / NX * W, v = (j + 0.5) / NY * D, h = at(u, v), nx = -(at(u + e, v) - at(u - e, v)) / (2 * e), ny = -(at(u, v + e) - at(u, v - e)) / (2 * e), l = Math.hypot(nx, ny, 1); pts.push([u, v, h, nx / l, ny / l, 1 / l, Math.abs((u - Math.round(u / K.P) * K.P)) < K.wb ? 1 : 0.72]); }
  const out = new Uint8Array(n * n * 4), sky = [0, 0];
  const vis = (p, x, y, zz) => { const top = 0.115; for (let k = 1; k <= 14; k++) { const t = (top - p[2]) * (k / 14) / zz; if (Math.hypot(x, y) * t > 1.2) break; if (at(p[0] + x * t, p[1] + y * t) > p[2] + zz * t + 0.003) return 0; } return 1; };
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    let x = (i + 0.5) / n * 2 - 1, y = (j + 0.5) / n * 2 - 1; const r = Math.hypot(x, y); if (r > 0.995) { x *= 0.995 / r; y *= 0.995 / r; } const zz = Math.sqrt(Math.max(0.01, 1 - x * x - y * y)); let a = 0, w = 0;
    for (const p of pts) { const d = Math.max(0, p[3] * x + p[4] * y + p[5] * zz); w += p[6]; if (d > 0) a += p[6] * d * vis(p, x, y, zz); }
    const o = (j * n + i) * 4; out[o] = Math.min(255, 255 * a / w / zz); if (r < 0.98) { sky[0] += a / w; sky[1] += zz; } }
  const g = Math.round(255 * sky[0] / sky[1]); for (let i = 0; i < n * n; i++) { out[i * 4 + 1] = g; out[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(out, n, n); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
