"""Textures shared by all people in the Unreal set: cloth of six kinds, leather, metal, bare skin, the hair cards, a beast's coat. The same formulas as src/world/materials/people.js, but as files, at full size and without a seam at the border.
python3 unreal_tex.py <folder>"""
import sys, os, numpy as np; from PIL import Image
TILE = .256; N = 2048; GAIN = 1.6          # one picture covers .256 m of cloth; colours are stored divided by GAIN (the material's factor gives it back)
fr = lambda x: x - np.floor(x); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def vn(u, v, fx, fy, seed, warp=None):
    """value noise that closes at the border: fx, fy whole numbers of cells on the tile"""
    r = np.random.default_rng(seed); fx, fy = max(int(round(fx)), 1), max(int(round(fy)), 1); G = r.random((fy, fx)).astype(np.float32); x, y = u * fx, v * fy
    if warp is not None: x = x + warp[0]; y = y + warp[1]
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); a, b = x - i, y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); g = lambda p, q: G[q % fy, p % fx]; return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def fbm(u, v, f, seed): f = f * TILE; return .5 * vn(u, v, f, f, seed) + .27 * vn(u, v, f * 2.07, f * 2.07, seed + 1) + .15 * vn(u, v, f * 4.3, f * 4.3, seed + 2) + .08 * vn(u, v, f * 8.9, f * 8.9, seed + 3)
def normal(h, px): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px); n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
enc = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
def save(p, a, srgb=False, mode=None): a = np.clip(a, 0, 1); a = enc(a) if srgb else a; Image.fromarray((a * 255 + .5).astype(np.uint8), mode).save(p, **(dict(quality=95, subsampling=0) if p[-3:] == 'jpg' else {}))
def grid(w, h): y, x = np.meshgrid((np.arange(h) + .5) / h, (np.arange(w) + .5) / w, indexing='ij'); return x.astype(np.float32), y.astype(np.float32)
def cloth(out, name, fab, thread, seed):
    u, y = grid(N, N); v = 1 - y; th = round(thread * TILE / 4) * 4; mid = fbm(u, v, 17, seed); fine = fbm(u, v, 95, seed + 10); fuzz = fbm(u, v, 260, seed + 20); h = np.zeros_like(u); wv = np.full_like(u, .5)
    if fab != 4:
        q = (u * th + (vn(u, v, 60 * TILE, 60 * TILE, seed + 30) - .5) * 3, v * th + (vn(u, v, 60 * TILE, 60 * TILE, seed + 31) - .5) * 3); i = [np.floor(a) for a in q]; f = [a - b - .5 for a, b in zip(q, i)]; s_ = np.mod(i[0] + i[1], 2) if fab in (2, 3) else (np.mod(i[0] + i[1], 4) < 1.5).astype(np.float32); y1, y2 = 1 - 3.2 * f[1] ** 2, 1 - 3.2 * f[0] ** 2; r = np.random.default_rng(seed + 40); t1, t2 = r.random(int(th)), r.random(int(th)); wv = np.clip((y1 * .8 * (1 - s_) + y2 * s_) * (.75 + .5 * np.where(s_ > .5, t2[i[0].astype(int) % int(th)], t1[i[1].astype(int) % int(th)])), 0, 1)
        if fab == 5: wv = np.clip(1 - 3.2 * f[0] ** 2, 0, 1) * (.72 + .28 * np.abs(np.sin(np.pi * (q[1] + np.abs(f[0]))))) * (.8 + .4 * t2[i[0].astype(int) % int(th)])          # stocking cloth: ribs of the web
    slub = vn(u, v, 14 * TILE, 610 * TILE, seed + 50) * .5 + vn(u, v, 730 * TILE, 14 * TILE, seed + 51) * .5
    m = 1 + (slub - .5) * (.20 if fab in (2, 3) else .10) * vn(u, v, 7 * TILE, 7 * TILE, seed + 52) + (wv - .5) * .35 * (fab != 4); nap = {0: .6, 1: 1., 5: .5, 3: .3}.get(fab, 0.)
    if fab != 4: m *= 1 + (fine - .5) * .24 + (fuzz - .5) * .30
    else: m *= .8 + .4 * fine
    if nap: st = vn(u, v, 1500 * TILE, 260 * TILE, seed + 60, (fuzz * 22, fine * 9)); m *= 1 + (st - .5) * .30 * nap; h += (st - .5) * .00010 * nap; wv = wv * (1 - .55 * nap) + .5 * .55 * nap          # raised hairs hide part of the weave; on felt nearly all
    cr = {2: .0032, 4: .0012, 1: .0022, 3: .0030}.get(fab, .0027) * .5; r1 = np.abs(fbm(u, v, 13, seed + 70) - .47); r2 = np.abs(fbm(u, v, 31, seed + 71) - .47); h += cr * (1 - ss(0, .10, r1)) * .35 + cr * .6 * (mid - .5) + cr * .16 * (1 - ss(0, .12, r2)) + (fine - .5) * (.0004 if fab == 4 else .0011) * .6 + (fuzz - .5) * (0 if fab == 4 else .0004) + wv * .00022 * (fab != 4) + slub * .00012
    if fab == 4: gr = np.abs(fbm(u, v, 420, seed + 80) - .47); h -= (1 - ss(0, .06, gr)) * .00010; m *= 1 - .22 * (1 - ss(0, .05, gr)); rough = .55 + .25 * mid + .12 * (fine - .5)
    else: rough = .93 - .05 * wv
    if name == 'metal': rough = rough - .2
    save(f'{out}/fab_{name}_color.jpg', np.repeat((m / GAIN)[..., None], 3, -1), True); save(f'{out}/fab_{name}_normal.png', normal(h, TILE / N) * .5 + .5); save(f'{out}/fab_{name}_orm.jpg', np.stack([np.clip(.55 + .45 * (wv * .6 + fine * .8), 0, 1), rough, np.full_like(u, 1. if name == 'metal' else 0.)], -1)); print(name, round(float(m.mean()), 3), flush=True)
