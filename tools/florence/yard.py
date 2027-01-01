"""Second helping for the streets (docs/STREET_LIFE.md): rooms behind the shop counters, and what stands out in the road.
Rooms: frame of the front, x along the wall, z negative = inside, built for an opening about 1.6 m wide; the joinery's empty room is 2.4 m deep. A strip of 0.9 m behind the counter stays free for the seller.
Things in the road: origin in the middle of the thing, on the ground."""
import goods,wares
from wares import *
KINDS='greens bread shoes pots cheese cloth wool iron spices leather baskets wine wood candles'.split()
WH='wall_plaster_white'; CRM='wall_plaster_cream'
def soft(p,n=14):
    """a slack rope through the points, without corners"""
    p=np.array(p,float); p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(1,len(p)-2):
        for t in np.linspace(0,1,5)[:-1]: a,b,c,d=p[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-2]])
def along(rng,a,b,step,miss=.16):
    """places between a and b at uneven distance, some left empty, often in little clusters"""
    x=a+rng.uniform(0,min(step*.6,max(.01,(b-a)*.3))); out=[]; miss=miss*.4 if b-a<2.2*step else miss
    while x<b:
        if rng.random()>miss: out.append(x)
        x+=step*(rng.uniform(.78,1.0) if rng.random()<.7 else rng.uniform(1.2,2.3))
    return out
