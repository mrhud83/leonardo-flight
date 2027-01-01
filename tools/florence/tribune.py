"""Aisles, tribunes, chapels and the small exedrae of Santa Maria del Fiore. Heights were read from the photographs taken on the campanile (cameras
fitted to the plan, to the lantern platform at 90 m and the ball): gallery rail 10.3 to 11 m below the cornice of the drum, ledge of the chapels 12 m below the rail."""
from lib import *
import cupola
nz_=cupola.nz
WM,GM,PM='marble_white','marble_green','marble_pink'
TE=19.6; TK=TE/20.7; YG=31.2; GH=2.55; HW=YG-GH      # chapel wall, gallery rail, height of the gallery, top of the wall under it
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
        e0,e1=mitre(i),mitre(i+1); hc=h*.47; corbel_table(m,WM,a,b,y,hc,out,pitch,arch='trefoil' if m.near else 'pointed')
        if m.near:      # the arch band turns the corner
            with m.push(wallframe(a,b,y)):
                if e0>.02: m.box(WM,-e0*out,hc*.52,0,.02,hc,out,skip='k')
                if e1>.02: m.box(WM,L-.02,hc*.52,0,L+e1*out,hc,out,skip='k')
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
def hexes(x0,x1,y0,y1,n,frame=.30,bar=.20):
    """tall white fields on a green ground: broad green strips between them and a green bar over and under, in every field a thin six-sided line and a small rose"""
    o=[]; w=(x1-x0)/n; frame=min(frame,w*.28); o+=[(GM,sbox(x0,y0,x1,y0+bar),0),(GM,sbox(x0,y1-bar,x1,y1),0)]
    for j in range(n+1): xc=x0+j*w; a,b=max(x0,xc-frame/2),min(x1,xc+frame/2); o.append((GM,sbox(a,y0+bar,b,y1-bar),0))
    for j in range(n):
        a,b=x0+j*w+frame/2,x0+(j+1)*w-frame/2; xc=(a+b)/2; hw=(b-a)/2*.70; lo,hi=y0+bar+.14,y1-bar-.14
        if hw>.12:
            q=Polygon([(xc-hw,lo+hw*.9),(xc,lo),(xc+hw,lo+hw*.9),(xc+hw,hi-hw*.9),(xc,hi),(xc-hw,hi-hw*.9)])
            o.append((GM,q.difference(q.buffer(-.055,join_style=2)),0)); o.append((PM,foil(xc,(lo+hi)/2,min(.16,hw*.6),4,0,4),0))
    return o
def squares(x0,x1,y0,y1,n,ring=.34,gap=.14):
    w=(x1-x0)/n; Q=[sbox(x0+j*w+gap,y0,x0+(j+1)*w-gap,y1) for j in range(n)]; return [(GM,q.difference(q.buffer(-min(ring,w*.22),join_style=2)),0) for q in Q]
def box_frame(x0,x1,y0,y1,t=.18):
    return [(GM,g,0) for g in (sbox(x0,y0,x1,y0+t),sbox(x0,y1-t,x1,y1),sbox(x0,y0+t,x0+t,y1-t),sbox(x1-t,y0+t,x1,y1-t))]
