"""What stood, hung and lay in the streets on a working Monday in April 1505 (docs/STREET_LIFE.md). Several versions of every thing, built like goods.py.
Frame: x along the wall, y up, z away from the wall. Things on the ground have their origin at the foot of the wall, hung things at the point where they are fixed.
Animals are not here (tools/people). python3 wares.py [name ...]  writes data/florence/landmarks/street/<name>.glb and _far.glb; street_pack.mjs packs them."""
from goods import *
from linens import over,put,tone
from shapely.geometry import Polygon,Point,LineString,box as B_
from shapely.ops import unary_union as U
from shapely import affinity as AF
CD='cured'; MJ='majolica'; TC='terracotta'; CV='cloth_canvas'; FE='iron'; RO='rope'; LE='wood_shutter_brown'
MADDER=(.78,.17,.095); WOAD=(.15,.29,.58); CRIMSON=(.56,.045,.11); import goods; goods.MADDER,goods.WOAD=MADDER,WOAD      # new cloth, not faded: this is what the buyers come for
WELD=(.96,.68,.13); WALNUT=(.34,.22,.14); GREEN=(.19,.45,.17); BLACK=(.13,.12,.12); DYE=[MADDER,WOAD,WELD,WALNUT,GREEN,BLACK,*WOOL,*LINEN,CRIMSON]
SEEN=[]      # hues of the cloths of this part so far, one beside the other
R0_=R_
def R_(s): SEEN.clear(); return R0_(s)
def hue_(c):
    """r red, g green, w white, - any other"""
    r,g,b=c[:3]; return 'r' if r>.3 and r>2.2*g and r>2.2*b else 'g' if g>1.5*r and g>1.5*b else 'w' if min(r,g,b)>.68*max(r,g,b) and max(r,g,b)>.7 else '-'
def noflag(seen,c,others):
    """green, white and red never hang side by side in that order or its reverse: today it would read as a flag. seen: hues of this rail so far"""
    for q in [c,*others]:
        if (''.join(seen[-2:])+hue_(q)) not in('gwr','rwg'): seen.append(hue_(q)); return q
def hash_(s): return int(sum(ord(c)*31**i for i,c in enumerate(s))%9973)
def flat(a): return lambda q:(np.full(np.shape(q),a[0]),np.full(np.shape(q),a[1]))
def tab(m,W,rng,y=.80,d=.56,z0=.10,legs=True):
    """the shutter let down as a table: three boards on two legs or chains"""
    dd=d/3
    for i in range(3): z=z0+dd*(i+.5); board(m,GR,(-W/2+rng.normal(0,.015),y-.02,z),(W/2+rng.normal(0,.015),y-.02+rng.normal(0,.004),z),dd-.006,.034,rng,tint=(1.05,.92,.75))
    for s in(-1,1):
        x=s*(W/2-.16); m.tube(GR,[(x,y-.055,z0+.02),(x,y-.055,z0+d-.02)],.026,5)
        if legs: m.tube(GR,[(x,y-.04,z0+d-.08),(x+rng.normal(0,.05),0,z0+d+rng.uniform(-.06,.10))],.030,6 if m.near else 4); m.tube(GR,[(x,y-.04,z0+.05),(x+rng.normal(0,.03),0,z0+.02)],.030,6 if m.near else 4)
        else: m.tube(FE,[(x,y,z0+d-.04),(x,y+.75,.02)],.008,4)
    return y
def shoe(m,x,y,z,a,rng,c,hi=0.):
    with m.push(T(x,y,z),RY(a)): lump(m,LE,(0,.035,.03),.048,rng,c,(.86,.72,2.3),.05,8); m.tube(LE,[(0,.04,-.05),(0,.08+hi*.5,-.055),(0,.09+hi,-.05)],[.040,.040,.045],8 if m.near else 4,tint=c)
def skein(m,x,y,z,l,c,rng,r=.045):
    """hank of yarn over a bar: a flat twisted loop"""
    k=rng.uniform(0,6)
    for s in((-1,1) if m.near else (0,)): t=np.linspace(0,1,7 if m.near else 3); m.tube(RO,np.c_[x+.02*np.sin(t*5+k),y+.02-l*t,z+s*.030+.012*np.sin(t*7+k)],r*np.interp(t,[0,.1,.6,1],[.55,1,1.1,.45]),7 if m.near else 4,tint=np.array(c)*rng.uniform(.85,1.1)*1.5)
def stack(m,x,y,z,rng,n=5,w=.42,d=.34):
    """folded lengths of cloth, one on the other"""
    for i in range(n):
        c=np.array(noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]))*rng.uniform(.85,1.1); h=rng.uniform(.045,.075); W=w*rng.uniform(.86,1.05)/2; D_=d*rng.uniform(.9,1.05)/2
        with m.push(T(x+rng.normal(0,.012),y,z),RY(rng.normal(0,.05))):
            p=[(W*u,h*v) for u,v in((-1,0),(-1,.5),(-.97,1),(.97,1),(1,.5),(1,0))]; G=np.array([[(px,py+.004*np.sin(px*20+i),zz) for px,py in p] for zz in(D_,-D_)]); m.grid(CL,G,tint=c,smooth=False); m.poly(CL,Polygon(p),z=D_,tint=c*.9); m.poly(CL,Polygon(p),z=-D_,tint=c*.8,flip=True)
            if m.near: [m.tube(CL,[(-W,h*q,D_+.003),(W,h*q,D_+.003)],h*.17,4,tint=c*.78) for q in(.25,.72)]
        y+=h
    return y
def jar(m,x,y,z,h,rng,mat=TC,c=(1,.8,.62),fat=.36,n=18,lid=None,handles=0):
    r=h*fat; n=n if m.near else 7
    with m.push(T(x,y,z),RY(rng.uniform(0,6)),RZ(rng.normal(0,.01))):
        m.lathe(mat,[(0,0),(r*.52,0),(r*.58,h*.03),(r*.95,h*.34),(r,h*.52),(r*.86,h*.72),(r*.50,h*.86),(r*.46,h*.90),(r*.60,h*.97),(r*.60,h),(r*.50,h*.99),(r*.42,h*.88),(0,h*.80)],n,tint=np.array(c)*rng.uniform(.82,1.12))
        if lid=='cloth': m.lathe(CV,[(r*.68,h*.91),(r*.64,h*.99),(r*.56,h*1.03),(0,h*1.05)],n,tint=(1.1,1,.82)); m.tube(RO,[(r*.60*np.sin(a),h*.945,r*.60*np.cos(a)) for a in np.linspace(0,2*pi,13)],.006,4)
        for k in range(handles): a=k*pi; t=np.linspace(0,pi,8 if m.near else 4); q=r*.62+np.sin(t)*r*.46; m.tube(mat,np.c_[q*np.cos(a),h*(.56+.36*(1-np.cos(t))/2),q*np.sin(a)],r*.085,6 if m.near else 4,tint=np.array(c)*.95)
def flask(m,x,y,z,rng,h=.27):
    """glass flask in a rush cover, a wisp of straw as stopper"""
    r=h*.34
    with m.push(T(x,y,z)): m.lathe(RO,[(0,0),(r*.8,0),(r,h*.16),(r*.98,h*.34),(r*.55,h*.55)],11 if m.near else 6,tint=(1.15,.95,.62)); m.lathe('glass_dark',[(r*.55,h*.55),(r*.26,h*.72),(r*.22,h*.95),(r*.27,h)],9 if m.near else 5,tint=(.6,1.0,.55)); m.tube(RO,[(0,h*.98,0),(.01,h*1.15,.01)],[.012,.02],5,tint=(1.3,1.1,.7))
def ham(m,x,y,z,rng,l=.52):
    t=np.linspace(0,1,10 if m.near else 4); m.tube(CD,np.c_[x+.05*np.sin(t*2.5),y-l*t,np.full(len(t),z)],l*np.interp(t,[0,.12,.35,.7,.93,1],[.035,.05,.10,.17,.12,.02]),11 if m.near else 5,tint=np.array((1,.9,.8))*rng.uniform(.75,1.15)); m.tube(RO,[(x,y+.05,z),(x,y-.03,z)],.005,4)
def sausage(m,x,y,z,rng,n=6):
    for i in range(n if m.near else 1): t=np.linspace(-1,1,7 if m.near else 4); L=.17 if m.near else .35; m.tube(CD,np.c_[x+np.full(len(t),.02*np.sin(i*2.1)),y-.10-i*.085+.05*t*t,z+t*L*.42],.019,7 if m.near else 4,tint=(.95,.62,.5))
def fowl(m,x,y,z,rng):
    """plucked or feathered, hung by the feet"""
    c=[(1.25,1.02,.80),(.55,.40,.28),(.9,.86,.78)][rng.integers(3)]; [m.tube(PL,[(x+s*.015,y,z),(x+s*.02,y-.14,z)],.008,4,tint=(.9,.7,.3)) for s in(-1,1)]; lump(m,PL,(x,y-.25,z),.085,rng,c,(1,1.55,.95),.06); m.tube(PL,[(x,y-.36,z),(x+.015,y-.47,z+.01),(x+.01,y-.53,z+.03)],[.030,.018,.020],6,tint=c); lump(m,PL,(x+.01,y-.545,z+.03),.022,rng,(.8,.15,.1),(.5,1,1))
