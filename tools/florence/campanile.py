"""Giotto's bell tower (Giotto, Andrea Pisano, Talenti, 1334-59): 14.45 m square over octagonal corner buttresses, five storeys, 84.7 m to the terrace parapet"""
from lib import *
import sculpt
from duomo import WM,GM,PM,statue,put,panels,twist,crocket,finial
import tribune as TR
S0=5.25; BR=1.75      # half distance to the buttress centres; buttress radius
H=[0,12.4,25.5,39.0,53.5,77.8]   # storey floors: two sculpted zones, two storeys of paired two-light windows, tall belfry
SIDE='SENW'      # wall i looks south, east, north, west
PP=(1.25,1.28,1.30)      # the pale pink of the broad courses
def bands(k):
    """courses that run round the whole tower, wall and corner piers alike: (foot, height, projection, stone); read from photographs of the lower half"""
    y=H[k]
    if k==0: return [(0,.45,.50,WM),(.45,.45,.34,WM),(.9,.45,.20,WM),(1.35,.40,.04,GM),(1.75,.12,.10,WM),(1.87,.23,.24,WM),(2.1,.27,.03,PM),(2.9,.35,.04,GM),(5.65,.33,.04,GM),(6.42,.26,.03,PM),(6.70,.25,.12,WM),(6.97,.43,.04,GM),(7.4,.12,.14,WM),(7.52,.20,.28,WM),(7.74,.28,.03,PM),(8.64,.32,.04,GM),(11.22,.26,.04,GM),(11.50,.22,.03,PM)]
    if k==1: return [(y+.20,.22,.20,WM),(y+.44,.18,.06,PM),(y+1.12,.30,.04,GM),(y+1.46,.16,.16,WM),(y+6.15,.32,.04,GM),(y+6.50,.16,.14,WM),(y+6.68,.24,.03,PM),(y+6.95,.28,.04,GM),(y+11.25,.34,.04,GM),(y+12.20,.30,.03,PM),(y+12.52,.12,.14,WM)]
    e=H[k+1]; return ([(y+.20,.20,.18,WM),(y+1.42,.28,.04,GM),(y+1.74,.14,.18,WM)] if k==4 else [(y+.20,.20,.18,WM),(y+1.42,.28,.04,GM),(y+1.74,.14,.18,WM),(e-1.60,.28,.04,GM),(e-.66,.28,.03,PM)])
MOS={0:((2.40,2.86),(6.0,6.40),(8.05,8.62),(11.74,12.10)),1:((.66,1.08),(11.62,12.16)),2:(),3:(),4:()}
def mosaic(x0,x1,y0,y1):
    """narrow course of inlaid stone: lozenges and triangles in green and pink"""
    n=max(1,int(round((x1-x0)/(y1-y0)/.9))); p=(x1-x0)/n; o=[]; ym=(y0+y1)/2; h=(y1-y0)/2
    for q in range(n): xc=x0+(q+.5)*p; o.append((GM if q%2 else PM,Polygon([(xc-p*.42,ym),(xc,ym-h*.9),(xc+p*.42,ym),(xc,ym+h*.9)]),0))
    return o
def hexa_(x,y,r,n=6,a=pi/6): return Polygon([(x+r*np.cos(2*pi*i/n+a),y+r*np.sin(2*pi*i/n+a)) for i in range(n)])
def relief(m,x,y,z,r,hexa=True,seed=0,name='adam'):
    """small relief panel: hexagon (lower row) or lozenge (upper row), framed, with carved figures"""
    g=hexa_(x,y,r) if hexa else hexa_(x,y,r,4,0); m.extrude(WM,g.buffer(.08,join_style=2).difference(g),z,z+.07,smooth=False)
    if not hexa: m.poly('majolica',g,z+.005,tint=(.11,.20,.44))      # the blue glazed ground behind the white figures
    if m.near:
        if hexa: sculpt.carve(m,WM,g,z-.02,.17,sculpt.scene(name,seed),2.35,y-r*.80,N=66 if m.cine else 24)
        else: sculpt.carved(m,x,y-r*.66,z+.03,r*1.62,'marble_white',cell=.034 if m.cine else .075,L=str(np.random.default_rng(seed).choice(['hold','raise','point'])),R='hold',pose='sit',dress='mantle',hair=('veil','long','cap')[seed%3],seed=seed)
def shield(m,x,y,z,k):
    """white shield in a lozenge: red cross of the people, red lily of the town"""
    g=Polygon([(x-.26,y+.30),(x+.26,y+.30),(x+.25,y-.02),(x,y-.36),(x-.25,y-.02)]); m.extrude(WM,g,z,z+.05,smooth=False); R_=(1.0,.30,.24)
    if k%2: [m.poly('majolica',q.intersection(g),z+.056,tint=(.62,.07,.05)) for q in(sbox(x-.05,y-.4,x+.05,y+.3),sbox(x-.3,y+.03,x+.3,y+.13))]
    else: [m.poly('majolica',q,z+.056,tint=(.62,.07,.05)) for q in(foil(x,y+.02,.17,3,pi/2,4),sbox(x-.03,y-.22,x+.03,y+.05))]
