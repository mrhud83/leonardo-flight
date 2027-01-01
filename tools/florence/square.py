"""The cathedral square in 1505, beside the three great buildings (docs/DUOMO_REVIEW.md, part K):
- column of San Zanobi north of the Baptistery: plain marble shaft with an iron tree and a cross [E for every size]
- loggia of the Misericordia, later del Bigallo, at the corner of the Via dei Calzaiuoli, 1352-58 (Horner 1884, ch. V); plan from the map, forms after general knowledge [S]
- the row of equal house fronts ordered in 1388-90: one sill line at 12 braccia = 7.0 m, stone piers, arches below (Guasti 1887, p. CVII, docs 386-390). That it is the south side is a guess [E]
- front of the cathedral works behind the choir, seven windows and carved shields (Guasti 1887, doc. 393). Place and height are guesses [E]
World metres: x east, z south."""
from lib import *
import sculpt
from arch import voussoirs,chimney,putlogs,PLA,shutters
from duomo import WM,GM,PM,statue,twist
PF,TP,RB='stone_pietraforte','trim_pietraforte','stone_rubble'
def eave(m,x0,x1,y,out,rng,mat='wood_dark'):
    """rafter ends under a tiled eave"""
    if not m.near: return
    for x in np.arange(x0+.2,x1,.62): q=x+rng.normal(0,.03); m.box(mat,q-.06,y-.20,-.1,q+.06,y-.06,out-.06,skip='k',tint=rng.uniform(.7,1.1))
    m.box(mat,x0,y-.07,-.1,x1,y-.03,out,skip='k',tint=.8)
