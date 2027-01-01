"""The coloured marbles for the middle and far levels. lod.mjs writes the plain facets and the full model; here every facet of marble gets a place in one picture (paint.webp) and
the colour of the full model is read into it by rays, so that green bands, red fields and frames stay when the thousands of inlaid plates are gone. Called by lod.mjs, or: python3 paint.py"""
import numpy as np, json, glob, os, sys, time
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
C='/home/user/data/florence/lod/paint/'; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../data/florence/landmarks/'); W=4096; PAD=3
def load(f):
    b=open(f,'rb').read(); n=int.from_bytes(b[:4],'little'); h=json.loads(b[4:4+n]); o=4+n; P=np.frombuffer(b,np.float32,h['n']*3,o).reshape(-1,3); o+=h['n']*12; A=np.frombuffer(b,np.float32,h['n']*10,o).reshape(-1,10); o+=h['n']*40; I=np.frombuffer(b,np.uint32,h['m'],o).reshape(-1,3); return h,P.astype(np.float64),A,I
def charts(P,A,I,fam):
    """facets that touch and lie in one plane -> one rectangle each"""
    M=np.isin(A[I[:,0],9].astype(int),fam); T=np.nonzero(M)[0]; a,b,c=(P[I[T,k]] for k in range(3)); n=np.cross(b-a,c-a); l=np.linalg.norm(n,axis=1); ok=l>1e-7; T,a,b,c,n,l=T[ok],a[ok],b[ok],c[ok],n[ok],l[ok]; n/=l[:,None]; d=(a*n).sum(1)
    pk=np.c_[np.round(n*16),np.round(d/.12)].astype(np.int64); pk=np.unique(pk,axis=0,return_inverse=True)[1].reshape(-1); N=len(T); V=np.r_[a,b,c]; vk=np.c_[np.round(V/.02).astype(np.int64),np.tile(pk,3)]; vk=np.unique(vk,axis=0,return_inverse=True)[1].reshape(-1)
    k,lab=connected_components(coo_matrix((np.ones(3*N),(np.tile(np.arange(N),3),N+vk)),shape=(N+vk.max()+1,)*2),directed=False); lab=np.unique(lab[:N],return_inverse=True)[1]; out=[]
    o=np.argsort(lab,kind='stable'); cut=np.r_[0,np.nonzero(np.diff(lab[o]))[0]+1,N]
    for i in range(len(cut)-1):
        t=o[cut[i]:cut[i+1]]; w=l[t]; m=(n[t]*w[:,None]).sum(0); m/=np.linalg.norm(m); e=np.cross((0,1.,0),m) if abs(m[1])<.95 else np.array((1.,0,0)); e/=np.linalg.norm(e); f=np.cross(m,e); Q=np.stack([a[t],b[t],c[t]],1); u=Q@e; v=Q@f; out.append(dict(t=T[t],n=m,e=e,f=f,u=u,v=v,lo=(u.min(),v.min()),hi=(u.max(),v.max()),h=(Q@m).mean(),area=w.sum()/2))
    return out
def halve(c):
    """a piece that fills little of its rectangle (a ring, an L) is cut in two along the longer side"""
    w=np.subtract(c['hi'],c['lo']); 
    if c['area']>.42*w[0]*w[1] or len(c['t'])<2 or c['area']<2: return [c]
    k=int(w[1]>w[0]); q=(c['u'],c['v'])[k].mean(1); m=q>(c['lo'][k]+c['hi'][k])/2
    if m.all() or not m.any(): return [c]
    out=[]
    for s in(m,~m): u,v=c['u'][s],c['v'][s]; A=np.abs((u[:,1]-u[:,0])*(v[:,2]-v[:,0])-(u[:,2]-u[:,0])*(v[:,1]-v[:,0])).sum()/2; out+=halve(dict(c,t=c['t'][s],u=u,v=v,lo=(u.min(),v.min()),hi=(u.max(),v.max()),area=A))
    return out