def arch_field(m,x,y,r,inl,foot=None):
    """blind round arch on tall legs: raised white band, a broad green one inside it, and on green ground three white fields that follow the curve"""
    foot=y if foot is None else foot; h=y-foot; full=lambda k: round_arch(x,foot,2*(r-k),h+r-k,20 if m.near else 8)
    if not m.near: m.poly(GM,full(0).difference(full(.35)),.02); return
    m.extrude(WM,round_arch(x,foot,2*r+.62,h+r+.31,24).difference(full(0)),0,.13)
    q=full(.06).intersection(sbox(x-9,foot+.08,x+9,99)); w=(2*r-.68)/3; F=[full(.36).intersection(sbox(x+j*w-w/2+.15,foot+.26,x+j*w+w/2-.15,y+9)).buffer(0) for j in(-1,0,1)]; F=[f.buffer(-.05,join_style=2) for f in F]; F=[f for f in F if f.area>.15 and f.geom_type=='Polygon']
    xs=[x-9]+[x+j*w for j in(-1,0,1)]+[x+9]      # green ground cut through the middle of every field, so that no piece has a hole
    for a,b in zip(xs,xs[1:]):
        c=q.intersection(sbox(a,0,b,99)).difference(unary_union(F)).buffer(0)
        for g in getattr(c,'geoms',[c]):
            if g.area>.02: inl.append((GM,g,0))
    for f in F:
        k=f.buffer(-.13,join_style=2)
        if k.area>.12 and k.geom_type=='Polygon': inl.append((PM,k.difference(k.buffer(-.045,join_style=2)),0))
def spandrels(x0,x1,y0,y1,xs,r,ys):
    """green framed triangles between the arches, pink inside"""
    f=sbox(x0,y0,x1,y1).difference(unary_union([round_arch(x,ys-6,2*r+.75,6+r+.38,24) for x in xs])); o=[]
    for g in getattr(f,'geoms',[f]):
        g=g.buffer(-.10,join_style=2)
        for q in getattr(g,'geoms',[g]):
            if q.area<.12: continue
            k=q.buffer(-.19,join_style=2); o.append((GM,q.difference(k),0)); k=k.buffer(-.07,join_style=2); o+=[(PM,z,0) for z in getattr(k,'geoms',[k]) if z.area>.05]
    return o
FOOT=((0,.34,1.20,WM),(.34,.34,1.02,WM),(.68,.30,.78,GM),(.98,.16,.86,WM),(1.14,.26,.62,WM),(1.40,.28,.42,GM),(1.68,.14,.46,WM),(1.82,.22,.24,PM))
def foot(m,L,x0=0,o=0.):
    """the deep stepped foot: two white steps, green, a moulding, white, green, a narrow red course"""
    for y,h,z,mt in FOOT: m.box(mt,x0,y,0,L,y+h,z+o,skip='kb',tint=1.25 if mt==PM else None)
def lancet(x,y0,y1,w): return pointed(x,y0,w,y1-y0,1.,6)
def strings(m,L,rows,x0=0,z=0.):
    for y,h,o,mt in rows: m.box(mt,x0,y,0 if o<.15 or not m.near else .0,L,y+h,z+o,skip='k' if mt==WM and o>.15 else 'kb',tint=1.3 if mt==PM else None)
def strip(m,x0,x1,o,rows,bands,w=.36,top=None):
    """a pier: white body, one tall green pointed panel in every storey, the bands of the wall carried round it"""
    top=top or rows[-1][1]+.2; m.box(WM,x0,0,0,x1,top,o,skip='kb'); foot(m,x1+.05,x0-.05,o*.8); strings(m,x1+.03,bands,x0-.03,o)
    if not m.near: return
    w=min(w,(x1-x0)*.5); x=(x0+x1)/2
    for y0,y1 in rows:
        g=lancet(x,y0+.18,y1-.12,w); m.poly(GM,g,o+.006); m.extrude(WM,g.buffer(.09,join_style=2).difference(g).intersection(sbox(-999,y0+.1,999,99)),o-.01,o+.05,smooth=False)
# bands of the chapels from the foot to the arches, and the storeys between them
CB=((5.62,.30,.05,GM),(5.98,.30,.04,PM),(6.34,.30,.05,GM),(6.66,.16,.20,WM),(6.82,.20,.34,WM),(7.02,.12,.18,WM),(7.52,.40,.05,GM),(11.24,.26,.05,GM),(11.50,.26,.18,WM),(11.78,.28,.05,GM),(15.12,.30,.05,GM),(15.42,.12,.14,WM),(15.54,.16,.24,WM),(15.72,.30,.05,GM))
CR_=((2.1,5.5),(8.0,11.2),(12.1,15.08))
def chapel(m,L,n,win=None):
    with m.push(S(1,TK,1)): chapel_(m,L,n,win)
