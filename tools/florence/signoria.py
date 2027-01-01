"""Piazza della Signoria in April 1505. Local frame = city axes (x east, z south), origin at the middle of the palace front."""
from lib import *
from arch import *
from duomo import WM,GM,PM,statue,panels
OX,ON=-3.0,-417.0
def P(e,n): return np.array([e-OX,-(n-ON)])
NW,SW,SE,NE=P(1.0,-395),P(-7.5,-439),P(20,-451),P(29.5,-401)
def trif_bifora(m,x,y,w=2.6,h=3.9):
    """the palace window: two lights with pointed trefoil heads on a slim marble column under a round arch, a small shield in the field between"""
    g=round_arch(x,y,w,h,16); o=dict(g=g,depth=.75); lw=w/2-.14; hol=[]; ys=y+h-w/2; r=lw/2
    for s in(-1,1):
        c=x+s*(w/4-.01); k=ys-.16; hol.append(unary_union([rect(c,y,lw*.96,k-y),circle(c-r*.50,k+.02,r*.48,10),circle(c+r*.50,k+.02,r*.48,10),pointed(c,k-.05,lw*.56,lw*.95,1.0,6)]))
    pl=g.difference(unary_union(hol))
    if m.near:
        top=pl.intersection(sbox(x-9,ys-.42,x+9,y+99)); m.extrude(WM,top,-.52,-.26); m.extrude(WM,g.buffer(.02).difference(g.buffer(-.13)).intersection(sbox(x-9,ys-.42,x+9,y+99)),-.28,-.10)
        for xx,ww in((x,.085),(x-w/2+.07,.06),(x+w/2-.07,.06)): column(m,WM,xx,-.39,y,ys-.40,ww,seg=8,cap='corinthian' if m.cine else 'cushion')
        m.extrude(WM,Polygon([(x-.16,ys+.50*w/2+.16),(x+.16,ys+.50*w/2+.16),(x+.15,ys+.50*w/2-.06),(x,ys+.50*w/2-.2),(x-.15,ys+.50*w/2-.06)]),-.26,-.20)
    else: m.poly(WM,pl,-.4)
    return o
F1,F2,CF=12.4,23.9,30.4      # string courses and the foot of the gallery brackets [P]
def palace_side(m,L,seed,big=(),narrow=(),walled=(),mids=(),low=(),door=None,H=CF,slots=()):
    """one side of Arnolfo's block in rough courses; window places are metres from the left end"""
    ops=[]; rng=np.random.default_rng(seed); keep=[]
    for f in(F1,F2):
        for x,w,h in [(x,2.6,3.9) for x in big]+[(x,1.8,3.4) for x in narrow]+[(x,1.8,3.4) for x in walled]:
            if x in walled: o=dict(g=round_arch(x,f+.25,w,h,16),depth=.14,back=PF,wall=True)
            else: o=trif_bifora(m,x,f+.25,w,h)
            ops.append(o); voussoirs(m,PF,o['g'],17,1.02 if w>2 else .84,.13,seed=int(x*7+f)); keep.append(arched(o['g'],1.04 if w>2 else .86))
    for x,y in mids: ops.append(dict(g=rect(x,y,1.0,1.1),depth=.6)); m.box(PF,x-.8,y+1.1,0,x+.8,y+1.48,.09,skip='k') if m.near else None; keep+=[rect(x,y,1.0,1.1).buffer(.03),sbox(x-.8,y+1.1,x+.8,y+1.48)]
    for x,y in slots: o=dict(g=round_arch(x,y,1.9,2.5,12),depth=.6); ops.append(o); voussoirs(m,PF,o['g'],11,.6,.11,seed=int(x)); keep.append(arched(o['g'],.62))
    for x in low:      # tall narrow lights under a flat stone and a pointed hood of wedges
        g=rect(x,5.6,1.2,3.3); ops.append(dict(g=g,depth=.8)); keep.append(unary_union([g.buffer(.03),sbox(x-1.0,8.9,x+1.0,10.35)])); m.box(PF,x-.95,8.9,0,x+.95,9.25,.10,skip='k') if m.near else None
        if m.near: q=pointed(x,9.25,1.5,1.05,.72,5); m.poly(PF,q,.03); R=pointed(x,9.25,2.0,1.40,.72,5).difference(q); [m.extrude(PF,z_.buffer(-.01),0,.10,smooth=False,tint=rng.uniform(.88,1.08)) for z_ in cut_fan(R,x,9.0,9)]; keep.append(pointed(x,9.2,2.0,1.45,.72,5).buffer(.02))
    if door: g=round_arch(door[0],0,door[1],door[2],18); ops.append(dict(g=g,depth=1.0,back='wood_dark',leaves=True)); voussoirs(m,PF,g,19,1.3,.16,seed=5); keep.append(arched(g,1.32))
    wall(m,PF,sbox(0,-1.5,L,H),ops)
    for o in ops:
        if o.get('wall'): blocks(m,PF,o['g'].buffer(-.03),[],ch=(.2,.32),bl=(.25,.6),proud=(.01,.05),bevel=.015,z=-.14,seed=int(o['g'].centroid.x*9))
    rb=dict(ch=(.27,.47),bl=(.36,.98)); fb=lambda p:dict(proud=p,film=((.24,.45),(.30,.92)),style='rustic')
    blocks(m,PF,sbox(0,0,L,F1-.12),keep,bevel=.055,seed=seed,**rb,**fb((.05,.17))); blocks(m,PF,sbox(0,F1+.2,L,F2-.12),keep,bevel=.045,seed=seed+1,**rb,**fb((.035,.13))); blocks(m,PF,sbox(0,F2+.2,L,H),keep,bevel=.04,seed=seed+2,**rb,**fb((.025,.10)))
    for y in(F1,F2): m.sweep(PF,[(0,-.14),(.14,-.08),(.22,.04),(.22,.14),(0,.20)],[(0,y,0),(L,y,0)])
    if m.near: putlogs(rng,L,2.2,H-.8,keep and [dict(g=k) for k in keep],pitch=3.6,row=2.6,keep=.45) if False else None
def cut_fan(R,x,y,n):
    """a ring cut by rays from (x,y) into n wedge stones"""
    out=[]
    for i in range(n): a,b=pi*i/n,pi*(i+1)/n; q=R.intersection(Polygon([(x,y),(x+9*np.cos(a),y+9*np.sin(a)),(x+9*np.cos(b),y+9*np.sin(b))])); out+=[g for g in(q.geoms if hasattr(q,'geoms') else [q]) if g.geom_type=='Polygon' and g.area>.01]
    return out
def storey(m,a,b,y0,y1,n,w,h,sill,seed,skip=(),thick=.7,walled=()):
    """upper wall of a gallery with round-headed windows, n of them, string course below and above"""
    a,b=np.asarray(a),np.asarray(b); L=np.hypot(*(b-a)); ops=[]
    with m.push(wallframe(a,b,0)):
        for k in range(n):
            x=(k+.5)*L/n; g=round_arch(x,sill,w,h,12); ops.append(dict(g=g,depth=thick))
        wall(m,PF,sbox(0,y0,L,y1),ops); blocks(m,PF,sbox(0,y0+.15,L,y1-.1),[o['g'].buffer(.03) for o in ops],seed=seed,proud=(.012,.05),ch=(.22,.38),bl=(.30,.8),bevel=.02,film=((.19,.36),(.24,.75))); m.sweep(PF,[(0,-.08),(.13,-.02),(.15,.12),(0,.20)],[(0,y0,0),(L,y0,0)]); m.sweep(PF,[(0,-.18),(.10,-.12),(.14,.0),(.14,.08),(0,.12)],[(0,y1,0),(L,y1,0)])
def battlement(m,a,b,y,base,top,xs,w,t,style,seed=0):
    """plain wall of height base with merlons at xs (left ends), w wide"""
    a,b=np.asarray(a),np.asarray(b); L=np.hypot(*(b-a)); rng=np.random.default_rng(seed)
    with m.push(wallframe(a,b,y)):
        m.poly(PF,sbox(0,0,L,base),0); m.poly(PF,sbox(0,0,L,base),-t,flip=True); m.quad(PF,(0,base,0),(L,base,0),(L,base,-t),(0,base,-t)); blocks(m,PF,sbox(0,.1,L,base),[],seed=seed,proud=(.01,.045),ch=(.22,.34),bl=(.3,.8),bevel=.02)
        for x in xs:
            h=top-base; k=rng.normal(0,.03)
            if style=='guelph':
                m.box(PF,x,base,-t,x+w,top+k,0,skip='b'); blocks(m,PF,sbox(x+.02,base,x+w-.02,top+k-.05),[],seed=seed+int(x*7),proud=(.008,.035),ch=(.22,.34),bl=(.3,.8),bevel=.02); m.box(PF,x-.06,top+k,-t-.06,x+w+.06,top+k+.13,.06) if m.near else None
            else: g=Polygon([(x,base),(x+w,base),(x+w,top),(x+w*.80,top+.02),(x+w*.60,base+h*.66),(x+w*.5,base+h*.60),(x+w*.40,base+h*.66),(x+w*.20,top+.02),(x,top)]); m.extrude(PF,g,-t,0,back=True,smooth=False); blocks(m,PF,sbox(x+.02,base,x+w-.02,base+h*.55),[],seed=seed+int(x*7),proud=(.008,.03),ch=(.2,.3),bl=(.26,.6),bevel=.016)