def uniform_row(m,a,b,n,depth,seed,H=14.4):
    a,b=np.array(a,float),np.array(b,float); L=np.hypot(*(b-a)); w=L/n; rng=np.random.default_rng(seed)
    with m.push(wallframe(a,b,0)):
        for k in range(n):
            r=np.random.default_rng(seed*31+k); x0=k*w; pl=PLA[r.integers(len(PLA))]; t=r.uniform(.82,1.05); ops=[]; lo=[]
            with m.push(T(x0,0,0)):
                xs=(w*.30,w*.72) if k%2==0 else (w*.28,w*.70); G=[]
                for q,x in enumerate(xs):      # below: shop arch and house door
                    g=round_arch(x,0,2.45,4.55,14) if (q+k)%2==0 else round_arch(x,0,1.45,3.35,12); G.append(g); lo.append(dict(g=g,depth=.55,back='interior') if (q+k)%2==0 else dict(g=g,depth=.55,leaves=True,back='wood_dark'))
                    if (q+k)%2: lo.append(dict(g=rect(x,5.0,.55,.6),depth=.35,back='interior'))
                wall(m,PF,sbox(0,-1.2,w,6.78),lo,tint=t)
                if m.near: [voussoirs(m,PF,g,13 if g.area>6 else 9,.46,.06,seed=seed+k*3+j) for j,g in enumerate(G)]
                for q,g in enumerate(G):
                    if (q+k)%2==0 and m.near:      # stone counter, a shutter let down over half of it, a beam with a hook
                        x=g.centroid.x; m.box(PF,x-1.2,0,-.30,x-.1,.92,.16,skip='kb',tint=.9); m.box(TP,x-1.26,.92,-.34,x-.06,1.02,.24,skip='',tint=.95); m.tube('wood_dark',[(x-1.25,2.9,-.2),(x+1.25,2.9,-.2)],.06,6)
                nw=3 if w>8 else 2; up=[]; wx=[(j+.5)*w/nw for j in range(nw)]
                for x in wx: up.append(dict(g=round_arch(x,7.0+.18,1.08,2.05,12),depth=.34,back='cloth_oiled' if r.random()<.55 else 'interior')); up.append(dict(g=rect(x,11.55,.78,1.05),depth=.3,back='interior'))
                putlogs(r,w,7.6,H-.6,up,pitch=2.2,size=.11,keep=.5)
                wall(m,pl,sbox(0,6.78,w,H),up,tint=t)
                if m.near:
                    for j,x in enumerate(wx):
                        voussoirs(m,TP,round_arch(x,7.18,1.08,2.05,12),9,.30,.05,seed=seed+k*7+j)
                        for s in(-1,1): m.box(TP,x+s*.60-.07,7.18,0,x+s*.60+.07,8.72,.05,skip='kb',tint=r.uniform(.85,1.05))
                        for yy in(7.9,): [m.tube('iron',[(x+s*.72,yy+1.3,0),(x+s*.72,yy+1.3,.30),(x+s*.72,yy+1.22,.36)],.016,5) for s in(-1,1)]
                        f=rect(x,11.55,.78,1.05); m.extrude(TP,f.buffer(.12,join_style=2).difference(f),0,.05,smooth=False,tint=r.uniform(.85,1.05))
                        if r.random()<.6: shutters(m,x,11.55,.78,1.05,.0,open_=r.uniform(.4,1.),rng=r,mat='wood_shutter_brown')
                # the common lines: sill at twelve braccia, second string, piers of stone between the houses
                m.box(TP,0,6.78,0,w,7.0,.16,skip='k',tint=.95); m.box(TP,0,7.0,0,w,7.12,.24,skip='k'); m.box(TP,0,10.95,0,w,11.12,.14,skip='k',tint=.95)
                for x in((0,),(0,w))[k==n-1]:
                    if m.near:
                        y=0; 
                        while y<H-.2: h=r.uniform(.36,.58); ww=.46+.10*(r.random()<.5); m.box(PF,x-ww,y,-.1,x+ww,min(y+h-.012,H-.2),.13+r.uniform(-.012,.012),skip='k',tint=r.uniform(.82,1.12)); y+=h
                    else: m.box(PF,x-.5,0,0,x+.5,H-.2,.13,skip='kb')
                out=1.15; eave(m,0,w,H,out,r); rise=depth*.16; slope(m,[(0,H-.02,out),(w,H-.02,out),(w,H+rise+.2,-depth/2),(0,H+rise+.2,-depth/2)]); slope(m,[(w,H-.02,-depth-.4),(0,H-.02,-depth-.4),(0,H+rise+.2,-depth/2),(w,H+rise+.2,-depth/2)][::1])
                m.box(pl,0,0,-depth,w,H,-.6,skip='kbt' if False else 't',tint=t*.95)
                for s in((0,) if k==0 else ())+((w,) if k==n-1 else ()): e_=(rise+.22)/(depth/2+1.15)*1.15; m.add(pl,[(s,H-.6,-.0),(s,H-.6,-depth),(s,H+.02,-depth),(s,H+rise+.15,-depth/2),(s,H-.07+e_,-.0)],[[0,1,2],[0,2,3],[0,3,4],[2,1,0],[3,2,0],[4,3,0]],tint=t*.95)
                if r.random()<.8: chimney(m,w*r.uniform(.2,.8),H+rise-.3,-depth*.35,r)
