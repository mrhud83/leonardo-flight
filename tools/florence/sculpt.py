"""carved figures as smooth solids: one body model (robe with folds, limbs, hands, face) used for free-standing statues (surface nets) and for bas-reliefs
(front surface of the squeezed solid as a height field). Units: a standing figure is 1.8 high, faces +z, feet at y=0."""
from lib import *
def cone(P,a,b,ra,rb,sq=1.0):
    """distance to a tapered capsule; sq<1 flattens it front to back"""
    a=np.asarray(a,float); b=np.asarray(b,float); q=P-a; d=b-a
    if sq!=1: q=q*[1,1,1/sq]; d=d*[1,1,1/sq]
    h=np.clip((q@d)/max(d@d,1e-9),0,1); return (np.sqrt(((q-h[:,None]*d)**2).sum(1))-(ra+(rb-ra)*h))*(sq if sq<1 else 1),h
def bx(P,c,h,r=.01,ang=0):
    q=P-np.asarray(c,float)
    if ang: s,k=np.sin(ang),np.cos(ang); q=np.c_[q[:,0]*k+q[:,1]*s,-q[:,0]*s+q[:,1]*k,q[:,2]]
    q=np.abs(q)-np.asarray(h,float)+r; return np.sqrt((np.maximum(q,0)**2).sum(1))+np.minimum(q.max(1),0)-r
def ball(P,c,r): 
    r=np.asarray(r,float)*np.ones(3); q=(P-np.asarray(c,float))/r; return (np.sqrt((q**2).sum(1))-1)*r.min()
def smin(a,b,k=.03): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
ARM={'rest':((.25,1.14,.0),(.23,.92,.1)),'hold':((.27,1.13,.03),(.08,1.13,.22)),'raise':((.33,1.36,.08),(.36,1.68,.14)),'point':((.32,1.22,.06),(.55,1.3,.12)),'work':((.28,1.14,.1),(.24,1.02,.32)),
     'pray':((.24,1.14,.08),(.02,1.27,.2)),'hip':((.38,1.16,-.02),(.19,.98,.1)),'out':((.38,1.3,.0),(.62,1.42,.05)),'face':((.27,1.16,.1),(.07,1.5,.17)),'down':((.26,1.12,.05),(.3,.8,.16))}