# ------------------------------------------------------------------------------ shop signs: figures cut out of board
C_=lambda x,y,r: Point(x,y).buffer(r,12)
def star(k=8,r=1.,q=.45): a=np.arange(2*k)*pi/k+pi/2; R=np.where(np.arange(2*k)%2,q*r,r); return Polygon(np.c_[R*np.cos(a),R*np.sin(a)])
def limb(pts,w0,w1=None): w1=w1 or w0; n=len(pts)-1; return U([LineString([pts[i],pts[i+1]]).buffer(w0+(w1-w0)*(i+.5)/n,6) for i in range(n)])
LEGS=[[(-.55,0),(-.62,-.35),(-.55,-.78)],[(-.40,0),(-.36,-.38),(-.44,-.78)],[(.30,0),(.26,-.40),(.22,-.78)],[(.42,0),(.60,-.22),(.52,-.50)]]
def beast_(neck,head,tail,horn=()): return U([limb([(-.5,.05),(-.1,0),(.35,.05)],.20,.17),limb(neck,.15,.09),limb(head,.10,.06),limb(tail,.035,.03),*[limb(l,.075,.04) for l in LEGS],*[limb(h_,.03,.012) for h_ in horn]])
SIGNS=dict(star=(star(8,.95,.42),(.95,.72,.16),(.10,.16,.34)),      # the Stars, Landucci's shop
    king=(U([B_(-.75,-.55,.75,-.15),Polygon([(-.75,-.2),(-.95,.65),(-.42,.15),(0,.85),(.42,.15),(.95,.65),(.75,-.2)]),C_(-.95,.68,.1),C_(0,.9,.11),C_(.95,.68,.1)]),(.95,.70,.15),(.42,.07,.05)),      # the King, Mercato Vecchio: his crown
    hen=(U([limb([(-.45,.0),(.1,-.12),(.35,.05)],.36,.25),limb([(.35,.1),(.5,.45),(.55,.62)],.16,.11),Polygon([(.62,.70),(.88,.60),(.62,.52)]),limb([(-.55,.1),(-.85,.55)],.18,.10),C_(.50,.80,.07),C_(.60,.79,.07),limb([(-.1,-.4),(-.1,-.85),(.1,-.88)],.035),limb([(.12,-.4),(.14,-.85),(.34,-.88)],.035)]),(.92,.86,.72),(.24,.28,.14)),
    boot=(U([limb([(-.25,.85),(-.22,.1),(-.18,-.45)],.27,.22),limb([(-.2,-.55),(.3,-.62),(.72,-.66)],.20,.11),B_(-.42,-.82,-.12,-.6)]),(.16,.11,.08),(.80,.70,.50)),
    shears=(U([limb([(-.5,-.55),(.35,.85)],.10,.03),limb([(.5,-.55),(-.35,.85)],.10,.03),C_(-.55,-.68,.24).difference(C_(-.55,-.68,.12)),C_(.55,-.68,.24).difference(C_(.55,-.68,.12))]),(.62,.62,.60),(.42,.10,.07)),
    key=(U([C_(0,.58,.32).difference(C_(0,.58,.17)),B_(-.08,-.9,.08,.3),B_(0,-.85,.4,-.68),B_(0,-.58,.32,-.44)]),(.95,.72,.20),(.10,.11,.10)),
    fish=(U([AF.scale(C_(.08,0,1),.62,.30),Polygon([(-.42,0),(-.92,.36),(-.78,0),(-.92,-.36)]),Polygon([(-.1,.25),(.1,.5),(.25,.25)])]),(.80,.84,.84),(.10,.22,.28)),
    mortar=(U([Polygon([(-.55,.35),(-.38,-.45),(-.55,-.75),(.55,-.75),(.38,-.45),(.55,.35)]),limb([(-.05,.3),(.45,.92)],.08,.11)]),(.85,.62,.18),(.14,.26,.18)),
    moon=(C_(0,0,.8).difference(C_(.38,.14,.68)),(.95,.84,.45),(.08,.12,.24)),
    lion=(beast_([(.3,.1),(.5,.38)],[(.55,.48),(.82,.42)],[(-.6,.1),(-.85,.35),(-.7,.7),(-.92,.85)]).union(C_(.52,.42,.30)),(.90,.60,.14),(.36,.08,.06)),
    stag=(beast_([(.35,.15),(.55,.5)],[(.58,.58),(.85,.50)],[(-.62,.1),(-.72,-.05)],[[(.55,.65),(.35,1.0),(.48,1.25)],[(.60,.65),(.72,1.0),(.58,1.25)],[(.42,.9),(.2,1.0)],[(.69,.9),(.92,1.05)]]),(.62,.36,.16),(.84,.78,.58)),
    unicorn=(beast_([(.35,.15),(.58,.55)],[(.62,.62),(.90,.44)],[(-.6,.1),(-.82,-.1),(-.78,-.45)],[[(.72,.68),(1.12,1.15)]]),(.95,.93,.86),(.12,.20,.36)),
    wolf=(beast_([(.35,.1),(.58,.22)],[(.62,.26),(.98,.16)],[(-.6,.05),(-.88,-.2),(-.95,-.45)],[[(.58,.36),(.56,.52)]]),(.38,.36,.33),(.86,.78,.56)),
    camel=(beast_([(.35,0),(.60,-.05),(.72,.45)],[(.72,.52),(.98,.48)],[(-.6,.05),(-.72,-.3)]).union(C_(-.1,.22,.20)),(.76,.55,.28),(.14,.26,.18)))
def geoms(g): return [q for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and not q.is_empty]
def sign(name):
    def f(m):
        """board on an iron arm, the figure cut out and laid on; both faces"""
        rng=R_(sum(map(ord,name))); g,fc,bc=SIGNS[name]; w,h=.50*rng.uniform(.9,1.1),.60*rng.uniform(.92,1.08); ax=.62
        m.tube(FE,[(0,0,0),(0,.02,.45),(0,.015,ax+w/2+.04)],.013,6 if m.near else 4); m.tube(FE,[(0,-.34,0),(0,-.25,.10),(0,-.03,.30)],.010,5)
        if m.near: a=np.linspace(0,2.6*pi,17); q=.075*(1-a/(3.4*pi)); m.tube(FE,np.c_[0*a,-.10-q*np.cos(a),.13+q*np.sin(a)],.007,4); [m.tube(FE,[(0,.015,ax+s*w*.36),(.004,-.05,ax+s*w*.36),(0,-.085,ax+s*w*.36)],.007,4) for s in(-1,1)]
        ye=-.08-h/2; W=rng.normal(0,.012); shape=[B_(-w/2,-h/2,w/2,h/2),Polygon([(-w/2,h/2),(-w/2,-h*.18),(-w*.28,-h*.42),(0,-h/2),(w*.28,-h*.42),(w/2,-h*.18),(w/2,h/2)])][rng.integers(2)]
        for s in(-1,1):
            with m.push(T(0,ye,ax),RZ(W),RY(s*pi/2)):
                m.extrude(DK,shape,-.002,.014,tint=(.9,.75,.6)); m.extrude(PL,shape.buffer(-.022),.014,.0155,tint=np.array(bc)*1.9); sc_=min(w,h)*.42; b=g.bounds; k=AF.scale(AF.translate(g,-(b[0]+b[2])/2,-(b[1]+b[3])/2),sc_*s,sc_,origin=(0,0))
                for q in geoms(k): m.extrude(PL,q.simplify(.002 if m.near else .02),.0155,.026 if m.near else .018,tint=np.array(fc)*1.9)
    return f
def tinflag(v):
    """the apothecaries' little metal flag"""
    def f(m): m.tube(FE,[(0,0,0),(0,.05,.40),(0,.10,.62)],.010,5); c=[(.95,.80,.45),(.75,.16,.11),(.16,.28,.42)][v%3]; x=np.linspace(0,1,9 if m.near else 3); G=np.array([np.c_[.018*np.sin(x*4+v),.08+t*(.24-.10*x)+.07*x,.24+x*.40] for t in(0,.5,1)]); m.grid(PL,G,tint=np.array(c)*1.6); m.grid(PL,G,tint=np.array(c)*1.4,flip=True)
    return f
# ------------------------------------------------------------------------------ the goods of a trade: on the let-down shutter and about it (t_), on a pole at the lintel (h_)
LEATHER=[(.55,.38,.26),(.30,.22,.17),(.75,.55,.36),(.50,.14,.10),(.18,.16,.15)]
def roll(m,x,y,z0,z1,r,c):
    t=np.linspace(0,2*pi*1.6,22 if m.near else 7); q=r*(1+t*.05); G=np.array([np.c_[x+q*np.sin(t),y+q*np.cos(t),np.full(len(t),z)] for z in(z0,z1)]); m.grid(LE,G,tint=c); m.grid(LE,G,tint=c*.85,flip=True)
def stool(m,x,y,z,rng,turn=False):
    with m.push(T(x,y+(.42 if turn else 0),z),RY(rng.uniform(0,3)),RX(pi if turn else 0)):
        m.lathe(GR,[(0,.385),(.155,.385),(.16,.395),(.16,.415),(.15,.425),(0,.425)],13 if m.near else 6,tint=(1.15,.98,.76)); [m.tube(GR,[(.10*np.sin(a),.39,.10*np.cos(a)),(.17*np.sin(a),0,.17*np.cos(a))],[.016,.019],6 if m.near else 3,tint=(1.05,.9,.7)) for a in(0.3,2.4,4.5)]
def saddle(m,x,y,z,rng):
    a=np.linspace(-1,1,13 if m.near else 5); zs=np.linspace(-.24,.24,9 if m.near else 4); c=np.array([(.75,.48,.30),(.42,.27,.18),(.55,.16,.11)][rng.integers(3)])*1.4; G=np.array([np.c_[x+.25*np.sin(a*1.55),y+.10+.20*np.cos(a*1.55)+.10*np.exp(-((abs(q)-.24)/.05)**2)*np.exp(-(a/.35)**2),np.full(len(a),z+q)] for q in zs]); m.grid(LE,G,tint=c,flip=True); m.grid(LE,G-[0,.012,0],tint=c*.6)
def bowl(m,x,y,z,r,mat=GR,c=(1.3,1.05,.7),h=.55): 
    with m.push(T(x,y,z)): m.lathe(mat,[(0,0),(r*.5,0),(r,r*h),(r*.94,r*h),(r*.45,.014),(0,.012)],14 if m.near else 6,tint=c)
