"""Pattern cutting. A garment is a set of flat panels in metres (their coordinates are the texture coordinates, so the weave runs as it was cut),
joined at seams, laid loosely round the body and then dropped by the solver in core.c. Lengths that do not match at a seam become gathers."""
import numpy as np
from scipy.spatial import Delaunay
from core import *
class Path:
    def __init__(s, B): s.A, s.B = B[:-1], B[1:]
    def contains_points(s, X):
        r = np.zeros(len(X), bool); A, B = s.A, s.B
        for i in range(0, len(X), 4096):
            x, y = X[i:i + 4096, :1], X[i:i + 4096, 1:]; c = (A[:, 1] > y) != (B[:, 1] > y); d = B[:, 1] - A[:, 1]; d = np.where(d == 0, 1e-12, d); r[i:i + 4096] = (c & (x < (B[:, 0] - A[:, 0]) * (y - A[:, 1]) / d + A[:, 0])).sum(1) % 2
        return r
def arclen(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def resample(P, n): s = arclen(np.asarray(P, float)); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, np.asarray(P, float)[:, k]) for k in range(2)], 1)
class Panel:
    """edges: [(name, polyline)] running round the outline; place(uv) -> xyz"""
    def __init__(s, name, edges, place, h=.013, grain=0): s.name, s.edges, s.place, s.h, s.grain = name, [(n, np.asarray(P, float)) for n, P in edges], place, h, grain; s.cnt = {n: max(2, int(round(arclen(P)[-1] / h)) + 1) for n, P in s.edges}
    def mesh(s, rng):
        h = s.h; B = []; s.on = {}; k = 0
        for n, P in s.edges: q = resample(P, s.cnt[n]); s.on[n] = list(range(k, k + len(q) - 1)); B.append(q[:-1]); k += len(q) - 1
        N = [n for n, _ in s.edges]
        for i, n in enumerate(N): s.on[n] = s.on[n] + [s.on[N[(i + 1) % len(N)]][0]]
        B = np.concatenate(B); nb = len(B); pa = Path(np.r_[B, B[:1]]); lo, hi = B.min(0), B.max(0); g = h * .93; ny = int((hi[1] - lo[1]) / (g * .866)) + 2; nx = int((hi[0] - lo[0]) / g) + 2
        yy, xx = np.mgrid[0:ny, 0:nx]; X = np.stack([lo[0] + (xx + .5 * (yy % 2)) * g, lo[1] + yy * g * .866], -1).reshape(-1, 2); X += rng.normal(0, .16 * g, X.shape)
        from scipy.spatial import cKDTree
        X = X[pa.contains_points(X)]; X = X[cKDTree(B).query(X)[0] > .62 * h] if len(X) else X; P = np.r_[B, X]
        def tris(P):
            T = Delaunay(P).simplices; c = P[T].mean(1); T = T[pa.contains_points(c)]; a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; ar = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]; T[ar < 0] = T[ar < 0][:, ::-1]; return T[np.abs(ar) > 1e-7]
        for _ in range(3):
            T = tris(P); S = np.zeros_like(P); c = np.zeros(len(P))
            for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(S, T[:, a], P[T[:, b]]); np.add.at(S, T[:, b], P[T[:, a]]); np.add.at(c, T[:, a], 1); np.add.at(c, T[:, b], 1)
            P[nb:] = P[nb:] * .4 + .6 * (S / np.maximum(c, 1)[:, None])[nb:]
        T = tris(P); used = np.unique(T); mp = -np.ones(len(P), int); mp[used] = range(len(used)); 
        for i in range(nb):
            if mp[i] < 0: raise ValueError(f'{s.name}: loose outline point {i} {P[i]}')
        s.P, s.T = P[used], mp[T]; s.on = {n: [mp[i] for i in v] for n, v in s.on.items()}; return s
