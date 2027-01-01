"""Named statues that stood in the open in April 1505, carved from a posed anatomical body (MakeHuman, CC0) with real cloth hung on it.
python3 statues.py [names...] -> /home/user/data/florence/statues/<name>.npz ; statue_in(m,name,...) in this file puts one into a landmark mesh.
Units: metres of a man 1.8 high, feet at y = 0, face +z; his left is +x (the viewer's right)."""
from drape import *
OUT='/home/user/data/florence/statues/'; STONE,GOLD,DARK=0,1,2
def grown(V,head=1.0,hand=1.0):
    """bigger head and hands, as sculptors made them for figures seen from below"""
    J=joints(V); V=V.copy(); c=J['head____head']; V+=((V-c)*(head-1))*np.clip(wHEAD*1.3-.3,0,1)[:,None]
    for sd,sg in(('L',1),('R',-1)): c=J[f'wrist.{sd}____head']; w=wHAND*(BV[:,0]*sg>0); V+=((V-c)*(hand-1))*w[:,None]
    return V
class Statue(Person):
    def __init__(s,name,seed=0,head=1.06,hand=1.06,**sh):
        sh.setdefault('height',1.80)
        s.hgt=sh['height']; super().__init__(name,seed,**sh); s.V0=grown(s.V0,head,hand)
    def body(s,mask=None,sub=2,k=STONE):
        q=BO if mask is None else BO[mask[BO].all(1)]; m=Mesh2(s.X,q).compact(); V,Q=m.V,m.Q
        for _ in range(sub): V,Q,_=subdiv(V,Q)
        s.add(V,Q,1.,k); 
        for e in('l','r'): m=Mesh2(s.X,quads(f'helper-{e}-eye')).compact(); V,Q,_=subdiv(m.V,m.Q); s.add(V,Q,.9,k)
    def bare(s,arms=.14): 
        """head, neck, hands and feet"""
        elb=s.J0['lowerarm01.L____head']; wr=s.J0['wrist.L____head']; sg=np.where(s.V0[:,0]>0,1.,-1.); al=(s.V0*np.c_[sg,np.ones(NV),np.ones(NV)]-elb)@(wr-elb)/((wr-elb)@(wr-elb))
        s.body((wHEAD>.4)|((s.V0[:,1]>s.J0['neck01____head'][1]-.06)&(wARM<.3))|(wHAND>.25)|((wARM>.3)&(al>1-arms))|(((wFOOT+wLEG)>.5)&(s.V0[:,1]<.30)))
    def locks(s,n=300,length=.07,r=.0105,curl=1.0,beard=0.,top=True,seed=0,long=0.,fringe=.0,tonsure=False,moust=True):
        """hair and beard cut as separate locks: each a tapered curl that follows the skull"""
        rng=np.random.default_rng(seed+5); jh=s.J0['head____head']; ey=s.J0['eye.L____head']; b=np.unique(BO[(wHEAD[BO]>.93).all(1)]); P0=s.V0[b]; N=normals(s.X,s.bodyF); H=s.frame('head'); hx=s.j('head'); e=((s.j('eye.L')+s.j('eye.R'))/2-hx)@H; F=BO[np.isin(BO,b).all(1)]
        def grow(pts,nr,L,w,dirf,cu,kk=11):
            m=len(pts); x=pts.copy(); d=dirf(pts,0.); T=np.zeros((m,kk,3)); T[:,0]=x-nr*.004; ph=rng.uniform(0,6.28,m); sg=rng.choice([-1,1],m)
            for i in range(1,kk):
                t=i/(kk-1); g=dirf(x,t); d=d*.5+g*.5; d/=np.linalg.norm(d,axis=1,keepdims=True); side=np.cross(d,nr); side/=np.maximum(np.linalg.norm(side,axis=1,keepdims=True),1e-6); a=ph+sg*t*5.5*cu; st=(d+side*(np.sin(a)*.95*cu)[:,None]+nr*(np.cos(a)*.35*cu)[:,None]); st/=np.linalg.norm(st,axis=1,keepdims=True); x=x+st*(L/(kk-1))[:,None]; x=s.field.push(x,.0055+.010*rng.random(m)*t,4); T[:,i]=x
            u=np.linspace(0,1,kk); pr=np.interp(u,[0,.12,.55,.9,1],[.55,1.,1.,.55,.18])
            for q in range(m): c=.80+.25*rng.random(); s.tube(T[q],w[q]*pr,c,STONE,7,flat=.72)
        def pick(m,k):
            f=F[m[F].all(1)]; a,bb,cc=s.X[f[:,0]],s.X[f[:,1]],s.X[f[:,2]]; ar=np.linalg.norm(np.cross(bb-a,cc-a),axis=1); i=rng.choice(len(f),k,p=ar/ar.sum()); u,v=rng.random((2,k)); q=u+v>1; u[q]=1-u[q]; v[q]=1-v[q]; return a[i]+(bb[i]-a[i])*u[:,None]+(cc[i]-a[i])*v[:,None],N[f[i,0]]
        full=np.zeros(NV); fs=max(1.,1.62/s.hgt); full[b]=s.scalp((P0-jh)*fs+jh,jh,(ey-jh)*fs+jh); up,fw,rt=H[:,1],H[:,2],H[:,0]
        if top:
            m=full>.5
            if tonsure: crown=s.V0[b][np.argmax(P0[:,1])]; m&=np.linalg.norm((s.V0-crown)*[1,.7,1],axis=1)>.062
            p,nr=pick(m,n); lc=(p-hx)@H; cr=hx+up*(lc[:,1].max())-fw*.05
            def dirf(x,t):
                l=(x-hx)@H; o=(x-cr); o/=np.maximum(np.linalg.norm(o,axis=1,keepdims=True),.02); fr=np.clip((l[:,2]-e[2]+.07)/.05,0,1)[:,None]; sd=np.sign(l[:,:1]+.006)*rt
                return o*(1-fr)+fr*(sd*.9+up*(.35 if fringe<=0 else -.3)-fw*.55+fw*fringe)+np.array([0,-1.,0])*(.25+.9*min(1,long*6))*(.4+t)
            L=np.maximum(length*rng.uniform(.75,1.3,n),long*rng.uniform(.8,1.1,n)*(lc[:,1]<lc[:,1].max()-.055)); grow(p,nr,L,r*rng.uniform(.75,1.35,n),dirf,curl)
        if beard>0:
            y0,x0,z0=s.V0[:,1],np.abs(s.V0[:,0]),s.V0[:,2]; mouth=np.linalg.norm(target('mouth/mouth-lowerlip-volume-incr'),axis=1)+np.linalg.norm(target('mouth/mouth-upperlip-volume-incr'),axis=1); lip=mouth>.35*mouth.max(); my=s.V0[lip][:,1].mean(); isf=np.zeros(NV,bool); isf[b]=True
            jaw=isf&~lip&(z0>jh[2]-.005)&(((y0<my-.013)&(y0>my-.085))|((y0<ey[1]-.02)&(y0>my-.05)&(x0>.043)&(z0<ey[2]-.035))|((y0>my+.008)&(y0<my+.024)&(x0<.030)&moust))
            p,nr=pick(jaw,int(130+260*min(1,beard*5))); l=(p-hx)@H; 
            def dirb(x,t): l=(x-hx)@H; return np.array([0,-1.,0])*.9+fw*.30*(1-t)-rt*(l[:,:1]*4.0)*t+nrm*.25
            nrm=nr; chin=np.clip((e[1]-.055-l[:,1])/.05,0,1); grow(p,nr,(.025+beard*chin)*rng.uniform(.75,1.2,len(p)),r*.8*rng.uniform(.7,1.2,len(p)),dirb,curl*.8)
    def himation(s,side=1,hip=.93,hem=.35,up=.0,full=1.8,pleats=17,flare=.05,seed=0,roll=True):
        """the cloak of the ancients: wound about the hips, its gathered edge led over one shoulder (side 1 his left)"""
        n=int(pleats*12)//2*2; root=s.j('spine05'); cen=np.array([root[0],root[2]]); th=np.linspace(-pi,pi,n,endpoint=False); rng=np.random.default_rng(seed); dz=.015; nv=int((hip-hem)/dz); Rm=np.zeros(n); ph=np.r_[0,np.cumsum(rng.uniform(.5,1.5,pleats))]; ph=ph/ph[-1]*2*pi-pi; pl=np.interp(th,ph,np.arange(pleats+1)); amp=np.interp(th,ph,np.r_[rng.choice([.25,.6,1.1,1.9],pleats,p=[.25,.3,.3,.15]),1.]); amp[-1]=amp[0]; tl=.10*np.sin(th)*side+.02*np.cos(th); G=[]
        for i in range(nv+1):
            t=i/nv; y=hip+(hem-hip)*t; _,R,_=s.outline(y,n,cen=cen,band=.04); Rm=np.maximum(Rm,R); a=(.4+.6*min(1,t*3))*(full-1)**.5*2.0*(Rm.mean()/pleats)*amp; r=Rm+.02+flare*t+a*(1+np.cos(2*pi*pl))*.5; G.append(np.c_[cen[0]+np.sin(th)*r,y+tl*(1-t*.2)+.09*t*np.cos(th-side*1.1),cen[1]+np.cos(th)*r])
        V=np.vstack(G); I=np.arange(len(V)).reshape(nv+1,n); J=np.roll(I,-1,1); Q=np.stack([I[:-1],I[1:],J[1:],J[:-1]],-1).reshape(-1,4); hold=np.zeros(len(V),bool); hold[:n]=True; V=s.field.push(V,.012,20); V=drape(V,Q,s.field,hold,gap=.010,steps=300,iters=16,self=.009,bend=.05,mu=.6); top=V[:n].copy(); V,Q,_=subdiv(V,Q,True); V=s.field.push(V,.010,5); s.add(V,Q,1.,STONE,True)
        # the gathered edge: several thick folds laid side by side, from the far hip over the breast and shoulder and down the back
        s.refield(); sh=s.j('upperarm01.L' if side>0 else 'upperarm01.R')*[.62,1,1]+[cen[0]*.38,.045,0]; f0=top[int(np.argmin(np.abs(((th+side*.9+pi)%(2*pi))-pi)))]; bk=top[int(np.argmin(np.abs(((th-side*2.5+pi)%(2*pi))-pi)))]; dirw=np.array([side*.8,.55,0]); dirw/=np.linalg.norm(dirw); K=30; W=np.linspace(-.5,.5,34); wid=np.interp(np.linspace(0,1,K),[0,.35,.55,1],[.20,.16,.13,.22]); path=[]
        for i,t in enumerate(np.linspace(0,1,K)):
            if t<.52: u=t/.52; q=f0*(1-u)+sh*u+np.array([0,.0,.17*np.sin(u*pi)])
            else: u=(t-.52)/.48; q=sh*(1-u)+(bk+[0,.05,0])*u+np.array([0,.0,-.12*np.sin(u*pi)])
            path.append(q)
        path=np.array(path); T=np.gradient(path,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); out=path-np.array([cen[0],0,cen[1]]); out[:,1]*=0; out[:,1]+=.25*np.exp(-((np.linspace(0,1,K)-.52)/.12)**2); out/=np.linalg.norm(out,axis=1,keepdims=True); X=np.cross(T,out); X/=np.linalg.norm(X,axis=1,keepdims=True); G=[]
        for i in range(K):
            row=path[i]+np.outer(W*wid[i]*1.0,X[i]); row=s.field.push(row,.010,20); ph_=2*pi*(W+.5)*4.5+1.2*np.sin(i*.25+seed); row=row+out[i]*(.016*(1+np.sin(ph_))*(1-(2*np.abs(W))**6))[:,None]; G.append(row)
        G=np.array(G); p=s.sheet(G,1.,STONE); V,Q,_=subdiv(p['V'],p['Q']); s.parts.pop(); s.add(V,Q,1.,STONE,True)
    def base(s,w=.33,h=.09,oval=False): 
        a=np.linspace(-pi,pi,40,endpoint=False); q=np.abs(np.cos(a))**2.6+np.abs(np.sin(a))**2.6; R=w*q**(-1/2.6); rn=np.random.default_rng(3); G=[np.c_[np.sin(a)*R*k,np.full(40,y),np.cos(a)*R*k*.86+.03] for k,y in((1,-h),(1,-.012),(.985,.0),(0.001,.002))]; s.sheet(np.array(G),1.,STONE,wrap=True)
    def save(s,cine=60000,near=5000):
        """parts of one material joined and thinned (quadric collapse, Blender)"""
        import bpy; r={}
        for k in sorted({p['k'] for p in s.parts}):
            V=[];F=[];C=[];o=0
            for p in s.parts:
                if p['k']==k: V.append(p['V']); F.append(p['F']+o); C.append(p['c'][:,0]); o+=len(p['V'])
            V=np.vstack(V);F=np.vstack(F);C=np.concatenate(C); F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
            if 'all' not in r: r['all']=sum(len(p['F']) for p in s.parts)
            me=bpy.data.meshes.new('a'); me.from_pydata(V.tolist(),[],F.tolist()); at=me.attributes.new('c','FLOAT','POINT'); at.data.foreach_set('value',C.astype(np.float32)); ob=bpy.data.objects.new('a',me); bpy.context.collection.objects.link(ob)
            for lv,budget in(('c',cine),('n',near)):
                ob.modifiers.clear(); md=ob.modifiers.new('d','DECIMATE'); md.ratio=min(1,budget/r['all']); dg=bpy.context.evaluated_depsgraph_get(); e=ob.evaluated_get(dg); m2=e.to_mesh(); m2.calc_loop_triangles(); v=np.zeros(len(m2.vertices)*3,np.float32); m2.vertices.foreach_get('co',v); f=np.zeros(len(m2.loop_triangles)*3,np.int32); m2.loop_triangles.foreach_get('vertices',f); c=np.ones(len(m2.vertices),np.float32); m2.attributes['c'].data.foreach_get('value',c); r[f'{lv}V{k}']=v.reshape(-1,3); r[f'{lv}F{k}']=f.reshape(-1,3); r[f'{lv}C{k}']=c; e.to_mesh_clear()
            bpy.data.objects.remove(ob)
        np.savez_compressed(OUT+s.name+'.npz',**r); return {k:len(v) for k,v in r.items() if 'F' in k}
    def show(s,fn=None,**k): look([(p['V'],p['F'],(p['c']*([.80,.77,.70] if p['k']==0 else [.8,.55,.15])) ) for p in s.parts],fn or OUT+s.name+'.png',**k)