def cells(x0,x1,y0,y1,n,w=.84,fr=.09,lean=None,mid=PM):
    """green ground with n white-framed panels, each with a coloured field"""
    o=[]; c=(x1-x0)/n
    for q in range(n):
        g=sbox(x0+(q+.5-w/2)*c,y0+.06,x0+(q+.5+w/2)*c,y1-.06); f=g.buffer(-fr-.05,join_style=2); o+=[(GM,sbox(x0+q*c,y0,x0+(q+1)*c,y1).difference(g),0),(mid,f,0)]
    return o
def tracery(m,x,y,w,h,k,lights,depth):
    """open work of a window (photographs 006084, 006099): round slender posts with capitals, cusped lights, above them linked arches with several small holes. Gives back the opening like lib.bifora"""
    if not m.near: return bifora(m,x,y,w,h,WM,depth=depth,lights=lights,k=k,plate=.22,frame=(WM,.16,.1))
    big=pointed(x,y,w,h,k,12); rise=np.sqrt((k*w)**2-(k*w-w/2)**2); ys=y+h-rise; lw=w/lights; pr=.118 if lights>2 else .078; ww=lw-1.9*pr; yc=ys-(.35 if lights>2 else .10); zc=-depth*.55; th=.20; hol=[]; n_=10 if m.cine else 5; C=[x-w/2+lw*(i+.5) for i in range(lights)]
    for cx in C:      # cusped head
        q=pointed(cx,y,ww,yc-y+ww*.866,1.,n_); yh=yc+ww*.06; cu=unary_union([circle(cx+s*ww*.53,yh+ww*.16,ww*.17,16 if m.cine else 9) for s in(-1,1)]+[circle(cx+s*ww*.34,yh+ww*.52,ww*.10,12 if m.cine else 7) for s in(-1,1)]); q=q.difference(cu); q=max(q.geoms,key=lambda t:t.area) if hasattr(q,'geoms') else q; hol.append(q)
    if lights>2: fo=[(x+s*lw*.5,ys+.80,.17,4) for s in(-1,1)]+[(x+s*lw*1.16,ys+.92,.13,3) for s in(-1,1)]+[(x+d*lw,ys+1.42,.17,4) for d in(-.62,0,.62)]+[(x+s*lw*.30,ys+1.98,.15,4) for s in(-1,1)]+[(x,ys+2.48,.15,3)]
    else: cy=ys+.60*ww+.44; fo=[(x+.185*np.cos(a),cy+.185*np.sin(a),.078,0) for a in np.linspace(0,2*pi,6,endpoint=False)+pi/2]+[(x,cy,.072,0)]
    hol+=[foil(a,b,r,f,pi/4 if f==4 else pi/2,7 if m.cine else 4) if f else circle(a,b,r,14 if m.cine else 8) for a,b,r,f in fo]; U=unary_union(hol); up=big.intersection(sbox(x-w,yc,x+w,y+h+1)); pl=up.difference(U); m.extrude(WM,pl,zc-th,zc,back=True)
    for g in hol[lights:]: m.extrude(WM,g.buffer(.035).difference(g).intersection(pl.buffer(.001)),zc-.01,zc+.035)
    for g in hol[:lights]: m.extrude(WM,g.buffer(.045).difference(g).intersection(pl.buffer(.001)),zc-.01,zc+.055)
    arcs=[(x,2*lights*lw*.5-.02,rise/w*2)] if lights<3 else [(x+s*lw*.5,2*lw,1.30) for s in(-1,1)]      # the linked arches stand out as ribs
    if lights>2:
        for a,W_,_ in arcs: g=pointed(a,yc-.02,W_-.10,W_*.60,.60,16); m.extrude(WM,g.buffer(.06).difference(g.buffer(-.04)).intersection(pl.buffer(.001)),zc-.01,zc+.075)
    m.extrude(WM,up.difference(up.buffer(-.07)).intersection(pl.buffer(.001)),zc-.01,zc+.09)
    for i in range(lights+1): X=x-w/2+lw*i+(.72*pr if i==0 else -.72*pr if i==lights else 0); column(m,WM,X,zc-th/2,y,yc+.01,pr*(1 if 0<i<lights else .8),seg=14 if m.cine else 8,cap='corinthian')
    return dict(g=big,depth=depth,back='interior',frame=(WM,.16,.1),gz=zc,glaze='stained')
