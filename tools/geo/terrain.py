"""Terrain of about 1505 from TINITALY 1.1, with town levels rebuilt, modern cuts removed, the Arno carved, quarries cut.
Writes data/<city>/terrain/{terrain.json, l*.bin} and the working copy /home/user/data/geo/work/<city>_terrain.npz.  docs/GEO.md explains each step.
usage: python3 terrain.py florence"""
import sys, os, json, gzip
import numpy as np, shapely
from scipy.ndimage import gaussian_filter, median_filter, distance_transform_edt, map_coordinates
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, linemerge
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import Proj
from dem import sample
from geo_io import load, polys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); WORK = '/home/user/data/geo/work'

# name, x0, z0, nx, nz, cell (m). Finer first. Samples sit on the corners: x = x0 + i*cell.
LEVELS = {'florence': [('shore', -1536, -256, 2049, 1025, 1.25), ('river', -1700, -760, 1025, 1025, 2.5), ('core', -2560, -1760, 1025, 1025, 5.0), ('ceceri', 2600, -4400, 513, 513, 5.0), ('mid', -10240, -10240, 1025, 1025, 20.0), ('far', -30720, -30720, 1025, 1025, 60.0)]}

# Water level at low spring flow along the Arno: (x of the centreline, level m). Pools between weirs are nearly flat. Sources: docs/GEO.md.
WEIR_SN = [(985, 790), (972, 808), (828, 879), (805, 905)]              # San Niccolo, standing today on the medieval line
WEIR_SR = [(-958, 92), (-912, 229), (-880, 300), (-874, 318)]            # Santa Rosa / Ognissanti
POOL_UP, POOL_MID, POOL_LOW = 45.0, 41.8, 38.0


from scipy.ndimage import spline_filter


def noise(x, z, scale, seed):
    """smooth value noise, -1..1"""
    if seed not in _N: _N[seed] = spline_filter(np.random.default_rng(seed).uniform(-1, 1, (256, 256)), 3, mode='grid-wrap')
    u, v = np.asarray(x) / scale + 128, np.asarray(z) / scale + 128
    return map_coordinates(_N[seed], [np.atleast_1d(v) % 256, np.atleast_1d(u) % 256], order=3, mode='grid-wrap', prefilter=False).reshape(np.shape(u))


_N = {}


def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def inpaint(H, mask, sm):
    """thin plate surface through the hole: second-order smooth continuation of the slopes around it"""
    from scipy.ndimage import label, binary_dilation
    from scipy.sparse import csr_matrix
    from scipy.sparse.linalg import splu
    H = H.copy(); lab, n = label(binary_dilation(mask, iterations=1))
    K = {(0, 0): 20, (1, 0): -8, (-1, 0): -8, (0, 1): -8, (0, -1): -8, (1, 1): 2, (1, -1): 2, (-1, 1): 2, (-1, -1): 2, (2, 0): 1, (-2, 0): 1, (0, 2): 1, (0, -2): 1}
    for k in range(1, n + 1):
        q = np.argwhere(lab == k); q = q[(q[:, 0] > 1) & (q[:, 0] < H.shape[0] - 2) & (q[:, 1] > 1) & (q[:, 1] < H.shape[1] - 2)]
        if len(q) < 3: continue
        idx = -np.ones(H.shape, int); idx[q[:, 0], q[:, 1]] = np.arange(len(q)); r, c, v = [], [], []; rhs = np.zeros(len(q)); me = np.arange(len(q))
        for (di, dj), w in K.items():
            i, j = q[:, 0] + di, q[:, 1] + dj; t = idx[i, j]; u = t >= 0; r.append(me[u]); c.append(t[u]); v.append(np.full(u.sum(), float(w))); rhs[~u] -= w * H[i[~u], j[~u]]
        H[q[:, 0], q[:, 1]] = splu(csr_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(len(q),) * 2).tocsc()).solve(rhs)
    return H