def chapel_(m,L,n,win=None,TE=20.7):
    """outer wall of a chapel, n arch bays wide: pairs of framed squares, two rows of tall fields on green, stilted round arches, a plain ledge; piers with green pointed panels
    between the bays and at the corners, green and white bands round everything. win: the bay with the tall window"""
    pw=.86 if L/n>3.4 else .6; b=(L-pw)/n; P=[j*b for j in range(n+1)]; B=[(p+pw,p+b) for p in P[:-1]]; inl=[]; r=(b-pw)/2-.36; fa=16.05; ys=max(fa+.2,TE-.98-r); r=min(r,TE-.98-ys); mid=[(x0+x1)/2 for x0,x1 in B]
    ops=[D().tall_window(m,mid[win],7.95,1.75 if b>4 else 1.45,7.9,2.3)] if win is not None else []
    if m.lod<1:
        for j,(x0,x1) in enumerate(B):
            inl+=box_frame(x0+.04,x1-.04,2.12,5.5)+squares(x0+.22,x1-.22,2.46,5.16,2,.36,.07)
            if j!=win: k=max(1,int(round((x1-x0)/1.45))); inl+=hexes(x0+.02,x1-.02,8.0,11.2,k)+hexes(x0+.02,x1-.02,12.1,15.08,k)
            else:
                for a,c in((x0+.04,mid[j]-1.62),(mid[j]+1.62,x1-.04)):
                    if c-a>.28: inl+=[(GM,sbox(a,y0,c,y1),0) for y0,y1 in((8.0,11.2),(12.1,15.08))]
        if r>.6: inl+=spandrels(.1,L-.1,ys-.02,TE-.30,mid,r,ys)
    for j in range(n):
        if j!=win and r>.6: arch_field(m,mid[j],ys,r,inl,fa)
    D().put(m,WM,sbox(0,0,L,TE),ops,inl); foot(m,L)
    for j,(x0,x1) in enumerate(B):
        for a,c in(((x0,mid[j]-1.72),(mid[j]+1.72,x1)) if j==win else ((x0,x1),)):
            if c>a+.05: strings(m,c,[q for q in CB if q[0]>7.3],a)
        strings(m,x1,[q for q in CB if q[0]<7.3],x0)
    for p in P: strip(m,p,min(L,p+pw),.20,CR_,CB,.34,fa)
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
        for a,b in ((.35,x-cw),(x+cw,L-.35)): inl+=hexes(a,b,z0,z0+2.6,max(1,int(round((b-a)/1.15)))) if b-a>.6 else []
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
    a=np.array([0,ya])+up*.16; b=np.array([Lw+.12,yb-.05])+up*.16; slope(m,[(b[0],b[1],o+.06),(b[0],b[1],-o-.06),(a[0],a[1],-o-.06),(a[0],a[1],o+.06)],'roof_coppo',eave=(0,1),thick=.06,rake=((1,2),(3,0)))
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
        ou=[(-18.45,26.0),(-18.45,37.8),(-7.75,zo),(7.75,zo),(18.45,37.8),(18.45,26.0)]
        iz=[(-10.5,c[1]-2),(-10.5,33.6),(-5.0,39.2),(5.0,39.2),(10.5,33.6),(10.5,c[1]-2)]; mix=lambda p,q,t: np.asarray(p)+(np.asarray(q)-np.asarray(p))*t
        for j in range(5):
            a,b=np.array(ou[j]),np.array(ou[j+1]); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): chapel(m,L,2 if j in(0,4) else 3,win=(0,1,1,1,1)[j])
        ledge(m,ou); m.poly('paving_flag',Polygon(ou).difference(Polygon(iz)),TE+.02,plane='xz',tint=(.75,.70,.62))
        for j in range(5):
            a,b=np.array(iz[j]),np.array(iz[j+1]); L=np.hypot(*(b-a))
            with m.push(wallframe(a,b,0)): upper(m,L,win=L>6.0)
            # low roof over each chapel, behind the ledge, on whitewashed walls
            A,B=ou[j],ou[j+1]; q0,q1,q2,q3=[mix(mix(A,B,s),mix(a,b,s),t) for s,t in((.16,.20),(.84,.20),(.84,.76),(.16,.76))]; ye,yt=TE+.75,TE+1.95
            slope(m,[(q0[0],ye,q0[1]),(q1[0],ye,q1[1]),(q2[0],yt,q2[1]),(q3[0],yt,q3[1])],'roof_coppo',rake=((1,2),(3,0)))
            for p,q,y1,y2 in((q0,q1,ye,ye),(q1,q2,ye,yt),(q2,q3,yt,yt),(q3,q0,yt,ye)): m.add('wall_plaster_white',[(p[0],TE-.1,p[1]),(q[0],TE-.1,q[1]),(q[0],y2-.03,q[1]),(p[0],y1-.03,p[1])],[[0,1,2],[0,2,3]],tint=(.9,.88,.82))
        for j in range(1,5):
            p,q=np.array(iz[j]),np.array(ou[j]); d=(q-p)/np.hypot(*(q-p)); L=np.hypot(*(q-p))-.75
            with m.push(T(p[0],0,p[1]),RY(-np.arctan2(d[1],d[0]))): fly(m,L)
        gallery(m,iz,HW); half_dome(m,iz,(0,c[1]+1.0),YG-.75,10.4,40+i); m.poly('paving_flag',Polygon(iz).buffer(.9,join_style=2),YG-1.35,plane='xz',tint=.7)
