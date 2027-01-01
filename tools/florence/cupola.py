"""Flat clay tiles, marble ribs and the walkway of Brunelleschi's dome, piece by piece. Measured in the owner's photographs from the campanile and
the lantern: tile 0.37 m wide with 0.43 m showing, columns straight up the face, three rows of three round lights in dark stone frames."""
from lib import *
TILE='tile_flat'         # one plain fired tile, no joints drawn; uv: each tile inside its own cell of 0.74 x 0.86 m
FIELD='tile_flat_field'  # the same clay with the tiles drawn in: u from the middle line of the face, v up the slope from the foot
BED='wall_plaster_grey'  # lime and dirt in the open joints
def nz(u,s,seed): return vnoise(np.c_[np.ravel(u),np.ravel(s),np.zeros(np.size(u))],1.,seed).reshape(np.shape(u))
CLAY=np.array([.72,.70,.69])      # the surface itself (src/world/florence/own.js) holds the colour; here only how bright
def tones(rng,n,cu,cs,seed):
    """tone of every tile: a lottery between kiln colours, pulled together in patches as centuries of mending leave them"""
    patch=nz(cu/2.6,cs/3.4,seed)*.6+nz(cu/.9,cs/1.3,seed+3)*.4; r=rng.random(n); d=np.clip((.62-patch)*.55,-.06,.20)      # d: more dark tiles here
    K=np.array([[1.0,.93,.88],[.80,.75,.73],[.54,.53,.57],[.36,.38,.44],[1.20,1.10,1.0]])[np.where(r<.004+d*.30,3,np.where(r<.015+d*.9,2,np.where(r<.28+d*1.8,1,np.where(r>.95,4,0))))]      # one even brown; dark ones only where a patch is dark
    return (1+(K-1)*.5)*rng.uniform(.93,1.07,(n,1))*(.90+.20*patch)[:,None]*.76*CLAY
