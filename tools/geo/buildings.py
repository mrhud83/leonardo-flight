"""Plots -> compact building records (footprint rings, party walls, convex roof cells with real eave planes). The browser worker builds every level of
detail from these records (src/world/worker.js), so the files stay small and all levels agree.   usage: python3 buildings.py florence
Record layout: docs/GEO.md, "Tile format"."""
import sys, os, pickle, json, gzip, struct, math, zlib
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, split
from shapely import affinity
from scipy.ndimage import map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from massing import street_roof, wings
from geo_io import polys
WORK = '/home/user/data/geo/work'; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
TILE = 256.0
KIND = {k: i for i, k in enumerate(['house', 'palazzo', 'church', 'convent', 'tower', 'farm', 'villa', 'barn', 'shed', 'dovecote', 'loggia', 'arch'])}
SRC = {k: i for i, k in enumerate(['osm', 'split', 'mercato', 'uffizi', 'infill', 'street fill', 'hill', 'podere', 'borgo', 'gate'])}
EAVE, GABLE, PARTY, GUTTER = 0, 1, 2, 3        # roof cell edge: overhanging eave | gable with verge | wall against a neighbour or a cut (no plane) | eave plane without overhang


def h01(*a): return (zlib.crc32(struct.pack('<%dq' % len(a), *[int(v) for v in a])) & 0xffffff) / 0x1000000


def ring_ccw(c, ccw=True):
    a = .5 * np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]); return c if (a > 0) == ccw else c[::-1]


def corners(c):
    """signed turn at each vertex (radians), + = convex for a counter clockwise ring"""
    a = c - np.roll(c, 1, 0); b = np.roll(c, -1, 0) - c; return np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))


def obb(p):
    c = shapely.get_coordinates(shapely.oriented_envelope(p)); a, b = c[1] - c[0], c[2] - c[1]; la, lb = np.hypot(*a), np.hypot(*b); m = c[:4].mean(0)
    return (m, a / la, la, lb) if la >= lb else (m, b / lb, lb, la)


def decompose(p, depth=0):
    """recursive cuts from inward corners along one of the two walls that meet there; returns [(polygon, [chords])]"""
    def rest(p):                                                                          # nothing sensible to cut: the hull if it is close, else triangles, never a roof over a court
        h = p.convex_hull
        if not p.interiors and h.area < p.area * 1.025: return [h]
        try: return [q for q in polys(shapely.constrained_delaunay_triangles(p)) if q.area > .5]
        except Exception: return [h]
    if depth > 60: return rest(p)
    if p.interiors:                                                                       # through the middle of the largest court, along the block
        h = Polygon(max(p.interiors, key=lambda r: Polygon(r).area)); c = np.array(h.centroid.coords[0]); _, u, la, lb = obb(h); _, U, _, _ = obb(p); u = u if la > lb * 1.25 else U
        parts = [q for q in polys(split(p, LineString([c - u * 900, c + u * 900]))) if q.area > .05]
        if len(parts) > 1: return [r for q in parts for r in decompose(q, depth + 1)]
        return rest(p)
    best = None
    for k, ring in enumerate([p.exterior] + list(p.interiors)):
        c = ring_ccw(shapely.get_coordinates(ring)[:-1], k == 0); t = corners(c)
        for i in np.nonzero(t < -.21)[0]:
            v = c[i]
            for w in (c[i - 1], c[(i + 1) % len(c)]):
                d = v - w; L = np.hypot(*d)
                if L < .3: continue
                d /= L; ray = LineString([v + d * .02, v + d * 400]).intersection(p); seg = ray if ray.geom_type == 'LineString' else min((g for g in getattr(ray, 'geoms', []) if g.geom_type == 'LineString'), key=lambda g: g.distance(Point(v)), default=None)
                if seg is None or seg.is_empty or seg.distance(Point(v)) > .1: continue
                ln = seg.length; score = ln - .35 * min(L, 12) + (4 if ln < 1 else 0)
                if best is None or score < best[0]: best = (score, v, d, ln, w)
    if best is None: return rest(p)
    _, v, d, ln, w = best
    parts = [q for q in polys(split(p, LineString([v - d * .05, v + d * (ln + .05)]))) if q.area > .05]
    if len(parts) < 2: parts = [q for q in polys(split(p, LineString([v - d * 500, v + d * 500]))) if q.area > .05]
    if len(parts) < 2: return rest(p)
    return [r for q in parts for r in decompose(q, depth + 1)]


def ranges(q, cap):
    """a cell too deep for one pair of slopes becomes parallel ranges with valleys between, as deep blocks were really roofed"""
    m, u, la, lb = obb(q); n = math.ceil(lb / cap)
    if n < 2: return [q]
    v = np.array([-u[1], u[0]]); out = [q]
    for k in range(1, n):
        o = m + v * (k / n - .5) * lb; ln = LineString([o - u * la, o + u * la]); out = [r for g in out for r in polys(split(g, ln)) if r.area > .5]
    return out


def simplify_cover(gs, tol):
    g = np.array(gs)
    try: s = shapely.coverage_simplify(g, tol)
    except Exception as e: print('coverage simplify:', e); s = np.array([q.simplify(tol * .5) for q in g])
    return [max(polys(b if b.is_valid else b.buffer(0)), key=lambda q: q.area, default=a) for a, b in zip(g, s)]


# finishes: rows of FLORENCE in src/world/materials/wall.js. (row, weight)
PAL = {'house': ((0, 7), (1, 8), (2, 9), (3, 12), (4, 8), (5, 9), (6, 7), (7, 9), (8, 9), (9, 11), (12, 6), (13, 2.5), (15, 9)), 'palazzo': ((10, 24), (11, 14), (8, 22), (14, 7), (0, 8), (1, 6), (4, 8), (7, 9)), 'tower': ((7, 60), (9, 25), (11, 15)),
       'church': ((9, 45), (7, 25), (11, 12), (4, 10), (0, 8)), 'convent': ((0, 35), (4, 25), (3, 20), (9, 20)), 'farm': ((9, 36), (3, 19), (2, 20), (5, 20), (1, 5)), 'villa': ((0, 30), (1, 25), (4, 20), (13, 10), (15, 15))}
