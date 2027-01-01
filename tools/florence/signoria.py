"""Piazza della Signoria in April 1505. Local frame = city axes (x east, z south), origin at the middle of the palace front."""
from lib import *
from arch import *
from duomo import WM,GM,PM,statue,panels
OX,ON=-3.0,-417.0
def P(e,n): return np.array([e-OX,-(n-ON)])
def _inset(p,o):
    f=lambda d:np.array([-d[1],d[0]])/np.hypot(*d); return [p[i]+np.linalg.solve(np.array([f(p[i]-p[i-1]),f(p[(i+1)%4]-p[i])]),[-o[i-1],-o[i]]) for i in range(4)]
# today's map follows the battlements; the walls stand inside that line: front 42.8 m, south 26.4, north 25.6 [P]
NW,SW,SE,NE=_inset([P(1.0,-395),P(-7.5,-439),P(20,-451),P(29.5,-401)],(1.1,1.1,2.4,1.1))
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
def trefoil_light(m,x,y,w=2.1,h=3.1):
    """one broad light: a marble trefoil head under the round arch, no shaft in the middle [P, upper floor]"""
    g=round_arch(x,y,w,h,16); o=dict(g=g,depth=.75); r=w/2; ys=y+h-r; hol=unary_union([rect(x,y,w-.24,ys-y),circle(x-r*.47,ys+.02,r*.42,12),circle(x+r*.47,ys+.02,r*.42,12),circle(x,ys+r*.36,r*.46,14),rect(x,ys-.02,r*1.0,r*.4)]); pl=g.difference(hol)
    if m.near:
        m.extrude(WM,pl.intersection(sbox(x-9,ys-.42,x+9,y+99)),-.52,-.26); m.extrude(WM,g.buffer(.02).difference(g.buffer(-.13)).intersection(sbox(x-9,ys-.42,x+9,y+99)),-.28,-.10)
        for xx in(x-w/2+.07,x+w/2-.07): column(m,WM,xx,-.39,y,ys-.40,.06,seg=8,cap='corinthian' if m.cine else 'cushion')
    else: m.poly(WM,pl,-.4)
    return o
F1,F2,CF=12.5,23.0,28.9      # string courses and the foot of the gallery brackets, above the square [P]
def palace_side(m,L,seed,big=(),narrow=(),walled=(),mids=(),low=(),door=None,H=CF,slots=(),single=(),plain=(),loops=()):
    """one side of Arnolfo's block in rough courses; window places are metres from the left end"""
    from medici import fan
    ops=[]; rng=np.random.default_rng(seed); keep=[]; ring=lambda g,a,b,p,sd: keep.append(fan(m,g,.02,a,b,p,int(sd)))
    for x,y,w,h in single: o=trefoil_light(m,x,y,w,h); ops.append(o); ring(o['g'],.72,1.0,.12,x*7+y)
    for x,y,w,h in plain: ops.append(dict(g=round_arch(x,y,w,h,12),depth=.6)); ring(ops[-1]['g'],.5,.68,.10,x*7+y)
    for x,y in loops: ops.append(dict(g=rect(x,y,.16,.42),depth=.4)); keep.append(ops[-1]['g'].buffer(.03))
    for f in(F1,F2):
        for x,w,h in [(x,2.65,3.8) for x in big]+[(x,2.1,3.4) for x in narrow if f==F1]+[(x,1.8,3.4) for x in walled]:
            if x in walled: o=dict(g=round_arch(x,f+.25,w,h,16),depth=.14,back=PF,wall=True)
            else: o=trif_bifora(m,x,f+.25,w,h)
            ops.append(o); ring(o['g'],.80 if w>2.3 else .70,1.18 if w>2.3 else .95,.13,x*7+f)      # the wedge ring runs to a point over the crown [P]
    for x,y in mids: ops.append(dict(g=rect(x,y,1.0,1.1),depth=.6)); m.box(PF,x-.8,y+1.1,0,x+.8,y+1.48,.09,skip='k') if m.near else None; keep+=[rect(x,y,1.0,1.1).buffer(.03),sbox(x-.8,y+1.1,x+.8,y+1.48)]
    for x,y in slots: o=dict(g=round_arch(x,y,1.8,2.6,12),depth=.6); ops.append(o); ring(o['g'],.55,.75,.11,x)
    for x in low: ops.append(dict(g=seg_arch(x,6.6,1.3,2.65,.38,8),depth=.8)); ring(round_arch(x,7.9,1.3,1.52,10),.34,.86,.11,x)      # lights with a flat curved head under a pointed hood of wedges [P]
    if door: g=round_arch(door[0],door[3],door[1],door[2],18); ops.append(dict(g=g,depth=1.0,back='wood_dark',leaves=True)); ring(g,.95,1.25,.16,5)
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
            x=3.0+k*(L-6.0)/(n-1); g=round_arch(x,sill,w,h,12); ops.append(dict(g=g,depth=thick))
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
DARK_BRONZE=(.62,.29,.21)      # dark brown, looked after and oiled, not green
TC,TW,TD=25.2,8.1,6.2      # the tower: centre from the north corner, along the front, deep [P]
def front(): return wallframe(NW,SW,0)
def palazzo_(m):
    import fort; pts=[NW,SW,SE,NE]      # walked with the outside on the right hand of wallframe: west front from its left (north) end
    L=[np.hypot(*(pts[(i+1)%4]-pts[i])) for i in range(4)]
    sq=lambda *X: tuple((x,19.3) for x in X); u=.25
    with m.push(front()): palace_side(m,L[0],10,big=(3.95,8.9,13.95,33.5,38.3),narrow=(25.1,),single=((18.7,F2+u,2.1,3.1),(25.1,F2+u,2.1,3.2)),plain=((18.7,F1+u,1.05,2.7),(25.1,18.5,1.1,1.6)),mids=sq(3.95,8.9,13.95),slots=((33.5,17.85),(38.3,17.85)),low=(5.4,13.25,18.9,38.9),door=(33.9,3.02,5.75,1.05)); door_panel(m,33.9)
    with m.push(wallframe(SW,SE,0)): palace_side(m,L[1],20,big=(3.5,8.4,13.3,18.2,23.0),mids=sq(5.9,15.8),slots=((8.4,17.85),(18.2,17.85)),low=(4.5,12.7,21.2))
    with m.push(wallframe(SE,NE,0)): palace_side(m,L[2],30,big=(4.7,10.6,23.7,35.6,42.2),narrow=(17.4,29.8),single=((17.4,F2+u,2.1,3.1),(29.8,F2+u,2.1,3.1)),mids=sq(7.7,20.5,32.7),low=(7.6,19.9,32.2))
    with m.push(wallframe(NE,NW,0)): palace_side(m,L[3],40,big=(3.0,7.7,12.6,17.5,22.4),mids=sq(5.4,15.0,20.0),low=(5.3,20.1),door=(12.9,2.2,4.4,0))
    rng=np.random.default_rng(77); ns=[20,12,22,12]; yt=34.4; out=1.65
    fort.machicoulis(m,PF,pts,CF,31.85,yt,out,ns,bw=.45,seed=700,fill=lambda m,i,k,x,c: fort.panel_arms(m,x,CF+.12,CF+2.1,c,k,rng))
    Q=fort.offs(pts,out); yw=39.9; n_=[13,8,14,8]; tx=(TC-TW/2+out,TC+TW/2+out)
    for i in range(4):
        a,b=Q[i],Q[(i+1)%4]; l=np.hypot(*(b-a)); storey(m,a,b,yt,yw,n_[i],1.45,2.2,35.6,720+i)
        if i==0:
            xs=[3.3*k for k in range(7)]+[l-1.7-3.3*k for k in(3,2,1,0)]; battlement(m,a,a+(b-a)*(tx[0]/l),yw,1.0,2.57,xs[:7],1.7,.7,'guelph',740); battlement(m,a+(b-a)*(tx[1]/l),b,yw,1.0,2.57,[x-tx[1] for x in xs[7:]],1.7,.7,'guelph',741)
        else: k=int(round((l+1.6)/3.3)); battlement(m,a,b,yw,1.0,2.57,np.linspace(0,l-1.7,k),1.7,.7,'guelph',740+i*3)
    # walk behind the battlements, then the roof: one pitch outwards and one to the first court [M, P]
    I=fort.offs(pts,out-.7); J=fort.offs(pts,-.35); 
    for i in range(4): a,b,c,d=I[i],I[(i+1)%4],J[(i+1)%4],J[i]; m.quad('paving_brick',(a[0],yw+.1,a[1]),(b[0],yw+.1,b[1]),(c[0],yw+.1,c[1]),(d[0],yw+.1,d[1])); m.quad('wall_plaster_cream',(d[0],yw,d[1]),(c[0],yw,c[1]),(c[0],yw+1.1,c[1]),(d[0],yw+1.1,d[1]))
    C=[P(5,-423),P(5,-435),P(17,-435),P(17,-423)]; cc=sum(C)/4; E=[c+(c-cc)*(-.10) for c in C]
    fort.skel_roof(m,fort.offs(pts,.1),E[::-1] if False else E,yw+.85,.30)
    first_court(m,C,yw+.9); tower(m)
    for i,(a,b,c) in enumerate(((pts[3],pts[0],pts[1]),(pts[0],pts[1],pts[2]),(pts[1],pts[2],pts[3]),(pts[2],pts[3],pts[0]))):      # small seated lions at the corners of the gallery [R, plate III]
        o=fort.offs(pts,out+.34)[i]; u=(o-np.asarray(b)); u/=np.hypot(*u); 
        with m.push(T(o[0],yt+.20,o[1]),RY(np.arctan2(u[0],u[1]))): m.box(PF,-.30,-.42,-.62,.30,0,.26); lion(m,0,0,0,s=.50) if m.near else None
