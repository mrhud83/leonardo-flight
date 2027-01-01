# Nibbio craft: the pictures of the machine for Unreal, from the same photographs as the browser (tex/craft/cine, tex/craft/2048).
# usage: python3 tools/craft/unreal_textures.py means <tex/craft>            mean linear colour of each photograph, as json (used by unreal.mjs)
#        python3 tools/craft/unreal_textures.py <tex/craft> <out dir>         writes <surface>_base.png (sRGB), _normal.png (green = up), _orm.png (shade, roughness, metal), cloth_*_light.png (light let through)
import sys, os, json
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = ['timber', 'pilot', 'iron', 'leather', 'rope', 'linen']
def read(d, n, k):
    for f in ('cine', '2048', '1024'):
        p = os.path.join(d, f, f'{n}_{k}.webp')
        if os.path.exists(p): return np.asarray(Image.open(p).convert('RGBA'))
    raise SystemExit('no picture for ' + n)
LUT = np.array([(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in np.arange(256) / 255.], np.float32)
def enc(v):
    v = np.clip(v, 0, 1); return (np.where(v <= .0031308, v * 12.92, 1.055 * np.power(np.maximum(v, 1e-8), 1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
mix = lambda a, b, t: a + (b - a) * t
if sys.argv[1] == 'means':
    print(json.dumps({n: [float(x) for x in LUT[read(sys.argv[2], n, 'a')[..., :3]].reshape(-1, 3).mean(0)] for n in N})); sys.exit()
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def save(n, k, a): Image.fromarray(a).save(os.path.join(out, f'{n}_{k}.png'), compress_level=6); print(n, k, a.shape, flush=True)
def lum(a, w): return (a * np.float32(w)).sum(-1, keepdims=True)
def old(v):
    l = lum(v, (.2126, .7152, .0722)); return mix(v, l * np.float32((1.285, .943, .725)), .80) * 1.42
for name, n in (('timber', 'timber'), ('pilot_wood', 'pilot'), ('pilot_leather', 'leather'), ('iron', 'iron'), ('leather', 'leather'), ('rope', 'rope'), ('linen', 'linen')):
    a, m = read(src, n, 'a'), read(src, n, 'n'); v = LUT[a[..., :3]]; cav = m[..., 3:].astype(np.float32) / 255; r = m[..., 2:3].astype(np.float32) / 255; c = .35; metal = np.zeros_like(r); k = 1.
    if name == 'timber': v = old(v * np.float32((1.12, 1.08, 1.25)))
    elif name == 'pilot_wood': v = v * np.float32((1.16, 1.06, .97)); c = .45; r = np.clip(r * .55 + .44, .4, 1)
    elif name == 'pilot_leather': v = mix(lum(v, (.3, .55, .15)), v, .40) * np.float32((.75, .70, .59)); c = .45; r = np.clip(r * .45 + .40, .55, .95)
    elif name == 'leather': v = mix(lum(v, (.3, .55, .15)), v, .55) * .92; r = np.maximum(r, .5)
    elif name == 'rope': v = v * np.float32((1, 1.01, 1.25))
    save(name, 'base', enc(v * mix(1, cav, c))); save(name, 'orm', (np.concatenate([mix(1, cav, .6), r, metal], -1) * 255 + .5).astype(np.uint8))
    x, y = (m[..., i].astype(np.float32) / 127.5 - 1 for i in (0, 1)); z = np.sqrt(np.maximum(1 - x * x - y * y, .05)); l = np.sqrt(x * x + y * y + z * z); save(name, 'normal', (np.stack([x / l, y / l, z / l], -1) * 127.5 + 128).clip(0, 255).astype(np.uint8))
# the sheets: stain x the mean tone of the weave; the weave itself (linen_*) goes over it in metres (TEXCOORD_1). light = what comes through: linear colour /1.0, stored as sRGB
W0 = np.float32((.440, .352, .212)); G = np.float32((.35, .5, .15))
for s in 'RLT':
    a, m = read(src, 'cloth' + s, 'a'), read(src, 'cloth' + s, 'n'); t = LUT[a[..., :3]] * 2; t = mix(lum(t, G), t, .80); t = np.power(np.maximum(t, .01) / 1.1, 1.45) * 1.1; th = np.maximum(a[..., 3:].astype(np.float32) / 255 * 4, 1)
    n = 'cloth_' + s; save(n, 'base', enc(W0 * t * 1.02)); save(n, 'light', enc(np.float32((.49, .425, .295)) * t * mix(1, t, .35) / np.power(th, .95) * .60)); sh = m[..., 2:3].astype(np.float32) / 255
    save(n, 'orm', (np.concatenate([sh, np.full_like(sh, .92), np.zeros_like(sh)], -1) * 255 + .5).astype(np.uint8)); x, y = ((m[..., i].astype(np.float32) / 127.5 - 1) * 1.4 for i in (0, 1)); q = np.sqrt(x * x + y * y); f = np.minimum(1, .95 / np.maximum(q, 1e-4)); x *= f; y *= f; z = np.sqrt(np.maximum(1 - x * x - y * y, .05)); save(n, 'normal', (np.stack([x, y, z], -1) * 127.5 + 128).clip(0, 255).astype(np.uint8))
