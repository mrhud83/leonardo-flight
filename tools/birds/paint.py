"""Paints the plumage of each bird from its anatomy: feather over feather, each with its own shaft, barbs, worn edge and small change of tone. No picture is copied.
python3 tools/birds/paint.py [name ...]  ->  data/florence/birds/<name>.webp (colour) and <name>_n.webp (slope x, slope y, and: light through the vane / shade between feathers); full size in cine/
Sheet, 2048 x 2048: rows 0-511 body (along the bird; around from back to belly) | 512-767 arm and hand, above (left half) and below (right half): along the wing; front edge to back
| 768-2047 single feathers, 40 rows of 32: above (left), below (right); along the feather; back edge, shaft in the middle, front edge. Order: primaries 1-10, secondaries, tail from the middle out, 3 kinds of covert."""
import numpy as np, json, os, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, zoom
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D=ROOT+'/data/florence/birds/'; N=2048; RH=32
SP=json.load(open(D+'species.json')); ss=lambda a,b,x: (lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); gau=lambda x,m,s: np.exp(-((x-m)/s)**2)
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
def lin(*c): c=np.array(c,float)/255; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)          # colours below are written as the eye reads them, 0..255
def mix(a,b,t): t=np.asarray(t,float)[...,None]; return np.asarray(a)*(1-t)+np.asarray(b)*t
def cloud(rng,h,w,sy,sx): a=rng.standard_normal((max(2,int(h/sy)+3),max(2,int(w/sx)+3))); a=zoom(a,(h/(a.shape[0]-2.),w/(a.shape[1]-2.)),order=3)[:h,:w]; return a/a.std()
class Sheet:
    def __init__(s): s.c=np.zeros((N,N,3)); s.h=np.zeros((N,N)); s.b=np.ones((N,N)); s.k=np.ones((N,N))
