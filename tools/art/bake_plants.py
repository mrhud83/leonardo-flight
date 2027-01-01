"""Plants of the hills, three shapes a kind and more: sprigs of CC0 plant scans (Poly Haven) -> leaf cards -> trees grown limb by limb -> far views of the same meshes.
Uses the scan reader and the rasteriser of tools/geo/trees_bake.py. Outputs data/plants/{twigs_c,twigs_n,far_c,far_n}.webp, plants.bin, plants.json.   usage: nice python3 tools/art/bake_plants.py [cards|olive|meadow|mesh|all]"""
import json, os, sys, math, gzip
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); sys.path.insert(0, ROOT + '/tools/geo')
import trees_bake as T
OUT = ROOT + '/data/plants'; os.makedirs(OUT, exist_ok=True); T.OUT = OUT; WORK = '/home/user/data/surface/plants_cards.npz'
CN, one, unit = 512, np.ones((1, 1), np.float32), lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

# ---- cards. A card is 1 x 1, foot at the bottom middle, tip up. `sprig` lays whole scanned sprigs on it, `cut` takes the end of a branch of a scanned tree.
def rot(ax, a): ax = np.asarray(ax, float) / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
class Card:
    def __init__(s, n=CN, ss=3): s.ss = ss; s.b = T.frame(n, ss); s.m = n * ss
    def draw(s, P, N, U, I, tex, al, tint=(1, 1, 1), cut=.01):
        zb, col, nor, cov = s.b; Q = np.column_stack([(P[:, 0] + .5) * s.m, (1 - P[:, 1]) * s.m, P[:, 2]]).astype(np.float64); N = N.astype(np.float32).copy(); N[N[:, 2] < 0] *= -1; T.raster(Q, N, U.astype(np.float32), I.astype(np.int64), tex, al, np.tile(np.array([tint], np.float32), (len(P), 1)), zb, col, nor, cov, cut)
    def sprig(s, S, foot, ang, L, roll, tilt=0., tint=(1, 1, 1), z=0.):
        M = rot((0, 0, 1), ang) @ rot((1, 0, 0), tilt) @ rot((0, 1, 0), roll)
        for m in S: s.draw(m['q'] * L @ M.T + (foot[0], foot[1], z), m['n'] @ M.T, m['t'], m['i'], m['c'], m['al'], tint)
    def stem(s, pts, r, tex, tint=(1, 1, 1)): P, N, U, I = T.tube(np.asarray(pts, float), r, 5); s.draw(P, N, U, I, tex, one, tint)
    def done(s): return T.down(s.b[1], s.b[2], s.b[3], s.ss)

def sprig(n, mesh=None, axis=(0, 1, 0)):
    """one scanned plant, foot at 0, 1 long, growing up"""
    S = [m for m in T.load(n) if mesh is None or m['mesh'] == mesh]; a = unit(np.array(axis, float)); up = np.array([0, 1., 0]); v = np.cross(a, up); R = np.eye(3) if np.linalg.norm(v) < 1e-6 else rot(v, math.acos(np.clip(a @ up, -1, 1))); allp = np.vstack([m['p'] for m in S]) @ R.T; lo, hi = np.percentile(allp[:, 1], [.2, 99.8]); foot = allp[allp[:, 1] < lo + .06 * (hi - lo)].mean(0); L = hi - lo
    for m in S: m['q'] = (m['p'] @ R.T - foot) / L; m['n'] = m['n'] @ R.T; lum = m['c'].max(2).astype(np.float32); m['al'] = lum if (lum < .004).mean() > .03 else one
    return S

def cut(n, R, seed):
    rng = np.random.default_rng(seed); S = T.load(n); big = max(S, key=lambda s: len(s['i']) * (1 if 'trunk' not in s['name'] else 0)); L = [s for s in S if s['mesh'] == big['mesh']]; c = np.median(np.vstack([s['p'][::7] for s in L]), 0); q = max(L, key=lambda s: len(s['i']) * (2 if 'leaves' in s['name'] else 1))['p']; best = None; far = np.percentile(np.linalg.norm(q[::97] - c, axis=1), 70)
    for _ in range(70):
        t = q[rng.integers(len(q))]; o = t - c; r = np.linalg.norm(o); o = o / (r + 1e-6); m = ((q - t) ** 2).sum(1) < R * R; tot = m.sum(); k = tot * (1 if r > far else .2) / ((q[m].std(0) @ np.abs(o) if tot > 9 else 9) + .05 * R)
        if best is None or k > best[0]: best = (k, t, o)
    _, t, ax = best; side = unit(np.cross((0, 1., 0), ax)); vz = unit(np.cross(ax, side)); base = t - ax * R * .8; C = Card()
    for s in L:
        d = s['p'] - base; loc = np.column_stack([d @ side, d @ ax, d @ vz]) / (1.75 * R); th = np.arctan2(loc[:, 1] - .5, loc[:, 0]); wob = 1 + .10 * np.sin(th * 5 + seed) + .07 * np.sin(th * 11 + seed * 2.3) + .05 * np.sin(th * 23 + seed); keep = (loc[:, 0] / .47) ** 2 + ((loc[:, 1] - .5) / .48) ** 2 < wob ** 2 * .82; keep &= np.abs(loc[:, 2]) < .20; I = s['i'][keep[s['i']].all(1)]
        if len(I): lum = s['c'].max(2).astype(np.float32); C.draw(loc, np.column_stack([s['n'] @ side, s['n'] @ ax, s['n'] @ vz]), s['t'], I, s['c'], one if (lum < .004).mean() < .03 else lum)
    return C.done()

def flower(C, x, y, r, rng, tint, petals=5):
    a0 = rng.random() * 6.28; sq = rng.uniform(.45, 1)
    for k in range(petals):
        a = a0 + k * 6.283 / petals; e, w = np.array([math.cos(a), math.sin(a) * sq]), np.array([-math.sin(a), math.cos(a) * sq]); P = np.array([[x, y], *([x, y] + e * r * f + w * r * g for f, g in ((.55, .42), (1, .26), (1, -.26), (.55, -.42)))]); P = np.column_stack([P, np.full(5, .3 + rng.random() * .05)]); N = np.tile(unit(np.array([*(e * .5), .8])), (5, 1)); C.draw(P, N, np.zeros((5, 2)), np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4)]), np.full((1, 1, 3), 1, np.float32), one, np.array(tint) * rng.uniform(.8, 1.1))

