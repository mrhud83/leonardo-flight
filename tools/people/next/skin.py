"""Skin: colour, relief and gloss of head and hands, painted from causes (blood, sun, beard, age, work) on the common base mesh. Everything is computed; the area masks for lips, lids, ears and nails come from the CC0 set of the base mesh."""
import functools, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image
from body import *; from core import uvmap, noise, cells
RES = 2; HW, HH = 1024 * RES, 1344 * RES; C0 = np.array([.875, .485]); SC = np.array([.075, .085])
def warp(uv): return np.arcsinh((uv - C0) / SC)
LO, HI = warp(np.array([.638, .145])), warp(np.array([.999, .826]))
def headuv(uv):
    """own layout for the head: the base mesh's, opened up round the face. 0..1"""
    return (warp(uv) - LO) / (HI - LO)
@functools.lru_cache(None)
def faces():
    B = base(); W = weights(); f = B['G']['body']; Q, QT = B['Q'][f], B['QT'][f]; c = B['UV'][QT].mean(1); w = W[:, BI['head']] + W[:, BI['neck']]
    hd = (c[:, 0] > .638) & (c[:, 1] > .145) & (c[:, 1] < .83) & (w[Q].min(1) > .02); ha = (c[:, 0] > .355) & (c[:, 0] < .77) & (c[:, 1] < .20) & (W[:, [i for i, b in enumerate(ALL) if b[:-1] in ('hand', 'farm') or b in FING]].sum(1)[Q].min(1) > .5); a = np.array(Image.open(MH + 'textures/mpfb_inside-mouth.jpg').convert('L')); p_ = np.clip((c * 2048).astype(int), 0, 2047); im = a[2047 - p_[:, 1], p_[:, 0]] > 128; return Q, QT, hd, ha, im | ((c[:, 0] > .75) & (c[:, 1] < .145))
class Atlas:
    """texels of one map with their place on the base mesh"""
    def __init__(s, keep, uvf, W, H):
        B = base(); Q, QT, *_ = faces(); q, t = Q[keep], QT[keep]; uv = B['UV'][t]; s.W, s.H = W, H; tq = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); tu = np.concatenate([uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]).reshape(-1, 2); px = uvf(tu) * [W, -H] + [0, H]; T = np.arange(len(tu)).reshape(-1, 3); s.tri, s.b = uvmap(T, px, W, H); s.m = s.tri >= 0; s.tq = tq; s.tu = tu
        k = s.tri[s.m]; b = np.c_[1 - s.b[s.m].sum(1), s.b[s.m]]; s.k, s.bc = k, b; s.P = (B['V'][tq[k]] * b[:, :, None]).sum(1); s.uv = (tu.reshape(-1, 3, 2)[k] * b[:, :, None]).sum(1); s.tree = cKDTree(s.P); s.N = None
        a = px.reshape(-1, 3, 2)[k]; P = B['V'][tq[k]] * .1; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; u1, u2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; d = u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0]; d = np.where(np.abs(d) < 1e-9, 1e-9, d); s.dx = np.linalg.norm((e1 * u2[:, 1:] - e2 * u1[:, 1:]) / d[:, None], axis=1); s.dy = np.linalg.norm((e2 * u1[:, :1] - e1 * u2[:, :1]) / d[:, None], axis=1)      # metres per texel
        s.ix = distance_transform_edt(~s.m, return_distances=False, return_indices=True); q = B['UV'] ; s.N = normals(B['V'], tri(base()['Q'][base()['G']['body']]))[tq[k]][:, 0]
    def img(s, v): o = np.zeros((s.H, s.W) + v.shape[1:], np.float32); o[s.m] = v; return o[s.ix[0], s.ix[1]]
    def mask(s, name): a = np.array(Image.open(MH + f'textures/mpfb_{name}.jpg').convert('L')).astype(np.float32) / 255; from scipy.ndimage import map_coordinates as mc; return mc(a, [(1 - s.uv[:, 1]) * 2047, s.uv[:, 0] * 2047], order=1)
    def lines(s, pts, r):
        """distance (dm) of every texel to a set of points, up to r"""
        d, _ = cKDTree(pts).query(s.P, distance_upper_bound=r); return np.where(np.isfinite(d), d, 9.)
    def tonormal(s, h):
        """height in metres -> tangent normal"""
        H = s.img(h); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1))[s.m] / (2 * s.dx); gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0))[s.m] / (2 * s.dy); n = np.stack([-gx, gy, np.ones_like(gx)], 1); return n / np.linalg.norm(n, axis=1, keepdims=True)
