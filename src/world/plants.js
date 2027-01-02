// Draws the trees of the Arno basin. Meshes, leaf cards and far views come from data/common/trees (tools/geo/trees_bake.py); this file lights them,
// lets the sun through the leaves, moves them with the wind from the passed time, casts their shadows and crosses from mesh to far view without a jump.
// createPlants({ engine, mats, base, quality }) -> { ready, group, add(rows), update(camera, dt), setTime(t), setWind(x, z, gust), stats, dispose() }
// rows: Float32Array of [x, y, z, scale, turn, species], one call per ground square; every call is one culled batch.
import * as THREE from 'three';
import { surfGLSL } from './materials/surf.glsl.js';
import { createMeadow } from './materials/meadow.js';
import { createLitter } from './materials/litter.js';

// mesh radius in metres, most trees drawn as meshes, radius of far trees that cast shadows
const Q = { low: [0, 0, 0], medium: [60, 110, 350], high: [110, 240, 900], ultra: [220, 900, 1800], cine: [520, 9000, 5000] };
const FACE = /* glsl */`
uniform vec4 uGale; uniform vec3 uEye; uniform float uNear;
float tH(float n){ return fract(sin(n*12.9898)*43758.5453); }
// no two trees alike: width and height by the tree's own number. A vine keeps its size, its garland must reach the next tree
float kindOf(float z){ return mod(z,32.0); }      // iDat.z = kind + 32 x shape
vec2 own(float r, float k){ return k>6.5&&k<7.5?vec2(1.0):vec2(mix(0.72,1.24,tH(r*17.0+1.0)),mix(0.76,1.22,tH(r*17.0+1.0)*0.55+tH(r*31.0+2.0)*0.45)); }
float tV(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); vec4 a=vec4(0.0,1.0,57.0,58.0)+dot(i,vec3(1.0,57.0,113.0)), b=a+113.0; vec4 u=fract(sin(mod(a,6283.0))*4375.85), v=fract(sin(mod(b,6283.0))*4375.85), w=mix(u,v,f.z); vec2 q=mix(w.xy,w.zw,f.y); return mix(q.x,q.y,f.x); }
// leaves as they are out of doors: duller and browner than the scans
vec3 calm(vec3 c, float r, float k){ float l=dot(c,vec3(0.21,0.72,0.07)); vec3 t=k==0.0?vec3(1.04,1.0,0.70):k==5.0?vec3(0.86,1.0,0.48):k==1.0||k==8.0||k==11.0?vec3(0.90,1.0,0.62):vec3(1.04,1.0,0.50); return mix(c,l*t,0.42)*mix(vec3(0.60,0.68,0.70),vec3(1.02,0.90,0.80),r)*mix(0.80,1.05,tH(r*53.0)); }
// share of the mesh in the cross-over: 1 near, 0 far
float nearShare(vec3 p){ return uNear<1.0?0.0:1.0-smoothstep(uNear*0.80,uNear*0.97,distance(p,uEye)); }
`;
const CALM = 'float tH(float n){ return fract(sin(n*12.9898)*43758.5453); }\n' + FACE.slice(FACE.indexOf('vec3 calm('), FACE.indexOf('// share of the mesh'));
const NEAR_VERT = /* glsl */`
in vec4 iPos; in vec4 iDat; in vec3 tint; ${FACE}
out vec3 vP; out vec3 vN; out vec2 vT; out vec3 vC; out float vK; out float vY; flat out float vS; flat out float vR; out float vD;
void main(){ float c=iDat.x, s=iDat.y; float kd=kindOf(iDat.z); vec2 oz=own(iDat.w,kd); vec3 p=position*iPos.w*oz.xyx; { float lump=tV(position*vec3(1.1,1.4,1.1)+iDat.w*37.0)-0.5, rr=length(position.xz); if(kd!=7.0) p*=1.0+lump*0.30*smoothstep(0.25,1.2,rr); } vec3 w=vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c), n=vec3(normal.x*c-normal.z*s,normal.y,normal.x*s+normal.z*c); vS=kd; vR=iDat.w; vD=length(position.xz)*0.55+position.y*0.16;
  // the whole tree leans and swings, branches move against each other, leaves tremble
  float t=uGale.w, v=length(uGale.xy)+uGale.z, r=iDat.w*6.2832, hgt=max(p.y,0.0); vec2 d=uGale.xy/max(length(uGale.xy),0.1); float stiff=vS==1.0?0.7:vS==7.0?0.25:1.0; vec2 cr=iPos.xz*0.05;
  float swing=(0.45+0.55*sin(t*(1.1-0.02*min(hgt,12.0))+r+dot(cr,d)))*v*0.0011*hgt*hgt/(1.0+hgt*0.09)*stiff; float limb=sin(t*2.1+w.x*0.9+w.z*1.1+r)*0.6+sin(t*3.3+w.y*1.3+r*2.0)*0.4; float rad=length(p.xz);
  w.xz+=d*swing; w+=(vec3(d.x,0.0,d.y)*0.6+n*0.5)*limb*0.010*v*min(rad+0.2,3.0)*stiff;
#ifdef LEAF
  w+=n*sin(t*7.7+dot(position,vec3(5.1,3.7,4.3))+uv.x*23.0)*0.006*min(v,8.0)*iPos.w;
  vC=tint*(255.0/42.0)*mix(0.55,1.12,smoothstep(0.25,0.75,tV(position*1.9+iDat.w*11.0)));
#else
  vC=vec3(1.0);
#endif
  w+=iPos.xyz; vP=w; vN=n; vT=uv; vY=p.y; vK=nearShare(iPos.xyz); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0); }`;