def zanobi(m,x,z):
    """the elm that flowered in winter when the bier of the saint touched it: a shaft on steps, an iron tree and a cross"""
    with m.push(T(x,0,z)):
        m.prism('marble_aged',[(1.35*np.sin(a),1.35*np.cos(a)) for a in np.arange(8)*pi/4+pi/8],-.8,.22); m.prism('marble_aged',[(.95*np.sin(a),.95*np.cos(a)) for a in np.arange(8)*pi/4+pi/8],.22,.46); m.box('marble_aged',-.42,.46,-.42,.42,1.25,.42,skip='b')
        n=22 if m.cine else 14 if m.near else 6; m.lathe('marble_aged',[(.44,1.25),(.44,1.34),(.36,1.40),(.42,1.48),(.36,1.56),(.30,1.64),(.295,3.2),(.262,5.9),(.30,5.96),(.27,6.04)],n); m.lathe('marble_aged',[(.27,6.04),(.30,6.30),(.42,6.56),(.47,6.62),(.47,6.74),(0,6.78)],n)
        m.lathe('marble_aged',[(.30,6.78),(.24,7.0),(.12,7.12),(0,7.14)],n); rng=np.random.default_rng(429)
        g=unary_union([sbox(-.055,0,.055,1.55),sbox(-.42,.92,.42,1.03)]+[circle(a,b,.085,8) for a,b in((-.45,.975),(.45,.975),(0,1.6))]); 
        with m.push(T(0,7.1,0)): m.extrude('marble_aged',g,-.05,.05,back=True)
        if m.near:      # the iron tree on the shaft
            m.tube('iron',[(0,3.5,.30),(.02,3.9,.33),(-.01,4.4,.31),(0,4.9,.29)],.022,5)
            for q in range(9):
                s=(-1)**q; y=3.75+q*.13; r=.30-.018*q; p=[(0,y,.30),(s*r*.5,y+.10,.33),(s*r,y+.26,.28)]; m.tube('iron',p,.011,4)
                for d in(0,.5,1.): c=np.array(p[1])*(1-d)+np.array(p[2])*d; m.poly('iron',foil(c[0],c[1],.045,3,rng.uniform(0,6),3),c[2]+.02)
        else: m.box('iron',-.25,3.6,.28,.25,4.9,.33)
        for a in(0,pi/2,pi,3*pi/2):
            with m.push(RY(a)): m.box('iron',-.30,2.62,.28,.30,2.67,.31)
