"""python3 tools/florence/make.py <name|all> [near] [far] [cine]  : builds landmark GLBs and data/florence/landmarks/index.json"""
from lib import *
import importlib,time,patina
import registry
MAN=OUT+'/index.json'
def make(name,lods):
    r=registry.R[name]; man=json.load(open(MAN)) if os.path.exists(MAN) else {}
    e=man.get(name,{}); x,n=r['at']; e.update(origin=[round(x,3),r.get('y',50.0),round(-n,3)],replaces=r.get('replaces',[]),clear=r.get('clear',[]),radius=r.get('radius',60),near=r.get('near',500),hero=bool(r.get('hero')),samples=r.get('samples',[])); e.setdefault('files',{}); e.setdefault('tris',{}); e.setdefault('bytes',{})
    if r.get('water'): e['water']=True
    if r.get('age'): e['age']=r['age']
    if r.get('abs'): e['abs']=True      # heights in the model are above sea level already
    for l in lods:
        t0=time.time(); lod={'near':0,'far':1,'cine':-1}[l]; m=Mesh(lod); m.bk=r.get('bk',1.6); m.wear=r.get('wear',0.); m.sparse=r.get('sparse',1.) if l=='near' else 1.; mod=importlib.import_module(r['mod'])
        with m.push(RY(np.radians(r.get('rot',0)))): m.place=m.M.copy(); getattr(mod,r.get('fn','build'))(m)
        D=merged(m)
        if getattr(m,'yat',None) is not None: e['origin'][1]=m.yat      # the builder has measured the ground itself
        for k in D: 
            if k!='stone__rec' and not k.endswith('__fig'): D[k]=subdivide(D[k],{0:r.get('sub',3.4),1:14,-1:r.get('csub',1.3)}[lod])
        bake(D,{0:40,1:32,-1:56}[lod],ground=r.get('ground',0.0),fine={0:r.get('fine',(.5,.16)),1:(2.2,.16),-1:(.3,.12)}[lod]); weather(D,1.0); (patina.patina(m,D) if r.get('patina') else None); wetband(D) if r.get('water') and lod<1 and not r['fn'].startswith('weir') else None; R=D.pop('stone__rec',None)
        for k in D:
            if lod==1 and k.startswith('tile_flat'): D[k]=tuple(D[k][:5])+(np.maximum(D[k][5],.88),)+tuple(D[k][6:])       # the great facets of a dome end under its ribs: their corners must not darken the whole face
            if k.endswith('__fig'): D[k]=tuple(D[k][:5])+(np.maximum(D[k][5],.45),)       # thin leaves and deep folds: no black
        import lib; lib.TIGHT.update(dict(p=15,n=8,c=4,uv=200) if lod>=0 else dict(p=16,n=10,c=1,uv=1000))
        sub='cine/' if l=='cine' else ''; fn=f'{sub}{name}{"" if l!="far" else "_far"}.glb'; os.makedirs(OUT+'/'+sub,exist_ok=True)
        if R is not None and l=='cine': e['stones']=write_stones(OUT+'/'+sub+name+'.stones',m.recs,R,m.wears,m.runs); print('   stones',e['stones'],round(os.path.getsize(OUT+'/'+sub+name+'.stones')/1e6,2),'MB')
        if l=='cine': e['planes']=len(m.planes); json.dump(m.planes,open(OUT+'/'+sub+name+'.roofs.json','w'),separators=(',',':'))
        nt=write_glb(OUT+'/'+fn,[(name,D)],dict(origin=e['origin'],replaces=e['replaces'],lod=lod)); b=os.path.getsize(OUT+'/'+fn)
        e['files'][l]=fn; e['tris'][l]=nt; e['bytes'][l]=b; P=np.vstack([a[0] for a in D.values()]); e['box']=[[round(float(v),1) for v in P.min(0)],[round(float(v),1) for v in P.max(0)]]
        print(f'{name:18s} {l:5s} {nt:9d} tris {b/1e6:6.2f} MB  {time.time()-t0:5.1f}s  top {P[:,1].max():.1f}',flush=True)
    man=json.load(open(MAN)) if os.path.exists(MAN) else {}
    if 'cine' in lods and e.get('stones'): import stones_clear; g,c,e['stones'],_=stones_clear.clear(name); print('   stones taken out of doors and windows',g,'cut',c)
    man[name]=e; json.dump(man,open(MAN+'.tmp','w'),indent=0,default=float); os.replace(MAN+'.tmp',MAN)
if __name__=='__main__':
    names=[a for a in sys.argv[1:] if a not in('near','far','cine')]; lods=[a for a in sys.argv[1:] if a in('near','far','cine')] or ['near','far']
    if names in(['all'],[]): names=list(registry.R)
    for n in names: make(n,lods)
