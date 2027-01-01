"""Hair, hats, belts, veils and other small things."""
from person import *
nz = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)
def canon(): return base()['V'][:13380]
def scalp_mask():
    P = canon(); X = np.abs(P[:, 0]); W = WB; h = W[:, BI['head']] + W[:, BI['neck']]; ear = (X > .70) & (P[:, 1] > 6.8) & (P[:, 1] < 7.36) & (P[:, 2] > .30) & (P[:, 2] < .70)
    y = P[:, 1]; z = P[:, 2]; line = np.interp(z, [-.6, .1, .45, .75, .95, 1.15, 1.5], [6.62, 6.72, 7.05, 7.38, 7.62, 7.93, 8.02]); return (h > .5) & (y > line) & ~ear
def head_tree(s, extra=()):
    """head and shoulders with whatever is already worn, for hair and cloth to rest on"""
    P, T = [s.VB], [TB]; k = 13380
    for X, t in extra: P.append(X); T.append(t + k); k += len(X)
    return np.concatenate(P), np.concatenate(T)
def hair(s, col, length=.26, style='zazzera', cards=620, wave=.012, part_=.0, width=.012, fringe=.045, grey=0., puff=.012, under=None, back=1., curl=1., extra=(), name='hair', keep=None, seed=0):
    """strips of strands grown from the scalp, combed, and let down over head, neck and shoulders. under(point) -> True where a hat presses"""
    r = np.random.default_rng(s.seed * 7 + 11 + seed); m = scalp_mask(); F_ = TB[m[TB].all(1)]; V = s.VB; a = np.linalg.norm(np.cross(V[F_[:, 1]] - V[F_[:, 0]], V[F_[:, 2]] - V[F_[:, 0]]), axis=1); H = s.sk.H['head']; hp = V[m]; cr = hp[np.argmax(hp[:, 1])] ; top = cr[1]; c0 = np.array([0, H[1] + .055, (hp[:, 2].max() + hp[:, 2].min()) / 2]); P, T = head_tree(s, extra); N = normals(P, T); tr = Tree(P, T); X, U, C_, G, TT, W_ = [], [], [], [], [], []; k = 0; nseg = 9; A0 = s.sk.H['neck'][1]
    fi = r.choice(len(F_), cards, p=a / a.sum()); b = r.dirichlet((1, 1, 1), cards); R0 = (V[F_[fi]] * b[:, :, None]).sum(1); Nn = nz((s.NB[F_[fi]] * b[:, :, None]).sum(1)); CR = (canon()[F_[fi]] * b[:, :, None]).sum(1); lay = r.random(cards) ** .8; order = np.argsort(lay); whorl = np.array([.01, top - .012, c0[2] - .045])
    front = np.clip((R0[:, 2] - c0[2] - .02) / .06, 0, 1) * (CR[:, 1] > 7.5); side = np.sign(R0[:, 0] - part_ + 1e-4 * r.normal(size=cards)); L_ = np.full(cards, length) * r.uniform(.78, 1.08, cards)
    if style == 'zazzera': ang = np.abs(R0[:, 0]) / .07; fr = front * (ang < .75); L_ = np.where(fr > .5, fringe + .05 + r.uniform(-.012, .012, cards) + (top - R0[:, 1]) * .25, L_ - (top - R0[:, 1]) * .75); L_ = np.maximum(L_, .045)
    elif style == 'back': L_ = np.maximum(.03, length * r.uniform(.8, 1.05, cards))
    elif style == 'crop': L_ = length * r.uniform(.7, 1.2, cards)
    step = L_ / nseg; d = nz(R0 - whorl) * .8 + Nn * .5
    if style == 'zazzera': d += np.stack([side * .7 * (1 - fr), -.4 + 0 * side, .9 * fr - .25 * (1 - fr)], 1)
    if style == 'back': L_ = np.linalg.norm(R0 - np.array([0, H[1] + .075, hp[:, 2].min() - .012]), axis=1) * 1.25 + .01; step = L_ / nseg; d = np.stack([side * .30, .15 + 0 * side, -1.0 + 0 * side], 1) + Nn * .1
    d = nz(d); q = R0 + Nn * .001; lay_off = .003 + puff * lay; pts = [q.copy()]; dirs = [d.copy()]; ph = r.uniform(0, 6.28, cards); am = wave * r.uniform(.4, 1.3, cards); clump = noise(R0 * 45, 1, 2, seed=s.seed) ; ph = ph * .35 + clump * 5
    for i in range(nseg):
        g = np.array([0, -1., 0]); t = (i + 1) / nseg
        if style == 'back': bun = np.array([0, H[1] + .075, hp[:, 2].min() - .012]); tgt = bun - q; dist = np.linalg.norm(tgt, axis=1); step = np.minimum(L_ / nseg, dist * .4 + .001); d = nz(d * .5 + nz(tgt) * .5)
        else:
            rad = nz((q - np.array([0, 0, c0[2]])) * [1, 0, 1]); lowr = sm(H[1] + .03, H[1] - .05, q[:, 1])[:, None]; d = nz(d * (.55 if i else .7) + g * .48 - rad * lowr * (.30 - .55 * curl * sm(.6, 1, t)) + np.stack([np.sin(ph + i * .8), 0 * ph, np.cos(ph * 1.3 + i * .8)], 1) * am[:, None] * 9 * t)
        q2 = q + d * step[:, None]; sd, cp, nn = tr.signed(q2, N, .2); lo = lay_off * (.6 + .6 * min(1, i / 3)); hit = sd < lo; q2 = np.where(hit[:, None], cp + nn * lo[:, None], q2); d = nz(q2 - q); q = q + d * step[:, None]; pts.append(q.copy()); dirs.append(d.copy())
    pts = np.stack(pts, 1); dirs = np.stack(dirs, 1); sd, cp, nn = tr.signed(pts.reshape(-1, 3), N, .3); nn = nn.reshape(pts.shape); ax = nz(np.cross(dirs, nn)); tw = r.normal(0, .35, cards)[:, None, None]; ax = nz(ax + nn * tw)
    kp = np.ones(cards, bool) if keep is None else np.array([keep(p_) for p_ in pts])
    var = np.exp(r.normal(0, .20, cards)); gr = r.random(cards) < grey; wd = width * r.uniform(.55, 1.25, cards) * (1 + .3 * (1 - lay)); fly = r.random(cards) < .10; wd[fly] *= .5; bw = s.wnear(pts.reshape(-1, 3), ['head', 'neck', 'spine3', 'clavL', 'clavR']); hw = np.zeros_like(bw); hw[:, BI['head']] = 1; y = pts.reshape(-1, 3)[:, 1]; f = (sm(H[1] + .02, A0 - .05, y) * .7)[:, None]; bw = hw * (1 - f) + bw * f; bw = bw.reshape(cards, nseg + 1, -1)
    for j in order:
        if not kp[j]: continue
        v = int(r.integers(8)); tp = np.linspace(0, 1, nseg + 1); w = wd[j] * (.75 + .5 * np.sin(np.pi * np.minimum(tp * 1.1 + .12, 1))) * .5; p_ = pts[j]; e = ax[j] * w[:, None]; bow = nn[j] * (wd[j] * .16); rows = np.stack([p_ - e - bow, p_ + bow * .3, p_ + e - bow], 1).reshape(-1, 3); X.append(rows); nq = np.stack([nz(nn[j] - ax[j] * .55), nn[j], nz(nn[j] + ax[j] * .55)], 1).reshape(-1, 3); G.append(nq); U.append(np.stack([np.stack([np.full(nseg + 1, (v + u) / 8), tp], 1) for u in (.03, .5, .97)], 1).reshape(-1, 2)); cc = np.asarray(col) * var[j]; cc = cc if not gr[j] else cc * .55 + np.array([.20, .185, .165]) * .45; C_.append(np.tile(cc, (len(rows), 1)) * np.repeat(.55 + .45 * np.minimum(1, tp * 3.2 + lay[j] * .5), 3)[:, None]); W_.append(np.repeat(bw[j], 3, 0)); i = np.arange(nseg)[:, None] * 3 + k; TT.append(np.concatenate([i + [0, 1, 3], i + [1, 4, 3], i + [1, 2, 4], i + [2, 5, 4]])); k += len(rows)
    p_ = Part(name, np.concatenate(TT), np.concatenate(U), MAT['hair'], col=np.concatenate(C_), W=np.concatenate(W_), bind=np.concatenate(X), N=np.concatenate(G)); s.parts.append(p_); s.hairshell = pts[kp]; return p_