def figure(P,L='hold',R='rest',dress='robe',pose='stand',seed=0,lean=0,beard=False,hair='short',fine=True,folds=1.0,wings=False,nude=False):
    """signed distance of one figure at points P"""
    rng=np.random.default_rng(seed); P=np.asarray(P,float).copy(); ph=rng.uniform(0,6)
    if lean: c,s=np.cos(lean),np.sin(lean); P=np.c_[P[:,0]*c+P[:,1]*s,-P[:,0]*s+P[:,1]*c,P[:,2]]
    dy={'stand':0,'sit':.38,'kneel':.44}.get(pose,0); U=P+[0,dy,0]      # the upper body drops for seated and kneeling figures
    hip=.95-dy; sway=.03*np.sin(ph)
    d,_=cone(U,(sway,.95,0),(0,1.33,.0),.15,.172,.72); s,_=cone(U,(-.155,1.405,-.01),(.155,1.405,-.01),.068,.068); d=smin(d,s,.09)
    s,_=cone(U,(0,1.42,0),(0,1.56,.02),.056,.05); d=smin(d,s,.05)
    if pose=='sit': kn=[(-.12,.5,.42),(.13,.5,.42)]; an=[(-.12,.06,.4),(.14,.06,.46)]
    elif pose=='kneel': kn=[(-.12,.1,.2),(.12,.42,.34)]; an=[(-.12,.06,-.25),(.12,.05,.32)]
    else: kn=[(-.1,.5,.045),(.1,.5,.09)]; an=[(-.1,.06,-.02),(.14,.06,.04)]
    long=dress in('robe','mantle')
    for i,(k,a) in enumerate(zip(kn,an)):
        g=1.0 if not long else 1.5; s,_=cone(P,(-.085 if i==0 else .085,hip,0),k,.084*g,.062*g); s2,_=cone(P,k,a,.06*g,.04 if not long else .11); s=smin(s,s2,.05); d=smin(d,s,.07 if not long else .16)
        s,_=cone(P,a,(a[0]*1.25,.03,a[2]+.17),.04,.03); d=smin(d,s,.03)
    if long and pose=='stand': s,_=cone(P,(0,hip,0),(0,.05,.0),.16,.25,.8); d=smin(d,s,.12)
    if long and pose!='stand': s,_=cone(P,(0,hip-.1,.05),(0,.1,.12),.2,.27); d=smin(d,s,.15)
    if dress=='tunic': s,_=cone(U,(0,1.0,0),(0,.62,.02),.165,.235,.8); d=smin(d,s,.06)
    if not nude:     # folds hang down the robe, run slantwise over the chest and gather at the belt
        an_=np.arctan2(P[:,0],P[:,2]+.03); y=P[:,1]; f=6+seed%3
        low=np.clip((hip+.02-y)/.5,0,1); w=np.sin(f*an_+ph+1.1*np.sin(2.2*y+ph))+.45*np.sin((2*f+1)*an_-ph*2+3.1*y); w=1-np.abs(np.clip(w/1.45,-1,1))**.7     # sharp ridge, round valley
        d=d+(folds*(.012+.03*low)*(.5-w))*(y<hip+.06)
        up=np.clip((U[:,1]-1.0)/.1,0,1)*np.clip((1.44-U[:,1])/.08,0,1); d=d+up*folds*.011*np.sin(34*(U[:,1]*.8+U[:,0]*(.55 if seed%2 else -.55))+ph+4*an_)
        d=d+np.exp(-((U[:,1]-1.0)/.018)**2)*.022
        if dress=='mantle':  # cloak over one shoulder, falling in a bow across the body
            for j in range(5): 
                t=j/4; s,_=cone(U,(-.16+.05*t,1.4-.12*t,.09+.02*t),(.16-.02*t,1.0-.16*t,.13+.03*t),.036,.046); d=smin(d,s,.03)
            s,_=cone(U,(-.17,1.4,-.06),(-.22,.35+dy,-.06),.09,.13,.7); d=smin(d,s,.08)
    for sd,nm in((-1,R),(1,L)):
        e,h=[np.array(v)*[sd,1,1] for v in ARM[nm]]; sh=np.array((sd*.175,1.395,0)); s,_=cone(U,sh,e,.062,.048 if not long else .068); s2,_=cone(U,e,h,.05 if not long else .066,.032 if not long else .05); s=smin(s,s2,.03)
        if not nude: s=s+.006*np.sin(70*(U[:,1]+.5*U[:,0]*sd)+ph)
        d=smin(d,s,.045); s=h+(h-e)/np.linalg.norm(h-e)*.05; q,_=cone(U,h,s,.034,.024,.8); d=smin(d,q,.02)
    H=U-[0,1.665,.03]; tz=rng.uniform(-.35,.35); c,s=np.cos(tz),np.sin(tz); H=np.c_[H[:,0]*c-H[:,2]*s,H[:,1],H[:,0]*s+H[:,2]*c]
    q=smin(ball(H,(0,.03,-.01),(.083,.098,.1)),ball(H,(0,-.045,.025),(.055,.062,.06)),.05)
    if fine:         # nose, eye sockets, brow, mouth
        n,_=cone(H,(0,.022,.094),(0,-.018,.112),.011,.016); q=smin(q,n,.02); 
        for sd in(-1,1): q=np.maximum(q,-ball(H,(sd*.033,.018,.103),(.02,.013,.02))); n,_=cone(H,(sd*.012,.036,.096),(sd*.052,.034,.08),.01,.008); q=smin(q,n,.015)
        n,_=cone(H,(-.02,-.05,.083),(.02,-.05,.083),.008,.008); q=smin(q,n,.01)
    hr=ball(H,(0,.045,-.025),(.1,.1,.108)); hr=np.maximum(hr,-(H[:,1]*.5-H[:,2]+.055)*.9); hr=hr+.006*np.sin(60*H[:,0]+20*H[:,1]+ph)*np.sin(45*H[:,1]+ph)
    if hair=='long': 
        for sd in(-1,1): n,_=cone(H,(sd*.075,.03,-.03),(sd*.09,-.17,-.03),.04,.03); hr=smin(hr,n,.03)
    if hair=='veil': n,_=cone(H,(0,.05,-.03),(0,-.28,-.08),.115,.17,.8); n=np.maximum(n,H[:,2]-.04); hr=smin(hr,n,.02)
    if hair=='cap': n,_=cone(H,(-.05,.1,-.01),(.05,.1,-.01),.075,.075); hr=smin(hr,n,.02)
    q=smin(q,hr,.012)
    if beard: n,_=cone(H,(0,-.075,.055),(0,-.17,.07),.045,.018); q=smin(q,n+.005*np.sin(70*H[:,0])*np.sin(50*H[:,1]),.02)
    d=smin(d,q,.03)
    if wings:
        for sd in(-1,1):
            for lay,(ln,nj,zz) in enumerate(((1.,10,-.115),(.66,8,-.090),(.38,6,-.066))):      # a bent wing: three rows of overlapping feathers, long ones at the edge, coverts on the shoulder
                for j in range(nj):
                    t=j/(nj-1); a_=np.array([sd*(.11+.03*t),1.40-.16*t,-.06]); e_=np.array([sd*(.80-.50*t**1.3),1.74-1.12*t,zz-.03]); n,_=cone(U,a_,a_+(e_-a_)*ln*(1+.05*np.sin(j*2.4)),.030,.050,.22); d=np.minimum(d,n)
    return d
def beast(P,kind='ox'):
    d,_=cone(P,(-.45,.95,0),(.42,.95,0),.25,.24)
    for x in(-.45,.42):
        for z,o in((-.1,.06),(.12,-.05)): s,_=cone(P,(x,.8,z),(x+o,.4,z),.1,.055); q,_=cone(P,(x+o,.4,z),(x+o*.3,.03,z),.05,.05); d=smin(d,smin(s,q,.03),.07)
    ox=kind=='ox'; nk=((.5,1.05,.04),(.86,1.12,.1)) if ox else ((.45,1.1,.03),(.78,1.55,.06)); s,_=cone(P,*nk,.2,.12); d=smin(d,s,.1); hd=np.array(nk[1]); s,_=cone(P,hd,hd+[.22,-.22,.06],.11,.065); d=smin(d,s,.04)
    if ox: 
        for z in(-.05,.12): s,_=cone(P,hd+[.02,.1,z],hd+[.1,.3,z*2.2],.03,.012); d=smin(d,s,.02)
    s,_=cone(P,(-.66,1.02,0),(-.76,.45,0),.035,.05); return smin(d,s,.04)
def tree(P,h=1.9,seed=0,w=.42):
    rng=np.random.default_rng(seed); d,_=cone(P,(0,0,0),(.05,h*.62,0),.06,.035)
    for i in range(9): c=(rng.uniform(-w,w),h*rng.uniform(.6,1.0),rng.uniform(-.1,.12)); q=ball(P,c,rng.uniform(.14,.22)); q=q+.022*np.sin(38*P[:,0]+i)*np.sin(38*P[:,1]+2*i)*np.sin(30*P[:,2]+i); d=smin(d,q,.03)
    return d