def tube_(s,P,r,k=STONE,n=8,**q): return s.tube(P,r,1.,k,n,**q)
# ------------------------------------------------------------------------------------------------ the David
def david():
    s=Statue('david',1,head=1.10,hand=1.17,muscle=('max',1.0),weight=('min',.10),face={'head/head-rectangular':.3,'eyebrows/eyebrows-trans-down':.5,'chin/chin-prominent-incr':.4,'nose/nose-scale-vert-incr':0} if os.path.exists(MH+'targets/nose/nose-scale-vert-incr.target') else {'head/head-rectangular':.3,'eyebrows/eyebrows-trans-down':.5,'chin/chin-prominent-incr':.4})
    s.stand(P(root='z6 y-3',spine05='z-4',spine03='z-6 x1',spine01='z-4 x-2',neck01='y26 x-2',head='y36 z-5 x-3',upperleg01_R='d:.085,-1,.02 t:-12',upperleg01_L='d:.17,-1,.26 t:26',lowerleg01_L='d:.14,-1,-.16',foot_L='y14',lowerleg01_R='d:.0,-1,-.03',foot_R='y-6',upperarm01_R='d:.24,-1,-.08',lowerarm01_R='d:.10,-1,.15 t:-30',wrist_R='d:-.30,-1,.16 t:-15',upperarm01_L='d:.50,-1,.10',lowerarm01_L='d:-.20,1,.36 t:-70',wrist_L='d:-.55,.55,-.45',clavicle_R='z-6',clavicle_L='z6',fist='L')|{f'finger{i}-{k}.R':f'Z-{[20+3*i,40,20][k-1]}' for i in(2,3,4,5) for k in(1,2,3)}|{'finger1-2.R':'Z-16','finger1-1.L':'d:.0,.95,.0','finger1-2.L':'d:-.35,.85,.08','finger1-3.L':'d:-.6,.65,.1','finger5-1.L':'Z-66','finger2-1.L':'Z-62'})
    s.body(sub=2); s.locks(560,.066,.0135,curl=1.6,seed=2,fringe=.30)
    # tree stump behind the right leg, gilded; the leather sling, gilded, from the left hand over the back to the right hand
    a=s.j('foot.R'); kn=s.j('lowerleg01.R'); hp=s.j('upperleg01.R'); q=[a+[-.04,-.10,-.10],a+[-.05,.10,-.115],kn*[1,.72,1]+[-.045,.0,-.115],kn+[-.035,-.02,-.10],(kn+hp)/2+[-.05,-.04,-.11]]; t=np.linspace(0,4,40); q=np.array([[np.interp(x,range(5),[p[i] for p in q]) for i in range(3)] for x in t]); p=tube_(s,q,np.interp(t,[0,.4,2,3.4,4],[.120,.085,.070,.066,.030]),GOLD,28); V=p['V']; V[:,1]=np.maximum(V[:,1],-.01); c=np.arctan2(V[:,0]-a[0],V[:,2]-a[2]); p['V']=V+normals(V,p['F'])*(.010*np.sin(c*7+V[:,1]*9)+.006*fbm(V,9,2)+.02*np.exp(-((V[:,1]-.28)/.035)**2)*np.clip(np.sin(c),0,1))[:,None]
    hl=s.j('finger2-1.L'); hr=s.j('finger2-1.R'); sl=s.j('upperarm01.L'); w=s.j('spine03'); g=[hl+[0,.01,.0],sl+[-.02,.075,.0],sl+[-.06,.03,-.10],w+[.06,.12,-.16],w+[-.08,-.06,-.17],hp+[-.10,.12,-.13],hr+[.0,.10,-.03],hr+[0,.0,.0],hr+[.0,-.06,.01]]; t=np.linspace(0,8,70); g=np.array([[np.interp(x,range(9),[p[i] for p in g]) for i in range(3)] for x in t]); 
    for _ in range(4): g[1:-1]=(g[:-2]+2*g[1:-1]+g[2:])/4
    m=(t>1)&(t<6.4); g[m]=s.field.push(g[m],.006,20); tube_(s,g,.017,GOLD,8,flat=.4)
    # garland: brass wire with twenty-eight copper leaves, gilt, round the hips
    c=s.j('root'); y=c[1]-.005; n=120; th,R,cen=s.outline(y,n,band=.03,cen=np.array([c[0],c[2]])); ring=np.c_[cen[0]+np.sin(th)*(R+.012),y+.03*np.sin(th)-.035*np.cos(th),cen[1]+np.cos(th)*(R+.012)]; tube_(s,np.vstack([ring,ring[:1]]),.004,GOLD,6,cap=False); rng=np.random.default_rng(4); A=np.r_[np.linspace(-.50,.50,11),np.linspace(.68,2*pi-.68,17)]
    for i,a in enumerate(A):
        a=(a+pi)%(2*pi)-pi; o=np.array([np.interp(a,th,ring[:,k]) for k in range(3)]); d=np.array([np.sin(a),0,np.cos(a)]); sd=np.array([np.cos(a),0,-np.sin(a)]); L=(.105 if abs(a)<.55 else .070)*rng.uniform(.88,1.12); tw=rng.uniform(-.35,.35); u=np.linspace(0,1,9); v=np.linspace(-1,1,9); dn=np.array([0,-1,0])*np.cos(tw)+sd*np.sin(tw); acr=np.cross(d,dn); G=[]
        for q in u: wd=L*.40*(np.sin(pi*min(1,q*1.02))**.7)*(1+.28*np.cos(q*21)); G.append([o+d*(.006+.020*np.sin(q*2.2)+.010*(i%2)-.010*abs(x)+.004*np.cos(q*40)*abs(x))+dn*L*q+acr*wd*x for x in v])
        p=s.sheet(np.array(G),1.,GOLD); 
    s.base(.34,.10); return s

