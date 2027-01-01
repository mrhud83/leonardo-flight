"""The edge of the Arno inside the walls: river walls that lean, bulge, are patched and broken, buttresses, drains with their stains, stairs, slipways, mooring rings; battered feet, posts and hanging closets of the
houses that stand in the water; stones, drift wood, flood wrack, reeds and stakes on the open shores. All shapes are invented; which stretch has what: shore.py. Out: data/<city>/terrain/quay.bin + quay.json
    python3 tools/geo/banks.py florence"""
import sys, os, json, gzip, math, pickle
import numpy as np, shapely
from shapely.geometry import Point, box
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shore import Shore, GATES, BRIDGES
from buildings import Terrain, WORK, ROOT
from terrain import noise, River

rng = np.random.default_rng(1505); CELL = 192.; G = {}
FACE = 'stone_pietraforte'          # walls; trim_pietraforte has no joints and is for single blocks
RUB, PIE, BRI, WOOD, FLAG, IRON, REED, TERRA, DARK = 'stone_rubble', 'trim_pietraforte', 'brick_medieval', 'wood_grey', 'paving_flag', 'iron', 'grass', 'terracotta', 'interior'


def gate_clear(x, z): return not any(a[0] < x < a[2] and a[1] < z < a[3] for a, _ in GATES)


def emit(mat, P, N, U, C, F):
    P = np.asarray(P, float); F = np.asarray(F, int)
    if not len(F): return
    c = P[F].mean(1); cell = np.floor(c[:, [0, 2]] / CELL).astype(int)
    for k in np.unique(cell, axis=0):
        f = F[(cell == k).all(1)]; u, inv = np.unique(f, return_inverse=True); g = G.setdefault((int(k[0]), int(k[1]), mat), dict(P=[], N=[], U=[], C=[], F=[], n=0)); g['P'].append(P[u]); g['N'].append(np.asarray(N)[u]); g['U'].append(np.asarray(U)[u]); g['C'].append(np.asarray(C)[u]); g['F'].append(inv.reshape(-1, 3) + g['n']); g['n'] += len(u)


def grid(mat, P, U, C, flip=False, keep=None):
    """P [rows, cols, 3]"""
    r, c = P.shape[:2]; a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); N = np.cross(a, b); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); i = np.arange(r * c).reshape(r, c); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)
    if keep is not None: q = q[keep]
    q = q.reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    if flip: N = -N; F = F[:, ::-1]
    emit(mat, P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), C.reshape(-1, 4), F)


def block(mat, c, ax, half, col=(1, 1, 1), rough=.04, uv0=None, taper=1., tilt=None):
    """a hewn block or beam: corners out of true, long faces split and uneven. c centre, ax horizontal axis (unit x, z), half sizes along ax, up, across"""
    X = np.array([ax[0], 0, ax[1]]); Z = np.array([-ax[1], 0, ax[0]]); Y = np.array([0, 1., 0]); 
    if tilt is not None: Y = Y + X * tilt[0] + Z * tilt[1]; Y /= np.linalg.norm(Y)
    j = rng.normal(0, rough, (3, 2, 2, 3)) * np.minimum(np.array(half), .5); uv0 = rng.uniform(0, 9, 2) if uv0 is None else uv0; P = np.zeros((3, 2, 2, 3))
    for a, x in enumerate((-1, 0, 1)):
        for b, y in enumerate((-1, 1)):
            for d, z in enumerate((-1, 1)): s = taper if y > 0 else 1; P[a, b, d] = np.array(c) + X * half[0] * x * s + Y * half[1] * y + Z * half[2] * z * s + j[a, b, d]
    V, N, U, F = [], [], [], []
    def quad(q, su, sv):
        n = np.cross(q[1] - q[0], q[3] - q[0]); n /= max(np.linalg.norm(n), 1e-9); k = len(V); V.extend(q); N.extend([n] * 4); U.extend([uv0, uv0 + [su, 0], uv0 + [su, sv], uv0 + [0, sv]]); F.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    for a in (0, 1):
        quad([P[a, 0, 1], P[a + 1, 0, 1], P[a + 1, 1, 1], P[a, 1, 1]], half[0], half[1] * 2); quad([P[a + 1, 0, 0], P[a, 0, 0], P[a, 1, 0], P[a + 1, 1, 0]], half[0], half[1] * 2)
        quad([P[a, 1, 1], P[a + 1, 1, 1], P[a + 1, 1, 0], P[a, 1, 0]], half[0], half[2] * 2)
    quad([P[2, 0, 1], P[2, 0, 0], P[2, 1, 0], P[2, 1, 1]], half[2] * 2, half[1] * 2); quad([P[0, 0, 0], P[0, 0, 1], P[0, 1, 1], P[0, 1, 0]], half[2] * 2, half[1] * 2)
    t = rng.uniform(.82, 1.12); C = np.tile([col[0] * t, col[1] * t, col[2] * t, 1.], (len(V), 1)); emit(mat, V, N, U, C, F)


