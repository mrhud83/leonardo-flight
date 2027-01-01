"""San Giovanni in 1505: octagon 32 m across the flats outside, three storeys of white and green marble, pyramid roof of marble slabs, lantern of 1150.
South and north bronze doors by Pisano and Ghiberti, east doors the Gates of Paradise (1452). Rustici's group over the north door came in 1511, Sansovino's over the east
door was commissioned in 1502 and unfinished, so the old Tino di Camaino groups still stand over the doors."""
from lib import *
import sculpt
from duomo import WM,GM,PM,statue,put,panels
AP=15.7; CRB=AP/np.cos(pi/8)
def corner(i,r): a=pi/8+i*pi/4; return np.array([r*np.sin(a),r*np.cos(a)])
PORPH=(.55,.20,.22)      # dark red of the two Pisan shafts
def rings(g,*w):
    """nested green lines inside g: (inset, width) pairs"""
    o=[]
    for d,t in w: q=g.buffer(-d,join_style=2); o.append((GM,q.difference(q.buffer(-t,join_style=2)),0))
    return o
def nz_(u,s): import cupola; return cupola.nz(u,s,5)
def porphyry_shaft(m,q):
    """broken in the flood that carried the older one away, set up again in pieces: the pieces do not quite meet, lime in the breaks, iron hoops over them, rust below. Each of the two broken in other places [E]"""
    rng=np.random.default_rng(40+q); PO='stone_porphyry'; brk=[3.97] if q<0 else [2.35]; n=40 if m.cine else 24; th=np.linspace(0,2*pi,n+1); cut=[np.full(n+1,.62)]+[b+.10*np.sin(th+rng.uniform(0,6))+.035*np.sin(3*th+rng.uniform(0,6)) for b in brk]+[np.full(n+1,6.35)]; cut=[np.r_[c[:-1],c[0]] for c in cut]
    R=lambda y: .335-.02*(np.asarray(y)-.62)/5.73-.004*np.cos((np.asarray(y)-.62)/5.73*pi*2)
    for k in range(2):
        lo,hi=cut[k]+(.004 if k else 0),cut[k+1]-(.004 if k<1 else 0); dx,dz=rng.normal(0,.006,2) if k else (0,0); v=np.linspace(0,1,9 if m.cine else 5)[:,None]; Y=lo[None]*(1-v)+hi[None]*v; r=R(Y); r=r-np.where((v<.01)|(v>.99),.012*rng.random((1,n+1)),0); G=np.stack([dx+r*np.sin(th)[None],Y,dz+r*np.cos(th)[None]],-1); G[:,-1]=G[:,0]
        rust=np.ones(Y.shape+(3,))
        for b in brk: f=np.clip(1-(b-.05-Y)/.75,0,1)*(Y<b-.03)*np.clip(nz_(np.broadcast_to(th*2.1+q*9,Y.shape),Y*.5)*1.9-.55,0,1); rust*=1-f[...,None]*np.array([.1,.28,.42])
        a=np.cross(G[0,1]-G[0,0],G[1,0]-G[0,0])@np.array([G[0,0,0],0,G[0,0,2]]); m.grid(PO,G,UV=np.stack([np.broadcast_to(th*.33,Y.shape),Y],-1),tint=rust,flip=a<0)
    for b in brk:
        m.lathe('wall_plaster_grey',[(float(R(b))-.014,b-.17),(float(R(b))-.014,b+.17)],20,tint=(.95,.9,.8)); y=b-.035+rng.normal(0,.02); r=float(R(b))
        m.lathe('iron',[(r-.01,y),(r+.016,y+.004),(r+.018,y+.066),(r-.01,y+.07)],24,tint=(1.5,.95,.62)); m.box('iron',-.03,y-.012,r,.03,y+.082,r+.045,tint=(1.3,.85,.6))
