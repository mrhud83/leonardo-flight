"""shared building parts: rusticated stone, palace fronts, tower houses, ordinary houses of about 1500"""
from lib import *
PF,ST,GD='stone_pietraforte','stone_serena','glass_dark'
PLA=['wall_plaster_ochre','wall_plaster_cream','wall_plaster_grey','wall_plaster_white','wall_plaster_ochre','wall_plaster_cream']
def n1(x,seed,f):
    """smooth noise along a line, about -1..1"""
    q=np.asarray(x,float)*f+seed*7.13; i=np.floor(q).astype(np.int64); t=q-i; t=t*t*(3-2*t); h=lambda a: (((a*374761393+seed*668265263)&0xffffffff)*1274126177>>16&0xffff)/32767.5-1
    return h(i)*(1-t)+h(i+1)*t
def nxy(x,y,seed,f): return .5*(n1(np.asarray(x)*.8+np.asarray(y)*.6,seed,f)+n1(np.asarray(y)*.83-np.asarray(x)*.55,seed+5,f*1.13))
def quarry(rng,cl):
    """colour of one stone of pietra forte against the mean: brown, ochre, grey-blue heart, sooty. cl: -1..1 which bed of the quarry this part of the wall came from"""
    r=rng.random()+cl*.30; c=(.95,.97,1.0) if r<.13 else (1.,.99,.97) if r<.80 else (1.03,.99,.94) if r<.94 else (.88,.86,.84); return np.array(c)*rng.uniform(.94,1.06)
def rec(m,mat,ring,z,p,style,tint,seed):
    """one stone kept as a record: the film page cuts it (src/world/florence/stones.js). ring: outline in the wall plane, ccw"""
    ring=np.asarray(ring,float); a=ring.min(0); b=ring.max(0); q=.18*(b-a); m.recs.append((mat,m.M.copy(),ring,z,p,style,seed)); x0,y0=a+q; x1,y1=b-q; f=z+p
    m.add('stone__rec',[(x0,y0,f),(x1,y0,f),(x1,y1,f),(x0,y1,f)],[[0,1,2],[0,2,3]],N=np.tile([0,0,1.],(4,1)),UV=np.zeros((4,2)),tint=tint)
def masonry(m,mat,outline,ops,ch,bl,proud,seed,tint,joint,z,style,mend):
    """film walls: every stone its own outline, depth, colour; courses wander, some stones take two courses, mends in brick and lime"""
    rng=np.random.default_rng(seed+7); x0,y0,x1,y1=outline.bounds; full=sbox(x0,y0,x1,y1).equals(outline); area=(x1-x0)*(y1-y0); pf=mat in(PF,'trim_pietraforte'); smat='stone_pietraforte' if pf else mat; base=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)
    ops=list(ops); patch=[]
    for _ in range(rng.poisson(area/150.*mend)):
        c=(rng.uniform(x0,x1),rng.uniform(y0,y1)); r=rng.uniform(.35,1.1); hh=(ch[0]+ch[1])/2; nr=int(rng.integers(1,4)); g=unary_union([sbox(c[0]-rng.uniform(.3,1.)*r,c[1]+i*hh,c[0]+rng.uniform(.3,1.)*r,c[1]+(i+1)*hh+.001) for i in range(nr)]); q_=np.array(g.segmentize(.09).exterior.coords)[:-1]; g=Polygon(q_+rng.normal(0,.010,q_.shape)).buffer(0).intersection(outline)      # some stones fell out over one to three courses and were made good
        if not g.is_empty and g.geom_type=='Polygon' and not any(o.buffer(.2).intersects(g) for o in ops): patch.append(g)
    U=unary_union([o.buffer(.012) for o in ops]+patch) if ops or patch else None; pu=shapely.prepared.prep(U) if U is not None else None; po=shapely.prepared.prep(outline)
    for g in patch: k=rng.random(); m.poly('brick_medieval' if k<.45 else 'wall_plaster_grey' if k<.8 else 'stone_rubble',g,z+max(.012,proud[0]*.6),base*rng.uniform(.75,1.05))
    # courses
    Y=[y0]; 
    if m.courses is not None: q=m.courses[(m.courses>y0+.08)&(m.courses<y1-.08)]; Y=[y0,*q,y1]
    while Y[-1]<y1-.12 and m.courses is None:
        h=rng.uniform(*ch)*(1+.25*n1(Y[-1],seed+3,.45)); h=h*.62 if rng.random()<.10 else h
        if y1-Y[-1]-h<ch[0]*.6: h=y1-Y[-1]
        Y.append(min(Y[-1]+h,y1))
    amp=lambda i: 0 if i in(0,len(Y)-1) else min(.016,.05*(Y[i]-Y[i-1])); line=lambda i,x: Y[i]+amp(i)*(.4 if m.courses is not None else 1)*(n1(x,seed+i*3,.55)+.5*n1(x,seed+i*3+1,1.9)); tall=[]
    for i in range(len(Y)-1):
        h=Y[i+1]-Y[i]; x=x0-(rng.uniform(0,bl[1]*.6)); cuts=[]
        while x<x1:
            L=rng.uniform(*bl)*(.8+.4*rng.random())*(1.35 if h<ch[0]*.8 else 1); a,b=max(x,x0),min(x+L,x1); x+=L
            if b-a<.10: 
                if cuts: cuts[-1][1]=b
                continue
            cuts.append([a,b])
        if len(cuts)>1 and cuts[-1][1]-cuts[-1][0]<.2: cuts[-2][1]=cuts[-1][1]; cuts.pop()
        was=tall; tall=[]
        for a,b in cuts:
            for u,v in was:                        # room taken by a stone that rises from the course below
                if a<u<b and v<b: cuts.append([v,b]); b=u
                elif a<v<b: a=v
                elif a<u<b: b=u
                elif u<=a and v>=b: b=a
            if b-a<.09: continue
            up=i+1
            if i<len(Y)-2 and rng.random()<.035 and b-a>.3 and Y[i+2]-Y[i]<.95: up=i+2; tall.append((a,b))
            j=joint*rng.uniform(.6,1.4)/2; ta,tb=(0 if a<=x0+1e-6 else rng.normal(0,.008)),(0 if b>=x1-1e-6 else rng.normal(0,.008)); p=rng.uniform(*proud); st=style; ea=p*.9 if full and a<=x0+1e-6 else 0; eb=p*.9 if full and b>=x1-1e-6 else 0
            A=a+(j if a>x0+1e-6 else 0)-ea; Bb=b-(j if b<x1-1e-6 else 0)+eb; ring=[(A-ta,line(i,a)+j),(Bb-tb,line(i,b)+j),(Bb+tb,line(up,b)-j),(A+ta,line(up,a)-j)]
            if b-a>.55: ring=[ring[0],((a+b)/2,line(i,(a+b)/2)+j),ring[1],ring[2],((a+b)/2,line(up,(a+b)/2)-j),ring[3]]
            cx,cy=(a+b)/2,(Y[i]+Y[up])/2; tn=base*(quarry(rng,float(nxy(cx,cy,seed%50,.31))) if pf else rng.uniform(.82,1.12)*np.array([1,rng.uniform(.96,1),rng.uniform(.9,1)]))
            if rng.random()<.012 and mend: p=min(p,.004)*.5; st='gone'; tn=tn*.72
            elif rng.random()<.03: p*=.35
            g=Polygon(ring); hit=(pu is not None and pu.intersects(g)) or (not full and not po.contains(g)); sd=int(rng.integers(1<<30))
            if not hit: rec(m,smat,ring,z,p,st,tn,sd); continue
            if not g.is_valid: continue
            g=g if full else g.intersection(outline); g=g.difference(U) if U is not None else g
            for q in [t for w_ in (g.geoms if hasattr(g,'geoms') else [g]) if w_.geom_type=='Polygon' for t in split(w_,joint)]:
                if q.area<.005: continue
                c=np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]
                if len(c)>=3: rec(m,smat,c,z,p*.9,st,tn,sd)
