"""Third helping for the streets: what makes a trade known at a glance (docs/STREET_LIFE.md). Dyers [G W], smiths [G], cheesemongers [G], cloth merchants [G], the old market [L G], poor lanes [G E], the working bridge [G].
Forms are estimates [E] after general knowledge of hand trades. Things at a wall: origin at the foot of the wall, z away from it. Things in the road: origin in the middle."""
import goods,wares,yard
from yard import *
CRIMSON=wares.CRIMSON; DY=[MADDER,WOAD,WELD,CRIMSON,GREEN,WALNUT]; WET=.80; EM='ember'
COPPER=(1.25,.72,.46)
def wetcloth(m,f,x0,w,front,back,rng,c,top,deep=.07,d=.08):
    """heavy wet wool over a bar: darker, in few deep folds"""
    G=over(f,x0,w,front,back,rng,d=d,gather=.9,round_=.035,ragged=.05,steps=300,wind=.12); i0=int(np.argmax(G[...,1].mean(1))); cols=int(w*(20 if m.near else 8))+3
    for part,hh in((G[:i0+1],back),(G[i0:],front)):
        if len(part)<2: continue
        g,l=folds(finer(part,max(3,int(hh*(6 if m.near else 2))+2),cols),rng,part[...,1].max(),w,deep); y=g[...,1:2]; m.grid(CL,g,tint=np.ones(g.shape)*l*np.array(c)*WET*(1-.25*np.clip((.8-(y-y.min()))/.8,0,1)))
def fire(m,x,y,z,r,rng):
    """embers and burning billets"""
    for i in range(26 if m.near else 5): a=rng.uniform(0,6.28); q=r*np.sqrt(rng.random()); lump(m,EM,(x+q*np.cos(a),y+.03+.05*(1-q/r)*rng.random(),z+q*.7*np.sin(a)),rng.uniform(.025,.055),rng,np.array((1.,.42,.10))*rng.uniform(.25,1.),(1.2,.8,1),.2,6)
    for i in range(5 if m.near else 2): a=rng.uniform(0,6.28); m.tube(DK,[(x+r*np.cos(a),y+.02,z+r*.8*np.sin(a)),(x-.2*r*np.cos(a),y+.10,z)],.030,6 if m.near else 4,tint=(.25,.2,.18),caps=True)
def vat(v):
    """a dyer's copper in its brick hearth, the fire under it, a reel on two posts that draws the cloth through the bath"""
    def f(m):
        rng=R_(7000+v); c=DY[[0,1,2,3][v]]; zc=.95; R=.42; H=.74; n=22 if m.near else 9; a=np.linspace(0,2*pi,n+1)
        # hearth of small bricks, lime washed once, black above the fire mouth
        for j in range(11 if m.near else 1):
            y0=j*.078 if m.near else 0; y1=y0+(.072 if m.near else H); k=17
            for i in range(k if m.near else 1):
                if not m.near: m.lathe('brick_medieval',[(R+.17,0),(R+.13,H)],n); break
                b0,b1=(i+.5*(j%2))/k*2*pi+.012,(i+1+.5*(j%2))/k*2*pi-.012; am=(b0+b1)/2; dx=np.angle(np.exp(1j*(am-0))); r1=R+.17-.05*j/11+rng.normal(0,.006)
                if abs(dx)<.50 and j<5: continue
                t=.62 if abs(dx)<.8 and j<9 else 1.; P=[(r*np.sin(b),y,zc+r*np.cos(b)) for y in(y0,y1) for b,r in((b0,r1),(b1,r1))]; Q=[(r*np.sin(b),y1,zc+r*np.cos(b)) for b,r in((b0,r1),(b1,r1),(b1,r1-.14),(b0,r1-.14))]; ct=np.array((1,1,1))*rng.uniform(.72,1.15)*t
                m.add('brick_medieval',P,[[0,1,3],[0,3,2]],tint=ct); m.add('brick_medieval',Q,[[0,1,2],[0,2,3]],tint=ct*.95)
        m.lathe('earth',[(R+.12,0),(R+.09,H-.02),(R+.02,H)],n,tint=(.55,.45,.36)) if m.near else None
        m.box('interior',-.26,0,zc+.24,.26,.34,zc+R+.10,skip='b'); fire(m,0,.02,zc+R+.14,.19,rng)
        with m.push(T(0,0,zc)):
            m.lathe('bronze_verdigris',[(R+.0,H-.10),(R+.07,H+.10),(R+.10,H+.12),(R+.09,H+.14),(R+.01,H+.11),(R-.04,H-.06),(R-.05,H-.16)],n,tint=COPPER); m.lathe(MJ,[(R-.02,H-.02),(0,H-.02)],n,tint=np.array(c)*.55)
        # the reel
        for s in(-1,1): m.tube(GR,[(s*.72,0,zc-.02),(s*.70,2.05,zc)],.045,7 if m.near else 4,tint=(1,.85,.7)); m.tube(GR,[(s*.70,1.3,zc),(s*.74,0,zc-.55)],.028,5)
        m.tube(GR,[(-.82,1.82,zc),(.98,1.82,zc)],.035,6); [m.tube(GR,[(-.55,1.82+.17*np.sin(q),zc+.17*np.cos(q)),(.55,1.82+.17*np.sin(q),zc+.17*np.cos(q))],.018,4) for q in np.arange(6)*pi/3+.2*v]; m.tube(FE,[(.98,1.82,zc),(.98,1.60,zc),(1.14,1.60,zc)],.012,4)
        wetcloth(m,lambda q:(np.full(np.shape(q),1.99),np.full(np.shape(q),zc)),-.30,.62,1.22,1.20,rng,c,2.0,.05)
        m.tube(GR,[(.15,H-.0,zc-.1),(-.58,1.35,zc+.5)],.018,5)
        [m.tube(BR,[(-1.0+.07*i,.05+.06*(i%2),.25),(-.95+.07*i,.05+.06*(i%2),1.0)],.04,6 if m.near else 4,tint=np.array((1,.85,.66))*rng.uniform(.6,1.1),caps=True) for i in range(5)]
    return f
def dyetub(v):
    """wide low tubs of colour, cloth steeping and hanging over the rim, a paddle"""
    def f(m):
        rng=R_(7040+v); c=DY[[1,0,2,4,3,0][v]]; c2=DY[[2,5,1,1,0,3][v]]
        L=[[(-.55,.72,.50,.55,c),(.62,.60,.40,.48,c2)],[(0,.80,.62,.50,c)],[(-.70,.55,.38,.60,c),(.15,.85,.48,.45,c),(.98,.55,.34,.52,c2)]][v%3]
        for i,(x,z,r,h,k) in enumerate(L):
            tub(m,x,z,r,h,rng,np.array(k)*1.5); m.add(MJ,[(x+r*.945*np.sin(q),h*.725,z+r*.945*np.cos(q)) for q in np.linspace(0,2*pi,18)[:-1]],[[0,j,j+1] for j in range(1,16)],tint=np.array(k)*.55)
            if i==v%len(L): 
                g=over(flat((h+.03,z+r-.02)),x-r*.72,r*1.5,h*.72,.18,rng,d=.06,gather=.86,round_=.02); g[...,2]-=0; put(m,thin(g,m.near),np.array(k)*WET)
                [lump(m,CL,(x+rng.normal(0,r*.3),h*.73,z+rng.normal(0,r*.25)),r*.34,rng,np.array(k)*WET,(1.3,.28,1),.4,12 if m.near else 6,4) for _ in range(3)]
            m.tube(GR,[(x+.1,h*.4,z-.1),(x+r*.7,h+.62,z-r*.9)],.016,5,tint=np.array(k)*1.3+.3)
        m.tube(GR,[(-1.05 if v%3==2 else .2,0,.10),(-1.0 if v%3==2 else .25,1.5,.03)],.018,5,tint=np.array(c)+.3)
    return f
def dripbar(v):
    """a horse of poles in the road or at the wall with a heavy length of wet cloth over it"""
    def f(m):
        rng=R_(7080+v); W=[1.7,2.3,1.5,2.0][v]; H=[1.35,1.5,1.25,1.6][v]; c=DY[[1,0,2,5][v]]
        for s in(-1,1): [m.tube(GR,[(s*(W/2+.05),H,0),(s*(W/2+.10),0,q*.42)],.034,6 if m.near else 4,tint=(.95,.8,.66)) for q in(-1,1)]; m.tube(GR,[(s*(W/2+.08),.45,-.28),(s*(W/2+.08),.45,.28)],.022,4)
        m.tube(DK,[(-W/2-.18,H+.03,0),(0,H-.0,.0),(W/2+.18,H+.03,0)],.036,6 if m.near else 4,tint=(1.1,.95,.75)); w1=W*rng.uniform(.5,.62)
        wetcloth(m,flat((H+.035,0)),-W/2+.08,w1,H*rng.uniform(.66,.86),H*rng.uniform(.5,.8),rng,c,H); wetcloth(m,flat((H+.035,0)),-W/2+.12+w1,W-w1-.24,H*rng.uniform(.4,.66),H*.5,rng,DY[[2,1,0,1][v]] if v!=1 else c,H)
    return f
