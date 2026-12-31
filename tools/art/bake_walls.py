#!/usr/bin/env python3
"""Whole pieces of old plastered wall, 8 x 8 m, put together from scans at true size (Poly Haven, ambientCG, all CC0). Numbers only choose, tint and wear the scans.
usage: nice python3 -I tools/art/bake_walls.py SRC OUT [px=4096] [piece ...]   SRC holds src/ (Poly Haven 4k jpg) and leak/x/ (ambientCG opacity)
Each piece wraps left to right; its foot is the foot of the wall. Colour: plaster toned to one neutral lime (LIME), the shader tints it by house. Height: 1 = face of the plaster, 0 = 7 cm deep; under about 0.85 the plaster is gone.
OUT gets the tiers cine, t2048, t1024, t512; copy them over tex/city. Piece 8 is the sheet of stains, see stains()"""
import sys, os, resource
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
SRC, OUT = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 4096; only = [int(a) for a in sys.argv[4:]]; SIZE = 8.0; PX = SIZE / N; os.makedirs(OUT, exist_ok=True)
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4).astype('f4')
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.maximum(l, 1e-9) ** (1 / 2.4) - .055)
W = lambda c: c @ np.array([.25, .60, .15], 'f4')
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
REAL = dict(damaged_plaster=1.85, worn_plaster_wall=1.8, plaster_stone_wall_01=2.3, plaster_stone_wall_02=2.12, yellow_plaster=2.0, red_plaster_weathered=2.0, white_rough_plaster=1.3, rough_plasterbrick_05=1.5, old_stone_wall=2.0, broken_wall=3.0, rough_plaster_brick_02=1.5, painted_plaster_wall=2.0,
            castle_wall_varriation=2.0, rustic_stone_wall=1.52, rough_block_wall=3.0, castle_wall_slates=2.5, medieval_red_brick=2.0, castle_brick_02_red=1.5, large_sandstone_blocks_01=3.0, medieval_blocks_03=2.0)
def scan(n):
    w = max(8, round(REAL[n] / PX)); f = lambda m, mode: np.asarray(Image.open(f'{SRC}/src/{n}_{m}_4k.jpg').convert(mode).resize((w, w), Image.LANCZOS), 'f4') / 255
    c = lin(f('diff', 'RGB')); nr = f('nor_gl', 'RGB')[..., :2] * 2 - 1; nr -= nr.reshape(-1, 2).mean(0); im = Image.open(f'{SRC}/src/{n}_disp_4k.jpg'); h = np.asarray((im if im.mode == 'L' else im.convert('L')).resize((w, w), Image.LANCZOS), 'f4') / 255
    lo, hi = np.percentile(h, (1, 99)); h = np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1); r = f('rough', 'L'); o = dict(c=c, n=nr, r=r[..., None], h=h[..., None])
    if n == 'worn_plaster_wall':                                            # a concrete post stands in this scan: cut it out and melt the ends together so that it still wraps
        W1, B1 = int(w * .84), int(w * .10); k = np.linspace(0, 1, B1, dtype='f4')[None, :, None]
        for q in o: a = np.roll(o[q], -int(w * .785), 1)[:, :W1]; a[:, W1 - B1:] = a[:, W1 - B1:] * (1 - k) + np.roll(o[q], -int(w * .785) + B1, 1)[:, :B1] * k; o[q] = a[:, :W1]
    return o
