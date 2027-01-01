// Two surfaces of the landmarks that are the same at every distance: the flat tiles of the dome and the tribunes, and old leaded glass seen from outside. one.js (middle, far) and the full
// models draw them with the same lines, so that nothing changes when a level does.
import { surfGLSL } from '../materials/surf.glsl.js';
import { FAR_ROOF_GLSL } from '../materials/roof.js';

// Flat tiles, 0.37 x 0.43 m, columns straight up the face as on the photographs, but laid by hand: columns drift, courses hang. No tile is dark alone; soot, damp and mended places lie in
// clouds and run down in streaks, and each tile only differs a little from its neighbours. uv: u from the middle line of the face, v metres up the slope.
export const CLAY_GLSL = /* glsl */`
float ownLine(float x, float w, float P, float b){ float a0=x-w*0.5+b*0.5, a1=x+w*0.5+b*0.5, f0=floor(a0/P), f1=floor(a1/P); return sat((f1*b+min(a1-f1*P,b)-f0*b-min(a0-f0*P,b))/w); }
void clayDome(inout Surface s, vec3 P, vec3 N, mat3 M, vec2 uv, vec4 g, vec4 tint){
  vec2 foot=max(vec2(length(g.xz),length(g.yw)),vec2(1e-4)); uint f0=uint(int(dot(floor(N.xz*3.0+4.0),vec2(1.0,9.0)))+900); float side=float(f0)*3.7;
  vec2 p=uv+vec2(0.075*(nibVN(vec2(uv.x*0.45+side,uv.y*0.16))-0.5)+0.030*(nibVN(vec2(floor(uv.x/0.37)*0.73+side,uv.y*0.55))-0.5), 0.110*(nibVN(vec2(uv.x*0.23,uv.y*0.12+side))-0.5)); p.y+=0.050*(nibVN(vec2(floor(p.x/0.37)*0.81,floor(p.y/0.43)*0.9+side))-0.5);
  vec2 id=floor(p/vec2(0.37,0.43)), f=p/vec2(0.37,0.43)-id, at=(id+0.5)*vec2(0.37,0.43); uint h=fHash(uint(int(id.x)+4000),uint(int(id.y)+4000),f0); float one=1.0-smoothstep(0.55,1.30,max(foot.x/0.37,foot.y/0.43)), fine=1.0-smoothstep(0.004,0.020,max(foot.x,foot.y));
  // kilns: one brown red, leaning to orange or to dull brown by patches as the roof was mended, a little lottery from tile to tile
  float kiln=nibVN(at*vec2(0.34,0.26)+side)*0.55+nibVN(at*vec2(1.1,0.8)+side*2.0)*0.20+mix(0.5,(fByte(h,0)+fByte(h,1))*0.5,one)*0.25;
  vec3 c=mix(mix(vec3(0.330,0.160,0.086),vec3(0.410,0.190,0.098),smoothstep(0.28,0.50,kiln)),vec3(0.465,0.232,0.128),smoothstep(0.52,0.74,kiln)); c*=mix(1.0,0.84+0.16*(fByte(h,2)+fByte(h,1)),one);
  // soot and damp: clouds taken at the middle of a tile, so that their edge follows the tiles, and thin runs that do not care for tiles
  float cloud=nibVN(at*vec2(0.55,0.17)+side+11.0)*0.6+nibVN(at*vec2(1.7,0.6)+side)*0.4, run=nibVN(vec2(uv.x*2.3+side,uv.y*0.10))*0.55+nibVN(vec2(uv.x*6.1,uv.y*0.33+side))*0.45, north=sat(-N.z*0.9+0.3);
  float dark=smoothstep(0.50,0.80,cloud+0.10*(fByte(h,3)-0.5)*one+0.05*north); c*=1.0-0.50*dark; c*=1.0-0.42*smoothstep(0.54,0.80,run)*(0.45+0.55*cloud);
  vec3 Lk=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N)), V=s.V; float Lz=max(Lk.z,0.06), vz=max(dot(V,N),0.08), vy=dot(V,M[1]), ao=1.0; vec3 n=vec3(0.0,0.0,1.0);
#ifdef CLAY_NEAR
  { vec3 k; vec2 n2; float r; vec2 q=vec2(f.x*2.0-1.0,f.y); tilePhoto(14.0+floor(fByte(h,2)*20.99),q*vec2(0.86,0.90)+vec2(0.0,0.05),vec4(g.x/0.185,g.y/0.43,g.z/0.185,g.w/0.43),fByte(h,3)<0.5?-1.0:1.0,k,n2,r); c*=mix(vec3(1.0),clamp(k/vec3(0.34,0.17,0.095),0.45,1.6),0.50*one);
    Tex pit=surf(L_STONE_FINE,uv*2.3+float(h&31u),g*2.3); c*=mix(1.0,0.72+0.56*pit.h,0.7); n.xy+=(n2*0.7+pit.n.xy*0.6)*fine; }
#endif
  vec4 mm=mask(P.xz+P.yy*vec2(0.31,0.47),2.9), mb=mask(P.xz*0.9+P.yy*vec2(0.53,0.37),13.0); Tex li=surf(L_LICHEN,uv*1.9,g*1.9); float cr=smoothstep(0.58,0.84,mm.r*0.45+mb.g*0.42+north*0.18+(li.h-0.5)*0.35); c=mix(c,li.c*vec3(0.95,0.84,0.74),cr*0.40);
  float jw=mix(0.006,0.018,fByte(h,1)), joint=ownLine(p.x,foot.x,0.37,mix(0.011,jw,one)), butt=min(0.028*max(-vy,0.0)/vz,0.13), fall=Lk.y>0.0?min(0.028*Lk.y/Lz,0.17):0.0, below=ownLine(p.y+0.5*(butt+fall),foot.y,0.43,butt+fall+0.004), pale=smoothstep(0.50,0.66,mask(P.xz+P.yy,4.1).b);
  c=mix(c,mix(vec3(0.085,0.055,0.038),vec3(0.30,0.24,0.175),pale*0.7),joint*0.80); ao*=1.0-0.40*joint*(1.0-pale)-0.35*below; s.sunVis*=1.0-0.80*below*step(0.0,Lk.y)-0.45*joint*(1.0-pale); if(Lk.y<=0.0) c*=1.0-0.22*below;
  c*=1.0-0.20*(1.0-smoothstep(0.0,0.16,f.y))*one; n.x+=(fByte(h,2)-0.5)*0.10*one; n.y+=((fByte(h,3)-0.5)*0.09-0.05)*one;
  s.N=normalize(M*normalize(n)); s.Ng=N; s.albedo=max(c*tint.rgb,vec3(0.004)); s.rough=0.84; s.spec=0.035; s.ao=ao*tint.a; }
`;
// Leaded panes of about a hand, each tilted a little and so with its own piece of sky; lead, iron bars every two feet, a wire net in front; a hundred years of dust, rain and lime. uv in metres
export const LEAD_GLSL = /* glsl */`
void leadGlass(inout Surface s, vec3 P, vec3 N, mat3 M, vec2 uv, vec4 g, vec4 tint){
  float px=max(max(length(g.xz),length(g.yw)),1e-4), fine=1.0-smoothstep(0.012,0.055,px); vec2 q=uv/0.115, ci=floor(q), best=vec2(0.0), e; float d1=9.0, d2=9.0; 
  if(fine>0.0) for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 k=ci+vec2(float(i),float(j)), o=vec2(nibHash(k),nibHash(k+31.7)), r=k+0.12+0.76*o-q; float d=dot(r,r); if(d<d1){ d2=d1; d1=d; best=k; } else if(d<d2) d2=d; }
  float edge=(sqrt(d2)-sqrt(d1))*0.115*0.6, lead=(1.0-smoothstep(0.0035,0.0035+max(px,0.0015),edge))*fine, a=nibHash(best+7.3), b=nibHash(best+19.1), t=nibHash(best+43.9);
  vec3 pane=t<0.40?vec3(1.0,1.02,1.08):t<0.60?vec3(1.15,1.05,0.85):t<0.75?vec3(0.75,0.92,1.25):t<0.88?vec3(1.15,0.80,0.76):vec3(0.80,1.05,0.82);
  vec2 bar=abs(fract(uv/vec2(0.47,0.62)+vec2(0.5,0.31))-0.5)*vec2(0.47,0.62); float iron=max(1.0-smoothstep(0.006,0.006+px,bar.x),1.0-smoothstep(0.011,0.011+px,bar.y)); vec2 w=abs(fract(mat2(0.7071,0.7071,-0.7071,0.7071)*uv/0.024)-0.5)*0.024; float net=mix(0.10,1.0-smoothstep(0.0008,0.0008+px,min(w.x,w.y)),1.0-smoothstep(0.003,0.009,px));
  float run=nibVN(vec2(uv.x*9.0+P.y*0.1,uv.y*0.8))*0.55+nibVN(uv*vec2(29.0,3.1)+5.0)*0.45, big=nibVN(uv*1.3+P.zx*0.31), dirt=clamp(0.22+0.62*smoothstep(0.35,0.85,run*0.6+big*0.4)+0.25*smoothstep(0.10,0.0,bar.y-0.011),0.0,1.0);
  vec3 body=vec3(0.016,0.0185,0.021)*mix(vec3(1.0),pane*(0.6+0.8*b),fine), film=vec3(0.052,0.053,0.052)*(0.7+0.6*big), c=mix(body,film,dirt*0.58);
  c=mix(c,vec3(0.050,0.052,0.055),lead*0.85); c=mix(c,vec3(0.030,0.027,0.025),iron*0.92); c=mix(c,vec3(0.046,0.042,0.038),net*0.5);
  float flatness=(1.0-lead)*(1.0-iron); s.N=normalize(N+(M[0]*(a-0.5)+M[1]*(b-0.5))*0.13*fine*flatness); s.Ng=N; s.albedo=c*min(tint.rgb,vec3(1.6)); s.rough=mix(0.62,clamp(0.16+0.30*dirt+0.12*t+0.10*(1.0-fine),0.1,0.7),flatness); s.spec=mix(0.02,mix(0.046,0.03,dirt),flatness)*(1.0-0.35*net); s.ao=tint.a; }
`;
// Gilt bronze that was cleaned and cared for: gold on all that stands up, brown dirt only in the depths (the vertex colour says how deep). And red porphyry: dark wine red, full of small pale grains, still polished
export const COSTLY_GLSL = /* glsl */`
void gilt(inout Surface s, vec3 P, vec3 N, mat3 M, vec2 uv, vec4 g, vec4 tint){
  float l=dot(tint.rgb,vec3(0.3333)), a=nibVN(uv*3.1+P.xz), b=nibVN(uv*17.0+P.zx*3.0), up=smoothstep(0.42,0.80,l+0.16*(a-0.5)+0.10*(b-0.5)); vec3 gold=vec3(0.88,0.62,0.27)*mix(0.90,1.06,a), dirt=vec3(0.115,0.072,0.036);
  s.albedo=mix(dirt,gold*mix(0.86,1.0,smoothstep(0.7,1.0,l)),up); s.metal=up*0.86; s.rough=mix(0.72,0.30+0.16*a+0.08*b,up); s.spec=0.04; s.N=N; s.Ng=N; s.ao=mix(tint.a,1.0,0.25*up); }
void porphyry(inout Surface s, vec3 P, vec3 N, mat3 M, vec2 uv, vec4 g, vec4 tint){
  float px=max(max(length(g.xz),length(g.yw)),1e-5), fine=1.0-smoothstep(0.002,0.006,px), big=nibVN(uv*2.1)*0.6+nibVN(uv*7.3)*0.4; vec2 q=uv/0.0085, i=floor(q); float gr=0.0;
  for(int b=-1;b<=1;b++) for(int a=-1;a<=1;a++){ vec2 k=i+vec2(float(a),float(b)); float h=nibHash(k+3.1); if(h>0.62) continue; vec2 d=k+vec2(nibHash(k+11.0),nibHash(k+23.0))-q; float t=h*10.1; d=vec2(d.x*cos(t)+d.y*sin(t),(d.y*cos(t)-d.x*sin(t))*1.8); gr=max(gr,1.0-smoothstep(0.16+0.45*h,0.26+0.45*h,length(d))); }
  gr=mix(0.17,gr,fine); vec3 c=mix(vec3(0.058,0.027,0.030),vec3(0.088,0.042,0.042),big); c=mix(c,vec3(0.30,0.20,0.18),gr*0.50); float dull=smoothstep(0.45,0.8,nibVN(vec2(uv.x*4.0,uv.y*0.6))*0.6+big*0.4);
  c=mix(c,vec3(dot(c,vec3(0.3333)))*1.25+0.012,dull*0.45); s.albedo=max(c*tint.rgb,vec3(0.003)); s.rough=mix(0.28,0.62,dull); s.spec=0.045; s.N=N; s.Ng=N; s.ao=tint.a; }
`;
const VERT = /* glsl */`
out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC;
void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vT=uv; vC=vec4(1.0);
#if defined(USE_COLOR_ALPHA)
  vC=vec4(color.rgb*2.0,color.a);
#elif defined(USE_COLOR)
  vC=vec4(color.rgb*2.0,1.0);
#endif
  gl_Position=projectionMatrix*viewMatrix*w; }`;
const frag = (body) => /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; layout(location=0) out vec4 outColor;
${surfGLSL}
${FAR_ROOF_GLSL}
${body}
void main(){ vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N; mat3 M=frameOf(N,vP,vT); vec4 g=vec4(dFdx(vT),dFdy(vT)); Surface s=nibSurface(vP,N,cameraPosition); `;
const made = new WeakMap(), OWN = { tile_flat_field: [CLAY_GLSL, 'clayDome', { CLAY_NEAR: 1 }], glass_dark: [LEAD_GLSL, 'leadGlass'], gold: [COSTLY_GLSL, 'gilt'], stone_porphyry: [COSTLY_GLSL, 'porphyry'] };
// the full models: which of the named surfaces are drawn here; null = not one of these
export function ownSurface(mats, name) {
  const w = OWN[name]; if (!mats.make || !w) return null; let m = made.get(mats); if (!m) made.set(mats, m = {});
  return m[name] ??= mats.make({ name: 'florence-' + name, vertexShader: VERT, fragmentShader: `${frag(w[0])}${w[1]}(s,vP,N,M,vT,g,vC); outColor=litSurface(s,cameraPosition); }`, vertexColors: true, defines: w[2] ?? {} });
}
