"""What a working day has done to each person: which sleeve is pushed up, which side of the skirt is tucked into the belt, an open neck with the shirt pulled through and its lace hanging, uneven hems with loose threads; and the soil of his trade. Nothing here is solved again: the cloth is laid in another way on the movement that is there (fine.py), and the soil is a picture, <name>_d.webp: colour of the soil (sRGB) and, in the fourth channel, how much of the cloth it covers."""
import numpy as np; from core import noise
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
# push: sleeves pushed up, left and right, metres; tuck: (side, metres) a skirt or gown drawn up under the belt; slit: metres the neck stands open; work: how hard the day is, 0..1; soil: what the trade leaves; hang: things at the belt (angle from the front, kind); skin: more or less of sunburn, pock marks, scars; cap: turned and tilted, degrees
LOOK = dict(
    vanni=dict(push=(.11, .035), slit=.085, work=.8, soil='grease wood', hang=[(70, 'rag'), (105, 'knife')], cap=(5, .12), burn=.5, scar=1),
    gio=dict(push=(.05, .13), slit=.06, tuck=(1, .10), work=.9, soil='blood grease', hang=[(-75, 'rag'), (-105, 'knife'), (60, 'keys')], cap=(-5, -.16), burn=.9, pock=.5),
    cecco=dict(push=(.03, .09), slit=.08, work=1., soil='lime dust', hang=[(85, 'rag')], burn=1., scar=1), ciuto=dict(push=(.06, .0), slit=.085, work=1., soil='soot', hang=[(-80, 'rag'), (100, 'knife')], cap=(6, -.14), burn=.7, scar=2),
    nannina=dict(tuck=(-1, .13), work=.85, soil='flour', hang=[(80, 'rag')], burn=.7), mea=dict(tuck=(1, .15), work=.9, soil='grease wood', hang=[(-80, 'keys')], burn=.6, pock=.3), ginevra=dict(tuck=(1, .05), work=.25, soil='', hang=[(70, 'keys')], burn=.15),
    lorenzo=dict(slit=.0, work=.25, soil='ink', hang=[(-65, 'keys')], cap=(-3, .10), burn=.25, pock=.6), tommaso=dict(push=(.0, .05), slit=.05, work=.4, soil='ink', hang=[(75, 'knife')], burn=.4), bono=dict(work=.15, soil='ink', cap=(3, -.06), burn=.15),
    monna=dict(tuck=(-1, .10), work=.7, soil='grease', hang=[(75, 'keys')], burn=.4), lucrezia=dict(work=.1, soil='', burn=.05), nanni=dict(push=(.07, .0), slit=.085, work=.95, soil='wood lime', hang=[(-80, 'rag')], burn=.6, pock=.4), piero=dict(slit=.05, work=.2, soil='', hang=[(95, 'knife')], cap=(5, .14), burn=.3),
    prete=dict(work=.14, soil='', burn=.25), canonico=dict(work=.10, soil='', burn=.15),
    bartolo=dict(push=(.0, .04), tuck=(1, .11), slit=.05, work=.6, soil='grease', hang=[(-70, 'rag')], cap=(4, -.12), burn=.8, scar=1), sandra=dict(tuck=(1, .07), work=.5, soil='flour', hang=[(-75, 'keys')], burn=.3), caterina=dict(work=.3, soil='', hang=[], burn=.2),
    beppe=dict(push=(.09, .03), slit=.085, work=1., soil='flour dust', hang=[(-70, 'rag')], burn=1., scar=1), nello=dict(push=(.12, .05), slit=.08, work=1., soil='dust earth', hang=[(75, 'rag'), (-100, 'knife')], cap=(5, .1), burn=1.1, pock=.4), tessa=dict(tuck=(-1, .12), work=.75, soil='grease wood', hang=[(70, 'rag')], burn=.7),
    matteo=dict(slit=.08, work=1., soil='woad', hang=[(80, 'rag')], cap=(-4, .14), burn=.6), berto=dict(slit=.06, work=1., soil='blood', hang=[(85, 'rag'), (-90, 'knife')], burn=.5), agnola=dict(tuck=(1, .14), work=.95, soil='dust earth', hang=[(-75, 'rag')], burn=1.), lapa=dict(tuck=(-1, .13), work=.95, soil='dust earth', burn=1., scar=1),
    meo=dict(work=1., soil='earth dust', burn=1., pock=.8, scar=2), maso=dict(slit=.08, work=1., soil='soot', hang=[(-80, 'rag')], burn=.6, scar=2), bindo=dict(slit=.07, work=1., soil='grease flour', hang=[(80, 'rag')], burn=.5), tano=dict(slit=.06, tuck=(1, .09), work=.9, soil='dust', hang=[(75, 'rag')], burn=.9), duccio=dict(work=.5, soil='grease', burn=.5), nora=dict(work=.7, soil='dust', hang=[(70, 'keys')], burn=.5), neri=dict(work=.35, soil='ink', burn=.2), antonio=dict(work=.7, soil='dust grease', burn=.6), domenico=dict(work=.5, soil='dust', burn=.3))