def wrapblur(a, m): s = m / PX; k = max(1, int(s / 6)); b = a[::k, ::k]; b = gaussian_filter(b, s / k, mode='wrap' if a.ndim == 2 else ('wrap', 'wrap', 'nearest')); return np.asarray(Image.fromarray(np.pad(b, 1, mode='wrap')).resize(((b.shape[1] + 2) * k, (b.shape[0] + 2) * k), Image.BICUBIC))[k:k + N, k:k + N] if k > 1 else b
def noise(m, seed, wrapy=True):
    r = np.random.default_rng(seed); g = 64; f = np.fft.fftfreq(g, SIZE / g); k = np.hypot(*np.meshgrid(f, f)); s = np.fft.fft2(r.normal(size=(g, g))) * np.exp(-(k * m) ** 2 * 1.3); a = np.fft.ifft2(s).real; a = (a - a.mean()) / a.std()
    b = np.pad(a, 3, mode='wrap').astype('f4'); q = N // g; im = Image.fromarray(b).resize(((g + 6) * q, (g + 6) * q), Image.BICUBIC); return np.asarray(im)[3 * q:3 * q + N, 3 * q:3 * q + N]
def cells(seed, cell):
    """which patch of the scan lies where: borders of irregular cells, wavy at two sizes"""
    r = np.random.default_rng(seed); n = max(3, round(SIZE / cell)); pts = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + r.uniform(.08, .92, (n * n, 2))) * SIZE / n; Q = N // 4; y, x = np.meshgrid(np.arange(Q) * PX * 4, np.arange(Q) * PX * 4, indexing='ij'); wx, wy = noise(.9, seed + 1)[::4, ::4] * .10 + noise(.3, seed + 3)[::4, ::4] * .05, noise(.9, seed + 2)[::4, ::4] * .10 + noise(.3, seed + 4)[::4, ::4] * .05; x = x + wx; y = y + wy
    a = np.full((Q, Q), 9e9, 'f4'); b = a.copy(); ia = np.zeros((Q, Q), 'i4'); ib = ia.copy()
    for i, (px, py) in enumerate(pts):
        dx = np.abs(x - px); dx = np.minimum(dx, SIZE - dx); dy = np.abs(y - py); dy = np.minimum(dy, SIZE - dy); d = np.hypot(dx, dy).astype('f4'); m1 = d < a; m2 = ~m1 & (d < b); b = np.where(m1, a, np.where(m2, d, b)); ib = np.where(m1, ia, np.where(m2, i, ib)); a = np.where(m1, d, a); ia = np.where(m1, i, ia)
    up = lambda q: np.repeat(np.repeat(q, 4, 0), 4, 1); e = np.asarray(Image.fromarray((b - a).astype('f4')).resize((N, N), Image.BILINEAR)); return up(ia), up(ib), e, r.integers(0, 1 << 30, (n * n, 2)), r.random(n * n)
def lay(s, seed, cell=1.15, soft=.05, flip=True, level=False):
    """the scan laid over the whole piece in random patches that meet along their own high and low places; level: courses stay in line from patch to patch"""
    ia, ib, e, off, fl = cells(seed, cell); v, w = s['h'].shape[:2]; off[:, 1] = off[:, 1] * (not level); o = {q: np.empty((N, N, s[q].shape[2]), 'f4') for q in s}
    for y0 in range(0, N, 256):                                             # in strips: a 4K piece must fit beside other work
        R = slice(y0, min(N, y0 + 256)); Y, X = np.meshgrid(np.arange(R.start, R.stop, dtype='i4'), np.arange(N, dtype='i4'), indexing='ij')
        def take(i): x, y = (X + off[i, 0]) % w, (Y + off[i, 1]) % v; f = (fl[i] < .5) & flip; x = np.where(f, w - 1 - x, x); return y, x, f
        ya, xa, fa = take(ia[R]); yb, xb, fb = take(ib[R]); er = e[R]; ha, hb = s['h'][ya, xa, 0], s['h'][yb, xb, 0]; k = np.clip(.5 + er / (2 * soft) + (ha - hb) * .8 * (er < soft * 2), 0, 1); k = np.where(er > soft * 3, 1, k)[..., None]
        for q in s:
            A = s[q][ya, xa].astype('f4'); B = s[q][yb, xb].astype('f4')
            if q == 'n': A[..., 0] *= np.where(fa, -1, 1); B[..., 0] *= np.where(fb, -1, 1)
            o[q][R] = A * k + B * (1 - k)
    return o
