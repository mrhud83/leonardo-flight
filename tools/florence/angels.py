"""More statues for the doors of the cathedral and the Baptistery, made like those of statues.py: angels with real feathered wings, Madonnas, kneeling and lying figures.
python3 angels.py [names...]"""
from statues import *
KN=dict(upperleg01_R='d:.06,-1,.10',lowerleg01_R='d:.02,-.16,-1',upperleg01_L='d:.16,-.30,1',lowerleg01_L='d:.04,-1,-.10',spine03='x4')      # down on the right knee
KN2=dict(upperleg01_R='d:.08,-1,.16',lowerleg01_R='d:.02,-.12,-1',upperleg01_L='d:.10,-1,.22',lowerleg01_L='d:.03,-.10,-1',spine03='x3')   # on both
FLY=dict(root='x24',upperleg01_R='d:.08,-1,.05',lowerleg01_R='d:.02,-.75,-.75',upperleg01_L='d:.10,-1,.42',lowerleg01_L='d:.03,-.8,-.65',foot_L='x30',foot_R='x30')
PRAY=arm('L','.20,-1,.20','-.50,.55,1','-.25,1,.45',60)|arm('R','.20,-1,.20','-.50,.55,1','-.25,1,.45',60)
OUT_=lambda sd: arm(sd,'1,.10,.25','.9,.45,.35','.9,.35,.3',20)
DOWN=lambda sd: arm(sd,'.50,-.85,.45','.45,-.70,.75','.4,-.7,.7',10)
CROSS=arm('L','.20,-1,.10','-.75,-.35,.75','-.8,-.4,.3',20)|arm('R','.22,-1,.12','-.75,-.20,.8','-.8,-.3,.3',20)
def wings(s,up=.55,out=.62,back=.35,L=1.0,seed=0,k=STONE):
    """two feathered wings: an arm of bone, long flight feathers that fan from it, two rows of coverts over them. Every feather is a bent blade with a keel"""
    rng=np.random.default_rng(seed+9); F_=s.frame('spine02'); c0=s.j('spine01')
    for sd in(-1,1):
        a=c0+F_@np.array([sd*.055,.02,-.095]); X=F_@np.array([sd,0,0]); Y=F_@np.array([0,1,0]); Z=F_@np.array([0,0,1]); dr=lambda x,y,z: X*x+Y*y+Z*z
        el=a+L*(dr(out*.42,up*.62,-back*.75)); wr=el+L*(dr(out*.30,up*.30,-.02)); tp=wr+L*dr(.05,.05,.02); B_=np.array([a,(a+el)/2+Z*-.02,el,(el+wr)/2+Y*.02,wr,tp]); s.tube(B_,np.array([.030,.036,.034,.030,.026,.008])*L,1.,k,9)
        u_=np.linspace(0,1,len(B_)); at=lambda u: np.array([np.interp(u,u_,B_[:,i]) for i in range(3)]); nrm=np.cross(wr-a,-Y); nrm/=np.linalg.norm(nrm); nrm=nrm*np.sign(nrm@Z) if abs(nrm@Z)>1e-6 else nrm
        for row,(n,l0,l1,w,lay,u0) in enumerate(((17,.62,.98,.052,.000,.04),(15,.34,.46,.044,.016,.02),(13,.19,.26,.038,.030,.0),(11,.10,.14,.032,.042,.0))):
            for i in range(n):
                t=i/(n-1); u=u0+(.99-u0)*t; o=at(u); ln=(l0+(l1-l0)*t**1.3)*(1-.25*max(0,t-.86)/.14)*L*rng.uniform(.95,1.05); tilt=.16+.10*t+.30*max(0,t-.72)/.28+rng.normal(0,.018)
                d=-Y*np.cos(tilt)+X*np.sin(tilt)*(1 if t>.3 else .7)-Z*.10; d/=np.linalg.norm(d); sdv=np.cross(nrm,d); sdv/=np.linalg.norm(sdv); G=[]; m=9 if row==0 else 7
                for q in np.linspace(0,1,m):
                    wd=w*L*(.50+.5*np.sin(pi*min(1,q*1.15+.12))) *(1 if q<.80 else np.sqrt(max(.0,1-((q-.80)/.205)**2))); bend=nrm*(lay+.05*ln*np.sin(q*pi*.9)*(1 if row else 1.4)-.035*ln*q*q)+nrm*.004*(i%2)
                    G.append([o+d*ln*q+bend+sdv*(x*wd)+nrm*(.007*(1-abs(x))-.004*abs(x)) for x in(-1,-.5,0,.5,1)])
                G=np.array(G); s.sheet(G if sd>0 else G[:,::-1],float(rng.uniform(.93,1.0)),k); 
                if row==0: s.sheet(G[:,::-1]-nrm*.010 if sd>0 else G-nrm*.010,.9,k)
