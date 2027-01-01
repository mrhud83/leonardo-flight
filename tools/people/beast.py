"""Animals of the streets: a body shaped from anatomical tables (muscle over bone, one smooth skin), its skeleton, its gaits, its coat.
Own work from general knowledge of anatomy, no model of anybody else. x to the animal's left, y up, z ahead; metres; stands on y = 0."""
import numpy as np, scipy.sparse as sp, scipy.sparse.csgraph
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter
nz = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def spl(P, n):
    """smooth line through the rows of P (Catmull-Rom, by length of the first three columns)"""
    P = np.asarray(P, float); m = len(P)
    if m == 2: t = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - t) + P[1] * t
    Q = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1))]; u = np.interp(np.linspace(0, L[-1], n), L, np.arange(m)); i = np.minimum(u.astype(int), m - 2); t = (u - i)[:, None]; a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
class Clay:
    """one field of distances on a grid, half the animal; pieces melt into each other over k metres"""
    def __init__(s, lo, hi, h): s.h, s.lo = h, np.array([0, lo[1], lo[2]], float); s.n = np.ceil((np.array([hi[0], hi[1], hi[2]]) - s.lo) / h).astype(int) + 1; s.F = np.full(s.n, .30, np.float32)
    def box(s, a, b): i = np.clip(np.floor((a - s.lo) / s.h).astype(int), 0, s.n); j = np.clip(np.ceil((b - s.lo) / s.h).astype(int) + 1, 0, s.n); sl = tuple(slice(p, q) for p, q in zip(i, j)); g = np.stack(np.meshgrid(*[np.arange(p, q) for p, q in zip(i, j)], indexing='ij'), -1).reshape(-1, 3) * s.h + s.lo; return sl, g
    def put(s, sl, d, k, cut=False):
        a = s.F[sl]; d = d.reshape(a.shape).astype(np.float32)
        if cut: a, d = -a, d
        h = np.maximum(k - np.abs(a - d), 0) / k; o = np.minimum(a, d) - h * h * k * .25; s.F[sl] = -o if cut else o
    def tube(s, P, k=.03, side=(1, 0, 0), p=2., cut=False, n=220, m=.05):
        """P rows: x y z, half width, upper (front) and lower (back) half height; section a rounded ellipse"""
        P = np.asarray(P, float); P = np.c_[P, P[:, 4]] if P.shape[1] == 5 else np.c_[P, P[:, 3], P[:, 3]] if P.shape[1] == 4 else P; Q = spl(P, n); R = np.maximum(Q[:, 3:6], 1e-3); C = Q[:, :3]; T = nz(np.gradient(C, axis=0)); S = nz(np.asarray(side, float) - T * (T @ np.asarray(side, float))[:, None]); U = np.cross(T, S); r = R.max() + k + m; sl, g = s.box(C.min(0) - r, C.max(0) + r)
        if not len(g): return
        _, i = cKDTree(C).query(g, workers=2); ds = np.linalg.norm(np.gradient(C, axis=0), axis=1); u = np.clip(i + ((g - C[i]) * T[i]).sum(1) / ds[i], 0, n - 1); j = np.minimum(u.astype(int), n - 2); t = (u - j)[:, None]; mx = lambda A: A[j] * (1 - t) + A[j + 1] * t; Ci, Ti, Si, Ui, Ri = mx(C), nz(mx(T)), nz(mx(S)), nz(mx(U)), mx(R); q = g - Ci; a = (q * Ti).sum(1); v = (q * Si).sum(1); w = (q * Ui).sum(1); end = (u <= 0) | (u >= n - 1); a = np.where(end, a, 0); rw = np.where(w > 0, Ri[:, 1], Ri[:, 2]); re = np.minimum(Ri[:, 0], rw); rr = ((np.abs(v) / Ri[:, 0]) ** p + (np.abs(w) / rw) ** p + (np.abs(a) / re) ** p) ** (1 / p); L = np.sqrt(a * a + v * v + w * w); d = np.where(rr > 1e-3, L * (1 - 1 / np.maximum(rr, 1e-3)), -re); s.put(sl, d, k, cut)
    def ell(s, c, r, k=.03, ax=(0, 1, 0), fw=(0, 0, 1), cut=False):
        """r: side, along ax, across"""
        c, r = np.asarray(c, float), np.asarray(r, float); Y = nz(np.asarray(ax, float)); X = nz(np.cross(Y, np.asarray(fw, float))); Z = np.cross(X, Y); m = r.max() + k + .03; sl, g = s.box(c - m, c + m)
        if not len(g): return
        q = (g - c) @ np.stack([X, Y, Z], 1); rr = np.linalg.norm(q / r, axis=1); L = np.linalg.norm(q, axis=1); s.put(sl, np.where(rr > 1e-3, L * (1 - 1 / np.maximum(rr, 1e-3)), -r.min()), k, cut)
    def mesh(s, smooth=.8):
        F = np.concatenate([s.F[:0:-1], s.F], 0); F = gaussian_filter(F, smooth) if smooth else F; lo = s.lo - [s.h * (s.n[0] - 1), 0, 0]; I = F < 0; c = np.zeros(np.array(F.shape) - 1, np.int8); cr = np.stack(np.meshgrid([0, 1], [0, 1], [0, 1], indexing='ij'), -1).reshape(-1, 3)
        for o in cr: c += I[tuple(slice(a, a + z - 1) for a, z in zip(o, F.shape))]
        cells = np.argwhere((c > 0) & (c < 8)); idx = np.full(c.shape, -1, np.int64); idx[tuple(cells.T)] = np.arange(len(cells)); A = np.zeros((len(cells), 3)); W = np.zeros(len(cells)); f = [F[tuple((cells + o).T)] for o in cr]
        for a in range(8):
            for b in range(a + 1, 8):
                if np.abs(cr[a] - cr[b]).sum() != 1: continue
                m = (f[a] < 0) != (f[b] < 0); t = f[a][m] / (f[a][m] - f[b][m]); A[m] += cr[a] + (cr[b] - cr[a]) * t[:, None]; W[m] += 1
        V = (cells + A / W[:, None]) * s.h + lo; T = []
        for ax in range(3):
            o = [0, 0, 0]; o[ax] = 1; a = I[:-1 if ax == 0 else None, :-1 if ax == 1 else None, :-1 if ax == 2 else None]; b = I[1 if ax == 0 else 0:, 1 if ax == 1 else 0:, 1 if ax == 2 else 0:]; u, v = [(1, 2), (2, 0), (0, 1)][ax]; e = np.argwhere(a != b); e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < c.shape[u]) & (e[:, v] < c.shape[v])]; q = []
            for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)): x = e.copy(); x[:, u] -= du; x[:, v] -= dv; q.append(idx[tuple(x.T)])
            q = np.stack(q, 1); fl = a[tuple(e.T)]; q[~fl] = q[~fl][:, ::-1]; T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
        T = np.concatenate(T); T = T[(T >= 0).all(1)]; G = np.stack(np.gradient(F, s.h), -1); at = lambda V, H: map_coordinates(H, ((V - lo) / s.h).T, order=1, mode='nearest')
        for _ in range(3): g = np.stack([at(V, G[..., k]) for k in range(3)], 1); V = V - g * (at(V, F) / np.maximum((g * g).sum(1), .2))[:, None] * .8
        return V, T, nz(np.stack([at(V, G[..., k]) for k in range(3)], 1))
def largest(V, T, N): 
    n = len(V); g = sp.coo_matrix((np.ones(len(T) * 3), (T.ravel(), T[:, [1, 2, 0]].ravel())), (n, n)); _, l = sp.csgraph.connected_components(g, False); k = np.bincount(l).argmax(); m = l == k; i = np.cumsum(m) - 1; return V[m], i[T[m[T[:, 0]]]], N[m]

def horse_bones(X, Y, w=.90):
    """the skeleton of horse and mule; X, Y: how far fore and hind feet stand from the middle"""
    J = dict(pelvis=((0, 1.27, -.47), (0, 1.29, -.18)), spine1=((0, 1.29, -.18), (0, 1.28, .10)), spine3=((0, 1.28, .10), (0, 1.22, .50)), neck=((0, 1.22, .50), (0, 1.46, .78)), neck2=((0, 1.46, .78), (0, 1.72, .98)), head=((0, 1.72, .98), (0, 1.27, 1.32)), tail1=((0, 1.35, -.72), (0, 1.20, -.80)), tail2=((0, 1.20, -.80), (0, .90, -.82)), tail3=((0, .90, -.82), (0, .55, -.82)))
    for d, e in (('L', 1), ('R', -1)):
        for n, a, b in (('scap', (.10, 1.40, .36), (.15 * w, 1.03, .63)), ('hum', (.15 * w, 1.03, .63), (X, .885, .405)), ('rad', (X, .885, .405), (X, .470, .452)), ('can', (X, .470, .452), (X, .170, .450)), ('pas', (X, .170, .450), (X, .075, .505)), ('hoof', (X, .075, .505), (X, .0, .58)), ('fem', (.12 * w, 1.13, -.53), (.145 * w, .900, -.385)), ('tib', (.145 * w, .900, -.385), (Y, .575, -.665)), ('mtt', (Y, .575, -.665), (Y, .178, -.652)), ('hpas', (Y, .178, -.652), (Y, .078, -.598)), ('hhoof', (Y, .078, -.598), (Y, .0, -.525))): J[n + d] = (np.array(a) * [e, 1, 1], np.array(b) * [e, 1, 1])
    return J
def horse(mule=False, h=.0065):
    """riding horse of about 14.2 hands; or a mule: narrower, longer ears, straight back, small hooves"""
    c = Clay((0, -.02, -1.0), (.36, 2.0, 1.55), h); w = .90 if mule else 1.; T = c.tube; E = c.ell
    # barrel: x y z, half width, up, down
    T([(0, 1.215, -.735, .060 * w, .08, .12), (0, 1.190, -.66, .155 * w, .215, .20), (0, 1.170, -.50, .222 * w, .292, .245), (0, 1.140, -.30, .226 * w, .292, .255), (0, 1.110, -.08, .262 * w, .292, .305), (0, 1.100, .14, .266 * w, .318, .318), (0, 1.110, .32, .232 * w, .345, .325), (0, 1.110, .50, .190 * w, .300, .290), (0, 1.100, .64, .130 * w, .200, .200), (0, 1.100, .70, .06, .1, .1)], .05, p=2.15)
    T([(0, 1.415, .18, .030, .030), (0, 1.440, .31, .034, .046), (0, 1.425, .46, .036, .050), (0, 1.40, .58, .04, .05)], .09)          # withers
    T([(0, 1.400, -.62, .06, .035), (0, 1.425, -.44, .07, .035), (0, 1.395, -.20, .06, .025), (0, 1.380, .05, .05, .02)], .08)          # loins
    # neck: deep at the shoulder, thin under the crest
    T([(0, 1.12, .48, .150 * w, .30, .26), (0, 1.235, .62, .118 * w, .235, .215), (0, 1.385, .745, .088 * w, .180, .165), (0, 1.535, .850, .072, .138, .130), (0, 1.660, .925, .066, .105, .112), (0, 1.735, .985, .062, .07, .10)], .07, p=1.9)
    T([(.045, 1.10, .68, .050), (.062, 1.30, .80, .040), (.055, 1.50, .925, .032), (.050, 1.62, .985, .026)], .05)          # the long muscle from breast to jaw
    T([(0, 1.03, .715, .040), (0, 1.24, .855, .036), (0, 1.44, .965, .032), (0, 1.58, 1.03, .03)], .05)          # windpipe
    # head
    T([(0, 1.765, .985, .050, .045, .075), (0, 1.735, 1.030, .083, .058, .105), (0, 1.675, 1.085, .096, .062, .145), (0, 1.590, 1.145, .088, .062, .150), (0, 1.500, 1.200, .062, .058, .105), (0, 1.415, 1.248, .050, .052, .072), (0, 1.340, 1.290, .051, .050, .058), (0, 1.285, 1.318, .046, .042, .050), (0, 1.262, 1.330, .03, .03, .035)], .03, p=2.2)
    E((.070, 1.605, 1.045), (.030, .105, .085), .035, ax=(0, 1, -.35)); E((.088, 1.655, 1.135), (.020, .035, .035), .025); T([(.085, 1.625, 1.120, .012), (.075, 1.545, 1.165, .012), (.058, 1.475, 1.205, .010)], .025)          # jowl, brow, cheek bone
    E((.046, 1.322, 1.330), (.018, .032, .026), .018, ax=(0, 1, -.5)); E((0, 1.245, 1.300), (.035, .020, .028), .02); E((0, 1.262, 1.270), (.028, .022, .028), .025)          # nostril wing, lower lip, chin
    E((.055, 1.318, 1.347), (.014, .024, .011), .010, ax=(.15, 1, -.45), cut=True); T([(.060, 1.283, 1.262, .005), (.044, 1.262, 1.305, .006), (.018, 1.255, 1.338, .006), (0, 1.254, 1.345, .006)], .008, cut=True); E((.101, 1.648, 1.130), (.014, .017, .022), .012, cut=True)          # nostril, mouth, eye
    # foreleg
    X = .145 * w; E((.130 * w, 1.190, .480), (.070, .235, .120), .09, ax=(-.34, 1, -.42)); E((.135 * w, 1.030, .560), (.085, .160, .110), .07, ax=(0, 1, .55)); E((.160 * w, .990, .420), (.075, .175, .105), .07, ax=(0, 1, -.15)); E((.060, 1.02, .625), (.065, .120, .075), .09)          # shoulder blade, upper arm, triceps, breast
    T([(X, .900, .435, .074, .088, .092), (X + .005, .800, .432, .066, .074, .080), (X + .003, .690, .438, .052, .056, .060), (X, .585, .446, .041, .042, .044), (X, .520, .452, .040, .041, .040), (X, .465, .455, .043, .044, .038), (X, .415, .452, .034, .034, .034), (X, .330, .450, .0255, .030, .034), (X, .225, .450, .0265, .030, .038), (X, .170, .452, .035, .036, .042), (X, .130, .472, .030, .030, .034), (X, .085, .500, .037, .037, .040)], .022)
    E((X + .004, .760, .470), (.055, .120, .045), .04); E((X - .015, .165, .425), (.020, .022, .020), .02); E((X, .478, .424), (.018, .030, .020), .03)          # forearm, sesamoids, back of the knee
    # hind leg
    E((.128 * w, 1.215, -.500), (.105, .190, .190), .09, ax=(0, 1, .2)); E((.142 * w, 1.040, -.455), (.100, .230, .175), .08, ax=(0, 1, -.45)); T([(.085 * w, 1.27, -.660, .060, .05), (.105 * w, 1.10, -.690, .075, .070), (.120 * w, .93, -.665, .066, .066), ((.135 * w) + .006, .78, -.625, .040, .045), ((.135 * w) + .004, .70, -.625, .025, .03)], .09); E((.150 * w, .905, -.375), (.060, .070, .070), .06)          # croup, thigh, ham, stifle
    Y = .135 * w; T([(Y + .01, .960, -.430, .092, .110, .130), (Y + .008, .850, -.480, .076, .088, .112), (Y + .004, .750, -.545, .058, .062, .080), (Y + .002, .660, -.605, .043, .046, .054), (Y, .590, -.645, .041, .046, .046), (Y, .535, -.655, .044, .048, .044), (Y, .470, -.655, .036, .037, .040), (Y, .360, -.655, .029, .032, .037), (Y, .240, -.655, .029, .032, .040), (Y, .175, -.653, .037, .038, .044), (Y, .132, -.632, .031, .031, .036), (Y, .085, -.603, .038, .038, .041)], .022)
    T([(Y + .004, .780, -.630, .014), (Y, .680, -.672, .013), (Y, .615, -.700, .020), (Y, .575, -.698, .021), (Y, .50, -.682, .014)], .045); E((Y, .168, -.690), (.020, .022, .020), .02)          # tendon and point of the hock
    hoof = .90 if mule else 1.
    for x, z in ((X, .525), (Y, -.580)): T([(x, .092, z - .018, .042 * hoof, .046, .046), (x, .060, z - .004, .050 * hoof, .058, .052), (x, .030, z + .008, .056 * hoof, .066, .056), (x, .004, z + .016, .060 * hoof, .072, .060)], .010, p=2.3)
    c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32))          # flat soles
    T([(0, 1.395, -.640, .040, .034), (0, 1.365, -.725, .036, .034), (0, 1.285, -.785, .029, .029), (0, 1.17, -.800, .024, .024), (0, 1.06, -.800, .017, .017), (0, .98, -.798, .010, .010)], .035)          # dock
    if not mule: E((0, .865, -.22), (.05, .03, .09), .05)
    V, F, N = largest(*c.mesh()); return V, F, N, horse_bones(X, Y, w)
