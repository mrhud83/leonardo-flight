"""The colour of old hand-dyed wool, in three layers, all multiplied in linear light:
1 threads   fab_*_color.jpg: warp and weft of another tone, and the fibres of the blend in each thread. Mean 1 (stored / GAIN).
2 the vat   <name>_v.webp (layout of uv2): R age 0 deep .5 as in dyes.py 1 faded; G and B small turns of hue and strength. Bolts, streaks along the loom, sun, wear, the protected folds.
3 the soil  <name>_d.webp.
apply() is the formula; near.py and the engines build the same."""
import numpy as np; from core import noise
LUM = np.array([.3, .5, .2])
def strength(d):
    """how much of the threads' own colour is seen: all in undyed blends, little where the piece went into the vat"""
    d = np.asarray(d, float); s = 1 - d.min(-1) / np.maximum(d.max(-1), 1e-4); return np.clip(1.15 - 1.05 * s, .35, 1.)
def apply(d, t, h):
    """d dye (.., 3), t factor of the thread picture, h <name>_v 0..1 -> linear colour"""
    L = (d @ LUM)[..., None]; old = (.52 * d + .48 * L * np.array([1.10, 1., .82])) * 1.45; new = d * (.60 + .40 * d / np.maximum(d.max(-1, keepdims=True), 1e-4)) * np.array([.80, .70, .68]); a = h[..., :1] * 2 - 1; c = d * (1 - np.abs(a)) + np.where(a > 0, old, new) * np.abs(a); s_ = 1 - d.min(-1) / np.maximum(d.max(-1), 1e-4); g = np.stack([0 * h[..., 1], (.06 + .50 * s_) * (h[..., 1] - .5), .75 * (h[..., 2] - .5)], -1); k = strength(d)[..., None]; tl = (t @ LUM)[..., None]; return c * np.exp(g - g.mean(-1, keepdims=True)) * (tl + (t - tl) * k)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def vat(s, u, pid, X, N, cv, dh, ds, sleeve, yb, seed, work, garment):
    """the picture <name>_v for one piece of the pattern: u metres on the pattern, cv ridge (1) or valley (-1)"""
    r = np.random.default_rng(seed * 7 + pid * 131 + garment * 17); z = lambda fu, fv, o, k: noise(np.c_[u[:, 0] * fu, u[:, 1] * fv, np.full(len(u), k + seed * .13 + pid * 2.7)], 1., o, seed=seed % 97 + int(k)) * 1.6
    bolt = r.normal(0, 1, 3); y = X[:, 1]; body = sleeve < 0
    streak = .75 * z(7, .8, 2, 1) + .25 * z(20, 1.5, 2, 2); cloud = z(5, 3.6, 3, 3); mid = z(14, 11, 3, 4); bar = z(.9, 210, 1, 5); bar2 = z(.7, 46, 2, 6); warp = z(170, .8, 1, 7); run = z(17, 2.6, 3, 8)
    shd = sm(.15, .85, N[:, 1]); top = np.minimum.reduce([np.linalg.norm((X - s.sk.H['uarm' + e]) * [1, .8, 1], axis=1) for e in 'LR']); chest = sm(.34, .06, s.sk.H['uarmL'][1] + .02 - y) * sm(-.3, .6, N[:, 2]) * (y > .5)
    sun = .62 * shd + .30 * chest * body + .34 * sm(.16, .05, top) + (.22 * sm(.1, .8, np.abs(N[:, 0])) * ~body); ridge = .30 * np.clip(cv, 0, 1); deep = .46 * np.clip(-cv, 0, 1); joint = np.zeros(len(u))
    if not body.all(): L_ = sleeve.max(); joint = .38 * np.exp(-((sleeve - .46 * L_) / .055) ** 2) * sm(-.2, .5, -N[:, 2] + .2)
    for e in 'LR': joint = joint + .34 * body * np.exp(-(np.linalg.norm((X - s.sk.H['calf' + e] - [0, 0, .05]) * [1, .8, .6], axis=1) / .085) ** 2)
    belt = .34 * np.exp(-((y - yb + .025) / .030) ** 2) if yb else 0.; pit = .5 * sm(.17, .07, top + .5 * np.clip(N[:, 1], 0, 1)) * sm(.1, -.5, N[:, 1]); seam = .40 * np.exp(-(ds / .0035) ** 2)
    a = .5 + .5 * .68 * ((.22 + .78 * work) ** .5 * (sun + ridge + joint) * (1 + .5 * mid) * .95 - .13 - deep - belt - pit - seam + .30 * streak + .26 * cloud + .20 * mid + .07 * bar + .10 * bar2 + .05 * warp + .11 * bolt[0])
    a = a + .10 * sm(.004, .0, dh)
    g = .5 + .5 * .66 * (.42 * z(3.6, 2.4, 2, 11) + .30 * z(8, 1.2, 2, 12) + .16 * z(17, 14, 2, 13) + .11 * bar2 + .07 * bar + .17 * bolt[1] + .14 * sun - .20 * deep - .16 * (pit + belt))
    b = .5 + .5 * .70 * (.42 * z(3.2, 2.6, 2, 21) + .24 * z(6, 1.2, 2, 22) + .16 * z(19, 12, 2, 23) + .09 * z(1, 90, 1, 24) + .16 * bolt[2] - .12 * sun + .08 * deep + .22 * run * sm(.5, .2, a))
    return np.clip(np.c_[a, g, b], 0, 1)
