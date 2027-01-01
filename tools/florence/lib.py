"""Mesh library for the Florence landmarks. Metres. Builder frame: x right (east), y up, z towards the viewer (south).
Every primitive takes a material name from docs/CONTRACT.md. UV0 is metres. Colour = tint/2 (RGB) + ambient occlusion (A)."""
import numpy as np, shapely, shapely.affinity, shapely.prepared, json, os, subprocess, struct, sys, zlib
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
pi=np.pi
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(HERE+'/../..')
RAW=os.environ.get('FLO_DATA','/home/user/data/florence')
OUT=ROOT+'/data/florence/landmarks'
# ---------------------------------------------------------------- transforms
def T(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
def RY(a): c,s=np.cos(a),np.sin(a); m=np.eye(4); m[0,0]=c;m[0,2]=s;m[2,0]=-s;m[2,2]=c; return m
def RX(a): c,s=np.cos(a),np.sin(a); m=np.eye(4); m[1,1]=c;m[1,2]=-s;m[2,1]=s;m[2,2]=c; return m
def RZ(a): c,s=np.cos(a),np.sin(a); m=np.eye(4); m[0,0]=c;m[0,1]=-s;m[1,0]=s;m[1,1]=c; return m
def S(x,y=None,z=None): return np.diag([x,x if y is None else y,x if z is None else z,1.0])
def wallframe(a,b,y=0):
    """Frame whose x runs a->b (plan points in x,z), z points to the RIGHT-hand side of travel seen from above with z south, i.e. outward for a
    building walked with its outside on the viewer's side: from outside, a is the left end and b the right end."""
    a=np.asarray(a,float); b=np.asarray(b,float); d=(b-a)/np.linalg.norm(b-a)
    m=np.eye(4); m[:3,0]=(d[0],0,d[1]); m[:3,1]=(0,1,0); m[:3,2]=np.cross(m[:3,0],m[:3,1]); m[:3,3]=(a[0],y,a[1]); return m
class Mesh:
    def __init__(s,lod=0): s.lod=lod; s.near=lod<=0; s.cine=lod<0; s.d={}; s.M=np.eye(4); s.stack=[]; s.tint=np.ones(3); s.recs=[]; s.planes=[]; s.hip=False; s.fall=1.0; s.glass=True; s.pane=None; s.drips=[]; s.wear=0.; s.sparse=1.; s.foot=None; s.place=None; s.runs=[]; s.wears=None; s.courses=None
    def drip(s,x0,x1,y,L=2.4,k=.8,z=0.):
        """rain runs down the wall from this edge of the plane z (patina.py). k<0: a band of black crust from here L metres down"""
        if s.near: f=lambda x:(s.M@[x,y,z,1])[:3]; s.drips.append((f(x0),f(x1),s.M[:3,2].copy(),L,k))
    def push(s,*ms):
        s.stack.append(s.M.copy())
        for m in ms: s.M=s.M@m
        return s
    def pop(s): s.M=s.stack.pop()
    def __enter__(s): return s
    def __exit__(s,*a): s.pop()
    def add(s,mat,P,F,N=None,UV=None,tint=None):
        P=np.asarray(P,float).reshape(-1,3); F=np.asarray(F,int).reshape(-1,3)
        if len(F)==0: return
        tint=np.ones(3) if tint is None else np.asarray(tint,float)*np.ones(3) if np.ndim(tint)<2 else np.asarray(tint,float)
        if N is None:   # flat shading
            P=P[F].reshape(-1,3); 
            if UV is not None: UV=np.asarray(UV,float)[F].reshape(-1,2)
            if tint.ndim==2: tint=tint[F].reshape(-1,3)
            n=np.cross(P[1::3]-P[0::3],P[2::3]-P[0::3]); l=np.linalg.norm(n,axis=1); ok=l>1e-9; n=n/np.maximum(l,1e-12)[:,None]
            if not ok.all():
                k=np.repeat(ok,3); P=P[k]; UV=None if UV is None else UV[k]; tint=tint if tint.ndim==1 else tint[k]; n=n[ok]
            N=np.repeat(n,3,0); F=np.arange(len(P)).reshape(-1,3)
            if len(P)==0: return
        else: N=np.asarray(N,float); N=N/np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
        if UV is None:
            up=np.where(np.abs(N[:,1:2])>0.999,[[0,0,-1.]],[[0,1.,0]]); u=np.cross(up,N); u/=np.maximum(np.linalg.norm(u,axis=1),1e-9)[:,None]; v=np.cross(N,u)
            UV=np.c_[(P*u).sum(1),(P*v).sum(1)]
        R=s.M[:3,:3]; det=np.linalg.det(R)
        P=P@R.T+s.M[:3,3]; N=N@np.linalg.inv(R); N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
        if det<0: F=F[:,::-1]
        C=np.broadcast_to(tint*s.tint,(len(P),3)).copy()
        L=s.d.setdefault(mat,[]); L.append((P,N,np.asarray(UV,float),C,F))
    # ------------------------------------------------------------ flat pieces
    def quad(s,mat,a,b,c,d,tint=None,uv=None): s.add(mat,[a,b,c,d],[[0,1,2],[0,2,3]],UV=uv,tint=tint)
    def box(s,mat,x0,y0,z0,x1,y1,z1,tint=None,skip='',bev=0):
        if x1<x0:x0,x1=x1,x0
        if y1<y0:y0,y1=y1,y0
        if z1<z0:z0,z1=z1,z0
        P=[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)]
        Q={'f':(0,1,2,3),'k':(5,4,7,6),'r':(1,5,6,2),'l':(4,0,3,7),'t':(3,2,6,7),'b':(4,5,1,0)}
        F=[t for k,q in Q.items() if k not in skip for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3]))]
        s.add(mat,P,F,tint=tint)
    def poly(s,mat,g,z=0,tint=None,plane='xy',flip=False):
        """fill a shapely (multi)polygon, in the xy plane at depth z facing +z, or in the xz plane at height z facing up (y=z)"""
        if g.is_empty: return
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon' or q.area<1e-5: continue
            V,F=tri(q)
            if plane=='xy': P=np.c_[V[:,0],V[:,1],np.full(len(V),z)]; 
            else: P=np.c_[V[:,0],np.full(len(V),z),V[:,1]]; F=F[:,::-1]
            if flip: F=F[:,::-1]
            s.add(mat,P,F,tint=tint)
    def reveal(s,mat,ring,z0,z1,tint=None,smooth=True,closed=True,outward=False):
        """strip along a 2D outline between depth z1 (front) and z0 (back); faces the inside of the ring unless outward"""
        c=np.asarray(ring,float); 
        if closed and np.allclose(c[0],c[-1]): c=c[:-1]
        if closed and area2(c)<0: c=c[::-1]
        n=len(c); nx=np.roll(c,-1,0) if closed else c[1:]; e=(nx-(c if closed else c[:-1])); L=np.linalg.norm(e,axis=1); k=L>1e-6; 
        A=(c if closed else c[:-1])[k]; Bb=nx[k]; e=e[k]/L[k][:,None]; nn=np.c_[-e[:,1],e[:,0]]  # inward normal for ccw
        if outward: nn=-nn
        m=len(A); na=nn.copy(); nb=nn.copy()
        if smooth and m>2:
            pv=np.roll(nn,1,0); nt=np.roll(nn,-1,0); ca=(pv*nn).sum(1)>0.75; cb=(nt*nn).sum(1)>0.75
            if not closed: ca[0]=False; cb[-1]=False
            na[ca]=(nn+pv)[ca]; nb[cb]=(nn+nt)[cb]
        u=np.r_[0,np.cumsum(L[k])]
        P=np.concatenate([np.c_[A,np.full(m,z1)],np.c_[Bb,np.full(m,z1)],np.c_[Bb,np.full(m,z0)],np.c_[A,np.full(m,z0)]])
        N=np.concatenate([np.c_[na,np.zeros(m)],np.c_[nb,np.zeros(m)],np.c_[nb,np.zeros(m)],np.c_[na,np.zeros(m)]])
        UV=np.concatenate([np.c_[u[:-1],np.full(m,z1)],np.c_[u[1:],np.full(m,z1)],np.c_[u[1:],np.full(m,z0)],np.c_[u[:-1],np.full(m,z0)]])
        i=np.arange(m); F=np.concatenate([np.c_[i,i+3*m,i+2*m],np.c_[i,i+2*m,i+m]]) 
        g=np.cross(P[F[0,1]]-P[F[0,0]],P[F[0,2]]-P[F[0,0]])
        if (g*N[F[0,0]]).sum()<0: F=F[:,::-1]
        s.add(mat,P,F,N,UV,tint)
    def extrude(s,mat,g,z0,z1,tint=None,back=False,smooth=True,side=None):
        """solid from a polygon in xy, front at z1"""
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon': continue
            s.poly(mat,q,z1,tint); 
            if back: s.poly(mat,q,z0,tint,flip=True)
            s.reveal(side or mat,q.exterior.coords,z0,z1,tint,smooth,outward=True)
            for h in q.interiors: s.reveal(side or mat,h.coords,z0,z1,tint,smooth)
    def prism(s,mat,pts,y0,y1,tint=None,top=True,bottom=False,topmat=None,smooth=False):
        """vertical prism from plan points (x,z)"""
        with s.push(np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]])):   # local xy -> x,-z ; local z -> y
            g=Polygon([(p[0],-p[1]) for p in pts])
            if not g.is_valid: g=g.buffer(0)
            if top: s.poly(topmat or mat,g,y1,tint)
            if bottom: s.poly(mat,g,y0,tint,flip=True)
            s.reveal_v(mat,np.array(shapely.get_coordinates(g.exterior)),y0,y1,tint,smooth)
    def reveal_v(s,mat,ring,z0,z1,tint,smooth):   # outward side strip with v vertical (uv natural)
        c=ring[:-1]; 
        if area2(c)<0: c=c[::-1]
        a=c; b=np.roll(c,-1,0); e=b-a; L=np.linalg.norm(e,axis=1); k=L>1e-6; a=a[k]; b=b[k]; e=e[k]/L[k][:,None]; nn=np.c_[e[:,1],-e[:,0]]; m=len(a); na=nn.copy(); nb=nn.copy()
        if smooth: 
            pv=np.roll(nn,1,0); nt=np.roll(nn,-1,0); ca=(pv*nn).sum(1)>0.75; cb=(nt*nn).sum(1)>0.75; na[ca]=(nn+pv)[ca]; nb[cb]=(nn+nt)[cb]
        u=np.r_[0,np.cumsum(L[k])]; z=lambda v:np.full(m,float(v))
        P=np.concatenate([np.c_[a,z(z0)],np.c_[b,z(z0)],np.c_[b,z(z1)],np.c_[a,z(z1)]]); N=np.concatenate([np.c_[q,z(0)] for q in (na,nb,nb,na)])
        UV=np.concatenate([np.c_[u[:-1],z(z0)],np.c_[u[1:],z(z0)],np.c_[u[1:],z(z1)],np.c_[u[:-1],z(z1)]]); i=np.arange(m)
        s.add(mat,P,np.concatenate([np.c_[i,i+m,i+2*m],np.c_[i,i+2*m,i+3*m]]),N,UV,tint)
    # ------------------------------------------------------------ swept mouldings
    def sweep(s,mat,prof,path,closed=False,tint=None,caps=True,smooth=False):
        """prof: (out, up) points from the bottom at the wall to the top at the wall. path: plan points (x,z) walked with the OUTSIDE on the +z side
        of wallframe, or 3D points. Corners are mitred."""
        pth=np.asarray(path,float); 
        if pth.shape[1]==2: pth=np.c_[pth[:,0],np.zeros(len(pth)),pth[:,1]]
        if closed and np.allclose(pth[0],pth[-1]): pth=pth[:-1]
        prof=np.asarray(prof,float); n=len(pth); m=len(prof)
        nxt=np.roll(pth,-1,0)-pth; 
        if not closed: nxt[-1]=nxt[-2]
        d=nxt.copy(); d[:,1]=0; d/=np.maximum(np.linalg.norm(d,axis=1),1e-9)[:,None]; o=np.cross(d,[0,1.,0]); po=np.roll(o,1,0)
        if not closed: po[0]=o[0]
        mi=o+po; mi/=np.maximum((mi*o).sum(1),0.25)[:,None]
        R=pth[:,None,:]+mi[:,None,:]*prof[None,:,0,None]+np.array([0,1.,0])*prof[None,:,1,None]   # n,m,3
        u=np.r_[0,np.cumsum(np.linalg.norm(nxt,axis=1))]; pv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]
        ns=n if closed else n-1
        for j in range(m-1):
            i=np.arange(ns); i2=(i+1)%n; a=R[i,j];b=R[i2,j];c=R[i2,j+1];e=R[i,j+1]
            P=np.stack([a,b,c,e],1).reshape(-1,3); UV=np.stack([np.c_[u[i],np.full(ns,pv[j])],np.c_[u[i+1],np.full(ns,pv[j])],np.c_[u[i+1],np.full(ns,pv[j+1])],np.c_[u[i],np.full(ns,pv[j+1])]],1).reshape(-1,2)
            q=4*i[:,None]; F=np.concatenate([q+[0,1,2],q+[0,2,3]])
            s.add(mat,P,F,UV=UV,tint=tint)
        if caps and not closed:
            if m>2 and len({(round(a_,5),round(b_,5)) for a_,b_ in prof})>2:
                g_=Polygon(prof); g_=g_ if g_.is_valid else g_.buffer(0)
                for r,w_ in ((R[0],-d[0]),(R[-1],d[-1])):
                    for h_ in (g_.geoms if hasattr(g_,'geoms') else [g_]):
                        if h_.geom_type!='Polygon' or h_.area<1e-7: continue
                        V2,F=tri(h_); ix=[int(np.argmin(np.hypot(prof[:,0]-v[0],prof[:,1]-v[1]))) for v in V2]; V=r[ix]; nn=sum(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]) for f in F); s.add(mat,V,F if nn@w_>0 else np.asarray(F)[:,::-1],tint=tint)
    # ------------------------------------------------------------ round things
    def lathe(s,mat,prof,seg=16,a0=0,a1=2*pi,tint=None,smooth=True,flute=0,scale=(1,1),inside=False):
        """prof: (r,y) bottom to top around the y axis; a=0 is +z (towards the viewer), growing to +x"""
        prof=np.asarray(prof,float); m=len(prof); th=np.linspace(a0,a1,seg+1); dp=np.diff(prof,axis=0); L=np.linalg.norm(dp,axis=1); 
        keep=L>1e-7
        v=np.r_[0,np.cumsum(L)]; rr=max(prof[:,0].max(),1e-3)
        sn,cs=np.sin(th)*scale[0],np.cos(th)*scale[1]
        fn=np.c_[dp[:,1],-dp[:,0]]/np.maximum(L,1e-9)[:,None]
        for j in range(m-1):
            if not keep[j]: continue
            n0=fn[j].copy(); n1=fn[j].copy()
            if smooth:
                if j>0 and keep[j-1] and fn[j]@fn[j-1]>0.55: n0=fn[j]+fn[j-1]
                if j<m-2 and keep[j+1] and fn[j]@fn[j+1]>0.55: n1=fn[j]+fn[j+1]
            P=[];N=[];UV=[]
            for q,nn in ((j,n0),(j+1,n1)):
                r,y=prof[q]; P.append(np.c_[r*sn,np.full(seg+1,y),r*cs]); N.append(np.c_[nn[0]*np.sin(th)/scale[0],np.full(seg+1,nn[1]),nn[0]*np.cos(th)/scale[1]]); UV.append(np.c_[th*rr,np.full(seg+1,v[q])])
            i=np.arange(seg); k=seg+1; F=[]
            if prof[j,0]>1e-6: F.append(np.c_[i,i+1,i+1+k])
            if prof[j+1,0]>1e-6: F.append(np.c_[i,i+1+k,i+k])
            if F: F=np.concatenate(F); N=np.concatenate(N); s.add(mat,np.concatenate(P),F[:,::-1] if inside else F,-N if inside else N,np.concatenate(UV),tint)      # inside: a niche, seen from its hollow side
    def grid(s,mat,P,UV=None,tint=None,flip=False,smooth=True):
        """P (rows, cols, 3) surface; normal = d/dcol x d/drow (ccw seen from outside with rows going up)"""
        P=np.asarray(P,float); r,c=P.shape[:2]
        du=np.gradient(P,axis=1); dv=np.gradient(P,axis=0); N=np.cross(du,dv)
        i=np.arange((r-1)*c).reshape(r-1,c)[:,:-1].ravel(); F=np.concatenate([np.c_[i,i+1,i+1+c],np.c_[i,i+1+c,i+c]])
        if UV is None:
            u=np.concatenate([np.zeros((r,1)),np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=2),1)],1); v=np.concatenate([np.zeros((1,c)),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2),0)],0); UV=np.stack([u,v],2)
        if flip: N=-N; F=F[:,::-1]
        t=tint if tint is None or np.ndim(tint)<3 else np.asarray(tint).reshape(-1,3)
        s.add(mat,P.reshape(-1,3),F,N.reshape(-1,3) if smooth else None,np.asarray(UV).reshape(-1,2),t)
    def tube(s,mat,pts,r,seg=6,tint=None,caps=False):
        pts=np.asarray(pts,float); d=np.gradient(pts,axis=0); d/=np.maximum(np.linalg.norm(d,axis=1),1e-9)[:,None]
        ref=np.array([0,1.,0]) if abs(d[:,1]).mean()<0.8 and abs(d[:,1]).max()<.98 else np.eye(3)[int(np.argmin(abs(d).max(0)))]; u=np.cross(d,ref); u/=np.maximum(np.linalg.norm(u,axis=1),1e-9)[:,None]; w=np.cross(d,u)
        th=np.linspace(0,2*pi,seg+1); r=np.broadcast_to(r,(len(pts),)); 
        G=pts[:,None]+r[:,None,None]*(u[:,None]*np.cos(th)[None,:,None]+w[:,None]*np.sin(th)[None,:,None]); s.grid(mat,G,tint=tint)
        if caps:
            for g,fl in((G[0],-1),(G[-1],1)): s.add(mat,g[:-1],[[0,k,k+1][::fl] for k in range(1,seg-1)],tint=tint)
