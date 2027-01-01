"""Carts with their loads, barrows, and the stalls of the old market (docs/STREET_LIFE.md). Nobody in them: beasts and people are the character artist's.
Ox carts point along +z; the yoke lies over z=3.60, the pair stands at x=+-.49, z=2.80. Parts are registered with wares.py"""
import goods,wares,yard,trades
from trades import *
COL=[MADDER,WOAD,WELD,CRIMSON,GREEN,(1.08,1.02,.90)]
def beam(m,x,y,z0,z1,r,rng,c=(1.12,.95,.72)): m.box(GR,x-r,y,z0,x+r,y+2*r,z1,tint=np.array(c)*rng.uniform(.82,1.12))
def l_timber(m,fl,rng):
    for i in range(9): x=-.44+.22*(i%5)+.11*(i>4); beam(m,x,fl+.03+.21*(i>4),-3.1+rng.uniform(-.3,.3),1.5+rng.uniform(-.2,.25),.095,rng)
    [m.tube(RO,[(-.66,fl-.05,z),(-.60,fl+.30,z),(-.35,fl+.47,z),(.35,fl+.47,z+.03),(.60,fl+.30,z),(.66,fl-.05,z)],.016,5) for z in(-1.3,-1.22,.7)]; m.tube(CL,[(.1,fl+.2,-3.3),(.13,fl-.1,-3.36)],[.05,.02],5,tint=MADDER)
def heapof(m,x0,x1,z0,z1,y,h,rng,mat,c,rough=.03):
    nx,nz=(21,25) if m.near else (7,8); X,Z=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,nz)); q=rng.uniform(0,6,4); Y=h*(np.sin(pi*X)**.6)*(np.sin(pi*Z)**.5)*(1+.13*np.sin(X*7+q[0])*np.cos(Z*9+q[1])); Y+=rng.normal(0,rough*.5,X.shape)*(Y>.02); G=np.stack([x0+(x1-x0)*X,y+Y,z0+(z1-z0)*Z],-1); m.grid(mat,G,tint=np.ones(G.shape)*np.array(c)*(1+.12*np.sin(X*19+q[2])*np.sin(Z*23+q[3]))[...,None],flip=True); return G
def l_sand(m,fl,rng):
    for s in(-1,1): [board(m,GR,(s*.62,fl+.10+.17*i,-1.62),(s*.62,fl+.10+.17*i,1.28),.17,.026,rng,up=(1,0,0),tint=.95) for i in range(3)]
    for z in(-1.62,1.28): [board(m,GR,(-.62,fl+.10+.17*i,z),(.62,fl+.10+.17*i,z),.17,.026,rng,up=(0,0,1),tint=.9) for i in range(3)]
    heapof(m,-.61,.61,-1.60,1.26,fl+.34,.34,rng,'sand',(1.05,.93,.76)); m.tube(GR,[(.1,fl+.55,.3),(-.2,fl+1.55,.7)],.020,5); m.box('iron',.02,fl+.38,.15,.24,fl+.62,.19)