def arcade(P,n=3,w=.62,h=1.75,z=-.12):
    d=np.full(len(P),9.)
    for i in range(n+1): x=(i-n/2)*w; q,_=cone(P,(x,0,z),(x,h*.62,z),.05,.045); d=np.minimum(d,np.minimum(q,bx(P,(x,h*.64,z),(.075,.03,.075))))
    top=bx(P,(0,h*.9,z),(n*w/2+.09,h*.27,.05)); 
    for i in range(n): x=(i-(n-1)/2)*w; top=np.maximum(top,-(np.sqrt((P[:,0]-x)**2+(P[:,1]-h*.66)**2)-w*.42))
    return np.minimum(np.minimum(d,top),bx(P,(0,h*1.19,z+.03),(n*w/2+.14,.04,.1)))
def put_(f,x=0,y=0,z=0,s=1,flip=False,rot=0,**k):
    def g(P):
        q=(P-[x,y,z])/s
        if flip: q=q*[-1,1,1]
        if rot: c_,s_=np.cos(rot),np.sin(rot); q=np.c_[q[:,0]*c_-q[:,2]*s_,q[:,1],q[:,0]*s_+q[:,2]*c_]
        return f(q,**k)*s
    return g
def F_(x,s=1.0,y=0,z=0,flip=False,rot=0,**k): return put_(figure,x,y,z,s,flip,rot,**k)
B_=lambda c,h,r=.01,ang=0: (lambda P: bx(P,c,h,r,ang))
C_=lambda a,b,ra,rb: (lambda P: cone(P,a,b,ra,rb)[0])
O_=lambda c,r: (lambda P: ball(P,c,r))
ground=lambda seed=0: (lambda P: np.maximum(P[:,1]-.06-.07*np.sin(3.1*P[:,0]+seed)-.03*np.sin(9*P[:,0]+2*seed),P[:,2]-.55)*.7)
rocks=lambda x,w,h,seed=0: (lambda P: np.maximum(np.abs(P[:,0]-x)-w*(1.15-P[:,1]/h)-.05*np.floor(3*np.sin(9*P[:,1]+seed)),np.maximum(P[:,1]-h,P[:,2]-.02-.1*np.sin(11*P[:,1]+4*P[:,0]+seed)))*.6)
TREE=lambda x,h=1.9,s=1,seed=0: put_(tree,x,0,-.1,s,h=h,seed=seed)
S0_=dict(dress='tunic'); SIT=dict(pose='sit'); NU=dict(nude=True,dress='none')
SCENES={'adam':lambda:[F_(-.45,1.05,L='out',dress='mantle',beard=True),F_(.62,.95,flip=True,L='rest',**SIT,**NU),TREE(1.0),rocks(.75,.5,.6)],
 'eve':lambda:[F_(-.55,1.05,L='raise',dress='mantle',beard=True),F_(.2,.85,L='pray',hair='long',y=.25,**NU),TREE(.95),rocks(.8,.5,.5)],
 'labour':lambda:[F_(-.55,1.0,L='work',R='work',lean=-.25,rot=.5,**S0_),F_(.5,.98,L='hold',R='down',hair='veil'),TREE(1.1),TREE(-1.15,1.7,1,3),C_((-.1,.1,.3),(-.35,1.15,.3),.022,.022)],
 'tent':lambda:[F_(0,.95,L='hold',beard=True,y=.1,**SIT),lambda P: np.maximum(np.abs(P[:,0])-1.15+P[:,1]*.52,np.maximum(-(np.abs(P[:,0])-.62+P[:,1]*.3),P[:,2]-.12))*.7,put_(beast,-.8,0,.15,.34),put_(beast,.8,0,.15,.34,True)],
 'music':lambda:[F_(0,1.12,L='hold',R='face',beard=True,**SIT),C_((.1,1.0,.35),(.6,1.35,.3),.05,.03),B_((0,.3,-.15),(.7,.3,.12)),TREE(.95)],
 'smith':lambda:[F_(-.4,1.05,L='work',R='raise',rot=.6,**S0_,**SIT),B_((.45,.35,.1),(.14,.35,.14)),B_((.45,.76,.12),(.3,.07,.13)),C_((-.75,1.35,.2),(-.55,1.45,.2),.06,.06),B_((.95,1.0,-.1),(.22,1.0,.1)),C_((.95,1.0,.05),(.95,1.6,.05),.1,.04)],
 'noah':lambda:[F_(-.1,1.0,L='down',R='rest',lean=.35,beard=True,**SIT),put_(tree,.75,0,-.05,1.0,h=1.8,seed=5,w=.55),C_((-.9,.35,.15),(-.55,.35,.15),.33,.33),B_((-.72,.35,.3),(.33,.03,.22))],
 'stars':lambda:[F_(-.25,1.05,L='raise',R='work',hair='cap',rot=.4,**SIT),B_((.45,.45,.1),(.4,.05,.2)),B_((.45,.2,.0),(.05,.25,.05)),O_((.55,1.55,.0),.28),lambda P: np.minimum.reduce([ball(P,(x,2.25-.25*x*x,0),.05) for x in(-1.0,-.7,-.4,-.1,.2,.5,.8)])],
 'mason':lambda:[F_(-.75,.85,L='work',R='raise',rot=.6,**S0_),F_(.8,.85,L='work',R='raise',flip=True,rot=.6,**S0_),F_(0,1.15,L='point',R='hold',beard=True,y=.55,z=-.05),lambda P: bx(P,(0,.55,.0),(.95,.5,.12))+.012*(np.abs((P[:,1]*5)%1-.5)<.06)],
 'medic':lambda:[F_(-.35,1.12,L='raise',hair='cap',**SIT),F_(.55,.95,L='hold',hair='veil',flip=True),F_(1.0,.9,L='hold',flip=True,seed=4),B_((-.4,2.1,-.1),(.8,.04,.12)),lambda P: np.minimum.reduce([cone(P,(x,2.17,0),(x,2.32,0),.07,.04)[0] for x in(-1.0,-.7,-.4,-.1,.2)])],
 'rider':lambda:[put_(beast,-.05,0,.05,1.15,kind='horse'),F_(-.1,.9,L='raise',R='hold',y=.88,z=.08,**S0_,**SIT),TREE(1.15,2.1),TREE(-1.15,1.8,1,6)],
 'loom':lambda:[B_((0,1.75,0),(.95,.05,.1)),B_((-.9,.95,0),(.05,.95,.1)),B_((.9,.95,0),(.05,.95,.1)),B_((0,.75,.05),(.9,.045,.12)),lambda P: bx(P,(.1,1.25,-.02),(.75,.48,.03))+.006*np.cos(75*P[:,0]),F_(-.4,1.0,L='work',R='work',hair='veil',rot=.7,z=.12,**SIT),F_(.75,1.0,L='point',R='hold',hair='veil',flip=True,z=.1)],
 'law':lambda:[F_(0,1.15,L='hold',R='raise',beard=True,**SIT),F_(-.85,.85,L='pray',rot=.6,**S0_),F_(.85,.85,L='pray',flip=True,rot=.6),B_((0,.25,-.15),(.5,.25,.2)),B_((0,1.2,-.22),(.42,.95,.05))],
 'flight':lambda:[F_(0,1.08,L='out',R='out',wings=True,y=.18,**S0_),rocks(1.1,.3,.7),rocks(-1.1,.3,.5,2)],
 'boat':lambda:[lambda P: np.maximum(cone(P,(-.7,.62,.05),(.7,.62,.05),.34,.34)[0],P[:,1]-.72-.35*np.abs(P[:,0])**2.2),F_(-.45,.8,L='work',R='work',y=.42,rot=.6,**S0_,**SIT),F_(.25,.8,L='work',R='work',y=.42,rot=.6,**S0_,**SIT),F_(.75,.85,L='point',beard=True,y=.55),C_((-.3,.95,.35),(-.95,.15,.4),.025,.05),C_((.35,.95,.35),(-.2,.15,.4),.025,.05),lambda P:(P[:,1]-.24-.04*np.sin(12*P[:,0]))*.7],
 'hero':lambda:[F_(-.1,1.2,L='raise',R='hip',beard=True,**NU),C_((.4,1.95,.1),(.75,2.3,.1),.05,.1),F_(.7,.9,pose='kneel',flip=True,lean=-.3,**NU),TREE(-1.0)],
 'plough':lambda:[put_(beast,.62,0,.12,.72),put_(beast,.45,.08,-.1,.72),F_(-.75,1.0,L='work',R='work',rot=.7,lean=-.1,**S0_),C_((-.55,.95,.3),(-.15,.12,.3),.03,.05),C_((-.2,.2,.3),(.3,.72,.3),.03,.03),TREE(-1.15,2.0,1,8)],
 'chariot':lambda:[put_(beast,.6,0,.1,.85,kind='horse'),F_(-.55,.9,L='work',R='raise',y=.42,rot=.6,**S0_),lambda P: np.maximum(cone(P,(-.6,.38,.28),(-.6,.38,.36),.36,.36)[0],-(np.sqrt((P[:,0]+.6)**2+(P[:,1]-.38)**2)-.27)),C_((-.92,.38,.35),(-.28,.38,.35),.025,.025),C_((-.6,.06,.35),(-.6,.7,.35),.025,.025),B_((-.65,.72,.1),(.35,.18,.16))],
 'measure':lambda:[F_(-.2,1.12,L='work',R='hold',hair='cap',rot=.5,**SIT),B_((.55,.68,.12),(.45,.05,.22)),B_((.55,.32,.05),(.06,.32,.06)),put_(arcade,.65,1.15,-.1,.42,n=2)],
 'carver':lambda:[F_(-.55,1.08,L='work',R='raise',rot=.7,**S0_,**SIT),F_(.55,.7,L='hold',R='rest',y=.45,**NU),B_((.55,.23,.05),(.3,.22,.18)),put_(arcade,0,1.4,-.2,.4,n=5)],
 'painter':lambda:[F_(-.45,1.08,L='raise',R='hold',hair='cap',rot=.7,**SIT),B_((.6,1.25,.02),(.36,.6,.04),.01,.12),F_(.62,.5,L='pray',hair='veil',y=.85,z=.04),C_((.3,.05,.0),(.5,2.0,-.05),.03,.03),C_((.95,.05,.0),(.75,2.0,-.05),.03,.03)],
 'school':lambda:[F_(-.55,1.08,L='point',beard=True,rot=.4,**SIT),F_(.35,.7,L='hold',R='hold',flip=True,rot=.4,**SIT),F_(.85,.7,L='hold',flip=True,rot=.4,seed=4,**SIT),put_(arcade,.2,.5,-.25,.85,n=2)],
 'debate':lambda:[F_(-.5,1.1,L='raise',R='hold',dress='mantle',beard=True,rot=.5),F_(.5,1.1,L='point',R='hold',flip=True,rot=.5),rocks(0,.2,.3)],
 'tones':lambda:[F_(-.45,1.05,L='raise',R='work',rot=.4,**S0_,**SIT),B_((.5,.45,.12),(.3,.3,.18)),B_((.5,.9,.1),(.4,.05,.14),.01,.2),C_((.5,2.3,0),(.5,1.75,0),.03,.17),TREE(-1.1)]}