# ------------------------------------------------------------------------------------------------ robed figures
CP=dict(root='z3',spine03='z-4',upperleg01_R='d:.09,-1,.02 t:-8',upperleg01_L='d:.14,-1,.26 t:18',lowerleg01_L='d:.06,-1,-.16',lowerleg01_R='d:.0,-1,-.03',foot_L='y8')      # weight on his right leg
CM=dict(root='z-3',spine03='z4',upperleg01_L='d:.09,-1,.02 t:-8',upperleg01_R='d:.14,-1,.26 t:18',lowerleg01_R='d:.06,-1,-.16',lowerleg01_L='d:.0,-1,-.03',foot_R='y8')     # and on his left
SIT_=dict(upperleg01_R='d:.22,-.10,1 t:-6',upperleg01_L='d:.26,-.16,1 t:6',lowerleg01_R='d:-.02,-1,-.06',lowerleg01_L='d:.06,-1,.18')
arm=lambda sd,u,l,w=None,t=0,tw=0: {f'upperarm01_{sd}':f'd:{u}',f'lowerarm01_{sd}':f'd:{l} t:{t}'}|({f'wrist_{sd}':f'd:{w} t:{tw}'} if w else {})
HOLD=lambda sd: arm(sd,'.20,-1,.10','-.45,.25,1','-.5,.2,.8',30)              # forearm across the body, carrying a book
HANG=lambda sd: arm(sd,'.20,-1,-.05','.04,-1,.22','-.05,-1,.1',-20)
BREAST=lambda sd: arm(sd,'.34,-1,.12','-.85,.75,.62','-1,.35,.1',30)          # hand on the breast
SPEAK=lambda sd: arm(sd,'.34,-1,.16','.20,.95,.75','.05,1,.25',70)            # raised in speech or blessing
UP_=lambda sd: arm(sd,'.75,.15,.35','.05,1,.30','-.15,1,.2',60)
CHIN=lambda sd: arm(sd,'.12,-1,.40','-.35,1,.30','-.35,.8,-.1',40)
class Saint(Statue):
    def robe(s,hem=.05,pleats=20,full=1.7,belt=True,sleeve=1.12,y=.02,sit=False,seed=0):
        s.coat(1.,low=s.J0['spine04____head'][1]+.02,ease=1.03,sleeve=sleeve,off=.012,kind=STONE,steps=160,cuff=.90); w=s.j('spine04')[1]+y; s.parts[-1]['V'][:]=s.parts[-1]['V']
        s.refield(); s.skirt(1.,w+.012,hem,full=full,pleats=pleats,flare=.05 if not sit else .02,kind=STONE,steps=300 if not sit else 420,seed=seed,topgap=.022,floor=None) if False else s.skirt(1.,w+.012,hem if not sit else max(hem,w-.95),full=full,pleats=pleats,flare=.05 if not sit else .03,kind=STONE,steps=300 if not sit else 460,seed=seed,topgap=.022)
        if belt: s.belt(w+.004,1.,w=.03,kind=STONE,knot=False)
        s.refield()
    def cloak(s,R=1.05,**k): s.refield(); s.mantle(1.,R=R,kind=STONE,**k)
    def at(s,sd,out=.0): h=s.j('finger3-1.'+sd); w=s.j('wrist.'+sd); return (h+w)/2+out*(h-w)/np.linalg.norm(h-w)
    def book(s,sd='L',size=(.16,.22,.045),lean=0,open_=False,off=(0,.04,.02),k=STONE):
        c=s.at(sd)+np.array(off); H=rot((0,1,0),20 if sd=='R' else -20)@rot((1,0,0),lean); w,h,d=size
        for q in ((-1,1) if open_ else (0,)):
            R=H@rot((0,1,0),q*18) if open_ else H; cc=c+R@[q*w*.52,0,0]; X,Y=np.meshgrid(np.linspace(-1,1,7),np.linspace(-1,1,7)); 
            for z,e in((d/2,1),(-d/2,-1)): G=np.stack([X*w/2,Y*h/2,np.full_like(X,z)+(.010*np.cos(X*1.5)*e if open_ else 0)],-1); p=s.sheet(G@R.T+cc,1.,k); p['F']=p['F'][:,::-1] if e<0 else p['F']
            a=np.array([(-1,-1),(1,-1),(1,1),(-1,1)]); G=np.array([[(x*w/2*i,y*h/2*i,z) for x,y in np.r_[a,a[:1]]] for z,i in((-d/2,1),(-d/2+.006,1),(-d/2+.007,.95),(d/2-.007,.95),(d/2-.006,1),(d/2,1))]); s.sheet(G@R.T+cc,1.,k)
    def scroll(s,sd='L',L=.5,w=.075,seed=0,k=STONE):
        c=s.at(sd); t=np.linspace(0,1,30); x=np.linspace(-1,1,7); G=np.array([[c+[xx*w*.5+.03*np.sin(q*5+seed),.05-q*L,.035+.035*np.sin(q*6+seed)+.012*xx*xx] for xx in x] for q in t]); s.sheet(G,1.,k); s.tube([c+[-w*.55,.06,.03],c+[w*.55,.06,.03]],.018,1.,k,12); s.tube([G[-1,0]+[-.004,0,0],G[-1,-1]+[.004,0,0]],.016,1.,k,12)
    def staff(s,sd,r=.013,top=2.05,k=STONE,crook=False,cross=False,foot=.0):
        c=s.at(sd)+[0,0,.02]; b=np.array([c[0]*1.10,foot,c[2]+.02]); t=c+(c-b)*(top-c[1])/(c[1]-b[1]); P_=[b,c,t]
        if crook: a=np.linspace(-.5*pi+pi*.5,2.6*pi,34); q=.085*(1-.62*np.linspace(0,1,34)); P_+=list(t+np.c_[-.085+q*np.cos(a),q*np.sin(a)+.0,np.zeros(34)])
        s.tube(P_,r,1.,k,9); 
        if crook: s.tube([t+[0,-.05,0],t+[0,-.02,0],t+[0,.01,0]],[.018,.034,.018],1.,k,12)
        if cross: s.tube([t+[-.09,-.12,0],t+[.09,-.12,0]],r*.9,1.,k,9)
    def mitre(s,k=STONE,h=.24):
        H=s.frame('head'); hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); c=s.j('head'); P_=(s.X[hd]-c)@H; ey=((s.j('eye.L')+s.j('eye.R'))/2-c)@H; y0=ey[1]+.045; th=np.linspace(-pi,pi,48,endpoint=False); q=P_[np.abs(P_[:,1]-y0)<.015]; q=q[np.abs(q[:,0])<.1]; mid=(q[:,[0,2]].max(0)+q[:,[0,2]].min(0))/2; D=np.c_[np.sin(th),np.cos(th)]; R=((q[:,[0,2]]-mid)@D.T).max(0)+.014; G=[]
        for t in (0,.08,.10,.3,.5,.7,.85,1.0): y=y0+t*h*(np.abs(np.cos(th))**.8*.82+.18); o=(1+.10*np.sin(t*pi*.8))*(1-.0*t); r=R+(.004 if t in(0,.08) else 0); G.append(np.c_[mid[0]+D[:,0]*r*o*(1-.55*t**2*np.abs(np.cos(th))),y,mid[1]+D[:,1]*r*o*(1-.30*t**2)])
        G.append(G[-1]*[.55,1,.72]+[0,-.03,0]); G=np.array(G); s.sheet(G@H.T+c,1.,k,wrap=True)
        for sx in(-1,1): X=np.array([[(sx*.03+x*.022,y0-.02-.30*t,mid[1]-R.max()-.012-.02*np.sin(t*3)) for x in(-1,0,1)] for t in np.linspace(0,1,12)]); s.sheet(X@H.T+c,1.,k)
