// The shore of the Arno, one function for the dry bank and for the bed seen through shallow water, so that no edge shows where they meet; and what the river does to walls.
// Needs surfGLSL. u = height over the water in metres (negative: under it). uRiver: water level up stream, in the town, down stream; x = 0 switches everything off
export const RIVER_GLSL = /* glsl */`
uniform vec3 uRiver;
// fitted to the river mesh of tools/geo (within 6 cm); the two weirs run slantwise, so the step between the pools follows their lines
float riverAt(vec2 p){ return p.x>700.0&&(p.x-985.0)*115.0+(p.y-790.0)*180.0>0.0?uRiver.x+(p.x-883.3)*0.001048:p.x<-700.0&&(p.x+958.0)*226.0-(p.y-92.0)*84.0<0.0?uRiver.z+(p.x+903.7)*0.0010863:uRiver.y+(p.x+929.0)*0.0001085; }`;
// the same for JavaScript: height of the Arno at x, z
export const riverLevel = (x, z) => (x > 700 && (x - 985) * 115 + (z - 790) * 180 > 0 ? 45 + (x - 883.3) * 0.001048 : x < -700 && (x + 958) * 226 - (z - 92) * 84 < 0 ? 38 + (x + 903.7) * 0.0010863 : 41.8 + (x + 929) * 0.0001085);
export const SHORE_GLSL = /* glsl */`
// the current sorts its load: long tongues of cobbles, of fine gravel, of silt. 0 silt .. 1 cobbles
float shoreSort(vec2 p, float u){ vec2 q=vec2(-0.97*p.x-0.24*p.y,0.24*p.x-0.97*p.y); return vn(q/vec2(41.0,6.1),101u)*0.52+vn(rot2(p,0.6)/5.3,102u)*0.26+vn(p/1.37,103u)*0.14+vn(p/0.31,104u)*0.08-clamp(u-0.6,0.0,2.0)*0.03; }
// dried silt breaks into plates: x distance to the crack (m), y hash of the plate
vec2 plates(vec2 p, float s){ vec2 q=p/s, i=floor(q), f=q-i; float a=9.0, b=9.0, id=0.0; for(int y=-1;y<2;y++) for(int x=-1;x<2;x++){ ivec2 c=ivec2(i)+ivec2(x,y); uint h=fHash(uint(c.x),uint(c.y),105u); vec2 d=vec2(x,y)+0.12+0.76*vec2(fByte(h,0),fByte(h,1))-f; float l=length(d); if(l<a){ b=a; a=l; id=fByte(h,2); } else b=min(b,l); } return vec2((b-a)*s*0.5,id); }
float cobbleK(float s){ return s>0.565?0.62:1.55; }
Tex shore(vec2 p, vec4 g, float u, float fw){
  float s=shoreSort(p,u), k=cobbleK(s), ju=u+(vn(p/2.3,106u)-0.5)*0.34+(vn(p/0.47,107u)-0.5)*0.12; Tex a=surf2(L_RIVER_BANK,p*k,g*k,0.5,2.1,0.8); a.n.xy*=k<1.0?1.35:1.0;
  vec3 tone=mix(vec3(1.10,1.0,0.86),vec3(0.92,0.98,1.04),vn(p/3.1,108u))*mix(0.82,1.16,vn(rot2(p,1.1)/11.0,109u)); a.c*=tone;
  Tex m=surf2(L_SOIL,p*0.8,g*0.8,0.5,1.7,0.8); float silt=smoothstep(0.02,-0.05,s-0.455+(a.h-0.62)*0.16); vec3 sc=vec3(0.215,0.176,0.124)*mix(0.80,1.18,vn(p/1.9,110u))*(0.80+0.40*m.h); vec2 sn=m.n.xy*0.28;
  float dry=smoothstep(0.42,0.75,ju)*(1.0-smoothstep(1.7,2.2,ju)); if(silt>0.02&&dry>0.02&&fw<0.06){ vec2 pl=plates(p+(vec2(vn(p/0.21,111u),vn(p/0.21,112u))-0.5)*0.10,mix(0.12,0.30,vn(p/2.7,113u))); float cr=(1.0-smoothstep(0.002,0.008+fw,pl.x))*dry*smoothstep(0.42,0.58,vn(p/1.7,114u)); sc*=mix(1.0,0.34,cr*(1.0-smoothstep(0.015,0.06,fw)))*mix(1.0,0.90+0.2*pl.y,dry); sn*=1.0-0.5*cr; }
  a.c=mix(a.c,sc,silt); a.n=normalize(mix(a.n,vec3(sn,1.0),silt)); a.h=mix(a.h,0.45+0.2*m.h,silt); a.r=mix(a.r,0.88,silt);
  // flood drift: twigs, straw and scum left in lines at two old levels
  float l1=exp(-pow((ju-0.58)/0.075,2.0)), l2=exp(-pow((ju-1.42)/0.13,2.0)), dr=max(l1,l2)*smoothstep(0.38,0.62,vn(p/vec2(3.7,2.9),115u)); a.c=mix(a.c,vec3(0.082,0.062,0.040)*(0.6+0.8*m.h),dr*0.75*smoothstep(0.25,0.65,m.h+0.2));
  float wet=1.0-smoothstep(0.03,0.42,ju+(a.h-0.5)*0.14), film=1.0-smoothstep(-0.02,0.10,ju); a.c*=mix(vec3(1.0),vec3(0.46,0.44,0.40),wet); a.r=mix(mix(a.r,0.50,wet),0.16,film*step(0.0,u)*(0.4+0.6*silt)); 
  float slime=wet*smoothstep(0.55,0.75,vn(p/0.9,116u))*0.5; a.c=mix(a.c,vec3(0.034,0.038,0.018),slime);
  // the strip the last waves reached is dark and shines; water stays in the hollows; lace of scum left at the edge
  float strip=1.0-smoothstep(0.01,0.12,u+(vn(p/0.53,117u)-0.5)*0.09+(vn(p/2.9,118u)-0.5)*0.09); a.c*=1.0-0.22*strip; a.r=mix(a.r,0.20,strip*step(-0.06,u)); a.n.xy*=1.0-0.45*strip*silt;
  if(u>0.0&&u<0.34&&fw<0.25){ float lo=vn(p/1.9,119u)*0.58+vn(p/0.63,120u)*0.32+vn(p/0.19,122u)*0.10, po=1.0-smoothstep(0.0,0.030,lo-0.385+u*0.42+(a.h-0.5)*0.06), rim=1.0-smoothstep(0.0,0.10,lo-0.385+u*0.42); a.c*=1.0-0.35*rim*(1.0-po); a.c=mix(a.c,mix(a.c*0.62,vec3(0.050,0.043,0.028),0.35),po); a.n=normalize(mix(a.n,vec3(0.0,0.0,1.0),po)); a.r=mix(a.r,0.05,po); a.h=mix(a.h,0.5,po);
    if(fw<0.03){ float f1=vn(p/0.043,123u), f2=vn(rot2(p,0.7)/0.019,124u), f3=vn(p/0.13,125u), hole=smoothstep(0.50,0.62,f1*0.40+f2*0.30+f3*0.30), edge=max(1.0-smoothstep(0.0,0.016,abs(lo-0.385+u*0.42-0.034)),1.0-smoothstep(0.0,0.010,abs(u-0.035-0.05*vn(p/1.7,126u)))), sl=edge*hole*smoothstep(0.48,0.66,vn(p/0.9,127u))*(1.0-smoothstep(0.008,0.03,fw)); a.c=mix(a.c,vec3(0.235,0.205,0.150),sl*0.42); } }      // dried scum: a thin broken beige rim round the pools and at the edge
  return a; }
`;
// a wall that stands in or near the river
export const TIDE_GLSL = /* glsl */`
void tide(inout vec3 c, inout float r, inout float ao, inout vec2 bn, vec3 P, vec3 N, vec2 wp, float h, float fw){
  if(uRiver.x<=0.0||abs(N.y)>0.6) return; float u=P.y-riverAt(P.xz); if(u>6.0) return; float x=wp.x, e=(vn(vec2(x/1.9,1.0),121u)-0.5)*0.34+(vn(wp/0.41,122u)-0.5)*0.16+(vn(wp/0.11,123u)-0.5)*0.07, far=1.0-smoothstep(0.05,0.2,fw);
  // silt of three floods, each with its line
  float a1=1.0-smoothstep(-0.03,0.05,u-1.25+e*0.35), a2=1.0-smoothstep(-0.05,0.10,u-2.35+e*0.5), a3=1.0-smoothstep(-0.10,0.25,u-3.6+e*0.8); vec3 silt=vec3(0.225,0.185,0.130)*(0.7+0.6*h); c=mix(c,silt,(0.16*a3+0.18*a2+0.24*a1)*mix(0.55,1.25,vn(wp/vec2(2.7,0.9),124u)));
  c*=1.0-0.35*exp(-pow((u-1.27+e*0.35)/0.035,2.0))*far-0.22*exp(-pow((u-2.38+e*0.5)/0.05,2.0))*far;
  // weep holes and leaking joints: lime runs under them, black where it stays wet
  float cx=floor(x/1.15); uint q=fHash(uint(int(cx)),131u,uint(int(floor(P.x/300.0)))+7u); if(fByte(q,0)<0.52){ float hy=mix(1.3,4.4,fByte(q,1)), px=x-(cx+0.5+(fByte(q,2)-0.5)*0.6)*1.15+(vn(vec2(cx,u*1.7),125u)-0.5)*0.16, d=hy-u, wd=mix(0.035,0.11,fByte(q,3))*(1.0+0.7*max(d,0.0)); float run=exp(-px*px/(wd*wd))*smoothstep(0.0,0.06,d)*exp(-max(d,0.0)/mix(0.5,2.2,fByte(q,3)))*smoothstep(0.30,0.62,vn(vec2(x*19.0,u*1.1),126u)*0.7+0.3*h+0.1);
    c=mix(c,fByte(q,2)<0.62?vec3(0.430,0.405,0.340):vec3(0.060,0.058,0.046),run*0.72); if(fByte(q,1)>0.55){ float ho=1.0-smoothstep(0.045,0.055+fw,length(vec2(px,(d)*0.8))); c*=1.0-0.85*ho; ao*=1.0-0.6*ho; } }
  // algae and wet stone at the water
  float al=1.0-smoothstep(0.10,0.62,u+e), wet=1.0-smoothstep(0.18,0.95,u+e*1.6); c*=mix(vec3(1.0),vec3(0.47,0.45,0.41),wet); c=mix(c,mix(vec3(0.030,0.040,0.016),vec3(0.062,0.070,0.026),vn(wp/0.23,127u))*(0.55+0.9*h),al*smoothstep(0.28,0.56,vn(wp/vec2(0.7,0.35),128u)+0.22*al+(0.5-h)*0.3)); r=mix(r,0.34,wet*0.8); bn*=1.0-0.5*al;
  // moss in the joints where the damp reaches
  float mo=smoothstep(0.50,0.68,vn(wp/vec2(1.3,0.8),129u)*0.55+vn(wp/0.27,130u)*0.25+(0.45-h)*0.55)*(1.0-smoothstep(1.4,3.2,u))*smoothstep(0.2,0.6,u); c=mix(c,vec3(0.064,0.074,0.028)*(0.6+0.8*h),mo*0.8); }
`;