def split(q,joint,depth=0):
    """stones are cut straight: an outline with an inner corner becomes two or more stones"""
    q=shapely.geometry.polygon.orient(q.simplify(.004)); c=np.array(q.exterior.coords)[:-1]; n=len(c)
    if depth>5 or q.area>q.convex_hull.area*.985: return [q]
    a=np.roll(c,1,0)-c; b=np.roll(c,-1,0)-c; cr=b[:,0]*a[:,1]-b[:,1]*a[:,0]; k=np.where(cr<-1e-5)[0]
    if not len(k): return [q]
    best=None; x0,y0,x1,y1=q.bounds
    for i in k[:6]:
        for g in(sbox(c[i][0]-joint/2,y0-1,c[i][0]+joint/2,y1+1),sbox(x0-1,c[i][1]-joint/2,x1+1,c[i][1]+joint/2)):
            r=q.difference(g); L=[t for t in (r.geoms if hasattr(r,'geoms') else [r]) if t.geom_type=='Polygon' and t.area>.004]
            if not L: continue
            v=sum(t.area/t.convex_hull.area*t.area for t in L)/max(sum(t.area for t in L),1e-9)+.2*min(t.area for t in L)/q.area
            if len(L)>1 or v>.985:
                if best is None or v>best[0]: best=(v,L)
    return [q] if best is None else [z for t in best[1] for z in split(t,joint,depth+1)]
STYLE=dict(ashlar=0,rustic=1,smooth=2,rubble=3,slab=4,gone=5,marble=6,bead=7)
def arched(g,w):
    """what a round-headed opening takes out of the coursed wall: itself and its ring of wedge stones, not the jambs"""
    x0,y0,x1,y1=g.bounds; r=(x1-x0)/2; ys=y1-r; a=np.linspace(0,pi,40); return unary_union([g.buffer(.03),Polygon([((x0+x1)/2+(r+w)*np.cos(t),ys+(r+w)*np.sin(t)) for t in a]).buffer(.005)])
def boss_poly(m,mat,s,z,d,tint,rng):
    """one hewn stone of any outline: drafted edge, bulging face broken in large planes"""
    from scipy.spatial import Delaunay
    if s.geom_type!='Polygon' or s.area<.02: return
    out=np.array(s.segmentize(.16).exterior.coords)[:-1]; ins=s.buffer(-.045); mid=s.buffer(-.13); R=[np.array(q.segmentize(.16).exterior.coords)[:-1] for q in(ins,mid) if q.geom_type=='Polygon' and q.area>.004]; c=np.array(s.representative_point().coords)
    P=np.vstack([out,*R,c]); k=np.r_[np.zeros(len(out)),*[np.full(len(r),i+1.) for i,r in enumerate(R)],3]; P=P+(k[:,None]>1)*rng.normal(0,.02,P.shape); h=d*np.choose(k.astype(int),[.18,.62,.98,1.15])
    for _ in range(3): a=rng.uniform(0,2*pi); h=np.where(k>0,np.minimum(h,d*rng.uniform(.8,1.5)+rng.uniform(.1,.5)*((P-c)@np.array([np.cos(a),np.sin(a)]))),h)
    h=np.maximum(h,d*.15); T_=Delaunay(P).simplices; g=shapely.prepared.prep(s.buffer(.002)); T_=np.array([t for t in T_ if g.contains(shapely.Point(P[t].mean(0)))]); 
    if not len(T_): return
    V=np.c_[P,z+h]; u_,v_=P[T_[:,1]]-P[T_[:,0]],P[T_[:,2]]-P[T_[:,0]]; cr=u_[:,0]*v_[:,1]-u_[:,1]*v_[:,0]; T_=np.where(cr[:,None]<0,T_[:,[0,2,1]],T_); n=len(out); V=np.vstack([V,np.c_[out,np.full(n,z-.03)]]); i=np.arange(n); e=(i+1)%n; b=len(P); F=np.r_[T_,np.c_[b+i,b+e,e],np.c_[b+i,e,i]] if s.exterior.is_ccw else np.r_[T_,np.c_[b+e,b+i,i],np.c_[b+e,i,e]]
    N=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(N,F[:,q],fn) for q in range(3)]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    m.add(mat,V,F,N=N,UV=V[:,:2]+rng.uniform(0,7,2),tint=np.r_[np.choose(k.astype(int),[.72,.96,1.,1.]),np.full(n,.4)][:,None]*np.asarray(tint)*np.ones(3))
