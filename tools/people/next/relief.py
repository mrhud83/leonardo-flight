"""Cloth one can feel: relief in three sizes, in pictures every person shares.
fab_<cloth>_color.jpg, _normal.png, _orm.jpg (512 points, .256 m): thread, slubs, nap, pills, lint. Shade of the hollows is in the colour and in orm.r, orm.g is the roughness, orm.b the height.
fab_piece.webp, fab_piece_linen.webp (512 points, 1.1 m, RGBA): what a whole piece of cloth does: cockles and stretched places (red, green: normal), tone (blue), roughness (alpha).
python3 relief.py <folder of weave.py's pictures> <out>      Made of numbers and of the CC0 photographs named in weave.py."""
import sys, numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc, zoom
N = 1024; TILE = .256; PX = TILE / N; PIECE = 1.1; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); Y, X = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
def P(mm, r, px=PX, n=N): s = np.broadcast_to(mm, 2) * .001 / px * .42; a = gf(r.standard_normal((n, n)).astype('f'), s, mode='wrap'); return a / a.std()
def warp(a, dx, dy): return mc(a, [(Y + dy) % N, (X + dx) % N], order=1, mode='wrap')
def yarns(r, count, slub, hair, along):
    """one set of uneven threads -> height 0..1 across each thread, number of the thread, place across"""
    t = (X if along else Y) / N * count + .22 * (P((14, 3) if along else (3, 14), r)); i = np.floor(t).astype(int) % count; u = t - np.floor(t) - .5; w = 1 + slub * P((11, .8) if along else (.8, 11), r)[...] + r.normal(0, .10, count)[i]; h = np.sqrt(np.clip(1 - (u / (.56 * np.clip(w, .55, 1.7))) ** 2, 0, 1)) * np.clip(w, .6, 1.6); return h, i
def weave(r, n1, n2, kind='tabby', slub=.16):
    a, i = yarns(r, n1, slub, 0, True); b, j = yarns(r, n2, slub, 0, False); sx = np.cos(np.pi * (X / N * n1 + Y / N * n2 * 0)) ; f = ((i + j) % 2 == 0) if kind == 'tabby' else (((i + j) % 4) < 2); f = gf(f.astype('f'), 1.6, mode='wrap'); return np.maximum(a * (.35 + .65 * f), b * (.35 + .65 * (1 - f))), i, j
def ridged(a): return 1 - np.abs(a) / (np.abs(a).mean() * 2.2)
def fibres(r, n, l, w, curl, nap=None):
    """loose single fibres lying on the cloth, each a bent line -> 0..1"""
    o = np.zeros((N, N), 'f'); k = int(l * .001 / PX)
    for q in range(n): a = r.uniform(0, 6.28) if nap is None else nap + r.normal(0, .5); m = int(k * r.uniform(.4, 1.5)); an = a + np.cumsum(r.normal(0, curl, m)); x, y = r.uniform(0, N) + np.cumsum(np.cos(an)), r.uniform(0, N) + np.cumsum(np.sin(an)); np.maximum.at(o, (y.astype(int) % N, x.astype(int) % N), r.uniform(.4, 1))
    return gf(o, w, mode='wrap') * (1 + 2 * w)
def pills(r, n, lo, hi):
    o = np.zeros((N, N), 'f')
    for q in range(n): R = r.uniform(lo, hi) * .001 / PX; m = int(R * 2) + 1; cx, cy = r.integers(0, N, 2); g = np.arange(-m, m + 1); dx, dy = np.meshgrid(g, g); e = np.hypot(dx * r.uniform(.7, 1.2), dy) / R * (1 + .18 * np.sin(3 * np.arctan2(dy, dx) + q)); h = np.sqrt(np.clip(1 - e * e, 0, 1)) * R * PX * .55; iy, ix = np.ix_((cy + g) % N, (cx + g) % N); o[iy, ix] = np.maximum(o[iy, ix], h)
    return gf(o, .8, mode='wrap') * 1000