def tube(mat, pts, rad, seg=7, col=(1, 1, 1), knots=.12):
    pts = np.asarray(pts, float); n = len(pts); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; r = np.broadcast_to(rad, n) * rng.uniform(1 - knots, 1 + knots, n); a = np.cross(d, [0, 1, .01]); a /= np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]; b = np.cross(d, a); t = np.arange(seg + 1) / seg * 2 * np.pi; oval = 1 + knots * np.sin(t * 2 + rng.uniform(0, 6)) 
    N = a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]; P = pts[:, None] + N * (r[:, None] * oval[None])[..., None]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); U = np.stack(np.broadcast_arrays(t[None] * np.mean(r), s[:, None]), -1); tone = rng.uniform(.75, 1.2); C = np.tile([col[0] * tone, col[1] * tone, col[2] * tone, 1.], (n, seg + 1, 1))
    i = np.arange(n * (seg + 1)).reshape(n, seg + 1); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); V = P.reshape(-1, 3); f = F[0]; e = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); F = F if e @ N.reshape(-1, 3)[f[0]] > 0 else F[:, ::-1]; emit(mat, V, N.reshape(-1, 3), U.reshape(-1, 2), C.reshape(-1, 4), F)
    for e_, k in ((0, -1), (n - 1, 1)): V = np.vstack([pts[e_], P[e_, :-1]]); Q = np.array([(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]); nn = d[e_] * k; e = np.cross(V[Q[0, 1]] - V[0], V[Q[0, 2]] - V[0]); emit(mat, V, np.tile(nn, (len(V), 1)), V[:, [0, 2]], np.tile([.8, .8, .8, 1.], (len(V), 1)), Q if e @ nn > 0 else Q[:, ::-1])


ICO = None
def stone(c, r, mat=RUB, col=(1, 1, 1), flat=.62):
    """river cobble or fallen block: a sphere of 42 points pressed out of shape"""
    global ICO
    if ICO is None:
        g = (1 + 5 ** .5) / 2; v = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float); v /= np.linalg.norm(v[0]); f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; v = list(v); M = {}
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in M: w = v[a] + v[b]; v.append(w / np.linalg.norm(w)); M[k] = len(v) - 1
            return M[k]
        F = []; [F.extend([(a, m(a, b), m(a, d)), (b, m(b, d), m(a, b)), (d, m(a, d), m(b, d)), (m(a, b), m(b, d), m(a, d))]) for a, b, d in f]; ICO = (np.array(v), np.array(F))
    v, F = ICO; a = rng.uniform(0, 6.28); s = np.array([rng.uniform(.75, 1.35), flat * rng.uniform(.7, 1.3), rng.uniform(.7, 1.2)]); w = v.copy()
    for _ in range(4): d = rng.normal(size=3); d /= np.linalg.norm(d); h = rng.uniform(.55, .9); p = w @ d; w = w - np.maximum(p - h, 0)[:, None] * d                       # flat broken faces
    w = w * (1 + rng.normal(0, .045, len(w)))[:, None] * s * r; w = np.column_stack([w[:, 0] * math.cos(a) - w[:, 2] * math.sin(a), w[:, 1], w[:, 0] * math.sin(a) + w[:, 2] * math.cos(a)]); N = np.zeros_like(w); n = np.cross(w[F[:, 1]] - w[F[:, 0]], w[F[:, 2]] - w[F[:, 0]]); [np.add.at(N, F[:, i], n) for i in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; t = rng.uniform(.7, 1.25)
    emit(mat, w + c, N, np.column_stack([w[:, 0] + w[:, 1] * .6, w[:, 2] + w[:, 1] * .4]) + rng.uniform(0, 9, 2), np.tile([col[0] * t, col[1] * t, col[2] * t, 1.], (len(w), 1)), F)


def wet(y, lev, n):
    """dark and green from the water up to the line the spring floods reach; pale dust above"""
    h = y - lev - .35 * n; k = np.clip((h - .15) / .7, 0, 1); f = np.clip((h - .9) / 1.6, 0, 1); base = np.stack([.72 + .14 * k + .14 * f, .74 + .13 * k + .13 * f, .70 + .15 * k + .15 * f], -1); return base


def wall(run, a, b, T, lev, river):
    """one piece of river wall, points a..b of the run: its own height, lean, stone and damage"""
    st = 2; i = np.unique(np.r_[np.arange(a, b, st), b]); c, n, s = run['c'][i], run['n'][i], run['s'][i]; m = len(i); L = lev[i]
    if m < 3: return
    d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; top = T(*(c + n * 5).T); r = rng.random(); mat = RUB if r < .55 else FACE if r < .86 else BRI; low = run['kind'][i] == 1
    H = np.where(low, L + 1.0 + 1.1 * (noise(s, s * 0, 9, 71) * .5 + .5) * (noise(s, s * 0, 31, 72) > -.35), top + rng.uniform(.55, 1.0) + .05 * noise(s, s * 0, 6, 73))                             # with a parapet towards the street
    br = np.clip(noise(s, s * 0 + 5, 17, 74) - .52, 0, 1) * 3.2; H = np.where(low, H, H - np.minimum(br, .95 + .3 * noise(s, s * 0, 3, 75)))                                      # the parapet has gaps where it fell
    step = rng.uniform(-.45, .35); lean = rng.uniform(.05, .17); rows = 15; v = np.linspace(0, 1, rows); y = (L - 1.5)[None] + v[:, None] * (H - L + 1.5)[None]; S = np.broadcast_to(s, y.shape); belly = .15 * noise(S, y * 1.3, 7.5, 76) + .05 * noise(S, y * 1.5, 2.4, 77); off = step - lean * (y - H[None]) * -1 - belly * np.sin(np.clip(v[:, None], 0, 1) * np.pi) ** .5
    P = np.stack([c[None, :, 0] + n[None, :, 0] * off, y, c[None, :, 1] + n[None, :, 1] * off], -1); k = noise(S, y, 2.8, 78); C = np.concatenate([wet(y, L[None], k), np.ones(y.shape + (1,))], -1); C[..., :3] *= (1 + .16 * noise(S, y, 11, 79))[..., None]
    drains = [q for q in np.arange(s[0] + rng.uniform(4, 16), s[-1] - 2, rng.uniform(13, 30)) if gate_clear(np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1]))] if not low.all() else []
    for q in drains: yd = float(np.interp(q, s, L)) + rng.uniform(1.1, 2.4); st_ = np.exp(-((S - q) / (.35 + .22 * np.maximum(yd - y, 0))) ** 2) * (y < yd + .1); C[..., :3] *= (1 - .55 * st_)[..., None]; C[..., 0] *= 1 - .08 * st_                                     # what runs out stains the wall
    U = np.stack([S, y], -1); face = np.array([0., 0]); grid(mat, P, U, C, flip=not outward(P, n)); 
    # patch of another stone, set a little proud
    for _ in range(rng.integers(0, 3)):
        j0 = rng.integers(0, max(1, m - 5)); j1 = min(m, j0 + rng.integers(3, 8)); r0 = rng.integers(2, 9); r1 = min(rows, r0 + rng.integers(4, 8)); M2 = [x for x in (RUB, BRI, FACE) if x != mat][rng.integers(2)]; Q = P[r0:r1, j0:j1].copy(); e = np.minimum.reduce([np.arange(r1 - r0)[:, None] + 0. * Q[..., 0], np.arange(r1 - r0)[::-1][:, None] + 0. * Q[..., 0], np.arange(j1 - j0)[None] + 0. * Q[..., 0], np.arange(j1 - j0)[::-1][None] + 0. * Q[..., 0]]); w_ = np.where(e > 0, .045, -.06 + .05 * rng.random(e.shape)); Q[..., 0] -= n[None, j0:j1, 0] * w_; Q[..., 2] -= n[None, j0:j1, 1] * w_; grid(M2, Q, U[r0:r1, j0:j1] + 3.3, C[r0:r1, j0:j1] * [1.05, 1, .95, 1], flip=not outward(P, n))
    # top and back of the parapet
    th = rng.uniform(.38, .6); g = np.maximum(T(*(c + n * (th + .3)).T), L + .4); T_ = P[-1]; back = T_ + np.column_stack([n[:, 0] * th, .03 * noise(s, s * 0, 2, 80), n[:, 1] * th]); foot = back.copy(); foot[:, 1] = np.minimum(g - .3, back[:, 1] - .05); Pt = np.stack([T_, back]); Ct = np.ones(Pt.shape[:2] + (4,)); grid(mat, Pt, np.stack([np.stack([s, s * 0], -1), np.stack([s, s * 0 + th], -1)]), Ct, flip=upflip(Pt)); Pb = np.stack([foot, back]); grid(mat, Pb, np.stack([np.stack([s, foot[:, 1]], -1), np.stack([s, back[:, 1]], -1)]), np.ones(Pb.shape[:2] + (4,)), flip=outward(Pb, n))
    ax = lambda j: (d[j, 0], d[j, 1]); yaw = lambda j: (n[j, 0], n[j, 1])
    for q in drains:
        j = int(np.argmin(abs(s - q))); yd = float(L[j]) + rng.uniform(1.1, 2.4); o = float(np.interp(yd, y[:, j], off[:, j])); p = c[j] + n[j] * (o - .02); w_ = rng.uniform(.2, .34)
        if yd > H[j] - 1.2: continue
        block(DARK, (p[0], yd, p[1]), ax(j), (w_, w_ * .8, .05), rough=.02); block(PIE, (p[0] - n[j, 0] * .06, yd + w_ * .8 + .12, p[1] - n[j, 1] * .06), ax(j), (w_ + .22, .12, .12), rough=.09); [block(PIE, (p[0] + d[j, 0] * (w_ + .12) * k - n[j, 0] * .04, yd, p[1] + d[j, 1] * (w_ + .12) * k - n[j, 1] * .04), ax(j), (.12, w_ * .8, .1), rough=.1) for k in (-1, 1)]; block(PIE, (p[0] - n[j, 0] * .22, yd - w_ * .8 - .09, p[1] - n[j, 1] * .22), ax(j), (w_ + .1, .08, .3), rough=.08, tilt=(0, 0))
    if not low.any() and s[-1] - s[0] > 14 and rng.random() < .42:                                                            # buttresses in a group, no two alike
        for q in s[0] + 3 + np.cumsum(rng.uniform(3.2, 7.5, rng.integers(2, 5))):
            if q > s[-1] - 1.5: break
            j = int(np.argmin(abs(s - q)))
            if not gate_clear(*c[j]): continue
            h0, h1 = L[j] - 1.4, L[j] + (H[j] - L[j]) * rng.uniform(.45, .82); dp = rng.uniform(.6, 1.25); w_ = rng.uniform(.5, .95); k = np.linspace(0, 1, 6); yb = h0 + (h1 - h0) * k; o = np.array([np.interp(a_, y[:, j], off[:, j]) for a_ in yb]); fr = c[j] + n[j] * (o - dp * (1 - k * .86))[:, None]; bk = c[j] + n[j] * (o + .2)[:, None]; t_ = d[j] * w_; jit = lambda: rng.normal(0, .035, (6, 3)); A = np.column_stack([bk[:, 0] - t_[0], yb, bk[:, 1] - t_[1]]); B = np.column_stack([fr[:, 0] - t_[0], yb, fr[:, 1] - t_[1]]) + jit(); D_ = np.column_stack([fr[:, 0] + t_[0], yb, fr[:, 1] + t_[1]]) + jit(); E_ = np.column_stack([bk[:, 0] + t_[0], yb, bk[:, 1] + t_[1]]); Y = np.stack([yb, yb], 1); cc = np.concatenate([wet(Y, L[j], 0), np.ones(Y.shape + (1,))], -1)
            for P0, P1, u0, u1, nn in ((A, B, 0, dp, -d[j]), (B, D_, dp, dp + w_ * 2, -n[j]), (D_, E_, dp + w_ * 2, dp * 2 + w_ * 2, d[j])): Q = np.stack([P0, P1], 1); grid(mat if rng.random() < .7 else FACE, Q, np.stack([np.column_stack([yb * 0 + u0 + q, yb]), np.column_stack([yb * 0 + u1 + q, yb])], 1), cc, flip=not faces(Q, nn))
    for q in np.arange(s[0] + rng.uniform(3, 12), s[-1], rng.uniform(9, 24)):                                                 # mooring rings
        j = int(np.argmin(abs(s - q))); yr = L[j] + rng.uniform(.9, 1.7)
        if yr > H[j] - .5 or not gate_clear(*c[j]): continue
        o = float(np.interp(yr, y[:, j], off[:, j])); p = c[j] + n[j] * (o - .07); t = np.linspace(0, 2 * np.pi, 11); tube(IRON, np.column_stack([p[0] + d[j, 0] * .13 * np.cos(t), yr - .13 + .13 * np.sin(t), p[1] + d[j, 1] * .13 * np.cos(t)]), .014, 5, knots=.05)
    return


