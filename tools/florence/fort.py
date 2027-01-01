"""Deep battlement galleries on tall brackets, roofs over any convex block with a court in it, and the painted arms of the Republic (docs/FLORENCE.md)"""
from lib import *
from arch import *
def offs(pts,o):
    n=len(pts); R=[]
    for i in range(n):
        a=np.array(pts[i],float); d1=a-np.array(pts[i-1]); d2=np.array(pts[(i+1)%n])-a; f=lambda d:np.array([-d[1],d[0]])/np.hypot(*d); n1,n2=f(d1),f(d2); R.append(a+(n1+n2)/(1+n1@n2)*o)
    return R
def wedge(m,mat,prof,w,rng=None,tint=None,cap=None):
    """one bracket: profile (out, up) pulled through the width w, middle of its back at the origin. Film level: laid in three or four stones, each a little off"""
    q=np.asarray(prof,float); h=q[:,1].max(); cuts=[0,h] if rng is None or not m.cine else [0,*(h*np.array([.24,.47,.72])+rng.normal(0,.02*h,3)),h]
    for a,b in zip(cuts[:-1],cuts[1:]):
        g=Polygon(q).intersection(sbox(-.01,a+(.005 if a else 0),99,b)); 
        if g.is_empty: continue
        dx,dz,t=(0,0,1) if rng is None else (rng.normal(0,.007),rng.normal(0,.008),rng.uniform(.88,1.08)); tt=(np.ones(3) if tint is None else np.asarray(tint)*np.ones(3))*t
        with m.push(T(dx,0,dz),RY(-pi/2),T(0,0,-w/2)): m.extrude(mat,g,0,w,tint=tt,back=True,smooth=False)      # local x -> out (+z)
def machicoulis(m,mat,pts,y0,ys,yt,out,n,bw=.45,arch='round',k=.9,closed=True,seed=0,capmat=None,foot=.10,fill=None,slab=.20):
    """gallery foot all round a block: tall brackets from y0 to ys, arches on them, a closed band up to yt that stands `out` proud. pts: plan, outside to the right of travel. n: arches on each side.
    fill(m,i,k,x,clear): what is painted on the wall between two brackets"""
    N=len(pts); E=range(N if closed else N-1); h=ys-y0; rng=np.random.default_rng(seed); prof=[(0,0),(foot,0),(foot+.02,h*.03),(out*.36,h*.34),(out*.66,h*.64),(out-.03,h*.97-slab),(out-.03,h-slab),(0,h-slab)]; nr=lambda d:np.array([-d[1],d[0]])/np.hypot(*d)
    for i in E:
        a,b=np.asarray(pts[i],float),np.asarray(pts[(i+1)%N],float); L=np.hypot(*(b-a)); p=L/n[i]; c=p-bw
        with m.push(wallframe(a,b,0)):
            if m.near:
                H=[round_arch((q+.5)*p,ys-.01,c,c/2+.01,16 if m.cine else 9) if arch=='round' else pointed((q+.5)*p,ys-.01,c,c*np.sqrt(k*k-(k-.5)**2)+.01,k,8 if m.cine else 4) for q in range(n[i])]; f=sbox(0,ys,L,yt).difference(unary_union(H))
                wall(m,mat,f,[],z=out); blocks(m,mat,f,[],ch=(.24,.34),bl=(.3,.75),proud=(.006,.03),bevel=.014,z=out,seed=seed+i*7)
                m.quad(mat,(0,y0-.02,0),(L,y0-.02,0),(L,yt,0),(0,yt,0)); m.quad(mat,(0,yt,out),(0,yt,0),(L,yt,0),(L,yt,out))
                for q,g in enumerate(H):
                    ring=np.array(g.exterior.coords)[1:-1]; open_reveal(m,mat,g,0,out)
                    if fill: fill(m,i,q,(q+.5)*p,c)
                for q in range(n[i]+1):
                    x=q*p; w=bw if 0<q<n[i] else bw/2+.02; x=x if 0<q<n[i] else x+(w/2 if q==0 else -w/2)
                    with m.push(T(x,y0,0)): wedge(m,mat,prof,w,rng); m.box(capmat or mat,-w/2-(.04 if w==bw else 0),h-slab,0,w/2+(.04 if w==bw else 0),h,out+.03)
            else: m.quad(mat,(0,y0,0),(L,y0,0),(L,ys,out),(0,ys,out)); m.box(mat,0,ys,0,L,yt,out,skip='k')
    for i in(range(N) if closed else range(1,N-1)):
        a,b,c_=(np.asarray(pts[j%N],float) for j in(i-1,i,i+1)); n1,n2=nr(b-a),nr(c_-b); bi=(n1+n2)/(1+n1@n2)*out; o=b+bi; A,B=b+n1*out,b+n2*out
        if (b-a)@n2/np.hypot(*(b-a))<.05: continue      # an inner corner
        P=Polygon([A,o,B,b]); m.prism(mat,[A,o,B,b],ys,yt); m.poly(mat,P,ys,plane='xz',flip=True)
        if m.near:
            for s,e,z_ in((A,o,1),(o,B,1)):
                with m.push(wallframe(s,e,0)): blocks(m,mat,sbox(0,ys,out,yt),[],ch=(.24,.34),bl=(.3,.75),proud=(.006,.03),bevel=.014,seed=seed+90+i)
            l=np.hypot(*bi); u=bi/l; M=np.eye(4); M[:3,2]=(u[0],0,u[1]); M[:3,0]=np.cross((0,1,0),M[:3,2]); M[:3,3]=(b[0],y0,b[1]); s=l/out
            with m.push(M): wedge(m,mat,[(x_*s*.985 if x_>foot+.03 else x_,y_) for x_,y_ in prof],bw*1.1,rng); m.box(capmat or mat,-bw*.6,h-slab,0,bw*.6,h,l*.985)
        else: m.add(mat,[(b[0],y0,b[1]),(A[0],ys,A[1]),(o[0],ys,o[1]),(B[0],ys,B[1])],[[0,1,2],[0,2,3]]) if True else None
    return [b for b in offs(pts,out)] if closed else None
