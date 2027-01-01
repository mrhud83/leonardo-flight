"""City gates, one builder each. Porta San Niccolo after the measured plate of Rohault de Fleury (1873: both sides at full height, plan, cut through the wall) and photographs of the tower as it stands.
Local frame: +z country side (east), x to the right seen from there (north), y=0 the road in the passage. [P] plate or photograph, [V] Villani, [E] estimate"""
import sys; sys.path.insert(0,'/home/user/data/florence')
from lib import *; from arch import *
import fort
from patina import leafage,grow
SP='stone_pietraforte'; FE='iron'; RU='stone_rubble'; WP='wall_plaster_rose'; WD='wood_dark'
# place: middle of the tower body, turn so that +z looks out of the town; both from the outline on the map
import gate_table as GT
COURSES=(.27,.33,.25,.35); CS=1.20      # one bed of four courses; every wall of the circuit lies on the same beds (heights above sea level), so that pieces bond where they meet
HUNG=[]
def use(name):
    """take the numbers of one gate; everything below reads them"""
    from hgt import H
    g=dict(dict(lions=0,lunette=0,seed=1,roof=None,crown='f',arms=(),shut=0,letters=0,nb=9,HF=30,HS=32,HT=33,sills=(),town=(),HP=2,HG=2,cy=5,ys=5),**GT.G[name]); g['C0']=np.array(g['at'],float); g['ROT']=g['rot']; g['Y0']=g.get('y') or round(float(H(g['at'][0],-g['at'][1]))+.05,2)
    W,D=g['W'],g['D']; g['crown_']=g.pop('crown'); g['town_']=g.pop('town'); g['NAME']=name; g['DOOR']=(11.6,11.6); g.update(X0=-W/2,X1=W/2,ZF=D/2,ZT=-D/2,G=g,SEED=g['seed']*1000); g['DY']=g['ys']-10.76; g['ABS']=g['Y0']
    xw=(4.02,7.27,10.53) if name=='porta_san_niccolo' else tuple(W/2+u*min(3.3,W*.24) for u in(-1,0,1)); g['XW']=xw; g['tint']=tuple(.5*np.array(g['tint'])+.5*np.array((1.09,.95,.90))); globals().update(g); return g
def world(x,z): a=np.radians(ROT); return C0+[np.cos(a)*x+np.sin(a)*z,-np.sin(a)*x+np.cos(a)*z]
def local(X,Z): a=np.radians(ROT); d=np.array([X,Z],float)-C0; return np.array([np.cos(a)*d[0]-np.sin(a)*d[1],np.sin(a)*d[0]+np.cos(a)*d[1]])
def ground(x,z):
    from hgt import H; w=world(x,z); return float(H(w[0],-w[1]))-Y0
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
    """stone lion on its feet, 1.5 m long and 1.1 high, worn by two centuries of rain: great mane over chest and shoulders, heavy square head low in front, lean flanks, tail laid in a bow over the back [P in place, size and step; the form E]"""
    with m.push(T(x,y,z),RY(ry),S(s)):
        if not m.near: m.box(PF,-.16,.28,-.5,.16,.68,.35); m.box(PF,-.25,.42,.2,.25,1.06,.78); [m.box(PF,a-.07,0,b-.07,a+.07,.4,b+.07) for a in(-.13,.13) for b in(-.44,.34)]; return
        import sculpt as sc; c,b,sm=sc.cone,sc.ball,sc.smin
        def f(P):
            A=np.c_[np.abs(P[:,0]),P[:,1:]]; d,_=c(P,(0,.55,-.46),(0,.53,.10),.130,.150); q,_=c(P,(0,.53,.10),(0,.56,.34),.165,.205); d=sm(d,q,.08); d=sm(d,b(A,(.07,.50,-.47),(.10,.17,.17)),.05)
            for fx,fz,bz in((.135,.50,0),(-.135,.27,0)): q,_=c(P,(fx,.50,.33),(fx,.25,fz-.02),.100,.066); w,_=c(P,(fx,.25,fz-.02),(fx,.07,fz),.062,.060); d=sm(d,sm(q,w,.03),.05); d=sm(d,b(P,(fx,.055,fz+.08),(.085,.062,.125)),.03)
            for fx,kz,pz in((.12,-.36,-.56),(-.12,-.24,-.34)): q,_=c(P,(fx,.48,-.44),(fx*1.05,.29,kz),.135,.075); w,_=c(P,(fx*1.05,.29,kz),(fx,.16,pz),.064,.046); u,_=c(P,(fx,.16,pz),(fx,.05,pz+.05),.046,.048); d=sm(d,sm(sm(q,w,.03),u,.02),.05); d=sm(d,b(P,(fx,.05,pz+.11),(.075,.055,.12)),.03)
            # the head: broad skull, long square muzzle, chin, brow
            h=b(P,(0,.885,.60),(.150,.150,.165)); q,_=c(P,(0,.855,.70),(0,.835,.835),.092,.074); h=sm(h,q,.04); q,_=c(P,(0,.785,.70),(0,.765,.80),.070,.045); h=sm(h,q,.02); h=sm(h,b(P,(0,.890,.870),(.045,.030,.030)),.02); h=sm(h,b(A,(.075,.955,.700),(.050,.028,.040)),.02); h=np.maximum(h,-b(A,(.070,.915,.745),(.032,.020,.026))); q,_=c(A,(0,.800,.895),(.085,.790,.760),.013,.013); h=np.maximum(h,-q); h=sm(h,b(A,(.145,1.000,.540),(.046,.052,.032)),.02)
            # the mane: a wide ruff round the face, locks in rows falling to the chest and over the shoulders
            n=b(P,(0,.79,.42),(.300,.365,.245)); n=sm(n,b(P,(0,.55,.46),(.215,.270,.185)),.08); n=sm(n,b(P,(0,.74,.22),(.235,.260,.240)),.08); a=np.arctan2(P[:,0],P[:,1]-.80); rr=np.hypot(P[:,0],P[:,1]-.80); lock=np.sin(a*9+2.2*np.sin(rr*21+a*2))*.6+np.sin(a*19+3*np.sin(rr*17))*.25; row=np.sin((P[:,1]+.35*P[:,2])*31+1.6*np.sin(P[:,0]*17))
            n=n-.026*np.maximum(0,lock)*np.maximum(.35,row)+.014*np.maximum(0,-lock); n=np.maximum(n,-(b(P,(0,.870,.740),(.150,.165,.160)))); d=sm(d,n,.03); d=sm(d,h,.018)
            # the tail: up over the croup, along the flank, tuft at the end
            q,_=c(P,(0,.60,-.56),(.05,.40,-.72),.040,.034); w,_=c(P,(.05,.40,-.72),(.13,.22,-.60),.034,.032); u,_=c(P,(.13,.22,-.60),(.17,.16,-.44),.040,.070); d=sm(d,sm(sm(q,w,.02),u,.02),.025)
            return sm(np.minimum(d,sc.bx(P,(0,.012,.06),(.23,.02,.80),.01)),d,.01)+.005*np.sin(31*P[:,0]+3)*np.sin(27*P[:,1])*np.sin(29*P[:,2])+.0025*np.sin(83*P[:,0]+1)*np.sin(71*P[:,1])*np.sin(77*P[:,2])
        sc.nets(m,'trim_pietraforte__fig',f,(-.34,-.03,-.82),(.34,1.20,.96),.0125 if m.cine else .05,np.array([.80,.80,.80]))
def perch(m,x,s):
    with m.push(T(0,DY,0)): perch_(m,x,s)
def perch_(m,x,s):
    """a lion on two brackets, a small gabled roof of stone slabs on brackets over it [P]"""
    rng=np.random.default_rng(int(40+x))
    m.box(PF,x-.84,11.30,-.1,x+.84,11.50,.66,skip='k',bev=.02)
    for u in(-.55,.55):
        with m.push(T(x+u,10.62,0)): fort.wedge(m,PF,[(0,0),(.16,.0),(.22,.16),(.42,.28),(.46,.46),(.60,.54),(.60,.68),(0,.68)],.26,rng)
    walking_lion(m,x+s*.03,11.50,.33,ry=s*pi/2,s=.94); m.wear and m.drip(x-.84,x+.84,11.30,4.5,1.)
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
    o=p(unary_union([fort.SH.intersection(sbox(-9,-.05,9,9))]).buffer(0)) if False else p(fort.SH); m.extrude('trim_pietraforte',o.buffer(.05),0,z+.03); m.extrude('wall_plaster_white',o,z+.02,z+.09,tint=f(c),smooth=False)
    for i,(s,t) in enumerate(L): m.poly('wall_plaster_white',p(s.intersection(fort.SH)),z+.093+.003*i,f(t))
