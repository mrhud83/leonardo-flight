"""Bodies, poses and cloth for the people of 1505. Base body, shape targets, skeleton and weights: MakeHuman assets, CC0 (see docs/SOURCES.md); raw files in /home/user/data/florence/mh, never in the repo.
Dress is built here and hung on the posed body by a small cloth solver (cloth.c)."""
import numpy as np,json,os,subprocess,ctypes,hashlib
from scipy.spatial import cKDTree
MH='/home/user/data/florence/mh/'; WORK='/home/user/data/florence/fig/'; HERE=os.path.dirname(os.path.abspath(__file__)); pi=np.pi
def _lib():
    so=WORK+'cloth_'+hashlib.md5(open(HERE+'/cloth.c','rb').read()).hexdigest()[:8]+'.so'
    if not os.path.exists(so): subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC','-o',so,HERE+'/cloth.c','-lm'])
    return ctypes.CDLL(so)
C=_lib(); fp=lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); ip=lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)); f32=lambda a: np.ascontiguousarray(a,np.float32); i32=lambda a: np.ascontiguousarray(a,np.int32); cf=ctypes.c_float
# ------------------------------------------------------------------------------------------------ body
def _obj():
    V=[];G={};g=None
    for l in open(MH+'base.obj'):
        if l[:2]=='v ': V.append([float(q) for q in l.split()[1:4]])
        elif l[:2]=='g ': g=l.split()[1]; G.setdefault(g,[])
        elif l[:2]=='f ': f=[int(q.split('/')[0])-1 for q in l.split()[1:]]; G[g].append(f if len(f)==4 else f+[f[2]])
    return np.array(V),{k:np.array(v,int) for k,v in G.items()}
BV,GR=_obj(); NV=len(BV)
_T={}
def target(n):
    if n not in _T:
        d=np.zeros((NV,3))
        for l in open(MH+'targets/'+n+'.target'):
            if l[0]!='#' and l.strip(): q=l.split(); d[int(q[0])]=[float(k) for k in q[1:4]]
        _T[n]=d
    return _T[n]
SK=json.load(open(MH+'rigs/default.mhskel')); B=SK['bones']; W_=json.load(open(MH+'rigs/default_weights.mhw'))['weights']
NAMES=[]; 
def _order(b):
    if b in NAMES: return
    if B[b]['parent']: _order(B[b]['parent'])
    NAMES.append(b)
for b in B: _order(b)
IX={b:i for i,b in enumerate(NAMES)}; WT=np.zeros((NV,len(NAMES)))
for b,l in W_.items():
    for i,w in l: WT[i,IX[b]]=w
WT/=np.maximum(WT.sum(1,keepdims=True),1e-9)
def quads(k): return GR[k]
def tris(q): q=np.asarray(q); a=q[:,[0,1,2]]; b=q[q[:,2]!=q[:,3]][:,[0,2,3]]; return np.vstack([a,b])
def shape(sex='male',age=.0,muscle='average',weight='average',face={},height=1.0,child=0.):
    """age 0 young .. 1 old; muscle/weight: min average max or a pair (name, share)"""
    V=BV.copy(); part=[('young',(1-child)*(1-age)),('old',(1-child)*age),('child',child)]
    mix=lambda q: [(q,1.)] if isinstance(q,str) else [(q[0],q[1]),('average',1-q[1])]
    for a,s in part:
        if s<=0: continue
        V+=s*target(f'macrodetails/caucasian-{sex}-{a}')
        for m,x in mix(muscle):
            for w,y in mix(weight): V+=s*x*y*target(f'macrodetails/universal-{sex}-{a}-{m}muscle-{w}weight')
    for n,s in face.items(): V+=s*target(n)
    V=V*.1; b=V[np.unique(quads('body'))]; k=height/(b[:,1].max()-b[:,1].min()); V=(V-[0,b[:,1].min(),0])*k; return V
def joints(V): return {n:V[i].mean(0) for n,i in SK['joints'].items()}
def rot(axis,deg):
    a=np.radians(deg); c,s=np.cos(a),np.sin(a); x,y,z=np.asarray(axis,float)/np.linalg.norm(axis); return np.array([[c+x*x*(1-c),x*y*(1-c)-z*s,x*z*(1-c)+y*s],[y*x*(1-c)+z*s,c+y*y*(1-c),y*z*(1-c)-x*s],[z*x*(1-c)-y*s,z*y*(1-c)+x*s,c+z*z*(1-c)]])