def _half(c,nx,s,big=40000):
    """region of the plane where nx.(p) <= s"""
    nx=np.asarray(nx,float); l=np.hypot(*nx); nx=nx/l; s=s/l; t=np.array([-nx[1],nx[0]]); p=nx*s; return Polygon([p+t*big,p-t*big,p-t*big-nx*big*2,p+t*big-nx*big*2])
def skel_roof(m,outer,hole=None,y=0.,k=.33,mat='roof_coppo',hy=None,wallmat=None):
    """tiled roof of one pitch k over a convex block, falling to all its edges and to a convex court. outer: plan with the outside to the right of travel; eaves at y (court eaves at hy)"""
    def lines(pts,sg):
        R=[]
        for i in range(len(pts)):
            a,b=np.asarray(pts[i],float),np.asarray(pts[(i+1)%len(pts)],float); d=(b-a)/np.hypot(*(b-a)); n=np.array([-d[1],d[0]])*-sg; R.append((n,-n@a,a,b))      # height over the edge = n.p + c, grows away from it
        return R
    O=lines(outer,1); base=Polygon(outer); base=base if base.is_valid else base.buffer(0); dy=0 if hy is None else (hy-y)/k
    Hh=[] if hole is None else [(n,c+dy,a,b) for n,c,a,b in lines(hole,-1)]      # hole walked like a block of its own: outside (the roof) to the right
    if Hh: base=base.difference(Polygon(hole))
    le=lambda A,B:_half(0,A[0]-B[0],B[1]-A[1]) if np.hypot(*(A[0]-B[0]))>1e-7 else (base.envelope.buffer(9) if A[1]<=B[1]+1e-9 else Polygon())
    faces=[]
    for A in O:
        g=base
        for B in O:
            if B is not A: g=g.intersection(le(A,B))
        if Hh: g=g.intersection(unary_union([le(A,B) for B in Hh]))
        faces.append((A,g))
    for A in Hh:
        g=base
        for B in Hh:
            if B is not A: g=g.intersection(le(B,A))
        for B in O: g=g.intersection(le(A,B))
        faces.append((A,g))
    E={}
    for (n,c,a,b),g in faces:
        for q in(g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon' or q.area<.05: continue
            q=q.simplify(.01); d=(b-a)/np.hypot(*(b-a)); ho=lambda p:y+k*(n@np.asarray(p)+c)
            for part in convex_parts(q):
                R=np.array(part.exterior.coords)[:-1]; R=R if area2(R)>0 else R[::-1]; R=R[::-1]      # ccw seen from above with z south = clockwise in (x,z)
                P=[(p[0],ho(p),p[1]) for p in R]; nP=np.cross(np.subtract(P[1],P[0]),np.subtract(P[2],P[0])); P=P if nP[1]>0 else P[::-1]; n_=len(P)
                j=min(range(n_),key=lambda i:abs(P[i][1]-y-(0 if hy is None else 0))+abs(P[(i+1)%n_][1]-P[i][1])*9+min(0,(np.hypot(P[(i+1)%n_][0]-P[i][0],P[(i+1)%n_][2]-P[i][2])-.05))*-99)
                flat=abs(P[(j+1)%n_][1]-P[j][1])<.02; eave=min(P[j][1],P[(j+1)%n_][1])<ho(a)+.02 and flat
                m.hip=True; (slope(m,P[j:]+P[:j],mat) if eave else _inner(m,P[j:]+P[:j],mat,(d[0],0,d[1]))); m.hip=False
                for i in range(n_):
                    s,e=P[i],P[(i+1)%n_]; key=tuple(sorted((tuple(np.round(s,1)),tuple(np.round(e,1))))); E[key]=E.get(key,0)+1
                    if E[key]==2 and abs(s[1]-e[1])+1<99:
                        mid=(np.array(s)+e)/2; top=True; 
                        if max(s[1],e[1])>y+.3 and not _valley(faces,mid,k,y): lo,hi=(s,e) if s[1]<=e[1] else (e,s); ridge_tiles(m,lo,hi,mat,r=.13)
def _valley(faces,p,k,y):
    """True when the roof rises on both sides of this line"""
    def h(x,z):
        v=[y+k*(n@np.array([x,z])+c) for (n,c,a,b),g in faces if not g.is_empty and g.buffer(.02).contains(shapely.Point(x,z))]; return v[0] if v else None
    for t in(0,pi/4,pi/2,3*pi/4):
        a,b=h(p[0]+.4*np.cos(t),p[2]+.4*np.sin(t)),h(p[0]-.4*np.cos(t),p[2]-.4*np.sin(t))
        if a is not None and b is not None and a>p[1]+.02 and b>p[1]+.02: return True
    return False
def _inner(m,P,mat,d):
    """roof piece that has no eave of its own"""
    P=np.asarray(P,float); N=np.zeros(3); n=len(P)
    for i in range(1,n-1): N+=np.cross(P[i]-P[0],P[i+1]-P[0])
    N/=np.linalg.norm(N); u=np.cross((0,1,0),N); u/=np.linalg.norm(u); v=np.cross(N,u); lo=P[np.argmin(P@v)]; UV=np.c_[(P-lo)@u,(P-lo)@v]; m.add(mat,P-(N*.035 if m.cine else 0),[[0,i,i+1] for i in range(1,n-1)],UV=UV)
    if m.cine and mat in('roof_coppo','roof_embrice'): W=P@m.M[:3,:3].T+m.M[:3,3]; m.planes.append(dict(pts=np.round(W,3).tolist(),uv=np.round(UV,3).tolist(),hip=True))
def convex_parts(q,depth=0):
    q=q.simplify(.005); c=np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]; n=len(c)
    if depth>6 or (not q.interiors and q.area>q.convex_hull.area*.9995): return [q]
    a=np.roll(c,1,0)-c; b=np.roll(c,-1,0)-c; cr=b[:,0]*a[:,1]-b[:,1]*a[:,0]; best=None; K=np.where(cr<-1e-4)[0]; cand=[]
    for i in K: cand+=[(c[i],b[i]),(c[i],a[i])]
    for h in q.interiors:
        r=np.array(h.coords)[:-1]; cand+=[(r[i],r[(i+1)%len(r)]-r[i]) for i in range(len(r))]
    for p,d in cand[:16]:
        d=d/np.hypot(*d); L=shapely.LineString([p-d*300,p+d*300]); g=[t for t in shapely.ops.split(q,L).geoms if t.area>1e-4] if not q.interiors else [t for s in(1,-1) for t in (lambda w:w.geoms if hasattr(w,'geoms') else [w])(q.intersection(_half(0,np.array([-d[1],d[0]])*s,np.array([-d[1],d[0]])@p*s))) if t.geom_type=='Polygon' and t.area>1e-4]
        if len(g)<2: continue
        v=sum(t.convex_hull.area-t.area+sum(9 for _ in t.interiors) for t in g)
        if best is None or v<best[0]: best=(v,g)
    return [q] if best is None else [z for t in best[1] for z in convex_parts(t,depth+1)]
