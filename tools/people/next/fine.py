"""Folds that the solver's mesh of 12 mm is too coarse for. The solved cloth is divided into smaller triangles; its threads are given a little more length than they have room for (along the sleeve, round the waist under the belt, at the hem), and it buckles by itself (fine.c) while it stays near the solved cloth. Done once a person, in the first pose; the folds then ride on the cloth through every movement.
Level 1 (about 6 mm) goes into the mesh, level 2 (about 3 mm) into a picture of its own for each person: <name>_c.webp, red and green = normal along and across the pattern, blue = wear, seams and dust in the folds (128 = unchanged)."""
import ctypes as C, hashlib, os, subprocess, numpy as np, scipy.sparse as sp; from scipy.spatial import cKDTree
from core import HERE, CACHE, normals, Tree, noise, uvmap
_s = open(HERE + '/fine.c', 'rb').read(); _o = CACHE + 'fine_' + hashlib.md5(_s).hexdigest()[:8] + '.so'
if not os.path.exists(_o): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', HERE + '/fine.c', '-lm', '-o', _o])
L = C.CDLL(_o); f3 = lambda a: np.ascontiguousarray(a, np.float32); i3 = lambda a: np.ascontiguousarray(a, np.int32); p = lambda a: a.ctypes.data_as(C.c_void_p)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def halve(T, uv, pt, bc, tr):
    """each triangle into four. pt: point of each corner of the pattern (corners of a seam share one); tr, bc: coarse triangle and place in it"""
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, iv = np.unique(E, axis=0, return_inverse=True); iv = iv.ravel(); k = len(T); n = len(uv); a, b, c = iv[:k] + n, iv[k:2 * k] + n, iv[2 * k:] + n
    uv2 = np.concatenate([uv, uv[u].mean(1)]); q = np.sort(pt[u], 1); m = pt.max() + 1; key = q[:, 0].astype(np.int64) * m + q[:, 1]; _, j = np.unique(key, return_inverse=True); pt2 = np.r_[pt, j.ravel() + m]; T2 = np.concatenate([np.stack(z, 1) for z in ((T[:, 0], a, c), (a, T[:, 1], b), (c, b, T[:, 2]), (a, b, c))]); return T2, uv2, pt2
def frames(X, TP, T, uv):
    """normal, and the directions of u and v, at each solved point"""
    N = normals(X, TP).astype(np.float64); a, b, c = X[TP[:, 0]], X[TP[:, 1]], X[TP[:, 2]]; e1, e2 = b - a, c - a; d1, d2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]; D = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; D = np.where(np.abs(D) < 1e-10, 1e-10, D); U = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / D[:, None] * np.abs(D)[:, None]; A = np.zeros_like(X, dtype=np.float64); [np.add.at(A, TP[:, k], U) for k in range(3)]; A -= N * (A * N).sum(1, keepdims=True); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-12; return N, A
