"""Aisles, tribunes, chapels and the small exedrae of Santa Maria del Fiore. Heights were read from the owner's photograph taken on the campanile (camera
fitted to the known plan, about 1 m uncertain): ledge of the chapels 21 m, gallery rail round aisles, sacristies and tribunes 33.3 m, tribune domes 10 m high."""
from lib import *
import cupola
nz_=cupola.nz
WM,GM,PM='marble_white','marble_green','marble_pink'
TE=20.7; YG=33.3; GH=2.55; HW=YG-GH      # chapel wall, gallery rail, height of the gallery, top of the wall under it
def D():
    import duomo; return duomo
def star(x,y,r):
    """six-lobed opening of the parapet"""
    P=lambda a,k: (x+r*k*np.cos(a),y+r*k*np.sin(a))
    return unary_union([Polygon([P(a-1.2,.30),P(a-.36,.72),P(a,1),P(a+.36,.72),P(a+1.2,.30)]) for a in np.arange(6)*pi/3+pi/6]+[circle(x,y,r*.34,12)]).buffer(0)
def gallery(m,path,y,h=GH,out=1.05,closed=False,pitch=1.12,style='star'):
    """the ballatoio: pointed arches on brackets with little roundels, a frieze of dark quatrefoils, a slab, and a pierced parapet: six-lobed stars in square
    panels (tribunes) or a close row of small arches (aisles)"""
    n=len(path); Pq=[np.asarray(q,float) for q in path]
    def mitre(i):      # how far slab and parapet run on past corner i, so that two sides meet in their outer edge
        if not closed and i in(0,n-1): return 0.
        d1=Pq[i%n]-Pq[(i-1)%n]; d2=Pq[(i+1)%n]-Pq[i%n]; return float(np.clip(np.tan(-np.arctan2(d1[0]*d2[1]-d1[1]*d2[0],d1@d2)/2),-.9,.9))
    for i in range(n if closed else n-1):
        a,b=np.asarray(path[i],float),np.asarray(path[(i+1)%n],float); L=np.hypot(*(b-a))
        if L<.3: continue
        e0,e1=mitre(i),mitre(i+1); hc=h*.47; corbel_table(m,WM,a,b,y,hc,out,pitch,arch='pointed')
        with m.push(wallframe(a,b,y+hc)):
            k=max(1,int(round(L/pitch))); p=L/k
            m.box(WM,-e0*(out+.10),0,-.3,L+e1*(out+.10),.10,out+.10); m.box(WM,-e0*out,.10,0,L+e1*out,.40,out,skip='b')
            if m.near:
                for j in range(k*2): m.poly(GM,foil((j+.5)*p/2,.25,.105,4,0,3 if not m.cine else 6),out+.004,tint=.85)
                if m.cine:
                    for j in range(k):
                        c=circle((j+.5)*p,-hc*.30,p*.24,16); m.extrude(WM,c.difference(circle((j+.5)*p,-hc*.30,p*.17,16)),0,.07); m.poly(GM,foil((j+.5)*p,-hc*.30,p*.15,6,0,4),.02)
            m.box(WM,-e0*(out+.16),.40,-.3,L+e1*(out+.16),.54,out+.16)
            H=h-hc-.54-.17; face=sbox(-e0*out,0,L+e1*out,H); y0=.54
            if m.near:
                if style=='star': hol=[star((j+.5)*p,H*.5,min(p*.33,H*.35)) for j in range(k)]
                else: kk=max(1,int(round(L/.40))); pp=L/kk; hol=[pointed((j+.5)*pp,.10,pp*.56,H-.22,1,4) for j in range(kk) if (j+.5)*pp%5.2>.55]
                with m.push(T(0,y0,out)):
                    m.extrude(WM,face.difference(unary_union(hol)),-.17,0,back=True,smooth=False)
                    if style=='star':
                        for j in range(k): q=sbox((j+.05)*p,H*.05,(j+.95)*p,H*.95); m.extrude(WM,q.difference(q.buffer(-.055,join_style=2)),0,.035)
            else: m.box(WM,-e0*out,y0,out-.17,L+e1*out,y0+H,out)
            m.box(WM,-e0*(out+.12),y0+H,out-.26,L+e1*(out+.12),h-hc,out+.12)
def strings(m,L,rows,x0=0):
    for y,h,o,mt in rows: m.box(mt,x0,y,0,L,y+h,o,skip='kb')