# ---------------------------------------------------------------- painted arms
def smooth_(pts,n=6):
    p=np.asarray(pts,float); N=len(p); out=[]
    for i in range(N):
        a,b,c,d=p[i-1],p[i],p[(i+1)%N],p[(i+2)%N]
        for t in np.linspace(0,1,n,endpoint=False): out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return Polygon(out).buffer(0)
def mir(g): return unary_union([g,shapely.affinity.scale(g,-1,1,origin=(0,0))])
def lily(n=6):
    """the lily of Florence, with its two stamens; about 1 x 1"""
    mid=smooth_([(0,.62),(.09,.40),(.14,.20),(.09,.02),(.04,-.08),(-.04,-.08),(-.09,.02),(-.14,.20),(-.09,.40)],n); side=smooth_([(.06,-.06),(.13,.10),(.22,.26),(.36,.30),(.46,.18),(.43,.03),(.33,.0),(.35,.10),(.30,.15),(.23,.08),(.16,-.07)],n); st=unary_union([shapely.LineString([(.05,-.04),(.13,.22),(.19,.42)]).buffer(.016),circle(.20,.45,.035,8)]); foot=smooth_([(0,-.14),(.05,-.16),(.12,-.28),(.16,-.42),(.09,-.38),(.05,-.48),(0,-.56),(-.05,-.48),(-.09,-.38),(-.16,-.42),(-.12,-.28),(-.05,-.16)],n); return unary_union([mid,mir(side),mir(st),sbox(-.19,-.13,.19,-.07),foot])
