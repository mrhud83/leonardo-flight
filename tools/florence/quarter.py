"""Buildings added after the period pictures of C. Ricci, Cento vedute di Firenze antica (1906): Palazzo Spini and Santa Trinita (plate LX, Ghirlandaio 1485), the towers of Borgo Santi Apostoli (XCIV-XCVI),
the Annunziata with its low rotunda (LXXIX), the drying sheds of the Arte della Lana and the river gates (XXXIV, XXXV, XXXIX-XLI)"""
from lib import *
from arch import *
from skyline import fr,ring_walls,loc,court_roof,hiprect_on
from churches import nave,belltower
import shapely
from duomo import WM
def xz(P): return [(x,-z) for x,z in P]
def ccw(P): return P if area2(P)>0 else P[::-1]
def awning_roof(m,a,b,at,y,out=1.7,drop=.75):
    """tettoia: a short tiled roof on timber brackets over the shop fronts"""
    F,L=fr(a,b,at)
    with m.push(F):
        slope(m,[(0,y-drop,out),(L,y-drop,out),(L,y,.05),(0,y,.05)])
        for x in np.linspace(.3,L-.3,max(2,int(L/2.4))): m.tube('wood_dark',[(x,y-2.0,.05),(x,y-drop-.05,out-.2)],.07,5); m.box('wood_dark',x-.06,y-drop-.16,0,x+.06,y-drop-.02,out-.1,skip='k')
# ------------------------------------------------------------------------------------------------ Palazzo Spini
AT_SP=(-396,-380)
def spini(m):
    """Palazzo Spini, 1289: the largest private house of the city, three storeys of squared pietraforte with battlements. Plate LX shows the bench along the foot, small high windows, lean-to roofs over the shops, arched doors"""
    pts=xz([(-379.5,356.0),(-391.3,350.8),(-421.5,399.7),(-411.1,407.9),(-400.5,397),(-388.5,394),(-370.7,368)]); pts=ccw(pts); H=22.6
    def ops(i,L):
        n=max(1,int(L/4.4)); p=L/n; o=[]
        for k in range(n):
            x=(k+.5)*p
            if L>20 and k%2==1: o.append(dict(g=round_arch(x,.2,2.7,4.6,14),depth=.8,back='wood_dark',leaves=True))
            elif L>20: o.append(dict(g=rect(x,3.6,.8,1.0),depth=.6,back=GD))
            for y,w,h in((8.6,1.5,3.0),(14.8,1.5,3.0)): o.append(dict(g=round_arch(x,y,w,h,12),depth=.6))
            if k%2: o.append(dict(g=rect(x,6.6,.55,.7),depth=.5,back=GD))
        return o
    ring_walls(m,pts,AT_SP,H,PF,ops,seed=310,ch=(.36,.55),bl=(.6,1.5),proud=(.015,.07)); P=loc(pts,AT_SP); n=len(P)
    for i in range(n):
        a,b=np.array(P[i]),np.array(P[(i+1)%n]); L=np.hypot(*(b-a)); corbel_table(m,PF,a,b,H-1.7,1.7,.6,1.25,nxt=P[(i+2)%n]); merlons(m,PF,a,b,H,w=1.3,gap=1.05,h=1.6,t=.55,base=1.0)
        with m.push(wallframe(a,b,0)):
            for y in(7.9,14.1): m.sweep(ST,[(0,0),(.18,.06),(.2,.24),(0,.3)],[(0,y,0),(L,y,0)])
            if L>20:
                k=max(1,int(L/4.4)); p=L/k
                for q in range(0,k,2): m.box(ST,q*p+.3,-.6,0,(q+1)*p-.1,.55,.7,skip='kb')
                if m.near: [m.tube('iron',[(x,4.9,.05),(x,5.0,.4),(x,5.7,.45)],.03,5) for x in np.arange(p,L-1,p)]
    for i in range(n):
        a,b=np.array(pts[i]),np.array(pts[(i+1)%n]); L=np.hypot(*(b-a)); u=(b-a)/L
        if L>20: 
            for s,e in((.10,.36),(.50,.68)): awning_roof(m,a+u*L*s,a+u*L*e,AT_SP,6.4)
    Q=Polygon(P).buffer(-.8); m.poly('roof_coppo',shapely.affinity.scale(Q,1,-1,origin=(0,0)),0,plane='xz') if False else None
    # plain tiled roof behind the battlements
    q=np.array(Q.minimum_rotated_rectangle.exterior.coords)[:4]; c=np.array(Q.exterior.coords)[:-1]; ce=np.array(Q.centroid.coords[0])
    for i in range(len(c)):
        a,b=c[i],c[(i+1)%len(c)]; tri_=[(a[0],H-.2,a[1]),(b[0],H-.2,b[1]),(ce[0],H+2.0,ce[1])]; up=np.cross(np.subtract(tri_[1],tri_[0]),np.subtract(tri_[2],tri_[0]))[1]; m.add('roof_coppo',tri_ if up>0 else [tri_[1],tri_[0],tri_[2]],[[0,1,2]])
