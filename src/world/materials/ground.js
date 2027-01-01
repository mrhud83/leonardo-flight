// Terrain, streets, squares and fields. World-space mapping. A class map says what grows or lies where; far scans carry the picture from the air,
// near scans under the feet; borders are broken up by the height of the photographs, so no straight texel edges show.
import * as THREE from 'three';
import { vn } from './meadow.js';
import { surfGLSL } from './surf.glsl.js';
import { masonryGLSL, busyGLSL } from './masonry.glsl.js';
import { RIVER_GLSL, SHORE_GLSL } from './shore.glsl.js';
import { H_LAYERS } from './table.js';
export const CLASSES = ['grass', 'earth', 'paving_flag', 'sampietrini', 'paving_brick', 'gravel', 'field_ploughed', 'field_green', 'vineyard', 'olive_ground', 'sand', 'rock', 'river_bank', 'litter', 'stubble', 'garden'];
export const GROUND_VERT = /* glsl */`
out vec3 vP; out vec3 vN;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
export const GROUND_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; layout(location=0) out vec4 outColor;
uniform sampler2D uClass; uniform vec4 uClassBox; uniform float uClassOn; uniform float uClassDefault; uniform sampler2D uHollow; uniform float uHollowOn; uniform sampler2D uSpill; uniform vec4 uSpillBox; uniform float uSpillOn; uniform sampler2D tLitter;
${surfGLSL}
#if defined(WALL_MARCH) && WALL_MARCH>20
#define PAVE_FAR 40.0
#define PAVE_MARCH 16
#define PAVE_SHADE 8
#else
#define PAVE_FAR 14.0
#define PAVE_MARCH 7
#define PAVE_SHADE 4
#endif
const int SOFT0=${H_LAYERS.length};
${masonryGLSL}
${busyGLSL}
${RIVER_GLSL}
${SHORE_GLSL}
float gUp=9.0;
float gSun=1.0, gWet=0.0, gWall=9.0, gBusy=0.3; vec4 gTrade=vec4(0.0);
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
// Street paving: flat slabs of pietraforte, irregular quadrilaterals in rows of uneven width, laid on the diagonal, 45 to 60 degrees to the axis of the street, so that no wheel runs along a joint.
// Along the walls a border of long slabs with a shallow gutter inside it. Where two streets meet, two fields meet in a cut seam. The stone is documented for 1505, the diagonal is taken from the lanes of today (assumption).
// uCourse (setStreetDirection): r axis of the street, g distance from the nearest wall; uCourseOn: cells of the wall map to one cell of the axis map, 0 no map
uniform sampler2D uCourse; uniform vec4 uCourseBox; uniform float uCourseOn;
struct Lay { float an; float seam; float wall; vec2 wn; uint piece; };
Lay layAt(vec2 p){ Lay o; o.an=0.35; o.seam=9.0; o.wall=7.9; o.wn=vec2(0.0,1.0); o.piece=7u; if(uCourseOn<0.5) return o; vec2 sz=vec2(textureSize(uCourse,0)), t=(p-uCourseBox.xy)/uCourseBox.zw*sz; if(any(lessThan(t,vec2(4.0)))||any(greaterThan(t,sz-4.0))) return o;
  vec2 q=t-0.5, f=fract(q); ivec2 a=ivec2(floor(q)); vec4 d=vec4(texelFetch(uCourse,a,0).g,texelFetch(uCourse,a+ivec2(1,0),0).g,texelFetch(uCourse,a+ivec2(0,1),0).g,texelFetch(uCourse,a+1,0).g)*7.97; float m=uCourseBox.z/sz.x;
  o.wall=mix(mix(d.x,d.y,f.x),mix(d.z,d.w,f.x),f.y); vec2 gr=vec2(mix(d.y-d.x,d.w-d.z,f.y),mix(d.z-d.x,d.w-d.y,f.x)); o.wn=gr/max(length(gr),1e-3);
  q=t/uCourseOn-0.5; f=fract(q); a=ivec2(floor(q))*int(uCourseOn); int st=int(uCourseOn); vec4 c=vec4(texelFetch(uCourse,a,0).r,texelFetch(uCourse,a+ivec2(st,0),0).r,texelFetch(uCourse,a+ivec2(0,st),0).r,texelFetch(uCourse,a+st,0).r), w=vec4((1.0-f.x)*(1.0-f.y),f.x*(1.0-f.y),(1.0-f.x)*f.y,f.x*f.y); float best=-1.0;
  for(int k=0;k<4;k++){ float s=dot(w,1.0-step(vec4(0.002),abs(c-c[k]))); if(s>best+1e-4){ best=s; o.an=c[k]; } } o.piece=uint(o.an*255.0+0.5); o.an*=3.14159265; if(best<0.9999) o.seam=(2.0*best-1.0)*m*uCourseOn*0.5; return o; }
// how far to the middle of a narrow street, 9 in squares and wide streets: the distance to the wall climbs up to the middle and falls again behind it
float middleAt(vec2 p, Lay l){ if(uCourseOn<0.5||l.wall>4.2||l.wall<0.35) return 9.0; vec2 sz=vec2(textureSize(uCourse,0)), q=(p+l.wn*1.5-uCourseBox.xy)/uCourseBox.zw*sz-0.5, f=fract(q); ivec2 a=ivec2(floor(q)); float d=mix(mix(texelFetch(uCourse,a,0).g,texelFetch(uCourse,a+ivec2(1,0),0).g,f.x),mix(texelFetch(uCourse,a+ivec2(0,1),0).g,texelFetch(uCourse,a+1,0).g,f.x),f.y)*7.97, m=0.5*(1.5+d-l.wall); return m>1.42||m+l.wall>4.2?9.0:max(m,0.0); }
// what the things in the street do to the ground round them: x water, y straw and dung of beasts, z refuse of stalls, w chips and dust
vec4 spillAt(vec2 p){ if(uSpillOn<0.5) return vec4(0.0); vec2 t=(p-uSpillBox.xy)/uSpillBox.zw; return any(lessThan(t,vec2(0.0)))||any(greaterThan(t,vec2(1.0)))?vec4(0.0):texture(uSpill,t); }
// loose straw: how much lies at p, 0 to 1. Drifts along stretches of wall and round carts and beasts, seldom one in the open; between them nothing. The same numbers in strawAt() below
float strawAt(vec2 p, float wall, float beasts){ float w=exp(-max(wall-0.10,0.0)/0.40)*smoothstep(0.54,0.68,vn(p/6.1,273u)), o=0.75*smoothstep(0.80,0.90,vn(p/4.3,270u)), src=max(max(0.95*beasts,w),o); if(src<0.05) return 0.0; float r=vn(p/1.1,271u)*0.6+vn(p/0.33,272u)*0.4; return smoothstep(0.0,0.60,src-0.34-(0.5-r)*1.7)*smoothstep(0.05,0.30,src); }
// one throw of stalks from the sheet (bake_litter.py: 2.4 m, every stalk cut from a photograph of thatch): x cover, y tone, zw slope
vec4 stalks(vec2 p, vec4 g, float turn, vec2 off, float d){ vec2 u=rot2(p,turn)/2.4+off; vec4 k=textureGrad(tLitter,u,rot2(g.xy,turn)/2.4,rot2(g.zw,turn)/2.4); float fm=sqrt(length(g.xy)*length(g.zw)), th=(1.0-0.92*d)*mix(1.0,0.60,smoothstep(0.0012,0.0100,fm)); return vec4(smoothstep(th-0.07,th+0.07,k.r),k.g*2.1,rot2(k.ba*2.0-1.0,-turn)); }
struct Slab { float e; vec2 r; vec2 half_; uint h; vec2 dn; vec2 c; };      // distance to the joint, place on the slab, half its size, hash, way to the nearest joint, centre
float knot(uint sd, int n, float x){ float i=floor(x), f=x-i; return mix(fByte(fHash(uint(n),uint(int(i)),sd),0),fByte(fHash(uint(n),uint(int(i)+1),sd),0),f)-0.5; }
float rowAt(uint sd, int n, float x, float H){ return (float(n)+0.46*(fByte(fHash(uint(n),77u,sd),1)-0.5))*H+0.26*H*knot(sd,n,x/1.7+fByte(fHash(uint(n),78u,sd),0)); }
Slab slabAt(vec2 q, uint sd, vec2 S){ Slab o; int k=int(floor(q.y/S.y)); float y0=rowAt(sd,k,q.x,S.y), y1=rowAt(sd,k+1,q.x,S.y); if(q.y<y0){ k--; y1=y0; y0=rowAt(sd,k,q.x,S.y); } else if(q.y>y1){ k++; y0=y1; y1=rowAt(sd,k+1,q.x,S.y); }
  uint hk=fHash(uint(k),5u,sd); float L=S.x*mix(0.80,1.25,fByte(hk,0)), x=q.x/L+fByte(hk,1)*7.0, yy=q.y-0.5*(y0+y1); int m=int(floor(x)); 
  #define ENDAT(n) ((float(n)+0.50*(fByte(fHash(uint(n),uint(k),sd^0x77u),2)-0.5))*L+(fByte(fHash(uint(n),uint(k),sd^0x77u),3)-0.5)*0.95*yy)
  x*=L; float x0=ENDAT(m), x1=ENDAT(m+1); if(x<x0){ m--; x1=x0; x0=ENDAT(m); } else if(x>x1){ m++; x0=x1; x1=ENDAT(m+1); } uint h=fHash(uint(m),uint(k),sd^0x1234u);
  if(fByte(h,0)<0.17&&x1-x0>0.55){ float xs=mix(x0,x1,mix(0.36,0.64,fByte(h,1)))+(fByte(h,2)-0.5)*1.5*yy; if(x<xs) x1=xs; else { x0=xs; h=fHash(h,9u,3u); } }      // a slab cut or mended
  o.h=h; o.half_=0.5*vec2(x1-x0,y1-y0); o.r=vec2(x-0.5*(x0+x1),yy); o.c=q-o.r; vec2 d=o.half_-abs(o.r), sg=vec2(o.r.x<0.0?-1.0:1.0,o.r.y<0.0?-1.0:1.0); float cut=dot(step(0.0,sg),vec2(1.0,2.0)); uint hc=fHash(h,uint(cut),21u); float rc=0.014+(fByte(hc,0)<0.20?0.10*fByte(hc,1):0.016*fByte(hc,1));      // corners worn round, now and then one broken off
  if(d.x<rc&&d.y<rc){ vec2 v=rc-d; o.e=rc-length(v); o.dn=sg*v/max(length(v),1e-4); } else { o.e=min(d.x,d.y); o.dn=d.x<d.y?vec2(sg.x,0.0):vec2(0.0,sg.y); } return o; }
float fieldAngle(Lay l){ uint h=fHash(l.piece,3u,91u); return l.an+mix(0.80,1.04,fByte(h,0))*(fByte(h,1)<0.5?-1.0:1.0); }
const float BORDER=0.46;
// the slab at p: field on the diagonal, or the course along the wall. turn: angle of its rows
Slab pavingAt(vec2 p, Lay l, out float turn){ Slab s; float gut=l.wall-BORDER;
  if(gut<0.0){ vec2 ax=vec2(cos(l.an),sin(l.an)); bool along=abs(dot(l.wn,ax))<0.70; if(!along) ax=vec2(-ax.y,ax.x); turn=atan(ax.y,ax.x); vec2 q=vec2(dot(p,ax),l.wall); uint sd=fHash(l.piece,along?1u:2u,55u)+(dot(l.wn,vec2(-ax.y,ax.x))>0.0?3u:0u); s=slabAt(vec2(q.x,0.75),sd,vec2(1.25,1.5)); s.r.y=q.y-0.5*BORDER; s.half_.y=0.5*BORDER+0.01; vec2 d=vec2(s.half_.x-abs(s.r.x),BORDER-q.y); s.e=min(d.x,d.y); s.dn=d.x<d.y?vec2(s.r.x<0.0?-1.0:1.0,0.0):vec2(0.0,1.0); s.c=vec2(q.x-s.r.x,0.0); if(dot(l.wn,vec2(-ax.y,ax.x))<0.0) s.dn.y=-s.dn.y; return s; }
  turn=fieldAngle(l); s=slabAt(rot2(p,-turn),fHash(l.piece,4u,56u),vec2(0.86,0.56)); if(gut<s.e){ s.e=gut; s.dn=rot2(-l.wn,-turn); } if(l.seam<s.e){ s.e=l.seam; } return s; }
float jointOf(uint h){ return 0.0045+0.0055*fByte(h,1)*fByte(h,3); }       // half width: 9 to 20 mm
vec2 slabTilt(uint h){ uint k=fHash(h,3u,8u); return (vec2(fByte(k,0),fByte(k,1))-0.5)*(fByte(h,3)>0.80?0.052:0.020); }       // one slab in five has sunk at a corner, 3 to 8 mm
// height of the paving at p, 0 .. 1 of 3 cm
float flagH(vec2 p, Lay l, vec4 g){ float turn; Slab b=pavingAt(p,l,turn); uint k=fHash(b.h,3u,8u); float t=surf(L_STONE_FINE,p+vec2(fByte(b.h,0),fByte(b.h,3))*9.0,g).h, dish=dot(b.r/b.half_,b.r/b.half_); float hole=step(0.992,fByte(k,3));
  float gx=(l.wall-BORDER-0.09)/0.10; return ((0.62+0.20*(fByte(k,2)-0.5)+dot(b.r,slabTilt(b.h))*14.0+0.13*(dish-0.6)+0.20*(t-0.5))*mix(1.0,0.55,hole)-0.22*exp(-gx*gx))*mix(0.42,1.0,smoothstep(-0.002,0.026+0.026*fByte(k,1),b.e-jointOf(b.h)+(t-0.5)*0.010)); }
// single strokes, for the twigs the river leaves
float straw(vec2 p, float cell, uint sd){ ivec2 q=ivec2(floor(p/cell)); float o=0.0; for(int i=0;i<2;i++) for(int j=0;j<2;j++){ ivec2 c=q+ivec2(i,j)-ivec2(fract(p.x/cell)<0.5?1:0,fract(p.y/cell)<0.5?1:0); uint h=fHash(uint(c.x),uint(c.y),sd); vec2 m=(vec2(c)+vec2(fByte(h,0),fByte(h,1)))*cell-p; float a=fByte(h,2)*6.28, l=cell*(0.16+0.24*fByte(h,3)); vec2 d=vec2(cos(a),sin(a)); float t=clamp(dot(-m,d),-l,l); vec2 e=-m-d*t+vec2(-d.y,d.x)*t*t*2.0*(fByte(h,1)-0.5)/cell; o=max(o,1.0-smoothstep(0.0008,0.0022,length(e))); } return o; }
// Colour of open land from above, taken from photographs of real ground (15 to 25 m a print), against their mean. Laid in random patches so that no print is known again,
// and at three sizes, so that a hill keeps the broken colour of real land at every distance: a print also stands for four and fifteen times its size
vec3 aerial(int id, vec2 p, vec4 g, float fw, out float bare){ vec3 o=vec3(1.0); bare=0.0; float S=1.0/LAY[id].w; vec3 mean=LAY[id].rgb;
  for(int k=0;k<3;k++){ float sz=S*(k==0?1.0:k==1?3.9:15.7), w=k==0?0.95:k==1?0.62:0.36; w*=1.0-smoothstep(0.10,0.45,fw/sz); if(w<0.01) continue; vec2 st=(k==0?p:rot2(p,0.9*float(k)))/(sz*0.46); st=vec2(st.x-0.57735*st.y,1.1547*st.y); vec2 b=floor(st), f=st-b; float z=1.0-f.x-f.y; vec3 q=z>0.0?vec3(z,f.y,f.x):vec3(-z,1.0-f.y,1.0-f.x); q=q*q*q; q/=q.x+q.y+q.z; vec3 t=vec3(0.0); 
    for(int i=0;i<3;i++){ if(q[i]<0.02) continue; vec2 v=z>0.0?(i==0?b:i==1?b+vec2(0.0,1.0):b+vec2(1.0,0.0)):(i==0?b+1.0:i==1?b+vec2(1.0,0.0):b+vec2(0.0,1.0)); ivec2 iv=ivec2(v); uint h=fHash(uint(iv.x),uint(iv.y),uint(id*7+k)+901u); float a=fByte(h,2)*6.2832, c=cos(a), n=sin(a); mat2 R=mat2(c,n,-n,c); t+=q[i]*textureGrad(tSC,vec3(R*p/sz+vec2(fByte(h,0),fByte(h,1)),float(id-SOFT0)),R*g.xy/sz,R*g.zw/sz).rgb; }
    vec3 u=clamp(t/mean,vec3(0.25),vec3(2.4)); u.b=min(u.b,u.g*1.10); u.r=min(u.r,u.g*1.22); u=1.0+(u-1.0)*(k==0?1.0:1.5); o*=mix(vec3(1.0),max(u,vec3(0.3)),w); if(k>0) bare+=w*(u.r-u.g*0.55-0.45); } return clamp(o,vec3(0.22),vec3(2.8)); }
vec3 bits(vec2 p, float cell, uint sd, float some, float size);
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
    if(cls==14&&fw<0.25){ vec4 fd=fieldAt(p,vP.y<72.0); float x=fd.y/0.3067, k=1.0-smoothstep(0.05,0.15,fw), f=0.5+0.5*cos(6.2832*x); Tex so=surf2(L_SOIL,p,g,m2.r,1.9,0.8); float up=sat(mix(0.60,smoothstep(0.25,0.75,f+(a.h-0.5)*0.9),k)*mix(0.6,1.25,vn(p/2.1,48u))); c=mix(so.c*mix(0.95,1.3,fd.z),c*vec3(1.06,1.0,0.90),up); a.n=normalize(mix(so.n,a.n,up)); a.h=mix(so.h*0.5,a.h,up); }      // stubble: the rows of the sown corn, earth between
    if(cls==9){ Tex e=surf(L_EARTH_FAR,p,g); c=mix(c,e.c*0.9,0.35*smoothstep(0.4,0.7,m2.r)); }
    return pack(a,c); }
  if(cls==6||cls==8){ a=surf2(L_SOIL,p,g,m2.r,1.7,0.8); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c,LAY[L_SOIL].rgb*1.25*pat(L_EARTH_FAR,b,0.8),far); c*=mix(0.82,1.2,m1.r); vec4 fd=vec4(p,0.5,0.0); if(fw<3.0) fd=fieldAt(p,vP.y<72.0); float per=cls==6?0.88:2.6, x=(fd.y+(vn(vec2(fd.x/6.3,fd.y/2.0),44u)-0.5)*0.30+(vn(p/0.7,45u)-0.5)*0.20)/per, f=0.5+0.5*cos(6.2832*x), k=1.0-smoothstep(per*0.18,per*0.5,fw); 
    if(cls==6){ float clod=surf2(L_SOIL,p*0.41,g*0.41,m1.g,1.7,0.8).h; a.n=normalize(vec3(a.n.xy*1.35,a.n.z)+vec3(-sin(fd.w),cos(fd.w),0.0)*sin(6.2832*x)*0.60*k); c*=mix(1.0,0.66+0.50*f+0.25*(clod-0.5),k)*mix(0.80,1.22,fd.z); Tex d=surf(L_GRASS_NEAR,p,g); c=mix(c,d.c,0.50*smoothstep(0.52,0.86,vn(vec2(fd.x/17.0,fd.y/1.9),47u)*0.40+vn(vec2(fd.x/3.1,fd.y/0.9),50u)*0.25+m1.g*0.25+d.h*0.12)*(1.0-0.5*f*k)); }
    else { float grass=smoothstep(0.40,0.72,f*0.6+(m2.g-0.5)*0.6+0.25*vn(p/3.1,48u)); Tex d=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83), e=surf2(L_GRASS_DRY,p,g,m1.g,2.4,0.87); c=mix(c,mix(d.c,e.c,smoothstep(0.4,0.7,m1.g)*0.6)*1.02,mix(0.48,grass,k)*0.85); } a.r=0.93; return pack(a,c); }
  if(cls==1){ a=surf2(L_ROAD,p,g,m2.r,1.9,0.79); b=surf2(L_EARTH_FAR,p,g,m1.r,2.0,0.77); c=mix(a.c*vec3(0.92,0.88,0.84),LAY[L_ROAD].rgb*0.88*pat(L_EARTH_FAR,b,0.85),far*0.8); c*=mix(0.80,1.14,m1.g); a.r=0.92;
    Tex so=surf2(L_SOIL,p,g,m1.g,1.7,0.8), gd=surf2(L_GRASS_DRY,p,g,m2.g,2.4,0.87); float z=vn(p/3.7,180u)*0.5+vn(p/1.1,181u)*0.3+m2.r*0.2, ds=smoothstep(0.46,0.60,z+(so.h-0.5)*0.22); c=mix(c,so.c*vec3(1.30,1.18,1.02),ds*0.75); a.n=normalize(mix(a.n,so.n,ds*0.8)); a.h=mix(a.h,so.h,ds*0.8);       // crumbled earth, trodden earth, weeds that nobody pulled
    float wd=smoothstep(0.54,0.68,vn(p/2.3,182u)*0.6+vn(p/0.6,183u)*0.3+(gd.h-0.5)*0.25)*(dot(p,p)>2.9e6||gUp>16.0?0.85:0.25); c=mix(c,mix(gd.c*0.8,LAY[L_GRASS_NEAR].rgb*(0.6+0.9*gd.h),0.55),wd); a.n=normalize(mix(a.n,gd.n,wd)); a.h=mix(a.h,gd.h,wd); return pack(a,c); }
  if(cls==2){                                                                        // pietraforte slabs, their faces from photographs, joints packed with earth, edges worn round, polished where people walk
    Lay ly=layAt(p); vec2 p2=p; float hol=1.0; gWall=ly.wall;
#if defined(WALL_MARCH) && WALL_MARCH>8
    if(dist<PAVE_FAR&&fw<0.016){ vec3 V=normalize(cameraPosition-vP); float dep=0.030*(1.0-smoothstep(PAVE_FAR*0.6,PAVE_FAR,dist)), t=0.0, da=1.0/float(PAVE_MARCH), hh=0.0, ph=1.0; vec2 dir=-V.xz/max(V.y,0.10)*dep; for(int i=0;i<PAVE_MARCH;i++){ vec2 x=p+dir*t; hh=flagH(x,ly,g); if(hh>=1.0-t) break; ph=hh; t+=da; }
      float t0=1.0-(t-da)-ph, t1=hh-(1.0-t); t=clamp(t-da*clamp(t1/max(t0+t1,1e-4),0.0,1.0),0.0,1.0); p2=p+dir*t; float h0=flagH(p2,ly,g);
      if(uKeyDir.y>0.02){ vec2 dl=uKeyDir.xz/max(uKeyDir.y,0.12)*dep; float oc=0.0; for(int i=1;i<PAVE_SHADE;i++){ float f=float(i)/float(PAVE_SHADE-1)*(1.0-h0); oc=max(oc,(flagH(p2+dl*f,ly,g)-(h0+f)-0.02)/(0.06+0.12*f)); } gSun=1.0-sat(oc); } hol=mix(0.62,1.0,smoothstep(0.08,0.36,h0)); }
#endif
    float turn; Slab bk=pavingAt(p2,ly,turn); uint hs=fHash(bk.h,3u,8u); float jw=jointOf(bk.h), seen=1.0-smoothstep(0.10,0.45,fw), near=1.0-smoothstep(0.010,0.05,fw); vec2 so=vec2(fByte(bk.h,0),fByte(bk.h,3))*9.0; float qa=turn+floor(fByte(hs,0)*4.0)*1.5708;
    a=surf(L_STONE_FINE,p2+so,g); Tex hw=surf(L_STONE_HEWN,rot2(p2,-qa)*0.55+so.yx,vec4(rot2(g.xy,-qa),rot2(g.zw,-qa))*0.55); a.n.xy=a.n.xy*0.85+rot2(hw.n.xy,qa)*0.50;
    float tone=fByte(hs,2)-0.5, odd=fByte(fHash(bk.h,8u,4u),0)<0.07?(fByte(hs,1)<0.5?-0.20:0.17):0.0;
    c=vec3(0.221,0.210,0.192)*(1.0+(tone*0.27+odd)*mix(0.35,1.0,seen))*mix(vec3(1.035,1.0,0.95),vec3(0.985,1.0,1.03),fByte(hs,3))*min(pat(L_STONE_FINE,a,0.95)*pat(L_STONE_HEWN,hw,0.55*mix(0.5,1.0,near)),vec3(1.35));
    // where feet and tyres pass the crust is rubbed smooth and paler; at the walls it stays rough and dull
    float w1=vn(p/3.3,37u), w2=vn(p/0.9,38u), low=w1*0.55+w2*0.28+m2.r*0.17, walk=smoothstep(0.9,2.1,ly.wall+(w1-0.5)*1.2), worn=walk*smoothstep(0.30,0.62,1.0-low); c*=mix(0.92,1.15,worn); vec2 rn=bk.r/bk.half_; float dish=dot(rn,rn); 
    float e=bk.e+(a.h-0.5)*0.007*near, jt=(1.0-smoothstep(jw,jw+0.004+fw,e))*min(1.0,(2.0*jw+0.004)/max(fw,2.0*jw+0.004)), rnd=(1.0-smoothstep(jw,jw+0.042,bk.e))*(1.0-smoothstep(0.008,0.035,fw)), fill=smoothstep(0.24,0.52,vn(p/0.55,39u)*0.75+low*0.25);
    // earth and dust: in the joints, in the dished middles, thick against the walls, with chaff in it
    vec3 mud=vec3(0.196,0.185,0.170)*(0.74+0.52*a.h); float foot=exp(-max(ly.wall,0.0)/(0.16+0.55*vn(p/2.6,47u)*mix(0.6,1.2,gBusy)))*smoothstep(0.25,0.60,vn(p/0.8,42u)*0.6+low*0.4), dirt=smoothstep(0.46,0.90,low*0.70+(0.5-a.h)*0.36+0.22*rnd+m1.g*0.16)*mix(1.0,0.55,worn);
    c=mix(c,mud*1.05,dirt*mix(0.08,0.34,exp(-max(ly.wall-0.5,0.0)/0.9))); c*=(1.0+0.13*rnd*rnd*(1.0-0.6*fill))*(1.0+0.07*(min(dish,1.6)-0.7)*mix(0.5,1.0,near));      // the worn edge catches the light, the dished middle keeps the dust
    c*=mix(0.93,1.07,m2.g); c=mix(c,mix(c*0.42,mix(mud,c,0.35)*0.80,fill),jt*0.92); c=mix(c,mud*mix(vec3(1.05),vec3(1.13,1.09,1.02),smoothstep(0.45,0.7,vn(p/0.12,43u)*0.6+a.h*0.4)),foot*0.60);
    float gx=(ly.wall-BORDER-0.08)/0.17, gut=exp(-gx*gx)*step(0.05,ly.wall), wetg=gut*smoothstep(0.40,0.66,vn(p/2.1,44u)*0.65+w2*0.35); { float gw2=(ly.wall-BORDER-0.10+0.22*(vn(p/0.7,48u)-0.5))/(0.16+0.30*w1), silt=exp(-gw2*gw2)*smoothstep(0.30,0.62,vn(p/3.1,49u)*0.6+w2*0.4)*mix(0.45,1.0,gBusy); c=mix(c,mud*mix(0.52,0.86,vn(p/0.33,50u)),silt*0.50); gWet=max(gWet,0.0); } c*=1.0-0.10*wetg;
    c=mix(c,vec3(0.075,0.080,0.034)*(0.6+0.8*a.h),max(jt*seen,foot*0.4)*0.6*smoothstep(0.66,0.80,vn(p/1.7,40u))*(1.0-walk)*(1.0-smoothstep(0.25,0.50,gBusy)));       // grass where nobody walks
    float miss=step(0.992,fByte(hs,3))*step(BORDER,ly.wall)*smoothstep(jw,jw+0.03,bk.e+(a.h-0.5)*0.03); if(miss>0.0){ Tex ro=surf2(L_ROAD,p2,g,m2.r,1.9,0.79); c=mix(c,mud*(0.62+0.55*ro.h),miss*0.95); a.n=normalize(mix(a.n,ro.n,miss)); }      // a slab gone, trodden earth in its bed
    { uint hp=fHash(ly.piece,11u,93u); float e1=mix(0.16,0.42,vn(p/3.7,54u))-abs(ly.wall-mix(0.95,1.7,fByte(hp,1))+(vn(p/5.3,55u)-0.5)*0.9)+(vn(p/0.13,51u)-0.5)*0.14; if(fByte(hp,0)<0.55&&(dot(ly.wn,vec2(0.8,0.6))>0.0)==(fByte(hp,2)<0.5)&&e1>-0.02&&ly.wall<2.2){ float co=smoothstep(-0.006,0.010+fw,e1)*smoothstep(0.50,0.515,vn(p/8.0,52u)+(vn(p/0.3,53u)-0.5)*0.02); if(co>0.0){ Tex cb=surf2(L_COBBLE,p*1.15,g*1.15,m2.r,1.5708,1.0); vec3 cc=mix(vec3(lum(cb.c)),cb.c,0.30)*1.02; cc=mix(cc,mud*0.8,smoothstep(0.55,0.25,cb.h)*0.8); c=mix(c,cc,co); a.n=normalize(mix(a.n,cb.n*vec3(1.2,1.2,1.0),co)); jt*=1.0-co; rnd*=1.0-co; a.h=mix(a.h,cb.h,co); } } }      // here and there a strip of river cobbles set on end
    vec2 gw=rot2(bk.dn,turn), tl=rot2(slabTilt(bk.h)+rn*0.030*(1.0+dish),turn); float dull=max(max(jt,foot),max(dirt*0.6,miss)); a.n=normalize(vec3(a.n.xy*mix(1.0,0.52,worn)*(1.0-0.5*jt)+(gw*rnd*rnd*0.85*(1.0-0.6*fill)-tl*1.3)*mix(0.5,1.0,near)*(1.0-miss)-ly.wn*gut*gx*0.10,1.0)); a.h=mix(0.62+0.38*a.h,mix(0.30,0.60,fill),jt)*hol; c*=0.70;      // measured against the owner's photo of a sunlit square: .42 of white
    a.r=mix(mix(0.90,0.50,worn*(0.45+0.55*a.h)),0.96,dull); a.r=mix(a.r,0.52,wetg*0.6); return pack(a,c); }
  if(cls==3){ int id=L_COBBLE; a=surf2(id,p,g,m1.r,1.5708,1.0); c=a.c*(cls==3?vec3(0.62,0.66,0.72):vec3(1.46,1.43,1.32)); float dirt=smoothstep(0.42,0.75,m1.g*0.55+m2.r*0.45+(0.5-a.h)*0.3); c=mix(c,(cls==2?vec3(0.27,0.215,0.145):vec3(0.205,0.162,0.108))*(0.75+0.5*a.h),dirt*0.50); c*=mix(0.84,1.14,m2.g); if(cls==2){ float worn=smoothstep(0.50,0.70,vn(p/3.7,21u)*0.6+m2.r*0.4); c*=mix(1.0,1.10,worn); a.r-=0.12*worn; } a.r=a.r*0.35+0.55; return pack(a,c); }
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
    a=shore(p2,g,gUp,fw); c=a.c;
    if(dist<40.0&&fw<0.02&&gUp>0.05){ float mo=smoothstep(0.35,0.62,vn(p/3.3,159u)); vec3 b1=bits(p,0.36,160u,0.10+0.45*mo,0.055), b2=bits(rot2(p,0.7),0.17,161u,0.10+0.50*mo,0.026); float k=max(b1.x,b2.x)*(1.0-smoothstep(26.0,40.0,dist)), id=b1.x>b2.x?b1.y:b2.y, hi=b1.x>b2.x?b1.z:b2.z; vec3 pc=mix(mix(vec3(0.235,0.215,0.175),vec3(0.150,0.150,0.145),step(0.45,id)),vec3(0.330,0.315,0.280),step(0.84,id))*mix(0.62,1.10,smoothstep(0.0,0.55,hi)); c*=1.0-0.35*smoothstep(0.0,0.3,k)*(1.0-k); c=mix(c,pc*mix(vec3(0.50,0.49,0.46),vec3(1.0),smoothstep(0.05,0.40,gUp)),k*0.92); }      // single pebbles and stones on the sand, in drifts
    float weed=smoothstep(0.50,0.70,vn(p/4.3,162u)*0.50+vn(p/1.3,163u)*0.32+vn(p/0.37,164u)*0.18)*smoothstep(0.30,1.0,gUp), gr=max(smoothstep(1.55,2.6,gUp+(vn(p/1.7,65u)-0.5)*1.5+(vn(p/0.45,66u)-0.5)*0.6),0.62*weed); if(gr>0.01){ Tex d=surf2(L_GRASS_NEAR,p,g,m2.r,1.2,0.83), e=surf2(L_GRASS_DRY,p,g,m1.g,2.4,0.87); float dy=smoothstep(0.35,0.65,m1.g+(e.h-0.5)*0.4); vec3 gc=mix(mix(vec3(dot(d.c,vec3(0.3,0.55,0.15))),d.c,0.74),e.c,dy); float kk=smoothstep(0.35,0.65,gr+(d.h-a.h)*0.5); c=mix(c,gc,kk*0.92); a.n=normalize(mix(a.n,d.n,kk)); a.h=mix(a.h,d.h,kk); a.r=mix(a.r,0.92,kk); }
    if(gUp>0.04&&gUp<1.8&&dist<18.0&&fw<0.005){ float l=max(exp(-pow((gUp-0.17-0.07*vn(p/2.3,165u))/0.035,2.0)),max(exp(-pow((gUp-0.58)/0.12,2.0)),exp(-pow((gUp-1.42)/0.2,2.0))))*smoothstep(0.38,0.6,vn(p/vec2(3.7,2.9),115u)); float st=max(straw(p,0.21,157u),straw(rot2(p,0.8)+3.0,0.13,158u))*l*(1.0-smoothstep(12.0,18.0,dist)); c=mix(c,vec3(0.150,0.115,0.070)*(0.6+0.8*m2.g),st*0.9); }
    return pack(a,c); }
  if(cls==13){ a=surf2(L_LITTER,p,g,m2.r,2.0,0.83); b=surf(L_GRASS_FAR,p,g); c=mix(a.c,b.c*0.75,0.30+0.4*far*m1.r); a.r=0.93; return pack(a,c); }
  a=surf2(L_ROAD,p,g,m2.r,2.1,0.83); return pack(a,a.c); }
// small things dropped and trodden: x cover, y a number for its colour, z height over its middle
vec3 bits(vec2 p, float cell, uint sd, float some, float size){ ivec2 q=ivec2(floor(p/cell)); vec3 o=vec3(0.0); for(int i=0;i<2;i++) for(int j=0;j<2;j++){ ivec2 c=q+ivec2(i,j)-ivec2(fract(p.x/cell)<0.5?1:0,fract(p.y/cell)<0.5?1:0); uint h=fHash(uint(c.x),uint(c.y),sd); if(fByte(h,0)>some) continue; vec2 d=p-(vec2(c)+0.25+0.5*vec2(fByte(h,1),fByte(h,2)))*cell; float a=fByte(h,3)*6.28, s=size*(0.45+0.75*fByte(h,1)); d=vec2(cos(a)*d.x+sin(a)*d.y,(cos(a)*d.y-sin(a)*d.x)*mix(1.2,2.6,fByte(h,2)))/s; float r=length(d)+(vn(p/(size*0.5),sd+1u)-0.5)*0.9, k=1.0-smoothstep(0.80,1.0,r); if(k>o.x) o=vec3(k,fByte(fHash(h,3u,5u),0),1.0-r); } return o; }
// what carts, beasts and rain leave in the lanes and squares of the town
void street(inout G a, int cls, vec2 p, vec4 g, float fw, float dist, vec4 m1, vec4 m2){
  if(cls==1) a.c=mix(vec3(dot(a.c,vec3(0.30,0.55,0.15))),a.c,0.24)*vec3(0.67,0.665,0.655);
  if(cls==1){                                                                          // side streets: beaten earth, with stretches of river cobbles set in it, half buried
    float z=vn(p/17.0,160u)*0.50+vn(p/5.3,161u)*0.27+vn(p/1.3,162u)*0.13; Tex co=surf2(L_COBBLE,p,g,m1.r,1.5708,1.0); float k=smoothstep(0.455,0.485,z+(co.h-a.h)*0.10)*0.94; vec3 cc=co.c*vec3(1.02,0.98,0.92)*mix(0.75,1.2,vn(p/0.21,163u)); cc=mix(cc,vec3(0.178,0.164,0.148)*(0.7+0.6*a.h),smoothstep(0.62,0.25,co.h+0.35*(z-0.47)*4.0)*0.75);
    a.c=mix(a.c*mix(0.74,1.10,vn(p/3.1,164u))*mix(vec3(0.90,0.92,0.95),vec3(1.06,1.0,0.92),m1.g),cc,k); a.n=normalize(mix(a.n,co.n*vec3(1.2,1.2,1.0),k)); a.h=mix(a.h,co.h,k); a.r=mix(a.r,0.80,k); }
  Lay lw=layAt(p); gWall=lw.wall; vec4 sp=dist<260.0?spillAt(p):vec4(0.0); gTrade.z=max(gTrade.z,sp.z); float mid=dist<160.0?middleAt(p,lw):9.0;
  // before the shops: what was spilled, rinsed and thrown out, by trade; runs to the gutter
  if(gWall<3.4&&dist<90.0){ vec2 q=p/3.3, i0=floor(q); for(int y=0;y<2;y++) for(int x=0;x<2;x++){ vec2 ce=i0+vec2(x,y)-vec2(fract(q.x)<0.5?1.0:0.0,fract(q.y)<0.5?1.0:0.0); uint h=fHash(uint(int(ce.x)),uint(int(ce.y)),230u); if(fByte(h,0)>0.10+0.55*gBusy+0.5*max(gTrade.x,gTrade.y)) continue; vec2 d=p-(ce+0.25+0.5*vec2(fByte(h,1),fByte(h,2)))*3.3; float R=mix(0.45,1.25,fByte(h,3)), e=length(d)/R+(vn(p/0.45,231u)-0.5)*1.1+(vn(p/0.12,232u)-0.5)*0.35, k=(1.0-smoothstep(0.35,1.05,e))*(1.0-smoothstep(2.2,3.4,gWall)); if(k<=0.0) continue;
      uint ht=fHash(h,7u,9u); float tr=fByte(ht,0); vec3 st=p.y>440.0&&p.y<640.0&&abs(p.x+225.0)<60.0?vec3(0.45,0.30,0.25):fByte(ht,2)<0.85*gTrade.x?(fByte(ht,3)<0.38?vec3(0.62,0.22,0.17):fByte(ht,3)<0.72?vec3(0.30,0.38,0.56):vec3(0.86,0.68,0.26)):fByte(ht,2)<0.9*gTrade.y?vec3(0.20,0.19,0.18):fByte(ht,2)<0.45*gTrade.z?vec3(0.48,0.27,0.22):tr<0.34?vec3(0.50,0.45,0.38):tr<0.52?vec3(0.30,0.28,0.27):tr<0.68?vec3(0.56,0.42,0.40):tr<0.80?vec3(0.46,0.50,0.58):tr<0.90?vec3(0.62,0.40,0.34):vec3(1.25,1.20,1.08);      // dye water by the dyers, coal dust by the smiths, offal at the market; elsewhere water and slops, ash and coal, wine, woad, madder, lime or flour; on the bridge the butchers
      a.c*=mix(vec3(1.0),st,k*mix(0.35,0.80,fByte(ht,1))*(0.6+0.6*vn(p/0.07,233u))); if(tr<0.34) a.r=mix(a.r,0.55,k*0.5); } }
  if(gTrade.y>0.01) a.c*=mix(vec3(1.0),vec3(0.42,0.41,0.40),gTrade.y*(0.45+0.55*vn(p/1.7,243u)));
  if(dist<30.0&&fw<0.008){ float lie=sat(0.25*gBusy+gTrade.z*0.5+(0.5*gBusy+gTrade.x*0.5+gTrade.w*0.6)*exp(-max(gWall-0.2,0.0)/0.8))*smoothstep(0.32,0.66,vn(p/1.6,240u)*0.65+vn(p/0.5,241u)*0.35); vec3 b=bits(p,0.17,242u,lie,0.045), e=bits(p+5.0,0.083,244u,lie*0.9,0.017); float seen=(1.0-smoothstep(20.0,30.0,dist))*(1.0-smoothstep(0.004,0.008,fw));
      vec3 cb=b.y<0.55*gTrade.z?mix(vec3(0.115,0.150,0.050),vec3(0.240,0.260,0.120),b.y*2.0):b.y<0.75*gTrade.w?vec3(0.230,0.130,0.065):b.y<0.35*gTrade.x?vec3(0.400,0.370,0.300):b.y<0.45?vec3(0.155,0.120,0.072):b.y<0.72?vec3(0.100,0.095,0.050):b.y<0.90?vec3(0.270,0.235,0.170):vec3(0.160,0.085,0.060);      // cabbage leaves, leather, wool; elsewhere husks, leaves, crusts, rags, sherds
      a.c=mix(a.c,cb*(0.7+0.5*vn(p/0.012,245u)),b.x*0.92*seen); a.h=mix(a.h,1.0,b.x*seen); a.c=mix(a.c,mix(vec3(0.120,0.090,0.055),vec3(0.300,0.245,0.150),e.y),e.x*0.85*seen); a.n=normalize(mix(a.n,vec3((vec2(vn(p/0.02,246u),vn(p/0.02,247u))-0.5)*1.1,1.0),max(b.x,e.x)*0.7*seen)); a.r=mix(a.r,0.85,b.x*seen); }
  // nobody swept: a film of trodden dirt in patches from a step to a house wide, thinnest where most feet go. It lies over the stone and leaves the colour of the stone alone
  { float z1=vn(p/7.3,250u), z2=vn(rot2(p,0.6)/1.9,251u), z3=vn(p/0.47,252u), z4=vn(p/0.11,253u), gr=smoothstep(0.36,0.68,z1*0.42+z2*0.33+z3*0.17+z4*0.08+(0.5-a.h)*0.16+0.10*sp.z+0.08*sp.y)*(cls==2?mix(0.50,1.0,gBusy):0.45); a.c=mix(a.c,a.c*0.34+vec3(0.078,0.065,0.047)*(0.65+0.7*a.h),gr*0.52); a.r=mix(a.r,0.90,gr*0.6);
    // chips, sawdust and stone dust by the wood and the building sites
    float ch=sp.w*smoothstep(0.34,0.62,z2*0.5+z3*0.3+z4*0.2); a.c=mix(a.c,vec3(0.255,0.212,0.150)*(0.6+0.8*vn(p/0.021,254u)),ch*0.50);
  }
  // the middle of a lane is its drain: silt and slops, darkest in the line itself
  float drain=0.0; if(mid<1.5&&(cls==1||fByte(fHash(lw.piece,13u,95u),0)<0.62)){ float o=mid+(vn(p/1.6,260u)-0.5)*0.34+(vn(p/0.31,261u)-0.5)*0.12; drain=(exp(-o*o/0.018)*0.75+exp(-o*o/0.16)*0.40)*(1.0-smoothstep(0.15,0.60,fw)); a.c=mix(a.c,vec3(0.060,0.052,0.040)*(0.6+0.8*a.h),sat(drain)*0.72); a.r=mix(a.r,0.60,sat(drain)*0.8); a.h*=1.0-0.35*sat(drain); }
  // dust and chaff drifted against the walls
  { float dr=exp(-max(gWall,0.0)/(0.25+0.9*vn(p/3.9,234u)))*smoothstep(0.34,0.62,vn(p/1.9,235u)*0.6+vn(p/0.42,236u)*0.28+(0.5-a.h)*0.25+0.10*gBusy); a.c=mix(a.c,vec3(0.170,0.160,0.146)*(0.75+0.5*vn(p/0.05,237u)),dr*0.42); a.r=mix(a.r,0.95,dr); a.n=normalize(mix(a.n,vec3(0.0,0.0,1.0),dr*0.5)); }
  float cx=vn(p/43.0,165u)-0.5, gd=length(vnG(p/43.0,165u))/43.0, w=cx/max(gd,0.006), on=smoothstep(0.006,0.014,gd)*(1.0-smoothstep(0.06,0.25,fw)); w+=(vn(p/2.7,166u)-0.5)*0.5; float n1=vn(p/1.1,167u), rt=0.0;      // pairs of wheel lines, 1.3 m apart, that wander with the street's traffic
  for(int i=0;i<3;i++){ float o=abs(w-float(i-1)*0.83)-0.65; rt=max(rt,exp(-o*o/0.0110)*(i==1?1.0:0.55)); } rt*=on*smoothstep(0.30,0.60,n1*0.4+vn(p/9.0,168u)*0.6); float soft=cls==1?1.0:mix(0.45,1.0,gBusy); a.c*=1.0-0.34*rt*soft; if(cls==2) a.c=mix(a.c,vec3(0.082,0.069,0.051)*(0.6+0.8*a.h),rt*soft*0.50*smoothstep(0.30,0.60,vn(p/0.8,262u)*0.7+(1.0-a.h)*0.3)); a.h=mix(a.h,a.h*0.5,rt*soft); a.r=mix(a.r,cls==1?0.80:0.52,rt*0.7);
  float lo=vn(p/2.9,169u)*0.55+vn(p/0.83,170u)*0.28+vn(p/0.23,171u)*0.09+(0.5-a.h)*0.34+0.13*rt*soft+0.34*sp.x+0.14*sat(drain), pud=smoothstep(0.725,0.860,lo)*(1.0-smoothstep(0.10,0.35,fw)), dampr=smoothstep(0.610,0.735,lo); a.c*=1.0-0.42*dampr; a.r=mix(a.r,0.50,dampr*0.7);          // last night's rain in the hollows
  a.c=mix(a.c,vec3(0.052,0.043,0.030),pud*0.70); a.n=normalize(mix(a.n,vec3(0.0,0.0,1.0),pud*0.80)); a.r=mix(a.r,0.44,pud*pud); gWet=pud; a.h=mix(a.h,0.75,pud);
  if(fw<0.28&&dist<130.0){ float gone=1.0-smoothstep(0.10,0.28,fw); vec2 q=p/1.7, i=floor(q); for(int y=0;y<2;y++) for(int x=0;x<2;x++){ vec2 ce=i+vec2(x,y)-vec2(fract(q.x)<0.5?1.0:0.0,fract(q.y)<0.5?1.0:0.0); uint h=fHash(uint(int(ce.x)),uint(int(ce.y)),172u); if(fByte(h,0)>(mix(0.05,0.19,gBusy)+0.25*sp.y)*smoothstep(0.33,0.58,vn(ce/7.0,173u))+0.010) continue; vec2 d=p-(ce+vec2(fByte(h,1),fByte(h,2)))*1.7; float rr=mix(0.050,0.17,fByte(h,3)*fByte(h,3)), e=length(d*vec2(1.0,mix(1.0,1.6,fByte(h,1))))-rr+(vn(p/0.055,174u)-0.5)*0.055+(vn(p/0.017,175u)-0.5)*0.014, in_=(1.0-smoothstep(-0.006-0.3*min(fw,0.05),0.004+0.7*min(fw,0.05),e))*gone, tro=(1.0-smoothstep(0.0,0.42,e+(vn(p/0.19,263u)-0.5)*0.30))*step(0.45,fByte(fHash(h,2u,6u),1))*gone; a.c=mix(a.c,vec3(0.092,0.072,0.045)*(0.6+0.8*a.h),tro*0.42);      // trodden and dragged about
      { vec3 du=mix(vec3(0.062,0.049,0.026),vec3(0.098,0.073,0.040),fByte(fHash(h,4u,8u),2))*(0.55+0.9*vn(p/0.011,176u)); float ring=0.5+0.5*sin(length(d)/rr*14.0+vn(p/0.05,264u)*5.0); du*=mix(1.0,0.72+0.45*ring,step(0.11,rr)); a.c*=1.0-0.45*(1.0-smoothstep(0.0,0.035+fw,abs(e)))*gone; a.c=mix(a.c,du,in_*0.95); } a.n=normalize(mix(a.n,vec3(d/rr*mix(0.3,0.9,fByte(h,2))+(vec2(vn(p/0.02,177u),vn(p/0.02,178u))-0.5)*0.9,1.0),in_)); a.r=mix(a.r,0.72,in_); a.h=mix(a.h,0.9,in_); } }
  // straw: single stalks from the sheet, two throws so that no piece of it comes twice; where many feet go they are ground into grey-brown chaff
  if(dist<260.0){ float d=strawAt(p,gWall,sp.y); if(d>0.004){ float fm=sqrt(length(g.xy)*length(g.zw)), near=1.0-smoothstep(0.0050,0.0170,fm), fresh=smoothstep(0.50,0.72,vn(p/2.7,274u)+0.10*sp.y+0.12*exp(-max(gWall,0.0)/0.3)-0.05), cov=d*0.46, tone=1.0; vec2 sl=vec2(0.0);
      if(near>0.0){ vec4 A=stalks(p,g,0.7,vec2(0.0),d), B=stalks(p*1.07,g*1.07,2.9,vec2(0.37,0.11),d*0.8); vec2 sun=uKeyDir.xz/max(uKeyDir.y,0.25)*0.004; float sh=max(stalks(p+sun,g,0.7,vec2(0.0),d).x,0.6*B.x); if(A.x<B.x) A=mix(A,B,smoothstep(0.0,0.2,B.x-A.x)); a.c*=1.0-0.42*sh*near; cov=mix(cov,A.x,near); tone=mix(1.0,A.y,near); sl=A.zw*near*A.x; }
      vec3 st=mix(vec3(0.108,0.090,0.064),vec3(0.262,0.218,0.140),fresh*clamp(0.35+0.65*tone,0.0,1.3))*mix(0.30,1.0,clamp(tone,0.0,1.7)); a.c=mix(a.c,vec3(0.105,0.088,0.064)*(0.7+0.6*a.h),d*0.38*(1.0-fresh*0.5)); a.c=mix(a.c,st,cov*0.95); a.n=normalize(vec3(a.n.xy*(1.0-0.7*cov)+sl*0.9,1.0)); a.r=mix(a.r,0.78,cov); a.h=mix(a.h,1.0,cov*near); } } }
// light that sunlit walls and paving across a street return into its shade: about a third of the view is walls, half of them lit, albedo .42 .34 .24 (estimate). shut 0 open .. 1 deep in a street
// sky seen from the foot of a wall: the map is coarser than a wall is thick, so look from a step out in the street, or roofs shine through as a pale band
#ifdef CITY_VIS
float streetVis(vec2 p, out float fix){ Lay l=layAt(p); float a=cityVis(vP,vec3(0.0,1.0,0.0)), o=l.wall<3.4&&uCourseOn>0.5?min(a,cityVis(vP+vec3(l.wn.x,0.0,l.wn.y)*(3.6-l.wall),vec3(0.0,1.0,0.0))):a; fix=o/max(a,0.02); return o; }
#endif
vec3 streetLight(vec3 albedo, float shut){ return mix(vec3(dot(uKeyE,vec3(0.30,0.55,0.15))),uKeyE,0.55)*vec3(0.360,0.350,0.330)*albedo*(0.10*shut*smoothstep(0.0,0.215,uKeyDir.y)/3.14159); }
// inside the walls of 1333? the ring of src/world/florence/walls.js, fewer corners
const vec2 RING[28]=vec2[](vec2(1005.0,755.0),vec2(1105.0,480.0),vec2(1197.0,264.0),vec2(1205.0,130.0),vec2(1140.0,-110.0),vec2(1062.0,-320.0),vec2(895.0,-540.0),vec2(760.0,-745.0),vec2(610.0,-985.0),vec2(459.0,-1177.0),vec2(60.0,-1105.0),vec2(-360.0,-960.0),vec2(-690.0,-795.0),vec2(-1110.0,-610.0),vec2(-1292.0,-535.0),vec2(-1490.0,-196.0),vec2(-1232.0,104.0),vec2(-1274.0,288.0),vec2(-1350.0,565.0),vec2(-1221.0,712.0),vec2(-1161.0,1353.0),vec2(-1030.0,1390.0),vec2(-473.0,1313.0),vec2(-84.0,1131.0),vec2(182.0,1120.0),vec2(526.0,1008.0),vec2(659.0,997.0),vec2(757.0,846.0));
bool inWalls(vec2 p){ float d=dot(p,p); if(d>4.0e6) return false; if(d<5.0e5||uRiver.x<=0.0) return d<2.9e6; bool o=false; vec2 b=RING[27]; for(int i=0;i<28;i++){ vec2 a=RING[i]; if((a.y>p.y)!=(b.y>p.y)&&p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x) o=!o; b=a; } return o; }
void main(){
  vec3 N=normalize(vN); vec2 p=vP.xz; vec4 g=vec4(dFdx(p),dFdy(p)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP);
  // masks that never repeat: sums of hash noise across the whole plain
  vec4 m1=vec4(fbm2(p/47.0,11u),fbm2(rot2(p,0.9)/31.0,12u),0.0,0.0), m2=vec4(fbm2(rot2(p,0.4)/9.0,13u),fbm2(p/6.1,14u),0.0,0.0); m1=clamp((m1-0.5)*1.7+0.5,0.0,1.0); m2=clamp((m2-0.5)*1.7+0.5,0.0,1.0);
  if(uRiver.x>0.0) gUp=vP.y-riverAt(p);
  if(dot(p,p)<2.9e6) gBusy=busyAt(p), gTrade=tradeAt(p);
  int c0=int(uClassDefault+0.5), c1=c0; float w=0.0; 
  if(uClassOn>0.5){ vec2 sz=vec2(textureSize(uClass,0)), t=(p-uClassBox.xy)/uClassBox.zw*sz, jit=(vec2(m2.x,m2.y)-0.5)*1.1, q=t+jit-0.5, f=fract(q), i=floor(q);        // nearest two classes around the jittered point
    if(all(greaterThanEqual(t,vec2(0.0)))&&all(lessThan(t,sz))){ ivec2 a=ivec2(i), mx=ivec2(sz)-1; vec4 cl=floor(vec4(texelFetch(uClass,clamp(a,ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(1,0),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+ivec2(0,1),ivec2(0),mx),0).r,texelFetch(uClass,clamp(a+1,ivec2(0),mx),0).r)*255.0+0.5);
      vec4 ww=vec4((1.0-f.x)*(1.0-f.y),f.x*(1.0-f.y),(1.0-f.x)*f.y,f.x*f.y); float best=-1.0; for(int k=0;k<4;k++){ float s=0.0; for(int j=0;j<4;j++) if(abs(cl[j]-cl[k])<0.5) s+=ww[j]; if(s>best){ best=s; c0=int(cl[k]); } } c1=c0; float sec=0.0; for(int k=0;k<4;k++) if(int(cl[k])!=c0&&ww[k]>sec){ sec=ww[k]; c1=int(cl[k]); } w=c1!=c0?1.0-best:0.0; } }
  if(uRiver.x>0.0&&uClassOn>0.5&&gUp<5.0&&dot(p,p)<1.0e7){ if(c0==5||c0==10) c0=12; if(c1==5||c1==10) c1=12; if(c1==c0) w=0.0; }      // gravel and sand by the river are one shore: the current sorts it, not the map
  G a, b; for(int i=0;i<2;i++){ if(i==1&&(c1==c0||w<=0.02)) break; b=ground(i==0?c0:c1,p,g,fw,dist,m1,m2,N); if(i==0) a=b; }      // one call site: compilers paste the whole function at each
  bool town=inWalls(p), earthy=c1!=c0&&w>0.02&&min(c0,c1)==1&&max(c0,c1)==2; { G q=a; int cq=c0; for(int i=0;i<2;i++){ if(i==1){ if(!earthy) break; a=q; q=b; cq=c1; } if(cq>0&&cq<5&&town&&(gUp>2.2||uClassOn<0.5)&&(cq>1||uRiver.x<=0.0||gUp<16.0)) street(q,cq,p,g,fw,dist,m1,m2); } if(earthy) b=q; else a=q; }
  if(earthy){                                  // beaten earth runs out over the slabs, thinner and thinner, with tongues and islands; no line anywhere
    G sl=a, er=b; if(c0!=2){ sl=b; er=a; } float E=c0==2?w:1.0-w, z=(vn(p/2.1,60u)-0.5)*0.55+(vn(p/0.61,61u)-0.5)*0.42+(vn(p/0.17,68u)-0.5)*0.24, x=E+z+(0.5-sl.h)*0.30, thick=smoothstep(0.52,0.92,x), film=smoothstep(0.02,0.70,x);
    a.c=mix(mix(sl.c,er.c*(0.80+0.35*sl.h),film*0.42),er.c,thick); a.n=normalize(mix(vec3(sl.n.xy*(1.0-0.6*film),sl.n.z),er.n,thick)); a.r=mix(mix(sl.r,0.95,film),er.r,thick); a.h=mix(sl.h,er.h,thick); }
  else if(c1!=c0&&w>0.02){ float sg=c0<c1?1.0:-1.0, k=smoothstep(0.40,0.60,w+(b.h-a.h)*0.25+sg*((vn(p/1.3,60u)-0.5)*0.30+(vn(p/0.37,61u)-0.5)*0.16)); a.c=mix(a.c,b.c,k); a.n=normalize(mix(a.n,b.n,k)); a.r=mix(a.r,b.r,k); }
  if((c0<2||(c0>5&&c0<16&&c0!=10&&c0!=12))&&(c0!=1||dot(p,p)>2.9e6)&&dist>10.0){ bool soil=c0==6||c0==8||c0==1; float bare, k=mix(0.45,1.0,smoothstep(15.0,110.0,dist)); vec3 u=aerial(soil?L_EARTH_FAR:L_GRASS_FAR,p,g,fw,bare); a.c*=mix(vec3(1.0),soil?u:mix(vec3(dot(u,vec3(0.3,0.55,0.15))),u,0.7),k*(c0==7?0.7:0.95));
    if(!soil) a.c=mix(a.c,vec3(0.205,0.168,0.104)*mix(1.0,u.r,0.5),k*0.62*smoothstep(0.10,0.75,bare+0.25*sat(N.z*2.0)+(c0==7?-0.25:0.0))); }                    // worn to the earth, first on the sunny side
  // the lie of the land: hollows keep water and stay dark and green, backs and shoulders dry out pale
  if(uHollowOn>0.5&&(c0==0||(c0==1&&!town)||c0>5)&&c0!=11&&c0!=12&&c0!=10){ float hw=(texture(uHollow,p/16384.0+0.5).r-0.5)*2.0+(m1.g-0.5)*0.35, wet=smoothstep(0.02,0.55,hw), dry=smoothstep(0.02,0.60,-hw), l=dot(a.c,vec3(0.30,0.55,0.15)); a.c=mix(a.c,l*vec3(0.70,0.73,0.40),wet*0.70); a.c=mix(a.c,l*vec3(1.38,1.16,0.80),dry*0.50); }
  // floods leave grass on the shore only in tufts and strips; at the water everything is the same wet gravel
  if(c0<2&&gUp<3.6&&uClassOn>0.5){ float bare=(1.0-smoothstep(1.6,3.6,gUp))*smoothstep(0.30,0.58,vn(p/6.7,62u)*0.45+vn(p/2.1,63u)*0.30+vn(p/0.6,64u)*0.25+0.08+0.4*(1.0-smoothstep(0.3,1.0,gUp))); if(bare>0.01){ Tex rb=shore(p,g,gUp,fw); a.c=mix(a.c,rb.c,bare*0.95); a.n=normalize(mix(a.n,rb.n,bare)); a.h=mix(a.h,rb.h,bare); a.r=mix(a.r,rb.r,bare); } }
  float slope=1.0-N.y; if(slope>0.12&&c0!=2&&c0!=3&&c0!=4&&c0!=11){ bool ax=abs(N.x)>abs(N.z); Tex r=surf2(L_STONE_HEWN,vec2(ax?p.y:p.x,vP.y),vec4(ax?g.y:g.x,dFdx(vP.y),ax?g.w:g.z,dFdy(vP.y)),m2.r,3.1416,0.7); float k=smoothstep(0.22,0.42,slope+(m2.r-0.5)*0.16); a.c=mix(a.c,vec3(0.26,0.225,0.165)*pat(L_STONE_HEWN,r,0.9),k); a.n=normalize(mix(a.n,r.n,k));
    if(town&&k>0.01&&uRiver.x>0.0&&gUp<14.0){ vec2 q=vec2(ax?p.y:p.x,vP.y); float yj=q.y+(vn(q/0.55,241u)-0.5)*0.11, ro=floor(yj/0.215); uint hr=fHash(uint(int(ro)+500),242u,3u); float L=mix(0.30,0.62,fByte(hr,0)), xj=q.x/L+fByte(hr,1)*9.0+(vn(q/0.3,243u)-0.5)*0.35; uint hs=fHash(uint(int(floor(xj))+9000),hr,4u); vec2 fr_=vec2(fract(xj),fract(yj/0.215)), e2=min(fr_,1.0-fr_)*vec2(L,0.215); float jn=1.0-smoothstep(0.006,0.020+fw,min(e2.x,e2.y)+(r.h-0.5)*0.014); jn*=1.0-smoothstep(0.06,0.25,fw);
      vec3 st=vec3(0.255,0.222,0.172)*mix(0.70,1.22,fByte(hs,0))*mix(vec3(1.08,1.0,0.86),vec3(0.95,1.0,1.05),fByte(hs,1))*pat(L_STONE_HEWN,r,1.0); st=mix(st,vec3(0.215,0.195,0.155)*(0.6+0.7*r.h),jn*0.8); st*=mix(vec3(1.0),vec3(0.55,0.53,0.47),1.0-smoothstep(0.3,1.3,gUp+(m2.r-0.5)*0.7)); st=mix(st,vec3(0.046,0.055,0.022)*(0.6+0.8*r.h),(1.0-smoothstep(0.15,0.70,gUp+(vn(q/0.4,244u)-0.5)*0.5))*0.85); st=mix(st,vec3(0.064,0.074,0.028),smoothstep(0.55,0.70,vn(q/1.1,245u)*0.7+jn*0.25)*(1.0-smoothstep(1.5,4.0,gUp))*0.7); a.c=mix(a.c,st,k); a.h=mix(a.h,r.h*(1.0-0.7*jn),k); a.r=mix(a.r,0.9,k); } }      // banks too steep for earth are walled up
  Surface s=nibSurface(vP,N,cameraPosition); vec3 T=normalize(vec3(1.0,0.0,0.0)-N*N.x), B=cross(N,T); s.N=normalize(T*a.n.x-B*a.n.y+N*a.n.z); s.albedo=max(a.c,vec3(0.004)); s.rough=clamp(a.r,0.05,1.0); s.spec=0.03; s.sunVis=gSun; s.ao=mix(1.0,0.65+0.35*a.h,1.0-smoothstep(0.03,0.15,fw))*(1.0-0.55*gWet);
#ifdef CITY_VIS
  float fix=1.0, shut=1.0-(c0>0&&c0<5&&town?streetVis(p,fix):cityVis(vP,vec3(0.0,1.0,0.0))); s.open*=fix; s.fill=streetLight(s.albedo,(c0>0&&c0<5?6.5:1.7)*shut); if(c0>0&&c0<5) s.spec*=mix(1.0,0.30,sat(shut*1.3))*(1.0-0.75*gWet);      // at a flat angle a lane mirrors its walls, not the blue sky
#else
  if(c0>1&&c0<5){ s.open*=0.62; s.fill=streetLight(s.albedo,1.0); }
#endif
  outColor=litSurface(s,cameraPosition);
}`;
// one map for every ground material, also those that tiles.js makes
const LAND = { map: { value: null }, on: { value: 0 } };
// how the paving lies: axis of the street, one byte a cell, angle / 180 degrees from east towards south, one value for a whole street or square; first row = smallest z, box = [minX, minZ, sizeX, sizeZ].
// wall (may be left out): { data, w, h }, same box, distance to the nearest wall in metres x 32, 0 inside the houses; its cells must be the same size or a whole number of times finer
const COURSE = { map: { value: null }, on: { value: 0 }, box: { value: new THREE.Vector4(0, 0, 1, 1) } };
export function setStreetDirection(data, w, h, box, wall) { COURSE.map.value?.dispose(); const W = wall?.w ?? w, H = wall?.h ?? h, k = W / w, d = new Uint8Array(W * H * 2); for (let j = 0, o = 0; j < H; j++) for (let i = 0; i < W; i++, o += 2) { d[o] = data[Math.floor(j / k) * w + Math.floor(i / k)]; d[o + 1] = wall ? wall.data[j * W + i] : 255; } const t = new THREE.DataTexture(d, W, H, THREE.RGFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.unpackAlignment = 1; t.needsUpdate = true; COURSE.map.value = t; COURSE.box.value.fromArray(box); COURSE.on.value = k; }
// what stands in the street and what it does to the ground. rows [x, z, radius, kind], kind 0 water (left out: water), 1 straw and dung, 2 refuse, 3 chips and dust; or the 'inst' table of life.json: { well: [[x, z, turn, size ..] ..] .. }.
// May be called again with more places: they add up. 1.37 m a cell, noise in the shader tears the edges
const SPILL = { map: { value: null }, on: { value: 0 }, box: { value: new THREE.Vector4(-1400, -1400, 2800, 2800) }, data: null }, DOES = { well: [[2.6, 0]], barrels: [[1.5, 0]], vat: [[2.6, 0]], rack: [[1.4, 0]], washline: [[1.3, 0]], mule: [[2.2, 1]], cart: [[2.4, 1]], stall: [[2.1, 2]], stall_big: [[3.0, 2]], wood: [[2.0, 3]], scaffold: [[5.0, 3]], crane: [[6.0, 3]], beccherie: [[13, 2], [9, 0]] };
export function setSpills(list) {
  const rows = Array.isArray(list) ? list : Object.entries(list ?? {}).flatMap(([k, v]) => (DOES[k.replace(/\d$/, '')] ?? []).flatMap(([r, c]) => v.map((q) => [q[0], q[1], r * (q[3] ?? 1), c]))), n = 2048, m = 2800 / n, d = (SPILL.data ??= new Uint8Array(n * n * 4));
  for (const [x, z, r, c = 0] of rows) { if (!(r > 0)) continue; const R = r + m, a = (x + 1400) / m - 0.5, b = (z + 1400) / m - 0.5, k = R / m; for (let j = Math.max(0, Math.ceil(b - k)); j <= Math.min(n - 1, b + k); j++) for (let i = Math.max(0, Math.ceil(a - k)); i <= Math.min(n - 1, a + k); i++) { const o = (j * n + i) * 4 + c, v = 1 - Math.hypot(i - a, j - b) / k; d[o] = Math.min(255, Math.max(d[o], 255 * Math.min(1, v * 1.7))); } }
  if (!SPILL.map.value) { const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.minFilter = t.magFilter = THREE.LinearFilter; SPILL.map.value = t; } SPILL.map.value.needsUpdate = true; SPILL.on.value = 1; return rows.length;
}
// the sheet of stalks, for the ground and for litter.js
const LITTER = { map: { value: null }, wait: null };
export const litterMap = () => LITTER.map;
export function loadLitter() {
  if (!LITTER.map.value) { const t = LITTER.map.value = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; }
  return (LITTER.wait ??= fetch(new URL('../../../data/plants/litter.webp', import.meta.url)).then((r) => { if (!r.ok) throw new Error('litter.webp ' + r.status); return r.blob(); }).then((b) => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then((b) => { const t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8; t.needsUpdate = true; LITTER.map.value = t; }).catch((e) => console.warn(e)));
}
// distance to the nearest wall and straw at a place, as the shader has them; null outside the map
const clamp1 = (v) => Math.max(0, Math.min(1, v)), step_ = (a, b, x) => { const t = clamp1((x - a) / (b - a)); return t * t * (3 - 2 * t); }, bil = (d, w, h, k, c, x, z) => { const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j; if (i < 0 || j < 0 || i >= w - 1 || j >= h - 1) return null; const q = (a, b) => d[((j + b) * w + i + a) * k + c]; return (q(0, 0) * (1 - f) + q(1, 0) * f) * (1 - g) + (q(0, 1) * (1 - f) + q(1, 1) * f) * g; };
export function wallAt(x, z) { const m = COURSE.map.value; if (!m || !COURSE.on.value) return null; const b = COURSE.box.value, { data, width: w, height: h } = m.image, v = bil(data, w, h, 2, 1, (x - b.x) / b.z * w - 0.5, (z - b.y) / b.w * h - 0.5); return v === null ? null : v / 32; }
export function beastsAt(x, z) { return SPILL.data ? (bil(SPILL.data, 2048, 2048, 4, 1, (x + 1400) / 2800 * 2048 - 0.5, (z + 1400) / 2800 * 2048 - 0.5) ?? 0) / 255 : 0; }
export function strawAt(x, z, wall = wallAt(x, z), beasts = beastsAt(x, z)) { const w = Math.exp(-Math.max(wall - 0.1, 0) / 0.4) * step_(0.54, 0.68, vn(x / 6.1, z / 6.1, 273)), o = 0.75 * step_(0.80, 0.90, vn(x / 4.3, z / 4.3, 270)), src = Math.max(0.95 * beasts, w, o); if (src < 0.05) return 0; const r = vn(x / 1.1, z / 1.1, 271) * 0.6 + vn(x / 0.33, z / 0.33, 272) * 0.4; return step_(0, 0.60, src - 0.34 - (0.5 - r) * 1.7) * step_(0.05, 0.30, src); }
export function setLand(heightAt) { LAND.map.value?.dispose(); LAND.map.value = hollows(heightAt); LAND.on.value = 1; }
export function groundUniforms() { loadLitter(); const t = new THREE.DataTexture(new Uint8Array([1]), 1, 1, THREE.RedFormat); t.needsUpdate = true; return { uClass: { value: t }, uClassBox: { value: new THREE.Vector4(0, 0, 1, 1) }, uClassOn: { value: 0 }, uClassDefault: { value: 1 }, uHollow: LAND.map, uHollowOn: LAND.on, uCourse: COURSE.map, uCourseBox: COURSE.box, uCourseOn: COURSE.on, uSpill: SPILL.map, uSpillBox: SPILL.box, uSpillOn: SPILL.on, tLitter: LITTER.map }; }
// lie of the land: how far each place stands below (over .5) or above the ground 200 m around it
export function hollows(heightAt, n = 512, span = 16384) {
  const h = new Float32Array(n * n), b = new Float32Array(n * n), c = new Float32Array(n * n), d = new Uint8Array(n * n), R = 6, at = (v) => Math.max(0, Math.min(n - 1, v)); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const y = heightAt(((i + 0.5) / n - 0.5) * span, ((j + 0.5) / n - 0.5) * span); h[j * n + i] = Number.isFinite(y) ? y : 0; }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let s = 0; for (let k = -R; k <= R; k++) s += h[j * n + at(i + k)]; b[j * n + i] = s / (2 * R + 1); } for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let s = 0; for (let k = -R; k <= R; k++) s += b[at(j + k) * n + i]; c[j * n + i] = s / (2 * R + 1); }
  for (let i = 0; i < n * n; i++) d[i] = Math.max(0, Math.min(255, 128 + (c[i] - h[i]) / 14 * 127)); const t = new THREE.DataTexture(d, n, n, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