const LEAF_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec3 vC; in float vK; in float vY; flat in float vS; flat in float vR; in float vD; layout(location=0) out vec4 outColor; uniform sampler2D tTwig; uniform sampler2D tTwigN;
${CALM}
void main(){ if(NIB_NOISE>=vK) discard; vec2 g=vec2(dFdx(vT.x),dFdy(vT.x)); float lod=max(length(dFdx(vT)),length(dFdy(vT)))*2048.0; vec4 a=texture(tTwig,vT); float cut=mix(0.42,0.10+0.80*fract(NIB_NOISE*5.17+vR+vT.x*3.0),smoothstep(0.8,3.0,log2(max(lod,1.0))));      // leaves smaller than a pixel let part of the light through, they do not close to a sheet
  if(a.a<cut) discard;
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP), F=normalize(cross(dFdx(vP),dFdy(vP))); if(dot(F,V)<0.0) F=-F; vec3 q=texture(tTwigN,vT).xyz*2.0-1.0;
  vec3 dp1=dFdx(vP), dp2=dFdy(vP); vec2 du1=dFdx(vT), du2=dFdy(vT); float det=du1.x*du2.y-du2.x*du1.y; vec3 T=normalize((dp1*du2.y-dp2*du1.y)*(det<0.0?-1.0:1.0)+1e-9), B=normalize((dp2*du1.x-dp1*du2.x)*(det<0.0?-1.0:1.0)+1e-9);
  Surface s=nibSurface(vP,N,cameraPosition); vec3 L=normalize(F*max(q.z,0.3)+T*q.x-B*q.y); s.N=normalize(N*1.05+L*0.75); s.N=normalize(s.N+V*max(0.0,0.38-dot(s.N,V))); s.Ng=s.N;                      // crown shape first, single leaves second
  bool pet=vS==2.0; s.albedo=pet?a.rgb*vC*mix(vec3(0.42,0.36,0.30),vec3(0.80,0.73,0.70),smoothstep(0.3,1.1,vD)):calm(a.rgb*vC,vR,vS); s.trans=s.albedo*(pet?vec3(0.42,0.38,0.35):vS==1.0||vS==8.0||vS==11.0?vec3(0.30,0.36,0.14):vS==0.0?vec3(0.45,0.50,0.28):vec3(0.72,0.80,0.30)); s.rough=vS==0.0||vS==11.0?0.66:0.76; s.spec=vS==1.0?0.008:vS==0.0||vS==11.0?0.018:0.014; s.shadowSoft=0.02;
  if(vS==0.0){ float side=smoothstep(0.50,0.74,a.b/max(a.g,0.004)); s.albedo=a.rgb*vC*mix(vec3(0.84,0.92,0.94),vec3(1.06,0.98,0.90),vR); s.trans=s.albedo*vec3(0.34,0.44,0.16)*(1.0-0.5*side); s.rough=mix(0.50,0.88,side); s.spec=mix(0.030,0.006,side); }      // olive: the card says which side of a leaf lies up, waxy green or silver felt
  if(vS==1.0){ s.albedo*=0.86; s.trans*=0.40; }
  s.ao=clamp(mix(0.30,1.0,smoothstep(0.15,1.5,vD))*(0.42+0.40*dot(N,vec3(0.0,1.0,0.0))*0.5+0.30*smoothstep(0.0,1.6,vY)+0.12*dot(N,V)),0.12,1.0); outColor=litSurface(s,cameraPosition); }`;
const BARK_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec3 vC; in float vK; in float vY; flat in float vS; layout(location=0) out vec4 outColor;
${surfGLSL}
void main(){ if(NIB_NOISE>=vK) discard; vec3 N=normalize(vN); vec4 g=vec4(dFdx(vT),dFdy(vT)); bool pine=vS==8.0; Tex t; if(pine) t=surf(L_BARK_PINE,vT,g); else t=surf(L_BARK_GREY,vT,g); mat3 M=frameOf(N,vP,vT); Surface s=nibSurface(vP,N,cameraPosition); s.N=normalize(M*normalize(vec3(t.n.xy*1.1,1.0)));
  vec3 c=t.c*(pine?vec3(1.0):vS==0.0?vec3(1.05,1.05,1.0):vS==5.0?vec3(1.7,1.7,1.55):vec3(0.85)); s.albedo=c; s.rough=0.92; s.ao=(0.55+0.45*t.h)*mix(0.7,1.0,smoothstep(0.0,0.5,vY)); s.spec=0.03; outColor=litSurface(s,cameraPosition); }`;