def area2(c): c=np.asarray(c); x,y=c[:,0],c[:,1]; return 0.5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)
def tri(q):
    import mapbox_earcut as E
    q=shapely.geometry.polygon.orient(q); rs=[np.array(q.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in q.interiors]
    try:
        G=shapely.constrained_delaunay_triangles(q); T3=np.array([np.array(t.exterior.coords)[:3] for t in G.geoms])[:,:,:2]; V=T3.reshape(-1,2)
        V,inv=np.unique(np.round(V,7),axis=0,return_inverse=True); F=inv.reshape(-1,3)
    except Exception:
        V=np.vstack(rs)[:,:2]; F=np.asarray(E.triangulate_float64(V,np.cumsum([len(r) for r in rs]).astype(np.uint32))).reshape(-1,3).astype(int)
    a=V[F[:,0]];b=V[F[:,1]];c=V[F[:,2]]; cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]); F[cr<0]=F[cr<0][:,::-1]
    return V,F[np.abs(cr)>1e-9]
# ---------------------------------------------------------------- opening outlines (2D, base centre at x,y)
def rect(x,y,w,h): return sbox(x-w/2,y,x+w/2,y+h)
def round_arch(x,y,w,h,n=14):
    """w wide, h total height"""
    r=w/2; a=np.linspace(0,pi,n+1); return Polygon([(x-r,y),(x+r,y)]+[(x+r*np.cos(t),y+h-r+r*np.sin(t)) for t in a])
def seg_arch(x,y,w,h,rise,n=10):
    R=(w*w/4+rise*rise)/(2*rise); a=np.arcsin(w/2/R); c=y+h-R; return Polygon([(x-w/2,y),(x+w/2,y)]+[(x+R*np.sin(t),c+R*np.cos(t)) for t in np.linspace(a,-a,n+1)])
def pointed(x,y,w,h,k=1.0,n=8):
    """pointed arch; k = radius / width (1 equilateral)"""
    R=k*w; cx=R-w/2; rise=np.sqrt(R*R-cx*cx); a=np.arccos(cx/R); yy=y+h-rise
    rgt=[(x-cx+R*np.cos(t),yy+R*np.sin(t)) for t in np.linspace(0,a,n+1)]; lft=[(2*x-p[0],p[1]) for p in rgt[::-1]][1:]
    return Polygon([(x-w/2,y),(x+w/2,y)]+rgt+lft)
def circle(x,y,r,n=32): return Polygon([(x+r*np.cos(t),y+r*np.sin(t)) for t in np.linspace(0,2*pi,n,endpoint=False)])
def foil(x,y,r,k=4,rot=0,n=8):
    """k-foil inscribed in a circle of radius r"""
    q=r/(1+np.sin(pi/k)) ; rr=r-q; return unary_union([circle(x+q*np.cos(2*pi*i/k+rot),y+q*np.sin(2*pi*i/k+rot),rr*1.02,n*2) for i in range(k)]+[circle(x,y,q*0.9,16)])
# ---------------------------------------------------------------- composite wall
MARBLE=('marble_white','marble_aged','marble_green','marble_pink')
def pieces(g,joint=.004,rng=None):
    """plain outlines without holes: an outline with holes is cut from hole to edge, as a mason would lay it"""
    out=[]; st=[q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon']
    while st:
        q=st.pop()
        if q.area<2e-4: continue
        if not len(q.interiors): out.append(q); continue
        h=max((Polygon(i) for i in q.interiors),key=lambda i:i.area); x0,y0,x1,y1=q.bounds; a,b,c,d=h.bounds; j=joint/2
        if (c-a)>=.75*(x1-x0) or (d-b)>=.75*(y1-y0) or h.area>.4*Polygon(q.exterior).area:      # a frame: two posts, and head and foot between them
            L=[sbox(x0-1,y0-1,a-j,y1+1),sbox(c+j,y0-1,x1+1,y1+1),sbox(a+j,(b+d)/2,c-j,y1+1),sbox(a+j,y0-1,c-j,(b+d)/2)]
        else: xm=(a+c)/2; L=[sbox(x0-1,y0-1,xm-j,y1+1),sbox(xm+j,y0-1,x1+1,y1+1)]
        for k in L: r=q.intersection(k); st+=[t for t in (r.geoms if hasattr(r,'geoms') else [r]) if t.geom_type=='Polygon']
    return out
def crust(m,mat,g,z,p,tint,rng,style='marble',run=None,joint=.004,spread=.05):
    """marble facing of a film model, piece by piece: each its own slab, tone and vein (stones.js), its face at z+p. run: (shortest, longest) piece"""
    import arch; t0=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3)
    for q in pieces(g,joint):
        x0,y0,x1,y1=q.bounds; W,H=x1-x0,y1-y0; L=[q]
        if run and max(W,H)>run[1]*1.15:
            c=[]; e=(x0,x1) if W>=H else (y0,y1); x=e[0]
            while e[1]-x>run[1]: x+=rng.uniform(*run); c.append(x)
            if c and e[1]-c[-1]<run[0]*.5: c.pop()
            ed=[e[0]-1]+c+[e[1]+1]; L=[]
            for u,v in zip(ed[:-1],ed[1:]): r=q.intersection(sbox(u+joint/2,y0-1,v-joint/2,y1+1) if W>=H else sbox(x0-1,u+joint/2,x1+1,v-joint/2)); L+=[t for t in (r.geoms if hasattr(r,'geoms') else [r]) if t.geom_type=='Polygon']
        for t in L:
            if t.area<2e-4: continue
            r=np.array(shapely.geometry.polygon.orient(t.simplify(.0015)).exterior.coords)[:-1]
            if len(r)>=3: arch.rec(m,mat,r,z,p+rng.normal(0,.0018),style,t0*rng.uniform(1-spread,1+spread),int(rng.integers(1<<30)))