def bronze(m,i,w=2.9,h=5.3):
    """bronze leaves with their reliefs (S Andrea Pisano 1330-36, N Ghiberti 1403-24: 28 quatrefoils; E Ghiberti 1425-52: ten gilt squares between borders with small figures and heads)"""
    east=i==2; col,row=(2,5) if east else (4,7); cw=w/col; rh=h/row; TM=(1.0,.8,.5)
    m.box('bronze_verdigris',-w/2,0,-.1,w/2,h,0,skip='k',tint=TM if not east else None); bd=.17 if east else .07
    for a in range(col):
        for b in range(row):
            x0,y0=-w/2+a*cw,b*rh; g=sbox(x0+bd,y0+.075,x0+cw-bd,y0+rh-.075)
            if east:
                m.extrude('gold',g.buffer(.045,join_style=2).difference(g),.0,.09,smooth=False,tint=.8)
                if m.near: sculpt.carve(m,'gold',g,.015,.15,sculpt.scene('ten',(4-b)*2+a),3.0,y0+.085,N=170 if m.cine else 72,tint=1.0,gilt=True)
                else: m.poly('gold',g,.03,tint=.75)
            else:
                q=foil(x0+cw/2,y0+rh/2,min(cw,rh)*.42,4,0,6); m.extrude('gold',q.difference(q.buffer(-.03)),0,.06,smooth=False); d=sbox(x0+.05,y0+.05,x0+cw-.05,y0+rh-.05); m.extrude('bronze_verdigris',d.difference(d.buffer(-.045,join_style=2)),0,.035,smooth=False,tint=TM)
                if m.near:
                    sculpt.carve(m,'gold',q,-.01,.11,sculpt.scene('quatre',a*31+b+i),2.5,y0+rh*.2,N=54 if m.cine else 18)
                    for sx,sy in((x0+.0,y0),): 
                        with m.push(T(sx if a else sx+.05,sy+.03,.0),RX(0) if False else T(0,0,0)): m.lathe('gold',[(0,-.045),(.045,-.01),(.04,.03),(0,.055)],6)      # lion heads and prophets' heads at the crossings
    if east and m.near:      # the borders: prophets in small niches, heads in rounds between them
        for x in(-w/2+.085,-.088,.088,w/2-.085):
            for b in range(5):
                y=b*rh; q=pointed(x,y+rh*.32,.115,rh*.36,1.,4); m.poly('gold',q,.012,tint=.45); m.extrude('gold',q.buffer(.012).difference(q),.0,.04,smooth=False)
                with m.push(T(x,y+rh*.33,.03),S(1,1,.7)): m.lathe('gold',[(.038,0),(.045,.04),(.030,.16),(.036,.20),(.012,.235),(.024,.26),(.020,.295),(0,.31)],8 if not m.cine else 14)
                for yy in(y+.12,y+rh-.12):
                    m.extrude('gold',circle(x,yy,.062,12).difference(circle(x,yy,.05,12)),0,.035)
                    with m.push(T(x,yy-.035,.02)): m.lathe('gold',[(0,0),(.030,.018),(.033,.045),(.018,.072),(0,.078)],8)
    m.box('iron',-.012,0,.0,.012,h,.06)
    for s in(-1,1): m.box('bronze_verdigris',s*w/2-.03,0,-.05,s*w/2+.03,h,.10,tint=TM)
