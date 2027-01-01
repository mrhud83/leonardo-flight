"""Santa Maria del Fiore as it stood in April 1505. Local frame: origin = centre of the octagon at pavement level, x along the nave axis (east +),
z south. Plan from the Overture parts; heights and profiles from docs/FLORENCE.md."""
from lib import *
F2=26.4                        # half the octagon across flats at the drum (Overture: 52.7-52.9 m)
CR=F2/np.cos(pi/8)             # corner radius
SP=54.6                        # springing of the outer shell
DF,FT,YM=41.5,57.6,7.0         # foot of the drum, lower edge of the tiles, height of the bare masonry under them (two telephoto pictures scaled by plan distances; about 1 m uncertain)
RI=36.0; OFF=RI-22.5                # pointed fifth of the inner corner rib: 36 m radius, centre 13.5 m beyond the axis (Guasti 1857, doc. 51)
WM,GM,PM='marble_white','marble_green','marble_pink'
AIS=21.1                       # half width of the nave outside the aisles (Overture 43.2 m less the plinth)
NAV=10.7                       # half width of the clerestory (Overture part 21.4)
XW=-107.6                      # west front
XE=-26.0
def corner(i,r): a=pi/8+i*pi/4; return np.array([r*np.sin(a),r*np.cos(a)])      # plan (x,z), a from +z to +x
def side(i,r=CR): return corner(i-1,r),corner(i,r)     # side i faces angle i*45 deg from +z towards +x: 0 S,1 SE,2 E,3 NE,4 N,5 NW,6 W,7 SW
def panels(x0,x1,y0,y1,nx,rows,m,frame=.13,edge=.16,pink=True,rosette=False):
    """grid of marble panels: green frame flush, white field, thin pink line. returns inlays for wall()"""
    L=[]; w=(x1-x0)/nx; ys=np.r_[0,np.cumsum(rows)]; ys=y0+(y1-y0)*ys/ys[-1]
    for i in range(nx):
        for j in range(len(rows)):
            a,b,c,d=x0+i*w+edge/2,x0+(i+1)*w-edge/2,ys[j]+edge/2,ys[j+1]-edge/2
            o=sbox(a,c,b,d); q=sbox(a+frame,c+frame,b-frame,d-frame); L.append((GM,o.difference(q),0.0));
            if m.near and pink and b-a>.75 and d-c>1.2:
                p=q.buffer(-.2,join_style=2); r=p.buffer(-.07,join_style=2); L.append((PM,p.difference(r),0.0))
                if m.cine or rosette:
                    k=r.buffer(-.18,join_style=2)
                    if not k.is_empty and d-c>2.2:
                        g=pointed((a+b)/2,k.bounds[1],(k.bounds[2]-k.bounds[0]),k.bounds[3]-k.bounds[1],1,6); L.append((GM,g.difference(g.buffer(-.05)),0.0))
    return L
def put(m,W,outline,ops=(),inl=(),**k):
    """as wall(), but ring inlays (with a hole) keep the white inside: works by overlaying cut polygons"""
    face=outline; ops=[o if isinstance(o,dict) else dict(g=o) for o in ops]; keep=[]
    U=unary_union([o['g'].buffer((o.get('frame') or (0,0.05))[1]) for o in ops]) if ops else None
    pu=shapely.prepared.prep(U) if ops else None; po=shapely.prepared.prep(outline.buffer(.01))
    for it in inl:
        if (pu and pu.intersects(Polygon(it[1].exterior) if it[1].geom_type=='Polygon' else it[1])) or not po.contains(it[1]): continue
        keep.append(it)
    cut=[o['g'] for o in ops]+[i[1] for i in keep]
    if cut: face=face.difference(unary_union(cut))
    if m.cine or not m.near: slabs(m,W,face,0)
    else:      # cut into cells first: one great plate full of holes would fall into needles, bad to shade and slow to bake
        x0,y0,x1,y1=face.bounds; nx,ny=max(1,round((x1-x0)/2.2)),max(1,round((y1-y0)/2.2)); G=[sbox(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny,x0+(x1-x0)*(i+1)/nx,y0+(y1-y0)*(j+1)/ny) for i in range(nx) for j in range(ny)]
        for q in shapely.intersection(np.array(G),face): m.poly(W,q,0) if not q.is_empty else None
    rng=np.random.default_rng(int(outline.area*10)%99991)
    for it in keep: relief(m,it[0],it[1],-it[2]) if m.cine and it[0] in MARBLE else m.poly(it[0],it[1],-it[2],rng.uniform(.88,1.1))
    if ops: wall(m,W,Polygon(),[dict(o) for o in ops],**k)
def gallery(m,path,y,h=3.0,out=1.05,closed=False,pitch=1.15):
    """the ballatoio: arches on brackets, a slab and a pierced marble parapet"""
    n=len(path)
    for i in range(n if closed else n-1):
        a,b=np.asarray(path[i],float),np.asarray(path[(i+1)%n],float); L=np.hypot(*(b-a))
        if L<.3: continue
        corbel_table(m,WM,a,b,y,h*.5,out,pitch,arch='pointed')
        with m.push(wallframe(a,b,y+h*.5)):
            k=max(1,int(round(L/pitch))); p=L/k
            m.box(WM,-.0,0,-.3,L,.16,out+.14); m.box(GM,0,.16,-.0,L,.26,out+.02,skip='b')
            H=h*.5-.26; face=sbox(0,0,L,H);
            if m.near:
                hol=[foil((j+.5)*p,H*.5,min(p*.36,H*.36),4,pi/4,5 if not m.cine else 10) for j in range(k)]
                with m.push(T(0,.26,out)): m.extrude(WM,face.difference(unary_union(hol)),-.16,0,back=True,smooth=False)
            else: m.box(WM,0,.26,out-.16,L,.26+H,out)
            m.box(WM,-.0,.26+H,out-.22,L,.26+H+.14,out+.08)
def tall_window(m,x,y,w,h,gable_h=2.2):
    """aisle window: two lights, twisted-column jambs, marble aedicule with steep gable"""
    o=bifora(m,x,y,w,h,WM,depth=.95,frame=(GM,.14,.03)); r=w*.866
    if m.near:
        for s in(-1,1):
            for q,dx in enumerate((.34,.62)):
                column(m,PM if q else WM,x+s*(w/2+dx),.12,y,y+h-r,.1,seg=8,cap='doric')
            m.box(WM,x+s*(w/2+.95)-.18,y-.5,0,x+s*(w/2+.95)+.18,y+h+.2,.42,skip='kb')
            with m.push(T(x+s*(w/2+.95),y+h+.2,.21)): m.lathe(WM,[(.24,0),(.26,.15),(.17,.2),(.03,1.5),(.1,1.58),(0,1.75)],4,a0=pi/4,a1=2*pi+pi/4,smooth=False)
        g=pointed(x,y,w+.9,h+.42,1.0,8).difference(pointed(x,y,w+.28,h+.12,1.0,8)); m.extrude(WM,g,0,.3)
        ytop=y+h+.45; a=w/2+.95
        gb=Polygon([(x-a,ytop-r*.55),(x-a+.25,ytop-r*.55),(x,ytop+gable_h-.32),(x+a-.25,ytop-r*.55),(x+a,ytop-r*.55),(x,ytop+gable_h)]); m.extrude(WM,gb,0,.36,smooth=False)
        m.extrude(PM,circle(x,ytop+gable_h*.36,.33,14).difference(circle(x,ytop+gable_h*.36,.2,14)),0,.1)
        n=6 if m.cine else 4
        for s in(-1,1):
            for i in range(n):   # crockets
                t=(i+.5)/n; m_x=x+s*a*(1-t); my=ytop-r*.55+(gable_h+r*.55)*t
                crocket(m,WM,m_x+s*.04,my,.2,.26,-s*.9,s*pi/2)
        with m.push(T(x,ytop+gable_h,.2)): m.lathe(WM,[(.09,-.1),(.07,.25),(.2,.42),(.12,.6),(0,.85)],8)
        m.box(WM,x-a,y-.5,0,x+a,y-.28,.45); m.box(GM,x-a+.1,y-.28,0,x+a-.1,y-.12,.3)
    return o
def oculus(m,x,y,r0,r1,d=1.0,rings=3,mat=WM,wheel=False):
    """round window with a stepped, splayed moulding from r0 (outside) to r1 (glass)"""
    n=48 if m.near else 20
    m.reveal(mat,circle(x,y,r1,n).exterior.coords,-d-.35,-d); glaze(m,circle(x,y,r1,n),-d-.30,'stained') if m.cine else m.poly('glass_dark',circle(x,y,r1,n),-d-.35)
    st=rings if m.near else 1
    for i in range(st):
        a=r0+(r1-r0)*i/st; b=r0+(r1-r0)*(i+1)/st; z0=-d*i/st; z1=-d*(i+1)/st; mt=(mat,GM,mat,PM)[i%4] if m.near else mat
        splay(m,mt,circle(x,y,a,n),circle(x,y,a+(b-a)*.72,n),z0,z0+(z1-z0)*.75); splay(m,mat,circle(x,y,a+(b-a)*.72,n),circle(x,y,b,n),z0+(z1-z0)*.75,z1)
    if m.near:
        m.sweep(mat,[(0,0),(.0,.1),(.12,.18),(.2,.12),(.26,0)],[(0,0),(1,0)],caps=False) if False else None
        th=np.linspace(0,2*pi,n+1); pr=[(r0,0),(r0+.05,.14),(r0+.2,.2),(r0+.34,.12),(r0+.4,0)]
        G=np.stack([np.c_[x+q*np.cos(th),y+q*np.sin(th),np.full(n+1,h)] for q,h in pr[::-1]]); m.grid(mat,G)
        if r0>3:      # broad inlaid band of diamonds over half of the splay
            n_=34; ra,rb=r0+(r1-r0)*.24,r0+(r1-r0)*.76; za,zb=-d*.24+.06,-d*.76+.06; th=np.linspace(0,2*pi,n+1); BN=lambda f,mt,o: m.grid(mt,np.stack([np.c_[x+(ra+(rb-ra)*t)*np.cos(th),y+(ra+(rb-ra)*t)*np.sin(th),np.full(n+1,za+(zb-za)*t+o)] for t in f]),flip=True); BN((1,0),mat,0); BN((.06,0),GM,.008); BN((1,.94),GM,.008)
            for k in range(n_):
                q=lambda f,t: [x+(ra+(rb-ra)*t)*np.cos((k+f)*2*pi/n_),y+(ra+(rb-ra)*t)*np.sin((k+f)*2*pi/n_),za+(zb-za)*t+.02]
                m.add(GM if k%2 else PM,[q(.04,.5),q(.5,.12),q(.96,.5),q(.5,.88)],[[0,1,2],[0,2,3]])
        for k in range(8):   # iron glazing bars
            a=k*pi/8; m.tube('iron',[(x-r1*np.cos(a),y-r1*np.sin(a),-d-.2),(x+r1*np.cos(a),y+r1*np.sin(a),-d-.2)],.03,4)
        m.reveal('iron',circle(x,y,r1*.55,24).exterior.coords,-d-.23,-d-.17,outward=True)
