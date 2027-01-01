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
def shoproom(m,x,w,h,r,d=2.7,z=-.5):
    """a shop seen from the street: floor, walls, ceiling beams, shelves with goods, a window to the court that gives the light from behind"""
    a,b=x-w/2-.35,x+w/2+.35; t=r.uniform(.55,.8); pl=PLA[r.integers(len(PLA))]
    for P in([(a,0,z),(a,0,z-d),(a,h,z-d),(a,h,z)],[(b,0,z-d),(b,0,z),(b,h,z),(b,h,z-d)],[(a,h,z),(a,h,z-d),(b,h,z-d),(b,h,z)],[(a,.02,z),(b,.02,z),(b,.02,z-d),(a,.02,z-d)]): q=np.array(P); m.add(pl if np.ptp(q[:,1])>1 else ('wood_dark' if q[0,1]>1 else 'paving_flag'),q,[[0,1,2],[0,2,3],[2,1,0],[3,2,0]],tint=t)
    wx=x+r.choice([-1,1])*w*.28; g=rect(wx,1.5,.72,1.05); wall(m,pl,sbox(a,0,b,h),[dict(g=g,depth=.25,back='cloth_oiled')],tint=t,z=z-d)
    for q in np.arange(a+.4,b,.7): m.box('wood_dark',q-.07,h-.16,z-d,q+.07,h,z,skip='t',tint=.7)
    sx=-np.sign(wx-x); k0=x+sx*w*.22; kind=r.integers(4)
    for y in(.95,1.45,1.95): 
        m.box('wood_shutter_brown',k0-w*.24,y-.035,z-d,k0+w*.24,y,z-d+.36,tint=.9)
        q=k0-w*.24+.05
        while q<k0+w*.24-.12:
            if r.random()<.18: q+=r.uniform(.1,.3); continue
            if kind==0: c=[(.55,.13,.10),(.12,.18,.34),(.62,.50,.26),(.20,.28,.16),(.70,.66,.56)][r.integers(5)]; u=r.uniform(.20,.34); n=r.integers(1,4); [m.box('cloth_dyed',q,y+j*.055,z-d+.05,q+u,y+j*.055+.048,z-d+.30,tint=tuple(np.array(c)*r.uniform(.85,1.15))) for j in range(n)]; q+=u+.02
            elif kind==1: 
                u=r.uniform(.055,.085); 
                with m.push(T(q+u,y,z-d+.18)): m.lathe('majolica',[(u*.6,0),(u,.03),(u*.82,.13),(u,.21),(u*.6,.24),(u*.75,.26),(0,.262)],8,tint=[(.86,.85,.80),(.30,.40,.62),(.72,.48,.18)][r.integers(3)])
                q+=2*u+.02
            elif kind==2:
                u=r.uniform(.07,.12)
                with m.push(T(q+u,y,z-d+.18)): m.lathe('terracotta',[(u*.5,0),(u,.10),(u*.9,.18),(u*.5,.24),(u*.6,.28),(0,.24)],8,tint=r.uniform(.8,1.2))
                q+=2*u+.04
            else: u=r.uniform(.10,.2); m.box('wood_shutter_brown',q,y,z-d+.04,q+u,y+r.uniform(.10,.24),z-d+.28,tint=r.uniform(.7,1.5)); q+=u+.03
    m.box('wood_shutter_brown',x-w*.40,.78,z-1.55,x+w*.08,.84,z-.95,tint=1.1); [m.box('wood_shutter_brown',q-.03,0,z-1.5,q+.03,.78,z-1.0,tint=.8) for q in(x-w*.37,x+w*.05)]