def cards(only=False):
    A = np.zeros((4 * CN, 4 * CN, 3)); NN = np.zeros_like(A); AL = np.zeros((4 * CN, 4 * CN)); fir = sprig('fir_sapling', 'Cylinder.125'); luc = sprig('searsia_lucida', 'Cube.067'); luc2 = sprig('searsia_lucida', 'Cube.065'); br = [sprig('shrub_02', m) for m in ('Plane.024', 'Plane.036')]; bark = np.full((1, 1, 3), 1., np.float32)
    for S in br:                                                                       # the red-brown tips of this scan turned to leaf green, tone kept
        for m in S: l = m['c'] @ np.array([.3, .6, .1], np.float32); q = l[..., None] * np.array([.98, 1.06, .62], np.float32); m['c'] = (q * .8 + m['c'] * .2).astype(np.float32)
    def put(k, R):
        C, N, a = R; y, x = (k // 4) * CN, (k % 4) * CN; A[y:y + CN, x:x + CN] = C; NN[y:y + CN, x:x + CN] = N; AL[y:y + CN, x:x + CN] = a; print(k, 'cover %.2f' % a.mean(), 'mean', C[a > .5].mean(0).round(3), flush=True)
    def spray(seed, S, n, L, spread, wood, lo=.08, droop=0., tilt=.6, tone=.14):
        """a branch with side twigs on both hands, each a scanned sprig"""
        rng = np.random.default_rng(seed); C = Card(); bend = rng.normal(0, .10); ax = lambda t: np.array([bend * t * t + .02 * math.sin(t * 7 + seed), t * .74, 0.]); C.stem([ax(t) for t in np.linspace(0, 1, 9)], np.linspace(.011, .003, 9), bark, wood)
        for i in range(n):
            t = lo + (1 - lo) * (i + rng.random() * .6) / n; s = 1 if i % 2 else -1; a = -s * (spread * (1.15 - .75 * t) + rng.normal(0, .16)) ; C.sprig(S[rng.integers(len(S))], ax(t), a - bend * t, L * (1.1 - .35 * t) * rng.uniform(.75, 1.2), rng.random() * 6.28, rng.normal(0, tilt) - droop, np.ones(3) * max(.5, rng.normal(1, tone)), rng.normal(0, .06))
        return C.done()
    W = (.12, .10, .08)
    def olive(seed, shoots, arch, gap):
        """olive: a card is 0.6 m. Thin arching shoots, leaves in opposite pairs, 5 to 7 cm long and 1 cm wide, each drawn as a small folded blade; dull green above, silver below, as it happens to lie"""
        rng = np.random.default_rng(seed); C = Card(); main = lambda t: np.array([arch * t * t, t * .90 - .10 * t ** 3, 0.]); C.stem([main(t) for t in np.linspace(0, 1, 9)], np.linspace(.008, .0028, 9), bark, (.16, .14, .11))
        for k in range(shoots):
            t0 = 0. if k == 0 else .10 + .80 * (k - 1 + rng.random() * .7) / max(1, shoots - 1); s = 1 if k % 2 else -1; a = 0. if k == 0 else -s * rng.uniform(.45, 1.0); L = .80 if k == 0 else rng.uniform(.30, .64) * (1.1 - .45 * t0); sag = rng.uniform(.10, .42); p0 = main(t0) if k else np.zeros(3); z0 = rng.normal(0, .06)
            pt = main if k == 0 else (lambda t, p0=p0, a=a, L=L, sag=sag, z0=z0: p0 + np.array([-math.sin(a) * L * t, math.cos(a) * L * t - sag * L * t * t, z0 * t]))
            if k: C.stem([pt(t) for t in np.linspace(0, 1, 7)], np.linspace(.0040, .0014, 7), bark, (.17, .16, .11))
            n = int(L / gap)
            for i in range(n):
                t = .10 + .90 * (i + .3 * rng.random()) / n; c = pt(t); d = unit(pt(min(1, t + .03)) - pt(t - .03)); w = np.array([-d[1], d[0], 0])
                for h in (-1, 1):
                    if rng.random() < .16: continue
                    an = rng.uniform(.45, 1.05) * (1 - .45 * t); ll = rng.uniform(.080, .118) * (1.05 - .35 * t * t); e = unit(d * math.cos(an) + w * h * math.sin(an) + np.array([0, -.15, rng.normal(0, .45)])); q = unit(np.cross(e, unit(np.array([rng.normal(0, .8), rng.normal(0, .5), 1.])))); m = np.cross(q, e); wd = ll * rng.uniform(.085, .115); b = c + e * .006
                    P = np.array([b, b + e * ll * .30 + q * wd, b + e * ll * .30 - q * wd, b + e * ll * .68 + q * wd * .85 - m * .004, b + e * ll * .68 - q * wd * .85 - m * .004, b + e * ll - m * .010, b + e * ll * .30 - m * wd * .25, b + e * ll * .68 - m * (wd * .22 + .004)]); N = np.array([m, unit(m - q * .5), unit(m + q * .5), unit(m - q * .5), unit(m + q * .5), m, m, m]); I = np.array([(0, 6, 1), (0, 2, 6), (1, 6, 7), (1, 7, 3), (2, 4, 7), (2, 7, 6), (3, 7, 5), (7, 4, 5)]); below = rng.random() < .34
                    C.draw(P, N, np.zeros((8, 2)), I, bark, one, np.array((.150, .165, .134) if below else (.056, .078, .034)) * rng.uniform(.72, 1.28) * (1 + rng.normal(0, .05, 3)))
        return C.done()
    if only: z = np.load(WORK); A, NN, AL = z['A'], z['N'], z['a']
    put(0, olive(1, 13, .10, .029)); put(1, olive(2, 10, -.16, .031)); put(2, olive(3, 16, .05, .030))
    if only: np.savez(WORK, A=A, N=NN, a=AL); T.save('twigs', A, NN, AL); return
    for k, sd in ((3, 4), (4, 5)):                                                                                                        # cypress: scale shoots packed upward
        rng = np.random.default_rng(sd); C = Card()
        for i in range(34): y = rng.random() ** 1.1 * .62; w = .34 * (1 - y * .9); x = rng.uniform(-w, w); C.sprig(fir, (x, y - .02, 0), -x * .9 + rng.normal(0, .20), rng.uniform(.22, .40), rng.random() * 6.28, rng.normal(0, .5), np.ones(3) * rng.uniform(.65, 1.2), rng.normal(0, .08))
        put(k, C.done())
    put(5, cut('island_tree_02', .62, 5)); put(6, cut('island_tree_02', .70, 8)); put(7, cut('tree_small_02', .60, 3)); put(8, spray(9, [luc, luc2], 12, .40, .9, W))      # oak, oak, small round leaf, broad leaf
    rng = np.random.default_rng(10); C = Card()                                                                                           # broom: green rushes, the first flowers
    for i in range(95): a = rng.normal(0, .26); L = rng.uniform(.55, .97); x0 = rng.normal(0, .05); c = rng.normal(0, .10); q = np.array([[x0 + math.sin(a) * L * t + c * t * t, L * t * math.cos(a), rng.normal(0, .02)] for t in np.linspace(0, 1, 6)]); g = rng.uniform(.6, 1.25); C.stem(q, np.linspace(.0042, .0016, 6), bark, np.array([.105, .150, .050]) * g); [flower(C, q[4][0] + (q[5][0] - q[4][0]) * f + rng.normal(0, .008), q[4][1] + (q[5][1] - q[4][1]) * f, .011, rng, (.62, .42, .03), 3) for f in rng.random(max(0, rng.integers(-3, 5)))]
    put(9, C.done()); put(10, cut('searsia_lucida', .30, 4)); put(11, cut('searsia_burchellii', .30, 6))    # bramble
    C = Card(); rng = np.random.default_rng(13)                                                                                           # willow: long hanging rods
    for i in range(13): x = rng.uniform(-.36, .36); b = rng.normal(0, .10); L = rng.uniform(.6, .96); C.stem([(x * .55 + (x * .45 + b * t) * t, L * t, 0) for t in np.linspace(0, 1, 7)], np.linspace(.004, .0012, 7), bark, (.14, .13, .05)); [C.sprig(br[int(rng.integers(2))], (x * .55 + (x * .45 + b * t) * t, L * t, 0), rng.normal(0, .30), rng.uniform(.20, .30), rng.random() * 6.28, rng.normal(0, .4), np.ones(3) * rng.uniform(.75, 1.2), rng.normal(0, .05)) for t in np.linspace(.12, .92, 6)]
    put(12, C.done())
    rng = np.random.default_rng(14); C = Card()                                                                                           # stone pine: needle tufts turned up at the end of bare twigs
    for i in range(13): e = np.array([rng.uniform(-.34, .34), rng.uniform(.45, .80)]); C.stem([(0, 0, 0), (e[0] * .4, e[1] * .5, 0), (*e, 0)], [.010, .006, .004], bark, W); [C.sprig(fir, (e[0], e[1] - .04, 0), -e[0] * 1.2 + rng.normal(0, .5), rng.uniform(.17, .25), rng.random() * 6.28, rng.normal(0, .7), np.ones(3) * rng.uniform(.7, 1.2), rng.normal(0, .05)) for _ in range(3)]
    put(13, C.done())
    for k, dens in ((14, 20), (15, 9)):                                                                                                   # blossom on dark twigs; a second with more young leaf
        rng = np.random.default_rng(k); C = Card()
        for i in range(17): a = rng.normal(0, .5); L = rng.uniform(.35, .85); y0 = rng.uniform(0, .32); q = [np.array([math.sin(a) * L * t + .03 * math.sin(t * 6 + i), y0 * .8 + L * t * math.cos(a) * .95, 0]) for t in np.linspace(0, 1, 6)]; C.stem(q, np.linspace(.007, .002, 6), bark, (.070, .055, .048)); [flower(C, *(q[int(t)] + (q[int(t) + 1] - q[int(t)]) * (t % 1))[:2] + rng.normal(0, .014, 2), rng.uniform(.012, .017), rng, (.80, .74, .72)) for t in rng.uniform(.6, 4.99, dens)]; [C.sprig(luc, q[int(t)], a + rng.normal(0, .8), .11, rng.random() * 6.28, rng.normal(0, .6), np.ones(3), .1) for t in rng.uniform(1, 5.9, 2 if k == 14 else 7)]
        put(k, C.done())
    np.savez(WORK, A=A, N=NN, a=AL); T.save('twigs', A, NN, AL)

# ---- kinds. A shape: stems (number, splay, radius, length), then for each order of branches: number, from where on the parent, angle, length ratio, pull upward; cards of `size` along the last order.
# col = albedo of the living crown in mid April (linear, estimates); back = share of cards that show the pale underside of the leaf
B = lambda n, at, ang, ratio, up, wob=.12: dict(n=n, at=at, ang=ang, ratio=ratio, up=up, wob=wob)
OAKY = dict(cards=(5, 6), size=1.35, var=.20)
KIND = {
 'olive': dict(cards=(0, 1, 2), size=.52, step=.20, col=(.078, .100, .058), var=.16, loose=1, shapes=[      # old trees, pruned open in the middle: short hollow twisted trunk, a few thick limbs, loose crown
   dict(stem=(1, .16, .40, 1.25), wob=.20, o=[B(4, .62, .85, 1.55, .15, .17), B(4, .34, .75, .60, .04, .19), B(4, .18, .8, .55, -.05)]),
   dict(stem=(2, .34, .30, 1.45), wob=.20, o=[B(3, .55, .80, 1.35, .14, .17), B(4, .32, .75, .60, .04, .19), B(4, .18, .8, .55, -.07)]),
   dict(stem=(1, .24, .48, 1.05), wob=.22, o=[B(5, .66, .95, 1.75, .17, .18), B(4, .36, .70, .55, .05, .19), B(3, .18, .8, .58, -.08)])]),
 'cypress': dict(cards=(3, 4), size=1.0, col=(.036, .050, .024), var=.13, shapes=[dict(spire=(15., .92, .78, .05), n=620), dict(spire=(13., 1.45, .62, .12), n=760), dict(spire=(16., 1.10, .95, .20), n=640, split=1)]),
 'fruit_blossom': dict(cards=(14, 14, 15), size=.72, col=(.44, .39, .36), var=.12, shapes=[
   dict(stem=(1, .08, .12, 1.5), wob=.08, o=[B(5, .70, .70, 1.05, .12), B(4, .30, .7, .60, .06), B(4, .15, .7, .55, .02)]), dict(stem=(1, .2, .10, 1.2), wob=.10, o=[B(4, .60, .55, 1.4, .20), B(5, .30, .6, .50, .08), B(3, .15, .7, .6, .04)]), dict(stem=(2, .3, .08, 1.6), wob=.10, o=[B(3, .60, .75, .9, .06), B(4, .30, .7, .60, .02), B(4, .15, .7, .5, -.02)])]),
 'fruit': dict(cards=(7, 8, 8), size=.80, col=(.090, .122, .040), var=.18, shapes=[
   dict(stem=(1, .08, .13, 1.4), wob=.08, o=[B(5, .70, .75, 1.15, .10), B(4, .30, .7, .60, .04), B(4, .15, .7, .55, 0)]), dict(stem=(3, .55, .09, 1.7), wob=.14, o=[B(3, .45, .7, .8, .04), B(4, .30, .8, .60, 0), B(3, .15, .7, .6, -.04)]), dict(stem=(1, .15, .12, 1.8), wob=.10, o=[B(4, .60, .5, 1.05, .22), B(4, .30, .6, .55, .10), B(4, .15, .7, .5, .05)])]),
 'oak': dict(**OAKY, col=(.086, .108, .038), shapes=[
   dict(stem=(1, .05, .36, 3.4), wob=.06, o=[B(6, .60, .95, 1.15, .06, .14), B(4, .35, .75, .60, .04, .16), B(4, .20, .75, .52, .0)]), dict(stem=(1, .12, .28, 4.8), wob=.08, o=[B(7, .45, .75, .70, .12, .14), B(4, .30, .7, .60, .05, .16), B(3, .20, .7, .55, .0)]), dict(stem=(2, .28, .24, 3.6), wob=.10, o=[B(4, .50, .80, .95, .05, .16), B(4, .35, .8, .60, .02, .18), B(4, .20, .7, .52, -.03)])]),
 'poplar': dict(cards=(7, 7, 8), size=1.15, col=(.100, .138, .048), var=.16, shapes=[dict(spire=(19., 1.7, .70, .22), n=760, open=.55), dict(spire=(16., 2.5, .62, .30), n=820, open=.7), dict(spire=(21., 1.5, .80, .26), n=720, open=.5, split=1)]),
 'willow': dict(cards=(12,), size=1.45, col=(.118, .142, .066), var=.15, hang=1.0, shapes=[
   dict(stem=(1, .15, .34, 2.4), wob=.10, o=[B(6, .70, .65, 1.10, .14, .14), B(4, .30, .7, .60, .02), B(3, .20, .7, .5, -.25)]), dict(stem=(2, .35, .22, 2.8), wob=.12, o=[B(4, .55, .60, .95, .10, .14), B(4, .30, .8, .60, -.02), B(3, .20, .7, .5, -.3)]), dict(stem=(1, .35, .40, 1.8), wob=.08, o=[B(9, .85, .45, 1.15, .18, .10), B(3, .30, .5, .45, .05), B(3, .20, .6, .5, -.1)])]),       # the last one: pollarded
 'vine_maple': dict(cards=(5, 7, 10), size=.62, col=(.104, .138, .044), var=.2, vine=5.6, shapes=[dict(stem=(1, .08, .10, 1.8), wob=.08, o=[B(4, .75, .7, .55, .16), B(3, .3, .7, .55, .05)]), dict(stem=(1, .15, .09, 1.6), wob=.12, o=[B(3, .70, .6, .75, .16), B(4, .3, .7, .5, .05)]), dict(stem=(1, .05, .13, 1.9), wob=.06, o=[B(6, .85, .9, .40, .10), B(3, .3, .8, .5, .0)])]),
 'pine': dict(cards=(13,), size=1.45, flat=(.80, .50), col=(.058, .076, .032), var=.13, shapes=[
   dict(stem=(1, .05, .36, 11.), wob=.05, o=[B(9, .82, 1.15, .46, .10, .10), B(5, .35, .8, .5, .18), B(3, .3, .8, .5, .25)]), dict(stem=(1, .16, .32, 9.5), wob=.08, o=[B(8, .76, 1.1, .54, .10, .12), B(5, .35, .8, .5, .18), B(3, .3, .8, .5, .25)]), dict(stem=(2, .16, .26, 11.), wob=.05, o=[B(6, .80, 1.1, .42, .10, .10), B(5, .35, .8, .55, .18), B(3, .3, .8, .5, .25)])]),
 'shrub': dict(cards=(8, 2, 6, 10), size=.62, col=(.080, .096, .044), var=.22, shapes=[
   dict(stem=(6, .75, .035, 1.0), wob=.16, o=[B(3, .25, .7, .75, .04), B(3, .2, .7, .6, .0)]), dict(stem=(4, .40, .045, 1.5), wob=.14, o=[B(4, .30, .65, .60, .10), B(3, .2, .7, .6, .04)]), dict(stem=(9, 1.0, .03, .9), wob=.2, o=[B(3, .2, .8, .7, .0), B(2, .2, .7, .6, -.05)])]),
 'clump': dict(cards=(5, 6, 5, 8), size=3.6, col=(.066, .082, .032), var=.24, shapes=[dict(lobes=(19, 15, 5.0, .22), n=1100), dict(lobes=(15, 16, 5.8, .40), n=1050), dict(lobes=(23, 14, 4.4, .32), n=1150)]),
 'holm_oak': dict(cards=(6, 8, 6), size=1.25, col=(.050, .062, .032), var=.15, shapes=[
   dict(stem=(1, .08, .34, 2.4), wob=.08, o=[B(7, .60, .80, 1.35, .10, .12), B(5, .30, .7, .58, .04, .14), B(4, .15, .7, .5, .0)]), dict(stem=(3, .35, .20, 3.2), wob=.10, o=[B(4, .40, .70, .85, .08, .14), B(4, .30, .7, .60, .04, .14), B(4, .15, .7, .5, .0)]), dict(stem=(1, .2, .28, 3.4), wob=.12, o=[B(6, .50, .85, .95, .04, .16), B(4, .30, .8, .62, .02, .16), B(4, .15, .7, .5, -.03)])]),
 'broom': dict(cards=(9,), size=1.05, col=(.100, .128, .048), var=.18, shapes=[dict(sheaf=(26, .55, 1.5)), dict(sheaf=(18, .85, 1.1)), dict(sheaf=(34, .45, 1.9))]),
 'bramble': dict(cards=(10, 11, 10), size=.74, col=(.078, .098, .040), var=.24, shapes=[dict(arch=(26, 1.5, 1.0)), dict(arch=(34, 2.2, .75)), dict(arch=(22, 1.2, 1.45))]),
 'hedge': dict(cards=(8, 5, 15, 8), size=.66, col=(.092, .116, .046), var=.22, white=.22, shapes=[
   dict(stem=(8, .55, .035, 1.7), wob=.12, o=[B(4, .15, .7, .55, .10), B(3, .2, .7, .6, .04)]), dict(stem=(11, .8, .03, 1.4), wob=.14, o=[B(4, .15, .8, .6, .05), B(3, .2, .7, .6, .0)]), dict(stem=(6, .35, .045, 2.5), wob=.10, o=[B(5, .20, .6, .45, .14), B(3, .2, .7, .6, .06)])]),
}
ORDER = list(KIND)

def knot(P, r, seed, seg=24, rings=18):
    """an old olive trunk: strands that wind round each other, a hollow along one side, a flared foot"""
    rng = np.random.default_rng(seed); f, h1, h2, h3 = rng.random(4) * 6.28; tw = rng.choice((-1, 1)) * rng.uniform(1.6, 2.8); t = np.linspace(0, 1, rings); q = np.linspace(0, 1, len(P)); C = np.column_stack([np.interp(t, q, P[:, i]) for i in range(3)]); R = np.interp(t, q, r) * (1 + .16 * np.exp(-t / .12)) * (1 - .55 * np.clip((t - .93) / .07, 0, 1) ** 2); L = np.linalg.norm(P[-1] - P[0]); G = np.zeros((rings, seg + 1, 3)); U = np.zeros((rings, seg + 1, 2))
    for k in range(rings):
        d = unit(C[min(k + 1, rings - 1)] - C[max(k - 1, 0)]); a = unit(np.cross(d, (.31, .2, .93))); b = np.cross(d, a)
        for s in range(seg + 1):
            th = s / seg * 2 * np.pi; w = th + tw * t[k]; fade = 1 - .75 * t[k]; g = (w - f + np.pi) % (2 * np.pi) - np.pi; m = 1 + fade * (.17 * math.sin(3 * w + h1) + .13 * math.sin(5 * w + h2 + 2 * t[k]) + .07 * math.sin(8 * w + h3) + .10 * math.sin(7 * t[k] + h1)) - .58 * fade * math.exp(-(g / .36) ** 2) * (.35 + .65 * math.sin(np.pi * min(1, t[k] * 1.3 + .12))); G[k, s] = C[k] + (a * math.cos(th) + b * math.sin(th)) * R[k] * m; U[k, s] = (s / seg * 4, t[k] * L * 1.2)
    du = np.roll(G[:, :-1], -1, 1) - np.roll(G[:, :-1], 1, 1); du = np.concatenate([du, du[:, :1]], 1); dv = np.gradient(G, axis=0); N = unit(np.cross(du, dv)); o = unit(G - C[:, None]); N *= np.where((N * o).sum(2, keepdims=True) < 0, -1, 1); I = []
    for k in range(1, rings):
        for s in range(seg): e = (k - 1) * (seg + 1) + s; I += [(e, e + 1, e + seg + 1), (e + 1, e + seg + 2, e + seg + 1)]
    return G.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), np.array(I)

