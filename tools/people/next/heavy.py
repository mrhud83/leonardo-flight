"""Heavy clothes: much cloth, real weight and real stiffness, solved in heavy.c. A gown is cut with gores (the width grows from the waist to the hem, more in the back), its points are 9 to 10 mm apart, and nothing is painted or wrinkled afterwards: the folds are what the cloth does under its weight, its belt and the body.
Numbers used (estimates from modern cloth of the same make): fulled broadcloth 480 g/m2, bending 4.5e-5 N m, 2 mm; homespun 420, 2.5e-5; linen 190, .5e-5, .6 mm."""
import ctypes as C, os, subprocess, hashlib, numpy as np
from core import HERE, f3, i3, p, normals, Tree, noise, CACHE
from scipy.spatial import cKDTree
_src = HERE + '/heavy.c'; SO = CACHE + 'heavy_' + hashlib.md5(open(_src, 'rb').read()).hexdigest()[:8] + '.so'
if not os.path.exists(SO): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', _src, '-lm', '-o', SO])
L = C.CDLL(SO); L.groups.restype = C.c_int
STUFF = dict(wool=(.48, 2.0e-5), felt=(.52, 7e-5), coarse=(.42, 2.5e-5), linen=(.19, .5e-5), twill=(.40, 1.5e-5))          # kg/m2, N m
def fall(g, fit, yb, n=14, seed=1, lift=.05, extra=None):
    """lays the skirt of a gown down in loose unequal pleats close to the legs, before its weight is let go: from the belt down the way round is kept, the surplus goes into the pleats"""
    X = g.X; H = fit.H; r = np.random.default_rng(seed); zc = float(fit.at(fit.f, np.array([H['thighL'][1]]))[0] + fit.at(fit.b, np.array([H['thighL'][1]]))[0]) / 2; y = X[:, 1]; lo = y < yb; m = np.zeros(g.n); mu = g.metric[0](g.uv, g.pid); hw = np.zeros(g.n); nm = [q.name for q in g.panels]; tr = np.zeros(g.n); back = np.zeros(g.n, bool); body = np.zeros(g.n, bool)
    for c, k in enumerate(nm):
        if k[0] in 'fb': i = g.pid == c; w = g.widths[k]; m[g.pt[i]] = mu[i] if k != 'zz' else 0; hw[g.pt[i]] = w(g.uv[i, 1]); tr[g.pt[i]] = np.clip(g.uv[i, 0] / np.maximum(w(g.uv[i, 1]), 1e-3), -1, 1); back[g.pt[i]] = k[0] == 'b'; body[g.pt[i]] = True
    more_ = np.zeros(g.n) if extra is None else extra; old_ = X.copy(); i = np.where(body & (y < fit.yu - .02))[0]; th = tr[i] * np.pi / 2; th = np.where(back[i], np.pi - th, th); d = yb - y[i]; hip = H['thighL'][1]; yy = np.maximum(y[i], hip); ax = fit.at(fit.a, yy) + .012 + .05 * sm(0, .3, d) + .07 * d; az = (fit.at(fit.f, yy) - fit.at(fit.b, yy)) / 2 + .012 + .05 * sm(0, .3, d) + .07 * d; per = np.pi * (3 * (ax + az) - np.sqrt((3 * ax + az) * (ax + 3 * az))); ratio = np.maximum(4 * (hw[i] + more_[i]) / per, 1.)
    a = r.uniform(0, 6.28, 6); ph = n * th + 1.5 * np.sin(2 * th + a[0]) + 1.1 * np.sin(3 * th + a[1]) + .9 * np.sin(5 * th + a[2]); loc = n + 3 * np.cos(2 * th + a[0]) + 3.3 * np.cos(3 * th + a[1]) + 4.5 * np.cos(5 * th + a[2]); rm = (ax + az) / 2; A = 2. * np.sqrt(np.maximum(ratio - 1, 0)) * rm / np.maximum(np.abs(loc), 6); A = np.minimum(A, .085) * (1 + .25 * np.sin(3 * th + a[3]) + .2 * np.sin(7 * th + a[4])) * (.45 + .55 * sm(-.02, .14, d)) * sm(-.42, -.06, d); w = A * np.sin(ph); g.pleat = np.full((g.n, 3), np.nan); g.pleat[i] = np.c_[th, ph, loc]; X[i, 0] = (ax + A * .5 + w) * np.sin(th); X[i, 2] = zc + (az + A * .5 + w) * np.cos(th); zc_ = 0; bl = sm(-.34, -.10, d)[:, None]; X[i] = old_[i] * (1 - bl) + X[i] * bl; k = body & (y < fit.yu - .05); X[k, 1] += lift * sm(0, .16, fit.yu - .05 - y[k])
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
class HC(C.Structure): _fields_ = [(k, C.c_int) for k in ('n', 'ne', 'nh', 'nt', 'ge', 'gh', 'nbt', 'threads')] + [(k, C.c_void_p) for k in ('e', 'h', 't', 'es', 'hs', 'bt', 'lay', 'tri', 'el', 'ea', 'hk', 'ha', 'w', 'thick', 'belt', 'mu', 'rest')] + [(k, C.c_float) for k in ('self', 'dt', 'damp', 'drag', 'grav', 'floor_y')] + [('wind', C.c_float * 3), ('floorv', C.c_float * 3)]
def gores(g, flare):
    """the gores of a piece cut wider below: a thread in the middle of a gore hangs straight although the pattern is drawn as one trapeze. flare: {panel: (half width(y), y where the gores begin, where they sit 0..1 from the middle, seed)}. -> lengths(uv1, uv2, pid)"""
    def phi(m, at, wd=.055): a = np.abs(m); z = .35 * a; s_ = .65 / sum(k for _, k in at); f = z + sum(s_ * k * (1 / (1 + np.exp(-(a - c) / wd)) - 1 / (1 + np.exp(c / wd))) for c, k in at); f1 = .35 + sum(s_ * k * (1 / (1 + np.exp(-(1 - c) / wd)) - 1 / (1 + np.exp(c / wd))) for c, k in at); return np.sign(m) * f / f1
    tab = {}
    for c, (w, y0, at) in flare.items():
        ys = np.linspace(g.uv[:, 1].min() - .02, y0, 90); ms = np.linspace(-1, 1, 801); w0 = float(w(y0)); tab[c] = (ys, ms, w0, [w0 * ms + (float(w(y)) - w0) * phi(ms, at) for y in ys], w, y0, at)
    def coord(uv, pid):
        m = np.zeros(len(uv))
        for c, (ys, ms, w0, U, w, y0, at) in tab.items():
            i = np.where((pid == c) & (uv[:, 1] < y0))[0]; f = np.clip((uv[i, 1] - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001); k = f.astype(int); f = f - k
            for q in np.unique(k): j = k == q; a = np.interp(uv[i[j], 0], U[q], ms); b = np.interp(uv[i[j], 0], U[q + 1], ms); m[i[j]] = a * (1 - f[j]) + b * f[j]
        return m
    def lengths(a, b, pid, ma, mb):
        d = a - b
        for c, (ys, ms, w0, U, w, y0, at) in tab.items():
            i = np.where(pid == c)[0]; fa, fb = np.maximum(w(np.minimum(a[i, 1], y0)) - w0, 0), np.maximum(w(np.minimum(b[i, 1], y0)) - w0, 0); d[i, 0] -= (fa - fb) * phi((ma[i] + mb[i]) / 2, at)
        return d
    return coord, lengths
def physics(g, fab='wool'):
    """threads, bends and masses of a garment from its pattern -> dict"""
    dens, B = STUFF.get(fab, STUFF['wool']); m = g.metric[0](g.uv, g.pid) if getattr(g, 'metric', None) else None; dist = (lambda i, j: g.metric[1](g.uv[i].copy(), g.uv[j], g.pid[i], m[i], m[j])) if m is not None else (lambda i, j: g.uv[i] - g.uv[j]); T = g.T; E = np.concatenate([T[:, [0, 1, 2]], T[:, [1, 2, 0]], T[:, [2, 0, 1]]]); d = dist(E[:, 0], E[:, 1]); l = np.linalg.norm(d, axis=1); lt = l.reshape(3, -1); s_ = lt.sum(0) / 2; A = np.sqrt(np.maximum(s_ * (s_ - lt[0]) * (s_ - lt[1]) * (s_ - lt[2]), 1e-14)); M = np.zeros(g.n); [np.add.at(M, g.pt[T[:, c]], A / 3 * dens) for c in range(3)]
    # long threads that only hold against pulling: weight is carried up to belt and shoulder at once, the cloth does not sag like rubber
    from scipy.spatial import cKDTree; lo_e, lo_l = [], []; mm = m if m is not None else np.zeros(len(g.uv))
    for c in np.unique(g.pid):
        i = np.where(g.pid == c)[0]; w_ = np.ptp(g.uv[i, 0]); q = np.c_[np.where(mm[i] != 0, mm[i] * w_ / 4, g.uv[i, 0]), g.uv[i, 1]]; t_ = cKDTree(q)
        for h_ in (.05, .13, .34, .70):
            d_, j_ = t_.query(q + [0, h_]); ok_ = d_ < .012; a_, b_ = i[ok_], i[j_[ok_]]; l_ = np.linalg.norm(dist(a_, b_), axis=1); k_ = g.pt[a_] != g.pt[b_]; lo_e.append(np.c_[g.pt[a_], g.pt[b_]][k_]); lo_l.append(l_[k_] * 1.006)
    bo = np.array([i for e in g.border for i in e], int); M[np.unique(bo)] *= 1.9          # the turned hem is double
    pe = g.pt[E[:, :2]]; key = np.sort(pe, 1); k = key[:, 0].astype(np.int64) * g.n + key[:, 1]; u, j, iv, c = np.unique(k, return_index=True, return_inverse=True, return_counts=True); iv = iv.ravel(); el = np.bincount(iv, l) / c; dd = np.abs(d[j]); bias = np.clip(2 * dd[:, 0] * dd[:, 1] / (l[j] ** 2 + 1e-12), 0, 1)          # 1 = across the threads
    ok = key[j, 0] != key[j, 1]; EA = el / (dens * 0 + 1) ; stretch = 900. * .0087; shear = 60. * .0087; ks = (stretch * (1 - bias) + shear * bias) / np.maximum(el, 1e-4); ea = 1 / ks
    o = np.argsort(iv, kind='stable'); st = np.r_[0, np.cumsum(c)][:-1]; two = np.where((c == 2) & ok)[0]; a, b = o[st[two]], o[st[two] + 1]; nt = len(T); i0, i1 = g.pt[E[a, 0]], g.pt[E[a, 1]]; o1, o2 = g.pt[E[a, 2]], g.pt[E[b, 2]]; good = (o1 != o2) & (o1 != i0) & (o2 != i0) & (o1 != i1) & (o2 != i1); two, a, b, i0, i1, o1, o2 = (q[good] for q in (two, a, b, i0, i1, o1, o2))
    def cots(h, first):
        """cotangents at the two ends of the edge in triangle h, for the ends i0 and i1"""
        t = h % nt; s0 = h // nt; L0, L1, L2 = lt[s0, t], lt[(s0 + 1) % 3, t], lt[(s0 + 2) % 3, t]; Ar = A[t]; ca, cb = (L0 ** 2 + L2 ** 2 - L1 ** 2) / (4 * Ar), (L0 ** 2 + L1 ** 2 - L2 ** 2) / (4 * Ar); same = g.pt[E[h, 0]] == first; return np.where(same, ca, cb), np.where(same, cb, ca), Ar
    c1a, c1b, A1 = cots(a, i0); c2a, c2b, A2 = cots(b, i0); K = np.stack([c1b + c2b, c1a + c2a, -c1a - c1b, -c2a - c2b], 1); K = np.clip(K, -12, 12); seam = g.pid[E[a, 0]] != g.pid[E[b, 0]]; h = np.stack([i0, i1, o1, o2], 1); ha = (A1 + A2) / (3 * B * np.where(seam, 2.5, 1.))
    lo_e, lo_l = np.concatenate(lo_e), np.concatenate(lo_l); return dict(M=M, e=np.r_[key[j][ok], lo_e], el=np.r_[el[ok], lo_l], ea=np.r_[ea[ok], np.full(len(lo_l), -1.)], h=h, hk=K, ha=ha)
class Heavy:
    """same use as drape.Sim"""
    def __init__(s, g, bt, bp, dt=1 / 60, steps=12, self_=.0072, damp=.985, drag=.9, floor=.004, fabs=None, threads=3):
        s.g = g; s.bt = i3(bt); s.p0 = f3(bp); s.n0 = normals(s.p0, s.bt); s.tree = Tree(s.p0, s.bt); s.x = f3(g.X).copy(); s.v = np.zeros_like(s.x); s.dt, s.steps, s.self_, s.damp, s.drag, s.floor, s.th = dt, steps, self_, damp, drag, floor, threads
        gs = getattr(g, 'parts', [g]); at = getattr(g, 'at', [0, g.n]); ph = [physics(q, f) for q, f in zip(gs, fabs or ['wool'] * len(gs))]; cat = lambda k, o: np.concatenate([q[k] + (z if o else 0) for q, z in zip(ph, at)]); e, h = i3(cat('e', 1)), i3(cat('h', 1)); s.M = cat('M', 0); oe, oh, es, hs = np.zeros(len(e), np.int32), np.zeros(len(h), np.int32), np.zeros(66, np.int32), np.zeros(66, np.int32); rng = np.random.default_rng(1); q1, q2 = rng.permutation(len(e)), rng.permutation(len(h)); e, h = i3(e[q1]), i3(h[q2]); s.ge = L.groups(g.n, len(e), 2, p(e), p(oe), p(es)); s.gh = L.groups(g.n, len(h), 4, p(h), p(oh), p(hs))
        s.A = dict(e=i3(e[oe]), h=i3(h[oh]), t=i3(g.TP), es=es, hs=hs, lay=i3(g.lay), el=f3(cat('el', 0)[q1][oe]), ea=f3(cat('ea', 0)[q1][oe]), hk=f3(cat('hk', 0)[q2][oh]), ha=f3(cat('ha', 0)[q2][oh]), w=f3(np.where(g.w > 0, 1 / s.M, 0)), thick=f3(g.thick), belt=f3(g.belt), mu=f3(g.mu), rest=f3(g.rest))
    def clear(s, gap=.006, it=8):
        for _ in range(it):
            d, c, n = s.tree.signed(s.x, s.n0, .5); m = d < gap
            if not m.any(): break
            s.x[m] = f3(c + n * gap)[m]
    def step(s, bp=None, grav=9.8, wind=(0, 0, 0), floorv=(0, 0, 0), damp=None, drag=None, belt=None, steps=None, self_=None):
        A = s.A; p1 = s.p0 if bp is None else f3(bp); n1 = s.n0 if bp is None else normals(p1, s.bt); be = A['belt'] if belt is None else f3(belt); s.tree.refit(p1); t, _, _ = s.tree.near(s.x, .09); bi = np.where(be > 0)[0]
        if len(bi): t[bi] = s.tree.near(s.x[bi], .45)[0]
        t = i3(t); k = HC(s.g.n, len(A['e']), len(A['h']), len(A['t']), s.ge, s.gh, len(s.bt), s.th, *[C.cast(p(a), C.c_void_p) for a in (A['e'], A['h'], A['t'], A['es'], A['hs'], s.bt, A['lay'], t, A['el'], A['ea'], A['hk'], A['ha'], A['w'], A['thick'], be, A['mu'], A['rest'])], s.self_ if self_ is None else self_, s.dt, damp or s.damp, s.drag if drag is None else drag, grav, s.floor, (C.c_float * 3)(*wind), (C.c_float * 3)(*floorv))
        L.heavy_step(C.byref(k), p(s.p0), p(p1), p(s.n0), p(n1), steps or s.steps, p(s.x), p(s.v)); s.p0, s.n0 = p1, n1; s.tree.P = p1
        if not np.isfinite(s.x).all(): raise FloatingPointError('cloth blew up')
# ---- cutting and wearing
def skirt_fall(g, fit, top, full, n=26, seed=1):
    """a skirt of straight widths gathered to a bodice: even small gathers at the waist that join into fewer, deeper folds below"""
    X = g.X; H = fit.H; r = np.random.default_rng(seed); i, x, bk = [], [], []
    for c, q in enumerate(g.panels):
        if q.name[0] == 'k': k = np.where(g.pid == c)[0]; u, j = np.unique(g.pt[k], return_index=True); i.append(u); x.append(g.uv[k[j], 0]); bk.append(np.full(len(u), q.name[1] == 'b'))
    i, x, bk = np.concatenate(i), np.concatenate(x), np.concatenate(bk); th = np.clip(x / (full / 2), -1, 1) * np.pi / 2; th = np.where(bk, np.pi - th, th); y = X[i, 1]; d = top - y; hip = H['thighL'][1]; zc = float(fit.at(fit.f, np.array([hip]))[0] + fit.at(fit.b, np.array([hip]))[0]) / 2; yy = np.maximum(y, hip); wide = .012 + .06 * sm(0, .22, d) + .05 * d; ax = fit.at(fit.a, yy) + wide; az = (fit.at(fit.f, yy) - fit.at(fit.b, yy)) / 2 + wide; per = np.pi * (3 * (ax + az) - np.sqrt((3 * ax + az) * (ax + 3 * az))); ratio = np.maximum(2 * full / per, 1.)
    a = r.uniform(0, 6.28, 6); wob = [(c * r.uniform(.7, 1.2), m, a[q]) for q, (c, m) in enumerate(((1.6, 2), (1.2, 3), (1., 5)))]; ph = n * th + sum(c * np.sin(m * th + z) for c, m, z in wob); loc = n + sum(c * m * np.cos(m * th + z) for c, m, z in wob); A = 2. * np.sqrt(ratio - 1) * (ax + az) / 2 / np.maximum(np.abs(loc), 9) * (.25 + .75 * sm(0, .10, d)); A = np.minimum(A, .07); w = A * np.sin(ph) * (1 + .2 * np.sin(3 * th + a[3])); g.pleat = np.full((g.n, 3), np.nan); g.pleat[i] = np.c_[th, ph, loc]; m = d > .004; X[i[m], 0] = ((ax + A * .5 + w) * np.sin(th))[m]; X[i[m], 2] = (zc + (az + A * .5 + w) * np.cos(th))[m]; g.around_ = 2 * full; g.soft_ = True; g.thick[:] = np.maximum(g.thick, .006); g.heavy = True
def apron_cut(fit, top, hem, half, h=.011, seed=1, name='apron'):
    """a width of linen hung from the waist in front, over everything"""
    from cut import Panel, Garment; r = np.random.default_rng(seed); H = fit.H; hip = H['thighL'][1]; zc = float(fit.at(fit.f, np.array([hip]))[0] + fit.at(fit.b, np.array([hip]))[0]) / 2
    def place(P): x, y = P[:, 0], P[:, 1]; d = top - y; yy = np.maximum(y, hip); q = .035 + .15 * sm(0, .05, d) + .05 * sm(.05, .2, d) + .06 * d; ax, az = fit.at(fit.a, yy) + q, (fit.at(fit.f, yy) - fit.at(fit.b, yy)) / 2 + q; th = x / (ax + az) * 2; return np.stack([ax * np.sin(th), y, zc + az * np.cos(th)], 1)
    place.axis = lambda X: np.stack([X[:, 0] * 0, X[:, 1], X[:, 2] * 0 + zc], 1); lo = [[x, hem + .008 * np.sin(x * 9 + seed)] for x in np.linspace(half * 1.06, -half * 1.06, 24)]; g = Garment([Panel('a', [('top', [[-half * .86, top], [half * .86, top]]), ('L', [[half * .86, top], lo[0]]), ('hem', lo), ('R', [lo[-1], [-half * .86, top]])], place, h)], [], seed=seed, name=name, thick=.0045); g.thick[:] = .0045; g.heavy = True; g.flat_ = np.zeros(g.n); g.flat_[g.pt] = g.uv[:, 0]; return g
def gathered(g, much, rim=.010, run=.035):
    """more cloth across than the pattern shows, gathered into neck band and shoulder seam: the folds start there and go on down through the belt. much: share of extra width in the front and back pieces"""
    from scipy.spatial import cKDTree; co, le = g.metric; top = np.zeros(len(g.uv))
    for c, pa in enumerate(g.panels):
        if pa.name[0] not in 'fb': continue
        i = np.where(g.pid == c)[0]; E = [np.asarray(b) for a, b in pa.edges if a == 'neck' or a[:2] == 'sh']; q = np.concatenate([np.stack([np.interp(np.linspace(0, len(e) - 1, 120), np.arange(len(e)), e[:, k]) for k in (0, 1)], 1) for e in E]); top[i] = cKDTree(q).query(g.uv[i])[0]
    t_ = cKDTree(np.c_[g.uv, g.pid * 9.]); f = much * sm(rim, rim + run, top)
    def lengths(a, b, pid, ma, mb): d = le(a, b, pid, ma, mb); k = (f[t_.query(np.c_[a, pid * 9.])[1]] + f[t_.query(np.c_[b, pid * 9.])[1]]) / 2; d[:, 0] *= 1 + k; return d
    g.metric = (co, lengths); return f
def gown_cut(fit, hem, around, seed=1, h=.011, ease=1.28, waist=1.22, front=.44, n=20, belt=None, neck=(.056, .050, .008), sleeve=None, lift=.09, much=.34, **k):
    """a gown or tunic with gores. around: metres of cloth round the hem; front: share of it in front"""
    from wear import tunic; full = (around * front / 2, around * (1 - front) / 2, waist); g = tunic(fit, hem, ease=ease, neck=neck, sh=k.pop('sh', 1.06), sleeve=sleeve or dict(len=1.08, top=.225, elbow=.19, cuff=.092, cap=.075), h=h, seed=seed, full=full, **k); ch = fit.girth(fit.yu - .03) * ease / 4 * waist; yw = fit.waist + .03; W = lambda e: (lambda y: np.interp(y, [hem, yw], [e, ch])); pa = {q.name: i for i, q in enumerate(g.panels)}; r = np.random.default_rng(seed); j = lambda *q: [(c + r.uniform(-.06, .06), w * r.uniform(.8, 1.25)) for c, w in q]
    g.metric = gores(g, {pa['f']: (W(full[0]), yw, j((.30, 1.), (.78, .7))), pa['b']: (W(full[1]), yw, j((.05, .8), (.42, 1.), (.80, .8)))}); g.widths = dict(f=W(full[0]), b=W(full[1])); ga = gathered(g, much); ex = np.zeros(g.n); ex[g.pt] = ga * ch; fall(g, fit, (belt or fit.waist) - lift + .02, n=n, seed=seed, lift=lift, extra=ex); g.thick[:] = .0092; g.heavy = True; g.lift_ = lift; g.around_ = 4 * ch * (1 + much); return g
def arms_first(sk, M, a, arms=1.):
    """rest pose -> pose M, the arms at once"""
    from anim import locals_, pose, BI; from scipy.spatial.transform import Rotation as Ro
    R = {b: Ro.from_rotvec(Ro.from_matrix(r).as_rotvec() * (max(a, arms) if b[:-1] in ('clav', 'uarm', 'farm', 'hand') else a)).as_matrix() for b, r in locals_(M).items()}; H = sk.H['pelvis']; return pose(sk.H, R, (M[BI['pelvis']] @ np.r_[H, 1] - H) * a)
class Worn(Heavy):
    """the clothes of one person on the moving body. Cloth of the trunk and the skirt does not feel the forearms and hands as a wall: they are always outside it"""
    def __init__(s, per, g, bp, **k):
        from person import TB, WB, BI; super().__init__(g, TB, bp, **k); w = WB[:, [BI[b + d] for b in ('farm', 'hand') for d in 'LR']].sum(1); arm = (w[TB] > .5).all(1); s.ia, s.ib = np.where(arm)[0], np.where(~arm)[0]; s.ta, s.tb = i3(s.bt[s.ia]), i3(s.bt[s.ib]); s.treeb, s.treea = Tree(s.p0, s.tb), Tree(s.p0, s.ta); o = 0; inn = np.zeros(g.n, bool); s.pel = BI['pelvis']
        for q in getattr(g, 'parts', [g]):
            m = np.zeros(q.n, bool)
            for c, pa in enumerate(q.panels):
                if pa.name[0] != 's': m[q.pt[q.pid == c]] = True
            inn[o:o + q.n] = m; o += q.n
        s.inner = np.where(inn)[0]; s.mid = (s.p0[:, [0, 2]].min(0) + s.p0[:, [0, 2]].max(0)) / 2; s.core = WB[:, BI['pelvis']] > .5; s.tied = s.sewn = s.top = None
    def hold(s, p1):
        """the cloth under the belt: laid in pleats, pressed flat, carried along by the waist; the belt stays level"""
        if s.sewn is not None: b_, j, gp = s.sewn; d = p1[j].mean(1) + normals(p1, s.bt)[j].mean(1) * gp[:, None] - s.x[b_]; l = np.linalg.norm(d, axis=1, keepdims=True); s.v[b_] = f3(d * np.minimum(1, s.pull / (l + 1e-9)) / s.dt)
        if s.tied is None: return
        b_, X_, j, r0 = s.tied; h = p1[j].mean(1) - r0; h[:, 1] = h[:, 1].mean(); d = X_ + h - s.x[b_]; l = np.linalg.norm(d, axis=1, keepdims=True); s.v[b_] = f3(d * np.minimum(1, s.pull / (l + 1e-9)) / s.dt)
    def step(s, bp=None, grav=9.8, wind=(0, 0, 0), floorv=(0, 0, 0), damp=None, drag=None, belt=None, steps=None, self_=None):
        A = s.A; p1 = s.p0 if bp is None else f3(bp); n1 = s.n0 if bp is None else normals(p1, s.bt); be = A['belt'] if belt is None else f3(belt); [q.refit(p1) for q in (s.tree, s.treeb, s.treea)]; t = i3(s.tree.near(s.x, .09)[0]); i = s.inner; r = np.full(len(i), .09, np.float32); ti = s.treeb.near(s.x[i], .09)[0]; b = np.where(be[i] > 0)[0]
        if len(b): ti[b] = s.treeb.near(s.x[i[b]], .45)[0]
        t[i] = np.where(ti >= 0, s.ib[ti], -1); t = i3(t); k = HC(s.g.n, len(A['e']), len(A['h']), len(A['t']), s.ge, s.gh, len(s.bt), s.th, *[C.cast(p(a), C.c_void_p) for a in (A['e'], A['h'], A['t'], A['es'], A['hs'], s.bt, A['lay'], t, A['el'], A['ea'], A['hk'], A['ha'], A['w'], A['thick'], be, A['mu'], A['rest'])], s.self_ if self_ is None else self_, s.dt, damp or s.damp, s.drag if drag is None else drag, grav, s.floor, (C.c_float * 3)(*wind), (C.c_float * 3)(*floorv)); s.hold(p1); L.heavy_step(C.byref(k), p(s.p0), p(p1), p(s.n0), p(n1), steps or s.steps, p(s.x), p(s.v)); s.p0, s.n0 = p1, n1
        for q in (s.tree, s.treeb, s.treea): q.P = p1
        d, c, nn = s.treea.signed(s.x[i], n1, .03); m = np.where(d < .008)[0]
        if len(m):
            ax = p1[s.core].mean(0); u = ax - s.x[i[m]]; u[:, 1] = 0; u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-6; g_ = np.minimum(.008 - d[m], .012)[:, None] * u; s.x[i[m]] += f3(g_); s.v[i[m]] *= .6
        if s.top is not None:          # an apron lies on the ridges of the folds below it
            a, u = s.top; c = p1[s.core].mean(0); q = s.x[u] - c; th = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]); E = np.zeros((200, 110), np.float32); I = lambda th, y: (np.clip(((th + np.pi) / (2 * np.pi) * 200).astype(int), 0, 199), np.clip((y / .016).astype(int), 0, 109)); np.maximum.at(E, I(th, s.x[u, 1]), r); from scipy.ndimage import maximum_filter, uniform_filter; from scipy.ndimage import map_coordinates; E = maximum_filter(E, (3, 3), mode=('wrap', 'nearest')); E = uniform_filter(uniform_filter(E, (3, 3), mode=('wrap', 'nearest')), (3, 3), mode=('wrap', 'nearest')); q = s.x[a] - c; r = np.hypot(q[:, 0], q[:, 2]); need = map_coordinates(E, [(np.arctan2(q[:, 0], q[:, 2]) + np.pi) / (2 * np.pi) * 200 - .5, s.x[a, 1] / .016 - .5], order=1, mode='nearest') + .004 - r; m = (need > 0) & ((q[:, 2] > -.02) | s.round_); g_ = np.minimum(need[m], .012)[:, None] * q[m] / r[m, None]; g_[:, 1] = 0; s.x[a[m]] += f3(g_); s.v[a[m]] = f3(s.v[a[m]] * .8 + g_ / s.dt * .25)
        if not np.isfinite(s.x).all(): raise FloatingPointError('cloth blew up')
