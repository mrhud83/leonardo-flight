"""Street things in full detail for Unreal: python3 unreal_parts.py [kinds]  ->  data/florence/landmarks/unreal/parts/<kind>.<version>.glb and parts.json (packed with meshopt; tools/film/handover.mjs unpacks them on the PC)
The same makers as wares.py, drawn by a finer pen: round things get three times the corners, curved lines and cloth a smooth curve through the coarse points.
Nodes: body | wheel_<n> (origin on the axle, axle along x) | pole (shaft, origin on the axle) | cloth_<n> (free cloth; TEXCOORD_1.x = 1 where it is held, 0 where it is free; .y = one random number a cloth).
Plain glTF: float positions, metres, y up, front +z, TEXCOORD_0 in metres on the surface: V runs along the grain of wood and along the warp of cloth, COLOR_0 rgb = tint / 2, a = open sky seen (occlusion)."""
import sys,os,json,struct,time
from scipy.interpolate import CubicSpline
import goods,wares,yard,trades,carts,marble
from carts import *
import lib
OUT_=os.environ.get('NIBBIO_UNREAL',lib.OUT+'/unreal')
HANG=('fall','fallx','wash','skeins','rug','clothwall','dripbar','h_cloth','oldclothes','t_cloth')          # kinds whose loose cloth hangs from a line; awnings tell it themselves
def smooth_(A,n,ax,per=False):
    k=A.shape[ax]; 
    if k<3: return np.take(A,0,ax)[None].repeat(1,0) if k<2 else np.moveaxis(np.moveaxis(A,ax,0)[0][None]*(1-np.linspace(0,1,n).reshape([-1]+[1]*(A.ndim-1)))+np.moveaxis(A,ax,0)[1][None]*np.linspace(0,1,n).reshape([-1]+[1]*(A.ndim-1)),0,ax)
    return CubicSpline(np.arange(k),A,axis=ax,bc_type='periodic' if per else 'natural')(np.linspace(0,k-1,n))
