// Named materials for landmarks, props and streets (CONTRACT.md list). uv in metres. Every one is a photograph set to a measured albedo.
import { RIVER_GLSL, TIDE_GLSL } from './shore.glsl.js';
import { surfGLSL } from './surf.glsl.js';
import { masonryGLSL, weatherGLSL, quarryGLSL } from './masonry.glsl.js';
import { SKIN_GLSL } from './skin.glsl.js';

// layer, albedo, contrast of the photograph, joints: [block w, block h, joint, bevel, jitter] or null, tone: per-block spread,
// weather: 0..1 rain and soot, second: other layer mixed in patches (name, amount), rough: [offset, gain], relief depth in m, nrm: normal strength
const S = {
  roof_coppo: null, roof_embrice: null,
  roof_lead:            { l: 'metal', c: [.185, .195, .205], k: .8, w: .6, r: [.42, .3], j: [.75, 2.4, .02, .04, 0], tone: .06 },
  wall_plaster_ochre:   { mixed: 100, l: 'plaster_a', c: [.43, .32, .18], k: .85, w: .7, two: ['plaster_b', .5], r: [.66, .3] },
  wall_plaster_cream:   { mixed: 100, l: 'plaster_a', c: [.445, .388, .285], k: .85, w: .7, two: ['plaster_b', .5], r: [.66, .3] },
  wall_plaster_rose:    { mixed: 100, l: 'plaster_a', c: [.42, .295, .215], k: .85, w: .7, two: ['plaster_b', .5], r: [.66, .3] },
  wall_plaster_white:   { mixed: 100, l: 'plaster_a', c: [.50, .47, .40], k: .85, w: .7, two: ['plaster_b', .4], r: [.66, .3] },
  wall_plaster_grey:    { mixed: 100, l: 'plaster_a', c: [.36, .33, .275], k: .85, w: .8, two: ['plaster_c', .6], r: [.66, .3] },
  stone_pietraforte:    { l: 'stone_fine', c: [.250, .208, .155], k: .85, w: .75, two: ['stone_hewn', .5], j: [1.08, .49, .009, .022, .30], tone: .17, r: [.6, .32], quarry: 1 },
  stone_serena:         { l: 'stone_fine', c: [.215, .208, .190], k: .8, w: .6, two: ['stone_hewn', .25], tone: .1, r: [.55, .32] },
  stone_travertine:     { l: 'marble_cream', c: [.47, .42, .335], k: 1, w: .7, j: [1.4, .6, .006, .012, .05], tone: .08, r: [.45, .4] },
  stone_travertine_ruin:{ l: 'marble_cream', c: [.36, .31, .24], k: 1.1, w: 1, two: ['stone_hewn', .6], j: [1.5, .75, .02, .06, .15], tone: .15, r: [.6, .32] },
  stone_tufa:           { l: 'stone_hewn', c: [.24, .19, .13], k: 1, w: .8, j: [.7, .32, .015, .03, .1], tone: .15, r: [.66, .3] },
  stone_rubble:         { mixed: 1, l: 'rubble', c: [.285, .235, .17], k: 1, w: .6, r: [.68, .3] },
  brick_roman:          { mixed: 12, l: 'brick', c: [.29, .17, .11], k: 1, w: .7, r: [.68, .3], relief: .018, two: ['brick_worn', .5] },
  brick_medieval:       { mixed: 12, l: 'brick', c: [.265, .15, .098], k: 1, w: .7, r: [.68, .3], relief: .018, two: ['brick_worn', .45] },
  marble_white:         { l: 'marble_white', c: [.510, .492, .440], k: .8, w: .9, j: [1.35, 1.12, .004, .006, .14], tone: .10, r: [.36, .35], two: ['marble_cream', .55], stain: [.40, .35, .27], slab: 1 },
  marble_green:         { l: 'marble_green', c: [.066, .084, .068], k: 1, w: .6, j: [.46, .36, .005, .007, .14], tone: .20, r: [.36, .35], slab: 2 },
  marble_pink:          { l: 'marble_pink', c: [.30, .185, .150], k: 1, w: .7, j: [.62, .42, .005, .007, .14], tone: .16, r: [.38, .35], slab: 3 },
  marble_aged:          { l: 'marble_white', c: [.42, .385, .32], k: .9, w: 1, j: [1.2, .6, .006, .010, .14], tone: .12, r: [.5, .35], two: ['plaster_streak', .55], stain: [.24, .20, .15], slab: 1 },
  concrete_roman:       { l: 'rubble', c: [.25, .205, .15], k: .9, w: .9, r: [.7, .28], relief: .05 },
  wood_dark:            { l: 'wood_brown', c: [.112, .084, .060], k: 1, w: .2, r: [.5, .4] },
  wood_grey:            { l: 'wood_grey', c: [.16, .135, .105], k: 1, w: .3, r: [.55, .4] },
  wood_shutter_brown:   { l: 'wood_brown', c: [.125, .082, .052], k: 1, w: .3, r: [.5, .4], inst: 1 },
  wood_shutter_green:   { l: 'wood_grey', c: [.10, .115, .085], k: 1, w: .3, r: [.5, .4], inst: 1 },
  iron:                 { l: 'metal', c: [.055, .048, .042], k: .8, w: 0, r: [.5, .35] },
  bronze_verdigris:     { l: 'metal', c: [.13, .19, .155], k: 1, w: .6, r: [.45, .35], two: ['lichen', .2] },
  gold:                 { l: 'metal', c: [.83, .60, .27], k: .35, w: 0, r: [.22, .2], metal: 1 },
  glass_window:         { l: 'metal', c: [.035, .042, .038], k: .3, w: 0, r: [.08, .1], spec: .05, rui: 1 },
  glass_dark:           { l: 'metal', c: [.018, .020, .018], k: .3, w: 0, r: [.10, .1], spec: .045 },
  paving_flag:          { l: 'paving_flag', c: [.160, .152, .139], k: 1, w: 0, r: [.55, .35], relief: .02, two: ['paving_flag', .5], ground: 1 },
  paving_sampietrini:   { l: 'cobble', c: [.13, .125, .118], k: 1, w: 0, r: [.5, .35], relief: .03, two: ['cobble', .5], ground: 1 },
  paving_brick:         { l: 'paving_brick', c: [.225, .140, .095], k: 1, w: 0, r: [.6, .35], relief: .012, two: ['paving_brick', .5], ground: 1 },
  gravel:               { l: 'road', c: [.30, .25, .18], k: 1, w: 0, r: [.75, .25], two: ['river_bank', .3], ground: 1 },
  earth:                { l: 'road', c: [.265, .205, .138], k: 1, w: 0, r: [.75, .25], two: ['soil', .35], ground: 1 },
  grass:                { l: 'grass_near', c: [.092, .101, .046], k: 1, w: 0, r: [.8, .2], two: ['grass_dry', .3], ground: 1 },
  limestone_cliff:      { l: 'stone_hewn', c: [.40, .37, .31], k: 1, w: .8, r: [.7, .28], two: ['lichen', .3] },
  limestone_wet:        { l: 'stone_hewn', c: [.16, .15, .125], k: 1, w: .3, r: [.25, .3] },
  sand:                 { l: 'road', c: [.36, .31, .22], k: .7, w: 0, r: [.8, .2], ground: 1 },
  majolica:             { l: 'marble_white', c: [.40, .39, .35], k: .4, w: .2, r: [.30, .42], spec: .055 },
  rope:                 { l: 'plaster_streak', c: [.25, .195, .12], k: .6, w: 0, r: [.8, .2] },
  cloth_awning:         { l: 'plaster_a', c: [.50, .44, .33], k: .4, w: .4, r: [.85, .15], trans: [.22, .19, .13] },
  // parts of the kit
  trim_pietraforte:     { l: 'stone_fine', c: [.288, .248, .196], k: .7, w: .5, two: ['stone_hewn', .3], r: [.6, .32], nrm: .7 },
  trim_serena:          { l: 'stone_fine', c: [.225, .206, .174], k: .8, w: .45, two: ['stone_hewn', .2], r: [.55, .32], nrm: .7 },
  terracotta:           { l: 'plaster_c', c: [.25, .145, .092], k: .9, w: .3, r: [.66, .3] },
  cured:                { l: 'stone_fine', c: [.17, .075, .045], k: 1, w: 0, r: [.42, .3] },
  room:                 { l: 'plaster_a', c: [.30, .255, .19], k: .5, w: 0, r: [.9, .1] },                     // a dark room behind a window, drawn on one plane; uv = metres from the middle of the window and above the floor, u + 20 k for room k
  interior:             { l: 'plaster_a', c: [.030, .026, .022], k: .6, w: 0, r: [.85, .15] },
  cloth_oiled:          { l: 'plaster_a', c: [.330, .232, .110], k: .9, w: .2, r: [.42, .2], trans: [.10, .075, .035], lamp: [4.2, 3.9, 3.4] },
  cloth_canvas:         { l: 'plaster_a', c: [.50, .435, .315], k: .22, w: .35, r: [.85, .15], trans: [.20, .165, .105], sway: 1 },
  cloth_banner:         { l: 'plaster_a', c: [.60, .57, .49], k: .35, w: .15, r: [.85, .15], trans: [.5, .5, .5], transMul: 1, sway: 1, lily: 1 },
  cloth_dyed:           { l: 'plaster_a', c: [.50, .46, .38], k: .3, w: 0, r: [.85, .15], trans: [.55, .55, .55], transMul: 1, sway: 1 },
};
export const NAMED = S;
const F = (x) => { const t = String(+x); return /[.e]/.test(t) ? t : t + '.0'; }, V3 = (a) => `vec3(${a.map(F).join(',')})`, L = (n) => 'L_' + n.toUpperCase();
// the red lily of Florence, drawn from arcs: middle leaf, two side leaves curling out, stamens with knobs, band and root. p about -0.5..0.5, y up
const LILY_GLSL = /* glsl */`
float lens(vec2 p, vec2 a, vec2 b, float w){ vec2 d=b-a; float l=length(d); d/=l; vec2 q=vec2(dot(p-a,vec2(-d.y,d.x)),dot(p-a,d)-l*0.5); float h=l*0.5, R=(h*h+w*w)/(2.0*w); return length(vec2(abs(q.x)+R-w,q.y))-R; }
float ring(vec2 p, vec2 c, float R, float a0, float a1, float w0, float w1){ vec2 q=p-c; float a=atan(q.y,q.x); a+=a<0.0?6.28318:0.0; float t=clamp((a-a0)/(a1-a0),0.0,1.0), b=mix(a0,a1,t); vec2 e=c+R*vec2(cos(b),sin(b)); return length(p-e)-mix(w0,w1,sin(t*3.14159)); }
float lily(vec2 p, float aa){ p.x=abs(p.x); float d=lens(p,vec2(0.0,-0.10),vec2(0.0,0.47),0.095);                    // middle
  d=min(d,ring(p,vec2(0.232,0.050),0.185,0.50,3.85,0.016,0.060)); d=min(d,length(p-vec2(0.385,0.128))-0.038);          // side leaf, its curl
  d=min(d,length(p-vec2(0.150,0.330))-0.026); d=min(d,abs(dot(p-vec2(0.085,0.10),normalize(vec2(-0.21,0.065))))-0.009+step(0.33,p.y)+step(p.y,0.02));          // stamens
  vec2 b=abs(p-vec2(0.0,-0.115))-vec2(0.175,0.026); d=min(d,max(b.x,b.y)); d=min(d,lens(p,vec2(0.0,-0.46),vec2(0.0,-0.08),0.060)); d=min(d,ring(p,vec2(0.175,-0.215),0.115,2.45,4.95,0.012,0.036)); return 1.0-smoothstep(-aa,aa,d); }`;