def leaves(m):
    """gate leaves of oak, in squares of cross battens with big nails, hung behind the narrow front arch and folded back against the side walls [P, R]"""
    h=cy-1.55; w=HP-.15; rng=np.random.default_rng(7); z1=ZF-1.15
    for s in(-1,1):
        with m.push(T(s*(HG-.34),0,z1),RY(-s*pi/2+s*.05)):
            x0,x1=(-w,0) if s>0 else(0,w); x0,x1=min(x0,x1),max(x0,x1); g=Polygon([(x0,.07),(x1,.07),(x1,h+(.95 if s>0 else 0)),(x0,h+(0 if s>0 else .95))]) if False else sbox(x0,.07,x1,h)
            m.box(WD,x0,.07,-.07,x1,h,.0,tint=.62)
            if not m.near: continue
            q=np.cumsum(rng.uniform(.8,1.2,13)); q=(q-q[0])/(q[-1]-q[0])
            for a,b in zip(q[:-1],q[1:]):
                for z_ in(0,-.07): m.extrude('wood_grey' if rng.random()<.25 else WD,sbox(x0+w*a+.004,.07+rng.uniform(0,.05),x0+w*b-.004,h),z_-.012 if z_ else 0,z_ if z_ else .014+rng.uniform(0,.008),back=True,tint=rng.uniform(.55,.95),smooth=False)
            nx,ny=6,15; xs=np.linspace(x0+.09,x1-.09,nx); ys=np.linspace(.18,h-.12,ny)
            for v in ys: m.box(WD,x0,v-.07,.014,x1,v+.07,.065,tint=rng.uniform(.6,.9),bev=.01 if m.cine else 0)
            for u in xs: m.box(WD,u-.065,.07,.014,u+.065,h,.060,tint=rng.uniform(.6,.9),bev=.01 if m.cine else 0)
            for v in ys:
                for u in xs:
                    with m.push(T(u,v,.065),RX(pi/2)): m.lathe(FE,[(.036,0),(.033,.012),(.016,.030),(0,.034)],8 if m.cine else 5)
            for v in(1.2,h*.49,h-1.2): m.box(FE,x0,v+.10,.066,x1,v+.19,.078)
    for s in(-1,1): m.lathe(PF,[(0,0),(.22,0),(.2,.18),(0,.18)],10) if False else None
def floor_(m,y,z0,z1,hx=None,hatch=None):
    """timber floor: cross beams, joists, boards"""
    hx=hx or HG
    rng=np.random.default_rng(int(y*7)); n=max(2,int(round((z1-z0)/1.6)))
    for i in range(n): z=z0+(z1-z0)*(i+.5)/n; m.box(WD,-hx-.1,y-.62,z-.16,hx+.1,y-.24,z+.16,skip='lr',tint=rng.uniform(.6,.9),bev=.02 if m.cine else 0)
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
    """plain parapet and flat merlons with a cap slab; some have lost the slab and their upper courses"""
    a,b=np.asarray(a,float),np.asarray(b,float); L=np.hypot(*(b-a)); rng=np.random.default_rng(seed)
    with m.push(wallframe(a,b,y)):
        f=sbox(0,0,L,base); m.poly(PF,f,0); m.poly(PF,f,-t,flip=True); m.quad(PF,(0,base,0),(L,base,0),(L,base,-t),(0,base,-t)); ashlar(m,f,[],seed); m.drip(0,L,base+.1,2.0,-.75)
        if m.near:
            with m.push(T(L,0,-t),RY(pi)): ashlar(m,f,[],seed+1); m.drip(0,L,base+.1,1.6,-.6)
        for x in xs: merlon(m,x,base,top+rng.normal(0,.025),w,t,seed+int(x*9),rng)
def merlon(m,x,base,top,w,t,sd,rng,hurt=.20):
    """one merlon on the line z=0 (outer face), thickness t inwards"""
    bad=rng.random()<hurt; k=top; cap=not bad; g=sbox(x,base,x+w,k-.14)
    if bad:      # the top broken away aslant, in steps of a course
        k=base+(top-base)*rng.uniform(.52,.85); n=max(2,int(w/.28)); u=np.linspace(0,1,n+1); h=np.round((rng.uniform(-.1,.45)*(u if rng.random()<.5 else 1-u)+rng.uniform(-.12,.12,n+1))/.16)*.16; q=[]
        for i in range(n): q+=[(x+w*u[i],k+h[i]-.14),(x+w*u[i+1],k+h[i]-.14)]
        g=Polygon([(x,base),(x+w,base)]+q[::-1]).buffer(0); g=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda q:q.area)
    m.extrude(PF,g,-t,0,back=True,smooth=False); ashlar(m,g,[],sd); ktop=min(c[1] for c in g.exterior.coords if c[1]>base+.1)
    if cap: m.box(PF,x-.06,k-.14,-t-.06,x+w+.06,k,.06,bev=.015 if m.near else 0,tint=.93)
    m.drip(x,x+w,k-.1,1.7,.9); m.drip(x,x+w,k,1.5,-.9)
    if m.near:
        with m.push(T(x+w,0,-t),RY(pi)): ashlar(m,sbox(0,base,w,ktop) if bad else sbox(0,base,w,k-.14),[],sd+3); m.drip(0,w,k-.1,1.7,.9); m.drip(0,w,k,1.5,-.8)
        for u,q in((x,-pi/2),(x+w,pi/2)):
            with m.push(T(u,0,-t if q<0 else 0),RY(q)): ashlar(m,sbox(0,base,t,ktop if bad else k-.14),[],sd+5+(q>0)); m.drip(0,t,k,1.2,-.7)
        if rng.random()<(.5 if bad else .16): leafage(m,x+w*rng.uniform(.2,.8),ktop if bad else k,-t*rng.uniform(.3,.7),rng.uniform(.10,.24),'grass',rng)
def xs_(L,n,w): return [i*(L-w)/(n-1) for i in range(n)]
def nmer(L,w=1.46,gap=1.25): return max(2,int(round((L+gap)/(w+gap))))
def front(m):
    """country side [P] for San Niccolo; the others follow it: narrow gate arch inside a great blind round arch, windows over it, crown on brackets [S]"""
    sn=NAME=='porta_san_niccolo'
    with m.push(wallframe((X0,ZF),(X1,ZF),0)):
        c=W/2; rng=np.random.default_rng(324+SEED); H=HF-.05; ops=[]; keep=[]; rise=1.35 if sn else HP*.36
        R=(HP*HP+rise**2)/(2*rise); yc=cy-R; a=np.arcsin(HP/R); gate=seg_arch(c,-.6,2*HP,cy+.6,rise,20); ops.append(dict(g=gate,depth=.95,back=None)); keep.append(gate); keep.append(ring(m,c,yc,R,.66,11+SEED,0,.045,pi/2-a,pi/2+a,key=.10))
        keep.append(ring(m,c,ys,HP,.98 if sn else .80,12+SEED,0,.07,key=.16)); tym=half(c,ys,HP-.01).difference(Polygon([(c+(R+.72)*np.sin(t),yc+(R+.72)*np.cos(t)) for t in np.linspace(-1.2*a,1.2*a,30)]+[(c-9,0),(c+9,0)]))
        if not shut:
            for x in(c-1.0,c+.80): g=rect(x,ys+1.66,.26,.36); ops.append(dict(g=g,depth=.6,back='interior')); keep.append(g.buffer(.03))      # slots over the gate for the chains of a drawbridge [P; the use E]
        for y in sills:
            for i,x in enumerate(XW): g,k=sh_window(m,x,y,int(y*10)+i+SEED); ops.append(dict(g=g,depth=.95,back=None)); keep+=k
        if lions:
            for s,x in((1,1.98),(-1,W-1.98)): perch(m,x,s); keep.append(Polygon([(x-1.55,13.42+DY),(x+1.55,13.42+DY),(x,14.75+DY)]))
        ya=sills[0]+1.9 if sills else 18
        sx=(2.40,5.64,8.90,12.16) if sn else [W/2+(i-(len(arms)-1)/2)*(XW[1]-XW[0]) for i in range(len(arms))]; ya=ya if sn else ys+HP+1.75
        for x,k in zip(sx,arms): kk=.66 if sn else .95; shield(m,x,ya,k,k=kk); keep.append(sbox(x-.63*kk,ya-.91*kk,x+.63*kk,ya+.84*kk)); m.box(PF,x-.70*kk,ya+.86*kk+.28,-.05,x+.70*kk,ya+.86*kk+.42,.20,skip='k'); m.drip(x-.3,x+.3,ya-.7*kk,2.6,.8)
        if letters: g=sbox(c-4.2,ya-2.05,c+4.2,ya-1.35); m.extrude('marble_aged',g,0,.05,tint=.8,smooth=False); keep.append(g.buffer(.02)); t=shapely.affinity.translate(fort.text_poly('FLORENTIA',.42),c,ya-1.7); m.poly('interior',shapely.affinity.translate(t,-(t.bounds[0]+t.bounds[2])/2+c,0),.052)      # lettering over the great arch [S]; the words E
        ho=_PL(ops,keep,rng,H) if m.near else []
        ops+=ho; wall(m,PF,sbox(0,-3,W,H),ops); K=keep+[o['g'].buffer(.02) for o in ho]
        ashlar(m,sbox(0,-.4,W,H).difference(half(c,ys,HP)),K,100+SEED); ashlar(m,tym.buffer(-.01),K,101+SEED,ch=(.22,.34),bl=(.3,.8))
        m.extrude(PF,sbox(-.05,H-.12,W+.05,HF),0,.08,smooth=False); m.drip(c-HP,c+HP,cy-.1,2.5,.5); m.drip(0,W,HF-.05,7.5,.8); m.drip(0,W,HF+.6,2.4,-.55)
        for i in range(nb+1): m.drip(max(0,i*W/nb-.3),min(W,i*W/nb+.3),HF-.02,rng.uniform(3,9),rng.uniform(.5,1.))
        for s in(0,1): m.drip(s*(W-.5),s*(W-.5)+.5,HF,11,.7)
        for (u,v,n) in((.3,W-.3,7),): grow(m,u,v,cy+HP,H-1,n,rng); grow(m,u,c-HP-.9,1,8,2,rng); grow(m,c+HP+.9,v,1,8,2,rng)
