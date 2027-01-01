"""Where the people, stalls, cloth, carts, boats and birds stand on 14 April 1505. Positions are chosen by rule and checked against the plan's footprints and mine.
writes data/florence/landmarks/life.json: {kind: [[x, z, rot, scale, r, g, b, y?], ...]}  y present = height above the river pool (41.8) or absolute when 'abs'"""
import pickle,json,numpy as np,shapely,sys,os
from shapely.geometry import *
from shapely.ops import unary_union
sys.path.insert(0,'/home/user/data/florence')
from hgt import H
OUT='/home/user/leonardo-flight/data/florence/landmarks/'
P=pickle.load(open('/home/user/data/geo/work/florence_plan.pkl','rb')); MAN=json.load(open(OUT+'index.json'))
rep={r for e in MAN.values() for r in e['replaces']}
solid=[p['g'] for p in P['plots'] if p.get('id') not in rep]
ov=lambda e,pts: Polygon([(x,-n) for x,n in pts])
import registry
mine=[ov(0,[(-40,20),(105,30),(165,0),(100,-45),(-40,-22)]),box(-33,20,-16,36),box(-72.5,30.5,-53.1,43.6),box(-14.2,55,21.2,68.5),box(26,56.2,61.8,70.2),Polygon([(137.8,-13.5),(145.4,14.3),(157,11.5),(150,-16.5)]),Point(-71.5,-31).buffer(1.6),Point(-76.3,-5.3).buffer(17),Polygon([(-24,392),(-30,445),(60,470),(66,405)]),box(-58,418,-32,452),
  Polygon([(500,465),(512,520),(620,590),(660,520),(560,460)]),Polygon([(-556,-123),(-516,-123),(-505,-230),(-566,-230)]),Polygon([(703,1503),(722,1485),(770,1535),(745,1560)]),box(725,1280,772,1325)]
S=shapely.STRtree(solid+mine); river=P['river']
def free(x,z,r=.6):
    q=Point(x,z).buffer(r); return not len(S.query(q,predicate='intersects')) and not river.intersects(q)
rng=np.random.default_rng(1505); L={}
_G=solid+mine; _B=[g.boundary for g in _G]
def front(x,z,half,deep,turn=0.,maxd=7.,walk=2.4):
    """the place along the nearest house front: half = half its length along the wall, deep = its depth. The middle of the street stays open (walk). turn: 0 = faces the street"""
    p=Point(x,z); i=S.nearest(p); b=_B[i]; d=b.distance(p)
    if d>maxd or d<.05 or i>=len(solid): return None
    q=b.interpolate(b.project(p)); n=np.array([x-q.x,z-q.y])/d; t=np.array([n[1],-n[0]]); c=np.array([q.x,q.y]); back=c+n*.12; line=LineString([back-t*half,back+t*half])
    if S.query(line,predicate='intersects').size or any(_G[S.nearest(Point(c+t*h))].distance(Point(c+t*h))>.5 for h in(-half,half)): return None      # needs a straight piece of wall behind it
    m=c+n*(deep/2+.15); body=LineString([m-t*(half-.2),m+t*(half-.2)]).buffer(deep/2-.05); way=LineString([c+n*(deep+walk/2+.2)-t*half,c+n*(deep+walk/2+.2)+t*half]).buffer(walk/2)
    if S.query(body,predicate='intersects').size or S.query(way,predicate='intersects').size or river.intersects(way): return None
    return m[0],m[1],np.arctan2(n[0],n[1])+turn
