"""Direction of the paving courses: for every 2 m cell the axis of the nearest street piece, one value per piece. angle / 180 deg * 255 from east towards south. python3 tools/geo/streetdir.py"""
import sys, os, json, gzip, math, pickle, numpy as np, shapely
sys.path.insert(0, os.path.dirname(__file__))
from shapely.geometry import Polygon
from buildings import WORK, ROOT
from plan_florence import load
from ground import PIAZZA_POLYS
D = pickle.load(open(WORK + '/florence_plan.pkl', 'rb')); x0, z0, n, c = -1600, -1280, 1536, 2.; G, A = [], []
def add(g, a): G.append(g); A.append(round(math.degrees(a) % 180 / 180 * 255))
hull = D.get('ring_layout', D['ring']).buffer(60)
def pieces(p):
    i0 = 0
    for i in range(1, len(p)):                                                        # a new piece where the street really bends
        d = p[-1] - p[i] if i == len(p) - 1 else p[i + 1] - p[i]; e = p[i] - p[i0]
        if i == len(p) - 1 or abs(math.remainder(math.atan2(*d[::-1]) - math.atan2(*e[::-1]), math.pi)) > .16: add(shapely.LineString(p[i0:i + 1]), math.atan2(*e[::-1])); i0 = i
from ditch import circuit
from old_streets import CAM_LINES, CAM_ZONE
new = D['MV'].buffer(-4).union(CAM_ZONE); shapely.prepare(new)                          # quarters whose streets of today did not exist: their old lanes count instead
for r in load('florence', 'segment'):
    if r['subtype'] == 'road' and r['g'].geom_type == 'LineString' and r['g'].intersects(hull) and r.get('class') not in ('footway', 'steps', 'path', 'cycleway') and not new.contains(r['g'].interpolate(.5, normalized=True)): pieces(shapely.get_coordinates(r['g'].simplify(3.)))
for l in [l for l, _, _ in D['lanes']] + [c for _, c in CAM_LINES]: pieces(np.array(l, float))
for g in [Polygon(p[1]) for p in PIAZZA_POLYS] + [D['areas']['mercato']]:
    o = shapely.get_coordinates(shapely.oriented_envelope(g)); e, f = o[1] - o[0], o[2] - o[1]; add(g, math.atan2(*(e if np.hypot(*e) > np.hypot(*f) else f)[::-1]))
i = np.arange(n) * c + c / 2; X, Z = np.meshgrid(x0 + i, z0 + i); T = shapely.STRtree(G); q, k = T.query_nearest(shapely.points(X.ravel(), Z.ravel()), all_matches=False); M = np.zeros(n * n, np.uint8); M[q] = np.array(A, np.uint8)[k]
L = np.array([g.length for g in G[:-7]]); print('pieces', len(G), 'angle quarter by length', np.histogram(A[:-7], 12, (0, 255), weights=L)[0].astype(int)); d = f'{ROOT}/data/florence/streets'; z = gzip.compress(M.tobytes(), 9, mtime=0); open(d + '/dir.bin', 'wb').write(z); json.dump(dict(w=n, h=n, box=[x0, z0, n * c, n * c], bytes=len(z)), open(d + '/dir.json', 'w')); print('dir.bin', len(z))
# distance from every 1 m cell to the nearest wall at ground level, metres x 32, 0 inside a building: rooms over lanes and open halls do not count, the city wall does
W = [p['g'] for p in D['plots'] if p['kind'] not in ('arch', 'loggia') and D['ring'].buffer(200).intersects(p['g'])] + [circuit()[1].buffer(1.)]; T = shapely.STRtree(W); m = 3072; out = np.full(m * m, 255, np.uint8)
for a in range(0, m, 128):
    j, i = np.meshgrid(np.arange(a, a + 128), np.arange(m), indexing='ij'); p = shapely.points(x0 + i.ravel() + .5, z0 + j.ravel() + .5); (q, _), d_ = T.query_nearest(p, max_distance=8., return_distance=True, all_matches=False); out[a * m + q] = np.minimum(np.round(d_ * 32), 255)
z = gzip.compress(out.tobytes(), 9, mtime=0); open(d + '/wall.bin', 'wb').write(z); json.dump(dict(w=m, h=m, box=[x0, z0, m, m], bytes=len(z)), open(d + '/wall.json', 'w')); print('wall.bin', len(z), 'inside %.3f' % (out == 0).mean(), 'within 8 m %.3f' % (out < 255).mean())
# centre lines of the streets widened for the flight: nothing may hang or stand in the air there between 3 and 9 m. Read by whoever places carts, cloths and signs, and by the test flights
if D.get('flightways'): import flightways; json.dump(dict(clear=flightways.W, free=[3, 9], ways=[dict(name=k, line=[[round(float(v), 1) for v in q] for q in shapely.get_coordinates(a.simplify(.25))]) for k, a in D['flightways'].items()]), open(d + '/flightways.json', 'w'), separators=(',', ':'))
