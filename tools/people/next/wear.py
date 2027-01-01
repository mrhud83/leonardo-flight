"""The wardrobe of 1505, cut to each body. All patterns are our own; see docs/PEOPLE.md for what the pictures show and what is guessed."""
from cut import *; from drape import Sim; from body import *; import numpy as np
TORSO = ['pelvis', 'spine1', 'spine2', 'spine3', 'clavL', 'clavR']
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
class Fit:
    """measures of a body standing in the rest pose, and the shapes on which flat panels are first laid"""
    def __init__(s, sk):
        s.sk = sk; H = s.H = sk.H; V = s.V = sk.V[:13380]; W = sk.W[:13380]; t = W[:, [BI[b] for b in TORSO]].sum(1) + W[:, [BI['thighL'], BI['thighR']]].sum(1) * .999; m = t > .55; s.TV = V[m]
        s.ys = np.arange(.0, sk.tall, .01); a, f, b = [], [], []
        for y in s.ys:
            q = V[(np.abs(V[:, 1] - y) < .012) & (W[:, [BI['farmL'], BI['farmR'], BI['handL'], BI['handR'], BI['uarmL'], BI['uarmR']] + [BI[b] for b in FING]].sum(1) < .4)]; q = q if len(q) > 4 else V[:1] * 0; a.append(np.abs(q[:, 0]).max()); f.append(q[:, 2].max()); b.append(q[:, 2].min())
        s.a, s.f, s.b = map(np.array, (a, f, b)); s.sh = H['uarmL']; s.yu = s.sh[1] - .085 * sk.tall / 1.7; s.waist = H['spine2'][1]; s.k = sk.tall / 1.7
        # top of the shoulders: ridge height and depth for every x
        s.xr = np.arange(0, .26, .01); R = []
        for x in s.xr: q = V[(np.abs(np.abs(V[:, 0]) - x) < .008) & (V[:, 1] > s.yu) & (V[:, 1] < H['neck'][1] + .06) & (W[:, BI['head']] < .1)]; j = np.argmax(q[:, 1]) if len(q) else 0; R.append(q[j] if len(q) else R[-1])
        R = np.array(R); s.rx = np.abs(R[:, 0]); s.ry = np.maximum.accumulate(R[::-1, 1])[::-1]; s.rz = np.convolve(np.pad(R[:, 2], 2, 'edge'), np.ones(5) / 5, 'valid'); s.nb = V[(W[:, BI['neck']] > .4)]
        s.neck_r = np.abs(V[(np.abs(V[:, 1] - H['neck'][1] - .02) < .012) & (W[:, BI['neck']] > .3)][:, 0]).max()
    def at(s, arr, y): return np.interp(y, s.ys, arr)
    def girth(s, y): a, d = s.at(s.a, y), (s.at(s.f, y) - s.at(s.b, y)) / 2; return np.pi * (3 * (a + d) - np.sqrt((3 * a + d) * (a + 3 * d)))
    def ridge(s, x): return np.interp(np.abs(x), s.xr, s.ry), np.interp(np.abs(x), s.xr, s.rz)
    def torso(s, w, front, top, gap=.02, twist=0):
        """w(y): half width of the panel; top(x): height of its upper edge"""
        def place(P):
            x, y = P[:, 0], P[:, 1]; W = np.maximum(w(y), 1e-3); th = np.clip(x / W, -1, 1) * np.pi / 2; a0, zf, zb = s.at(s.a, y) + gap, s.at(s.f, y) + gap, s.at(s.b, y) - gap; low = y < s.H['thighL'][1]; zc = (zf + zb) / 2; d = (zf - zb) / 2; hip = s.H['thighL'][1]
            a0 = np.where(low, np.maximum(a0, s.at(s.a, np.full_like(y, hip))), a0); per = (3 * (a0 + d) - np.sqrt((3 * a0 + d) * (a0 + 3 * d))) * np.pi / 2; k = np.maximum(1, 2 * W / per * .94); a, d = a0 * k, d * k; X = a * np.sin(th); tz = np.maximum(top(x) - s.yu, .02); u = np.clip((y - s.yu) / tz, 0, 1); ry, rz = s.ridge(x); sh = sm(0, .3, u); X = X * (1 - sh) + x * sh * 1.02; c = np.cos(th) * (1 - sh) + sh; Z = zc + d * c * (1 if front else -1); e = np.sqrt(np.clip(1 - u ** 2.4, 0, 1)); Z = Z * e + (rz) * (1 - e); Y = y * (1 - u ** 2) + (np.minimum(ry + .012 + (y - top(x)), 9)) * u ** 2; return np.stack([X, Y, Z], 1)
        place.axis = lambda X: np.stack([X[:, 0] * 0, X[:, 1] - .02, (s.at(s.f, X[:, 1]) + s.at(s.b, X[:, 1])) / 2], 1); return place
    def sleeve(s, side, w, gap=.012, v0=0.):
        """panel lies along the arm: v = way from the shoulder, u round it, the seam under the arm"""
        H = s.H; e = 1 if side == 'L' else -1; A, B, C_ = H['uarm' + side], H['farm' + side], H['hand' + side]; l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C_ - B); d1, d2 = (B - A) / l1, (C_ - B) / l2
        def place(P):
            u, v = P[:, 0], P[:, 1] + v0; t = sm(l1 - .03, l1 + .03, v)[:, None]; c = np.where((v < l1)[:, None], A + d1 * v[:, None], B + d2 * (v - l1)[:, None]); d = d1 * (1 - t) + d2 * t; d /= np.linalg.norm(d, axis=1, keepdims=True); out = np.array([e * 1., .9, .0]); n = out - d * (d @ out)[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True); b = np.cross(d, n) * e; W = np.maximum(w(P[:, 1]), 1e-3); th = np.clip(u / W, -1, 1) * np.pi; r = np.maximum(W / np.pi, np.interp(v, [0, .1, l1, l1 + .07, l1 + l2], [.062, .056, .046, .046, .032]) * s.k + gap); return c + (n * np.cos(th)[:, None] + b * np.sin(th)[:, None]) * r[:, None]
        
        def axis(X): a = np.clip((X - A) @ d1, 0, l1)[:, None] * d1 + A; b = np.clip((X - B) @ d2, 0, l2)[:, None] * d2 + B; return np.where((np.linalg.norm(X - a, axis=1) < np.linalg.norm(X - b, axis=1))[:, None], a, b)
        place.axis = axis; place.len = l1 + l2; place.l1 = l1; return place
