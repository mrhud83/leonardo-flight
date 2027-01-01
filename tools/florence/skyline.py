"""Second group: Bargello, Badia, Orsanmichele, San Lorenzo, Santo Spirito, the Innocenti and the great private palaces. Simpler than the hero buildings but with real openings."""
from churches import *
def fr(a,b,at): return wallframe(np.array([a[0]-at[0],-(a[1]-at[1])]),np.array([b[0]-at[0],-(b[1]-at[1])]),0),np.hypot(b[0]-a[0],b[1]-a[1])
def ring_walls(m,pts,at,H,mat,ops,seed=0,rust=True,base=-1.5,ch=(.34,.52),bl=(.5,1.4),proud=(.01,.05)):
    """walls round a plan; pts counter-clockwise seen on the map from above, outside on +z of each frame. ops(i, L) -> openings"""
    for i in range(len(pts)):
        F,L=fr(pts[i],pts[(i+1)%len(pts)],at)
        with m.push(F): o=ops(i,L) or []; wall(m,mat,sbox(0,base,L,H),o); blocks(m,mat,sbox(0,0,L,H),[q['g'].buffer(.12) for q in o],seed=seed+i,ch=ch,bl=bl,proud=proud) if rust else None
def loc(pts,at): return [(p[0]-at[0],-(p[1]-at[1])) for p in pts]
def court_roof(m,pts,at,H,w,mat='roof_coppo',rise=2.6,over=1.0,inner='wall_plaster_cream'):
    """four pitched wings round a court: outer eave at H, ridge halfway, inner slope falls to the court"""
    P=np.array(loc(pts,at)); c=P.mean(0); n=len(P)
    def off(o): # inset polygon for near-rectangles
        out=[]
        for i in range(n):
            a,b,d=P[i-1],P[i],P[(i+1)%n]; u=(b-a)/np.linalg.norm(b-a); v=(d-b)/np.linalg.norm(d-b); nu=np.array([-u[1],u[0]]); nv=np.array([-v[1],v[0]]); nu=nu if nu@(c-b)>0 else -nu; nv=nv if nv@(c-b)>0 else -nv; k=1/(1+nu@nv); out.append(b+(nu+nv)*o*k)
        return out
    A,B,C=off(-over),off(w/2),off(w+.6); I=off(w)
    for i in range(n):
        j=(i+1)%n; y0=H-over*rise/(w/2)
        slope(m,[(A[i][0],y0,A[i][1]),(A[j][0],y0,A[j][1]),(B[j][0],H+rise,B[j][1]),(B[i][0],H+rise,B[i][1])],mat); slope(m,[(C[j][0],y0,C[j][1]),(C[i][0],y0,C[i][1]),(B[i][0],H+rise,B[i][1]),(B[j][0],H+rise,B[j][1])],mat); ridge_tiles(m,(B[i][0],H+rise,B[i][1]),(B[j][0],H+rise,B[j][1]))
        with m.push(wallframe(I[j],I[i],0)): L=np.hypot(*(I[j]-I[i])); wall(m,inner,sbox(0,0,L,H),[dict(g=round_arch((k+.5)*L/max(2,int(L/4.2)),.0,L/max(2,int(L/4.2))-.6,4.6,8),depth=.6,back=GD,open_bottom=True) for k in range(max(2,int(L/4.2)))]+[dict(g=rect((k+.5)*L/max(2,int(L/4.2)),7.6,1.1,2.0),depth=.3) for k in range(max(2,int(L/4.2)))])
