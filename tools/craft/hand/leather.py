from view import *; from scipy.ndimage import gaussian_filter, map_coordinates; import time
t0 = time.time(); f = np.load('/home/user/data/craft/pilot/hand_field.npz'); D, lo, H = f['D'], f['lo'], float(f['H']); z = np.load('/home/user/data/craft/pilot/hand_posed.npz', allow_pickle=True); P, w, names = z['P'], z['w'], list(z['names']); NI = {b: i for i, b in enumerate(names)}; ax = unit(EL - WR); n = np.array(D.shape)
rng = np.random.default_rng(1505)
def lattice(k): return rng.uniform(-1, 1, (k, k, k)).astype(np.float32)
LAT = [lattice(64) for _ in range(6)]
def noise(X, s, i): return map_coordinates(LAT[i], (X * s).T % 64, order=1, mode='grid-wrap')
D0 = D; D = gaussian_filter(D0, 1.9)
for fn in ('index', 'middle', 'ring', 'pinky', 'thumb'):                                        # no fingernail shows through a glove: the ends are bridged more
    b = P[w.argmax(1) == NI[f'{fn}3R']]; a = P[w.argmax(1) == NI[f'{fn}2R']].mean(0); u = unit(b.mean(0) - a); tp = b[np.argsort(b @ u)[-25:]].mean(0) - u * .004; c = ((tp - lo) / H).astype(int); k = 34; sl = tuple(slice(max(v - k, 0), v + k) for v in c); g3 = np.stack(np.meshgrid(*[np.arange(q.start, min(q.stop, m)) for q, m in zip(sl, D.shape)], indexing='ij'), -1); r = np.linalg.norm(g3 * H + lo - tp, axis=-1); t = np.clip((.017 - r) / .008, 0, 1); t = t * t * (3 - 2 * t); D[sl] = D[sl] * (1 - t) + (gaussian_filter(D0[sl], 5.2) - .0007) * t
D = D                                                                    # leather bridges nails, small creases and the clefts between fingers
band = np.abs(D) < .0075; idx = np.stack(np.where(band), 1); X = (lo + idx * H).astype(np.float32); d = D[band] - .0011; print('band', len(X) / 1e6, 'M')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); add = np.zeros(len(X), np.float32)
cen = lambda b: P[w.argmax(1) == NI[b]].mean(0)
def joint(a, b): m = np.minimum(w[:, NI[a]], w[:, NI[b]]); return (P * m[:, None]).sum(0) / m.sum()
wob = noise(X, 95, 0) + .5 * noise(X, 210, 1); palm = cen('handR'); n1 = noise(X, 330, 2)
# folds at every joint: deep and close on the inside of the bend, stretched and faint outside
for fn in ('index', 'middle', 'ring', 'pinky', 'thumb'):
    ch = ['handR'] + [f'{fn}{k}R' for k in (1, 2, 3)]
    for k in range(1 if fn == 'thumb' else 0, 3):
        a, b = ch[k], ch[k + 1]; c = joint(a, b); u = unit(cen(b) - cen(a)) if k else unit(cen(b) - c); m = np.linalg.norm(X - c, axis=1) < (.017 if k else .019); Y = X[m] - c; t = Y @ u; inn = unit((cen(a) + cen(b)) / 2 - c + 1e-6); s = ss(-.004, .006, Y @ inn); env = np.exp(-(t / (.0050 if k else .0065)) ** 2)
        rip = np.sin(2 * np.pi * t / .0037 + 2.4 * wob[m]); rip = np.sign(rip) * np.abs(rip) ** .7; add[m] += env * rip * (.00022 + .00048 * s) * (.65 + .5 * n1[m]).clip(.1, 1.2)
    # seam along both sides of each finger
    for k in (1, 2, 3):
        if fn == 'thumb' and k == 1: continue
        b = ch[k]; c = cen(b); u = unit(cen(b) - (joint(ch[k - 1], b))); side = np.array([1., 0, 0]); side = unit(side - u * (side @ u)); bk = np.cross(u, side); Y = X - c; t = Y @ u; m = (np.abs(t) < .0145) & (np.linalg.norm(Y, axis=1) < .021); r = np.abs(Y[m] @ bk + .0010 * wob[m]); on = ss(.0145, .0120, np.abs(t[m])); add[m] -= on * (.00055 * np.exp(-(r / .00060) ** 2) - .00030 * np.exp(-((r - .0014) / .0006) ** 2)) * (.8 + .4 * (np.sin(2 * np.pi * t[m] / .0026) > .2))