def tiles(m,pos,hw,S_,du=.37,dv=.43,seed=0,holes=(),drip=(),edge=.0,lift=.034,shade=None,mat=None,start=0.):
    """pos(u,s) -> points, outward normals on the face; hw(s) half width. holes: (u,s,half size) cut out; drip: (u,s,width,length,strength) rain stains below openings"""
    mat=mat or TILE; rng=np.random.default_rng(seed); nr=int(np.ceil((S_-start)/dv)); U0=[];U1=[];V0=[];CU=[]
    for j in range(nr):
        s0=start+j*dv; h=max(hw(s0),hw(min(s0+dv,S_))); c=np.arange(-int(h/du)-1,int(h/du)+1); ph=rng.normal(0,.006); U0.append(c*du+ph); U1.append((c+1)*du+ph); V0.append(np.full(len(c),s0)); CU.append(c)
    u0,u1,s0=map(np.concatenate,(U0,U1,V0)); cu=(u0+u1)/2; keep=np.abs(cu)-du/2<np.interp(s0,*(lambda g:(g,[hw(x) for x in g]))(np.linspace(start,S_,60)))-.02
    for hu,hs,hr in holes: keep&=~((np.abs(cu-hu)<hr)&(s0+dv/2>hs-hr)&(s0+dv/2<hs+hr))
    keep&=rng.random(len(u0))>.0022; u0,u1,s0,cu=u0[keep],u1[keep],s0[keep],cu[keep]; n=len(u0); g=np.linspace(start,S_,80); W=np.array([hw(x) for x in g])
    kv=np.array([0,.14,.82,1.0]) if m.cine else np.array([0,1.]); ku=np.array([0,.5,1.]) if m.cine else np.array([0,1.]); nv,nu=len(kv),len(ku); lap=.05
    j0=rng.normal(0,.007,n)-(rng.random(n)<.006)*rng.uniform(.03,.12,n); gap=.0055+rng.random(n)*.004; rot=rng.normal(0,.007,n); h0=lift+rng.normal(0,.005,n)+(rng.random(n)<.03)*rng.uniform(.005,.02,n); roll=rng.normal(0,.004,n); bow=rng.normal(.002,.0025,n)
    s=s0[:,None,None]+j0[:,None,None]+kv[None,:,None]*(dv+lap); s=np.broadcast_to(s,(n,nv,nu)).copy(); u=(u0+gap)[:,None,None]+(u1-u0-2*gap)[:,None,None]*ku[None,None,:]; u=np.broadcast_to(u,(n,nv,nu)).copy()
    u+=rot[:,None,None]*(s-s0[:,None,None]-dv/2); s-=rot[:,None,None]*(u-cu[:,None,None])
    chip=(rng.random((n,2))<.045)*rng.uniform(.015,.07,(n,2)); s[:,0,0]+=chip[:,0]; s[:,0,-1]+=chip[:,1]; s[:,0]+=rng.normal(0,.002,(n,nu)); s=np.clip(s,start-.12,S_)
    lim=np.interp(s,g,W)-edge; cut=np.abs(u)>lim; u=np.clip(u,-lim,lim)
    v=kv[None,:,None]; h=h0[:,None,None]*(1-v)+.004*v+roll[:,None,None]*(ku[None,None,:]*2-1)*(1-v)+bow[:,None,None]*(1-(ku[None,None,:]*2-1)**2)*(1-.6*v)
    P,N=pos(u.ravel(),s.ravel()); P=P+N*h.ravel()[:,None]; P=P.reshape(n,nv,nu,3); N=N.reshape(n,nv,nu,3)
    T=tones(rng,n,cu,s0,seed)
    st=np.ones((n,nv,nu)); streak=nz(u/.42,s/9.,seed+7); st*=1-.30*np.clip((streak-.56)*3.2,0,1)                         # rain lines down the whole face
    near=np.clip(1-(lim-np.abs(u))/1.5,0,1); st*=1-.26*near*nz(u/.8,s/3.2,seed+9)*1.5                                      # damp along the ribs
    for du_,ds,w,L,k in drip:
        d=ds-s; w_=w*(1+.35*(nz(u/.3,s/1.1,seed+11)-.5)*2)*(1-.45*np.clip(d/L,0,1)); a=np.clip(1.25-np.abs(u-du_)/w_*1.05,0,1)*(d>0)*np.clip(1-d/(L*(.6+.8*nz(u/.21,s*0,seed+12))),0,1)**.6; st*=1-k*np.clip(a,0,1)
    if shade is not None: st*=shade(u,s)
    C=T[:,None,None,:]*(1-(1-st)[...,None]*np.array([1.0,.93,.88])); C=np.clip(C*(1+.05*(nz(u/.11,s/.13,seed+13)-.5))[...,None],.05,2)
    uv=np.stack([np.clip(u-u0[:,None,None],.002,du-.002)*.37/du+.74*rng.integers(0,512,(n,1,1)),np.clip(s-s0[:,None,None],-.018,.82)*.43/dv+.02+.86*rng.integers(0,512,(n,1,1))],-1)
    # top plate
    nn=np.cross(np.gradient(P,axis=2),np.gradient(P,axis=1)); nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9); sg=np.sign((nn*N).sum(-1,keepdims=True)); sg[sg==0]=1; nn*=sg
    dead=(u.max((1,2))-u.min((1,2)))<.03; ok=~dead; P,N,C,uv,nn,h=P[ok],N[ok],C[ok],uv[ok],nn[ok],np.broadcast_to(h,(n,nv,nu))[ok]; n=len(P)
    id_=np.arange(nv*nu).reshape(nv,nu); q=np.stack([id_[:-1,:-1],id_[:-1,1:],id_[1:,1:],id_[1:,:-1]],-1).reshape(-1,4); f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); a=P[0,0,0],P[0,0,-1],P[0,-1,-1]
    if np.cross(a[1]-a[0],a[2]-a[0])@N[0,0,0]<0: f=f[:,::-1]
    F=(f[None]+np.arange(n)[:,None,None]*nv*nu).reshape(-1,3); m.add(mat,P.reshape(-1,3),F,N=nn.reshape(-1,3),UV=uv.reshape(-1,2),tint=C.reshape(-1,3))
    if not m.near: return
    # the broken edges: butt and two flanks, down to the bed
    def skirt(A,Nn,Cc,Uv,Hh):       # A (n,k,3) along the rim
        k=A.shape[1]; B=A-Nn*(np.minimum(Hh+.004,.034))[...,None]; PP=np.concatenate([A,B],1); CC=np.concatenate([Cc*.80,Cc*.42],1); UU=np.concatenate([Uv,Uv],1); e=np.arange(k-1); f=np.vstack([np.c_[e,e+1,e+k+1],np.c_[e,e+k+1,e+k]]); return PP,CC,UU,f
    for A,Nn,Cc,Uv,Hh,out in((P[:,0],N[:,0],C[:,0],uv[:,0],h[:,0],P[:,0,0]-P[:,-1,0]),(P[:,:,0],N[:,:,0],C[:,:,0],uv[:,:,0],h[:,:,0],P[:,0,0]-P[:,0,-1]),(P[:,:,-1],N[:,:,-1],C[:,:,-1],uv[:,:,-1],h[:,:,-1],P[:,0,-1]-P[:,0,0])):
        PP,CC,UU,f=skirt(A,Nn,Cc,Uv,Hh); k=PP.shape[1]; w=(np.cross(PP[:,f[:,1]]-PP[:,f[:,0]],PP[:,f[:,2]]-PP[:,f[:,0]]).sum(1)*out).sum(); f=f if w>=0 else f[:,::-1]
        F=(f[None]+np.arange(n)[:,None,None]*k).reshape(-1,3); m.add(mat,PP.reshape(-1,3),F,UV=UU.reshape(-1,2),tint=CC.reshape(-1,3))
