"""The two churches of Brunelleschi with their convents, in any plan (docs/LANDMARK_REVIEW.md 7 and 15). Church frame: x from the middle of the front to the choir, z to the right of it, y up"""
from lib import *
from arch import *
from convent import *
from duomo import WM,GM,PM
CR='wall_plaster_cream'
def offset(P,d):
    """corners of a ring moved outward by d; P runs with the outside on its right"""
    P=np.asarray(P,float); n=len(P); o=[]
    for i in range(n):
        e=P[i]-P[i-1]; f=P[(i+1)%n]-P[i]; a=np.array([-e[1],e[0]])/np.hypot(*e); b=np.array([-f[1],f[0]])/np.hypot(*f); o.append(P[i]+(a+b)/(1+a@b)*d)
    return o
def walls(m,P,y0,H,ops,mat,skip=(),cor=None,stone=None,quoin=None,tint=None,rough=None,below=1.5):
    """walls round a plan, outside on the right. ops(i, L) -> openings; skip: sides left out"""
    n=len(P)
    for i in range(n):
        if i in skip: continue
        a,b=np.asarray(P[i],float),np.asarray(P[(i+1)%n],float); L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            o=ops(i,L) or []; wall(m,mat,sbox(0,y0-below,L,H),o,tint=tint)
            if rough and m.near: blocks(m,mat,sbox(0,max(0,y0),L,H-.1),[q['g'].buffer(.03 if q.get('hole') else .22) for q in o],seed=rough+i,ch=(.16,.32),bl=(.26,.85),proud=(.005,.035),bevel=.014,film=((.13,.28),(.18,.6)))
            if cor and m.near: m.sweep(stone or ST,cor,[(0,H,0),(L,H,0)])
COR=[(0,-.55),(.06,-.5),(.06,-.34),(.14,-.3),(.2,-.18),(.42,-.1),(.46,0),(0,0)]
def tall(x,y,w,h,st=ST): return dict(g=round_arch(x,y,w,h,18),depth=.55,frame=(st,.30,.07))
def cross_plan(L,x1,x2,a,t): return [(0,a),(x1,a),(x1,t),(x2,t),(x2,a),(L,a),(L,-a),(x2,-a),(x2,-t),(x1,-t),(x1,-a),(0,-a)]
def lean_ring(m,Pin,Pout,yi,yo,skip=(),over=.75):
    """low roofs between an inner and an outer plan with the same number of corners"""
    n=len(Pin); O=offset(Pout,over); k=(yi-yo)/max(.1,np.hypot(*(np.asarray(Pout[0])-np.asarray(Pin[0]))))
    for i in range(n):
        if i in skip: continue
        j=(i+1)%n; d=.28; slope(m,[(O[i][0],yo-d,O[i][1]),(O[j][0],yo-d,O[j][1]),(Pin[j][0],yi,Pin[j][1]),(Pin[i][0],yi,Pin[i][1])])
        f=np.cross(np.r_[np.asarray(Pout[i])-Pin[i],0],np.r_[np.asarray(Pout[j])-Pout[i],0])[2]
        if m.near: m.box(ST,0,0,0,0,0,0) if False else None
def pediment(m,w,H,rise,mat=CR,st=ST,eye=.42,over=.75,back=.0):
    """low gable over an end wall, with its moulded edges and a small round window; x across, z=0 the wall"""
    g=Polygon([(-w/2,H),(w/2,H),(0,H+rise)]); wall(m,mat,g,[dict(g=circle(0,H+rise*.42,eye,20),depth=.4,frame=(st,.16,.06),open_bottom=False)] if eye else [])
    if m.near:
        for s in(1,-1): m.sweep(st,[(0,-.42),(.08,-.36),(.12,-.2),(.34,-.1),(.38,0),(0,0)],[(-s*(w/2+over) if s>0 else 0,H-over*rise/(w/2) if s>0 else H+rise,0),(0 if s>0 else w/2+over,H+rise if s>0 else H-over*rise/(w/2),0)])