def palazzo(m):
    m.pane='rondel'; palazzo_(m); m.pane=None
def front(): return wallframe(NW,SW,0)
def palazzo_(m):
    import fort; pts=[NW,SW,SE,NE]      # walked with the outside on the right hand of wallframe: west front from its left (north) end
    L=[np.hypot(*(pts[(i+1)%4]-pts[i])) for i in range(4)]
    with m.push(front()): palace_side(m,L[0],10,big=(3.7,9.1,14.7,35.5,40.4),narrow=(19.8,),walled=(26.7,),mids=((3.7,19.25),(9.1,19.25),(14.7,19.25),(19.8,16.7),(19.8,19.4)),slots=((35.5,17.8),(40.4,17.8)),low=(4.0,12.7,19.0,40.8),door=(36.2,3.0,5.8)); door_panel(m,36.2)
    with m.push(wallframe(SW,SE,0)): palace_side(m,L[1],20,big=(3.9,9.6,15.2,20.9,26.2),mids=((6.8,19.3),(18.1,19.3)),slots=((9.6,17.8),(20.9,17.8)),low=(5.1,14.4,24.0))
    with m.push(wallframe(SE,NE,0)): palace_side(m,L[2],30,big=(5.0,11.2,25.0,37.6,44.6),narrow=(18.4,31.5),mids=((8.1,19.3),(21.7,19.3),(34.5,19.3),(41.0,16.8)),low=(8,21,34))
    with m.push(wallframe(NE,NW,0)): palace_side(m,L[3],40,big=(3.3,8.6,14.1,19.9,25.6),mids=((6.0,19.3),(17.0,19.3),(22.7,16.9)),low=(6.0,22.8),door=(14.6,2.2,4.4))
    rng=np.random.default_rng(77); ns=[20,13,20,13]; yt=36.3
    fort.machicoulis(m,PF,pts,CF,34.2,yt,1.75,ns,bw=.45,seed=700,fill=lambda m,i,k,x,c: fort.panel_arms(m,x,CF+.12,CF+2.25,c,k,rng))
    Q=fort.offs(pts,1.75); yw=42.0; n_=[13,9,13,9]; tx=(26.9-3.85+1.75,26.9+3.85+1.75)
    for i in range(4):
        a,b=Q[i],Q[(i+1)%4]; l=np.hypot(*(b-a)); storey(m,a,b,yt,yw,n_[i],1.5,2.1,37.5,720+i)
        if i==0:
            p=np.linspace(0,tx[0]-1.7-.25,8); q=np.linspace(tx[1]+1.75,l-1.75,4); xs=[x for x in np.linspace(0,tx[0]-3.6,7)]+list(q); battlement(m,a,a+(b-a)*(tx[0]/l),yw,1.2,2.9,xs[:7],1.72,.7,'guelph',740); battlement(m,a+(b-a)*(tx[1]/l),b,yw,1.2,2.9,[x-tx[1] for x in xs[7:]],1.72,.7,'guelph',741)
        else: k=int(round((l+1.7)/3.45)); battlement(m,a,b,yw,1.2,2.9,np.linspace(0,l-1.72,k),1.72,.7,'guelph',740+i*3)
    # walk behind the battlements, then the roof: one pitch outwards and one to the first court [M, P]
    I=fort.offs(pts,1.05); J=fort.offs(pts,-.35); 
    for i in range(4): a,b,c,d=I[i],I[(i+1)%4],J[(i+1)%4],J[i]; m.quad('paving_brick',(a[0],yw+.1,a[1]),(b[0],yw+.1,b[1]),(c[0],yw+.1,c[1]),(d[0],yw+.1,d[1])); m.quad('wall_plaster_cream',(d[0],yw,d[1]),(c[0],yw,c[1]),(c[0],yw+1.1,c[1]),(d[0],yw+1.1,d[1]))
    C=[P(5,-423),P(5,-435),P(17,-435),P(17,-423)]; cc=sum(C)/4; E=[c+(c-cc)*(-.10) for c in C]
    fort.skel_roof(m,fort.offs(pts,.1),E[::-1] if False else E,yw+.85,.30)
    first_court(m,C,yw+.9); tower(m)
    for i,(a,b,c) in enumerate(((pts[3],pts[0],pts[1]),(pts[0],pts[1],pts[2]),(pts[1],pts[2],pts[3]),(pts[2],pts[3],pts[0]))):      # small seated lions at the corners of the gallery [R, plate III]
        o=fort.offs(pts,1.75+.34)[i]; u=(o-np.asarray(b)); u/=np.hypot(*u); 
        with m.push(T(o[0],yt+.20,o[1]),RY(np.arctan2(u[0],u[1]))): m.box(PF,-.30,-.42,-.62,.30,0,.26); lion(m,0,0,0,s=.50) if m.near else None
def door_panel(m,x):
    """painted and carved panel over the door: gabled top, two lions that look to the middle, the arms between them [R, plate LIX; form E]. The marble of 1528 is not there yet"""
    y=7.5; w=3.4; g=Polygon([(x-w,y),(x+w,y),(x+w,y+2.5),(x+1.5,y+2.9),(x,y+4.3),(x-1.5,y+2.9),(x-w,y+2.5)]); m.extrude(ST,g.difference(g.buffer(-.30,join_style=2)),0,.26,smooth=False); m.extrude(WM,g.buffer(-.30,join_style=2),0,.05,tint=(.16,.22,.42))
    if not m.near: return
    import fort; A=shapely.affinity; mt='wall_plaster_white'; m.sweep(ST,[(0,0),(.34,.05),(.38,.22),(.0,.26)],[(x-w-.1,y-.26,0),(x+w+.1,y-.26,0)])
    for dx,k in((-.62,0),(.62,1)): c,L=fort.arms(k); pl=lambda q:A.translate(A.scale(q,1.05,1.05,origin=(0,0)),x+dx,y+1.35); m.extrude(mt,pl(fort.SH),.05,.16,tint=c,smooth=False); [m.poly(mt,pl(s.intersection(fort.SH)),.165+.003*i,t) for i,(s,t) in enumerate(L)]
    for s in(-1,1):
        with m.push(T(x+s*2.25,y+.38,.18),RY(-s*pi/2),S(.50,.50,1.0)): lion(m,0,0,0,mt='gold',flat=.35)
def first_court(m,C,ytop):
    """Michelozzo's court of 1453 as it stood before 1565: bare columns and pale plaster, no stucco, no frescoes, no fountain [S]; walls rise to the roof round an open square of 12 m [M]. Window places above the vaults [E]"""
    import convent; q=C; convent.court(m,q,walk=3.5,h1=8.3,bay=4.0,upper=None,pier=.44,base=.14,stone=PF,garden='paving_brick',roof=False,well=False,eave=0,seed=44)
    for i in range(4):
        q_=convent.side_frames(q); a,b=q_[i],q_[(i+1)%4]; L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            ops=[dict(g=circle((k+.5)*L/3,9.9,1.1,20),depth=.4,frame=(PF,.2,.06),open_bottom=False) for k in range(3)]
            for k in range(3):
                x=(k+.5)*L/3; 
                for y in(F1+1.0,F2+.6): ops.append(trif_bifora(m,x,y,1.9,3.5))
                ops+=[dict(g=rect(x,20.0,.9,1.2),depth=.3,frame=(PF,.14,.05)),dict(g=rect(x,31.4,1.0,1.5),depth=.3,frame=(PF,.14,.05)),dict(g=round_arch(x,37.3,1.2,1.9,10),depth=.35,frame=(PF,.16,.05))]
            wall(m,'wall_plaster_cream',sbox(0,8.3,L,ytop),ops)
            for y in(11.9,F2-.3,30.2,36.4): m.sweep(PF,[(0,0),(.12,.04),(.15,.18),(0,.24)],[(0,y,0),(L,y,0)])
    c=sum(C)/4
    with m.push(T(c[0],.06,c[1])):      # the marble column with Donatello's bronze David, in this court since 1495 [G]; the pose is only near to his
        m.lathe(WM,[(.75,0),(.75,.25),(.5,.3),(.42,.5),(.30,.62),(.27,2.0),(.34,2.15),(.46,2.3),(.46,2.42),(0,2.42)],14 if m.near else 7); carved_figure(m,'david',0,2.45,0,1.58,'bronze_verdigris')