def row1388(m,a,b,seed,depth=11.,ends=(True,True),arches=None):
    """one stretch of the houses cut back to one line in 1388-90 (Guasti 1887, docs 379-390; Follini for the place): piers of rough-faced stone 1 1/2 braccia wide, arches whose stones are 3/4 br at the spring and 1 1/4 br at the
    crown, one sill line at 12 br = 7.0 m, stone up to 15 br = 8.75 m. Above it every owner went on as he could [E]; what fills the arches (shops, doors, walled-up ones) is a guess as well"""
    a,b=np.array(a,float),np.array(b,float); L=np.hypot(*(b-a)); n=max(1,int(round(L/3.85))); p=L/n; PW=.88; w=p-PW; sp=3.55; cr=sp+w/2; R=np.random.default_rng(seed); house=[]; q=0
    while q<n: k=int(R.choice([2,2,3,3,4],p=[.25,.2,.25,.2,.1])); k=min(k,n-q); k=k+1 if n-q-k==1 else k; house.append((q,q+k)); q+=k
    rel=[0]
    with m.push(wallframe(a,b,0)):
        def ring(x,seed_):      # deep arch stones, deeper towards the crown, each a little different
            r=np.random.default_rng(seed_); N=13 if m.near else 7; t=np.linspace(0,pi,N+1); g=.006
            for j in range(N):
                t0,t1=t[j]+g,t[j+1]-g; f=lambda u: w/2+.4375+.2915*np.sin(u)**1.5; pr=.10+r.uniform(-.015,.035); P=[(x+w/2*np.cos(t0),sp+w/2*np.sin(t0)),(x+f(t0)*np.cos(t0),sp+f(t0)*np.sin(t0)),(x+f(t1)*np.cos(t1),sp+f(t1)*np.sin(t1)),(x+w/2*np.cos(t1),sp+w/2*np.sin(t1))]
                o=Polygon(P).intersection(sbox(x-p/2+.01,0,x+p/2-.01,99)); m.extrude(PF,o,-.02,pr*.55,smooth=False,tint=r.uniform(.80,1.10)); i_=o.buffer(-.045,join_style=2)
                if m.near and i_.area>.01 and i_.geom_type=='Polygon': m.extrude(PF,i_,pr*.5,pr,smooth=False,tint=r.uniform(.84,1.08))
        for hi,(h0,h1) in enumerate(house):
            r=np.random.default_rng(seed*31+hi); H=float(r.uniform(12.6,16.6)); x0,x1=h0*p,h1*p; W=x1-x0; pl=PLA[r.integers(len(PLA))]; t=float(r.uniform(.80,1.06)); ops=[]; shops=[]; door_=int(r.integers(h0,h1))
            for k in range(h0,h1):
                x=(k+.5)*p; g=round_arch(x,0,w,cr,18); u=r.random()
                if k==door_: ops.append((g,'door',x))
                elif u<.66: ops.append((g,'shop',x))
                elif u<.82: ops.append((g,'walled',x))
                else: ops.append((g,'boards',x))
            for g,k,x in ops:
                if k=='door':      # boarded tympanum with an iron grating, a narrower door under it, a bench of stone
                    d_=rect(x-.1*w*(1 if hi%2 else -1),0,1.35,2.65); inn=g.buffer(.02); wall(m,pl,inn.intersection(sbox(x-w,-.5,x+w,cr+.1)),[dict(g=d_,depth=.28,back='wood_dark',leaves=True,frame=(TP,.17,.05)),dict(g=rect(x,sp+.25,w*.42,.62),depth=.2,back='interior')],tint=t*.9,z=-.50)
                    if m.near: [m.tube('iron',[(x+o,sp+.25,-.50),(x+o,sp+.87,-.50)],.012,4) for o in np.linspace(-w*.16,w*.16,5)]; m.box(PF,x+(.55*w if hi%2==0 else -.55*w)-.28,0,-.48,x+(.55*w if hi%2==0 else -.55*w)+.28,.46,-.05,skip='kb')
                elif k=='walled':
                    z_=-.12-.2*r.random(); wall(m,(pl,RB,'brick_medieval')[r.integers(3)],g.buffer(.02),[dict(g=rect(x,1.55,.80,1.0),depth=.25,back='interior')],tint=t*r.uniform(.8,1.),z=z_)
                    if m.near: [m.tube('iron',[(x+o,1.5,z_+.03),(x+o,2.6,z_+.03)],.013,4) for o in(-.24,0,.24)]; [m.tube('iron',[(x-.42,y,z_+.03),(x+.42,y,z_+.03)],.013,4) for y in(1.85,2.25)]
                elif k=='boards':
                    m.poly('interior',g,-.5); nb=9
                    for q in range(nb): m.extrude('wood_dark',g.intersection(sbox(x-w/2+q*w/nb+.01,0,x-w/2+(q+1)*w/nb-.01,2.7+(sp-2.7)*(q%4>0))),-.42+.02*(q%2),-.38+.02*(q%3),smooth=False,tint=r.uniform(.75,1.2))
                    m.box('wood_dark',x-w/2,2.66,-.46,x+w/2,2.84,-.32)
                else:
                    if not m.near: m.poly('interior',g,-.5); continue
                    shoproom(m,x,w,3.6,r); m.poly('wall_plaster_cream',g.intersection(sbox(x-w,3.3,x+w,9)),-.50,tint=.6); m.box('wood_dark',x-w/2,3.2,-.52,x+w/2,3.36,-.34); ga=r.choice([-1,1]); c0,c1=sorted((x+ga*w/2,x-ga*w*.12)); m.box(PF,c0,0,-.50,c1,.86,.05,skip='kb',tint=.95); m.box(TP,c0-.0,.86,-.56,c1+.04,.97,.16,skip='')
                    s_=r.uniform(.5,1); 
                    with m.push(T((c0+c1)/2,3.18,-.30),RX(-1.05 if r.random()<.6 else -1.35)): m.box('wood_shutter_brown',-(c1-c0)/2+.03,-.0,0,(c1-c0)/2-.03,1.05,.05,skip='',tint=r.uniform(.8,1.2)) if s_>.7 else None
                    if r.random()<.6: m.tube('wood_dark',[(x-w/2+.05,2.95,.02),(x+w/2-.05,2.95,.02)],.035,6)
                ring(x,seed*101+int(x*10))
                if k=='shop' and m.near and r.random()<.75:      # awning of boards or cloth on iron arms
                    G=np.array([[(x-w*.52+w*1.04*u,4.0-.55*v-.05*np.sin(u*pi)*v*2+.012*np.sin(u*40),.12+1.15*v) for u in np.linspace(0,1,13)] for v in np.linspace(1,0,7)]); c=[(.72,.66,.52),(.58,.20,.13),(.55,.50,.36),(.24,.30,.36)][r.integers(4)]; m.grid('cloth_awning',G,tint=c); G2=G.copy(); G2[:,:,1]-=.006; m.grid('cloth_awning',G2,tint=c,flip=True); m.tube('wood_dark',[tuple(G[0,0]),tuple(G[0,-1])],.022,5); [m.tube('iron',[(x+o*w*.5,3.05,.06),(x+o*w*.5,3.42,1.22)],.012,4) for o in(-1,1)]
            # above: windows over the common sill, their number free from house to house
            nw=max(2,int(round(W/r.uniform(2.9,3.7)))); up=[]; wx=[x0+(j+.5)*W/nw+r.normal(0,.05) for j in range(nw)]; top=H-3.0; hh=1.95
            for x in wx:
                g=round_arch(x,7.18,1.06,hh,12); up.append(dict(g=g,depth=.34,back=r.choice(['cloth_oiled','interior','interior','wood_dark'])))
            sm=[]
            if H>13.2:
                for x in wx:
                    if r.random()<.85: sm.append(rect(x+r.normal(0,.08),11.3+r.uniform(-.1,.1),.74,1.0)); up.append(dict(g=sm[-1],depth=.3,back='interior'))
            lo_=sbox(x0,-1.2,x1,8.75); mk=sbox(x0,8.75,x1,H); wall(m,PF,lo_,[dict(g=g,depth=.52,back=None) for g,_,_ in ops]+[dict(g=o['g'].intersection(lo_),depth=.34,back=None) for o in up[:nw]],tint=t*.95); wall(m,pl,mk,[dict(g=o['g'].intersection(mk),depth=o['depth'],back=None) for o in up],tint=t); [m.poly(o['back'],o['g'],-o['depth']) for o in up]
            if m.near:
                for j,x in enumerate(wx):
                    voussoirs(m,TP,round_arch(x,7.18,1.06,hh,12),9,.30,.05,seed=seed+hi*7+j); [m.box(TP,x+s*.59-.07,7.18,0,x+s*.59+.07,8.60,.05,skip='kb',tint=r.uniform(.85,1.05)) for s in(-1,1)]
                    if r.random()<.7: [m.tube('iron',[(x+s*.76,9.05,0),(x+s*.76,9.05,.34),(x+s*.76,8.96,.40)],.016,5) for s in(-1,1)]; m.tube('wood_dark',[(x-.95,9.07,.33),(x+.95,9.07,.33)],.024,5) if r.random()<.6 else None
                for g in sm:
                    m.extrude(TP,g.buffer(.12,join_style=2).difference(g),0,.05,smooth=False,tint=r.uniform(.85,1.05))
                    if r.random()<.65: shutters(m,g.centroid.x,g.bounds[1],.74,1.0,.0,open_=r.uniform(.3,1.),rng=r,mat='wood_shutter_brown')
            out=float(r.uniform(.8,1.5)); eave(m,x0,x1,H,out,r); rise=depth*r.uniform(.13,.18); slope(m,[(x0,H-.02,out),(x1,H-.02,out),(x1,H+rise+.2,-depth/2),(x0,H+rise+.2,-depth/2)]); slope(m,[(x1,H-.02,-depth-.4),(x0,H-.02,-depth-.4),(x0,H+rise+.2,-depth/2),(x1,H+rise+.2,-depth/2)])
            m.box(pl,x0,3.8,-depth,x1,H,-.6,skip='t',tint=t*.9); m.box(pl,x0,0,-depth,x1,3.8,-3.4,skip='bt',tint=t*.9); e_=(rise+.22)/(depth/2+out)*out
            for s in(x0,x1): m.add(pl,[(s,-1,0),(s,-1,-depth),(s,H+.02,-depth),(s,H+rise+.15,-depth/2),(s,H-.07+e_,0)],[[0,1,2],[0,2,3],[0,3,4],[2,1,0],[3,2,0],[4,3,0]],tint=t*.95)
            if r.random()<.8: chimney(m,x0+W*r.uniform(.2,.8),H+rise-.3,-depth*.35,r)
        # the common lines and the piers
        y0=0
        m.box(TP,0,6.80,0,L,7.0,.15,skip='k',tint=.95); m.box(TP,0,7.0,0,L,7.12,.24,skip='k')
        for k in range(n+1):
            x=k*p; y=0; r=np.random.default_rng(seed*7+k); hw=PW/2
            if not m.near: m.box(PF,max(0,x-hw),0,0,min(L,x+hw),sp,.10,skip='kb'); continue
            while y<sp-.05:
                h=min(r.uniform(.34,.56),sp-y); h=sp-y if sp-y-h<.2 else h; cu=[-hw,hw] if r.random()<.5 else [-hw,r.uniform(-.18,.18),hw]
                for c0,c1 in zip(cu,cu[1:]):
                    u0,u1=max(0,x+c0+.007),min(L,x+c1-.007)
                    if u1-u0<.16: continue
                    z1=.09+r.uniform(-.02,.045); tt=r.uniform(.80,1.12); m.extrude(PF,sbox(u0,y+.007,u1,y+h-.007),-.02,z1*.5,smooth=False,tint=tt); i_=sbox(u0,y+.007,u1,y+h-.007).buffer(-.05,join_style=2); m.extrude(PF,i_,z1*.45,z1,smooth=False,tint=tt*1.04)
                y+=h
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
        m.lathe('iron',[(.292,2.60),(.318,2.605),(.320,2.675),(.292,2.68)],n); m.box('iron',-.035,2.585,.30,.035,2.695,.365)      # a hoop close round the shaft, shut with a wedge