AX=dict(x=(1,0,0),y=(0,1,0),z=(0,0,1))
def pose(V,P,move=(0,0,0)):
    """P: {bone: 'x20 z-5'} turns in degrees at the head of the bone, carried on to its children. Small letters: about the axes of the world as the limb hangs now; capitals: about the axes of the resting pose. 'bone.*' does both sides. On the right side y and z are mirrored, so z- always means towards the middle"""
    J=joints(V); Q={}
    for b,s in P.items():
        for side in(('.L','.R') if b.endswith('.*') else ('',)): n=b[:-2]+side if side else b; Q[n]=((Q[n][0]+' ' if n in Q else '')+s,n.endswith('.R'))
    M=[None]*len(NAMES)
    for i,b in enumerate(NAMES):
        p=B[b]['parent']; h=J[B[b]['head']]; Mp=M[IX[p]] if p else np.eye(4); R=np.eye(3)
        if b in Q:
            s,mir=Q[b]; Rp=Mp[:3,:3]
            for t in s.split():
                if t[0] in 'dt' and (t[1]==':' ):     # d:x,y,z = point the limb that way (on the right side x is mirrored); t:deg = turn it about itself
                    end=dict(upperarm01='lowerarm01',lowerarm01='wrist',upperleg01='lowerleg01',lowerleg01='foot',wrist='finger3-1',foot='toe3-1').get(b[:-2]); tl=J[B[end+b[-2:]]['head']]-h if end else J[B[b]['tail']]-h; cu=Rp@R@tl; cu/=np.linalg.norm(cu)
                    if t[0]=='t': r=rot(cu,float(t[2:])*(-1 if mir else 1))
                    else:
                        v=np.array([float(k) for k in t[2:].split(',')])*[-1 if mir else 1,1,1]; v/=np.linalg.norm(v); ax=np.cross(cu,v); r=rot(ax if np.linalg.norm(ax)>1e-6 else (1,0,0),np.degrees(np.arctan2(np.linalg.norm(ax),cu@v)))
                    R=Rp.T@r@Rp@R; continue
                a=t[0]; d=float(t[1:]); d=-d if mir and a.lower()!='x' else d; r=rot(AX[a.lower()],d); R=(r if a.isupper() else Rp.T@r@Rp)@R if a.isupper() else (Rp@R).T@r@(Rp@R) if False else Rp.T@r@Rp@R
        A=np.eye(4); A[:3,:3]=R; A[:3,3]=h-R@h; M[i]=Mp@A
    M=np.array(M); X=np.einsum('vb,bij->vij',WT,M); return np.einsum('vij,vj->vi',X[:,:3,:3],V)+X[:,:3,3]+np.array(move),M
def normals(V,F):
    N=np.zeros_like(V); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); 
    for k in range(3): 
        for c in range(3): N[:,c]+=np.bincount(F[:,k],n[:,c],len(V))
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
class Mesh2:
    """points, quads or triangles, colour, kind of surface"""
    def __init__(s,V,Q): s.V=np.asarray(V,float); s.Q=np.asarray(Q,int)
    def compact(s): u,i=np.unique(s.Q,return_inverse=True); s.ids=u; s.V=s.V[u]; s.Q=i.reshape(s.Q.shape); return s
    @property
    def F(s): return tris(s.Q) if s.Q.shape[1]==4 else s.Q
