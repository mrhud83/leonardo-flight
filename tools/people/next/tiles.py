"""The cloth pictures every person shares, small: 512 points for .256 m. python3 tiles.py <folder of weave.py's pictures> <out>. fab_vat.webp (1.9 m a side): how unevenly cloth took the dye: R light and dark, G towards yellow-green or red, B towards grey-blue or warm."""
import sys, numpy as np; from PIL import Image; from colour import periodic
if __name__ == '__main__':
    a, b = sys.argv[1:3]
    for n in ('wool', 'felt', 'linen', 'coarse', 'knit', 'leather'):
        for k in ('color.jpg', 'normal.png', 'orm.jpg'): im = Image.open(f'{a}/fab_{n}_{k}').convert('RGB').resize((512, 512), Image.BOX); im.save(f'{b}/fab_{n}_{k}', **(dict(quality=90, subsampling=0) if k[-3:] == 'jpg' else {}))
    r = np.random.default_rng(11); N = 512; P = lambda *q: sum(periodic((N, N), s, r) * w for s, w in q); ch = [P(((70, 12), .5), ((18, 16), .35), ((6, 5), .2), ((1.2, 90), .10)), P(((90, 22), .6), ((40, 34), .5), ((9, 8), .25)), P(((80, 18), .5), ((34, 40), .6), ((8, 8), .25), ((1.5, 80), .12))]; im = np.clip(np.stack([c / c.std() for c in ch], -1) * .15 + .5, 0, 1); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(f'{b}/fab_vat.webp', quality=88)
