#!/usr/bin/env python3
"""The photographs of tex/city as ordinary PNG sets for an engine that does not read our packed sheets (Unreal, Blender).
usage: unpack.py OUT [--gl] [names...]     takes the largest sheet of each (cine, then t2048); all when no name is given
NAME_C.png colour, sRGB. NAME_N.png normal map, half size, green pointing down as Unreal wants it (--gl: up). NAME_M.png linear: red roughness, green height (1 = face), blue 0."""
import os, sys, glob, numpy as np
from PIL import Image
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tex/city'); a = sys.argv[1:]; gl = '--gl' in a; a = [x for x in a if x != '--gl']
if not a: sys.exit(__doc__)
out, names = a[0], a[1:]; os.makedirs(out, exist_ok=True); best = {}
for tier in ('t2048', 'cine'):
    for f in glob.glob(f'{T}/{tier}/*_d.webp'): best[os.path.basename(f)[:-7]] = f
for n in names or sorted(best):
    f = best[n]; Image.open(f.replace('_d.webp', '.webp')).convert('RGB').save(f'{out}/{n}_C.png')
    d = np.asarray(Image.open(f).convert('L')); h, w = d.shape[0] // 2, d.shape[1] // 2; x, y, r, k = d[:h, :w], d[:h, w:], d[h:, :w], d[h:, w:]
    u, v = x / 127.5 - 1, y / 127.5 - 1; z = np.sqrt(np.maximum(.02, 1 - u * u - v * v)); l = np.sqrt(u * u + v * v + z * z); N = np.stack([u / l, (v if gl else -v) / l, z / l], -1)
    Image.fromarray(((N * .5 + .5) * 255 + .5).astype('u1')).save(f'{out}/{n}_N.png'); Image.fromarray(np.stack([r, k, np.zeros_like(r)], -1)).save(f'{out}/{n}_M.png'); print(n, os.path.basename(os.path.dirname(f)), d.shape[::-1], flush=True)