def mix(A, B, k):
    for q in A: A[q] *= 1 - k; B[q] *= k; A[q] += B[q]; B[q] = None
    return A
def flakes(seed, scale):
    """outlines of lost plaster, taken from two photographs and laid larger: big sheets break along the same lines as small ones. 0 sound .. 1 gone"""
    out = np.zeros((N, N), 'f4')
    for q, (n, k) in enumerate((('worn_plaster_wall', scale), ('damaged_plaster', scale * .8))):
        w0 = REAL[n]; REAL[n] = w0 * k; s = scan(n); REAL[n] = w0; m = 1 - sound(n, s['c'], s['h'][..., 0]); 
        L = lay(dict(h=s['h'], m=gaussian_filter(m, .012 / PX, mode='wrap')[..., None]), seed + q * 31, 2.4 * scale / 2, .10); out = np.maximum(out, L['m'][..., 0] * (1 if q == 0 else .9))
    return out
def calm(c, m=.45, k=.65):
    """large stains of a scan taken down, so that a patch laid twice is not known again"""
    l = W(c); q = max(1, int(m / PX / 8)); lo = gaussian_filter(l[::q, ::q], 8, mode='wrap'); lo = np.asarray(Image.fromarray(lo).resize(l.shape[::-1], Image.BICUBIC)); return c / (1 + k * (lo / l.mean() - 1))[..., None]
LIME = np.array([.470, .415, .320], 'f4')                                     # neutral old lime with sand: estimate, tinted in the shader
def tone(c, mask, sat, con, to=LIME):
    """plaster of every scan to the same mean, its own play of light and dark kept"""
    w = mask[..., None]; mean = (c * w).sum((0, 1)) / max(w.sum(), 1); q = c / np.maximum(mean, 1e-3); g = q.mean(-1, keepdims=True); return np.clip(g + (q - g) * sat, .03, 4) ** con * to
def leak(n):
    f = f'{SRC}/leak/x/{n}/{n}_2K-JPG_'; return np.asarray(Image.open(f + 'Opacity.jpg').convert('L'), 'f4') / 255
def stamp(M, a, x, y, w, h, gain, r):
    """a photographed stain, x y = top left in m from the left and from the top of the piece, w h in m"""
    W_, H_ = max(2, int(w / PX)), max(2, int(h / PX)); b = np.asarray(Image.fromarray(a).resize((W_, H_), Image.LANCZOS)); b = b[:, ::-1] if r.random() < .5 else b; e = np.minimum(np.arange(W_), np.arange(W_)[::-1]) * PX; b = b * sst(0, min(.45, w * .35), e)[None]
    X0 = int(x / PX); Y0 = int(y / PX); y1 = min(N, Y0 + H_); ys = np.arange(max(0, Y0), y1); xs = (np.arange(W_) + X0) % N; M[np.ix_(ys, xs)] = np.maximum(M[np.ix_(ys, xs)], np.clip(b[ys - Y0] * gain, 0, 1))
# skin: scan of the sound plaster; under: what shows where it is gone; loss: how much is gone; band: how the loss gathers at the foot
P = [dict(skin='yellow_plaster', skin2='painted_plaster_wall', hurt='damaged_plaster', under='plaster_stone_wall_02', loss=.05, foot=.6, dirt=.8),
     dict(skin='red_plaster_weathered', skin2='yellow_plaster', hurt='worn_plaster_wall', under='old_stone_wall', loss=.03, foot=.5, dirt=1.0),
     dict(skin='painted_plaster_wall', skin2='rough_plasterbrick_05', hurt='plaster_stone_wall_01', under='plaster_stone_wall_02', loss=.10, foot=.8, dirt=.9),
     dict(skin='rough_plasterbrick_05', skin2='red_plaster_weathered', hurt='damaged_plaster', under='rough_plaster_brick_02', loss=.08, foot=1.0, dirt=1.0),
     dict(skin='yellow_plaster', skin2='rough_plasterbrick_05', hurt='plaster_stone_wall_01', under='old_stone_wall', loss=.20, foot=.9, dirt=.7),
     dict(skin='rough_plasterbrick_05', skin2='red_plaster_weathered', hurt='worn_plaster_wall', under='broken_wall', loss=.04, foot=.7, dirt=.9),
     dict(skin='red_plaster_weathered', skin2='painted_plaster_wall', hurt='plaster_stone_wall_01', under='broken_wall', loss=.015, foot=.3, dirt=.6),
     dict(skin='painted_plaster_wall', skin2='yellow_plaster', hurt='damaged_plaster', under='old_stone_wall', loss=.06, foot=.8, dirt=1.2)]