def curve(a, b, bow, n=10):
    """gentle curve from a to b, bowing sideways by `bow` metres"""
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n)[:, None]; d = b - a; m = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9); return a + d * t + m * bow * 4 * t * (1 - t)
def tunic(fit, hem, ease=1.18, flare=.12, neck=(.075, .07, .02), sleeve=None, sh=1.0, open_front=False, h=.0135, waist=None, seed=1, hem_drop=.0, armhole=1., name='tunic', slit=None, bow=.020, full=None, **kw):
    """body in two pieces with set-in sleeves. sleeve: dict(len 0..1 of the arm, top, elbow, cuff: half widths in metres, cap)"""
    H, k = fit.H, fit.k; nw, nf, nbk = np.array(neck) * [1, 1, 1] * k; sx = fit.sh[0] * sh + .012; ytop = lambda x: fit.ridge(x)[0] + .010; yu = fit.yu - .012 * k - (armhole - 1) * .1; ch = fit.girth(fit.yu - .03) * ease / 4; wa = waist(fit) if callable(waist) else (waist or ch * 1.0); yw = fit.waist; hp = H['thighL'][1]; we = max(ch, wa) + flare
    if full: waist = ch * (full[2] if len(full) > 2 else 1.04)          # full = (half width of the front at the hem, of the back): the gores begin at the waist
    ww = lambda y: np.interp(y, [hem - .1, yw, yu], [we, wa, ch]) if waist else np.interp(y, [hem - .1, yu], [we, ch])
    wws = [ww, ww] if not full else [lambda y, e=e: np.interp(y, [hem, yw + .03, yu], [e, wa, ch]) for e in full[:2]]; seams = []; P = []; pl_f, pl_b = fit.torso(wws[0], True, ytop), fit.torso(wws[1], False, ytop)
    for nm, front in (('f', True), ('b', False)):
        ww = wws[0 if front else 1]; nd = nf if front else nbk; pl = pl_f if front else pl_b; yn, ys_ = float(ytop(nw)), float(ytop(sx)); ce = [0, ytop(0) * 0 + float(ytop(nw)) - nd]; side = [[ww(y), y] for y in np.linspace(yu, hem, 8)]; ah = np.array([[sx, ys_], [sx - .016 * k, ys_ - (ys_ - yu) * .45], [sx - .006 * k, ys_ - (ys_ - yu) * .78], [ch, yu]]); t = np.linspace(0, 1, 12); ah = np.stack([np.interp(t, [0, .42, .74, 1], ah[:, i]) for i in (0, 1)], 1); hx = float(ww(hem))
        hl = lambda a, b: [[x, hem - hem_drop * (1 - (x / hx) ** 2) * 0 + .012 * (x / hx) ** 2] for x in np.linspace(a, b, 24)]; side[-1][1] = hem + .012
        if front and open_front:
            for q, e in (('fL', 1), ('fR', -1)):
                m = lambda A: np.asarray(A, float) * [e, 1]; nk = curve([.004, ce[1]], [nw, yn], -.022 * k); ed = [('neck', m(nk)), ('sh', m([[nw, yn], [sx, ys_]])), ('arm', m(ah)), ('side', m(side)), ('hem', m(hl(hx, .004))), ('cf', m([[.004, hem], [.004, ce[1]]]))]
                P.append(Panel(q, ed, pl, h))
        else:
            nk = (lambda x: np.stack([x, yn - nd * (1 - np.abs(x / nw) ** (1.6 + bow * 60))], 1))(np.linspace(-nw, nw, 25)); mi = lambda A: (np.asarray(A, float) * [-1, 1])[::-1]
            P.append(Panel(nm, [('neck', nk), ('shL', [[nw, yn], [sx, ys_]]), ('armL', ah), ('sideL', side), ('hem', hl(hx, -hx)), ('sideR', mi(side)), ('armR', mi(ah)), ('shR', [[-sx, ys_], [-nw, yn]])], pl, h))
    F_ = (lambda s: (('fL', 'fR')[s == 'R'], 'sh')) if open_front else (lambda s: ('f', 'sh' + s)); fe = lambda s, e: (('fL', 'fR')[s == 'R'], e) if open_front else ('f', e + s)
    for s_ in 'LR':
        rv = 'same' if True else 0; sm_ = lambda e: seams.append((fe(s_, e), ('b', e + s_), 'same' if (open_front and s_ == 'R') is False else 'flip')); sm_('sh'); sm_('side')
    if sleeve:
        for s_ in 'LR':
            pl = fit.sleeve(s_, None); La = pl.len * sleeve['len']; cap = sleeve.get('cap', .085) * k; t_, el, cu = sleeve['top'] * k, sleeve['elbow'] * k, sleeve['cuff'] * k; l1 = pl.l1; wf = (lambda La: lambda v: np.interp(v, [0, max(l1, .01), max(La, l1 + .01)], [t_, el, cu]) if La > l1 else np.interp(v, [0, La], [t_, el]))(La); pl = fit.sleeve(s_, wf); b = float(wf(La)); sl = [[float(wf(v)), v] for v in np.linspace(cap, La, 10)]
            capc = [[x, cap * (1 - np.cos(np.pi * x / float(wf(cap)))) * .5 - .012] for x in np.linspace(-1, 1, 25) * float(wf(cap))]; capc[0][1] = capc[-1][1] = cap
            cf = capc[:13]; cb = capc[12:]; edges = [('capA', cf), ('capB', cb), ('underB', sl), ('cuff', [[b, La], [-b, La]]), ('underA', (np.array(sl) * [-1, 1])[::-1])]
            P.append(Panel('s' + s_, edges, pl, h)); seams.append((('s' + s_, 'underA'), ('s' + s_, 'underB'), 'flip'))
            # which half of the cap faces front: found from where it was laid
            c3 = pl(np.array(cf)); fr = c3[:, 2].mean() > pl(np.array(cb))[:, 2].mean(); A, B = ('capA', 'capB') if fr else ('capB', 'capA'); arm = ('arm' if open_front else 'arm' + s_)
            for cp, tgt in ((A, (fe(s_, 'arm') if open_front else ('f', 'arm' + s_))), (B, ('b', 'arm' + s_))): seams.append((('s' + s_, cp), tgt, 'auto'))
    # 'auto': turn the seam the way that brings the ends together
    pd = {p_.name: p_ for p_ in P}; out = []
    for a, b, m in seams:
        ea, eb = [pd[x[0]].place(np.array(dict(pd[x[0]].edges)[x[1]])[[0, -1]]) for x in (a, b)]; same = np.linalg.norm(ea - eb, axis=1).sum() < np.linalg.norm(ea - eb[::-1], axis=1).sum(); out.append((a, b, 'same' if same else 'flip'))
    tunic.last = (P, out); kw.setdefault('thick', .0055); return Garment(P, out, seed=seed, name=name, **kw)