class Garment:
    def __init__(s, panels, seams, seed=1, mat=0, name='g', bendy=1., stiff=1e-7, thick=.004, belt=None, squash=6., gather=False):
        """seams: [((panel, edge), (panel, edge), flip)]"""
        rng = np.random.default_rng(seed); s.name = name; s.mat = mat; P = {p.name: p for p in panels}; s.panels = panels
        for (a, ea), (b, eb), *_ in seams: n = max(P[a].cnt[ea], P[b].cnt[eb]); P[a].cnt[ea] = P[b].cnt[eb] = n
        for _ in range(3):
            for (a, ea), (b, eb), *_ in seams: n = max(P[a].cnt[ea], P[b].cnt[eb]); P[a].cnt[ea] = P[b].cnt[eb] = n
        k = 0; s.off = {}
        for p_ in panels: p_.mesh(rng); s.off[p_.name] = k; k += len(p_.P)
        s.uv = np.concatenate([q.P for q in panels]); s.T = np.concatenate([q.T + s.off[q.name] for q in panels]); s.pid = np.concatenate([np.full(len(q.P), i) for i, q in enumerate(panels)]); X = []
        for q in panels:                                      # all faces look outwards
            x = q.place(q.P); t = q.T; n = np.cross(x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]); c = x[t].mean(1)
            if (n * (c - q.place.axis(c))).sum() < 0: m = s.off[q.name]; a = sum(len(r.T) for r in panels[:panels.index(q)]); s.T[a:a + len(t)] = s.T[a:a + len(t)][:, ::-1]
            X.append(x)
        X = np.concatenate(X)
        par = np.arange(k)
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        s.sewn = []
        for (a, ea), (b, eb), *fl in seams:
            A = [s.off[a] + i for i in P[a].on[ea]]; B = [s.off[b] + i for i in P[b].on[eb]]
            if not (fl and fl[0] == 'same'): B = B[::-1]
            assert len(A) == len(B), (a, ea, len(A), b, eb, len(B)); s.sewn += list(zip(A, B))
            for i, j in zip(A, B): par[find(i)] = find(j)
        root = np.array([find(i) for i in range(k)]); u, s.pt = np.unique(root, return_inverse=True); n = len(u); s.n = n; s.X = np.zeros((n, 3)); c = np.zeros(n); np.add.at(s.X, s.pt, X); np.add.at(c, s.pt, 1); s.X /= c[:, None]; s.TP = s.pt[s.T]; s.share = c
        # threads and bends with lengths from the flat pattern
        E = {}; op = {}
        for t in s.T:
            for a, b, c_ in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
                i, j, o = t[a], t[b], t[c_]; L_ = np.linalg.norm(s.uv[i] - s.uv[j]); key = tuple(sorted((s.pt[i], s.pt[j]))); E.setdefault(key, []).append(L_); op.setdefault(key, []).append((o, i, j))
        ed = [(a, b, (np.min if gather else np.mean)(l)) for (a, b), l in E.items() if a != b]; r = rng.permutation(len(ed)); ed = [ed[i] for i in r]; s.e = np.array([x[:2] for x in ed], I); s.el = np.array([x[2] for x in ed], F); s.ec = np.full(len(ed), stiff, F); bd = []; s.border = set()
        for key, o in op.items():
            if len(o) == 1: s.border.add(key)
            if len(o) < 2: continue
            (o1, i1, j1), (o2, i2, j2) = o[:2]; a, b = s.pt[o1], s.pt[o2]
            if a == b: continue
            if s.pid[o1] == s.pid[o2] and {i1, j1} == {i2, j2}: l = np.linalg.norm(s.uv[o1] - s.uv[o2]); w = 1.
            else:
                d = lambda o, i, j: abs(np.cross(np.r_[s.uv[j] - s.uv[i], 0], np.r_[s.uv[o] - s.uv[i], 0])[2]) / (np.linalg.norm(s.uv[j] - s.uv[i]) + 1e-9); l = np.hypot(d(o1, i1, j1) + d(o2, i2, j2), .3 * np.linalg.norm(s.uv[j1] - s.uv[i1])) * .98; w = 2.
            bd.append((a, b, l, w))
        r = rng.permutation(len(bd)); s.b = np.array([bd[i][:2] for i in r], I); s.bl = np.array([bd[i][2] for i in r], F); s.bc = np.array([bendy * 2.5e-5 * bd[i][3] for i in r], F)
        s.w = np.ones(n, F); s.thick = np.full(n, thick, F); s.belt = np.zeros(n, F); s.mu = np.full(n, .35, F); s.squash = squash; s.lay = np.zeros(n, I); s.rest = f3(s.X); s.uvp = np.zeros((n, 2)); s.uvp[s.pt] = s.uv
    def points(s, f): m = f(s.uv, s.pid); r = np.zeros(s.n, bool); r[s.pt[m]] = True; return r
def merge(gs):
    """several garments solved at once as layers"""
    m = Garment.__new__(Garment); k = np.cumsum([0] + [g.n for g in gs]); m.parts = gs; m.at = k; m.n = int(k[-1])
    for a in ('X', 'w', 'thick', 'belt', 'mu', 'rest'): setattr(m, a, np.concatenate([getattr(g, a) for g in gs]))
    m.lay = np.concatenate([g.lay * 0 + i for i, g in enumerate(gs)]).astype(I); m.e = np.concatenate([g.e + o for g, o in zip(gs, k)]).astype(I); m.b = np.concatenate([g.b + o for g, o in zip(gs, k)]).astype(I); m.TP = np.concatenate([g.TP + o for g, o in zip(gs, k)]).astype(I)
    for a in ('el', 'ec', 'bl', 'bc'): setattr(m, a, np.concatenate([getattr(g, a) for g in gs]).astype(F))
    m.squash = max(g.squash for g in gs); return m