def hatline(s, tilt=12, lift=.0, back=0.):
    """plane of a hat's edge: from above the brow down to the back of the head"""
    H = s.sk.H['head']; V = s.VB; c = canon(); f = V[np.argmin(np.linalg.norm(c - [0, 7.88, 1.42], axis=1))]; o = np.array([0, f[1] + lift, f[2]]); a = np.radians(tilt); fw = np.array([0, np.sin(a), np.cos(a)]); up = np.array([0, np.cos(a), -np.sin(a)]); return o, fw, up
def rim(s, o, up, fw, off, n=72):
    """outline of the head (with hair) in the plane of the hat"""
    m = WB[:, BI['head']] > .5; P = s.VB[m]; Q = P if not hasattr(s, 'hairshell') else P; h = (Q - o) @ up; c = o - fw * .092 * s.fit.k; q = Q[np.abs(h) < .012]; u = (q - c) @ fw; x = q[:, 0]; an = np.arctan2(x, u); r = np.hypot(x, u); t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.array([r[np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < .22].max(initial=.07) for a in t]); R = np.real(np.fft.ifft(np.fft.fft(R) * (np.abs(np.fft.fftfreq(n) * n) < 5))); return c, t, R + off
def berretta(s, col, tint=2, tilt=14, crown=.075, brim=.045, puff=.018, lift=.0, turn=0., soft=1., fab='felt', off=.010, side=0.):
    """round soft cap of felt or cloth: band turned up all round, crown soft and a little fallen in (as on men of all ages in Ghirlandaio's frescoes)"""
    o, fw, up = hatline(s, tilt, lift); c, t, R = rim(s, o, up, fw, off); rt = np.array([1., 0, 0]); r = np.random.default_rng(s.seed + 5); n = len(t); k = s.fit.k
    n = 100; t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.interp(t, np.linspace(0, 2 * np.pi, len(R) + 1), np.r_[R, R[0]]); prof = [(-.004, .0), (-.001, -.008), (.007, -.010), (.013, -.002)] + [(.013 + .006 * u + .004 * np.sin(u * 3.1), brim * u) for u in (.25, .5, .75, .95)] + [(.013, brim * 1.02), (.007, brim * .99), (.004, brim * .85), (puff * .6, brim * 1.02), (puff, brim + crown * .22), (puff * .75, brim + crown * .5), (-.004, brim + crown * .74)] + [(None, a) for a in (.78, .55, .32, .12, 0.)]
    X, U = [], []; dent = r.uniform(0, 6.28); L_ = 0; pv = None
    for i, (dr, h) in enumerate(prof):
        if dr is None: a = h; rad = (R - .004) * a; hh = np.full(n, brim + crown * (.74 + .26 * (1 - a ** 2.2)))
        else: rad = R + dr * k; hh = np.full(n, h)
        soft_ = max(0, i - 3) / 8; q = np.stack([np.cos(t), np.sin(t), np.full(n, i * .21)], 1); rad = rad * (1 + soft * .035 * noise(q, 1.7, 2, seed=s.seed + 3) * soft_) + soft * .0035 * noise(q, 4., 2, seed=s.seed + 4) * min(1, soft_ * 1.4); hh = hh + soft * .010 * noise(q, 1.5, 2, seed=s.seed + 6) * soft_ - soft * .012 * soft_ * np.maximum(0, np.cos(t - dent)) * (h > brim if dr is not None else 1) ; tl = side * (hh - 0) 
        P = c + fw * (rad * np.cos(t))[:, None] + rt * (rad * np.sin(t) + tl)[:, None] + up * hh[:, None] * k; L_ += 0 if pv is None else np.linalg.norm(P - pv, axis=1).mean(); pv = P; X.append(P); U.append(np.stack([t * .10, np.full(n, L_)], 1))
    from scipy.interpolate import PchipInterpolator as PI; q0 = np.arange(len(prof)); q1 = np.linspace(0, len(prof) - 1, 46); X = list(PI(q0, np.stack(X))(q1)); U = list(PI(q0, np.stack(U))(q1)); prof = q1
    m = len(prof); X = np.concatenate(X); U = np.concatenate(U); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); a = (i * n + j).ravel(); b = (i * n + (j + 1) % n).ravel(); T = np.concatenate([np.stack([a, b, a + n], 1), np.stack([b, b + n, a + n], 1)]); N = normals(X, T)
    if ((X - c) * N).sum() < 0: T = T[:, ::-1]; N = -N
    W = np.zeros((len(X), len(ALL))); W[:, BI['head']] = 1; p_ = Part('hat', T, U, MAT['cloth'], fab=FAB[fab], tint=tint, col=col, W=W, bind=X, N=N); s.parts.append(p_); s.hat = (c, up, R, fw); top = lambda q: ((q - c) @ up).max() > .0 ; s.underhat = lambda pts: not (((pts - c) @ up) > .012).any(); return p_
