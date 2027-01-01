# python3 -I author_textures.py <src dir> <lines.json> <out dir> [master=2048]
# Builds the machine's texture sets from Poly Haven CC0 photographs, re-toned to colours measured in the owner's renders.
#  <size>/<layer>_a.webp  rgb = albedo (sRGB), a = height       <size>/<layer>_n.webp  rg = normal xy, b = roughness, a = cavity
#  <size>/cloth<k>_a.webp rgb = stain tint (x0.5), a = thickness  <size>/cloth<k>_n.webp  rg = wrinkle normal, b = pucker shade, a = relief (0.5 = 0, 1 step = 16 mm/255)
import sys,json,os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
Image.MAX_IMAGE_PIXELS=None
SRC,LINES,OUT=sys.argv[1:4]; M=int(sys.argv[4]) if len(sys.argv)>4 else 2048
rng=np.random.default_rng(1505)
def lin(a): return np.where(a<=.04045,a/12.92,((np.maximum(a,0)+.055)/1.055)**2.4)
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def load(n,m,size=None,crop=None):
    im=Image.open(f'{SRC}/{n}_{m}.jpg'); im=im.convert('RGB') if m in('Diffuse','nor_gl') else im.convert('F') if im.mode.startswith('I') else im.convert('L')
    if crop: im=im.crop(crop)
    if size: im=im.resize(size,Image.LANCZOS)
    a=np.asarray(im).astype(np.float32); return a/255. if a.max()<=256 else a/65535.
class Mat:                      # colour linear, normal xy with +y down the rows, rough, height, ao
    def __init__(s,n,size,crop=None,rot=False):
        s.c=lin(load(n,'Diffuse',size,crop)).astype(np.float32); nn=load(n,'nor_gl',size,crop)*2-1
        s.n=np.stack([nn[...,0],-nn[...,1]],-1); s.r=load(n,'Rough',size,crop); s.h=load(n,'Displacement',size,crop); s.o=load(n,'AO',size,crop)
        if rot:                 # quarter turn so that the grain runs down the rows
            t=lambda a:np.swapaxes(a,0,1); s.c,s.r,s.h,s.o=t(s.c),t(s.r),t(s.h),t(s.o); s.n=t(s.n)[...,::-1].copy()
    def view(s,fx,fy,su,sv):
        o=object.__new__(Mat)
        for k in 'crho': setattr(o,k,np.roll(getattr(s,k),(sv,su),(0,1)))
        o.n=np.roll(s.n,(sv,su),(0,1)).copy()
        for k in 'crhon':
            a=getattr(o,k)
            if fx:a=a[:,::-1]
            if fy:a=a[::-1]
            setattr(o,k,a.copy())
        if fx:o.n[...,0]*=-1
        if fy:o.n[...,1]*=-1
        return o
def noise(shape,cell,seed,ani=(1,1)):    # soft value noise that wraps
    r=np.random.default_rng(seed); g=(max(2,int(shape[0]/cell/ani[0])),max(2,int(shape[1]/cell/ani[1]))); a=r.random(g).astype(np.float32); a=np.pad(a,2,mode='wrap')
    y=np.linspace(0,g[0],shape[0],endpoint=False)+1.5; x=np.linspace(0,g[1],shape[1],endpoint=False)+1.5
    return nd.map_coordinates(a,np.meshgrid(y,x,indexing='ij'),order=3,mode="nearest").astype(np.float32)
def tone(c,target,keep=1.0,contrast=1.0):  # match the linear mean; keep = share of the photograph's own hue variation
    L=c.mean(-1,keepdims=True); g=c*keep+L*(1-keep); m=g.reshape(-1,3).mean(0); r=(g/m); r=1+(r-1)*contrast; return np.maximum(r,.03)*np.array(target,np.float32)
def save(name,a,n,size0):
    s=M
    for s in SIZES:
        d=f'{OUT}/{s}'; os.makedirs(d,exist_ok=True); w=s; h=int(round(a.shape[0]/a.shape[1]*s))
        for k,x in(('a',a),('n',n)):
            x=(np.clip(x,0,1)*255+.5).astype(np.uint8); ch=[Image.fromarray(x[...,i]) for i in range(4)]        # channel by channel: alpha is data here
            if ch[0].size!=(w,h): ch=[c.resize((w,h),Image.LANCZOS) for c in ch]
            Image.merge('RGBA',ch).save(f'{d}/{name}_{k}.webp',quality=82 if k=='a' else 84,alpha_quality=100 if name.startswith('cloth') else 80,method=4,exact=True)
    print(name,a.shape,'lin mean',lin(a[...,:3]).reshape(-1,3).mean(0).round(3),flush=True)
