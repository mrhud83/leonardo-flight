"""Streets that were widened, straightened or emptied after 1505 get their narrow line back.
Every entry: centre line of today, stretch, side whose front stood further out, width of 1505. Dates and sides come from printed sources; every width is an
estimate, because no measured old map could be read. Table: docs/GEO.md. Only the blocks that touch a changed front are laid out again, with their own random numbers, so the rest of the town keeps every house."""
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from geo_io import polys

# name, line (x, z), side of the line that moves: 'L' / 'R' seen along the line (x east, z south, so R is south when going east), 'B' both; width, +- of the front, palaces that reach out themselves
def _s(name, line, side, w, **k): return dict(name=name, line=line, side=side, w=w, **k)


STREETS = [
    _s('Corso degli Adimari, Via de\' Pittori (Calzaiuoli)', [(-50, 41), (-52, 98), (-54, 175), (-56, 246)], 'L', 4.0),
    _s('Via degli Spadai (Martelli)', [(-47, -52), (-17, -170), (-12, -188)], 'R', 5.0),
    _s('Via de\' Cerretani', [(-180, -39), (-239, -37), (-304, -36)], 'R', 5.0),
    _s('Via de\' Panzani', [(-304, -36), (-373, -88), (-425, -134), (-456, -161)], 'R', 4.5),
    _s('Via de\' Tornabuoni, north', [(-374, 86), (-374, 177)], 'L', 5.0, grow=('Palazzo Tornabuoni',)),
    _s('Via degli Strozzi', [(-371, 176), (-312, 176)], 'L', 4.5, grow=('Palazzo Tornabuoni',)),
    _s('Via de\' Boni, Via de\' Pecori', [(-306, 39), (-250, 39), (-196, 39), (-166, 38), (-128, 36)], 'R', 4.0),
    _s('Via Buia (Oriuolo, west)', [(147, 58), (202, 66), (241, 73)], 'R', 3.5),
    _s('Via de\' Gondi', [(45, 394), (117, 404)], 'L', 4.0),
    _s('Via della Ninna', [(66, 486), (31, 460), (-10, 442)], 'L', 4.0),
    _s('Via Porta Rossa, west mouth', [(-370, 311.5), (-345, 314), (-300, 318)], 'L', 3.5),
    _s('Via degli Arazzieri', [(188, -547), (100, -600)], 'B', 5.0),
    _s('Via Vacchereccia', [(-128, 388), (-69, 406)], 'L', 5.0),
    _s('Via Por Santa Maria', [(-131, 387), (-154, 424), (-175, 462), (-198, 505)], 'L', 5.5),
    _s('Borgo San Jacopo', [(-268, 619), (-358, 588), (-459, 557)], 'R', 5.0),
    _s('Via de\' Barbadori', [(-272, 636), (-303, 627), (-378, 626)], 'B', 4.0),
    _s('Via de\' Bardi, west', [(-253, 639), (-190, 662), (-151, 677)], 'L', 5.0),
    _s('Via Tedesca (Nazionale)', [(-275, -495), (-355, -418), (-435, -350)], 'B', 6.0),
    _s('Via dell\'Ariento', [(-192, -266), (-232, -326), (-287, -405), (-318, -451)], 'B', 6.0),
]

# Camaldoli di San Lorenzo, pulled down from November 1870 for the market hall. Which lanes met where: register of streets, 1838. Via Porciaia ran on from Via Sant'Antonino to the end of Borgo la Noce,
# Via Chiara from there to Via Panicale, Via della Romita from Via dell'Ariento to Via Chiara. Widths and the place of the Romita are estimates
CAM_LINES = [(4., [(-294, -405.5), (-224, -452.5), (-217, -458)]), (3.6, [(-224, -456), (-129, -384.5)]), (4., [(-240, -318), (-229.5, -325.5), (-168, -368), (-129, -383)]), (3., [(-264, -362), (-252, -369.5), (-214, -395), (-172, -422)]), (3.8, [(-138.5, -325), (-129, -383)])]
CAMALDOLI = unary_union([LineString(c).buffer(w / 2, cap_style=2, join_style=2) for w, c in CAM_LINES]); CAM_ZONE = Polygon([(-228, -332), (-278, -404), (-222, -450), (-134, -384), (-168, -370)])


# streets where two of three ground floors were shops (trades: docs/STREET_LIFE.md)
TRADES = [LineString(c) for c in ([(-127, 40), (-127, 118), (-126, 176), (-125, 250), (-124, 325)], [(-315, 180), (-250, 178), (-187, 177), (-120, 176), (-50, 178)], [(-196, 176), (-197, 240), (-201, 325)], [(-50, 41), (-52, 98), (-54, 175), (-56, 248), (-58, 321), (-59, 343)],
          [(-131, 387), (-154, 424), (-175, 462), (-198, 505)], [(-131, 387), (-128, 357), (-124, 321)], [(-131, 387), (-69, 406)], [(-187, 116), (-133, 119), (-131, 172), (-186, 173), (-187, 116)])]