def slabs(m,mat,face,z=0,tint=None,sw=1.25,sh=.86,top=1e9):
    """marble facing in the film models: separate slabs with open joints that wander a little, each cut from another block and not quite in one plane"""
    if not(m.cine and mat in MARBLE) or face.is_empty: return m.poly(mat,face,z,tint)
    from arch import n1
    x0,y0,x1,y1=face.bounds; rng=np.random.default_rng(int(abs(x0*7+y0*13+face.area*5)*10+abs(m.M[0,3]*31+m.M[2,3]*57))%99991); t0=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3); sd=int(rng.integers(9999))
    pf=shapely.prepared.prep(face); m.poly(mat,face,z-.045,t0*.35); Y=[y0]
    while Y[-1]<y1-.02:
        h=sh*rng.uniform(.62,1.35)
        if y1-Y[-1]-h<sh*.35: h=y1-Y[-1]
        Y.append(Y[-1]+h)
    ln=lambda i,x: Y[i]+(0 if i in(0,len(Y)-1) else .006*float(n1(x,sd+i,.7)+.4*n1(x,sd+i+50,2.3)))
    for i in range(len(Y)-1):
        x=x0-rng.uniform(0,sw*.7)
        while x<x1:
            L=sw*rng.uniform(.5,1.55); a,b=max(x,x0),min(x+L,x1); x+=L
            if b-a<.03: continue
            ta=0 if a==x0 else rng.normal(0,.003); tb=0 if b==x1 else rng.normal(0,.003); c=Polygon([(a+.002+ta,ln(i,a)+.002),(b-.002+tb,ln(i,b)+.002),(b-.002-tb,ln(i+1,b)-.002),(a+.002-ta,ln(i+1,a)-.002)])
            if not c.is_valid or c.is_empty: continue
            g=c if pf.contains(c) else c.intersection(face)
            if g.is_empty: continue
            crust(m,mat,g,z-.05,.05+rng.uniform(-.003,.003),t0*np.array([1,rng.uniform(.985,1.0),rng.uniform(.96,1.0)]),rng)
def relief(m,mat,g,z=0,tint=None,sunk=None):
    """one inlaid figure of a marble wall with its real depth: dark frames lie 2 to 3 cm back behind a raised white lip, thin lines a little back, small figures cut in and slightly swollen"""
    rng=np.random.default_rng(int(abs(g.area*977+g.bounds[0]*131+g.bounds[1]*37+m.M[0,3]*11+m.M[2,3]*17)*10)%(1<<31)); x0,y0,x1,y1=g.bounds; hole=g.geom_type=='Polygon' and len(g.interiors); w=g.area/max(g.length/2,1e-6)
    if mat in('marble_green','marble_aged') and hole and w>.07 and min(x1-x0,y1-y0)>.7:
        d=sunk if sunk is not None else rng.uniform(.020,.034); crust(m,mat,g,z-.075,.075-d,tint,rng,run=(.45,1.15),spread=.10)
        o=Polygon(g.exterior); q=Polygon(max(g.interiors,key=lambda i:Polygon(i).area)); js=2 if len(g.exterior.coords)<9 else 1; b=min(.052,w*.42)
        for k,(ring,pr) in enumerate(((o.buffer(b,join_style=js).difference(o),rng.uniform(.040,.055)),(q.difference(q.buffer(-b*.8,join_style=js)),rng.uniform(.026,.036)))):
            crust(m,'marble_white',ring,z-.03,.03+pr,None,rng,'bead',run=(.7,1.9),joint=.003)
    elif hole or w<.07: crust(m,mat,g,z-.05,.05-rng.uniform(.006,.012),tint,rng,run=(.4,1.0),spread=.09)
    else: crust(m,mat,g,z-.05,.05-rng.uniform(.002,.009),tint,rng,run=(.35,.9),spread=.12)
def blob(rng,cx,cy,rx,ry,n=None):
    """torn outline: no two alike, rough at every size down to a centimetre"""
    from arch import n1
    n=n or int(np.clip(2*pi*max(rx,ry)/.035,40,260)); a=np.linspace(0,2*pi,n,endpoint=False); sd=int(rng.integers(1<<20)); c=np.cos(a);s=np.sin(a); f=lambda k,q: .5*(n1(c*k+5,sd+q,1)+n1(s*k+9,sd+q+1,1))+.5*n1((c+s)*k,sd+q+2,1)*n1((c-s)*k,sd+q+3,1)
    r=1+.42*f(1.3,0)+.22*f(3.1,7)+.10*f(8,14)+.05*f(21,21); g=Polygon(np.c_[cx+c*r*rx,cy+s*r*ry]); return g if g.is_valid else g.buffer(0)
def fallen(m,mat,outline,face,cut,z,tint):
    """where the lime plaster has come away: low down where water climbs, at knocked corners, under sills, here and there a sheet higher up. Leaves a broken edge 2 cm deep and shows the rubble or brick behind"""
    import arch; x0,y0,x1,y1=outline.bounds; y0=max(y0,-.2) if y0<0<y1 else y0; W,H=x1-x0,y1-y0
    if W<1.2 or H<1.5: return face
    rng=np.random.default_rng((int(abs(m.M[0,3]*31+m.M[2,3]*17+m.M[1,3]*7+x0*13+W*101+H*37)*10)+7)%(1<<31)); B=[]; k=m.fall; low=y0<1.0+m.M[1,3]*0
    if low:
        x=x0+rng.uniform(-.5,1.5)
        while x<x1:
            w=rng.uniform(.4,1.9)
            if rng.random()<.62*k: B.append(blob(rng,x+w/2,y0+rng.uniform(-.1,.25),w/2,rng.uniform(.18,.85)))
            x+=w+rng.uniform(.1,2.4)
    for sx in(x0,x1):
        for _ in range(rng.poisson(H/7*k)): B.append(blob(rng,sx,rng.uniform(y0,y1),rng.uniform(.08,.30),rng.uniform(.15,.7)))
    for g in cut:
        a,b,c,d=g.bounds
        if rng.random()<.22*k: B.append(blob(rng,rng.uniform(a-.1,c+.1),b-rng.uniform(.1,.5),rng.uniform(.12,.45),rng.uniform(.12,.5)))
    for _ in range(rng.poisson(W*H/45*k)): r=.12+.55*rng.random()**2.2; B.append(blob(rng,rng.uniform(x0,x1),rng.uniform(y0,y1),r*rng.uniform(.8,1.8),r))
    if not B: return face
    keep=unary_union([c.buffer(.05) for c in cut]) if cut else None; L=unary_union(B).intersection(outline).intersection(sbox(x0-1,y0-2,x1+1,y1-.05)); L=L.difference(keep) if keep is not None else L; t0=np.ones(3) if tint is None else np.asarray(tint)*np.ones(3); under='brick_medieval' if rng.random()<.28 else 'stone_rubble'
    for g in (L.geoms if hasattr(L,'geoms') else [L]):
        if g.geom_type!='Polygon' or g.area<.004: continue
        m.reveal('wall_plaster_white',g.exterior.coords,z-.024,z,t0*.8,smooth=False); m.poly(under,g.buffer(.02),z-.024,t0*.86)
        if under=='stone_rubble' and g.area>.05: arch.blocks(m,'stone_rubble',g.buffer(-.012) if g.buffer(-.012).geom_type=='Polygon' and not g.buffer(-.012).is_empty else g,ch=(.10,.24),bl=(.14,.46),proud=(.002,.022),seed=int(rng.integers(1<<20)),z=z-.024,style='rubble',film=((.10,.24),(.14,.46)),joint=.022)
    return face.difference(L)
def glaze(m,g,z=0,style=None,seed=None):
    """leaded glass of a film model: every pane its own piece, tilted a little and slightly bowed, so each throws back another bit of sky; lead between them, iron bars in front.
    stained: painted pieces in panels, dull and dark from outside; rondel: small bull's-eye panes of the palaces"""
    x0,y0,x1,y1=g.bounds; W,H=x1-x0,y1-y0; rng=np.random.default_rng(int(abs(x0*31+y0*17+m.M[0,3]*7+m.M[2,3]*13+m.M[1,3])*10)%99991 if seed is None else seed); style=style or('stained' if g.area>1.4 else 'rondel')
    m.poly('iron',g.buffer(.004),z-.012,tint=(1.75,1.82,1.9)); pn=[]; q=[]
    if style=='rondel':
        r=rng.uniform(.047,.054); ry=r*1.74
        for j in range(int(H/ry)+2):
            for i in range(int(W/(2*r))+2): q.append(circle(x0+i*2*r+(j%2)*r,y0+j*ry,r-.003,9))
        for j in range(int(H/ry)+1):      # the little triangles between
            for i in range(int(W/(2*r))+2): c=(x0+i*2*r+(1-j%2)*r,y0+j*ry+ry*.5+(r*.29)*(1)); q.append(Polygon([(c[0]-.018,c[1]+.012),(c[0],c[1]-.018),(c[0]+.018,c[1]+.012)]))
    else:
        nb=max(2,int(round(H/rng.uniform(.62,.8)))); Y=np.linspace(y0,y1,nb+1); med=rng.integers(3)
        for a,b in zip(Y[:-1],Y[1:]):
            cy=(a+b)/2; R=min(W*.36,(b-a)*.46); cx=(x0+x1)/2; M_=circle(cx,cy,R,16) if med!=1 else foil(cx,cy,R*1.12,4,pi/4,5) if med==0 else Polygon([(cx-R,cy),(cx,cy-R),(cx+R,cy),(cx,cy+R)]); pts=np.c_[rng.uniform(x0-.05,x1+.05,int(W*(b-a)/.0105)+6),rng.uniform(a,b,int(W*(b-a)/.0105)+6)]
            cel=shapely.voronoi_polygons(shapely.MultiPoint(pts),extend_to=sbox(x0-1,a-1,x1+1,b+1)); band=sbox(x0-1,a+.006,x1+1,b-.006); inn=M_.buffer(-.004); out=band.difference(M_.buffer(.004))
            for c in cel.geoms: q+= [t for t in (c.intersection(inn),c.intersection(out)) if not t.is_empty]
    pg=shapely.prepared.prep(g.buffer(-.003)); V=[];N=[];C=[];F=[];o=0; pal=np.array([(1,1,1.05),(1.25,1.2,1.0),(.8,.95,1.3),(1.25,.8,.75),(.85,1.15,.85),(.7,.7,.75)])
    for t in q:
        for t in (t.geoms if hasattr(t,'geoms') else [t]):
            if t.geom_type!='Polygon' or t.area<6e-5: continue
            t=t if pg.contains(t) else t.intersection(g.buffer(-.003)); 
            for t in (t.geoms if hasattr(t,'geoms') else [t]):
                if t.geom_type!='Polygon': continue
                t=t.buffer(-.0032,join_style=2) if style!='rondel' else t
                if t.is_empty or t.geom_type!='Polygon' or t.area<4e-5: continue
                r=np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:-1]; c=np.array(t.centroid.coords[0]); d=r-c; tl=rng.normal(0,.028 if style=='stained' else .045,2); bow=rng.uniform(-.25,.5) if style=='stained' else 1.6; k=len(r)
                V.append(np.c_[np.vstack([r,c]),z+np.r_[d@tl,0]]); N.append(np.c_[-tl[0]+np.r_[d[:,0],0]*bow,-tl[1]+np.r_[d[:,1],0]*bow,np.ones(k+1)]); C.append(np.tile(pal[rng.integers(6)]*rng.uniform(.55,1.5) if style=='stained' else np.array([1.0,1.12,1.0])*rng.uniform(.7,1.7),(k+1,1))); i=np.arange(k); F.append(np.c_[i,(i+1)%k,np.full(k,k)]+o); o+=k+1
    if V: m.add('glass_dark',np.vstack(V),np.vstack(F),np.vstack(N),np.vstack(V)[:,:2],np.vstack(C))
    if H>.9:
        for y in np.arange(y0+rng.uniform(.4,.6),y1-.2,.68 if style=='stained' else .5):
            l=g.intersection(LineString([(x0-1,y),(x1+1,y)])); 
            for l in (l.geoms if hasattr(l,'geoms') else [l]):
                if l.geom_type=='LineString' and l.length>.12: a,b=l.bounds[0],l.bounds[2]; m.tube('iron',[(a-.02,y+rng.normal(0,.006),z+.022),((a+b)/2,y+rng.normal(0,.008),z+.03),(b+.02,y+rng.normal(0,.006),z+.022)],.010,4,tint=(1,.8,.65))
        if style=='stained' and W>.7:
            for x in np.linspace(x0,x1,max(2,int(W/.42))+1)[1:-1]: l=g.intersection(LineString([(x,y0-1),(x,y1+1)])); a,b=l.bounds[1],l.bounds[3]; m.tube('iron',[(x,a,z+.038),(x+rng.normal(0,.006),(a+b)/2,z+.042),(x,b,z+.038)],.009,4,tint=(1,.8,.65))