FRONT=dict(stall=(2.05,2.1,0.),stall_big=(2.5,2.5,0.),cart=(2.6,2.2,np.pi/2),mule=(1.3,1.5,np.pi/2),wood=(1.9,1.4,0.),barrels=(.9,1.1,0.))      # length, depth, turn; a cart and a mule stand along the wall
def put(k,x,z,rot=0,s=1,c=(1,1,1),y=None): L.setdefault(k,[]).append([round(float(x),2),round(float(z),2),round(float(rot),3),round(float(s),3),*[round(float(v),3) for v in c]]+([round(float(y),2)] if y is not None else []))
WOOL=[(.40,.16,.11),(.34,.15,.12),(.17,.23,.31),(.23,.28,.34),(.66,.58,.45),(.56,.49,.38),(.76,.70,.58),(.47,.42,.35),(.70,.64,.52)]      # worn madder, faded woad, undyed wool, linen
DRESS=[(.50,.10,.07),(.42,.08,.06),(.10,.10,.11),(.12,.11,.12),(.10,.14,.27),(.17,.24,.13),(.42,.30,.17),(.55,.46,.33),(.33,.20,.13),(.62,.55,.44),(.27,.10,.14),(.45,.24,.09)]
W=dict(p_tunic=22,p_tunic2=20,p_gown=16,p_woman=16,p_basket=8,p_friar=5,p_porter=7,p_worker=4)
K=list(W); w=np.array(list(W.values()),float); w/=w.sum()
def one(x,z,rot,k=None,y=None):
    k=k or K[rng.choice(len(K),p=w)]; c=np.array(DRESS[rng.integers(len(DRESS))])*rng.uniform(.6,1.1)*.85
    if k=='p_friar': c=np.array([(.33,.24,.16),(.72,.69,.62)][rng.integers(2)])*.95
    put(k,x,z,rot,rng.uniform(.93,1.05),np.clip(c,0,2),y)
def crowd(area,n,lone=.35):
    x0,z0,x1,z1=area.bounds; k=0; t=0
    while k<n and t<n*60:
        t+=1; x,z=rng.uniform(x0,x1),rng.uniform(z0,z1)
        if not area.contains(Point(x,z)) or not free(x,z,1.0): continue
        if rng.random()<lone: one(x,z,rng.uniform(0,6.28)); k+=1
        else:
            m=rng.integers(2,6); r=.45+.16*m
            for i in range(m): 
                a=i*6.283/m+rng.normal(0,.15); xx,zz=x+r*np.sin(a),z+r*np.cos(a)
                if free(xx,zz,.3): one(xx,zz,a+np.pi+rng.normal(0,.25)); k+=1
sq=dict(signoria=(Polygon([(-85,345),(20,352),(40,385),(-24,392),(-30,418),(-60,418),(-90,400)]),130),duomo_w=(box(-135,-45,-42,50),75),duomo_s=(box(-40,38,100,62),45),duomo_n=(box(-40,-62,110,-34),22),mercato=(P['areas']['mercato'],115),croce=(Polygon([(330,395),(495,440),(480,500),(330,440)]),70),
  smn=(box(-590,-112,-480,-10),45),pv_n=(box(-215,488,-185,515),18),annunziata=(box(360,-400,440,-330),28),marco=(box(210,-590,280,-530),18),lorenzo=(box(-190,-190,-120,-110),25),spirito=(box(-580,600,-530,690),18),carmine=(box(-960,560,-900,620),10))
for k,(a,n) in sq.items(): crowd(a,n)
# streets: people walk along the lines of the old streets
for n,g in P['lined'].items():
    for ln in ([g] if g.geom_type=='LineString' else g.geoms if hasattr(g,'geoms') else []):
        for d in np.arange(8,ln.length,34):
            if rng.random()<.42:
                p=ln.interpolate(d); q=ln.interpolate(min(d+1,ln.length)); a=np.arctan2(q.x-p.x,q.y-p.y)+(np.pi if rng.random()<.5 else 0); x,z=p.x+rng.uniform(-1.6,1.6),p.y+rng.uniform(-1.6,1.6)
                if free(x,z,.35): one(x,z,a)
for ln in (LineString([(-126,45),(-125,320)]),LineString([(-310,180),(-55,177)]),LineString([(-126,60),(-60,58)])):
    for d in np.arange(3,ln.length,7):
        p=ln.interpolate(d); x,z=p.x+rng.uniform(-1.5,1.5),p.y+rng.uniform(-1.5,1.5)
        if free(x,z,.35): one(x,z,rng.uniform(0,6.28))
# Ponte Vecchio: along the deck; y above the pool from the same curve as bridges.py
a=np.array([-210,519.5]); b=np.array([-250.5,613]); BL=np.hypot(*(b-a)); u=(b-a)/BL; nrm=np.array([u[1],-u[0]])
deck=lambda x: 8.35+.60*np.sin(np.pi*x/BL)+.9*x/BL
for i in range(74):
    x=rng.uniform(4,BL-4); o=rng.uniform(-3.0,3.0) if abs(x-BL/2)>8 else rng.uniform(-7.5,7.5); p=a+u*x+nrm*o; one(p[0],p[1],np.arctan2(u[0],u[1])+(np.pi if rng.random()<.5 else 0)+rng.normal(0,.3),None if rng.random()<.85 else 'p_porter',deck(x))