def saint(name,seed=0,pose_=None,old=.5,beard=.0,hair=.07,long=0.,curl=1.1,locks=280,head='y14',neck='y8',dress='himation',side=1,hem=.05,sit=False,tonsure=False,bald=False,hip=None,sleeve=1.12,sex='male',extra=None,pleats=20,weight='average',muscle='average',plinth=True,**sh):
    s=Saint(name,seed,sex=sex,age=old,weight=weight,muscle=muscle,**sh); ps=dict(CP); ps.update(pose_ or {}); 
    if sit: ps={k:v for k,v in ps.items() if 'leg' not in k and k not in('foot_L','root','spine03')}|SIT_
    s.stand(P(head=head,neck01=neck,**ps)); s.bare(); 
    if dress!='none': s.robe(hem,pleats=pleats,sit=sit,sleeve=sleeve,seed=seed)
    if dress=='himation': s.himation(side,hip=(hip or s.j('spine05')[1]+.05),hem=.30+.1*(seed%3)*.5 if not sit else .32,seed=seed)
    elif dress=='cloak': s.cloak(R=1.12)
    if not bald: s.locks(locks,hair,curl=curl,beard=beard,seed=seed,long=long,tonsure=tonsure)
    elif beard: s.locks(0,hair,curl=curl,beard=beard,seed=seed,top=False)
    if extra: extra(s)
    if plinth: s.base(.31,.07)
    return s