def lozenges(x0,x1,y0,y1,step):
    n=max(1,int((x1-x0)/step)); w=(x1-x0)/n; r=(y1-y0)/2*.86; yc=(y0+y1)/2; O=[]
    for j in range(n): x=x0+(j+.5)*w; q=min(r,w*.42); O.append((GM,Polygon([(x-q,yc),(x,yc-r),(x+q,yc),(x,yc+r)]).difference(circle(x,yc,r*.42,8)),0))
    return O
def hexes(x0,x1,y0,y1,n,frame=.17):
    """tall white fields between green strips, each with a six-sided line and a small rose in the middle"""
    o=[]; w=(x1-x0)/n
    for j in range(n):
        a,b=x0+j*w,x0+(j+1)*w; o.append((GM,sbox(a+.01,y0,a+frame,y1),0)); xc=(a+frame+b)/2; hw=(b-a-frame)/2*.62
        if hw>.12:
            q=Polygon([(xc-hw,y0+.35+hw*.9),(xc,y0+.28),(xc+hw,y0+.35+hw*.9),(xc+hw,y1-.35-hw*.9),(xc,y1-.28),(xc-hw,y1-.35-hw*.9)])
            o.append((GM,q.difference(q.buffer(-.055,join_style=2)),0)); o.append((PM,foil(xc,(y0+y1)/2,min(.16,hw*.6),4,0,4),0))
    o.append((GM,sbox(x1-.01-frame*.5,y0,x1-.01,y1),0)); return o
def squares(x0,x1,y0,y1,n):
    w=(x1-x0)/n; Q=[sbox(x0+j*w+.14,y0,x0+(j+1)*w-.14,y1) for j in range(n)]; return [(GM,q.difference(q.buffer(-.27,join_style=2)),0) for q in Q]
def arch_field(m,x,y,r,inl):
    """blind round arch: raised white band, green line inside, three framed fields"""
    a=round_arch(x,y,2*r,r,18 if m.near else 8); up=sbox(x-9,y+.02,x+9,y+9)
    if not m.near: m.poly(GM,a.difference(a.buffer(-.3)).intersection(up),.02); return
    m.extrude(WM,round_arch(x,y,2*r+.62,r+.31,24).difference(a),0,.13); inl.append((GM,round_arch(x,y+.02,2*r-.10,r-.05,18).difference(round_arch(x,y+.02,2*r-.46,r-.23,18)).intersection(up),0))
    q=round_arch(x,y+.12,2*r-.86,r-.43,18); w=(2*r-.86)/3
    for j in(-1,0,1):
        p=q.intersection(sbox(x+j*w-w/2+.10,y,x+j*w+w/2-.10,y+9)).buffer(0)
        if p.area>.25 and p.geom_type=='Polygon': inl.append((GM,p.difference(p.buffer(-.10,join_style=2)),0))
def spandrels(x0,x1,y0,y1,xs,r,ys):
    """green framed triangles between the arches, pink inside"""
    f=sbox(x0,y0,x1,y1).difference(unary_union([round_arch(x,ys-6,2*r+.75,6+r+.38,24) for x in xs])); o=[]
    for g in getattr(f,'geoms',[f]):
        g=g.buffer(-.05,join_style=2)
        for q in getattr(g,'geoms',[g]):
            if q.area<.12: continue
            k=q.buffer(-.17,join_style=2); o.append((GM,q.difference(k),0)); k=k.buffer(-.12,join_style=2); o+=[(PM,z,0) for z in getattr(k,'geoms',[k]) if z.area>.05]
    return o
def foot(m,L):
    m.box(WM,0,0,0,L,.55,.75,skip='kb'); m.box(WM,0,.55,0,L,1.1,.45,skip='kb'); m.box(GM,0,1.1,0,L,1.45,.24,skip='kb'); m.box(WM,0,1.45,0,L,1.61,.32,skip='kb')