for x,s in((BL/2-3,1),(BL/2+1,1),(BL/2+3.6,-1),(BL/2-5,-1)): p=a+u*x+nrm*s*7.9; put('p_sit',p[0],p[1],np.arctan2(*(-nrm*s)),1,np.array(DRESS[int(x)%12])*.72,deck(x)+.0)
p=a+u*30; put('mule',*p,np.arctan2(*u),1,(1,1,1),deck(30)); p=a+u*71+nrm*1.6; put('cart',*p,np.arctan2(*-u),.9,(1,1,1),deck(71))
# markets
FIXED=[]
def stalls(area,n,rot,kinds=('stall','stall_big')):
    t=0;k=0; pl=[]
    while k<n and t<n*80:
        t+=1; x0,z0,x1,z1=area.bounds; x,z=rng.uniform(x0,x1),rng.uniform(z0,z1); 
        if not area.contains(Point(x,z).buffer(2)) or not free(x,z,2.2) or any(np.hypot(x-p[0],z-p[1])<4.6 for p in pl): continue
        r=rot+rng.integers(4)*np.pi/2+rng.normal(0,.08); pl.append((x,z)); c=np.array([(.80,.75,.64),(.76,.70,.56),(.70,.60,.42),(.62,.34,.22),(.55,.56,.60)][rng.choice(5,p=[.35,.27,.2,.1,.08])])*1.35; put(kinds[rng.integers(len(kinds))],x,z,r,rng.uniform(.95,1.08),c); k+=1
        put('p_sit' if rng.random()<.5 else 'p_woman',x-1.5*np.sin(r),z-1.5*np.cos(r),r,1,np.clip(np.array(DRESS[rng.integers(12)])*.72,0,2))
    return pl
me=P['areas']['mercato'].buffer(-1.5).difference(box(-172,135,-148,154)); put('beccherie',-160,144.5,.035); put('dovizia',-139,126,.4); put('lions',74,437,.32); put('well',-181,165,.2)
# the old market: stalls of one kind side by side in crooked rows, each row its trade (docs/STREET_LIFE.md); what stands on the ground between them comes from street.mjs
MARKET=[('stall',-178.2,127.2,0),('stall6',-174.6,126.7,0),('stall_big4',-169.9,127.4,0),('stall_big3',-163.0,126.8,0),      # greens, north
 ('stall1',-180.3,133.4,pi_),('stall_big1',-180.0,138.3,pi_),('stall4',-180.5,143.0,pi_),('stall5',-180.1,149.4,pi_),      # bread, cheese and eggs, salt fish, west
 ('stall_big',-170.6,159.3,0),('stall3',-166.1,158.9,0),('stall2',-157.6,159.4,0),                                       # pots, cloth, south
 ('stall_big2',-171.0,167.0,np.pi),('stall6',-166.8,167.5,np.pi),('stall',-152.0,166.7,np.pi),('stall1',-148.3,167.3,np.pi),('stall4',-142.1,148.4,-pi_),('stall_big4',-142.5,153.2,-pi_),('stall3',-142.0,158.3,-pi_)] if (pi_:=np.pi/2) else []
MARKET=[]
for k,x,z,r in MARKET: c=np.array([(.80,.75,.64),(.76,.70,.56),(.70,.60,.42),(.62,.34,.22),(.55,.56,.60)][rng.choice(5,p=[.35,.27,.2,.1,.08])])*1.35; FIXED.append((k,x+rng.normal(0,.10),z+rng.normal(0,.12),r+rng.normal(0,.05),rng.uniform(.96,1.06),c))
# the stalls of all markets stand in dress.json / street.json now (markets.mjs, street.mjs)
for x,z,r in((-135,160,1.2),(-184,122,.3),(-150,168,2)): put('barrels',x,z,r) if free(x,z,.6) else None
def at_wall(k,x,z,r):       # a fixed thing whose place was built over goes to the nearest house front
    if free(x,z,1.7): return put(k,x,z,r)
    for d in np.arange(0,30,1.5):
        for a in np.arange(0,6.28,.7):
            f=front(x+d*np.sin(a),z+d*np.cos(a),*FRONT[k])
            if f: return put(k,*f)
    print(k,'has no place near',x,z)