// ---- far views: a card turned to the eye, showing the nearest of 16 photographs of the same mesh
const FAR_VERT = /* glsl */`
in vec4 iPos; in vec4 iDat; uniform vec4 uKind[45]; ${FACE}
out vec3 vP; out vec2 vQ; out vec3 vF; flat out vec4 vD; flat out vec2 vH; out float vK; flat out vec3 vX; flat out vec3 vY; flat out vec3 vO; flat out float vG;
void main(){ int k=int(kindOf(iDat.z)+0.5); vec2 oz=own(iDat.w,float(k)); vec3 kh=uKind[k*3+int(iDat.z/32.0)].xyz; float hf=kh.x*iPos.w*oz.x, hh=kh.y*iPos.w*oz.y, st=oz.y/oz.x; vec3 o=iPos.xyz+vec3(0.0,hh*0.5,0.0);
#ifdef SHADOW
  vec3 f=vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]);
#else
  vec3 f=normalize(cameraPosition-o);
#endif
  vec3 x=cross(vec3(0.0,1.0,0.0),f); float l=length(x); x=l>0.02?x/l:vec3(iDat.x,0.0,iDat.y); vec3 y=cross(f,x); vec2 q=position.xy; vec3 w=o+(x*q.x*kh.z+y*q.y*st)*hf; float t=uGale.w, v=length(uGale.xy)+uGale.z, up=max(w.y-iPos.y,0.0); vec2 d=uGale.xy/max(length(uGale.xy),0.1);
  if(k!=10) w.xz+=d*(0.45+0.55*sin(t*(1.1-0.02*min(up,12.0))+iDat.w*6.2832+dot(iPos.xz*0.05,d)))*v*0.0011*up*up/(1.0+up*0.09)*(k==1?0.7:k==7?0.25:1.0);
  vK=nearShare(iPos.xyz); if(k==10) vK=0.0; vP=w; vQ=q; vF=f; vD=vec4(iDat.xy,float(k),iDat.w); vG=float(k*3+int(iDat.z/32.0)); vH=vec2(hf*kh.z,hh); vX=x; vY=y; vO=o; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0); if(vK>=1.0) gl_Position=vec4(2.0,2.0,2.0,1.0); }`;
const FAR_PICK = /* glsl */`
in vec3 vP; in vec2 vQ; in vec3 vF; flat in vec4 vD; flat in vec2 vH; in float vK; flat in vec3 vX; flat in vec3 vY; flat in vec3 vO; flat in float vG; uniform sampler2D tFar; uniform sampler2D tFarN;
float f2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); vec4 a=fract(sin(mod(vec4(0.0,1.0,57.0,58.0)+dot(i,vec2(1.0,57.0)),6283.0))*4375.85); vec2 q=mix(a.xy,a.zw,f.y); return mix(q.x,q.y,f.x); }
// which photograph: turn 0..7 and height 0..1, the choice between neighbours made by a random number so that they melt together
vec4 pick(float r1, float r2, out float a, out float e){ vec3 f=vF; vec2 l=vec2(f.x*vD.x+f.z*vD.y,-f.x*vD.y+f.z*vD.x); float t=atan(l.x,l.y)/0.7853982; float b=floor(t+smoothstep(0.25,0.75,r1)); float el=asin(clamp(f.y,-1.0,1.0))*57.29578; float h=step(r2,clamp((el-20.0)/22.0,0.0,1.0)); b=mod(b,8.0); a=b*0.7853982; e=h>0.5?0.8726646:0.2094395; 
  vec2 bend=vD.z==7.0||vD.z==1.0?vec2(0.0):(vec2(f2(vQ*2.6+vD.w*71.0),f2(vQ*2.6+vD.w*71.0+19.0))-0.5)*0.14*smoothstep(-0.75,-0.25,vQ.y);      // the same photograph, another outline on every tree
  float sq=1.0; if(vD.z==1.0||vD.z==5.0){ float k=vD.z==1.0?1.0:0.7, sd=vQ.x<0.0?0.0:0.47; sq=1.0+k*(0.26*(fract(vQ.y*8.0+sd+vD.w*13.0+f2(vec2(vQ.x*1.7+vD.w*9.0,vQ.y*4.0))*1.3)-0.5)+0.16*(fract(vQ.y*19.0+sd*1.7+vD.w*29.0+f2(vec2(vQ.x*3.1,vQ.y*9.0+vD.w*40.0))*1.2)-0.5)); }      // cypress and poplar: the outline is made of upright tufts, each leaning out at its tip
  vec2 uv=clamp(vec2((vQ.x+bend.x)/sq,-vQ.y-bend.y),-0.999,0.999)*0.5+0.5; float lx=length(vec2(dFdx(vQ.x),dFdy(vQ.x))), ly=length(vec2(dFdx(vQ.y),dFdy(vQ.y))), px=max(ly,sqrt(lx*ly))*64.0, m=min(log2(max(px,1.0)),4.0), pad=0.5*exp2(m)/128.0; uv=clamp(uv,pad,1.0-pad); return vec4((vec2(b+h*8.0,floor(vG+0.5))+uv)/vec2(16.0,45.0),m,px); }`;