def bed(m,pos,hw,S_,seed=0,start=0.,step=1.2,tint=None,cols=None,holes=()):
    """what shows in the joints: old lime, soot and dust. holes (u, s, radius): the bed stops at their edge, and behind the small ones without a stone frame it is dark"""
    g=np.linspace(start-.1,S_,max(3,int((S_-start)/step))); k=cols or(9 if m.near else 3); W=np.array([hw(max(x,start)) for x in g]); uu=np.linspace(-1,1,k); u=uu[None]*W[:,None]; s=np.repeat(g[:,None],k,1); tf=lambda u,s:(.08+.11*nz(u/1.3,s/2.,seed+20))[...,None]*np.array([1.,.96,.88]) if m.cine else CLAY*((.90+.20*nz(u/2.6,s/3.4,seed))[...,None]) if tint is None else tint(u,s)*CLAY
    mt=BED if m.cine else FIELD; P,N=pos(u.ravel(),s.ravel()); G=(P-N*.004); a=np.cross(G[1]-G[0],G[k]-G[0])@N[0]; q=np.arange(len(g)*k).reshape(len(g),k); Q=np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]],-1).reshape(-1,4); keep=np.ones(len(Q),bool); U,S=u.ravel(),s.ravel()
    for c,(hu,hs,hr) in enumerate(holes):
        hit=[f for f in np.nonzero(keep)[0] if abs(S[Q[f]].mean()-hs)<step and Polygon(np.c_[U[Q[f]],S[Q[f]]]).intersects(circle(hu,hs,hr,20))]; cell=unary_union([Polygon(np.c_[U[Q[f]],S[Q[f]]]) for f in hit]); keep[hit]=False; cut=cell.difference(circle(hu,hs,hr,20))
        for w in [x[1:] for x in holes_pending(holes,c,cell)]: cut=cut.difference(circle(w[0],w[1],w[2],20))
        for h in getattr(cut,'geoms',[cut]):
            if h.area<1e-4: continue
            V,F=tri(h); V=np.asarray(V); p,n=pos(V[:,0],V[:,1]); p=p-n*.004; f=np.asarray(F); x=np.cross(p[f[0,1]]-p[f[0,0]],p[f[0,2]]-p[f[0,0]])@n[0]; m.add(mt,p,f if x>0 else f[:,::-1],N=n,UV=V,tint=tf(V[:,0],V[:,1]))
        if hr<.2:      # a lost tile: one looks into the dark between the shells
            t=np.linspace(0,2*pi,13); p,n=pos(hu+1.9*hr*np.cos(t),hs+1.9*hr*np.sin(t)); o=np.cross(p[1]-p[0],p[2]-p[0])@n[0]; f=np.array([(0,i,i+1) for i in range(1,11)]); m.add('interior',p-n*.14,f if o>0 else f[:,::-1],N=n)
    F=np.r_[Q[keep][:,[0,1,2]],Q[keep][:,[0,2,3]]]; F=F if a>0 else F[:,::-1]; m.add(mt,G,F,N=N,UV=np.stack([U,S],-1),tint=tf(u,s).reshape(-1,3))