def aed_window(m,W,x,y,w,h,lights,gab):
    k=1.0 if lights<3 else .8; rise=np.sqrt((k*w)**2-(k*w-w/2)**2); a=w/2+(.40 if lights<3 else .52); o=tracery(m,x,y,w,h,k,lights,1.05)
    if m.near:
        for s in(-1,1):
            for q,(dx,mt) in enumerate(((.17,WM),(.33,WM))): twist(m,mt,x+s*(w/2+dx),.20-.10*q,y+.15,y+h-rise,.085)
            m.box(WM,x+s*(a+.05)-.08,y-.3,0,x+s*(a+.05)+.08,y+h-rise+.5,.26,skip='kb')
            with m.push(T(x+s*(a+.05),y+h-rise+.5,.13)): m.lathe(WM,[(.17,0),(.2,.1),(.1,.2),(.02,1.1),(.08,1.18),(0,1.35)],4,a0=pi/4,a1=2*pi+pi/4,smooth=False)
        yb=y+h-rise+.30; top=y+h+gab; op=pointed(x,y,w+.34,h+.17,k,8); gb=Polygon([(x-a,yb),(x+a,yb),(x,top)]).difference(op); m.poly(WM,gb,.04); m.extrude(WM,Polygon([(x-a,yb),(x,top),(x+a,yb),(x+a-.18,yb),(x,top-.36),(x-a+.18,yb)]),0,.24,smooth=False)
        cy=y+h+gab*.33; rr=min(.34,gab*.14); m.extrude(WM,circle(x,cy,rr,16).difference(foil(x,cy,rr*.74,4,0,5)),.04,.12); m.poly(PM,foil(x,cy,rr*.74,4,0,5),.05)
        n=max(6,int(gab*2.6))
        for s in(-1,1):
            for i in range(n):
                t=(i+.6)/(n+.4)
                crocket(m,WM,x+s*a*(1-t),yb+(top-yb)*t,.12,.27,-s*.9,s*pi/2,seed=i)
        finial(m,WM,x,top-.05,.12,.80)
        m.box(WM,x-w/2-.5,y-.28,0,x+w/2+.5,y-.14,.34,skip='k'); m.box(GM,x-w/2-.44,y-.42,0,x+w/2+.44,y-.28,.16,skip='k'); m.box(WM,x-w/2-.44,y-.14,0,x+w/2+.44,y,.24)
        nb=max(2,int(round(w/.62))); p=w/nb; f=sbox(x-w/2,y,x+w/2,y+.95).difference(unary_union([foil(x-w/2+(q+.5)*p,y+.46,min(.27,p*.42),4,pi/4,5) for q in range(nb)])); m.extrude(WM,f,-.42,-.28,back=True,smooth=False); m.box(WM,x-w/2,y+.95,-.48,x+w/2,y+1.06,-.22)
    return o
def side_field(x0,x1,y0,y1):
    """narrow upright field beside a window: small square with a rose, tall pink field in a white frame, square again"""
    w=x1-x0; o=[(GM,sbox(x0,y0,x1,y1).difference(unary_union([sbox(x0+.10,y0+.12,x1-.10,y0+.12+w-.2),sbox(x0+.10,y0+w+.10,x1-.10,y1-w-.10),sbox(x0+.10,y1-w+.08,x1-.10,y1-.12)])),0)]
    for yc in(y0+.12+(w-.2)/2,y1-w/2-.02): o.append((PM,foil((x0+x1)/2,yc,w*.20,4,0,4),0))
    return o+[(PM,pointed((x0+x1)/2,y0+w+.24,w-.44,y1-y0-2*w-.50,1.,5),0)]
