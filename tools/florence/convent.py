"""Cloisters, courts and the plain wings round them, in any plan (docs/FLORENCE.md). Plan points are (x, z) of the frame that is pushed."""
from lib import *
from arch import *
def side_frames(quad):
    """sides of a court seen from inside it. quad: its four corners, clockwise or not"""
    q=[np.asarray(p,float) for p in quad]; a=sum(q[i][0]*q[(i+1)%4][1]-q[(i+1)%4][0]*q[i][1] for i in range(4))
    if a<0: q=q[::-1]      # so that wallframe looks into the court
    return q
def outward(a,b): d=(b-a)/np.hypot(*(b-a)); return np.array([-d[1],d[0]])      # into the court, for a court side a->b
def cross_vaults(m,L,w,n,y,r,mat='wall_plaster_cream',tint=None):
    """cross vaults over a walk that lies behind the plane z=0: n bays of length L/n, depth w, springing at y"""
    p=L/n; k=7 if m.cine else 5 if m.near else 3; U=np.linspace(-1,1,k); X,Z=np.meshgrid(U,U); Y=y+r*np.maximum(np.sqrt(np.maximum(0,1-X*X)),np.sqrt(np.maximum(0,1-Z*Z)))
    for i in range(n): m.grid(mat,np.stack([(i+.5)*p+X*p/2,Y,-.4-w/2-Z*w/2],2),flip=True,tint=tint)
