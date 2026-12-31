from grip import *
import time
g = make(verbose=False); SC = .95; V, w, lab, names, q, H, T, wr, s, n, d, l = (g[k] for k in ('V', 'w', 'lab', 'names', 'q', 'H', 'T', 'wr', 's', 'n', 'd', 'l')); NI = {b: i for i, b in enumerate(names)}; cyl = g['cyl']
def rot(ax, a): return B.rot(ax, np.degrees(a))
def seg(b): return lab == NI[b]
FN = ('index', 'middle', 'ring', 'pinky'); ax = {}
for f in FN:                                         # bending axis of each finger: square to the finger, in the plane of the palm
    fd = unit(H[f + '3' + s] - H[f + '1' + s]); ax[f] = unit(np.cross(fd, n))
SL = float(sys.argv[2]) * unit(EL - WR) + np.array([0, .004, 0])
def posed(pitch, yaw, ang, th, lift=SL, spread=None):
    """ang[f] = three bends; th = thumb: three turns of the root, bend of the middle and end joint"""
    G = g['place'](pitch, yaw); M = np.zeros((len(names), 3, 4)); org = WR + np.asarray(lift)
    def put(b, R, at): M[NI[b], :, :3] = R * SC; M[NI[b], :, 3] = at - R @ H[b] * SC
    fa = unit(H['handR'] - H['farmR']); f1 = unit(WR - EL)          # forearm keeps to the arm of the figure
    v = np.cross(G @ fa, f1); c = (G @ fa) @ f1; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rf = (np.eye(3) + K + K @ K / (1 + c)) @ G
    M[NI['farmR'], :, :3] = Rf * SC; M[NI['farmR'], :, 3] = org - Rf @ wr * SC; put('handR', G, org)
    for f in FN:
        R = G @ rot(n, (spread or {}).get(f, 0)); at = org + G @ (H[f + '1R'] - wr) * SC
        for k in range(3):
            b = f'{f}{k+1}R'
            if k: at = at + R @ (H[b] - H[f'{f}{k}R']) * SC
            R = R @ rot(ax[f], ang[f][k]); put(b, R, at)
    R = G @ rot(l, th[0]) @ rot(n, th[1]) @ rot(d, th[2]); at = org + G @ (H['thumb1R'] - wr) * SC; put('thumb1R', R, at); td = unit(H['thumb3R'] - H['thumb2R']); ta = TA
    for k, a in ((2, th[3]), (3, th[4])): at = at + R @ (H[f'thumb{k}R'] - H[f'thumb{k-1}R']) * SC; R = R @ rot(ta, a); put(f'thumb{k}R', R, at)
    tip = at + R @ (T['thumb3R'] - H['thumb3R']) * SC
    return M, tip
# thumb bends about the side of its nail: from its own flesh, the pad is where the mean of the end piece's far vertices points to the palm side
tb = unit(T['thumb3R'] - H['thumb2R']); TA = unit(np.cross(tb, unit(n * .55 - d * 0 + np.cross(tb, n) * .0 + l * .80)))
def skin(M): return np.einsum('nij,nj->ni', np.einsum('nb,bij->nij', w, M[:, :, :3]), V) + w @ M[:, :, 3]
Z = {f: [0, 0, 0] for f in FN}; th0 = [0, 0, 0, 0, 0]; pr = .0010; yaw = float(sys.argv[1])
def gap(P, b): return cyl(P[seg(b)]).min()
# palm down on the bar
lo, hi = -.5, .6
for _ in range(22):
    m = (lo + hi) / 2; P = skin(posed(m, yaw, Z, th0)[0]); lo, hi = (m, hi) if np.sort(cyl(P[seg('handR')]))[4] < -.0030 else (lo, m)