def face(m,i):
    """one side, drawn between the buttresses: x -hw..hw at z = front"""
    hw=S0-BR*.55; W=2*hw; n=7; cw=W/n
    def zone(y0,y1,ops=(),inl=()): put(m,WM,sbox(-hw,y0,hw,y1),ops,inl); m.extrude
    def run(k,gaps=()):
        for r in bands(k): TR.gapped(m,-hw,hw,[r],gaps if r[0]<9 and k==0 else ())
    mos=lambda k: [t for a,b in MOS[k] for t in mosaic(-hw+.02,hw-.02,(0 if k==0 else H[k])+a,(0 if k==0 else H[k])+b)] if m.lod<1 else []
    # 1 base: seven hexagons with the works of man, seven lozenges with planets, virtues, arts and sacraments above them
    door=[dict(g=rect(0,.9,1.35,3.0),depth=.6,back='wood_dark',frame=(WM,.25,.18),leaves=True)] if i==1 else []
    inl=cells(-hw,hw,3.25,5.65,n)+cells(-hw,hw,8.96,11.22,n)+mos(0) if m.lod<1 else []
    zone(0,H[1],door,inl); run(0,[(-.95,.95,-1,4.3)] if i==1 else ())
    if m.lod<1:
        for q in range(7):
            x=-hw+(q+.5)*cw; k=SIDE[i]; o=(0,1,3,5,6) if k=='E' else range(7)      # five hexagons on the east side, one of them over the door
            if q in o and not(k=='E' and q==3): relief(m,x,4.52 if not(k=='E' and q==3) else 4.85,.0,.43,True,q+i*10,sculpt.HEX[k][list(o).index(q)])
            relief(m,x,10.1,.0,.50,False,q+i*10+50)
    if i==1 and m.near:      # three small figures over the door, ordered in 1431 (Poggi 1909, doc. 307)
        m.box(WM,-.95,4.02,0,.95,4.14,.42)
        for q,x in enumerate((-.52,0,.52)): sculpt.carved(m,x,4.14,.22,.78 if q!=1 else .9,WM,cell=.026 if m.cine else .06,dress='mantle' if q==1 else 'robe',hair='veil' if q==1 else 'long',L='hold' if q==1 else 'pray',R='rest' if q==1 else 'pray',seed=60+q)
    # 2 four prophets or sibyls in green fields, blind niches over them, strips of pierced marble in the middle
    y0=H[1]; xs=(-3.42,-.97,.97,3.42); scr=[]; inl=mos(1)
    for a,b in((y0+1.72,y0+6.10),(y0+7.28,y0+11.20)):
        if m.lod<1:
            for x in xs: inl.append((GM,sbox(x-.74,a,x+.74,b).difference(sbox(x-.49,a+.20,x+.49,b-.22)),0))
            inl.append((GM,sbox(-.24,a,.24,b).difference(sbox(-.215,a+.10,.215,b-.12)),0))
        scr.append((a+.15,b-.17))
    zone(H[1],H[2],[],inl); run(1)
    for a,b in scr:
        if not m.near: m.box('interior',-.16,a,0,.16,b,.01,skip='kb'); continue
        g=sbox(-.21,a,.21,b); nq=int((b-a)/.36); p=(b-a)/nq; m.extrude(WM,g.difference(unary_union([foil(sx*.105,a+(q+.5)*p+(sx>0)*0,.092,4,0,4) for q in range(nq) for sx in(-1,1)])),.0,.06,smooth=False); m.poly('interior',g,.012)
    if m.near:
        for x in(-2.20,2.20): m.box(WM,x-.46,y0+1.66,0,x+.46,y0+6.12,.20,skip='kb'); m.box(WM,x-.46,y0+7.25,0,x+.46,y0+11.22,.20,skip='kb')
    for q,x in enumerate(xs):
        for y,h,f_ in((y0+2.15,3.55,True),(y0+7.72,3.0,False)):
            g=pointed(x,y,.76,h,1.0,6)
            if m.near:
                m.extrude(PM,g.buffer(.09,join_style=2).difference(g).intersection(sbox(-99,y,99,99)),0,.05); m.poly(GM if f_ else WM,g,.012,tint=None if f_ else .95); m.extrude(WM,pointed(x,y,.60,h-.14,1.,6).buffer(0),.012,.03) if not f_ else None
                if f_:
                    d=g.buffer(-.0); m.box(WM,x-.46,y-.20,0,x+.46,y+.02,.52); [column(m,WM,x+s*.43,.14,y+.02,y+h*.72,.055,seg=8,cap='doric') for s in(-1,1)]; m.extrude(WM,pointed(x,y+h*.70,1.0,h*.36,1.,6).difference(pointed(x,y+h*.70-.1,.76,h*.30,1.,6)).intersection(sbox(-99,y+h*.72,99,99)),0,.26)
                    nm={'W':('baptist_young','zuccone','jeremiah','obadiah'),'E':('beardless','bearded','abraham','thinker'),'S':('moses','king','bearded','luke'),'N':('sibyl','king','king','sibyl')}[SIDE[i]][q]; ry={'S':.10,'N':-.12}.get(SIDE[i],0)*(1 if q%2 else -1)
                    carved_figure(m,nm,x,y+.08,.29,1.92+.06*(q%2),'marble_aged',seed=i*4+q,ry=ry,mir=SIDE[i]=='N' and q==2) or statue(m,x,y,.27,2.0,'marble_aged',i*4+q,ry=ry)
            elif f_: m.box(WM,x-.25,y,0,x+.25,y+2.0,.34); m.poly(GM,g,.012)
    # 3, 4 paired two-light windows
    for z in(2,3):
        y0,y1=H[z],H[z+1]; ops=[]; yt=y1-1.62
        for x in(-1.72,1.72): ops.append({**aed_window(m,W,x,y0+2.95,1.72,6.3,2,2.55),'back':'interior'})
        inl=[]
        if m.lod<1:
            inl+=[t for q in range(10) for c in [(-hw+(q+.5)*W/10)] for t in((GM,sbox(c-.37,y0+.46,c+.37,y0+1.36).difference(sbox(c-.24,y0+.60,c+.24,y0+1.22)),0),(PM,foil(c,y0+.91,.15,6,0,3),0))]
            inl+=side_field(-hw+.08,-3.30,y0+2.02,yt)+side_field(3.30,hw-.08,y0+2.02,yt)
            G=sbox(-3.24,y0+2.02,3.24,yt); cut=unary_union([sbox(x-1.30,y0+2.45,x+1.30,y0+8.2) for x in(-1.72,1.72)]+[Polygon([(x-1.30,y0+8.1),(x+1.30,y0+8.1),(x,y1-1.35)]) for x in(-1.72,1.72)]); tri_=[Polygon([(a,yt-.28),(b,yt-.28),((a+b)/2,yt-2.1)]) for a,b in((-.95,.95),(-3.10,-2.42),(2.42,3.10))]
            inl+=[(GM,h,0) for z_ in [G.difference(cut).difference(unary_union(tri_).buffer(.10,join_style=2))] for h in getattr(z_,'geoms',[z_]) if h.area>.02]+[(PM,t,0) for t in tri_]
            inl+=mosaic(-hw+.05,hw-.05,y1-1.24,y1-.72)
        put2(m,sbox(-hw,y0,hw,y1),ops,inl); run(z)
    # 5 belfry, one great three-light window
    y0,y1=H[4],H[5]; ops=[{**aed_window(m,W,0,y0+3.9,4.3,14.2,3,3.9),'back':None}]; inl=[]
    m.poly('stone_rubble',sbox(-5.3,y0+1.5,5.3,y1-1.2).difference(ops[0]['g']),-1.05,tint=(.9,.86,.8),flip=True)      # the bell room is open: one sees its walls, the bells and the sky beyond
    yt=y1-1.62
    if m.lod<1:
        inl+=[t for q in range(10) for c in [(-hw+(q+.5)*W/10)] for t in((GM,sbox(c-.37,y0+.46,c+.37,y0+1.36).difference(sbox(c-.24,y0+.60,c+.24,y0+1.22)),0),(PM,foil(c,y0+.91,.15,6,0,3),0))]
        for a,b in((-hw+.08,-3.38),(3.38,hw-.08)): ym=(y0+2.0+yt)/2; inl+=side_field(a,b,y0+2.02,ym-.1)+side_field(a,b,ym+.1,yt)
        G=sbox(-3.32,y0+2.02,3.32,yt); cut=unary_union([sbox(-2.78,y0+3.3,2.78,y0+15.6),Polygon([(-2.78,y0+15.5),(2.78,y0+15.5),(0,y1-.9)])]); tri_=[Polygon([(s*3.05,yt-.35),(s*1.0,yt-.35),(s*3.05,yt-4.0)]) for s in(-1,1)]
        inl+=[(GM,h,0) for z_ in [G.difference(cut).difference(unary_union(tri_).buffer(.14,join_style=2))] for h in getattr(z_,'geoms',[z_]) if h.area>.02]+[(PM,t,0) for t in tri_]+mosaic(-hw+.05,hw-.05,y1-1.24,y1-.72)
    put2(m,sbox(-hw,y0,hw,y1),ops,inl); run(4)