def santo_spirito(m):
    """Brunelleschi, begun 1444, dome closed 1481, front plain. The front stands on its square in the SOUTH-WEST, dome and choir in the north-east; aisles run round arms and choir [M]. The sacristy of 1489-96 and the tower, begun 1503 and still a stump in scaffolding, on the left flank; old refectory with pointed windows left of the front [P]"""
    U=68.5; a=7.6; t=20.8; E=89.0; H=24.0; rs=3.3; b=16.0; O=29.6; Ha=13.2; yi=16.6
    # aisle and chapel wall all round, smooth pale plaster, a tall window to each chapel [E: kind of window]
    Pi=cross_plan(E,U-a,U+a,a,t); Po=cross_plan(98.0,U-17,U+17,b,O)
    def lo(i,L):
        if i==11: return []
        n=max(1,int(round(L/6.05))); o=[tall((k+.5)*L/n,5.6,1.15,4.6) for k in range(n)]
        if i==1 or i==9: o=[q for q in o]
        if i in(4,6) : pass
        if i==5: o[len(o)//2]=dict(g=circle(L/2,8.2,1.0,24),depth=.5,frame=(ST,.28,.07),open_bottom=False)
        return o
    walls(m,Po,0,Ha,lo,CR,skip=(11,),cor=COR)
    def up(i,L):
        n={0:9,10:9,1:2,3:2,7:2,9:2,2:2,8:2,4:2,6:2,5:2}.get(i); return [tall((k+.5)*L/n,16.9,1.2,4.9) for k in range(n)] if n else []
    walls(m,Pi,yi-.5,H,up,CR,skip=(11,),cor=COR,below=0); lean_ring(m,Pi,Po,yi,Ha,skip=(11,))
    # high roofs: nave, arms, choir, with low pediments at the three ends
    c=m.near
    gable(m,0,U-a+.1,-a,a,H,rs,.75,ends=None); gable(m,U+a-.1,E,-a,a,H,rs,.75,ends=None)
    with m.push(T(U,0,0),RY(pi/2)): gable(m,a-.1,t,-a,a,H,rs,.75,ends=None); gable(m,-t,-a+.1,-a,a,H,rs,.75,ends=None)
    for x,z,r in((E,0,pi/2),(U,t,0),(U,-t,pi)):
        with m.push(T(x,0,z),RY(r)): pediment(m,2*a,H,rs)
    # square foot of the dome with its own low roof, drum with twelve round windows, round dome under flat tiles, fluted lantern [P]
    with m.push(T(U,0,0)):
        q=a+.15; walls(m,[(-q,q),(q,q),(q,-q),(-q,-q)],H,28.4,lambda i,L:[dict(g=rect(L/2,26.2,.7,1.0),depth=.4,frame=(ST,.14,.04))] if i%2==0 else [],CR,cor=COR,below=1.)
        R0=7.35; rr=8.55
        for i in range(4):
            A=[(-q-.6,q+.6),(q+.6,q+.6),(q+.6,-q-.6),(-q-.6,-q-.6)]; p,w=A[i],A[(i+1)%4]; B=[(x*.62,z*.62) for x,z in A]; slope(m,[(p[0],28.25,p[1]),(w[0],28.25,w[1]),(B[(i+1)%4][0],29.5,B[(i+1)%4][1]),(B[i][0],29.5,B[i][1])])
        n=48 if c else 16; y0,y1=28.6,32.2; N=12
        g0=[(R0*np.sin(x),R0*np.cos(x)) for x in np.linspace(0,2*pi,N,endpoint=False)+pi/N]
        m.lathe(CR,[(R0+.10,y0),(R0+.10,y0+.3),(R0,y0+.34),(R0,y1-.35)],n); m.lathe(ST,[(R0,y1-.42),(R0+.1,y1-.36),(R0+.14,y1-.2),(R0+.42,y1-.06),(R0+.45,y1+.04),(R0-.4,y1+.1)],n)
        for k in range(N):
            with m.push(RY((k+.5)*2*pi/N),T(0,0,R0+.0)):
                y=y0+1.75; r=.62
                if c: m.lathe_=None; m.extrude(ST,circle(0,y,r+.16,24).difference(circle(0,y,r,24)),-.25,.10); m.poly(GD,circle(0,y,r+.02,24),.028)
                else: m.poly(GD,circle(0,y,r,10),.05)
        # dome: a little steeper than a half ball, tiles in rings
        nr=26 if m.cine else 18 if c else 7; th=np.linspace(0,np.arccos(1.25/(R0+.45)),nr); Rd=R0+.42; Hd=6.9/np.sin(th[-1]); prof=[(Rd*np.cos(x),y1+.06+Hd*np.sin(x)) for x in th]
        if m.cine:
            nn=64
            m.lathe('roof_embrice',[(x-.03,y) for x,y in prof],64,smooth=True); rng=np.random.default_rng(4); ys=np.linspace(0,1,48); X=np.interp(ys,np.linspace(0,1,nr),[p[0] for p in prof]); Y=np.interp(ys,np.linspace(0,1,nr),[p[1] for p in prof])
            for i in range(47):
                k=max(10,int(2*pi*X[i]/.46)); j0=rng.uniform(0,1)
                for j in range(k):
                    u0,u1=(j+j0)*2*pi/k+.004,(j+1+j0)*2*pi/k-.004; l=.022+rng.uniform(0,.014); tn=rng.uniform(.80,1.12)*np.array([1,rng.uniform(.95,1.02),rng.uniform(.9,1.02)]); q=lambda u,r,y:(r*np.sin(u),y,r*np.cos(u)); A,B=q(u0,X[i]+l,Y[i]-.05),q(u1,X[i]+l,Y[i]-.05); C,D=q(u1,X[i+1]+.008,Y[i+1]),q(u0,X[i+1]+.008,Y[i+1]); m.quad('roof_embrice',A,B,C,D,tint=tn); m.quad('roof_embrice',q(u0,X[i]-.01,Y[i]-.05),q(u1,X[i]-.01,Y[i]-.05),B,A,tint=tn*.7)
        else: m.lathe('roof_embrice',prof,n)
        y=prof[-1][1]
        m.lathe(ST,[(1.75,y-.5),(1.75,y+.1),(1.45,y+.22),(1.45,y+.5)],16); m.lathe(WM,[(.72,y+.4),(.72,y+4.6)],12); N=8
        for k in range(N):
            with m.push(RY(k*2*pi/N)):
                with m.push(RY(0)): m.poly(WM,Polygon([(0,0)]*3),0) if False else None
                g=Polygon([(.5,y+.45),(1.5,y+.45),(1.44,y+1.0),(1.12,y+1.7),(1.02,y+2.6),(1.02,y+4.6),(.5,y+4.6)]); m.extrude(WM,g,-.13,.13,back=True,smooth=False)
            with m.push(RY((k+.5)*2*pi/N),T(0,0,.73)): m.poly(GD,round_arch(0,y+1.3,.34,2.9,8),.01)
        m.lathe(ST,[(1.05,y+4.55),(1.15,y+4.7),(1.5,y+4.85),(1.55,y+5.05),(1.1,y+5.1)],16); m.lathe('roof_lead',[(1.45,y+5.05),(.75,y+5.5),(.36,y+6.4),(.12,y+7.6),(.10,y+7.8)],16); m.lathe('gold',[(0,y+7.7),(.28,y+7.85),(.36,y+8.1),(.28,y+8.35),(0,y+8.5)],14); m.tube('gold',[(0,y+8.4,0),(0,y+9.5,0)],.035,6); m.tube('gold',[(-.28,y+9.1,0),(.28,y+9.1,0)],.03,6)
    # the front: plain gable over the nave and two sloping shoulders, pale plaster, three doors and the round window [E; the curled top is of 1758]
    with m.push(RY(-pi/2)):
        g=Polygon([(-b,-1.5),(b,-1.5),(b,Ha+.1),(a+.6,yi+.9),(a+.6,H),(0,H+rs+.75),(-a-.6,H),(-a-.6,yi+.9),(-b,Ha+.1)]); ops=[dict(g=rect(x,.9,w,h),depth=.6,back='wood_dark',leaves=True,frame=(ST,.36,.13)) for x,w,h in((0,3.3,6.6),(-10.2,2.0,4.4),(10.2,2.0,4.4))]+[dict(g=circle(0,18.2,1.9,40),depth=.8,frame=(ST,.5,.14),open_bottom=False)]
        with m.push(T(0,0,.35)):
            if c: rng=np.random.default_rng(12); putlogs(rng,2*b,2.6,22,ops,pitch=3.2,row=2.6,keep=.55) if False else None
            wall(m,CR,g,ops); m.poly(CR,g.intersection(sbox(-99,Ha-1,99,99)).difference(circle(0,18.2,2.0,40)),-.55,flip=True); m.reveal(CR,np.asarray(g.exterior.coords),-.55,0,outward=True,smooth=False)
            for x,w,h in((0,3.3,6.6),(-10.2,2.0,4.4),(10.2,2.0,4.4)): m.box(ST,x-w/2-.62,.9+h+.36,0,x+w/2+.62,.9+h+.74,.34); m.box(ST,x-w/2-.5,.9+h+.74,0,x+w/2+.5,.9+h+.84,.26)
            for p,q in(((-b-.1,Ha+.1),(-a-.6,yi+.9)),((a+.6,yi+.9),(b+.1,Ha+.1)),((-a-.9,H-.1),(0,H+rs+.75)),((0,H+rs+.75),(a+.9,H-.1))): m.sweep(ST,[(-.6,-.12),(.10,-.12),(.26,0),(.26,.12),(-.6,.12)],[(p[0],p[1],0),(q[0],q[1],0)])
        for k in range(5): m.box(ST,-b-1.2,-1.2,.3,b+1.2,.90-k*.18,1.3+k*.42,skip='kb')
    # sacristy of Giuliano da Sangallo and Cronaca: eight sides, two storeys, shell of brick tiles, lantern; its barrel vaulted passage beside it
    with m.push(T(38.2,0,-29.6)):
        P=[(7.05*np.sin(x),7.05*np.cos(x)) for x in np.arange(8)*pi/4+pi/8]
        walls(m,P,0,16.2,lambda i,L:[dict(g=rect(L/2,9.6,1.3,2.7),depth=.45,frame=(ST,.24,.08)),dict(g=circle(L/2,14.0,.55,18),depth=.4,frame=(ST,.16,.05),open_bottom=False)],CR,cor=COR)
        A=[(x*1.10,z*1.10) for x,z in P]; B=[(x*.14,z*.14) for x,z in P]
        for i in range(8): j=(i+1)%8; slope(m,[(A[i][0],16.05,A[i][1]),(A[j][0],16.05,A[j][1]),(B[j][0],20.9,B[j][1]),(B[i][0],20.9,B[i][1])]); ridge_tiles(m,(A[i][0],16.05,A[i][1]),(B[i][0],20.9,B[i][1]),r=.12)
        m.lathe(WM,[(1.15,20.7),(1.15,21.0),(.8,21.05),(.8,23.0),(1.05,23.1),(1.05,23.35),(.1,24.9)],8,smooth=False); [(m.push(RY(k*pi/4+pi/8),T(0,0,.745)),m.poly(GD,round_arch(0,21.3,.3,1.4,8),.02),m.pop()) for k in range(8)]; m.lathe('gold',[(0,24.8),(.2,25.0),(0,25.25)],8)
    # bell tower of 1503: first stage in cut stone, unfinished teeth, scaffolding of poles lashed together, hoist [E: height]
    with m.push(T(48.4,0,-40.5)):
        w=4.5; P=[(-w,w),(w,w),(w,-w),(-w,-w)]; rng=np.random.default_rng(77)
        def tw(i,L): return [dict(g=round_arch(L/2,2.2,2.2,5.4,16),depth=.9,frame=(ST,.3,.08))]
        walls(m,P,0,8.6,tw,PF,cor=[(0,-.4),(.12,-.32),(.2,-.1),(.4,-.02),(.42,.1),(0,.16)])
        for i in range(4):
            a_,b_=np.array(P[i],float),np.array(P[(i+1)%4],float); hs=[10.2,10.9,9.9,11.3]
            with m.push(wallframe(a_,b_,0)):
                if c: blocks(m,PF,sbox(0,0,9,8.1),[round_arch(4.5,2.2,2.2,5.4,16).buffer(.32)],seed=180+i,ch=(.36,.5),bl=(.6,1.4),proud=(.01,.03),bevel=.015)
                xs=[0,1.2,2.9,4.1,5.5,6.8,8.1,9]; ys=[hs[i]+rng.choice((-.45,0,.45)) for _ in xs[:-1]]
                for k in range(7): m.box(PF,xs[k],8.5,-1.1,xs[k+1],ys[k],0,skip='b')
        m.quad(PF,(-w,8.55,w),(w,8.55,w),(w,8.55,-w),(-w,8.55,-w))
        for s1 in(-1,1):
            for s2 in(-1,1):
                for k,(dx,dz) in enumerate(((1,0),(0,1),(.33,1),(1,.33))): X,Z=s1*(w+1.15)*dx if dx==1 else s1*w*dx,s2*(w+1.15)*dz if dz==1 else s2*w*dz; X=s1*(w+1.15) if dx==1 else s1*(w*.95 if dx==0 else w*.33); Z=s2*(w+1.15) if dz==1 else s2*(w*.95 if dz==0 else w*.33); m.tube('wood_dark',[(X,-.5,Z),(X+rng.normal(0,.08),7,Z+rng.normal(0,.08)),(X+rng.normal(0,.15),13.4+rng.uniform(0,1.6),Z)],.075,7)
        for y in(2.6,4.9,7.2,9.5,11.8):
            for s in(-1,1):
                o=w+1.15; m.tube('wood_dark',[(-o-.7,y+rng.normal(0,.05),s*(o-.1)),(o+.7,y+rng.normal(0,.05),s*(o-.1))],.06,6); m.tube('wood_dark',[(s*(o-.1),y+.1,-o-.6),(s*(o-.1),y+.1,o+.6)],.06,6)
                for q in range(5):
                    if rng.random()<.75: m.box('wood_shutter_brown',-o+rng.uniform(-.2,.2),y+.12,s*(w+.25+q*.19)-.085,o+rng.uniform(-.3,.3),y+.16,s*(w+.25+q*.19)+.085,tint=rng.uniform(.9,1.5)); m.box('wood_shutter_brown',s*(w+.25+q*.19)-.085,y+.2,-o+rng.uniform(-.2,.2),s*(w+.25+q*.19)+.085,y+.24,o+rng.uniform(-.3,.3),tint=rng.uniform(.9,1.5))
        m.tube('wood_dark',[(0,10.5,0),(.2,16.2,0)],.13,8); m.tube('wood_dark',[(-1.2,15.4,0),(6.2,16.6,0)],.10,8); m.tube('rope_hemp' if False else 'wood_dark',[(6.0,16.5,0),(6.0,4.0,0)],.018,5); m.box(PF,5.6,3.3,-.35,6.4,3.95,.35)
    # refectory of the 14th century: long gabled hall in bare stone with tall pointed windows to the garden [P]
    with m.push(T(-14.3,0,-40.4)):      # its length runs across the axis of the church
        W,Lr,Hr=11.8,34.8,11.5; P=[(-W/2,Lr/2),(W/2,Lr/2),(W/2,-Lr/2),(-W/2,-Lr/2)]; PT=lambda x,y,w,h: bifora(m,x,y,w,h,ST,depth=.6,oculus='trefoil') if m.near else dict(g=pointed(x,y,w,h),depth=.6)
        gb=lambda L: Polygon([(0,-1.5),(L,-1.5),(L,Hr),(L/2,Hr+3.0),(0,Hr)])
        for i in range(4):
            a_,b_=np.array(P[i],float),np.array(P[(i+1)%4],float); L=np.hypot(*(b_-a_)); e=i%2==0
            with m.push(wallframe(a_,b_,0)):
                ops=[PT(L*.27,3.4,1.5,5.4),PT(L*.73,3.4,1.5,5.4),dict(g=circle(L/2,11.2,.9,24),depth=.5,frame=(ST,.2,.05),open_bottom=False),dict(g=pointed(L/2,0,2.0,3.3),depth=.5,back='wood_dark',leaves=True,frame=(ST,.28,.07))] if e and i==0 else [dict(g=circle(L/2,11.2,.9,24),depth=.5,frame=(ST,.2,.05),open_bottom=False)] if e else [PT((k+.5)*L/5,4.2,1.5,5.0) for k in range(5)] if i==3 else []
                g=gb(L) if e else sbox(0,-1.5,L,Hr); rng=np.random.default_rng(i+9); putlogs(rng,L,2.2,Hr-.5,ops,pitch=2.7,row=2.0,keep=.7) if c else None; wall(m,'stone_rubble',g,ops)
                blocks(m,'stone_rubble',g.intersection(sbox(0,0,L,99)).buffer(-.02),[q['g'].buffer(.03 if q.get('hole') else .25) for q in ops],seed=210+i,ch=(.16,.30),bl=(.25,.8),proud=(.005,.04),bevel=.014,film=((.13,.27),(.18,.55)))
        with m.push(RY(pi/2)): gable(m,-Lr/2,Lr/2,-W/2,W/2,Hr,3.0,.7,ends=None)
    # convent: two arcaded courts [M: places; E: form in 1505; the courts of today are of 1564 and about 1600], dormitory ranges between and round them
    c1=[(0,-51),(23.9,-51),(23.9,-26.4),(0,-26.4)]; c2=[(.2,-99),(24.2,-99),(24.2,-75.8),(.2,-75.8)]
    court(m,c1,4.2,4.5,3.5,None,'oct',seed=61,roof=True,outer=CR); court(m,c2,4.0,4.3,3.4,'beam','oct',seed=62)
    wings(m,[dict(a=(-16,-63.4),b=(43,-63.4),w=15.6,H=12.2,rise=3.2,rows=[(2.4,.8,1.2,4.1,'r'),(8.0,.85,1.5,3.6,'a')]),dict(a=(35.2,-59),b=(35.2,-116),w=13.0,H=10.6,rise=2.7,rows=[(2.4,.8,1.2,4.3,'r'),(7.0,.85,1.4,3.7,'a')]),dict(a=(-10.3,-71),b=(-10.3,-114),w=12.2,H=9.6,rise=2.6,rows=[(2.3,.8,1.1,4.6,'r'),(6.4,.8,1.3,4.0,'a')],doors=((8,2.2,3.4,2),)),dict(a=(-16,-108.6),b=(41,-108.6),w=10.8,H=11.2,rise=2.5,rows=[(2.3,.8,1.1,4.6,'r'),(7.2,.8,1.4,3.9,'a')]),
        dict(a=(28.0,-20.2),b=(28.0,-36.2),w=9.0,H=8.8,rise=1.6,rows=[(5.4,.8,1.3,3.9,'r')]),dict(a=(-7,-19.3),b=(-7,-22.6),w=14,H=8.4,rise=1.3,rows=[(5.0,.9,1.5,4.0,'r')],hip=(False,False),doors=((9.6,2.0,3.2,3),))],seed=63,cut=[[(-4.2,-55.2),(28.1,-55.2),(28.1,-22.2),(-4.2,-22.2)],[(-3.9,-103),(28.2,-103),(28.2,-71.8),(-3.9,-71.8)]],corn=True)
AT_SS=(-618,-628)
def build_spirito(m):
    f=np.array([-641.5,-675.3])
    with m.push(T(f[0]-AT_SS[0],0,-(f[1]-AT_SS[1])),RY(np.arctan2(.8935,.449))): santo_spirito(m)