def beltpart(s, g, mask, col, w=.016, th=.003, mat='leather', tint=0, drop=0., name='belt', fab='leather', n=64):
    """a strap lying on the gathered cloth, worked out again in every frame"""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); pr = [(-.5, 0), (-.46, 1), (0, 1.12), (.46, 1), (.5, 0)]; m = len(pr); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); a = (i * n + j).ravel(); b = (i * n + (j + 1) % n).ravel(); T = np.concatenate([np.stack([a, a + n, b], 1), np.stack([b, a + n, b + n], 1)])
    def sim(s_, run, f, solved):
        X, _ = solved(g, f); P = X[mask]; M = run['M'][f][BI['spine1']]; R = M[:, :3]; c = P.mean(0); q = (P - c) @ R; an = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]); rr = np.array([np.sort(r[np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .16])[-4:].mean() if (np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .16).any() else r.mean() for x in t]); hy = np.array([q[:, 1][np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .25].mean() for x in t]); lp = lambda v, k: np.real(np.fft.ifft(np.fft.fft(v) * (np.abs(np.fft.fftfreq(n) * n) < k))); rr = lp(rr, 9); hy = lp(hy, 4); Y = []; 
        for u, h in pr: rad = rr + .002 + th * h; Y.append(np.stack([rad * np.sin(t), hy + u * w - drop * (np.cos(t) * .5 + .5), rad * np.cos(t)], 1))
        Y = np.concatenate(Y) @ R.T + c; return Y.astype(np.float32), normals(Y, T)
    uv = np.stack([np.tile(t * .15, m), np.repeat([u * w for u, _ in pr], n)], 1); W = np.zeros((n * m, len(ALL))); W[:, BI['spine1']] = .5; W[:, BI['pelvis']] = .5; p_ = Part(name, T, uv, MAT[mat], fab=FAB[fab], tint=tint, col=col, W=W, sim=sim); s.parts.append(p_); return p_
def lump(s, run, at, bone, size, col, mat='leather', fab='leather', name='purse', tint=0, seed=1, flat=.45, up=None):
    """a soft bag hanging against the clothes; `at`: point in the first frame"""
    nu, nv = 28, 18; a, b = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(0, np.pi, nv)); q = np.stack([np.sin(b) * np.cos(a), np.cos(b), np.sin(b) * np.sin(a)], -1).reshape(-1, 3); q = np.sign(q) * np.abs(q) ** np.array([.62, .8, .8]); n1 = noise(q * 1., 1.6, 3, seed=seed); q = q * (1 + .10 * n1)[:, None]; q[:, 0] *= 1 - .22 * sm(-.2, 1, q[:, 1]); X = q * np.asarray(size) * [1, 1, 1] / 2; X[:, 2] += -.004 * sm(.1, .16, np.abs(q[:, 1] - .28)) ; i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing='ij'); k = (i * nu + j).ravel(); l = (i * nu + (j + 1) % nu).ravel(); T = np.concatenate([np.stack([k, l, k + nu], 1), np.stack([l, l + nu, k + nu], 1)]); o = np.asarray(at, float); c = run['X'][0].mean(0); f = o - c; f[1] = 0; f /= np.linalg.norm(f); R = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1); X = X @ R.T + o; N = normals(X, T)
    if ((X - o) * N).sum() < 0: T = T[:, ::-1]; N = -N
    M = run['M'][0][BI[bone]]; iR = M[:, :3].T; B_ = (X - M[:, 3]) @ iR.T; W = np.zeros((len(X), len(ALL))); W[:, BI[bone]] = 1; p_ = Part(name, T, np.stack([a.ravel() * size[0] / 4, b.ravel() * size[1] / 3], 1), MAT[mat], fab=FAB[fab], tint=tint, col=col, W=W, bind=B_, N=N @ iR.T); s.parts.append(p_); return p_
def veil(s, w=.62, l=.72, front=.0, col=1., tint=0, extra=(), h=.012, fab='linen', forehead=7.93, steps=110, seed=3, name='veil', trans=.35, mu=.6, fall=.12, dome=0., lift=.0085):
    """a square of fine linen laid over the head and let fall"""
    o, fw, up = hatline(s, 10); V = s.VB; f = V[np.argmin(np.linalg.norm(canon() - [0, forehead, 1.42], axis=1))]; topy = V[WB[:, BI['head']] > .5][:, 1].max() + .03
    def place(P): x, y = P[:, 0], P[:, 1]; z = f[2] + .012 - y; a = np.clip(np.abs(x) / .10, 0, 9); return np.stack([np.sign(x) * np.where(a < 1, np.abs(x), .10 + (np.abs(x) - .10) * .45), topy + dome - np.where(a < 1, .0, (np.abs(x) - .10) * .88) - .25 * np.clip(y - .2, 0, 1) - .10 * np.clip(.05 - y, 0, 1), z], 1)
    place.axis = lambda X: X * [1, 0, 1] + [0, topy - .3, 0]
    r = np.random.default_rng(seed); e = lambda a, b, bow: curve(a, b, bow); q = Panel('v', [('front', e([-w / 2, front], [w / 2, front], .012)), ('r', e([w / 2, front], [w / 2 * .92, l], -.01)), ('back', e([w / 2 * .92, l], [-w / 2 * .92, l], -.02)), ('l', e([-w / 2 * .92, l], [-w / 2, front], -.01))], place, h); g = Garment([q], [], seed=seed, name=name, bendy=.35, thick=lift, squash=8.); g.thick[:] = lift + .013 * sm(.20, .36, np.maximum(g.uvp[:, 1] - front, np.abs(g.uvp[:, 0]) - .02)); g.mu[:] = mu; P, T = head_tree(s, extra); pin = g.points(lambda uv, pid: (np.abs(uv[:, 1] - front) < .02) & (np.abs(uv[:, 0]) < .085)); sim = Sim(g, T, P, self_=.0075, drag=2.5); 
    for k in range(steps):
        sim.A['w'][pin] = 0 if k > 14 else 1; sim.step(grav=6. if k < 40 else 9.8, damp=.90 if k < 60 else .95)
    X = sim.x.copy(); W = s.wnear(X, ['head', 'neck', 'spine3', 'spine2', 'clavL', 'clavR'], (adjacency(g.n, g.TP), 25)); y = X[:, 1]; H = s.sk.H; f_ = sm(H['head'][1] + .02, H['neck'][1] - .02, y)[:, None]; hw = np.zeros_like(W); hw[:, BI['head']] = 1; W = hw * (1 - f_) + W * f_; s.finish(g, name, fab, tint, col, W, X, 'cloth', trans, thick=.0008); return X, g