def put2(m,o,ops,inl):
    """as put(), but the fields may stand close round the window"""
    U=unary_union([q['g'] for q in ops]).buffer(.18); put(m,WM,o.difference(unary_union([q['g'] for q in ops])),(),[(a,h,c) for a,g,c in inl for d in [g.difference(U) if g.intersects(U) else g] for h in getattr(d,'geoms',[d]) if h.geom_type=='Polygon' and h.area>.01]); wall(m,WM,Polygon(),[dict(q) for q in ops])
def bells(m):
    """bell room: floor, vault, a frame of oak beams and three bells that hang still; their number and sizes are estimates"""
    y=H[4]+1.5; q=Polygon([(-5.3,-5.3),(5.3,-5.3),(5.3,5.3),(-5.3,5.3)]); m.poly('paving_brick',q,y,plane='xz',tint=.7); m.poly('stone_rubble',q,H[5]-1.2,plane='xz',flip=True,tint=.7)
    if not m.near: m.lathe('bronze_verdigris',[(.95,y+5.2),(.62,y+6.1),(.0,y+6.9)],8); return
    for z in(-1.5,1.5): m.box('wood_grey',-5.3,y+8.0,z-.17,5.3,y+8.36,z+.17); [m.box('wood_grey',s*3.4-.16,y,z-.16,s*3.4+.16,y+8.0,z+.16) for s in(-1,1)]; [m.tube('wood_grey',[(s*3.3,y+5.6,z),(s*1.6,y+8.0,z)],.11,6) for s in(-1,1)]
    for x,r in((-2.0,.62),(.1,.86),(2.1,.50)):
        m.box('wood_grey',x-.14,y+7.62,-1.6,x+.14,y+8.0,1.6); b=y+7.5-r*2.0; n=28 if m.cine else 14
        with m.push(T(x,b,0)):
            m.lathe('bronze_verdigris',[(r*.90,.0),(r,.02),(r*.97,r*.14),(r*.80,r*.42),(r*.66,r*.85),(r*.58,r*1.25),(r*.50,r*1.52),(r*.30,r*1.66),(0,r*1.72)],n); m.lathe('bronze_verdigris',[(0,r*1.45),(r*.5,r*1.2),(r*.72,r*.42),(r*.90,.0)],n,tint=.5)
            for s in(-1,1): m.tube('iron',[(s*r*.16,r*1.66,0),(s*r*.16,r*2.05,0)],.035,6)
            m.tube('iron',[(0,r*1.4,0),(0,-.10,0)],.03,6); m.lathe('iron',[(0,-.22),(.10,-.12),(.07,.02),(0,.06)],8)