// a hanging cloth: slow swing with the air plus ripples running down it, all from the passed time
export const SWAY_GLSL = `vec3 clothSway(vec3 P, vec4 s){ float t=uBreeze.w, v=length(uBreeze.xy)+uBreeze.z; vec3 n=vec3(s.z,0.0,s.w); float push=dot(n.xz,uBreeze.xy);
  float a=clamp(push*0.22,-0.5,0.9)+(sin(t*1.7+s.x+P.x*0.3+P.z*0.3)*0.5+sin(t*2.9+s.x*2.1)*0.28)*clamp(0.18+v*0.22,0.0,1.6)+0.30*sin(t*5.3+s.x*5.0-P.y*6.0)*clamp(v*0.2,0.0,1.0); return n*(s.y*max(a,-0.8)); }`;
export const STONE_VERT = /* glsl */`
// three declares position, normal, uv, color, instanceMatrix and instanceColor for a ShaderMaterial
out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC; flat out float vI;
#ifdef SWAY
in vec4 aSway; uniform vec4 uBreeze;                       // x, z wind in m/s, gust, time in s
${SWAY_GLSL}
#endif
void main(){ vec4 p=vec4(position,1.0); vec3 nn=normal; vI=0.0; vC=vec4(1.0);
#if defined(USE_COLOR_ALPHA)
  if(dot(color.rgb,vec3(1.0))>0.0) vC=vec4(color.rgb*2.0,color.a);
#elif defined(USE_COLOR)
  if(dot(color,vec3(1.0))>0.0) vC=vec4(color*2.0,1.0);
#endif
#ifdef USE_INSTANCING
  p=instanceMatrix*p; nn=mat3(instanceMatrix)*(nn/vec3(dot(instanceMatrix[0].xyz,instanceMatrix[0].xyz),dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz),dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz))); vI=float(gl_InstanceID);
#endif
#ifdef USE_INSTANCING_COLOR
  vC.rgb*=instanceColor;
#endif
  vec4 w=modelMatrix*p; vN=normalize(mat3(modelMatrix)*nn);
#ifdef SWAY
  { vec3 o=clothSway(w.xyz,aSway); w.xyz+=o; vN=normalize(vN+o*0.8); }
#endif
  vP=w.xyz; vT=uv; gl_Position=projectionMatrix*viewMatrix*w; }`;