def frill(s, ring, bone, height=.022, gather=1.8, col=(.80, .76, .68), h=.005, name='frill', out=.004, seed=2, axis_=None, lean=.25, tint=0, steps=60, trans=.25):
    """gathered edge of the shirt, sewn to `ring` (points round neck or wrist, on the skin)"""
    ring = np.asarray(ring, float); n = len(ring); c = ring.mean(0); cl = np.r_[ring, ring[:1]]; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]; L_ = s_[-1]; up = np.asarray(axis_, float); up /= np.linalg.norm(up); w = L_ * gather
    def place(P): t = (P[:, 0] / w % 1) * L_; b = np.stack([np.interp(t, s_, cl[:, k]) for k in range(3)], 1); d = b - c; d -= np.outer(d @ up, up); d = nz(d); r_ = .5 + .28 * np.sin(P[:, 0] * 390 + 7 * np.sin(P[:, 0] * 41 + seed) + 4 * np.sin(P[:, 0] * 97 + 2 * seed)) + .22 * np.sin(P[:, 0] * 173 + 5 * np.sin(P[:, 0] * 29 + 3 * seed)); return b + d * (out + P[:, 1:] * lean + .0034 * r_[:, None] * np.clip(P[:, 1:] / .008, 0, 1)) + up * P[:, 1:]
    place.axis = lambda X: c + np.outer((X - c) @ up, up); q = Panel('f', [('a', [[0, 0], [w, 0]]), ('b', [[w, 0], [w, height]]), ('c', [[w, height], [0, height]]), ('d', [[0, height], [0, 0]])], place, h); g = Garment([q], [(('f', 'b'), ('f', 'd'), 'flip')], seed=seed, name=name, bendy=.25, thick=.0018); g.squash = 3.; pin = g.points(lambda uv, pid: uv[:, 1] < h * .6); X = s.settle(g, None, steps=steps, pin=pin, self_=.0034, gap=.0012); W = s.wnear(X, bone); s.finish(g, name, 'linen', tint, col, W, X, 'cloth', trans, thick=.0006); return g
def ringat(s, bone, t, n=60, only=None):
    """outline of a limb or neck, t metres from the joint along the bone"""
    A, B_ = s.sk.H[bone], s.sk.T[bone]; d = (B_ - A) / np.linalg.norm(B_ - A); o = A + d * t; m = WB[:, [BI[b] for b in (only or [bone])]].sum(1) > .3; P = s.VB[m]; q = P[np.abs((P - o) @ d) < .012]; e1 = nz(np.cross(d, [0.3, 0, 1.])); e2 = np.cross(d, e1); u, v = (q - o) @ e1, (q - o) @ e2; an = np.arctan2(v, u); r = np.hypot(u, v); tt = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.array([r[np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < .35].max(initial=.02) for a in tt]); R = np.real(np.fft.ifft(np.fft.fft(R) * (np.abs(np.fft.fftfreq(n) * n) < 5))); return o + np.outer(np.cos(tt) * R, e1) + np.outer(np.sin(tt) * R, e2), d

def yoke(s, t, col, low=.11):
    """the shirt under the gown, seen in the opening round the neck"""
    A, B_ = s.sk.H['neck'], s.sk.T['neck']; d = (B_ - A) / np.linalg.norm(B_ - A); v = (s.VB - A) @ d; w = WB[:, [BI[b] for b in ('neck', 'spine3', 'head', 'clavL', 'clavR')]].sum(1); r = np.linalg.norm(s.VB - A, axis=1); F = np.where((w > .6) & (r < .22), np.minimum(t + .003 - v, v + low), -.1); Q = SK.faces()[0]
    return s.region(F[Q].max(1) > 0, .0024 + .0012 * noise(s.VB, 30, 2, seed=s.seed + 3), 'shift', MAT['cloth'], smooth=6, F=F, fab=FAB['linen'], tint=0, col=col)
def coil(s, col, r=.030, w=.052, name='coil', drop=.075):
    """plait wound round at the back of the head"""
    H = s.sk.H['head']; hp = s.VB[scalp_mask()]; c = np.array([0, H[1] + drop, hp[:, 2].min() - r * .35]); nu, nv = 90, 14; a, b = np.meshgrid(np.linspace(0, 4 * np.pi, nu), np.linspace(0, 2 * np.pi, nv)); tu = a / (4 * np.pi); R = w * (1 - .55 * tu) - r * .4; rr = r * .55 * (1 + .16 * np.abs(np.sin(a * 5.5 + b)))* np.minimum(1, np.minimum(tu, 1 - tu) * 14 + .1); X = np.stack([(R + rr * np.cos(b)) * np.cos(a), (R + rr * np.cos(b)) * np.sin(a), -rr * np.sin(b) - tu * .012], -1).reshape(-1, 3) + c; i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing='ij'); k = (i * nu + j).ravel(); T = np.concatenate([np.stack([k, k + 1, k + nu], 1), np.stack([k + 1, k + nu + 1, k + nu], 1)]); N = normals(X, T); ctr = np.stack([R * np.cos(a), R * np.sin(a), -tu * .012], -1).reshape(-1, 3) + c
    if ((X - ctr) * N).sum() < 0: T = T[:, ::-1]; N = -N
    W = np.zeros((len(X), len(ALL))); W[:, BI['head']] = 1; p_ = Part(name, T, np.stack([(b.ravel() / 6.2832 * 7) % 1 * .11 + .01, .2 + .3 * (np.sin(a.ravel() * 5.5 + b.ravel()) * .5 + .5)], 1), MAT['hair'], col=np.asarray(col) * .8, W=W, bind=X, N=N); s.parts.append(p_); return X, T
def grid(m, n, close=True):
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n if close else n - 1), indexing='ij'); a = (i * n + j).ravel(); b = (i * n + (j + 1) % n).ravel(); return np.concatenate([np.stack([a, b, a + n], 1), np.stack([b, b + n, a + n], 1)])
def rigid(s, X, T, uv, bone, name, mat, fab, tint=0, col=1., ctr=None, **k):
    N = normals(X, T); c = X.mean(0) if ctr is None else ctr
    if ((X - c) * N).sum() < 0: T = T[:, ::-1]; N = -N
    if isinstance(bone, dict): W = np.zeros((len(X), len(ALL))); [W.__setitem__((slice(None), BI[b]), w) for b, w in bone.items()]
    elif isinstance(bone, str): W = np.zeros((len(X), len(ALL))); W[:, BI[bone]] = 1
    else: W = bone
    p_ = Part(name, T, uv, MAT[mat], fab=FAB[fab], tint=tint, col=col, W=W, bind=X, N=N, **k); s.parts.append(p_); return p_
def cuffia(s, col, fab='linen', tint=0, out=.0085, bag=.030, line=0., seed=0, show=0.):
    """close cap of linen: coif of workmen, cap of servants and wives; a little full at the back. show: so far back that this much of the parted hair is seen (dm)"""
    if show: ear = s.sk.H['head'][1] + .060; hair(s, s.spec['hair'], .15, style='back', cards=1100, width=.0115, puff=.002, grey=max(0., (s.spec['skin']['age'] - 38) / 60), keep=lambda p_: p_[0][1] > ear, name='caphair'); out += .0045
    P = canon(); z, y, x = P[:, 2], P[:, 1], np.abs(P[:, 0]); lo = np.interp(z, [-.9, -.2, .15, .45, .72, .95, 1.15, 1.5], [6.45, 6.55, 6.68, 7.30, 7.52, 7.72, 7.90 + line, 7.98 + line]) + show * np.interp(z, [-.1, .30, .60, 1.0], [0, .35, .85, 1.]); F = np.minimum((y - lo) * .1, np.where(WB[:, BI['head']] > .3, 1, -1)); Q = SK.faces()[0]; n = noise(P, 2.2, 3, seed=s.seed + seed); r = noise(P * [1, .35, 1], 6, 2, seed=s.seed + seed + 1); o = out + bag * np.exp(-(((z + .55) / .55) ** 2 + ((y - 7.35) / .5) ** 2)) * (1 + .4 * n) + .0035 * r + .003 * n; return s.region(F[Q].max(1) > 0, o, 'cap', MAT['cloth'], smooth=4, F=F, fab=FAB[fab], tint=tint, col=col, trans=.1, uvs=1.3)