def door_panel(m,x):
    """painted and carved panel over the door: gabled top, two lions that look to the middle, the arms between them [R, plate LIX; form E]. The marble of 1528 is not there yet"""
    y=8.28; w=3.2; g=Polygon([(x-w,y),(x+w,y),(x+w,y+2.3),(x+1.5,y+2.65),(x,y+3.9),(x-1.5,y+2.65),(x-w,y+2.3)]); m.extrude(ST,g.difference(g.buffer(-.30,join_style=2)),0,.26,smooth=False); m.extrude(WM,g.buffer(-.30,join_style=2),0,.05,tint=(.16,.22,.42))
    if not m.near: return
    import fort; A=shapely.affinity; mt='wall_plaster_white'; m.sweep(ST,[(0,0),(.34,.05),(.38,.22),(.0,.26)],[(x-w-.1,y-.26,0),(x+w+.1,y-.26,0)])
    for dx,k in((-.62,0),(.62,1)): c,L=fort.arms(k); pl=lambda q:A.translate(A.scale(q,1.05,1.05,origin=(0,0)),x+dx,y+1.25); m.extrude(mt,pl(fort.SH),.05,.16,tint=c,smooth=False); [m.poly(mt,pl(s.intersection(fort.SH)),.165+.003*i,t) for i,(s,t) in enumerate(L)]
    for s in(-1,1):
        with m.push(T(x+s*2.1,y+.36,.18),RY(-s*pi/2),S(.50,.50,1.0)): lion(m,0,0,0,mt='gold',flat=.35)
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
                ops+=[dict(g=rect(x,19.2,.9,1.2),depth=.3,frame=(PF,.14,.05)),dict(g=rect(x,30.3,1.0,1.5),depth=.3,frame=(PF,.14,.05)),dict(g=round_arch(x,35.5,1.2,1.9,10),depth=.35,frame=(PF,.16,.05))]
            wall(m,'wall_plaster_cream',sbox(0,8.3,L,ytop),ops)
            for y in(11.9,F2-.3,28.9,34.4): m.sweep(PF,[(0,0),(.12,.04),(.15,.18),(0,.24)],[(0,y,0),(L,y,0)])
    c=sum(C)/4
    with m.push(T(c[0],.06,c[1])):      # Donatello's bronze David on a marble column over a foot with four leaves, in the middle of this court since 9 December 1495 [L]
        m.box(WM,-.62,0,-.62,.62,.16,.62); m.lathe(WM,[(.56,.16),(.54,.24),(.40,.34),(.34,.62),(.42,.70),(.30,.78),(.27,.86),(.255,2.0),(.28,2.03),(.25,2.07),(.30,2.25),(.40,2.38)],18 if m.near else 7); m.box(WM,-.42,2.38,-.42,.42,2.46,.42)
        if m.near:
            for k in range(4):
                with m.push(RY(pi/4+k*pi/2),T(0,0,.30)): G=leaf(.20,.70,.20,.62,m.cine); m.grid(WM,G[:,::-1]); m.grid(WM,G-[0,0,.004],tint=.8)
            for k in range(8):
                with m.push(RY(k*pi/4),T(0,0,.25)): G=leaf(.085,2.07,2.38,.34,m.cine); m.grid(WM,G); m.grid(WM,G[:,::-1]-[0,0,.003],tint=.8)
        carved_figure(m,'david_bronze',0,2.50,0,1.52,'bronze_verdigris',ry=-pi/2,tint=DARK_BRONZE)
def tower(m):
    gl,m.glass=m.glass,False; tower_(m); m.glass=gl