def subdiv(V,Q,smooth=True,attrs=()):
    """one Catmull-Clark step on quads (border kept); attrs: per point values carried along"""
    Q=np.asarray(Q); tri=Q[:,2]==Q[:,3]; n=len(V); A=[np.asarray(a,float) for a in attrs]
    E=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); f=np.tile(np.arange(len(Q)),4); ok=E[:,0]!=E[:,1]; S=np.sort(E,1); key=S[:,0].astype(np.int64)*n+S[:,1]; u,inv,cnt=np.unique(key[ok],return_inverse=True,return_counts=True); ea,eb=u//n,u%n; full=np.full(len(E),-1); full[ok]=inv; ne=len(u)
    def fpt(X): w=np.where(tri,1/3,.25)[:,None]; return (X[Q[:,0]]+X[Q[:,1]]+X[Q[:,2]]+np.where(tri[:,None],0,X[Q[:,3]]))*w
    def ept(X,Fp,s):
        m=(X[ea]+X[eb])/2
        if not s: return m
        a=np.zeros((ne,X.shape[1])); np.add.at(a,inv,Fp[f[ok]]); q=cnt==2; m[q]=m[q]/2+a[q]/4; return m
    def vpt(X,Fp,s):
        if not s: return X.copy()
        F_=np.zeros_like(X); nf=np.zeros(n); 
        for k in range(4): o=~tri if k==3 else np.ones(len(Q),bool); np.add.at(F_,Q[o,k],Fp[o]); np.add.at(nf,Q[o,k],1)
        R=np.zeros_like(X); nr=np.zeros(n); m=(X[ea]+X[eb])/2; np.add.at(R,ea,m); np.add.at(R,eb,m); np.add.at(nr,ea,1); np.add.at(nr,eb,1); bd=cnt==1; isb=np.zeros(n,bool); isb[ea[bd]]=isb[eb[bd]]=True
        k=np.maximum(nr,1)[:,None]; O=(F_/np.maximum(nf,1)[:,None]+2*R/k+(k-3)*X)/k; RB=np.zeros_like(X); np.add.at(RB,ea[bd],m[bd]); np.add.at(RB,eb[bd],m[bd]); O[isb]=X[isb]/2+RB[isb]/4; lone=nr==0; O[lone]=X[lone]; return O
    out=[]
    for X,s in [(np.asarray(V,float),smooth)]+[(a.reshape(n,-1),False) for a in A]: Fp=fpt(X); out.append(np.vstack([vpt(X,Fp,s),ept(X,Fp,s),Fp]))
    L=len(Q); e=full.reshape(4,L); fv=n+ne+np.arange(L); q4=[]
    for k in range(4):
        o=~tri if k==3 else np.ones(L,bool); pr=e[(k+3)%4].copy(); 
        if k==0: pr=np.where(tri,e[3],pr)
        q4.append(np.c_[Q[:,k],n+e[k],fv,n+pr][o] if k!=2 else np.c_[Q[:,2],n+np.where(tri,e[3],e[2]),fv,n+e[1]])
    return out[0],np.vstack(q4),[a.squeeze() if a.shape[1]==1 else a for a in out[1:]]
# ------------------------------------------------------------------------------------------------ distance field, cloth
class Field:
    def __init__(s,parts,h=.01,pad=.12,lo=None,hi=None):
        P=[];N=[]
        for V,F in parts:
            n=normals(V,F); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; L=np.maximum(np.linalg.norm(b-a,axis=1),np.linalg.norm(c-a,axis=1)); fn=np.cross(b-a,c-a); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); P.append(V);N.append(n)
            for lev in(2,4,8):
                o=L>(lev/2)*h*.9
                if not o.any(): break
                for i in range(lev+1):
                    for j in range(lev+1-i): u,v=i/lev,j/lev; P.append((a+(b-a)*u+(c-a)*v)[o]); w=(n[F[:,0]]*(1-u-v)+n[F[:,1]]*u+n[F[:,2]]*v)[o]; N.append(w)
        P=np.vstack(P);N=np.vstack(N); s.h=h; s.org=f32((P.min(0) if lo is None else np.array(lo))-pad); top=(P.max(0) if hi is None else np.array(hi))+pad; s.dim=i32(np.ceil((top-s.org)/h)+1); g=[s.org[k]+h*np.arange(s.dim[k]) for k in range(3)]; X=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3)
        kd=cKDTree(P); D3=tuple(s.dim); co=[np.arange(0,n+3,4)[:(n+3)//4] for n in D3]; Xc=np.stack(np.meshgrid(*[s.org[k]+h*(co[k]+1.5) for k in range(3)],indexing='ij'),-1).reshape(-1,3); dc,_=kd.query(Xc,k=1,distance_upper_bound=.10+4*h); near=np.isfinite(dc).reshape([len(c) for c in co]).repeat(4,0).repeat(4,1).repeat(4,2)[:D3[0],:D3[1],:D3[2]].reshape(-1); w=np.flatnonzero(near); d=np.full(len(X),np.inf); i=np.zeros(len(X),int); d[w],i[w]=kd.query(X[w],k=1,distance_upper_bound=.10,workers=1); ok=np.isfinite(d); out=np.full(len(X),.10); 
        # sign from the mean of the nearest few normals would blur thin parts: the nearest one does
        sg=np.sign(np.einsum('ij,ij->i',X[ok]-P[i[ok]],N[i[ok]])); out[ok]=d[ok]*np.where(sg==0,1,sg)
        # cells farther than 10 cm inside do not exist in a body with arms; keep them outside
        s.d=f32(out)
    def args(s): return fp(s.d),ip(s.dim),fp(s.org),cf(s.h)
    def push(s,X,gap,it=8): X=f32(X); g=f32(np.broadcast_to(gap,len(X))); C.push(len(X),fp(X),fp(g),*s.args(),it); return X.astype(float)
    def dist(s,X): X=f32(X); o=np.zeros(len(X),np.float32); C.sample(len(X),fp(X),fp(o),*s.args()); return o
def merge(A,B2): return Field.__new__(Field) if False else None
def edges(Q):
    Q=np.asarray(Q); four=Q.shape[1]==4; E=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]] if four else [Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]); E=np.unique(np.sort(E[E[:,0]!=E[:,1]],1),axis=0); D=np.vstack([Q[:,[0,2]],Q[:,[1,3]]]) if four else np.zeros((0,2),int); D=D[D[:,0]!=D[:,1]]; return E,np.unique(np.sort(D,1),axis=0)