# ---------------------------------------------------------------------------------- Bargello and Badia
AT_BG=(180,-300)
def bargello(m):
    """Palazzo del Podesta, 1255-; crenellated, with the Volognana tower (57 m) at the corner of Via del Proconsolo and Via Ghibellina. Prison and court of the Podesta in 1505"""
    pts=[(147,-318),(214,-322),(216,-287),(153,-281)]
    def ops(i,L):
        n=max(2,int(L/6.3)); p=L/n; o=[dict(g=rect((k+.5)*p,2.4,.8,1.2),depth=.6,back=GD) for k in range(n)]
        for k in range(n): o.append(bifora(m,(k+.5)*p,10.2,2.1,4.3,ST,depth=.8,round_=False))
        o+= [dict(g=rect((k+.5)*p,18.0,.8,1.3),depth=.6) for k in range(n)]; return o
    import fort; HB=29.2
    def ops(i,L):      # [P] not one even row: barred squares, two-light windows on a string course, small squares, large round-headed windows high up
        n=max(2,int(L/8.4)); p=L/n; rng=np.random.default_rng(600+i); o=[dict(g=rect((k+.5)*p+rng.normal(0,.4),3.0,.9,1.1),depth=.6,back=GD) for k in range(n)]
        o+=[bifora(m,(k+.5)*p+rng.normal(0,.3),9.6,2.0,4.0,ST,depth=.7,round_=True,oculus=None) for k in range(n) if rng.random()<.7]; o+=[dict(g=rect((k+.5)*p+rng.normal(0,.5),16.6,.8,1.1),depth=.6) for k in range(n)]; o+=[dict(g=round_arch((k+.5)*p,20.6,2.2,4.3,14),depth=.7,frame=(ST,.3,.06)) for k in range(n)]
        if i==3: o=[q for q in o if not q['g'].buffer(.5).intersects(round_arch(L*.42,.2,2.6,4.6))]+[dict(g=round_arch(L*.42,.2,2.6,4.6),depth=.8,back='wood_dark',leaves=True,frame=(ST,.4,.1))]
        return o
    ring_walls(m,pts,AT_BG,HB,PF,ops,seed=61,ch=(.18,.34),bl=(.3,.9)); P=loc(pts,AT_BG); q=P
    for i in range(4):
        with m.push(wallframe(P[i],P[(i+1)%4],0)): L=np.hypot(P[(i+1)%4][0]-P[i][0],P[(i+1)%4][1]-P[i][1]); [m.sweep(ST,[(0,0),(.16,.06),(.16,.24),(0,.3)],[(0,y,0),(L,y,0)]) for y in(8.7,19.9)]
    fort.machicoulis(m,PF,P,HB-1.5,HB-.35,HB+.35,.75,[int(np.hypot(P[(i+1)%4][0]-P[i][0],P[(i+1)%4][1]-P[i][1])/1.25) for i in range(4)],bw=.3,arch='pointed',k=.9,closed=True,seed=640,foot=.05,slab=.1)
    o=.75; Q=offset_(P,o)
    for i in range(4): a,b=Q[i],Q[(i+1)%4]; merlons(m,PF,a,b,HB+.35,w=1.8,gap=1.7,h=1.6,t=.55,base=1.0)
    for i in range(4):      # back of the parapet over the roof
        a,b=np.array(Q[i],float),np.array(Q[(i+1)%4],float)
        with m.push(wallframe(a,b,0)): m.poly(PF,sbox(.3,HB-.6,np.hypot(*(b-a))-.3,HB+1.35),-.55,flip=True)
    m.poly('paving_flag',Polygon(Q).buffer(-.3).difference(Polygon(offset_(P,-.7))),HB+.02,plane='xz')
    hole=[(186.5,-291.0),(165.5,-290.0),(166.3,-309.3),(187.3,-310.3)]; hl=loc(hole,AT_BG); I=offset_(P,-.6); fort.skel_roof(m,I,hl,HB+.1,.22); cq=np.mean(hl,0)
    for i in range(4):      # court: round arches on stout piers, loggia over the east walk [P]
        a,b=np.array(hl[i],float),np.array(hl[(i+1)%4],float); L=np.hypot(*(b-a)); d=(b-a)/L
        if np.array([-d[1],d[0]])@(cq-a)<0: a,b=b,a
        with m.push(wallframe(a,b,0)): n=4; p=L/n; wall(m,PF,sbox(0,-.5,L,HB-.2),[dict(g=round_arch((k+.5)*p,.2,p-1.1,6.4,16),depth=1.2,back=GD,open_bottom=True) for k in range(n)]+[dict(g=round_arch((k+.5)*p,10.2,p-1.4,4.6,14),depth=.9) for k in range(n)]+[dict(g=rect((k+.5)*p,19.5,1.0,1.7),depth=.5,frame=(ST,.16,.05)) for k in range(n)]); [m.sweep(ST,[(0,0),(.2,.06),(.2,.26),(0,.32)],[(0,y,0),(L,y,0)]) for y in(8.6,18.4)]
    m.poly('paving_brick',Polygon([(x,z) for x,z in hl]),.05,plane='xz')
    with m.push(T(156-AT_BG[0],0,-(-283.6-AT_BG[1])),RY(np.radians(-7))):
        wx,wz=7.9,6.6; p=[(-wx/2,wz/2),(wx/2,wz/2),(wx/2,-wz/2),(-wx/2,-wz/2)]; H=54.0
        for i in range(4):
            w=wx if i%2==0 else wz
            with m.push(wallframe(p[i],p[(i+1)%4],0)): o=[dict(g=round_arch(w/2,41.6,2.0,8.2,14),depth=1.0,open_bottom=True)]+[dict(g=rect(w/2,y,.4,1.3),depth=.6) for y in(33,37)]; wall(m,PF,sbox(0,0,w,H),o); blocks(m,PF,sbox(0,25,w,H-1.6),[q['g'].buffer(.1) for q in o],seed=70+i,ch=(.24,.42),bl=(.4,1.1),proud=(.01,.05)); m.sweep(ST,[(0,0),(.18,.06),(.18,.26),(0,.32)],[(0,40.6,0),(w,40.6,0)])
        fort.machicoulis(m,PF,p,H-1.5,H-.3,H+.3,.6,[7,6,7,6],bw=.26,arch='pointed',k=.9,closed=True,seed=660,foot=.04,slab=.1); l=offset_(p,.6); [merlons(m,PF,l[i],l[(i+1)%4],H+.3,w=1.15,gap=.95,h=1.5,t=.5,base=1.0) for i in range(4)]; m.box(PF,-wx/2,H,-wz/2,wx/2,H+.1,wz/2); m.tube('wood_dark',[(0,H,0),(0,H+4.5,0)],.12,6); m.lathe('bronze_verdigris',[(.75,43.6),(.68,43.8),(.45,44.6),(.36,45.2),(0,45.5)],14); m.box('wood_dark',-wx/2+.5,45.5,-.15,wx/2-.5,45.9,.15)
def offset_(P,d):
    from basilica import offset
    return [tuple(q) for q in offset(P,d)]
def offs2(P,o): return [(p[0]+o*np.sign(p[0]),p[1]+o*np.sign(p[1])) for p in P]
AT_BD=(127,-289)
def badia(m):
    """Badia Fiorentina: plain body and the six-sided bell tower of about 1330, some 70 m with its spire"""
    with m.push(T(2,0,1.0)):
        nave(m,26,12.5,16.5,3.4,PF,win=(5,9.0,1.2,4.6,'pt'),x0=-13,corb=True); m.box(PF,-13,-1,6.25,13,9.5,12,skip='b'); slope(m,[(-13.4,9.3,12.6),(13.4,9.3,12.6),(13.4,12.2,6.2),(-13.4,12.2,6.2)])
    with m.push(T(-6.5,0,-6.8)):
        R=3.75; q=[(R*np.cos(a),R*np.sin(a)) for a in np.arange(6)*pi/3][::-1]; H=48.0
        for i in range(6):
            a,b=np.array(q[i]),np.array(q[(i+1)%6]); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                o=[bifora(m,L/2,31.0,1.7,4.3,WM,depth=.7),bifora(m,L/2,39.0,1.9,5.4,WM,depth=.7),dict(g=pointed(L/2,24.5,.8,2.4),depth=.6)]; wall(m,PF,sbox(0,-1,L,H),o); blocks(m,PF,sbox(0,14,L,H),[k['g'].buffer(.12) for k in o],seed=80+i,ch=(.3,.45),bl=(.4,1.0),proud=(.01,.04))
                for y in(22.6,29.6,37.6): m.box(PF,-.05,y,0,L+.05,y+.4,.22,skip='k')
                corbel_table(m,PF,(0,0),(L,0),H-1,1.0,.35,.8); m.extrude(PF,Polygon([(.1,H),(L-.1,H),(L/2,H+4.4)]),-.35,.3,back=True,smooth=False); m.extrude(GD,circle(L/2,H+1.5,.45,14),.3,.31)
        m.lathe('brick_medieval',[(R*.98,H),(R*.86,H+2.4),(.12,H+21)],6,0,2*pi,smooth=False); m.lathe('gold',[(0,H+21),(.25,H+21.3),(0,H+21.6)],8); m.tube('iron',[(0,H+21.5,0),(0,H+23,0)],.05,4)