for x,z,r in((-182,128,1.6),(300,470,.4),(-640,300,1.0),(180,650,.2)): at_wall('wood',x,z,r)
for x,z,r in((-70,370,2.2),(-120,-30,.8),(-142,172,1.6),(420,440,2.0),(-540,-40,.2),(-1255,275,1.7),(1170,262,-1.6),(470,-1150,.2)): at_wall('cart',x,z,r)
for x,z,r in((-50,365,1),(-128,150,2),(-575,-70,.4),(380,430,1.2),(-1140,1340,.1)): at_wall('mule',x,z,r)
# cloth works. The great shed of the Arte della Lana stood by the river between Ponte alle Grazie and the Castle of Altafronte (Piazza d'Arno); others at Uguccione, the Angel, by San Frediano: sites after the names in the sources, exact plots estimated
def shed(x,z):
    best=None
    for dx in range(-90,91,6):
        for dz in range(-70,71,6):
            for r in np.arange(0,np.pi,np.pi/12):
                q=shapely.affinity.translate(shapely.affinity.rotate(box(-19,-7.5,19,7.5),-np.degrees(r),origin=(0,0)),x+dx,z+dz)
                if river.intersects(q) or len(S.query(q,predicate='intersects')): continue
                d=np.hypot(dx,dz)
                if best is None or d<best[0]: best=(d,x+dx,z+dz,r)
    if best: put('tiratoio',best[1],best[2],best[3]); print('shed',best); mine.append(None)
    else: print('no plot for a shed near',x,z)
for x,z in((-820,215),(-560,335),(520,-300),(-1050,420)): shed(x,z)
ring=P['ring']; gard=[]; t=0
while len(gard)<13 and t<60000:     # tenter grounds on the open land inside the walls, by the river and the mill stream, in rows
    t+=1; x,z=rng.uniform(-1300,1150),rng.uniform(-1000,1250)
    if river.distance(Point(x,z))>420 and rng.random()<.8: continue
    if not ring.buffer(-40).contains(Point(x,z)) or not free(x,z,15) or any(np.hypot(x-g[0],z-g[1])<60 for g in gard) or P['core'].contains(Point(x,z)): continue
    r=rng.uniform(0,np.pi); h=[H(x+15*np.cos(k),-(z+15*np.sin(k))) for k in(0,1.5,3,4.6)]
    if max(h)-min(h)>2.5: continue
    gard.append((x,z)); 
    for i in range(rng.integers(3,6)): put('tenter',x+(i-2)*3.2*np.sin(r)+rng.normal(0,.5),z+(i-2)*3.2*np.cos(r)+rng.normal(0,.5),r+rng.normal(0,.05),1,np.array(WOOL[rng.choice(9)])*.85)
    one(x+4*np.cos(r),z+5,r,'p_worker')
# cloth and washing across the lanes: at house walls that face a lane, 7 to 11 m up
lanes=list(P['lined'].values())+[LineString(l[0]) if not hasattr(l,'geom_type') else l for l in P['lanes']]
nw=0
for g in lanes:
    for ln in ([g] if g.geom_type=='LineString' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='LineString']):
        for d in np.arange(6,ln.length-3,15):
            lot=rng.random()
            if lot>.072: continue
            p=ln.interpolate(d); q=ln.interpolate(d+1); a=np.arctan2(q.x-p.x,q.y-p.y); v=np.array([np.cos(a),-np.sin(a)]); s=1 if rng.random()<.5 else -1
            for k in np.arange(.8,9,.2):
                c=np.array([p.x,p.y])+v*s*k
                if len(S.query(Point(c),predicate='intersects')):
                    c-=v*s*.25; rot=np.arctan2(-v[0]*s,-v[1]*s); h=rng.uniform(6.0,9.0)
                    if lot<.036: [put('hang',c[0]+np.sin(a)*j*2.3,c[1]+np.cos(a)*j*2.3,rot,1,np.array(WOOL[rng.choice(9)])*1.35,h) for j in range(rng.integers(1,3))]
                    elif lot<.055:
                        if k<4.2: put('washline',p.x+v[0]*s*(k-3),p.y+v[1]*s*(k-3),np.arctan2(-v[1],v[0]),1,(1,1,1),h)
                    elif k<9: put("shrine",c[0]+v[0]*s*.2,c[1]+v[1]*s*.2,rot,1,(1,1,1),0)
                    nw+=1; break
# river: pools at 45.0 / 41.8 / 38.0
def rv(x): 
    c=river.intersection(LineString([(x,-2000),(x,2000)])); g=c if c.geom_type=='LineString' else max(c.geoms,key=lambda q:q.length); z=[p[1] for p in g.coords]; return min(z),max(z)
