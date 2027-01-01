// Ordinary walls of Florence about 1505: lime plaster on rubble, pietraforte in small courses, rusticated and smooth ashlar, brick, sgraffito.
// Openings come from facade.js. Far and middle distance: this shader cuts them into the wall with true depth. Near: the kit fills real holes.
import { surfGLSL } from './surf.glsl.js';
import { masonryGLSL, weatherGLSL, busyGLSL, quarryGLSL } from './masonry.glsl.js';
import { SKIN_GLSL } from './skin.glsl.js';

// palette 0..15 -> finish and tint. finish: 0 plaster, 1 small coursed pietraforte, 2 bare rubble, 3 coursed stone below plaster above, 4 rusticated below ashlar above, 5 smooth ashlar, 6 brick, 7 sgraffito
export const FLORENCE = [
  { id: 'greyed white',  finish: 0, tint: [.56, .52, .435], wear: .45 }, { id: 'straw',        finish: 0, tint: [.52, .455, .345], wear: .40 },
  { id: 'pale earth',    finish: 0, tint: [.46, .390, .280], wear: .50 }, { id: 'old grey',     finish: 0, tint: [.40, .36, .285],   wear: .75 },
  { id: 'warm grey',     finish: 0, tint: [.46, .40, .30], wear: .55 }, { id: 'crumbling',    finish: 0, tint: [.45, .39, .285],   wear: 1.0 },
  { id: 'faded rose',    finish: 0, tint: [.45, .345, .24], wear: .50 }, { id: 'pietraforte',  finish: 1, tint: [.30, .238, .160], wear: .5 },
  { id: 'stone below',   finish: 3, tint: [.50, .445, .345],   wear: .45 }, { id: 'rubble',       finish: 2, tint: [.285, .235, .17], wear: .5 },
  { id: 'rusticated',    finish: 4, tint: [.305, .238, .155],wear: .4 },  { id: 'ashlar',       finish: 5, tint: [.315, .245, .16], wear: .4 },
  { id: 'brick',         finish: 6, tint: [.27, .155, .10],  wear: .5 },  { id: 'limewash new', finish: 0, tint: [.66, .63, .555],   wear: .15 },
  { id: 'sgraffito',     finish: 7, tint: [.50, .455, .37],  wear: .3 },  { id: 'ochre earth',  finish: 0, tint: [.45, .405, .330],   wear: .45 },
];
const F = (x) => { const t = String(+x); return /[.e]/.test(t) ? t : t + '.0'; };
export const WALL_VERT = /* glsl */`
in vec4 aWall; in vec4 aStyle; out vec3 vP; out vec3 vN; out vec2 vT; flat out vec4 vWall; flat out vec4 vStyle;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vT=uv; vWall=aWall; vStyle=aStyle; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const wallGLSL = /* glsl */`
const vec4 PAL[16]=vec4[](${FLORENCE.map(p => `vec4(${[...p.tint, p.wear].map(F)})`).join(',')});
const int FIN[16]=int[](${FLORENCE.map(p => p.finish).join(',')});
// signed distance to the opening (negative inside), round head when arch
float sdOpen(vec2 p, vec4 r, float arch){ vec2 h=vec2(r.z*0.5,r.w*0.5), c=vec2(r.x,r.y+h.y); vec2 d=abs(p-c)-h; float b=length(max(d,0.0))+min(max(d.x,d.y),0.0);
  if(arch>0.5){ float R=h.x, top=r.y+r.w-R; if(p.y>top) b=length(p-vec2(r.x,top))-R; } return b; }