VERSION = b'i2'
def run(s, clip, frames, dur, speed=0., loops=1, fps=60, once=False, way=None, axis=2, log=True, settle=150, **k):
    """same as Person.run_ for heavy clothes"""
    import time; from cut import merge; from person import skin, WB, BI; t0 = time.time(); g = merge([w['g'] for w in s.garments]) if len(s.garments) > 1 else s.garments[0]['g']; M0 = s.sk.solve(clip(0.)); fabs = [w['fab'] for w in s.garments]
    hk = hashlib.md5(VERSION + open(_src, 'rb').read()); [hk.update(np.asarray(a, np.float64).round(6).tobytes()) for a in (g.X, g.uvp if hasattr(g, 'uvp') else g.X, s.VB, dur, speed, frames, loops, fps, settle, int(once), int(bool(way)))]; hk.update(repr([(w['fab'], STUFF.get(w['fab']), w['gap'], int(np.sum(w['belt'])) if w['belt'] is not None else 0, int(np.sum(w['pin'])) if w['pin'] is not None else 0, w['pin_gap'], float(np.sum(w['close'])) if w['close'] is not None else 0, w.get('tie')) for w in s.garments]).encode()); [hk.update(np.round(s.sk.solve(clip(q / 7.)), 5).tobytes()) for q in range(7)]; cf = CACHE + 'hv_' + hk.hexdigest()[:12] + '.npz'
    if os.path.exists(cf): z = np.load(cf); print('  kept from before', flush=True); return dict(M=z['M'], X=z['X'].astype(np.float32), g=g, dur=dur, speed=speed, frames=frames)
    pts = lambda M: skin(s.VB, WB, M); Ms = arms_first(s.sk, M0, 0., 0.); W = weights_of(s, g); x0 = g.X; x1 = np.einsum('nij,nj->ni', np.einsum('nb,bij->nij', W, Ms)[:, :, :3], x0) + np.einsum('nb,bi->ni', W, Ms[:, :, 3]); g.X = x1; bt = np.zeros(g.n, bool); gp = np.zeros(g.n, np.float32); cl = np.zeros(g.n, np.float32); o = 0
    for w in s.garments:
        if w['belt'] is not None: bt[o:o + w['g'].n] = w['belt']; gp[o:o + w['g'].n] = max(w['gap'], .011)
        if w.get('close') is not None: cl[o:o + w['g'].n] = np.where(bt[o:o + w['g'].n], 0, w['close'])
        o += w['g'].n
    mu0 = g.mu.copy(); g.mu[bt] = 3.; of = np.cumsum([0] + [w['g'].n for w in s.garments]); top_ = [(k, w['g']) for k, w in zip(of, s.garments) if getattr(w['g'], 'flat_', None) is not None or getattr(w['g'], 'over_', False)]; lay0 = np.array(g.lay).copy(); g.lay = lay0.copy()
    for k, q in top_: g.lay[k:k + q.n] += 50
    sim = Worn(s, g, pts(Ms), dt=1 / 60, steps=10, fabs=fabs); g.X = x0; g.mu[:] = mu0; sleeve = np.setdiff1d(np.arange(g.n), sim.inner); sim.A['mu'][sleeve] = .12; sim.clear(.008); B = lambda q: np.where(bt, gp + .05 * q, np.where(cl > 0, cl + .03 * q, 0))
    if bt.any() or any(w.get('pin') is not None for w in s.garments):
        from scipy.spatial import ConvexHull; ta, tx, so = [], [], []; P_ = pts(Ms); k_ = np.where(WB[:, [BI['pelvis'], BI['spine1'], BI['spine2']]].sum(1) > .7)[0]; o = 0
        for w in s.garments:
            q = w['g']; b = np.where(w['belt'])[0] if w['belt'] is not None else np.where(w['pin'])[0] if w.get('pin') is not None else []; pl = getattr(q, 'pleat', None); flat = getattr(q, 'flat_', None)
            if len(b) and (flat is not None or (pl is not None and np.isfinite(pl[b]).all())):
                y0 = w['tie'] if w.get('tie') else sim.x[o + b, 1].mean(); sl = P_[k_][np.abs(P_[k_, 1] - y0) < .02][:, [0, 2]]; hu = sl[ConvexHull(sl).vertices]; c = (hu.max(0) + hu.min(0)) / 2; an = np.linspace(-np.pi, np.pi, 361); dirs = np.c_[np.sin(an), np.cos(an)]; hh = np.r_[hu, hu[:1]] - c; e = hh[1:] - hh[:-1]; nn = np.c_[e[:, 1], -e[:, 0]]; nn *= np.sign((nn * hh[:-1]).sum(1))[:, None]; dn = dirs @ nn.T; R_ = np.min(np.where(dn > 1e-9, (nn * hh[:-1]).sum(1) / np.maximum(dn, 1e-9), np.inf), 1)
                if flat is not None: th2 = flat[b] / .93 / R_.mean(); r2 = np.interp((th2 + np.pi) % (2 * np.pi) - np.pi, an, R_) + w['gap']
                else:
                    th, ph, loc = pl[b].T; wr = (th + np.pi) % (2 * np.pi) - np.pi; r_ = np.interp(wr, an, R_); got = q.around_ / (r_.mean() * 2 * np.pi); be = np.linspace(0, 6, 400); ra = np.array([np.abs(1 + z * np.cos(np.linspace(0, 2 * np.pi, 200))).mean() for z in be]); beta = .6 if getattr(q, 'soft_', False) else np.interp(np.clip(got * .96, 1, 4), ra, be); lo_ = np.maximum(np.abs(loc), 9); th2 = wr + np.clip(beta / lo_, 0, .30) * np.sin(ph); r2 = np.interp((th2 + np.pi) % (2 * np.pi) - np.pi, an, R_) + w['gap'] - .002 + .0065 * (1 + np.sin(ph)); print(f'  waist: {q.around_:.2f} m of cloth drawn in to {r_.mean() * 2 * np.pi:.2f} m', flush=True)
                yy = y0 + (q.uvp[b, 1] - q.uvp[b, 1].mean()) * (flat is None) - .012 * (np.cos(th2) * .5 + .5); tx.append(np.c_[c[0] + r2 * np.sin(th2), yy, c[1] + r2 * np.cos(th2)]); ta.append(o + b)
            elif len(b): so.append((o + b, w['pin_gap']))
            o += q.n
        if ta: b_ = np.concatenate(ta); X_ = np.concatenate(tx); j_ = k_[cKDTree(P_[k_]).query(X_, k=60)[1]]; sim.tied = (b_, X_, j_, P_[j_].mean(1)); sim.A['w'][b_] = 0; sim.pull = .012
        if so: b_ = np.concatenate([a for a, _ in so]); gp_ = np.concatenate([np.full(len(a), z) for a, z in so]); d_, j_ = cKDTree(P_).query(sim.x[b_], k=5); sim.sewn = (b_, j_, gp_); sim.A['w'][b_] = 0; sim.pull = .012
    g.lay = lay0
    if top_: a_ = np.concatenate([np.arange(k, k + q.n) for k, q in top_]); a_ = np.intersect1d(a_, sim.inner); sim.round_ = any(getattr(q, 'over_', False) for _, q in top_); sim.top = (a_[sim.A['w'][a_] > 0], np.setdiff1d(sim.inner, np.concatenate([np.arange(k, k + q.n) for k, q in top_])))
    for q in range(12): sim.step(grav=0, damp=.7, belt=B(1))
    for q in range(30): sim.step(damp=.93, belt=B(1 - q / 30))
    for q in range(70): Mk = arms_first(s.sk, M0, float(sm(0, 1, (q + 1) / 70)), 0.); sim.step(pts(Mk), belt=B(0), damp=.96)
    sim.pull = 1.; P0 = pts(M0)
    for q in range(settle): sim.step(P0, belt=B(0), damp=.96 if q < settle * .7 else .985)
    N = int(round(dur * 60)); wd = lambda v: ((0, 0, -v * .75) if axis == 2 else (-v * .75, 0, 0)); fv = lambda v: ((0, 0, -v) if axis == 2 else (-v, 0, 0)); rec = []
    if once:
        S = np.array([way(q / N) if way else 0. for q in range(N + 1)]); vS = np.gradient(S) * 60
        for q in range(N + 1): Mk = s.sk.solve(clip(q / N)); Mk[:, axis, 3] -= S[q]; sim.v[:, axis] -= (vS[q] - vS[max(q - 1, 0)]); sim.step(pts(Mk), belt=B(0), wind=wd(vS[q]), floorv=fv(vS[q])); rec.append(sim.x.copy())
        X = np.stack(rec); ti = np.linspace(0, N, frames); tk = np.linspace(0, 1, frames)
    else:
        if loops == 1: rec.append(sim.x.copy())
        for q in range(1, (loops + 1) * N + 1):
            Mk = s.sk.solve(clip((q % N) / N)); sim.step(pts(Mk), belt=B(0), wind=wd(speed), floorv=fv(speed))
            if q >= (loops - 1) * N: rec.append(sim.x.copy())
        rec = np.stack(rec)[-2 * N - 1:] if len(rec) > 2 * N else np.stack(rec); a, b = (rec[:N + 1], rec[N:2 * N + 1]) if len(rec) >= 2 * N + 1 else (rec, rec); w = sm(.6, 1, np.arange(N + 1) / N)[:, None, None].astype(np.float32); X = b * (1 - w) + a * w; ti = np.arange(frames) * N / frames; tk = np.arange(frames) / frames
    i = np.minimum(np.floor(ti).astype(int), N - 1); f = (ti - i)[:, None, None].astype(np.float32); X = X[i] * (1 - f) + X[i + 1] * f; Mo = np.stack([s.sk.solve(clip(q)) for q in tk])
    if once and way is not None: Mo[:, :, axis, 3] -= np.array([way(q) for q in tk])[:, None]
    if top_:
        co_ = np.stack([pts(Mk)[sim.core].mean(0) for Mk in Mo]); tp = []
        for k, q in top_: a_ = np.intersect1d(np.arange(k, k + q.n), sim.inner); tp.append((a_, np.setdiff1d(sim.inner, np.arange(k, g.n))))
        X = under(X.astype(np.float32).copy(), tp, sim.inner, co_)
    if log: print(f'  heavy cloth, {g.n} points, {time.time() - t0:.0f} s, still moving {np.linalg.norm(sim.v, axis=1).mean() * 100:.0f} cm/s', flush=True)
    np.savez(cf, M=Mo, X=X.astype(np.float32)); return dict(M=Mo, X=X.astype(np.float32), g=g, dur=dur, speed=speed, frames=frames)