def chapel(m,L,n,win=None):
    """outer wall of a chapel, n arch bays wide: square fields, two rows of six-sided fields, round arches, a plain ledge. win: the bay with the tall window"""
    b=L/n; pw=.46; inl=[]; ops=[D().tall_window(m,(win+.5)*b,7.9,1.75 if b>3.6 else 1.45,8.0,2.3)] if win is not None else []; r=b/2-.62; ys=TE-1.05-r
    if m.lod<1:
        for j in range(n):
            x0,x1=j*b+pw*.7,(j+1)*b-pw*.7; inl+=squares(x0,x1,2.0,6.1,2)
            if j!=win: inl+=hexes(x0,x1,8.0,11.5,3)+hexes(x0,x1,12.0,15.2,3)
            if m.cine: inl+=lozenges(x0,x1,6.86,7.24,.5)
        inl+=spandrels(.25,L-.25,ys-.02,TE-.42,[(j+.5)*b for j in range(n)],r,ys)
    for j in range(n):
        if j!=win: arch_field(m,(j+.5)*b,ys,r,inl)
    D().put(m,WM,sbox(0,0,L,TE),ops,inl); foot(m,L)
    strings(m,L,((6.25,.16,.16,WM),(6.41,.20,.05,GM),(7.32,.14,.14,WM),(7.46,.22,.05,GM),(11.60,.22,.05,GM),(11.82,.10,.10,WM)))
    for j in range(n):
        for xa,xb in (((j*b,(j+.5)*b-1.75),((j+.5)*b+1.75,(j+1)*b)) if j==win else ((j*b,(j+1)*b),)):
            if xb>xa+.05: strings(m,xb,((15.35,.16,.16,WM),(15.51,.20,.05,GM)),xa)
    for j in range(n+1):       # narrow piers with long green panels
        x0,x1=max(0,j*b-pw/2),min(L,j*b+pw/2); m.box(WM,x0,1.6,0,x1,ys+.05,.20,skip='kb')
        if m.near and x1-x0>.24:
            for y0,y1 in((2.0,6.1),(8.0,11.4),(12.1,15.1)): m.box(GM,x0+.10,y0,.20,x1-.10,y1,.21,skip='kb')
    m.box(GM,0,TE-.34,0,L,TE-.12,.05,skip='kb')
def ledge(m,ou):
    """the wide plain slabs on the head of the chapels, black with lichen, with their moulded edge"""
    cornice(m,WM,ou,TE-.12,.42,.50)
    for i in range(len(ou)-1):
        a,b=np.array(ou[i]),np.array(ou[i+1]); L=np.hypot(*(b-a)); rng=np.random.default_rng(i+int(L*9)); x=-.4
        with m.push(wallframe(a,b,0)):
            while x<L+.4: x1=min(x+(rng.uniform(.9,1.7) if m.near else 99),L+.4); cupola.rough_block(m,'stone_serena',x+.006,TE+.18,-1.35,x1-.006,TE+.36+rng.normal(0,.012),.46,rng,.010,tint=rng.uniform(.55,.8)*np.array([1.12,1.05,.92]),skip='',drop=.03); x=x1