def bossed(m,mat,outline,ops,ch,bl,proud,seed,tint,joint,z=0,facets=3):
    """rough-hewn blocks at their true size for the light model: each one bulges in its own way, broken off in a few large planes, edges drafted back into a deep joint"""
    rng=np.random.default_rng(seed); x0,y0,x1,y1=outline.bounds; U=unary_union([o.buffer(.02) for o in ops]) if ops else None; pu=shapely.prepared.prep(U) if ops else None; B=[]; y=y0; rest=[]
    while y<y1-.12:
        h=rng.uniform(*ch); h=y1-y if y1-y-h<ch[0]*.7 else h; x=x0-rng.uniform(0,bl[1]*.6)
        while x<x1:
            L=rng.uniform(*bl); a,b=max(x,x0)+joint/2,min(x+L,x1)-joint/2; x+=L
            if b-a<.15: continue
            g=sbox(a,y+joint/2,b,y+h-joint/2)
            if pu and pu.intersects(g):
                g=g.difference(U); q=max(g.geoms,key=lambda s:s.area) if hasattr(g,'geoms') and len(g.geoms) else g
                if g.is_empty or q.area<.03: continue
                bb=q.bounds
                if q.area<.96*(bb[2]-bb[0])*(bb[3]-bb[1]): rest.append(q); continue
                B.append(bb); continue
            B.append(g.bounds)
        y+=h
    tn=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)
    for s in rest: boss_poly(m,mat,s.buffer(-joint*.25),z,rng.uniform(*proud),tn*rng.uniform(.80,1.14),rng)       # stones cut to the curve of an arch
    if not B: return
    B=np.array(B); n=len(B); a,c,b,d=B.T; U_=np.array([0,0,.06,.28,.52,.76,.94,1,1]); V_=np.array([0,0,.11,.38,.66,.89,1,1]); nu,nv=len(U_),len(V_); uu,vv=np.meshgrid(U_,V_); bd=(np.minimum(np.arange(nu),nu-1-np.arange(nu))[None],np.minimum(np.arange(nv),nv-1-np.arange(nv))[:,None]); ring=np.minimum(*np.broadcast_arrays(*bd))
    W,H_=(b-a)[:,None,None],(d-c)[:,None,None]; J=rng.normal(0,.05,(2,n,nv,nu))*(ring>2); X=a[:,None,None]+W*(uu+J[0]); Y=c[:,None,None]+H_*(vv+J[1]); wob=rng.normal(0,.008,(2,n,nv,nu))*(ring<3); wob[:,:,0]=wob[:,:,1]; wob[:,:,-1]=wob[:,:,-2]; wob[:,:,:,0]=wob[:,:,:,1]; wob[:,:,:,-1]=wob[:,:,:,-2]; X=X+wob[0]; Y=Y+wob[1]
    P=rng.uniform(*proud,n)[:,None,None]; cx,cy=((a+b)/2)[:,None,None],((c+d)/2)[:,None,None]; px,py=rng.uniform(-.25,.25,(2,n,1,1)); ex=np.clip(1-np.abs((X-cx)/W*2-px)**2.6,0,1); ey=np.clip(1-np.abs((Y-cy)/H_*2-py)**2.2,0,1); h=P*(.42+.95*ex**.6*ey**.7*rng.uniform(.6,1.25,(n,1,1)))
    for k in range(facets): t=rng.uniform(0,2*pi,(n,1,1)); s=rng.uniform(.10,.55,(n,1,1)); h=np.minimum(h,P*rng.uniform(.75,1.5,(n,1,1))+s*((X-cx)*np.cos(t)+(Y-cy)*np.sin(t)))
    h=np.maximum(h,P*.18)+rng.normal(0,.007,h.shape); h=np.where(ring==0,-.03,np.where(ring==1,np.maximum(P*.16,.012),h)); pts=np.stack([X,Y,z+h],-1).reshape(-1,3)
    i=np.arange(nu*nv).reshape(nv,nu); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; F=(F[None]+nu*nv*np.arange(n)[:,None,None]).reshape(-1,3)
    N=np.zeros_like(pts); fn=np.cross(pts[F[:,1]]-pts[F[:,0]],pts[F[:,2]]-pts[F[:,0]]); [np.add.at(N,F[:,k],fn) for k in range(3)]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    sh=np.where(ring==0,.35,np.where(ring==1,.70,np.where(ring==2,.96,1.0)))[None]*rng.uniform(.95,1.05,h.shape); tt=(sh*rng.uniform(.80,1.16,(n,1,1))).reshape(-1,1)*tn*(1+np.repeat(rng.normal(0,.035,(n,1)),nu*nv,0)*np.array([1,0,-1.])); uo=np.repeat(rng.uniform(0,7,(n,2)),nu*nv,0); m.add(mat,pts,F,N=N,UV=pts[:,:2]+uo,tint=tt)