def plumage(rng,H,W,mmx,mmy,size,colour,fringe,lie,down=.0,relief=1.):
    """H x W picture of overlapping feathers. mmx, mmy(x): millimetres a pixel along and across; size(x,y)-> feather length mm; colour(x,y)->rgb; fringe(x,y)->(rgb, amount); lie(x,y): slant in radians (0 = back along x)"""
    C=np.zeros((H,W,3)); Z=np.zeros((H,W)); yy,xx=np.mgrid[0:H,0:W]; C[:]=colour(xx/W,yy/H)*.6; pts=[]; x=-.02*W
    while x<W*1.03:                                                                                     # rows of tips from the head back; drawn from the tail forward so that each lies over the next one behind
        L=float(size(np.clip(x/W,0,1),.5)); step=L*.36/mmx; my=mmy(np.clip(x/W,0,1)); sy=L*.42/my; y=-sy*rng.random()
        while y<H+sy: pts.append((x+rng.normal(0,.30)*step,y+rng.normal(0,.24)*sy)); y+=sy*rng.uniform(.75,1.25)
        x+=step
    pts.sort(key=lambda p:-p[0]-rng.normal(0,.1)); 
    for (px,py) in pts:
        fx,fy=np.clip(px/W,0,1),np.clip(py/H,0,1); L=float(size(fx,fy))*rng.uniform(.72,1.28); w=L*rng.uniform(.30,.38); my=mmy(fx); a=float(lie(fx,fy))+rng.normal(0,.10); ca,sa=np.cos(a),np.sin(a)
        rx=int(L*1.05/mmx)+2; ry=int((w+abs(sa)*L)/my)+2; x0,x1,y0,y1=max(0,int(px)-rx),min(W,int(px)+rx//3+3),max(0,int(py)-ry),min(H,int(py)+ry)
        if x1<=x0 or y1<=y0: continue
        X=(xx[y0:y1,x0:x1]-px)*mmx; Y=(yy[y0:y1,x0:x1]-py)*my; u=(X*ca+Y*sa)/L+1; v=(-X*sa+Y*ca)/w; ph=rng.uniform(0,9); fray=.035*np.sin(v*(17+6*rng.random())+ph)+.025*np.sin(v*37+ph*2)
        out=np.sqrt(np.clip(1-np.clip((u-.45)/.55,0,1)**2.4,0,1)); e=out-np.abs(v)+fray*(u>.5); m=np.clip(e/.14+.25,0,1)*(u>0)*(u<1.02); m=m*m*(3-2*m)
        if not m.any(): continue
        base=colour(np.array(fx),np.array(fy))*(1+rng.normal(0,.05))*(1+rng.normal(0,.018,3)); fc,fa=fringe(fx,fy); rim=ss(.34,.02,e)*ss(.45,.85,u)*float(fa)*rng.uniform(.5,1.3)
        barb=np.sin((u*L*1.0+np.abs(v)*w*.9)*(5.2/max(.6,L*.09))+ph+2.2*np.sin(u*7+ph)); shaft=gau(v,0,.055)*(u<.94)
        c=mix(base*(1+.032*barb*(1-shaft)-.16*shaft+.10*(u-.7)-.05*np.abs(v))[...,None],fc,np.clip(rim,0,1)); C[y0:y1,x0:x1]=mix(C[y0:y1,x0:x1],c,m)
        z=(.55+.45*u)*(1-.35*v*v)+.02*barb+.05*shaft; Z[y0:y1,x0:x1]=Z[y0:y1,x0:x1]*(1-m)+z*m
    Z=blur(Z,.8)*relief; shade=np.clip(1-1.5*np.clip(blur(Z,4.5)-Z,0,1),.55,1); soft=blur(Z,(2,5)); return C*(1-.35*(1-shade))[...,None],Z*(1-down)+soft*down,shade
def vane(rng,L,wd,top,under,pattern=None,thin=.6,wear=.5,pale=(1,1,1),shaft=(.5,.5)):
    """one feather, both faces: RH x 1024. pattern(u, v, face) -> (rgb, amount) laid over the ground colour. thin: light it lets through"""
    W=N//2; u=(np.arange(W)+.5)/W; v=((np.arange(RH)+.5)/RH*2-1)[:,None]; av=np.abs(v); f=np.where(v>0,.5,1.); k=u*L+av*f*wd*1.15          # barbs leave the shaft at about 40 degrees
    n1=np.interp(k.ravel(),np.linspace(k.min(),k.max(),int(L/1.1)+4),rng.standard_normal(int(L/1.1)+4)).reshape(k.shape); n2=np.interp(k.ravel(),np.linspace(k.min(),k.max(),int(L/.45)+4),rng.standard_normal(int(L/.45)+4)).reshape(k.shape); n3=np.interp(u,np.linspace(0,1,9),rng.standard_normal(9))
    grain=.045*n1+.04*n2+.045*n3; stem=np.clip(1-av*RH*.5/(2.6-1.5*u),0,1); split=np.zeros_like(k)
    for _ in range(rng.integers(1,4)): p=rng.uniform(.35,.95)*k.max(); split=np.maximum(split,np.exp(-((k-p)/.35)**2)*ss(.35,1,av)*rng.uniform(.4,1))
    out=[]
    for face,g in((0,top),(1,under)):
        c=np.broadcast_to(np.asarray(g(u[None],v) if callable(g) else g,float),(RH,W,3)).copy()
        if pattern is not None and (pp:=pattern(u[None],v,face)) is not None: pc,pa=pp; c=mix(c,pc,np.broadcast_to(np.clip(pa,0,1),(RH,W)))
        c*=(1+grain)[...,None]; c*=(1-.18*ss(.9,.0,av)*(1-av)*0-.35*split)[...,None]; edge=ss(.80,1.,np.maximum(av,ss(.90,1.,u[None])*1.))*wear*(.6+.4*n2.clip(-1,1)); c=mix(c,np.clip(c*1.55+.012,0,1)*np.asarray(pale),np.clip(edge,0,.8)); c=mix(c,np.clip(c*shaft[face]+np.array([.03,.024,.018])*shaft[face],0,1),stem*.8)
        z=.32*n1+.22*n2+(1.7 if face else .9)*stem-1.2*split+.5*(1-av**2); t=np.clip(thin*(1-.75*stem)*(1+.18*n1)*(1-.25*(1-av))+.3*split,0,1); out.append((c,z,t))
    return out
def finish(name,S,s):
    q=S.h; gx=(np.roll(q,-1,1)-np.roll(q,1,1))*.5; gy=(np.roll(q,-1,0)-np.roll(q,1,0))*.5
    for y in(511,512,767,768): gy[y]=0
    for y in range(768,N,RH): gy[y]=gy[y+RH-1]=0
    nx=np.clip(gx*S.k*3.2,-1,1); ny=np.clip(gy*S.k*3.2,-1,1); a=np.stack([.5-.5*nx,.5-.5*ny,np.clip(S.b,0,1)],-1); c=(srgb(S.c)*255+.5).astype(np.uint8); a=(np.clip(a,0,1)*255+.5).astype(np.uint8); os.makedirs(D+'cine',exist_ok=True)
    Image.fromarray(c).save(D+f'cine/{name}.webp',quality=93,method=5); Image.fromarray(a).save(D+f'cine/{name}_n.webp',quality=93,method=5)
    Image.fromarray(c).resize((1024,1024),Image.LANCZOS).save(D+f'{name}.webp',quality=86,method=5); Image.fromarray(a).resize((1024,1024),Image.LANCZOS).save(D+f'{name}_n.webp',quality=86,method=5)
    print(name,[os.path.getsize(D+p+name+e)//1000 for p in('','cine/') for e in('.webp','_n.webp')],'kB')
def paint(name):
    s=SP[name]; L=LOOK[name](s); rng=np.random.default_rng(1505+sum(map(ord,name))); S=Sheet(); B=np.array(s['body'],float); t0,t1=B[0,0],B[-1,0]; per=lambda x: np.interp(t0+x*(t1-t0),B[:,0],np.pi*np.sqrt(((B[:,1])**2+((B[:,2]+B[:,3])/2)**2)/2)); mmx=(t1-t0)/N
    c,z,b=plumage(rng,512,N,mmx,lambda x: np.maximum(per(x),1.5)/512,L['size'],L['body'],L['fringe'],L.get('lie',lambda x,y:0.),down=L.get('down',.25),relief=L.get('relief',1.)); lo=cloud(rng,512,N,90,160)*.03+cloud(rng,512,N,30,60)*.02; S.c[:512]=c*(1+lo)[...,None]; S.h[:512]=z*2.2; S.b[:512]=b
    w=s['wing']; P,Sc=w['P'],w['S']; span=sum(w['bone']); chord=(np.mean(Sc)+w['lead'])*.45
    for face,x0 in((0,0),(1,1024)): c,z,b=plumage(rng,1024,256,chord/256,lambda x: span/1024,lambda x,y: L['covert']*(.30+.85*x)*(1+.28*np.sin(x*9.1+y*23.7)*np.sin(y*41+x*5)),lambda x,y,f=face: L['arm'](y,x,f),lambda x,y,f=face: L['armfringe'](y,x,f),lambda x,y: .10+y*.55,down=.45); c,z,b=c.transpose(1,0,2),z.T,b.T; S.c[512:768,x0:x0+1024]=c; S.h[512:768,x0:x0+1024]=z*1.0; S.b[512:768,x0:x0+1024]=b
    rows=[('P',i,l,w['wP']) for i,l in enumerate(P)]+[('S',i,l,w['wS']) for i,l in enumerate(Sc)]+[('T',i,l,s['tail']['w']) for i,l in enumerate(s['tail']['len'])]+[('C',i,np.mean(Sc)*.6,w['wS']) for i in range(3)]; assert len(rows)<=40,len(rows)
    for r,(k,i,l,wd) in enumerate(rows):
        n=dict(P=len(P),S=len(Sc),T=len(s['tail']['len']),C=3)[k]; F=L['feather'](k,i,i/max(1,n-1)); F['wear']=F.get('wear',.5)*(.45 if k=='C' else .75); y=768+r*RH
        for (c,z,t),x0 in zip(vane(rng,l,wd,**F),(0,1024)): S.c[y:y+RH,x0:x0+1024]=c; S.h[y:y+RH,x0:x0+1024]=z*(.20 if k=='C' else .36); S.b[y:y+RH,x0:x0+1024]=t
    finish(name,S,s)
LOOK={}
def look(f): LOOK[f.__name__]=f; return f
@look
def swift(s):
    back=lin(41,38,37); belly=lin(44,41,39); crown=lin(47,44,43); throat=lin(176,172,166); mantle=lin(35,33,33)
    def body(x,y):
        c=mix(back,belly,ss(.42,.62,y)); c=mix(c,mantle,gau(x,.42,.16)*ss(.40,.10,y)); c=mix(c,crown,ss(.16,.05,x)*ss(.6,.2,y)*.7); return mix(c,throat,ss(.54,.78,y)*ss(.30,.15,x)*ss(.0,.02,x)*.95)
    prim=lin(38,35,34); sec=lin(47,43,41); pu=lin(76,71,68); su=lin(84,78,74)
    def feather(k,i,f):
        if k=='P': return dict(top=lambda u,v: mix(prim,lin(58,53,50),ss(.1,-.9,v)*.65),under=lambda u,v: mix(pu,lin(98,92,87),ss(.0,-1,v)*.7),thin=.42-.12*f,wear=.35)
        if k=='S': return dict(top=sec,under=su,thin=.45,wear=.35,pale=(1.02,1.,.97))
        if k=='T': return dict(top=lin(43,40,38),under=lin(72,67,64),thin=.42,wear=.4)
        return dict(top=[lin(41,38,37),lin(44,41,40),lin(47,44,42)][i],under=lin(62,58,55),thin=.18,wear=.16,pale=(1.02,1.,.97))
    return dict(body=body,fringe=lambda x,y:(lin(78,73,69),(.13 if y>.45 else .07)*float(ss(.05,.35,x))),relief=.5,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.75,1],[1.7,2.3,3.4,5.5,7,7.5]),covert=8.,down=.3,
        arm=lambda x,y,f: mix(lin(56,52,50),lin(62,58,55),y*1.) if f else mix(lin(42,39,38),lin(38,36,35),x*1.),armfringe=lambda x,y,f:(lin(82,77,73),.14 if f else .07),feather=feather)
spk=lambda x,y,n: (np.sin(np.floor(np.asarray(x)*997)*12.9898+np.floor(np.asarray(y)*991)*78.233)*43758.5453%1<n)*1.          # chance by place: one feather in n
bands=lambda u,n,w,ph=.0,soft=.10: ss(w+soft,w-soft,np.abs(((u*n+ph)%1)-.5)*2)
def fr(c,a,head=.2): return lambda x,y:(c,a*float(ss(.05,.05+head,x)))
T_=lambda S,t: (t-S['body'][0][0])/(S['body'][-1][0]-S['body'][0][0])
@look
def swallow(s):
    blue=lin(30,38,66); crm=lin(226,206,178); rust=lin(148,68,40); q=lambda t:T_(s,t)
    def body(x,y):
        c=mix(blue,crm,ss(.50,.60,y+.05*ss(.4,.1,x))); chin=ss(.52,.62,y)*ss(q(24),q(19),x); c=mix(c,rust,chin*.95); c=mix(c,rust,ss(q(5),q(2),x)*ss(.75,.55,y)*.8); return mix(c,blue,gau(x,q(26),.035)*ss(.95,.80,y)*.95+gau(x,q(26),.03)*.75)
    wh=lin(214,206,192)
    def feather(k,i,f):
        if k=='P': return dict(top=lin(44,45,52),under=lin(96,92,90),thin=.40-.1*f,wear=.25)
        if k=='S': return dict(top=lin(48,50,60),under=lin(108,103,100),thin=.42,wear=.4)
        if k=='T': return dict(top=lin(34,40,60),under=lin(80,80,86),thin=.40,wear=.2,pattern=(lambda u,v,face: (wh,gau(u,.70-.06*i if i<5 else .34,.055)*ss(.55,-.1,v)*(.95 if i else 0))))
        return dict(top=[lin(36,40,56),lin(34,42,68),lin(60,60,70)][i],under=lin(196,178,152),thin=.25,wear=.3)
    return dict(body=body,fringe=fr(lin(46,60,104),.35),relief=.5,size=lambda x,y: np.interp(x,[0,.1,.25,.5,1],[1.5,2.2,3.6,5.5,7]),covert=8.,down=.35,arm=lambda x,y,f: mix(lin(204,184,156),lin(188,170,146),y*1.) if f else mix(blue,lin(36,44,72),y*1.),armfringe=lambda x,y,f:(lin(60,76,124),.0 if f else .35),feather=feather)
@look
def dove(s):
    g=lin(97,102,110); dark=lin(64,70,78); bk=lin(36,37,42); wh=lin(206,206,204); q=lambda t:T_(s,t); vin=lin(106,102,112)
    def body(x,y):
        c=mix(g,lin(102,107,116),ss(.4,.7,y)); c=mix(c,vin,gau(x,q(82),.09)*ss(.4,.8,y)*.8); c=mix(c,dark,ss(q(74),q(50),x)); return mix(c,wh,ss(.36,.22,y)*gau(x,q(192),.045)*.85)
    def feather(k,i,f):
        if k=='P': return dict(top=lambda u,v: mix(lin(92,94,100),lin(66,67,72),ss(.45,.95,u)),under=lambda u,v: mix(lin(168,170,174),lin(112,113,118),ss(.5,.95,u)),thin=.38-.08*f,wear=.3)
        if k=='S': return dict(top=lin(102,106,113),under=lin(170,172,176),thin=.36,wear=.25,pattern=lambda u,v,face: (bk,ss(.70,.76,u)*ss(.95,.90,u)*(.97 if not face else .45)))
        if k=='T': return dict(top=lin(108,112,120),under=lin(122,126,132),thin=.30,wear=.25,pattern=lambda u,v,face: (bk,ss(.78,.83,u)*ss(.99,.95,u)*(.92 if not face else .75)) if i<5 else (wh,ss(-.05,.25,v)*ss(.8,.7,u)*.8))
        return dict(top=[lin(100,103,110),g,lin(106,110,117)][i],under=lin(188,190,192),thin=.2,wear=.2,pattern=(lambda u,v,face: (bk,ss(.70,.78,u)*(1-face))) if i==1 else None)
    return dict(body=body,fringe=fr(lin(150,154,160),.12),relief=.6,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[3,4.5,8,13,17,20]),covert=20.,down=.3,arm=lambda x,y,f: lin(190,192,194) if f else mix(lin(100,105,113),lin(86,89,96),ss(.62,.85,x)),armfringe=lambda x,y,f:(lin(150,154,160),.14),feather=feather)