def tower_(m):
    """Arnolfo's tower on the front wall, off centre to the south, its face in one plane with the gallery. All sizes after the measured plates [P]: shaft 8.1 by 6.2 m, corbels from 60.1, first swallow-tails 73.6, capitals 78.8, upper ones 87.0, ball 94.4, lion 97.5 m"""
    import fort; d=(SW-NW)/np.hypot(*(SW-NW)); c0=NW+d*TC; F=front().copy(); F[:3,3]=(c0[0],0,c0[1])
    with m.push(F):
        w,dp=TW,TD; zf=1.65; rc=lambda w,d,z: [np.array(p) for p in((-w/2,z+d/2),(w/2,z+d/2),(w/2,z-d/2),(-w/2,z-d/2))]; zc=zf-dp/2; pts=rc(w,dp,zc); y0,yc,ys,yt,yb=39.9,60.1,63.6,65.36,70.3; yk=43.6
        for i in range(4):
            a,b=pts[i],pts[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)):
                ops=[dict(g=rect(L/2,58.4,.72,1.0),depth=.9)] if i==0 else [dict(g=rect(L/2+.3*(i-2),y,.6,.95),depth=.9) for y in(47.2,53.1,58.4)]
                wall(m,PF,sbox(0,y0 if i==0 else y0-1,L,yc+.1),ops); blocks(m,PF,sbox(0,y0,L,yc-.2),[o['g'].buffer(.03) for o in ops]+([circle(L/2,yk,1.74,36)] if i==0 else []),seed=60+i,proud=(.012,.055),ch=(.20,.36),bl=(.28,.74),bevel=.022,film=((.17,.33),(.22,.70)))
                m.sweep(PF,[(0,-.14),(.10,-.08),(.15,.02),(.15,.10),(0,.10)],[(0,yc-.12,0),(L,yc-.12,0)])
                if i==0:
                    with m.push(T(L/2,yk,.06)):   # the clock of 1353 by Niccolo Bernardo, one hand, twenty-four hours; size [E], height [P]
                        m.extrude(ST,circle(0,0,1.72,36).difference(circle(0,0,1.45,36)),0,.16); m.poly('wall_plaster_white',circle(0,0,1.46,36),.02,tint=(1.0,.95,.82))
                        for k in range(24): a_=k*pi/12; m.poly('wall_plaster_white',Polygon([(1.28*np.cos(a_-.03),1.28*np.sin(a_-.03)),(1.4*np.cos(a_-.03),1.4*np.sin(a_-.03)),(1.4*np.cos(a_+.03),1.4*np.sin(a_+.03)),(1.28*np.cos(a_+.03),1.28*np.sin(a_+.03))]),.03,tint=.12)
                        m.extrude('gold',foil(0,0,.55,8,0,4),.03,.05,smooth=False); m.extrude('iron',Polygon([(-.05,-.3),(.05,-.3),(.03,1.1),(0,1.3),(-.03,1.1)]),.06,.09,smooth=False)
        o1=1.28; rng=np.random.default_rng(79); fort.machicoulis(m,PF,pts,yc,ys,yt,o1,[6,5,6,5],bw=.36,arch='pointed',k=.86,seed=800,foot=.08,slab=.16,fill=lambda m,i,k,x,c: fort.panel_arms(m,x,yc+.9,yc+2.4,c,(k*2+i)%9,rng))
        Q=fort.offs(pts,o1)
        for i in range(4):
            a,b=Q[i],Q[(i+1)%4]; L=np.hypot(*(b-a)); xs=[L/2+3.06*k for k in(-1,0,1)] if i%2==0 else [L/2+2.7*k for k in(-1,0,1)]
            with m.push(wallframe(a,b,0)):
                sq=[sbox(x_-.60,66.65,x_+.60,68.3) for x_ in xs]; wall(m,PF,sbox(0,yt,L,yb),[dict(g=g,depth=.55) for g in sq]); blocks(m,PF,sbox(0,yt+.2,L,yb-.1),[g.buffer(.03) for g in sq],seed=820+i,proud=(.012,.045),ch=(.20,.34),bl=(.28,.72),bevel=.02)
                for x_,g in zip(xs,sq):      # two lights with trefoil heads on a small shaft, in a square hole
                    pl=g.difference(unary_union([round_arch(x_+k*.29,66.65,.44,1.42,8) for k in(-1,1)]+[circle(x_+k*.29,68.0,.13,8) for k in(-1,1)]))
                    if m.near: m.extrude(PF,pl.intersection(sbox(-9,67.75,99,99)),-.34,-.18); column(m,WM,x_,-.26,66.65,67.77,.055,seg=8,cap='cushion')
                    else: m.poly(PF,pl,-.25)
                for y,h_ in((yt,.2),(yb,.14)): m.sweep(PF,[(0,-.1),(.14,-.03),(.16,.12),(0,.20)],[(0,y,0),(L,y,0)])
                if m.near: [m.box(PF,x_-.09,y-.50,0,x_+.09,y-.28,.10) for y in(yb,) for x_ in np.linspace(.5,L-.5,9)]
            battlement(m,a,b,yb,1.35,3.28,np.linspace(0,L-1.26,5 if i%2==0 else 4),1.26,.5,'ghibelline',840+i)
        m.poly('paving_brick',Polygon(Q),yb+.1,plane='xz')
        # bell storey: four stout round shafts with broad leaf capitals, round arches, deep walls over them [P]
        BW,BD=8.1,5.7; R=rc(BW,BD,zc); rs=.94; yq,yk,yu=78.8,82.1,82.1
        for sx in(-1,1):
            for sz in(-1,1):
                x,z=sx*(BW/2-rs-.16),zc+sz*(BD/2-rs-.16); column(m,PF,x,z,yb+.1,yq-.28,rs,seg=24 if m.near else 8,cap='corinthian',entasis=.02); m.box(PF,x-rs-.20,yq-.28,z-rs-.20,x+rs+.20,yq,z+rs+.20)
        th=2*rs+.1
        for i in range(4):
            a,b=R[i],R[(i+1)%4]; L=np.hypot(*(b-a)); sp=L-2*th-.14; sp=min(sp,3.95) if i%2==0 else sp; h=3.05 if i%2==0 else sp/2+1.1
            with m.push(wallframe(a,b,0)):
                x0,x1=L/2-sp/2,L/2+sp/2; g=round_arch(L/2,yq-.01,sp,h-.3 if i%2==0 else h,24); f=sbox(0,yq,L,yu).difference(g); m.poly(PF,f,0); m.poly(PF,f.intersection(sbox(x0-.1,0,x1+.1,99)),-th,flip=True); open_reveal(m,PF,g,-th,0); blocks(m,PF,f,[arched(g,.76)],seed=860+i,proud=(.012,.04),ch=(.20,.34),bl=(.28,.7),bevel=.02); voussoirs(m,PF,g,19,.74,.05,seed=870+i); m.quad(PF,(0,yq,0),(0,yq,-th),(x0,yq,-th),(x0,yq,0)); m.quad(PF,(x1,yq,0),(x1,yq,-th),(L,yq,-th),(L,yq,0))
                m.box('wood_dark',x0-.05,yq+.05,-th*.62,x1+.05,yq+.36,-th*.38,skip='lr')
        m.poly(PF,Polygon(R),yu-.25,plane='xz',flip=True)
        for i in range(4):
            a,b=R[i],R[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): m.sweep(PF,[(0,-.08),(.10,-.02),(.12,.08),(0,.14)],[(0,yu-.02,0),(L,yu-.02,0)])
        fort.machicoulis(m,PF,R,yu+.10,83.0,83.85,.45,[9,6,9,6],bw=.22,arch='pointed',k=.86,seed=880,foot=.05,slab=.08); QQ=fort.offs(R,.45)
        for i in range(4):
            a,b=QQ[i],QQ[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): m.sweep(PF,[(0,-.10),(.12,-.03),(.15,.10),(0,.16)],[(0,83.85,0),(L,83.85,0)]); m.quad(PF,(0,84.0,0),(L,84.0,0),(L,84.03,-.5),(0,84.03,-.5))
            a,b=R[i],R[(i+1)%4]; L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): m.poly(PF,sbox(0,83.95,L,85.24),0); blocks(m,PF,sbox(0,84.02,L,85.15),[],seed=885+i,proud=(.01,.04),ch=(.20,.34),bl=(.28,.7),bevel=.02); m.sweep(PF,[(0,-.08),(.1,-.02),(.12,.1),(0,.16)],[(0,85.18,0),(L,85.18,0)])
            battlement(m,a,b,85.22,.12,1.78,np.linspace(0,L-1.1,4 if i%2==0 else 3),1.1,.36,'ghibelline',890+i)
        m.poly(PF,Polygon(R),85.25,plane='xz')
        with m.push(T(0,0,zc)):
            # the spire: four sides, 5.3 m wide at the foot, from behind the battlements to the ball [P]; lead on boards [E]
            P0=rc(5.3,3.5,0); P1=rc(.34,.28,0); K=9 if m.near else 1
            for i in range(4):
                a,b,c,d_=P0[i],P0[(i+1)%4],P1[(i+1)%4],P1[i]
                for k in range(K):
                    u,v=k/K,(k+1)/K; Y=lambda t: 85.25+8.35*t; e=.012*(1-u)
                    m.quad('roof_lead',(a[0]*(1-u)+d_[0]*u,Y(u),a[1]*(1-u)+d_[1]*u),(b[0]*(1-u)+c[0]*u,Y(u),b[1]*(1-u)+c[1]*u),((b[0]*(1-v)+c[0]*v)*(1-e),Y(v)+.02,(b[1]*(1-v)+c[1]*v)*(1-e)),((a[0]*(1-v)+d_[0]*v)*(1-e),Y(v)+.02,(a[1]*(1-v)+d_[1]*v)*(1-e)),tint=.86+.05*((i*3+k*5)%7)/2)
            m.box(ST,-.26,93.5,-.24,.26,93.66,.24); m.box(ST,-.18,93.66,-.16,.18,93.86,.16)
            m.lathe('gold',[(.10,93.84),(.24,93.92),(.42,94.14),(.48,94.40),(.42,94.66),(.24,94.88),(.06,94.97)],20 if m.near else 8); m.tube('iron',[(0,94.9,0),(0,97.1,0)],.035,8)
            with m.push(T(0,97.05,0)):      # the lily on the rod
                m.extrude('gold',unary_union([Polygon([(0,0),(.09,.18),(0,.45),(-.09,.18)])]+[Polygon([(s_*.02,.10),(s_*.17,.22),(s_*.26,.33),(s_*.28,.22),(s_*.20,.10),(s_*.07,.04)]) for s_ in(-1,1)]+[rect(0,.03,.24,.05)]),-.03,.03,back=True)
            with m.push(T(-.04,94.95,0)):      # gilded lion, upright on his hind legs, holding the rod [P in form; what stood here in 1505 E]
                tb=lambda p,r_: m.tube('gold',p,r_,10 if m.near else 5); tb([(-.48,.62,0),(-.40,.95,0),(-.30,1.25,0),(-.24,1.45,0)],[.14,.17,.21,.17]); tb([(-.26,1.42,0),(-.24,1.62,0),(-.16,1.72,0)],[.20,.20,.12]); tb([(-.20,1.66,0),(-.06,1.64,0),(.0,1.62,0)],[.12,.09,.05])
                for s_ in(-1,1): tb([(-.48,.66,s_*.08),(-.30,.48,s_*.11),(-.44,.22,s_*.11),(-.42,.05,s_*.11),(-.28,.02,s_*.11)],[.13,.11,.06,.05,.045]); tb([(-.28,1.30,s_*.10),(-.10,1.18,s_*.12),(.02,1.30+.14*s_,s_*.05)],[.09,.06,.05])
                tb([(-.52,.60,0),(-.74,.55,0),(-.86,.78,0),(-.72,1.02,0),(-.78,1.28,0),(-.92,1.40,0)],[.045,.035,.03,.03,.05,.02])
            m.box('wood_dark',-2.6,80.3,-.16,2.6,80.6,.16,skip='lr')
            for x,z,s in((0,0,1.0),(-1.15,-.75,.5),(1.15,.72,.42)):      # three bells [G]: the great one, the lion bell and a small one
                with m.push(T(x,80.15-1.55*s,z),S(s)): m.lathe('bronze_verdigris',[(.95,0),(.9,.12),(.7,.35),(.6,1.0),(.45,1.35),(0,1.5)],18); 
                if z: m.box('wood_dark',-.06+x,80.05,min(z,0),x+.06,80.25,max(z,0))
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
    H=27.4; q=[P(27.05,-401.65),P(24.95,-412.9),P(41.3,-412.5),P(43.1,-401.05)]
    for i in range(4):
        a,b=q[i],q[(i+1)%4]; L=np.hypot(*(b-a))
        if i==0 or i==2:      # against the palace and above the hall
            with m.push(wallframe(a,b,0)): wall(m,PF,sbox(0,19.0 if i==2 else 0,L,H+.9),[]); blocks(m,PF,sbox(0,19.0,L,H+.9),[],seed=930+i,ch=(.24,.4),bl=(.3,.9),proud=(.012,.05),bevel=.025) if i==2 else None
            with m.push(wallframe(a,b,0)): m.poly(PF,sbox(0,H-.3,L,H+.9),-.45,flip=True); m.quad(PF,(0,H+.9,0),(L,H+.9,0),(L,H+.9,-.45),(0,H+.9,-.45))
            if i==2: battlement(m,a,b,H+.9,.3,1.35,np.linspace(.2,L-1.2,5),1.0,.45,'guelph',936)
            continue
        with m.push(wallframe(a,b,0)):
            x3=(2.7,8.0,13.3); ops=[]; keep=[]
            for f in(F1,F2):
                for x in x3: o=trif_bifora(m,x,f+.25,2.0,3.3); ops.append(o); voussoirs(m,PF,o['g'],13,.72,.09,seed=int(x*3+f)); keep.append(arched(o['g'],.74))
            for x in(5.35,10.65): ops.append(dict(g=rect(x,18.8,.8,1.0),depth=.5)); keep.append(ops[-1]['g'].buffer(.03))
            g=round_arch(8.0,0,3.2,5.4,16); ops.append(dict(g=g,depth=1.0,back='wood_dark' if i==3 else 'interior',leaves=i==3)); voussoirs(m,PF,g,17,.9,.12,seed=8); keep.append(arched(g,.92)); ops.append(dict(g=rect(2.6,6.0,1.0,2.4),depth=.6)); keep.append(ops[-1]['g'].buffer(.03))
            wall(m,PF,sbox(0,-1.5,L,H+.9),ops); m.poly(PF,sbox(0,H-.3,L,H+.9),-.45,flip=True); rb=dict(ch=(.25,.43),bl=(.34,.95),film=((.22,.40),(.28,.85)),style='rustic')
            for y0,y1,pr in((0,F1-.12,(.03,.12)),(F1+.2,F2-.12,(.025,.10)),(F2+.2,H+.7,(.02,.08))): blocks(m,PF,sbox(0,y0,L,y1),keep,seed=940+i*5+int(y0),proud=pr,bevel=.04,**rb)
            for y in(F1,F2,H+.8): m.sweep(PF,[(0,-.12),(.12,-.06),(.18,.04),(.18,.12),(0,.18)],[(0,y,0),(L,y,0)])
        battlement(m,a,b,H+.9,.3,1.5,np.linspace(.1,L-1.15,6),1.05,.45,'guelph',950+i)
    import fort; fort.skel_roof(m,fort.offs(q,-.5),None,H+.2,.27)
    # the court of the Dogana and the range at its south end
    m.poly('paving_flag',Polygon([P(25,-412),P(41.5,-412),P(35,-456),P(17.5,-450)]).buffer(.3),.03,plane='xz')
    s=[P(18.85,-444.5),P(17.9,-449.1),P(34.2,-456.6),P(36.1,-444.5)]; hs=13.5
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
        D=5.2; X=30.6; W=-5.4; c=2.4; fl=1.05; E=-13.0; G=Polygon([(X,0),(X,D),(W+c,D),(W,D-c),(W,E),(0,E),(0,0)]); m.prism(ST,np.array(shapely.geometry.polygon.orient(G).exterior.coords)[:-1],-1.2,fl) if False else None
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
        m.box(ST,X-.02,-1,0,38.4,fl,2.3,skip='bk')
        for k in range(7):      # landing and steps, round at the right end
            h=fl-.15*(k+1); r=.36*(k+1); 
            if h<.02: break
            g=unary_union([sbox(X,0,37.4,2.3+r),Polygon([(37.4,0)]+[(37.4+(1.0+r)*np.cos(t),(2.3+r)*np.sin(t)) for t in np.linspace(0,pi/2,10)])]); m.prism(ST,np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1],-.6,h)
        g=unary_union([sbox(X,0,37.4,2.3),Polygon([(37.4,0)]+[(37.4+1.0*np.cos(t),2.3*np.sin(t)) for t in np.linspace(0,pi/2,10)])]); m.prism(ST,np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1],-.6,fl+.004)
        # Michelangelo's David left of the door, on a high plain base in line with the wall of the platform, in Judith's old place since 1504
        x,z=29.85,D-.72
        m.box(WM,x-.98,-1,z-.98,x+.98,2.55,z+.98); m.box(WM,x-1.12,-1,z-1.12,x+1.12,.42,z+1.12); m.sweep(WM,[(0,0),(.05,.03),(.12,.14),(.14,.24),(0,.28)],[(x-.98,2.50,z-.98),(x-.98,2.50,z+.98),(x+.98,2.50,z+.98),(x+.98,2.50,z-.98),(x-.98,2.50,z-.98)]); m.box(WM,x-.98,2.55,z-.98,x+.98,2.78,z+.98)
        david(m,x,2.78,z)
        # the old weathered Marzocco on the cut corner (Donatello's came later) [R, Ghirlandaio 1485]
        cx,cz=W+c/2+.12,D-c/2-.12
        with m.push(T(cx,0,cz),RY(-pi/4)): m.box(WM,-.62,-1,-1.0,.62,1.95,.52); m.box(WM,-.74,1.95,-1.12,.74,2.12,.64); m.box(WM,-.74,-1,-1.1,.74,.3,.64); lion(m,0,2.12,-.24,s=.74); mz_shield(m)