for x,f,k in((-420,.3,'boat'),(-560,.7,'boat_sand'),(-150,.25,'boat'),(-60,.6,'boat_sand'),(120,.4,'boat'),(300,.7,'boat_sand'),(430,.35,'boat'),(-330,.82,'boat'),(-800,.4,'boat_sand'),(60,.86,'boat'),(690,.5,'boat')):
    a_,b_=rv(x); z=a_+f*(b_-a_); r=np.arctan2(1,-.35)+rng.normal(0,.25)-np.pi/2; put(k,x,z,r,1,(1,1,1),.0); one(x+2.6*np.cos(r),z-2.6*np.sin(r),rng.uniform(0,6),'p_worker',.38); (one(x-1.8*np.cos(r),z+1.8*np.sin(r),rng.uniform(0,6),'p_tunic',.38) if rng.random()<.6 else None)
# building sites: Palazzo Strozzi (upper wall and cornice), Santo Spirito bell tower and sacristy (Cronaca), the masons at the cathedral
def against(name,ang,off=0,gap=.15):      # a point on the footprint's wall seen from its centre in direction ang (0 = south), with the outward turn
    g=[p['g'] for p in P['plots'] if (p['name'] or '')==name][0]; c=g.centroid; e=g.exterior; best=None
    for a_,b_ in zip(e.coords[:-1],e.coords[1:]):
        a_,b_=np.array(a_),np.array(b_); d=b_-a_; l=np.hypot(*d); 
        if l<6: continue
        n=np.array([d[1],-d[0]])/l; m=(a_+b_)/2; n=n if not g.contains(Point(m+n*.5)) else -n; s=n@np.array([np.sin(ang),np.cos(ang)])*l
        if best is None or s>best[0]: best=(s,m+d/l*off+n*gap,np.arctan2(*n))
    return best[1],best[2]
for nm,ang,offs,cr in(('Palazzo Strozzi',np.pi/2,(-9.5,0,9.5),16),('Basilica di Santa Maria del Santo Spirito',-np.pi/2,(-5,4.6),11)):
    for o in offs: p,r=against(nm,ang,o); put('scaffold',*p,r)
    p,r=against(nm,ang,cr,5.5); put('crane',*p,r+.5); print(nm,p,r)
put('crane',118.75,-30.26,-.82)      # marble yard of the cathedral works, April 1505; the same row as in square_dress.json
# birds circle a point: [x, z, radius, height, phase, speed...]
B=dict(pigeon=[[-60,380,26,30,46],[-76,5,30,24,40],[-160,145,24,20,34],[440,450,28,26,26],[-535,-70,26,24,26]],swift=[[10,0,75,95,40],[-24,28,30,70,22],[10,420,45,75,30],[-225,565,60,22,34],[540,520,55,45,24],[714,1510,45,30,16]])
# the hillside lane below the terrace at Costa San Giorgio, and the street south of Ponte Vecchio
import terrace; q,d,_=terrace.path(1.0)
for i in rng.choice(np.arange(34,len(q)-4),26,replace=False):
    p=q[i]+[terrace.X0,terrace.Z0]; o=rng.uniform(-1.1,1.1); a=np.arctan2(d[i][0],d[i][1])+(np.pi if rng.random()<.5 else 0); one(p[0]-d[i][1]*o,p[1]+d[i][0]*o,a+rng.uniform(-.3,.3))
i=70; put('mule',*(q[i]+[terrace.X0,terrace.Z0]),np.arctan2(d[i][0],d[i][1]))
crowd(LineString([(-251,612),(-258,626),(-264,640),(-268,662)]).buffer(2.6),34,.4)

