"""Palazzo Medici as in April 1505 (docs/LANDMARK_REVIEW.md 6): Michelozzo 1444-, ten windows a floor on Via Larga, the corner loggia open, court with arcade, walled garden behind, old houses to the north.
y = 0 is 48.1 m, the middle height of the street in front. Sides: 0 Via de' Gori, 1 Via Larga, 2 north, 3 garden"""
from lib import *
from arch import *
from convent import cross_vaults,side_frames
from fort import skel_roof,offs,SH
AT=(-27,240); TR='trim_pietraforte'; PTS=[(-54.5,212.0),(-17,195),(-.6,232.3),(-38.2,249)]; Y1,Y2,H=10.5,17.4,22.4; PC='wall_plaster_cream'
GND=[[-.10,0,.08,.16,.21],[.22,.16,.0,-.16,-.31],[-.36,-.52,-.62,-.72,-.80],[-.80,-.66,-.47,-.27,-.14]]      # street height along each side [M, terrain]
def gh(i,t): return float(np.interp(t,np.linspace(0,1,5),GND[i]))
def L2(p): return np.array([p[0]-AT[0],-(p[1]-AT[1])],float)
def fan(m,g,d,w0,w1,proud,seed,tint=None,n=15):
    """wedge stones whose outer edge runs up to a point over the crown. Returns the ground they take"""
    x0,y0,x1,y1=g.bounds; cx=(x0+x1)/2; r=(x1-x0)/2; ys=y1-r; r+=d; rng=np.random.default_rng(seed); R=lambda t: r+w0+(w1-w0)*(1-abs(1-2*t/pi))**1.6; P=lambda t,q:(cx+q*np.cos(t),ys+q*np.sin(t)); tt=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)
    if m.near:
        e=np.linspace(0,pi,n+1)
        for a,b in zip(e[:-1],e[1:]):
            a+=.007/r; b-=.007/r; c=(a+b)/2; G=[P(a,r),P(a,R(a))]+([P(c,R(c))] if abs(c-pi/2)<.02 else [])+[P(b,R(b)),P(b,r),P(c,r)]; d_=proud*rng.uniform(.85,1.12)
            if m.cine: rec(m,'stone_pietraforte',G,0,d_,'ashlar',tt*quarry(rng,.2),int(rng.integers(1<<30)))
            else: m.extrude(TR,Polygon(G),0,d_,tint=tt*rng.uniform(.90,1.08),smooth=False)
    return unary_union([g.buffer(d+.01),Polygon([P(t,R(t)+.012) for t in np.linspace(0,pi,30)])])
def window(m,x,y,w,h,seed,fanw,fproud,ty=None):
    """two round-headed lights under a round arch, an emblem in the field between; wedge stones to a point"""
    o=bifora(m,x,y,w,h,TR,depth=.62,round_=True,oculus=None); g=o['g']; o['frame']=(TR,.17,.07); r=w/2; ys=y+h-r; z=-.62*.55
    if m.near:
        c=circle(x,ys+r*.60,r*.30,26); m.extrude(TR,c.difference(c.buffer(-.05)),z,z+.10,smooth=True); m.extrude(TR,c.buffer(-.045).difference(c.buffer(-.075)),z,z+.05,smooth=True); m.poly(TR,c.buffer(-.05),z+.006,tint=.72); m.extrude(TR,foil(x,ys+r*.60,r*.185,(5,6,8,3)[seed%4],seed,6),z,z+.075,smooth=True,tint=1.05)      # the roundel with its emblem
        q=g.difference(g.buffer(-.07)).intersection(sbox(-99,y,99,99)); m.extrude(TR,q,-.30,-.12,smooth=True)
    return o,fan(m,g,.17,fanw[0],fanw[1],fproud,seed) if fanw else g.buffer(.2)