def suit_armour(s):
    y=s.V0[:,1]; m=(wUP>.55)&(y<s.J0['neck01____head'][1]-.02)|(wLEG>.4)&(y>.90)
    V,Q,A=s.suit(m,2,.016); s.add(V,Q,1.,STONE,True)
    for sg in(1,-1):
        for lo,hi,o in((.10,.44,.011),(.52,.82,.012)): V,Q,A=s.suit((wLEG>.5)&(y>lo)&(y<hi)&(s.V0[:,0]*sg>0),2,o); s.add(V,Q,1.,STONE,True)
        V,Q,A=s.suit((wLEG+wFOOT>.5)&(y<.12)&(s.V0[:,0]*sg>0),2,.010); s.add(V,Q,1.,STONE); k=s.j('lowerleg01.L' if sg>0 else 'lowerleg01.R'); a=np.linspace(-pi,pi,20,endpoint=False); s.sheet(np.array([np.c_[k[0]+np.sin(a)*r,k[1]+np.cos(a)*r*1.25,np.full(20,k[2]+.055+z)] for r,z in((.066,-.03),(.06,.01),(.035,.028),(.001,.036))]),1.,STONE,wrap=True)
        V,Q,A=s.suit((wARM>.6)&(s.V0[:,0]*sg>0),2,.012); s.add(V,Q,1.,STONE,True)
    s.refield(); s.skirt(1.,s.j('spine05')[1]+.03,s.j('spine05')[1]-.23,full=1.25,pleats=15,flare=.05,kind=STONE,steps=80); s.belt(s.j('spine05')[1]+.04,1.,w=.035,kind=STONE,knot=False)
def george():
    s=Saint('george',5,age=0,muscle=('max',.4)); s.stand(P(head='y16 x-3',neck01='y8',upperleg01_R='d:.20,-1,.05 t:-10',upperleg01_L='d:.20,-1,.05 t:10',lowerleg01_R='d:.03,-1,-.05',lowerleg01_L='d:.03,-1,-.05',**arm('L','.30,-1,.05','-.55,-.30,1','-.6,-.4,.8',10),**arm('R','.28,-1,-.12','-.05,-1,.30','-.1,-1,.1',-30),fist='R')); s.body(); suit_armour(s); s.refield()
    s.mantle(1.,R=.92,span=pi*.62,kind=STONE); s.locks(360,.055,.011,curl=1.4,seed=3,fringe=.1)
    # tall pointed shield with the cross, stood on its tip before him
    X=np.linspace(-1,1,25); T=np.linspace(0,1,34); hw=lambda t: .215*(1-np.clip(1-t,0,1)**2.3) if t<1 else .235; f=lambda x,t:(x*max(hw(t),.004)-.0,t*.88+.015,.40-.045*x*x-.045*t+(.010 if (abs(x*hw(t))<.026 or abs(t-.66)<.032) else 0)+(.007 if abs(x)>.93 or t>.975 else 0)); G=np.array([[f(x,t) for x in X] for t in T]); s.sheet(G,1.,STONE); B2=G.copy(); B2[:,:,2]-=.028; p=s.sheet(B2,1.,STONE); p['F']=p['F'][:,::-1]; s.sheet(np.array([np.vstack([G[:,0],G[-1],G[::-1,-1]]),np.vstack([B2[:,0],B2[-1],B2[::-1,-1]])]),1.,STONE); s.base(.33,.07); return s

