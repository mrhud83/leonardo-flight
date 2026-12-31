"""Birds seen from 5 to 30 m: swift, swallow, rock dove, kestrel, red kite, buzzard, jackdaw, black-headed gull, grey heron. Body, head, bill, eyes, a tail fan and wings of an arm
and a hand, every flight feather a blade of its own with shaft and webs. The page bends them: joints, spread and tip bend are in the vertex data (src/world/florence/birds.js).
Wing span and length are those handbooks give for adult birds (written from memory); colours by eye, no picture copied. Three weights: full, light, dot.
python3 birds.py  ->  /home/user/data/florence/birds.bin   (gzip: u32 header length, json, arrays)      z = forward, y = up, metres
DRAFT handed to the bird artist: runs, sizes checked, never looked at in a picture. Rules of flight worked out for it:
- step every bird near the machine at a fixed 1/120 s on a grid of the passed time and draw between the last two steps, so any frame rate gives one path; a jump in time starts it afresh from a seed.
- a meeting is a path round the machine (right, up, ahead; closest at t=0) laid on its slowly smoothed place and heading (about 1.5 s); the bird pulls to that path with a = 9*(goal-place)+6*(goal speed-speed),
  held under 25 m/s2 for a swift, 15 for a dove, 6 for a buzzard: so it does not copy the shaking of the machine. Never nearer than 3.5 m: push it off along the line between them.
- slots of 30 s, one meeting each at slot*30 + 2 + 16*hash; kind drawn by place: swift and buzzard over 100 m above the roofs, jackdaw within 150 m of a tower, swallow and dove low, gull and heron over the river.
- nose along the speed through the AIR (ground speed minus wind), so they crab; bank = atan(sideways acceleration / 9.81), smoothed.
- doves on roofs: cells of 45 m, a third of them taken, seat height from surfaceAt; burst when the machine is nearer than 30 m and less than 25 m above: out, one or two rounds of radius 18 to 38 m, back to the same seat, so nothing pops.
- kestrel in the wind: hold the HEAD still and turn the body round it. Buzzards: windField.core(thermal, y), radius 22 to 28 m, 9 m/s, bank about 19 degrees; with the machine in the same thermal: other side of the circle, 5 m higher.
- joints in the vertex data: K = part/8 (0 body 1 arm 2 hand 3 tail 4 head), side, place in the fan, distance along the feather; V = foot of the feather. Hand turns first about wrist, then arm about shoulder."""
import numpy as np, json, gzip, struct, os
pi=np.pi; OUT='/home/user/data/florence/birds.bin'
BODY,ARM,HAND,TAIL,HEAD=range(5); LV=0
def lv(*a): return a[LV]
class G:
    def __init__(s): s.p=[];s.n=0;s.part=BODY;s.side=0
    def grid(s,P,C,U,flip=False,f=0.,t=0.,piv=(0,0)):
        a,b=P.shape[:2]; i=np.arange(a*b).reshape(a,b); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); F=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); F=F[:,::-1] if flip else F; m=a*b
        P=P.reshape(-1,3); n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); N=np.zeros_like(P); [np.add.at(N,F[:,k],n) for k in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1),1e-14)[:,None]
        s.p.append(dict(P=P,N=N,C=np.broadcast_to(C,(a,b,4)).reshape(-1,4),U=np.broadcast_to(U,(a,b,2)).reshape(-1,2),K=np.c_[np.full(m,s.part/8.),np.full(m,float(s.side)),np.full(m,f),np.broadcast_to(t,(a,b)).reshape(-1)],V=np.tile(np.array(piv,float),(m,1)),F=F+s.n)); s.n+=m
    def mirror(s,o):
        """the other wing"""
        for e in o.p: e={k:v.copy() for k,v in e.items()}; e['F']=e['F']-e['F'].min()+s.n; e['F']=e['F'][:,::-1]; e['P'][:,0]*=-1; e['N'][:,0]*=-1; e['V'][:,0]*=-1; e['K'][:,1]=-1; s.n+=len(e['P']); s.p.append(e)
    def take(s,o):
        for e in o.p: e=dict(e); e['F']=e['F']-e['F'].min()+s.n; s.n+=len(e['P']); s.p.append(e)
    def all(s): return {k:np.vstack([e[k] for e in s.p]) for k in s.p[0]}
