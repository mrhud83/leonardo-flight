"""City gates, one builder each. Porta San Niccolo after the measured plate of Rohault de Fleury (1873: both sides at full height, plan, cut through the wall) and photographs of the tower as it stands.
Local frame: +z country side (east), x to the right seen from there (north), y=0 the road in the passage. [P] plate or photograph, [V] Villani, [E] estimate"""
import sys; sys.path.insert(0,'/home/user/data/florence')
from lib import *; from arch import *
import fort
SP='stone_pietraforte'; FE='iron'; RU='stone_rubble'; WP='wall_plaster_rose'; WD='wood_dark'
# place: middle of the tower body, turn so that +z looks out of the town; both from the outline on the map
C0=np.array([713.02,957.54]); ROT=92.19; Y0=50.25
def world(x,z): a=np.radians(ROT); return C0+[np.cos(a)*x+np.sin(a)*z,-np.sin(a)*x+np.cos(a)*z]
def local(X,Z): a=np.radians(ROT); d=np.array([X,Z],float)-C0; return np.array([np.cos(a)*d[0]-np.sin(a)*d[1],np.sin(a)*d[0]+np.cos(a)*d[1]])
def ground(x,z):
    from hgt import H; w=world(x,z); return float(H(w[0],-w[1]))-Y0