class River:
    def __init__(s, city):
        W = load(city, 'water')
        L = linemerge([r['g'] for r in W if r['class'] == 'river' and r['g'].geom_type == 'LineString' and r['name'] == 'Arno'])
        L = L if L.geom_type == 'LineString' else max(L.geoms, key=lambda l: l.length)
        near = L.intersection(box(-12000, -5000, 12000, 5000)); near = near if near.geom_type == 'LineString' else max(near.geoms, key=lambda l: l.length)
        c = shapely.get_coordinates(near); near = LineString(c if c[0, 0] > c[-1, 0] else c[::-1])       # runs downstream, east to west
        s.line, s.full = near, L
        mod = unary_union([q for r in W if r['class'] == 'river' for q in polys(r['g']) if q.area > 20000 and q.intersects(near)])
        town = mod.intersection(box(-1330, -400, 1010, 1200))                # between the walls: today's banks, which follow the medieval ones
        # outside the walls: unembanked, wider, with gravel bars. half width varies along the stream
        pts = [near.interpolate(d) for d in np.arange(0, near.length, 25)]; out = []
        for i, p in enumerate(pts):
            d = i * 25; k = 62 + 20 * np.sin(d / 610.0) + 12 * np.sin(d / 233.0 + 1); out.append(p.buffer(k, 12))
        wide = unary_union(out).difference(box(-1290, -400, 990, 1200))
        s.poly = unary_union([town, wide, mod.intersection(box(-1500, -400, 1150, 1200))]).buffer(12).buffer(-12).buffer(-6).buffer(6)
        s.poly = max(polys(s.poly), key=lambda p: p.area); s.poly = Polygon(s.poly.exterior).simplify(.8)
        up = Polygon(WEIR_SN + [(805, 1500), (12000, 5000), (12000, -5000), (985, -200)]); lo = Polygon(WEIR_SR + [(-874, 900), (-12000, 5000), (-12000, -5000), (-958, -400)])
        s.up, s.lo = up, lo

    def level(s, x, z):
        """water surface"""
        P = shapely.points(x, z); ch = s.line.line_locate_point(P)
        a = s.line.line_locate_point(Point(900, 843)); b = s.line.line_locate_point(Point(-916, 209))
        u = POOL_UP + np.maximum(a - ch, 0) * .00105; m = POOL_MID + (b - ch) * 1e-4; l = POOL_LOW - np.maximum(ch - b, 0) * .00098
        shapely.prepare(s.up); shapely.prepare(s.lo)
        return np.where(shapely.contains(s.up, P), u, np.where(shapely.contains(s.lo, P), l, m)), ch


def controls(city):
    """Independent street levels: elevations tagged on city trees (municipal register, through OpenStreetMap) plus published figures."""
    c = []
    for r in load(city, 'land'):
        if r.get('elevation') is not None and r['class'] == 'tree': c.append((r['g'].x, r['g'].y, float(r['elevation']), 'tree register'))
    c.append((0, 440, 50.0, 'Municipio, Piazza della Signoria'))
    return c