def mz_shield(m):
    """lily shield under the lion's right paw and a larger one carved on the face of the foot [P, plate]"""
    import fort; A=shapely.affinity; p=lambda g,x,y,k:A.translate(A.scale(g,k,k,origin=(0,0)),x,y)
    with m.push(T(.17,2.14,.33),RX(-.14)): m.extrude('marble_aged',p(fort.SH,0,.27,.40),-.03,.03,back=True); m.extrude('marble_aged',p(fort.lily(),0,.28,.27),.03,.055)
    with m.push(T(0,0,.52)): m.extrude(WM,p(fort.SH.buffer(.05),0,1.12,.78),0,.05); m.extrude(WM,p(fort.SH,0,1.12,.78),.05,.075); m.extrude(WM,p(fort.lily(),0,1.14,.52),.075,.115)
def david(m,x,y,z):
    """5.17 m with its base: contrapposto figure, right arm hanging, left hand at the shoulder with the sling"""
    if carved_figure(m,'david',x,y+.27,z,4.9,'marble_white'): return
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
def big_pier(m,x,z,yb,ysp,sides='f',w=1.0):
    """pier of the Loggia [P, measured plates]: base 1.57 m with small lions seated on its rim, clustered half-round shafts of 5.93 m with a lion's mask low down, three rows of leaves (1.54), a tall moulded impost (.83)"""
    with m.push(T(x,0,z)):
        oct_=lambda r,c=.30: [(r,-r*c),(r,r*c),(r*c,r),(-r*c,r),(-r,r*c),(-r,-r*c),(-r*c,-r),(r*c,-r)][::-1]; b=yb+1.57; c0=b+5.93; c1=c0+1.54
        if not m.near: m.prism(PF,oct_(w*1.1,.7),yb,b); m.prism(PF,oct_(w*.92,.6),b,ysp); return
        for r,a,t in((w*1.24,0,.34),(w*1.12,.34,.92),(w*1.05,.92,1.57)): m.prism(PF,oct_(r,.72),yb+a,yb+t,smooth=False)
        for r,a,o in((w*1.24,.28,.06),(w*1.12,.86,.07),(w*1.05,1.45,.12)): P=[(p[0],yb+a,p[1]) for p in oct_(r,.72)]; m.sweep(PF,[(0,-.07),(o*.6,-.02),(o,.06),(o,.12),(0,.12)],P,closed=True); m.prism(PF,oct_(r+o,.72),yb+a+.10,yb+a+.12,smooth=False)
        for k,(dx,dz,ry) in enumerate(((0,1,0),(1,0,pi/2),(-1,0,-pi/2),(0,-1,pi))):
            if 'frlb'[k] in sides:
                with m.push(T(dx*w*1.05,b,dz*w*1.05),RY(ry)): lion(m,0,0,.02,mt=PF,s=.285)
        r=w*.90; S_=[(r*np.sin(a),r*np.cos(a),.25) for a in(0,pi/2,pi,3*pi/2)]+[(r*.72*sx,r*.72*sz,.21) for sx in(-1,1) for sz in(-1,1)]
        m.prism(PF,oct_(r*.97,.45),b,ysp-.2)
        for px,pz,q in S_: column(m,PF,px*.92,pz*.92,b,c0+.05,q,seg=14 if m.cine else 9,cap=None,base=True,entasis=0)
        with m.push(T(0,b+1.25,r*.92+.25)): mask(m,.36)
        n=18; rr=r+.10; m.lathe(PF,[(rr+.03,c0-.06),(rr+.10,c0-.02),(rr+.10,c0+.05),(rr,c0+.10),(rr-.05,c0+.5),(rr+.02,c0+1.0),(rr+.16,c0+1.36)],26)      # ring, bell and three rows of leaves
        for row,(h0,h1,off) in enumerate(((.08,.62,0),(.48,1.02,.5),(.88,1.42,0))):
            for i in range(n):
                with m.push(RY(2*pi*(i+off)/n),T(0,0,rr+.01+.03*row)): G=leaf(.17,c0+h0,c0+h1,.40,m.cine); m.grid(PF,G); m.grid(PF,G[:,::-1]-[0,0,.004],tint=.7)
        q=w*1.02; m.prism(PF,oct_(q,.76),c1-.16,c1+.02,bottom=True); m.prism(PF,oct_(q-.06,.76),c1,ysp,bottom=True)
        for y,o in((c1-.02,.16),(ysp-.20,.14)): P=[(p[0],y,p[1]) for p in oct_(q-.06,.76)]; m.sweep(PF,[(0,-.10),(o*.5,-.06),(o,.02),(o,.10),(o*.6,.16),(0,.19)],P,closed=True)