# ---- threads
def periodic(shape, sig, rng):
    from scipy.ndimage import gaussian_filter as gf; a = gf(rng.standard_normal(shape).astype('f'), sig, mode='wrap'); return a / a.std()
BLEND = dict(wool=((1.62, 1.45, 1.12, .24), (1.30, .98, .62, .22), (1.18, .66, .40, .14), (.72, .60, .48, .22), (.42, .40, .42, .18)), felt=((1.55, 1.40, 1.12, .25), (1.25, .97, .66, .25), (1.1, .68, .45, .12), (.74, .63, .52, .22), (.45, .43, .44, .16)), coarse=((1.50, 1.36, 1.08, .3), (1.25, .98, .66, .28), (1.05, .72, .48, .14), (.70, .60, .48, .18), (.48, .44, .42, .10)), linen=((1.16, 1.12, 1.02, .45), (1.02, .95, .80, .3), (.86, .80, .70, .25)), knit=((1.35, 1.2, .98, .3), (1.18, .92, .66, .25), (1.05, .72, .50, .12), (.78, .68, .56, .2), (.55, .50, .50, .13)))
def threads(name, m, n_warp, n_weft, N, seed=3, warpface=None, mixk=1.):
    """m: the photograph's grey factor (N, N) mean 1 -> (N, N, 3): thread by thread another blend, and loose fibres of one colour lying over them"""
    rng = np.random.default_rng(seed); B = np.array(BLEND[name]); w = B[:, 3] / B[:, 3].sum(); C = B[:, :3]; C = C / (w @ C)[None]; edge = np.cumsum(w)
    from scipy.stats import norm; cls = lambda f: np.minimum(np.searchsorted(edge, norm.cdf(f / f.std())), len(w) - 1)
    def yarn(k, axis):
        """every thread is a blend: the share of each fibre wanders along it"""
        nlen = 64; c = np.zeros((k, nlen, 3), 'f'); base = rng.standard_normal((k, 1)) * .085 + rng.standard_normal((k, 1)) * np.array([.045, .0, -.085]); wob = periodic((k, nlen, 1), (0, 2.2, 0), rng)[..., 0]; pick = cls(periodic((k, nlen, 1), (0, 1.3, 0), rng)[..., 0]); c = .55 + .45 * C[pick]; c = c * np.exp(base[:, None] + .07 * wob[..., None]); i = (np.arange(N) * k // N); j = np.arange(N) * nlen / N; j0 = j.astype(int); f = (j - j0)[None, :, None]; a = c[i][:, j0] * (1 - f) + c[i][:, (j0 + 1) % nlen] * f; return a if axis == 0 else a.transpose(1, 0, 2)
    wa, we = yarn(n_warp, 1), yarn(n_weft, 0); wa = wa * np.array([.93, .95, 1.0]); we = we * np.array([1.07, 1.02, .90])
    f = warpface if warpface is not None else .5; f = np.asarray(f)[..., None] if np.ndim(f) else f; y = wa * f + we * (1 - f); y = y if name not in ('felt', 'wool') else 1 + dict(felt=.35, wool=.30)[name] * (y - 1)
    fib = np.ones((N, N, 3), 'f'); k_ = np.zeros((N, N), 'f')
    for ang, (sy, sx) in enumerate(((14, .55), (.55, 14), (8, .6), (.6, 8))): q = periodic((N, N), (sy, sx), rng); q = q if ang < 2 else np.roll(q, 77, ang % 2); pk = cls(periodic((N, N), (sy * 1.1, sx * 1.3), rng)); on = sm(.9, 1.9, q)[..., None]; fib = fib * (1 - on) + C[pk] * on
    fs = dict(felt=.62, wool=.66).get(name, .30); c = y * (1 - fs * mixk) + fib * y * fs * mixk; c = c * (1 + .0 * k_[..., None]); c = c / c.mean((0, 1)); c = 1 + (c - 1) * mixk; lc = (c @ LUM)[..., None]; c = c / lc * (1 + .55 * (lc - 1)); return np.clip(c * m[..., None], .12, 1.6)