STATUES='/home/user/data/florence/statues/'; _ST={}
def thinner(name,k,n,_C={}):
    """a small copy of a statue for figures of a metre or less"""
    if (name,k,n) not in _C:
        import fast_simplification as fs; from scipy.spatial import cKDTree
        D=_ST[name]; V=D[f'nV{k}']; F=D[f'nF{k}']; a,b=fs.simplify(V.astype(np.float32),F.astype(np.int32),target_count=int(n),agg=6); b=b[np.unique(np.sort(b,1),axis=0,return_index=True)[1]]; _C[name,k,n]=(a.astype(float),b,D[f'nC{k}'][cKDTree(V).query(a)[1]])
    return _C[name,k,n]
def carved_figure(m,name,x,y,z,h=2.4,mat='marble_aged',ry=0,tint=1.,plain=None,seed=0,mir=False,mat2='gold',cut=None,flat=1.):
    """one of the named statues of statues.py, h = height of a standing man of its size. False when it has not been carved yet"""
    f=STATUES+name+'.npz'
    if not m.near or not os.path.exists(f): return False
    if name not in _ST: _ST[name]=dict(np.load(f))
    D=_ST[name]; L='c' if m.cine else 'n'
    with m.push(T(x,y,z),RY(ry),S(-h/1.8 if mir else h/1.8,h/1.8,h/1.8*flat)):
        for k,mt in((0,mat),(1,mat2)):
            if f'{L}V{k}' not in D: continue
            V=D[f'{L}V{k}'].astype(float); F=D[f'{L}F{k}'];
            if cut and L=='n' and len(F)>cut: V,F,C_=thinner(name,k,cut)
            else: C_=D[f'{L}C{k}']
            n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
            for i in range(3):
                for c in range(3): N[:,c]+=np.bincount(F[:,i],n[:,c],len(V))
            if name=='david' and k==1:      # the leaves of the garland are thinner than their own two faces: light them as one skin round the hips
                q=np.linalg.norm(N,axis=1); N=N/np.maximum(q,1e-12)[:,None]; g_=(V[:,1]>.72)&(V[:,1]<1.12); c_=V[g_].mean(0); r_=(V-c_)*[1,0,1]; r_/=np.maximum(np.linalg.norm(r_,axis=1),1e-6)[:,None]; N=np.where(g_[:,None],r_+N*.35+[0,.25,0],N); fn_=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); in_=g_[F].all(1)&((fn_*r_[F[:,0]]).sum(1)<0); F=np.where(in_[:,None],F[:,::-1],F)
            m.add(mt+('' if getattr(m,'plain',False) else '__fig'),V,F,N,np.c_[V[:,0]+V[:,2]*.7+seed*.37,V[:,1]],np.clip(C_,.55,1.05)[:,None]*np.ones(3)*tint)
    return True
def grille(m,g,z,d,seed=0):
    """small opening of a stone house in 1505: forged bars let into the jambs, behind them a board shutter half drawn or an oiled cloth, the room dark"""
    rng=np.random.default_rng(seed); x0,y0,x1,y1=g.bounds; w,h=x1-x0,y1-y0; m.poly('interior',g,z-d-.25); m.reveal('interior',g.exterior.coords,z-d-.25,z-d)
    k=rng.random(); zz=z-d*.92
    if k<.45:      # shutter of two or three boards, ajar
        s=rng.uniform(.35,.95)*w; nb=3
        for i in range(nb): u=x0+i*s/nb; m.extrude('wood_shutter_brown',Polygon([(u+.004,y0+.01),(u+s/nb-.004,y0+.012+rng.uniform(0,.012)),(u+s/nb-.005,y1-.01),(u+.003,y1-.012)]).intersection(g),zz-.03,zz+rng.uniform(0,.006),tint=rng.uniform(.75,1.15),smooth=False)
        for f in(.2,.78): m.box('wood_shutter_brown',x0+.02,y0+f*h-.035,zz,x0+s-.02,y0+f*h+.035,zz+.022,skip='k',tint=.8)
    elif k<.75: G=np.array([[(x0+w*u,y0+h*v,zz-.010*np.sin(pi*u)*np.sin(pi*v)*(1+np.sin(9*u+seed)*.3)) for u in np.linspace(0,1,9)] for v in np.linspace(0,1,9)]); m.grid('cloth_oiled',G,tint=rng.uniform(.8,1.1)); [m.box('wood_dark',x0+f*w-.018,y0,zz-.03,x0+f*w+.018,y1,zz+.006,skip='k') for f in(.02,.5,.98)]
    if d<.18: return
    zb=z-min(.22,d*.45); nx=max(2,int(round(w/.17))-1); ny=max(2,int(round(h/.20))-1)
    bend=lambda: rng.normal(0,.004)
    for i in range(nx): u=x0+w*(i+1)/(nx+1)+bend(); m.tube('iron',[(u,y0-.03,zb),(u+bend(),(y0+y1)/2,zb+bend()),(u+bend(),y1+.03,zb)],.0125,7)
    for i in range(ny): v=y0+h*(i+1)/(ny+1)+bend(); m.tube('iron',[(x0-.03,v,zb+.016),((x0+x1)/2,v+bend(),zb+.018),(x1+.03,v+bend(),zb+.016)],.0115,7)
def door(m,g,z,seed=0):
    """two heavy leaves of planks on a frame, plated with rows of forged nail heads, a wicket in one leaf, ring and lock; the foot grey from rain and mud"""
    rng=np.random.default_rng(seed); x0,y0,x1,y1=g.bounds; w,h=x1-x0,y1-y0; cx=(x0+x1)/2; H=y1-w/2 if len(g.exterior.coords)>8 else y1; m.poly('interior',g,z)
    big=w>1.7; leaves=((x0,cx-.006),(cx+.006,x1)) if big else ((x0,x1),)
    for L0,L1 in leaves:
        W=L1-L0; nb=max(3,int(W/.24)); q=np.cumsum(rng.uniform(.75,1.3,nb+1)); q=(q-q[0])/(q[-1]-q[0])
        for i in range(nb):
            a,b=L0+W*q[i],L0+W*q[i+1]; t=rng.uniform(-.004,.004,2); p=Polygon([(a+.0035,y0+rng.uniform(.004,.03)),((a+b)/2,y0+rng.uniform(.0,.03)),(b-.0035,y0+rng.uniform(.004,.03)),(b-.003+t[0],y1+.1),(a+.003+t[1],y1+.1)]).intersection(g)
            if not p.is_empty: m.extrude('wood_grey' if rng.random()<.18 else 'wood_dark',p,z,z+.045+rng.uniform(0,.010),tint=rng.uniform(.50,.92)*np.array([1,.97,.92]),smooth=False)
        rows=np.arange(y0+.16,y1-.08,.235 if big else .33); cols=np.linspace(L0+.09,L1-.09,max(3,int(W/.21)))
        for r in rows:
            for c in cols:
                if rng.random()<.04 or not g.buffer(-.05).contains(shapely.Point(c,r)): continue
                with m.push(T(c+rng.normal(0,.007),r+rng.normal(0,.006),z+.052),RX(pi/2)): e=rng.uniform(.017,.023); m.lathe('iron',[(e,0),(e*.92,.006),(e*.5,.014),(0,.017)],7)
        for f in((.12,.82) if big else (.16,.80)):       # strap hinges behind the nails
            yy=y0+f*(H-y0); o=L0 if L0==x0 else L1; s=1 if L0==x0 else -1; m.extrude('iron',Polygon([(o,yy-.035),(o+s*W*.72,yy-.020),(o+s*W*.80,yy),(o+s*W*.72,yy+.020),(o,yy+.035)]),z+.05,z+.062,smooth=False)
    if big:
        ww=min(.86,(cx-x0)*.72); wx=x0+(cx-x0-ww)/2; k=sbox(wx,y0+.06,wx+ww,y0+min(1.86,h*.62)); m.extrude('interior',k.buffer(.012).difference(k),z+.04,z+.058,smooth=False); m.extrude('iron',sbox(wx+ww-.13,y0+1.0,wx+ww-.02,y0+1.16),z+.055,z+.066,smooth=False)
    c=cx+(.14 if big else w*.36); m.tube('iron',[(c+.055*np.sin(a),y0+1.22-.055*(1-np.cos(a))-.0,z+.075) for a in np.linspace(0,2*pi,17)],.008,6)
def pane(m,g,z=0,style=None):
    """a glazed opening drawn on a wall that is not cut"""
    if m.cine and m.glass: glaze(m,g,z+.016,style)
    else: m.poly('glass_dark',g,z)
def set_window(m,x,y,w,h,mat,lights=1,out=.34):
    """tall window of a wall that is not cut: a splayed stone surround stands before the wall, tracery and glass deep inside it"""
    g=pointed(x,y,w,h)
    if not m.cine: m.extrude(mat,g.buffer(.28).difference(g),0,.14); pane(m,g,.02); return
    for d,o in((.30,out*.55),(.17,out*.85),(.09,out)): m.extrude(mat,g.buffer(d).difference(g.buffer(-.0)).intersection(sbox(x-99,y-.0,x+99,y+99)),0,o,smooth=True)
    m.box(mat,x-w/2-.36,y-.22,0,x+w/2+.36,y,out+.10)
    if lights>1: bifora(m,x,y,w,h,mat,depth=.3,z=out-.02,lights=lights,plate=.08)
    glaze(m,g,.07,'stained')
def wall(m,mat,outline,openings=(),depth=0.5,inlays=(),tint=None,back='glass_dark',reveal=None,z=0):
    """outline polygon at z=0 facing +z, with openings punched and lined. openings: polygon or dict(g,depth,back,frame)
    inlays: list of (material, polygon, inset depth, tint) sunk or flush in the face."""
    ops=[o if isinstance(o,dict) else dict(g=o) for o in openings]; face=outline
    cut=[o['g'] for o in ops]
    inl=[]
    if cut: CU=shapely.prepared.prep(unary_union(cut).buffer(0.02)); 
    for it in inlays:
        if cut and CU.intersects(it[1]): 
            continue
        inl.append(it)
    if cut or inl: face=face.difference(unary_union(cut+[i[1] for i in inl]))
    if m.cine and mat.startswith('wall_plaster') and outline.area>5 and m.fall>0: face=fallen(m,mat,outline,face,cut,z,tint)
    slabs(m,mat,face,z,tint)
    for it in inl:
        dd=it[2] if len(it)>2 else 0; tt=it[3] if len(it)>3 else None
        if m.cine and it[0] in MARBLE: relief(m,it[0],it[1],z-dd,tt); continue
        m.poly(it[0],it[1],z-dd,tt)
        if dd>0 and m.near: m.reveal(mat,it[1].exterior.coords,z-dd,z,tint)
    for o in ops:
        g=o['g']; d=o.get('depth',depth); m.reveal(o.get('reveal') or reveal or mat,g.exterior.coords,z-d,z,o.get('tint',tint))
        bk=o.get('back',back)
        if m.wear: q=g.bounds; (q[1]>1.0 or o.get('hole')) and m.drip(q[0]+.02,q[2]-.02,q[1],*((1.5,.62) if o.get('hole') else (3.4,.85)),z)      # what runs out over a sill
        if bk and m.cine and m.glass and (o.get('glaze') or bk=='glass_window' or bk=='glass_dark' and g.area>1.2 and len(g.exterior.coords)>7): glaze(m,g,z-d*.72 if not o.get('gz') else z+o['gz'],'rondel' if bk=='glass_window' else o.get('glaze') if isinstance(o.get('glaze'),str) else None); m.poly('glass_dark',g,z-d-.02,tint=.3)
        elif bk and m.cine and m.glass and bk=='glass_dark' and g.area<1.7 and d>.12: grille(m,g,z,d,seed=int(abs(g.centroid.x*31+g.centroid.y*7))%9973)
        elif bk: m.poly(bk,g,z-d)
        if o.get('leaves') and m.cine: door(m,g,z-d,seed=int(abs(g.centroid.x*17+g.centroid.y*5+z*3))%9973)
        elif o.get('leaves') and m.near:   # wooden door boards and rails
            x0,y0,x1,y1=g.bounds; w=x1-x0; nb=max(4,int(w/0.35))
            for i in range(nb): m.extrude('wood_dark',shapely.intersection(g,sbox(x0+i*w/nb+.012,y0,x0+(i+1)*w/nb-.012,y1)),z-d,z-d+0.05+0.012*(i%2),tint=0.9+0.2*((i*37)%7)/7)
        fr=o.get('frame')
        if fr: # (material, width, projection)
            ring=g.buffer(fr[1],join_style=1 if g.exterior.coords.__len__()>8 else 2,quad_segs=4).difference(g); x0,y0,x1,y1=g.bounds
            if o.get('open_bottom',True): ring=ring.intersection(sbox(x0-9,y0,x1+9,y1+9))
            m.extrude(fr[0],ring,z,z+fr[2],smooth=True)