def _PL(ops,keep,rng,H):
    """scaffold holes that miss the openings and the cut stones"""
    o=[dict(g=g) for g in keep]; n=len(o); putlogs(rng,W,1.6,H-.6,o,pitch=2.5,row=1.9,size=.15,keep=.78); return o[n:]
OUT=1.32
def crown(m):
    """top of the tower: tall brackets with round arches and straight battlements, on the country side alone or carried round the flanks [P for San Niccolo; the others S, E]"""
    if crown_=='none': return
    o=OUT; f=crown_=='fs'; w=1.46; ns=max(3,int(round(D/(W/nb))))
    pts=[(X0,ZT),(X0,ZF),(X1,ZF),(X1,ZT)] if f else [(X0,ZF),(X1,ZF)]; fort.machicoulis(m,PF,pts,HF,HS,HT,o,[ns,nb,ns] if f else [nb],bw=.47,closed=False,seed=900+SEED,foot=.06)
    for s in((-1,1) if f else ()):      # flat ends of the crown towards the town
        with m.push(wallframe((X1,ZT),(X0,ZT),0)): x=(W,W+o) if s<0 else(-o,0); u=lambda v:W+v if s<0 else -v; m.poly(PF,Polygon([(u(0),HF),(u(o*.98),HS-.1),(u(o),HT),(u(0),HT)]).buffer(0),0)
    Z=HT+.04; L=W+(2*o if f else 0); m.sweep(PF,[(0,-.1),(.09,-.06),(.11,.05),(0,.10)],[(X0-(o if f else 0)-.05,HT,ZF+o),(X1+(o if f else 0)+.05,HT,ZF+o)]); xo=o if f else 0
    merlon_row(m,(X0-xo,ZF+o),(X1+xo,ZF+o),Z,.94,2.88,xs_(L,nmer(L),w),w,.62,910+SEED)
    ls=D+o; n=nmer(ls); xs=xs_(ls,n,w)
    merlon_row(m,(X0-xo,ZT),(X0-xo,ZF+o),Z,.94,2.88,xs[1:-1],1.35,.62,929+SEED); merlon_row(m,(X1+xo,ZF+o),(X1+xo,ZT),Z,.94,2.88,xs[1:-1],1.35,.62,931+SEED)
    merlon_row(m,(X1+xo,ZT),(X0-xo,ZT),Z,.94,2.88,xs_(L,nmer(L),w),w,.62,950+SEED)
    m.quad('paving_brick',(X0-xo,HT+.10,ZF+o-.02),(X1+xo,HT+.10,ZF+o-.02),(X1+xo,HT+.10,ZT),(X0-xo,HT+.10,ZT))
    if roof=='pyramid': hip(m,[(X0+.9,ZF-.2),(X1-.9,ZF-.2),(X1-.9,ZT+.9),(X0+.9,ZT+.9)],HT+1.5,4.2,over=.5); [m.prism(PF,[(x-.3,z+.3),(x+.3,z+.3),(x+.3,z-.3),(x-.3,z-.3)],HT,HT+1.5) for x in(X0+1.3,0,X1-1.3) for z in(ZF-.7,0,ZT+1.3)]
def side(m,s):
    """side walls: rough small stones, not meant to be seen; doors at the height of the wall walk, one walled up [P, photographs]"""
    a,b=((X0,ZT),(X0,ZF)) if s<0 else((X1,ZF),(X1,ZT)); rng=np.random.default_rng(60+s+SEED); f_=crown_=='f'; H=HT+.08 if f_ else HF if crown_=='fs' else HT; sn=NAME=='porta_san_niccolo'
    with m.push(wallframe(a,b,0)):
        ops=[]; keep=[]
        doors=(((1.45,10.9),(8.9,11.2)) if s<0 else((5.4,13.0),)) if sn else ((D*.5,DOOR[0 if s<0 else 1]),)
        for x,y in doors: g=round_arch(x,y,.95,2.15,10); ops.append(dict(g=g,depth=.7,back=WD,leaves=True)); keep+=[g,ring(m,x,y+1.675,.475,.34,int(x*9),0,.04)]; sl=sbox(x-.75,y-.16,x+.75,y); m.extrude(PF,sl,0,.10,smooth=False); keep.append(sl)
        if s<0 and sn: g=round_arch(5.3,9.4,1.5,3.1,14); ops.append(dict(g=g,depth=.10,back=PF)); keep+=[g,ring(m,5.3,11.75,.75,.40,77,0,.03)]; ashlar(m,g.buffer(-.02),[],78,z=-.10)
        elif sn: g=seg_arch(6.4,31.4,1.6,2.9,.35); ops.append(dict(g=g,depth=.14,back=PF)); keep.append(g)
        for y in((24.,34.5) if sn else [v+1.2 for v in sills]): g=rect(D*.48,y,.24,1.1); ops.append(dict(g=g,depth=.6,back='interior')); keep.append(g)
        if m.near: o=[dict(g=g) for g in keep]; n=len(o); putlogs(rng,D,1.8,H-1.2,o,pitch=2.6,row=1.75,size=.15,keep=.6); ops+=o[n:]; keep+=[q['g'].buffer(.02) for q in o[n:]]
        out=OUT; f=sbox(0,-3,D,H); qn=.62
        wall(m,PF,f,ops)
        if f_:
            z_=[(0,HF),(0,HT+.08),(-out if s>0 else out,HT+.08),(-out if s>0 else out,HS-.28)]; x_=(lambda u:D+u) if s<0 else (lambda u:u); wing=Polygon([(x_(p),q) for p,q in z_]).buffer(0); m.extrude(PF,wing,-.45,0,back=True,smooth=False); ashlar(m,wing,[],45+s+SEED)
        blocks(m,PF,sbox(qn,-.4,D-qn,H),keep,ch=(.15,.30),bl=(.18,.55),proud=(.008,.05),bevel=.02,seed=130+s+SEED,fine=True)
        for q in(0,1):      # quoins of cut stone at both corners, rubble between
            y=-.3; i=0
            while y<H-.3 and m.near: h=rng.uniform(.30,.50); w=.60; ashlar(m,sbox(0 if q==0 else D-w,y,w if q==0 else D,min(H,y+h)-.012),[],int(rng.integers(9999)),ch=(.3,.5),bl=(.6,.9)); y+=h; i+=1
        if crown_!='fs': m.extrude(PF,sbox(-.02 if s<0 else -out*f_,HT,D+(out*f_ if s<0 else .02),HT+.18),0,.07,smooth=False)
        m.drip(0,D,H-.1,8.,.75); m.drip(0,D,H+.4,2.6,-.6); [m.drip(u,u+rng.uniform(.3,.9),rng.uniform(.5,.95)*H,rng.uniform(4,9),.7) for u in rng.uniform(0,D-1,5)]; grow(m,.4,D-.4,3,H-2,9,rng)
def town(m):
    """town side: great arches one over another, open to the back, a painted field over the gate inside the lowest [P; for the others two arches, S]"""
    global STRINGS
    sn=NAME=='porta_san_niccolo'; STRINGS=(17.62,30.33) if sn else tuple(t[0]-.18 for t in town_[1:]); rng=np.random.default_rng(5+SEED)
    with m.push(wallframe((X1,ZT),(X0,ZT),0)):
        c=W/2; H=HT+.08; ops=[]; keep=[]
        for i,(y0,y1) in enumerate(town_):
            g=round_arch(c,y0,2*HG,y1+HG-y0,40); ops.append(dict(g=g,depth=.75,back=None)); keep+=[g,ring(m,c,y1,HG,(.84,.90,.90)[i],200+i+SEED,0,.05,key=.06 if i==0 else 0)]; m.drip(c-HG*.9,c+HG*.9,y1+.2,3.0,.4)
            if i: m.drip(c-HG,c+HG,y0,5.0,1.)
        yk=town_[0][1]+HG+.12; L=sbox(c-.32,yk,c+.32,yk+.80)
        m.extrude('trim_pietraforte',sbox(c-.34,yk-.03,c+.34,yk+.83),0,.10,smooth=False); m.poly('wall_plaster_white',shapely.affinity.translate(shapely.affinity.scale(fort.lily(),.55,.55,origin=(0,0)),c,yk+.40),.105,tint=(.62,.22,.17)); keep.append(L.buffer(.04))      # lily on the key stone [P]
        o=[dict(g=g) for g in keep]; n=len(o)
        if m.near: putlogs(rng,W,1.7,H-.9,o,pitch=2.6,row=1.9,size=.15,keep=.6); ops+=o[n:]; keep+=[q['g'].buffer(.02) for q in o[n:]]
        wall(m,PF,sbox(0,-3,W,H),ops); ashlar(m,sbox(0,-.4,W,H),keep,210+SEED)
        for y in STRINGS: m.sweep(PF,[(0,-.12),(.12,-.08),(.16,.02),(.16,.09),(0,.14)],[(-.06,y,0),(W+.06,y,0)]); m.drip(0,W,y-.1,4.0,.8)
        y=town_[0][1]
        for a,b in((-.06,c-HG),(c+HG,W+.06)): m.sweep(PF,[(0,-.12),(.11,-.08),(.15,.02),(.15,.08),(0,.12)],[(a,y,0),(b,y,0)]); m.drip(max(0,a),min(W,b),y-.1,3.5,.9)
        m.sweep(PF,[(0,-.1),(.09,-.06),(.11,.05),(0,.10)],[(-.05,HT,0),(W+.05,HT,0)]); m.drip(0,W,HT-.1,6.,.8); m.drip(0,W,HT+.5,2.2,-.6); grow(m,.3,c-HG-.9,2,H-2,4,rng); grow(m,c+HG+.9,W-.3,2,H-2,4,rng)