def crocket(m,mat,x,y,z,h,lean=0.,turn=0.,seed=0,face=None):
    """flower of a gable edge (photograph 006084): a short thick stalk, five full petals that bulge and curl back at the tips, a knob in the middle. x, y, z = its root; it looks to +z"""
    if not m.near: 
        with m.push(T(x,y,z),RZ(lean)): m.lathe(mat,[(.0,-.05),(h*.34,h*.35),(h*.3,h*.8),(0,h)],3)
        return
    r=np.random.default_rng(int(abs(x*977+y*131+z*17+seed*7))%99991); k=h*r.uniform(.92,1.08); nr,na=(8,40) if m.cine else (4,20); t=np.linspace(0,1,nr); a=np.linspace(0,2*pi,na,endpoint=False); ph=r.uniform(0,6.28); q5=np.abs(np.cos(2.5*(a-ph)))
    pet=.50+.50*q5**.55; pet=pet*(1+.10*np.sin(a*1.0+r.uniform(0,6))); Rr=k*.47*t[:,None]*(pet[None]*t[:,None]+(1-t[:,None])*.80); up=k*(.10+.20*np.sin(np.clip(t*1.25,0,1)*pi*.62)[:,None]*(.72+.28*q5**1.5)[None]-.26*np.clip(t-.72,0,1)[:,None]/.28*(.4+.6*q5)[None]-.035*np.cos(5*(a-ph)*2)[None]*t[:,None]*(1-t[:,None])*3)
    F=np.stack([Rr*np.cos(a),Rr*np.sin(a),up],-1); B=F[::-1]*[.97,.97,1]-[0,0,k*.07]; G=np.concatenate([F,B],0); sh=np.concatenate([np.repeat((.55+.45*np.clip(t*2.2,0,1)*1.0)[:,None]*(.72+.28*q5**.7)[None],1,0),np.full((nr,na),.55)],0)
    with m.push(T(x,y,z),RZ(lean)):
        m.lathe(mat,[(k*.16,-.06*k),(k*.13,k*.12),(k*.17,k*.26),(0,k*.34)],8 if m.cine else 5)
        with m.push(T(0,k*.50,k*.10 if face is None else 0),RX(r.uniform(-.22,-.02)),RY(r.uniform(-.14,.14)) if face is None else RY(face)):
            m.grid(mat,np.concatenate([G,G[:,:1]],1),flip=True,tint=np.concatenate([sh,sh[:,:1]],1)[...,None]*np.ones(3))
            with m.push(RX(pi/2),T(0,k*.16,0)): m.lathe(mat,[(k*.11,0),(k*.12,k*.06),(k*.07,k*.13),(0,k*.15)],9 if m.cine else 6)
def finial(m,mat,x,y,z,h):
    """the knob at the point of a gable: a stalk, two crowns of curled leaves and a bud"""
    with m.push(T(x,y,z)):
        m.lathe(mat,[(.10*h,0),(.07*h,.25*h),(.06*h,.62*h),(.11*h,.74*h),(.07*h,.92*h),(0,h)],8 if m.near else 4)
        for j,(yy,s_) in enumerate(((.26,.44),(.52,.30)) if m.near else ()):
            for q in range(4):
                a=q*pi/2+j*pi/4
                with m.push(RY(a),T(0,yy*h,.05*h)): crocket(m,mat,0,0,0,s_*h,seed=q+j*5)
def statue(m,x,y,z,h=2.0,mat='marble_aged',seed=0,ry=0,seated=False):
    """draped standing figure: lathed robe with folds, shoulders, arms, head"""
    rng=np.random.default_rng(seed)
    if m.cine:
        import sculpt; ch=lambda *a: str(rng.choice(a)); return sculpt.carved(m,x,y,z,h,mat,ry,cell=.03 if h>1.2 else .045,L=ch('hold','raise','rest','face','pray'),R=ch('rest','hold','hip','down'),dress=ch('mantle','mantle','robe'),pose='sit' if seated else 'stand',beard=rng.random()<.5,hair=ch('short','long','veil','cap'),seed=seed)
    seg=14 if m.near else 6; k=h/1.8
    with m.push(T(x,y,z),RY(ry),S(k)):
        ys=[0,.05,.35,.75,1.0,1.2,1.38,1.47,1.52]; rs=[.27,.28,.24,.22,.2,.22,.215,.13,.07]; ph=rng.uniform(0,6); f=7+seed%3
        if seated: rs[1:4]=[.34,.36,.34]
        th=np.linspace(0,2*pi,seg+1); G=[]
        for i,(yy,r) in enumerate(zip(ys,rs)):
            fold=1+(.12 if i<6 else .02)*np.sin(f*th+ph+yy*1.5)*(1-yy/2.2); d=.72 if i>3 else .85; G.append(np.c_[r*fold*np.sin(th)+.04*np.sin(yy*3+ph),np.full(seg+1,yy),r*d*fold*np.cos(th)])
        m.grid(mat,np.array(G))
        with m.push(T(0,1.65,.03)): m.lathe(mat,[(.0,-.16),(.06,-.13),(.085,-.05),(.1,.03),(.085,.1),(.05,.14),(0,.155)],10 if m.near else 5,scale=(.88,1.05))
        if m.near:
            for s in(-1,1):
                el=(s*.33,1.02+.05*rng.random(),.08); ha=(s*(.1+.12*rng.random()),1.05+.2*rng.random(),.27); m.tube(mat,[(s*.19,1.36,0),(s*.28,1.22,.02),el,((el[0]+ha[0])/2,(el[1]+ha[1])/2,.2),ha],[.075,.075,.065,.055,.04],7)
# ------------------------------------------------------------------------------------------------------ dome
def dome(m):
    import cupola; return cupola.main_dome(m,F2,CR,SP,OFF,corner,FT)
def ladder(*a): pass
def shell(m):
    """niche with a hollow scallop shell in its head"""
    g=round_arch(0,.05,1.0,1.28,12); m.extrude(WM,sbox(-.72,.0,.72,1.42).difference(g),0,.36,smooth=False); m.poly(WM,g,.02,tint=.72); n=27 if m.cine else 15; G=[]
    for r in np.linspace(.5,.03,7): t=np.linspace(0,pi,n); G.append(np.c_[r*np.cos(t),.80+r*np.sin(t),.05+.28*(r/.5)**2+.045*np.cos(t*14)*(r/.5)])
    m.grid(WM,np.array(G),tint=.9)