def tower(m):
    gl,m.glass=m.glass,False; tower_(m); m.glass=gl
def tower_(m):
    """Arnolfo's tower on the front wall, off centre to the south, its face in one plane with the gallery [P]"""
    import fort; d=(SW-NW)/np.hypot(*(SW-NW)); c0=NW+d*26.9; F=front().copy(); F[:3,3]=(c0[0],0,c0[1])
    with m.push(F):
        w,dp=7.7,6.9; zf=1.75; pts=[np.array(p) for p in((-w/2,zf),(w/2,zf),(w/2,zf-dp),(-w/2,zf-dp))]; y0,yc,ys,yt=42.1,63.1,66.35,68.5
        for i in range(4):
            a,b=pts[i],pts[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                ops=[dict(g=rect(L/2,60.6,.62,.85),depth=.9)] if i==0 else [dict(g=rect(L/2+.3*(i-2),y,.6,.95),depth=.9) for y in(49.2,55.4,60.6)]
                wall(m,PF,sbox(0,y0 if i==0 else y0-1,L,yc+.1),ops); blocks(m,PF,sbox(0,y0,L,yc),[o['g'].buffer(.03) for o in ops]+([circle(L/2,46.0,1.74,36)] if i==0 else []),seed=60+i,proud=(.012,.055),ch=(.20,.36),bl=(.28,.74),bevel=.022,film=((.17,.33),(.22,.70)))
                if i==0:
                    with m.push(T(L/2,46.0,.06)):   # the clock of 1353 by Niccolo Bernardo, one hand, twenty-four hours; size and place [E]
                        m.extrude(ST,circle(0,0,1.72,36).difference(circle(0,0,1.45,36)),0,.16); m.poly('wall_plaster_white',circle(0,0,1.46,36),.02,tint=(1.0,.95,.82))
                        for k in range(24): a_=k*pi/12; m.poly('wall_plaster_white',Polygon([(1.28*np.cos(a_-.03),1.28*np.sin(a_-.03)),(1.4*np.cos(a_-.03),1.4*np.sin(a_-.03)),(1.4*np.cos(a_+.03),1.4*np.sin(a_+.03)),(1.28*np.cos(a_+.03),1.28*np.sin(a_+.03))]),.03,tint=.12)
                        m.extrude('gold',foil(0,0,.55,8,0,4),.03,.05,smooth=False); m.extrude('iron',Polygon([(-.05,-.3),(.05,-.3),(.03,1.1),(0,1.3),(-.03,1.1)]),.06,.09,smooth=False)
        o1=1.40; fort.machicoulis(m,PF,pts,yc,ys,yt,o1,[6,5,6,5],bw=.34,arch='pointed',k=1.35,seed=800,foot=.08,slab=.16)
        Q=fort.offs(pts,o1); yb=73.3
        for i in range(4):
            a,b=Q[i],Q[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                ops=[dict(g=sbox(x_-.60,70.1,x_+.60,71.35),depth=.55) for x_ in(L*.2,L*.5,L*.8)]; wall(m,PF,sbox(0,yt,L,yb),ops); blocks(m,PF,sbox(0,yt+.2,L,yb-.1),[o['g'].buffer(.03) for o in ops],seed=820+i,proud=(.012,.045),ch=(.20,.34),bl=(.28,.72),bevel=.02)
                [m.box(WM,x_-.07,70.1,-.35,x_+.07,71.35,-.12) for x_ in(L*.2,L*.5,L*.8)]
                for y,h_ in((yt,.2),(yb,.14)): m.sweep(PF,[(0,-.1),(.14,-.03),(.16,.12),(0,.20)],[(0,y,0),(L,y,0)])
            battlement(m,a,b,yb,.95,3.3,np.linspace(0,L-1.5,4),1.5,.5,'ghibelline',840+i)
        m.poly('paving_brick',Polygon(Q),yb+.1,plane='xz'); zc=zf-dp/2
        # bell storey: four stout round shafts with broad leaf capitals, round arches, deep walls over them [P]
        bw_=6.6; bx,bz=bw_/2,(dp-1.0)/2; R=[np.array(p) for p in((-bx,zc+bz),(bx,zc+bz),(bx,zc-bz),(-bx,zc-bz))]; rs=.86; yk=82.3; yu=83.5
        for sx in(-1,1):
            for sz in(-1,1): x,z=sx*(bx-rs-.06),zc+sz*(bz-rs-.06); m.box(PF,x-rs-.1,yb+.1,z-rs-.1,x+rs+.1,yb+1.5,z+rs+.1); column(m,PF,x,z,yb+1.5,79.2,rs,seg=22 if m.near else 8,cap='corinthian'); m.box(PF,x-rs-.06,79.2,z-rs-.06,x+rs+.06,79.55,z+rs+.06)
        for i in range(4):
            a,b=R[i],R[(i+1)%4]; L=np.hypot(*(b-a)); sp=L-4*rs-.24
            with m.push(wallframe(a,b,0)):
                g=round_arch(L/2,79.5,sp,yk-79.5,20); f=sbox(0,79.55,L,yu).difference(g); m.poly(PF,f,0); m.poly(PF,f.difference(sbox(-9,0,2*rs,99)).difference(sbox(L-2*rs,0,99,99)),-1.72,flip=True); m.reveal(PF,g.exterior.coords,-1.72,0); blocks(m,PF,f,[arched(g,.5)],seed=860+i,proud=(.012,.04),ch=(.20,.34),bl=(.28,.7),bevel=.02); voussoirs(m,PF,g,15,.48,.05,seed=870+i)
                n=2; h0=yb+.1; gs=[round_arch(2*rs+.1+(k+.5)*sp/n,h0+1.9,sp/n-.34,1.25,10) for k in range(n)]; wl=sbox(2*rs,h0,L-2*rs,h0+3.55).difference(unary_union(gs)); m.poly(PF,wl,-.5); m.poly(PF,wl,-.95,flip=True); [m.reveal(PF,g_.exterior.coords,-.95,-.5) for g_ in gs]; m.quad(PF,(2*rs,h0+3.55,-.5),(L-2*rs,h0+3.55,-.5),(L-2*rs,h0+3.55,-.95),(2*rs,h0+3.55,-.95))
        m.poly(PF,Polygon(R),yu-.5,plane='xz',flip=True)
        fort.machicoulis(m,PF,R,yu,84.25,84.9,.45,[9,8,9,8],bw=.2,arch='pointed',k=.9,seed=880,foot=.05,slab=.08); QQ=fort.offs(R,.45)
        for i in range(4):
            a,b=QQ[i],QQ[(i+1)%4]; L=np.hypot(*(b-a)); battlement(m,a,b,84.9,1.0,2.9,np.linspace(0,L-1.05,4),1.05,.36,'ghibelline',890+i)
            with m.push(wallframe(a,b,0)): m.sweep(PF,[(0,-.08),(.1,-.02),(.12,.1),(0,.16)],[(0,84.9,0),(L,84.9,0)])
        m.poly(PF,Polygon(QQ),85.0,plane='xz')
        with m.push(T(0,0,zc)):
            m.box(PF,-1.25,85.0,-1.25,1.25,87.1,1.25,skip='b'); hp=[(-1.1,1.1),(1.1,1.1),(1.1,-1.1),(-1.1,-1.1)]
            m.quad('roof_lead',(-1.38,87.1,-1.38),(1.38,87.1,-1.38),(1.38,87.1,1.38),(-1.38,87.1,1.38))
            for i in range(4): a,b=hp[i],hp[(i+1)%4]; m.add('roof_lead',[(a[0]*1.25,87.1,a[1]*1.25),(b[0]*1.25,87.1,b[1]*1.25),(b[0]*.62,87.75,b[1]*.62),(a[0]*.62,87.75,a[1]*.62),(0,89.6,0)],[[0,1,2],[0,2,3],[3,2,4]],tint=.9)      # a slim grey spire [P; its form in 1505 E]
            yk=89.35; m.lathe('gold',[(.07,yk-.1),(.10,yk+.15),(.34,yk+.35),(.44,yk+.68),(.34,yk+1.0),(.08,yk+1.2),(.04,yk+1.9)],16)
            with m.push(T(0,yk+1.75,0)): m.extrude('gold',Polygon([(-.75,.0),(-.55,.0),(-.5,.45),(.1,.45),(.1,0),(.3,0),(.35,.6),(.55,.7),(.75,1.0),(.6,1.25),(.35,1.15),(.2,.9),(-.5,.85),(-.75,1.3),(-.85,1.25),(-.68,.8)]),-.05,.05,back=True); m.lathe('gold',[(.04,0),(.04,1.7),(.16,1.85),(0,2.0)],8)       # the lion (Marzocco) vane
            m.box('wood_dark',-bx+1.7,81.1,-.16,bx-1.7,81.4,.16)
            for x,z,s in((0,0,1.0),(-.95,-.75,.5),(.95,.72,.42)):      # three bells [G]: the great one, the lion bell and a small one
                with m.push(T(x,80.95-1.55*s,z),S(s)): m.lathe('bronze_verdigris',[(.95,0),(.9,.12),(.7,.35),(.6,1.0),(.45,1.35),(0,1.5)],18); 
                if z: m.box('wood_dark',x-.05,80.9,z-.05,x+.05,82.6,z+.05); m.box('wood_dark',-.06+x,80.85,min(z,0),x+.06,81.05,max(z,0))
def salone(m):
    """the Great Council hall of 1495-96 stands 13 m behind the block: a bare rubble box with a gable at each end, 8 m lower than today (raised by 14 braccia after 1563 [F]). Windows [E]"""
    p=[P(43,-401),P(34,-457),P(53,-465),P(67,-402)]; H=21.0; rs=5.5; mt='stone_rubble'
    for i in range(4):
        a,b=p[i],p[(i+1)%4]; L=np.hypot(*(b-a)); end=i%2==1; rng=np.random.default_rng(900+i)
        with m.push(wallframe(a,b,0)):
            if end: g=Polygon([(0,-1.5),(L,-1.5),(L,H),(L/2,H+rs),(0,H)]); ops=[dict(g=round_arch(L*q,12.6,1.9,4.9,12),depth=.6,frame=(PF,.24,.05)) for q in(.22,.5,.78)]+[dict(g=circle(L/2,H+1.1,1.0,22),depth=.5,frame=(PF,.22,.06),open_bottom=False)]+[dict(g=rect(L*q,6.6,1.0,1.5),depth=.5,frame=(PF,.16,.05)) for q in(.3,.7)]+[dict(g=round_arch(L*.5,0,2.8,4.9,12),depth=.7,back='wood_dark',leaves=True,frame=(PF,.34,.07))]
            else:
                n=7; g=sbox(0,-1.5,L,H); ops=[dict(g=round_arch((k+.5)*L/n+rng.normal(0,.1),13.0,1.7,4.6,12),depth=.6,frame=(PF,.22,.05)) for k in range(n)]+[dict(g=rect((k+.5)*L/n+.7*rng.normal(0,.4),7.6,1.0,1.5),depth=.5,frame=(PF,.15,.05)) for k in range(n) if k not in(2,)]+[dict(g=round_arch((k+.5)*L/n,0,3.4 if i==0 else 2.2,5.0 if i==0 else 3.6,12),depth=1.1 if i==0 else .6,back='interior' if i==0 else 'wood_dark') for k in range(0,n,1 if i==0 else 3) if not(i==0 and k in(0,))]
            putlogs(rng,L,2.5,H-.8,ops,pitch=3.0,row=2.1,keep=.7) if m.near else None
            wall(m,mt,g,ops); blocks(m,mt,g.intersection(sbox(-1,0,99,99)),[o['g'].buffer(.03 if o.get('hole') else .25) for o in ops],seed=900+i,ch=(.17,.32),bl=(.26,.8),proud=(.005,.035),bevel=.014,film=((.13,.28),(.18,.6)))
    a=(p[0]+p[3])/2; b=(p[1]+p[2])/2; L=np.hypot(*(b-a))      # ridge from the north gable to the south gable
    d=(b-a)/L; r0,r1=a-d*.35,b+d*.35; k=rs/11.5; ov=.9
    for (s,e,t0,t1) in((p[0],p[1],r0,r1),(p[2],p[3],r1,r0)):
        n_=np.array([-(e-s)[1],(e-s)[0]])/np.hypot(*(e-s)); u=(e-s)/np.hypot(*(e-s)); s_=s+n_*ov-u*.35; e_=e+n_*ov+u*.35; slope(m,[(s_[0],H-ov*k,s_[1]),(e_[0],H-ov*k,e_[1]),(t1[0],H+rs,t1[1]),(t0[0],H+rs,t0[1])],rake=((1,2),(3,0)))
    ridge_tiles(m,(r0[0],H+rs,r0[1]),(r1[0],H+rs,r1[1]))
def link(m):
    """what stood between the palace and the hall: a piece of the same stone with three two-light windows on each great floor and small square battlements [P today; that it had this form in 1505 is likely, not proved],
    the Dogana court behind it, and a low range that closes the court on the south [E]"""
    H=28.9; q=[P(29.6,-401.1),P(27.4,-412.5),P(41.3,-412.5),P(43.1,-401.05)]
    for i in range(4):
        a,b=q[i],q[(i+1)%4]; L=np.hypot(*(b-a))
        if i==0 or i==2:      # against the palace and above the hall
            with m.push(wallframe(a,b,0)): wall(m,PF,sbox(0,19.0 if i==2 else 0,L,H+.9),[]); blocks(m,PF,sbox(0,19.0,L,H+.9),[],seed=930+i,ch=(.24,.4),bl=(.3,.9),proud=(.012,.05),bevel=.025) if i==2 else None
            with m.push(wallframe(a,b,0)): m.poly(PF,sbox(0,H-.3,L,H+.9),-.45,flip=True); m.quad(PF,(0,H+.9,0),(L,H+.9,0),(L,H+.9,-.45),(0,H+.9,-.45))
            if i==2: battlement(m,a,b,H+.9,.3,1.35,np.linspace(.2,L-1.2,5),1.0,.45,'guelph',936)
            continue
        with m.push(wallframe(a,b,0)):
            x3=(2.4,6.7,11.1); ops=[]; keep=[]
            for f in(F1,F2):
                for x in x3: o=trif_bifora(m,x,f+.25,2.0,3.3); ops.append(o); voussoirs(m,PF,o['g'],13,.72,.09,seed=int(x*3+f)); keep.append(arched(o['g'],.74))
            for x in(4.5,8.9): ops.append(dict(g=rect(x,19.2,.8,1.0),depth=.5)); keep.append(ops[-1]['g'].buffer(.03))
            g=round_arch(8.2,0,3.2,5.4,16); ops.append(dict(g=g,depth=1.0,back='wood_dark' if i==3 else 'interior',leaves=i==3)); voussoirs(m,PF,g,17,.9,.12,seed=8); keep.append(arched(g,.92)); ops.append(dict(g=rect(2.6,6.0,1.0,2.4),depth=.6)); keep.append(ops[-1]['g'].buffer(.03))
            wall(m,PF,sbox(0,-1.5,L,H+.9),ops); m.poly(PF,sbox(0,H-.3,L,H+.9),-.45,flip=True); rb=dict(ch=(.25,.43),bl=(.34,.95),film=((.22,.40),(.28,.85)),style='rustic')
            for y0,y1,pr in((0,F1-.12,(.03,.12)),(F1+.2,F2-.12,(.025,.10)),(F2+.2,H+.7,(.02,.08))): blocks(m,PF,sbox(0,y0,L,y1),keep,seed=940+i*5+int(y0),proud=pr,bevel=.04,**rb)
            for y in(F1,F2,H+.8): m.sweep(PF,[(0,-.12),(.12,-.06),(.18,.04),(.18,.12),(0,.18)],[(0,y,0),(L,y,0)])
        battlement(m,a,b,H+.9,.3,1.5,np.linspace(.1,L-1.15,6),1.05,.45,'guelph',950+i)
    import fort; fort.skel_roof(m,fort.offs(q,-.5),None,H+.2,.27)
    # the court of the Dogana and the range at its south end
    m.poly('paving_flag',Polygon([P(28,-412),P(41.5,-412),P(35,-456),P(21,-451)]).buffer(.3),.03,plane='xz')
    s=[P(21.6,-444.5),P(20.2,-451.2),P(34.2,-456.6),P(36.1,-444.5)]; hs=13.5
    for i in range(4):
        a,b=s[i],s[(i+1)%4]; L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            if i in(0,2): wall(m,'stone_rubble',sbox(0,0,L,hs),[]); continue
            ops=[dict(g=round_arch(L/2,0,3.0,4.6,14),depth=1.0,back='wood_dark',leaves=True,frame=(PF,.4,.08))]+[dict(g=round_arch(x,8.4,1.0,1.9,10),depth=.45,frame=(PF,.18,.05)) for x in(2.4,6.6,10.9)]+[dict(g=rect(x,5.0,.8,1.1),depth=.4,frame=(PF,.14,.05)) for x in(2.5,11.0)]
            wall(m,'stone_rubble',sbox(0,-1.5,L,hs),ops); blocks(m,'stone_rubble',sbox(0,0,L,hs),[o['g'].buffer(.42) for o in ops],seed=960+i,ch=(.17,.32),bl=(.26,.8),proud=(.005,.035),bevel=.014,film=((.13,.28),(.18,.6)))
    fort.skel_roof(m,fort.offs(s,.5),None,hs-.1,.30)
def ringhiera(m):
    """raised stone platform from the door to the north corner and round it; speeches were given from it [S, Gotti; R, plate LIX]. A wall with sunk panels in front, seats inside, its north-west corner cut. Removed 1812.
    Before the door only a broad flight of steps that turns on both sides"""
    with m.push(front()):
        D=5.2; X=32.5; W=-5.4; c=2.4; fl=1.05; E=-13.0; G=Polygon([(X,0),(X,D),(W+c,D),(W,D-c),(W,E),(0,E),(0,0)]); m.prism(ST,np.array(shapely.geometry.polygon.orient(G).exterior.coords)[:-1],-1.2,fl) if False else None
        m.poly('paving_flag',G,fl,plane='xz'); edge=[(W,E),(W,D-c),(W+c,D),(X,D)]
        for i in range(3):
            a,b=np.array(edge[i],float),np.array(edge[i+1],float); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                n=max(1,int(round(L/2.35))); p=L/n; pan=[sbox((k+.5)*p-p/2+.30,.36,(k+.5)*p+p/2-.30,1.08) for k in range(n)] if L>3 or True else []
                wall(m,ST,sbox(0,-1.2,L,1.28),[dict(g=g,depth=.09,back=ST) for g in pan]); m.poly(ST,sbox(0,fl,L,1.28),-.36,flip=True); m.sweep(ST,[(0,0),(.10,.02),(.12,.12),(.06,.17),(.06,.20),(-.40,.20)],[(0,1.24,0),(L,1.24,0)]); m.sweep(ST,[(0,0),(.14,0),(.14,.16),(.05,.24),(0,.24)],[(0,0,0),(L,0,0)]); m.box(ST,-.02,1.24,-.42,L+.02,1.44,-.01)
                if m.near:
                    for g in pan: x0,y0,x1,y1=g.bounds; m.extrude(ST,g.buffer(-.015,join_style=2).difference(g.buffer(-.075,join_style=2)),-.09,-.02,smooth=False)
                m.box(ST,.3,fl,-.95,L-.3,fl+.42,-.42); m.box(ST,.25,fl+.42,-1.0,L-.25,fl+.52,-.40)      # the seats
        m.box(ST,W+.02,fl,E,W+.5,1.44,E+.3)
        for k in range(6): m.box(ST,W+.6,-.5,E-.34*(k+1),0,fl-.175*(k+1),E-.34*k,skip='b')      # steps up from the side street
        with m.push(wallframe((X,D),(X,0),0)): m.quad(ST,(0,-1.2,0),(D,-1.2,0),(D,fl,0),(0,fl,0)); m.box(ST,1.95,fl,-.36,D-2.9,1.44,0)
        m.box(ST,X-.02,-1,0,40.4,fl,2.3,skip='bk')
        for k in range(7):      # landing and steps, round at the right end
            h=fl-.15*(k+1); r=.36*(k+1); 
            if h<.02: break
            g=unary_union([sbox(X,0,39.4,2.3+r),Polygon([(39.4,0)]+[(39.4+(1.0+r)*np.cos(t),(2.3+r)*np.sin(t)) for t in np.linspace(0,pi/2,10)])]); m.prism(ST,np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1],-.6,h)
        g=unary_union([sbox(X,0,39.4,2.3),Polygon([(39.4,0)]+[(39.4+1.0*np.cos(t),2.3*np.sin(t)) for t in np.linspace(0,pi/2,10)])]); m.prism(ST,np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1],-.6,fl+.004)
        # Michelangelo's David left of the door, on a high plain base in line with the wall of the platform, in Judith's old place since 1504
        x,z=31.75,D-.72
        m.box(WM,x-.98,-1,z-.98,x+.98,2.55,z+.98); m.box(WM,x-1.12,-1,z-1.12,x+1.12,.42,z+1.12); m.sweep(WM,[(0,0),(.05,.03),(.12,.14),(.14,.24),(0,.28)],[(x-.98,2.50,z-.98),(x-.98,2.50,z+.98),(x+.98,2.50,z+.98),(x+.98,2.50,z-.98),(x-.98,2.50,z-.98)]); m.box(WM,x-.98,2.55,z-.98,x+.98,2.78,z+.98)
        david(m,x,2.78,z)
        # the old weathered Marzocco on the cut corner (Donatello's came later) [R, Ghirlandaio 1485]
        cx,cz=W+c/2+.12,D-c/2-.12
        with m.push(T(cx,0,cz),RY(-pi/4)): m.box(WM,-.62,-1,-1.0,.62,1.95,.52); m.box(WM,-.74,1.95,-1.12,.74,2.12,.64); m.box(WM,-.74,-1,-1.1,.74,.3,.64); lion(m,0,2.12,-.24,s=.74)
