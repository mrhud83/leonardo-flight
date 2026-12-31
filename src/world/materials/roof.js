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
  vec3 p=vec3((id+uv)*cs,0.0); c=textureGrad(tKC,p,gg.xy,gg.zw).rgb; vec4 d=textureGrad(tKD,p,gg.xy,gg.zw); n=(d.xy*2.0-1.0)*vec2(flip,1.0); r=d.z; c.g=min(c.g,c.r*0.93); c.b=min(c.b,c.g*0.84); }      // fired clay is never blue; grey scans are pulled to dust
struct RoofTone { vec3 tint; float age; float patchy; float fresh; float north; };
// one town, one clay: houses differ little, by age and by kiln
vec3 houseClay(uint seed){ uint h=fHash(seed,733u,5u); float a=fByte(h,0), b=fByte(h,1); vec3 c=mix(vec3(1.05,0.97,0.90),vec3(0.98,1.00,0.95),b);
  if(a<0.17) c*=vec3(1.07,1.10,1.05); else if(a<0.36) c*=vec3(0.86,0.85,0.84); else if(a<0.52) c*=vec3(0.95,0.98,0.97); return c*mix(0.93,1.08,fByte(h,2)); }
// town-scale and roof-scale variation: each roof has its own clay and age, with repaired patches of newer tile
RoofTone roofTone(uint seed, float age, vec2 uv, vec3 Nw){ RoofTone t; uint h=fHash(seed,401u,9u), g=fHash(seed,402u,11u);
  t.tint=mix(vec3(0.97,0.99,0.98),vec3(1.03,1.0,0.95),fByte(h,0))*mix(0.88,1.12,fByte(h,1)*0.6+fByte(g,1)*0.4); 
  vec2 o=vec2(fByte(h,3),fByte(g,0))*61.0; vec4 m=mask(uv+o,17.0), m2=mask(uv*vec2(1.0,0.55)+o.yx,6.3);
  t.patchy=(m.r-0.5)*0.75+(m2.r-0.5)*0.55; t.north=sat(-Nw.z*1.6+0.35); t.age=sat(age+0.16*(t.north-0.5));
  t.fresh=fByte(g,2)<0.42?smoothstep(0.66,0.70,mask(floor(uv/vec2(0.3,0.355))*vec2(0.3,0.355)+o*1.7,11.0).r+0.05*fByte(g,3)):0.0; t.tint*=houseClay(seed); return t; }
// The pans carry the water, and everything it leaves: earth and leaves against the cover tiles and behind every lap, lichen on some, moss where silt stays wet, a cracked one here and there.
// q place on the pan (-1..1, 0..1 from the butt), p roof in metres, gm its derivatives; fine 1 near .. 0 when a pan is a few pixels
void panDirt(inout vec3 c, inout vec2 nd, inout float moss, inout float ao, vec2 q, vec2 p, vec4 gm, uint h, uint gg, RoofTone tone, vec4 mm, vec4 mb, float fine){
  Tex so=surf(L_SOIL,p*1.9+float(h&31u)*0.37,gm*1.9), li=surf(L_LICHEN,rot2(p,fByte(gg,2)*6.28)*2.3+float(h&63u)*0.21,gm*2.3); float side=abs(q.x), wet=mm.g*0.55+mb.r*0.45+tone.north*0.16;
  c*=mix(0.66,1.28,fByte(gg,3))*mix(vec3(1.10,0.97,0.86),vec3(0.92,1.02,1.06),fByte(gg,0)); 
  float crust=fByte(gg,1)*0.75+tone.age*0.35+(mb.g-0.5)*0.5; c=mix(c,li.c*vec3(1.10,1.03,0.94),sat(crust)*0.80*smoothstep(0.42,0.66,li.h+(crust-0.5)*0.30)*(1.0-0.6*tone.fresh));
  float bank=smoothstep(0.42,0.86,side+(so.h-0.5)*0.34+(mm.r-0.5)*0.35)*0.85, lap=smoothstep(0.62,1.0,q.y+(so.h-0.5)*0.35+(mm.b-0.5)*0.25)*0.75, silt=sat(max(bank,lap)*mix(0.45,1.25,fByte(h,1))); c=mix(c,so.c*vec3(1.15,1.05,0.92)*(0.6+0.7*so.h),silt); nd=mix(nd,so.n.xy*1.4,silt); ao*=mix(1.0,0.55+0.45*so.h,silt*fine);
  moss=sat(smoothstep(0.50,0.72,wet+silt*0.20+(so.h-0.5)*0.30))*mix(0.25,1.0,silt);
  if(fByte(gg,2)>0.93&&fine>0.0){ float a=(fByte(h,2)-0.5)*1.6, k=q.y-0.45-q.x*a*0.5-0.05*sin(q.x*9.0+float(h&7u))-0.02*sin(q.x*31.0), cr=1.0-smoothstep(0.006,0.022,abs(k)); c*=1.0-0.78*cr*fine; ao*=1.0-0.5*cr*fine; c*=k>0.0?1.10:0.94; } }