# ---- what makes the town read as lived in from the air (sites by rule, all estimated)
vn_=lambda x,z: .5+.5*np.sin(x*.043+1.3*np.sin(z*.031))*np.sin(z*.057+x*.011)
rng=np.random.default_rng(414); core=P['core']; ring_in=ring.buffer(-14); town=ring_in.difference(river.buffer(16)); courts=shapely.STRtree([c['g'] if isinstance(c,dict) else c for c in P['courts']]) if P['courts'] else None
incourt=lambda x,z: courts is not None and len(courts.query(Point(x,z),predicate='intersects'))>0
dens=lambda x,z: np.exp(-(((x+110)/520)**2+((z-190)/430)**2))
def housed(x,z,r): return len(S.query(Point(x,z).buffer(r),predicate='intersects'))
k=t=0
while k<2300 and t<400000:        # walkers and small knots of people in every street, thicker towards the market
    t+=1; x,z=rng.uniform(-1250,1150),rng.uniform(-1050,950)
    if rng.random()>dens(x,z)+.05 or not town.contains(Point(x,z)) or not free(x,z,.7) or incourt(x,z) or not housed(x,z,5.5): continue
    m=1 if rng.random()<.55 else rng.integers(2,5); a0=rng.uniform(0,6.283)
    for i in range(m):
        xx,zz=(x+.5*m*.4*np.sin(i*6.283/m),z+.5*m*.4*np.cos(i*6.283/m)) if m>1 else (x,z)
        if free(xx,zz,.3): one(xx,zz,a0+(i*6.283/m+np.pi if m>1 else 0)); k+=1
def scatter(kind,n,ok,turn=None,c=(1,1,1),gap=14,seen=None,tries=60000):
    seen=[] if seen is None else seen; k=t=0
    while k<n and t<tries:
        t+=1; x,z=rng.uniform(-1300,1200),rng.uniform(-1100,1150)
        if not ok(x,z) or any((x-a)**2+(z-b)**2<gap*gap for a,b in seen): continue
        rot=rng.uniform(0,6.283) if turn is None else turn(x,z)
        if kind in FRONT:
            f=front(x,z,*FRONT[kind])
            if f is None: continue
            x,z,rot=f; rot+=(np.pi if FRONT[kind][2] and rng.random()<.5 else 0)+rng.normal(0,.05)
            if any((x-a)**2+(z-b)**2<gap*gap for a,b in seen): continue
        seen.append((x,z)); put(kind,x,z,rot,1,c() if callable(c) else c); k+=1
    return seen
inside=lambda x,z: town.contains(Point(x,z))
st=scatter('cart',46,lambda x,z: rng.random()<dens(x,z)+.10 and inside(x,z) and free(x,z,.3) and not incourt(x,z) and housed(x,z,7)>0,gap=45)
scatter('mule',44,lambda x,z: rng.random()<dens(x,z)+.10 and inside(x,z) and free(x,z,.3) and not incourt(x,z) and housed(x,z,6)>0,gap=30,seen=st)
scatter('dryline',17,lambda x,z: inside(x,z) and free(x,z,5.3) and housed(x,z,26)>0,gap=60)
for x,z,r,*_ in list(L['dryline']):            # a yard with washing often has a second and a third line
    for _k in range(rng.integers(0,3)):
        a,b=x+rng.uniform(-6,6),z+rng.uniform(-6,6)
        if free(a,b,4.8) and np.hypot(a-x,b-z)>2.2: put('dryline',a,b,r+rng.normal(0,.35))
scatter('wood',26,lambda x,z: rng.random()<dens(x,z)+.15 and inside(x,z) and free(x,z,.3) and housed(x,z,7)>0,gap=60)
scatter('barrels',40,lambda x,z: rng.random()<dens(x,z)+.10 and inside(x,z) and free(x,z,.3) and housed(x,z,4)>0,gap=30)
awn=lambda: np.array([(.80,.75,.64),(.76,.70,.56),(.70,.60,.42),(.62,.34,.22),(.55,.56,.60)][rng.choice(5,p=[.4,.3,.2,.07,.03])])*1.35
scatter('stall',70,lambda x,z: rng.random()<dens(x,z)*1.2 and inside(x,z) and free(x,z,.3) and not incourt(x,z) and housed(x,z,4.0)>0,c=awn,gap=16)
# the banks. Points every 5 m along both shores between the two weirs and some way beyond, with the way out of the water
from shapely.ops import substring
edge=[]; E_=river.exterior.intersection(box(-1500,-300,1500,1050)); E_=[g for g in (E_.geoms if hasattr(E_,'geoms') else [E_]) if g.length>60]
for g in E_:
    for d in np.arange(0,g.length,5.0):
        p=g.interpolate(d); q=g.interpolate(min(d+3,g.length)); p0=g.interpolate(max(0,d-3)); v=np.array([q.x-p0.x,q.y-p0.y]); v/=np.hypot(*v)+1e-9; n=np.array([v[1],-v[0]]); n=n if not river.contains(Point(p.x+n[0]*2,p.y+n[1]*2)) else -n; edge.append((p.x,p.y,n[0],n[1]))