def great_cornice(m,L):
    """ten feet high: dentils, egg and dart, leaf brackets under a deep slab, the first of its kind since antiquity"""
    m.box(TR,0,H,-.4,L,H+.55,.10); m.sweep(TR,[(0,0),(.10,0),(.28,.12),(.30,.32),(.12,.42),(.12,.80),(.42,.95),(.50,1.12),(0,1.14)],[(0,H+.5,0),(L,H+.5,0)],caps=False); m.sweep(TR,[(0,0),(1.86,0),(1.92,.20),(2.06,.42),(2.06,.56),(0,.60)],[(-2.0,H+1.86,0),(L+2.0,H+1.86,0)]); m.box(TR,-.42,H+1.55,-.4,L+.42,H+1.88,.42); n=int(round(L/.98))
    pr=Polygon([(.40,1.46),(.40,.98),(.62,1.02),(.95,1.16),(1.38,1.20),(1.62,1.10),(1.74,1.22),(1.76,1.86),(.40,1.86)])
    if m.near:
        q=int(L/.29); [m.box(TR,(k+.18)*L/q,H+.83,.1,(k+.82)*L/q,H+1.05,.34,tint=.96,skip='k') for k in range(q)]
        q=int(L/.42)      # egg and dart on the bed moulding under the dentils
        for k in range(q):
            with m.push(T((k+.5)*L/q,H+.70,.20),RX(-.5)): m.lathe(TR,[(.0,-.13),(.075,-.09),(.11,.0),(.09,.09),(0,.12)],8 if m.cine else 6,scale=(1,.8))
    for k in range(n+1):
        x=k*L/n
        if not m.near: m.box(TR,x-.17,H+1.05,.4,x+.17,H+1.86,1.7,skip='kt'); continue
        with m.push(T(x,H,0),RY(-pi/2)): m.extrude(TR,pr,-.17,.17,back=True,tint=.96+.06*((k*7)%5)/5); m.tube(TR,[(1.62,1.24,-.19),(1.62,1.24,.19)],.10,8); m.tube(TR,[(.56,1.16,-.19),(.56,1.16,.19)],.09,8)
def bench(m,i,L,free):
    """stone seat along the street; its top steps with the ground, always 0.42 to 0.54 m above it"""
    top=lambda x: round((gh(i,x/L)+.48)/.12)*.12; x=0.; S_=[]
    while x<L-.01:
        b=min(L,x+.5); t=top((x+b)/2); ok=not any(f0<(x+b)/2<f1 for f0,f1 in free)
        if ok and S_ and S_[-1][2]==t and abs(S_[-1][1]-x)<1e-6: S_[-1][1]=b
        elif ok: S_.append([x,b,t])
        x=b
    for a,b,t in S_:
        a=next((f1 for f0,f1 in free if f1-.55<a<f1),a); b=next((f0 for f0,f1 in free if f0<b<f0+.55),b); m.box(TR,a,-1.6,0,b,t-.15,.66,skip='kb',tint=.82); n=max(1,int((b-a)/2.3)) if m.near else 1
        for k in range(n): m.box(TR,a+(b-a)*k/n+(.004 if k else 0),t-.15,0,a+(b-a)*(k+1)/n-.004,t+(.006*((k*5+i)%3-1) if m.near else 0),.78,skip='k',tint=(.90,1.0,.95)[(k*7+i)%3],bev=.02 if m.near else 0)
PW,PS,PR_=1.75,5.35,1.70      # passage: half width, springing, rise
def passage(x,y0,n=17): return Polygon([(x-PW,y0),(x+PW,y0)]+[(x+PW*np.cos(t),PS+PR_*np.sin(t)) for t in np.linspace(0,pi,n)])
def leaf_of_gate(m,w,h,s):
    """one leaf of the street door, standing open against the wall of the passage; x from the hinge"""
    g=sbox(0,0,w,h); m.extrude('wood_dark',g,0,.09,back=True,tint=.9)
    if m.near:
        for a in range(4):
            for b in range(int(h/.95)):
                q=sbox(a*w/4+.05,b*.95+.06,(a+1)*w/4-.05,b*.95+.89).intersection(g.buffer(-.05)); m.extrude('wood_dark',q,.09,.125,tint=.75+.3*((a*5+b*3)%7)/7,smooth=False) if q.geom_type=='Polygon' and q.area>.05 else None
        for a in range(5):
            for b in range(int(h/.95)+1):
                p=shapely.Point(min(max(a*w/4,.06),w-.06),b*.95+.03)
                if g.buffer(-.04).contains(p): m.lathe('iron',[(0,0)],3) if False else m.box('iron',p.x-.028,p.y-.028,.09,p.x+.028,p.y+.028,.135,skip='k')