# houses inside the walls by age (0 before about 1330, 1 14th century, 2 15th century, 3 redone lately) and standing (0 poor, 1 ordinary, 2 well off): about one in three shows bare stone or brick, little white
HOUSE = {0: ((9, 30), (7, 14), (12, 12), (5, 16), (3, 12), (2, 7), (15, 5), (8, 4)), 1: ((8, 17), (7, 13), (9, 12), (12, 9), (3, 12), (2, 11), (5, 8), (15, 9), (4, 6), (6, 3)),
         2: ((8, 19), (7, 11), (12, 7), (9, 5), (4, 13), (2, 12), (15, 11), (6, 7), (1, 7), (3, 6), (14, 2)), 3: ((8, 15), (7, 6), (12, 5), (4, 14), (15, 15), (1, 15), (6, 9), (2, 9), (0, 7), (13, 3), (14, 2))}


def standing(out, mid):
    """age and standing of every house, upper four bits of the palette byte: palette | standing << 4 | age << 6. Estimates: rich on the trade streets and squares, poor on lanes and courts and far out"""
    n = np.zeros((4, 4), int); stone = tot = 0
    for o in out:
        p = o['p']; c = p['g'].centroid; sd = (round(c.x * 4), round(c.y * 4)); k = p['kind']; r, q = h01(*sd, 31), h01(*sd, 32); far = min(c.distance(mid) / 900., 1.)
        if k in ('palazzo', 'church', 'loggia', 'convent') or k == 'tower': st, ag = 3, (0 if k == 'tower' else 1 + (r > .55))
        elif k != 'house' or p['src'] in ('hill', 'podere', 'borgo'): st, ag = (2 if k == 'villa' else 0), int(r * 3)
        else:
            st = 0 if o['style'] == VICOLO else 2 if o['style'] == BOTTEGA and q < .6 else 1 + (q > .80 + .15 * far); old = .34 - .16 * far; ag = 0 if r < old else 1 if r < old + .34 else 2 if r < old + .34 + .24 else 3; ag = min(ag, 2) if st == 0 else ag
            L = HOUSE[ag]; t = h01(*sd, 33) * sum(w for _, w in L)
            for i, w in L:
                t -= w
                if t <= 0: break
            if st == 0 and i in (14, 13, 0): i = 5
            o['pal'] = i; tot += 1; stone += i in (7, 9, 12)
        n[st, ag] += 1; o['pal'] = o['pal'] & 15 | int(st) << 4 | int(ag) << 6
    # no two houses side by side in one colour: the next one takes another plaster. Families as hueFamily() in src/world/materials/wall.js
    FAM = [0, 1, 1, 3, 2, 4, 2, 5, 0, 6, 7, 8, 9, 0, 0, 1]; HS = [o for o in out if o['p']['kind'] == 'house' and 'n' in o['p'] and not o['p'].get('wing')]; G = np.array([o['p']['g'] for o in HS], object); T = shapely.STRtree(G); moved = 0; M = 0xffffffff
    def hash3(a, b, c):
        h = ((a * 0x9E3779B1) ^ ((b + 0x7F4A7C15) * 0x85EBCA6B) ^ ((c + 0x165667B1) * 0xC2B2AE35)) & M; h = (h ^ h >> 15) * 0x2C1B3C6D & M; h = (h ^ h >> 12) * 0x297A2D39 & M; return h ^ h >> 15
    def seed_(o):                                                                                   # seed of the front wall: wallSeed() in worker-geo.js
        R = o['rings'][0]; d = np.roll(R[:, :2], -1, 0) - R[:, :2]; m = -np.array(o['p']['n'], float); s = np.where(R[:, 2] == 0, d[:, 1] * m[0] - d[:, 0] * m[1], -9.); return (o['seed'] + int(np.argmax(s)) * 131) & 65535
    fam = lambda o, pal: [0, 1, 1, 2, 3][min(4, int((hash3(o['sf'] & 0xff7f, 78, 2) & 255) / 255 * 5))] if pal == 8 else FAM[pal]
    for o in HS: o['sf'] = seed_(o); o['fam'] = fam(o, o['pal'] & 15)
    N_ = [[HS[j] for j in T.query(g, predicate='dwithin', distance=.4) if j != i] for i, g in enumerate(G)]
    for _ in range(3):
        for o, N in zip(HS, N_):
            bad = sum(q['fam'] == o['fam'] for q in N)
            if bad < (2 if o['fam'] > 4 else 1): continue
            c = o['p']['g'].centroid; near = {q['fam'] for q in N}; L = [(i, w) for i, w in HOUSE[o['pal'] >> 6 & 3] if i in (0, 1, 2, 3, 4, 5, 6, 15) and FAM[i] not in near] or [(i, 1) for i in (1, 2, 3, 4, 5, 6, 15) if FAM[i] not in near]
            if not L: continue
            t = h01(round(c.x * 4), round(c.y * 4), 34) * sum(w for _, w in L)
            for i, w in L:
                t -= w
                if t <= 0: break
            o['pal'] = o['pal'] & 0xf0 | i; o['fam'] = FAM[i]; moved += 1
    pairs = sum(len(N) for N in N_) / 2; same = sum(q['fam'] == o['fam'] for o, N in zip(HS, N_) for q in N) / 2; print('house fronts', len(HS), 'recoloured', moved, 'next-door pairs', int(pairs), 'of one colour', int(same)); stone = sum(o['pal'] & 15 in (7, 9, 12) for o in out if o['p']['kind'] == 'house' and o['p']['src'] not in ('hill', 'podere', 'borgo'))
    print('standing x age', n.tolist(), 'bare stone or brick %.2f of houses' % (stone / max(tot, 1)))


def palette(k, r):
    L = PAL.get(k) or PAL['farm']; t = r * sum(w for _, w in L)
    for i, w in L:
        t -= w
        if t <= 0: return i
    return L[-1][0]