def faces(Q, n): v = np.cross(Q[0, 1] - Q[0, 0], Q[1, 0] - Q[0, 0]); return v[0] * n[0] + v[2] * n[1] > 0
def outward(P, n): j = P.shape[1] // 2; v = np.cross(P[0, min(j + 1, P.shape[1] - 1)] - P[0, j], P[-1, j] - P[0, j]); return v[0] * n[min(j, len(n) - 1), 0] + v[2] * n[min(j, len(n) - 1), 1] < 0
def upflip(P): v = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]); return v[1] < 0


def stairs(run, j, T, lev, along=1):
    """worn steps that go down beside the wall to a landing in the water"""
    c, n = run['c'][j], run['n'][j]; d = np.array([-n[1], n[0]]) * along; L = lev[j]; top = float(T(*(c + n * 4))[0]); k = max(5, int((top - L + .35) / .19)); w = rng.uniform(.8, 1.25)
    for i in range(k): y = L - .35 + i * .19; p = c + d * (i * .31) - n * (w * .5 + .1); h = (y - (L - 1.6)) / 2; block(PIE, (p[0], y - h + rng.normal(0, .012), p[1]), d, (.17, h, w / 2), tuple(wet(np.array(y), L, 0) * 1.1), rough=.05, tilt=(rng.normal(0, .012), rng.normal(0, .02)))
    p = c - d * 1.1 - n * (w * .5 + .1); block(PIE, (p[0], L - .72, p[1]), d, (1.2, .55, w / 2 + .15), (.5, .54, .44), rough=.05)


