"""Mercato Vecchio and the lions, April 1505 (docs/STREET_LIFE.md): the butchers' open hall, burnt December 1502, built again February 1503 [L], so its oak is two years old and pale;
Donatello's Plenty on her column with two bell rods [G] and the iron for prisoners, there since 1 June 1504 [L]; the walled yard of the Republic's lions behind the palace [L], its form estimated. Registered in kit.py."""
from goods import *
OAK=np.array((2.3,1.9,1.35)); RED=np.array((1.15,.34,.26)); FAT=np.array((1.35,1.12,.88)); CD='cured'; FE='iron'
def beam(m,a,b,w,h,rng,t=1.): d=np.subtract(b,a); board(m,GR,a,b,w,h,rng,up=(0,1,0) if abs(d[1])<.9*np.linalg.norm(d) else (0,0,1),n=5,tint=OAK*t*rng.uniform(.82,1.12),bow=.012)
def carcass(m,x,y,z,rng,l=1.3,ox=True,ry=0.):
    """half a beast on its hook, the cut side with ribs and fat"""
    n=14 if m.near else 5; t=np.linspace(0,1,n); w=l*np.interp(t,[0,.10,.28,.45,.70,.88,1],[.03,.10,.19,.16,.20,.17,.07]); c=RED*rng.uniform(.8,1.15); a=np.linspace(0,pi,9 if m.near else 5)
    with m.push(T(x,y,z),RY(ry),RZ(rng.normal(0,.02))):
        G=np.array([[(w[i]*np.cos(q)*(1+.05*np.sin(i*1.7+q*3)),-l*s,w[i]*.55*np.sin(q)) for q in a] for i,s in enumerate(t)]); m.grid(PL,G,tint=FAT*c*[.9,1.5,1.5]); F=np.array([[(w[i]*u,-l*s,-.012-.05*w[i]*(1-u*u)*(.3<s<.85)) for u in np.linspace(-1,1,7 if m.near else 3)] for i,s in enumerate(t)]); m.grid(PL,F,tint=c)
        if m.near:
            for k in range(8 if ox else 6): s=.42+.055*k; W=np.interp(s,t,w); m.tube(PL,[(-W*.75,-l*(s-.02),-.012),(-W*.1,-l*s,-.05),(W*.80,-l*(s+.03),-.010)],.011,5,tint=FAT)
            m.tube(PL,[(-w[i]*.93,-l*s,-.006) for i,s in enumerate(t)],.014,5,tint=FAT*1.05)
        m.tube(FE,[(0,.10,0),(.03,.02,0),(0,-.05,.02)],.010,5); m.tube(PL,[(0,-l*.97,0),(.02,-l*1.08,.02)],[.05,.03],6,tint=FAT)
def block(m,x,z,rng,r=.34):
    """a length of tree on three legs, hollowed by the cleaver, which stands in it"""
    h=.44; n=18 if m.near else 7; [m.tube(GR,[(x+.20*np.cos(a),.40,z+.20*np.sin(a)),(x+.29*np.cos(a),0,z+.29*np.sin(a))],.038,7 if m.near else 4,tint=OAK*.7) for a in rng.uniform(0,2)+np.arange(3)*2.09]
    with m.push(T(x,.38,z)): m.lathe(GR,[(0,0),(r*.97,0),(r,h*.5),(r*.985,h-.01),(r*.90,h+.012),(r*.4,h-.02),(0,h-.03)],n,tint=OAK*rng.uniform(.6,.8)*[1,.86,.8]); [m.tube(FE,[(r*1.01*np.cos(a),q,r*1.01*np.sin(a)) for a in np.linspace(0,2*pi,n+1)],.010,4) for q in(.09,.34)]
    if m.near:
        with m.push(T(x+rng.uniform(-.1,.1),.79,z+rng.uniform(-.1,.1)),RY(rng.uniform(0,6)),RZ(.35)): m.box(FE,-.003,-.02,-.12,.003,.10,.08,tint=(1.6,1.6,1.6)); m.tube(GR,[(0,.075,.08),(0,.10,.24)],.014,6,tint=(1.3,1,.7))
        [lump(m,PL,(x+rng.uniform(-.2,.2),.83,z+rng.uniform(-.2,.2)),rng.uniform(.04,.085),rng,RED*rng.uniform(.8,1.3),(1.3,.5,1),.2,8) for _ in range(3)]