def inside(m):
    sn=NAME=='porta_san_niccolo'; zb=ZF-.95; z2=ZT+(5.1 if sn else D*.47); HI=HT-.12      # back of the front wall, the middle rib
    for s in(-1,1):      # inner faces of the side walls
        f=((-HG,zb),(-HG,ZT+.75)) if s<0 else((HG,ZT+.75),(HG,zb))
        with m.push(wallframe(f[0],f[1],0)): L=zb-ZT-.75; m.quad(PF,(0,-.6,0),(L,-.6,0),(L,HI,0),(0,HI,0)); y1=(STRINGS or (HI,))[0]; ashlar(m,sbox(0,-.3,L,y1-.5),[],300+s+SEED,ch=(.24,.36)); ashlar(m,sbox(0,y1-.3,L,HI-.1),[],310+s+SEED,ch=(.18,.32),bl=(.25,.7)) if y1<HI-2 else None; m.drip(0,L,y1*.9,6.,.5)
    with m.push(wallframe((HG,zb),(-HG,zb),0)):      # back of the front wall: field over the gate with the painting, windows above
        c=HG; rise=1.35 if sn else HP*.36; g=seg_arch(c,-.6,2*HP,cy+.6,rise,20); H=HI; hl=[]; kp=[g]
        for y in sills:
            for x in XW: u=W/2-x+HG; q=.3; A=np.linspace(0,pi/2,7); hl.append(Polygon([(u-.65,y),(u+.65,y)]+[(u+.65-q+q*np.cos(t),y+2.05-q+q*np.sin(t)) for t in A]+[(u-.65+q-q*np.sin(t),y+2.05-q+q*np.cos(t)) for t in A]))
        m.poly(PF,sbox(0,-.6,2*HG,H).difference(unary_union([g]+hl)),0); R=(HP*HP+rise**2)/(2*rise); a=np.arcsin(HP/R); kp+=[ring(m,c,cy-R,R,.60,61+SEED,0,.04,pi/2-a,pi/2+a)]+[ring(m,(h.bounds[0]+h.bounds[2])/2,h.bounds[3]+.25,.66,.55,62+i+SEED,0,.04) for i,h in enumerate(hl)]
        y1=town_[0][1]; lun=half(c,y1,HG-.16).difference(kp[1].buffer(.06)).intersection(sbox(0,y1-.35,2*HG,y1+5)); kp+=hl+([lun.buffer(.06)] if lunette else [])
        ashlar(m,sbox(0,-.3,2*HG,H-.1),kp,320+SEED); lunette and fresco(m,lun,c)
    # the middle rib that carries the floors [P, plan and photographs]
    Q=list(STRINGS)+[HI-.1 if not sn else 43.1]
    for i,(y0,y1) in enumerate(town_):
        lo,hi=(y1-1.85 if i==0 else STRINGS[i-1]-.3),Q[i]-.6
        g=sbox(-HG,lo,HG,hi).difference(half(0,y1,HG-.45).union(sbox(-HG+.45,lo-1,HG-.45,y1+.01)))
        for p in(g.geoms if hasattr(g,'geoms') else [g]): m.extrude(PF,p,z2,z2+.9,back=True,smooth=True)
        ring(m,0,y1,HG-.45,.55,int(y0)+SEED,z2+.9,.03)
        with m.push(T(0,0,z2),RY(pi)): ring(m,0,y1,HG-.45,.55,int(y0)+1+SEED,0,.03)
    for y in STRINGS: floor_(m,y,ZT+.75,z2); floor_(m,y,z2+.9,zb)
    for p,q in((ZT+.55,z2),(z2+.9,zb)): floor_(m,HI+.1,p,q)
    if sn:
        for y,r in((17.62,12.1),(30.33,12.6)): stair(m,y,r,zb-1.16)
    leaves(m)
    if m.near: m.pane=None; street(m)
def fresco(m,lun,c):
    with m.push(T(0,town_[0][1]-11.05,0)): fresco_(m,shapely.affinity.translate(lun,0,11.05-town_[0][1]),c)
def fresco_(m,lun,c):
    """Virgin and Child with two angels, worn fresco of the 1300s [P in subject and place; hand and colours E]"""
    m.poly('wall_plaster_white',lun,.02,tint=(.50,.53,.62)); m.extrude('wall_plaster_white',lun.difference(lun.buffer(-.16)),.02,.032,tint=(.72,.34,.24),smooth=False); m.extrude('wall_plaster_white',lun.buffer(-.16).difference(lun.buffer(-.21)),.02,.030,tint=(1.0,.86,.55),smooth=False)
    if not m.near: return
    W_='wall_plaster_white'; in_=lun.buffer(-.21); el=lambda x,y,a,b,t=0:shapely.affinity.rotate(shapely.affinity.scale(circle(x,y,1,40),a,b),t)
    for i,(g,t) in enumerate(((el(c,12.95,1.18,1.95),(1.02,.80,.42)),(el(c,12.95,1.10,1.87),(.62,.30,.22)),(el(c,12.95,1.02,1.79),(.88,.72,.44)))): m.poly(W_,g.intersection(in_),.024+.002*i,tint=t)      # an almond of light round her, as drawn
    for k in range(28): a=k*2*pi/28; m.poly(W_,Polygon([(c+.62*np.cos(a-.02),12.95+1.1*np.sin(a-.02)),(c+.99*np.cos(a),12.95+1.74*np.sin(a)),(c+.62*np.cos(a+.02),12.95+1.1*np.sin(a+.02))]).intersection(in_),.0295,tint=(.66,.36,.22))
    cf=carved_figure
    cf(m,'madonna_rosa',c,11.15,.04,2.75,W_,tint=np.array([.24,.28,.46]),flat=.02,mat2=W_,cut=2200)
    for s in(-1,1): cf(m,'angel_fly',c+s*2.35,11.15,.04,2.3,W_,ry=-s*.3,tint=np.array([.92,.56,.44]) if s<0 else np.array([.70,.66,.42]),flat=.02,mir=s>0,mat2=W_,cut=2200)
    import lib
    for n,x,y,h,q,mr in(('madonna_rosa',c,11.15,2.75,0,1),('angel_fly',c-2.35,11.15,2.3,.3,1),('angel_fly',c+2.35,11.15,2.3,-.3,-1)):      # faces in flesh colour, gilt haloes behind
        D=lib._ST.get(n); V=D['nV0'] if D is not None else None
        if V is None: continue
        t=V[:,1].max() if n!='angel_fly' else None; J=V[(np.abs(V[:,0])<.25)&(V[:,2]>-.15)]; t=J[:,1].max(); q_=J[J[:,1]>t-.22]; p=np.array([q_[:,0].mean()*mr,t-.13,q_[:,2].mean()])*h/1.8; hx=x+p[0]*np.cos(q)+p[2]*np.sin(q); hy=y+p[1]
        m.poly(W_,circle(hx,hy+.02,.17*h/1.8,20).intersection(in_),.0315,tint=(1.0,.80,.40)); m.poly(W_,el(hx,hy,.062*h/1.8,.088*h/1.8),.064,tint=(.92,.66,.50))
PLAN=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]])      # paper lying on the ground: x right, y towards the town
def street(m):
    """worn flagstones through the gate with two wheel tracks, running out ragged on both sides into the earth of the road [E]"""
    rng=np.random.default_rng(77+SEED); n=9; w=HG-.02; u=np.linspace(-w,w,n); e=lambda k:[(x,k*(1.0+rng.uniform(0,1.9)*(1-.55*(abs(x)/w)))) for x in u]
    a=[(x,-ZF-d) for x,d in e(1)]; b=[(x,-ZT+d) for x,d in e(1)]; g=Polygon(a+b[::-1]).buffer(0)
    with m.push(PLAN): m.poly('paving_flag',g,-.02); blocks(m,'paving_flag',g,[],ch=(.38,.62),bl=(.5,1.1),proud=(-.005,.035),seed=33+SEED)
