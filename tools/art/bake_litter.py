#!/usr/bin/env python3
"""Loose straw for the streets: data/plants/litter.webp, 2048 px for 2.4 m, seamless. Every stalk is cut out of a photograph of real thatch (Poly Haven `thatch_roof_angled`, CC0)
and laid down by itself: 2 to 30 cm long, bent or broken, with chaff between. usage: nice python3 -I tools/art/bake_litter.py THATCH_DIFF_4K.jpg
R what shows first: cover x (1 - rank), so a threshold lets more or fewer stalks through; G tone, .5 = mean of the photograph; B, A slope of the stalk's round back"""
import sys, os, numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/plants/litter.webp'); SRC = .54 / 4096; n, size = 4096, 2.4; PX = size / n; rng = np.random.default_rng(1505)
im = np.asarray(Image.open(sys.argv[1]).convert('RGB'), np.float32) / 255; L = (im ** 2.2) @ np.array([.3, .55, .15], np.float32); mean = L.mean(); H, W = L.shape
row = np.stack([L[k:k + 64].mean(0) for k in range(0, H, 64)]); smooth = sum(np.roll(row, k, 1) for k in range(-7, 8)) / 15      # where a stalk of the photograph has its bright middle
R, G, NX, NY = (np.zeros((n, n), np.float32) for _ in range(4)); G[:] = .5
stalks = [(rank, False) for rank in rng.random(9500)] + [(rank ** .8, True) for rank in rng.random(26000)]; stalks.sort(key=lambda q: -q[0])
for rank, chaff in stalks:                                                            # the first to show is laid last, on top
    l = rng.uniform(.003, .016) if chaff else min(.30, max(.02, rng.lognormal(np.log(.085), .62))); w = rng.uniform(.0009, .0024) if chaff else rng.uniform(.0018, .0042); m = max(4, int(l / PX * 1.6)); q = max(3, int(w / PX * 2.2)); s = np.linspace(0, 1, m); t = np.linspace(-1, 1, q)
    a = np.full(m, rng.random() * 6.2832) + rng.normal(0, .35) * (s - .5) + rng.normal(0, .12) * np.sin(s * 6)
    if not chaff:
        for _ in range(rng.choice([0, 0, 1, 1, 2])): a = a + (s > rng.uniform(.15, .85)) * rng.normal(0, .55)      # broken, still hanging together
    x = rng.random() * n + np.cumsum(np.cos(a)) * l / m / PX; y = rng.random() * n + np.cumsum(np.sin(a)) * l / m / PX; wd = w / 2 / PX * (1 - .45 * s) * (1 + .22 * np.sin(s * 9 + rank * 40)) * (rng.uniform(.9, 1.5) if rng.random() < .3 else 1)
    X = (x[:, None] - np.sin(a)[:, None] * wd[:, None] * t).astype(int) % n; Y = (y[:, None] + np.cos(a)[:, None] * wd[:, None] * t).astype(int) % n
    r0 = rng.integers(len(row)); c = rng.integers(20, W - 20); c = c - 15 + int(np.argmax(smooth[r0, np.arange(c - 15, c + 15) % W])); v = (r0 * 64 + (s * l / SRC).astype(int)) % H; u = (c + (t * w / 2 / SRC).astype(int)) % W
    tone = L[v[:, None], u] / mean * .5 * rng.uniform(.72, 1.30) * (1 - .25 * t ** 2)
    R[Y, X] = 1 - .92 * rank; G[Y, X] = tone; NX[Y, X] = -np.sin(a)[:, None] * t * .8; NY[Y, X] = np.cos(a)[:, None] * t * .8
d = lambda A: A.reshape(n // 2, 2, n // 2, 2).mean((1, 3)); cov = d((R > 0).astype(np.float32)); o = np.stack([d(R), d(G), d(NX) * .5 + .5, d(NY) * .5 + .5], 2); print('cover', cov.mean(), 'tone', G[R > 0].mean(), 'cover by density', [round(float((R > 1 - .92 * k).mean()), 3) for k in (.1, .25, .5, .75, 1)])
Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype('u1'), 'RGBA').save(OUT, lossless=True, exact=True, method=4); print(os.path.getsize(OUT))
c_ = (im.reshape(-1, 3) ** 2.2).mean(0); print('mean colour of the thatch', c_)