# ---------------------------------------------------------------------------------- Orsanmichele
AT_OR=(-79,-265)
# who stood where, left to right seen from the street, in 1505 (St Luke by Lamberti, the old marble St John; Giambologna and Montelupo came later)
GUILD={0:('mark','james','madonna_rosa','john_old'),1:('baptist','christ_thomas','luke'),2:('peter','philip','coronati','george'),3:('matthew','stephen','eligius')}
def guild(m,i,k,x,y,n):
    nm=GUILD[i][k] if k<len(GUILD[i]) else 'peter'; br=nm in('baptist','christ_thomas','matthew','stephen'); h={'baptist':2.5,'matthew':2.6,'stephen':2.55,'christ_thomas':2.25,'coronati':2.15,'george':2.1,'madonna_rosa':2.6,'mark':2.38}.get(nm,2.3)
    if not carved_figure(m,nm,x,y+.16,.36 if nm!='christ_thomas' else .30,h,'bronze_verdigris' if br else 'marble_aged',tint=(.95,.62,.46) if br else 1.,seed=n): statue(m,x,y,.32,2.35,'bronze_verdigris' if br else 'marble_aged',n+300)
def tabernacle(m,x,y,seed):
    """one guild's tabernacle: marble niche with a shell or a ribbed hood, colonnettes (some twisted), cusped arch, steep gable with crockets, pinnacles, the guild's roundel, a relief or tracery under the feet. No two alike"""
    rng=np.random.default_rng(700+seed); rn=seed in(5,); w=1.35; h=3.7; g=round_arch(x,y,w,3.35,12) if rn else pointed(x,y,w,h,.95,10); D=.62; top=y+(4.15 if rn else 4.1)
    m.extrude(WM,rect(x,y-.6,2.1,top-y+.62).difference(g),0,D,smooth=False)
    if not m.cine: m.poly(GM,g,.03)
    else:
        a=np.linspace(-pi/2,pi/2,17); R=w/2; hs=y+(3.35-w/2 if rn else 2.55); yy=np.linspace(y-.01,hs,12); G=np.array([np.c_[x+R*np.sin(a),np.full(17,v),D-.02-.52*np.cos(a)] for v in yy[::-1]]); m.grid([WM,GM,WM][seed%3],G,tint=.86,flip=True)
        ph=np.linspace(0,1,10); lob=np.abs(np.sin(a*4.5)); H=[]      # the hood: ribs of a shell or of a vault
        for t in ph: q=1-t**2; hh=(y+h-.03-hs)*np.sin(t*pi/2) if not rn else R*np.sin(t*pi/2); r=np.sqrt(max(0,q)) if not rn else np.cos(t*pi/2); H.append(np.c_[x+R*np.sin(a)*r,np.full(17,hs+hh),D-.02-.52*np.cos(a)*(r if rn else .35+.65*r)*(1-.05*lob*(1-t))])
        m.grid(WM,np.array(H[::-1]),tint=.9,flip=True)
    if not m.near: m.extrude(WM,Polygon([(x-1.15,top),(x+1.15,top),(x,top+1.75)]),0,D-.04,smooth=False); return
    for r0,z1,mt in((.07,D+.05,WM),(.15,D+.085,GM if seed%2 else WM),(.22,D+.03,WM)): m.extrude(mt,g.buffer(r0).difference(g.buffer(max(0,r0-.075))).intersection(sbox(x-9,y+1.9,x+9,99)),D-.05,z1,smooth=True)
    if not rn:      # cusps hanging into the arch
        c=unary_union([foil(x,y+2.72,.50,3,pi/2,9),rect(x,y+1.0,w*.90,1.75)]); m.extrude(WM,g.buffer(-.004).difference(c).intersection(sbox(x-9,y+2.25,x+9,99)),D-.16,D-.03,smooth=True)
    for s in(-1,1):      # colonnettes with leaf capitals, some of them twisted
        cx=x+s*.86; tw=seed%3!=1; yb,yt=y-.06,y+2.62; n=46 if m.cine else 9; t=np.linspace(0,1,n); a=np.linspace(0,2*pi,17 if m.cine else 8); rr=.075*(1+(.16*np.cos(3*(a[None]-t[:,None]*9*s)) if tw and m.cine else 0*a[None]+0*t[:,None])); G=np.stack([cx+rr*np.sin(a),np.broadcast_to((yb+(yt-yb)*t)[:,None],rr.shape),D+.09+rr*np.cos(a)],-1); m.grid(WM,G)
        with m.push(T(cx,yt,D+.09)): leaf_cap(m,.085,.24,seed*2+(s>0))
        with m.push(T(cx,yb-.16,D+.09)): m.lathe(WM,[(.13,0),(.135,.04),(.10,.07),(.12,.11),(.08,.16)],14)
        # pinnacle over each column
        px=x+s*1.0; m.box(WM,px-.13,y+2.9,D-.1,px+.13,y+4.35,D+.16,skip='b'); m.extrude(GM,pointed(px,y+3.15,.12,.85,1.,5),D+.158,D+.166,smooth=False)
        with m.push(T(px,y+4.35,D+.03),RY(pi/4)): m.lathe(WM,[(.215,0),(.20,.05),(.16,.06),(.03,.92),(.055,.97),(.05,1.04),(0,1.10)],4,smooth=False)
        if m.cine: [crocket(m,px+a_*(.13-.10*f),y+4.42+f*.85,D+.03+b_*(.13-.10*f),.045,seed+q) for q,(a_,b_) in enumerate(((1,1),(-1,1))) for f in(.05,.35,.65)]
    e=1.15; gy=top+.0; ap=gy+1.95; tri=Polygon([(x-e,gy),(x+e,gy),(x,ap)]); 
    if rn: tri=Polygon([(x-e,gy),(x+e,gy),(x+e,gy+.22),(x,gy+1.05),(x-e,gy+.22)]); ap=gy+1.05      # Donatello's classical pediment of the Mercanzia
    m.extrude(WM,tri,0,D-.03,smooth=False); m.extrude(WM,tri.difference(tri.buffer(-.13)),D-.03,D+.10,smooth=False)
    c_=(x,gy+(.62 if not rn else .45)); r_=.33 if not rn else .24; m.extrude(GM,circle(*c_,r_+.075,28).difference(circle(*c_,r_,28)),D-.03,D+.035,smooth=True); col=[(.78,.24,.17),(.27,.36,.74),(1.05,.99,.84),(.85,.62,.24),(.30,.52,.33)][seed%5]; m.poly('majolica',circle(*c_,r_,24),D-.02,tint=col); arms=[foil(c_[0],c_[1],r_*.62,4,pi/4,6),unary_union([sbox(c_[0]-.03,c_[1]-r_*.7,c_[0]+.03,c_[1]+r_*.7),sbox(c_[0]-r_*.6,c_[1]+.02,c_[0]+r_*.6,c_[1]+.08)]),unary_union([circle(c_[0]+dx*r_*.42,c_[1]+dy*r_*.42,r_*.26,10) for dx,dy in((0,1),(-.9,-.5),(.9,-.5))])][seed%3]; m.extrude('majolica',arms,D-.02,D+.012,tint=(1.12,1.06,.90) if seed%5!=2 else (.75,.2,.15),smooth=True)
    if m.cine and not rn:
        for s in(-1,1):
            for f in np.linspace(.07,.90,7): crocket(m,x+s*e*(1-f),gy+(ap-gy)*f+.05,D+.03,.085*(1-.35*f),seed*7+int(f*20)+(s>0))
        with m.push(T(x,ap-.05,D-.02)): m.lathe(WM,[(.05,0),(.045,.10),(.09,.15),(.12,.22),(.06,.30),(.08,.36),(.05,.44),(0,.50)],9)
    # foot: mouldings, below them a row of quatrefoils or a relief
    m.sweep(WM,[(0,-.62),(.05,-.60),(.12,-.52),(.12,-.44),(.06,-.40),(.04,-.12),(.11,-.05),(.13,.0),(0,.02)],[(x-1.09,y,D-.02),(x+1.09,y,D-.02)])
    for q in range(4): m.extrude(GM if seed%2 else 'marble_pink',foil(x-.72+q*.48,y-.26,.115,4,pi/4 if seed%3 else 0,7),D+.02,D+.030,smooth=False)
    m.box(ST,x-1.16,y-.95,0,x+1.16,y-.62,D+.02,skip='kb'); [m.extrude(ST,Polygon([(cx-.12,y-.95),(cx+.12,y-.95),(cx+.12,y-1.35),(cx-.12,y-1.45)]),0,D*.5,smooth=False) for cx in(x-.8,x+.8)]