const FAR_FRAG = /* glsl */`
#include <nib_pars>
layout(location=0) out vec4 outColor; ${FAR_PICK}
${CALM}
uniform sampler2D tTwig; uniform float uNear; const ivec3 CARD[15]=ivec3[](ivec3(0,1,2),ivec3(3,4,3),ivec3(14,15,14),ivec3(7,8,8),ivec3(5,6,5),ivec3(7,8,7),ivec3(12),ivec3(5,7,10),ivec3(13),ivec3(8,6,10),ivec3(5,6,8),ivec3(6,8,6),ivec3(9),ivec3(10,11,10),ivec3(8,5,15));      // as KIND in bake_plants.py
// a sprig in every cell of a slanting net over the crown, each turned its own way: colour and cover
vec4 sprig(vec2 w, float cell, float sd, int sp, float lod){ float ca=cos(sd), sa=sin(sd); w=mat2(ca,sa,-sa,ca)*w/cell+sd*3.7; vec2 i=floor(w), f=w-i-0.5; float h=fract(sin(dot(i,vec2(12.9898,78.233))+vD.w*91.0+sd)*43758.5453), a=h*6.2832; f+=(vec2(fract(h*17.3),fract(h*41.7))-0.5)*0.30; f=mat2(cos(a),sin(a),-sin(a),cos(a))*f*0.92+0.5; if(any(lessThan(f,vec2(0.01)))||any(greaterThan(f,vec2(0.99)))) return vec4(0.0); int c=CARD[sp][int(h*2.999)]; return textureLod(tTwig,(vec2(float(c&3),float(c>>2))+f)*0.25,lod)*vec4(vec3(0.8+0.5*fract(h*7.7)),1.0); }
void main(){ float n=NIB_NOISE; if(n<vK) discard; float a,e; vec4 q=pick(fract(n*7.13+vD.w),fract(n*13.7+vD.w*3.1),a,e); vec4 c=textureLod(tFar,q.xy,q.z); float need=mix(0.42,0.12+0.5*fract(n*3.77+0.31),smoothstep(1.0,4.0,q.w)); float gap=f2(vQ*7.5+vD.w*133.0), clmp=f2(vQ*3.4+vD.w*57.0); need+=0.34*smoothstep(0.55,0.95,gap)*smoothstep(-0.6,0.0,vQ.y); if(c.a<need) discard;
  vec3 m=textureLod(tFarN,q.xy,q.z).xyz*2.0-1.0; float ca=cos(a), sa=sin(a), ce=cos(e), se=sin(e); vec3 f=vec3(sa*ce,se,ca*ce), x=vec3(ca,0.0,-sa), y=cross(f,x), k=normalize(x*m.x+y*m.y+f*m.z+1e-5), N=vec3(k.x*vD.x-k.z*vD.y,k.y,k.x*vD.y+k.z*vD.x);
  // the photograph has 128 points for a whole tree: seen nearer than that, single leaves stand in for it
  int kd=int(vD.z+0.5); float leafy=uNear>1.0&&kd!=10&&c.g>c.r*0.96?1.0-smoothstep(1.1,2.2,q.w+0.5*(n-0.5)):0.0; if(leafy>0.5){ vec2 wp=vQ*vH.x/(kd==1||kd==5?0.9:1.0); float cell=kd==0?0.62:kd==1||kd==5?0.75:0.85, lod=log2(max(max(length(dFdx(vP)),length(dFdy(vP)))*512.0/cell,1.0)), cut=mix(0.42,0.22,smoothstep(1.0,3.0,lod)); wp.x+=vD.w*40.0;
    vec4 l1=sprig(wp,cell,0.4,kd,lod), l2=sprig(wp,cell*0.93,1.7,kd,lod), l3=sprig(wp,cell*1.1,2.9,kd,lod); vec4 L=l1.a>cut?l1:l2.a>cut?l2*vec4(vec3(0.80),1.0):l3.a>cut?l3*vec4(vec3(0.62),1.0):vec4(0.0); if(L.a<=cut){ if(c.a<0.93||gap>0.50) discard; c.rgb*=0.34; } else { float lc=dot(c.rgb,vec3(0.3,0.6,0.1)), ll=dot(L.rgb,vec3(0.3,0.6,0.1)); c.rgb=mix(c.rgb*clamp(ll/0.10,0.35,1.9),L.rgb*clamp(lc/0.09,0.5,1.5),0.5); } }
  int sp=int(vD.z+0.5); vec3 V=normalize(cameraPosition-vP), P=vP+N*vH.x*0.30+V*vH.x*0.15; N=normalize(N+V*max(0.0,0.38-dot(N,V))); Surface s=nibSurface(vP,N,cameraPosition); s.P=P; s.Ng=N; float r=vD.w; 
  s.albedo=sp==2?c.rgb*mix(vec3(0.34,0.30,0.24),vec3(0.80,0.73,0.70),smoothstep(0.25,0.70,clmp)):calm(c.rgb,r,vD.z)*mix(0.62,1.14,smoothstep(0.25,0.75,clmp)); s.trans=s.albedo*(sp==2?vec3(0.40):sp==1||sp==8||sp==11?vec3(0.26,0.32,0.13):sp==0?vec3(0.40,0.45,0.25):vec3(0.62,0.70,0.27)); s.rough=0.85; s.spec=sp==1?0.005:0.008; s.shadowSoft=0.02; float up=clamp((vP.y-vO.y)/vH.y+0.5,0.0,1.0);
  if(sp==0){ s.albedo=c.rgb*mix(vec3(0.84,0.92,0.94),vec3(1.06,0.98,0.90),r)*mix(0.66,1.12,smoothstep(0.25,0.75,clmp)); s.trans=s.albedo*vec3(0.30,0.38,0.15); }
  if(sp==1||sp==5){ float cx=vQ.x*3.6+(f2(vQ*vec2(2.0,9.0)+vD.w*17.0)-0.5)*1.2, ci=floor(cx), fx=abs(cx-ci-0.5), ph=fract(sin(ci*91.7+vD.w*57.0)*437.5), b=fract(vQ.y*7.0+ph+fx*1.1), b2=fract(vQ.y*17.0+ph*3.0+abs(fract(cx*2.3)-0.5)*1.1), fl=mix(0.42,1.22,smoothstep(0.0,0.6,b))*mix(0.75,1.10,smoothstep(0.0,0.5,b2)), see=1.0-smoothstep(1.5,5.0,q.w); fl=mix(1.0,fl,see*(sp==1?1.0:0.55)); s.albedo*=fl; s.trans*=fl; s.N=normalize(s.N+vX*((cx-ci-0.5)*0.9*see)); }      // flames of foliage with dark gaps between
  if(sp==1){ s.albedo*=0.86; s.trans*=0.35; }
  s.ao=clamp((sp==1?mix(0.50,0.80,up):mix(0.36,0.94,up))*(0.70+0.30*N.y)*mix(0.50,1.0,smoothstep(0.2,0.6,clmp)),0.12,1.0); outColor=litSurface(s,cameraPosition); }`;