AR=((2.1,5.6),(6.65,10.3),(11.25,14.9),(15.85,19.35))      # four storeys of tall fields
AB=tuple(q for y in(5.66,10.36,14.96) for q in((y,.26,.05,GM),(y+.28,.12,.14,WM),(y+.40,.14,.22,WM),(y+.58,.28,.05,GM)))+((19.45,.42,.05,GM),(19.95,.16,.22,WM),(20.11,.24,.42,WM),(20.60,.55,.05,GM),(21.35,.62,.05,PM),(22.18,.38,.05,GM),(23.55,.18,.20,WM),(23.73,.34,.05,GM))
def toothed(x0,x1,y,rng,d=1.,c=.34,jump=True):
    """ragged head of a marble facing that waits for the next course. The line wanders up and down by single courses (.3 to .5 m) round the height y (a number, or a function of x); runs are short
    or long as they come, ends of blocks are out of true, here and there a slab is broken off or its neighbour already set"""
    f=y if callable(y) else (lambda x: y); P=[(x0,f(x0))]; x=x0; q=f(x0); drift=0.
    while x<x1-.02:
        w=min(float(np.exp(rng.normal(-.25,.62))),2.9); w=max(w,.24); h=c*rng.uniform(.88,1.25)*d; drift=.75*drift+rng.normal(0,.20); want=f(x+w/2)+drift-q
        st=0 if abs(want)<h*.45 and rng.random()<.55 else (np.sign(want) if abs(want)>h*.45 else rng.choice((-1,1))); q+=st*h*(2 if jump and abs(want)>h*3.2 else 1); e=min(x+w,x1); lean=rng.normal(0,.035)
        if len(P)>1: P.append((max(P[-1][0],x+lean),q))
        else: P=[(x0,q)]
        tl=rng.normal(0,.012)
        if rng.random()<.44 and e-P[-1][0]>.35: b=min(rng.uniform(.10,.24),(e-P[-1][0])*.45); P+= [(e-b*1.3,q+tl),(e-b*.4,q-b*.55),(e,q-b*.8)]      # corner knocked off
        else: P.append((e,q+tl))
        x=e
    P[-1]=(x1,P[-1][1]); return P