def david(m,x,y,z):
    """5.17 m with its base: contrapposto figure, right arm hanging, left hand at the shoulder with the sling"""
    if carved_figure(m,'david',x,y+.24,z,4.7,'marble_white'): return
    n=16 if m.cine else 11; mt=WM; t=(1.08,1.06,1.0); s=5.0/1.80
    with m.push(T(x,y,z),S(s)):
        import sculpt; m.lathe(mt,[(.26,0),(.25,.05),(.2,.09)],10,tint=t)
        with m.push(T(0,.07,0)): sculpt.nets(m,mt,lambda P: np.minimum(sculpt.figure(P,L='face',R='rest',dress='none',nude=True,seed=11,lean=.03),sculpt.cone(P,(-.2,0,-.08),(-.13,.5,-.05),.07,.04)[0]),(-.5,-.02,-.3),(.5,1.86,.45),.016 if m.cine else .04,t)
        return
        m.lathe(mt,[(.26,0),(.25,.05),(.2,.09)],10,tint=t)
        def limb(p,r): m.tube(mt,p,r,n,tint=t)
        limb([(-.1,.08,.02),(-.1,.3,.0),(-.1,.47,.02),(-.105,.62,.02),(-.095,.8,.01),(-.08,.93,0)],[.045,.062,.05,.075,.09,.08])      # engaged right leg
        limb([(.2,.08,.12),(.17,.3,.1),(.14,.48,.13),(.12,.65,.09),(.085,.82,.03),(.06,.93,0)],[.042,.058,.05,.072,.088,.08])      # free left leg
        limb([(-.2,.0,-.1),(-.17,.3,-.09),(-.13,.5,-.07)],[.07,.08,.03])                                                          # tree stump
        for f,(px,pz) in enumerate(((-.1,.08),(.2,.18))): m.tube(mt,[(px,.09,pz-.09),(px,.085,pz),(px,.075,pz+.07)],[.04,.045,.03],7,tint=t)
        th=np.linspace(0,2*pi,n*2+1); G=[]
        for yy,a,b,ox in((.88,.145,.095,-.015),(.97,.15,.1,-.012),(1.05,.128,.085,.0),(1.13,.13,.088,.01),(1.24,.165,.105,.012),(1.34,.185,.11,.01),(1.42,.17,.095,.01),(1.475,.09,.065,.01),(1.5,.055,.055,.012)): G.append(np.c_[ox+a*np.sin(th),np.full(len(th),yy),b*np.cos(th)*(1+.06*np.cos(2*th))])
        m.grid(mt,np.array(G),tint=t)
        limb([(-.18,1.4,0),(-.225,1.28,-.01),(-.25,1.1,.0),(-.25,.98,.03),(-.24,.86,.05)],[.055,.055,.043,.038,.03]); limb([(-.24,.87,.05),(-.235,.78,.06)],[.042,.03])      # right arm, big hand
        limb([(.18,1.4,0),(.25,1.27,.03),(.3,1.15,.08),(.26,1.28,.13),(.18,1.41,.1)],[.055,.052,.045,.036,.032])                                                         # left arm bent to the shoulder
        limb([(.012,1.48,.01),(.02,1.58,.02)],[.05,.048])
        with m.push(T(.03,1.66,.03),RY(.9)): m.lathe(mt,[(0,-.12),(.05,-.1),(.075,-.03),(.088,.04),(.075,.1),(.04,.135),(0,.145)],n,scale=(.88,1.08),tint=t); m.box(mt,-.012,-.03,.08,.012,.03,.11,tint=t); m.lathe(mt,[(.085,.0),(.105,.04),(.1,.1),(.06,.15),(0,.16)],n,pi*.45,pi*1.55,tint=np.array(t)*.92)
