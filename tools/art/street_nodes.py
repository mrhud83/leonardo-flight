"""Dirt and wear on paving for the path tracer: used from tools/film/scene.py with its node helper g.  The same recipe stands in docs/SURFACES.md section O for Unreal.
slab(g, base, rough, high, P, rnd, edge, maps, grime) -> (colour, roughness, height).  base: clean stone; rnd: four random numbers of the slab (x, y, z); edge: metres from the joint, or None
earth(g, c, rough, high, P, maps, grime) -> the same for the open ground and the bed between the slabs
maps = (street_a, street_b, [x0, z0, width, height]) of tools/art/dirt.mjs, or None: then an even guess from noise; grime = tex/city/street/grime.webp"""
MUD,DUST,DUNG,DRY,STRAW,FAT,BLOOD=(.100,.078,.052),(.205,.168,.120),(.040,.031,.017),(.105,.082,.045),(.36,.285,.140),(.050,.043,.034),(.060,.022,.014)
def masks(g,P,maps):
    if not maps: n=g.noise(P,.8,4.0,.6,11.0); return g.xyz(n*.8,0.0,0.0),g.xyz(0.0,0.0,0.0)
    a,b,x=maps; j=(g.noise(P,3.0,3.0,.6,2.0,True)-(.5,.5,.5))*.22; u=(P.x+j.x-x[0])/x[2]; v=1.0-(P.y*-1.0+j.y-x[1])/x[3]; q=g.xyz(u,v); A,_=g.pic(a,q,False,'EXTEND'); B,_=g.pic(b,q,False,'EXTEND')
    e=g.m('MAXIMUM',g.m('ABSOLUTE',u-.5),g.m('ABSOLUTE',v-.5)); k=g.smooth(.5,.47,e); return g.mix((.35,0.0,.1),A,k),g.mix((0.0,0.0,.05),B,k)
def coat(g,c,rough,high,P,A,B,grime,joint):
    s,_=g.pic(grime,g.xyz(P.x/2.4,P.y/2.4),False); t,_=g.pic(grime,g.xyz(P.y/3.7+.31,P.x/3.7+.17),False); n=g.noise(P,2.6,5.0,.62,21.0); rag=(s.x-.5)*.55+(t.x-.5)*.35+(n-.5)*.9; grain=g.mix(.60,1.40,s.z); put=lambda lo,hi,m,k=1.0:g.smooth(lo,hi,m+rag*k)
    film=put(.18,.85,A.x,.8); cake=put(.56,.80,A.x+joint*.55+A.z*.22); wheel=g.smooth(.16,.62,A.y+(n-.5)*.35+(s.x-.5)*.2); foot=put(.25,.95,A.z,.6); wet=g.smooth(.30,.56,B.x+(n-.5)*.35+(s.x-.5)*.12); fat=g.smooth(.22,.62,B.y+(n-.5)*.4); dung=g.smooth(.40,.58,B.z+(s.x-.5)*.40+(n-.5)*.45)
    c=g.mix(c,g.mix(c*(.70,.65,.57),tuple(v*.8 for v in DUST),.35),film*.80)      # a brown film of trodden dust, never quite gone
    c=g.mix(c,c*(.50,.46,.40),foot*.80)      # soot, splash and hands at the foot of the walls
    old=g.smooth(.47,.64,g.noise(P,.85,6.0,.66,31.0)+(s.x-.5)*.12); c=g.mix(c,c*(.55,.51,.45),old*.75); spot=g.smooth(.63,.70,g.noise(P,7.5,3.0,.6,35.0)); c=g.mix(c,c*(.42,.38,.33),spot*.6)      # years of spilled water, oil and ash in broad maps; drips
    m=g.mix(MUD,DUST,g.smooth(.35,.68,t.z*.5+n*.5)); m=g.scale(m,grain); c=g.mix(c,m,cake*.92); c=g.mix(c,g.scale(MUD,grain*.85),wheel*.78)
    d=g.scale(g.mix(DUNG,DRY,g.smooth(.40,.62,g.noise(P,1.3,2.0,.5,5.0))),grain); c=g.mix(c,d,dung*.90)
    c=g.mix(c,g.mix(c*(.34,.31,.26),g.mix(FAT,BLOOD,g.smooth(.62,.80,B.y)*g.smooth(.45,.65,n)),.35),fat*.80); c=c*g.mix((1.0,1.0,1.0),(.46,.44,.41),wet)      # water drinks the light
    lay=g.smooth(.30,.95,B.z*.75+A.z*.28+A.x*.16); th=g.mix(1.02,.50,lay); stalk=g.smooth(0.0,.10,s.y-th)*g.m('SUBTRACT',1.0,wheel*.6); c=g.mix(c,g.scale(g.mix(STRAW,(.17,.125,.062),g.smooth(.35,.65,g.noise(P,7.0,2.0,.5,3.0))),g.mix(.75,1.25,t.z)),stalk*.92)
    r=g.mix(rough,.95,g.m('MAXIMUM',cake,film*.6)); r=g.mix(r,.62,wheel*.5); r=g.mix(r,.40,fat*.8); r=g.mix(r,.27,wet*.85); r=g.mix(r,.85,stalk)
    return c,r,high+cake*.55*s.x+dung*.9*(s.x+.3)+stalk*.8-wheel*.45