def worn_edge(m,P,rng,back=.30,stop=(),deep=1.25,blocks_=True):
    """what two centuries of rain do to a marble facing that ends in the open: the last course lies open, its blocks out of true and blackened on top, and dark runs come down from it"""
    if not m.near: return
    for (xa,ya),(xb,yb) in zip(P[:-1],P[1:]):
        if xb-xa<.05 or any(xa<b and xb>a for a,b in stop): continue
        n=max(2,int((xb-xa)/.10)+1); u=np.linspace(0,1,n); x=xa+(xb-xa)*u; y=ya+(yb-ya)*u; d=np.array([0,.07,.18,.36,.7,1.25])*deep/1.25; k=(.50+.16*np.sin(x*2.1+1.3)+.14*np.sin(x*7.7)+rng.normal(0,.07,n)).clip(.1,.78)
        L=((.10+.42*rng.random(n)**2)*min(1,deep/.9))[None]; s=1-k[None]*np.exp(-d[:,None]/L); s[-1]=1
        G=np.stack([np.repeat(x[None],6,0),y[None]-d[:,None]-.004,np.full((6,n),.007)],-1); m.add(WM,G.reshape(-1,3),[t for i in range(5) for j in range(n-1) for a,b,c,e in[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1)] for t in((a,b,c),(a,c,e))],tint=(1-(1-s[...,None])*np.array([1.,1.05,1.16])).clip(.05).reshape(-1,3))
        if abs(yb-ya)>.06 or xb-xa<.16 or not blocks_: continue
        q=xa
        while q<xb-.1:
            e=min(q+rng.uniform(.32,1.05),xb); e=xb if xb-e<.2 else e; h=rng.uniform(.16,.34); y_=min(ya,yb)
            if rng.random()<.80:
                dz=rng.uniform(-.01,.055); up=rng.uniform(-.05,.07); cupola.rough_block(m,WM,q+.008,y_-h,-back-.1,e-.008,y_+up,dz+.006,rng,.020,tint=rng.uniform(.58,.92),skip='kb',drop=rng.uniform(0,.05),top=.42)
            q=e
def rough(m,pol,z,seed,tint=(.74,.69,.67),mat='stone_rubble',k=1.,ops=()):
    """a wall never faced: rubble with brick patches, a grid of putlog holes that is none too regular, here and there the stump of a scaffold pole, stones left to tie the facing"""
    rng=np.random.default_rng(seed); x0,y0,x1,y1=pol.bounds
    ops=[dict(o) for o in ops]
    if not m.near:
        with m.push(T(0,0,z)): wall(m,mat,pol,ops,tint=tint)
        return
    inn=shapely.prepared.prep(pol.buffer(-.28).difference(unary_union([o['g'].buffer(.75) for o in ops])) if ops else pol.buffer(-.28)); hol=ops; T_=[]; y=y0+rng.uniform(.9,1.5)
    while y<y1:
        x=x0+rng.uniform(.6,2.2)
        while x<x1:
            w,h=rng.uniform(.15,.24),rng.uniform(.17,.28); g=sbox(x,y+rng.uniform(-.16,.16),x+w,0); b=g.bounds[3] if False else y+rng.uniform(-.14,.14); g=sbox(x,b,x+w,b+h)
            if inn.contains(g) and rng.random()<.88:
                hol.append(dict(g=g,depth=rng.uniform(.3,.6),back='interior'))
                if rng.random()<.13: T_.append((x+w/2,b+h*.45,min(w,h)*.40,rng.uniform(.25,1.5)))
            x+=rng.uniform(1.7,3.1)
        y+=rng.uniform(1.75,2.25)
    with m.push(T(0,0,z)):
        wall(m,mat,pol,hol,tint=tint)
        for x,y,r,l in T_: m.tube('wood_grey',[(x,y,-.3),(x+rng.normal(0,.02),y+rng.normal(0,.03),l)],r,7)
        # laid in lifts, one between two rows of scaffold holes: each season its own bed of stone, its own height of course and tone, a levelling line of flat stones on top
        from arch import blocks; HO=[o['g'].buffer(.03) for o in hol]; y=y0; base=np.asarray(tint)*1.34
        while y<y1-.3:
            e=min(y+rng.uniform(1.7,2.3),y1); e=y1 if y1-e<.6 else e; a=rng.uniform(.13,.20); tn=base*rng.uniform(.86,1.12)*np.array([1+rng.normal(0,.018),1,1+rng.normal(0,.03)]); full=sbox(x0,y,x1,e); band=pol.intersection(full)
            for g in getattr(band,'geoms',[band]):
                if g.geom_type!='Polygon' or g.area<.2: continue
                near_=[h for h in HO if h.intersects(g)]; blocks(m,mat,g,near_,ch=(a,a*1.75),bl=(.24,.78),proud=(.008,.050),bevel=.014,seed=int(rng.integers(1<<30)),tint=tn,joint=.022,fine=True,style='rubble',film=((a,a*1.75),(.22,.72)))
            y=e
        for q in range(int(pol.area*(.25 if m.cine else .07)*k)):
            x,y=rng.uniform(x0,x1),y0+rng.integers(0,int((y1-y0)/.27)+1)*.27; w,h=rng.uniform(.16,.62),rng.uniform(.09,.23); g=sbox(x,y,x+w,y+h)
            if inn.contains(g) and not any(o['g'].intersects(g) for o in hol): cupola.rough_block(m,('stone_pietraforte','brick_medieval','stone_rubble','stone_pietraforte')[rng.integers(4)],x,y,-.1,x+w,y+h,rng.uniform(.015,.10) if rng.random()<.86 else rng.uniform(.12,.28),rng,.014,tint=rng.uniform(.7,1.12),skip='k')