const NEAR_CAST = /* glsl */`in vec2 vT; in float vK; uniform sampler2D tTwig; layout(location=0) out vec4 o; void main(){ if(vK<0.5) discard;
#ifdef LEAF
  if(texture(tTwig,vT).a<0.35) discard;
#endif
  o=vec4(1.0); }`;
const FAR_CAST = /* glsl */`layout(location=0) out vec4 o; ${FAR_PICK}
void main(){ if(vK>=0.5) discard; float a,e; vec4 q=pick(0.5,0.5,a,e); if(textureLod(tFar,q.xy,q.z).a<0.35) discard; o=vec4(1.0); }`;

export function createPlants({ engine, mats = null, base = './', quality = engine.quality, dir = 'data/plants/' } = {}) {
  const [R, CAP, SH] = Q[quality] || Q.high, group = new THREE.Group(); group.name = 'plants'; const url = (f) => base + dir + f, blank = (r, g, b, a) => { const t = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1); t.needsUpdate = true; return t; };
  const U = { uGale: { value: new THREE.Vector4(1.4, 0.4, 0.2, 0) }, uEye: { value: new THREE.Vector3(1e9, 0, 0) }, uNear: { value: 0 }, tTwig: { value: blank(0, 0, 0, 0) }, tTwigN: { value: blank(128, 128, 255, 255) }, tFar: { value: blank(0, 0, 0, 0) }, tFarN: { value: blank(128, 128, 255, 255) }, uKind: { value: Array.from({ length: 45 }, () => new THREE.Vector4(1, 1, 0, 0)) } };
  const lit = (o) => engine.litShader({ glslVersion: THREE.GLSL3, ...o }), cast = (o) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: U, side: THREE.DoubleSide, ...o });
  const leaf = lit({ name: 'tree-leaf', vertexShader: NEAR_VERT, fragmentShader: LEAF_FRAG, uniforms: { ...U }, defines: { LEAF: 1 }, side: THREE.DoubleSide }), far = lit({ name: 'tree-far', vertexShader: FAR_VERT, fragmentShader: FAR_FRAG, uniforms: { ...U }, side: THREE.DoubleSide }), bark = mats ? lit({ name: 'tree-bark', vertexShader: NEAR_VERT, fragmentShader: BARK_FRAG, uniforms: { ...U, ...mats.uniforms } }) : null;
  leaf.userData.depthMaterial = cast({ name: 'tree-leaf-cast', vertexShader: NEAR_VERT, fragmentShader: NEAR_CAST, defines: { LEAF: 1 } }); far.userData.depthMaterial = cast({ name: 'tree-far-cast', vertexShader: FAR_VERT, fragmentShader: FAR_CAST, defines: { SHADOW: 1 } }); if (bark) bark.userData.depthMaterial = cast({ name: 'tree-bark-cast', vertexShader: NEAR_VERT, fragmentShader: NEAR_CAST });
  const quad = { position: new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3), index: new THREE.BufferAttribute(new Uint16Array([0, 1, 2, 0, 2, 3]), 1) }, batches = [], blocks = new Map(), BLOCK = 2048, SUPER = 8192; let kinds = null, meshes = null, dirty = true, scan = new THREE.Vector3(1e9, 0, 0), goal = R, clock = 0;
  const P = { group, uniforms: U, stats: { near: 0, far: 0, batches: 0, radius: R } };

  // ---- files
  const tex = async (f, srgb) => { const b = await createImageBitmap(await (await need(f)).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = srgb ? 4 : 2; t.needsUpdate = true; return t; };
  const need = async (f) => { const r = await fetch(url(f)); if (!r.ok) throw new Error('plants: ' + f + ' ' + r.status); return r; };
  P.ready = (async () => {
    kinds = await (await need('plants.json')).json(); kinds.meshes.forEach((k, i) => { U.uKind.value[i].set(k.half, k.h, k.sx ?? 1, 0); });
    const [fc, fn] = await Promise.all([tex(quality === 'low' ? 'far_c_s.webp' : 'far_c.webp', true), tex(quality === 'low' ? 'far_n_s.webp' : 'far_n.webp')]); U.tFar.value = fc; U.tFarN.value = fn;
    if (R > 0) { const [tc, tn, raw] = await Promise.all([tex('twigs_c.webp', true), tex('twigs_n.webp'), need('plants.bin').then((r) => r.arrayBuffer())]); U.tTwig.value = tc; U.tTwigN.value = tn;
      const h = new Uint8Array(raw, 0, 2), b = h[0] === 31 && h[1] === 139 ? await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw; meshes = kinds.meshes.map((k, i) => (Math.floor(i / 3) === 10 ? null : near(b, k, i))); }                // some servers unpack .gz content on the way
    dirty = true; return P;
  })();
  function near(b, k, i) {
    const cap = Math.min(CAP, 4096), iPos = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), iDat = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); iPos.setUsage(THREE.DynamicDrawUsage); iDat.setUsage(THREE.DynamicDrawUsage);
    const part = ([at, nv, nt], isLeaf, mat) => { const g = new THREE.InstancedBufferGeometry(), p = new Int16Array(b.slice(at, at += nv * 6)), n = new Int8Array(b.slice(at, at += nv * 3)); at += at % 2; const u = new Int16Array(b.slice(at, at += nv * 4)), ix = new Uint16Array(b.slice(at, at += nt * 6)); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(p, (v) => v / 500), 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(Float32Array.from(u, (v) => v / 4096), 2)); if (isLeaf) g.setAttribute('tint', new THREE.BufferAttribute(new Uint8Array(b.slice(at, at + nv * 3)), 3, true)); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.setAttribute('iPos', iPos); g.setAttribute('iDat', iDat); g.instanceCount = 0; const m = new THREE.Mesh(g, mat); m.name = 'tree-' + kinds.order[Math.floor(i / 3)]; m.frustumCulled = false; m.visible = false; group.add(m); engine.addShadowCaster(m); return m; };
    return { cap, iPos, iDat, parts: [part(k.leaf, true, leaf), ...(k.bark && bark ? [part(k.bark, false, bark)] : [])] };
  }

  // ---- placement
  // which plant and which of its three shapes. Rows that only say `shrub` become stretches of thorn hedge, bramble, broom and evergreen scrub, with strays among them
  const lump = (x, z, s) => { const h = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); }, i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
  const look = (k, x, z, r) => { const a = r * 977.13, b = a - Math.floor(a), c = b * 613.7, d = c - Math.floor(c); if (k === 9) { const w = lump(x / 23, z / 23, 1) + (b - 0.5) * 0.45; k = w < 0.34 ? 13 : w < 0.56 ? 14 : w < 0.74 ? 9 : 12; } return k + 32 * Math.min(2, Math.floor(d * 3)); };
  P.add = (rows) => {
    const n = rows.length / 6; if (!n) return null; const pos = new Float32Array(n * 4), dat = new Float32Array(n * 4), box = new THREE.Box3(), v = new THREE.Vector3();
    for (let i = 0; i < n; i++) { const o = i * 6, x = rows[o], y = rows[o + 1], z = rows[o + 2], s = rows[o + 3], t = rows[o + 4]; pos.set([x, y, z, s], i * 4); const q = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453, r = q - Math.floor(q); dat.set([Math.cos(t), Math.sin(t), look(rows[o + 5], x, z, r), r], i * 4); box.expandByPoint(v.set(x, y, z)); }
    box.expandByScalar(32); const B = { mesh: null, pos, dat, n, box }, mx = (box.min.x + box.max.x) / 2, mz = (box.min.z + box.max.z) / 2, key = Math.floor(mx / SUPER) + ',' + Math.floor(mz / SUPER); B.block = Math.floor(mx / BLOCK) + ',' + Math.floor(mz / BLOCK); let C = blocks.get(key); if (!C) blocks.set(key, C = { list: [], mesh: null, box: null, stale: 0 });
    C.list.push(B); C.stale = 2; batches.push(B); P.stats.far += n; P.stats.batches++; dirty = true; B.remove = () => { if (B.mesh) { group.remove(B.mesh); B.mesh.geometry.dispose(); B.mesh = null; } C.list.splice(C.list.indexOf(B), 1); C.stale = 2; batches.splice(batches.indexOf(B), 1); P.stats.far -= n; P.stats.batches--; dirty = true; }; return B;
  };
  // squares of one block share one buffer: near by they are drawn one by one (tight culling), far away the block is one call
  function patch(buf, from, n, box) { const g = new THREE.InstancedBufferGeometry(); g.setIndex(quad.index); g.setAttribute('position', quad.position); g.setAttribute('iPos', new THREE.InterleavedBufferAttribute(buf, 4, from * 8)); g.setAttribute('iDat', new THREE.InterleavedBufferAttribute(buf, 4, from * 8 + 4)); g.instanceCount = n; g.boundingBox = box; g.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); const m = new THREE.Mesh(g, far); m.name = 'trees-far'; m.visible = false; group.add(m); return m; }
  function drop(C) { for (const b of C.list) if (b.mesh) { group.remove(b.mesh); b.mesh.geometry.dispose(); b.mesh = null; } for (const o of [...(C.blocks || []), C]) if (o.mesh) { group.remove(o.mesh); o.mesh.geometry.dispose(); o.mesh = null; } C.blocks = []; }
  function pack(C) { drop(C); let n = 0; for (const b of C.list) n += b.n; if (!n) return; const a = new Float32Array(n * 8), buf = new THREE.InstancedInterleavedBuffer(a, 8), all = new THREE.Box3(), by = new Map(); for (const b of C.list) { if (!by.has(b.block)) by.set(b.block, []); by.get(b.block).push(b); } let k = 0;
    for (const L of by.values()) { const start = k, box = new THREE.Box3(); for (const b of L) { const from = k; for (let i = 0; i < b.n; i++, k++) for (let c = 0; c < 4; c++) { a[k * 8 + c] = b.pos[i * 4 + c]; a[k * 8 + 4 + c] = b.dat[i * 4 + c]; } b.mesh = patch(buf, from, b.n, b.box); box.union(b.box); } all.union(box); C.blocks.push({ list: L, box, mesh: patch(buf, start, k - start, box) }); } C.box = all; C.mesh = patch(buf, 0, n, all);
  }
  function gather(eye) {                                                              // nearest trees become meshes; when there are too many the circle shrinks, so none goes missing
    const reach = R + 12, L = []; for (const b of batches) { if (b.box.distanceToPoint(eye) > reach) continue; for (let i = 0; i < b.n; i++) { const z_ = b.dat[i * 4 + 2], k = (z_ % 32) * 3 + Math.floor(z_ / 32); if (z_ % 32 === 10) continue; const x = b.pos[i * 4] - eye.x, y = b.pos[i * 4 + 1] - eye.y, z = b.pos[i * 4 + 2] - eye.z, d = x * x + y * y + z * z; if (d < reach * reach) L.push([d, b, i, k]); } }
    if (L.length > CAP) { L.sort((p, q) => p[0] - q[0]); goal = Math.max(10, Math.sqrt(L[CAP][0]) - 12); L.length = CAP; } else goal = R; const c = new Array(45).fill(0);
    for (const [d, b, i, k] of L) { const M = meshes[k]; if (!M) continue; if (c[k] >= M.cap) { goal = Math.min(goal, Math.max(10, Math.sqrt(d) - 12)); continue; } M.iPos.array.set(b.pos.subarray(i * 4, i * 4 + 4), c[k] * 4); M.iDat.array.set(b.dat.subarray(i * 4, i * 4 + 4), c[k] * 4); c[k]++; }
    meshes.forEach((M, k) => { if (!M) return; M.iPos.needsUpdate = M.iDat.needsUpdate = true; for (const m of M.parts) { m.geometry.instanceCount = c[k]; m.visible = c[k] > 0; } }); P.stats.near = L.length;
  }
  const eye = new THREE.Vector3();
  P.update = (camera, dt = 0) => {
    clock += dt; U.uGale.value.w = clock; camera.getWorldPosition(eye); U.uEye.value.copy(eye); P.grass?.update(eye, quality === 'cine' || !dt); P.litter?.update(eye, quality === 'cine' || !dt); const jump = scan.distanceTo(eye) > 60; if (meshes && (dirty || scan.distanceTo(eye) > 6)) { gather(eye); scan.copy(eye); }
    if (meshes) { const now = U.uNear.value; if (goal < now) U.uNear.value = Math.max(goal, jump || quality === 'cine' ? goal : now - Math.max(40 * dt, 0)); else U.uNear.value = jump || dirty || quality === 'cine' || !dt ? goal : Math.min(goal, now + 12 * dt); if (goal < now - 12) U.uNear.value = goal; P.stats.radius = U.uNear.value; }
    for (const C of blocks.values()) { if (C.stale > 0 && (--C.stale === 0 || !dt)) { C.stale = 0; pack(C); } if (!C.mesh) continue; const whole = C.box.distanceToPoint(eye) > Math.max(3500, SH); C.mesh.visible = whole;
      for (const G of C.blocks) { const d = G.box.distanceToPoint(eye), one = !whole && d > 250; G.mesh.visible = one; G.mesh.castShadow = one && SH > 0 && d < SH; for (const b of G.list) { b.mesh.visible = !whole && !one; b.mesh.castShadow = b.mesh.visible && SH > 0 && b.box.distanceToPoint(eye) < SH; } } } dirty = false;
  };
  // standing grass and herbs round the camera. groundAt: height of the ground as drawn (terraces included), classAt: class of the ground
  P.meadow = ({ groundAt, classAt }) => { P.grass = createMeadow({ engine, uniforms: U, base, quality, heightAt: groundAt, classAt }); group.add(P.grass.group); P.litter = createLitter({ engine, uniforms: U, quality, heightAt: groundAt, classAt }); group.add(P.litter.group); return P.grass.ready; };
  P.setTime = (t) => { clock = t; U.uGale.value.w = t; }; P.setWind = (x, z, gust = 0) => U.uGale.value.set(x, z, gust, clock);
  P.dispose = () => { P.grass?.dispose(); P.litter?.dispose(); for (const C of blocks.values()) drop(C); blocks.clear(); batches.length = 0; meshes?.forEach((M) => M?.parts.forEach((m) => m.geometry.dispose())); for (const k of ['tTwig', 'tTwigN', 'tFar', 'tFarN']) U[k].value.dispose(); [leaf, far, bark].forEach((m) => { if (m) { m.userData.depthMaterial.dispose(); m.dispose(); } }); };
  return P;
}