def lion(m,x,y,z,mt=None,s=1.,flat=1.):
    with m.push(T(x,y,z),S(s,s,s*flat)): lion_(m,0,0,0,mt)
def lion_(m,x,y,z,mt=None):
    mt=mt or 'marble_aged'
    if m.near:      # weathered seated lion of the fourteenth century, features worn soft; form estimated
        import sculpt as sc
        def f(P):
            c,b,s=sc.cone,sc.ball,sc.smin; Q=P*[1,1,1]; d,_=c(Q,(0,.34,-.52),(0,1.02,.16),.33,.29); q,_=c(Q,(0,1.02,.16),(0,1.42,.30),.31,.27); d=s(d,q,.12); X=np.abs(Q[:,0]); A=np.c_[X,Q[:,1:]]
            q,_=c(A,(.21,1.0,.36),(.20,.45,.50),.135,.095); d=s(d,q,.07); q,_=c(A,(.20,.45,.50),(.21,.07,.50),.092,.085); d=s(d,q,.05); d=s(d,b(A,(.215,.075,.60),(.115,.08,.17)),.04); q,_=c(A,(.27,.42,-.42),(.35,.40,.02),.23,.15); d=s(d,q,.08); q,_=c(A,(.35,.36,.0),(.33,.08,-.22),.12,.08); d=s(d,q,.05); d=s(d,b(A,(.35,.07,.08),(.10,.075,.24)),.04)
            h=b(Q,(0,1.62,.48),(.215,.215,.24)); q,_=c(Q,(0,1.55,.62),(0,1.52,.79),.125,.095); h=s(h,q,.06); h=s(h,b(Q,(0,1.60,.84),(.055,.04,.03)),.02); h=s(h,b(A,(.10,1.70,.655),(.06,.032,.05)),.03); h=np.maximum(h,-b(A,(.092,1.655,.70),(.038,.024,.032))); q,_=c(A,(0,1.485,.86),(.09,1.47,.76),.016,.016); h=np.maximum(h,-q); h=s(h,b(A,(.185,1.80,.42),(.055,.07,.04)),.03)
            mane=b(Q,(0,1.42,.30),(.37,.47,.35)); a=np.arctan2(Q[:,0],Q[:,1]-1.45); mane=mane+.035*np.sin(a*9+6*np.sin(Q[:,1]*7))*np.sin(Q[:,1]*17+a*3)+.012*np.sin(Q[:,1]*41+a*7); mane=np.maximum(mane,Q[:,2]-.60+.5*np.maximum(0,.30-np.hypot(Q[:,0],Q[:,1]-1.62))-.10*(Q[:,1]<1.35)); d=s(d,mane,.05); d=s(d,h,.04)
            q,_=c(Q,(.05,.16,-.80),(.42,.10,-.40),.05,.045); d=s(d,q,.04); q,_=c(Q,(.42,.10,-.40),(.46,.14,-.05),.045,.07); d=s(d,q,.03); d=d+.006*np.sin(23*Q[:,0]+3)*np.sin(19*Q[:,1])*np.sin(21*Q[:,2]); return np.minimum(d,sc.bx(Q,(0,.0,-.05),(.55,.06,.88),.02))
        with m.push(T(x,y+.05,z)): sc.nets(m,mt+'__fig',f,(-.62,-.08,-1.0),(.62,2.0,1.0),.024 if m.cine else .07,.92)
        return
    with m.push(T(x,y,z)):
        m.tube(mt,[(0,.25,-.75),(0,.5,-.5),(0,.85,.0),(0,1.15,.35)],[.28,.36,.34,.3],10); m.lathe(mt,[(0,0),(.3,.02),(.34,.3),(.2,.5),(0,.6)],8) 
        with m.push(T(0,1.45,.5)): m.lathe(mt,[(0,-.4),(.3,-.25),(.4,.02),(.34,.26),(.15,.38),(0,.4)],12); m.tube(mt,[(0,-.08,.25),(0,-.1,.5)],[.18,.13],8)
        for s in(-1,1): m.tube(mt,[(s*.2,1.1,.4),(s*.22,.6,.62),(s*.22,.08,.6),(s*.22,.05,.78)],[.14,.11,.1,.08],7); m.tube(mt,[(s*.3,.5,-.5),(s*.36,.25,-.2),(s*.34,.08,.05)],[.2,.15,.09],7)