# three raised lines on the back of the hand, from between the knuckles towards the wrist
back = np.array([0, 1., 0]); kn = [joint('handR', f + '1R') for f in ('index', 'middle', 'ring', 'pinky')]
for i in range(3):
    a = (kn[i] + kn[i + 1]) / 2; a = a + unit(WR - a) * .010; e = a + (WR + ax * .012 - a) * .52 + np.array([(1 - i) * -.0045, 0, 0]); u = e - a; L = np.linalg.norm(u[[0, 2]]); Y = X[:, [0, 2]] - a[[0, 2]]; u2 = u[[0, 2]] / L; t = Y @ u2; r = np.abs(Y @ np.array([-u2[1], u2[0]]) + .0009 * wob); m = (t > 0) & (t < L) & (X[:, 1] > palm[1] + .006); add[m] -= .00085 * np.exp(-(r[m] / .00085) ** 2) * ss(0, .006, t[m]) * ss(L, L - .012, t[m]) * (.75 + .35 * (np.sin(2 * np.pi * t[m] / .0031) > 0))
# worn leather is never even: slow swellings, short creases, thicker where it rubs the bar
ta = (X - WR) @ ax; add += .00042 * noise(X, 60, 3) + .00024 * noise(X, 150, 4); cr = np.abs(noise(X * [1, 1, .55], 120, 5)); add += .00016 * ss(.05, 0, cr) * noise(X, 50, 2).clip(0, 1) * ss(-.080, -.035, ta)
# folds round the wrist, strap, cuff
rr = np.linalg.norm((X - WR) - ta[:, None] * ax, axis=1); d = d + add
D[band] = d
g = [np.arange(k) for k in n]; I = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype(np.float32).reshape(-1, 3); ta = ((I * H + lo - WR) @ ax).astype(np.float32); sel = ta > -.040; Xs = I[sel] * H + lo; ta = ta[sel]; ph = noise(Xs, 45, 3); p2 = noise(Xs, 110, 1); Df = D.reshape(-1); dd = Df[sel]; y = Xs - WR; L = np.linalg.norm(EL - WR); q = np.clip(ta, 0, L * .8)
smax = lambda a, b, k: np.maximum(a, b) + (lambda h: h * h * k * .25)(np.maximum(k - np.abs(a - b), 0) / k); smin = lambda a, b, k: -smax(-a, -b, k)
arm = np.linalg.norm(y - q[:, None] * ax, axis=1).astype(np.float32) - (.0275 + .055 * q)                                     # the wooden forearm the glove is pulled over
flare = .0038 * ss(.020, .044, ta); fold = np.exp(-((ta - .001) / .0125) ** 2); LC = .0430 + .0030 * noise(Xs, 38, 0)
sleeve = arm - (.0026 + flare + .0011 * ph + .0011 * np.exp(-((ta - LC + .0026) / .0020) ** 2)) + fold * (.0010 * np.sin(2 * np.pi * ta / .0085 + 2.6 * ph + 1.6 * p2))
dd = smin(dd, sleeve, .016); strap = smax(arm - (.0050 + .0011 * ph), np.abs(ta - .0185 - .0014 * ph) - .0042, .0016); dd = np.minimum(dd, strap); dd = smax(dd, ta - LC, .0014)
hole = np.maximum(arm - (.0010 + flare + .0011 * ph), .026 - ta); dd = smax(dd, -hole, .0012); Df[sel] = dd; D = Df.reshape(D.shape)
c = lambda a: a.astype(np.float32); np.savez('/home/user/data/craft/pilot/hand_sdf.npz', D=c(np.clip(D, -.03, .06)), lo=lo, h=H); print('done', round(time.time() - t0), 's')
