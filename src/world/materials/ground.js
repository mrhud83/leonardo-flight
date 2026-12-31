// Terrain, streets, squares and fields. World-space mapping. A class map says what grows or lies where; far scans carry the picture from the air,
// near scans under the feet; borders are broken up by the height of the photographs, so no straight texel edges show.
import * as THREE from 'three';
import { surfGLSL } from './surf.glsl.js';
export const CLASSES = ['grass', 'earth', 'paving_flag', 'sampietrini', 'paving_brick', 'gravel', 'field_ploughed', 'field_green', 'vineyard', 'olive_ground', 'sand', 'rock', 'river_bank', 'litter', 'stubble', 'garden'];
export const GROUND_VERT = /* glsl */`
out vec3 vP; out vec3 vN;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
export const GROUND_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; layout(location=0) out vec4 outColor;
uniform sampler2D uClass; uniform vec4 uClassBox; uniform float uClassOn; uniform float uClassDefault;
${surfGLSL}
struct G { vec3 c; vec3 n; float r; float h; };
G pack(Tex t, vec3 c){ G o; o.c=c; o.n=t.n; o.r=t.r; o.h=t.h; return o; }
// strips of land: long narrow plots, each with its own crop, turned by the lie of the land
struct Plot { uint id; vec2 q; float edge; float ang; };
Plot plotAt(vec2 p, vec2 size){ vec2 big=floor(p/420.0+vec2(vn(p/900.0,3u),vn(p/900.0,4u))*0.0); uint hb=fHash(uint(int(big.x)),uint(int(big.y)),301u); Plot o; o.ang=(fByte(hb,0)-0.5)*1.2; vec2 q=rot2(p,o.ang); float row=floor(q.y/size.y); uint hr=fHash(uint(int(row)),hb,302u); float x=q.x+fByte(hr,0)*size.x, col=floor(x/size.x);
  o.id=fHash(uint(int(col)),uint(int(row)),hb); o.q=q; vec2 f=vec2(fract(x/size.x)*size.x,fract(q.y/size.y)*size.y); vec2 e=min(f,size-f), b=min(fract(p/420.0),1.0-fract(p/420.0))*420.0; o.edge=min(min(e.x,e.y),min(b.x,b.y)); return o; }
G ground(int cls, vec2 p, vec4 g, float fw, float dist, vec4 m1, vec4 m2, vec3 N){
  float far=smoothstep(12.0,70.0,dist); Tex a,b; vec3 c;
  if(cls==0||cls==14||cls==15||cls==9||cls==7){                                      // living and dry grass, young wheat, ground under olives
    a=surf2(L_GRASS_FAR,p,g,m1.r,2.1,0.71); b=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83); Tex d=surf2(L_GRASS_DRY,p,g,m2.g,2.4,0.87); float dry=cls==14?0.85:cls==0?0.10+0.42*smoothstep(0.45,0.72,m1.g*0.6+m2.r*0.4)+0.18*sat(-N.z*1.5):cls==9?0.38+0.3*m1.r:cls==15?0.12:0.03;
    vec3 near=mix(b.c,d.c,smoothstep(0.35,0.65,dry+(d.h-0.5)*0.4)), aer=mix(a.c*vec3(0.95,1.0,1.0),LAY[L_GRASS_DRY].rgb*pat(L_GRASS_FAR,a,0.9)*0.86,dry); c=mix(near,aer,far); a=mixT(b,a,far); a.r=0.92;
    c*=mix(vec3(0.80,0.90,0.78),vec3(1.16,1.08,1.05),m1.r);
    if(cls==7){ float row=abs(fract(p.x/0.24)-0.5)*2.0; c=mix(vec3(0.058,0.090,0.032),vec3(0.092,0.128,0.046),m1.r)*pat(L_GRASS_FAR,a,0.5); c=mix(c,vec3(0.17,0.125,0.08),(1.0-smoothstep(0.05,0.14,fw))*0.35*row); }
    if(cls==15){                                                                       // kitchen gardens: plots of their own size and direction, dug earth, rows of greens, trodden paths of the same earth
      vec2 pw=p+(vec2(vn(p/2.3,41u),vn(p/2.3,42u))-0.5)*0.55+(m1.rg-0.5)*5.0, pc=floor(pw/vec2(27.0,33.0)); uint hp=fHash(uint(int(pc.x)),uint(int(pc.y)),812u); vec2 q=rot2(pw,(fByte(hp,0)-0.5)*0.9+(fByte(hp,1)>0.5?1.5708:0.0)); vec2 size=vec2(mix(1.3,3.4,fByte(hp,2)),mix(5.0,12.0,fByte(hp,3)));
      float cx=floor(q.x/size.x), sh=fByte(fHash(uint(int(cx)),hp,3u),0)*size.y; vec2 id=vec2(cx,floor((q.y+sh)/size.y)), f=vec2(q.x-cx*size.x,q.y+sh-id.y*size.y); uint h=fHash(uint(int(id.x)),uint(int(id.y)),hp); float e=min(min(f.x,size.x-f.x),min(f.y,size.y-f.y)), path=1.0-smoothstep(0.16,0.34+fw,e);
      Tex s2=surf2(L_SOIL,p,g,m2.r,1.9,0.8), ro=surf(L_ROAD,p,g); vec3 crop=mix(vec3(0.060,0.082,0.032),vec3(0.115,0.120,0.058),fByte(h,0))*pat(L_GRASS_NEAR,b,0.9), weeds=mix(a.c,d.c,0.5)*0.85; float row=0.5+0.5*cos(f.x*6.2832/mix(0.32,0.62,fByte(h,2))), nr=1.0-smoothstep(0.08,0.25,fw), full=fByte(h,1);
      float cover=mix(0.55,smoothstep(0.35,0.75,row*0.8+(b.h-0.5)*0.5),nr)*(full<0.22?0.10:full<0.72?0.75:1.15)*mix(0.7,1.1,m2.g); vec3 bedc=mix(s2.c*mix(0.95,1.35,fByte(h,3)),full>0.88?weeds:crop,sat(cover)); vec3 pathc=mix(s2.c*1.55,ro.c*0.62,0.45)*mix(0.85,1.1,m2.r); pathc=mix(pathc,weeds,0.45*smoothstep(0.45,0.7,m2.g));
      c=mix(bedc,pathc,path*0.8); c=mix(c,weeds,smoothstep(0.62,0.80,m1.g)*0.7); a.n=normalize(mix(s2.n,b.n,sat(cover))+vec3(rot2(vec2(sin(f.x*6.2832/0.45)*0.35*nr*(1.0-path),0.0),-0.0),0.0)); a.h=mix(s2.h,b.h,sat(cover)); a.r=0.93; }
    if(cls==9){ Tex e=surf(L_EARTH_FAR,p,g); c=mix(c,e.c*0.9,0.35*smoothstep(0.4,0.7,m2.r)); }
    return pack(a,c); }
  if(cls==6||cls==8){ a=surf2(L_SOIL,p,g,m2.r,1.7,0.8); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c,LAY[L_SOIL].rgb*1.25*pat(L_EARTH_FAR,b,0.8),far); c*=mix(0.82,1.2,m1.r); float per=cls==6?0.75:2.6, x=p.x/per, f=abs(fract(x)-0.5)*2.0, k=1.0-smoothstep(per*0.18,per*0.5,fw); 
    if(cls==6){ a.n=normalize(a.n+vec3(cos(6.2832*x)*0.55*k,0.0,0.0)); c*=1.0+0.18*(f-0.5)*k; } else { float grass=smoothstep(0.45,0.75,f+(m2.g-0.5)*0.5); Tex d=surf(L_GRASS_NEAR,p,g); c=mix(c,d.c*1.05,mix(0.42,grass,k)*0.8); } a.r=0.93; return pack(a,c); }
  if(cls==1){ a=surf2(L_ROAD,p,g,m2.r,1.9,0.79); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c*vec3(0.92,0.88,0.84),LAY[L_ROAD].rgb*0.88*pat(L_EARTH_FAR,b,0.85),far*0.8); c*=mix(0.80,1.14,m1.g); a.r=0.92; return pack(a,c); }
  if(cls==2){                                                                        // pietraforte slabs in uneven courses, their faces from the photograph, joints packed with dirt, edges worn round, crowns polished by feet and iron tyres
    vec2 q=rot2(p,0.62)+(vec2(m2.r,m2.g)-0.5)*0.16+(vec2(vn(p*2.1,31u),vn(p*2.1,32u))-0.5)*0.045; float ci=floor(q.y/0.62), cf=q.y-ci*0.62; uint hc=fHash(uint(int(ci)),771u,3u); float len=mix(0.78,1.25,fByte(hc,1)), sx=q.x/len+fByte(hc,2)*7.0, si=floor(sx), sf=(sx-si)*len; uint hs=fHash(uint(int(si)),uint(int(ci)),29u);
    float jw=0.003+0.005*fByte(hs,1), e=min(min(cf,0.62-cf),min(sf,len-sf)); vec2 gd=abs(cf-0.31)>0.31-e-1e-4?vec2(0.0,sign(cf-0.31)):vec2(sign(sf-len*0.5),0.0);
    vec2 pp=p*1.05+vec2(fByte(hs,0),fByte(hs,1))*9.0; a=surf(L_STONE_FINE,pp,g*1.05); c=vec3(0.385,0.312,0.205)*mix(0.84,1.14,fByte(hs,2))*mix(vec3(1.05,1.0,0.90),vec3(0.99,1.0,1.03),fByte(hs,3))*pat(L_STONE_FINE,a,0.95);
    float seen=1.0-smoothstep(0.05,0.30,fw), jt=1.0-smoothstep(jw,jw+0.006+fw,e), rnd=(1.0-smoothstep(jw,jw+0.045,e))*seen, dirt=smoothstep(0.45,0.78,m1.g*0.5+m2.r*0.5); c=mix(c,vec3(0.29,0.235,0.16)*(0.75+0.5*a.h),dirt*0.45); c*=mix(0.90,1.10,m2.g);
    c=mix(c,vec3(0.165,0.130,0.085)*(0.6+0.8*m2.r),jt*mix(0.12,0.80,seen)*mix(0.45,1.0,fByte(hs,0))); c*=1.0-0.18*rnd; vec2 gw=rot2(gd,-0.62); a.n=normalize(vec3(a.n.xy*0.7*(1.0-jt)+gw*rnd*0.45,1.0)); a.h=mix(0.45+0.5*a.h,0.05,jt); a.r=mix(mix(0.88,0.66,smoothstep(0.4,0.7,m2.g)*(1.0-dirt)),0.95,jt); return pack(a,c); }
  if(cls==2||cls==3){ int id=cls==2?L_PAVING_FLAG:L_COBBLE; a=surf2(id,p,g,m1.r,1.5708,1.0); c=a.c*(cls==3?vec3(0.62,0.66,0.72):vec3(1.46,1.43,1.32)); float dirt=smoothstep(0.42,0.75,m1.g*0.55+m2.r*0.45+(0.5-a.h)*0.3); c=mix(c,(cls==2?vec3(0.27,0.215,0.145):vec3(0.205,0.162,0.108))*(0.75+0.5*a.h),dirt*0.50); c*=mix(0.84,1.14,m2.g); if(cls==2){ float worn=smoothstep(0.50,0.70,vn(p/3.7,21u)*0.6+m2.r*0.4); c*=mix(1.0,1.10,worn); a.r-=0.12*worn; } a.r=a.r*0.35+0.55; return pack(a,c); }
  if(cls==4){ a=surf2(L_PAVING_BRICK,p,g,m1.r,1.5708,1.0); c=a.c; float dirt=smoothstep(0.42,0.75,m1.g*0.55+m2.r*0.45); c=mix(c,vec3(0.205,0.162,0.108),dirt*0.4)*mix(0.85,1.14,m2.r); a.r=a.r*0.3+0.62; return pack(a,c); }
  if(cls==11){                                                                         // sandstone quarry: beds of grey stone broken along joints into ledges and blocks, spoil and scrub where it lies flat
    float sl=1.0-N.y, face=smoothstep(0.05,0.20,sl+(m2.r-0.5)*0.10), y=vP.y+(m1.r-0.5)*4.5+(m2.g-0.5)*1.6+(vn(p/1.3,71u)-0.5)*0.45+p.x*0.07; vec2 al=vec2(p.x+p.y*0.45,p.y-p.x*0.45); float bt=3.1, bi=floor(y/bt); uint hb=fHash(uint(int(bi)),51u,9u); float th=mix(0.22,0.78,fByte(hb,0)), yy=fract(y/bt), sub=yy<th?0.0:1.0, f=yy<th?yy/th:(yy-th)/(1.0-th), hm=bt*(yy<th?th:1.0-th);
    uint hr=fHash(uint(int(bi*2.0+sub)),77u,4u); float bw=mix(1.4,6.5,fByte(hr,1)*fByte(hr,1)), jx=al.x/bw+fByte(hr,2)*9.0+(vn(p/1.9,61u)-0.5)*0.75+(vn(p/0.6,62u)-0.5)*0.22+(y-bi*bt)*(fByte(hr,3)-0.5)*0.35, ji=floor(jx), jf=jx-ji; uint hk=fHash(uint(int(ji)),uint(int(bi*2.0+sub)),13u);
    vec2 cu=vec2(al.x,y)*0.30+fByte(hb,1)*5.0; vec4 cg=vec4(dFdx(vec2(al.x,y)),dFdy(vec2(al.x,y)))*0.30; Tex st=surf(L_STONE_HEWN,cu,cg), fl=surf2(L_RIVER_BANK,p*0.8,g*0.8,m2.r,1.9,0.8), li=surf(L_LICHEN,p*0.8,g*0.8), dg=surf(L_GRASS_DRY,p,g);
    vec3 rock=vec3(0.235,0.222,0.192)*mix(0.86,1.12,fByte(hk,2))*mix(vec3(1.08,1.0,0.88),vec3(0.95,1.0,1.06),fByte(hk,3))*pat(L_STONE_HEWN,st,1.1); rock=mix(rock,li.c,0.35*smoothstep(0.45,0.7,m2.g)); rock=mix(rock,vec3(0.27,0.205,0.125)*(0.7+0.6*st.h),0.45*smoothstep(0.55,0.75,m1.g));
    float jw=0.05+fw*0.5, crack=1.0-smoothstep(jw*0.5,jw,min(jf,1.0-jf)*bw), under=1.0-smoothstep(0.0,0.16+fw,f*hm), lip=smoothstep(0.72,0.92,f), keep=1.0-smoothstep(0.6,1.8,fw); crack*=step(0.45,fByte(hk,1))*smoothstep(0.35,0.6,vn(p/1.1+y,63u)); under*=smoothstep(0.30,0.62,vn(al/2.4+bi*3.0,64u)); rock*=1.0-0.62*max(crack,under)*keep; rock=mix(rock,rock*vec3(0.62,0.60,0.56),0.7*smoothstep(0.50,0.72,vn(vec2(al.x*1.7,y*0.35),65u))); rock*=1.0+0.22*lip*keep;
    vec3 spoil=mix(fl.c*vec3(0.95,0.96,0.98),dg.c*0.85,smoothstep(0.45,0.70,m2.g*0.6+m1.r*0.4)); c=mix(spoil,rock,face);
    vec3 T=normalize(vec3(1.0,0.0,0.0)-N*N.x), B=cross(N,T), U=normalize(vec3(0.0,1.0,0.0)-N*N.y+1e-5); vec2 up=vec2(dot(U,T),dot(U,B)), sd=vec2(-up.y,up.x); vec2 tilt=up*(mix(-0.55,0.95,lip)+(fByte(hk,0)-0.5)*0.5)+sd*((fByte(hk,1)-0.5)*0.7+(step(jf,0.5)*2.0-1.0)*0.5*crack); a.n=normalize(vec3(mix(fl.n.xy,st.n.xy*1.2+tilt*mix(0.35,1.0,keep),face),1.0)); a.h=mix(fl.h,st.h*(1.0-0.8*max(crack,under)),face); a.r=0.92; return pack(a,c); }
  if(cls==12||cls==10){ a=surf2(L_RIVER_BANK,p,g,m2.r,1.9,0.8); b=surf(L_ROAD,p,g); c=mix(a.c,b.c*vec3(0.95,0.92,0.85),0.75*smoothstep(0.3,0.8,m1.r*0.5+m2.r*0.5)); return pack(a,c*mix(0.85,1.1,m1.g)); }
  if(cls==13){ a=surf2(L_LITTER,p,g,m2.r,2.0,0.83); b=surf(L_GRASS_FAR,p,g); c=mix(a.c,b.c*0.75,0.30+0.4*far*m1.r); a.r=0.93; return pack(a,c); }
  a=surf2(L_ROAD,p,g,m2.r,2.1,0.83); return pack(a,a.c); }
// light that sunlit walls and paving across a street return into its shade: about a third of the view is walls, half of them lit, albedo .42 .34 .24 (estimate). shut 0 open .. 1 deep in a street
vec3 streetLight(vec3 albedo, float shut){ return uKeyE*vec3(0.42,0.34,0.24)*albedo*(0.10*shut*smoothstep(0.02,0.25,uKeyDir.y)/3.14159); }
void main(){
  vec3 N=normalize(vN); vec2 p=vP.xz; vec4 g=vec4(dFdx(p),dFdy(p)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP);
  // masks that never repeat: sums of hash noise across the whole plain
  vec4 m1=vec4(fbm2(p/47.0,11u),fbm2(rot2(p,0.9)/31.0,12u),0.0,0.0), m2=vec4(fbm2(rot2(p,0.4)/9.0,13u),fbm2(p/6.1,14u),0.0,0.0); m1=clamp((m1-0.5)*1.7+0.5,0.0,1.0); m2=clamp((m2-0.5)*1.7+0.5,0.0,1.0);
  int c0=int(uClassDefault+0.5), c1=c0; float w=0.0; 
  if(uClassOn>0.5){ vec2 sz=vec2(textureSize(uClass,0)), t=(p-uClassBox.xy)/uClassBox.zw*sz, jit=(vec2(m2.x,m2.y)-0.5)*1.1, q=t+jit-0.5, f=fract(q), i=floor(q);        // nearest two classes around the jittered point
    if(all(greaterThanEqual(t,vec2(0.0)))&&all(lessThan(t,sz))){ ivec2 a=ivec2(i), mx=ivec2(sz)-1; vec4 cl=floor(vec4(texelFetch(uClass,clamp(a,ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(1,0),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(0,1),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+1,ivec2(0),mx),0).r)*255.0+0.5);
      vec4 ww=vec4((1.0-f.x)*(1.0-f.y),f.x*(1.0-f.y),(1.0-f.x)*f.y,f.x*f.y); float best=-1.0; for(int k=0;k<4;k++){ float s=0.0; for(int j=0;j<4;j++) if(abs(cl[j]-cl[k])<0.5) s+=ww[j]; if(s>best){ best=s; c0=int(cl[k]); } } c1=c0; float sec=0.0; for(int k=0;k<4;k++) if(int(cl[k])!=c0&&ww[k]>sec){ sec=ww[k]; c1=int(cl[k]); } w=c1!=c0?1.0-best:0.0; } }
  G a=ground(c0,p,g,fw,dist,m1,m2,N); if(c1!=c0&&w>0.02){ G b=ground(c1,p,g,fw,dist,m1,m2,N); float k=smoothstep(0.42,0.58,w+(b.h-a.h)*0.25); a.c=mix(a.c,b.c,k); a.n=normalize(mix(a.n,b.n,k)); a.r=mix(a.r,b.r,k); }
  float slope=1.0-N.y; if(slope>0.12&&c0!=2&&c0!=3&&c0!=4&&c0!=11){ Tex r=surf2(L_STONE_HEWN,vec2(p.x+p.y*0.3,vP.y),vec4(dFdx(vec2(p.x+p.y*0.3,vP.y)),dFdy(vec2(p.x+p.y*0.3,vP.y))),m2.r,1.3,0.7); float k=smoothstep(0.22,0.42,slope+(m2.r-0.5)*0.16); a.c=mix(a.c,vec3(0.26,0.225,0.165)*pat(L_STONE_HEWN,r,0.9),k); a.n=normalize(mix(a.n,r.n,k)); }
  Surface s=nibSurface(vP,N,cameraPosition); vec3 T=normalize(vec3(1.0,0.0,0.0)-N*N.x), B=cross(N,T); s.N=normalize(T*a.n.x-B*a.n.y*-1.0+N*a.n.z); s.albedo=max(a.c,vec3(0.004)); s.rough=clamp(a.r,0.3,1.0); s.spec=0.03; s.ao=mix(1.0,0.65+0.35*a.h,1.0-smoothstep(0.03,0.15,fw));
#ifdef CITY_VIS
  s.emissive=streetLight(s.albedo,1.4*(1.0-cityVis(vP,vec3(0.0,1.0,0.0))));
#else
  if(c0>1&&c0<5){ s.ao*=0.62; s.emissive=streetLight(s.albedo,1.0); }
#endif
  outColor=litSurface(s,cameraPosition);
}`;
export function groundUniforms() { const t = new THREE.DataTexture(new Uint8Array([1]), 1, 1, THREE.RedFormat); t.needsUpdate = true; return { uClass: { value: t }, uClassBox: { value: new THREE.Vector4(0, 0, 1, 1) }, uClassOn: { value: 0 }, uClassDefault: { value: 1 } }; }