float gDoor=9.0, gBusy=0.3; float gOpen=9.0;      // metres to the nearest opening
float gCause=0.0;      // 0..1: how much water has worked on the plaster here: at the foot, under sills, below leaking eaves
float specks(vec2 p, float cell, uint sd, float some, float R){ if(some<=0.0) return 0.0; ivec2 q=ivec2(floor(p/cell)); float o=0.0; for(int j=-1;j<2;j++) for(int i=-1;i<2;i++){ ivec2 c=q+ivec2(i,j); uint h=fHash(uint(c.x),uint(c.y),sd); if(fByte(h,0)>some) continue; vec2 d=p-(vec2(c)+vec2(fByte(h,1),fByte(h,2)))*cell; float k=fByte(h,3), r=R*(0.25+1.1*k*k*k); d.y*=mix(0.45,0.95,fByte(h,0)/max(some,0.01)); o=max(o,1.0-smoothstep(r*0.7,r*1.05,length(d))); } return o; }      // drops of mud: round, of every size, a little drawn out
struct WallOut { vec3 c; vec3 n; float r; float ao; float sun; float h; };
// stone or plaster body of the wall at p, without openings. body: finish, tint
WallOut wallBody(int fin, vec3 tint, float wear, vec2 p, vec4 g, float fw, float y, vec2 LH, uint seed, vec3 L, float dist, vec3 v){
  WallOut w; w.ao=1.0; w.sun=1.0; w.h=0.0; uint hs=fHash(seed,55u,1u); vec2 o=vec2(fByte(hs,0),fByte(hs,1))*37.0; vec2 q=p+o; vec4 m1=mask(q,13.0), m2=mask(q.yx*vec2(1.0,0.8)+4.0,5.1);
  float edge=min(p.x,LH.x-p.x); bool low=y<min(4.4+fByte(hs,2)*0.6,LH.y*0.42); int f=fin; if(fin==3) f=low?1:0; if(fin==4) f=low?8:5;
  if(f==0||f==7){                                                                    // lime plaster on rubble or brick
    float ruin=fByte(hs,3); wear=ruin>0.90?max(wear,0.75):wear*0.22;                    // one house in ten has lost its skin in many places, the others only where water runs
    vec2 pq=marchSkin(p,g,fw,dist,v,L,ruin>0.90?0.040:0.010,wear,seed,0,w.sun); if(ruin<=0.90) w.sun=mix(1.0,w.sun,0.25);
    Skin k=skinAt(pq,g,wear,seed,0); if(ruin<=0.90){ float gn=1.0-smoothstep(0.80,0.97,k.h), keep=0.04; k.c=mix(k.c,LIME*(0.84+0.20*vn(p/0.31,uint(seed)+4u)),gn*(1.0-keep)); k.n=normalize(vec3(k.n.xy*(1.0-gn*0.8),1.0)); k.h=mix(k.h,1.0,1.0-keep); }      // a kept house: old chips are limed over, only faint marks are left
    if(gCause>0.01&&fByte(hs,0)<0.45){                                                // water has loosened the skin: a few wide, shallow losses down to the brick or stone, with a pale broken edge
      float z=vn(p/2.30,uint(seed)+5u)*0.70+vn(p/0.80,uint(seed)+6u)*0.19+vn(p/0.17,uint(seed)+7u)*0.08+vn(p/0.045,uint(seed)+8u)*0.03, lv=z+(gCause-1.0)*0.34+(ruin-0.5)*0.12-0.590, loss=smoothstep(0.0,0.020+fw,lv);
      if(lv>-0.06){ Skin b=skinAt(pq+vec2(3.1+5.0*fByte(hs,1),1.7),g,0.5,seed+37u,fByte(hs,2)<0.45?13:10); vec3 bc=mix(vec3(lum(b.c))*vec3(1.08,1.0,0.88),b.c,0.7); bc*=mix(1.0,0.265/max(lum(bc),0.06),0.66); bc*=mix(0.66,1.0,smoothstep(0.30,0.65,b.h)); bc=mix(bc,vec3(0.300,0.262,0.200)*(0.7+0.6*b.h),0.45*smoothstep(0.35,0.7,vn(p/0.21,uint(seed)+9u)));      // old mortar still sticking to it
        float rim=smoothstep(-0.050,-0.004,lv)*(1.0-loss); k.c*=1.0+0.16*rim; k.c=mix(k.c,bc,loss*0.94); k.n=normalize(mix(k.n,b.n,loss)); k.r=mix(k.r,b.r,loss); k.h=mix(k.h,min(b.h,0.74),loss); } } float on=smoothstep(0.76,0.95,k.h), gone=1.0-on, worn=0.0; k.c=mix(k.c,max(lum(k.c)*1.25,0.285+0.08*vn(p/0.09,uint(seed)+22u))*vec3(1.11,1.0,0.84),gone*0.90); w.c=k.c*mix(vec3(1.0),tint/LIME,on*0.94);      // what shows behind lost plaster is rough lime and stone, never black
    w.n=k.n; w.r=k.r; w.h=(k.h-1.0)*0.07; { float l=lum(w.c), hi=max(w.c.r,l*1.02)/l, k2=min(1.0,0.12/max(hi-1.0,0.001)); w.c=mix(vec3(l),w.c,mix(1.0,k2,on)); w.c=mix(w.c,l*mix(vec3(1.0),tint/lum(tint),0.92),0.45*on); }      // limewash is never a pure colour
    w.c=max(w.c,tint*0.30); w.ao=mix(0.80,1.0,smoothstep(0.30,0.90,k.h));
    if(y<2.6){ uint s3=uint(seed), hp=fHash(s3,91u,3u), hc=fHash(s3,p.x<LH.x*0.5?92u:93u,3u);      // the foot of the house: a plinth of rough stone or brick, patched with lime, and corners knocked bare by carts
      float n1=vn(p/0.52,s3+31u)-0.5, n2=vn(p/0.12,s3+32u)-0.5, n3=vn(p/0.034,s3+33u)-0.5, lv=fByte(hp,0)<0.55?mix(0.38,1.0,fByte(hp,1))-y+n1*0.42+n2*0.13+n3*0.03:-1.0, lc=fByte(hc,0)<0.30+0.45*gBusy?min(0.05+0.30*vn(vec2(y/0.55,1.0),s3+34u)-edge,1.9-y)+n2*0.10+n3*0.03:-1.0; lv=max(lv,lc); if(fByte(hc,2)<0.25+0.5*gBusy) lv=max(lv,min(0.16+0.34*vn(vec2(y/0.48,p.x/1.9),s3+38u)-gDoor,1.75-y)+n2*0.12+n3*0.03); float foot=smoothstep(0.0,0.008+fw,lv); w.ao*=1.0-0.25*smoothstep(-0.03,0.0,lv)*(1.0-foot);
      if(foot>0.0){ Skin b=skinAt(pq+vec2(1.7,0.4),g,0.5,seed+53u,fByte(hp,2)<0.40?12:fByte(hp,2)<0.75?10:11); vec3 bc=mix(vec3(lum(b.c))*vec3(1.08,1.0,0.86),b.c,0.62); bc=max(bc,vec3(0.155,0.132,0.100)); float pm=smoothstep(0.52,0.58,vn(p/0.47,s3+35u)*0.72+vn(p/0.10,s3+36u)*0.22+n3*0.08+0.02); bc=mix(bc,mix(vec3(0.270,0.235,0.180),vec3(0.360,0.320,0.250),fByte(hp,3))*(0.85+0.3*vn(p/0.06,s3+37u)),pm*0.9); w.c=mix(w.c,bc,foot*0.96); w.n=normalize(mix(w.n,vec3(b.n.xy*(1.0-0.8*pm),1.0),foot)); w.r=mix(w.r,0.92,foot); w.h=mix(w.h,-0.012,foot); w.ao=mix(w.ao,mix(0.72,1.0,smoothstep(0.2,0.8,b.h)),foot*(1.0-pm)); } }
    float near=1.0-smoothstep(0.0012,0.0045,fw); Tex a=surf2(L_PLASTER_A,pq+o,g,m1.r,1.9,0.77); if(near>0.0){ w.c*=mix(vec3(1.0),pat(L_PLASTER_A,a,0.8),near*on); w.n=normalize(vec3(w.n.xy+a.n.xy*0.6*near*on,w.n.z)); }        // grain of a finer scan where the piece runs out of pixels
    if(f==7){ float band=smoothstep(0.02,0.04,abs(fract(p.y/3.3)-0.5)-0.40); vec2 t=vec2(fract(p.x/0.62)-0.5,fract(p.y/3.3*5.32)-0.5); float orn=max(1.0-smoothstep(0.30-fw*2.0,0.31+fw*2.0,abs(length(t)-0.02)),0.0)*(1.0-(1.0-smoothstep(0.17,0.19+fw,length(t))));
      Block bk=ashlar(p,seed,vec2(1.15,0.46),0.0); Face fc=faceOf(bk,p,0.022,0.03,fw); float dark=mix(fc.joint,orn,band)*(1.0-gone)*(1.0-worn*0.6); w.c=mix(w.c,vec3(0.13,0.115,0.10)*pat(L_PLASTER_A,a,0.5),dark*0.85); }
  } else if(f!=8){                                                                   // bare stone and brick, whole pieces from scans: small courses, rough blocks, rubble, brick, smooth ashlar
    int kind=f==2?11:f==6?12:f==5?13:fByte(hs,2)<0.62?9:10; float deep=f==5?0.022:f==6?0.018:kind==9?0.030:0.055; vec2 pq=marchSkin(p,g,fw,dist,v,L,deep,wear,seed,kind,w.sun); Skin k=skinAt(pq,g,wear,seed,kind); if(kind!=12) k.c=mix(vec3(lum(k.c))*vec3(1.04,1.0,0.88),k.c,0.50); if(kind!=12) k.c=mix(k.c,vec3(0.300,0.238,0.160)*0.72*(0.6+0.55*k.h),0.62*(1.0-smoothstep(0.05,0.17,lum(k.c)))*smoothstep(0.35,0.65,k.h));      // black crust on the faces of the scans washed back, joints stay dark
    w.c=k.c*mix(vec3(1.0),tint/(f==6?vec3(0.270,0.155,0.100):vec3(0.300,0.238,0.160)),0.8); w.n=k.n; w.r=k.r; w.h=(k.h-1.0)*deep; w.ao=mix(0.72,1.0,smoothstep(0.2,0.8,k.h)); float near=1.0-smoothstep(0.0012,0.0045,fw);
    if(near>0.0){ Tex a=surf2(L_STONE_FINE,pq+o,g,m1.r,1.9,0.77); w.c*=mix(vec3(1.0),pat(L_STONE_FINE,a,0.7),near); w.n=normalize(vec3(w.n.xy+a.n.xy*0.5*near,w.n.z)); }
    if(f==1||f==2){                                                                  // no rough wall is of one cast: stones from several loads, windows mended in brick, old plaster still holding in places
      uint s2=uint(seed); float st=smoothstep(0.50,0.85,k.h), hue=vn(p/0.31,s2+11u)*0.7+vn(p/0.13,s2+12u)*0.3; w.c*=mix(vec3(1.0),mix(vec3(0.96,0.98,0.97),vec3(1.12,1.0,0.84),smoothstep(0.52,0.70,hue))*mix(0.72,1.14,smoothstep(0.2,0.8,vn(p/vec2(0.27,0.17),s2+13u))),st*0.85); w.c*=mix(vec3(0.84,0.835,0.82),vec3(1.10,1.07,1.00),smoothstep(0.25,0.75,vn(p/2.9,s2+14u))); { float l=lum(w.c); w.c*=min(1.0,(0.245+0.12*l)/max(l,0.01)); } w.r=max(w.r,0.84);      // no stone of this town is pale enough to shine blue under the sky
 
      vec2 pb=vec2(floor(p.x/0.145+0.5*mod(floor(p.y/0.068),2.0))*0.145,floor(p.y/0.068)*0.068); float br=0.20+0.42*(vn(pb/0.45,s2+15u)-0.5)+0.75*(vn(pb/2.1,s2+16u)-0.42)-gOpen, on=smoothstep(-0.004-fw,0.004+fw,br); 
      if(on>0.0){ Skin b=skinAt(pq+vec2(2.3,0.9),g,0.5,seed+41u,12); w.c=mix(w.c,b.c*mix(vec3(0.86,0.90,0.94),vec3(1.10,1.0,0.90),vn(p/0.6,s2+17u)),on*0.96); w.n=normalize(mix(w.n,b.n,on)); w.r=mix(w.r,b.r,on); w.h=mix(w.h,(b.h-1.0)*0.015,on); w.ao=mix(w.ao,mix(0.70,1.0,smoothstep(0.2,0.8,b.h)),on); }
      if(fByte(hs,0)<0.70){ float z=vn(p/2.6,s2+18u)*0.54+vn(p/0.74,s2+19u)*0.27+vn(p/0.19,s2+20u)*0.13+vn(p/0.05,s2+21u)*0.06+(k.h-0.6)*-0.05+0.07*smoothstep(1.0,6.0,y)-0.10*gCause-mix(0.60,0.50,fByte(hs,1)), pl=smoothstep(0.0,0.006+fw,z); w.ao*=1.0-0.35*smoothstep(-0.035,0.0,z)*(1.0-pl);
        if(pl>0.0){ Skin b=skinAt(pq+vec2(4.1,0.0),g,0.35,seed+17u,0); float gn=1.0-smoothstep(0.78,0.96,b.h); vec3 bc=mix(b.c,LIME*0.80,gn*0.85)*mix(vec3(0.70,0.69,0.68),vec3(0.94,0.90,0.82),fByte(hs,3))*(1.0+0.14*(1.0-smoothstep(0.0,0.035,z))); w.c=mix(w.c,bc,pl*0.96); w.n=normalize(mix(w.n,vec3(b.n.xy*(1.0-gn*0.8),1.0),pl)); w.r=mix(w.r,b.r,pl); w.h=mix(w.h,0.0,pl); w.ao=mix(w.ao,1.0,pl); w.sun=mix(w.sun,1.0,pl); } } }
  } else {                                                                           // 8 rusticated blocks of a palace, each a stone of its own
    Work k=stoneWork(p,g,fw,dist,vec3(v.xy,max(v.z,0.10)),L,vec4(1.15,0.58,0.30,0.030),vec2(0.085,0.075),true,p,0.0,tint*0.96,q,seed+7u,false); w.c=k.c; w.n=k.n; w.r=k.r*0.3+0.63; w.ao=k.ao; w.sun=k.sun; w.h=-0.02*k.joint; }
  return w; }
