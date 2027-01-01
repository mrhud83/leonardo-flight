"""Closed street blocks. Takes the ground that houses cover (street lines and footprints as they are), closes the gaps, and lays it out again: houses side by side along each street with one front line,
eaves that run on from house to house, ridge along the street; behind them courts, light wells and lower wings with lean-to roofs. Model: the roofs of the old town seen from Giotto's tower. Single plot lines, depths and heights are estimates."""
import math
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from geo_io import polys


def mitre(g, d): return g.buffer(d, join_style=2, mitre_limit=2.5)


def apart(fixed, H, lim=.5):
    """no house on ground that an earlier one or a palace, church or tower covers already; what is left of it under 15 m2 goes"""
    F = np.array(list(fixed) + [p['g'] for p in H], object); n0 = len(fixed); T = shapely.STRtree(F); i, j = T.query(F, predicate='intersects'); m = (i < j) & (j >= n0); i, j = i[m], j[m]; ar = shapely.area(shapely.intersection(F[i], F[j])); m = ar > lim; gone = set(); cut_ = 0
    for a, b in sorted(zip(i[m], j[m]), key=lambda t: (t[1], t[0])):
        if a in gone or b in gone: continue
        q = max(polys(shapely.make_valid(F[b].difference(F[a].buffer(.02, join_style=2)))), key=lambda g: g.area, default=None); q = None if q is None else max(polys(q.buffer(-.6, join_style=2).buffer(.6, join_style=2)), key=lambda g: g.area, default=None); cut_ += 1
        if q is None or q.area < 15: gone.add(b); continue
        F[b] = q
    print('overlaps cut', cut_, 'houses dropped', len(gone)); return [{**p, 'g': F[n0 + k]} for k, p in enumerate(H) if n0 + k not in gone]


def rebuild(plots, ring, keepopen, main, mid, lots, rnd, srcs=('osm', 'split', 'infill', 'mercato', 'uffizi', 'street fill'), only=None):
    H = [p for p in plots if p['kind'] == 'house' and p['src'] in srcs and ring.contains(p['g'].centroid)]; ids = set(map(id, H)); rest = [p for p in plots if id(p) not in ids]; FG = [p['g'] for p in rest]; FT = shapely.STRtree(FG)
    G = [p['g'] for p in H]; HT = shapely.STRtree(G); M = mitre(unary_union([mitre(g, .95) for g in G]), -.95).difference(keepopen); near = [FG[i] for i in FT.query(ring, predicate='intersects')]; M = M.difference(unary_union(near).buffer(.03)); C = [q for q in polys(M) if q.area > 24 and (only is None or q.intersects(only))]
    CT = shapely.STRtree(C); out = []; courts = []; grp = 0; stat = [0, 0, 0]
    for ci, c in enumerate(C):
        c = Polygon(c.exterior, [h for h in c.interiors if Polygon(h).area > 11]); s = c.simplify(.5); c = s if s.is_valid and s.geom_type == 'Polygon' else c; left = c; d0 = c.centroid.distance(mid); block = np.clip(4.6 - d0 / 760., 2.7, 4.55) + rnd.normal(0, .18); fh = float(np.clip(rnd.normal(3.72, .16), 3.4, 4.1)); D0 = rnd.uniform(11., 14.5)
        e = shapely.get_coordinates(c.simplify(1.3).exterior); e = e[::-1] if shapely.is_ccw(shapely.linearrings(e)) else e; segs = []          # now the block lies on one known side
        for a, b in zip(e[:-1], e[1:]):
            L = np.hypot(*(b - a))
            if L < 3.4: continue
            u = (b - a) / L; n = np.array([u[1], -u[0]]); m = (a + b) / 2
            if not c.contains(Point(*(m + n * .9))): n = -n
            o = Point(*(m - n * 1.6)); shut = len(FT.query(o, 'dwithin', .9)) > 0
            segs.append((L * (.35 if shut else 1.) * (1.35 if main.distance(Point(*m)) < 12 else 1.), a, b, L, u, n, shut))
        segs.sort(key=lambda t: -t[0])
        for w_, a, b, L, u, n, shut in segs:
            x = 0.; on = main.distance(Point(*((a + b) / 2))) < 12; Hp = None
            while x < L - 2.2:
                grp += 1; k = int(rnd.integers(2, 5)); D = float(np.clip(D0 + rnd.normal(0, 1.1), 9., 17.)); F = int(np.clip(round(block + (.45 if on else 0) + rnd.normal(0, .42)), 2, 5)); base = F * fh + rnd.uniform(.3, .9); pit = math.tan(math.radians(rnd.uniform(17, 20)))
                for _ in range(k):
                    if x >= L - 2.2: break
                    w = float(np.clip(math.exp(rnd.normal(math.log(8.1 if on else 6.9), .33)), 4., 12.5)); x1 = L if L - x - w < 4. else x + w; lo = -1.8 if x == 0 else 0.; hi = 1.8 if x1 == L else 0.
                    slab = lambda dep: Polygon([a + u * (x + lo) - n * 1.7, a + u * (x1 + hi) - n * 1.7, a + u * (x1 + hi) + n * dep, a + u * (x + lo) + n * dep]); q = left.intersection(slab(D)); deep = left.intersection(slab(D + 4.2)); more = left.intersection(slab(D + 7))
                    if more.area - deep.area < .8 * w: q = deep                                       # what is left behind would be a sliver: the house goes through
                    q = max(polys(q), key=lambda g: g.area, default=None); x = x1
                    if q is None or q.area < 15: continue
                    q = Polygon(q.exterior, [h for h in q.interiors if Polygon(h).area > 3]); left = left.difference(q); r = rnd.random()
                    if rnd.random() < .55 and not shut:                                               # the front stands back a hand or a foot from its neighbours, and not quite parallel (estimate)
                        s0 = rnd.uniform(.1, .6); s1 = float(np.clip(s0 + rnd.normal(0, .12), .06, .7)); f0 = q.difference(Polygon([a + u * (x - w * 3) - n * 2, a + u * (x + 3) - n * 2, a + u * (x + 3) + n * s1, a + u * (x - w * 3) + n * (s0 - (s1 - s0) * 2)])); f0 = max(polys(f0), key=lambda g: g.area, default=None); q = f0 if f0 is not None and f0.area > .8 * q.area else q
                    H_ = Hp if Hp is not None and r < .30 else base + (0 if r < .55 else rnd.uniform(-1.0, 1.0)); f_ = F
                    if r > .93 and F < 5: H_ = base + fh * .85; f_ = F + 1
                    elif r > .87 and F > 2: H_ = base - fh * .85; f_ = F - 1
                    Hp = H_ if f_ == F else None; i = HT.nearest(q.representative_point()); src = H[int(i)]; stat[0] += 1
                    out.append(dict(g=q, kind='house', src=src['src'], id=src['id'], name=None, H0=H_, F0=f_, u=tuple(u), n=tuple(n), pit=pit, grp=grp))
        # the inside of the block
        for q in polys(left.buffer(-.7, join_style=2).buffer(.7, join_style=2)):
            if q.area < 20: courts.append(q); stat[2] += 1; continue
            for g in lots(q, 8.5, 10.5, 0.)[0]:
                if g.area < 17 or rnd.random() < .30: courts.append(g); stat[2] += 1; continue
                F = int(np.clip(round(block - 1.1 + rnd.normal(0, .7)), 1, 4)); i = HT.nearest(g.representative_point()); stat[1] += 1
                out.append(dict(g=g, kind='house', src=H[int(i)]['src'], id=H[int(i)]['id'], name=None, wing=True, H0=F * fh * .93 + rnd.uniform(.2, 1.4), F0=F, pit=math.tan(math.radians(rnd.uniform(15, 19)))))
    out = apart(FG, out)
    print('blocks', len(C), 'street houses', stat[0], 'wings', stat[1], 'courts', stat[2], flush=True)
    return (rest + out, courts) if only is None else (rest + out, courts, unary_union([Polygon(c.exterior) for c in C]))