@look
def kestrel(s):
    ch=lin(136,88,62); hd=lin(122,128,134); sp=lin(44,36,33); bf=lin(206,176,134); q=lambda t:T_(s,t)
    def body(x,y):
        b=mix(ch,bf,ss(.46,.60,y)); k=spk(x,y,.24)*ss(q(40),q(55),x)*ss(q(170),q(140),x); b=mix(b,sp,k*.85); h=mix(hd,lin(206,192,166),ss(.62,.85,y)); h=mix(h,lin(70,68,70),gau(x,q(19),.02)*gau(y,.60,.10)*.8); b=mix(b,h,ss(q(50),q(40),x)); return mix(b,hd,ss(q(142),q(158),x)*ss(.5,.35,y))
    def feather(k,i,f):
        if k=='P': return dict(top=lambda u,v: lin(60,51,47),under=lambda u,v: mix(lin(202,188,166),lin(120,112,104),ss(.7,1,u)),thin=.42,wear=.4,pattern=lambda u,v,face: (sp if face else lin(150,108,80),bands(u,9,.40)*ss(.05,-.45,v)*ss(.88,.72,u)*(.62 if face else .7)))
        if k=='S': return dict(top=lin(66,55,49),under=lin(204,190,168),thin=.42,wear=.6,pattern=lambda u,v,face: (sp if face else lin(156,108,76),bands(u,7,.40)*(.5 if face else .5)))
        if k=='T': return dict(top=lin(132,138,144),under=lin(186,187,186),thin=.42,wear=.2,pattern=lambda u,v,face: mix2((sp,ss(.78,.82,u)*ss(.965,.94,u)*(.95 if not face else .8)),(lin(222,220,214),ss(.955,.975,u))))
        return dict(top=[lin(62,52,47),ch,lin(110,76,56)][i],under=lin(210,192,162),thin=.2,wear=.5,pattern=lambda u,v,face: (sp,gau(u,.80,.07)*gau(v,0,.5)*.7))
    return dict(body=body,fringe=fr(lin(196,150,108),.22),relief=.6,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[3,4.5,8,13,17,20]),covert=18.,down=.35,arm=lambda x,y,f: mix(lin(210,188,152),sp,spk(x,y,.22)*.75) if f else mix(mix(ch,lin(62,52,47),ss(.60,.72,x)),sp,spk(x,y,.20)*.8),armfringe=lambda x,y,f:(lin(200,158,116),.25),feather=feather)