def trade(kind,v):
    def f(m):
        rng=R_(1100+hash_(kind)+v*7); W=[1.55,1.95,1.75,1.35][v%4]*rng.uniform(.95,1.05); y=tab(m,W,rng,y=.78+rng.uniform(-.05,.06),legs=rng.random()<.7); xs=np.arange(-W/2+.24,W/2-.15,.43); z=.38; X=(1 if v%2 else -1)*(W/2+.34); N=m.near
        if kind=='greens':
            veg=['cabbage','onion','garlic','bean','nut','lemon']; rng.shuffle(veg)
            for i,x in enumerate(xs): h=basket(m,x,y,z+rng.normal(0,.03),.20,.14,rng); fill(m,x,h,z,.175,rng,veg[i%6])
            [leafy(m,x,y+.04,.60,.15,rng,[(.34,.55,.20),(.26,.45,.20),(.46,.60,.22)][rng.integers(3)]) for x in np.arange(-W/2+.15,W/2-.1,.26)]; h=basket(m,X,0,.42,.27,.36,rng); fill(m,X,h,.42,.24,rng,veg[3]); [lump(m,PL,(X+rng.normal(0,.12),.10,.80+rng.normal(0,.05)),.11,rng,(.45,.60,.34),(1,.85,1),.12) for _ in range(3 if v%2 else 0)]
        elif kind=='bread':
            for x in np.arange(-W/2+.14,W/2-.05,.235): [lump(m,PL,(x+rng.normal(0,.01),y+.05,zz+rng.normal(0,.012)),.115,rng,np.array((.92,.56,.28))*rng.uniform(.72,1.12),(1,.46,1),.05) for zz in(.22,.45)]; lump(m,PL,(x+.11,y+.125,.33),.11,rng,np.array((.92,.54,.26))*rng.uniform(.72,1.12),(1.05,.46,1),.05) if rng.random()<.6 else None
            h=basket(m,X,0,.40,.28,.50,rng); fill(m,X,h,.40,.25,rng,'bread'); board(m,GR,(-X,0,.30),(-X+.06,1.95,.06),.20,.022,rng,up=(0,0,1))
        elif kind=='shoes':
            for i,x in enumerate(np.arange(-W/2+.12,W/2-.08,.155)): c=np.array(LEATHER[rng.integers(5)])*1.5; [shoe(m,x+s*.033,y,(.52 if i%2 else .24)+rng.normal(0,.01),rng.normal(0,.12),rng,c,.05 if i%3 else .18) for s in(-1,1)]
            for i in range(3): roll(m,X+(i-1)*.14*(i<2),.07+(i==2)*.11,.18,.18+rng.uniform(.4,.7),.06,np.array((1.2,.85,.55))*rng.uniform(.7,1.1))
            stool(m,-X,0,.55,rng)
        elif kind=='pots': pots(m,-W/2+.05,W/2-.05,.14,.62,y,rng); pots(m,-W/2-.5,W/2+.45,.74,1.05,0,rng); jar(m,X,0,.30,rng.uniform(.55,.75),rng,handles=2)
        elif kind=='cheese':
            for x in np.arange(-W/2+.15,W/2-.25,.245):
                for j in range(rng.integers(1,5)):
                    with m.push(T(x+rng.normal(0,.01),y+.082*j,.25)): r=rng.uniform(.095,.115); m.lathe(PL,[(0,0),(r*.9,0),(r,.02),(r,.06),(r*.92,.080),(0,.082)],15 if N else 7,tint=np.array((1.25,1.0,.60))*rng.uniform(.7,1.12))
            [lump(m,PL,(x,y+.055,.52),.058,rng,(1.25,1.10,.80),(1,1.1,1),.05) for x in np.arange(-W/2+.1,W/2-.5,.135)]; h=basket(m,W/2-.22,y,.44,.18,.13,rng); fill(m,W/2-.22,h,.44,.155,rng,'egg')
            with m.push(T(X,0,.36)): cask(m,.62,.25,rng)
        elif kind=='cloth':
            for x in np.arange(-W/2+.25,W/2-.1,.48): stack(m,x,y,.37,rng,rng.integers(3,8))
            G=over(flat((y+.012,.67)),.0 if v%2 else -.4,.62,.58,0,rng,d=.07,gather=.97); put(m,thin(G,N),np.array(DYE[rng.integers(6)]))
            for i in range(4): a=X+(i-1.5)*.13; m.tube(CL,[(a,0,.36+rng.normal(0,.03)),(a+rng.normal(0,.05),1.02+rng.uniform(-.1,.15),.12)],.062,9 if N else 5,tint=np.array(noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]))*rng.uniform(.9,1.1),caps=True)
        elif kind=='wool':
            for x in xs: h=basket(m,x,y,.38,.21,.17,rng); lump(m,CL,(x,h+.05,.38),.18,rng,np.array(LINEN[rng.integers(3)])*rng.uniform(.85,1.05),(1,.75,1),.22,10,4)
            sack(m,X,0,.40,rng,.85,(.86,.78,.62)); [skein(m,x,y+.02,.69,.42,noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]),rng) for x in np.arange(-W/2+.1,W/2,.13)]; lump(m,CL,(-X,.20,.42),.25,rng,(1.02,.95,.80),(1.1,.8,1),.25,11,4)
        elif kind=='iron':
            for i in range(9 if N else 4):
                r=rng.uniform(.06,.13)
                with m.push(T(rng.uniform(-W/2+.15,W/2-.15),y,rng.uniform(.2,.58)),RY(rng.uniform(0,6)),RZ(0 if rng.random()<.6 else 1.35)): m.lathe(FE,[(0,0),(r*.7,.0),(r,r*.5),(r*.95,r*1.1),(r*1.05,r*1.2),(r*.93,r*1.15),(r*.9,r*.5),(0,r*.15)],13 if N else 6,tint=(1.0,.85,.72)); m.tube(FE,[(r,r,0),(r+.12,r*1.1,0),(r+.24,r*1.15,0)],.008,4)
            for i in range(7 if N else 0): a=rng.uniform(0,6); t=np.linspace(.5,2*pi-.5,12); p=(rng.uniform(-W/2+.1,W/2-.1),y+.006,rng.uniform(.2,.6)); m.tube(FE,np.c_[p[0]+.055*np.sin(t+a),np.full(12,p[1]),p[2]+.065*np.cos(t+a)],.009,4,tint=(1.3,.9,.7))
            [m.tube(FE,[(X+i*.06-.1,0,.34),(X+i*.05-.1+rng.normal(0,.05),rng.uniform(1.0,1.5),.05)],.011,5,tint=(1.4,.85,.6)) for i in range(5)]; a=np.linspace(0,2*pi,20 if N else 8)
            for i in range(3): R=.30-.04*i; m.tube(FE,np.c_[-X+R*np.sin(a),R+R*np.cos(a)*.985,.13+.05*i-.03*(1-np.cos(a))],.012,5,tint=(1.3,.9,.7))
        elif kind=='spices':
            for i,x in enumerate(np.arange(-W/2+.12,W/2-.06,.17)):
                if i%3==1: flask(m,x,y,.27,rng,.26)
                else: jar(m,x,y,.27,rng.uniform(.19,.26),rng,MJ,[(1.15,1.12,1.02),(.55,.68,1.05),(1.1,.95,.55)][rng.integers(3)],.30,14,'cloth' if rng.random()<.6 else None,2 if rng.random()<.4 else 0)
            for x in np.arange(-W/2+.2,W/2-.1,.31): bowl(m,x,y,.52,.09); lump(m,PL,(x,y+.035,.52),.074,rng,[(.85,.45,.12),(.55,.20,.10),(.35,.25,.15),(1.3,1.25,1.1),(.95,.75,.20)][rng.integers(5)],(1,.45,1),.08)
            sack(m,X,0,.38,rng,.55); m.tube(FE,[(.1,y,.36),(.1,y+.34,.36)],.007,4); m.tube(FE,[(-.06,y+.33,.36),(.1,y+.345,.36),(.26,y+.335,.36)],.005,4)
            for s in(-1,1): bowl(m,.1+s*.16,y+.12,.36,.06,'gold',(.8,.7,.6),.35); [m.tube(RO,[(.1+s*.16+.055*np.sin(b),y+.142,.36+.055*np.cos(b)),(.1+s*.16,y+.33,.36)],.002,3) for b in(0,2.1,4.2)]
        elif kind=='leather':
            saddle(m,-.35,y,.38,rng)
            for i in range(6 if N else 2): x=-W/2+.95+.16*i; lump(m,LE,(x,y+.055,.40+rng.normal(0,.05)),.062,rng,np.array(LEATHER[rng.integers(5)])*1.5,(1,.9,.55),.05,8); m.tube(RO,[(x-.03,y+.10,.40),(x,y+.13,.40),(x+.03,y+.10,.40)],.005,4)
            [m.tube(LE,[(X+.03*i-.1,1.5,.03),(X+.04*i-.12,.9,.07),(X+.035*i-.1,.25+rng.uniform(-.1,.1),.10)],.011,4,tint=np.array((.9,.6,.4))*rng.uniform(.6,1.3)) for i in range(7)]; m.tube(GR,[(X-.18,1.5,.03),(X+.18,1.5,.03)],.02,5)
        elif kind=='baskets':
            for i,x in enumerate(xs): [basket(m,x+rng.normal(0,.012),y+.07*j,.37,.19-.01*(i%2),.14,rng) for j in range(rng.integers(1,5))]
            for x,n in((X,4),(-X,2)): [basket(m,x+rng.normal(0,.02),.10*j,.38,.27,.38,rng) for j in range(n)]
        elif kind=='wine':
            for x in np.arange(-W/2+.12,W/2-.1,.165): flask(m,x,y,rng.uniform(.25,.5),rng,rng.uniform(.25,.33))
            for x,yy,zz,h,r in((-.1,y,.34,.34,.13),(X,0,.38,.72,.26),(-X,0,.42,.72,.26)):
                with m.push(T(x,yy,zz)): cask(m,h,r,rng)
            jar(m,X,.72,.38,.28,rng,handles=1)
        elif kind=='wood':      # turner and carpenter: bowls, stools, boards
            for x in np.arange(-W/2+.18,W/2-.1,.26): r=rng.uniform(.08,.12); [bowl(m,x+rng.normal(0,.01),y+.028*j,.30,r,c=np.array((1.6,1.3,.9))*rng.uniform(.8,1.1)) for j in range(rng.integers(1,5))]
            stool(m,X,0,.40,rng); stool(m,X+.05,.42,.40,rng,True); [board(m,GR,(-X+.05*i-.1,0,.34+.02*i),(-X+.06*i-.1,rng.uniform(1.7,2.4),.05+.02*i),.16,.022,rng,up=(0,0,1),tint=(1.45,1.2,.85)) for i in range(3)]
        elif kind=='candles':
            for x in np.arange(-W/2+.15,W/2-.1,.22): [m.tube(PL,[(x+.024*(i%5)-.05,y+.014+.024*(i//5),.20),(x+.024*(i%5)-.05,y+.014+.024*(i//5),.52)],.011,6 if N else 3,tint=(1.35,1.22,.85),caps=True) for i in range(rng.integers(5,15) if N else 3)]
            for i in range(3): coil(m,X,.04+.12*i,.38,.20-.02*i,4,rng,.016)
    return f
def lintel(kind,v):
    def f(m):
        rng=R_(1400+hash_(kind)+v*5); W=[1.5,1.7,1.35][v%3]; z=.17; N=m.near; m.tube(GR,[(-W/2-.06,0,.16),(0,-.02,.17),(W/2+.06,.0,.16)],.020,5); [m.tube(FE,[(s*(W/2-.05),.10,0),(s*(W/2-.05),.03,.16)],.008,4) for s in(-1,1)]; x=-W/2+.10
        while x<W/2-.05:
            st=.20
            if kind=='ham':
                if rng.random()<.55: ham(m,x,-.03,z,rng,rng.uniform(.42,.58)); st=.24
                else: sausage(m,x,-.02,z,rng,rng.integers(3,7)); st=.13
            elif kind=='fowl': fowl(m,x,-.01,z,rng)
            elif kind=='garlic': m.tube(RO,[(x,0,z),(x,-.62,z)],.008,3); c=(1.3,1.22,1.08) if rng.random()<.5 else (.95,.55,.32); [lump(m,PL,(x+rng.normal(0,.028),-.10-.036*i,z+rng.normal(0,.028)),.034,rng,c,(1,.9,1),.08,6) for i in range(rng.integers(8,15))] if N else m.tube(PL,[(x,-.08,z),(x,-.58,z)],.05,5,tint=c); st=.17
            elif kind=='shoes':
                l=rng.uniform(.10,.35); m.tube(RO,[(x,0,z),(x,-l,z)],.004,3); c=np.array(LEATHER[rng.integers(5)])*1.5; st=.19
                for s in(-1,1):
                    with m.push(T(x+s*.045,-l-.10,z),RX(.95)): shoe(m,0,0,0,0,rng,c,.05)
            elif kind=='pans':
                r=rng.uniform(.08,.15); l=rng.uniform(.10,.30); m.tube(FE,[(x,.01,z),(x,-l,z)],.007,4); st=r*2+.05
                with m.push(T(x,-l-r,z-.03),RX(pi/2)): m.lathe('gold' if rng.random()<.35 else FE,[(0,0),(r*.9,0),(r,.02),(r,.055),(r*.94,.055),(r*.88,.012),(0,.01)],15 if N else 7,tint=(.75,.42,.28))
            elif kind=='skein': skein(m,x,0,z,rng.uniform(.45,.75),noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]),rng,.05); st=rng.uniform(.10,.17)
            elif kind=='candles': n=rng.integers(5,10); [m.tube(PL,[(x+.032*i,-.02,z),(x+.032*i,-.32+rng.normal(0,.012),z)],[.004,.011],6 if N else 3,tint=(1.35,1.22,.85)) for i in range(n if N else 2)]; st=.032*n+.06
            elif kind=='rope': r=rng.uniform(.13,.2); a=np.linspace(0,2*pi*3,40 if N else 9); m.tube(RO,np.c_[x+r*np.sin(a)*(.6+.05*np.sin(a*.33)),-r-.02+r*np.cos(a)*1.1,z+.012*a/pi-.03],.013,5 if N else 3,tint=(1.1,.95,.7)); st=r*1.5
            elif kind=='baskets':
                l=rng.uniform(.05,.25); m.tube(RO,[(x+.05,0,z),(x+.05,-l,z)],.005,3); st=.33
                with m.push(T(x+.05,-l-.20,z),RX(rng.uniform(-.2,.9))): basket(m,0,0,0,.13,.17,rng)
            elif kind=='straps': m.tube(LE,[(x,0,z),(x+rng.normal(0,.01),-.35,z+.01),(x,-rng.uniform(.5,.8),z)],.010,4,tint=np.array((.9,.6,.4))*rng.uniform(.5,1.4)); st=.075
            elif kind=='cloth': w=min(rng.uniform(.30,.55),W/2-x+.05); put(m,thin(over(flat((0,z)),x,w,rng.uniform(.45,.75),.15,rng,d=.06),N),noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD])); st=w*.9+.05
            x+=st
    return f
def barber(v):
    """barber at work outside in fair weather: chair, basin on a tripod, looking glass, towels (rule of 1415, Staley)"""
    def f(m):
        rng=R_(1600+v); s=1 if v%2 else -1; N=m.near
        with m.push(T(-.35*s,0,.80),RY(s*(.5+.3*v))):
            for x in(-.22,.22):
                for a in(-.2,.2): t=np.linspace(0,1,7 if N else 3); m.tube(DK,np.c_[np.full(len(t),x),.86*t,a*(1-2*t)+.06*np.sin(t*pi)*np.sign(a)],.022,6 if N else 4,tint=(1.3,1,.75))
                m.tube(DK,[(x,.86,-.2),(x,1.12,-.26)],.02,5)
            m.box(LE,-.22,.44,-.17,.22,.465,.17,tint=(.9,.5,.35)); G=np.array([[(x,y,-.21-.03*np.cos(x*6)) for x in np.linspace(-.22,.22,5)] for y in(.88,1.10)]); m.grid(LE,G,tint=(.9,.5,.35)); m.grid(LE,G,tint=(.7,.4,.3),flip=True)
        bx=.45*s; [m.tube(FE,[(bx+.17*np.sin(a),0,.62+.17*np.cos(a)),(bx+.05*np.sin(a),.45,.62+.05*np.cos(a)),(bx+.15*np.sin(a),.82,.62+.15*np.cos(a))],.011,5) for a in(0,2.1,4.2)]; bowl(m,bx,.80,.62,.23,'gold',(.85,.62,.38),.38); jar(m,bx+.05,0,.28,.30,rng,MJ,(1.1,1.05,.95),.30,14,None,1)
        with m.push(T(-.78*s,1.62,.05),RX(pi/2)): m.lathe(DK,[(.135,-.01),(.165,0),(.165,.025),(.135,.03)],20 if N else 8,tint=(1.3,1,.7)); m.lathe('glass_window',[(.135,.012),(0,.012)],20 if N else 8,tint=(1.6,1.7,1.7))
        m.tube(GR,[(.25*s-.5,1.56,.10),(.25*s+.6,1.55,.10)],.014,5); [put(m,thin(over(flat((1.55,.10)),.25*s-.42+i*.34,.27,rng.uniform(.35,.6),.3,rng,d=.06),N),LINEN[i%3]) for i in range(3)]; stool(m,-1.15*s,0,.45,rng)
    return f
# ------------------------------------------------------------------------------ groups against a wall
def sacks(v):
    def f(m):
        rng=R_(1700+v); n=[4,6,3,7,5][v]; P=[(-.62,.30),(-.18,.33),(.28,.30),(.70,.34),(.05,.72),(-.42,.70),(.50,.72)]
        for i in range(n):
            x,z=P[i]; h=rng.uniform(.56,.82)
            if i==n-1 and v!=2:      # one stands open
                a=np.linspace(0,2*pi,17 if m.near else 7); t=np.array([0,.06,.4,.8,1,1.02,.9]); r=.25*np.array([.5,.9,1.08,.98,1.0,1.1,1.16]); m.grid(CL,np.array([np.c_[x+q*np.sin(a)*(1+.05*np.sin(a*5+i)),np.full(len(a),.5*s),z+q*np.cos(a)*(1+.05*np.sin(a*4))] for q,s in zip(r,t)]),tint=(.82,.70,.48)); lump(m,'sand',(x,.38,z),.235,rng,[(.85,.66,.36),(.60,.44,.28),(1.3,1.2,1.0)][v%3],(1,.42,1),.06)
            else: sack(m,x,0,z,rng,h,lean=rng.normal(0,.08))
        if v in(1,3):
            with m.push(T(-.2,.52,.36),RZ(1.25),RY(.5)): sack(m,0,-.3,0,rng,.62)
        if v==4:
            with m.push(T(.95,0,.36)): cask(m,.55,.2,rng)
    return f
def heap(v):
    """baskets full and empty"""
    def f(m):
        rng=R_(1740+v); W=['onion','cabbage','egg','bean','nut','garlic','lemon','fig']
        for i in range([4,3,5,4,6][v]): x=-.75+i*.38+rng.normal(0,.03); z=.32+.22*(i%2)+rng.normal(0,.03); r=rng.uniform(.17,.27); h=basket(m,x,0,z,r,r*rng.uniform(.9,1.5),rng); fill(m,x,h,z,r*.86,rng,W[(i*3+v)%8]) if rng.random()<.62 else None
        if v in(1,4): [basket(m,.85+rng.normal(0,.02),.11*j,.30,.26,.36,rng) for j in range(4)]
        if v==2:
            with m.push(T(.95,.26,.45),RZ(1.4),RY(1)): basket(m,0,-.18,0,.24,.36,rng)
        if v==3: [lump(m,PL,(.85+rng.normal(0,.15),.11,.45+rng.normal(0,.15)),.115,rng,(.42,.58,.32),(1,.85,1),.12) for _ in range(7)]
    return f
def chest(m,w,h,d,rng,c=(1.1,.95,.76),lid=True):
    """a nailed box of boards"""
    n=max(2,int(h/.2))
    for z in(0,d): [board(m,GR,(-w/2,h*(i+.5)/n,z),(w/2,h*(i+.5)/n,z),h/n-.006,.02,rng,up=(0,0,1),tint=c,bow=.003) for i in range(n)]
    for x in(-w/2,w/2): [board(m,GR,(x,h*(i+.5)/n,0),(x,h*(i+.5)/n,d),h/n-.006,.02,rng,up=(1,0,0),tint=c,bow=.003) for i in range(n)]
    if lid: [board(m,GR,(-w/2-.02,h+.01,d*(i+.5)/3),(w/2+.02,h+.012,d*(i+.5)/3),d/3-.005,.02,rng,tint=c) for i in range(3)]
    [m.box(FE,x-.018,-.0,d+.010,x+.018,h,d+.016) for x in(-w*.3,w*.3)] if m.near else None
def bale(m,x,y,z,rng,w=.72,h=.46,d=.5,a=0.):
    """wool pressed in canvas and corded"""
    nu,nv=(22,11) if m.near else (9,5); u=np.linspace(0,2*pi,nu); G=[]; pw=lambda q,e: np.sign(q)*np.abs(q)**e; b=np.linspace(0,2*pi,17)
    for s in np.linspace(-1,1,nv): r=(1-abs(s)**5)**.5; k=1-.05*np.cos(s*pi*3); G.append(np.c_[s*w/2*(1-.03*np.cos(u*2)),h/2+h/2*r*k*pw(np.cos(u),.55)+.010*np.sin(u*6+s*9),d/2*r*k*pw(np.sin(u),.55)])
    with m.push(T(x,y,z),RY(a)): m.grid(CV,np.array(G),tint=np.array((1.0,.90,.70))*rng.uniform(.8,1.1)); [m.tube(RO,np.c_[np.full(17,q*w),h/2+(h/2*.985)*pw(np.cos(b),.55),(d/2*.985)*pw(np.sin(b),.55)],.011,4) for q in(-.29,.0,.29)]
def crates(v):
    def f(m):
        rng=R_(1780+v)
        for x,y,w,h,d,a in [[(-.55,0,.85,.45,.5,.05),(.40,0,.7,.5,.5,-.1),(-.45,.47,.6,.32,.42,.2)],[(0,0,1.1,.55,.55,.04)],[(-.5,0,.6,.6,.5,-.05),(.2,0,.55,.35,.45,.15),(.2,.37,.5,.3,.4,-.1),(.85,0,.5,.42,.5,.1)],[(-.3,0,.9,.38,.5,.1)],[(0,0,.75,.5,.5,0),(0,.52,.7,.45,.45,.08)]][v]:
            with m.push(T(x,y,.08),RY(a)): chest(m,w,h,d,rng,np.array((1.1,.95,.76))*rng.uniform(.75,1.1),rng.random()<.7)
        if v==1: h=basket(m,.2,.57,.32,.22,.16,rng); fill(m,.2,h,.32,.19,rng,'egg'); coil(m,-.3,.57,.35,.16,4,rng)
        if v==3: bale(m,.62,0,.38,rng)
        if v==4: [m.tube(GR,[(.55+.05*i,0,.35),(.50+.06*i,rng.uniform(1.4,1.9),.05)],.02,5) for i in range(4)]
    return f
def rolls(m,x,n,rng,z=.35): [m.tube(CL,[(x+.14*i,0,z),(x+.15*i-.02,1.1+rng.uniform(-.15,.2),.10)],.068,9 if m.near else 5,tint=np.array(noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD])),caps=True) for i in range(n)]
def bales(v):
    def f(m):
        rng=R_(1810+v)
        for x,y,z,a in [[(-.45,0,.35,.05),(.42,0,.38,-.1),(0,.45,.35,.1)],[(0,0,.36,.1)],[(-.5,0,.34,0),(.35,0,.4,.2)],[(-.8,0,.34,0),(0,0,.36,.05),(.8,0,.33,-.04),(-.4,.45,.34,.1),(.42,.45,.36,-.08)]][v]: bale(m,x,y,z,rng,a=a)
        if v in(1,2): rolls(m,.75 if v==1 else .95,4,rng)
    return f