class Terrain:
    def __init__(s, city): s.T = np.load(f'{WORK}/{city}_terrain.npz'); s.n = [k[:-2] for k in s.T.files if k.endswith('_h')]; s.L = [tuple(s.T[f'{n}_{k}'] for k in 'xzhs') for n in s.n]
    def __call__(s, x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); r = np.full(x.shape, np.nan)
        for gx, gz, h, c in s.L:
            ok = np.isnan(r) & (x >= gx[0]) & (x <= gx[-1]) & (z >= gz[0]) & (z <= gz[-1])
            if ok.any(): r[ok] = map_coordinates(h, [(z[ok] - gz[0]) / c, (x[ok] - gx[0]) / c], order=1)
        return r


def cell_info(q, EXT, F, free_edges, tol=.15):
    c = ring_ccw(shapely.get_coordinates(q.exterior)[:-1]); L = np.hypot(*(np.roll(c, -1, 0) - c).T); c = c[L > .04]; m, u, la, lb = obb(q); e = []
    for a, b in zip(c, np.roll(c, -1, 0)):
        M = Point((a + b) / 2); t = 'cut'
        if EXT.distance(M) < tol: t = 'party'
        if F is not None and free_edges[F.nearest(M)].distance(M) < tol: t = 'free'
        e.append(t)
    return [q, c, e, m, u, la, lb]


# storeys by kind and place. centre distance is measured from the Mercato Vecchio, where the houses stood tallest. Method and sources: docs/GEO.md
def height(p, core, ring, mid):
    if p.get('F0') and (p.get('wing') or p['id'][:2] in ('fa', 'fb')): return (p['F0'], p['H0']) if p.get('wing') else (3, 13.4)     # the row of 1388-90 on the cathedral square was built to one height
    if p.get('F0'):                                                              # neighbours differ; about one house in five keeps the eaves line of the row it was built in
        c = p['g'].centroid; sd = (round(c.x * 4), round(c.y * 4)); a = h01(*sd, 21); b = h01(*sd, 22)
        if a < .20: return p['F0'], p['H0']
        F = int(np.clip(p['F0'] + (-2 if b < .07 else -1 if b < .30 else 0 if b < .68 else 1 if b < .95 else 2), 2, 5)); return F, F * (2.95 + .95 * h01(*sd, 23)) + .25 + 1.1 * h01(*sd, 24)
    if p.get('H0'): return (1 if p['src'] == 'gate' else {'tower': 5, 'palazzo': 2}.get(p['kind'], 1 + (p['H0'] > 6.2))), p['H0']
    g = p['g']; c = g.centroid; k = p['kind']; a = g.area; sd = (round(c.x * 4), round(c.y * 4)); u, v, w = h01(*sd, 1), h01(*sd, 2), h01(*sd, 3); d = c.distance(mid)
    inc = core.contains(c); fh = 2.6 + 1.5 * u
    if k == 'house':
        if p['src'] in ('borgo',) : F = 2 if v < .85 else 3
        elif inc: F = 2 + int(v * 1.6 + max(0, 1 - d / 900) * 1.5 + .25); F = min(F, 5)
        elif ring.contains(c): F = 2 if v < .62 else 3
        else: F = 2 if v < .75 else 3
        if a < 32: F = max(1, F - 1)
        if p.get('river'): F = int(np.clip(2 + v * 2.7, 2, 4))
        if p.get('floors'): F = int(np.clip(round(.55 * F + .45 * (p['floors'] - (1 if p['floors'] > 3 else 0))), 1, 5))           # today's count, less the storey usually added since
        if p.get('wing'): F = max(1, min(F, 1 + int(v * v * 3.4)))
        elif h01(*sd, 14) < .07: F += 1
        H = F * fh + .3 + 1.2 * w
    elif k == 'palazzo': F = 3; H = 13.5 + 6.5 * v + min(3, a / 700); H = H if inc else H * .82
    elif k == 'church': F = 1; H = 7.5 + min(12, math.sqrt(a) * .28) + 2.5 * v
    elif k == 'convent': F = 2; H = 8 + 3 * v
    elif k == 'tower': F = 6 + int(v * 3); H = 19 + 17 * v * v + 3 * w
    elif k == 'farm': F = 2; H = 5.6 + 1.6 * v
    elif k == 'villa': F = 2 + (v > .6); H = 8 + 4 * v
    elif k == 'barn': F = 1; H = 4.4 + v
    elif k == 'shed': F = 1; H = 2.6 + 1.2 * v
    elif k == 'dovecote': F = 3; H = 9 + 2.6 * v
    else: F = 1; H = 5.2
    return F, H