def mask(m,h):
    """a lion's face in relief, h high [P]"""
    if not m.near: return
    import sculpt as sc
    def f(P):
        b,s=sc.ball,sc.smin; A=np.c_[np.abs(P[:,0]),P[:,1:]]; d=b(P,(0,0,0),(.36,.44,.20)); a=np.arctan2(P[:,0],P[:,1]); d=d+.030*np.sin(a*11+5*np.hypot(P[:,0],P[:,1])*6)*np.clip((np.hypot(P[:,0],P[:,1])-.24)/.1,0,1); d=s(d,b(P,(0,.02,.12),(.23,.30,.17)),.05); d=s(d,b(P,(0,-.10,.27),(.12,.10,.10)),.05); d=s(d,b(P,(0,.06,.27),(.05,.16,.06)),.04); d=s(d,b(A,(.11,.13,.235),(.09,.035,.05)),.03); d=np.maximum(d,-b(A,(.105,.075,.285),(.045,.026,.04))); q,_=sc.cone(A,(0,-.17,.36),(.10,-.20,.28),.022,.018); d=np.maximum(d,-q); return s(d,b(A,(.27,.33,.06),(.08,.09,.06)),.03)
    with m.push(S(h/.88)): sc.nets(m,PF+'__fig',f,(-.45,-.52,-.05),(.45,.52,.45),.03 if m.cine else .06,.92)