def sound(n, c, h):
    """1 where the photograph shows sound plaster, 0 where it shows stone, brick or an old hole"""
    l = W(c); 
    if n == 'damaged_plaster': return 1 - sst(1.55, 1.95, c[..., 0] / np.maximum(c[..., 1], 1e-3) + .0 * h)
    if n == 'worn_plaster_wall': b = l / np.median(l); return sst(.50, .74, b + (c[..., 2] / np.maximum(c[..., 0], 1e-3) - .72) * 1.2)
    if n == 'plaster_stone_wall_01': b = c[..., 2] / np.maximum(c[..., 0], 1e-3); return 1 - sst(.62, .80, b)
    if n == 'white_rough_plaster': return sst(.25, .45, l)
    return np.ones_like(l)
def piece(i):
    p = P[i]; seed = 1000 + i * 97; r = np.random.default_rng(seed); y = (N - 1 - np.arange(N)) * PX; up = y[:, None] * np.ones((1, N), 'f4')
    a = scan(p['skin']); ma = sound(p['skin'], a['c'], a['h'][..., 0]); a['c'] = tone(a['c'], ma, .55, .95); a['m'] = ma[..., None]; A = lay(a, seed + 1); del a; b = scan(p['skin2']); b['c'] = tone(b['c'], np.ones(b['c'].shape[:2]), .45, .9); b['m'] = np.ones(b['h'].shape, 'f4'); B = lay(b, seed + 2); del b
    k = sst(-.25, .55, noise(1.5, seed + 3) + .35 * noise(.35, seed + 4) + (B['h'][..., 0] - A['h'][..., 0]) * .9 - .25)[..., None]; O = mix(A, B, k); del A, B                # two skins: coats of different years
    # the photograph with old holes takes over where the wall suffers
    s = scan(p['hurt']); mh = sound(p['hurt'], s['c'], s['h'][..., 0]); pl = tone(s['c'], mh, .5, .95); s['c'] = pl * mh[..., None] + s['c'] * (1 - mh[..., None]) * np.array([1.0, .96, .90]); s['m'] = mh[..., None]; Hh = lay(s, seed + 5, 1.3); del s, pl, mh
    foot = np.exp(-up / np.clip(.8 + .4 * noise(1.1, seed + 6), .3, 2.2)); grief = noise(1.9, seed + 7) * .8 + noise(.6, seed + 8) * .35 + foot * 3.2 * p['foot']; t = np.quantile(grief, 1 - min(.9, p['loss'] * 1.9 + .05)); k = sst(t - .25, t + .25, grief + (Hh['m'][..., 0] - .5) * -.10)[..., None]; O = mix(O, Hh, k); del Hh
    # and whole sheets are off: the wall itself, seen through an outline taken from the same photographs
    u = scan(p['under']); u['c'] = u['c'] * (np.array([.235, .200, .150], 'f4') / u['c'].reshape(-1, 3).mean(0)) ** .7; u['m'] = np.zeros(u['h'].shape, 'f4'); U = lay(u, seed + 9, 1.6, .07); del u; big = np.maximum(flakes(seed + 40, 2.6), flakes(seed + 60, 1.5) * .92); g2 = grief * .55 + (big - .5) * 2.6 + noise(.10, seed + 10) * .05 + (O['h'][..., 0] - .5) * .25 + (O['m'][..., 0] < .5) * .30; t = np.quantile(g2, 1 - p['loss'] * .75); gone = sst(t - .03, t + .05, g2); rim = np.exp(-((g2 - t) / .16) ** 2) * (1 - gone)
    thick = .022; H = (O['h'][..., 0] - .5) * .004 - (1 - O['m'][..., 0]) * .018; H = H * (1 - gone) + gone * (-thick - .035 * (1 - U['h'][..., 0])); k = gone[..., None]; film = (sst(.5, 1.3, noise(.5, seed + 12) * .6 + (.6 - U['h'][..., 0]) * 1.3) * .45)[..., None]; U['c'] = U['c'] * (1 - film) + LIME * .72 * (.7 + .5 * U['h']) * film; O = mix(O, U, k); del U; O['c'] *= (1 - .16 * rim)[..., None]
    # shade in the depth of the holes and under the broken edge
    lo = wrapblur(H, .035); occ = np.clip((lo - H) / .030, 0, 1); O['c'] *= (1 - .42 * occ)[..., None]
    # stains, all from photographs
    M = np.zeros((N, N), 'f4'); one = [leak(f'Leaking01{q}') for q in ('0A', '0B', '1A', '1B')]          # single runs from old hooks; the runs of eaves and sills hang in the sheet of stains
    for _ in range(int(5 * p['dirt'])): q = one[r.integers(4)]; sx = r.integers(850, 950); stamp(M, q[90:1500, 700:1348], r.uniform(0, SIZE), r.uniform(.6, 6.0), r.uniform(.35, .8), r.uniform(.7, 2.0), r.uniform(.5, .9), r)
    F = np.zeros((N, N), 'f4'); mo = [leak(f'Leaking00{q}') for q in (7, 8, 9)]; x = 0
    while x < SIZE: w = r.uniform(1.4, 3.2); h = r.uniform(.5, 1.5); stamp(F, mo[r.integers(3)], x, SIZE - h, w * 1.15, h, r.uniform(.5, 1.0), r); x += w * .9
    rough = O['r'][..., 0]; M *= (.55 + .6 * O['h'][..., 0]); O['c'] = O['c'] * (1 - .62 * M[..., None]) + np.array([.055, .052, .040], 'f4') * (.42 * M)[..., None]
    top = .50 + .34 * noise(1.3, seed + 13) + .10 * noise(.3, seed + 14) + .9 * wrapblur(F, .02) + (O['h'][..., 0] - .5) * .25 + noise(.09, seed + 21) * .05; wet = 1 - sst(top - .06, top + .10, up) * (.55 + .45 * sst(top, top + .8, up)); salt = np.exp(-((up - top - .22) / .10) ** 2) * sst(-.2, .8, noise(.35, seed + 15)); O['c'] *= (1 - np.array([.40, .41, .46], 'f4') * wet[..., None]); O['c'] = O['c'] * (1 - .28 * salt[..., None]) + np.array([.50, .47, .40], 'f4') * (.28 * salt)[..., None]; O['c'] = O['c'] * (1 - .55 * F[..., None]) + np.array([.070, .070, .040], 'f4') * (.50 * F)[..., None]
    broad = noise(2.6, seed + 16) * .055 + noise(1.0, seed + 17) * .035; O['c'] *= np.exp(broad)[..., None] * (1 - np.array([0, .010, .022], 'f4') * noise(1.7, seed + 18)[..., None])                                # bleached and dulled areas
    splash = np.exp(-up / .22) * (.6 + .4 * O['h'][..., 0]); O['c'] = O['c'] * (1 - .45 * splash[..., None]) + np.array([.170, .135, .092], 'f4') * (.45 * splash)[..., None]
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * PX); gy = np.empty_like(H); gy[1:-1] = (H[:-2] - H[2:]) / (2 * PX); gy[0] = gy[1]; gy[-1] = gy[-2]; wave = noise(.55, seed + 19) * .0032 + noise(.23, seed + 20) * .0011; wx = (np.roll(wave, -4, 1) - np.roll(wave, 4, 1)) / (8 * PX); wy = -(np.roll(wave, -4, 0) - np.roll(wave, 4, 0)) / (8 * PX); m = O['m'][..., 0]
    nx = O['n'][..., 0] * .9 - np.clip(gx, -1.2, 1.2) - wx * m; ny = O['n'][..., 1] * .9 - np.clip(gy, -1.2, 1.2) - wy * m; l = np.sqrt(1 + nx * nx + ny * ny); nx /= l; ny /= l; rough = np.clip(.70 + .30 * rough - .10 * wet, 0, 1); hh = np.clip(1 + H / .07, 0, 1)
    put(f'wall_{i:02d}', srgb(np.clip(O['c'], 0, 1)), nx, ny, rough, hh); print(i, 'mean', O['c'].reshape(-1, 3).mean(0).round(3), 'rough', round(float(rough.mean()), 3), 'plaster', round(float(m.mean()), 3), flush=True)