def wimple(s, col, out=.005):
    """linen under the chin and round the neck, as widows and older wives wore it"""
    P = canon(); y, z = P[:, 1], P[:, 2]; hi = np.interp(z, [-.4, .5, .9, 1.25, 1.6], [7.1, 6.95, 6.45, 6.20, 6.16]); F = np.minimum((hi - y) * .1, (y - 5.05 - .35 * np.clip(np.abs(P[:, 0]) - .5, 0, 1)) * .1); w = WB[:, [BI[b] for b in ('head', 'neck', 'spine3', 'clavL', 'clavR')]].sum(1); F = np.minimum(F, (w - .45) * .2); Q = SK.faces()[0]; n = noise(P * [.6, 2.2, .6], 3.5, 3, seed=s.seed + 9); tk = sm(5.50, 5.95, y); return s.region(F[Q].max(1) > 0, .0022 + (out + .002 + .005 * n) * tk, 'wimple', MAT['cloth'], smooth=10, F=F, fab=FAB['linen'], col=col, trans=.1)
def cowl(s, col, tint=1, back=.050, front=.016, fab='wool', drop=.10, name='cowl', rr=.0, seed=0):
    """hood thrown back, lying round the neck and down between the shoulders"""
    H = s.sk.H; k = s.fit.k; n, m = 96, 22; t = np.linspace(-np.pi, np.pi, n, endpoint=False); b = np.linspace(0, 2 * np.pi, m); q = (1 - np.cos(t)) / 2; bk = q ** 1.6; X, U = [], []; rng = np.random.default_rng(s.seed + 40 + seed); ph = rng.uniform(0, 6, 3)
    for bb in b: r = (front + (back - front) * bk) * k; nn = noise(np.stack([np.cos(t) * 1.3, np.sin(t) * 1.3, np.full(n, bb * .8)], 1), 1.6, 3, seed=s.seed + 41 + seed); R = (.066 + rr + r * .9) * k + r * np.cos(bb) * (1 + .30 * nn); y = H['neck'][1] - .012 - .042 * (1 - q) * k - drop * .35 * bk + r * np.sin(bb) * (1 + .25 * nn) * (1 + .9 * bk) - bk * drop * .5 * (np.cos(bb) + .3); x = R * np.sin(t) * 1.02; z = H['neck'][2] + .004 + R * np.cos(t) * 1.02 - .014 * (1 - q); X.append(np.stack([x, y, z], 1)); U.append(np.stack([t * .11, np.full(n, bb * .035)], 1))
    X = np.concatenate(X); T = grid(m, n); c = np.repeat([[0, 0, 0]], len(X), 0); R0 = np.tile(np.stack([(.066 + rr + (front + (back - front) * bk) * .9) * np.sin(t), t * 0, (.066 + rr + (front + (back - front) * bk) * .9) * np.cos(t)], 1), (m, 1)) * k + [0, H['neck'][1] - .03, H['neck'][2]]; W = s.wnear(X, ['neck', 'spine3', 'clavL', 'clavR'], (adjacency(len(X), T), 10)); return rigid(s, X, T, np.concatenate(U), W, name, 'cloth', fab, tint, col, ctr=R0)
def collar(s, hem, col, tint=1, fab='wool', name='mozzetta', seed=3, gap=.020):
    g = cape(s.fit, hem, open_=.02, seed=seed, name=name, h=.012, gap=.035); g.thick[:] = gap; pin = g.points(lambda uv, p_: np.hypot(uv[:, 0], uv[:, 1]) < .075 * 1.25 * s.fit.k + .012); X = s.settle(g, None, steps=70, pin=pin, gap=gap * .8); s.cloth(g, X, ['neck', 'spine3', 'spine2', 'clavL', 'clavR', 'uarmL', 'uarmR'], name, fab, tint, col); return g
def strawhat(s, col=(.36, .26, .11), brim=.095, crown=.10, tilt=6, felt=False, tint=0):
    o, fw, up = hatline(s, tilt, .012); c, t, R = rim(s, o, up, fw, .008); rt = np.array([1., 0, 0]); n = 120; t2 = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.interp(t2, np.r_[t, 2 * np.pi], np.r_[R, R[0]]); t = t2; r = np.random.default_rng(s.seed + 3); w = .020 * np.sin(2 * t + r.uniform(0, 6)) + .010 * np.sin(3 * t + r.uniform(0, 6)); X, U = [], []; prof = [(0, .010), (brim * .5, .004), (brim * .97, -.004), (brim, -.002), (brim * .98, .003), (brim * .5, .010), (.006, .016), (.003, .035), (-.004, crown * .6), (-.018, crown * .88), (None, .72), (None, .4), (None, .02)]
    for i, (d, h) in enumerate(prof):
        if d is None: rad = R * h; hh = np.full(n, crown * (.93 + .07 * (1 - h)))
        else: rad = R + d; hh = h + w * np.clip(d / brim, 0, 1) - .035 * np.clip(d / brim, 0, 1) * np.abs(np.sin(t))
        X.append(c + fw * (rad * np.cos(t))[:, None] + rt * (rad * np.sin(t))[:, None] + up * np.broadcast_to(hh, (n,))[:, None]); U.append(np.stack([t * .12, np.full(n, i * .018)], 1))
    s.hat = (c, up, R, fw); return rigid(s, np.concatenate(X), grid(len(prof), n), np.concatenate(U), 'head', 'hat', 'cloth' if felt else 'straw', 'felt' if felt else 'coarse', tint, col, ctr=c + up * .03)
