"""Costa San Giorgio: the hillside terrace, lane, walls and small houses in front of the film shot `terrace`. The slope and the street at its foot are measured;
the lane itself, the houses and the terrace are invented in the manner of the place. Heights are absolute (local y = sea level), x = east + 240, z = south - 1030."""
import sys; sys.path.insert(0,'/home/user/data/florence')
from lib import *; from arch import *; from hgt import H as HT
X0,Z0=-240.,1030.; CAM=[(-246.,112.6,1032.),(-237.,112.9,1028.)]; SEE=dict(campanile=(-24.5,27.85,10),dome=(76.6,-2.4,33),palace=(-2.9,423.5,9),river=(-120,560,60))
import pickle; PLOTS=[q['g'] for q in pickle.load(open('/home/user/data/geo/work/florence_plan.pkl','rb'))['plots']]; TR=shapely.STRtree(PLOTS)
g_=lambda x,z: HT(x+X0,-(z+Z0))
LANE=[(-232,1022),(-229,1008),(-225,985),(-215,945),(-206,905),(-199,865),(-191,820),(-183,772),(-178,733)]
def top_allowed(x,z):
    """highest point (absolute) that keeps the campanile, dome, palace and a strip of river open from the whole camera path"""
    best=999.
    for f in np.linspace(0,1,5):
        c=[a+(b-a)*f for a,b in zip(*CAM)]; dx,dz=x+X0-c[0],z+Z0-c[2]; d=np.hypot(dx,dz); br=np.arctan2(dx,-dz)
        for k,(tx,tz,w) in SEE.items():
            D=np.hypot(tx-c[0],tz-c[2]); b=np.arctan2(tx-c[0],-(tz-c[2]))
            if abs(br-b)<np.arctan(w/D)+.012+3.2/max(d,3): best=min(best,c[1]-d*(np.tan(np.radians(8.1)) if k=='river' else np.tan(np.radians(6.6))))
    return best
