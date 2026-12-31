// Flat rectangular tiles of the great dome and the tribunes: fired clay, 0.37 m wide, 0.43 m seen, columns running straight up, every course lapping the one below.
// tile_flat: one tile as real geometry, no joints; tone from the vertex colour (0.5 = 1), one tile inside one uv cell of 0.74 x 0.86 m (u 0..0.37, low edge at v 0.02). tile_flat_field: the same clay with tiles drawn in,
// u = 0 on the middle line of the face, v = metres up the slope from the foot.
import { surfGLSL } from './surf.glsl.js';
import { roofColourGLSL } from './roof.js';
export const FLAT_NAMES = ['tile_flat', 'tile_flat_field'];
export const FLAT_VERT = /* glsl */`
out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC;
void main(){ vec4 w=vec4(position,1.0);
#ifdef USE_INSTANCING
  w=instanceMatrix*w; mat3 im=mat3(instanceMatrix);
#else
  mat3 im=mat3(1.0);
#endif
  w=modelMatrix*w; vP=w.xyz; vN=normalize(mat3(modelMatrix)*im*normal); vT=uv; vC=vec4(1.0);
#ifdef USE_COLOR_ALPHA
  if(dot(color.rgb,vec3(1.0))>0.0){ vC=vec4(color.rgb*2.0,color.a); }
#elif defined(USE_COLOR)
  if(dot(color.rgb,vec3(1.0))>0.0){ vC=vec4(color.rgb*2.0,1.0); }
#endif
  gl_Position=projectionMatrix*viewMatrix*w; }`;