def grow(n, shape):
    K, s = KIND[n], KIND[n]['shapes'][shape]; rng = np.random.default_rng([1505, ORDER.index(n), shape]); G, bark = [], []        # G: place, axis, centre of its bough, size
    def limb(p, d, L, r, lv, od, cen):
        m = 6 if lv < 2 else 4; P = [p]; dirs = [d]; o = od[lv - 1] if lv else None; wob = s.get('wob', .1) if lv == 0 else o['wob']; up = .05 if lv == 0 else o['up']
        for k in range(m): d = unit(d + rng.normal(0, wob, 3) + (0, up, 0)); p = p + d * L / m; P.append(p); dirs.append(d)
        P = np.array(P); last = lv == len(od); end = r * (.45 if lv == 0 else .22)
        if r > .012: rr = np.linspace(r, end, m + 1); rr[0] *= 1.45 if lv == 0 else 1.15; bark.append(knot(P, rr, int(rng.integers(1 << 30)), *((24, 18) if lv == 0 else (9, 9))) if K.get('loose') and lv < 2 else T.tube(P, rr * (1 + rng.normal(0, .10 if lv == 0 else .03, m + 1)), 9 if lv == 0 else 6 if lv == 1 else 4))
        if last:
            q = K['size']; k = max(2, int(round(L / (q * K.get('step', .30)))))
            for i in range(k): t = .25 + .75 * (i + rng.random()) / k; e = min(m - 1, int(t * m)); c = P[e] + (P[e + 1] - P[e]) * (t * m - e); G.append((c, unit(dirs[e] + rng.normal(0, .55, 3)), cen, q * rng.uniform(.70, 1.2)))
            return
        o = od[lv]; g = rng.random() * 6.28; mid = P[m * 2 // 3]
        for i in range(o['n']):
            t = min(.999, o['at'] + (1 - o['at']) * (i + rng.random() * .8) / o['n']); e = min(m - 1, int(t * m)); c = P[e] + (P[e + 1] - P[e]) * (t * m - e); dd = dirs[e]; a = unit(np.cross(dd, (.31, .2, .93))); b = np.cross(dd, a); g += 2.4 + rng.normal(0, .5); w = o['ang'] * rng.uniform(.65, 1.25); nd = unit(dd * math.cos(w) + (a * math.cos(g) + b * math.sin(g)) * math.sin(w)); limb(c, nd, L * o['ratio'] * rng.uniform(.62, 1.28) * (1.15 - .35 * t), max(end, r * (1 - .6 * t)) * rng.uniform(.45, .70), lv + 1, od, mid if lv else c)
        if lv: limb(P[-1], dirs[-1], L * o['ratio'] * .8, end, lv + 1, od, mid)
    if 'stem' in s:
        n_, sp, r, L = s['stem']; a0 = rng.random() * 6.28
        for k in range(n_): a = a0 + k * 6.283 / n_ + rng.normal(0, .3); w = sp * rng.uniform(.6, 1.3); e = np.array([math.cos(a), 0, math.sin(a)]); limb(e * r * (.9 if n_ > 1 else 0) * (1 if r > .1 else 5) + (0, -.35, 0), unit(e * math.sin(w) + (0, math.cos(w), 0)), L * rng.uniform(.85, 1.2) + .35, r * rng.uniform(.8, 1.1), 0, s['o'], None)
    elif 'spire' in s:
        H, R, e, lump = s['spire']; ph = rng.random(9) * 6.28; bark.append(T.tube(np.array([[0, -.4, 0], [.05, H * .4, .03], [0, H * .8, 0]]), [.24, .14, .03], 7)); tops = [(0, 0, 1.)] if not s.get('split') else [(-.28, .1, 1.), (.38, -.15, .86)]
        for k in range(s['n']):
            body = k < .62 * s['n']
            if body or k % 6 == 0: bt, by, ba, br = rng.integers(len(tops)), rng.random() ** .9, rng.random() * 6.28, .93 if body else rng.uniform(.95, 1.28)      # a tuft: six cards on one shoot, the higher the farther out
            j = .3 if body else k % 6 / 5; tx, tz, th = tops[bt]; y = min(1., by + .055 * j + rng.normal(0, .008)); t = ba + rng.normal(0, .5 / 6); lm = br * (.90 + .16 * j) * (1 + lump * (math.sin(t * 2 + ph[0] + y * 5) + math.sin(t * 3 + ph[1] - y * 11) + math.sin(y * 23 + ph[2] + t)) * .8); r = R * math.sin(math.pi * min(1, y * .86 + .14) ** e) * lm * (s.get('open', 0) * rng.random() ** .5 + (1 - s.get('open', 0)) * rng.uniform(.72, 1.0)); o = np.array([math.cos(t), 0, math.sin(t)]); f = y * y; c = o * r + (tx * f, .04 * H + y * H * .92 * (1 if y < .55 else .55 / y + (1 - .55 / y) * th), tz * f); G.append((c, unit(o * (.30 if n == 'cypress' else .55) + (0, 1, 0) + rng.normal(0, .12, 3)), np.array([tx * f, c[1] - .5, tz * f]), (1 - .62 * y ** 5) * K['size'] * rng.uniform(.7, 1.2)))
    elif 'lobes' in s:
        n_, R, q, un = s['lobes']; L = []
        for k in range(n_ * 40):
            if len(L) == n_: break
            a, r = rng.random() * 6.28, R * math.sqrt(rng.random()); c = np.array([math.cos(a) * r, 0, math.sin(a) * r]); w = q * rng.uniform(1 - un, 1 + un)
            if all(np.hypot(*(c - l[0])[[0, 2]]) > .62 * (w + l[1]) for l in L): c[1] = w * rng.uniform(.95, 1.5) + 2; L.append((c, w))
        wt = np.array([l[1] ** 2 for l in L])
        for k in range(s['n']): c, w = L[rng.choice(len(L), p=wt / wt.sum())]; v = unit(rng.normal(0, 1, 3)); v[1] = v[1] if v[1] > -.2 else -v[1]; G.append((c + v * w * (1, .95, 1) * rng.uniform(.75, 1.08), unit(v + rng.normal(0, .5, 3) + (0, .3, 0)), c, K['size'] * rng.uniform(.6, 1.2)))
    elif 'sheaf' in s:
        n_, sp, H = s['sheaf']
        for k in range(n_ * 3): a = rng.random() * 6.28; w = min(1.0, abs(rng.normal(0, sp))); o = np.array([math.cos(a), 0, math.sin(a)]); d = unit(o * math.sin(w) + (0, math.cos(w), 0)); f = rng.choice([0, .3, .55]); G.append((o * rng.random() * .22 + d * H * f * rng.uniform(.7, 1.1), unit(d + rng.normal(0, .15, 3)), np.array([0, H * .25, 0]), K['size'] * H / 1.5 * rng.uniform(.6, 1.05)))
    else:
        n_, R, H = s['arch']
        for k in range(n_):                                                            # canes rise, bend over and root again: a mound
            a = rng.random() * 6.28; o = np.array([math.cos(a), 0, math.sin(a)]); r = R * rng.uniform(.4, 1.2); h = H * rng.uniform(.5, 1.25); f0 = rng.normal(0, .35 * R, 3) * (1, 0, 1); P = np.array([f0 + o * r * t + (0, 4 * h * t * (1 - t * .92) * .9 - .05, 0) for t in np.linspace(0, 1, 7)]); bark.append(T.tube(P, np.linspace(.011, .004, 7), 3))
            for i in range(15): t = rng.uniform(.06, 1) * 5.99; e = int(t); c = P[e] + (P[e + 1] - P[e]) * (t - e); G.append((c, unit(unit(P[e + 1] - P[e]) + rng.normal(0, .6, 3)), f0 * .5 + o * r * .4 + (0, h * .35, 0), K['size'] * rng.uniform(.7, 1.25)))
    if n in ('shrub', 'hedge'):                                                         # leaves down to the ground, as where no beast has browsed
        R = np.percentile([math.hypot(g[0][0], g[0][2]) for g in G], 75)
        for k in range(70 if n == 'hedge' else 40): a = rng.random() * 6.28; o = np.array([math.cos(a), 0, math.sin(a)]); G.append((o * R * rng.uniform(.35, 1.0) + (0, rng.uniform(.05, .8), 0), unit(o * .6 + (0, .7, 0) + rng.normal(0, .4, 3)), np.array([0, .4, 0]), K['size'] * rng.uniform(.8, 1.2)))
    if 'flat' in K:                                                                    # the umbrella: crowns pressed flat by light and wind
        y0 = K['flat'][0] * s['stem'][3]; fl = lambda v: np.where(v > y0, y0 + (v - y0) * K['flat'][1], v)
        G = [(np.array([c[0], float(fl(c[1])), c[2]]), ax, None if m is None else np.array([m[0], float(fl(m[1])), m[2]]), q) for c, ax, m, q in G]; bark = [(np.column_stack([b[0][:, 0], fl(b[0][:, 1]), b[0][:, 2]]), *b[1:]) for b in bark]
    C = np.array([g[0] for g in G]); cen = np.array([g[2] if g[2] is not None else g[0] for g in G]); CO = C.mean(0) - (0, .12 * np.ptp(C[:, 1]), 0); H = C[:, 1].max(); w = max(.35, .11 * H) if 'lobes' not in s else 3.
    d = C[None] - C[:, None]; r = np.linalg.norm(d, axis=2) + 1e-6; occ = (np.exp(-(r / (2.2 * w)) ** 2) * np.maximum(0, d[..., 1] / r + .25) * (r > .05)).sum(1); occ = occ / np.percentile(occ, 92); inner = np.clip(1.12 - .62 * occ, .42, 1.12)                # leaves above and around take the light
    P, N, U, I, TT = [], [], [], [], []; b0 = 0; wc = [rng.random(3) * 6 for _ in range(1)][0]
    def quad(c, ax, z, q, card, tint, out, flat=False):
        nonlocal b0; z = z - ax * (z @ ax); z = unit(z); x = np.cross(ax, z); u0, v0 = (card % 4) / 4, (card // 4) / 4; e = .0025
        for a, b, uu, vv in ((-.5, -.12, 0, 1), (.5, -.12, 1, 1), (.5, .88, 1, 0), (-.5, .88, 0, 0)): P.append(c + x * a * q + ax * b * q - z * (.10 * q * (abs(a) * 2) ** 2)); N.append(unit(out * .75 + z * .35 + x * a * .7)); U.append((u0 + e + uu * (.25 - 2 * e), v0 + e + vv * (.25 - 2 * e))); TT.append(tint)
        I.extend([(b0, b0 + 1, b0 + 2), (b0, b0 + 2, b0 + 3)]); b0 += 4
    for k, (c, ax, _, q) in enumerate(G):
        out = unit(unit(C[k] - cen[k] + 1e-3) * .55 + unit(C[k] - CO) * .65 + (0, .12, 0)); 
        if K.get('hang'): ax = unit(ax * .35 + out * .25 + (0, -1.0 * K['hang'], 0))
        elif K.get('loose'): ax = unit(ax * .55 + out * .35 + rng.normal(0, .42, 3) + (0, -.12, 0))                # sprays lie every way and hang a little, they do not stand out like feathers
        elif 'spire' not in s and 'sheaf' not in s: ax = unit(ax * .8 + out * .55)
        card = K['cards'][rng.integers(len(K['cards']))]; bl = math.sin(c[0] * 2.1 + wc[0]) + math.sin(c[2] * 2.3 + wc[1]) + math.sin(c[1] * 2.7 + wc[2]); col = np.array(K['col']) * (1 + rng.normal(0, K['var'])) * (1 + .10 * bl) * (1 + rng.normal(0, .05, 3))
        if rng.random() < K.get('back', 0): col = col * (1.40, 1.38, 1.50)
        if 'white' in K: card = 14 if bl > 1.2 and rng.random() < .75 else card
        if card >= 14 and n != 'fruit_blossom': col = np.array([.30, .30, .24]) if card == 14 else np.array([.14, .16, .08])
        quad(c, ax, out + rng.normal(0, .55, 3), q, card, col / MEAN[card] * inner[k], out)
    if 'vine' in K:                                                                    # two sagging festoons to the next tree
        for sd in (-.16, .16):
            for k in range(11): f = (k + rng.random()) / 11; c = np.array([f * K['vine'], 2.0 - .75 * math.sin(math.pi * f) + rng.normal(0, .06), sd]); quad(c, unit(np.array([rng.normal(0, .5), -.7 if k % 2 else .8, rng.normal(0, .4)])), np.array([rng.normal(0, .3), .2, 1. if sd > 0 else -1.]), .5, 10 if k % 3 else 8, np.array(K['col']) / MEAN[10 if k % 3 else 8] * rng.uniform(.8, 1.2), np.array([0, 1., 0]))
        bark.append(T.tube(np.array([[0, 1.9, 0], [K['vine'] / 2, 1.25, 0], [K['vine'], 1.9, 0]]), [.02, .015, .02], 4))
    leaf = (np.array(P, np.float32), np.array(N, np.float32), np.array(U, np.float32), np.array(I), np.array(TT, np.float32)); q = [[], [], [], []]; o = 0
    for p, nn, u, i in bark: q[0].append(p); q[1].append(nn); q[2].append(u); q[3].append(i + o); o += len(p)
    return leaf, [np.concatenate(v) for v in q] if bark else None

# ---- meadow: eight strips of turf, 1 m wide and half a metre high, seen from the side, put together from scanned grasses and herbs
def meadow():
    keep, T.PH = T.PH, '/home/user/data/surface/ph'; rng = np.random.default_rng(1505); C2 = 1024; bark = np.full((1, 1, 3), 1., np.float32); A = np.zeros((4 * C2 // 2, 2 * C2, 3)); NN = np.zeros_like(A); AL = np.zeros(A.shape[:2])
    def all_(n, lo=.04): S = {}; [S.setdefault(m['mesh'], []).append(m) for m in T.load(n)]; out = []; [out.append(G) for G in S.values() if max(m['p'][:, 1].max() for m in G) > lo]; return out
    def raw(G):
        for m in G: m['q'] = m['p'] - (np.mean(m['p'][:, 0]) * .5, 0, np.mean(m['p'][:, 2]) * .5); lum = m['c'].max(2).astype(np.float32); m['al'] = lum if (lum < .004).mean() > .03 else one
        return G
    g1, g2, be, da, ce, ne, we = ([raw(G) for G in all_(n, lo)] for n, lo in (('grass_medium_01', .10), ('grass_medium_02', .1), ('grass_bermuda_01', .09), ('dandelion_01', .04), ('celandine_01', .05), ('nettle_plant', .1), ('weed_plant_02', .03)))
    def strip(k, what, blooms=()):
        C = Card(C2, 3)
        for S, n, sc, tint, var in what:
            for i in range(n): x = rng.uniform(-.44, .44); z = rng.uniform(-.25, .25); C.sprig(S[rng.integers(len(S))], (x, .015 + (.25 - z) * .05), rng.normal(0, .12), sc * rng.uniform(.65, 1.2) * (1 - .5 * abs(x) ** 2), rng.random() * 6.28, .16, np.array(tint) * rng.uniform(1 - var, 1 + var) * (1 + rng.normal(0, .06, 3)), z)
        for n, rad, col, hi in blooms:
            for i in range(n): x = rng.uniform(-.40, .40); y = hi * rng.uniform(.55, 1.1); b = rng.normal(0, .04); C.stem([(x - b, .01, .2), (x - b * .4, y * .5, .22), (x, y, .24)], [.0022, .0018, .0014], bark, (.09, .13, .04)); flower(C, x, y, rad * rng.uniform(.8, 1.2), rng, col, 6)
        a, b, c = C.done(); y, x = (k // 2) * C2 // 2, (k % 2) * C2; h = C2 // 2; A[y:y + h, x:x + C2] = a[h:]; NN[y:y + h, x:x + C2] = b[h:]; AL[y:y + h, x:x + C2] = c[h:]; print('strip', k, 'cover %.2f' % c[h:].mean(), 'mean', a[h:][c[h:] > .5].mean(0).round(3), flush=True)
    G, Y = (1, 1, 1), (1.45, 1.24, .98)
    strip(0, [(g1, 34, 1.15, G, .25), (g2, 14, .9, G, .25), (we, 6, 1., G, .2)], [(2, .010, (.58, .42, .03), .13), (4, .007, (.70, .70, .66), .10)])          # grazed turf with dandelion and daisy
    strip(1, [(g2, 40, 1.45, G, .28), (g1, 22, 1.5, (1.1, 1.05, .9), .25), (be, 16, 1.9, (1.5, 1.3, .9), .2)])                                              # grass left standing
    strip(2, [(g2, 24, 1.2, G, .25), (g1, 24, 1.3, G, .25), (da, 5, 1.2, G, .2)], [(2, .017, (.42, .030, .014), .27), (5, .010, (.70, .69, .62), .22), (4, .008, (.24, .10, .42), .22)])   # poppy, ox-eye, vetch
    strip(3, [(g2, 30, 1.35, Y, .25), (be, 34, 2.2, Y, .25), (g1, 12, 1.1, (1.5, 1.3, .9), .3)])                                                            # last year's dry stalks
    strip(4, [(g1[2:6] or g1, 60, 1.35, (.85, 1.05, .9), .2)])                                                                                               # young wheat
    strip(5, [(ne, 26, 2.1, G, .25), (we, 10, 1.6, G, .25), (g2, 12, 1.2, G, .25)])                                                                         # nettles and docks at the foot of walls
    strip(6, [(ce, 20, 1.3, G, .25), (g1, 14, .9, G, .25)], [(4, .010, (.66, .50, .03), .12), (4, .011, (.20, .16, .50), .15)])        # celandine, periwinkle
    strip(7, [(ce, 14, 1.7, (.8, .85, .8), .3), (ne, 9, 1.5, (.9, .9, .85), .3), (be, 14, 1.8, Y, .25), (g2, 8, 1.1, G, .3)]); T.PH = keep; T.save('meadow', A, NN, AL)

FN, VIEWS = 128, [(a, e) for e in (12, 50) for a in range(8)]
def far(M):
    A = np.zeros((len(M) * FN, 16 * FN, 3)); NN = np.zeros_like(A); AL = np.zeros(A.shape[:2]); z = np.load(WORK); sheet, sa = z['A'].astype(np.float32), z['a'].astype(np.float32); bt = np.full((1, 1, 3), 1., np.float32); info = []
    for k, (n, sh, leaf, bark) in enumerate(M):
        p = leaf[0]; r = (np.hypot(p[:, 0], p[:, 2]).max() if 'vine' not in KIND[n] else 5.9) * 1.02; h = p[:, 1].max() * 1.02; half = max(r, h * .5); sx = max(.08, r / half) if r / half < .75 else 1.; info.append((float(half), float(h), float(sx)))      # sx: slender trees fill the width of their cell
        for j, (a, e) in enumerate(VIEWS):
            t = a / 8 * 2 * np.pi; el = math.radians(e); f = np.array([math.sin(t) * math.cos(el), math.sin(el), math.cos(t) * math.cos(el)]); x = np.array([math.cos(t), 0, -math.sin(t)]); y = np.cross(f, x); ss = 5; zb, col, nor, cov = T.frame(FN, ss); m = FN * ss
            for (P, N, U, I, tt), tx, al, cu in ((leaf, sheet, sa, .42),) + ((((*bark, np.tile(np.array([[.115, .095, .075]], np.float32), (len(bark[0]), 1))), bt, one, 0.),) if bark is not None else ()):
                d = P - (0, h * .5, 0); T.raster(np.column_stack([(d @ x / (2 * half * sx) + .5) * m, (.5 - d @ y / (2 * half)) * m, d @ f]).astype(np.float64), np.column_stack([N @ x, N @ y, N @ f]).astype(np.float32), U.astype(np.float32), I, tx, al, tt, zb, col, nor, cov, cu)
            C, N_, c = T.down(col, nor / np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-4), cov, ss); Y, X = k * FN, j * FN; A[Y:Y + FN, X:X + FN] = C; NN[Y:Y + FN, X:X + FN] = N_; AL[Y:Y + FN, X:X + FN] = c
        print(n, sh, 'cards', len(leaf[0]) // 4, 'bark', 0 if bark is None else len(bark[3]), 'half %.1f high %.1f cover %.2f' % (half, h, AL[k * FN:(k + 1) * FN].mean()), flush=True)
    T.save('far', A, NN, np.clip(AL * 1.2, 0, 1)); return info

if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('meadow', 'all'): meadow()
    if what == 'meadow': sys.exit()
    if what != 'mesh': cards(what == 'olive')
    if what in ('cards', 'olive'): sys.exit()
    z = np.load(WORK); MEAN = []
    for k in range(16): y, x = (k // 4) * CN, (k % 4) * CN; m = z['a'][y:y + CN, x:x + CN] > .5; MEAN.append(np.maximum(z['A'][y:y + CN, x:x + CN][m].mean(0), .012))
    M = [(n, s, *grow(n, s)) for n in ORDER for s in range(3)]; info = far(M); blob = b''; J = dict(order=ORDER, shapes=3, views=8, heights=[12, 50], cell=FN, meshes=[]); r = lambda a, t: a.astype(t).tobytes()
    for (n, s, leaf, bark), (half, h, sx) in zip(M, info):
        e = dict(half=half, h=h, sx=sx)
        for nm, g in (('leaf', leaf), ('bark', bark)):
            if g is None: continue
            P, N, U, I = g[:4]; at = len(blob); assert len(P) < 65536 and np.abs(P).max() < 65; blob += r(np.round(P * 500), '<i2') + r(np.clip(unit(N) * 127, -127, 127), 'i1'); blob += b'\0' * (-len(blob) % 2) + r(np.round(U * 4096), '<i2') + r(I, '<u2')
            if nm == 'leaf': blob += r(np.clip(g[4] * 42, 0, 255), 'u1')
            blob += b'\0' * (-len(blob) % 2); e[nm] = [at, len(P), len(I)]
        J['meshes'].append(e)
    z = gzip.compress(blob, 9, mtime=0); open(f'{OUT}/plants.bin', 'wb').write(z); json.dump(J, open(f'{OUT}/plants.json', 'w'), separators=(',', ':')); os.system(f'ls -la {OUT}')