def path(step=2.0):
    p=np.array(LANE,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s=np.arange(0,L[-1],step); q=np.c_[np.interp(s,L,p[:,0]),np.interp(s,L,p[:,1])]
    for _ in range(12): q[1:-1]=.5*q[1:-1]+.25*(q[2:]+q[:-2])
    d=np.gradient(q,axis=0); d/=np.hypot(*d.T)[:,None]; return q-[X0,Z0],d,s
def rubble_wall(m,a,b,h,th=.42,seed=0,cope=True):
    """garden wall that steps down with the ground, tile coping"""
    L=np.hypot(b[0]-a[0],b[1]-a[1]); n=max(1,int(round(L/2.6))); 
    for i in range(n):
        p,q=[np.asarray(a)+(np.asarray(b)-a)*t for t in(i/n,(i+1)/n)]; gl,gr=g_(*p),g_(*q); w=L/n; yl,yr=gl+h,gr+h; pl=Polygon([(0,gl-.5),(w,gr-.5),(w,yr),(0,yl)])
        with m.push(wallframe(p,q,0)):
            m.extrude('stone_rubble',pl,-th,0,back=True,smooth=False)
            if m.near: blocks(m,'stone_rubble',Polygon([(0,gl-.1),(w,gr-.1),(w,yr),(0,yl)]),ch=(.2,.34) if not m.cine else (.15,.27),bl=(.3,.8) if not m.cine else (.2,.6),proud=(.01,.045),seed=seed*31+i,joint=.02,fine=True)
            if cope: m.quad('roof_coppo',(0,yl,.1),(w,yr,.1),(w,yr+.2,-th/2),(0,yl+.2,-th/2)); m.quad('roof_coppo',(w,yr,-th-.1),(0,yl,-th-.1),(0,yl+.2,-th/2),(w,yr+.2,-th/2)); m.quad('roof_coppo',(0,yl-.03,.1),(0,yl-.03,-.02),(w,yr-.03,-.02),(w,yr-.03,.1))
        if cope and m.near: ridge_tiles(m,(p[0]-(q[1]-p[1])/w*-th/2*0+0,yl+.2,p[1]),(q[0],yr+.2,q[1]),r=.1) if False else None
def build(m):
    q,d,s=path(1.2 if m.near else 4.0); nr=np.c_[-d[:,1],d[:,0]]; hw=1.75     # nr points to the right when walking down
    # lane: cobbles between two runnels of flat stone, a low step every 2.4 m where it is steep
    if m.near: street_slabs(m,shapely.geometry.LineString([tuple(p+[X0,Z0]) for p in q]).buffer(hw,cap_style=2),np.radians(14),mat='paving_flag',top=.12,seed=3,small=.6)
    else:
        U=[-hw,0,hw]; m.grid('paving_flag',np.array([[(p[0]+n[0]*u,g_(p[0]+n[0]*u,p[1]+n[1]*u)+.12,p[1]+n[1]*u) for u in U] for p,n in zip(q,nr)]))
    if m.near:
        for i in range(2,len(q)-2,2):
            pl,pr=q[i]-nr[i]*hw,q[i]+nr[i]*hw; yl,yr=g_(*pl),g_(*pr)
            with m.push(wallframe(pl,pr,0)): m.extrude('stone_serena',Polygon([(0,yl-.15),(2*hw,yr-.15),(2*hw,yr+.17),(0,yl+.17)]),-.17,.17,smooth=False,tint=.8+.3*((i*7)%5)/5)
    # houses and garden walls on both sides
    rng=np.random.default_rng(1505); L=s[-1]; HOUSES.clear(); plot=[]
    for side in(-1,1):
        x=9.0 if side>0 else 14.0
        while x<L-8:
            W=rng.uniform(5.2,8.2); gap=rng.uniform(0,1) ; at=lambda t:(np.array([np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])]),np.array([np.interp(t,s,nr[:,0]),np.interp(t,s,nr[:,1])]))
            (p0,n0),(p1,n1)=at(x),at(x+W); a=p0+n0*side*(hw+.3); b=p1+n1*side*(hw+.3); D=rng.uniform(6.5,9.0); out=(n0+n1)/2*side
            cs=[a,b,a+out*D,b+out*D]; gmin=min(g_(*c) for c in cs); gmax=max(g_(*c) for c in cs); lim=min(top_allowed(*c) for c in cs+[(cs[0]+cs[3])/2]); room=lim-gmax-3.4; busy=any(PLOTS[k].distance(Polygon([a,b,b+out*D,a+out*D]) if False else shapely.MultiPoint([tuple(c+[X0,Z0]) for c in cs]).convex_hull)<1.5 for k in TR.query(shapely.MultiPoint([tuple(c+[X0,Z0]) for c in cs]).convex_hull.buffer(2)))
            left,right=(a,b) if side<0 else (b,a)
            if busy: x+=W; continue
            if gap<.62 and room>5.4:
                H_=min(room,rng.uniform(5.6,9.6)); y=g_(*((a+b)/2))-.05; Wd=np.hypot(*(b-a))
                with m.push(wallframe(left,right,y)):
                    m.box('stone_rubble',0,gmin-y-.5,-D,Wd,.12,0,skip='tb'); house(m,Wd,D,H_,int(rng.integers(9999)),floors=2 if H_<8 else 3,jetty=False,shop=False,roof='gable')
                HOUSES.append((*(a+out*D/2),H_)); x+=W+.02
            else:
                hh=np.clip(lim-gmax-.3,.7,2.3); rubble_wall(m,left,right,float(hh),seed=int(rng.integers(999))); x+=W
    terrace(m)