export const FLAT_FRAG = /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; layout(location=0) out vec4 outColor;
${surfGLSL}
${roofColourGLSL}
const float FP=0.37, FE=0.43;
float gapLine(float x, float w, float P, float b){ float a0=x-w*0.5+b*0.5, a1=x+w*0.5+b*0.5, f0=floor(a0/P), f1=floor(a1/P); return sat((f1*b+min(a1-f1*P,b)-f0*b-min(a0-f0*P,b))/w); }      // share of the pixel in a line b wide round every multiple of P
void main(){ vec3 N=normalize(vN); mat3 M=frameOf(N,vP,vT); vec4 g=vec4(dFdx(vT),dFdy(vT)); vec2 foot=max(vec2(length(g.xz),length(g.yw)),vec2(1e-4)); float fine=1.0-smoothstep(0.004,0.020,max(foot.x,foot.y));
  Surface s=nibSurface(vP,N,cameraPosition); vec4 mm=mask(vP.xz+vP.yy*vec2(0.31,0.47),2.9), mb=mask(vP.xz*0.9+vP.yy*vec2(0.53,0.37),13.0); vec3 c, tone=vec3(1.0), nr=vec3(0.0,0.0,1.0); vec2 n2; float r, ao=1.0; uint h; vec2 q;
#ifdef FLAT_FIELD
  float col=floor(vT.x/FP), wob=0.010*(vn(vec2(col*0.61,vT.y*0.35),71u)-0.5)+0.012*(vn(vT*vec2(0.45,0.2),72u)-0.5); vec2 p=vec2(vT.x+wob*0.6,vT.y+0.020*(vn(vec2(col*0.8,floor(vT.y/FE)*0.9),73u)-0.5)); 
  vec2 id=floor(p/vec2(FP,FE)); h=fHash(uint(int(id.x)+4000),uint(int(id.y)+4000),uint(int(dot(floor(N.xz*3.0+4.0),vec2(1.0,9.0)))+900)); q=vec2((p.x/FP-id.x)*2.0-1.0,p.y/FE-id.y);
  float a=fByte(h,0), one=1.0-smoothstep(0.55,1.25,max(foot.x/FP,foot.y/FE)); tone=(a<0.52?vec3(1.10,1.03,0.98):a<0.70?vec3(1.12,1.18,1.14):a<0.86?vec3(0.92,0.84,0.84):a<0.955?vec3(0.62,0.62,0.66):vec3(0.40,0.45,0.52))*mix(0.86,1.14,fByte(h,1)); tone=mix(vec3(0.98,0.97,0.96),tone,one);
#else
  vec2 cc=floor(vT/vec2(0.74,0.86)), at=vT-cc*vec2(0.74,0.86); h=fHash(uint(int(cc.x)+4000),uint(int(cc.y)+4000),811u); q=vec2(at.x/FP*2.0-1.0,(at.y-0.02)/FE); float one=1.0;      // one tile, one cell of 0.74 x 0.86 m, 0.37 wide, low edge at 0.02
  c=vec3(0.0); tone=vec3(mix(0.93,1.07,fByte(h,1))); float low=1.0-smoothstep(0.0,0.16,q.y);
#endif
  // the clay itself: photograph of an old tile, the clean and the middling ones, levelled so that the tone decides
  float cell=16.0+floor(fByte(h,2)*21.99); tilePhoto(cell,q*vec2(0.86,0.90)+vec2(0.0,0.05),vec4(g.x/(FP*0.5),g.y/FE,g.z/(FP*0.5),g.w/FE),fByte(h,3)<0.5?-1.0:1.0,c,n2,r); 
  float l=lum(c); c=mix(vec3(0.335,0.158,0.084),c,0.55)*mix(1.0,0.19/max(l,0.05),0.55); c=mix(vec3(0.335,0.163,0.090),c,max(one,0.0)); c*=tone;
  Tex pit=surf(L_STONE_FINE,vT*2.3+float(h&31u),g*2.3), li=surf(L_LICHEN,rot2(vT,fByte(h,3)*6.28)*1.9+float(h&63u)*0.3,g*1.9); c*=mix(1.0,0.70+0.60*pit.h,0.7); nr.xy+=(n2*0.7+pit.n.xy*0.6)*fine;
  // two hundred years on a curved roof: soot in wide clouds, pale lichen in crusts, thicker to the north
  float north=sat(-N.z*0.9+0.3); c*=1.0-0.30*smoothstep(0.45,0.82,mb.r*0.65+mm.g*0.35+north*0.08); float cr=smoothstep(0.56,0.82,mm.r*0.5+mb.g*0.4+north*0.16+(li.h-0.5)*0.35); c=mix(c,li.c*vec3(1.00,0.84,0.86),cr*0.42);
#ifdef FLAT_FIELD
  { vec3 L=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N)), V=normalize(cameraPosition-vP); float Lz=max(L.z,0.06), vz=max(dot(V,N),0.08), vy=dot(V,M[1]); 
    // open joint between columns, and the butt of each course: 3 cm thick, dark underneath, its shadow on the course below
    float jw=mix(0.008,0.020,fByte(h,1)), joint=gapLine(p.x,foot.x,FP,mix(0.013,jw,one)), butt=min(0.030*max(-vy,0.0)/vz,FE*0.3), run=L.y>0.0?min(0.030*L.y/Lz,FE*0.4):0.0, below=gapLine(p.y+0.5*(butt+run),foot.y,FE,butt+run+0.004);
    float pale=smoothstep(0.50,0.66,mask(vP.xz+vP.yy,4.1).b); c=mix(c,mix(vec3(0.070,0.045,0.032),vec3(0.36,0.30,0.225),pale*0.7),joint*0.85); ao*=1.0-0.45*joint*(1.0-pale)-0.40*below; s.sunVis*=1.0-0.85*below*step(0.0,L.y)-0.5*joint*(1.0-pale); if(L.y<=0.0) c*=1.0-0.25*below;
    c*=1.0-0.22*(1.0-smoothstep(0.0,0.16,q.y))*one; nr.x+=(fByte(h,2)-0.5)*0.09*one; nr.y+=((fByte(h,3)-0.5)*0.08-0.05)*one; }
#endif
#ifndef FLAT_FIELD
  c*=1.0-0.22*low;
#endif
  s.N=normalize(M*normalize(nr)); s.Ng=N; s.albedo=max(c*vC.rgb,vec3(0.004)); s.rough=clamp(r*0.3+0.62,0.6,1.0); s.spec=0.035; s.ao=ao*vC.a; outColor=litSurface(s,cameraPosition); }`;