def slab(g,base,rough,high,P,rnd,edge,maps,grime):
    A,B=masks(g,P,maps); w=g.white(g.xyz(rnd.x*61.0,rnd.y*47.0,rnd.z*53.0),True); tone=g.mix(.36,.95,w.x); base=g.scale(base,tone)*g.mix((1.09,.99,.84),(.93,1.0,1.06),w.y)      # single stones: from nearly black brown to pale, warm or grey
    worn=g.smooth(.45,.9,w.z); rough=g.mix(rough,g.m('MAXIMUM',rough-.18,.42),worn*g.m('SUBTRACT',1.0,A.x)); joint=0.0
    if edge is not None: joint=g.smooth(.050,.002,edge+(g.noise(P,9.0,4.0,.65,8.0)-.5)*.055)
    c,r,h=coat(g,base,rough,high,P,A,B,grime,joint)
    return (g.mix(c,(.052,.041,.028),joint*.72) if edge is not None else c),r,h
def earth(g,c,rough,high,P,maps,grime):
    A,B=masks(g,P,maps); k=g.smooth(.5,.48,g.m('MAXIMUM',g.m('ABSOLUTE',(P.x-maps[2][0])/maps[2][2]-.5),g.m('ABSOLUTE',(P.y*-1.0-maps[2][1])/maps[2][3]-.5))); c2,r2,h2=coat(g,c*(.72,.68,.62),rough,high,P,A,B,grime,.3); return g.mix(c,c2,k),g.mix(rough,r2,k),g.mix(high,h2,k)
def ware(g,name,c4,ao,uv,P,root):
    """food on the stalls (tools/art/refit.mjs): photographed skin, bloom and dust on top, bruises -> (colour, roughness, normal (from the light and dark of the photograph; Unreal takes wares/skin_n.webp), light that comes through or None)"""
    import os
    c,_=g.pic(os.path.join(root,'skin.webp'),g.xyz(uv.x,1.0-uv.y),True); N=g.geo('Normal'); lum=g.vm('DOT_PRODUCT',c,(.3,.55,.15)); a=g.noise(P,34.0,4.0,.62); b=g.noise(P,13.0,3.0,.55,3.0); c=c*c4*2.0*g.mix(.82,1.14,a); leaf=name=='ware_leaf'
    c=g.mix(c,c*(.48,.38,.24),g.smooth(.60,.72,b)*(.45 if leaf else .55)); up=g.smooth(.1,.95,N.z); c=g.mix(c,(.235,.20,.150),up*g.smooth(.35,.75,a*.5+b*.5)*(.16 if leaf else .26)); c=c*g.mix(.42,1.0,g.smooth(.05,.75,ao))      # earth in the folds
    return c,(.52 if leaf else .58)+(a-.5)*.35,g.bump(lum*1.6+a*.25,.0012 if leaf else .0005),(c*(1.15,1.25,.55) if leaf else None)
