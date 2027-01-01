"""Working things of the streets and the river, several versions of each, no two boards alike: planked boats, ox carts, pack mules, market stalls under cloth hung by the solver, barrels, stacked wood.
Goods are those of mid April just after Easter (Easter 1505 was 23 March): cabbage and greens, broad beans, onions, garlic, lemons, eggs, March cheese, bread, salted fish, pots, cloth. Nothing from America."""
from lib import *
from scipy.interpolate import CubicSpline
import figlib as Fg, sculpt as sc
from linens import Air,cat,rope,pole,thin,LINEN,WOOL,MADDER,WOAD
PF='stone_pietraforte'; CL='cloth_awning'; DK='wood_dark'; GR='wood_grey'; BR='wood_shutter_brown'; PL='wall_plaster_rose'
R_=lambda k: np.random.default_rng(k)
def board(m,mat,a,b,w,t,rng,up=(0,1,0),n=6,tint=1.,bow=.012):
    """a sawn board from a to b: edges not quite straight, corners worn, ends a little out of square"""
    a,b=np.array(a,float),np.array(b,float); d=b-a; L=np.linalg.norm(d); d/=L; up=np.array(up,float); s=np.cross(up,d); s/=np.linalg.norm(s); u=np.cross(d,s); n=n if m.near else 2; T_=np.linspace(0,1,n); e1=rng.normal(0,bow*.6,n); e2=rng.normal(0,bow*.6,n); by=np.sin(T_*pi)*rng.normal(0,bow); r=min(t*.35,.008); G=[]
    prof=[(-1,-t/2+r),(-1,t/2-r),(-1+2*r/w,t/2),(1-2*r/w,t/2),(1,t/2-r),(1,-t/2+r),(1-2*r/w,-t/2),(-1+2*r/w,-t/2),(-1,-t/2+r)]
    for q in prof: G.append(a+np.outer(T_*L,d)+np.outer(q[0]*w/2+(e1 if q[0]<0 else e2),s)+np.outer(q[1]+by,u))
    G=np.array(G); c=np.asarray(tint)*rng.uniform(.82,1.16)*np.ones(3); m.grid(mat,G,tint=c,smooth=False)
    for k,f in((0,1),(-1,-1)): P=G[:-1,k]; m.add(mat,P,[[0,i,i+1][::f] for i in range(1,len(P)-1)],tint=c*.8)
def lump(m,mat,c,r,rng,tint,sq=(1,1,1),amp=.12,n=9,f=3.):
    """a roundish thing: loaf, cabbage, stone, sack"""
    n=n if m.near else 4; th=np.linspace(0,pi,n); ph=np.linspace(0,2*pi,n+5); k=rng.uniform(0,6.28,6); T_,P_=np.meshgrid(th,ph,indexing='ij'); x,y,z=np.sin(T_)*np.sin(P_),-np.cos(T_),np.sin(T_)*np.cos(P_); q=1+amp*(np.sin(f*x+k[0])*np.sin(f*1.3*y+k[1])+.6*np.sin(f*2.1*z+k[2]+x*2)*np.sin(f*1.7*x+k[3])); G=np.stack([x*q*r*sq[0]+c[0],y*q*r*sq[1]+c[1],z*q*r*sq[2]+c[2]],-1); m.grid(mat,G,tint=tint)
def coil(m,x,y,z,r,turns,rng,th=.014):
    a=np.linspace(0,turns*2*pi,int(turns*(16 if m.near else 6))); q=r*(1+.10*np.sin(a*1.37+1)+rng.normal(0,.01)); m.tube('rope',np.c_[x+q*np.cos(a),y+th+a/(2*pi)*th*.8+.006*np.sin(a*3.3),z+q*np.sin(a)],th,5 if m.near else 3)
def sack(m,x,y,z,rng,h=.55,tint=(.80,.68,.47),lean=0.):
    """tied sack: slumped, folds running to the neck"""
    n=19 if m.near else 7; a=np.linspace(0,2*pi,n); t=np.r_[np.linspace(0,1,12 if m.near else 5),1.0]; k=rng.uniform(0,6.28,4); w=np.interp(t,[0,.06,.3,.62,.80,.86,1.0],[.02,.21,.265,.225,.085,.065,.105]); w[-1]=.004; w=w*h/.55; G=[]
    for i,s in enumerate(t): fold=(.018+.05*max(0,s-.35))*np.sin(a*7+k[0])*(s>.05)+.03*np.sin(a*2+k[1]+s*3)*(s<.8); r=w[i]*(1+fold*2.2); G.append(np.c_[x+r*np.sin(a)+lean*s*h,np.full(n,y+h*s*(1-.05*np.sin(k[2])))-.03*np.cos(a+k[3])*(s<.8),z+r*np.cos(a)*.86])
    m.grid(CL,np.array(G),tint=np.array(tint)*rng.uniform(.8,1.1)); m.tube('rope',[(x+lean*.84*h+.07*np.cos(b),y+h*.86,z+.06*np.sin(b)) for b in np.linspace(0,2*pi,9)],.010,4) if m.near else None
def basket(m,x,y,z,r,h,rng,tint=(1.5,1.2,.75)):
    """withy basket: bulging, woven rows, a rolled rim"""
    n=30 if m.near else 8; a=np.linspace(0,2*pi,n+1); rows=11 if m.near else 3; t=np.linspace(0,1,rows); e=rng.uniform(.93,1.07); G=[]
    for i,s in enumerate(t): q=r*(.72+.28*np.sin(s*1.9))*(1+(.035*(-1)**(np.arange(n+1)+i) if m.near else 0)); q=np.broadcast_to(q,(n+1,)).copy(); q[-1]=q[0]; G.append(np.c_[x+q*np.sin(a)*e,np.full(n+1,y+h*s),z+q*np.cos(a)/e])
    G=np.array(G); cc=np.array(tint)*rng.uniform(.8,1.15); m.grid(BR,G,tint=cc,smooth=False); m.grid(BR,(G-[x,0,z])*[.94,1,.94]+[x,.004,z],tint=cc*.6,flip=True) if m.near else None; m.tube(BR,np.c_[x+r*1.0*np.sin(a)*e,np.full(n+1,y+h),z+r*1.0*np.cos(a)/e],.016,5 if m.near else 3,tint=tint); return y+h*.72
