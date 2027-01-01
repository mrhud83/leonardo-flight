"""Three centuries of weather on a town wall or a gate: dark runs below sills, brackets and scaffold holes, black crust under the crown, pale washed faces, repairs of other stone, a damp green foot.
Used by make.py for places whose registry entry says patina=True. Colour only: broken edges and corners are cut by src/world/florence/stones.js from the wear number of each stone.
Seen on the photographs of Porta San Niccolo as it stands [P]; where each run lies is E. Runs are kept as lines (m.drips) and written behind the stones of the film model, so that the page that cuts the stones
can lay the same runs across them finer than one stone."""
from lib import *
MATS=('stone_pietraforte','trim_pietraforte','stone_rubble','paving_flag','stone__rec','brick_medieval')
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def n2(x,y,seed): return vnoise(np.c_[x,y,np.full(len(x),seed*3.7)],1.0,int(seed)&1023)
def run(P,N,drips,fine=True):
    """0..1 how black the rain has drawn each point"""
    S_=np.zeros(len(P))
    for i,(a,b,n,L,k) in enumerate(drips):
        a,b,n=map(np.asarray,(a,b,n)); d=b-a; w=np.hypot(d[0],d[2]); 
        if w<1e-6: continue
        d=d/w; q=np.nonzero((P[:,1]<a[1]+.03)&(P[:,1]>a[1]-L*2.2))[0]
        if not len(q): continue
        r=P[q]-a; t=r[:,0]*d[0]+r[:,2]*d[2]; o=r[:,0]*n[0]+r[:,2]*n[2]; e=np.minimum(t,w-t); c=(e>-.25)&(np.abs(o)<.75)&((N[q]@n)>.35); q=q[c]; t=t[c]; e=e[c]; dy=np.maximum(a[1]-P[q,1],0)
        if not len(q): continue
        wob=t+.10*(n2(dy*.6,np.zeros(len(t)),i)-.5)*2; f=n2(wob*3.1,dy*.06,i+11)*.62+n2(wob*8.5,dy*.10,i+29)*.38; reach=.35+1.3*n2(wob*2.2,np.zeros(len(t)),i+57)
        v=k*ss(.36,.66,f+.10*np.exp(-dy/.4))*np.exp(-(dy/(L*reach))**1.3)*ss(-.22,.10,e); S_[q]=np.maximum(S_[q],v)
    return np.clip(S_,0,1)
TONES=np.array([(1.,1.,1.),(1.15,1.11,1.03),(.80,.81,.83),(.93,.82,.70),(1.22,1.18,1.13),(.70,.66,.62)])
def patches(P,N):
    """stretches of wall raised or mended at other times: borders follow the courses in steps"""
    u=P[:,0]*(1-np.abs(N[:,0]))+P[:,2]*(1-np.abs(N[:,2])); y=np.round(P[:,1]/.42)*.42; g=u+(np.round(y/.42)%2)*.35; g=np.round(g/.7)*.7; f=np.round(N[:,0]*2)*7+np.round(N[:,2]*2)*3
    Q=np.c_[g/4.6+f,y/3.3,f]; a=vnoise(Q,1.,71)*.72+vnoise(Q*2.7,1.,72)*.28; b=vnoise(Q*.6+9,1.,73); T_=np.ones((len(P),3)); k=a>.60; T_[k]=TONES[np.clip(((b[k]-.25)*2*5).astype(int)+1,1,5)]; c=(a<.30); T_[c]=(.92,.90,.87); return T_