# whole pieces of ground that were built on
EXTRA = [   # the canons' houses south of the cathedral (founded 1343) reached further north until 1826; how far is estimated. The gate to the Piazza del Capitolo and the Via del Campanile stay open
    ("Canons' houses, west", Polygon([(-50.5, 47.2), (-17.6, 48.2), (-17.2, 57), (-50.5, 57)])), ("Canons' houses, middle", Polygon([(-13.4, 47.6), (21.6, 48.4), (21, 58), (-13.6, 57)])), ("Canons' houses, east", Polygon([(27, 48.3), (50, 49.2), (60.5, 53.5), (61.4, 58), (26, 58)])),
    ('Camaldoli di San Lorenzo', Polygon([(-232, -328), (-281, -404), (-284, -409), (-222, -453), (-128, -383), (-168, -366)]).difference(CAMALDOLI)), ('Corner of Via Porciaia and Borgo la Noce', Polygon([(-170, -364.5), (-129, -381), (-138.5, -328), (-146, -331), (-154, -345)]).difference(CAMALDOLI)),
    # houses between Borgo Ognissanti and the head of the Ponte alla Carraia, pulled down about 1860
    ('Houses at the Ponte alla Carraia', Polygon([(-672.5, 222.5), (-657.5, 231), (-668, 246.5), (-681.5, 237.5)]))]
CLEAR = [Polygon([(-72, 30.6), (-52.8, 30.6), (-52.8, 43), (-72, 43)])]          # the Bigallo loggia and the two houses behind it, built with the landmarks
DROP = ['Palazzo dei Canonici']                    # built 1826-30: back to houses
# fronts that the landmark builder dresses: first eight hex digits of the id count up along the line
ROWS = [('fa', [(-50, -53), (-12, -47), (43, -46), (46, -49), (62, -63), (68, -66), (88, -65), (99, -57)]), ('fb', [(113, -45), (137, -17)]), ('fc', [(138, -13), (145, 14)]), ('ca', [(-50, 47.6), (-17, 48.2)]), ('cb', [(-13, 47.9), (21, 48.6)]), ('cc', [(27, 48.6), (50, 49.5), (60.5, 54)])]


def _hit(T, G, p, v, reach):
    r = LineString([p, p + v * reach]); i = T.query(r, 'intersects')
    return min((shapely.distance(Point(*p), shapely.intersection(G[k], r)) for k in i), default=None)


def front(d, far=3.0):
    """running middle of a front line, openings left out. -> (smooth distance, is a front)"""
    d = np.array([np.nan if v is None else v for v in d], float); n = len(d); s = np.full(n, np.nan)
    for i in range(n):
        w = d[max(0, i - 9):i + 10]; w = w[~np.isnan(w)]
        if len(w): s[i] = np.percentile(w, 35)
    k = np.arange(n); ok = ~np.isnan(s); s = np.interp(k, k[ok], s[ok]) if ok.any() else s
    return s, ~np.isnan(d) & (np.abs(np.nan_to_num(d, nan=99.) - s) < far)


def close(a, n):
    """gaps of up to n samples count as front (alleys and doorways)"""
    a = a.copy(); i = 0
    while i < len(a):
        if a[i]: i += 1; continue
        j = i
        while j < len(a) and not a[j]: j += 1
        if 0 < i and j < len(a) and j - i <= n: a[i:j] = True
        i = j
    return a


def fill(it, G, T, rng, log):
    """ground between the old front and the one of today, as polygons"""
    L = LineString(it['line']); S = np.arange(0, L.length + .01, 1.); P = shapely.get_coordinates(L.interpolate(S)); U = np.gradient(P, axis=0); k = np.ones(7) / 7; U = np.column_stack([np.convolve(np.pad(U[:, i], 3, mode='edge'), k, 'valid') for i in (0, 1)])
    U /= np.hypot(*U.T)[:, None]; R = np.column_stack([-U[:, 1], U[:, 0]]); D = {}
    for sd, v in (('R', R), ('L', -R)): D[sd] = front([0. if T.query(Point(*p), 'intersects').size else _hit(T, G, p, n, 18.) for p, n in zip(P, v)])
    now = D['L'][0] + D['R'][0]; w = np.broadcast_to(np.interp(S / max(L.length, 1), np.linspace(0, 1, len(np.atleast_1d(it['w']))), np.atleast_1d(it['w'])), S.shape)
    knots = np.concatenate([[0], np.cumsum(rng.uniform(8, 19, int(L.length / 8) + 2))]); amp = it.get('wob', .09); w = w * (1 + np.interp(S, knots, rng.uniform(-amp, amp, len(knots)))); out = []
    for sd, v in (('R', R), ('L', -R)):
        if it['side'] not in (sd, 'B'): continue
        mine, on = D[sd]; other = D['L' if sd == 'R' else 'R'][0]; cut = (now - w) * (.5 if it['side'] == 'B' else 1.); new = mine - np.maximum(cut, 0); on = close(on, 2) & (cut > .55); i = 0
        while i < len(S):
            if not on[i]: i += 1; continue
            j = i
            while j + 1 < len(S) and on[j + 1]: j += 1
            if j - i >= 3: a = P[i:j + 1] + v[i:j + 1] * new[i:j + 1, None]; b = P[i:j + 1] + v[i:j + 1] * (mine[i:j + 1, None] + 1.2); out += [q for q in polys(shapely.make_valid(Polygon(np.vstack([a, b[::-1]])).buffer(0))) if q.area > 6]
            i = j + 1
    log.append((it['name'], it['side'], float(np.median(now)), float(np.median(w)), sum(q.area for q in out))); return out


