"""The four bridges of 1505, the two weirs and the river mills. y = 0 is the water level of the pool between the weirs (41.8 m)."""
from lib import *
from arch import *
from duomo import statue,WM as WM_
def frame(m,a,b,at):
    """x runs a->b (plan east,north), z to the right hand = downstream for north->south bridges"""
    A=np.array([a[0]-at[0],-(a[1]-at[1])]); B=np.array([b[0]-at[0],-(b[1]-at[1])]); return wallframe(A,B,0),np.hypot(*(B-A))
def body(m,L,spans,W,deck,ysp=1.0,mat=PF,parapet=1.05,cut=2.6,open_=(),pw=None,seed=1,ring=.75,cut_h=None,flat=None):
    """spans: (x0,x1,rise). deck(x) = road height. arches are true segments, barrel full width"""
    hw=W/2; xs=np.linspace(0,L,41 if m.near else 13); prof=[(x,deck(x)) for x in xs]; ar=[seg_arch((a+b)/2,ysp-3.4,b-a,3.4+r,r,18 if m.near else 8) for a,b,r in spans]
    side=Polygon([(0,-3)]+[(L,-3)]+prof[::-1]); g=side.difference(unary_union(ar))
    for s in(1,-1):
        with m.push(T(0,0,s*hw),S(1,1,s)):
            m.poly(mat,g,0); blocks(m,mat,Polygon([(0,.1),(L,.1)]+[(x,y-.1) for x,y in prof[::-1]]),[a.buffer(ring) for a in ar],seed=seed+s,proud=(.01,.05),ch=(.35,.55),bl=(.5,1.3))
            if m.near:
                for a,b,r in spans:      # voussoir ring
                    c=(a+b)/2; w=b-a; R=(w*w/4+r*r)/(2*r); cy=ysp+r-R; th=np.arcsin(w/2/R); n=int(2*th*R/.62)
                    if m.cine:       # wedge stones of uneven breadth and depth, two rings where they are long
                        rv=np.random.default_rng(seed*7+int(a)); q=np.cumsum(rv.uniform(.55,1.5,n+1)); q=(q-q[0])/(q[-1]-q[0]); P_=lambda t,rr: (c+rr*np.sin(-th+2*th*t),cy+rr*np.cos(-th+2*th*t)); j=.008/R/th/2
                        for k in range(n):
                            o=R+ring*rv.uniform(.86,1.12); u,v=q[k]+j,q[k+1]-j; tn=np.ones(3)*rv.uniform(.8,1.15); two=[(R,o)] if rv.random()<.8 else [(R,(R+o)/2-.008),((R+o)/2+.008,o)]
                            for r0,r1 in two: rec(m,'stone_pietraforte',[P_(v,r0),P_(v,r1),P_(u,r1),P_(u,r0)],0,rv.uniform(.05,.12),'rustic',tn,int(rv.integers(1<<30)))
                    else:
                      for k in range(n): t0,t1=-th+2*th*k/n+.0006,-th+2*th*(k+1)/n-.0006; m.extrude(mat,Polygon([(c+R*np.sin(t0),cy+R*np.cos(t0)),(c+(R+ring)*np.sin(t0),cy+(R+ring)*np.cos(t0)),(c+(R+ring)*np.sin(t1),cy+(R+ring)*np.cos(t1)),(c+R*np.sin(t1),cy+R*np.cos(t1))]),0,.10+.03*(k%3)/3,tint=.88+.24*((k*37)%11)/11,smooth=False)
            if parapet: [m.box(mat,x-.03,y-.05,-.38,x+.03,y+parapet,0,skip='b') for x,y in(prof[0],prof[-1])]
            for (x0,y0),(x1,y1) in zip(prof[:-1],prof[1:]):
                if any(a<(x0+x1)/2<b for a,b in open_): continue
                m.add(mat,[(x0,y0-.05,.16),(x1,y1-.05,.16),(x1,y1+.12,.16),(x0,y0+.12,.16),(x0,y0-.05,0),(x1,y1-.05,0),(x0,y0+.12,-.0),(x1,y1+.12,0)],[[0,1,2],[0,2,3],[4,5,1],[4,1,0]])
                if parapet: m.add(mat,[(x0,y0,0),(x1,y1,0),(x1,y1+parapet,0),(x0,y0+parapet,0),(x0,y0,-.38),(x1,y1,-.38),(x1,y1+parapet,-.38),(x0,y0+parapet,-.38)],[[0,1,2],[0,2,3],[5,4,7],[5,7,6],[3,2,6],[3,6,7]])
    for a in ar: 
        with m.push(T(0,0,hw)):
            m.reveal(mat,a.exterior.coords,-W,0)
            if m.cine: m.reveal('interior',a.buffer(.22).exterior.coords,-W+.1,-.1)       # behind the vault: no light through its joints
    for (x0,y0),(x1,y1) in zip(prof[:-1],prof[1:]):
        if m.cine:      # great slabs of pietraforte laid across the way, worn hollow in the middle, with open joints
            a_=np.arctan2(y1-y0,x1-x0); Lp=np.hypot(x1-x0,y1-y0)
            with m.push(T(x0,y0-.05,hw),RZ(a_),RX(-pi/2)): m.poly('stone_pietraforte',sbox(0,0,Lp,2*hw),.0,.38); blocks(m,'paving_flag',sbox(0,0,Lp,2*hw),ch=(.55,.8),bl=(.8,1.7),proud=(.038,.056),bevel=.02,seed=int(x0*10)%9973,joint=.014)
        else: m.add('paving_flag',[(x0,y0,hw),(x1,y1,hw),(x1,y1,-hw),(x0,y0,-hw)],[[0,1,2],[0,2,3]])
    pz=[(spans[i][1],spans[i+1][0]) for i in range(len(spans)-1)]
    for a,b in pz:
        if (int((a+b)*7)+seed)%3: snag(m,(a+b)/2,-(hw+cut*1.25),(b-a)/2,int(a*10)+seed)
    for a,b in pz if flat else ():      # piers that stand straight up to the foot of the shops, flat on top [P]
        c=(a+b)/2
        for s in(1,-1):
            tip=cut*(1.15 if s<0 else 1.0); P=[(a-.05,s*hw),(c,s*(hw+tip)),(b+.05,s*hw)]; P=P if s>0 else P[::-1]; m.prism(mat,P,-3,flat-.28); Q=[(a-.14,s*(hw-.1)),(c,s*(hw+tip+.22)),(b+.14,s*(hw-.1))]; m.prism('paving_flag' if False else mat,Q if s>0 else Q[::-1],flat-.28,flat,bottom=True,tint=.97)
            for (p,q) in zip(P[:-1],P[1:]):
                if m.near:
                    with m.push(wallframe(p,q,0)): blocks(m,mat,sbox(0,-.2,np.hypot(q[0]-p[0],q[1]-p[1]),flat-.28),seed=int(c)+s,proud=(.01,.05),ch=(.34,.55),bl=(.5,1.3))
    for a,b in pz if not flat else ():       # piers with pointed cutwaters both sides, capped by stepped stone hoods
        c=(a+b)/2; h=min(cut_h or 99,ysp+1.7)
        for s in(1,-1):
            tip=cut*(1.25 if s<0 else 1.0); P=[(a-.05,s*hw),(c,s*(hw+tip)),(b+.05,s*hw)]; P=P if s>0 else P[::-1]; m.prism(mat,P,-3,h,top=False); 
            for (p,q) in zip(P[:-1],P[1:]):
                e=[(p[0],h,p[1]),(q[0],h,q[1]),(c,h+1.9,s*hw)]; m.add(mat,e,[[0,1,2]],tint=.95)
                if m.cine:       # the hood is laid in courses too
                    A_,B_,C_=[np.array(v,float) for v in e]; X=(B_-A_)/np.linalg.norm(B_-A_); Z=np.cross(X,C_-A_); Z/=np.linalg.norm(Z); Y=np.cross(Z,X); Mx=np.eye(4); Mx[:3,0]=X; Mx[:3,1]=Y; Mx[:3,2]=Z; Mx[:3,3]=A_
                    with m.push(Mx): blocks(m,mat,Polygon([(0,0),((B_-A_)@X,0),((C_-A_)@X,(C_-A_)@Y)]),seed=int(c)+5,proud=(.02,.06),ch=(.3,.45),bl=(.5,1.1),mend=0)
                if m.near:
                    with m.push(wallframe(p,q,0)): blocks(m,mat,sbox(0,-.2,np.hypot(q[0]-p[0],q[1]-p[1]),h),seed=int(c),proud=(.01,.05))
    return prof,pz