def upper(m,L,win=True):
    """one side of the upper body between terrace and gallery: striped marbles, a great round arch, the tall two-light window with its ogee gable"""
    r=min(L/2-.95,4.2); ys=HW-.55-r; x=L/2; y0=TE+.3; yb=y0+1.7; w=min(2.1,L*.24); h=ys+r*.42-yb; cw=1.55 if win else 0; inl=[]
    ops=[bifora(m,x,yb,w,h,WM,depth=.95,frame=(GM,.14,.03))] if win else []
    if m.near:
        z0=y0+1.0
        for a,b in ((.35,x-cw),(x+cw,L-.35)): inl+=hexes(a,b,z0,z0+2.6,max(1,int(round(b-a)))) if b-a>.6 else []
        for a,b in ((.1,x-cw),(x+cw,L-.1)):
            if b-a>.5: inl+=[(GM,sbox(a,z0+2.85,b,z0+3.2),0),(PM,sbox(a,z0+3.5,b,z0+4.3),0),(GM,sbox(a,z0+4.6,b,z0+4.85),0)]+lozenges(a,b,z0+5.0,z0+5.55,.46)
        inl+=spandrels(.2,L-.2,ys,HW-.12,[x],r,ys); q=round_arch(x,ys+.1,2*r-.5,r-.25,24)
        for s in(-1,1):       # the two quarter fields beside the gable
            x0,x1=sorted((x+s*(cw+.1),x+s*9)); p=q.intersection(sbox(x0,ys+.1,x1,ys+9))
            if p.area>.6 and p.geom_type=='Polygon': inl+=[(GM,p.difference(p.buffer(-.20,join_style=2)),0),(GM,star(*p.centroid.coords[0],.26),0)]
        m.extrude(WM,round_arch(x,ys,2*r+.8,r+.4,30).difference(round_arch(x,ys,2*r,r,30)).intersection(sbox(0,ys,L,HW)),0,.16)
        if win:
            for s in(-1,1):
                for q,dx in enumerate((.30,.56)): column(m,PM if q else WM,x+s*(w/2+dx),.12,yb,yb+h-w*.866,.10,seg=8,cap='doric')
                m.box(WM,x+s*(w/2+.86)-.13,yb-.3,0,x+s*(w/2+.86)+.13,yb+h+.1,.34,skip='kb')
                with m.push(T(x+s*(w/2+.86),yb+h+.1,.17)): m.lathe(WM,[(.18,0),(.2,.12),(.12,.18),(.03,1.0),(.08,1.08),(0,1.2)],4,a0=pi/4,a1=2*pi+pi/4,smooth=False)
            hood=pointed(x,yb,w+.8,h+.4,1.0,8); m.extrude(WM,hood.difference(pointed(x,yb,w+.26,h+.12,1.0,8)),0,.26)
            t=np.linspace(0,1,12); hw=w/2+.55; yt=yb+h-.2; og=[(x-hw*(1-u)*(1-.55*np.sin(u*pi)),yt+1.55*u**1.25) for u in t]; O=Polygon(og+[(2*x-px,py) for px,py in og[::-1]]).buffer(0); m.extrude(WM,O.difference(O.buffer(-.16)).difference(hood),0,.22)
            with m.push(T(x,yt+1.5,.12)): m.lathe(WM,[(.08,-.1),(.06,.1),(.16,.25),(.08,.42),(0,.55)],8)
    D().put(m,WM,sbox(0,TE-1.0,L,HW),ops,inl); strings(m,L,((y0-.35,.55,.30,WM),(y0+.2,.42,.10,GM),(y0+.62,.16,.18,WM)))
def fly(m,L):
    """sloping wall between the tribune and the corner of the chapels, drawn from x = 0 (body) to L: small arches along the foot, bands of green, pink and
    carved white, a coping of roof tiles, a square pier with a tiled cap at the end"""
    y0=TE+.25; Lw=L-1.15; ya,yb=HW-.35,TE+2.55; th=.50; top=lambda x: ya+(yb-ya)*x/Lw
    pol=Polygon([(0,TE-1),(Lw,TE-1),(Lw,yb),(0,ya)]); m.extrude(WM,pol.difference(round_arch(.95,y0,.82,1.95,8)),-th,th,back=True,smooth=False)
    if m.near:
        inn=Polygon([(.12,y0),(Lw-.05,y0),(Lw-.05,yb-.34),(.12,ya-.34)]).buffer(0); rng=np.random.default_rng(int(L*77)); I=inn.intersection
        lay=[(GM,I(sbox(1.7,y0+.05,L,y0+.42))),(GM,I(sbox(0,y0+3.05,L,y0+3.45))),(PM,I(sbox(0,y0+3.75,L,y0+4.75))),(GM,I(sbox(0,y0+5.05,L,y0+5.35))),(GM,I(sbox(0,y0+6.15,L,y0+6.45))),(PM,I(sbox(0,y0+6.7,L,y0+7.2)))]
        for j in range(int((Lw-1.7)/.98)):
            x=2.15+j*.98; hh=min(2.35,top(x+.4)-.55-y0-.62)
            if hh>.5: lay+=[(GM,sbox(x-.49,y0+.5,x-.41,y0+.74+hh)),(GM,pointed(x,y0+.72,.32,hh-.22,1,6))]
        lay+=[(GM,I(g)) for _,g,_z in lozenges(.2,Lw,y0+5.5,y0+6.0,.44)]
        yq=y0+7.55; tr=Polygon([(.35,yq),(.35,ya-.75),(max(.36,(ya-.75-yq)/(ya-yb)*Lw),yq)]).buffer(0)
        if tr.area>.3: lay+=[(GM,tr.difference(tr.buffer(-.20,join_style=2))),(PM,tr.buffer(-.42,join_style=2))]
        lay.append((GM,Polygon([(0,ya-.10),(Lw,yb-.10),(Lw,yb-.28),(0,ya-.28)])))
        for sg in(1,-1):
            with m.push(T(0,0,sg*(th+.004)),RY(0 if sg>0 else pi)):
                for mt,g in lay:
                    if sg<0: g=shapely.affinity.scale(g,-1,1,origin=(0,0))
                    for q in getattr(g,'geoms',[g]):
                        if q.geom_type=='Polygon' and q.area>.002: m.poly(mt,q,0,rng.uniform(.88,1.1))
    # coping: moulded edge and roof tiles that run down with it, a hipped cap on the pier
    d=np.array([Lw,yb-ya]); d=d/np.hypot(*d); up=np.array([-d[1],d[0]]); o=th+.26
    m.extrude(WM,Polygon([(0,ya),(Lw,yb),(Lw+up[0]*.14,yb+up[1]*.14),(up[0]*.14,ya+up[1]*.14)]),-o,o,back=True,smooth=False)
    a=np.array([0,ya])+up*.16; b=np.array([Lw+.12,yb-.05])+up*.16; slope(m,[(b[0],b[1],o+.06),(b[0],b[1],-o-.06),(a[0],a[1],-o-.06),(a[0],a[1],o+.06)],'roof_coppo',eave=(0,1),thick=.06)
    px=L-.70; pw=.78; m.box(WM,px-pw-.12,TE-.2,-pw-.12,px+pw+.12,TE+.75,pw+.12); m.box(WM,px-pw,TE+.75,-pw,px+pw,TE+2.25,pw); m.box(WM,px-pw-.14,TE+2.1,-pw-.14,px+pw+.14,TE+2.35,pw+.14)
    if m.near:
        for q in range(4):
            with m.push(T(px,0,0),RY(q*pi/2),T(0,TE+1.5,pw+.004)): f=sbox(-.62,-.58,.62,.52); m.poly(GM,f.difference(f.buffer(-.12,join_style=2)),0); z=Polygon([(-.40,0),(0,-.34),(.40,0),(0,.34)]); m.poly(GM,z.difference(z.buffer(-.09,join_style=2)),0); m.poly(PM,circle(0,0,.09,8),0)
    hip(m,[(px-pw,pw),(px+pw,pw),(px+pw,-pw),(px-pw,-pw)],TE+2.45,.62,over=.30)