def bends(Q,E,n):
    """second neighbours straight across a point: resist folding"""
    nb=[[] for _ in range(n)]
    for a,b in E: nb[a].append(b); nb[b].append(a)
    qs=[set() for _ in range(n)]
    for q in Q:
        for a in q: qs[a].update(q)
    out=set()
    for i in range(n):
        for a in nb[i]:
            for b in nb[i]:
                if a<b and b not in qs[a]: out.add((a,b))
    return np.array(sorted(out),int).reshape(-1,2)
def drape(V,Q,field,hold=None,rest=None,ease=1.0,seams=None,gap=.006,mu=.5,steps=260,iters=14,dt=.008,damp=.985,self=.007,stiff=.9,shear=.35,bend=.06,floor=.012,vel=None,grav=(0,-9.8,0)):
    """V start, rest: points whose distances are the cloth's own lengths (default V)"""
    n=len(V); E,D=edges(Q); K=bends(Q,E,n); R=V if rest is None else rest; ln=lambda e: np.linalg.norm(R[e[:,0]]-R[e[:,1]],axis=1)*ease
    e=[E,D,K]; l=[ln(E),ln(D),ln(K)]; k=[np.full(len(E),stiff),np.full(len(D),shear),np.full(len(K),bend)]
    if seams is not None and len(seams): e.append(np.asarray(seams)); l.append(np.zeros(len(seams))); k.append(np.full(len(seams),1.))
    e=i32(np.vstack(e)); l=f32(np.concatenate(l)); k=f32(np.concatenate(k)); o=np.random.default_rng(0).permutation(len(e)); e,l,k=i32(e[o]),f32(l[o]),f32(k[o])
    x=f32(V); v=f32(np.zeros_like(V) if vel is None else vel); w=f32(np.ones(n) if hold is None else np.where(hold,0.,1.)); g=f32(np.array(grav))
    C.sim(n,fp(x),fp(v),fp(w),len(e),ip(e),fp(l),fp(k),*field.args(),cf(gap),cf(mu),cf(dt),steps,iters,cf(damp),cf(self),cf(floor),fp(g)); return x.astype(float)
# ------------------------------------------------------------------------------------------------ looking
def look(parts,fn,size=(420,900),views=(0,35,180),box=None,sun=(.5,.8,.6)):
    from PIL import Image
    L=np.array(sun,float); L/=np.linalg.norm(L); ims=[]
    for a in views:
        R=rot((0,1,0),-a); W,H=size; out=np.full((H,W,3),.75,np.float32); z=np.full((H,W),1e9,np.float32); out=f32(out); z=f32(z)
        for V,F,c in parts:
            P=V@R.T; N=normals(V,F)@R.T; s=np.abs(N@L)*.75+.25+.12*N[:,1]; b=box or (-.55,.0,.55,1.95); k=min(W/(b[2]-b[0]),H/(b[3]-b[1])); X=f32(np.c_[(P[:,0]-(b[0]+b[2])/2)*k+W/2,H-(P[:,1]-b[1])*k,-P[:,2]]); col=f32(np.clip(np.broadcast_to(c,(len(V),3))*s[:,None],0,1)); C.raster(len(F),ip(i32(F)),fp(X),fp(col),W,H,fp(out),fp(z))
        ims.append((np.clip(out,0,1)**(1/2.2)*255).astype('u1'))
    Image.fromarray(np.hstack(ims)).save(fn)