def main(city):
    D = pickle.load(open(f'{WORK}/{city}_plan.pkl', 'rb')); P = D['plots']; ground = Terrain(city); core, ring = D['core'], D.get('ring_layout', D['ring']); mid = D['MV'].centroid if 'MV' in D else Point(0, 0)
    inside = [i for i, p in enumerate(P) if p['kind'] != 'arch' and p['src'] != 'gate' and ring.buffer(5).contains(p['g'].centroid)]; g0 = [P[i]['g'] for i in inside]
    for i, q in zip(inside, simplify_cover(g0, .35)): P[i]['g'] = q
    for p in P:
        if p['g'].area > 9 and (p.get('F0') or not p.get('H0')): p['g'] = p['g'].simplify(.12)
    P = [p for p in P if p['g'].geom_type == 'Polygon' and (p['g'].area > 9 or p['kind'] == 'arch' or p['src'] == 'gate')]
    # broad blocks without a mapped court: every deep house and convent had one, for light and rain water (labelled fill)
    nc = 0
    for p in P:
        g = p['g']
        if p['kind'] in ('tower', 'loggia', 'church', 'barn', 'shed', 'arch') or g.area < 420: continue
        for _ in range(6):
            r = shapely.maximum_inscribed_circle(g); rad = r.length
            if rad < 12.2: break
            c = Point(r.coords[0]); m, u, la, lb = obb(g); a = math.degrees(math.atan2(u[1], u[0])); half = rad * .707; w = max(half - (6.5 if p['kind'] != 'convent' else 5.2), 2.6); l = min(w * 2.4, max(w, la * .5 - 8)) if la > lb * 1.4 else w; hole = affinity.rotate(box(c.x - l, c.y - w, c.x + l, c.y + w), a, origin=(c.x, c.y)); keep = g.buffer(-4.2, join_style='mitre'); hole = max(polys(hole.intersection(keep)), key=lambda q: q.area, default=None)
            if hole is None or hole.area < 20: break
            q = g.difference(hole.simplify(.3))
            if q.geom_type != 'Polygon': break
            g = q; nc += 1
        p['g'] = g
    print('courts opened in broad blocks', nc)
    G = np.array([p['g'] for p in P]); tree = shapely.STRtree(np.array([Point() if p['kind'] == 'arch' else p['g'] for p in P])); out = []; cen = shapely.get_coordinates(shapely.centroid(G)); shapely.prepare(core)
    nt = 0
    for p in P:                                                                                      # towers cut down after 1250 and lived in: on record as a practice, which houses is invented
        if p['kind'] == 'house' and 'n' in p and not p.get('wing') and 24 < p['g'].area < 88 and p['id'][:2] not in ('fa', 'fb', 'ca', 'cb', 'cc') and OLD.contains(p['g'].centroid):
            c = p['g'].centroid; sd = (round(c.x * 4), round(c.y * 4))
            if h01(*sd, 25) < .035: p['kind'] = 'tower'; p['roofed'] = True; p['H0'] = 15 + 10 * h01(*sd, 26); p.pop('F0', None); nt += 1
    print('cut-down towers among the houses', nt)
    for i, p in enumerate(P): p['F'], p['H'] = height(p, core, ring, mid); p['base'] = p['y0'] if 'y0' in p else float(np.median(ground(*(np.array(p['foot'])[:, None] if 'foot' in p else shapely.get_coordinates(p['g'].exterior).T))))
    for _ in range(2):                                                                               # eaves of neighbours at least 0.3 m apart; the uniform row on the cathedral square stays level
        nud = 0
        for i, p in enumerate(P):
            if p['kind'] != 'house' or 'n' not in p or p.get('wing') or p['id'][:2] in ('fa', 'fb', 'fc'): continue
            J = [j for j in tree.query(G[i], predicate='dwithin', distance=.15) if j != i and P[j]['kind'] == 'house' and 'n' in P[j] and not P[j].get('wing')]; near = [P[j]['H'] for j in J]
            if any(abs(h - p['H']) < .3 for h in near): p['H'] = min((p['H'] + d for d in np.arange(-1.2, 1.25, .1) if all(abs(h - p['H'] - d) >= .3 for h in near)), key=lambda h: abs(h - p['H']), default=p['H']); nud += 1
    print('eaves moved off the line of a neighbour, last pass', nud)
    nparty = nfree = 0; cells_n = 0
    for i, p in enumerate(P):
        if p['kind'] == 'arch':                                                                      # one ring: edges 0 and 2 are the open ends; y is the springing of the arch, H goes up from there
            c = ring_ccw(shapely.get_coordinates(p['g'].exterior)[:-1]); e = c[1] - c[0]; c = np.roll(c, -1, 0) if abs(e @ np.array(p['dir'])) / np.hypot(*e) > .7 else c; y = p['base'] + p['lift']; h = y + p['H']; gate = p['src'] == 'gate'; sd = (round(cen[i, 0] * 4), round(cen[i, 1] * 4))
            out.append(dict(p=p, rings=[np.column_stack([c, [0, h, 0, h]])], cells=[(c, [EAVE, PARTY, EAVE, PARTY])], pitch=0. if gate else .29, style=0 if gate else 1, seed=int(h01(*sd, 7) * 65535), pal=7 if gate else palette('house', h01(*sd, 8)), flat=gate, c=cen[i], y=y)); cells_n += 1; continue
        g = shapely.geometry.polygon.orient(p['g']); nb = [j for j in tree.query(g.buffer(1.2)) if j != i and (p.get('jet') or not P[j].get('jet'))]; rings = []; free_edges = []
        eave = p['base'] + p['H']
        for k, r in enumerate([g.exterior] + list(g.interiors)):
            c = ring_ccw(shapely.get_coordinates(r)[:-1], k == 0); keep = np.hypot(*(np.roll(c, -1, 0) - c).T) > .05; c = c[keep]; pts = []
            if len(c) < 3: continue
            for a, b in zip(c, np.roll(c, -1, 0)):                                      # split each wall where neighbours start and stop
                d = b - a; L = np.hypot(*d); d = d / L; n = np.array([d[1], -d[0]]); off = LineString([a + n * .5 + d * min(.3, L * .2), b + n * .5 - d * min(.3, L * .2)]); iv = []
                for j in nb:
                    if G[j].distance(off) > 0: continue
                    s = off.intersection(G[j]); 
                    for q in ([s] if s.geom_type == 'LineString' else getattr(s, 'geoms', [])):
                        if q.geom_type == 'LineString' and q.length > .25 * min(L, 3): t = sorted(((np.asarray(e) - a) @ d for e in (q.coords[0], q.coords[-1]))); iv.append((t[0], t[1], P[j]['base'] + P[j]['H']))
                iv.sort(); t = 0.; seg = []; least = .15 if p.get('river') or any(P[j].get('river') for j in nb) else .55
                for t0, t1, h in iv:
                    if t0 - t > least: seg.append((t, t0, 0.))
                    else: t0 = t
                    if t1 > t0 + .3: seg.append((t0, t1, h)); t = t1
                if L - t > least or not seg: seg.append((t, L, 0.))
                elif seg: seg[-1] = (seg[-1][0], L, seg[-1][2])
                for t0, t1, h in seg:
                    pts.append((*(a + d * t0), h)); (free_edges if h == 0 else []).append(LineString([a + d * t0, a + d * t1]))
                    if h: nparty += t1 - t0
                    else: nfree += t1 - t0
            rings.append(np.array(pts))
        if not rings: continue
        # roof cells
        sd = (round(cen[i, 0] * 4), round(cen[i, 1] * 4)); k = p['kind']; pit = math.tan(math.radians(13 + 12 * h01(*sd, 9) ** 1.2 if k in ('house', 'farm') else 15.5 + 5 * h01(*sd, 9))); pit = p.get('pit', pit); flat = k == 'tower' and (p['src'] == 'gate' or not p.get('roofed') and h01(*sd, 4) < .5); cells = []
        parts = decompose(Polygon(shapely.get_coordinates(g.exterior), [shapely.get_coordinates(h) for h in g.interiors])); parts = [r for q in parts for r in ranges(q, 23 if k == 'church' else 11. if k in ('palazzo', 'convent') else 14.5)]; parts = [shapely.geometry.polygon.orient(q.simplify(.05)) for q in parts if q.area > .8]
        F = shapely.STRtree(free_edges) if free_edges else None; EXT = g.boundary
        info = []
        for q in parts:
            info.append(cell_info(q, EXT, F, free_edges))
        if 'u' in p:                                                                              # street house: ridge along the street
            hull = g.convex_hull
            if not g.interiors and hull.area < g.area * 1.07: info = [cell_info(shapely.geometry.polygon.orient(hull.simplify(.15)), EXT, F, free_edges, .9)]
            for q, c, e, *_ in info:
                ty = [{'E': EAVE, 'G': GABLE, 'P': PARTY, 'V': GUTTER}[t] for t in street_roof(p, c, [t == 'free' for t in e], None)]
                if not any(t in (EAVE, GUTTER) for t in ty): ty[int(np.argmin(((c + np.roll(c, -1, 0)) / 2) @ np.array(p['n'])))] = GUTTER
                cells.append((c, ty)); cells_n += 1
            info = []
        if 'u' not in p and k in ('palazzo', 'convent', 'house', 'villa') and not flat and g.area > 60 and (len(info) > 5 or any(len(v[1]) == 3 and v[0].area > 7 for v in info)):
            info = []; g_ = Polygon(shapely.get_coordinates(g.exterior), [shapely.get_coordinates(h) for h in g.interiors])
            for w_, u_, n_ in wings(g_, float(np.clip(math.sqrt(g.area) * .42, 6.5, 11.))):
                for q in decompose(shapely.geometry.polygon.orient(w_)):
                    if q.area < 1.2: continue
                    q, c, e, *_ = cell_info(shapely.geometry.polygon.orient(q.simplify(.05)), EXT, F, free_edges); ty = [{'E': EAVE, 'G': GABLE, 'P': PARTY, 'V': GUTTER}[t] for t in street_roof(dict(u=u_, n=n_, g=g_), c, [t == 'free' for t in e], None)]
                    if not any(t in (EAVE, GUTTER) for t in ty): ty[int(np.argmin(((c + np.roll(c, -1, 0)) / 2) @ n_))] = GUTTER
                    cells.append((c, ty)); cells_n += 1
        for q, c, e, m, u, la, lb in info:
            n = len(c); dv = np.roll(c, -1, 0) - c; L = np.hypot(*dv.T); al = np.abs(dv @ u) / np.maximum(L, 1e-6); side = al > .7; ty = [PARTY] * n; fr = [t == 'free' for t in e]
            fl = [j for j in range(n) if fr[j] and side[j] and L[j] > 1]; fs = [j for j in range(n) if fr[j] and not side[j] and L[j] > 1]; rt = h01(*sd, 15); hip = h01(*sd, 5) < (.24 if k == 'house' else .5 if k in ('palazzo', 'villa', 'convent') else .12); ext = None
            if k in ('house', 'farm') and rt < .24 and len(fs) and la < lb * 1.7 and len(info) == 1: side = ~side; fl, fs = fs, fl; la, lb = lb, la                      # ridge across instead of along
            if k in ('house', 'farm', 'shed') and .24 < rt < (.62 if p.get('wing') else .42) and len(fl + fs) and min(la, lb) < 8.6 and len(info) < 3:                # one slope only, towards the street, the court or the side
                E_ = fl if len(fl) and (lb < 8.6) else fs; j0 = E_[int(h01(*sd, 16) * len(E_) * .999)]
                for j in range(n): ty[j] = EAVE if j == j0 else GABLE if fr[j] else PARTY
            elif k in ('tower', 'dovecote') or (la < lb * 1.18 and len(fl) and len(fs) and hip):
                for j in range(n): ty[j] = EAVE if fr[j] else GUTTER if e[j] == 'party' and k != 'house' else PARTY
            elif fl:
                for j in range(n):
                    if fr[j]: ty[j] = EAVE if side[j] or hip else GABLE
                    elif side[j] and lb > 5.5: ty[j] = GUTTER                                   # the far long side: ridge in the middle, water to both sides
            elif fs:
                mono = len(fs) == 2 and la < 10.5 and h01(*sd, 11) < .3                              # one slope only, to the court or to the street
                for j in range(n):
                    if fr[j]: ty[j] = GABLE if mono and j == fs[h01(*sd, 12) < .35] else EAVE
                    elif not side[j] and la > 7.5: ty[j] = GUTTER
                    elif side[j] and (la > 24 or e[j] == 'cut' and lb > 7): ty[j] = GUTTER
            else:
                for j in range(n):
                    if side[j]: ty[j] = GUTTER
            if k in ('barn', 'shed') and len(fl) > 1 and k == 'shed': ty[fl[1]] = GABLE
            if not any(t in (EAVE, GUTTER) for t in ty): ty[int(np.argmax(L))] = GUTTER
            # an arm that ends on a cut runs on into the main roof, so that the two meet in a true valley
            cuts = [j for j in range(n) if e[j] == 'cut' and not side[j] and ty[j] == PARTY]
            for j in cuts:
                others = [w for w in info if w[0] is not q and w[0].distance(Point((c[j] + c[(j + 1) % n]) / 2)) < .1]
                if others:
                    w = max(others, key=lambda w: w[0].area); cross = abs(w[4] @ u) < .5
                    if cross and w[0].area > .6 * q.area:
                        ov = min(lb * .5, w[6] * .5); a, b = c[j], c[(j + 1) % n]; c = c.copy(); c[j] = a + (a - c[j - 1]) / max(np.hypot(*(a - c[j - 1])), 1e-6) * ov; bb = c[(j + 2) % n]; c[(j + 1) % n] = b + (b - bb) / max(np.hypot(*(b - bb)), 1e-6) * ov
                        if Polygon(c).is_valid and Polygon(c).equals(Polygon(c).convex_hull) is False: c = ring_ccw(c)
            cells.append((c, ty)); cells_n += 1
        if k != 'church':                                                                          # no cell may climb far above its eaves: a wedge drains over its longest side too
            for c, ty in cells:
                for _ in range(3):
                    d = np.roll(c, -1, 0) - c; L = np.maximum(np.hypot(*d.T), 1e-6); nn = np.column_stack([-d[:, 1], d[:, 0]]) / L[:, None]; dr = [j for j in range(len(c)) if ty[j] in (EAVE, GUTTER)]; pa = [j for j in range(len(c)) if ty[j] == PARTY]
                    up = np.min([np.abs((c - c[j]) @ nn[j]) for j in dr], axis=0)
                    if up.max() * pit < (4.4 if k in ('palazzo', 'convent') else 3.4) or not pa: break
                    ty[max(pa, key=lambda j: L[j])] = GUTTER
        st = {'house': 1, 'palazzo': 2, 'church': 7, 'convent': 1, 'tower': 7, 'farm': 6, 'villa': 6, 'barn': 6, 'shed': 6, 'dovecote': 6, 'loggia': 0}[k] if p['src'] != 'gate' else 0
        out.append(dict(p=p, rings=rings, cells=cells, pitch=0. if flat else pit, style=st, seed=int(h01(*sd, 7) * 65535), pal=7 if p['src'] == 'gate' or p.get('roofed') and k == 'tower' else palette(k, h01(*sd, 8)), flat=flat, c=cen[i], y=p['base']))
        if i % 4000 == 0: print(i, len(P), flush=True)
    pickle.dump([(Polygon(shapely.get_coordinates(o['p']['g'].exterior), [shapely.get_coordinates(h) for h in o['p']['g'].interiors]), o['y'] + o['p']['H'] + 1.) for o in out if o['p']['kind'] != 'arch'], open(f'{WORK}/{city}_heights.pkl', 'wb'))
    sporti(out); trades(out); standing(out, mid); bare_sides(out, city); full(city, out, ground) if os.environ.get('FULL') else write(city, out, ground); L = np.array([o['p']['H'] for o in out])
    print('buildings', len(out), 'cells', cells_n, 'party wall share %.2f' % (nparty / (nparty + nfree)), 'eaves height pct', np.percentile(L, [5, 25, 50, 75, 95]).round(1))