def half_dome(m,iz,ap,y0,H,seed):
    """small dome over five sides: the same flat tiles, a little larger, courses level, the sides meeting in a bare hip; it climbs to a clay knob"""
    P=[np.array(p,float) for p in iz]; ap=np.array(ap,float); r0=np.mean([np.hypot(*(p-ap)) for p in P[1:-1]]); A=np.radians(80); K=lambda t:(np.cos(A*t)-np.cos(A))/(1-np.cos(A)); Y=lambda t:np.sin(A*t)/np.sin(A)
    tt=np.linspace(0,1,200); ss=np.r_[0,np.cumsum(np.hypot(np.diff(K(tt))*r0*.93,np.diff(Y(tt))*H))]; S_=ss[-1]
    for j in range(len(P)-1):
        a,b=P[j],P[j+1]; L=np.hypot(*(b-a)); e=(b-a)/L; f=(a-ap)-e*((a-ap)@e); u0=((a+b)/2-ap)@e; R_=np.hypot(*f); fn=f/R_; sd=seed*10+j
        def pos(u,s,e=e,fn=fn,R_=R_,u0=u0,sd=sd,L=L):
            t=np.interp(np.clip(s,0,S_),ss,tt); k=K(t); y=y0+H*Y(t); t2=np.clip(t+.004,.008,1); t1=t2-.008; dr=(K(t2)-K(t1))*R_; dy=(Y(t2)-Y(t1))*H; l=np.hypot(dr,dy); nr,ny=dy/l,-dr/l; w=(nz_(u/1.9,s/2.3,sd)-.5)*.05+.05*np.clip(1-(u/np.maximum(L*k/2,.3))**2,0,1)*np.sin(np.clip(s/S_,0,1)*pi); r=R_*k
            return np.stack([ap[0]+fn[0]*r+e[0]*(u+u0*k),y+np.minimum(s,0)*.9,ap[1]+fn[1]*r+e[1]*(u+u0*k)],1)+np.stack([fn[0]*nr,ny,fn[1]*nr],1)*w[:,None],np.stack([fn[0]*nr,ny,fn[1]*nr],1)
        hw=lambda s,L=L: L*K(np.interp(min(max(s,0),S_),ss,tt))/2+.02
        cupola.bed(m,pos,hw,S_*.985,sd,step=.8 if m.near else 3.)
        if m.cine: cupola.tiles(m,pos,hw,S_*.985,du=.40,dv=.40,seed=sd,lift=.030)
        with m.push(wallframe(a,b,0)): m.box(WM,-.15,y0-.35,-.5,L+.15,y0+.02,.26)
    with m.push(T(ap[0],y0+H-.15,ap[1])): m.lathe(WM,[(.62,0),(.62,.28),(.5,.34)],12 if m.near else 6); m.lathe('terracotta',[(.42,.34),(.50,.44),(.30,.62),(.52,.95),(.46,1.30),(.16,1.55),(.12,1.75),(0,1.85)],14 if m.near else 6)
