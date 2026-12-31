"""Cloth and hides on lines, poles and frames, hung by the small cloth solver (cloth.c): every fold falls by weight. Several versions of each, used by kit.py.
Washing was thrown over the line, not pegged. Colours: bleached and raw linen, undyed wool, worn madder, faded woad."""
from lib import *
import figlib as Fg
CL='cloth_awning'
LINEN=[(1.16,1.11,.99),(1.05,.98,.83),(.96,.87,.70)]; WOOL=[(.78,.69,.55),(.62,.52,.40),(.50,.44,.37)]; MADDER=(.52,.24,.17); WOAD=(.30,.37,.45)
def tone(rng,dye=.16): 
    r=rng.random(); c=MADDER if r<dye*.55 else WOAD if r<dye else WOOL[rng.integers(3)] if r<.42 else LINEN[rng.integers(3)]; return np.array(c)*rng.uniform(.86,1.08)
class Air:      # nothing to bump into
    def __init__(s): s.d=Fg.f32(np.full(8,.1)); s.dim=Fg.i32([2,2,2]); s.org=Fg.f32([-50,-50,-50]); s.h=100.
    def args(s): return Fg.fp(s.d),Fg.ip(s.dim),Fg.fp(s.org),Fg.cf(s.h)
def over(line,x0,w,front,back,rng,d=.07,gather=.88,ragged=.02,steps=260,round_=.012,wind=.35):
    """a length thrown over line(x)->(y,z); front, back: how far each side hangs. returns grid of points (rows, columns)"""
    nu=max(5,int(w/d)+1); nf=max(3,int(front/d)); nb=max(1,int(back/d)) if back>0 else 0; U=np.linspace(0,1,nu); S=np.r_[-np.arange(nb,0,-1)*(back/max(nb,1)),0,np.arange(1,nf+1)*(front/nf)]; ph=rng.uniform(0,6.28,4); sk=rng.uniform(-.05,.05); G=[];R=[]
    for s in S:
        x=x0+w*gather*(U+.05*np.sin(U*7+ph[0])*U*(1-U)*2); ly,lz=line(x); a=abs(s); pl=min(1,a*3)*.05*np.sin(U*w*rng.uniform(5.5,6.5)*1.3+ph[1]+(0 if s>0 else 1.5)); z=lz+np.sign(s)*(round_+.02*min(1,a*5))+pl; e=ragged*np.sin(U*9+ph[2])*(abs(s)/max(front,back)); G.append(np.c_[x+sk*a,ly-a*.985+e,z]); R.append(np.c_[U*w,np.full(nu,s),np.zeros(nu)])
    G=np.array(G);R=np.array(R); n=len(S); I=np.arange(n*nu).reshape(n,nu); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); hold=np.zeros((n,nu),bool); hold[nb]=True
    g=rng.normal(0,wind); V=Fg.drape(G.reshape(-1,3),Q,Air(),hold.reshape(-1),rest=R.reshape(-1,3),steps=steps,iters=12,dt=.008,damp=.97,self=.018 if back>0 else 0.,bend=.05,floor=-50.,grav=(g*.35,-9.8,g)); return V.reshape(n,nu,3)