def splay(m,mat,g0,g1,z0,z1,tint=None,steps=1):
    """funnel between two similar outlines (outer g0 at z0, inner g1 at z1)"""
    a=np.array(g0.exterior.coords)[:-1]; b=np.array(g1.exterior.coords)[:-1]; n=min(len(a),len(b)); a=a[:n]; b=b[:n]
    P=np.stack([np.c_[a,np.full(n,z0)],np.c_[b,np.full(n,z1)]]); P=np.concatenate([P,P[:,:1]],1)
    m.grid(mat,P,tint=tint,flip=area2(a)<0)
def leaf(w,y0,y1,r,fine):
    """one leaf of a capital: a rib, lobed edges, the tip rolled over"""
    U=np.linspace(-1,1,9 if fine else 5); V=np.linspace(0,1,11 if fine else 5); u,v=np.meshgrid(U,V); wd=w*(1.02-.28*v**2-.45*np.maximum(0,v-.80)/.2)*(1-(.16*np.abs(np.sin(v*pi*3.5)) if fine else 0)*np.abs(u)**2)
    out=r*(.03+.13*v+.34*np.maximum(0,v-.55)**1.3/.35); y=y0+(y1-y0)*np.where(v<.86,v/.86,1-(v-.86)*.9); z=out+r*(.10*(1-u*u)-.03*np.abs(u)**3+(.035*np.cos(u*pi*3) if fine else 0)); return np.stack([u*wd,y,z],2)
def column(m,mat,x,z,y0,y1,r,seg=None,cap='corinthian',base=True,tint=None,entasis=0.12,capmat=None):
    seg=seg or (14 if m.near else 6); hb=r*0.9 if base else 0; hc={'corinthian':r*2.3,'ionic':r*1.1,'doric':r*0.9,'cushion':r*1.6,None:0}[cap]
    with m.push(T(x,0,z)):
        if base:
            m.box(mat,-r*1.45,y0,-r*1.45,r*1.45,y0+hb*.35,r*1.45,tint)
            m.lathe(mat,[(r*1.4,y0+hb*.35),(r*1.42,y0+hb*.55),(r*1.15,y0+hb*.65),(r*1.12,y0+hb*.8),(r*1.2,y0+hb*.92),(r,y0+hb)] if m.near else [(r*1.3,y0+hb*.35),(r,y0+hb)],seg,tint=tint)
        yt=y1-hc; m.lathe(mat,[(r,y0+hb),(r*(1-entasis*.3),y0+hb+(yt-y0-hb)*.5),(r*(1-entasis),yt)],seg,tint=tint)
        cm=capmat or mat; rt=r*(1-entasis)
        if cap=='corinthian':
            if m.near:
                m.lathe(cm,[(rt*1.12,yt),(rt*1.12,yt+.06*hc),(rt,yt+.08*hc),(rt*1.05,yt+.5*hc),(rt*1.25,yt+.78*hc),(rt*1.4,yt+.86*hc)],seg,tint=tint)
                for row,(h0,h1,rr,k,off) in enumerate(((.06,.42,1.0,8,0),(.3,.72,1.04,8,.5))):
                    for i in range(k):
                        with m.push(RY(2*pi*(i+off)/k),T(0,yt,rt*rr)):
                            G=leaf(rt*.40,h0*hc,h1*hc,r,m.cine); m.grid(cm,G,tint=tint); m.grid(cm,G[:,::-1]-[0,0,min(.03*r,.004)],tint=(np.ones(3) if tint is None else np.asarray(tint)*np.ones(3))*.7)
                for i in range(4):
                    with m.push(RY(pi/4+i*pi/2),T(0,yt+.8*hc,rt*1.45)): m.lathe(cm,[(0,-.12*hc),(.18*r,-.06*hc),(.2*r,0),(.12*r,.07*hc)],6,tint=tint)
            else: m.lathe(cm,[(rt,yt),(rt*1.1,yt+.5*hc),(rt*1.5,yt+.86*hc)],seg,tint=tint)
            a=rt*1.5; m.box(cm,-a,yt+.86*hc,-a,a,y1,a,tint)
        elif cap in('ionic','doric','cushion'):
            m.lathe(cm,[(rt*1.1,yt),(rt*1.1,yt+.1*hc),(rt,yt+.14*hc),(rt*1.05,yt+.4*hc),(rt*1.4,yt+.72*hc)],seg,tint=tint); a=rt*1.5; m.box(cm,-a,yt+.7*hc,-a,a,y1,a,tint)
            if cap=='ionic' and m.near:
                for sx in(-1,1):
                    with m.push(T(sx*a*.95,yt+.55*hc,-a*.9),RX(pi/2)): m.lathe(cm,[(.0,0),(.42*r,0),(.32*r,a*.9),(.42*r,a*1.8),(0,a*1.8)],10,tint=tint)
def pilaster(m,mat,x,y0,y1,w,d=0.12,cap=True,tint=None,z=0,capmat=None):
    hb=w*.45; hc=w*1.05 if cap else 0
    m.box(mat,x-w/2,y0+hb,z,x+w/2,y1-hc,z+d,tint,skip='kbt'); m.box(mat,x-w*.62,y0,z,x+w*.62,y0+hb*.4,z+d*1.7,tint,skip='kb'); m.box(mat,x-w*.56,y0+hb*.4,z,x+w*.56,y0+hb,z+d*1.35,tint,skip='kb')
    if cap:
        c=capmat or mat; yt=y1-hc
        if m.near:
            m.box(c,x-w*.53,yt,z,x+w*.53,yt+hc*.08,z+d*1.2,tint,skip='k'); 
            P=[[(-w*.5,0,d),(-w*.25,0,d),(0,0,d),(w*.25,0,d),(w*.5,0,d)],[(-w*.5,.45*hc,d*1.1),(-w*.25,.42*hc,d*1.5),(0,.45*hc,d*1.15),(w*.25,.42*hc,d*1.5),(w*.5,.45*hc,d*1.1)],[(-w*.62,.84*hc,d*1.9),(-w*.3,.8*hc,d*1.3),(0,.84*hc,d*1.7),(w*.3,.8*hc,d*1.3),(w*.62,.84*hc,d*1.9)]]
            with m.push(T(x,yt+hc*.06,z)): m.grid(c,P,tint=tint,smooth=False)
        else: m.box(c,x-w*.55,yt,z,x+w*.55,yt+hc*.86,z+d*1.4,tint,skip='kb')
        m.box(c,x-w*.68,yt+hc*.86,z,x+w*.68,y1,z+d*2.1,tint,skip='k')
CORN=[(0,0),(.12,.0),(.12,.12),(.22,.18),(.30,.30),(.62,.36),(.62,.52),(.74,.62),(.80,.76),(.80,.84),(0,1.0)]
def cornice(m,mat,path,y,h=1.0,out=0.8,closed=False,tint=None,dent=0,prof=None):
    p=np.array(prof or CORN)*[out/.8,h]; 
    if not m.near: p=np.array([(0,0),(.25*out,.25*h),(out,.4*h),(out,.85*h),(0,h)])
    pth=np.asarray(path,float); pth=np.c_[pth[:,0],np.full(len(pth),y),pth[:,-1]]
    m.sweep(mat,p,pth,closed,tint)
    if dent and m.near:   # modillions / dentils every `dent` metres
        n=len(pth); 
        for i in range(n if closed else n-1):
            a,b=pth[i],pth[(i+1)%n]; L=np.hypot(b[0]-a[0],b[2]-a[2]); 
            if L<dent: continue
            k=int(L/dent); 
            with m.push(wallframe(a[[0,2]],b[[0,2]],y)):
                for j in range(k): x=(j+.5)*L/k; m.box(mat,x-dent*.22,h*.12,out*.1,x+dent*.22,h*.36,out*.68,tint,skip='kt')
def band(m,mat,path,y,h,out,closed=False,tint=None):
    pth=np.asarray(path,float); m.sweep(mat,[(0,0),(out,0),(out,h),(0,h)],np.c_[pth[:,0],np.full(len(pth),y),pth[:,-1]],closed,tint)
def merlons(m,mat,a,b,y,w=1.3,gap=1.0,h=1.6,t=0.6,style='guelph',tint=None,ends=True,base=0.0):
    """battlements on the line a->b (plan), outer face on the line, thickness t inwards. ghibelline = swallow tail"""
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.hypot(*(b-a)); n=max(1,int(round((L+gap)/(w+gap)))); p=(L+gap)/n; w2=p-gap
    with m.push(wallframe(a,b,y)):
        if base: m.box(mat,0,0,-t,L,base,0,tint,skip='b')
        for i in range(n):
            x=i*p
            if style=='guelph': 
                m.box(mat,x,base,-t,x+w2,base+h,0,tint,skip='b')
                if m.near: m.box(mat,x-.05,base+h,-t-.05,x+w2+.05,base+h+.12,.05,tint)
            else:
                g=Polygon([(x,base),(x+w2,base),(x+w2,base+h),(x+w2*.72,base+h*.97),(x+w2*.5,base+h*.62),(x+w2*.28,base+h*.97),(x,base+h)]); m.extrude(mat,g,-t,0,tint,back=True,smooth=False)
def open_reveal(m,mat,g,z0,z1,tint=None):
    """the inside of an opening without its flat foot"""
    c=np.array(g.exterior.coords)[:-1]; c=c if area2(c)>0 else c[::-1]; y=c[:,1].min(); n=len(c); lo=lambda i: c[i%n,1]<y+1e-4; k=[i for i in range(n) if lo(i) and lo(i+1) and not lo(i+2)]
    if not k: m.reveal(mat,c,z0,z1,tint); return
    c=np.roll(c,-(k[0]+1),0); e=n
    while e>1 and c[e-1,1]<y+1e-4 and c[e-2,1]<y+1e-4: e-=1
    m.reveal(mat,c[:e],z0,z1,tint,closed=False)
def corbel_profile(out,h,yb): return np.array([(0,0),(out*.3,h*.08),(out*.34,h*.2),(out*.62,h*.26),(out*.66,h*.38),(out*.97,h*.44),(out,yb),(0,yb)])
def corbel_corner(m,fm,mat,a,b,c,y,h,out,bw=None,pitch=1.,tint=None):
    """the same arch band and one slanting bracket at an outward corner b"""
    a,b,c=(np.asarray(q,float)[:2] for q in(a,b,c)); f=lambda d:np.array([-d[1],d[0]])/np.hypot(*d); n1,n2=f(b-a),f(c-b); d1=(b-a)/np.hypot(*(b-a))
    if d1@n2>-.05 and d1@n2<.05 or d1@n2<0 or n1@n2<-.9: return
    bi=(n1+n2)/(1+n1@n2); yb=h*.52; o=b+bi*out; m.prism(fm,[b+n1*out,o,b+n2*out,b],y+yb,y+h)
    if not m.near: return
    k=np.hypot(*bi); u=bi/k; w=min(pitch*.24,.5)*1.1; q=corbel_profile(out*k*.97,h,yb); t=np.array([-u[1],u[0]])*-1
    M=np.eye(4); M[:3,2]=(u[0],0,u[1]); M[:3,0]=np.cross((0,1,0),M[:3,2]); M[:3,3]=(b[0],y,b[1])
    with m.push(M):
        P=np.vstack([np.c_[np.full(8,-w/2),q[:,1],q[:,0]],np.c_[np.full(8,w/2),q[:,1],q[:,0]]]); F=[]
        for j in range(6): F+=[[j,j+8,j+9],[j,j+9,j+1]]
        V_,G_=tri(Polygon(q[:,::-1])); ix=np.array([int(np.argmin(np.hypot(q[:,1]-v[0],q[:,0]-v[1]))) for v in V_]); G_=ix[G_]
        for g_ in G_: y_,z_=q[g_,1],q[g_,0]; g_=g_ if (y_[1]-y_[0])*(z_[2]-z_[0])-(z_[1]-z_[0])*(y_[2]-y_[0])<0 else g_[::-1]; F+=[g_.tolist(),(g_[::-1]+8).tolist()]
        m.add(mat,P,F,tint=tint)
