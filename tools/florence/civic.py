"""Figures of Piazza della Signoria in April 1505: Donatello's bronze David (court of the palace since 1495) and the seated Virtues of the Loggia (1383-91).
python3 civic.py [names...] -> /home/user/data/florence/statues/<name>.npz, as statues.py. Made from a posed anatomical body (MakeHuman, CC0); no scan, no photograph is used as source"""
from statues import *
def head_ring(s,dy,out):
    """outline of the head at a height dy over the eyes: points, frame of the head"""
    H=s.frame('head'); hd=np.unique(BO[(wHEAD[BO]>.9).all(1)]); c=s.j('head'); P_=(s.X[hd]-c)@H; ey=((s.j('eye.L')+s.j('eye.R'))/2-c)@H; y0=ey[1]+dy; q=P_[np.abs(P_[:,1]-y0)<.015]; q=q[np.abs(q[:,0])<.1]; mid=(q[:,[0,2]].max(0)+q[:,[0,2]].min(0))/2; th=np.linspace(-pi,pi,72,endpoint=False); D=np.c_[np.sin(th),np.cos(th)]; return H,c,y0,mid,th,D,((q[:,[0,2]]-mid)@D.T).max(0)+out
def leaf_(s,o,d,n,L,k,w=.34):
    """one leaf: root o, along d, face n"""
    sd=np.cross(d,n); u=np.linspace(0,1,6); G=np.array([[o+d*L*q+sd*L*w*np.sin(pi*min(1,q*.94+.05))**.8*x+n*(.10*L*np.sin(q*2.4)-.06*L*abs(x)) for x in(-1,-.4,0,.4,1)] for q in u]); s.sheet(G,1.,k)