LIN = lambda *c: np.array(c, float)
STUFF = dict(mud=LIN(.105, .072, .043), dust=LIN(.34, .275, .195), grease=LIN(.030, .022, .014), sweat=LIN(.060, .046, .030), salt=LIN(.52, .48, .40), flour=LIN(.74, .70, .62), blood=LIN(.085, .012, .008), woad=LIN(.016, .032, .075), soot=LIN(.012, .010, .009), lime=LIN(.66, .63, .56), wood=LIN(.20, .115, .050), ink=LIN(.012, .010, .012), earth=LIN(.16, .095, .050))
def look(who):
    """a second body has the habits of the first, mirrored and in another measure"""
    b = who.rstrip('2'); L = dict(LOOK.get(b, dict(work=.6, soil='dust')))
    if who != b:
        r = np.random.default_rng(sum(ord(c) * (i + 5) for i, c in enumerate(who))); k = r.uniform(.6, 1.25)
        if 'push' in L: L['push'] = tuple(round(x * k, 3) for x in L['push'][::-1])
        if 'tuck' in L: L['tuck'] = (-L['tuck'][0], min(.15, L['tuck'][1] * k))
        L['hang'] = [(-a, k_) for a, k_ in L.get('hang', [])]; L['cap'] = tuple(-x for x in L.get('cap', (0, 0))); L['burn'] = L.get('burn', .5) * k; L['pock'] = float(r.choice([0, 0, .5, .9])); L['scar'] = int(r.integers(0, 3))
    return L
def half(g, c):
    """half the width of a panel at each height of the pattern"""
    u = g.uv[np.unique(g.T[g.pid[g.T[:, 0]] == c])]; lo, hi = u[:, 1].min(), u[:, 1].max(); n = max(4, int((hi - lo) / .03)); b = np.clip(((u[:, 1] - lo) / (hi - lo) * n).astype(int), 0, n - 1); w = np.zeros(n); np.maximum.at(w, b, np.abs(u[:, 0])); x = lo + (np.arange(n) + .5) / n * (hi - lo); ok = w > 0; return lambda v: np.interp(v, x[ok], w[ok])
def pulls(x, y, H, seed, side):
    """the few big folds that hang from the place where the skirt is caught under the belt: x sideways, y down from there -> metres outwards. No two alike: some break, some fork, all die out"""
    r = np.random.default_rng(seed); R = np.hypot(x, y) + 1e-6; th = np.arctan2(x, y); o = np.zeros(len(x)); a = -1.15 * 1 + r.uniform(0, .2); n = np.c_[x, y, x * 0 + seed % 50]; wa = noise(n, 5, 2, seed=3) * .22; lump = .75 + .9 * noise(n, 11, 2, seed=4)
    while a < 1.2:
        lenf = r.uniform(.12, .46) * (1. if r.random() > .25 else .5); A = r.uniform(.006, .017) * min(1, H / .10); wd = r.uniform(.010, .021) * (1 + 1.1 * R); d = (th + wa - a + r.uniform(-.25, .25) * R) * np.minimum(R, .30); f = sm(.015, .07, R) * sm(1.25 * lenf, .45 * lenf, R) * np.clip(lump, .15, 1.5); o += A * f * (np.exp(-(d / wd) ** 2) - .35 * np.exp(-((d - 1.9 * wd) / (1.2 * wd)) ** 2))
        if r.random() < .35: b = r.uniform(.10, .22); o += .55 * A * sm(.5 * lenf, .9 * lenf, R) * sm(1.7 * lenf, 1.1 * lenf, R) * np.exp(-(((th + wa - a - b) * np.minimum(R, .3)) / wd) ** 2)
        a += r.choice([.20, .32, .55, .75], p=[.25, .35, .25, .15]) * r.uniform(.8, 1.2)
    return o * (y > -.01)