HOUSES=[]
A=np.radians(17.0); FW=np.array((np.sin(A),-np.cos(A))); RT=np.array((np.cos(A),np.sin(A))); O=np.array((-1.5,0.)); FL=110.7
def terrace(m):
    """paved terrace on a retaining wall with parapet, a pergola of stone columns at its left end, a work table, and the white banner with the red lily"""
    M=np.eye(4); M[:3,0]=(RT[0],0,RT[1]); M[:3,2]=(-FW[0],0,-FW[1]); M[:3,3]=(O[0],FL,O[1])      # x right, z towards the viewer behind the camera
    xl,xr,zb,zf=-11.0,8.0,5.2,-5.4; P=lambda x,z: O+RT*x-FW*z
    with m.push(M):
        m.quad('paving_flag',(xl,0,zb),(xr,0,zb),(xr,0,zf),(xl,0,zf)) if not m.near else None
        if m.near:
            with m.push(T(xl,-.05,zb),RX(-pi/2)): m.poly(PF,sbox(0,0,xr-xl,zb-zf),0,.4); blocks(m,'paving_flag',sbox(0,0,xr-xl,zb-zf),ch=(.5,.75),bl=(.6,1.2),proud=(.04,.055),bevel=.015,seed=5,joint=.012,fine=True)
        for a,b in(((xr,zf),(xl,zf)),((xl,zf),(xl,zb)),((xr,zb),(xr,zf))):
            Lw=np.hypot(b[0]-a[0],b[1]-a[1]); low=min(g_(*P(*(np.array(a)+(np.array(b)-a)*t))) for t in np.linspace(0,1,7))-FL-.6
            with m.push(wallframe(a,b,0)):
                m.box('stone_rubble',0,low,-.5,Lw,.82,0,skip='b'); blocks(m,PF if False else 'stone_rubble',sbox(0,low,Lw,.82),ch=(.2,.36),bl=(.3,.85),proud=(.02,.06),seed=int(Lw*10),fine=m.cine); m.box(ST,-.08,.82,-.6,Lw+.08,.96,.1)
                if m.near: [m.box('glass_dark',x-.07,-.5,-.02,x+.07,-.25,.012) for x in np.arange(1.2,Lw,2.6)]       # drain holes
        lowb=min(g_(*P(x,zb)) for x in(xl,0,xr))-FL-.6; m.box('stone_rubble',xl,lowb,zb-.4,xr,-.02,zb,skip='tb'); m.box(ST,xl,-.02,zb-.45,xr,.09,zb+.05)
        for k in range(8): m.box(ST,1.0,-.17*(k+1)-.02-.6,zb+.05+k*.33,3.0,-.17*(k+1)+.08,zb+.05+(k+1)*.33,skip='kb')       # steps down to the slope behind
        # pergola
        for i,x in enumerate((-5.65,-8.5)):
            for z in(zf+.42,zf+3.6): m.box(ST,x-.24,.0,z-.24,x+.24,.9 if z<zf+1 else .5,z+.24); column(m,ST,x,z,.9 if z<zf+1 else .5,3.0,.15,cap='doric')
            m.box('wood_dark',x-.09,3.0,zf+.0,x+.09,3.18,zf+4.1)
        for z in np.arange(zf+.1,zf+4.2,.55): m.tube('wood_dark',[(-9.2,3.24,z),(-7.1,3.23,z+.03),(-5.0,3.25,z)],.045,6 if m.near else 4)
        # table with a drawing board, rolls of paper and a stool
        with m.push(T(-3.2,0,zf+1.25),RY(.12)):
            m.box('wood_dark',-1.0,.74,-.42,1.0,.8,.42); [m.box('wood_dark',sx*.85-.04,0,sz*.32-.04,sx*.85+.04,.74,sz*.32+.04) for sx in(-1,1) for sz in(-1,1)]
            m.box('cloth_awning',-.55,.8,-.3,.35,.806,.28,tint=(1.15,1.08,.92)); m.tube('cloth_awning',[(.45,.84,-.25),(.75,.84,.22)],.035,8,tint=(1.2,1.1,.9)); m.tube('cloth_awning',[(.55,.84,-.3),(.88,.84,.15)],.03,8,tint=(1.05,.98,.8)); m.box('wood_shutter_brown',-.95,.8,-.1,-.65,.86,.2,tint=.9)
        # house wall closing the left end, with its door
        with m.push(T(xl-.1,-.0,zf+1.0),RY(pi/2)): pass
    # banner pole on the garden wall below, white cloth with the red lily (the city's own arms); it hangs just left of the campanile and leaves the frame as the camera moves
    x,z=-5.6,-24.5; y=g_(x,z); m.tube('wood_dark',[(x,y-.5,z),(x,y+4,z),(x,y+8.6,z)],[.09,.075,.05],8); m.lathe('gold',[(0,0),(.09,.08),(.07,.2),(0,.34)],8) if False else None
    with m.push(T(x,y+8.45,z),RY(-A)):
        m.tube('wood_dark',[(-.75,0,.06),(.75,0,.06)],.028,6); n=(9,15) if m.near else (3,5); V,U_=np.mgrid[0:1:n[1]*1j,0:1:n[0]*1j]; Zz=.09+.07*np.sin(5.2*U_+3.1*V)*V+.05*np.sin(11*U_-2*V)*V; Gg=np.stack([(U_-.5)*1.35,-.02-V*2.5+.10*(V>.94)*np.abs(np.sin(U_*pi*4)),Zz],2)
        uv=np.stack([U_,1-V],2)
        for fl in(False,True): m.grid('cloth_banner',Gg[::-1]+[0,0,-.006 if fl else 0],UV=uv[::-1],flip=fl)