def calm_(x, P, N, TP, lim=.30, it=30):
    """a fold that turned over is laid back until no triangle looks the wrong way"""
    d = x.astype(np.float64) - P; n = len(P)
    for _ in range(it):
        y = P + d; g = np.cross(y[TP[:, 1]] - y[TP[:, 0]], y[TP[:, 2]] - y[TP[:, 0]]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-15; bad = (g * N[TP].mean(1)).sum(1) < lim
        if not bad.any(): break
        m = np.zeros(n, bool); m[TP[bad]] = True; d[m] *= .8
    return (P + d).astype(np.float32)
class Fine:
    """takes the place of a garment once its movements are solved"""
    def __init__(s, g, T, uv, pt, Tg=None):
        s.base, s.T, s.uv, s.pt, s.panels, s.name = g, T, uv, pt, g.panels, g.name; s.n = int(pt.max()) + 1; s.TP = pt[T]; E = np.sort(np.concatenate([s.TP[:, [0, 1]], s.TP[:, [1, 2]], s.TP[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); s.border = {tuple(x) for x in u[c == 1].tolist()}
        t = cKDTree; s.pid = np.zeros(len(uv), int); Tg = g.T if Tg is None else Tg; s.pid[T] = g.pid[Tg[np.tile(np.arange(len(Tg)), len(T) // len(Tg))]][:, :1]
        q = {}; [q.setdefault(int(x), []).append(i) for i, x in enumerate(pt)]; s.sewn = [(l[0], j) for l in q.values() if len(l) > 1 for j in l[1:]]; s.uvp = np.zeros((s.n, 2)); s.uvp[pt] = uv
    def up(s, X, off=True):
        """points of the fine cloth for the solved points of one moment"""
        g = s.base; X = np.asarray(X, np.float64); N, A = frames(X, g.TP, g.T, g.uv); i, b = s.ci, s.cb[:, :, None]; q = X[i]; P = (q * b).sum(1); nn = N[i]; d = ((P[:, None] - q) * nn).sum(2, keepdims=True); P = P - .7 * (d * nn * b).sum(1); n = (nn * b).sum(1); l_ = np.linalg.norm(n, axis=1, keepdims=True); n /= l_ + 1e-12
        if not off: return P, n, (A[i] * b).sum(1)
        a = (A[i] * b).sum(1); a -= n * (a * n).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12; k_ = np.clip((l_ - .72) / .22, .12, 1) * np.ones(3); k_ = k_[:, :1]          # in a sharp bend of the solved cloth there is no room for small folds
        return (P + k_ * (n * s.off[:, :1] + a * s.off[:, 1:2] + np.cross(n, a) * s.off[:, 2:3])).astype(np.float32)
def room(s, w, uv, pid, g):
    """how much more length each place gets along u and v, and how far the folds may stand out"""
    lin = w['fab'] in ('linen', 'coarse'); u, v = uv[:, 0], uv[:, 1]; n = len(uv); gu, gv, R = np.full(n, 1.020), np.full(n, 1.020), np.full(n, .006); r3 = lambda f, sd, o=2: noise(np.c_[uv, pid * 3.1], f, o, seed=s.seed + sd); blot = np.clip(.5 + .9 * r3(5., 3), 0, 1.3); bp = w.get('belt'); H = s.sk.H; yb = float(np.median(g.uvp[bp][:, 1])) if bp is not None and bp.any() else None; static = w.get('static')
    for q, pa in enumerate(g.panels):
        m = pid == q; nm = pa.name
        if not m.any(): continue
        if static: gu[m] += .030 * blot[m]; gv[m] += .030 * blot[m]; R[m] = .0035; continue
        if nm[0] in 'sw' or nm[:2] == 'sl':          # sleeve: v runs from the shoulder along the arm
            d = nm[-1] if nm[-1] in 'LR' else 'L'; l1 = np.linalg.norm(H['farm' + d] - H['uarm' + d]); top = v[m].max(); e = np.exp(-((v[m] - l1) / .075) ** 2); c = np.exp(-((top - v[m]) / .085) ** 2); a = np.exp(-((v[m] - v[m].min()) / .09) ** 2); gv[m] += .035 + .100 * e + .070 * c + .035 * a + .035 * blot[m]; gu[m] += .010 + .030 * a; R[m] += .004 * e + .002 * c; continue
        skirt = nm[0] == 'k'; y = v[m]; lo = y.min()
        if yb is not None:
            d = y - yb; near = np.exp(-np.abs(d) / .065); gu[m] += .120 * near + .020; gv[m] += np.where(d > 0, .105 * np.exp(-((d - .03) / .055) ** 2), .015); R[m] = np.minimum(.0035 + .11 * np.abs(d), .011)
        elif skirt: d = y.max() - y; gu[m] += .080 * np.exp(-d / .09) + .012; R[m] = np.minimum(.004 + .09 * d, .012)
        arm = np.linalg.norm(np.c_[np.abs(u[m]) - s.fit.sh[0], y - s.fit.yu], axis=1); ap = np.exp(-(arm / .11) ** 2) * (not skirt); gu[m] += .055 * ap; gv[m] += .055 * ap; hp = H['thighL'][1]; seat = np.exp(-((y - hp) / .10) ** 2); gv[m] += .030 * seat * blot[m]; gv[m] += .030 * blot[m] * (y > hp) - .012 * (y < hp - .1); gu[m] += np.where(y > hp, .030, .012) * blot[m]
        h = np.exp(-((y - lo) / .055) ** 2); gv[m] += h * (.085 if lo < .16 else .025); gu[m] += .035 * h; R[m] += .005 * h
    if lin: gu += .012; gv += .012
    return gu, gv, R
def solve(s, g, X, w, lev, start=None):
    f = lev; P0, N0, _ = f.up(X, False); gu, gv, R = room(s, w, f.uv, f.pid, g); R = R + .009 * f.heap; gu = gu + .02 * f.heap; mp = np.zeros(f.n); a = np.zeros(f.n); [np.add.at(a, f.pt, q) for q in (R,)]; np.add.at(mp, f.pt, 1); R = a / mp; T, pt, uv = f.T, f.pt, f.uv
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); O = np.concatenate([T[:, 2], T[:, 0], T[:, 1]]); rv = f.rest; d = rv[E[:, 1]] - rv[E[:, 0]]; l = np.hypot(d[:, 0] * gu[E].mean(1), d[:, 1] * gv[E].mean(1)); k = np.sort(pt[E], 1); key = k[:, 0].astype(np.int64) * f.n + k[:, 1]; u, j, iv, c = np.unique(key, return_index=True, return_inverse=True, return_counts=True); iv = iv.ravel(); el = np.bincount(iv, l) / c; e = k[j]
    # pairs across an edge
    o = np.argsort(iv, kind='stable'); st = np.r_[0, np.cumsum(c)][:-1]; two = c == 2; i1, i2 = o[st[two]], o[st[two] + 1]; same = f.pid[O[i1]] == f.pid[O[i2]]; i1, i2 = i1[same], i2[same]; dd = rv[O[i1]] - rv[O[i2]]; bl = np.hypot(dd[:, 0] * gu[O[i1]], dd[:, 1] * gv[O[i1]]); b = np.stack([pt[O[i1]], pt[O[i2]]], 1)
    # where it may not go: into the body, into the layers over and under it
    t_ = w['trees']; rin = R * .7; rout = R.copy()
    for tr, kind in t_:
        if kind == 'body': d_, _, _ = tr[0].signed(P0, tr[1], .05); rin = np.minimum(rin, np.clip(d_ - .0040, .0003, None))
        else: _, _, d_ = tr.near(P0, .04); q = np.clip(d_ * .55, .0006, None); rin = np.minimum(rin, q); rout = np.minimum(rout, q)
    hold = np.ones(f.n); r = np.random.default_rng(s.seed + lev.n); q = r.permutation(len(e)); q2 = r.permutation(len(b)); x = P0 + N0 * (noise(P0, 42, 3, seed=s.seed + 9) * np.minimum(R * .5, .0025))[:, None] if start is None else start.copy(); side = R * .55
    if start is not None: P0 = start; N0 = normals(start, f.TP); rin = np.minimum(rin, .0016); rout = np.minimum(rout, .0016); side = np.full(f.n, .0012); x = x + N0 * (noise(x, 110, 2, seed=s.seed + 19) * .0007)[:, None]
    x = f3(x); ar = [f3(P0), f3(N0), f3(rout), f3(rin), f3(side), f3(hold)]; e_, el_, b_, bl_ = i3(e[q]), f3(el[q]), i3(b[q2]), f3(bl[q2]); stiff = {'wool': .20, 'felt': .34, 'coarse': .14, 'linen': .07}.get(w['fab'], .18) * (.45 if start is not None else 1)
    L.fine(f.n, p(x), *map(p, ar), len(e_), p(e_), p(el_), len(b_), p(b_), p(bl_), C.c_float(stiff), 420 if start is None else 140); return x
def locate(g):
    """places on the flat pattern -> coarse triangle and place in it, panel by panel"""
    Q = {}
    for c in np.unique(g.pid[g.T[:, 0]]): t = g.T[g.pid[g.T[:, 0]] == c]; Q[c] = (t, cKDTree(g.uv[t].mean(1)))
    def f(q, pid):
        ci, cb = np.zeros((len(q), 3), int), np.zeros((len(q), 3))
        for c, (t, tr) in Q.items():
            m = np.where(pid == c)[0]
            if not len(m): continue
            _, k = tr.query(q[m], k=min(14, len(t))); A = t[k]; a, b, d = (g.uv[A[:, :, i]] for i in range(3)); e1, e2, e3 = b - a, d - a, q[m][:, None] - a; D = e1[..., 0] * e2[..., 1] - e1[..., 1] * e2[..., 0]; D = np.where(np.abs(D) < 1e-12, 1e-12, D); v = (e3[..., 0] * e2[..., 1] - e3[..., 1] * e2[..., 0]) / D; z = (e1[..., 0] * e3[..., 1] - e1[..., 1] * e3[..., 0]) / D; B = np.stack([1 - v - z, v, z], 2); j = B.min(2).argmax(1); i = np.arange(len(m)); B = np.clip(B[i, j], 0, None); ci[m] = g.pt[A[i, j]]; cb[m] = B / B.sum(1, keepdims=True)
        return ci, cb
    return f
def refine(s, g, X, w):
    """g: solved garment, X its points in the first moment of its first movement -> Fine with .off (places relative to the solved cloth), .two = (Fine of level 2, its points)"""
    import lived; n = len(g.uv); pt0 = np.asarray(g.pt); Tg, uvg, slit = lived.opened(s, w, g); where = locate(g)
    if getattr(g, 'heavy', False):          # solved with its real weight: nothing is wrinkled afterwards
        f = Fine(g, Tg, uvg, pt0, Tg); uq, heap, f.rest, f.pull = lived.lay(s, w, g, uvg, f.pid); ci, cb = where(uq, f.pid); f.ci = np.zeros((f.n, 3), int); f.cb = np.zeros((f.n, 3)); f.cb[:, 0] = 1; f.ci[pt0] = ci; f.cb[pt0] = cb; f.off = np.zeros((f.n, 3)); f.heap = heap; f.two = (f, f.up(X)); f2 = Fine(g, Tg, uvg, pt0, Tg); f2.__dict__.update({k: v for k, v in f.__dict__.items() if k != 'two'}); f.two = (f2, f.up(X)); lived.extras(s, w, g, f, where, slit); g.fine = f; return f
    T1, uv1, pt1 = halve(Tg, uvg, pt0, None, None); T2, uv2, pt2 = halve(T1, uv1, pt1, None, None); out = []
    for T, uv, pt, k in ((T1, uv1, pt1, 1), (T2, uv2, pt2, 2)):
        f = Fine(g, T, uv, pt, Tg); uq, heap, f.rest, f.pull = lived.lay(s, w, g, uv, f.pid); ci, cb = where(uq, f.pid); f.ci = np.zeros((f.n, 3), int); f.cb = np.zeros((f.n, 3)); f.cb[:, 0] = 1; f.ci[pt] = ci; f.cb[pt] = cb; f.heap = heap; out.append(f)
    f1, f2 = out; x1 = solve(s, g, X, w, f1); P, N, a = f1.up(X, False); z = np.zeros(f1.n); z[f1.pt] = f1.pull; x1 = x1 + (N * z[:, None]).astype(x1.dtype); x1 = calm_(x1, P, N, f1.TP); a -= N * (a * N).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12; d = x1 - P; f1.off = np.stack([(d * N).sum(1), (d * a).sum(1), (d * np.cross(N, a)).sum(1)], 1)
    h = Fine.__new__(Fine); E = np.sort(np.concatenate([T1[:, [0, 1]], T1[:, [1, 2]], T1[:, [2, 0]]]), 1); u = np.unique(E, axis=0); st = np.zeros((f2.n, 3)); st[pt2] = np.concatenate([x1[pt1], x1[pt1[u]].mean(1)]); N1 = normals(x1, f1.TP); sN = np.concatenate([N1[pt1], N1[pt1[u]].mean(1)]); q = x1[pt1[u]]; nn = N1[pt1[u]]; m = q.mean(1); dd = ((m[:, None] - q) * nn).sum(2, keepdims=True); st[pt2] = np.concatenate([x1[pt1], m - .7 * (dd * nn).mean(1)]); f1.two = (f2, calm_(solve(s, g, X, w, f2, st), st, normals(st, f2.TP), f2.TP, .2)); lived.extras(s, w, g, f1, where, slit); g.fine = f1; return f1
# ---- the picture
def pack(boxes, S, pad=5):
    """boxes [(w, h) in metres] -> pixels a metre, places; shelves"""
    o = np.argsort([-b[1] for b in boxes])
    def put(k):
        x, y, h, r = 24, 0, 24, [None] * len(boxes)
        for i in o:
            w, q = int(np.ceil(boxes[i][0] * k)) + 2 * pad, int(np.ceil(boxes[i][1] * k)) + 2 * pad
            if w > S: return None
            if x + w > S: x, y, h = 0, y + h, 0
            if y + q > S: return None
            r[i] = (x + pad, y + pad); x += w; h = max(h, q)
        return r
    lo, hi = 50., 4000.
    for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if put(m) else (lo, m)
    return lo, put(lo)
def atlas(s, parts, at0, X0, N0, T0, S=2048):
    """parts: the parts of the mesh; at0: first point of each; X0, N0: the whole mesh in the first moment; T0: its simplified triangles -> uv of the picture (0..1, v up) for every point, the picture"""
    ch = []; uv2 = np.full((len(X0), 2), 8.5 / S); uv2[:, 1] = 1 - 8.5 / S
    for k, q in enumerate(parts):
        f = q.g if isinstance(getattr(q, 'g', None), Fine) else None
        if f is None or q.mat != 4: continue
        over = getattr(q, 'ref', None) is None; d = 3.7 if over else 0.; pid = q.pidv if over else np.r_[f.pid, np.zeros(q.n - len(f.uv), int) - 1]; pid = np.asarray(pid).copy(); m = pid < 0
        if m.any(): i = np.where(~m)[0]; r = q.ref; first = {}; [first.setdefault(int(r[j]), j) for j in i]; pid[m] = [pid[first.get(int(r[j]), i[0])] for j in np.where(m)[0]]          # the edge folded in lies on its own panel
        for c in np.unique(pid):
            if c >= 90: continue          # threads and laces
            j = np.where(pid == c)[0]; u = q.uv[j]; ch.append(dict(k=k, f=f, pid=c, j=j + at0[k], uv=u, d=d, lo=u.min(0), hi=u.max(0), low=float(X0[j + at0[k], 1].min())))
    if not ch: return uv2, None
    px, pos = pack([c['hi'] - c['lo'] for c in ch], S); im = np.zeros((S, S, 3), np.float32); im[..., :2] = .5; im[..., 2] = .5; have = np.zeros((S, S), bool); own = np.full(len(X0), -1)
    for i, (c, (x, y)) in enumerate(zip(ch, pos)): q = (c['uv'] - c['lo']) * px; uv2[c['j'], 0] = (x + q[:, 0]) / S; uv2[c['j'], 1] = 1 - (y + (c['hi'] - c['lo'])[1] * px - q[:, 1]) / S; own[c['j']] = i
    done = {}
    def two(f):
        if id(f) in done: return done[id(f)]
        g2, x = f.two; N = normals(x, g2.TP); k = len(f.base.uv); se = {g2.pt[a] for a, _ in g2.sewn}; se = np.isin(g2.pt, list(se)); bo = np.isin(g2.pt, [i for e in g2.border for i in e]); ds, dh = np.full(len(g2.uv), .5), np.full(len(g2.uv), .5)
        for c in np.unique(g2.pid):
            m = np.where(g2.pid == c)[0]
            if se[m].any(): ds[m] = cKDTree(g2.uv[m[se[m]]]).query(g2.uv[m])[0]
            if bo[m].any(): dh[m] = cKDTree(g2.uv[m[bo[m]]]).query(g2.uv[m])[0]
        I = np.r_[g2.TP[:, 0], g2.TP[:, 1], g2.TP[:, 2]]; J = np.r_[g2.TP[:, 1], g2.TP[:, 2], g2.TP[:, 0]]; A = sp.csr_matrix((np.ones(2 * len(I)), (np.r_[I, J], np.r_[J, I])), (g2.n, g2.n)); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; cv = 0
        for it in (3, 10, 26):
            y = x.astype(np.float64)
            for _ in range(it): y = D @ y
            cv = cv + np.clip(((x - y) * N).sum(1) / (.00018 * it ** .8), -1, 1) / 3          # ridges up, valleys down
        done[id(f)] = (g2, x, N, ds, dh, cv); return done[id(f)]
    To = T0[(own[T0] >= 0).all(1) & (own[T0] == own[T0][:, :1]).all(1)]; fold = np.zeros(len(X0), bool)
    for k, q in enumerate(parts):
        if getattr(q, 'inn', None) is not None and getattr(q, 'ref', None) is not None: fold[at0[k]:at0[k] + q.n] = q.inn > 0
    To = To[~fold[To].any(1)]; P = np.c_[uv2[:, 0] * S, (1 - uv2[:, 1]) * S]; tl, bl = uvmap(To, P, S, S); ml = tl >= 0; B = np.c_[1 - bl[ml].sum(1), bl[ml]][:, :, None]; Nl = (N0[To[tl[ml]]] * B).sum(1); t = To[tl[ml]]; d1, d2 = X0[t[:, 1]] - X0[t[:, 0]], X0[t[:, 2]] - X0[t[:, 0]]; a1, a2 = uv2[t[:, 1]] - uv2[t[:, 0]], uv2[t[:, 2]] - uv2[t[:, 0]]; D = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]; U = (d1 * a2[:, 1:] - d2 * a1[:, 1:]) * np.sign(D)[:, None]; V = (d2 * a1[:, :1] - d1 * a2[:, :1]) * np.sign(D)[:, None]; Nl /= np.linalg.norm(Nl, axis=1, keepdims=True) + 1e-9; U -= Nl * (U * Nl).sum(1, keepdims=True); U /= np.linalg.norm(U, axis=1, keepdims=True) + 1e-12; W = np.cross(Nl, U); W *= np.sign((W * V).sum(1, keepdims=True)) + (np.sign((W * V).sum(1, keepdims=True)) == 0)
    Nh = np.zeros((S, S, 3), np.float32); F = np.zeros((S, S, 3), np.float32); mh = np.zeros((S, S), bool); UV = np.zeros((S, S, 2), np.float32); import lived; SO = np.zeros((S, S, 4), np.float32); VA = np.full((S, S, 3), .5, np.float32); MF = np.ones((S, S), np.float32); MH = np.zeros((S, S), np.float32); LIN = np.zeros((S, S), np.float32)
    for c, (x, y) in zip(ch, pos):
        g2, xx, N, ds, dh, cv = two(c['f']); tt = g2.T[g2.pid[g2.T[:, 0]] == c['pid']]; q = (g2.uv + c['d'] - c['lo']) * px; h = (c['hi'] - c['lo'])[1] * px; w = (c['hi'] - c['lo'])[0] * px; x0, y0, x1, y1 = max(x - 4, 0), max(y - 4, 0), min(int(x + w) + 5, S), min(int(y + h) + 5, S); ta, ba = uvmap(tt, np.c_[x + q[:, 0] - x0, y + h - q[:, 1] - y0], x1 - x0, y1 - y0); m = ta >= 0; i = tt[ta[m]]; bb = np.c_[1 - ba[m].sum(1), ba[m]]; sl = (slice(y0, y1), slice(x0, x1)); z = Nh[sl]; z[m] = (N[g2.pt[i]] * bb[:, :, None]).sum(1); z = F[sl]; z[m] = np.stack([(ds[i] * bb).sum(1), (dh[i] * bb).sum(1), (cv[g2.pt[i]] * bb).sum(1)], 1); z = UV[sl]; uu = (g2.uv[i] * bb[:, :, None]).sum(1); z[m] = uu; over = c['d'] > 0; nm_ = g2.panels[c['pid']].name; sl_ = nm_[0] == 's' and nm_[-1] in 'LR'; gar = next((w_ for w_ in s.garments if w_['g'] is g2.base), {}); bp = gar.get('belt'); yb_ = float(np.median(xx[:0, 1])) if bp is None or not bp.any() else float(s.run0['X'][0][s.base_at(g2.base):][:g2.base.n][bp][:, 1].mean()); XX = (xx[g2.pt[i]] * bb[:, :, None]).sum(1); NN = (N[g2.pt[i]] * bb[:, :, None]).sum(1); hf = lived.soil(s, uu, c['pid'], XX, NN, None, None, (c['hi'][1] - c['d'] - uu[:, 1]) if sl_ else np.full(len(uu), -1.), over, None if yb_ != yb_ else yb_, parts[c['k']].fab, px, s.seed + 31 * c['pid'] + 7 * c['k']); import colour; cv_ = (cv[g2.pt[i]] * bb).sum(1); kw_ = lived.look(s.who)['work']; z = VA[sl]; z[m] = colour.vat(s, uu, c['pid'], XX, NN, cv_, (dh[i] * bb).sum(1), (ds[i] * bb).sum(1), (c['hi'][1] - c['d'] - uu[:, 1]) if sl_ else np.full(len(uu), -1.), None if yb_ != yb_ else yb_, s.seed, kw_, c['k']); z = SO[sl]; z[m] = np.c_[hf]; q3 = lived.mends(s, c, uu, px, s.seed + 91 * c['pid'] + 13 * c['k']); so_ = SO[sl]; w_ = so_[m]; pa_ = q3[2] * (1 - w_[:, 3:]); al_ = w_[:, 3:] + pa_; w_[:, :3] = (w_[:, :3] * w_[:, 3:] + q3[3] * pa_) / np.maximum(al_, 1e-4); w_[:, 3:] = al_; so_[m] = w_; z = MF[sl]; z[m] = q3[0]; z = MH[sl]; z[m] = q3[1]; mh[sl] |= m; z = LIN[sl]; z[m] = parts[c['k']].fab in (2, 3)
    m = ml & mh; q = m[ml]; n = Nh[m]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; tx = np.stack([(n * U[q]).sum(1), (n * W[q]).sum(1), (n * Nl[q]).sum(1)], 1); tx[:, 2] = np.maximum(tx[:, 2], .25); tx[:, :2] /= tx[:, 2:]
    # smaller than a thread's width apart: creases, the sewn line, the turned hem with its stitches, all as height in metres
    u = UV[m]; ds, dh, cv = F[m].T; P3 = np.c_[u, np.full(len(u), s.seed * .37)]; r1 = np.abs(noise(P3, 34, 3, seed=5)); r2 = np.abs(noise(P3, 85, 2, seed=6)); mask = np.clip(.5 + 1.1 * noise(P3, 7, 2, seed=7), 0, 1.4) * (1 + .9 * LIN[m]); h = -.00085 * np.exp(-(r1 / .07) ** 2) * mask - .00040 * np.exp(-(r2 / .09) ** 2) * mask - .0011 * np.exp(-(ds / .0016) ** 2) + .0006 * np.exp(-((ds - .006) / .003) ** 2) * (1 + .8 * noise(P3, 130, 1, seed=8)) + .0009 * sm(.0150, .0125, dh) + MH[m]
    al = (u[:, 0] + u[:, 1]) * 1; st = np.exp(-((dh - .0115) / .0011) ** 2) * (np.sin(al * 2 * np.pi / .0065) > .25); h -= .0007 * st; H = np.zeros((S, S), np.float32); H[m] = h; fill = ~m; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf; ix = edt(fill, return_distances=False, return_indices=True); H = gf(H[ix[0], ix[1]], .7); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1))[m] * px / 2; gy = -(np.roll(H, -1, 0) - np.roll(H, 1, 0))[m] * px / 2; e = tx[:, :2] - np.c_[gx, gy]; l = np.sqrt((e ** 2).sum(1) + 1); im[m, :2] = e / l[:, None] * .5 + .5
    wear = 1 + .17 * np.clip(cv, 0, 1) - .20 * np.clip(-cv, 0, 1) - .30 * np.exp(-(ds / .0018) ** 2) - .16 * st + .22 * sm(.004, .0005, dh) * (.5 + noise(P3, 60, 2, seed=9)) - .10 * sm(.017, .012, dh) + .10 * np.exp(-(r1 / .05) ** 2) * mask + .07 * noise(P3, 22, 3, seed=11); im[m, 2] = np.clip(wear * MF[m], .35, 1.75) / 2; lived.spots(s, SO, ch, pos, px, S); SO[~m, 3] = 0; rim = (d_0 := edt(~m)) < 12; SO = SO[ix[0], ix[1]] * rim[..., None]; s.soil_ = SO; s.vat_ = VA[ix[0], ix[1]]; s.vat_[~rim] = .5; d_ = edt(fill); q = im[ix[0], ix[1]]; im = np.where((d_ < 12)[..., None], q, np.array([.5, .5, .5], 'f')); im[:20, :20] = .5; return uv2, im, px