def crowd(rng,n,x0,x1,y=0.,z=.34,s=.68,**kw):
    """people close together; further ones are smaller, higher and flatter"""
    ch=lambda *a: str(rng.choice(a)); o=[]
    for i in range(n): x=x0+(x1-x0)*(i+.5)/n+rng.uniform(-.07,.07); k=dict(L=ch(*ARM),R=ch('rest','hold','hip','down','pray'),dress=ch('mantle','robe','robe','tunic'),beard=bool(rng.random()<.4),hair=ch('short','long','veil','cap'),flip=bool(rng.random()<.5),seed=int(rng.integers(99))); k.update(kw); o.append(F_(x,s*rng.uniform(.93,1.06),y=y,z=z+.05*(i%2)*min(1,s*1.5),**k))
    return o
def tent(x,y,z,s): return put_(lambda P: np.maximum(np.abs(P[:,0])-.55+P[:,1]*.55,np.maximum(-(np.abs(P[:,0])-.20+P[:,1]*.28),np.maximum(-P[:,1],np.abs(P[:,2])-.10)))*.7,x,y,z,s)
def house(x,y,z,w,h): return B_((x,y+h/2,z),(w/2,h/2,.06))
def gilt_square(k):
    """the ten squares of the east door, as they are read from left to right and from the top (Ghiberti 1425-52): only their large arrangement [L]; every figure is mine [E]"""
    rng=np.random.default_rng(700+k); g=lambda P:(P[:,1]-.02-.10*np.clip(.5-P[:,2],0,1)-.03*np.sin(3*P[:,0]+k))*.8; hill=lambda x,y,rx,ry,z=-.05: O_((x,y,z),(rx,ry,.16)); T_=lambda x,y,s,q=1: put_(tree,x,y,.0,s,h=2.1,seed=k*5+q); C=lambda *a,**q: crowd(rng,*a,**q); A=lambda x,y,s,n,z=.10: put_(arcade,x,y,z,s,n=n)
    if k==0: return [g,F_(-.95,.80,z=.34,L='out',dress='mantle',beard=True,hair='long'),F_(-.38,.62,z=.36,lean=1.05,L='rest',**SIT,**NU),F_(.28,.66,z=.28,L='pray',hair='long',**NU),F_(.62,.66,z=.34,L='out',dress='mantle',beard=True,flip=True),hill(.0,.35,1.5,.55)]+C(3,-.2,.5,y=.98,z=.10,s=.36,wings=True)+[F_(0,.44,y=1.72,z=.12,L='raise',dress='mantle',beard=True)]+C(4,-1.1,1.1,y=1.75,z=.06,s=.33,wings=True)+[F_(1.22,.66,z=.34,L='raise',**NU),F_(1.02,.62,z=.28,L='face',hair='long',flip=True,**NU),T_(-1.2,.8,.72),T_(.95,.85,.68,2)]
    if k==1: return [g,hill(-.7,.55,.95,.62),hill(.85,.7,.8,.95),put_(beast,-.15,0,.32,.50),put_(beast,-.28,.10,.20,.50),F_(-.95,.66,z=.34,L='work',R='work',rot=.7,**S0_),F_(.62,.66,z=.36,L='raise',lean=-.25,**S0_),F_(1.10,.60,z=.34,lean=.8,**S0_,**SIT),tent(-.95,1.02,.10,.55),F_(-.52,.42,y=1.02,z=.12,hair='veil'),F_(-.20,.40,y=1.0,z=.10,**SIT),F_(.55,.44,y=1.48,z=.08,pose='kneel',dress='tunic'),F_(1.10,.44,y=1.48,z=.08,pose='kneel',dress='tunic',flip=True),B_((.83,1.62,.06),(.13,.14,.06)),T_(.0,1.1,.55)]
    if k==2: return [g,lambda P:(np.maximum(np.abs(P[:,0]-.05)*1.02+(P[:,1]-.72)*.92-1.02,np.maximum(.72-P[:,1],np.abs(P[:,2]+.02)-.10))+.010*(np.sin(P[:,1]*42)>.3))*.6,B_((.05,1.10,.10),(.13,.17,.03))]+C(6,-.75,.85,y=.70,z=.20,s=.42)+[put_(beast,-1.05,.55,.16,.34),put_(beast,1.12,.55,.16,.34,True),F_(-1.05,.64,z=.36,lean=.9,beard=True,**SIT,**NU),tent(-1.1,.05,.22,1.05),F_(-.45,.66,z=.34),F_(-.12,.66,z=.32,L='point',flip=True),F_(.45,.66,z=.36,L='raise',beard=True,pose='kneel'),B_((.78,.22,.34),(.16,.22,.12)),F_(1.15,.68,z=.34,L='pray',flip=True)]
    if k==3: return [g,hill(.85,.85,.78,1.05),hill(-.8,.3,.9,.45),tent(-1.12,.42,.16,1.1)]+C(3,-.78,-.05,z=.34,s=.68,wings=True)+[F_(-1.18,.60,z=.36,pose='kneel',beard=True,L='pray'),T_(-.55,.62,.80),T_(-.08,.70,.78,2),T_(.28,.62,.74,3),F_(.72,.50,y=1.66,z=.10,L='raise',beard=True),F_(1.02,.36,y=1.70,z=.10,pose='kneel',dress='tunic'),F_(.50,.30,y=2.02,z=.06,wings=True),put_(beast,.55,0,.34,.45),F_(1.0,.60,z=.36,**SIT),F_(1.28,.60,z=.32,flip=True,**SIT)]
    if k==4: return [g,A(-.05,.28,1.12,3,.06),B_((-.05,1.95,.02),(1.05,.10,.10)),A(-1.18,.55,.80,1,.02),A(1.15,.55,.80,1,.02)]+C(4,-1.3,-.55,z=.34,s=.70,dress='robe',hair='long')+[F_(-.05,.70,z=.36,L='out',beard=True,dress='mantle'),F_(.28,.68,z=.32,L='rest',dress='tunic',flip=True),put_(beast,.55,0,.38,.28),F_(1.12,.66,z=.34,beard=True,L='hold',**SIT),F_(.82,.62,z=.34,pose='kneel'),F_(1.34,.66,z=.28,hair='veil',flip=True)]+C(4,-.6,.6,y=.55,z=.10,s=.40)
    if k==5:
        ring=lambda P: np.minimum.reduce([cone(P,(.25+.92*np.cos(a),.72,.05+.10*np.sin(a)),(.25+.92*np.cos(a),1.42,.05+.10*np.sin(a)),.045,.040)[0] for a in np.linspace(0,np.pi,8)]+[bx(P,(.25,1.56,.06),(1.02,.13,.13),.03),bx(P,(.25,1.72,.06),(1.08,.03,.16)),bx(P,(.25,.66,.04),(1.05,.05,.14))])
        return [g,ring]+C(7,-.55,1.05,y=.66,z=.16,s=.42)+C(8,-1.35,1.35,z=.34,s=.68)+[F_(-1.12,.44,y=1.20,z=.08,**SIT),F_(-.85,.44,y=1.10,z=.10,flip=True),B_((-1.05,1.05,.0),(.34,.12,.1)),put_(beast,-.05,0,.44,.34)]
    if k==6: return [g,hill(.62,.95,.85,1.15),hill(-.2,.5,.6,.6),F_(.72,.50,y=1.72,z=.10,L='raise',pose='kneel',beard=True),F_(.28,.40,y=2.05,z=.08,L='out',beard=True,wings=True),F_(.98,.42,y=1.25,z=.14,lean=.7,**SIT),T_(-1.15,.78,.80),T_(-.75,.85,.78,2),T_(-.35,.95,.66,3)]+C(5,-1.35,-.2,z=.32,s=.68)+C(5,.0,1.35,z=.36,s=.70,L='raise')+C(4,-.9,.1,y=.52,z=.16,s=.42)
    if k==7: return [g]+[B_((-1.1+i*.55,1.95+.06*np.sin(i*2.1),-.02),(.27,.26,.05)) for i in range(5)]+[B_((-1.1+i*.55,2.25+.06*np.sin(i*2.1),.0),(.10,.20,.07)) for i in range(5)]+[tent(-1.05,1.12,.08,.62),tent(-.35,1.20,.06,.58),tent(.35,1.15,.06,.58),tent(1.05,1.12,.08,.62)]+C(8,-1.2,1.2,y=1.10,z=.16,s=.34)+[B_((.15,.72,.14),(.34,.13,.08)),put_(beast,-.35,.50,.18,.36,kind='horse')]+C(4,.55,1.3,y=.55,z=.18,s=.44)+C(8,-1.35,1.35,z=.36,s=.64,L='raise')
    if k==8: return [g,hill(-.3,1.0,1.2,.55,-.08)]+[house(-.75+i*.36,1.55,.0,.24,.42+.22*((i*7)%3)) for i in range(5)]+[C_((.05,1.9,.02),(.05,2.35,.02),.10,.03),T_(1.2,.85,.72)]+C(6,-1.0,.8,y=.98,z=.12,s=.36)+C(7,-1.3,1.3,y=.42,z=.22,s=.50,L='raise')+[F_(.05,.56,z=.40,L='raise',dress='tunic',lean=-.2),F_(.55,.80,z=.38,lean=1.25,beard=True,dress='tunic'),F_(-1.15,.62,z=.38,L='point',beard=True),F_(-.7,.62,z=.36,L='raise',dress='tunic'),C_((-.9,.3,.42),(-.45,1.35,.34),.018,.018),C_((-.2,.35,.42),(.3,1.5,.32),.018,.018),C_((.8,.4,.40),(1.1,1.5,.30),.018,.018)]
    return [g,A(0,.50,1.18,1,.08),A(-.88,.45,.86,2,.03),A(.88,.45,.86,2,.03),B_((0,2.12,.02),(1.42,.05,.10)),lambda P: np.maximum(np.abs(P[:,0])*.55+P[:,1]-2.50,np.maximum(2.16-P[:,1],np.abs(P[:,2])-.08))*.8,B_((0,.28,.12),(.72,.05,.20)),B_((0,.14,.18),(.90,.05,.22)),F_(-.16,.66,y=.33,z=.28,L='hold',beard=True,dress='mantle'),F_(.17,.64,y=.33,z=.28,L='hold',hair='veil',flip=True,dress='mantle')]+C(4,-1.3,-.5,y=.50,z=.14,s=.52)+C(4,.5,1.3,y=.50,z=.14,s=.52)+C(4,-1.4,-.45,z=.38,s=.66)+C(4,.45,1.4,z=.38,s=.66)+[put_(beast,1.0,0,.46,.30,kind='horse')]