def david_bronze():
    """Donatello, about 1440, 1.58 m: a slight boy in a hat wound with laurel and high open boots; weight on the right leg, left foot on the head of Goliath, sword in the right hand with its point down, left hand on the hip with the stone"""
    s=Saint('david_bronze',61,age=0,muscle='min',weight=('min',.35),head=1.04,hand=1.02)
    s.stand(P(root='z7 y-4',spine05='z-5',spine03='z-7 x-1',spine01='z-4',neck01='y8 z3 x6',head='y10 x16 z4',upperleg01_R='d:.10,-1,-.02 t:-8',lowerleg01_R='d:.02,-1,-.02',upperleg01_L='d:.22,-1,.62 t:24',lowerleg01_L='d:.02,-1,-.30',foot_L='x-4 y10',**arm('R','.42,-1,-.06','.16,-1,.44','.0,-1,.34',-30),**arm('L','.72,-1,-.42','-.75,-.55,.60','-1,-.15,.2',50),clavicle_R='z3',clavicle_L='z-3',fist='R')|{f'finger{i}-{k}.L':'Z-30' for i in(2,3,4,5) for k in(1,2)})
    s.body(sub=2)
    # open boots to under the knee, their cuffs of leaves, toes bare
    y=s.V0[:,1]; kn=s.J0['lowerleg01.L____head'][1]; foot=s.j('foot.L')
    for sg in(1,-1):
        V,Q,A=s.suit((wFOOT+wLEG>.5)&(y<kn-.05)&(s.V0[:,0]*sg>0)&~((y<.05)&(s.V0[:,2]>.075)),2,.010); V=V+normals(V,tris(Q))*(.0014*np.sin(V[:,1]*120+V[:,0]*40+4*np.sin(V[:,2]*30)))[:,None]; s.add(V,Q,1.,STONE)
        b='L' if sg>0 else 'R'; k=s.j('lowerleg01.'+b); f=s.j('foot.'+b); ax=(k-f)/np.linalg.norm(k-f); o=f+(k-f)*.86; th=np.linspace(-pi,pi,15,endpoint=False); e1=np.cross(ax,[0,0,1]); e1/=np.linalg.norm(e1); e2=np.cross(e1,ax)
        for t in th: d=e1*np.sin(t)+e2*np.cos(t); leaf_(s,o+d*.058,ax*.95+d*.22,d,.075,STONE,.30)
    s.refield(); s.locks(430,.085,.0095,curl=.9,seed=7,fringe=.05,long=.24)
    # the hat: low crown, broad brim turned up, a wreath of laurel round it
    H,c,y0,mid,th,D,R=head_ring(s,.052,.016); G=[]
    for r,h in((0,.006),(.012,-.006),(.050,.0),(.078,.020),(.082,.026),(.050,.010),(.014,.014),(.010,.040),(-.008,.078),(-.045,.102),(-.085,.108),(-.2,.109)): q=np.maximum(R+r,.002); G.append(np.c_[mid[0]+D[:,0]*q,np.full(72,y0+h)+.010*np.cos(th*2)*(r>.02),mid[1]+D[:,1]*q])
    s.sheet(np.array(G)@H.T+c,1.,STONE,wrap=True); rg=np.random.default_rng(5)
    for i in range(46):
        a=i/46*2*pi-pi; j=int((a+pi)/(2*pi)*72)%72; d=np.array([np.sin(a),0,np.cos(a)]); t=np.array([np.cos(a),0,-np.sin(a)])*(1 if a>0 else -1); o=np.array([mid[0],y0+.020+.020*(i%3),mid[1]])+d*(R[j]+.018+.004*(i%2)); dd=-t*.9+np.array([0,rg.uniform(-.2,.55),0])+d*.25; dd/=np.linalg.norm(dd); leaf_(s,o@H.T+c,dd@H.T,d@H.T,rg.uniform(.046,.060),GOLD,.24)
    # sword: pommel and hilt in the hand, long blade to the ground
    h=s.at('R'); tip=np.array([h[0]-.05,.015,h[2]+.16]); ax=(tip-h)/np.linalg.norm(tip-h); sd=np.cross(ax,[1,0,0]); sd/=np.linalg.norm(sd); s.tube([h-ax*.13,h-ax*.11,h-ax*.085],[.014,.026,.014],1.,STONE,12); s.tube([h-ax*.09,h+ax*.07],.0135,1.,STONE,10); s.tube([h+ax*.07-sd*.10,h+ax*.085,h+ax*.07+sd*.10],[.015,.012,.015],1.,STONE,10); s.tube([h+ax*.08,tip-ax*.10,tip],[.026,.021,.002],1.,STONE,10,flat=.26,side=sd)
    h=s.at('L'); s.tube([h+[0,-.02,.035],h+[0,.0,.045],h+[0,.02,.04]],[.012,.024,.012],1.,STONE,10)      # the stone
    # Goliath's head, bearded, in a winged helmet, lying under the left foot; its wing runs up the inside of the right leg
    g=Statue('_g',62,age=.45,head=1.25); g.stand(P()); g.body((wHEAD>.5),sub=1); g.locks(150,.06,.011,beard=.10,curl=1.0,seed=3,top=False); hc=g.j('head')+[0,.07,.02]; R_=rot((0,1,0),30)@rot((1,0,0),-72); z=foot+[-.01,-.075,.05]
    u=np.linspace(0,1,9); a=np.linspace(-pi,pi,40,endpoint=False); cap=np.array([np.c_[np.sin(a)*(.118*np.cos(q*1.5))*1.02,np.full(40,.045+.115*np.sin(q*1.5)),np.cos(a)*.142*np.cos(q*1.5)-.012] for q in u]); g.sheet(np.vstack([np.array([np.c_[np.sin(a)*.136,np.full(40,.040),np.cos(a)*.160-.012]]),cap])+hc,1.,STONE,wrap=True)
    lo=min(((p['V']-hc)@R_.T+z)[:,1].min() for p in g.parts); z=z+[0,max(0,.004-lo),0]
    for p in g.parts: p['V']=(p['V']-hc)@R_.T+z; p['k']=STONE; s.parts.append(p)
    w0=z+np.array([-.10,.02,-.05]); hp=s.j('upperleg01.R')+[.045,-.10,-.02]
    for i in range(6): a_=w0+[.01*i,0,-.016*i]; e=w0*(1-(.52+.10*i))+hp*(.52+.10*i)+[.0,0,-.03]; m_=(a_+e)/2+[.02,0,-.03]; s.tube([a_,(a_+m_)/2+[.01,0,-.012],m_,(m_+e)/2,e],[.014,.020,.018,.013,.003],1.,STONE,8,flat=.35)
    # round wreath as a base
    a=np.linspace(0,2*pi,64,endpoint=False); cx=np.array([.06,0,.04]); s.base(.285,.035)
    for i in range(64):
        for q in(-1,1): d=np.array([np.cos(a[i]),0,np.sin(a[i])]); t=np.array([-d[2],0,d[0]]); dd=t*.9+d*.45*q+np.array([0,.12,0]); leaf_(s,np.array([0,-.004,.03])+d*[.292,1,.262],dd/np.linalg.norm(dd),np.array([0,.8,0])+d*.6,.05,STONE,.26)
    return s
