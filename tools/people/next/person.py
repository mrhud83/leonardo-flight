"""One person: body, clothes dropped and shaken by the solver in each movement, hair, small things. Result: one mesh with bones and a few correction shapes per movement."""
import numpy as np, subprocess, json, os, time
from scipy.spatial import cKDTree
import scipy.sparse as sp
from anim import *; from wear import *; from mesh import part; import skin as SK; from core import HERE, CACHE
MAT = dict(head=0, hand=1, skin=2, eye=3, cloth=4, leather=5, metal=6, straw=7, hair=8, lash=9)
FAB = dict(wool=0, felt=1, linen=2, coarse=3, leather=4, knit=5, twill=6)
RUN = BONES; NR = len(RUN); FOLD = np.zeros((len(ALL), NR)); 
for b in ALL: FOLD[BI[b], RUN.index(b) if b in RUN else RUN.index('hand' + b[-1])] = 1
FINE = not os.environ.get('NOFINE'); TB = tri(base()['Q'][base()['G']['body']]); WB = weights()[:13380]
def ring_order(edges):
    """border edges -> loops of points"""
    nx = {}
    for a, b in edges: nx.setdefault(a, []).append(b); nx.setdefault(b, []).append(a)
    out, seen = [], set()
    for s in nx:
        if s in seen: continue
        l = [s]; seen.add(s)
        while True:
            c = [q for q in nx[l[-1]] if q not in seen]
            if not c: break
            l.append(c[0]); seen.add(c[0])
        out.append(l)
    return out
def adjacency(n, T): i = np.r_[T[:, 0], T[:, 1], T[:, 2]]; j = np.r_[T[:, 1], T[:, 2], T[:, 0]]; A = sp.csr_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), (n, n)); A.data[:] = 1; return A
def cutmesh(T, F, arr):
    """keeps what has F > 0, cut exactly along the edge"""
    ve, r1, r2, mx, TT = {}, [], [], [], []
    def vert(i, j=None):
        key = (i, i) if j is None else (min(i, j), max(i, j))
        if key not in ve: ve[key] = len(r1); a, b = key; r1.append(a); r2.append(b); mx.append(0. if j is None else F[a] / (F[a] - F[b]))
        return ve[key]
    for t in T:
        f = F[t]
        if (f <= 0).all(): continue
        if (f > 0).all(): TT.append([vert(i) for i in t]); continue
        pl = []
        for q in range(3):
            i, j = t[q], t[(q + 1) % 3]
            if F[i] > 0: pl.append(vert(i))
            if (F[i] > 0) != (F[j] > 0): pl.append(vert(i, j))
        TT += [[pl[0], pl[q], pl[q + 1]] for q in range(1, len(pl) - 1)]
    m = np.array(mx)[:, None]; r1, r2 = np.array(r1), np.array(r2); return np.array(TT), ((r1, r2, m) if arr is None else [a[r1] * (1 - m) + a[r2] * m for a in arr])
def cutindex(T, F): return cutmesh(T, F, None)
class Part:
    """a piece of the finished mesh. src: 'bind' points fixed to bones, or 'sim' points that come from the solver"""
    def __init__(s, name, T, uv, mat, fab=0, tint=0, col=None, W=None, bind=None, lin=None, trans=0., **k): s.name, s.T, s.uv, s.mat, s.fab, s.tint, s.W, s.bind, s.lin, s.trans = name, np.asarray(T, int), np.asarray(uv, float), mat, fab, tint, W, bind, lin, trans; s.n = len(uv); s.col = np.ones((s.n, 3)) if col is None else np.broadcast_to(np.asarray(col, float), (s.n, 3)).copy(); s.dirt = np.zeros(s.n); s.seam = np.ones(s.n); s.hem = np.ones(s.n); s.N = None; s.sim = None; s.g = None; s.__dict__.update(k)
def laced(V):
    """the stiffened, laced bodice of the time: one smooth closed front, whatever is under it"""
    V = V.copy(); X = V[:13380]; N = normals(X, TB); w = WB[:, [BI['spine2'], BI['spine3'], BI['spine1']]].sum(1); H = skeleton(V)[0]; y0, y1 = H['spine1'][1], H['uarmL'][1]; m = np.clip((w - .35) / .4, 0, 1) * np.clip((X[:, 1] - y0) / .06, 0, 1) * np.clip((y1 + .01 - X[:, 1]) / .05, 0, 1) * np.clip((X[:, 2] - H['spine3'][2] - .02) / .05, 0, 1); g = np.cross(X[TB[:, 1]] - X[TB[:, 0]], X[TB[:, 2]] - X[TB[:, 0]]); ar = np.zeros(13380); [np.add.at(ar, TB[:, c], np.linalg.norm(g, axis=1)) for c in range(3)]
    src = np.where((w > .3) & (N[:, 2] > .15) & (X[:, 2] > H['spine3'][2]))[0]; i = np.where(m > 0)[0]; P = X[src]; z = np.zeros(len(i))
    for q in range(0, len(i), 500): d = X[i[q:q + 500], None, :2] - P[None, :, :2]; k = np.exp(-(d[:, :, 0] ** 2 / .052 ** 2 + d[:, :, 1] ** 2 / .040 ** 2) / 2) * ar[src]; z[q:q + 500] = (k * P[:, 2]).sum(1) / k.sum(1)
    near = np.clip(1 - np.abs(X[i, 0]) / .15, 0, 1) ** .4; V[i, 2] += (z + .004 * near - X[i, 2]) * m[i]; return V          # a smooth panel: the height of the front, averaged over a hand's breadth