BIG=dict(R=1.12)
def christ_thomas():
    """Verrocchio 1467-83, bronze: Christ lifts his right arm over Thomas, who stands one step lower outside the niche and turns in"""
    c=saint('_c',31,dict(CM,**UP_('R'),**arm('L','.22,-1,.10','-.55,.25,1','-1,.1,.4',30)),old=.12,beard=.05,long=.17,hair=.12,curl=.7,head='y-24 x12 z4',plinth=False,side=1)
    t=saint('_t',32,dict(CP,**arm('L','.25,-1,.30','-.1,.55,1','-.1,.35,1',0),**HANG('R')),old=0,long=.15,hair=.11,curl=1.2,head='y20 x-10',plinth=False,side=-1)
    for q in c.parts: q['V']=q['V']+[.20,.10,-.12]
    R=rot((0,1,0),128); 
    for q in t.parts: q['V']=q['V']@R.T+[-.36,0,.20]
    c.name='christ_thomas'; c.parts+=t.parts; c.base(.62,.06); return c
def coronati():
    """Nanni di Banco: four masons in togas standing in a half ring in one niche"""
    out=None
    for i,(x,z,r,ps,sd,b) in enumerate(((-.62,.02,48,HANG('L')|BREAST('R'),1,.05),(-.24,-.26,14,HOLD('L')|HANG('R'),-1,.04),(.24,-.26,-14,HANG('R')|BREAST('L'),1,.07),(.62,.02,-48,SPEAK('R')|HANG('L'),-1,.0))):
        q=saint('coronati',41+i,dict(CP if i%2 else CM,**ps),old=.35+.1*i,beard=b,hair=.05,curl=.7,side=sd,head=f'y{(-1)**i*18}',plinth=False,height=1.42); R=rot((0,1,0),r)
        for k in q.parts: k['V']=k['V']@R.T+[x,0,z]
        if out is None: out=q
        else: out.parts+=q.parts
    out.base(.84,.06); return out
def seated_madonna():
    def child(s):
        k=Statue('_k',3,head=1.0,hand=1.0,age=0,child=1.0,height=.62); k.stand(P(**SIT_,**SPEAK('R'),**HOLD('L'),head='y-14')); k.body(sub=1); k.locks(150,.03,.007,curl=1.2); R=rot((0,1,0),-28); o=s.j('upperleg01.L')+[-.02,-.03,.20]
        for q in k.parts: q['V']=q['V']@R.T+o; s.parts.append(q)
    s=saint('madonna_rosa',51,dict(**arm('L','.30,-1,.22','-.55,.10,1','-.6,.2,.6',0),**arm('R','.24,-1,.25','-.35,.45,1','-.3,.5,.8',0)),sit=True,sex='female',old=0,bald=True,dress='cloak',head='y18 x8',extra=lambda s:(child(s),veil(s)),plinth=False); seat(s); return s
def veil(s): s.refield(); s.headcloth(1.,w=.66,l=.66,kind=STONE)
def seat(s,w=.36,back=0.):
    y=s.j('upperleg01.L')[1]-.12; z=s.j('upperleg01.L')[2]; rn=[(1,0),(1,.05),(.94,.07),(.94,y-.08),(1.02,y-.05),(1.02,y),(.01,y)]; a=np.linspace(-pi,pi,36,endpoint=False); q=(np.abs(np.cos(a))**6+np.abs(np.sin(a))**6)**(-1/6)
    s.sheet(np.array([np.c_[np.sin(a)*q*w*k,np.full(36,h),z-.06+np.cos(a)*q*w*.72*k] for k,h in rn]),1.,STONE,wrap=True); s.base(.42,.07)
def armchair(s): seat(s)
def abraham():
    def isaac(s):
        k=Statue('_i',6,age=0,child=.35,height=1.28); k.stand(P(spine03='x18',head='x22 y-20',upperleg01_B='d:.10,-.35,1',lowerleg01_B='d:.02,-.5,-1',**arm('L','.12,-1,-.35','-.4,-.3,-1'),**arm('R','.12,-1,-.35','-.4,-.3,-1'))); k.body(sub=1); k.locks(220,.05,.009); R=rot((0,1,0),-24)
        for q in k.parts: q['V']=q['V']@R.T*[1,1,1]+[-.10,.02,.26]; s.parts.append(q)
    return saint('abraham',61,dict(CP,**arm('R','.34,-1,.20','-.35,-.55,1','-.2,-.6,.8',10),**arm('L','.24,-1,.24','-.45,-.55,1','-.5,-.6,.6',0)),old=.95,beard=.20,long=.14,hair=.08,head='y26 x-6',extra=isaac)
def louis():
    """Donatello's St Louis of Toulouse, gilt bronze, in a niche of the front of Santa Croce by this time"""
    s=saint('louis',71,dict(CP,**SPEAK('R'),**arm('L','.30,-1,.10','-.05,.10,1','-.1,.2,1',0)),old=.05,hair=.05,dress='cloak',head='y6 x6',extra=lambda s:(s.mitre(),s.staff('L',crook=True,top=2.0)))
    for q in s.parts: q['k']=GOLD
    return s
def dovizia():
    """Donatello's Abundance: a striding maid, basket on her head, horn of plenty on her arm; lost, after the small copies of the Della Robbia shop"""
    s=Saint('dovizia',81,sex='female',age=0); s.stand(P(head='y10',root='z3',upperleg01_R='d:.08,-1,.02',upperleg01_L='d:.12,-1,.36',lowerleg01_L='d:.04,-1,-.22',foot_L='x6',**UP_('R'),**HOLD('L'))); s.body(); w=s.j('spine02')[1]-.02; s.coat(1.,low=s.J0['spine02____head'][1]-.01,ease=1.04,cuff=-.35,kind=STONE,neck=-.05); s.skirt(1.,w,.06,full=2.2,pleats=22,flare=.09,kind=STONE); s.belt(w,1.,w=.022,kind=STONE); s.refield(); s.locks(360,.13,.010,curl=.8,long=.18)
    c=s.j('head')+[0,.155,-.01]; s.basket(c,.19,.13,col=(1.,1.,1.),load=(1.,1.,1.)); h=s.at('L'); q=[h+[.02,-.22,.0],h+[.05,-.05,.05],h+[.11,.14,.05],h+[.13,.32,.0]]; s.tube(q,[.012,.035,.065,.095],1.,STONE,16); rg=np.random.default_rng(4)
    for i in range(16): p=q[-1]+rg.normal(0,.045,3)*[1,.6,1]+[0,.03,0]; e=.026; u=np.linspace(-1,1,6); s.tube(np.c_[np.full(6,p[0]),p[1]+u*e,np.full(6,p[2])],e*np.sqrt(np.clip(1-u*u,.03,1)),1.,STONE,9)
    for q in s.parts: q['k']=STONE; q['c']=np.ones((len(q['V']),3))
    s.base(.32,.06); return s
