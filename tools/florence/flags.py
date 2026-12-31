"""Flags of April 1505 in a light wind, worked out by a small cloth solver (flags.c) and kept as moving points: python3 flags.py -> data/florence/landmarks/flags.bin
Each kind is a loop of about 8 s at 20 pictures a second, 16 bit; the page glides between the pictures. Cloth: silk and light wool, 0.10 to 0.16 kg/m2. Wind 2 to 3 m/s, as the machine flies in."""
import numpy as np,ctypes,subprocess,os,json,gzip,struct
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/../../data/florence/landmarks/flags.bin'; SO='/tmp/flags.so'
subprocess.run(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC','-o',SO,HERE+'/flags.c','-lm'],check=True); C=ctypes.CDLL(SO)
fp=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); ip=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)); cf=ctypes.c_float
def run(hoist,fly,nx,ny,U,kg,seed,taper=lambda u:1.,hang=False,gust=.5,fps=20,T=8.4,fade=1.2,wall=-99.):
    """grid nx (along the fly) x ny (down the hoist). hang: held along its top edge by a bar instead of along the staff"""
    u=np.linspace(0,1,nx); v=np.linspace(0,1,ny); X=np.zeros((ny,nx,3)); R=np.zeros((ny,nx,2))
    for j in range(ny):
        for i in range(nx): h=hoist*taper(u[i]); R[j,i]=(u[i]*fly,(.5-v[j])*h if not hang else -v[j]*hoist)
    X[...,0]=R[...,0]*(.6 if not hang else .97) if not hang else .0; X[...,1]=R[...,1]; X[...,2]=.02*np.sin(R[...,0]*5) if not hang else (R[...,0]-fly/2)*.90
    if hang: X[...,0]=.05+.055*np.sin(R[...,0]*11+1.)*(1+.4*np.sin(R[...,0]*3.1))
    I=np.arange(nx*ny).reshape(ny,nx); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]).astype(np.int32)
    E=[];c=[]
    def link(a,b,k): E.append(np.c_[a.ravel(),b.ravel()]); c.append(np.full(a.size,k))
    link(I[:,:-1],I[:,1:],2e-7); link(I[:-1],I[1:],2e-7); link(I[:-1,:-1],I[1:,1:],4e-5); link(I[1:,:-1],I[:-1,1:],4e-5); link(I[:,:-2],I[:,2:],6e-3); link(I[:-2],I[2:],6e-3)
    E=np.vstack(E).astype(np.int32); c=np.concatenate(c).astype(np.float32); r=R.reshape(-1,2); L=np.linalg.norm(r[E[:,0]]-r[E[:,1]],axis=1).astype(np.float32); o=np.random.default_rng(seed).permutation(len(E)); E,c,L=np.ascontiguousarray(E[o]),np.ascontiguousarray(c[o]),np.ascontiguousarray(L[o])
    A=np.zeros(nx*ny); q=r[F]; ar=np.abs(np.cross(np.c_[q[:,1]-q[:,0],np.zeros(len(q))],np.c_[q[:,2]-q[:,0],np.zeros(len(q))])[:,2])/2; [np.add.at(A,F[:,k],ar/3) for k in range(3)]; w=(1/(A*kg)).astype(np.float32).reshape(ny,nx)
    if hang: w[0]=0
    else: w[:,0]=0
    w=np.ascontiguousarray(w); dt=1/960.; ev=int(round(1/fps/dt)); n=int((T+fade)*fps); warm=int(5/dt); steps=warm+n*ev; out=np.zeros((n,nx*ny,3),np.float32); x=np.ascontiguousarray(X.reshape(-1,3).astype(np.float32)); vel=np.zeros_like(x)
    C.flag(nx*ny,fp(x),fp(vel),fp(w),len(F),ip(F),len(E),ip(E),fp(L),fp(c),cf(U),cf(gust),seed,cf(dt),steps,ev,warm,cf(wall),fp(out))
    m=int(T*fps); k=n-m; s=np.linspace(0,1,k+2)[1:-1][:,None,None]; s=s*s*(3-2*s); loop=out[:m].copy(); loop[:k]=out[m:]*(1-s)+out[:k]*s       # the end runs over into the beginning
    return loop,R,F
KINDS=dict(
 vexillum=lambda: run(1.7,2.9,45,25,2.7,.12,11), vexillum_b=lambda: run(1.5,2.5,41,23,2.2,.13,23),
 pennant=lambda: run(.62,3.4,53,11,2.9,.10,37,taper=lambda u:1-.72*u), gonfalon=lambda: run(2.5,1.5,21,37,-.75,.15,41,hang=True,gust=2.4,wall=-.10))
if __name__=='__main__':
    H={};B=[];off=0
    for k,f in KINDS.items():
        P,R,F=f(); lo,hi=P.min((0,1)),P.max((0,1)); q=np.round((P-lo)/(hi-lo)*65535).astype('<u2'); q=np.concatenate([q,np.zeros(q.shape[:2]+(1,),'<u2')],-1); b=q.tobytes(); ny,nx=R.shape[:2]
        H[k]=dict(at=off,frames=len(P),nx=nx,ny=ny,lo=lo.tolist(),hi=hi.tolist(),size=[float(R[...,0].max()),float(np.ptp(R[...,1]))],taper=.72 if k=='pennant' else 0,hang=k=='gonfalon',fps=20); B.append(b); off+=len(b); print(k,P.shape,'reach',(hi-lo).round(2),'tip height',P[:,nx//2 if k=='gonfalon' else ny//2*nx+nx-1,1].mean().round(2),'jump at the seam',np.abs(P[0]-P[-1]).max().round(3),'typical step',np.abs(np.diff(P,axis=0)).max((1,2)).mean().round(3)); np.save('/tmp/claude-0/s/681497673704/scratchpad/fl_'+k+'.npy',P)
    h=json.dumps(H).encode(); h+=b' '*(-len(h)%4); open(OUT,'wb').write(gzip.compress(struct.pack('<I',len(h))+h+b''.join(B),9)); print(os.path.getsize(OUT)/1e6,'MB')