def table(m,x,z,w,rng,d=.8):
    for i in range(4): q=z-d/2+d/4*(i+.5); board(m,GR,(x-w/2+rng.normal(0,.03),.86,q),(x+w/2+rng.normal(0,.03),.86,q),d/4-.006,.055,rng,tint=OAK*.72*[1,.88,.82])
    for s in(-1,1): board(m,GR,(x+s*(w/2-.25),.80,z-d/2+.03),(x+s*(w/2-.25),.80,z+d/2-.03),.10,.07,rng,tint=OAK*.8); [board(m,GR,(x+s*(w/2-.25),0,z+q*(d/2-.08)),(x+s*(w/2-.25),.78,z+q*(d/2-.10)),.09,.09,rng,up=(1,0,0),tint=OAK*.8) for q in(-1,1)]
    if not m.near: return
    for _ in range(int(w*4)):
        k=rng.integers(5); px,pz=x+rng.uniform(-w/2+.15,w/2-.15),z+rng.uniform(-d/2+.12,d/2-.12); c=RED*rng.uniform(.75,1.3)
        if k<2: lump(m,PL,(px,.93,pz),rng.uniform(.07,.14),rng,c,(1.5,.55,1),.18,10); lump(m,PL,(px+.02,.965,pz),.06,rng,FAT,(1.5,.4,1.2),.2,7)
        elif k==2: a=rng.uniform(0,3); [m.tube(PL,[(px+.045*i*np.cos(a),.90,pz+.045*i*np.sin(a)),(px+.045*i*np.cos(a)-.06*np.sin(a),.98,pz+.045*i*np.sin(a)+.06*np.cos(a)),(px+.045*i*np.cos(a)-.16*np.sin(a),.92,pz+.045*i*np.sin(a)+.16*np.cos(a))],.016,5,tint=c*[1,1.3,1.3]) for i in range(5)]
        elif k==3: lump(m,PL,(px,.97,pz),.10,rng,(1.15,.88,.66),(.85,.9,1.3),.10,12); [lump(m,PL,(px+s*.06,1.04,pz-.07),.035,rng,(1.1,.8,.6),(1,.5,1.2),.1,6) for s in(-1,1)]; lump(m,PL,(px,.95,pz+.13),.05,rng,(1.15,.75,.6),(1,1,1),.05,7)      # a pig's or calf's head
        else: m.tube(CD,[(px-.16,.905,pz),(px,.915,pz+.05),(px+.15,.905,pz-.02)],.022,7,tint=(1.1,.5,.4))
def tiles(m,a,b,top,rng,p=.235,ex=.36,L=.46,r=.088):
    """cover tiles in rows up a slope, each a little off its place, some slipped, a few darker: eave a->b, top: any point of the ridge"""
    u=(b-a)/np.linalg.norm(b-a); W=np.linalg.norm(b-a); v=top-a; v=v-(v@u)*u; H_=np.linalg.norm(v); v/=H_; n=np.cross(u,v); n=n if n[1]>0 else -n; K=int(W/p); J=int((H_-.05)/ex); i,j=np.meshgrid(np.arange(K),np.arange(1,J+1)); i=i.ravel(); j=j.ravel(); N=len(i); wave=.012*np.sin(i*.37+rng.uniform(0,6))+.010*np.sin(j*.9+i*.11)
    x=(i+.5)*W/K+rng.normal(0,.006,N)+.010*np.sin(j*.7+rng.uniform(0,6)); y=j*ex-.06+rng.normal(0,.010,N)-.07*(rng.random(N)<.02); w=rng.normal(0,.018,N); tl=rng.normal(0,.006,N); th=np.linspace(0,pi,7); P=[]
    for y_,r_,h_ in((0,r,.030),(L,r*.84,.012)):
        c=a+(x+w*y_)[:,None]*u+(y+y_)[:,None]*v+(h_+wave+tl)[:,None]*n; P.append(c[:,None]+r_*np.cos(th)[None,:,None]*u+r_*.92*np.sin(th)[None,:,None]*n)
    lip=P[0]+(-.004*v)[None,None]-.014*(np.cos(th)[None,:,None]*u+np.sin(th)[None,:,None]*n); P=np.stack([lip,P[0],P[1]],1); M=7; I=np.arange(3*M).reshape(3,M); F=np.concatenate([np.stack([I[q,:-1],I[q,1:],I[q+1,1:]],1) for q in(0,1)]+[np.stack([I[q,:-1],I[q+1,1:],I[q+1,:-1]],1) for q in(0,1)]); F=(F[None]+3*M*np.arange(N)[:,None,None]).reshape(-1,3); P=P.reshape(-1,3); g=np.cross(P[F[0,1]]-P[F[0,0]],P[F[0,2]]-P[F[0,0]]); q=len(F)//N; g=np.cross(P[F[:q,1]]-P[F[:q,0]],P[F[:q,2]]-P[F[:q,0]]).sum(0); F=F if g@n>0 else F[:,::-1]
    t=rng.uniform(.80,1.16,N)*np.where(rng.random(N)<.06,.72,1); t=t[:,None]*np.array([1,1,1])*(1+rng.normal(0,.03,(N,1))*[1,0,-1]); m.add('roof_coppo__edge',P,F,tint=np.repeat(t,3*M,0))