def ladder(m,x,rng,H=3.):
    for s in(-1,1): m.tube(GR,[(x+s*.21,0,.62),(x+s*.19,H,.06)],[.030,.022],6 if m.near else 4,tint=(1.15,1.0,.78))
    for i in range(int(H/.29)-1 if m.near else 4): t=(i+.7)*.29/H if m.near else (i+1)/5; m.tube(GR,[(x-.215,H*t,.62-.56*t),(x+.215,H*t+rng.normal(0,.008),.62-.56*t)],.015,5 if m.near else 3,tint=(1.2,1.0,.78))
def planks(v):
    def f(m):
        rng=R_(1840+v); n=[7,5,9,4,6][v]
        for i in range(n): x=-.5+i*(1.0/n)+rng.normal(0,.05); H=rng.uniform(1.6,3.3); z=.30+.16*rng.random()+.05*(i%3); board(m,GR,(x,0,z),(x+rng.normal(0,.22),H,.04+.035*(i%3)),rng.uniform(.12,.26),.026,rng,up=(0,0,1),tint=np.array((1.3,1.1,.82))*rng.uniform(.6,1.1),bow=.02)
        if v in(0,2): [m.tube(BR,[(.75+.07*i,0,.38),(.60+.12*i,rng.uniform(2.2,3.2),.05)],.032,6 if m.near else 4,tint=np.array((1,.85,.68))*rng.uniform(.6,1.2)) for i in range(4)]
        if v in(1,3): ladder(m,.95,rng,2.9+.5*(v==3))
        if v==4: [m.tube(GR,[(x,.42,.55),(x+q*.12,0,.55+s*.16)],.025,5) for x in(-.1,1.1) for s in(-1,1) for q in(-1,1)]; board(m,GR,(-.35,.45,.55),(1.35,.45,.55),.2,.05,rng)
    return f