def build(city):
    P = Proj(city); os.makedirs(WORK, exist_ok=True); out = {}; R = River(city)
    roads = load(city, 'segment'); cuts = []
    for r in roads:
        n = (r['name'] or '').lower()
        if r['g'].geom_type != 'LineString': continue
        if any(k in n for k in ('viale michelangelo', 'viale michelangiolo', 'viale galileo', 'viale niccolò machiavelli', 'viale machiavelli', 'viale giuseppe poggi', 'viale torricelli', 'via delle porte sante')): cuts.append(r['g'].buffer(17))
        elif r['subtype'] == 'rail' or r['class'] in ('motorway', 'trunk'): cuts.append(r['g'].buffer(24))
    piazzale = unary_union([r['g'] for r in load(city, 'land_use') if (r['name'] or '') == 'Piazzale Michelangiolo'] or [Point(720, 1140)]).buffer(26); fort = Point(-185, 1112).buffer(112)
    cuts = unary_union(cuts + [piazzale, fort]); shapely.prepare(cuts)
    ctl = controls(city); report = {}
    base = {}
    for name, x0, z0, nx, nz, s in LEVELS[city]:
        X, Z = np.meshgrid(x0 + np.arange(nx) * s, z0 + np.arange(nz) * s)
        if s >= 50: H = np.mean([sample(city, X + a, Z + b) for a in (-8, 8) for b in (-8, 8)], 0); H = np.maximum(H, .15 * H + .85 * np.max([sample(city, X + a, Z + b) for a in (-20, 0, 20) for b in (-20, 0, 20)], 0) - 1.5) * (H > 250) + H * (H <= 250)
        else: H = gaussian_filter(sample(city, X, Z, order=1), 13 / s)                                     # 13 m: rounds the triangle facets, keeps spurs
        H = H.astype(np.float64)
        if s < 50:
            # 1. modern cuts and terraces: refill from their surroundings
            mask = shapely.contains_xy(cuts, X, Z)
            if mask.any():
                H = inpaint(H, mask, 9 / s)
            # 2. the plain: rail and road banks, building bumps out. weight 1 where the land is flat at the 300 m scale
            low = gaussian_filter(median_filter(H, size=int(90 / s) | 1), 55 / s); gz, gx = np.gradient(gaussian_filter(H, 80 / s), s); slope = np.hypot(gx, gz)
            flat = (1 - sstep(.022, .05, slope)) * (1 - sstep(62, 95, low)); H = H * (1 - flat) + low * flat
            # 3. town: pull the smooth surface to known street levels (radius 420 m), outliers over 6 m off are listed, not used
            num = np.zeros_like(H); den = np.full_like(H, .6)
            for cx, cz, ele, src in ctl:
                if x0 <= cx <= X.max() and z0 <= cz <= Z.max():
                    v = map_coordinates(H, [[(cz - z0) / s], [(cx - x0) / s]], order=1)[0]; d = ele - v
                    fl = map_coordinates(flat, [[(cz - z0) / s], [(cx - x0) / s]], order=1)[0]
                    if abs(d) < 6 and fl > .6: k = np.exp(-((X - cx) ** 2 + (Z - cz) ** 2) / (2 * 420 ** 2)); num += k * d; den += k
            H += flat * num / den
        # 4. the Arno
        if s < 50:
            near = (X > -11500) & (X < 11500) & (Z > -4800) & (Z < 4800); ix = np.argwhere(near & (np.abs(X) < 1e9)); xs, zs = X[near], Z[near]
            pp = shapely.points(xs, zs); shapely.prepare(R.poly); ins = shapely.contains(R.poly, pp); d = np.full(len(xs), 1e3)
            cand = shapely.dwithin(R.poly.exterior, pp, 140); d[cand] = shapely.distance(R.poly.exterior, pp[cand]); sd = np.where(ins, -d, d)
            use = sd < 139; lev, ch = R.level(xs[use], zs[use]); sd = sd[use]; h = H[near][use]
            inside_walls = sstep(-1500, -1250, xs[use]) * (1 - sstep(850, 1010, xs[use]))
            # banks inside the walls: uneven width, spits and small bays, gullies worn by rain, carts and cattle (shape invented; open renai documented at San Niccolo and below Ognissanti)
            wob = inside_walls * (3.2 * noise(xs[use], zs[use], 46, 21) + 1.6 * noise(xs[use], zs[use], 17, 22)); sd = np.where(np.abs(sd) < 40, sd + wob * np.clip(1 - np.abs(sd) / 40, 0, 1), sd)
            bed = lev - 1.7 + .9 * noise(ch, sd * 3 + xs[use] * .0, 170, 11)
            bars = noise(ch * .55, sd * 2.2, 95, 5) * .5 + noise(ch, sd * 3, 60, 6) * .3
            bed += (1 - inside_walls) * sstep(.05, .45, bars) * 2.5 * sstep(0, 10, -sd)                      # gravel bars and islands outside the walls
            bank_top = np.maximum(h, lev + 2.4); w = 11 + 26 * (1 - inside_walls) * (.55 + .45 * noise(ch, sd * 0, 240, 9)) + inside_walls * 9 * np.clip(noise(ch, sd * 0, 130, 23) + .35, 0, 1)
            t = np.clip((sd + 6) / w, 0, 1); shore = bed + (lev + .25 - bed) * sstep(0, 1, np.clip((sd + 14) / 14, 0, 1))
            v = np.where(sd <= 0, np.minimum(shore, lev + .9), lev + .25 + (bank_top - lev - .25) * sstep(0, 1, np.clip(sd / w, 0, 1)))
            # stretches of wall and of houses in the water: the land behind stands at street height, the foot drops straight to the bed. Fine relief of the open shore: scarps, bars, hollows that hold water, wheel and foot paths
            if s < 4:
                from shore import Shore
                S_ = Shore(R.poly, R.line); kd, dk = S_.at(xs[use], zs[use]); xx, zz = xs[use], zs[use]; hard = (kd >= 2) & (dk < 60) & (inside_walls > .5); raw = np.where(ins, -d, d)[use]
                v = np.where(hard, np.where(raw > .9, lev + .25 + (np.maximum(bank_top, lev + 3.4) - lev - .25) * np.clip(.86 + .14 * sstep(0, 12, raw), 0, 1), np.where(raw < -.9, np.minimum(bed, lev - 1.1), lev - 1.1 + (raw + .9) / 1.8 * 3.6)), v)
                low = (kd == 1) & (dk < 60) & (inside_walls > .5); v = np.where(low & (raw > .9), np.maximum(v, lev + 1.5 + .4 * noise(xx, zz, 14, 41)), v); v = np.where(low & (raw < -.9), np.minimum(v, lev - .7), v)
                op = (1 - hard * 1.) * (1 - low * .6) * inside_walls; near_ = np.exp(-((raw - 5) / 13.) ** 2) * op
                scarp = np.clip(noise(ch, raw * 0 + 7, 34, 42) + .25, 0, 1) * .75; line_ = 4.5 + 3.5 * noise(ch, raw * 0 + 3, 23, 43); v += op * scarp * (sstep(line_ - .7, line_ + .7, raw) - .55) * np.exp(-((raw - line_) / 6.) ** 2)          # a worn edge where high water bit into the bank
                v += near_ * (.16 * noise(xx, zz, 5.2, 44) + .07 * noise(xx, zz, 2.3, 45)); v -= near_ * .42 * np.clip(noise(xx, zz, 8.5, 46) - .42, 0, 1) * 2                                      # hummocks and hollows
                bar = np.clip(noise(ch * .8, raw * 1.6, 38, 47) + .45 * noise(xx, zz, 15, 48) - .12, 0, 1); k_ = op * np.exp(-((raw + 5.5) / 5.) ** 2) * bar; v = np.maximum(v, np.where(k_ > .05, lev - .9 + 2.6 * np.minimum(k_, .47), -99))                          # shoals just off the shore
            v = np.where(sd <= -14, bed, v); on = np.exp(-((sd - w * .45) / (w * .5)) ** 2); v += (on * (1 - hard) if s < 4 else on) * (.34 * noise(xs[use], zs[use], 11, 24) - .55 * np.clip(noise(ch, sd * .12, 21, 25) - .35, 0, 1) * 1.5); tmp = H[near]; tmp[use] = v; H[near] = tmp
        else:
            near = (np.abs(X) < 11500) & (np.abs(Z) < 4800); pp = shapely.points(X[near], Z[near]); d = shapely.distance(R.line, pp); lev, _ = R.level(X[near], Z[near]); tmp = H[near]; k = d < 90; tmp[k] = np.minimum(tmp[k], lev[k] - 1); H[near] = tmp
        # 5. Monte Ceceri: open grey sandstone quarries, benches cut into the south and west brow
        if s < 50 and city == 'florence':
            for qx, qz, qr, top, dep, ang in QUARRIES:
                ca, sa = np.cos(ang), np.sin(ang); u = (X - qx) * ca + (Z - qz) * sa; v = -(X - qx) * sa + (Z - qz) * ca       # u points downhill, out of the quarry
                m = (np.abs(u) < qr * 2) & (np.abs(v) < qr * 2)
                if not m.any(): continue
                rr = np.hypot(u / 1.0, v / 1.25) + 7 * noise(X, Z, 38, int(qr)); inside = rr < qr
                floor = float(sample(city, qx + ca * qr * .8, qz + sa * qr * .8)); bench = np.floor(np.clip((qr - rr) / (qr * .3), 0, 3)); target = floor + 1 + dep * np.clip(1 - bench / 3, 0, 1) * (u < qr * .35)
                cut = np.where(inside & (H > target), target, H); H = np.where(m, gaussian_filter(cut, .55) * .6 + cut * .4, H)
        out[name] = (X[0], Z[:, 0], H.astype(np.float32), s); print(name, H.shape, 'min %.1f max %.1f' % (H.min(), H.max()), flush=True)
    # borders: ease each finer patch into the next coarser one so that no step shows
    order = [l[0] for l in LEVELS[city]]
    def look(xs, zs, skip):
        res = np.full(np.shape(xs), np.nan)
        for n in order:
            if n in skip: continue
            gx, gz, h, s = out[n]; ok = np.isnan(res) & (xs >= gx[0]) & (xs <= gx[-1]) & (zs >= gz[0]) & (zs <= gz[-1])
            if ok.any(): res[ok] = map_coordinates(h, [(zs[ok] - gz[0]) / s, (xs[ok] - gx[0]) / s], order=1)
        return res
    for n in order[:-1]:
        gx, gz, h, s = out[n]; X, Z = np.meshgrid(gx, gz); e = np.minimum(np.minimum(X - gx[0], gx[-1] - X), np.minimum(Z - gz[0], gz[-1] - Z)); band = 60 if s < 2 else 160 if s < 10 else 800
        m = e < band; t = sstep(0, 1, e[m] / band); h[m] = h[m] * t + look(X[m], Z[m], order[:order.index(n) + 1]) * (1 - t)
    heads(city, out); np.savez_compressed(f'{WORK}/{city}_terrain_before_ditch.npz', **{f'{n}_{k}': v for n in out for k, v in zip(('x', 'z', 'h', 's'), out[n])})
    np.savez_compressed(f'{WORK}/{city}_terrain.npz', **{f'{n}_{k}': v for n in out for k, v in zip(('x', 'z', 'h', 's'), out[n])}); return out, R, ctl