def smooth(xs,n):
    xs=np.asarray(xs,float); o=[]
    for u in np.linspace(0,len(xs)-1,n):
        i=min(int(u),len(xs)-2); f=u-i; a,b,c,d=xs[max(i-1,0)],xs[i],xs[i+1],xs[min(i+2,len(xs)-1)]; o.append(.5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3))
    return np.array(o)
def body(g,rows,col,neck,part=BODY):
    """rows from the bill back: z, y, half width, half height above, half height below. neck: z where the head begins to turn on its own"""
    n,seg=lv(34,10,6),lv(24,8,5); R=smooth(rows,n); R[:,2:]=np.maximum(R[:,2:],.0004); a=np.linspace(0,2*pi,seg+1); s,c=np.sin(a),np.cos(a); P=np.stack([R[:,2:3]*s,R[:,1:2]+np.where(c>0,R[:,3:4],R[:,4:5])*c,np.repeat(R[:,:1],seg+1,1)],-1)
    C=np.array([[np.r_[col(z,c[j],abs(s[j])),0][:4] for j in range(seg+1)] for z in R[:,0]]); C[:,-1]=C[:,0]; U=np.stack(np.broadcast_arrays(R[:,:1],a[None]*np.maximum(R[:,2:3],1e-3).max()),-1); top=R[0,0]; w=np.clip((R[:,0]-neck[0])/(neck[1]-neck[0]),0,1); g.part=BODY; g.grid(P,C,U,flip=True,t=np.repeat((w*w*(3-2*w))[:,None],seg+1,1))
def feather(g,base,dirx,L,w,top,under,f=0,lift=0,curve=.02,notch=0,asym=.36,bars=None,tr=.5):
    """a blade: shaft from base along dirx (unit, in the wing plane), narrow front web, broad back web; two faces. f = its place in the fan (-1..1), for spreading"""
    n=lv(11,3,2); d=np.array([dirx[0],0,dirx[1]]); side=np.array([-d[2],0,d[0]]); side=side if side[2]>0 or (abs(side[2])<1e-6 and side[0]>0) else -side; t=np.linspace(0,1,n); wd=w*np.sin(pi*np.clip(t*.80+.14,0,1))**.45*np.where(t>.97,lv(.45,.6,.7),1)*(1-notch/(1+np.exp(-(t-.52)*26)))
    e=.0003+.0015*w; prof=lv(((asym,-.10),(asym*.5,.0),(0,.05),(-(1-asym)*.5,.02),(-(1-asym),-.12)),((asym,0),(0,.03),(asym-1,0)),((asym,0),(asym-1,0))); m=len(prof); q=np.array([p[0] for p in prof])
    P=np.stack([np.asarray(base,float)+np.outer(t*L,d)+np.outer(wd*a,side)+np.outer(lift+y*wd-curve*L*t**2,[0,1,0]) for a,y in prof],1); u=np.stack(np.broadcast_arrays(t[:,None]*L,q[None]*w),-1); up=np.cross(P[-1,0]-P[0,0],P[0,-1]-P[0,0])[1]>0
    for s,cc in((1,top),(-1,under)):
        c=np.zeros((n,m,4)); c[...,:3]=np.asarray(cc,float); c[...,3]=tr
        if m==5: c[:,2,:3]*=.75
        if bars is not None: c[...,:3]*=np.asarray(bars(t),float)[:,None,None]
        g.grid(P+np.array([0,s*e,0]),c,u,flip=(s>0)!=up,f=f,t=np.repeat(t[:,None],m,1),piv=(base[0],base[2]))
