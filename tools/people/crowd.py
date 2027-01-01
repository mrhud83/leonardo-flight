"""Where everybody stands and walks. Starts from the places of the first life plan (tools/florence/life.py), keeps people out of walls, stalls and river, and writes data/florence/people/crowd.json.
stand: [x, z, turn, who, movement, seed 0..999, size, height over the pool or null, free way for a run or null, number of the partner, side of the partner, side of a wall to step to]; walk: [who, seed, size, start 0..1, [x, z, dx, dz, ...], side of the wall at each point l r 0] closed loops in centimetres, each point as the way from the one before, walked at the person's own speed."""
import pickle, json, sys, numpy as np, shapely
from shapely.geometry import Point, Polygon, box, LineString
ROOT = '/home/user/leonardo-flight/data/florence/'; P = pickle.load(open('/home/user/data/geo/work/florence_plan.pkl', 'rb')); MAN = json.load(open(ROOT + 'landmarks/index.json')); LIFE = json.load(open(ROOT + 'landmarks/life.json'))['inst']; rng = np.random.default_rng(15050414)
rep = {r for e in MAN.values() for r in e['replaces']}; solid = [p['g'] for p in P['plots'] if p.get('id') not in rep]
mine = [Polygon([(-40, -20), (105, -30), (165, 0), (100, 45), (-40, 22)]), box(-33, 20, -16, 36), Point(-76.3, -5.3).buffer(17), Polygon([(-24, 392), (-30, 445), (60, 470), (66, 405)]), box(-58, 418, -32, 452), Polygon([(500, 465), (512, 520), (620, 590), (660, 520), (560, 460)]), Polygon([(-556, -123), (-516, -123), (-505, -230), (-566, -230)]), Polygon([(703, 1503), (722, 1485), (770, 1535), (745, 1560)]), box(725, 1280, 772, 1325)]
SIZE = dict(stall=1.7, stall_big=2.6, cart=1.9, mule=1.2, barrels=.8, wood=1.6, well=1.6, dovizia=1.6, scaffold=3.2, crane=3, rack=1.2, vat=1.2, tenter=0, hang=0, shrine=.3)
things = [Point(r[0], r[1]).buffer(SIZE[k]) for k, v in LIFE.items() if SIZE.get(k) for r in v]
# what the landmark builder has put into the streets (data/florence/landmarks/street.json): things to keep clear of, and places kept free for somebody with something to do
import os; _f = ROOT + 'landmarks/street.json'; STR = json.load(open(_f)) if os.path.exists(_f) else dict(things=[], places=[])
def slab(x, z, a, w, d, m=0.): u, v = np.array([np.cos(a), -np.sin(a)]) * (w + m), np.array([np.sin(a), np.cos(a)]) * (d + m); c = np.array([x, z]); return Polygon([c + u + v, c - u + v, c - u - v, c + u - v])
things += [slab(*t[1:6]) for t in STR['things']]
S = shapely.STRtree(solid + mine + things); W = shapely.STRtree(solid + mine); river = P['river']; shapely.prepare(river)
def clear(X, Z):
    """distance to the nearest wall or thing, 0 inside; many points at once"""
    p = shapely.points(X, Z); d = S.query_nearest(p, return_distance=True, all_matches=False); o = np.full(len(p), 99.); o[d[0][0]] = d[1]; o[river.contains(p)] = 0 if False else 0; return o