def vault_room(m,x0,x1,z0,z1,y0,ys,r,holes):
    """square room under one cross vault, open to the street. holes: {'f': polygon in the front plane, 'l': in the left wall (its own x runs from the back to the front)}"""
    W,D=x1-x0,z1-z0; k=13 if m.cine else 9 if m.near else 5; U=np.linspace(-1,1,k); X,Z=np.meshgrid(U,U); Y=ys+r*np.maximum(np.sqrt(np.maximum(0,1-X*X)),np.sqrt(np.maximum(0,1-Z*Z))); m.grid(PC,np.stack([x0+W*(X+1)/2,Y,z1-D*(Z+1)/2],2),flip=True)
    lun=lambda w: unary_union([sbox(0,y0,w,ys+.002),Polygon([(w/2-w/2*np.cos(t),ys+r*np.sin(t)) for t in np.linspace(0,pi,25)])]).buffer(0)
    for F,w,h in((wallframe((x0,z0),(x1,z0)),W,None),(wallframe((x1,z0),(x1,z1)),D,None),(wallframe((x1,z1),(x0,z1)),W,'f'),(wallframe((x0,z1),(x0,z0)),D,'l')):
        # each frame looks into the room
        with m.push(F):
            g=lun(w)
            if h: m.poly(PC,g.difference(holes[h]),0); continue
            wall(m,PC,g,[dict(g=round_arch(w*.5,y0,1.25,2.9,12),depth=.3,back='wood_dark',leaves=True,frame=(ST,.2,.07))]); m.box(TR,0,y0-.3,0,w*.5-.95,y0+.46,.5,skip='k'); m.box(TR,w*.5+.95,y0-.3,0,w,y0+.46,.5,skip='k'); m.box(ST,0,ys-.28,0,w,ys-.08,.09,skip='k')
            if m.near: m.extrude(ST,shapely.affinity.translate(shapely.affinity.scale(SH,1.0,1.0,origin=(0,0)),w*.5,ys+1.1),0,.16,smooth=True)
    for sx,sz in((x0,z0),(x1,z0),(x0,z1),(x1,z1)): a,b=sorted((sx,sx+(.34 if sx==x0 else -.34))); c,d=sorted((sz,sz+(.34 if sz==z0 else -.34))); m.box(ST,a,ys-.55,c,b,ys,d)
    m.quad('paving_brick',(x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0))