def crocket(m,x,y,z,r,seed):
    """a curled leaf"""
    rng=np.random.default_rng(seed); t=np.linspace(0,1,7); a=t*4.2; c=np.c_[x+rng.normal(0,.1)*r*t,y+r*1.5*np.sin(a*.55)*(1-.2*t)-r*.3*t,z+r*1.25*(1-np.cos(a*.62))*.8]; m.tube(WM,c,r*np.array([.30,.42,.50,.55,.52,.42,.12])*rng.uniform(.9,1.1),7)
def leaf_cap(m,r,h,seed):
    """small capital of eight curling leaves in two rows round a bell"""
    rng=np.random.default_rng(seed); m.lathe(WM,[(r,0),(r*1.25,.01),(r*1.2,.03),(r*1.05,.04),(r*1.25,h*.6),(r*1.7,h*.86),(r*1.9,h*.88),(r*1.95,h),(0,h)],14)
    if m.cine:
        for row,(n,y0,k) in enumerate(((6,.04,1.0),(6,h*.42,1.15))):
            for i in range(n):
                a=(i+.5*row)/n*2*pi+rng.normal(0,.05); t=np.linspace(0,1,6); L=h*.52*rng.uniform(.92,1.08); rad=r*k*(1.12+.15*t+.75*t**4); yy=y0+L*np.sin(t*1.9)/1.0; w=r*.55*np.sin(np.clip(t*.8+.2,0,1)*pi)**.6; G=np.array([[(np.sin(a+u*w[j]/rad[j])*rad[j]*(1-.06*u*u),yy[j],np.cos(a+u*w[j]/rad[j])*rad[j]*(1-.06*u*u)) for u in(-1,-.5,0,.5,1)] for j in range(6)]); m.grid(WM,G)
def orsanmichele(m):
    """grain loggia of 1337, closed about 1380 into a church below with two stores above; guild niches with their statues round the ground floor"""
    pts=[(-97,-276.5),(-62,-278),(-61,-254),(-96,-252.5)]; H=38.5
    def ops(i,L):
        n=3 if i%2==0 else 2; p=L/n; o=[]
        for k in range(n):
            g=round_arch((k+.5)*p,1.2,p*.56,9.6,18); o.append(bifora(m,(k+.5)*p,2.4,p*.5,8.6,WM,depth=.9,lights=3,round_=True)); o.append(bifora(m,(k+.5)*p,17.2,3.0,7.2,WM,depth=.9)); o.append(bifora(m,(k+.5)*p,27.6,3.0,6.8,WM,depth=.9))
        return o
    ring_walls(m,pts,AT_OR,H,PF,ops,seed=90,ch=(.4,.6),bl=(.6,1.6)); P=loc(pts,AT_OR); k0=0
    for i in range(4):
        L=np.hypot(P[(i+1)%4][0]-P[i][0],P[(i+1)%4][1]-P[i][1]); n=3 if i%2==0 else 2
        with m.push(wallframe(P[i],P[(i+1)%4],0)):
            for y in(13.6,24.8): m.sweep(ST,[(0,0),(.3,.1),(.42,.4),(0,.5)],[(0,y,0),(L,y,0)])
            for k in range(n+1):
                x=np.clip(k*L/n,1.5,L-1.5); y=2.3; tabernacle(m,x,y,k0)
                guild(m,i,k,x,y+.02,k0); k0+=1
        corbel_table(m,PF,P[i],P[(i+1)%4],H-1.9,1.9,.75,1.5,nxt=P[(i+2)%4])
    q=np.array(P); c=q.mean(0); hip(m,[tuple(c+(p-c)*1.0) for p in q],H+.4,3.4,1.2); m.prism(PF,[tuple(c+(p-c)*1.045) for p in q],H,H+.5)