def holes_pending(holes,c,cell): return [(0,)+tuple(h) for i,h in enumerate(holes) if i!=c and cell.intersects(circle(*h,20))]
def light(m,pos,u,s,seed,half=.47,r=.21):
    """a round opening in a square frame of dark stone, let in flush with the tiles"""
    rng=np.random.default_rng(seed); p,n=pos(np.array([u,u,u+.5]),np.array([s,s+.5,s])); o=p[0]; y=p[1]-o; y/=np.linalg.norm(y); x=p[2]-o; x/=np.linalg.norm(x); z=np.cross(x,y); 
    if z@n[0]<0: x=-x; z=-z
    M=np.eye(4); M[:3,0],M[:3,1],M[:3,2],M[:3,3]=x,y,z,o; t=rng.uniform(.62,.85)*np.array([1.,.97,.9]); h=half
    with m.push(M):
        q=lambda: rng.normal(0,.018); g=Polygon([(-h+q(),-h+q()),(h+q(),-h+q()),(h+q(),h+q()),(-h+q(),h+q())]); c=circle(rng.normal(0,.02),.02+rng.normal(0,.02),r*rng.uniform(.93,1.08),20 if m.cine else 10); m.extrude('stone_serena',g.difference(c),-.06,.075,tint=t,smooth=False)
        m.reveal('stone_serena',c.exterior.coords,-.75,.075,tint=t*.45); m.poly('stone_serena',c,-.75,tint=.05)