def ear(base, tip, w, out=(1, 0, 0), open_=(.3, 0, 1), n=14, m=9, curl=1.0):
    """a leaf rolled into a cup: base, tip, widest half width; open_: where the opening looks"""
    b, t = np.asarray(base, float), np.asarray(tip, float); A = nz(t - b); L = np.linalg.norm(t - b); O = nz(np.asarray(open_, float) - A * (np.asarray(open_, float) @ A)); S = np.cross(A, O); u = np.linspace(0, 1, n); wd = w * np.clip(np.sin(np.pi * (u * .82 + .18) ** .80) ** .75, .03, 1); X = []
    for i, x in enumerate(u):
        an = np.linspace(-1, 1, m) * (1.9 - .75 * x) * curl; r = wd[i]; c = b + A * (L * x) + O * (.02 * L * np.sin(np.pi * x)); X.append(c + np.outer(np.sin(an) * r, S) - np.outer((np.cos(an)) * r * .9, O) + O * r * .35)
    X = np.concatenate(X); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = (i * m + j).ravel(); T = np.concatenate([np.stack([k, k + 1, k + m], 1), np.stack([k + 1, k + m + 1, k + m], 1)]); th = .0035; Nn = np.zeros_like(X); g = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(Nn, T[:, q], g) for q in range(3)]; Nn = nz(Nn); inside = np.repeat(np.linspace(0, 1, n), m)
    V = np.r_[X + Nn * th, X - Nn * th]; F = np.r_[T, T[:, ::-1] + len(X)]; N = np.r_[Nn, -Nn]; u_ = (V - b) @ O
    return V, F, N, np.r_[inside, inside], (N @ O > 0)
def ball(c, r, look, n=18):
    """an eye: uv as in the human one (0 in the middle of the pupil)"""
    f = nz(np.asarray(look, float)); s = nz(np.cross([0, 1, 0], f)); u = np.cross(f, s); a = np.linspace(0, 1.9, n); b = np.linspace(0, 2 * np.pi, 25); A, B = np.meshgrid(a, b, indexing='ij'); d = (np.cos(A)[..., None] * f + np.sin(A)[..., None] * (np.cos(B)[..., None] * s + np.sin(B)[..., None] * u)).reshape(-1, 3); uv = np.stack([A * np.cos(B), A * np.sin(B)], -1).reshape(-1, 2); i, j = np.meshgrid(np.arange(n - 1), np.arange(24), indexing='ij'); k = (i * 25 + j).ravel(); return np.asarray(c) + d * r, np.concatenate([np.stack([k, k + 25, k + 1], 1), np.stack([k + 1, k + 25, k + 26], 1)]), d, uv * .30
def strips(R0, D0, L, width, rng, seg=8, grav=1., wave=.01, stiff=.6, off=None, away=None):
    """hair in strips from roots R0, first along D0, then falling. Returns points, triangles, uv, normals, which strip"""
    n = len(R0); d = nz(D0); q = R0.copy(); P = [q.copy()]; ph = rng.uniform(0, 6.28, n)
    for i in range(seg):
        d = nz(d * stiff + np.array([0, -1, 0]) * grav * (1 - stiff) + np.stack([np.sin(ph + i * .9), 0 * ph, np.cos(ph * 1.3 + i * .8)], 1) * wave * 10 * (i + 1) / seg); q2 = q + d * (L / seg)[:, None]; q2 = off(q2) if off is not None else q2; d = nz(q2 - q); q = q + d * (L / seg)[:, None]; P.append(q.copy())
    P = np.stack(P, 1); T = nz(np.gradient(P, axis=1)); out_ = np.stack([np.sign(R0[:, 0] + rng.normal(0, .02, n)) * .8, .25 + 0 * ph, rng.normal(0, .5, n)], 1)[:, None] if away is None else away[:, None]; S = nz(np.cross(T, out_ + 0 * T)); N = np.cross(S, T); tp = np.linspace(0, 1, seg + 1); w = width[:, None] * (.8 + .4 * np.sin(np.pi * np.minimum(tp * 1.1 + .1, 1))) * .5; A = P - S * w[..., None]; B = P + S * w[..., None]; M = P + N * width[:, None, None] * .2
    X = np.stack([A, M, B], 2).reshape(-1, 3); Nn = np.stack([nz(N - S * .5), N, nz(N + S * .5)], 2).reshape(-1, 3); v = rng.integers(0, 8, n); uv = np.stack([np.stack([np.repeat(((v + u) / 8)[:, None], seg + 1, 1), np.tile(tp, (n, 1))], -1) for u in (.03, .5, .97)], 2).reshape(-1, 2); i = np.arange(seg)[:, None] * 3; f = np.concatenate([i + [0, 1, 3], i + [1, 4, 3], i + [1, 2, 4], i + [2, 5, 4]]); F = (f[None] + np.arange(n)[:, None, None] * 3 * (seg + 1)).reshape(-1, 3); return X, F, uv, Nn, np.repeat(np.arange(n), 3 * (seg + 1))
def horse_parts(V, F, N, mule=False, seed=1):
    """ears, eyes, mane, forelock, tail. [(name, points, triangles, normals, uv, kind)]"""
    rng = np.random.default_rng(seed); o = []; k = 1.55 if mule else 1.
    for e in (1, -1): a, t, n, u, ins = ear((e * .046, 1.772, .990), (e * (.060 + .018 * k), 1.772 + .150 * k, 1.000 - .01 * k), .034 if not mule else .040, open_=(e * .45, .05, 1)); o.append(('ear' + 'RL'[e > 0], a, t, n, np.stack([u, ins], 1), 'ear')); a, t, n, u = ball((e * .081, 1.648, 1.130), .0225, (e, .05, .28)); o.append(('eye', a, t, n, u, 'eye'))
    tr = cKDTree(V); push = lambda q: (lambda d, i: q + N[i] * np.maximum(.010 - ((q - V[i]) * N[i]).sum(1), 0)[:, None] * (d < .08)[:, None])(*tr.query(q))
    cr = V[(np.abs(V[:, 0]) < .012) & (N[:, 1] > .35)]; line = lambda z0, z1, n: (lambda z: np.stack([rng.normal(0, .006, n), np.interp(z, *(lambda g: (g[0], g[1]))(top(cr)))  - .004, z], 1))(rng.uniform(z0, z1, n))
    def top(c): b = np.arange(-.9, 1.1, .02); y = np.array([c[np.abs(c[:, 2] - x) < .015, 1].max(initial=0) for x in b]); m = y > 0; return b[m], y[m]
    n = 520 if not mule else 340; R0 = line(.40 if not mule else .50, .985, n); L = rng.uniform(.16, .30, n) * (1 if not mule else .22); sd = -1.          # the mane falls to the right; a mule's stands up short
    D = np.stack([sd * rng.uniform(.5, 1.1, n), rng.uniform(.3, .8, n) if not mule else rng.uniform(1.4, 2, n), rng.normal(.0, .25, n)], 1); o.append(('mane', *strips(R0, D, L, rng.uniform(.010, .020, n), rng, wave=.006 if not mule else .002, stiff=.55 if not mule else .97, off=push if not mule else None, away=np.stack([np.full(n, sd), np.full(n, .4), rng.normal(0, .5, n)], 1)), 'hair'))
    n = 60; R0 = np.stack([rng.normal(0, .016, n), np.full(n, 1.800) + rng.normal(0, .006, n), rng.uniform(.99, 1.03, n)], 1); o.append(('forelock', *strips(R0, np.stack([rng.normal(0, .3, n), np.full(n, .25), np.ones(n)], 1), rng.uniform(.12, .22, n) * (1 if not mule else .5), rng.uniform(.010, .018, n), rng, wave=.005, off=push, away=np.stack([rng.normal(0, .5, n), np.full(n, .3), np.ones(n)], 1)), 'hair'))
    n = 1100 if not mule else 620; u = rng.random(n) ** 1.3; y = 1.335 - .345 * u if not mule else 1.16 - .18 * u; zc = np.interp(y, [.98, 1.06, 1.17, 1.285, 1.365], [-.798, -.800, -.800, -.785, -.725]); a = rng.uniform(0, 6.28, n); rr = np.interp(y, [.98, 1.17, 1.365], [.010, .024, .036]); R0 = np.stack([np.sin(a) * rr, y, zc + np.cos(a) * rr * .9], 1); D = np.stack([np.sin(a) * .5, -np.ones(n) * .7, np.cos(a) * .5 - .25], 1); o.append(('tail', *strips(R0, D, np.minimum(rng.uniform(.45, .85, n) * (1 if not mule else .8), y - .14), rng.uniform(.014, .030, n), rng, seg=10, wave=.008, stiff=.72, away=np.stack([np.sin(a), 0 * a, np.cos(a)], 1)), 'hair'))
    return o