def blocks(m,mat,outline,ops=(),ch=(.38,.58),bl=(.6,1.5),proud=(.03,.09),bevel=.035,seed=0,tint=None,joint=.02,z=0,fine=False,style=None,film=None,mend=1.0,true=False):
    """squared masonry with real raised blocks over the wall plane. openings: polygons that stay free. film: (course heights, lengths) of the film model when the light one is coarser"""
    if not m.near: return
    if m.cine:
        style=style or ('rubble' if mat=='stone_rubble' else 'slab' if mat.startswith('paving') else 'rustic' if proud[1]>.10 else 'ashlar'); ch,bl=film or ((ch,bl) if style=='slab' else ((ch[0]*.55,ch[1]*.80),(bl[0]*.48,bl[1]*.78)) if style=='rustic' else ((max(.17,ch[0]*.68),ch[1]*.72),(bl[0]*.62,bl[1]*.72))); return masonry(m,mat,outline,ops,ch,bl,proud,seed,tint,min(joint,.030 if style=='rustic' else .014) if style!='rubble' else joint,z,style,0 if style=='slab' else mend)
    if true and mat==PF: mat='trim_pietraforte'; tint=(np.ones(3) if tint is None else np.asarray(tint)*np.ones(3))*np.array([.87,.84,.79]); fine=True      # stones at true size; the plain skin, whose shader draws no joints of its own
    if true and proud[1]>.10: return bossed(m,mat,outline,ops,ch,bl,proud,seed,tint,joint,z)
    rng=np.random.default_rng(seed); x0,y0,x1,y1=outline.bounds; k=1.0 if fine else getattr(m,'bk',1.5); y=y0; full=shapely.box(x0,y0,x1,y1).equals(outline)
    U=unary_union([o.buffer(.01) for o in ops]) if ops else None; pu=shapely.prepared.prep(U) if ops else None; po=shapely.prepared.prep(outline); B=[]
    while y<y1-.1:
        h=min(rng.uniform(*ch)*k,y1-y); x=x0-rng.uniform(0,bl[1]*.5)
        if m.courses is not None: q=m.courses[m.courses>y+.05]; h=min((q[0] if len(q) else y1)-y,y1-y)
        while x<x1:
            L=rng.uniform(*bl)*k; a=max(x,x0)+joint/2; b=min(x+L,x1)-joint/2; x+=L
            if b-a<.12: continue
            q=(a,y+joint/2,b,y+h-joint/2)
            if pu or not full:
                g=sbox(*q)
                if (pu and pu.intersects(g)) or (not full and not po.contains(g)):
                    if getattr(m,'sparse',1.)<1 and rng.random()>m.sparse: continue
                    g=g.intersection(outline); g=g.difference(U) if U is not None else g; d=rng.uniform(*proud); 
                    for s in (g.geoms if hasattr(g,'geoms') else [g]):
                        if s.geom_type=='Polygon' and s.area>.03: m.extrude(mat,s,z,z+d*.7,tint=(np.ones(3) if tint is None else tint)*rng.uniform(.86,1.1),smooth=False)
                    continue
            e_=(*q,rng.uniform(*proud),rng.uniform(.84,1.12))
            if getattr(m,'sparse',1.)>=1 or rng.random()<m.sparse: B.append(e_)
        y+=h
    if not B: return
    B=np.array(B); n=len(B); a,c,b,d,p,t=B.T; bv=np.minimum(bevel,.3*np.minimum(b-a,d-c)); Z=np.full(n,float(z)); f=z+p
    V=np.stack([np.c_[a,c,Z],np.c_[b,c,Z],np.c_[b,d,Z],np.c_[a,d,Z],np.c_[a+bv,c+bv,f],np.c_[b-bv,c+bv,f],np.c_[b-bv,d-bv,f],np.c_[a+bv,d-bv,f]],1).reshape(-1,3)
    F=np.array([[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]); FF=(F[None]+8*np.arange(n)[:,None,None]).reshape(-1,3)
    tt=np.repeat(t,8)[:,None]*(np.ones(3) if tint is None else np.asarray(tint)*np.ones(3))
    # one shared set of corners per stone with normals leaning out: rounded, worn edges at a third of the vertices
    sx=np.array([-1,1,1,-1.]); sy=np.array([-1,-1,1,1.]); N8=np.r_[np.c_[sx,sy,np.full(4,.75)],np.c_[sx*.22,sy*.22,np.ones(4)]]; N8/=np.linalg.norm(N8,axis=1)[:,None]; m.add(mat,V,FF,N=np.tile(N8,(n,1)),UV=V[:,:2],tint=tt)
def voussoirs(m,mat,g,n=11,w=.55,proud=.09,z=0,tint=None,seed=0,keyed=False):
    """ring of wedge stones round the arched top of an opening"""
    if not m.near: return
    x0,y0,x1,y1=g.bounds; cx=(x0+x1)/2; r=(x1-x0)/2; cy=y1-r; rng=np.random.default_rng(seed)
    if m.cine:      # cut one by one, uneven, some in two parts
        n=max(5,int(round(pi*r/(.30 if r>.7 else .2)))) if n>7 else n; q=np.cumsum(rng.uniform(.7,1.35,n+1)); q=(q-q[0])/(q[-1]-q[0])*pi; j=.006/r; P_=lambda t,R: (cx+R*np.cos(t),cy+R*np.sin(t)); smat='stone_pietraforte' if mat in(PF,'trim_pietraforte') else mat; tt=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)
        for i in range(n):
            a,b=q[i]+j,q[i+1]-j; R=r+w*(1.0+(.25*np.sin((a+b)/2) if keyed else 0))*rng.uniform(.90,1.08); tn=tt*(quarry(rng,.3) if mat in(PF,'trim_pietraforte') else rng.uniform(.88,1.08)); s=rng.uniform(.4,.6); two=[(r,R)] if rng.random()<.85 or w<.4 else [(r,r+(R-r)*s-.007),(r+(R-r)*s+.007,R)]
            for r0,r1 in two: rec(m,smat,[P_(a,r0),P_(a,r1),P_(b,r1),P_(b,r0)],z,proud*rng.uniform(.75,1.2),'rustic' if proud>.10 else 'ashlar',tn,int(rng.integers(1<<30)))
        return
    for i in range(n):
        a,b=pi*i/n+.008,pi*(i+1)/n-.008; R=r+w*(1.0 if not keyed else 1.0+.25*np.sin((a+b)/2)); g_=Polygon([(cx+r*np.cos(a),cy+r*np.sin(a)),(cx+R*np.cos(a),cy+R*np.sin(a)),(cx+R*np.cos(b),cy+R*np.sin(b)),(cx+r*np.cos(b),cy+r*np.sin(b))]); t_=rng.uniform(.88,1.1)*(np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)); d=proud*rng.uniform(.8,1.2)
        if proud>.15: boss_poly(m,mat,g_.buffer(-.012),z,d,t_,rng)
        else: m.extrude(mat,g_,z,z+d,tint=t_,smooth=False)