def skirt(fit, top, hem, full, name='k', h=.0145, gap=.012, spread=.30, ripples=17, seed=1, open_front=0., n_top=None):
    """two widths of cloth, gathered above; `full`: half the whole width in metres. open_front: gap left in front"""
    H = fit.H; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 4)
    def mk(front):
        def place(P):
            x, y = P[:, 0], P[:, 1]; th = x / (full / 2) * np.pi / 2; yy = np.minimum(y, top); d = top - yy; a = fit.at(fit.a, yy); hy = H['thighL'][1]; a = np.where(yy < hy, np.maximum(a, fit.at(fit.a, np.full_like(yy, hy))), a); zf, zb = fit.at(fit.f, np.maximum(yy, hy)), fit.at(fit.b, np.maximum(yy, hy)); zc, dz = (zf + zb) / 2, (zf - zb) / 2; g = gap + d * spread; rp = np.minimum(.004 + d * .16, .045) * (np.sin(ripples * th + ph[0] + (0 if front else 2)) * .7 + .5 * np.sin(ripples * 1.63 * th + ph[1])); X = (a + g + rp) * np.sin(th); Z = zc + (dz + g + rp) * np.cos(th) * (1 if front else -1); return np.stack([X, y, Z], 1)
        place.axis = lambda X: np.stack([X[:, 0] * 0, X[:, 1], X[:, 2] * 0 + (fit.at(fit.f, X[:, 1]) + fit.at(fit.b, X[:, 1])) / 2], 1); return place
    w = full / 2; ws = w * 1.0; hl = [[x, hem + .010 * np.sin(x * 5 + ph[2])] for x in np.linspace(ws, -ws, 24)]; hl[0][1] = hl[-1][1] = hem; e = lambda: [('top', [[-w, top], [w, top]]), ('sideL', [[w, top], [ws, hem]]), ('hem', hl), ('sideR', [[-ws, hem], [-w, top]])]
    return [Panel(name + 'f', e(), mk(True), h), Panel(name + 'b', e(), mk(False), h)], [((name + 'f', 'sideL'), (name + 'b', 'sideL'), 'same'), ((name + 'f', 'sideR'), (name + 'b', 'sideR'), 'same')]
