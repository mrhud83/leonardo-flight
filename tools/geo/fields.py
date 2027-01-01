"""Structure of the hill slopes: terraces along the contour lines with dry-stone walls, rows that follow them, walled lanes, hedges and brambles on borders, avenues of cypress.
Called by ground.py. That Florentine slopes were terraced and planted so about 1500 is documented (Chain view, Cento vedute, Gozzoli's and Botticini's backgrounds); where each wall ran is an estimate drawn from the measured ground.
Writes data/<city>/terrain/lines.bin: walls and vine rows as lines (x, z in 1/4 m, height in cm, one seed per line); src/world/fields.js builds the stones and the vines."""
import math, struct, gzip, json
import numpy as np, numba as nb, shapely
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.ops import unary_union

DH = np.array([1.35, 1.65, 2.0, 2.5])          # m of height from terrace to terrace, one value for each district


def terrace(hs, bi, bj, hsh):
    k = np.floor(hsh(bi, bj, 91) * 4).astype(int); return hs / DH[k] + hsh(bi, bj, 92), k


@nb.njit
def chains(f, ok):
    """level lines of f at whole numbers through the cells marked ok, as chains of points (row, column)"""
    n, m = f.shape; N = n * m; pos = np.full(2 * N, -1., np.float32); link = np.full((2 * N, 2), -1, np.int32); fl = np.floor(f)
    for i in range(n):
        for j in range(m):
            if j + 1 < m and abs(fl[i, j] - fl[i, j + 1]) == 1: L = max(fl[i, j], fl[i, j + 1]); pos[i * m + j] = (L - f[i, j]) / (f[i, j + 1] - f[i, j])
            if i + 1 < n and abs(fl[i, j] - fl[i + 1, j]) == 1: L = max(fl[i, j], fl[i + 1, j]); pos[N + i * m + j] = (L - f[i, j]) / (f[i + 1, j] - f[i, j])
    for i in range(n - 1):
        for j in range(m - 1):
            if not ok[i, j]: continue
            e = (i * m + j, i * m + m + j, N + i * m + j, N + i * m + j + 1); c = 0; a = b = -1
            for q in e:
                if pos[q] >= 0:
                    c += 1
                    if a < 0: a = q
                    else: b = q
            if c != 2: continue
            for p, q in ((a, b), (b, a)):
                if link[p, 0] < 0: link[p, 0] = q
                elif link[p, 1] < 0: link[p, 1] = q
    seen = np.zeros(2 * N, np.bool_); out = []; cut = [0]
    for ps in range(2):
        for s in range(2 * N):
            if seen[s] or link[s, 0] < 0 or (ps == 0 and link[s, 1] >= 0): continue
            p = s
            while p >= 0 and not seen[p]:
                seen[p] = True; q = p % N; i, j = q // m, q % m; out.append((i + (pos[p] if p >= N else 0.), j + (0. if p >= N else pos[p]))); a, b = link[p, 0], link[p, 1]; p = a if a >= 0 and not seen[a] else b if b >= 0 and not seen[b] else -1
            cut.append(len(out))
    return out, cut


def resample(c, step):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; n = max(2, int(round(s[-1] / step)) + 1); t = np.linspace(0, s[-1], n); return np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]), s[-1]


