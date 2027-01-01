"""Orti: the walled gardens, orchards, vines and convent grounds between the houses and the city wall, plot by plot. Streets of 1505 run between their walls.
That this land was gardens is in every old view (Chain view, Buonsignori 1584); the single plots, uses and walls are invented."""
import math
import numpy as np, shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, linemerge
from geo_io import polys


def split(b, rng):
    """cut across the long side until each piece is a garden of 500 to 2600 m2"""
    from plan_florence import cut, obb
    out, st = [], [b]
    while st:
        p = st.pop(); o = obb(p)
        if o is None or p.area < 60: continue
        c, u, L, W = o
        if p.area < rng.uniform(700, 2600) and L < 85: out.append(p); continue
        q = cut(p, c + u * L * rng.uniform(-.16, .16), np.array([-u[1], u[0]]) + u * rng.normal(0, .06))
        if len(q) > 1: st += q
        else: out.append(p)
    return out


def gardens(D, streets, lots, classes):
    """-> list of dict(g, use, a). use: orto, orchard, vine, olive, meadow"""
    GRASS, EARTH, GREEN, VINE, OLIVE, GARDEN = classes; rng = np.random.default_rng(1505); ring = D.get('ring_layout', D['ring']); H = unary_union([p['g'] for p in D['plots'] if ring.intersects(p['g'])]).buffer(.6)
    A = ring.buffer(-14).difference(H).difference(D['core'].buffer(1)).difference(D['river'].buffer(26)).difference(unary_union([g.buffer(3.7) for g in D['lined'].values()] + streets)); out = []
    for b in polys(A.buffer(-1.5, join_style=2).buffer(1.5, join_style=2)):
        if b.area < 90: continue
        for q in split(b.simplify(.4), rng):
            if q.area < 70: continue
            o = shapely.get_coordinates(shapely.oriented_envelope(q)); e = o[1] - o[0]; f = o[2] - o[1]; a = math.atan2(*(e if np.hypot(*e) > np.hypot(*f) else f)[::-1]); r = rng.random(); use = 'orto' if r < .40 or q.area < 220 else 'orchard' if r < .66 else 'vine' if r < .84 else 'olive' if r < .91 else 'meadow'
            out.append(dict(g=q, use=use, a=a + (math.pi / 2 if rng.random() < .3 else 0), k=int(rng.integers(1 << 30)), cls={'orto': GARDEN, 'orchard': GRASS, 'vine': VINE if rng.random() < .5 else EARTH, 'olive': GRASS, 'meadow': GRASS}[use]))
    if 'ditch' in D: no = D['ditch'].wall.buffer(10); out = [q for q in out if D['ditch'].town.contains(q['g'].centroid) and not q['g'].intersects(no)]          # none where the wall stands now, none outside it
    return out