PAR = dict(spine1='pelvis', spine3='spine1', neck='spine3', neck2='neck', head='neck2', jaw='head', tail1='pelvis', tail2='tail1', tail3='tail2', scap='spine3', hum='scap', rad='hum', can='rad', pas='can', hoof='pas', fem='pelvis', tib='fem', mtt='tib', hpas='mtt', hhoof='hpas', ear='head')
base_ = lambda b: b[:-1] if b[-1] in 'LR' else b
def parent(b): p = PAR.get(base_(b)); return None if p is None else p + b[-1] if b[-1] in 'LR' and base_(b) not in ('scap', 'fem', 'ear') else p
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
ang = lambda d: np.arctan2(-d[2], -d[1])          # turn about x that takes straight down to d
class Frame:
    """the skeleton J {bone: (head, tail)}; pose() turns bones and sets the feet"""
    def __init__(s, J, size=1., paws=False):
        s.size, s.paws = size, paws; s.bend = dict(f=1, h=-1) if paws else dict(f=-1, h=1); s.par = {}
        for b in J:
            p = parent(b)
            while p and p not in J: p = parent(p)
            s.par[b] = p
        s.J = {k: (np.asarray(a, float), np.asarray(b, float)) for k, (a, b) in J.items()}; s.B = list(J); s.I = {b: i for i, b in enumerate(s.B)}; s.H = {b: v[0] for b, v in s.J.items()}; s.toe = {d + k: s.J[h + d][1] for d in 'LR' for k, h in (('f', 'hoof'), ('h', 'hhoof')) if h + d in s.J}
    def weights(s, V, N, soft=.035, it=14, T=None, only=None, barrel=.22):
        """barrel: how far the trunk reaches from its bones; a lower leg never pulls at the belly"""
        soft, barrel, z_ = soft * s.size, barrel * s.size, s.size
        W = np.zeros((len(V), len(s.B)), np.float32); side = np.sign(V[:, 0])
        for b in s.B:
            if only and b not in only: continue
            a, c = s.J[b]; d = c - a; t = np.clip(((V - a) @ d) / (d @ d), 0, 1); r = np.linalg.norm(V - a - t[:, None] * d, axis=1); k = base_(b); r = np.maximum(r - barrel * (1 if k in ('spine1', 'spine3') else .6), .0) if k in ('pelvis', 'spine1', 'spine3') else np.maximum(r - .05 * z_, 0) * 1.5 if k in ('scap', 'hum', 'fem') else r; w = np.exp(-r / soft) + 1e-9
            if b[-1] in 'LR': w = w * np.clip(.5 + V[:, 0] * (1 if b[-1] == 'L' else -1) / (.03 * z_), 0, 1)
            if k in ('rad', 'tib', 'can', 'mtt'): w = w * (1 - sm(a[1] - .03 * z_, a[1] + .07 * z_, V[:, 1]))
            W[:, s.I[b]] = w
        W /= W.sum(1, keepdims=True)
        if T is not None and it: n = len(V); A = sp.coo_matrix((np.ones(len(T) * 6), (T[:, [0, 1, 2, 1, 2, 0]].ravel(), T[:, [1, 2, 0, 0, 1, 2]].ravel())), (n, n)).tocsr(); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; [W.__setitem__(slice(None), .4 * W + .6 * (D @ W)) for _ in range(it)]
        ix = np.argsort(-W, 1)[:, :4]; o = np.zeros_like(W); np.put_along_axis(o, ix, np.take_along_axis(W, ix, 1), 1); return o / o.sum(1, keepdims=True)
    def pose(s, root, rot, feet):
        """root: move of the body; rot {bone: 3x3, in the frame of its parent}; feet {leg: (toe place, heel up angle, pastern angle, upper arm angles)}; returns turns (bones, 3, 4) and by how much a leg is too short"""
        R, P = {}, {}; miss = 0.
        for b in s.B:
            p = s.par[b]; k = base_(b)
            if k in ('scap', 'hum', 'rad', 'can', 'pas', 'hoof', 'fem', 'tib', 'mtt', 'hpas', 'hhoof'): continue
            R[b] = (R[p] if p else np.eye(3)) @ rot.get(b, np.eye(3)); P[b] = R[p] @ (s.H[b] - s.H[p]) + P[p] if p else s.H[b] + root
        for d in 'LR':
            for k, ch in (('f', ('scap', 'hum', 'rad', 'can', 'pas', 'hoof')), ('h', ('fem', 'tib', 'mtt', 'hpas', 'hhoof'))):
                ch = [c + d for c in ch if c + d in s.I]
                if not ch: continue
                toe, hu, pa, up = feet[d + k]; bp = s.par[ch[0]]; Q = P[bp] + R[bp] @ (s.H[ch[0]] - s.H[bp]); top = ch[:-4]
                for b, a in zip(top, up): R[b] = R[bp] @ Rx(a); P[b] = Q; Q = Q + R[b] @ (s.J[b][1] - s.H[b])
                l1b, l2b, pb, hb = ch[-4:]; cor = np.asarray(toe) + Rx(hu) @ (s.H[hb] - s.J[hb][1]); fet = cor + Rx(pa) @ (s.H[pb] - s.H[hb]); v = fet - Q; v2 = np.array([0, v[1], v[2]]); a0, b0 = s.J[l1b][1] - s.H[l1b], s.J[l2b][1] - s.H[l2b]; L1, L2 = np.hypot(*a0[1:]), np.hypot(*b0[1:]); D = np.hypot(*v[1:]); miss = max(miss, D - (L1 + L2) * .9985); D = np.clip(D, abs(L1 - L2) + .01 * s.size, (L1 + L2) * .9985); ca = (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D); q = np.arccos(np.clip(ca, -1, 1)) * s.bend[k]; th = ang(v2) + q; d1 = -np.array([0, np.cos(th), np.sin(th)]) * L1; K = Q + d1; d2 = np.array([0, *(v2 / np.hypot(*v[1:]) * D)[1:]]) - d1; r1, r2 = Rx(th - ang(a0)), Rx(ang(d2) - ang(b0)); tx = np.arctan2(fet[0] - Q[0] - (b0[0] + a0[0]), D); rz = Rz(tx); R[l1b] = rz @ r1; P[l1b] = Q; kn = Q + R[l1b] @ a0; R[l2b] = rz @ r2; P[l2b] = kn; fp = kn + R[l2b] @ b0; R[pb] = Rx(pa); P[pb] = fp; cp = fp + R[pb] @ (s.H[hb] - s.H[pb]); R[hb] = Rx(hu); P[hb] = cp
        M = np.zeros((len(s.B), 3, 4))
        for i, b in enumerate(s.B): M[i, :, :3] = R[b]; M[i, :, 3] = P[b] - R[b] @ s.H[b]
        return M, miss
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def gait(fr, n, stride, duty, phase, lift=(.11, .08), nod=3., drop=0., up=dict(f=(-9, -17), h=(-17,)), flex=dict(f=(4, 16), h=(-13,)), fold=(62, 52), sway=1.5, bob=.008, tail=6., seed=1, neck0=0., back=0., arch=0., width=0., hang=0, load=13, fly=0., tail0=0.):
    """one stride in n frames: every foot stands still on the ground while the body goes over it. phase: when each foot lands"""
    out = []; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 9); pi2 = 2 * np.pi
    def legs(t):
        f = {}
        for d in 'LR':
            for j, k in enumerate('fh'):
                if d + k not in fr.toe: continue
                u = (t - phase[d + k]) % 1.; T0 = fr.toe[d + k] + [(-width if d == 'L' else width), 0, 0]; A = stride * duty / 2
                if u < duty: q = u / duty; z = A * (1 - 2 * q); y = 0; hu = np.radians(30) * sm(.78, 1, q) ** 1.5; press = np.sin(np.pi * np.clip(q * 1.05, 0, 1)) ** .8; pa = -np.radians(load) * press + hu * 1.1; li = 0.
                else:
                    q = (u - duty) / (1 - duty); e = sm(0, 1, q) * .75 + q * .25; z = A * (2 * e - 1); li = np.sin(np.pi * np.clip(q, 0, 1) ** .85); y = lift[j] * li * (1 - .25 * q); fo = np.radians(fold[j]) * np.sin(np.pi * np.clip(q * .95 + .05, 0, 1)) ** 1.1; hu = np.radians(30) * (1 - sm(0, .35, q)) + fo * 1.15 * (1 - sm(.55, 1, q)) - np.radians(5) * sm(.7, .9, q) * (1 - sm(.93, 1, q)); pa = np.radians(33) * (1 - sm(0, .35, q)) + fo * (1 - .9 * sm(.55, 1, q)) 
                rr = z / (.42 * fr.size); f[d + k] = (T0 + [0, y, z], hu, pa, [np.radians(a * rr + b * li) for a, b in zip(up[k], flex[k])])
        return f
    def body(t, dy):
        w = np.sin(pi2 * t); w2 = np.sin(2 * pi2 * t); c2 = np.cos(2 * pi2 * t); o = np.radians; rot = dict(pelvis=Ry(o(sway * 1.2 * w)) @ Rz(o(sway * np.cos(pi2 * t))) @ Rx(o(arch * c2)), spine1=Ry(o(-sway * .9 * w)) @ Rx(o(-arch * .9 * c2)), spine3=Ry(o(-sway * .6 * w)) @ Rz(o(-sway * .8 * np.cos(pi2 * t))), neck=Rx(o(neck0 + nod * np.sin(2 * pi2 * t + .6))) @ Ry(o(.8 * sway * np.sin(pi2 * t + .5))), neck2=Rx(o(neck0 * .3 + nod * .4 * np.sin(2 * pi2 * t + .2))), head=Rx(o(-nod * .8 * np.sin(2 * pi2 * t + .2) - neck0 * .4))); 
        for i, b in enumerate(('tail1', 'tail2', 'tail3')): rot[b] = Rz(o(tail * (.5 + .5 * i) * np.sin(pi2 * t - .9 * i + ph[0]))) @ Rx(o(tail0 / (i + 1) + hang / (i + 1) + 2 * np.sin(2 * pi2 * t - .8 * i)))
        return np.array([.004 * w * sway * fr.size, dy + bob * c2 + fly * np.cos(pi2 * (t - .80)), back]), rot
    dy = np.full(n, -drop)
    for i in range(n):
        for _ in range(12):
            m = fr.pose(*body(i / n, dy[i]), legs(i / n))[1]
            if m <= 0: break
            dy[i] -= m * 1.1 + .0008 * fr.size
    k = np.exp(-np.minimum(np.arange(n), n - np.arange(n)) ** 2 / (2 * (n * .04) ** 2)); lo = np.array([np.roll(dy, j) for j in range(-n // 12, n // 12 + 1)]).min(0); dy = np.real(np.fft.ifft(np.fft.fft(lo) * np.fft.fft(k / k.sum())))
    return np.stack([fr.pose(*body(i / n, dy[i]), legs(i / n))[0] for i in range(n)]), float(-dy.min())
def idle(fr, n, seed=1, weight=.02, head=6., tail=14., rest=True, neck0=0., low=0., tilt=0., feet=None, wag=0., tail0=0.):
    """stands: weight from side to side, one hind foot rested, the head up and down, the tail after the flies"""
    r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 12); pi2 = 2 * np.pi; o = np.radians; M = []
    for i in range(n):
        t = i / n; w = lambda k, a: a * (np.sin(pi2 * t + ph[k]) + .5 * np.sin(2 * pi2 * t + ph[k + 1])) / 1.3; br = np.sin(pi2 * t * 3); sw = sum(np.exp(-((t - c) / .05) ** 2) * np.sin((t - c) * 50) for c in (.2, .28, .71)); f = {d + k: (fr.toe[d + k] + np.array([0, 0, r0 * fr.size]), 0., o(-3) if not fr.paws else 0., [0.] * (2 if k == 'f' else 1)) for (d, k), r0 in zip([(a, b) for a in 'LR' for b in 'fh'], (.03, -.04, -.03, .05)) if d + k in fr.toe}
        if feet: f = {k_: (fr.toe[k_] + np.array(feet[k_[1]][0]) * [1 if k_[0] == 'L' else -1, 1, 1], o(feet[k_[1]][1]), o(feet[k_[1]][2]), [o(a_) for a_ in feet[k_[1]][3]]) for k_ in f}
        if rest: T0, *_ = f['Rh']; f['Rh'] = (T0 + [0, .004, .03], o(34), o(22), [o(-7)])
        rot = dict(pelvis=Rx(o(tilt)) @ Rz(o(-2.2 * rest + w(0, .5))), spine1=Rz(o(1.2 * rest)), spine3=Rz(o(.9 * rest)), neck=Rx(o(neck0 + w(2, head))) @ Ry(o(w(4, 5.))), neck2=Rx(o(neck0 * .4 + w(2, head * .5))) @ Ry(o(w(5, 4.))), head=Rx(o(-neck0 * .5 + w(6, 3.))) @ Ry(o(w(7, 4.))), tail1=Rx(o(tail0)) @ Rz(o(sw * tail * .4 + wag * .6 * np.sin(pi2 * t * 17))), tail2=Rz(o(sw * tail + wag * np.sin(pi2 * t * 17 - .8))) @ Rx(o(w(8, 2))), tail3=Rz(o(sw * tail * 1.3)))
        for e in 'LR':
            if 'ear' + e in fr.I: rot['ear' + e] = Ry(o(w(3 if e == 'L' else 8, 16))) @ Rx(o(12 * np.exp(-((t - (.33 if e == 'L' else .62)) / .012) ** 2)))
        for dy in np.arange(-.012, -.2, -.003) * fr.size - low:
            m, miss = fr.pose(np.array([w(9, weight) * fr.size, dy + .0015 * br * fr.size, 0.]), rot, f)
            if miss <= 0: break
        M.append(m)
    return np.stack(M)
WALK4 = dict(Lh=0., Lf=.25, Rh=.5, Rf=.75); TROT = dict(Lh=0., Rf=.02, Rh=.5, Lf=.52)
# ---- coats, harness, and the finished file
HAR = '/home/user/data/florence/harness/'; HERE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
MATB = dict(eye=3, cloth=4, leather=5, metal=6, straw=7, hair=8, coat=10, horn=11, feather=12)
class Piece:
    """what pack.py wants to know of a part"""
    def __init__(s, name, V, T, N, uv, mat, W, col, fab=0, tint=0, flow=None, rough=0., ao=None):
        s.name, s.bind, s.T, s.N, s.uv, s.W, s.fab, s.tint, s.n = name, V, np.asarray(T, int), N, np.asarray(uv, float), W, fab, tint, len(V); s.col = np.broadcast_to(np.asarray(col, float), (s.n, 3)).copy(); s.mat = MATB[mat]; s.trans = 0.; s.sim = None; s.g = None; s.src = None; s.dirt = np.zeros(s.n); s.trans_v = np.zeros(s.n); s.seam = np.ones(s.n); s.hem = np.ones(s.n)
        if flow is not None: f = nz(flow) * .5 + .5; s.dirt, s.trans_v, s.seam, s.hem = f[:, 0], f[:, 1], f[:, 2], np.broadcast_to(np.asarray(rough, float), (s.n,)).copy()
def harness(name):
    """a saddle, pack or load made by tools/florence/harness.py: [(points, triangles, normals, colour, kind, fab)]"""
    import subprocess, json, os, tempfile; t = tempfile.mktemp(); subprocess.check_call(['node', HERE + '/glb.mjs', HAR + name + '.glb', t]); b = open(t, 'rb').read(); os.remove(t); e = b.index(b'\n'); o = e + 1; r = []; BASE = dict(leather=(.085, .046, .024), cloth=(.27, .22, .15), wood=(.17, .115, .070), withy=(.25, .18, .095), rope=(.26, .20, .12), iron=(.14, .13, .125), goods=(.30, .23, .14)); K = dict(leather=('leather', 4), cloth=('cloth', 3), wood=('leather', 4), withy=('straw', 3), rope=('cloth', 3), iron=('metal', 4), goods=('cloth', 0))
    for h in json.loads(b[:e]):
        q = []; 
        for k, ty in ((3, 'f4'), (3, 'f4'), (4, 'f4')): q.append(np.frombuffer(b, ty, h['n'] * k, o).reshape(-1, k).astype(float)); o += h['n'] * k * 4
        I = np.frombuffer(b, 'u4', h['m'], o).reshape(-1, 3).astype(int); o += h['m'] * 4; m = h['mat'] if h['mat'] in BASE else 'leather'; r.append((q[0], I, nz(q[1]), np.array(BASE[m]) * 2 * q[2][:, :3] * (.35 + .65 * q[2][:, 3:4]), *K[m]))
    return r
def slab(C, S, w, th, col, name, Wf, closed=True, mat='leather', fab=4):
    """a strap along the line C (points), S the way off the skin: w wide, th thick"""
    n = len(C); Tn = nz(np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else nz(np.gradient(C, axis=0)); B = nz(np.cross(Tn, S)); P = []; 
    for a, b in ((-1, 0), (-1, 1), (1, 1), (1, 0)): P.append(C + B * a * w / 2 + S * (b * th))
    V = np.stack(P, 1).reshape(-1, 3); N = np.stack([nz(S * .5 * (1 if b else .2) + B * a) for a, b in ((-1, 0), (-1, 1), (1, 1), (1, 0))], 1).reshape(-1, 3); m = n if closed else n - 1; i = np.arange(m); j = (i + 1) % n; T = []
    for k in range(4): l = (k + 1) % 4; T += [np.stack([i * 4 + k, j * 4 + k, i * 4 + l], 1), np.stack([i * 4 + l, j * 4 + k, j * 4 + l], 1)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return Piece(name, V, np.concatenate(T), N, np.stack([np.repeat(L, 4), np.tile([0, .01, .02, .03], n)], 1), mat, Wf(V), col, fab=fab)
def ring(V, o, nrm_, n=56, off=.003, near=.30):
    """outline of the body in a plane"""
    o, nn = np.asarray(o, float), nz(np.asarray(nrm_, float)); q = V[(np.abs((V - o) @ nn) < .010) & (np.linalg.norm(V - o, axis=1) < near)] - o; e1 = nz(np.cross(nn, [0, 1, .1])); e2 = np.cross(nn, e1); an = np.arctan2(q @ e2, q @ e1); r = np.hypot(q @ e1, q @ e2); t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.array([r[np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < .2].max(initial=.02) for a in t]); R = np.real(np.fft.ifft(np.fft.fft(R) * (np.abs(np.fft.fftfreq(n) * n) < 7))) + off; d = np.outer(np.cos(t), e1) + np.outer(np.sin(t), e2); return o + d * R[:, None], d
def vnoise(P, f, seed=0, o=3):
    r = np.random.default_rng(seed); out = np.zeros(len(P)); a = 1.
    for k in range(o):
        G = r.random((24, 24, 24)).astype(np.float32); q = (P * f * 2 ** k + 7.3 * k) % 24; out += a * (map_coordinates(G, q.T, order=1, mode='grid-wrap') - .5); a *= .5
    return out * 2
def equine(name, mule, extra=(), load=None, seed=1, dyes=None, ass=False):
    """ass: a donkey, built on the mule: 1.15 at the withers, heavier head, longer ears, grey with pale belly, muzzle and rings round the eyes, a dark stripe down the back and across the shoulder"""
    V, T, N, J = horse(mule, h=.0075); J = dict(J); k = 1.55 if mule else 1.
    for d, e in (('L', 1), ('R', -1)): J['ear' + d] = ((e * .046, 1.765, .990), (e * (.060 + .018 * k), 1.772 + .15 * k, 1.0))
    fr = Frame(J); nb = [b for b in fr.B if b[:3] != 'ear' or b in ()]; V = V + N * (vnoise(V, 5, seed)[:, None] * .004 + vnoise(V, 22, seed + 1)[:, None] * .0009); W = fr.weights(V, N, T=T, it=34, only=[b for b in fr.B if b[:3] != 'ear']); tr = cKDTree(V); near = lambda P: W[tr.query(P)[1]]; x, y, z = V.T; w = lambda *b: sum(W[:, fr.I[q + d]] for q in b for d in 'LR')
    # colour: a bay. Black from the knee down, pale round the muzzle of a mule, darker along the back
    body = np.array([.112, .057, .030]) if not mule else (np.array([.082, .050, .032]) if not ass else np.array([.150, .128, .108])); c = np.tile(body, (len(V), 1)); up_ = sm(.85, 1.42, y); c *= (1.28 - .48 * up_)[:, None] * (1 + .14 * vnoise(V, 3, seed + 3)[:, None]); pale = np.maximum(sm(.98, .80, y) * (1 - w('rad', 'can', 'tib', 'mtt').clip(0, 1)), 0) * .5; c = c * (1 - pale[:, None]) + pale[:, None] * body * [1.9, 2.3, 2.6]; dark = np.maximum(sm(.56, .44, y + .03 * vnoise(V, 14, 5)), 0) * (0. if ass else 1.); c = c * (1 - dark[:, None]) + dark[:, None] * np.array([.022, .017, .014]); mz = sm(1.37, 1.30, y) * (z > 1.1); eye_ = np.exp(-((np.abs(x) - .085) ** 2 + (y - 1.645) ** 2 + (z - 1.13) ** 2) / .0011)
    if mule: m2 = sm(1.47, 1.36, y) * (z > 1.1); c = c * (1 - .8 * m2[:, None]) + .8 * m2[:, None] * np.array([.34, .27, .20])
    c = c * (1 - .85 * mz[:, None]) + .85 * mz[:, None] * np.array([.040, .032, .029]); c = c * (1 - .6 * eye_[:, None]) + .6 * eye_[:, None] * np.array([.035, .025, .02])
    if ass:
        st = np.exp(-(x / .016) ** 2) * (N[:, 1] > .3) * (z < .95) + np.exp(-((z - .40 - .02 * np.sin(y * 30)) / .016) ** 2) * sm(1.0, 1.12, y) * (z < .6); c = c * (1 - .72 * st.clip(0, 1)[:, None]); m3 = np.maximum(sm(1.50, 1.38, y) * (z > 1.1), sm(1.0, .88, y) * (1 - w('rad', 'can', 'tib', 'mtt').clip(0, 1))) * .8; c = c * (1 - m3[:, None]) + m3[:, None] * np.array([.46, .41, .35])
        rg = np.exp(-((np.sqrt((np.abs(x) - .085) ** 2 + (y - 1.645) ** 2 + (z - 1.13) ** 2) - .040) / .016) ** 2); c = c * (1 - .32 * rg[:, None]) + .32 * rg[:, None] * np.array([.44, .39, .33])
    hoof = y < .070 + .006 * np.sin(x * 90 + z * 60); leg = w('rad', 'can', 'pas', 'hoof', 'tib', 'mtt', 'hpas', 'hhoof').clip(0, 1)[:, None]; hd = W[:, fr.I['head']][:, None]; F = np.array([0, -.30, -1.]) * (1 - leg) * (1 - hd) + np.array([0, -1, -.15]) * leg + np.array([0, -1., .62]) * hd; F = F - N * (F * N).sum(1, keepdims=True); mat_ = np.where(hoof, 11, 10); c[hoof] = np.array([.085, .068, .052]) * (1 + .3 * vnoise(V[hoof], 30, 2)[:, None])
    P = [Piece('body', V, T, N, np.stack([z, y], 1), 'coat', W, c, tint=1, flow=np.where(hoof[:, None], np.array([0, -1, .5]), F), rough=np.where(hoof, .5, .25 if not mule else .6))]; P[0].matv = mat_; P[0].tinv = np.where(hoof | (dark > .6) | (mz > .5), 0, 1)
    for p_ in horse_parts(V, T, N, mule, seed):
        nm, a, t, kd = p_[0], p_[1], p_[2], p_[-1]; n, u = (p_[4], p_[3]) if kd == 'hair' else (p_[3], p_[4])
        if kd == 'ear': d = nm[-1]; we = np.zeros((len(a), len(fr.B))); g = sm(0, .22, u[:, 0]); we[:, fr.I['ear' + d]] = g; we[:, fr.I['head']] = 1 - g; cc = body * np.where(u[:, 1:] > .5, 1.5, 1.05) * (1 - .75 * sm(.70, 1, u[:, :1])); P.append(Piece(nm, a, t, n, u, 'coat', we, cc, tint=1, flow=np.tile(nz(a[-1] - a[0]), (len(a), 1)), rough=.6))
        elif kd == 'eye': we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('eye', a, t, n, u, 'eye', we, (.060, .034, .018)))
        else: we = near(a[::1]) if nm != 'tail' else fr.weights(a, n, it=0, only=('tail1', 'tail2', 'tail3'), soft=.06); rt = np.repeat(near(a.reshape(-1, 27, 3)[:, 1]), 27, 0) if nm != 'tail' else None; we = we if rt is None else rt; r = np.random.default_rng(seed + 9); st_ = len(a) // (27 if nm != 'tail' else 33); cc = np.repeat(np.exp(r.normal(0, .25, st_)), len(a) // st_)[:, None] * np.array([.030, .021, .015]); P.append(Piece(nm, a, t, n, u, 'hair', we, cc))
    # halter: nose band, cheek pieces, head piece behind the ears, and the rope under the chin
    L = lambda A, c_=(.10, .058, .030), wd=.020, nm='halter': slab(*A, wd, .0035, c_, nm, near); P.append(L(ring(V, (0, 1.490, 1.190), (0, -.86, .50), off=.003))); P.append(L(ring(V, (0, 1.700, 1.030), (0, -.45, 1.), off=.003, near=.2)))
    for e in (1, -1): q = spl([(e * .09, 1.655, 1.045), (e * .09, 1.60, 1.11), (e * .075, 1.49, 1.19)], 24); _, i = tr.query(q); P.append(slab(V[i] + N[i] * .0035, N[i], .018, .0035, (.10, .058, .030), 'halter', near, closed=False))
    q = spl([(0, 1.42, 1.13), (.03, 1.20, 1.10), (.10, 1.03, .93), (.145, 1.16, .70), (.10, 1.40, .55), (.02, 1.475, .47)], 60); hw = np.clip(np.linspace(0, 1, 60) * 1.4, 0, 1)[:, None]; i = tr.query(q)[1]; out_ = ((q - V[i]) * N[i]).sum(1); q = q + N[i] * np.maximum(.010 - out_, 0)[:, None]; a = np.linspace(0, 2 * np.pi, 7)[:-1]; Tn = nz(np.gradient(q, axis=0)); S_ = nz(np.cross(Tn, [0, 1, .01])); U_ = np.cross(Tn, S_); X = (q[:, None] + (np.cos(a)[:, None] * S_[:, None] + np.sin(a)[:, None] * U_[:, None]) * .008); n_ = nz(X - q[:, None]); ii, jj = np.meshgrid(np.arange(59), np.arange(6), indexing='ij'); k0, k1 = ii * 6 + jj, ii * 6 + (jj + 1) % 6; t = np.concatenate([np.stack([k0, k1, k0 + 6], -1).reshape(-1, 3), np.stack([k1, k1 + 6, k0 + 6], -1).reshape(-1, 3)]); wr = np.zeros((60, len(fr.B))); wr[:, fr.I['head']] = (1 - hw)[:, 0]; wr = wr + near(q) * hw; P.append(Piece('rope', X.reshape(-1, 3), t, n_.reshape(-1, 3), np.stack([np.repeat(np.linspace(0, 1.4, 60), 6), np.tile(np.arange(6) * .008, 60)], 1), 'cloth', np.repeat(wr, 6, 0), (.24, .18, .10), fab=3))
    if mule:          # 1.35 at the withers, back at 1.28, as the pack saddles are made for
        q_ = .913; [setattr(p_, 'bind', p_.bind * q_) for p_ in P]; J = {k_: (np.asarray(a_) * q_, np.asarray(b_) * q_) for k_, (a_, b_) in J.items()}; fr = Frame(J, size=q_); tr = cKDTree(V * q_)
    for g in extra:
        for a, t, n, c_, kd, fb in harness(g):
            _, i = tr.query(a); B_ = (V * (.913 if mule else 1.))[i]; off_ = ((a - B_) * N[i]).sum(1); gi = (sm(1.02, .86, a[:, 1]) * (kd in ('leather', 'cloth')) * (g[:4] != 'load') * (np.abs(a[:, 0]) < .30))[:, None]; a = a * (1 - gi) + (B_ + N[i] * np.clip(off_ - .03, .004, .012)[:, None]) * gi          # the girth lies on the belly
            wb = fr.weights(a, n, it=0, only=('pelvis', 'spine1', 'spine3'), soft=.09); P.append(Piece(g, a, t, n, np.stack([a[:, 2] + a[:, 0] * .3, a[:, 1]], 1), kd, wb, c_, fab=fb))
    if ass:
        hj = J['head'][0]; k_ = .86
        for p_ in P: wh = p_.W[:, [fr.I[b] for b in fr.B if base_(b) in ('head', 'ear', 'jaw')]].sum(1)[:, None]; p_.bind = (p_.bind + (p_.bind - hj) * .13 * wh) * k_; er = p_.W[:, [fr.I[b] for b in fr.B if base_(b) == 'ear']].sum(1)[:, None] * (p_.name[:3] == 'ear'); rt = np.array([np.sign(p_.bind[:, 0].mean()) * .046 * .913 * k_, 1.79 * .913 * k_, .99 * .913 * k_]); p_.bind = p_.bind + (p_.bind - rt) * .18 * er
        up = lambda b, a: (np.asarray(a) + (np.asarray(a) - hj) * .13 * (base_(b) in ('head', 'ear', 'jaw'))) * k_
        J = {b: (up(b, a) if b != 'head' else np.asarray(a) * k_, up(b, c_)) for b, (a, c_) in J.items()}; fr = Frame(J, size=.913 * k_); return fr, P, [('walk', gait(fr, 56, 1.00, .64, WALK4, seed=seed, nod=4.)[0], 1.00 / 1.02, 1.02), ('stand', idle(fr, 90, seed=seed + 2), 11.5, 0.)], dict(tall=1.27, neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
    return fr, P, [('walk', gait(fr, 56, 1.36 if not mule else 1.20, .62, WALK4, seed=seed)[0], (1.36 if not mule else 1.20) / (1.45 if not mule else 1.20), 1.45 if not mule else 1.20), ('stand', idle(fr, 90, seed=seed + 2), 11.5, 0.)], dict(tall=1.48, neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
def pack_beast(name, fr, P, clips, info, lods=None):
    lods = lods or info.get('lods') or ((60000, .0012, 14000, 1), (17000, .004, 5200, 1), (4200, .03, 1400, 1), (900, .1, 320, 1), (200, .3, 60, 1))
    """hands the animal to pack.py, which writes the same kind of file as for the people"""
    import pack, types; pack.RUN = list(fr.B); pack.FOLD = np.eye(len(fr.B)); pack.BI = {b: i for i, b in enumerate(fr.B)}; pack.MAT = {**pack.MAT, 'lash': 9}
    runs = [(n, dict(M=M, frames=len(M), dur=d, speed=v)) for n, M, d, v in clips]; s = types.SimpleNamespace(parts=P, garments=[], over=[], sk=types.SimpleNamespace(H={'neck': np.asarray(info['neck'], float), 'head': fr.H['head']}, tall=info['tall']), spec=dict(dyes=info['dyes'], body=dict(sex=1), skin=dict(age=5)), VB=np.zeros((4, 3)))
    pack.build(s, runs, name, lods=lods, light=(0, 1, 1, 1, 1), extra=dict(maps=False, beast=True))
def dog(h=.0034):
    """a street dog, .52 at the withers, built like a hound"""
    c = Clay((0, -.01, -.58), (.14, .74, .56), h); T = c.tube; E = c.ell; X, Y = .054, .055
    T([(0, .470, -.285, .018, .025, .03), (0, .455, -.255, .050, .055, .06), (0, .440, -.17, .064, .072, .060), (0, .425, -.05, .068, .082, .062), (0, .405, .06, .078, .108, .092), (0, .400, .15, .074, .115, .100), (0, .405, .215, .055, .090, .085), (0, .410, .250, .028, .05, .05)], .018, p=2.1)
    T([(0, .500, .05, .014, .012), (0, .512, .12, .016, .014), (0, .500, .20, .018, .02)], .035); T([(0, .497, -.24, .024, .012), (0, .500, -.12, .022, .010), (0, .495, 0, .02, .01)], .03)          # withers, loins
    T([(0, .425, .165, .052, .085, .080), (0, .500, .235, .045, .062, .066), (0, .570, .285, .040, .048, .054), (0, .618, .318, .038, .034, .046)], .03, p=1.95)
    T([(0, .645, .300, .024, .022, .03), (0, .652, .335, .046, .030, .042), (0, .642, .375, .045, .030, .042), (0, .622, .408, .031, .024, .035), (0, .608, .445, .0235, .0205, .026), (0, .597, .485, .0205, .0185, .019), (0, .590, .507, .014, .013, .012)], .012, p=2.15)
    T([(0, .600, .385, .026, .012), (0, .583, .440, .018, .010), (0, .576, .485, .012, .008)], .012); E((.034, .626, .360), (.016, .030, .030), .014); E((.029, .657, .392), (.010, .008, .016), .012); E((0, .606, .512), (.0115, .0095, .0095), .006); E((.0065, .604, .5205), (.0032, .0030, .004), .003, cut=True)          # jaw, cheek, brow, nose, nostril
    T([(.030, .603, .415, .0022), (.0235, .590, .455, .0026), (.0140, .5835, .492, .0026), (0, .5845, .508, .0026)], .004, cut=True); E((.0345, .639, .398), (.006, .0075, .010), .006, cut=True)          # mouth, socket
    E((.050, .440, .150), (.026, .095, .045), .035, ax=(-.10, 1, .45)); E((.056, .345, .160), (.028, .075, .042), .03, ax=(0, 1, -.5)); E((.052, .360, .110), (.022, .055, .036), .03); E((.022, .345, .215), (.026, .045, .030), .03)          # blade, upper arm, triceps, breast bone
    T([(X + .002, .320, .125, .026, .030, .034), (X + .002, .275, .118, .0225, .025, .028), (X + .001, .225, .122, .0185, .020, .022), (X, .165, .126, .0150, .0165, .0165), (X, .110, .130, .0155, .0165, .0155), (X, .085, .133, .0145, .0155, .0145), (X, .050, .141, .0135, .0135, .0150), (X, .026, .150, .0165, .016, .017)], .010); E((X, .092, .114), (.007, .009, .007), .008); E((X + .002, .290, .088), (.011, .018, .012), .016)
    E((.050, .430, -.215), (.040, .070, .070), .035); E((.053, .375, -.190), (.035, .085, .060), .035, ax=(0, 1, -.35)); E((.050, .385, -.240), (.026, .060, .030), .04, ax=(0, 1, -.25)); E((.053, .315, -.215), (.021, .055, .026), .04, ax=(0, 1, -.10)); E((.058, .305, -.145), (.024, .032, .032), .03)          # croup, thigh, ham, stifle
    T([(Y + .003, .320, -.165, .032, .038, .050), (Y + .002, .265, -.185, .0235, .027, .034), (Y + .001, .210, -.222, .0165, .018, .021), (Y, .160, -.262, .0135, .0145, .0155), (Y, .135, -.278, .0150, .017, .016), (Y, .110, -.276, .0140, .0145, .0155), (Y, .060, -.262, .0130, .0130, .0145), (Y, .028, -.250, .0155, .015, .0165)], .010); T([(Y, .215, -.250, .0055), (Y, .175, -.283, .0055), (Y, .150, -.298, .0085)], .012)
    for x, z in ((X, .150), (Y, -.250)):
        E((x, .020, z + .008), (.0185, .013, .026), .008)
        for i, (dx, dz) in enumerate(((-.0165, .020), (-.0058, .031), (.0058, .031), (.0165, .020))): E((x + dx, .0165, z + dz), (.0078, .0125, .0165), .0045); E((x + dx * 1.05, .0085, z + dz + .0165), (.0022, .0028, .0065), .003)          # toes and claws
        E((x, .008, z), (.014, .010, .014), .006)
    c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32))
    T([(0, .478, -.270, .022, .020), (0, .492, -.305, .0165, .0165), (0, .497, -.345, .0125, .0125), (0, .490, -.400, .0095, .0095), (0, .480, -.455, .0070, .0070), (0, .482, -.505, .0045, .0045), (0, .492, -.535, .003, .003)], .012)
    V, F, N = largest(*c.mesh(.7)); J = dict(pelvis=((0, .475, -.21), (0, .480, -.08)), spine1=((0, .480, -.08), (0, .475, .05)), spine3=((0, .475, .05), (0, .455, .18)), neck=((0, .455, .18), (0, .545, .265)), neck2=((0, .545, .265), (0, .632, .315)), head=((0, .632, .315), (0, .595, .51)), tail1=((0, .485, -.285), (0, .497, -.36)), tail2=((0, .497, -.36), (0, .482, -.45)), tail3=((0, .482, -.45), (0, .492, -.54)))
    for d, e in (('L', 1), ('R', -1)):
        for n, a, b in (('scap', (.035, .505, .105), (.055, .365, .205)), ('hum', (.055, .365, .205), (X, .290, .110)), ('rad', (X, .290, .110), (X, .100, .130)), ('can', (X, .100, .130), (X, .028, .150)), ('hoof', (X, .028, .150), (X, 0, .176)), ('fem', (.045, .425, -.205), (Y, .300, -.140)), ('tib', (Y, .300, -.140), (Y, .135, -.278)), ('mtt', (Y, .135, -.278), (Y, .028, -.250)), ('hhoof', (Y, .028, -.250), (Y, 0, -.224))): J[n + d] = (np.array(a) * [e, 1, 1], np.array(b) * [e, 1, 1])
        J['ear' + d] = ((e * .036, .668, .338), (e * .066, .600, .352))
    return V, F, N, J
def fur(V, T, N, F, r, n, L, width, lift=.35, seg=3, droop=.1):
    """tufts of hair all over, lying the way the coat lies; what makes the outline soft. L(points) gives the length, 0 for none"""
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); l = L(V[T].mean(1)); a = a * np.minimum(l / l.max(), 1) ** .5 * (l > .002); i = r.choice(len(T), n, p=a / a.sum()); b = r.dirichlet((1, 1, 1), n); mix = lambda A: (A[T[i]] * b[..., None]).sum(1); P, Nn = mix(V), nz(mix(N)); D = nz(nz(mix(F)) + Nn * lift * r.uniform(.5, 1.5, (n, 1)) + r.normal(0, .22, (n, 3))); return strips(P - Nn * .001, D, L(P) * r.uniform(.7, 1.3, n), r.uniform(*width, n), r, seg=seg, stiff=1 - droop, wave=.004, away=Nn), i
def hound(name, rough, seed=1, dyes=None, drop=True):
    """rough: long coat and a feathered tail; otherwise smooth"""
    V, T, N, J = dog(); r = np.random.default_rng(seed); V = V + N * (vnoise(V, 18, seed)[:, None] * .0016); fr = Frame(J, size=.36, paws=True); W = fr.weights(V, N, T=T, it=46, only=[b for b in fr.B if b[:3] != 'ear']); tr = cKDTree(V); near = lambda P: W[tr.query(P)[1]]; x, y, z = V.T; w = lambda *b: sum(W[:, fr.I[q + d]] for q in b for d in 'LR')
    leg = w('rad', 'can', 'hoof', 'tib', 'mtt', 'hhoof').clip(0, 1)[:, None]; hd = W[:, fr.I['head']][:, None]; tl = sum(W[:, fr.I[k]] for k in ('tail1', 'tail2', 'tail3')).clip(0, 1)[:, None]; F = np.array([0, -.35, -1.]) * (1 - leg) * (1 - hd) * (1 - tl) + np.array([0, -1, -.25]) * leg + np.array([0, .12, -1.]) * hd + np.array([0, 0, -1.]) * tl; F = F - N * (F * N).sum(1, keepdims=True)
    body = np.array([.30, .165, .070]); c = np.tile(body, (len(V), 1)) * (1 + .16 * vnoise(V, 8, seed + 3)[:, None]); c *= (1.1 - .42 * sm(.40, .52, y))[:, None]; nn = vnoise(V, 6, seed + 5, o=2); white = np.maximum.reduce([sm(.13, .08, y + .05 * nn), sm(.37, .31, y + .03 * nn) * (z > .05) * 1., sm(.02, .006, np.abs(x) + .008 * nn) * (z > .36) * (y > .58), sm(.45, .47, -z)]); c = c * (1 - white[:, None]) + white[:, None] * np.array([.56, .50, .41])
    nose = (z > .5015) & (y > .5945); ey = np.exp(-((np.abs(x) - .034) ** 2 + (y - .639) ** 2 + (z - .400) ** 2) / .00012); lip = np.exp(-((y - np.interp(z, [.415, .455, .508], [.603, .590, .5845])) / .0035) ** 2) * (z > .41); c = c * (1 - .8 * np.maximum(ey, lip)[:, None]) + .8 * np.maximum(ey, lip)[:, None] * np.array([.03, .022, .018]); c[nose] = (.022, .018, .017); claw = (y < .012) & (((z > .194) & (z < .21)) | ((z > -.2065) & (z < -.19))); c[claw] = (.07, .055, .045); hn = nose | claw
    P = [Piece('body', V, T, N, np.stack([z, y], 1), 'coat', W, c, tint=1, flow=np.where(hn[:, None], np.array([0, .3, 1.]), F), rough=np.where(nose, .05, .45 + .4 * rough))]; P[0].matv = np.where(hn, 11, 10); P[0].tinv = np.where(hn | (white > .5) | (ey > .5) | (lip > .5), 0, 1)
    for d, e in (('L', 1), ('R', -1)):
        if drop: a, t, n, u, ins = ear((e * .034, .672, .340), (e * .064, .592, .368), .024, open_=(-e * .9, -.1, .55), curl=.55)
        else: a, t, n, u, ins = ear((e * .028, .668, .335), (e * .052, .738, .330), .020, open_=(e * .45, .05, 1), curl=.9)
        we = np.zeros((len(a), len(fr.B))); g = sm(0, .3, u); we[:, fr.I['ear' + d]] = g; we[:, fr.I['head']] = 1 - g; P.append(Piece('ear' + d, a, t, n, np.stack([u, ins], 1), 'coat', we, body * np.where(ins[:, None], 1.25, .62), tint=1, flow=np.tile(nz(a[-1] - a[0]), (len(a), 1)), rough=.6))
        a, t, n, u = ball((e * .0295, .6395, .3965), .0092, (e * .62, .08, 1)); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('eye', a, t, n, u, 'eye', we, (.085, .042, .014)))
    ln = lambda Q: ((.010 + .030 * rough * sm(.24, .36, Q[:, 1]) * sm(.44, .36, Q[:, 2])) * (sm(.02, .06, Q[:, 1])) * (1 - .9 * sm(.40, .44, Q[:, 2]))) * rough + (.030 + .05 * rough) * sm(.29, .36, -Q[:, 2]) * (Q[:, 1] > .44) * (.4 + .6 * rough) + .016 * rough * sm(.30, .22, Q[:, 1]) * (Q[:, 1] > .08) * (Q[:, 2] < 0) * 1.
    (a, t, u, n, sid), i = fur(V, T, N, F, r, 6500 if rough else 500, ln, (.006, .013) if rough else (.003, .006), lift=.30 if rough else .16, droop=.25 if rough else .05); k = len(a) // len(i); cc = np.repeat(c[T[i, 0]] * np.exp(r.normal(0, .22, (len(i), 1))) * 1.05, k, 0); p = Piece('fur', a, t, n, u, 'hair', np.repeat(W[T[i, 0]], k, 0), cc, tint=1); p.tinv = np.repeat(P[0].tinv[T[i, 0]], k); P.append(p)
    if rough:          # a farm dog: shorter legs and neck, broader head and chest
        def shape(Q): Q = np.array(Q, float); X_, Y_, Z_ = Q.T; t = np.clip(((Q - [0, .46, .19]) @ [0, .17, .125]) / .0445, 0, 1) * (Z_ > .1); hd_ = sm(.8, 1., t); Q[:, 1] = np.where(Y_ < .30, Y_ * .80, Y_ - .06); Q += t[:, None] * np.array([0, -.050, -.040]); c_ = np.array([0, .63 - .11, .315 - .04]); Q = np.where(hd_[:, None] > 0, c_ + (Q - c_) * (1 + hd_[:, None] * np.array([.22, .14, .02])), Q); Q[:, 0] *= 1 + .12 * (1 - hd_) * sm(.2, .32, Y_); return Q
        for p_ in P: p_.bind = shape(p_.bind)
        J = {k_: tuple(shape(np.stack(v_))) for k_, v_ in J.items()}; fr = Frame(J, size=.32, paws=True)
    ft = dict(f=((0, 0, 0), 0, 0, (0, 0)), h=((.014, 0, .120), 0, -72, ())); tr_ = dict(up=dict(f=(-9, -20), h=()), flex=dict(f=(4, 10), h=()), lift=(.055, .045), load=3, bob=.004, fold=(62, 30))
    cl = [('walk', gait(fr, 40, .78, .58, WALK4, nod=3, sway=3., tail=14, tail0=-14, neck0=6, seed=seed, **tr_)[0], .78 / 1.15, 1.15), ('stand', idle(fr, 80, seed=seed, tail=10, head=9, wag=9, rest=False), 8.3, 0.), ('run', gait(fr, 24, 1.55, .30, dict(Lh=0., Rh=.10, Lf=.42, Rf=.54), nod=5, sway=1., arch=11, tail=5, tail0=-8, neck0=10, seed=seed, fly=.022, **{**tr_, 'lift': (.085, .075), 'bob': .0})[0], 1.55 / 4.6, 4.6),
          ('sniff', idle(fr, 90, seed=seed + 4, tail=8, head=7, wag=6, rest=False, neck0=82, low=.03, tilt=5.), 6.1, 0.), ('sit', idle(fr, 90, seed=seed + 8, tail=6, head=10, wag=7, rest=False, neck0=22, tilt=-38, low=.205 - .055 * rough, feet=ft, tail0=24), 9.7, 0.)]
    return fr, P, cl, dict(tall=.52 - .06 * rough, neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
def feathers(P, N, D, L, W, r, col, lace=.45, cup=.25):
    """leaves of horn: P roots, N off the skin, D the way they lie, L long, W half wide. Returns points, triangles, normals, uv, colours"""
    n = len(P); t = np.array([0, .30, .62, .86, 1.]); wd = np.array([.35, .88, 1., .72, .12]); S = nz(np.cross(D, N)); Q = np.cross(S, D); C = P[:, None] + D[:, None] * (t[None, :, None] * L[:, None, None]) - N[:, None] * ((t ** 2)[None, :, None] * L[:, None, None] * .10); X = np.stack([C + S[:, None] * (e * wd[None, :, None] * W[:, None, None]) - Q[:, None] * (abs(e) * cup * wd[None, :, None] * W[:, None, None]) for e in (-1, 0, 1)], 2).reshape(-1, 3); Nn = np.stack([nz(Q + S * e * .45) for e in (-1, 0, 1)], 1); Nn = np.broadcast_to(Nn[:, None], (n, 5, 3, 3)).reshape(-1, 3); i = np.arange(4)[:, None] * 3; f = np.concatenate([i + [0, 1, 3], i + [1, 4, 3], i + [1, 2, 4], i + [2, 5, 4]]); F = (f[None] + np.arange(n)[:, None, None] * 15).reshape(-1, 3); u = np.stack([np.broadcast_to(np.array([0, .5, 1.])[None, None], (n, 5, 3)), np.broadcast_to(t[None, :, None], (n, 5, 3))], -1).reshape(-1, 2); dark = 1 - lace * np.maximum(np.abs(u[:, 0] * 2 - 1) * sm(0, .5, u[:, 1]), sm(.6, 1, u[:, 1])); return X, F, Nn, u, np.repeat(col, 15, 0) * dark[:, None]
def hen(name, seed=1, dyes=None):
    """a hen of the country breed of the Arno valley: light body, yellow legs, large single comb falling to one side"""
    c = Clay((0, -.01, -.24), (.11, .44, .24), .0021); T_ = c.tube; E = c.ell
    T_([(0, .262, -.150, .010, .014, .012), (0, .245, -.115, .030, .030, .034), (0, .226, -.060, .055, .052, .060), (0, .212, -.005, .066, .064, .070), (0, .208, .045, .062, .062, .070), (0, .222, .090, .044, .050, .054), (0, .240, .110, .026, .030, .030)], .01); E((.050, .225, -.015), (.018, .036, .070), .02, ax=(.1, 1, 0))
    T_([(0, .240, .085, .038, .040, .042), (0, .285, .116, .026, .026, .028), (0, .322, .130, .0175, .018, .019), (0, .350, .138, .0150, .0155, .016)], .02); E((0, .356, .146), (.0140, .0150, .0200), .008); T_([(0, .3555, .158, .0070, .0060, .0060), (0, .3530, .171, .0048, .0045, .0045), (0, .3470, .183, .0012, .0012, .0020)], .003)
    T_([(.030, .185, .012, .026, .030), (.033, .150, .022, .020, .022), (.033, .118, -.004, .0105, .012), (.032, .104, -.012, .0062, .0066)], .012); T_([(.032, .110, -.012, .0058, .0062), (.032, .060, -.003, .0044, .0050), (.032, .020, .006, .0046, .0052), (.032, .010, .008, .0052, .0052)], .004)
    for a, l in ((-.45, .040), (0, .050), (.48, .040), (np.pi - .35, .022)): d = np.array([np.sin(a), 0, np.cos(a)]); o = np.array([.032, .0065, .008]); T_(np.array([[*o, .0046], [*(o + d * l * .5 + [0, .001, 0]), .0040], [*(o + d * l * .85), .0034], [*(o + d * l * 1.1 - [0, .003, 0]), .0010]]), .003)
    c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * c.h + c.lo[1]))[None, :, None].astype(np.float32)); V, T, N = largest(*c.mesh(.6)); J = dict(pelvis=((0, .215, -.06), (0, .215, 0)), spine3=((0, .215, 0), (0, .235, .08)), neck=((0, .238, .088), (0, .295, .120)), neck2=((0, .295, .120), (0, .340, .134)), head=((0, .340, .134), (0, .352, .18)), tail1=((0, .250, -.115), (0, .33, -.20)))
    for d, e in (('L', 1), ('R', -1)):
        for n, a, b in (('fem', (.028, .205, -.012), (.034, .155, .034)), ('tib', (.034, .155, .034), (.032, .107, -.012)), ('mtt', (.032, .107, -.012), (.032, .010, .008)), ('hhoof', (.032, .010, .008), (.032, 0, .048))): J[n + d] = (np.array(a) * [e, 1, 1], np.array(b) * [e, 1, 1])
    fr = Frame(J, size=.16, paws=True); W = fr.weights(V, N, T=T, it=16); r = np.random.default_rng(seed); x, y, z = V.T; near = lambda P, tr=cKDTree(V): W[tr.query(P)[1]]; body = np.array([.27, .115, .040]); head = W[:, fr.I['head']]
    shank = (y < .118) & (np.abs(z + .004) < .07); beak = (z > .160) & (y > .33); face = (head > .5) & ~beak & (y < .364) & (z > .138); cc = np.tile(body, (len(V), 1)); cc[shank] = (.42, .27, .07); cc[beak] = (.30, .20, .08); cc[face] = (.36, .035, .022); P = [Piece('body', V, T, N, np.stack([z, y], 1), 'coat', W, cc, tint=1, flow=np.where(shank[:, None], [0, 1., .1], [0, -.2, -1.]), rough=.6)]; P[0].matv = np.where(shank | beak | face, 11, 10); P[0].tinv = np.where(shank | beak | face, 0, 1)
    # comb and wattles
    q = Clay((0, .33, .10), (.03, .41, .20), .0012); q.tube([(0, .366, .128, .0018, .003), (0, .372, .142, .0020, .0045), (0, .369, .158, .0018, .004), (0, .362, .166, .0014, .003)], .002)
    for z_, l in ((.126, .010), (.135, .015), (.145, .017), (.154, .014), (.162, .009)): q.tube([(0, .370, z_, .0019, .0042), (0, .370 + l, z_ - .003, .0010, .0016)], .003)
    for e in (1,): q.ell((.0075, .3365, .158), (.0022, .0105, .0062), .002)
    a, t, n = q.mesh(.5); up_ = sm(.372, .388, a[:, 1]); a = a + np.stack([up_ * .006, -up_ * .003, 0 * up_], 1); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('comb', a, t, n, np.stack([a[:, 2], a[:, 1]], 1), 'horn', we, (.42, .030, .020), flow=np.tile([0, 1., 0], (len(a), 1)), rough=.3))
    for e in (1, -1): a, t, n, u = ball((e * .0125, .3585, .150), .0036, (e, .05, .25), 8); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('eye', a, t, n, u, 'eye', we, (.40, .16, .03)))
    # feathers: from the head back, each row over the next
    tri = V[T].mean(1); ok = (tri[:, 1] > .125) & ~face[T].any(1) & ~beak[T].any(1); ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) * ok; nk = sm(.25, .30, tri[:, 1]) * (tri[:, 2] > .05); i = r.choice(len(T), 1900, p=ar * (1 + 3. * nk) / (ar * (1 + 3. * nk)).sum()); p0, n0 = tri[i], nz(N[T[i, 0]]); k = nk[i]; D = np.array([0, -.25, -1.]) * (1 - k[:, None]) + np.array([0, -1., -.35]) * k[:, None]; D = nz(nz(D - n0 * (D * n0).sum(1, keepdims=True)) + n0 * (.14 + .22 * k[:, None]) + r.normal(0, .08, (len(i), 3))); wing = (np.abs(p0[:, 0]) > .045) & (p0[:, 1] > .20) & (p0[:, 2] < .05); L = np.where(k > .5, .022, np.where(wing, .042, .030)) * r.uniform(.8, 1.2, len(i)); wd = np.where(k > .5, .0042, np.where(wing, .0085, .0085)); col = body * np.exp(r.normal(0, .16, (len(i), 1))) * (1 + .5 * k[:, None] * np.array([1, .9, .6])) * (1 - .25 * wing[:, None]); a, t, n, u, cc = feathers(p0 - n0 * (.002 - .0015 * k[:, None]), n0, D, L, wd, r, col); P.append(Piece('feathers', a, t, n, u, 'coat', np.repeat(near(p0), 15, 0), cc, tint=1, flow=np.repeat(D, 15, 0), rough=.35))
    m = 13; s_ = np.linspace(-1, 1, m); p0 = np.stack([s_ * .012, .258 - .010 * np.abs(s_), np.full(m, -.118) + .004 * np.abs(s_)], 1); D = nz(np.stack([s_ * .30, .95 - .30 * np.abs(s_), -np.ones(m) * .85], 1)); n0 = nz(np.stack([np.sign(s_ + 1e-3) * (.4 + np.abs(s_)), np.full(m, .1), np.full(m, .25)], 1)); n0 = nz(n0 - D * (n0 * D).sum(1, keepdims=True)); a, t, n, u, cc = feathers(p0, n0, D, r.uniform(.105, .135, m), np.full(m, .0135), r, np.tile(np.array([.050, .042, .036]), (m, 1)), lace=.3); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['tail1']] = 1; P.append(Piece('tail', a, t, n, u, 'coat', we, cc, flow=np.repeat(D, 15, 0), rough=.25))
    hg = dict(up=dict(f=(), h=()), flex=dict(f=(), h=()), lift=(0, .035), load=0, bob=.002, fold=(0, 55), tail=2)
    return fr, P, [('walk', gait(fr, 24, .22, .62, dict(Lh=0., Rh=.5), nod=7, sway=4, seed=seed, **hg)[0], .22 / .34, .34), ('stand', idle(fr, 90, seed=seed, tail=2, head=16, rest=False), 7.3, 0.), ('peck', pecking(fr, 90, seed), 6.7, 0.)], dict(tall=.38, lods=((26000, .0012, 8000, 1), (9000, .004, 2600, 1), (2400, .03, 800, 1), (600, .1, 200, 1), (140, .3, 40, 1)), neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
def pecking(fr, n, seed):
    """head down, three or four pecks, up again to look round"""
    r = np.random.default_rng(seed + 5); base = idle(fr, n, seed=seed, tail=2, head=5, rest=False); out = []; o = np.radians; f = {k: (fr.toe[k], 0., 0., []) for k in fr.toe}
    for i in range(n):
        t = i / n; dn = sm(.08, .16, t) * (1 - sm(.62, .72, t)); pk = sum(np.exp(-((t - c) / .012) ** 2) for c in (.20, .27, .38, .44, .55)); a = dn * (1 - .22 * (1 - min(pk, 1))); yaw = 16 * np.sin(6.28 * t * 2) * dn + 25 * np.sin(6.28 * t + 1) * (1 - dn); rot = dict(pelvis=Rx(o(41 * a)), neck=Ry(o(yaw * .4)) @ Rx(o(70 * a)), neck2=Rx(o(26 * a)), head=Ry(o(yaw * .5)) @ Rx(o(-18 * a)), tail1=Rx(o(6 * a)))
        for dy in np.arange(0, -.09, -.001):
            m, miss = fr.pose(np.array([0, dy, 0.]), rot, f)
            if miss <= 0: break
        out.append(m)
    return np.stack(out)
def claws(c, x, z, k=1.):
    """a cloven hoof"""
    for e in (-1, 1): c.tube([(x + e * .025 * k, .088 * k, z - .022 * k, .027 * k, .036 * k, .036 * k), (x + e * .027 * k, .045 * k, z - .004 * k, .031 * k, .048 * k, .046 * k), (x + e * .026 * k, .004, z + .012 * k, .033 * k, .058 * k, .052 * k)], .006 * k, p=2.3)
    for e in (-1, 1): c.ell((x + e * .030 * k, .135 * k, z - .075 * k), (.014 * k, .020 * k, .014 * k), .012 * k)          # dew claws
def legs_(J, f, h):
    for d, e in (('L', 1), ('R', -1)):
        for n, a, b in [(k, f[i], f[i + 1]) for i, k in enumerate(('scap', 'hum', 'rad', 'can', 'pas', 'hoof'))] + [(k, h[i], h[i + 1]) for i, k in enumerate(('fem', 'tib', 'mtt', 'hpas', 'hhoof'))]: J[n + d] = (np.array(a) * [e, 1, 1], np.array(b) * [e, 1, 1])
    return J
def ox(h=.0075):
    c = Clay((0, -.02, -1.10), (.46, 1.75, 1.62), h); T = c.tube; E = c.ell; X, Y = .17, .17
    T([(0, 1.25, -.88, .06, .08, .10), (0, 1.21, -.79, .19, .22, .20), (0, 1.18, -.60, .260, .295, .27), (0, 1.13, -.35, .280, .330, .36), (0, 1.08, -.05, .335, .370, .42), (0, 1.05, .20, .325, .420, .44), (0, 1.07, .42, .265, .440, .42), (0, 1.08, .62, .205, .380, .36), (0, 1.08, .78, .13, .25, .26), (0, 1.08, .86, .06, .1, .1)], .06, p=2.25)
    T([(0, 1.455, .22, .035, .03), (0, 1.480, .38, .04, .045), (0, 1.455, .58, .045, .05), (0, 1.43, .75, .045, .04)], .10); T([(0, 1.440, -.74, .05, .03), (0, 1.445, -.45, .06, .03), (0, 1.435, -.1, .05, .025), (0, 1.440, .2, .04, .025)], .07)
    E((.195, 1.385, -.47), (.055, .045, .085), .09); E((.105, 1.295, -.835), (.045, .045, .050), .07)          # hook and pin bones
    T([(0, 1.12, .58, .165, .33, .34), (0, 1.22, .80, .125, .235, .27), (0, 1.325, .99, .098, .165, .20), (0, 1.41, 1.11, .085, .11, .15)], .08, p=2.1); T([(0, .74, .66, .022, .07), (0, .84, .83, .024, .11), (0, .99, .97, .022, .10), (0, 1.14, 1.10, .020, .05)], .06)          # neck, dewlap
    T([(0, 1.515, 1.105, .060, .045, .07), (0, 1.480, 1.165, .098, .062, .11), (0, 1.395, 1.235, .102, .068, .145), (0, 1.290, 1.305, .080, .062, .130), (0, 1.200, 1.370, .063, .056, .100), (0, 1.130, 1.425, .067, .054, .078), (0, 1.088, 1.458, .063, .044, .055), (0, 1.066, 1.470, .040, .030, .035)], .03, p=2.35)
    E((.085, 1.33, 1.16), (.028, .10, .085), .05, ax=(0, 1, -.5)); E((.100, 1.425, 1.230), (.018, .028, .042), .03, ax=(0, 1, .5)); E((.038, 1.108, 1.482), (.020, .024, .020), .02); E((.040, 1.100, 1.500), (.011, .016, .010), .008, cut=True); E((.1085, 1.392, 1.243), (.013, .016, .021), .012, cut=True); E((0, 1.052, 1.435), (.045, .022, .035), .02); T([(.066, 1.085, 1.400, .005), (.055, 1.066, 1.442, .006), (.025, 1.058, 1.474, .006), (0, 1.057, 1.480, .006)], .008, cut=True)
    E((.175, 1.240, .520), (.080, .265, .145), .10, ax=(-.25, 1, -.30)); E((.180, 1.010, .620), (.095, .175, .120), .08, ax=(0, 1, .55)); E((.195, .985, .455), (.080, .175, .120), .08); E((.07, .84, .72), (.08, .14, .10), .10)
    T([(X, .88, .505, .086, .100, .108), (X, .76, .500, .072, .080, .088), (X, .62, .505, .055, .058, .064), (X, .53, .512, .054, .054, .054), (X, .465, .512, .052, .054, .048), (X, .385, .507, .037, .039, .043), (X, .26, .505, .036, .038, .045), (X, .185, .507, .046, .044, .051), (X, .13, .527, .041, .039, .044), (X, .09, .545, .044, .042, .044)], .025)
    E((.155, 1.235, -.640), (.110, .175, .190), .10); E((.170, 1.040, -.580), (.112, .250, .190), .09, ax=(0, 1, -.35)); T([(.10, 1.25, -.80, .06, .05), (.125, 1.08, -.83, .075, .065), (.150, .90, -.80, .065, .065), (Y, .76, -.755, .035, .040)], .09); E((.195, .900, -.440), (.065, .080, .080), .07)
    T([(Y + .01, .950, -.510, .100, .115, .140), (Y + .005, .840, -.570, .078, .088, .112), (Y, .740, -.640, .057, .062, .076), (Y, .660, -.705, .045, .050, .056), (Y, .590, -.740, .046, .054, .050), (Y, .525, -.740, .045, .050, .046), (Y, .400, -.728, .034, .036, .043), (Y, .270, -.720, .034, .036, .046), (Y, .190, -.716, .046, .044, .051), (Y, .130, -.694, .041, .039, .044), (Y, .09, -.674, .044, .042, .044)], .025); T([(Y, .70, -.745, .014), (Y, .635, -.790, .022), (Y, .56, -.775, .018)], .04)
    claws(c, X, .560); claws(c, Y, -.655); c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32))
    T([(0, 1.440, -.79, .050, .035), (0, 1.420, -.875, .040, .034), (0, 1.300, -.930, .030, .028), (0, 1.05, -.935, .021, .021), (0, .80, -.930, .015, .015), (0, .62, -.930, .011, .011)], .03)
    J = dict(pelvis=((0, 1.30, -.50), (0, 1.32, -.20)), spine1=((0, 1.32, -.20), (0, 1.30, .12)), spine3=((0, 1.30, .12), (0, 1.24, .58)), neck=((0, 1.24, .58), (0, 1.36, .86)), neck2=((0, 1.36, .86), (0, 1.48, 1.08)), head=((0, 1.48, 1.08), (0, 1.08, 1.46)), tail1=((0, 1.41, -.86), (0, 1.15, -.935)), tail2=((0, 1.15, -.935), (0, .85, -.93)), tail3=((0, .85, -.93), (0, .45, -.93)))
    legs_(J, ((.13, 1.44, .42), (.18, 1.02, .70), (X, .885, .485), (X, .495, .512), (X, .185, .507), (X, .08, .550), (X, 0, .628)), ((.15, 1.17, -.60), (.185, .900, -.455), (Y, .610, -.745), (Y, .190, -.716), (Y, .08, -.665), (Y, 0, -.587))); return (*largest(*c.mesh()), J)