def lay(s, w, g, uv, pid):
    """where on the solved cloth each point of the pattern is laid, and how much the cloth is heaped there (0..1)"""
    L = look(s.who); o = uv.copy(); rest = uv.copy(); pull = np.zeros(len(uv)); heap = np.zeros(len(uv)); static = w.get('static'); bp = w.get('belt'); yb = float(np.median(g.uvp[bp][:, 1])) if bp is not None and bp.any() else None
    if static or s.who in getattr(s, 'nolay', ()): return o, heap, rest, pull
    for c, pa in enumerate(g.panels):
        m = pid == c; nm = pa.name
        if not m.any(): continue
        u, v = uv[m].T; v2 = v.copy(); hw = half(g, c)
        if getattr(g, 'heavy', False): pass
        elif nm[0] == 's' and nm[-1] in 'LR' and 'push' in L:
            p = L['push']['LR'.index(nm[-1])]; La = v.max()
            if p > .01: z = min(3.3 * p, .30); v0 = La - z; v2 = np.where(v > v0, v0 + (v - v0) * (z - p) / z, v); heap[m] = sm(v0 - .02, v0 + .04, v) * min(1, p / .08)
        elif nm[0] in 'fbk' and 'tuck' in L:
            e, H = L['tuck']; H = min(H, .17); top = yb if yb is not None else v.max() if nm[0] == 'k' else None; wd = hw(v.min()); u0 = e * .42 * wd
            if top is not None and top - v.min() > .45 and (nm[:1] == 'f' or nm[0] == 'k' and nm[-1] not in 'bB'): h = H * (.72 + .4 * noise(np.c_[u, v * .4, v * 0 + c], 7, 2, seed=s.seed + 73)) * np.exp(-((u - u0) / max(.085, .24 * wd)) ** 2) * sm(0, .36, top - v) * sm(1., .86, np.abs(u) / np.maximum(hw(v), 1e-3)); v2 = v + h; heap[m] = .22 * np.clip(h / .10, 0, 1) * sm(.14, .03, top - v); rest[m, 1] = v2; pull[m] = pulls(u - u0, top - .012 - v, H, s.seed + 17 * c, -e)
        # a hem is never level
        if nm[0] in 'fbk': lo = v.min(); k = sm(.16, .0, v - lo); q = np.c_[u, np.zeros_like(u) + c * 3.3, np.zeros_like(u)]; v2 = v2 + k * (.014 * noise(q, 2.6, 2, seed=s.seed + 71) + .005 * noise(q, 14, 2, seed=s.seed + 72)) * (.4 + .9 * L['work'])
        o[m] = np.c_[u * hw(v2) / np.maximum(hw(v), 1e-3), np.clip(v2, v.min(), v.max())]
    return o, heap, rest, pull
def opened(s, w, g):
    """the front of the neck is unlaced: triangles and uv of the pattern with a slit, and what is needed for the lace"""
    L = look(s.who); d = L.get('slit', 0); T, uv = g.T, g.uv.copy(); f = [i for i, p in enumerate(g.panels) if p.name == 'f']
    if not d or w.get('static') or not f or w.get('name') == 'shirt' or not any(p.name == 'shift' for p in s.parts): return T, uv, None
    hv = getattr(g, 'heavy', False); d = d * (.7 if hv else 1); m = (g.pid == f[0]) & (np.abs(uv[:, 0]) < .012); y1 = uv[m, 1].max(); lean = .010 * (1 if s.seed % 2 else -1); hw = lambda v: (.017 if hv else .0265) * np.clip((v - (y1 - d)) / d, 0, 1.2) ** .75; mid = lambda v: lean * (v - y1) / d; c = uv[T].mean(1); cut = (g.pid[T[:, 0]] == f[0]) & (np.abs(c[:, 0] - mid(c[:, 1])) < hw(c[:, 1])) & (c[:, 1] > y1 - d); T = T[~cut]
    near = np.intersect1d(np.unique(g.T[cut]), np.unique(T)); near = near[uv[near, 1] > y1 - d]; e = np.sign(uv[near, 0] - mid(uv[near, 1])); uv[near, 0] = np.where(np.abs(uv[near, 0] - mid(uv[near, 1])) < .016, mid(uv[near, 1]) + np.where(e == 0, 1, e) * hw(uv[near, 1]), uv[near, 0]); return T, uv, dict(pid=f[0], y1=y1, d=d, hw=hw, mid=mid)