class Person:
    def __init__(s, spec, seed): s.spec, s.seed = spec, seed; s.rng = np.random.default_rng(seed); s.V = shape(spec['body']); s.V = laced(s.V) if spec['body'].get('sex', 1) < .5 else s.V; s.sk = Skel(s.V); s.fit = Fit(s.sk); s.parts = []; s.garments = []; s.VB = s.V[:13380]; s.NB = normals(s.VB, TB); s.hairparts = []; s.tree = Tree(s.VB, TB)
    # ---- weights for things that lie on the body
    def wnear(s, X, only=None, smooth=None, k=8):
        P = s.VB; W = WB; 
        if only is not None: ok = W[:, [BI[b] for b in only]].sum(1) > .5; P, W = P[ok], W[ok]
        d, i = cKDTree(P).query(X, k=k); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); R = (W[i] * w[:, :, None]).sum(1)
        if only is not None: m = np.zeros(len(ALL)); m[[BI[b] for b in only]] = 1; R *= m; R /= R.sum(1, keepdims=True)
        if smooth is not None:
            A, it = smooth; D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
            for _ in range(it): R = .5 * R + .5 * (D @ R)
        return R
    # ---- body
    def armcol(s, c, src):
        """skin of the arms; a dyer's are stained to above the elbow"""
        st = s.spec['skin'].get('stain')
        if not st: return c
        P = s.VB[src]; w = WB[src][:, [BI[b + d] for d in 'LR' for b in ('hand', 'farm')]].sum(1); a = np.clip(w * (.62 + .45 * noise(P * 9, 1.5, 3, seed=s.seed + 5)), 0, .85)[:, None]; return np.asarray(c) * (1 - a) + np.asarray(st) * a
    def body(s):
        B = base(); Q, QT, hd, ha, im = SK.faces(); body = np.ones(len(Q), bool) & ~hd & ~ha & ~im; cy = s.VB[Q].mean(1); an = s.sk.H['footL'][1] + .035
        for nm, keep, uvf in (('head', hd & ~im, lambda u: SK.headuv(u)), ('hand', ha, lambda u: SK.handuv(u))):
            src, uv, T = part(Q, QT, B['UV'], keep); s.parts.append(Part(nm, T, uvf(uv), MAT[nm], W=WB[src], bind=s.VB[src], N=s.NB[src], src=src))
            P0 = B['V'][src]; s.parts[-1].trans_v = sm(.70, .80, np.abs(P0[:, 0])) * sm(6.75, 6.9, P0[:, 1]) * sm(7.42, 7.3, P0[:, 1]) * .35 if nm == 'head' else .22 * WB[src][:, [i for i, b in enumerate(ALL) if b[:-1].endswith(('2', '3'))and b[:-1][:-1] in ('thumb', 'index', 'middle', 'ring', 'pinky')]].sum(1)
        wleg = WB[:, [BI[b + d] for d in 'LR' for b in ('thigh', 'calf', 'foot', 'ball')]].sum(1); foot = (cy[:, 1] < an) & (wleg[Q].min(1) > .5); s.foot = foot & body
        src, uv, T = part(Q, QT, B['UV'], body & ~foot); c = SK.tone(s.spec['skin']); s.parts.append(Part('skin', T, uv * 1.16, MAT['skin'], col=s.armcol(c * (.92 if s.spec['skin'].get('tan', .4) > .4 else 1.), src), W=WB[src], bind=s.VB[src], N=s.NB[src], src=src))
        # eyes: own spheres with a cornea, placed as in the base mesh
        for d in 'LR':
            q = np.unique(B['Q'][B['G'][f'helper-{d.lower()}-eye']]); P = s.V[q]; c = (P.max(0) + P.min(0)) / 2; r = (P.max(0) - P.min(0))[:2].mean() / 2 * .995; nu, nv = 28, 18; a, b = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(0, 1, nv + 1) ** 1.35 * np.pi * .62); rr = r * (1 + .055 * np.clip(1 - (b / .50) ** 2, 0, 1) ** 1.2); X = np.stack([np.sin(b) * np.cos(a), np.sin(b) * np.sin(a), np.cos(b)], -1); n = X.reshape(-1, 3).copy(); X = (X * rr[..., None]).reshape(-1, 3); X[:, 2] += (P[:, 2].max() - c[2] - X[:, 2].max()) * 0; i = np.arange(nv * (nu + 1)).reshape(nv, nu + 1)[:, :-1].ravel(); T = np.concatenate([np.stack([i, i + nu + 1, i + 1], 1), np.stack([i + 1, i + nu + 1, i + nu + 2], 1)]); w = np.zeros((len(X), len(ALL))); w[:, BI['head']] = 1; uv = np.stack([b * np.cos(a), b * np.sin(a)], -1).reshape(-1, 2) ; gz = s.spec.get('gaze', (0, 0)); R = eul(gz[0], gz[1] + (-1.5 if d == 'L' else 1.5)); s.parts.append(Part('eye' + d, T, uv, MAT['eye'], col=s.spec.get('iris', (.10, .055, .025)), W=w, bind=X @ R.T + c, N=n @ R.T))
        # lashes
        for d in 'lr':
            f = np.concatenate([B['G'][f'helper-{d}-eyelashes-{k}'] for k in (1, 2)]) if f'helper-{d}-eyelashes-1' in B['G'] else B['G'][f'helper-{d}-eyelashes']; src, uv, T = part(B['Q'][f], B['QT'][f], B['UV'], np.ones(len(f), bool)); w = np.zeros((len(src), len(ALL))); w[:, BI['head']] = 1; lo, hi = uv.min(0), uv.max(0); s.parts.append(Part('lash' + d, T, (uv - lo) / (hi - lo), MAT['lash'], col=np.array(s.spec['skin'].get('hair', (.05, .03, .02))) * .25, W=w, bind=s.V[src]))
    def region(s, sel, off, name, mat, uvs=1.16, smooth=0, F=None, **k):
        """cloth that fits like skin: the body itself, let out by off (metres, number or per point)"""
        B = base(); Q, QT, *_ = SK.faces(); src, uv, T = part(Q, QT, B['UV'], sel); P = s.VB.copy(); A = adjacency(13380, TB)
        if smooth: D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; q = P.copy(); [q.__setitem__(slice(None), .5 * q + .5 * (D @ q)) for _ in range(smooth)]; P = P + (q - P) * k.pop('blend', 1.)[:, None] if 'blend' in k else q
        n = normals(P, TB); o = off if np.ndim(off) == 0 else off[src][:, None]; X = P[src] + n[src] * o; W_ = WB[src]; Nn = n[src]; U_ = uv * uvs
        if F is not None: T, (U_, W_, X, Nn) = cutmesh(T, F[src], (U_, W_, X, Nn)); src = None
        p_ = Part(name, T, U_, mat, W=W_, bind=X, N=Nn, **({} if src is None else dict(src=src)), **k); s.parts.append(p_)
        if FINE and mat == MAT['cloth'] and name in ('hose', 'doublet', 'shirt'): s.slack(p_)
        return p_
    def slack(s, p_):
        """woven hose and sleeves do not sit like knitted tights: rings of slack at knee, ankle, elbow and wrist, and a little everywhere"""
        from fine import halve; T, uv, X, W = p_.T, p_.uv, p_.bind, p_.W; key = np.unique(np.round(X, 6), axis=0, return_inverse=True)[1].ravel()
        for _ in range(2):
            n = len(X); E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u = np.unique(E, axis=0); N = normals(np.stack([np.bincount(key, X[:, i]) / np.bincount(key) for i in range(3)], 1), key[T])[key]; q = X[u]; nn = N[u]; m = q.mean(1); d = ((m[:, None] - q) * nn).sum(2, keepdims=True); T, uv, key = halve(T, uv, key, None, None); X = np.concatenate([X, m - .7 * (d * nn).mean(1)]); W = np.concatenate([W, W[u].mean(1)])
        K = np.unique(key, return_inverse=True)[1].ravel(); c = np.bincount(K); P = np.stack([np.bincount(K, X[:, i]) / c for i in range(3)], 1); N = normals(P, K[T]); H = s.sk.H; near = lambda b, r, up=0.: np.maximum(*(np.exp(-(np.linalg.norm(P - H[b + e] - [0, up, 0], axis=1) / r) ** 2) for e in 'LR')); leg = p_.name == 'hose'; A = (.0042 * near('foot', .085, .05) + .0040 * near('calf', .095) + .0011) if leg else (.0038 * near('farm', .08) + .0030 * near('hand', .09) + .0010)
        warp = noise(P, 9, 2, seed=s.seed + 61) * .035; ax = np.array([0, 1., 0]); L_ = P @ ax if leg else np.linalg.norm(P - np.where(P[:, :1] > 0, H['uarmL'], H['uarmR']), axis=1); q = np.c_[P[:, 0] * 7 * (1 if leg else .4), (L_ + warp) * 46, P[:, 2] * 7]; f = np.exp(-(noise(q, 1., 2, seed=s.seed + 62) / .16) ** 2); f2 = np.exp(-(noise(q * 1.9 + 9, 1., 2, seed=s.seed + 63) / .18) ** 2); h = A * (f + .45 * f2 - .25) * np.clip(.65 + .8 * noise(P, 6, 2, seed=s.seed + 64), .15, 1.3); h = np.maximum(h, -.0006 if p_.name != 'doublet' else 0.) * (.5 if p_.name == 'shirt' else 1.); P = P + N * h[:, None]; N = normals(P, K[T]); p_.T, p_.uv, p_.bind, p_.N, p_.W, p_.n, p_.src = T, uv, P[K], N[K], W, len(uv), None
        for a in ('col',): setattr(p_, a, np.broadcast_to(p_.col[:1], (p_.n, 3)).copy())
        p_.dirt, p_.seam, p_.hem = np.zeros(p_.n), np.ones(p_.n), np.ones(p_.n)
    def hose(s, col, low=None, high=None, tint=0, off=.0016, fab='knit'):
        Q = SK.faces()[0]; c = s.VB[Q].mean(1); w = WB[:, [BI[b + d] for d in 'LR' for b in ('thigh', 'calf', 'foot')]].sum(1); hi = high or s.sk.H['thighL'][1] - .02; sel = (c[:, 1] < hi) & (c[:, 1] > (low or s.sk.H['footL'][1] - .022)) & (w[Q].min(1) > .5); P = s.VB; n = noise(P * 10, 1.5, 3, seed=s.seed); k = off + np.clip(np.exp(-((P[:, 1] - .13) / .05) ** 2) * (.5 + .8 * np.sin(P[:, 1] * 260 + n * 3)) * .0022 + np.exp(-((P[:, 1] - s.sk.H['calfL'][1]) / .06) ** 2) * (P[:, 2] < .03) * np.sin(P[:, 1] * 180 + n * 4) * .0025, -.001, .006); p_ = s.region(sel, k, 'hose', MAT['cloth'], smooth=4, fab=FAB[fab], col=col, tint=tint); sk_ = [x for x in s.parts if x.name == 'skin'][0]; m = (s.VB[sk_.src][:, 1] < hi - .03) & (s.VB[sk_.src][:, 1] > (low or 0) + .02) & (w[sk_.src] > .5); sk_.T = sk_.T[~m[sk_.T].all(1)]; return p_
    def shoes(s, col, top=.012, tint=0, off=.0042, toe=.010, sole=.005):
        """soft leather shoe with one thin sole: outlines round the foot (never round single toes), from the opening at the ankle down and forward to the toe"""
        from scipy.spatial import ConvexHull
        for d in 'LR':
            f = s.sk.sole[d]; F_ = f['f'] * [1, 0, 1]; F_ = F_ / np.linalg.norm(F_); R_ = np.cross([0, 1., 0], F_); A = s.sk.H['foot' + d]; m = (WB[:, [BI[x + d] for x in ('foot', 'ball', 'calf')]].sum(1) > .5) & (s.VB[:, 1] < A[1] + .06); P = s.VB[m] - [A[0], 0, A[2]]; u, x, y = P @ F_, P @ R_, P[:, 1]; piv = np.array([u[np.abs(y - A[1]) < .012].max() + .012, A[1] + top]); mx = u.max(); n = 48; X, U, L_ = [], [], 0.
            pl = [('a', a_) for a_ in np.radians([0, 10, 20, 32, 44, 56, 68, 80, 90])] + [('v', v) for v in np.linspace(0, 1, 13)[1:]]; pv = None
            for k, (ty, v) in enumerate(pl):
                if ty == 'a': du, dy = -np.cos(v), -np.sin(v); r = (u - piv[0]) * du + (y - piv[1]) * dy; h = (u - piv[0]) * -dy + (y - piv[1]) * du; q = np.abs(h) < .007 + .012 * 0; a2 = np.c_[x, r][q & (r > -.002)]; ex = lambda c: np.outer(c[:, 1], F_ * du + np.array([0, dy, 0])) + F_ * piv[0] + [0, piv[1], 0]
                else: u0 = piv[0] + (mx - .004 - piv[0]) * v; q = np.abs(u - u0) < .009; a2 = np.c_[x, y][q]; ex = lambda c, u0=u0: F_ * u0 + np.outer(c[:, 1], [0, 1., 0])
                H_ = a2[ConvexHull(a2).vertices]; H_ = np.r_[H_, H_[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H_, axis=0), axis=1))]; D_ = np.stack([np.interp(np.linspace(0, l[-1], 200, endpoint=False), l, H_[:, i]) for i in (0, 1)], 1); c = np.array([(a2[:, 0].min() + a2[:, 0].max()) / 2, (a2[:, 1].min() + a2[:, 1].max()) / 2]); an = np.arctan2(D_[:, 1] - c[1], D_[:, 0] - c[0]); t = np.linspace(-np.pi, np.pi, n, endpoint=False); o = np.argsort(an); rr = np.interp(t, an[o], np.hypot(*(D_ - c).T)[o], period=2 * np.pi); rr = np.convolve(np.r_[rr[-2:], rr, rr[:2]], [.1, .2, .4, .2, .1], 'valid') + off * (1.3 if k == 0 else 1.); C2 = c + np.c_[np.cos(t), np.sin(t)] * rr[:, None]; Y = ex(C2) + np.outer(C2[:, 0], R_)
                if k == len(pl) - 1: Y0 = Y
                L_ += 0 if pv is None else np.linalg.norm(Y - pv, axis=1).mean(); pv = Y; X.append(Y); U.append(np.c_[t * .03, np.full(n, L_)])
            c = X[-1].mean(0)
            for g_, w in ((.45, .86), (.8, .55), (1., .02)): X.append(c + (X[len(pl) - 1] - c) * [w, w, w] + F_ * toe * g_ + [0, -.002 * g_, 0]); U.append(U[-1] + [0, .008])
            inn = [X[0] + (X[0].mean(0) - X[0]) * .05 + [0, -.0, 0], X[0] + (X[0].mean(0) - X[0]) * .07 - [0, .014, 0]]; X = inn[::-1] + X; U = [U[0] - [0, .012], U[0] - [0, .002]] + U; m_ = len(X); X = np.concatenate(X); U = np.concatenate(U); nn = noise(X * 30 + 9, 1.2, 3, seed=s.seed); g = np.exp(-(((X @ F_) - piv[0] - .035) / .03) ** 2) * (X[:, 1] > .03); X[:, 1] = np.where(X[:, 1] < .007, X[:, 1] * .15 - .0, X[:, 1]); X[:, 1] += g * .0022 * np.sin((X @ F_) * 330 + nn * 4); X += R_ * (nn * .0014)[:, None]; i, j = np.meshgrid(np.arange(m_ - 1), np.arange(n), indexing='ij'); a_ = (i * n + j).ravel(); b_ = (i * n + (j + 1) % n).ravel(); T = np.concatenate([np.stack([a_, b_, a_ + n], 1), np.stack([b_, b_ + n, a_ + n], 1)]); X = np.maximum(X, [-9, 0, -9]); X = X + [A[0], 0, A[2]]; N = normals(X, T)
            if ((X - X.mean(0)) * N).sum() < 0: T = T[:, ::-1]; N = -N
            y = X[:, 1]; k = sm(.010, .003, y)[:, None]; cc = np.asarray(col) * (1 - k) + k * np.array([.075, .05, .032]); p_ = Part('shoe' + d, T, U, MAT['leather'], fab=FAB['leather'], tint=tint, col=np.broadcast_to(np.asarray(col), (len(X), 3)) * (1 - k) + k * np.array([.075, .05, .032]), W=s.wnear(X, [b + d for b in ('foot', 'ball', 'calf')]), bind=X, N=N); p_.dirt[:] = .75 * sm(.07, 0, y) + .25; p_.hem = np.r_[np.full(3 * n, .3), np.ones(len(X) - 3 * n)]; s.parts.append(p_)
    # ---- things worn that are simulated once and then follow the bones
    def settle(s, g, bones, steps=70, pin=None, extra=None, grav=9.8, press=None, self_=.006, gap=.003, h2=None):
        P, T = s.VB, TB
        if extra is not None: P = np.concatenate([P, extra[0]]); T = np.concatenate([T, extra[1] + 13380])
        sim = Sim(g, T, P, self_=self_); sim.clear(gap); w0 = sim.A['w'].copy()
        if pin is not None: sim.A['w'][pin] = 0
        for k in range(15): sim.step(grav=0, damp=.75)
        for k in range(steps): sim.step(grav=grav, damp=.93, belt=press)
        g.done = sim.x.copy(); return sim.x
    def cloth(s, g, X, bones, name, fab, tint=0, col=1., mat='cloth', smooth=12, trans=0., weights_=None, **k):
        W = weights_ if weights_ is not None else s.wnear(X, bones, (adjacency(len(X), g.TP), smooth)); s.finish(g, name, fab, tint, col, W, X, mat, trans, **k)
    def finish(s, g, name, fab, tint, col, W, X, mat='cloth', trans=0., hemw=.02, thick=.0022, sim=None):
        """render points from solver points: seams split, edges folded back so that the cloth has thickness"""
        if mat == 'cloth' and FINE and len(g.T) > 150 and (sim is None or sim is True):          # small folds (fine.py)
            from fine import refine; w = next((w for w in s.garments if w['g'] is g), dict(static=True)); w = {**w, 'fab': fab, 'trees': s.around(g, X, sim)}; f = refine(s, g, X, w); W = (np.asarray(W)[f.ci] * f.cb[:, :, None]).sum(1); X = f.up(X); g = f
        k = len(g.uv); pt = g.pt; bl = [tuple(e) for e in g.border]; loops = ring_order(bl); T = g.T.tolist(); src = [np.arange(g.n)[pt]]; ref = pt.tolist(); uv = g.uv.tolist(); inn = [0.] * k; ri = [-1] * k; A = adjacency(g.n, g.TP).tolil().rows; bset = {i for e in bl for i in e}; first = {}
        for i, q in enumerate(pt): first.setdefault(q, i)
        new = {}; vof = {}
        for tt in g.T:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                i, j = tt[a], tt[b]; key = tuple(sorted((pt[i], pt[j])))
                if key not in g.border: continue
                for v in (i, j):
                    if v in new: continue
                    q = pt[v]; nb = [x for x in A[q] if x not in bset] or list(A[q]); c = nb[int(np.argmax([len([y for y in A[x] if y in bset]) for x in nb]))]; vi = first[c] if g.pid[first[c]] == g.pid[v] else first[c]; d = g.uv[vi] - g.uv[v]; d = d / (np.linalg.norm(d) + 1e-9); n0 = len(ref); ref += [q, c]; uv += [(g.uv[v] + d * .003).tolist(), (g.uv[v] + d * .016).tolist()]; inn += [thick, thick * 1.15]; ri += [q, c]; new[v] = n0
                a0, b0 = new[i], new[j]; T += [[j, i, a0], [j, a0, b0], [b0, a0, a0 + 1], [b0, a0 + 1, b0 + 1]]
        ref = np.array(ref); uv = np.array(uv); inn = np.array(inn); p_ = Part(name, np.array(T), uv, MAT[mat], fab=FAB[fab], tint=tint, col=col, W=W[ref], bind=X[ref] if sim is None else None, trans=trans, ref=ref, inn=inn, g=g, sim=sim, N=normals(X, g.TP)[ref] if sim is None else None)
        # distance to seams and hems, in the flat pattern
        se = np.zeros(g.n, bool)
        for a, b in g.sewn: se[pt[a]] = True
        def flat(mask): o = np.ones(len(g.uv)); 
        ds = np.full(len(g.uv), 1.); dh = np.full(len(g.uv), 1.)
        for q in range(len(g.panels)):
            m = np.where(g.pid == q)[0]; a = m[se[pt[m]]]; b = m[np.isin(pt[m], list(bset))]
            if len(a): ds[m] = cKDTree(g.uv[a]).query(g.uv[m])[0]
            if len(b): dh[m] = cKDTree(g.uv[b]).query(g.uv[m])[0]
        p_.seam = np.r_[np.clip(ds / .025, 0, 1), np.ones(len(ref) - k)]; p_.hem = np.r_[np.clip(dh / .05, 0, 1), np.full(len(ref) - k, .3)]; 
        if hasattr(g, 'strip'):          # threads are paler than the cloth, laces are of leather or dark cord
            z = np.r_[g.strip, np.full(p_.n - k, -1)]; p_.col = np.broadcast_to(np.asarray(p_.col, float), (p_.n, 3)).copy(); p_.tinv = np.where(z == 1, 0, p_.tint); p_.col[z == 1] = (.050, .032, .020); p_.col[z == 0] *= 1.25
        s.parts.append(p_); return p_
    def base_at(s, g):
        k = 0
        for w in s.garments:
            if w['g'] is g: return k
            k += w['g'].n
        return 0
    def around(s, g, X, sim):
        """what the folds of g must not enter: the body, and the clothes over and under it, in the first moment"""
        if sim is None: return [((s.tree, s.NB), 'body')]
        P = skin(s.VB, WB, s.run0['M'][0]); o = [((Tree(P, TB), normals(P, TB)), 'body')]; k = 0
        for w in s.garments:
            q = w['g']; Y = s.run0['X'][0][k:k + q.n]; k += q.n
            if q is not g: o.append((Tree(Y, q.TP), 'cloth'))
        return o
    def overlay(s, g, inside, name, fab, tint, col, off=.004, bones=None, trans=0., hem=None):
        """a second cloth that lies on the folds of the first: part of its faces, a little farther out, with edges of its own"""
        s.over = getattr(s, 'over', []) + [dict(g=g, inside=inside, name=name, fab=fab, tint=tint, col=col, off=off, trans=trans)]
    # ---- movement
    def wear(s, g, belt=None, fab='wool', tint=1, col=1., name=None, bones=None, gap=.010, layer=.0, belty=None, trans=0., wind=1., pin=None, pin_gap=.006, rough=.006, close=None, draw=True):
        """clothes to be simulated in every movement, inside out"""
        s.garments.append(dict(g=g, belt=belt, fab=fab, tint=tint, col=col, name=name or g.name, bones=bones, gap=gap, trans=trans, wind=wind, pin=pin, pin_gap=pin_gap, rough=rough, close=close, draw=draw))
    ties = ()
    def tie(s, g):
        """laces between two garments: (nr, points, nr, points, length)"""
        if not s.ties or getattr(g, 'tied', False): return
        k = np.cumsum([0] + [w['g'].n for w in s.garments]); e = []; l = []
        for a, pa, b, pb, L_ in s.ties:
            Xa, Xb = s.garments[a]['g'].X[pa], s.garments[b]['g'].X[pb]; j = cKDTree(Xb).query(Xa)[1]; e += [(k[a] + x, k[b] + pb[y]) for x, y in zip(pa, j)]; l += [L_] * len(pa)
        g.e = np.concatenate([g.e, np.array(e, np.int32)]).astype(np.int32); g.el = np.r_[g.el, np.array(l)].astype(np.float32); g.ec = np.r_[g.ec, np.full(len(l), 1e-7)].astype(np.float32); g.tied = True
    def calm(s, g, X, it=6):
        """the finest zigzag of the threads goes, folds stay"""
        A = adjacency(g.n, g.TP); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; w = np.ones(g.n); o = 0; X = X.astype(np.float32).copy()
        for q in s.garments: w[[i + o for e in q['g'].border for i in e]] = .3; o += q['g'].n
        w = w[:, None].astype(np.float32); D = D.astype(np.float32)
        for f in range(len(X)):
            for _ in range(it): Y = X[f]; Y = Y + (D @ Y - Y) * .6 * w; X[f] = Y + (Y - D @ Y) * .52 * w
        return X
    def sleeve(s, g):
        """the points of sleeves: for each arm bone (bone, points, place along it, distance from its line at rest, skinning of these points)"""
        o = []; w = s.wnear(g.X)
        for d in 'LR':
            for b in ('uarm', 'farm'):
                i = BI[b + d]; a, e = s.sk.H[b + d], s.sk.T[b + d]; u = e - a; t = ((g.X - a) @ u) / (u @ u); r0 = np.linalg.norm(g.X - a - np.clip(t, 0, 1)[:, None] * u, axis=1); q = np.where((t > (.3 if b == 'uarm' else .04)) & (t < .98) & (r0 < .13) & (w[:, i] > (.6 if b == 'uarm' else .5)))[0]
                if len(q) >= 25: o.append((b + d, q, t[q], r0[q], w[q]))
        return o
    def tether(s, g):
        """-> f(M, x, v): a sleeve that has left its arm is drawn back to it. It hangs free up to a distance; farther out, or on the wrong side of the arm, it goes back towards the place it has when the body carries it"""
        sl = s.sleeve(g)
        def f(M, x, v):
            for b, q, t, r0, w in sl:
                B_ = M[BI[b]]; a, u = s.sk.H[b], s.sk.T[b] - s.sk.H[b]; P = (x[q] - B_[:, 3]) @ B_[:, :3]; L_ = u @ u; ax = lambda P: P - a - np.clip(((P - a) @ u) / L_, 0, 1)[:, None] * u; n, n0 = ax(P), ax(g.X[q]); r = np.linalg.norm(n, axis=1); far = np.clip((r - r0 - .008 - .15 * r0) / .03, 0, 1); c = (n * n0).sum(1) / (r * r0 + 1e-6); k = np.maximum(.5 * far, .9 * np.clip((.1 - c) / .5, 0, 1) * (r > .015)).astype(np.float32); m = k > 0
                if m.any(): G_ = skin(g.X[q[m]], w[m], M); x[q[m]] += (G_ - x[q[m]]) * k[m, None]; v[q[m]] *= (1 - k[m, None])
        return f
    def offlimb(s, g, M, X, step=2):
        """has the cloth left an arm? For each arm bone: (how much farther from the bone half of the sleeve lies than at rest; how far the bone stands outside the ring of the sleeve, the worst of four parts: below 0 it is inside; frame), the worst over the frames"""
        o = {}
        for b, q, t, r0, w in s.sleeve(g):
            i = BI[b]; a, u = s.sk.H[b], s.sk.T[b] - s.sk.H[b]; L_ = u @ u; ax = lambda P: P - a - np.clip(((P - a) @ u) / L_, 0, 1)[:, None] * u; h = np.minimum((t * 4).astype(int), 3); h_ = [np.where(h == j)[0] for j in range(4)]; h_ = [j for j in h_ if len(j) > 12]; n0 = ax(g.X[q]); m = (-1., -1., 0)
            for f in range(0, len(X), step):
                n = ax((X[f][q] - M[f][i][:, 3]) @ M[f][i][:, :3]); e = float(np.median(np.linalg.norm(n, axis=1) - r0)); c = max([float(np.linalg.norm(n[j].mean(0) - n0[j].mean(0)) - r0[j].mean()) for j in h_] or [-1.]); m = max(m, (e, c, f), key=lambda z: max(z[0], z[1] + .03))
            o[b] = m
        return o
    OFF = .05          # more than this is refused
    def run(s, clip, *a, **k):
        """solves a movement; if a sleeve has come off its arm, solves it once more with the sleeves tethered, and refuses what is still wrong"""
        bad = lambda r: {b: z for b, z in s.offlimb(r['g'], r['M'], r['X']).items() if max(z[0], z[1] + .03) > s.OFF}
        if any(getattr(w['g'], 'heavy', False) for w in s.garments): import heavy; return heavy.run(s, clip, *a, **k)
        r = s.run_(clip, *a, **k); b = bad(r)
        if b: print('  off the arm:', ', '.join(f'{q} {z[0] * 100:.0f} / {z[1] * 100:.0f} cm in frame {z[2]}' for q, z in b.items()), '- once more with the sleeves tethered', flush=True); r = s.run_(clip, *a, held=True, **k); b = bad(r)
        if b: r = s.run_(clip, *a, held=2, **k); b = bad(r)
        if b: print('  REFUSED:', s.name, b, flush=True); s.refused = getattr(s, 'refused', []) + [b]
        return r
    def run_(s, clip, frames, dur, speed=0., loops=1, warm=60, collide=None, log=True, fps=60, once=False, way=None, axis=2, held=False):
        """clip(t) -> pose. Moves everything through the loop once settled; returns matrices and solver points per frame"""
        t0 = time.time(); g = merge([w['g'] for w in s.garments]) if len(s.garments) > 1 else s.garments[0]['g']; s.tie(g); ex = collide; T = TB if ex is None else np.concatenate([TB, ex[1] + 13380]); M0 = s.sk.solve(clip(0.)); 
        import hashlib, pickle; hk = hashlib.md5(b'4'); [hk.update(np.asarray(a).tobytes()) for a in (g.X, g.e, g.el, g.uvp if hasattr(g, 'uvp') else g.el, s.VB, dur, speed, frames, warm, loops, fps)]; [hk.update(np.round(s.sk.solve(clip(k / 7.)), 5).tobytes()) for k in range(7)]; hk.update((b'once2' if way else b'once') if once else b''); [hk.update(np.asarray([w['belt'].sum() if w['belt'] is not None else 0, w['gap'], *w['g'].bc[:3], *w['g'].thick[:2], w['pin'].sum() if w['pin'] is not None else 0, w['pin_gap'], w['rough'], 0 if w['close'] is None else w['close'].sum()]).tobytes()) for w in s.garments]; hk.update(open(HERE + '/core.c', 'rb').read()); hk.update(b'' if not held else b'held4' if held is True else b'held5'); cf = CACHE + 'run_' + hk.hexdigest()[:12] + '.npz'
        if os.path.exists(cf): z = np.load(cf); print('  kept from before', flush=True); return dict(M=z['M'], X=s.calm(g, z['X']), g=g, dur=dur, speed=speed, frames=frames)
        def pts(M):
            P = skin(s.VB, WB, M); return P if ex is None else np.concatenate([P, skin(ex[0], ex[2], M)])
        I_ = np.zeros_like(M0); I_[:, :, :3] = np.eye(3); sim = Sim(g, T, pts(I_), dt=1 / fps, steps=12 if fps == 60 else 9 if fps > 60 else 16, self_=.0062); sim.clear(); bt = np.zeros(g.n, bool); gp = np.zeros(g.n, np.float32); o = 0; cl = np.zeros(g.n, np.float32)
        pb, pw, pi = [], [], []
        for w in s.garments:
            if w['close'] is not None: cl[o:o + w['g'].n] = w['close']
            if w['pin'] is not None: i = np.where(w['pin'])[0]; _, c_, n_ = s.tree.signed(w['g'].X[i], s.NB, .6); r_ = np.random.default_rng(s.seed).uniform(0, w['rough'], len(i)); pb.append(c_ + n_ * (w['pin_gap'] + r_)[:, None]); pw.append(s.wnear(c_)); pi.append(i + o); sim.A['w'][i + o] = 0
            if w['belt'] is not None: bt[o:o + w['g'].n] = w['belt']; gp[o:o + w['g'].n] = w['gap']
            o += w['g'].n
        B = lambda k: np.where(bt, gp + .06 * k, np.where(cl > 0, cl + .03 * k, 0))
        if pi:
            pb, pw, pi = np.concatenate(pb), np.concatenate(pw), np.concatenate(pi); st0 = sim.step; x0 = sim.x[pi].copy(); cnt = [0]
            def step(bp=None, M=None, **k): cnt[0] += 1; q = pb if M is None else skin(pb, pw, M); u = min(1, cnt[0] / 15); sim.x[pi] = q if u >= 1 else x0 * (1 - u) + q * u; sim.v[pi] = 0; st0(bp, **k)
        else: step = lambda bp=None, M=None, **k: Sim.step(sim, bp, **k)
        if held:
            hold, st1 = s.tether(g), step; sl, last = s.sleeve(g), [None]
            def step(bp=None, M=None, **k):
                if held == 2 and M is not None:          # for blows of the arm: the sleeve is first carried along with the bone, then hangs and swings
                    if last[0] is not None:
                        for b, q, _, _, _ in sl: A, B_ = last[0][BI[b]], M[BI[b]]; sim.x[q] = ((sim.x[q] - A[:, 3]) @ A[:, :3]) @ B_[:, :3].T + B_[:, 3]
                    last[0] = M
                st1(bp, M, **k)
                if M is not None: hold(M, sim.x, sim.v)
        for k in range(20): step(grav=0, damp=.8)
        for k in range(45): step(damp=.93, belt=B(1 - k / 45))
        for k in range(warm): Mk = easein(s.sk, M0, float(sm(0, 1, (k + 1) / warm))); step(pts(Mk), Mk, belt=B(0))
        if once:           # settled in the first pose, then once through; the clothes keep their own time
            N = int(round(dur * fps)); P0 = pts(M0); rec = [];
            for k in range(50 * max(1, fps // 60)): step(P0, M0, belt=B(0))
            S = np.array([way(k / N) if way else 0. for k in range(N + 1)]); vS = np.gradient(S) * fps
            for k in range(N + 1):         # seen from the person: the air and the ground come towards it, and the clothes hang back when it starts and fly on when it stops
                Mk = s.sk.solve(clip(k / N)); Mk[:, axis, 3] -= S[k]; sim.v[:, axis] -= (vS[k] - vS[max(k - 1, 0)]) * (sim.A['w'] > 0); step(pts(Mk), Mk, belt=B(0), wind=(0, 0, -vS[k]) if axis == 2 else (-vS[k], 0, 0), floorv=(0, 0, -vS[k]) if axis == 2 else (-vS[k], 0, 0)); rec.append(sim.x.copy())
            rec = np.stack(rec); ti = np.linspace(0, N, frames); i = np.minimum(np.floor(ti).astype(int), N - 1); f = (ti - i)[:, None, None]; X = rec[i] * (1 - f) + rec[i + 1] * f; tk = np.linspace(0, 1, frames); Ms = np.stack([s.sk.solve(clip(k)) for k in tk])
            if way is not None: S = np.array([way(k) for k in tk]); Ms[:, :, axis, 3] -= S[:, None]
            if log: print(f'  solver {g.n} points, once, {N} frames, {time.time() - t0:.0f} s', flush=True)
            np.savez(cf, M=Ms, X=X.astype(np.float32)); return dict(M=Ms, X=s.calm(g, X), g=g, dur=dur, speed=speed, frames=frames)
        N = int(round(dur * fps)); rec = []; wd = (0, 0, -speed * .75); fv = (0, 0, -speed)
        for k in range(1, (loops + 1) * N + 1):
            Mk = s.sk.solve(clip((k % N) / N)); step(pts(Mk), Mk, belt=B(0), wind=wd, floorv=fv)
            if k >= (loops - 1) * N: rec.append(sim.x.copy())
        rec = np.stack(rec)[-2 * N - 1:] if len(rec) > 2 * N else np.stack(rec); a, b = rec[:N + 1], rec[N:2 * N + 1] if len(rec) >= 2 * N + 1 else rec[N:]; w = sm(.65, 1, np.arange(N + 1) / N)[:, None, None]; X = b[:N + 1] * (1 - w) + a[:N + 1] * w if len(b) == N + 1 else a; ti = np.arange(frames) * N / frames; i = np.floor(ti).astype(int); f = (ti - i)[:, None, None]; X = X[i] * (1 - f) + X[np.minimum(i + 1, N)] * f; Ms = np.stack([s.sk.solve(clip(k / frames)) for k in range(frames)])
        if log: print(f'  solver {g.n} points, {(loops + 1) * N} frames, {time.time() - t0:.0f} s', flush=True)
        np.savez(cf, M=Ms, X=X.astype(np.float32)); return dict(M=Ms, X=s.calm(g, X), g=g, dur=dur, speed=speed, frames=frames)
