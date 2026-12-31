"""Garments hung on a posed body with the cloth solver; used by statues.py for carved saints."""
from figlib import *
import sys,time
FH=.0135
SKIN,WOOL,LINEN,LEATHER,HAIR,EYE,STRAW,METAL=range(8)
lin=lambda c: np.array(c,float)
UP=('spine01','spine02','spine03','spine04','spine05','breast.L','breast.R','clavicle.L','clavicle.R','shoulder01.L','shoulder01.R','root','pelvis.L','pelvis.R','neck01'); ARM=[b for b in NAMES if b.startswith(('upperarm','lowerarm'))]; HAND=[b for b in NAMES if b.startswith(('wrist','finger','metacarpal'))]; LEG=[b for b in NAMES if b.startswith(('upperleg','lowerleg'))]; FOOT=[b for b in NAMES if b.startswith(('foot','toe'))]
wt=lambda bs: WT[:,[IX[b] for b in bs]].sum(1)
wARM,wHAND,wLEG,wFOOT,wUP=map(wt,(ARM,HAND,LEG,FOOT,UP)); wHEAD=1-wARM-wHAND-wLEG-wFOOT-wUP; TI=quads('helper-tights'); BO=quads('body')
def fbm(P,f,seed=0,o=3):
    """soft noise in space, about -1..1"""
    r=np.random.default_rng(seed); s=0; a=1
    for k in range(o):
        for _ in range(3): d=r.normal(size=3); d/=np.linalg.norm(d); s=s+a*np.sin(P@d*f*(1+.4*r.random())*6.28+r.random()*6.28)/3
        f*=2.1; a*=.5
    return s