def jambs(m,mat,g,rng,w=.26,z=0):
    """dressed stones round an opening in a film wall: long and short ones up the sides, wedges or a lintel on top"""
    x0,y0,x1,y1=g.bounds; arch=len(g.exterior.coords)>6; W=x1-x0; ys=y1-W/2 if arch else y1; y=y0; smat='stone_pietraforte' if mat in(PF,'trim_pietraforte') else mat; sd=lambda: int(rng.integers(1<<30)); tn=lambda: quarry(rng,.2)*1.04
    while y<ys-.02:
        h=min(rng.uniform(.22,.42),ys-y); h=ys-y if ys-y-h<.12 else h
        for s in(-1,1): q=w*rng.uniform(.8,1.0); e=x0 if s<0 else x1; c=[(e,y+.005),(e+s*q,y+.005),(e+s*q,y+h-.005),(e,y+h-.005)]; rec(m,smat,c if s>0 else c[::-1],z,rng.uniform(.012,.032),'ashlar',tn(),sd())
        y+=h
    if arch:
        cx=(x0+x1)/2; r=W/2; n=max(5,int(pi*(r+w/2)/.24)|1); t=np.linspace(0,pi,n+1)+np.r_[0,rng.normal(0,.03,n-1),0]
        for a,b in zip(t[:-1],t[1:]): a+=.008; b-=.008; R=r+w*rng.uniform(.86,1.0); k=np.linspace(b,a,3); rec(m,smat,[(cx+r*np.cos(a),ys+r*np.sin(a)),(cx+R*np.cos(a),ys+R*np.sin(a)),(cx+R*np.cos((a+b)/2),ys+R*np.sin((a+b)/2)),(cx+R*np.cos(b),ys+R*np.sin(b)),(cx+r*np.cos(b),ys+r*np.sin(b)),(cx+r*np.cos((a+b)/2),ys+r*np.sin((a+b)/2))],z,rng.uniform(.015,.035),'ashlar',tn(),sd())
    else: rec(m,smat,[(x0-w,y1+.005),(x1+w,y1+.005),(x1+w*.9,y1+w),(x0-w*.9,y1+w)],z,.035,'ashlar',tn(),sd())
def shutters(m,x,y,w,h,z,open_=.0,rng=None,mat='wood_dark'):
    """solid board shutters, partly open"""
    if not m.near: return
    for s in(-1,1):
        with m.push(T(x+s*w/2,y,z),RY(-s*open_)):
            a,b=sorted((0,-s*w/2)); n=3
            for i in range(n): m.box(mat,a+(b-a)*i/n+.006,.02,-.02,a+(b-a)*(i+1)/n-.006,h-.02,.02,tint=.8+.3*((i*7+int(x*13))%5)/5)
            for q in(.18,.8): m.box(mat,a+.03,h*q,.02,b-.03,h*q+.09,.045,tint=.7)
def small_window(m,x,y,w,h,style,rng,ops,stone=ST,z=0):
    """returns after adding the opening to ops; style rect|arch"""
    g=rect(x,y,w,h) if style=='rect' else round_arch(x,y,w,h,8); ops.append(dict(g=g,depth=.28,frame=(stone,.16,.05) if m.near else None))
    if m.near:
        m.box(stone,x-w/2-.2,y-.14,0,x+w/2+.2,y,.16)
        r=rng.random()
        if r<.55 and style=='rect': shutters(m,x,y,w,h,.02 if r<.35 else -.12,rng.choice([0,.0,1.9,2.4,2.8]) if r<.35 else 0,rng)
        elif r<.8 and style=='rect':   # oiled linen on a frame
            m.box('cloth_awning',x-w/2+.05,y+.04,-.2,x+w/2-.05,y+h-.04,-.18,tint=(.78,.68,.46)); m.box('wood_dark',x-.025,y,-.18,x+.025,y+h,-.15); m.box('wood_dark',x-w/2,y+h*.55,-.18,x+w/2,y+h*.55+.05,-.15)