OLD = shapely.box(-335, -25, 175, 520)          # about the oldest walls: Via Tornabuoni, Via dei Cerretani, Via del Proconsolo, the river


def sporti(out, share=1 / 7):
    """upper floors carried out over the lane. That Florence had them is on record (the cathedral works had some taken down, 1429 to 1431). Which houses, how many and how deep is estimated here.
    Marked on the eaves edge in steps of 5 cm; the plan of the house does not change."""
    G = np.array([o['p']['g'] for o in out], object); T = shapely.STRtree(G); lanes = n = 0
    ways = flight()
    for k, o in enumerate(out):
        p = o['p']; o['jet'] = {}
        if p['kind'] != 'house' or 'u' not in p or p['F'] < 3 or o['flat'] or not OLD.contains(G[k].centroid): continue
        for ci, (c, ty) in enumerate(o['cells']):
            for e in range(len(c)):
                a, b = np.array(c[e][:2], float), np.array(c[(e + 1) % len(c)][:2], float); L = float(np.hypot(*(b - a)))
                if ty[e] != EAVE or not 3.4 < L < 15: continue
                if not any(r[i][2] == 0 and np.hypot(*((r[i][:2] + r[(i + 1) % len(r)][:2] - a - b) / 2)) < .08 and abs(np.hypot(*(r[(i + 1) % len(r)][:2] - r[i][:2])) - L) < .1 for r in map(np.asarray, o['rings']) for i in range(len(r))): continue          # one whole free wall
                m = np.array((b[1] - a[1], a[0] - b[0])) / L; m = -m if G[k].contains(shapely.Point(*((a + b) / 2 + m * .3))) else m; w = 9.
                for s in (.06, .28, .5, .72, .94):
                    q = a + (b - a) * s; ray = shapely.LineString([q + m * .15, q + m * 9]); J = [j for j in T.query(ray, predicate='intersects') if j != k]
                    if J: w = min(w, .15 + float(shapely.distance(shapely.Point(*(q + m * .15)), shapely.intersection(ray, shapely.union_all(G[J])))))
                if ways.distance(shapely.Point(*((a + b) / 2))) < 8: continue                  # nothing may reach into the streets widened for the flight
                if not 2.5 < w < 5.6: continue                                               # a lane; the main streets had been cleared
                cen = G[k].centroid; lanes += 1
                if h01(round(cen.x * 4), round(cen.y * 4), e, 71) > share: continue
                d = round(min(.9, max(.5, .17 * w + .3 * h01(round(cen.x * 4), round(cen.y * 4), 72))) * 20); strip = shapely.Polygon([a + (b - a) * .02, b + (a - b) * .02, b + (a - b) * .02 + m * (d / 20 + .3), a + (b - a) * .02 + m * (d / 20 + .3)])
                if any(j != k and shapely.area(shapely.intersection(strip, G[j])) > .02 for j in T.query(strip, predicate='intersects')): continue
                o['jet'][ci, e] = d; n += 1
    print('fronts on lanes of the old core', lanes, 'with sporti', n)