def ss_(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def road(m,L=34.,half=2.4,town=14.):
    """the road before the gate: trodden earth a little higher than the meadow, two ruts where the wheels go, stones pressed into the first metres, worn verges [E; width 4 to 5 m, S]"""
    if not m.near: return
    from scipy.ndimage import map_coordinates as mc
    rng=np.random.default_rng(55+SEED); wob=lambda z:(.5*np.sin(np.asarray(z)/9.+SEED)+.25*np.sin(np.asarray(z)/3.7+2*SEED))*np.clip((np.abs(z)-D/2)/6,0,1); cs=.16 if m.cine else .8; xs=np.linspace(-half-1.5,half+1.5,int((2*half+3)/cs)+1)
    for side_ in(1,-1):
        Ls=L if side_>0 else town; Z_=side_*np.arange(D/2+.6,D/2+Ls,cs*1.6); X_,Z2=np.meshgrid(xs,Z_,indexing='ij'); ks=np.linspace(0,len(xs)-1,7); kz=np.linspace(0,len(Z_)-1,max(3,int(Ls/3)))
        C_=np.array([[ground(np.interp(i,range(len(xs)),xs)+wob(Z_[int(j)]),Z_[int(j)]) for j in kz] for i in ks]); G0=mc(C_,np.meshgrid(np.arange(len(xs))/(len(xs)-1)*6,np.arange(len(Z_))/(len(Z_)-1)*(len(kz)-1),indexing='ij'),order=1,mode='nearest')
        q=np.c_[X_.ravel(),np.zeros(X_.size),Z2.ravel()]; V_=lambda f,s,k=(1,1,1):vnoise(q*k,f,s).reshape(X_.shape)
        w_=half*(1+.44*(V_(1/3.1,5)-.5)+.20*(V_(1/.8,6)-.5)); body=1-ss_(.80,1.25,np.abs(X_)/w_); r=.055*(V_(1/.45,7)-.5)+.03*(V_(1/.13,8)-.5)
        ru=sum(np.exp(-((X_-s*.74-.12*np.sin(Z2/5+s))/.13)**2) for s in(-1,1))*(.45+.7*V_(1/2.3,9,(0,0,1))); hoof=np.exp(-(X_/.34)**2)*.03; gate=np.clip((np.abs(Z2)-D/2)/3,0,1)
        Y=G0*gate+np.maximum(G0,-.05)*(1-gate)+body*(.085-.085*ru-hoof+r)-(1-body)*.10
        dark=np.clip(ru,0,1)[...,None]; pale=(ss_(.45,.65,V_(1/.9,12))*(1-dark[...,0]))[...,None]; t=np.ones(X_.shape+(3,))*np.array([.52,.60,.74])*(1-.28*dark)*(.82+.36*V_(1/1.7,10))[...,None]*(1+.16*pale)
        gridv(m,'earth__road',np.stack([X_+wob(Z2),Y,Z2],-1),t)
        for _ in range(int((260 if m.cine else 18)*Ls/34)):      # stones trodden into the road and lying along its edge
            z=side_*(D/2+.8+(Ls-1.5)*rng.random()**1.8); mid=rng.random()<.5; x=rng.normal(0,half*.5) if mid else rng.choice((-1,1))*half*rng.uniform(.8,1.35); R=rng.uniform(.03,.11)*(1 if rng.random()<.9 else 1.9); X=x+float(wob(z)); pebble(m,X,ground(X,z)+(.06 if abs(x)<half*.8 else 0),z,R,rng)
        for _ in range(int((420 if m.cine else 26)*Ls/34)):      # the verge: tufts that the cattle left
            z=side_*(D/2+rng.uniform(.5,Ls-.5)); X=rng.choice((-1,1))*half*rng.uniform(.95,1.75)+float(wob(z)); leafage(m,X,ground(X,z)-.02,z,rng.uniform(.06,.17),'grass',rng)
    for s in(-1,1):      # weeds at the foot of the gate
        for _ in range(26 if m.cine else 5): leafage(m,s*rng.uniform(HP+.3,W/2),ground(s*W*.3,ZF+.1)-.02,ZF+rng.uniform(.02,.22),rng.uniform(.10,.3),'grass',rng)
def gridv(m,mat,V,t):
    """a sheet of points lying open to the sky, with a colour for each"""
    a,b=V.shape[:2]; I=np.arange(a*b).reshape(a,b); q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; P=V.reshape(-1,3); up=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])[:,1]; F=F if up.mean()>0 else F[:,::-1]
    N=np.cross(np.gradient(V,axis=1),np.gradient(V,axis=0)); N*=np.sign(N[...,1:2]+1e-12); m.add(mat,P,F,N=N.reshape(-1,3),UV=P[:,[0,2]],tint=t.reshape(-1,3))
def pebble(m,x,y,z,r,rng):
    n=7 if m.cine else 5; a=np.linspace(0,2*pi,n,endpoint=False); k=rng.uniform(.75,1.25,n); o=np.array([x,y,z]); A=np.c_[np.cos(a)*r*k,np.full(n,-r*.25),np.sin(a)*r*k*.8]; B=np.c_[np.cos(a)*r*k*.72,r*.42*rng.uniform(.8,1.2,n),np.sin(a)*r*k*.58]; P=np.vstack([A,B,[[0,r*.52,0]]])+o; F=[]
    for i in range(n): j=(i+1)%n; F+=[[i,n+j,j],[i,n+i,n+j],[n+i,2*n,n+j]]
    m.add('trim_pietraforte',P,F,N=P-(o-[0,r*.4,0]),UV=P[:,[0,2]],tint=rng.uniform(.6,1.15)*np.array([1,.98,.95]))
def dam(m,z0=9.3,wd=17.5,half=3.1,deep=3.2):
    """low side walls of the crossing over the ditch: 9.3 m before the wall, 17.5 m wide on the south and 20.4 m on the north [V]; form of the crossing E"""
    a,b=ZF+z0-1.0,ZF+z0+wd+1.0; rng=np.random.default_rng(66+SEED); n=6; zz=np.linspace(a,b,n+1)
    for s in(-1,1):
        x0=s*half-.22; x1=s*half+.22
        for p,q in zip(zz[:-1],zz[1:]):
            h=ground(0,(p+q)/2)+.62+rng.normal(0,.02)
            for A,B in(((x1,q),(x1,p)),((x0,p),(x0,q))):
                with m.push(wallframe(A,B,0)): f=sbox(0,h-deep-.6,q-p,h); m.poly(PF,f,0); ashlar(m,f,[],int(40+p+SEED),ch=(.2,.36),bl=(.3,.8)); m.drip(0,q-p,h,1.6,-.6)
            m.box('trim_pietraforte',x0-.05,h-.02,p+.005,x1+.05,h+.13,q-.005,tint=rng.uniform(.8,1.05),bev=.02)
        for z in(a,b): m.box(PF,s*half-.30,ground(0,z)-deep,z-.30,s*half+.30,ground(0,z)+1.05,z+.30,bev=.02)
def beds(lo=-12.,hi=70.):
    """heights of the common beds in the frame of the gate that is being built"""
    k=np.arange(np.floor((ABS+lo)/CS),np.ceil((ABS+hi)/CS)); return np.sort(np.concatenate([k*CS+v for v in np.r_[0,np.cumsum(COURSES[:-1])]]))-ABS
def teeth(x,y0,y1,B,base,d=.22):
    """boxes of every other course that reach d beyond the end of a wall at x, to bond with the next piece. base: height of the frame above the common beds"""
    out=[]
    for p,q in zip(B[:-1],B[1:]):
        i=int(np.searchsorted(np.r_[0,np.cumsum(COURSES[:-1])]-.02,(p+base)%CS if (p+base)%CS<CS-.01 else 0,side='right'))-1
        if i%2==1 and p>=y0-.01 and q<=y1+.01: out.append(sbox(x,p,x+d,q))
    return unary_union(out)