SIZES=[x for x in(4096,2048,1024,512) if x<=M] if M<=2048 else [M]
def pack(c,h,n,r,o): return np.concatenate([srgb(c),h[...,None]],-1),np.concatenate([n*.5+.5,r[...,None],o[...,None]],-1)
only=sys.argv[5].split(',') if len(sys.argv)>5 else None
def want(n): return not only or n in only

# ---- old timber: 0.5 m round the pole x 2 m along it, four turned and shifted takes joined along the height field
if want('timber') or want('pilot') or want('rope'): W=Mat('rough_wood',(M,M//4))
if want('timber'):
    H=M//4; seg=[W.view(0,0,0,0),W.view(1,0,M*5//16,H//3),W.view(0,1,M*9//16,H//5),W.view(1,1,M*13//16,H*2//3)]
    F=H//5; out={k:np.concatenate([getattr(s,k) for s in seg],0) for k in 'crhon'}
    for i in range(4):                        # hide the four joints: wander, choose by height
        y=(i*H)%M; A=seg[i-1]; B=seg[i]; rows=np.arange(-F,F); t=(rows/F)[:,None]+(noise((2*F,M),M/60,10+i,(3,1))-.5)*1.5
        w=1/(1+np.exp(-t*7-(B.h[np.arange(-F,F)%H]-A.h[np.arange(-F,F)%H])*3))
        for k in 'crhon':
            a=getattr(A,k)[rows%H]; b=getattr(B,k)[rows%H]; ww=w if a.ndim==2 else w[...,None]; out[k][(y+rows)%M]=a*(1-ww)+b*ww
    big=noise((M,M),M/5,3,(2.5,1)); fine=noise((M,M),M/22,4,(3,1))
    c=tone(out['c'],(.108,.085,.053),.50,1.30)*(0.70+0.60*big[...,None])
    c*=1+(fine[...,None]-.5)*np.array([.22,.02,-.20]); mold=np.clip((noise((M,M),M/9,5,(2,1))*.55+noise((M,M),M/40,6,(2,1))*.45-.52)*4,0,1); c=c*(1-mold[...,None]*np.array([.30,.18,.16]))                         # drift between warm brown and silver grey
    sh=1/(.35+.65*np.clip(out['o'],0,1)); c/=sh[...,None]**.5
    save('timber',*pack(c,out['h'],out['n']*1.25,np.clip(out['r']*.25+.66,0,1),out['o']**1.6),M)
# ---- pilot: pale dry hardwood, straight fine figure, long drying cracks with raised lips, dents, handling dirt. 0.5 m x 1 m
if want('pilot'):
    O=Mat('oak_veneer_01',(M,M),(300,200,2100,3800)); T=Mat('teak_veneer',(M,M),None,rot=True); px=.5/M; r=np.random.default_rng(77); hgt=np.zeros((M,M),np.float32); cav=np.zeros((M,M),np.float32)      # hgt in metres
    for q in range(150):
        big=q<46; L=r.uniform(.07,.30) if big else r.uniform(.015,.09); wd=r.uniform(.00028,.00062) if big else r.uniform(.00012,.00030); n=int(L*M); y0=r.integers(M); x0=r.integers(M); t=np.linspace(0,1,n); k=max(3,int(L/.018)); wob=np.interp(t,np.linspace(0,1,k),r.normal(0,.0011,k)); lean=r.normal(0,.012)*L
        xc=x0+(nd.gaussian_filter1d(wob,max(1,n/k/3))+np.repeat(r.normal(0,.00010,n//5+1),5)[:n]+lean*t)/px; wt=wd*np.sin(np.pi*np.clip(t,.0,1))**.55*(.7+.6*np.interp(t,np.linspace(0,1,k*3),r.random(k*3))); R=int(.0045/px); X=np.arange(-R,R+1)
        for a in range(n):
            c0=int(np.floor(xc[a])); d=np.abs(X-(xc[a]-c0))*px; ix=(c0+X)%M; y=(y0+a)%M; g=1/(1+np.exp(np.clip((d-wt[a]*.5)/(px*.35),-30,30))); hgt[y,ix]+=-g*wt[a]*1.1+np.exp(-(d/.0014)**2)*wt[a]*.42; cav[y,ix]=np.maximum(cav[y,ix],g)
    for q in range(120):                                   # knocks and tool marks
        a,b=r.uniform(.0010,.0045),r.uniform(.0010,.0050); y,x=r.integers(M,size=2); th=r.uniform(0,3.14); R=int(.012/px); Y,X=np.mgrid[-R//2:R//2+1,-R:R+1]; v=Y*px*2; u=X*px; e=((u*np.cos(th)+v*np.sin(th))/a)**2+((-u*np.sin(th)+v*np.cos(th))/b)**2; hgt[np.ix_((y+Y[:,0])%M,(x+X[0])%M)]-=np.exp(-e)*r.uniform(.00008,.00035)
    ridge=noise((M,M),M/330,24,(60,1))-.5; hgt+=ridge*.00007; g=np.stack([-(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*px),-(np.roll(hgt,-1,0)-np.roll(hgt,1,0))/(4*px)],-1); g=g/np.sqrt(1+(g**2).sum(-1,keepdims=True))
    c=tone(O.c,(1,1,1),.30,.48)*tone(T.c,(1,1,1),.30,.24); d1=noise((M,M),M/5,21,(2,1)); d2=noise((M,M),M/24,22,(2.5,1)); d3=noise((M,M),M/110,23,(3,1)); dirt=np.clip((d1*.5+d2*.35+d3*.25-.60)*3.2,0,1)
    c=tone(c,(.335,.236,.156),1,1)*(.86+.28*d1)[...,None]*(1+(d2[...,None]-.5)*np.array([.06,.10,.18])); c=c*(1-dirt[...,None]*np.array([.36,.38,.40])); halo=nd.gaussian_filter(cav,(6*M/2048,3*M/2048)); c=c*(1-np.clip(halo*.75,0,.5))[...,None]*(1-.80*cav)[...,None]
    save('pilot',*pack(c,np.clip(.5+hgt*600,0,1),np.clip(g*.85+O.n*.35+T.n*.30,-1,1),np.clip(.62+.16*dirt+.18*(O.r-.5)-.10*d2,0,1),1-.85*cav),M)
# ---- forged iron, 0.3 m: black forge scale, rust from the photograph sitting in the pits, shallow hammer marks, bare metal on the high spots
if want('iron'):
    A=Mat('rust_coarse_01',(M,M)); tn=lambda a:np.roll(np.swapaxes(a,0,1),(M//3,M//5),(0,1)); Bc=tn(A.c); Bn=tn(A.n)[...,::-1];          # the plate scan has panel seams, so the scale takes its grain from the rust scan, turned
    nrm=lambda a:(a-a.mean())/(a.std()+1e-6); wr=lambda a,k:nd.gaussian_filter(a,M*k,mode='wrap').astype(np.float32); px=.30/M; hgt=np.zeros((M,M),np.float32)
    r=np.random.default_rng(912)
    for q in range(260):                                           # blows of the hammer: shallow, oval, overlapping, no two alike
        a,b=r.uniform(.006,.017),r.uniform(.005,.012); th=r.uniform(0,3.14); y,x=r.integers(M,size=2); R=int(.034/px); g=np.arange(-R,R+1); Y,X=np.meshgrid(g*px,g*px,indexing='ij'); u=(X*np.cos(th)+Y*np.sin(th))/a; v=(-X*np.sin(th)+Y*np.cos(th))/b; hgt[np.ix_((y+g)%M,(x+g)%M)]-=np.exp(-(u*u+v*v)**1.4)*r.uniform(.00006,.00030)
    fine=nrm(A.c.mean(-1)-wr(A.c.mean(-1),.006)); mid=nrm(wr(A.c.mean(-1),.0015)-wr(A.c.mean(-1),.03)); plate=nrm(Bc.mean(-1)-wr(Bc.mean(-1),.05));  pit=np.clip(nrm(wr(-A.h+wr(A.h,.01),.0006))*.6+mid*.35-.55,0,2.2)/2.2       # pits from the scan's own relief
    big=noise((M,M),M/4,31)*.6+noise((M,M),M/11,33)*.4; rust=np.clip((big-.47)*4+mid*.45+pit*1.1+.12,0,1)[...,None]; dust=np.clip((noise((M,M),M/7,35)-.55)*3+fine*.18,0,1)[...,None]*rust
    scale=np.array([.050,.047,.046])*(1+.30*np.clip(plate,-2,2.5)+.12*np.clip(fine,-2,2))[...,None]; ru=tone(A.c,(.098,.047,.028),.8,1.2); c=np.maximum(scale,.012)*(1-rust)+ru*rust; c=c*(1-dust*.55)+np.array([.175,.098,.055])*(1+.15*np.clip(fine,-2,2))[...,None]*dust*.55; c*=(1-.55*pit)[...,None]
    hgt-=pit*.00016; hgt+=wr(np.clip(plate,-2,2),.0012)*.00002; gx=-(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*px); gy=-(np.roll(hgt,-1,0)-np.roll(hgt,1,0))/(2*px); n=np.clip(np.stack([gx,gy],-1)*1.3+A.n*rust*.9+Bn*(1-rust)*.45,-1,1)
    save('iron',*pack(c,np.clip(.5+hgt*1700+.05*fine,0,1),n,np.clip(.50+.34*rust[...,0]+.05*plate+.08*dust[...,0]+.10*pit,.36,1),1-.75*pit),M)
# ---- leather, 0.4 m: one large piece of the hide from sewn line to sewn line, its ends laid over each other; no mirrored copies
if want('leather'):
    w0=int(M*1.0866); A=Mat('fabric_leather_02',(w0,M)); x0=int(w0*.4015); lap=int(w0*.993)-M
    def hide(a):
        a=np.roll(a,-x0,1); f=np.linspace(0,1,lap,dtype=np.float32).reshape((1,lap)+(1,)*(a.ndim-2)); o=a[:,:M].copy(); o[:,:lap]=o[:,:lap]*f+a[:,M:M+lap]*(1-f); return o
    for k in 'crhon': setattr(A,k,hide(getattr(A,k)))
    bl=lambda a,q:np.stack([nd.gaussian_filter(a[...,i],M*q,mode='wrap') for i in range(a.shape[-1])],-1)
    A.n=A.n-bl(A.n,.012)*.85; L=A.c.mean(-1); A.c=A.c*(L.mean()/bl(A.c.mean(-1,keepdims=True),.05))**.7                    # pores and cracks stay, broad waves and clouds go
    g=noise((M,M),M/6,41)*.6+noise((M,M),M/30,42)*.4
    c=tone(A.c,(.098,.040,.023),.8,1.7)*(.6+.8*g)[...,None]
    save('leather',*pack(c,A.h,np.clip(A.n*1.7,-1,1),np.clip(.60+.30*(g-.4)+.10*(A.r-A.r.mean())/(A.r.std()+1e-6),0,1),A.o),M)
# ---- rope yarn: fibres running down the rows, 0.06 m tile
if want('rope'):
    t=W.view(0,0,M//7,0); hp=lambda a,s:a-nd.gaussian_filter(a,(s*2,s) if a.ndim==2 else (s*2,s,0),mode='wrap')
    lum=hp(np.concatenate([t.c.mean(-1),t.c.mean(-1)[::-1]]*2,0),M/40); lum/=lum.std()
    c=np.clip(1+lum[...,None]*.20,.3,1.8)*np.array([.52,.385,.225])*(.8+.4*noise((M,M),M/8,51))[...,None]
    nn=np.concatenate([t.n,t.n[::-1]*[1,-1]]*2,0)
    save('rope',*pack(c,np.clip(.5+lum*.15,0,1),nn*[1.2,.4],np.full((M,M),.88),np.clip(1-np.maximum(-lum,0)*.25,.3,1)),M)
# ---- linen weave, 0.27 m tile, macro tone removed: the stain atlas carries that
if want('linen'):
    A=Mat('hessian_380',(M,M)); L=A.c/(nd.gaussian_filter(A.c,(M/45,M/45,0),mode='wrap')+1e-3)
    B=Mat('rough_linen',(M,M)); v=B.h-nd.gaussian_filter(B.h,M/30,mode='wrap'); sl=nd.gaussian_filter(v,(M/900,M/40),mode='wrap'); sw=nd.gaussian_filter(v,(M/40,M/900),mode='wrap'); s=sl/sl.std()+.8*sw/sw.std()          # thick and thin yarns of hand spinning, from a second linen
    c=np.clip(1+(L-1)*.95,.2,2.1)*(1+.075*np.clip(s,-3,3))[...,None]*np.array([.440,.352,.212]); h=np.clip(A.h+.05*s,0,1); g=np.stack([-(np.roll(s,-1,1)-np.roll(s,1,1)),-(np.roll(s,-1,0)-np.roll(s,1,0))],-1)*M/2048*.28
    save('linen',*pack(c,h,np.clip(A.n*1.10+g,-1,1),np.full((M,M),.90),np.clip(A.o,0,1)),M)

# ---- cloth atlases: right wing, left wing, tail. Unique stains, seams, patches, puckers and creases on the true rib lines
if want('cloth'):
    D=json.load(open(LINES)); W0=M; H0=int(M*.625)
    def seg_dist(P,q,sc):     # distance (m) from each texel to a polyline and position along it
        best=np.full(P.shape[:2],9.,np.float32); al=np.zeros(P.shape[:2],np.float32); side=np.zeros(P.shape[:2],np.float32); acc=0
        for a,b in zip(q[:-1],q[1:]):
            a=np.array(a);b=np.array(b);d=b-a;l=np.hypot(*d)+1e-9;v=P-a;t=np.clip((v@d)/l/l,0,1);e=v-t[...,None]*d;r=np.hypot(e[...,0],e[...,1]);m=r<best
            best[m]=r[m];al[m]=(acc+t*l)[m];side[m]=np.sign(v[...,0]*d[1]-v[...,1]*d[0])[m];acc+=l
        return best,al,side
    ph=lambda n,crop,f=0:(lambda a:(a-a.mean())/a.std())(lin(load(n,'Diffuse',(W0,H0),crop)).mean(-1)*(1 if not f else 1))
    P1=ph('rust_coarse_01',(0,0,4096,2560)); P2=ph('metal_plate_02',(760,700,1360,1075)); P3=ph('fabric_leather_02',(1700,0,4096,1497)); P4=ph('weathered_planks',(0,0,4096,2560)); P5=ph('rust_coarse_01',(0,1536,4096,4096))
    for k,tag in enumerate('RLT'):
        if len(sys.argv)>6 and tag not in sys.argv[6]: continue
        s=1009*(k+1); N=lambda c,i,an=(1,1):noise((H0,W0),W0/c,s+i,an)
        yy,xx=np.mgrid[0:H0,0:W0].astype(np.float32); u=(xx+.5)/W0; v=(yy+.5)/H0
        def ori(th,L,W,i):    # ridges of irregular length and distance, long axis at angle th; about -1..1
            g=np.random.default_rng(s*7+i).standard_normal((128,128)).astype(np.float32); a=P[...,0]*np.cos(th)+P[...,1]*np.sin(th); b=-P[...,0]*np.sin(th)+P[...,1]*np.cos(th); b=b+.35*W*(N(7,i+300)-.5)*8+.10*(N(3,i+400)-.5)
            f=nd.map_coordinates(g,[b/W+31.7,a/L+17.3],order=3,mode="grid-wrap",output=np.float32); return np.clip(f/1.1,-1.5,1.5)
        if k<2: P=np.stack([.55+u*2.85,-.80+v*1.78125],-1); lines=D['ribs']; edge=D['le']; hem=D['hem']; mid=D['mid']
        else: P=np.stack([.15+u*2.25,(v-.5)*1.40625],-1); lines=D['tail'][:2]+D['tail'][3:]; edge=[[.2,-.6],[.2,.6]]; hem=None; mid=[[.62,-.5],[.62,.5]]
        px=(2.85 if k<2 else 2.25)/W0
        r=[seg_dist(P,q,1) for q in lines]; dr=np.min([a[0] for a in r],0); ir=np.argmin([a[0] for a in r],0); al=np.choose(ir,[a[1] for a in r]); sd=np.choose(ir,[a[2] for a in r])
        de=seg_dist(P,edge,1)[0]; dm=seg_dist(P,mid,1)[0]; dh,ah,_=seg_dist(P,hem,1) if hem else (np.full_like(de,9.),de,0)
        p1,p2,p3,p5=[np.flip(a,1) if k==1 else np.flip(a,0) if k==2 else a for a in (P1,P2,P3,P5)]      # turned over, never wrapped: the photographs do not tile
        # Sized linen as it looks against the light: even ground, strokes of the size brush (colour and thickness), dirt close to ribs, spars and hem, a few small hard-edged stains. No large soft clouds: those read as mould.
        X=P[...,0]+.10*P[...,1]*(1 if k==0 else -1); seams=[1.31,1.98,2.63] if k==0 else [1.12,1.83,2.49] if k==1 else [.86,1.52]; dse=np.min([np.abs(X-q+.004*np.sin(P[...,1]*9+q)) for q in seams],0)
        # drawn out by rain and hands along the line it clings to, so it is never an even band; strong enough to be read from fifty metres
        run=lambda d,w,i:np.exp(-d/(w*(.55+.9*N(26,i)+.35*(N(90,i+1)-.5)+.4*(N(7,i+2)-.3)))); root=np.clip(P[...,0]-.66,0,9) if k<2 else np.full_like(dr,9.); end=np.clip((1.93 if k==2 else 99)-P[...,0],0,9)
        grime=.58*run(dr,.019,500)+.27*run(dr,.055,505)+.50*run(de,.050,510)+.22*run(de,.13,515)+.22*run(dm,.035,520)+.42*run(dh,.026,525)+.24*run(dh,.085,530)+.34*run(dse,.013,535)+.14*run(dse,.045,540)+.55*run(root,.085,545)+.45*run(end,.06,550)
        speck=np.clip((p2*.5+N(40,3)*1.2+N(9,4)*1.6-1.95)*1.8,0,1)
        mk=[np.clip((N(3.1,84+q)-.5)*3.2+.5,0,1) for q in range(3)]; mk=[m/(mk[0]+mk[1]+mk[2]+.05) for m in mk]; lay=.25+.95*np.clip((N(4.3,88)-.33)*2.6,0,1)      # the brush turned as the arm did: three ways of working, each in its own places
        brush=sum(m*(.60*ori(a,l,w,80+4*q)+.40*ori(a+.13,l*.7,w*.45,81+4*q)+.30*ori(a+.05,l,.0042,82+4*q)) for q,(m,a,l,w) in enumerate(zip(mk,(.16,.85,-.52),(.34,.26,.30),(.046,.038,.052)))); brush=np.clip(brush*lay,-1.2,1.2)
        dark=np.clip(grime*(.60+.70*N(16,5)+.10*p3)+speck*.05+.05*brush,0,.88)[...,None]
        tint=np.array([1.02,1.02,1.00])*(1-dark)+np.array([.49,.405,.265])*dark*(1+.22*np.clip(ori(1.2,.050,.004,560)*.6+p3*.25,-1,1)+.5*(N(55,561)-.5))[...,None]
        tint*=(1+.035*p5[...,None]*np.array([1.,.85,.6]))*(.965+.07*N(4,7)[...,None])*(1-.045*brush[...,None]*np.array([.8,1.,1.35]))
        sr=np.random.default_rng(s+77)
        for _ in range(11 if k<2 else 7):                                 # drops of tallow, rust and dirty water: small, sharp, with a dried rim
            cx,cy=(sr.uniform(.8,3.0),sr.uniform(-.5,.65)) if k<2 else (sr.uniform(.3,1.9),sr.uniform(-.35,.35)); q=.004+.022*sr.random()**2.2; e=np.hypot(P[...,0]-cx,(P[...,1]-cy)*sr.uniform(.7,1.3))
            if e.min()>.02: continue
            e=e/q+.55*(N(70,90)-.5)+.35*(N(160,91)-.5); c=np.array([[.80,.70,.52],[.74,.56,.38],[.78,.74,.66]][sr.integers(3)]); w=sr.uniform(.35,.8); tint*=1-(w*.55*np.clip((1.-e)*7,0,1)+w*.45*np.exp(-((e-1.)/.07)**2))[...,None]*(1-c)*1.5
        ring=np.exp(-((N(9,8)+.10*N(45,18)-.70)/.008)**2)*np.clip((N(5,9)-.58)*6,0,1); tint*=(1-.09*ring[...,None]*np.array([.7,.9,1.1]))   # a tide mark or two
        # thickness: selvedge seams between loom widths, patches, hem, rib tapes
        thick=1.06+.085*brush; hgt=np.zeros_like(u)
        for q in seams:
            d=np.abs(X-q+.004*np.sin(P[...,1]*9+q)); thick+=1.0*(d<.011); hgt+=.0016*np.clip(1-d/.013,0,1)**.5; st=(np.sin((P[...,1]+.0060*(N(60,61)-.5)+.004*(N(170,62)-.5))*2*np.pi/.0085)>.1+.9*(N(45,63)-.5))&(np.abs(d-.0085+.0022*(N(80,64)-.5))<.0010); hgt+=.0011*np.exp(-np.abs(d-.010)/.012)*ori(0,.030,.006,65); tint[st]*=[.62,.58,.5]; hgt-=.0010*st
        pr=np.random.default_rng(s); pat=[]
        for _ in range(2 if k<2 else 1):                              # a patch or two, sewn on by hand
            cx,cy=(pr.uniform(1.,2.9),pr.uniform(-.45,.6)) if k<2 else (pr.uniform(.4,1.6),pr.uniform(-.3,.3)); w,h=pr.uniform(.035,.085,2); an=pr.uniform(-.5,.5); ca,sa=np.cos(an),np.sin(an)
            a=(P[...,0]-cx)*ca+(P[...,1]-cy)*sa; b=-(P[...,0]-cx)*sa+(P[...,1]-cy)*ca; jag=.006*(N(90,17)-.5)+.026*(N(17,18)-.5); d=np.maximum(np.abs(a)-w,np.abs(b)-h)+jag
            m=d<0; thick+=.55*m; fl=ori(an,.0035,.0016,600+_)+.6*ori(an+np.pi/2,.0035,.0016,610+_); m|=(d<.0062*np.clip(.25+.9*N(60,620+_),0,1))&(fl>.25); hgt+=.0026*np.clip(-d/.0020,0,1)+.0017*np.exp(-((d+.0035)/.0028)**2)*(.5+N(70,630+_)); tint*=(1-.34*np.exp(-(np.maximum(d,0)/.0026)**2)*(d>0)*~m)[...,None]; g=pr.uniform(.90,1.08); tint[m]=tint[m]*.65*np.array([g,g*.985,g*.94])+.35*np.array([1.,.97,.90])*g; tint*=(1-.16*np.exp(-((d+.0015)/.0018)**2)*m)[...,None]; e=(np.abs(d+.0085+.0015*(N(50,640+_)-.5))<.0012)&(np.sin((a+b)*2*np.pi/.0115+2*N(30,650+_))>-.1); tint[e]*=[.45,.38,.28]; hgt-=.0016*e
        hemm=np.clip(1-dh/.017,0,1)>0; thick+=1.*hemm*(dh<.017); hst=(np.abs(dh-.0135-.0050*(N(50,66)-.5))<.0009)&(np.sin((ah+.010*(N(40,67)-.5))*2*np.pi/.011)>.9*(N(35,68)-.45)); hgt+=.0016*np.exp(-dh/.016)*(ori(np.pi/2,.030,.0075,69) if hem else 0); tint[hst]*=[.6,.55,.45]
        # puckers: short folds square to the laced ribs, one per stitch, plus drag lines and old fold creases
        pit=.036; q0=np.round(al/pit); best=np.full_like(al,9.)                              # same uneven stitches as stitchShift() in parts.js
        for o in (-1,0,1): i=q0+o; e=al-(i+.17*np.sin(i*2.399+ir*1.7+k*3.1)+.11*np.sin(i*5.13+ir*.9+k*1.3))*pit; best=np.where(np.abs(e)<np.abs(best),e,best)
        lean=best+dr*.55*(N(16,70)-.5); wide=.0065+.12*dr; pull=N(38,71)*1.5; hgt-=.0024*np.exp(-dr/.026)*np.exp(-(lean/wide)**2)*pull; hgt+=.0009*np.exp(-dr/.034)*ori(np.pi/2,.050,.009,72)
        # the thread goes down on one side of the rib a little ahead, on the other a little behind (stitchSpan, stitchSkew and tailStitch in parts.js): one hole under each end
        end_=np.choose(ir,[np.full_like(al,np.hypot(*np.diff(np.array(q),axis=0).T).sum()-.004) for q in lines]); hole=np.zeros_like(al); side_=sd*(1 if k==0 else -1)
        if k<2:
            p0=np.where(ir==len(lines)-1,.040,.036); i0=np.round(al/p0)
            for o in (-1,0,1):
                i=i0+o; at=(i+.17*np.sin(i*2.399+ir*1.7+k*3.1)+.11*np.sin(i*5.13+ir*.9+k*1.3))*p0+side_*(.0095+.0042*np.sin(i*1.93+ir*.8+1)); hole=np.maximum(hole,np.exp(-(((dr-(.0172+.0028*np.sin(i*3.7+ir*2.1)))/.0021)**2+((al-at)/.0021)**2))*(i>=1))
        else:
            i0=np.round(al/.067+.4); out=np.where(ir==1,sd,np.where(ir==2,-sd,0.))
            for o in (-1,0,1):
                i=i0+o; c=(i-.4+.13*np.sin(i*2.399+ir*1.7)+.07*np.sin(i*5.13+ir*.9))*.067; sk=.019+.004*np.sin(i*1.93+ir*.8+1)
                for w in (-1,1): hole=np.maximum(hole,np.exp(-(((dr-.0135)/.0023)**2+((al-c-w*sk)/.0023)**2))*(i>=1)*((out==0)|(out==w)))
        hole*=(al>.004)&(al<end_); tint*=(1-.70*hole[...,None]); hgt-=.0014*hole; hgt+=.0008*np.exp(-((1-hole)/.35)**2)*(hole<.6)*(hole>.12)
        leal=seg_dist(P,edge,1)[1]; hgt+=.0030*np.exp(-de/.055)*ori(np.pi/2,.090,.016,73)*(.4+1.2*N(12,74))
        # folds follow the pull: from the laced ribs towards the free edge, and slantwise from corner to corner of a bay. No two alike, none at a fixed distance
        sg=1 if k!=1 else 1; amp=np.clip((N(5,12)-.38)*2.6,0,1); amp2=np.clip((N(4,14)-.42)*2.8,0,1); amp3=np.clip((N(6,75)-.45)*3,0,1)
        hgt+=.0029*np.maximum(ori(1.05*sg,.42,.050,76),0)**1.5*amp+.0026*np.maximum(ori(-.62*sg,.27,.036,77),0)**1.5*amp2+.0021*np.maximum(ori(1.45,.30,.026,78),0)**1.6*amp3
        for q in range(4):                                            # small tears, closed with a few turns of thread
            cx,cy=(pr.uniform(.95,2.7),pr.uniform(-.35,.55)) if k<2 else (pr.uniform(.5,1.7),pr.uniform(-.25,.25)); L=pr.uniform(.012,.030); an=pr.uniform(0,3.14); ca,sa=np.cos(an),np.sin(an); a=(P[...,0]-cx)*ca+(P[...,1]-cy)*sa; b=-(P[...,0]-cx)*sa+(P[...,1]-cy)*ca+.0016*np.sin(a*170+q)
            if (np.min(np.where((np.abs(a)<L)&(np.abs(b)<.01),dr,9.))<.03): continue
            gap=np.exp(-(b/.0009)**2)*(np.abs(a)<L); tint*=(1-.55*gap)[...,None]; hgt-=.0010*np.exp(-np.abs(b)/.006)*np.exp(-(a/(L*1.3))**4)
            for z in np.arange(-L,L,.0052): z=z+pr.uniform(-.0014,.0014); m=(np.abs(a-z-b*pr.uniform(-.5,.5))<.00075)&(np.abs(b)<pr.uniform(.0035,.0062)); tint[m]=tint[m]*.35+np.array([.42,.36,.26]); hgt[m]+=.0006
        for i in range(5):                                            # creases from having lain folded
            a=pr.uniform(-.25,.25)+(np.pi/2 if i%2 else 0); d=(P[...,0]-(1.0+.45*i if k<2 else .5+.35*i))*np.cos(a)+(P[...,1]-(-.1+.12*i if k<2 else 0))*np.sin(a)+.006*(N(14,20+i)-.5); hgt+=.0016*np.exp(-np.abs(d)/.004); tint*=(1-.10*np.exp(-np.abs(d)/.003))[...,None]
        hgt+=.0008*N(70,15)+.0012*N(33,16)
        hgt=nd.gaussian_filter(hgt,.0009/px); gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*px); gy=(np.roll(hgt,-1,0)-np.roll(hgt,1,0))/(2*px)
        n=np.stack([-gx,-gy],-1); n/=np.sqrt(1+(n**2).sum(-1,keepdims=True))
        rel=nd.gaussian_filter(hgt,.0016/px); keep=(1-np.exp(-(dr/.016)**2))*(1-np.exp(-(de/.030)**2)); high=np.clip(.5+(rel-np.median(rel))*keep/.016,0,1)      # relief in metres for the vertex program, nothing where stitches and spars touch
        cav=np.clip(1-(nd.gaussian_filter(hgt,.012/px)-hgt)*190,.45,1); wear=np.clip(np.exp(-dh/.012)*.8+.3*speck,0,1)
        mean=(tint*(dr<2)[...,None]).reshape(-1,3).mean(0); print(tag,'tint mean',mean.round(2),'median',np.median(tint,(0,1)).round(2))
        a=np.concatenate([srgb(np.clip(tint*.5,0,1)),np.clip(thick*.25,0,1)[...,None]],-1); save('cloth'+tag,a,np.concatenate([np.clip(n*.5+.5,0,1),cav[...,None],high[...,None]],-1),M)