# ------------------------------------------------------------------------------------------------ Santa Trinita
AT_TR=(-404,-342)
def trinita(m):
    """Santa Trinita, Vallombrosan church of the 13th-14th century with its first front: gable, round window and two rows of blind arches on thin pilasters, and a tiled porch over the doors (plate LX; Buontalenti's front is of 1593)"""
    a=np.array([-404.2,342.4]); d=np.array([-434.5,324.5])-a; d/=np.hypot(*d)            # middle of the front, then towards the choir
    with m.push(T(a[0]-AT_TR[0],0,a[1]+AT_TR[1]),RY(-np.arctan2(d[1],d[0]))):
        L=34; nave(m,L,10.4,20.5,3.4,PF,win=(5,14.6,1.0,3.2,'pt'),ends=(False,True),over=.8)
        for s in(1,-1):
            with m.push(S(1,1,s)):
                with m.push(T(0,0,12.4)): wall(m,PF,sbox(0,-1.5,L,10.4),[dict(g=pointed((k+.5)*L/5,4.6,1.0,3.6),depth=.6) for k in range(5)]); blocks(m,PF,sbox(0,0,L,10.4),[rect((k+.5)*L/5,4.5,1.3,4.0) for k in range(5)],seed=330,ch=(.3,.46),bl=(.4,1.2),proud=(.01,.04))
                slope(m,[(-.2,10.2,13.0),(L+.2,10.2,13.0),(L+.2,13.4,5.2),(-.2,13.4,5.2)])
        with m.push(T(L+4.6,0,0),RY(pi/2)): nave(m,31,9.2,20.5,3.0,PF,x0=-15.5,win=(4,13.0,1.0,3.6,'pt'),over=.8)
        m.box(PF,L+9,-1,-4.4,L+16,17,4.4,skip='b'); gable(m,L+8.8,L+16,-4.4,4.4,17,2.4,.5,ends=PF)
        with m.push(T(L+13.5,0,-8.6)): belltower(m,0,0,4.6,33,[(18,23,'mono'),(25,31,'bif')],PF,'pyr',2.2,seed=333)
        with m.push(RY(-pi/2)):       # the front looks along -x
            g=Polygon([(-12.4,-1.5),(12.4,-1.5),(12.4,10.4),(5.4,13.6),(5.4,20.7),(0,24.4),(-5.4,20.7),(-5.4,13.6),(-12.4,10.4)]); ops=[dict(g=round_arch(x,.5,w,h,16),depth=.9,back='wood_dark',leaves=True,frame=(ST,.3,.1)) for x,w,h in((0,2.6,5.2),(-8.6,1.8,3.8),(8.6,1.8,3.8))]+[dict(g=circle(0,18.2,1.7,32),depth=.8,frame=(ST,.35,.14),open_bottom=False)]
            ar=[(x,7.6,1.35,3.0) for x in np.arange(-9.9,10,1.8)]+[(x,12.0,1.3,3.4) for x in np.arange(-4.2,4.3,1.4)]
            with m.push(T(0,0,.5)):
                wall(m,PF,g,ops+[dict(g=round_arch(*q,10),depth=.28,back=PF) for q in ar if g.buffer(-.4).contains(round_arch(*q,10))]); blocks(m,PF,g.intersection(sbox(-99,0,99,99)),[o['g'].buffer(.3) for o in ops]+[round_arch(*q,8).buffer(.12) for q in ar],seed=340,ch=(.28,.42),bl=(.4,1.1),proud=(.01,.04)); m.extrude(PF,g.difference(g.buffer(-.02)),-.8,0,back=True,smooth=False)
                for y,w in((7.2,12.4),(11.6,5.4),(16.0,5.4)): m.sweep(ST,[(0,0),(.2,.07),(.22,.24),(0,.32)],[(-w,y,0),(w,y,0)])
                for q in(-1.6,1.6): m.lathe
                if m.near:      # wheel of the round window
                    for k in range(8): m.push(T(0,18.2,-.4),RZ(k*pi/4)); m.box(ST,.35,-.07,-.08,1.68,.07,.08); m.pop()
                    m.extrude(ST,circle(0,18.2,.45,16).difference(circle(0,18.2,.28,16)),-.5,-.3,back=True)
                slope(m,[(-12.6,5.6,3.4),(12.6,5.6,3.4),(12.6,7.0,0),(-12.6,7.0,0)]); [m.box('wood_dark',x-.1,-.5,3.0,x+.1,5.5,3.2) for x in np.linspace(-12,12,7)]; m.box('wood_dark',-12.4,5.3,2.95,12.4,5.55,3.2); m.box(ST,-13,-1,0,13,.32,4.2,skip='kb')
        m.lathe