def mix2(a,b): return mix(np.broadcast_to(a[0],(1,)+np.broadcast(a[1],b[1]).shape[1:]+(3,)),b[0],b[1]),np.maximum(np.broadcast_to(a[1],np.broadcast(a[1],b[1]).shape),b[1])
@look
def buzzard(s):
    br=lin(78,64,54); dk=lin(56,44,37); pl=lin(204,188,160); q=lambda t:T_(s,t)
    def body(x,y): c=mix(br,mix(br,pl,.35),ss(.55,.8,y)); c=mix(c,pl,gau(x,q(118),.075)*ss(.60,.80,y)*.75); c=mix(c,pl,ss(.7,.9,y)*spk(x,y,.40)*.45); c=mix(c,mix(br,pl,.18),ss(q(60),q(20),x)*.6); return mix(c,dk,spk(y,x,.30)*.45)
    def feather(k,i,f):
        if k=='P': return dict(top=lambda u,v: mix(lin(84,68,56),lin(48,40,36),ss(.30,.55,u)),under=lambda u,v: mix(lin(212,204,188),lin(58,50,46),ss(.62-.10*f,.80-.12*f,u)),thin=.46,wear=.45,pattern=lambda u,v,face: (dk,bands(u,12,.32)*ss(.6,.4,u)*(.30 if face else .5)*ss(.2,-.3,v)))
        if k=='S': return dict(top=lin(88,70,57),under=lin(200,188,168),thin=.44,wear=.6,pattern=lambda u,v,face: (dk,np.maximum(bands(u,9,.30)*(.42 if face else .5),ss(.86,.91,u)*(.80 if face else .7))))
        if k=='T': return dict(top=lin(112,92,74),under=lin(184,172,152),thin=.42,wear=.5,pattern=lambda u,v,face: (dk,np.maximum(bands(u,12,.36)*(.36 if face else .55),ss(.88,.92,u)*ss(1.,.97,u)*.7)))
        return dict(top=[lin(62,50,42),br,lin(80,62,50)][i],under=[lin(112,95,80),lin(100,80,64),lin(110,90,73)][i],thin=.18,wear=.7,pale=(1.05,.98,.88))
    return dict(body=body,fringe=fr(lin(158,132,104),.30),relief=.7,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[5,7,13,22,30,34]),covert=32.,down=.35,arm=lambda x,y,f: mix(mix(lin(98,78,63),pl,spk(x,y,.25)*.5),dk,spk(y,x,.3)*.5+gau(x,.70,.05)*ss(.3,.6,y)*.6) if f else mix(br,dk,spk(x,y,.35)*.6),armfringe=lambda x,y,f:(lin(166,138,108),.38),feather=feather)