def beccherie(m):
    """nineteen by fourteen metres, four rows of oak posts on stone feet, open trusses, a plain ridge roof with tiles laid one by one; stalls in four rows"""
    W,D,H=19.,14.,3.7; rng=R_(4101); X=np.linspace(-W/2+.3,W/2-.3,6); Z=(-D/2+.3,-D/6,D/6,D/2-.3)
    m.box('paving_flag',-W/2-.2,-.6,-D/2-.2,W/2+.2,.14,D/2+.2,bev=.02); [m.box(PF,-W/2-.5,-.6,s*(D/2+.35)-.17,W/2+.5,.02,s*(D/2+.35)+.17) for s in(-1,1)]
    with m.push(T(0,.14,0)):
        for x in X:
            for z in Z:
                with m.push(T(x,0,z),RY(rng.normal(0,.02))): m.lathe(PF,[(0,0),(.27,0),(.27,.30),(.20,.42),(0,.42)],8 if m.near else 4,a0=pi/8,a1=2*pi+pi/8,smooth=False); board(m,GR,(0,.40,0),(rng.normal(0,.012),H,rng.normal(0,.012)),.25,.25,rng,up=(0,0,1),tint=OAK,bow=.01)
                if m.near:
                    for s in(-1,1):
                        if abs(x+s*1.0)<W/2: beam(m,(x+s*.10,H-.95,z),(x+s*.85,H-.08,z),.11,.13,rng)
                        if abs(z+s*1.0)<D/2: beam(m,(x,H-.95,z+s*.10),(x,H-.08,z+s*.85),.11,.13,rng)
        for z in Z: [beam(m,(X[i]-.2,H+.12,z),(X[i+1]+.2,H+.12,z),.22,.26,rng) for i in range(5)]
        for x in X: beam(m,(x,H+.36,-D/2-.5),(x,H+.36,D/2+.5),.20,.24,rng)
        R_h=3.1; yr=H+.50; ov=1.0; hw=D/2+ov; slp=R_h/hw; top=lambda z: yr+R_h*(1-abs(z)/hw)      # underside of the roof
        if m.near:
            for x in X: beam(m,(x,H+.45,0),(x,yr+R_h-.35,0),.18,.18,rng); [beam(m,(x,H+.42,s*(D/2)),(x,yr+R_h-.30,s*.05),.17,.19,rng) for s in(-1,1)]; [beam(m,(x,H+.9,s*.1),(x,top(s*3.4)-.42,s*3.4),.12,.14,rng) for s in(-1,1)]
            for s in(-1,1):
                for zz in(1.9,3.9,5.9): L=W/2+ov-.1; beam(m,(-L,top(zz)-.20,s*zz),(L,top(zz)-.20,s*zz),.13,.15,rng)
                for x in np.arange(-W/2-.7,W/2+.8,.62):
                    beam(m,(x,top(hw)-.10,s*(hw-.05)),(x,top(.05)-.10,s*.05),.09,.11,rng)
        gable(m,-W/2,W/2,-D/2,D/2,yr+.02+ov*slp,R_h-ov*slp,ov,ends=None,rover=ov)
        if m.cine: [tiles(m,np.array((-s*(W/2+ov),yr+.02,s*hw)),np.array((s*(W/2+ov),yr+.02,s*hw)),np.array((0,yr+.02+R_h,0.)),rng) for s in(1,-1)]
        a_=(-(W/2+ov),yr+R_h-.03,0); b_=(W/2+ov,yr+R_h-.03,0); c4=[(-W/2-ov,yr-.03,hw),(W/2+ov,yr-.03,hw),(W/2+ov,yr-.03,-hw),(-W/2-ov,yr-.03,-hw)]      # boards on the rafters, seen from below
        for q in((c4[0],a_,b_,c4[1]),(c4[2],b_,a_,c4[3])): q=np.array(q); u=q[-1]-q[0]; u/=np.linalg.norm(u); nn=np.cross(q[1]-q[0],q[2]-q[0]); v=np.cross(nn/np.linalg.norm(nn),u); m.add(BR,q,[[0,1,2],[0,2,3]] if len(q)==4 else [[0,1,2]],UV=np.c_[(q-q[0])@u,(q-q[0])@v],tint=OAK*.55)
        for r,z in enumerate((-4.55,-1.4,1.4,4.55)):
            s=1 if r%2 else -1
            for i in range(5):
                if (r,i) in((1,3),(3,0)): continue       # two places stand empty today
                x=(X[i]+X[i+1])/2; table(m,x-.25,z+s*.35,2.3,rng); block(m,x+1.32,z+s*.25,rng)
                beam(m,(X[i],2.45,z-s*.55),(X[i+1],2.45,z-s*.55),.09,.11,rng); [beam(m,(q,0,z-s*.55),(q,2.5,z-s*.55),.09,.09,rng) for q in(X[i]+.25,X[i+1]-.25)]
                for k in range(rng.integers(2,6)): ox=rng.random()<.4; carcass(m,X[i]+.5+k*.58+rng.normal(0,.04),2.30,z-s*.55,rng,rng.uniform(1.25,1.5) if ox else rng.uniform(.75,1.0),ox,rng.normal(0,.5)+(pi if s>0 else 0))
                if m.near and rng.random()<.5: sack(m,x-1.1,0,z-s*.2,rng,.5,(.9,.75,.5))
                if rng.random()<.45:
                    with m.push(T(x+.2,0,z-s*.25)): m.lathe(DK,[(0,.06),(.22,.06),(.27,.36),(.25,.36),(.21,.09)],12 if m.near else 6,tint=(1.6,1.3,1))
        [lump(m,GR,(rng.uniform(-8.5,8.5),.0,rng.uniform(-6,6)),rng.uniform(.3,.8),rng,(2.4,2.0,1.4),(1.5,.03,1),.25,9) for _ in range(16 if m.near else 0)]      # sawdust
