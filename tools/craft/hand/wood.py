# the bare wooden hand of the pilot: the same closed hand, each finger whittled free of its neighbour, dark hide in the joints, a dark band at the wrist.  hand_posed.npz + hand_field.npz -> hand_sdf.npz (W wood, S leather)
from view import *; from scipy.ndimage import gaussian_filter, map_coordinates; from scipy.spatial import cKDTree; import time
t0 = time.time(); f = np.load('/home/user/data/craft/pilot/hand_field.npz'); D0, lo, H = f['D'], f['lo'], float(f['H']); z = np.load('/home/user/data/craft/pilot/hand_posed.npz', allow_pickle=True); P, w, names = z['P'], z['w'], list(z['names']); NI = {b: i for i, b in enumerate(names)}; ax = unit(EL - WR); n = np.array(D0.shape)
rng = np.random.default_rng(1505); LAT = [rng.uniform(-1, 1, (64, 64, 64)).astype(np.float32) for _ in range(3)]; noise = lambda X, s, i: map_coordinates(LAT[i], (X * s).T % 64, order=1, mode='grid-wrap')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); smax = lambda a, b, k: np.maximum(a, b) + (lambda h: h * h * k * .25)(np.maximum(k - np.abs(a - b), 0) / k); smin = lambda a, b, k: -smax(-a, -b, k)
cen = lambda b: P[w.argmax(1) == NI[b]].mean(0)
def joint(a, b): m = np.minimum(w[:, NI[a]], w[:, NI[b]]); return (P * m[:, None]).sum(0) / m.sum()
FN = ('thumb', 'index', 'middle', 'ring', 'pinky'); P2, Q2 = subdiv(P, z['q'], 2); T2 = B.tri(Q2); N2 = normals(P2, T2); near = cKDTree(P).query(P2)[1]; W2 = w[near]
sel = D0 < .0075; idx = np.stack(np.where(sel), 1); X = (lo + idx * H).astype(np.float32); print('points', len(X) / 1e6, 'M'); lab = np.stack([sum(W2[:, NI[f'{fn}{k}R']] for k in (1, 2, 3)) for fn in FN], 1); lab = np.where(lab.max(1) > .5, lab.argmax(1), 9)[cKDTree(P2).query(X)[1]]; dd, mm = [], []; D = gaussian_filter(D0, 1.25)
for fn in FN:
    m = sum(W2[:, NI[f'{fn}{k}R']] for k in (1, 2, 3)); u_ = cKDTree(P2[(m > .5)]).query(X, distance_upper_bound=.02)[0]; d = np.where(np.isfinite(u_), u_, .02).astype(np.float32); d = np.where((lab == FN.index(fn)) & (D0[sel] < 0), D0[sel], d)
    b = P[w.argmax(1) == NI[f'{fn}3R']]; a = P[w.argmax(1) == NI[f'{fn}2R']].mean(0); u = unit(b.mean(0) - a); tp = b[np.argsort(b @ u)[-25:]].mean(0) - u * .004; q = ((tp - lo) / H).astype(int); sl = tuple(slice(max(v - 36, 0), v + 36) for v in q); g = np.stack(np.meshgrid(*[np.arange(v.start, min(v.stop, e)) for v, e in zip(sl, n)], indexing='ij'), -1) * H + lo; t = ss(.017, .009, np.linalg.norm(g - tp, axis=-1)); D[sl] = D[sl] * (1 - t) + (gaussian_filter(D0[sl], 4.6) - .0006) * t          # a whittled finger has no nail
    dd.append(d); j = 2 if fn == 'thumb' else 1; c = joint(f'{fn}1R', f'{fn}2R') if fn == 'thumb' else joint('handR', f'{fn}1R'); u = unit(cen(f'{fn}{j}R') - c); mm.append(((X - c) @ u).astype(np.float32)); print(fn, round(time.time() - t0), 's')
dd = np.array(dd); mm = np.array(mm); best = dd.argmin(0); d = D[sel]
for i in range(5):
    for j in range(i): q = (best == i) | (best == j); m = np.minimum(mm[i], mm[j])[q]; half = .00055 * ss(.008, .018, m) - .004 * ss(.012, .004, m); d[q] = smax(d[q], half - np.abs(dd[i] - dd[j])[q] / 2, .0010)
d = d + .00022 * noise(X, 95, 0) + .00010 * noise(X, 260, 1); S = np.full(len(X), .03, np.float32)
for i, fn in enumerate(FN):                                                    # the joints: wood cut away to a slot, a ball of dark hide a little below the surface
    ch = ['handR'] + [f'{fn}{k}R' for k in (1, 2, 3)]
    for k in ((2,) if fn == 'thumb' else (1, 2)):
        a, b = ch[k], ch[k + 1]; c = joint(a, b); u = unit(unit(cen(b) - c) + unit(c - cen(a))) if k else unit(cen(b) - c); c = c + u * (.0070 if k == 0 else 0); Y = X - c; t = Y @ u + .0003 * noise(X, 110, 2); r = np.linalg.norm(Y, axis=1); mine = (r < (.0175 if k else .0150)) & (lab == i)
        hw = (.0031 if k else .0026) * (1.0 if fn != 'pinky' else .85); S[mine] = np.minimum(S[mine], smax(d[mine] + .0008, np.abs(t[mine]) - hw - .0012, .0012)); d[mine] = smax(d[mine], hw - np.abs(t[mine]), .0016)
W = D0.copy(); W[sel] = d; L = np.full(D0.shape, .03, np.float32); L[sel] = S; W = W.reshape(-1); L = L.reshape(-1)
I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).astype(np.float32).reshape(-1, 3); ta = ((I * H + lo - WR) @ ax).astype(np.float32); q = np.where(ta > -.035)[0]; Y = I[q] * H + lo - WR; ta = ta[q]; arm = np.linalg.norm(Y - np.maximum(ta, 0)[:, None] * ax, axis=1).astype(np.float32) - (.0270 + .055 * np.maximum(ta, 0)); ph = noise(Y, 45, 2)
U = smin(W[q], smax(arm, ta - .012, .002), .010); W[q] = smax(W[q], ta + .0035, .0012); band = smax(smax(U - .0021 - .0005 * ph, np.abs(ta - .0025 - .0010 * ph) - .0085, .0020), -(U + .004), .001); L[q] = np.minimum(L[q], band)
c = lambda a: np.clip(a, -.03, .06).astype(np.float32).reshape(D0.shape); np.savez('/home/user/data/craft/pilot/hand_sdf.npz', D=c(W), S=c(L), lo=lo, h=H); print('done', round(time.time() - t0), 's')