SPEC=dict(olive=0,cypress=1,fruit_blossom=2,vine_maple=7,shrub=9)
TREES=[]    # x, z (world), scale, turn, species: olive left in front, cypresses beside the view, blossom and vines in the gardens
def trees():
    out=[(-247.4,1015.5,.85,.4,'olive'),(-252.5,1008,.8,2.,'olive'),(-243.2,991.5,.95,1.,'cypress'),(-248.5,984,.8,2.2,'cypress'),(-179.5,921,.85,.7,'cypress'),(-173.5,913,.95,1.9,'cypress'),(-170,925,.75,2.9,'cypress'),(-249.8,1026.6,.5,1.1,'vine_maple'),(-247.0,1026.0,.45,3.1,'vine_maple')]
    rng=np.random.default_rng(7); q,d,s=path(2.0); nr=np.c_[-d[:,1],d[:,0]]
    for _ in range(400):
        i=rng.integers(4,len(q)-3); sd=rng.choice([-1,1]); p=q[i]+nr[i]*sd*rng.uniform(6,34); sp=str(rng.choice(['olive','olive','olive','fruit_blossom','shrub'])); sc=rng.uniform(.6,.95); h=dict(olive=5.3,fruit_blossom=5.6,shrub=2.2)[sp]*sc
        if g_(*p)+h>top_allowed(*p) or any(np.hypot(p[0]-a[0],p[1]-a[1])<7.5 for a in HOUSES) or any(np.hypot(p[0]+X0-t[0],p[1]+Z0-t[1])<4.2 for t in out): continue
        if min(np.hypot(q[:,0]-p[0],q[:,1]-p[1]))<4.6 or np.hypot(p[0]+1.5,p[1])<15: continue
        out.append((round(p[0]+X0,1),round(p[1]+Z0,1),round(sc,2),round(rng.uniform(0,6.28),2),sp))
        if len(out)>70: break
    return [[x,round(HT(x,-z)-.08,2),z,s_,t,SPEC[k]] for x,z,s_,t,k in out]