def bigallo(m,at=(-53.2,30.6)):
    """corner x -53.2, z 30.6; one rich round arch to the square, one to the street, on twisted corner piers; small chapel storey with paired windows; broad eave. west of it the plain house of the company"""
    W,D=7.7,6.8; X0,Z0=at[0]-W,at[1]; Hc=10.9
    def side(a,b,main,seed):
        L=np.hypot(b[0]-a[0],b[1]-a[1]); r=np.random.default_rng(seed)
        with m.push(wallframe(a,b,0)):
            g=round_arch(L/2,.55,L-2.3,5.5,26); wall(m,WM,sbox(0,-1,L,7.15),[dict(g=g,depth=.75,back=None)],tint=.95)
            if m.near:
                for d,mt,z in((.10,WM,.16),(.34,PM,.07),(.58,WM,.13)): h=round_arch(L/2,.55,L-2.3+2*d,5.5+d,26); q=round_arch(L/2,.55,L-2.3+2*d+.30,5.5+d+.15,26); m.extrude(mt,q.difference(h).intersection(sbox(-9,3.0,99,99)),0,z)
                R_=(L-2.3)/2; cy=.55+5.5-R_
                for k in range(15):      # small heads and leaves in the archivolt
                    t=pi*(k+.5)/15; c=(L/2+(R_+.48)*np.cos(t),cy+(R_+.48)*np.sin(t))
                    with m.push(T(c[0],c[1],.07),RZ(t-pi/2)): m.lathe(WM,[(0,-.12),(.09,-.05),(.11,.03),(.05,.12),(0,.15)],7)
                for s in(-1,1):
                    X=L/2+s*(L/2-.57); m.box(WM,X-.50,0,0,X+.50,.55,.30,skip='kb'); [twist(m,WM,X+q*.24,.16,.75,3.35,.12) for q in(-1,1)]; m.box(WM,X-.50,3.5,0,X+.50,3.85,.32,skip='k')
                    for q in range(3): gg=sbox(X-.36,4.15+q*.95,X+.36,4.95+q*.95); m.poly(GM,gg.difference(gg.buffer(-.09,join_style=2)),.006); sculpt.carve(m,WM,gg.buffer(-.12,join_style=2),.005,.09,sculpt.scene('quatre',seed*7+q+int(s>0)*3),2.6,4.32+q*.95,N=40 if m.cine else 12)
                # railing of wrought iron in the arch
                for q in np.arange(L/2-R_+.12,L/2+R_,.17): m.tube('iron',[(q,.55,-.35),(q,2.35,-.35),(q,2.55,-.35)],.012,4)
                for y in(.75,1.6,2.35): m.tube('iron',[(L/2-R_,y,-.35),(L/2+R_,y,-.35)],.018,5)
            m.box(WM,0,7.0,0,L,7.22,.22,skip='k'); m.box(GM,0,7.22,0,L,7.36,.05,skip='kb')
            ops=[]; 
            for x in((L*.27,L*.73) if main else (L*.5,)): ops.append(bifora(m,x,7.95,1.35,2.2,WM,depth=.4,frame=(TP,.15,.10)))
            wall(m,WM if False else 'wall_plaster_cream',sbox(0,7.15,L,Hc),ops,tint=.95)
            if main and m.near:      # three painted tabernacles with small figures over the arch
                for x in(L*.27,L*.5,L*.73): m.box(WM,x-.30,6.2,0,x+.30,6.32,.30); sculpt.carved(m,x,6.32,.14,.66,WM,cell=.026 if m.cine else .07,dress='mantle',hair='veil' if x==L*.5 else 'long',seed=int(x*9))
            m.box(TP,0,Hc-.3,0,L,Hc-.12,.16,skip='k'); eave(m,-.0,L,Hc,1.5,r)
    side((X0+W,Z0+D),(X0+W,Z0),False,2); side((X0+W,Z0),(X0,Z0),True,1)
    # inside: paving, a vault, an altar wall with a painted Madonna
    m.poly('paving_flag',sbox(X0,Z0,X0+W,Z0+D),.10,plane='xz',tint=.8); m.add('wall_plaster_cream',[(X0,6.4,Z0),(X0+W,6.4,Z0),(X0+W,6.4,Z0+D),(X0,6.4,Z0+D)],[[0,1,2],[0,2,3]],tint=.6)
    with m.push(wallframe((X0,Z0+D-.3),(X0+W,Z0+D-.3),0),RY(pi),T(0,0,0)): m.box('wall_plaster_cream',-W,0,-.1,0,6.5,.0,tint=.7)
    with m.push(wallframe((X0+.3,Z0),(X0+.3,Z0+D),0),RY(0)): m.box('wall_plaster_cream',0,0,-.2,D,6.5,.0,skip='b',tint=.7)
    e=1.5; hc=(X0+W/2+1.0,Hc+2.0,Z0+D/2); slope(m,[(X0+W+e,Hc,Z0-e),(X0,Hc,Z0-e),(X0,hc[1],hc[2]),hc]); slope(m,[(X0+W+e,Hc,Z0+D),(X0+W+e,Hc,Z0-e),hc,(hc[0],hc[1],Z0+D)])
    m.box('wood_dark',X0,Hc-.03,Z0-e+.06,X0+W+e-.06,Hc,Z0+D,tint=.75)
    # the company's house to the west and the houses behind, on the rest of the plot
    from arch import house
    with m.push(wallframe((X0,Z0+.0),(X0-11.1,Z0+.55),0)): house(m,11.1,11.8,12.6,353,floors=3,jetty=False,shop=False,mat='wall_plaster_cream',roof='gable'); m.box('wall_plaster_cream',-.03,0,-.9,.02,12.5,-.01)
    with m.push(wallframe((X0+W,43.0),(X0+W,Z0+D),0)): house(m,43.0-Z0-D,7.6,16.8,355,floors=4,jetty=False,shop=True,roof='gable'); m.box('wall_plaster_cream',43.0-Z0-D-.02,0,-.9,43.0-Z0-D+.03,16.7,-.01)
