"""The line of the third circuit as the landmark builder draws it (src/world/florence/walls.js) and its dry ditch (data/florence/landmarks/ditch.json), cut into the ground and painted.
Width 20.4 m north, 17.5 m south (Villani); depth, slope, wear, rubbish and wet places are estimates. The ground under walls, gates, outer courts and causeways keeps its height.
python3 tools/geo/terrain.py florence ditch   cuts it into the terrain that exists; ground.py paints it."""
import os, re, json, numpy as np, shapely
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))


def js(name): return json.loads(re.search(r'const %s = (\[\[.*?\]\]);' % name, open(f'{ROOT}/src/world/florence/walls.js').read()).group(1))


def circuit():
    """-> town inside the walls, lines of the standing wall (open at the two places where the river goes through)"""
    R, B = js('RING'), js('BANK'); i = R.index(B[0]); return Polygon(R[:i] + B + R[i + 1:]), unary_union([LineString(R[:i + 1] + B[1:]), LineString(R[i + 1:])])


def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Ditch:
    def __init__(s, plots, river):
        J = json.load(open(f'{ROOT}/data/florence/landmarks/ditch.json')); s.town, s.wall = circuit(); s.depth, s.bank = J['depth'], J['bank']; s.ways = J['causeways']
        courts = {}; [courts.setdefault(p['name'], []).append(p['g']) for p in plots if p['src'] == 'gate']; s.courts = unary_union([unary_union(g).convex_hull for g in courts.values()] + [Polygon()])
        raw = unary_union([Polygon(c[0], c[1:]).buffer(0) for c in J['cut']]); near = [p['g'] for p in plots if p['src'] != 'gate' and p['g'].distance(raw) < 3]
        s.cut = raw.difference(unary_union(near + [s.courts]).buffer(2.)).difference(river.buffer(14)); s.axes = unary_union([LineString([(x, z), (x + 60 * np.sin(np.radians(t)), z + 60 * np.cos(np.radians(t)))]) for x, z, t, h in s.ways])
        s.keep = unary_union([s.wall.buffer(9), s.axes.buffer(2.6, cap_style=2), s.courts.buffer(1)] + near); s.gates = shapely.points([(w[0], w[1]) for w in s.ways]); [shapely.prepare(g) for g in (s.cut, s.wall, s.keep, s.town)]

    def inside(s, x, z, reach=34):
        """-> selection of points at the walls, metres inside the cut (negative outside)"""
        x0, z0, x1, z1 = s.wall.bounds; i = np.flatnonzero((x > x0 - reach) & (x < x1 + reach) & (z > z0 - reach) & (z < z1 + reach)); P = shapely.points(x[i], z[i]); k = shapely.dwithin(s.wall, P, reach); i, P = i[k], P[k]; d = shapely.distance(s.cut.boundary, P); return i, P, np.where(shapely.contains(s.cut, P), d, -d)

    def deep(s, x, z, e):
        """metres below the ground beside it: worn edges, banks slid in places, an uneven bottom that has silted up here more, there less"""
        from terrain import noise as N
        w = e + 1.7 * N(x, z, 15, 301) + .7 * N(x, z, 5.5, 302); lie = s.bank * (1.25 + .45 * N(x, z, 31, 303) + .35 * np.clip(N(x, z, 9, 304), 0, 1)); d = np.clip(w / np.maximum(lie, .9), 0, None); full = s.depth * np.clip(.86 + .14 * N(x, z, 74, 305) - .30 * np.clip(N(x, z, 27, 306) - .35, 0, 1), .5, 1)
        d = full * (1 - np.exp(-(d / full) ** 2 * 1.1)) + .22 * N(x, z, 6.5, 307) * sstep(1.5, 5, e) + .10 * N(x, z, 2.7, 308) * sstep(.5, 3, e); return np.clip(d, 0, s.depth) * sstep(-.4, 1.2, e)

    def carve(s, out, only=None):
        """lowers the grids (name: x, z, h, cell), coarse ones first so that the finer ones meet them at their border. only: a box for a trial"""
        done = {}
        for n in ('core', 'river', 'shore'):
            gx, gz, h, c = out[n]; X, Z = np.meshgrid(gx, gz); i, P, e = s.inside(X.ravel(), Z.ravel()); x, z = X.ravel()[i], Z.ravel()[i]; d = np.where(e > 0, s.deep(x, z, e), 0) * (shapely.distance(s.keep, P) > 1.42 * c)
            if only is not None: d *= shapely.contains(only, P)
            for m in done:                                                    # towards its border a fine grid takes the shape of the coarse one under it
                ax, az, D, k = done[m]; edge = np.minimum(np.minimum(x - gx[0], gx[-1] - x), np.minimum(z - gz[0], gz[-1] - z)); t = sstep(0, 14, edge); d = d * t + map_coordinates(D, [(z - az[0]) / k, (x - ax[0]) / k], order=1) * (1 - t)
            D = np.zeros(h.size); D[i] = d; D = D.reshape(h.shape); done = {n: (gx, gz, D, c)}; out[n] = (gx, gz, (h - D).astype(np.float32), c); print('ditch', n, 'cells lowered', int((D > .05).sum()), 'deepest %.2f m' % D.max(), 'm3', round(D.sum() * c * c))
        return out

    def paint(s, a, X, Z, K, cell):
        """class map: trodden earth along both sides of the wall, rough banks, a dry bottom with mud, rubbish near the gates. K: classes by name. Paving and squares stay"""
        from terrain import noise as N
        from ground import hsh
        i, P, e = s.inside(X.ravel(), Z.ravel(), 36); x, z = X.ravel()[i], Z.ravel()[i]; c = a.ravel()[i].copy(); dw = shapely.distance(s.wall, P); dg = np.min([shapely.distance(g, P) for g in s.gates], 0); n1, n2, n3 = N(x, z, 17, 311), N(x, z, 5.2, 312), N(x, z, 2.1, 313); soft = ~np.isin(c, (K['FLAG'], K['BRICK'])); out_ = ~shapely.contains(s.town, P)
        lane = dw < 10.3 + 1.5 * n1 + .8 * n2; path = np.where((dw > 6.5) & (n1 + .5 * n3 > .55), K['GRASS'], K['EARTH']); c = np.where(soft & lane, path, c)
        verge = out_ & ~lane & (dw < 34) & (e <= 0); c = np.where(soft & verge & (c != K['EARTH']) & (n2 > -.3), K['GRASS'], c)
        bank = (e > 0) & ~lane; weeds = np.where(n1 + .6 * n2 > .28, K['LITTER'], np.where(n2 + .5 * n3 < -.78, K['EARTH'], K['GRASS'])); foot = s.bank * 2.6; floor = e > foot + .8 * n1; dry = np.where(n1 + .7 * n2 + .4 * n3 > .46, K['STUBBLE'], np.where(n2 + .6 * n3 < -.35, K['EARTH'], K['GRASS'])); wet = N(x, z, 44, 314) + .35 * n2 > .74; dry = np.where(wet, K['BANK'], dry)
        dirt = sstep(75, 22, dg) * .9 + .35 * n2 + .3 * n3 > .62; c = np.where(soft & bank, np.where(floor, dry, weeds), c); c = np.where(soft & bank & dirt, np.where(N(x, z, 9.5, 316) + .35 * n3 + .35 * (hsh(np.round(x), np.round(z), 317) - .5) > -.05, K['LITTER'], K['EARTH']), c); b = a.ravel().copy(); b[i] = c; return b.reshape(a.shape).astype(np.uint8)

    def nettles(s, rng):
        """low growth on the banks, thick near the gates. -> x, z, size"""
        x0, z0, x1, z1 = s.cut.bounds; n = int(.25 * (x1 - x0) * (z1 - z0)); x, z = rng.uniform(x0, x1, n), rng.uniform(z0, z1, n); P = shapely.points(x, z); k = shapely.contains(s.cut, P); x, z, P = x[k], z[k], P[k]; from terrain import noise as N
        e = shapely.distance(s.cut.boundary, P); dg = np.min([shapely.distance(g, P) for g in s.gates], 0); k = rng.random(len(x)) < np.clip(.10 + .5 * (N(x, z, 12, 315) - .2) + .5 * sstep(80, 20, dg), 0, .8) * np.where(e < 5, 1, .35); k &= shapely.distance(s.axes, P) > 4; return x[k], z[k], rng.uniform(.12, .30, k.sum())