def sheet(g,xs,lead,back,th,top,under,camber=.0):
    """the feathered fore part of the wing: round nose, thin rear edge. lead, back: z at each x"""
    n=lv(12,4,2); a=np.linspace(0,1,n)**1.4; P=[];Q=[]
    for x,l,b,h in zip(xs,lead,back,th):
        z=l+(b-l)*a; f=2.6*np.sqrt(a)*(1-a)**1.2; P.append(np.c_[np.full(n,x),h*f+camber*(1-(2*a-1)**2)+.0004,z]); Q.append(np.c_[np.full(n,x),-h*.45*f+camber*(1-(2*a-1)**2)-.0004,z])
    m=len(xs); fill=lambda fn:np.array([[np.r_[np.asarray(fn(x,q),float),0] for q in a] for x in np.linspace(0,1,m)]); U=np.stack([np.repeat(np.array(xs)[:,None],n,1),(np.array(back)-np.array(lead))[:,None]*a[None]],-1); g.grid(np.array(P),fill(top),U,flip=True); g.grid(np.array(Q),fill(under),U)
def wing(sp):
    g=G(); g.side=1; A,H,c,Ls,Lp=sp['arm'],sp['hand'],sp['chord'],sp['sec'],sp['prim']; rng=np.random.default_rng(sp['seed']); T,B=sp['top'],sp['under']; sw=sp.get('fore',.18)*A; W=c*.42+sw; at=lambda q,f: q(f) if callable(q) else q
    g.part=ARM; le=lambda f: c*.42+sw*np.sin(np.clip(f,0,1)*pi*.5); x=np.linspace(-.12*A,A*1.02,lv(12,4,2)); sheet(g,x,le(x/A),le(x/A)-c*np.linspace(1.05,.86,len(x)),np.full(len(x),c*.10),T['cov'],B['cov'],camber=c*.05); ns=lv(sp['ns'],max(5,sp['ns']//2),2)
    for k in range(ns):
        f=(k+.4)/ns; an=np.radians(sp.get('sa',84)-4*f+rng.normal(0,.8)); feather(g,(A*(f*1.02-.06),0,le(f)-c*.55),(np.cos(an),-np.sin(an)),Ls*(1-.06*f)*rng.uniform(.985,1.015),A/ns*2.1,at(T['sec'],f),at(B['sec'],f),lift=.0005*(k%2),bars=sp.get('sbars'))
    g.part=HAND; tb=np.tan(np.radians(sp['sweep'])); x=np.linspace(-.02*A,H,lv(10,4,2)); ch=lambda f: c*.86*np.clip(1-f*.80,.12,1); lz=-tb*np.clip(x,0,9); sheet(g,x,lz,lz-ch(x/H),np.linspace(c*.10,c*.03,len(x)),T.get('covh',T['cov']),B['cov'],camber=c*.03); n=lv(10,7,3)
    for j in range(n):
        f=(j+.5)/n if LV<2 else (j+.35)/2.4; px=H*f*.98; an=np.radians(np.interp(f,[0,.35,.7,1],sp['pa'])); L=Lp*np.interp(f,[0,.25,.5,.75,.9,1],sp['pl']); feather(g,(px,0,-tb*px-ch(f)*.55),(np.cos(an),-np.sin(an)),L*rng.uniform(.99,1.01),sp['pw']*Lp*lv(1,1.35,2.6),at(T['prim'],f),at(B['prim'],f),f=f,lift=.0006*(j%2)+.0003*j,curve=sp.get('pcurve',.03),notch=sp.get('notch',0)*(f>.42),asym=np.interp(f,[0,1],[.42,.22]),bars=sp.get('pbars'))
    return g,[A,0,W]
def tail(g,z,y,n,L,w,spread,shape,top,under,bars=None):
    """shape(|f|) = length of the feather at |f| from the middle"""
    g.part=TAIL; n=lv(n,6,2)
    for k in range(n):
        f=2*k/(n-1)-1; an=np.radians(90-spread*f); feather(g,(f*w*.6,y+.0006*(n-abs(2*k-n)),z),(np.cos(an),-np.sin(an)),L*shape(abs(f)),w*lv(1,1.5,2.6),top(abs(f)) if callable(top) else top,under(abs(f)) if callable(under) else under,f=f,bars=bars,asym=.5-.25*f)
def head(g,z,y,r,beak,hook,cb,ce,thick=.30):
    g.part=HEAD; n=lv(9,3,2); t=np.linspace(0,1,n); m=lv(9,4,3)
    for s in(1,-1):
        a=np.linspace(-pi/2,pi/2,m) if s>0 else np.linspace(pi/2,1.5*pi,m); h=beak*thick*(1 if s>0 else .7); P=np.stack([np.outer(beak*thick*(1-t)**.75+.0002,np.sin(a)),y+np.outer(h*(1-t)**.6,np.cos(a))-np.outer(hook*beak*t**2.2,np.ones(m)),z+np.outer(t*beak*(1 if s>0 else .84),np.ones(m))],-1); g.grid(P,np.r_[cb,0],np.zeros(2),t=1.)
    if LV: return
    th=np.linspace(0,pi,9)[:,None]; ph=np.linspace(0,2*pi,13)[None]; q=r*.26
    for s in(1,-1): g.grid(np.stack([s*r*.80+q*np.sin(th)*np.cos(ph),y+r*.16+q*np.cos(th)*np.ones_like(ph),z-r*.62+q*np.sin(th)*np.sin(ph)],-1),np.r_[ce,.02],np.zeros(2),t=1.)
def feet(g,x,y,z,L,r,col,rise=.17):
    g.part=BODY
    if LV==2: return
    t=np.linspace(0,1,lv(9,3))[:,None]; a=np.linspace(0,2*pi,lv(8,4))[None]; rr=r*(1+.7*np.exp(-((t-.55)/.08)**2)*.5+.5*(t>.75))
    for s in(-1,1): g.grid(np.stack(np.broadcast_arrays(s*x+rr*np.cos(a),y+rise*L*t+rr*np.sin(a)*(1-.5*(t>.75)),z-L*t),-1),np.r_[col,0],np.zeros(2),flip=True)
def mix(a,b,t): t=np.clip(t,0,1); return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
rr=np.random.default_rng(9); jit=lambda c,k=.10: np.asarray(c,float)*rr.uniform(1-k,1+k); gau=lambda x,m,s: np.exp(-((x-m)/s)**2)
def spots(c,dark,n): return lambda x,q: mix(jit(c),dark,1.0 if rr.random()<n else 0)
RAP=((.27,.045,.004,.004,.004),(.262,.045,.030,.024,.026),(.228,.047,.050,.045,.042),(.17,.036,.055,.052,.056),(.09,.012,.092,.068,.090),(-.02,.0,.098,.062,.092),(-.14,.0,.066,.042,.056),(-.25,.0,.030,.020,.022),(-.32,.0,.008,.006,.006))
def bird(rows,k,col,neck,hd,tl,wg,sh,ft=None):
    g=G(); body(g,[tuple(k*q for q in r) for r in rows],col,neck); head(g,*hd); tail(g,*tl); feet(g,*ft) if ft else None; w,wr=wing(wg); g.take(w); g.mirror(w); return g,sh,wr
SOOT=(.032,.026,.021)
def swift():
    return bird(((.062,.004,.001,.001,.001),(.057,.004,.010,.009,.008),(.044,.004,.0165,.014,.0135),(.020,.002,.0205,.017,.018),(-.012,.0,.0215,.0165,.0205),(-.045,-.001,.0165,.012,.015),(-.075,-.001,.008,.006,.007),(-.092,0,.002,.002,.002)),1,lambda z,c,s: jit(mix(SOOT,(.17,.155,.135),1.3*gau(z,.045,.011)*(c<-.2))),(.030,.050),(.058,.0035,.0135,.0075,.35,(.012,.011,.010),(.008,.006,.005)),
      (-.066,0,10,.062,.011,13,lambda f:.62+.38*f**1.5,SOOT,(.045,.038,.032)),dict(seed=1,arm=.036,hand=.050,chord=.030,sec=.034,prim=.152,ns=8,fore=.35,sweep=24,pa=[74,58,42,34],pl=[.32,.42,.60,.82,.97,1.0],pw=.085,pcurve=.035,top=dict(cov=lambda x,q: jit(mix(SOOT,(.042,.035,.029),q)),sec=(.036,.030,.026),prim=(.024,.020,.018)),under=dict(cov=lambda x,q: jit((.036,.030,.025)),sec=(.064,.056,.048),prim=(.052,.045,.040))),[.013,.007,.010])
def swallow():
    bl=(.018,.024,.048); w=(.62,.55,.45); red=(.26,.075,.035)
    def col(z,c,s):
        k=mix(bl,w,(-c-.15)*5); k=mix(k,bl,gau(z,.022,.007)*(c<.1)); return jit(mix(k,red,(z>.034)*(c<.25)*1.0+(z>.052)*(c<.7)*1.0),.05)
    return bird(((.066,.004,.001,.001,.001),(.062,.004,.009,.0085,.008),(.050,.004,.0145,.013,.0125),(.026,.002,.0185,.0155,.0165),(-.006,.0,.019,.0145,.018),(-.036,-.001,.0145,.011,.013),(-.062,-.001,.007,.005,.006),(-.074,0,.002,.002,.002)),1,col,(.034,.052),(.063,.0035,.0125,.0085,.12,(.014,.013,.013),(.010,.007,.005)),
      (-.054,0,12,.112,.010,12,lambda f:.38+.10*f+.52*f**9,bl,(.060,.062,.066)),dict(seed=6,arm=.044,hand=.044,chord=.034,sec=.044,prim=.108,ns=9,fore=.30,sweep=20,pa=[78,62,46,36],pl=[.42,.50,.66,.86,.98,1.0],pw=.105,pcurve=.03,top=dict(cov=lambda x,q: jit(bl),sec=(.026,.028,.036),prim=(.022,.022,.026)),under=dict(cov=lambda x,q: jit((.50,.42,.32),.06),sec=(.075,.072,.070),prim=(.062,.060,.060))),[.012,.007,.008])
def pigeon():
    G1=(.21,.235,.27)
    def col(z,c,s):      # fourth number: how strongly the neck shimmers green and purple
        k=mix(G1,(.075,.10,.115),(z-.045)/.035); k=mix(k,(.52,.52,.52),gau(z,-.065,.022)*(c>.2)); return np.r_[jit(k,.08),.0]-np.r_[0,0,0,0]+np.r_[0,0,0,max(0,1.0*gau(z,.070,.022)-.12)*-1]
    g=bird(((.135,.030,.002,.002,.002),(.130,.030,.011,.010,.010),(.115,.030,.0165,.016,.015),(.092,.022,.021,.022,.022),(.055,.006,.040,.034,.040),(.010,-.002,.050,.036,.046),(-.045,-.002,.040,.026,.032),(-.090,.0,.021,.013,.014),(-.120,.0,.006,.004,.004)),1,col,(.070,.105),(.128,.028,.0155,.017,.20,(.05,.045,.045),(.35,.09,.02)),
      (-.085,0,12,.115,.024,11,lambda f:1-.04*f,(.19,.21,.24),(.24,.26,.29),lambda t: np.where(t>.80,.22,1)),dict(seed=2,arm=.095,hand=.080,chord=.075,sec=.105,prim=.172,ns=11,fore=.30,sweep=18,pa=[80,66,48,33],pl=[.66,.72,.84,.97,1.0,.98],pw=.15,sbars=lambda t: np.where((t>.30)&(t<.52),.16,1),top=dict(cov=lambda x,q: jit((.29,.315,.35),.05)*(.17 if .50<q<.66 and x<.75 else 1),covh=lambda x,q: jit((.27,.295,.33),.05),sec=(.25,.27,.30),prim=(.13,.135,.145)),under=dict(cov=lambda x,q: jit((.50,.51,.53),.05),sec=(.36,.37,.39),prim=(.25,.255,.265))),[.034,.016,.028],(.016,-.038,-.030,.085,.0032,(.30,.06,.04)))
    return g
def kestrel():
    k=.34; che=(.33,.135,.055); dk=(.045,.035,.03); by=lambda z,c,s: jit(mix(che if c>-.1 else (.52,.40,.25),(.24,.25,.27),np.clip((z-.052)/.012,0,1)*(c>-.55)),.10)*(.35 if rr.random()<.16 and z<.05 else 1); q=lambda t: np.where((t*9%1)<.38,.45,1)
    return bird(RAP,k,by,(.045,.070),(.252*k,.042*k,.045*k,.020,.55,(.06,.065,.075),(.012,.008,.006)),(-.24*k,0,12,.165,.028,17,lambda f:1-.12*f*f,(.25,.26,.28),(.44,.44,.43),lambda t: np.where((t>.80)&(t<.94),.10,1)),dict(seed=3,arm=.115,hand=.085,chord=.080,sec=.105,prim=.205,ns=13,fore=.26,sweep=14,pa=[82,68,46,28],pl=[.60,.70,.85,1.0,.98,.90],pw=.125,notch=.10,pbars=q,sbars=q,top=dict(cov=spots(che,dk,.16),covh=lambda x,q_: jit((.055,.045,.038)),sec=(.085,.062,.05),prim=(.050,.040,.035)),under=dict(cov=spots((.52,.43,.30),dk,.22),sec=(.42,.36,.28),prim=(.36,.31,.25))),[.075*k,.030*k,.055*k],(.032*k,-.062*k,-.06*k,.20*k,.0036,(.42,.29,.05)))
def kite():
    k=.62; r=(.27,.115,.045); by=lambda z,c,s: jit(mix(r,(.50,.45,.37),(z-.095)/.03),.12)*(.45 if rr.random()<.18 else 1); pt=lambda f: mix((.10,.08,.065),(.030,.025,.022),f*1.6); pu=lambda f: mix((.62,.58,.50),(.035,.03,.027),(f-.62)*7)
    return bird(RAP,k,by,(.085,.125),(.252*k,.042*k,.045*k,.036,.55,(.42,.32,.09),(.55,.42,.16)),(-.24*k,0,12,.31,.042,15,lambda f:.64+.36*f**1.4,(.42,.17,.06),(.50,.27,.13),lambda t: np.where(t>.93,.45,1)),dict(seed=4,arm=.27,hand=.20,chord=.165,sec=.20,prim=.42,ns=15,fore=.26,sweep=16,pa=[86,70,42,14],pl=[.52,.62,.80,.98,1.0,.86],pw=.125,notch=.42,top=dict(cov=lambda x,q: mix(jit((.16,.075,.035)),(.36,.24,.13),(q>.45)*.8),sec=(.075,.052,.038),prim=pt),under=dict(cov=lambda x,q: jit(mix((.24,.10,.045),(.09,.055,.035),q*1.3),.2),sec=(.13,.10,.08),prim=pu)),[.075*k,.030*k,.055*k],(.032*k,-.062*k,-.06*k,.18*k,.006,(.42,.29,.05)))
def buzzard():
    k=.54; br=(.12,.075,.045); by=lambda z,c,s: jit(mix(br,(.42,.35,.26),(c<-.2)*gau(z,.02,.035)*.8),.2); q=lambda t: np.where((t*11%1)<.35,.62,1); pu=lambda f: mix((.60,.56,.50),(.05,.04,.035),(f-.7)*6)
    return bird(RAP,k,by,(.075,.110),(.252*k,.042*k,.045*k,.030,.55,(.09,.09,.09),(.10,.05,.02)),(-.24*k,0,12,.20,.050,22,lambda f:1-.08*f*f,(.19,.14,.10),(.42,.37,.31),q),dict(seed=5,arm=.21,hand=.14,chord=.15,sec=.185,prim=.31,ns=14,fore=.26,sweep=12,pa=[86,72,46,18],pl=[.62,.70,.86,1.0,.98,.84],pw=.125,notch=.36,pbars=q,sbars=q,top=dict(cov=lambda x,q_: jit(br,.25),sec=(.085,.06,.042),prim=(.05,.038,.03)),under=dict(cov=lambda x,q_: jit((.20,.12,.07),.35),sec=(.46,.42,.36),prim=pu)),[.075*k,.030*k,.055*k],(.032*k,-.062*k,-.06*k,.18*k,.006,(.42,.29,.05)))
def jackdaw():
    bk=(.020,.020,.024); by=lambda z,c,s: jit(mix(mix(bk,(.16,.165,.18),gau(z,.082,.022)*(c>-.75)),bk,(z>.105)*(c>.25)*1.),.1)
    return bird(((.150,.022,.002,.002,.002),(.145,.022,.015,.013,.013),(.122,.022,.023,.022,.020),(.090,.015,.029,.028,.030),(.040,.004,.046,.036,.044),(-.015,-.002,.047,.031,.042),(-.070,-.001,.032,.020,.026),(-.110,.0,.014,.010,.010),(-.135,.0,.004,.003,.003)),1,by,(.070,.105),(.142,.021,.021,.032,.18,(.018,.018,.019),(.62,.64,.62)),(-.095,0,12,.125,.030,12,lambda f:1-.10*f*f,bk,(.035,.035,.038)),dict(seed=7,arm=.105,hand=.080,chord=.080,sec=.105,prim=.180,ns=11,fore=.24,sweep=12,pa=[84,68,44,24],pl=[.62,.70,.86,1.0,.98,.86],pw=.14,notch=.28,top=dict(cov=lambda x,q: jit(bk),sec=(.022,.022,.028),prim=(.017,.017,.020)),under=dict(cov=lambda x,q: jit((.040,.040,.044)),sec=(.055,.055,.058),prim=(.045,.045,.048))),[.036,.012,.030],(.014,-.034,-.030,.075,.003,(.015,.015,.015)))
def gull():
    wh=(.72,.72,.70); gr=(.36,.38,.41); by=lambda z,c,s: jit(mix(mix(wh,gr,(c>.45)*(z<.045)*(z>-.07)),(.075,.045,.032),(z>.108)*1.),.05); pr=lambda f: mix(gr,wh,(f-.45)*4)
    return bird(((.168,.018,.002,.002,.002),(.163,.018,.013,.012,.012),(.143,.018,.021,.020,.019),(.112,.013,.024,.024,.026),(.055,.003,.043,.034,.042),(-.010,-.001,.045,.031,.041),(-.080,.0,.030,.019,.024),(-.135,.0,.012,.009,.009),(-.165,.0,.004,.003,.003)),1,by,(.090,.125),(.161,.017,.0195,.034,.22,(.20,.035,.025),(.03,.02,.015),.16),(-.115,0,12,.115,.026,13,lambda f:1-.02*f,wh,wh),dict(seed=8,arm=.165,hand=.115,chord=.075,sec=.095,prim=.262,ns=15,fore=.24,sweep=20,pa=[84,64,36,18],pl=[.40,.50,.68,.88,.98,1.0],pw=.10,top=dict(cov=lambda x,q: jit(gr,.04),covh=lambda x,q: mix(jit(gr,.04),wh,x*1.4-.5),sec=gr,prim=pr),under=dict(cov=lambda x,q: jit((.55,.56,.57),.04),sec=(.52,.53,.54),prim=lambda f: mix((.24,.245,.25),wh,(f-.70)*6)),pbars=lambda t: np.where(t>.90,.06,1)),[.034,.012,.030],(.012,-.030,-.055,.085,.0030,(.24,.045,.03)))
def heron():
    gr=(.27,.29,.32); wh=(.66,.65,.62); by=lambda z,c,s: jit(mix(gr,wh,(-c-.1)*4+(z>.16)*1.),.06)*(np.array([.08,.08,.10]) if (z>.225 and c>.45) or (c<-.88 and .09<z<.2 and rr.random()<.5) else 1)
    g=bird(((.290,.070,.004,.004,.004),(.280,.070,.020,.017,.017),(.240,.072,.030,.028,.026),(.205,.050,.033,.045,.055),(.150,.010,.060,.070,.090),(.060,.0,.085,.068,.095),(-.050,.0,.082,.055,.075),(-.160,.0,.048,.032,.038),(-.230,.0,.014,.010,.010)),1,by,(.150,.215),(.270,.070,.026,.125,.02,(.42,.27,.07),(.60,.46,.08),.115),(-.190,0,12,.165,.050,9,lambda f:1-.05*f*f,gr,gr),dict(seed=10,arm=.31,hand=.22,chord=.185,sec=.23,prim=.40,ns=17,fore=.20,sweep=10,pa=[88,74,50,26],pl=[.62,.68,.82,.98,1.0,.90],pw=.14,notch=.25,pcurve=.07,top=dict(cov=lambda x,q: jit(gr,.05),covh=lambda x,q: jit((.10,.11,.13),.05),sec=lambda f: mix((.17,.18,.20),(.05,.055,.065),f*1.3),prim=(.040,.043,.052)),under=dict(cov=lambda x,q: jit((.34,.36,.39),.05),sec=(.13,.14,.155),prim=(.095,.10,.115))),[.070,.030,.060],(.024,-.030,-.150,.50,.0062,(.26,.20,.10),-.03))
    return g
if __name__=='__main__':
    H=dict(birds={}); A=[]; off=0
    def put(a,t):
        global off
        b=np.ascontiguousarray(a).astype(t).tobytes(); b+=b'\0'*(-len(b)%4); A.append(b); o=off; off+=len(b); return o
    for f in(swift,swallow,pigeon,kestrel,kite,buzzard,jackdaw,gull,heron):
        e=dict(lods=[]); o=[]
        for LV in range(3):
            g,sh,wr=f(); D=g.all(); C=D['C']; al=np.where(C[:,3]<0,.5-C[:,3]*.5,C[:,3]*.49)      # alpha: 0..0.49 = light through the feather, 0.5..1 = shimmer
            e['lods'].append(dict(n=len(D['P']),i=len(D['F'])*3,P=put(D['P'],'<f4'),N=put(np.c_[np.round(D['N']*127),np.zeros(len(C))],'i1'),C=put(np.round(np.c_[np.sqrt(np.clip(C[:,:3],0,1)),np.clip(al,0,1)]*255),'u1'),U=put(D['U'],'<f4'),K=put(np.c_[D['K'][:,0]*127,D['K'][:,1:]*127],'i1'),V=put(D['V'],'<f4'),I=put(D['F'].reshape(-1),'<u2'))); o.append(len(D['F']))
            if LV==0:
                K=np.round(D['K'][:,0]*8); h=D['P'][(K==HAND)&(D['K'][:,1]>0)]; e.update(shoulder=[float(v) for v in sh],wrist=[float(v) for v in wr],span=round(float(2*(h[:,0].max()+wr[0]+sh[0])),3),length=round(float(np.ptp(D['P'][(K==BODY)|(K==TAIL)|(K==HEAD)][:,2])),3),tail=float(D['V'][K==TAIL][:,1].mean()),headAt=[0,float(D['P'][K==HEAD][:,1].mean()),float(D['P'][K==HEAD][:,2].min())]); e['neck']=e['headAt'][2]-(.35*e['length'] if f in(heron,) else .12*e['length'])
        H['birds'][f.__name__]=e; print(f.__name__,o,'tris  span',e['span'],' length',e['length'])
    LV=0; h=json.dumps(H,separators=(',',':')).encode(); h+=b' '*(-len(h)%4); open(OUT,'wb').write(gzip.compress(struct.pack('<I',len(h))+h+b''.join(A),9)); print(os.path.getsize(OUT)/1e6,'MB')