def put(n, c, nx, ny, rough, h):
    """every tier in the layout of tex/city: colour, and a sheet of quarters half as wide (normal x, normal y / roughness, height)"""
    for d, w in (('cine', 4096), ('t2048', 2048), ('t1024', 1024), ('t512', 512)):
        if w > N: continue
        os.makedirs(f'{OUT}/{d}', exist_ok=True); im = Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype('u1'), 'RGB'); (im.resize((w, w), Image.LANCZOS) if w != N else im).save(f'{OUT}/{d}/{n}.webp', quality=88, method=4)
        q = [np.asarray(Image.fromarray(np.broadcast_to(x, (N, N)).astype('f4')).resize((w // 2, w // 2), Image.BOX)) for x in (nx * .5 + .5, ny * .5 + .5, rough, h)]; Image.fromarray((np.clip(np.block([[q[0], q[1]], [q[2], q[3]]]), 0, 1) * 255 + .5).astype('u1'), 'L').save(f'{OUT}/{d}/{n}_d.webp', quality=88, method=4)
STONE = np.array([.300, .238, .160], 'f4'); BRICK = np.array([.270, .155, .100], 'f4')                 # pietraforte and old brick: estimates
Q = {9: ('castle_wall_varriation', 'rustic_stone_wall', STONE, .8, .5), 10: ('rough_block_wall', 'castle_wall_varriation', STONE, 1.0, .35), 11: ('castle_wall_slates', 'plaster_stone_wall_02', STONE, 1.0, .65), 12: ('castle_brick_02_red', 'medieval_red_brick', BRICK, .75, .55), 13: ('large_sandstone_blocks_01', 'medieval_blocks_03', STONE, .7, .5)}
def masonry(i):
    """a wall of bare stone or brick: two scans, laid in campaigns of building, courses level"""
    na, nb, to, sat, share = Q[i]; seed = 3000 + i * 89; up = ((N - 1 - np.arange(N)) * PX)[:, None] * np.ones((1, N), 'f4'); one = lambda n: np.ones(n['h'].shape[:2], 'f4')
    a = scan(na); a['c'] = tone(calm(a['c']), one(a), sat, .85, to); A = lay(a, seed + 1, 1.25, .05, True, i > 11); del a; b = scan(nb); b['c'] = tone(calm(b['c']), one(b), sat, .85, to); B = lay(b, seed + 2, 1.25, .05, True, i > 11); del b
    q = noise(2.2, seed + 3) + .30 * noise(.45, seed + 4) + .10 * noise(.12, seed + 5) + (B['h'][..., 0] - A['h'][..., 0]) * .5; t = np.quantile(q, 1 - share); O = mix(A, B, sst(t - .10, t + .10, q)[..., None]); del A, B; h = O['h'][..., 0]; H = (h - 1) * .045
    lo = wrapblur(H, .05); occ = np.clip((lo - H) / .022, 0, 1); ledge = np.clip(O['n'][..., 1], 0, 1); O['c'] *= (1 - .45 * occ)[..., None]; dust = (sst(.15, .6, ledge) * .30)[..., None]; O['c'] = O['c'] * (1 - dust) + np.array([.300, .262, .200], 'f4') * dust
    q = noise(2.4, seed + 6) * .55 + noise(.7, seed + 7) * .40 + noise(.2, seed + 8) * .30 + noise(.09, seed + 13) * .22 + (.5 - h) * 1.1; soot = sst(-.6, 2.2, q); O['c'] = O['c'] * (1 - (.42 * soot)[..., None]) + np.array([.030, .027, .022], 'f4') * (.30 * soot)[..., None]
    r = np.random.default_rng(seed); F = np.zeros((N, N), 'f4'); mo = [leak(f'Leaking00{k}') for k in (7, 8, 9)]; x = 0
    while x < SIZE: w = r.uniform(1.4, 3.2); d = r.uniform(.4, 1.4); stamp(F, mo[r.integers(3)], x, SIZE - d, w * 1.15, d, r.uniform(.5, 1.0), r); x += w * .9
    wet = (1 - sst(.35, .85, up + .25 * noise(1.2, seed + 9) + .10 * noise(.3, seed + 10) + .2 * (h - .5))) * .8; O['c'] *= (1 - np.array([.36, .37, .42], 'f4') * wet[..., None]); O['c'] = O['c'] * (1 - .55 * F[..., None]) + np.array([.066, .066, .036], 'f4') * (.5 * F)[..., None]; O['c'] *= np.exp(noise(2.6, seed + 11) * .07 + noise(1.0, seed + 12) * .04)[..., None]
    n = O['n'] * 1.0; l = np.sqrt(1 + (n ** 2).sum(-1) * .3); rough = np.clip(.72 + .28 * O['r'][..., 0] - .10 * wet, 0, 1); put(f'wall_{i:02d}', srgb(np.clip(O['c'], 0, 1)), n[..., 0] / l, n[..., 1] / l, rough, .2 + .8 * h); print(i, na, 'mean', O['c'].reshape(-1, 3).mean(0).round(3), flush=True)
def stains():
    """red: runs from the eaves, some long, with clean wall between; green: close short runs under a sill; blue: algae climbing from the street. Red and green hang from the top edge"""
    r = np.random.default_rng(77); S = [np.zeros((N, N), 'f4') for _ in range(3)]; cur = [leak(f'Leaking00{q}') for q in (1, 2, 3, 4, 5)]; mo = [leak(f'Leaking00{q}') for q in (7, 8, 9)]
    for ch, (a, b, h0, h1, some) in enumerate(((.5, 2.2, .5, 4.6, .62), (.5, 1.1, .5, 1.5, 1.0))):
        x = 0
        while x < SIZE:
            w = r.uniform(a, b)
            if r.random() < some: q = cur[r.integers(5)]; k = r.uniform(0, .6); stamp(S[ch], np.clip(q[:, int(k * q.shape[1]):int((k + .4) * q.shape[1])] * (1 / max(q[:int(q.shape[0] * .3)].mean() * 2.2, .2)), 0, 1), x, -.03, w * 1.15, h0 + (h1 - h0) * r.random() ** 2.2, r.uniform(.5, 1), r)
            x += w * .85
    x = 0
    while x < SIZE: w = r.uniform(1.4, 3.0); h = r.uniform(.6, 1.9); stamp(S[2], mo[r.integers(3)], x, SIZE - h, w * 1.15, h, r.uniform(.6, 1.0), r); x += w * .9
    put('wall_stain', srgb(np.stack(S, -1)), 0 * S[0], 0 * S[0], S[0], S[1]); print('stains', [round(float(a.mean()), 3) for a in S])
for i in range(len(P)):
    if not only or i in only: piece(i)
if not only or 8 in only: stains()
for i in Q:
    if not only or i in only: masonry(i)
print("peak GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2))