def basket(s, at, bone, r=.20, h=.15, col=(.23, .145, .06), fill='bread', name='basket', oval=1., tip=None):
    """basket of split willow: every rod goes before and behind the stakes"""
    n = 168; rows = 26; t = np.linspace(0, 2 * np.pi, n, endpoint=False); X, U = [], []; rng = np.random.default_rng(s.seed + 77); pf = [(u, 1) for u in np.linspace(0, 1, rows)] + [(1.03, .985), (1.0, .955)] + [(u, .95) for u in np.linspace(.9, .3, 6)]
    for i, (u, k) in enumerate(pf): rad = r * (.72 + .28 * u ** .7) * k + (.0035 * np.sin(t * 21 + np.pi * (i % 2)) if i < rows else .003 * np.sin(t * 60 + i)); X.append(np.stack([rad * np.cos(t) * oval, np.full(n, h * min(u, 1.02)) + .002 * np.sin(t * 5 + i), rad * np.sin(t)], 1)); U.append(np.stack([t * r, np.full(n, u * h)], 1))
    R_ = np.eye(3) if tip is None else tip; X = np.concatenate(X); T = grid(len(pf), n); cc = np.asarray(col) * (1 + .35 * noise(X * [14, 160, 14], 1., 2, seed=5))[:, None]; at = np.asarray(at, float); rigid(s, X @ R_.T + at, T, np.concatenate(U), bone, name, 'straw', 'leather', 0, cc, ctr=at + R_ @ [0, h / 2, 0]); bt = [[.0, .004, 0]]
    if fill:
        for i in range(9 if fill != 'cloth' else 3):
            a = rng.uniform(0, 6.28); d = r * .55 * np.sqrt(rng.random()); q = np.array([np.cos(a) * d * oval, h * .80 + .02 * rng.random() + (.03 if d < r * .3 else 0), np.sin(a) * d]); sz = np.array([.15, .085, .12]) * rng.uniform(.8, 1.15) if fill == 'bread' else np.array([.075, .07, .075]) * rng.uniform(.8, 1.2) if fill == 'fruit' else np.array([.26, .10, .22]) * oval; c_ = (.33, .19, .075) if fill == 'bread' else (.20, .22, .045) if fill == 'fruit' else (.45, .41, .33); blob(s, R_ @ q + at, sz, bone, c_, 'fill%d' % i, seed=i, mat='cloth', fab='leather' if fill != 'cloth' else 'linen', rough=.10 if fill != 'cloth' else .35)
def broom(s, L, col=(.19, .13, .075)):
    """birch twigs bound to a stick, held by the right hand: built where that hand is in the rest pose"""
    f, p = s.sk.hf['R']; T0 = nz(np.cross(f, p)[None])[0]; G = s.sk.H['handR'] + f * .085 + p * .025; a = f; b = np.cross(T0, a); n = 12; t = np.linspace(0, 2 * np.pi, n, endpoint=False); rng = np.random.default_rng(s.seed + 91); X = []; u = np.linspace(-L + .30, .62, 22)
    for i, v in enumerate(u): r = .0125 * (1 + .10 * np.sin(v * 23) + .05 * rng.normal()) * (.3 if i in (0, 21) else 1); X.append(G + T0 * v + a * (.004 * np.sin(v * 5)) + np.cos(t)[:, None] * a * r + np.sin(t)[:, None] * b * r)
    rigid(s, np.concatenate(X), grid(22, n), np.stack([np.tile(t * .0125, 22), np.repeat(u, n)], 1), 'handR', 'stick', 'leather', 'leather', 0, col)
    X, TT, U = [], [], []; k = 0; m = 5
    for j in range(150):          # twigs: thin, splayed, no two of a length
        h = rng.uniform(0, 6.283); r0 = .024 * np.sqrt(rng.random()); r1 = .012 + .085 * np.sqrt(rng.random()); le = .46 * rng.uniform(.84, 1.03); w0 = .0030; q0 = a * np.cos(h) + b * np.sin(h); sd = np.cross(T0, q0)
        for i in range(m): v = i / (m - 1); c = G + T0 * (-L + .46 - le * v + .0) + q0 * (r0 + (r1 - r0) * v ** 1.4) + sd * .012 * np.sin(h * 5 + 3 * v) * v; ww = w0 * (1 - .55 * v); X += [c - sd * ww, c + q0 * ww, c + sd * ww]; U += [[j * .01, v * le], [j * .01 + .004, v * le], [j * .01 + .008, v * le]]
        for i in range(m - 1): o = k + i * 3; TT += [[o, o + 1, o + 4], [o, o + 4, o + 3], [o + 1, o + 2, o + 5], [o + 1, o + 5, o + 4], [o + 2, o, o + 3], [o + 2, o + 3, o + 5]]
        k += m * 3
    rigid(s, np.array(X), np.array(TT), np.array(U), 'handR', 'twigs', 'straw', 'leather', 0, np.array([.15, .088, .045]) * rng.uniform(.6, 1.35, (150, 1)).repeat(m * 3, 0), ctr=G - T0 * (L - .2))
    for v in (.40, .33): X = []; tt = np.linspace(0, 2 * np.pi, 20, endpoint=False); [X.append(G + T0 * (-L + v + .008 * np.sin(c)) + (np.cos(tt)[:, None] * a + np.sin(tt)[:, None] * b) * (.031 + .006 * np.cos(c) + (.006 if v < .36 else 0))) for c in np.linspace(0, 6.283, 7)]; rigid(s, np.concatenate(X), grid(7, 20), np.stack([np.tile(tt * .03, 7), np.repeat(np.linspace(0, .04, 7), 20)], 1), 'handR', 'binding', 'leather', 'coarse', 0, (.24, .17, .09))
def lathe(s, at, prof, bone, name, mat, fab, col, R=np.eye(3), n=34, wob=.004, seed=0):
    """a turned or thrown pot: (radius, height) pairs, slightly out of true"""
    P = np.asarray(prof, float); t = np.linspace(0, 2 * np.pi, n, endpoint=False); X = np.concatenate([np.stack([np.cos(t) * r * (1 + wob * np.sin(2 * t + seed + y * 9)), np.full(n, y) + .001 * np.sin(t + seed), np.sin(t) * r * (1 + wob * np.cos(3 * t + y * 7))], 1) for r, y in P]); le = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; c = np.asarray(col) * (1 + .16 * noise(X * 22, 1., 3, seed=s.seed + seed) + .10 * noise(X * [90, 260, 90], 1., 2, seed=3))[:, None]
    T = grid(len(P), n); N = normals(X, T); k = np.argmax(P[:, 0]); s_ = (N[k * n:(k + 1) * n] * np.stack([np.cos(t), 0 * t, np.sin(t)], 1)).sum(); T = T if s_ > 0 else T[:, ::-1]; X = X @ np.asarray(R).T + at; W = np.zeros((len(X), len(ALL))); W[:, BI[bone]] = 1; p_ = Part(name, T, np.stack([np.tile(t * P[:, 0].max(), len(P)), np.repeat(le, n)], 1), MAT[mat], fab=FAB[fab], tint=0, col=c, W=W, bind=X, N=normals(X, T)); s.parts.append(p_); return p_
def jar(s, at, bone, col=(.155, .070, .036), h=.33, r=.118, tip=8):
    """brown glazed water jar with one handle, water to the neck"""
    a = np.radians(tip); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); u = [(.0, .004), (.55, 0), (.60, .012), (.78, .12), (.95, .30), (1, .44), (.96, .56), (.78, .70), (.50, .80), (.37, .86), (.35, .92), (.42, .985), (.45, 1.), (.41, 1.), (.33, .93), (.33, .88), (0, .88)]; lathe(s, at, [(a_ * r, b * h) for a_, b in u], bone, 'jar', 'leather', 'leather', col, R=R, seed=4); hx, hT = rod([(0, h * v, -r * k) for v, k in ((.93, .34), (.97, .66), (.90, .98), (.76, 1.10), (.62, 1.03), (.55, .94))], .0095, 7); rigid(s, hx @ R.T + at, hT, hx[:, :2], bone, 'ear', 'leather', 'leather', 0, col)