def child_on(s,sd='L',h=.66,ry=-30,off=(0,.03,.02),pose=None):
    """the child sits on the forearm"""
    k=Statue('_k',3,head=1.0,hand=1.0,age=0,child=1.0,height=h); k.stand(P(**SIT_,**(pose or (SPEAK('R')|HOLD('L'))),head='y-10')); k.body(sub=1); k.locks(150,.03,.007,curl=1.2); R=rot((0,1,0),ry); e=s.j('lowerarm01.'+sd); w=s.j('wrist.'+sd); o=(e+w)/2+np.array(off)-R@(k.j('upperleg01.L')+k.j('upperleg01.R'))/2+[0,.05,0]
    for q in k.parts: q['V']=q['V']@R.T+o; s.parts.append(q)
def standard(s,sd):
    """the staff of the standard of the Resurrection, white with a red cross (here the cross is cut)"""
    s.staff(sd,top=2.10,cross=True)
W=lambda *f,**k: (lambda s: ([g(s) for g in f],wings(s,**k)))
AN=dict(old=0,hair=.075,long=.10,curl=1.5,plinth=False,pleats=24)
def lying(name,seed,base=True):
    """laid on her back on a draped bed: folds of a standing figure, as on the tombs of the time"""
    s=saint(name,seed,dict(root='z0',upperleg01_R='d:.05,-1,.03',upperleg01_L='d:.05,-1,.06',lowerleg01_L='d:.0,-1,-.04',lowerleg01_R='d:.0,-1,-.02',**CROSS),sex='female',old=.1,bald=True,dress='cloak',head='x10 y-6',extra=veil,plinth=False)
    R=rot((0,0,1),90)@rot((0,1,0),-62)      # head to the left of the viewer, a little turned out to him
    for q in s.parts: q['V']=q['V']@R.T+[.95,.30,0]
    x=np.linspace(-1.02,1.02,60); rows=[]
    for y,z in((.30,-.30),(.31,.0),(.305,.22),(.27,.285),(.20,.30),(.10,.305),(0,.30)): f=(.30-y)/.30; rows.append(np.c_[x,np.full(60,y-.035*np.exp(-((z)/.2)**2)*(y>.25)),z+f*.028*np.sin(x*23+.8*np.sin(x*5))+f*.012*np.sin(x*41)])
    s.sheet(np.array(rows),1.,STONE); s.add(*pillow(),1.,STONE); return s
def pillow():
    a=np.linspace(-pi,pi,20,endpoint=False); G=np.array([np.c_[-.82+.20*r*np.sign(np.cos(a))*np.abs(np.cos(a))**.6,np.full(20,y),.0+.26*r*np.sign(np.sin(a))*np.abs(np.sin(a))**.6] for y,r in((.30,.4),(.31,.95),(.36,1.05),(.41,.95),(.44,.5),(.442,.02))]); n,m=G.shape[:2]; i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); q=np.c_[(i*m+j).ravel(),(i*m+(j+1)%m).ravel(),((i+1)*m+(j+1)%m).ravel(),((i+1)*m+j).ravel()]; return G.reshape(-1,3),q[:,::-1]
