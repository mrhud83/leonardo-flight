"""Six streets made wide enough to fly down: about 10 m clear between the fronts. Wish of the owner, NOT the state of 1505 (docs/GEO.md, "Streets widened for the flight").
Only ordinary houses give way. Palaces, churches, towers, the rows of the landmark builder and the line of the street stay; the axis bends softly round them.
Last step of plan_florence.py. On its own: python3 tools/geo/flightways.py  takes the plan as it was before (key plots_1505) and widens it again, in seconds."""
import os, sys, json, math, pickle, zlib, numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, box
from geo_io import polys

W = 10.6            # metres between the fronts
WAYS = [            # name, guide line (x east, z south)
    ('Via Larga and Via degli Spadai', [(171, -520), (-12, -188), (-17, -170), (-45, -56), (-48, -44)]),
    ('Corso degli Adimari', [(-45, 36), (-48, 52), (-52, 98), (-54, 175), (-56, 248), (-58, 321), (-59, 343), (-56, 392)]),
    ('Old Market, Calimala and Por Santa Maria', [(-119, 30), (-125, 50), (-125, 99), (-127, 221), (-127, 246), (-128, 357), (-131, 387), (-154, 424), (-175, 462), (-203, 514)]),
    ("Via de' Tornabuoni", [(-372, 62), (-374, 91), (-374, 177), (-373, 266), (-375, 307), (-393, 339), (-430, 402), (-438, 420)]),
    ('Via del Proconsolo', [(145, 50), (147, 58), (155, 178), (152, 244), (149, 276), (141, 321), (138, 340)]),
    ("Borgo de' Greci", [(123, 406), (135, 411), (191, 427), (263, 445), (364, 460), (380, 462)]),
]
ROWS = ('fa', 'fb', 'fc')
OWN = ('Palazzo Tornabuoni',)          # old_streets.py had carried its front 5 m out; it goes back to where the real front stands today
MODELS = [box(-73.5, 29, -51.5, 44.5)]          # the Bigallo and its houses, built with the landmarks