def tb(s,P_,r,n=10,**k): return s.tube(np.array(P_,float),r,1.,STONE,n,**k)
def goblet(s,c): tb(s,[c+[0,-.10,0],c+[0,-.09,0],c+[0,-.075,0],c+[0,-.01,0],c+[0,.02,0],c+[0,.07,0],c+[0,.10,0]],[.05,.05,.014,.014,.038,.055,.060],16)
def fortitude(s):
    """shield on her left knee, a column held against the right shoulder"""
    k=s.j('lowerleg01.L'); x=np.linspace(-1,1,15); t=np.linspace(0,1,18); G=np.array([[(k[0]+.01+a*.165*(1-np.clip(.55-q,0,1)**2*3.0),k[1]-.20+q*.50,k[2]+.13-.05*a*a-.06*q) for a in x] for q in t]); s.sheet(G,1.,STONE); B2=G-[0,0,.025]; p=s.sheet(B2,1.,STONE); p['F']=p['F'][:,::-1]; E_=np.vstack([G[:,0],G[-1],G[::-1,-1],G[0,::-1]]); s.sheet(np.array([E_,E_-[0,0,.025]]),1.,STONE); tb(s,[k+[.01,.06,.125],k+[.01,.06,.145],k+[.01,.06,.16]],[.06,.045,.005],14)
    h=s.at('R'); tb(s,[h+[-.02,-.42,.02],h+[-.02,-.38,.02],h+[-.02,-.37,.02],h+[-.02,.34,.0],h+[-.02,.35,.0],h+[-.02,.42,.0]],[.075,.075,.055,.050,.070,.085],18)
def temperance(s):
    """pours from one vessel into another"""
    a,b=s.at('R')+[0,.03,.04],s.at('L')+[0,.0,.05]; d=np.array([.75,.35,0.]); d/=np.linalg.norm(d); tb(s,[a-d*.10,a-d*.05,a+d*.02,a+d*.07,a+d*.10],[.035,.055,.050,.026,.034],14); goblet(s,b); tb(s,[a+d*.10,a+d*.13+[.01,-.03,0],b+[0,.06,0]],[.010,.008,.006],6)
def justice(s):
    """sword upright in the right hand, scales in the left"""
    h=s.at('R')+[0,0,.02]; tb(s,[h+[0,-.12,0],h+[0,-.10,0],h+[0,-.08,0],h+[0,.06,0]],[.01,.022,.011,.012]); tb(s,[h+[-.10,.06,0],h+[.10,.06,0]],.012); tb(s,[h+[0,.06,0],h+[0,.60,.0],h+[0,.70,0]],[.024,.020,.002],10,flat=.3,side=(1,0,0))
    l=s.at('L')+[0,-.02,.04]; tb(s,[l+[0,.02,0],l+[0,-.06,0]],.006,6); tb(s,[l+[-.13,-.06,0],l+[.13,-.06,0]],.008,6)
    for q in(-1,1): e=l+[q*.13,-.06,0]; [tb(s,[e,e+[v*.05,-.18,w*.04]],.0035,5) for v,w in((-1,0),(1,0),(0,1))]; tb(s,[e+[0,-.20,0],e+[0,-.192,0],e+[0,-.176,0]],[.02,.045,.060],14)
