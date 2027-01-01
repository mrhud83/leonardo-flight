"""Where everybody stands and walks. Starts from the places of the first life plan (tools/florence/life.py), keeps people out of walls, stalls and river, and writes data/florence/people/crowd.json.
stand: [x, z, turn, who, movement, seed 0..999, size, height over the pool or null, free way for a run or null, number of the partner, side of the partner, side of a wall to step to]; walk: [who, seed, size, start 0..1, [x, z, dx, dz, ...], side of the wall at each point l r 0] closed loops in centimetres, each point as the way from the one before, walked at the person's own speed."""
import os, pickle, json, sys, numpy as np, shapely
from shapely.geometry import Point, Polygon, box, LineString
ROOT = '/home/user/leonardo-flight/data/florence/'; P = pickle.load(open('/home/user/data/geo/work/florence_plan.pkl', 'rb')); MAN = json.load(open(ROOT + 'landmarks/index.json')); LIFE = json.load(open(ROOT + 'landmarks/life.json'))['inst']; rng = np.random.default_rng(15050414)
rep = {r for e in MAN.values() for r in e['replaces']}; solid = [p['g'] for p in P['plots'] if p.get('id') not in rep]
_w = os.environ.get('WALLS', '/home/user/data/people/walls.pkl'); assert os.path.exists(_w) and os.path.getmtime(_w) > os.path.getmtime(ROOT + 'landmarks/index.json'), 'run tools/people/walls.py first: the landmarks are newer'
LAND = {k: g for k, (g, _) in pickle.load(open(_w, 'rb')).items()}; LAND['palazzo_signoria'] = LAND['palazzo_signoria'].buffer(1.5); mine = [q for g in LAND.values() for q in getattr(g, 'geoms', [g]) if not q.is_empty] + [p['g'] for p in P['plots'] if p.get('id') in rep]          # the finished landmarks as they are built (walls.py), and the ground of the houses they stand for
SIZE = dict(stall=1.7, stall_big=2.6, cart=1.9, barrels=.8, wood=1.6, well=1.6, dovizia=1.6, scaffold=3.2, crane=3, rack=1.2, vat=1.2, tenter=0, hang=0, shrine=.3)
things = [Point(r[0], r[1]).buffer(SIZE[k]) for k, v in LIFE.items() if SIZE.get(k) for r in v]
# what the landmark builder has put into the streets (data/florence/landmarks/street.json): things to keep clear of, and places kept free for somebody with something to do
import os; _f = ROOT + 'landmarks/street.json'; STR = json.load(open(_f)) if os.path.exists(_f) else dict(things=[], places=[]); UNDERWAY = {(round(p[1], 2), round(p[2], 2)) for p in STR['places'] if len(p) > 5 and p[5]}; STR['places'] = [p[:5] for p in STR['places']]          # a sixth number: belongs to an ox cart under way
def slab(x, z, a, w, d, m=0.): u, v = np.array([np.cos(a), -np.sin(a)]) * (w + m), np.array([np.sin(a), np.cos(a)]) * (d + m); c = np.array([x, z]); return Polygon([c + u + v, c - u + v, c - u - v, c + u - v])
things += [slab(*t[1:6]) for t in STR['things']]
S = shapely.STRtree(solid + mine + things); W = shapely.STRtree(solid + mine); river = P['river']; shapely.prepare(river)
def clear(X, Z):
    """distance to the nearest wall or thing, 0 inside; many points at once"""
    p = shapely.points(X, Z); d = S.query_nearest(p, return_distance=True, all_matches=False); o = np.full(len(p), 99.); o[d[0][0]] = d[1]; o[river.contains(p) & ~ondeck(np.asarray(X, float), np.asarray(Z, float))] = 0; return o
# the roads over the four bridges: ends (x, z), half the free width between parapets or shops, height over the pool a + b sin(pi u) + c u (the same numbers as tools/florence/bridges.py)
DECKS = dict(carraia=[-668, 259, -731, 375.5, 3.15, 7.4, 2.7, -1.0], trinita=[-435, 407, -479, 496.5, 3.25, 7.8, 2.1, 0.], vecchio=[-210, 519.5, -250.5, 613, 4.2, 8.35, .60, .9], grazie=[243, 702, 198, 834, 3.1, 7.6, 1.5, .8])
def ondeck(X, Z, m=0.):
    o = np.zeros(np.shape(X), bool)
    for x0, z0, x1, z1, hw, *_ in DECKS.values(): L_ = np.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / L_, (z1 - z0) / L_; a, b = X - x0, Z - z0; u = a * ux + b * uz; o |= (u > -6) & (u < L_ + 6) & (np.abs(a * uz - b * ux) < hw - m)
    return o
def wet(X, Z): X, Z = np.asarray(X, float), np.asarray(Z, float); return shapely.dwithin(river, shapely.points(X, Z), .8) & ~ondeck(X, Z, .35)
def free(x, z, r): x, z = np.atleast_1d(x), np.atleast_1d(z); return (clear(x, z) > r) & ~wet(x, z)
import os, gzip, time
def wall(X, Z): p = shapely.points(X, Z); d = W.query_nearest(p, return_distance=True, all_matches=False); o = np.full(len(p), 99.); o[d[0][0]] = d[1]; return o
def towall(x, z): p = Point(x, z); g = W.geometries[W.query_nearest(p, all_matches=False)[0]]; a = np.array(shapely.shortest_line(p, g).coords); v = a[1] - a[0]; d = np.hypot(*v); return d, v / (d + 1e-9)
def breadth(X, Z, far=20.):
    """how wide the street is here, wall to wall on the narrowest line; far when it is a square"""
    X, Z = np.atleast_1d(X).astype(float), np.atleast_1d(Z).astype(float); t = np.zeros((16, len(X)))
    for k in range(16):
        dx, dz = np.sin(k * np.pi / 8), np.cos(k * np.pi / 8); on_ = np.ones(len(X), bool)
        for _ in range(32):
            d = wall(X[on_] + dx * t[k, on_], Z[on_] + dz * t[k, on_]); t[k, on_] += np.maximum(d, .02); i = np.where(on_)[0]; on_[i[(d < .06) | (t[k, i] > far)]] = False
            if not on_.any(): break
    return np.minimum(t[:8] + t[8:], far).min(0)
# ---- the same walls as a picture of distances, half a metre a dot: quick enough to feel a way through ten thousand places
from PIL import Image, ImageDraw; from scipy.ndimage import distance_transform_edt, map_coordinates; bx = P['ring'].bounds; GX, GZ = bx[0] - 60, bx[1] - 60; GN = (int((bx[3] - bx[1] + 120) * 2), int((bx[2] - bx[0] + 120) * 2))
def painted(gs):
    im = Image.new('L', (GN[1], GN[0])); d = ImageDraw.Draw(im)
    for g in gs:
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type != 'Polygon' or q.bounds[2] < GX or q.bounds[0] > GX + GN[1] / 2 or q.bounds[3] < GZ or q.bounds[1] > GZ + GN[0] / 2: continue
            d.polygon([((x - GX) * 2, (z - GZ) * 2) for x, z in q.exterior.coords], fill=1)
    return np.asarray(im) > 0
DW = distance_transform_edt(~painted(solid + mine)).astype(np.float32) * .5; DT = np.minimum(DW, distance_transform_edt(~painted(things)).astype(np.float32) * .5)
def dot(A, X, Z, o=1): return map_coordinates(A, [(np.asarray(Z) - GZ) * 2 - .5, (np.asarray(X) - GX) * 2 - .5], order=o, mode='nearest')
def rays(X, Z, far):
    """free way in 16 directions"""
    t = np.zeros((16, len(X)), np.float32)
    for k in range(16):
        dx, dz = np.sin(k * np.pi / 8), np.cos(k * np.pi / 8); i = np.arange(len(X))
        for _ in range(70):
            d = dot(DW, X[i] + dx * t[k, i], Z[i] + dz * t[k, i]); t[k, i] += np.maximum(d, .25); i = i[(d > .3) & (t[k, i] < far)]
            if not len(i): break
    return np.minimum(t, far)
def paved():
    J = json.load(open(ROOT + 'streets/streets.json'))['class_core']; b = np.frombuffer(gzip.open(ROOT + 'streets/class_core.bin').read(), np.uint8).reshape(J['h'], J['w']); return np.cumsum(b, 1, dtype=np.uint8), J['box']
# ---- which trade is where (docs/STREET_LIFE.md): name of the street, who belongs there, how full it is 0..1. The lines of the streets are those the landmark builder dresses by
import re; ZONES = [(re.compile(a), b.split(), c) for a, b, c in (
    (r'Tintori|Vagellai|Mosca|Saponai|Via dei Neri|Caldaie|Tessitori|Campuccio|Serumido|Camaldoli', 'matteo matteo cecco nanni agnola nannina vanni beppe monna mea', .78),
    (r'^Calimala$|Calimaruzza|Por Santa Maria|Mercato Nuovo', 'lorenzo bono tommaso piero lucrezia sandra vanni ginevra caterina beppe', .95),
    (r'Strozzi$|Ferrivecchi|Vacchereccia', 'ciuto ciuto vanni cecco beppe tommaso gio nanni', .90), (r'Calzaiuoli|Speziali|Pellicceria|Porta Rossa|Lamberti|Condotta|Cerchi|Arte della Lana', 'tommaso vanni ginevra sandra mea gio monna lorenzo piero nannina caterina', .95),
    (r'Ponte alla Carraia', 'beppe nello matteo cecco nanni vanni gio lapa agnola', 1.), (r'Ponte ', 'vanni tommaso mea gio beppe monna lapa sandra', .8), (r'Via Roma$|Repubblica|Campidoglio|Brunelleschi|Vecchietti|Pecori|Tosinghi|Medici$', 'nannina gio mea lapa sandra monna agnola beppe nello ginevra lorenzo', 1.),
    (r'Borgo San Lorenzo|San Iacopo|Borgo la Noce|Ariento|San Frediano|la Croce|Pietrapiana|Via Romana|San Niccol', 'nannina gio mea lapa beppe nello monna agnola vanni cecco tessa', .82), (r'Cavour|Martelli|Cerretani', 'tommaso vanni ginevra mea gio lorenzo piero sandra cecco nanni', .85),
    (r'Tornabuoni|Albizi|Maggio|Santi Apostoli|Bardi|Ginori|Pandolfini|Proconsolo', 'bono lorenzo piero lucrezia caterina tommaso mea sandra', .45), (r'Chiasso|Vicolo|Volta', 'tessa monna nello bartolo mea agnola cecco', .12))]
_n = '/home/user/data/florence/streets_named.json'; _N = [(k, LineString(l)) for k, v in (json.load(open(_n)) if os.path.exists(_n) else {}).items() for l in v if len(l) > 1]; _T = shapely.STRtree([l for _, l in _N]); _Z = np.array([next((i for i, (a, _, _) in enumerate(ZONES) if a.search(k)), -1) for k, _ in _N]); MERC = P['areas']['mercato'].buffer(4)
def zone(X, Z):
    """number of the zone for each point, -1 a street of no special trade, -2 away from any street with a name, 100 the old market"""
    p = shapely.points(X, Z); o = np.full(len(p), -2); i, j = _T.query_nearest(p, max_distance=13., all_matches=False); o[i] = _Z[j]; o[shapely.contains_properly(MERC, p)] = 100; return o