def apply(plots, courts, before, ring, open_, mains, mid, lots, inner=None, seed=1842):
    """plots: the finished plan, before: the plots that went into massing.rebuild. inner: quarter whose present streets are ignored altogether. -> plots, courts, fills, log"""
    from massing import rebuild
    rng = np.random.default_rng(seed); G = np.array([p['g'] for p in plots if p['kind'] != 'arch'], object); T = shapely.STRtree(G); log = []; houses = []; grown = {}
    for it in STREETS:
        for q in fill(it, G, T, rng, log):
            for nm in it.get('grow', ()):
                m = next(p['g'] for p in plots if p['name'] == nm); own = unary_union([o for o in polys(q.intersection(reach(m))) if o.area > 3] or [Polygon()])
                if not own.is_empty: grown[nm] = grown.get(nm, Polygon()).union(own); q = q.difference(own.buffer(.05))
            houses += [v for v in polys(q) if v.area > 6]
    for nm, g in EXTRA: houses += [v for v in polys(shapely.make_valid(g).difference(unary_union([p['g'] for p in plots if p['kind'] not in ('house', 'arch')]).buffer(.05))) if v.area > 12]
    F = unary_union(houses + list(grown.values())); plots = [dict(p) for p in plots]
    for p in plots:
        if p['name'] in grown: u = unary_union([p['g'].buffer(.1, join_style=2), grown[p['name']].buffer(.1, join_style=2)]).buffer(-.1, join_style=2); p['g'] = max(polys(u), key=lambda g: g.area)
    for p in plots:
        if p['name'] in DROP: p.update(kind='house', name=None); before = before + [dict(p)]
    fixed = [p for p in plots if p['kind'] not in ('house', 'arch') or p.get('river') or p.get('y0') is not None]; hold = [{**p, 'kind': 'fixed', 'src': 'fixed'} for p in fixed]
    ground = [p for p in before if p['kind'] == 'house'] + [dict(g=q, kind='house', src='infill', id='', name=None) for q in houses]; zone = F.union(inner) if inner is not None else F
    new, more, A = rebuild(hold + ground, ring, open_.difference(F.buffer(.02)), mains, mid, lots, rng, only=zone); shapely.prepare(A); new = [p for p in new if p['kind'] == 'house' and 'H0' in p and p['src'] != 'fixed']
    ids = set(map(id, fixed)); keep = [p for p in plots if id(p) in ids or p['src'] not in ('osm', 'split', 'infill', 'mercato', 'uffizi', 'street fill') or p['kind'] == 'arch' or not (A.contains(p['g'].representative_point()) or A.intersection(p['g']).area > .25 * p['g'].area)]
    plots = keep + new
    for q in CLEAR:
        for p in plots:
            if p['kind'] == 'house' and p['g'].intersection(q).area > .2: p['g'] = max(polys(p['g'].difference(q.buffer(.03, join_style=2)).buffer(-.5, join_style=2).buffer(.5, join_style=2)), key=lambda g: g.area, default=Polygon())
        plots = [p for p in plots if p['g'].area > 12 or p['kind'] != 'house' or p.get('river')]
    for tag, line in ROWS:
        L = LineString(line); row = sorted((p for p in plots if p['kind'] == 'house' and p['g'].distance(L) < 1.6 and p['g'].buffer(1.6).intersection(L).length > 1.5), key=lambda p: L.project(p['g'].centroid))
        for k, p in enumerate(row): p['id'] = '%s0000%02x-row' % (tag, k + 1)
    return plots, [c for c in courts if not A.contains(c.representative_point())] + more, F, log, A


def reach(m):
    """the ground straight in front of the sides of building m"""
    pts = [Polygon([a, b, b + n * 14, a + n * 14]) for a, b, n in _sides(m)]
    return unary_union(pts)


def _sides(m):
    c = shapely.get_coordinates(m.simplify(1.2).exterior); c = c[::-1] if shapely.is_ccw(shapely.linearrings(c)) else c
    for a, b in zip(c[:-1], c[1:]):
        l = np.hypot(*(b - a))
        if l > 4: u = (b - a) / l; n = np.array([u[1], -u[0]]); n = -n if m.contains(Point(*((a + b) / 2 + n * .5))) else n; yield a, b, n
