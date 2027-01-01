"""The ditch of the third circuit as plan outlines for the ground builder: 9.3 m before the wall, 20.4 m wide on the north and 17.5 m on the south bank (Villani; San Frediano 17.5 measured), docs/LANDMARK_REVIEW.md section 24.
Writes data/florence/landmarks/ditch.json: {cut: [[outer ring, holes...] of x, z], depth, bank, causeways: [[x, z, turn, half width]]}. Depth and slope of the banks are estimates."""
import json,os,numpy as np,gate_table as GT
from shapely.geometry import Polygon,LineString,box
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
R=GT.RING; n=len(R); ring=Polygon(R).buffer(0); open_=(22,n-1); legs=[LineString([R[i],R[(i+1)%n]]) for i in range(n) if i not in open_]
south=lambda l:l.centroid.y>130 and l.centroid.x<860
out=[]
for S,t,w in((False,2.04,20.4),(True,1.75,17.5)): L=unary_union([l for l in legs if south(l)==S]); out.append(L.buffer(t/2+9.3+w).difference(L.buffer(t/2+9.3)))
g=unary_union(out).difference(ring.buffer(9.3)); ways=[]
for i,k in((22,1),(n-1,1)):      # nothing beyond the last towers at the river
    a,b=np.array(R[i],float),np.array(R[(i+1)%n],float); d=(b-a)/np.hypot(*(b-a)); m=(a+b)/2; L=np.hypot(*(b-a)); g=g.difference(rotate(box(m[0]-L/2,m[1]-60,m[0]+L/2,m[1]+60),np.degrees(np.arctan2(d[1],d[0])),origin=(m[0],m[1])))
for k,q in GT.G.items():
    if q.get('shut') or k=='torre_massaio': continue
    x,z=q['at']; h={'porta_servi':2.2,'porta_camaldoli':2.4}.get(k,3.5); ways.append([x,z,q['rot'],h]); g=g.difference(rotate(box(x-h,z-5,x+h,z+60),-q['rot'],origin=(x,z)))
g=g.buffer(-.5).buffer(.5); G=[p for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.area>60]; rd=lambda c:[[round(x,1),round(z,1)] for x,z in c.coords[:-1]]
json.dump(dict(cut=[[rd(p.exterior)]+[rd(h) for h in p.interiors] for p in G],depth=3.0,bank=1.5,causeways=ways),open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../data/florence/landmarks/ditch.json'),'w')); print(len(G),'pieces',round(sum(p.area for p in G)),'m2')