def corbel_table(m,mat,a,b,y,h,out,pitch,tint=None,arch='round',thick=0.5,ends=True,facemat=None,nxt=None):
    """arches on brackets carrying a wall face that stands `out` metres proud; y is the springing foot of the brackets, y+h the top of the arch band.
    nxt: the plan point after b; where the wall turns outward there, band and brackets are carried round the corner"""
    if nxt is not None: corbel_corner(m,facemat or mat,mat,a,b,nxt,y,h,out,bw=None,pitch=pitch,tint=tint)
    a=np.asarray(a,float); b=np.asarray(b,float); L=np.hypot(*(b-a)); n=max(1,int(round(L/pitch))); p=L/n; bw=p*.24; clear=p-bw
    lob=arch=='trefoil'; arch='pointed' if lob else arch
    with m.push(wallframe(a,b,y)):
        m.quad(facemat or mat,(0,0,0),(L,0,0),(L,h,0),(0,h,0),tint); m.quad(facemat or mat,(0,h,out),(0,h,0),(L,h,0),(L,h,out),tint) if m.near else None
        yb=h*.52; rise=min(clear/2,h-yb-.12) if arch=='round' else min(clear*.8,h-yb-.1)
        if m.near:
            kk=max(.5,(rise/clear)**2+.25); rr=clear*np.sqrt(kk-.25)
            holes=[round_arch((i+.5)*p,yb-.01,clear,rise+.01,8) if arch=='round' else pointed((i+.5)*p,yb-.01,clear,rr+.01,kk,4 if not m.cine else 8) for i in range(n)]
            if arch=='round' and rise<clear/2-1e-3: holes=[seg_arch((i+.5)*p,yb-.01,clear,rise+.01,rise,6) for i in range(n)]
            if lob: holes=[unary_union([pointed((i+.5)*p,yb-.01,clear*.60,min(h-yb-.08,clear*.95),.8,5),circle((i+.5)*p-clear*.27,yb+clear*.20,clear*.23,10 if m.cine else 7),circle((i+.5)*p+clear*.27,yb+clear*.20,clear*.23,10 if m.cine else 7),sbox((i+.5)*p-clear*.49,yb-.01,(i+.5)*p+clear*.49,yb+clear*.17)]).intersection(sbox(0,yb-.01,L,h)) for i in range(n)]
            f=sbox(0,yb,L,h).difference(unary_union(holes)); m.poly(facemat or mat,f,out,tint)
            for g in holes:
                c=np.array(g.exterior.coords)[1:-1]; c=np.array(sorted(c.tolist(),key=lambda q:-q[0])); open_reveal(m,mat,g,0,out,tint)
            for i in range(n+1):
                x0=max(0,i*p-bw/2); x1=min(L,i*p+bw/2)
                q=np.array([(0,0),(out*.3,h*.08),(out*.34,h*.2),(out*.62,h*.26),(out*.66,h*.38),(out*.97,h*.44),(out,yb),(0,yb)])
                P=np.vstack([np.c_[np.full(8,x0),q[:,1],q[:,0]],np.c_[np.full(8,x1),q[:,1],q[:,0]]]); F=[]
                for k in range(6): F+= [[k,k+8,k+9],[k,k+9,k+1]]
                V_,G_=tri(Polygon(q[:,::-1])); ix=np.array([int(np.argmin(np.hypot(q[:,1]-v[0],q[:,0]-v[1]))) for v in V_]); G_=ix[G_]      # (the profile is hollow: a fan would fold over)
                for g_ in G_: y_,z_=q[g_,1],q[g_,0]; g_=g_ if (y_[1]-y_[0])*(z_[2]-z_[0])-(z_[1]-z_[0])*(y_[2]-y_[0])<0 else g_[::-1]; F+=[g_.tolist(),(g_[::-1]+8).tolist()]
                m.add(mat,P,F,tint=tint)
        else:
            m.quad(mat,(0,0,0),(L,0,0),(L,yb,out),(0,yb,out),tint); m.box(facemat or mat,0,yb,0,L,h,out,tint,skip='kt')
# ---------------------------------------------------------------- roofs
def eave_tiles(m,a,b,mat='roof_coppo',pitch=0.34,r=0.1,L=0.5,slope=0.35,tint=None):
    """row of half-round cover tiles poking over an eave a->b (3D points), pointing outward and down"""
    if not m.near: return
    a=np.asarray(a,float); b=np.asarray(b,float); d=b-a; D=np.hypot(d[0],d[2]); n=int(D/pitch); 
    if n<1: return
    dx=d/np.linalg.norm(d); o=np.cross([d[0]/D,0,d[2]/D],[0,1.,0]); dn=o*np.cos(slope)-np.array([0,1.,0])*np.sin(slope); up=np.cross(dn,-dx) ; up=up if up[1]>0 else -up
    th=np.linspace(0,pi,5); t=(np.arange(n)+.5)/n; C=a+t[:,None]*d; rng=np.random.default_rng(n)
    P=[];F=[];Tn=[]
    ring=np.cos(th)[:,None]*dx*r+np.sin(th)[:,None]*up*r
    for i in range(n):
        k=len(P)*1; j=rng.normal(0,.015); c0=C[i]+dn*(.06+j); c1=C[i]-dn*(L-.06)
        P.append(np.vstack([c0+ring,c1+ring*.86,c0[None]])); q=i*11
        for e in range(4): F+=[[q+e,q+e+1,q+5+e+1],[q+e,q+5+e+1,q+5+e]]
        for e in range(4): F+=[[q+10,q+e+1,q+e]]
        Tn.append(np.full((11,3),rng.uniform(.82,1.12)))
    P=np.vstack(P); F=np.array(F); nr=np.cross(P[F[0,1]]-P[F[0,0]],P[F[0,2]]-P[F[0,0]]); 
    if nr@(P[F[0,0]]-C[0])<0: F=F[:,::-1]
    m.add(mat+('__edge' if m.cine else ''),P,F,tint=np.vstack(Tn)*(np.ones(3) if tint is None else tint))
def ridge_tiles(m,a,b,mat='roof_coppo',r=0.14,L=0.45,tint=None):
    a=np.asarray(a,float); b=np.asarray(b,float); d=b-a; D=np.linalg.norm(d); d/=D; n=max(1,int(D/L)) if m.near else 1; s=np.cross([0,1.,0],d); s/=np.linalg.norm(s); up=np.cross(d,s); th=np.linspace(0,pi,6 if m.near else 3)
    ring=np.cos(th)[:,None]*s+np.sin(th)[:,None]*up; rng=np.random.default_rng(int(D*100)%9973)
    for i in range(n):
        c0=a+d*(i*D/n); c1=a+d*((i+1)*D/n+(.04 if m.near else 0)); P=np.stack([c0+ring*r*1.08,c1+ring*r*.92]); m.grid(mat+('__edge' if m.cine and mat.startswith('roof') else ''),P,tint=rng.uniform(.8,1.1)*(np.ones(3) if tint is None else np.asarray(tint)))
def slope(m,pts,mat='roof_coppo',tint=None,eave=(0,1),thick=.12,rake=()):
    """roof plane polygon (3D, ccw from outside), pts[eave[0]]->pts[eave[1]] is the eave edge; UV u along the eave, v up the slope"""
    P=np.asarray(pts,float); n=len(P); a,b=P[eave[0]],P[eave[1]]; u=(b-a)/np.linalg.norm(b-a); N=np.zeros(3)
    for i in range(1,n-1): N+=np.cross(P[i]-P[0],P[i+1]-P[0])
    N/=np.linalg.norm(N); v=np.cross(N,u); UV=np.c_[(P-a)@u,(P-a)@v]
    m.add(mat,P-(N*.035 if m.cine else 0),[[0,i,i+1] for i in range(1,n-1)],UV=UV,tint=tint)
    if m.cine and mat in('roof_coppo','roof_embrice'):      # true tiles are laid by the film page
        W=P@m.M[:3,:3].T+m.M[:3,3]; q=list(range(n)); 
        if np.linalg.det(m.M[:3,:3])<0: q=q[::-1]
        q=q[q.index(eave[0]):]+q[:q.index(eave[0])]; m.planes.append(dict(pts=np.round(W[q],3).tolist(),uv=np.round(UV[q],3).tolist(),hip=bool(m.hip)))
    if m.near:
        dn=np.array([0,thick,0]); m.quad('wood_dark',a-dn,b-dn,b,a); up=lambda p,q: p+(q-p)*min(1.,.9/max((q-p)@v,.9 if (q-p)@v<1e-6 else 1e-6))      # the boarding follows the hips
        ra,rb=(up(a,P[eave[0]-1]),up(b,P[(eave[1]+1)%n])) if eave[1]==(eave[0]+1)%n else (a+v*.9,b+v*.9); m.quad('wood_dark',a-dn,ra-dn,rb-dn,b-dn)
        for i,j in rake: m.quad('wood_dark',P[i]-dn,P[j]-dn,P[j],P[i]); m.quad('wood_dark',P[j]-dn,P[i]-dn,P[i]-dn+u*(s_:=.48*(1 if (P.mean(0)-P[i])@u>0 else -1)),P[j]-dn+u*s_) if (P.mean(0)-P[i])@u>0 else m.quad('wood_dark',P[j]-dn,P[i]-dn,P[i]-dn-u*.48,P[j]-dn-u*.48)
        eave_tiles(m,a,b,mat,slope=float(np.arcsin(np.clip(v[1],0,1))),tint=tint)
def gable(m,x0,x1,z0,z1,y,h,over=.5,mat='roof_coppo',ends='wall_plaster_ochre',tint=None,rover=.3,endz=(True,True)):
    """ridge along x between x0 and x1; eaves at z0 and z1 at height y"""
    zc=(z0+z1)/2; k=h/((z1-z0)/2); d=over*k
    slope(m,[(x0-rover,y-d,z1+over),(x1+rover,y-d,z1+over),(x1+rover,y+h,zc),(x0-rover,y+h,zc)],mat,tint,rake=((1,2),(3,0)))
    slope(m,[(x1+rover,y-d,z0-over),(x0-rover,y-d,z0-over),(x0-rover,y+h,zc),(x1+rover,y+h,zc)],mat,tint,rake=((1,2),(3,0)))
    ridge_tiles(m,(x0-rover,y+h,zc),(x1+rover,y+h,zc),mat,tint=tint)
    if ends:
        if endz[0]: m.add(ends,[(x0,y,z0),(x0,y,z1),(x0,y+h-.05,zc)],[[0,1,2]])
        if endz[1]: m.add(ends,[(x1,y,z1),(x1,y,z0),(x1,y+h-.05,zc)],[[0,1,2]])
def hip(m,*a,**k):
    m.hip=True; hip_(m,*a,**k); m.hip=False
def hiprect(m,*a,**k):
    m.hip=True; hiprect_(m,*a,**k); m.hip=False