@look
def jackdaw(s):
    bk=lin(37,37,42); un=lin(56,57,63); q=lambda t:T_(s,t)
    def body(x,y): c=mix(bk,un,ss(.45,.7,y)); c=mix(c,lin(104,107,116),gau(x,q(48),.075)*ss(.92,.55,y)*ss(q(18),q(30),x)*.9); return mix(c,lin(28,28,33),ss(q(27),q(20),x)*ss(.52,.36,y))
    def feather(k,i,f):
        if k=='P': return dict(top=lin(34,34,38),under=lin(74,74,80),thin=.30,wear=.35)
        if k=='S': return dict(top=lin(36,37,46),under=lin(80,81,87),thin=.30,wear=.35)
        if k=='T': return dict(top=lin(34,35,40),under=lin(66,67,72),thin=.26,wear=.3)
        return dict(top=[lin(36,36,41),lin(37,39,50),lin(36,37,44)][i],under=lin(64,65,71),thin=.14,wear=.3)
    return dict(body=body,fringe=fr(lin(76,78,90),.22),relief=.6,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[3.5,6,10,15,19,22]),covert=21.,down=.35,arm=lambda x,y,f: un if f else mix(bk,lin(36,38,48),y*1.),armfringe=lambda x,y,f:(lin(70,74,92),.25),feather=feather)