BOTTEGA, VICOLO, NARROW = 8, 9, 3.6                   # rows of STYLES in src/world/materials/facade.js: nearly every bay a shop, hardly any


def flight():
    """centre lines of the streets widened for the flight"""
    return shapely.MultiLineString(list(pickle.load(open(os.environ.get('PLAN_OUT', f'{WORK}/florence_plan.pkl'), 'rb')).get('flightways', {}).values()))


def trades(out):
    """ground floors: shops in the streets of the trades, few on lanes and courts, the ordinary share elsewhere"""
    from old_streets import TRADES
    lines = shapely.union_all(TRADES); shapely.prepare(lines); ways = flight(); G = np.array([o['p']['g'] for o in out], object); T = shapely.STRtree(G); n = [0, 0, 0]
    for k, o in enumerate(out):
        p = o['p']
        if o['style'] != 1 or p['kind'] != 'house' or p['src'] in ('hill', 'podere', 'borgo'): continue
        if shapely.distance(G[k], lines) < (8 if shapely.distance(G[k], ways) < 6.3 else 3.6) and not p.get('wing'): o['style'] = BOTTEGA; n[0] += 1; continue
        w = 0.
        if 'n' in p and not p.get('wing'):
            m = -np.array(p['n'], float); c = shapely.get_coordinates(G[k].exterior); t = c @ np.array(p['u']); d = c @ m; f = np.array(p['u']) * (t.min() + t.max()) / 2 + m * (d.max() + .1); ray = shapely.LineString([f, f + m * 9]); w = min([float(shapely.distance(shapely.Point(*f), shapely.intersection(ray, G[j]))) for j in T.query(ray, predicate='intersects') if j != k], default=9.)
        if w < NARROW and 'n' in p or p.get('wing'): o['style'] = VICOLO; n[1] += 1
        else: n[2] += 1
    print('ground floors: trade streets', n[0], 'lanes and courts', n[1], 'ordinary', n[2])


