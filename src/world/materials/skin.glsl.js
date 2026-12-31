export const SKIN_GLSL = /* glsl */`
// Old plaster comes from whole pieces of wall, 8 x 8 m, put together from scans (tools/art/bake_walls.py): broken places, the stones behind, runs, damp foot are all photographs.
// Each house takes other pieces, turned left to right and shifted; a tall or wide wall takes several, which meet along ragged lines. The formulas here only choose and tint
uniform sampler2DArray tWC, tWD;
const int W_ORDER[8]=int[](6,1,0,5,7,2,3,4);                                           // from sound to crumbling
const vec3 LIME=vec3(0.470,0.415,0.320);
vec4 pieceAt(vec2 k, float wear, uint seed, vec2 p, int kind){ uint h=fHash(uint(int(k.x)+64)*31u+uint(int(k.y)),seed,71u); float fl=fByte(h,0)<0.5?-1.0:1.0; int i=clamp(int(wear*6.2+(fByte(h,1)-0.5)*(wear>0.4?5.0:3.0)+(k.y>0.5?-1.0:0.0)),0,7);
  return vec4(fl*p.x/8.0+fByte(h,2)*7.31+fByte(h,3)*0.37,(k.y<0.5?p.y:p.y-(k.y*4.9+1.2)+3.0)/8.0,kind>0?float(kind):float(W_ORDER[i]),fl); }
// a photograph seen closer than its own grain: four taps on a smooth curve, or the square texels show as woven lines in raking light
vec4 near4(sampler2DArray t, vec3 q, vec2 gx, vec2 gy){ float N=float(textureSize(t,0).x), px=max(length(gx),length(gy))*N; if(px>0.75) return textureGrad(t,q,gx,gy);
  vec2 u=q.xy*N-0.5, i=floor(u), f=u-i, a=f*f, b=a*f; vec2 w0=(1.0-f)*(1.0-f)*(1.0-f)/6.0, w1=(4.0-6.0*a+3.0*b)/6.0, w3=b/6.0, w2=1.0-w0-w1-w3, s0=w0+w1, s1=w2+w3, c0=(i-0.5+w1/s0)/N, c1=(i+1.5+w3/s1)/N;
  vec4 s=(textureLod(t,vec3(c0,q.z),0.0)*s0.x+textureLod(t,vec3(c1.x,c0.y,q.z),0.0)*s1.x)*s0.y+(textureLod(t,vec3(c0.x,c1.y,q.z),0.0)*s0.x+textureLod(t,vec3(c1,q.z),0.0)*s1.x)*s1.y; return mix(s,textureGrad(t,q,gx,gy),smoothstep(0.45,0.75,px)); }
struct Skin { vec3 c; vec3 n; float r; float h; };
Skin skinAt(vec2 p, vec4 g, float wear, uint seed, int kind){ vec2 t=vec2(p.x/6.7+fByte(seed,1)*3.0,(p.y-1.2)/4.9), k=vec2(floor(t.x),max(0.0,floor(t.y))), f=t-k; float rag=(vn(p/0.43,81u)-0.5)*0.12+(vn(p/0.11,82u)-0.5)*0.05; vec2 w=smoothstep(vec2(0.86),vec2(0.91),f+rag);
  Skin s; s.c=vec3(0.0); s.n=vec3(0.0); s.r=0.0; s.h=0.0; for(int i=0;i<4;i++){ vec2 e=vec2(float(i&1),float(i>>1)); float a=mix(1.0-w.x,w.x,e.x)*mix(1.0-w.y,w.y,e.y); if(a<0.004) continue; vec4 q=pieceAt(k+e,wear,seed,p,kind); vec2 m=vec2(q.w,1.0)/8.0; vec4 c=near4(tWC,q.xyz,g.xy*m,g.zw*m), d=near4(tWD,q.xyz,g.xy*m,g.zw*m);
    s.c+=c.rgb*a; s.n+=vec3((d.xy*2.0-1.0)*vec2(q.w,1.0),0.0)*a; s.r+=d.z*a; s.h+=c.a*a; } s.n.z=sqrt(max(0.05,1.0-dot(s.n.xy,s.n.xy))); return s; }
// broken edges and stones stand in real depth; deep = metres from the face to the bottom of a joint
vec2 marchSkin(vec2 p, vec4 g, float fw, float dist, vec3 v, vec3 L, float deep, float wear, uint seed, int kind, inout float sun){
  vec2 pq=p;
#ifdef FILM
    if(dist<60.0&&fw<0.02){                                                           // broken edges and the stones behind them stand in real depth, 7 cm in all
      float dep=deep*(1.0-smoothstep(38.0,60.0,dist)); vec2 t=vec2(p.x/6.7+fByte(seed,1)*3.0,(p.y-1.2)/4.9); vec4 q0=pieceAt(vec2(floor(t.x),max(0.0,floor(t.y))),wear,seed,p,kind); vec2 m=vec2(q0.w,1.0)/8.0; vec4 gm=vec4(g.xy*m,g.zw*m);
      vec2 dir=-v.xy/v.z*dep*m; float a=0.0, da=1.0/28.0, hh=1.0, ph=1.0; for(int i=0;i<28;i++){ hh=textureGrad(tWD,vec3(q0.xy+dir*a,q0.z),gm.xy,gm.zw).a; if(hh>=1.0-a) break; ph=hh; a+=da; } if(hh>1.0-a){ float o1=hh-1.0+a, o0=1.0-a+da-ph; a=max(a-da*o1/max(o1+o0,1e-4),0.0); } pq=p+dir*a/m; q0.xy+=dir*a;
      if(L.z>0.02){ vec2 dl=L.xy/max(L.z,0.12)*dep*m; float h0=textureGrad(tWD,q0.xyz,gm.xy,gm.zw).a, oc=0.0; for(int i=1;i<13;i++){ float e=float(i)/12.0*(1.0-h0); oc=max(oc,(textureGrad(tWD,vec3(q0.xy+dl*e,q0.z),gm.xy,gm.zw).a-(h0+e)-0.012)/0.07); } sun=1.0-sat(oc); } }
#endif
  return pq; }
vec3 stainAt(vec2 p, float down, vec4 g){ vec4 e=g/8.0; return textureGrad(tWC,vec3(p.x/8.0,1.0-clamp(down/8.0,0.002,0.99),8.0),vec2(e.x,-e.y),vec2(e.z,-e.w)).rgb; }
`;