@look
def gull(s):
    wh=lin(222,221,217); gr=lin(116,125,135); hood=lin(64,47,40); bk=lin(30,29,30); q=lambda t:T_(s,t)
    def body(x,y): c=mix(gr,wh,ss(.34,.46,y)); c=mix(c,wh,ss(q(92),q(72),x)); c=mix(c,wh,ss(q(205),q(222),x)); edge=q(38)+.035*np.sin(np.asarray(y)*3.1); return mix(c,hood,ss(edge+.012,edge-.012,x))
    def feather(k,i,f):
        if k=='P':
            out=ss(5,8,i); return dict(top=mix(gr,wh,out*.95),under=mix(lin(128,130,136),wh,ss(6.5,8.5,i)*.95),thin=.42,wear=.15,pattern=lambda u,v,face: (bk,np.maximum(ss(.88-.02*(i-3),.92-.02*(i-3),u)*(i>2),(.0 if i<9 else 1.)*ss(.72,.85,v)*.8)*.95))
        if k=='S': return dict(top=gr,under=lin(178,181,186),thin=.45,wear=.15)
        if k=='T': return dict(top=wh,under=lin(212,212,210),thin=.48,wear=.1)
        return dict(top=[mix(gr,wh,.5),gr,gr][i],under=lin(196,199,203),thin=.25,wear=.15)
    return dict(body=body,fringe=fr(lin(232,231,228),.12),relief=.5,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[3.5,6,10,15,19,22]),covert=21.,down=.45,arm=lambda x,y,f: lin(198,201,205) if f else mix(gr,wh,ss(.70,.85,x)*ss(.75,.25,y)),armfringe=lambda x,y,f:(lin(196,201,206),.12),feather=feather)