BS=tuple(H[4]+q for q in(1.50,8.05,12.75,16.95,20.75))      # strings round the buttresses of the belfry, heights from photograph 006099, +-1 m
def crown(m):
    """head of the tower after photograph 006099: it follows wall and corner buttresses in and out. Patterned band, tall stepped brackets with small pointed arches, pink course, white squares with dark stars, pierced parapet"""
    c=S0; fz=S0+BR*.62; v=BR*np.sin(pi/8); w=BR*np.cos(pi/8); j=c+w-fz; C=[(c-v-j,fz),(c-v,c+w),(c+v,c+w),(c+w,c+v),(c+w,c-v),(fz,c-v-j)]; P=[]
    for _ in range(4): P+=C; C=[(z,-x) for x,z in C]
    P=np.array(P); n=len(P); d=np.roll(P,-1,0)-P; d/=np.linalg.norm(d,axis=1)[:,None]; N=np.c_[-d[:,1],d[:,0]]; mi=(N+np.roll(N,1,0))/(1+(N*np.roll(N,1,0)).sum(1))[:,None]; off=lambda o:[tuple(q) for q in P+mi*o]
    o=1.15; Q=np.array(off(o)); yf=H[5]-.25; ring=lambda mt,a,b,o_,tint=None,**k: m.prism(mt,off(o_),yf+a,yf+b,tint=tint,**k); rng=np.random.default_rng(1359)
    ring(WM,-.16,.0,.16,bottom=True); ring(WM,-1.24,-1.10,.10,bottom=True); ring(GM,-.20,-.16,.06); ring(GM,-1.10,-1.04,.03)
    for k in range(n):
        a,b=P[k],P[(k+1)%n]; L=np.hypot(*(b-a)); A,B=Q[k],Q[(k+1)%n]; LQ=np.hypot(*(B-A)); nb=max(1,int(round(LQ/.60)))
        if m.near:      # patterned band that runs round wall and buttresses
            with m.push(wallframe(a,b,yf)):
                g=sbox(0,-1.04,L,-.20); m.poly(GM,g,.010); q=max(1,int(round(L/.46))); p=L/q
                for i in range(q):
                    x=(i+.5)*p; D=Polygon([(x-p*.47,-.62),(x,-1.01),(x+p*.47,-.62),(x,-.23)]); m.extrude(WM,D.difference(D.buffer(-.065,join_style=2)),.008,.03,smooth=False); m.poly(WM,D.buffer(-.13,join_style=2),.014); m.poly(PM,foil(x,-.62,.055,4,0,3),.02)
                    for s in(0,1): X=(i+s)*p; m.poly(WM,Polygon([(X-p*.20,-.235),(X+p*.20,-.235),(X,-.40)]).intersection(g),.014); m.poly(WM,Polygon([(X-p*.20,-1.005),(X,-.84),(X+p*.20,-1.005)]).intersection(g),.014)
        for i in range(nb):      # brackets, each of six projecting stones
            p0=a+(b-a)*i/nb; q0=A+(B-A)*i/nb; u=q0-p0; l=np.hypot(*u); u/=l; t=np.array([-u[1],u[0]])*.085; st=6 if m.near else 2
            for s in range(st):
                f=(s+1)/st*.97; ya,yb=yf+1.36*s/st,yf+1.36*(s+1)/st
                for h0,h1,e,g_ in(((ya,yb-.055,0,-.05),(yb-.055,yb,.022,.0)) if m.near else((ya,yb,0,0),)):
                    w_=t*(1+e/.085); x0=p0-u*.06; x1=p0+u*(l*f+g_); pl=[tuple(x0-w_),tuple(x1-w_),tuple(x1+w_),tuple(x0+w_)]; pl=pl if area2(pl)<0 else pl[::-1]; m.prism(WM,pl,h0,h1,bottom=True,tint=rng.uniform(.9,1.06) if m.near else None)
        with m.push(wallframe(A,B,yf)):
            p=LQ/nb; f=sbox(0,1.34,LQ,1.98)
            if m.near:
                hw=(p-.17)/2; H_=[]
                for i in range(nb):
                    x=(i+.5)*p; H_.append(unary_union([pointed(x,1.33,hw*1.28,.50,1.,6),circle(x-hw*.55,1.45,hw*.43,10),circle(x+hw*.55,1.45,hw*.43,10),sbox(x-hw*.96,1.33,x+hw*.96,1.44)]))
                f=f.difference(unary_union(H_)); m.extrude(WM,f,-.13,0,back=True,smooth=False); [m.extrude(WM,q.buffer(.022).difference(q).intersection(sbox(0,1.34,LQ,1.98)),0,.018) for q in H_] if m.cine else None
            else: m.poly(WM,f,0)
            if m.near:      # white squares with dark stars
                q=max(1,int(round(LQ/.74))); p=LQ/q; m.poly(GM,sbox(0,2.60,LQ,3.44),.004)
                for i in range(q):
                    x=(i+.5)*p; r=min(p/2-.035,.38); m.extrude(WM,sbox(x-r,3.02-.385,x+r,3.02+.385),.004,.03,smooth=False); cc=circle(x,3.02,r*.74,24 if m.cine else 12); m.extrude(WM,cc.difference(cc.buffer(-.045)),.03,.05); star=Polygon([(x+(r*.56 if e%2==0 else r*.24)*np.sin(e*pi/8),3.02+(r*.56 if e%2==0 else r*.24)*np.cos(e*pi/8)) for e in range(16)]); m.poly(GM,star,.034); m.poly(WM,circle(x,3.02,r*.10,8),.038)
                    for sx in(-1,1):
                        for sy in(-1,1): m.poly(GM,Polygon([(x+sx*(r-.04),3.02+sy*.345),(x+sx*(r-.14),3.02+sy*.345),(x+sx*(r-.04),3.02+sy*.245)]) if sx*sy<0 else Polygon([(x+sx*(r-.04),3.02+sy*.345),(x+sx*(r-.04),3.02+sy*.245),(x+sx*(r-.14),3.02+sy*.345)]),.034)
            f=sbox(0,3.66,LQ,4.84); q=max(1,int(round(LQ/.78))); p=LQ/q
            if m.near: H_=[foil((i+.5)*p,4.27,min(.29,p*.38),(4,6)[(i+k)%2],pi/4,7 if m.cine else 4) for i in range(q)]; m.extrude(WM,f.difference(unary_union(H_)),-.20,0,back=True,smooth=False); [m.extrude(WM,h_.buffer(.03).difference(h_),0,.022) for h_ in H_] if m.cine else None
            else: m.box(WM,0,3.66,-.2,LQ,4.84,0)
    ring(WM,0,1.9,.0,.8,top=False)      # the wall behind the brackets
    m.prism(WM,off(o-.07),yf+1.86,yf+1.98,bottom=True,top=False); ring('pink' if 0 else PM,1.98,2.42,o+.012,PP,bottom=True); ring(WM,2.42,2.50,o+.07,bottom=True); ring(WM,2.50,2.60,o+.13,bottom=True); ring(WM,2.60,3.44,o,top=False); ring(WM,3.44,3.56,o+.10,bottom=True); ring(WM,3.56,3.66,o+.17,bottom=True,topmat='paving_flag')
    a=P+mi*(o-.27); b=P+mi*(o+.09); 
    for k in range(n): k2=(k+1)%n; q=[tuple(b[k]),tuple(b[k2]),tuple(a[k2]),tuple(a[k])]; q=q if area2(q)<0 else q[::-1]; m.prism(WM,q,yf+4.84,yf+5.05,bottom=True)