class Fine(Mesh):
    """the finer pen; parts that turn or blow go to nodes of their own"""
    def __init__(s): super().__init__(-1); s.plain=True; s.nodes={'body':(np.zeros(3),s.d)}; s.hang=False; s.hold=None; s.nc=0
    def into(s,name,org): s.nodes.setdefault(name,(np.asarray(org,float),{})); s.keep=s.d; s.d=s.nodes[name][1]
    def back(s): s.d=s.keep
    def add(s,mat,P,F,N=None,UV=None,tint=None):
        if mat.startswith('wood'):      # the grain runs along the piece, and that is V
            P=np.asarray(P,float).reshape(-1,3); F=np.asarray(F,int).reshape(-1,3)
            if len(F)==0: return
            q=P-P.mean(0); ax=np.linalg.svd(q if len(q)<400 else q[::len(q)//300],full_matrices=False)[2][0]; l=q@ax
            if UV is not None:
                UV=np.asarray(UV,float).reshape(-1,2); A=np.c_[UV-UV.mean(0),np.ones(len(UV))]; g=np.linalg.lstsq(A,l,rcond=None)[0]
                if abs(g[0])>abs(g[1]): UV=UV[:,::-1]*[-1,1]
            else:
                T=P[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]; v=ax-(n@ax)[:,None]*n; w=np.linalg.norm(v,axis=1); e=w<.2; v[e]=np.cross(n[e],np.eye(3)[np.argmin(abs(n[e]),axis=1)]) if e.any() else v[e]; v/=np.maximum(np.linalg.norm(v,axis=1),1e-9)[:,None]; u=np.cross(v,n)
                if N is None: UV=np.stack([(T*u[:,None]).sum(2),(T*v[:,None]).sum(2)],2).reshape(-1,2); P=T.reshape(-1,3); tint=np.asarray(tint,float)[F].reshape(-1,3) if tint is not None and np.ndim(tint)==2 else tint; F=np.arange(len(P)).reshape(-1,3)
        return super().add(mat,P,F,N,UV,tint)
    def lathe(s,mat,prof,seg=16,a0=0,a1=2*pi,**k): super().lathe(mat,prof,max(seg*3,24) if a1-a0>6 else seg*3,a0,a1,**k)
    def tube(s,mat,pts,r,seg=6,tint=None,caps=False):
        pts=np.asarray(pts,float); n=len(pts); r=np.broadcast_to(np.asarray(r,float),(n,))
        if n>3:
            d=np.diff(pts,axis=0); l=np.linalg.norm(d,axis=1); ok=l.min()>1e-6
            if ok and ((d[1:]*d[:-1]).sum(1)/(l[1:]*l[:-1])).min()>.62: per=np.allclose(pts[0],pts[-1]); m=min(3*n,240); pts=smooth_(pts.copy() if not per else np.vstack([pts[:-1],pts[:1]]),m,0,per); r=np.interp(np.linspace(0,n-1,m),np.arange(n),r)
        super().tube(mat,pts,r,8 if max(r)<.012 else 12 if max(r)<.035 else 18,tint,caps)
    def grid(s,mat,P,UV=None,tint=None,flip=False,smooth=True):
        P=np.asarray(P,float); r,c=P.shape[:2]; free=mat in('cloth_awning','cloth_dyed') and (s.hold is not None or s.hang) and smooth
        if smooth and UV is None and max(r,c)<100 and not getattr(s,'raw',False):
            q=3 if r*c<700 else 2; nr,nc=(r-1)*q+1,(c-1)*q+1; pc=c>4 and np.allclose(P[:,0],P[:,-1],atol=1e-6); pr=r>4 and np.allclose(P[0],P[-1],atol=1e-6)
            if pc: P=P.copy(); P[:,-1]=P[:,0]
            if pr: P=P.copy(); P[-1]=P[0]
            if r>2: P=smooth_(P,nr,0,pr)
            if c>2: P=smooth_(P,nc,1,pc)
            r,c=P.shape[:2]
            if tint is not None and np.ndim(tint)==3: tint=wares.finer(np.broadcast_to(np.asarray(tint,float),np.shape(tint)[:2]+(3,)) if np.shape(tint)[2]==1 else np.asarray(tint,float),r,c)
            elif tint is not None and np.ndim(tint)==2 and len(tint)!=r*c: tint=np.asarray(tint).mean(0)
        if not free: return super().grid(mat,P,UV,tint,flip,smooth)
        W=P@s.M[:3,:3].T+s.M[:3,3]
        if s.hold is not None: h=s.hold; top=np.max(W[...,1]); f=np.zeros((r,c)); [f.__setitem__((int(round(a*(r-1))),int(round(b*(c-1)))),1.) for a,b in h]; l=np.maximum(0,top-W[...,1])
        else: top=W[...,1].max(0,keepdims=True); l=np.maximum(0,top-W[...,1]); f=np.where(l<.035,1.,0.)
        s.into(f'cloth_{s.nc}',(0,0,0)); s.nc+=1; super().grid(mat,P,None,tint,flip,smooth); L=s.d[mat]; L[-1]=L[-1]+(np.c_[f.ravel(),np.full(f.size,(s.nc*.618034+.137)%1)],); s.back()
def hook():
    w0,a0,l0=goods.wheel,goods.awning,goods.lump
    def wheel_(m,x,y,z,R,rng):
        if not isinstance(m,Fine): return w0(m,x,y,z,R,rng)
        k=sum(n.startswith('wheel') for n in m.nodes); m.into(f'wheel_{k}',(m.M@[x,y,z,1])[:3]); w0(m,x,y,z,R,rng); m.back()
    def awning_(m,x0,x1,z0,y0,z1,y1,rng,tint,sag=.10,flap=.35,worn=False,stripe=None):
        if not isinstance(m,Fine): return a0(m,x0,x1,z0,y0,z1,y1,rng,tint,sag,flap,worn,stripe)
        D=np.hypot(z1-z0,y1-y0); W=x1-x0; nv=int((D+flap)/.085)+1; S=np.linspace(0,D+flap,nv); j=(np.searchsorted(S,D)-1)/(nv-1); t=[0,1]+([.5] if W>2.2 else []); m.hold=[(0,b) for b in t]+[(j,b) for b in t]; g=m.grid; n=[0]
        def first(mat,P,**k):
            n[0]+=1
            if n[0]>1: m.hold=None      # patches are sewn to the cloth: they stay with the body of the cloth node
            return g(mat,P,**k)
        m.grid=first
        try: return a0(m,x0,x1,z0,y0,z1,y1,rng,tint,sag,flap,worn,stripe)
        finally: del m.grid; m.hold=None
    b0=goods.basket
    def basket_(m,x,y,z,r,h,rng,tint=(1.5,1.2,.75)):
        """really woven: uprights, a strand in front of one and behind the next, a twisted rim"""
        if not isinstance(m,Fine): return b0(m,x,y,z,r,h,rng,tint)
        st=int(rng.integers(13,18))*2+1; e=rng.uniform(.93,1.07); cc=np.array(tint)*rng.uniform(.8,1.15); q=lambda s: r*(.72+.28*np.sin(s*1.9)); pt=lambda a,s,o: np.c_[x+(q(s)+o)*np.sin(a)*e,np.broadcast_to(y+h*s,np.shape(a)),z+(q(s)+o)*np.cos(a)/e]; tw=max(.0045,r*.026); s0=m.raw if hasattr(m,'raw') else False; m.raw=True
        for i in range(st): a=i/st*2*pi; T_=np.linspace(.0,1.01,7); Mesh.tube(m,BR,pt(np.full(7,a+rng.normal(0,.01)),T_,0.),tw*1.15,5,tint=cc*rng.uniform(.7,1.05))
        n=int(h/(tw*1.75)); k=st*3
        for j in range(n): a=np.linspace(0,2*pi,k+1); o=tw*1.15*np.cos(a*st/2+pi*j); Mesh.tube(m,BR,pt(a,(j+.5)/n+rng.normal(0,.0015),o),tw,5,tint=cc*rng.uniform(.72,1.15))
        for f in(0,pi): a=np.linspace(0,2*pi,90); Mesh.tube(m,BR,pt(a,1.01+.25*tw/h*np.sin(a*19+f),tw*.9*np.cos(a*19+f)),tw*1.25,6,tint=cc*rng.uniform(.9,1.2))
        a=np.linspace(0,2*pi,st+1); m.add(BR,np.r_[[(x,y+.006,z)],pt(a,0.,0.)],[[0,i+1,i+2] for i in range(st)]+[[0,i+2,i+1] for i in range(st)],tint=cc*.7)
        if s0 is False: del m.raw
        return y+h*.72
    for M_ in(goods,wares,yard,trades,carts,lib):
        for k,f in(('wheel',wheel_),('awning',awning_),('basket',basket_)):
            if getattr(M_,k,None) in(w0,a0,b0): setattr(M_,k,f)
def flat_(L):
    o=0; P=[];N=[];U=[];C=[];F=[];X=[]
    for q in L: P.append(q[0]);N.append(q[1]);U.append(q[2]);C.append(q[3]);F.append(q[4]+o);X.append(q[5] if len(q)>5 else np.zeros((len(q[0]),2)));o+=len(q[0])
    return [np.vstack(P),np.vstack(N),np.vstack(U),np.vstack(C),np.vstack(F)],np.vstack(X)
def write(path,nodes):
    bufs=[];V=[];A=[];mats=[];off=0;me=[];no=[];tr=0
    def put_(a,tgt,ct,ty,norm=False,mm=False):
        nonlocal off
        b=a.tobytes(); b+=b'\0'*((4-len(b)%4)%4); V.append(dict(buffer=0,byteOffset=off,byteLength=len(b),target=tgt)); bufs.append(b); off+=len(b); d=dict(bufferView=len(V)-1,componentType=ct,count=len(a) if ty!='SCALAR' else a.size,type=ty)
        if norm: d['normalized']=True
        if mm: d['min']=[float(x) for x in a.min(0)]; d['max']=[float(x) for x in a.max(0)]
        A.append(d); return len(A)-1
    for name,org,D in nodes:
        pr=[]
        for k,(a,x) in D.items():
            P,N,U,C,F,ao=a
            if k not in mats: mats.append(k)
            at=dict(POSITION=put_((P-org).astype('<f4'),34962,5126,'VEC3',mm=True),NORMAL=put_(N.astype('<f4'),34962,5126,'VEC3'),TEXCOORD_0=put_((np.round(U*2048)/2048).astype('<f4'),34962,5126,'VEC2'),COLOR_0=put_(np.clip(np.round(np.c_[np.clip(C/2,0,1),ao]*65535),0,65535).astype('<u2'),34962,5123,'VEC4',True))
            if name.startswith('cloth'): at['TEXCOORD_1']=put_(x.astype('<f4'),34962,5126,'VEC2')
            pr.append(dict(attributes=at,indices=put_(F.astype('<u4').ravel(),34963,5125,'SCALAR'),material=mats.index(k))); tr+=len(F)
        me.append(dict(primitives=pr,name=name)); no.append(dict(mesh=len(me)-1,name=name,translation=[float(v) for v in org]))
    J=dict(asset=dict(version='2.0',generator='nibbio tools/florence/unreal_parts.py'),scene=0,scenes=[dict(nodes=list(range(len(no))))],nodes=no,meshes=me,materials=[dict(name=k,doubleSided=k.startswith('cloth') or k in('rope','grass'),pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.8)) for k in mats],accessors=A,bufferViews=V,buffers=[dict(byteLength=off)])
    j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*((4-len(j)%4)%4); b=b''.join(bufs); raw=path+'.raw.glb'; open(raw,'wb').write(struct.pack('<III',0x46546C67,2,20+len(j)+8+len(b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(b),0x004E4942)+b)
    ext=max(float((a[0].max(0)-a[0].min(0)).max()) for _,_,D in nodes for a,_ in D.values()); import subprocess; vp=int(np.clip(np.ceil(np.log2(ext/.0004)),11,16))
    subprocess.run(['node',lib.RAW+'/npm/node_modules/gltfpack/cli.js','-i',raw,'-o',path,'-cc','-kn','-km','-ke','-kv','-vp',str(vp),'-vtf','-vn','9','-vc','8','-si','0.1','-se',str(round(min(.002,.0006/max(ext,.2)*1.0),6)),'-sv'],check=True,stdout=subprocess.DEVNULL); os.remove(raw); return tr,mats
def main():
    hook(); os.makedirs(OUT_+'/parts',exist_ok=True); A=sys.argv[1:]; IX=OUT_+'/parts.json'; J=json.load(open(IX)) if os.path.exists(IX) else {}; SJ=lib.OUT+'/street/size.json'; SZ=json.load(open(SJ)); t0=time.time()
    import kit; PARTS=dict(wares.PARTS); life=json.load(open(lib.OUT+'/life.json'))['inst']
    for k in life:
        if k.startswith('p_') or k not in kit.KIT: continue
        b=k.rstrip('0123456789'); PARTS[f'life_{b}.{k[len(b):] or 0}']=kit.KIT[k][0]
    for k,f in PARTS.items():
        kind=k.rsplit('.',1)[0]
        if A and k not in A and kind not in A: continue
        m=Fine(); m.hang=kind in HANG; f(m); flat={}; X={}
        for n,(org,d) in m.nodes.items():
            for mat,L in d.items(): a,x=flat_(L); flat[n+'|'+mat]=a; X[n+'|'+mat]=x
        bake(flat,32,ground=-50. if k.startswith(wares.HUNG) else 0.0); wares.dim(flat) if k.startswith('r_') else None
        out=[(n,org,{mat:(flat[n+'|'+mat],X[n+'|'+mat]) for mat in d}) for n,(org,d) in m.nodes.items() if d]; tr,mats=write(f'{OUT_}/parts/{k}.glb',out); P=np.concatenate([a[0] for a in flat.values()]); lo,hi=np.round([P.min(0),P.max(0)],2).tolist()
        J[k]=dict(tris=tr,lo=lo,hi=hi,nodes={n:[round(float(v),4) for v in org] for n,org,_ in out},materials=mats,anchor='wall' if k.startswith(wares.HUNG) else 'ground'); SZ.setdefault(k,[lo,hi]); print(k,tr,len(out),f'{os.path.getsize(f"{OUT_}/parts/{k}.glb")/1e6:.1f} MB {time.time()-t0:.0f}s',flush=True); json.dump(J,open(IX,'w'),separators=(',',':'))
if __name__=='__main__': main()