// ordinary surfaces: one photograph, sometimes a second in patches, joints drawn from numbers
function plain(d, name) { const id = L(d.l), two = d.two, j = d.j; return `vec3 tint=${V3(d.c)}; float tone=0.0, joint=0.0; vec2 bn=vec2(0.0); vec2 q=p; float cav=1.0;
  ${j ? `Block bk=ashlar(p,uint(${name.length * 37 + 11}),vec2(${F(j[0])},${F(j[1])}),${F(j[4])}); Face fc=faceOf(bk,p,${F(j[2])},${F(j[3])},fw); q=p+fc.off; tone=fc.tone; joint=fc.joint; bn=fc.n; cav=fc.cav;` : ''}
  Tex t=${two && two[0] === d.l ? `surf2(${id},q,g,m1.r,${d.ground ? '1.5708' : '3.1416'},1.0)` : j ? `surf(${id},q,g)` : `surf2(${id},q,g,m1.r,${/wood|brick|rubble|hewn/.test(d.l) ? '3.1416' : '2.2'},0.83)`};
  vec3 c=tint*pat(${id},t,${F(d.k)})*(1.0+tone*${F(d.tone || 0)}); float r=t.r;
  ${two && two[0] !== d.l ? `Tex t2=surf(${L(two[0])},q*0.83+3.0,g*0.83); { float w=smoothstep(0.42,0.66,m2.r*0.6+m1.g*0.4+(t2.h-0.5)*0.12)*${F(two[1])}; c=mix(c,tint*0.92*pat(${L(two[0])},t2,0.9),w); t.n=normalize(mix(t.n,t2.n,w)); t.h=mix(t.h,t2.h,w); r=mix(r,t2.r,w); }` : ''}
  c*=mix(0.86,1.13,m1.r)*mix(0.94,1.06,m2.g);
  ${/^wood/.test(d.l) ? `{ float b1=vn(vP.xz*2.3+vP.y*0.7,161u), b2=vn(vec2(p.x*9.0,p.y*0.8)+vP.xz*0.3,162u), up_=sat(N.y); t.n.xy*=1.35; c*=mix(0.70,1.30,b2)*mix(0.82,1.15,b1); c=mix(c,vec3(dot(c,vec3(0.3,0.55,0.15)))*vec3(1.22,1.14,1.02),0.45*smoothstep(0.35,0.75,b1*0.6+b2*0.4));      // boards: each strip its own tone, silvered by sun where the oil has gone
    float gr=smoothstep(0.62,0.30,t.h); c*=1.0-0.45*gr; c=mix(c,vec3(0.235,0.200,0.150),up_*0.55*smoothstep(0.25,0.7,t.h*0.4+b1*0.6)); r=mix(r,0.95,0.5); }` : d.l === 'metal' ? `{ float ru=vn(p/0.11+vP.xz*3.0,163u)*0.5+vn(vP.xz*1.9+vP.y*1.3,164u)*0.5; c=mix(c*0.85,vec3(0.105,0.052,0.028)*pat(L_METAL,t,1.0),smoothstep(0.38,0.72,ru+(t.h-0.5)*0.3)*0.75); c=mix(c,vec3(0.22,0.185,0.14),sat(N.y)*0.35); r=mix(r,0.9,0.6); t.n.xy*=1.5; }` : /^trim/.test(name) ? `{ Tex hw=surf2(L_STONE_HEWN,q*1.6+vP.xz*0.21,g*1.6,m2.g,3.1416,0.8), li=surf(L_LICHEN,wp*1.9+3.0,g*1.9); float b1=vn(vP.xz*1.7+vP.y*1.9,165u), b2=vn(wp/vec2(0.31,0.47),166u), so=smoothstep(0.35,0.75,b2*0.55+b1*0.3+(0.5-hw.h)*0.35); c*=mix(0.62,1.30,hw.h)*mix(vec3(1.14,0.98,0.80),vec3(0.92,1.0,1.06),b1); t.n=normalize(vec3(t.n.xy*0.7+hw.n.xy*0.9,1.0)); t.h=mix(t.h,hw.h,0.6);        // tooled face, worn and flaked
    c=mix(c,vec3(0.098,0.088,0.072),so*0.55); c=mix(c,li.c*vec3(1.1,1.03,0.94),0.45*smoothstep(0.50,0.72,li.h*0.5+(1.0-b2)*0.4+sat(N.y)*0.3)); c=mix(c,vec3(0.285,0.245,0.185),sat(N.y)*0.45*mix(0.5,1.0,b2)); r=mix(r,0.95,0.6); }` : ''}     // smith's iron: scale, rust, dust on top
  ${j ? 'c=mix(c,c*0.45,joint);' : ''}`; }
