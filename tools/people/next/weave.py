"""The cloth of the people from real cloth: photographs of Poly Haven (CC0) made grey, evened out and joined with the nap and wear of worn wool. Writes the fab_* pictures of the Unreal set in the same form as unreal_tex.py (which still makes skin, hair cards, coat and metal).
python3 weave.py <folder with the photographs> <out folder>      one picture covers .256 m of cloth; colour is a grey factor stored / GAIN; normal green up; orm = openness, roughness, metal"""
import sys, numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as gf
from unreal_tex import enc, GAIN, N
Image.MAX_IMAGE_PIXELS = None
def pic(p, mode='RGB'): a = Image.open(p); a = a.convert(mode).resize((N, N), Image.LANCZOS); return np.asarray(a, np.float32) / 255
def grey(p): a = pic(p) ** 2.2 @ np.array([.3, .5, .2], 'f'); return a / gf(a, 140, mode='wrap')          # the photograph's own light and large spots go: these would show as a repeat
def nor(p): a = pic(p) * 2 - 1; a[..., 0] -= a[..., 0].mean(); a[..., 1] -= a[..., 1].mean(); return a
def mixn(*q): s = sum(n[..., :2] / np.maximum(n[..., 2:], .2) * k for n, k in q); n = np.dstack([s, np.ones(s.shape[:2], 'f')]); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def bake(src, craft, out):
    P = lambda n, m: f'{src if n in ("caban", "cotton_jersey", "denim_fabric_05") else craft}/{n}_{m}.jpg'
    # name: what the thread is (share in colour and relief), what the nap is, contrast of the colour, roughness
    for name, a, b, con, rough in (('wool', ('denim_fabric_05', .13, .20), ('caban', 1.15, 1.35), 1.25, .95), ('felt', ('caban', 1., 1.3), None, 1.3, .96), ('linen', ('rough_linen', 1., 1.), None, 1.1, .86), ('coarse', ('hessian_380', 1., 1.), None, .9, .92), ('knit', ('cotton_jersey', 1., 1.2), ('caban', .35, .4), 1.5, .92), ('leather', ('brown_leather', 1., 1.1), None, 1.0, .58)):
        m = (grey(P(a[0], 'Diffuse')) - 1) * a[1]; ns = [(nor(P(a[0], 'nor_gl')), a[2])]; ao = pic(P(a[0], 'AO'), 'L')
        if b: m = m + (grey(P(b[0], 'Diffuse'))[::-1] - 1) * b[1]; ns.append((nor(P(b[0], 'nor_gl')), b[2])); ao = ao * pic(P(b[0], 'AO'), 'L')
        m = np.clip(1 + (m - m.mean()) * con, .25, 1.58); n = mixn(*ns); r = pic(P(a[0], 'Rough'), 'L'); r = np.clip(rough + (r - r.mean()) * .8, .3, 1)
        Image.fromarray((enc(tint(name, m, a[0], src, craft) / GAIN) * 255 + .5).astype(np.uint8)).save(f'{out}/fab_{name}_color.jpg', quality=93, subsampling=0); Image.fromarray((np.clip(n * .5 + .5, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{out}/fab_{name}_normal.png'); Image.fromarray((np.dstack([ao / ao.max(), r, 0 * r]) * 255 + .5).astype(np.uint8)).save(f'{out}/fab_{name}_orm.jpg', quality=92, subsampling=0); print(name, 'mean', round(float(m.mean()), 3), 'spread', round(float(m.std()), 3), 'tilt', round(float(np.degrees(np.arccos(np.clip(n[..., 2], -1, 1))).mean()), 1))
def tint(name, m, photo, src, craft):
    """warp, weft and fibres each in their own colour (colour.py)"""
    import colour
    if name == 'leather': from colour import periodic; r = np.random.default_rng(8); a, b = periodic((N, N), 60, r), periodic((N, N), 9, r); return np.clip(m[..., None] * np.exp(a[..., None] * np.array([.0, .05, .10]) + b[..., None] * np.array([.0, .03, .05])), .1, 1.6)
    g = gf(m, 1.2, mode='wrap'); f = np.clip(.5 + (g - g.mean()) / (2.2 * g.std() + 1e-6), 0, 1); k = dict(wool=(210, 200, 1.), felt=(190, 180, .85), coarse=(128, 128, .9), linen=(230, 230, .8), knit=(200, 200, .7))[name]; return colour.threads(name, m, k[0], k[1], N, seed=len(name) * 7, warpface=f, mixk=k[2])
if __name__ == '__main__': bake(*sys.argv[1:4])