def jars(v):
    def f(m):
        rng=R_(1870+v)
        for i in range([3,5,2,6,4][v]): jar(m,-.75+i*(.42 if v!=3 else .30)+rng.normal(0,.03),0,.33+.20*(i%2)+rng.normal(0,.03),rng.uniform(.45,.95) if v!=3 else rng.uniform(.25,.45),rng,handles=2 if rng.random()<.7 else 0,c=(1.05,.80,.62),lid='cloth' if rng.random()<.25 else None)
        if v in(0,4): straws(m,rng,60 if m.near else 5,lambda: (.75+rng.normal(0,.15),0,.5+rng.normal(0,.15)),lambda x,z: .05)
        if v==2: [jar(m,.5+.26*i,0,.40+.1*(i%2),.3,rng,MJ,(1.1,1.0,.85),.3,14,None,1) for i in range(3)]
    return f
def tub(m,x,z,r,h,rng,water=None):
    n=17 if m.near else 8; a=np.linspace(0,2*pi,n+1); R=np.array([.90,1.0])
    with m.push(T(x,0,z),RY(rng.uniform(0,6))):
        for i in range(n):
            b=np.array([a[i]+.01,a[i+1]-.01]); hh=h+rng.normal(0,.006); w=lambda k: np.array([np.c_[(r*q-k)*np.sin(b),np.full(2,hh*t),(r*q-k)*np.cos(b)] for q,t in zip(R,(0,1))]); O,I=w(0),w(.025); m.grid(GR,O,tint=np.array((.95,.80,.62))*rng.uniform(.65,1.15)); m.grid(GR,I,tint=(.5,.42,.35),flip=True); m.grid(GR,np.array([O[1],I[1]]),tint=(1.1,.95,.75))
        for t in(.18,.78): q=(.90+.10*t)*r+.006; m.tube(GR,np.c_[q*np.sin(a),np.full(n+1,h*t),q*np.cos(a)],.012,5 if m.near else 3,tint=(1.0,.82,.6))
        m.lathe('glass_dark' if water is not None else DK,[(r*.95,h*.72 if water is not None else .03),(0,h*.72 if water is not None else .03)],n,tint=water if water is not None else (.5,.45,.4))
def tubs(v):
    """tubs, butts and pails; dyers' and washing water in some"""
    def f(m):
        rng=R_(1900+v*3); W=[None,(.9,1.0,1.0),(3.2,.7,.5),(.5,.8,1.9)]
        for x,z,r,h,w in [[(-.45,.42,.36,.42,1),(.25,.35,.24,.5,0),(.72,.45,.17,.28,1)],[(0,.48,.42,.36,1)],[(-.55,.4,.3,.62,2),(.12,.42,.32,.62,3),(.75,.38,.22,.34,0)],[(-.3,.34,.26,.75,1),(.25,.5,.16,.26,0),(.58,.42,.16,.26,1)]][v]: tub(m,x,z,r,h,rng,W[w])
        if v==1: put(m,thin(over(flat((.37,.88)),-.2,.45,.30,.25,rng,d=.06),m.near),LINEN[0])
        if v==3: t=np.linspace(0,pi,9); [m.tube(RO,np.c_[x+.15*np.cos(t),.26+.17*np.sin(t),np.full(9,z)],.009,4) for x,z in((.25,.5),(.58,.42))]
    return f