def tribune(m,i):
    """apse with five chapels: outer wall with round arches and a ledge, paved terrace and low tiled roofs, upper body with flying walls, gallery, tiled half
    dome. Drawn facing +z; plan from Overture"""
    with m.push(RY(i*pi/4)):
        zo=48.9; c=np.array([0,26.0]); Ro=zo-c[1]; k=np.tan(pi/8); Ri=13.4
        ou=[(x*.81,z) for x,z in((-Ro,c[1]-2.6),(-Ro,c[1]+Ro*k),(-Ro*k,zo),(Ro*k,zo),(Ro,c[1]+Ro*k),(Ro,c[1]-2.6))]
        iz=[(-Ri*.82,c[1]-2),(-Ri*.82,c[1]+Ri*k),(-Ri*k*.95,c[1]+Ri),(Ri*k*.95,c[1]+Ri),(Ri*.82,c[1]+Ri*k),(Ri*.82,c[1]-2)]; mix=lambda p,q,t: np.asarray(p)+(np.asarray(q)-np.asarray(p))*t
        for j in range(5):
            a,b=np.array(ou[j]),np.array(ou[j+1]); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): chapel(m,L,2 if L<13.5 else 3,win=0 if j==0 else 1)
        ledge(m,ou); m.poly('paving_flag',Polygon(ou).difference(Polygon(iz)),TE+.02,plane='xz',tint=(.75,.70,.62))
        for j in range(5):
            a,b=np.array(iz[j]),np.array(iz[j+1]); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): upper(m,L,win=L>6.0)
            # low roof over each chapel, behind the ledge, on whitewashed walls
            A,B=ou[j],ou[j+1]; q0,q1,q2,q3=[mix(mix(A,B,s),mix(a,b,s),t) for s,t in((.16,.20),(.84,.20),(.84,.76),(.16,.76))]; ye,yt=TE+.75,TE+1.95
            slope(m,[(q0[0],ye,q0[1]),(q1[0],ye,q1[1]),(q2[0],yt,q2[1]),(q3[0],yt,q3[1])],'roof_coppo')
            for p,q,y1,y2 in((q0,q1,ye,ye),(q1,q2,ye,yt),(q2,q3,yt,yt),(q3,q0,yt,ye)): m.add('wall_plaster_white',[(p[0],TE-.1,p[1]),(q[0],TE-.1,q[1]),(q[0],y2-.03,q[1]),(p[0],y1-.03,p[1])],[[0,1,2],[0,2,3]],tint=(.9,.88,.82))
        for j in range(1,5):
            p,q=np.array(iz[j]),np.array(ou[j]); d=(q-p)/np.hypot(*(q-p)); L=np.hypot(*(q-p))-.75
            with m.push(T(p[0],0,p[1]),RY(-np.arctan2(d[1],d[0]))): fly(m,L)
        gallery(m,iz,HW); half_dome(m,iz,(0,c[1]+1.0),YG-.75,10.4,40+i); m.poly('paving_flag',Polygon(iz).buffer(.9,join_style=2),YG-1.35,plane='xz',tint=.7)