# ------------------------------------------------------------------------------------------------ towers of Borgo Santi Apostoli
AT_TW=(-207,-440)
def lion_head(m,x,y,z):
    with m.push(T(x,y,z)): m.lathe(WM,[(0,-.3),(.2,-.26),(.33,0),(.27,.24),(0,.34)],10); m.box(WM,-.13,-.16,.2,.13,.06,.5)
def torri(m):
    """the family towers behind the river front, cut to 50 braccia (29 m) by the city since 1250: Amidei with its two lions' heads, Baldovinetti, Gherardini, Acciaioli, Buondelmonti. Plans after the plots of today, heights and windows after plates XCIV-XCVI, heights estimated"""
    for x,z,w,d,ry,H,kw in((-196.2,482.9,8.6,8.4,-.46,28.0,dict(top='roof')),(-184.7,454.5,7.2,5.8,-.42,29.0,{}),(-203.8,467.5,7.0,7.0,-.4,31.5,dict(top='roof')),(-240.3,407.4,7.6,7.2,-.52,33.5,dict(crown=True)),(-218.0,400.3,8.0,4.6,-1.05,26.0,{})):
        with m.push(T(x-AT_TW[0],0,z+AT_TW[1]),RY(ry)): tower_house(m,w,d,H,seed=int(H*2),**kw)
    with m.push(T(-196.2-AT_TW[0],0,482.9+AT_TW[1]),RY(-.46)): [lion_head(m,4.4,9.2,q) for q in(-1.6,1.6)] if m.near else None