class Person:
    def __init__(s,name,seed=0,**sh):
        s.name=name; s.rng=np.random.default_rng(seed); s.V0=shape(**sh); s.parts=[]; s.skin=lin(sh.get('tone',(.52,.33,.235))) if False else lin((.50,.315,.225))
    def stand(s,P,move=(0,0,0)):
        s.P=P; s.X,s.M=pose(s.V0,P); b=np.unique(BO); s.drop=s.X[b,1].min(); s.X=s.X-[0,s.drop,0]+np.array(move); s.J0=joints(s.V0)
        s.bodyF=tris(BO); s.field=Field([(s.X[:],s.bodyF)] if False else [s._sub(s.X,BO)],h=FH); return s
    def _sub(s,X,Q): m=Mesh2(X,Q).compact(); return m.V,m.F
    def j(s,b): i=IX[b]; h=s.J0[B[b]['head']]; return (s.M[i]@np.r_[h,1])[:3]-[0,s.drop,0]
    def frame(s,b): return s.M[IX[b]][:3,:3]
    def refield(s,*parts): s.field=Field([s._sub(s.X,BO)]+[(p['V'],p['F']) for p in s.parts if p.get('solid')]+list(parts),h=FH)
    def add(s,V,Q,col,kind,solid=False,N=None):
        F=tris(Q) if np.asarray(Q).shape[1]==4 else np.asarray(Q); col=np.broadcast_to(np.asarray(col,float),(len(V),3)).copy(); p=dict(V=np.asarray(V,float),F=F,Q=np.asarray(Q),c=col,k=kind,solid=solid); s.parts.append(p); return p
    # ---------------------------------------------------------------- pieces of clothing
    def suit(s,mask,sub=1,off=.006):
        """a piece cut from the close body suit of the base mesh where mask(point index) holds; mask is asked in the resting pose"""
        q=TI[mask[TI].all(1)]; m=Mesh2(s.X,q).compact(); rest=s.V0[m.ids]; V,Q=m.V,m.Q; R=rest; ids=[wARM[m.ids],wLEG[m.ids],wFOOT[m.ids],wUP[m.ids],R[:,1],R[:,0],R[:,2]]
        for _ in range(sub): V,Q,ids=subdiv(V,Q,True,ids)
        N=normals(V,tris(Q)); V=s.field.push(V+N*off,off); return V,Q,dict(zip(('arm','leg','foot','up','y','x','z'),ids))
    def coat(s,col,ease=1.10,sleeve=1.16,low=None,high=None,off=.012,sub=2,cuff=None,kind=WOOL,steps=220,folds=.004,solid=True,neck=.0):
        """upper garment with sleeves: cut wider than the body, then hung"""
        y=s.V0[:,1]; H=s.V0[np.unique(BO),1].max(); yw=low if low is not None else s.V0[:,1][TI].min(); nk=s.J0['neck02____head'][1]+neck; elb=s.J0['lowerarm01.L____head']; wr=s.J0['wrist.L____head']; along=(s.V0-elb)@(wr-elb)/((wr-elb)@(wr-elb)); s_=np.where(s.V0[:,0]>0,1,-1); al=((s.V0*[1,1,1])*np.c_[s_,np.ones(NV),np.ones(NV)]-elb)@(wr-elb)/((wr-elb)@(wr-elb))
        cut=cuff if cuff is not None else 1.0; m=(y>yw-.03)&(y<nk)&(wLEG<.55)&~((wARM+wHAND>.5)&(al>cut))
        V,Q,A=s.suit(m|((y>yw-.03)&(wLEG<.55)&(wARM<.02)&(wHAND<.02)&(y<nk)),sub,off); n=len(V); E,_=edges(Q); cnt=np.zeros(n); qs=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); k=np.sort(qs,1); u,i,c=np.unique(k,axis=0,return_inverse=True,return_counts=True); bd=np.unique(u[c==1])
        hold=np.zeros(n,bool); hold[bd]=True; arm=A['arm']>.45; rest=V+normals(V,tris(Q))*np.where(arm,.018*sleeve,.012)[:,None]+normals(V,tris(Q))*folds*fbm(V,9,5)[:,None]
        ea=np.where(arm,sleeve,ease)[:,None]; cen=np.array([0,1.2,0]); V=drape(V,Q,s.field,hold,rest=rest*1.0,ease=(ease+sleeve)/2,gap=.007,steps=steps,iters=12,self=.006,bend=.05,mu=.6); V,Q,_=subdiv(V,Q,True); V=s.field.push(V,.0065,6); return s.add(V,Q,col,kind,solid)
    def outline(s,y,n=96,parts=None,band=.025,arms=False,cen=None):
        """how far the body (without arms) and what it wears reach at height y, by direction"""
        P=[s.X[np.unique(BO)][(wARM+wHAND)[np.unique(BO)]<.3]]+[p['V'] for p in s.parts if p.get('solid') and arms is None]; P=np.vstack(P); P=P[np.abs(P[:,1]-y)<band]; cen=np.array([0,0]) if cen is None else cen; a=np.arctan2(P[:,0]-cen[0],P[:,2]-cen[1]); r=np.hypot(P[:,0]-cen[0],P[:,2]-cen[1]); th=np.linspace(-pi,pi,n,endpoint=False); R=np.zeros(n)
        if len(P):
            d=np.stack([np.sin(th),np.cos(th)],1); R=((P[:,[0,2]]-cen)@d.T).max(0)      # support distance: a cloth pulled tight round it
        return th,R,cen
    def skirt(s,col,top,hem,full=1.9,pleats=26,flare=.10,sub=0,nv=None,ntheta=None,kind=WOOL,steps=300,seed=0,front=None,solid=True,dz=.0135,topgap=.012,open_=None,ragged=.0,gap=.009,tilt=0.):
        n=ntheta or int(pleats*10); n=(n//2)*2; root=s.j('spine05'); cen=np.array([root[0],root[2]]); nv=nv or int((top-hem)/dz); rng=np.random.default_rng(seed); th=np.linspace(-pi,pi,n,endpoint=False); rows=[]; Rm=np.zeros(n); ph=np.cumsum(rng.uniform(.6,1.4,pleats)); ph=ph/ph[-1]*2*pi-pi; ph=np.r_[-pi,ph]; pl=np.interp(th,ph,np.arange(pleats+1)); amp=np.interp(th,ph,np.r_[rng.uniform(.6,1.3,pleats),.9]); amp[-1]=amp[0]
        _,R0,_=s.outline(top,n,cen=cen); base=None
        for i in range(nv+1):
            t=i/nv; y=top+(hem-top)*t; _,R,_=s.outline(y,n,cen=cen,band=.03); Rm=np.maximum(Rm,R); L=2*pi*Rm.mean(); a=(.35+.65*min(1,t*3.5))*(full-1)**.5*2.0*(Rm.mean()/pleats)*amp; r=Rm+topgap+.012*min(1,t*6)+flare*t+a*(1+np.cos(2*pi*pl))*.5; yy=y+tilt*np.cos(th)*(1-t)+ragged*np.sin(th*7+1)*t; rows.append(np.c_[cen[0]+np.sin(th)*r,yy,cen[1]+np.cos(th)*r])
        V=np.vstack(rows); I=np.arange((nv+1)*n).reshape(nv+1,n); J=np.roll(I,-1,1); Q=np.stack([I[:-1],I[1:],J[1:],J[:-1]],-1); 
        if open_ is not None: keep=~((np.abs((th-open_+pi)%(2*pi)-pi)<pi/n*1.5)); Q=Q[:,keep]
        Q=Q.reshape(-1,4); hold=np.zeros(len(V),bool); hold[:n]=True
        V=drape(V,Q,s.field,hold,gap=gap,steps=steps,iters=16,self=.0075,bend=.03,mu=.45,stiff=.95); V,Q,_=subdiv(V,Q,True); V=s.field.push(V,gap*.9,6); return s.add(V,Q,col,kind,solid)
    def belt(s,y,col,w=.03,kind=LEATHER,tilt=0.,extra=.016,knot=True):
        root=s.j('spine05'); cen=np.array([root[0],root[2]]); n=72; th=np.linspace(-pi,pi,n,endpoint=False); P=np.vstack([p['V'] for p in s.parts if p['k'] in(WOOL,LINEN) and p.get('solid')]+[s.X[np.unique(BO)][(wARM+wHAND)[np.unique(BO)]<.3]]); P=P[np.abs(P[:,1]-y)<.03]; r0=np.hypot(P[:,0]-cen[0],P[:,2]-cen[1]); P=P[r0<np.median(r0)*1.45]; a=np.arctan2(P[:,0]-cen[0],P[:,2]-cen[1]); r=np.hypot(P[:,0]-cen[0],P[:,2]-cen[1]); R=np.array([np.percentile(r[np.abs((a-t+pi)%(2*pi)-pi)<.13],80) if (np.abs((a-t+pi)%(2*pi)-pi)<.13).any() else np.median(r) for t in th]); 
        for _ in range(3): R=(np.roll(R,1)+R*2+np.roll(R,-1))/4
        prof=[(-w/2,.0),(-w/2,.004),(-w*.35,.007),(w*.35,.007),(w/2,.004),(w/2,.0)]; G=np.array([[(cen[0]+np.sin(t)*(R[i]+extra*.4+o),y+h+tilt*np.cos(t),cen[1]+np.cos(t)*(R[i]+extra*.4+o)) for i,t in enumerate(th)] for h,o in prof]); s.sheet(G,col,kind,wrap=True)
        if knot: f=G[3,n//2]; s.tube([f+[0,.0,.004],f+[.008,-.05,.012],f+[.012,-.17,.006]],[.007,.006,.004],col,kind,6)
        return R
    def sheet(s,G,col,kind,wrap=False,solid=False):
        a,b,_=G.shape; I=np.arange(a*b).reshape(a,b); J=np.roll(I,-1,1) if wrap else None; Q=(np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1) if wrap else np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1)).reshape(-1,4); return s.add(G.reshape(-1,3),Q,col,kind,solid)
    def tube(s,P,r,col,kind,n=8,flat=1.0,cap=True,side=None):
        P=np.asarray(P,float); r=np.broadcast_to(r,len(P)); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T[0],[0,1,0] if abs(T[0][1])<.9 else [1,0,0]) if side is None else np.asarray(side,float); rows=[]
        for i in range(len(P)): u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u)+1e-9; w=np.cross(T[i],u); a=np.linspace(0,2*pi,n,endpoint=False); rows.append(P[i]+r[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w*flat))
        V=np.vstack(rows+[P[:1],P[-1:]]); I=np.arange(len(P)*n).reshape(-1,n); J=np.roll(I,-1,1); Q=np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1).reshape(-1,4); a,b=len(V)-2,len(V)-1; Q=np.vstack([Q]+([np.c_[J[0],I[0],np.full(n,a),np.full(n,a)],np.c_[I[-1],J[-1],np.full(n,b),np.full(n,b)]] if cap else [])); return s.add(V,Q,col,kind)
    def mantle(s,col,R=1.02,span=pi*.90,neck=.085,kind=WOOL,back=.0,steps=420,dr=.017,hood=False):
        """a wide cloak: ring of cloth hung from the shoulders, open in front"""
        c=s.j('neck01'); nr=int((R-neck)/dr); na=int(2*span*R*.62/dr); th=np.linspace(-span,span,na)+pi; rows=[]       # th = pi is behind
        for i in range(nr+1):
            r=neck+(R-neck)*i/nr; out=min(r,.24)+max(0,r-.24)*.16; y=c[1]+.012-max(0,min(r,.26)-neck)*.42-max(0,r-.26)*.985; fold=.03*min(1,max(0,r-.22)*4)*np.cos(th*13+1.7*np.sin(th*3)); rows.append(np.c_[c[0]+np.sin(th)*(out+fold)*1.12,np.full(na,y),c[2]-.0+np.cos(th)*(out+fold)*(1.0)])
        G=np.array(rows); rest=np.array([[[np.sin(a*.62)*r,0,np.cos(a*.62)*r] for a in th] for r in neck+(R-neck)*np.arange(nr+1)/nr]); V=G.reshape(-1,3); I=np.arange(len(V)).reshape(nr+1,na); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); V=s.field.push(V,.012,30); hold=np.zeros(len(V),bool); hold[:na*2]=True
        V=drape(V,Q,s.field,hold,rest=rest.reshape(-1,3),gap=.010,steps=steps,iters=16,self=.009,bend=.05,mu=.55,stiff=.95,dt=.007); V,Q,_=subdiv(V,Q,True); return s.add(V,Q,col,kind,True)
    def headcloth(s,col,w=.62,l=.74,front=.05,kind=LINEN,steps=380,d=.0125,gap=.013,low=.0,tuck=True):
        """square of cloth laid over the crown, its front edge along the hair line"""
        R=s.frame('head'); hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); P=s.X[hd]; top=P[np.argmax(P@R[:,1])]; c=s.j('head'); up=R[:,1]; fw=R[:,2]; rt=R[:,0]; topc=c+up*((top-c)@up); nu,nv=int(w/d)+1,int(l/d)+1; U=np.linspace(-w/2,w/2,nu); W=np.linspace(0,-l,nv)
        G=np.array([[topc+rt*u+fw*(front+v)+up*(.016-.55*max(0,abs(u)-.05)-.45*max(0,-v-.12)-1.2*max(0,front+v-.03)) for u in U] for v in W]); V=G.reshape(-1,3); I=np.arange(len(V)).reshape(nv,nu); Q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); hold=np.zeros((nv,nu),bool); hold[0:3,np.abs(U)<.05]=True; rest=np.array([[(u,v,0) for u in U] for v in W]).reshape(-1,3)
        V=s.field.push(V,gap+.001,30); V=drape(V,Q[:,::-1],s.field,hold.reshape(-1),rest=rest,gap=gap,steps=steps,iters=14,self=.007,bend=.02,mu=.7,dt=.006,damp=.97); V,Q,_=subdiv(V,Q[:,::-1],True); V=s.field.push(V,gap-.001,5); return s.add(V,Q,col,kind,True)
    # ---------------------------------------------------------------- head, hands, hair
    def flesh(s,arms=0,legs=0,tone=(.50,.315,.225),lips=(.46,.19,.15),scalp=None,stubble=.0,sub=1,age=0.,neck=.03):
        """face, neck and hands (forearms and shins when bare), painted"""
        elb=s.J0['lowerarm01.L____head']; wr=s.J0['wrist.L____head']; sg=np.where(s.V0[:,0]>0,1.,-1.); al=(s.V0*np.c_[sg,np.ones(NV),np.ones(NV)]-elb)@(wr-elb)/((wr-elb)@(wr-elb)); m=(wHEAD>.5)|(s.V0[:,1]>s.J0['neck01____head'][1]-neck)&(wARM<.2)|(wHAND>.3)|((wARM>.3)&(al>1-arms-.12))
        if legs: m|=(wLEG+wFOOT>.5)&(s.V0[:,1]<legs)
        q=BO[m[BO].all(1)]; me=Mesh2(s.X,q).compact(); i=me.ids; tg=lambda n: np.linalg.norm(target(n)[i],axis=1); nz=lambda a: a/max(a.max(),1e-9); lip=np.clip(np.maximum(nz(tg('mouth/mouth-upperlip-volume-incr')),nz(tg('mouth/mouth-lowerlip-volume-incr')))*1.6-.35,0,1); ck=nz(tg('cheek/l-cheek-volume-incr')+tg('cheek/r-cheek-volume-incr')); hd=wHEAD[i]; hn=wHAND[i]; bag=nz(tg('eyes/l-eye-bag-incr')+tg('eyes/r-eye-bag-incr')); tip=nz(tg('nose/nose-point-up'))
        V,Q,(lip,ck,hd,hn,bag,tip,x0,y0,z0)=me.V,me.Q,(lip,ck,hd,hn,bag,tip,s.V0[i,0],s.V0[i,1],s.V0[i,2]); at=[lip,ck,hd,hn,bag,tip,x0,y0,z0]
        for _ in range(sub): V,Q,at=subdiv(V,Q,True,at)
        lip,ck,hd,hn,bag,tip,x0,y0,z0=at; c=np.tile(lin(tone),(len(V),1)); mix=lambda c,b,w: c*(1-w[:,None])+np.asarray(b)*w[:,None]; red=lin(tone)*[1.22,.74,.66]
        c=mix(c,red,np.clip(ck*.55*(1-age*.3)+tip*.45+hn*.22,0,.8)); c=mix(c,lips,lip*.8); c=mix(c,lin(tone)*[.78,.68,.68],bag*.45*(.5+age)); jh=s.J0['head____head']; ey=s.J0['eye.L____head']; ch=np.array([x0,y0,z0]).T
        if stubble: jaw=np.clip((ey[1]-.045-y0)/.03,0,1)*np.clip((z0-jh[2]+.02)/.05,0,1)*np.clip((y0-(ey[1]-.15))/.03,0,1)*(1-lip); c=mix(c,lin(tone)*[.55,.60,.68],jaw*stubble)
        # brows: short strokes painted along an arch above each eye
        for sx in(1,-1): u=(x0*sx-ey[0]); arch=ey[1]+.0215-.0030*((u-.004)/.02)**2+(.0015 if u is None else 0); w=np.clip(1-np.abs(y0-arch)/.0042,0,1)*np.clip(1-np.abs(u-.003)/.026,0,1)**.4*(z0>ey[2]-.01); c=mix(c,(s.hairc if hasattr(s,'hairc') else lin((.08,.05,.035)))*.8,np.clip(w*1.3,0,.85))
        if scalp is not None: sc=s.scalp(ch,jh,ey); c=mix(c,scalp,sc)
        c*=(1+.05*fbm(ch,30,3)+.03*fbm(ch,90,4))[:,None]; p=s.add(V,Q,c,SKIN); 
        for k,sx in(('l',1),('r',-1)): s.eye(k,sx)
        return p
    def scalp(s,P,jh,ey):
        """1 where hair grows, in the resting pose"""
        x,y,z=np.abs(P[:,0]),P[:,1],P[:,2]; line=ey[1]+.062-np.clip((ey[2]-.035-z)/.055,0,1)*.045-np.clip((ey[2]-.085-z)/.05,0,1)*.085; return np.clip((y-line)/.012,0,1)*(y>ey[1]-.09)
    def eye(s,k,sx,iris=(.10,.055,.03)):
        q=quads(f'helper-{k}-eye'); m=Mesh2(s.X,q).compact(); V,Q,_=subdiv(m.V,m.Q); V,Q,_=subdiv(V,Q); c0=(m.V.max(0)+m.V.min(0))/2; r=np.median(np.linalg.norm(V-c0,axis=1)); g=s.frame('head')@rot((1,0,0),4)@np.array([0.02*sx,0,1.]); g/=np.linalg.norm(g); d=(V-c0)/np.linalg.norm(V-c0,axis=1,keepdims=True); a=np.degrees(np.arccos(np.clip(d@g,-1,1))); c=np.tile(lin((.62,.57,.52)),(len(V),1)); ir=a<27; c[ir]=lin(iris)*(1.4-.5*np.clip(a[ir]/27,0,1))[:,None]; c[(a>=24)&(a<29)]*=.45; c[a<12]=.004; s.add(V,Q,c,EYE)
    def hair(s,col,length=.20,locks=760,wave=1.0,r=.0058,below=None,fringe=False,seed=0,only=None,grey=0.,side=0.,under=None,back=None):
        """locks: tubes that start on the scalp, follow the skull and fall"""
        rng=np.random.default_rng(seed+77); b=np.unique(BO[(wHEAD[BO]>.95).all(1)]); jh=s.J0['head____head']; ey=s.J0['eye.L____head']; sc=s.scalp(s.V0[b],jh,ey); b=b[sc>.6]; F=BO[np.isin(BO,b).all(1)]; a,bb,cc=s.X[F[:,0]],s.X[F[:,1]],s.X[F[:,2]]; ar=np.linalg.norm(np.cross(bb-a,cc-a),axis=1); N=normals(s.X,s.bodyF); H=s.frame('head'); crown=s.X[b][np.argmax((s.X[b]-s.j('head'))@(H[:,1]-.35*H[:,2]))]; f=rng.choice(len(F),locks,p=ar/ar.sum()); u,v=rng.random((2,locks)); fl=u+v>1; u[fl]=1-u[fl]; v[fl]=1-v[fl]; roots=a[f]+(bb[f]-a[f])*u[:,None]+(cc[f]-a[f])*v[:,None]; nr=N[F[f,0]]
        lc=(roots-s.j('head'))@H; fz=((s.j('eye.L')+s.j('eye.R'))/2-s.j('head'))@H; k=np.ones(len(roots),bool)
        if under is not None: k&=lc[:,1]+lc[:,2]*.14<fz[1]+under
        if back is not None: k&=lc[:,2]>fz[2]-back
        roots,nr=roots[k],nr[k]
        n=12; P=np.zeros((len(roots),n,3)); L=length*rng.uniform(.75,1.1,len(roots)); st=L/(n-1); x=roots+nr*.002; P[:,0]=x; d=nr*.5+(roots-crown)/np.maximum(np.linalg.norm(roots-crown,axis=1,keepdims=True),.03); ph=rng.uniform(0,6.28,(len(roots),2)); 
        lc=(roots-s.j('head'))@H; fz=((s.j('eye.L')+s.j('eye.R'))/2-s.j('head'))@H; front=np.clip((lc[:,2]-fz[2]+.075)/.05,0,1); out=H[:,0]*(np.sign(lc[:,0]+.004)*front*(1-side))[:,None]-H[:,2]*(front*.9)[:,None]
        for i in range(1,n):
            t=i/(n-1); d=d*.62+np.array([0,-1.,0])*(.30+.5*t)-H[:,2]*.10+out*(1-t)*.55+wave*.30*np.c_[np.sin(ph[:,0]+t*11),np.zeros(len(x)),np.cos(ph[:,1]+t*10)]*(.3+t); d/=np.linalg.norm(d,axis=1,keepdims=True); x=x+d*st[:,None]; x=s.field.push(x,.004+.012*rng.random(len(x))*min(1,t*3),4); P[:,i]=x
        l=(P-s.j('head'))@H; bad=((l[:,:,2]>fz[2]-.045)&(np.abs(l[:,:,0])<.066)&(l[:,:,1]<fz[1]+.045)).any(1)
        for k in np.flatnonzero(~bad):
            q=rng.uniform(.75,1.25); c=lin(col)*q; c=c*(1-grey)+np.array([.42,.40,.38])*grey*q; w=r*rng.uniform(.7,1.25)*np.interp(np.linspace(0,1,n),[0,.15,.7,1],[.7,1.1,.9,.12]); s.tube(P[k],w,c,HAIR,5,flat=.55,cap=False)
    def cap(s,col,puff=.028,h=.075,brim=.03,tilt=8,roll=True,kind=WOOL,rise=.052,sag=.02,seed=0,flat=.35):
        """berretta: band round the skull above the ears, turned-up edge, soft crown"""
        H=s.frame('head')@rot((1,0,0),-tilt); ey=(s.j('eye.L')+s.j('eye.R'))/2; hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); c=s.j('head'); P=(s.X[hd]-c)@H; hy=(ey-c)@H; y0=hy[1]+rise; n=64; th=np.linspace(-pi,pi,n,endpoint=False); band=P[np.abs(P[:,1]-y0)<.014]; band=band[np.abs(band[:,0])<.092]; mid=(band[:,[0,2]].max(0)+band[:,[0,2]].min(0))/2; D=np.c_[np.sin(th),np.cos(th)]; R=((band[:,[0,2]]-mid)@D.T).max(0)+.006; top=P[:,1].max()+.012
        nz=lambda k: fbm(np.c_[np.sin(th)*.1,np.cos(th)*.1,np.full(n,k*.07)],7,seed+3)
        pr=[(0,.0),(.002,.012),(.004,.03)] ; rows=[(R+o,np.full(n,y0+q)) for o,q in pr]
        if roll: rows=[(R+.002,np.full(n,y0+.006)),(R+.011,np.full(n,y0-.004)),(R+brim*.62+.002*nz(1),np.full(n,y0+.006)),(R+brim*.66+.003*nz(2),y0+brim*.9+.003*nz(3)),(R+brim*.45,y0+brim*1.25+.003*nz(4)),(R+.006,y0+brim*1.05)]
        b0=y0+(brim*1.05 if roll else .03); H1=max(top-b0,h*.6); rows+=[(R+puff*np.sin(t*pi*.5)*1.1+.004*nz(5+k),b0+H1*t*.8+.004*nz(8+k)) for k,t in enumerate((.25,.55,.85))]; Rm=R+puff
        for k,t in enumerate((.8,.55,.3,.08)): rows.append((Rm*t+.0,b0+H1*(1-.25*t*t)+sag*np.cos(th-1)*t*.6-.004*(k==3)+.005*nz(12+k)*t))
        G=np.array([np.c_[np.sin(th)*r+mid[0],np.broadcast_to(y,n),np.cos(th)*r+mid[1]] for r,y in rows]); G=(G.reshape(-1,3)@H.T+c).reshape(len(rows),n,3); I=np.arange(len(rows)*n).reshape(-1,n); J=np.roll(I,-1,1); Q=np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1).reshape(-1,4); V,Q,_=subdiv(G.reshape(-1,3),Q); return s.add(V,Q,col,kind)
    def apron(s,top,l,col,w=.52,kind=LINEN,bib=False,d=.0125):
        root=s.j('spine05'); cen=np.array([root[0],root[2]]); nu=int(w/d)+1; nv=int(l/d)+1; th=np.linspace(-1.05,1.05,nu); P=np.vstack([p['V'] for p in s.parts if p.get('solid')]); Rm=np.zeros(nu); G=[]
        D=np.c_[np.sin(th),np.cos(th)]
        for i in range(nv):
            y=top-i*d; q=P[np.abs(P[:,1]-y)<.03]; Rm=np.maximum(Rm,((q[:,[0,2]]-cen)@D.T).max(0) if len(q) else 0); G.append(np.c_[cen[0]+D[:,0]*(Rm+.012),np.full(nu,y),cen[1]+D[:,1]*(Rm+.012)])
        V=np.array(G).reshape(-1,3); I=np.arange(len(V)).reshape(nv,nu); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); hold=np.zeros(len(V),bool); hold[:nu]=True; V=s.field.push(V,.010,20); V=drape(V,Q,s.field,hold,gap=.010,steps=160,iters=12,self=.007,bend=.03,mu=.6); V,Q,_=subdiv(V,Q,True); s.add(V,Q,col,kind,True)
        if bib:
            b=top; t=s.j('spine01')[1]+.02; nv2=int((t-b)/d); X=np.linspace(-.12,.12,20); zf=s.X[:,2].max(); G=np.array([[(cen[0]+x,b+(t-b)*j/nv2,.6) for x in X] for j in range(nv2+1)]); o=np.vstack([p['V'] for p in s.parts if p.get('solid')])
            for j in range(nv2+1):
                for k in range(20): q=o[(np.abs(o[:,0]-G[j,k,0])<.02)&(np.abs(o[:,1]-G[j,k,1])<.02)&(o[:,2]<cen[1]+.30)]; G[j,k,2]=(q[:,2].max() if len(q) else cen[1]+.1)+.008
            for _ in range(4): G[1:-1,:,2]=(G[:-2,:,2]+2*G[1:-1,:,2]+G[2:,:,2])/4; G[:,1:-1,2]=(G[:,:-2,2]+2*G[:,1:-1,2]+G[:,2:,2])/4
            s.sheet(G,col,kind); c=s.j('neck01'); [s.tube([G[-1,k],[(G[-1,k,0]+sx*.04),c[1]-.02,c[2]+.085],[sx*.085+c[0],c[1]+.035,c[2]]],.005,col,kind,5) for k,sx in((0,-1),(19,1))]
    def basket(s,c,r,h,handle=0.,col=(.36,.24,.12),load=(.20,.30,.07)):
        n=40; th=np.linspace(0,2*pi,n,endpoint=False); rows=[]; m=14
        for i in range(m+1): t=i/m; R=r*(.72+.28*t**.6)+.004*np.where((np.arange(n)+i)%2,1,-1); rows.append(np.c_[c[0]+np.sin(th)*R*1.15,np.full(n,c[1]+h*t),c[2]+np.cos(th)*R])
        G=np.array(rows); s.sheet(G,col,STRAW,wrap=True); b=G[0].mean(0); s.sheet(np.array([G[0],np.tile(b,(n,1))]),np.array(col)*.6,STRAW,wrap=True); s.tube(np.vstack([G[-1],G[-1][:1]]),.009,col,STRAW,7,cap=False)
        if handle: a=np.linspace(0,pi,14); s.tube(np.c_[np.full(14,c[0]),c[1]+h+np.sin(a)*handle*.62,c[2]+np.cos(a)*r],.008,col,STRAW,7)
        g=np.random.default_rng(3)
        for k in range(26): q=c+[g.uniform(-.8,.8)*r,h*(.75+.45*g.random()),g.uniform(-.7,.7)*r]; e=g.uniform(.022,.036); u=np.linspace(-1,1,6); s.tube(np.c_[np.full(6,q[0]),q[1]+u*e,np.full(6,q[2])],e*np.sqrt(np.clip(1-u*u,0.02,1)),np.array(load)*g.uniform(.7,1.3)*[g.uniform(.8,1.5),1,1],SKIN+1,8,cap=False)
    def cowl(s,col):
        """hood thrown back: a thick soft roll round the neck and the point hanging behind"""
        c=s.j('neck01')+[0,.012,-.005]; n=60; m=12; th=np.linspace(-pi,pi,n,endpoint=False); a=np.linspace(0,2*pi,m,endpoint=False); G=np.zeros((m,n,3)); bk=np.clip(-np.cos(th),0,1)
        for i,t in enumerate(a): R=.098+.034*np.cos(t)*(1+.7*bk)+.018*bk; y=.030*np.sin(t)*(1+.5*bk)-.035*np.cos(th)*1.0+.006*np.sin(th*9+t*2)*np.cos(th*4); G[i]=np.c_[c[0]+np.sin(th)*R*1.16,c[1]+y+.01,c[2]+np.cos(th)*R]
        G=np.vstack([G,G[:1]]); V,Q,_=subdiv(*(lambda p:(p['V'],p['Q']))(s.sheet(G,col,WOOL,wrap=True))); s.parts.pop(); V=s.field.push(V,.008,10); s.add(V,Q,col,WOOL,True)
        k=11; u=np.linspace(-1,1,k); L=np.linspace(0,1,12); B2=np.array([[(c[0]+x*.13*(1-l**1.5)*1.0,c[1]+.02-.34*l,c[2]-.115-.05*np.sin(pi*min(1,l*1.4))*(1-x*x)-.012*np.cos(x*7)) for x in u] for l in L]); p=s.sheet(B2,col,WOOL); V,Q,_=subdiv(p['V'],p['Q']); s.parts.pop(); V=s.field.push(V,.012,20); s.add(V,Q,col,WOOL,True)
    def lapcloth(s,col,d=.0135):
        """skirt of a coat over the thighs of a sitting man"""
        a=s.j('upperleg01.L'); b=s.j('upperleg01.R'); w=.62; nu=int(w/d)+1; nv=int(.52/d)+1; y=max(a[1],b[1])+.16; G=np.array([[(x+(a[0]+b[0])/2,y-.02*abs(x)*6,a[2]+.0+v) for x in np.linspace(-w/2,w/2,nu)] for v in np.linspace(.02,.54,nv)]); V=s.field.push(G.reshape(-1,3),.011,30); I=np.arange(len(V)).reshape(nv,nu); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); hold=np.zeros(len(V),bool); hold[:nu]=True; V=drape(V,Q,s.field,hold,gap=.011,steps=240,iters=14,self=.007,bend=.04,mu=.6); V,Q,_=subdiv(V,Q,True); s.add(V,Q,col,WOOL,True)
    def collar(s,col=(.70,.67,.60),y=-.022,w=.007,r=.006):
        """edge of the linen shirt above the coat"""
        c=s.j('neck02')+[0,y,0]; b=np.unique(BO); b=b[(wARM+wHAND)[b]<.2]; X=s.X[b]; X=X[np.abs(X[:,1]-c[1])<.02]; th=np.linspace(-pi,pi,48,endpoint=False); D=np.c_[np.sin(th),np.cos(th)]; X=X[np.hypot(X[:,0]-c[0],X[:,2]-c[2])<.09]; R=((X[:,[0,2]]-c[[0,2]])@D.T).max(0); G=np.array([[(c[0]+np.sin(t)*(R[i]+o),c[1]+h-.012*np.cos(t),c[2]+np.cos(t)*(R[i]+o)) for i,t in enumerate(th)] for h,o in((-.03,.010),(0,.008),(w,.006),(w+.003,.003),(w-.004,.0))]); return s.sheet(G,col,LINEN,wrap=True)
    def shoes(s,col=(.09,.05,.03),h=.10,sub=2):
        """soft leather shoes to the ankle, and hose above them"""
        m=(s.V0[:,1]<h)&(wFOOT+wLEG>.5); V,Q,A=s.suit(m,sub,.0055); return s.add(V,Q,np.tile(lin(col),(len(V),1)),LEATHER)
    def hose(s,col,top=1.02,col2=None,sub=2,off=.0045,wr=.0016,kind=WOOL):
        m=(wLEG+wUP*(s.V0[:,1]<top*1.0)+(wFOOT>.3)*(s.V0[:,1]>.05)>.45)&(s.V0[:,1]<top)&(s.V0[:,1]>.075)&(wARM+wHAND<.05); V,Q,A=s.suit(m,sub,off); N=normals(V,tris(Q)); kn=np.exp(-((V[:,1]-s.j('lowerleg01.L')[1])/.07)**2)+np.exp(-((V[:,1]-.12)/.05)**2); V=V+N*(wr*(.3+kn)*np.sin(V[:,1]*330+3*fbm(V,7,2)+4*np.arctan2(V[:,0],V[:,2]))*.8)[:,None]; c=np.tile(lin(col),(len(V),1)); 
        if col2 is not None: c[A['x']<0]=col2
        return s.add(V,Q,c,kind)
    def grip(s): pass
    def save(s):
        os.makedirs(WORK,exist_ok=True); np.savez_compressed(WORK+s.name+'.npz',n=len(s.parts),**{f'{k}{i}':p[k] for i,p in enumerate(s.parts) for k in('V','F','c')},k=np.array([p['k'] for p in s.parts])); return sum(len(p['F']) for p in s.parts)
    def look(s,fn,**k): look([(p['V'],p['F'],p['c']) for p in s.parts],fn,**k)
REST={'upperarm01.*':'z-38 y8','lowerarm01.*':'x-14 z-4','upperleg01.*':'z-5','foot.*':'z4','finger2-1.*':'Z-10','finger3-1.*':'Z-15','finger4-1.*':'Z-20','finger5-1.*':'Z-24','finger2-2.*':'Z-18','finger3-2.*':'Z-24','finger4-2.*':'Z-26','finger5-2.*':'Z-28','finger1-2.*':'Z-10'}
FIST={f'finger{i}-{k}.S':f'Z-{d}' for i in(2,3,4,5) for k,d in((1,52),(2,62),(3,40))}|{'finger1-2.S':'Z-22','finger1-3.S':'Z-30','finger1-1.S':'Y-20'}
def P(fist='',**k):
    """difference from the easy stance. legs, arms: L and R; B both"""
    p=dict(REST)
    for q,v in k.items(): n=q.replace('_L','.L').replace('_R','.R').replace('_B','.*'); p[n]=(p[n]+' ' if n in p else '')+v
    for h in fist:
        for b,v in FIST.items(): p[b.replace('.S','.'+h)]=v
    return p