def slip(run, j, T, lev):
    """paved slipway through a gap in the wall"""
    c, n = run['c'][j], run['n'][j]; d = np.array([-n[1], n[0]]); L = lev[j]; w = rng.uniform(2.2, 3.6); far = rng.uniform(9, 13); top = float(T(*(c + n * far))[0]); u = np.linspace(-5, far, 26); v = np.linspace(-w, w, 9); UU, VV = np.meshgrid(u, v); y = np.interp(UU, (-5, 0, far), (L - 1.1, L + .1, top + .06)) + .05 * noise(UU + c[0], VV + c[1], 1.7, 81) + .07 * np.abs(VV / w) ** 2 - .05
    P = np.stack([c[0] + n[0] * UU + d[0] * VV, y, c[1] + n[1] * UU + d[1] * VV], -1); C = np.concatenate([np.minimum(wet(y, L, 0) * 1.15, 1.1), np.ones(y.shape + (1,))], -1); grid(FLAG, P, np.stack([UU, VV], -1), C, flip=upflip(P))


def feet(p, run_at, T, lev_at):
    """battered stone foot of a house in the river, posts and a closet on struts"""
    q = np.asarray(p['g'].exterior.coords)[:-1]; m = len(q); area = sum(q[i][0] * q[(i + 1) % m][1] - q[(i + 1) % m][0] * q[i][1] for i in range(m)); base = p.get('base', 0)
    for i in range(m):
        a, b = q[i], q[(i + 1) % m]; L_ = np.hypot(*(b - a)); mid = (a + b) / 2
        if L_ < 1.2: continue
        d = (b - a) / L_; o = np.array([d[1], -d[0]]) * (1 if area > 0 else -1); lev = lev_at(mid)
        if not river_has(mid + o * .8): continue
        hgt = rng.uniform(1.5, 3.0); out = rng.uniform(.25, .85); n = max(3, int(L_ / .9)); u = np.linspace(-.05, L_ + .05, n); v = np.linspace(0, 1, 7); y = lev - 1.6 + v * (hgt + 1.6); U, Y = np.meshgrid(u, y); of = out * (1 - np.clip((Y - lev + 1.6) / (hgt + 1.6), 0, 1)) ** 1.15 + .09 + .06 * noise(U + a[0], Y + a[1], 1.9, 82); P = np.stack([a[0] + d[0] * U + o[0] * of, Y + .05 * noise(U + a[0], Y, 2.2, 83) * (v[:, None] > .9), a[1] + d[1] * U + o[1] * of], -1); C = np.concatenate([wet(Y, lev, noise(U + a[0], Y, 1.6, 84)), np.ones(Y.shape + (1,))], -1); mat = RUB if rng.random() < .6 else FACE; grid(mat, P, np.stack([U, Y], -1), C, flip=not faces(P, o)); cap = np.stack([P[-1], P[-1] - np.array([o[0], 0, o[1]]) * .35 + [0, .07, 0]]); grid(mat, cap, np.stack([np.column_stack([u, u * 0]), np.column_stack([u, u * 0 + .35])]), np.ones((2, n, 4)) * [.8, .8, .74, 1], flip=upflip(cap))
        for x in np.cumsum(rng.uniform(.9, 2.8, 5)) if rng.random() < .34 else []:
            if x < L_: r = rng.uniform(.08, .15); pt = a + d * x + o * (out + rng.uniform(.4, 1.5)); lean = rng.normal(0, .05, 2); h = rng.uniform(.6, 2.2); tube(WOOD, [(pt[0], lev - 1.5, pt[1]), (pt[0] + lean[0] * 2, lev + h * .4, pt[1] + lean[1] * 2), (pt[0] + lean[0] * 3, lev + h, pt[1] + lean[1] * 3)], r, 8, (.75, .74, .66))
        if L_ > 3 and rng.random() < .22:                                                                                      # closet or oven hung out over the water
            w, dp, hh = rng.uniform(.6, 1.05), rng.uniform(.45, .8), rng.uniform(1.05, 1.5); x = rng.uniform(w + .2, L_ - w - .2); y0 = lev + rng.uniform(4.2, 8.5); c = a + d * x + o * dp; pl = ['wall_plaster_grey', 'wall_plaster_ochre', BRI, 'wood_dark', 'wall_plaster_cream'][rng.integers(5)]; block(pl, (c[0], y0 + hh, c[1]), d, (w, hh, dp), rough=.03); block('wood_dark', (c[0], y0 - .06, c[1]), d, (w + .06, .07, dp + .05), rough=.03)
            for k in (-1, 1): e = a + d * (x + k * w * .8); f = e + o * dp * 1.7; tube('wood_dark', [(e[0], y0 - 1.15, e[1]), (f[0], y0 - .1, f[1])], .07, 6)
            r0 = c + o * .12; block(TERRA, (r0[0], y0 + hh * 2 + .1, r0[1]), d, (w + .16, .06, dp + .2), (.95, .9, .85), rough=.05, tilt=(0, 0)); block(DARK, (c[0] + o[0] * dp, y0 + hh * 1.25, c[1] + o[1] * dp), d, (.16, .22, .03), rough=.02)


