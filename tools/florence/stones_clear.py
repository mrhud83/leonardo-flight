"""python3 tools/florence/stones_clear.py [--dry] [names...]: no stone of a film model may stand in a door or a window. A wall that is laid without an opening, with the window or the door set on its face
or close behind it, had its stones running through the glass and the leaves. Here every stone record is held against the openings of the finished model and cut back to their edge, or taken out. make.py calls it after each film model."""
import sys,os,json,gzip,struct,subprocess,tempfile
import numpy as np, shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
LM=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../data/florence/landmarks/'); HERE=os.path.dirname(os.path.abspath(__file__))
ON=('glass','wood_dark','wood_door','interior'); BEHIND=('glass',)      # on the face: any of these; up to half a metre behind the face: glass only, for dark sheets behind a wall are often larger than the hole
SD=np.dtype([('f','<u2'),('st','u1'),('mt','u1'),('o','<u4'),('n','<u4'),('z','<f4'),('p','<f4'),('sd','<u4'),('c','u1',4),('x','<u4')])
def load(f):
    b=gzip.decompress(open(f,'rb').read()); h,nf,ns,no=struct.unpack('<IIII',b[4:20]); a=20+h; F=np.frombuffer(b,'<f4',nf*12,a).reshape(nf,3,4); a+=nf*48; S=np.frombuffer(b,SD,ns,a); a+=ns*SD.itemsize; return b[20:20+h],F,S,np.frombuffer(b,'<f4',no*2,a).reshape(-1,2),b[a+no*8:]
def clear(name,dry=False):
    f=LM+f'cine/{name}.stones'; hd,F,S,P,tail=load(f); t=tempfile.mktemp(); subprocess.run(['node',HERE+'/glb_dump.mjs',LM+f'cine/{name}.glb',t],check=True); J=json.load(open(t+'.json')); B=open(t+'.bin','rb').read(); os.remove(t+'.json'); os.remove(t+'.bin'); T=[]; G=[]
    for q in J:
        if not q['m'].startswith(ON): continue
        v=np.frombuffer(B,'<f4',q['p'][1],q['p'][0]).reshape(-1,3); i=np.frombuffer(B,'<u4',q['i'][1],q['i'][0]).reshape(-1,3); T.append(v[i].astype(float)); G.append(np.full(len(i),q['m'].startswith(BEHIND)))
    if not T: return 0,0,len(S),[]
    T=np.concatenate(T); G=np.concatenate(G); cen=T.mean(1); nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(nr,axis=1); ok=ar>1e-5; T,G,cen,nr=T[ok],G[ok],cen[ok],nr[ok]/ar[ok][:,None]; out={}; where=[]
    for fi in range(len(F)):
        M=F[fi].astype(float); ix=np.nonzero(S['f']==fi)[0]
        if not len(ix): continue
        n=np.cross(M[:,0],M[:,1]); n/=np.linalg.norm(n); k=np.abs(nr@n)>.97      # glass and leaves parallel to the wall, whichever way their face is wound
        if not k.any(): continue
        I=np.linalg.inv(M[:,:3]); L=(T[k]-M[:,3])@I.T; zc=L[:,:,2].mean(1); gl=G[k]; z0=S['z'][ix]; zt=z0+S['p'][ix]
        k2=(zc<zt.max()+.03)&(zc>z0.min()-.55); L,zc,gl=L[k2],zc[k2],gl[k2]
        if not len(L): continue
        tr=[Polygon(t[:,:2]) for t in L]; g2=np.array([x.is_valid and x.area>1e-5 for x in tr]); tr=[x if y else Polygon() for x,y in zip(tr,g2)]; tree=shapely.STRtree(tr)
        for s,zz,zf in zip(ix,z0,zt):
            g=Polygon(P[S['o'][s]:S['o'][s]+S['n'][s]])
            if not g.is_valid: g=g.buffer(0)
            h=tree.query(g,predicate='intersects'); h=h[(zc[h]<zf+.02)&((zc[h]>zz-.012)|gl[h]&(zc[h]>zz-.5))]
            if not len(h): continue
            U=unary_union([tr[a] for a in h]).buffer(.006).buffer(-.012); q=g.intersection(U).area
            if q<.06*g.area or q<.0015: continue
            r=g.difference(U.buffer(.01)); r=[x for x in getattr(r,'geoms',[r]) if x.geom_type=='Polygon' and x.area>.006]; r=max(r,key=lambda x:x.area) if r else None
            if r is not None and (r.area<.22*g.area or len(r.interiors) or min(r.bounds[2]-r.bounds[0],r.bounds[3]-r.bounds[1])<.05): r=None
            out[s]=r; where.append((M[:,:3]@np.array([*g.centroid.coords[0],zf])+M[:,3]))
    cut=sum(v is not None for v in out.values()); gone=len(out)-cut
    if out and not dry:
        R=[];pts=[];o=0
        for s in range(len(S)):
            if s in out and out[s] is None: continue
            p=P[S['o'][s]:S['o'][s]+S['n'][s]] if s not in out else np.array(shapely.geometry.polygon.orient(out[s].simplify(.002)).exterior.coords)[:-1].astype('<f4'); x=S[s:s+1].copy(); x['o']=o; x['n']=len(p); o+=len(p); R.append(x); pts.append(np.asarray(p,'<f4'))
        R=np.concatenate(R); open(f,'wb').write(gzip.compress(b'STN1'+struct.pack('<IIII',len(hd),len(F),len(R),o)+hd+F.astype('<f4').tobytes()+R.tobytes()+b''.join(x.tobytes() for x in pts)+tail,9)); return gone,cut,len(R),where
    return gone,cut,len(S)-gone,where
if __name__=='__main__':
    dry='--dry' in sys.argv; A=[a for a in sys.argv[1:] if a[0]!='-'] or sorted(x[:-7] for x in os.listdir(LM+'cine') if x.endswith('.stones')); man=json.load(open(LM+'index.json')); new={}
    for n in A:
        g,c,left,w=clear(n,dry); new[n]=left; print(f'{n:20s} taken out {g:6d}  cut {c:6d}  left {left}',('round '+' '.join(str(np.round(x,1).tolist()) for x in np.array(w)[np.linspace(0,len(w)-1,min(3,len(w))).astype(int)])) if len(w) else '',flush=True)
    if not dry:
        man=json.load(open(LM+'index.json'))
        for n,v in new.items(): man[n]['stones']=v
        json.dump(man,open(LM+'index.json.tmp','w'),indent=0); os.replace(LM+'index.json.tmp',LM+'index.json')