def gamurra(fit, hem=.03, wl=None, ease=1.03, full=2.7, neck=(.105, .115, .055), sleeve=None, h=.0145, hb=.0125, seed=1, name='gamurra', **kw):
    """bodice close to the body, wide low neck, skirt gathered to it above the natural waist; sleeves may be left off (they were tied on separately)"""
    wl = wl or fit.waist + .045 * fit.k; g0 = tunic(fit, wl, bow=.034, ease=ease, flare=-.02, neck=neck, sleeve=sleeve, h=hb, waist=lambda f: f.girth(wl) * 1.04 / 4, name=name, seed=seed); P = [*g0.panels]; w = [p_ for p_ in P if p_.name == 'f'][0]; kp, ks = skirt(fit, wl, hem, full, h=h, seed=seed); seams = tunic.last[1] + ks + [(('kf', 'top'), ('f', 'hem'), 'flip'), (('kb', 'top'), ('b', 'hem'), 'flip')]; return Garment(P + kp, seams, seed=seed, name=name, gather=True, **kw)
def sheet_(fit, name, w, front, top, hem, neck, gap, h, seed, **kw):
    """two hanging lengths joined at the shoulders only: giornea, scapular"""
    H, k = fit.H, fit.k; ytop = lambda x: fit.ridge(x)[0] + gap; sx = w[0]; yn = float(ytop(neck[0])); ys = float(ytop(sx)); ww = lambda y: np.interp(y, [hem, fit.yu, ys], [w[2], w[1], w[0]]); P = []; seams = []
    for nm, fr in (('f', True), ('b', False)):
        nd = neck[1] if fr else neck[2]; pl = fit.torso(ww, fr, ytop, gap=gap + .012); side = [[ww(y), y] for y in np.linspace(ys, hem, 9)]; hx = float(ww(hem)); mi = lambda A: (np.asarray(A, float) * [-1, 1])[::-1]
        if fr and front:
            for q, e in (('fL', 1), ('fR', -1)): m = lambda A: np.asarray(A, float) * [e, 1]; P.append(Panel(q, [('neck', m(curve([.006, yn - nd], [neck[0], yn], -.02 * k))), ('sh', m([[neck[0], yn], [sx, ys]])), ('side', m(side)), ('hem', m([[hx, hem], [.006 + front, hem]])), ('cf', m([[.006 + front, hem], [.006, yn - nd]]))], pl, h))
        else: P.append(Panel(nm, [('neck', np.r_[curve([-neck[0], yn], [0, yn - nd], .02 * k)[:-1], curve([0, yn - nd], [neck[0], yn], .02 * k)]), ('shL', [[neck[0], yn], [sx, ys]]), ('sideL', side), ('hem', [[hx, hem], [-hx, hem]]), ('sideR', mi(side)), ('shR', [[-sx, ys], [-neck[0], yn]])], pl, h))
    for d in 'LR': a = (('f' + d, 'sh') if front else ('f', 'sh' + d)); e = 1 if d == 'L' else -1; seams.append((a, ('b', 'sh' + d), 'same' if front or True else 'flip'))
    if front: seams[1] = (seams[1][0], seams[1][1], 'flip')
    return Garment(P, seams, seed=seed, name=name, **kw)