def seen(sc,L,least=.35):
    """only pieces large enough to carry a pattern and from which the sky can be seen; the rest keep the plain surface with a mean tone"""
    L=[q for c in L if c['area']>=least and abs(c['n'][1])<.8 and min(c['hi'][0]-c['lo'][0],c['hi'][1]-c['lo'][1])>.12 for q in halve(c)]; r=np.random.default_rng(3); K=48; O=[]; D=[]
    for c in L: k=r.integers(0,len(c['u']),K); w=r.dirichlet((1,1,1),K); u=(c['u'][k]*w).sum(1); v=(c['v'][k]*w).sum(1); d=r.normal(size=(K,3)); d/=np.linalg.norm(d,axis=1)[:,None]; d+=c['n']*1.02; O.append(u[:,None]*c['e']+v[:,None]*c['f']+(c['h']+.2)*c['n']); D.append(d/np.linalg.norm(d,axis=1)[:,None])
    if not L: return L
    h=np.asarray(sc.run(np.concatenate(O).astype(np.float32),np.concatenate(D).astype(np.float32),query='OCCLUDED')).reshape(-1,K); return [c for c,q in zip(L,(h==-1).sum(1)) if q>=5]
def pack(R,w,stop=1e9):
    """each rectangle, tall ones first, goes to the lowest free place of the skyline"""
    o=sorted(range(len(R)),key=lambda i:(-R[i]['H'],-R[i]['W'])); X=[0]; Y=[0]; top=0
    for i in o:
        r=R[i]; a,b=r['W'],r['H']; best=(1e9,0,0); n=len(X)
        for k in range(n):
            x=X[k]
            if x+a>w: break
            y=Y[k]; q=k+1
            if y>=best[0]: continue
            while q<n and X[q]<x+a: y=max(y,Y[q]); q+=1
            if y<best[0]: best=(y,k,q)
        y,k,q=best; x=X[k]; r['x'],r['y']=x,y; end=x+a; tail=Y[q-1]; e1=X[q] if q<n else w; nx,ny=[x],[y+b]
        if end<e1: nx.append(end); ny.append(tail)
        X[k:q]=nx; Y[k:q]=ny; top=max(top,y+b)
        if top>stop: return top
    return top
def rnd(a,b): n=(a.astype(np.int64)*374761393+b.astype(np.int64)*668265263)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def soft(u,v,s): i,j=np.floor(u),np.floor(v); a,b=u-i,v-j; a=a*a*(3-2*a); b=b*b*(3-2*b); i+=s*57; return (rnd(i,j)*(1-a)+rnd(i+1,j)*a)*(1-b)+(rnd(i,j+1)*(1-a)+rnd(i+1,j+1)*a)*b
def courses(T,w,nn,m,mat):
    """bare masonry seen from afar: beds of stone that wander, every stone its own tone, deep or limed joints, damp runs under the edge and round the putlog holes"""
    k=np.ones((len(m),3)); 
    if not m.any(): return k
    p=(T[m]*w[m][...,None]).sum(1); n=nn[m]; u=np.where(np.abs(n[:,0])>np.abs(n[:,2]),p[:,2],p[:,0]); v=p[:,1]+.06*(soft(u/1.9,p[:,1]/2.3,1)-.5)*2; big=soft(u/4.5,v/3.,2)*.6+soft(u/1.3,v/1.1,3)*.4; run=soft(u/.55,v/6.,4)*.6+soft(u/.21,v/2.6,5)*.4
    ht=.23; r=np.floor(v/ht); L=.30+.34*rnd(r,r*0+7); c=np.floor(u/L+rnd(r,r*0+3)*9); a=rnd(c,r); b=rnd(c+91,r); fv=v/ht-r; fu=u/L+rnd(r,r*0+3)*9-c
    joint=np.maximum(np.clip(1-np.minimum(fv,1-fv)*ht/.035,0,1),np.clip(1-np.minimum(fu,1-fu)*L/.03,0,1)); lime=np.clip((big-.45)*4,0,1)[:,None]
    t=(.62+.72*a)[:,None]*np.where(b[:,None]<.16,(1.10,.98,.84),np.where(b[:,None]<.30,(.90,.98,1.10),(1.,1.,1.))); t=t*(1-joint[:,None])+joint[:,None]*(lime*np.array((1.25,1.27,1.30))+(1-lime)*np.array((.55,.54,.53))); t=t*(.72+.5*big)[:,None]*(1-.42*np.clip((run-.52)*3.2,0,1))[:,None]; k[m]=t; return k