def l_rubble(m,fl,rng):
    [lump(m,PF,(rng.uniform(-.45,.45),fl+.14+.20*(i//11)*(1-.0),rng.uniform(-1.45,1.1)*(1-.15*(i//11))),rng.uniform(.13,.21),rng,np.ones(3)*rng.uniform(.75,1.2),(1.15,.75,1),.28,8 if m.near else 5,2) for i in range(30 if m.near else 14)]
def l_veg(m,fl,rng):
    """a country load: cabbages heaped loose, baskets of leeks and onions, a crate of hens on top, sacks"""
    for i in range(46 if m.near else 16): z=rng.uniform(-1.5,-.2); x=rng.uniform(-.48,.48); cabbage(m,x,fl+.13+.42*rng.random()*(1-abs(x)*1.2),z,rng.uniform(.10,.14),rng)
    for x,z,w in((-.3,.12,'onion'),(.3,.1,'lemon'),(-.28,.66,'bean'),(.3,.64,'onion')): h=basket(m,x,fl+.03,z,.25,.34,rng); fill(m,x,h,z,.225,rng,w)
    for i in range(5): leafy(m,rng.uniform(-.4,.4),fl+.45,rng.uniform(-1.4,-.3),.2,rng,(.30,.58,.18))
    for x,z in((-.2,1.02),(.3,1.06)): sack(m,x,fl+.02,z,rng,.5)
    with m.push(T(0,fl+.44,.37),RY(.1)): [m.box(BR,a-.012,0,b-.012,a+.012,.34,b+.012,tint=(1.4,1.1,.7)) for a in np.linspace(-.38,.38,9 if m.near else 4) for b in(-.24,.24)]; [m.box(BR,-.40,y,-.26,.40,y+.02,.26,tint=(1.3,1,.65)) for y in(0,.34)]; [lump(m,PL,(x,.13,rng.uniform(-.1,.1)),.10,rng,[(1.2,1.1,1.),(.62,.34,.18),(.30,.22,.18)][k],(1,.9,1.3),.1,7) for k,x in enumerate((-.24,.0,.25))]
def l_cloth(m,fl,rng):
    """dyed cloth from the vats: folded pieces and rolls in every colour under a half-drawn sheet"""
    for y in range(3):
        for i in range(7): z=-1.42+.40*i; x=-.26; k=rng.integers(6); [stack(m,x_,fl+.04+.25*y,z,rng,4,.48,.36) if rng.random()<.35 else m.box(CL,x_-.25,fl+.03+.25*y,z-.18,x_+.25,fl+.03+.25*y+.235,z+.18,tint=np.array(COL[(k+i*2+y+(x_>0)*3)%6])*rng.uniform(.9,1.08)) for x_ in(-.27,.27)]
    [m.tube(CL,[(-.55+.16*i,fl+.84+.02*(i%2),-1.5),(-.55+.16*i+rng.normal(0,.03),fl+.86,-.3)],.075,9 if m.near else 5,tint=np.array(COL[i%6]),caps=True) for i in range(8)]
    put(m,thin(over(flat((fl+.98,.55)),-.75,1.5,.62,.55,rng,d=.10,gather=.95),m.near),LINEN[2]) if m.near else None
def l_wood(m,fl,rng):
    for i in range(24 if m.near else 10):      # bundles of brushwood, tied
        r=i//6; x=-.45+.18*(i%6)+.05*(r%2); y=fl+.10+.19*r; z0=-1.75+rng.uniform(-.15,.15); [m.tube(BR,[(x+rng.normal(0,.05),y+rng.normal(0,.05),z0),(x+rng.normal(0,.025),y+rng.normal(0,.02),-.2),(x+rng.normal(0,.06),y+rng.normal(0,.05),1.35+rng.uniform(-.1,.15))],.014,3,tint=np.array((1.1,.9,.66))*rng.uniform(.6,1.25)) for _ in range(6 if m.near else 2)]
    [m.tube(RO,[(-.66,fl,z),(-.58,fl+.75,z),(0,fl+.92,z),(.58,fl+.75,z),(.66,fl,z)],.015,4) for z in(-1.0,.6)]
def l_casks(m,fl,rng):
    for x,y,z in((-.28,0,-1.15),(.29,0,-1.1),(-.28,0,-.18),(.29,0,-.15),(0,.47,-.68),(-.2,0,.80)):
        with m.push(T(x,fl+.29+y,z-.42),RX(pi/2)): cask(m,.86,.265,rng)
    [m.tube(RO,[(-.66,fl,z),(-.5,fl+.6,z),(0,fl+1.03,z),(.5,fl+.6,z),(.66,fl,z)],.016,5) for z in(-.95,-.45)]
def l_pots(m,fl,rng):
    k=0
    for z in np.arange(-1.45,1.15,.33):
        for x in(-.40,-.13,.14,.41):
            for y in range(2): h=rng.uniform(.24,.34); jar(m,x+rng.normal(0,.02),fl+.03+.28*y,z+rng.normal(0,.02),h,rng,[TC,TC,MJ][k%3],[(1,.78,.6),(.9,.62,.45),(.24,.48,.24),(1.05,1,.88)][(k*3)%4] if k%3<2 else COL[k%6],.40,10 if m.near else 5); k+=1
    straws(m,rng,160 if m.near else 0,lambda:(rng.uniform(-.55,.55),rng.uniform(-1.5,1.1)),lambda x,z: fl+.5,(.15,.4)) if 0 else None
CARTS=[(l_timber,.30),(l_sand,.62),(l_rubble,.35),(l_veg,.62),(l_cloth,.62),(l_wood,.75),(l_casks,.35),(l_pots,.62)]
def wain(v): return goods.cart(v+5,CARTS[v],False)
def oldcart(v): return goods.cart(v,None,False)
def prop(v):
    """forked pole that holds up the cart pole while the oxen are out, a stone at the wheel"""
    def f(m): rng=R_(8000+v); m.tube(GR,[(.02,0,.02),(0,1.14,0)],.035,5,tint=(1,.85,.68)); [m.tube(GR,[(0,1.0,0),(q*.08,1.23,0)],.022,4) for q in(-1,1)]
    return f
def wheeloff(v):
    """a cart with a wheel off: the axle on a block and a lever, the wheel against it, half the load set down, the wheelwright's tools"""
    def f(m):
        rng=R_(8010+v); keep=goods.wheel; n=[0]
        def w(mm,x,y,z,R,r): n[0]+=1; keep(mm,x,y,z,R,r) if n[0]!=1 else None
        goods.wheel=w
        try:
            with m.push(T(.86,0,0),RZ(.10),T(-.86,0,0)): goods.cart(v+5,CARTS[[3,6][v]],False)(m)
        finally: goods.wheel=keep
        [beam(m,-.92+rng.normal(0,.03),.17*i,-.24,.24,.085,rng) for i in range(4)]
        with m.push(T(-1.75,.02,1.75),RY(1.15),RX(0),RZ(-.35)): wheel(m,0,.80,0,.80,rng)
        m.tube(GR,[(-2.4,.06,.35),(-1.2,.30,.1),(-.5,.62,-.1)],.055,6,tint=(1.15,1,.78)); m.box(GR,-1.45,0,-.02,-1.18,.24,.30,tint=.8)
        m.tube(GR,[(-1.75,.03,-.5),(-1.35,.03,-.35)],.02,5); m.box('iron',-1.38,.0,-.40,-1.22,.09,-.30); m.box(GR,-2.1,0,-.9,-1.7,.22,-.62,tint=(1.05,.9,.7)); [m.tube(GR,[(-2.05+.09*i,.1,-.76),(-2.05+.09*i+.02,.36,-.74)],.014,4) for i in range(4)]
        [sack(m,x,0,z,rng,.55,lean=rng.normal(0,.2)) for x,z in((-1.5,-1.7),(-1.05,-1.9),(-1.9,-1.45))] if v==0 else [cask_(m,x,z,rng) for x,z in((-1.5,-1.6),(-2.1,-1.5))]
        spokes=[m.tube(GR,[(-2.3,.02,1.3+.07*i),(-1.75,.02,1.35+.06*i)],.018,4,tint=(1.3,1.15,.9)) for i in range(4)]
    return f
def cask_(m,x,z,rng):
    with m.push(T(x,0,z)): cask(m,.86,.28,rng)
def barrow(v):
    """wheelbarrow: one wheel in front, two handles, legs; sand, stone, cabbages, washing, dung"""
    def f(m):
        rng=R_(8030+v); R=.25; fine=hasattr(m,'into'); m.into('wheel_0',(m.M@[0,R,.84,1])[:3]) if fine else None; a=np.linspace(0,2*pi,21 if m.near else 9)
        m.tube(GR,np.c_[np.zeros(len(a)),R+(R-.03)*np.sin(a),.84+(R-.03)*np.cos(a)],.030,5,tint=(1.0,.86,.66)); m.grid('iron',np.array([np.c_[np.full(len(a),x),R+r*np.sin(a),.84+r*np.cos(a)] for x,r in((-.026,R),(.026,R))]),flip=True); [m.tube(GR,[(0,R-(R-.05)*np.sin(b),.84-(R-.05)*np.cos(b)),(0,R+(R-.05)*np.sin(b),.84+(R-.05)*np.cos(b))],.018,4,tint=(1.1,.95,.74)) for b in(.3,1.35,2.4)]; m.tube(GR,[(-.14,R,.84),(.14,R,.84)],.035,6); m.back() if fine else None
        [m.tube(GR,[(s*.12,.25,.88),(s*.27,.42,.1),(s*.33,.52,-.95)],[.03,.032,.022],6 if m.near else 4,tint=(1.15,1,.78)) for s in(-1,1)]; [m.tube(GR,[(s*.29,.44,-.35),(s*.31,0,-.42)],.022,4) for s in(-1,1)]
        [board(m,GR,(-.27,.43+.02*i*0,-.42+.18*i),(.27,.43,-.42+.18*i),.175,.022,rng) for i in range(6)]; [board(m,GR,(s*.30,.56,-.50),(s*.27,.52,.58),.20,.02,rng,up=(1,.2,0)) for s in(-1,1)]; board(m,GR,(-.27,.60,.60),(.27,.60,.60),.26,.02,rng,up=(0,0,1))
        if v in(0,4): heapof(m,-.27,.27,-.46,.57,.47,.26,rng,'sand' if v==0 else 'earth',(1.05,.93,.76) if v==0 else (1.0,.80,.58),.05)
        if v==1: [lump(m,PF,(rng.uniform(-.16,.16),.55+.15*(i//5),-.3+.19*(i%5)),.12,rng,np.ones(3)*rng.uniform(.8,1.2),(1.1,.8,1),.28,7,2) for i in range(8)]
        if v==2: [cabbage(m,rng.uniform(-.15,.15),.56+.15*(i//7),-.30+.115*(i%7),.11,rng) for i in range(13)]
        if v==3: [lump(m,CL,(rng.uniform(-.1,.1),.58+.12*(i//4),-.25+.2*(i%4)),.19,rng,np.array(COL[i%6]),(1.2,.6,1),.22,9 if m.near else 6) for i in range(7)]
    return f
# ---------------------------------------------------------------- the old market
ROOF=[(3.2,2.5,0,None,0),(2.8,2.2,1,None,0),(3.4,2.7,0,None,1),(2.6,2.3,2,None,2),      # width, depth, cloth, stripe, form: 0 falls to the front, 1 two falls from a ridge, 2 a slack sheet on four poles
      (3.1,2.5,3,None,0),(2.9,2.4,4,None,0),(3.3,2.6,5,None,1),(2.7,2.3,6,None,0),(3.2,2.5,7,(8,.46,.5),0),(3.0,2.6,7,(9,.40,.45),1),(2.8,2.3,2,(10,.60,.35),0),(3.4,2.5,0,(8,.72,.28),2),(2.6,2.2,10,None,2),(3.0,2.4,9,None,1)]
CC=[(1.05,.97,.82),(.94,.82,.62),(1.02,.92,.72),(.74,.20,.12),(.20,.33,.56),(.90,.62,.18),(.26,.43,.22),(1.06,1.0,.86),(.74,.18,.11),(.20,.31,.54),(.60,.36,.20)]
def mroof(v):
    def f(m):
        rng=R_(8100+v); W,D,c,st,form=ROOF[v]; c=np.array(CC[c]); st=(CC[st[0]],st[1],st[2]) if st else None; hb=rng.uniform(2.45,2.95) if form<2 else rng.uniform(2.3,2.7); hf=hb-rng.uniform(.35,.65); cord=lambda a,b: m.tube(RO,[a,(np.array(a)+b)/2-[0,.03,0],b],.007,3)
        def post(x,z,h): pole(m,[(x+rng.normal(0,.06),-.02,z+rng.normal(0,.04)),(x+rng.normal(0,.04),h+rng.uniform(.04,.28),z)],.038,.03,int(rng.integers(99)))
        if form==1:
            zr=-.25; h1=hb+.15
            for z,y,fl in((D/2-.1,hf,.30),(-D/2-.1,hf+.1,.16)): awning(m,-W/2,W/2,z,y,zr,h1,rng,c,sag=.14,flap=fl,worn=True,stripe=st) if z>zr else _back(m,-W/2,W/2,z,y,zr,h1,rng,c,fl,st)
            m.tube(GR,[(-W/2-.2,h1-.03,zr),(0,h1-.06,zr),(W/2+.2,h1-.02,zr)],.03,5)
            for s in(-1,1): post(s*W/2,zr,h1); post(s*W/2,D/2-.1,hf); post(s*W/2,-D/2-.1,hf+.1)
        else:
            z0,z1=D/2-.05,-D/2; awning(m,-W/2,W/2,z0,hf if form==0 else hb-.12,z1,hb,rng,c,sag=.2,flap=rng.uniform(.2,.48) if form==0 else .08,worn=True,stripe=st)
            for s in(-1,1): post(s*W/2,z1,hb); post(s*W/2,z0,hf if form==0 else hb-.12)
            [m.tube(GR,[(-W/2-.15,h,z),(0,h-.03,z),(W/2+.15,h+.02,z)],.024,5) for z,h in(((z0,hf-.02),(z1,hb-.02)) if form==0 else ())]
            if form==2: [cord((s*W/2,hb-.1,z),np.array((s*(W/2+.35),hb-1.9,z*1.25))) for s in(-1,1) for z in(z0,z1)]
    return f
def _back(m,x0,x1,z0,y0,z1,y1,rng,c,fl,st):
    with m.push(RY(pi)): awning(m,-x1,-x0,-z0,y0,-z1,y1,rng,c,sag=.14,flap=fl,worn=True,stripe=st)
def oldclothes(v):
    """the second-hand dealers: gowns and hose over a rail, a heap on a board, hats and a pair of boots [G]"""
    def f(m):
        rng=R_(8200+v); W=[2.3,1.9][v]; P=[MADDER,WOAD,GREEN,WALNUT,BLACK,(.70,.55,.36),CRIMSON,(.52,.30,.44),(1.0,.93,.80),WELD]; [pole(m,[(s*W/2,-.02,.0),(s*W/2+.03*s,2.05,.02)],.03,.02,v+7+s) for s in(-1,1)]; m.tube(GR,[(-W/2-.15,1.98,.02),(0,1.95,.02),(W/2+.15,1.99,.02)],.024,5); x=-W/2+.06; i=v
        while x<W/2-.3: w=rng.uniform(.34,.55); G=over(flat((1.965,.02)),x,w,rng.uniform(.8,1.25),rng.uniform(.5,1.1),rng,d=.075); g,l=folds(finer(G,13 if m.near else 5,int(w*26)+4 if m.near else 6),rng,G[...,1].max(),w*1.3,.04); g=shirt(g) if i%3 else g; m.grid(CL,g,tint=np.ones(g.shape)*l*np.array(P[(i*3+v)%10])*rng.uniform(.8,1.0)); x+=w*rng.uniform(.8,1.0); i+=1
        for i in range(3): board(m,GR,(-W/2,.50,.62+.24*i),(W/2,.50+rng.normal(0,.006),.62+.24*i),.23,.03,rng)
        [m.tube(GR,[(x,.48,.7),(x,0,.62)],.025,4) for x in(-W/2+.2,W/2-.2)]; [m.tube(GR,[(x,.48,1.05),(x,0,1.12)],.025,4) for x in(-W/2+.2,W/2-.2)]
        for i in range(20 if m.near else 9): lump(m,CL,(rng.uniform(-W/2+.25,W/2-.25),.57+.12*rng.random(),rng.uniform(.66,1.06)),rng.uniform(.12,.2),rng,np.array(P[rng.integers(10)])*rng.uniform(.8,1.05),(1.35,.42,1),.25,9 if m.near else 6,4)
        for i in range(4): x=-W/2+.3+.35*i; m.lathe(CL,[(0,0)],3) if 0 else None
        [shoe(m,-W/2+.3+.16*i,0,1.35,rng.normal(0,.3),rng,(.45,.28,.18),.12 if i%2 else 0) for i in range(5)]
    return f
def basketware(v):
    """the basket maker: towers of baskets one in the other, flat sieves and hampers hung on a pole"""
    def f(m):
        rng=R_(8220+v)
        for x,z,r,n in((-.85,.1,.30,5),(-.20,.0,.24,7),(.35,.12,.34,4),(.95,.05,.22,8),(-.5,.62,.26,3),(.65,.68,.20,4)): [basket(m,x+rng.normal(0,.015),.10*i,z,r*rng.uniform(.95,1.03),.30,rng,np.array((1.5,1.2,.75))*rng.uniform(.75,1.15)) for i in range(n if m.near else min(n,3))]
        [pole(m,[(s*1.1,-.02,-.2),(s*1.12,2.1,-.2)],.028,.02,s+4) for s in(-1,1)]; m.tube(GR,[(-1.25,2.02,-.2),(1.25,2.0,-.2)],.024,5)
        for i in range(6):
            x=-.95+.38*i; r=rng.uniform(.15,.2); a=np.linspace(0,2*pi,17 if m.near else 7)
            if i%2: [m.tube(BR,np.c_[x+r*np.sin(a),1.72+r*np.cos(a),np.full(len(a),z)],.010,4,tint=(1.5,1.2,.75)) for z in(-.14,-.06)]; m.add(BR,np.r_[[(x,1.72,-.1)],np.c_[x+r*np.sin(a),1.72+r*np.cos(a),np.full(len(a),-.1)]],[[0,i_+2,i_+1] for i_ in range(len(a)-1)]+[[0,i_+1,i_+2] for i_ in range(len(a)-1)],tint=(1.6,1.35,.95))
            else:
                with m.push(T(x,1.95,-.12),RZ(pi),RY(i)): basket(m,0,0.05,0,r,.26,rng)
    return f
def fishtank(v):
    """a licensed butcher's tank: live tench and eels had to be kept in water, they might not lie out on the stall [G, rule of 1415]"""
    def f(m):
        rng=R_(8240+v); m.box(GR,-.75,0,-.35,.75,.10,.35,tint=.7); [board(m,GR,(-.78,.14+.15*i,s*.36),(.78,.14+.15*i,s*.36),.15,.035,rng,up=(0,0,1),tint=.75) for i in range(4) for s in(-1,1)]; [board(m,GR,(s*.77,.14+.15*i,-.36),(s*.77,.14+.15*i,.36),.15,.035,rng,up=(1,0,0),tint=.75) for i in range(4) for s in(-1,1)]
        m.grid('glass_window',np.array([[(-.75,.58,-.33),(.75,.58,-.33)],[(-.75,.58,.33),(.75,.58,.33)]]),tint=(.22,.26,.20),flip=True)
        for i in range(11 if m.near else 4): x,z,a=rng.uniform(-.6,.6),rng.uniform(-.2,.2),rng.uniform(0,6.28); d=np.array([np.sin(a),0,np.cos(a)]); p=np.array([x,.575,z]); l=rng.uniform(.09,.14); m.tube(PL,[p-d*l,p-d*l*.3+[0,.014,0],p+d*l*.5+[0,.01,0],p+d*l],[.008,.030,.024,.006],6,tint=np.array((.42,.44,.26))*rng.uniform(.7,1.2))
        tub(m,1.15,.05,.22,.38,rng); m.tube(GR,[(.8,.9,-.1),(1.2,.45,.1)],.014,4); coil(m,1.15,.38,.05,.10,2,rng,.01)
    return f
def grain(v):
    """corn measure: open sacks with rolled mouths, the bushel measure and its strickle, a heap on a cloth"""
    def f(m):
        rng=R_(8260+v); C=[(1.25,.92,.48),(1.1,.95,.62),(.95,.70,.38),(.62,.50,.30)]
        for i,(x,z) in enumerate(((-1.0,.1),(-.5,-.05),(.05,.05),(.6,0),(1.1,.1),(-.75,.65))[:5+v%2]):
            r=rng.uniform(.19,.23); h=rng.uniform(.5,.62)
            with m.push(T(x,0,z),RZ(rng.normal(0,.03))): m.lathe(CV,[(0,0),(r*.95,0),(r*1.08,h*.3),(r,h*.85),(r*1.14,h*.97),(r*1.16,h*.88),(r*1.05,h*.80)],14 if m.near else 7,tint=np.array((1,.9,.7))*rng.uniform(.8,1.1)); lump(m,'sand',(0,h*.80,0),r*.98,rng,C[(i+v)%4],(1,.40,1),.03,10 if m.near else 6)
        put(m,np.array([[(x,.012,z) for x in(.0,.9)] for z in(1.25,.55)]),LINEN[2]); lump(m,'sand',(.45,.02,.9),.30,rng,C[v%4],(1,.55,.9),.05,12); tub(m,-.25,.85,.20,.24,rng); lump(m,'sand',(-.25,.22,.85),.18,rng,C[(v+1)%4],(1,.3,1),.03,8); m.tube(GR,[(-.5,.27,.75),(.0,.27,.97)],.018,5)
    return f
def onions(v):
    """onions and garlic laid out in heaps and plaits on a bench, as in the Piazza delle Cipolle [G]"""
    def f(m):
        rng=R_(8280+v); W=2.2; m.box(PF,-W/2,0,-.05,W/2,.44,.42,tint=.95); m.box(PF,-W/2-.05,.44,-.08,W/2+.05,.52,.48,tint=1.08); C=[(1.0,.52,.28),(.72,.20,.22),(1.35,1.28,1.12)]
        for i,x in enumerate(np.linspace(-W/2+.28,W/2-.28,4)):
            for j in range(34 if m.near else 7): r=.24*np.sqrt((j+.5)/34); a=j*2.4; lump(m,PL,(x+r*np.cos(a),.56+.14*(1-r/.24),.20+r*.8*np.sin(a)),.042,rng,np.array(C[(i+v)%3])*rng.uniform(.8,1.15),(1,.88,1),.06,7 if m.near else 4)
        for i in range(6):
            x=-W/2+.2+.36*i; [lump(m,PL,(x+rng.normal(0,.02),.47-.045*j,.50+rng.normal(0,.01)),.036,rng,np.array(C[(i+v+1)%3])*rng.uniform(.85,1.1),(1,.9,1),.06,6 if m.near else 4) for j in range(9 if m.near else 3)]
        for x,z in((-.9,.95),(.2,1.0),(.95,.9)): h=basket(m,x,0,z,.25,.28,rng); fill(m,x,h,z,.22,rng,'onion')
    return f
def tray(v):
    """a pedlar's tray set on its strap and stand: laces, needles, combs, ribbons, little mirrors, spoons"""
    def f(m):
        rng=R_(8300+v); m.box(GR,-.34,.80,-.22,.34,.825,.22,tint=(1.1,.95,.7)); [m.box(GR,a,.80,b,c_,.90,d,tint=(1.2,1,.75)) for a,b,c_,d in((-.36,-.24,.36,-.22),(-.36,.22,.36,.24),(-.36,-.24,-.34,.24),(.34,-.24,.36,.24),(-.01,-.22,.01,.22))]; [m.tube(GR,[(s*.28,.8,q*.16),(-s*.28,0,q*.2)],.014,4) for s in(-1,1) for q in(-1,1)]
        for i in range(26 if m.near else 9): m.box([CL,CL,BR,'bronze_verdigris'][i%4],(x:=rng.uniform(-.31,.26)),.826,(z:=rng.uniform(-.2,.15)),x+.06,.826+rng.uniform(.01,.05),z+.05,tint=np.array(COL[i%6]) if i%4<2 else (1.3,1.1,.8))
        [m.tube(CL,[(-.33+.1*i,.88,.245),(-.33+.1*i+rng.normal(0,.01),.88-rng.uniform(.25,.5),.26)],.008,4,tint=np.array(COL[(i+v)%6])) for i in range(7)]
    return f
MORE=dict(wain=(wain,8),oldcart=(oldcart,5),prop=(prop,1),wheeloff=(wheeloff,2),barrow=(barrow,5),mroof=(mroof,len(ROOF)),oldclothes=(oldclothes,2),basketware=(basketware,2),fishtank=(fishtank,1),grain=(grain,2),onions=(onions,2),tray=(tray,2))
wares.V.update(MORE); wares.PARTS.update({(f'{k}.{i}'):f(i) for k,(f,n) in MORE.items() for i in range(n)})