def normal(h, px): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .001 / (2 * px); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .001 / (2 * px); n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def cloth(name, r):
    """-> height in mm, tone (mean 1), roughness"""
    lint = None
    if name == 'coarse':          # homespun: uneven yarn of 2 mm, slubs, a little felted
        w, i, j = weave(r, 124, 112, slub=.24); d = P(2.2, r); m = sm(-.2, 1.3, P(9, r)); h = .55 * w * (1 - .45 * m) + .16 * P(.9, r) * .5 + .22 * m * ridged(warp(P((2.2, 1.), r), 6 * d, 5 * P(3, r))) + .5 * pills(r, 26, .5, 1.1); tone = 1 + .10 * r.normal(0, 1, 200)[i] * .8 + .10 * r.normal(0, 1, 200)[j] * .8; rough = .9; f = fibres(r, 1500, 9, .6, .12)
    elif name == 'wool':          # fulled broadcloth: the weave is nearly gone under the nap, which lies in small tufts downwards; pills, lint
        w, i, j = weave(r, 176, 168, slub=.14); t = warp(P((3.4, 1.1), r), 3 * P(6, r), 3 * P(5, r)) + .8 * warp(P((1.8, .8), r), 3 * P(4, r), 3 * P(3, r)); t2 = warp(P((7.5, 3.4), r), 6 * P(12, r), 5 * P(10, r)); m = sm(-.6, 1.2, P(13, r)); h = .26 * w * (1 - .6 * m) + .060 * t + .07 * t2 + .05 * P(.7, r) + 1.0 * pills(r, 70, .5, 1.3); tone = 1 + .055 * r.normal(0, 1, 200)[i] + .055 * r.normal(0, 1, 200)[j] + .012 * t2; rough = .92; f = fibres(r, 2600, 8, .6, .16, 1.57)
    elif name == 'twill':          # slanting ribs, 2.3 mm
        k = (X / N * 96 + Y / N * 62 + .16 * P(16, r) + .05 * P(3, r)); u = (k - np.floor(k) - .5); rib = np.sqrt(np.clip(1 - (u / .52) ** 2, 0, 1)); th = np.sin(2 * np.pi * (X / N * 190 - Y / N * 150) + .9 * P(3, r)); h = .42 * rib * (1 + .16 * P((4, 2), r)) + .07 * th * rib + .05 * P(.8, r) + .6 * pills(r, 34, .5, 1.0); ii = np.floor(k).astype(int) % 158; tone = 1 + .07 * r.normal(0, 1, 158)[ii]; rough = .84; f = fibres(r, 1100, 7, .5, .14)
    elif name == 'linen':          # thin round threads of very uneven thickness, slubs
        w, i, j = weave(r, 208, 196, slub=.27); sl = gf((r.random((N, N)) > .99995).astype('f'), (1.6, 16), mode='wrap') + gf((r.random((N, N)) > .99995).astype('f'), (16, 1.6), mode='wrap'); sl = np.clip(sl / sl.max() * 2.2, 0, 1); h = .24 * w + .24 * sl + .03 * P(.6, r); tone = 1 + .05 * r.normal(0, 1, 220)[i] + .05 * r.normal(0, 1, 220)[j] + .10 * sl; rough = .72; f = fibres(r, 200, 5, .5, .1)
    elif name == 'felt':          # matted: no threads, a skin of crossed fibres, lumps, bald spots
        a = ridged(warp(P((1.6, .7), r), 11 * P(4, r), 11 * P(4, r))); b = ridged(warp(P((.8, 2.0), r), 9 * P(5, r), 9 * P(3, r))); h = .16 * np.maximum(a, b) + .10 * P(1.3, r) + .05 * P(.6, r) + .13 * P(6, r) + .12 * P(15, r) + .6 * pills(r, 30, .5, 1.4); tone = 1 + .05 * P(8, r); rough = .95; f = fibres(r, 3600, 10, .6, .2)
    elif name == 'knit':          # stocking stitch: columns of small v
        c = 84; x = X / N * c + .10 * P(9, r); i = np.floor(x).astype(int) % c; u = x - np.floor(x) - .5; v = Y / N * 104 + np.abs(u) * 1.25 + .12 * P(6, r); q = v - np.floor(v) - .5; h = .55 * np.sqrt(np.clip(1 - (q / .5) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((np.abs(u) - .25) / .27) ** 2, 0, 1)) + .07 * P(1.2, r) + .5 * pills(r, 50, .5, 1.1); tone = 1 + .05 * r.normal(0, 1, 104)[np.floor(v).astype(int) % 104]; rough = .9; f = fibres(r, 1400, 6, .6, .15)
    else:          # leather: grain of small cells, cracks where it bends, scuffs
        from scipy.spatial import cKDTree; p = r.random((9500, 2)); t = cKDTree(p, boxsize=1.); g = np.stack([(X + 3 * P(2, r)) / N % 1, (Y + 3 * P(2, r)) / N % 1], -1).reshape(-1, 2); d = t.query(g, k=2, workers=2)[0]; cell = sm(0, .004, (d[:, 1] - d[:, 0]).reshape(N, N)); z = warp(P((2.5, 16), r), 10 * P(8, r), 16 * P(11, r)); cr = sm(.10, .0, np.abs(z)) * sm(.2, 1.3, P(22, r)); sc = np.clip(warp(P((.7, 15), r), 10 * P(20, r), 0), 1.6, 3) - 1.6; sc = sc * sm(.1, 1.1, P(24, r)); h = .11 * cell - .30 * cr + .10 * P(9, r) - .05 * sc; tone = 1 + .22 * sc - .35 * cr + .07 * P(14, r); rough = .50; f = np.zeros((N, N), 'f'); rough = .50 + .26 * np.clip(sc, 0, 1) + .2 * cr
    return h + .10 * f * (name != 'leather'), tone, rough, f