def jetty(p):
    """joists, boards and struts under a room carried out over the water. outline: outer a, outer b, inner b, inner a"""
    q = shapely.get_coordinates(p['g'].exterior)[:-1]; e = [(q[i], q[(i + 1) % len(q)]) for i in range(len(q))]; long_ = sorted(e, key=lambda s: -np.hypot(*(s[1] - s[0])))[:2]; out = max(long_, key=lambda s: RIVER.boundary.distance(Point(*((s[0] + s[1]) / 2)))); inn = min(long_, key=lambda s: RIVER.boundary.distance(Point(*((s[0] + s[1]) / 2)))); a, b = out; L = np.hypot(*(b - a)); d = (b - a) / L; m = (a + b) / 2 - (inn[0] + inn[1]) / 2; dp = abs(m @ np.array([d[1], -d[0]])); o = np.array([d[1], -d[0]]); o = o if m @ o > 0 else -o; y = p['y0'] - .74; c = (a + b) / 2 - o * dp / 2; stone_ = rng.random() < .3
    block('wood_dark', (c[0], y, c[1]), d, (L / 2 + .03, .04, dp / 2 + .03), (1.2, 1.1, 1.), rough=.02); x = rng.uniform(.1, .25)
    while x < L: k = a + d * x - o * dp / 2; block('wood_dark', (k[0], y - .13, k[1]), o, (dp / 2 + .13, .09, .065), (1.3, 1.2, 1.1), rough=.05); x += rng.uniform(.5, .75)
    x = rng.uniform(.15, .4)
    while x < L - .05:
        k = a + d * x; w = k - o * (dp + .02); f = k - o * .12
        if stone_: [block(PIE, (w[0] + o[0] * dp * h / 2, y - .33 - (1 - h) * .5, w[1] + o[1] * dp * h / 2), o, (dp * h / 2, .13, .13), rough=.07) for h in (.4, .7, .95)]
        else: tube('wood_dark', [(w[0], y - rng.uniform(1.2, 1.9), w[1]), ((w[0] + f[0]) / 2 + rng.normal(0, .02), y - .85, (w[1] + f[1]) / 2), (f[0], y - .2, f[1])], rng.uniform(.065, .1), 6, (1.3, 1.2, 1.1))
        x += rng.uniform(1.1, 2.1)