def level(x,z): return float(np.round((ground(x,z)+ABS)/CS)*CS-ABS)
def stretch(m,pts,top,seed,cor=None,t=1.75,hand=1,bond=True,arch=True,fixed=None,endd=None):
    """town wall along local points from the tower outward; it starts at walk height `top` and steps down course by course to the height of the common wall (walk 9.1, battlements 11.65 above the foot).
    hand=1: country on the right when walking away from the tower. cor: length with the walk on arches on the country side [P]. bond: the far end is toothed for the next piece. arch: the walk is widened on arches inside [V, south bank]"""
    m.tint=np.array([1.09,.95,.90]); p=np.array(pts,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; rng=np.random.default_rng(seed); legs=list(zip(p[:-1],p[1:],s[:-1],s[1:])); th=.6; cell=2.4; wk=top; k0=0
    un=lambda v:np.asarray(v,float)/np.hypot(*v); dd=[un(b-a) for a,b,_,_ in legs]; nn=[np.array([d[1],-d[0]])*hand for d in dd]; ne=None if endd is None else np.array([un(endd)[1],-un(endd)[0]])*hand
    mit=lambda n1,n2: n1 if n2 is None else (n1+n2)/(1+n1@n2)      # at a bend both faces run to the line that halves the angle: no slit outside, no overlap inside
    for k,(A,B,sa,sb) in enumerate(legs):
        oa=mit(nn[k],nn[k-1] if k else None)*t/2; ob=(mit(nn[k],nn[k+1]) if k<len(legs)-1 else nn[k] if ne is None else ne)*t/2      # the last one meets the square end of the common wall
        L=sb-sa; d=(B-A)/L; nr=np.array([d[1],-d[0]])*hand; n_=[ground(*(A+d*L*i/24)) for i in range(25)]; gy=lambda u:float(np.interp(u,np.linspace(0,L,25),n_)); gl=min(n_)-1.6; last=k==len(legs)-1
        fo=(B+ob,A+oa) if hand>0 else(A+oa,B+ob); fi=(A-oa,B-ob) if hand>0 else(B-ob,A-oa); so,si=(float(np.hypot(*(q[1]-q[0])))/L for q in(fo,fi)); X=(lambda u:L-u) if hand>0 else(lambda u:u); Y=lambda u:L-X(u)
        nc=max(1,int(round(L/cell))); cw=L/nc; Q=[]
        for i in range(nc):
            c=(i+.5)*cw; lv=level(*(A+d*c))+9.1; w=fixed if fixed else max(lv,wk-(1.2 if k0>0 else 0)); w=lv if abs(w-lv)<1.0 and not fixed else w; wk=w; k0+=1
            if Q and abs(Q[-1][2]-w)<.01: Q[-1][1]=(i+1)*cw
            else: Q.append([i*cw,(i+1)*cw,w])
        face=lambda f,lo,up: Polygon([(f(u),lo(u)) for u in np.linspace(0,L,25)]+[q for a,b,w in Q[::-1] for q in((f(b),w+up),(f(a),w+up))]).buffer(0); B_=beds()
        def toothed(g,lo):      # courses of uneven number stand out at the right end and stand back at the left: the next piece answers
            if not(bond and last): return g
            T_=teeth(X(L),lo,Q[-1][2]+1.0,B_,ABS); return unary_union([g,T_]).buffer(.0005).buffer(-.0005) if hand<0 else g.difference(T_.buffer(.001))
        with m.push(wallframe(fo[0],fo[1],0),S(so,1,1)):      # country face
            m.courses=B_; f=toothed(face(X,lambda u:gl,1.0),gl); o=[]; tops=face(X,lambda u:gy(u)+1.5,-.9).buffer(-.3)
            if m.near: putlogs(rng,L,min(n_)+1.5,max(q[2] for q in Q)-.8,o,pitch=2.5,row=1.85,size=.15,keep=.75); o=[q for q in o if tops.contains(q['g'])]
            wall(m,PF,f,o); ashlar(m,toothed(face(X,lambda u:gy(u)-.35,1.0),gy(L)-.35),[q['g'].buffer(.02) for q in o],seed+k,ch=(.20,.36),bl=(.28,.9),proud=(.008,.05)); m.courses=None
            for _ in range(int(L*.9)): u=rng.uniform(0,L-.8); w=min(Q,key=lambda q:abs((q[0]+q[1])/2-X(u)))[2]; m.drip(u,u+rng.uniform(.25,.9),w+.95-rng.random()**2*6,rng.uniform(2,6),rng.uniform(.45,.95))
            grow(m,.5,L-.5,min(n_)+1,min(q[2] for q in Q),int(L*.45),rng)
            for a,b,w in Q:
                u0,u1=sorted((X(a),X(b))); y=w+1.0; W_=u1-u0
                m.poly(PF,sbox(u0,w,u1,y),-th,flip=True); m.quad(PF,(u0,y,0),(u1,y,0),(u1,y,-th),(u0,y,-th)); m.quad(PF,(u0,w,-th),(u0,w,0),(u0,y,0),(u0,y,-th)); m.quad(PF,(u1,w,0),(u1,w,-th),(u1,y,-th),(u1,y,0)); m.quad('paving_flag',(u0,w,-th),(u1,w,-th),(u1,w,-t),(u0,w,-t)); m.drip(u0,u1,y,2.6,-.6)
                if m.near:
                    with m.push(T(u1,0,-th),RY(pi)): ashlar(m,sbox(0,w,W_,y),[],seed+int(a*3)+21,ch=(.2,.34),bl=(.28,.7)); m.drip(0,W_,y,1.2,-.6)
                for i in range(int(round(W_/cw))): merlon(m,u0+(i+.5)*cw-.675,y,w+2.55+rng.normal(0,.04),1.35,th,seed+int((u0+i*cw)*11),rng,.16)
                if cor and a+sa<cor:      # round arches on brackets carry the walk on this side [P: drawn on the face seen from the country]
                    with m.push(T(u0,0,0)): fort.machicoulis(m,PF,[(0,0),(W_,0)],w-3.6,w-1.25,w+.05,1.0,[max(1,int(round(W_/1.42)))],bw=.36,closed=False,seed=seed+4,foot=.05,slab=.14); m.quad('paving_flag',(0,w+.065,1.0),(W_,w+.065,1.0),(W_,w+.065,-.05),(0,w+.065,-.05)); m.drip(0,W_,w-3.5,4,.9)
        with m.push(wallframe(fi[0],fi[1],0),S(si,1,1)):      # town face, rougher
            m.poly(PF,face(Y,lambda u:gl,0.),0); blocks(m,PF,face(Y,lambda u:gy(u)-.35,0.),[],ch=(.16,.32),bl=(.2,.65),proud=(.008,.05),seed=seed+1+k,fine=True); [m.drip(u,u+rng.uniform(.3,1),Q[0][2]-rng.uniform(0,2),4,.6) for u in rng.uniform(0,L-1,int(L*.4))]; grow(m,.4,L-.4,min(n_)+.6,min(q[2] for q in Q)-.5,int(L*.3),rng)
            for a,b,w in (Q if not cor else ()):
                u0,u1=sorted((Y(a),Y(b)))
                if arch: inner_arches(m,u0,u1,w,lambda v:gy(Y(v)),seed+int(a*7))
                else:
                    if m.near: [m.box(PF,x-.14,w-.42,0,x+.14,w-.02,.42,skip='k') for x in np.arange(u0+.5,u1-.2,1.0)]
                    m.box('paving_flag',u0,w-.02,-.05,u1,w+.12,.50,skip='k',bev=.02 if m.near else 0)
        for i,(a,b,w) in enumerate(Q):      # the small upright faces where the walk steps, and both ends
            lw=Q[i-1][2] if i else gl; hw=Q[i+1][2] if i<len(Q)-1 else gl
            for u,low,sg in((a,lw,-1),(b,hw,1)):
                if low>=w: continue
                c=A+d*u; e=(c+nr*t/2,c-nr*t/2); e=e if (sg>0)==(hand<0) else e[::-1]
                with m.push(wallframe(e[0],e[1],0)): m.poly(PF,sbox(0,low,t,w),0); m.near and low>gl and ashlar(m,sbox(0,low,t,w),[],seed+int(a*3)+9)
def inner_arches(m,u0,u1,w,gy,seed,out=.85):
    """blind round arches on piers along the town side; they carry the widened walk [V]"""
    W_=u1-u0; n=max(1,int(round(W_/4.0))); p=W_/n; g0=min(gy(u0),gy(u1),gy((u0+u1)/2))-1.2; f=sbox(u0,g0,u1,w); A=[round_arch(u0+(i+.5)*p,g0-.5,max(.8,p-1.0),w-.75-g0+.5,12 if m.cine else 7) for i in range(n)]; f=f.difference(unary_union(A))
    m.extrude(PF,f,0,out,back=False,smooth=False); blocks(m,PF,f.intersection(sbox(u0,g0+.9,u1,w)),[],z=out,ch=(.18,.34),bl=(.25,.75),proud=(.008,.045),seed=seed,fine=True); m.box('paving_flag',u0,w,-.05,u1,w+.10,out+.06,skip='k',bev=.02 if m.near else 0); m.drip(u0,u1,w-.05,2.5,.7,z=out)
def seg_d(p,a,b): d=b-a; t=np.clip((p-a)@d/(d@d),0,1); return np.hypot(*(a+d*t-p))
def along(sg,dist):
    """points of the ring from this gate onwards (sg=1) or back (-1), dist metres, in the frame of the gate"""
    R=[np.array(q,float) for q in GT.RING]; n=len(R); k=min(range(n),key=lambda i:np.hypot(*(R[i]-C0))); best=min(range(n),key=lambda i:seg_d(C0,R[i],R[(i+1)%n])); i=k+sg if np.hypot(*(R[k]-C0))<9 else best+1 if sg>0 else best; a_,b_=R[best],R[(best+1)%n]; d_=b_-a_; at=a_+d_*np.clip((C0-a_)@d_/(d_@d_),0,1); P=[at]; left=dist      # counted from the foot on the ring, as walls.js does
    while left>.5: q=R[i%n]; L=np.hypot(*(q-at)); s=min(L,left); at=at+(q-at)/L*s; P.append(at); left-=s; i+=sg
    return [local(*q) for q in P]
def south(): return 100<C0[1] and C0[0]<860
def walls(m,top=(16.0,16.0)):
    """the town wall on both sides, from the tower to where the common wall takes over"""
    for i,sg in enumerate((-1,1)):
        Q=along(sg,own[i]); x=X0 if Q[1][0]<0 else X1; f=np.clip(x/Q[1][0],0,1); A=np.array([x*.99,np.clip(Q[1][1]*f,ZT+1,ZF-1)]); stretch(m,[A]+Q[1:],top[i],500+i*200+SEED,t=1.75 if south() else 2.04,hand=1 if x<0 else -1,arch=south(),endd=Q[-1]-Q[-2])
def tall(m):
    m.tint=np.array(tint); front(m); crown(m); side(m,-1); side(m,1); town(m); inside(m)
    if NAME=='porta_san_niccolo':      # the plate: to the north a straight piece with the walk on arches outside; to the south the wall comes in at the town end of the flank
        M=np.array([X1+5.2,-.4]); n_=along(1,own[1]); s_=along(-1,own[0]); stretch(m,[np.array([X1-.05,-.4]),M],13.0,600,cor=5.3,hand=-1,bond=False,fixed=13.0); stretch(m,[M]+n_[1:-1]+[n_[-1]],11.8,700,hand=-1,endd=n_[-1]-n_[-2]); stretch(m,[np.array([X0+.05,ZT+.95])]+s_[1:],16.0,500,endd=s_[-1]-s_[-2])
    else: walls(m,(13.0,13.0) if NAME=='porta_san_frediano' else (16.0,16.0))
    if roof=='tile': tile_top(m)
    if not shut: road(m); dam(m,wd=17.5 if south() else 20.4)
def face(m,a,b,H,ops=(),keep=(),seed=0,rough=False,lo=-3,drip=True,holes=True):
    """one side of a small building: wall, stones, scaffold holes, runs of rain"""
    L=np.hypot(b[0]-a[0],b[1]-a[1]); rng=np.random.default_rng(seed+SEED); ops=list(ops); keep=list(keep)+[o['g'] for o in ops]
    with m.push(wallframe(a,b,0)):
        if m.near and holes: o=[dict(g=g) for g in keep]; n=len(o); putlogs(rng,L,1.7,H-.8,o,pitch=2.4,row=1.8,size=.15,keep=.7); ops+=o[n:]; keep+=[q['g'].buffer(.02) for q in o[n:]]
        wall(m,PF,sbox(0,lo,L,H),ops); ashlar(m,sbox(0,-.4,L,H),keep,seed+SEED,**(dict(ch=(.16,.30),bl=(.2,.6)) if rough else {})); drip and m.drip(0,L,H-.05,min(7,H*.5),.75); m.drip(0,L,H+.3,2.0,-.6); grow(m,.3,L-.3,1,H-.5,max(1,int(L*H/35)),rng)
def crest(m,P,y,w=1.3,base=.95,top=2.5,t=.5,closed=True,sides=None):
    """battlements round a plan, outside to the right of travel"""
    n=len(P)
    for i in (range(n if closed else n-1) if sides is None else sides): a,b=np.array(P[i],float),np.array(P[(i+1)%n],float); L=np.hypot(*(b-a)); xs=xs_(L,nmer(L,w,1.05),w); merlon_row(m,a,b,y,base,top,xs if i%2==0 or n!=4 else xs[1:-1],w,t,940+i*7+SEED)
def box_(): return [(X0,ZF),(X1,ZF),(X1,ZT),(X0,ZT)]
def through(m,half_,ys,h,seed,blind=None,key=.06,bd=0.):
    """an arched passage through a block, same width from front to back; blind: (half width, spring, depth) of a greater arch before it"""
    g=half_arch(W/2,ys,half_); o=[dict(g=g,depth=D,back=None)]; out=[dict(g=g,depth=.02,back=None)]
    if not blind: return o,[lambda:ring(m,W/2,ys,half_,.58,seed,0,.05,key=key)],out
    R,yb,d=blind; G_=half_arch(W/2,yb,R)
    def inner():
        r=ring(m,W/2,yb,R,.62,seed+1,0,.06,key=.10)
        with m.push(T(0,0,-d)): o2=[dict(g=g,depth=D-d-bd,back=None)]; wall(m,PF,G_,o2); q=ring(m,W/2,ys,half_,.55,seed,0,.05,key=key); ashlar(m,G_.buffer(-.02),[g,q],seed+2,ch=(.22,.34),bl=(.3,.8))
        return r
    return [dict(g=G_,depth=d,back=None)],[inner],out
def half_arch(x,ys,r): return Polygon([(x+r,-.6)]+[(x+r*np.cos(t),ys+r*np.sin(t)) for t in np.linspace(0,pi,26)]+[(x-r,-.6)])
def san_miniato(m):
    """a plain arch through the wall, no tower: a row of little corbel arches over it with a battlemented box, about 12 m in all [S: plate and photographs; the older state with battlements chosen for 1505]"""
    global ZF,ZT,D
    D=2.6; ZF,ZT=1.3,-1.3; m.tint=np.array(tint); H=8.2; P=box_(); o,k,bk=through(m,HP,3.5,0,71)
    with m.push(wallframe(P[0],P[1],0)): kp=[f() for f in k]; rel=sbox(W/2-.45,6.35,W/2+.45,7.35); m.extrude('trim_pietraforte',rel.buffer(.07),0,.07,smooth=False); kp.append(rel.buffer(.09)); shield(m,W/2,6.88,0,z=.06,k=.62)
    face(m,P[0],P[1],H,o,kp,11); face(m,P[1],P[2],H,(),(),12,True); face(m,P[3],P[0],H,(),(),13,True)
    with m.push(wallframe(P[2],P[3],0)): kb=ring(m,W/2,3.5,HP,.55,75,0,.04,key=.05)
    face(m,P[2],P[3],H,bk,[kb],14,True); q=.62
    fort.machicoulis(m,PF,[P[0],P[1]],H,H+1.15,H+1.75,q,[8],bw=.28,closed=False,seed=15+SEED,foot=.05); z=H+1.75
    for s in(0,1):
        with m.push(wallframe((X1,ZF+q),P[1]) if s else wallframe(P[0],(X0,ZF+q))): m.poly(PF,Polygon([(0,H),(q,H+1.1),(q,z),(0,z)]) if not s else Polygon([(q,H),(q,z),(0,z),(0,H+1.1)]),0)
    face(m,P[1],P[2],z,(),(),16,True,lo=H,drip=False,holes=False); face(m,P[3],P[0],z,(),(),17,True,lo=H,drip=False,holes=False); face(m,P[2],P[3],z,(),(),18,True,lo=H,drip=False,holes=False)
    B=[(X0,ZF+q),(X1,ZF+q),(X1,ZT),(X0,ZT)]; m.quad('paving_brick',(X0,z+.02,ZF+q),(X1,z+.02,ZF+q),(X1,z+.02,ZT),(X0,z+.02,ZT)); crest(m,B,z,w=.95,base=.8,top=2.05,t=.42)
    leaves(m); walls(m,(0,0)); m.near and street(m); road(m,L=26); dam(m)
def san_giorgio(m):
    """low gatehouse of about 10 m under a tiled roof: a smaller arch within a great one, between them the square relief of St George on horseback, a lily on the key stone; a painted field on the town side [S: Fantozzi, plate XVI]"""
    m.tint=np.array(tint); H=9.1; P=box_(); o,k,bk=through(m,HP,3.15,0,81,blind=(2.55,4.35,.55),bd=.5)
    with m.push(wallframe(P[0],P[1],0)):
        kp=[f() for f in k]
        with m.push(T(W/2,5.28,-.55)): st_george(m,1.25)
        y=6.9; f=fort.lily(); m.extrude('trim_pietraforte',sbox(W/2-.30,y+.03,W/2+.30,y+.68),0,.11,smooth=False); m.extrude('trim_pietraforte',shapely.affinity.translate(shapely.affinity.scale(f,.50,.50,origin=(0,0)),W/2,y+.33),.11,.135,tint=.86,smooth=False); kp.append(sbox(W/2-.32,y,W/2+.32,y+.7))
    face(m,P[0],P[1],H,o,kp,21); sl=lambda u:dict(g=rect(u,5.9,.22,1.0),depth=.5,back='interior')
    face(m,P[1],P[2],H,[sl(D*.5)],(),22,True); face(m,P[3],P[0],H,[sl(D*.45)],(),23,True)
    with m.push(wallframe(P[2],P[3],0)):
        G_=half_arch(W/2,4.35,2.3); g=half_arch(W/2,3.15,HP); kb=ring(m,W/2,4.35,2.3,.55,85,0,.05,key=.06)
        with m.push(T(0,0,-.5)):
            wall(m,PF,G_,[dict(g=g,depth=.02,back=None)]); r=ring(m,W/2,3.15,HP,.45,86,0,.03); lun=half(W/2,4.35,2.16).difference(g.buffer(.5)); m.poly('wall_plaster_white',lun,.02,tint=(.50,.53,.62)); m.extrude('wall_plaster_white',lun.difference(lun.buffer(-.12)),.02,.03,tint=(.72,.34,.24),smooth=False)
            if m.near: ashlar(m,G_.intersection(sbox(0,-.4,W,4.3)),[g,r],87,ch=(.2,.32),bl=(.3,.7)); [carved_figure(m,n,W/2+x,4.95,.03,h,'wall_plaster_white',tint=np.array(t),flat=.02,mat2='wall_plaster_white',cut=1500,mir=x>0) for n,x,h,t in(('madonna_rosa',0,1.5,(.24,.28,.46)),('angel_fly',-1.05,1.1,(.80,.50,.40)),('angel_fly',1.05,1.1,(.60,.58,.40)))]
    face(m,P[2],P[3],H,[dict(g=G_,depth=.5,back=None)],[kb],24,True)
    m.sweep(PF,[(0,-.16),(.14,-.10),(.18,.0),(0,.06)],[(X0-.05,H,ZF),(X1+.05,H,ZF)]); hiprect(m,X0,X1,ZT,ZF,H+.02,1.75,over=.62); leaves(m); walls(m,(0,0)); m.near and street(m); road(m,L=26); dam(m)
def st_george(m,w):
    """square relief in stone: the horseman with the lance, the dragon under the hooves [V in subject and place; drawing E]"""
    h=w/2; m.extrude('trim_pietraforte',sbox(-h-.10,-h-.10,h+.10,h+.10).difference(sbox(-h,-h,h,h)),0,.12,smooth=False); m.poly('trim_pietraforte',sbox(-h,-h,h,h),.03,tint=.72); E=lambda x,y,a,b,t=0:shapely.affinity.rotate(shapely.affinity.scale(circle(0,0,1,16),a,b),t).__class__(shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.scale(circle(0,0,1,16),a,b),t),x,y).exterior.coords); ln=lambda p,r:shapely.LineString(p).buffer(r,quad_segs=3)
    k=w/1.25; sc_=lambda g:shapely.affinity.scale(g,k,k,origin=(0,0)); horse=unary_union([E(.03,.0,.27,.13,4),E(.24,.13,.10,.14,-35),E(.36,.24,.11,.055,-35),ln([(.20,-.06),(.33,-.17),(.27,-.30)],.032),ln([(.14,-.08),(.24,-.23),(.17,-.33)],.032),ln([(-.17,-.05),(-.24,-.24),(-.20,-.42)],.040),ln([(-.10,-.07),(-.12,-.25),(-.08,-.42)],.036),ln([(-.23,.04),(-.36,-.02),(-.38,-.20)],.03)]); man=unary_union([E(.02,.24,.085,.14,6),E(.05,.44,.062,.072),ln([(.02,.12),(.08,-.06),(.06,-.16)],.045),ln([(-.02,.30),(-.16,.36),(-.06,.42)],.032),E(-.15,.22,.14,.07,-35)]); drag=unary_union([E(.26,-.46,.22,.07,8),ln([(.42,-.42),(.52,-.30),(.44,-.24)],.035),ln([(.08,-.47),(-.08,-.52),(-.2,-.47)],.03),E(.30,-.37,.08,.10,-20)]); lance=ln([(-.18,.47),(.40,-.27)],.014)
    for g,d in((horse,.10),(drag,.08),(man,.13),(lance,.15)): m.extrude('trim_pietraforte',sc_(g).intersection(sbox(-h,-h,h,h)),.03,d*k+.02,tint=.95)