// boards of a shutter or door, 0..1 across the leaf
vec3 boards(vec2 p, vec4 g, float fw, vec3 tint, uint h, out vec3 n, out float r){ float w=0.145+0.03*fByte(h,2), i=floor(p.x/w), d=min(fract(p.x/w),1.0-fract(p.x/w))*w; uint b=fHash(h,uint(int(i)),5u); Tex t=surf(fByte(h,1)<0.6?L_WOOD_GREY:L_WOOD_BROWN,p.xy*vec2(1.0,1.0)+vec2(fByte(b,0),fByte(b,1))*3.0,g);
  float gap=(1.0-smoothstep(0.002,0.006+fw,d))*(1.0-smoothstep(0.02,0.08,fw)); n=normalize(vec3(t.n.xy*0.8,1.0)); r=t.r*0.4+0.5; return t.c/lum(t.c+1e-3)*lum(t.c)*tint*mix(0.75,1.2,fByte(b,2))*(1.0-0.8*gap); }
`;
export const WALL_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; flat in vec4 vWall; flat in vec4 vStyle;
layout(location=0) out vec4 outColor;
${surfGLSL}
${masonryGLSL}
${weatherGLSL}
${busyGLSL}
${quarryGLSL}
${SKIN_GLSL}
${wallGLSL}
// light that sunlit walls and paving across a street return into its shade: about a third of the view is walls, half of them lit, albedo .42 .34 .24 (estimate). shut 0 open .. 1 deep in a street
vec3 streetLight(vec3 albedo, float shut){ return mix(vec3(dot(uKeyE,vec3(0.30,0.55,0.15))),uKeyE,0.35)*vec3(0.350,0.352,0.350)*albedo*(0.120*shut*smoothstep(0.02,0.25,uKeyDir.y)/3.14159); }
void main(){
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP); vec4 g=vec4(dFdx(vT),dFdy(vT)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP); vec2 p=vT;
  uint seed=uint(vStyle.x+0.5)+uint(vStyle.y+0.5)*256u; int style=int(vStyle.z+0.5), pal=int(vStyle.w+0.5)&15; float len=vWall.x, high=vWall.y; int floors=max(1,int(vWall.z+0.5));
  vec3 B=vec3(0.0,1.0,0.0), T=normalize(cross(B,N)); mat3 M=mat3(T,normalize(cross(N,T)),N); { float s_=dFdx(p.x)*dot(dFdx(vP),T)+dFdy(p.x)*dot(dFdy(vP),T); if(s_<0.0) M[0]=-M[0]; }
  vec3 v=vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.05)), L=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N));
  Surface s=nibSurface(vP,N,cameraPosition); int fin=FIN[pal]; vec4 pl=PAL[pal]; uint hs=fHash(seed&0xff7fu,77u,2u); vec3 tint=pl.rgb*mix(0.80,1.14,sqrt(fByte(hs,0)))*mix(vec3(1.03,1.0,0.94),vec3(0.98,1.0,1.06),fByte(hs,1));
  Opening o=facadeAt(p,len,high,floors,seed,style); float d=o.kind>0.5?sdOpen(p,o.rect,o.arch):9.0, aa=max(fw*0.6,0.002); bool holes=vWall.w>0.5;
  if(holes&&d<0.0) discard;
  float y=p.y, rough=0.85, sun=1.0, ao=1.0; vec3 n=vec3(0.0,0.0,1.0), c;
  gBusy=busyAt(vP.xz); gOpen=d; gDoor=o.kind>1.5&&o.kind<3.5?d:9.0; { vec2 pq=p+vec2(float(seed&63u),float(seed>>10u)); float up=high-p.y; gCause=(1.0-smoothstep(0.35,1.25+0.7*vn(vec2(pq.x/2.1,3.0),77u),p.y)); gCause=max(gCause,0.80*(1.0-smoothstep(0.10,0.75,up))*smoothstep(0.52,0.70,vn(vec2(pq.x/2.7,9.0),78u)));
    if(o.kind>0.5&&o.kind<1.5){ float dn=o.rect.y-0.11-p.y, ax=abs(p.x-o.rect.x); gCause=max(gCause,0.86*step(0.0,dn)*(1.0-smoothstep(0.12,0.95,dn))*(1.0-smoothstep(o.rect.z*0.40,o.rect.z*0.62,ax))*step(0.45,fByte(fHash(o.h,81u,3u),0))); } }
   WallOut w=wallBody(fin,tint,pl.a,p,g,fw,y,vec2(len,high),seed,L,dist,v); c=w.c; n=w.n; rough=w.r; ao*=w.ao; sun*=w.sun; p=vT; y=p.y;      // surrounds, sills and shutters stand on the flat wall, not on its relief
  float lime=(fin==0||(fin==3&&y>min(4.4+fByte(fHash(seed,55u,1u),2)*0.6,high*0.42)))?1.0:0.0;
  vec2 qw=p+vec2(float(seed&63u),float(seed>>10u)); qw+=(vec2(vn(qw/0.31,131u),vn(qw/0.31,132u))-0.5)*0.26+(vec2(vn(qw/0.083,133u),vn(qw/0.083,134u))-0.5)*0.075+(vec2(vn(qw/0.026,135u),vn(qw/0.026,136u))-0.5)*0.020*(1.0-smoothstep(0.006,0.020,fw));
  // weather, each with its cause: the eaves keep a band dry and dark; where a tile leaks a run starts and fades on its way down; the middle is bleached by rain and sun;
  // smoke and hands darken the height of a man; the foot drinks from the street; masons have closed holes with newer lime
  vec2 q=p+vec2(float(seed&63u),float(seed>>10u)); vec4 m3=mask(q,3.1); float dn2=max(high-y,0.0); vec3 rs=stainAt(q*vec2(1.0,1.0)+vec2(fByte(hs,2)*8.0,0.0),(dn2-0.05)/mix(0.7,1.7,fByte(hs,3)),g); float run=rs.r*mix(0.35,1.0,fByte(hs,1));
  if(lime>0.5){ float z=vn(qw/vec2(3.3,2.5),121u)*0.62+vn(qw/0.95,122u)*0.27+vn(qw/0.27,123u)*0.11+0.05*smoothstep(3.0,9.0,y)-mix(0.56,0.44,fByte(hs,2)), a1=smoothstep(-0.07,0.09,z), a2=smoothstep(0.0,0.11,vn(qw/vec2(2.1,1.6),125u)*0.72+vn(qw/0.5,126u)*0.28-0.60); vec3 old=vec3(lum(c))*vec3(1.07,1.0,0.87); c=mix(c,old*1.14,a1*0.70); c=mix(c,old*vec3(0.84,0.85,0.86),a2*0.45); }      // coats of several years: the last colour worn through to paler ones, greyer where mended
  c=mix(c,vec3(lum(c))*vec3(1.10,1.0,0.80)*1.10,lime*0.38*smoothstep(3.0,10.0,y+(vn(q/2.3,107u)-0.5)*4.0));      // rain has washed the colour out of the upper storeys
  float dry=1.0-smoothstep(0.25,0.60+0.55*vn(vec2(q.x*0.9,7.0),66u),dn2); c=mix(c,c*vec3(1.07,1.06,1.04),(1.0-dry)*smoothstep(2.6,5.5,y)*0.8); c*=mix(vec3(1.0),vec3(0.88,0.85,0.80),dry*0.8); c*=mix(vec3(1.0),vec3(0.46,0.44,0.40),sat(run)*0.80);
  if(lime<0.5) c=damp(c,y,vn(vec2(q.x/1.9,0.0),72u)*0.6+vn(q/0.7,73u)*0.25,0.55,rough); c*=mix(0.78,1.0,smoothstep(0.0,0.35,y+(vn(q/0.31,74u)-0.5)*0.25));
  c=mix(c,c*vec3(0.62,0.60,0.565),(1.0-smoothstep(0.9,3.3+1.4*vn(vec2(q.x/3.1,2.0),75u),y))*(0.30+0.45*vn(qw/vec2(2.3,1.5),76u))*mix(0.52,0.34,lime));
  if(y<2.2){ float sp=vn(q/vec2(0.9,2.0),101u), sh=mix(0.12,0.55,sp), mudk=(1.0-smoothstep(0.0,sh,y+(vn(qw/0.24,102u)-0.5)*0.16))*mix(0.42,0.88,gBusy), drops=max(specks(q,0.085,103u,0.55*(1.0-y/0.95),0.014),specks(q+3.0,0.034,104u,0.75*(1.0-y/0.70),0.005))*(1.0-smoothstep(0.003,0.010,fw)); c=mix(c,vec3(0.150,0.131,0.104)*(0.8+0.4*vn(q/0.05,105u)),max(mudk*0.85,drops*mix(0.30,0.75,gBusy)));      // mud thrown up from the street
    { float tl=0.42+0.75*vn(vec2(q.x/1.7,5.0),109u)+0.16*vn(vec2(qw.x/0.45,8.0),110u), wt=smoothstep(0.22,0.55,vn(vec2(q.x/4.3,6.0),111u)), e=y-tl, wet=(1.0-smoothstep(-0.55,0.05,e))*0.75+(1.0-smoothstep(-0.07,0.05,e))*0.25; c*=mix(vec3(1.0),vec3(0.64,0.625,0.585),wt*wet); rough=mix(rough,0.74,wt*wet*0.6); float s1=exp(-pow((e-0.05)/mix(0.035,0.085,vn(vec2(q.x/0.6,3.0),112u)),2.0)), s2=exp(-pow((e+0.24)/0.07,2.0))*0.45; c=mix(c,max(c,vec3(0.50,0.475,0.42)),wt*0.42*max(s1,s2)*(0.45+0.75*vn(qw/0.05,117u))*smoothstep(0.25,0.6,vn(vec2(q.x/0.9,4.0),118u))); }      // damp from the ground and its pale line of salt
    float hand=exp(-pow((y-1.18)/0.33,2.0))*smoothstep(0.35,0.65,vn(q/vec2(0.8,0.5),106u))*(0.35+0.65*exp(-max(d,0.0)/0.45)); c*=mix(vec3(1.0),vec3(0.70,0.655,0.585),sat(hand*mix(0.6,1.3,gBusy))); rough=mix(rough,0.62,hand*0.5);
    float gr=exp(-pow((y-1.22)/0.27,2.0))*exp(-max(gDoor,0.0)/0.20)*smoothstep(0.25,0.60,vn(q/vec2(0.30,0.22),113u)*0.7+vn(q/0.06,114u)*0.3); c=mix(c,c*vec3(0.42,0.38,0.33),gr*mix(0.45,0.95,gBusy)); rough=mix(rough,0.50,gr*0.7); }      // grease of shoulders and hands, most beside doors
  // what was here before: an arch walled up, sockets of beams and scaffolds, a doorway made narrower, plaster of other years
  { uint h1=fHash(seed,201u,1u), h2=fHash(seed,202u,1u), h3=fHash(seed,203u,1u); float free_=smoothstep(0.16,0.24,d);
    if(lime>0.5&&fByte(h1,0)<0.60){ float z=vn(vec2(qw.x/1.9,qw.y/1.35),204u)*0.72+vn(qw/0.62,205u)*0.28, lv=z-mix(0.66,0.58,fByte(h1,1)), on=smoothstep(-0.008,0.024+fw,lv); vec3 t2=mix(vec3(lum(tint))*vec3(1.06,1.0,0.88),tint,0.35)*mix(0.66,1.12,fByte(h1,2)); c=mix(c,t2*(0.84+0.32*vn(q/0.21,208u))*mix(1.0,lum(c)/max(lum(tint),0.05),0.5),on*mix(0.55,0.92,fByte(h1,3))); c*=1.0-0.15*vn(q/0.3,209u)*exp(-pow(lv/0.008,2.0))*(1.0-smoothstep(0.004,0.02,fw)); rough=mix(rough,0.93,on); }
    if(fByte(h2,0)<0.13&&len>4.5){ float w1=mix(1.5,2.4,fByte(h2,1)), xa=mix(1.5,len-1.5,fByte(h2,2)), h0=mix(2.35,3.3,fByte(h2,3)); vec4 ra=vec4(xa,-0.3,w1,h0+0.3); float e=sdOpen(p,ra,fByte(h2,1)>0.25?1.0:0.0)+(vn(p/0.09,209u)-0.5)*0.03, bare=smoothstep(0.30,0.52,vn(p/0.50,210u)*0.7+vn(p/0.12,211u)*0.3+0.06), ring=smoothstep(-aa-0.004,aa,e)*(1.0-smoothstep(0.20,0.235,e+(vn(p/0.16,212u)-0.5)*0.07));
      if(e<0.30){ vec2 pc=p-vec2(xa,h0-w1*0.5); float al=pc.y>0.0?atan(pc.y,abs(pc.x))*w1*0.56:-pc.y+50.0, vj=abs(fract(al/0.27)-0.5)*0.27; Tex t=surf(L_STONE_HEWN,p*0.9+3.0,g*0.9); vec3 sc=vec3(0.275,0.235,0.170)*pat(L_STONE_HEWN,t,0.9)*mix(0.82,1.14,fByte(fHash(uint(int(al/0.27+0.5)),h2,7u),0))*mix(0.55,1.0,smoothstep(0.004,0.012+fw,vj)); float on=ring*bare*free_; c=mix(c,sc,on*0.94); n=normalize(mix(n,vec3(t.n.xy*0.7,1.0),on*0.8)); 
        float in_=(1.0-smoothstep(-aa-0.01,0.0,e))*free_; if(in_>0.0){ vec3 fc; if(fByte(h3,0)<0.5||lime<0.5){ Skin b=skinAt(p+vec2(2.3,0.7),g,0.5,seed+61u,fByte(h3,1)<0.55?12:10); fc=mix(mix(vec3(lum(b.c))*vec3(1.08,1.0,0.86),b.c,0.7),vec3(0.33,0.29,0.22),0.5*smoothstep(0.45,0.6,vn(p/0.4,213u))); n=normalize(mix(n,b.n,in_*0.8)); } else fc=mix(tint,vec3(lum(tint))*vec3(1.05,1.0,0.9),0.6)*mix(0.72,1.05,fByte(h3,2))*(0.85+0.3*vn(p/0.23,214u)); c=mix(c,fc,in_*0.90); }
        ao*=1.0-0.55*free_*exp(-pow((e+0.012)/0.014,2.0))*(1.0-smoothstep(0.01,0.05,fw)); } }
    if(fByte(h2,2)<0.18){ vec2 st=vec2(mix(1.15,1.75,fByte(h3,1)),mix(1.45,1.75,fByte(h3,2))), u=p-vec2(0.5+fByte(h3,3)*0.6,2.25+0.5*fByte(h1,3)), id=floor(u/st+0.5); uint hk=fHash(uint(int(id.x)),uint(int(id.y)+9),seed^0x3311u); if(id.y>-0.5&&fByte(hk,0)<0.27&&y<high-0.5){ vec2 r=u-id*st-(vec2(fByte(hk,1),fByte(hk,2))-0.5)*0.16, hz=vec2(0.050,0.056)*mix(0.80,1.20,fByte(hk,3)); float e=length(max(abs(r)-hz*0.7,0.0))-0.3*hz.x+(vn(p/0.05,215u)-0.5)*0.035, hole=(1.0-smoothstep(-aa,0.006+aa,e))*free_; bool shut=(hk>>5u&3u)==0u;
        if(shut) c=mix(c,vec3(0.30,0.265,0.20)*(0.8+0.4*vn(p/0.03,216u)),hole*0.85); else { c=mix(c,mix(vec3(0.075,0.063,0.049),vec3(0.190,0.162,0.122),smoothstep(0.3,-0.9,r.y/hz.y)),hole); sun*=1.0-hole*smoothstep(-hz.y,hz.y*0.6,r.y); ao*=1.0-0.50*hole; c*=mix(vec3(1.0),vec3(0.66,0.63,0.57),free_*(1.0-hole)*step(r.y,0.0)*exp(r.y/0.38)*exp(-pow(r.x/(hz.x*0.8),2.0))*0.8); } c*=1.0-0.20*free_*(1.0-hole)*exp(-max(e,0.0)/0.025); } }
    if(o.kind>1.5&&o.kind<3.5&&fByte(o.h^h1,1)<0.20){ vec4 r2=o.rect+vec4(mix(-0.35,0.35,fByte(h3,3)),0.0,mix(0.55,0.95,fByte(h3,0)),mix(0.25,0.55,fByte(h3,1))); float e=sdOpen(p,r2,fByte(h3,2)<0.6?1.0:0.0)+(vn(p/0.07,217u)-0.5)*0.03, in_=(1.0-smoothstep(-aa,0.01+aa,e))*smoothstep(0.0,0.02,d-o.trim); if(in_>0.0){ Skin b=skinAt(p+vec2(5.3,0.2),g,0.5,seed+67u,12); float lm=smoothstep(0.40,0.58,vn(p/0.45,218u)*0.7+vn(p/0.1,219u)*0.3); vec3 fc=mix(mix(vec3(lum(b.c))*vec3(1.10,1.0,0.86),b.c,0.7),mix(tint,vec3(0.36,0.32,0.25),0.6)*(0.85+0.3*vn(p/0.11,220u)),lm); c=mix(c,fc,in_*0.9); n=normalize(mix(n,vec3(b.n.xy*(1.0-lm),1.0),in_)); } ao*=1.0-0.45*exp(-pow((e+0.01)/0.014,2.0))*step(0.02,d-o.trim)*(1.0-smoothstep(0.01,0.05,fw)); }
    // smoke: over the arches of bakers, cooks and smiths, and over torches; rust and hands under the ring by the door
    if(o.kind>2.5&&o.kind<3.5&&fByte(h3,3)+0.25*fByte(o.h,2)<0.22+0.40*gBusy){ float up=y-(o.rect.y+o.rect.w)+0.25, wd=o.rect.z*0.42+0.16*max(up,0.0)+0.10*(vn(vec2(y/0.5,1.0),221u)-0.5), k=smoothstep(-0.1,0.25,up)*exp(-max(up,0.0)/mix(0.7,1.9,fByte(o.h,3)))*(1.0-smoothstep(wd*0.45,wd*1.25,abs(p.x-o.rect.x)))*(0.55+0.75*vn(q/vec2(0.33,0.8),222u)); c=mix(c,vec3(0.050,0.044,0.037),sat(k)*0.82); }
    if(o.kind>1.5&&o.kind<2.5&&style!=2){ uint rk=fHash(seed,3u,0x51u); if(fByte(rk,2)<0.6){ vec2 a=p-vec2(o.rect.x+o.rect.z*0.5+0.55,1.49); float rr=length(a); c*=mix(vec3(1.0),vec3(0.58,0.52,0.45),0.75*exp(-pow(rr/0.10,2.0))+0.65*step(a.y,0.0)*exp(a.y/0.45)*exp(-pow((a.x+0.02*sin(a.y*9.0))/0.030,2.0)));
        if(fByte(rk,3)<0.4){ vec2 b=p-vec2(o.rect.x-o.rect.z*0.5-0.55,2.70); float wd=0.10+0.17*max(b.y,0.0), k=smoothstep(-0.20,0.15,b.y)*exp(-max(b.y,0.0)/0.85)*exp(-pow((b.x+0.10*(vn(vec2(y/0.4,2.0),223u)-0.5))/wd,2.0)); c=mix(c,vec3(0.040,0.035,0.030),k*0.85); c*=1.0-0.35*step(b.y,-0.3)*exp((b.y+0.3)/0.6)*exp(-pow(b.x/0.035,2.0)); } } } }
  ao*=mix(0.62,1.0,smoothstep(0.0,1.3,high-y))*mix(0.70,1.0,smoothstep(0.0,0.6,y)); 
  vec3 em=vec3(0.0); vec3 Ns=vec3(0.0); float spec=0.035;
  { vec4 k=courseAt(y,high,floors,seed,style); float th=k.z*clamp(L.y/max(L.z,0.08),0.0,6.0), e=y-k.x, on=smoothstep(-aa,aa,e)*(1.0-smoothstep(k.y-aa,k.y+aa,e)); if(k.z>0.0&&e<k.y+0.3&&e>-1.0&&(o.kind<0.5||d>0.0)){      // a moulding along the front: near by it is built, further off painted here with its shadow
      if(!holes){ Tex t=surf(L_STONE_FINE,p*1.3,g*1.3); c=mix(c,k.w>0.5?tint*0.95:(fByte(hs,2)<0.28?vec3(0.21,0.215,0.21):vec3(0.29,0.24,0.17))*pat(L_STONE_FINE,t,0.8)*mix(0.88,1.1,fByte(fHash(seed,uint(int(max(p.x,0.0)/1.4)),43u),0)),on); sun*=1.0-(1.0-on)*smoothstep(-th-aa-0.01,-th+aa+0.01,e)*(1.0-smoothstep(-aa,aa,e)); ao*=1.0-0.45*(1.0-on)*exp(min(e,0.0)/0.10)*(1.0-smoothstep(-aa,aa,e)); }
      c*=1.0-0.22*exp(min(e,0.0)/0.35)*(1.0-smoothstep(-aa,aa,e))*vn(vec2(p.x/0.13,y/1.7),108u); c*=1.0-0.25*smoothstep(k.y,k.y+0.02,e)*exp(-max(e-k.y,0.0)/0.07); } }      // dust lies on it, drops run off its edge
  if(o.kind>0.5&&o.kind<1.5){ float dn=o.rect.y-0.10-p.y, hw=o.rect.z*0.5+0.10, ax=abs(p.x-o.rect.x); if(dn>-0.02){                 // rain runs off the ends of the sill and leaves its dirt
      float ends=exp(-pow((ax-hw)/0.07,2.0)), all=1.0-smoothstep(hw-0.10,hw+0.05,ax), run=stainAt(vec2(p.x+fByte(o.h,1)*8.0,0.0),max(dn,0.0)/mix(0.45,1.3,fByte(o.h,2)),g).g; float st=run*(all*0.75+ends*0.9)+ends*0.22*exp(-max(dn,0.0)/0.35); c*=mix(vec3(1.0),vec3(0.44,0.415,0.37),sat(st*1.05)); } }
  if(o.kind>0.5){
    // stone surround, slightly proud of the plaster
    float tr=o.trim, sill=0.0; bool sg=(fByte(hs,2)<0.28); vec3 stone=sg?vec3(0.225,0.217,0.198):vec3(0.31,0.245,0.165);
    if(tr>0.02&&o.kind<3.5){ float dd=d-tr, e=1.0-smoothstep(-aa,aa,dd); if(o.kind>1.5&&o.kind<2.5||o.kind>2.5) e*=1.0; Tex t=surf(L_STONE_FINE,p*1.3+float(o.h&31u),g*1.3); vec3 sc=stone*pat(L_STONE_FINE,t,0.8); 
      if(o.arch>0.5&&tr>0.3){ vec2 ac=vec2(o.rect.x,o.rect.y+o.rect.w-o.rect.z*0.5), pv=p-ac; float an=pv.y>0.0?atan(pv.x,pv.y)/0.33:floor(pv.y/0.5)*3.1+p.y*0.0, j=pv.y>0.0?abs(fract(an)-0.5)*0.33*length(pv):abs(fract(pv.y/0.5)-0.5)*0.5; j=(pv.y>0.0?0.165*length(pv):0.25)-j; sc*=1.0-0.6*(1.0-smoothstep(0.004,0.012+fw,j))*(1.0-smoothstep(0.03,0.12,fw)); sc*=0.85+0.3*fByte(fHash(o.h,uint(int(floor(an))),3u),0); }
      vec2 gr=vec2(sdOpen(p+vec2(0.01,0.0),o.rect,o.arch)-d,sdOpen(p+vec2(0.0,0.01),o.rect,o.arch)-d)*100.0; float bev=exp(-pow((dd+0.012)/0.014,2.0))*(1.0-smoothstep(0.02,0.06,fw)); 
      c=mix(c,sc,e); n=normalize(mix(n,normalize(vec3(t.n.xy*0.6+gr*bev*0.8,1.0)),e)); rough=mix(rough,0.78,e); ao*=mix(1.0,0.72,exp(-max(dd,0.0)/0.035)*(1.0-e)); 
      if(L.z>0.0){ float sh=0.035; float ds=sdOpen(p+L.xy/max(L.z,0.12)*sh,o.rect,o.arch)-tr; sun*=mix(1.0,smoothstep(-aa,aa+0.004,ds),1.0-e); } }
    if(o.kind<1.5){ vec2 a=vec2(o.rect.z*0.5+tr+0.06,0.055); vec2 q2=abs(p-vec2(o.rect.x,o.rect.y-0.055))-a; float ss=max(q2.x,q2.y), e=1.0-smoothstep(-aa,aa,ss); c=mix(c,stone*1.12*(0.9+0.2*m3.b),e); n=normalize(mix(n,vec3(0.0,0.25,1.0),e)); 
      if(L.z>0.0){ vec2 ps=p+L.xy/max(L.z,0.12)*0.10; vec2 q3=abs(ps-vec2(o.rect.x,o.rect.y-0.055))-a; sun*=mix(1.0,smoothstep(-aa,aa+0.01,max(q3.x,q3.y)),1.0-e); } ao*=mix(1.0,0.75,exp(-max(o.rect.y-0.11-p.y,0.0)/0.12)*step(p.y,o.rect.y-0.11)*step(abs(p.x-o.rect.x),a.x)); }
    // open leaves lying on the wall either side
    if(o.kind<1.5&&(o.shutter>0.5&&o.shutter<2.5)&&tr<0.3){ float lw=o.rect.z*0.5, sgn=sign(p.x-o.rect.x), xo=abs(p.x-o.rect.x)-o.rect.z*0.5; float wd=lw*(o.shutter>1.5?0.55:0.97); vec2 q4=vec2(abs(xo-wd*0.5-0.01)-wd*0.5,abs(p.y-o.rect.y-o.rect.w*0.5)-o.rect.w*0.5); float ds=max(q4.x,q4.y), e=1.0-smoothstep(-aa,aa,ds);
      if(L.z>0.0){ vec2 pp=p+L.xy/max(L.z,0.12)*0.05; float x2=abs(pp.x-o.rect.x)-o.rect.z*0.5; sun*=mix(1.0,smoothstep(-aa,aa+0.006,max(abs(x2-wd*0.5-0.01)-wd*0.5,abs(pp.y-o.rect.y-o.rect.w*0.5)-o.rect.w*0.5)),1.0-e); }
      if(e>0.0){ vec3 bn; float br; vec3 bc=boards(vec2(xo,p.y),g,fw,vec3(1.0),o.h,bn,br); float bat=min(abs(abs(p.y-o.rect.y-o.rect.w*0.5)-o.rect.w*0.32)-0.05,1.0); bc*=1.0+0.12*(1.0-smoothstep(-0.003,0.003+fw,bat)); c=mix(c,bc,e); n=normalize(mix(n,bn,e)); rough=mix(rough,br,e); ao=mix(ao,0.92,e); } }
    // the opening itself: a box cut into a thick wall, looked into along the true line of sight
    float ins=1.0-smoothstep(-aa,aa,d);
    if(ins>0.0){ float depth=o.kind>1.5&&o.kind<2.5?0.24:o.kind>2.5&&o.kind<3.5?1.6:0.27; bool shut=o.kind<1.5&&o.shutter>2.5; if(shut) depth=0.07; vec2 dir=-v.xy/v.z; vec2 pb=vT+dir*depth; float db=sdOpen(pb,o.rect,o.arch); vec3 ic; vec3 in_=vec3(0.0,0.0,1.0); float ir=0.8, isun=1.0, iao=0.6; 
      if(db>0.0){ float lo=0.0, hi=depth; for(int i=0;i<6;i++){ float m=0.5*(lo+hi); if(sdOpen(vT+dir*m,o.rect,o.arch)>0.0) hi=m; else lo=m; } vec2 ph=vT+dir*lo; vec2 gr=normalize(vec2(sdOpen(ph+vec2(0.01,0.0),o.rect,o.arch)-sdOpen(ph-vec2(0.01,0.0),o.rect,o.arch),sdOpen(ph+vec2(0.0,0.01),o.rect,o.arch)-sdOpen(ph-vec2(0.0,0.01),o.rect,o.arch))+1e-6); 
        in_=normalize(vec3(-gr,0.12)); ic=(tr>0.02?stone:tint)*(0.85+0.3*m3.b); iao=mix(0.75,0.30,lo/max(depth,0.3)); float ls=dot(in_.xy,L.xy); isun=0.0; if(L.z>0.0&&ls>0.0){ vec2 po=ph+L.xy/L.z*lo; isun=1.0-smoothstep(-0.01,0.01,sdOpen(po,o.rect,o.arch)); } }
      else { vec2 po=pb+L.xy/max(L.z,0.02)*depth; isun=L.z>0.0?1.0-smoothstep(-0.012,0.012,sdOpen(po,o.rect,o.arch)):0.0; float edgeAO=smoothstep(0.0,0.35,-db); iao=mix(0.35,0.85,edgeAO); 
        if(o.kind>2.5&&o.kind<3.5){ ic=vec3(0.035,0.028,0.022)*(0.6+0.8*m3.r); iao=0.12*smoothstep(0.0,1.2,pb.y); isun*=0.6; if(o.tone>0.55){ vec2 cb=abs(vT-vec2(o.rect.x,0.48))-vec2(o.rect.z*0.5-0.02,0.48); if(max(cb.x,cb.y)<0.0){ vec3 bn; ic=boards(vT.yx,g.yxwz,fw,vec3(1.0),o.h,bn,ir); iao=0.8; isun=1.0; in_=bn; } } }
        else if(o.kind>3.5){ ic=vec3(0.02); vec2 gl=abs(fract((vT-o.rect.xy)/0.19)-0.5); float bar=1.0-smoothstep(0.38,0.42,0.5-min(gl.x,gl.y)+0.35); ic=mix(ic,vec3(0.05,0.042,0.036),1.0-smoothstep(0.05,0.08+fw*4.0,min(gl.x,gl.y))); iao=0.4; em=nibLampGlow(o.lit+0.13,0.25)*0.12; }
        else if(o.kind>1.5||shut){ vec3 bn; ic=boards(pb-vec2(o.rect.x,0.0),g,fw,o.kind>1.5?vec3(0.85):vec3(1.0),o.h,bn,ir); in_=bn; if(o.kind>1.5){ vec2 nl=abs(fract((pb-o.rect.xy)/vec2(0.21,0.30))-0.5)*vec2(0.21,0.30); float stud=1.0-smoothstep(0.012,0.018+fw,length(nl)); ic=mix(ic,vec3(0.045),stud*(1.0-smoothstep(0.02,0.06,fw))); } iao=max(iao,0.55); }
        else { bool rich=style==2&&o.tone<0.6; bool cloth=!rich&&o.tone<0.62; vec2 u=(pb-vec2(o.rect.x,o.rect.y))/vec2(o.rect.z*0.5,o.rect.w); float fr=min(min(1.0-abs(u.x),abs(u.x))*o.rect.z*0.5,min(min(u.y,1.0-u.y),abs(u.y-0.5))*o.rect.w); float wood=1.0-smoothstep(0.028,0.034+fw,fr);
          if(cloth){ ic=mix(vec3(0.215,0.165,0.092),vec3(0.135,0.100,0.056),m3.g)*(0.8+0.4*m3.b); ir=0.55; em=nibLampGlow(o.lit,0.13)*vec3(4.2,3.9,3.4)*(1.0-0.6*wood)*(0.6+0.8*exp(-dot(u-vec2(0.0,0.35),u-vec2(0.0,0.35))*3.0)); }
          else if(rich){ vec2 r=(pb-o.rect.xy)/vec2(0.118,0.102); r.x+=0.5*mod(floor(r.y),2.0); vec2 f=(fract(r)-0.5)*vec2(1.0,0.866); float ld=length(f), lead=smoothstep(0.415-fw*3.0,0.445+fw*3.0,ld)*(1.0-0.55*smoothstep(0.02,0.07,fw)); uint gh=fHash(o.h,uint(int(floor(r.x))),uint(int(floor(r.y)))); float ring=0.5+0.5*sin(ld*46.0);      // roundels of crown glass in lead
            ic=mix(vec3(0.050,0.066,0.052)*(0.7+0.6*fByte(gh,2))*(0.9+0.2*ring),vec3(0.060,0.058,0.055),lead); in_=normalize(vec3((vec2(fByte(gh,0),fByte(gh,1))-0.5)*0.05+f*0.22*(1.0-lead)*(1.0-smoothstep(0.01,0.05,fw)),1.0)); ir=mix(0.16,0.6,lead); spec=0.05; em=nibLampGlow(o.lit,0.20)*vec3(2.6,2.4,1.9); }
          else { ic=mix(vec3(0.030,0.025,0.020),vec3(0.060,0.050,0.037),smoothstep(0.55,0.05,u.y)); iao=0.45; em=nibLampGlow(o.lit,0.07)*0.9; wood*=0.0; }
          ic=mix(ic,vec3(0.10,0.075,0.05),wood); }
      }
      { float dT=o.rect.y+o.rect.w-vT.y, k=o.kind>2.5&&o.kind<3.5?0.0:1.0; iao*=mix(1.0,mix(0.42,1.0,smoothstep(0.0,0.55,dT)),k*(depth>0.1?1.0:0.4)); ic*=mix(1.0,0.72,k*(1.0-smoothstep(0.0,0.10,-d))); }      // deep under the lintel and into the corners
      c=mix(c,ic,ins); n=normalize(mix(n,in_,ins)); rough=mix(rough,ir,ins); sun=mix(sun,isun,ins); ao=mix(ao,iao,ins); em*=ins; }
  }
  s.albedo=max(c,vec3(0.004)); s.N=normalize(M*n); s.rough=clamp(rough,0.1,1.0); s.ao=ao; s.sunVis=sun; s.spec=spec; 
#ifdef CITY_VIS
  s.emissive=em; s.fill=streetLight(s.albedo,(1.0-cityVis(vP,normalize(vN)))*ao);            // the city's own map of open sky; tiles.js narrows s.ao by it
#else
  float shut=1.0-smoothstep(0.0,1.0,vT.y/max(high,7.0)); s.emissive=em; s.fill=streetLight(s.albedo,shut*ao); s.open*=1.0-0.48*shut;
#endif
  outColor=litSurface(s,cameraPosition);
}`;