def virtue_foil(x,y,k=1.):
    """six points and lobes in turn: a triangle that stands on its tip, with three round lobes between the corners [P]. About 1.9 m high inside"""
    A=shapely.affinity; g=unary_union([Polygon([(-.92,.62),(.92,.62),(0,-.98)]),circle(0,.56,.40,20),circle(-.47,-.13,.42,20),circle(.47,-.13,.42,20)]); return A.translate(A.scale(g,k,k,origin=(0,0)),x,y)
def oval(x,y,w,h,n=44):
    """the pointed egg of the shields"""
    t=np.linspace(0,2*pi,n,endpoint=False); return Polygon([(x+w/2*np.cos(a)*(1-.10*max(0,-np.sin(a))**2),y+h/2*np.sin(a)) for a in t])
def loggia(m):
    """Loggia della Signoria 1376-82 after the measured plates [P]: front 2.05+9.78+1.88+9.85+1.88+9.76+2.03 m, 15.2 m deep, three round arches to the square, a wider one to the east, walls to the west and south;
    Virtues in foils over the piers; statues and roof garden are later. Heights above the square: floor 1.4, springing 11.3, string 17.7, cornice 20.1, top 23.2"""
    import fort; L,D=37.23,15.2; u=np.array([36.0,-15.1])/np.hypot(36,15.1); mid=np.array([-33.4,-427.65])+.4*np.array([-.387,-.922]); A,B=mid-u*L/2,mid+u*L/2; A,B=P(*A),P(*B)      # the map's line is the edge of the cornice
    with m.push(wallframe(B,A,0)):    # seen from the square the left end is the east end
        yb=1.4; ysp=11.3; yf=17.7; yc=20.1; yp=21.5; yt=23.2; th=1.7; wl=2.05; op=[(2.05,11.83),(13.71,23.56),(25.44,35.20)]; xs=[(a+b)/2 for a,b in op]; r=4.9; ps=[1.02,12.77,24.50,36.22]; vx=[1.85,12.77,24.50,L-1.85]; zc=-1.02; bay=11.73
        rb=dict(ch=(.28,.46),bl=(.4,1.1),proud=(.006,.035),bevel=.02)
        for k,x in enumerate(ps): big_pier(m,x,zc,yb,ysp,sides=('frl','frl','frl','fl')[k],w=(.96,.90,.90,.96)[k])
        big_pier(m,1.02,-D+1.02,yb,ysp,sides='lf',w=.96); fy=16.25
        def arcade(L_,cs,r,vx):
            """wall over the arches: stepped mouldings, a broad ring of wedge stones, inside face"""
            ar=[round_arch(x,ysp-.02,2*r,r+.02,40 if m.cine else 26 if m.near else 12) for x in cs]; f=sbox(0,ysp,L_,yp).difference(unary_union(ar)); R1=.64; R2=1.28; hole=[circle(x,ysp,r+R2+.02,48).intersection(sbox(-99,ysp,99,99)) for x in cs]
            wall(m,PF,f,[]); blocks(m,PF,f,hole+[sbox(-9,yf-.15,99,yp)]+[virtue_foil(q,fy).buffer(.19,join_style=2) for q in vx],seed=int(L_),**rb); m.poly(PF,sbox(0,ysp,L_,yp-.6).difference(unary_union(ar)),-th,flip=True)
            for a in ar: open_reveal(m,PF,a,-th,0)
            for k_,x in enumerate(cs):
                # a roll between two cants, each standing further out than the one inside it, then the wedge ring [P, profile A]
                pr=[(0,0),(.005,.05),(.03,.07)]+[(.13-.095*np.cos(t),.07+.10*np.sin(t)) for t in np.linspace(0,pi,9 if m.cine else 6)]+[(.24,.10),(.27,.12)]+[(.385-.11*np.cos(t),.13+.115*np.sin(t)) for t in np.linspace(0,pi,9 if m.cine else 6)]+[(.52,.15),(.55,.17),(R1,.19),(R1,0)]
                pr=np.array(pr); t=np.linspace(0,pi,97 if m.cine else 49 if m.near else 13); rr=r+pr[:,0]; m.grid(PF,np.stack([x-rr[:,None]*np.cos(t),ysp+rr[:,None]*np.sin(t),np.repeat(pr[:,1:2],len(t),1)],2))
                if m.near:
                    rng=np.random.default_rng(400+k_); n=int(round(pi*(r+R1)/.42)); q=np.cumsum(rng.uniform(.8,1.25,n+1)); q=(q-q[0])/(q[-1]-q[0])*pi; lim=[(c+x)/2 for c in cs if c!=x]; clip=unary_union([virtue_foil(v,fy).buffer(.2,join_style=2) for v in vx]); edge=sbox(max([v for v in lim if v<x]+[.0])+.004,0,min([v for v in lim if v>x]+[L_])-.004,yf-.16)
                    for a,b in zip(q[:-1],q[1:]):
                        g=Polygon([(x+k*np.cos(t_),ysp+k*np.sin(t_)) for k,t_ in((r+R1+.004,a+.0012),(r+R2,a+.0012),(r+R2,b-.0012),(r+R1+.004,b-.0012))][::1]).intersection(edge).difference(clip)
                        if g.geom_type=='Polygon' and g.area>.03: m.extrude(PF,g,0,rng.uniform(.035,.065),smooth=False,tint=quarry(rng,.25) if m.cine else rng.uniform(.9,1.08))
        arcade(L,xs,r,vx)
        with m.push(wallframe((0,-D),(0,0),0)): arcade(D,[D/2],5.52,(1.85,D-1.85))
        # west and south: solid walls
        with m.push(wallframe((L,0),(L,-D),0)): g=sbox(0,-1,D,yp); ops=[dict(g=rect(D*.3,9.5,.8,1.3),depth=.5)]; putlogs(np.random.default_rng(5),D,2.4,17.0,ops,pitch=2.9,row=2.2,keep=.8) if m.near else None; wall(m,PF,g,ops); blocks(m,PF,sbox(0,0,D,yf-.15),[o['g'].buffer(.03) for o in ops],seed=71,ch=(.24,.42),bl=(.3,.95),proud=(.01,.05),bevel=.025)
        with m.push(wallframe((L,-D),(0,-D),0)): ops=[dict(g=rect(x,7.4,.9,1.4),depth=.5) for x in(8,20,31)]; putlogs(np.random.default_rng(6),L,2.4,19,ops,pitch=3.1,row=2.2,keep=.8) if m.near else None; wall(m,'stone_rubble',sbox(0,-1,L,yc+1.5),ops); blocks(m,'stone_rubble',sbox(0,0,L,yc+1.5),[o['g'].buffer(.03) for o in ops],seed=72,ch=(.17,.32),bl=(.26,.8),proud=(.005,.035),bevel=.014,film=((.13,.28),(.18,.6)))
        zb=-D+1.15; xw=L-1.15; rs_=dict(ch=(.42,.46),bl=(.8,1.2),proud=(.002,.012),bevel=.008)      # inside: smooth stone up to a string with lions' masks, plaster over it, three seats in steps all along [P]
        for a,b in(((xw,0.),(xw,zb)),((0.,zb),(xw,zb))):
            a_,b_=(b,a) if a[0]==xw and a[1]==0. else (a,b); l=float(np.hypot(b[0]-a[0],b[1]-a[1]))
            with m.push(wallframe(a_,b_,0)):
                h3=yb+1.05; ht=h3+1.75; door=[dict(g=rect(L*.16,h3-.02,1.2,2.3),depth=.3,back='wood_dark',leaves=True,frame=(PF,.18,.05))] if l>20 and False else []
                wall(m,'wall_plaster_cream',sbox(0,ht,l,ysp+r+1.2),[]); m.poly(PF,sbox(0,yb,l,ht+.1),.02); blocks(m,PF,sbox(0,h3+.1,l,ht-.02),[],z=.02,seed=int(l),**rs_); m.sweep(PF,[(.02,-.24),(.06,-.20),(.06,-.04),(.10,.0),(.18,.10),(.24,.16),(.24,.24),(.05,.34),(.02,.34)],[(0,ht,0),(l,ht,0)])
                if m.near:
                    for k in range(int(l/.62)):
                        with m.push(T(.4+k*.62,ht-.34,.03)): mask(m,.22) if m.cine and k%2==0 else None
                for k,(d0,h_) in enumerate(((1.62,.35),(1.08,.70),(.56,1.05))): m.box(PF,0,yb-.02,0,l,yb+h_-.09,d0-.05,skip='kb'); m.box(PF,0,yb+h_-.09,0,l,yb+h_,d0,skip='k')
        m.quad(PF,(L-1.15,-1,-.03),(L,-1,-.03),(L,ysp+.1,-.03),(L-1.15,ysp+.1,-.03)); m.quad(PF,(.03,-1,-D),(.03,-1,zb),(.03,ysp+.1,zb),(.03,ysp+.1,-D))
        # floor: steps in the middle bay only between two blocks; a low wall with a seat at its foot closes the edge in the others and on the east [P]
        m.quad('paving_flag',(0,yb,0),(L,yb,0),(L,yb,-D),(0,yb,-D)); xa,xb=14.35,23.0
        for a,b in((-.34,xa),(xb,L+.1)): m.box(ST,a,-1,0,b,yb-.16,.26,skip='kb'); m.box(ST,a-.05,yb-.16,0,b+(.05 if b<L else 0),yb+.006,.36,skip='k'); m.box(ST,a-.3,-1,.2,b,.46,.74,skip='kb'); m.box(ST,a-.34,.38,.2,b,.48,.80,skip='kb')
        m.box(ST,-.26,-1,-D,0,yb-.16,.0,skip='b'); m.box(ST,-.36,yb-.16,-D,0,yb+.006,.36,skip='b'); m.box(ST,-.74,-1,-D,-.2,.46,.74,skip='b'); m.box(ST,-.80,.38,-D,-.2,.48,.80,skip='b')
        for x in(xa,xb): m.box(ST,x-.55,-1,-.3,x+.55,yb-.13,1.75,skip='b'); m.box(ST,x-.60,yb-.13,-.3,x+.60,yb+.008,1.80,skip='')
        m.box(ST,xa,-1,-.5,xb,yb-.003,0,skip='kb'); n=7; [m.box(ST,xa,-1,-.2+i*.28,xb,yb-yb/(n+1)*(i+1),.0+(i+1)*.28,skip='kb') for i in range(n-1)]
        # vaults with square ribs on leaf consoles, iron ties
        n=10 if m.cine else 7 if m.near else 3; zf=-th+.1; Dz=(zf-zb)/2; zm=(zf+zb)/2; U=np.linspace(-1,1,n*2+1); X,Z=np.meshgrid(U,U); rv=5.95; hgt=lambda X,Z: ysp+rv*np.maximum(np.sqrt(np.maximum(0,1-X*X)),np.sqrt(np.maximum(0,1-Z*Z)))
        for x in xs:
            Y=hgt(X,Z); m.grid('wall_plaster_cream',np.stack([x+X*bay/2,Y,zm-Z*Dz],2),flip=True)
            if m.near:
                t=np.linspace(-1,1,25)
                for s in(-1,1): m.tube(PF,np.c_[x+t*bay/2,ysp+rv*np.sqrt(np.maximum(0,1-t*t))-.16,zm-s*t*Dz],.17,4)
        if m.near:
            for x in ps:
                with m.push(T(min(max(x,.9),xw-.6),0,zb)):
                    for h0,h1,o in((.0,.55,.10),(.4,1.0,.22)): [(lambda G:(m.grid(PF,G),m.grid(PF,G[:,::-1]-[0,0,.004],tint=.7)))(leaf(.17,ysp-1.2+h0,ysp-1.2+h1,.45,m.cine)+[dx,0,o]) for dx in(-.3,0,.3)]
                    m.box(PF,-.5,ysp-.2,0,.5,ysp+.05,.62); m.add(PF,[(-.42,ysp-.2,0),(.42,ysp-.2,0),(.42,ysp-.2,.5),(-.42,ysp-.2,.5),(0,ysp-1.5,0)],[[3,4,2],[0,4,3],[2,4,1]])
            for a,b in op: m.tube('iron',[(a,ysp+.35,zc),(b,ysp+.35,zc)],.045,6)
            m.tube('iron',[(1.02,ysp+.35,-2.0),(1.02,ysp+.35,-D+2.0)],.045,6)
            for x in ps[1:3]: m.tube('iron',[(x,ysp+.35,zc-.9),(x,ysp+.35,zb)],.045,6)
            def foil_(x,nm,mir=False):      # a seated Virtue on blue glazed ground with gold stars, in a toothed frame
                g=virtue_foil(x,fy); f0=g.buffer(.19,join_style=2); m.extrude(WM,f0.difference(g.buffer(.10,join_style=2)),0,.20,smooth=False,tint=.9); m.extrude(WM,g.buffer(.10,join_style=2).difference(g),0,.12,smooth=False,tint=.82)
                bd=shapely.geometry.polygon.orient(g.buffer(.055,join_style=2)).exterior; n=int(bd.length/.20); [m.extrude(WM,Polygon([(p.x+dx*.05-dy*.045,p.y+dy*.05+dx*.045),(p.x-dx*.05-dy*.045,p.y-dy*.05+dx*.045),(p.x-dx*.05+dy*.045,p.y-dy*.05-dx*.045),(p.x+dx*.05+dy*.045,p.y+dy*.05-dx*.045)]),.11,.165,smooth=False) for p,(dx,dy) in((bd.interpolate(k*bd.length/n),(lambda q0,q1:((q1.x-q0.x)/max(1e-6,np.hypot(q1.x-q0.x,q1.y-q0.y)),(q1.y-q0.y)/max(1e-6,np.hypot(q1.x-q0.x,q1.y-q0.y))))(bd.interpolate(k*bd.length/n-.02),bd.interpolate(k*bd.length/n+.02))) for k in range(1,n))]
                m.poly('majolica',g,.03,tint=(.16,.26,.52)); rng=np.random.default_rng(int(x*9)); 
                for k in range(26):
                    a,b=rng.uniform(-.8,.8),rng.uniform(-.55,.85); q=circle(x+a,fy+b,.022,5)
                    if g.contains(q): m.poly('gold',q,.034)
                carved_figure(m,nm,x,fy-.62,.16,1.62,WM,flat=.62,mir=mir) or statue(m,x,fy-.65,.1,1.45,WM,int(x),seated=True)
                m.box(WM,x-.34,fy-.72,.02,x+.34,fy-.60,.40)
            for x,nm in zip(vx,('fortitude','temperance','justice','prudence')): foil_(x,nm)
            with m.push(wallframe((0,-D),(0,0),0)):
                foil_(1.85,'hope_seated'); foil_(D-1.85,'faith_seated')
                x=D/2; y=yf+.16; g=rect(x,y,1.55,1.62)      # Charity under a little canopy over the crown of the east arch [P]
                m.extrude(WM,rect(x,y-.02,2.1,1.86).difference(g),0,.16,smooth=False,tint=.92); m.poly('majolica',g,.03,tint=(.16,.26,.52)); cap=g.intersection(sbox(-9,y+1.22,99,99)).difference(unary_union([round_arch(x+k*.39,y+1.0,.36,.48,8) for k in(-1,0,1)]+[rect(x,y+1.0,1.5,.24)])); m.extrude(WM,cap,.05,.14,smooth=False); [column(m,WM,x+k*.70,.10,y+.02,y+1.22,.05,seg=8,cap='cushion') for k in(-1,1)]; carved_figure(m,'madonna_rosa',x,y+.02,.14,1.75,WM,flat=.55)
        per=[(0,-D),(0,0),(L,0),(L,-D)]; ln=[D,L,D]
        for i in range(3):      # frieze between two strings; seven egg-shaped shields hung from lions' heads, over every pier and crown [P]
            a,b=per[i],per[i+1]
            with m.push(wallframe(a,b,0)):
                m.sweep(PF,[(0,-.16),(.08,-.10),(.16,-.02),(.16,.08),(0,.19)],[(0,yf,0),(ln[i],yf,0)]); m.sweep(PF,[(0,-.10),(.07,-.06),(.11,.04),(.11,.12),(0,.14)],[(0,yc-.18,0),(ln[i],yc-.18,0)]); blocks(m,PF,sbox(0,yf+.2,ln[i],yc-.28),[],seed=77+i,ch=(.30,.36),bl=(.6,1.2),proud=(.004,.02),bevel=.012)
                if m.near: [m.box(PF,k*.155+.02,yc-.28,0,k*.155+.10,yc-.20,.09) for k in range(int(ln[i]/.155))]
                if m.near and i<2:
                    X_=sorted([vx[0],ps[1],ps[2],vx[3]]+xs) if i==1 else [1.85,D-1.85]; O=oval(0,0,1.02,1.66); cy=yf+1.06; AF=shapely.affinity
                    for k,x in enumerate(X_):
                        c,Q=fort.arms([5,0,7,3,8,6,4][k] if i==1 else (0,7)[k]); pl=lambda q:AF.translate(AF.scale(q,1.02,1.22,origin=(0,0)),x,cy); o_=AF.translate(O,x,cy); m.extrude(PF,o_,0,.07,smooth=False,tint=.95)
                        t=np.linspace(0,2*pi,41); G=[]; [G.append(np.c_[x+.51*k2*np.cos(t)*(1-.10*np.maximum(0,-np.sin(t))**2),cy+.83*k2*np.sin(t),np.full(41,.07+.10*(1-k2*k2))]) for k2 in(1.,.8,.55,.28,.0001)]; m.grid('wall_plaster_white',np.array(G),tint=np.array(c)*.72+.10)
                        for j_,(s_,t_) in enumerate(Q): m.extrude('wall_plaster_white',pl(s_).intersection(o_.buffer(-.03)),.06,.185+.006*j_,smooth=False,tint=np.array(t_)*.72+.08)
                        with m.push(T(x,cy+.80,.10)): mask(m,.40)
                        [m.tube(PF,[(x+s_*.16,cy+.90,.10),(x+s_*.36,cy+.86,.10),(x+s_*.47,cy+.60,.08),(x+s_*.48,cy+.36,.06)],[.03,.045,.04,.02],6) for s_ in(-1,1)]
        o=.50; np_=[int(round(D/1.24)),30,int(round(D/1.24))]; fort.machicoulis(m,PF,per,yc,yc+.82,yp,o,np_,bw=.20,arch='round',closed=False,seed=990,foot=.05,slab=.10); E=[(-o,-D),(-o,o),(L+o,o),(L+o,-D)]
        for i in range(3):      # parapet of square panels, a pierced four-lobed flower in each [P]
            a,b=np.array(E[i],float),np.array(E[i+1],float); l=np.hypot(*(b-a)); y0=yp+.27
            with m.push(wallframe(a,b,0)):
                m.sweep(PF,[(0,0),(.05,.02),(.12,.12),(.14,.20),(.14,.27),(0,.27)],[(0,yp,0),(l,yp,0)]); k=np_[i]; p=l/k; f=sbox(0,y0,l,yt-.16); H=unary_union([foil((q+.5)*p,y0+.58,.37,4,pi/4,8) for q in range(k)])
                if m.near:
                    m.extrude(PF,f.difference(H),-.18,0,back=True,smooth=False,tint=1.04); [m.reveal(PF,h.exterior.coords,-.18,0) for h in H.geoms]
                    for q in range(k): c=rect((q+.5)*p,y0+.07,1.02,1.02); m.extrude(PF,c.difference(c.buffer(-.055,join_style=2)),0,.05,smooth=False); m.reveal(PF,c.buffer(-.055,join_style=2).exterior.coords,0,.05); c=c.buffer(-.14,join_style=2); m.extrude(PF,c.difference(c.buffer(-.035,join_style=2)),0,.03,smooth=False); m.extrude(PF,circle((q+.5)*p,y0+.58,.075,10),-.16,0,back=True)
                else: m.box(PF,0,y0,-.18,l,yt-.16,0)
                m.sweep(PF,[(0,-.05),(.05,-.02),(.10,.06),(.10,.16),(-.26,.16),(-.26,0),(-.18,0)],[(0,yt-.16,0),(l,yt-.16,0)])
        m.quad(PF,(-o,yp+.02,o),(L+o,yp+.02,o),(L+o,yp+.02,-D),(-o,yp+.02,-D)); fort.skel_roof(m,[(.3,-D-.5),(.3,-.3),(L-.3,-.3),(L-.3,-D-.5)],None,yp+.05,.16)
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
    loggia(m); a,b=P(-51.1,-419.6),P(-58.9,-415.95)      # the narrow house between the loggia and its neighbour: the map's outline reaches 3 m into the platform, so it is built here
    with m.push(wallframe(a,b,0)): house(m,float(np.hypot(*(np.array(b)-a))),15.4,17.3,8071,roof='gable',shop=True,jetty=False)
def build_quarter(m): pier_scheraggio(m); houses(m)
if __name__=='__main__':
    for f in(build,build_loggia,build_quarter): m=Mesh(0); f(m); D=merged(m); print(f.__name__,sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