def wings(g, depth):
    """a large house of irregular plan: one wing along each side, the longest first, what is left inside in one or two pieces. -> [(polygon, u, n)]"""
    left = shapely.set_precision(shapely.make_valid(g), .01); out = []; e = shapely.get_coordinates(g.simplify(.8).exterior); e = e[::-1] if shapely.is_ccw(shapely.linearrings(e)) else e; S = []
    for a, b in zip(e[:-1], e[1:]):
        L = np.hypot(*(b - a))
        if L < 2.5: continue
        u = (b - a) / L; n = np.array([u[1], -u[0]]); m = (a + b) / 2
        if not g.contains(Point(*(m + n * .5))): n = -n
        S.append((L, a, b, u, n))
    for L, a, b, u, n in sorted(S, key=lambda t: -t[0]):
        q = left.intersection(Polygon([a - u * 2 - n * 1.5, b + u * 2 - n * 1.5, b + u * 2 + n * depth, a - u * 2 + n * depth])); rest = left.difference(q)
        for r in polys(rest):
            if r.area < 9 or r.buffer(-1.1).is_empty: q = unary_union([shapely.set_precision(shapely.make_valid(v), .01).buffer(.02, join_style=2) for v in (q, r)]).buffer(-.02, join_style=2)         # no slivers
        for r in polys(q):
            if r.area > 5: out.append((r, u, n)); left = shapely.set_precision(shapely.make_valid(left.difference(r)), .01)
    for r in polys(left):
        if r.area < 4: continue
        o = shapely.get_coordinates(shapely.oriented_envelope(r)); e_, f = o[1] - o[0], o[2] - o[1]; v = e_ if np.hypot(*e_) > np.hypot(*f) else f; v = v / np.hypot(*v); out.append((r, v, np.array([-v[1], v[0]])))
    return out


def street_roof(p, c, free, party):
    """edge kinds of a street house: water to the street and to the court, ridge between them along the street. c ring, free / party per edge -> list of 'E' eave, 'G' gable, 'P' party, 'V' eave plane without overhang"""
    u, n = np.array(p['u']), np.array(p['n']); d = np.roll(c, -1, 0) - c; L = np.hypot(*d.T); al = np.abs(d @ u) / np.maximum(L, 1e-6); m = (c + np.roll(c, -1, 0)) / 2 @ n; lo, hi = m.min(), m.max(); wide = (c @ u).max() - (c @ u).min(); deep = (c @ n).max() - (c @ n).min(); r = (p['g'].centroid.x * 7.13 + p['g'].centroid.y * 3.71) % 1.; ty = []
    for j in range(len(c)):
        across = al[j] < .72; near_front = m[j] < lo + deep * .4; rear = m[j] > hi - deep * .4
        if not across: ty.append('E' if free[j] and L[j] > .5 else 'V' if rear or near_front and L[j] > wide * .4 else 'P')
        else: ty.append('P' if not free[j] else 'E' if r < .82 and L[j] > deep * .6 else 'G')
    return ty