def S_(name,seed,ps,**k): return lambda: saint(name,seed,ps,**k)
bk=lambda sd='L',**k: (lambda s: s.book(sd,**k)); sc=lambda sd='L',L=.5: (lambda s: s.scroll(sd,L))
STAT=dict(david=david,george=george,christ_thomas=christ_thomas,coronati=coronati,madonna_rosa=seated_madonna,abraham=abraham,louis=louis,dovizia=dovizia,
 mark=S_('mark',7,dict(CP,**HANG('R'),**arm('L','.24,-1,.0','-.30,-.02,1','-.5,.0,.8',40)),old=.8,beard=.16,hair=.07,head='y18 x4',extra=bk(lean=-10)),
 # Orsanmichele: Ghiberti's three bronzes, then the marbles
 baptist=S_('baptist',11,dict(CP,**HANG('L'),**arm('R','.24,-1,.10','-.5,.10,1','-.5,.1,.8',20)),old=.45,beard=.17,long=.17,hair=.12,curl=1.0,head='y12',side=-1,hem=.30),
 matthew=S_('matthew',12,dict(CM,**BREAST('R'),**arm('L','.26,-1,.12','-.25,.10,1','-.4,.2,.9',30)),old=.55,beard=.09,hair=.075,curl=1.3,head='y-16',extra=lambda s:s.book('L',(.17,.24,.05),-25,True)),
 stephen=S_('stephen',13,dict(CP,**HANG('R'),**arm('L','.24,-1,.05','-.5,-.05,1','-.6,0,.8',30)),old=0,hair=.05,curl=.9,head='y14',tonsure=True,extra=bk()),
 luke=S_('luke',14,dict(CM,**HOLD('L'),**SPEAK('R')),old=.6,beard=.07,hair=.06,extra=bk()),
 peter=S_('peter',15,dict(CP,**HOLD('L'),**BREAST('R')),old=.95,beard=.08,hair=.05,curl=1.5,extra=bk(),side=1,head='y-10'),
 philip=S_('philip',16,dict(CM,**HANG('R'),**BREAST('L')),old=.3,beard=.05,long=.12,hair=.09,side=-1,head='y16'),
 james=S_('james',17,dict(CP,**HANG('L'),**HOLD('R')),old=.5,beard=.12,long=.15,hair=.1,dress='cloak',extra=sc('R',.4)),
 john_old=S_('john_old',18,dict(CM,**HOLD('L'),**arm('R','.28,-1,.15','-.3,.2,1','-.3,.3,1',20)),old=1.0,beard=.18,hair=.08,extra=bk(open_=True,lean=-20),side=1),
 eligius=S_('eligius',19,dict(CP,**HOLD('L'),**SPEAK('R')),old=.5,beard=.05,hair=.05,dress='cloak',extra=lambda s:(s.mitre(),s.book('L'))),
 # bell tower, west side (since 1464): Obadiah, the bald prophet, Jeremiah, the Baptist; east: two prophets, Abraham, the pondering one
 zuccone=S_('zuccone',21,dict(CM,**arm('R','.16,-1,-.02','.0,-1,.30','-.1,-1,.1',-20),**HOLD('L')),old=.55,weight=('min',.7),bald=True,head='x14 y-8',neck='x10',sleeve=1.05,extra=sc('L',.3)),
 jeremiah=S_('jeremiah',22,dict(CP,**HANG('R'),**arm('L','.28,-1,.05','-.35,-.15,1','-.3,-.2,1',10)),old=.4,weight=('min',.4),hair=.045,curl=1.4,beard=.02,head='y-18 x-4',extra=sc('L',.55)),
 obadiah=S_('obadiah',23,dict(CM,**HANG('L'),**HOLD('R')),old=.05,hair=.06,curl=1.3,side=-1,head='y20',extra=sc('R',.6)),
 baptist_young=S_('baptist_young',24,dict(CP,**SPEAK('R'),**HOLD('L')),old=.1,long=.13,hair=.09,hem=.32,extra=sc('L',.45)),
 beardless=S_('beardless',25,dict(CP,**arm('R','.24,-1,.12','-.55,.0,1','-.6,-.1,.8',20),**HOLD('L')),old=.75,hair=.045,head='x14 y12',extra=sc('L',.6)),
 bearded=S_('bearded',26,dict(CM,**BREAST('R'),**HOLD('L')),old=.9,beard=.19,long=.14,hair=.08,head='x12',extra=sc('L',.4)),
 thinker=S_('thinker',27,dict(CM,**CHIN('R'),**arm('L','.14,-1,.18','-.9,.05,.7','-1,.1,.4',0)),old=.9,beard=.12,hair=.06,head='x16 y-10',extra=sc('L',.5)),
 # its south and north sides: Andrea Pisano's shop
 moses=S_('moses',28,dict(CP,**HOLD('L'),**HANG('R')),old=.9,beard=.20,long=.16,hair=.1,extra=lambda s:s.book('L',(.24,.32,.04),-8)),
 king=S_('king',29,dict(CM,**HOLD('R'),**BREAST('L')),old=.4,beard=.08,long=.15,hair=.1,dress='cloak',extra=lambda s:(crown(s),s.scroll('R',.5))),
 sibyl=S_('sibyl',30,dict(CP,**SPEAK('R'),**HOLD('L')),old=0,sex='female',long=.22,hair=.12,curl=.6,extra=sc('L',.6)),
 # the old cathedral front: four seated evangelists beside the middle door (Lamberti, Nanni di Banco, Donatello, Ciuffagni, 1408-15)
 ev_mark=S_('ev_mark',33,dict(HOLD('L')|arm('R','.30,-1,.28','-.2,-.1,1','-.1,-.2,1')),sit=True,old=.8,beard=.18,hair=.08,extra=lambda s:(s.book('L',(.2,.28,.05),-14),armchair(s)),plinth=False),
 ev_luke=S_('ev_luke',34,dict(arm('L','.30,-1,.25','-.35,.0,1','-.4,0,.9')|arm('R','.42,-1,-.05','-.45,-.3,1','-.3,-.4,.8')),sit=True,old=.55,beard=.09,hair=.07,curl=1.3,head='y14',extra=lambda s:(s.book('L',(.2,.28,.05),-14),armchair(s)),plinth=False,side=-1),
 ev_john=S_('ev_john',35,dict(arm('L','.30,-1,.28','-.35,-.1,1','-.5,-.1,.8')|arm('R','.30,-1,.25','-.35,-.25,1','-.4,-.3,.8')),sit=True,old=.95,beard=.23,long=.16,hair=.1,head='y12 x-4',extra=lambda s:(s.book('L',(.18,.26,.05),-10),armchair(s)),plinth=False),
 # the old front: Boniface VIII enthroned between two deacons, and the four Doctors of the Church high up in the piers
 boniface=S_('boniface',91,dict(SPEAK('R')|arm('L','.28,-1,.22','-.30,-.05,1','-.35,.0,1',0)),sit=True,old=.45,bald=True,dress='cloak',head='y0 x2',neck='y0',extra=lambda s:(tiara(s),s.book('L',(.05,.20,.03),-6),armchair(s)),plinth=False),
 deacon=S_('deacon',92,dict(CM,**HOLD('R'),**BREAST('L')),old=0,hair=.045,curl=.9,head='y-16 x10',tonsure=True,dress='robe',hem=.09,extra=lambda s:s.book('R',(.17,.24,.05),-8)),
 gregory=S_('gregory',93,dict(CP,**SPEAK('R'),**HOLD('L')),old=.75,bald=True,dress='cloak',head='y8 x8',extra=lambda s:(tiara(s),s.book('L'))),
 ambrose=S_('ambrose',94,dict(CM,**HOLD('R'),**BREAST('L')),old=.7,beard=.10,hair=.05,dress='cloak',head='y-14 x10',extra=lambda s:(s.mitre(),s.book('R'))),
 augustine=S_('augustine',95,dict(CP,**HANG('R'),**HOLD('L')),old=.85,beard=.17,hair=.05,dress='cloak',head='y16 x12',extra=lambda s:(s.mitre(),s.book('L',(.22,.30,.05),-10))),
 jerome=S_('jerome',96,dict(CP,**CHIN('R'),**HOLD('L')),old=1.,beard=.22,long=.05,hair=.05,bald=False,tonsure=True,dress='cloak',weight=('min',.5),head='y10 x14',extra=lambda s:s.book('L',(.22,.30,.05),-10)),
 ev_matthew=S_('ev_matthew',36,dict(HOLD('L')|BREAST('R')),sit=True,old=.75,beard=.16,hair=.07,head='y-12',extra=lambda s:(s.book('L',(.2,.28,.05),-14),armchair(s)),plinth=False,side=-1))