def house(m,W,D,H,seed,front='z',floors=None,jetty=None,mat=None,shop=None,roof='gable',back=True,blind=(),loggia=False):
    """ordinary house, x 0..W, front on z=0 facing +z, depth D behind. party walls closed"""
    rng=np.random.default_rng(seed); fl=floors or max(2,int(round(H/3.7))); mat=mat or PLA[rng.integers(len(PLA))]; t=rng.uniform(.78,1.08)*np.array([1,rng.uniform(.95,1.0),rng.uniform(.86,.98)]); jetty=(rng.random()<.22 if jetty is None else jetty); shop=(rng.random()<.6 if shop is None else shop)
    gh=4.2 if fl>1 else H; fh=(H-gh)/max(fl-1,1); J=.75 if jetty else 0; low=PF if rng.random()<.55 else mat
    ops=[]
    if shop:
        n=max(1,int(W/3.1)); 
        for i in range(n):
            x=(i+.5)*W/n; g=round_arch(x,.0,min(2.3,W/n-.7),3.3,8) if i or n==1 else round_arch(x,0,1.35,2.9,8); ops.append(dict(g=g,depth=.4,back='wood_dark' if rng.random()<.5 else GD)); 
            if m.near: voussoirs(m,PF,g,9,.38,.05,seed=seed+i)
            if m.near and g.bounds[2]-g.bounds[0]>1.6: m.box(ST,g.bounds[0]+.0,.0,-.1,g.bounds[2]-.55,.95,.22)      # stone counter
    else: ops.append(dict(g=round_arch(W*rng.uniform(.3,.7),0,1.3,2.8,8),depth=.35,back='wood_dark',leaves=True)); 
    if not shop and W>4: small_window(m,W*.15+.4,2.0,.7,.8,'rect',rng,ops)
    m_low=sbox(0,-1.5,W,gh); wall(m,low,m_low,ops,tint=t if low==mat else 1.0)
    if low==PF and m.near: blocks(m,PF,sbox(0,0,W,gh),[o['g'].buffer(.4) for o in ops],seed=seed,proud=(.01,.035),bl=(.4,1.0))
    ops=[]; n=max(1,int(round(W/2.5))); style='arch' if rng.random()<.35 else 'rect'; ww=rng.uniform(.8,1.05)
    with m.push(T(0,0,J)):
        for f in range(1,fl):
            y=gh+(f-1)*fh; hh=min(1.75,fh*.52) if f<fl-1 or fl<4 else min(1.1,fh*.4)
            if loggia and f==fl-1: continue
            for i in range(n):
                if rng.random()<.1: continue
                small_window(m,(i+.5)*W/n+rng.uniform(-.1,.1)*(2.6 if m.cine else 1),y+fh*.27+(rng.uniform(-.14,.14) if m.cine else 0),ww*(rng.uniform(.85,1.12) if m.cine else 1),hh*(rng.uniform(.82,1.08) if m.cine else 1),style,rng,ops)
        top=gh+(fl-2)*fh if loggia and fl>2 else H
        if m.cine: putlogs(rng,W,gh+.5,top-.4,ops,pitch=2.4,row=1.9,keep=.5)
        wall(m,mat,sbox(0,gh,W,top),ops,tint=t)
        if top<H:      # open drying loggia (altana) under the eaves
            m.box(mat,0,top,-.3,W,top+.95,0,tint=t); q=max(2,int(W/2.2)); 
            for i in range(q+1): column(m,ST,.15+i*(W-.3)/q,-.15,top+.95,H-.18,.13,seg=8,cap='doric') if m.near else m.box(ST,.05+i*(W-.3)/q,top,-.25,.25+i*(W-.3)/q,H,-.05)
            m.box('wood_dark',0,H-.18,-.3,W,H,0); m.box(GD,0,top,-3.0,W,H,-2.9,skip='kb'); m.quad(mat,(.02,top,-.02),(.02,top,-2.9),(.02,H,-2.9),(.02,H,-.02),tint=t*.9); m.quad(mat,(W-.02,top,-2.9),(W-.02,top,-.02),(W-.02,H,-.02),(W-.02,H,-2.9),tint=t*.9); m.quad('wood_dark',(0,H-.19,-2.9),(W,H-.19,-2.9),(W,H-.19,0),(0,H-.19,0)); m.quad('paving_brick',(0,top+.01,0),(W,top+.01,0),(W,top+.01,-2.9),(0,top+.01,-2.9))
        for y in ((gh,) if m.near else ()): m.box(ST,0,y-.02,-J,W,y+.12,.05,skip='k')
        if J: 
            m.quad(mat,(0,gh,0),(0,gh,-J),(W,gh,-J),(W,gh,0),tint=t*.8)
            if m.near:
                for i in range(int(W/1.2)+1): x=.12+i*(W-.24)/max(1,int(W/1.2)); m.add('wood_dark',[(x-.09,gh,-.02),(x+.09,gh,-.02),(x+.09,gh-1.0,-J),(x-.09,gh-1.0,-J),(x-.09,gh-.2,-.02),(x+.09,gh-.2,-.02)],[[0,1,5],[0,5,4],[4,5,2],[4,2,3]]); m.add('wood_dark',[(x-.09,gh,-.02),(x-.09,gh-.2,-.02),(x-.09,gh-1.0,-J),(x-.09,gh,-J),(x+.09,gh,-.02),(x+.09,gh-.2,-.02),(x+.09,gh-1.0,-J),(x+.09,gh,-J)],[[0,2,1],[0,3,2],[4,5,6],[4,6,7]])
            for x,s in((0,-1),(W,1)): P=[(x,gh,0),(x,H,0),(x,H,-J),(x,gh,-J)]; m.add(mat,P,[[0,2,1],[0,3,2]] if s>0 else [[0,1,2],[0,2,3]],tint=t)
    if m.near:      # side and back walls with their own faces: old window holes walled up, beam holes, plaster gone here and there
        for a,b,h0 in (((W,0),(W,-D),-1.5),((W,-D),(0,-D),-1.5),((0,-D),(0,0),-1.5)):
            LL=np.hypot(b[0]-a[0],b[1]-a[1]); o=[]
            with m.push(wallframe(a,b,0)):
                r2=np.random.default_rng(seed+int(LL*10)+a[0].__hash__()%7)
                for f in range(1,fl):
                    for _ in range(r2.integers(0,3)): q=rect(r2.uniform(1,LL-1),gh+(f-1)*fh+fh*.35,r2.uniform(.4,.75),r2.uniform(.5,1.1)); (o.append(dict(g=q,depth=.1 if r2.random()<.4 else .3,back='brick_medieval' if r2.random()<.3 else GD)) if not any(z_['g'].buffer(.4).intersects(q) for z_ in o) and LL>3 else None)
                putlogs(r2,LL,2.5,H-.5,o,pitch=2.9,row=2.1,keep=.35); wall(m,mat,sbox(0,h0,LL,H),o,tint=t*.95)
        if J: [m.quad(mat,*q,tint=t) for q in (((0,gh,-J),(0,gh,0),(0,H,0),(0,H,-J)),((W,gh,0),(W,gh,-J),(W,H,-J),(W,H,0)))] if False else None
    else: m.box(mat,0,-1.5,-D,W,H,-.31,tint=t*.95,skip='ftb' ); 
    k=.32; rise=k*(D+J)/2; zc=(J-D)/2; ov=rng.uniform(.6,.95)
    if roof=='gable': gable(m,0,W,-D,J,H,rise,ov,'roof_coppo',mat,rover=.12)
    elif roof=='hip': hiprect(m,0,W,-D,J,H,k*min(W,D+J)/2,ov,'roof_coppo')
    else: slope(m,[(-.1,H-ov*k*.6,J+ov),(W+.1,H-ov*k*.6,J+ov),(W+.1,H+k*.6*(D+J),-D),(-.1,H+k*.6*(D+J),-D)]); m.add(mat,[(0,H,J),(0,H,-D),(0,H+k*.6*(D+J),-D)],[[0,2,1]]); m.add(mat,[(W,H,J),(W,H,-D),(W,H+k*.6*(D+J),-D)],[[0,1,2]]); m.quad(mat,(W,H,-D),(0,H,-D),(0,H+k*.6*(D+J),-D),(W,H+k*.6*(D+J),-D))
    if m.near:
        n=int(W/.55); 
        for i in range(n+1): x=.08+i*(W-.16)/n; dy=k*ov; m.add('wood_dark',[(x-.05,H-.02,J),(x+.05,H-.02,J),(x+.05,H-dy-.02,J+ov-.05),(x-.05,H-dy-.02,J+ov-.05),(x-.05,H-.16,J),(x+.05,H-.16,J),(x+.05,H-dy-.13,J+ov-.05),(x-.05,H-dy-.13,J+ov-.05)],[[4,7,6],[4,6,5],[7,3,2],[7,2,6],[4,0,3],[4,3,7],[1,5,6],[1,6,2]])
        if rng.random()<.6: chimney(m,W*rng.uniform(.2,.8),H+rise*.55,zc-rng.uniform(.8,1.6),rng)
        for i in range(rng.integers(0,3)): x=rng.uniform(.4,W-.4); y=gh+rng.uniform(.3,.6); m.tube('iron',[(x,y,J),(x,y+.05,J+.35),(x,y+.3,J+.42)],.02,4)
    return H+rise