def hip_(m,pts,y,h,over=.5,mat='roof_coppo',tint=None,apex=None):
    """pyramid (n-gon plan points, ccw seen from above in x,-z i.e. walked with the outside on +z of wallframe) up to an apex"""
    P=np.asarray(pts,float); c=P.mean(0) if apex is None else np.asarray(apex,float); n=len(P)
    r=np.linalg.norm(P-c,axis=1); Q=c+(P-c)*(1+over/r.mean()*1.1)[None] if False else c+(P-c)*(1+over/np.maximum(r,1e-6))[:,None]
    y0=y-h*over/r.mean()
    for i in range(n):
        a,b=Q[i],Q[(i+1)%n]; slope(m,[(a[0],y0,a[1]),(b[0],y0,b[1]),(c[0],y+h,c[1])],mat,tint); ridge_tiles(m,(a[0],y0,a[1]),(c[0],y+h,c[1]),mat,r=.12,tint=tint)
def hiprect_(m,x0,x1,z0,z1,y,h,over=.6,mat='roof_coppo',tint=None):
    X0,X1,Z0,Z1=x0-over,x1+over,z0-over,z1+over; alongx=(x1-x0)>=(z1-z0); w=min(X1-X0,Z1-Z0)/2; yy=y-over*h/w; 
    if alongx:
        zc=(Z0+Z1)/2; a,b=(X0+w,y+h-over*h/w*0,zc),(X1-w,y+h,zc)
        slope(m,[(X0,yy,Z1),(X1,yy,Z1),b,a],mat,tint); slope(m,[(X1,yy,Z0),(X0,yy,Z0),a,b],mat,tint); slope(m,[(X1,yy,Z1),(X1,yy,Z0),b],mat,tint); slope(m,[(X0,yy,Z0),(X0,yy,Z1),a],mat,tint)
        ends=[((X0,yy,Z1),a),((X0,yy,Z0),a),((X1,yy,Z1),b),((X1,yy,Z0),b)]
    else:
        xc=(X0+X1)/2; a,b=(xc,y+h,Z1-w),(xc,y+h,Z0+w)
        slope(m,[(X1,yy,Z1),(X1,yy,Z0),b,a],mat,tint); slope(m,[(X0,yy,Z0),(X0,yy,Z1),a,b],mat,tint); slope(m,[(X0,yy,Z1),(X1,yy,Z1),a],mat,tint); slope(m,[(X1,yy,Z0),(X0,yy,Z0),b],mat,tint)
        ends=[((X0,yy,Z1),a),((X1,yy,Z1),a),((X0,yy,Z0),b),((X1,yy,Z0),b)]
    if np.linalg.norm(np.subtract(a,b))>.3: ridge_tiles(m,a,b,mat,tint=tint)
    for p,q in ends: ridge_tiles(m,p,q,mat,r=.12,tint=tint)
# ---------------------------------------------------------------- Gothic two/three-light window with real tracery
def bifora(m,x,y,w,h,mat='marble_white',depth=.45,lights=2,oculus='quatrefoil',colr=None,back='glass_dark',k=1.0,round_=False,z=0,plate=.18,frame=None):
    """returns the outer opening polygon; draws a tracery plate set back inside it plus colonnettes. Punch the returned polygon in the wall."""
    big=round_arch(x,y,w,h) if round_ else pointed(x,y,w,h,k); lw=w/lights; cw=min(.16*lw+.04,.3); rise=(w/2 if round_ else np.sqrt((k*w)**2-(k*w-w/2)**2)); ys=y+h-rise
    subs=[]
    for i in range(lights):
        cx=x-w/2+lw*(i+.5); ww=lw-cw; rr=(ww/2 if round_ else ww*.866); hh=(ys-y)+rr*.55; subs.append(round_arch(cx,y,ww,hh,10) if round_ else pointed(cx,y,ww,hh,1.0,5))
    hol=list(subs); vr=int(abs(x*13+y*7+m.M[0,3]*3.1+m.M[2,3]*5.7)*10)
    if m.cine and not round_ and lw>.5:      # trefoil heads: two cusps cut into each light
        for i,q in enumerate(list(hol)): cx=x-w/2+lw*(i+.5); ww=lw-cw; yh=q.bounds[3]-ww*.80; cu=unary_union([circle(cx+sd*ww*.545,yh+ww*.13,ww*(.185+.02*((vr+i)%3)),18) for sd in(-1,1)]); hol[i]=q.difference(cu.intersection(q)); hol[i]=max(hol[i].geoms,key=lambda t:t.area) if hasattr(hol[i],'geoms') else hol[i]
    if oculus and lights<=3:
        r=min(w*.17,rise*.3); oy=ys+rise*.52
        hol.append(foil(x,oy,r*(1.12 if m.cine else 1),(4,4,5,3,6)[vr%5] if m.cine and oculus=='quatrefoil' else 4,((pi/4,0,pi/2,pi/2,0)[vr%5] if m.cine else pi/4)) if oculus=='quatrefoil' and m.near else circle(x,oy,r,16))
    pl=big.difference(unary_union([g.intersection(big.buffer(-.04)) for g in hol]))
    zc=z-depth*.55
    if m.near: m.extrude(mat,pl,zc-plate,zc,back=not m.glass)
    else: m.poly(mat,pl,zc)
    if m.cine:      # carved mouldings: two stepped orders round every hole and round the great arch
        for g in hol:
            for d_,h_ in((.028*min(1.6,w/1.6),.055),(.062*min(1.6,w/1.6),.028)): m.extrude(mat,g.buffer(d_).difference(g).intersection(big),zc-.02,zc+h_,smooth=True)
        m.extrude(mat,big.difference(big.buffer(-.05)),zc-.05,zc+.09,smooth=True)
    if m.near:
        for i in range(1,lights): column(m,mat,x-w/2+lw*i,zc+.02,y,y+(ys-y)*.98,cw*.42,seg=8,cap='doric')
    return dict(g=big,depth=depth,back=back,frame=frame,gz=-depth*.55-plate*.55,glaze=m.pane or 'stained')
# ---------------------------------------------------------------- finishing: subdivide, AO, weathering, GLB
def merged(m):
    out={}
    for mat,L in m.d.items():
        o=0; P=[];N=[];U=[];C=[];F=[]
        for p,n,u,c,f in L: P.append(p);N.append(n);U.append(u);C.append(c);F.append(f+o);o+=len(p)
        out[mat]=[np.vstack(P),np.vstack(N),np.vstack(U),np.vstack(C),np.vstack(F)]
    return out
def subdivide(a,maxlen,it=7):
    P,N,U,C,F=a
    # weld identical vertices first so neighbours split alike
    for _ in range(it):
        e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); L=np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1).reshape(3,-1).T; S_=L>maxlen
        if not S_.any(): break
        # split only the longest edge of each triangle (bisection); shared edges are split on both sides eventually
        any_=S_.any(1); k=L[any_].argmax(1); T_=F[any_]; r=np.arange(len(T_)); i0=T_[r,k]; i1=T_[r,(k+1)%3]; i2=T_[r,(k+2)%3]
        n0=len(P); P=np.vstack([P,(P[i0]+P[i1])/2]); nn=N[i0]+N[i1]; N=np.vstack([N,nn/np.maximum(np.linalg.norm(nn,axis=1),1e-9)[:,None]]); U=np.vstack([U,(U[i0]+U[i1])/2]); C=np.vstack([C,(C[i0]+C[i1])/2]); mid=n0+r
        F=np.vstack([F[~any_],np.c_[i0,mid,i2],np.c_[mid,i1,i2]])
    return [P,N,U,C,F]
def vnoise(P,f,seed=0):
    q=P*f+seed*17.3; i=np.floor(q).astype(np.int64); t=q-i; t=t*t*(3-2*t); r=0
    def h(a): n=(a[:,0]*374761393+a[:,1]*668265263+a[:,2]*2147483647+seed*144665)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
    for dx in(0,1):
        for dy in(0,1):
            for dz in(0,1): r=r+h(i+[dx,dy,dz])*(t[:,0] if dx else 1-t[:,0])*(t[:,1] if dy else 1-t[:,1])*(t[:,2] if dz else 1-t[:,2])
    return r
def bake(D,rays=40,dist=22.,ground=0.0,extra=None,seed=1,fine=None):
    """vertex AO by ray casting against the whole landmark plus a ground plane"""
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    allP=[];o=0;Fs=[]
    for a in list(D.values())+(extra or []): allP.append(a[0]);Fs.append(a[4]+o);o+=len(a[0])
    if ground is not None:
        P0=np.vstack(allP); lo=P0.min(0)-60; hi=P0.max(0)+60; allP.append(np.array([[lo[0],ground,lo[2]],[hi[0],ground,lo[2]],[hi[0],ground,hi[2]],[lo[0],ground,hi[2]]])); Fs.append(np.array([[0,2,1],[0,3,2]])+o)
    V=np.vstack(allP).astype(np.float32); FF=np.vstack(Fs).astype(np.int32); sc=rs.EmbreeScene(); TriangleMesh(sc,V,FF)
    rng=np.random.default_rng(seed); g=(np.arange(rays)+.5)/rays; ph=np.arange(rays)*2.399963; r=np.sqrt(g*.98); H=np.c_[r*np.cos(ph),r*np.sin(ph),np.sqrt(1-r*r)]
    def shade(P,N,F):
        """open sky seen from every corner; corners with one place and one normal are one"""
        key=np.round(np.c_[P*100,N*20]).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
        cen=np.zeros_like(P); cnt=np.zeros(len(P)); fc=P[F].mean(1)
        for q in range(3): np.add.at(cen,F[:,q],fc); np.add.at(cnt,F[:,q],1)
        cen/=np.maximum(cnt,1)[:,None]     # pull towards the face centre so corners do not sit inside a neighbour
        dd=cen-P; dl=np.linalg.norm(dd,axis=1); o_=P+dd*np.minimum(.18,.25*dl)[:,None]/np.maximum(dl,1e-6)[:,None]
        p=o_[ix]; n=N[ix].copy(); n[~(np.linalg.norm(n,axis=1)>1e-6)]=(0,1,0); ao=np.zeros(len(p)); up=np.where(np.abs(n[:,1:2])>.9,[[1.,0,0]],[[0,1.,0]]); t=np.cross(up,n); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(n,t)
        for s0 in range(0,len(p),20000):
            sl=slice(s0,s0+20000); h=H; dirs=(t[sl][:,None]*h[None,:,:1]+b[sl][:,None]*h[None,:,1:2]+n[sl][:,None]*h[None,:,2:]).reshape(-1,3); org=np.repeat(p[sl]+n[sl]*.03,rays,0)
            d=sc.run(org.astype(np.float32),dirs.astype(np.float32),query='DISTANCE',dists=np.full(len(org),dist,np.float32)); d=np.asarray(d); occ=np.where(d<dist*.999,1-np.clip(d/dist,0,1)**.6,0); ao[sl]=1-occ.reshape(-1,rays).mean(1)
        W=inv[F]; e=np.concatenate([W[:,[0,1]],W[:,[1,2]],W[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]])
        for _ in range(3):      # a corner hidden inside a moulding sees nothing and would draw a black fan over the open plate: it takes the light of its open neighbours
            ok=ao[e[:,1]]>.16; s_=np.bincount(e[ok,0],ao[e[ok,1]],len(ao)); c_=np.bincount(e[ok,0],minlength=len(ao)); bad=(ao<.16)&(c_>0)
            if not bad.any(): break
            ao=ao.copy(); ao[bad]=s_[bad]/c_[bad]*.88
        return ao[inv]
    for k,a in D.items():
        P,N,U,C,F=a; av=shade(P,N,F)
        if fine and not k.endswith(('__fig','__rec')):      # where the shade runs steeply over a large plate the plate is cut until the step is small: no hard triangles of shade
            for it in range(7):
                E=np.stack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); L=np.linalg.norm(P[E[...,0]]-P[E[...,1]],axis=2); dA=np.abs(av[E[...,0]]-av[E[...,1]]); M=(L>fine[0])&(dA>fine[1])
                big=(L.max(1)>fine[0]*2)&(av[F].max(1)-av[F].min(1)>fine[1]); M|=big[:,None]&(L>=L.max(1)[:,None]*.999)       # slivers: their long side too
                if not M.any(): break
                # the same side of the neighbour is cut too, so that no gap opens
                q=np.round(P*200).astype(np.int64); _,w=np.unique(q,axis=0,return_inverse=True); w=w.ravel(); a_=w[E[...,0]]; b_=w[E[...,1]]; h=np.minimum(a_,b_)*(len(P)+1)+np.maximum(a_,b_); M=np.isin(h,np.unique(h[M]))
                n0=len(P); u,uix,uin=np.unique((np.minimum(E[...,0],E[...,1])*(len(P)+1)+np.maximum(E[...,0],E[...,1]))[M],return_index=True,return_inverse=True); i0=E[...,0][M][uix]; i1=E[...,1][M][uix]
                nn=N[i0]+N[i1]; P=np.vstack([P,(P[i0]+P[i1])/2]); N=np.vstack([N,nn/np.maximum(np.linalg.norm(nn,axis=1),1e-9)[:,None]]); U=np.vstack([U,(U[i0]+U[i1])/2]); C=np.vstack([C,(C[i0]+C[i1])/2])
                X=np.full(M.shape,-1); X[M]=n0+uin.ravel(); c=M.sum(1); out=[F[c==0]]
                f=c==3; A,B_,D_=F[f].T; x,y,z=X[f].T; out+=[np.c_[A,x,z],np.c_[x,B_,y],np.c_[z,y,D_],np.c_[x,y,z]]
                for r in range(3):
                    f=(c==1)&M[:,r]; T=np.roll(F[f],-r,1); m_=X[f,r]; out+=[np.c_[T[:,0],m_,T[:,2]],np.c_[m_,T[:,1],T[:,2]]]
                    f=(c==2)&~M[:,r]; T=np.roll(F[f],-r,1); y=X[f,(r+1)%3]; z=X[f,(r+2)%3]; out+=[np.c_[z,y,T[:,2]],np.c_[T[:,0],T[:,1],y],np.c_[T[:,0],y,z]]
                F=np.vstack(out); av=shade(P,N,F)
            a[:5]=[P,N,U,C,F]
        a.append(np.clip(av,.34 if k.startswith('marble_green') else .20 if k.startswith('marble') else .04,1))
    return D