def handle(s, d='R'):
    """frame of a held tool in the rest pose: rows along the stick (to the thumb), to the finger side, across; and the grip"""
    f, p = s.sk.hf[d]; T = nz(np.cross(f, p)[None])[0] * (1 if d == 'R' else -1); return np.stack([T, f, np.cross(T, f)]), s.sk.H['hand' + d] + f * .085 + p * .025
def bar(s, d, P, r, name='stick', mat='leather', col=(.19, .13, .075), m=10, flat=1.):
    M, G = handle(s, d); X, T = rod(P, r, m); X = X * [1, 1, flat]; g = 1 + .18 * noise(X * [14, 160, 160], 1., 3, seed=s.seed + len(s.parts)); return rigid(s, X @ M + G, T, np.stack([X[:, 1] + X[:, 2], X[:, 0]], 1), 'hand' + d, name, mat, 'leather', 0, np.asarray(col) * g[:, None], ctr=np.mean(np.asarray(P), 0) @ M + G)
def slab(s, d, O, th, name, mat, col):
    """flat piece cut along the outline O (along the stick, finger side), edge thin where the third number is small"""
    M, G = handle(s, d); O = np.asarray(O, float); n = len(O); c = O.mean(0); X = []
    for z, k in ((-1, 0), (-1, .5), (-1, 1), (1, 1), (1, .5), (1, 0)): X.append(np.stack([c[0] + (O[:, 0] - c[0]) * k, c[1] + (O[:, 1] - c[1]) * k, z * th / 2 * (O[:, 2] if k == 1 else np.full(n, 1. if k == 0 else .5 + .5 * O[:, 2].mean()))], 1))
    X = np.concatenate(X); g = 1 + .25 * noise(X * 70, 1., 3, seed=s.seed + 5); return rigid(s, X @ M + G, grid(6, n), X[:, :2], 'hand' + d, name, mat, 'leather', 0, np.asarray(col) * g[:, None], ctr=np.r_[c[:2], 0] @ M + G)
def cleaver(s): bar(s, 'R', [(-.055, 0, 0), (-.05, 0, 0), (0, .001, 0), (.055, -.001, 0), (.075, 0, 0)], .0125, col=(.10, .055, .03)); slab(s, 'R', [(.070, -.012, 1), (.16, -.018, 1), (.255, -.016, 1), (.262, .020, .8), (.258, .060, .25), (.20, .070, .15), (.13, .069, .15), (.082, .060, .3), (.074, .020, .9)], .0042, 'blade', 'metal', (.30, .30, .31))
def smithhammer(s): bar(s, 'R', [(-.10, 0, 0), (-.095, 0, 0), (0, .001, 0), (.15, -.002, 0), (.325, 0, 0), (.33, 0, 0)], .0135, col=(.15, .095, .05)); slab(s, 'R', [(.262, -.050, .6), (.285, -.062, .35), (.312, -.050, .6), (.322, 0, 1), (.322, .050, 1), (.316, .066, .9), (.262, .066, .9), (.256, .050, 1), (.256, 0, 1)], .050, 'head_iron', 'metal', (.10, .098, .096))
def tongs(s, L=.40):
    for e in (1, -1): bar(s, 'L', [(-.17, e * .020, 0), (-.10, e * .016, 0), (.05, e * .013, 0), (.17, e * .008, 0), (.215, 0, e * .004), (.27, -e * .020, 0), (.33, -e * .016, 0), (.36, -e * .007, 0)], .0058, 'tongs', 'metal', (.085, .08, .078), 7)
    bar(s, 'L', [(.33, 0, 0), (.36, 0, 0), (.45, .001, 0), (.52, .002, 0)], .0085, 'iron', 'metal', (.17, .07, .04), 6, flat=.6)
def rod(P, r, m=5):
    """a thin round stick along the points P"""
    P = np.asarray(P, float); n = len(P); T = nz(np.gradient(P, axis=0)); a = nz(np.cross(T, [.31, .22, .93])); b = np.cross(T, a); t = np.linspace(0, 2 * np.pi, m, endpoint=False); X = (P[:, None] + (np.cos(t)[None, :, None] * a[:, None] + np.sin(t)[None, :, None] * b[:, None]) * r).reshape(-1, 3); return X, grid(n, m)
def cage(s, r=.118, h=.205, col=(.25, .165, .075)):
    """bird cage of peeled withies, hanging from the left hand, three small birds in it"""
    f, p = s.sk.hf['L']; T0 = nz(np.cross(f, p)[None])[0]; G = s.sk.H['handL'] + f * .085 + p * .025; M = np.stack([p, -f, T0]); rng = np.random.default_rng(s.seed + 31); X, F, k = [], [], 0          # local: side, up, ahead; the grip is the origin
    def add(P, q): nonlocal k; x, t = rod(P, q); X.append(x); F.append(t + k); k += len(x)
    top = -.060; c = lambda a, rr, y: np.array([np.cos(a) * rr, y, np.sin(a) * rr]); cl = np.linspace(0, 2 * np.pi, 41)
    add([(.0, 0, z) for z in np.linspace(-.045, .045, 5)], .0062); [add([(0, 0, e * .045), (0, -.018, e * .052), (0, -.040, e * .030), (0, top, 0)], .0028) for e in (1, -1)]
    for i in range(30): a = i * 2 * np.pi / 30 + rng.normal(0, .025); dr = rng.normal(0, .002); add([c(a, .012, top), c(a, r * .55, top - .018), c(a, r * .90 + dr, top - .052), c(a, r + dr, top - .095), c(a + rng.normal(0, .012), r, top - .095 - h * .5), c(a, r, top - .095 - h)], .0016 * rng.uniform(.85, 1.15))
    for y, q, rr in ((top - .052, .0024, r * .905), (top - .095, .0030, r), (top - .095 - h * .5, .0026, r), (top - .095 - h + .004, .0050, r + .002)): add([c(a, rr + .0015, y + .0015 * np.sin(a * 5)) for a in cl], q)
    add([(-r * .9, top - .095 - h * .55, .01), (r * .9, top - .095 - h * .55, -.01)], .0032); q = np.concatenate(X); cc = np.asarray(col) * (1 + .3 * noise(q * 60, 1., 2, seed=3))[:, None]; rigid(s, q @ M + G, np.concatenate(F), np.stack([q[:, 0] + q[:, 2], q[:, 1]], 1), 'handL', 'cage', 'straw', 'leather', 0, cc, ctr=G - np.array([0, .18, 0]) @ M)
    blob(s, np.array([0, top - .097 - h, 0]) @ M + G, (r * 2, .010, r * 2), 'handL', (.17, .11, .055), 'floor', seed=2, mat='leather', fab='leather', rough=.01, sq=.9, R=M.T)
    for i, (x, y, z, yaw) in enumerate(((-.040, top - .095 - h * .55 + .030, .004, 1.3), (.045, top - .095 - h * .55 + .030, -.006, -1.9), (.01, top - .090 - h + .030, .045, .4))):
        c_, s_ = np.cos(yaw), np.sin(yaw); Y = np.array([[c_, 0, -s_], [0, 1, 0], [s_, 0, c_]]); at = np.array([x, y, z]); B = [((0, 0, 0), (.036, .038, .058), (.115, .080, .048)), ((0, .021, .020), (.026, .026, .028), (.135, .085, .045)), ((0, .020, .037), (.005, .005, .012), (.10, .075, .05)), ((0, -.006, -.042), (.014, .005, .045), (.060, .042, .030)), ((0, -.008, .012), (.028, .024, .034), (.30, .26, .20))]
        for o, sz, cb in B: blob(s, (np.array(o) @ Y + at) @ M + G, sz, 'handL', cb, 'bird%d' % i, seed=i, mat='straw', fab='leather', rough=.05, sq=1., R=(Y @ M).T, nu=14, nv=9)
