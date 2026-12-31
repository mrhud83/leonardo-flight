"""Direction of the paving courses: for every 2 m cell the axis of the nearest street piece, one value per piece. angle / 180 deg * 255 from east towards south. python3 tools/geo/streetdir.py"""
import sys, os, json, gzip, math, pickle, numpy as np, shapely
sys.path.insert(0, os.path.dirname(__file__))
from shapely.geometry import Polygon
from buildings import WORK, ROOT
from plan_florence import load
from ground import PIAZZA_POLYS
D = pickle.load(open(WORK + '/florence_plan.pkl', 'rb')); x0, z0, n, c = -1600, -1280, 1536, 2.; G, A = [], []
def add(g, a): G.append(g); A.append(round(math.degrees(a) % 180 / 180 * 255))
hull = D['ring'].buffer(60)
for r in load('florence', 'segment'):
    if r['subtype'] == 'road' and r['g'].geom_type == 'LineString' and r['g'].intersects(hull) and r.get('class') not in ('footway', 'steps', 'path', 'cycleway'):
        p = shapely.get_coordinates(r['g'].simplify(3.)); s = p[0]; i0 = 0
        for i in range(1, len(p)):                                                    # a new piece where the street really bends
            d = p[-1] - p[i] if i == len(p) - 1 else p[i + 1] - p[i]; e = p[i] - p[i0]
            if i == len(p) - 1 or abs(math.remainder(math.atan2(*d[::-1]) - math.atan2(*e[::-1]), math.pi)) > .16: add(shapely.LineString(p[i0:i + 1]), math.atan2(*e[::-1])); i0 = i
for g in [Polygon(p[1]) for p in PIAZZA_POLYS] + [D['areas']['mercato']]:
    o = shapely.get_coordinates(shapely.oriented_envelope(g)); e, f = o[1] - o[0], o[2] - o[1]; add(g, math.atan2(*(e if np.hypot(*e) > np.hypot(*f) else f)[::-1]))
i = np.arange(n) * c + c / 2; X, Z = np.meshgrid(x0 + i, z0 + i); T = shapely.STRtree(G); q, k = T.query_nearest(shapely.points(X.ravel(), Z.ravel()), all_matches=False); M = np.zeros(n * n, np.uint8); M[q] = np.array(A, np.uint8)[k]
L = np.array([g.length for g in G[:-7]]); print('pieces', len(G), 'angle quarter by length', np.histogram(A[:-7], 12, (0, 255), weights=L)[0].astype(int)); d = f'{ROOT}/data/florence/streets'; z = gzip.compress(M.tobytes(), 9, mtime=0); open(d + '/dir.bin', 'wb').write(z); json.dump(dict(w=n, h=n, box=[x0, z0, n * c, n * c], bytes=len(z)), open(d + '/dir.json', 'w')); print('dir.bin', len(z))