def opera(m,a=(138.3,-13.2),b=(145.1,13.9)):
    """front of the works: rough stone below with a cart gate into the yard, seven windows above in one line, shields of the Wool Guild (lamb) and of the works between them"""
    a,b=np.array(a),np.array(b); d=(b-a)/np.hypot(*(b-a)); n=np.array([d[1],-d[0]]); a,b=a-n*.0,b; a,b=b,a
    L=np.hypot(*(b-a)); rng=np.random.default_rng(393); H=10.2
    nn=np.array([-(b-a)[1],(b-a)[0]])/L
    for s in(1,-1):
        if (a+nn*s)[0]<a[0]: off=nn*s
    a=a+off*.30; b=b+off*.30
    fr=wallframe(a,b,0); 
    if (fr[:3,:3]@np.array([0,0,1]))[0]>0: fr=wallframe(b,a,0)
    with m.push(fr):
        gate=round_arch(L*.44,0,3.3,4.3,16); dr=round_arch(L*.78,0,1.5,3.1,12); ops=[dict(g=gate,depth=.5,back='wood_dark',leaves=True),dict(g=dr,depth=.4,back='wood_dark',leaves=True)]+[dict(g=rect(L*q,2.6,.7,.8),depth=.3,back='interior') for q in(.12,.27,.62,.91)]
        putlogs(rng,L,.8,5.0,ops,pitch=2.5,keep=.6); wall(m,PF,sbox(0,-1.2,L,5.4),ops); m.box(TP,0,5.4,0,L,5.62,.16,skip='k'); up=[]; X=[(q+.5)*L/7 for q in range(7)]
        for x in X: up.append(dict(g=round_arch(x,5.95,1.2,2.5,12),depth=.34,back='glass_window' if m.near else 'glass_dark'))
        putlogs(rng,L,5.9,H-.5,up,pitch=2.,size=.11,keep=.4); wall(m,'wall_plaster_cream',sbox(0,5.4,L,H),up,tint=.95)
        if m.near:
            voussoirs(m,PF,gate,15,.55,.07,seed=1); voussoirs(m,PF,dr,11,.42,.06,seed=2)
            for j,x in enumerate(X):
                voussoirs(m,TP,up[j]['g'],9,.30,.05,seed=10+j)
                if j<6:
                    xs=x+L/14; g=Polygon([(xs-.42,8.9),(xs+.42,8.9),(xs+.42,8.25),(xs,7.75),(xs-.42,8.25)]); m.extrude(WM,g.buffer(.07,join_style=2),0,.07,smooth=False); m.extrude(WM,g,.07,.10,smooth=False,tint=.85)
                    if j%2: m.poly(GM,Polygon([(xs-.20,8.05),(xs+.20,8.05),(xs+.12,8.6),(xs-.12,8.6)]),.106)
                    else: sculpt.carve(m,WM,g.buffer(-.06),.10,.07,[sculpt.put_(sculpt.beast,0,.2,0,.8)],1.9,7.95,N=40 if m.cine else 14)
        m.box(TP,0,H-.32,0,L,H-.14,.14,skip='k'); eave(m,0,L,H,.95,rng); D=10.5; r_=2.0; slope(m,[(-.1,H,1.0),(L+.1,H,1.0),(L+.1,H+r_+.2,-D/2),(-.1,H+r_+.2,-D/2)]); slope(m,[(L+.1,H,-D-.5),(-.1,H,-D-.5),(-.1,H+r_+.2,-D/2),(L+.1,H+r_+.2,-D/2)])
        m.box(PF,0,-1,-D,L,H,-.6,skip='bt'); e_=(r_+.2)/(D/2+1.0)
        for x in(0,L): m.add(PF,[(x,H-.5,0),(x,H-.5,-D),(x,H+.02,-D),(x,H+r_+.14,-D/2),(x,H+e_-.06,0)],[[0,1,2],[0,2,3],[0,3,4],[2,1,0],[3,2,0],[4,3,0]])
        chimney(m,L*.3,H+r_-.3,-D*.4,rng)
def build(m): zanobi(m,-71.5,-31.0); bigallo(m); uniform_row(m,(20.9,56.3),(-13.9,55.1),5,12.0,1388); uniform_row(m,(61.3,57.1),(26.2,56.3),5,13.0,1390)
def build_opera(m):
    with m.push(T(-148,0,0)): opera(m)
