"""Saddle, pack saddle and loads for the animals of tools/people (docs/STREET_LIFE.md): separate models, metres, y up, origin on the ground under the middle of the back, head along +z.
Measured on their animals: mule back 1.28 m high, 0.44 m wide 0.25 m below; horse back 1.40 m, 0.54 m wide. 2 cm of room below. python3 harness.py -> data/florence/harness/*.glb (not in the repository)"""
from wares import *
DST='/home/user/data/florence/harness'
ALIAS={LE:'leather',CL:'cloth',CV:'cloth',GR:'wood',BR:'wood','wood_dark':'wood',RO:'rope',FE:'iron',PL:'goods'}
class Back:
    """cross section of the body: a (-1..1) from left to right over the top, off = metres outside the skin"""
    def __init__(s,top,w): s.top,s.w=top,w
    def at(s,a,off=.02): t=np.asarray(a,float)*1.326; rx=s.w/.97; n=np.stack([np.sin(t)/rx,np.cos(t)/.33],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return rx*np.sin(t)+n[...,0]*off,s.top-.33+.33*np.cos(t)+n[...,1]*off
    def ring(s,off=.015,n=26):      # right round the belly
        t=np.linspace(0,2*pi,n); return np.c_[(s.w/.97+off)*np.sin(t),s.top-.33+np.where(np.cos(t)>0,.33+off,.31+off)*np.cos(t)]
MU=Back(1.28,.22); HO=Back(1.40,.27)
def sheet(m,mat,B,z0,z1,a0,a1,off,tint,drop=0.,rng=None,wave=.006,nz=12,na=17):
    """something soft laid over the back; beyond the curve it hangs straight down by drop"""
    a=np.linspace(a0,a1,na); z=np.linspace(z0,z1,nz); G=np.zeros((na,nz,3))
    for i,q in enumerate(a):
        x,y=B.at(np.clip(q,-1,1),off); over_=max(0,abs(q)-1)*drop/max(1e-6,abs(max(abs(a0),abs(a1)))-1) if drop else 0
        for j,c in enumerate(z): G[i,j]=(x+np.sign(q)*(.012*np.sin(c*19+i*.4)*over_/.2+over_*.10),y-over_+wave*np.sin(c*23+i*.9)*(1-abs(q)*.3),c)
    m.grid(mat,G,tint=tint); m.grid(mat,G-np.array([0,.006,0]),tint=np.array(tint)*.6,flip=True); return G
def strap(m,pts,w=.018,c=(.5,.34,.22)): m.tube(LE,pts,w*.45,5 if m.near else 4,tint=c)
def girth(m,B,z,c=(.55,.38,.25),w=3):
    for k in range(w): m.tube(LE,[(x,y,z+(k-(w-1)/2)*.016) for x,y in B.ring(.012)],.0095,5,tint=c)
def riding(m,v):
    """saddle of the time: high bow before and behind, long flaps, a dyed cloth beneath, iron stirrups on long leathers"""
    rng=R_(3100+v); B=HO; c=np.array([(.62,.36,.20),(.36,.20,.13),(.74,.22,.15)][v]); cl=[WOAD,MADDER,(.30,.36,.24)][v]
    sheet(m,CL,B,-.34,.29,-1.35,1.35,.018,cl,.14); G=sheet(m,LE,B,-.20,.20,-1.55,1.55,.032,c,.26,wave=.002); e=[G[0],G[-1],G[:,0],G[:,-1]]; [m.tube(LE,q,.006,5,tint=c*.6) for q in e]
    z=np.linspace(-.25,.25,15); a=np.linspace(-.72,.72,13); S_=np.zeros((13,15,3))      # the seat, rising to both bows
    for i,q in enumerate(a):
        for j,t in enumerate(z): x,y=B.at(q*.8,.05); r=abs(t)/.25; S_[i,j]=(x*(1-.18*r),y+.03+(.17 if t<0 else .15)*r**2.4*(1-.75*abs(q)**2),t*(1.0 if t<0 else .92))
    m.grid(LE,S_,tint=c*1.12); m.grid(LE,S_-np.array([0,.022,0]),tint=c*.5,flip=True)
    for j in(0,-1): p=S_[:,j]; m.tube(LE,p+np.array([0,-.005,0]),np.interp(np.linspace(-1,1,13),[-1,0,1],[.018,.030,.018]),9,tint=c*.8); m.tube(FE,p+np.array([0,.026,(-.02 if j==0 else .02)]),.0045,5,tint=(1.8,1.2,.45))
    lump(m,LE,(0,S_[6,-1,1]+.02,S_[6,-1,2]),.036,rng,c*.9,(1,1,.8),.03,9); girth(m,B,.06)
    for s in(-1,1):
        x,y=B.at(.95*s,.055); f=(x+s*.05,.70,.10); strap(m,[(x*.9,y+.05,.05),(x+s*.02,y-.08,.07),(f[0],f[1]+.15,f[2])],.030,c*.7); t=np.linspace(-.5*pi+.35,1.5*pi-.35,13); m.tube(FE,np.c_[np.full(13,f[0]),f[1]+.02-.075*np.sin(t)*1.0,f[2]+.062*np.cos(t)],.0065,6); m.box(FE,f[0]-.022,f[1]-.06,f[2]-.055,f[0]+.022,f[1]-.050,f[2]+.055)
        strap(m,[(B.at(.55*s,.04)[0],B.at(.55*s,.04)[1],-.24),(B.at(.62*s,.03)[0],B.at(.62*s,.03)[1]-.03,-.46),(s*.14,B.top-.03,-.74),(0,B.top-.03,-.80)],.024,c*.7)      # crupper
        strap(m,[(B.at(.85*s,.04)[0],B.at(.85*s,.04)[1],.22),(s*.285,B.top-.28,.44),(s*.20,B.top-.37,.60),(0,B.top-.39,.655)],.024,c*.7)       # breast strap
def pack(m,v):
    """basto: two wooden bows over stuffed pads, two bars along, ropes, a coarse cloth beneath"""
    rng=R_(3200+v); B=MU; w=np.array((1.15,.95,.72))*[1,.8][v%2]; sheet(m,CV,B,-.33,.33,-1.3,1.3,.018,[(.62,.50,.34),(.50,.44,.38)][v%2],.10)
    for s in(-1,1):
        G=np.zeros((11,11,3))
        for i,q in enumerate(np.linspace(.12,1.05,11)):
            for j,z in enumerate(np.linspace(-.28,.28,11)): u=(i/10*2-1); k=max(0,(1-u**4)*(1-(z/.28)**6)); x,y=B.at(q*s,.028+.055*k+.006*np.sin(z*40+i)); G[i,j]=(x,y,z)
        m.grid(LE,G,tint=(.72,.52,.34),flip=s<0); m.grid(LE,G-np.array([s*.012,.012,0]),tint=(.3,.2,.15),flip=s>0); [m.tube(RO,G[i,1:-1]+np.array([s*.004,.006,0]),.0045,4,tint=(.8,.66,.44)) for i in(2,5,8)]
    for z in(-.20,.20):
        for s in(-1,1): x0,y0=B.at(.98*s,.085); m.tube(GR,[(x0,y0-.05,z),(x0*.80,y0+.10,z),(s*.03,B.top+.145,z),(-s*.055,B.top+.235,z)],[.026,.030,.028,.022],8,tint=w*rng.uniform(.85,1.1),caps=True)
        m.tube(RO,[(.03*np.sin(a),B.top+.165+.03*np.cos(a),z+.02*np.sin(2*a)) for a in np.linspace(0,2*pi,11)],.008,5,tint=(1.0,.85,.6))
    for s in(-1,1):
        for q,h in((.9,.10),(.42,.09)): x,y=B.at(q*s,h); m.tube(GR,[(x,y,-.33),(x+rng.normal(0,.004),y,.33)],.019,7,tint=w*rng.uniform(.8,1.1),caps=True)
        for s2 in(-1,): m.tube(RO,[(B.at(.9*s,.10)[0],B.at(.9*s,.10)[1],s2*.30),(s*.235,B.top-.34,-.46),(s*.15,B.top-.26,-.66),(0,B.top-.24,-.70)],.011,5,tint=(1,.84,.6))
    girth(m,B,.03,(.8,.66,.48),4)
def sling(m,x,y,z,s): B=MU; m.tube(RO,[(B.at(.42*s,.11)[0],B.at(.42*s,.11)[1],z),(x-s*.02,y+.02,z),(x+s*.02,y-.08,z)],.009,5,tint=(1,.84,.6))
def load_baskets(m,v):
    """a pair of deep withy panniers on a rope, with what the gardens send"""
    rng=R_(3300+v)
    for s in(-1,1):
        x,y=s*.43,.70
        with m.push(T(x,y,0),S(.82,1,1.25)): h=basket(m,0,0,0,.20,.50,rng); fill(m,0,h,0,.18,rng,['cabbage','onion','egg'][(v+(s>0))%3] if v<2 else 'onion')
        for z in(-.17,.17): sling(m,x-s*.10,y+.50,z,s)
def load_barrels(m,v):
    rng=R_(3400+v)
    for s in(-1,1):
        with m.push(T(s*.415,.93,0),RX(pi/2),T(0,-.30,0)): cask(m,.60,.165,rng)
        for z in(-.16,.16): t=np.linspace(0,2*pi,15); m.tube(RO,np.c_[s*.415+.178*np.sin(t),.93+.178*np.cos(t),np.full(15,z)],.010,5,tint=(1,.84,.6)); sling(m,s*.33,1.09,z,s)
def load_sacks(m,v):
    rng=R_(3500+v)
    for s in(-1,1):
        for k in range(2): lump(m,CV,(s*(.37+.06*k),.90+.20*k,.03-.05*k+rng.normal(0,.02)),.17,rng,np.array((.98,.84,.60))*rng.uniform(.85,1.05),(.85,.72,2.1),.10,16)
        for z in(-.15,.17): m.tube(RO,[(s*.14,1.37,z),(s*.40,1.30,z),(s*.60,1.12,z),(s*.575,.90,z),(s*.40,.755,z),(s*.24,.80,z)],.009,5,tint=(1,.84,.6))
    lump(m,CV,(0,1.50,0),.15,rng,(.92,.78,.56),(1.25,.62,2.0),.10,16)
def load_cloth(m,v):
    """two bales of wool cloth in canvas, corded, some pieces rolled on top"""
    rng=R_(3600+v)
    for s in(-1,1):
        with m.push(T(s*.40,.78,0),RY(pi/2)): bale(m,0,0,0,rng,.78,.44,.30)
        for z in(-.2,.2): sling(m,s*.36,1.21,z,s)
    for i,x in enumerate((-.11,.11,0)): m.tube(CL,[(x,1.44+(.13 if i==2 else 0),-.42),(x+.01,1.44+(.13 if i==2 else 0),.42)],.075,12,tint=np.array([DYE[(v*3+i)%6],DYE[(v+i+2)%8],LINEN[0]][i]),caps=True)
def load_wood(m,v):
    rng=R_(3700+v)
    for s in(-1,1):
        for k in range(34): r=rng.uniform(.010,.026); a=rng.uniform(0,6.3); q=.14*np.sqrt(rng.random()); x,y=s*.40+q*np.cos(a)*.9,1.00+q*np.sin(a)*1.25; l=rng.uniform(.42,.56); m.tube(BR,[(x,y,-l),(x+rng.normal(0,.02),y+rng.normal(0,.02),0),(x+rng.normal(0,.03),y+rng.normal(0,.03),l)],r,6,tint=np.array((1,.84,.66))*rng.uniform(.5,1.25),caps=True)
        for z in(-.22,.22): t=np.linspace(0,2*pi,15); m.tube(RO,np.c_[s*.40+.165*np.sin(t),1.0+.215*np.cos(t),np.full(15,z)],.010,5,tint=(1,.84,.6)); sling(m,s*.34,1.19,z,s)
SET={**{f'saddle_{i}':(lambda m,i=i:riding(m,i)) for i in range(3)},**{f'pack_{i}':(lambda m,i=i:pack(m,i)) for i in range(2)},**{f'load_{n}_{i}':(lambda m,f=f,i=i:f(m,i)) for n,f in dict(baskets=load_baskets,barrels=load_barrels,sacks=load_sacks,cloth=load_cloth,wood=load_wood).items() for i in range(2)}}
if __name__=='__main__':
    os.makedirs(DST,exist_ok=True)
    for k,f in SET.items():
        if sys.argv[1:] and k not in sys.argv[1:]: continue
        m=Mesh(0); m.plain=True; f(m); D=merged(m); bake(D,24,ground=0.); nm=lambda a: 'withy' if a==BR and 'baskets' in k else ALIAS.get(a,a); n=write_glb(f'{DST}/{k}.glb',[(f'{k}_{i}_{nm(a)}',{nm(a):q}) for i,(a,q) in enumerate(D.items())],{}); P=np.concatenate([q[0] for q in D.values()]); print(k,n,np.round([P.min(0),P.max(0)],2).tolist(),sorted(D),flush=True)