# x, z of the centre, radius, unused, height of the back wall, downhill direction (radians, x towards z). Positions: docs/GEO.md (plausible, on the documented south and west brow)
QUARRIES = [(3790, -3090, 62, 0, 22, 2.35), (3905, -3010, 74, 0, 26, 1.75), (4030, -3050, 55, 0, 18, 1.35), (3725, -3230, 48, 0, 16, 2.9), (3990, -2890, 50, 0, 15, 1.6), (4170, -3000, 58, 0, 17, 1.0)]


# bridge heads: end of the deck, direction inland, half width, height of the deck there. The land is raised to meet it (the deck itself is a landmark model, tools/florence/bridges.py)
HEADS = {'florence': [((-479, 496.5), (-.441, .897), 5.2, 49.6), ((-435, 407), (.441, -.897), 5.2, 49.6)]}


def heads(city, out):
    for (px, pz), (ux, uz), hw, y in HEADS.get(city, []):
        for n, (gx, gz, h, s) in out.items():
            if s > 5 or not (gx[0] < px < gx[-1] and gz[0] < pz < gz[-1]): continue
            X, Z = np.meshgrid(gx, gz); a = (X - px) * ux + (Z - pz) * uz; b = np.abs(-(X - px) * uz + (Z - pz) * ux)
            w = sstep(-1.2 - s, -.2, a) * (1 - sstep(4, 15, a)) * (1 - sstep(hw, hw + 4, b)); up = np.maximum(y - .06 - h, 0) * w; h += up.astype(h.dtype); print('bridge head', (px, pz), n, 'raised by at most %.2f m' % up.max())


