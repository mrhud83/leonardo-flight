#!/usr/bin/env python3
"""Masks for scratched and painted house fronts (original, drawn by formula; the same forms as paintAt() in src/world/materials/wall.js).
usage: bake_paint.py  ->  tex/city/paint/band.png    1 leaf, 0 ground. Repeats sideways; width : height = 2.7 : 1, two rolls
                          tex/city/paint/border.png  1 pale, 0 dark. Repeats along its length, one bead 0.105 m, 0.17 m wide (top = at the opening)
                          tex/city/paint/shields.png six shields side by side, each 4.2 x 4.2 half widths: R second colour, G shield, B wreath"""
import os, numpy as np
from PIL import Image
pi = np.pi; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tex/city/paint'); os.makedirs(OUT, exist_ok=True); SS = 4
def grid(w, h, x0, x1, y0, y1): x = x0 + (np.arange(w * SS) + .5) / (w * SS) * (x1 - x0); y = y1 - (np.arange(h * SS) + .5) / (h * SS) * (y1 - y0); return np.meshgrid(x, y)
def down(m): h, w = m.shape; return (m.astype(np.float32).reshape(h // SS, SS, w // SS, SS).mean((1, 3)) * 255 + .5).astype(np.uint8)
def band(x, y, P, hh):
    k = np.floor(x / P); xx = x - (k + .5) * P; qy = np.where(k % 2 < .5, y, -y); a = .72 * hh; st = (qy - a * np.cos(pi * xx / P)) / np.sqrt(1 + (a * pi / P * np.sin(pi * xx / P)) ** 2); s = x / P * 5; w = s % 1; v = st * np.where(np.floor(s) % 2 < .5, 1, -1) / hh
    l1 = np.where(v > 0, np.maximum(v - .68 * w ** 1.6 * np.sqrt(1 - w) * (1 - .18 * abs(np.sin(3 * pi * w))), .03 - v) * hh, 9); ey = qy + .14 * hh; R = .60 * hh; l = np.maximum(np.hypot(xx, ey), 1e-4); th = np.arctan2(ey, xx); rr = l / R
    t = ((-np.log(rr) / .19 - th) / (2 * pi)) % 1; sp = np.where(rr < 1, np.minimum(t, 1 - t) * 2 * pi * .19 * l - (.022 + .05 * rr) * hh, 9); u = (5 * th / (2 * pi) - 1.15 * (rr - 1)) % 1
    lf = np.maximum(rr - 1 - .62 * np.maximum(np.sin(pi * u), 0) ** .55 * np.sqrt(u) * (1 - .3 * abs(np.sin(3 * pi * u))), .97 - rr) * R; lf = np.where(rr < 1.5, np.maximum(lf, .03 * hh * (1.7 - rr) - abs(u - .62) * rr * R * 1.25), lf); ro = np.maximum(rr - .2 * (1 + .28 * np.cos(6 * th)), .055 - rr) * R
    return np.maximum(np.minimum.reduce([abs(st) - .05 * hh, l1, sp, lf, ro]), abs(y) - hh * .97) < 0
x, y = grid(2048, 760, 0, 5.4, -1, 1); Image.fromarray(down(band(x, y, 2.7, 1.))).save(OUT + '/band.png', optimize=True)
x, y = grid(256, 416, 0, .105, 0, .17); y = .17 - y; Image.fromarray(down((y < .016) | (y > .154) | (np.hypot(x / .105 - .5, (y - .085) / .105) < .26))).save(OUT + '/border.png', optimize=True)
S = []; x, y = grid(512, 512, -2.1, 2.1, -2.2, 2.0); W = np.where(y > -.15, 1., np.sqrt(np.maximum(0, 1 - ((-.15 - y) / 1.15) ** 2))); shape = (abs(x) < W) & (y < 1); wr = abs(np.hypot(x, y + .1) - 1.78) - .17 - .07 * abs(np.sin(np.arctan2(y, x) * 14)) < 0
for z in (.30 - abs(x + y - .1) * .71, .28 - abs(y - .05), .20 - abs(y - .25 + abs(x) * .8), .5 - abs((y * 1.5) % 1 - .5) * 2, x, np.where((np.floor(x * 2.5 + 5) + np.floor(y * 2.5 + 5)) % 2 < .5, -1, 1)): S.append(np.stack([down((z > 0) & shape), down(shape), down(wr)], -1))
Image.fromarray(np.concatenate(S, 1)).save(OUT + '/shields.png', optimize=True)