def eagle(n=5):
    body=smooth_([(0,.30),(.10,.22),(.13,.02),(.08,-.16),(0,-.22),(-.08,-.16),(-.13,.02),(-.10,.22)],n); head=smooth_([(.0,.26),(.06,.34),(.05,.46),(-.03,.50),(-.10,.45),(-.19,.42),(-.10,.39),(-.06,.33)],n); w=[shapely.LineString([(.08,.20),(.24,.34),(.36,.40)]).buffer(.05)]
    for i,(x,y) in enumerate(((.46,.30),(.47,.14),(.42,-.02),(.34,-.14),(.24,-.20))): w.append(shapely.LineString([(.10+.05*(5-i)*.9,.33-.05*i),((.12+x)/1.9,(.30+y)/1.9+.03),(x,y)]).buffer(.032))
    legs=[shapely.LineString([(.06,-.10),(.16,-.26),(.20,-.34)]).buffer(.025)]+[shapely.LineString([(.20,-.33),(.20+.09*np.cos(t),-.33+.09*np.sin(t))]).buffer(.012) for t in(-2.4,-1.6,-.8,.2)]; tail=unary_union([shapely.LineString([(0,-.16),(.0+dx,-.50)]).buffer(.030) for dx in(-.12,-.06,0,.06,.12)]); return unary_union([body,head,mir(unary_union(w)),mir(unary_union(legs)),tail])
def dragon(n=5):
    return unary_union([shapely.LineString([(-.42,-.30),(-.30,-.42),(-.12,-.36),(.02,-.46),(.18,-.38),(.30,-.48),(.44,-.40)]).buffer(.035),smooth_([(-.52,-.24),(-.42,-.20),(-.38,-.30),(-.48,-.34)],n),smooth_([(-.10,-.34),(.02,-.20),(.14,-.24),(.10,-.38)],n)])
def key(s):
    g=unary_union([shapely.LineString([(0,-.36),(0,.34)]).buffer(.028),circle(0,-.44,.10,14).difference(circle(0,-.44,.055,12)),sbox(.02,.16,.17,.34).difference(unary_union([sbox(.06,.20,.11,.24),sbox(.11,.27,.18,.30)])),sbox(-.055,-.32,.055,-.28)]); return shapely.affinity.rotate(shapely.affinity.scale(g,s,1,origin=(0,0)),-38*s,origin=(0,0))
_TX={}
def text_poly(s,h=1.):
    """letters as outlines, traced from a public font drawn large"""
    if s in _TX: return _TX[s]
    from PIL import Image,ImageDraw,ImageFont; f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',60); w=int(f.getlength(s))+8; I=Image.new('L',(w,76),0); ImageDraw.Draw(I).text((4,2),s,255,font=f); A=np.asarray(I)>127; R=[]
    for y in range(0,76,2):
        r=A[y]; d=np.flatnonzero(np.diff(np.r_[0,r.astype(int),0])); R+=[shapely.box(a,76-y-2.05,b,76-y+.05) for a,b in zip(d[::2],d[1::2])]
    g=unary_union(R).buffer(.01).simplify(1.1); g=shapely.affinity.translate(g,-w/2,-38); _TX[s]=shapely.affinity.scale(g,h/45,h/45,origin=(0,0)); return _TX[s]