// Pietra forte. Stones modelled by the builder lean their normals out toward the edges by a known amount: from that the shader finds the middle of each stone, and
// gives it its own colour and dressing. Plain walls get stones from numbers. Films march the photographed relief, so faces are really broken and throw shadows.
const quarried = (d) => /* glsl */`vec3 tint=${V3(d.c)}; float cav=1.0, r=0.85; vec3 c; Tex t; vec2 bn=vec2(0.0); vec3 Ng=normalize(cross(dFdx(vP),dFdy(vP))); if(dot(Ng,N)<0.0) Ng=-Ng; const uint QS=29u;
  float mod_=0.0, rim=0.0; vec2 cm=p; { mat3 G=frameOf(Ng,vP,vT); vec2 ln=vec2(dot(vN,G[0]),dot(vN,G[1])), du=vec2(g.x,g.z), dv=vec2(g.y,g.w), k=vec2(dot(vec2(dFdx(ln.x),dFdy(ln.x)),du)/max(dot(du,du),1e-12),dot(vec2(dFdx(ln.y),dFdy(ln.y)),dv)/max(dot(dv,dv),1e-12));
    mod_=smoothstep(0.02,0.05,min(k.x,k.y))*(1.0-smoothstep(0.03,0.08,fw)); cm=p-ln/max(k,vec2(0.02)); rim=smoothstep(0.28,0.45,max(abs(ln.x),abs(ln.y))); if(max(k.x,k.y)>3.0){ rim=1.0; mod_=1.0-smoothstep(0.03,0.08,fw); } }
  mat3 G=frameOf(Ng,vP,vT); Work wk=stoneWork(p,g,fw,dist,vec3(dot(V,G[0]),dot(V,G[1]),max(dot(V,Ng),0.10)),vec3(dot(uKeyDir,G[0]),dot(uKeyDir,G[1]),dot(uKeyDir,Ng)),vec4(${F(d.j[0])},${F(d.j[1])},${F(d.j[4])},${F(d.j[2])}),vec2(${F(d.j[3])},0.030),mod_<0.5,cm,rim,tint,wp,QS,false);
  c=wk.c; r=wk.r; cav=wk.ao; sun*=wk.sun; t.h=wk.h; t.n=wk.n; N=normalize(mix(N,Ng,mod_*0.55)); M=frameOf(N,vP,vT);`;