def inner_court(m,c,u,v,back,yb,off=0.):
    """12 x 12 m: three arches a side on columns, sgraffito frieze with garlands and roundels, two-light windows, an open loggia under the eaves. c centre, u, v its axes, back: direction to the street passage"""
    h=6.; quad=[c-u*h-v*h,c+u*h-v*h,c+u*h+v*h,c-u*h+v*h]; q=side_frames(quad); w=3.2; ys,r,p=5.4,1.70,4.; G1,F1=9.9,17.4; m.poly('paving_flag',Polygon([c+(a*u+b*v)*(h+w) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]),yb,plane='xz')
    for i in range(4):
        a,b=q[i],q[(i+1)%4]; L=12.; d=(b-a)/L; inn=np.array([-d[1],d[0]]); to=-inn@back      # 1 on the side of the street passage
        with m.push(wallframe(a,b,0)):
            op=[round_arch((k+.5)*p,yb,2*r,ys-yb+r,22 if m.near else 8) for k in range(3)]; g=sbox(0,ys-.02,L,7.6).difference(unary_union(op)); m.poly(PC,g,0); m.poly(PC,g,-.5,flip=True)
            for k,o in enumerate(op):
                open_reveal(m,PC,o.intersection(sbox(-9,ys,L+9,99)),-.5,0); cx=(k+.5)*p
                if m.near:
                    for e,t in((.30,.05),(.16,.09)): m.extrude(ST,circle(cx,ys,r+e,34).difference(circle(cx,ys,r,34)).intersection(sbox(-99,ys,99,99)),0,t,smooth=True,back=True)
                    dark=(.34,.32,.30); c_=circle(cx,8.75,.70,28); m.extrude(ST,c_.buffer(.13).difference(c_),0,.10,smooth=True); m.poly('marble_aged',c_,.03)
                    if k!=1: [m.lathe('marble_aged',[(0,0)],3) for _ in()]; [m.tube('marble_aged',[(cx+x0,y0_,.05),(cx+x0*.8+dx,y0_+.34,.09),(cx+x0*.7+dx*1.6,y0_+.58,.06)],[.10,.085,.05],6) for x0,y0_,dx in((-.28,8.28,.05),(.05,8.24,-.06),(.34,8.34,-.1))]; [m.tube('marble_aged',[(cx+x0,y0_,.04),(cx+x0+.01,y0_+.15,.09)],.065,6) for x0,y0_ in((-.20,8.92),(-.02,8.90),(.16,9.0))]
                    else: m.extrude('marble_aged',shapely.affinity.translate(SH,cx,8.77),.03,.12,smooth=True)
                    for s in(-1,1): X=np.linspace(0,1,9); m.tube('wall_plaster_white',[(cx+s*(.84+1.16*t),9.15-.62*np.sin(pi*t*.5)-.0*t,.03) for t in X],[.05+.05*np.sin(pi*t) for t in X],5,tint=(.95,.92,.85)); m.tube('wall_plaster_white',[(cx+s*.84,9.15,.03),(cx+s*.95,8.7,.03),(cx+s*.9,8.3,.03)],[.03,.04,.01],5,tint=(.9,.87,.8))
            m.poly('wall_plaster_grey',sbox(0,7.6,L,G1).difference(unary_union([circle((k+.5)*p,8.75,.69,28) for k in range(3)])) if m.near else sbox(0,7.6,L,G1),.0,tint=(.50,.47,.43))
            for y_,o_ in((7.55,.16),(9.85,.42)): m.sweep(ST,[(0,0),(o_*.35,.03),(o_*.6,.18),(o_,.26),(o_,.36),(0,.40)],[(0,y_,0),(L,y_,0)])
            for k in range(3): column(m,ST,k*p,-.25,yb,ys,.30,seg=18 if m.cine else 14 if m.near else 7,cap='corinthian' if m.near else 'doric'); m.box(ST,k*p-.44,ys-.14,-.69,k*p+.44,ys+.02,.19) if m.near else None
            # first floor: small squared stones, three windows
            ops=[]; tk=[]
            for k in range(3): o,t=window(m,(k+.5)*p,10.32,1.9,3.9,i*3+k,(.48,.78) if m.near else None,.02); ops.append(o); tk.append(t)
            wall(m,PF,sbox(0,G1+.3,L,16.9),ops,tint=(.80,.79,.78)); blocks(m,PF,sbox(0,G1+.36,L,16.85),tk,ch=(.20,.24),bl=(.42,.60),proud=(.004,.010),bevel=.005,joint=.012,seed=900+i,tint=(.84,.83,.82),true=True,film=((.20,.24),(.42,.60)))
            m.sweep(ST,[(0,0),(.1,.04),(.22,.18),(.30,.34),(0,.40)],[(0,16.85,0),(L,16.85,0)]); m.box(PC,0,17.2,-.34,L,18.2,-.02); m.box(ST,-.02,18.2,-.42,L+.02,18.34,.05)
            for k in range(4): column(m,ST,k*3.,-.19,18.34,21.3,.155,seg=12 if m.near else 6,cap='ionic' if m.near else 'doric')
            m.box('wood_dark',-.1,21.3,-.36,L+.1,21.62,-.02); m.box(PC,0,21.62,-.34,L,22.55,0); m.quad('wood_dark',(-w,21.66,-w),(L+w,21.66,-w),(L+w,21.66,-.3),(-w,21.66,-.3)); m.quad('paving_brick',(-w,17.3,0),(L+w,17.3,0),(L+w,17.3,-w),(-w,17.3,-w)); m.quad('wood_dark',(0,22.28,0),(L,22.28,0),(L,22.28,.9),(0,22.28,.9))
            if m.near: [m.box('wood_dark',x-.06,22.12,-.1,x+.06,22.29,.86,skip='k') for x in np.arange(.3,L,.5)]; [m.box('wood_dark',x-.07,21.46,-w,x+.07,21.66,-.3) for x in np.arange(-w+.3,L+w,.62)]
            # the walk: vaults and back wall
            cross_vaults(m,L,w-.4,3,ys,r+.16); [m.quad(PC,(x0,7.3,-w),(x1,7.3,-w),(x1,7.3,0),(x0,7.3,0)) for x0,x1 in((-w,0),(L,L+w))]; [m.box(ST,k*p-.17,ys-.55,-w,k*p+.17,ys-.1,-w+.3,skip='k') for k in range(4)]
            with m.push(T(-w,0,-w)):
                W_=L+2*w; mid=W_/2; o=[dict(g=round_arch(x,yb,1.3,2.8,12),depth=.3,back='wood_dark',leaves=True,frame=(ST,.2,.06)) for x in(mid-4,mid+4)]
                if to>.5: m.poly(PC,sbox(0,yb,W_,7.6).difference(unary_union([passage(mid+off*(d@u),yb)]+[q_['g'] for q_ in o])),0); [(m.poly('wood_dark',q_['g'],-.05)) for q_ in o]
                else: wall(m,PC,sbox(0,yb,W_,7.6),o+[dict(g=round_arch(mid,yb,2.4,4.6,16),depth=.4,back='wood_dark',leaves=True,frame=(ST,.28,.08))])
                wall(m,PC,sbox(0,17.3,W_,21.66),[dict(g=rect(x,17.32,.95,2.1),depth=.25,back='wood_dark',frame=(ST,.14,.04)) for x in(mid-4.4,mid,mid+4.6)])