def rib(m,line,w0,w1,L,seed):
    """white marble rib in single blocks: two weathered slabs that meet on the crest, on a body a hand narrower. line(s) -> crest base point, outward n, side e, up the rib t"""
    rng=np.random.default_rng(seed); wd=lambda s:w0+(w1-w0)*s/L; MB='marble_white'; cold=np.array([1.26,1.24,1.24])
    def tint(a,s,k,blk):         # a -1..1 across; grey runs along the rib, black in the crest joint and under the lip
        r=nz(a*2.6+seed,s/2.8,seed)*.6+nz(a*7.+seed,s/1.1,seed+1)*.4; dark=np.clip((r-.53)*7.,0,1)*.80; dark=np.maximum(dark,np.clip(1-np.abs(a)/.10,0,1)*(.35+.5*nz(a*0,s/1.7,seed+2))); dark=np.maximum(dark,np.clip((nz(a*1.2,s/.5,seed+4)-.62)*4,0,1)*.4)
        warm=np.clip((nz(a*1.5,s/1.6,seed+5)-.55)*3,0,1); c=blk*(cold*(1-dark)[...,None]+np.array([.17,.18,.175])*dark[...,None]); return np.clip(c*(1-warm[...,None]*np.array([.03,.10,.20]))*k,.05,2)
    for sg in(-1,1):
        s=-.05; 
        while s<L:
            l=min(rng.uniform(.75,1.55),L+.02-s); blk=rng.uniform(.88,1.08); g=.006+rng.random()*.008; ns=max(3,int(l/.16)) if m.cine else 1; na=7 if m.cine else 2
            v=np.linspace(s+g,s+l-g,ns+1); a=np.linspace(0,1,na+1); A,V=np.meshgrid(a,v); hw=wd(V)/2; lat=.008+A*(hw-.008); dz=rng.normal(0,.005); hgt=.66-.10*A**1.6+dz
            ch=np.clip((nz(V/.16,V*0,seed+30+sg)-.66)*4,0,1)*(.055 if rng.random()<.13 else .006); lat-=ch*(A>.99); hgt=hgt-(ch*.5+.012)*(A>.99)-.01*(A<.01)       # broken arris
            end=np.zeros_like(V); end[0]=end[-1]=1; hgt-=end*(.006+.022*np.clip((nz(A*5,V*9,seed+40)-.68)*4,0,1)); hgt+=(nz(A*hw/.25,V/.3,seed+41)-.5)*.014
            p,n,e=line(V.ravel()); P=(p+n*hgt.ravel()[:,None]+e*(sg*lat).ravel()[:,None]).reshape(ns+1,na+1,3); C=tint(sg*A,V,1.,blk); UV=np.stack([sg*lat+seed*1.7,V],-1); fl=np.cross(P[0,1]-P[0,0],P[1,0]-P[0,0])@n[0]<0; m.grid(MB,P,UV=UV,tint=C,flip=fl)
            # outer face of the slab, its two ends, and the crest joint
            R_=P[:,-1]; nR=n.reshape(ns+1,na+1,3)[:,-1]; eR=e.reshape(ns+1,na+1,3)[:,-1]; D=R_-nR*.20-eR*sg*.02; G=np.stack([R_,D],1); m.grid(MB,G,UV=np.stack([np.stack([V[:,0],V[:,0]*0],-1),np.stack([V[:,0],V[:,0]*0-.2],-1)],1),tint=np.stack([C[:,-1]*.92,C[:,-1]*.60],1),flip=(np.cross(G[0,1]-G[0,0],G[1,0]-G[0,0])@eR[0]*sg)<0,smooth=False)
            if m.near:
                for q,sn in((0,-1),(-1,1)): X=P[q]; Y=X-n.reshape(ns+1,na+1,3)[q]*.12; G=np.stack([X,Y],0); t=P[-1,0]-P[0,0]; m.grid(MB,G,tint=np.stack([C[q]*.55,C[q]*.25],0),flip=(np.cross(G[0,1]-G[0,0],G[1,0]-G[0,0])@t*sn)<0,smooth=False)
            s+=l
        # body under the slabs
        v=np.linspace(-.05,L,int(L/.3) if m.cine else 40 if m.near else 9); b=np.array([.50,.499,.30,.10,-.35]); B,V=np.meshgrid(b,v); p,n,e=line(V.ravel()); hw=(wd(V)/2-.075+.02*(B<.2))*(B<.4995)
        P=(p+n*B.ravel()[:,None]+e*(sg*hw).ravel()[:,None]).reshape(len(v),5,3); C=tint(sg*(.4+B),V,.80,1.)*np.where(B>.4995,.35,1.)[...,None]; m.grid(MB,P,UV=np.stack([V,B],-1),tint=C,flip=(np.cross(P[0,2]-P[0,1],P[1,1]-P[0,1])@e[0]*sg)<0,smooth=False)
def rough_block(m,mat,x0,y0,z0,x1,y1,z1,rng,j=.02,tint=1.,skip='kb',drop=0.,top=None):
    """hewn block with corners that are not quite true; drop lowers the front edge of its top"""
    P=np.array([(x0,y0,z1),(x1,y0,z1),(x1,y1-drop,z1),(x0,y1-drop,z1),(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)])+rng.normal(0,j,(8,3)); Q={'f':(0,1,2,3),'k':(5,4,7,6),'r':(1,5,6,2),'l':(4,0,3,7),'t':(3,2,6,7),'b':(4,5,1,0)}
    for k,q in Q.items():
        if k in skip: continue
        t=np.ones((4,3))*tint; 
        if k=='t' and top is not None: t*=np.array([1.35*top,1.35*top,top,top])[:,None]       # black with lichen, a little cleaner where the rain drips off the edge
        m.add(mat,P[list(q)],[[0,1,2],[0,2,3]],tint=t)