def side(c):
    d = np.gradient(c, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; return d, np.column_stack([-d[:, 1], d[:, 0]])


class Lines:
    def __init__(s, no=None): s.b = []; s.n = [0, 0, 0]; s.m = [0., 0., 0.]; s.no = no; no is None or shapely.prepare(no)          # no: ground where no line may run
    def add(s, kind, c, h, seed, extra=0):
        """kind 0 terrace wall (uphill on the left hand), 1 wall that stands free, 2 vine rows (extra = number of rows uphill, h = distance to the next)"""
        if len(c) < 2: return
        if s.no is not None and (bad := shapely.intersects_xy(s.no, c[:, 0], c[:, 1])).any():
            for k in np.split(np.arange(len(c)), np.flatnonzero(np.diff(bad.astype(int))) + 1):
                if not bad[k[0]]: s.put_(kind, c[k], np.broadcast_to(h, len(c))[k], seed, extra)
        else: s.put_(kind, c, h, seed, extra)

    def put_(s, kind, c, h, seed, extra):
        if len(c) < 2: return
        q = np.round(c * 4).astype('<i2'); s.b.append(struct.pack('<BBH', kind | extra << 2, seed & 255, len(c)) + q[:, 0].tobytes() + q[:, 1].tobytes() + np.clip(np.asarray(h) * 100, 0, 255).astype(np.uint8).tobytes()); s.n[kind] += 1; s.m[kind] += float(np.hypot(*np.diff(c, axis=0).T).sum())


def slopes(T, A, D, river, hr, put, cls, hsh, district, noise, classes, SPEC, rng, houses, out):
    """walls, rows and brush of the hills. Returns the raster of terraced cells (4 m, class_mid)"""
    GRASS, EARTH, GREEN, PLOUGH, VINE, OLIVE, STUBBLE, GARDEN, LITTER = classes; OL, CY, SH, VM, OK, HO, FG, FB = SPEC; a, h, sl, ang, (X, Z), edge = A['class_mid']; w = np.s_[620:3480, 620:3560]; a, X, Z = a[w], X[w], Z[w]; x0, z0 = X[0, 0], Z[0, 0]
    hs = gaussian_filter(h, 3.5)[w]; gz, gx = np.gradient(hs, 4.); s = np.hypot(gx, gz); bi, bj = district(X, Z); f, k = terrace(hs, bi, bj, hsh)
    ring = D.get('ring_layout', D['ring']); far = np.hypot(X, Z) > 1050; flat = np.isin(a, (OLIVE, VINE, GARDEN, GREEN, PLOUGH, STUBBLE, GRASS)); dist = hsh(bi, bj, 93); want = np.where(np.isin(a, (STUBBLE, GRASS)), .34, .70); patch = .5 + .5 * noise(X, Z, 130, 94) * 1.3
    ter = flat & far & (s > .085) & (s < .5) & (hs > 58) & (hs < 420) & (dist * .45 + patch * .55 < want) & ((np.hypot(X, Z) < 3900 + 400 * noise(X, Z, 700, 131)) | (np.hypot(X - 3890, Z + 3230) < 1700 + 300 * noise(X, Z, 500, 132)))
    hull = ring.buffer(24); shapely.prepare(hull); inside = lambda x, z: shapely.contains_xy(hull, x.ravel(), z.ravel()).reshape(x.shape)
    L = Lines(unary_union([D['ditch'].wall.buffer(9.3), D['ditch'].cut, D['ditch'].axes.buffer(4)]) if 'ditch' in D else None); npt = 0; tot = 0.; at = lambda R, c: map_coordinates(R, [(c[:, 1] - z0) / 4, (c[:, 0] - x0) / 4], order=1, mode='nearest'); near_ = lambda R, c: R[np.clip(((c[:, 1] - z0) / 4 + .5).astype(int), 0, R.shape[0] - 1), np.clip(((c[:, 0] - x0) / 4 + .5).astype(int), 0, R.shape[1] - 1)]
    olive = []; brush = []
    for q in range(4):
        P_, cut = chains(f.astype(np.float64), ter & (k == q)); P_ = np.array(P_)
        for u, v in zip(cut[:-1], cut[1:]):
            if v - u < 5: continue
            c = np.column_stack([x0 + P_[u:v, 1] * 4, z0 + P_[u:v, 0] * 4]); c, ln = resample(c, 5.)
            if ln < 16: continue
            c = np.column_stack([np.convolve(np.pad(c[:, i], 1, mode='edge'), [.25, .5, .25], 'valid') for i in (0, 1)]); m = len(c) // 2; d, n = side(c); up = at(gx, c) * n[:, 0] + at(gz, c) * n[:, 1]
            if np.mean(up) < 0: c = c[::-1]; d, n = side(c)
            c = c + n * (.55 * noise(c[:, 0], c[:, 1], 17, 95))[:, None]; sd = int(rng.integers(256)); S_ = np.arange(len(c)) * 5.; g = noise(c[:, 0], c[:, 1], 46, 96); keep = g > -.52 + .25 * (rng.random() < .2); kc = near_(a, c); slope = np.maximum(at(s, c), .06); wide = DH[q] / slope
            H = np.clip(DH[q] * .66 * (1 + .30 * noise(c[:, 0], c[:, 1], 33, 97) + .16 * noise(c[:, 0], c[:, 1], 9, 98)), .55, 1.85); H = np.where(noise(c[:, 0], c[:, 1], 7, 99) > .60, H * .35, H)
            for r in np.split(np.arange(len(c)), np.flatnonzero(np.diff(keep.astype(int)) != 0) + 1):
                if len(r) > 2 and keep[r[0]]: L.add(0, c[r], H[r], sd)
            # what grows on the terrace above this wall; lift: how far the levelled ground stands over the slope there
            Hk = np.where(keep, H, 0)
            for r in np.split(np.arange(len(c)), np.flatnonzero(np.diff(kc.astype(int)) != 0) + 1):
                if len(r) < 3: continue
                t, W, ty = kc[r[0]], float(np.median(wide[r])), rng.random(); C, N_, L_ = c[r], n[r], (len(r) - 1) * 5.; lift = lambda e, o: np.maximum(0, np.interp(e, np.arange(len(r)) * 5., Hk[r]) - .10 + .03 * o - np.interp(e, np.arange(len(r)) * 5., slope[r]) * o); pick = lambda e: (np.interp(e, np.arange(len(r)) * 5., C[:, 0]), np.interp(e, np.arange(len(r)) * 5., C[:, 1]), np.interp(e, np.arange(len(r)) * 5., N_[:, 0]), np.interp(e, np.arange(len(r)) * 5., N_[:, 1]))
                if t == OLIVE or (t in (GREEN, PLOUGH, GRASS, STUBBLE, GARDEN) and ty < .30):
                    st = rng.uniform(5.2, 7.6) * (1 if t == OLIVE else 1.7); o = rng.uniform(.38, .55) * W if W < 9 else rng.uniform(2.6, 3.6)
                    while o < W - 1.6:
                        e = np.cumsum(st * np.exp(rng.normal(0, .22, int(L_ / st) + 2))) - rng.uniform(0, st); e = e[(e > 0) & (e < L_)]; x, z, nx, nz = pick(e); j = rng.normal(0, .5, len(e)); x, z = x + nx * (o + j), z + nz * (o + j); g_ = noise(x, z, 27, 101) + .3 * noise(x, z, 160, 102); ok = (g_ > -.42) & (rng.random(len(e)) < .93); old = .92 + .28 * noise(x, z, 210, 103); young = rng.random(len(e)) < .10; olive.append(np.column_stack([x, z, np.where(young, rng.uniform(.28, .5, len(e)), old * np.exp(rng.normal(0, .15, len(e)))), lift(e, o + j)])[ok]); o += rng.uniform(5., 7.)
                elif t == VINE:
                    if ty < .42:                                                                 # trained on maples along the edge, corn behind
                        e = np.arange(rng.uniform(.5, 5), L_, 5.6); x, z, nx, nz = pick(e); th = np.arctan2(np.gradient(z), np.gradient(x)) if len(e) > 1 else np.zeros(len(e)); ok = noise(x, z, 24, 104) > -.5; put(x[ok] + nx[ok] * 1.5, z[ok] + nz[ok] * 1.5, VM, rng.uniform(.6, .95, ok.sum()), (th[ok] / (2 * np.pi)) % 1, lift(e, 1.5)[ok])
                    else:
                        gap = 1.7 + sd / 255 * .8; nr = int(min(60, max(1, (W - 1.4) / gap))); L.add(2, C + N_ * 1.1, lift(np.arange(len(r)) * 5., 1.1), sd, nr)
                e = np.cumsum(rng.exponential(2.4, int(L_ / 2.4) + 3)); e = e[e < L_]; x, z, nx, nz = pick(e); g_ = noise(x, z, 31, 105) + .5 * noise(x, z, 8, 106); ok = g_ > (.56 if t not in (GRASS, STUBBLE) else .30); j = rng.normal(-.5, .5, len(e)); brush.append(np.column_stack([x + nx * j, z + nz * j, rng.uniform(.16, .52, len(e))])[ok])
    # lanes between walls: high on the uphill side, broken, missing for stretches
    for g in hr:
        c0 = shapely.get_coordinates(g)
        if len(c0) < 2 or np.hypot(*c0[0]) > 5200: continue
        c, ln = resample(c0, 5.)
        if ln < 25: continue
        d, n = side(c); c = c + n * (.4 * noise(c[:, 0], c[:, 1], 21, 107))[:, None]
        for sg in (-1, 1):
            e = c + n * sg * 2.7; keep = noise(e[:, 0], e[:, 1], 70, 108 + sg) > .02; hw = 1.45 + .55 * noise(e[:, 0], e[:, 1], 90, 110) + .16 * noise(e[:, 0], e[:, 1], 8, 111); hw = np.where(noise(e[:, 0], e[:, 1], 9, 112) > .62, hw * .4, hw)
            for r in np.split(np.arange(len(c)), np.flatnonzero(np.diff(keep.astype(int)) != 0) + 1):
                if len(r) > 2 and keep[r[0]]: L.add(1, e[r][::sg], hw[r][::sg], int(rng.integers(256)))
            t = np.cumsum(rng.exponential(2.0, int(ln / 2.) + 3)); t = t[t < ln]; S_ = np.linspace(0, ln, len(c)); x, z = (np.interp(t, S_, e[:, i] + n[:, i] * sg * .9) for i in (0, 1)); ok = noise(x, z, 40, 113) + .5 * noise(x, z, 9, 114) > .16; brush.append(np.column_stack([x, z, rng.uniform(.2, .62, len(t))])[ok])
    # yards of the farms near the town: a low wall round part of them
    for p in houses:
        o = p['g'].centroid
        if p['kind'] != 'farm' or p['src'] not in ('hill', 'podere') or np.hypot(o.x, o.y) > 3600 or rng.random() < .35: continue
        c, ln = resample(shapely.get_coordinates(p['g'].convex_hull.buffer(rng.uniform(7, 11), join_style=2).exterior), 4.); t0 = rng.uniform(0, .5); r = np.arange(int(len(c) * t0), int(len(c) * min(1, t0 + rng.uniform(.4, .75))))
        if len(r) > 3: L.add(1, c[r], 1.25 + .2 * noise(c[r][:, 0], c[r][:, 1], 9, 117), int(rng.integers(256)))
    if D.get('orti'):
        from orti import plant
        plant(L, D, D['orti'], put, brush, noise, SPEC, rng, resample, side)
    # hedges on field borders, thick in places and gone in others; a tree left standing now and then
    edge = edge[w]; i, j = np.nonzero((edge < 2.6) & (np.hypot(X, Z) < 5200) & ~inside(X, Z) & (a != LITTER) & (a != EARTH)); x, z = X[i, j] + rng.uniform(-2, 2, len(i)), Z[i, j] + rng.uniform(-2, 2, len(i)); g_ = noise(x, z, 85, 115) + .45 * noise(x, z, 14, 116); nr = np.hypot(x, z) < 2900; ok = (g_ > np.where(nr, .02, .30)) & (rng.random(len(x)) < .62); brush.append(np.column_stack([x, z, rng.uniform(.25, .72, len(x))])[ok]); t = ok & (rng.random(len(x)) < np.where(nr, .10, .045)); put(x[t], z[t], rng.choice([OK, OK, FG, HO], t.sum()), rng.uniform(.45, .95, t.sum()))
    O = np.vstack(olive); put(O[:, 0], O[:, 1], OL, O[:, 2], None, O[:, 3]); B = np.vstack(brush); put(B[:, 0], B[:, 1], SH, B[:, 2])
    # cypress avenues from villa, convent and hill church to the lane that serves it
    TR = shapely.STRtree(hr); nav = 0
    for p in houses:
        c = p['g'].centroid; r = math.hypot(c.x, c.y)
        if r < 1250 or r > 6500 or p['g'].area < 130 or p['kind'] not in ('villa', 'convent', 'church') or rng.random() > (.62 if p['kind'] == 'villa' else .85): continue
        i = TR.query_nearest(c, max_distance=170)
        if not len(i): continue
        q = np.array(shapely.shortest_line(c, hr[int(i[0])]).coords); v = q[1] - q[0]; ln = np.hypot(*v)
        if ln < 22: continue
        v /= ln; r0 = math.sqrt(p['g'].area) * .6 + 3; t = np.cumsum(np.r_[r0, rng.normal(5.2, .7, int(ln / 5) + 1)]); t = t[t < ln - 2]; bow = 3 * np.sin(t / ln * np.pi) * rng.normal(); nav += 1
        for sg in ((-1, 1) if rng.random() < .55 else (1,)): ok = rng.random(len(t)) < .9; j = rng.normal(0, .3, (2, len(t))); put((q[0, 0] + v[0] * t - v[1] * (bow + sg * 2.8) + j[0])[ok], (q[0, 1] + v[1] * t + v[0] * (bow + sg * 2.8) + j[1])[ok], CY, (rng.uniform(.62, .95) * np.exp(rng.normal(0, .13, len(t))))[ok])
    z_ = gzip.compress(struct.pack('<I', len(L.b)) + b''.join(L.b), 9, mtime=0); open(out + '/lines.bin', 'wb').write(z_); print('terrace walls %d, %.0f km; lane walls %d, %.0f km; vine strips %d, %.0f km; olives on terraces %d; brush %d; avenues %d; bytes %d' % (L.n[0], L.m[0] / 1e3, L.n[1], L.m[1] / 1e3, L.n[2], L.m[2] / 1e3, len(O), len(B), nav, len(z_)), flush=True)
    full = np.zeros(A['class_mid'][0].shape, bool); full[w] = ter; return full