def dropped(out, city):
    """which houses the landmarks replace: the same rule as src/world/world.js"""
    import re
    f = f'{ROOT}/data/{city}/landmarks/index.json'; ids = set(); Q = []
    if not os.path.exists(f): return np.zeros(len(out), bool)
    num = lambda s: int(str(s)[:8], 16)
    for e in json.load(open(f)).values():
        for r in e.get('replaces', []): Q.append(r) if isinstance(r, list) else ids.add(num(r))
        Q += e.get('clear') or []
    w = f'{ROOT}/src/world/{city}/walls.js'; m = re.search(r'REPLACES = \[([^\]]*)\]', open(w).read()) if os.path.exists(w) else None
    if m: ids |= {num(v) for v in re.findall(r"'(\w+)'", m.group(1))}
    Z = unary_union([Polygon(q) for q in Q]) if Q else Polygon(); mid = lambda o: (np.min([r[:, :2].min(0) for r in o['rings']], 0) + np.max([r[:, :2].max(0) for r in o['rings']], 0)) / 2
    return np.array([bool(o['p']['id']) and num(o['p']['id']) in ids or Z.contains(Point(*mid(o))) for o in out])


def bare_sides(out, city, step=.5):
    """a side wall towards a neighbour that is gone, lower than thought or ends half way goes down to what really stands there. Rings: x, z, height of the neighbour (0 = free wall). Check: tools/geo/open_walls.mjs.
    Run again whenever a landmark takes or gives back houses"""
    gone = dropped(out, city); live = [k for k, o in enumerate(out) if not gone[k] and o['p']['kind'] != 'arch']; G = np.array([Polygon(out[k]['rings'][0][:, :2], [r[:, :2] for r in out[k]['rings'][1:]]).buffer(0) for k in live], object); top = np.array([out[k]['y'] + out[k]['p']['H'] for k in live]); own = {k: i for i, k in enumerate(live)}; T = shapely.STRtree(G); E = []; X = []; W = []
    for k in live:
        for ri, r in enumerate(out[k]['rings']):
            for e in range(len(r)):
                a, b = r[e], r[(e + 1) % len(r)]; d = b[:2] - a[:2]; L = float(np.hypot(*d))
                if a[2] == 0 or L < .12: continue
                n = max(1, round(L / step)); q = a[:2] + d * ((np.arange(n) + .5) / n)[:, None]; m = np.array([d[1], -d[0]]) / L; E.append((k, ri, e, n)); X.append(np.concatenate([q + m * f for f in (.15, .6, 1.1)])); W.append(np.full(3 * n, own[k]))
    P = shapely.points(np.vstack(X)); W = np.concatenate(W); h = np.full(len(P), -1e9); i, j = T.query(P, predicate='intersects'); ok = W[i] != j; np.maximum.at(h, i[ok], top[j[ok]]); at = 0; new = {}; cut = low = 0
    for k, ri, e, n in E:
        v = h[at:at + 3 * n].reshape(3, n).max(0); at += 3 * n; o = out[k]; r = o['rings'][ri]; old = r[e, 2]; foot = min(old - .6, o['y'] + o['p']['H']); op = foot - np.maximum(v, o['y'] - 30) > .25
        if not op.any(): continue
        runs = [[bool(op[0]), 0, 1]]
        for s in range(1, n):
            if bool(op[s]) == runs[-1][0]: runs[-1][2] = s + 1
            else: runs.append([bool(op[s]), s, s + 1])
        L = float(np.hypot(*(r[(e + 1) % len(r), :2] - r[e, :2]))); keep = []
        for q in runs:                      # short covered pieces go with the open ones beside them
            if not q[0] and (q[2] - q[1]) * L / n < 1.2 and len(runs) > 1: q[0] = True
            if keep and keep[-1][0] == q[0]: keep[-1][2] = q[2]
            else: keep.append(q)
        d = r[(e + 1) % len(r), :2] - r[e, :2]; new.setdefault((k, ri), {})[e] = [(*(r[e, :2] + d * (s0 / n)), max(float(v[s0:s1].min()), o['y'] - .2) if f else old) for f, s0, s1 in keep]; cut += len(keep) - 1; low += sum((s1 - s0) * L / n for f, s0, s1 in keep if f)
    for (k, ri), c in new.items(): out[k]['rings'][ri] = np.array([q for e, p in enumerate(out[k]['rings'][ri]) for q in c.get(e, [tuple(p)])])
    print('houses replaced by landmarks', int(gone.sum()), 'side walls drawn further down', round(low), 'm, edges split', cut)