def sow(h=.0055):
    c = Clay((0, -.02, -.66), (.26, .80, 1.06), h); T = c.tube; E = c.ell; X, Y = .105, .105
    T([(0, .515, -.545, .04, .06, .06), (0, .500, -.48, .125, .155, .14), (0, .490, -.32, .160, .205, .18), (0, .465, -.05, .188, .225, .24), (0, .460, .20, .182, .230, .225), (0, .470, .38, .158, .215, .20), (0, .480, .52, .115, .16, .15), (0, .485, .60, .05, .08, .08)], .05, p=2.15)
    T([(0, .480, .38, .145, .195, .17), (0, .495, .56, .118, .155, .145), (0, .505, .68, .092, .110, .12)], .06); T([(0, .560, .645, .070, .055, .08), (0, .515, .735, .088, .070, .115), (0, .445, .815, .070, .055, .098), (0, .375, .895, .048, .042, .066), (0, .320, .965, .037, .034, .044), (0, .293, 1.000, .036, .033, .035)], .03, p=2.25)
    E((0, .288, 1.006), (.038, .035, .012), .008, ax=(0, 1, .35)); E((.014, .289, 1.021), (.0075, .009, .009), .004, cut=True); E((.070, .440, .745), (.030, .055, .060), .05); E((.0755, .492, .790), (.008, .010, .012), .008, cut=True); E((.066, .512, .785), (.016, .010, .026), .02); T([(.050, .362, .855, .004), (.040, .318, .925, .005), (.020, .284, .975, .005), (0, .281, .985, .005)], .008, cut=True)
    E((.120, .440, .390), (.062, .170, .100), .07, ax=(-.1, 1, -.2)); E((.115, .340, .400), (.052, .090, .080), .05); E((.105, .440, -.380), (.080, .165, .140), .07, ax=(0, 1, -.15)); E((.130, .345, -.290), (.040, .055, .055), .05)
    for z in (-.25, -.14, -.02, .10, .22): E((.062, .232 + .05 * abs(z), z), (.013, .018, .014), .02)          # teats
    T([(X, .330, .375, .052, .064, .068), (X, .260, .372, .038, .044, .046), (X, .205, .376, .030, .032, .033), (X, .170, .376, .030, .031, .030), (X, .115, .374, .0225, .024, .026), (X, .075, .376, .0265, .026, .029), (X, .045, .388, .025, .025, .026)], .018); T([(Y, .350, -.370, .066, .080, .095), (Y, .275, -.415, .042, .050, .058), (Y, .215, -.462, .028, .032, .034), (Y, .178, -.474, .029, .033, .031), (Y, .115, -.466, .0225, .024, .027), (Y, .075, -.460, .0265, .026, .029), (Y, .045, -.448, .025, .025, .026)], .018)
    claws(c, X, .398, .56); claws(c, Y, -.438, .56); c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32)); T([(0, .590, -.525, .018), (0, .585, -.570, .013), (0, .545, -.600, .010), (0, .480, -.605, .008), (0, .420, -.600, .006), (0, .385, -.595, .005)], .014)
    J = dict(pelvis=((0, .55, -.32), (0, .56, -.10)), spine1=((0, .56, -.10), (0, .56, .12)), spine3=((0, .56, .12), (0, .54, .40)), neck=((0, .54, .40), (0, .55, .54)), neck2=((0, .55, .54), (0, .56, .65)), head=((0, .56, .65), (0, .30, 1.0)), tail1=((0, .59, -.54), (0, .56, -.59)), tail2=((0, .56, -.59), (0, .48, -.60)), tail3=((0, .48, -.60), (0, .38, -.60)))
    legs_(J, ((.08, .62, .32), (.115, .39, .45), (X, .325, .365), (X, .188, .376), (X, .080, .375), (X, .040, .392), (X, 0, .428)), ((.10, .47, -.36), (.125, .350, -.275), (Y, .192, -.474), (Y, .080, -.461), (Y, .040, -.444), (Y, 0, -.408))); return (*largest(*c.mesh(.7)), J)