def fill(m,x,y,z,r,rng,what):
    if not m.near: lump(m,PL,(x,y,z),r*.9,rng,dict(egg=(1.5,1.42,1.25),lemon=(1.25,.95,.16),onion=(1.0,.60,.36),garlic=(1.4,1.35,1.22),bean=(.36,.55,.18),bread=(.95,.58,.28),cabbage=(.36,.74,.38),nut=(.62,.42,.24),fig=(.42,.30,.20)).get(what,(1,.8,.5)),(1,.35,1)); return
    s,c,q=dict(egg=(.030,(1.5,1.38,1.2),(.8,1,.8)),lemon=(.036,(1.2,.88,.13),(1.25,.95,.95)),onion=(.042,(.98,.56,.33),(1,.85,1)),garlic=(.034,(1.38,1.32,1.2),(1,.8,1)),bean=(.05,(.30,.50,.15),(1.9,.24,.30)),bread=(.13,(.92,.55,.27),(1.05,.55,1)),cabbage=(.12,(.34,.72,.38),(1,.85,1)),nut=(.022,(.6,.41,.23),(1,1,1)),fig=(.026,(.40,.28,.19),(1,.7,1)))[what]
    N=int(min(70,2.3*(r/s)**2)); g=2.39996
    for i in range(N if what=='cabbage' else 0): rr=r*np.sqrt((i+.5)/N)*.9; cabbage(m,x+rr*np.cos(i*g),y+.05+(r*r-rr*rr)*.4/r,z+rr*np.sin(i*g),s*rng.uniform(.8,1.1),rng)
    for i in range(0 if what=='cabbage' else N): rr=r*np.sqrt((i+.5)/N)*.93; b=i*g+rng.normal(0,.2); yy=y+(r*r-rr*rr)*.75/r*.55+rng.normal(0,s*.2); lump(m,PL,(x+rr*np.cos(b),yy,z+rr*np.sin(b)),s*rng.uniform(.8,1.18),rng,np.array(c)*rng.uniform(.75,1.2)*[1,rng.uniform(.93,1.07),1],(q[0],q[1],q[2]) if rng.random()<.5 else (q[2],q[1],q[0]),.10,6 if s<.05 else 9)
def cabbage(m,x,y,z,r,rng):
    """tight head with loose outer leaves, blue-green to purple"""
    c=np.array([(.34,.72,.38),(.28,.60,.40),(.46,.78,.36),(.46,.30,.46)][rng.choice(4,p=[.4,.25,.25,.10])])*rng.uniform(.85,1.12); lump(m,PL,(x,y,z),r*.86,rng,c*1.12,(1,.9,1),.10,7 if m.near else 5)
    for k in range(6 if m.near else 0):
        a=k*1.05+rng.uniform(0,.5); u=np.linspace(-1,1,5); G=[]
        for q,o,h in((.15,.62,-.72),(.6,1.10,-.30),(1.,1.26,.30),(1.1,1.16,.62)): w=.62*r*(1.2-abs(q-.7)); G.append(np.c_[x+np.cos(a)*r*o*(1-.14*u*u)-np.sin(a)*w*u,y+r*h+.05*r*np.sin(u*6+k)*q,z+np.sin(a)*r*o*(1-.14*u*u)+np.cos(a)*w*u])
        m.grid(PL,np.array(G),tint=c*rng.uniform(.72,1.0)); m.grid(PL,np.array(G)[::-1]-[0,.002,0],tint=c*.7)
def leafy(m,x,y,z,r,rng,c=(.34,.55,.20)):
    """bunch of greens"""
    for k in range(13 if m.near else 4):
        a=rng.uniform(0,6.28); l=r*rng.uniform(.7,1.3); w=l*.36; t=np.linspace(0,1,5); u=np.array([-1,-.4,.4,1]); d=np.array([np.cos(a),np.sin(a)]); s=np.array([-d[1],d[0]]); G=np.array([[(x+d[0]*l*q+s[0]*w*v*np.sin(min(1,q+.15)*2.6),y+l*.75*np.sin(q*2.2)+.03*abs(v)*q+.012*np.sin(v*9+q*7),z+d[1]*l*q+s[1]*w*v*np.sin(min(1,q+.15)*2.6)) for v in u] for q in t]); cc=np.array(c)*rng.uniform(.7,1.3); m.grid('grass',G,tint=cc); m.grid('grass',G,tint=cc*.8,flip=True)
# ------------------------------------------------------------------------------ river boats
def hull(m,L,B,rng,tar=.0,sheer=.62,strakes=4,raw=False):
    """flat-bottomed navicello: bottom boards, three or four strakes a side, ribs, thwarts, all of uneven boards; tarred outside"""
    ns=27 if m.near else 9; U=np.linspace(-1,1,ns); k=rng.uniform(0,6.28,4); warp=lambda u: .015*np.sin(u*5+k[0])
    def S(u,v,s): b0=(B/2)*(1-np.abs(u)**2.8)*.70+.05; y0=-.14+.80*np.abs(u)**3.2*(1.1 if True else 1); b1=(B/2)*(1-np.abs(u)**2.6)+.09+warp(u); y1=.46+sheer*np.abs(u)**2.8; return np.stack([u*L/2+np.sign(u)*v*.18*np.abs(u)**6,y0+(y1-y0)*v,s*(b0+(b1-b0)*v**.85)],-1)
    E=np.linspace(0,1,strakes+1); base=np.array((.60,.52,.46) if not raw else (1.25,1.08,.86))
    for s in(-1,1):
        for i in range(strakes):
            wv=.012*np.sin(U*3+k[1]+i); v0=np.clip(E[i]-.035*(i>0)+wv*(i>0),0,1); v1=np.clip(E[i+1]+wv*(i<strakes-1),0,1); lap=.011; c=base*rng.uniform(.72,1.25); c=c if rng.random()>.10 else np.array((1.15,1.0,.8))
            rows=[S(U,v0+(v1-v0)*t,s)+np.outer(np.ones(ns),[0,0,s*(lap*(1-t)+.004)]) for t in(0,.02,.5,1)]; rows[0]=S(U,v0,s); m.grid(DK,np.array(rows),tint=c,flip=s<0); inn=[S(U,v0+(v1-v0)*t,s)-np.array([0,0,s*.026]) for t in(0,1)]; m.grid(GR,np.array(inn),tint=np.array((.80,.70,.58))*rng.uniform(.75,1.2),flip=s>0)
        top=S(U,np.ones(ns),s); m.tube(DK,top+[0,.008,-s*.012],.030,6 if m.near else 4,tint=(.9,.78,.66)); m.tube(DK,S(U,np.full(ns,E[-2]),s)+[0,0,s*.020],.018,5,tint=(.7,.6,.5)) if m.near else None
    a=S(U,np.zeros(ns),-1); b=S(U,np.zeros(ns),1); nb=5 if m.near else 2
    for i in range(nb): f0,f1=i/nb,(i+1)/nb-.012; q=np.array([a*(1-f0)+b*f0,a*(1-f1)+b*f1]); m.grid(DK,q,tint=base*rng.uniform(.7,1.2)); m.grid(GR,q+[0,.03,0],tint=np.array((.55,.47,.38))*rng.uniform(.75,1.15),flip=True)
    for s in(-1,1): e=S(np.array([s*1.]),np.linspace(0,1,3)[:,None].ravel(),1) if False else None; m.tube(DK,[(s*(L/2-.10),.60,0),(s*(L/2+.06),.42+sheer,0),(s*(L/2+.15),.60+sheer,0)],[.045,.05,.040],7 if m.near else 4,tint=(.8,.68,.56),caps=True)
    if m.near:
        for u in np.linspace(-.78,.78,8):      # ribs
            u=u+rng.normal(0,.02); v=np.r_[np.linspace(1,0,5),np.linspace(0,1,5)]; P=np.vstack([S(np.full(5,u),np.linspace(.98,.05,5),-1)+[0,.02,.05],S(np.full(5,u),np.linspace(.05,.98,5),1)+[0,.02,-.05]]); m.tube(GR,P,.028,5,tint=np.array((.8,.68,.55))*rng.uniform(.8,1.15))
    for u in(-.52,.03,.56): q=S(np.array([u]),np.array([.72]),1)[0]; board(m,GR,(q[0],q[1],-q[2]+.02),(q[0]+rng.normal(0,.03),q[1],q[2]-.02),rng.uniform(.18,.26),.035,rng,tint=(1.0,.88,.72)) if m.near or u==.03 else None
    return S