def group(m,i,s):
    """figures over the doors in the spring of 1505: S Baptism of Christ with an angel (Tino di Camaino's shop, gone 1569-71), N the older Preaching of the Baptist, E three Virtues by Tino (Sansovino's group lay
    unfinished in the works; that the Virtues were still up is an inference)"""
    f=lambda x,h,ry,seed,**k: sculpt.carved(m,s/2+x,6.38,.52,h,'marble_aged',ry,cell=.026 if m.cine else .05,seed=seed,**k) if m.near else statue(m,s/2+x,6.38,.52,h,'marble_aged',seed)
    if i==0:
        f(0,1.85,0,3,dress='none',nude=True,beard=True,hair='long',L='pray',R='pray'); f(-1.15,1.9,.7,4,dress='tunic',beard=True,hair='long',L='rest',R='raise'); f(1.15,1.7,-.7,5,dress='robe',hair='long',L='hold',R='hold',wings=True)
        if m.near: m.extrude('marble_aged',Polygon([(s/2-.55,6.36),(s/2+.55,6.36),(s/2+.42,6.95),(s/2+.2,7.1),(s/2-.25,7.06),(s/2-.45,6.9)]),.18,.44,smooth=False,tint=.85)      # the water heaped round him
    elif i==4:
        f(0,2.0,0,7,dress='mantle',beard=True,hair='long',L='point',R='raise'); f(-1.2,1.75,.6,8,dress='robe',beard=True,hair='cap',L='face',R='hold'); f(1.2,1.75,-.6,9,dress='mantle',beard=True,hair='cap',L='hold',R='rest')
    else:
        for q,x in enumerate((-1.2,0,1.2)): f(x,1.95 if q==1 else 1.75,-.35*(q-1),11+q,dress='mantle',hair=('veil','long','veil')[q],L=('hold','raise','pray')[q],R=('rest','hold','pray')[q],wings=q==1)