def big_pier(m,x,z,yb,ysp,sides='f',w=1.05):
    """pier of the Loggia: a base in three steps of many sides with small seated lions, grouped shafts, half-round and square in turn, tied by a ring, two rows of leaves, a moulded impost [P]"""
    with m.push(T(x,0,z)):
        oct_=lambda r,c=.30: [(r,-r*c),(r,r*c),(r*c,r),(-r*c,r),(-r,r*c),(-r,-r*c),(-r*c,-r),(r*c,-r)][::-1]
        if not m.near: m.prism(PF,oct_(w*1.1,.7),yb,yb+2.3); m.prism(PF,oct_(w*.92,.6),yb+2.3,ysp); return
        for r,a,b in((w*1.22,0,.42),(w*1.10,.42,1.25),(w*1.0,1.25,2.3)): m.prism(PF,oct_(r,.72),yb+a,yb+b,smooth=False); P=[(p[0],yb+b-.14,p[1]) for p in oct_(r,.72)]; m.sweep(PF,[(0,-.05),(.05,0),(.06,.08),(0,.15)],P,closed=True)
        for k,(dx,dz,ry) in enumerate(((0,1,0),(1,0,pi/2),(-1,0,-pi/2),(0,-1,pi))):
            if 'frlb'[k] in sides:
                with m.push(T(dx*w*1.04,yb+1.28,dz*w*1.04),RY(ry)): m.box(PF,-.26,-.16,-.1,.26,0,.50); lion(m,0,0,.02,mt=PF,s=.47)
        y0,y1=yb+2.3,ysp-1.75; r=w*.90; S_=[(r*np.sin(a),r*np.cos(a),.27) for a in(0,pi/2,pi,3*pi/2)]+[(r*.72*sx,r*.72*sz,.22) for sx in(-1,1) for sz in(-1,1)]
        m.prism(PF,oct_(r*.97,.45),y0,ysp-.3)
        for px,pz,q in S_: m.lathe_at=None; column(m,PF,px*.92,pz*.92,y0,y1+.2,q,seg=14 if m.cine else 9,cap=None,base=True,entasis=0)
        for s in(1,3,5,7): a=s*pi/8
        ym=(y0+y1)/2+.3; m.sweep(PF,[(0,-.10),(.07,-.06),(.07,.06),(0,.10)],[(p[0]*1.0,ym,p[1]*1.0) for p in oct_(r+.16,.45)],closed=True); m.prism(PF,oct_(r+.17,.45),ym-.09,ym+.09,bottom=True)
        n=16; rr=r+.10; m.lathe(PF,[(rr+.05,y1),(rr+.09,y1+.07),(rr,y1+.14),(rr-.04,y1+.5),(rr+.12,y1+1.1),(rr+.28,y1+1.42)],24)      # the bell of the capital and its leaves
        for row,(h0,h1,off) in enumerate(((.10,.80,0),(.62,1.42,.5))):
            for i in range(n):
                with m.push(RY(2*pi*(i+off)/n),T(0,0,rr+.02+.05*row)): G=leaf(.20,y1+h0,y1+h1,.52,m.cine); m.grid(PF,G); m.grid(PF,G[:,::-1]-[0,0,.004],tint=.7)
        q=w*1.06; m.prism(PF,oct_(q,.78),y1+1.40,y1+1.52,bottom=True); m.prism(PF,oct_(q+.10,.78),y1+1.52,ysp,bottom=True)
def pointed_foil(x,y,r):
    """quatrefoil with points between its lobes, as round the Virtues"""
    return unary_union([foil(x,y,r,4,pi/4,10),shapely.affinity.rotate(rect(x,y-r*.60,r*1.20,r*1.20),0,origin=(x,y))])