def bigallo(m,at=(-53.2,30.6)):
    """corner x -53.2, z 30.6; one rich round arch to the square, one to the street, on twisted corner piers; small chapel storey with paired windows; broad eave. west of it the plain house of the company"""
    W,D=7.7,6.8; X0,Z0=at[0]-W,at[1]; Hc=10.9
    def side(a,b,main,seed):
        L=np.hypot(b[0]-a[0],b[1]-a[1]); r=np.random.default_rng(seed)
        with m.push(wallframe(a,b,0)):
            g=round_arch(L/2,.55,L-2.3,5.5,26); wall(m,WM,sbox(0,-1,L,7.15),[dict(g=g,depth=.75,back=None)],tint=.95); m.poly('wall_plaster_cream',sbox(0,.1,L,6.5).difference(g),-.75,flip=True,tint=.7)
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
def arms(m,g,x,y,z,k):
    """seven painted shields of the works (Guasti 1887, doc. 393, 21 November 1390): Church, King, People, Commune, Guelf party, the halved arms, Liberty. Which hung where is not told; old paint on stone"""
    RED,BL,YE,WH,GN=(.50,.085,.06),(.075,.13,.33),(.66,.47,.13),(.78,.74,.66),(.10,.22,.12); P=lambda c,q,d=0: [m.poly('majolica',h,z+d,tint=c) for h in getattr(q.intersection(g),'geoms',[q.intersection(g)]) if h.geom_type=='Polygon' and h.area>1e-5]; w=.36; R=lambda q,a: shapely.affinity.rotate(q,a,origin=(x,y))
    lily=lambda cx,cy,r: unary_union([Polygon([(cx,cy+r),(cx+r*.24,cy+r*.45),(cx+r*.13,cy-r*.1),(cx-r*.13,cy-r*.1),(cx-r*.24,cy+r*.45)]),sbox(cx-r*.42,cy-r*.20,cx+r*.42,cy-r*.05),Polygon([(cx-r*.16,cy-r*.18),(cx+r*.16,cy-r*.18),(cx+r*.05,cy-r*.75),(cx-r*.05,cy-r*.75)])]+[Polygon([(cx+s*r*a,cy+r*b) for a,b in((.10,-.10),(.22,.28),(.48,.52),(.78,.34),(.70,.08),(.56,.20),(.44,.16),(.28,-.10))]) for s in(-1,1)])
    if k=='church':
        P(RED,g)
        for s in(-1,1): P(YE if s<0 else WH,R(unary_union([sbox(x-.018,y-.30,x+.018,y+.18),circle(x,y-.30,.062,14).difference(circle(x,y-.30,.032,10)),sbox(x,y+.08,x+s*.10,y+.18).difference(sbox(x+s*.045 if s>0 else x-.065,y+.115,x+.065 if s>0 else x-.045,y+.145))]),s*38),.002*(1+(s>0)))
    elif k=='king':
        P(BL,g); [P(YE,lily(x+a*.17+(b%2)*.085,y+.20-b*.16,.075),.002) for b in range(4) for a in(-1,0,1)]; P(RED,unary_union([sbox(x-w,y+.27,x+w,y+.305)]+[sbox(x+a*.14-.016,y+.19,x+a*.14+.016,y+.28) for a in(-2,-1,0,1,2)]),.004)
    elif k=='people': P(WH,g); P(RED,unary_union([sbox(x-.05,y-1,x+.05,y+1),sbox(x-1,y-.02,x+1,y+.08)]),.002)
    elif k=='commune': P(WH,g); P(RED,lily(x,y+.02,.30),.002)
    elif k=='guelf':
        P(WH,g); P(RED,unary_union([Polygon([(x-.05,y+.20),(x+.05,y+.20),(x+.045,y-.05),(x,y-.16),(x-.045,y-.05)]),circle(x-.01,y+.235,.042,10),Polygon([(x-.05,y+.25),(x-.10,y+.222),(x-.045,y+.21)])]+[Polygon([(x+s*a,y+b) for a,b in((.04,.16),(.12,.27),(.27,.24),(.25,.16),(.235,.05),(.20,.10),(.17,-.02),(.14,.06),(.10,-.05),(.04,.02))]) for s in(-1,1)]),.002)
        t=np.linspace(0,1,18); c=np.c_[x-.20+.40*t,y-.19+.045*np.sin(t*9)]; P(GN,unary_union([shapely.LineString(c).buffer(.028),Polygon([(x+.16,y-.20),(x+.26,y-.14),(x+.24,y-.24)]),Polygon([(x-.06,y-.17),(x+.02,y-.08),(x+.05,y-.18)])]),.004)
    elif k=='halved': P(WH,g); P(RED,sbox(x,y-1,x+1,y+1),.002)
    else:
        P(BL,g); q=.040; L_=dict(L=[(0,0,.3,1),(0,0,1,.2)],I=[(.35,0,.65,1)],B=[(0,0,.3,1),(0,.8,.85,1),(0,.4,.85,.6),(0,0,.85,.2),(.65,.1,.95,.9)],E=[(0,0,.3,1),(0,.8,1,1),(0,.4,.8,.6),(0,0,1,.2)],R=[(0,0,.3,1),(0,.8,.9,1),(0,.4,.9,.6),(.65,.5,.95,.9),(.6,0,.95,.42)],T=[(.35,0,.65,1),(0,.8,1,1)],A=[(0,0,.3,.9),(.7,0,1,.9),(.15,.8,.85,1),(.2,.35,.8,.55)],S=[(0,.8,1,1),(0,.5,.3,.9),(0,.4,1,.6),(.7,.1,1,.5),(0,0,1,.2)])
        for i,c in enumerate('LIBERTAS'): X=x-.265+i*.068; Y=y+.245-i*.060; P(YE,unary_union([sbox(X+a*q,Y+b*.075,X+c_*q,Y+d*.075) for a,b,c_,d in L_[c]]),.002)