def prudence(s):
    """looks into a round mirror; a snake in the other hand"""
    c=s.at('L')+[0,.11,.03]; tb(s,[c+[0,-.14,0],c+[0,-.06,0]],.010,8); a=np.linspace(-pi,pi,28,endpoint=False); s.sheet(np.array([np.c_[c[0]+np.sin(a)*r,c[1]+np.cos(a)*r,np.full(28,c[2]+z)] for r,z in((.075,-.012),(.088,-.006),(.088,.010),(.076,.014),(.072,.006),(.001,.006))]),1.,STONE,wrap=True); s.sheet(np.array([np.c_[c[0]-np.sin(a)*r,c[1]+np.cos(a)*r,np.full(28,c[2]-.012)] for r in(.075,.001)]),1.,STONE,wrap=True)
    h=s.at('R')+[0,0,.02]; t=np.linspace(0,1,44); tb(s,np.c_[h[0]+.05*np.sin(t*15)*(.3+t),h[1]-.26+.52*t,h[2]+.03*np.cos(t*15)],np.interp(t,[0,.15,.85,.92,1],[.004,.013,.016,.020,.008]),9)
def faith_(s): h=s.at('L')+[0,0,.02]; goblet(s,s.at('R')+[0,.03,.02]); tb(s,[h+[0,-.30,0],h+[0,.38,0]],.018,8); tb(s,[h+[-.13,.20,0],h+[.13,.20,0]],.018,8)
def V_(name,seed,ps,att,**k):
    def f():
        d=dict(sit=True,sex='female',old=0,long=.16,hair=.11,curl=.6,dress='cloak' if seed%2 else 'himation',plinth=False); d.update(k); s=saint(name,seed,ps,extra=att,**d); s.refield(); seat(s); return s
    return f
NEW=dict(david_bronze=david_bronze,
 fortitude=V_('fortitude',201,dict(**arm('R','.42,-1,.10','-.05,.55,1','.0,.9,.4',20),**arm('L','.30,-1,.34','-.05,-.35,1','-.1,-.5,.9',0)),fortitude,head='y10 x4'),
 temperance=V_('temperance',202,dict(**arm('R','.30,-1,.20','-.20,.70,1','.3,.5,.9',20),**arm('L','.26,-1,.22','-.30,-.08,1','-.4,.1,.9',0)),temperance,head='y-4 x16'),
 justice=V_('justice',203,dict(**arm('R','.42,-1,.16','.05,.40,1','.0,.8,.6',30),**arm('L','.40,-1,.16','.05,.30,1','.0,.3,1',0)),justice,head='y0 x2'),
 prudence=V_('prudence',204,dict(**arm('L','.34,-1,.20','-.06,.75,1','.0,.9,.5',30),**arm('R','.36,-1,.16','-.05,.05,1','-.1,.5,.8',10)),prudence,head='y22 x6'),
 hope_seated=V_('hope_seated',205,dict(arm('R','.16,-1,.36','.06,.95,.75','.1,1,.5',0)|arm('L','.16,-1,.36','-.02,.95,.75','.0,1,.5',0)),lambda s: wings(s),head='x-24 y16',old=0),
 faith_seated=V_('faith_seated',206,dict(**arm('R','.34,-1,.20','-.05,.45,1','-.1,.6,.8',30),**arm('L','.30,-1,.16','-.16,.10,1','-.2,.6,.8',0)),faith_,head='y-8 x2'),
)
from angels import wings
if __name__=='__main__':
    for n in sys.argv[1:] or NEW:
        t=time.time()
        try: s=NEW[n](); s.show(box=(-.75,-.12,.75,2.0),size=(420,594)); print(n,s.save(*((90000,6000) if n=='david_bronze' else (46000,3200))),round(time.time()-t),flush=True)
        except Exception as e: import traceback; traceback.print_exc(); print('FAILED',n,flush=True)