METRE = [.46, 1.06, .95, 1.10, 1.25, 1.1, 1.0, .80, 1.05, .42, .10]          # people to a metre of street, standing and walking together, zone by zone: 25 to 40 on 50 m of a trade street, 3 to 8 in a back lane (the owner: vibrant and busy)
def fullness(X, Z): z = zone(X, Z); m = np.array(METRE + [.11, .24])[np.where(z == 100, 0, z)]; return np.where(z == 100, 9., m)          # index -2: no named street, -1: a street of no special trade
SQUARES = [((20, 5), 105, 150), ((-45, 395), 62, 125)]          # the middle of a square, how far it reaches, how many people: cathedral with the Baptistery, Signoria
def locals_(x, z): k = int(zone([x], [z])[0]); return ZONES[6][1] if k == 100 else ZONES[k][1] if k >= 0 else None
ROAD = .55; INROAD = set()          # share of the knots and of the walkers that are out in the road
GROW = .62          # what the first life plan brings is counted in
def fill(cap=11000):
    """more people for the streets: so many to a metre of street, more where one sees far along it and near the market. Rows as in the life plan, and which of them stand alone"""
    C, b = paved(); st_ = 2.; x, z = np.meshgrid(np.arange(GX + 1, GX + GN[1] / 2 - 1, st_), np.arange(GZ + 1, GZ + GN[0] / 2 - 1, st_)); x, z = x.ravel() + rng.uniform(-.8, .8, x.size), z.ravel() + rng.uniform(-.8, .8, z.size); c = C[np.clip((z - b[1]).astype(int), 0, C.shape[0] - 1), np.clip((x - b[0]).astype(int), 0, C.shape[1] - 1)]
    earth = np.zeros(len(x), bool); i_, _ = _T.query_nearest(shapely.points(x, z), max_distance=4.5, all_matches=False); earth[i_] = True          # named streets without paving count too, but only the way itself, not the yards beside it
    m = (np.isin(c, (2, 3, 4)) | (c == 1) & earth) & (dot(DT, x, z) > .5) & shapely.contains_xy(P['ring'], x, z); x, z = x[m], z[m]; m = ~wet(x, z); court = shapely.STRtree(P['courts']); inn = court.query(shapely.points(x, z), predicate='within')[0]; m[inn] = False; x, z = x[m], z[m]
    t = rays(x, z, 90.); w = (t[:8] + t[8:]).min(0).clip(2.5, 40); see = t.max(0); near = np.exp(-(np.hypot(x + 150, z - 145) / 800) ** 2); far_ = np.clip((see - 40) / 45, 0, 1); full = fullness(x, z); rho = full * (.8 + .3 * far_) * (.45 + .55 * near) * np.where((w < 3.3) & (full < 2), .7, 1.); lam = np.where(full > 2, .026, np.where(w < STREET, rho / w, .006 * np.minimum(1, full * 2))) * st_ ** 2
    for (cx, cz), R_, n_ in SQUARES: i_ = (np.hypot(x - cx, z - cz) < R_) & (w >= 14) & (full < 2); lam[i_] = n_ / max(1, i_.sum())
    lam = np.maximum(0, lam * GROW); want = lam.sum(); lam *= min(1, cap / want); print(f'street ground {len(x) * st_ ** 2 / 1e4:.1f} ha, people wanted {want:.0f}, given {lam.sum():.0f}')
    kinds, pk = zip(*dict(p_tunic=22, p_tunic2=20, p_gown=14, p_woman=22, p_basket=8, p_friar=5, p_porter=6, p_worker=5).items()); pk = np.array(pk) / sum(pk); rows, alone = [], set(); mean = .15 * 3.4 + .85          # drawn tile by tile, so that chance leaves no long street bare
    o = np.lexsort((rng.random(len(x)), (x // 25).astype(int), (z // 25).astype(int))); cs = np.cumsum(lam[o] / mean); hit = o[np.where(np.diff(np.floor(cs + rng.random()), prepend=0) > 0)[0]]
    for i in rng.permutation(hit):
        n = int(rng.choice([2, 3, 3, 4, 5])) if (g := rng.random()) < .15 else 1; a = rng.uniform(0, 6.28)
        if n == 1 and g > .94: alone.add(len(rows))
        for j in range(n): q = rng.normal(0, .35, 2) if n > 1 else (0, 0); rows.append((str(rng.choice(kinds, p=pk)), [float(x[i] + q[0]), float(z[i] + q[1]), a + rng.normal(0, .5)]))
    for name, D in DECKS.items():          # over the bridges, in both directions; on the working bridge to Oltrarno the most
        if name == 'vecchio': continue          # has its people from the life plan
        x0, z0, x1, z1, hw = D[:5]; L_ = np.hypot(x1 - x0, z1 - z0); n_ = dict(carraia=120, trinita=52, grazie=105)[name]
        for u in (np.arange(n_) + rng.uniform(.1, .9, n_)) / n_: v = rng.uniform(-1, 1) * (hw - .8); q = [x0 + (x1 - x0) * u + (z1 - z0) / L_ * v, z0 + (z1 - z0) * u - (x1 - x0) / L_ * v]; rows.append((str(rng.choice(['p_porter', 'p_worker', 'p_basket', 'p_tunic', 'p_woman', 'p_gown'], p=[.24, .2, .14, .2, .16, .06])), [float(q[0]), float(q[1]), float(np.arctan2(x1 - x0, z1 - z0) + (np.pi if rng.random() < .5 else 0))]))
    print('  rows drawn in the first 80 m at 82,-361:', sum(1 for _, q in rows if inside_street(q)), flush=True); return rows, alone
def inside_street(q, x=82, z=-361, heading=213, n=80, w=9): a = np.radians(heading); f = (np.sin(a), -np.cos(a)); u = (q[0] - x, q[1] - z); return 0 < u[0] * f[0] + u[1] * f[1] < n and abs(-u[0] * f[1] + u[1] * f[0]) < w
STREET, EDGE = 19., 1.95          # wider than this is a square; in a street nobody stands farther than this from a wall, so that the line of flight stays open
def aside(x, z, room=.32):
    """a street, but not at its wall: the way to the nearest wall, or nothing"""
    d, v = towall(x, z); return (d, v) if d > room and breadth(x, z)[0] < STREET else (d, None)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dyes import ROWS as DYES
import dyes as _d; _t = json.load(open(ROOT + 'dyes.json'))['cloth']; _x = [k for k, v in _d.D.items() if np.abs(np.array(_t.get(k, (9, 9, 9))[:3]) - v).max() > 1e-4]; assert not _x, ('data/florence/dyes.json is older than dyes.py: run tools/art/dyes.py', _x)
DEST = sys.argv[1] if len(sys.argv) > 1 else ROOT + 'people/crowd.json.gz'          # a file name as argument: a trial run that leaves the town alone
HAVE = json.load(open(os.environ.get('CAST_LIST', ROOT + 'people/cast.json'))); ALL = {k: v['clips'] for k, v in HAVE.items()}; CL = {k: v['clips'] for k, v in HAVE.items() if not v.get('beast')}; SP = {k: v['speed'] for k, v in HAVE.items()}
BLUE = ('matteo', 'matteo2')          # the dyer with woad on his arms: only where wool is dyed, elsewhere he looks like a fault in the picture
def kin(l): l = [w for w in l if w not in BLUE]; return l + [w + '2' for w in l if w + '2' in CL]          # the second bodies go wherever the first ones go
RICH = 'bono lorenzo piero lucrezia caterina tommaso sandra'.split(); WORK = 'matteo cecco ciuto vanni gio nannina mea monna ginevra tommaso'.split(); MIX = 'tommaso vanni piero gio lorenzo bartolo cecco ginevra sandra monna mea caterina lucrezia nannina tessa bono matteo'.split()
KIND = dict(p_tunic='tommaso vanni nanni piero cecco nello gio matteo'.split(), p_tunic2='vanni tommaso piero nanni nello gio cecco'.split(), p_gown='bono lorenzo bartolo tommaso piero'.split(), p_woman='ginevra sandra monna caterina lucrezia mea nannina tessa'.split(), p_basket='lapa mea nannina ginevra'.split(), p_friar='domenico antonio'.split(), p_porter=['beppe', 'matteo', 'nello'], p_worker='matteo cecco nanni ciuto'.split(), p_sit=['duccio', 'nora'])
RICH, WORK, MIX = kin(RICH), kin(WORK), kin(MIX); KIND = {k: kin(v) for k, v in KIND.items()}; VATS = np.array([q[1:3] for q in STR['places'] if q[0] == 'dyer'] or [[9e9, 9e9]]); dyehouse = lambda x, z: bool(np.hypot(*(VATS - (x, z)).T).min() < 28) or int(zone([x], [z])[0]) == 0
TOOLS = set('berto maso bindo neri meo tano'.split()); KIND['p_basket'] += kin(['agnola']); KIND['p_porter'] += kin(['agnola'])
for k in KIND: KIND[k] = [w for w in KIND[k] if w in CL] or [w for w in CL if 'walk' in CL[w]]
placed = []; from collections import defaultdict; cell = defaultdict(list)
def pick(opts, x, z, need=None, gap=16.):
    """somebody whose twin is far away"""
    o = [w for w in opts if need is None or need in CL[w]] or [w for w in CL if need is None or need in CL[w]]; best = None; o = o if dyehouse(x, z) else [w for w in o if w not in BLUE] or [w for w in CL if w not in BLUE and (need is None or need in CL[w])]
    for w in rng.permutation(o):
        d = min([np.hypot(x - a, z - b) for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, c in cell[(int(x // 30) + i, int(z // 30) + j)] if c == w], default=99.); 
        if d > gap: best = w; break
        if best is None or d > best[1]: best = (w, d) if not isinstance(best, str) else best
    w = best if isinstance(best, str) else best[0]
    if not isinstance(best, str) and best[1] < gap * .5:
        o2 = [w for w in CL if w not in opts and w not in BLUE and w not in TOOLS and (need is None or need in CL[w]) and w not in ('beppe', 'lapa', 'nanni', 'nello', 'domenico', 'antonio', 'duccio', 'nora')]
        return pick(o2, x, z, need, gap) if o2 and len(opts) != len(o2) and gap > 5 and not getattr(pick, 'deep', False) and setattr(pick, 'deep', True) is None else w
    return w
def note(x, z, w): cell[(int(x // 30), int(z // 30))].append((x, z, w))
stand, walk = [], []; SG = defaultdict(list)
def by(x, z, r=8.): k = int(np.ceil(r / 8)); return [s_ for i in range(-k, k + 1) for j in range(-k, k + 1) for s_ in SG.get((int(x // 8) + i, int(z // 8) + j), ())]
def mind(x, z): return min([np.hypot(s_[0] - x, s_[1] - z) for s_ in by(x, z)], default=9.)
def chosen():
    """street.json offers a place for a pair of hands at every counter, table and window of the city. How many of them are filled goes by how full the street is; players of one table come or stay away together; beasts under a yoke or a load always"""
    P_ = STR['places']
    if len(P_) < 5000: return P_
    f = np.minimum(1., .30 + .70 * fullness(np.array([q[1] for q in P_]), np.array([q[2] for q in P_]))); f = np.where(zone(np.array([q[1] for q in P_]), np.array([q[2] for q in P_])) == 8, f * .95, np.where(zone(np.array([q[1] for q in P_]), np.array([q[2] for q in P_])) == 100, f * .62, f)); base = dict(window=.11, buyer=.20, seller=.45, work=.18, sit=.17, player=.28, lean=.15, hen=.30, dog=.5, talk=.7, walk=.9, cloth=.7); h = lambda q, c: float(np.random.default_rng(int(q[1] // c) * 7919 + int(q[2] // c) + 10 ** 8).random()); return [q for q, f_ in zip(P_, f) if q[0] not in base or (round(q[1], 2), round(q[2], 2)) in UNDERWAY or (h(q, 3.) if q[0] in ('player', 'hen', 'talk') else rng.random()) < base[q[0]] * f_]
def add(x, z, a, w, clip, y=None): stand.append([round(float(x), 2), round(float(z), 2), round(float(a) % 6.2832, 3), str(w), clip, int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), y]); note(x, z, w); SG[(int(x // 8), int(z // 8))].append(stand[-1])
rows = [(k, r) for k, v in LIFE.items() if k.startswith('p_') for r in v]; _f = fullness(np.array([q[0] for _, q in rows]), np.array([q[1] for _, q in rows])); _h = lambda q: float(np.random.default_rng(int(q[0] // 5) * 7919 + int(q[1] // 5) + 10 ** 8).random()); n_ = len(rows); rows = [(k, q) for (k, q), f_ in zip(rows, _f) if k == 'p_sit' or len(q) > 7 or _h(q) < min(1., .15 + f_ * .5)]; print('of the first life plan kept:', len(rows), 'of', n_); more, alone = fill(); alone = {i + len(rows) for i in alone}; rows += more; X = np.array([r[:2] for _, r in rows]); used = np.zeros(len(rows), bool); from scipy.spatial import cKDTree; T = cKDTree(X)
stalls = np.array([r[:3] for k in ('stall', 'stall_big') for r in LIFE.get(k, [])]); TS = cKDTree(stalls[:, :2]); singles = []
st = lambda w, seq: next((c for c in seq if c in CL[w]), [c for c in CL[w] if c != 'walk'][0] if any(c != 'walk' for c in CL[w]) else 'walk')
# those with something to do come first; nobody else is put in their places
ROLE = dict(work=('ciuto cecco vanni matteo'.split(), ('bend', 'rest', 'talk', 'listen')), seller=('gio nannina mea lorenzo monna vanni tommaso tessa cecco bartolo ginevra ciuto'.split(), ('counter', 'talk', 'listen')), buyer=(MIX, ('counter', 'listen', 'talk')), sit=('gio tessa bartolo matteo'.split(), ('sit',)), lean=('tommaso piero gio vanni cecco'.split(), ('lean', 'listen')), sweep=(['nello'], ('sweep', 'listen')), barber=(['gio'], ('shave',)), birds=(['tano'], ('birds', 'listen')), player=(['duccio', 'bartolo', 'gio'], ('play',)), chess=(['duccio', 'bartolo'], ('chess', 'play')), butcher=(['berto'], ('chop', 'listen')), dyer=(['bindo'], ('stir', 'listen')), smith=(['maso'], ('hammer', 'listen')), cloth=(['neri'], ('measure', 'listen')), beggar=(['meo'], ('beg', 'listen')), water=(['agnola'], ('talk', 'listen')), window=('ginevra sandra lucrezia caterina mea nannina bartolo tessa'.split(), ('counter', 'listen', 'look')))
did = defaultdict(int); WORKS = set(); n_ = len(STR['places']); FULL = n_ > 5000; STR['places'] = chosen(); print('places of street.json filled:', len(STR['places']), 'of', n_, flush=True)
ROLE = {k: (v[0] if k == 'dyer' else kin(v[0]), v[1]) for k, v in ROLE.items()}; ZONES = [(a, (b + [w + '2' for w in b if w + '2' in CL]) if i == 0 else kin(b), c) for i, (a, b, c) in enumerate(ZONES)]; ROLE.update(talk=(MIX, ('talk', 'listen', 'rest')), pedlar=(kin('nannina gio vanni cecco'.split()), ('talk', 'counter'))); rows += [(str(rng.choice(['p_tunic', 'p_tunic2', 'p_woman', 'p_basket', 'p_porter', 'p_worker', 'p_gown'], p=[.2, .18, .26, .12, .08, .08, .08])), [p_[1], p_[2], p_[3]]) for p_ in STR['places'] if p_[0] == 'walk']; X = np.array([r[:2] for _, r in rows]); used = np.zeros(len(rows), bool); T = cKDTree(X); STR['places'] = [p_ for p_ in STR['places'] if p_[0] != 'walk']
for role, x, z, a, h in STR['places']:
    if role not in ROLE: did['not for people: ' + role] += 1; continue
    who, how = ROLE[role]; who, how = (kin('ciuto cecco vanni nanni gio'.split()), ('rest', 'listen', 'talk')) if (round(x, 2), round(z, 2)) in UNDERWAY else (who, how); near_ = {s_[3] for s_ in by(x, z, 16) if np.hypot(s_[0] - x, s_[1] - z) < 16}
    if role in ('dyer', 'smith', 'butcher', 'cloth') and who[0] in near_: who, how = dict(dyer=['matteo', 'matteo2', 'nanni', 'cecco'], smith=['ciuto', 'vanni'], butcher=['gio', 'cecco'], cloth=['lorenzo', 'tommaso', 'vanni'])[role], ('bend', 'rest', 'talk', 'listen')          # never two alike side by side: the second one is somebody else of that trade
    who = [w for w in who if w in CL]; ok = [w for w in who if how[0] in CL[w]] or ([] if role in ('sit', 'barber', 'player', 'chess') else [w for w in who if any(c in CL[w] for c in how)])
    here = locals_(x, z)          # behind and before the counters stand those who belong to the street
    if role == 'seller' and 'neri' in CL and here is ZONES[1][1] and rng.random() < .45: ok, how = ['neri'], ('measure', 'listen')
    elif role in ('seller', 'buyer', 'work', 'lean') and here and rng.random() < .6: ok = [w for w in here if w in CL and how[0] in CL[w]] or ok
    if role == 'buyer' and ok and rng.random() < .5: ok = [w for w in who if 'listen' in CL[w] or 'talk' in CL[w]]; how = how[1:] if rng.random() < .5 else how[:0:-1]
    if not ok: did['nobody yet: ' + role] += 1; continue
    if role == 'seller' and towall(x, z)[0] < 1.6: d_, v_ = towall(x, z); x, z = np.array([x, z]) + v_ * (d_ + .72); a = np.arctan2(-v_[0], -v_[1]) + rng.normal(0, .12)          # the shop's own counter is .58 m deep: he stands behind it, in the opening
    pick.deep = True; w = pick(ok, x, z, gap=12.)
    if role not in ('butcher', 'smith', 'dyer', 'barber', 'birds', 'beggar') and any(s_[3] == w and np.hypot(s_[0] - x, s_[1] - z) < 9 for s_ in by(x, z, 9)):          # a twin near by: somebody else does it, in the next best way
        for h_ in how + (('counter', 'rest', 'talk') if role == 'work' else ('rest',) if role not in ('sit', 'player', 'chess') else ()):
            o_ = [v for v in CL if v not in TOOLS and h_ in CL[v] and (v not in BLUE or dyehouse(x, z)) and not any(s_[3] == v and np.hypot(s_[0] - x, s_[1] - z) < 9 for s_ in by(x, z, 9))]
            if o_: w = str(rng.choice(o_)); how = (h_,); break
    add(x, z, a, w, st(w, how), round(h - 41.8, 2) if role == 'window' else None); WORKS.add((stand[-1][0], stand[-1][1])); did[role] += 1
    if role == 'barber' and 'duccio' in CL: add(x + .50 * np.sin(a) + .02 * np.cos(a), z + .50 * np.cos(a) - .02 * np.sin(a), a + 1.45, 'duccio', 'sit', None); WORKS.add((stand[-1][0], stand[-1][1]))          # his customer, on a stool of his own
if STR['places']: print('with something to do:', dict(did))
# ---- the animals: what stands comes before the people, so that these find their places round it. GHOST: points of a long body, for who walks past
GHOST, LED = [], []; HERD = dict(dog=['dog', 'dog2'], hen=['hen', 'hen2'], horse=['horse', 'horse2'], mule=['mule', 'mule2', 'mule3', 'donkey', 'donkey2'], cat=['cat'], sow=['sow'], lion=['lion'], lioness=['lioness'], ox=['ox']); HERD = {k: [w for w in v if w in ALL] for k, v in HERD.items()}; way_ = lambda w, seq: next((c for c in seq if c in ALL[w]), 'stand'); zoo = defaultdict(int)
def beast(k, x, z, a, how=('stand',)): w = str(rng.choice(HERD[k])); add(x, z, a, w, way_(w, how)); WORKS.add((stand[-1][0], stand[-1][1])); zoo[k + ' stands'] += 1; GHOST.extend([(x + np.sin(a) * t, z + np.cos(a) * t) for t in ((-.8, -.4, .4, .8, 1.15) if k in ('horse', 'mule', 'ox', 'sow', 'lion') else (-.2, .2))]); return w
for role, x, z, a, h in STR['places']:
    role = 'horse' if role == 'rider' else role          # no riders yet: the horse waits
    if HERD.get(role): beast(role, x, z, a + (rng.normal(0, .5) if role in ('hen', 'dog') else 0), ('sniff', 'stand') if role == 'dog' and rng.random() < .45 else ('sit', 'stand') if role == 'dog' and rng.random() < .45 else ('peck', 'stand') if role == 'hen' and rng.random() < .7 else ('stand',))
def yard(lx, lz, lh, t=.32, x=74, z=437): c, s_ = np.cos(t), np.sin(t); return x + lx * c + lz * s_, z - lx * s_ + lz * c, lh + t          # the lions' yard behind the palace, its own measures
if HERD['lion']: beast('lion', *yard(-1.5, 2.6, 1.2), ('lie',)); beast('lioness' if HERD['lioness'] else 'lion', *yard(.6, -.5, -1.3), ('stand',)); beast('lioness' if HERD['lioness'] else 'lion', *yard(-.3, -4.2, .15), ('lie',))
if HERD['sow'] and not FULL:          # a sow in a poor side street, far from the squares
    for i in rng.permutation(len(rows)):
        if zoo['sow stands'] >= 12: break
        x, z = rows[i][1][:2]; b_ = float(breadth(x, z)[0])
        if not 2.6 < b_ < 6 or np.hypot(x - 60, z - 200) < 330 or len(rows[i][1]) > 7: continue
        d, v = towall(x, z); q = np.array([x, z]) + v * (d - .7); a = np.arctan2(v[1], -v[0])
        if clear(np.array([q[0]]), np.array([q[1]]))[0] > .3 and mind(*q) > 1.5: beast('sow', *q, a, ('sniff',))
for x, z, _ in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/mules.json')) if HERD['mule'] and not FULL else []:          # the old places of the mules: along a wall, a third of them riding horses, every second with his man at the head
    d, v = towall(x, z); k = 'horse' if HERD['horse'] and rng.random() < .3 else 'mule'
    if d < 6: x, z = np.array([x, z]) + v * (d - .62); a = np.arctan2(v[1], -v[0]) + (np.pi if rng.random() < .5 else 0)
    else: a = rng.uniform(0, 6.28)
    q = np.array([[x + np.sin(a) * t, z + np.cos(a) * t] for t in (-.9, 0, .6, 1.3)])
    if (clear(q[:, 0], q[:, 1]) < .24).any() or wet(q[:, 0], q[:, 1]).any() or inside_street((x, z)) or min(mind(*p_) for p_ in q) < .9: zoo['no room'] += 1; continue
    beast(k, x, z, a); side_ = 1 if d >= 6 or np.dot([np.cos(a), -np.sin(a)], v) < 0 else -1; hx, hz = x + np.sin(a) * 1.05 + np.cos(a) * .62 * side_, z + np.cos(a) * 1.05 - np.sin(a) * .62 * side_
    if rng.random() < .5 and free(hx, hz, .3)[0]: pick.deep = True; w = pick([w for w in KIND['p_worker'] + ['vanni', 'gio'] if w in CL], hx, hz); add(hx, hz, a - 2.0 * side_, w, st(w, ('rest', 'listen', 'talk'))); WORKS.add((stand[-1][0], stand[-1][1])); zoo['man with him'] += 1
if 'tano' in CL:          # the man with the bird cage: one in the test street, the others by the stalls of the markets
    spots = [(77.2, -338.4)] + [tuple(stalls[i][:2] + rng.normal(0, 2.2, 2)) for i in rng.permutation(len(stalls))[:60]]; got_ = []
    for x, z in spots:
        if len(got_) >= 6 or any(np.hypot(x - a, z - b) < 60 for a, b in got_) or not free(x, z, .5)[0]: continue
        if mind(x, z) < 1.: continue
        d, v = towall(x, z); add(x, z, np.arctan2(-v[0], -v[1]) + rng.normal(0, .6), 'tano', st('tano', ('birds', 'listen'))); WORKS.add((stand[-1][0], stand[-1][1])); got_.append((x, z))
    print('bird sellers:', len(got_))
if 'meo' in CL:          # beggars by the churches: where the wall of the church looks on the widest open ground. The great churches have theirs from street.json (role beggar)
    got_ = [s_[:2] for s_ in stand if s_[3] == 'meo']
    for p_ in (q for q in P['plots'] if q['kind'] == 'church' and q.get('id') not in rep and P['ring'].contains(q['g'].centroid)):
        g_ = p_['g'] if p_['g'].geom_type == 'Polygon' else max(p_['g'].geoms, key=lambda u: u.area); e_ = g_.exterior; c_ = np.array([e_.interpolate(t).coords[0] for t in np.arange(0, e_.length, 1.3)]); d_ = np.roll(c_, -1, 0) - np.roll(c_, 1, 0); n_ = np.stack([d_[:, 1], -d_[:, 0]], 1) / (np.linalg.norm(d_, axis=1, keepdims=True) + 1e-9); n_ *= 1 if not g_.contains(Point(*(c_[0] + n_[0] * .4))) else -1; q_ = c_ + n_ * .55; ok_ = free(q_[:, 0], q_[:, 1], .36)
        if not ok_.any(): continue
        see_ = rays(q_[:, 0] + n_[:, 0] * .6, q_[:, 1] + n_[:, 1] * .6, 30.).mean(0) * ok_; k_ = int(np.argmax(see_))
        if see_[k_] < 3 or any(np.hypot(q_[k_][0] - a, q_[k_][1] - b) < 35 for a, b in got_) or mind(*q_[k_]) < .8: continue
        add(*q_[k_], np.arctan2(*n_[k_]) + rng.normal(0, .25), 'meo', st('meo', ('beg', 'listen'))); WORKS.add((stand[-1][0], stand[-1][1])); got_.append(tuple(q_[k_]))
    print('beggars:', len(got_))
def room_(x, z, r=.62): return free(x, z, .32)[0] and mind(x, z) > r
def task(x, z, a, opts, how, r=.62):
    if not room_(x, z, r): return False
    pick.deep = True; w = pick([w for w in opts if w in CL], x, z, gap=9.); add(x, z, a, w, st(w, how)); WORKS.add((stand[-1][0], stand[-1][1])); return True
tasks = defaultdict(int); carts_ = defaultdict(int); _pg = defaultdict(list); [_pg[(int(q[1] // 8), int(q[2] // 8))].append(q) for q in STR['places'] if q[0] in ('ox', 'mule', 'horse', 'rider')]
def near_places(x, z, r_): return [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in _pg[(int(x // 8) + i, int(z // 8) + j)] if np.hypot(q[1] - x, q[2] - z) < r_]
PL_ = [p for p in STR['places'] if p[0] in ('player', 'chess')]; seen_ = set()
for i, p in enumerate(PL_):          # a ring of lookers-on round every game
    m = np.array([p[1] + .28 * np.sin(p[3]), p[2] + .28 * np.cos(p[3])])
    if any(np.hypot(*(m - q)) < 1. for q in seen_): continue
    seen_.add(tuple(m))
    for t in np.arange(0, 6.28, 6.283 / 7) + rng.uniform(0, .6):
        if abs((t - p[3] + np.pi / 2) % np.pi - np.pi / 2) < .5 or rng.random() < .2: continue
        R_ = rng.uniform(1.02, 1.3); tasks['round a game'] += task(m[0] + np.sin(t) * R_, m[1] + np.cos(t) * R_, t + np.pi + rng.normal(0, .12), MIX + WORK, [('listen', 'talk'), ('rest', 'listen'), ('talk', 'listen')][int(rng.integers(3))], .5)
for s_ in [s_ for s_ in stand if s_[7] is not None and s_[3] in CL]:          # a call from the window to somebody below
    if rng.random() > .45: continue
    e = rng.choice([-1, 1]) * rng.uniform(.3, 1.3); d_ = rng.uniform(1.9, 2.8)
    if task(s_[0] + np.sin(s_[2]) * d_ + np.cos(s_[2]) * e, s_[1] + np.cos(s_[2]) * d_ - np.sin(s_[2]) * e, s_[2] + np.pi, MIX, ('look', 'listen', 'talk')): s_[4] = st(s_[3], ('talk', 'counter')); tasks['called from a window'] += 1
for t_ in [t for t in STR['things'] if t[0] in ('cart', 'wain', 'handcart', 'load', 'bales', 'casks', 'rollcask', 'timber')] + [['cart', r_[0], r_[1], r_[2], 1.0, 1.9, 2] for k, v in LIFE.items() if k.startswith('cart') for r_ in v]:          # loading and unloading
    bare = t_[0] in ('cart', 'wain', 'handcart') and not any(q[0] in ('ox', 'mule', 'horse', 'rider') for q in near_places(t_[1], t_[2], 4.2)); carts_[('with a beast', 'without')[bare]] += t_[0] in ('cart', 'wain', 'handcart')
    if not bare and FULL and rng.random() > .32 * min(1., float(fullness(np.array([t_[1]]), np.array([t_[2]]))[0])): continue
    a = t_[3]; c_, s2 = np.cos(a), np.sin(a); got_ = 0
    for lx, lz, la in ((t_[4] + .55, rng.uniform(-.5, .5) * t_[5], -np.pi / 2), (-t_[4] - .55, rng.uniform(-.5, .5) * t_[5], np.pi / 2), (rng.uniform(-.3, .3), t_[5] + .6, np.pi), (rng.uniform(-.3, .3), -t_[5] - .6, 0.)):
        if got_ < (1 if bare and rng.random() < .6 else 2) and (rng.random() < .7 or bare and not got_) and task(t_[1] + lx * c_ + lz * s2, t_[2] - lx * s2 + lz * c_, a + la, kin('cecco nannina ciuto vanni gio nanni'.split()), ('bend', 'rest', 'talk') if rng.random() < .65 else ('talk', 'rest')): got_ += 1; tasks['at a load or cart'] += 1
for t_ in [t for t in STR['things'] if t[0] in ('cart', 'wain', 'handcart')] + [['cart', r_[0], r_[1], r_[2], 1.0, 1.9, 2] for k, v in LIFE.items() if k.startswith('cart') for r_ in v]:          # no cart is left alone: its beast, or its man as near as there is room
    if near_places(t_[1], t_[2], 4.2) or any(s_[3] in CL and np.hypot(s_[0] - t_[1], s_[1] - t_[2]) < 3. for s_ in by(t_[1], t_[2])): continue
    a = t_[3]; c_, s2 = np.cos(a), np.sin(a); ok_ = False
    for m_ in (.50, .38, .30):
        for lx, lz in [(e * (t_[4] + m_), f * t_[5]) for f in (.6, -.6, 0., .95, -.95) for e in (1, -1)] + [(f, e * (t_[5] + m_ + .1)) for e in (1, -1) for f in (0., .5, -.5)]:
            x, z = t_[1] + lx * c_ + lz * s2, t_[2] - lx * s2 + lz * c_
            if free(x, z, m_ - .12)[0] and mind(x, z) > .5: pick.deep = True; w = pick(kin('cecco nannina ciuto vanni gio nanni'.split()), x, z, gap=9.); add(x, z, np.arctan2(t_[1] - x, t_[2] - z) + rng.normal(0, .5), w, st(w, ('bend', 'rest', 'talk'))); WORKS.add((stand[-1][0], stand[-1][1])); ok_ = True; break
        if ok_: break
    tasks['last cart given a man' if ok_ else 'cart without man or beast'] += 1
    if not ok_: print('   no room by the cart at', t_[1], t_[2])
for i in rng.permutation(len(stalls)):          # at the stalls: who bargains with both hands, who feels the goods
    x, z, a = stalls[i]
    for t in np.arange(7) * .9 + rng.uniform(0, 6.28):
        if rng.random() < .58: continue
        R_ = rng.uniform(2.06, 2.4) + .9 * (min((np.hypot(r_[0] - x, r_[1] - z) for k, v in LIFE.items() if k.startswith('stall_big') for r_ in v), default=9) < .1); tasks['round a stall'] += task(x + np.sin(t) * R_, z + np.cos(t) * R_, t + np.pi + rng.normal(0, .2), MIX + ['nannina', 'nello', 'agnola'], [('talk',), ('bend', 'talk'), ('listen', 'rest'), ('talk', 'listen')][int(rng.integers(4))], .55)
def market():
    """the open middle of the old market on a market day: knots of talkers, porters set down their load, mules and asses of the country people tied among the rows, each with somebody by it"""
    x0, z0, x1, z1 = MERC.bounds; Q = np.stack([rng.uniform(x0, x1, 9000), rng.uniform(z0, z1, 9000)], 1); Q = Q[shapely.contains_xy(MERC, Q[:, 0], Q[:, 1])]; Q = Q[clear(Q[:, 0], Q[:, 1]) > .95]; c_ = []; n_b = 0
    for x, z in Q:          # first the animals: they need the most room
        if n_b >= 14: break
        a = rng.uniform(0, 6.28); t_ = np.array([-1.2, -.6, 0, .6, 1.4]); u, v = x + np.sin(a) * t_, z + np.cos(a) * t_
        if (clear(u, v) < .55).any() or min(mind(i, j) for i, j in zip(u, v)) < .95 or any(np.hypot(x - i, z - j) < 7 for i, j in c_): continue
        k = 'mule' if HERD_M else None
        if not k: break
        w = str(rng.choice(HERD_M)); add(x, z, a, w, 'stand'); WORKS.add((stand[-1][0], stand[-1][1])); GHOST0.extend(zip(u, v)); c_.append((x, z)); n_b += 1; e = rng.choice([-1, 1]); task(x + np.sin(a) * 1.0 + np.cos(a) * .7 * e, z + np.cos(a) * 1.0 - np.sin(a) * .7 * e, a - 1.9 * e, kin(['cecco', 'nannina', 'agnola', 'gio', 'mea']), ('rest', 'talk', 'listen'), .5)
    g_ = 0
    for x, z in Q[::-1]:
        if g_ >= 24: break
        if mind(x, z) < 1.5 or any(np.hypot(x - i, z - j) < 3.0 for i, j in c_): continue
        n = int(rng.choice([2, 2, 3, 3, 4, 5])); R_ = .40 + .11 * n; a0 = rng.uniform(0, 6.28); k = 0
        for j in range(n): a = a0 + 5.2 * (j + rng.uniform(-.2, .2)) / n; k += task(x + np.sin(a) * R_ * rng.uniform(.9, 1.15), z + np.cos(a) * R_ * rng.uniform(.9, 1.15), a + np.pi + rng.normal(0, .15), kin(['agnola', 'lapa', 'beppe', 'nello', 'mea', 'nannina', 'gio', 'monna', 'cecco']) if rng.random() < .55 else MIX, ('talk', 'listen') if j == 0 else [('listen', 'talk'), ('talk', 'listen'), ('rest', 'listen')][int(rng.integers(3))], .42)
        if k: c_.append((x, z)); g_ += 1
    print('old market: animals tied', n_b, 'knots', g_)
GHOST0 = []; HERD_M = [w for w in ('mule', 'mule2', 'mule3', 'donkey', 'donkey2') if w in ALL]; market(); GHOST.extend(GHOST0); print('carts:', dict(carts_))
print('at work and play:', dict(tasks))
AN = np.array([s_[:2] for s_ in stand if s_[3] not in CL] + GHOST or [[9e9, 9e9]]); used |= cKDTree(AN).query(X)[0] < .8
PL = cKDTree(np.array([p[1:3] for p in STR['places']] + [s_[:2] for s_ in stand] or [[9e9, 9e9]])); used |= PL.query(X)[0] < .75; busy = lambda s: (s[0], s[1]) in WORKS
for i in rng.permutation(len(rows)):
    if used[i]: continue
    k, r = rows[i]; pick.deep = False
    if len(r) > 7 or k == 'p_sit': used[i] = True; pick.deep = k == 'p_sit'; w = pick(KIND[k], r[0], r[1], 'sit' if k == 'p_sit' else None); add(r[0], r[1], r[2], w, 'sit' if k == 'p_sit' and 'sit' in CL[w] else st(w, ('bend', 'talk', 'listen', 'look')), r[7] if len(r) > 7 else None); continue
    g = [j for j in T.query_ball_point(X[i], 1.55) if not used[j] and len(rows[j][1]) <= 7 and rows[j][0] != 'p_sit'][:5]
    if len(g) == 1: used[i] = True; singles.append(i); continue
    used[g] = True; road = False; c = X[g].mean(0); n = len(g); R = .40 + .13 * n + rng.uniform(0, .10); a0 = rng.uniform(0, 6.28); talker = rng.integers(n); opts = MIX if rng.random() < .55 else RICH if rng.random() < .5 else WORK; got = 0; here = locals_(*c); opts = [w for w in here if w in CL] if here and rng.random() < .7 else opts
    dw, v = aside(*c); road = v is not None and rng.random() < ROAD
    if road: v2 = towall(*c)[1]; br_ = breadth(*c)[0]; c = c + v2 * (dw - br_ * rng.uniform(.26, .5)); v = None          # they have stopped where they met
    if v is not None: c = c + v * (dw - min(dw, R + .42))          # a knot in a street stands at the wall, drawn out along it
    argue = n == 2 and rng.random() < .5; R = .44 if argue else R          # two who argue: close, both with their hands
    for j in range(n):          # an uneven ring, a gap towards one side, the speaker a little inside
        a = a0 + 5.3 * (j + rng.uniform(-.22, .22)) / n; q = c + np.array([np.sin(a), np.cos(a)]) * (R * rng.uniform(.88, 1.16) - .06 * (j == talker))
        if v is not None:
            dq, vq = towall(*q); q = q + vq * max(0, dq - 1.7 - .2 * rng.random())
        if not free(*q, .32)[0]: continue
        pick.deep = False; kk = rows[g[j]][0]; w = pick(KIND[kk] if rng.random() < .45 and kk not in ('p_porter', 'p_basket') else opts, *q, 'talk' if j == talker else None); f = np.arctan2(c[0] - q[0], c[1] - q[1]) + rng.normal(0, .16); add(*q, f, w, 'talk' if (j == talker or argue) and 'talk' in CL[w] else st(w, ('listen', 'talk') if rng.random() < .85 else ('look', 'listen'))); got += 1; INROAD.add((stand[-1][0], stand[-1][1])) if road else None
river_ = lambda X, Z: shapely.contains_xy(river, X, Z)
ROOM = .95
AVOID = None
def corridor(x, z, a0, L, want=None, keep=0.):
    """feels its way along a street: keeps going, stays off the walls, likes a metre and a half from one of them"""
    pts = [(x, z)]; a = a0; b0 = float(breadth(x, z)[0]); want = want if want is not None else rng.uniform(1.0, 1.4) if b0 > STREET or rng.random() > ROAD * 1.35 else b0 * rng.uniform(.24, .5); far = want > 1.5; th = np.radians(np.array([0, 9, -9, 18, -18, 30, -30, 45, -45, 65, -65]))
    for _ in range(int(L / 1.5)):
        aa = a + th; px, pz = pts[-1][0] + np.sin(aa) * 1.5, pts[-1][1] + np.cos(aa) * 1.5; d = dot(DT, px, pz); d2 = dot(DT, pts[-1][0] + np.sin(aa) * 4.5, pts[-1][1] + np.cos(aa) * 4.5); s = np.minimum(d, 1.3) * 3 + np.minimum(d2, 1.3) * 2 - (1.1 if far else 2.6) * np.abs(d - want).clip(0, 2.0) - np.abs(th) * 2.0 - 99 * (d < .90) - 99 * (wet(px, pz) | river_(px, pz) & ~ondeck(px, pz, ROOM)) - (99 * (AVOID.query(np.c_[px, pz])[0] < keep) + 2.5 * (AVOID.query(np.c_[px + np.sin(aa) * 1.5, pz + np.cos(aa) * 1.5])[0] < keep) if keep else 0); j = int(np.argmax(s))
        if s[j] < -20: break
        a = aa[j]; pts.append((px[j], pz[j]))
    return np.array(pts)
def smooth(p, it=3):
    for _ in range(it): q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p
def loop(line, o=.42):
    """out on one side, round, and back on the other"""
    d = np.gradient(line, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([d[:, 1], -d[:, 0]], 1); a, b = line + n * o, line - n * o; e1 = line[-1] + d[-1] * o * 1.55; e0 = line[0] - d[0] * o * 1.55; p = np.concatenate([a, [e1], b[::-1], [e0]]); p = smooth(p, 2); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; m = max(12, int(s[-1] / 1.15)); t = np.linspace(0, s[-1], m, endpoint=False); q = np.r_[p, p[:1]]; return np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1), s[-1]
SX = np.array([s[:2] for s in stand]); TSX = cKDTree(np.r_[SX, np.array(GHOST).reshape(-1, 2)]); print('  in that street after the knots:', sum(inside_street(s) for s in stand), flush=True)
# under way: a man with his mule, a step and a half before its nose, both at one speed; and dogs on their own business. The test street has one and two of them
def route(x, z, o, room, L, tries=10):
    global ROOM; ROOM = o + .55
    try: return route_(x, z, o, room, L, tries)
    finally: ROOM = .95
def route_(x, z, o, room, L, tries):
    for q in range(tries):
        l = corridor(x, z, rng.uniform(0, 6.28), L)
        if len(l) < 12: continue
        p, n_ = loop(l, o)
        if (clear(p[:, 0], p[:, 1]) > room).all() and not wet(p[:, 0], p[:, 1]).any() and TSX.query(p)[0].min() > room + .25: return p, n_
on_ca = lambda i: bool(np.hypot(rows[i][1][0] + 699.5, rows[i][1][1] - 317) < 50)          # the working bridge: loaded mules, wool carts
def near_first(n): o = [i for i in rng.permutation(singles) if on_ca(i)][:9] + [i for i in rng.permutation(singles) if inside_street(rows[i][1])] + list(rng.permutation(singles)); return o[:n]
taken = set()
if HERD['mule']:
    for i in near_first(160):
        if zoo['mule led'] >= 34 or zoo['mule led in the test street'] >= 1 and inside_street(rows[i][1]) or zoo['on the Carraia bridge'] >= 5 and on_ca(i): continue
        x, z = rows[i][1][:2]; bw = float(breadth(x, z)[0])
        if bw < 4.2: continue
        g = route(x, z, .85, .50, rng.uniform(40, 90))
        if g is None: continue
        p, L = g; w = str(rng.choice(HERD['mule'])); pick.deep = False; m = pick([m for m in kin(['gio', 'vanni', 'cecco', 'nanni']) if m in CL], x, z, 'walk'); a = float(rng.random()); v = round(float(rng.uniform(1.02, 1.18)), 3)
        walk.append([w, int(rng.integers(1000)), round(float(rng.normal(1, .02)), 3), round(a, 4), p, L, v]); walk.append([str(m), int(rng.integers(1000)), round(float(rng.normal(1, .015)), 3), round((a + 1.95 / L) % 1, 4), p, L, v]); note(*p[0], m); taken.add(i); zoo['mule led'] += 1; zoo['on the Carraia bridge'] += on_ca(i); zoo['mule led in the test street'] += inside_street((x, z))
if HERD['dog']:
    for i in near_first(220):
        if zoo['dog walks'] >= 90 or i in taken or zoo['dog walks in the test street'] >= 3 and inside_street(rows[i][1]): continue
        g = route(*rows[i][1][:2], .35, .24, rng.uniform(30, 80), 4)
        if g is None: continue
        walk.append([str(rng.choice(HERD['dog'])), int(rng.integers(1000)), round(float(rng.normal(1, .06)), 3), round(float(rng.random()), 4), g[0], g[1]]); taken.add(i); zoo['dog walks'] += 1; zoo['dog walks in the test street'] += inside_street(rows[i][1])
print('animals:', dict(zoo)); singles = [i for i in singles if i not in taken]
# the stream of a street: ways up one side and down the other, several beside each other where there is room. All on one way go at one pace, close together here and far apart there, so nobody is walked into; the ways differ in pace
LANE, MEMBERS, LANEPTS = {}, [], [np.zeros((0, 2))]; _lg = defaultdict(list)
def lane_near(x, z, r): return any(np.hypot(a - x, b - z) < r for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in _lg[(int(x // 3) + i, int(z // 3) + j)])
def spot(k, w, old=None):
    """a free place on way k, .95 m from the next one"""
    L = MEMBERS[k]['L']; u = np.array([v for i, v in MEMBERS[k]['at'].items() if i != old]); 
    for _ in range(40):
        a = float(rng.random()) if len(u) < 2 or rng.random() > .4 else float(u[rng.integers(len(u))] + rng.choice([-1, 1]) * rng.uniform(.95, 1.5) / L) % 1          # some go in twos and threes
        if not len(u) or (np.abs((u - a + .5) % 1 - .5) * L).min() > .95: return a
def lanes():
    global AVOID; AVOID = TSX; order = [rows[i][1][:2] for i in rng.permutation(singles)]; n_ = 0
    for x, z in order:
        if lane_near(x, z, 2.7) or dot(DT, [x], [z])[0] < .9: continue
        ln = None; w_ = float(breadth(x, z)[0]); t_ = rays(np.array([x]), np.array([z]), 60.)[:, 0]; a0 = float(np.argmax(t_)) * np.pi / 8; want = w_ * rng.uniform(.36, .5) if w_ < STREET else rng.uniform(2, 7)
        for keep in (1.5, 1.0, .72):
            a_, b_ = corridor(x, z, a0, rng.uniform(60, 130), want, keep), corridor(x, z, a0 + np.pi, rng.uniform(60, 130), want, keep); l = np.r_[b_[::-1], a_[1:]]
            if ln is None or len(l) > len(ln) * 1.35: ln = l
            if len(ln) > 48: break
        if len(ln) < 12: continue
        for _ in range(2): ln[1:-1] = (ln[:-2] + ln[1:-1] * 2 + ln[2:]) / 4
        d_ = np.gradient(ln, axis=0); d_ /= np.linalg.norm(d_, axis=1, keepdims=True) + 1e-9; n2 = np.stack([d_[:, 1], -d_[:, 0]], 1); ok = []
        for o in (.40, 1.08, 1.76, 2.44):
            g = np.ones(len(ln), bool)
            for q in (ln + n2 * o, ln - n2 * o): g &= (clear(q[:, 0], q[:, 1]) > .30) & ~wet(q[:, 0], q[:, 1]) & (TSX.query(q)[0] > .58)
            ok.append(g & (ok[-1] if ok else True))
        cnt = np.maximum(1, sum(g.astype(int) for g in ok)); full = fullness(ln[:, 0], ln[:, 1]); near = np.exp(-(np.hypot(ln[:, 0] + 150, ln[:, 1] - 145) / 800) ** 2); big = [np.hypot(ln[:, 0] - a, ln[:, 1] - b) < R for (a, b), R, _ in SQUARES]; zn_ = zone(ln[:, 0], ln[:, 1]); dens = np.where(full > 2, 1.9, np.maximum(full * np.where(zn_ == 8, .60, .37) * np.where(full > .5, 1., .5 + .5 * near), .36 * (big[0] | big[1]))) / cnt
        for o, g in zip((.40, 1.08, 1.76, 2.44), ok):
            e = np.flatnonzero(np.diff(np.r_[False, g, False])); 
            for a, b in e.reshape(-1, 2):
                for _ in range(5):
                    if b - a < 9: break
                    p, L = loop(ln[a:b], o)
                    if (clear(p[:, 0], p[:, 1]) > .27).all() and not wet(p[:, 0], p[:, 1]).any() and TSX.query(p)[0].min() > .5: break
                    a, b = a + 1, b - 1
                else: continue
                if b - a < 9: continue
                N = float(dens[a:b].sum() * 1.5); N = int(min(N + rng.random(), L / 2.0))
                if not N: continue
                v = float(rng.choice([.78, .98, 1.1, 1.2, 1.32], p=[.10, .2, .27, .27, .16]) * rng.uniform(.96, 1.04)); k = len(MEMBERS); MEMBERS.append(dict(L=L, at={})); p = p if rng.random() < .5 else p[::-1]; d2 = np.roll(p, -1, 0) - np.roll(p, 1, 0); n3 = np.stack([d2[:, 1], -d2[:, 0]], 1) / (np.linalg.norm(d2, axis=1, keepdims=True) + 1e-9); crew = [w for w in CL if 'walk' in CL[w] and abs(SP[w] - v) < .30]
                full_ = shapely.contains_xy(MERC, p[:, 0], p[:, 1]); BUY = [w for w in kin('lapa mea nannina agnola beppe nello monna'.split()) if w in crew] or crew
                for _ in range(N):
                    s0 = spot(k, None)
                    if s0 is None: break
                    q = p[int(s0 * len(p)) % len(p)]; here = [w for w in (locals_(*q) or []) if w in crew]; pick.deep = True; w = pick((BUY if full_[int(s0 * len(p)) % len(p)] and rng.random() < .55 else here if here and rng.random() < .6 else crew), *q, 'walk', gap=14.)
                    if w.rstrip('2') in ('beppe', 'lapa', 'agnola') and rng.random() < .4 and not full_[0]: w = pick(crew, *q, 'walk', gap=14.)
                    q_ = p + n3 * rng.uniform(-.11, .11); L2 = float(np.linalg.norm(np.roll(q_, -1, 0) - q_, axis=1).sum()); LANE[len(walk)] = k; MEMBERS[k]['at'][len(walk)] = s0; walk.append([str(w), int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), round(s0, 4), q_, L2, round(v * L2 / L, 3)]); note(*q, w); n_ += 1
                if len(MEMBERS) % 200 == 0: print('   ', len(MEMBERS), 'ways', n_, 'walkers', round(time.time() - _t), 's', flush=True)
                LANEPTS.append(p); [_lg[(int(a_ // 3), int(b_ // 3))].append((a_, b_)) for a_, b_ in p]
    return n_
_t = time.time(); print('streams: ways', len(MEMBERS), 'walkers', lanes(), 'ways', len(MEMBERS), round(time.time() - _t), 's', flush=True); LTR = cKDTree(np.concatenate(LANEPTS)); singles = [i for i in singles if on_ca(i) or rng.random() < .30]
for i in singles:
    k, r = rows[i]; x, z, a = r[:3]
    if LTR.query([x, z])[0] < .6 and rng.random() < .5: continue
    pick.deep = False; here = locals_(x, z); KIND['here'] = [w for w in here if w in CL] if here else []; k = 'here' if KIND['here'] and rng.random() < .55 else k; ds, js = TS.query([x, z]); dw, v = aside(x, z); street = v is not None
    if street and ds > 3.6 and dw > 1.4 and not (i not in alone and rng.random() < .5): x, z = np.array([x, z]) + v * (dw - rng.uniform(.4, 1.4)); a = np.arctan2(-v[0], -v[1]) + rng.normal(0, .7)
    if ds < 3.6: f = np.arctan2(stalls[js][0] - x, stalls[js][1] - z) + rng.normal(0, .3); w = pick(['gio', 'nannina'] if rng.random() < .3 else MIX, x, z); add(x, z, f, w, st(w, ('talk', 'bend', 'listen') if rng.random() < .5 else ('listen', 'talk'))); continue
    if i in alone or i < len(rows) - len(more) and rng.random() < .07 and k not in ('p_porter', 'p_basket'): w = pick(KIND[k], x, z); d = clear(np.array([x]), np.array([z]))[0]; add(x, z, a, w, st(w, ('look', 'listen') if rng.random() < .5 else ('listen', 'look'))); continue
    c = []; X0 = breadth(x, z)
    if X0[0] < STREET and rng.random() < .16:
        n_ = towall(x, z)[1]; a_ = np.arctan2(-n_[0], -n_[1]) + rng.normal(0, .35); p0 = np.array([x, z]) + n_ * max(0, towall(x, z)[0] - .95); q_ = [p0 + np.array([np.sin(a_), np.cos(a_)]) * t_ for t_ in np.arange(0, X0[0] * 1.5, 1.)]; L_ = [u for u in q_ if wall(*u[:, None])[0] > .9]; c += [np.array(L_)] if len(L_) >= 6 else []
    for q in range(0 if c else 8): c.append(corridor(x, z, a + q * np.pi / 4 + rng.normal(0, .2), rng.uniform(35, 95)))
    ok = False
    for best in sorted(c, key=lambda l: -len(l))[:5]:
        for cut in (len(best), len(best) * 3 // 4, len(best) // 2, len(best) // 3):
            if cut < (6 if X0[0] < STREET and len(c) == 1 else 8): break
            for lead in (0, 2) if len(best) > 9 else (0,):
                p, L = loop(best[lead:cut])
                if (clear(p[:, 0], p[:, 1]) > .27).all() and not wet(p[:, 0], p[:, 1]).any() and TSX.query(p)[0].min() > .5: ok = True; break
            if ok: break
        if ok: break
    if not ok: zoo['found no way'] += 1; w = pick(KIND[k], x, z); add(x, z, a, w, st(w, ('listen', 'look', 'talk'))); continue
    w = pick(KIND[k], x, z, 'walk'); p = p if rng.random() < .5 else p[::-1]; st0 = round(float(rng.random()), 4); v = round(float(np.clip(rng.normal(1.0, .13), .72, 1.34) * SP[w]), 3); walk.append([str(w), int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), st0, p, L, v]); note(*p[0], w)
    if k not in ('p_porter', 'p_basket', 'p_friar') and rng.random() < .34:          # somebody goes beside him, on the same way a step to the side, so that both stay level in the bends
        d_ = np.roll(p, -1, 0) - np.roll(p, 1, 0); n_ = np.stack([d_[:, 1], -d_[:, 0]], 1) / (np.linalg.norm(d_, axis=1, keepdims=True) + 1e-9)
        for e_ in rng.permutation([-1, 1]):
            q_ = p + n_ * .64 * e_; q_ = (np.roll(q_, 1, 0) + q_ * 2 + np.roll(q_, -1, 0)) / 4
            if not ((clear(q_[:, 0], q_[:, 1]) > .27).all() and not wet(q_[:, 0], q_[:, 1]).any() and TSX.query(q_)[0].min() > .5): continue
            L2 = float(np.linalg.norm(np.roll(q_, -1, 0) - q_, axis=1).sum()); m_ = pick(KIND[k] if rng.random() < .4 else MIX, x, z, 'walk'); walk.append([str(m_), int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), round((st0 + rng.normal(0, .12) / L) % 1, 4), q_, L2, round(v * L2 / L, 3)]); note(*q_[0], m_); zoo['walk two by two'] += 1; break
print('  after the single ones: stand', sum(inside_street(s) for s in stand), 'walkers whose way touches it', sum(any(inside_street(q) for q in w[4]) for w in walk), 'of', len(walk), flush=True)
print('  found no way:', zoo['found no way'], 'of', len(singles))
LEAD = {i + 1 for i, w in enumerate(walk) if w[0] in ('mule', 'mule2', 'mule3', 'ox', 'donkey', 'donkey2')}
# nobody walks through anybody: the start is moved, and who still collides stands still
pace = lambda w: w[6] if len(w) > 6 else SP[w[0]] * w[2]
def at(w, t): q, L = w[4], w[5]; s = (w[3] * L + t * pace(w)) % L / L * len(q); i = int(s); f = s - i; return q[i % len(q)] * (1 - f) + q[(i + 1) % len(q)] * f
tt = np.arange(0, 150, .5)
def tracks(w): q, L = w[4], w[5]; s = ((w[3] * L + tt * pace(w)) % L) / L * len(q); i = s.astype(int) % len(q); f = (s - s.astype(int))[:, None]; return q[i] * (1 - f) + q[(i + 1) % len(q)] * f
Tk = np.stack([tracks(w) for w in walk]) if walk else np.zeros((0, len(tt), 2)); dropped = set()
def clashes():
    """for each pair that meets closer than half a metre within 150 s: the one that has to give way"""
    bad = {}; beast_ = np.array([w[0] not in CL for w in walk]); lead_ = np.array([i in LEAD for i in range(len(walk))]); ph = np.array([pace(w) / w[5] for w in walk]); live_ = np.array([i not in dropped for i in range(len(walk))])
    for j in range(len(tt)):
        pr = cKDTree(Tk[:, j]).query_pairs(.52, output_type='ndarray'); a, b = pr.T; m = live_[a] & live_[b] & ~(beast_[a] & beast_[b]) & ~(np.abs(ph[a] - ph[b]) < 1e-4); a, b = a[m], b[m]; s_ = beast_[b] | lead_[b]
        for k, o in zip(np.where(s_, a, b), np.where(s_, b, a)): bad.setdefault(int(k), set()).add(int(o))
    return bad
for rnd_ in range(20):          # who walks into somebody tries eight other places on his way and takes the one where he meets the fewest
    bad = clashes(); cover = set()
    for k in sorted(bad, key=lambda k: -len(bad[k])):
        if bad[k] - cover: cover.add(k)
    if not cover: break
    L_ = [k for k in cover if rnd_ < 6 or rng.random() < .6]; C_ = [[s0 if s0 is not None else walk[b][3] for s0 in ((spot(LANE[b], None, b) if b in LANE else float(rng.random())) for _ in range(8))] for b in L_]; Q_ = np.zeros((len(L_), 8, len(tt), 2), np.float32)
    for n_, b in enumerate(L_):
        q, L = walk[b][4], walk[b][5]; s = ((np.array(C_[n_])[:, None] * L + tt[None] * pace(walk[b])) % L) / L * len(q); i = s.astype(int) % len(q); f = (s - s.astype(int))[..., None]; Q_[n_] = q[i] * (1 - f) + q[(i + 1) % len(q)] * f
    H_ = np.zeros(Q_.shape[:2]); own = Tk[L_]
    for j in range(0, len(tt), 2): x_ = Q_[:, :, j]; H_ += cKDTree(Tk[:, j]).query_ball_point(x_.reshape(-1, 2), .56, return_length=True).reshape(H_.shape) - (np.linalg.norm(x_ - own[:, None, j], axis=-1) < .56)
    for n_, b in enumerate(L_):
        walk[b][3] = round(float(C_[n_][int(np.argmin(H_[n_]))]), 4); Tk[b] = tracks(walk[b])
        if b in LANE: MEMBERS[LANE[b]]['at'][b] = walk[b][3]
bad = clashes(); 
for k in sorted(bad, key=lambda k: -len(bad[k])):
    if bad[k] - dropped: dropped.add(k)
print('walkers that found no time of their own:', len(dropped), 'of', len(walk), flush=True)
LEADER = {n_ for n_, i in enumerate(i for i in range(len(walk)) if i not in dropped) if i in LEAD or walk[i][0] not in CL}; walk = [w for i, w in enumerate(walk) if i not in dropped]
# pairs side by side: a man and a woman, or two friends; the first may steady the second (tools/people/anim.py, 'hold')
PAIRS = [('tommaso', 'ginevra'), ('tommaso', 'caterina'), ('vanni', 'nanni'), ('vanni', 'piero'), ('lucrezia', 'caterina'), ('vanni', 'mea'), ('tommaso', 'sandra')]; XS = np.array([s[:2] for s in stand]); TS2 = cKDTree(XS); made = 0; lone = [i for i in rng.permutation(len(stand)) if stand[i][7] is None and stand[i][4] != 'sit' and not busy(stand[i]) and len(TS2.query_ball_point(XS[i], 1.9)) == 1]
for i in lone[:]:
    if made >= 70: break
    s = stand[i]; a = s[2]; side = 1 if rng.random() < .5 else -1; q = np.array([s[0] + np.cos(a) * .60 * side, s[1] - np.sin(a) * .60 * side])
    if not free(*q, .32)[0] or TS2.query(q)[0] < .55 or (len(walk) and min(np.hypot(*(np.asarray(w[4]) - q).T).min() for w in walk if abs(w[4][0][0] - q[0]) < 110 and abs(w[4][0][1] - q[1]) < 110) if any(abs(w[4][0][0] - q[0]) < 110 and abs(w[4][0][1] - q[1]) < 110 for w in walk) else 9) < .5: continue
    o = [p_ for p_ in PAIRS if p_[0] in CL and p_[1] in CL]; near = {c for k in (-1, 0, 1) for m in (-1, 0, 1) for u, v, c in cell[(int(q[0] // 30) + k, int(q[1] // 30) + m)] if np.hypot(u - q[0], v - q[1]) < 12}; o = [p_ for p_ in o if not near & set(p_)] 
    if not o: continue
    h, m = o[rng.integers(len(o))]; s[3] = h; s[4] = st(h, ('listen', 'talk')); s += [None, len(stand), side]; add(*q, a + rng.normal(0, .06), m, st(m, ('listen', 'talk'))); made += 1; lone.remove(i)
# the two young ones who run (and the one who stumbles): only where seven metres lie free before them
runs = 0
for i in range(len(stand)):
    s = stand[i]
    if s[3] not in ('piero', 'vanni', 'mea', 'caterina') or s[7] is not None or len(s) > 8 or busy(s): continue
    d = np.arange(.6, 7.6, .4); best = None
    for a in s[2] + np.radians([0, 25, -25, 50, -50, 80, -80, 110, -110]):
        px, pz = s[0] + np.sin(a) * d, s[1] + np.cos(a) * d
        if (clear(px, pz) > .55).all() and not wet(px, pz).any() and TS2.query(np.c_[px, pz][1:], k=1)[0].min() > .75: best = a; break
    if best is not None: s += [round(float(best) % 6.2832, 3)]; runs += 1
BODY = [(t, slab(t[1], t[2], t[3], t[4], t[5], -.06)) for t in STR['things'] if t[0].startswith(('stall', 't_', 'cart', 'wain', 'handcart', 'casks', 'bales', 'timber', 'logs', 'tubs', 'coop', 'sacks', 'fruit', 'heap', 'packs', 'oldcart'))] + [(None, Point(r[0], r[1]).buffer(SIZE[k] * .55)) for k in ('stall', 'stall_big') for r in LIFE.get(k, [])]; _B = shapely.STRtree([b for _, b in BODY]); X = np.array([s[:2] for s in stand]); n_ = 0          # nobody in a stall, a cart or a pile: a step to where there is room
for i, _ in _B.query(shapely.points(X), predicate='within').T:
    s = stand[i]
    if s[7] is not None or s[4] in ('sit', 'play', 'chess') or s[3] not in CL: continue
    T6 = cKDTree(np.delete(X, i, 0)); q = next((q for R_ in (.5, .8, 1.1, 1.5, 2., 2.6) for a_ in np.arange(0, 6.28, .5) for q in [np.array(s[:2]) + R_ * np.array([np.sin(a_), np.cos(a_)])] if free(*q, .30)[0] and T6.query(q)[0] > .52), None); n_ += 1
    if q is None: X[i] = (9e8 + i * 99, 9e8); continue
    b_ = (s[0], s[1]) in WORKS; s[2] = round(float(np.arctan2(s[0] - q[0], s[1] - q[1])) % 6.2832, 3); s[0], s[1] = round(float(q[0]), 2), round(float(q[1]), 2); X[i] = q; WORKS.add((s[0], s[1])) if b_ else None
print('stood in a stall or a cart, moved:', n_, 'no room, taken away:', int((X[:, 0] > 9e7).sum()))
GONE = X[:, 0] > 9e7; X = np.array([s[:2] for s in stand]); tight = GONE.copy(); mates = {s[9] for s in stand if len(s) > 9} | {i for i, s in enumerate(stand) if len(s) > 9}
for a, b in sorted(cKDTree(X).query_pairs(.50)):          # nobody stands in somebody else
    if not tight[a] and not tight[b]: tight[a if b in mates or busy(stand[b]) else b] = True
keep = ~tight & ( (wall(X[:, 0], X[:, 1]) > .22) | np.array([s[7] is not None or busy(s) for s in stand])); gone = int((~keep).sum()); nw = np.cumsum(keep) - 1
for s in stand:
    if len(s) > 9: s[9] = int(nw[s[9]]) if keep[s[9]] else None
stand = [s for s, k in zip(stand, keep) if k]
for _ in range(4):          # twins that ended up near each other: one of them becomes somebody else
    XS = np.array([s[:2] for s in stand]); T3 = cKDTree(XS); tw = [(a, b) for a, b in T3.query_pairs(12.) if stand[a][3] == stand[b][3]]
    if not tw: break
    for a, b in tw:
        k = next((q for q in (b, a) if len(stand[q]) <= 9 and not busy(stand[q])), b)
        if busy(stand[k]) or stand[k][3] in TOOLS: continue
        near = {stand[j][3] for j in T3.query_ball_point(XS[k], 14)}; o = [w for w in CL if w not in near and w not in TOOLS and stand[k][4] in CL[w]] or [w for w in MIX if w in CL and w not in near]
        if o: w = str(o[rng.integers(len(o))]); stand[k][3] = w; stand[k][4] = stand[k][4] if stand[k][4] in CL[w] else st(w, ('listen', 'talk', 'look')); stand[k][:] = stand[k][:8]
# standing is not all alike: many stand in their second way, and who is alone or at the end of a knot near a wall leans on it
X = np.array([s[:2] for s in stand]); T5 = cKDTree(X); lean = rest = 0
for i in rng.permutation(len(stand)):
    s = stand[i]; c = ALL[s[3]]
    if s[7] is not None or len(s) > 8 and s[8] is None or s[4] == 'sit' or busy(s): continue
    d, v = towall(s[0], s[1])
    if 'lean' in c and d < 2.1 and rng.random() < .55:
        q = np.array(s[:2]) + v * (d - .285); d2, v2 = towall(*q)
        if abs(d2 - .285) < .05 and dot(DT, [q[0]], [q[1]])[0] > .1 and T5.query(q, k=2)[0][1] > .62 and not (len(walk) and any(abs(w[4][0][0] - q[0]) < 110 and abs(w[4][0][1] - q[1]) < 110 and np.hypot(*(np.asarray(w[4]) - q).T).min() < .5 for w in walk)):
            s[0], s[1] = round(float(q[0]), 2), round(float(q[1]), 2); s[2] = round(float(np.arctan2(-v2[0], -v2[1])) % 6.2832, 3); s[4] = 'lean'; s[:] = s[:8]; X[i] = q; T5 = cKDTree(X); lean += 1; continue
    if 'rest' in c and s[4] in ('listen', 'talk', 'look') and rng.random() < (.55 if s[4] == 'listen' else .22): s[4] = 'rest'; rest += 1
print(f'lean on a wall {lean}, stand in their second way {rest}; of all', {k: sum(s[4] == k for s in stand) for k in ('talk', 'listen', 'look', 'rest', 'lean', 'bend', 'sit')})
# nobody in the line of flight: who still stands in the middle of a street goes to its wall, or goes away; people at a stall stay with it
X = np.array([s[:2] for s in stand]); br = breadth(X[:, 0], X[:, 1]); dw = wall(X[:, 0], X[:, 1]); ds = TS.query(X)[0]; mid = (br < STREET) & (dw > EDGE) & np.array([s[7] is None and s[4] not in ('sit', 'lean') and not busy(s) and (s[0], s[1]) not in INROAD for s in stand]); stall_ = mid & (ds < 2.6); moved = lost = 0; kill = set()
for i in np.where(mid & ~stall_)[0]:
    if i in kill: continue
    s = stand[i]; two = [i] + ([s[9]] if len(s) > 9 and s[9] is not None else []) + [j for j, q in enumerate(stand) if len(q) > 9 and q[9] == i]; d, v = towall(s[0], s[1]); ok = False
    for go in rng.uniform(.4, 1.5, 12):
        n = [np.array(stand[j][:2]) + v * (d - go) for j in two]; T3 = cKDTree(np.delete(X, two + list(kill), 0))
        if all(free(*q, .32)[0] and T3.query(q)[0] > .55 and wall(*q[:, None])[0] < EDGE for q in n): ok = True; break
    if ok:
        for j, q in zip(two, n): stand[j][0], stand[j][1] = round(float(q[0]), 2), round(float(q[1]), 2); X[j] = q; moved += 1
        if len(two) == 1: s[:] = s[:8]          # the free way was measured from the old place
    else: kill |= set(two); lost += len(two)
near_ = LTR.query(np.array([s[:2] for s in stand]))[0]; off = {i for i, s in enumerate(stand) if near_[i] < .48 and s[7] is None and not busy(s)} - kill; kill |= off; print('stood in the stream, taken away:', len(off))
nw = np.cumsum([i not in kill for i in range(len(stand))]) - 1
for s in stand:
    if len(s) > 9 and s[9] is not None: s[9] = int(nw[s[9]]) if s[9] not in kill else None
stand = [s for i, s in enumerate(stand) if i not in kill]
# to which side is a wall with room for one step (.85 m)? 1 left, -1 right
def side(x, z, a):
    o = np.zeros(len(x), int); d0 = wall(x, z)
    for e in (1, -1):
        X_, Z_ = x + np.cos(a) * .85 * e, z - np.sin(a) * .85 * e; ok = (clear(X_, Z_) > .30) & (clear(x + np.cos(a) * .45 * e, z - np.sin(a) * .45 * e) > .30) & ~wet(X_, Z_) & (wall(X_, Z_) < d0 - .3) & (d0 < 4.5); o[ok] = e
    return o
X = np.array([s[:2] for s in stand]); sd = side(X[:, 0], X[:, 1], np.array([s[2] for s in stand])); T3 = cKDTree(X); steps = 0
for i, s in enumerate(stand):
    if not sd[i] or s[7] is not None or s[4] in ('sit', 'lean', 'counter', 'sweep') or busy(s) or (len(s) > 9): continue
    q = X[i] + np.array([np.cos(s[2]), -np.sin(s[2])]) * .85 * sd[i]
    if T3.query(q, k=2)[0][0] < .5 or (len(s) == 9 and sd[i] < 0): continue
    s += [None] * (11 - len(s)) + [int(sd[i])]; steps += 1
sides = []
for w in walk: q = w[4]; d = np.roll(q, -1, 0) - np.roll(q, 1, 0); sides.append(''.join('0lr'[v] for v in side(q[:, 0], q[:, 1], np.arctan2(d[:, 0], d[:, 1]))))
print('street rule:', moved, 'moved to a wall,', lost, 'taken away,', int(stall_.sum()), 'stay at a stall in a street; may step aside:', steps, 'standing,', sum(1 for s in sides if s.count('0') < len(s) * .7), 'walking')
# ---- nobody meets himself: who is who is settled anew, so that the same person, and above all the same person in the same clothes, is as far off as the number of our people allows. Walkers are followed for 150 s
def dyerow(seed, n): s_ = np.sin((seed * 3.7 + 1) * 127.1 + 11.7) * 43758.5453; return int((s_ - np.floor(s_)) * n)          # the same rule as in people.js
def more_dyes():
    """further sets for each person: cloths and hose of the sets he has, mixed anew"""
    o = {}; q = np.random.default_rng(7)
    for k, v in DYES.items():
        if k not in CL: continue
        v = [list(map(tuple, r_)) for r_ in v]; c = [[r_[j] for r_ in v] for j in range(3)]; rows_ = list(v)
        for _ in range(400):
            if len(rows_) >= 14: break
            n_ = [c[0][q.integers(len(v))], c[1][q.integers(len(v))], c[2][q.integers(len(v))]]; n_[0] = tuple(round(float(x * m), 4) for x, m in zip(n_[0], q.uniform(.72, 1.25) * q.uniform(.9, 1.1, 3)))
            if all(sum(a == b for a, b in zip(n_, u)) < 2 and np.abs(np.log(np.array(n_[0]) / np.array(u[0]))).max() > .16 for u in rows_): rows_.append(n_)
        o[k] = [[list(x) for x in r_] for r_ in rows_]
    return o
def settle():
    global DYES; DYES = more_dyes(); pw = [w for w in walk]; ns = len(stand); ALLP = stand + pw; P0 = np.array([s[:2] for s in stand]).reshape(-1, 2); Tw = np.stack([tracks(w) for w in pw]); n = len(ALLP); ia, ib, ww = [], [], []; steps = range(0, len(tt), 24)
    for j in steps:
        Q = np.r_[P0, Tw[:, j]]; pr = cKDTree(Q).query_pairs(25., output_type='ndarray'); d = np.linalg.norm(Q[pr[:, 0]] - Q[pr[:, 1]], axis=1); still = pr[:, 1] < ns
        if j: pr, d = pr[~still], d[~still]; still = still[~still]
        ia.append(pr[:, 0]); ib.append(pr[:, 1]); ww.append((1 + 24 * np.exp(-d / 5)) * np.where(still, len(steps), 1) / len(steps))
    from scipy.sparse import coo_matrix; a, b, c = np.concatenate(ia), np.concatenate(ib), np.concatenate(ww); M = coo_matrix((np.r_[c, c], (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); names = [w for w in CL]; num = {w: i for i, w in enumerate(names)}; who = np.array([num.get(s[3] if i < ns else s[0], -1) for i, s in enumerate(ALLP)])
    fixed = {i for i, s in enumerate(stand) if len(s) > 9 or len(s) > 8 and s[8] is not None} | {s[9] for s in stand if len(s) > 9 and s[9] is not None}; opt = []; two = lambda q: {v for w in q.split() for v in (w, w + '2')}; hands = two('matteo cecco nanni ciuto nannina vanni mea agnola beppe lapa nello gio tessa monna'); man = two('agnola caterina ginevra lapa lucrezia mea monna nannina nora sandra tessa'); pos = lambda i: ALLP[i][:2] if i < ns else Tw[i - ns, 0]
    led = {i for i in LEADER}
    for i, s in enumerate(ALLP):
        w = s[3] if i < ns else s[0]
        if who[i] < 0: opt.append(None); continue
        if i < ns: o = [v for v in names if s[4] in CL[v]] if i not in fixed and w not in TOOLS else [w]
        else: v_ = pace(s); o = [v for v in names if 'walk' in CL[v] and abs(SP[v] - v_) < .32 and v not in ('meo',)] if len(s) > 6 and (i - ns) not in led else [w]
        o = [v for v in o if v not in BLUE or dyehouse(*pos(i))] or [w]; opt.append((np.array([num[v] for v in o]), np.array([.35 * ((v in hands) != (w in hands)) + .2 * ((v in man) != (w in man)) + .9 * (v.rstrip('2') in ('beppe', 'lapa', 'agnola', 'domenico', 'antonio') and v.rstrip('2') != w.rstrip('2')) for v in o])))
    live = np.where(who >= 0)[0]
    for sweep in range(5):
        ch = 0
        for i in rng.permutation(live):
            o, c0 = opt[i]
            if len(o) < 2: continue
            s_, e_ = M.indptr[i], M.indptr[i + 1]; nb = who[M.indices[s_:e_]]; g = nb >= 0; k = np.bincount(nb[g], M.data[s_:e_][g], len(names))[o] + c0; j = int(np.argmin(k))
            if k[j] < k[np.flatnonzero(o == who[i])[0]] - 1e-6 if who[i] in o else True: who[i] = o[j]; ch += 1
        if not ch: break
    dye = np.array([dyerow(s[5] if i < ns else s[1], len(DYES[names[who[i]]])) if who[i] >= 0 and names[who[i]] in DYES else 0 for i, s in enumerate(ALLP)])
    for sweep in range(4):          # then the clothes, among those of one person
        for i in rng.permutation(live):
            m_ = len(DYES.get(names[who[i]], [0])); s_, e_ = M.indptr[i], M.indptr[i + 1]; nb = M.indices[s_:e_]; g = who[nb] == who[i]
            if m_ > 1 and g.any(): k = np.bincount(dye[nb[g]], M.data[s_:e_][g], m_); dye[i] = dye[i] if k[dye[i]] <= k.min() + 1e-9 else int(rng.choice(np.flatnonzero(k <= k.min() + 1e-9)))
    seeds = {}
    for i in live:
        w = names[who[i]]; s = ALLP[i]
        if i < ns: s[3] = w
        else: s[0] = w
        if w in DYES:
            m_ = len(DYES[w]); q_ = seeds.setdefault(m_, [[sd for sd in range(1000) if dyerow(sd, m_) == r_] for r_ in range(m_)])[dye[i]]; s[5 if i < ns else 1] = int(q_[rng.integers(len(q_))])
    C_ = M.tocoo(); g = (C_.row < C_.col) & (who[C_.row] == who[C_.col]) & (who[C_.row] >= 0); pa, pb = C_.row[g], C_.col[g]; Q = np.r_[P0, Tw[:, 0]]; d = np.linalg.norm(Q[pa] - Q[pb], axis=1); sd = dye[pa] == dye[pb]; near1 = np.full(n, 99.); np.minimum.at(near1, pa, d); np.minimum.at(near1, pb, d); near2 = np.full(n, 99.); np.minimum.at(near2, pa[sd], d[sd]); np.minimum.at(near2, pb[sd], d[sd])
    print('nobody meets himself: at second 0 of', len(live), 'people the next of the same body is nearer than 8 m:', int((near1[live] < 8).sum()), ' 15 m:', int((near1[live] < 15).sum()), ' 25 m:', int((near1[live] < 25).sum()), '; same body in the same clothes within 25 m:', int((near2[live] < 25).sum()), flush=True)
settle(); print('who is how often:', __import__('collections').Counter([s[3] for s in stand] + [w[0] for w in walk]).most_common())
X = np.array([s[:2] for s in stand if s[7] is None]); br = breadth(X[:, 0], X[:, 1]); print('left in the middle of a street:', int(((br < STREET) & (wall(X[:, 0], X[:, 1]) > 2.) & (TS.query(X)[0] > 2.6)).sum()), 'of', int((br < STREET).sum()), 'standing in streets'); q = np.concatenate([w[4] for w in walk]); br = breadth(q[::3, 0], q[::3, 1]); d = wall(q[::3, 0], q[::3, 1]); print('walkers in streets, share of the way within 2 m of a wall:', round(float((d[br < STREET] < 2).mean()), 2))
inside = (wall(X[:, 0], X[:, 1])[[not busy(s) for s in stand if s[7] is None]] < .2).sum(); same = 0; TT_ = cKDTree(np.array([s[:2] for s in stand])); 
for a, b in TT_.query_pairs(8.): same += stand[a][3] == stand[b][3] and stand[a][3] in CL
out = dict(note='tools/people/crowd.py; all places are our own guess, by rule', decks=list(DECKS.values()), dyes=DYES, stand=stand, walk=[[*w[:4], (lambda c: [int(v) for v in np.concatenate([c[:1], np.diff(c, axis=0)]).ravel()])(np.round(np.asarray(w[4]) * 100).astype(int)), sd_, *w[6:]] for w, sd_ in zip(walk, sides)]); open(DEST + '.tmp', 'wb').write(gzip.compress(json.dumps(out, separators=(',', ':')).encode(), 9, mtime=0))
print(made, 'pairs,', runs, 'may run,', len(stand), 'stand,', len(walk), 'walk, dropped', len(dropped), '; taken out of walls', gone, '; still inside', int(inside), '; same person within 8 m', same, '; bytes', (os.replace(DEST + '.tmp', DEST), os.path.getsize(DEST))[1])

def street(x, z, heading, n=80, w=9):
    a = np.radians(heading); f = np.array([np.sin(a), -np.cos(a)]); g = np.array([-f[1], f[0]]); ins = lambda p: ((q := np.asarray(p) - [x, z]) @ f > 0) & (q @ f < n) & (np.abs(q @ g) < w); return int(ins([s[:2] for s in stand]).sum()), round(float(sum(ins(w_[4]).mean() for w_ in walk)), 1)
print('first 80 m at 82,-361 heading 213: standing, walking', street(82, -361, 213))
def larga(x, z, n=120):
    """people and beasts on so many metres of Via Larga from this point north"""
    g = [LineString(l) for k, v in json.load(open(_n)).items() if k == 'Via Camillo Cavour' for l in v]; P_ = np.array([s[:2] for s in stand] + [w[4][int(w[3] * len(w[4])) % len(w[4])] for w in walk]); m = shapely.dwithin(shapely.points(P_), shapely.union_all(g), 9.) & (np.hypot(P_[:, 0] - x, P_[:, 1] - z) < n / 2); ns = len(stand); return int(m[:ns].sum()), int(m[ns:].sum())
print('Via Larga, 120 m before the Medici palace: standing, walking', larga(-27, -240))

def crossing():
    """walkers whose way touches a wall"""
    L_ = [LineString(np.r_[w[4], w[4][:1]]) for w in walk]; i, j = W.query(L_, predicate='intersects'); return sorted({(walk[k][0], tuple(np.round(walk[k][4][0], 1))) for k in i})
def count(name, cx, cz, R): a = lambda p: np.hypot(p[0] - cx, p[1] - cz) < R; print(f'  {name}: standing {sum(a(s) for s in stand)}, walking {sum(a(w[4][int(w[3] * len(w[4])) % len(w[4])]) for w in walk)}')
c_ = crossing(); print('ways through a wall:', len(c_), c_[:6]); [count(*q) for q in (('cathedral square', 20, 5, 105), ('between Baptistery and front', -45, 0, 28), ('Signoria', -45, 395, 62), ('Via Larga north', 60, -350, 60), ('old market', -159, 144, 42))]
