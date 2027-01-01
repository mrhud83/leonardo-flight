"""The marble yard of the cathedral works: rough blocks from Carrara on rollers and sleepers, and the ox sledge that brings them (docs/FLORENCE.md, "Cathedral square").
Blocks lie along x. The sledge points along +z like the carts: yoke over z=3.60, the pair stands at x=+-.49, z=2.80. Parts are registered with wares.py"""
import goods,wares,yard,trades
from trades import *
from lib import vnoise
WM='marble_white'
def block(m,c,size,rng,mark=0):
    """quarried by wedges and trued with the point: faces bulge and break off, corners are knocked, half wedge holes along an upper edge, furrows of the point on one long side. c: middle of the underside"""
    L,H,D=size; nx=(64 if m.lod<0 else 40) if m.near else 7; k=9 if m.near else 2; sd=int(rng.integers(1,900)); r=.035
    side=lambda a,b,n: [(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t) for t in np.linspace(0,1,n,endpoint=False)]; y0,y1,z0,z1=0,H,-D/2,D/2
    C=[(y0+r,z1),(y1-r,z1),(y1,z1-r),(y1,z0+r),(y1-r,z0),(y0+r,z0),(y0,z0+r),(y0,z1-r)]; S=[]
    for i in range(8): S+=side(C[i],C[(i+1)%8],k if i%2==0 else 1)
    S=np.array(S+[S[0]]); X=np.linspace(-L/2,L/2,nx); G=np.zeros((nx,len(S),3)); G[...,0]=X[:,None]; G[...,1]=S[None,:,0]; G[...,2]=S[None,:,1]; taper=1+rng.uniform(-.05,.05)*X/L; G[...,2]*=taper[:,None]; G[...,1]=np.where(G[...,1]>H*.3,G[...,1]*(1+rng.uniform(-.06,.04)*X/L)[:,None],G[...,1])
    def rough(P):
        q=P.reshape(-1,3); cn=np.array([0,H/2,0]); o=(q-cn)/np.array([L/2,H/2,D/2]); e=np.sort(np.abs(o),axis=1)[:,1]; n=o*(np.abs(o)>.93); n/=np.maximum(np.linalg.norm(n,axis=1),1e-6)[:,None]
        a=(vnoise(q,1.7,sd)-.5)*.085+(vnoise(q,4.6,sd+1)-.5)*.045+(vnoise(q,13.,sd+2)-.5)*.016; f=np.abs(((q[:,0]*.8+q[:,1]*.9+.05*vnoise(q,3.,sd+5))*15)%1-.5)*.010*(o[:,2]>.9); chip=np.clip(vnoise(q,3.1,sd+3)-.60,0,1)*.55*np.clip((e-.80)*5,0,1)
        a=a-f-chip; a=np.where(q[:,1]<.03,np.minimum(a,.0),a); return (q+n*a[:,None]).reshape(P.shape)
    G=rough(G); 
    for j in range(4,nx-3,5) if m.near and nx<50 else range(6,nx-4,7): 
        if m.near and rng.random()<.8: G[j,k:k+2,2]-=.035; G[j,k-1:k+1,1]-=.02      # halves of the wedge holes
    def tone_(P):
        q=P.reshape(-1,3); w=vnoise(q,1.1,sd+7); g=vnoise(q*[.5,2.2,2.2]+vnoise(q,2.,sd)[:,None]*.5,2.0,sd+8); v=np.clip((.06-np.abs(g-.5))*12,0,1); h=np.clip(1-q[:,1]/.30,0,1)*(.45+.55*vnoise(q,4,sd+9)); t=(np.array([1.02,1.0,.95])*(.84+.22*w)[:,None]); t=t*(1-.22*v[:,None]*np.array([1,.93,.82])); rust=np.clip(vnoise(q*[1,.45,1],2.3,sd+11)-.66,0,1)*2.2; t=t*(1-rust[:,None]*np.array([.12,.34,.62])); return (t*(1-h[:,None]*np.array([.38,.44,.54]))).reshape(P.shape)
    c=np.asarray(c,float); raw=getattr(m,'raw',None); m.raw=True; vol=1; m.grid(WM,G[:,::-1]+c,tint=tone_(G)[:,::-1],smooth=True)
    for s in(0,-1):      # the ends: rings shrinking to the middle
        E0=G[s]; M0=E0[:-1].mean(0); R=np.array([M0+(E0-M0)*q for q in np.linspace(.02,1,9 if m.near else 3)]); q=R.reshape(-1,3); w=np.clip(1-np.abs(np.linspace(.02,1,len(R))-.0),0,1)[:,None]; R[...,0]+=((vnoise(q,3.4,sd+4)-.5)*.09+(vnoise(q,11,sd+6)-.5)*.02).reshape(R.shape[:2])*np.minimum(1,w*3); m.grid(WM,R,tint=tone_(R),flip=s==0)
    if raw is None: del m.raw
    if mark and m.near:      # the quarry's or owner's mark in red earth on the end, a few strokes
        x=L/2+.03; [m.box('wall_plaster_rose',c[0]+x-.045,c[1]+H*.5+a,c[2]+b,c[0]+x+.012,c[1]+H*.5+a+h_,c[2]+b+w_,tint=(.62,.33,.24)) for a,b,h_,w_ in((-.12,-.13,.24,.022),(-.12,.11,.24,.022),(-.012,-.13,.022,.26))]
