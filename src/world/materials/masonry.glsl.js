// Masonry drawn from numbers, faced with photographs: blocks with their own tone and their own piece of the photograph, joints, worn edges.
export const masonryGLSL = /* glsl */`
struct Block { vec2 d; vec2 c; uint h; vec2 half_; };      // d: distance to the nearest joint across and up (m), c: centre, h: hash of this block
Block ashlar(vec2 p, uint seed, vec2 size, float jit){
  float k0=floor(p.y/size.y), y0=0.0, y1=0.0, k=k0;
  for(int i=-1;i<2;i++){ float q=k0+float(i); float a=(q+(fByte(fHash(seed,uint(int(q)),71u),0)-0.5)*jit)*size.y, b=(q+1.0+(fByte(fHash(seed,uint(int(q)+1),71u),0)-0.5)*jit)*size.y; if(p.y>=a&&p.y<b){ k=q; y0=a; y1=b; } }
  uint hr=fHash(seed,uint(int(k)),72u); float w=size.x*mix(0.85,1.2,fByte(hr,1)), o=fByte(hr,0)*w, x=(p.x+o)/w, j0=floor(x), x0=0.0, x1=w, j=j0;
  for(int i=-1;i<2;i++){ float q=j0+float(i); float a=(q+(fByte(fHash(hr,uint(int(q)),73u),0)-0.5)*0.62)*w-o, b=(q+1.0+(fByte(fHash(hr,uint(int(q)+1),73u),0)-0.5)*0.62)*w-o; if(p.x>=a&&p.x<b){ j=q; x0=a; x1=b; } }
  uint hb=fHash(hr,uint(int(j)),75u);
  if(jit>0.15){ float a=fByte(hb,0); if(a<0.09&&y1-y0>0.40){ float m=mix(y0,y1,mix(0.38,0.62,fByte(hb,1))); if(p.y<m) y1=m; else y0=m; hr+=p.y<m?911u:0u; } else if(a>0.87&&x1-x0>0.75){ float m=mix(x0,x1,mix(0.32,0.68,fByte(hb,1))); if(p.x<m) x1=m; else x0=m; hr+=p.x<m?577u:0u; } }     // rough work: a course now and then of two low stones, or two short ones
  Block B; B.d=vec2(min(p.x-x0,x1-p.x),min(p.y-y0,y1-p.y)); B.c=0.5*vec2(x0+x1,y0+y1); B.half_=0.5*vec2(x1-x0,y1-y0); B.h=fHash(hr,uint(int(j)),74u); return B; }
// face of a block. joint: width in m, bevel: worn rounding in m, relief: how far the face stands out. Returns colour multiplier, writes normal tilt and cavity
struct Face { vec2 n; float joint; float tone; float cav; vec2 off; };
Face faceOf(Block b, vec2 p, float joint, float bevel, float fw){
  Face f; float dx=b.d.x-joint*0.5, dy=b.d.y-joint*0.5, d=min(dx,dy); float vis=1.0-smoothstep(joint*1.5,joint*6.0,fw), a=max(fw*0.8,0.0015);
  f.joint=(1.0-smoothstep(-a,a,d))*mix(joint/(joint+fw*1.5),1.0,vis); f.tone=(fByte(b.h,0)-0.5)*2.0; f.off=vec2(fByte(b.h,1),fByte(b.h,2))*7.0+vec2(fByte(b.h,3))*3.0;
  float bx=1.0-smoothstep(0.0,bevel,dx), by=1.0-smoothstep(0.0,bevel,dy), v2=1.0-smoothstep(bevel*0.6,bevel*2.5,fw); vec2 s=sign(p-b.c); f.n=vec2(s.x*bx*bx,s.y*by*by)*0.9*v2*(1.0-f.joint); f.cav=1.0-0.55*f.joint; return f; }
`;
// Pietra forte, the brown sandstone of every palace: beds of ochre and blue-grey in one quarry, so neighbours differ. c = middle of the stone in metres.
// Smooth in c on purpose: the middle of a modelled stone is worked out from its normals and is only good to a few millimetres. mean of the colour near 1
export const quarryGLSL = /* glsl */`
struct Stone { vec3 tint; float dark; float hewn; };
Stone stoneTone(vec2 c, uint seed){ float a=sat((vn(c/0.31,seed+1u)-0.5)*1.5+0.5), b=sat((vn(c/0.29+7.3,seed+2u)-0.5)*1.6+0.5), d=vn(c/0.33+3.1,seed+3u), big=vn(c/5.3,seed+4u); Stone s;
  float x=sat(a*0.85+big*0.30-0.07); vec3 t=mix(vec3(0.86,0.94,1.08),vec3(0.97,0.98,1.00),smoothstep(0.08,0.36,x)); t=mix(t,vec3(1.05,1.00,0.90),smoothstep(0.36,0.66,x)); t=mix(t,vec3(1.10,0.96,0.85),smoothstep(0.76,0.95,x));      // blue-grey, grey-brown, ochre, rust
  t*=mix(0.76,1.22,b); s.dark=smoothstep(0.66,0.82,d); s.tint=mix(t,t*vec3(0.66,0.65,0.64),s.dark*0.7); s.tint=mix(s.tint,vec3(1.28,1.24,1.13),smoothstep(0.80,0.92,vn(c/0.27+11.0,seed+5u))*0.6); s.hewn=mix(0.5,1.35,vn(c/0.34+5.0,seed+6u)); return s; }
// height of a dressed face, 0 deep .. 1 proud, from two photographs; joints and broken corners cut in where the shader lays the stones itself
float stoneH(vec2 x, vec2 off, vec4 g, bool lay, vec2 sz, float jit, float jw, uint seed){ float h=surf(L_STONE_FINE,x+off,g).h*0.45+surf(L_STONE_HEWN,x*0.7+off.yx,g*0.7).h*0.55; if(!lay) return h; Block b=ashlar(x,seed,sz,jit); return h*smoothstep(-0.004,0.026,min(b.d.x,b.d.y)-jw*0.5+(h-0.5)*0.03); }
// soot of three hundred years of kitchens
float sootOf(vec2 wp){ return smoothstep(0.42,0.78,mask(wp,31.0).r*0.55+mask(wp*vec2(1.0,0.55)+3.0,9.0).g*0.45); }
struct Work { vec3 c; vec3 n; float r; float ao; float sun; float h; float joint; };
#if defined(WALL_MARCH) && WALL_MARCH>20
#define FILM 1
#endif
// A wall of single stones or bricks. v, L: sight and sun in the frame of the wall. lay: width, height, unevenness, joint. shape: worn edge, depth of the dressing (m).
// own: the shader lays the stones; otherwise each is modelled, c0 = its middle, rim = 1 on its bevel. film: march the photographed relief, with its own shadow
Work stoneWork(vec2 p, vec4 g, float fw, float dist, vec3 v, vec3 L, vec4 lay, vec2 shape, bool own, vec2 c0, float rim, vec3 tint, vec2 wp, uint seed, bool brick){
  Work w; w.sun=1.0; w.ao=1.0; float seen=1.0-smoothstep(0.05,0.22,fw), jw=lay.w; vec2 pw=p; if(seen>0.0) pw+=(vec2(vn(p*9.0,5u),vn(p*9.0,6u))-0.5)*(brick?0.005:0.016)+(fw<0.02?(vec2(vn(p*31.0,7u),vn(p*31.0,8u))-0.5)*(brick?0.004:0.007):vec2(0.0));
  if(own&&lay.z>0.35){ pw.y+=(vn(vec2(p.x/1.45,p.y/1.9),seed+21u)-0.5)*0.17+(vn(p/vec2(0.53,0.7),seed+22u)-0.5)*0.05; pw.x+=(vn(p/0.9,seed+23u)-0.5)*0.10; }      // rough work never kept a level
  Block bk=ashlar(pw,seed,lay.xy,lay.z); Stone st=stoneTone(own?bk.c:c0,seed); vec2 mid=own?bk.c:c0, off=own?vec2(fByte(bk.h,1),fByte(bk.h,2))*7.0:vec2(0.0), q=p;
  if(own&&!brick) st.tint=mix(vec3(0.97),st.tint,mix(0.42,0.70,seen));                                    // house walls come from one quarry: calmer than a palace
  if(brick){ uint hb=fHash(bk.h,5u,seed); float a=fByte(hb,0), b=fByte(hb,1); st.tint=mix(vec3(0.80,0.74,0.74),vec3(1.12,1.06,1.0),a); if(b>0.86) st.tint*=vec3(0.52,0.50,0.56); else if(b<0.14) st.tint*=vec3(1.12,1.30,1.32); st.hewn=0.5+fByte(hb,2); }
#ifdef FILM
  if(dist<60.0&&fw<0.02){ float dep=shape.y*st.hewn*(1.0-rim*0.6)*(1.0-smoothstep(35.0,60.0,dist)), a=0.0, da=1.0/float(WALL_MARCH), hh=0.0, ph=1.0; vec2 dir=-v.xy/v.z*dep, dw=pw-p; 
    for(int i=0;i<WALL_MARCH;i++){ hh=stoneH(p+dir*a+dw,off,g,own,lay.xy,lay.z,jw,seed); if(hh>=1.0-a) break; ph=hh; a+=da; } float t0=1.0-(a-da)-ph, t1=hh-(1.0-a); a=clamp(a-da*clamp(t1/max(t0+t1,1e-4),0.0,1.0),0.0,1.0); q=p+dir*a; float h0=stoneH(q+dw,off,g,own,lay.xy,lay.z,jw,seed);
    if(L.z>0.02){ vec2 dl=L.xy/max(L.z,0.12)*dep; float oc=0.0; for(int i=1;i<9;i++){ float f=float(i)/8.0*(1.0-h0); oc=max(oc,(stoneH(q+dl*f+dw,off,g,own,lay.xy,lay.z,jw,seed)-(h0+f)-0.015)/(0.05+0.10*f)); } w.sun=1.0-sat(oc*0.8); } w.ao*=mix(0.62,1.0,smoothstep(0.15,0.75,h0)); }
#endif
  Face fc=faceOf(bk,pw,jw,shape.x,fw); Tex tf=surf(L_STONE_FINE,q+off,g), th=surf(L_STONE_HEWN,q*0.7+off.yx,g*0.7); float hs=mix(0.5,tf.h*0.45+th.h*0.55,seen); w.h=hs; vec3 c=tint*st.tint*pat(L_STONE_FINE,tf,brick?0.55:0.80)*pat(L_STONE_HEWN,th,(brick?0.30:0.55)*seen);
  w.n=vec3(tf.n.xy*0.75+th.n.xy*0.95*st.hewn,1.0); w.r=mix(tf.r,th.r,0.4); vec4 k1=mask(wp,13.0), k2=mask(rot2(wp,0.7),4.7); vec3 lime3=vec3(0.300,0.262,0.198); float flake=0.0;
  if(seen>0.0){ if(!brick){ float bed=vn(vec2(p.x*1.1+st.tint.x*17.0,p.y*19.0+vn(p*2.7,9u)*2.6),10u)*0.6+vn(vec2(p.x*2.3,p.y*47.0+vn(p*4.1,12u)*3.0),13u)*0.4; c*=1.0+(bed-0.5)*0.34*(1.0-smoothstep(0.006,0.035,fw));                                    // the beds of the sandstone
      float rust=smoothstep(0.62,0.80,vn(p*vec2(1.7,2.6)+mid*3.0,14u)); c=mix(c,c*vec3(1.14,0.93,0.74),rust*0.5*seen); }
    flake=smoothstep(0.60,0.66,vn(p*5.3+mid*2.0,15u)*0.5+vn(p*1.9+mid,16u)*0.5+(hs-0.5)*0.22)*seen;
    if(fw<0.006){ float ta=(fByte(bk.h,2)-0.5)*1.9+0.5, tl=dot(q,vec2(cos(ta),sin(ta))), ln=sin(tl*430.0+vn(q*23.0,18u)*7.0)*smoothstep(0.35,0.7,vn(q*vec2(6.0,9.0)+mid,19u)); w.n.xy+=vec2(cos(ta),sin(ta))*ln*0.16*(1.0-smoothstep(0.002,0.006,fw))*(brick?0.0:1.0)*step(0.4,fByte(bk.h,1)); } }      // strokes of the mason's chisel, where weather has left them
  float soot=sootOf(wp); c=mix(c,vec3(0.098,0.088,0.074)*(0.7+0.6*hs),soot*(brick?0.45:0.74)*(1.0-0.7*flake)*mix(1.15,0.75,hs)); c=mix(c,tint*vec3(1.32,1.26,1.12)*(0.75+0.5*hs),flake*0.50);
  float lime=smoothstep(0.46,0.66,vn(wp/1.9,17u)*0.6+k2.g*0.4); if(brick) lime=0.35+0.65*lime; float jt=own?fc.joint:0.0, d2=min(bk.d.x,bk.d.y); vec3 mort=mix(c*0.34,lime3*(0.75+0.45*tf.h),lime);           // joints: open and dark, or lately pointed with lime
  if(own){ float smear=lime*(1.0-smoothstep(0.008,brick?0.016:0.034,d2+(tf.h-0.5)*0.03))*0.55*seen; c=mix(c,lime3*(0.8+0.4*tf.h),smear); c=mix(c,mort,jt); w.n.xy+=fc.n*0.7; w.ao*=mix(1.0,fc.cav,1.0-0.6*lime); }
  w.joint=jt; c=mix(c,c*vec3(0.66,0.64,0.62),rim*mix(0.8,0.1,hs)); w.n=normalize(w.n); c=mix(c,vec3(0.285,0.250,0.190),smoothstep(0.25,0.6,w.n.y)*0.30*seen);       // dust lies on every little ledge
  w.c=c*mix(0.88,1.12,k1.r); return w; }
`;
// how much goes on in a street, 0.1 quiet lane .. 1 market: along the way from the bridge by Por Santa Maria and Calimala to the Mercato Vecchio, from the cathedral by Orsanmichele to the Signoria,
// Borgo San Lorenzo, the bridgehead and the workshops of the Oltrarno. The ways are documented, the strength is an estimate. No two corners alike
export const busyGLSL = /* glsl */`
float segD(vec2 p, vec2 a, vec2 b){ vec2 e=b-a, q=p-a; return length(q-e*clamp(dot(q,e)/dot(e,e),0.0,1.0)); }
float busyAt(vec2 p){ float d=min(min(segD(p,vec2(-235.0,640.0),vec2(-205.0,470.0)),segD(p,vec2(-205.0,470.0),vec2(-145.0,355.0))),min(segD(p,vec2(-145.0,355.0),vec2(-161.0,189.0)),min(segD(p,vec2(-62.0,45.0),vec2(-58.0,265.0)),segD(p,vec2(-58.0,265.0),vec2(-8.0,400.0)))));
  d=min(d,min(segD(p,vec2(-112.0,-30.0),vec2(-140.0,-170.0)),min(length(p-vec2(-600.0,600.0))*0.6,length(p-vec2(470.0,470.0))*0.7))); return clamp((0.38+0.62*exp(-pow(d/95.0,1.5)))*mix(0.55,1.30,vn(p/31.0,190u)*0.65+vn(p/9.0,191u)*0.35),0.08,1.0); }
// quarters of one trade (docs/STREET_LIFE.md; the places from memory of the map of today, good to about 30 m): x dyers, y charcoal and iron, z the market, w leather
vec4 tradeAt(vec2 p){ float n=(vn(p/17.0,192u)-0.5)*40.0; return 1.0-smoothstep(vec4(45.0,25.0,55.0,30.0),vec4(95.0,55.0,95.0,60.0),vec4(min(segD(p,vec2(240.0,640.0),vec2(450.0,680.0)),segD(p,vec2(-764.0,640.0),vec2(-770.0,830.0))),min(length(p-vec2(-120.0,255.0)),segD(p,vec2(-270.0,195.0),vec2(-200.0,188.0))),length(p-vec2(-161.0,189.0)),segD(p,vec2(-57.0,120.0),vec2(-55.0,240.0)))+n); }
`;
export const weatherGLSL = /* glsl */`
// rising damp: dark and slightly green at the foot, a pale tide line of salts above it. y = height over the ground
vec3 damp(vec3 c, float y, float nz, float amount, inout float rough){ float top=0.55+1.5*nz, w=(1.0-smoothstep(top*0.45,top,y))*amount, salt=exp(-pow((y-top*1.05)/0.16,2.0))*amount; 
  c=mix(c,c*vec3(0.50,0.51,0.44),w); c=mix(c,vec3(0.50,0.48,0.42),salt*0.22*smoothstep(0.35,0.7,nz)); rough=mix(rough,0.72,w*0.6); return c; }
`;