pitch = hi; print('pitch deg', np.degrees(pitch).round(1))
P1 = skin(posed(pitch, yaw, {**Z, 'index': [.5, 0, 0]}, th0)[0]); P0 = skin(posed(pitch, yaw, Z, th0)[0]); sign = -1 if P1[seg('index3R')][:, 1].mean() > P0[seg('index3R')][:, 1].mean() else 1
md = unit(H['middle3R'] - H['middle1R']); SP = {}
for f in FN: fd = unit(H[f + '3R'] - H[f + '1R']); fd = unit(fd - n * (fd @ n)); m0 = unit(md - n * (md @ n)); SP[f] = np.arctan2(np.cross(fd, m0) @ n, fd @ m0) * .85
_p = posed; posed = lambda a, b, c, t: _p(a, b, c, t, spread=SP)
ang = {f: [0, 0, 0] for f in FN}
AT = dict(index=2.25, middle=2.4, ring=2.35, pinky=2.15); want = dict(index=(.7, .95, .5), middle=(.75, 1.0, .55), ring=(.8, 1.0, .55), pinky=(.8, .95, .5))
for f in FN:
    S3 = [seg(f'{f}{k}R') for k in (1, 2, 3)]; al = S3[0] | S3[1] | S3[2]; wa, Va = w[al], V[al]; la = lab[al]; idx = [la == NI[f'{f}{k}R'] for k in (1, 2, 3)]
    def fc(a):
        M = posed(pitch, yaw, {**ang, f: [sign * x for x in a]}, th0)[0]; P = np.einsum('nij,nj->ni', np.einsum('nb,bij->nij', wa, M[:, :, :3]), Va) + wa @ M[:, :, 3]; c = cyl(P); gs = [c[k].min() for k in idx]
        r = sum(u * ((x + pr) / .0016) ** 2 if x < -pr else u * ((x + pr) / .004) ** 2 for x, u in zip(gs, (.35, 1, 1.5))); r += sum(((x - y) / .35) ** 2 for x, y in zip(a, want[f])) * .8; r += 40 * sum(max(0, -x) ** 2 + max(0, x - m) ** 2 for x, m in zip(a, (1.45, 1.75, 1.2))); r += ((a[2] - .6 * a[1]) / .35) ** 2 * .5; c3 = P[idx[2]].mean(0); an = np.arctan2(-(c3[2] - BAR[2]), c3[1] - BAR[1]); an = an if an > -1.2 else an + 2 * np.pi; r += ((an - AT[f]) / .28) ** 2; return r
    o = min((minimize(fc, x0, method='Nelder-Mead', options=dict(maxiter=260, xatol=2e-3, fatol=2e-3)) for x0 in (want[f], (.4, .9, .5), (.5, 1.3, .6))), key=lambda r: r.fun); ang[f] = [sign * x for x in o.x]; print(f, np.degrees(o.x).round(0), round(o.fun, 2))
# thumb: round the back and under, its pad on the wood, near the first two fingertips
def cost(th):
    M, tip = posed(pitch, yaw, ang, th); P = skin(M); c = 0
    for b, wgt in (('thumb2R', 1), ('thumb3R', 2)): m = cyl(P[seg(b)]).min(); c += wgt * ((m + pr) / .003) ** 2
    m = cyl(P[seg('thumb1R')]).min(); c += (min(m + pr, 0) / .002) ** 2 * 2
    a = np.arctan2(-(tip[2] - BAR[2]), tip[1] - BAR[1]); a = a if a < 1 else a - 2 * np.pi; c += ((a + 2.75) / .22) ** 2 + ((tip[0] - TX) / .010) ** 2
    c += .25 * sum((np.array(th) / [.8, .8, .8, .7, .7]) ** 2) + 8 * max(0, abs(th[3]) - .95) ** 2 * 10 + 8 * max(0, abs(th[4]) - 1.1) ** 2 * 10
    Q = P[seg('thumb3R') | seg('thumb2R')][::3]; O = P[seg('index3R') | seg('index2R') | seg('middle3R')][::2]; dm = np.sqrt(((Q[:, None] - O[None]) ** 2).sum(2)).min(); c += (min(dm - .0035, 0) / .0015) ** 2
    return c
ix = skin(posed(pitch, yaw, ang, th0)[0])[seg('index3R')][:, 0].mean(); TX = ix - .010; best = None; rng = np.random.default_rng(5); t0 = time.time()
for r in range(8):
    o = minimize(cost, rng.uniform(-.7, .7, 5), method='Nelder-Mead', options=dict(maxiter=420, xatol=1e-3, fatol=1e-3))
    if best is None or o.fun < best.fun: best = o
    if time.time() - t0 > 70: break
print('thumb', np.degrees(best.x).round(0), 'cost', round(best.fun, 2), 'tries', r + 1); P = skin(posed(pitch, yaw, ang, best.x)[0])
np.savez(sys.argv[3], P=P, q=q, lab=lab, names=names, w=w, ang=json.dumps(ang), th=best.x, pitch=pitch); print('deepest', cyl(P).min().round(4))