def handcart(v):
    def f(m):
        rng=R_(1930+v); R=rng.uniform(.38,.46); fl=R+.10
        with m.push(T(0,0,.62),RY(pi/2+rng.normal(0,.06))):
            [wheel(m,s*.46,R,0,R,rng) for s in(-1,1)]; m.tube(GR,[(-.5,R,0),(.5,R,0)],.032,6)
            with m.push(T(0,R,0),RX(.0 if v%2 else .16),T(0,-R,0)):
                [board(m,GR,(-.32+.16*k,fl,-.75),(-.32+.16*k,fl,.65),.15,.026,rng) for k in range(5)]; [m.tube(GR,[(s*.38,fl-.03,-.8),(s*.38,fl,.7),(s*.33,fl+.03,1.45)],[.03,.03,.022],6 if m.near else 4,tint=(1.15,1,.78)) for s in(-1,1)]
                if v!=2: [board(m,GR,(s*.40,fl+.14,-.74),(s*.40,fl+.14,.62),.20,.022,rng,up=(1,0,0)) for s in(-1,1)]
                if v==0: [sack(m,x,fl+.02,z,rng,.5) for x,z in((-.15,-.45),(.17,-.1),(-.12,.3))]
                if v==1:
                    for x,z,w in((-.1,-.45,'cabbage'),(.08,.08,'onion')): h=basket(m,x,fl+.02,z,.23,.24,rng); fill(m,x,h,z,.2,rng,w)
                if v==2: bale(m,0,fl+.02,-.25,rng,.8,.45,.6); bale(m,0,fl+.02,.38,rng,.7,.4,.5)
                if v==3: [m.tube(BR,[(-.25+.1*(i%6),fl+.05+.09*(i//6),-.7),(-.25+.1*(i%6)+rng.normal(0,.03),fl+.05+.09*(i//6),.5)],.042,6 if m.near else 4,tint=np.array((1,.85,.66))*rng.uniform(.6,1.2),caps=True) for i in range(18)]
    return f
def bench(v):
    def f(m):
        rng=R_(1960+v); L=[1.7,2.2,1.4][v%3]; board(m,GR,(-L/2,.405,.30),(L/2,.405,.30),.28,.05,rng,tint=(.95,.84,.68)); [m.tube(GR,[(x,.385,.30+s*.06),(x*1.05,0,.30+s*.16)],.025,6 if m.near else 4) for x in(-L/2+.2,L/2-.2) for s in(-1,1)]
        if v==0: jar(m,.62,.43,.30,.26,rng,MJ,(1.1,1.05,.9),.3,14,None,1); flask(m,.40,.43,.28,rng)
        if v==1: put(m,thin(over(flat((.435,.30)),-.95,.45,.34,.3,rng,d=.06),m.near),WOOL[1]); stool(m,.5,0,.78,rng)
        if v==2: h=basket(m,-.45,.43,.3,.17,.15,rng); fill(m,-.45,h,.3,.15,rng,'bean'); [stool(m,x,0,.78,rng) for x in(-.1,.6)]
    return f
def work(v):
    """a craftsman's place before his door: joiner, cooper, tailor, spinner"""
    def f(m):
        rng=R_(1990+v); N=m.near
        if v==0: board(m,GR,(-1.0,.80,.55),(1.0,.80,.55),.42,.09,rng,tint=(1.0,.86,.66)); [m.tube(GR,[(x,.78,.55+s*.14),(x*1.06,0,.55+s*.22)],.045,6 if N else 4) for x in(-.8,.8) for s in(-1,1)]; board(m,GR,(-.8,.865,.5),(.95,.865,.53),.2,.035,rng,tint=(1.6,1.32,.92)); m.box(DK,.15,.885,.485,.45,.95,.555,tint=(1.3,1,.7)); m.tube(DK,[(.2,.94,.52),(.18,1.0,.52),(.22,1.01,.52)],.012,5); board(m,FE,(-.5,.886,.48),(-.1,.888,.50),.06,.004,rng)
        if v==1:
            with m.push(T(-.35,0,.55)): cask(m,.8,.30,rng)
            a=np.linspace(0,2*pi,22 if N else 9); [m.tube(GR,np.c_[.35+.30*np.sin(a),.30+.30*np.cos(a),.12+.04*i+.036*(1-np.cos(a))],.012,4,tint=(1.4,1.15,.8)) for i in range(4)]; [board(m,GR,(.8+.03*i,.02+.03*i,.2),(.85+.02*i,.03+.03*i,1.0),.10,.022,rng,tint=(1.5,1.25,.88)) for i in range(6)]; m.tube(BR,[(-1.05,0,.6),(-1.05,.5,.6)],[.17,.16],9 if N else 5,caps=True)
        if v==2: tab(m,1.5,rng,.72,.7,.15); put(m,thin(over(flat((.745,.86)),-.55,.9,.5,.45,rng,d=.07,gather=.96),N),[MADDER,WOAD][rng.integers(2)]); stack(m,.55,.72,.4,rng,4); stool(m,.1,0,1.15,rng)
        if v==3:
            stool(m,0,0,.5,rng); h=basket(m,.45,0,.45,.24,.3,rng); lump(m,CL,(.45,h+.06,.45),.21,rng,LINEN[1],(1,.8,1),.22,10,4); m.tube(GR,[(-.5,0,.45),(-.48,1.25,.40)],.014,5); lump(m,CL,(-.48,1.12,.40),.11,rng,LINEN[0],(.8,1.7,.8),.15); [m.tube(GR,[(-.95+.28*np.sin(a),.75+.28*np.cos(a),.4),(-.95-.28*np.sin(a),.75-.28*np.cos(a),.4)],.012,5) for a in(.4,1.97)]; a=np.linspace(.4,.4+2*pi,5); m.tube(RO,np.c_[-.95+.27*np.sin(a),.75+.27*np.cos(a),np.full(5,.4)],.022,6,tint=np.array(MADDER)*2); m.tube(GR,[(-.95,0,.4),(-.95,.75,.37)],.02,5); m.tube(GR,[(-1.15,.01,.4),(-.75,.01,.4)],.02,5)
    return f
def tools(v):
    def f(m):
        rng=R_(2020+v)
        for i in range([3,2,4][v]):
            x=-.3+.22*i+rng.normal(0,.03); H=rng.uniform(1.25,1.7); d=rng.normal(0,.12); m.tube(GR,[(x,0 if i%2 else .2,.34),(x+d,H,.04)],.014,6 if m.near else 4,tint=(1.25,1.05,.8))
            if i%2==0: [m.tube(RO,[(x,.34,.30),(x+.10*np.sin(a),.0,.34+.08*np.cos(a))],.011,3,tint=(.8,.65,.42)) for a in np.linspace(0,6.28,11 if m.near else 4)]
            else: board(m,FE,(x+d,H-.02,.05),(x+d+.02,H+.24,.03),.17,.01,rng,up=(0,0,1),tint=(1.2,1,.8))
        if v==2: lump(m,'stone_rubble',(.75,.16,.4),.2,rng,(1,1,1)); jar(m,.35,0,.5,.3,rng)
    return f
def coop(v):
    """withy coops for poultry; the birds come from the crowd's animals"""
    def f(m):
        rng=R_(2400+v)
        def one(x,y,w,h,d):
            n=int(w/.07) if m.near else 4
            for xx in np.linspace(x-w/2,x+w/2,n): [m.tube(GR,[(xx,y,zz),(xx,y+h,zz)],.006 if m.near else .012,3,tint=(1.2,1,.72)) for zz in(.12,.12+d)]
            for yy in(y,y+h*.5,y+h): [m.tube(GR,[(x-w/2,yy,zz),(x+w/2,yy,zz)],.011,4,tint=(1.1,.9,.65)) for zz in(.12,.12+d)]; [m.tube(GR,[(xx,yy,.12),(xx,yy,.12+d)],.011,4,tint=(1.1,.9,.65)) for xx in(x-w/2,x+w/2)]
            m.box(GR,x-w/2,y-.01,.12,x+w/2,y+.01,.12+d,tint=(.9,.8,.6)); [m.tube(GR,[(xx,y+h,.12),(xx,y+h,.12+d)],.006,3,tint=(1.2,1,.72)) for xx in np.linspace(x-w/2,x+w/2,n//2)]
        if v==0: one(-.1,0,.95,.48,.5); one(-.05,.50,.8,.42,.45)
        if v==1: one(0,0,1.15,.5,.55)
        if v==2: one(-.45,0,.6,.45,.45); basket(m,.35,0,.4,.3,.3,rng)
    return f
def bit(v):
    """single things for the narrow piers between doors, 0.5 to 0.9 m wide"""
    def f(m):
        rng=R_(2440+v)
        if v==0: sack(m,-.16,0,.30,rng,.78); sack(m,.22,0,.34,rng,.62,lean=.08)
        if v==1:
            with m.push(T(0,0,.36)): cask(m,.86,.30,rng)
            basket(m,0,.87,.36,.20,.14,rng)
        if v==2: jar(m,-.15,0,.30,.82,rng,handles=2); jar(m,.24,0,.36,.42,rng,handles=1)
        if v==3: bale(m,0,0,.34,rng,.7,.48,.5)
        if v==4: h=basket(m,-.10,0,.34,.27,.40,rng); fill(m,-.10,h,.34,.24,rng,'onion'); h=basket(m,.26,0,.56,.18,.20,rng); fill(m,.26,h,.56,.16,rng,'egg')
        if v==5: [basket(m,rng.normal(0,.02),.12*j,.34,.27,.36,rng) for j in range(5)]
        if v==6: tub(m,0,.40,.33,.44,rng,(.9,1,1)); tub(m,.44,.40,.14,.24,rng)
        if v==7: [board(m,GR,(-.25+.13*i+rng.normal(0,.02),0,.34+.04*(i%3)),(-.2+.12*i+rng.normal(0,.08),rng.uniform(1.5,2.6),.05+.03*(i%3)),rng.uniform(.13,.22),.026,rng,up=(0,0,1),tint=np.array((1.3,1.1,.82))*rng.uniform(.6,1.1),bow=.02) for i in range(5)]
        if v==8:
            with m.push(T(0,0,.10),RY(.08)): chest(m,.68,.46,.46,rng); 
            with m.push(T(.04,.48,.14),RY(-.12)): chest(m,.5,.3,.36,rng,(.95,.8,.62))
        if v==9: ladder(m,0,rng,3.0)
        if v==10:
            for j in range(6 if m.near else 3):
                for i in range(5): z=.45; m.tube(BR if (i+j)%3 else GR,[(-.30+.15*i+.07*(j%2)+rng.normal(0,.01),.07+(.135 if m.near else .27)*j,.06),(-.30+.15*i+.07*(j%2)+rng.normal(0,.01),.07+(.135 if m.near else .27)*j,.62+rng.normal(0,.05))],rng.uniform(.05,.072),7 if m.near else 4,tint=np.array((1,.82,.62))*rng.uniform(.55,1.3),caps=True)
        if v==11: stool(m,-.12,0,.34,rng); h=basket(m,.28,0,.34,.2,.26,rng); lump(m,CL,(.28,h+.05,.34),.17,rng,LINEN[1],(1,.75,1),.22,10,4)
        if v==12: rolls(m,-.28,5,rng,.36)
        if v==13: tub(m,0,.36,.27,.72,rng,(.9,1,1))
    return f
# ------------------------------------------------------------------------------ loose on the ground
def straws(m,rng,n,at,h=lambda x,z:0.,l=(.08,.30),c=(1.25,1.02,.58)):
    for _ in range(n): p=np.array(at(),float); a=rng.uniform(0,6.28); L=rng.uniform(*l); d=np.array([np.cos(a),rng.normal(0,.10),np.sin(a)])*L/2; s=np.array([-np.sin(a),0,np.cos(a)])*rng.uniform(.0025,.005)*(1 if m.near else 4); p[1]=h(p[0],p[2])+.006+.015*rng.random()+abs(d[1]); m.add(RO,[p-d-s,p-d+s,p+d+s*.6,p+d-s*.6],[[0,1,2],[0,2,3]],tint=np.array(c)*rng.uniform(.55,1.15))
def leaf(m,x,z,rng,y=0.): r=rng.uniform(.05,.12); c=np.array([(.36,.50,.22),(.50,.58,.30),(.55,.48,.24),(.28,.42,.20)][rng.integers(4)])*rng.uniform(.7,1.15); a=rng.uniform(0,6.28); t=np.linspace(0,2*pi,10)[:-1]; R=r*(1+.18*np.sin(t*3+a*2))*(1+.35*np.cos(t)); P=np.vstack([[0,.008,0],np.c_[R*np.sin(t+a),.012+.030*rng.random(9)*r/.1,R*np.cos(t+a)*.8]])+[x,y,z]; m.add('grass',P,[[0,i,i%9+1] for i in range(1,10)],tint=c)
def mound(v):
    """sweepings: dung, straw and rubbish in the angle of the wall"""
    def f(m):
        rng=R_(2050+v); n,k=(26,13) if m.near else (7,4); X,Z=np.meshgrid(np.linspace(-1,1,n),np.linspace(0,1,k)); W=[.9,.65,1.2][v]; D_=[.8,.6,.75][v]; H=[.42,.25,.3][v]; q=rng.uniform(0,6,4); Y=H*np.maximum(0,1-(X**2+Z**2*.95)**.8)*(1+.20*np.sin(X*7+q[0])*np.sin(Z*6+q[1])+.10*np.sin(X*17+q[2])*np.sin(Z*15+q[3])); m.grid('earth',np.stack([X*W,Y-.045*(Y<=.002)-.004,Z*D_],-1)[::-1],tint=(.85,.72,.55) if v!=1 else (.95,.85,.7)); hh=lambda x,z: H*max(0,1-np.hypot(x/W,z/D_)**1.6); straws(m,rng,140 if m.near else 12,lambda: (rng.uniform(-.8,.8)*W,0,rng.uniform(0,.8)*D_),hh); [(lambda x,z: leaf(m,x,z,rng,hh(x,z)))(rng.uniform(-.6,.6)*W,rng.uniform(.1,.7)*D_) for _ in range(8 if m.near else 0)]
    return f
def litter(kind,v):
    """loose things on the paving, a patch of about 1.6 x 1.0 m, thick in the middle"""
    def f(m):
        rng=R_(2100+hash_(kind)%500+v); sp=lambda a=.45,b=.28: (rng.normal(0,a),0,.5+rng.normal(0,b)); N=m.near
        if kind=='straw': straws(m,rng,[150,90,220,120,60][v] if N else 9,lambda: sp([.5,.3,.7,.9,.35][v]))
        if kind=='leaves': [leaf(m,rng.normal(0,.4),.5+rng.normal(0,.25),rng) for _ in range([16,9,24,12][v] if N else 4)]; straws(m,rng,25 if N else 2,sp); [lump(m,PL,(rng.normal(0,.4),.03,.5+rng.normal(0,.25)),.03,rng,(.95,.6,.35),(1,.9,1),.1,5) for _ in range(3 if N else 0)]
        if kind=='chips':
            for _ in range([90,60,130][v] if N else 6):
                p=np.array(sp(.35,.24)); a=rng.uniform(0,6.28); l=rng.uniform(.02,.06); w=l*rng.uniform(.3,.7); u=np.array([np.cos(a),0,np.sin(a)]); s=np.array([-u[2],0,u[0]]); c=np.array((1.7,1.35,.88))*rng.uniform(.7,1.05)
                if rng.random()<.45 and N: t=np.linspace(0,rng.uniform(3,7),9); r=l*.28; G=np.array([p+np.outer(r*np.sin(t),u)+np.outer(r-r*np.cos(t)+.002,[0,1,0])+s*q*w+np.outer(t*.002,s) for q in(-1,1)]); m.grid(GR,G,tint=c); m.grid(GR,G,tint=c*.8,flip=True)
                else: p[1]=.006; m.add(GR,[p-u*l-s*w+[0,rng.random()*.01,0],p-u*l+s*w,p+u*l+s*w*.7+[0,rng.random()*.015,0],p+u*l-s*w*.8],[[0,1,2],[0,2,3]],tint=c)
        if kind=='dung':
            if v<2: [lump(m,'earth',(rng.normal(0,.10),.03+.02*rng.random(),.5+rng.normal(0,.09)),.040,rng,(1.25,1.0,.58),(1,.8,1.1),.12,7) for _ in range(13 if N else 4)]
            else: a=np.linspace(0,2*pi,17 if N else 8); [m.grid('earth',np.array([np.c_[r*np.sin(a)*(1+.09*np.sin(a*3+v)),np.full(len(a),y),.5+r*np.cos(a)*(1+.07*np.sin(a*4))] for r,y in((R,y0),(R*.9,y0+.022),(R*.55,y0+.030),(.001,y0+.018))]),tint=(.62,.52,.30)) for R,y0 in((.17,0),(.11,.022))]
            straws(m,rng,18 if N else 0,lambda: sp(.18,.15),l=(.04,.12))
        if kind=='rags': [lump(m,CL,(rng.normal(0,.35),.02,.5+rng.normal(0,.2)),rng.uniform(.06,.14),rng,tone(rng,.3)*.7,(1.3,.22,.9),.45,10,4) for _ in range([3,5][v])]; [lump(m,CL,(rng.normal(0,.4),.015,.5+rng.normal(0,.25)),.03,rng,(1,.95,.85),(1,.5,1),.4,6) for _ in range(9 if N else 0)]
    return f
# ------------------------------------------------------------------------------ above the street
def coarse(G,near,r=5): return G if near else G[np.unique(np.linspace(0,len(G)-1,r).astype(int))][:,np.unique(np.linspace(0,G.shape[1]-1,4).astype(int))]
turned=lambda G: np.stack([G[...,2],G[...,1],G[...,0]],-1)[:,::-1]      # along the pole that stands out from the wall
def finer(G,r,c):
    """the grid on r rows and c columns"""
    def one(A,n,ax): q=np.linspace(0,A.shape[ax]-1,n); i=np.minimum(q.astype(int),A.shape[ax]-2); t=(q-i).reshape([-1 if k==ax else 1 for k in range(3)]); return np.take(A,i,ax)*(1-t)+np.take(A,i+1,ax)*t
    return one(one(G,r,0),c,1)
def folds(G,rng,top,w,deep=.085):
    """gathers the cloth into hanging folds: narrow at the bar, wider and fewer below, never two alike. returns the grid and the light lost in the valleys"""
    x=np.linspace(0,1,G.shape[1])[None,:]; s=np.maximum(0,top-G[...,1]); h=s.max()+1e-6; u=x+.05*np.sin(x*5+rng.uniform(0,6))+.035*np.sin(s*rng.uniform(.7,1.3)+rng.uniform(0,6)); n=max(2.2,w/rng.uniform(.30,.42)); q=rng.uniform(0,6.28,5)
    a=np.sin(u*n*6.283+q[0]); b=np.sin(u*n*6.283*.53+q[1]+s*.35); c=np.sin(u*n*6.283*1.9+q[2]-s*.6); big=np.clip(s/1.6,0,1); f=(.55*a*(1-.5*big)+(.35+.65*big)*b+.22*c*(1-big)); k=deep*(.20+.80*np.clip(s/h*1.5,0,1))*(.75+.5*np.sin(x*9+q[3])**2)
    G=G.copy(); G[...,2]+=k*f; G[...,0]+=.35*k*np.cos(u*n*6.283*.53+q[1]+s*.35); G[...,1]-=.05*np.clip(s/h,0,1)*(1+np.sin(x*6.283*rng.uniform(.8,1.7)+q[4])); return G,(1-.26*np.clip(-f,0,1.2)*(.4+.6*big))[...,None]
# lengths on one bar: (share of the width where it begins, its width, its drop as a share of the longest, slant of the hem, how far it is drawn together to one side)
LENGTHS=[[(0,.44,1.,.10,0),(.50,.50,.60,-.16,0)],[(.02,.96,1.,-.20,0)],[(0,.30,.72,.12,0),(.335,.27,1.,-.08,0),(.65,.35,.46,.18,0)],[(0,1.,1.,.08,.62)],[(0,.58,1.,-.12,0),(.66,.34,.42,.10,0)],[(.0,1.,1.,.42,0)]]
LENGTHSX=[[(0,1.,1.,.16,0)],[(0,.46,.66,-.12,0),(.53,.47,1.,.10,0)],[(.03,.94,1.,-.30,0)],[(0,1.,1.,.06,.55)],[(.0,.40,1.,.12,0),(.50,.5,.55,-.18,0)],[(0,1.,1.,.24,.25)]]
def blow(G,rng,top,slant,aside,air,h):
    """what a light wind and careless hands do to a hanging length: a hem that runs askew and turns over, a belly that wanders, one side drawn to the other. Rows from the bar down"""
    G=G.copy(); nr,nc,_=G.shape; x=np.linspace(-.5,.5,nc)[None,:]; s=np.maximum(0,top-G[...,1]); t=s/h; q=rng.uniform(0,6.28,6); f=1+slant*(x*np.sign(1 if slant else 1)-.5*abs(slant)/max(abs(slant),1e-6))+.025*np.sin(x*9+q[0]); G[...,1]=top-s*np.minimum(f,1.02)
    w=np.ptp(G[0,:,0]); xc=G[0,:,0].mean()+np.sign(slant or 1)*w*.28; g=aside*np.clip(np.sin(np.clip(t/.72,0,1)*np.pi/2)**2,0,1)*(1-.55*np.clip((t-.72)/.28,0,1)); G[...,0]+=(xc-G[...,0])*g; G[...,2]+=g*.10*np.sin(x*31+q[1])
    sway=rng.uniform(.5,1.)*rng.choice([-1,1]); G[...,0]+=air*.55*sway*t**1.7*(1+.3*np.sin(x*4+q[2])); G[...,2]+=air*(t**1.5*(.75+.45*np.sin(x*5.5+q[3]))+.28*np.sin(t*5.2+x*2.4+q[4])*t); G[...,1]+=.10*air*t**2
    if nr>5: k=rng.uniform(.5,1)*np.clip(np.sin(x[0]*7+q[5])*1.4,-1,1); G[-1,:,2]+=.045*k; G[-1,:,1]+=.03*abs(k); G[-2,:,2]-=.012*k      # the cut edge rolls
    return G
def fall(v,across=False):
    """lengths of wool hung to dry from the top floor: two upright irons at the window hold a wooden bar that bends under the wet cloth. Dye from the instance"""
    def f(m):
        rng=R_(2500+v+20*across); drop=[3.2,4.6,2.4,5.6,3.8,2.9][v%6]*rng.uniform(.95,1.05); w=([1.5,1.9,2.3,1.35,1.7,2.0] if not across else [.75,1.05,.9,1.15,.8,1.0])[v%6]; out=[.55,.75,.45,.7,.6,.5][v%6]
        if across: m.tube(DK,[(0,.02,-.3),(0,.0,.6),(0,-.05,1.56)],[.034,.030,.024],6 if m.near else 4,tint=(1.2,1,.78)); [m.tube(FE,[(s*.05,-.20,.02),(s*.05,.12,.02)],.012,4) for s in(-1,1)]; L=lambda q:(.03-.05*np.clip(np.asarray(q,float)/1.56,0,1)**2,np.zeros(np.shape(q)))
        else:
            for s in(-1,1): x=s*(w/2+.10); m.tube(FE,[(x,-.10,0),(x,-.06,out),(x,.16,out)],.013,5 if m.near else 4); m.tube(FE,[(x,-.42,0),(x,-.10,out*.7)],.010,4)
            sag=.035+.02*w; bar=lambda q: .135-sag*(1-np.clip(np.asarray(q,float)/(w/2+.1),-1,1)**2); X=np.linspace(-w/2-.22,w/2+.22,7); m.tube(DK,np.c_[X,bar(X),np.full(7,out)],.026,6 if m.near else 4,tint=(1.2,1,.78)); L=lambda q:(bar(q)+.02,np.zeros(np.shape(q)))
        w0=-w/2 if not across else .32; W_=w*1.10; lim=-99 if across else .05
        for x_,w_,d_,sl,asd in(LENGTHSX if across else LENGTHS)[v%6]:
            dr=drop*d_; bk=min(dr*rng.uniform(.25,.92),drop*.9); ww=W_*w_; G=over(L,w0+W_*x_,ww,dr,bk,rng,d=.10,gather=.90,round_=.035,ragged=.05,steps=380,wind=.25); i0=int(np.argmax(G[...,1].mean(1))); R=[]; cols=int(ww*(20 if m.near else 9))+3; tn=rng.uniform(.90,1.04); air=rng.uniform(.10,.24); sd=int(rng.integers(1<<30))
            for part,hh in((G[:i0+1][::-1],bk),(G[i0:],dr)):      # behind and before the bar
                if len(part)<2: continue
                g,l=folds(finer(part,max(3,int(hh*(3.6 if m.near else 1.6))+2),cols),rng,part[...,1].max(),ww); g=blow(g,np.random.default_rng(sd),part[...,1].max(),sl,asd,air*min(1,dr/1.6),dr); g=g if hh==dr else g-np.array([0,0,1.])*np.minimum(.11,.25*(g[...,1:2].max()-g[...,1:2])); R.append((g,l) if hh==dr else (g[::-1],l[::-1]))
            for g,l in R: g=turned(g) if across else np.maximum(g+[0,0,out],[-99,-99,lim]); l=l[:,::-1] if across else l; m.grid(CL,g,tint=np.ones(g.shape)*l*(.93+.07*np.sin(g[...,1:2]*1.3+v))*(1-.18*(v%3==0)*np.clip((.9-(g[...,1:2]-g[...,1].min()))/.9,0,1))*tn)
    return f
def skeins(v):
    """dyed hanks on a bar before the window"""
    def f(m):
        rng=R_(2560+v); w=[1.3,1.7,1.1,1.5][v]; out=.5; [m.tube(FE,[(s*w/2,-.05,0),(s*w/2,0,out)],.012,4) for s in(-1,1)]; m.tube(DK,[(-w/2-.12,.02,out),(0,.0,out),(w/2+.12,.02,out)],.024,6 if m.near else 4); x=-w/2+.08; pal=[DYE[i] for i in [(0,0,9),(1,1,9,10),(2,2,8,0),(6,7,9)][v]]
        while x<w/2-.04: skein(m,x,.0,out,rng.uniform(.65,1.0),pal[rng.integers(len(pal))],rng,.06); x+=rng.uniform(.11,.16) if rng.random()<.85 else .3
    return f
def shirt(G):      # sleeves near the line, a narrower body below
    y=G[...,1].max()-G[...,1]; c=G[...,0].mean(1,keepdims=True); G=G.copy(); G[...,0]=c+(G[...,0]-c)*np.where(y<.24,1.0,.56+.10*np.clip((y-.24)*1.2,0,1)); return G
def wash(v):
    """washing on a pole pushed out of an upper window"""
    def f(m):
        rng=R_(2600+v); tl=rng.uniform(-.02,.10); m.tube(DK,[(0,0,-.35),(.02,tl*.5,.7),(0,tl,1.58)],[.030,.026,.020],6 if m.near else 4,tint=(1.3,1.1,.85)); L=lambda q:(np.interp(q,[0,1.6],[0,tl])+.02,np.zeros(np.shape(q))); x=.12
        while x<1.30: k=rng.random(); w=min(rng.uniform(.22,.40) if k<.35 else rng.uniform(.55,.95),1.55-x); fr=rng.uniform(.4,.7) if k<.35 else rng.uniform(.75,1.25); G=over(L,x,w,fr,fr*rng.uniform(.3,.9),rng,d=.065); g,l=folds(finer(G,13 if m.near else 5,int(w*26)+4 if m.near else 6),rng,G[...,1].max(),w*1.3,.035); g=shirt(g) if k>.6 else g; m.grid(CL,turned(g),tint=np.ones(g.shape)*l[:,::-1]*tone(rng,.14)); x+=w*.9+rng.uniform(.02,.12)
    return f
def rug(v):
    """blanket, rug or skins over a sill to air"""
    def f(m):
        rng=R_(2640+v); w=[.85,.7,.95,.6,1.0,.95,1.05,.8][v]; d=[1.0,.75,1.35,.8,.85,1.15,1.25,.95][v]; G=np.maximum(over(flat((.02,.14)),-w/2,w,d,.12,rng,d=.06,gather=.97,steps=200),[-99,-99,.03]); g=thin(G,m.near); s=g[...,1:2]; x_=g[...,0:1]; k=[lambda:(np.sin(s*26)>.55)*1.,lambda:(np.sin(s*40)>.55)*1.,lambda:(np.sin(s*18)>.55)*1.,lambda:(np.sin(s*7)>.55)*1.,lambda:(np.sin(x_*42)>.6)*1.,lambda:np.maximum(np.abs(x_)>w/2-.10,s<s.min()+.12)*1.,lambda:np.clip((np.cos(x_*24)*np.cos(s*24)>.35)*1.+(np.abs(x_)>w/2-.09)*.9,0,1),lambda:(np.sin(s*55)>.8)*1.][v](); m.grid(CL,g,tint=np.array([MADDER,WOOL[2],WOAD,(.85,.80,.70),(1.12,1.07,.95),CRIMSON,MADDER,GREEN][v])*(1-k)+np.array([WELD,LINEN[2],LINEN[1],(.55,.45,.36),(.30,.40,.58),WELD,(.92,.72,.30),LINEN[1]][v])*k)
    return f
def cage(v):
    """wicker bird cage on a hook beside a window"""
    def f(m):
        rng=R_(2680+v); m.tube(FE,[(0,.18,0),(0,.22,.18),(0,.14,.24)],.008,4); h,r=[(.34,.15),(.28,.17),(.42,.14)][v]; n=16 if m.near else 7; t=np.linspace(0,1,7 if m.near else 3); R=r*np.interp(t,[0,.55,.8,.95,1],[1,1,.75,.35,.05]); a=np.linspace(0,2*pi,n+1)
        [m.tube(GR,np.c_[R*np.sin(b),.13-h+h*t,.24+R*np.cos(b)],.0045 if m.near else .010,3,tint=(1.35,1.1,.75)) for b in a[:-1]]; [m.tube(GR,np.c_[r*np.sin(a),np.full(n+1,.13-h+h*q),.24+r*np.cos(a)],.008,4,tint=(1.2,1,.7)) for q in(0,.5)]; lump(m,PL,(.01,.13-h*.62,.24),.035,rng,[(.9,.72,.25),(.45,.38,.30),(.30,.28,.28)][v],(.8,.9,1.5),.05,7)
        with m.push(T(0,.13-h,.24)): m.lathe(GR,[(0,0),(r,0),(r,.012),(0,.014)],n,tint=(1,.85,.6))
    return f
def herbs(v):
    """pots on the sill: basil, marjoram, gillyflowers"""
    def f(m):
        rng=R_(2710+v)
        for x in [(0,),(-.22,.2),(-.3,0,.3),(-.12,.16)][v]:
            h=rng.uniform(.16,.24); jar(m,x,0,.13,h,rng,MJ if rng.random()<.2 else TC,(1,.8,.64),.46,13); c=[(.24,.42,.14),(.34,.48,.24),(.20,.36,.13)][rng.integers(3)]; n=70 if m.near else 9; R=rng.uniform(.11,.19)
            for i in range(n): a=i*2.39996; q=np.sqrt((i+.5)/n); p=np.array([x+R*q*np.cos(a),h+R*.35+R*1.1*np.sqrt(max(0,1-q*q))*rng.uniform(.7,1.05),.13+R*q*np.sin(a)]); l=rng.uniform(.022,.042)*(1 if m.near else 2.6); e=rng.uniform(0,6.28); u=np.array([np.cos(e),rng.uniform(-.2,.6),np.sin(e)])*l; w=np.array([-np.sin(e),.1,np.cos(e)])*l*.5; cc=np.array(c)*rng.uniform(.65,1.35); m.add('grass',[p-u,p-w,p+u,p+w],[[0,1,2],[0,2,3]],tint=cc); m.add('grass',[p-u,p+w,p+u,p-w],[[0,1,2],[0,2,3]],tint=cc*.8)
            if m.near: [lump(m,PL,(x+rng.normal(0,R*.5),h+R*1.35+rng.normal(0,.02),.13+rng.normal(0,R*.5)),.018,rng,(1.05,.22,.25),(1,.8,1),.2,5) for _ in range(7 if v in(1,3) else 0)]; [m.tube(GR,[(x+rng.normal(0,.02),h,.13),(x+rng.normal(0,.06),h+R,.13)],.005,3) for _ in range(3)]
    return f
def arms(v):
    """coat of arms in stone on a front"""
    def f(m):
        mat=PF if v%2 else 'stone_serena'; P=[(-.36,.46),(-.38,.0)]+[(-.38*np.cos(a),-.02-.50*np.sin(a)) for a in np.linspace(.15,pi/2,8)]; sh=Polygon(P+[(-x,y) for x,y in P[::-1][1:]]); m.extrude(mat,sh.buffer(.05),0,.05,tint=(.95,.95,.95)); m.extrude(mat,sh,.05,.085,tint=(1.1,1.08,1.02)); ch=[AF.rotate(B_(-.09,-1,.09,1),45),U([B_(-1,.22,1,1),AF.translate(AF.scale(star(6,1,.5),.15,.15,origin=(0,0)),0,-.12)]),U([B_(-1,y,1,y+.11) for y in(-.35,-.10,.15)]),B_(-.10,-1,.10,1),U([C_(x,y,.075) for x,y in((-.2,.28),(.2,.28),(-.22,.05),(.22,.05),(0,-.18),(0,.33))]),U([B_(-.07,-1,.07,1),B_(-1,.02,1,.16)])][v]
        for q in geoms(ch.intersection(sh.buffer(-.03))): m.extrude(mat,q,.085,.115,tint=(1.25,1.2,1.1))
        m.tube(mat,[(-.30,.56,.05),(-.1,.64,.07),(.1,.64,.07),(.30,.56,.05)],[.02,.035,.035,.02],6); m.extrude(mat,B_(-.20,-.72,.20,-.60),0,.10,tint=(.95,.95,.95))
    return f
def leanto(v):
    """small tiled roof over a shop front and its bench, on wooden brackets (not below five braccia, 2.9 m)"""
    def f(m):
        W=[2.6,3.3,2.2][v]; d=[1.05,.95,1.2][v]; slope(m,[(-W/2,0,d),(W/2,0,d),(W/2,.42,.02),(-W/2,.42,.02)])
        for x in np.linspace(-W/2+.15,W/2-.15,3 if W>2.4 else 2): m.tube(DK,[(x,-.02,.02),(x,-.04,d-.06)],.045,6 if m.near else 4); m.tube(DK,[(x,-.62,.02),(x,-.06,d*.72)],.038,6 if m.near else 4)
        m.tube(DK,[(-W/2,-.05,d-.08),(0,-.065,d-.08),(W/2,-.05,d-.08)],.045,6 if m.near else 4)
    return f
def canopy(v):
    """patched cloth over the shop front, tied to the wall and to two poles leaning out (rule of 1415: no wider than the stall): roped hem, eyelets with cords, stains and patches"""
    def f(m):
        rng=R_(2810+v); W=[2.1,2.6,2.3,1.9,2.4,2.0,2.5,2.2,2.3][v]; d=[1.35,1.25,1.5,1.2,1.4,1.25,1.45,1.3,1.35][v]; hf=-.48+rng.uniform(-.08,.08); [m.tube(GR,[(s*(W/2-.02),-1.5,.02),(s*(W/2+.03),hf+.05,d+.03)],.022,6 if m.near else 4,tint=(1.2,1.05,.82)) for s in(-1,1)]; m.tube(GR,[(-W/2-.08,hf+.02,d),(W/2+.08,hf+rng.normal(0,.03),d)],.020,5)
        c=np.array([(1.05,.98,.84),(.92,.80,.60),(1.0,.90,.72),(.80,.72,.60),(1.06,.97,.80),(.70,.22,.13),(1.04,.97,.82),(1.02,.93,.72),(.30,.44,.24)][v]); st=[None]*6+[((.22,.34,.56),.19,.022),None,None]
        awning(m,-W/2,W/2,d,hf,.03,.0,rng,c,sag=.14,flap=[.22,.12,.30,.18,.28,.2,.24,.3,.2][v],worn=True,stripe=st[v])
    return f
def chain(v):
    """street chain at a corner, hanging open from its ring"""
    def f(m):
        m.tube(FE,[(0,1.02,0),(0,1.02,.10)],.014,5)
        if not m.near: m.tube(FE,[(0,1,.1),(0,.05,.1),(0,.02,.35)],.014,4); return
        for i in range(26): dn=np.array([0,1.,0]) if i<20 else np.array([0,0,1.]); u=np.array([1.,0,0]) if i%2 else np.array([0,dn[2],dn[1]]); a=np.linspace(0,2*pi,9); m.tube(FE,np.array((.004*np.sin(i*2),1.0-.95*min(1,i/20),.10+max(0,i-20)*.045))+np.outer(.020*np.sin(a),u)+np.outer(.034*np.cos(a),dn),.007,4)
    return f
def offering(v):
    """lamp, flowers and wax before a street Madonna"""
    def f(m):
        rng=R_(2850+v); m.tube(FE,[(0,0,0),(0,.05,.25),(0,-.02,.34)],.008,4); [leafy(m,x,-.55,.16,.10,rng) for x in(-.25,.25)]; [lump(m,PL,(s*.25+rng.normal(0,.06),-.45+rng.normal(0,.04),.18),.02,rng,(1.0,.25,.3) if v else (1.2,1.15,1.05),(1,1,1),.2,5) for s in(-1,1) for _ in range(6)] if m.near else None
        with m.push(T(0,-.20,.34)): m.lathe('glass_window',[(0,0),(.04,.01),(.055,.08),(.045,.10)],10 if m.near else 5,tint=(1.3,.9,.5)); [m.tube(FE,[(.045*np.sin(a),.10,.045*np.cos(a)),(0,.18,0)],.003,3) for a in(0,2.1,4.2)]
    return f
TR=['greens','bread','shoes','pots','cheese','cloth','wool','iron','spices','leather','baskets','wine','wood','candles']; LN=['ham','fowl','garlic','shoes','pans','skein','candles','rope','baskets','straps','cloth']
V={**{f't_{k}':(lambda v,k=k:trade(k,v),3) for k in TR},**{f'h_{k}':(lambda v,k=k:lintel(k,v),2) for k in LN},**{f's_{k}':(lambda v,k=k:sign(k),1) for k in SIGNS},
   'tinflag':(tinflag,3),'barber':(barber,2),'sacks':(sacks,5),'heap':(heap,5),'crates':(crates,5),'bales':(bales,4),'planks':(planks,5),'jars':(jars,5),'tubs':(tubs,4),'handcart':(handcart,4),'bench':(bench,3),'work':(work,4),'tools':(tools,3),'mound':(mound,3),'coop':(coop,3),'bit':(bit,14),'casks':(barrels,5),'logs':(wood,5),
   **{f'l_{k}':(lambda v,k=k:litter(k,v),n) for k,n in (('straw',5),('leaves',4),('chips',3),('dung',4),('rags',2))},
   'fall':(fall,6),'fallx':(lambda v:fall(v,True),6),'skeins':(skeins,4),'wash':(wash,6),'rug':(rug,8),'cage':(cage,3),'herbs':(herbs,4),'arms':(arms,6),'leanto':(leanto,3),'canopy':(canopy,9),'chain':(chain,1),'offering':(offering,2)}
PARTS={(f'{k}.{i}'):f(i) for k,(f,n) in V.items() for i in range(n)}
HUNG=('nails','clothwall','eagle','h_','s_','winch','tinflag','fall','skeins','wash','rug','cage','herbs','arms','leanto','canopy','offering')
def dim(D):
    """rooms: light comes from the shop opening and from the yard door only"""
    for q,a in D.items(): a=list(a); z=a[0][:,2]; a[5]=np.where(z<-2.37,1.,np.clip(a[5]*1.15,.45,1)*np.interp(z,[-2.34,-1.1],[.50,.72])); D[q]=tuple(a)
def main():
    import time
    D0=OUT+'/street'; os.makedirs(D0,exist_ok=True); A=sys.argv[1:]; todo=[k for k in PARTS if not A or k in A or k.rsplit('.',1)[0] in A]; IX=D0+'/size.json'; J=json.load(open(IX)) if os.path.exists(IX) else {}; tot=0; t0=time.time()
    for k in todo:
        say=[k]
        for lod in((0,1) if os.environ.get("FAR") else (0,)):
            m=Mesh(lod); m.plain=True; PARTS[k](m); D=merged(m); inside=k.startswith('r_'); bake(D,24,ground=-50. if k.startswith(HUNG) else 0.0); dim(D) if inside else None; fn=f'{D0}/{k}{"" if lod==0 else "_far"}.glb'; n=write_glb(fn,[(k,D)],{}); tot+=os.path.getsize(fn); say.append(n)
            if lod==0: P=np.concatenate([q[0] for q in D.values()]); J[k]=np.round([P.min(0),P.max(0)],2).tolist()
        print(*say,J[k],f'{time.time()-t0:.0f}s',flush=True); json.dump(J,open(IX,'w'))
    print("MB",tot/1e6)

if __name__=='__main__': import yard,trades,carts,marble; yard.wares.main()