def main_dome(m,F2,CR,SP,OFF,corner,FT=None):
    R=OFF+27.0; FT=SP if FT is None else FT; SF=R*np.arcsin((FT-SP)/R)      # the shell springs at SP; the tiles begin higher, at FT, over the band of bare masonry
    rt=6.1; a1=np.arccos((OFF+rt)/R); S1=R*a1; TOP=SP+np.sqrt(R*R-(OFF+rt)**2); c8,s8=np.cos(pi/8),np.sin(pi/8); hwc=lambda s:(R*np.cos(s/R)-OFF)*s8
    for i in range(8):
        th=i*pi/4; d=np.array([np.sin(th),0,np.cos(th)]); e=np.array([np.cos(th),0,-np.sin(th)]); rng=np.random.default_rng(1420+i); sd=100*i+7
        def pos(u,s,d=d,e=e,sd=sd):
            # the face: a cylinder strip between two ribs, bellied outward by a hand, its courses hung like a slack rope, with the waviness of hand-laid work
            hw=np.maximum(hwc(np.clip(s,0,S1)),.5); f=np.clip(1-(u/hw)**2,0,1); q=s-.16*f*np.sin(np.clip(s/S1,0,1)*pi)-.02*f; a=q/R; x=R*np.cos(a)-OFF
            bel=f*(.11*np.sin(np.clip(s/S1,0,1)*pi)**.7+.0)+(nz(u/2.3,s/3.1,sd)-.5)*.07+(nz(u/.8,s/.9,sd+1)-.5)*.018; n=d[None]*(np.cos(a)/1.)[:,None]*1.0+np.array([[0,1.,0]])*np.sin(a)[:,None]*c8; n/=np.linalg.norm(n,axis=1)[:,None]
            return d[None]*(x*c8)[:,None]+e[None]*u[:,None]+np.array([[0,1.,0]])*(SP+R*np.sin(a))[:,None]+n*bel[:,None],n
        rows=((.115,3),(.385,3),(.725,3)); H=[];Dp=[]
        for fr,cnt in rows:
            s=SF+(S1-SF)*fr+rng.normal(0,.12); w=hwc(s)
            for c in range(cnt): u=(c-1)*w*.56+rng.normal(0,.08); H.append((u,s,.40)); Dp.append((u,s-.3,.60,rng.uniform(5.,13.),rng.uniform(.40,.70)))
        small=[(rng.uniform(-.8,.8)*hwc(s),s) for s in SF+rng.uniform(.18,.95,9)*(S1-SF)]        # hooks for scaffolds and lost tiles: small dark holes
        door=i in(6,2); hol=H+[(u,s,.16) for u,s in small]+([(0,SF+.55,.75),(0,SF+1.3,.75)] if door else [])
        hw_=lambda s:hwc(min(max(s,0),S1))-.50*(1.05-.45*s/S1)
        def stain(u,s,Dp=Dp,sd=sd):      # the same soot below the openings, on the drawn tiles of the near model
            st=(.90+.20*nz(u/2.6,s/3.4,sd))*(1-.16*np.clip((nz(u/.9,s/9.,sd+7)-.5)*3.,0,1))
            for du_,ds,w,L,k in Dp: d=ds-s; st=st*(1-k*.8*np.clip(1.3-np.abs(u-du_)/(w*1.1),0,1)*(d>0)*np.clip(1-d/L,0,1)**.6)
            return st[...,None]*np.ones(3)
        if m.cine: bed(m,pos,hw_,S1,sd,start=SF,holes=[(u,s,.24) for u,s,_ in H]+[(u,s,.19) for u,s in small]); tiles(m,pos,hw_,S1,seed=sd,start=SF,holes=hol,drip=Dp+[(u,s,.16,rng.uniform(.8,2.5),.5) for u,s in small]); [light(m,pos,h[0],h[1],sd+k) for k,h in enumerate(H)]
        else:
            bed(m,pos,lambda s:hwc(min(max(s,0),S1)),S1,sd,start=SF,step=.8 if m.near else 5.,tint=stain if m.near else None,cols=33 if m.near else None)
            if m.near: [light(m,pos,h[0],h[1],sd+k) for k,h in enumerate(H)]
        # the walkway at the foot: a shelf of sloping slabs, black with lichen on top and pale and broken at the edge
        with m.push(RY(th)):
            hf=CR*s8; z0=hwc(SF)*c8/s8-.35; z1=F2+.42; x=-hf+.8
            if m.near:
                for q in np.arange(-hf+1.0,hf-.9,.9): rough_block(m,'stone_travertine',q-.10,FT-.72,F2-.45,q+.10,FT-.40,F2+.22+rng.normal(0,.02),rng,.012,tint=rng.uniform(.5,.8),skip='k')
            while x<hf-.8:
                w=rng.uniform(.8,1.7) if m.near else 4.; x2=min(x+w,hf-.8); x2=hf-.8 if hf-.8-x2<.4 else x2; tn=rng.uniform(.85,1.1)
                ey=rng.normal(0,.035); o=rng.normal(0,.05); rough_block(m,'stone_travertine',x+.008,FT-.42+ey,z0,x2-.008,FT+.10+ey,z1+o,rng,.022,tint=tn*np.array([1.0,1.0,1.02]),skip='k',drop=.20,top=rng.uniform(.09,.17))
                x=x2
            if door:       # the little door from the stair between the shells to the walkway
                with m.push(T(0,FT+.02,z1-.35)):
                    o=round_arch(0,0,.72,1.75,8); fr=Polygon([(-.62,-.45),(.62,-.45),(.62,1.62)]+[(.70*np.cos(t),1.62+.36*np.sin(t)) for t in np.linspace(.0,pi,9)]+[(-.62,1.62)])
                    m.extrude('marble_aged',fr.buffer(0).difference(o),-1.1,0,tint=np.array([1.05,1.08,1.12]),smooth=False); m.reveal('marble_aged',o.exterior.coords,-.9,0,tint=.6); m.poly('interior',o,-.9,tint=.3)
                    m.tube('marble_aged',[(.74*np.cos(t),1.64+.40*np.sin(t),.02) for t in np.linspace(0,pi,10)],.07,6)
    for i in range(8):
        k=corner(i,1.0); d=np.array([k[0],0,k[1]]); e=np.array([d[2],0,-d[0]])
        def line(s,d=d,e=e): a=(s+SF)/R; n=d[None]*np.cos(a)[:,None]+np.array([[0,1.,0]])*np.sin(a)[:,None]; return d[None]*(R*np.cos(a)-OFF)[:,None]+np.array([[0,1.,0]])*(SP+R*np.sin(a))[:,None],n,np.repeat(e[None],len(s),0)
        rib(m,line,2.0,1.12,S1-SF+.2,50+i)
        rng=np.random.default_rng(60+i)
        with m.push(RY(pi/8+i*pi/4),T(0,FT,R*np.cos(SF/R)-OFF+.10)):       # two stones under the foot of the rib: a smaller one with a sooty top, a wider one with a lip
            c=np.array([.92,.93,.97]); o=CR-(R*np.cos(SF/R)-OFF)-.10      # o: from the foot of the shell to the corner of the drum
            rough_block(m,'marble_aged',-1.08,-.1,-1.6,1.08,2.35,.80,rng,.02,tint=c*.95,skip='kb',drop=.30,top=.2); rough_block(m,'marble_aged',-1.18,1.05,-1.6,1.18,1.20,.90,rng,.015,tint=c*.85,skip='k'); rough_block(m,'marble_aged',-1.16,2.12,-1.6,1.16,2.28,.88,rng,.015,tint=c*.9,skip='k',drop=.03)
            rough_block(m,'marble_aged',-1.28,-1.6,-1.6,1.28,-.10,o+.12,rng,.02,tint=c*1.02,skip='kb'); rough_block(m,'marble_aged',-1.38,-.27,-1.6,1.38,-.06,o+.24,rng,.015,tint=c*.9,skip='k'); rough_block(m,'stone_serena',-1.15,-1.82,-1.6,1.15,-1.6,o,rng,.03,tint=.5,skip='k')
    return TOP,rt