def plant(L, D, orti, put, brush, noise, SPEC, rng, resample, side):
    """walls and hedges on the borders, rows on the plots"""
    OL, CY, SH, VM, OK, HO, FG, FB = SPEC; nw = nt = 0; rows_ = []
    HT = shapely.STRtree([p['g'] for p in D['plots']]); G = [q['g'] for q in orti]; GT = shapely.STRtree(G); E = unary_union([shapely.set_precision(g, .25).boundary for g in G]); M = linemerge(E) if E.geom_type != 'LineString' else E
    for l in shapely.get_parts(M):
        c0 = shapely.get_coordinates(l)
        for a, b in zip(c0[:-1], c0[1:]):                                                          # one border at a time: straight, or a little bowed
            ln = np.hypot(*(b - a))
            if ln < 5: continue
            m = (a + b) / 2; inner = len(GT.query(Point(*m), 'dwithin', .5)) > 1; r = rng.random()
            if inner and r > .84: continue
            c, _ = resample(np.array([a, b]), 4.); d, n = side(c); c = c + n * (.18 * noise(c[:, 0], c[:, 1], 14, 201))[:, None]; free = np.array([len(HT.query(Point(*p), 'dwithin', .5)) == 0 for p in c]); hw = rng.uniform(1.5, 2.0) if inner else rng.uniform(2.0, 2.5)
            if inner and r > .56:
                t = np.cumsum(rng.exponential(1.3, int(ln / 1.3) + 3)); t = t[t < ln]; p = a + (b - a) * (t / ln)[:, None] + rng.normal(0, .35, (len(t), 2)); ok = noise(p[:, 0], p[:, 1], 12, 202) > -.5; brush.append(np.column_stack([p, rng.uniform(.28, .75, len(t))])[ok]); continue
            h = hw + .12 * noise(c[:, 0], c[:, 1], 9, 203); h = np.where(noise(c[:, 0], c[:, 1], 7, 204) > .72, h * .55, h)
            for s in np.split(np.arange(len(c)), np.flatnonzero(np.diff(free.astype(int)) != 0) + 1):
                if len(s) > 1 and free[s[0]]: L.add(1, c[s], h[s], int(rng.integers(256))); nw += 1
    for q in orti:
        g = q['g'].buffer(-1.6)
        if g.is_empty: continue
        R = np.random.default_rng(q['k']); c = np.array(g.centroid.coords[0]); u = np.array((math.cos(q['a']), math.sin(q['a']))); v = np.array((-u[1], u[0])); ext = math.sqrt(q['g'].area) * 1.4 + 12
        if q['use'] in ('orchard', 'olive', 'meadow', 'orto'):
            st, rw = {'orchard': (5.4, 5.8), 'olive': (6.4, 7.), 'meadow': (13., 14.), 'orto': (9., 15.)}[q['use']]; i, j = np.meshgrid(np.arange(-ext, ext, st), np.arange(-ext, ext, rw)); p = c + i.ravel()[:, None] * u + j.ravel()[:, None] * v + R.normal(0, .45 if st < 9 else 1.9, (i.size, 2)); ok = shapely.contains_xy(g, p[:, 0], p[:, 1]) & (R.random(len(p)) < (.86 if st < 9 else .5)) & (noise(p[:, 0], p[:, 1], 24, 205) > -.55); p = p[ok]; n = len(p); main = R.choice([FB, FG, FG]) if q['use'] == 'orchard' else OL if q['use'] == 'olive' else FG; k = np.where(R.random(n) < .78, main, R.choice([FG, FB, OL, OK], n)); sc = np.where(R.random(n) < .14, R.uniform(.3, .55, n), R.uniform(.62, .84) * np.exp(R.normal(0, .15, n))); nt += n
            if n: put(p[:, 0], p[:, 1], k, sc)
        if q['use'] == 'vine':
            gap = 1.7 + (sd := int(R.integers(256))) / 255 * .8; tr = R.random() < .4; j = -ext
            while j < ext:                                                                            # rows cut to the shape of the plot
                x = LineString([c + v * j - u * ext, c + v * j + u * ext]).intersection(g)
                for s in ([x] if x.geom_type == 'LineString' else getattr(x, 'geoms', [])):
                    if s.length < 5: continue
                    w, ln = resample(shapely.get_coordinates(s), 4.); w = w + v * (.12 * noise(w[:, 0], w[:, 1], 11, 206))[:, None]
                    if tr: e = np.arange(R.uniform(.5, 3), ln, 5.4); x_, z_ = (np.interp(e / ln, np.linspace(0, 1, len(w)), w[:, a]) for a in (0, 1)); ok = R.random(len(e)) < .9; put(x_[ok], z_[ok], VM, R.uniform(.55, .85, ok.sum()), np.full(ok.sum(), (q['a'] / (2 * math.pi)) % 1))
                    else: L.add(2, w, np.zeros(len(w)), sd, 1)
                j += gap * (2.4 if tr else 1.) * R.uniform(.94, 1.08)
    print('gardens inside the walls', len(orti), {k: sum(q['use'] == k for q in orti) for k in ('orto', 'orchard', 'vine', 'olive', 'meadow')}, 'walls', nw, 'trees', nt, flush=True)