def face(m,i,s):
    """x 0..s, i: 0 S, 2 E, 4 N doors; 6 W scarsella. the pattern follows a photograph of the south-east side"""
    door=i in(0,2,4); H1,H2,H3=8.3,16.9,20.9; ed=.85; bw=(s-2*ed)/3; X=[ed+k*bw for k in range(4)]
    # storey 1: pairs of fields under rows of three, dark pilasters, a broad dark frieze
    ops=[]; inl=[]
    if door: ops.append(dict(g=rect(s/2,.35,2.9,5.3),depth=.55,back=None,frame=(WM,.62,.3)))
    if m.lod<1:
        for k in range(3):
            if door and k==1: continue
            a,b=X[k]+.34,X[k+1]-.34; c=(b-a)/2
            for q in range(2): inl+=rings(sbox(a+q*c-.045,1.15,a+(q+1)*c+.045,4.25),(0,.14))
            c=(b-a)/3
            for q in range(3): inl+=rings(sbox(a+q*c-.04,4.62,a+(q+1)*c+.04,7.0),(0,.13))
        inl=[(mt,g.difference(unary_union([h for _,h,_ in inl[:q]])) if q else g,z) for q,(mt,g,z) in enumerate(inl)]; inl=[(mt,h,z) for mt,g,z in inl for h in getattr(g,'geoms',[g]) if h.geom_type=='Polygon' and h.area>.005]
    put(m,WM,sbox(0,0,s,H1),ops,inl)
    for k in(1,2): pilaster(m,GM,X[k],.6,H1-1.0,.56,.22,capmat=WM)
    m.box(WM,0,.5,0,s,.72,.16,skip='k'); m.box(WM,0,H1-1.06,0,s,H1-.98,.16,skip='k'); m.box(GM,0,H1-.98,0,s,H1-.34,.10,skip='kb')
    if door:
        with m.push(T(s/2,.35,-.55)): bronze(m,i)
        for q in(-1,1):
            if i==2:      # the two porphyry shafts from Pisa, free of the wall, broken and hooped (Horner 1884, p. 31)
                cx=s/2+q*(bw/2+.05); m.box(WM,cx-.42,.0,.42,cx+.42,.62,1.28); m.lathe_=None
                with m.push(T(cx,0,.86)): porphyry_shaft(m,q); m.lathe(WM,[(0,6.34),(.35,6.35),(.42,6.45),(.35,6.55),(.30,6.6),(0,6.63)],16)
            column(m,GM if i!=2 else WM,s/2+q*1.95,.62,.35,6.0,.2,capmat=WM)
        m.box(WM,s/2-2.3,6.0,0,s/2+2.3,6.36,.95); group(m,i,s)
    # storey 2: three round arches on striped octagonal piers, in every bay round-headed fields, a small window under a gable, dark lines
    sp=H1+5.05; r=bw/2-.30; inl=[]; A=[]; ops=[]
    for k in range(3):
        x=(X[k]+X[k+1])/2; A.append(dict(g=round_arch(x,H1+.45,2*r,sp-H1-.45+r,26),back=None,depth=.30))
    if m.lod<1:
        ac=[circle((X[k]+X[k+1])/2,sp,1,8) for k in range(3)]
        for k in range(3):
            x=(X[k]+X[k+1])/2; R_=lambda q: round_arch(x,sp-3,2*q,3+q,26)
            for a,b in((r+.075,r+.175),(r+.32,r+.42)):
                g=R_(b).difference(R_(a)).intersection(sbox(0,sp+.05,s,99)).intersection(sbox(X[k]+.0,0,X[k+1],99)); inl+=[(GM,h,0) for h in getattr(g,'geoms',[g]) if h.area>.005]
        for k in range(4):      # corners between the arches: a triangle in a dark line
            x=X[k]; full=0<k<3; y1=sp+r+.16; w=.80
            t=Polygon([(x-w,y1),(x+w,y1),(x,y1-1.15)]) if full else Polygon([(x+(-.55 if k==0 else -w),y1),(x+(w if k==0 else .55),y1),(x+(-.55 if k==0 else .55),y1-1.15*1.35)]) if False else Polygon([(x+w*(1 if k==0 else -1),y1),(x-.45*(1 if k==0 else -1),y1),(x-.45*(1 if k==0 else -1),y1-1.2)])
            q=unary_union([round_arch((X[j]+X[j+1])/2,sp-3,2*(r+.46),3+r+.46,26) for j in range(3)]); t=t.difference(q)
            for h in getattr(t,'geoms',[t]):
                if h.area>.05: inl+=[(GM,g,0) for u in [h.difference(h.buffer(-.09,join_style=2))] for g in getattr(u,'geoms',[u])]; inl.append((GM,foil(h.centroid.x,h.centroid.y,.09,4,0,3),0)) if h.buffer(-.2).area>.02 else None
    put(m,WM,sbox(0,H1,s,H2),A,inl)
    m.box(GM,0,sp+r+.52,0,s,sp+r+.60,.03,skip='kb'); m.box(WM,0,sp+r+.64,0,s,sp+r+.80,.14,skip='k'); m.box(GM,0,sp+r+.80,0,s,H2-.36,.06,skip='kb')      # the broad dark frieze
    for k in range(3):
        x=(X[k]+X[k+1])/2; y=H1+3.05; f=A[k]['g']; a,b=x-r,x+r; W=dict(g=rect(x,y+.22,.62,1.55) if k!=1 else round_arch(x,y+.22,.66,1.75,10),depth=.45); L=[]
        if m.lod<1:
            c=(b-a-.20)/3; hd=[round_arch(a+.10+(q+.5)*c,H1+.95,c-.20,1.62,10) for q in range(3)]
            g=sbox(a+.02,H1+.78,b-.02,H1+2.72).difference(unary_union([round_arch(a+.10+(q+.5)*c,H1+.95,c-.06,1.80,10) for q in range(3)])); L+=[(GM,unary_union([round_arch(a+.10+(q+.5)*c,H1+.78,c+.0,1.9,10).difference(h) for q,h in enumerate(hd)]).intersection(sbox(a+.02,0,b-.02,99)),0)]
            lines=unary_union([sbox(a,y-.36,b,y-.20),sbox(a,y+2.18,b,y+2.30),sbox(a+.10,y-.30,a+.22,y+2.25),sbox(b-.22,y-.30,b-.10,y+2.25),sbox(a,y+3.02,b,y+3.12),sbox(x-.05,y+2.95,x+.05,99)]+[sbox(x+q*.78-.05,y+2.2,x+q*.78+.05,y+3.05) for q in(-1,1)]); q_=lines.intersection(f.buffer(-.02)).difference(sbox(x-.92,y-.28,x+.92,y+2.90)); L+=[(GM,h,0) for c in(sbox(a-1,0,x,99),sbox(x,0,b+1,99)) for g in [q_.intersection(c)] for h in getattr(g,'geoms',[g]) if h.geom_type=='Polygon' and h.area>.002]      # cut in two halves: put() drops a piece that closes round the window
        L=[(mt,h,z) for mt,g,z in L for h in getattr(g,'geoms',[g]) if h.geom_type=='Polygon' and h.area>.004]
        with m.push(T(0,0,-.30)):
            put(m,WM,f,[W],L)
            if m.near:
                for q in(-1,1): m.box(GM,x+q*.50-.055,y+.05,0,x+q*.50+.055,y+2.0,.10,skip='kb'); column(m,WM,x+q*.66,.15,y+.02,y+2.02,.085,seg=8)
                m.box(WM,x-.86,y-.14,0,x+.86,y+.02,.34,skip='k'); m.box(GM,x-.74,y-.26,0,x+.74,y-.14,.16,skip='k'); m.box(GM,x-.80,y+2.02,0,x+.80,y+2.20,.26,skip='k'); m.box(WM,x-.88,y+2.20,0,x+.88,y+2.29,.36,skip='k')
                if k!=1: t=Polygon([(x-.88,y+2.29),(x+.88,y+2.29),(x,y+2.84)]); m.extrude(WM,t,0,.14,smooth=False); m.extrude(GM,t.difference(t.buffer(-.10,join_style=2)),.14,.34,smooth=False)
                else: t=round_arch(x,y+2.29,1.76,.88,12); m.extrude(WM,t,0,.14); m.extrude(GM,t.difference(t.buffer(-.10)).intersection(sbox(0,y+2.29,99,99)),.14,.32)
    for k in(1,2):
        x=X[k]; n=8
        m.box(WM,x-.36,H1+.0,-.25,x+.36,H1+.42,.42,skip='kb'); m.box(WM,x-.30,H1+.42,-.25,x+.30,H1+.55,.36,skip='k')
        for q in range(8):      # octagonal pier, its sides white and green by turns
            a0,a1=[pi/8+(q+d)*pi/4 for d in(-1,0)]; mid=(a0+a1)/2
            if np.cos(mid)<-.2: continue
            p=[(x+.275*np.sin(t),.10+.275*np.cos(t)) for t in(a0,a1)]; m.add((WM,GM)[q%2],[(p[0][0],H1+.55,p[0][1]),(p[1][0],H1+.55,p[1][1]),(p[1][0],sp-.62,p[1][1]),(p[0][0],sp-.62,p[0][1])],[[0,1,2],[0,2,3]])
        with m.push(T(x,0,.10)): m.lathe(WM,[(.29,sp-.66),(.33,sp-.60),(.28,sp-.54),(.30,sp-.34),(.44,sp-.12),(.40,sp-.08)],8 if not m.near else 16)
        if m.near:
            for q in range(8):
                t=q*pi/4; d=np.array([np.sin(t),0,np.cos(t)])
                if d[2]>-.4: m.tube(WM,[np.array([x,sp-.52,.10])+d*.28,np.array([x,sp-.30,.10])+d*.36,np.array([x,sp-.16,.10])+d*.44,np.array([x,sp-.20,.10])+d*.49],[.06,.055,.045,.025],5)
        m.box(WM,x-.44,sp-.10,-.28,x+.44,sp+.04,.50,skip='')
    # storey 3: fluted pilasters, three tall fields between each pair, one slit for light
    L=s-2*ed; inl=[]; pl=[ed+.22+k*(L-.44)/3 for k in range(4)]; ops=[dict(g=round_arch((pl[1]+pl[2])/2,H2+1.05,.24,.52,6),depth=.4)]
    if m.lod<1:
        for k in range(3):
            a,b=pl[k]+.34,pl[k+1]-.34; o=sbox(a,H2+.55,b,H3-.32); inl+=rings(o,(0,.085)); c=(b-a-.36)/3
            inl+=[t for q in range(3) for t in rings(sbox(a+.18+q*c+.035,H2+.75,a+.18+(q+1)*c-.035,H3-.52),(0,.075))]
        inl=[t for t in inl if not t[1].intersects(ops[0]['g'].buffer(.05))]
    put(m,WM,sbox(0,H2,s,H3),ops,inl)
    for x in pl:
        if not m.near: m.box(WM,x-.24,H2+.2,0,x+.24,H3-.25,.12,skip='kb'); continue
        m.box(WM,x-.30,H2+.20,0,x+.30,H2+.42,.18,skip='k'); m.box(WM,x-.24,H2+.42,0,x+.24,H3-.70,.08,skip='kb')
        for q in range(5): m.box(WM,x-.225+q*.10,H2+.48,.08,x-.175+q*.10,H3-.76,.125,skip='kb')
        m.box(WM,x-.27,H3-.70,0,x+.27,H3-.62,.15,skip='k'); m.extrude(WM,Polygon([(x-.23,H3-.62),(x+.23,H3-.62),(x+.33,H3-.30),(x-.33,H3-.30)]),0,.17,smooth=False); m.box(WM,x-.36,H3-.30,0,x+.36,H3-.22,.24,skip='k')
        for q in(-1,1): m.lathe  if False else m.tube(WM,[(x+q*.10,H3-.55,.17),(x+q*.22,H3-.42,.24),(x+q*.30,H3-.36,.24),(x+q*.24,H3-.44,.22)],.035,5)
    # corner piers in green and white courses, as high as the springing of the arches (added 1293)
    for x0,x1 in((0,ed),(s-ed,s)):
        m.box(WM,x0,0,0,x1,sp,.30,skip='kb'); m.box(GM,x0-.0,sp-.02,0,x1,sp+.12,.38,skip='k'); n=int((sp-.5)/.33)
        for q in range(0,n,2): m.box(GM,x0-.003,.5+q*.33,0,x1+.003,.5+(q+1)*.33,.305,skip='kb') if m.near or True else None