def baptised():
    s=Saint('baptised',95,old=.25,age=.25) if False else Saint('baptised',95,age=.25); s.stand(P(root='z3',upperleg01_R='d:.09,-1,.02',upperleg01_L='d:.12,-1,.20',lowerleg01_L='d:.05,-1,-.14',head='x16 y6',**PRAY)); s.body(); w=s.j('spine05')[1]; s.refield(); s.skirt(1.,w-.04,w-.42,full=1.5,pleats=14,flare=.02,kind=STONE,steps=160,seed=4); s.belt(w-.05,1.,w=.05,kind=STONE); s.locks(300,.10,curl=.7,beard=.06,long=.17,seed=5)
    a=np.linspace(-pi,pi,64,endpoint=False); G=[]      # the river heaped round his legs
    for y,r in((0,.62),(.10,.58),(.22,.50),(.33,.42),(.40,.32),(.42,.10),(.42,.01)): G.append(np.c_[np.cos(a)*r*(1+.05*np.sin(a*3+y*9))*.95,y+.018*np.sin(a*9+y*30)+.010*np.sin(a*17),np.sin(a)*r*.62]) 
    s.sheet(np.array(G)[:,::-1],1.,STONE,wrap=True); return s
NEW=dict(
 angel_kneel=S_('angel_kneel',101,dict(KN,**PRAY),head='x8 y-6',extra=W(up=.62,out=.50),**AN),
 angel_bronze=S_('angel_bronze',121,dict(KN,**PRAY),head='x10 y6',extra=W(up=.58,out=.46,seed=7,k=1),**AN),      # marble, wings of bronze (Canonici door)
 angel_pray=S_('angel_pray',102,dict(CP,**PRAY),head='x10 y8',extra=W(up=.50,out=.44,back=.40,seed=1),**AN),
 angel_scroll=S_('angel_scroll',103,dict(CM,**SPEAK('R'),**HOLD('L')),head='y18 x6',extra=W(lambda s:s.scroll('L',.55),up=.55,out=.46,seed=2),**AN),
 angel_curtain=S_('angel_curtain',104,dict(CP,**OUT_('R'),**HANG('L')),head='y-20 x6',extra=W(up=.52,out=.50,seed=3),**AN),
 angel_fly=S_('angel_fly',105,dict(FLY,**UP_('R'),**arm('L','.45,-.55,.6','.1,.3,1','.1,.4,1',20)),head='x-22 y12',extra=W(up=.50,out=.75,back=.30,seed=4),**AN),
 angel_horn=S_('angel_horn',106,dict(FLY,**arm('R','.35,-.55,.75','-.15,.75,.8','-.1,.9,.5',40),**arm('L','.35,-.45,.85','-.10,.65,.9','-.1,.8,.5',40)),head='x-18',extra=W(lambda s:s.tube([s.at('R')+[.0,.02,.03],s.at('R')+[-.02,.10,.22],s.at('R')+[-.03,.20,.44]],[.010,.014,.048],1.,STONE,12),up=.60,out=.62,back=.30,seed=5),**AN),
 madonna_stand=S_('madonna_stand',107,dict(CP,**HOLD('L'),**arm('R','.24,-1,.20','-.45,.30,1','-.5,.3,.7',10)),sex='female',old=0,bald=True,dress='cloak',head='y16 x6',extra=lambda s:(child_on(s),veil(s)),plinth=False),
 madonna_glass=S_('madonna_glass',108,dict(arm('R','.34,-1,.22','-.35,.15,1','-.4,.1,.8',0)|HOLD('L')),sit=True,sex='female',old=0,bald=True,dress='cloak',head='y10 x8',extra=lambda s:(child_on(s,'L',.74,-14,(0,.02,.05)),veil(s)),plinth=False),
 assunta=S_('assunta',109,dict(root='z2',**DOWN('L'),**BREAST('R')),sit=True,sex='female',old=0,bald=True,dress='cloak',head='y24 x14',extra=lambda s:(s.refield(),s.headcloth(1.,w=.52,l=.5,kind=STONE)),plinth=False),
 thomas_kneel=S_('thomas_kneel',110,dict(KN2,**UP_('L'),**arm('R','.45,-.2,.9','.1,.8,.8','.1,.9,.5',30)),old=.1,hair=.09,long=.12,curl=1.1,head='x-30 y10',plinth=False),
 reparata=S_('reparata',111,dict(CM,**HOLD('R'),**arm('L','.34,-1,.16','.10,.35,1','.1,.5,.8',40)),sex='female',old=0,long=.24,hair=.12,curl=.6,head='y-14',extra=lambda s:(crown(s),s.staff('L',top=2.05,cross=True)),plinth=False),
 hope=S_('hope',112,dict(CP,**PRAY),sex='female',old=0,long=.16,hair=.12,curl=.5,head='x-16 y-10',extra=W(up=.48,out=.42,seed=6),plinth=False),
 charity=S_('charity',113,dict(CM,**HOLD('L'),**arm('R','.30,-1,.12','-.10,.10,1','-.1,.2,.9',0)),sex='female',old=.1,bald=True,dress='cloak',head='y12 x8',extra=lambda s:(child_on(s),s.headcloth(1.,w=.6,l=.6,kind=STONE)),plinth=False),
 faith=S_('faith',114,dict(CP,**SPEAK('R'),**HOLD('L')),sex='female',old=0,long=.20,hair=.12,curl=.5,head='y8',extra=lambda s:(s.book('L'),s.tube([s.at('R')+[0,-.09,.03],s.at('R')+[0,.0,.03],s.at('R')+[0,.02,.03],s.at('R')+[0,.13,.03]],[.045,.014,.014,.055],1.,STONE,16)),plinth=False),
 dormition=lambda: lying('dormition',115),
 baptised=baptised,
 baptiser=S_('baptiser',116,dict(CM,**arm('R','.80,-.05,.55','.55,.50,.85','.5,.2,.9',0),**HANG('L')),old=.45,beard=.13,long=.16,hair=.12,curl=1.1,head='y-10 x12',hem=.32,side=-1,plinth=False),
 angel_cloth=S_('angel_cloth',117,dict(CP,**arm('L','.24,-1,.24','-.30,.02,1','-.3,.1,1',0),**arm('R','.24,-1,.24','-.30,.02,1','-.3,.1,1',0)),head='y14 x10',extra=W(lambda s:[s.sheet(np.array([[ (s.at('L')*(1-u)+s.at('R')*u)+[.05*(1-2*u),.03-.50*v-.03*np.sin(u*pi)*(1-v)*2,.02+.04*np.sin(u*17)*(v+.15)+.03*(1-v)] for u in np.linspace(0,1,26)] for v in np.linspace(0,1,16)])[:,::k],1.,STONE) for k in(1,-1)],up=.50,out=.44,seed=7),**AN),
 mourner=S_('mourner',118,dict(CP,**CHIN('R'),**arm('L','.16,-1,.14','-.9,-.05,.7','-1,.0,.4',0)),old=.8,beard=.13,hair=.07,head='x22 y12',plinth=False),
 mourner_young=S_('mourner_young',119,dict(CM,**PRAY),old=0,hair=.09,long=.13,curl=.9,head='x24 y-16',plinth=False,side=-1),
 mourner_book=S_('mourner_book',120,dict(CP,**HOLD('L'),**HOLD('R')),old=.95,beard=.17,hair=.05,bald=True,head='x18 y-4',extra=lambda s:s.book('L',(.17,.23,.05),-30,True),plinth=False),
)
if __name__=='__main__':
    for n in sys.argv[1:] or NEW:
        t=time.time()
        if len(sys.argv)<2 and os.path.exists(OUT+n+'.npz'): continue
        try: s=NEW[n](); s.show(box=(-1.1,-.12,1.1,2.3) if n!='dormition' else (-1.2,-.1,1.2,1.3),size=(440,460)); w='angel' in n or n=='hope'; print(n,s.save(70000 if w else 52000,5200 if w else 3600),round(time.time()-t),flush=True)
        except Exception as e: import traceback; traceback.print_exc(); print('FAILED',n,flush=True)