def garden(m,P):
    """walled garden to the west, its battlements known from the sources, the plan an estimate; the old houses of the family to the north"""
    A=[L2(p) for p in((-54.5,212.0),(-65.7,217.4),(-61.7,236.6),(-56.5,255.3),(-38.2,249))]; mt='wall_plaster_ochre'
    for i in range(4):
        a,b=A[i+1],A[i]; L=np.hypot(*(b-a)); y0=-.5 if i==0 else -.95
        with m.push(wallframe(a,b,0) if i<3 else wallframe(b,a,0) if False else wallframe(a,b,0)):
            o=[dict(g=round_arch(L*.55,y0+.2,2.2,3.5,14),depth=.35,back='wood_dark',leaves=True,frame=(ST,.3,.07))] if i==1 else []
            wall(m,mt,sbox(0,-2.2,L,4.3),o,tint=(.9,.88,.84)); m.quad(mt,(L,-2.2,-.45),(0,-2.2,-.45),(0,4.3,-.45),(L,4.3,-.45),tint=(.9,.88,.84)); blocks(m,PF,sbox(0,-1.3,L,.6),[q['g'].buffer(.3) for q in o],seed=60+i,ch=(.3,.42),bl=(.5,1.2),proud=(.015,.05)); m.box(mt,0,4.3,-.45,L,4.31,0); n=int(L/2.0)
            for k in range(n): x=(k+.5)*L/n; m.box(mt,x-.52,4.3,-.42,x+.52,5.25,-.03,tint=.88+.12*((k*5)%4)/4); m.box(ST,x-.58,5.25,-.48,x+.58,5.34,.03)
    c=(A[0]+A[1]+A[2]+A[3]+A[4])/5; u=(A[3]-A[1])/np.hypot(*(A[3]-A[1])); v=np.array([-u[1],u[0]]); area=Polygon(A).buffer(-.5); gr=shapely.ops.triangulate(shapely.MultiPoint([(0,0)])) if False else None
    yg=lambda p:-.42-.012*((p-A[0])@u)      # falls to the north with the street
    def flat(mat,g,dy,tint=None):
        for q in(g.geoms if hasattr(g,'geoms') else [g]):
            if q.area<.1: continue
            t,f=tri(q); m.add(mat,[(x,yg(np.array([x,z]))+dy,z) for x,z in t],[(a_,b_,c_) if (t[b_]-t[a_])[0]*(t[c_]-t[a_])[1]-(t[b_]-t[a_])[1]*(t[c_]-t[a_])[0]<0 else (a_,c_,b_) for a_,b_,c_ in f],tint=tint)
    flat('sand',area,0); cross=[shapely.LineString([c-u*60,c+u*60]).buffer(1.1),shapely.LineString([c-v*60+u*0,c+v*60]).buffer(1.0),circle(*c,2.6,20)]; beds=area.buffer(-1.5).difference(unary_union(cross))
    for g in beds.geoms:
        flat('grass',g.buffer(-.3),.09); e=g.difference(g.buffer(-.34)); rng=np.random.default_rng(int(g.area)); R=np.array(g.buffer(-.17).segmentize(.22 if m.near else 1.2).exterior.coords)[:-1]; n=len(R)      # clipped box round each bed, not quite even
        if m.near:
            T_=np.roll(R,-1,0)-np.roll(R,1,0); N_=np.c_[-T_[:,1],T_[:,0]]/np.maximum(np.hypot(*T_.T),1e-6)[:,None]; h_=.46+.05*np.sin(np.arange(n)*.31)+rng.normal(0,.025,n); pr=[(-.19,0),(-.21,.55),(-.13,.96),(.13,1.0),(.21,.5),(.19,0)]
            M_=np.array([[(R[i%n]+N_[i%n]*(a+rng.normal(0,.012)*(b>0))).tolist()+[yg(R[i%n])+h_[i%n]*b+rng.normal(0,.012)*(b>0)] for i in range(n)] for a,b in pr]); M_=np.concatenate([M_,M_[:,:1]],1); M_=M_[:,:,[0,2,1]]; m.grid('grass',M_,tint=(.42,.50,.36),flip=True)
    with m.push(T(c[0],yg(c),c[1])): m.lathe(ST,[(1.5,0),(1.5,.2),(1.05,.22),(.95,.35),(.50,.5),(.42,1.5),(.62,1.62),(.66,1.8),(0,1.8)],8,smooth=False)      # the pedestal of Donatello's Judith, empty: she stands before the Signoria since 1495
    if m.near:
        for s in(-1,1):
            for k in range(4):
                p=c+u*(k-1.5)*7.3+v*s*1.55
                if area.buffer(-.6).contains(shapely.Point(p)):
                    with m.push(T(p[0],yg(p)+.09,p[1])): m.lathe('terracotta',[(.20,0),(.26,.30),(.30,.46),(.34,.47),(.34,.53),(.27,.53),(.25,.44),(0,.44)],14)
    # houses north of the palace, where Via Larga and Via de' Ginori run on: nothing recorded, ordinary plots
    a,b=L2((-.9,232.9)),L2((15.3,262.5)); d=(b-a)/np.hypot(*(b-a))
    with m.push(T(0,-.55,0)): row(m,a+d*.3,b,4101,depth=12.5,hr=(10.5,14.5),wr=(6.2,9.4))
    a,b=L2((-50.2,284.6)),L2((-56.9,256.0))
    with m.push(T(0,-.85,0)): row(m,a,b,4102,depth=10,hr=(8.5,12.5),wr=(5.2,7.6))
    a,b=L2((12.6,263.9)),L2((-49,286.3))      # yard walls between their courts