def put(m,G,c,mat=CL):
    q=(G[1:-1:max(1,len(G)//5)]); th=np.clip((G[...,2]-G[...,2].mean(1,keepdims=True))*2.2,-.16,.16)[...,None]; m.grid(mat,G,tint=np.ones(G.shape)*np.asarray(c)*(1+th))
def thin(G,near): return G if near else G[np.unique(np.r_[0,len(G)//2,len(G)-1])][:,np.unique(np.linspace(0,G.shape[1]-1,4).astype(int))]
def cat(pts,sag):
    """rope through the points (x,y,z), hanging between them"""
    P=np.array(pts,float)
    def f(x):
        x=np.asarray(x,float); i=np.clip(np.searchsorted(P[:,0],x)-1,0,len(P)-2); a,b=P[i],P[i+1]; t=(x-a[...,0])/(b[...,0]-a[...,0]); s=np.asarray(sag)[i]; return a[...,1]*(1-t)+b[...,1]*t-s*(np.cosh(0.9)-np.cosh(1.8*(t-.5)))/(np.cosh(.9)-1),a[...,2]*(1-t)+b[...,2]*t
    return f
def rope(m,f,a,b,r=.009,n=34): X=np.linspace(a,b,n if m.near else 7); y,z=f(X); m.tube('rope',np.c_[X,y,z],r,5 if m.near else 3)
def washline(v):
    def f(m):
        rng=np.random.default_rng(100+v); L=cat([(-3.1,rng.uniform(-.15,.1),0),(3.1,rng.uniform(-.1,.2),rng.uniform(-.2,.2))],[rng.uniform(.28,.55)]); rope(m,L,-3.1,3.1); x=-2.6+rng.uniform(0,.8)
        while x<2.2:
            w=min(rng.choice([.45,.7,1.1,1.6]),2.7-x)*rng.uniform(.9,1.1); fr=rng.uniform(.45,1.25); bk=fr*rng.uniform(.25,.9); put(m,thin(over(L,x,w,fr,bk,rng),m.near),tone(rng)); x+=w*.88+(rng.uniform(.03,.14) if rng.random()<.6 else rng.uniform(.5,1.3))
    return f
def pole(m,p,r=.045,bow=.05,seed=0): p=np.array(p,float); t=np.linspace(0,1,7 if m.near else 2); rg=np.random.default_rng(seed+99); d=rg.normal(0,1,3)*[1,.3,1]; m.tube('wood_dark',p[0]*(1-t)[:,None]+p[1]*t[:,None]+np.outer(np.sin(t*pi)*bow,d),np.interp(t,[0,1],[r*1.15,r*.75]),7 if m.near else 4)
def dryline(v):
    def f(m):
        rng=np.random.default_rng(200+v); X=[-5+rng.uniform(-.5,.5),rng.uniform(-1.2,1.2),5+rng.uniform(-.5,.5)] if v%3 else [-3.4,3.3]; P=[]
        for i,x in enumerate(X): h=rng.uniform(1.9,2.35); z=rng.uniform(-.25,.25); lx,lz=rng.normal(0,.10,2); pole(m,[(x-lx,-.35,z-lz),(x+lx*.3,h+.12,z+lz*.3)],.04,.06,i+v*7); P.append((x,h,z)); pole(m,[(x+rng.uniform(-.5,.5),-.1,z+rng.choice([-1,1])*.75),(x,h-.35,z)],.028,.03,i+90) if rng.random()<.6 else None
        L=cat(P,[rng.uniform(.18,.38) for _ in P]); rope(m,L,P[0][0],P[-1][0]); x=P[0][0]+rng.uniform(.3,1.2); 
        while x<P[-1][0]-.8:
            w=min(rng.choice([.5,.8,1.3,1.9,2.3]),P[-1][0]-.2-x); fr=rng.uniform(.6,1.55); bk=min(fr*rng.uniform(.3,1.0),1.5); put(m,thin(over(L,x,w,fr,bk,rng,d=.08),m.near),tone(rng,.10)); x+=w*.88+(rng.uniform(.03,.12) if rng.random()<.6 else rng.uniform(.6,1.8))
    return f
def hang(v):
    """a dyed length over a pole high at a workshop wall: dye comes from the instance"""
    def f(m):
        rng=np.random.default_rng(300+v); pole(m,[(0,.05,-.4),(0,rng.uniform(-.12,.05),2.9+rng.uniform(-.3,.4))],.05,.035,v)
        L=cat([(-.4,.05,0),(3.4,-.06,0)],[.03]); w=[1.5,2.0,1.1,1.75][v%4]; fr=[4.6,3.4,2.6,5.2][v%4]; G=over(L,.35,w,fr,fr*[.55,.9,.4,.75][v%4],rng,d=.095,gather=[.72,.84,.66,.78][v%4],round_=.055,ragged=.05,steps=340); G=np.stack([G[...,2],G[...,1],G[...,0]],-1)[:,::-1]; put(m,thin(G,m.near),np.ones(3)*rng.uniform(.85,1.05))
    return f
def rack(v):
    """tanners' and dyers' frame: hides (skin-shaped, stiff) or skeins and cloths over poles"""
    def f(m):
        rng=np.random.default_rng(400+v); X=[-2.6,rng.uniform(-.4,.4),2.6]; hs=[rng.uniform(1.85,2.2) for _ in X]
        for i,(x,h) in enumerate(zip(X,hs)): [pole(m,[(x+s*rng.uniform(.0,.12),-.4,s*rng.uniform(.65,.95)),(x-s*.04,h+.16,-s*.05)],.045,.03,i*3+s+v) for s in(-1,1)]
        L=cat([(x,h,0) for x,h in zip(X,hs)],[.02,.02]); pole(m,[(-2.95,hs[0],0),(.1,hs[1],0)],.045,.02,v+50); pole(m,[(-.1,hs[1]+.03,.05),(2.95,hs[2],.0)],.045,.02,v+51); x=-2.5+rng.uniform(0,.4)
        while x<2.0:
            w=rng.uniform(.75,1.25); fr=rng.uniform(.75,1.15); G=over(L,x,w,fr,fr*rng.uniform(.7,1.05),rng,d=.075,gather=.95,round_=.05,steps=150)
            if v%2==0:      # outline of a flayed skin: narrow neck, spread legs
                n,k,_=G.shape; t=np.linspace(-1,1,n); wd=.80+.20*np.cos(t*5.4)-.28*np.exp(-((np.abs(t)-1)/.12)**2)*(t<0); c=G.mean(1,keepdims=True); G=c+(G-c)*wd[:,None,None]
            put(m,thin(G,m.near),np.ones(3)*rng.uniform(.7,1.08)*[1,rng.uniform(.93,1.02),rng.uniform(.85,1.0)]); x+=w*.95+rng.uniform(.06,.5)
    return f
def tenter(v):
    """stretching frame for fulled cloth: posts out of plumb, two rails with hooks, one long length of wool pulled between them, its edges scalloped at the hooks"""
    def f(m):
        rng=np.random.default_rng(500+v); L=6-1.2*(v%2); X=np.linspace(-L,L,7 if v%2==0 else 6)+rng.normal(0,.12,7 if v%2==0 else 6); top=1.92+rng.normal(0,.05,len(X)); bot=.46+rng.normal(0,.035,len(X)); zz=rng.normal(0,.05,len(X))
        for i,x in enumerate(X): pole(m,[(x+rng.normal(0,.05),-.35,zz[i]-.05),(x,top[i]+rng.uniform(.06,.22),zz[i]-.05)],.05,.02,i+v*9); pole(m,[(x+rng.uniform(-.2,.2),-.1,-.95),(x,1.35,zz[i]-.06)],.032,.02,i+70) if m.near and rng.random()<.7 else None
        for Y in(top,bot): m.tube('wood_dark',np.c_[X,Y,zz],.036,6 if m.near else 4)
        a,b=-L+.15,L-.15-(rng.uniform(1.5,4) if v%3==2 else 0); nu=int((b-a)/.16) if m.near else 5; nv=10 if m.near else 2; U=np.linspace(a,b,nu); G=[]
        for t in np.linspace(0,1,nv): yt=np.interp(U,X,top)-.05; yb=np.interp(U,X,bot)+.05; sc=.022*np.abs(np.sin(U*pi/.32)); y=(yb+sc)*(1-t)+(yt-sc)*t; G.append(np.c_[U,y,np.interp(U,X,zz)+.05+.06*np.sin(pi*t)*np.sin(U*.8+v)+.012*np.sin(U*9+t*3)*(abs(t-.5)*2)**2-.05*np.sin(pi*t)])
        put(m,np.array(G),np.ones(3)*rng.uniform(.9,1.05))
    return f
VERS=dict(washline=(washline,5),dryline=(dryline,6),hang=(hang,4),rack=(rack,5),tenter=(tenter,3))
KIT={f'{k}{i or ""}':(f(i),0) for k,(f,n) in VERS.items() for i in range(n)}