// Walls of quays, gardens and old towers: rubble laid as it came, stretches rebuilt in squared stone or brick, skins of lime left on it. Films march the photographed relief
const rubbled = (d) => /* glsl */`vec3 tint=${V3(d.c)}; float cav=1.0, r=0.85; vec3 c; Tex t; vec2 bn=vec2(0.0); vec3 vl=vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.10)), Ll=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N));
  float zn=vn(p/vec2(8.7,3.3),140u)*0.52+vn(p/vec2(3.1,1.7),141u)*0.30+vn(p/0.61,142u)*0.13+vn(p/0.17,143u)*0.05, zb=vn(p/vec2(1.9,1.3),149u)*0.62+vn(p/0.53,150u)*0.26+vn(p/0.15,151u)*0.12; bool sq=zn>0.605, br=!sq&&zb>0.765; float seam=1.0-smoothstep(0.004,0.013,min(abs(zn-0.605),abs(zb-0.765)));       // squared stone from a repair, a hole closed with bricks
  vec2 ps=p+vec2(0.0,490.0); ${d.mixed === 1 ? 'int kind=sq?10:br?12:11; float deep=sq?0.055:br?0.018:0.045, wear=0.5;' : d.mixed === 12 ? 'int kind=12; float deep=0.018, wear=0.5; seam=0.0;' : `int kind=0; float deep=0.07, wear=${F(d.wear ?? .35)}; seam=0.0;`}      // 490 m up: clear of the damp foot that is part of the pieces
  vec2 pq=marchSkin(ps,g,fw,dist,vl,Ll,deep,wear,31u,kind,sun); Skin k=skinAt(pq,g,wear,31u,kind); r=k.r; cav=mix(0.62,1.0,smoothstep(0.2,0.8,k.h)); c=k.c*mix(vec3(1.0),${d.mixed === 1 ? 'br?vec3(0.95,1.0,1.05):tint/vec3(0.300,0.238,0.160),0.8' : d.mixed === 12 ? 'tint/vec3(0.270,0.155,0.100),0.8' : 'tint/LIME,smoothstep(0.76,0.95,k.h)*0.94'}); t.c=c; t.n=k.n; t.r=r; t.h=k.h;
  float near=1.0-smoothstep(0.0012,0.0045,fw); if(near>0.0){ Tex a=surf2(${d.mixed === 100 ? 'L_PLASTER_A' : 'L_STONE_FINE'},pq-vec2(0.0,490.0),g,m1.r,1.9,0.77); c*=mix(vec3(1.0),pat(${d.mixed === 100 ? 'L_PLASTER_A' : 'L_STONE_FINE'},a,0.7),near); t.n=normalize(vec3(t.n.xy+a.n.xy*0.5*near,t.n.z)); }
  c=mix(c,vec3(0.300,0.262,0.198)*0.8,seam*0.6*(1.0-smoothstep(0.02,0.1,fw))); c*=mix(0.88,1.10,m1.r);`;