def opera(m,a=(138.3,-13.2),b=(145.1,13.9)):
    """front of the works: rough stone below with a cart gate into the yard, seven windows above in one line, a shield over each, a round stone with the lamb of the Wool Guild at either end"""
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
                g=Polygon([(x-.36,9.74),(x+.36,9.74),(x+.36,9.18),(x,8.78),(x-.36,9.18)]); m.extrude(WM,g.buffer(.06,join_style=2),0,.07,smooth=False); m.extrude(WM,g,.07,.10,smooth=False,tint=.85)      # seven shields, one over each window arch (Guasti 1887, doc. 393)
                arms(m,g.buffer(-.05,join_style=2),x,9.36,.104,('church','king','people','commune','guelf','halved','liberty')[j])
            for x in(.55,L-.55):      # a round stone with the lamb of the Wool Guild at either end of the row
                c_=circle(x,9.24,.42,28); m.extrude(WM,c_.buffer(.08).difference(c_),0,.09); m.poly(WM,c_,.03,tint=.9); sculpt.carve(m,WM,circle(x,9.24,.38,20),.03,.08,[sculpt.put_(sculpt.beast,0,.2,0,.8)],1.9,8.98,N=44 if m.cine else 16)
        m.box(TP,0,H-.32,0,L,H-.14,.14,skip='k'); eave(m,0,L,H,.95,rng); D=10.5; r_=2.0; slope(m,[(-.1,H,1.0),(L+.1,H,1.0),(L+.1,H+r_+.2,-D/2),(-.1,H+r_+.2,-D/2)]); slope(m,[(L+.1,H,-D-.5),(-.1,H,-D-.5),(-.1,H+r_+.2,-D/2),(L+.1,H+r_+.2,-D/2)])
        m.box(PF,0,-1,-D,L,H,-.6,skip='bt'); e_=(r_+.2)/(D/2+1.0)
        for x in(0,L): m.add(PF,[(x,H-.5,0),(x,H-.5,-D),(x,H+.02,-D),(x,H+r_+.14,-D/2),(x,H+e_-.06,0)],[[0,1,2],[0,2,3],[0,3,4],[2,1,0],[3,2,0],[4,3,0]])
        chimney(m,L*.3,H+r_-.3,-D*.4,rng)