// two centuries of lichen, soot and dust: a thin grey-brown film that takes the orange down, thinner on new tile and on the crowns that rain washes. k 0..1
vec3 aged(vec3 c, RoofTone t, float k){ float l=dot(c,vec3(0.30,0.55,0.15)); vec3 f=mix(vec3(0.118,0.098,0.078),vec3(0.205,0.172,0.134),sat(l*4.0-0.2)); return mix(c,f,sat((0.30+0.32*t.age+0.35*t.patchy)*k*(1.0-0.7*t.fresh))); }
float tileCell(RoofTone t, uint h, uint g){ float a=fByte(h,1)*0.62+fByte(g,3)*0.38; float x=a*1.28-0.14-t.patchy*0.62-(t.age-0.55)*0.24; 
  x=mix(x,0.66+0.34*a,t.fresh); return clamp(floor(sat(x)*KN),0.0,KN-1.0); }
vec3 tileTint(uint h, uint g){ float a=fByte(g,0), b=mix(0.70,1.30,fByte(g,2)); vec3 c=a<0.40?vec3(1.08,1.0,0.90):a<0.62?vec3(1.06,0.94,0.93):a<0.80?vec3(1.12,1.20,1.10):vec3(0.74,0.71,0.67); return mix(vec3(1.0),c,0.55+0.45*fByte(h,3))*b; }   // orange, pink, straw, brown, tile by tile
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
// a tiled roof whose rows are only a few pixels wide: sunlit flank, shaded flank, the shadow each row throws on the next, the dark pan between, averaged over the pixel.
// returns the light on the roof (what dot(N,L) would be), how much sky it sees, and the share of pan in the pixel
vec3 rowsAt(Lat l, vec2 p, vec2 foot, vec3 L){ p.x-=lDrift(l,p);
  float P=l.A.x, w=0.5*(l.A.w+l.B.x), R=l.B.y, z0=0.012, wide=mix(clamp(foot.x*1.15,0.012,P),P,smoothstep(P*0.24,P*0.42,foot.x)), k=max(abs(L.x),1e-3), sl=L.z/k, reach=z0+sqrt(R*R+w*w*sl*sl), sg=L.x<0.0?-1.0:1.0; vec3 sum=vec3(0.0);
  for(int i=0;i<6;i++){ float x=p.x+((float(i)+0.5)/6.0-0.5)*wide, c=floor(x/P+0.5); uint hc=fHash(l.seed,uint(int(c)),90001u); float d=x-(c+(fByte(hc,0)-0.5)*0.10)*P, q=clamp(d/w,-0.985,0.985); bool top=abs(d)<w; float h=sqrt(1.0-q*q);
    vec3 n=top?normalize(vec3(q/w,0.0,h/R)):vec3(0.0,0.0,1.0); float z=top?z0+R*h:z0, far=top||d*sg>0.0?P-d*sg:-d*sg, sh=smoothstep(-0.014,0.014,z-(reach-sl*far)); if(!top&&d*sg<0.0) sh=smoothstep(-0.014,0.014,z-(reach+sl*d*sg)); float al=top?1.0:0.66;
    sum+=vec3(max(dot(n,L),0.0)*sh*al,top?mix(0.62,1.0,h):0.34,al); }
  sum/=6.0; uint h0=fHash(l.seed,uint(int(floor(p.x/P+0.5))),90001u); float y=fract((p.y-(fByte(h0,1)-0.5)*0.14-lWob(l,p.x))/l.A.y)*l.A.y, fy=clamp(foot.y,0.01,l.A.y);        // course steps: a line of shade, or of light, at every butt
  float run=min(0.030*abs(L.y)/max(L.z,0.12),l.A.y*0.8), line=mix(1.0-smoothstep(run-fy*0.5,run+fy*0.5,L.y>0.0?l.A.y-y:y),run/l.A.y,smoothstep(0.22,0.46,fy/l.A.y)); sum.x*=L.y>0.0?1.0-0.85*line:1.0+min(0.55*line/max(L.z,0.25),0.9); return sum; }