def wet(X, Z): return shapely.dwithin(river, shapely.points(X, Z), .8)
def free(x, z, r): x, z = np.atleast_1d(x), np.atleast_1d(z); return (clear(x, z) > r) & ~wet(x, z)
import os, gzip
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
def fill(cap=7000):
    """more people for the streets: so many to a metre of street, more where one sees far along it and near the market. Rows as in the life plan, and which of them stand alone"""
    C, b = paved(); st_ = 2.; x, z = np.meshgrid(np.arange(GX + 1, GX + GN[1] / 2 - 1, st_), np.arange(GZ + 1, GZ + GN[0] / 2 - 1, st_)); x, z = x.ravel() + rng.uniform(-.8, .8, x.size), z.ravel() + rng.uniform(-.8, .8, z.size); c = C[np.clip((z - b[1]).astype(int), 0, C.shape[0] - 1), np.clip((x - b[0]).astype(int), 0, C.shape[1] - 1)]
    m = np.isin(c, (2, 3, 4)) & (dot(DT, x, z) > .5) & shapely.contains_xy(P['ring'], x, z); x, z = x[m], z[m]; m = ~wet(x, z); court = shapely.STRtree(P['courts']); inn = court.query(shapely.points(x, z), predicate='within')[0]; m[inn] = False; x, z = x[m], z[m]
    t = rays(x, z, 90.); w = (t[:8] + t[8:]).min(0).clip(2.5, 40); see = t.max(0); near = np.exp(-(np.hypot(x + 150, z - 145) / 800) ** 2); far_ = np.clip((see - 40) / 45, 0, 1); rho = (.08 + .29 * far_) * (.45 + .55 * near); lam = np.where(w < STREET, rho / w, .0035) * st_ ** 2; want = lam.sum(); lam *= min(1, cap / want); print(f'street ground {len(x) * st_ ** 2 / 1e4:.1f} ha, people wanted {want:.0f}, given {lam.sum():.0f}')
    kinds, pk = zip(*dict(p_tunic=22, p_tunic2=20, p_gown=14, p_woman=22, p_basket=8, p_friar=5, p_porter=6, p_worker=5).items()); pk = np.array(pk) / sum(pk); rows, alone = [], set(); mean = .40 * 3.4 + .60          # drawn tile by tile, so that chance leaves no long street bare
    o = np.lexsort((rng.random(len(x)), (x // 25).astype(int), (z // 25).astype(int))); cs = np.cumsum(lam[o] / mean); hit = o[np.where(np.diff(np.floor(cs + rng.random()), prepend=0) > 0)[0]]
    for i in rng.permutation(hit):
        n = int(rng.choice([2, 3, 3, 4, 5])) if (g := rng.random()) < .40 else 1; a = rng.uniform(0, 6.28)
        if n == 1 and g > .82: alone.add(len(rows))
        for j in range(n): q = rng.normal(0, .35, 2) if n > 1 else (0, 0); rows.append((str(rng.choice(kinds, p=pk)), [float(x[i] + q[0]), float(z[i] + q[1]), a + rng.normal(0, .5)]))
    print('  rows drawn in the first 80 m at 82,-361:', sum(1 for _, q in rows if inside_street(q)), flush=True); return rows, alone
def inside_street(q, x=82, z=-361, heading=213, n=80, w=9): a = np.radians(heading); f = (np.sin(a), -np.cos(a)); u = (q[0] - x, q[1] - z); return 0 < u[0] * f[0] + u[1] * f[1] < n and abs(-u[0] * f[1] + u[1] * f[0]) < w
STREET, EDGE = 19., 1.95          # wider than this is a square; in a street nobody stands farther than this from a wall, so that the line of flight stays open
def aside(x, z, room=.32):
    """a street, but not at its wall: the way to the nearest wall, or nothing"""
    d, v = towall(x, z); return (d, v) if d > room and breadth(x, z)[0] < STREET else (d, None)
HAVE = json.load(open(ROOT + 'people/cast.json')); CL = {k: v['clips'] for k, v in HAVE.items()}; SP = {k: v['speed'] for k, v in HAVE.items()}
RICH = 'bono lorenzo piero lucrezia caterina tommaso sandra'.split(); WORK = 'matteo cecco ciuto vanni gio nannina mea monna ginevra tommaso'.split(); MIX = 'tommaso vanni piero gio lorenzo bartolo cecco ginevra sandra monna mea caterina lucrezia nannina tessa bono matteo'.split()
KIND = dict(p_tunic='tommaso vanni nanni piero cecco nello gio matteo'.split(), p_tunic2='vanni tommaso piero nanni nello gio cecco'.split(), p_gown='bono lorenzo bartolo tommaso piero'.split(), p_woman='ginevra sandra monna caterina lucrezia mea nannina tessa'.split(), p_basket='lapa mea nannina ginevra'.split(), p_friar='domenico antonio'.split(), p_porter=['beppe', 'matteo', 'nello'], p_worker='matteo cecco nanni ciuto'.split(), p_sit=['duccio', 'nora'])
for k in KIND: KIND[k] = [w for w in KIND[k] if w in CL] or [w for w in CL if 'walk' in CL[w]]
placed = []; from collections import defaultdict; cell = defaultdict(list)
def pick(opts, x, z, need=None, gap=16.):
    """somebody whose twin is far away"""
    o = [w for w in opts if need is None or need in CL[w]] or [w for w in CL if need is None or need in CL[w]]; best = None
    for w in rng.permutation(o):
        d = min([np.hypot(x - a, z - b) for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, c in cell[(int(x // 30) + i, int(z // 30) + j)] if c == w], default=99.); 
        if d > gap: best = w; break
        if best is None or d > best[1]: best = (w, d) if not isinstance(best, str) else best
    w = best if isinstance(best, str) else best[0]
    if not isinstance(best, str) and best[1] < gap * .5:
        o2 = [w for w in CL if w not in opts and (need is None or need in CL[w]) and w not in ('beppe', 'lapa', 'nanni', 'nello', 'domenico', 'antonio', 'duccio', 'nora')]
        return pick(o2, x, z, need, gap) if o2 and len(opts) != len(o2) and gap > 5 and not getattr(pick, 'deep', False) and setattr(pick, 'deep', True) is None else w
    return w
def note(x, z, w): cell[(int(x // 30), int(z // 30))].append((x, z, w))
stand, walk = [], []
def add(x, z, a, w, clip, y=None): stand.append([round(float(x), 2), round(float(z), 2), round(float(a) % 6.2832, 3), str(w), clip, int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), y]); note(x, z, w)
rows = [(k, r) for k, v in LIFE.items() if k.startswith('p_') for r in v]; more, alone = fill(); alone = {i + len(rows) for i in alone}; rows += more; X = np.array([r[:2] for _, r in rows]); used = np.zeros(len(rows), bool); from scipy.spatial import cKDTree; T = cKDTree(X)
stalls = np.array([r[:3] for k in ('stall', 'stall_big') for r in LIFE.get(k, [])]); TS = cKDTree(stalls[:, :2]); singles = []
st = lambda w, seq: next((c for c in seq if c in CL[w]), [c for c in CL[w] if c != 'walk'][0] if any(c != 'walk' for c in CL[w]) else 'walk')
# those with something to do come first; nobody else is put in their places
ROLE = dict(work=('ciuto cecco vanni matteo'.split(), ('counter', 'bend', 'rest', 'talk', 'listen')), seller=('gio nannina mea lorenzo monna vanni tommaso tessa cecco bartolo ginevra ciuto'.split(), ('counter', 'talk', 'listen')), buyer=(MIX, ('counter', 'listen', 'talk')), sit=('gio tessa bartolo matteo'.split(), ('sit',)), lean=('tommaso piero gio vanni cecco'.split(), ('lean', 'listen')), sweep=(['nello'], ('sweep', 'listen')), barber=(['gio'], ('shave',)), window=('ginevra sandra lucrezia caterina mea nannina bartolo tessa'.split(), ('counter', 'listen', 'look')))
did = defaultdict(int); WORKS = set()
for role, x, z, a, h in STR['places']:
    if role not in ROLE: did['not for people: ' + role] += 1; continue
    who, how = ROLE[role]; who = [w for w in who if w in CL]; ok = [w for w in who if how[0] in CL[w]] or ([] if role in ('sit', 'barber') else [w for w in who if any(c in CL[w] for c in how)])
    if role == 'buyer' and ok and rng.random() < .5: ok = [w for w in who if 'listen' in CL[w] or 'talk' in CL[w]]; how = how[1:] if rng.random() < .5 else how[:0:-1]
    if not ok: did['nobody yet: ' + role] += 1; continue
    pick.deep = True; w = pick(ok, x, z, gap=12.); add(x, z, a, w, st(w, how), round(h - 41.8, 2) if role == 'window' else None); WORKS.add((stand[-1][0], stand[-1][1])); did[role] += 1
    if role == 'barber' and 'duccio' in CL: add(x + .50 * np.sin(a) + .02 * np.cos(a), z + .50 * np.cos(a) - .02 * np.sin(a), a + 1.45, 'duccio', 'sit', None); WORKS.add((stand[-1][0], stand[-1][1]))          # his customer, on a stool of his own
if STR['places']: print('with something to do:', dict(did))
PL = cKDTree(np.array([p[1:3] for p in STR['places']] or [[9e9, 9e9]])); used |= PL.query(X)[0] < .75; busy = lambda s: (s[0], s[1]) in WORKS
for i in rng.permutation(len(rows)):
    if used[i]: continue
    k, r = rows[i]; pick.deep = False
    if len(r) > 7 or k == 'p_sit': used[i] = True; pick.deep = k == 'p_sit'; w = pick(KIND[k], r[0], r[1], 'sit' if k == 'p_sit' else None); add(r[0], r[1], r[2], w, 'sit' if k == 'p_sit' and 'sit' in CL[w] else st(w, ('bend', 'talk', 'listen', 'look')), r[7] if len(r) > 7 else None); continue
    g = [j for j in T.query_ball_point(X[i], 1.55) if not used[j] and len(rows[j][1]) <= 7 and rows[j][0] != 'p_sit'][:5]
    if len(g) == 1: used[i] = True; singles.append(i); continue
    used[g] = True; c = X[g].mean(0); n = len(g); R = .40 + .13 * n + rng.uniform(0, .10); a0 = rng.uniform(0, 6.28); talker = rng.integers(n); opts = MIX if rng.random() < .55 else RICH if rng.random() < .5 else WORK; got = 0
    dw, v = aside(*c)
    if v is not None: c = c + v * (dw - min(dw, R + .42))          # a knot in a street stands at the wall, drawn out along it
    for j in range(n):          # an uneven ring, a gap towards one side, the speaker a little inside
        a = a0 + 5.3 * (j + rng.uniform(-.22, .22)) / n; q = c + np.array([np.sin(a), np.cos(a)]) * (R * rng.uniform(.88, 1.16) - .06 * (j == talker))
        if v is not None:
            dq, vq = towall(*q); q = q + vq * max(0, dq - 1.7 - .2 * rng.random())
        if not free(*q, .32)[0]: continue
        pick.deep = False; kk = rows[g[j]][0]; w = pick(KIND[kk] if rng.random() < .45 and kk not in ('p_porter', 'p_basket') else opts, *q, 'talk' if j == talker else None); f = np.arctan2(c[0] - q[0], c[1] - q[1]) + rng.normal(0, .16); add(*q, f, w, 'talk' if j == talker and 'talk' in CL[w] else st(w, ('listen', 'talk') if rng.random() < .85 else ('look', 'listen'))); got += 1
def corridor(x, z, a0, L):
    """feels its way along a street: keeps going, stays off the walls, likes a metre and a half from one of them"""
    pts = [(x, z)]; a = a0; want = rng.uniform(1.0, 1.4); th = np.radians(np.array([0, 9, -9, 18, -18, 30, -30, 45, -45, 65, -65]))
    for _ in range(int(L / 1.5)):
        aa = a + th; px, pz = pts[-1][0] + np.sin(aa) * 1.5, pts[-1][1] + np.cos(aa) * 1.5; d = dot(DT, px, pz); d2 = dot(DT, pts[-1][0] + np.sin(aa) * 4.5, pts[-1][1] + np.cos(aa) * 4.5); s = np.minimum(d, 1.3) * 3 + np.minimum(d2, 1.3) * 2 - 2.6 * np.abs(d - want).clip(0, 2.0) - np.abs(th) * 2.0 - 99 * (d < .90) - 99 * wet(px, pz); j = int(np.argmax(s))
        if s[j] < -20: break
        a = aa[j]; pts.append((px[j], pz[j]))
    return np.array(pts)
def smooth(p, it=3):
    for _ in range(it): q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p
def loop(line):
    """out on one side, round, and back on the other"""
    d = np.gradient(line, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([d[:, 1], -d[:, 0]], 1); o = .42; a, b = line + n * o, line - n * o; e1 = line[-1] + d[-1] * .65; e0 = line[0] - d[0] * .65; p = np.concatenate([a, [e1], b[::-1], [e0]]); p = smooth(p, 2); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; m = max(12, int(s[-1] / 1.15)); t = np.linspace(0, s[-1], m, endpoint=False); q = np.r_[p, p[:1]]; return np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1), s[-1]
SX = np.array([s[:2] for s in stand]); TSX = cKDTree(SX); print('  in that street after the knots:', sum(inside_street(s) for s in stand), flush=True)
for i in singles:
    k, r = rows[i]; x, z, a = r[:3]; pick.deep = False; ds, js = TS.query([x, z]); dw, v = aside(x, z); street = v is not None
    if street and ds > 3.6 and dw > 1.4: x, z = np.array([x, z]) + v * (dw - rng.uniform(.4, 1.4)); a = np.arctan2(-v[0], -v[1]) + rng.normal(0, .7)
    if ds < 3.6: f = np.arctan2(stalls[js][0] - x, stalls[js][1] - z) + rng.normal(0, .3); w = pick(['gio', 'nannina'] if rng.random() < .3 else MIX, x, z); add(x, z, f, w, st(w, ('talk', 'bend', 'listen') if rng.random() < .5 else ('listen', 'talk'))); continue
    if i in alone or i < len(rows) - len(more) and rng.random() < .13 and k not in ('p_porter', 'p_basket'): w = pick(KIND[k], x, z); d = clear(np.array([x]), np.array([z]))[0]; add(x, z, a, w, st(w, ('look', 'listen') if rng.random() < .5 else ('listen', 'look'))); continue
    c = []
    for q in range(8): c.append(corridor(x, z, a + q * np.pi / 4 + rng.normal(0, .2), rng.uniform(35, 95)))
    ok = False
    for best in sorted(c, key=lambda l: -len(l))[:5]:
        for cut in (len(best), len(best) * 3 // 4, len(best) // 2, len(best) // 3):
            if cut < 8: break
            for lead in (0, 2):
                p, L = loop(best[lead:cut])
                if (clear(p[:, 0], p[:, 1]) > .27).all() and not wet(p[:, 0], p[:, 1]).any() and TSX.query(p)[0].min() > .5: ok = True; break
            if ok: break
        if ok: break
    if not ok: w = pick(KIND[k], x, z); add(x, z, a, w, st(w, ('listen', 'look', 'talk'))); continue
    w = pick(KIND[k], x, z, 'walk'); p = p if rng.random() < .5 else p[::-1]; walk.append([str(w), int(rng.integers(1000)), round(float(rng.normal(1, .018)), 3), round(float(rng.random()), 4), p, L]); note(*p[0], w)
print('  after the single ones: stand', sum(inside_street(s) for s in stand), 'walkers whose way touches it', sum(any(inside_street(q) for q in w[4]) for w in walk), 'of', len(walk), flush=True)
# nobody walks through anybody: the start is moved, and who still collides stands still
def at(w, t): q, L = w[4], w[5]; s = (w[3] * L + t * SP[w[0]] * w[2]) % L / L * len(q); i = int(s); f = s - i; return q[i % len(q)] * (1 - f) + q[(i + 1) % len(q)] * f
tt = np.arange(0, 150, .5)
def tracks(w): q, L = w[4], w[5]; s = ((w[3] * L + tt * SP[w[0]] * w[2]) % L) / L * len(q); i = s.astype(int) % len(q); f = (s - s.astype(int))[:, None]; return q[i] * (1 - f) + q[(i + 1) % len(q)] * f
Tk = np.stack([tracks(w) for w in walk]) if walk else np.zeros((0, len(tt), 2)); dropped = set()
for rnd_ in range(5):
    bad = set()
    for j in range(len(tt)):
        for a, b in cKDTree(Tk[:, j]).query_pairs(.52):
            if a not in dropped and b not in dropped and a not in bad: bad.add(b)
    if not bad: break
    for b in bad:
        if rnd_ == 4: dropped.add(b)
        else: walk[b][3] = round(float(rng.random()), 4); Tk[b] = tracks(walk[b])
walk = [w for i, w in enumerate(walk) if i not in dropped]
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
X = np.array([s[:2] for s in stand]); tight = np.zeros(len(stand), bool); mates = {s[9] for s in stand if len(s) > 9} | {i for i, s in enumerate(stand) if len(s) > 9}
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
        if busy(stand[k]): continue
        near = {stand[j][3] for j in T3.query_ball_point(XS[k], 14)}; o = [w for w in CL if w not in near and stand[k][4] in CL[w]] or [w for w in MIX if w in CL and w not in near]
        if o: w = str(o[rng.integers(len(o))]); stand[k][3] = w; stand[k][4] = stand[k][4] if stand[k][4] in CL[w] else st(w, ('listen', 'talk', 'look')); stand[k][:] = stand[k][:8]
# standing is not all alike: many stand in their second way, and who is alone or at the end of a knot near a wall leans on it
X = np.array([s[:2] for s in stand]); T5 = cKDTree(X); lean = rest = 0
for i in rng.permutation(len(stand)):
    s = stand[i]; c = CL[s[3]]
    if s[7] is not None or len(s) > 8 and s[8] is None or s[4] == 'sit' or busy(s): continue
    d, v = towall(s[0], s[1])
    if 'lean' in c and d < 2.1 and rng.random() < .55:
        q = np.array(s[:2]) + v * (d - .285); d2, v2 = towall(*q)
        if abs(d2 - .285) < .05 and dot(DT, [q[0]], [q[1]])[0] > .1 and T5.query(q, k=2)[0][1] > .62 and not (len(walk) and any(abs(w[4][0][0] - q[0]) < 110 and abs(w[4][0][1] - q[1]) < 110 and np.hypot(*(np.asarray(w[4]) - q).T).min() < .5 for w in walk)):
            s[0], s[1] = round(float(q[0]), 2), round(float(q[1]), 2); s[2] = round(float(np.arctan2(-v2[0], -v2[1])) % 6.2832, 3); s[4] = 'lean'; s[:] = s[:8]; X[i] = q; T5 = cKDTree(X); lean += 1; continue
    if 'rest' in c and s[4] in ('listen', 'talk', 'look') and rng.random() < (.55 if s[4] == 'listen' else .22): s[4] = 'rest'; rest += 1
print(f'lean on a wall {lean}, stand in their second way {rest}; of all', {k: sum(s[4] == k for s in stand) for k in ('talk', 'listen', 'look', 'rest', 'lean', 'bend', 'sit')})
# nobody in the line of flight: who still stands in the middle of a street goes to its wall, or goes away; people at a stall stay with it
X = np.array([s[:2] for s in stand]); br = breadth(X[:, 0], X[:, 1]); dw = wall(X[:, 0], X[:, 1]); ds = TS.query(X)[0]; mid = (br < STREET) & (dw > EDGE) & np.array([s[7] is None and s[4] not in ('sit', 'lean') and not busy(s) for s in stand]); stall_ = mid & (ds < 2.6); moved = lost = 0; kill = set()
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
X = np.array([s[:2] for s in stand if s[7] is None]); br = breadth(X[:, 0], X[:, 1]); print('left in the middle of a street:', int(((br < STREET) & (wall(X[:, 0], X[:, 1]) > 2.) & (TS.query(X)[0] > 2.6)).sum()), 'of', int((br < STREET).sum()), 'standing in streets'); q = np.concatenate([w[4] for w in walk]); br = breadth(q[::3, 0], q[::3, 1]); d = wall(q[::3, 0], q[::3, 1]); print('walkers in streets, share of the way within 2 m of a wall:', round(float((d[br < STREET] < 2).mean()), 2))
inside = (wall(X[:, 0], X[:, 1]) < .2).sum(); same = 0; TT_ = cKDTree(np.array([s[:2] for s in stand])); 
for a, b in TT_.query_pairs(8.): same += stand[a][3] == stand[b][3]
out = dict(note='tools/people/crowd.py; all places are our own guess, by rule', stand=stand, walk=[[*w[:4], (lambda c: [int(v) for v in np.concatenate([c[:1], np.diff(c, axis=0)]).ravel()])(np.round(np.asarray(w[4]) * 100).astype(int)), sd_] for w, sd_ in zip(walk, sides)]); open(ROOT + 'people/crowd.json.gz', 'wb').write(gzip.compress(json.dumps(out, separators=(',', ':')).encode(), 9, mtime=0))
print(made, 'pairs,', runs, 'may run,', len(stand), 'stand,', len(walk), 'walk, dropped', len(dropped), '; taken out of walls', gone, '; still inside', int(inside), '; same person within 8 m', same, '; bytes', os.path.getsize(ROOT + 'people/crowd.json.gz'))

def street(x, z, heading, n=80, w=9):
    a = np.radians(heading); f = np.array([np.sin(a), -np.cos(a)]); g = np.array([-f[1], f[0]]); ins = lambda p: ((q := np.asarray(p) - [x, z]) @ f > 0) & (q @ f < n) & (np.abs(q @ g) < w); return int(ins([s[:2] for s in stand]).sum()), round(float(sum(ins(w_[4]).mean() for w_ in walk)), 1)
print('first 80 m at 82,-361 heading 213: standing, walking', street(82, -361, 213))