def flecks(m,x,z,sx,sz,n,rng,big=.05):
    """chips, splinters and dust: most of it fine and close to the stone, lying flat; only the larger pieces stand up"""
    n=n if m.near else n//14; A=rng.normal(0,1,(n,2))*[sx,sz]+[x,z]; r=big*np.minimum(1,rng.pareto(2.1,n)*.30+.10)*(1 if m.near else 2.5)
    for (a,b),q in zip(A,r):
        k=int(rng.integers(4,7)); w=np.sort(rng.uniform(0,2*pi,k)); e=rng.uniform(.55,1.1,k)*q; h=q*rng.uniform(.15,.55) if q>.016 else .003; P=np.c_[a+e*np.sin(w),np.full(k,.002),b+e*np.cos(w)]; c=np.array((1.0,.98,.93))*rng.uniform(.72,1.05); t=np.r_[[(a+rng.normal(0,q*.2),h,b+rng.normal(0,q*.2))],P]; m.add(WM,t,[[0,i+1,(i+1)%k+1] for i in range(k)],tint=c)
def lumps(m,x,z,sx,sz,n,rng): [lump(m,WM,(x+rng.normal(0,sx),.03,z+rng.normal(0,sz)),rng.uniform(.04,.12),rng,np.array((1.,.98,.93))*rng.uniform(.75,1.05),(1.3,.65,1),.32,8,2.5) for _ in range(n if m.near else n//4)]
SZ=((2.8,.92,1.02),(2.55,1.08,.96),(3.0,.84,1.12))
def marble(v):
    """0: on rollers, being moved with crowbars; 1: on sleepers, one side begun with the point; 2: one end still on a prop, a broken piece beside it"""
    def f(m):
        rng=R_(8400+v*7); L,H,D=SZ[v]; y=.20 if v else .17; tw=rng.normal(0,.03)
        if v==0: [m.tube(GR,[(x,.082,-.82+rng.normal(0,.06)),(x+rng.normal(0,.05),.085,.84+rng.normal(0,.06))],.082,10 if m.near else 5,tint=np.array((1.1,.92,.70))*rng.uniform(.8,1.1),caps=True) for x in(-1.05,-.35,.40,1.10,1.75)]; [board(m,GR,(-1.9,.012,s*.42),(2.1,.012,s*.42),.24,.05,rng,tint=(.9,.76,.58)) for s in(-1,1)]; [m.tube(FE,[(-L/2-.9,.75+.1*s,s*.25),(-L/2-.05,.10,s*.22)],.017,6) for s in(-1,1)]
        else: [m.box(GR,x-.11,0,-.72+rng.normal(0,.05),x+.11,y,.74+rng.normal(0,.05),tint=np.array((1.05,.88,.68))*rng.uniform(.8,1.1)) for x in((-.95,.05,1.0) if v==1 else (-1.05,.95))]
        with m.push(T(0,y,0),RY(tw)): block(m,(0,0,0),(L,H,D),rng,v!=1)
        if v==1:      # mallet and points left on the stone, a strap of rope
            m.tube(GR,[(.5,y+H+.10,.05),(.74,y+H+.05,.16)],.014,6); lump(m,GR,(.48,y+H+.09,.04),.075,rng,(.95,.8,.6),(1,1.2,1),.05,8); [m.tube(FE,[(.1+.06*i,y+H+.045,.2),(.16+.05*i,y+H+.04,.42)],.009,5) for i in range(3)]
        if v==2: coil(m,-1.0,.0,1.0,.24,5,rng,.017); 
        if v!=1: lumps(m,rng.uniform(-.6,.6),D/2+.35,.5,.12,5,rng)
        flecks(m,.1,D/2+.30,.95,.34,[700,1900,900][v],rng,.06); flecks(m,0,-D/2-.2,.9,.24,420,rng,.045); lumps(m,.2,D/2+.35,.7,.14,[3,9,4][v],rng)
    return f
def sledge(v):
    """low ox sledge (lizza) for stone: two runners turned up in front, cross beams, a block roped down, pole and yoke for one pair"""
    def f(m):
        rng=R_(8450+v); n=13 if m.near else 5
        for s in(-1,1):
            z=np.linspace(-1.75,1.75,n); up=np.clip((z-1.05)/.7,0,1)**2*.36; P=np.array([np.c_[np.full(n,s*.52+a),b+up+(.0 if b else 0),z] for a,b in((-.085,.0),(-.085,.20),(.085,.20),(.085,.0),(-.085,.0))]); m.grid(GR,P[::-1],tint=np.array((1.0,.84,.63))*rng.uniform(.85,1.05),smooth=False); [m.add(GR,P[:4,j],[[0,1,2],[0,2,3]] if (j==0)==(k==0) else [[0,2,1],[0,3,2]],tint=(1.2,1.,.72)) for j in(0,-1) for k in(0,1)]
        for z in(-1.45,-.75,0,.70,1.25): h=np.clip((z-1.05)/.7,0,1)**2*.36; m.box(GR,-.72,.20+h,z-.08,.72,.34+h,z+.08,tint=np.array((1.1,.92,.70))*rng.uniform(.82,1.1))
        with m.push(T(0,.34,-.25),RY(pi/2)): block(m,(0,0,0),(2.35,.78,.94),rng,1)
        for z in(-.95,.35):
            q=[(-.66,.27),(-.54,.55),(-.50,1.13),(-.2,1.185),(.2,1.185),(.50,1.13),(.54,.55),(.66,.27)]; [m.tube(RO,[(x,y,z+o+.02*np.sin(x*5)) for x,y in q],.016,6) for o in(0,.05)]
        m.tube(GR,[(0,.62,1.25),(0,.95,2.2),(0,1.30,3.70)],[.062,.058,.045],8,tint=(1.1,.92,.7),caps=True); [m.tube(RO,[(s*.05,.60,1.28),(-s*.05,.70,1.36)],.014,5) for s in(-1,1)]
        X=np.linspace(-1.02,1.02,15 if m.near else 7); Y=1.52-.055*np.cos((np.abs(X)-.5)/.5*pi); m.tube(GR,np.c_[X,Y,np.full(len(X),3.60)],.055,8 if m.near else 4,tint=(1.1,.95,.75))
        for s in(-1,1): b=np.linspace(0,pi,9); m.tube(BR,np.c_[s*.49+.20*np.cos(b),1.50-.62*np.sin(b)**.7,np.full(9,3.60)],.018,5,tint=(1.3,1.05,.7))      # bows, the same as on the wool carts
        m.tube(RO,[(0,1.50,3.60),(.03,1.36,3.54),(0,1.24,3.58),(-.03,1.38,3.66),(0,1.50,3.60)],.018,5)
        flecks(m,0,-1.9,.5,.4,60,rng,.03)
    return f
MORE=dict(marble=(marble,3),sledge=(sledge,1))
wares.V.update(MORE); wares.PARTS.update({(f'{k}.{i}'):f(i) for k,(f,n) in MORE.items() for i in range(n)})