def giornea(fit, hem=.05, w=(.17, .20, .42), front=.03, neck=(.10, .16, .07), gap=.022, h=.0145, seed=1, name='giornea', **kw): return sheet_(fit, name, w, front, None, hem, neck, gap, h, seed, **kw)
def scapular(fit, hem=.18, w=(.135, .15, .20), neck=(.085, .09, .03), gap=.024, h=.0145, seed=1, name='scapular', **kw): return sheet_(fit, name, w, 0, None, hem, neck, gap, h, seed, **kw)
def apron(fit, top, hem, w=.30, h=.0125, seed=1, gap=.03, name='apron', full=1.25, **kw):
    """a width of linen gathered on a band in front"""
    def place(P): x, y = P[:, 0], P[:, 1]; yy = np.minimum(y, top); hy = fit.H['thighL'][1]; a = fit.at(fit.a, np.maximum(yy, hy)) + gap + (top - yy) * .30 + .01; f = fit.at(fit.f, np.maximum(yy, hy)); c = (f + fit.at(fit.b, np.maximum(yy, hy))) / 2; d = f - c + gap + (top - yy) * .30 + .01; th = x / full / np.maximum(a, .1) * .95; return np.stack([a * np.sin(th), y, c + d * np.cos(th)], 1)
    place.axis = lambda X: X * [0, 1, 0]; q = Panel('f', [('top', [[-w * full, top], [w * full, top]]), ('l', [[w * full, top], [w * full, hem]]), ('hem', curve([w * full, hem], [-w * full, hem], .008)), ('r', [[-w * full, hem], [-w * full, top]])], place, h); return Garment([q], [], seed=seed, name=name, **kw)