def dyestuff(v):
    """sacks of madder root, sheaves of weld, balls of woad, alum in lumps"""
    def f(m):
        rng=R_(7120+v)
        for i,(x,z) in enumerate(((-.55,.34),(.0,.30),(-.25,.78))[:3 if v else 2]):
            sack(m,x,0,z,rng,.66) if (i+v)%3==2 else None
            if (i+v)%3<2:
                a=np.linspace(0,2*pi,17 if m.near else 7); t=np.array([0,.06,.4,.8,1,1.02,.9]); r=.27*np.array([.5,.9,1.08,.98,1.0,1.1,1.16]); m.grid(CL,np.array([np.c_[x+q*np.sin(a)*(1+.05*np.sin(a*5+i)),np.full(len(a),.52*s),z+q*np.cos(a)] for q,s in zip(r,t)]),tint=(.80,.68,.47)); k=(i+v)%3; c=[(.52,.16,.08),(.20,.28,.42)][k]; lump(m,'sand' if k==0 else CL,(x,.40,z),.245,rng,c,(1,.42,1),.06)
                [lump(m,CL,(x+rng.normal(0,.1),.50+rng.normal(0,.02),z+rng.normal(0,.1)),.045 if k else .02,rng,np.array(c)*rng.uniform(.7,1.2),(1,1,1) if k else (2.2,.6,.6),.15,7) for _ in range(16 if m.near else 2)]
        for j in range([3,5][v]):      # sheaves of weld
            x0=.62+.12*(j%3); z0=.25+.22*(j%2); [m.tube(PL,[(x0+rng.normal(0,.03),.03+.10*(j//2),z0+rng.normal(0,.03)),(x0+rng.normal(0,.05),.06+.10*(j//2)+rng.normal(0,.02),z0+.45),(x0+rng.normal(0,.10),.07+.10*(j//2)+rng.normal(0,.04),z0+.92)],.006,3,tint=np.array((1.15,.98,.35))*rng.uniform(.7,1.2)) for _ in range(34 if m.near else 3)]
    return f
def l_dye(v):
    """dye water that has run over the paving to the gutter and dried at the edges"""
    def f(m):
        rng=R_(7160+v); c=np.array(DY[v%5]); n=26 if m.near else 8; x=np.linspace(-1.7,1.7,n); z=.16*np.sin(x*1.5+v)+.07*np.sin(x*4.1+2*v); w=(.055+.035*np.sin(x*2.3+v*2)+.018*np.sin(x*7+v))*np.clip((1.75-np.abs(x))*2,0,1)+.004
        for k,y,t in((1.75,.005,c*.55+.16),(1.0,.009,c*.75)): q=Polygon(np.r_[np.c_[x,z-w*k],np.c_[x,z+w*k][::-1]]).buffer(0); [m.poly('earth' if k>1 else 'glass_dark',g,y,plane='xz',tint=np.array(t)*(1. if k>1 else 1.8)) for g in geoms(q)]
        for _ in range(7 if m.near else 0): r=rng.uniform(.02,.10); xx=rng.uniform(-1.3,1.3); g=Point(xx,np.interp(xx,x,z)+rng.choice([-1,1])*rng.uniform(.2,.45)).buffer(r,5); m.poly('earth',AF.scale(g,1.4,.8),.006,plane='xz',tint=c*.6+.12)
    return f
# ------------------------------------------------------------------------------ smiths
def forge(v):
    """a brick hearth under a hood at the mouth of the shop, coals alight, the bellows behind, an anvil on its block"""
    def f(m):
        rng=R_(7200+v); s=-1 if v else 1; W=1.15; B='brick_medieval'; x0=s*.35
        m.box(B,x0-W/2,0,.05,x0+W/2,.78,.86,tint=(.50,.42,.38)); m.box(B,x0-W/2-.03,.78,.02,x0+W/2+.03,.85,.90,tint=(.38,.33,.31)); [m.box(B,x0+q*(W/2-.05)-.05,.85,.05,x0+q*(W/2-.05)+.05,1.0,.86,tint=(.35,.3,.28)) for q in(-1,1)]
        m.box('interior',x0-.25,.08,.80,x0+.25,.5,.87); lump(m,'interior',(x0,.90,.46),.33,rng,(.3,.3,.3),(1.2,.28,.9),.2,14); fire(m,x0,.95,.48,.20,rng)
        P=lambda y,w,d:[(x0-w/2,y,.02),(x0+w/2,y,.02),(x0+w/2,y,d),(x0-w/2,y,d)]      # hood of wattle and clay, black
        a,b=P(1.62,W+.1,.95),P(2.75,.42,.34); ny=2 if not m.near else 9; Gh=np.array([[np.array(p)*(1-t)+np.array(q)*t+[0,rng.normal(0,.008),0] for p,q in zip((a[0],a[3],a[2],a[1]),(b[0],b[3],b[2],b[1]))] for t in np.linspace(0,1,ny)]); [m.grid('wall_plaster_grey',Gh[:,i:i+2],tint=np.array((.52,.46,.41))*np.linspace(.55,1.,ny)[:,None,None]*np.ones((ny,2,3))) for i in range(3)]; Gi=(Gh-[x0,0,.0])*[.94,1,.94]+[x0,0,.0]; [m.grid('interior',Gi[:,i:i+2],flip=True) for i in range(3)]; [m.tube(FE,[(x0+q*W/2,1.62,.92),(x0+q*W/2,.85,.84)],.016,5) for q in(-1,1)]
        m.tube(FE,[(x0-.05,.97,.5),(x0+s*.30,1.02,.9),(x0+s*.42,1.03,1.25)],.012,5); m.tube(EM,[(x0-.12,.96,.44),(x0-.05,.97,.5)],.013,5,tint=(1,.5,.15))
        ax=-s*.72; m.tube(BR,[(ax,0,.95),(ax,.36,.95)],[.21,.19],12 if m.near else 6,tint=(.85,.72,.6),caps=True); m.box(FE,ax-.13,.36,.88,ax+.13,.41,1.02); m.box(FE,ax-.07,.41,.91,ax+.07,.52,.99); m.box(FE,ax-.17,.52,.88,ax+.15,.62,1.02,tint=(1.7,1.7,1.75)); m.tube(FE,[(ax+.15,.585,.95),(ax+.27,.595,.95),(ax+.36,.605,.95)],[.05,.035,.008],8 if m.near else 4,tint=(1.5,1.5,1.5))
        tub(m,-s*1.15,.45,.20,.42,rng,(.5,.55,.5))
        [m.tube(FE,[(x0-.45+.09*i,1.42,.06),(x0-.45+.09*i,1.42-rng.uniform(.3,.5),.07)],.008,4) for i in range(9)]; m.tube(FE,[(x0-.5,1.42,.05),(x0+.35,1.42,.05)],.009,4)
    return f
def ironbars(v):
    """bars, hoops and rods leaning and lying before the door"""
    def f(m):
        rng=R_(7230+v); [m.tube(FE,[(-.9+.085*i+rng.normal(0,.01),0,.42+rng.normal(0,.04)),(-.75+.07*i+rng.normal(0,.03),rng.uniform(1.7,2.9),.04)],rng.uniform(.009,.016),4,tint=np.array((1.5,1.05,.75))*rng.uniform(.6,1.1)) for i in range(13 if v else 9)]
        for j in range(9): y=.02+.026*(j//4); z=.35+.07*(j%4)+rng.normal(0,.008); m.box(FE,-.1+rng.normal(0,.05),y,z-.02,1.45+rng.normal(0,.08),y+.022,z+.02,tint=np.array((1.5,1.0,.7))*rng.uniform(.7,1.1))
        a=np.linspace(0,2*pi,25 if m.near else 9); [m.tube(FE,np.c_[1.0+.05*i+.42*np.cos(a)*.98,.44+.42*np.sin(a),.06+.05*i+.12*(1-np.sin(a))*.5],.012,4,tint=(1.4,.95,.65)) for i in range(3)]
        if v: chain_=[(.2+.05*np.sin(t*2.2),.02,.75+.03*t) for t in range(12)]; m.tube(FE,soft(chain_),.016,5)
    return f
def scrap(v):
    """heap of old iron: broken pots, hinges, ploughshares, horseshoes, bent bars"""
    def f(m):
        rng=R_(7260+v); c=lambda: np.array((1.7,.95,.55))*rng.uniform(.5,1.1); lump(m,FE,(0,.0,.5),.36,rng,(1.0,.6,.4),(1.3,.30,.85),.35,18)
        for i in range(110 if m.near else 12):
            a=rng.uniform(0,6.28); q=.55*np.sqrt(rng.random()); x,z=q*1.25*np.cos(a),.5+q*.75*np.sin(a); y=.22*(1-q/.6)*rng.uniform(.5,1.1)+.015; k=rng.integers(5); d=rng.normal(0,1,3)*[1,.35,1]; d/=np.linalg.norm(d)
            if k==0: m.tube(FE,[np.array([x,y,z])-d*.2,np.array([x,y+.03,z])+d*.2],.010,4,tint=c())
            elif k==1: t=np.linspace(.5,2*pi-.5,9); m.tube(FE,np.c_[x+.06*np.sin(t),np.full(9,y+.03),z+.07*np.cos(t)],.010,4,tint=c())
            elif k==2: 
                with m.push(T(x,y+.02,z),RX(rng.uniform(-.9,.9)),RZ(rng.uniform(-1,1))): m.lathe(FE,[(.02,0),(.09,.02),(.13,.09),(.12,.15)],10,tint=c()); m.lathe(FE,[(.115,.15),(.12,.09),(.08,.03),(0,.015)],10,tint=c()*.6)
            elif k==3: m.add(FE,[np.array([x,y,z])+p for p in([-.09,0,-.03],[.09,.03,-.02],[.08,.05,.05],[-.07,.02,.06])],[[2,1,0],[3,2,0],[0,1,2],[0,2,3]],tint=c())
            else: m.box(FE,x-.03,y,z-.1,x+.03,y+.012,z+.1,tint=c())
        if v: h=basket(m,.95,0,.45,.24,.32,rng); [lump(m,FE,(.95+rng.normal(0,.08),h+.05,.45+rng.normal(0,.08)),.05,rng,c(),(1.6,.5,1),.3,6) for _ in range(8)]
    return f
def pansrow(v):
    """cauldrons and pans stood out on a plank, tripods, a stack of pots one in the other"""
    def f(m):
        rng=R_(7290+v); board(m,GR,(-1.1,.34,.40),(1.1,.34,.40),.34,.045,rng); [m.box(PF,x-.12,0,.28,x+.12,.32,.52,tint=.85) for x in(-.8,.8)]
        pot=lambda x,y,z,r,mt,c: [m.push(T(x,y,z)).__enter__(),m.lathe(mt,[(0,0),(r*.6,.01),(r,r*.45),(r*.95,r*.85),(r*.80,r*1.15),(r*.92,r*1.25),(r*.86,r*1.27),(r*.72,r*1.12),(r*.5,r*.9),(0,r*.8)],14 if m.near else 6,tint=c)]
        x=-.95
        while x<.95:
            r=rng.uniform(.09,.19); mt,c=(FE,(1.2,1,.9)) if rng.random()<.5 else ('bronze_verdigris',COPPER)
            with m.push(T(x+r,.362,.40)): m.lathe(mt,[(0,0),(r*.6,.01),(r,r*.45),(r*.95,r*.85),(r*.80,r*1.15),(r*.92,r*1.25),(r*.86,r*1.27),(r*.72,r*1.12),(r*.5,r*.9),(0,r*.8)],14 if m.near else 6,tint=c)
            b=np.linspace(0,pi,9); m.tube(FE,np.c_[x+r+r*.9*np.cos(b),.362+r*1.2+r*.75*np.sin(b),np.full(9,.40)],.007,4); x+=2*r+rng.uniform(.03,.18)
        for x,r in((-.5,.24),(.45,.28)):
            with m.push(T(x,.0,.85)): [m.tube(FE,[(r*.6*np.sin(a),.14,r*.6*np.cos(a)),(r*.85*np.sin(a),0,r*.85*np.cos(a))],.012,4) for a in(0,2.1,4.2)]; m.lathe(FE,[(0,.10),(r*.6,.12),(r,.10+r*.5),(r*.92,.10+r*1.0),(r*.8,.10+r*1.2),(r*.9,.10+r*1.3),(r*.7,.10+r*1.15),(0,.10+r*.9)],16 if m.near else 7)
    return f
# ------------------------------------------------------------------------------ cheese and oil
def wheelc(m,x,y,z,r,h,rng,up=False):
    c=np.array([(1.25,.95,.50),(1.05,.72,.34),(1.35,1.15,.78),(.62,.42,.26)][rng.integers(4)])*rng.uniform(.85,1.1)
    with m.push(T(x,y+(r if up else 0),z),RX(pi/2-.12 if up else 0),T(0,-h/2 if up else 0,0)): m.lathe('sand',[(0,0),(r*.93,0),(r,h*.22),(r*1.01,h*.5),(r,h*.78),(r*.93,h),(0,h*1.01)],20 if m.near else 8,tint=c)
def cheeses(v):
    """wheels of cheese: in piles on the bench, on edge on the shelf, one cut open"""
    def f(m):
        rng=R_(7320+v); W=[1.9,1.5,2.2][v]; tab(m,W,rng,.74,.62,.10); x=-W/2+.22
        while x<W/2-.18:
            r=rng.uniform(.13,.21); y=.745; 
            for i in range(rng.integers(1,5)): h=rng.uniform(.07,.12); wheelc(m,x+r*.2+rng.normal(0,.01),y,.42+rng.normal(0,.02),r*rng.uniform(.93,1.03),h,rng); y+=h+.002
            x+=2*r+rng.uniform(.02,.10)
        [board(m,GR,(-W/2+.1,yy,.10),(W/2-.1,yy,.10),.18,.03,rng) for yy in(1.30,)]; [wheelc(m,-W/2+.25+i*.26,1.315,.12,.115,.08,rng,True) for i in range(int((W-.4)/.26))]; [m.tube(FE,[(s*(W/2-.15),1.28,.18),(s*(W/2-.15),1.05,.01)],.009,4) for s in(-1,1)]
        for i in range(3): with_=None; h=rng.uniform(.10,.15); wheelc(m,W/2+.22,.0+sum((.13,.13,.13)[:i]),.40,.24-.01*i,.13,rng)
        r=.17; a=np.linspace(.5,2*pi-.3,18 if m.near else 7); g=Polygon([(0,0)]+[(r*np.cos(q),r*np.sin(q)) for q in a]); 
        with m.push(T(-W/2+.35,.745,.60),RX(0)): m.prism('sand',[(q[0],q[1]) for q in list(g.exterior.coords)[:-1]],0,.10,tint=(1.5,1.35,.95))
    return f
def oiljars(v):
    """great glazed jars for oil, a dipper, a funnel, flasks in rush"""
    def f(m):
        rng=R_(7350+v)
        for i,(x,z) in enumerate(((-.62,.42),(.05,.38),(.68,.44))[:3-v%2]):
            h=rng.uniform(.85,1.15); jar(m,x,0,z,h,rng,TC,(1.0,.74,.52),.35,20,'cloth' if i==1 else None,2); rng.random()<.8 and m.lathe and None
            with m.push(T(x,0,z)): m.lathe('majolica',[(h*.35*.56,h*.87),(h*.35*.62,h*.975),(h*.35*.66,h*1.0),(h*.35*.5,h*.985)],18 if m.near else 7,tint=(.38,.44,.18))
        [flask(m,-.25+.16*i,0,.84+.05*(i%2),rng,rng.uniform(.25,.34)) for i in range(5)]; m.box(GR,.55,0,.80,1.05,.24,1.10,tint=(1,.85,.65)); jar(m,.8,.24,.95,.22,rng,MJ,(1.05,.95,.7),.36,12,None,1)
    return f
# ------------------------------------------------------------------------------ cloth merchants
def counter(v):
    """a counter with folded cloth in every dyed colour, one length drawn out over the front for the buyer, the rod of the guild on it"""
    def f(m):
        rng=R_(7380+v); W=[2.1,1.7,2.4][v]; y=.90; m.box(GR,-W/2,0,.22,W/2,y-.05,.80,skip='b',tint=(.62,.45,.32)); [board(m,GR,(-W/2-.05,y-.02,.20+.16*i+.08),(W/2+.05,y-.02,.28+.16*i),.155,.05,rng,tint=(1.0,.8,.6)) for i in range(4)]
        if m.near: [m.box(GR,-W/2+(i+.5)*W/5-.15,.12,.80,-W/2+(i+.5)*W/5+.15,y-.18,.815,tint=(.75,.55,.38)) for i in range(5)]
        x=-W/2+.24; k=0
        while x<W/2-.20: stack(m,x,y+.01,.34,rng,int(rng.integers(3,8)),.40,.30); x+=rng.uniform(.43,.50); k+=1
        c=[MADDER,WOAD,CRIMSON][v]; w=.8; x0=-W/2+[.25,.5,1.2][v]; g=over(flat((y+.03,.80)),x0,w,y*.72,.0,rng,d=.06,gather=.93,round_=.02); g2,l=folds(finer(g,12 if m.near else 4,20 if m.near else 7),rng,g[...,1].max(),w,.05); m.grid(CL,g2,tint=np.ones(g2.shape)*l*np.array(c)); m.box(CL,x0,y+.012,.50,x0+w*.93,y+.030,.805,skip='b',tint=np.array(c)*1.03)
        with m.push(T(.1,y+.045,.66),RY(.22)): m.box(LE,-.44,0,-.014,.44,.02,.014,tint=(1.5,1.1,.7)); [m.box(FE,q-.01,-.002,-.016,q+.01,.023,.016,tint=(1.6,1.4,1)) for q in(-.43,-.145,.145,.43)]
        m.tube(FE,[(x0+w+.1,y+.02,.70),(x0+w+.22,y+.025,.62)],.006,4); m.tube(FE,[(x0+w+.1,y+.02,.63),(x0+w+.23,y+.025,.69)],.006,4)
    return f
def clothwall(v):
    """lengths hung from a rail over the shop front to be seen in daylight"""
    def f(m):
        rng=R_(7410+v); W=[2.0,1.5,2.5][v]; [m.tube(FE,[(s*W/2,0,0),(s*W/2,.04,.34),(s*W/2,.11,.35)],.011,4) for s in(-1,1)]; m.tube(DK,[(-W/2-.1,.06,.33),(0,.05,.33),(W/2+.1,.06,.33)],.022,6 if m.near else 4); x=-W/2+.04; P=[MADDER,WOAD,CRIMSON,GREEN,WELD,(1.05,1.,.9),MADDER,WOAD]; i=rng.integers(8); seen=[]
        while x<W/2-.25:
            w=min(rng.uniform(.42,.66),W/2-x); h=rng.uniform(1.2,2.1); G=over(flat((.085,.33)),x,w,h,.25,rng,d=.08,gather=.86,round_=.025); c_=noflag(seen,P[i%8],[WOAD,WELD]); j=int(np.argmax(G[...,1].mean(1))); g,l=folds(finer(G[j:],int(h*6) if m.near else 4,13 if m.near else 5),rng,.085,w,.06); m.grid(CL,g,tint=np.ones(g.shape)*l*np.array(c_)*rng.uniform(.85,1.1)); b=finer(G[:j+1],3,7); m.grid(CL,b,tint=np.array(c_)*.8); i+=rng.integers(1,4); x+=w+rng.uniform(.0,.06)
    return f
def eagle(v):
    """arms of the cloth merchants: a gold eagle standing on a corded white bale, on red (painted wood under a little roof)"""
    def f(m):
        W,H=.84,1.05; g=Polygon([(-W/2,H),(W/2,H),(W/2,.42),(.30,.16),(0,0),(-.30,.16),(-W/2,.42)]); m.extrude(GR,g.buffer(.05,join_style=2),0,.07,tint=(.7,.5,.35)); m.poly(MJ,g,.074,tint=(.50,.07,.05))
        m.extrude('marble_white',B_(-.26,.20,.26,.42),.07,.12); [m.box('wood_dark',q-.008,.20,.12,q+.008,.42,.126) for q in(-.13,.0,.13)]; m.box('wood_dark',-.26,.30,.12,.26,.315,.126)
        b=U([Point(0,.62).buffer(.10),Polygon([(-.06,.66),(.06,.66),(.07,.48),(-.07,.48)]),AF.scale(Point(.02,.77).buffer(.055),1,1.1),Polygon([(.05,.79),(.12,.765),(.05,.745)]),Polygon([(-.05,.5),(.05,.5),(.09,.40),(0,.425),(-.09,.40)])]+[Polygon([(s*.05,.70),(s*.16,.80),(s*.33,.86),(s*.34,.74),(s*.31,.66),(s*.27,.60),(s*.20,.55),(s*.12,.53),(s*.06,.56)]) for s in(-1,1)]); [m.extrude('gold',q,.07,.13) for q in geoms(b)]
        m.box(GR,-W/2-.12,H+.05,-.0,W/2+.12,H+.09,.30,tint=(.8,.6,.42)); slope_=[(-W/2-.15,H+.16,0),(W/2+.15,H+.16,0),(W/2+.15,H+.07,.34),(-W/2-.15,H+.07,.34)]; m.add(GR,slope_,[[2,1,0],[3,2,0],[0,1,2],[0,2,3]],tint=(.7,.52,.38))
    return f
def measuring(v):
    """a long table out of doors, cloth drawn along it to be measured and looked over"""
    def f(m):
        rng=R_(7450+v); W=3.0; y=.90; [board(m,GR,(-W/2,y,(i-1)*.25),(W/2,y+rng.normal(0,.004),(i-1)*.25),.245,.035,rng,tint=(1.1,.92,.7)) for i in range(3)]
        for x in(-1.15,1.15): [m.tube(GR,[(x+q*.02,y-.02,q*.12),(x+rng.normal(0,.03),0,q*.36)],.030,5) for q in(-1,1)]
        c=[WOAD,MADDER][v]; X=np.linspace(-1.35,1.1,40 if m.near else 7); Z=np.linspace(-.34,.38,14 if m.near else 4); G=np.array([[(x+.02*np.sin(z*9),y+.022+.010*np.abs(np.sin(x*4.2+z*3+v))*np.sin(x*9)**2-(.34*np.clip((z-.33)/.05,0,1)),min(z,.37)) for x in X] for z in Z[::-1]]); m.grid(CL,G,tint=c); g=over(flat((y+.03,.375)),-1.35,2.45,.38,0,rng,d=.09,gather=.97); g2,l=folds(finer(g,7 if m.near else 3,44 if m.near else 9),rng,g[...,1].max(),2.4,.03); m.grid(CL,g2,tint=np.ones(g2.shape)*l*np.array(c)*.95)
        bolts(m,1.14,1.42,y+.02,.0,rng); m.tube(CL,[(1.12,y+.10,-.36),(1.12,y+.10,.38)],.085,12 if m.near else 6,tint=np.array(c)*.95,caps=True); m.box(LE,-1.0,y+.045,.18,.16,y+.065,.208,tint=(1.5,1.1,.7)); stack(m,-1.1,0,-.0,rng,6,.5,.4); bale(m,.6,0,0,rng)
    return f
# ------------------------------------------------------------------------------ the old market
def meat(v):
    """a rail of hooks under the butchers' roof: a halved pig, a kid, a side of beef, tripe and lights, the block with its cleaver"""
    def f(m):
        rng=R_(7480+v); W=2.5; y=2.02; [m.tube(GR,[(x,0,.0),(x,y+.25,0)],.06,6,tint=(1.5,1.25,.9)) for x in(-W/2,W/2)]; m.box(GR,-W/2-.1,y+.0,-.05,W/2+.1,y+.10,.05,tint=(1.5,1.25,.9)); RED=(.62,.16,.12); FAT=(1.25,1.05,.85); x=-W/2+.28; k=v
        while x<W/2-.2:
            L=[1.35,.95,.70,1.50,1.10][k%5]; r=[.20,.135,.12,.25,.16][k%5]; top=y-.10; n=18 if m.near else 7; a=np.linspace(0,2*pi,n+1); s_=rng.choice([-1,1]); m.tube(FE,soft([(x,y,.02),(x,y-.06,.04),(x+.02,y-.12,.02),(x+.03,y-.06,-.01)]),.007,4)
            # half a beast by the hock: shank, thigh, flank, ribs, shoulder, neck; the cut side is red with the ribs showing, the back is fat
            t=np.array([0,.05,.14,.26,.40,.55,.70,.82,.93,1.]); w=r*np.interp(t,[0,.05,.14,.26,.40,.55,.70,.82,.93,1.],[.20,.24,.52,.86,.66,.86,1.0,.92,.50,.18]); cx=x+s_*r*np.interp(t,[0,.2,.5,.8,1],[0,.10,.0,.05,.32]); f=rng.random()<.55
            if not m.near: q=[0,3,6,9]; t,w,cx=t[q],w[q],cx[q]
            else: u=np.linspace(0,1,24); w,cx=np.interp(u,t,w),np.interp(u,t,cx); t=u
            G=[];C=[]
            for i_ in range(len(t)):
                fr=np.cos(a); hol=.34*np.clip((t[i_]-.34)/.1,0,1)*np.clip((.86-t[i_])/.08,0,1); dz=w[i_]*.52*fr*np.where(fr>0,1-hol*(1-np.abs(np.sin(a))**2)*1.5,1); rib=.010*np.sin(t[i_]*62)*(hol>.1)*(fr>.2); G.append(np.c_[cx[i_]+w[i_]*np.sin(a),np.full(n+1,top-L*t[i_]),.06+(dz+rib)*(1 if f else -1)])
                red=np.array((.58,.17,.13))*(.75+.25*np.sin(i_*1.3)) if rib.any() else np.array((.66,.22,.17)); k_=np.clip(fr*2.2,0,1)[:,None]; mix=.5+.5*np.sin(a*3+i_*.7); C.append(k_*red*(1+.25*(rib>.004))[:,None]+(1-k_)*(np.array((1.15,.95,.74))*(1-.22*mix[:,None])+np.array((.0,-.18,-.16))*mix[:,None]*.5))
            G=np.array(G)[::-1]; C=np.array(C)[::-1]; m.grid(CD,G if f else G[:,::-1],tint=C if f else C[:,::-1]); yy=top-L*.78; m.tube(CD,[(x+s_*r*.7,yy,.05),(x+s_*r*1.15,yy-.14,.10),(x+s_*r*1.1,yy-.34,.12)],[r*.34,r*.20,r*.13],7 if m.near else 4,tint=(1.0,.72,.56))
            x+=2*r+rng.uniform(.10,.22); k+=rng.integers(1,4)
        m.tube(BR,[(-.55,0,.95),(-.55,.82,.95)],[.30,.28],16 if m.near else 7,tint=(1.3,1.0,.72),caps=True); lump(m,CD,(-.68,.855,.92),.13,rng,RED,(1.5,.5,1),.2,12); tab(m,1.3,rng,.78,.5,.5) if v==2 else None
        h=basket(m,.55,0,.75,.27,.26,rng); [lump(m,CD,(.55+rng.normal(0,.10),h+.05,.75+rng.normal(0,.10)),.07,rng,[(.9,.62,.5),(.5,.12,.10)][i%2],(1.4,.6,1),.3,8) for i in range(6)]
    return f
def vegbench(v):
    """a long bench of April greens under a patched cloth: cabbages of several colours, leeks, onions, garlic, artichokes, broad beans, lemons"""
    def f(m):
        rng=R_(7510+v); W=3.1; [board(m,GR,(-W/2,.62+.09*i,-.30+.24*i),(W/2,.62+.09*i+rng.normal(0,.01),-.30+.24*i),.235,.035,rng) for i in range(3)][0]; 
        for x in(-1.3,0,1.3): [m.tube(GR,[(x,.60,q*.26),(x+rng.normal(0,.03),0,q*.40)],.03,5) for q in(-1,1)]
        x=-W/2+.05; k=v*3
        while x<W/2-.3:
            w=rng.uniform(.32,.60); K=k%7; zc=-.05; yb=.70
            if K in(0,3): c=[(.36,.56,.30),(.40,.20,.34),(.52,.62,.36)][(k//3)%3]; [lump(m,PL,(x+w*rng.random(),yb+.08+.13*(i//5)+.08*((i%5)/5),-.28+.13*(i%5)),rng.uniform(.085,.12),rng,np.array(c)*rng.uniform(.75,1.2),(1,.85,1),.18,10 if m.near else 5) for i in range(11 if m.near else 4)]
            elif K==1: [m.tube('grass',[(x+rng.random()*w,yb+.05+.03*(i%4),.28),(x+rng.random()*w,yb+.10+.03*(i%4),-.05),(x+rng.random()*w,yb+.06+.03*(i%4),-.38)],[.014,.016,.028],5,tint=np.array((1.5,1.45,1.1) if i%3==0 else (.8,1.2,.6))*rng.uniform(.8,1.1)) for i in range(26 if m.near else 4)]
            elif K==2: fill(m,x+w/2,yb+.05,-.05,w*.5,rng,'onion')
            elif K==4: h=basket(m,x+w/2,yb-.02,-.05,w*.42,.16,rng); fill(m,x+w/2,h,-.05,w*.38,rng,'lemon')
            elif K==5: [lump(m,PL,(x+w*rng.random(),yb+.07+.08*rng.random(),-.3+.6*rng.random()),.05,rng,np.array((.42,.50,.34) if i%2 else (.44,.34,.42))*rng.uniform(.8,1.2),(1,1.25,1),.25,8,6) for i in range(18 if m.near else 4)]
            else: h=basket(m,x+w/2,yb-.02,-.05,w*.45,.14,rng); fill(m,x+w/2,h,-.05,w*.40,rng,'bean')
            x+=w+.05; k+=1
        [leafy(m,-W/2+.3+i*.55,.05,.42+.05*(i%2),.16,rng) for i in range(5)]; h=basket(m,-.9,0,-.0,.27,.36,rng); fill(m,-.9,h,0,.24,rng,'garlic'); sack(m,.5,0,0,rng,.52)
        [m.tube(GR,[(s*(W/2-.1),0,-.55),(s*(W/2-.1),2.25,-.5)],.028,5) for s in(-1,1)]; [m.tube(GR,[(s*(W/2-.1),0,.62),(s*(W/2-.1),1.95,.62)],.024,5) for s in(-1,1)]; goods.awning(m,-W/2-.1,W/2+.1,-.55,2.28,.80,1.93,rng,[(.90,.82,.66),(.80,.72,.55),(.72,.34,.24)][v%3],.12,.20,True)
    return f
def birdbaskets(v):
    """flat wicker baskets for live pigeons and hens, stacked; the birds come from the animals"""
    def f(m):
        rng=R_(7540+v); 
        for x,y,z,a in [[(-.42,0,0,.1),(.42,0,.05,-.2),(-.05,.27,.0,.3)],[(-.5,0,0,.0),(.35,0,-.05,.25),(.38,.27,-.02,.1),(-.45,.27,.02,-.2),(-.1,.54,0,.15)]][v]:
            with m.push(T(x,y,z),RY(a)):
                n=26 if m.near else 8; q=np.linspace(0,2*pi,n+1); E=lambda r,yy: np.c_[.40*r*np.sign(np.sin(q))*np.abs(np.sin(q))**.7,np.full(n+1,yy),.28*r*np.sign(np.cos(q))*np.abs(np.cos(q))**.7]
                for yy in np.linspace(.01,.24,7 if m.near else 3): m.tube(BR,E(1+.03*np.sin(yy*12),yy),.011,4,tint=np.array((1.5,1.2,.75))*rng.uniform(.8,1.1))
                P=E(1,.01);Q=E(.98,.25); [m.tube(BR,[P[i],Q[i]],.007,3,tint=(1.4,1.1,.7)) for i in range(0,n,1 if m.near else 3)]; [m.tube(BR,[Q[i],Q[(n-i)%n]],.007,3,tint=(1.4,1.1,.7)) for i in range(1,n//2,1 if m.near else 2)]; m.poly(BR,Polygon(E(1,0)[:-1][:,[0,2]]),.012,plane='xz',tint=(.9,.72,.45))
    return f
# ------------------------------------------------------------------------------ poor lanes
def trough(v):
    """hollowed trunk with swill, a broken pot, trodden straw"""
    def f(m):
        rng=R_(7570+v); n=9; a=np.linspace(-pi/2,pi/2,n); X=np.linspace(-.65,.65,6); m.grid(DK,np.array([[(x,.17-.16*np.cos(q)*1.0,.45+.17*np.sin(q)) for q in a] for x in X]),tint=(1.0,.85,.7),flip=True); m.grid(DK,np.array([[(x*.96,.18-.12*np.cos(q),.45+.135*np.sin(q)) for q in a] for x in X]),tint=(.6,.5,.42)); m.grid('earth',np.array([[(x,.11+.006*np.sin(x*9),z) for x in(-.6,-.2,.2,.6)] for z in(.56,.34)]),tint=(.9,.75,.5)); straws(m,rng,90 if m.near else 6,lambda:(rng.normal(0,.7),0,.55+rng.normal(0,.3)))
        with m.push(T(.95,.06,.5),RZ(1.2)): m.lathe(TC,[(.05,0),(.13,.06),(.15,.16),(.11,.24)],10,tint=(.9,.72,.56)); m.lathe(TC,[(.10,.24),(.14,.16),(.12,.07),(0,.02)],10,tint=(.6,.48,.38))
    return f
def hovel(v):
    """a lean-to of old boards and reeds against the wall, half down: wood, a hen ladder, rags"""
    def f(m):
        rng=R_(7600+v); W=[1.9,1.5][v]; H=1.55
        for x in(-W/2,W/2): m.tube(BR,[(x,0,.95),(x+rng.normal(0,.05),H-.22,.92)],.045,6,tint=(1,.85,.68))
        m.tube(BR,[(-W/2-.12,H-.20,.93),(W/2+.1,H-.26,.93)],.04,6); n=int(W/.15)
        for i in range(n): 
            if rng.random()<.90: x=-W/2+i*.155; board(m,GR,(x,H+.02*(i%2)+rng.normal(0,.008),.02),(x+rng.normal(0,.03),H-.28+.02*(i%2)+rng.normal(0,.01),1.12+rng.uniform(-.1,.12)),.185,.022,rng,tint=np.array((1,.88,.72))*rng.uniform(.5,1.1))
        [board(m,GR,(-W/2-.02,.12+.17*i,.10+rng.uniform(0,.05)),(-W/2+rng.normal(0,.02),.13+.17*i,.95),.16,.02,rng,up=(1,0,0),tint=np.array((.95,.84,.7))*rng.uniform(.6,1.1)) for i in range(5)]
        m.box('stone_rubble',-W/2+.1,H-.13,.30,-W/2+.30,H-.02,.5); m.box('stone_rubble',W/2-.5,H-.16,.35,W/2-.25,H-.04,.55)
        [m.tube(BR,[(-W/2+.2+.11*(i%7),.06+.10*(i//7),.15),(-W/2+.2+.11*(i%7)+rng.normal(0,.02),.06+.10*(i//7),.75)],.045,6 if m.near else 4,tint=np.array((1,.85,.66))*rng.uniform(.6,1.2),caps=True) for i in range(19)]
        put(m,thin(over(flat((H-.18,.95)),W/2-.75,.6,.62,.2,rng,d=.06),m.near),(.45,.36,.28)); board(m,GR,(W/2+.15,0,1.1),(W/2+.05,.85,.5),.16,.03,rng)
    return f
def rubble(v):
    """fallen plaster and stones swept against the wall, weeds in it"""
    def f(m):
        rng=R_(7630+v)
        for i in range(34 if m.near else 7): x=rng.normal(0,.45); z=abs(rng.normal(0,.22))+.08; r=rng.uniform(.03,.13)*(1.2-min(1,z)); lump(m,'stone_rubble' if i%3 else 'wall_plaster_cream',(x,r*.5+.10*max(0,1-abs(x))*max(0,.4-z),z),r,rng,np.ones(3)*rng.uniform(.7,1.05),(1.2,.7,1),.28,7)
        [lump(m,'earth',(x0,.0,.10+.1*rng.random()),.2,rng,(.8,.72,.6),(1.5,.35,.9),.3,9) for x0 in(-.45,-.1,.3,.55)]; [lump(m,'stone_rubble',(rng.normal(0,.6),.01,.1+.35*rng.random()),rng.uniform(.012,.035),rng,np.ones(3)*rng.uniform(.7,1.1),(1.2,.8,1),.3,5) for _ in range(60 if m.near else 4)]; [leafy(m,rng.normal(0,.5),.03,.15+.2*rng.random(),.13,rng,(.30,.42,.16)) for _ in range(4)]; [m.tube('grass',[(x0,.0,.1),(x0+rng.normal(0,.05),.35,.12),(x0+rng.normal(0,.1),.55,.16)],[.006,.004,.002],3,tint=(1,1.1,.6)) for x0 in rng.normal(0,.5,9)]
    return f
# ------------------------------------------------------------------------------ the working bridge
def harness(m,rng,w=.98):
    """pole, yoke and bows for two oxen whose bodies stand side by side (they are the character artist's: withers 1.48, neck top y 1.44 at .80 before the middle of the belly)"""
    yz=3.60; m.tube(GR,[(0,.90,-.6),(0,.98,1.6),(0,1.26,yz+.12)],[.06,.055,.042],7 if m.near else 4,tint=(1.0,.85,.7)); X=np.linspace(-1.02,1.02,15 if m.near else 7); Y=1.50+.055*np.cos((np.abs(X)-.5)/.5*pi)*-1+.02; m.tube(GR,np.c_[X,Y,np.full(len(X),yz)],.055,8 if m.near else 4,tint=(1.1,.95,.75))
    for s in(-1,1):      # bows under the necks
        b=np.linspace(0,pi,9); m.tube(BR,np.c_[s*.49+.20*np.cos(b),1.50-.62*np.sin(b)**.7,np.full(9,yz)],.018,5,tint=(1.3,1.05,.7))
    m.tube(RO,[(0,1.50,yz),(.03,1.36,yz-.06),(0,1.26,yz-.02),(-.03,1.38,yz+.06),(0,1.50,yz)],.018,5)
def woolcart(v):
    """two-wheeled ox cart piled with wool sacks under ropes; yoke and bows ready for the pair"""
    def f(m):
        rng=R_(7660+v); keep=goods.ox; goods.ox=lambda *a,**k: None; kt=m.tube
        try: goods.cart(7+5*v if False else 7)(m) if False else shell(m,rng,v)
        finally: goods.ox=keep
        harness(m,rng)
    return f
def shell(m,rng,v):
    R=.80; fl=.98; W=.60; [wheel(m,s*.86,R,0,R,rng) for s in(-1,1)]; m.tube(GR,[(-.95,R,0),(.95,R,0)],.055,7 if m.near else 4)
    for k in range(6): z=-W+.1+k*.2; board(m,GR,(z,fl,-1.65+rng.normal(0,.04)),(z,fl+.01,1.30+rng.normal(0,.04)),.19,.035,rng,tint=(1.05,.9,.74))
    for s in(-1,1):
        m.tube(GR,[(s*W,.90,-1.7),(s*W*.98,.92,1.35)],.045,6 if m.near else 4)
        for z in(-1.5,-.7,.1,.9): m.tube(GR,[(s*W,fl-.05,z),(s*(W+.10),fl+.66,z)],.022,5 if m.near else 3,tint=(1.1,.95,.78))
        m.tube(GR,[(s*(W+.08),fl+.58,-1.6),(s*(W+.08),fl+.58,1.1)],.022,5)
    L=[[(-.30,0,-1.1),(.32,0,-1.05),(-.31,0,-.45),(.30,0,-.38),(-.30,0,.22),(.31,0,.28),(0,0,.95),(-.18,.44,-.85),(.34,.44,-.60),(-.25,.44,-.1),(.26,.45,.15),(.02,.86,-.45)],[(-.3,0,-.9),(.3,0,-.95),(0,0,-.2),(-.28,0,.45),(.3,0,.5),(-.1,.44,-.55),(.1,.44,.2)],[(-.30,0,-1.1),(.32,0,-1.05),(-.31,0,-.45),(.30,0,-.38),(-.3,.44,-.8),(.3,.45,-.7)]][v]
    for i,(x,y,z) in enumerate(L): bale(m,x,fl+.02+y,z,rng,.60,.45,.66 if y<.8 else .6,rng.normal(pi/2 if i%5==0 else 0,.09))
    if v==2: [sack(m,x,fl+.02,z,rng,.6,lean=.1) for x,z in((-.3,.25),(.28,.3),(0,.8))]
    top=fl+.95 if v!=0 else fl+1.25
    for z in(-.9,-.2,.45): m.tube(RO,soft([(-W-.11,fl+.58,z),(-.58,fl+.78,z+.02),(-.2,top,z+.05),(.25,top-.06,z),(.6,fl+.72,z),(W+.11,fl+.58,z)]),.014,4)
def bareyoke(v):
    """a yoke and its bows leaned at the wall"""
    def f(m):
        rng=R_(7700+v); 
        with m.push(T(0,.95,.20),RZ(.22)): X=np.linspace(-.95,.95,13); m.tube(GR,np.c_[X,.06*np.cos((np.abs(X)-.5)/.5*pi),np.zeros(13)],.05,7 if m.near else 4,tint=(1.1,.95,.75)); [m.tube(BR,np.c_[s*.48+.19*np.cos(b),-.60*np.sin(b)**.7,np.full(9,.05)],.016,5,tint=(1.3,1.05,.7)) for s in(-1,1) for b in[np.linspace(0,pi,9)]]
        coil(m,.5,0,.4,.2,5,rng,.016)
    return f
def packs(v):
    """a mule's load put down: two woolpacks roped, a pack saddle on its end"""
    def f(m):
        rng=R_(7720+v); bale(m,-.45,0,0,rng,.85,.55,.55,.1); bale(m,.48,0,.06,rng,.85,.55,.55,-.15); [bale(m,0,.55,.0,rng,.8,.5,.55,.25)] if v else None
        for z in(-.18,.18): m.tube(GR,[(1.05,.02,z+.5),(1.28,.42,z*.7+.5),(1.52,.02,z+.5)],.03,5,tint=(1.1,.9,.7))
        lump(m,CV,(1.28,.20,.5),.22,rng,(.75,.55,.38),(1.1,.7,1.1),.1); m.tube(RO,soft([(-.9,.01,.45),(-.3,.012,.55),(.2,.012,.42),(.6,.012,.6),(.95,.012,.5)]),.012,4)
    return f
def dice(v):
    """a small table with two seats, dice and a cup, or cards, a jug"""
    def f(m):
        rng=R_(7750+v); [board(m,GR,(-.48,.705,(i-.5)*.30),(.48,.705+rng.normal(0,.003),(i-.5)*.30),.295,.032,rng,tint=(1,.84,.66)) for i in range(2)]; [m.tube(GR,[(x*.38,.69,z*.20),(x*.46,0,z*.26)],.026,5) for x in(-1,1) for z in(-1,1)]
        for s in(-1,1): board(m,GR,(-.34,.435,s*.64),(.34,.435,s*.64),.26,.035,rng); [m.tube(GR,[(x*.26,.42,s*.64+z*.06),(x*.31,0,s*.64+z*.11)],.020,4) for x in(-1,1) for z in(-1,1)]
        jar(m,.30,.72,.06,.20,rng,MJ,(1.05,.95,.78),.36,12,None,1)
        if v%2: [m.box('cloth_awning',x-.03,.7215+.001*i,z-.045,x+.03,.7225+.001*i,z+.045,tint=(1.1,1.02,.86)) for i,(x,z) in enumerate(rng.normal(0,.09,(9,2)))]
        else: [m.box('marble_aged',x-.008,.722,z-.008,x+.008,.738,z+.008,tint=(1.2,1.1,.9)) for x,z in((-.05,.02),(.0,-.05),(.04,.06))]; m.lathe(LE,[(.028,.722),(.036,.80),(.032,.80),(.025,.73)],9)
        for k in range(5): m.lathe('bronze_verdigris',[(.0,.722),(.011,.722),(.011,.725),(0,.725)],7,0,2*pi) if False else m.tube('bronze_verdigris',[(-.25+.03*k,.722,.12-.02*(k%3)),(-.25+.03*k,.725,.12-.02*(k%3))],.011,6,tint=COPPER,caps=True)
    return f
def nails(v):
    """what hangs on nails and pegs beside a poor door: sieve, rope, strings of onions, a pan, rags, a cage, a sickle, a wineskin"""
    def f(m):
        rng=R_(7800+v); W=[1.5,1.1,1.9,1.3,1.7][v]; x=-W/2+.12; k=int(rng.integers(8)); board(m,GR,(-W/2,1.93,.02),(W/2,1.93+rng.normal(0,.02),.02),.09,.028,rng,up=(0,1,0)) if v%2 else None
        while x<W/2:
            y=1.92+rng.uniform(-.10,.10); m.tube(GR,[(x,y,0),(x,y+.02,.08)],.010,4); K=k%8
            if K==0: a=np.linspace(0,2*pi,17 if m.near else 7); [m.tube(BR,np.c_[x+.05+.20*np.sin(a),y-.20+.20*np.cos(a),np.full(len(a),z)],.010,4,tint=(1.4,1.1,.7)) for z in(.03,.10)]; m.add(BR,np.r_[[(x+.05,y-.2,.06)],np.c_[x+.05+.195*np.sin(a),y-.20+.195*np.cos(a),np.full(len(a),.06)]],[[0,i+2,i+1] for i in range(len(a)-1)],tint=(1.5,1.25,.85)); w=.34
            elif K==1: coil(m,x,y-.55,.05,.15,4,rng,.014) if False else [m.tube(RO,np.c_[x+(.10+.012*i)*np.sin(a),y-.20-.20*np.cos(a)*1.0+.0*i,.035+.02*i+0*a],.011,4) for i in range(4) for a in[np.linspace(0,2*pi,13 if m.near else 6)]]; w=.30
            elif K in(2,5): [lump(m,PL,(x+rng.normal(0,.025),y-.08-.055*j,.06+rng.normal(0,.015)),.038,rng,np.array((1.0,.50,.26) if K==2 else (1.3,1.2,1.05))*rng.uniform(.8,1.1),(1,.95,1),.06,8 if m.near else 5) for j in range(int(rng.integers(7,14)) if m.near else 4)]; [m.tube(PL,[(x,y,.07),(x+rng.normal(0,.07),y-.1-.5*rng.random(),.08)],.003,3,tint=(1.1,.95,.5)) for _ in range(8)]; w=.20
            elif K==3: 
                with m.push(T(x+.02,y-.34,.03),RX(pi/2)): m.lathe(FE if v%2 else 'bronze_verdigris',[(0,0),(.11,.0),(.15,.05),(.145,.05),(.105,.01),(0,.01)],16 if m.near else 7,tint=(1,1,1) if v%2 else COPPER)
                m.tube(FE,[(x,y,.05),(x+.01,y-.20,.05)],.010,4); w=.34
            elif K==4: put(m,thin(over(flat((y,.055)),x-.16,.32,rng.uniform(.4,.8),.16,rng,d=.06,gather=.7),m.near),[(.72,.62,.46),(.42,.34,.27),(.58,.34,.22)][v%3]); w=.40
            elif K==6: m.tube(FE,[(x+.14*np.sin(t),y-.14+.16*np.cos(t),.035) for t in np.linspace(-.3,3.4,12)],[.012]*11+[.003],4,tint=(1.3,1.2,1.1)); m.tube(GR,[(x-.04,y+.01,.035),(x-.08,y-.0,.035),(x-.15,y-.06,.035)],.014,5); w=.30
            else: lump(m,CD,(x,y-.30,.10),.14,rng,(1.0,.72,.5),(.85,1.5,.55),.08,14); m.tube(CD,[(x,y-.1,.09),(x+.02,y,.06)],[.035,.02],6,tint=(.9,.62,.42)); w=.32
            x+=w*rng.uniform(.9,1.5); k+=int(rng.integers(1,5))
    return f
def flower(m,x,y,z,h,rng,c,leaf_=(.28,.44,.18)):
    a=rng.uniform(0,6.28); l=rng.uniform(.03,.10); p=(x+l*np.sin(a),y+h,z+l*np.cos(a)); m.tube('grass',[(x,y,z),(x+.3*l*np.sin(a),y+h*.6,z+.3*l*np.cos(a)),p],[.004,.0035,.003],3,tint=np.array(leaf_)*2.2)
    for k in range(5 if m.near else 1): b=a+k*1.257; r=.030; q=np.array(p); m.add(PL,[q,q+[r*np.sin(b-.5),.012,r*np.cos(b-.5)],q+[1.35*r*np.sin(b),.020,1.35*r*np.cos(b)],q+[r*np.sin(b+.5),.012,r*np.cos(b+.5)]],[[0,1,2],[0,2,3],[2,1,0],[3,2,0]],tint=np.array(c)*rng.uniform(.85,1.15))
def flowers(v):
    """April flowers in tubs, jars and baskets: irises, wallflowers, daisies, violets, branches of blossom"""
    def f(m):
        rng=R_(7850+v); C=[(.30,.22,.78),(1.25,.74,.08),(1.35,1.3,1.2),(1.0,.14,.16),(.45,.14,.60),(1.25,.66,.72)]
        for i in range(5): board(m,GR,(-.95,.16+.17*(i//2),.20+.24*i) if i<0 else (-.95,.42-.10*i*(i<3),.16+.20*i),(.95,.42-.10*i*(i<3),.16+.20*i),.19,.025,rng) if i<3 else None
        for s in(-.8,.8): m.box(GR,s-.04,0,.1,s+.04,.20,.66,tint=.8)
        pts=[(-.72,.44,.17),(-.28,.44,.17),(.18,.44,.17),(.66,.44,.17),(-.82,0,.92),(-.30,0,.98),(.28,0,.90),(.85,0,1.0),(-.5,.24,.56),(.02,.24,.56),(.52,.24,.56)]
        for i,(x,y,z) in enumerate(pts):
            if rng.random()<.08: continue
            k=int((i*2+v+rng.integers(2))%6); h=rng.uniform(.16,.26)
            if i%3==0: jar(m,x,y,z,h,rng,TC,(1,.78,.6),.44,12)
            elif i%3==1: tub(m,x,z,.13,h,rng,(.5,.55,.5)) if y==0 else jar(m,x,y,z,h,rng,MJ,(1.05,.98,.8),.44,12)
            else: basket(m,x,y,z,.15,h*.8,rng)
            for _ in range(int(rng.integers(20,38)) if m.near else 5): flower(m,x+rng.normal(0,.055),y+h*.7,z+rng.normal(0,.055),rng.uniform(.16,.42 if k in(0,5) else .28),rng,C[k])
            leafy(m,x,y+h*.85,z,.13,rng,(.26,.44,.18))
        for s in(-1,1): m.tube(GR,[(s*.9,.0,.06),(s*.9,1.3,.04)],.02,5)
        m.tube(GR,[(-.95,1.25,.05),(.95,1.25,.05)],.018,5)
        for i in range(7 if m.near else 3):      # bundles hung to dry, heads down
            x=-.8+.26*i; [m.tube('grass',[(x+rng.normal(0,.01),1.24,.07),(x+rng.normal(0,.05),.92,.09)],.004,3,tint=(.9,1.2,.5)) for _ in range(6)]; [lump(m,PL,(x+rng.normal(0,.05),.90+rng.normal(0,.03),.09+rng.normal(0,.02)),.022,rng,np.array(C[(i+v)%6]),(1,1,1),.2,5) for _ in range(9 if m.near else 2)]
    return f
def fruit(v):
    """baskets heaped with lemons and bitter oranges, cabbages, leeks; a pair of scales"""
    def f(m):
        rng=R_(7880+v); W=2.0
        for i in range(2): board(m,GR,(-W/2,.55-.20*i,.25+.32*i),(W/2,.55-.20*i,.25+.32*i),.30,.03,rng)
        for s in(-.85,.85): m.tube(GR,[(s,.53,.2),(s,0,.15)],.03,5); m.tube(GR,[(s,.34,.62),(s,0,.68)],.03,5)
        k=v; 
        for y,z,n in((.565,.25,4),(.365,.57,4),(.0,1.0,4)):
            x=-W/2+.24+rng.uniform(0,.1)
            while x<W/2-.1:
                r=rng.uniform(.17,.22); h=basket(m,x,y,z,r,rng.uniform(.13,.19),rng); K=k%6
                if K in(0,3): fill(m,x,h,z,r*.9,rng,'lemon')
                elif K==1: [lump(m,PL,(x+r*.8*np.sqrt((j+.5)/34)*np.cos(j*2.4),h+.07*(1-(j+.5)/34)+rng.normal(0,.008),z+r*.8*np.sqrt((j+.5)/34)*np.sin(j*2.4)),.036,rng,np.array((1.35,.50,.05))*rng.uniform(.85,1.1),(1,.96,1),.03,8 if m.near else 5,5) for j in range(34 if m.near else 6)]; leafy(m,x+.08,h+.05,z,.07,rng)
                elif K==2: fill(m,x,h,z,r*.88,rng,'cabbage')
                elif K==4: fill(m,x,h,z,r*.9,rng,'onion')
                else: [leafy(m,x+rng.normal(0,.06),h,z+rng.normal(0,.06),.16,rng,(.30,.58,.18)) for _ in range(3)]
                x+=2*r+rng.uniform(.03,.14); k+=1
        m.tube(FE,[(.55,1.15,.30),(.95,1.18,.30)],.008,5); m.tube(RO,[(.75,1.165,.3),(.75,1.35,.28),(.9,1.5,.02)],.005,4); [(m.tube(RO,[(x,1.16,.3),(x+q,.86,.3+p)],.003,3)) for x in(.56,.94) for q,p in((-.09,0),(.06,.07),(.06,-.07))]
        for x in(.56,.94):
            with m.push(T(x,.85,.3)): m.lathe('bronze_verdigris',[(0,0),(.07,.008),(.11,.03),(.105,.034),(.06,.014),(0,.006)],14 if m.near else 6,tint=COPPER)
    return f
def hamrail(v):
    """hams, strings of sausages, bladders of lard and cheeses in nets on a rail over the bench"""
    def f(m):
        rng=R_(7910+v); W=[2.1,1.7,2.4][v]; tab(m,W,rng,.78,.56,.12); [m.tube(GR,[(s*(W/2+.02),0,.10),(s*(W/2+.02),2.15,.10)],.030,5) for s in(-1,1)]; [m.tube(GR,[(-W/2-.1,y,z),(W/2+.1,y,z)],.022,5) for y,z in((2.08,.12),(1.98,.42))]; [m.tube(GR,[(s*(W/2+.02),2.08,.1),(s*(W/2+.02),1.98,.44)],.02,4) for s in(-1,1)]
        for y,z in((2.06,.12),(1.96,.42)):
            x=-W/2+.12
            while x<W/2-.05:
                k=rng.integers(5)
                if k<2: ham(m,x,y,z,rng,rng.uniform(.42,.58)); x+=.24
                elif k==2: sausage(m,x,y,z,rng,int(rng.integers(5,9))); x+=.20
                elif k==3: lump(m,'sand',(x,y-.24,z),.10,rng,(1.25,1.0,.55),(1,1.15,1),.03,12); [m.tube(RO,[(x,y,z),(x+.10*np.cos(a),y-.22,z+.10*np.sin(a)),(x,y-.36,z)],.004,3) for a in np.arange(5)*1.257]; x+=.25
                else: [lump(m,PL,(x+rng.normal(0,.02),y-.07-.05*j,z+rng.normal(0,.015)),.034,rng,(1.35,1.25,1.1),(1,.9,1),.05,7) for j in range(9 if m.near else 3)]; x+=.17
        x=-W/2+.25
        while x<W/2-.15: wheelc(m,x,.79,.42,rng.uniform(.11,.16),rng.uniform(.07,.10),rng); x+=rng.uniform(.34,.5)
    return f
def majol(v):
    """steps of boards with painted jars and dishes: green and brown from the old kilns, blue on white, red clay"""
    def f(m):
        rng=R_(7940+v); W=[2.0,1.6,2.3][v]; C=[(1.1,1.05,.92),(.22,.48,.22),(.85,.17,.10),(1.1,1.04,.9),(.18,.30,.62),(1.15,.68,.15)]
        for i in range(3): y=.82-.28*i; z=.16+.30*i; board(m,GR,(-W/2,y,z),(W/2,y,z),.28,.028,rng); [m.box(GR,s*(W/2-.1)-.03,0,z-.10,s*(W/2-.1)+.03,y-.02,z+.10,tint=.8) for s in(-1,1)]
        k=v
        for i in range(4):
            y=.836-.28*i if i<3 else 0; z=.16+.30*i; x=-W/2+.13
            while x<W/2-.06:
                h=rng.uniform(.14,.30) if i else rng.uniform(.22,.38); c=np.array(C[(k*5+i)%6])*rng.uniform(.9,1.08); jar(m,x,y,z+rng.normal(0,.015),h,rng,MJ,tuple(c),rng.uniform(.30,.44),14,None,int(rng.integers(3)))
                if m.near and (k*5+i)%6 in(0,3): r=h*.40; [m.tube(MJ,[((x+r*np.sin(a)),y+h*q+.01*np.sin(a*6),z+r*np.cos(a)) for a in np.linspace(0,2*pi,19)],.005,3,tint=[(.14,.26,.62),(.16,.45,.2)][k%2]) for q in(.38,.52)]
                x+=h*.42*2+rng.uniform(.015,.09); k+=1
        for j in range(int(W/.34)):      # dishes stood against the wall
            x=-W/2+.2+.34*j; c=np.array(C[(j*3+v)%6]); 
            with m.push(T(x,1.0,.05),RX(pi/2-.14)): m.lathe(MJ,[(0,.0),(.08,.0),(.15,.03),(.148,.036),(.08,.012),(0,.010)],18 if m.near else 7,tint=c); m.lathe(MJ,[(.118,.026),(.104,.022)],18,tint=(.16,.28,.60)) if m.near else None
    return f
def finches(v):
    """small cages of split cane with finches and larks, hung and stacked"""
    def f(m):
        rng=R_(7970+v); P=[(-.45,0,.25),(.0,0,.28),(.48,0,.24),(-.22,.36,.26),(.27,.36,.25),(.02,.72,.25)] if v else [(-.7,1.55,.2),(-.25,1.75,.22),(.22,1.5,.2),(.66,1.7,.22),(-.5,0,.3),(.1,0,.28),(-.2,.34,.28)]
        if not v: m.tube(GR,[(-.95,2.12,.2),(.95,2.10,.2)],.022,5); [m.tube(GR,[(s*.92,0,.15),(s*.92,2.15,.2)],.024,5) for s in(-1,1)]
        for x,y,z in P:
            w,h,d=.17,.30,.13; 
            for yy in(.01,.16,h): m.tube(BR,[(x-w,y+yy,z-d),(x+w,y+yy,z-d),(x+w,y+yy,z+d),(x-w,y+yy,z+d),(x-w,y+yy,z-d)],.007,4,tint=(1.5,1.2,.75))
            N=9 if m.near else 3; [m.tube(BR,[(a,y,b),(a,y+h,b)],.0035,3,tint=(1.5,1.2,.75)) for a,b in [(x-w+2*w*i/N,z+s*d) for i in range(N+1) for s in(-1,1)]+[(x+s*w,z-d+2*d*i/N) for i in range(N+1) for s in(-1,1)]]; m.box(BR,x-w,y,z-d,x+w,y+.012,z+d,tint=(1.2,1,.7)); [m.tube(BR,[(x-w+2*w*i/N,y+h,z-d),(x-w+2*w*i/N,y+h,z+d)],.0035,3,tint=(1.5,1.2,.75)) for i in range(N+1)]
            m.tube(GR,[(x-w,y+.11,z),(x+w,y+.11,z)],.005,4)
            for b in range(int(rng.integers(1,4))): c=[(.62,.52,.20),(.75,.26,.14),(.42,.34,.24),(.34,.44,.20)][rng.integers(4)]; bx=x+rng.uniform(-.1,.1); lump(m,PL,(bx,y+.145,z),.026,rng,c,(1,1,1.5),.08,8); lump(m,PL,(bx,y+.172,z+.028),.015,rng,np.array(c)*.8,(1,1,1.1),.05,6)
            if y>1: m.tube(RO,[(x,y+h,z),(x,2.1,.2)],.004,3)
    return f
MORE={'flowers':(flowers,3),'fruit':(fruit,3),'hamrail':(hamrail,3),'majol':(majol,3),'finches':(finches,2),'nails':(nails,5),'dice':(dice,2),'vat':(vat,4),'dyetub':(dyetub,6),'dripbar':(dripbar,4),'dyestuff':(dyestuff,2),'l_dye':(l_dye,6),'forge':(forge,2),'ironbars':(ironbars,2),'scrap':(scrap,2),'pansrow':(pansrow,2),'cheeses':(cheeses,3),'oiljars':(oiljars,2),'counter':(counter,3),'clothwall':(clothwall,3),'eagle':(eagle,1),'measuring':(measuring,2),
      'meat':(meat,3),'vegbench':(vegbench,3),'birdbaskets':(birdbaskets,2),'trough':(trough,2),'hovel':(hovel,2),'rubble':(rubble,3),'woolcart':(woolcart,3),'bareyoke':(bareyoke,1),'packs':(packs,2)}
wares.V.update(MORE); wares.PARTS.update({(f'{k}.{i}'):f(i) for k,(f,n) in MORE.items() for i in range(n)})