def build(m): m.glass=False; build_(m); bells(m); m.glass=True      # open belfry
def build_(m):
    fz=S0+BR*.62      # front plane of the walls
    cor=lambda m,p,cl: [m.sweep(WM,[(0,0),(o*.5,h*.15),(o,h*.5),(o,h*.85),(0,h)] if m.near else [(0,0),(o,h*.5),(0,h)],[(a,y-.30,b_) for a,b_ in p],cl) for y in H[1:5] for h,o in ((.56,.40),)]
    for i in range(4):
        with m.push(RY(i*pi/2),T(0,0,fz)):
            face(m,i); hw=S0-BR*.5; cor(m,[(-hw,0),(hw,0)],False)
            if m.near:
                for y in H[1:5]:
                    for q in np.arange(-hw+.1,hw,.26): m.box(WM,q,y-.46,0,q+.13,y-.30,.16,skip='k',tint=.85)
    # octagonal corner piers: the same courses, white framed fields with narrow pink strips, shields and lozenges at the foot
    oc=lambda cx,cz,r:[(cx+r*np.sin(pi/8+k*pi/4),cz+r*np.cos(pi/8+k*pi/4)) for k in range(8)]
    for sx in(-1,1):
        for sz in(-1,1):
            c=(sx*S0,sz*S0); p=oc(*c,BR); m.prism(WM,p,0,H[5],top=False); cor(m,p,True)
            for z in range(5):
                for y,h,o,mt in bands(z):
                    if m.near or o>.1 or h>.25: r=(BR+o/np.cos(pi/8)); m.prism(mt,oc(*c,r),y,y+h,bottom=o>.15 and m.near,tint=PP if mt==PM else None)
            for y in BS[1:]:
                for dy,h,o,mt in((0,.24,.05,GM),(.24,.13,.17,WM),(.37,.07,.10,WM)): m.prism(mt,oc(*c,BR+o/np.cos(pi/8)),y+dy,y+dy+h,bottom=o>.1 and m.near)
            if not m.near: continue
            for k in range(8):
                a,b=np.array(p[k]),np.array(p[(k+1)%8]); mid=(a+b)/2-c
                if mid[0]*sx<-.6 and mid[1]*sz<-.6: continue
                L=np.hypot(*(b-a)); f=lambda mt,g,z=.004,t=None: m.poly(mt,g,z,t)
                with m.push(wallframe(a,b,0)):
                    for z in range(2):
                        for q,r in MOS[z]: [f(mt,g) for mt,g,_ in mosaic(.04,L-.04,(H[1] if z else 0)+q,(H[1] if z else 0)+r)]
                    for j,(y0,y1) in enumerate(((3.25,5.65),(8.96,11.22)) if min(mid[0]*sx,mid[1]*sz)>-.3 else ()):      # not on the two faces that run into the wall: they would cover the reliefs there
                        g=sbox(.18,y0+.08,L-.18,y1-.08); f(GM,sbox(.06,y0,L-.06,y1).difference(g)); ym=(y0+y1)/2; f(PM,g.buffer(-.12,join_style=2)); q=hexa_(L/2,ym,.44) if (k+j)%2 else hexa_(L/2,ym,.54,4,0); m.extrude(WM,q.buffer(.06,join_style=2).difference(q),0,.05,smooth=False); f(GM if (k+j)%2 else WM,q,.01)
                        if (k+j)%2==0: shield(m,L/2,ym,.012,k//2+j)
                    strip_=lambda y0,y1: [f(GM,g.difference(g.buffer(-.07,join_style=2))) or f(PM,g.buffer(-.18,join_style=2),.005,PP) for g in [sbox(L/2-.34,y0,L/2+.34,y1)]]
                    y0=H[1]; strip_(y0+1.80,y0+6.02); strip_(y0+7.36,y0+11.12)
                    for u,v in zip(BS,BS[1:]+(H[5]-1.40,)):      # belfry: a string at every stage, two upright pink strips to a face
                        g=sbox(.10,u+.52,L-.10,v-.10); m.extrude(WM,g.difference(g.buffer(-.07,join_style=2)),0,.022,smooth=False); [f(PM,sbox(q-.085,u+.72,q+.085,v-.30),.006,PP) for q in(L*.33,L*.67)]
                    for z in(2,3):
                        y0,y1=H[z],H[z+1]; f(PM,sbox(L/2-.16,y0+.50,L/2+.16,y0+1.32),.005,PP); ys=(y0+2.05,y0+3.5,y1-3.9,y1-1.75) if z<4 else (y0+2.05,y0+3.5,(y0+y1)/2,y1-3.9,y1-1.75)
                        for q,(u,v) in enumerate(zip(ys,ys[1:])):
                            if q in(0,len(ys)-2): f(PM,sbox(L/2-.17,u+.12,L/2+.17,v-.12),.005,PP)
                            else: g=sbox(.16,u+.05,L-.16,v-.05); f(GM,g.difference(g.buffer(-.045,join_style=2)),.004)
    crown(m); y=H[5]+2.75; hiprect(m,-S0-.4,S0+.4,-S0-.4,S0+.4,y+.75,2.3,.02,'roof_embrice')
    m.prism(WM,[(-S0-.4,S0+.4),(S0+.4,S0+.4),(S0+.4,-S0-.4),(-S0-.4,-S0-.4)],y+.5,y+.8,top=False)
    with m.push(T(0,y+3.0,0)): m.lathe('iron',[(.05,0),(.05,2.0),(0,2.1)],6)      # Talenti's spire was never built; a short iron pole
if __name__=='__main__':
    m=Mesh(0); build(m); D=merged(m); print(sum(len(v[4]) for v in D.values()),max(v[0][:,1].max() for v in D.values()))