def scene(name,seed=0):
    """subjects of the hexagonal reliefs of the campanile (Andrea Pisano's shop about 1334-48, north side by Luca della Robbia 1437-39) and crowds for bronze doors; field about 2.6 wide, 2.4 high"""
    rng=np.random.default_rng(seed); ch=lambda *a: str(rng.choice(a))
    if name=='virtue': return [F_(0,1.05,L=ch('hold','raise','point'),R=ch('hold','work','rest','raise'),dress='mantle',hair=ch('veil','long','cap'),wings=bool(rng.random()<.35),seed=seed,**SIT),B_((0,.32,-.12),(.42,.3,.16)),B_((0,.03,.05),(.6,.05,.35)),B_((0,1.2,-.2),(.36,.7,.05))]
    if name=='quatre':   # Andrea Pisano's and Ghiberti's quatrefoils: two to four figures on a ledge
        n=int(rng.integers(2,5)); o=[B_((0,-.02,.15),(1.3,.05,.3))]
        for i in range(n): x=(i-(n-1)/2)*(.62 if n>2 else .8)+rng.uniform(-.06,.06); o.append(F_(x,rng.uniform(.92,1.05),z=.1*(i%2),L=ch(*ARM),R=ch('rest','hold','hip','down','pray'),dress=ch('robe','mantle','tunic','mantle'),pose=ch('stand','stand','stand','kneel','sit'),beard=rng.random()<.45,hair=ch('short','long','veil','cap'),flip=x>0,rot=rng.uniform(0,.7),seed=int(rng.integers(99))))
        o.append(put_(arcade,0,.55,-.28,.95,n=2) if rng.random()<.45 else TREE(rng.choice([-1,1])*.95,2.0,1,seed) if rng.random()<.6 else rocks(.9,.45,1.5,seed)); return o
    if name=='ten': return gilt_square(seed)
    if name=='paradise':   # Ghiberti's great squares: a crowd in front, small groups and a building or hills behind
        o=[lambda P:(P[:,1]-.02-.10*np.clip(.5-P[:,2],0,1))*.8]
        for i in range(9): o.append(F_(-1.55+i*.39+rng.uniform(-.09,.09),rng.uniform(.62,.72),z=.32+.06*(i%2),L=ch(*ARM),R=ch('rest','hold','hip','down','pray'),dress=ch('mantle','robe','tunic'),pose=ch('stand','stand','stand','stand','stand','kneel','sit'),beard=rng.random()<.4,hair=ch('short','long','veil','cap'),flip=bool(rng.random()<.5),rot=rng.uniform(-.6,.8),lean=rng.uniform(-.08,.08),seed=int(rng.integers(99))))
        for i in range(7): o.append(F_(rng.uniform(-1.5,1.5),rng.uniform(.34,.42),y=.62+.05*rng.random(),z=.02,L=ch(*ARM),flip=bool(rng.random()<.5),seed=int(rng.integers(99)),fine=False))
        if seed%2: o+= [put_(arcade,0,.75,-.14,1.15,n=3),B_((0,2.42,-.16),(1.3,.12,.06))]
        else: o+=[put_(tree,-1.2,.7,-.05,.95,h=2.3,seed=seed),put_(tree,1.05,.8,-.05,.9,h=2.2,seed=seed+1),put_(tree,.1,1.2,-.08,.7,h=2.0,seed=seed+2),rocks(-.6,.9,1.5,seed),rocks(.9,.7,1.25,seed+2)]
        return o
    return [ground(seed)]+SCENES[name]()
