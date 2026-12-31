// Terrain, streets, squares and fields. World-space mapping. A class map says what grows or lies where; far scans carry the picture from the air,
// near scans under the feet; borders are broken up by the height of the photographs, so no straight texel edges show.
import * as THREE from 'three';
import { surfGLSL } from './surf.glsl.js';
import { masonryGLSL } from './masonry.glsl.js';
import { RIVER_GLSL, SHORE_GLSL } from './shore.glsl.js';
import { H_LAYERS } from './table.js';
export const CLASSES = ['grass', 'earth', 'paving_flag', 'sampietrini', 'paving_brick', 'gravel', 'field_ploughed', 'field_green', 'vineyard', 'olive_ground', 'sand', 'rock', 'river_bank', 'litter', 'stubble', 'garden'];
export const GROUND_VERT = /* glsl */`
out vec3 vP; out vec3 vN;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
export const GROUND_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; layout(location=0) out vec4 outColor;
uniform sampler2D uClass; uniform vec4 uClassBox; uniform float uClassOn; uniform float uClassDefault; uniform sampler2D uHollow; uniform float uHollowOn;
${surfGLSL}
const int SOFT0=${H_LAYERS.length};
${masonryGLSL}
${RIVER_GLSL}
${SHORE_GLSL}
float gUp=9.0;
float gSun=1.0, gWet=0.0;
struct G { vec3 c; vec3 n; float r; float h; };
G pack(Tex t, vec3 c){ G o; o.c=c; o.n=t.n; o.r=t.r; o.h=t.h; return o; }
// strips of land: long narrow plots, each with its own crop, turned by the lie of the land
struct Plot { uint id; vec2 q; float edge; float ang; };
Plot plotAt(vec2 p, vec2 size){ vec2 big=floor(p/420.0+vec2(vn(p/900.0,3u),vn(p/900.0,4u))*0.0); uint hb=fHash(uint(int(big.x)),uint(int(big.y)),301u); Plot o; o.ang=(fByte(hb,0)-0.5)*1.2; vec2 q=rot2(p,o.ang); float row=floor(q.y/size.y); uint hr=fHash(uint(int(row)),hb,302u); float x=q.x+fByte(hr,0)*size.x, col=floor(x/size.x);
  o.id=fHash(uint(int(col)),uint(int(row)),hb); o.q=q; vec2 f=vec2(fract(x/size.x)*size.x,fract(q.y/size.y)*size.y); vec2 e=min(f,size-f), b=min(fract(p/420.0),1.0-fract(p/420.0))*420.0; o.edge=min(min(e.x,e.y),min(b.x,b.y)); return o; }
// The lie of the fields, the same numbers as tools/geo/ground.py (hsh, district, warp, ANG, bound): x along the furrows, y across, z tone of the strip, w its hash
float hshf(uint h){ return float(h>>8u)/16777216.0; }
uint hshi(uint h, int v){ h=(h^uint(v))*16777619u; h^=h>>13u; h*=0x5bd1e995u; h^=h>>15u; return h; }
float hsh3(int a,int b,int c){ return hshf(hshi(hshi(hshi(2166136261u,a),b),c)); }
vec4 fieldAt(vec2 p, bool plain){
  vec2 x=p+vec2(26.0*sin(p.y/148.0)+11.0*sin(p.x/61.0+p.y/83.0),24.0*sin(p.x/163.0+2.0)+10.0*sin(p.y/57.0-p.x/71.0)); ivec2 c=ivec2(floor(x/420.0)), b=c; float best=1e18;
  for(int i=-1;i<2;i++) for(int j=-1;j<2;j++){ ivec2 k=c+ivec2(i,j); vec2 d=x-(vec2(k)+0.1+0.8*vec2(hsh3(k.x,k.y,21),hsh3(k.x,k.y,22)))*420.0; float q=dot(d,d); if(q<best){ best=q; b=k; } }
  float a=plain?radians(-22.0)+(hsh3(b.x,b.y,3)-0.5)*0.30:(hsh3(b.x,b.y,4)-0.5)*2.6; vec2 y=p+vec2(4.2*sin(p.y/71.0+1.0)+2.4*sin((p.x+p.y)/47.0+0.3)+0.8*sin(p.y/19.0-p.x/27.0),4.2*sin(p.x/83.0+2.0)+2.4*sin((p.x-p.y)/53.0+1.7)+0.8*sin(p.x/21.0+p.y/31.0));
  float ca=cos(a), sa=sin(a); vec2 uv=vec2(y.x*ca+y.y*sa,-y.x*sa+y.y*ca); int m=int(floor(uv.y/11.0)); uint h=hshi(hshi(hshi(2166136261u,m),b.x),b.y); return vec4(uv,hshf(h),a); }
// street slabs: flat stones with straight, tight edges, laid in courses along or across the street; only the arrises are chipped. The direction of a street comes from uCourse (setStreetDirection), else the old town's grid
uniform sampler2D uCourse; uniform vec4 uCourseBox; uniform float uCourseOn;
float courseAngle(vec2 p){ if(uCourseOn<0.5) return 0.0; vec2 t=(p-uCourseBox.xy)/uCourseBox.zw; if(any(lessThan(t,vec2(0.0)))||any(greaterThan(t,vec2(1.0)))) return 0.0; return texture(uCourse,t).r*3.14159265; }
vec2 flagWarp(vec2 p, float an, float fw){ vec2 q=rot2(p,-an); if(fw<0.02) q+=(vec2(vn(p/0.09,35u),vn(p/0.09,36u))-0.5)*0.008; return q; }
#define FLAG(q) ashlar(q,29u,vec2(0.98,0.60),0.42)
vec2 slabTilt(uint h){ uint k=fHash(h,3u,8u); return (vec2(fByte(k,0),fByte(k,1))-0.5)*0.042; }
float flagH(vec2 q, vec2 pt, vec4 g){ Block b=FLAG(q); uint k=fHash(b.h,3u,8u); float e=min(b.d.x,b.d.y), jw=0.004+0.007*fByte(b.h,1), t=surf(L_STONE_FINE,pt+vec2(fByte(b.h,0),fByte(b.h,3))*9.0,g).h; vec2 r=q-b.c;
  float worn=1.0-0.10*(1.0-dot(r,r)/max(dot(b.half_,b.half_),0.01)); return (0.60+0.22*(fByte(k,2)-0.5)+dot(r,slabTilt(b.h))*8.0+0.20*(t-0.5))*worn*smoothstep(-0.002,0.030+0.02*fByte(k,3),e-jw+(t-0.5)*0.012)+0.04*t; }
// straw and chaff from carts and stables, lying in drifts
float straw(vec2 p, float cell, uint sd){ ivec2 q=ivec2(floor(p/cell)); float o=0.0; for(int i=0;i<2;i++) for(int j=0;j<2;j++){ ivec2 c=q+ivec2(i,j)-ivec2(fract(p.x/cell)<0.5?1:0,fract(p.y/cell)<0.5?1:0); uint h=fHash(uint(c.x),uint(c.y),sd); vec2 m=(vec2(c)+vec2(fByte(h,0),fByte(h,1)))*cell-p; float a=fByte(h,2)*6.28, l=cell*(0.16+0.24*fByte(h,3)); vec2 d=vec2(cos(a),sin(a)); float t=clamp(dot(-m,d),-l,l); vec2 e=-m-d*t+vec2(-d.y,d.x)*t*t*2.0*(fByte(h,1)-0.5)/cell; o=max(o,1.0-smoothstep(0.0008,0.0022,length(e))); } return o; }
// Colour of open land from above, taken from photographs of real ground (15 to 25 m a print), against their mean. Laid in random patches so that no print is known again,
// and at three sizes, so that a hill keeps the broken colour of real land at every distance: a print also stands for four and fifteen times its size
vec3 aerial(int id, vec2 p, vec4 g, float fw, out float bare){ vec3 o=vec3(1.0); bare=0.0; float S=1.0/LAY[id].w; vec3 mean=LAY[id].rgb;
  for(int k=0;k<3;k++){ float sz=S*(k==0?1.0:k==1?3.9:15.7), w=k==0?0.95:k==1?0.62:0.36; w*=1.0-smoothstep(0.10,0.45,fw/sz); if(w<0.01) continue; vec2 st=(k==0?p:rot2(p,0.9*float(k)))/(sz*0.46); st=vec2(st.x-0.57735*st.y,1.1547*st.y); vec2 b=floor(st), f=st-b; float z=1.0-f.x-f.y; vec3 q=z>0.0?vec3(z,f.y,f.x):vec3(-z,1.0-f.y,1.0-f.x); q=q*q*q; q/=q.x+q.y+q.z; vec3 t=vec3(0.0); 
    for(int i=0;i<3;i++){ if(q[i]<0.02) continue; vec2 v=z>0.0?(i==0?b:i==1?b+vec2(0.0,1.0):b+vec2(1.0,0.0)):(i==0?b+1.0:i==1?b+vec2(1.0,0.0):b+vec2(0.0,1.0)); ivec2 iv=ivec2(v); uint h=fHash(uint(iv.x),uint(iv.y),uint(id*7+k)+901u); float a=fByte(h,2)*6.2832, c=cos(a), n=sin(a); mat2 R=mat2(c,n,-n,c); t+=q[i]*textureGrad(tSC,vec3(R*p/sz+vec2(fByte(h,0),fByte(h,1)),float(id-SOFT0)),R*g.xy/sz,R*g.zw/sz).rgb; }
    vec3 u=clamp(t/mean,vec3(0.25),vec3(2.4)); u.b=min(u.b,u.g*1.10); u.r=min(u.r,u.g*1.22); u=1.0+(u-1.0)*(k==0?1.0:1.5); o*=mix(vec3(1.0),max(u,vec3(0.3)),w); if(k>0) bare+=w*(u.r-u.g*0.55-0.45); } return clamp(o,vec3(0.22),vec3(2.8)); }
G ground(int cls, vec2 p, vec4 g, float fw, float dist, vec4 m1, vec4 m2, vec3 N){
  float far=smoothstep(35.0,150.0,dist); Tex a,b; vec3 c;
  if(cls==0||cls==14||cls==15||cls==9||cls==7){                                      // living and dry grass, young wheat, ground under olives
    a=surf2(L_GRASS_FAR,p,g,m1.r,2.1,0.71); b=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83); Tex d=surf2(L_GRASS_DRY,p,g,m2.g,2.4,0.87); float dry=cls==14?0.85:cls==0?0.10+0.42*smoothstep(0.45,0.72,m1.g*0.6+m2.r*0.4)+0.18*sat(-N.z*1.5):cls==9?0.38+0.3*m1.r:cls==15?0.12:0.03;
    vec3 near=mix(b.c,d.c,smoothstep(0.35,0.65,dry+(d.h-0.5)*0.4)), aer=mix(a.c*vec3(0.95,1.0,1.0),LAY[L_GRASS_DRY].rgb*pat(L_GRASS_FAR,a,0.9)*0.86,dry); c=mix(near,aer,far); a=mixT(b,a,far); a.r=0.92;
    c=mix(vec3(dot(c,vec3(0.30,0.55,0.15))),c,0.56)*vec3(1.08,0.98,0.90); c*=mix(vec3(0.80,0.90,0.78),vec3(1.16,1.08,1.05),m1.r);
    if(cls==7){                                                                        // April wheat, a hand or two high, sown on ridges with a furrow between
      vec4 fd=vec4(p,0.5,0.0); if(fw<3.0) fd=fieldAt(p,vP.y<72.0); float per=0.92, wob=(vn(vec2(fd.x/5.1,fd.y/2.3),44u)-0.5)*0.34+(vn(p/0.8,45u)-0.5)*0.16, x=(fd.y+wob)/per, rh=fByte(fHash(uint(int(floor(x))),uint(int(floor(fd.x/6.0+vn(vec2(x,1.0),3u)*4.0))),46u),0), k=1.0-smoothstep(0.16,0.42,fw), f=0.5+0.5*cos(6.2832*x);
      Tex so=surf2(L_SOIL,p,g,m2.r,1.9,0.8); float thin=vn(p/7.3,47u)*0.55+vn(p/2.1,48u)*0.30+rh*0.25, up=sat(mix(0.62,smoothstep(0.10,0.62,f+(b.h-0.5)*0.55),k)*mix(0.35,1.25,smoothstep(0.28,0.62,thin))); vec3 leaf=mix(vec3(0.060,0.078,0.033),vec3(0.108,0.116,0.054),sat(m1.r*0.5+fd.z*0.45+rh*0.15))*mix(pat(L_GRASS_NEAR,b,1.0),pat(L_GRASS_FAR,a,0.7),far);
      leaf=mix(leaf,vec3(0.135,0.122,0.056)*pat(L_GRASS_NEAR,b,0.8),0.55*smoothstep(0.62,0.80,vn(p/13.0,49u)*0.7+m2.g*0.3)); c=mix(so.c*mix(0.95,1.35,fd.z),leaf,up); a.n=normalize(mix(so.n,b.n,up)+vec3(-sin(fd.w),cos(fd.w),0.0)*sin(6.2832*x)*0.42*k); a.h=mix(so.h*0.5,b.h,up); }
    if(cls==0&&fw<0.6){ vec2 pn=p/61.0+(vec2(vn(p/9.0,52u),vn(p/9.0,53u))-0.5)*0.10; float pv=vn(pn,51u)-0.5, w=abs(pv)/max(length(vnG(pn,51u))/61.0,0.004), tr=(1.0-smoothstep(0.22,0.60+fw,w+(b.h-0.5)*0.35))*smoothstep(0.38,0.55,vn(p/83.0,54u)); if(tr>0.01){ Tex so=surf2(L_ROAD,p,g,m2.r,1.9,0.8); c=mix(c,so.c*vec3(0.88,0.84,0.78),tr*0.85); a.n=normalize(mix(a.n,so.n,tr)); a.h=mix(a.h,so.h*0.5,tr); } }      // trodden by people and goats
    if(cls==15){                                                                       // kitchen gardens: plots of their own size and direction, dug earth, rows of greens, trodden paths of the same earth
      vec2 pw=p+(vec2(vn(p/2.3,41u),vn(p/2.3,42u))-0.5)*0.55+(m1.rg-0.5)*5.0, pc=floor(pw/vec2(27.0,33.0)); uint hp=fHash(uint(int(pc.x)),uint(int(pc.y)),812u); vec2 q=rot2(pw,(fByte(hp,0)-0.5)*0.9+(fByte(hp,1)>0.5?1.5708:0.0)); vec2 size=vec2(mix(1.3,3.4,fByte(hp,2)),mix(5.0,12.0,fByte(hp,3)));
      float cx=floor(q.x/size.x), sh=fByte(fHash(uint(int(cx)),hp,3u),0)*size.y; vec2 id=vec2(cx,floor((q.y+sh)/size.y)), f=vec2(q.x-cx*size.x,q.y+sh-id.y*size.y); uint h=fHash(uint(int(id.x)),uint(int(id.y)),hp); float e=min(min(f.x,size.x-f.x),min(f.y,size.y-f.y)), path=1.0-smoothstep(0.16,0.34+fw,e);
      Tex s2=surf2(L_SOIL,p,g,m2.r,1.9,0.8), ro=surf(L_ROAD,p,g); vec3 crop=mix(vec3(0.060,0.082,0.032),vec3(0.115,0.120,0.058),fByte(h,0))*pat(L_GRASS_NEAR,b,0.9), weeds=mix(a.c,d.c,0.5)*0.85; float row=0.5+0.5*cos(f.x*6.2832/mix(0.32,0.62,fByte(h,2))), nr=1.0-smoothstep(0.08,0.25,fw), full=fByte(h,1);
      float cover=mix(0.55,smoothstep(0.35,0.75,row*0.8+(b.h-0.5)*0.5),nr)*(full<0.22?0.10:full<0.72?0.75:1.15)*mix(0.7,1.1,m2.g); vec3 bedc=mix(s2.c*mix(0.95,1.35,fByte(h,3)),full>0.88?weeds:crop,sat(cover)); vec3 pathc=mix(s2.c*1.55,ro.c*0.62,0.45)*mix(0.85,1.1,m2.r); pathc=mix(pathc,weeds,0.45*smoothstep(0.45,0.7,m2.g));
      c=mix(bedc,pathc,path*0.8); c=mix(c,weeds,smoothstep(0.62,0.80,m1.g)*0.7); a.n=normalize(mix(s2.n,b.n,sat(cover))+vec3(rot2(vec2(sin(f.x*6.2832/0.45)*0.35*nr*(1.0-path),0.0),-0.0),0.0)); a.h=mix(s2.h,b.h,sat(cover)); a.r=0.93; }
    if(cls==9){ Tex e=surf(L_EARTH_FAR,p,g); c=mix(c,e.c*0.9,0.35*smoothstep(0.4,0.7,m2.r)); }
    return pack(a,c); }
  if(cls==6||cls==8){ a=surf2(L_SOIL,p,g,m2.r,1.7,0.8); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c,LAY[L_SOIL].rgb*1.25*pat(L_EARTH_FAR,b,0.8),far); c*=mix(0.82,1.2,m1.r); vec4 fd=vec4(p,0.5,0.0); if(fw<3.0) fd=fieldAt(p,vP.y<72.0); float per=cls==6?0.88:2.6, x=(fd.y+(vn(vec2(fd.x/6.3,fd.y/2.0),44u)-0.5)*0.30+(vn(p/0.7,45u)-0.5)*0.20)/per, f=0.5+0.5*cos(6.2832*x), k=1.0-smoothstep(per*0.18,per*0.5,fw); 
    if(cls==6){ float clod=surf2(L_SOIL,p*0.41,g*0.41,m1.g,1.7,0.8).h; a.n=normalize(vec3(a.n.xy*1.35,a.n.z)+vec3(-sin(fd.w),cos(fd.w),0.0)*sin(6.2832*x)*0.60*k); c*=mix(1.0,0.66+0.50*f+0.25*(clod-0.5),k)*mix(0.80,1.22,fd.z); Tex d=surf(L_GRASS_NEAR,p,g); c=mix(c,d.c,0.50*smoothstep(0.52,0.86,vn(vec2(fd.x/17.0,fd.y/1.9),47u)*0.40+vn(vec2(fd.x/3.1,fd.y/0.9),50u)*0.25+m1.g*0.25+d.h*0.12)*(1.0-0.5*f*k)); }
    else { float grass=smoothstep(0.40,0.72,f*0.6+(m2.g-0.5)*0.6+0.25*vn(p/3.1,48u)); Tex d=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83), e=surf2(L_GRASS_DRY,p,g,m1.g,2.4,0.87); c=mix(c,mix(d.c,e.c,smoothstep(0.4,0.7,m1.g)*0.6)*1.02,mix(0.48,grass,k)*0.85); } a.r=0.93; return pack(a,c); }
  if(cls==1){ a=surf2(L_ROAD,p,g,m2.r,1.9,0.79); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c*vec3(0.92,0.88,0.84),LAY[L_ROAD].rgb*0.88*pat(L_EARTH_FAR,b,0.85),far*0.8); c*=mix(0.80,1.14,m1.g); a.r=0.92;
    Tex so=surf2(L_SOIL,p,g,m1.g,1.7,0.8), gd=surf2(L_GRASS_DRY,p,g,m2.g,2.4,0.87); float z=vn(p/3.7,180u)*0.5+vn(p/1.1,181u)*0.3+m2.r*0.2, ds=smoothstep(0.46,0.60,z+(so.h-0.5)*0.22); c=mix(c,so.c*vec3(1.30,1.18,1.02),ds*0.75); a.n=normalize(mix(a.n,so.n,ds*0.8)); a.h=mix(a.h,so.h,ds*0.8);       // crumbled earth, trodden earth, weeds that nobody pulled
    float wd=smoothstep(0.54,0.68,vn(p/2.3,182u)*0.6+vn(p/0.6,183u)*0.3+(gd.h-0.5)*0.25)*(dot(p,p)>2.9e6||gUp>16.0?0.85:0.25); c=mix(c,mix(gd.c*0.8,LAY[L_GRASS_NEAR].rgb*(0.6+0.9*gd.h),0.55),wd); a.n=normalize(mix(a.n,gd.n,wd)); a.h=mix(a.h,gd.h,wd); return pack(a,c); }
  if(cls==2){                                                                        // pietraforte slabs in uneven courses, their faces from the photograph, joints packed with dirt, edges worn round, crowns polished by feet and iron tyres
    float an=courseAngle(p); vec2 q=flagWarp(p,an,fw), qw=q-rot2(p,-an), p2=p; float sunk=1.0, hol=1.0;
#if defined(WALL_MARCH) && WALL_MARCH>20
    if(dist<38.0&&fw<0.016){ vec3 V=normalize(cameraPosition-vP); float dep=0.030*(1.0-smoothstep(24.0,38.0,dist)), t=0.0, da=1.0/18.0, hh=0.0, ph=1.0; vec2 dir=-V.xz/max(V.y,0.10)*dep; for(int i=0;i<18;i++){ vec2 x=p+dir*t; hh=flagH(rot2(x,-an)+qw,x,g); if(hh>=1.0-t) break; ph=hh; t+=da; }
      float t0=1.0-(t-da)-ph, t1=hh-(1.0-t); t=clamp(t-da*clamp(t1/max(t0+t1,1e-4),0.0,1.0),0.0,1.0); p2=p+dir*t; q=rot2(p2,-an)+qw; float h0=flagH(q,p2,g);
      if(uKeyDir.y>0.02){ vec2 dl=uKeyDir.xz/max(uKeyDir.y,0.12)*dep; float oc=0.0; for(int i=1;i<8;i++){ float f=float(i)/7.0*(1.0-h0); vec2 x=p2+dl*f; oc=max(oc,(flagH(rot2(x,-an)+qw,x,g)-(h0+f)-0.02)/(0.06+0.12*f)); } gSun=1.0-sat(oc); } hol=mix(0.55,1.0,smoothstep(0.15,0.55,h0)); }
#endif
    Block bk=FLAG(q); uint hs=fHash(bk.h,3u,8u); vec2 r=q-bk.c, df=bk.d.x<bk.d.y?vec2(sign(r.x),0.0):vec2(0.0,sign(r.y)); float e=min(bk.d.x,bk.d.y), jw=0.004+0.007*fByte(bk.h,1), seen=1.0-smoothstep(0.05,0.30,fw); vec2 so=vec2(fByte(bk.h,0),fByte(bk.h,3))*9.0; float qa=floor(fByte(hs,0)*4.0)*1.5708;
    a=surf(L_STONE_FINE,p2+so,g); Tex hw=surf(L_STONE_HEWN,rot2(p2,qa)*0.55+so.yx,vec4(rot2(g.xy,qa),rot2(g.zw,qa))*0.55); a.n.xy=a.n.xy*0.8+rot2(hw.n.xy,-qa)*0.45; float tone=fByte(hs,2);
    c=vec3(0.312,0.274,0.212)*mix(1.0,mix(0.82,1.14,tone),mix(0.45,1.0,seen))*mix(vec3(1.06,1.0,0.90),vec3(0.95,1.0,1.08),fByte(hs,3))*pat(L_STONE_FINE,a,0.95)*pat(L_STONE_HEWN,hw,0.45*seen);
    float low=smoothstep(0.42,0.66,vn(p/3.3,37u)*0.55+vn(p/1.1,38u)*0.25+m2.r*0.20), jt=1.0-smoothstep(jw,jw+0.005+fw,e+(a.h-0.5)*0.012*seen), rnd=(1.0-smoothstep(jw,jw+0.050,e))*seen, dirt=smoothstep(0.40,0.86,low*0.62+(0.5-a.h)*0.40+0.35*rnd+m1.g*0.18);
    vec3 mud=vec3(0.205,0.166,0.115)*(0.70+0.6*a.h); c=mix(c,mud*1.12,dirt*0.58); c*=mix(0.90,1.10,m2.g); float fill=mix(0.45,1.0,vn(p/0.7,39u)); c=mix(c,mix(mud*0.42,mud*0.85,fill),jt*mix(0.16,0.90,seen)); c=mix(c,vec3(0.060,0.075,0.028)*(0.6+0.8*a.h),jt*seen*0.75*smoothstep(0.66,0.80,vn(p/1.7,40u)));       // packed dirt, and grass where nobody walks
    float damp_=smoothstep(0.74,0.86,vn(p/2.7,41u)*0.7+low*0.3); c*=1.0-0.42*damp_; vec2 gw=rot2(df,an), tl=rot2(slabTilt(bk.h),an); a.n=normalize(vec3(a.n.xy*0.85*(1.0-0.6*jt)+(gw*rnd*rnd*0.55-tl*0.55)*seen,1.0)); a.h=mix(0.45+0.5*a.h,0.05,jt)*hol;
    a.r=mix(mix(0.86,0.58,smoothstep(0.35,0.75,1.0-low)*(0.5+0.5*a.h)),0.95,max(jt,dirt*0.7)); a.r=mix(a.r,0.40,damp_*0.8); return pack(a,c); }
  if(cls==2||cls==3){ int id=cls==2?L_PAVING_FLAG:L_COBBLE; a=surf2(id,p,g,m1.r,1.5708,1.0); c=a.c*(cls==3?vec3(0.62,0.66,0.72):vec3(1.46,1.43,1.32)); float dirt=smoothstep(0.42,0.75,m1.g*0.55+m2.r*0.45+(0.5-a.h)*0.3); c=mix(c,(cls==2?vec3(0.27,0.215,0.145):vec3(0.205,0.162,0.108))*(0.75+0.5*a.h),dirt*0.50); c*=mix(0.84,1.14,m2.g); if(cls==2){ float worn=smoothstep(0.50,0.70,vn(p/3.7,21u)*0.6+m2.r*0.4); c*=mix(1.0,1.10,worn); a.r-=0.12*worn; } a.r=a.r*0.35+0.55; return pack(a,c); }
  if(cls==4){ a=surf2(L_PAVING_BRICK,p,g,m1.r,1.5708,1.0); c=a.c; float dirt=smoothstep(0.42,0.75,m1.g*0.55+m2.r*0.45); c=mix(c,vec3(0.205,0.162,0.108),dirt*0.4)*mix(0.85,1.14,m2.r); a.r=a.r*0.3+0.62; return pack(a,c); }
  if(cls==11){                                                                         // sandstone quarry: beds of grey stone broken along joints into ledges and blocks, spoil and scrub where it lies flat
    float sl=1.0-N.y, face=smoothstep(0.05,0.20,sl+(m2.r-0.5)*0.10), y=vP.y+(m1.r-0.5)*4.5+(m2.g-0.5)*1.6+(vn(p/1.3,71u)-0.5)*0.45+p.x*0.07; vec2 al=vec2(p.x+p.y*0.45,p.y-p.x*0.45); float bt=3.1, bi=floor(y/bt); uint hb=fHash(uint(int(bi)),51u,9u); float th=mix(0.22,0.78,fByte(hb,0)), yy=fract(y/bt), sub=yy<th?0.0:1.0, f=yy<th?yy/th:(yy-th)/(1.0-th), hm=bt*(yy<th?th:1.0-th);
    uint hr=fHash(uint(int(bi*2.0+sub)),77u,4u); float bw=mix(1.4,6.5,fByte(hr,1)*fByte(hr,1)), jx=al.x/bw+fByte(hr,2)*9.0+(vn(p/1.9,61u)-0.5)*0.75+(vn(p/0.6,62u)-0.5)*0.22+(y-bi*bt)*(fByte(hr,3)-0.5)*0.35, ji=floor(jx), jf=jx-ji; uint hk=fHash(uint(int(ji)),uint(int(bi*2.0+sub)),13u);
    float hz=abs(N.x)>abs(N.z)?p.y:p.x; vec4 cg=vec4(abs(N.x)>abs(N.z)?g.y:g.x,dFdx(vP.y),abs(N.x)>abs(N.z)?g.w:g.z,dFdy(vP.y))*0.30; vec2 cu=vec2(hz,y)*0.30+fByte(hb,1)*5.0; Tex st=surf(L_STONE_HEWN,cu,cg), fl=surf2(L_RIVER_BANK,p*0.8,g*0.8,m2.r,1.9,0.8), li=surf(L_LICHEN,p*0.8,g*0.8), dg=surf(L_GRASS_DRY,p,g);
    vec3 rock=vec3(0.235,0.222,0.192)*mix(0.86,1.12,fByte(hk,2))*mix(vec3(1.08,1.0,0.88),vec3(0.95,1.0,1.06),fByte(hk,3))*pat(L_STONE_HEWN,st,1.1); rock=mix(rock,li.c,0.35*smoothstep(0.45,0.7,m2.g)); rock=mix(rock,vec3(0.27,0.205,0.125)*(0.7+0.6*st.h),0.45*smoothstep(0.55,0.75,m1.g));
    float jw=0.05+fw*0.5, crack=1.0-smoothstep(jw*0.5,jw,min(jf,1.0-jf)*bw), under=1.0-smoothstep(0.0,0.16+fw,f*hm), lip=smoothstep(0.72,0.92,f), keep=1.0-smoothstep(0.6,1.8,fw); crack*=step(0.45,fByte(hk,1))*smoothstep(0.35,0.6,vn(p/1.1+y,63u)); under*=smoothstep(0.30,0.62,vn(al/2.4+bi*3.0,64u)); rock*=1.0-0.62*max(crack,under)*keep; rock=mix(rock,rock*vec3(0.62,0.60,0.56),0.7*smoothstep(0.50,0.72,vn(vec2(al.x*1.7,y*0.35),65u))); rock*=1.0+0.22*lip*keep;
    vec3 spoil=mix(fl.c*vec3(0.95,0.96,0.98),dg.c*0.85,smoothstep(0.42,0.66,m2.g*0.36+m1.r*0.26+vn(p/1.7,66u)*0.22+vn(p/0.43,67u)*0.16+(dg.h-fl.h)*0.45)); c=mix(spoil,rock,face);
    vec3 T=normalize(vec3(1.0,0.0,0.0)-N*N.x), B=cross(N,T), U=normalize(vec3(0.0,1.0,0.0)-N*N.y+1e-5); vec2 up=vec2(dot(U,T),-dot(U,B)), sd=vec2(-up.y,up.x); vec2 tilt=up*(mix(-0.55,0.95,lip)+(fByte(hk,0)-0.5)*0.5)+sd*((fByte(hk,1)-0.5)*0.7+(step(jf,0.5)*2.0-1.0)*0.5*crack); a.n=normalize(vec3(mix(fl.n.xy,st.n.xy*1.2+tilt*mix(0.35,1.0,keep),face),1.0)); a.h=mix(fl.h,st.h*(1.0-0.8*max(crack,under)),face); a.r=0.92; return pack(a,c); }
  if(cls==12||cls==10){ vec2 p2=p; float sh=1.0;
#if defined(WALL_MARCH) && WALL_MARCH>20
    if(dist<26.0&&fw<0.012){ float k=cobbleK(shoreSort(p,gUp)), dep=(k<1.0?0.075:0.028)*(1.0-smoothstep(16.0,26.0,dist)), t=0.0, da=1.0/14.0, hh=0.0, ph=1.0; vec3 V=normalize(cameraPosition-vP); vec2 dir=-V.xz/max(V.y,0.12)*dep;      // pebbles stand out of the shore and shade each other
      for(int i=0;i<14;i++){ hh=surf2(L_RIVER_BANK,(p+dir*t)*k,g*k,0.5,2.1,0.8).h; if(hh>=1.0-t) break; ph=hh; t+=da; } float t0=1.0-(t-da)-ph, t1=hh-(1.0-t); t=clamp(t-da*clamp(t1/max(t0+t1,1e-4),0.0,1.0),0.0,1.0); p2=p+dir*t;
      if(uKeyDir.y>0.02){ vec2 dl=uKeyDir.xz/max(uKeyDir.y,0.14)*dep; float h0=surf2(L_RIVER_BANK,p2*k,g*k,0.5,2.1,0.8).h, oc=0.0; for(int i=1;i<6;i++){ float f=float(i)/5.0*(1.0-h0); oc=max(oc,(surf2(L_RIVER_BANK,(p2+dl*f)*k,g*k,0.5,2.1,0.8).h-(h0+f)-0.03)/0.12); } gSun=1.0-sat(oc); } }
#endif
    a=shore(p2,g,gUp,fw); c=a.c; float gr=smoothstep(1.55,2.6,gUp+(vn(p/1.7,65u)-0.5)*1.5+(vn(p/0.45,66u)-0.5)*0.6); if(gr>0.01){ Tex d=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83), e=surf2(L_GRASS_DRY,p,g,m1.g,2.4,0.87); float dy=smoothstep(0.35,0.65,m1.g+(e.h-0.5)*0.4); vec3 gc=mix(mix(vec3(dot(d.c,vec3(0.3,0.55,0.15))),d.c,0.74),e.c,dy); float kk=smoothstep(0.35,0.65,gr+(d.h-a.h)*0.5); c=mix(c,gc,kk*0.92); a.n=normalize(mix(a.n,d.n,kk)); a.h=mix(a.h,d.h,kk); a.r=mix(a.r,0.92,kk); }
    if(gUp>0.3&&gUp<1.8&&dist<18.0&&fw<0.005){ float l=max(exp(-pow((gUp-0.58)/0.12,2.0)),exp(-pow((gUp-1.42)/0.2,2.0)))*smoothstep(0.38,0.6,vn(p/vec2(3.7,2.9),115u)); float st=max(straw(p,0.21,157u),straw(rot2(p,0.8)+3.0,0.13,158u))*l*(1.0-smoothstep(12.0,18.0,dist)); c=mix(c,vec3(0.150,0.115,0.070)*(0.6+0.8*m2.g),st*0.9); }
    return pack(a,c); }
  if(cls==13){ a=surf2(L_LITTER,p,g,m2.r,2.0,0.83); b=surf(L_GRASS_FAR,p,g); c=mix(a.c,b.c*0.75,0.30+0.4*far*m1.r); a.r=0.93; return pack(a,c); }
  a=surf2(L_ROAD,p,g,m2.r,2.1,0.83); return pack(a,a.c); }
// what carts, beasts and rain leave in the lanes and squares of the town
void street(inout G a, int cls, vec2 p, vec4 g, float fw, float dist, vec4 m1, vec4 m2){
  if(cls==1){                                                                          // side streets: beaten earth, with stretches of river cobbles set in it, half buried
    float z=vn(p/17.0,160u)*0.50+vn(p/5.3,161u)*0.27+vn(p/1.3,162u)*0.13; Tex co=surf2(L_COBBLE,p,g,m1.r,1.5708,1.0); float k=smoothstep(0.455,0.485,z+(co.h-a.h)*0.10)*0.94; vec3 cc=co.c*vec3(1.02,0.98,0.92)*mix(0.75,1.2,vn(p/0.21,163u)); cc=mix(cc,vec3(0.205,0.162,0.108)*(0.7+0.6*a.h),smoothstep(0.62,0.25,co.h+0.35*(z-0.47)*4.0)*0.75);
    a.c=mix(a.c*mix(0.74,1.10,vn(p/3.1,164u))*mix(vec3(0.90,0.92,0.95),vec3(1.06,1.0,0.92),m1.g),cc,k); a.n=normalize(mix(a.n,co.n*vec3(1.2,1.2,1.0),k)); a.h=mix(a.h,co.h,k); a.r=mix(a.r,0.80,k); }
  float cx=vn(p/43.0,165u)-0.5, gd=length(vnG(p/43.0,165u))/43.0, w=cx/max(gd,0.006), on=smoothstep(0.006,0.014,gd)*(1.0-smoothstep(0.06,0.25,fw)); w+=(vn(p/2.7,166u)-0.5)*0.5; float n1=vn(p/1.1,167u), rt=0.0;      // pairs of wheel lines, 1.3 m apart, that wander with the street's traffic
  for(int i=0;i<3;i++){ float o=abs(w-float(i-1)*0.83)-0.65; rt=max(rt,exp(-o*o/0.0110)*(i==1?1.0:0.55)); } rt*=on*smoothstep(0.30,0.60,n1*0.4+vn(p/9.0,168u)*0.6); float soft=cls==1?1.0:0.30; a.c*=1.0-0.34*rt*soft; a.h=mix(a.h,a.h*0.5,rt*soft); a.r=mix(a.r,cls==1?0.80:0.52,rt*0.7);
  float lo=vn(p/2.9,169u)*0.55+vn(p/0.83,170u)*0.28+vn(p/0.23,171u)*0.09+(0.5-a.h)*0.34+0.13*rt*soft, pud=smoothstep(0.735,0.800,lo)*(1.0-smoothstep(0.10,0.35,fw)), dampr=smoothstep(0.610,0.735,lo); a.c*=1.0-0.42*dampr; a.r=mix(a.r,0.50,dampr*0.7);          // last night's rain in the hollows
  a.c=mix(a.c,vec3(0.052,0.043,0.030),pud*0.70); a.n=normalize(mix(a.n,vec3(0.0,0.0,1.0),pud*0.80)); a.r=mix(a.r,0.27,pud*pud); gWet=pud; a.h=mix(a.h,0.75,pud);
  if(fw<0.03&&dist<70.0){ vec2 q=p/1.7, i=floor(q); for(int y=0;y<2;y++) for(int x=0;x<2;x++){ vec2 ce=i+vec2(x,y)-vec2(fract(q.x)<0.5?1.0:0.0,fract(q.y)<0.5?1.0:0.0); uint h=fHash(uint(int(ce.x)),uint(int(ce.y)),172u); if(fByte(h,0)>0.10*smoothstep(0.35,0.6,vn(ce/7.0,173u))+0.012) continue; vec2 d=p-(ce+vec2(fByte(h,1),fByte(h,2)))*1.7; float rr=mix(0.055,0.15,fByte(h,3)), e=length(d*vec2(1.0,mix(1.0,1.6,fByte(h,1))))-rr+(vn(p/0.055,174u)-0.5)*0.055+(vn(p/0.017,175u)-0.5)*0.014, in_=1.0-smoothstep(-0.006,0.004+fw,e);
      a.c=mix(a.c,vec3(0.058,0.043,0.022)*(0.6+0.9*vn(p/0.011,176u)),in_*0.95); a.n=normalize(mix(a.n,vec3(d/rr*0.7+(vec2(vn(p/0.02,177u),vn(p/0.02,178u))-0.5)*0.9,1.0),in_)); a.r=mix(a.r,0.72,in_); a.h=mix(a.h,0.9,in_); } } }
// light that sunlit walls and paving across a street return into its shade: about a third of the view is walls, half of them lit, albedo .42 .34 .24 (estimate). shut 0 open .. 1 deep in a street
vec3 streetLight(vec3 albedo, float shut){ return uKeyE*vec3(0.42,0.34,0.24)*albedo*(0.10*shut*smoothstep(0.02,0.25,uKeyDir.y)/3.14159); }
void main(){
  vec3 N=normalize(vN); vec2 p=vP.xz; vec4 g=vec4(dFdx(p),dFdy(p)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP);
  // masks that never repeat: sums of hash noise across the whole plain
  vec4 m1=vec4(fbm2(p/47.0,11u),fbm2(rot2(p,0.9)/31.0,12u),0.0,0.0), m2=vec4(fbm2(rot2(p,0.4)/9.0,13u),fbm2(p/6.1,14u),0.0,0.0); m1=clamp((m1-0.5)*1.7+0.5,0.0,1.0); m2=clamp((m2-0.5)*1.7+0.5,0.0,1.0);
  if(uRiver.x>0.0) gUp=vP.y-riverY(p.x);
  int c0=int(uClassDefault+0.5), c1=c0; float w=0.0; 
  if(uClassOn>0.5){ vec2 sz=vec2(textureSize(uClass,0)), t=(p-uClassBox.xy)/uClassBox.zw*sz, jit=(vec2(m2.x,m2.y)-0.5)*1.1, q=t+jit-0.5, f=fract(q), i=floor(q);        // nearest two classes around the jittered point
    if(all(greaterThanEqual(t,vec2(0.0)))&&all(lessThan(t,sz))){ ivec2 a=ivec2(i), mx=ivec2(sz)-1; vec4 cl=floor(vec4(texelFetch(uClass,clamp(a,ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(1,0),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(0,1),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+1,ivec2(0),mx),0).r)*255.0+0.5);
      vec4 ww=vec4((1.0-f.x)*(1.0-f.y),f.x*(1.0-f.y),(1.0-f.x)*f.y,f.x*f.y); float best=-1.0; for(int k=0;k<4;k++){ float s=0.0; for(int j=0;j<4;j++) if(abs(cl[j]-cl[k])<0.5) s+=ww[j]; if(s>best){ best=s; c0=int(cl[k]); } } c1=c0; float sec=0.0; for(int k=0;k<4;k++) if(int(cl[k])!=c0&&ww[k]>sec){ sec=ww[k]; c1=int(cl[k]); } w=c1!=c0?1.0-best:0.0; } }
  G a, b; for(int i=0;i<2;i++){ if(i==1&&(c1==c0||w<=0.02)) break; b=ground(i==0?c0:c1,p,g,fw,dist,m1,m2,N); if(i==0) a=b; }      // one call site: compilers paste the whole function at each
  if(c1!=c0&&w>0.02){ float k=smoothstep(0.40,0.60,w+(b.h-a.h)*0.25+(vn(p/1.3,60u)-0.5)*0.30+(vn(p/0.37,61u)-0.5)*0.16); a.c=mix(a.c,b.c,k); a.n=normalize(mix(a.n,b.n,k)); a.r=mix(a.r,b.r,k); }
  if((c0<2||(c0>5&&c0<16&&c0!=10&&c0!=12))&&(c0!=1||dot(p,p)>2.9e6)&&dist>10.0){ bool soil=c0==6||c0==8||c0==1; float bare, k=mix(0.45,1.0,smoothstep(15.0,110.0,dist)); vec3 u=aerial(soil?L_EARTH_FAR:L_GRASS_FAR,p,g,fw,bare); a.c*=mix(vec3(1.0),soil?u:mix(vec3(dot(u,vec3(0.3,0.55,0.15))),u,0.7),k*(c0==7?0.7:0.95));
    if(!soil) a.c=mix(a.c,vec3(0.205,0.168,0.104)*mix(1.0,u.r,0.5),k*0.62*smoothstep(0.10,0.75,bare+0.25*sat(N.z*2.0)+(c0==7?-0.25:0.0))); }                    // worn to the earth, first on the sunny side
  // the lie of the land: hollows keep water and stay dark and green, backs and shoulders dry out pale
  if(uHollowOn>0.5&&(c0==0||c0==1||c0>4)&&c0!=11&&c0!=12&&c0!=10){ float hw=(texture(uHollow,p/16384.0+0.5).r-0.5)*2.0+(m1.g-0.5)*0.35, wet=smoothstep(0.02,0.55,hw), dry=smoothstep(0.02,0.60,-hw), l=dot(a.c,vec3(0.30,0.55,0.15)); a.c=mix(a.c,l*vec3(0.70,0.73,0.40),wet*0.70); a.c=mix(a.c,l*vec3(1.38,1.16,0.80),dry*0.50); }
  if(c0>0&&c0<5&&dot(p,p)<2.9e6&&(gUp>2.2||uClassOn<0.5)&&(c0>1||uRiver.x<=0.0||gUp<16.0)) street(a,c0,p,g,fw,dist,m1,m2);
  if(c0>0&&c0<5&&dist<16.0&&fw<0.004){ float dr=smoothstep(0.56,0.74,vn(p/2.3,55u)*0.6+vn(p/0.6,56u)*0.4), st=max(straw(p,0.13,57u),max(straw(rot2(p,0.8)+3.0,0.09,58u),straw(rot2(p,2.1)+7.0,0.07,59u)*step(0.6,dr)))*smoothstep(0.02,0.30,dr)*(1.0-smoothstep(0.002,0.004,fw))*(1.0-smoothstep(11.0,16.0,dist)); a.c=mix(a.c,vec3(0.330,0.255,0.125)*(0.7+0.6*m2.g),st*0.85); a.h=mix(a.h,1.0,st); }
  // floods leave grass on the shore only in tufts and strips; at the water everything is the same wet gravel
  if(c0<2&&gUp<3.6&&uClassOn>0.5){ float bare=(1.0-smoothstep(1.6,3.6,gUp))*smoothstep(0.30,0.58,vn(p/6.7,62u)*0.45+vn(p/2.1,63u)*0.30+vn(p/0.6,64u)*0.25+0.08+0.4*(1.0-smoothstep(0.3,1.0,gUp))); if(bare>0.01){ Tex rb=shore(p,g,gUp,fw); a.c=mix(a.c,rb.c,bare*0.95); a.n=normalize(mix(a.n,rb.n,bare)); a.h=mix(a.h,rb.h,bare); a.r=mix(a.r,rb.r,bare); } }
  float slope=1.0-N.y; if(slope>0.12&&c0!=2&&c0!=3&&c0!=4&&c0!=11){ bool ax=abs(N.x)>abs(N.z); Tex r=surf2(L_STONE_HEWN,vec2(ax?p.y:p.x,vP.y),vec4(ax?g.y:g.x,dFdx(vP.y),ax?g.w:g.z,dFdy(vP.y)),m2.r,3.1416,0.7); float k=smoothstep(0.22,0.42,slope+(m2.r-0.5)*0.16); a.c=mix(a.c,vec3(0.26,0.225,0.165)*pat(L_STONE_HEWN,r,0.9),k); a.n=normalize(mix(a.n,r.n,k)); }
  Surface s=nibSurface(vP,N,cameraPosition); vec3 T=normalize(vec3(1.0,0.0,0.0)-N*N.x), B=cross(N,T); s.N=normalize(T*a.n.x-B*a.n.y+N*a.n.z); s.albedo=max(a.c,vec3(0.004)); s.rough=clamp(a.r,0.05,1.0); s.spec=0.03; s.sunVis=gSun; s.ao=mix(1.0,0.65+0.35*a.h,1.0-smoothstep(0.03,0.15,fw))*(1.0-0.55*gWet);
#ifdef CITY_VIS
  s.emissive=streetLight(s.albedo,1.4*(1.0-cityVis(vP,vec3(0.0,1.0,0.0))));
#else
  if(c0>1&&c0<5){ s.ao*=0.62; s.emissive=streetLight(s.albedo,1.0); }
#endif
  outColor=litSurface(s,cameraPosition);
}`;
// one map for every ground material, also those that tiles.js makes
const LAND = { map: { value: null }, on: { value: 0 } };
// direction of the paving courses: one byte a cell, angle / 180 degrees from east towards south, one value for a whole street or square; first row = smallest z, box = [minX, minZ, sizeX, sizeZ]
const COURSE = { map: { value: null }, on: { value: 0 }, box: { value: new THREE.Vector4(0, 0, 1, 1) } };
export function setStreetDirection(data, w, h, box) { COURSE.map.value?.dispose(); const t = new THREE.DataTexture(data, w, h, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.unpackAlignment = 1; t.needsUpdate = true; COURSE.map.value = t; COURSE.box.value.fromArray(box); COURSE.on.value = 1; }
export function setLand(heightAt) { LAND.map.value?.dispose(); LAND.map.value = hollows(heightAt); LAND.on.value = 1; }
export function groundUniforms() { const t = new THREE.DataTexture(new Uint8Array([1]), 1, 1, THREE.RedFormat); t.needsUpdate = true; return { uClass: { value: t }, uClassBox: { value: new THREE.Vector4(0, 0, 1, 1) }, uClassOn: { value: 0 }, uClassDefault: { value: 1 }, uHollow: LAND.map, uHollowOn: LAND.on, uCourse: COURSE.map, uCourseBox: COURSE.box, uCourseOn: COURSE.on }; }
// lie of the land: how far each place stands below (over .5) or above the ground 200 m around it
export function hollows(heightAt, n = 512, span = 16384) {
  const h = new Float32Array(n * n), b = new Float32Array(n * n), c = new Float32Array(n * n), d = new Uint8Array(n * n), R = 6, at = (v) => Math.max(0, Math.min(n - 1, v)); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const y = heightAt(((i + 0.5) / n - 0.5) * span, ((j + 0.5) / n - 0.5) * span); h[j * n + i] = Number.isFinite(y) ? y : 0; }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let s = 0; for (let k = -R; k <= R; k++) s += h[j * n + at(i + k)]; b[j * n + i] = s / (2 * R + 1); } for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let s = 0; for (let k = -R; k <= R; k++) s += b[at(j + k) * n + i]; c[j * n + i] = s / (2 * R + 1); }
  for (let i = 0; i < n * n; i++) d[i] = Math.max(0, Math.min(255, 128 + (c[i] - h[i]) / 14 * 127)); const t = new THREE.DataTexture(d, n, n, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