def build(m):
    C=[tuple(corner(i-1,CRB)) for i in range(8)]; s=2*AP*np.tan(pi/8)
    for i in range(8):
        with m.push(wallframe(corner(i-1,CRB),corner(i,CRB),0)): face(m,i,s)
    m.prism('stone_serena',[tuple(corner(i-1,CRB+.9)) for i in range(8)],-.6,.18); m.prism('stone_serena',[tuple(corner(i-1,CRB+.55)) for i in range(8)],.18,.36)
    for y,h,o,g in((.36,.5,.3,0),(8.3-.34,.50,.55,.3),(16.9-.36,.6,.5,.3),(20.9-.3,.95,.85,.42)): cornice(m,WM,C,y,h,o,True,dent=g)
    # roof: eight planes of white marble slabs with raised joints
    y0=21.5; ho=29.3; ro=1.75; e=CRB+.6; n=12
    for i in range(8):
        a,b=corner(i-1,1.0),corner(i,1.0)
        for q in range(n if m.near else 1):
            nn=n if m.near else 1; r0=e+(ro-e)*q/nn; r1=e+(ro-e)*(q+1)/nn; h0=y0+(ho-y0)*q/nn; h1=y0+(ho-y0)*(q+1)/nn; lp=.05 if m.near else 0
            m.add('marble_aged',[(a[0]*r0,h0+lp,a[1]*r0),(b[0]*r0,h0+lp,b[1]*r0),(b[0]*r1,h1,b[1]*r1),(a[0]*r1,h1,a[1]*r1)],[[0,1,2],[0,2,3]],tint=np.random.default_rng(i*50+q).uniform(.85,1.05))
            if m.near:
                m.add('marble_aged',[(a[0]*r0,h0,a[1]*r0),(b[0]*r0,h0,b[1]*r0),(b[0]*r0,h0+lp,b[1]*r0),(a[0]*r0,h0+lp,a[1]*r0)],[[0,1,2],[0,2,3]],tint=.6)
                k=max(1,int(np.linalg.norm(a-b)*r0/1.5))
                for j in range(1,k): 
                    t=j/k; p0=(a*(1-t)+b*t)*r0; p1=(a*(1-t)+b*t)*r1; m.tube('marble_aged',[(p0[0],h0+lp,p0[1]),(p1[0],h1,p1[1])],.06,4)
        m.tube('marble_aged',[(b[0]*e,y0+.1,b[1]*e),(b[0]*ro,ho+.1,b[1]*ro)],.17,8 if m.near else 4)
    # lantern
    R=lambda r:[tuple(corner(i-1,r)) for i in range(8)]
    m.prism(WM,R(1.95),ho-.5,ho+.55); m.prism(WM,R(.95),ho+.5,ho+3.4)
    for i in range(8):
        p=corner(i,1.55); column(m,WM,p[0],p[1],ho+.55,ho+3.3,.15,seg=8 if m.near else 4)
        with m.push(RY(i*pi/4),T(0,0,.95*np.cos(pi/8)+.01)): pane(m,round_arch(0,ho+.8,.42,2.1,8),0)
    m.prism(WM,R(1.8),ho+3.3,ho+3.6); cornice(m,WM,R(1.7),ho+3.55,.4,.3,True); m.lathe('marble_aged',[(0,ho+3.93),(1.95,ho+3.95),(.16,ho+6.2)],8,pi/8,2*pi+pi/8,smooth=False)
    with m.push(T(0,ho+6.2,0)): m.lathe('gold',[(.12,0),(.1,.2),(.32,.45),(.4,.7),(.3,.98),(.06,1.1),(.05,1.4)],14); g=unary_union([sbox(-.05,1.3,.05,2.8),sbox(-.42,2.1,.42,2.2)]); m.extrude('gold',g,-.04,.04,back=True)
    # scarsella, the square chapel on the west side
    with m.push(RY(-pi/2),T(0,0,AP)):
        w,d,h=5.3,5.0,13.6
        for a,b in(((-w,-1),(-w,d)),((-w,d),(w,d)),((w,d),(w,-1))):
            L=np.hypot(b[0]-a[0],b[1]-a[1])
            with m.push(wallframe(a,b,0)): 
                inl=[] if m.lod>0 else panels(.5,L-.5,1.2,6.6,max(2,int(L/2)),[1.2,1],m,.13,.1,pink=False)+panels(.5,L-.5,7.4,h-.9,max(2,int(L/2)),[1,1],m,.13,.1,pink=False); ops=[dict(g=round_arch(L/2,8.0,1.3,3.4),depth=.6,frame=(WM,.2,.12))] if L>8 else []
                put(m,WM,sbox(0,0,L,h),ops,inl); m.box(GM,0,6.8,0,L,7.1,.08,skip='kb')
        path=[(-w,-1),(-w,d),(w,d),(w,-1)]; cornice(m,WM,path,h-.3,.8,.6,dent=.4); cornice(m,WM,path,.36,.5,.3)
        slope(m,[(-w-.6,h+.5,d+.6),(w+.6,h+.5,d+.6),(w+.6,h+2.7,-.3),(-w-.6,h+2.7,-.3)],'marble_aged',rake=((1,2),(3,0)))
        for s_ in(-1,1): m.add(WM,[(s_*w,h+.5,-.3),(s_*w,h+.5,d),(s_*w,h+2.5,-.3)],[[0,1,2]] if s_<0 else [[0,2,1]])
if __name__=='__main__':
    m=Mesh(0); build(m); D=merged(m); print(sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