NORTH=[((-50,-53),(-12,-47)),((-12,-47),(43,-46)),((46,-49),(62,-63)),((68,-66),(88,-65)),((88,-65),(99,-57)),((113,-45),(137,-17))]      # the front line of docs 379-390 in world metres (fronts of today)
def build(m): zanobi(m,-71.5,-31.0); bigallo(m)
def canons(m):
    """the wall with gates before the houses of the canons (founded 1343; the wall stood until 1754): rubble, lime worn off in sheets, a tiled top, trees of the court over it [place by the houses behind, height and gates E]"""
    P=[(-49.6,47.4),(-49.4,44.6),(-17.4,44.9),(-12.6,45.0),(21.3,45.3),(26.8,45.4),(50.6,45.9),(51.2,49.4)]; r=np.random.default_rng(1343); H=3.35
    for k,(a,b) in enumerate(zip(P,P[1:])):
        a,b=np.array(b,float),np.array(a,float); L=np.hypot(*(b-a)); gate=k in(2,4)
        with m.push(wallframe(a,b,0)):
            h=5.3 if gate else H; ops=[]
            if gate: ops=[dict(g=round_arch(L/2,0,2.9,4.1,16),depth=.5,back=None)]
            elif L>20: ops=[dict(g=rect(L*.31,0,1.15,2.25),depth=.45,back='wood_dark',leaves=True,frame=(PF,.20,.06))]
            # lime in sheets that have fallen away from the stones
            bl=[blob(r,r.uniform(0,L),r.uniform(.6,h),r.uniform(.8,3.2),r.uniform(.4,1.3)) for _ in range(int(L/2.4)+1)]; lime=unary_union([Polygon(q.exterior) if q.geom_type=='Polygon' else q for q in bl]).intersection(sbox(.02,.25,L-.02,h-.02)) if m.near else Polygon()
            wall(m,RB,sbox(0,-1,L,h),ops,tint=.95); cut=unary_union([o['g'].buffer(.25) for o in ops]) if ops else Polygon()
            for q in getattr(lime.difference(cut),'geoms',[lime.difference(cut)]):
                if q.area>.1 and q.geom_type=='Polygon': m.extrude('wall_plaster_cream',q.simplify(.03),0,.022,smooth=False,tint=r.uniform(.72,.92))
            if not gate:
                with m.push(T(L,0,-.5),RY(pi)): wall(m,RB,sbox(0,-1,L,h),[],tint=.9)
            for x in(0,L): m.add(RB,[(x,-1,0),(x,-1,-.5),(x,h+.1,-.5),(x,h+.1,0)],[[0,1,2],[0,2,3],[2,1,0],[3,2,0]],tint=.9)
            if gate:
                G=ops[0]['g']; wall(m,RB,sbox(0,-1,L,h),[dict(g=G,depth=.0,back=None)],z=-.0,tint=.95) if False else None
                with m.push(T(L,0,-.5),RY(pi)): wall(m,RB,sbox(0,-1,L,h),[dict(g=round_arch(L/2,0,2.9,4.1,16),depth=.02,back=None)],tint=.9)
                if m.near:
                    voussoirs(m,PF,G,17,.52,.07,seed=k); sh=Polygon([(L/2-.36,5.05),(L/2+.36,5.05),(L/2+.36,4.72),(L/2,4.28),(L/2-.36,4.72)]); m.extrude(WM,sh,0,.16,smooth=False)
                    for sg in(-1,1):      # leaves standing open inwards
                        with m.push(T(L/2+sg*1.45,0,-.5),RY(sg*(-1.15 if k==2 else -.8))):
                            for q in range(5): u=sorted((-sg*q*.28,-sg*(q+1)*.28+sg*.012)); m.box('wood_dark',u[0],.05,-.06,u[1],3.0+.9*np.sin((q+.5)/5*pi/2)*.9,0,tint=r.uniform(.8,1.2))
                            for y in(.5,1.7,2.8): u=sorted((0,-sg*1.38)); m.box('wood_dark',u[0],y,0,u[1],y+.14,.05,tint=.85)
            e=.24; slope(m,[(0,h,e),(L,h,e),(L,h+.26,-.25),(0,h+.26,-.25)]); slope(m,[(L,h,-.5-e),(0,h,-.5-e),(0,h+.26,-.25),(L,h+.26,-.25)]); ridge_tiles(m,(-.05,h+.28,-.25),(L+.05,h+.28,-.25))
def build_row(m):
    for k,((a,b),g) in enumerate(zip(NORTH,(47.50,47.66,47.69,47.77,47.81,48.02))):
        with m.push(T(0,g-47.6,0)): row1388(m,a,b,1388+k)
    with m.push(T(0,.1,0)): canons(m)
def build_opera(m):
    with m.push(T(-148,0,0)): opera(m)