def river_has(p): return RIVER.contains(Point(*p))


def main(city):
    global RIVER
    W = pickle.load(open(f'{WORK}/{city}_river.pkl', 'rb')); RIVER = W['river']; shapely.prepare(RIVER); D = pickle.load(open(f'{WORK}/{city}_plan.pkl', 'rb')); T = Terrain(city); R = River(city); S = Shore(W['river'], W['line']); houses = shapely.STRtree([p['g'] for p in D['plots']]); lev_at = lambda p: float(R.level(np.array([p[0]]), np.array([p[1]]))[0][0])
    gate = lambda x, z, m=0: any(np.hypot(x - a, z - b) < r + m for (a, b), r in BRIDGES); walls = 0
    for run in S.runs:
        lev = R.level(run['c'][:, 0], run['c'][:, 1])[0]; k = run['kind'].copy(); 
        for i, (x, z) in enumerate(run['c']):
            if gate(x, z): k[i] = -1
        for t in (1, 2):
            idx = np.flatnonzero(k == t)
            for seg in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
                if len(seg) < 6: continue
                a = seg[0]
                while a < seg[-1] - 3:
                    b = min(seg[-1], a + int(rng.uniform(16, 52))); b = seg[-1] if seg[-1] - b < 8 else b; r = rng.random()
                    if t == 1 and r < .22: a = b; continue                                                          # nothing left of the low wall here
                    gap = 0
                    ends = [run['c'][q] for q in range(a, b + 1)]; free = all(gate_clear(*q) for q in ends)
                    if free and b - a > 24 and rng.random() < .24: gap = 1; m = a + (b - a) // 2; wall(run, a, m - 4, T, lev, RIVER); wall(run, m + 4, b, T, lev, RIVER); slip(run, m, T, lev)
                    else: wall(run, a, b, T, lev, RIVER)
                    walls += 1
                    if free and not gap and t == 2 and b - a > 18 and rng.random() < .4: stairs(run, a + int((b - a) * rng.uniform(.3, .6)), T, lev, rng.choice((-1, 1)))
                    a = b
        # fallen stones, cobbles, drift wood, wrack, reeds, stakes
        n = len(k); op = np.flatnonzero((k == 0) | (k == 1)); c, nn = run['c'], run['n']; clump = noise(run['s'], run['s'] * 0 + 9, 26, 85); put = lambda i, o: c[i] + nn[i] * o + rng.normal(0, .5, 2)
        def ground(p): return float(T(p[0], p[1])[0])
        for i in op:
            for _ in range(rng.poisson(max(0, 1.6 * clump[i] + .5) + (1.2 if k[i] == 1 else 0))):
                p = put(i, rng.normal(1.2, 2.6)); r = min(.75, .10 * math.exp(rng.normal(0, .75))) * (1.5 if k[i] == 1 else 1); y = ground(p); w_ = wet(np.array(y + r * .3), lev[i], 0) * 1.15; stone((p[0], y + r * .18, p[1]), r, RUB if rng.random() < .8 else PIE, tuple(w_))
            if rng.random() < .030: p = put(i, rng.uniform(1.5, 6)); L = rng.uniform(1.2, 5.5); a = math.atan2(-nn[i][0], nn[i][1]) + rng.normal(0, .5); q = np.linspace(-.5, .5, 7); X = p[0] + math.cos(a) * q * L + .10 * np.sin(q * 7 + i); Z = p[1] + math.sin(a) * q * L + .12 * np.cos(q * 5 + i); r = rng.uniform(.06, .19); tube(WOOD, np.column_stack([X, T(X, Z) + r * .6, Z]), r * np.linspace(1.15, .55, 7), 8, (1.05, 1.02, .95)); [tube(WOOD, [(X[m], float(T(X[m], Z[m])[0]) + r, Z[m]), (X[m] + rng.normal(0, .4), float(T(X[m], Z[m])[0]) + r + rng.uniform(.2, .7), Z[m] + rng.normal(0, .4))], r * .4, 5, (1.05, 1, .95)) for m in rng.integers(1, 6, rng.integers(0, 4))]
            if clump[i] > .05 and rng.random() < .5:                                                                 # reeds and rushes at the water's edge
                for _ in range(rng.integers(1, 4)): p = put(i, rng.normal(-.2, .8)); y = ground(p); reed(p, y, lev[i]) if -.55 < y - lev[i] < .5 else None
            for _ in range(rng.poisson(1.1)): p = put(i, 4.2 + 1.6 * math.sin(run['s'][i] / 13.) + rng.normal(0, .5)); y = ground(p); a = math.atan2(-nn[i][0], nn[i][1]) + rng.normal(0, .8); L = rng.uniform(.25, 1.1); tube(WOOD, [(p[0] - math.cos(a) * L / 2, y + .02, p[1] - math.sin(a) * L / 2), (p[0], y + rng.uniform(.03, .10), p[1]), (p[0] + math.cos(a) * L / 2, y + .02, p[1] + math.sin(a) * L / 2)], rng.uniform(.008, .028), 4, (.85, .78, .66))
        for i in rng.choice(op, min(len(op), 26), replace=False):                                                     # rows of stakes for boats and nets
            m = rng.integers(3, 12); u = nn[i] * -1 if rng.random() < .5 else np.array([-nn[i][1], nn[i][0]]); u = u + rng.normal(0, .25, 2); p = c[i] - nn[i] * rng.uniform(.5, 4)
            for j in range(m):
                p = p + u * rng.uniform(.7, 1.7)
                if rng.random() < .16 or not gate_clear(*p) or not RIVER.buffer(3).contains(Point(*p)): continue
                h = rng.uniform(.35, 1.4); l_ = rng.normal(0, .07, 2); tube(WOOD, [(p[0], lev[i] - 1.6, p[1]), (p[0] + l_[0], lev[i] + h * .5, p[1] + l_[1]), (p[0] + l_[0] * 2, lev[i] + h, p[1] + l_[1] * 2)], rng.uniform(.04, .085), 6, (.7, .7, .62))
    nf = 0
    for p in D['plots']:
        if p.get('jet'): jetty(p); continue
        if (p.get('river') or RIVER.intersects(p['g'].buffer(.6))) and p['g'].area < 900: feet(p, None, T, lev_at); nf += 1
    # the shore between two river houses where no house reaches the water: a plain wall, else bare earth would show (after everything else, so that nothing above changes its numbers)
    FEET = shapely.STRtree([p['g'] for p in D['plots'] if not p.get('jet')]); closed = 0
    for run in S.runs:
        lev = R.level(run['c'][:, 0], run['c'][:, 1])[0]; idx = np.array([i for i in np.flatnonzero(run['kind'] == 3) if not gate(*run['c'][i]) and not len(FEET.query(Point(*(run['c'][i] + run['n'][i] * .6)), 'dwithin', .9))])
        for seg in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1) if len(idx) else []:
            a, b = max(seg[0] - 2, 0), min(seg[-1] + 2, len(run['c']) - 1)
            if b - a >= 4 and len(seg) >= 2: wall(run, a, b, T, lev, RIVER); closed += 1
    print('gaps between river houses walled', closed)
    # ---- write
    meta = []; blob = []; at = 0
    for (i, j, mat), g in sorted(G.items()):
        P = np.vstack(g['P']); N = np.vstack(g['N']); U = np.vstack(g['U']); C = np.clip(np.vstack(g['C']) * [118, 118, 118, 255], 0, 255); F = np.vstack(g['F']); o = np.array([(i + .5) * CELL, 42., (j + .5) * CELL]); part = [(P - o).astype('<f4').tobytes(), U.astype('<f4').tobytes(), np.round(N * 127).clip(-127, 127).astype(np.int8).tobytes(), C.astype(np.uint8).tobytes(), F.astype('<u4').tobytes()]
        part = [p + b'\0' * (-len(p) % 4) for p in part]; meta.append(dict(mat=mat, o=[float(v) for v in o], nv=len(P), nt=len(F), at=at)); b = b''.join(part); blob.append(b); at += len(b)
    z = gzip.compress(b''.join(blob), 6, mtime=0); d = f'{ROOT}/data/{city}/terrain'; open(f'{d}/quay.bin', 'wb').write(z); json.dump(meta, open(f'{d}/quay.json', 'w'), separators=(',', ':')); print('walls', walls, 'houses with feet', nf, 'groups', len(meta), 'vertices', sum(m['nv'] for m in meta), 'triangles', sum(m['nt'] for m in meta), 'bytes', len(z))