def street_slabs(m,poly,ang,top=.13,seed=1,mat='paving_flag',small=1.0):
    """big rectangular paving slabs laid over the measured ground in rows across the way; poly in world x, z; written in the module's local frame"""
    rng=np.random.default_rng(seed); c,s_=np.cos(ang),np.sin(ang); R=np.array([[c,s_],[-s_,c]]); uvp=shapely.affinity.affine_transform(poly,[c,s_,-s_,c,0,0]); x0,y0,x1,y1=uvp.bounds; prep=shapely.prepared.prep(uvp); hgt=lambda w: HT(w[0],-w[1]); y=y0; V=[];F=[];C=[]
    while y<y1:
        h=rng.uniform(.62,.95)*small if m.near else 3.0; x=x0-rng.uniform(0,1)
        while x<x1:
            L=rng.uniform(.8,1.7)*small if m.near else 3.0; g=sbox(x+.007,y+.007,x+L-.007,y+h-.007); x+=L
            if not prep.intersects(g): continue
            if not prep.contains(g): g=g.intersection(uvp).convex_hull
            if g.geom_type!='Polygon' or g.area<.05: continue
            q=np.array(g.exterior.coords)[:-1]; q=q if area2(q)>0 else q[::-1]; w=q@R; n=len(q); lift=top+rng.uniform(-.007,.009); b=len(V); inn=q+(q.mean(0)-q)*min(.06,.02/max(np.sqrt(g.area),.2))
            iw=inn@R; tt=rng.uniform(.84,1.08)
            for a_,l in((w,lift-.05),(iw,lift)): V+=[(p[0]-X0,hgt(p)+l,p[1]-Z0) for p in a_]; C+=[[tt]*3]*n
            F+=[(b+n,b+n+i+1,b+n+i) for i in range(1,n-1)]
            for i in range(n): j=(i+1)%n; F+=[(b+i,b+n+j,b+j),(b+i,b+n+i,b+n+j)]
        y+=h
    V=np.array(V); F=np.array(F); nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); F[nn[:,1]<0]=F[nn[:,1]<0][:,::-1]; m.add(mat,V,F,np.tile([0,1.,0],(len(V),1))*1.0,np.c_[V[:,0]*c+V[:,2]*s_,V[:,2]*c-V[:,0]*s_],np.array(C))
def bridgehead(m):
    global X0,Z0; k=(X0,Z0); X0,Z0=-258.,625.
    try: bridgehead_(m)
    finally: X0,Z0=k
def bridgehead_(m):
    """south head of Ponte Vecchio: paved street between the free-standing Mannelli tower and the corner of Borgo San Jacopo, with two houses on the river corner (nothing recorded there in the footprints; estimated)"""
    pl=unary_union([PLOTS[k] for k in TR.query(sbox(-300,595,-225,690))]); st=shapely.geometry.LineString([(-249.5,611.5),(-256.5,624),(-264.5,640),(-265,650),(-262,656)]).buffer(7.5,cap_style=2); hs=Polygon([(-263,623.5),(-258.8,613.5),(-265.8,610.6),(-270,620.6)]); st=st.difference(unary_union([pl.buffer(.05),hs])).buffer(-.3).buffer(.3)
    st=max(st.geoms,key=lambda g:g.area) if hasattr(st,'geoms') else st; street_slabs(m,st,np.radians(23.4))
    o=np.array([X0,Z0]); a=np.array((-263,623.5))-o; b=np.array((-258.8,613.5))-o; mid=(a+b)/2
    for k,(p,q,H_,sd) in enumerate(((a,mid,12.6,31),(mid,b,15.2,77))):
        y=g_(*((p+q)/2)); W=np.hypot(*(q-p))
        with m.push(wallframe(p,q,y)): m.box('stone_rubble',0,-4.5,-7.5,W,.1,0,skip='tb'); house(m,W,7.5,H_,sd,floors=3+k,jetty=k==1,shop=True,roof='gable',mat=('wall_plaster_ochre','wall_plaster_cream')[k])
if __name__=='__main__':
    m=Mesh(0); build(m); D=merged(m); print(sum(len(v[4]) for v in D.values()),'tris',len(HOUSES),'houses'); t=trees(); print(len(t),'trees')
    P=np.vstack([v[0] for v in D.values()]); far=P[np.hypot(P[:,0]+1.5,P[:,2])>16]; k=np.random.default_rng(0).choice(len(far),4000); ex=[(p[1]-top_allowed(p[0],p[2])) for p in far[k]]; print('worst intrusion into the sight cone %.2f m'%max(ex))
    import json; pass