pool=lambda x: 45.0 if x>900 else 41.8 if x>-915 else 38.0
edge=[e for e in edge if len(S.query(Point(e[0],e[1]).buffer(9),predicate='intersects'))==0 and all(np.hypot(e[0]-a,e[1]-b)>r for a,b,r in((-230,566,75),(-457,452,20),(-700,317,20),(220,768,20)))]
# the shore of tools/geo: only its open stretches (kinds 0 and 1) take boats, racks and people; walls and houses in the water take none
sys.path.insert(0,'/home/user/leonardo-flight/tools/geo'); from shore import Shore
RV=pickle.load(open('/home/user/data/geo/work/florence_river.pkl','rb')); SH=Shore(RV['river'],RV['line']); _k,_d=SH.at(np.array([e[0] for e in edge]),np.array([e[1] for e in edge])); edge=[e for e,k_,d_ in zip(edge,_k,_d) if (k_<2 or d_>25) and all(np.hypot(e[0]-a,e[1]-b)>14 for a,b in((140,664),(360,833)))]
bank=[[round(float(v),2) for v in e]+[pool(e[0])] for e in edge]; print('bank points',len(bank))
used=[]
def onbank(kind,n,off,turn,gap,c=(1,1,1),y=None,near=(-1300,1000)):
    k=0
    for i in rng.permutation(len(edge)):
        if k>=n: break
        x,z,nx,nz=edge[i]; o=rng.uniform(*off); xx,zz=x+nx*o,z+nz*o
        if not near[0]<x<near[1] or any((xx-a)**2+(zz-b)**2<max(gap,g)**2 for a,b,g in used): continue
        used.append((xx,zz,gap*.6)); put(kind,xx,zz,np.arctan2(nx,nz)+turn+rng.normal(0,.12),1,c() if callable(c) else c,y); k+=1; yield xx,zz,nx,nz
hide=lambda: np.array([(.66,.48,.33),(.55,.38,.26),(.80,.74,.62),(.40,.16,.11),(.18,.24,.32)][rng.choice(5,p=[.35,.27,.28,.05,.05])])
for x,z,nx,nz in onbank('boat_up',46,(2.6,4.2),np.pi/2,13): 
    if rng.random()<.5: one(x+nx*2.2,z+nz*2.2,rng.uniform(0,6.28),'p_worker')
for x,z,nx,nz in onbank('raft',9,(-2.6,-1.6),np.pi/2,16,y=0,near=(-850,850)): pass
for x,z,nx,nz in onbank('rack',34,(6,12),np.pi/2,9,c=hide): 
    if rng.random()<.35: one(x+nx*1.8,z+nz*1.8,rng.uniform(0,6.28),'p_worker')
for x,z,nx,nz in onbank('vat',18,(12,16),0,14): one(x+1.2,z-.4,rng.uniform(0,6.28),'p_worker')
for x,z,nx,nz in onbank('dryline',9,(11,17),np.pi/2,26): one(x+rng.uniform(-3,3),z+1.0,rng.uniform(0,6.28),'p_woman')
for x,z,nx,nz in onbank('p_sit',110,(.5,1.4),np.pi,3.2): pass          # washerwomen at the water
for i in range(34):                                                    # boats at their moorings and at work, sand diggers in the shallows
    x,z,nx,nz=edge[rng.integers(len(edge))]
    if not -850<x<850: continue
    o=-rng.uniform(1.8,5.5) if rng.random()<.7 else -rng.uniform(9,26); xx,zz=x+nx*o,z+nz*o
    if not river.contains(Point(xx,zz).buffer(1.6)): continue
    put('boat' if rng.random()<.6 else 'boat_sand',xx,zz,np.arctan2(nx,nz)+np.pi/2+rng.normal(0,.2),1,(1,1,1),0.0)
    if rng.random()<.6: one(xx,zz,rng.uniform(0,6.28),'p_worker',.38)
for i in range(230):      # people about their business along the shore, some in pairs
    x,z,nx,nz=edge[rng.integers(len(edge))]; o=rng.uniform(1.5,15); [one(x+nx*o+j*.8*nz,z+nz*o-j*.8*nx,np.arctan2(-nz,nx)+rng.choice([0,np.pi])+rng.normal(0,.5)) for j in range(1 if rng.random()<.6 else 2)]