def chimney(m,x,y,z,rng):
    w,d,h=.55,.45,rng.uniform(1.0,1.7); m.box('brick_medieval',x-w/2,y-1.2,z-d/2,x+w/2,y+h,z+d/2,skip='b'); m.box('brick_medieval',x-w/2-.06,y+h,z-d/2-.06,x+w/2+.06,y+h+.08,z+d/2+.06)
    for sx in(-1,1): m.box('brick_medieval',x+sx*w*.36-.06,y+h+.08,z-d/2,x+sx*w*.36+.06,y+h+.38,z+d/2,skip='b')
    slope(m,[(x-w/2-.08,y+h+.38,z+d/2+.05),(x+w/2+.08,y+h+.38,z+d/2+.05),(x+w/2+.08,y+h+.52,z),(x-w/2-.08,y+h+.52,z)],thick=.04) if False else m.box('roof_coppo',x-w/2-.08,y+h+.38,z-d/2-.06,x+w/2+.08,y+h+.46,z+d/2+.06)
def row(m,a,b,seed,depth=11,hr=(10,17),wr=(4.8,8.2),**k):
    """terrace of houses along a->b (left to right seen from the street)"""
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.hypot(*(b-a)); rng=np.random.default_rng(seed); x=0
    with m.push(wallframe(a,b,0)):
        while x<L-1:
            w=min(rng.uniform(*wr),L-x); 
            if L-x-w<3.5: w=L-x
            H=rng.uniform(*hr)
            with m.push(T(x,0,-rng.uniform(0,.25))): house(m,w,depth*rng.uniform(.85,1.05),H,int(rng.integers(1<<30)),roof=rng.choice(['gable','gable','gable','lean']),loggia=rng.random()<.16,**k)
            x+=w
def putlogs(rng,L,y0,y1,ops,pitch=2.6,row=1.75,size=.15,keep=.8,edge=.45):
    """square holes left by the scaffold beams, one row to a lift; some walled up again. adds to ops, returns the open ones"""
    out=[]; y=y0+rng.uniform(.3,1.0); n=max(2,int(round((L-2*edge)/pitch))+1); xs=np.linspace(edge,L-edge,n)
    while y<y1-.4:
        for x in xs:
            if rng.random()>keep: continue
            w=size*rng.uniform(.8,1.25); g=rect(x+rng.normal(0,.09),y+rng.normal(0,.05),w,w*rng.uniform(.95,1.4))
            if any((o['g'] if isinstance(o,dict) else o).buffer(.16).intersects(g) for o in ops): continue
            ops.append(dict(g=g,depth=.42,back='interior',hole=True)); out.append(g)
        y+=row*rng.uniform(.85,1.2)
    return out