def cape(fit, hem, neck=.075, open_=.5, h=.0145, seed=1, name='cape', gap=.03, full=1.0):
    """part of a circle hung from the neck: short hood collar of friars or long mantle; open_: radians left open in front"""
    H = fit.H; k = fit.k; yn = float(fit.ridge(neck)[0]) + .012; R0 = neck * 1.25 * k; L_ = yn - hem + .0; A = np.pi - open_ / 2
    def place(P):
        r = np.hypot(P[:, 0], P[:, 1]); t = np.arctan2(P[:, 0], -P[:, 1]) / full; d = r - R0; sx = fit.sh[0] + .05; xs = np.abs(np.sin(t)); over = .075 + (sx - .06) * xs ** 1.5; out = np.minimum(d, over); down = np.maximum(d - over, 0); ry, rz = fit.ridge(np.minimum((R0 * .8 + out) * xs, .2)); rad = R0 * .8 + out + gap + down * .20; X = rad * np.sin(t); Z = rz * 0 + H['neck'][2] - .01 + (R0 * .8 + np.minimum(out, .10) + gap + down * .20) * -np.cos(t); y = yn - out * .32 - down * .97; return np.stack([X, y, Z], 1)
    place.axis = lambda X: np.stack([X[:, 0] * 0, X[:, 1] - .15, X[:, 2] * 0 + H['neck'][2]], 1); a = np.linspace(-A * full, A * full, 60); pt = lambda r, a: np.stack([r * np.sin(a), -r * np.cos(a)], 1); R1 = R0 + L_; return Garment([Panel('c', [('neck', pt(R0, a[::-1])), ('l', np.r_[pt(R0, a[:1]), pt(R1, a[:1])]), ('hem', pt(R1, a)), ('r', np.r_[pt(R1, a[-1:]), pt(R0, a[-1:])])], place, h)], [], seed=seed, name=name)
def tube(fit, side, v0=.045, end=.97, top=.115, elbow=.105, cuff=.082, h=.0115, seed=1, name='tube', **kw):
    """a sleeve of its own, tied on with laces: closed below the arm"""
    k = fit.k; pl = fit.sleeve(side, None); L_ = pl.len * end - v0; l1 = pl.l1 - v0; w = lambda v: np.interp(v, [0, l1, L_], [top * k, elbow * k, cuff * k]); pl = fit.sleeve(side, w, gap=.016, v0=v0); sl = [[float(w(v)), v] for v in np.linspace(0, L_, 9)]; e = [('top', curve([-top * k, 0], [top * k, 0], .008)), ('B', sl), ('cuff', [[cuff * k, L_], [-cuff * k, L_]]), ('A', (np.array(sl) * [-1, 1])[::-1])]; return Garment([Panel('s' + side, e, pl, h)], [(('s' + side, 'A'), ('s' + side, 'B'), 'flip')], seed=seed, name=name, **kw)