for i in range(8): x,z,nx,nz=edge[rng.integers(len(edge))]; put('cart',x+nx*9,z+nz*9,np.arctan2(-nz,nx)+rng.normal(0,.3)); put('wood',x+nx*12+3,z+nz*12,rng.uniform(0,6))
# (reeds: src/world/materials/meadow.js)
pass      # the banks are the city engineer's
# several versions of each kind: which one stands where is drawn by lot, never the same twice in a row
import linens,goods
for k,(f_,n) in (linens.VERS|goods.VERS).items():
    rows=L.pop(k,[]); last=-1
    for r in sorted(rows): i=int(rng.choice([j for j in range(n) if j!=last])); last=i; L.setdefault(f'{k}{i or ""}',[]).append(r)
for k,x,z,r,s,c in FIXED: put(k,x,z,r,s,c)
# people: placed once and then kept (the character artist works on these rows); only those the new shore would drown or wall in are moved landward
if os.path.exists(OUT+'life.json') and '--people' not in sys.argv:
    old=json.load(open(OUT+'life.json'))['inst']; L={k:v for k,v in L.items() if not k.startswith('p_')}|{k:v for k,v in old.items() if k.startswith('p_')}
# the houses were laid out again: whoever now stands in a wall steps out to the nearest open place, a group together
things=[Point(r[0],r[1]).buffer(1.5) for k,v in L.items() if k.rstrip('0123456789') in FRONT for r in v]; TH=shapely.STRtree(things); out_=gone=0; last=[]
def open_(x,z): return free(x,z,.33) and not TH.query(Point(x,z).buffer(.2),predicate='intersects').size
for k in [k for k in L if k.startswith('p_')]:
    keep=[]
    for r in L[k]:
        if len(r)>7 or open_(r[0],r[1]): keep.append(r); continue
        tr=[(dx,dz) for x,z,dx,dz in last if (x-r[0])**2+(z-r[1])**2<9][-3:]+[(d*np.sin(a),d*np.cos(a)) for d in np.arange(.5,12,.5) for a in np.arange(0,6.28,.52)]
        for dx,dz in tr:
            if open_(r[0]+dx,r[1]+dz): last.append((r[0],r[1],dx,dz)); r[0]=round(float(r[0]+dx),2); r[1]=round(float(r[1]+dz),2); keep.append(r); out_+=1; break
        else: gone+=1
    L[k]=keep
print('people moved out of walls',out_,'without a place',gone)
# nothing on land may stand in the water, on a wall's face or on a slope too steep for it
RVb=river.buffer(45); shapely.prepare(RVb); moved=lost=0; _near=lambda x,z: SH.kd.query([x,z])
def level(x,z,r): q=[H(x+a,-(z+b)) for a,b in((0,0),(r,0),(-r,0),(0,r),(0,-r))]; return min(q),max(q)
SIZE=dict(boat_up=2.2,rack=1.2,vat=1.1,cart=1.5,stall=1.2,stall_big=2,tenter=1.6,dryline=2.2)
for k in list(L):
    b=k.rstrip('0123456789')
    if b in('boat','boat_sand','boat_line','raft','reed','hang','washline','steps'): continue
    out=[]
    for r in L[k]:
        x,z=r[0],r[1]
        if not RVb.contains(Point(x,z)) or (k.startswith('p_') and len(r)>7 and r[7]<1.2): out.append(r); continue
        w=.35 if k.startswith('p_') else SIZE.get(b,1.); lim=.55 if k.startswith('p_') else .35*w+.35; d_,i_=_near(x,z); run=np.vstack([q['n'] for q in SH.runs])[i_]; ok=False
        for s_ in np.arange(0,16,.5):
            a,c=x+run[0]*s_,z+run[1]*s_; lo,hi=level(a,c,w)
            if lo>pool(a)+.12 and hi-lo<lim and (s_==0 or free(a,c,w)): ok=True; break
        if ok: moved+=s_>0; r[0],r[1]=round(float(a),2),round(float(c),2); out.append(r)
        else: lost+=1
    L[k]=out
print('shore: moved',moved,'taken away',lost)
L={k:sorted(v) if not k.startswith('p_') else v for k,v in L.items() if v}; json.dump(dict(inst=L,birds=B,smoke=[]),open(OUT+'life.json','w'),separators=(',',':')); print({k:len(v) for k,v in L.items()}, 'people',sum(len(v) for k,v in L.items() if k.startswith('p_')))