def boat_load(m,k,rng,L):
    fl=.0
    if k==0:      # fisherman: net heap, basket, pole
        for i in range(9 if m.near else 2): a=np.linspace(0,2*pi*rng.uniform(.8,1.6),26); q=rng.uniform(.12,.42); m.tube('rope',np.c_[1.5+q*np.cos(a)*1.2+rng.normal(0,.06),.10+.05*i+.03*np.sin(a*4+i),q*np.sin(a)+rng.normal(0,.05)],.016,4,tint=(.75,.62,.46))
        basket(m,-1.0,.02,.25,.24,.30,rng); lump(m,PL,(-1.0,.26,.25),.18,rng,(.55,.58,.60),(1,.35,1),.2)
    if k==1:
        for x,z,a in((-1.4,.24,.1),(-.55,-.22,-.05),(.95,.20,.08)): 
            with m.push(T(x,.32,z),RY(a),RZ(pi/2)): cask(m,.72,.25,rng)
    if k==2:      # firewood, bark on
        for i in range(34 if m.near else 9): y=.10+.115*(i//7); m.tube(BR,[(-1.7+rng.normal(0,.12)+(i%2)*1.6,y,-.40+(i%7)*.135+rng.normal(0,.02)),(-.25+rng.normal(0,.12)+(i%2)*1.6,y+rng.normal(0,.03),-.40+(i%7)*.135+rng.normal(0,.03))],rng.uniform(.045,.075),7 if m.near else 4,tint=np.array((1.0,.85,.68))*rng.uniform(.6,1.3),caps=True)
    if k==3: [sack(m,x,.02+(.38 if i>4 else 0),z,rng,rng.uniform(.48,.62),lean=rng.normal(0,.12)) for i,(x,z) in enumerate(((-1.7,.2),(-1.2,-.25),(-.7,.22),(1.0,-.2),(1.5,.2),(-1.4,.0),(1.25,.05)))]
    if k==4: board(m,GR,(-2.0,.40,.1),(1.9,.47,-.15),.24,.04,rng,tint=(1.2,1.05,.85)); coil(m,-2.4,.12,0,.18,4,rng); lump(m,CL,(1.4,.18,.1),.34,rng,(.7,.60,.45),(1.5,.45,.9),.22)
def boat(v,sand=False):
    def f(m):
        rng=R_(700+v+40*sand); L=[8.4,7.2,9.3,8.0,6.4][v%5]; B=[1.9,1.65,2.1,1.85,1.55][v%5]; hull(m,L,B,rng,sheer=[.62,.50,.72,.58,.46][v%5],raw=v==3)
        if sand:      # river sand, dug wet: a heap with the shovel in it
            nx,nz=(30,13) if m.near else (6,4); X,Z=np.meshgrid(np.linspace(-1,1,nx),np.linspace(-1,1,nz)); H=np.maximum(0,1-X**2*.95-Z**2*.9)**.7*.52*(1+.22*np.sin(X*4.3+v)*np.sin(Z*2+1)+.05*np.sin(X*19)*np.sin(Z*11+X*7)); G=np.stack([X*L*.29,.03+H,Z*B*.33],-1); m.grid('sand',G[::-1],tint=(1.0,.94,.84)); m.tube(GR,[(.7,.35,.1),(1.5,1.35,.35)],.02,6); board(m,'iron',(.52,.18,.05),(.74,.42,.11),.22,.012,rng) if m.near else None
        else: boat_load(m,v,rng,L)
        z=rng.uniform(.1,.45); m.tube(GR,[(-L*.42,.58,z),(-.2,.62,z+.05),(L*.33,.60,z-.12)],[.026,.028,.022],6 if m.near else 4,tint=(1.3,1.15,.95)); coil(m,L*.40,.50,0,.13,4,rng,.012)
        if v%2==0: m.tube(GR,[(-1.9,.55,-.5),(.9,.60,-.62)],.022,6 if m.near else 4,tint=(1.2,1.05,.85)); board(m,GR,(.9,.60,-.62),(1.75,.615,-.655),.15,.022,rng,tint=(1.2,1.05,.85))
    return f
def boat_up(v):
    def f(m):
        rng=R_(760+v); s=1 if v%2 else -1
        with m.push(T(0,.26,0),RZ(.045*s),RX(.15*s+.02*v)): boat((v*2+4)%5)(m)
        m.tube(GR,[(4.7,-.5,1.0*s),(4.8,.9+.2*rng.random(),.93*s)],[.075,.06],7,caps=True); m.tube('rope',[(3.9,.85,.05),(4.35,.35,.5*s),(4.77,.62,.94*s)],.016,5); [m.tube(GR,[(x,-.03,-1.0),(x+rng.normal(0,.1),.02,1.0)],.09,7 if m.near else 4,caps=True) for x in(-1.8,1.6)]
    return f
# ------------------------------------------------------------------------------ casks, wood
def cask(m,h,r,rng):
    """staved cask on its foot: each stave its own tone, hoops of split hazel, the head set in"""
    ns=17 if m.near else 7; a=np.linspace(0,2*pi,ns+1); t=np.linspace(0,1,7 if m.near else 3); q=r*(.80+.20*np.sin(np.clip(t*.92+.04,0,1)*pi)**.8)
    for i in range(ns): b=np.linspace(a[i]+.012,a[i+1]-.012,2); m.grid(BR,np.array([np.c_[q[j]*np.sin(b),np.full(2,h*t[j]),q[j]*np.cos(b)] for j in range(len(t))]),tint=np.array((1.25,.98,.70))*rng.uniform(.68,1.2))
    m.lathe(DK,[(q[j]*.965,h*t[j]) for j in range(len(t))],ns,tint=(.35,.3,.26))
    for f in(.06,.14,.30,.70,.86,.94) if m.near else (.12,.88): R=r*(.80+.20*np.sin(np.clip(f*.92+.04,0,1)*pi)**.8)+.007; m.tube(GR if rng.random()<.6 else BR,[(R*np.sin(b),h*f+.004*np.sin(b*2),R*np.cos(b)) for b in np.linspace(0,2*pi,18 if m.near else 7)],.011,5 if m.near else 3,tint=(1.1,.95,.75))
    if m.near: [m.grid(BR,np.array([np.c_[q[i]*.93*np.sin(a),np.full(ns+1,h*u_),q[i]*.93*np.cos(a)] for u_ in(u0,u1)]),tint=(.95,.75,.55),flip=True) for i,u0,u1 in((-1,.95,1.0),(0,0,.05))]
    for y,fl in((h*.955,False),(h*.045,True)): R=q[0]*.97; m.add(GR,np.vstack([[0,y,0],np.c_[R*np.sin(a),np.full(ns+1,y),R*np.cos(a)]]),[[0,i,i+1][::-1 if fl else 1] for i in range(1,ns+1)],tint=(1.05,.9,.7))
def barrels(v):
    def f(m):
        rng=R_(820+v); up=[[(0,0),(.70,.12),(.28,.66)],[(0,0),(.75,-.08)],[(0,0)],[(0,0),(.66,.05),(1.35,-.1),(.35,.62)],[(-.2,.3)]][v%5]; dn=[[],[(.2,.95,.2),(.95,.9,-.25)],[(.85,.1,1.2),(1.0,.8,1.35)],[],[(.75,0,.1),(.8,.62,.05)]][v%5]
        for x,z in up: 
            with m.push(T(x,0,z),RY(rng.uniform(0,6))): cask(m,rng.uniform(.74,.92),rng.uniform(.25,.32),rng)
        for x,z,a in dn:
            r=rng.uniform(.26,.31)
            with m.push(T(x-.4*np.cos(a),r,z),RY(a),RZ(-pi/2)): cask(m,.84,r,rng)
        if v==0: 
            with m.push(T(.36,.88,.22),RY(1)): cask(m,.60,.22,rng)
        if v in(1,3): basket(m,-.55,0,.35,.26,.36,rng)
    return f
def wood(v):
    """cordwood: split and round, bark and pale ends; stacked between stakes, against nothing, or thrown down"""
    def f(m):
        rng=R_(860+v); W=[2.8,2.2,3.4,1.8,2.4][v%5]; rows=[6,8,5,7,0][v%5]; tid=v%5!=4; N=int(W/.19) if m.near else 5
        def log(x,y,z,l,r,ax,split):
            n=(4 if split else 8) if m.near else 4; d=np.array([np.sin(ax),0,np.cos(ax)]); a=np.array([x,y,z]); P=np.array([a-d*l/2,a+d*0+[0,rng.normal(0,.008),0],a+d*l/2]); c=np.array((.92,.78,.60))*rng.uniform(.55,1.25); m.tube(BR if not split else GR,P,[r*rng.uniform(.9,1.1),r,r*rng.uniform(.85,1.05)],n,tint=c if not split else c*1.5); e=np.linspace(0,2*pi,n+1)[:-1]+.4
            for s in(-1,1): q=a+d*s*(l/2+.002); sd=np.cross([0,1,0],d); m.add(GR,q+r*1.02*(np.outer(np.cos(e),sd)+np.outer(np.sin(e),[0,1,0])),[[0,i,i+1][::s] for i in range(1,n-1)],tint=np.array((1.65,1.32,.92))*rng.uniform(.75,1.15))
        if tid:
            top=np.zeros(N); 
            for j in range(rows if m.near else 3):
                for i in range(N): r=rng.uniform(.062,.105)*(1 if m.near else 1.8); x=-W/2+(i+.5*(j%2)+.5)*W/N+rng.normal(0,.012); y=(j+.5)*(.172 if m.near else .36)+rng.normal(0,.012); log(x,y,rng.normal(0,.05),rng.uniform(.9,1.1),r,rng.normal(0,.05),rng.random()<.55) if j<rows-1 or rng.random()<.6 else None
            for x in(-W/2-.06,W/2+.10): pole(m,[(x,-.2,-.25),(x+rng.normal(0,.06),rows*.18+.25,-.22)],.035,.02,v)
        for i in range((9 if tid else 34) if m.near else 4): a=rng.uniform(0,6.28); q=rng.uniform(0,.9); hh=0 if tid else max(0,.55*(1-q))*rng.random(); log((W/2+.5+rng.normal(0,.25)) if tid else q*np.cos(a)*1.2,.09+hh,(rng.normal(.2,.5)) if tid else q*np.sin(a),rng.uniform(.8,1.05),rng.uniform(.055,.095),rng.uniform(0,3.1),rng.random()<.5)
        if v==1: lump(m,'stone_rubble',(-W/2-.5,.10,.3),.16,rng,(1,1,1))
        if v in(0,3): log(W/2+.75,.22,-.35,.45,.22,0,False)
    return f
# ------------------------------------------------------------------------------ beasts and carts
_B={}
def ox(m,seed=0,load=False,mule=False):
    """Chianina ox, white with grey shoulders, or a brown mule: one smooth body from a distance field, muscles, dewlap, cloven feet"""
    key=(m.near,m.cine,seed,mule)
    if key not in _B:
        rng=R_(900+seed); st=rng.uniform(-.10,.10,4); hd=rng.uniform(-.10,.06)
        def f(P):
            c,b,s=sc.cone,sc.ball,sc.smin; X=np.abs(P[:,0]); A=np.c_[X,P[:,1:]]; q=lambda Q,a,b_,ra,rb: c(Q,a,b_,ra,rb)[0]
            if not mule:
                d=q(P,(0,1.12,-.72),(0,1.10,-.05),.335,.375); d=s(d,q(P,(0,1.10,-.05),(0,1.16,.55),.37,.29),.14); d=s(d,b(P,(0,.92,-.10),(.33,.27,.55)),.12); d=s(d,b(A,(.17,1.20,-.86),(.15,.24,.22)),.10); d=s(d,b(P,(0,1.47,.42),(.12,.11,.26)),.12)
                d=s(d,q(P,(0,1.22,.60),(0,1.36+hd*.5,1.02),.25,.17),.14); d=s(d,q(P,(0,.92,.72),(0,1.14,1.05),.055,.05),.14); h0=(0,1.40+hd,1.10); h1=(0,1.10+hd,1.52); d=s(d,q(P,h0,h1,.135,.088),.08); d=s(d,b(P,(0,1.09+hd,1.53),(.098,.075,.07)),.04); d=s(d,b(A,(.095,1.37+hd,1.20),(.05,.045,.055)),.04); d=np.maximum(d,-b(A,(.118,1.36+hd,1.225),(.018,.018,.022))); d=np.maximum(d,-b(A,(.045,1.10+hd,1.600),(.018,.014,.02)))
                d=s(d,b(A,(.24,1.42+hd,1.03),(.13,.028,.055)),.035); legs=(((.21,1.02,-.86),(.20,.60,-.93),(.19,.55,-.98),(.18,.10,-.90)),((.20,.95,.52),(.18,.52,.55),(.18,.50,.55),(.18,.10,.54))); R=((.20,.10,.075,.055),(.155,.085,.075,.052)); foot=.075
            else:
                d=q(P,(0,1.13,-.62),(0,1.10,.05),.275,.285); d=s(d,q(P,(0,1.10,.05),(0,1.16,.48),.285,.24),.12); d=s(d,b(P,(0,.98,-.10),(.25,.22,.50)),.10); d=s(d,b(A,(.13,1.18,-.72),(.13,.21,.20)),.09); d=s(d,q(P,(0,1.20,.50),(0,1.62+hd,.92),.19,.115),.12); d=s(d,q(P,(0,1.44,.60),(0,1.74+hd,.93),.05,.04),.05); h0=(0,1.68+hd,.95); h1=(0,1.32+hd,1.36); d=s(d,q(P,h0,h1,.105,.062),.06); d=s(d,b(P,(0,1.31+hd,1.38),(.068,.058,.055)),.03); d=s(d,b(A,(.07,1.62+hd,1.06),(.035,.035,.045)),.03); d=np.maximum(d,-b(A,(.092,1.62+hd,1.08),(.015,.015,.02))); d=s(d,q(A,(.055,1.76+hd,.90),(.115,2.02+hd,.90),.038,.016),.03)
                legs=(((.16,1.02,-.74),(.15,.60,-.80),(.15,.55,-.84),(.145,.12,-.78)),((.15,.95,.44),(.14,.52,.46),(.14,.50,.46),(.14,.12,.45))); R=((.165,.082,.055,.040),(.12,.068,.055,.038)); foot=.056
            for i,(L_,r) in enumerate(zip(legs,R)):
                for g in(0,1):
                    sg=1 if g else -1; Q=P.copy(); Q[:,0]=P[:,0]*sg; Q[:,2]=P[:,2]-st[i*2+g]*np.clip((1.0-P[:,1])/.9,0,1); d=s(d,q(Q,L_[0],L_[1],r[0],r[1]),.09); d=s(d,q(Q,L_[2],L_[3],r[2],r[3]),.05); d=s(d,b(Q,(L_[2][0],L_[2][1]+.01,L_[2][2]),(r[2]*1.12,.07,r[2]*1.15)),.03); fz=L_[3][2]+.03; h=np.maximum(q(Q,(L_[3][0],.10,fz-.02),(L_[3][0],.02,fz+.02),r[3]*1.05,foot),-Q[:,1]+.004); d=s(d,h,.02); d=np.maximum(d,-sc.bx(Q,(L_[3][0],.02,fz+.07),(.005,.045,.05),.003)) if not mule else d
            return d+.0035*np.sin(9*P[:,0]+2)*np.sin(11*P[:,1])*np.sin(8*P[:,2])+.002*np.sin(31*P[:,1]+4*P[:,2])*(P[:,2]>.55)
        t=Mesh(m.lod); sc.nets(t,PL,f,(-.45,-.02,-1.25),(.45,2.1,1.68),.026 if m.near else .085); V,N,U,C,F=list(merged(t).values())[0][:5]; w=vnoise(V,4,seed); y,z=V[:,1],V[:,2]
        if mule: c=np.array((.40,.27,.18))*(.8+.45*w)[:,None]; c=np.where((V[:,1]<.45)[:,None],c*.55,c); pale=np.clip((.88-y)*6,0,1)*np.clip(1-abs(z+.1)*1.4,0,1)+np.clip((z-1.34)*7,0,.55); c=c*(1-pale[:,None]*.8)+np.array((.85,.70,.52))*pale[:,None]*.8
        else: g=np.clip((z-.1)*1.3,0,.55)*np.clip((y-.5)*2,0,1); c=np.array((1.28,1.22,1.10))*(.88+.2*w-g*.55)[:,None]; c=np.where((z>1.50)[:,None]&(y<1.2)[:,None],np.array((.22,.19,.18)),c); dirt=np.clip((.75-y)*1.6,0,1)*(.4+.6*w); c=c*(1-.55*dirt[:,None])+np.array((.42,.32,.22))*.55*dirt[:,None]
        ho=np.clip((.075-y)*60,0,1)[:,None]; c=c*(1-ho)+np.array((.13,.11,.10))*ho; _B[key]=(V,F,N,U,c,hd)
    V,F,N,U,c,hd=_B[key]; m.add(PL,V,F,N,U,c)
    if not mule:
        for s in(-1,1): m.tube(PL,[(s*.10,1.53+hd,1.06),(s*.22,1.58+hd,1.07),(s*.32,1.68+hd,1.10),(s*.34,1.82+hd,1.14)],[.034,.030,.021,.006],7 if m.near else 4,tint=(1.15,1.02,.80))
        T0=[(0,1.32,-1.02),(.02,1.18,-1.14),(.03,.80,-1.13),(.02,.56,-1.10)]
    else: T0=[(0,1.24,-.90),(.02,1.10,-1.0),(.02,.75,-1.02),(.01,.45,-1.0)]
    m.tube(PL,T0,[.035,.024,.02,.05],6 if m.near else 4,tint=(.95,.88,.78) if not mule else (.13,.10,.08))
def wheel(m,x,y,z,R,rng):
    """spoked cart wheel: fellies in six pieces, iron tyre, turned nave"""
    n=30 if m.near else 9; sp=10 if m.near else 4
    with m.push(T(x,y,z),RX(rng.uniform(0,6)),RZ(rng.normal(0,.02))):
        for k in range(6 if m.near else 1):
            a=np.linspace(k/6*2*pi+.008,(k+1)/6*2*pi-.008,6) if m.near else np.linspace(0,2*pi,n+1); c=np.array((1.15,1.0,.82))*rng.uniform(.72,1.15); q=[(R-.10,-.045),(R-.005,-.045),(R-.005,.045),(R-.10,.045),(R-.10,-.045)]; m.grid(GR,np.array([np.c_[np.full(len(a),w),r*np.sin(a),r*np.cos(a)] for r,w in q])[::-1],tint=c,smooth=False)
        a=np.linspace(0,2*pi,n+1); m.grid('iron',np.array([np.c_[np.full(n+1,w),r*np.sin(a),r*np.cos(a)] for r,w in((R-.006,-.042),(R+.008,-.038),(R+.008,.038),(R-.006,.042))])[::-1],smooth=False)
        for k in range(sp): a=k/sp*2*pi; d=np.array([0,np.sin(a),np.cos(a)]); m.tube(GR,[d*.10,d*(R*.5)+[.004,0,0],d*(R-.09)],[.034,.027,.030],5 if m.near else 3,tint=np.array((1.1,.95,.78))*rng.uniform(.8,1.15))
        with m.push(RZ(pi/2)): m.lathe(GR,[(0,-.20),(.055,-.20),(.075,-.17),(.115,-.05),(.115,.05),(.075,.17),(.055,.20),(0,.20)],12 if m.near else 5,tint=(.95,.8,.65)); [m.lathe('iron',[(r-.004,h-.012),(r+.004,h-.01),(r+.004,h+.01),(r-.004,h+.012)],12) for r,h in((.10,-.10),(.10,.10))] if m.near else None
LOADS={}
def cart(v,load=None,beasts=True):
    def f(m):
        rng=R_(940+v); R=rng.uniform(.74,.84); two=v%5!=3 or load is not None; fl=.98
        for x in(((-.55,.55) if two else (0,)) if beasts else ()): 
            with m.push(T(x+rng.normal(0,.03),0,3.05+rng.normal(0,.06)),RY(rng.normal(0,.05))): ox(m,(v*2+(x>0))%4)
        for s in(-1,1): wheel(m,s*.86,R,0,R,rng)
        m.tube(GR,[(-.95,R,0),(.95,R,0)],.055,7 if m.near else 4); W=.60
        for k in range(6): z=-W+.1+k*.2; board(m,GR,(z,fl,-1.65+rng.normal(0,.04)),(z+rng.normal(0,.01),fl+.01,1.30+rng.normal(0,.04)),.19,.035,rng,tint=(1.05,.9,.74))
        for s in(-1,1): m.tube(GR,[(s*W,.90,-1.7),(s*W*.98,.92,1.35)],.045,6 if m.near else 4)
        fine=hasattr(m,'into'); m.into('pole',(m.M@[0,R,0,1])[:3]) if fine else None
        m.tube(GR,[(0,.90,-.6),(0,.98,1.6),(0,1.22,3.55)],[.06,.055,.042],7 if m.near else 4,tint=(1.0,.85,.7)); yz=3.60
        m.tube(GR,[(-1.02 if two else -.45,1.44,yz),(-.55 if two else -.2,1.54,yz),(0,1.40,yz),(.55 if two else .2,1.54,yz),(1.02 if two else .45,1.44,yz)],[.04,.06,.055,.06,.04],7 if m.near else 4,tint=(1.1,.95,.75)); m.tube('rope',[(0,1.40,yz),(.02,1.25,yz-.05),(0,1.18,yz-.1)],.02,4)
        m.back() if fine else None
        hi=[.62,.62,.35,.75,.62][v%5] if load is None else load[1]; X=[-1.55,-.75,.05,.75,1.22]
        for s in(-1,1):
            for z in X: m.tube(GR,[(s*W,fl-.05,z),(s*(W+.12),fl+hi,z+rng.normal(0,.03))],.022,5 if m.near else 3,tint=(1.1,.95,.78))
            for h in((.3,.62) if hi>.5 else (.33,)): board(m,GR,(s*(W+.02+.12*h/hi*.8),fl+h,-1.62),(s*(W+.02+.12*h/hi*.8),fl+h+rng.normal(0,.015),1.28),.11,.022,rng,up=(1,.15,0),tint=(1.1,.95,.78))
        k=v%5 if load is None else -1
        if load: load[0](m,fl,rng)
        if k==0: [sack(m,x,fl+.02+(.40 if i>6 else 0),z,rng,rng.uniform(.5,.64),lean=rng.normal(0,.10)) for i,(x,z) in enumerate(((-.28,-1.25),(.28,-1.2),(-.27,-.65),(.30,-.6),(-.3,.0),(.27,.05),(.0,.65),(-.05,-.95),(.1,-.3)))]
        if k==1:      # wine: two rows of casks lying
            for x,z in((-.27,-1.2),(.30,-1.15),(-.28,-.2),(.29,-.15),(0,.75)): 
                with m.push(T(x,fl+.29,z-.40),RX(pi/2)): cask(m,.84,.265,rng)
        if k==2:      # dressed stone for a palace site
            for x,z,w,h,l in((-.24,-1.0,.40,.36,.8),(.26,-.9,.44,.40,.95),(.0,.25,.62,.42,.75)): 
                with m.push(T(x,fl+.02,z),RY(rng.normal(0,.08))): m.box(PF,-w/2,0,-l/2,w/2,h,l/2,tint=rng.uniform(.9,1.15)); m.tube('rope',[(-w/2-.01,.02,0),(-w/2-.01,h+.01,0),(w/2+.01,h+.01,.02),(w/2+.01,.02,0)],.014,4)
        if k==3:      # hay, more than it should carry
            nx=34 if m.near else 8; a=np.linspace(0,2*pi,nx+1); G=[]; q=rng.uniform(0,6,3)
            for t in np.linspace(0,1,13 if m.near else 4): r=np.interp(t,[0,.15,.55,.85,1],[.80,1.0,1.08,.72,.05]); n_=1+.07*np.sin(a*5+q[0]+t*7)+.04*np.sin(a*13+q[1]+t*17)+.03*np.sin(a*29+t*31); n_[-1]=n_[0]; G.append(np.c_[r*n_*.78*np.sin(a),np.full(nx+1,fl+.05+1.45*t),-.15+r*n_*1.45*np.cos(a)])
            m.grid('rope',np.array(G),tint=(1.15,1.0,.62))
            for i in range(900 if m.near else 0): a_=rng.uniform(0,6.28); t=rng.uniform(.03,.97); r=np.interp(t,[0,.15,.55,.85,1],[.80,1.0,1.08,.72,.05]); p=np.array([r*.78*np.sin(a_),fl+.05+1.45*t,-.15+r*1.45*np.cos(a_)]); d=rng.normal(0,1,3)*[1,.6,1]+[np.sin(a_)*.8,-.5,np.cos(a_)*.8]; d/=np.linalg.norm(d); l=rng.uniform(.10,.26); s_=np.cross(d,rng.normal(0,1,3)); s_*=.007/np.linalg.norm(s_); m.add('rope',[p-s_,p+s_,p+d*l],[[0,1,2],[2,1,0]],tint=np.array((1.35,1.15,.70))*rng.uniform(.6,1.2))
            m.tube('rope',[(-.75,fl+.3,-.2),(-.6,fl+1.2,-.2),(0,fl+1.50,-.2),(.6,fl+1.2,-.2),(.75,fl+.3,-.2)],.018,5)
        if k==4: basket(m,-.2,fl+.02,-1.2,.27,.42,rng); fill(m,-.2,fl+.34,-1.2,.24,rng,'cabbage'); basket(m,.28,fl+.02,-.7,.25,.38,rng); fill(m,.28,fl+.30,-.7,.22,rng,'onion'); board(m,GR,(-.3,fl+.06,-.2),(.35,fl+.08,1.1),.2,.03,rng)
    return f
def mule(v):
    def f(m):
        rng=R_(980+v); ox(m,v%3,mule=True); blanket=[MADDER,WOOL[1],WOOL[2],WOAD][v%4]; a=np.linspace(-1,1,17 if m.near else 5); zs=np.linspace(-.52,.30,8 if m.near else 3)
        def top(w): G=np.array([np.c_[(.29+w)*np.sin(b_:=a*1.95)*np.where(abs(a)>.75,1.04,1),1.12+(.29+w)*np.cos(b_)-.10*np.maximum(0,abs(a)-.7)+.008*np.sin(a*19+z*7),np.full(len(a),z)+.02*np.sin(a*5)] for z in zs]); return G
        m.grid(CL,top(.018),tint=np.array(blanket)*1.05,flip=True); m.grid(GR,(top(.05)[2:6,4:13] if m.near else top(.05)[:,1:4]),tint=(1.0,.85,.68),flip=True)
        for z in(-.36,.12): m.tube(GR,[(-.20,1.36,z),(0,1.60,z),(.20,1.36,z)],.022,5,tint=(1.05,.9,.7))
        m.tube('rope',[(.30*np.sin(b_)*1.05,1.10+.33*np.cos(b_),-.12) for b_ in np.linspace(0,2*pi,19)],.014,5)
        for s in(-1,1):
            if v%4==0: basket(m,s*.50,.72,-.12,.25,.50,rng); fill(m,s*.50,1.12,-.12,.22,rng,'cabbage' if s>0 else 'onion')
            elif v%4==1: sack(m,s*.46,.74,-.14,rng,.62)
            elif v%4==2: [m.tube(BR,[(s*(.42+.07*(i%3)),.88+.075*(i//3),-.62+rng.normal(0,.05)),(s*(.42+.07*(i%3)),.88+.075*(i//3)+rng.normal(0,.02),.42+rng.normal(0,.05))],.034,6 if m.near else 4,tint=np.array((.95,.8,.62))*rng.uniform(.6,1.2),caps=True) for i in range(15)]
            else:
                with m.push(T(s*.49,.92,-.42),RX(pi/2)): cask(m,.62,.19,rng)
    return f
# ------------------------------------------------------------------------------ market
def awning(m,x0,x1,z0,y0,z1,y1,rng,tint,sag=.10,flap=.35,worn=False,stripe=None):
    """cloth tied at its corners and once or twice between, hung by the solver, its front edge falling free"""
    W=x1-x0; D=np.hypot(z1-z0,y1-y0); d=.085; nu=int(W/d)+1; nv=int((D+flap)/d)+1; U=np.linspace(0,1,nu); S=np.linspace(0,D+flap,nv); G=np.zeros((nv,nu,3)); R=np.zeros((nv,nu,3)); sl=1.045
    for i,s in enumerate(S): t=min(1,s/D); o=max(0,s-D); G[i]=np.c_[x0+U*W,np.full(nu,y1+(y0-y1)*t-o*.97)+.012*np.sin(U*W*5+rng.uniform(0,.4)),np.full(nu,z1+(z0-z1)*t+o*.15)]; R[i]=np.c_[U*W*sl,np.full(nu,s*1.03),0*U]
    hold=np.zeros((nv,nu),bool); j=np.searchsorted(S,D)-1; ties=[0,nu-1]+([nu//2] if W>2.2 else []); 
    for q in ties: hold[0,q]=hold[j,q]=True
    I=np.arange(nu*nv).reshape(nv,nu); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); g=rng.normal(0,.6,2); V=Fg.drape(G.reshape(-1,3),Q,Air(),hold.reshape(-1),rest=R.reshape(-1,3),steps=300,iters=14,dt=.008,damp=.972,self=0.,bend=.05,floor=-50.,grav=(g[0],-9.8,g[1])).reshape(nv,nu,3)
    V=thin(V,m.near); n=V.shape; c=np.ones(n)*np.asarray(tint)*(1+.10*np.sin(V[...,:1]*2.1+3)*np.sin(V[...,2:]*1.7)); q=rng.uniform(0,6.28,6); st=np.clip(np.sin(V[...,:1]*3.1+q[0])*np.sin(V[...,2:]*4.3+q[1])+.5*np.sin(V[...,:1]*7.7+q[2]+V[...,2:]*5),0,1.5) if worn else 0; c=c*(1-.20*st*np.array([.7,1.,1.3]) if worn else 1)
    if stripe is not None:      # narrow woven stripes along the warp: (colour, distance, width in metres). Far off they only tone the cloth
        q_=np.asarray(stripe[0])/np.asarray(tint); f_=stripe[2]/stripe[1]
        if not m.near: c=c*(1-f_+f_*q_)
        else:
            if m.cine: V,c=(np.stack([CubicSpline(np.linspace(0,1,A.shape[1]),B_,axis=1)(np.linspace(0,1,A.shape[1]*2-1)) for B_ in (CubicSpline(np.linspace(0,1,A.shape[0]),A,axis=0)(np.linspace(0,1,A.shape[0]*2-1)),)])[0] for A in(V,np.broadcast_to(c,V.shape)))
            u0=np.linspace(0,W,V.shape[1]); a_=np.arange(stripe[1]*.4,W-stripe[2],stripe[1]); a_=a_+rng.normal(0,.003,len(a_)); b_=a_+stripe[2]*rng.uniform(.85,1.15,len(a_)); e_=.0008; E_=np.r_[a_-e_,a_+e_,b_-e_,b_+e_]; u_=np.r_[u0[np.min(abs(u0[:,None]-E_[None]),1)>.006],E_]; u_=np.unique(np.r_[0,u_[(u_>.004)&(u_<W-.004)],W]); i_=np.clip(np.searchsorted(u0,u_)-1,0,len(u0)-2); t_=((u_-u0[i_])/(u0[i_+1]-u0[i_]))[None,:,None]; lerp=lambda A: A[:,i_]*(1-t_)+A[:,i_+1]*t_; V,c=lerp(V),lerp(np.broadcast_to(c,V.shape)); k_=((u_[:,None]>a_)&(u_[:,None]<b_)).any(1)[None,:,None]; c=np.where(k_,c*q_*rng.uniform(.9,1.1),c); n=V.shape
    if worn: e=np.linspace(0,1,n[0])[:,None,None]; c=c*(1-.22*np.clip((e-.72)/.28,0,1))      # grey from the street along the free edge
    m.grid(CL,V,tint=c,flip=True)
    if worn and m.near:
        for E in(V[-1],V[:,0],V[:,-1]): m.tube('rope',E,.011,4,tint=(.95,.84,.66))      # the hem with its cord
        j_=min(len(V)-1,max(1,int(round((n[0]-1)*D/(D+flap))))); 
        for i_ in np.linspace(0,n[1]-1,max(4,int(W/.42))).astype(int): p_=V[j_,i_]; a_=np.linspace(0,2*np.pi,7); m.tube('rope',np.c_[p_[0]+.022*np.sin(a_),p_[1]+.022*np.cos(a_),np.full(7,p_[2]+.012)],.005,3,tint=(.6,.5,.38)); m.tube('rope',[p_,p_+[.01,.05,.02],p_+[0,.03,-.03]],.006,3)
        for _ in range(3): i_=rng.integers(1,n[0]-3); k_=rng.integers(1,n[1]-5); g_=V[i_:i_+rng.integers(2,4)+1,k_:k_+rng.integers(2,5)+1]; m.grid(CL,g_+[0,.007,.004],tint=np.asarray(tint)*rng.uniform(.62,1.12)*np.array([1,rng.uniform(.9,1),rng.uniform(.75,1)]),flip=True)
    return [V[0,0],V[0,-1]]
def bolts(m,x0,x1,y,z,rng):
    x=x0; 
    while x<x1-.12:
        c=[MADDER,WOAD,*WOOL,LINEN[0],(.20,.26,.17)][rng.integers(7)]; r=rng.uniform(.065,.095); l=rng.uniform(.62,.85)
        with m.push(T(x+r,y+r,z-l/2),RY(rng.normal(0,.05))): a=np.linspace(0,2*pi*2.5,40 if m.near else 7); q=r*(1-a/(2*pi*2.5)*.55); G=np.array([np.c_[q*np.sin(a),q*np.cos(a),np.full(len(a),zz)] for zz in(0,l)]); m.grid(CL,G,tint=np.array(c)*rng.uniform(.8,1.1),flip=True); m.lathe(CL,[(0,0),(r*.9,0)],10,tint=np.array(c)*.8)
        x+=2*r+.008
def pots(m,x0,x1,z0,z1,y,rng):
    for i in range(16 if m.near else 4):
        r=rng.uniform(.06,.14); x=rng.uniform(x0+r,x1-r); z=rng.uniform(z0+r,z1-r); h=r*rng.uniform(1.1,2.4); c=[(1.1,.85,.7),(1.0,.7,.52),(1.5,1.35,1.05),(.55,.62,.35)][rng.integers(4)]
        with m.push(T(x,y,z)): m.lathe('terracotta',[(0,0),(r*.55,0),(r*.98,h*.42),(r*.86,h*.72),(r*.52,h*.86),(r*.62,h),(r*.54,h*.99),(r*.44,h*.86),(0,h*.7)],14 if m.near else 6,tint=np.array(c)*rng.uniform(.8,1.15))
        if rng.random()<.5: a=np.linspace(0,pi,7); b=rng.uniform(0,6.28); m.tube('terracotta',[(x+np.cos(b)*(r*.62+np.sin(t)*r*.5),y+h*(.45+.42*(1-np.cos(t))/2),z+np.sin(b)*(r*.62+np.sin(t)*r*.5)) for t in a],r*.10,5,tint=c)
def stall(v,big=False):
    def f(m):
        rng=R_(1000+v+20*big); W=(3.6 if big else 2.6)*rng.uniform(.92,1.08); hb=2.75+rng.uniform(-.12,.12); hf=2.12+rng.uniform(-.08,.08); k=(v+3*big)%7; P=[]
        for x in(-W/2,W/2): pole(m,[(x+rng.normal(0,.05),-.02,-.92),(x+rng.normal(0,.04),hb+rng.uniform(.03,.15),-.90)],.042,.02,v+int(x>0)); pole(m,[(x+rng.normal(0,.05),-.02,1.0),(x+rng.normal(0,.04),hf+rng.uniform(.03,.15),1.02)],.038,.02,v+5+int(x>0))
        tint=(1.0,.96,.88); top=awning(m,-W/2-.12,W/2+.12,1.12,hf,-1.0,hb,rng,tint,flap=rng.uniform(.18,.5))
        for z,h in((-.90,hb-.02),(1.02,hf-.02)): m.tube(GR,[(-W/2-.15,h,z),(0,h-.03,z),(W/2+.15,h+rng.normal(0,.02),z)],.026,5 if m.near else 3)
        y=.80
        for i in range(4): z=-.30+i*.30; board(m,GR,(-W/2+.05+rng.normal(0,.04),y,z),(W/2-.05+rng.normal(0,.04),y+rng.normal(0,.008),z),.285,.035,rng,tint=(1.1,.96,.78))
        for x in(-W/2+.35,W/2-.35): [m.tube(GR,[(x+s*.02,y-.02,.15+s*.1),(x,0,.15+s*.48)],.032,5) for s in(-1,1)]; m.tube(GR,[(x,.4,-.1),(x,.4,.4)],.022,4)
        y+=.02; xs=np.arange(-W/2+.32,W/2-.2,.46); veg=['cabbage','onion','garlic','lemon','bean','nut']
        if k==0:
            for i,x in enumerate(xs):
                for z in(-.12,.38): w=veg[(i*2+(z>0)+v)%6]; h=basket(m,x+rng.normal(0,.02),y,z,.20,.15,rng); fill(m,x,h,z,.175,rng,w)
            [leafy(m,x,y+.05,.72,.16,rng) for x in xs[::1]]
        elif k==1:
            for x in xs: basket(m,x,y,.35,.21,.10,rng); fill(m,x,y+.10,.35,.20,rng,'bread')
            [lump(m,PL,(x+rng.normal(0,.03),y+.055,-.15+rng.normal(0,.03)),.135,rng,np.array((.9,.54,.27))*rng.uniform(.75,1.15),(1.1,.45,1),.06) for x in np.arange(-W/2+.2,W/2-.1,.27)]
        elif k==2: bolts(m,-W/2+.1,W/2-.1,y,.25,rng); bolts(m,-W/2+.3,W/2-.5,y+.16,.22,rng)
        elif k==3: pots(m,-W/2+.1,W/2-.1,-.35,.75,y,rng); pots(m,-W/2-.2,W/2+.2,1.15,1.75,0,rng)
        elif k==4:      # cheese and eggs
            for x in np.arange(-W/2+.2,W/2-.6,.25): 
                for j in range(rng.integers(1,4)): 
                    with m.push(T(x+rng.normal(0,.015),y+.085*j,-.05+rng.normal(0,.02))): r=rng.uniform(.095,.12); m.lathe(PL,[(0,0),(r*.9,.0),(r,.02),(r,.06),(r*.92,.082),(0,.084)],16 if m.near else 7,tint=np.array((1.25,1.02,.62))*rng.uniform(.8,1.12))
            for x in(W/2-.4,W/2-.85): h=basket(m,x,y,.42,.19,.14,rng); fill(m,x,h,.42,.165,rng,'egg')
            [lump(m,PL,(x,y+.05,.45),.055,rng,(1.2,1.0,.65),(1.7,.9,.9),.05) for x in np.arange(-W/2+.2,W/2-1.2,.13)]
        elif k==5:      # salted fish and dried figs
            for i in range(46 if m.near else 8): x=rng.uniform(-W/2+.2,W/2-.7); z=rng.uniform(-.25,.7); a=rng.normal(0,.35); l=rng.uniform(.10,.17); d=np.array([np.sin(a),0,np.cos(a)]); p=np.array([x,y+.02+rng.uniform(0,.05),z]); m.tube(PL,[p-d*l,p-d*l*.4,p+d*l*.3,p+d*l*.75,p+d*l],[.010,.028,.026,.008,.024],6 if m.near else 3,tint=np.array((.72,.74,.72))*rng.uniform(.6,1.15))
            h=basket(m,W/2-.4,y,.35,.2,.16,rng); fill(m,W/2-.4,h,.35,.175,rng,'fig')
        else:           # greens and herbs in heaps, hanging garlic
            for x in xs: [leafy(m,x+rng.normal(0,.05),y,z,.19,rng,[(.34,.55,.20),(.26,.45,.20),(.46,.60,.22)][rng.integers(3)]) for z in(-.1,.35,.65)]
        if k in(0,4,6): # strings of garlic or onions under the front rail
            for x in np.linspace(-W/2+.4,W/2-.4,4): m.tube('rope',[(x,hf-.03,1.0),(x,hf-.55,1.0)],.008,3); [lump(m,PL,(x+rng.normal(0,.03),hf-.12-.035*i,1.0+rng.normal(0,.03)),.034,rng,(1.3,1.22,1.08) if k!=6 else (.95,.55,.32),(1,.9,1),.08,6) for i in range(12)] if m.near else None
        for x in(-W/2-.42,W/2+.42)[: 1+rng.integers(2)]:
            if rng.random()<.5: h=basket(m,x,0,.45,.27,.40,rng); fill(m,x,h,.45,.24,rng,veg[rng.integers(6)])
            else: sack(m,x,0,.4,rng,.6)
        if rng.random()<.6: board(m,GR,(-.45,.42,-.72),(.45,.42,-.70),.26,.04,rng); [m.tube(GR,[(x,.41,-.71),(x*1.1,0,-.71+s*.12)],.022,4) for x in(-.35,.35) for s in(-1,1)]
    return f
VERS=dict(boat=(boat,5),boat_sand=(lambda v: boat(v,True),3),boat_up=(boat_up,5),barrels=(barrels,5),wood=(wood,5),cart=(cart,5),mule=(mule,4),stall=(stall,7),stall_big=(lambda v: stall(v,True),5))
KIT={f'{k}{i or ""}':(f(i),0) for k,(f,n) in VERS.items() for i in range(n)}