def lantern(m,y0,rt):
    """marble lantern: platform, eight buttresses with volutes and shell niches, eight tall windows, fluted cone, gilt ball and cross; 22 m"""
    ap=rt*np.cos(pi/8)+.55; C8=lambda r:[tuple(corner(i,r/np.cos(pi/8))) for i in range(8)]
    m.prism(WM,C8(ap+.55),y0-.7,y0+.15); cornice(m,WM,C8(ap+.35)[::1],y0-.9,1.0,.65,True);
    # parapet of the walkway
    for i in range(8):
        a,b=corner(i-1,(ap+.45)/np.cos(pi/8)),corner(i,(ap+.45)/np.cos(pi/8)); L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,y0+.15)):
            m.box(WM,0,0,-.16,L,.12,0); m.box(WM,0,.95,-.2,L,1.1,.04)
            if m.near:
                for q in np.arange(.25,L-.1,.28):
                    with m.push(T(q,.12,-.08)): m.lathe(WM,[(.05,0),(.085,.22),(.045,.5),(.07,.72),(.07,.83)],6)
            else: m.box(WM,0,.12,-.12,L,.95,-.04)
    R0=3.05                       # drum of the lantern, apothem
    m.prism(WM,C8(R0+.35),y0+.15,y0+1.35); m.sweep(WM,[(0,0),(.16,0),(.16,.12),(0,.2)],[(p[0],y0+1.35-.2,p[1]) for p in C8(R0+.35)],True)
    H=8.6; yb=y0+1.35; s=2*R0*np.tan(pi/8)
    for i in range(8):
        a,b=corner(i-1,R0/np.cos(pi/8)),corner(i,R0/np.cos(pi/8))
        with m.push(wallframe(a,b,yb)):
            o=round_arch(s/2,.35,.98,H-1.2,12); wall(m,WM,sbox(0,0,s,H),[dict(g=o,depth=.5,frame=(WM,.18,.1))])
            if m.near:
                m.box('iron',s/2-.02,.35,-.42,s/2+.02,H-.95,-.38)
                for q in np.arange(1.2,H-1.2,1.0): m.box('iron',s/2-.49,q,-.42,s/2+.49,q+.04,-.38)
        with m.push(RY(pi/8+i*pi/4)):       # the corner: a pilaster on the drum, then a flying buttress with a shell-headed passage
            r=R0/np.cos(pi/8); m.box(WM,-.3,yb,r-.3,.3,yb+H,r+.28,skip='b'); column(m,WM,0,r+.42,yb,yb+H,.2,cap='corinthian')
            ro=ap/np.cos(pi/8)*.985; zi=r+.3; zo=ro-.05; bh=5.2
            with m.push(T(0,yb-1.2,0),RY(-pi/2)):      # draw in the plane through the axis: local x = outward distance
                solid=Polygon([(zi,0),(zo,0),(zo,bh),(zo-.35,bh+.1),(zo-.55,bh+.75)]+[(zi+(zo-zi)*.62*(1-t)**1.7+.05,bh+.75+t*2.1) for t in np.linspace(.12,1,9 if m.near else 3)]+[(zi,bh+2.9)])
                ps=round_arch((zi+zo)/2-.02,.75,(zo-zi)*.56,2.75,10); m.extrude(WM,solid.difference(ps),-.36,.36,back=True,smooth=False)
                if m.near:
                    for sg in(-1,1):
                        with m.push(T(zo-.52,bh+.55,sg*.36 if sg>0 else -.36-.12)): m.lathe(WM,[(0,0),(.46,0),(.46,.12),(0,.12)],16) if False else None
                    th=np.linspace(0,2.2*2*pi,40); sp=np.c_[zo-.5+(.44*(1-th/16))*np.cos(th),bh+.62+(.44*(1-th/16))*np.sin(th)]
                    for sg in(-1,1): m.tube(WM,np.c_[sp,np.full(40,sg*.38)],.055,5)
            m.box(WM,-.48,yb-1.2,zo-.12,.48,yb-.9,zo+.12); m.box(WM,-.46,yb-1.2+bh,zo-.6,.46,yb-1.2+bh+.16,zo+.14)
            pilaster(m,WM,0,yb-1.0,yb-1.2+bh,.42,.1,z=zo)
            if m.near:   # niche in the outer face
                with m.push(T(0,yb+.7,zo+.02)): m.lathe(WM,[(.2,0),(.2,1.2),(.14,1.4),(0,1.45)],8,-pi/2,pi/2)
    yc=yb+H; P8=C8(R0+.32); band(m,WM,P8,yc,.35,.18,True); m.prism(WM,P8,yc,yc+.9); cornice(m,WM,P8,yc+.85,.8,.75,True,dent=.3)
    # attic with shell niches alternating with little volute blocks, then the fluted cone
    ya=yc+1.65; R1=R0-.1
    m.prism(WM,C8(R1),ya-.1,ya+1.5)
    for i in range(8):
        with m.push(RY(pi/8+i*pi/4),T(0,ya,R1/np.cos(pi/8))):
            m.lathe(WM,[(.36,0),(.4,.12),(.26,.25),(.3,.95),(.42,1.15),(.3,1.4),(.12,1.75),(.2,2.0),(0,2.35)],8 if m.near else 4)
        if m.near:
            with m.push(RY(i*pi/4),T(0,ya+.1,R1)): shell(m)
    band(m,WM,C8(R1),ya+1.5,.25,.2,True)
    n=48 if m.near else 8; th=np.linspace(0,2*pi,n+1); hs=np.linspace(0,1,9 if m.near else 2); G=[]
    for t in hs:
        r=(R1+.05)*(1-t)**.92+.34*t; fl=1-(.07*np.abs(np.sin(th*8)) if m.near else 0)*(1-t*.6); G.append(np.c_[r*fl*np.sin(th),np.full(n+1,ya+1.7+t*5.9),r*fl*np.cos(th)])
    m.grid(WM,np.array(G)); yk=ya+7.6
    for i in range(8 if m.near else 0):      # the eight raised edges of the cone
        a=pi/8+i*pi/4; m.tube(WM,[((((R1+.05)*(1-t)**.92+.34*t)+.02)*np.sin(a),ya+1.7+t*5.9,(((R1+.05)*(1-t)**.92+.34*t)+.02)*np.cos(a)) for t in np.linspace(0,1,9)],[.17-.07*t for t in np.linspace(0,1,9)],6,tint=.9)
    m.lathe(WM,[(.36,0),(.55,.1),(.55,.22),(.32,.35),(.28,.7),(.5,.85)] if False else [(.36,yk),(.55,yk+.1),(.55,yk+.22),(.3,yk+.38),(.26,yk+.7),(.46,yk+.85),(.3,yk+.95)],16)
    yb_=yk+.95+1.17; sg=36 if m.near else 10; a=np.linspace(-pi/2,pi/2,sg//2+1); m.lathe('gold',[(1.17*np.cos(t),yb_+1.17*np.sin(t)) for t in a],sg)       # Verrocchio's ball, 4 braccia (2.34 m)
    yx=yb_+1.17; m.lathe('gold',[(.16,yx-.05),(.2,yx+.15),(.09,yx+.3),(.09,yx+.4)],10); g=unary_union([sbox(-.1,0,.1,2.9),sbox(-.85,1.65,.85,1.85)]+[circle(x,y,.17,10) for x,y in((0,2.95),(-.9,1.75),(.9,1.75))]);
    with m.push(T(0,yx+.35,0),RY(pi/2)): m.extrude('gold',g,-.07,.07,back=True)
    return yx+3.35
def drum(m,y0,y1):
    """each side: panelled marble lower field with one great oculus; bare brick and stone toothing above, where the gallery was never begun by 1505"""
    s=2*F2*np.tan(pi/8); yr=y1-YM; oc=(y0+yr)/2+.05
    for i in range(8):
        a,b=side(i)
        with m.push(wallframe(a,b,0)):
            O=circle(s/2,oc,3.75,48 if m.near else 20); inl=[]
            if m.lod<1:
                import tribune as TR; ym=(y0+yr)/2; C_=circle(s/2,oc,4.25,48)
                for sg in(-1,1):
                    for k_ in range(3):
                        for ya,yb_ in((y0+.62,ym-.20),(ym+.20,yr-.42)):
                            u=1.35+k_*2.12; q=sbox(u+.14,ya,min(u+1.98,s/2-.6),yb_); q=q if sg<0 else shapely.affinity.scale(q,-1,1,origin=(s/2,0)); q=q.difference(C_) if k_==2 else q
                            if q.area>.5:
                                h=q.difference(q.buffer(-.34,join_style=2))
                                for g in getattr(h,'geoms',[h]): inl.append((GM,g,0))
                for sx in(-1,1):
                    for sy in(-1,1): inl.append((GM,circle(s/2+sx*3.62,oc+sy*3.72,.30,12).difference(circle(s/2+sx*3.62,oc+sy*3.72,.18,12)),0))
            put(m,WM,sbox(0,y0,s,yr),[dict(g=O,back=None,depth=.02)],inl); oculus(m,s/2,oc,3.75,2.35,1.6,4)
            m.box(GM,0,y0,0,s,y0+.35,.1,skip='kb'); m.box(WM,0,yr-.12,-.3,s,yr+.12,.22)
            # corner pilaster strips
            for x in(0,s):
                m.box(WM,x-(0 if x==0 else 1.05),y0,0,x+(1.05 if x==0 else 0),yr,.26,skip='kb')
                if m.near:
                    for k in range(2): q=y0+.7+k*(yr-y0-.9)/2; m.box(GM,x+(.2 if x==0 else -.85),q,.26,x+(.85 if x==0 else -.2),q+(yr-y0-.9)/2-.42,.275,skip='kb')
            # rough zone, never faced: brown rubble and brick, a row of beam holes over jutting stones, toothed stone piers at the corners, a last course of broken tiles over the marble
            import cupola; rng=np.random.default_rng(i); RB=cupola.rough_block; yt=y1-.42
            if m.near:
                xs=[]; x=2.6+rng.uniform(0,.5)
                while x<s-2.9: xs.append(x); x+=rng.uniform(.85,1.05) if rng.random()<.7 else rng.uniform(1.15,1.75)
                yb=yr+3.35; wob=lambda x: .07*np.sin(x*.9+i)+.05*np.sin(x*2.3); H_=[(x+rng.uniform(-.05,.05),yb+wob(x)+rng.uniform(-.05,.05),rng.uniform(.30,.56),rng.uniform(.26,.50)) for x in xs if rng.random()<.95]
                hol=[dict(g=sbox(x-w/2,y,x+w/2,y+h),depth=rng.uniform(.5,.9),back='interior') for x,y,w,h in H_]; x=2.2
                while x<s-2: hol+=[dict(g=sbox(x-.1,y,x+rng.uniform(.06,.13),y+rng.uniform(.15,.26)),depth=.5,back='interior') for y in(yr+1.25+rng.uniform(-.15,.15),yr+5.55+rng.uniform(-.1,.1)) if rng.random()<.7]; x+=rng.uniform(1.5,2.9)
                if i in(1,7): hol.append(dict(g=sbox(s-4.1,yb+.9,s-3.55,yb+2.25),depth=.9,back='interior'))      # small door into the wall
                with m.push(T(0,0,-.35)): wall(m,'stone_rubble',sbox(0,yr+.12,s,yt),hol,tint=(.74,.69,.67))
                for x,y,w,h in H_:
                    if rng.random()<.9: l=rng.uniform(.30,.62); e=rng.choice((-1,1),p=(.72,.28))*w*.35; RB(m,'stone_pietraforte',x+e-l*.45,y-rng.uniform(.20,.34),-.5,x+e+l*.45,y-rng.uniform(.0,.05),-.35+rng.uniform(.18,.52),rng,.045,tint=rng.uniform(.62,1.05),skip='k')
                for yq,a_ in((yb-1.15,.15),(yt-.95,.12)):      # courses of longer stones that run out a little
                    x=1.7
                    while x<s-1.8:
                        w=rng.uniform(.4,1.2)
                        if rng.random()<.85: RB(m,'stone_pietraforte',x,yq+rng.normal(0,.04),-.5,min(x+w-.02,s-1.7),yq+rng.uniform(.13,.2),-.35+rng.uniform(.03,a_),rng,.02,tint=rng.uniform(.7,1.05),skip='k')
                        x+=w
                for q in range(120 if m.cine else 24):
                    x=rng.uniform(1.9,s-2.6); y=yr+.35+rng.integers(0,int((yt-yr-.9)/.27))*.27; RB(m,('stone_pietraforte','brick_medieval','stone_rubble')[rng.integers(3)],x,y,-.5,x+rng.uniform(.2,.6),y+rng.uniform(.10,.22),-.35+rng.uniform(.015,.11),rng,.015,tint=rng.uniform(.75,1.1),skip='k')
                for sd in(0,1):      # the piers, of the same rough brown stone, toothed for a facing that never came
                    y=yr+.12
                    while y<yt-.05:
                        h=rng.uniform(.20,.34); w=1.42+rng.uniform(-.05,.05)+(.22 if rng.random()<.45 else 0); x0,x1=(-.35,w) if sd==0 else (s-w,s+.35); RB(m,'stone_rubble' if rng.random()<.35 else 'stone_pietraforte',x0,y,-.6,x1,min(y+h+.004,yt+.05),.10+rng.uniform(-.05,.07),rng,.016,tint=rng.uniform(.60,.90)*np.array([.90,.86,.84]),skip='k'); y+=h
                x=.2
                while x<s-.2:        # broken roof tiles and mortar that keep the rain off the head of the marble
                    w=rng.uniform(.18,.42); 
                    if rng.random()<.86: RB(m,('roof_embrice','brick_medieval','stone_pietraforte')[rng.integers(3)],x,yr+.10,-.5,x+w-.01,yr+.28+rng.uniform(-.03,.05),.20+rng.uniform(-.14,.10),rng,.015,tint=rng.uniform(.45,.95),skip='k',drop=.09)
                    x+=w
            else: m.box('stone_rubble',0,yr+.12,-1.5,s,yt,-.35,skip='kb',tint=(.64,.58,.50)); m.box('stone_rubble',-.1,yr+.12,-1.5,1.4,yt,.10,skip='kb',tint=(.60,.55,.48)); m.box('stone_rubble',s-1.4,yr+.12,-1.5,s+.1,yt,.10,skip='kb',tint=(.60,.55,.48))
# ------------------------------------------------------------------------------------------------------ tribunes
def octa(cx,cz,ap,ang,sides): pass
YC=23.4      # head of the old marble at the west front
def dead_tribune(m,i):
    """Brunelleschi's exedra on a diagonal: five shell niches between paired half columns, entablature, conical tile roof"""
    with m.push(RY(i*pi/4)):
        cz=F2-.3; R=6.45; y0=30.4; H=4.75; seg=44 if m.near else 12
        m.prism(WM,[(R*1.0*np.sin(t)+0,cz+R*np.cos(t)) for t in np.linspace(-pi/2,pi/2,25)],27.0,y0)
        sect=pi/5; Rr=R-.7
        for j in range(5):
            c=-pi/2+sect*(j+.5)
            with m.push(T(0,0,cz),RY(c)):
                hw=Rr*np.tan(sect/2)
                with m.push(T(-hw,0,Rr*1.0)):
                    o=round_arch(hw,y0+.75,1.5,3.45,12); wall(m,WM,sbox(0,y0,2*hw,y0+H),[dict(g=o,depth=.001,back=None,frame=(WM,.16,.08))])
                with m.push(T(0,y0+.75,Rr)):
                    m.lathe(WM,[(.75,0),(.75,2.7)]+[(.75*np.cos(t),2.7+.75*np.sin(t)) for t in np.linspace(.2,pi/2,6)],14 if m.near else 6,pi/2,3*pi/2,inside=True); m.poly(WM,round_arch(0,0,1.5,3.45,12).intersection(sbox(-1,-1,1,.0)),0)
                    if m.cine:
                        for q in range(7): t=-pi/2+(q+.5)*pi/7; m.tube(WM,[(0,2.6,-.8),(np.sin(t)*.5,2.6+np.cos(t)*.5,-.62),(np.sin(t)*.85,2.6+np.cos(t)*.85,-.1)],.05,5)
            for s in(-1,1) if True else ():
                with m.push(T(0,0,cz),RY(c+s*(sect/2-.052))): column(m,WM,0,Rr+.12,y0+.2,y0+H,.22,seg=12 if m.near else 5)
        P=[(R*np.sin(t),cz+R*np.cos(t)) for t in np.linspace(-pi/2,pi/2,seg//2+1)]
        m.prism(WM,P,y0-.5,y0+.2); cornice(m,WM,P,y0-.7,.6,.35); m.prism(WM,[(p[0]*.985,cz+(p[1]-cz)*.985) for p in P],y0+H-.02,y0+H+.55,bottom=True); cornice(m,WM,P,y0+H+.45,.75,.6,dent=.42)
        m.prism(WM,[((R+.62)*np.sin(t),cz-.3+(R+.62)*np.cos(t)) for t in np.linspace(-pi/2,pi/2,seg//2+1)],y0+H+1.0,y0+H+1.12,bottom=True)
        import tribune as TR; TR.exedra_roof(m,cz,R+.68,y0+H+1.18,4.5,60+i)
TOP_S,TOP_N=26.1,17.5      # where the marble of the aisle walls ends in 1505 (Settimanni in Poggi 1909, p. LXI: neither side reached the roof, the north side was faced "poco piu che mezza"; the exact strip on the south is a guess)
def body(m):
    import tribune as TR; L=XE-XW; bays=4; w=(L-3.0)/bays; HW,YG=TR.HW,TR.YG; X=[XW+1.5+b*w for b in range(5)]
    for sgn in(1,-1):   # the two flanks; the plan of the north flank is the mirror image
        with m.push(S(1,1,sgn)):
            doors=[(X[1]+.5*w,2.7,6.2),(X[3]+.5*w-.8 if sgn>0 else X[3]+.5*w,3.0,6.6)]; wins=[(X[0]+w*.3,1),(X[0]+w*.72,1),(X[1]+w*.17,1),(X[1]+w*.83,1),(X[2]+w*.5,0),(X[3]+w*.14,0)]      # Poggi 1909, p. LXXVIII: two windows in each of the two western bays, walled up, one in each of the others
            with m.push(T(0,0,AIS)):
                for b in range(bays):
                    loc=[(x-X[b],d) for x,*d in doors if X[b]<x<X[b+1]]; wl=[x-X[b] for x,_ in wins if X[b]<x<X[b+1]]
                    ops=[dict(g=rect(x,.3,d[0]+.5,d[1]+.4),back=None,depth=.02) for x,d in loc]; gaps=[(x-d[0]/2-1.75,x+d[0]/2+1.75,-1,d[1]+2.2) for x,d in loc]+[(x-1.9,x+1.9,5.9,16.6) for x in wl]
                    tp=TOP_S+(.3,-.2,.2,-.1)[b] if sgn>0 else TOP_N+(-.3,.4,0,.6)[b]
                    with m.push(T(X[b],0,0)): TR.aisle(m,w,ops=ops,gaps=gaps,top=tp,seed=70+b+10*sgn); TR.pier(m,0,top=tp+.2,seed=170+b+10*sgn)
                t0=TOP_S if sgn>0 else TOP_N; m.box(WM,XW,0,0,XW+1.5,t0,.62,skip='kb'); m.box('stone_rubble',XW,t0-.1,-.3,XW+1.5,HW+1.4,.32,skip='kb',tint=(.74,.69,.67)); m.box(WM,XE-1.5,0,0,XE,t0,.3,skip='kb'); m.box('stone_rubble',XE-1.5,t0-.1,-.3,XE,HW,.0,skip='kb',tint=(.74,.69,.67))
            gx=XW if sgn>0 else X[2]-.9
            TR.gallery(m,[(gx,AIS),(XE,AIS)],HW,style='star'); m.box(WM,XW if sgn>0 else gx,HW-.03,AIS-.5,XE,HW+.04,AIS+.04,tint=.8)
            for b in range(4):
                if X[b]>=gx:
                    with m.push(T(0,0,AIS)): TR.console(m,X[b],HW-.85,.66)
            if sgn<0:      # the gallery breaks off; its next brackets stand ready, and the tiles of the bare half run out over the wall
                for q in range(5 if m.near else 0): x=gx-.6-q*1.12; m.box(WM,x-.13,HW+.1,AIS-.3,x+.13,HW+.55,AIS+(.95,.9,.55,.9,.4)[q],tint=.8); m.box(WM,x-.12,HW-.25,AIS-.3,x+.12,HW+.1,AIS+(.5,.45,.3,.45,.2)[q],tint=.75)
                slope(m,[(XW,YG-1.35,AIS+.75),(gx,YG-1.35,AIS+.75),(gx,YG-1.1,AIS-.1),(XW,YG-1.1,AIS-.1)],'roof_embrice')
                for q in range(int((gx-XW)/.9) if m.near else 0): m.box('wood_dark',XW+.4+q*.9,YG-1.55,AIS-.4,XW+.52+q*.9,YG-1.40,AIS+.62)
            m.box('stone_rubble',XW,HW+.45,AIS-.5,XE+3,YG-1.13,AIS-.02,skip='b',tint=(.74,.69,.67)); slope(m,[(XW,YG-1.12,AIS-.05),(XE+3,YG-1.12,AIS-.05),(XE+3,YG+2.1,NAV),(XW,YG+2.1,NAV)],'roof_embrice')
            # clerestory: one round window in a bay between upright panels in two rows, an inlaid frieze, a cornice on small blocks, a marble gutter. no gallery
            y0,y1=YG+1.7,41.4
            with m.push(T(0,0,NAV)):
                for b in range(bays):
                    with m.push(T(X[b],0,0)):
                        yh=y1-1.95; oy=yh-.46-2.85; O=circle(w/2,oy,2.45,40 if m.near else 16); inl=[]
                        if m.lod<1:
                            C_=circle(w/2,oy,2.93,40); ym=(y0+yh)/2+.15
                            for sg in(-1,1):
                                for k in range(3):
                                    for ya,yb_ in((y0+.75,ym-.12),(ym+.12,yh-.10)):
                                        u=1.05+k*1.9; q=sbox(u+.10,ya,u+1.80,yb_); q=(q if sg<0 else shapely.affinity.scale(q,-1,1,origin=(w/2,0))).difference(C_)
                                        if q.area<.5: continue
                                        h=q.difference(q.buffer(-.21,join_style=2)); inl+=[(GM,g,0) for g in getattr(h,'geoms',[h])]
                            inl+=[(GM,sbox(1.0,y0+.25,w-1.0,y0+.55),0)]
                        put(m,WM,sbox(0,y0,w,yh),[dict(g=O,back=None,depth=.02)],inl); oculus(m,w/2,oy,2.45,1.70,1.0,4)
                        m.box(WM,-.8,y0,0,.8,yh+.95,.36,skip='kb')
                        if m.near:
                            for s_ in(-1,1):
                                for ya,yb_ in((y0+.75,ym-.12),(ym+.12,yh-.10)): m.box(GM,s_*.40-.19,ya,.36,s_*.40+.19,yb_,.372,skip='kb')
                x0,x1=XW-.2,XE+.9; f=sbox(x0,yh,x1,yh+.95); put(m,WM,f,(),[(GM,sbox(x0,yh+.02,x1,yh+.14),0)]+[t for t in TR.lozenges(x0,x1,yh+.20,yh+.86,.52)] if m.near else []); m.box(WM,x0,yh-.06,-.3,x1,yh+.04,.16,skip='k')
                if m.near:
                    for q in np.arange(x0+.2,x1-.1,.55): m.box(WM,q,yh+.95,0,q+.24,yh+1.22,.52,tint=.85)
                    m.box(GM,x0,yh+.96,0,x1,yh+1.20,.03,skip='kb')
                m.box(WM,x0,yh+1.22,-.6,x1,yh+1.42,.72); m.box(WM,x0,yh+1.42,-.6,x1,yh+1.66,.88); m.box('marble_aged',x0,yh+1.66,-.5,x1,yh+1.72,.90,tint=.75); m.box(WM,x0,yh+1.72,.72,x1,yh+1.90,.90,tint=.9)
                m.box(WM,XW,y0,-.4,XW+1.5,yh+.95,.37,skip='b'); m.box(WM,XE-1.5,y0,-.4,XE+2,yh+.95,.2,skip='b')
            slope(m,[(XW-.05,y1-.12,NAV+.25),(XE+3,y1-.12,NAV+.25),(XE+3,y1+4.6,0),(XW-.05,y1+4.6,0)],'roof_embrice')
            kinds=('campanile','canonici') if sgn>0 else ('balla','mandorla')
            for (x,dw,dh),kd in zip(doors,kinds): portal(m,x,AIS,dw,dh,kind=kd,flip=sgn)
            with m.push(T(0,0,AIS)):
                for x,blind in wins: aisle_window(m,x,blind)
    ridge_tiles(m,(XW+.2,y1+4.6,0),(XE+3,y1+4.6,0),'roof_embrice',.2)
def twist(m,mat,x,z,y0,y1,r):
    """twisted column: two strands round one another"""
    if not m.near: m.box(mat,x-r,y0,z-r,x+r,y1,z+r); return
    n=int((y1-y0)/(.07 if m.cine else .17)); t=np.linspace(0,1,n+1); a=t*(y1-y0)*5.2
    for q in(0,pi): m.tube(mat,np.c_[x+r*.52*np.cos(a+q),y0+t*(y1-y0),z+r*.52*np.sin(a+q)],r*.60,7 if m.cine else 5)
    for y in(y0-.16,y1): m.box(WM,x-r*1.5,y,z-r*1.5,x+r*1.5,y+.16,z+r*1.5)
def aisle_window(m,x,blind):
    """tall window of the aisles: twisted columns, a deep splay with inlaid stars, steep gable with a rose, pinnacles, a small figure on the top. the eight western ones are walled up
    with marble behind their middle column"""
    y,w,h=6.6,1.9,9.0; r=w*.866; g=pointed(x,y,w,h); o=.62
    if not m.near: m.extrude(WM,g.buffer(.5,join_style=2).difference(g),0,o*.8); m.poly(WM if blind else 'glass_dark',g,.03,tint=.85 if blind else None); return
    g1=pointed(x,y,w+.9,h+.45); m.extrude(WM,g1.buffer(.10).difference(g1).intersection(sbox(-999,y,999,99)),0,o)
    splay(m,WM,g1,g,o-.02,.06,tint=.95); k=14
    for s in(-1,1):       # inlay on the splay: small dark lozenges
        for q in range(k): yy=y+.4+q*(h-r-.3)/k; c=np.array((x+s*(w/2+.22),yy,.30)); m.add(GM,[c+[0,-.17,.012],c+[s*.13,0,.18],c+[0,.17,.012],c+[-s*.13,0,-.13]],[[0,1,2],[0,2,3]] if s>0 else [[0,2,1],[0,3,2]])
    if blind:
        m.poly(WM,g,.05,tint=.93); inl=[sbox(x+s*w*.25-.28,y+.35+q*(h-r-.3)/4,x+s*w*.25+.28,y+.05+(q+1)*(h-r-.3)/4) for s in(-1,1) for q in range(4)]
        for q in inl: m.poly(GM,q.difference(q.buffer(-.08,join_style=2)),.056); m.poly(PM,foil(q.centroid.x,q.centroid.y,.13,4,0,4),.056)
        m.poly(GM,foil(x,y+h-r*.62,.34,4,0,5),.056)
    elif m.cine and m.glass: glaze(m,g,.06,'stained')
    else: m.poly('glass_dark',g,.05)
    column(m,WM,x,.16,y,y+h-r,.085,seg=8,cap='corinthian')
    for s in(-1,1):
        m.extrude(WM,pointed(x+s*w*.25,y+h-r-.25,w*.5,w*.56).buffer(.07).difference(pointed(x+s*w*.25,y+h-r-.25,w*.5,w*.56)).intersection(g).intersection(sbox(-999,y+h-r-.2,999,99)),.05,.22)
        twist(m,WM,x+s*(w/2+.66),o+.02,y+.2,y+h-r+.1,.17); twist(m,PM,x+s*(w/2+.34),o-.16,y+.2,y+h-r,.10)
        m.box(WM,x+s*(w/2+1.02)-.17,y-.5,0,x+s*(w/2+1.02)+.17,y+h+.1,.55,skip='kb')
        with m.push(T(x+s*(w/2+1.02),y+h+.1,.28)): m.lathe(WM,[(.24,0),(.27,.14),(.17,.2),(.03,1.7),(.10,1.8),(0,2.0)],4,a0=pi/4,a1=2*pi+pi/4,smooth=False)
    yt=y+h+.25; a=w/2+1.0; yb=y+h-r*.45; tp=yt+2.5; op=pointed(x,y,w+1.05,h+.52)
    gb=Polygon([(x-a,yb),(x+a,yb),(x,tp)]).difference(op); m.extrude(WM,gb,0,.44,smooth=False); rim=Polygon([(x-a,yb),(x,tp),(x+a,yb),(x+a-.24,yb),(x,tp-.42),(x-a+.24,yb)]); m.extrude(WM,rim.buffer(0),.44,.58,smooth=False)
    cy=yt+.95; c=circle(x,cy,.44,18); m.poly(GM,c,.452); m.extrude(WM,c.difference(foil(x,cy,.30,6,0,4)),.44,.52); m.poly(PM,circle(x,cy,.10,8),.53)
    for s in(-1,1):
        for q in range(7):
            t=(q+.5)/7
            crocket(m,WM,x+s*a*(1-t),yb+(tp-yb)*t,.5,.30,-s*.9,s*pi/2)
    with m.push(T(x,tp-.05,.5)): m.lathe(WM,[(.16,-.1),(.12,.1),(.22,.22),(.2,.3),(0,.32)],8)
    statue(m,x,tp+.25,.5,1.15,WM,int(abs(x))%37)
    m.box(WM,x-a-.1,y-.5,0,x+a+.1,y-.26,o+.28); m.box(GM,x-a,y-.72,0,x+a,y-.5,.42,skip='k'); m.box(WM,x-a,y-.26,0,x+a,y-.1,o+.12)
def mosaic_figure(m,name,x,y,z,h,cols):
    """a figure laid in glass tesserae: a carved one pressed flat, its light and shade kept as colour. cols: skin, robe, mantle, wings, hair"""
    f=STATUES+name+'.npz'
    if not m.near or not os.path.exists(f): print('no mosaic',name) if m.near else None; return
    D=np.load(f); L='c' if m.cine else 'n'; l=np.array([-.45,.62,.64])
    with m.push(T(x,y,z),S(h/1.8,h/1.8,h/1.8*.035)):
        V=D[f'{L}V0'].astype(float); F=D[f'{L}F0']; n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); F=F[n[:,2]>0]; n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
        for i in range(3):
            for q in range(3): N[:,q]+=np.bincount(F[:,i],n[:,q],len(V))
        N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]; s=np.clip(N@l,0,1); s=np.floor((.32+.85*s)*7)/7      # seven steps of glass, as in the work
        X,Y,Z=V.T; top=Y.max(); hd=(Y>1.50)&(np.abs(X)<.16); k=np.where(hd,np.where((Z<.045)|(Y>1.74),4,0),np.where((Z<-.10)&(np.abs(X)>.10)|(np.abs(X)>.36)&(Y>.55),3 if len(cols)>3 else 2,np.where(X*.55+Y>1.05+.10*np.sin(Y*9),2,1)))
        m.add('majolica',V,F,np.tile([0,0,1.],(len(V),1)),V[:,:2]*1.,s[:,None]*np.array(cols)[k])
def portal(m,x,z,w=2.7,h=6.2,kind='campanile',flip=1):
    """marble portal standing out from the wall, steep gable, real opening with wooden leaves. the four side doors differ (Poggi 1909, pp. XX, LXV-LXXIV)"""
    import sculpt; A='marble_aged'; ST=.17; YS=h+.28; arc=lambda o,y=.75: pointed(0,y,2*o,YS-y+1.12*o,.5636,16 if m.cine else 9); HO=w/2+.85      # the arches rise from the lintel and their steps are narrow, so that the whole lunette stands open
    sp=dict(campanile=dict(g=5.0,o=1.05,cols=PM,ord=(GM,WM,PM)),canonici=dict(g=6.4,o=1.25,cols=WM,ord=(WM,PM,WM)),balla=dict(g=4.4,o=.95,cols=GM,ord=(WM,GM,WM)),mandorla=dict(g=7.2,o=1.35,cols=WM,ord=(WM,WM,PM)),
            main=dict(g=6.2,o=1.35,cols=PM,ord=(PM,WM,PM)),side=dict(g=4.6,o=1.15,cols=GM,ord=(PM,WM,GM)),sideN=dict(g=4.6,o=1.15,cols=PM,ord=(GM,WM,PM)))[kind]; O=sp['o']; gt=h+1.2+sp['g']; bw=w/2+1.7
    def st(name,X,Y,Z,H,ry=0,mir=False,cut=1800,mat='marble_aged',**k):
        if m.near and not carved_figure(m,name,X,Y,Z,H,mat,ry,mir=mir,cut=cut,**k): print('no statue',name)
    fig=lambda X,Y,Z,H,ry=0,mat=WM,**k: sculpt.carved(m,X,Y,Z,H,mat,ry,cell=(.028 if m.cine else .085),**k) if m.near else None
    with m.push(T(x,0,z),S(flip,1,1)):      # the north flank is drawn as a mirror image: the doors are turned back, left is the viewer's left everywhere
        for q in range(4 if kind not in('main','side','sideN') else 0): e=.45*(3-q); m.box(WM,-bw-e,q*.19,0,bw+e,(q+1)*.19,O+.25+e,skip='kb',tint=.88)
        body_=Polygon([(-bw,.5),(bw,.5),(bw,h+1.2),(0,gt),(-bw,h+1.2)]); arch=arc(HO)
        m.extrude(WM,body_.difference(arch),0,O,smooth=False)
        n=3 if m.near else 1
        for k in range(n):       # receding orders with a colonnette in every step
            a=arc(HO-k*ST); b=arc(HO-(k+1)*ST); zf=O-.05-k*(O-.15)/3; m.extrude(sp['ord'][k],a.difference(b),zf-.32,zf-.12)
            if m.near:
                for s in(-1,1): (twist if (k+(kind in('mandorla','canonici')))%2==0 else lambda m,mt,X,Z,ya,yb,r: column(m,mt,X,Z,ya,yb,r,seg=8))(m,sp['cols'] if k!=1 else WM,s*(HO-k*ST-.06),zf-.06,.95,h+.12,.085)
        inner=arc(HO-3*ST+.03); ty=sbox(-w,h,w,h+9).intersection(inner)
        m.box(WM,-w/2-.3,h-.5,-.1,w/2+.3,h,.34); m.box(WM,-w/2-.3,h-.02,-.1,w/2+.3,h+.07,.42)
        for s in(-1,1): m.box(WM,s*(w/2+.15)-.15,.75,-.3,s*(w/2+.15)+.15,h-.5,.12,skip='kb')
        g=sbox(-w/2,.75,w/2,h-.5)
        if m.cine: door(m,g,-.18,seed=int(abs(x))%97)
        else:
            m.poly('interior',g,-.26); nb=8
            for i in range(nb): m.box('wood_dark',-w/2+i*w/nb+.01,.76,-.26,-w/2+(i+1)*w/nb-.01,h-.51,-.16+.012*(i%2),skip='k',tint=.85+.3*((i*37)%7)/7)
            if m.near:
                for s in(-1,1):
                    for yy in(1.2,2.6,4.0,5.1): m.box('wood_dark',s*w/4-w/4+.05,yy,-.16,s*w/4+w/4-.05,yy+.16,-.10,skip='k',tint=.8)
                for i in range(6):
                    for j in range(9): m.lathe  if False else m.box('iron',-w/2+.2+i*(w-.4)/5-.03,1.0+j*.55,-.15,-w/2+.2+i*(w-.4)/5+.03,1.06+j*.55,-.07,skip='k')
        lz=.10; m.poly(WM,ty,lz,tint=.9); m.poly(WM,arc(HO-.02).difference(sbox(-w/2-.29,0,w/2+.29,h-.02)),.025,tint=.85);      # nothing may shine through beside the lunette
        [m.box(WM,s*(w/2+.42)-.16,.5,-.3,s*(w/2+.42)+.16,h+.2,.03,skip='kb',tint=.85) for s in(-1,1)]
        if m.near:      # the lunette
            led=lambda a,b_=.62,hh=.20: [m.box(WM,-a,h+.07,.1,a,h+.07+hh*.55,b_,tint=.95),m.box(WM,-a-.06,h+.07+hh*.55,.1,a+.06,h+.07+hh,b_+.07)]
            if kind=='mandorla':      # Annunciation in mosaic by Domenico Ghirlandaio, 1489-90: gold ground, the angel with a lily, the Virgin at her desk
                m.poly('gold',ty,lz+.01,tint=(1.02,.93,.76)); base=h+.16
                m.poly('majolica',sbox(-w/2,h,w/2,h+.20).intersection(ty),lz+.012,tint=(.34,.20,.13)); [m.poly('majolica',Polygon([(x_-.16,h+.02),(x_+.16,h+.02),(x_+.10,h+.18),(x_-.10,h+.18)]).intersection(ty),lz+.014,tint=(.75,.70,.60)) for x_ in np.arange(-w/2+.2,w/2,.5)]
                mosaic_figure(m,'angel_scroll',-w*.235,base-.10,lz+.030,1.48,[(.95,.66,.48),(.86,.84,.80),(.62,.12,.09),(.62,.42,.16),(.24,.42,.62)]); mosaic_figure(m,'reparata',w*.245,base-.10,lz+.030,1.50,[(.95,.68,.52),(.58,.12,.10),(.05,.13,.42),(.05,.13,.42),(.45,.28,.14)])
                m.extrude('majolica',Polygon([(w*.03,base),(w*.03+.36,base),(w*.03+.32,base+.72),(w*.03+.04,base+.72)]),lz+.02,lz+.034,tint=(.42,.25,.12)); m.poly('majolica',Polygon([(w*.03-.05,base+.74),(w*.03+.41,base+.74),(w*.03+.41,base+.80),(w*.03-.05,base+.80)]),lz+.036,tint=(.92,.90,.82))
                for (x_,y_) in((-.34,1.05),(-.27,1.16),(-.40,1.20)): m.poly('majolica',foil(x_,base+y_,.075,6,0,3),lz+.052,tint=(.97,.96,.92))      # the lily
                m.poly('majolica',sbox(-.345,base+.45,-.325,base+1.10),lz+.050,tint=(.12,.34,.12))
                for x_ in(-w*.235-.02,w*.245): m.poly('gold',circle(x_,base+1.235,.215,24).difference(circle(x_,base+1.235,.19,24)),lz+.030,tint=(.62,.30,.14))
            elif kind=='canonici':      # Madonna with the child between two kneeling angels with bronze wings (about 1396-1402)
                led(w/2+.26); st('madonna_stand',0,h+.27,.36,1.55,cut=3000)
                for s in(-1,1): st('angel_bronze',s*.84,h+.27,.34,1.30,ry=-s*.95,mir=s>0,cut=1700,mat2='bronze_verdigris')
            elif kind=='main':      # Madonna enthroned between Zenobius and Reparata, two angels draw back a curtain
                led(w/2+.28)
                for s in(-1,1):      # the curtain hangs from a ring under the point of the arch and is caught up in the angels' hands
                    R_=12 if not m.cine else 34; C_=10 if not m.cine else 30; G=[]
                    for v in np.linspace(0,1,R_):
                        xa=s*(.10+.22*v**2); xb=s*(w*.10+(w*.40)*np.sin(min(1,v*1.25)*pi/2)*(1 if v<.62 else 1-.16*(v-.62)/.38)); y_=h+.27+(1-v)*2.50; G.append([(xa+(xb-xa)*u if v<.62 else xb-(xb-xa)*(1-u)*(.62+.38*np.cos((v-.62)/.38*pi/2)),y_-.20*u*v*(v<.62)-.10*np.sin(u*pi)*v,.135+.045*np.sin(u*21+v*2.2)*(.25+.75*v)+.03*np.sin(u*8+v*5)) for u in np.linspace(0,1,C_)])
                    m.grid('cloth_dyed',np.array(G),tint=(.62,.13,.10),flip=s>0)
                m.box(WM,-.56,h+.27,.12,.56,h+1.75,.24); m.extrude(WM,Polygon([(-.60,h+1.75),(.60,h+1.75),(.34,h+2.10),(0,h+2.42),(-.34,h+2.10)]),.12,.26,smooth=False); m.box(WM,-.60,h+1.70,.12,.60,h+1.78,.30)
                st('madonna_glass',0,h+.34,.42,1.85,cut=3600); st('eligius',-1.02,h+.27,.40,1.42,ry=.35,cut=2600); st('reparata',1.02,h+.27,.40,1.38,ry=-.35,cut=2600)
                for s in(-1,1): st('angel_curtain',s*1.72,h+.27,.34,1.12,ry=-s*.30,mir=s<0,cut=2200)
            elif kind in('side','sideN'):      # Arnolfo's groups: the Nativity at the north door, the Dormition at the south door
                led(w/2+.26,.72,.42)
                if kind=='side':
                    st('dormition',0,h+.47-.0,.50,1.55 if w>2.9 else 1.45,cut=3200)
                    for q,(a,H_,nm) in enumerate(((-.38,1.10,'mourner'),(-.24,1.28,'mourner_book'),(-.09,1.36,'peter'),(.06,1.38,'john_old'),(.21,1.28,'mourner_young'),(.35,1.10,'mourner'))): st(nm,a*w,h+.52,.24-.03*(q%2),H_*.92,ry=.30*(1 if a<0 else -1)+.1*(-1)**q,mir=q>2,cut=1300)
                else:
                    st('dormition',0,h+.47,.48,1.55 if w>2.9 else 1.45,mir=True,cut=3200); m.box(WM,-.42,h+.49,.14,.34,h+1.14,.34,tint=.95)
                    with m.push(T(-.04,h+1.20,.25),RZ(pi/2)): m.lathe(WM,[(0,-.30),(.075,-.25),(.10,-.08),(.085,.10),(.055,.16),(.07,.24),(.05,.31),(0,.34)],12)
                    for s in(-1,1): st('angel_pray',s*w*.33,h+.49,.24,1.02,ry=-s*.45,mir=s>0,cut=2000)
            else:      # Madonna between two angels
                led(w/2+.26); st('madonna_stand' if kind=='balla' else 'madonna_glass',0,h+.27,.38,1.50 if kind=='balla' else 1.80,cut=3200)
                for s in(-1,1): st('angel_pray' if kind=='balla' else 'angel_scroll',s*.80,h+.27,.34,1.18,ry=-s*.40,mir=s>0,cut=2000)
        # the gable
        if m.near:
            e=.34; inner_=Polygon([(-bw+.5,h+1.55),(bw-.5,h+1.55),(0,gt-.85)]).difference(arch.buffer(.20)).buffer(0)
            for q in getattr(inner_,'geoms',[inner_]):
                if q.area>.1: m.poly(GM if kind not in('mandorla','canonici') else WM,q.difference(q.buffer(-.13,join_style=2)) if q.buffer(-.13,join_style=2).area>.02 else q,O+.008)
            rim=Polygon([(-bw-.12,h+1.05),(0,gt+.15),(bw+.12,h+1.05),(bw-.22,h+1.05),(0,gt-.42),(-bw+.22,h+1.05)]).buffer(0); m.extrude(WM,rim,O,O+.16,smooth=False)
            if kind=='mandorla':      # Assumption of the Virgin in an almond, carried by angels, 1414-21 (Nanni di Banco): Thomas kneels below on the left and takes her girdle, a bear climbs an oak on the right, three angels make music at the top
                u=.34; t=np.linspace(0,2*pi,41); al=Polygon([(.92*np.sin(a)*(1-.10*abs(np.cos(a))),h+u+4.55+1.56*np.cos(a)) for a in t]).buffer(0); m.extrude(WM,al.difference(al.buffer(-.13)),O,O+.22); m.poly(GM,al.buffer(-.13),O+.006,tint=1.1)
                with m.push(T(0,h+u+3.35,O)): m.lathe(WM,[(0,-.10),(.42,-.02),(.50,.10),(.44,.24),(0,.26)],14)      # a bank of cloud
                st('assunta',0,h+u+3.45,O+.16,1.90,cut=4200)
                for s in(-1,1): st('angel_fly',s*1.28,h+u+2.98,O+.20,1.15,ry=-s*.75,mir=s>0,cut=2600); st('angel_fly',s*1.06,h+u+4.35,O+.14,.96,ry=-s*.95,mir=s>0,cut=2200)
                for s in(-1,0,1): st('angel_horn',s*.50,h+u+(5.62 if s else 6.12),O+(.10 if s else .16),.72,ry=s*.5,mir=s>0,cut=1800)
                st('thomas_kneel',-1.98,h+2.02,O+.18,1.22,ry=.95,cut=2400)
                m.tube('gold',[(-.30,h+u+4.35,O+.42),(-.72,h+u+3.95,O+.50),(-1.20,h+u+3.35,O+.46),(-1.66,h+3.16,O+.42)],[.030,.034,.034,.030],6,tint=(.55,.33,.20))      # the girdle, of copper since 1435
                m.tube(WM,[(2.02,h+1.72,O+.06),(2.08,h+2.20,O+.10),(1.98,h+2.66,O+.12),(2.02,h+3.02,O+.10)],[.11,.085,.07,.04],8); [m.tube(WM,[(2.0,h+2.55+.1*q_,O+.11),(2.0+dx,h+2.95+.1*q_,O+.14)],[.045,.02],6) for q_,dx in enumerate((-.26,.16,-.12))]; R_=np.random.default_rng(5)
                for q in range(30): a=R_.uniform(0,2*pi); rr=.40*np.sqrt(R_.random()); crocket(m,WM,1.96+rr*np.cos(a),h+3.02+rr*.8*np.sin(a),O+.06+R_.uniform(0,.14),.17,R_.uniform(-2.5,2.5),0,seed=q)
                with m.push(T(1.62,h+1.78,O+.20),RY(.55)): bear(m,1.02)
                for s in(-1,1):
                    for q in range(3):
                        with m.push(T(s*(w/2+1.32),2.2+q*1.9,O+.02)): c=foil(0,0,.33,6,0,4); m.extrude(WM,c.difference(circle(0,0,.22,12)),0,.07); m.lathe(WM,[(0,-.17),(.10,-.07),(.085,.03),(.10,.12),(.05,.20),(0,.22)],8)
            elif kind=='canonici':
                c=circle(0,h+4.1,.62,24); m.extrude(WM,c.difference(circle(0,h+4.1,.46,24)),O,O+.14); m.poly(GM,circle(0,h+4.1,.46,24),O+.01)
                with m.push(T(0,0,0)): sculpt.carve(m,WM,circle(0,h+4.1,.46,24),O+.01,.20,[sculpt.F_(0,1.5,dress='mantle',beard=True,hair='long',L='hold',R='raise',y=-.9)],1.9,h+3.68,N=54 if m.cine else 22)
            else: yc,rc=(h+4.72,.60) if kind=='main' else (h+3.66,.42); c=circle(0,yc,rc,28); m.extrude(WM,c.difference(foil(0,yc,rc*.68,4,0,5)),O,O+.1); m.poly(PM if kind!='balla' else GM,foil(0,yc,rc*.68,4,0,5),O+.012)
        for s in(-1,1):
            X=s*(w/2+1.4); m.box(WM,X-.38,.5,O-.05,X+.38,h+1.4,O+.42,skip='b')
            if m.near:
                for q in range(3): ya=1.2+q*(h-.2)/3; f=lancet_(X,ya,ya+(h-.2)/3-.35,.34); m.poly(sp['cols'] if sp['cols']!=WM else GM,f,O+.426)
                m.box(WM,X-.46,h+1.25,O-.05,X+.46,h+1.45,O+.50)
            if kind in('mandorla','canonici','main') and m.near: m.box(WM,X-.26,h+1.4,O-.02,X+.26,h+2.5,O+.38); st({'mandorla':('obadiah','thinker'),'canonici':('beardless','jeremiah'),'main':('stephen','luke')}[kind][s>0],X,h+2.5,O+.18,1.25,ry=-s*.35,cut=2400)
            else:
                with m.push(T(X,h+1.4,O+.15)): m.lathe(WM,[(.42,0),(.5,.1),(.3,.4),(.05,2.6),(.16,2.75),(0,3.1)],4 if not m.cine else 8,a0=pi/4,a1=2*pi+pi/4,smooth=False)
            n=int(sp['g']*1.6)
            for q in range(n):
                t=(q+.5)/n
                crocket(m,WM,s*(bw+.05)*(1-t),h+1.18+(gt-h-1.2)*t,O-.10,.46,-s*np.arctan2(gt-h-1.2,bw)*.8,s*pi/2)

        with m.push(T(0,gt-.1,O-.25)): m.lathe(WM,[(.20,0),(.15,.28),(.30,.50),(.32,.60),(0,.64)],8 if m.near else 4)
        if kind in('canonici','main','mandorla'): st({'canonici':'angel_scroll','main':'baptist_young','mandorla':'philip'}[kind],0,gt+.5,O-.25,1.5,cut=2600)
        else:
            finial(m,WM,0,gt+.5,O-.25,1.05)
def bear(m,h):
    """the bear of the Porta della Mandorla: it stands on its hind legs and has its forepaws on the trunk of the oak, which is at its left"""
    import sculpt as sc
    C=lambda P,a,b,r,q: sc.cone(P,a,b,r,q)[0]; B=lambda P,c,r: sc.ball(P,c,r)
    def f(P):
        d=sc.smin(C(P,(0,.50,0),(.06,.98,.02),.26,.20),B(P,(.0,.44,-.04),.27),.10); d=sc.smin(d,C(P,(.06,.98,.02),(.10,1.20,.05),.17,.13),.09); d=sc.smin(d,B(P,(.11,1.30,.07),.145),.05); d=sc.smin(d,C(P,(.14,1.28,.14),(.20,1.25,.29),.085,.060),.04); d=sc.smin(d,B(P,(.21,1.265,.335),.035),.01)
        for s in(-1,1): d=sc.smin(d,B(P,(.10+s*.115,1.43,.03),.048),.02)
        for s,y in((-1,.98),(1,1.14)): e=(.26+.05*s,y-.06,.14+.05*s); d=sc.smin(d,C(P,(.06+s*.10,.95,.08),e,.105,.075),.07); d=sc.smin(d,C(P,e,(.47,y+.06,.10),.070,.060),.04)
        for s in(-1,1): k=(s*.17,.34,.16); d=sc.smin(d,C(P,(s*.13,.46,.02),k,.16,.115),.07); d=sc.smin(d,C(P,k,(s*.16,.08,.04),.095,.075),.05); d=sc.smin(d,C(P,(s*.16,.055,.02),(s*.17,.05,.20),.065,.055),.04)
        fur=.010*np.sin(P[:,0]*31+2*np.sin(P[:,1]*13))*np.sin(P[:,1]*26+1.5*np.sin(P[:,2]*17)); return np.minimum(d+fur,sc.bx(P,(0,-.02,.04),(.30,.03,.22),.02))
    with m.push(S(h/1.5)): sc.nets(m,WM,f,(-.45,-.08,-.42),(.62,1.58,.48),.026 if m.cine else .06)
def lancet_(x,y0,y1,w): return pointed(x,y0,w,y1-y0,1.,6)
def facade(m):
    """west front in 1505: Arnolfo's and his followers' coloured marble front with three portals and about twenty large figures, unfinished at about 18 m, bare wall above it
    (Poggi 1909, pp. XXVIII-LXIV, after the drawing made before it was taken down in 1587). Places of the single figures between the doors and piers are estimates"""
    import tribune as TR, sculpt; H=18.0
    fig=lambda X,Y,Z,h,ry=0,**k: sculpt.carved(m,X,Y,Z,h,WM,ry,cell=(.028 if m.cine else .075),**k) if m.near else statue(m,X,Y,Z,h,WM,int(abs(X*7))%50,seated=k.get('pose')=='sit')
    with m.push(T(XW,0,0),RY(-pi/2)):     # facing west: local x runs north(-) to south(+), z out
        W=AIS+.6; yN=41.4; YA=TR.YG+.35; big=Polygon([(-W,0),(W,0),(W,YA),(NAV+.4,YA+2.5),(NAV+.4,yN+.75),(0,yN+5.1),(-NAV-.4,yN+.75),(-NAV-.4,YA+2.5),(-W,YA)]); body_=big.intersection(sbox(-99,H-2.6,99,99)); tn=(.76,.70,.67)
        ocu=[dict(g=circle(0,33.5,2.9,40),depth=1.4,frame=('brick_medieval',.45,.06),open_bottom=False)]+[dict(g=circle(s*15.6,25.4,1.9,30),depth=1.2,frame=('brick_medieval',.35,.05),open_bottom=False) for s in(-1,1)]
        TR.rough(m,body_,0,1296,tint=tn,ops=ocu); m.poly('stone_rubble',body_,-1.45,tint=tn,flip=True); m.reveal('stone_rubble',body_.exterior.coords,-1.45,0,tn,outward=True,smooth=False)
        if m.near:
            for c0,c1,h0,h1 in((-W+.1,-W+1.0,H,YA-.2),(W-1.0,W-.1,H,YA-.2)):   # brick quoins ready for the facing
                for q in np.arange(h0,h1,.55): m.box('brick_medieval',c0,q,0,c1-(.25 if int(q/.55)%2 else 0),q+.27,.06,skip='k')
        # marble, with a stepped and broken upper edge
        rng=np.random.default_rng(1587); zw=.85; lv=lambda x: float(np.interp(x,(-W,-17.5,-13.,-9.,-5.,-1.,3.,7.,11.,15.,W),(H-1.0,H-.7,H-.3,H+.2,H+.6,H+.35,H+.5,H+.75,H+.3,H-.2,H-.8))); t=TR.toothed(-W,W,lv,rng,c=.27,jump=False)
        st=Polygon([(W,0),(-W,0)]+t).buffer(0); doors=[(0,4.1,8.6,'main'),(-14.2,2.9,6.2,'sideN'),(14.2,2.9,6.2,'side')]; inl=[]; piers=(-W+.85,-9.95,9.95,W-.85); nich=[]
        rows=((2.15,4.75),(5.95,8.35),(9.55,12.0),(13.2,15.7)); bays=((-20.0,-17.6),(-10.9+1.8-.0,-3.9),(3.9,9.1),(17.6,20.0))
        if m.lod<1:
            for a,b in bays+((-16.8,-11.0),(11.0,16.8)):
                n=max(2,int(round((b-a)/1.25)))
                for r,(y0,y1) in enumerate(rows):
                    if abs(a)<17 and abs(b)<17 and abs(a)>10 and y0<12.9: continue
                    inl+=TR.hexes(a,b,y0,y1,n,.30,.16) if r%2==0 else TR.squares(a,b,y0,y1,n,.28,.14)
        with m.push(T(0,0,zw)):
            put(m,WM,st,[dict(g=unary_union([pointed(x,.75,w+1.66,h+.28-.75+1.12*(w/2+.83),.5636,12),rect(x,0,w+1.6,2)]),back=None,depth=zw) for x,w,h,_ in doors],inl)
        m.reveal(WM,np.array([(-W,0)]+t+[(W,0)]),0,zw,closed=False,smooth=False)
        with m.push(T(0,0,zw)): TR.worn_edge(m,t,np.random.default_rng(1588),.5,[(p-.9,p+.9) for p in piers])
        PO=(.62,.34,.33)      # porphyry
        gaps=[(x-w/2-1.9,x+w/2+1.9,-1,h+2.2) for x,w,h,_ in doors]+[(x-w/2-.9,x+w/2+.9,-1,h+3.9) for x,w,h,_ in doors]; B=[(0,.55,.55,WM),(.55,.35,.40,GM),(.9,.5,.46,WM),(1.4,.5,.25,PM)]
        for y in(4.95,8.5,12.15,15.85): B+=[(y,.22,.10,GM),(y+.22,.14,.34,WM),(y+.36,.30,.16,PM),(y+.66,.16,.40,WM),(y+.82,.20,.10,GM)]
        with m.push(T(0,0,zw)): TR.gapped(m,-W-.02,W+.02,B,gaps,16.9)
        for x in piers:      # the four great piers, every face filled with coloured panels, a Doctor of the Church high up in each
            top=15.6; m.box(WM,x-.85,0,zw,x+.85,top,1.75,skip='kb'); 
            with m.push(T(0,0,1.75)): TR.gapped(m,x-.9,x+.9,B,(),top)
            if m.near:
                for r,(y0,y1) in enumerate(rows[:2]):
                    g=lancet_(x,y0+.15,y1-.1,.86); m.poly((GM,PM,GM)[r],g,1.757,tint=PO if r==1 else None); m.extrude(WM,g.buffer(.1,join_style=2).difference(g),1.74,1.81,smooth=False)
                    for s in(-1,1): (twist if r%2 else (lambda m,mt,X,Z,a,b,r_: column(m,mt,X,Z,a,b,r_,seg=8)))(m,(PM,GM,PM)[r],x+s*.70,1.84,y0+.1,y1-.15,.10)
            niche(m,x,9.30,1.72,1.00,2.25); carved_figure(m,{-1:'jeremiah',0:'baptist_young',1:'thinker',2:'matthew'}[int(np.sign(x))*(1 if abs(x)>12 else 0)+(2 if 0<x<12 else 0)],x,9.52,2.02,1.66,WM,seed=int(abs(x)*5),ry=.1*np.sign(x)) or statue(m,x,9.5,2.0,1.6,WM,int(abs(x)*5)%50)      # the standing figure of the second order on each pier
            niche(m,x,12.95,1.72,1.05,2.55); carved_figure(m,('gregory','ambrose','augustine','jerome')[piers.index(x)],x,13.02,2.05,1.72,WM,ry=.08*np.sign(-x)) or statue(m,x,13.0,2.02,1.8,WM,int(abs(x)*3))
            if x>0: m.box(WM,x-.62,15.6,.75,x+.62,16.25,1.75); carved_figure(m,'moses' if x<12 else 'philip',x,16.25,1.25,2.75,WM,seed=int(x)) or statue(m,x,16.25,1.25,2.75,WM,int(x))      # fourth order, just begun: two large statues beside the small round window on the south
            else:
             with m.push(T(x,16.7,1.3)): m.lathe(WM,[(.5,-1.1),(.6,-.9),(.42,-.5),(.05,1.7),(.14,1.85),(0,2.1)],4 if not m.cine else 8,a0=pi/4,a1=2*pi+pi/4,smooth=False)
        # marble steps along the whole front (about 1415)
        for q in range(4): e=.42*(3-q); m.box(WM,-W-.5-e,q*.19,0,W+.5+e,(q+1)*.19,3.1+e,skip='kb',tint=.90-.02*(q%2))
        for x,w,h,kd in doors:
            with m.push(T(0,0,.28)): portal(m,x,.0,w,h,kind=kd)
            m.poly('interior',sbox(x-w/2-1.8,0,x+w/2+1.8,h+3.2),-.75)      # no sky through the joints of the porch
        for n,x in enumerate((-7.65,-5.10,5.10,7.65)):      # the evangelists, seated low beside the main door
            niche(m,x,2.45,zw,1.75,3.9); carved_figure(m,('ev_luke','ev_john','ev_matthew','ev_mark')[n],x,2.68,1.28,2.55,WM,seed=n) or statue(m,x,2.5,1.15,2.3,WM,20+n,seated=True)
        # second order (Poggi 1909, pp. LV-LVI): beside the main door Stephen, Lawrence, Victor and Barnabas in four large niches under a straight entablature, each with two angels; heights and sizes are estimates
        for n,(x,nm) in enumerate(((-7.65,'stephen'),(-5.10,'beardless'),(5.10,'matthew'),(7.65,'bearded'))):
            flat_niche(m,x,8.95,zw,1.45,2.55); carved_figure(m,nm,x,9.02,1.22,2.15,WM,seed=n+9,ry=.12*(-1)**n) or statue(m,x,9.02,1.15,2.1,WM,30+n)
            for s in(-1,1): carved_figure(m,'angel_pray' if n%2 else 'angel_scroll',x+s*.56,8.95+2.55*1.13,1.20,.70,WM,ry=-s*.35,mir=s>0,cut=1400) if m.near else None
        # each side door between two double niches under gables: four figures at the north door, the ones at the door towards the tower never got theirs
        for dx,full in((-14.2,True),(14.2,False)):
            for k,s in enumerate((-1,1)):
                for q in(-1,1):
                    x=dx+s*2.50+q*.44; niche(m,x,10.0,zw,.60,1.95,shelf=(q*s>0,s))
                    if full: nm=('james','john_old','philip','moses')[k*2+(q>0)]; carved_figure(m,nm,x,10.19,1.16,1.36,WM,seed=40+k*2+q,ry=-.1*q) or statue(m,x,10.15,1.12,1.36,WM,40+k*2+q)
        # Boniface VIII enthroned between two deacons, left of the main door, in the third order
        x,y=-6.4,13.0; m.box(WM,x-2.05,y-.35,zw,x+2.05,y,1.85); g=pointed(x,y,3.3,3.1,.8,10); m.extrude(WM,Polygon([(x-2.0,y),(x+2.0,y),(x+2.0,y+2.3),(x,y+4.6),(x-2.0,y+2.3)]).difference(g),zw,1.55,smooth=False); m.poly(GM,g,zw+.02)
        m.box(WM,x-.62,y,zw,x+.62,y+.55,1.55); m.box(WM,x-.55,y+.55,zw,x+.55,y+2.0,1.08); carved_figure(m,'boniface',x,y+.07,1.26,2.15,WM) or statue(m,x,y+.1,1.22,2.1,WM,83,seated=True)
        for s in(-1,1): carved_figure(m,'deacon',x+s*1.16,y+.07,1.25,1.62,WM,ry=-s*.5,mir=s>0) or statue(m,x+s*1.15,y,1.25,1.6,WM,85+s)
def flat_niche(m,x,y,z,w,h):
    """large niche between two columns under a straight entablature, two small angels stand on it"""
    with m.push(T(x,y,z)):
        m.box(WM,-w/2-.42,-.38,0,w/2+.42,0,.78); m.box(GM,-w/2-.43,-.24,0,w/2+.43,-.12,.79)
        for s in(-1,1): column(m,PM if s<0 else GM,s*(w/2+.18),.50,0,h*.86,.12,seg=10 if m.near else 5,cap='doric')
        m.box(WM,-w/2-.42,h*.86,0,w/2+.42,h*.97,.72); m.box(PM,-w/2-.43,h*.97,0,w/2+.43,h*1.03,.70); m.box(WM,-w/2-.52,h*1.03,0,w/2+.52,h*1.13,.84)
        g=rect(0,.05,w,h*.80); m.poly(GM,g,.02); m.extrude(WM,g.buffer(.10,join_style=2).difference(g),.0,.10,smooth=False)
def niche(m,x,y,z,w,h,shelf=None):
    """shelf: (outer one of a pair?, side) for the double niches beside a door, whose shelf ends at the gable"""
    d=.55; a_,b_=-w/2-.35,w/2+.35
    if shelf: o_,s_=shelf; a_,b_=sorted((s_*((-w/2-.14) if o_ else (-w/2-.18)),s_*((w/2+.20) if o_ else (w/2+.14))))
    with m.push(T(x,y,z)):
        for s in(-1,1):
            if m.near: column(m,PM,s*(w/2+.12),.42,0,h*.62,.1,seg=8,cap='doric')
            m.box(WM,s*(w/2+.12)-.14,h*.62,0,s*(w/2+.12)+.14,h*.68,.6)
        m.box(WM,a_,-.35,0,b_,0,.75); a=pointed(0,h*.1,w,h*.82,1,8)
        g=Polygon([(-w/2-.28,h*.68),(w/2+.28,h*.68),(0,h*1.38)]).difference(a); m.extrude(WM,g,.0,.6,smooth=False); m.poly(GM,a.intersection(sbox(-9,0,9,h*.68)),.02)
        with m.push(T(0,h*1.36,.35)): m.lathe(WM,[(.06,0),(.14,.18),(0,.42)],6)
def build_t(m):
    y0=DF; drum(m,y0,FT); T_,rt=dome(m); lantern(m,T_,rt)
def build(m):
    import tribune as TR
    y0=DF; body(m)
    for i in(0,2,4): TR.tribune(m,i)
    # Donatello's giant of brick and white-painted clay (Joshua, 1410) on the first buttress of the north tribune (Poggi 1909, pp. LXXV-LXXVII); nobody gives his height: 5 m is a guess
    with m.push(RY(pi)):
        p,q=np.array((10.5,33.6)),np.array((18.45,37.8)); d=(q-p)/np.hypot(*(q-p)); c=p+d*(np.hypot(*(q-p))-1.45)
        with m.push(T(c[0],TR.TE+2.3,c[1]),RY(.35)):
            m.box(WM,-.62,.0,-.62,.62,.75,.62); carved_figure(m,'bearded',0,1.0,0,5.0,'marble_white',tint=1.08) or statue(m,0,.75,0,5.0,WM,91)
    for i in(1,3,5,7):
        dead_tribune(m,i)
        # sacristy blocks in the diagonal corners, below the exedrae
        with m.push(RY(i*pi/4)):
            P=[(-10.6,28.1),(-3.6,35.1),(3.6,35.1),(10.6,28.1)]      # from the map: one face on the diagonal, two returns that run into the aisle and the tribune
            for j in range(3):
                a,b=np.array(P[j]),np.array(P[j+1])
                with m.push(wallframe(a,b,0)): TR.sacristy(m,np.hypot(*(b-a)))
            TR.gallery(m,P,TR.HW); m.poly('paving_flag',Polygon(P+[(4,20),(-4,20)]),TR.YG-1.2,plane='xz',tint=.7)
    # octagon body between the roofs and the drum: a frieze of dark lozenges under a broken cornice
    for i in range(8):
        a,b=side(i); L=np.hypot(*(b-a))
        with m.push(wallframe(a,b,0)):
            lo=TR.YG-1.6; q=[]; pw=1.05; yb=(lo+1.7,lo+4.5,y0-2.35)      # the walls of the octagon between roofs and drum: two rows of framed fields, piers with green panels, a red course
            if m.lod<1:
                for a_,b_ in zip(yb,yb[1:]): q+=TR.squares(pw+.2,L-pw-.2,a_+.12,b_-.22,9,.34,.20)
            put(m,WM,sbox(0,YC,L,y0-1.95),(),q); m.box(GM,0,lo+1.2,0,L,lo+1.55,.05,skip='kb'); m.box(PM,0,y0-2.3,0,L,y0-2.02,.05,skip='kb',tint=1.25)
            for x in(0,L-pw):
                m.box(WM,x,YC,0,x+pw,y0-1.95,.24,skip='kb')
                if m.near:
                    for a_,b_ in zip(yb,yb[1:]): m.box(GM,x+.2,a_+.12,.24,x+pw-.2,b_-.22,.255,skip='kb')
            f=sbox(0,y0-1.6,L,y0-.45); put(m,WM,f,(),TR.lozenges(.3,L-.3,y0-1.42,y0-.62,.72) if m.near else []); m.box(GM,0,y0-1.95,0,L,y0-1.6,.10,skip='kb'); m.box(GM,0,y0-.45,-.3,L,y0-.28,.12,skip='kb')
            import cupola; rng=np.random.default_rng(900+i); x=-.1
            while x<L+.1: x1=min(x+(rng.uniform(.6,1.5) if m.near else 99),L+.1); cupola.rough_block(m,'marble_aged',x+.004,y0-.30,-.5,x1-.004,y0+.04+rng.normal(0,.012),.52+rng.normal(0,.03),rng,.016,tint=rng.uniform(.45,.85),skip='k',drop=.05,top=.3); x=x1
    drum(m,y0,FT); T_,rt=dome(m); top=lantern(m,T_,rt); facade(m)
    m.info=dict(top=top,lantern_base=T_,drum0=y0)
if __name__=='__main__':
    m=Mesh(0); build(m); D=merged(m); print({k:len(v[4]) for k,v in D.items()},sum(len(v[4]) for v in D.values()),m.info)