def servi(m):
    """small tower over a postern [V: a small tower and a gate]; height and form E"""
    m.tint=np.array(tint); H=18.9; P=box_(); o,k,bk=through(m,HP,3.0,0,91,blind=(1.95,3.9,.35)); sl=lambda u,y:dict(g=rect(u,y,.24,1.2),depth=.6,back='interior')
    with m.push(wallframe(P[0],P[1],0)): kp=[f() for f in k]; g=round_arch(W/2,9.3,1.0,1.9,12); kp.append(ring(m,W/2,10.7,.5,.4,93,0,.04)); shield(m,W/2,7.3,0,k=.7); kp.append(sbox(W/2-.5,6.6,W/2+.5,7.95))
    face(m,P[0],P[1],H,o+[dict(g=g,depth=.7,back='interior'),sl(W/2,14.4)],kp,31); face(m,P[1],P[2],H,[sl(D/2,9.6),dict(g=round_arch(D*.5,DOOR[1],.95,2.1,10),depth=.6,back=WD,leaves=True)],(),32,True); face(m,P[3],P[0],H,[sl(D/2,14.),dict(g=round_arch(D*.5,DOOR[0],.95,2.1,10),depth=.6,back=WD,leaves=True)],(),33,True)
    with m.push(wallframe(P[2],P[3],0)): a=round_arch(W/2,7.4,3.6,6.9,24); kb=[ring(m,W/2,3.0,HP,.5,95,0,.04),ring(m,W/2,12.5,1.8,.55,96,0,.04)]
    face(m,P[2],P[3],H,bk+[dict(g=a,depth=1.6,back=PF)],kb,34,True)
    m.sweep(PF,[(0,-.1),(.09,-.06),(.11,.05),(0,.10)],[(x,H,z) for x,z in P+P[:1]]); m.quad('paving_brick',(X0,H+.03,ZF),(X1,H+.03,ZF),(X1,H+.03,ZT),(X0,H+.03,ZT)); crest(m,P,H+.04,w=1.15); leaves(m); walls(m,(0,0)); m.near and street(m); road(m,L=14,half=1.3,town=8)