// Marble of the cathedral: white of Carrara in big slabs with grey veins, serpentine of Prato in short pieces from near black to grey-green, red of Maremma with pale
// clots. Four hundred kilos of a slab each: colour, veins and grain change from one to the next. Rain leaves black runs, dust lies under every moulding.
const slabs = (d) => /* glsl */`vec3 tint=${V3(d.c)}; float cav=1.0; vec2 bn; Block bk=ashlar(p,41u,vec2(${F(d.j[0])},${F(d.j[1])}),${F(d.j[4])}); Face fc=faceOf(bk,p,${F(d.j[2])},${F(d.j[3])},fw); vec2 q=p+fc.off; float ta=fByte(bk.h,3)*6.2832; vec2 qr=rot2(p-bk.c,ta)+fc.off; vec4 gr_=vec4(rot2(g.xy,ta),rot2(g.zw,ta)); bn=fc.n*0.6; cav=mix(1.0,fc.cav,0.7);
  float seen=1.0-smoothstep(0.02,0.12,fw), u0=fByte(bk.h,0), u1=fByte(bk.h,1), u2=fByte(bk.h,2); Tex t=surf(${L(d.l)},qr,gr_); vec3 c; float r=t.r; vec2 wv=vec2(vn(qr*1.9,21u),vn(qr*1.9,22u))-0.5;
  ${d.slab === 1 ? `Tex t2=surf(L_MARBLE_CREAM,qr*0.83+3.0,gr_*0.83); vec3 tone=mix(vec3(0.98,1.0,1.03),vec3(1.02,1.0,0.94),smoothstep(0.2,0.8,u1)); tone=mix(tone,vec3(1.04,0.98,0.93),step(0.88,u2)); tone*=mix(0.91,1.06,u0); if(u2<0.07) tone*=vec3(0.84,0.86,0.87);
  c=tint*tone*mix(pat(L_MARBLE_WHITE,t,1.0),pat(L_MARBLE_CREAM,t2,1.0),smoothstep(0.4,0.7,u1*0.7+m2.r*0.3)*0.8);
  float cloudy=vn(vec2(qr.x*0.9,qr.y*3.1)+wv*2.2,23u), rid=1.0-abs(vn(vec2(qr.x*0.7,qr.y*2.6)+wv*3.4,24u)*2.0-1.0), hair=1.0-abs(vn(vec2(qr.x*2.1,qr.y*6.0)+wv*5.0,25u)*2.0-1.0), many=smoothstep(0.35,1.0,fByte(bk.h,2)*0.7+0.3*u0);
  c*=1.0-(0.10*smoothstep(0.45,0.8,cloudy)+0.30*pow(rid,14.0)*(0.3+cloudy)+0.20*pow(hair,20.0)*seen)*mix(0.35,1.35,many)*mix(vec3(1.05,1.0,0.92),vec3(1.0),0.5);` : d.slab === 2 ? `vec3 tone=mix(vec3(0.42,0.44,0.46),vec3(1.12,1.15,1.10),pow(u0,1.3)); tone=mix(tone,tone*vec3(1.30,1.08,0.80),step(0.80,u1)*0.8); if(u2>0.88) tone*=1.65;
  float mot=vn(qr*vec2(7.0,9.0)+wv*4.0,26u)*0.5+vn(qr*vec2(19.0,23.0)+wv*3.0,27u)*0.32+vn(qr*47.0,28u)*0.18, web=1.0-abs(vn(qr*vec2(5.5,8.0)+wv*5.0,29u)*2.0-1.0), web2=1.0-abs(vn(qr*vec2(16.0,21.0)+wv*4.0,30u)*2.0-1.0);
  c=tint*tone*mix(vec3(1.0),pat(L_MARBLE_GREEN,t,1.0),0.75)*mix(1.0,0.42+1.16*mot,seen); c=mix(c,vec3(0.155,0.185,0.155),(pow(web,16.0)*0.45+pow(web2,14.0)*0.28*seen)*mix(0.3,1.2,u1)); c*=mix(0.86,1.18,m2.r);` : `vec3 tone=mix(vec3(0.86,0.72,0.72),vec3(1.10,1.10,1.06),u0); if(u2>0.78) tone*=vec3(1.18,1.38,1.42);
  float clot=smoothstep(0.52,0.64,vn(qr*vec2(6.0,8.5)+wv*3.0,31u)*0.6+vn(qr*17.0,32u)*0.4), web=1.0-abs(vn(qr*vec2(3.5,6.0)+wv*4.0,33u)*2.0-1.0); c=tint*tone*mix(vec3(1.0),pat(L_MARBLE_PINK,t,1.0),0.8)*mix(1.0,0.72+0.56*vn(qr*11.0,34u),seen); c=mix(c,vec3(0.42,0.33,0.27),clot*0.38*mix(0.3,1.0,u1)); c=mix(c,vec3(0.20,0.085,0.07),pow(web,14.0)*0.45);`}
  c=mix(c,vec3(0.21,0.185,0.145)*(0.7+0.5*m2.r),fc.joint*mix(0.35,0.85,u1)); { float d2=min(bk.d.x,bk.d.y); c*=1.0-0.16*(1.0-smoothstep(0.0,0.035,d2))*seen; }                        // joints; dust along the edges
  // rain: thin black runs from every ledge, broad grey ones over the plain faces, washed streaks between them; dust in what the rain never reaches
  if(abs(N.y)<0.5){ vec4 k1=mask(vec2(wp.x*1.0,wp.y*0.045)+1.7,1.9), k2=mask(vec2(wp.x,wp.y*0.10)+5.1,5.7); float big=smoothstep(0.34,0.66,m1.g*0.6+k2.r*0.4), run=smoothstep(0.50,0.74,k1.r*0.55+k2.g*0.45), under=sat((0.97-ao)*2.2); vec3 grime=vec3(0.100,0.092,0.076);
    c=mix(c,min(c,grime*1.9+c*0.25),run*mix(0.18,0.78,big)); c=mix(c,min(c,grime*(0.7+0.8*m2.g)),sat(under*(0.35+0.75*run+0.25*m1.r))*0.80); c*=mix(1.0,0.86,big*0.6); r=mix(r,1.0,sat(run*big+under)*0.8); }
  t.n.xy*=0.7;`;