def court(m,quad,walk=4.2,h1=4.6,bay=3.4,upper=None,col='round',mat='wall_plaster_cream',stone=None,rise=1.7,seed=0,pier=.17,floor='paving_brick',garden='grass',back=True,roof=True,blank=(),eave=.75,base=.55,well=True,outer='wall_plaster_cream',outwin=True):
    """arcaded court. quad: corners of the open ground; the walk lies outside it, under lean-to roofs or under an upper storey.
    upper: None, 'arch' (a second arcade) or 'beam' (slender columns under a wooden beam). blank: sides without arcade (a wall stands there)"""
    ST_=stone or ST; q=side_frames(quad); rng=np.random.default_rng(seed); w=walk; cx=sum(q)/4
    m.poly(garden,Polygon(q),.06,plane='xz'); 
    off=[]                                             # corners of the outer wall behind the walk
    for i in range(4):
        d1=q[i]-q[i-1]; d2=q[(i+1)%4]-q[i]; f=lambda d:np.array([-d[1],d[0]])/np.hypot(*d); n1,n2=f(d1),f(d2); off.append(q[i]-(n1+n2)/(1+n1@n2)*w)
    for i in range(4):
        if i in blank: continue
        a,b=q[i],q[(i+1)%4]; L=np.hypot(*(b-a)); n=max(2,int(round(L/bay))); p=L/n; r=(p-pier*2-.12)/2; ys=h1-.55-r; top=h1
        with m.push(wallframe(a,b,0)):
            op=[round_arch((k+.5)*p,base,2*r,ys-base+r,18 if m.near else 7) for k in range(n)]; g=sbox(0,ys-.02,L,top).difference(unary_union(op))
            m.poly(mat,g,0); m.poly(mat,g,-.42,flip=True)
            for o in op:
                open_reveal(m,mat,o.intersection(sbox(-9,ys,L+9,99)),-.42,0)
                if m.near: cx_=(o.bounds[0]+o.bounds[2])/2; ring=circle(cx_,ys,r+.24,26).difference(circle(cx_,ys,r,26)).intersection(sbox(-99,ys,99,99)); m.extrude(ST_,ring,0,.05,smooth=False)
            m.box(ST_,-.25,-.3,-.50,L+.25,base-.12,.05); m.box(ST_,-.25,base-.12,-.54,L+.25,base,.10)
            for k in range(n+1):
                x=k*p; e=p/2-r+.012; m.box(mat,max(x-e,0),ys-.07,-.43,min(x+e,L),ys+.01,.006,skip='t')
                if k in(0,n): m.box(ST_,x-.24,base,-.45,x+.24,ys,.03); continue
                if col=='round': column(m,ST_,x,-.21,base,ys,pier,seg=12 if m.near else 6,cap='corinthian' if m.near else 'doric')
                else:
                    e=circle(x,0,pier*1.45,8); m.prism(ST_,[(u,v-.21) for u,v in np.asarray(circle(x,0,pier*1.5,8).exterior.coords)[:-1]],base,ys-.28); m.box(ST_,x-pier*1.7,ys-.28,-.21-pier*1.7,x+pier*1.7,ys-.12,-.21+pier*1.7); m.box(ST_,x-pier*2.1,ys-.12,-.21-pier*2.1,x+pier*2.1,ys,-.21+pier*2.1)
            cross_vaults(m,L,w-.4,n,ys,r+.13); [m.box(ST_,k*p-.16,ys-.5,-w,k*p+.16,ys-.12,-w+.26,skip='k') for k in range(n+1)] if m.near else None
            for s,x0,x1 in((-1,-w,0),(1,L,L+w)): m.quad(mat,(x0,h1-.15,-w),(x1,h1-.15,-w),(x1,h1-.15,0),(x0,h1-.15,0))      # flat ceiling over the corners
            m.quad(floor,(-w,base-.1,0),(L+w,base-.1,0),(L+w,base-.1,-w),(-w,base-.1,-w))
            if m.near: m.sweep(ST_,[(0,0),(.10,.04),(.13,.16),(0,.2)],[(0,top-.02,0),(L,top-.02,0)])
            H=top
            if upper:
                h2=3.6; y0=top+.95; H=top+h2+.35
                m.box(mat,-.02,top,-.34,L+.02,y0-.10,0,skip='b'); m.box(ST_,0,y0-.10,-.40,L,y0,.07)
                if upper=='arch':
                    r2=r*.98; y2=H-.45-r2; op=[round_arch((k+.5)*p,y0,2*r2,y2-y0+r2,16 if m.near else 7) for k in range(n)]; g=sbox(0,y2-.02,L,H).difference(unary_union(op)); m.poly(mat,g,0); m.poly(mat,g,-.34,flip=True); [open_reveal(m,mat,o.intersection(sbox(-9,y2,L+9,99)),-.34,0) for o in op]
                else: y2=H-.34; m.box('wood_dark',-.05,H-.34,-.36,L+.05,H,.02)
                for k in range(n+1):
                    e=p/2-(r*.98 if upper=='arch' else 0)+.012
                    if upper=='arch': m.box(mat,max(k*p-e,0),y2-.07,-.35,min(k*p+e,L),y2+.01,.006,skip='t')
                    if k in(0,n): m.box(ST_,k*p-.2,y0,-.36,k*p+.2,y2,.02)
                    else: column(m,ST_,k*p,-.17,y0,y2,pier*.78,seg=10 if m.near else 5,cap='ionic' if m.near else 'doric')
                m.quad('wood_dark',(-w,H-.02,-w),(L+w,H-.02,-w),(L+w,H-.02,0),(-w,H-.02,0)); m.quad(floor,(-w,top+.02,0),(L+w,top+.02,0),(L+w,top+.02,-w),(-w,top+.02,-w))
                if m.near: [m.box('wood_dark',x-.07,H-.2,-w,x+.07,H-.03,-.2) for x in np.arange(-w+.3,L+w,.62)]
            if roof:
                slope(m,[(-eave,H-.18,eave),(L+eave,H-.18,eave),(L+w,H+rise,-w),(-w,H+rise,-w)])
            if back:      # wall behind the walk, with doors
                ops=[]; 
                for k in range(n+2):
                    x=w+(k-.5)*p
                    if rng.random()<.34 and 1.2<x<L+2*w-1.2: ops.append(dict(g=round_arch(x,base-.1,rng.uniform(.95,1.35),rng.uniform(2.1,2.6),10),depth=.35,back='wood_dark',leaves=True,frame=(ST_,.18,.05)))
                    elif upper and rng.random()<.6 and 1.2<x<L+2*w-1.2: ops.append(dict(g=rect(x,top+.03,.85,2.0),depth=.25,back='wood_dark',frame=(ST_,.13,.04)))
                with m.push(T(-w,0,-w)): wall(m,mat,sbox(0,0,L+2*w,H+rise-.1),ops)
                if outer and roof:      # the same wall from outside, for where no building leans on it
                    n_=outward(a,b); a2,b2=off[(i+1)%4]-n_*.45,off[i]-n_*.45; e=(b2-a2)/np.hypot(*(b2-a2)); a2,b2=a2-e*.45,b2+e*.45; W_=np.hypot(*(b2-a2)); ha=H+rise-.05; m.stack.append(m.M.copy()); m.M=m.stack[-2].copy()
                    with m.push(wallframe(a2,b2,0)):
                        oo=[dict(g=rect(x,2.4+(3.9 if upper and k_%2 else 0),.7,1.1),depth=.35,frame=(ST_,.14,.04)) for k_,x in enumerate(np.arange(2.2,W_-1.5,3.3)) if outwin and rng.random()<.7]; wall(m,outer,sbox(0,-1.2,W_,ha),oo)
                        if m.near: m.box(ST_,-.1,ha,-.5,W_+.1,ha+.10,.12); m.sweep('roof_coppo',[(0,0),(.16,0),(.16,.05),(-.45,.22)],[(0,ha+.10,0),(W_,ha+.10,0)]) if False else m.box('roof_coppo',-.14,ha+.10,-.5,W_+.14,ha+.17,.18)
                    m.M=m.stack.pop()
    if garden=='grass' and m.near:      # crossed paths
        for s in(0,1): a=(q[s]+q[s+1])/2; b=(q[(s+2)%4]+q[(s+3)%4])/2; d=(b-a)/np.hypot(*(b-a)); n_=np.array([-d[1],d[0]])*.75; g=Polygon([a+n_,b+n_,b-n_,a-n_]); m.poly('paving_brick',g,.075,plane='xz')
    if well and m.near:
        with m.push(T(cx[0],0,cx[1])): m.lathe(ST_,[(1.25,0),(1.25,.18),(.92,.2),(.86,.86),(.98,.9),(.98,1.02),(.66,1.04),(.66,.3),(0,.3)],8,smooth=False); [m.box(ST_,s*.84-.11,1.0,-.11,s*.84+.11,3.0,.11) for s in(-1,1)]; m.box(ST_,-1.05,3.0,-.14,1.05,3.25,.14); m.tube('iron',[(0,3.0,0),(0,2.55,0)],.02,5)
    return off