def reed(p, y, lev):
    n = rng.integers(14, 46); V, N, U, C, F = [], [], [], [], []
    for _ in range(n):
        a, r = rng.uniform(0, 6.28), abs(rng.normal(0, .28)); b = np.array([p[0] + math.cos(a) * r, y - .06, p[1] + math.sin(a) * r]); h = rng.uniform(.5, 1.7); w = rng.uniform(.008, .02); bend = rng.normal(0, .22, 2) + .16; t = rng.uniform(0, 3.14); s = np.array([math.cos(t), 0, math.sin(t)]) * w; dry = rng.random() < .45; col = np.array([.80, .68, .55] if dry else [.52, .60, .42]) * rng.uniform(.7, 1.15); k = len(V)
        for q in (0, .5, 1): m = b + np.array([bend[0] * h * q * q, h * q, bend[1] * h * q * q]); V += [m - s * (1.05 - q), m + s * (1.05 - q)]; N += [(0, .75, .66)] * 2; U += [(0, q * h), (w * 2, q * h)]; C += [(*(col * (.55 + .45 * q)), 1.)] * 2
        for q in (0, 2): F += [(k + q, k + q + 1, k + q + 3), (k + q, k + q + 3, k + q + 2), (k + q, k + q + 3, k + q + 1), (k + q, k + q + 2, k + q + 3)]
    emit(REED, V, N, U, C, F)


if __name__ == '__main__': main(sys.argv[1])