def under(X, tops, inner, core, edge=.016):
    """what lies under an apron or a surplice keeps below it by edge metres, so that no fold comes through when the cloth is packed small. X: (frames, n, 3)"""
    from scipy.ndimage import map_coordinates, minimum_filter, gaussian_filter, binary_erosion
    for F_ in range(len(X)):
        x = X[F_]; c = core[F_]
        for a, low in tops:
            A_, B_ = 180, 120; q = x[a] - c; th = (np.arctan2(q[:, 0], q[:, 2]) + np.pi) / (2 * np.pi) * A_; r = np.hypot(q[:, 0], q[:, 2]); E = np.full((A_, B_), 9., np.float32); np.minimum.at(E, (th.astype(int) % A_, np.clip((x[a, 1] / .015).astype(int), 0, B_ - 1)), r); md = ('wrap', 'nearest'); E = minimum_filter(E, (3, 3), mode=md); ok = binary_erosion(np.pad(E < 8, ((2, 2), (0, 0)), 'wrap'), iterations=1)[2:-2]; w = gaussian_filter((E < 8).astype('f'), .8, mode=md); E = gaussian_filter(np.where(E < 8, E, 0), .8, mode=md) / np.maximum(w, .05); q = x[low] - c; at = [(np.arctan2(q[:, 0], q[:, 2]) + np.pi) / (2 * np.pi) * A_ - .5, x[low, 1] / .015 - .5]; e = map_coordinates(E, at, order=1, mode='nearest'); cov = np.clip(map_coordinates(ok.astype('f'), at, order=1, mode='nearest'), 0, 1); r = np.hypot(q[:, 0], q[:, 2]); cut = np.maximum(r - (e - edge), 0) * cov; m = (cut > 0) & (e > .05); x[low[m]] -= (q[m] * [1, 0, 1] / r[m, None] * np.minimum(cut[m], r[m] * .6)[:, None]).astype(np.float32)
    return X