def cattle(name, kind, seed=1, dyes=None):
    V, T, N, J = dict(ox=ox, sow=sow)[kind](); z_ = dict(ox=1.05, sow=.48)[kind]; r = np.random.default_rng(seed); J = dict(J); isx = kind == 'ox'
    for d, e in (('L', 1), ('R', -1)): J['ear' + d] = ((e * .100, 1.455, 1.110), (e * .275, 1.435, 1.080)) if isx else ((e * .055, .605, .695), (e * .112, .455, .860))
    fr = Frame(J, size=z_); V = V + N * (vnoise(V, 5 / z_, seed)[:, None] * .005 * z_ + vnoise(V, 20 / z_, seed + 1)[:, None] * .0012 * z_); W = fr.weights(V, N, T=T, it=34, barrel=.25, only=[b for b in fr.B if b[:3] != 'ear']); tr = cKDTree(V); near = lambda P: W[tr.query(P)[1]]; x, y, z = V.T; w = lambda *b: sum(W[:, fr.I[q + d]] for q in b for d in 'LR').clip(0, 1)
    leg = w('rad', 'can', 'pas', 'hoof', 'tib', 'mtt', 'hpas', 'hhoof')[:, None]; hd = W[:, fr.I['head']][:, None]; F = np.array([0, -.35, -1.]) * (1 - leg) * (1 - hd) + np.array([0, -1, -.15]) * leg + np.array([0, .8, -.9]) * hd; F = F - N * (F * N).sum(1, keepdims=True); hoof = y < .078 * (1. if isx else .56)
    if isx: c = np.tile([.47, .44, .385], (len(V), 1)) * (1 + .07 * vnoise(V, 3, 3)[:, None]); sh = np.maximum(sm(.9, .5, y) * .25, .30 * sm(.5, .9, z) * sm(1.45, 1., y)); c = c * (1 - sh[:, None]) + sh[:, None] * np.array([.24, .225, .21]); nose = sm(1.145, 1.105, y) * (z > 1.3); ey = np.exp(-((np.abs(x) - .105) ** 2 + (y - 1.392) ** 2 + (z - 1.24) ** 2) / .0012); dk = np.maximum(nose, ey * .9)[:, None]; c = c * (1 - dk) + dk * np.array([.030, .027, .026]); wet = nose > .6; earth = sm(.55, .0, y)[:, None] * .5; c = c * (1 - earth) + earth * np.array([.27, .20, .13])
    else: b = sm(.19, .225, z + .025 * vnoise(V, 7, 4)) * sm(.455, .42, z + .025 * vnoise(V, 7, 5)) * (1 - hd[:, 0]); c = np.tile([.030, .027, .027], (len(V), 1)) * (1 - b[:, None]) + b[:, None] * np.array([.50, .40, .33]); nose = (z > .992).astype(float); ey = nose * 0; c = c * (1 - nose[:, None]) + nose[:, None] * np.array([.12, .07, .06]); wet = nose > .5; earth = (sm(.40, .05, y) * .7 + .25 * np.clip(vnoise(V, 6, 6), 0, 1))[:, None]; c = c * (1 - earth) + earth * np.array([.20, .145, .095])
    hn = hoof | wet; c[hoof] = np.array([.055, .048, .042]); P = [Piece('body', V, T, N, np.stack([z, y], 1), 'coat', W, c, tint=1, flow=np.where(hn[:, None], [0, -1., .3], F), rough=np.where(wet, .1, .6))]; P[0].matv = np.where(hn, 11, 10); P[0].tinv = np.where(hn | (ey > .5), 0, 1)
    for d, e in (('L', 1), ('R', -1)):
        a0, b0 = J['ear' + d]; a, t, n, u, ins = ear(a0, b0, .052 if isx else .068, open_=(0, -.25, 1) if isx else (-e * .8, -.6, -.1), curl=.85 if isx else .5); we = np.zeros((len(a), len(fr.B))); g = sm(0, .25, u); we[:, fr.I['ear' + d]] = g; we[:, fr.I['head']] = 1 - g; cc = np.where(ins[:, None], [.36, .27, .22], [.42, .39, .34]) if isx else np.tile([.030, .027, .027], (len(a), 1)); P.append(Piece('ear' + d, a, t, n, np.stack([u, ins], 1), 'coat', we, cc, tint=1, flow=np.tile(nz(a[-1] - a[0]), (len(a), 1)), rough=.7))
        a, t, n, u = ball(*(((e * .091, 1.3935, 1.2415), .0235, (e, .05, .35)) if isx else ((e * .0685, .4925, .788), .0098, (e, .05, .55)))); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('eye', a, t, n, u, 'eye', we, (.045, .026, .014)))
        if isx: q = Clay((-.5, 1.40, 1.0), (.5, 2.0, 1.4), .006); k = r.uniform(.94, 1.06); q.lo = np.array([0., 1.40, 1.0]); q.tube(np.array([(.055, 1.512, 1.115, .034), (.120, 1.525, 1.118, .033), (.215, 1.550, 1.135, .029), (.300, 1.620, 1.180, .024), (.335 * k, 1.720, 1.215, .018), (.320 * k, 1.810, 1.205, .011), (.290 * k, 1.870, 1.175, .004)]), .004); a, t, n = q.mesh(.5); m = a[:, 0] > .02; kp = m[t].all(1); ix = np.cumsum(m) - 1; a, n, t = a[m], n[m], ix[t[kp]]; a = a * [e, 1, 1]; n = n * [e, 1, 1]; t = t if e > 0 else t[:, ::-1]; we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; tip = sm(1.66, 1.80, a[:, 1])[:, None]; P.append(Piece('horn', a, t, n, np.stack([a[:, 0], a[:, 1]], 1), 'horn', we, np.array([.40, .33, .22]) * (1 - tip) + tip * np.array([.030, .027, .025]), flow=nz(np.stack([e * np.interp(a[:, 1], [1.5, 1.6, 1.75, 1.87], [1, .6, 0, -.4]), np.interp(a[:, 1], [1.5, 1.6, 1.75], [.1, .8, 1]), np.full(len(a), .2)], 1)), rough=.25))
    if isx: n_ = 260; a_ = r.uniform(0, 6.28, n_); y0 = .78 - .20 * r.random(n_); R0 = np.stack([np.sin(a_) * .012, y0, -.930 + np.cos(a_) * .012], 1); st = strips(R0, np.stack([np.sin(a_) * .4, -np.ones(n_), np.cos(a_) * .4], 1), r.uniform(.18, .34, n_), r.uniform(.010, .018, n_), r, seg=8, wave=.008, stiff=.7, away=np.stack([np.sin(a_), 0 * a_, np.cos(a_)], 1)); P.append(Piece('tail', st[0], st[1], st[3], st[2], 'hair', fr.weights(st[0], None, it=0, only=('tail1', 'tail2', 'tail3'), soft=.05), (.028, .025, .024)))
    ln = (lambda Q: .055 * sm(1.44, 1.50, Q[:, 1]) * (np.abs(Q[:, 0]) < .07) * (Q[:, 2] > 1.08) + 1e-4) if isx else (lambda Q: (.022 + .020 * sm(.60, .68, Q[:, 1])) * (Q[:, 1] > .10) * (Q[:, 2] < .88)); (a, t, u, n, sid), i = fur(V, T, N, F, r, 160 if isx else 2600, ln, (.008, .014) if isx else (.0025, .0055), lift=.5 if isx else .22, droop=.3 if isx else .05); k = len(a) // len(i); cc = np.repeat(c[T[i, 0]] * np.exp(r.normal(0, .2, (len(i), 1))), k, 0); p = Piece('fur', a, t, n, u, 'hair', np.repeat(W[T[i, 0]], k, 0), cc, tint=1); P.append(p)
    g = gait(fr, 60, 1.45, .66, dict(Lh=0., Lf=.24, Rh=.5, Rf=.74), nod=2, sway=1.6, neck0=10, seed=seed)[0] if isx else gait(fr, 36, .62, .64, WALK4, lift=(.04, .035), nod=2, sway=2.5, bob=.004, tail=12, seed=seed)[0]
    return fr, P, [('walk', g, (1.45 / .85) if isx else .62 / .72, .85 if isx else .72), ('stand', idle(fr, 100, seed=seed, tail=16 if isx else 20, head=5, neck0=8 if isx else 0), 12.7 if isx else 7.9, 0.)] + ([] if isx else [('sniff', idle(fr, 90, seed=seed + 2, tail=20, head=6, rest=False, neck0=17, tilt=3, low=.012), 5.3, 0.)]), dict(tall=1.5 if isx else .72, neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
def lion(name, seed=1, mane=True, dyes=None, h=.0075):
    """one of the lions the Republic kept behind the palace; seen from above, so no work on teeth or tongue"""
    c = Clay((0, -.02, -1.12), (.30, 1.30, 1.22), h); T_ = c.tube; E = c.ell; X, Y = .13, .125; r = np.random.default_rng(seed)
    T_([(0, .88, -.74, .05, .07, .07), (0, .86, -.64, .145, .165, .17), (0, .85, -.42, .165, .175, .175), (0, .83, -.10, .180, .185, .20), (0, .81, .20, .200, .215, .235), (0, .82, .42, .170, .22, .21), (0, .83, .58, .11, .16, .15)], .05, p=2.1); T_([(0, .87, .40, .135, .17, .16), (0, .96, .62, .112, .14, .145), (0, 1.03, .78, .10, .11, .125)], .06); T_([(.06, 1.03, .22, .04, .05), (.065, 1.03, .36, .045, .06)], .07)
    T_([(0, 1.10, .77, .085, .065, .10), (0, 1.095, .87, .122, .080, .125), (0, 1.045, .98, .104, .072, .115), (0, .995, 1.07, .076, .058, .082), (0, .975, 1.125, .060, .045, .062)], .03, p=2.2); E((0, 1.018, 1.140), (.028, .018, .016), .012); E((.030, .985, 1.118), (.036, .034, .036), .02); E((0, .930, 1.085), (.035, .024, .045), .02); E((.060, 1.082, 1.018), (.016, .013, .018), .012, cut=True)
    E((.130, .86, .36), (.07, .22, .12), .08, ax=(-.1, 1, .25)); E((.135, .66, .42), (.065, .15, .09), .06, ax=(0, 1, -.35)); E((.130, .88, -.52), (.085, .16, .17), .07); E((.140, .70, -.48), (.085, .20, .15), .06, ax=(0, 1, -.4)); E((.145, .56, -.37), (.055, .07, .07), .06)
    T_([(X, .60, .31, .078, .095, .105), (X, .46, .285, .062, .066, .074), (X, .31, .300, .048, .050, .052), (X, .19, .318, .046, .047, .046), (X, .10, .340, .043, .043, .045)], .03); T_([(Y + .01, .60, -.45, .078, .095, .115), (Y + .005, .45, -.545, .052, .058, .070), (Y, .33, -.655, .038, .042, .046), (Y, .27, -.685, .040, .046, .042), (Y, .15, -.650, .036, .037, .040), (Y, .07, -.620, .038, .038, .040)], .03)
    for x, z in ((X, .375), (Y, -.580)):
        E((x, .050, z), (.055, .048, .070), .03); [E((x + dx, .036, z + dz), (.021, .034, .042), .010) for dx, dz in ((-.040, .045), (-.014, .066), (.014, .066), (.040, .045))]
    c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32)); T_([(0, .94, -.72, .042), (0, .88, -.82, .030), (0, .68, -.91, .022), (0, .45, -.95, .018), (0, .33, -1.02, .015)], .04)
    V, T, N = largest(*c.mesh()); J = dict(pelvis=((0, .92, -.50), (0, .92, -.20)), spine1=((0, .92, -.20), (0, .92, .10)), spine3=((0, .92, .10), (0, .92, .40)), neck=((0, .92, .42), (0, .99, .62)), neck2=((0, .99, .62), (0, 1.07, .78)), head=((0, 1.07, .78), (0, .98, 1.12)), tail1=((0, .92, -.74), (0, .82, -.86)), tail2=((0, .82, -.86), (0, .57, -.93)), tail3=((0, .57, -.93), (0, .32, -1.03)))
    for d, e in (('L', 1), ('R', -1)):
        for n, a, b in (('scap', (.08, 1.02, .28), (.13, .72, .47)), ('hum', (.13, .72, .47), (X, .535, .265)), ('rad', (X, .535, .265), (X, .175, .318)), ('can', (X, .175, .318), (X, .055, .370)), ('hoof', (X, .055, .370), (X, 0, .45)), ('fem', (.11, .86, -.52), (.14, .555, -.375)), ('tib', (.14, .555, -.375), (Y, .285, -.685)), ('mtt', (Y, .285, -.685), (Y, .06, -.600)), ('hhoof', (Y, .06, -.600), (Y, 0, -.505))): J[n + d] = (np.array(a) * [e, 1, 1], np.array(b) * [e, 1, 1])
    fr = Frame(J, size=.72, paws=True); W = fr.weights(V, N, T=T, it=34); x, y, z = V.T; near = lambda P, tr=cKDTree(V): W[tr.query(P)[1]]; hd = W[:, fr.I['head']][:, None]; lg = sum(W[:, fr.I[k + d]] for k in ('rad', 'can', 'hoof', 'tib', 'mtt', 'hhoof') for d in 'LR').clip(0, 1)[:, None]; F = np.array([0, -.3, -1.]) * (1 - hd) * (1 - lg) + np.array([0, -1, -.2]) * lg + np.array([0, .3, -1.]) * hd; F = F - N * (F * N).sum(1, keepdims=True)
    c_ = np.tile([.36, .235, .115], (len(V), 1)) * (1 + .12 * vnoise(V, 4, seed)[:, None]); pl = sm(.72, .60, y)[:, None] * .45; c_ = c_ * (1 - pl) + pl * np.array([.48, .38, .26]); nose = (z > 1.13) & (y > 1.0); c_[nose] = (.10, .045, .038); P = [Piece('body', V, T, N, np.stack([z, y], 1), 'coat', W, c_, tint=1, flow=F, rough=.5)]; P[0].matv = np.where(nose, 11, 10); P[0].tinv = np.where(nose, 0, 1)
    for e in (1, -1):
        a, t, n, u, ins = ear((e * .075, 1.150, .845), (e * .120, 1.225, .850), .042, open_=(e * .4, 0, 1), curl=.8); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('ear', a, t, n, np.stack([u, ins], 1), 'coat', we, np.where(ins[:, None], [.42, .33, .23], [.16, .10, .06]), tint=1, flow=np.tile([0., 1, 0], (len(a), 1)), rough=.8)); a, t, n, u = ball((e * .053, 1.077, 1.006), .0165, (e * .5, .1, 1), 10); we = np.zeros((len(a), len(fr.B))); we[:, fr.I['head']] = 1; P.append(Piece('eye', a, t, n, u, 'eye', we, (.35, .19, .045)))
    ln = lambda Q: (.0005 + .016 * (Q[:, 1] < .66) * (Q[:, 1] > .50) * (np.abs(Q[:, 2]) < .5) + (.17 * np.maximum(sm(.28, .48, Q[:, 2]) * sm(1.03, .90, Q[:, 2]), 0) * sm(.58, .72, Q[:, 1]) if mane else 0)) * (Q[:, 1] > .2); (a, t, u, n, sid), i = fur(V, T, N, F + np.array([0, -.5, 0]) * (z > .3)[:, None], r, 5200 if mane else 600, ln, (.010, .022), lift=.45, droop=.35, seg=4); k = len(a) // len(i); mn = (ln(V[T[i]].mean(1)) > .06)[:, None]; cc = np.where(mn, np.array([.105, .055, .024]), c_[T[i, 0]]) * np.exp(r.normal(0, .25, (len(i), 1))); P.append(Piece('mane', a, t, n, u, 'hair', np.repeat(W[T[i, 0]], k, 0), np.repeat(cc, k, 0), tint=1))
    n_ = 120; a_ = r.uniform(0, 6.28, n_); R0 = np.stack([np.sin(a_) * .012, r.uniform(.33, .40, n_), -1.0 + np.cos(a_) * .01], 1); st = strips(R0, np.stack([np.sin(a_) * .5, -.6 * np.ones(n_), -.6 + np.cos(a_) * .4], 1), r.uniform(.07, .13, n_), r.uniform(.008, .014, n_), r, seg=4, away=np.stack([np.sin(a_), 0 * a_, np.cos(a_)], 1)); P.append(Piece('tuft', st[0], st[1], st[3], st[2], 'hair', fr.weights(st[0], None, it=0, only=('tail3',), soft=.05), (.035, .022, .014)))
    ly = dict(f=((.02, 0, .30), 0, -58, (0, 0)), h=((.05, 0, .30), 0, -66, ())); g = gait(fr, 56, 1.22, .64, WALK4, up=dict(f=(-9, -20), h=()), flex=dict(f=(4, 10), h=()), lift=(.07, .06), load=3, fold=(50, 28), nod=3, sway=2.5, neck0=12, tail=10, seed=seed)[0]
    return fr, P, [('walk', g, 1.22 / .82, .82), ('stand', idle(fr, 90, seed=seed, tail=12, head=7, rest=False, neck0=8), 11.3, 0.), ('lie', idle(fr, 90, seed=seed + 3, tail=6, head=7, rest=False, low=.50, feet=ly, tail0=42, neck0=-6), 14.1, 0.)], dict(tall=1.1, lods=((40000, .0012, 16000, 1), (14000, .004, 5200, 1), (4200, .03, 1500, 1), (900, .1, 320, 1), (200, .3, 60, 1)), neck=J['neck'][0], dyes=dyes or [[[1, 1, 1]] * 3])