def ware(m,kind,x0,x1,y,z,rng,deep=.28,low=.30):
    """a run of goods of one trade on a board at height y, middle line z; low = free height above"""
    N=m.near; J=lambda s: rng.normal(0,s)
    if kind=='greens':
        veg=['cabbage','onion','garlic','bean','nut','lemon']
        for x in along(rng,x0+.17,x1-.12,.40): r=rng.uniform(.12,.18); hh=min(low*.6,rng.uniform(.09,.16)); h=basket(m,x,y,z+J(.03),r,hh,rng); fill(m,x,h,z,r*.86,rng,veg[rng.integers(6)])
    elif kind=='bread':
        for x in along(rng,x0+.12,x1-.08,.22):
            for k in range(1+(rng.random()<.45 and low>.28)): lump(m,PL,(x+J(.02),y+.05+.085*k,z+J(.03)),rng.uniform(.095,.13),rng,np.array((.92,.56,.28))*rng.uniform(.62,1.15),(1,.46,rng.uniform(.9,1.35)),.06)
    elif kind=='shoes':
        for x in along(rng,x0+.08,x1-.06,.165): c=np.array(LEATHER[rng.integers(5)])*1.5; [shoe(m,x+s*.034,y,z+J(.02),J(.22),rng,c,rng.choice([0,.05,.18])) for s in(-1,1)]
    elif kind=='pots':
        for x in along(rng,x0+.10,x1-.08,.19):
            k=rng.integers(5); c=[(1.1,.85,.7),(1.0,.68,.5),(1.45,1.3,1.0),(.55,.62,.35),(.8,.55,.42)][rng.integers(5)]
            if k<2: jar(m,x,y,z+J(.03),min(low*.95,rng.uniform(.15,.34)),rng,TC,c,rng.uniform(.26,.44),13,None,rng.integers(0,3))
            elif k==2: [bowl(m,x+J(.004),y+.028*i,z,rng.uniform(.085,.125),TC,c,rng.uniform(.35,.6)) for i in range(rng.integers(1,6))]
            elif k==3: jar(m,x,y,z+J(.03),rng.uniform(.10,.16),rng,MJ,(1.1,1.05,.92),.45,13,None,1)
            else:      # plate leaning on the wall
                with m.push(T(x,y+.105,z-deep*.28),RX(pi/2-.25)): bowl(m,0,0,0,.105,MJ if rng.random()<.4 else TC,c,.22)
    elif kind=='cheese':
        for x in along(rng,x0+.13,x1-.10,.245):
            for j in range(rng.integers(1,1+max(2,int(low/.085)))):
                with m.push(T(x+J(.012),y+.082*j,z+J(.012))): r=rng.uniform(.085,.118); m.lathe(PL,[(0,0),(r*.9,0),(r,.02),(r,.06),(r*.92,.080),(0,.082)],13 if N else 6,tint=np.array((1.2,.95,.56))*rng.uniform(.6,1.15))
    elif kind=='cloth':
        for x in along(rng,x0+.22,x1-.18,.46): stack(m,x,y,z,rng,rng.integers(2,max(3,int(low/.055))),rng.uniform(.34,.46),deep)
    elif kind=='wool':
        for x in along(rng,x0+.20,x1-.16,.40): 
            if rng.random()<.5: lump(m,CL,(x,y+.12,z),.16,rng,np.array(LINEN[rng.integers(3)])*rng.uniform(.75,1.02),(1.1,.75,.9),.2,9,4)
            else: [m.tube(RO,[(x-.1+.05*i,y+.05+.03*(i%2),z-deep*.4),(x-.1+.05*i,y+.06+.03*(i%2),z+deep*.45)],.034,7 if N else 4,tint=np.array(noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]))*1.3,caps=True) for i in range(5)]
    elif kind=='iron':
        for x in along(rng,x0+.12,x1-.10,.24):
            r=rng.uniform(.06,.12); k=rng.random()
            if k<.6:
                with m.push(T(x,y,z+J(.03)),RY(rng.uniform(0,6))): m.lathe(FE,[(0,0),(r*.7,0),(r,r*.5),(r*.95,r*1.2),(r*1.05,r*1.3),(r*.9,r*1.2),(0,r*.3)],12 if N else 6,tint=np.array((1.,.85,.72))*rng.uniform(.8,1.5)); m.tube(FE,[(-r,r*1.25,0),(0,r*2.0,0),(r,r*1.25,0)],.007,4)
            else: [m.tube(FE,[(x+J(.05),y+.012*i+.01,z-deep*.4),(x+J(.05),y+.012*i+.01,z+deep*.4)],.010,4,tint=(1.4,.9,.65)) for i in range(rng.integers(3,8))]
    elif kind=='spices':
        for x in along(rng,x0+.07,x1-.05,.135,.10):
            k=rng.random()
            if k<.72: jar(m,x,y,z+J(.015),min(low*.92,rng.uniform(.14,.27)),rng,MJ,[(1.15,1.12,1.02),(.55,.68,1.05),(1.1,.95,.55),(1.0,1.05,.9)][rng.integers(4)],rng.uniform(.24,.38),12,'cloth' if rng.random()<.6 else None,2 if rng.random()<.35 else 0)
            elif k<.88: flask(m,x,y,z,rng,min(low*.9,.24))
            else: m.box(GR,x-.06,y,z-.09,x+.05,y+rng.uniform(.06,.12),z+.09,skip='b',tint=(1.1,.9,.7))
    elif kind=='leather':
        for x in along(rng,x0+.12,x1-.10,.23): 
            if rng.random()<.5: lump(m,LE,(x,y+.06,z),.07,rng,np.array(LEATHER[rng.integers(5)])*1.5,(1,.9,.6),.06,8)
            else: roll(m,x,y+.055,z-deep*.45,z+deep*.5,rng.uniform(.04,.065),np.array((1.2,.85,.55))*rng.uniform(.6,1.2))
    elif kind=='baskets':
        for x in along(rng,x0+.18,x1-.15,.36): r=rng.uniform(.10,.18); [basket(m,x+J(.01),y+.05*j,z,r*(1-.04*j),min(low*.55,rng.uniform(.10,.2)),rng) for j in range(rng.integers(1,4))]
    elif kind=='wine':
        for x in along(rng,x0+.09,x1-.07,.16): flask(m,x,y,z+J(.03),rng,min(low*.85,rng.uniform(.2,.33)))
    elif kind=='wood':
        for x in along(rng,x0+.12,x1-.10,.25): r=rng.uniform(.07,.12); [bowl(m,x+J(.008),y+.03*j,z,r,c=np.array((1.6,1.3,.9))*rng.uniform(.7,1.1)) for j in range(rng.integers(1,6))]
    elif kind=='candles':
        for x in along(rng,x0+.10,x1-.08,.2):
            if rng.random()<.7: n=rng.integers(3,12); [m.tube(PL,[(x+.023*(i%4)-.03,y+.013+.023*(i//4),z-deep*.4+J(.01)),(x+.023*(i%4)-.03,y+.013+.023*(i//4),z+deep*rng.uniform(.1,.45))],.0105,5 if N else 3,tint=np.array((1.35,1.22,.85))*rng.uniform(.8,1.02),caps=True) for i in range(n if N else 2)]
            else: lump(m,PL,(x,y+.05,z),.07,rng,(1.1,.85,.4),(1,.7,1),.03,8)
def lamp(m,x,y,z):
    """iron lamp with three spouts on a hook"""
    m.tube(FE,[(x,y+.55,z),(x,y+.06,z)],.005,4)
    with m.push(T(x,y,z)): m.lathe(FE,[(0,0),(.045,.005),(.06,.03),(.05,.05),(0,.04)],9 if m.near else 5); [m.tube(FE,[(.04*np.sin(a),.035,.04*np.cos(a)),(.10*np.sin(a),.05,.10*np.cos(a))],[.014,.008],4) for a in(0,2.1,4.2)]
def room(kind,v):
    def f(m):
        rng=R_(5200+hash_(kind)+v*11); N=m.near; s=1 if (hash_(kind)+v)%2 else -1; zb=-2.34; X=1.24
        # back wall of limewashed boards or plaster, a door to the yard with daylight in it
        dx=s*.72; dw=.40; b=CRM if v%2 else WH; w=(.62,.58,.52)
        for a,c in(((-X,dx-dw),(dx+dw,X))): m.poly(b,B_(a*(1.45 if abs(a)==X else 1),0,c*(1.45 if abs(c)==X else 1),2.9),z=zb,tint=w)
        m.poly(b,B_(dx-dw,1.95,dx+dw,2.9),z=zb,tint=w)
        m.poly(WH,B_(dx-dw-.1,0,dx+dw+.1,2.0),z=zb-.045,tint=(2.3,2.2,1.95))      # the sunny wall of the yard
        leafy(m,dx+.12,.28,zb-.0,.16,rng) if rng.random()<.5 else jar(m,dx-.15,0,zb+.04,.42,rng)
        for q in(-1,1): m.box(DK,dx+q*(dw+.04)-.05,0,zb,dx+q*(dw+.04)+.05,2.0,zb+.06,skip='kb',tint=1.3)
        m.box(DK,dx-dw-.09,1.95,zb,dx+dw+.09,2.06,zb+.06,skip='k',tint=1.3)
        with m.push(T(dx+s*dw,0,zb+.05),RY(s*(.35+rng.uniform(0,.5)))): m.box(GR,min(0,-s*dw*1.9),.02,0,max(0,-s*dw*1.9),1.93,.035,skip='',tint=(.9,.75,.58))
        # shelves beside it, each board a little out of true, goods in uneven runs
        a,c=(-X+.05,dx-dw-.14) if s>0 else (dx+dw+.14,X-.05); ys=[.52,.98,1.40,1.80] if v%2 else [.80,1.28,1.72]
        for y in ys: y_=y+rng.normal(0,.02); board(m,GR,(a,y_,zb+.17),(c,y_+rng.normal(0,.014),zb+.17),.30,.03,rng,tint=(1.05,.88,.70)); ware(m,kind if rng.random()<.86 else 'pots',a,c,y_+.018,zb+.17,rng,.24,.34)
        [m.box(GR,q-.025,0,zb+.02,q+.025,ys[-1]+.3,zb+.30,skip='b',tint=(.95,.8,.62)) for q in(a+.02,c-.02)]
        # the side: a bench or table with the work of the trade, goods hung on the wall
        side=-s*(X-.03)
        with m.push(T(s*X,0,-1.72),RY(-s*pi/2)):      # now z points to the middle of the room
            m.poly(b,B_(-.66,0,.62,2.9),z=-.0,tint=np.array(w)*.95); 
            for x in along(rng,-.5,.5,.28,.2):
                l=rng.uniform(.25,.75); y=rng.uniform(1.55,2.05); m.tube(FE,[(x,y+.03,.0),(x,y+.02,.05)],.006,3); k=kind
                if k in('iron','candles','wood'): r=rng.uniform(.07,.12); m.tube(GR if k=='wood' else FE,[(x,y,.04),(x+rng.normal(0,.02),y-l,.05)],.010,4,tint=(1.3,1,.8)); m.box(FE,x-.05,y-l-.05,.03,x+.05,y-l+.02,.06) 
                elif k in('wool','cloth'): skein(m,x,y,.06,l,noflag(SEEN,DYE[rng.integers(len(DYE))],[WOAD,WELD]),rng,.05)
                elif k in('cheese','greens','bread','wine'): [lump(m,PL,(x+rng.normal(0,.02),y-.05-.045*i,.05),.032,rng,(1.25,1.1,.9) if rng.random()<.5 else (.95,.55,.32),(1,.9,1),.08,6) for i in range(rng.integers(5,11) if N else 2)]
                else: m.tube(LE,[(x-.02,y,.04),(x,y-l,.06),(x+.03,y,.04)],.011,4,tint=np.array((.9,.6,.4))*rng.uniform(.5,1.4))
        t=s*(X-.30)
        if v%2: 
            with m.push(T(t,0,-1.78)): m.box(GR,-.26,.66,-.44,.26,.71,.44,tint=(1.15,.98,.76)); [m.tube(GR,[(p*.2,0,q*.36),(p*.2,.67,q*.36)],.028,5) for p in(-1,1) for q in(-1,1)]; ware(m,kind,-.22,.22,.715,0,rng,.5,.3)
        else:
            with m.push(T(t+s*.05,0,-2.0)): cask(m,.72,.26,rng)
            with m.push(T(t-s*.02,0,-1.52)): sack(m,0,0,0,rng,.62)
        if kind=='wine': 
            for x in(-.55,0.): 
                with m.push(T(-s*.3+x,.30,-2.2),RX(pi/2)): cask(m,.7,.27,rng)
        lamp(m,-s*.35,2.02,-1.45)
    return f
# ------------------------------------------------------------------------------ out in the road
def restcart(v):
    """two-wheeled ox cart without its beasts: the pole on a forked prop, a chock at the wheel"""
    def f(m):
        keep=goods.ox; goods.ox=lambda *a,**k: None
        try:
            with m.push(T(0,0,-.6)): goods.cart(v)(m)
        finally: goods.ox=keep
        rng=R_(5400+v); m.tube(GR,[(.02,0,2.55),(.0,1.16,2.5)],.035,6 if m.near else 4,tint=(1,.85,.68)); [m.tube(GR,[(0,1.02,2.5),(q*.07,1.24,2.5)],.022,4) for q in(-1,1)]; m.box(GR,.74,0,-.02,.96,.12,.12,tint=.9)
        sack(m,-1.15,0,-.9,rng,.5,lean=.3) if v%2 else None
    return f
def load(v):
    """what porters set down to rest: bundles with their ropes, a yoke with two buckets, back baskets, a chest on poles"""
    def f(m):
        rng=R_(5500+v)
        if v==0: [sack(m,x,y,z,rng,.6,lean=l) for x,y,z,l in((-.3,0,0,.1),(.28,0,.06,-.12),(.0,0,-.38,0),(.02,.40,-.05,.5))]; coil(m,.62,.0,.3,.17,4,rng,.016)
        elif v==1: m.tube(GR,[(-.72,.34,.1),(0,.05,.24),(.72,.03,.30)],.028,6,tint=(1.2,1,.8)); [tub(m,x,z,.19,.34,rng,(.6,.75,.7)) for x,z in((-.55,.0),(.52,-.05))]
        elif v==2:
            for x,z,r in((-.28,0,.27),(.33,.1,.24),(.02,-.46,.25)): h=basket(m,x,0,z,r,.52,rng); fill(m,x,h,z,r*.9,rng,['cabbage','bean','onion'][int(r*100)%3])
            m.tube(LE,soft([(-.5,.30,.05),(-.58,.10,.30),(-.4,.02,.42),(-.2,.10,.34),(-.1,.34,.16)]),.014,4)
        elif v==3: chest(m,.9,.44,.46,rng); [m.tube(GR,[(-1.05,.32,z),(1.05,.34,z)],.030,6,tint=(1.15,.95,.75)) for z in(-.29,.29)]
        elif v==4: [bale(m,x,y,z,rng,.74,.44,.5,a) for x,y,z,a in((-.42,0,0,.1),(.42,0,-.05,-.15),(.0,.45,0,.3))]; m.tube(RO,soft([(.1,.9,.25),(.2,.5,.33),(.45,.02,.5),(.8,.012,.62),(1.05,.012,.45),(.9,.012,.3)]),.011,4)
        elif v==5:      # planks carried on the shoulder, laid across two trestles of stone
            for i in range(6): z=rng.normal(0,.10); board(m,GR,(-1.5+rng.normal(0,.12),.07+.034*i,z),(1.5+rng.normal(0,.12),.07+.034*i,z+rng.normal(0,.05)),.22,.03,rng,tint=np.array((1.45,1.2,.85))*rng.uniform(.75,1.1))
            [m.box(PF,x-.1,0,-.22,x+.1,.055,.22,tint=.9) for x in(-.9,.95)]
        else:           # jars in straw, a padded ring for the head on top
            for x,z in((-.28,0),(.06,.18),(.2,-.2),(-.08,-.3)): jar(m,x,0,z,rng.uniform(.38,.56),rng,handles=2)
            coil(m,.55,.0,.25,.10,3,rng,.03)
    return f
def timber(v):
    """beams and boards for a house in work, on bearers"""
    def f(m):
        rng=R_(5600+v); L=[3.6,2.8,4.4,3.2][v]; [m.tube(GR,[(x,.05,-.45),(x,.05,.45)],.055,5) for x in(-L*.3,L*.32)]; y=.10
        for r in range(2+v%2):
            n=4-r; 
            for i in range(n):
                w=rng.uniform(.16,.24); z=(i-(n-1)/2)*.27+rng.normal(0,.02); a=rng.normal(0,.03)
                with m.push(T(rng.normal(0,.18),y,z),RY(a),RX(rng.normal(0,.03))): m.box(DK if v%2 else GR,-L/2,0,-w/2,L/2,w*.95,w/2,skip='',tint=np.array((1.5,1.25,.95))*rng.uniform(.65,1.1))
            y+=.22
        for i in range(3): board(m,GR,(-L/2+.3+.1*i,y+.03*i,.05),(L/2-.5*i,y+.02+.03*i,rng.normal(0,.15)),.24,.03,rng,tint=(1.5,1.25,.9))
        for _ in range(26 if m.near else 0): x=rng.uniform(-L/2,L/2); z=rng.choice([-1,1])*rng.uniform(.4,.8); m.box(GR,x,0,z,x+rng.uniform(.03,.10),.008,z+rng.uniform(.02,.05),skip='b',tint=(1.9,1.5,1.0))
    return f
def stoneheap(v):
    """squared blocks and rubble before a wall in repair, a hand barrow, lime in a tub"""
    def f(m):
        rng=R_(5650+v); n=60 if m.near else 10
        for i in range(5+v): w,h,d=rng.uniform(.35,.7),rng.uniform(.25,.4),rng.uniform(.3,.45); x,z=rng.uniform(-.9,.2),rng.uniform(-.35,.35); y=0 if i<4 else .36; 
        k=0
        for x,y,z in((-.85,0,-.1),(-.30,0,.05),(-.62,.34,-.02),(-.95,0,.42),(.18,0,-.3))[:4+v%2]:
            w,h,d=rng.uniform(.42,.55),rng.uniform(.28,.34),rng.uniform(.32,.42)
            with m.push(T(x,y,z),RY(rng.normal(0,.12))): m.box(PF,-w/2,0,-d/2,w/2,h,d/2,skip='b',tint=rng.uniform(.9,1.25))
        for i in range(n): a=rng.uniform(0,6.28); q=np.sqrt(rng.random())*.62; r=rng.uniform(.05,.14)*(1 if m.near else 1.9); lump(m,'stone_rubble',(.65+q*np.cos(a),max(.02,.42*(1-q/.66))+r*.2,q*np.sin(a)*.8),r,rng,np.array((1.1,1.05,.95))*rng.uniform(.75,1.3),(1.2,.75,1),.3,6)
        lump(m,'stone_rubble',(.65,.05,0),.42,rng,(.9,.85,.76),(1.15,.85,.95),.25,10)
        if v%2: tub(m,-.2,.72,.24,.3,rng,None); lump(m,WH,(-.2,.27,.72),.2,rng,(1.2,1.2,1.15),(1,.4,1),.1)
        else: [m.tube(GR,[(-1.0,.10,z),(1.0,.12,z)],.026,5) for z in(.72,1.12)]; [board(m,GR,(x,.13,.70),(x+.02,.13,1.14),.17,.022,rng) for x in(-.45,-.25,-.05,.15,.35)]
    return f
def rollcask(v):
    """a cask on its side on the way to the cellar, another waiting, two poles as a ramp"""
    def f(m):
        rng=R_(5700+v); r=[.31,.27,.36][v]; h=r*2.9
        with m.push(T(-h/2,r,0),RY(rng.normal(0,.2)),RZ(-pi/2)): cask(m,h,r,rng)
        m.box(GR,-.12,0,r*.75,.12,.09,r*.75+.12,tint=.8)
        if v!=1:
            with m.push(T(.78,0,-.35)): cask(m,h,r,rng)
        if v==2: [m.tube(GR,[(-.35+.7*q,.04,-.5),(-.3+.6*q,.10,-1.7)],.05,5) for q in(0,1)]
        if v==1: m.tube(GR,[(.5,.02,.5),(.9,.04,-.6)],.03,5)
    return f
def trestle(v):
    """a board on trestles out in the street, goods on it and under it"""
    def f(m):
        rng=R_(5750+v); kind=['greens','pots','bread','cloth','iron','cheese','shoes','baskets','wood'][v]; W=rng.uniform(1.5,2.1); y=.76
        for i in range(3): board(m,GR,(-W/2+rng.normal(0,.05),y,(i-1)*.24),(W/2+rng.normal(0,.05),y+rng.normal(0,.006),(i-1)*.24),.232,.034,rng,tint=(1.15,.98,.76))
        for x in(-W/2+.28,W/2-.28): [m.tube(GR,[(x+q*.02,y-.02,q*.12),(x+rng.normal(0,.03),0,q*.36)],.027,5) for q in(-1,1)]; m.tube(GR,[(x,.34,-.25),(x,.34,.25)],.020,4)
        for z in(-.21,.20): ware(m,kind,-W/2+.03,W/2-.05,y+.018,z,rng,.26,.3)
        if v%3==0: G=over(flat((y+.03,.34)),-W/2+.1,W*.8,.45,.0,rng,d=.07,gather=.95); put(m,thin(G,m.near),np.array(LINEN[rng.integers(3)])*.9)
        low=rng.integers(3)
        if low==0: h=basket(m,-.3,0,.05,.25,.34,rng); fill(m,-.3,h,.05,.22,rng,'onion')
        elif low==1: sack(m,.35,0,0,rng,.5); basket(m,-.35,0,.1,.24,.3,rng)
        else: m.box(GR,-.5,0,-.2,.15,.32,.2,tint=(1.05,.9,.7))
        if v%2: 
            X=rng.choice([-1,1])*(W/2+.33); h=basket(m,X,0,.1,.26,.36,rng); ware(m,kind if kind!='cloth' else 'wool',X-.18,X+.18,.30,.1,rng,.2,.3)
    return f
def heapbaskets(v):
    def f(m):
        rng=R_(5800+v); k=[5,7,4][v]
        for i in range(k): a=i*2.4; q=.30*np.sqrt(i); x,z=q*np.cos(a),q*np.sin(a)*.8; r=rng.uniform(.17,.27); h=basket(m,x,0,z,r,rng.uniform(.2,.45),rng); fill(m,x,h,z,r*.86,rng,['cabbage','onion','bean','egg','nut','lemon','garlic'][(i+v*2)%7]) if rng.random()<.72 else None
        with m.push(T(.75,.24,.15),RX(pi/2-.2),RY(.4)): basket(m,0,0,0,.24,.34,rng)
    return f
def winch(v):
    """beam over an upper window with pulley and rope: sacks, wood and wine go up to the loft"""
    def f(m):
        rng=R_(5850+v); o=.95; m.box(GR,-.055,-.06,-.1,.055,.07,o+.18,tint=(1.1,.92,.72)); m.tube(GR,[(0,-.62,.02),(0,-.07,o*.62)],.035,5); 
        with m.push(T(0,-.20,o),RY(pi/2),RX(pi/2)): m.lathe(GR,[(.02,-.03),(.11,-.03),(.085,0),(.11,.03),(.02,.03)],14 if m.near else 6,tint=(1.3,1.1,.85))
        m.tube(FE,[(0,-.05,o),(.05,-.12,o),(.05,-.20,o)],.010,4); l=[1.3,2.2,.9][v]; m.tube(RO,[(0,-.20,o+.10),(.01,-.2-l,o+.10)],.011,4); m.tube(RO,soft([(0,-.20,o-.10),(.01,-.2-l*.35,o*.72),(.03,-.2-l*.5,o*.35),(.03,-.1-l*.35,.03)]),.011,4)
        if v==0: basket(m,.01,-.2-l-.34,o+.10,.21,.28,rng); m.tube(RO,[(-.19,-.2-l-.07,o+.1),(.01,-.2-l,o+.1),(.21,-.2-l-.07,o+.1)],.009,4)
        elif v==1: m.tube(FE,[(.01,-.2-l,o+.10),(.03,-.26-l,o+.12),(-.03,-.31-l,o+.12),(-.05,-.25-l,o+.12)],.011,4)
        else: sack(m,.01,-.2-l-.60,o+.10,rng,.58)
    return f
def rut(kind,v):
    """straw, dung and mud drawn out along the wheel lines, 1.4 m long"""
    def f(m):
        rng=R_(5900+v+40*(kind=='mud')); N=m.near
        if kind=='straw':
            for i in range(95 if N else 16): x=rng.uniform(-.8,.8); z=rng.normal(0,.10); a=rng.normal(0,.5); l=rng.uniform(.05,.15)*(1 if N else 2.2); y=.006+.02*rng.random(); u=np.array([np.cos(a),rng.normal(0,.08),np.sin(a)])*l; n_=np.array([-np.sin(a),0,np.cos(a)])*.004*(1 if N else 4); p=np.array([x,y,z]); m.add('rope',[p-u-n_,p+u-n_,p+u+n_,p-u+n_],[[0,2,1],[0,3,2]],tint=np.array((1.25,1.02,.58))*rng.uniform(.45,1.05))
        else:
            for i in range(9 if N else 4): x=rng.uniform(-.8,.8); lump(m,'earth',(x,.0,rng.normal(0,.05)),rng.uniform(.05,.15),rng,np.array((.75,.62,.45))*rng.uniform(.7,1.1),(1.9,.16,.75),.25,7)
    return f
def pool(v):
    """spilt water in a low place, a wet rim round it"""
    def f(m):
        rng=R_(5950+v); n=26 if m.near else 9; a=np.linspace(0,2*pi,n+1)[:-1]; q=rng.uniform(0,6.28,4); r=[.42,.62,.85][v]*(1+.22*np.sin(a*2+q[0])+.14*np.sin(a*3+q[1])+.07*np.sin(a*7+q[2])); g=Polygon(np.c_[r*np.cos(a),r*np.sin(a)*rng.uniform(.55,.8)])
        m.poly('earth',g.buffer(.09),.006,plane='xz',tint=(.34,.29,.23)); m.poly('glass_dark',g,.012,plane='xz',tint=(1.5,1.25,.95))
    return f
# ------------------------------------------------------------------------------ the Mercato Vecchio
def changer(v):
    """money changer's table: green cloth, scales, little bags, piles of coin, a book; a bench behind"""
    def f(m):
        rng=R_(6000+v); W=1.25; y=.80; board(m,GR,(-W/2,y,0),(W/2,y,0),.66,.035,rng); [m.tube(GR,[(x,y,z),(x*1.04,0,z*1.15)],.03,5) for x in(-.52,.52) for z in(-.24,.24)]
        G=over(flat((y+.03,.33)),-W/2-.03,W+.06,.50,.0,rng,d=.07,gather=.97); g,l=folds(finer(G,9 if m.near else 4,30 if m.near else 7),rng,G[...,1].max(),W,.03); m.grid(CL,g,tint=np.ones(g.shape)*l*np.array([(.22,.34,.20),(.30,.16,.12)][v])); m.box(CL,-W/2-.03,y+.02,-.33,W/2+.03,y+.032,.34,skip='b',tint=[(.24,.37,.22),(.33,.17,.13)][v])
        for i in range(16 if m.near else 4): x,z=rng.uniform(-.5,.35),rng.uniform(-.2,.25); [m.box('gold' if i%3==0 else FE,x-.009,y+.033+.004*j,z-.009,x+.009,y+.036+.004*j,z+.009,skip='b',tint=(1.2,1.1,.9)) for j in range(rng.integers(1,7) if m.near else 1)]
        [lump(m,LE,(x,y+.08,z),.055,rng,(1.1,.8,.5),(1,1.1,1),.1,8) for x,z in((.45,-.12),(.52,.05),(.38,.0))]; m.box(LE,-.56,y+.033,-.22,-.28,y+.075,-.02,tint=(.9,.55,.35)); m.box(CV,-.55,y+.04,-.215,-.285,y+.07,-.015,tint=(1.3,1.25,1.1))
        m.tube(FE,[(.1,y+.03,.1),(.1,y+.36,.1)],.007,5); m.tube(FE,[(-.06,y+.35,.1),(.1,y+.365,.1),(.26,y+.35,.1)],.005,4)
        for q in(-1,1): bowl(m,.1+q*.16,y+.12,.1,.055,'gold',(.8,.7,.6),.3); [m.tube(RO,[(.1+q*.16+.05*np.sin(b),y+.137,.1+.05*np.cos(b)),(.1+q*.16,y+.35,.1)],.002,3) for b in(0,2.1,4.2)]
        board(m,GR,(-.5,.43,-.72),(.5,.43,-.72),.26,.04,rng); [m.tube(GR,[(x,.42,-.72+q*.05),(x,0,-.72+q*.13)],.022,4) for x in(-.4,.4) for q in(-1,1)]
    return f
def birdseller(v):
    """wicker cages hung on a frame and piled on the ground: larks, starlings, finches"""
    def f(m):
        rng=R_(6020+v); W=1.9; [m.tube(GR,[(x*1.02,0,z),(x,2.05,0)],.025,5) for x in(-W/2,W/2) for z in(-.42,.42)]; [m.tube(GR,[(-W/2-.1,y,0),(W/2+.1,y+.01,0)],.020,5) for y in(2.03,1.25)]
        def one(x,y,z,h,r):
            n=14 if m.near else 6; a=np.linspace(0,2*pi,n+1); t=np.linspace(0,1,6 if m.near else 3); R=r*np.interp(t,[0,.55,.8,.95,1],[1,1,.75,.35,.05]); [m.tube(GR,np.c_[x+R*np.sin(b),y+h*t,z+R*np.cos(b)],.0045 if m.near else .011,3,tint=(1.35,1.1,.75)) for b in a[:-1]]; [m.tube(GR,np.c_[x+r*np.sin(a),np.full(n+1,y+h*q),z+r*np.cos(a)],.008,4,tint=(1.2,1,.7)) for q in(0,.5)]
            with m.push(T(x,y,z)): m.lathe(GR,[(0,0),(r,0),(r,.012),(0,.014)],n,tint=(1,.85,.6))
            [lump(m,PL,(x+rng.normal(0,r*.4),y+rng.uniform(.06,h*.5),z+rng.normal(0,r*.4)),.030,rng,[(.9,.72,.25),(.45,.38,.30),(.30,.28,.28),(.5,.3,.2)][rng.integers(4)],(.8,.9,1.5),.05,6) for _ in range(rng.integers(1,5))]
        for yy in(2.03,1.25):
            for x in along(rng,-W/2+.1,W/2-.1,.40,.2): h,r=rng.uniform(.24,.42),rng.uniform(.11,.17); m.tube(RO,[(x,yy,0),(x,yy-.10,0)],.005,3); one(x,yy-.10-h,rng.normal(0,.03),h,r)
        for x,y,z in((-.5,0,.5),(-.1,0,.62),(.45,0,.45),(-.3,.34,.55)): one(x,y,z,.33,.18)
    return f
def pulpit(v):
    """small stone pulpit on a church front, five sides on brackets, a door behind it"""
    def f(m):
        a=np.linspace(-pi/2,pi/2,6); q=lambda r: [(r*np.sin(b),r*np.cos(b)*.95) for b in a]; y=2.35
        for r0,y0,y1 in((.50,y-.75,y-.55),(.68,y-.55,y-.35),(.86,y-.35,y-.15),(.98,y-.15,y)): m.prism(PF,[(r0*np.sin(b),max(0,r0*np.cos(b)*.95)) for b in a]+[],y0,y1,bottom=True,tint=1.05)
        for i in range(5):
            A,B=q(.90)[i],q(.90)[i+1]; L=np.hypot(B[0]-A[0],B[1]-A[1])
            with m.push(wallframe((A[0],A[1]),(B[0],B[1]),y)): m.box('trim_serena',0,0,-.10,L,.95,0,skip='b'); m.extrude('trim_serena',B_(.05,.10,L-.05,.85).difference(B_(.11,.16,L-.11,.79)),0,.03); m.extrude('trim_serena',Point(L/2,.475).buffer(.15,10).difference(Point(L/2,.475).buffer(.10,10)),0,.025); m.box('trim_serena',-.05,.95,-.14,L+.05,1.06,.06)
        m.extrude(PF,round_arch(0,y,.95,2.05,10).buffer(.16).difference(round_arch(0,y-.3,.95,2.35,10)).intersection(B_(-2,y,2,9)),0,.07); m.poly(DK,round_arch(0,y,.95,2.05,10),.012,tint=(1.3,1.1,.9))
    return f
def tromba(v):
    """the Madonna della Tromba: gothic tabernacle on a corner, painted panel behind a low iron rail, lamp burning by day"""
    def f(m):
        ST_='trim_serena'; y=1.05; W=1.75; m.box(PF,-W/2-.12,0,0,W/2+.12,y-.14,.72,skip='kb'); m.box(ST_,-W/2-.2,y-.14,0,W/2+.2,y,.82)
        for s in(-1,1):
            t=np.linspace(0,1,26 if m.near else 7); [m.tube(ST_,np.c_[s*(W/2-.10)+.045*np.cos(t*14+k),y+.14+1.75*t,.60+.045*np.sin(t*14+k)],.055,6 if m.near else 4) for k in(0,pi)]; m.box(ST_,s*(W/2-.10)-.13,y,.47,s*(W/2-.10)+.13,y+.14,.73); m.box(ST_,s*(W/2-.10)-.14,y+1.89,.46,s*(W/2-.10)+.14,y+2.07,.74); m.box(ST_,s*(W/2-.10)-.12,y+2.07,0,s*(W/2-.10)+.12,y+2.25,.72)
        g=pointed_arch(0,y+2.0,W-.44,1.0) if 'pointed_arch' in globals() else round_arch(0,y+1.6,W-.44,1.35,14); tri=Polygon([(-W/2-.05,y+2.25),(W/2+.05,y+2.25),(0,y+4.0)])
        with m.push(T(0,0,.58)): m.extrude(ST_,tri.difference(g),0,.14,back=True); m.extrude(ST_,tri.buffer(.07,join_style=2).difference(tri),0,.20,back=True); m.extrude(ST_,Point(0,y+3.15).buffer(.17,10).difference(Point(0,y+3.15).buffer(.11,10)),.14,.18)
        for s in(-1,1): m.add('roof_lead',[(0,y+4.05,0),(0,y+4.05,.80),(s*(W/2+.15),y+2.22,.80),(s*(W/2+.15),y+2.22,0)],[[0,1,2],[0,2,3]] if s>0 else [[2,1,0],[3,2,0]])
        for k in range(7): u=k/7; [lump(m,ST_,(s*(W/2+.1)*(1-u),y+2.35+1.75*u,.72),.055,R_(k),(1,1,1),(1,1.3,.7),.25,6) for s in(-1,1)]
        # the painting: blue mantle, gold ground, two angels
        p=.03; m.poly('gold',B_(-W/2+.1,y+.05,W/2-.1,y+2.3),p,tint=(.75,.62,.45)); m.poly(PL,Polygon([(-.55,y+.05),(.55,y+.05),(.42,y+.9),(.22,y+1.35),(0,y+1.78),(-.22,y+1.35),(-.42,y+.9)]),p+.006,tint=(.14,.20,.42)); m.poly(PL,Point(0,y+1.48).buffer(.13,10),p+.014,tint=(1.15,.82,.62)); m.extrude('gold',Point(0,y+1.50).buffer(.25,14).difference(Point(0,y+1.5).buffer(.17,14)),p+.007,p+.016)
        m.poly(PL,U([Point(.17,y+1.0).buffer(.09,8),Polygon([(.05,y+.55),(.30,y+.60),(.26,y+.95),(.10,y+.93)])]),p+.018,tint=(1.1,.75,.5)); m.poly(PL,Polygon([(-.16,y+.3),(.16,y+.3),(.10,y+1.25),(-.10,y+1.25)]),p+.012,tint=(.75,.18,.15))
        for s in(-1,1): m.poly(PL,U([Point(s*.55,y+1.25).buffer(.075,8)]),p+.014,tint=(1.1,.8,.6)); m.poly(PL,Polygon([(s*.42,y+.5),(s*.68,y+.5),(s*.63,y+1.17),(s*.48,y+1.17)][::s]),p+.010,tint=(.70,.35,.28) if s>0 else (.35,.45,.30))
        for x in np.linspace(-W/2+.28,W/2-.28,11 if m.near else 5): m.tube(FE,[(x,y,.70),(x,y+.42,.70),(x,y+.50,.70)],.009,4)
        m.tube(FE,[(-W/2+.25,y+.40,.70),(W/2-.25,y+.40,.70)],.011,5); m.tube(FE,[(0,y+2.3,.40),(0,y+1.95,.40)],.006,4)
        with m.push(T(0,y+1.82,.40)): m.lathe('glass_window',[(0,0),(.045,.01),(.06,.09),(.05,.12)],9 if m.near else 5,tint=(1.4,.9,.45))
        r=R_(6050); [leafy(m,x,y+.02,.48,.12,r) for x in(-.5,.5)]; [m.tube(PL,[(x,y,.5),(x,y+rng_,.5)],.016,6,tint=(1.3,1.2,.9),caps=True) for x,rng_ in((-.28,.28),(-.2,.2),(.24,.24))]
    return f
MORE={'changer':(changer,2),'birdseller':(birdseller,2),'pulpit':(pulpit,1),'tromba':(tromba,1),'l_pool':(pool,3),**{f'r_{k}':(lambda v,k=k:room(k,v),2) for k in KINDS},'cart':(restcart,5),'load':(load,7),'timber':(timber,4),'stoneheap':(stoneheap,3),'rollcask':(rollcask,3),'trestle':(trestle,9),'heapbaskets':(heapbaskets,3),'winch':(winch,3),
      'l_rut':(lambda v:rut('straw',v),4),'l_mud':(lambda v:rut('mud',v),3)}
wares.V.update(MORE); wares.PARTS.update({(f'{k}.{i}'):f(i) for k,(f,n) in MORE.items() for i in range(n)})