def gapped(m,x0,x1,rows,gaps=(),top=99.,z=0.):
    """bands of a wall, left out where doors and windows stand"""
    for r in rows:
        if r[0]+r[1]>top: continue
        xs=[(x0,x1)]
        for a,b,y0,y1 in gaps: xs=[q for p in xs for q in(((p[0],min(p[1],a)),(max(p[0],b),p[1])) if r[0]<y1 and r[0]+r[1]>y0 else (p,)) if q[1]-q[0]>.02]
        for a,b in xs: strings(m,b,[r],a,z)
AR=((2.1,5.6),(6.65,10.3),(11.25,14.9),(15.85,19.35))      # four storeys of tall fields
AB=tuple(q for y in(5.66,10.36,14.96) for q in((y,.34,.05,GM),(y+.34,.10,.14,WM),(y+.44,.12,.22,WM),(y+.56,.34,.05,GM)))+((19.42,.48,.05,GM),(19.95,.16,.22,WM),(20.11,.24,.42,WM),(20.60,.55,.05,GM),(21.35,.62,.05,PM),(22.18,.42,.05,GM),(23.55,.18,.20,WM),(23.73,.38,.05,GM))
def aisle(m,w,H=HW,ops=(),gaps=(),top=None,seed=0):
    """one bay of the aisle wall under the gallery: four storeys of tall framed fields with bands between, broad green and red courses, a frieze, and high up the close row of narrow green
    strips. top: height at which the marble stops with a toothed edge; over it the wall stands rough"""
    inl=[]; rng=np.random.default_rng(seed); f=sbox(0,0,w,H); cut=99.
    if top is not None:
        t=toothed(0,w,top,rng); f=Polygon([(w,0),(0,0)]+t).buffer(0); cut=min(q[1] for q in t); rough(m,sbox(0,top-1.6,w,H+(1.5 if top<20 else 0)),-.30,seed); (m.reveal(WM,np.array(t),-.30,0,closed=False,smooth=False,tint=.6),worn_edge(m,t,np.random.default_rng(seed+5),deep=.42)) if m.near else None
    if m.lod<1:
        n=max(3,int(round((w-1.9)/1.5))); a,b=1.0,w-1.0; k=int((b-a)/.74); s=(b-a)/k
        for y0,y1 in AR: inl+=hexes(a,b,y0,y1,n,.34,.18)
        inl+=lozenges(a,b,22.68,23.45,.62)+[(GM,sbox(a+q*s+.13,24.25,a+(q+1)*s-.17,H-.35),0) for q in range(k)]
        if top is not None: inl=[(mt,h,z) for mt,g,z in inl for c in [g.intersection(f.buffer(-.01))] for h in getattr(c,'geoms',[c]) if h.geom_type=='Polygon' and h.area>.01]
    D().put(m,WM,f,ops,inl); foot(m,w) if not any(g[2]<1 for g in gaps) else gapped(m,0,w,FOOT,gaps); gapped(m,0,w,AB,gaps,cut)