# ------------------------------------------------------------------------------------------------ the Annunziata
AT_AN=(432,440)
def annunziata(m):
    """Santissima Annunziata: Michelozzo's nave with side chapels and the round choir (begun 1444, finished by Alberti's plan in 1477). Drum bare, dome low under scale tiles, small lantern and bell gable as drawn about 1500 (plate LXXIX). In front the closed court of the vows (1447) and only the middle arch of the porch"""
    a=np.array([398.2,-404.1]); b=np.array([456.6,-463.2]); d=(b-a)/np.hypot(*(b-a)); L=np.hypot(*(b-a))
    with m.push(T(a[0]-AT_AN[0],0,a[1]+AT_AN[1]),RY(-np.arctan2(d[1],d[0]))):
        W='wall_plaster_cream'; n0=22.0; nl=L-n0-11.5
        nave(m,nl,14.5,18.5,3.2,W,win=(6,13.6,1.3,2.6,'r'),wmat=ST,ends=(True,True),x0=n0,over=1.0)
        for s in(1,-1):
            with m.push(S(1,1,s)):
                with m.push(T(n0,0,15.4)): wall(m,W,sbox(0,-1.5,nl+4,11.4),[dict(g=rect((k+.5)*(nl+4)/7,7.6,.9,1.4),depth=.5,frame=(ST,.12,.04)) for k in range(7)])
                slope(m,[(n0-.3,11.2,16.1),(n0+nl+4,11.2,16.1),(n0+nl+4,14.6,7.2),(n0-.3,14.6,7.2)]); m.quad(W,(n0,-1.5,7) if s<0 else (n0,-1.5,7),(n0,-1.5,15.4),(n0,11.4,15.4),(n0,14.6,7)) if False else m.box(W,n0,-1.5,7,n0+.4,11.3,15.4,skip='b')
        # the round choir: nine chapels round a drum
        with m.push(T(L,0,0)):
            m.lathe(W,[(17.6,-1.5),(17.6,9.4)],36,smooth=False); m.lathe('roof_coppo',[(18.1,9.2),(12.6,12.2)],36,smooth=False); m.lathe(W,[(12.4,11.6),(12.4,22.6),(12.75,22.9),(12.75,23.5),(12.5,23.6)],48)
            for k in range(9): 
                with m.push(RY(k*2*pi/9+.2),T(0,0,12.42)): m.extrude(ST,round_arch(0,14.6,1.6,3.0,10).buffer(.2).difference(round_arch(0,14.6,1.6,3.0,10)),0,.08); pane(m,round_arch(0,14.6,1.6,3.0,10),.02)
                with m.push(RY(k*2*pi/9+.55),T(0,0,17.35)): pane(m,round_arch(0,4.2,1.1,2.6,8),.03) if m.near else None
            m.lathe('roof_embrice',[(12.9,23.5),(11.4,25.3),(8.8,27.2),(5.6,28.6),(2.2,29.4)],48); m.lathe(W,[(1.9,29.2),(1.9,30.7),(2.2,30.8),(2.2,31.0)],16); m.lathe('roof_coppo',[(2.3,30.95),(0,31.9)],16)
            with m.push(T(10.8,24.4,-3.4)): m.box(W,-.9,-2,-.4,-.45,3.0,.4); m.box(W,.45,-2,-.4,.9,3.0,.4); m.extrude(W,Polygon([(-1.05,3.0),(1.05,3.0),(0,3.9)]),-.45,.45,back=True,smooth=False); m.lathe('bronze_verdigris',[(.38,1.2),(.32,1.4),(.22,2.0),(0,2.2)],10)
        # court of the vows, porch with one arch
        for z in(-1,1): m.box(W,2,-1,z*10.6-.4,n0,7.6,z*10.6+.4,skip='b'); 
        slope(m,[(2,7.4,11.2),(n0,7.4,11.2),(n0,9.0,6.4),(2,9.0,6.4)]); 
        with m.push(S(1,1,-1)): slope(m,[(2,7.4,11.2),(n0,7.4,11.2),(n0,9.0,6.4),(2,9.0,6.4)])
        with m.push(T(1.6,0,0),RY(-pi/2)):
            g=sbox(-15,-1.5,15,8.6); wall(m,W,g,[dict(g=round_arch(0,.6,3.2,6.2,18),depth=.6,back='wood_dark',leaves=True,frame=(ST,.3,.1)),dict(g=round_arch(-9.5,.6,2.2,4.4,14),depth=.5,back='wood_dark',leaves=True,frame=(ST,.25,.08)),dict(g=round_arch(9.5,.6,2.2,4.4,14),depth=.5,back='wood_dark',leaves=True,frame=(ST,.25,.08))])
            for x in(-2.9,2.9): column(m,ST,x,3.6,.6,6.0,.36,seg=16 if m.near else 7)
            h=round_arch(0,.6,5.0,7.7,20); m.extrude(W,sbox(-3.4,6.4,3.4,9.6).difference(h),3.3,3.9,back=True); m.extrude(ST,h.buffer(.3).difference(h).intersection(sbox(-9,6.4,9,99)),3.9,3.98); [m.box(W,x-.3,6.4,0,x+.3,9.6,3.4,skip='k') for x in(-3.1,3.1)]
            slope(m,[(-3.9,9.5,4.6),(3.9,9.5,4.6),(3.9,10.8,-.2),(-3.9,10.8,-.2)]); [m.box(ST,-15.5,-1,0,15.5,.6-k*.15,4.6+k*.4,skip='kb') for k in range(4)]; m.box(W,-15,8.4,-.5,15,8.7,.25)
        with m.push(T(n0+nl-2,0,-13.0)): belltower(m,0,0,4.4,27,[(20,25.5,'mono')],PF,'pyr',1.8,seed=350)