@functools.lru_cache(None)
def head(): Q, QT, hd, ha, im = faces(); return Atlas(hd & ~im, headuv, HW, HH)
handuv = lambda uv: np.stack([(uv[:, 0] - .358) / .41, uv[:, 1] / .198], 1)
@functools.lru_cache(None)
def hands(): Q, QT, hd, ha, im = faces(); return Atlas(ha, handuv, 1024 * RES, 512 * RES)
g = lambda P, c, r: np.exp(-(((P - np.asarray(c)) / np.asarray(r)) ** 2).sum(1))
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
@functools.lru_cache(None)
def front():
    B = base(); Q, QT, hd, ha, im = faces(); v = np.unique(Q[hd & ~im]); P = B['V'][v]; n = normals(B['V'], tri(B['Q'][B['G']['body']]))[v]; m = n[:, 2] > .1; from scipy.interpolate import LinearNDInterpolator as LI; return LI(P[m][:, :2], P[m][:, 2])
def on(xy, n=60, jit=0, rng=None):
    """a smooth line through (x, y) points, laid on the front of the face"""
    xy = np.asarray(xy, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; from scipy.interpolate import PchipInterpolator as PI; t = np.linspace(0, s[-1], n); q = np.stack([PI(s, xy[:, k])(t) for k in (0, 1)], 1)
    if jit: q[:, 1] += gaussian_filter(rng.normal(size=n), 5) * jit * 3; q[:, 0] += gaussian_filter(rng.normal(size=n), 5) * jit * 2
    z = front()(q); ok = np.isfinite(z); return np.c_[q, z][ok], (t / s[-1])[ok]
def tone(spec):
    """linear colour of plain skin and of its blood"""
    f = spec.get('tan', .4); fair = np.array([.50, .300, .200]); tan = np.array([.285, .142, .076]); return fair * (1 - f) + tan * f
def head_maps(spec, seed):
    """spec: age, sex, tan 0..1, ruddy, stubble 0..1, dirt, brow (colour, weight), beard colour, freckles"""
    A = head(); P = A.P; X = np.abs(P[:, 0]); rng = np.random.default_rng(seed); age = spec['age']; old = np.clip((age - 28) / 42, 0, 1.2); male = spec.get('sex', 1); n1, n2, n3 = noise(P, 1.1, 3, seed=seed), noise(P, 4.5, 3, seed=seed + 5), noise(P, 16, 3, seed=seed + 9); wob = P + np.stack([noise(P, 3, 2, seed=seed + k) for k in (11, 12, 13)], 1) * .06
    lip = sm(.25, .75, A.mask('lips')); ear = sm(.2, .8, A.mask('ears')); lid = gaussian_filter(A.img(A.mask('eyelids')), 5 * RES)[A.m]; Pw = np.c_[np.abs(wob[:, 0]), wob[:, 1:]]; ru = spec.get('ruddy', .5)
    c = np.tile(tone(spec), (len(P), 1)); mel = np.zeros(len(P)); hb = np.zeros(len(P))
    # blood: cheeks, nose, ears, chin, round the eyes, knuckles of the brow
    hb += (.25 * g(Pw, (.43, 6.92, 1.25), (.24, .22, .5)) + .32 * g(Pw, (0, 6.93, 1.65), (.17, .15, .35)) + .3 * g(Pw, (.13, 6.85, 1.5), (.09, .09, .3)) + .22 * g(Pw, (0, 6.33, 1.5), (.2, .13, .4)) + .10 * g(Pw, (0, 7.7, 1.5), (.5, .2, .5))) * (.5 + ru) + .55 * ear * (.6 + .6 * ru)
    hb += .29 * (n2 * .7 + n3 * .6) * (.5 + ru) + .20 * n1 + (.12 + .14 * male) * lid + .25 * g(Pw, (.17, 7.24, 1.35), (.06, .06, .3)) + .10 * g(Pw, (0, 5.9, .9), (.6, .35, .9))
    cap = cells(P + np.stack([n3, n2, n1], 1) * .03, 9, seed=seed + 3); vein = np.exp(-((cap[:, 1] - cap[:, 0]) / .06) ** 2); hb += vein * (g(Pw, (.42, 6.95, 1.25), (.17, .13, .4)) + g(Pw, (.09, 6.88, 1.55), (.1, .1, .3))) * (.07 + .26 * old) * (.3 + ru)
    # sun: brow, cheekbones, nose, back of the neck; less under the chin and on the lids
    N = A.N; mel += .20 * spec.get('tan', .4) * (sm(-.2, .7, N[:, 1]) + sm(.3, 1, N[:, 2]) * .4 - .3) - .22 * sm(6.35, 6.05, P[:, 1]) * sm(.2, -.6, N[:, 1]) + .13 * n1 + .11 * n2 + .08 * n3
    sock = g(Pw, (.30, 7.19, 1.33), (.17, .07, .3)); mel += sock * (.06 + .06 * male + .20 * old + .1 * rng.random()); hb += sock * .12; mel += .16 * g(Pw, (.18, 7.36, 1.36), (.09, .09, .3))
    fr = cells(P, 14, seed=seed + 21); mel += (fr[:, 2] > 1 - .35 * spec.get('freckles', .3) - .25 * old) * np.exp(-(fr[:, 0] / (.10 + .22 * fr[:, 2] ** 8 * old)) ** 2) * (.25 + .35 * old) * sm(6.3, 7.0, P[:, 1])
    # creases: position, depth in mm, width in mm, age at which they show
    h = np.zeros(len(P)); dk = np.zeros(len(P)); ex = spec.get('lines', 1.); jj = lambda a: a * (1 + .25 * rng.normal())
    def crease(xy, deep, wide, start, both=True, soft=1.):
        k = np.clip((age - start) / 30, 0, 1.15) * ex; 
        if k <= .02: return
        for e in ((1, -1) if both else (1,)):
            if rng.random() < .06: continue
            q = np.asarray(xy, float) * [e, 1]; L_ = np.abs(q[-1] - q[0]).max(); q = q + rng.normal(0, .010, q.shape); pt, t = on(q, max(30, int(L_ * 160)), .005, rng)
            if len(pt) < 4: continue
            d, i = cKDTree(pt).query(A.P, distance_upper_bound=wide * .06); m = np.isfinite(d); d = d[m] * 100; ta = np.sin(np.pi * np.clip(t[np.minimum(i[m], len(t) - 1)] * .92 + .04, 0, 1)) ** .6; w = wide * (.75 + .3 * n2[m]); a = jj(deep) * k * ta; h[m] -= (a * np.exp(-(d / w) ** 2 * 2.5) - a * .35 * np.exp(-((d - 1.5 * w) / w) ** 2)) * 1e-3; dk[m] += a / max(deep, .1) * k * np.exp(-(d / (w * .7)) ** 2) * soft * .36
    for i, y in enumerate((7.60, 7.69, 7.79, 7.90)): crease([(-.42 + .04 * i, y - .035), (-.2, y + .012), (0, y - .012), (.2, y + .012), (.42 - .03 * i, y - .035)], .42, 1.25, 33 + 3 * i, False)
    crease([(.075, 7.36), (.065, 7.44), (.085, 7.53)], .45, 1.0, 33); crease([(.05, 7.24), (0, 7.255), (-.05, 7.24)], .4, 1., 42, False)
    for i, (y0, y1, x1) in enumerate(((7.30, 7.40, .66), (7.27, 7.31, .68), (7.25, 7.23, .67), (7.225, 7.15, .64), (7.20, 7.08, .60))): crease([(.475, y0), (.55, (y0 + y1) / 2), (x1, y1)], .34, .8, 32 + 3 * (i % 3))
    for i in range(3): crease([(.20, 7.185 - .035 * i), (.32, 7.15 - .038 * i), (.45, 7.185 - .02 * i)], .3, .8, 30 + 7 * i)
    crease([(.165, 6.90), (.235, 6.78), (.305, 6.66), (.33, 6.55)], .75, 2.0, 22, soft=.8); crease([(.27, 6.58), (.30, 6.50), (.31, 6.40)], .5, 1.6, 38); crease([(.42, 7.02), (.52, 6.85), (.50, 6.65)], .35, 1.8, 48); crease([(.14, 6.45), (0, 6.475), (-.14, 6.45)], .4, 1.8, 26, False)
    for x in np.linspace(.03, .2, 6): crease([(x, 6.70), (x * 1.06, 6.76)], .2, .55, 48); crease([(x, 6.545), (x * 1.04, 6.50)], .14, .55, 54)
    ring = lambda y, t: np.exp(-((P[:, 1] + .22 * np.abs(P[:, 2] - .9) * 0 - y - .03 * n1 - .12 * X) / t) ** 2) * sm(.2, .7, N[:, 2])
    for y in (5.95, 5.72): h -= ring(y, .012) * (.25 + .5 * old) * 1e-3; dk += ring(y, .010) * .10 * (.4 + old)
    # folds of the lid, wings of the nose
    # pores and the fine net of the skin
    cp = cells(P, 58, seed=seed + 31); pore = np.exp(-(cp[:, 0] / .30) ** 2) * sm(.1, .5, cp[:, 2]); pz = g(Pw, (.2, 6.95, 1.5), (.25, .25, .5)) + g(Pw, (0, 7.65, 1.5), (.4, .25, .4)) * .5 + .25; h -= pore * pz * (.150 + .07 * male) * 1e-3; ne = cells(P * [1, 1.35, 1] + np.stack([n3, n3, n2], 1) * .004, 130, seed=seed + 33); h += (sm(0, .35, ne[:, 1] - ne[:, 0]) - .5) * .030e-3 * (1 + old) * (1 - lip); h += noise(P, 150, 2, seed=seed + 40) * .010e-3 + n3 * .05e-3 * (1 + 2 * old) + noise(P, 7, 2, seed=seed + 41) * .10e-3 * (1 + 1.5 * old)
    dk += pore * pz * .17
    # lips: upright folds, darker upper lip
    lw = noise(P * [1, .12, .3], 26, 2, seed=seed + 50); h += lip * lw * .09e-3; hb += lip * (.44 if male < .5 else .34) * (1 + .12 * lw); mel += lip * ((.16 if male < .5 else .26) + .10 * sm(6.60, 6.66, P[:, 1])); 
    edge = np.exp(-((P[:, 1] - 6.622) / .010) ** 2) * sm(.27, .22, X) * (P[:, 2] > 1.3); dk += edge * .5
    c = c * np.exp(-mel[:, None] * np.array([.75, 1.15, 1.65])) * np.exp(-np.clip(hb, -.3, 2)[:, None] * np.array([.10, .62, .56])); c *= np.exp(-dk[:, None] * np.array([.7, 1., 1.1]))
    # weather and work: burnt nose, cheekbones, ears and brow with a pale line under the hat, skin coming off; pock marks; scars; veins at the temple; dry lips
    bn = spec.get('burn', .0); z = np.clip(1.1 * g(Pw, (0, 6.97, 1.65), (.17, .24, .4)) + .8 * g(Pw, (.44, 7.02, 1.2), (.24, .15, .5)) + .8 * ear + .45 * g(Pw, (0, 7.62, 1.5), (.55, .16, .5)) * sm(7.86, 7.70, P[:, 1] + .05 * n2) + .4 * g(Pw, (0, 5.95, 1.), (.5, .3, .6)), 0, 1.3) * (.75 + .5 * n2 + .25 * n3) * bn; c *= np.exp(-np.clip(z, 0, 1.5)[:, None] * np.array([.10, .50, .58])); pe = sm(.35, .6, noise(P, 11, 3, seed=seed + 91) + .25 * n3) * np.clip(z - .55, 0, 1); c = c * (1 - .34 * pe[:, None]) + .34 * pe[:, None] * np.array([.52, .36, .28]); h += pe * .05e-3
    bl = noise(P, 2.7, 3, seed=seed + 92); c *= 1 + .11 * bl[:, None] * np.array([.5, 1.1, 1.3]) + .05 * n3[:, None]
    if spec.get('pock', 0) > 0: pk = cells(P, 7.5, seed=seed + 93); m = (pk[:, 2] < .5 * spec['pock']) * sm(.34, .10, pk[:, 0] / (.5 + pk[:, 2])) * sm(6.3, 6.6, P[:, 1]) * (1 - lip) * (1 - lid) * sm(-.2, .3, P[:, 2]); h -= m * .42e-3; c *= 1 - m[:, None] * np.array([.10, .20, .22])
    for _ in range(int(spec.get('scar', 0))):
        x0, y0 = rng.uniform(-.55, .55), rng.choice([rng.uniform(6.35, 6.95), rng.uniform(7.45, 7.75)]); an, l = rng.uniform(0, 3.14), rng.uniform(.09, .26); t = np.linspace(-1, 1, 7); pt, tt = on(np.c_[x0 + np.cos(an) * l * t + rng.normal(0, .010, 7), y0 + np.sin(an) * l * t], 40, .004, rng)
        if len(pt) > 4: d, i = cKDTree(pt).query(P, distance_upper_bound=.05); m = np.where(np.isfinite(d), np.exp(-(np.where(np.isfinite(d), d, 9) / .012) ** 2), 0); c = c * (1 - .55 * m[:, None]) + .55 * m[:, None] * np.array([.56, .36, .30]); h += m * .22e-3
    tv = cells(P * [.9, .5, .9] + np.stack([n2, n1, n2], 1) * .08, 3.4, seed=seed + 95); tv = np.exp(-((tv[:, 1] - tv[:, 0]) / .04) ** 2) * g(Pw, (.66, 7.55, .85), (.16, .28, .4)) * (.35 + .6 * old); c *= 1 - tv[:, None] * np.array([.17, .09, .03]); h += tv * .14e-3
    ck = np.exp(-(noise(P * [1, .10, .3], 34, 2, seed=seed + 96) / .07) ** 2) * lip * sm(-.3, .5, n2 + .4 * bn); h -= ck * .13e-3; c *= 1 - .20 * ck[:, None]; fl = lip * sm(.25, .55, noise(P, 17, 2, seed=seed + 97)) * (.25 + .4 * bn); c = c * (1 - .30 * fl[:, None]) + .30 * fl[:, None] * np.array([.50, .34, .28])
    # moles
    for _ in range(rng.integers(1, 4 + int(3 * old))): i = rng.integers(len(P)); r = rng.uniform(.006, .016); d = np.linalg.norm(P - P[i], axis=1); m = sm(r, r * .55, d) if False else 1 - sm(r * .55, r, d); c *= 1 - m[:, None] * np.array([.55, .66, .72]) * rng.uniform(.4, .9); h += m * .15e-3 * rng.random()
    # shaved beard: bluish shade, then the stubs themselves
    st = spec.get('stubble', 0) * male; bz = np.maximum((1 - sm(6.78, 6.95, P[:, 1] - (X - .3) * .62)) * sm(5.95, 6.15, P[:, 1] + .25 * (P[:, 2] - 1)) * sm(-.35, .1, P[:, 2] - .25) , 0) * (1 - sm(.6, 1., lip)) * (1 - np.exp(-((X - .0) / .05) ** 2 - ((P[:, 1] - 6.76) / .06) ** 2) * .6) * (1 - .75 * g(Pw, (.36, 6.72, 1.3), (.08, .10, .4))); bz *= np.clip(.85 + .35 * n1 + .25 * n2, 0, 1); hc = np.array(spec.get('hair', (.05, .03, .02)), float)
    if male > .5:
        c = c * (1 - bz[:, None] * (.18 + .38 * st)) + bz[:, None] * (.18 + .38 * st) * np.array([.17, .135, .125]); s = bz * rng.random(len(P)); cs = cells(P * [1, .42, .8], 78, seed=seed + 61); stub = (1 - sm(.10, .24, cs[:, 0])) * (cs[:, 2] < bz * 1.25); c = c * (1 - stub[:, None] * (.18 + .6 * st)) + stub[:, None] * (.18 + .6 * st) * hc; h += stub * st * .08e-3
    # brows, hair by hair
    bw = spec.get('brow', 1.); alpha = np.zeros(len(P))
    for e in (1, -1):
        for _ in range(int(1050 * bw * (1 + .1 * rng.normal()))):
            t = rng.beta(1.15, 1.35); x = .085 + .50 * t + rng.normal(0, .006); yc = 7.405 + .105 * np.sin(np.pi * min(1, t * .78 + .05)) - .05 * t ** 3 + (.010 if e > 0 else 0) * spec.get('odd', 1); w = (.026 + .008 * male) * (1 - .72 * t) * (.35 + min(1, t * 7) * .65); y = yc + rng.normal(0, .55) * w; a = np.radians(68 - 62 * min(1, t * 1.7) + rng.normal(0, 13)); l = rng.uniform(.05, .10) * (1 - .3 * t); k = np.linspace(0, 1, 36 * RES); q = np.stack([e * (x + l * k * np.cos(a)), y + l * k * np.sin(a) * (1 - .55 * k)], 1); z = front()(q); q = np.c_[q, z][np.isfinite(z)]
            if len(q): d, i = A.tree.query(q, k=6 * RES * RES, distance_upper_bound=.012); m = np.isfinite(d); alpha[i[m]] = np.maximum(alpha[i[m]], np.exp(-(d[m] / .0044) ** 2) * .95)
    c = c * (1 - .28 * gaussian_filter(A.img(alpha), 7 * RES)[A.m][:, None] * [.9, 1, 1]); c = c * (1 - alpha[:, None]) + alpha[:, None] * (hc * .42 + .003); h += alpha * .12e-3
    # lash line and wet rim
    # scalp under the hair takes some of its colour
    fol = cells(P, 46, seed=seed + 77); sc = sm(7.82, 8.06, P[:, 1] + .30 * (X - .3) + .1 * n1 + .05 * n2 + .05 * n3 + .8 * sm(.4, -.3, P[:, 2] - .3)) * (1 - ear) * sm(6.9, 7.3, P[:, 1] + .4 * sm(.2, -.6, P[:, 2])); sc = sc * (1 - (1 - sc) * sm(.10, .34, fol[:, 0]) * .50); c = c * (1 - .86 * sc[:, None]) + .86 * sc[:, None] * (hc * .5 + .004)
    di = spec.get('dirt', 0); dn = sm(-.1, .8, noise(P, 2.2, 4, seed=seed + 70)); c *= 1 - di * (.10 + .35 * dn)[:, None] * np.array([.6, .75, .85]); c *= 1 + .05 * noise(P, 60, 2, seed=seed + 71)[:, None]
    ro = .55 + .04 * (1 - male) - .06 * g(Pw, (0, 7.65, 1.5), (.4, .22, .4)) - .12 * g(Pw, (0, 6.98, 1.65), (.12, .3, .4)) - .04 * g(Pw, (.4, 7.0, 1.2), (.2, .15, .4)) - .12 * lip - .06 * lid + .06 * n2 + .05 * pore + .12 * alpha + .08 * di + .05 * old + .12 * sc
    n = A.tonormal(h.astype(np.float32)); return A.img(np.clip(c, .004, .95).astype(np.float32)), np.dstack([A.img(n[:, 0].astype(np.float32)) * .5 + .5, A.img(n[:, 1].astype(np.float32)) * .5 + .5, A.img(np.clip(ro, .2, .95).astype(np.float32))])
def hand_maps(spec, seed):
    A = hands(); P = A.P; B = base(); S = skeleton(B['V']); H = S[0]; rng = np.random.default_rng(seed); age = spec['age']; old = np.clip((age - 28) / 42, 0, 1.2); wk = spec.get('work', .5); n1, n2, n3 = noise(P, 1.6, 3, seed=seed), noise(P, 6, 3, seed=seed + 5), noise(P, 22, 3, seed=seed + 9); W = weights(); bk = np.zeros(len(P)); kn = np.zeros(len(P)); tip = np.zeros(len(P)); nail = np.zeros(len(P)); h = np.zeros(len(P)); dk = np.zeros(len(P)); ten = np.zeros(len(P))
    for s in 'LR':
        a, b, c_ = H['hand' + s], H['index1' + s], H['pinky1' + s]; pn = np.cross(b - a, c_ - a) * (-1 if s == 'L' else 1); pn /= np.linalg.norm(pn); m = np.sign(P[:, 0]) == (1 if s == 'L' else -1); up = -(A.N @ pn); bk = np.where(m, sm(-.1, .6, up), bk)
        for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            for k, r in (('1', .16), ('2', .10), ('3', .08)):
                J = H[f + k + s] if k != '9' else 0; d = np.linalg.norm(P - J, axis=1); kn = np.maximum(kn, m * np.exp(-(d / r) ** 2)); ax = S[1][f + k + s] - H[f + k + s]; ax /= np.linalg.norm(ax); u = (P - J) @ ax
                for o in (-.022, 0, .022): h -= m * (d < .16) * np.exp(-((u - o - .006 * n2) / .0065) ** 2) * (.22 if k != '1' else .08) * 1e-3 * (1 + old)
                dk += m * (d < .15) * np.exp(-((u) / .012) ** 2) * .18 * (k != '1')
            T_ = S[1][f + '3' + s]; tip = np.maximum(tip, m * np.exp(-(np.linalg.norm(P - T_, axis=1) / .13) ** 2))
            if f != 'thumb': J = H[f + '1' + s]; ax = J - H['hand' + s]; L_ = np.linalg.norm(ax); ax /= L_; u = (P - H['hand' + s]) @ ax; r = np.linalg.norm(P - H['hand' + s] - u[:, None] * ax - pn * ((P - H['hand' + s]) @ pn)[:, None], axis=1); ten = np.maximum(ten, m * np.exp(-(r / .045) ** 2) * sm(.1, .4, u) * (1 - sm(L_ * .95, L_ * 1.05, u)))
    nl = A.mask('fingernails'); nm = np.array(Image.open(MH + 'textures/mpfb_fingernails.jpg').convert('L')); nail = sm(.3, .7, nl)
    c = np.tile(tone({**spec, 'tan': spec.get('tan', .4) * (1.05 if wk > .3 else .6)}), (len(P), 1)); hb = (.42 * kn + .45 * tip) * (.6 + .5 * spec.get('ruddy', .5)) + .18 * (1 - bk) + .15 * n2 + .12 * n1; mel = .12 * bk * spec.get('tan', .4) * 2 + .08 * n1 + .06 * n2 - .12 * (1 - bk)
    q = P + np.stack([n1, n2, n1], 1) * .05; q = q + np.stack([noise(P, 2.6, 2, seed=seed + k) for k in (81, 82, 83)], 1) * .16; ve = cells(q * [.8, .35, .8], 2.6, seed=seed + 3); vn = np.exp(-((ve[:, 1] - ve[:, 0]) / .055) ** 2) * bk * (1 - kn) * sm(-.25, .35, noise(P, 1.9, 2, seed=seed + 84)); h += vn * (.25 + .5 * old + .2 * wk) * 1e-3 + ten * bk * (.35 + .5 * old) * 1e-3; 
    ne = cells(P + np.stack([n3, n3, n3], 1) * .004, 120, seed=seed + 33); h += (sm(0, .4, ne[:, 1] - ne[:, 0]) - .5) * .035e-3 * (1 + old) * (1 - nail) + n3 * .05e-3 * (1 + old); pl = cells(P * [1, 1, 1] + np.stack([n2, n1, n2], 1) * .1, 2.6, seed=seed + 35); cr = np.exp(-((pl[:, 1] - pl[:, 0]) / .03) ** 2) * (1 - bk); h -= cr * .3e-3; dk += cr * .22
    fr = cells(P, 6, seed=seed + 21); mel += bk * (fr[:, 2] > 1 - .5 * old) * np.exp(-(fr[:, 0] / .2) ** 2) * .45
    c = c * np.exp(-mel[:, None] * np.array([.75, 1.15, 1.65])) * np.exp(-np.clip(hb, -.3, 2)[:, None] * np.array([.10, .62, .56])) * np.exp(-dk[:, None]); c = c * (1 - vn[:, None] * .10 * np.array([1.1, .7, .45]))
    di = spec.get('dirt', 0) * .6 + wk * .35; dn = sm(-.2, .7, noise(P, 3, 4, seed=seed + 70)); c *= 1 - np.clip(di * (.12 + .4 * dn + .5 * np.clip(dk * 3, 0, 1)), 0, .8)[:, None] * np.array([.65, .78, .86]); nc = np.array([.52, .33, .26]) * (1 - .35 * di); c = c * (1 - nail[:, None]) + nail[:, None] * nc; ri = np.clip(4 * nail * (1 - nail), 0, 1) * np.clip(.35 + 1.1 * di, 0, 1); c *= 1 - .80 * ri[:, None] * np.array([.9, .97, 1.]); c *= np.exp(-(spec.get('burn', 0) * .55 * bk * (1 - .4 * kn) * (.8 + .5 * n2) + .35 * kn)[:, None] * np.array([.12, .46, .52])); cu = cells(P, 3.1, seed=seed + 98); cu = (cu[:, 2] < .10 + .16 * wk) * np.exp(-(cu[:, 0] / .10) ** 2); c = c * (1 - .6 * cu[:, None]) + .6 * cu[:, None] * np.array([.22, .055, .035]); ro = .52 + .06 * n2 - .2 * nail + .1 * di
    if spec.get('stain'): a = np.clip(.50 + .38 * n1 + .22 * dn + 1.2 * dk - .25 * kn - .2 * tip, .12, .88)[:, None] * (1 - .25 * nail[:, None]); c = c * (1 - a) + np.asarray(spec['stain']) * (.75 + .5 * dn[:, None]) * a          # the dyer's hands: deepest in the creases, worn off at knuckles and finger tips
    n = A.tonormal(h.astype(np.float32)); return A.img(np.clip(c, .004, .95).astype(np.float32)), np.dstack([A.img(n[:, 0].astype(np.float32)) * .5 + .5, A.img(n[:, 1].astype(np.float32)) * .5 + .5, A.img(np.clip(ro, .2, .95).astype(np.float32))])
def save(img, path, srgb, q=88): a = np.clip(img, 0, 1); a = a ** (1 / 2.2) if srgb else a; Image.fromarray((a * 255 + .5).astype(np.uint8)).save(path, quality=q, method=6)
if __name__ == '__main__':
    import time, sys; T = 'work/tmp/people/'; t = time.time(); a, b = head_maps(dict(age=48, sex=1, tan=.55, ruddy=.7, stubble=.5, hair=(.05, .03, .02)), 3); print(time.time() - t); save(a, T + 'sk_a.png', True); save(b, T + 'sk_b.png', False); a, b = hand_maps(dict(age=48, sex=1, tan=.55, work=.7), 3); print(time.time() - t); save(a, T + 'ha_a.png', True); save(b, T + 'ha_b.png', False)