# ---------------------------------------------------------------------------------- San Lorenzo
AT_SL=(-155,200)
def san_lorenzo(m):
    """Brunelleschi's basilica, rough front never faced; Old Sacristy with its umbrella dome and lantern; no New Sacristy, library or princes' dome; old bell turret"""
    ax=np.array([-.971,.239])   # from the front (east) to the choir (west)... front looks to the south-east square
    with m.push(T(45.6,0,10.6),RY(np.arctan2(ax[1],ax[0]))):      # front centre at (-109.4, 189.4)
        L,W=58.0,13.2
        nave(m,L,W,22.5,3.4,PF,win=(8,16.2,1.4,3.6,'r'),wmat=ST,ends=(False,True),over=1.1)
        for s in(1,-1):
            with m.push(S(1,1,s)):
                for z,h,h2,ww in((11.6,14.6,17.2,5.0),(15.8,8.6,10.6,4.2)):
                    with m.push(T(0,0,z)): wall(m,PF,sbox(0,-1.5,L,h),[dict(g=round_arch((k+.5)*L/8,h-4.4,1.3,3.0) if h>10 else circle((k+.5)*L/8,5.6,.8,16),depth=.5,frame=(ST,.2,.05),open_bottom=h>10) for k in range(8)])
                    slope(m,[(-.2,h-.2,z+.7),(L+.2,h-.2,z+.7),(L+.2,h2,z-ww),(-.2,h2,z-ww)])
        with m.push(RY(-pi/2)):
            g=Polygon([(-15.8,-1.5),(15.8,-1.5),(15.8,8.6),(11.6,10.6),(11.6,14.6),(6.8,17.4),(6.8,22.7),(0,26.4),(-6.8,22.7),(-6.8,17.4),(-11.6,14.6),(-11.6,10.6),(-15.8,8.6)]); ops=[dict(g=rect(x,1.0,w,h),depth=.9,back='wood_dark',leaves=True,frame=(ST,.35,.12)) for x,w,h in((0,3.2,6.4),(-9.6,2.2,4.6),(9.6,2.2,4.6))]+[dict(g=round_arch(x,12.6 if x==0 else 9.4,1.7,3.6),depth=.8) for x in(0,-9.6,9.6)]
            with m.push(T(0,0,.6)): wall(m,PF,g,ops); m.poly(PF,g.intersection(sbox(-99,7,99,99)),-.95,flip=True); m.reveal(PF,np.asarray(g.exterior.coords),-.95,0,outward=True,smooth=False); blocks(m,PF,g.intersection(sbox(-99,0,99,99)).buffer(-.03),[o['g'].buffer(.35) for o in ops],seed=100,ch=(.18,.34),bl=(.3,.9),proud=(.02,.16),bevel=.03); m.extrude(PF,g.difference(g.buffer(-.02)),-1.0,0,back=True) if False else None
            [m.box(PF,x-.9,-1,.6,x+.9,h,1.1,skip='kb') for x,h in((-15,8),(-6.6,21),(6.6,21),(15,8))]; [m.box(ST,-17,-1,0,17,1.0-k*.2,2+k*.45,skip='kb') for k in range(5)]
        with m.push(T(L+7,0,0),RY(pi/2)): nave(m,40.4,13.6,22.5,3.4,PF,win=(6,15.0,1.4,3.6,'r'),wmat=ST,x0=-20.2,over=1.0)
        for s in(1,-1):      # chapels one storey lower round the arms, 54 m over all
            with m.push(S(1,1,s),T(L+7,0,0)):
                m.box(PF,-9.5,-1,15.9,9.5,10.2,27.0,skip='b'); gable_=[(-10.2,10.0,27.7),(10.2,10.0,27.7),(10.2,13.0,20.2),(-10.2,13.0,20.2)]; slope(m,gable_); [m.add(PF,[(x,10.2,27.0),(x,10.2,20.2),(x,12.9,20.2)],[[0,1,2]] if x<0 else [[0,2,1]]) for x in(-9.5,9.5)]
        m.box(PF,L+14,-1,-7,L+22,22,7,skip='b'); gable(m,L+13.8,L+22,-7,7,22,3.2,.8,ends=PF); m.lathe('roof_embrice',[(7.0,25.0),(5.6,27.6),(3.2,29.2),(.8,30.0)],8,pi/8,2*pi+pi/8,smooth=False) if False else None
        # low dome over the crossing, under a plain tiled roof
        with m.push(T(L+7,0,0)): m.box(PF,-6.4,22,-6.4,6.4,27.0,6.4,skip='b'); hiprect(m,-6.4,6.4,-6.4,6.4,27.0,2.9,.7)
        # Old Sacristy on the left of the choir (south)
        with m.push(T(76.7-.0,0,-29.6)):
            m.box('wall_plaster_cream',-6.6,-1,-6.6,6.6,13.4,6.6,skip='b'); hiprect(m,-6.7,6.7,-6.7,6.7,13.4,1.2,.6); m.lathe('wall_plaster_cream',[(6.0,13.4),(6.0,17.4)],24); [ (m.push(RY(k*pi/6),T(0,0,6.02)),pane(m,circle(0,15.6,.55,14)),m.pop()) for k in range(12)]; m.lathe('roof_embrice',[(6.5,17.3),(4.8,19.1),(2.6,20.5),(.8,21.1)],24); m.lathe(WM,[(.8,21.0),(.8,23.3),(1.05,23.4),(1.05,23.7),(.6,24.4),(.5,25.2),(.05,26.0)],10); m.lathe('gold',[(0,25.9),(.22,26.15),(0,26.4)],8)
        with m.push(T(L+18,0,11)): belltower(m,0,0,4.2,31,[(24,29,'bif')],'brick_medieval','spire',6,seed=101)
        with m.push(T(0,0,0)): cloister(m,8.5,-47.4,29.2,29.2,m.lod)