W,D=14.99,10.85; X0,X1=-W/2,W/2; ZF,ZT=D/2,-D/2; HP,HG=3.6,4.275      # front, depth, half the passage outside and inside
PALE=(1.03,1.0,.95)
def ashlar(m,g,keep,seed,z=0,ch=(.24,.42),bl=(.34,1.05),proud=(.008,.045),**k): blocks(m,PF,g,keep,ch=ch,bl=bl,proud=proud,bevel=.022,seed=seed,z=z,**k)
def ring(m,cx,ys,r,w,seed,z=0,proud=.05,a0=0.,a1=pi,n=None,key=0.,mat=PF,tint=None):
    """wedge stones round an arch between two angles; key = how much the top stone stands out. Returns the ground they cover"""
    rng=np.random.default_rng(seed); L=(a1-a0)*r; n=n or max(5,int(round(L/.40))); n+=1-n%2; q=np.cumsum(rng.uniform(.8,1.2,n+1)); q=a0+(q-q[0])/(q[-1]-q[0])*(a1-a0); j=.007/r; P=lambda t,R:(cx+R*np.cos(t),ys+R*np.sin(t))
    if m.near:
        for i in range(n):
            a,b=q[i]+j,q[i+1]-j; R=r+w*rng.uniform(.93,1.06)+(key if i==n//2 else 0); c=(a+b)/2; G=[P(a,r),P(a,R),P(c,R),P(b,R),P(b,r),P(c,r)]; d=proud*rng.uniform(.75,1.15)*(1.5 if key and i==n//2 else 1); t=quarry(rng,.3) if m.cine else rng.uniform(.88,1.08)*np.ones(3)
            if tint is not None: t=t*np.asarray(tint)
            if m.cine: rec(m,SP,G,z,d,'ashlar',t,int(rng.integers(1<<30)))
            else: m.extrude('trim_pietraforte',Polygon(G),z,z+d,tint=t,smooth=False)
    A=np.linspace(a0,a1,30); return Polygon([P(t,r-.01) for t in A]+[P(t,r+w*1.07+.015) for t in A[::-1]])
def half(cx,ys,r,n=40): A=np.linspace(0,pi,n); return Polygon([(cx+r*np.cos(t),ys+r*np.sin(t)) for t in A])
def sh_window(m,x,y,seed,z=0):
    """window 1.30 wide with its head rounded into the corners under a flat stone, a half-round field over it and a ring of wedges [P]"""
    q=.30; A=np.linspace(0,pi/2,7); g=Polygon([(x-.65,y),(x+.65,y)]+[(x+.65-q+q*np.cos(t),y+2.05-q+q*np.sin(t)) for t in A]+[(x-.65+q-q*np.sin(t),y+2.05-q+q*np.cos(t)) for t in A]); ys=y+2.32; rng=np.random.default_rng(seed)
    f=half(x,ys,.66); keep=[g,f,ring(m,x,ys,.66,.62,seed,z,.05)]; lin=sbox(x-.95,y+1.75,x+.95,ys).difference(g)
    if m.near:
        t=quarry(rng,.2) if m.cine else np.ones(3); m.extrude('trim_pietraforte',lin.buffer(-.006),z,z+.035,tint=t*1.06,smooth=False); m.extrude('trim_pietraforte',f.buffer(-.012),z,z+.012,tint=np.array([1.12,1.08,1.0]),smooth=False); m.extrude('trim_pietraforte',sbox(x-.80,y-.16,x+.80,y),z,z+.05,tint=t,smooth=False)
        for s in(-1,1):
            v=y
            while v<y+1.7: h=min(rng.uniform(.28,.5),y+1.75-v); w=rng.uniform(.20,.38); b=sbox(x+s*.65,v,x+s*(.65+w),v+h-.01) if s>0 else sbox(x-.65-w,v,x-.65,v+h-.01); m.extrude('trim_pietraforte',b,z,z+rng.uniform(.01,.03),tint=(quarry(rng,.25) if m.cine else 1)*np.ones(3)*rng.uniform(.95,1.15),smooth=False); keep.append(b); v+=h
    return g,keep+[lin,sbox(x-.80,y-.17,x+.80,y)]
def walking_lion(m,x,y,z,ry=0,s=1.):
    """stone lion on its feet, weathered: about 1.35 m long and .95 high [P in place and size; the form E]"""
    with m.push(T(x,y,z),RY(ry),S(s)):
        if not m.near: m.box(PF,-.16,.28,-.45,.16,.72,.45); m.box(PF,-.2,.5,.3,.2,.98,.7); [m.box(PF,a-.07,0,b-.07,a+.07,.4,b+.07) for a in(-.13,.13) for b in(-.38,.34)]; return
        import sculpt as sc; c,b,sm=sc.cone,sc.ball,sc.smin
        def f(P):
            A=np.c_[np.abs(P[:,0]),P[:,1:]]; d,_=c(P,(0,.54,-.38),(0,.57,.26),.165,.185); d=sm(d,b(P,(0,.47,-.02),(.15,.17,.26)),.05); q,_=c(P,(0,.60,.28),(0,.76,.46),.19,.17); d=sm(d,q,.08)
            for fx,fz,bz,up in((.115,.40,.0,.50),(-.115,.24,.0,.50)): q,_=c(P,(fx,up,.28),(fx,.24,fz),.085,.058); w,_=c(P,(fx,.24,fz),(fx,.05,fz+.01),.056,.052); d=sm(d,sm(q,w,.03),.05); d=sm(d,b(P,(fx,.045,fz+.06),(.068,.05,.10)),.03)
            for fx,kz,pz in((.11,-.30,-.47),(-.11,-.18,-.28)): q,_=c(P,(fx,.50,-.36),(fx*1.05,.30,kz),.12,.072); w,_=c(P,(fx*1.05,.30,kz),(fx,.15,pz),.062,.045); u,_=c(P,(fx,.15,pz),(fx,.05,pz+.05),.045,.045); d=sm(d,sm(sm(q,w,.03),u,.02),.05); d=sm(d,b(P,(fx,.04,pz+.10),(.062,.045,.10)),.03)
            h=b(P,(0,.86,.58),(.125,.125,.14)); q,_=c(P,(0,.82,.66),(0,.80,.76),.075,.058); h=sm(h,q,.04); h=sm(h,b(A,(.06,.90,.685),(.035,.02,.03)),.02); h=np.maximum(h,-b(A,(.055,.875,.71),(.022,.014,.02))); q,_=c(A,(0,.785,.80),(.05,.775,.74),.010,.010); h=np.maximum(h,-q); h=sm(h,b(A,(.11,.96,.55),(.032,.042,.025)),.02)
            n=b(P,(0,.77,.42),(.21,.27,.19)); a=np.arctan2(P[:,0],P[:,1]-.78); n=n+.013*np.sin(a*8+4*np.sin(P[:,2]*16+a*2))*np.sin(np.hypot(P[:,0],P[:,1]-.8)*46+3*np.sin(a*5)); d=sm(d,n,.03); d=sm(d,h,.03); q,_=c(P,(0,.58,-.52),(.03,.36,-.64),.035,.028); w,_=c(P,(.03,.36,-.64),(.06,.20,-.56),.028,.045); d=sm(d,sm(q,w,.02),.03)
            return sm(np.minimum(d,sc.bx(P,(0,.012,.05),(.19,.02,.68),.01)),d,.01)+.003*np.sin(43*P[:,0]+3)*np.sin(39*P[:,1])*np.sin(41*P[:,2])
        sc.nets(m,'trim_pietraforte__fig',f,(-.27,-.03,-.75),(.27,1.10,.88),.0125 if m.cine else .035,1.0)
def perch(m,x,s):
    """a lion on two brackets, a small gabled roof of stone slabs on brackets over it [P]"""
    rng=np.random.default_rng(int(40+x))
    m.box(PF,x-.84,11.30,-.1,x+.84,11.50,.66,skip='k',bev=.02)
    for u in(-.55,.55):
        with m.push(T(x+u,10.62,0)): fort.wedge(m,PF,[(0,0),(.16,.0),(.22,.16),(.42,.28),(.46,.46),(.60,.54),(.60,.68),(0,.68)],.26,rng)
    walking_lion(m,x,11.50,.34,ry=s*pi/2,s=.98)
    for u in(-1.10,1.10):
        with m.push(T(x+u*.93,12.75,0)): fort.wedge(m,PF,[(0,0),(.14,0),(.20,.22),(.44,.36),(.48,.60),(.66,.70),(.66,.86),(0,.86)],.28,rng)
    for u in(-1,1):
        L=np.hypot(1.42,.92); a=np.arctan2(.92,1.42)
        with m.push(T(x+u*1.42,13.56,0),RZ(a if u<0 else -a)):
            lo,hi=(0,L) if u<0 else(-L,0); m.box(PF,lo,0,-.1,hi,.13,.82,skip='k',tint=.95); m.box(PF,lo+.03,.13,-.1,hi-.03,.21,.90,skip='k',tint=.82) if m.near else None
    m.poly(PF,Polygon([(x-1.2,13.5),(x+1.2,13.5),(x,14.35)]),.02,tint=.8)
def shield(m,x,y,kind,z=.03,k=.66):
    """painted stone shield under a little drip stone [P in place and form; which arms: cross of the people and lily of the commune, as drawn]"""
    A=shapely.affinity; c,L=fort.arms(kind); p=lambda g:A.translate(A.scale(g,k,k*1.05,origin=(0,0)),x,y); rng=np.random.default_rng(int(x*9+99)); f=lambda q:np.array(q)*rng.uniform(.55,.70)+.16
    o=p(unary_union([fort.SH.intersection(sbox(-9,-.05,9,9)),shapely.affinity.scale(circle(0,0,.5,26),1,1.3).intersection(sbox(-9,-9,9,0))]).buffer(0)) if False else p(fort.SH); m.extrude('trim_pietraforte',o.buffer(.05),0,z+.03); m.extrude('wall_plaster_white',o,z+.02,z+.09,tint=f(c),smooth=False)
    for i,(s,t) in enumerate(L): m.poly('wall_plaster_white',p(s.intersection(fort.SH)),z+.093+.003*i,f(t))
def leaves(m):
    """gate leaves of oak, in squares of cross battens with big nails, hung behind the narrow front arch and folded back against the side walls [P, R]"""
    h=9.0; w=3.45; rng=np.random.default_rng(7); z1=ZF-1.15
    for s in(-1,1):
        with m.push(T(s*(HG-.34),0,z1),RY(-s*pi/2+s*.05)):
            x0,x1=(-w,0) if s>0 else(0,w); x0,x1=min(x0,x1),max(x0,x1); g=Polygon([(x0,.07),(x1,.07),(x1,h+(.95 if s>0 else 0)),(x0,h+(0 if s>0 else .95))]) if False else sbox(x0,.07,x1,h)
            m.box(WD,x0,.07,-.07,x1,h,.0,tint=.62)
            if not m.near: continue
            q=np.cumsum(rng.uniform(.8,1.2,13)); q=(q-q[0])/(q[-1]-q[0])
            for a,b in zip(q[:-1],q[1:]):
                for z_ in(0,-.07): m.extrude('wood_grey' if rng.random()<.25 else WD,sbox(x0+w*a+.004,.07+rng.uniform(0,.05),x0+w*b-.004,h),z_-.012 if z_ else 0,z_ if z_ else .014+rng.uniform(0,.008),back=True,tint=rng.uniform(.55,.95),smooth=False)
            nx,ny=6,15; xs=np.linspace(x0+.09,x1-.09,nx); ys=np.linspace(.18,h-.12,ny)
            for v in ys: m.box(WD,x0,v-.07,.014,x1,v+.07,.065,tint=rng.uniform(.6,.9),bev=.01)
            for u in xs: m.box(WD,u-.065,.07,.014,u+.065,h,.060,tint=rng.uniform(.6,.9),bev=.01)
            for v in ys:
                for u in xs:
                    with m.push(T(u,v,.065),RX(pi/2)): m.lathe(FE,[(.036,0),(.033,.012),(.016,.030),(0,.034)],8 if m.cine else 5)
            for v in(1.2,4.4,7.8): m.box(FE,x0,v+.10,.066,x1,v+.19,.078)
    for s in(-1,1): m.lathe(PF,[(0,0),(.22,0),(.2,.18),(0,.18)],10) if False else None
def floor_(m,y,z0,z1,hx=HG,hatch=None):
    """timber floor: cross beams, joists, boards"""
    rng=np.random.default_rng(int(y*7)); n=max(2,int(round((z1-z0)/1.6)))
    for i in range(n): z=z0+(z1-z0)*(i+.5)/n; m.box(WD,-hx-.1,y-.62,z-.16,hx+.1,y-.24,z+.16,skip='lr',tint=rng.uniform(.6,.9),bev=.02 if m.near else 0)
    if m.near:
        for x in np.arange(-hx+.25,hx,.48): m.box(WD,x-.06,y-.24,z0,x+.06,y-.07,z1,skip='t',tint=rng.uniform(.6,.95))
    m.box(WD,-hx,y-.07,z0,hx,y,z1,skip='lr',tint=.8)
def stair(m,y,rise,zb):
    """stair of stone along the country wall, carried by three half arches that climb from south to north [P]"""
    w=1.15; x0,x1=HG-.3,-HG+.55; n=3; L=(x0-x1)/n; z0,z1=zb,zb+w; lo=lambda x:y+1.0+(x0-x)/(x0-x1)*(rise-1.0)
    top=lambda x:y+.9+(x0-x)/(x0-x1)*(rise-.9); pr=[(x0,y+.02),(x0,top(x0))]+[(x1,top(x1))]; low=[]
    for i in range(n):
        a,b=x1+L*(n-1-i),x1+L*(n-i); ya,yb=top(a)-.35-.9,top(b)-.35-.9
        for t in np.linspace(0,1,12): u=b+(a-b)*t; low.append((u,max(y+.02,yb+(ya-yb)*t-.55*(1-np.sin(pi*min(1,t*.5+.5)))*1.0-.5+.9*np.sin(pi*t)*.55)))
    g=Polygon([(x0,top(x0)),(x1,top(x1))]+low[::-1]).buffer(0); m.extrude(PF,g,z0,z1,back=True,smooth=False)
    if m.near:
        k=int((rise-.9)/.20)
        for i in range(k): u=x0+(x1-x0)*i/k; v=x0+(x1-x0)*(i+1)/k; m.box('trim_pietraforte',min(u,v),top(u)-.05,z0,max(u,v),top(u)+.20,z1,skip='b',tint=.95)
def merlon_row(m,a,b,y,base,top,xs,w,t,seed):
    """plain parapet and flat merlons with a cap slab"""
    a,b=np.asarray(a,float),np.asarray(b,float); L=np.hypot(*(b-a)); rng=np.random.default_rng(seed)
    with m.push(wallframe(a,b,y)):
        f=sbox(0,0,L,base); m.poly(PF,f,0); m.poly(PF,f,-t,flip=True); m.quad(PF,(0,base,0),(L,base,0),(L,base,-t),(0,base,-t)); ashlar(m,f,[],seed)
        if m.near:
            with m.push(T(L,0,-t),RY(pi)): ashlar(m,f,[],seed+1)
        for x in xs:
            k=top+rng.normal(0,.025); m.box(PF,x,base,-t,x+w,k-.14,0,skip='b'); ashlar(m,sbox(x,base,x+w,k-.14),[],seed+int(x*9)); m.box(PF,x-.06,k-.14,-t-.06,x+w+.06,k,.06,bev=.015 if m.near else 0,tint=.93)
            if m.near:
                with m.push(T(x+w,0,-t),RY(pi)): ashlar(m,sbox(0,base,w,k-.14),[],seed+int(x*9)+3)
                for u,r in((x,-pi/2),(x+w,pi/2)):
                    with m.push(T(u,0,-t if r<0 else 0),RY(r)): ashlar(m,sbox(0,base,t,k-.14),[],seed+int(u*9)+5)
def front(m):
    """country side [P]"""
    with m.push(wallframe((X0,ZF),(X1,ZF),0)):
        c=W/2; rng=np.random.default_rng(324); H=39.4; ops=[]; keep=[]
        R=(HP*HP+1.35**2)/(2*1.35); yc=10.55-R; a=np.arcsin(HP/R); gate=seg_arch(c,-.6,2*HP,11.15,1.35,20); ops.append(dict(g=gate,depth=.95,back=None)); keep.append(gate); keep.append(ring(m,c,yc,R,.66,11,0,.045,pi/2-a,pi/2+a,key=.10))
        keep.append(ring(m,c,10.76,HP,.98,12,0,.07,key=.16)); tym=half(c,10.76,HP-.01).difference(Polygon([(c+(R+.72)*np.sin(t),yc+(R+.72)*np.cos(t)) for t in np.linspace(-1.2*a,1.2*a,30)]+[(c-9,0),(c+9,0)]))
        for x in(6.49,8.30): g=rect(x,12.42,.26,.36); ops.append(dict(g=g,depth=.6,back='interior')); keep.append(g.buffer(.03))      # slots over the gate for the chains of a drawbridge [P; the use E]
        for y in(17.25,30.2):
            for i,x in enumerate((4.02,7.27,10.53)): g,k=sh_window(m,x,y,int(y*10)+i); ops.append(dict(g=g,depth=.95,back=None)); keep+=k
        for s,x in((1,1.98),(-1,W-1.98)): perch(m,x,s); keep.append(Polygon([(x-1.55,13.42),(x+1.55,13.42),(x,14.75)]))
        for i,(x,k) in enumerate(((2.40,0),(5.64,1),(8.90,1),(12.16,0))):
            shield(m,x,19.15,k); keep.append(sbox(x-.42,18.55,x+.42,19.70)); m.box(PF,x-.46,20.0,-.05,x+.46,20.14,.20,skip='k')
        if m.near: putlogs(rng,W,1.6,38.8,ops+keep_(keep),pitch=2.5,row=1.9,size=.15,keep=.8); ho=[o for o in _PL(ops,keep,rng)] 
        else: ho=[]
        ops+=ho; wall(m,PF,sbox(0,-3,W,H),ops); K=keep+[o['g'].buffer(.02) for o in ho]
        ashlar(m,sbox(0,-.4,W,H).difference(half(c,10.76,HP)),K,100); ashlar(m,tym.buffer(-.01),K,101,ch=(.22,.34),bl=(.3,.8))
        m.extrude(PF,sbox(-.05,39.28,W+.05,39.45),0,.08,smooth=False)
    # the crown: ten tall brackets with round arches, only on this side; its ends are closed by the side walls [P, photographs]
    out=1.32; fort.machicoulis(m,PF,[(X0,ZF),(X1,ZF)],39.45,42.28,43.62,out,[10],bw=.47,closed=False,seed=900,foot=.06)
    m.sweep(PF,[(0,-.1),(.09,-.06),(.11,.05),(0,.10)],[(X0-.05,43.62,ZF+out),(X1+.05,43.62,ZF+out)])
    merlon_row(m,(X0,ZF+out),(X1,ZF+out),43.66,.94,2.88,[i*(W-1.46)/5 for i in range(6)],1.46,.62,910)
def keep_(k): return []
def _PL(ops,keep,rng):
    """scaffold holes that miss the openings and the cut stones"""
    o=[dict(g=g) for g in keep]; n=len(o); putlogs(rng,W,1.6,38.8,o,pitch=2.5,row=1.9,size=.15,keep=.78); return o[n:]
def side(m,s):
    """side walls: rough small stones, not meant to be seen; two doors and a walled-up arch at the height of the wall walk on the south [P, photographs]"""
    a,b=((X0,ZT),(X0,ZF)) if s<0 else((X1,ZF),(X1,ZT)); rng=np.random.default_rng(60+s); H=43.7
    with m.push(wallframe(a,b,0)):
        ops=[]; keep=[]
        doors=((1.45,10.9),(8.9,11.2)) if s<0 else((5.4,13.0),)
        for x,y in doors: g=round_arch(x,y,.95,2.15,10); ops.append(dict(g=g,depth=.7,back=WD,leaves=True)); keep+=[g,ring(m,x,y+1.675,.475,.34,int(x*9),0,.04)]; sl=sbox(x-.75,y-.16,x+.75,y); m.extrude(PF,sl,0,.10,smooth=False); keep.append(sl)
        if s<0: g=round_arch(5.3,9.4,1.5,3.1,14); ops.append(dict(g=g,depth=.10,back=PF)); keep+=[g,ring(m,5.3,11.75,.75,.40,77,0,.03)]; ashlar(m,g.buffer(-.02),[],78,z=-.10)
        else: g=seg_arch(6.4,31.4,1.6,2.9,.35); ops.append(dict(g=g,depth=.14,back=PF)); keep.append(g)
        for y in(24.,34.5): g=rect(5.2,y,.24,1.1); ops.append(dict(g=g,depth=.6,back='interior')); keep.append(g)
        if m.near: o=[dict(g=g) for g in keep]; n=len(o); putlogs(rng,D,1.8,42.5,o,pitch=2.6,row=1.75,size=.15,keep=.6); ops+=o[n:]; keep+=[q['g'].buffer(.02) for q in o[n:]]
        out=1.32; f=sbox(0,-3,D,H); z_=[(0,39.45),(0,43.7),(-out if s>0 else out,43.7),(-out if s>0 else out,42.0)]; x_=(lambda u:D+u) if s<0 else (lambda u:u); wing=Polygon([(x_(p),q) for p,q in z_]).buffer(0)
        wall(m,PF,f,ops); qn=.62      # quoins of cut stone at both corners, rubble between
        m.extrude(PF,wing,-.45,0,back=True,smooth=False); ashlar(m,wing,[],45+s)
        blocks(m,PF,sbox(qn,-.4,D-qn,H),keep,ch=(.15,.30),bl=(.18,.55),proud=(.008,.05),bevel=.02,seed=130+s,fine=True)
        for q in(0,1):
            y=-.3; i=0
            while y<H-.3 and m.near: h=rng.uniform(.30,.50); w=.60 if i%2 else .60; ashlar(m,sbox(0 if q==0 else D-w,y,w if q==0 else D,min(H,y+h)-.012),[],int(rng.integers(9999)),ch=(.3,.5),bl=(.6,.9)); y+=h; i+=1
        m.extrude(PF,sbox(-.02 if s<0 else -out,43.62,D+(out if s<0 else .02),43.80),0,.07,smooth=False)
    o=1.32; a2,b2=((X0,ZT),(X0,ZF+o)) if s<0 else((X1,ZF+o),(X1,ZT)); L=D+o; xs=[i*(L-1.46)/4 for i in range(1,4)]; merlon_row(m,a2,b2,43.66,.94,2.88,xs,1.35,.62,930+s)
def town(m):
    """town side: three great arches one over another, open to the back, a painted field over the gate inside the lowest [P]"""
    with m.push(wallframe((X1,ZT),(X0,ZT),0)):
        c=W/2; H=43.7; ops=[]; keep=[]
        for i,(y0,ys) in enumerate(((-.6,11.05),(17.80,23.05),(30.50,36.72))):
            g=round_arch(c,y0,2*HG,ys+HG-y0,40); ops.append(dict(g=g,depth=.75,back=None)); keep+=[g,ring(m,c,ys,HG,(.84,.90,.90)[i],200+i,0,.05,key=.06 if i==0 else 0)]
        L=sbox(c-.32,15.45,c+.32,16.25); rng=np.random.default_rng(5)
        m.extrude('trim_pietraforte',sbox(c-.34,15.42,c+.34,16.28),0,.10,smooth=False); m.poly('wall_plaster_white',shapely.affinity.translate(shapely.affinity.scale(fort.lily(),.55,.55,origin=(0,0)),c,15.85),.105,tint=(.85,.26,.18)); keep.append(L.buffer(.04))      # lily on the key stone [P]
        o=[dict(g=g) for g in keep]; n=len(o)
        if m.near: putlogs(rng,W,1.7,42.8,o,pitch=2.6,row=1.9,size=.15,keep=.6); ops+=o[n:]; keep+=[q['g'].buffer(.02) for q in o[n:]]
        wall(m,PF,sbox(0,-3,W,H),ops); ashlar(m,sbox(0,-.4,W,H),keep,210)
        for y in(17.62,30.33): m.sweep(PF,[(0,-.12),(.12,-.08),(.16,.02),(.16,.09),(0,.14)],[(-.06,y,0),(W+.06,y,0)])
        for a,b in((-.06,c-HG),(c+HG,W+.06)): m.sweep(PF,[(0,-.12),(.11,-.08),(.15,.02),(.15,.08),(0,.12)],[(a,11.05,0),(b,11.05,0)])
        m.sweep(PF,[(0,-.1),(.09,-.06),(.11,.05),(0,.10)],[(-.05,43.62,0),(W+.05,43.62,0)])
    merlon_row(m,(X1,ZT),(X0,ZT),43.66,.94,2.88,[i*(W-1.46)/5 for i in range(6)],1.46,.62,950)
def inside(m):
    zb=ZF-.95; z2=ZT+5.1      # back of the front wall, the middle rib
    for s in(-1,1):      # inner faces of the side walls
        f=((-HG,zb),(-HG,ZT+.75)) if s<0 else((HG,ZT+.75),(HG,zb))
        with m.push(wallframe(f[0],f[1],0)): L=zb-ZT-.75; m.quad(PF,(0,-.6,0),(L,-.6,0),(L,43.5,0),(0,43.5,0)); ashlar(m,sbox(0,-.3,L,17.1),[],300+s,ch=(.24,.36)); ashlar(m,sbox(0,17.3,L,43.4),[],310+s,ch=(.18,.32),bl=(.25,.7))
    with m.push(wallframe((HG,zb),(-HG,zb),0)):      # back of the front wall: field over the gate with the painting, windows above
        c=HG; g=seg_arch(c,-.6,2*HP,11.15,1.35,20); H=43.5; hl=[]; kp=[g]
        for y in(17.25,30.2):
            for x in(4.02,7.27,10.53): u=W/2-x+HG; q=.3; A=np.linspace(0,pi/2,7); hl.append(Polygon([(u-.65,y),(u+.65,y)]+[(u+.65-q+q*np.cos(t),y+2.05-q+q*np.sin(t)) for t in A]+[(u-.65+q-q*np.sin(t),y+2.05-q+q*np.cos(t)) for t in A]))
        m.poly(PF,sbox(0,-.6,2*HG,H).difference(unary_union([g]+hl)),0); R=(HP*HP+1.35**2)/(2*1.35); a=np.arcsin(HP/R); kp+=[ring(m,c,10.55-R,R,.60,61,0,.04,pi/2-a,pi/2+a)]+[ring(m,(h.bounds[0]+h.bounds[2])/2,h.bounds[3]+.25,.66,.55,62+i,0,.04) for i,h in enumerate(hl)]
        lun=half(c,11.05,HG-.16).difference(kp[1].buffer(.06)).intersection(sbox(0,10.7,2*HG,16)); kp+=hl+[lun.buffer(.06)]
        ashlar(m,sbox(0,-.3,2*HG,17.0),kp,320); ashlar(m,sbox(0,17.2,2*HG,H-.1),kp,321,ch=(.18,.32),bl=(.25,.7)); fresco(m,lun,c)
    # the middle rib that carries the floors [P, plan and photographs]
    for y0,ys,y1 in((9.2,11.05,16.95),(17.3,23.05,29.75),(30.1,36.72,43.0)):
        g=sbox(-HG,y0,HG,y1).difference(half(0,ys,HG-.45).union(sbox(-HG+.45,y0-1,HG-.45,ys+.01)))
        for p in(g.geoms if hasattr(g,'geoms') else [g]): m.extrude(PF,p,z2,z2+.9,back=True,smooth=True)
        r0=ring(m,0,ys,HG-.45,.55,int(y0),z2+.9,.03)
        with m.push(T(0,0,z2),RY(pi)): ring(m,0,ys,HG-.45,.55,int(y0)+1,0,.03)
    for y in(17.62,30.33): floor_(m,y,ZT+.75,z2); floor_(m,y,z2+.9,zb)
    for s,(p,q) in((0,(ZT+.55,z2)),(1,(z2+.9,zb))): floor_(m,43.6,p,q)
    for y,r in((17.62,12.1),(30.33,12.6)): stair(m,y,r,zb-1.16)
    m.quad('paving_brick',(X0,43.72,ZF+1.3),(X1,43.72,ZF+1.3),(X1,43.72,ZT),(X0,43.72,ZT)); leaves(m)
    if m.near: m.pane=None; street(m)
def fresco(m,lun,c):
    """Virgin and Child with two angels, worn fresco of the 1300s [P in subject and place; hand and colours E]"""
    m.poly('wall_plaster_white',lun,.02,tint=(.50,.53,.62)); m.extrude('wall_plaster_white',lun.difference(lun.buffer(-.16)),.02,.032,tint=(.72,.34,.24),smooth=False); m.extrude('wall_plaster_white',lun.buffer(-.16).difference(lun.buffer(-.21)),.02,.030,tint=(1.0,.86,.55),smooth=False)
    if not m.near: return
    W_='wall_plaster_white'; in_=lun.buffer(-.21); el=lambda x,y,a,b,t=0:shapely.affinity.rotate(shapely.affinity.scale(circle(x,y,1,40),a,b),t)
    for i,(g,t) in enumerate(((el(c,12.95,1.18,1.95),(1.02,.80,.42)),(el(c,12.95,1.10,1.87),(.62,.30,.22)),(el(c,12.95,1.02,1.79),(.88,.72,.44)))): m.poly(W_,g.intersection(in_),.024+.002*i,tint=t)      # an almond of light round her, as drawn
    for k in range(28): a=k*2*pi/28; m.poly(W_,Polygon([(c+.62*np.cos(a-.02),12.95+1.1*np.sin(a-.02)),(c+.99*np.cos(a),12.95+1.74*np.sin(a)),(c+.62*np.cos(a+.02),12.95+1.1*np.sin(a+.02))]).intersection(in_),.0295,tint=(.66,.36,.22))
    cf=carved_figure
    cf(m,'madonna_rosa',c,11.15,.04,2.75,W_,tint=np.array([.24,.28,.46]),flat=.02,mat2=W_)
    for s in(-1,1): cf(m,'angel_fly',c+s*2.35,11.15,.04,2.3,W_,ry=-s*.3,tint=np.array([.92,.56,.44]) if s<0 else np.array([.70,.66,.42]),flat=.02,mir=s>0,mat2=W_)
    import lib
    for n,x,y,h,q,mr in(('madonna_rosa',c,11.15,2.75,0,1),('angel_fly',c-2.35,11.15,2.3,.3,1),('angel_fly',c+2.35,11.15,2.3,-.3,-1)):      # faces in flesh colour, gilt haloes behind
        D=lib._ST.get(n); V=D['nV0'] if D is not None else None
        if V is None: continue
        t=V[:,1].max() if n!='angel_fly' else None; J=V[(np.abs(V[:,0])<.25)&(V[:,2]>-.15)]; t=J[:,1].max(); q_=J[J[:,1]>t-.22]; p=np.array([q_[:,0].mean()*mr,t-.13,q_[:,2].mean()])*h/1.8; hx=x+p[0]*np.cos(q)+p[2]*np.sin(q); hy=y+p[1]
        m.poly(W_,circle(hx,hy+.02,.17*h/1.8,20).intersection(in_),.0315,tint=(1.0,.80,.40)); m.poly(W_,el(hx,hy,.062*h/1.8,.088*h/1.8),.064,tint=(.92,.66,.50))
def street(m):
    """worn flagstones through the gate with two wheel tracks [E]"""
    g=sbox(-HG+.02,-ZF-1.2,HG-.02,-ZT+1.2); blocks_=blocks
    M=np.eye(4); M[:3,1]=(0,0,-1); M[:3,2]=(0,1,0)
    with m.push(M): m.poly('paving_flag',g,.0); blocks(m,'paving_flag',g,[],ch=(.38,.62),bl=(.5,1.1),proud=(.015,.035),seed=33)
def line(pts,step=.5):
    p=np.array(pts,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; return p,s
def stretch(m,pts,prof,seed,cor=None,t=1.75,hand=1):
    """piece of town wall along local points from the tower outward, heights over the road in the gate. prof: list of (from, to, walk height, tip height). hand=1: country on the right hand when walking away from the tower.
    cor: range with the walk on arches on this side [P]. Each straight leg is one face, so that no joint runs up at a step"""
    p,s=line(pts); rng=np.random.default_rng(seed); legs=list(zip(p[:-1],p[1:],s[:-1],s[1:])); th=.6
    for k,(A,B,sa,sb) in enumerate(legs):
        L=sb-sa; d=(B-A)/L; nr=np.array([d[1],-d[0]])*hand; n_=[ground(*(A+d*L*i/24)) for i in range(25)]; gy=lambda u:float(np.interp(u,np.linspace(0,L,25),n_)); gl=min(n_)-1.6
        fo=(B+nr*t/2,A+nr*t/2) if hand>0 else(A+nr*t/2,B+nr*t/2); fi=(A-nr*t/2,B-nr*t/2) if hand>0 else(B-nr*t/2,A-nr*t/2)
        P_=[(max(a,sa)-sa,min(b,sb)-sa,w,q) for a,b,w,q in prof if min(b,sb)-max(a,sa)>.05]; X=(lambda u:L-u) if hand>0 else(lambda u:u); Y=lambda u:L-X(u)      # along the wall -> along the face seen from the country, from the town
        face=lambda f,lo,top: Polygon([(f(u),lo(u)) for u in np.linspace(0,L,25)]+[q for a,b,w,g in P_[::-1] for q in((f(b),top(w,g)),(f(a),top(w,g)))]).buffer(0)
        par=lambda w,g:g-1.9
        with m.push(wallframe(fo[0],fo[1],0)):      # country face
            f=face(X,lambda u:gl,par); o=[]; tops=face(X,lambda u:gy(u)+1.5,lambda w,g:w-.8)
            if m.near: putlogs(rng,L,min(n_)+1.5,max(w for _,_,w,_ in P_)-.8,o,pitch=2.5,row=1.85,size=.15,keep=.75); o=[q for q in o if tops.contains(q['g'])]
            wall(m,PF,f,o); ashlar(m,face(X,lambda u:gy(u)-.3,par),[q['g'].buffer(.02) for q in o],seed,ch=(.20,.36),bl=(.28,.9),proud=(.008,.05))
            for a,b,w,g in P_:
                u0,u1=sorted((X(a),X(b))); y=par(w,g); W_=u1-u0
                m.poly(PF,sbox(u0,w,u1,y),-th,flip=True); m.quad(PF,(u0,y,0),(u1,y,0),(u1,y,-th),(u0,y,-th)); m.quad(PF,(u0,w,-th),(u0,w,0),(u0,y,0),(u0,y,-th)); m.quad(PF,(u1,w,0),(u1,w,-th),(u1,y,-th),(u1,y,0)); m.quad('paving_flag',(u0,w,-th),(u1,w,-th),(u1,w,-t),(u0,w,-t))
                if m.near:
                    with m.push(T(u1,0,-th),RY(pi)): ashlar(m,sbox(0,w,W_,y),[],seed+int(a*3)+21,ch=(.2,.34),bl=(.28,.7))
                c=max(1,int(round(W_/2.45))); mw=1.35
                for i in range(c):
                    x=u0+(i+.5)*W_/c-mw/2; h=g+rng.normal(0,.04)
                    if x<u0 or x+mw>u1+.01: continue
                    m.box(PF,x,y,-th,x+mw,h-.13,0,skip='b'); ashlar(m,sbox(x,y,x+mw,h-.13),[],seed+int(x*11+a*3),ch=(.2,.34),bl=(.28,.7)); m.box(PF,x-.05,h-.13,-th-.05,x+mw+.05,h,.05,tint=.92,bev=.015 if m.near else 0)
                    if m.near:
                        with m.push(T(x+mw,0,-th),RY(pi)): ashlar(m,sbox(0,y,mw,h-.13),[],seed+int(x*9)+6,ch=(.2,.34),bl=(.28,.7))
                        for u,r in((x,-pi/2),(x+mw,pi/2)):
                            with m.push(T(u,0,-th if r<0 else 0),RY(r)): ashlar(m,sbox(0,y,th,h-.13),[],seed+int(u*9)+5,ch=(.2,.34),bl=(.28,.6))
                if cor and a+sa<cor[1]:      # round arches on brackets carry the walk on this side [P: drawn on the face seen from the country]
                    with m.push(T(u0,0,0)): fort.machicoulis(m,PF,[(0,0),(W_,0)],w-3.6,w-1.25,w+.05,1.0,[max(1,int(round(W_/1.42)))],bw=.36,closed=False,seed=seed+4,foot=.05,slab=.14); m.quad('paving_flag',(0,w+.065,1.0),(W_,w+.065,1.0),(W_,w+.065,-.05),(0,w+.065,-.05))
        with m.push(wallframe(fi[0],fi[1],0)):      # town face, rougher
            f=face(Y,lambda u:gl,lambda w,g:w); m.poly(PF,f,0); blocks(m,PF,face(Y,lambda u:gy(u)-.3,lambda w,g:w),[],ch=(.16,.32),bl=(.2,.65),proud=(.008,.05),seed=seed+1,fine=True)
            if not cor:
                for a,b,w,g in P_:
                    u0,u1=sorted((Y(a),Y(b)))
                    if m.near: [m.box(PF,x-.14,w-.42,0,x+.14,w-.02,.42,skip='k') for x in np.arange(u0+.5,u1-.2,1.0)]
                    m.box('paving_flag',u0,w-.02,-.05,u1,w+.12,.50,skip='k',bev=.02 if m.near else 0)
        for i,(a,b,w,g) in enumerate(P_):      # the small upright faces where the walk steps, and both ends
            lw=P_[i-1][2] if i else gl; hw=P_[i+1][2] if i<len(P_)-1 else gl
            for u,low,sg in((a,lw,-1),(b,hw,1)):
                if low>=w: continue
                c=A+d*u; e=(c+nr*t/2,c-nr*t/2); e=e if (sg>0)==(hand<0) else e[::-1]
                with m.push(wallframe(e[0],e[1],0)): m.poly(PF,sbox(0,low,t,w),0); m.near and ashlar(m,sbox(0,max(low,gy(u)-.3),t,w),[],seed+int(a*3)+9)
def porta_san_niccolo(m):
    m.tint=np.array([1.09,.95,.90])      # the stone of this tower is browner than the palaces': ratio red to green 1.36 to 1.45 in two photographs of the sunlit front [P]
    front(m); side(m,-1); side(m,1); town(m); inside(m)
    u=lambda a,b:np.array(b,float)-a; g=np.array([712.,957.])
    # south: from the town end of the side wall up the hill to the line of the ring; the plate draws the top beside the tower at 17.0 and 18.9 m, then it goes down in steps [P, R XXIII]
    k=np.array([659.,997.])-g; e=g+k/np.hypot(*k)*45; A=np.array([X0+.05,ZT+.95]); B=local(*e); Ls=np.hypot(*(B-A)); q=A+(B-A)*.0
    gt=ground(*B); ge=lambda u:ground(*(A+(B-A)*u/Ls)); st=[0,4.6,9.2,13.8,18.4,23.0,28.0,33.0,38.0,Ls]; wk=[16.0,14.4,13.0,12.2,11.6]+[0]*4; pr=[]
    for i in range(len(st)-1): w=max(wk[i],ge((st[i]+st[i+1])/2)+9.1); pr.append((st[i],st[i+1],w,w+2.75))
    stretch(m,[A,B],pr,500,hand=1)
    k=np.array([735.,900.])-g; e=np.array([735.,900.]); A=np.array([X1-.05,-.4]); M=np.array([X1+5.2,-.4]); B=local(*e); Ln=5.25+np.hypot(*(B-M)); ga=lambda f:ground(*(M+(B-M)*f))
    stretch(m,[A,M],[(0,5.25,13.0,15.8)],600,cor=(0,5.25),hand=-1)
    n=6; h=[11.6,10.2]+[0]*4; L=np.hypot(*(B-M)); pr=[]
    for i in range(n): a,b=L*i/n,L*(i+1)/n; w=h[i] if h[i] else ga((i+.5)/n)+9.1; pr.append((a,b,w,w+2.65))
    stretch(m,[M,B],pr,700,hand=-1)