def skin(out):
    u, y = grid(N, N); v = 1 - y; a, b, e = fbm(u, v, 26, 1), fbm(u, v, 90, 5), fbm(u, v, 420, 9); m = .78 + .20 * a + .16 * b + .10 * e; c = np.stack([m, m * (1 - .10 * a), m * (1 - .14 * a)], -1); from scipy.spatial import cKDTree; P = np.random.default_rng(3).random((int((TILE / .0011) ** 2), 2)); d = cKDTree(P, boxsize=1.).query(np.c_[u.ravel() % 1, v.ravel() % 1], k=2, workers=2)[0]; net = ss(0, .35, (d[:, 1] - d[:, 0]) * TILE / .0011).reshape(N, N); h = (net - .5) * .00004 + (b - .5) * .0002
    save(f'{out}/skin_body_color.jpg', c / GAIN * (.96 + .04 * net[..., None]), True); save(f'{out}/skin_body_normal.png', normal(h, TILE / N) * .5 + .5); save(f'{out}/skin_body_orm.jpg', np.stack([np.ones_like(u), .52 + .1 * (b - .5), 0 * u], -1))
h1 = lambda n: fr(np.sin(n * 127.1 + 11.7) * 43758.5453)
def n1(x): i = np.floor(x); f = x - i; f = f * f * (3 - 2 * f); return h1(i) * (1 - f) + h1(i + 1) * f
def hair(out, n=4096):
    """eight strips side by side, root at the top edge; colour is a factor on the hair colour, alpha the strands"""
    x, y = [a.astype(float) for a in grid(n, n // 2)]; X = x * 8; card = np.floor(X); q = X - card; s = card * 17 + 3; wv = (n1(y * 3 + s) - .5) * .10; c = (q + wv) * 29 + s; a = n1(c * 1.7) * .6 + n1(c * 4.3 + 7) * .4; fi = n1(c * 9.1 + 3); ln = .58 + .44 * h1(np.floor(c * 1.4) + 5); ed = ss(0, .22, q) * (1 - ss(.78, 1, q)); body = ss(.30, .52, a + .42 * ed - .58 * y ** 3 - .06) * (.55 + .45 * ss(.25, .5, fi)); al = np.clip(body * (1 - ss(0, .26, y - ln + .26)) * ss(0, .12, y + .06 * a - .17 * h1(np.floor(c * 1.4) + 9)) * ss(0, .10, ed + .02), 0, 1)
    m = (.72 + .5 * n1(x * 232)) * (.5 + .5 * ss(.02, .42, y)) * (.82 + .36 * fi); save(f'{out}/hair_cards_color.png', np.dstack([enc(np.repeat((m / GAIN)[..., None], 3, -1).clip(0, 1)), al]), False, 'RGBA'); tl = (n1(c * 2.1 + 31) - .5) * 1.1; nn = np.stack([tl, 0 * tl, np.ones_like(tl)], -1); save(f'{out}/hair_cards_normal.png', nn / np.linalg.norm(nn, axis=-1, keepdims=True) * .5 + .5)
    x, y = grid(2048, 512); al = ss(.45, .8, n1(x.astype(float) * 150) - y * .45 + .1); save(f'{out}/lash_color.png', np.dstack([np.full((512, 2048, 3), .5), al]), False, 'RGBA')
def coat(out):
    """short hair of a beast: lies along v (downwards in the picture), .256 m"""
    u, y = grid(N, N); v = 1 - y; b = fbm(u, v, 30, 7); w = lambda k: ((b - .5) * k, 0 * b); a1 = vn(u, v, 820 * TILE, 75 * TILE, 1, w(14)); a2 = vn(u, v, 1700 * TILE, 130 * TILE, 2, w(29)); cl = vn(u, v, 190 * TILE, 26 * TILE, 3, w(4)); hh = a1 * .6 + a2 * .4; m = (.62 + .38 * hh + .26 * cl) * (.85 + .3 * b); save(f'{out}/coat_color.jpg', np.repeat((m / GAIN)[..., None], 3, -1), True); save(f'{out}/coat_normal.png', normal(hh * .00022 + cl * .0006, TILE / N) * .5 + .5); save(f'{out}/coat_orm.jpg', np.stack([.6 + .4 * hh, .55 + .15 * (1 - hh), 0 * u], -1))
if __name__ == '__main__':
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    for n, f, t, s in (('wool', 0, 1000, 1), ('felt', 1, 1000, 100), ('linen', 2, 1500, 200), ('coarse', 3, 620, 300), ('leather', 4, 1000, 400), ('knit', 5, 900, 500), ('metal', 4, 1000, 600)): cloth(o, n, f, t, s)
    skin(o); hair(o); coat(o)