# ---------------------------------------------------------------------------------- Santo Spirito
AT_SS=(-618,-628)
def santo_spirito(m):
    """Brunelleschi, dome closed 1481, plain front; Cronaca's eight-sided sacristy of 1489-96; the bell tower is only a first stage (Baccio d'Agnolo, begun 1503)"""
    a=np.array([-598.0,-588.4]); b=np.array([-643.6,-675.4]); d=(b-a)/np.hypot(*(b-a))     # front in the north-east, choir to the south-west
    with m.push(T(a[0]-AT_SS[0],0,-(a[1]-AT_SS[1])),RY(np.arctan2(d[1],d[0]))):
        L=97; nave(m,62,13.0,24.0,3.5,PF,win=(9,17.6,1.4,3.8,'r'),wmat=ST,ends=(True,True),over=1.1); nave(m,20,13.0,24.0,3.5,PF,x0=75,ends=(False,True),wmat=ST,win=(3,17.6,1.4,3.8,'r'))
        with m.push(T(68.5,0,0),RY(pi/2)): nave(m,58,13.0,24.0,3.5,PF,win=(8,17.6,1.4,3.8,'r'),wmat=ST,x0=-29,over=1.1)
        for s in(1,-1):
            with m.push(S(1,1,s)):
                for x0,x1,z in((0,57.5,16.6),(79.5,95,16.6)): 
                    with m.push(T(x0,0,z)): n=max(2,int((x1-x0)/6.1)); wall(m,'wall_plaster_cream',sbox(0,-1.5,x1-x0,13.4),[dict(g=round_arch((k+.5)*(x1-x0)/n,5.0,1.2,4.6),depth=.5,frame=(ST,.22,.06)) for k in range(n)]); m.box(ST,0,12.9,0,x1-x0,13.4,.3,skip='k')
                    slope(m,[(x0-.2,13.2,z+.7),(x1+.2,13.2,z+.7),(x1+.2,17.0,6.4),(x0-.2,17.0,6.4)])
        with m.push(RY(-pi/2)):
            g=Polygon([(-16.6,-1.5),(16.6,-1.5),(16.6,13.4),(6.5,17.2),(6.5,24),(-6.5,24),(-6.5,17.2),(-16.6,13.4)]); ops=[dict(g=rect(x,.8,w,h),depth=.6,back='wood_dark',leaves=True,frame=(ST,.35,.12)) for x,w,h in((0,3.0,6.0),(-9.4,2.0,4.2),(9.4,2.0,4.2))]+[dict(g=circle(0,16.6,2.0,28),depth=.8,frame=(ST,.35,.1),open_bottom=False)]; m.push(T(0,0,.25)); wall(m,'stone_rubble',g,ops); m.pop()
        with m.push(T(68.5,0,0)):
            m.box(PF,-7.4,23,-7.4,7.4,28.0,7.4,skip='b'); m.lathe('wall_plaster_cream',[(7.0,28),(7.0,32.6)],24); m.lathe('roof_embrice',[(7.6,32.4),(6.4,35.6),(3.9,38.2),(1.1,39.6)],24); [(m.push(RY(k*pi/6),T(0,0,7.02)),pane(m,circle(0,30.4,.7,14)),m.pop()) for k in range(12)]; m.lathe(WM,[(1.1,39.4),(1.1,42.8),(1.4,43),(1.4,43.3),(.1,45.6)],10); m.lathe('gold',[(0,45.5),(.3,45.8),(0,46.1)],8)
        with m.push(T(40,0,29)): m.lathe('wall_plaster_cream',[(8.4,-1),(8.4,16.4)],8,pi/8,2*pi+pi/8,smooth=False); m.lathe('roof_embrice',[(9.0,16.2),(4.6,20.0),(1.0,22.0)],8,pi/8,2*pi+pi/8,smooth=False); m.lathe(WM,[(.9,21.8),(.9,24),(.05,25.6)],8)
        with m.push(T(55,0,27)): m.box(PF,-3.7,-1,-3.7,3.7,9.5,3.7,skip='b'); [m.box(ST,-3.95,y,-3.95,3.95,y+.5,3.95) for y in(5.0,9.4)]; [m.tube('wood_dark',[(x,0,z),(x,13.5,z)],.07,5) for x in(-4.6,0,4.6) for z in(-4.6,4.6)]; [m.box('wood_shutter_brown',-4.8,y,z-.5,4.8,y+.06,z+.5) for y in(3.5,7,10.4) for z in(-4.6,4.6)]
        with m.push(T(0,0,0)): cloister(m,2,22,34,34,m.lod) if False else None
# ---------------------------------------------------------------------------------- palaces
def bifore_row(m,L,n,y,w,h,ST_=ST,depth=.6): return [bifora(m,(k+.5)*L/n,y,w,h,ST_,depth=depth,round_=True) for k in range(n)]
def ring_(m,g,seed,w=.75): voussoirs(m,PF,g,15,w,.09,seed=seed)
def palace3(m,*a,**k): m.pane='rondel'; r=palace3_(m,*a,**k); m.pane=None; return r
def palace3_(m,pts,at,storeys,nb,seed,cornice_=None,doors=(),top='cornice',plain=(),rust=(1,.5,.12),loggia=None,trim=ST,win=(2.05,4.2)):
    """rusticated palace: storeys [(y0,y1)], nb bays per side, rust = how far blocks stand out by storey"""
    H=storeys[-1][1]; P=loc(pts,at)
    for i in range(len(P)):
        a,b=P[i],P[(i+1)%len(P)]; L=np.hypot(b[0]-a[0],b[1]-a[1]); n=nb[i]
        with m.push(wallframe(a,b,0)):
            for s,(y0,y1) in enumerate(storeys):
                o=[]
                if s==0:
                    for k in range(n):
                        x=(k+.5)*L/n
                        if (i,k) in doors: o.append(dict(g=round_arch(x,.35,3.1,6.0,16),depth=.8,back='wood_dark',leaves=True))
                        elif loggia and (i,k) in loggia: o.append(dict(g=round_arch(x,.35,4.0,6.6,16),depth=1.6,back=GD,open_bottom=True))
                        else: o.append(dict(g=rect(x,y0+3.9,.95,1.15),depth=.5,frame=(trim,.12,.04)))
                else: o=bifore_row(m,L,n,y0+1.05,win[0],win[1],trim)
                o=[q for q in o]; bx=sbox(0,y0 if s else -1.5,L,y1); wall(m,PF,bx,o); r=rust[s]
                blocks(m,PF,sbox(0,y0+.02,L,y1-.45),[arched(q['g'],.78) if q['g'].area>5 else q['g'].buffer(.16) for q in o],seed=seed+i*7+s,true=True,**(dict(ch=(.40,.60),bl=(.8,1.6),proud=(.10*r,.24*r),joint=.045,film=((.40,.60),(.80,1.60))) if r>=.6 else dict(ch=(.40,.52),bl=(.7,1.5),proud=(.045*r,.11*r),bevel=.022,joint=.020,film=((.36,.52),(.65,1.45))) if r>=.2 else dict(ch=(.36,.50),bl=(.7,1.5),proud=(.006,.014),bevel=.006,joint=.008,film=((.34,.50),(.65,1.45)))))
                [voussoirs(m,'trim_pietraforte',q['g'],15,.75,.20 if s==0 and r>=.6 else .05 if s else .09,tint=(.87,.84,.79),seed=k) for k,q in enumerate(o) if q['g'].area>5]; m.sweep(trim,[(0,0),(.22,.06),(.3,.3),(0,.36)],[(0,y1-.4,0),(L,y1-.4,0)]); [m.box(trim,(k+.2)*L/int(L/.24),y1-.56,0,(k+.8)*L/int(L/.24),y1-.38,.17,skip='kt') for k in range(int(L/.24))] if m.near and s<len(storeys)-1 else None
            if m.near: m.box(trim,0,-.5,0,L,.55,.75,skip='kb') if not any(d[0]==i for d in doors) else [m.box(trim,x0,-.5,0,x1,.55,.75,skip='kb') for x0,x1 in((0,(min(d[1] for d in doors if d[0]==i)+.1)*L/n),((max(d[1] for d in doors if d[0]==i)+.9)*L/n,L)) if x1>x0]
            if m.near: [m.tube('iron',[(x,4.6,.1),(x,4.7,.45),(x,5.5,.5)],.03,5) for x in np.arange(L/n,L-1,L/n)]
    return P,H