def loggia(m):
    """Loggia della Signoria 1376-82: three great round arches to the square, one to the east, a solid wall to the west; Virtues in foils on blue above the piers; statues and roof garden are later. Sizes [P]"""
    import fort; A,B=P(-52.5,-417.5),P(-16.0,-434.6); L=np.hypot(*(B-A))
    with m.push(wallframe(B,A,0)):    # seen from the square the left end is the east end
        D=13.6; yb=1.1; ysp=12.1; w=1.05; bay=(L-2*w)/3; ps=[w+k*bay for k in range(4)]; r=bay/2-w; yf=18.15; yc=19.55; yp=21.0; yt=22.4; th=1.7; rb=dict(ch=(.28,.46),bl=(.4,1.1),proud=(.006,.035),bevel=.02)
        xs=[(ps[k]+ps[k+1])/2 for k in range(3)]; zc=-w
        for k,x in enumerate(ps): big_pier(m,x,zc,yb,ysp,sides=('f','fr','fl','fr')[0] if k in(1,2) else 'fl' if k==0 else 'fr')
        big_pier(m,w,-D+w,yb,ysp,sides='l')
        def arcade(L_,cs,vx):
            """wall over the arches, its stepped mouldings, inside face"""
            ar=[round_arch(x,ysp-.02,2*r,r+.02,40 if m.cine else 26 if m.near else 12) for x in cs]; f=sbox(0,ysp,L_,yp).difference(unary_union(ar)); hole=[circle(x,ysp,r+.92,40).intersection(sbox(-99,ysp,99,99)) for x in cs]
            wall(m,PF,f,[]); blocks(m,PF,f,hole+[sbox(-9,yf-.15,99,yp)]+[pointed_foil(q,16.35,1.0).buffer(.17,join_style=2) for q in vx],seed=int(L_),**rb); m.poly(PF,sbox(0,ysp,L_,yp-.6).difference(unary_union(ar)),-th,flip=True)
            for a in ar: open_reveal(m,PF,a,-th,0)
            for x in cs:
                # three rolls with a hollow between, each standing further out than the one inside it [P]
                pr=[(0,0)]
                for q,(r0,z0) in enumerate(((0,.05),(.31,.15),(.62,.25))): pr+=[(r0+.005,z0-.02)]+[(r0+.15-.115*np.cos(t),z0+.115*np.sin(t)) for t in np.linspace(0,pi,9 if m.cine else 6)]+[(r0+.275,z0-.01),(r0+.305,z0+.01)]
                pr+=[(.93,.25),(.93,0)]; pr=np.array(pr); t=np.linspace(0,pi,97 if m.cine else 49 if m.near else 13); rr=r+pr[:,0]
                m.grid(PF,np.stack([x-rr[:,None]*np.cos(t),ysp+rr[:,None]*np.sin(t),np.repeat(pr[:,1:2],len(t),1)],2))
        arcade(L,xs,[min(max(x,1.12),L-1.12) for x in ps])
        with m.push(wallframe((0,-D),(0,0),0)): arcade(D,[D/2],(1.12,D-1.12))
        # west wall: solid, rough courses, the same cornice
        with m.push(wallframe((L,0),(L,-D),0)): g=sbox(0,-1,D,yp); ops=[dict(g=rect(D*.3,9.5,.8,1.3),depth=.5)]; putlogs(np.random.default_rng(5),D,2.4,17.5,ops,pitch=2.9,row=2.2,keep=.8) if m.near else None; wall(m,PF,g,ops); blocks(m,PF,sbox(0,0,D,yf-.15),[o['g'].buffer(.03) for o in ops],seed=71,ch=(.24,.42),bl=(.3,.95),proud=(.01,.05),bevel=.025); m.poly('wall_plaster_cream',sbox(0,yb,D,ysp+6.1),-.9,flip=True)
        with m.push(wallframe((L,-D),(0,-D),0)): ops=[dict(g=rect(x,7.4,.9,1.4),depth=.5) for x in(8,20,31)]; putlogs(np.random.default_rng(6),L,2.4,19,ops,pitch=3.1,row=2.2,keep=.8) if m.near else None; wall(m,'stone_rubble',sbox(0,-1,L,yp+.3),ops); blocks(m,'stone_rubble',sbox(0,0,L,yp+.3),[o['g'].buffer(.03) for o in ops],seed=72,ch=(.17,.32),bl=(.26,.8),proud=(.005,.035),bevel=.014,film=((.13,.28),(.18,.6)))
        with m.push(wallframe((0,-D+.9),(L,-D+.9),0)): wall(m,'wall_plaster_cream',sbox(0,yb,L,yp-.7),[dict(g=rect(L*.16,yb,1.3,2.5),depth=.3,back='wood_dark',leaves=True,frame=(PF,.22,.06))]); m.box(PF,1.9,yb,0,L-1.0,yb+.5,.62); m.box(PF,1.85,yb+.5,0,L-.95,yb+.6,.68)      # bench along the back wall
        m.quad(PF,(L-.9,-1,-.03),(L,-1,-.03),(L,ysp+.1,-.03),(L-.9,ysp+.1,-.03)); m.quad(PF,(.03,-1,-D),(.03,-1,-D+.9),(.03,ysp+.1,-D+.9),(.03,ysp+.1,-D))
        # floor: steps in the middle bay only, a wall closes the edge in the others and on the east
        m.quad('paving_flag',(0,yb,0),(L,yb,0),(L,yb,-D),(0,yb,-D)); xa,xb=ps[1]+w*1.0,ps[2]-w*1.0
        for a,b in((-.28,xa),(xb,L+.1)): m.box(ST,a,-1,0,b,yb-.16,.22,skip='kb'); m.box(ST,a-.04,yb-.16,0,b+(.04 if b<L else 0),yb+.006,.30,skip='k'); m.box(ST,a,-1,.2,b,.42,.62,skip='kb')
        m.box(ST,-.22,-1,-D,0,yb-.16,.0,skip='b'); m.box(ST,-.30,yb-.16,-D,0,yb+.006,.30,skip='b'); m.box(ST,-.62,-1,-D,-.2,.42,.62,skip='b')
        m.box(ST,xa,-1,-.5,xb,yb-.003,0,skip='kb'); [m.box(ST,xa,-1,-.2+i*.34,xb,yb-.183*(i+1),.14+(i+1)*.34,skip='kb') for i in range(5)]
        # vaults with square ribs on leaf consoles, iron ties
        n=10 if m.cine else 7 if m.near else 3; zb=-D+.9; zf=-th+.1; Dz=(zf-zb)/2; zm=(zf+zb)/2; U=np.linspace(-1,1,n*2+1); X,Z=np.meshgrid(U,U); hgt=lambda X,Z: ysp+(r+.45)*np.maximum(np.sqrt(np.maximum(0,1-X*X)),np.sqrt(np.maximum(0,1-Z*Z)))
        for x in xs:
            Y=hgt(X,Z); m.grid('wall_plaster_cream',np.stack([x+X*bay/2,Y,zm-Z*Dz],2),flip=True)
            if m.near:
                t=np.linspace(-1,1,25); 
                for s in(-1,1): m.tube(PF,np.c_[x+t*bay/2,ysp+(r+.45)*np.sqrt(np.maximum(0,1-t*t))-.16,zm-s*t*Dz],.17,4)
                m.lathe(PF,[(0,ysp+r+.10),(.38,ysp+r+.14),(.42,ysp+r+.3)],12) if False else None
        if m.near:
            for x in ps:
                with m.push(T(min(max(x,.9),L-1.3),0,zb)):
                    for h0,h1,o in((.0,.55,.10),(.4,1.0,.22)): [(lambda G:(m.grid(PF,G),m.grid(PF,G[:,::-1]-[0,0,.004],tint=.7)))(leaf(.17,ysp-1.2+h0,ysp-1.2+h1,.45,m.cine)+[dx,0,o]) for dx in(-.3,0,.3)]
                    m.box(PF,-.5,ysp-.2,0,.5,ysp+.05,.62); m.add(PF,[(-.42,ysp-.2,0),(.42,ysp-.2,0),(.42,ysp-.2,.5),(-.42,ysp-.2,.5),(0,ysp-1.5,0)],[[3,4,2],[0,4,3],[2,4,1]])
            for k in range(3): m.tube('iron',[(ps[k]+w,ysp+.5,zc),(ps[k+1]-w,ysp+.5,zc)],.045,6)
            m.tube('iron',[(w,ysp+.5,zc-w),(w,ysp+.5,-D+2*w)],.045,6)
            for x in ps[1:3]: m.tube('iron',[(x,ysp+.5,zc-w),(x,ysp+.5,zb)],.045,6)
            # Virtues over the piers, on blue glazed ground [P]: seated women between the lobes of a pointed foil
            NM=('hope','faith','charity','hope'); yv=16.35
            for k,x in enumerate(ps):
                x=min(max(x,1.12),L-1.12); g=pointed_foil(x,yv,1.0).intersection(sbox(.02,0,L-.02,99)); m.extrude(WM,g.buffer(.15,join_style=2).difference(g),0,.20,smooth=False); m.extrude(WM,g.buffer(.02).difference(g.buffer(-.06)),.0,.26,smooth=False); m.poly('majolica',g,.03,tint=(.16,.26,.52)); carved_figure(m,NM[k],x,yv-.80,.16,1.42,WM,flat=.55,mir=k==3) or statue(m,x,yv-.75,.1,1.45,WM,90+k,seated=True)
            for s_ in(0,): 
                with m.push(wallframe((0,-D),(0,0),0)):
                    for k,x in enumerate((1.12,D-1.12)): g=pointed_foil(x,yv,1.0).intersection(sbox(.02,0,D-.02,99)); m.extrude(WM,g.buffer(.15,join_style=2).difference(g),0,.20,smooth=False); m.poly('majolica',g,.03,tint=(.16,.26,.52)); carved_figure(m,('charity','faith')[k],x,yv-.80,.16,1.42,WM,flat=.55)
        # frieze with carved shields over every pier and crown, small pointed corbel arches, parapet of paired foils in panels [P]
        per=[(0,-D),(0,0),(L,0),(L,-D)]; ln=[D,L,D]
        for i in range(3):
            a,b=per[i],per[i+1]
            with m.push(wallframe(a,b,0)):
                m.sweep(PF,[(0,-.14),(.10,-.08),(.14,.04),(0,.12)],[(0,yf,0),(ln[i],yf,0)])
                if m.near and i<2:
                    X_=sorted([min(max(x,.7),L-.7) for x in ps]+xs) if i==1 else [1.05,D/2,D-1.05]
                    for k,x in enumerate(X_): pl=lambda q:shapely.affinity.translate(shapely.affinity.scale(q,.74,.74,origin=(0,0)),x,yf+.72); c,Q=fort.arms([1,0,5,1,3,0,6][k%7]); m.extrude(PF,pl(fort.SH.buffer(.10)),0,.07,smooth=False); m.extrude('wall_plaster_white',pl(fort.SH),.07,.13,smooth=False,tint=np.array(c)*.86); [m.extrude('wall_plaster_white',pl(s_.intersection(fort.SH)),.12,.155+.004*j_,smooth=False,tint=np.array(t_)*.86) for j_,(s_,t_) in enumerate(Q)]
        fort.machicoulis(m,PF,per,yc,20.05,20.62,.52,[int(D/.75),int(L/.75),int(D/.75)],bw=.18,arch='pointed',k=.80,closed=False,seed=990,foot=.05,slab=.07)
        o=.52; E=[(-o,-D),(-o,o),(L+o,o),(L+o,-D)]
        for i in range(3):
            a,b=np.array(E[i],float),np.array(E[i+1],float); l=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                m.sweep(PF,[(0,0),(.08,.04),(.18,.16),(.22,.30),(.22,.38),(0,.38)],[(0,20.62,0),(l,20.62,0)]); k=max(1,int(round(l/1.5))); p=l/k; f=sbox(0,21.0,l,22.16); H=unary_union([foil((q+.5)*p+s*.34,21.58,.29,4,pi/4,7) for q in range(k) for s in(-1,1)])
                if m.near: m.extrude(WM,f.difference(H),-.20,0,back=True,smooth=False,tint=(.92,.86,.76)); [m.box(PF,q*p-.09,21.0,-.25,q*p+.09,22.16,.05) for q in range(k+1)]
                else: m.box(WM,0,21.0,-.20,l,22.16,0,tint=(.9,.84,.74))
                m.box(PF,-.04,22.16,-.30,l+.04,22.4,.10); m.poly(PF,sbox(0,20.64,l,21.0),-.25,flip=True)
        m.quad(PF,(-o,20.98,o),(L+o,20.98,o),(L+o,20.98,-D),(-o,20.98,-D)); fort.skel_roof(m,[(.3,-D-.5),(.3,-.3),(L-.3,-.3),(L-.3,-D-.5)],None,21.05,.20)