DEEP = dict(coarse=.52, wool=.46, twill=.44, linen=.30, felt=.38, knit=.55, leather=.34)
def make(src, out):
    half = lambda a: a.reshape(512, 2, 512, 2, *a.shape[2:]).mean((1, 3))
    for q, name in enumerate(DEEP):
        r = np.random.default_rng(40 + q); h, tone, rough, f = cloth(name, r); h = h - h.mean(); near, wide = gf(h, .5 * .001 / PX, mode='wrap'), gf(h, 2.6 * .001 / PX, mode='wrap'); c1 = near - wide; c1 /= c1.std(); c2 = wide - gf(h, 11 * .001 / PX, mode='wrap'); c2 /= c2.std(); hollow = np.clip(1 + DEEP[name] * (.50 * np.tanh(c1 * .8) + .13 * np.tanh(c2 * .8)), .35, 1.6)
        from_ = {'twill': 'wool'}.get(name, name); ph = np.asarray(Image.open(f'{src}/fab_{from_}_color.jpg').convert('RGB').resize((N, N), 3), 'f') / 255; lin = ph ** 2.2; lin /= lin.mean((0, 1)); g = lin.mean(-1, keepdims=True); hue = lin / g; hue = 1 + (hue - 1) * (.8 if name != 'leather' else .35); c = (1 + (g - 1) * .5) * hue * (tone * hollow)[..., None]
        if name != 'leather': c = c * (1 + .30 * (f * r.uniform(.6, 1.2) * np.where(P(20, r) > 0, 1, -.6)))[..., None]
        c = c / c.mean((0, 1)) / 1.6; col = half(np.clip(c, 0, 1).astype('f')); n = half(normal(h, PX)); n /= np.linalg.norm(n, axis=-1, keepdims=True); ao = half(np.clip(hollow, 0, 1.25) / 1.25); ro = half(np.clip(rough + .06 * np.tanh(-c1) - .05 * np.tanh(c2), 0, 1) * np.ones((N, N))); hh = half(np.clip(.5 + .22 * (c1 * .6 + c2 * .6), 0, 1)); b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(b(col ** (1 / 2.2))).save(f'{out}/fab_{name}_color.jpg', quality=90, subsampling=0); Image.fromarray(b(n * .5 + .5)).save(f'{out}/fab_{name}_normal.png'); Image.fromarray(b(np.dstack([ao, ro, hh]))).save(f'{out}/fab_{name}_orm.jpg', quality=90); print(name, 'tone spread', np.round(col.mean(-1).std() / col.mean(), 3), 'slope', np.round(np.degrees(np.arccos(n[..., 2])).mean(), 1), flush=True)
    px = PIECE / 1024
    for q, name in enumerate(('fab_piece', 'fab_piece_linen')):
        r = np.random.default_rng(70 + q); p = lambda mm: P(mm, r, px)
        if q == 0: h = 1.5 * p(70) + .75 * p((34, 22)) + .42 * p(14) + .22 * p(6); tone = .22 * p((9, 6)) + .34 * p((30, 15)) + .50 * p(70) + .55 * p((130, 2.6)) + .42 * p((2.6, 100)) + .35 * p(3); ro = p(30)
        else:          # crumples: flat facets that meet in sharp bends, and the small crush between
            from scipy.spatial import cKDTree; h = 0
            for m, k in ((90, 2.6), (420, 1.1), (1500, .45)): c = r.random((m, 2)); s = r.normal(0, 1, (m, 2)); o = r.normal(0, .3, m); g = np.stack([(X / N + .02 * p(60) / 1.), (Y / N + .02 * p(60))], -1).reshape(-1, 2) % 1; d, i = cKDTree(c, boxsize=1.).query(g, k=4, workers=2); e = (g[:, None] - c[i] + .5) % 1 - .5; z = (e * s[i]).sum(-1) * np.sqrt(m) + o[i]; w = np.exp(-((d / d[:, :1]) ** 2 - 1) * 5); h = h + k * ((z * w).sum(1) / w.sum(1)).reshape(N, N)
            h = gf(h, 1.0, mode='wrap') + .6 * p(60); a = h - gf(h, 7, mode='wrap'); a /= a.std(); tone = .8 * np.tanh(a) + .35 * p((40, 20)) + .3 * p(9) + .25 * p((150, 3)); ro = p(20)
        n = half(normal(h, px)); tone = half(tone / tone.std()); b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([b(n[..., 0] * 1.4 + .5), b(n[..., 1] * 1.4 + .5), b(.5 + .16 * tone), b(.5 + .16 * half(ro))]), 'RGBA').save(f'{out}/{name}.webp', quality=90, exact=True); print(name, 'slope', np.round(np.degrees(np.arccos(n[..., 2])).mean(), 1))
if __name__ == '__main__': make(*sys.argv[1:3])