def aisle(m,w,H=HW):
    """one bay of the aisle wall under the gallery: square fields, two rows of tall fields, stripes, and high up the close row of narrow green strips"""
    inl=[]
    if m.lod<1:
        n=max(3,int(round((w-1.9)/1.45))); a,b=1.07,w-1.07; k=int((b-a)/.74); s=(b-a)/k
        inl+=squares(a,b,2.0,5.9,max(2,n//2))+hexes(a,b,7.1,13.0,n)+hexes(a,b,14.1,19.4,n)+[(PM,sbox(a,21.35,b,22.15),0)]+lozenges(a,b,22.75,23.45,.62)+[(GM,sbox(a+q*s+.13,24.15,a+(q+1)*s-.17,H-.35),0) for q in range(k)]
    D().put(m,WM,sbox(0,0,w,H),(),inl); foot(m,w)
    strings(m,w,((6.15,.16,.16,WM),(6.31,.24,.05,GM),(13.2,.16,.14,WM),(13.36,.26,.05,GM),(19.7,.30,.05,GM),(20.0,.18,.22,WM),(20.18,.30,.42,WM),(20.75,.34,.05,GM),(22.3,.24,.05,GM),(23.6,.14,.18,WM),(23.74,.22,.05,GM)))
def pier(m,x,H=HW,hw=.95,o=.62):
    for a,y0,y1,z in((0,0,H,0),(.12,0,1.6,.3),(.10,19.95,20.5,.24),(.08,23.55,23.75,.14)): m.box(WM,x-hw-a,y0,0,x+hw+a,y1,o+z,skip='kb')
    if m.near:
        for y0,y1 in((2.0,5.9),(7.1,13.0),(14.1,19.4),(24.2,H-.4)):
            m.box(GM,x-hw*.62,y0,o,x+hw*.62,y1,o+.014,skip='kb')
            if y1-y0>5: m.box(WM,x-hw*.36,y0+.24,o+.014,x+hw*.36,y1-.24,o+.026,skip='kb')
        for y in(6.2,13.3,20.75,22.3): m.box(GM,x-hw,y,o,x+hw,y+.28,o+.03,skip='kb')
        m.box(PM,x-hw*.8,21.35,o,x+hw*.8,22.1,o+.02,skip='kb')
def sacristy(m,L):
    """a side of the corner blocks beside the tribunes: two storeys of round arches between narrow panels"""
    chapel(m,L,max(1,int(round(L/6.2))),None); inl=[]; r=min(1.9,L/2-1.3); x=L/2; ys=HW-.75-r
    if m.lod<1:
        inl+=[(PM,sbox(.2,TE+.95,L-.2,TE+1.7),0)]+lozenges(.2,L-.2,TE+2.3,TE+2.95,.6)+(spandrels(x-r-.75,x+r+.75,ys,HW-.25,[x],r,ys) if r>.7 else [])
        for a,b in((.25,x-r-.9),(x+r+.9,L-.25)): inl+=hexes(a,b,TE+3.6,HW-.45,max(1,int(round((b-a)/1.5)))) if b-a>.6 else []
        if r>.7: inl+=hexes(x-r,x+r,TE+3.6,ys-.35,3)
    if r>.7: arch_field(m,x,ys,r,inl)
    D().put(m,WM,sbox(0,TE,L,HW),(),inl); strings(m,L,((TE-.12,.42,.42,WM),(TE+.45,.34,.05,GM),(TE+1.85,.24,.05,GM),(TE+3.1,.14,.18,WM),(TE+3.24,.22,.05,GM)))
def exedra_roof(m,cz,R,y0,H,seed,n=10):
    """the low cone over an exedra, in flat tiles, fanning from the drum"""
    S_=np.hypot(R*.985,H); tn=np.tan(pi/n/2)
    for j in range(n if m.near else 5):
        nn=n if m.near else 5; th=-pi/2+(j+.5)*pi/nn; d=np.array([np.sin(th),np.cos(th)]); e=np.array([d[1],-d[0]]); sd=seed*20+j
        def pos(u,s,d=d,e=e,sd=sd): r=R*(1-s/S_*.985); y=y0+H*np.clip(s/S_,-.1,1)+.21*np.sin(np.clip(s/S_,0,1)*pi)+(nz_(u/1.5,s/1.7,sd)-.5)*.05; return np.stack([d[0]*r+e[0]*u,y,d[1]*r+e[1]*u],1),np.repeat([[d[0]*H/S_,R/S_,d[1]*H/S_]],len(u),0)
        hw=lambda s,tn=np.tan(pi/nn/2): max(R*(1-s/S_*.985)*tn+.02,.02)
        with m.push(T(0,0,cz)):
            cupola.bed(m,pos,hw,S_*.95,sd,step=1.2 if m.near else 9)
            if m.cine: cupola.tiles(m,pos,hw,S_*.95,du=.38,dv=.42,seed=sd)