def pier_scheraggio(m):
    """San Pier Scheraggio (consecrated 1068): plain Romanesque basilica between the palace and the later Uffizi. Its north aisle was pulled down in 1410 to widen the street beside the palace [G], so the
    arches of the nave show in the north wall, walled up; south aisle, one apse, a small tower. Form and sizes [E]"""
    F=wallframe(P(-4.73,-444.45),P(-9.73,-456.45),0); rb=dict(ch=(.20,.34),bl=(.30,.85),proud=(.006,.03),bevel=.015)
    with m.push(F):   # seen from the west; x runs south, the nave runs east along -z
        a0,a1,W,D=4.6,12.9,17.5,32.0; xc=(a0+a1)/2; AW=lambda x,y,w=.55,h=1.5: dict(g=round_arch(x,y,w,h,8),depth=.55)
        def side(p,q,g,ops,s,arches=()):
            with m.push(wallframe(p,q,0)):
                wall(m,PF,g,ops); k=[o['g'].buffer(.06) for o in ops]
                if m.near: [voussoirs(m,PF,c,13,.42,.03,seed=s+k_) for k_,c in enumerate(arches)]
                blocks(m,PF,g.intersection(sbox(0,0,99,99)),k+[c.buffer(.45) for c in arches],seed=s,film=((.15,.30),(.22,.6)),**rb)
                for c in arches: blocks(m,'stone_rubble',c.buffer(-.04),(),seed=s+9,ch=(.14,.24),bl=(.18,.5),proud=(.004,.03),bevel=.012)      # the filling of 1410, rough and small
        side((0,0),(W,0),Polygon([(a0,-1),(W,-1),(W,8.5),(a1,10.4),(a1,12.6),(xc,15.3),(a0,12.6)]),[dict(g=round_arch(xc,.5,2.2,4.6),depth=.6,back='wood_dark',leaves=True),dict(g=circle(xc,11.2,.95,24),depth=.6,frame=(ST,.2,.06),open_bottom=False),dict(g=round_arch(15.2,.4,1.3,3.1),depth=.5,back='wood_dark'),AW(15.2,5.3)],520)
        n=7; bays=[(k+.5)*(D-2.4)/n+1.2 for k in range(n)]
        side((a0,-D),(a0,0),sbox(0,-1,D,12.6),[AW(D-b,9.6) for b in bays]+[dict(g=round_arch(D-bays[2],0,1.3,2.7,10),depth=.5,back='wood_dark',leaves=True)],530,[round_arch(D-b,0,3.0,6.2,14) for q,b in enumerate(bays) if q!=2])
        side((W,0),(W,-D),sbox(0,-1,D,8.5),[AW(b,4.9) for b in bays]+[dict(g=round_arch(bays[3],0,1.4,2.9,10),depth=.5,back='wood_dark',leaves=True)],540)
        side((a1,0),(a1,-D),sbox(0,9.9,D,12.6),[AW(b,10.9,.5,1.1) for b in bays],550)
        side((W,-D),(a0,-D),Polygon([(0,-1),(W-a0,-1),(W-a0,12.6),(W-xc,15.3),(W-a1,12.6),(W-a1,10.4),(0,8.5)]),[dict(g=circle(W-xc,13.0,.5,16),depth=.5,open_bottom=False),AW(2.3,4.6)],560)
        ap=[(xc+2.9*np.cos(q),-D+.05-2.9*np.sin(q)) for q in np.linspace(0,pi,10)]      # the apse, with pilaster strips and a row of small arches
        for k in range(9):
            L=np.hypot(ap[k+1][0]-ap[k][0],ap[k+1][1]-ap[k][1]); side(ap[k],ap[k+1],sbox(0,-1,L,8.0),[AW(L/2,3.4,.5,1.7)] if k in(1,4,7) else [],570+k)
            c=(xc,-D); q0,q1=[(xc+(p_[0]-xc)*1.10,-D+(p_[1]+D)*1.10) for p_ in(ap[k],ap[k+1])]; slope(m,[(q0[0],7.95,q0[1]),(q1[0],7.95,q1[1]),(c[0],10.4,c[1])])
            corbel_table(m,PF,ap[k],ap[k+1],7.1,.9,.16,.5)
        for p,q,y in(((a0,-D),(a0,0),11.95),((W,0),(W,-D),7.9)): corbel_table(m,PF,p,q,y-.5,.9,.16,.55)
        slope(m,[(a0-.5,12.35,-D-.3),(a0-.5,12.35,.3),(xc,15.3,.3),(xc,15.3,-D-.3)],rake=((1,2),(3,0))); slope(m,[(a1+.45,12.4,.3),(a1+.45,12.4,-D-.3),(xc,15.3,-D-.3),(xc,15.3,.3)],rake=((1,2),(3,0))); ridge_tiles(m,(xc,15.3,.3),(xc,15.3,-D-.3))
        slope(m,[(W+.5,8.3,.3),(W+.5,8.3,-D-.3),(a1,10.35,-D-.3),(a1,10.35,.3)],rake=((1,2),(3,0)))
        with m.push(T(W-2.0,0,-D+2.6)): tower_house(m,4.0,4.0,22,7,top='roof',windows=True)
def houses(m):
    # behind the council hall towards Via dei Leoni: the Captain's and Executor's old quarters, prison and lion house
    for a,b,s in((P(118,-410),P(62,-402),11),(P(77,-483),P(117,-411),12),(P(47,-461),P(76,-484),13)): row(m,a,b,s,depth=14,hr=(12,19))
    # the court inside is left open: the yard of the lions stands there (mercato.lions, placed in life.json)
def build(m): palazzo(m); link(m); salone(m); ringhiera(m)
def build_loggia(m):
    loggia(m); a,b=P(-53.0,-418.7),P(-57.4,-416.6)      # the narrow house between the loggia and its neighbour: the map's outline reaches 3 m into the platform, so it is built here
    with m.push(wallframe(a,b,0)): house(m,float(np.hypot(*(np.array(b)-a))),12.8,15.2,8071,roof='gable',shop=True,jetty=False)
def build_quarter(m): pier_scheraggio(m); houses(m)
if __name__=='__main__':
    for f in(build,build_loggia,build_quarter): m=Mesh(0); f(m); D=merged(m); print(f.__name__,sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