MARKS = {str(r)[:8] for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/florence/landmarks/index.json'))).values() for r in e['replaces'] if isinstance(r, str)}          # blocks that a landmark model stands on


def is_fixed(p): return p['id'][:8] in MARKS and p['name'] not in OWN or p['kind'] not in ('house', 'arch') and p['name'] not in OWN or (p['id'][:2] in ROWS and p['id'].endswith('-row')) or bool(p.get('river'))


def axis(line, FT, FG, HT, HG, h):
    """the line that stays h from everything fixed, takes least from the houses and bends softly"""
    L = LineString(line); S = np.linspace(0, L.length, max(int(L.length / 2), 8) + 1); P = shapely.get_coordinates(L.interpolate(S)); U = np.gradient(P, axis=0); k = np.ones(13) / 13
    U = np.column_stack([np.convolve(np.pad(U[:, i], 6, mode='edge'), k, 'valid') for i in (0, 1)]); U /= np.hypot(*U.T)[:, None]; N = np.column_stack([-U[:, 1], U[:, 0]]); O = np.arange(-11, 11.01, .5)
    def gap(T, G, q):
        pt = shapely.points(q.reshape(-1, 2)); d = np.full(len(pt), 99.); a, b = T.query_nearest(pt, max_distance=14, all_matches=False); d[a] = shapely.distance(pt[a], G[b]); return d.reshape(q.shape[:-1])
    Q = P[:, None] + N[:, None] * O[None, :, None]; C = 60 * np.maximum(0, h + .1 - gap(FT, FG, Q)) ** 2 + np.maximum(0, h - gap(HT, HG, Q)) + .004 * O ** 2; step = 22 * (O[:, None] - O[None]) ** 2; B = np.zeros(C.shape, int); A = C[0].copy()
    for i in range(1, len(S)): t = A[:, None] + step; B[i] = t.argmin(0); A = t.min(0) + C[i]
    j = int(A.argmin()); o = []
    for i in range(len(S) - 1, -1, -1): o.append(O[j]); j = B[i][j]
    o = np.array(o[::-1]); k = np.hanning(17)[1:-1]; k /= k.sum(); R = P + N * o[:, None]; R = np.column_stack([np.convolve(np.pad(R[:, i], 7, mode='reflect', reflect_type='odd'), k, 'valid') for i in (0, 1)]); return LineString(R)


def apply(plots, w=W, log=print):
    plots = [dict(p) for p in plots]; fix = [p['g'] for p in plots if is_fixed(p)] + MODELS; FG = np.array(fix, object); HG = np.array([p['g'] for p in plots if p['kind'] != 'arch' and not is_fixed(p)], object); FT, HT = shapely.STRtree(FG), shapely.STRtree(HG); lines = {}
    for name, line in WAYS:
        A = axis(line, FT, FG, HT, HG, w / 2); lines[name] = A; C = A.buffer(w / 2, cap_style=2); wide = A.buffer(w / 2 + 1, cap_style=2); n = gone = arch = 0; taken = 0.; out = []; rest = []
        for p in plots:
            if not p['g'].intersects(wide): out.append(p); continue
            if p['kind'] == 'arch' and p['g'].intersection(C).area > 1: arch += 1; continue
            if is_fixed(p) or p['kind'] == 'arch' or not p['g'].intersects(C): out.append(p); continue
            c = p['g'].centroid; u = (zlib.crc32(b'%d,%d' % (round(c.x), round(c.y))) & 255) / 255; cut = p['g'].difference(A.buffer(w / 2 + .42 * u * u, cap_style=2)); n += 1
            for g in polys(cut.buffer(-.6, join_style=2).buffer(.6, join_style=2).intersection(cut)):
                g = g.simplify(.3)
                if g.area < 26 or g.buffer(-1.7).is_empty: rest.append(g); continue
                out.append({**p, 'g': g})
            taken += p['g'].area - cut.area
        for g in rest:          # too thin for a house: goes to the one behind it
            b = max((q for q in out if q['kind'] == 'house' and not is_fixed(q) and q['g'].distance(g) < .5), key=lambda q: q['g'].buffer(.5).intersection(g).area, default=None)
            if b is None or g.area < 3: gone += 1; continue
            m = max(polys(shapely.union(b['g'].buffer(.3, join_style=2), g.buffer(.3, join_style=2)).buffer(-.3, join_style=2)), key=lambda q: q.area).difference(C); b['g'] = max(polys(m), key=lambda q: q.area).simplify(.25)
        plots = out; s = shapely.get_coordinates(A.interpolate(np.arange(0, A.length, 2))); G = np.array([p['g'] for p in plots if p['kind'] != 'arch'] + MODELS, object); T = shapely.STRtree(G); t = np.gradient(s, axis=0); t /= np.hypot(*t.T)[:, None]; m = np.column_stack([-t[:, 1], t[:, 0]]); free = []
        for q, v in zip(s, m):
            d = 0
            for sg in (1, -1): r = LineString([q, q + sg * v * 15]); i = T.query(r, 'intersects'); d += min((shapely.distance(Point(*q), shapely.intersection(G[k], r)) for k in i), default=15)
            free.append(d)
        free = np.array(free); bad = [tuple(s[i].round().astype(int)) + (round(free[i], 1),) for i in np.flatnonzero(free < w - .9)]
        log('flight street %-42s %3.0f m  clear median %.1f least %.1f  houses cut %d, thin rests dropped %d, arches off %d, ground taken %.0f m2%s' % (name, A.length, np.median(free), free.min(), n, gone, arch, taken, '  TIGHT ' + str(bad[:12]) if bad else ''))
    return plots, lines


if __name__ == '__main__':
    f = os.environ.get('PLAN_OUT', '/home/user/data/geo/work/florence_plan.pkl'); D = pickle.load(open(f, 'rb')); D.setdefault('plots_1505', D['plots']); D['plots'], D['flightways'] = apply(D['plots_1505'])
    if '-n' not in sys.argv: pickle.dump(D, open(f, 'wb'))
    print('plots', len(D['plots_1505']), 'now', len(D['plots']))