W_,R_c,B_,G_,Y_,K_=(1.20,1.12,.95),(.66,.13,.085),(.13,.19,.38),(.20,.31,.15),(.98,.68,.23),(.10,.09,.08)      # lime, red earth and madder, azurite gone dull, green earth, ochre: what years in the weather leave
SH=Polygon([(-.5,.62),(.5,.62),(.5,-.02),(.44,-.24),(.30,-.44),(.14,-.57),(0,-.64),(-.14,-.57),(-.30,-.44),(-.44,-.24),(-.5,-.02)])
def arms(kind):
    """list of (shape, colour) on a shield 1 wide, 1.26 high. Order of the nine on the palace, from its north corner [P, photographs of today's repainted row]"""
    A=shapely.affinity; L=lily()
    if kind==0: return W_,[(unary_union([sbox(-.13,-.7,.13,.7),sbox(-.6,-.02,.6,.24)]),R_c)]
    if kind==1: return W_,[(A.translate(L,0,.02),R_c)]
    if kind==2: return W_,[(sbox(0,-.7,.6,.7),R_c)]
    if kind==3: return R_c,[(key(1),Y_),(key(-1),Y_)]
    if kind==4: return B_,[(A.rotate(A.scale(text_poly('LIBERTAS'),.215,.24,origin=(0,0)),-46,origin=(0,0)),Y_),(A.rotate(unary_union([sbox(-.62,.17,.62,.20),sbox(-.62,-.20,.62,-.17)]),-46,origin=(0,0)),Y_)]
    if kind==5: return W_,[(dragon(),G_),(A.scale(A.translate(eagle(),0,.10),.95,.95,origin=(0,0)),R_c)]
    if kind==6: return R_c,[(A.translate(L,0,.02),W_)]
    if kind==7:
        s=A.scale(L,.26,.30,origin=(0,0)); return B_,[(unary_union([A.translate(s,x,y) for x,y in((-.30,.16),(0,.16),(.30,.16),(-.16,-.12),(.16,-.12),(0,-.38))]),Y_),(unary_union([sbox(-.5,.46,.5,.53)]+[sbox(x-.05,.36,x+.05,.5) for x in(-.36,-.12,.12,.36)]),R_c)]
    s=A.scale(L,.26,.30,origin=(0,0)); return B_,[(sbox(0,-.7,.6,.7),Y_),(unary_union([sbox(0,y,.6,y+.12) for y in(-.60,-.36,-.12,.12,.36)]),R_c),(unary_union([A.translate(s,x,y) for x,y in((-.34,.36),(-.15,.36),(-.25,.10),(-.34,-.14),(-.15,-.14))]),Y_)]
def panel_arms(m,x,y0,y1,w,kind,rng):
    """a painted panel that fills the wall between two brackets: frame, green ground with ornament in the corners, the shield on it. True fresco on plaster, worn"""
    mt='wall_plaster_white'; f=lambda c: np.array(c)*rng.uniform(.80,1.0); h=y1-y0; cy=(y0+y1)/2; k=min(w*.80,h*.72); cy_=cy+.01*k
    m.extrude(mt,sbox(x-w/2,y0,x+w/2,y1),0,.03,tint=f((1.30,1.22,1.02)),smooth=False); m.poly(mt,sbox(x-w/2+.06,y0+.06,x+w/2-.06,y1-.06),.034,f((.46,.40,.16))); m.poly(mt,sbox(x-w/2+.10,y0+.10,x+w/2-.10,y1-.10),.038,f((.34,.48,.34)))
    for sx in(-1,1):
        for sy in(-1,1): m.poly(mt,foil(x+sx*(w/2-.24),cy+sy*(h/2-.24),.075,4,pi/4,4),.042,f((1.2,1.05,.7)))
    A=shapely.affinity; pl=lambda g:A.translate(A.scale(g,k,k,origin=(0,0)),x,cy_); g=SH; m.poly(mt,pl(SH.buffer(.035)),.044,f((1.25,1.1,.75))); c,L=arms(kind%9); m.extrude(mt,pl(SH),.03,.062,tint=f(c),smooth=False)
    for i,(s,t) in enumerate(L): m.poly(mt,pl(s.intersection(SH)),.066+.003*i,f(t))