def extras(s, w, g, f, where, slit):
    """loose threads at hems and cuffs and the lace of the neck: thin strips that hang on the cloth"""
    L = look(s.who); r = np.random.default_rng(s.seed + 5); sg = {}
    for c in range(len(g.panels)): t = g.T[g.pid[g.T[:, 0]] == c]; a, b = g.uv[t[:, 1]] - g.uv[t[:, 0]], g.uv[t[:, 2]] - g.uv[t[:, 0]]; sg[c] = np.sign((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()) or 1.
    H, O, U, T, kind = [], [], [], [], []; n = 0
    def strip(hosts, pid, off, wide, k):
        """hosts: (m, 2) places on the pattern; off: (m, 3) away from there: outwards, along u, along v"""
        nonlocal n; m = len(hosts); d = np.gradient(np.asarray(hosts) + np.asarray(off)[:, 1:], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; q = np.c_[-d[:, 1], d[:, 0]] * wide / 2; h = np.r_[hosts, hosts]; o = np.r_[np.c_[off[:, 0], off[:, 1:] + q], np.c_[off[:, 0] * 1.05, off[:, 1:] - q]]; H.append(h); O.append(np.c_[o[:, 0], o[:, 1], o[:, 2] * sg[pid]]); U.append(h + o[:, 1:]); kind.append((pid, k, 2 * m)); i = np.arange(m - 1); T.append(np.r_[np.c_[i, i + 1, i + m], np.c_[i + 1, i + m + 1, i + m]] + n); n += 2 * m
    if not w.get('static') and w.get('name') != 'shirt':
        for c, pa in enumerate(g.panels):
            b = [e for e in g.border if True]; i = np.unique([x for e in b for x in e]); q = np.where(np.isin(g.pt, i) & (g.pid == c))[0]; sleeve = pa.name[0] == 's' and pa.name[-1] in 'LR'
            if pa.name[0] not in 'fbks' or not len(q): continue
            v = g.uv[q, 1]; end = q[(v > v.max() - .012)] if sleeve else q[v < v.min() + .03]; ds = -1. if not sleeve else 1.
            if not len(end): continue
            for _ in range(0 if getattr(g, 'heavy', False) else r.poisson((9 if sleeve else 26) * L['work'] ** 1.3)):
                p0 = g.uv[r.choice(end)] + [r.uniform(-.006, .006), -ds * .002]; l = r.uniform(.006, .030) * r.uniform(.5, 1.2); t = np.linspace(0, 1, 5); wv = r.normal(0, .35) * l; off = np.c_[.002 + .004 * t * r.random(), wv * np.sin(t * r.uniform(1.5, 5)), ds * l * t]; strip(np.tile(p0, (5, 1)), c, off, .0011, 0)
    if slit:
        y1, d = slit['y1'], slit['d']; ys = y1 - d * np.linspace(.94, .30, 4); k = []
        for j, y in enumerate(ys): e = 1 if j % 2 else -1; k.append([slit['mid'](y) + e * (slit['hw'](y) + .007), y]); k.append([slit['mid'](y) - e * (slit['hw'](y) + .007), y + .005])
        k = np.array(k[::1]); t = np.linspace(0, len(k) - 1, 34); q = np.c_[np.interp(t, np.arange(len(k)), k[:, 0]), np.interp(t, np.arange(len(k)), k[:, 1])]; strip(q, slit['pid'], np.c_[.0032 + .0016 * np.sin(t * 3.1), q * 0], .0034, 1)
        for e, l in ((1, r.uniform(.07, .12)), (-1, r.uniform(.10, .17))): t = np.linspace(0, 1, 16); y = ys[-1] + .005; q = np.c_[slit['mid'](y) + e * (slit['hw'](y) + .006) + e * .018 * t + .007 * np.sin(t * 5 + e), y - l * t]; strip(q, slit['pid'], np.c_[.0040 + .0030 * np.sin(t * np.pi), q * 0], .0034, 1)
    if not n: return
    H, O, U, T = map(np.concatenate, (H, O, U, T)); pid = np.concatenate([np.full(m, c) for c, _, m in kind]); ci, cb = where(H, pid); k0, n0 = len(f.uv), f.n; f.ci = np.r_[f.ci, ci]; f.cb = np.r_[f.cb, cb]; f.off = np.r_[f.off, O]; f.uv = np.r_[f.uv, U]; f.pt = np.r_[f.pt, n0 + np.arange(n)]; f.T = np.r_[f.T, T + k0]; f.TP = f.pt[f.T]; f.pid = np.r_[f.pid, np.full(n, 99)]; f.n = n0 + n; f.uvp = np.r_[f.uvp, U]; f.strip = np.r_[np.full(k0, -1), np.concatenate([np.full(m, k) for _, k, m in kind])]
# ---- the soil
def soil(s, u, pid, X, N, ds, dh, sleeve, over, belt, fab, px, seed):
    """u: metres on the pattern, X, N: where it is on the body, ds, dh: way to seam and hem, sleeve: -1 or way from the cuff, belt: height of the belt or None -> colour (linear) and cover 0..1"""
    L = look(s.who); k = L['work']; n = len(u); P = np.c_[u, np.full(n, pid * 1.7 + seed * .1 + over * 9)]; a, b, c = (noise(P, f, 3, seed=seed + i) * 1.5 for i, f in enumerate((6, 19, 70))); d = noise(P, 190, 2, seed=seed + 4) * 1.5; col = np.tile(STUFF['dust'], (n, 1)); al = np.zeros(n); y = X[:, 1]; front = sm(.1, .8, N[:, 2]); up = np.clip(N[:, 1], 0, 1); body = sleeve < 0; has = L.get('soil', '').split()
    def put(what, m, most=.95):
        nonlocal col, al
        q = np.clip(m, 0, most); o = q + al * (1 - q); col = np.where(o[:, None] > 1e-4, (STUFF[what] * q[:, None] * (1 + .22 * a[:, None] + .12 * c[:, None]) + col * (al * (1 - q))[:, None]) / np.maximum(o, 1e-4)[:, None], col); al = o
    low = y if not over else y; reach = (.10 + .17 * k) * (1 + .55 * a + .25 * b)
    put('dust', (.10 + .42 * k) * sm(.62, .05, low + .10 * a) * (.55 + .45 * b + .35 * c) * (body | (y < .6)) + .10 * k * up * (.5 + b))
    put('mud', (.35 + .55 * k) * sm(reach, reach * .35, low) * (.80 + .35 * b + .2 * c) * body)
    wet = sm(reach * .62, reach * .2, low) * body; put('grease', .34 * wet * (.5 + k))
    # hands wiped on belly and hips, grease at cuff, neck and along the belt
    if belt is not None: put('grease', (.12 + .40 * k) * np.exp(-((y - belt + .13) / .12) ** 2) * sm(-.15, .75, front * .9 + .9 * a + .25 * b - .25) * body); put('grease', .30 * k * np.exp(-((y - belt) / .020) ** 2) * (.7 + .5 * b) * body)
    if not body.all(): put('grease', (.20 + .48 * k) * sm(.085, .0, sleeve + .025 * b) * (.8 + .4 * c) * ~body); put('dust', .22 * k * sm(.45, .1, np.abs(sleeve - .25) * 3 + .3 * a) * ~body)
    neck = s.sk.H['neck']; r = np.linalg.norm((X - neck) * [1, 1.15, 1], axis=1); put('sweat', (.16 + .38 * k) * sm(.19, .075, r + .030 * a) * (.85 + .3 * c)); sh = np.minimum(*(np.linalg.norm(X - s.sk.H['uarm' + e] + [0, .105, 0], axis=1) for e in 'LR')); ring = .085 + .035 * k + .030 * a + .012 * b
    if not over: put('sweat', .50 * k * sm(ring, ring * .72, sh)); put('salt', .13 * k * np.exp(-((sh - ring) / .007) ** 2) * sm(-.3, .7, a + .6 * b)); bk = np.linalg.norm((X - s.sk.H['spine3'] - [0, -.03, -.16]) * [1.25, .62, 1], axis=1) + .05 * a; put('sweat', .42 * k * sm(.15, .07, bk) * sm(0, -.5, N[:, 2])); put('salt', .10 * k * np.exp(-((bk - .15 - .02 * b) / .011) ** 2) * sm(0, -.5, N[:, 2]) * sm(-.2, .8, b + .5 * c))
    mid = np.exp(-((y - (belt or 1.) + .10) / (.26 if over else .17)) ** 2) * front; hand = sm(.16, .0, sleeve) * ~body
    for w in has:
        m = (mid * (1. if over else .55) + 1.1 * hand) * (1 if k > .2 else .5)
        if w == 'flour': put(w, .34 * m * sm(-.5, 1.4, a * .6 + .8 * b + .6 * c + .6 * d)); put(w, .16 * up * sm(.2, 1, b + c))
        elif w in ('soot', 'wood'): put(w, .62 * m * sm(-.3, .8, a + .7 * b)); put(w, .16 * sm(-.2, .9, b + .6 * c))
        elif w == 'lime': put(w, .55 * m * sm(-.1, .9, a + b + .5 * c)); put(w, .5 * (np.abs(d) > .95) * sm(.0, .8, a + .4))
        elif w in ('dust', 'earth'): put(w, .34 * sm(-.3, 1., a + .6 * b) * (.5 + .5 * front)); knee = np.minimum(*(np.linalg.norm((X - s.sk.H['calf' + e]) * [1, .8, .6], axis=1) for e in 'LR')); put('earth', .6 * sm(.13, .05, knee + .03 * a) * front)
        elif w == 'blood' and (over or hand.any()): put(w, .72 * m * sm(.25, .55, a + .55 * b)); put(w, .35 * m * sm(-.2, .5, a + .5 * b))
        elif w == 'woad': put(w, .62 * m * sm(-.1, .7, a + .6 * b)); put(w, .5 * sm(.35, .05, y - .25 + .2 * a) * body * sm(0, .6, b + .3))
    return np.clip(col, 0, 1), np.clip(al, 0, .97)
def spots(s, im, ch, pos, px, S):
    """drops: mud thrown up from the street, and what the trade spills; drawn one by one, no two alike. im: (S, S, 4) linear colour and cover"""
    L = look(s.who); k = L['work']; r = np.random.default_rng(s.seed + 77); has = L.get('soil', '').split()
    def drop(x, y, R, what, a, long=1.):
        q = int(R * 2.6 * long) + 2; x0, y0 = max(0, int(x) - q), max(0, int(y) - q); X, Y = np.meshgrid(np.arange(x0, min(S, int(x) + q)), np.arange(y0, min(S, int(y) + q)))
        if not X.size: return
        an = np.arctan2(Y - y, X - x); d = np.hypot(X - x, (Y - y) / long) / R; f = r.uniform(0, 6.28, 3); d = d / (1 + .16 * np.sin(3 * an + f[0]) + .12 * np.sin(5 * an + f[1]) + .08 * np.sin(9 * an + f[2])); m = sm(1.12, .82, d) * a * (.78 + .3 * np.exp(-((d - .88) / .13) ** 2)); z = im[Y, X]; o = m + z[..., 3] * (1 - m); z[..., :3] = (STUFF[what] * m[..., None] + z[..., :3] * (z[..., 3] * (1 - m))[..., None]) / np.maximum(o, 1e-4)[..., None]; z[..., 3] = o; im[Y, X] = z
    for c, (x, y) in zip(ch, pos):
        nm = c['f'].panels[c['pid']].name if 0 <= c['pid'] < len(c['f'].panels) else '?'; w, h = (c['hi'] - c['lo']) * px
        if nm[0] in 'fbk' and c['low'] < .75:
            for _ in range(int(r.poisson(240 * k * w / px))): yy = (c['low'] and 0) + r.exponential(.085 + .05 * k); drop(x + r.uniform(0, w), y + h - yy * px, px * .001 * r.lognormal(.75, .55), 'mud', r.uniform(.5, .95), r.uniform(1, 2.1))
        for q in has:
            if q in ('blood', 'lime', 'woad', 'ink', 'soot', 'flour') and (c['d'] > 0 or nm[0] in 'sf'):
                for _ in range(int(r.poisson((26 if c['d'] > 0 else 7) * max(k, .25) * (1 if q != 'ink' else .25)))): drop(x + w * r.beta(2, 2), y + h * r.beta(2, 2), px * .001 * r.lognormal(.8, .7), q, r.uniform(.35, .9), r.uniform(1, 2.4) if q != 'flour' else 1)
OTHER = np.array([(.30, .248, .178), (.19, .168, .14), (.13, .104, .08), (.10, .070, .047), (.18, .128, .082), (.11, .108, .100), (.10, .121, .133), (.14, .072, .044)])          # what lies in the rag bag
c_noise = lambda u, f, k: noise(np.c_[u, np.full(len(u), k * .31)], f, 2, seed=int(k) % 91) * 1.6
def mends(s, c, u, px, seed):
    """patches, darns and threadbare places for one piece of the pattern: factor for the brightness, height in metres, colour shift"""
    light_ = getattr(c['f'].base, 'heavy', False); L = look(s.who); k = L['work']; r = np.random.default_rng(seed); n = len(u); f, h, hue, pc = np.ones(n), np.zeros(n), np.zeros((n, 1)), np.zeros((n, 3)); lo, hi = u.min(0), u.max(0); wob = np.c_[noise(np.c_[u, u[:, :1] * 0 + seed], 60, 2, seed=3), noise(np.c_[u, u[:, :1] * 0 + seed], 60, 2, seed=4)] * .0035; nm = c['f'].panels[c['pid']].name if 0 <= c['pid'] < len(c['f'].panels) else '?'
    if (hi - lo).min() < .12: return f, h, hue, pc
    def spot(): return np.array([r.uniform(lo[0] + .05, hi[0] - .05), (lo[1] + hi[1]) / 2 + r.uniform(-.06, .10) if nm[0] == 's' else r.choice([r.uniform(lo[1] + .05, lo[1] + .35 * (hi[1] - lo[1])), r.uniform(lo[1] + .05, hi[1] - .12)])])
    for _ in range(r.poisson(1.1 * k if k > .35 else .15)):          # patches
        p, t, a = spot(), r.normal(0, .25), np.array([r.uniform(.020, .050), r.uniform(.025, .060)]); D = u - p + wob; D = np.c_[D[:, 0] * np.cos(t) + D[:, 1] * np.sin(t), D[:, 1] * np.cos(t) - D[:, 0] * np.sin(t)] / a; q = np.maximum(np.abs(D[:, 0] + .10 * D[:, 1]), np.abs(D[:, 1])); e = (1 - q) * a.min(); ks = 2.3 if light_ else 1.; m = sm(-.0006, .0006, e); o_ = OTHER[r.integers(len(OTHER))] * r.uniform(.8, 1.2); th = 1 + .10 * c_noise(u, 300, seed) + .14 * c_noise(u, 24, seed + 1); pc = pc * (1 - m[:, None]) + m[:, None] * o_ * th[:, None]; hue = np.maximum(hue, (.58 if light_ else .93) * m[:, None]); h += m * .0009 * sm(0, .002, e); al = np.where(np.abs(D[:, 0]) > np.abs(D[:, 1]), D[:, 1] * a[1], D[:, 0] * a[0]); st = np.exp(-((e - .0035 * ks) / (.0009 * ks)) ** 2) * (np.sin(al * 2 * np.pi / (r.uniform(.006, .009) * ks)) > .1); f *= 1 - .38 * st; h -= .0006 * st; f *= 1 - .22 * np.exp(-(e / (.0014 * ks)) ** 2)
    for _ in range(r.poisson(1.5 * k)):          # darns: threads to and fro over a hole
        p = spot(); D = u - p; q = np.hypot(D[:, 0] / r.uniform(.008, .018), D[:, 1] / r.uniform(.010, .024)) + 60 * wob[:, 0]; m = sm(1.05, .85, q); a_ = np.sin(D[:, 0] * 2 * np.pi / .0022); b_ = np.sin(D[:, 1] * 2 * np.pi / .0022); f *= 1 + m * (r.uniform(-.15, .30) + .16 * a_ * b_); h += m * (.0006 + .0003 * a_ * b_); f *= 1 - .22 * np.exp(-((q - 1.) / .12) ** 2)
    for _ in range(r.poisson(1.8 * k)): p = spot(); q = np.linalg.norm((u - p) / [r.uniform(.03, .07), r.uniform(.03, .09)], axis=1) + 40 * wob[:, 1]; m = sm(1.1, .2, q); f *= 1 + .26 * m; h -= .0002 * m          # worn thin: the nap is gone, the thread is pale
    return f, h, hue, pc
def skinlook(spec, who):
    """adds to the skin what weather and work have done"""
    L = look(who); q = dict(spec); q['burn'], q['pock'], q['scar'] = L.get('burn', .5), L.get('pock', 0.), L.get('scar', 0); q['dirt'] = max(q.get('dirt', 0), .55 * L['work'] ** 1.5); return q