def weights_of(s, g):
    """what carries each point before the cloth is let go"""
    from body import BONES, BI; n_ = len(s.sk.solve.__self__.H) if False else None; out = []
    for q in getattr(g, 'parts', [g]):
        W = None; A = None
        for c, pa in enumerate(q.panels):
            i = np.unique(q.pt[q.pid == c]); b = ['uarm' + pa.name[-1], 'farm' + pa.name[-1], 'clav' + pa.name[-1]] if pa.name[0] == 's' and pa.name[-1] in 'LR' else ['pelvis', 'spine1', 'spine2', 'spine3', 'clavL', 'clavR', 'neck']; w = s.wnear(q.X[i], b, k=24); W = np.zeros((q.n, w.shape[1])) if W is None else W
            if pa.name[0] != 's': from body import BI as B_; lo = sm(s.fit.waist + .05, s.fit.waist - .1, q.X[i, 1])[:, None]; z = np.zeros_like(w); z[:, B_['pelvis']] = 1; w = w * (1 - lo) + z * lo
            new = W[i].sum(1) > 0; W[i] = np.where(new[:, None], (W[i] + w) / 2, w)
        from person import adjacency, sp; A = adjacency(q.n, q.TP); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        for _ in range(8): W = .5 * W + .5 * (D @ W)
        out.append(W)
    return np.concatenate(out)