def pier_core(m,x,hw,o,y0,y1,a,rng):
    from arch import blocks
    for M_,w_ in((T(x,0,o-.30),2*hw-.56),(T(x-hw+.28,0,(o-.6)/2)@RY(-pi/2),o),(T(x+hw-.28,0,(o-.6)/2)@RY(pi/2),o)):
        with m.push(M_): m.poly('stone_rubble',sbox(-w_/2,y0,w_/2,y1),0,tint=(.74,.69,.67)); blocks(m,'stone_rubble',sbox(-w_/2,y0,w_/2,y1),(),ch=(a,a*1.7),bl=(.22,.70),proud=(.006,.045),bevel=.014,seed=int(rng.integers(1<<30)),tint=np.array((.99,.92,.90))*rng.uniform(.86,1.1),joint=.022,fine=True,style='rubble',film=((a,a*1.7),(.2,.65)))
def pier(m,x,H=HW,hw=.98,o=.66,top=None,seed=0):
    """the buttress between two bays: one large green pointed panel in every storey, pairs of slim ones on its cheeks, all bands carried round"""
    rng=np.random.default_rng(seed); Y=H if top is None else top
    m.box(WM,x-hw,0,0,x+hw,Y,o,skip='kb'); foot(m,x+hw+.06,x-hw-.06,o*.9); gapped(m,x-hw-.03,x+hw+.03,AB,(),Y,o)
    if top is not None:
        h1=H+(1.5 if top<20 else 0); m.box('stone_rubble',x-hw+.28,Y-.5,-.3,x+hw-.28,h1,o-.30,skip='kb' if not m.near else 'kbf',tint=(.74,.69,.67))
        if m.near:
            y=Y
            while y<h1-.1:      # stones left standing out to bind the marble
                h=rng.uniform(.18,.36)
                for a,b in((x-hw+.05,x-rng.uniform(.1,.5)),(x+rng.uniform(.0,.4),x+hw-.05)):
                    if rng.random()<.62: cupola.rough_block(m,('stone_pietraforte','brick_medieval')[rng.random()<.35],a+rng.uniform(0,.3),y,-.2,b-rng.uniform(0,.3),min(y+h,h1),o-.30+rng.uniform(.03,.26),rng,.016,tint=rng.uniform(.7,1.1),skip='k')
                y+=h
            from arch import blocks; y=Y-.5      # the core of the pier is laid in courses like the wall beside it
            while y<h1-.05: e=min(y+rng.uniform(1.6,2.4),h1); a=rng.uniform(.14,.21); pier_core(m,x,hw,o,y,e,a,rng); y=e
            with m.push(T(0,0,o)): worn_edge(m,[(x-hw,Y),(x+hw,Y)],rng,deep=.5,blocks_=False)
            a=x-hw-.02
            while a<x+hw-.1:      # the last course: a few slabs already up, corners gone, black with rain
                e=min(a+rng.uniform(.30,.85),x+hw+.02); e=x+hw+.02 if x+hw-e<.18 else e
                if rng.random()<.72: cupola.rough_block(m,WM,a,Y-.05,-.1,e-.01,Y+rng.choice((.04,.09,.22,.36))+rng.normal(0,.02),o-.02+rng.uniform(-.06,.04),rng,.022,tint=rng.uniform(.58,.9),skip='k',drop=rng.uniform(0,.08),top=.42)
                a=e
    if not m.near: return
    def panels_(W,z,k=1):
        for y0,y1 in AR+((24.25,H-.5),):
            if y1>Y: continue
            for q in range(k):
                xc=(q-(k-1)/2)*W/k; w=min(.86,W/k*.56); g=lancet(xc,y0+.20,y1-.10,w) if y0<20 else sbox(xc-w/2,y0+.1,xc+w/2,y1); m.poly(GM,g,z+.006); m.extrude(WM,g.buffer(.10,join_style=2).difference(g),z-.01,z+.06,smooth=False)
    with m.push(T(x,0,0)): panels_(2*hw,o)
    for sg in(-1,1):
        with m.push(T(x+sg*hw,0,o/2),RY(sg*pi/2)): panels_(o*.95,0,1)