def camaldoli(m):
    """a small arch through the wall, 1324, walled up later at a date not found [V; size and form E]"""
    global ZF,ZT,D
    D=2.1; ZF,ZT=1.05,-1.05; m.tint=np.array(tint); H=level(0,0)+10.1; P=box_(); o,k,bk=through(m,HP,2.5,0,101)
    with m.push(wallframe(P[0],P[1],0)): kp=[f() for f in k]; shield(m,W/2,5.3,1,k=.6); kp.append(sbox(W/2-.45,4.7,W/2+.45,5.9))
    face(m,P[0],P[1],H,o,kp,41); face(m,P[1],P[2],H-1.0,(),(),42,True,holes=False); face(m,P[3],P[0],H-1.0,(),(),43,True,holes=False)
    with m.push(wallframe(P[2],P[3],0)): kb=ring(m,W/2,2.5,HP,.5,105,0,.04)
    face(m,P[2],P[3],H-1.0,bk,[kb],44,True); z=H-1.0; m.quad('paving_flag',(X0,z,ZF),(X1,z,ZF),(X1,z,ZT),(X0,z,ZT)); n=3
    with m.push(wallframe(P[0],P[1],0)): m.poly(PF,sbox(0,z,W,H),-.6,flip=True); m.quad(PF,(0,H,0),(W,H,0),(W,H,-.6),(0,H,-.6)); rng=np.random.default_rng(SEED); [merlon(m,(i+.5)*W/n-.675,H,H+1.55,1.35,.6,46+i+SEED,rng,.2) for i in range(n)]
    for s in(0,1):      # the parapet ends over the lower back part
        with m.push(wallframe((X1,ZF),(X1,ZF-.6)) if s else wallframe((X0,ZF-.6),(X0,ZF))): m.poly(PF,sbox(0,z,.6,H),0)
    leaves(m); walls(m,(0,0)); m.near and street(m); road(m,L=16,half=1.5,town=9)
def massaio(m):
    """the five-sided tower of the Massaio, 60 braccia high, point towards the country [V]; brackets and battlements like the gates [E]"""
    m.tint=np.array(tint); P=[(X0,ZT+5.0),(0,ZF),(X1,ZT+5.0),(X1,ZT),(X0,ZT)]; sl=lambda u,y:dict(g=rect(u,y,.24,1.3),depth=.7,back='interior'); HF_,HS_,HT_=29.9,32.3,33.5
    for i in range(5):
        a,b=P[i],P[(i+1)%5]; L=np.hypot(b[0]-a[0],b[1]-a[1]); o=[sl(L/2,y) for y in((9.5,17.,24.5) if i<2 else (20.,))]; kp=[]
        if i in(2,4): o.append(dict(g=round_arch(L*.55,DOOR[0],.95,2.1,10),depth=.6,back=WD,leaves=True))
        if i==3:
            o=[]
            with m.push(wallframe(a,b,0)):
                for y0,y1 in((-.6,2.6),(13.2,18.),(21.6,26.)): r=2.4 if y0>0 else 1.0; g=Polygon([(L/2+r,y0)]+[(L/2+r*np.cos(t),y1+r*np.sin(t)) for t in np.linspace(0,pi,24)]+[(L/2-r,y0)]); o.append(dict(g=g,depth=2.2 if y0>0 else .5,back='interior' if y0>0 else WD,leaves=y0<0)); kp.append(ring(m,L/2,y1,r,.6,int(110+y1),0,.05))
        face(m,a,b,HF_,o,kp,50+i,i>1)
    n=[max(3,int(round(np.hypot(P[(i+1)%5][0]-P[i][0],P[(i+1)%5][1]-P[i][1])/1.45))) for i in range(5)]; fort.machicoulis(m,PF,P,HF_,HS_,HT_,1.1,n,bw=.45,seed=61+SEED,foot=.06); Q=[tuple(q) for q in np.array(Polygon(P).buffer(1.1,join_style=2).exterior.coords)[:-1]]
    a=Polygon(Q).exterior.is_ccw; 
    k0=min(range(5),key=lambda i:np.hypot(Q[i][0]-P[0][0],Q[i][1]-P[0][1])); st=1 if np.hypot(Q[(k0+1)%5][0]-P[1][0],Q[(k0+1)%5][1]-P[1][1])<3 else -1; Q=[Q[(k0+st*i)%5] for i in range(5)]
    with m.push(PLAN): m.poly('paving_brick',Polygon([(x,-z) for x,z in Q]),HT_+.06)
    crest(m,Q,HT_+.04,w=1.3,base=.94,top=2.88,t=.6); globals().update(ZT=ZT,ZF=ZT+6); walls(m,(16.,16.))
def tile_top(m):
    """low roof of tiles on stone posts over an open top floor, no battlements [S: plates X and XIV for San Frediano]"""
    z=HT; P=box_(); m.sweep(PF,[(0,-.25),(.16,-.18),(.24,.0),(.24,.16),(0,.20)],[(x,z,q) for x,q in P+P[:1]]); m.quad('paving_brick',(X0,z+.04,ZF),(X1,z+.04,ZF),(X1,z+.04,ZT),(X0,z+.04,ZT)); rng=np.random.default_rng(SEED); h=2.5
    for i in range(4):
        a,b=np.array(P[i]),np.array(P[(i+1)%4]); L=np.hypot(*(b-a)); n=max(3,int(round(L/2.6)))
        with m.push(wallframe(a,b,z)):
            g=sbox(0,0,L,.95); m.extrude(PF,g,-.45,0,back=True,smooth=False); ashlar(m,g,[],70+i+SEED); m.drip(0,L,.95,1.8,-.6)
            for k in range(n): x=k*(L-.62)/n if k else 0; m.box(PF,x,.95,-.62,x+.62,.95+h-.75,0,bev=.02 if m.near else 0,tint=rng.uniform(.85,1.05)); m.box('trim_pietraforte',x-.08,.95+h-.75,-.70,x+.70,.95+h-.55,.08,bev=.02 if m.near else 0)
            m.box(WD,-.0,.95+h-.55,-.50,L,.95+h-.22,-.12,tint=.7)
    hiprect(m,X0,X1,ZT,ZF,z+.95+h-.22,2.9,over=.95)
def build(name):
    def f(m):
        g=use(name); m.foot=ground; m.yat=ABS; globals()[g['fn']](m) if g.get('fn') else tall(m)
    return f
for _n in GT.G: globals()['b_'+_n]=build(_n)