# ------------------------------------------------------------------------------------------------ Tiratoio d'Arno, the river gates
AT_TA=(86,-624)
def shed_loft(m,x0,x1,z0,z1,h0,h1,rise,seed,hipped=True,cloths=True):
    """whitewashed ground floor with small windows; above it the drying loft, open between its posts, with raking struts under wide eaves"""
    W='wall_plaster_white'; p=[(x0,z1),(x1,z1),(x1,z0),(x0,z0)]; rng=np.random.default_rng(seed)
    for i in range(4):
        a,b=np.array(p[i],float),np.array(p[(i+1)%4],float); L=np.hypot(*(b-a)); n=max(2,int(L/4.6)); q=L/n
        with m.push(wallframe(a,b,0)):
            o=[dict(g=rect((k+.5)*q,h0*.55,.8,1.0),depth=.4,back=GD) for k in range(n)]; o[n//2]=dict(g=round_arch((n//2+.5)*q,0,2.4,3.8,12),depth=.6,back='wood_dark',leaves=True); wall(m,W,sbox(0,-.6,L,h0),o,tint=(.95,.92,.86)); m.box('stone_rubble',0,-8,0,L,.7,.18,skip='kb')
            m.box('wood_dark',-.3,h0,-.3,L+.3,h0+.22,.5); n2=max(2,int(L/2.6)); r=L/n2
            for k in range(n2+1):
                x=min(max(k*r,.15),L-.15); m.box('wood_dark',x-.13,h0+.2,-.28,x+.13,h1,0,skip='tb')
                if m.near: m.tube('wood_dark',[(x,h1-1.9,0),(x,h1-.1,1.5)],.07,4)
            for y in np.arange(h0+1.2,h1-.4,1.45): m.tube('wood_dark',[(0,y,-.14),(L,y,-.14)],.06,5)
            m.box('wood_dark',0,h1-.25,-.3,L,h1,.1)
            if cloths:
                x=.5
                while x<L-1.6:
                    w=rng.uniform(1.0,1.4)
                    if rng.random()<.42:
                        c=np.array([(1.02,.98,.88),(.96,.9,.76),(.8,.72,.56),(.5,.36,.3),(.42,.46,.5)][rng.choice(5,p=[.42,.28,.16,.08,.06])])*rng.uniform(.62,.76); y=h0+.35; m.grid(CL_,np.array([[(x+w*u,h1-.5-(h1-.5-y)*v,-.34+.05*np.sin(u*7+x)) for u in np.linspace(0,1,5 if m.near else 2)] for v in np.linspace(0,1,4 if m.near else 2)]),tint=c,flip=True)
                    x+=w+rng.uniform(.15,.5)
    m.quad('wood_dark',(x0,h0+.1,z1),(x1,h0+.1,z1),(x1,h0+.1,z0),(x0,h0+.1,z0)); m.quad('wood_dark',(x0,h1-.05,z0),(x1,h1-.05,z0),(x1,h1-.05,z1),(x0,h1-.05,z1))
    if hipped: hiprect(m,x0,x1,z0,z1,h1,rise,1.7)
    else: gable(m,x0,x1,z0,z1,h1,rise,1.5,ends='wood_dark')
CL_='cloth_awning'
def porticciuola(m,ramp=1,low=7.8,W=6.4,D=5.0):
    """river gate: a small stone gatehouse with a high arch and timber leaves, a tiled gable, then a flight of steps straight down to the water and a cart ramp along the bank (plates XXXV, XL, XLI). +z is the river; y=0 the street"""
    H=6.8; p=[(-W/2,0),(W/2,0),(W/2,-D),(-W/2,-D)]
    for i in range(4):
        a,b=np.array(p[i],float),np.array(p[(i+1)%4],float); L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            o=[dict(g=round_arch(L/2,0,3.6,5.4,16),depth=1.1,back=None)] if i%2==0 else []; wall(m,'stone_rubble',sbox(0,-low if i==0 else -2,L,H),o); blocks(m,PF,sbox(0,0,L,H),[q['g'].buffer(.62) for q in o]+[sbox(1,0,L-1,H)] if True else [],seed=360+i,ch=(.3,.5),bl=(.4,1.0),proud=(.02,.09))
            for q in o: voussoirs(m,PF,q['g'],15,.6,.09,seed=i)
    for s in(-1,1): m.box(PF,s*1.8-(.0 if s>0 else .35),0,-D+1.1,s*1.8+(.35 if s>0 else 0),3.7,-1.1,skip='b')
    for s,o in((-1,.35),(1,1.25)):       # leaves: one folded back, one ajar
        with m.push(T(s*1.75,0,-D+1.3),RY(s*o)): m.box('wood_dark',min(0,-s*1.7),.05,-.06,max(0,-s*1.7),4.4,.06)
    with m.push(RY(pi/2)): gable(m,0,D,-W/2,W/2,H,1.5,.8,ends='stone_rubble')
    m.quad('paving_flag',(-W/2,.03,0),(W/2,.03,0),(W/2,.03,-D-1),(-W/2,.03,-D-1))
    # the river wall runs on under the gate: a landing on its face, then one flight along the wall down to the water (d: which way), its outer edge guarded by a low curb. Every step is two or three worn stones
    d=-1; rng=np.random.default_rng(int(abs(m.M[0,3]))+17); n=int((low-.25)/.19); run=.33; w0,w1=-.4,2.75; X0=2.3
    for k in range(1,5): m.box(PF,-2.0,-2,-D-1.0-k*.34,2.0,-k*.20,-D-.9,skip='b')      # up from the street
    m.box('stone_rubble',-X0,-low-1.4,w0,X0,-.16,w1+.25,skip='kb')
    m.extrude('stone_rubble',Polygon([(d*X0,-low-1.4),(d*(X0+n*run+2.2),-low-1.4),(d*(X0+n*run+2.2),-n*.19-.10),(d*(X0+n*run),-n*.19-.10),(d*X0,-.2)]),w0,w1+.25,smooth=False)
    if m.cine: blocks(m,'stone_rubble',Polygon([(d*-X0,-low-1),(d*-X0,-.2),(d*X0,-.2),(d*(X0+n*run),-n*.19-.10),(d*(X0+n*run+2.2),-n*.19-.10),(d*(X0+n*run+2.2),-low-1)]),z=w1+.25,seed=77,ch=(.22,.4),bl=(.35,.95),proud=(.01,.06),style='ashlar')
    def slab(x0,x1,y,h=.21):
        z=w0; c=rng.integers(2,4); e=np.r_[w0,np.sort(rng.uniform(.2,.8,c-1))*(w1-w0)+w0,w1]
        for a,b in zip(e[:-1],e[1:]): u=rng.uniform(-.013,.008,2); m.box(PF,min(x0,x1),y-h+u[0],a+.006,max(x0,x1)+.0,y+u[0],b-.006,skip='b',tint=rng.uniform(.82,1.12))
    for k in range(5): slab(-X0+k*2*X0/5,-X0+(k+1)*2*X0/5-.008,.02)
    if m.near:
        for k in range(n): slab(d*(X0+k*run),d*(X0+(k+1)*run+.03),-(k+1)*.19+.02)
        for k in range(3): slab(d*(X0+n*run+k*.75),d*(X0+n*run+(k+1)*.75-.01),-n*.19-.17)
    L=n*run; q=[(d*X0*-1,.02),(d*X0,.02),(d*(X0+L),-n*.19+.02)]      # curb of long stones
    for (xa,ya),(xb,yb) in zip(q[:-1],q[1:]):
        c=max(2,int(np.hypot(xb-xa,yb-ya)/1.25))
        for k in range(c):
            f0,f1=k/c,(k+1)/c-.006; h=.42+rng.uniform(-.03,.02); P=[(xa+(xb-xa)*f,ya+(yb-ya)*f+o) for f,o in((f0,-.3),(f1,-.3),(f1,h),(f0,h))]; m.extrude(PF,Polygon(P),w1-.02+rng.uniform(-.01,.01),w1+.30,back=True,smooth=False,tint=rng.uniform(.85,1.1))
    for k in range(3): x=d*(X0+L*(k+.6)/3); m.tube('iron',[(x+.07*np.cos(a),-low+1.55+.07*np.sin(a),w1+.30) for a in np.linspace(0,2*pi,11)],.012,5) if m.near else None
def tiratoio_arno(m):
    """Tiratoio d'Arno of the wool guild (first named 1367, pulled down 1859): a great hipped shed at the river corner with lower lofts behind (plates XXXV, XXXVII, XXXIX). Plan from the block that replaced it"""
    a=np.array([37.2,627.2]); b=np.array([119.7,648.7]); d=(b-a)/np.hypot(*(b-a)); L=np.hypot(*(b-a))
    with m.push(T(a[0]-AT_TA[0],0,a[1]+AT_TA[1]),RY(-np.arctan2(d[1],d[0]))):
        shed_loft(m,L-34,L-1,-28,-1,6.6,12.2,6.4,1); shed_loft(m,1,L-37,-14,-1,5.6,9.6,3.0,2,hipped=False); shed_loft(m,1,L-37,-28,-16,5.0,8.8,2.8,3,hipped=False)
def gate_arno(m):
    porticciuola(m,-1)
def gate_renai(m): porticciuola(m,1)
def gate_prato(m): porticciuola(m,-1,low=3.4)
if __name__=='__main__':
    for f in(spini,trinita,torri,annunziata,tiratoio_arno,gate_arno,gate_renai): m=Mesh(0); f(m); D=merged(m); print(f.__name__,sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