def console(m,x,y,o,H=2.0,out=1.5):
    """large carved bracket under the gallery at a buttress"""
    if not m.near: return
    with m.push(T(x,y,0)):
        for a,b,z,w in((0,.20,.35,.70),(.20,.62,.62,.86),(.62,.74,.80,1.0),(.74,1.25,1.02,1.1),(1.25,1.40,1.25,1.26),(1.40,1.78,1.36,1.34),(1.78,H,out,1.5)): m.box(WM,-w/2,a*H/2,0,w/2,b*H/2,o+z-.25,skip='k',tint=.9)
        for s in(-1,1): m.tube(WM,[(s*.28,.25*H/2,o+.40),(s*.34,.6*H/2,o+.62),(s*.28,.95*H/2,o+.86),(s*.12,1.15*H/2,o+.80)],[.10,.13,.11,.05],6,tint=.8)
        m.lathe(WM,[(0,-.2),(.14,-.05),(.10,.12),(0,.2)],6)
def sacristy(m,L):
    """a side of the corner blocks beside the tribunes: two storeys of round arches between piers with green panels"""
    chapel(m,L,max(1,int(round(L/6.2))),None); inl=[]; pw=.80 if L>3.5 else .5; r=min(1.95,L/2-pw-.35); x=L/2; ys=HW-.60-max(r,.0); fa=TE+6.1
    UB=((TE-.12,.42,.42,WM),(TE+.36,.40,.05,GM),(TE+.90,.50,.05,PM),(TE+1.52,.34,.05,GM),(TE+2.56,.14,.20,WM),(TE+2.70,.30,.05,GM),(TE+5.55,.26,.05,GM),(TE+5.81,.16,.18,WM),(TE+5.97,.12,.05,GM)); UR=((TE+3.05,TE+5.5),(TE+6.15,HW-.35))
    if m.lod<1:
        inl+=lozenges(pw,L-pw,TE+1.9,TE+2.5,.6)
        if L-2*pw>1.: inl+=hexes(pw+.03,L-pw-.03,TE+3.03,TE+5.5,max(1,int(round((L-2*pw)/1.35))))
        if r>.7: inl+=spandrels(pw,L-pw,ys,HW-.2,[x],r,ys)
    if r>.7: arch_field(m,x,ys,r,inl,min(fa,ys-.1))
    D().put(m,WM,sbox(0,TE,L,HW),(),inl); strings(m,L,UB)
    for a,b in((0,pw),(L-pw,L)):
        m.box(WM,a,TE,0,b,HW,.24,skip='kb'); strings(m,b+.02,UB,a-.02,.24)
        if m.near:
            for y0,y1 in UR: g=sbox((a+b)/2-pw*.26,y0+.1,(a+b)/2+pw*.26,y1-.05); m.poly(GM,g,.246); m.extrude(WM,g.buffer(.08,join_style=2).difference(g),.23,.29,smooth=False)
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