def weather(D,strength=1.0,base=0.0):
    """age: soot and lichen where rain does not wash (low AO), runs below ledges, damp foot, dull upward faces. Marble in 1505 had stood 70-200 years uncleaned"""
    for k,a in D.items():
        P,N,U,C,F,ao=a; big=vnoise(P,1/7.,3)*.6+vnoise(P,1/2.3,5)*.4; v=1+(big-.5)*.22*strength
        grime=np.clip(1-ao,0,1)**1.3*.45*strength; up=np.clip(N[:,1]-.5,0,1)*2; foot=np.exp(-np.maximum(P[:,1]-base,0)/1.1)*.22*strength
        runs=vnoise(P*[1,.07,1],1.6,11)*.65+vnoise(P*[1,.05,1],.55,12)*.35; runs=np.clip((runs-.45)*2.2,0,1)*(1-up)
        if k.startswith('marble') : grime=grime*1.35+up*.32+runs*.20*strength; warm=np.array([1.0,.95,.86]); C=C*np.array([.90,.885,.85])
        elif k.startswith(('stone','brick','wall')): grime=grime+up*.1+runs*.14*strength; warm=np.array([1.,.97,.92])
        elif k.startswith(('roof','tile_flat')): grime=grime*.8; v=1+(big-.5)*.34*strength; warm=np.array([1.,.96,.9]); foot=foot*0
        else: grime=grime*.4; warm=np.ones(3); foot=foot*0
        g=(v*(1-np.clip(grime,0,.8))*(1-foot)); g=(np.maximum(g,.66) if k.startswith('marble_green') else np.maximum(g,.34) if k.startswith('marble') else g)[:,None];      # dark green stone must stay green in the shade between the piers
        mix=np.clip(grime+foot,0,1)[:,None]; a[3]=np.clip(C*g*(1-mix+mix*warm),0,2)
    return D
def wetband(D):
    """bridges: weed below the usual water line, dark damp stone over it, then the pale dry silt line of the spring floods; edges wander"""
    for k,a in D.items():
        if not k.startswith(('stone','brick','wall','trim')): continue
        P,C=a[0],a[3]; y=P[:,1]+(vnoise(P*[1,.3,1],.9,21)-.5)*.7+(vnoise(P*[1,.12,1],.25,22)-.5)*.35; s=lambda q:np.clip(q,0,1)**2*(3-2*np.clip(q,0,1))
        damp=1-s((y-.35)/.55); weed=1-s((y-.02)/.32); silt=s((y-.7)/.3)*(1-s((y-1.25)/1.1)); C=C*(1-.52*damp[:,None])*(1+silt[:,None]*[.13,.10,.04]); a[3]=np.clip(C*(1-weed[:,None]*[.42,.22,.55]),0,2)
def snag(m,x,z,w,seed):
    """what the last flood left on the nose of a pier: trunks, boughs, twigs and cane, all wedged one over the other; x,z = tip, w = half breadth"""
    if not m.near: return
    rng=np.random.default_rng(seed); big=int(rng.integers(2,5)); twig=int(rng.integers(26,60)) if m.cine else 5
    def bough(L,r,y,ang,tilt,cx,cz,n,seg,mat,t):
        d=np.array([np.cos(ang),np.tan(tilt),np.sin(ang)]); u=np.linspace(-.5,.5,n); P=np.array([cx,y,cz])+np.outer(u*L,d); k=np.cumsum(rng.normal(0,1,(n,3)),0); k-=np.outer(np.linspace(0,1,n),k[-1]); P+=k*L*.022*[1,.7,1]; rr=r*(1-.62*(u+.5))*rng.uniform(.88,1.12,n)
        a=np.linspace(0,2*pi,seg+1); s=np.array([-d[2],0,d[0]]); s/=np.hypot(*s[[0,2]]); q=np.cross(s,d/np.linalg.norm(d)); G=P[:,None]+(np.cos(a)[None,:,None]*s+np.sin(a)[None,:,None]*q)*rr[:,None,None]*(1+.10*np.sin(3*a+seed)[None,:,None]); m.grid(mat,G,tint=t,flip=True); return P,rr
    y=-.05
    for i in range(big):
        L=rng.uniform(2.2,6.0); r=rng.uniform(.09,.24); P,rr=bough(L,r,y+r*.6,rng.normal(0,.35),rng.normal(0,.07),x+rng.normal(0,.7),z-r-rng.uniform(0,.35),14 if m.cine else 6,14 if m.cine else 6,'wood_grey',rng.uniform(.6,1.1)); y+=r*rng.uniform(.7,1.4)
        for q in range(int(rng.integers(2,5)) if m.cine else 0):       # broken limbs
            j=int(rng.integers(2,12)); bough(rng.uniform(.5,1.6),rr[j]*.45,P[j][1]+.2,rng.uniform(0,2*pi),rng.uniform(-.2,.9),P[j][0],P[j][2],7,8,'wood_grey',rng.uniform(.6,1.1))
    for i in range(twig):
        s=rng.choice((-1,1)); t=abs(rng.normal(0,.45)); bough(rng.uniform(.5,2.2),rng.uniform(.008,.03),rng.uniform(0,y+.25)*np.exp(-t),rng.normal(0,.8)+(0 if t<.3 else s*.9),rng.normal(0,.22),x+s*t*w*.8,z+t*w*.9-rng.uniform(.05,.4),6,5,'wood_grey' if rng.random()<.6 else 'rope',rng.uniform(.45,1.0))
def write_stones(path,recs,D,wear=None,runs=()):
    """film stones as records. header: 'STN1', n frames, n stones, n outline points; frames 12 f32 (rows of the 3x4 matrix); stones: 8 x f32-size = frame u16, style u8, material u8 | first point u32 | count u32 | z f32 | p f32 | seed u32 | rgb ao u8x4 | spare; points f32 x y"""
    import arch; mats=[]; fr=[]; key={}; S_=[]; pts=[]; o=0; P,N,U,C,F,ao=D
    for i,(mat,M,ring,z,p,st,sd) in enumerate(recs):
        if mat not in mats: mats.append(mat)
        k=M[:3].astype('<f4').tobytes(); 
        if k not in key: key[k]=len(fr); fr.append(k)
        c=C[i*4:i*4+4].mean(0); a=max(.34 if st in('marble','bead') else .22,float(np.sort(ao[i*4:i*4+4])[-2:].mean())); S_.append(struct.pack('<HBBIIffI4BI',key[k],arch.STYLE[st],mats.index(mat),o,len(ring),z,p,sd,*[int(np.clip(v/2*255,0,255)) for v in c],int(np.clip(a*255,0,255)),0 if wear is None else int(wear[i]*255))); pts.append(np.asarray(ring,'<f4').tobytes()); o+=len(ring)
    h=json.dumps(mats).encode(); h+=b' '*((4-len(h)%4)%4); import gzip; b=b'STN1'+struct.pack('<IIII',len(h),len(fr),len(recs),o)+h+b''.join(fr)+b''.join(S_)+b''.join(pts)+(b'RUNS'+struct.pack('<I',len(runs))+b''.join(np.r_[a,b_,n_,L,k].astype('<f4').tobytes() for a,b_,n_,L,k in runs) if len(runs) else b''); open(path,'wb').write(gzip.compress(b,9)); return len(recs)
TIGHT=dict(p=16,n=10,uv=4096,c=1)      # live models are rounded harder (make.py); film models keep everything
def write_glb(path,groups,extras):
    """groups: list of (name, D). float GLB, then gltfpack quantises and meshopt-compresses it"""
    bufs=[];views=[];acc=[];meshes=[];nodes=[];mats=[];mi={};off=0
    def put(a,tgt,ct,ty,norm=False,mm=False):
        nonlocal off
        b=a.tobytes(); b+=b'\0'*((4-len(b)%4)%4); views.append(dict(buffer=0,byteOffset=off,byteLength=len(b),target=tgt)); bufs.append(b); off+=len(b)
        d=dict(bufferView=len(views)-1,componentType=ct,count=len(a) if ty!='SCALAR' else a.size,type=ty)
        if norm: d['normalized']=True
        if mm: d['min']=[float(x) for x in a.min(0)]; d['max']=[float(x) for x in a.max(0)]
        acc.append(d); return len(acc)-1
    tris=0
    for name,D in groups:
        prims=[]
        for k,(P,N,U,C,F,ao) in D.items():
            if len(F)==0: continue
            if k not in mi: mi[k]=len(mats); mats.append(dict(name=k,doubleSided=k in('cloth_awning','rope'),pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.8)))
            col=np.c_[np.clip(C/2,0,1),ao]; col=np.round(col*255/TIGHT['c'])*TIGHT['c']; col=np.clip(col,0,255).astype(np.uint8); U=np.round(U*TIGHT['uv'])/TIGHT['uv']; tris+=len(F)
            prims.append(dict(attributes=dict(POSITION=put(P.astype('<f4'),34962,5126,'VEC3',mm=True),NORMAL=put(N.astype('<f4'),34962,5126,'VEC3'),TEXCOORD_0=put(U.astype('<f4'),34962,5126,'VEC2'),COLOR_0=put(col,34962,5121,'VEC4',True)),indices=put(F.astype('<u4').ravel(),34963,5125,'SCALAR'),material=mi[k]))
        meshes.append(dict(primitives=prims,name=name)); nodes.append(dict(mesh=len(meshes)-1,name=name,extras=extras if len(groups)==1 else dict(extras,part=name)))
    J=dict(asset=dict(version='2.0',generator='nibbio tools/florence'),scene=0,scenes=[dict(nodes=list(range(len(nodes))),extras=extras)],nodes=nodes,meshes=meshes,materials=mats,accessors=acc,bufferViews=views,buffers=[dict(byteLength=off)])
    j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*((4-len(j)%4)%4); b=b''.join(bufs)
    raw=path+'.raw.glb'; open(raw,'wb').write(struct.pack('<III',0x46546C67,2,20+len(j)+8+len(b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(b),0x004E4942)+b)
    subprocess.run(['node',RAW+'/npm/node_modules/gltfpack/cli.js','-i',raw,'-o',path,'-cc','-kn','-km','-ke','-kv','-vp',str(TIGHT['p']),'-vtf','-vn',str(TIGHT['n']),'-vc','8'],check=True,stdout=subprocess.DEVNULL); os.remove(raw); return tris