def write(city, out):
    """int16 centimetre-ish steps, second-order delta along rows, gzip. header in terrain.json"""
    d = f'{ROOT}/data/{city}/terrain'; os.makedirs(d, exist_ok=True); meta = []
    for n, (gx, gz, h, s) in out.items():
        q = {1.25: .02, 2.5: .05, 5.0: .05, 20.0: .1, 60.0: .25}[s]; a = np.round(h / q).astype(np.int32); p = a.copy(); p[:, 1:] -= a[:, :-1]; p[1:, 1:] -= a[:-1, 1:] - a[:-1, :-1]; p[1:, 0] -= a[:-1, 0]      # plane predictor
        b = p.astype('<i2'); by = b.view(np.uint8).reshape(-1, 2); raw = by[:, 0].tobytes() + by[:, 1].tobytes(); z = gzip.compress(raw, 9, mtime=0); open(f'{d}/{n}.bin', 'wb').write(z)
        assert np.abs(p).max() < 32767; meta.append(dict(name=n, x0=float(gx[0]), z0=float(gz[0]), nx=len(gx), nz=len(gz), cell=s, step=q, bytes=len(z))); print(n, len(z) // 1024, 'KB')
    json.dump(dict(levels=meta), open(f'{d}/terrain.json', 'w'))


if __name__ == '__main__':
    city = sys.argv[1]
    if sys.argv[2:] == ['heads']:                                                            # only the bridge heads, on the terrain that exists
        T = np.load(f'{WORK}/{city}_terrain.npz'); out = {n: (T[n + '_x'], T[n + '_z'], T[n + '_h'].copy(), float(T[n + '_s'])) for n in [k[:-2] for k in T.files if k.endswith('_h')]}
        heads(city, out); np.savez_compressed(f'{WORK}/{city}_terrain.npz', **{f'{n}_{k}': v for n in out for k, v in zip(('x', 'z', 'h', 's'), out[n])}); write(city, out); sys.exit()
    if sys.argv[2:3] == ['ditch']:                                                           # the ditch before the walls, always from the ground before it was dug. Needs the plan. With four numbers x0 z0 x1 z1: a trial, written to the scratch file named after them only
        import pickle, ditch
        D = pickle.load(open(f'{WORK}/{city}_plan.pkl', 'rb')); f = f'{WORK}/{city}_terrain_before_ditch.npz'; T = np.load(f if os.path.exists(f) else f'{WORK}/{city}_terrain.npz'); out = {n: (T[n + '_x'], T[n + '_z'], T[n + '_h'].copy(), float(T[n + '_s'])) for n in [k[:-2] for k in T.files if k.endswith('_h')]}
        pack = lambda o: {f'{n}_{k}': v for n in o for k, v in zip(('x', 'z', 'h', 's'), o[n])}
        if not os.path.exists(f): np.savez_compressed(f, **pack(out))
        trial = [float(v) for v in sys.argv[3:7]]; ditch.Ditch(D['plots'], D['river']).carve(out, box(*trial) if trial else None); np.savez_compressed(sys.argv[7] if trial else f'{WORK}/{city}_terrain.npz', **pack(out))
        if not trial: write(city, out)
        sys.exit()
    out, R, ctl = build(city); write(city, out)
    import pickle; pickle.dump(dict(river=R.poly, line=R.line, up=R.up, lo=R.lo), open(f'{WORK}/{city}_river.pkl', 'wb'))
