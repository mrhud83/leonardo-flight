"""Near models of the carved figures (15 m and further) made again from their film models. Every lock of hair is a small closed part of its own: thinned together
with the body they collapsed into flat double faces without a normal. Here each lock becomes a small solid of 6 points and only the large parts are thinned.
python3 statue_near.py"""
import numpy as np, glob, os, fast_simplification as fs, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
from scipy.spatial import ConvexHull, cKDTree
DIR='/home/user/data/florence/statues/'
def dups(F): return (np.unique(np.sort(F,1),axis=0,return_counts=True)[1]>1).sum()
def near(V,F,C,body):
    n,l=cc(sp.coo_matrix((np.ones(len(F)*2),(F[:,[0,1]].ravel(),F[:,[1,2]].ravel())),(len(V),)*2),False); fl=l[F[:,0]]; cnt=np.bincount(fl,minlength=n); lo=np.full((n,3),9e9); hi=-lo; np.minimum.at(lo,l,V); np.maximum.at(hi,l,V); big=(cnt>=420)|((hi-lo).max(1)>.2); tot=cnt[big].sum(); oV=[];oF=[];o=0
    def put(v,f):
        nonlocal o
        oV.append(v); oF.append(f+o); o+=len(v)
    for c in np.nonzero(cnt)[0]:
        f=F[fl==c]; ix,g=np.unique(f,return_inverse=True); v=V[ix].astype(np.float32); g=g.reshape(-1,3)
        if big[c]:
            t=max(40,int(body*cnt[c]/tot))
            for k in(1,1.5,2):
                a,b=fs.simplify(v,g.astype(np.int32),target_count=int(min(len(g),t*k)),agg=5)
                if not dups(b): break
            b=b[np.unique(np.sort(b,1),axis=0,return_index=True)[1]]; put(a,b)
        else:
            if np.ptp(v,0).max()<.012: continue
            p=[int(v[:,1].argmax())]; d=np.linalg.norm(v-v[p[0]],axis=1)
            for _ in range(5): q=int(d.argmax()); p.append(q); d=np.minimum(d,np.linalg.norm(v-v[q],axis=1))
            w=v[p]
            try: h=ConvexHull(w)
            except Exception: continue
            f=h.simplices.copy(); m=w.mean(0); nr=np.cross(w[f[:,1]]-w[f[:,0]],w[f[:,2]]-w[f[:,0]]); s=(nr*(w[f].mean(1)-m)).sum(1)<0; f[s]=f[s][:,::-1]; put(w,f)
    a=np.vstack(oV); b=np.vstack(oF); return a.astype(np.float32),b.astype(np.int32),C[cKDTree(V).query(a)[1]]
def outward(V,F):
    """closed parts wound inside out (books) and open sheets that face the body (scrolls) are turned"""
    n,l=cc(sp.coo_matrix((np.ones(len(F)*2),(F[:,[0,1]].ravel(),F[:,[1,2]].ravel())),(len(V),)*2),False); fl=l[F[:,0]]; m=np.zeros((n,3)); w=np.bincount(l,minlength=n); [np.add.at(m[:,k],l,V[:,k]) for k in range(3)]; m/=np.maximum(w,1)[:,None]
    q=V[F].astype(float)-m[fl][:,None]; vol=np.bincount(fl,(np.cross(q[:,0],q[:,1])*q[:,2]).sum(1)/6,n); e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u,i,c=np.unique(e,axis=0,return_index=True,return_counts=True); op=np.zeros(n,bool); op[l[u[c==1][:,0]]]=True
    fc=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); an=np.stack([np.bincount(fl,fc[:,k],n) for k in range(3)],1); ar=np.bincount(fl,np.linalg.norm(fc,axis=1),n); r=(m-V.mean(0))*[1,0,1]; r/=np.maximum(np.linalg.norm(r,axis=1),1e-6)[:,None]; bad=((vol<0)&~op)|(op&((an*r).sum(1)<-.35*ar));  F=F.copy(); k=bad[fl]; F[k]=F[k][:,::-1]; return F,int(bad.sum())
if __name__=='__main__':
    for f in sorted(glob.glob(DIR+'*.npz')):
        D=dict(np.load(f)); s=os.path.basename(f)[:-4]; r=[]
        for k in(0,1):
            if f'cF{k}' not in D or not(s=='louis' or k==0) or s in('david','dovizia','zuccone'): continue
            D[f'cF{k}'],nb=outward(D[f'cV{k}'],D[f'cF{k}']); body=4200*(2 if s in('christ_thomas','coronati') else 1); a,b,c=near(D[f'cV{k}'],D[f'cF{k}'],D[f'cC{k}'],body); D[f'nV{k}'],D[f'nF{k}'],D[f'nC{k}']=a,b,c.astype(D[f'cC{k}'].dtype); r.append((k,len(a),len(b),'dup',int(dups(b)),'turned',nb))
        if r: np.savez_compressed(f,**D)
        print(s,r)
