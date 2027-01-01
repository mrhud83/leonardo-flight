# pieces of a statue that are seen from behind from most sides are turned round
import numpy as np,glob,os,sys
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D='/home/user/data/florence/statues/'; rng=np.random.default_rng(1)
for f in sorted(glob.glob(D+'*.npz')) if len(sys.argv)<2 else [D+n+'.npz' for n in sys.argv[1:]]:
    Z=dict(np.load(f)); ch=[]
    for L in 'cn':
        ks=[k for k in '01' if f'{L}V{k}' in Z]; V=[];F=[];o=0;own=[]
        for k in ks: V.append(Z[f'{L}V{k}']); F.append(Z[f'{L}F{k}']+o); o+=len(V[-1]); own+=[k]*len(F[-1])
        V=np.vstack(V).astype(float);F=np.vstack(F)
        _,ix=np.unique(np.round(V*1e4).astype(np.int64),axis=0,return_inverse=True); ix=ix.ravel(); E=ix[F]; n=ix.max()+1
        c=connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,2]])),shape=(n,n)),directed=False)[1][E[:,0]]
        sc=rs.EmbreeScene(); TriangleMesh(sc,V.astype(np.float32),F.astype(np.int32)); g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); back=np.zeros(c.max()+1);front=back.copy()
        cen=(V.min(0)+V.max(0))/2; R=np.linalg.norm(np.ptp(V,axis=0))
        for q in range(26):
            a=rng.uniform(0,2*np.pi) if q%2 else rng.uniform(-1,1); el=rng.uniform(-.5,.6); d=np.array([np.sin(a)*np.cos(el),np.sin(el),np.cos(a)*np.cos(el)]); u=np.cross(d,[0,1,0]);u/=np.linalg.norm(u);w=np.cross(u,d); s=rng.uniform(-.5,.5,(30000,2))*R; O=cen+d*R*2+s[:,:1]*u+s[:,1:]*w
            h=sc.run(O.astype(np.float32),np.tile(-d,(len(O),1)).astype(np.float32),output=1); p=h['primID']; p=p[p>=0]; b=(g[p]@-d)>0; back+=np.bincount(c[p[b]],minlength=len(back)); front+=np.bincount(c[p[~b]],minlength=len(back))
        bad=(back>front*1.3)&(back>25); m=bad[c]
        if m.any():
            F[m]=F[m][:,::-1]; o=0;i=0
            for k in ks: nf=len(Z[f'{L}F{k}']); Z[f'{L}F{k}']=(F[i:i+nf]-o).astype(np.int32); i+=nf; o+=len(Z[f'{L}V{k}'])
            ch.append((L,int(bad.sum()),int(m.sum())))
        ch.append((L,'left %.3f'%((np.minimum(back,front)[bad].sum()+back[~bad].sum())/(back+front).sum())))
    if any(len(x)==3 for x in ch): np.savez_compressed(f,**Z)
    print(os.path.basename(f)[:-4],ch,flush=True)