const float RW=${RIDGE.w}, RR=${RIDGE.R}, RL=${RIDGE.L}, TOP=0.128;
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
  int kind=int(vRoof.z+0.5); uint seed=uint(vRoof.x+0.5)+uint(vRoof.y+0.5)*256u; float age=vRoof.w/255.0; vec4 e=vEdge;
  Surface s=nibSurface(vP,N,cameraPosition); s.Ng=N;
  vec3 v=vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.06)), L=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N));
  if(kind<3){
    Lat l=latticeOf(kind,seed,age); Tile t; t.q=vec2(0.0); t.h=0u; t.c=0; t.r=0; vec2 p=vT; float rel=1.0-smoothstep(0.045,0.115,fw), z=0.0;
    vec4 ed=vec4(0.0); // how the edge distances change with p, from the derivatives of the interpolants
    mat2 J=mat2(g.x,g.y,g.z,g.w); float dj=J[0][0]*J[1][1]-J[1][0]*J[0][1]; vec2 ex=vec2(0.0),ey=vec2(0.0),ez=vec2(0.0);
    if(abs(dj)>1e-14&&min(min(e.x,e.y),e.z)<0.6){ mat2 I=inverse(J); ex=vec2(dFdx(e.x),dFdy(e.x))*I; ey=vec2(dFdx(e.y),dFdy(e.y))*I; ez=vec2(dFdx(e.z),dFdy(e.z))*I; }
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
    float ao=1.0, moss=0.0, ag=smoothstep(0.12,0.36,fw);
    if(t.part<0.5){ float side=smoothstep(1.0,0.35,1.0)*0.0+smoothstep(0.30,0.72,abs(t.q.x)); ao=mix(0.62,0.26,side); if(ag<1.0) panDirt(c,nd,moss,ao,t.q,p,g,t.h,gg,tone,mm,mb,1.0-smoothstep(0.02,0.06,fw)); }
    else { float side=abs(t.q.x); ao=mix(1.0,0.55,side*side*side); ao*=mix(0.62,1.0,smoothstep(0.0,0.09,1.0-t.q.y+0.01)); moss=smoothstep(0.80,0.92,mm.g*0.55+mb.r*0.45+tone.north*0.14)*smoothstep(0.2,0.7,side+0.2)*0.55; }
    // far: the mean of tiles smaller than a pixel, but clusters stay
    if(ag>0.0){ float lv=clamp(log2(fw/0.095),0.0,6.0), l0=floor(lv); vec3 far=vec3(0.0); float cellF=0.0;
      for(int i=0;i<2;i++){ float sz=0.33*exp2(l0+float(i)); ivec2 q=ivec2(floor(p/sz+vec2(3.0,7.0)*float(i))); uint h=fHash(seed+uint(int(l0)+i)*977u,uint(q.x),uint(q.y)); float wt=i==0?1.0-(lv-l0):lv-l0;
        far+=wt*mix(vec3(1.0),mix(0.72,1.30,fByte(h,0))*mix(vec3(1.05,0.99,0.93),vec3(0.94,1.02,1.08),fByte(h,1)),0.75*exp2(-0.62*(l0+float(i)))+0.10); }
      float k=-tone.patchy*1.1-(tone.age-0.55)*0.35; vec3 mean=mix(vec3(0.226,0.137,0.091),k>0.0?vec3(0.300,0.186,0.122):vec3(0.128,0.092,0.064),sat(abs(k))); mean=mix(mean,vec3(0.292,0.184,0.124),tone.fresh); 
      c=mix(c,mean*far*0.94,ag); tt=mix(tt,vec3(1.0),ag); moss=mix(moss,smoothstep(0.55,0.85,mm.g*0.5+mb.r*0.45+tone.north*0.14)*0.30,ag); }
    c*=tt*tone.tint; c=aged(c,tone,mix(0.72+0.75*mm.r*fByte(gg,1),1.0,ag)); vec3 mossC=mix(vec3(0.074,0.070,0.036),vec3(0.140,0.128,0.072),mm.b); float mh=rel>0.0?surf(L_LICHEN,p*3.1+float(t.h&31u),g*3.1).h:0.5; c=mix(c,mossC*(0.6+0.8*mh),moss*0.8*mix(0.6,smoothstep(0.35,0.75,moss*0.5+mh*0.7),1.0-ag));
    // grey and ochre crusts of lichen, from a photograph
    float lm=smoothstep(0.56,0.80,mb.g*0.55+mm.r*0.40+tone.age*0.18-0.06)*(1.0-tone.fresh); if(lm>0.01){ Tex lt=surf(L_LICHEN,p*1.7+float(seed&63u),g*1.7); c=mix(c,lt.c*vec3(1.12,1.05,0.98),lm*0.55*smoothstep(0.35,0.62,mix(lt.h,0.6,ag))); }
    vec4 eh=EDGE(p); float butt=t.part>0.5?(1.0-smoothstep(0.0,0.035,t.q.y))*rel:0.0; c=mix(c,vec3(0.200,0.118,0.078)*(0.75+0.5*mm.b)*tone.tint,butt);      // the sawn edge of the clay
    float mortar=t.part<0.5&&min(min(eh.x,eh.y),eh.z)<RW+0.05?1.0:0.0; c=mix(c,vec3(0.33,0.30,0.245)*(0.7+0.5*mm.b),mortar*(1.0-ag));
    // light
    float aoFar=0.8, sv=1.0; vec3 Nfar=N;
    if(rel<0.99){ vec2 foot=vec2(length(vec2(g.x,g.z)),length(vec2(g.y,g.w))); vec3 rw=rowsAt(l,p,foot,L); float D=rw.x, rake=1.0-sat(L.z);
      // rows are never quite alike: streaks up the slope that stay as wide as a pixel or two at every distance
      float lk=clamp(log2(max(foot.x,0.05)/0.10),0.0,4.0), k0=floor(lk); for(int i=0;i<2;i++){ float cw=l.A.x*exp2(k0+float(i)), wt=i==0?1.0-(lk-k0):lk-k0; uint h=fHash(seed+uint(i+int(k0))*31u,uint(int(floor(p.x/cw))),uint(int(floor(p.y/(cw*7.0)+fByte(fHash(seed,uint(int(floor(p.x/cw))),7u),0)*3.0)))); D*=1.0+wt*(fByte(h,1)-0.5)*(0.30+0.75*rake)*exp2(-1.1*(k0+float(i))); }
      D=clamp(D,0.0,0.98); aoFar=rw.y; c*=mix(1.0,rw.z/0.86,(1.0-rel)); if(L.z>0.0&&L.z<0.995){ vec3 side=normalize(N-uKeyDir*L.z); Nfar=normalize(uKeyDir*D+side*sqrt(1.0-D*D)); } }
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