HEX={'W':['adam','eve','labour','tent','music','smith','noah'],'S':['stars','mason','medic','rider','loom','law','flight'],'E':['boat','hero','plough','chariot','measure'],'N':['carver','painter','school','debate','music','measure','tones']}
def carve(m,mat,g,z,depth,objs,width,y0,N=None,tint=None,smooth=1,gilt=False):
    """bas-relief over polygon g (xy). the scene is `width` units wide with its floor at y0 (in panel metres), pressed to `depth`"""
    x0,b,x1,t=g.bounds; W=x1-x0; Hh=t-b; k=W/width; N=N or(72 if m.cine else 26); nx=N; ny=max(4,int(round(N*Hh/W))); X=np.linspace(x0,x1,nx+1); Y=np.linspace(b,t,ny+1); XX,YY=np.meshgrid(X,Y); cx=(x0+x1)/2
    Q=np.c_[(XX.ravel()-cx)/k,(YY.ravel()-y0)/k]; zs=np.linspace(.62,-.18,15); Zz=np.full(len(Q),-.18); alive=np.arange(len(Q)); pv=None
    for i,zz in enumerate(zs):
        P=np.c_[Q[alive],np.full(len(alive),zz)]; d=np.full(len(alive),9.)
        for o in objs: d=np.minimum(d,o(P))
        hit=d<0
        if i==0: Zz[alive[hit]]=zz
        else: a=pv[hit]; f=a/np.maximum(a-d[hit],1e-6); Zz[alive[hit]]=zs[i-1]+(zz-zs[i-1])*f
        alive=alive[~hit]; pv=d[~hit]
        if not len(alive): break
    Z=(Zz.reshape(ny+1,nx+1)+.18)/.8
    for _ in range(smooth): Z[1:-1,1:-1]=.6*Z[1:-1,1:-1]+.1*(Z[2:,1:-1]+Z[:-2,1:-1]+Z[1:-1,2:]+Z[1:-1,:-2])
    G=np.stack([XX,YY,z+depth*Z],2); du=np.gradient(G,axis=1); dv=np.gradient(G,axis=0); Nn=np.cross(du,dv).reshape(-1,3); V=G.reshape(-1,3); c=nx+1; i=(np.arange(ny)[:,None]*c+np.arange(nx)).ravel(); F=np.concatenate([np.c_[i,i+1,i+1+c],np.c_[i,i+1+c,i+c]])
    if abs(g.area-W*Hh)>1e-6: ce=V[F].mean(1); F=F[shapely.contains_xy(g.buffer(W/N*.6),ce[:,0],ce[:,1])]; u,inv=np.unique(F,return_inverse=True); F=inv.reshape(-1,3); V=V[u]; Nn=Nn[u]
    if gilt:      # dirt only where the ground lies deeper than what is round it
        W_=Z.copy()
        for _ in range(max(2,N//18)): W_[1:-1,1:-1]=(W_[1:-1,1:-1]+W_[2:,1:-1]+W_[:-2,1:-1]+W_[1:-1,2:]+W_[1:-1,:-2])/5
        k_=np.clip(.90+(Z-W_)*3.2-.22*np.clip(.16-Z,0,1)/.16,.34,1.1).ravel(); k_=k_ if len(k_)==len(V) else k_[u]; m.add(mat,V,F,Nn,np.c_[V[:,0],V[:,1]],k_[:,None]*np.ones(3)); return
    dark=np.clip(.62+.6*((V[:,2]-z)/depth),.62,1.1)[:,None]*(np.ones(3) if tint is None else np.asarray(tint)); m.add(mat,V,F,Nn,np.c_[V[:,0],V[:,1]],dark)      # soot and dirt stay in the hollows
def nets(m,mat,f,lo,hi,cell,tint=None):
    """surface nets: smooth closed mesh of a distance function"""
    ax=[np.arange(a-cell,b+2*cell,cell) for a,b in zip(lo,hi)]; n=[len(a) for a in ax]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3); D=f(P).reshape(n)
    off=np.array([(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]); C=np.stack([D[i:n[0]-1+i,j:n[1]-1+j,k:n[2]-1+k] for i,j,k in off],-1); act=(C.min(-1)<0)&(C.max(-1)>=0); I=np.argwhere(act); cc=C[act]; off=off.astype(float)
    s=np.zeros((len(I),3)); w=np.zeros(len(I))
    for a in range(8):
        for b in range(a+1,8):
            if np.abs(off[a]-off[b]).sum()!=1: continue
            da,db=cc[:,a],cc[:,b]; x=(da<0)!=(db<0); t=np.where(x,da/np.where(x,da-db,1),0); s+=x[:,None]*(off[a]+t[:,None]*(off[b]-off[a])); w+=x
    V=(I+s/w[:,None])*cell+[ax[0][0],ax[1][0],ax[2][0]]; idx=np.full(act.shape,-1); idx[act]=np.arange(len(I)); F=[]
    for d in range(3):
        u,v=(d+1)%3,(d+2)%3; sl=[slice(1,-1)]*3; sl[d]=slice(0,n[d]-1); A=D[tuple(sl)]; sl2=list(sl); sl2[d]=slice(1,n[d]); B=D[tuple(sl2)]
        for sg in(0,1):
            q=np.argwhere(((A<0)&(B>=0)) if sg==0 else ((A>=0)&(B<0))); q[:,u]+=1; q[:,v]+=1
            def g(du,dv): r=q.copy(); r[:,u]-=du; r[:,v]-=dv; return idx[r[:,0],r[:,1],r[:,2]]
            a,b,c_,e=g(1,1),g(0,1),g(0,0),g(1,0); F+= [np.c_[a,b,c_],np.c_[a,c_,e]] if sg==0 else [np.c_[a,c_,b],np.c_[a,e,c_]]
    F=np.concatenate(F); F=F[(F>=0).all(1)]; h=cell*.5; E=np.eye(3); Nn=np.stack([f(V+E[i]*h)-f(V-E[i]*h) for i in range(3)],1); m.add(mat,V,F,Nn,np.c_[V[:,0]+V[:,2],V[:,1]],tint)
def carved(m,x,y,z,h=2.0,mat='marble_aged',ry=0,cell=None,tint=None,**k):
    """free-standing carved figure"""
    s=h/1.82; cell=cell or(.028 if m.cine else .05); a=(k.get('L'),k.get('R')); w=1.05 if k.get('wings') else .68 if 'out' in a or 'point' in a else .46
    with m.push(T(x,y,z),RY(ry),S(s)): nets(m,mat,lambda P: np.minimum(figure(P,**k),bx(P,(0,-.02,.02),(.3,.05,.27),.02)),(-w,-.08,-.4),(w,2.0 if 'raise' in a else 1.86,.62),cell,tint)
if __name__=='__main__':   # quick look: shaded sheet of all scenes
    import sys; from PIL import Image
    L=np.array([-.55,.6,.58]); out=[]; names=[(n,0) for n in SCENES]+[('virtue',i) for i in(1,2,3)]+[('quatre',i) for i in(1,2,3,4)]+[('paradise',1),('paradise',2)]
    for n,s in names:
        m=Mesh(-1); carve(m,'x',sbox(0,0,1,1),0,.16 if n!='paradise' else .2,scene(n,s),3.4 if n=='paradise' else 2.7,.07,N=150); P,Nn,_,C,_=m.d['x'][0]; v=(np.clip(Nn.reshape(151,151,3)@L,0,1)*.85+.15)*C.reshape(151,151,3)[:,:,0]; out.append(np.uint8(255*np.clip(v[::-1],0,1)**.6))
    while len(out)%8: out.append(out[0]*0)
    Image.fromarray(np.vstack([np.hstack(out[i:i+8]) for i in range(0,len(out),8)])).save(sys.argv[1])