export function stoneFrag(name) {
  const d = S[name]; if (!d) throw new Error('unknown surface ' + name); const id = L(d.l);
  return /* glsl */`
#include <nib_pars>
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; flat in float vI;
layout(location=0) out vec4 outColor;
${surfGLSL}
${masonryGLSL}
${weatherGLSL}
${RIVER_GLSL}
${TIDE_GLSL}
${d.quarry || d.mixed ? quarryGLSL : ''}
${d.mixed ? SKIN_GLSL : ''}
${d.lily ? LILY_GLSL : ''}
// light that sunlit walls and paving across a street return into its shade: about a third of the view is walls, half of them lit, albedo .42 .34 .24 (estimate). shut 0 open .. 1 deep in a street
vec3 streetLight(vec3 albedo, float shut){ return uKeyE*vec3(0.378,0.352,0.318)*albedo*(0.12*shut*smoothstep(0.02,0.25,uKeyDir.y)/3.14159); }
void main(){
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP);${d.trans ? ' if(!gl_FrontFacing) N=-N;' : ''} vec4 g=vec4(dFdx(vT),dFdy(vT)); float fw=max(max(length(g.xy),length(g.zw)),1e-5), dist=distance(cameraPosition,vP); vec2 p=vT; mat3 M=frameOf(N,vP,vT);
  Surface s=nibSurface(vP,N,cameraPosition); vec2 wp=abs(N.y)>0.6?vP.xz:vec2(dot(vP.xz,vec2(M[0].x,M[0].z)),vP.y); vec4 m1=mask(wp${d.ground ? '' : '+vI*3.7'},${d.ground ? '19.0' : '13.0'}), m2=mask(rot2(wp,0.7),4.7); float sun=1.0, ao=vC.a;
  ${d.inst ? 'p+=vec2(fract(vI*0.618),fract(vI*0.381))*5.0;' : ''}
  ${d.relief ? `
#ifdef WALL_MARCH
  if(dist<26.0&&fw<0.02){ vec3 v=vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.08)), Lt=vec3(dot(uKeyDir,M[0]),dot(uKeyDir,M[1]),dot(uKeyDir,N)); float dep=${F(d.relief)}*(1.0-smoothstep(15.0,26.0,dist)); vec2 dir=-v.xy/v.z*dep; float a=0.0, da=1.0/float(WALL_MARCH), hh=0.0, ph=1.0;
    for(int i=0;i<WALL_MARCH;i++){ hh=surf(${id},p+dir*a,g).h; if(hh>=1.0-a) break; ph=hh; a+=da; } float t0=1.0-(a-da)-ph, t1=hh-(1.0-a); a=clamp(a-da*clamp(t1/max(t0+t1,1e-4),0.0,1.0),0.0,1.0); p+=dir*a;
    if(Lt.z>0.02){ vec2 dl=Lt.xy/Lt.z*dep; float h0=surf(${id},p,g).h, oc=0.0; for(int i=1;i<5;i++){ float f=float(i)/4.0*(1.0-h0); oc=max(oc,surf(${id},p+dl*f,g).h-(h0+f)-0.02); } sun*=1.0-smoothstep(0.0,0.10,oc); } }
#endif` : ''}
  ${d.quarry ? quarried(d) : d.mixed ? rubbled(d) : d.slab ? slabs(d) : plain(d, name)}
  ${d.w ? `{ float up=sat(N.y*1.4), run=smoothstep(0.50,0.85,mask(wp*vec2(1.0,0.16)+2.0,3.3).r*0.6+m2.r*0.4)*(1.0-up); vec3 st=${d.stain ? V3(d.stain) : 'c*vec3(0.60,0.585,0.54)'}; float k=sat(run*0.75+(1.0-ao)*0.8+up*0.45*m1.g)*${F(d.w)}; c=mix(c,st${d.stain ? '*(0.7+0.6*t.h)' : ''},k*0.62); c=mix(c,vec3(0.075,0.068,0.058),smoothstep(0.62,0.9,(1.0-ao)*0.8+run*0.35)*${F(0.55 * d.w)}); }` : ''}
  ${d.ground ? '{ float dirt=smoothstep(0.45,0.75,m1.g*0.6+m2.r*0.4); c=mix(c,vec3(0.225,0.178,0.118)*(0.7+0.6*t.h),dirt*0.42); }' : ''}