@look
def heron(s):
    gr=lin(128,134,143); wh=lin(220,218,211); bk=lin(38,39,46); q=lambda t:T_(s,t)
    def body(x,y): c=mix(gr,lin(186,187,186),ss(.55,.85,y)); c=mix(c,wh,ss(q(118),q(78),x)*.95); c=mix(c,bk,gau(y,.27,.10)*ss(q(66),q(50),x)*ss(q(2),q(12),x)); c=mix(c,bk,ss(.90,.95,y)*ss(q(70),q(85),x)*ss(q(200),q(170),x)*spk(x,y,.6)*.9); return mix(c,bk,gau(y,.62,.07)*gau(x,q(200),.10)*.7)
    fl=lin(60,64,74)
    def feather(k,i,f):
        if k=='P': return dict(top=lin(52,55,64),under=lin(84,88,98),thin=.28,wear=.3)
        if k=='S': return dict(top=mix(fl,lin(112,118,128),ss(.6,1,f)),under=lin(96,101,111),thin=.28,wear=.3)
        if k=='T': return dict(top=lin(122,128,137),under=lin(128,133,141),thin=.30,wear=.3)
        return dict(top=[fl,gr,gr][i],under=lin(126,131,140),thin=.16,wear=.3)
    return dict(body=body,fringe=fr(lin(158,163,170),.22),relief=.6,size=lambda x,y: np.interp(x,[0,.08,.2,.4,.7,1],[5,9,18,34,44,50]),covert=44.,down=.45,arm=lambda x,y,f: lin(124,130,139) if f else mix(gr,lin(70,74,84),ss(.66,.78,x)),armfringe=lambda x,y,f:(lin(156,161,169),.24),feather=feather)
if __name__=='__main__':
    for n in sys.argv[1:] or LOOK: paint(n)