def preview(name, out, views=((0, .0, 90), (0, .25, 90), (0, .5, 40), (1, .2, 25)), box=(-1.6, -.05, 1.3, 2.05), cols=3, size=(560, 430), made=None):
    """a quick picture on the processor, colours without the fine coat: views = (clip, part of its loop, turn)"""
    from core import look; from PIL import Image; fr, P, cl, _ = made or BEASTS[name](); ims = []
    for c, t, yaw in views:
        M = cl[c][1]; M = M[int(t * len(M)) % len(M)]; q = []
        for p in P: k = p.W.sum(1, keepdims=True); B = np.einsum('nb,bij->nij', p.W / k, M); q.append((np.einsum('nij,nj->ni', B, np.c_[p.bind, np.ones(p.n)]), p.T, p.col, None))
        ims.append(look(q, yaw=yaw, size=size, box=box, ss=2))
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    Image.fromarray(np.concatenate([np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)])).save(out)
DY = lambda *r: [[list(c), [1, 1, 1], [1, 1, 1]] for c in r]
BEASTS = dict(lion=lambda: lion('lion', 4), lioness=lambda: lion('lioness', 7, mane=False), ox=lambda: cattle('ox', 'ox', 3, DY((1, 1, 1), (.72, .70, .68), (.92, .84, .74))), sow=lambda: cattle('sow', 'sow', 6), hen=lambda: hen('hen', 2, DY((1, 1, 1), (.12, .16, .25), (2.3, 4.6, 9.), (.5, .55, .7), (1.5, 1.7, 1.6))), dog=lambda: hound('dog', 0., 4, DY((1, 1, 1), (.16, .14, .16), (1.5, 1.7, 1.9), (.55, .42, .36))), dog2=lambda: hound('dog2', 1., 9, DY((.55, .55, .6), (1, 1, 1), (1.4, 1.75, 2.3)), drop=False), horse=lambda: equine('horse', False, ('saddle_0',), seed=3, dyes=DY((1, 1, 1), (1.75, 1.35, 1.05), (.42, .44, .50), (1.25, 1.05, .9))), horse2=lambda: equine('horse2', False, ('saddle_2',), seed=8, dyes=DY((.5, .5, .55), (1.5, 1.2, .95), (1, 1, 1))), mule=lambda: equine('mule', True, ('pack_0', 'load_sacks_0'), seed=5, dyes=DY((1, 1, 1), (1.6, 1.6, 1.7), (.7, .68, .7))), mule2=lambda: equine('mule2', True, ('pack_1', 'load_baskets_0'), seed=12, dyes=DY((1.3, 1.2, 1.1), (.8, .8, .8), (2.1, 2.2, 2.4))), mule3=lambda: equine('mule3', True, ('pack_0', 'load_wood_0'), seed=17, dyes=DY((1, 1, 1), (1.5, 1.4, 1.3))), donkey=lambda: equine('donkey', True, ('pack_1', 'load_baskets_1'), seed=23, ass=True, dyes=DY((1, 1, 1), (.62, .50, .42), (1.35, 1.35, 1.38))), donkey2=lambda: equine('donkey2', True, ('pack_0', 'load_wood_1'), seed=31, ass=True, dyes=DY((.85, .74, .64), (1.1, 1.1, 1.12), (.45, .38, .34))))
if __name__ == '__main__':
    import sys, time
    if sys.argv[1] == '--look':
        t = time.time(); n = sys.argv[2]; sm_ = n[:3] == 'dog'
        if n in ('ox', 'sow', 'lion', 'lioness'): preview(n, sys.argv[3], [(0, .1, 90), (0, .35, 90), (1, 0, 90), (1, .3, 30), (1, .3, 0), (1 if n == 'ox' else 2, .6, 60 if n[:4] == 'lion' else 150)], (-1.75, -.03, 1.25, 2.2) if n == 'ox' else (-1.3, -.03, 1.15, 1.5) if n[:4] == 'lion' else (-1.15, -.02, .75, 1.1)); sys.exit()
        if n == 'hen': preview(n, sys.argv[3], [(0, t_, 90) for t_ in (0, .25, .5)] + [(1, 0, 90), (2, .27, 90), (2, .9, 60), (1, 0, 20), (1, .5, 200), (2, .27, 30)], (-.30, -.02, .28, .43)); sys.exit()
        preview(n, sys.argv[3], *(([(0, t_, 90) for t_ in (0, .125, .25, .375, .5, .625)] + [(2, t_, 90) for t_ in (0, .17, .33, .5, .67, .83)] + [(1, .1, 90), (3, .3, 90), (4, .2, 90), (1, .1, 30), (4, .4, 30), (1, .5, 160)], (-.72, -.03, .62, .86)) if sm_ else ())); print(time.time() - t); sys.exit()
    for n in sys.argv[1:] or BEASTS: t = time.time(); pack_beast(n, *BEASTS[n]()); print(n, round(time.time() - t), 's', flush=True)