def wings(m,W,mat='wall_plaster_cream',seed=0,cut=(),stone=None,quoin=False,corn=True):
    """a group of plain long buildings that run into one another. W: dicts of a, b (ends of the axis), w (width), H (eaves), rise, hip (bool a, bool b), rows of windows [(sill, width, height, spacing, 'r'|'a')],
    door (share along, side). cut: polygons that hide a wall (court walks). Walls inside a neighbour of at least the same height are left out"""
    R=[]; ST_=stone or ST
    for o in W: a,b=np.asarray(o['a'],float),np.asarray(o['b'],float); d=(b-a)/np.hypot(*(b-a)); n=np.array([-d[1],d[0]])*o['w']/2; R.append([a+n,b+n,b-n,a-n])      # +n lies to the right of a->b seen from above with z south
    P=[Polygon(r) for r in R]
    for i,o in enumerate(W):
        rng=np.random.default_rng(seed*31+i); hide=unary_union([P[j].buffer(-.03,join_style=2) for j in range(len(W)) if j!=i and (W[j]['H']>o['H'] or W[j]['H']==o['H'])]+[Polygon(c) for c in cut]); mt=o.get('mat',mat); H=o['H']; r=R[i]; t=o.get('tint',float(rng.uniform(.88,1.05)))
        for s in range(4):      # seen from outside, left to right
            a,b=r[s],r[(s+1)%4]
            if s==0: a,b=r[0],r[1]
            f=b-a; L0=np.hypot(*f); e=f/L0; out=np.array([-e[1],e[0]]); c=(r[0]+r[2])/2
            if out@((a+b)/2-c)<0: a,b=b,a; e=-e
            ln=shapely.LineString([a,b]).difference(hide); 
            for g in getattr(ln,'geoms',[ln]):
                if g.is_empty or g.length<.25: continue
                cc=np.asarray(g.coords); p0,p1=cc[0],cc[-1]
                if (p1-p0)@e<0: p0,p1=p1,p0
                u0=(p0-a)@e; L=g.length
                with m.push(wallframe(p0,p1,0)):
                    ops=[]
                    for y,ww,hh,sp,kd in o.get('rows',()):
                        if s%2 and not o.get('ends',True): break
                        k0=int(np.ceil((u0+.9)/sp-.5))
                        for k in range(k0,int((u0+L-.9)/sp-.5)+1):
                            x=(k+.5)*sp-u0
                            if x<.9 or x>L-.9 or rng.random()<o.get('gaps',.07): continue
                            x+=rng.normal(0,.05); y_=y+rng.normal(0,.03); w_=ww*rng.uniform(.95,1.05)
                            if kd=='o': ops.append(dict(g=circle(x,y_,w_/2,16),depth=.4,frame=(ST_,.16,.04),open_bottom=False))
                            else: small_window(m,x,y_,w_,hh*rng.uniform(.95,1.05),'arch' if kd=='a' else 'rect',rng,ops,stone=ST_)
                    for (dx,dw,dh,ds) in o.get('doors',()):
                        if ds==s and .8<dx-u0<L-.8: ops=[q for q in ops if not q['g'].buffer(.4).intersects(round_arch(dx-u0,0,dw,dh))]; ops.append(dict(g=round_arch(dx-u0,0,dw,dh,12),depth=.5,back='wood_dark',leaves=True,frame=(ST_,.26,.06)))
                    if m.near and L>4: putlogs(rng,L,2.6,H-.6,ops,pitch=3.1,row=2.3,keep=.35)
                    wall(m,mt,sbox(0,-1.6,L,H),ops,tint=t)
                    if mt in(PF,'stone_rubble') and m.near: blocks(m,mt,sbox(0,0,L,H-.05),[q['g'].buffer(.03 if q.get('hole') else .2) for q in ops],seed=seed*7+i*4+s,ch=(.18,.32),bl=(.28,.9),proud=(.006,.035),bevel=.014,film=((.14,.28),(.2,.65)))
                    if corn and m.near: m.sweep(ST_ if mt!='stone_rubble' else mt,[(0,-.28),(.07,-.2),(.16,-.05),(.16,0),(0,0)],[(0,H-.02,0),(L,H-.02,0)])
        a,b=np.asarray(o['a'],float),np.asarray(o['b'],float); L=np.hypot(*(b-a)); d=(b-a)/L; rs=o.get('rise',o['w']*.17); ov=o.get('over',.7); ha,hb=o.get('hip',(True,True)); w=o['w']
        with m.push(wallframe(a,b,0)):      # x runs along the wing
            k=rs/(w/2); y0=H-ov*k; xa=-ov if ha else -.25; xb=L+ov if hb else L+.25; ya=w/2 if ha else -.25; yb=L-w/2 if hb else L+.25
            A,B=(ya,H+rs,0),(yb,H+rs,0)
            slope(m,[(xa,y0,w/2+ov),(xb,y0,w/2+ov),B,A],rake=tuple(q for q,h in(((1,2),hb),((3,0),ha)) if not h)); slope(m,[(xb,y0,-w/2-ov),(xa,y0,-w/2-ov),A,B],rake=tuple(q for q,h in(((1,2),ha),((3,0),hb)) if not h)); ridge_tiles(m,A,B)
            for h,x,Q,sg in((ha,xa,A,-1),(hb,xb,B,1)):
                if h: e=w/2+ov; slope(m,[(x,y0,sg*e),(x,y0,-sg*e),Q]); ridge_tiles(m,(x,y0,e),Q,r=.12); ridge_tiles(m,(x,y0,-e),Q,r=.12)
                else: X=L if sg>0 else 0; m.add(mt,[(X,H-.02,sg*w/2),(X,H-.02,-sg*w/2),(X,H+rs-.06,0)],[[0,1,2]],tint=t)
            if m.near:
                for _ in range(int(L/14)): x=rng.uniform(w/2,L-w/2) if L>w else L/2; chimney(m,x,H+rs*.5,rng.choice((-1,1))*w*.22,rng)
def screen(m,mat,g,t=.7,tint=None,z=0.):
    """back and broken edge of a wall that stands free above the roofs"""
    m.poly(mat,g,z-t,flip=True,tint=tint); m.reveal(mat,np.asarray(g.exterior.coords),z-t,z,tint,outward=True,smooth=False)