def patina(m,D,strength=1.0,noise=None,shift=0.):
    foot=getattr(m,'foot',None); al=[a[0] for a in D.values()]; lo=np.min([p.min(0) for p in al],0); hi=np.max([p.max(0) for p in al],0)
    if foot is not None:
        R=np.linalg.inv(m.place)[:3,:3] if getattr(m,'place',None) is not None else np.eye(3); gx=np.arange(lo[0]-2,hi[0]+4,2.); gz=np.arange(lo[2]-2,hi[2]+4,2.); G=np.array([[foot(*(R@[x,0,z])[[0,2]]) for z in gz] for x in gx]); from scipy.ndimage import map_coordinates as mc; gy=lambda P:mc(G,[(P[:,0]-gx[0])/2,(P[:,2]-gz[0])/2],order=1,mode='nearest')
    else: gy=lambda P:np.zeros(len(P))
    crown=[d for d in m.drips if d[4]<0]; dr=[d for d in m.drips if d[4]>0]; m.runs=dr; wear=None
    for k,a in D.items():
        if not k.startswith(MATS): continue
        P,N,C=a[0],a[1],a[3]; ao=np.asarray(a[5]); h=P[:,1]-gy(P); side=1-np.clip(np.abs(N[:,1])*1.4-.4,0,1); rec=k=='stone__rec'
        if rec: P=P.copy(); P[:]=np.repeat(P.reshape(-1,4,3).mean(1),4,0); h=P[:,1]-gy(P)      # one answer for a stone
        X=P if noise is None else noise[k]; T_=patches(P+[shift,0,0],N) if noise is None or shift else np.ones((len(P),3)); T_=1+(T_-1)*side[:,None]*strength*.85; big=vnoise(X*[1,.6,1],1/6.5,81)*.6+vnoise(X*[1,.5,1],1/2.1,82)*.4
        pale=ss(.50,.72,big)*side; C=C*T_*(1+pale[:,None]*[.13,.12,.09])*(1-.16*ss(.42,.2,big)*side)[:,None]      # washed and unwashed
        cr=np.zeros(len(P))
        for A,B,n,L,s in crown:      # crust: thick near the line, in blotches below it and a little above
            A,B,n=map(np.asarray,(A,B,n)); d=B-A; w=np.hypot(d[0],d[2]); d=d/w; r=P-A; t=r@[d[0],0,d[2]]; o=np.abs(r@n); dy=-r[:,1]; c=(t>-.6)&(t<w+.6)&(o<1.7)&(dy>-.9)&(dy<L*1.6); q=np.nonzero(c)[0]
            if len(q): b=vnoise(X[q],1.3,83)*.5+vnoise(X[q]*[1,.5,1],3.7,84)*.5; cr[q]=np.maximum(cr[q],-s*ss(.34,.66,b+.20*np.exp(-np.abs(dy[q])/.7)-.10)*(1-ss(L*.5,L*1.6,dy[q])))
        sh=np.clip((.75-ao)/.5,0,1)*vnoise(X,1.1,85); cr=np.maximum(cr,sh*.55*side); C=C*(1-cr[:,None]*[.60,.60,.58])
        if not rec: r_=run(P,N,dr)*side; C=C*(1-r_[:,None]*[.62,.61,.58])
        else: C=C*(1-.0*cr[:,None])
        up=np.clip(N[:,1]-.45,0,1)*1.8; gr=up*ss(.35,.65,vnoise(X,.9,86)); C=C*(1-gr[:,None]*[.52,.44,.58])      # lichen and moss on what lies open to the sky
        top=.9+1.5*(vnoise(X*[1,0,1],1/2.6,87)*.6+vnoise(X*[1,0,1],1/.7,88)*.4); f=(1-ss(top*.35,top,h))*side; gm=ss(.42,.62,vnoise(X*[1,1.6,1],1.2,89)+.25*(1-np.clip(h/.8,0,1))); C=C*(1-f[:,None]*[.40,.38,.40])*(1-(f*gm)[:,None]*[.42,.22,.52]); tide=np.exp(-((h-top)/.16)**2)*side; C=C*(1+tide[:,None]*[.16,.15,.12])
        a[3]=np.clip(C,.05,2)
        if rec: w=.45+.9*vnoise(X,1/3.1,91)+.35*vnoise(X,1/.8,92)+.45*(1-ss(.3,2.2,h))+.25*cr; wear=np.clip(w[::4]*m.wear,0,1)
    m.wears=wear; return D
def leafage(m,x,y,z,r,kind,rng,n=None,out=(0,0,1)):
    """a plant rooted in a joint: caper (round, hanging), ivy (flat on the wall), grass (tuft). Local wall frame, out of the wall = +z"""
    n=n or {'caper':190,'ivy':340,'grass':46}[kind]; n=max(5,int(n*(1 if m.cine else .07)*min(2.2,(r/.5)**1.4))); big=1 if m.cine else 3.0; P=[];F=[];T_=[];U=[]
    for i in range(n):
        if kind=='grass': a=rng.uniform(0,6.28); L=r*rng.uniform(.5,1.2); b=np.array([x+rng.normal(0,r*.35),y,z+rng.uniform(-.03,.05)]); d=np.array([np.cos(a)*.35,1,np.sin(a)*.25+.15]); w=np.array([np.sin(a),0,-np.cos(a)])*.008*big; e=b+d*L*.6; t=b+d*L*[1.5,.95,1.5]; q=[b-w,b+w,e+w*.8,e-w*.8,t]; f=[[0,1,2],[0,2,3],[3,2,4]]; c=np.array((1.25,1.15,.55))*rng.uniform(.6,1.5)*(1,1,rng.uniform(.6,1.4))
        else:
            if kind=='caper': a=rng.uniform(0,2*pi); s=rng.random()**.5; p=np.array([x+r*s*np.cos(a),y-r*.45+r*.85*s*np.sin(a),z+r*.55*np.sqrt(max(0,1-s*s))*rng.uniform(.3,1.1)+.02]); l=.034*big*rng.uniform(.7,1.3); c=np.array((.72,1.15,.75))
            else: g=rng.random(); a=rng.normal(0,.5); p=np.array([x+np.sin(a*1.6)*r*g*1.0+rng.normal(0,.08*r),y-r*.2+r*1.6*g*np.cos(a*.9)-.2*r,z+rng.uniform(.01,.09)]); l=.045*big*rng.uniform(.6,1.35); c=np.array((.36,.62,.34))
            nn=np.array([rng.normal(0,.55),rng.normal(.45,.4),1.]); nn/=np.linalg.norm(nn); u=np.cross(nn,[rng.normal(),rng.normal(),.1]); u/=np.linalg.norm(u); v=np.cross(nn,u); q=[p-u*l,p-v*l*.62+nn*l*.18,p+u*l,p+v*l*.62+nn*l*.18]; f=[[0,1,2],[0,2,3]]; c=c*rng.uniform(.65,1.45)*(1,1,rng.uniform(.7,1.2))
        o=len(P); P+=list(q); F+=[[o+j for j in k] for k in f]+([[o+k[0],o+k[2],o+k[1]] for k in f] if m.cine else []); T_+=[c]*len(q); U+=[(k[0],k[1]) for k in q]
    m.add('grass' if getattr(m,'plain',False) else 'grass__leaf',P,F,N=np.tile([0,.55,.83],(len(P),1)),UV=np.array(U),tint=np.array(T_))
def grow(m,x0,x1,y0,y1,n,rng,z=.03,kinds=('caper','grass','grass','ivy'),size=(.18,.5)):
    """n plants anywhere on a piece of wall face"""
    for _ in range(n if m.near else 0): k=kinds[rng.integers(len(kinds))]; leafage(m,rng.uniform(x0,x1),rng.uniform(y0,y1),z,rng.uniform(*size)*(1 if k!='grass' else .55),k,rng)