AT_ST=(-340.5,-202.5)
def strozzi(m):
    """begun 1489 by Filippo Strozzi; stone by Benedetto da Maiano and Cronaca, who gave it up in 1504. Walls stand complete; the great cornice exists only on part of the back, facing Piazza Strozzi side in our scene"""
    pts=[(-369,-224.7),(-311.8,-224),(-312,-180.4),(-369,-181)]; P,H=palace3(m,pts,AT_ST,[(0,10.6),(10.6,20.4),(20.4,29.6)],(13,9,13,9),200,doors=((0,6),(1,4),(3,4)),rust=(.8,.6,.35)); court_roof(m,pts,AT_ST,H+.6,12.5,over=.35,rise=2.5)
    for i in range(4):      # rough top course that closes the wall under the roof
        with m.push(wallframe(P[i],P[(i+1)%4],0)): m.box(PF,0,H-.02,-.7,np.hypot(P[(i+1)%4][0]-P[i][0],P[(i+1)%4][1]-P[i][1]),H+.75,-.03)
    for i,(u0,u1) in ((1,(0,1)),(2,(0,.35))):      # finished stretch of cornice
        a,b=np.array(P[i]),np.array(P[(i+1)%4]); c,d=a+(b-a)*u0,a+(b-a)*u1; L=np.hypot(*(d-c))
        with m.push(wallframe(c,d,0)): m.box(ST,0,H,-.4,L,H+1.6,.12); m.sweep(ST,[(0,0),(.3,.1),(.35,.5),(1.5,.7),(1.9,1.15),(1.95,1.35),(0,1.4)],[(0,H+1.6,0),(L,H+1.6,0)]); [m.box(ST,x-.16,H+1.9,.1,x+.16,H+2.35,1.35,skip='k') for x in np.arange(.5,L,1.05)] if m.near else None
AT_MD=(-27,240)
def medici(m):
    """Palazzo Medici, Michelozzo 1444-: rustic below, smooth above, the corner loggia still open (one arch on each street), three great arches on Via Larga as in Granacci's view of 1494 (Cento vedute LXXVII), ten bays. The Signoria's since 1494; Donatello's bronzes gone. The Riccardi wing (1670) is left out"""
    pts=[(-54.5,212.0),(-17,195),(-.6,232.3),(-38.2,249)]; P,H=palace3(m,pts,AT_MD,[(0,9.2),(9.2,16.0),(16.0,22.4)],(10,10,10,10),240,doors=((1,4),),loggia=((0,9),(1,0),(1,8)),rust=(1.05,.35,.08),trim='trim_pietraforte',win=(2.2,4.3)); court_roof(m,pts,AT_MD,H+2.4,14.0,over=2.1,rise=2.45)
    for i in range(4):
        a,b=P[i],P[(i+1)%4]; L=np.hypot(b[0]-a[0],b[1]-a[1])
        TR='trim_pietraforte'
        with m.push(wallframe(a,b,0)):     # the great cornice, ten feet high: dentils, egg and dart, leaf brackets under a deep slab (first of its kind since antiquity)
            m.box(TR,0,H,-.4,L,H+.55,.10); m.sweep(TR,[(0,0),(.10,0),(.28,.12),(.30,.32),(.12,.42),(.12,.80),(.42,.95),(.50,1.12),(0,1.14)],[(-.0,H+.5,0),(L+.0,H+.5,0)],caps=False); m.sweep(TR,[(0,0),(1.86,0),(1.92,.20),(2.06,.42),(2.06,.56),(0,.60)],[(-2.0,H+1.86,0),(L+2.0,H+1.86,0)])
            m.box(TR,-.42,H+1.55,-.4,L+.42,H+1.88,.42)
            if m.near:
                n=int(L/.29); [m.box(TR,(k+.18)*L/n,H+.83,.1,(k+.82)*L/n,H+1.05,.34,tint=.96,skip='k') for k in range(n)]
            n=int(round(L/.98))
            for k in range(n+1):
                x=k*L/n; pr=Polygon([(.40,1.46),(.40,.98),(.62,1.02),(.95,1.16),(1.38,1.20),(1.62,1.10),(1.74,1.22),(1.76,1.86),(.40,1.86)])
                if m.near:
                    with m.push(T(x,H,0),RY(-pi/2)): m.extrude(TR,pr,-.17,.17,back=True,tint=.96+.06*((k*7)%5)/5); m.tube(TR,[(1.62,1.24,-.19),(1.62,1.24,.19)],.10,8); m.tube(TR,[(.56,1.16,-.19),(.56,1.16,.19)],.09,8)
                else: m.box(TR,x-.17,H+1.05,.4,x+.17,H+1.86,1.7,skip='kt')
    # walled garden behind, with David's empty pedestal and potted lemons
    with m.push(wallframe(P[2],P[3],0)): m.box(PF,0,-1,.0,37,4.2,.0+.01) if False else None
AT_PT=(-487,-869)
def pitti(m):
    """Luca Pitti's palace of 1458-: seven bays, three storeys of the heaviest rustication in the city, unfinished and roughly roofed; belonged to the Pitti until 1549"""
    a,b=np.array([-466.0,-856.4]),np.array([-513.4,-886.4]); u=(b-a)/np.hypot(*(b-a)); n=np.array([-u[1],u[0]])*1; n=n if n@np.array([.5,-.85])>0 else -n      # front faces north-west; the hill is behind
    L=56.0; c=(a+b)/2; a=c-u*L/2; b=c+u*L/2; D=27.0; pts=[tuple(b),tuple(a),tuple(a+n*D),tuple(b+n*D)]; P=loc(pts,AT_PT)
    if area2(P)>0: pts=[pts[1],pts[0],pts[3],pts[2]]; P=loc(pts,AT_PT)
    S3=[(0,13.0),(13.0,24.6),(24.6,36.0)]
    for i in range(4):
        p,q=P[i],P[(i+1)%4]; LL=np.hypot(q[0]-p[0],q[1]-p[1]); nb=7 if LL>40 else 3
        with m.push(wallframe(p,q,0)):
            for s,(y0,y1) in enumerate(S3):
                o=[]
                for k in range(nb):
                    x=(k+.5)*LL/nb
                    if s==0: o.append(dict(g=round_arch(x,.3,3.9,8.8,18),depth=1.2,back='wood_dark',leaves=True) if i==0 and k in(1,3,5) else dict(g=rect(x,5.4,1.5,1.9),depth=.9,frame=(ST,.25,.08)))
                    else: o.append(dict(g=round_arch(x,y0+1.2,3.6,7.4,18),depth=1.1,frame=None))
                wall(m,PF,sbox(0,y0 if s else -4,LL,y1),o); blocks(m,PF,sbox(0,y0,LL,y1-.9),[g['g'].buffer(1.0 if g['g'].area>5 else .1) for g in o],seed=280+i*5+s,ch=(.7,1.0),bl=(1.2,3.6),proud=(.08,.42 if s==0 else .28),bevel=.12,joint=.05,true=True,film=((.7,1.0),(1.2,3.4))); [ring_(m,g['g'],k,1.0) for k,g in enumerate(o) if g['g'].area>5]
                m.box(ST,0,y1-.9,0,LL,y1-.55,.5,skip='k'); [m.lathe(ST,[(0,0)],3) for _ in()]
    hiprect_on(m,P,36.0,4.6,1.3)