def bracket(m,x,y,rng,mat=PF,out=.42,w=.24,h=.36):
    """stone bracket that once carried a timber gallery: hooked nose, often broken"""
    k=rng.uniform(.45,1.0) if rng.random()<.3 else 1; o=out*k*rng.uniform(.9,1.08); w*=rng.uniform(.88,1.12); q=[(-.1,0),(o*.45,.02),(o*.82,h*.38),(o,h*.62),(o*.98,h),(o*.62,h*1.0),(o*.58,h*.86),(-.1,h*.9)] if k==1 else [(-.1,0),(o*.5,.03),(o*.9,h*.4),(o*.7,h*.7),(o*.8,h*.95),(-.1,h*.92)]
    with m.push(T(x+w/2,y,0),RY(pi/2)): m.extrude(mat,Polygon([(-a,b) for a,b in q]),-w,0,tint=rng.uniform(.75,1.05),back=True,smooth=False)
def tower_house(m,W,D,H,seed=0,mat=PF,top='flat',windows=True,crown=False,gallery=None,base=0):
    """medieval family tower cut down to H; centred at the origin. brackets and beam holes of the lost timber galleries, scaffold holes, doors high up, some walled"""
    rng=np.random.default_rng(seed); p=[(-W/2,D/2),(W/2,D/2),(W/2,-D/2),(-W/2,-D/2)]; lv=[]; y=rng.uniform(5.2,6.4)
    while y<H-3.4: lv.append(y); y+=rng.uniform(3.6,5.2)
    for i in range(4):
        a,b=np.array(p[i]),np.array(p[(i+1)%4]); L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            ops=[]; br=[]
            if i%2==0 or rng.random()<.5: ops.append(dict(g=round_arch(L*rng.uniform(.42,.58),0,min(1.5,L*.36),rng.uniform(3.0,3.6),12),depth=.8,back='wood_dark',leaves=True))
            if windows:
                for k,y in enumerate(lv):
                    r=rng.random(); x=L*rng.uniform(.30,.70); door=k<3 and rng.random()<.45      # doors opened on to the galleries
                    if r<.16: continue
                    h=rng.uniform(1.9,2.25) if door else rng.uniform(1.1,1.6); w=rng.uniform(.78,.95) if door else rng.uniform(.45,.8); g=round_arch(x,y,w,h,12) if rng.random()<.7 else rect(x,y,w,h); shut=rng.random()<.22
                    ops.append(dict(g=g,depth=.14 if shut else .75,back=('brick_medieval' if rng.random()<.6 else 'stone_rubble') if shut else GD))
            if m.near:
                for y in lv:
                    if rng.random()<.25: continue
                    for x in np.linspace(L*.13,L*.87,3 if L>4.6 else 2):
                        if rng.random()<.14: continue
                        x+=rng.normal(0,.10); yy=y-.55+rng.normal(0,.04); g=rect(x,yy+.52,.20*rng.uniform(.9,1.15),.24)
                        if any(o['g'].buffer(.12).intersects(g.buffer(.1).union(rect(x,yy,.3,.4))) for o in ops): continue
                        ops.append(dict(g=g,depth=.5,back='interior',hole=True)); br.append((x,yy))
                if m.cine or L<9: putlogs(rng,L,3.0,H-1.2,ops,keep=.62 if m.cine else .3)
            wall(m,mat,sbox(0,-2,L,H),ops); ks=[o['g'].buffer(.02 if o.get('hole') else .27 if m.cine else .02) for o in ops]+[rect(x,y,.26,.36) for x,y in br]; blocks(m,mat,sbox(0,base,L,H),ks,seed=seed+i,proud=(.006,.030),ch=(.3,.5),bl=(.45,1.2),film=((.19,.36),(.24,.86)))
            if base: blocks(m,mat,sbox(0,0,L,base),ks,seed=seed+i+40,proud=(.004,.014),ch=(.50,.70),bl=(.8,1.9),bevel=.012,joint=.010,film=((.48,.66),(.7,1.8)))      # large smooth blocks below
            if m.near:
                for o in ops:
                    if not o.get('hole') and m.cine: jambs(m,mat,o['g'],rng)
                for x,y in br: bracket(m,x,y,rng,mat)
    if crown:
        for i in range(4): a,b=np.array(p[i]),np.array(p[(i+1)%4]); corbel_table(m,mat,a,b,H-1.8,1.8,.6,1.2,nxt=p[(i+2)%4]); 
        q=[(x+.6*np.sign(x),z+.6*np.sign(z)) for x,z in p]; m.prism(mat,q,H-.1,H+.1); [merlons(m,mat,q[i],q[(i+1)%4],H+.1,1.0,.8,1.4,.45,base=.9) for i in range(4)]
    elif top=='roof': hiprect(m,-W/2,W/2,-D/2,D/2,H,min(W,D)*.16,.5)
    else: m.prism(mat,p,H-.6,H-.5); [m.box(mat,*q) for q in ((-W/2,H-.5,D/2-.4,W/2,H+.5,D/2),(-W/2,H-.5,-D/2,W/2,H+.5,-D/2+.4),(-W/2,H-.5,-D/2,-W/2+.4,H+.5,D/2),(W/2-.4,H-.5,-D/2,W/2,H+.5,D/2))]
def stepsill(m,mat,pts,n,rise=.17,run=.34,y=0):
    """n steps round plan polygon pts (outside walked)"""
    for i in range(n):
        g=Polygon(pts).buffer((n-1-i)*run,join_style=2); c=np.array(g.exterior.coords)[:-1]; m.prism(mat,c,y+i*rise-(1.0 if i==0 else 0),y+(i+1)*rise)
def beam_gronda(m,a,b,y,out=1.6,mat='wood_dark'):
    """deep Florentine timber eaves on carved brackets under a roof edge"""
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.hypot(*(b-a)); n=int(L/.9)
    with m.push(wallframe(a,b,y)):
        if m.near:
            for i in range(n+1): x=.1+i*(L-.2)/n; m.box(mat,x-.08,-.3,0,x+.08,-.06,out*.92,skip='k'); m.box(mat,x-.08,-.55,0,x+.08,-.3,out*.5,skip='k')
        m.box(mat,0,-.06,0,L,.02,out)