def full(city, out, ground):
    """FULL=1 python3 tools/geo/buildings.py florence: the same houses without rounding, one JSON object a line, for the film and the Unreal version. Nothing in data/ changes. Columns: docs/GEO.md"""
    d = '/home/user/data/geo/full'; os.makedirs(d, exist_ok=True); names = {1: 'house', 2: 'palazzo', 6: 'rural', 7: 'church', 8: 'bottega', 9: 'vicolo', 0: 'blank'}; r3 = lambda v: round(float(v), 3)
    with gzip.open(f'{d}/{city}_houses.jsonl.gz', 'wt', 6) as F:
        for o in out:
            p = o['p']; rings = []
            for r in o['rings']:
                gy = ground(r[:, 0], r[:, 1]) if 'y0' not in p else np.full(len(r), p['y0']); rings.append([[r3(x), r3(z), r3(y), r3(h) if h else 0] for (x, z, h), y in zip(r, gy)])
            F.write(json.dumps(dict(id=p['id'], name=p.get('name'), kind=p['kind'], source=p['src'], wing=bool(p.get('wing')), cx=r3(o['c'][0]), cz=r3(o['c'][1]), base=r3(o['y']), eaves=r3(p['H']), floors=int(p['F']), pitch=r3(o['pitch']), flat=bool(o['flat']), seed=int(o['seed']), style=int(o['style']), front=names.get(o['style'], ''),
                palette=int(o['pal']) & 15, standing=int(o['pal']) >> 4 & 3, age=int(o['pal']) >> 6 & 3, normal=[r3(v) for v in p['n']] if 'n' in p else None, outline=rings,
                roof=[dict(corners=[[r3(x), r3(z)] for x, z in c], edges=[int(t) for t in ty], sporto=[o['jet'].get((ci, e), 0) / 20 for e in range(len(c))]) for ci, (c, ty) in enumerate(o['cells'])]), separators=(',', ':')) + '\n')
    T = np.load(f'{WORK}/{city}_terrain.npz'); meta = []
    for n in [k[:-2] for k in T.files if k.endswith('_h')]: h = T[n + '_h'].astype('<f4'); h.tofile(f'{d}/{city}_terrain_{n}.f32'); meta.append(dict(name=n, x0=float(T[n + '_x'][0]), z0=float(T[n + '_z'][0]), nx=h.shape[1], nz=h.shape[0], cell=float(T[n + '_s']), low=float(h.min()), high=float(h.max())))
    json.dump(meta, open(f'{d}/{city}_terrain.json', 'w'), indent=1); print('full precision', d, len(out), 'houses')


def write(city, out, ground):
    d = f'{ROOT}/data/{city}/tiles'; os.makedirs(d, exist_ok=True); [os.remove(f'{d}/{f}') for f in os.listdir(d) if f.endswith('.bin')]
    tiles = {}
    for o in out: tiles.setdefault((int(o['c'][0] // TILE), int(o['c'][1] // TILE)), []).append(o)
    idx = []; blob = b''
    for (i, j), L in sorted(tiles.items()):
        ox, oz = (i + .5) * TILE, (j + .5) * TILE; L.sort(key=lambda o: (round(o['c'][1] / 32), o['c'][0])); head = bytearray(); X = []; Z = []; A = []; cells = bytearray(); px = pz = 0
        def pt(x, z):
            nonlocal px, pz
            u, v = int(round((x - ox) * 50)), int(round((z - oz) * 50)); X.append(u - px); Z.append(v - pz); px, pz = u, v
        ymax = 0; ymin = 1e9
        for o in L:
            p = o['p']; idh = int(p['id'][:8], 16) if p['id'] else 0; ymax = max(ymax, o['y'] + p['H'] + 5); ymin = min(ymin, o['y'] - 2)
            head += struct.pack('<IHHHBBBBBBBB', idh, o['seed'], int(round(o['y'] * 50)), int(round(p['H'] * 100)), int(round(o['pitch'] * 400)), p['F'], o['style'], o['pal'], KIND[p['kind']], SRC[p['src']] | (16 if o['flat'] else 0), len(o['rings']), len(o['cells']))
            for r in o['rings']:
                head += struct.pack('<B', len(r)); gy = ground(r[:, 0], r[:, 1]) if 'y0' not in p else np.full(len(r), p['y0'])
                for (x, z, h), y in zip(r, gy): pt(x, z); A.append(int(np.clip(round((y - o['y']) * 8) + 128, 0, 255))); A.append(0 if h == 0 else int(np.clip(round((h - o['y']) * 4) + 1, 1, 255)))
            for ci, (c, ty) in enumerate(o['cells']):
                head += struct.pack('<B', len(c))
                for e, ((x, z), t) in enumerate(zip(c, ty)): pt(x, z); cells.append(t | o['jet'].get((ci, e), 0) << 2)
        X = np.array(X, '<i2'); Z = np.array(Z, '<i2'); b = lambda a: a.view(np.uint8).reshape(-1, 2).T.tobytes()
        body = struct.pack('<5I', len(L), len(head), len(X), len(A), len(cells)) + bytes(head) + b(X) + b(Z) + bytes(A) + bytes(cells); z = gzip.compress(body, 9, mtime=0)
        idx.append(dict(i=i, j=j, n=len(L), at=len(blob), size=len(z), y0=round(ymin, 1), y1=round(ymax, 1))); blob += z
    open(f'{d}/buildings.bin', 'wb').write(blob); json.dump(dict(tile=TILE, quant=50, tiles=idx), open(f'{d}/index.json', 'w'), separators=(',', ':')); print('tiles', len(idx), 'bytes', len(blob))


if __name__ == '__main__': main(sys.argv[1])