def plank(s, L=2.3, w=.215, h=.032, col=(.27, .185, .105)):
    """a sawn board on the left shoulder, a pad of cloth under it"""
    H = s.sk.H; sh = H['uarmL']; bn = dict(spine3=.75, clavL=.25); sec = np.array([(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)], float) * [w / 2, h / 2]; top = s.VB[:13380]; m = (np.abs(top[:, 0] - sh[0] * .72) < .05) & (top[:, 1] > sh[1] - .1) & (top[:, 1] < sh[1] + .11) & (np.abs(top[:, 2] - sh[2]) < .10); y = top[m, 1].max() + .034; u = np.linspace(-L * .56, L * .44, 26); X = []
    for i, v in enumerate(u): k = .2 if i in (0, 25) else 1.; X.append(np.stack([sh[0] * .88 + sec[:, 0] * k + .05 * v, y + h / 2 + sec[:, 1] * k - .10 * v - .010 * v * v, np.full(8, v)], 1))
    q = np.concatenate(X); uv = np.stack([np.tile([0, .1, .215, .23, .25, .35, .465, .48], 26), np.repeat(u, 8)], 1); g = noise(np.stack([q[:, 0] * 90, q[:, 1] * 90, q[:, 2] * 2.2], 1), 1., 3, seed=s.seed + 4); rigid(s, q, grid(26, 8), uv, bn, 'plank', 'leather', 'leather', 0, np.asarray(col) * (1 + .22 * g)[:, None], ctr=np.array([sh[0] * .88, y + h / 2, 0])); blob(s, np.array([sh[0] * .88, y - .010, -.01]), (.17, .045, .24), bn, (.33, .28, .20), 'pad', seed=6, rough=.12)
def blob(s, at, size, bone, col, name, seed=0, mat='cloth', fab='coarse', tint=0, rough=.10, sq=.8, R=np.eye(3), nu=30, nv=20):
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(0, np.pi, nv)); q = np.stack([np.sin(b) * np.cos(a), np.cos(b), np.sin(b) * np.sin(a)], -1).reshape(-1, 3); q = np.sign(q) * np.abs(q) ** sq; q = q * (1 + rough * noise(q, 1.8, 3, seed=s.seed + seed))[:, None]; X = (q * np.asarray(size) / 2) @ np.asarray(R).T + at; return rigid(s, X, grid(nv, nu), np.stack([a.ravel() * size[0] / 2, b.ravel() * size[1] / 2], 1), bone, name, mat, fab, tint, col, ctr=np.asarray(at))
def static(p_):
    """stands on the ground, does not move with anybody"""
    X, N = p_.bind.astype(np.float32), p_.N.astype(np.float32); p_.sim = lambda *a: (X, N); p_.bind = None; return p_
def stool(s, y, at=(0, 0, -.02), r=.17, col=(.13, .085, .045)):
    n = 40; t = np.linspace(0, 2 * np.pi, n, endpoint=False); X = []; U = []
    for i, (q, h) in enumerate([(.02, 0), (.9, 0), (1, .006), (1, .030), (.95, .036), (.02, .036)]): X.append(np.stack([np.cos(t) * r * q * (1 + .02 * np.sin(3 * t)), np.full(n, h), np.sin(t) * r * q], 1)); U.append(np.stack([t * .1, np.full(n, i * .03)], 1))
    c = np.array([at[0], y - .038, at[2]]); static(rigid(s, np.concatenate(X) + c, grid(6, n), np.concatenate(U), 'pelvis', 'stool', 'leather', 'leather', 0, col, ctr=c + [0, .018, 0]))
    for a in (.5, 2.6, 4.7): d = np.array([np.cos(a), 0, np.sin(a)]); X = np.concatenate([np.stack([np.cos(t[::4]) * .016, 0 * t[::4], np.sin(t[::4]) * .016], 1) + d * r * (.62 + .38 * (1 - u)) + [0, u * (y - .03), 0] + [at[0], 0, at[2]] for u in np.linspace(0, 1, 5)]); static(rigid(s, X, grid(5, 10), X[:, :2] * .5, 'pelvis', 'leg', 'leather', 'leather', 0, col, ctr=None))

def sack(s, at, size, bone, col, R):
    """sack of corn: full and heavy below, corners standing out, its mouth tied"""
    nu, nv = 96, 64; a, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(-1, 1, nv)); rng = np.random.default_rng(s.seed + 9); tie = .80; w = np.where(v < tie, np.clip(1 - np.abs((v + .1) / 1.02) ** 5, .02, 1) ** .55, 0); nk = np.clip((v - .52) / (tie - .52), 0, 1); w = np.where(v < tie, w * (1 - nk ** 1.4) + .20 * nk ** 1.4, .20 + .26 * np.clip((v - tie) / .15, 0, 1)); w = np.where(v > .985, .02, w); q = np.stack([np.cos(a), np.sin(a), v], -1); n1 = noise(q.reshape(-1, 3), 1.1, 2, seed=s.seed + 5).reshape(a.shape); n2 = noise(q.reshape(-1, 3) * [2.6, 2.6, .8], 1.6, 2, seed=s.seed + 6).reshape(a.shape); fold = np.sin(a * 11 + 3 * n1 + rng.uniform(0, 6)) * (.16 * np.clip((v - .25) / .5, 0, 1) ** 1.5 + .05 * np.clip((-v - .55) / .4, 0, 1)); r = w * (1 + .07 * n1 + .045 * n2 + fold); c, sn = np.cos(a), np.sin(a); x = np.sign(c) * np.abs(c) ** .86 * r * size[0] / 2; y = np.sign(sn) * np.abs(sn) ** .86 * r * size[1] / 2; y = np.where(y < 0, y * (1 - .28 * np.exp(-(v / .45) ** 2)), y) - .030 * v ** 2; X = np.stack([x, y, v * size[2] / 2], -1).reshape(-1, 3) @ np.asarray(R).T + at; p_ = rigid(s, X, grid(nv, nu), np.stack([a.ravel() * size[0] / 2, v.ravel() * size[2] / 2], 1), bone, 'sack', 'cloth', 'coarse', 0, col, ctr=np.asarray(at)); p_.dirt[:] = .35; return p_