def medici(m):
    P=[L2(p) for p in PTS]; c=sum(P)/4; V=[(P[(i+1)%4]-P[i]) for i in range(4)]; Ls=[float(np.hypot(*v)) for v in V]; m.pane='rondel'
    u=V[1]/Ls[1]; v=np.array([-u[1],u[0]])                       # u: north along Via Larga, v: towards the street
    for i in range(4):
        L=Ls[i]; n=10; p=L/n; X=[(k+.5)*p for k in range(n)]; street=i<2; A=[L-p] if i==0 else [p,5*p,9*p] if i==1 else []
        with m.push(wallframe(P[i],P[(i+1)%4],0)):
            # ---- ground floor
            o=[]; free=[]; tk=[]
            for k,x in enumerate(A):
                y0=gh(i,x/L)+.14; g=round_arch(x,y0,4.3,8.0-y0,26 if m.near else 12); shut=i==1 and k==2; o.append(dict(g=g,depth=.85 if shut else 1.0,back='wood_dark' if shut else None,leaves=shut)); tk.append(arched(g,1.62)); free.append((x-2.45,x+2.45)); m.box(TR,x-2.4,y0-1.6,-1.0,x+2.4,y0,.34,skip='b',tint=.85)
                if m.near:
                    voussoirs(m,TR,g,19,1.6,.27,tint=(.87,.84,.79),seed=40+k+i*5); q=g.difference(g.buffer(-.20)).intersection(sbox(-99,y0+.01,99,99)); m.extrude(TR,q,-.62,-.22,smooth=True,back=True)
            busy=lambda x: any(abs(x-a)<4.2 for a in A)
            if street:
                for k,x in enumerate(X):
                    if not busy(x): o.append(dict(g=rect(x+(.25 if k%2 else -.15),6.95,1.15,1.45),depth=.75,frame=(TR,.13,.05)))
                    if not busy(x) and k in((1,4,6) if i==0 else (2,7)): o.append(dict(g=rect(x-.6,2.5,.55,.62),depth=.6,frame=(TR,.10,.04)))
            else: o+=[dict(g=rect(x+(.5*((k*7)%3-1)),5.9 if k%3 else 2.6,.95,1.3),depth=.5,frame=(ST,.13,.04)) for k,x in enumerate(X) if (k*5+i)%4 and k not in(5,)]; o+=[dict(g=round_arch(X[5],gh(i,.55)+.15,2.5,4.4,16),depth=.5,back='wood_dark',leaves=True,frame=(ST,.3,.08))]
            lo=min(GND[i])-.9; wall(m,PF if street else 'stone_rubble',sbox(0,-2.6,L,Y1),o)
            tk+=[q['g'].buffer(.16,join_style=2) for q in o if q['g'].area<4]+([q['g'].buffer(.02) for q in o if q['g'].area>4])
            if street: blocks(m,PF,sbox(-.24,lo,L+.24,Y1-.44),tk,seed=240+i*7,true=True,ch=(.50,.70),bl=(.80,2.0),proud=(.20,.35),joint=.05,film=((.50,.70),(.80,2.0)),mend=.15); bench(m,i,L,free)
            # ---- first floor: flat blocks with cut channels; second floor: smooth, hardly a joint
            for s,(y0,y1) in enumerate(((Y1,Y2),(Y2,H))):
                o=[]; tk=[]; near_street=street or i==2
                for k,x in enumerate(X):
                    if street or i==2 and k<3: q,t=window(m,x,y0+.04,2.1 if s==0 else 2.0,3.95 if s==0 else 3.35,i*31+s*11+k,((.62,1.2) if s==0 else (.60,.95)) if m.near else None,.034 if s==0 else .008); o.append(q); tk.append(t)
                    elif (k*3+s+i)%5: o.append(dict(g=rect(x+.3*((k*5+s)%3-1),y0+1.3+.2*(k%2),1.1,1.95 if s==0 else 1.6),depth=.4,frame=(ST,.16,.05),back='glass_dark')); tk.append(o[-1]['g'].buffer(.18,join_style=2))
                wall(m,PF if near_street else 'wall_plaster_ochre',sbox(0,y0,L,y1),o,tint=None if near_street else (.86,.82,.76)); bx=sbox(0,y0+.02,L,y1-(.45 if s==0 else .01))
                if near_street and m.cine: masonry(m,PF,bx,tk,*(((.40,.47),(.75,1.55),(.028,.036)) if s==0 else ((.36,.50),(.8,1.6),(.003,.008))),300+i*7+s,None,.030 if s==0 else .005,0,'ashlar',.25)
                elif near_street: blocks(m,PF,bx,tk,seed=300+i*7+s,true=True,**(dict(ch=(.40,.47),bl=(.75,1.55),proud=(.028,.036),bevel=.008,joint=.032) if s==0 else dict(ch=(.36,.50),bl=(.8,1.6),proud=(.002,.006),bevel=.003,joint=.005)))
            for y in(Y1,Y2):
                m.sweep(TR,[(0,0),(.20,.05),(.24,.16),(.33,.28),(.33,.37),(0,.42)],[(0,y-.42,0),(L,y-.42,0)]); q=int(L/.24); [m.box(TR,(k+.2)*L/q,y-.57,0,(k+.8)*L/q,y-.40,.17,skip='kt') for k in range(q)] if m.near and i<3 else None
            great_cornice(m,L)
            if m.near and street:      # rings for horses, holders for torches and banners
                for x in np.arange(p*.5,L,p):
                    if any(abs(x-a)<2.5 for a in A): continue
                    y=gh(i,x/L)+1.75; m.tube('iron',[(x,y,.1),(x,y,.42)],.022,6); m.tube('iron',[(x+.085*np.cos(t),y-.10+.085*np.sin(t),.42) for t in np.linspace(0,2*pi,13)],.012,6); m.tube('iron',[(x+p/2-.0,5.3,.1),(x+p/2,5.3,.52),(x+p/2,5.42,.56)],.022,6); m.tube('iron',[(x+p/2+.07*np.cos(t),5.5,.60+.07*np.sin(t)) for t in np.linspace(0,2*pi,11)],.012,5)
                [m.tube('iron',[(k*p,y,.02),(k*p,y,.30),(k*p,y+.14,.36)],.016,5) for k in range(1,n) for y in(Y1+2.6,Y2+2.2)]
            if i==1:
                # ---- corner loggia, one cross vault; its left wall is the inside of the wall on Via de' Gori
                y0=gh(1,.1)+.14; h0=round_arch(p,y0,4.3,8.0-y0,26 if m.near else 12); w=6.75; x1,z0=1.0+w,-1.0-w; a0=round_arch(w+1.0-Ls[0]/n,gh(0,.9)+.14,4.3,8.0-gh(0,.9)-.14,26 if m.near else 12)      # frames of the inside walls run the other way round
                f=shapely.affinity.scale(shapely.affinity.translate(h0,-x1,0),-1,1,origin=(0,0)); l=shapely.affinity.translate(a0,0,0); l=shapely.affinity.translate(round_arch(0,gh(0,.9)+.14,4.3,8.0-gh(0,.9)-.14,26 if m.near else 12),Ls[0]/n-1.0,0)
                vault_room(m,1.0,x1,z0,-1.0,min(y0,gh(0,.9)+.14),5.4,3.05,dict(f=f,l=l))
                # ---- passage to the court, both leaves of the door open
                xc=5*p; y0=gh(1,.5)+.14; D=(Ls[0]-12)/2-3.2; r=PW; k_=17 if m.near else 9; PR=[(xc+r,y0)]+[(xc+r*np.cos(t),PS+PR_*np.sin(t)) for t in np.linspace(0,pi,k_)]+[(xc-r,y0)]; m.poly(PC,round_arch(xc,y0,4.3,8.0-y0,22).difference(passage(xc,y0)),-1.0); m.box('wood_dark',xc-r,PS-.16,-1.12,xc+r,PS+.10,-.86)
                zz=np.linspace(-1.0,-D-.05,8 if m.near else 2); gr=np.array([[(a,b,z) for a,b in PR] for z in zz]); m.grid(PC,gr,flip=False); m.quad('paving_brick',(xc-r,y0,-1.0),(xc+r,y0,-1.0),(xc+r,y0,-D-.05),(xc-r,y0,-D-.05))
                for s in(-1,1):
                    with m.push(T(xc+s*(r-.02),y0+.02,-1.08),*( (RY(pi/2),) if s<0 else (RY(-pi/2),S(-1,1,1)))): leaf_of_gate(m,1.72,PS-.2-y0,s)
                    m.box(TR,*sorted((xc+s*r,xc+s*(r-.5)))[:1],y0,-D+.6,sorted((xc+s*r,xc+s*(r-.5)))[1],y0+.47,-4.2)
    m.pane=None; inner_court(m,c,u,v,v,gh(1,.5)+.14,float((P[1]+V[1]*.5-c)@u))
    C=[c+(a*u+b*v)*5.1 for a,b in((-1,1),(1,1),(1,-1),(-1,-1))]; C=C if area2(np.array(C))*area2(np.array(P))>0 else C[::-1]; skel_roof(m,[tuple(q) for q in offs(P,2.1)],[tuple(q) for q in C],y=H+2.47,k=.33,hy=22.36)
    # the arms on the south-east corner: the shield is bare since the family was driven out in 1494 [E]
    nn=lambda w:np.array([-w[1],w[0]])/np.hypot(*w); b=nn(V[0])+nn(V[1]); b/=np.hypot(*b); M=np.eye(4); M[:3,2]=(b[0],0,b[1]); M[:3,0]=np.cross((0,1,0),M[:3,2]); M[:3,3]=(P[1][0],15.15,P[1][1])
    with m.push(M):
        s=shapely.affinity.scale(SH,1.55,1.75,origin=(0,0)); m.extrude(TR,s.buffer(.17),-.75,.10,smooth=True,tint=.95); m.extrude(TR,s,.0,.24,smooth=True,tint=1.05)
        if m.near: m.extrude(TR,s.buffer(-.04).difference(s.buffer(-.13)),.24,.29,smooth=True); [m.tube(TR,[(q*.25,1.15,.12),(q*.7,1.55,.16),(q*1.05,1.35,.12),(q*.98,1.05,.08)],[.07,.08,.07,.04],7) for q in(-1,1)]; [m.tube(TR,[(q*.85,-.5,.1),(q*1.02,-.95,.12),(q*.72,-1.3,.10),(q*.3,-1.42,.12)],[.05,.08,.07,.05],7) for q in(-1,1)]
    garden(m,P)
if __name__=='__main__': m=Mesh(int(sys.argv[1]) if len(sys.argv)>1 else 0); medici(m); D=merged(m); print(sum(len(v[4]) for v in D.values())); [print(k,len(v[4])) for k,v in D.items()]