def dovizia(m):
    """column of Plenty, 1431, Donatello's figure in pietra serena (lost 1721). Two iron rods up the shaft to two bells; lower down the iron that holds the condemned, empty today"""
    for k in range(4 if m.near else 2): r=2.0-.38*k; m.box(PF,-r,k*.24-.5*(k==0),-r,r,(k+1)*.24,r,skip='b',bev=.02)
    column(m,'stone_travertine',0,0,.96,9.4,.44,seg=28 if m.near else 8,cap='ionic'); m.box(PF,-.55,9.4,-.55,.55,9.75,.55)
    with m.push(T(0,9.75,0)):
        if not carved_figure(m,'dovizia',0,.14,0,2.4,'trim_serena'): from kit import statue; statue(m,0,0,0,2.5,'stone_serena',7)
        None if m.near and os.path.exists(STATUES+'dovizia.npz') else m.lathe('stone_serena',[(0,2.42),(.2,2.45),(.36,2.68),(.33,2.7),(.24,2.86),(0,2.92)],12); m.tube('stone_serena',[(.36,1.2,.2),(.5,1.7,.15),(.44,2.1,.1)],[.05,.12,.2],8)
    for s in(-1,1):
        m.tube(FE,[(s*.50,1.75,.05),(s*.475,5,.04),(s*.45,8.72,.03),(s*.62,8.95,.03),(s*.98,8.95,.03)],.014,6); m.tube(FE,[(s*.40,8.35,0),(s*1.16,9.02,0)],.022,6); m.tube(FE,[(s*.40,9.05,0),(s*1.20,9.05,0)],.026,6); m.tube(FE,[(s*.50,1.75,.05),(s*.53,1.62,.16),(s*.50,1.55,.05)],.012,6)
        with m.push(T(s*1.02,8.42 if s>0 else 8.50,0),S(1.0 if s>0 else .82)): m.lathe('bronze_verdigris',[(.265,0),(.255,.03),(.20,.13),(.155,.34),(.13,.45),(.06,.50),(0,.51)],18 if m.near else 8); m.lathe('bronze_verdigris',[(0,.46),(.12,.43),(.145,.33),(.19,.13),(.25,.01)],16 if m.near else 8,tint=.5,inside=True); m.tube(FE,[(0,.44,0),(.02,.02,0)],[.010,.032],7); m.tube(FE,[(-.06,.50,0),(-.04,.60,0),(.04,.60,0),(.06,.50,0)],.018,6)
        for y in(3.2,5.9): m.tube(FE,[(s*.43,y,.0),(s*.52,y,.03),(s*.43,y+.03,.05)],.010,4)
    for y in(2.35,2.28): m.lathe(FE,[(.455,y),(.472,y+.01),(.472,y+.055),(.455,y+.06)],28 if m.near else 8)
    a=np.linspace(-2.6,2.6,14); m.tube(FE,[(0,2.32,.46),(0,2.30,.56)],.016,5); m.tube(FE,np.c_[.105*np.sin(a),np.full(14,2.20),.66-.10*np.cos(a)],.014,6)      # neck iron, hinged open
    if m.near: q=np.linspace(0,2*pi,8); [m.tube(FE,np.array((s*.30,2.30-.055*i,.40+.006*i))+np.outer(.016*np.sin(q),[1,0,0] if i%2 else [0,0,1])+np.outer(.030*np.cos(q),[0,1,0]),.006,4) for s in(-1,1) for i in range(12)]
    rng=R_(4120); [leafy(m,rng.uniform(-1.6,1.6),.0,2.1+rng.uniform(0,.3),.12,rng) for _ in range(5 if m.near else 0)]