${name === 'grass' ? '{ Tex dy=surf2(L_GRASS_DRY,p,g,m2.g,2.4,0.87), er=surf2(L_ROAD,p,g,m1.r,1.9,0.8); float w=vn(p/7.3,150u)*0.45+vn(p/2.3,151u)*0.30+vn(p/0.7,152u)*0.15; c*=mix(0.72,1.24,vn(p/3.9,153u)); c=mix(c,dy.c*0.92,0.80*smoothstep(0.40,0.60,w+(dy.h-0.5)*0.22)); float wo=smoothstep(0.66,0.76,vn(p/5.1,154u)*0.6+vn(p/1.1,155u)*0.3+(0.6-t.h)*0.2); c=mix(c,er.c*0.9,wo*0.8); t.n=normalize(mix(t.n,er.n,wo)); }      // cut by sheep and scythe: dry tips, clover, worn spots' : ''}
${d.trans || d.ground || d.spec || d.metal ? '' : 'tide(c,r,ao,bn,vP,N,wp,t.h,fw);'}
  vec3 n=normalize(vec3(t.n.xy*${F(d.nrm ?? 0.8)}+bn*0.7,1.0));
  ${d.rui ? 'vec2 gr=p/vec2(0.118,0.102); gr.x+=0.5*mod(floor(gr.y),2.0); vec2 gf=(fract(gr)-0.5)*vec2(1.0,0.866); float gl=length(gf), lead=smoothstep(0.415-fw*3.0,0.445+fw*3.0,gl); uint gh=fHash(9u,uint(int(floor(gr.x))),uint(int(floor(gr.y)))); c=mix(vec3(0.050,0.066,0.052)*(0.7+0.6*fByte(gh,2)),vec3(0.06),lead); n=normalize(vec3((vec2(fByte(gh,0),fByte(gh,1))-0.5)*0.05+gf*0.22*(1.0-lead)*(1.0-smoothstep(0.01,0.05,fw)),1.0)); s.emissive=nibLampGlow(fract(vP.x*0.013+vP.z*0.017+floor(vP.y*0.3)*0.37),0.20)*vec3(2.6,2.4,1.9);' : ''}
  ${d.lily ? 'float ink=lily(vec2(vT.x-0.5,vT.y-0.55)*vec2(1.0,2.0)*1.18,fw*1.5); vec3 red=vec3(0.36,0.050,0.035)*(0.8+0.4*t.h); c=mix(c,red,max(ink,1.0-smoothstep(0.035,0.038+fw,min(min(vT.x,1.0-vT.x),min(vT.y,1.0-vT.y)*2.0)-0.03)));' : ''}
  s.albedo=max(c*vC.rgb,vec3(0.003)); s.N=normalize(M*n); s.rough=clamp(${F(d.r[0])}+${F(d.r[1])}*r,0.05,1.0); s.ao=ao*cav${d.relief ? '*mix(1.0,0.55+0.45*t.h,1.0-smoothstep(0.02,0.1,fw))' : ''}; s.sunVis=sun; ${d.spec ? `s.spec=${F(d.spec)};` : ''} ${d.metal ? 's.metal=1.0;' : ''} ${d.trans ? `s.trans=${V3(d.trans)}*${d.transMul ? 's.albedo' : 'vec3(1.0)'};` : ''} ${d.lamp ? `s.emissive=nibLampGlow(fract(floor(vP.x*0.4)*0.137+floor(vP.z*0.4)*0.173+floor(vP.y*0.35)*0.37),0.13)*${V3(d.lamp)}*(0.35+0.9*t.h)*mix(0.55,1.35,m2.r)*mix(0.6,1.2,smoothstep(0.2,0.8,fract(vT.y*0.55+0.3)));` : ''}
  ${name === 'room' ? `{ float k=floor(vT.x/20.0+0.5); uint h=fHash(uint(int(k)+4000),11u,7u); vec2 o=vec2(vT.x-20.0*k,vT.y); vec3 d=-vec3(dot(V,M[0]),dot(V,M[1]),max(dot(V,N),0.05)); float x0=-1.3-1.5*fByte(h,0), x1=1.3+1.5*fByte(h,1), dp=2.6+1.6*fByte(h,2), top=3.0+0.5*fByte(h,3);
    float tx=d.x>0.0?(x1-o.x)/max(d.x,1e-4):(x0-o.x)/min(d.x,-1e-4), ty=d.y>0.0?(top-o.y)/max(d.y,1e-4):-o.y/min(d.y,-1e-4), tz=dp/-d.z, te=min(tx,min(ty,tz)); vec3 q=vec3(o,0.0)+d*te; float z=-q.z; vec2 w; vec3 col; float ga=max(fw*(1.0+te),0.01);
    if(te==ty&&d.y<0.0){ w=q.xz; vec2 b=abs(fract(w/vec2(0.28,0.14)+vec2(0.5*mod(floor(w.y/0.14),2.0),0.0))-0.5); col=vec3(0.20,0.135,0.095)*mix(0.72,1.0,smoothstep(0.5,0.5-0.06,max(b.x,b.y))); }      // brick floor
    else if(te==ty){ w=q.xz; col=vec3(0.095,0.072,0.050)*mix(0.45,1.25,smoothstep(0.30-ga,0.30+ga,abs(fract(w.x/0.62)-0.5)*1.24)); }      // joists
    else { w=te==tz?q.xy:q.zy; float a=te==tz?1.0:0.72; col=vec3(0.36,0.315,0.245)*a*mix(1.0,0.62,smoothstep(1.05+ga,1.05-ga,q.y)*step(0.5,fByte(h,3))); vec2 e=abs(w-vec2(te==tz?mix(x0+0.6,x1-0.6,fByte(h,2)):-dp*0.55,0.98))-vec2(0.40,0.98); if(te==tz||fByte(h,1)>0.5) col=mix(col,vec3(0.060,0.045,0.032),1.0-smoothstep(-ga,ga,max(e.x,e.y))); vec2 f=abs(w-vec2(mix(x0,x1,fByte(h,0)),0.32))-vec2(0.55,0.32); if(te==tz) col=mix(col,vec3(0.085,0.055,0.034),1.0-smoothstep(-ga,ga,max(f.x,f.y))); }      // limewashed walls with a door, a chest
    Tex pt=surf(${id},w*0.8,vec4(ga,0.0,0.0,ga)); col*=pat(${id},pt,0.7); vec3 c0=q-vec3(0.0,1.45,0.0); float r2=dot(c0,c0), lit=1.0/(1.0+1.1*r2)*(0.35+0.65*z/sqrt(r2+0.05))*mix(1.0,1.7,smoothstep(1.0,0.0,q.y)), cn=min(min(q.x-x0,x1-q.x),min(q.y,top-q.y)); lit*=mix(0.55,1.0,smoothstep(0.0,0.5,cn));      // light comes in by this one window
    s.albedo=clamp(col*lit*vC.rgb*3.3,vec3(0.006),vec3(0.20)); s.N=N; s.rough=1.0; s.spec=0.004; s.sunVis=0.35*smoothstep(1.5,0.0,q.y); s.ao=0.85; s.emissive=nibLampGlow(fByte(h,2)*0.9+0.05,0.07)*vec3(1.0,0.80,0.55)*col*3.0*(0.4+0.6*lit); }` : ''}
  ${name === 'interior' ? 's.open*=0.14; s.spec=0.008;' : ''}      // a room behind an arch sees the lane, hardly any sky
  ${d.lamp || d.spec ? '' : 's.fill+=streetLight(s.albedo,0.9*clamp(1.0-vC.a,0.0,0.7)*smoothstep(0.10,0.40,vC.a));'}
  outColor=litSurface(s,cameraPosition);
}`;
}