def hiprect_on(m,P,y,h,over):
    P=np.array(P); a=P[1]-P[0]; L=np.hypot(*a); D=np.hypot(*(P[2]-P[1]))
    with m.push(wallframe(P[0],P[1],0)): hiprect(m,0,L,-D,0,y,h,over)
AT_IN=(405,350)
def innocenti(m):
    """Brunelleschi's loggia of the foundling hospital, 1419-: nine bays, Corinthian columns, pedimented windows, roundels of the swaddled child by Andrea della Robbia (1487). In 1505 the bay ends are still plain"""
    a,b=(370.6,322.6),(414.8,380.2); F,L=fr(b,a,AT_IN); 
    # the front looks north-west... the square lies on the west side of the hospital
    c=np.array([(a[0]+b[0])/2-AT_IN[0],-((a[1]+b[1])/2-AT_IN[1])]); 
    with m.push(F):
        n=9; W0=(L-n*5.75)/2; p=5.75; D=5.6; y0=1.6; h=7.0; mt='wall_plaster_white'
        for k in range(9): m.box(ST,-.5,-1,0,L+.5,y0-k*.18+.0-.02,1.2+k*.42,skip='kb')
        m.quad('paving_brick',(0,y0,0),(L,y0,0),(L,y0,-D),(0,y0,-D))
        arches=unary_union([round_arch(W0+(k+.5)*p,y0,p-.62,h+.0,22 if m.near else 10) for k in range(n)]); wall_=sbox(0,y0-.2,L,11.2).difference(arches); m.extrude(mt,wall_,-.6,0,back=True)
        for k in range(n+1): 
            x=W0+k*p; column(m,ST,x,-.3,y0,y0+4.35,.3,seg=18 if m.near else 7)
        for k in range(n):
            g=round_arch(W0+(k+.5)*p,y0,p-.62,h,22); r=g.buffer(.28).difference(g).intersection(sbox(-9,y0+4.3,99,99)); m.extrude(ST,r,0,.09)
        if m.near:
            for k in range(1,n):
                x=W0+k*p; c_=circle(x,8.95,.62,26); m.extrude(mt,c_.buffer(.1).difference(c_),0,.1); m.poly('majolica',c_,.04); 
                with m.push(T(x,8.42,.06)): m.lathe('majolica',[(.02,0),(.1,.04),(.15,.3),(.17,.62),(.08,.76)],10,scale=(1,.6),tint=(1.9,1.9,1.9)); m.lathe('majolica',[(0,.72),(.07,.76),(.09,.86),(0,.97)],9,scale=(1,.8),tint=(1.9,1.9,1.9)); [m.tube('majolica',[(s*.13,.6,.03),(s*.3,.5,.06),(s*.33,.36,.1)],[.05,.04,.035],6,tint=(1.9,1.9,1.9)) for s in(-1,1)]
        m.box(ST,-.1,11.2,-.6,L+.1,11.6,.14); m.sweep(ST,[(0,0),(.14,.05),(.2,.4),(.5,.55),(.55,.75),(0,.8)],[(0,11.6,.0),(L,11.6,.0)])
        ops=[dict(g=rect(W0+(k+.5)*p,13.4,1.15,2.1),depth=.35,frame=(ST,.2,.09)) for k in range(n)]; m.push(T(0,0,-.05)); wall(m,mt,sbox(0,12.3,L,17.4),ops); m.pop(); [m.extrude(ST,Polygon([(W0+(k+.5)*p-.95,15.75),(W0+(k+.5)*p+.95,15.75),(W0+(k+.5)*p,16.35)]),0,.28,smooth=False) for k in range(n)]
        m.quad(mt,(0,y0,-D),(L,y0,-D),(L,11,-D),(0,11,-D)); [m.poly('wood_dark',rect(W0+(k+.5)*p,y0,1.5,3.2),-D+.03) for k in(1,4,7)]
        for k in range(n): # shallow sail vaults
            m.quad(mt,(W0+k*p,8.9,-D),(W0+(k+1)*p,8.9,-D),(W0+(k+1)*p,8.9,-.6),(W0+k*p,8.9,-.6))
        for x in(0,L): m.quad(mt,*([(x,0,-13),(x,0,0),(x,17.4,0),(x,17.4,-13)] if x==0 else [(x,0,0),(x,0,-13),(x,17.4,-13),(x,17.4,0)]))
        gable(m,0,L,-13,0,17.4,2.6,1.1,ends=mt); rng=np.random.default_rng(8); m.push(wallframe((L,-13),(0,-13),0)); wall(m,mt,sbox(0,-1,L,17.4),[dict(g=rect((k+.5)*L/12+rng.normal(0,.4),y,1.0,1.7),depth=.35,frame=(ST,.15,.05)) for y in(5.2,12.6) for k in range(12) if rng.random()<.8]); m.pop()
SK=dict(bargello=(bargello,AT_BG),badia=(badia,AT_BD),orsanmichele=(orsanmichele,AT_OR),san_lorenzo=(san_lorenzo,AT_SL),santo_spirito=(santo_spirito,AT_SS),palazzo_strozzi=(strozzi,AT_ST),palazzo_medici=(medici,AT_MD),palazzo_pitti=(pitti,AT_PT),innocenti=(innocenti,AT_IN))
if __name__=='__main__':
    for k in(sys.argv[1:] or SK): m=Mesh(0); SK[k][0](m); D=merged(m); print(k,sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