def tiara(s,h=.30):
    """the tall pointed papal cap with one crown at its foot, as on Arnolfo's seated pope"""
    H=s.frame('head'); hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); c=s.j('head'); P_=(s.X[hd]-c)@H; ey=((s.j('eye.L')+s.j('eye.R'))/2-c)@H; y0=ey[1]+.045; th=np.linspace(-pi,pi,64,endpoint=False); q=P_[np.abs(P_[:,1]-y0)<.015]; q=q[np.abs(q[:,0])<.1]; mid=(q[:,[0,2]].max(0)+q[:,[0,2]].min(0))/2; D=np.c_[np.sin(th),np.cos(th)]; R=((q[:,[0,2]]-mid)@D.T).max(0)+.014
    k=lambda t:(1-t**1.9)**.75; G=[np.c_[mid[0]+D[:,0]*R*k(t),np.full(64,y0+t*h),mid[1]-.02*t+D[:,1]*R*k(t)] for t in(0,.1,.2,.32,.45,.58,.7,.8,.89,.96,.995)]; s.sheet(np.array(G)@H.T+c,1.,STONE,wrap=True)
    for t0,w in((0,.030),(.0,.0)):
        if w: G=[np.c_[mid[0]+D[:,0]*(R+o),y0+y+.022*np.abs(np.cos(th*4))**3*(y>.03),mid[1]+D[:,1]*(R+o)] for y,o in((-.006,.0),(-.006,.010),(.026,.010),(.040,.013),(.040,.004))]; s.sheet(np.array(G)@H.T+c,1.,STONE,wrap=True)
    for sx in(-1,1): X=np.array([[(sx*.03+x*.020,y0-.02-.28*t,mid[1]-R.max()-.012-.02*np.sin(t*3)) for x in(-1,0,1)] for t in np.linspace(0,1,12)]); s.sheet(X@H.T+c,1.,STONE)
def crown(s):
    H=s.frame('head'); hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); c=s.j('head'); P_=(s.X[hd]-c)@H; ey=((s.j('eye.L')+s.j('eye.R'))/2-c)@H; y0=ey[1]+.055; q=P_[np.abs(P_[:,1]-y0)<.015]; q=q[np.abs(q[:,0])<.1]; mid=(q[:,[0,2]].max(0)+q[:,[0,2]].min(0))/2; th=np.linspace(-pi,pi,80,endpoint=False); D=np.c_[np.sin(th),np.cos(th)]; R=((q[:,[0,2]]-mid)@D.T).max(0)+.020
    G=np.array([np.c_[mid[0]+D[:,0]*(R+o),np.broadcast_to(y0+h,80),mid[1]+D[:,1]*(R+o)] for h,o in((0,0),(0,.006),(.03,.006),(.045+.045*np.abs(np.sin(th*4))**1.5,.016),(.045+.045*np.abs(np.sin(th*4))**1.5,.010),(.02,0))]); s.sheet(G@H.T+c,1.,STONE,wrap=True)
# ------------------------------------------------------------------------------------------------ into a landmark: see lib.py carved_figure()
if __name__=='__main__':
    for n in sys.argv[1:] or STAT:
        t=time.time()
        if len(sys.argv)<2 and os.path.exists(OUT+n+'.npz'): continue
        try: s=STAT[n](); s.show(box=(-.75,-.12,.75,2.15),size=(300,460)); print(n,s.save(*{'david':(140000,9000),'dovizia':(52000,14000),'christ_thomas':(110000,8000),'coronati':(110000,8000)}.get(n,(52000,4200))),round(time.time()-t),flush=True)
        except Exception as e: import traceback; traceback.print_exc(); print('FAILED',n,flush=True)