def lions(m):
    """walled yard with dens and a stone trough, sand on the ground, seen from above: 16 by 11 m, wall 4.2 m. Form estimated"""
    W,D,H,t=16.,11.,4.2,.5; rng=R_(4130)
    for x0,z0,x1,z1 in((-W/2,-D/2,W/2,-D/2+t),(-W/2,D/2-t,W/2,D/2),(-W/2,-D/2+t,-W/2+t,D/2-t),(W/2-t,-D/2+t,W/2,D/2-t)): m.box('stone_rubble',x0,-.8,z0,x1,H,z1,tint=(1.0,.96,.9)); m.box('brick_medieval',x0-.06,H,z0-.06,x1+.06,H+.14,z1+.06,bev=.02)
    m.box('sand',-W/2+t,-.5,-D/2+t,W/2-t,.03,D/2-t,skip='b',tint=(.95,.85,.7)); z=-D/2+t; d=2.6; w3=(W-2*t-.4)/3      # three dens along the north wall, under a lean-to of tiles
    for i in range(4): x=-W/2+t+.2+i*w3; m.box('brick_medieval',x-.2,0,z,x+.2,2.7,z+d)
    for i in range(3):
        x0=-W/2+t+.4+i*w3; x1=x0+w3-.4; n=int((x1-x0)/.13) if m.near else 9; [m.tube(FE,[(x0+(x1-x0)*(k+.5)/n,0,z+d-.15),(x0+(x1-x0)*(k+.5)/n,2.55,z+d-.15)],.016,5 if m.near else 3) for k in range(n)]; [m.box(FE,x0,y,z+d-.18,x1,y+.05,z+d-.12) for y in(.10,1.3,2.45)]
        m.box(DK,x0,2.55,z+d-.28,x1,2.75,z+d-.02); m.box('interior',x0,0,z+.02,x1,2.6,z+.06,tint=(.5,.45,.4)); [m.tube('rope',[(x0+rng.uniform(.2,x1-x0-.2),.04,z+rng.uniform(.3,2)),(x0+rng.uniform(.2,x1-x0-.2),.05,z+rng.uniform(.3,2))],.006,3,tint=(1.4,1.2,.7)) for _ in range(40 if m.near else 0)]
    slope(m,[(-W/2+t-.1,2.72,z+d+.45),(W/2-t+.1,2.72,z+d+.45),(W/2-t+.1,3.9,z),(-W/2+t-.1,3.9,z)],thick=.08)
    m.box(PF,2.4,0,1.2,4.4,.55,2.1,bev=.03); m.box('glass_dark',2.55,.50,1.35,4.25,.565,1.95,tint=(.5,.6,.5)); lump(m,PF,(-4.2,.18,1.6),.55,rng,(1,1,1),(1.6,.5,1.1),.2,12)
    [m.tube(PL,[(x,.06,q),(x+.25,.07,q+.12)],[.035,.03],6,tint=(1.3,1.15,.9)) for x,q in((1.2,3.1),(-1.4,.9),(5.5,2.9))]      # bones
    m.box(DK,-.55,0,D/2-t-.06,.55,2.2,D/2-t,tint=(1.4,1.2,1)); [m.box(FE,-.55,y,D/2-t-.085,.55,y+.06,D/2-t-.055) for y in(.4,1.1,1.8)]
KIT=dict(beccherie=(beccherie,0),dovizia=(dovizia,0),lions=(lions,0))