def main():
    t0=time.time(); names=json.load(open(C+'names.json')); ALB=np.array(names['albedo']); fam=names['marble']; rock=names.get('rock',[]); J=[]; S={}
    for nm in names['places']:
        h,P,A,I=load(C+nm+'.near.raw'); sc=rs.EmbreeScene(); TriangleMesh(sc,P[I].astype(np.float32)); S[nm]=(sc,P,A,I)
        for lv in('mid','far'):
            h,p,a,i=load(f'{C}{nm}.{lv}.raw'); L=charts(p,a,i,fam+rock); n0=len(L); L=seen(sc,L); [J.append(dict(c,nm=nm,lv=lv)) for c in L]; print(nm,lv,n0,'pieces, large and in sight',len(L),f'{sum(c["area"] for c in L):.0f} m2',flush=True)
    area={l:sum(c['area'] for c in J if c['lv']==l) for l in('mid','far')}; tx=.045
    while True:
        for c in J: s=tx if c['lv']=='mid' else max(.20,tx*3.2); c['s']=s; c['W']=int(np.ceil((c['hi'][0]-c['lo'][0])/s))+1+2*PAD; c['H']=int(np.ceil((c['hi'][1]-c['lo'][1])/s))+1+2*PAD
        h=pack(J,W,W) if max(c['W'] for c in J)<=W else 1e9
        if h<=W: break
        tx*=1.04
    HH=2048 if h<=2048 else 4096; print(f'{len(J)} rectangles, marble mid {area["mid"]:.0f} m2 far {area["far"]:.0f} m2, texel {tx*100:.1f} cm, rows used {h} of {HH}',flush=True); im=np.zeros((HH,W,3),np.float32); wt=np.zeros((HH,W),np.float32)
    rng=np.random.default_rng(1); SS=2
    def shoot(sc,A,I,P,O,D,far):
        h=sc.run(O.astype(np.float32),D.astype(np.float32),dists=np.full(len(O),far,np.float32),output=1); pr=h['primID']; ok=pr>=0; col=np.zeros((len(O),3)); ao=np.ones(len(O)); q=pr[ok]; F=I[q]; w=np.stack([1-h['u'][ok]-h['v'][ok],h['u'][ok],h['v'][ok]],1); nn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); front=(nn*D[ok]).sum(1)<0
        col[ok]=ALB[A[F[:,0],9].astype(int)]*(A[F][:,:,3:6]*w[...,None]).sum(1)*2; ao[ok]=(A[F][:,:,6]*w).sum(1); col[ok]*=courses(P[F][:,:,:],w,nn,np.isin(A[F[:,0],9].astype(int),rock),A[F[:,0],9].astype(int)); g=ok.copy(); g[ok]=front; return g,col,ao
    for nm in names['places']:
        sc,P,A,I=S[nm]; L=[c for c in J if c['nm']==nm]; B=[]; X=[]
        def flush():
            if not B: return
            O=np.concatenate([b[0] for b in B]); N=np.concatenate([b[1] for b in B]); g,col,ao=shoot(sc,A,I,P,O+N*.14,-N,.6); m=~g
            if m.any(): g2,c2,a2=shoot(sc,A,I,P,(O+N*.75)[m],-N[m],1.6); i=np.nonzero(m)[0]; col[i]=c2; ao[i]=a2; g[i]=g2
            k=0
            for c in X:
                n=c['W']*c['H']*SS*SS; G=g[k:k+n].reshape(c['H'],c['W'],-1); K=col[k:k+n].reshape(c['H'],c['W'],-1,3); Q=ao[k:k+n].reshape(c['H'],c['W'],-1); k+=n; s=G.sum(2); mean=K[G].mean(0) if G.any() else np.array((.6,.58,.53)); qm=Q[G].mean() if G.any() else 1.; K=K*np.clip(Q/max(qm,.05),.45,1.2)[...,None]**.6
                v=(K*G[...,None]).sum(2)+mean*(G.shape[2]-s)[...,None]; im[c['y']:c['y']+c['H'],c['x']:c['x']+c['W']]=v/G.shape[2]; wt[c['y']:c['y']+c['H'],c['x']:c['x']+c['W']]=1
            B.clear(); X.clear()
        z=0
        for c in L:
            gx,gy,a,b=np.meshgrid(np.arange(c['W']),np.arange(c['H']),(np.arange(SS)+.5)/SS,(np.arange(SS)+.5)/SS); gx,gy,a,b=(q.ravel() for q in(gx,gy,a,b))      # order H,W,samples
            j=rng.uniform(-.2,.2,(2,len(a))); u=c['lo'][0]+(gx+a+j[0]-PAD-.5)*c['s']; v=c['hi'][1]-(gy+b+j[1]-PAD-.5)*c['s']; B.append((u[:,None]*c['e']+v[:,None]*c['f']+c['h']*c['n'],np.tile(c['n'],(len(u),1)))); X.append(c); z+=len(u)
            if z>4e6: flush(); z=0
        flush(); print(nm,len(L),f'{time.time()-t0:.0f}s',flush=True)
    m=im[wt>0].mean(0); im[wt==0]=m; im=np.clip(im,0,1); srgb=np.where(im<=.0031308,im*12.92,1.055*im**(1/2.4)-.055); I8=Image.fromarray((srgb*255+.5).astype(np.uint8)); I8.save(OUT+'paint.webp',quality=86,method=5); I8.resize((W//2,HH//2),Image.BOX).save(OUT+'paint_s.webp',quality=86,method=5); print('mean',m.round(3),'paint.webp',os.path.getsize(OUT+'paint.webp')/1e6,'MB')
    for nm in names['places']:
        for lv in('mid','far'):
            sc,P,A,I=S[nm]; h,p,a,i=load(f'{C}{nm}.{lv}.raw'); L=[c for c in J if c['nm']==nm and c['lv']==lv]; rest=np.setdiff1d(np.nonzero(np.isin(a[i[:,0],9].astype(int),fam))[0],np.concatenate([c['t'] for c in L]))      # small pieces: the mean tone of what the full model shows there
            q=p[i[rest]]; n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]; ct=q.mean(1); col=np.zeros((len(rest),3)); k=np.zeros(len(rest))
            for w in((1,1,1),(4,1,1),(1,4,1),(1,1,4),(2,2,.3),(.3,2,2),(2,.3,2)): w=np.array(w)/sum(w); O=(q*w[:,None]).sum(1); g,cc,_=shoot(sc,A,I,P,O+n*.16,-n,.6); col[g]+=cc[g]; k+=g
            white=ALB[fam[0]]; col=np.where(k[:,None]>0,col/np.maximum(k,1)[:,None],white*.9); key=np.unique(np.round(np.c_[ct/2.5,n*2]).astype(int),axis=0,return_inverse=True)[1].reshape(-1); ar=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)+1e-6; K=np.stack([np.bincount(key,col[:,j]*ar)/np.bincount(key,ar) for j in range(3)],1)[key]; open(f'{C}{nm}.{lv}.tone','wb').write(np.uint32(len(rest)).tobytes()+rest.astype(np.uint32).tobytes()+(K/white/2).astype(np.float32).tobytes())
            t=np.concatenate([c['t'] for c in L]).astype(np.uint32); uv=np.concatenate([np.stack([(c['x']+PAD+.5+(c['u']-c['lo'][0])/c['s'])/W,(c['y']+PAD+.5+(c['hi'][1]-c['v'])/c['s'])/HH],-1).reshape(-1,6) for c in L]).astype(np.float32); open(f'{C}{nm}.{lv}.uv','wb').write(np.uint32(len(t)).tobytes()+t.tobytes()+uv.tobytes())
main()