AT_PV=(-230,-566.5)
def shop_row(m,x0,x1,z0,zdir,deck,seed,jut=(),n=12):
    """a block of stone shops of 1345: one arched bay each, one common roof line, a few raised by their private owners after 1495 [E]. jut: bays with a back room on struts over the water After the measured plates of Rohault de Fleury: bays 3.4 m, opening 3.1 m under a flat arch (springing 3.75, crown 4.8), stone counters either side of the way in, tiled hood at 5.15 m, arms between lion heads. His battlements, taken from a miniature, are left off. street face on z=z0, river face 4.7 m out"""
    rng=np.random.default_rng(seed); w=(x1-x0)/n; D=4.67; yb=(deck(x0)+deck(x1))/2; H=6.7; UP=rng.random(n)<.13; UP[list(jut)]=False
    with m.push(S(1,1,zdir)):      # street face looks to -z, river face to +z
        for i in range(n):
            xa=x0+i*w; y=deck(xa+w/2); top=yb+H; up=bool(UP[i]); wa,wb=(-.13 if i==0 else 0),(w+.13 if i==n-1 else w); t=rng.uniform(.88,1.08)
            with m.push(T(xa,0,z0)):
                # river wall
                with m.push(T(0,0,D)):
                    op=[dict(g=rect(w/2+rng.uniform(-.5,.5),y+1.5,.75,.95),depth=.45)]; 
                    if rng.random()<.6: op.append(dict(g=rect(w*.25,y+3.9,.55,.65),depth=.45))
                    wall(m,PF,sbox(wa,y-.16,wb,top),op,tint=t); blocks(m,PF,sbox(wa,y-.10,wb,top),[o['g'].buffer(.03) for o in op],seed=seed*50+i,proud=(.01,.04),ch=(.28,.42),bl=(.4,1.0))
                    if m.near:
                        g=op[0]['g'].bounds
                        for q in range(4): xx=g[0]+.1+q*.18; m.box('iron',xx,g[1],-.12,xx+.025,g[3],-.095)
                        shutters(m,(g[0]+g[2])/2,g[1],.75,.95,.04,rng.uniform(1.2,2.9))
                        if rng.random()<.5: k=rng.uniform(.6,w-.6); m.tube('wood_dark',[(k,y+3.0,0),(k,y+3.15,1.7)],.045,5); m.tube('rope',[(k,y+3.14,1.6),(k,y-3.2,1.62)],.014,4); m.lathe('wood_dark',[(.0,0),(.13,0),(.17,.3)],8) if False else None
                    if i in jut:      # a back room over the water on slanting timbers: most are later, a few may have stood in 1505 [P, E]
                        J=.95; a_,b_=.35,w-.35; yy=y+.25; mt=PLA[(seed+i)%6]
                        for p_,r_,g_ in(((a_,J),(b_,J),1),((b_,J),(b_,0),0),((a_,0),(a_,J),0)):
                            with m.push(wallframe(p_,r_,0)): l_=float(np.hypot(r_[0]-p_[0],r_[1]-p_[1])); wall(m,mt,sbox(0,yy,l_,yy+2.55+(0 if g_ else 0)),[dict(g=rect(l_/2,yy+1.05,.7,.85),depth=.12,frame=('wood_dark',.09,.04))] if g_ else [],tint=t)
                        m.poly(mt,sbox(a_,yy,b_,yy+2.55),.01) if False else None; m.box('wood_dark',a_-.08,yy-.18,-.1,b_+.08,yy,J+.08); slope(m,[(a_-.2,yy+2.48,J+.3),(b_+.2,yy+2.48,J+.3),(b_+.2,yy+2.95,0),(a_-.2,yy+2.95,0)]); [m.add(mt,[(x_,yy+2.5,0),(x_,yy+2.5,J),(x_,yy+2.9,0)],[[0,1,2]] if x_<w/2 else [[2,1,0]]) for x_ in(a_+.01,b_-.01)]
                        if m.near: [m.tube('wood_dark',[(x_,yy-.1,J-.08),(x_,yy-1.35,-.05)],.085,6) for x_ in np.linspace(a_+.15,b_-.15,4)]
                    if up:   # a low plastered storey added on top
                        h2=2.5; op=[dict(g=rect(w/2,top+.75,.8,1.0),depth=.25,frame=(ST,.12,.04))]; wall(m,PLA[i%6],sbox(0,top,w,top+h2),op,tint=t)
                # street front
                with m.push(RY(pi),T(-w,0,0)):
                    ow=w-.40; g=seg_arch(w/2,y,ow,4.8,1.05,10); wall(m,PF,sbox(w-wb,y-.4,w-wa,top),[dict(g=g,depth=1.7,back='interior',reveal='wall_plaster_grey')],tint=t); blocks(m,PF,sbox(w-wb,y,w-wa,top),[g.buffer(.40)],seed=seed*70+i,proud=(.01,.035),ch=(.28,.42),bl=(.4,1.0)); flat_wedges(m,w/2,y+3.75,ow,1.05,13,.36,.05,seed*9+i)
                    if up: wall(m,PLA[i%6],sbox(0,top,w,top+2.5),[dict(g=rect(w/2,top+.75,.85,1.1),depth=.25,frame=(ST,.12,.04))],tint=t)
                    if m.near:
                        bw=w-1.0; kw=(ow-.85)/2
                        for y_ in(1.35,1.95,2.55):      # shelves with the stock
                            m.box('wood_dark',w/2-ow/2+.05,y+y_,-1.66,w/2+ow/2-.05,y+y_+.035,-1.32); u_=w/2-ow/2+.25
                            while u_<w/2+ow/2-.3:
                                r_=rng.uniform(.05,.12); h_=rng.uniform(.10,.34); k_=rng.random(); u_+=r_*2.1+rng.exponential(.12)
                                with m.push(T(u_,y+y_+.035,-1.49)): m.lathe(('terracotta','wood_dark','stone_serena')[int(k_*3)] if False else 'wood_dark' if k_<.45 else 'roof_coppo',[(r_*.6,0),(r_,h_*.45),(r_*.55,h_*.85),(r_*.68,h_)],8,tint=rng.uniform(.8,1.5))
                        for a_ in(w/2-ow/2,w/2+ow/2-kw): m.box(PF,a_,y-.05,-.50,a_+kw,y+.98,-.06,skip='b',tint=.95); m.box(ST,a_-(0 if a_<w/2 else .05),y+.98,-.52,a_+kw+(.05 if a_<w/2 else 0),y+1.06,.06); k_=rng.random(); m.box('wood_dark',a_+.05,y+.97,.0,a_+kw-.05,y+1.03,.55) if k_<.6 else None; [m.tube('wood_dark',[(x_,y+.97,.5),(x_,y+.45,-.02)],.028,4) for x_ in(a_+.15,a_+kw-.15)] if k_<.6 else None
                        if rng.random()<.62:   # cloth awning on poles
                            c=[(1.3,1.2,.95),(1.3,.55,.35),(1.0,.9,.55),(.55,.65,.8)][rng.integers(4)]; u=np.linspace(0,1,7); v=np.linspace(0,1,4); G=np.array([[(w/2+(a-.5)*bw*1.05,y+3.15-1.0*b-.12*np.sin(pi*a)*np.sin(pi*b)*1.5,b*1.5) for a in u] for b in v[::-1]]); m.grid('cloth_awning',G,tint=c); [m.tube('wood_dark',[(w/2+q*bw*.5,y+3.1,0),(w/2+q*bw*.5,y+2.1,1.72)],.03,4) for q in(-1,1)]
                        m.tube('wood_dark',[(.55,y+2.75,.12),(w-.55,y+2.75,.12)],.03,5); k=rng.integers(3)
                        for q in range(rng.integers(3,7)):     # the butchers' and poulterers' goods
                            xx=.8+q*(w-1.6)/6; 
                            with m.push(T(xx,y+2.7,.16)): 
                                if k==0: m.lathe('wall_plaster_rose',[(.02,0),(.05,-.12),(.13,-.45),(.16,-.8),(.1,-1.1),(0,-1.15)][::-1],7,tint=(.9,.38,.3))
                                elif k==1: m.lathe('cloth_awning',[(0,-.55),(.09,-.4),(.1,-.25),(.03,-.1),(.02,0)],6,tint=(1.3,1.15,.95))
                                else: m.lathe('wall_plaster_rose',[(0,-.5),(.045,-.45),(.05,-.1),(.02,0)],6,tint=(.75,.3,.2))
            ht=top+(2.5 if up or i and UP[i-1] else 0); m.box(PF,xa-.12,y-.4,z0+.02,xa+.12,ht,z0+D-.02,skip='tb'); rz=ht+D*.30*.55      # party wall up to the higher of its two roofs, closed under the slope
            m.add(PF,[(xa+q_,ht-.10,z0+.02) for q_ in(-.12,.12)]+[(xa+q_,ht-.10,z0+D-.02) for q_ in(-.12,.12)]+[(xa+q_,rz-.16,z0+D*.45) for q_ in(-.12,.12)],[[0,2,4],[1,5,3],[0,4,5],[0,5,1],[2,3,5],[2,5,4]])
            if m.near and i in(0,n-1):        # the end walls of each block: rough stone, one barred window, a lantern bracket
                e0,e1=((xa-.13,z0),(xa-.13,z0+D)) if i==0 else ((xa+w+.13,z0+D),(xa+w+.13,z0)); ht=top+(2.5 if up else 0)
                with m.push(wallframe(e0,e1,0)):
                    o_=[dict(g=rect(D*.5,y+5.55,.55,.7),depth=.2,frame=(ST,.12,.05)),dict(g=round_arch(D*.47,y,1.35,3.4,12),depth=.3,back='wood_dark',leaves=True)]; wall(m,PF,sbox(0,y-.4,D,ht),o_,tint=.95); blocks(m,PF,sbox(0,y-.3,D,ht-.05),[q_['g'].buffer(.16) for q_ in o_],seed=seed+i,proud=(.01,.045),ch=(.28,.42),bl=(.4,1.0),fine=True)
            yh=y+5.12
            with m.push(T(xa,0,z0)):
                m.box(PF,wa,yh,-.09,wb,yh+.16,.02,skip='k'); slope(m,[(wb,yh-.55,-1.25),(wa,yh-.55,-1.25),(wa,yh+.02,-.02),(wb,yh+.02,-.02)])
                if m.near:
                    for x_ in(.12,w/2,w-.12): m.tube('wood_dark',[(x_,yh-.10,-.02),(x_,yh-.62,-1.15)],.045,4); m.tube('wood_dark',[(x_,yh-.95,-.02),(x_,yh-.48,-.85)],.04,4)
                    if i%4==(2 if zdir>0 else 1):
                        import fort
                        with m.push(T(w/2,yh+.82,0),RY(pi)): SC=lambda q:shapely.affinity.scale(q,.50,.50,origin=(0,0)); c_,Q_=fort.arms((1,5,0)[(i//4)%3]); m.extrude(ST,SC(fort.SH.buffer(.14,join_style=2).envelope),0,.05,smooth=False); m.extrude(ST,SC(fort.SH),.05,.10,smooth=False); [m.extrude(ST,SC(s_.intersection(fort.SH)),.10,.135,smooth=False,tint=1.06) for s_,_ in Q_]; m.lathe(ST,[(0,.0),(.10,.03),(.12,.12),(.08,.20),(0,.23)],8) if False else None
            # roofs: a low lean-to sheds to the river
            zt=top+(2.5 if up else 0); ov=.5; sl=.30
            with m.push(T(xa,0,z0)): 
                slope(m,[(0,zt-ov*sl,D+ov),(w,zt-ov*sl,D+ov),(w,zt+D*sl*.55,D*.45),(0,zt+D*sl*.55,D*.45)] if zdir>0 else [(0,zt-ov*sl,D+ov),(w,zt-ov*sl,D+ov),(w,zt+D*sl*.55,D*.45),(0,zt+D*sl*.55,D*.45)]); slope(m,[(w,zt-ov*sl,-ov),(0,zt-ov*sl,-ov),(0,zt+D*sl*.55,D*.45),(w,zt+D*sl*.55,D*.45)]); ridge_tiles(m,(0,zt+D*sl*.55,D*.45),(w,zt+D*sl*.55,D*.45))
                for xx,q in((0,1),(w,0)):
                    if up or i in(0,n-1): x_=xx+(-.13 if q and i==0 else .13 if not q and i==n-1 else 0); m.add(PF,[(x_,zt-.02,0),(x_,zt-.02,D),(x_,zt+D*sl*.55,D*.45)],[[0,1,2]] if q else [[2,1,0]])
def pier_room(m,c,w,y0,y1,d,hw,s,seed):
    """back room of two shops that stands on the flat head of a pier [P; its height E]"""
    rng=np.random.default_rng(seed); mt=PF if seed%3 else PLA[seed%6]; t=rng.uniform(.9,1.05)
    with m.push(S(1,1,s),T(c-w/2,0,hw)):
        for p,q,f in(((0,d),(w,d),1),((w,d),(w,0),0),((0,0),(0,d),0)):
            l=float(np.hypot(q[0]-p[0],q[1]-p[1]))
            with m.push(wallframe(p,q,0)):
                o=[dict(g=rect(l*x,y0+1.5,.65,.9),depth=.35) for x in(.27,.73)] if f else []; wall(m,mt,sbox(0,y0-.1,l,y1),o,tint=t)
                if mt==PF: blocks(m,PF,sbox(0,y0,l,y1),[a['g'].buffer(.03) for a in o],seed=seed+f,proud=(.008,.04),ch=(.26,.40),bl=(.35,.95))
                if m.near: [shutters(m,a['g'].centroid.x,y0+1.5,.65,.9,.04,rng.uniform(1.2,2.9)) for a in o[:1]]
        slope(m,[(-.3,y1-.08,d+.4),(w+.3,y1-.08,d+.4),(w+.3,y1+.55,-.02),(-.3,y1+.55,-.02)]); [m.add(mt,[(x,y1-.02,0),(x,y1-.02,d),(x,y1+.52,0)],[[0,1,2]] if x<w/2 else [[2,1,0]],tint=t) for x in(.01,w-.01)]
def flat_wedges(m,x,ys,w,r,n,d,pr,seed):
    """wedge stones round a flat arch: springing height ys, rise r"""
    if not m.near: return
    R_=(w*w/4+r*r)/(2*r); cy=ys+r-R_; th=np.arcsin(w/2/R_); rng=np.random.default_rng(seed)
    for k in range(n):
        t0,t1=-th+2*th*k/n+.004,-th+2*th*(k+1)/n-.004; o=R_+d*rng.uniform(.9,1.1); q=[(x+a*np.sin(t),cy+a*np.cos(t)) for a,t in((R_,t1),(o,t1),(o,t0),(R_,t0))]
        if m.cine: rec(m,'stone_pietraforte',q,0,rng.uniform(pr*.6,pr*1.2),'ashlar',np.ones(3)*rng.uniform(.85,1.12),int(rng.integers(1<<30)))
        else: m.extrude(PF,Polygon(q),0,pr*rng.uniform(.7,1.2),tint=rng.uniform(.88,1.1),smooth=False)
def sundial(m,x,y,z):
    """the sundial of the bridge: a slim many-sided shaft on the corner of the shop roofs, on it a half bowl with the pointer [R de Fleury, plate]"""
    with m.push(T(x,y,z)): m.box(WM_,-.22,-.6,-.22,.22,.12,.22); m.lathe(WM_,[(.17,.12),(.12,.2),(.105,1.35),(.16,1.42),(.20,1.6),(.15,1.66)],8,smooth=False); m.box(WM_,-.16,1.66,-.16,.16,1.95,.16); m.lathe(WM_,[(.04,1.95),(.20,2.02),(.30,2.2),(.33,2.36),(.29,2.36),(.22,2.16),(0,2.08)],14); m.tube('iron',[(0,2.1,0),(-.28,2.66,.28)],.012,4)
def ponte_vecchio(m):
    """1345. After Rohault de Fleury's measured plates and two photographs [P]. Heights above the water: arches spring at 3.9 m, crowns 7.0, 8.0, 7.0, road 9.4 at the crown; widths from the north 25.4, 27.6, 25.1; piers 7.2 m broad, pointed, upright to the foot of the shops; rows 41 m, open square 18.8 m, 41.7 m"""
    F,L=frame(m,(-210,-519.5),(-250.5,-613),AT_PV)
    with m.push(F):
        W=19.1; deck=lambda x: 8.35+.60*np.sin(pi*np.clip(x/L,0,1))+.9*x/L; c=50.4
        sp=[(3.5,28.9,3.1),(36.2,63.8,4.1),(71.0,96.1,3.1)]
        body(m,L,sp,W,deck,ysp=3.9,parapet=.95,cut=5.7,open_=[(.5,41.0),(59.8,100.5)],seed=7,ring=.72,flat=8.45)
        for a,b,s,n,j in((.35,41.0,1,12,(6,)),(.35,41.0,-1,12,()),(59.8,101.4,1,13,(6,)),(59.8,96.2,-1,11,(7,))): shop_row(m,a,b,4.88,s,deck,int(a)+(3 if s>0 else 9),jut=j,n=n)
        for x in(32.55,67.4):
            for s in(1,-1): pier_room(m,x,4.2,8.45,8.45+(3.5 if (x>c)==(s>0) else 4.1),1.55,W/2,s,int(x)+s+40)
        sundial(m,40.7,deck(20)+7.1,9.2)
        for x,a in((0,-1),(L,1)):      # the ends run back into the bank: no slit under the road
            y=deck(x); m.box(PF,min(x,x+a*2.2),-3,-W/2+.02,max(x,x+a*2.2),y-.03,W/2-.02,skip='b')
        # corbel course carrying the shops, and the slim arches between piers
        if m.near:
            for s in(1,-1):
                with m.push(T(0,0,s*W/2),S(1,1,s)):
                    for x in np.arange(.9,L-.9,.95): 
                        if abs(x-c)>9.5 and min(abs(x-32.55),abs(x-67.4))>3.7 and not(s<0 and x>96): y=deck(x)-.62; m.box(PF,x-.16,y,0,x+.16,y+.4,.30,skip='k',tint=.95)
        # sundial/column in the little square, benches
        y=deck(c); m.box(ST,c-6.5,y,8.2,c+6.5,y+.45,9.05); m.box(ST,c-6.5,y,-9.05,c+6.5,y+.45,-8.2)
        for x in(4.3,L-4.3): pass
        if m.near:   # the gutters under the street and iron rings
            for x in np.arange(8,L-8,5.1): m.box('stone_serena',x-.25,deck(x)-.02,-.2,x+.25,deck(x)+.012,.2)
def towers_pv(m):
    """tower of the Mannelli at the south-east head of the bridge and that of the Rossi-Cerchi at the south-west; both cut down after 1250, still standing"""
    k=getattr(m,'bk',1.6); m.bk=1.0
    for (e,n,w,d,h,a,s) in((-248.8,-621,9.6,9.1,23,30.1,3),(-272,-627,6.0,5.4,18,23.4,4)):
        with m.push(T(e-AT_PV[0],9.6,-(n-AT_PV[1])),RY(np.radians(-a))): tower_house(m,w,d,h,s,top='roof',crown=False,base=6.0 if s==3 else 0)
    m.bk=k
AT_TR=(-457,-451.7); AT_CA=(-699.5,-317); AT_GR=(220.5,-768)
def equal(L,n,pier,e=3.0,rise=.21,peak=None):
    w=(L-2*e-(n-1)*pier)/n; return [(e+i*(w+pier),e+i*(w+pier)+w,w*rise) for i in range(n)]
def trinita(m):
    F,L=frame(m,(-435,-407),(-479,-496.5),AT_TR)
    with m.push(F): body(m,L,equal(L,5,4.0,rise=.27),7.6,lambda x:7.8+2.1*np.sin(pi*np.clip(x/L,0,1)),ysp=1.4,cut=3.2,seed=21)
def carraia(m):
    F,L=frame(m,(-668,-259),(-731,-375.5),AT_CA)
    with m.push(F): body(m,L,equal(L,5,4.6,rise=.24),7.4,lambda x:7.4+2.7*np.sin(pi*np.clip(x/L,0,1))-1.0*x/L,ysp=1.2,cut=3.4,seed=31)
    with m.push(F,T(L+1.6,6.4,7.4),RY(pi/2)): chiesino(m)
def chiesino(m):
    """little oratory of the 15th century at the Oltrarno head of the Ponte alla Carraia: whitewashed box, tiled hood over the door, eight-sided drum with round windows, bell lantern (plate XLIX; pulled down 1867)"""
    W='wall_plaster_white'; w=5.0; t=(.96,.93,.87)
    for i in range(4):
        with m.push(RY(i*pi/2),T(-w/2,0,w/2)):
            o=[dict(g=rect(w/2,.55,1.2,2.6),depth=.35,back='wood_dark',leaves=True,frame=(ST,.2,.08))] if i==0 else [dict(g=round_arch(w/2,2.6,1.5,2.3,10),depth=.12,back=W)]; wall(m,W,sbox(0,-3,w,5.4),o,tint=t); m.box(ST,-.08,5.2,0,w+.08,5.45,.18,skip='k'); m.box(PF,0,-3,0,w,.4,.08,skip='kb')
            if i==1: m.box('wood_dark',w/2-.05,2.8,-.02,w/2+.05,4.6,.06); m.box('wood_dark',w/2-.45,4.0,-.02,w/2+.45,4.1,.06)
    slope(m,[(-1.5,3.5,w/2+1.5),(1.5,3.5,w/2+1.5),(1.5,4.4,w/2),(-1.5,4.4,w/2)]); [m.tube('wood_dark',[(x,2.6,w/2),(x,3.45,w/2+1.2)],.06,4) for x in(-1.2,1.2)] if m.near else None
    for k in range(2): m.box(ST,-1.5-.4*(1-k),-1,w/2,1.5+.4*(1-k),.18+.18*k,w/2+1.1-.4*k,skip='kb')
    hiprect(m,-w/2,w/2,-w/2,w/2,5.4,.9,.45); R=2.0
    m.lathe(W,[(R,5.6),(R,7.6)],8,pi/8,2*pi+pi/8,smooth=False,tint=t); m.lathe('roof_coppo',[(R+.45,7.5),(.5,8.7)],8,pi/8,2*pi+pi/8,smooth=False)
    for k in range(8):
        with m.push(RY(k*pi/4),T(0,0,R*np.cos(pi/8)+.015)): pane(m,circle(0,6.75,.3,12),0); m.extrude(ST,circle(0,6.75,.4,12).difference(circle(0,6.75,.3,12)),0,.05)
    m.box(W,-.35,8.4,-.35,.35,9.6,.35,skip='b',tint=t); hiprect(m,-.35,.35,-.35,.35,9.6,.4,.15); m.tube('iron',[(0,9.9,0),(0,10.9,0)],.025,4); m.tube('iron',[(-.22,10.6,0),(.22,10.6,0)],.022,4)
def grazie(m):
    F,L=frame(m,(243,-702),(198,-834),AT_GR)
    with m.push(F):
        deck=lambda x:7.6+1.5*np.sin(pi*np.clip(x/L,0,1))+.8*x/L; sp=equal(L,7,4.4,rise=.30); W=7.2; prof,pz=body(m,L,sp,W,deck,ysp=1.6,cut=4.8,seed=41)
        rng=np.random.default_rng(1424)
        for i,(a,b) in enumerate(pz):       # on every pier a small house, chapel or hermitage (the first nuns of the Murate lived here from 1390/1400 to 1424)
            for s in(1,-1):
                if (i,s) in((2,1),(4,-1)): continue
                c=(a+b)/2; y=deck(c); w,d=(b-a)+1.2,4.7; chap=(i,s) in((0,-1),(3,1),(5,1)); H=rng.uniform(5.0,8.0) if not chap else 5.4
                with m.push(T(c,0,s*(W/2-.0)),RY(0 if s>0 else pi)):      # +z towards the river
                    ops=[dict(g=rect(0,y+1.3,.6,.8),depth=.25)]+([dict(g=rect(0,y+4.3,.7,.95),depth=.25)] if H>6 else []); t=rng.uniform(.85,1.1); mt=PF if chap or rng.random()<.4 else PLA[int(rng.integers(6))]
                    with m.push(T(-w/2,0,d)): wall(m,mt,sbox(0,y-.6,w,y+H),[dict(o,g=shapely.affinity.translate(o['g'],w/2,0)) for o in ops],tint=t)
                    for sx in(-1,1):
                        with m.push(T(sx*w/2,0,d if sx>0 else 0),RY(sx*pi/2)): wall(m,mt,sbox(0,y-.6,d,y+H),[dict(g=rect(d*.55,y+1.6,.5,.7),depth=.25)] if rng.random()<.7 else [],tint=t)
                    with m.push(RY(pi),T(-w/2,0,0)): g=round_arch(w/2,y,1.1,2.5,8); wall(m,mt,sbox(0,y-.6,w,y+H),[dict(g=g,depth=.3,back='wood_dark',leaves=True,frame=(ST,.16,.06))]+([dict(g=circle(w/2,y+3.7,.42,16),depth=.3,frame=(ST,.1,.05),open_bottom=False)] if chap else []),tint=t)
                    m.box(PF,-w/2,y-1.0,0,w/2,y-.55,d); [m.box('wood_dark',x-.09,y-1.3,0,x+.09,y-1.0,d+.1) for x in np.linspace(-w/2+.2,w/2-.2,4)] if m.near else None
                    if m.near: [m.tube('wood_dark',[(x,y-1.1,d-.1),(x,y-3.2,2.2)],.09,5) for x in(-w/2+.25,w/2-.25)]
                    if chap:
                        with m.push(RY(pi/2)): gable(m,-d,0,-w/2,w/2,y+H,1.4,.4,ends=mt)
                        with m.push(T(0,y+H+1.0,.35)): m.box(PF,-.55,0,-.2,-.35,1.3,.2); m.box(PF,.35,0,-.2,.55,1.3,.2); m.extrude(PF,Polygon([(-.65,1.3),(.65,1.3),(0,1.9)]),-.24,.24,back=True,smooth=False); m.lathe('bronze_verdigris',[(.24,.45),(.2,.55),(.14,.9),(0,1.0)],8)
                    else: hiprect(m,-w/2,w/2,0,d,y+H,1.0,.45); chimney(m,w*.2,y+H+.6,d*.35,rng) if m.near else None
        # ladders of timber from the last piers down to the river bed: east and west side of the first pier towards Piazza de' Mozzi (plates XXXV, XXXVI), one more at the north end
        for i,s,sx in((len(pz)-1,1,-1),(len(pz)-1,-1,-1),(0,-1,1)):
            (a,b)=pz[i]; c=(a+b)/2; y=deck(c); 
            with m.push(T(c,0,s*(W/2)),S(1,1,s)):
                x0=sx*((b-a)/2+.9); yb=-1.2; ytop=y-1.0; n=17; dx=sx*7.2
                for zz in(1.2,2.3): m.tube('wood_dark',[(x0,ytop,zz),(x0+dx,yb,zz)],.09,5)
                for k in range(n+1): t=(k+.5)/(n+1); m.box('wood_dark',x0+dx*t-.16,ytop+(yb-ytop)*t-.03,1.2,x0+dx*t+.16,ytop+(yb-ytop)*t+.03,2.3) if m.near or k%3==0 else None
                m.box('wood_dark',min(x0-sx*1.6,x0),ytop-.08,.0,max(x0-sx*1.6,x0),ytop,2.5); [m.tube('wood_dark',[(x0,ytop+h_,zz),(x0+dx,yb+h_,zz)],.04,4) for h_,zz in((.95,2.3),)] if m.near else None
        # the oratory of Santa Maria alle Grazie at the north head (1371), which gave the bridge its later name
        with m.push(T(-1.0,0,W/2+4.6)): 
            w,d,h,y=7.5,9.0,8.0,7.4; m.box(PF,-w/2,y-4,-d/2,w/2,y+h,d/2,skip='bt'); 
            for ry in(0,pi/2,pi,-pi/2):
                with m.push(RY(ry)): ww=w if ry in(0,pi) else d; dd=d if ry in(0,pi) else w; g=round_arch(0,y,2.6,4.6,12); m.extrude(ST,g.buffer(.3).difference(g).intersection(sbox(-9,y,9,99)),dd/2,dd/2+.12); m.poly(GD if ry!=pi else 'wood_dark',g,dd/2+.02)
            hiprect(m,-w/2,w/2,-d/2,d/2,y+h,2.0,.7); 
def weir(m,pts,at,yu,yl,seed=0):
    """pescaia: oblique dam of stone in timber cribs, apron on the downstream side. pts in contract x,z; downstream is to -x"""
    P=[np.array([x-at[0],z+at[1]]) for x,z in pts]; rng=np.random.default_rng(seed); sg=1
    for a,b in zip(P[:-1],P[1:]):
        L=np.hypot(*(b-a)); d=(b-a)/L; n=np.array([-d[1],d[0]]); n=n if n[0]<0 else -n     # downstream normal
        k=max(1,int(L/2.2)) if m.near else max(1,int(L/12)); w=13.0; js=np.linspace(0,1,8) if m.near else np.linspace(0,1,3)
        G=np.zeros((len(js),k+1,3)); 
        for i,t in enumerate(js):
            for j in range(k+1):
                p=a+d*L*j/k+n*(-1.2+w*t); y=(yu+.12)+(yl-.35-yu-.12)*max(0,(t-.1)/.9)**.8+rng.normal(0,.07 if m.near else 0); G[i,j]=(p[0],y,p[1])
        up=np.cross(G[0,-1]-G[0,0],G[-1,0]-G[0,0])[1]; m.grid('stone_pietraforte',G,tint=(.62,.6,.55),flip=up<0)
        if m.near:
            for t in(.08,.42,.76):
                q0,q1=a+n*(-1.2+w*t),b+n*(-1.2+w*t); y=(yu+.12)+(yl-.35-yu-.12)*max(0,(t-.1)/.9)**.8+.1; m.tube('wood_dark',[(q0[0],y,q0[1]),(q1[0],y,q1[1])],.16,6)
            for j in range(int(L/2.6)):
                q=a+d*(j+.5)*2.6; s0,s1=q+n*(-.6),q+n*(w*.92-1.2); f=lambda t:(yu+.12)+(yl-.35-yu-.12)*max(0,(t-.1)/.9)**.8+.06; m.tube('wood_dark',[(q[0]+n[0]*(-1.2+w*t),f(t),q[1]+n[1]*(-1.2+w*t)) for t in(.05,.3,.6,.92)],.1,5)
def mill(m,x,z,rot,yw,yg,seed,wheels=2,house=True):
    """river mill on piles: stone base with sluices, timber wheel house, tiled roof; wheels stand on the downstream side"""
    with m.push(T(x,0,z),RY(rot)):
        W,D=6.5*wheels,8.5; H=yg+6.5 if house else yg; ops=[dict(g=round_arch(6.5*(i+.5),yw-1.5,3.4,yg-yw+.6,10),depth=2.5) for i in range(wheels)]+[dict(g=rect(6.5*(i+.5)+q,yg+2.2,.9,1.2),depth=.35) for i in range(wheels) for q in(-1.6,1.6) if house]
        m.push(T(-W/2,0,D/2)); wall(m,'stone_rubble',sbox(0,yw-3,W,H),ops); m.pop(); m.box('stone_rubble',-W/2,yw-3,-D/2,W/2,H,D/2-.02,skip='ftb'); gable(m,-W/2,W/2,-D/2,D/2,H,1.6,.7,ends='stone_rubble') if house else m.quad('paving_flag',(-W/2,H,D/2),(W/2,H,D/2),(W/2,H,-D/2),(-W/2,H,-D/2))
        for q in range(wheels+1):      # the races: low walls that lead the water from the arches under the wheels
            x=-W/2+6.5*q; m.box('stone_rubble',x-.45,yw-3,D/2,x+.45,yw+1.5,D/2+7.5,skip='kb'); m.box('wood_dark',x-.5,yw+1.5,D/2+.2,x+.5,yw+1.62,D/2+7.6) if m.near else None
        for i in range(wheels):      # sluice boards that shut the race
            x=-W/2+6.5*(i+.5)-2.1; [m.box('wood_dark',x+k_,yw-1.0,D/2+.25,x+k_+.14,yw+3.0,D/2+.4) for k_ in(-.75,.62)] if m.near else None; m.box('wood_dark',x-.62,yw+.6,D/2+.27,x+.62,yw+2.1,D/2+.36)
        for i in range(wheels):
            with m.push(T(-W/2+6.5*(i+.5),yw+1.35,D/2+1.1)):
                R=2.3; 
                for zz in(-.6,.6): m.extrude('wood_dark',circle(0,0,R,20).difference(circle(0,0,R-.22,20)),zz-.05,zz+.05,back=True); [m.extrude('wood_dark',shapely.affinity.rotate(sbox(-.06,-R+.1,.06,R-.1),a_,origin=(0,0)),zz-.04,zz+.04,back=True,smooth=False) for a_ in(0,45,90,135)]
                for k in range(16 if m.near else 8): 
                    with m.push(RZ(k*2*pi/(16 if m.near else 8))): m.box('wood_dark',R-.5,-.03,-.62,R+.18,.03,.62)
                m.tube('wood_dark',[(0,0,-1.2),(0,0,.9)],.16,8)
AT_SN=(900,-842); AT_SR=(-915,-215)
def weir_sn(m): weir(m,[(985,790),(972,808),(828,879),(805,905)],AT_SN,45.0,41.8,1); mill(m,962-900,791-842,-.45+pi,42.0,49.0,1,3,house=False); mill(m,836-900,893-842,-.45,42.0,49.0,2,2,house=False)
def weir_sr(m): weir(m,[(-958,92),(-912,229),(-880,300),(-874,318)],AT_SR,41.8,38.0,2); mill(m,-972+915,99-215,-pi/2+.35,38.2,45.0,3,3,house=False); mill(m,-884+915,322-215,-pi/2+.35,38.2,45.0,4,3)
def pv(m): ponte_vecchio(m); towers_pv(m)
if __name__=='__main__':
    for f in(pv,trinita,carraia,grazie,weir_sn,weir_sr): m=Mesh(0); f(m); D=merged(m); print(f.__name__,sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
