"""The people of 14 April 1505. python3 cast.py [names] [--quick] builds data/florence/people/<name>.bin and its four skin maps."""
import sys, os, time
from dress import *; from pack import build, attach, cull, posed
lin = lambda *c: tuple(((x / 255) if x <= 1 * 255 else 1) ** 2.2 for x in c)
CAST = {}
def person(body, skin, hair=(.045, .026, .015), **k):
    def d(f): CAST[f.__name__] = dict(f=f, spec=dict(body=body, skin={**skin, 'age': body['age'], 'sex': body.get('sex', 1), 'hair': hair}, hair=hair, **k)); return f
    return d
def band(g, y, w=.013, pid=(0, 1)): return g.points(lambda uv, q: (np.abs(uv[:, 1] - y) < w) & np.isin(q, pid))
def dur(speed, tall, strides=2, stride=None): S = stride or .80 * tall * (speed / 1.35) ** .42; return strides * S / speed

@person(dict(sex=1, age=47, muscle=.62, weight=.52, tall=1.69, t={'nose/nose-hump-incr': .55, 'nose/nose-scale-vert-incr': .3, 'chin/chin-jaw-drop-incr': .35, 'chin/chin-width-incr': .3, 'cheek/@-cheek-bones-incr': .5, 'head/head-rectangular': .35, 'eyebrows/eyebrows-trans-down': .4, 'mouth/mouth-scale-horiz-incr': .3, 'eyes/@-eye-bag-incr': .4, 'asym/asym-nose-1-l': .5, 'asym/asym-mouth-1-r': .45, 'asym/asym-jaw-1-l': .4, 'neck/neck-scale-horiz-incr': .3, 'expression/units/caucasian/mouth-compression': .25}),
        dict(tan=.62, ruddy=.75, stubble=.55, work=.7, dirt=.25), hair=(.040, .024, .014), iris=(.085, .05, .025))
def tommaso(s, q):
    """master of a workshop: belted gown to the knee, dull madder red, over shirt and grey hose; round black cap"""
    f = s.fit; hem = .43; s.body(); s.hose((.16, .15, .14), high=.85); s.shoes((.060, .035, .020))
    ring, d = ringat(s, 'neck', .026, only=['neck', 'spine3', 'head']); yoke(s, .026, (.50, .46, .385))
    for e in 'LR': ring, d = ringat(s, 'farm' + e, np.linalg.norm(s.sk.T['farm' + e] - s.sk.H['farm' + e]) - .010, n=40); frill(s, ring, ['farm' + e, 'hand' + e], height=.018, gather=1.16, axis_=d, lean=.03, h=.0038, name='cuff', seed=s.seed + ord(e), col=(.50, .46, .385))
    hair(s, s.spec['hair'], .225, cards=1150, grey=.10, fringe=.012, width=.0085, puff=.019, wave=.018)
    berretta(s, (1, 1, 1), tint=2, tilt=13, soft=.5, crown=.062, brim=.04, side=.12); drop_under_hat(s)
    g = tunic(f, hem, ease=1.48, flare=.13, neck=(.056, .050, .008), sleeve=dict(len=.985, top=.20, elbow=.165, cuff=.082), h=.0118, seed=4, bendy=.8, name='gown'); yb = f.waist - .01; b = band(g, yb); s.wear(g, belt=b, fab='wool', tint=1, gap=.0085)
    sp_ = 1.22; r = s.run(lambda t: walk(s.sk, t, speed=sp_, seed=4, lean=3, swing=.85), 56, dur(sp_, s.sk.tall), sp_)
    r2 = s.run(lambda t: talk(s.sk, t, seed=9), 72, 8.8, 0., fps=30) if not q else None; r3 = s.run(lambda t: leanon(s.sk, t, seed=10), 60, 10.2, 0., fps=30) if not q else None
    rr = reacts(s, [('talk', lambda t: talk(s.sk, t, seed=9), 8.8, 0.)]) if not q else []
    attach(s, r); beltpart(s, g, b, (.055, .030, .016)); purse_at(s, r, g, yb, 38, (.10, .055, .028)); return [('walk', r)] + ([('talk', r2), ('lean', r3)] if r2 else []) + rr
@person(dict(sex=0, age=31, muscle=.42, weight=.50, tall=1.60, t={'nose/nose-scale-vert-incr': .25, 'nose/nose-point-up': .2, 'chin/chin-width-decr': .25, 'cheek/@-cheek-volume-incr': .3, 'head/head-oval': .4, 'eyebrows/eyebrows-trans-up': .3, 'forehead/forehead-scale-vert-incr': .25, 'asym/asym-nose-1-r': .35, 'asym/asym-mouth-1-l': .35, 'asym/asym-eye-1-r': .3}),
        dict(tan=.26, ruddy=.62, stubble=0, work=.45, brow=.6, freckles=.35), hair=(.085, .046, .022), iris=(.10, .085, .045))
def ginevra(s, q):
    """a craftsman's wife: woad-blue wool gamurra, sleeves laced on so that the shirt shows at shoulder and wrist, linen apron, white veil over a coiled plait"""
    f = s.fit; s.body(); s.hose((.42, .38, .31), high=.48); s.shoes((.075, .042, .022), top=.0); hair(s, s.spec['hair'], .15, style='back', cards=620, width=.012, puff=.002); cx = coil(s, s.spec['hair']); veil(s, col=(.56, .53, .46), w=.50, l=.62, front=.05, forehead=8.02, trans=.25, extra=(cx,), h=.0115)
    woman_dress(s, hem=.065, full=2.35, apron_=.40); g = s.garments[-1]['g']; sp_ = 1.08; r = s.run(lambda t: walk(s.sk, t, speed=sp_, seed=7, lean=2, swing=.7, step_w=.06), 56, dur(sp_, s.sk.tall), sp_)
    r2 = s.run(lambda t: listen(s.sk, t, seed=8), 60, 8.4, 0., fps=30) if not q else None; r3 = s.run(lambda t: listen(s.sk, t, seed=12, arms='skirt'), 60, 9.4, 0., fps=30) if not q else None; rr = reacts(s, [('listen', lambda t: listen(s.sk, t, seed=8), 8.4, 0.)]) if not q else []; attach(s, r); return [('walk', r)] + ([('listen', r2), ('rest', r3)] if r2 else []) + rr
LINEN = (.50, .46, .385)
def woman_dress(s, hem=.035, full=2.6, neck=(.105, .115, .055), apron_=0., sleeves='laced', seed=12, h=.0155, tint=1, stint=1, puff=.07, wl=None, col=1., low=.24):
    """shirt, dress with the skirt gathered to a close bodice, sleeves tied on at the shoulder"""
    f = s.fit; k = f.k; wl = wl or f.waist + .045 * k; V = s.VB; Q = SK.faces()[0]; arm = WB[:, [BI['uarmL'], BI['uarmR']]].sum(1); ds = np.minimum(np.linalg.norm(V - s.sk.H['uarmL'], axis=1), np.linalg.norm(V - s.sk.H['uarmR'], axis=1)); w = WB[:, [BI[b] for b in TORSO + ['neck']]].sum(1) + arm * (ds < .19); yn = float(f.ridge(neck[0] * k)[0]); nd = np.where(s.NB[:, 2] > 0, neck[1], neck[2]) * k; top = yn + .014 - (nd - .014) * (1 - np.minimum(np.abs(V[:, 0]) / (neck[0] * k), 1) ** 3); F = np.minimum(top - V[:, 1] + .0025 * np.sin(V[:, 0] * 260), V[:, 1] - f.yu + .06); F = np.where(arm > .5, np.minimum(.155 - ds, .1), F); s.region((w[Q].min(1) > .5) & (F[Q].max(1) > 0), .0030, 'shift', MAT['cloth'], smooth=2, F=F, fab=FAB['linen'], col=LINEN, trans=.15)
    gm = gamurra(f, hem=hem, wl=wl, full=full, neck=neck, sleeve=dict(plain=dict(len=.965, top=.165, elbow=.132, cuff=.084, cap=.075), rolled=dict(len=.56, top=.170, elbow=.140, cuff=.128, cap=.075)).get(sleeves), seed=seed, bendy=1.2, h=h, thick=.007); seam = gm.points(lambda uv, pid: np.isin(pid, [i for i, p_ in enumerate(gm.panels) if p_.name[0] == 'k']) & (uv[:, 1] > wl - .003)); body_ = gm.points(lambda uv, pid: np.isin(pid, [i for i, p_ in enumerate(gm.panels) if p_.name in 'fb'])) & ~seam; s.wear(gm, fab='wool', tint=tint, col=col, pin=seam, pin_gap=.007, rough=.008, close=np.where(body_, .013, 0), name='dress')
    if apron_:
        ff = [i for i, p_ in enumerate(gm.panels) if p_.name == 'kf'][0]; wd = full / 2 * apron_
        s.overlay(gm, lambda uv, pid: np.where(pid == ff, np.minimum(wd * (.70 + .30 * sm(wl, wl - .4, uv[:, 1])) + .010 * np.sin(uv[:, 1] * 9) - np.abs(uv[:, 0] + .012), uv[:, 1] - low - .012 * np.sin(uv[:, 0] * 11)), -1.), 'apron', 'linen', 0, tuple(np.array(LINEN) * [.82, .80, .76]), off=.0045)
    if sleeves != 'laced': return gm
    for d in 'LR':
        if sleeves == 'laced':
            li = tube(f, d, v0=-.038, end=1.0, top=.158, elbow=.125, cuff=.075, h=.0115, seed=seed + 3, bendy=.35, thick=.0035, name='shirt' + d); v = li.uvp[:, 1]; L1 = f.sleeve(d, None).l1; pin = li.points(lambda uv, p_: uv[:, 1] < .004); s.wear(li, fab='linen', tint=0, col=LINEN, trans=.15, bones=['uarm' + d, 'farm' + d, 'clav' + d], pin=pin, pin_gap=.004, rough=.008, close=np.where(v > puff + .046, .0055, 0) * (np.abs(v - L1) > 0), name='shirt')
        v0 = puff if sleeves == 'laced' else .0; wo = tube(f, d, v0=v0 if sleeves == 'laced' else -.020, end=.56 if sleeves == 'rolled' else .955, top=.112 if v0 else .14, elbow=.108, cuff=.080, h=.0125, seed=seed + 5, thick=.0085); pin = wo.points(lambda uv, p_: (uv[:, 1] < .004) & ((np.abs(uv[:, 0]) < .030) | (np.abs(np.abs(uv[:, 0]) - .075) < .012) | (sleeves != 'laced'))); s.wear(wo, fab='wool', tint=stint, col=col, name='sleeve', bones=['uarm' + d, 'farm' + d, 'clav' + d], pin=pin, pin_gap=.009, rough=.004)
    return gm

# ---- the others: short recipes made of the same parts
DYE = dict(madder=(.185, .042, .030), madder2=(.24, .085, .050), kermes=(.225, .022, .028), rose=(.27, .12, .10), weld=(.36, .27, .070), woad=(.056, .092, .150), woad2=(.10, .15, .20), green=(.085, .118, .056), olive=(.115, .105, .050), walnut=(.105, .070, .045), tan=(.20, .135, .080), undyed=(.32, .26, .18), greyw=(.20, .175, .145), greybrown=(.135, .105, .080), black=(.049, .043, .041), blackb=(.062, .047, .036), blackw=(.038, .045, .060), murrey=(.115, .036, .050), white=(.50, .46, .385), russet=(.17, .070, .036))
def looks(*rows): return [[list(DYE[c]) for c in r.split()] for r in rows]
CAST['tommaso']['spec']['dyes'] = looks('madder black', 'walnut black', 'murrey blackb', 'woad black', 'russet walnut', 'green black'); CAST['ginevra']['spec']['dyes'] = looks('woad kermes', 'green madder', 'murrey woad2', 'russet olive', 'weld madder', 'walnut madder2')
def person_(name, body, skin, dyes, **k):
    def d(f): f.__name__ = name; person(body, skin, dyes=looks(*dyes), **k)(f); return f
    return d
REACTS = dict(tommaso='look_up point hold laugh', ginevra='look_up cross duck aside', piero='look_up run aside', bono='look_up cross aside', lorenzo='look_up duck aside', nanni='point laugh', matteo='look_up point aside', bartolo='look_up cross', domenico='cross', antonio='cross shade', cecco='point duck laugh', gio='shade look_up aside', vanni='stumble shade hold', nello='look_up', lucrezia='look_up duck hold', caterina='look_up run laugh', tessa='kneel cross', nannina='shade cross', mea='run point laugh', sandra='look_up shade aside', monna='look_up duck aside', ciuto='shade point')
def reacts(s, cl):
    """what this person does when the machine is noticed, begun and ended in the person's own way of standing"""
    b = next(((f, d) for n, f, d, v in cl if n in ('listen', 'talk', 'look')), None); out = []
    for k in REACTS.get(s.name, '').split() if b else ():
        i = sum(ord(c) for c in s.name + k); D = REACT[k] * (1 + .04 * np.sin(i * 1.7)); D = min(D, 4.); rate = dict(look_up=30, kneel=60).get(k, 100); trav = None
        if k in ('run', 'stumble', 'aside'): TT, SS, _ = travel(k, D, 2.9 if s.sex_ else 2.5); trav = lambda u, D=D, TT=TT, SS=SS: float(np.interp(u * D, TT, SS))
        r = s.run(lambda t, k=k, D=D, i=i: react(s.sk, t, k, b[0], b[1], seed=i, D=D, bow=s.name in ('domenico', 'antonio'), grip='cap' if s.sex_ else 'veil', V=2.9 if s.sex_ else 2.5), 2 * int(round(D * 10)) + 1, D, fps=rate, once=True, way=trav, axis=0 if k == 'aside' else 2); r['once'] = True; r['way'] = [round(trav(u), 4) for u in np.linspace(0, 1, r['frames'])] if trav else None; out.append((k, r))
    return out
def clips(s, q, *cl):
    """walk / stand loops -> solved clothes"""
    out = []
    for nm, f, dr, sp_ in cl[:1] if q else cl: out.append((nm, s.run(f, 56 if sp_ else 60, dr, sp_, fps=60 if sp_ else 30)))
    if not q or '--react' in sys.argv: out += reacts(s, cl)
    attach(s, out[0][1]); return out
def W_(s, sp_, **k): return ('walk', lambda t: walk(s.sk, t, speed=sp_, **k), dur(sp_, s.sk.tall), sp_)
def T_(s, seed, d=8.8, **k): return ('talk', lambda t: talk(s.sk, t, seed=seed, **k), d, 0.)
def L__(s, seed, d=8.0, **k): return ('listen', lambda t: listen(s.sk, t, seed=seed, **k), d, 0.)
def R_(s, seed, arms, d=9.4, **k): return ('rest', lambda t: listen(s.sk, t, seed=seed, arms=arms, **k), d, 0.)
def N_(s, seed, d=10.2, **k): return ('lean', lambda t: leanon(s.sk, t, seed=seed, **k), d, 0.)
def C_(s, seed, d=10.6, **k): return ('counter', lambda t: counter(s.sk, t, seed=seed, **k), d, 0.)
def S_(s, seed, d=9.2, **k): return ('sit', lambda t: sit(s.sk, t, seed=seed, **{'seat': .47, **k}), d, 0.)
def U_(s, seed, d=8.0, **k): return ('look', lambda t: lookup(s.sk, t, seed=seed, **k), d, 0.)
def edges(s, neck_t=.026, h=.012, cuffs=True, col=LINEN):
    """white edge of the shirt at neck and wrists"""
    ring, d = ringat(s, 'neck', neck_t, only=['neck', 'spine3', 'head']); yoke(s, neck_t, col)
    if cuffs:
        for e in 'LR': ring, d = ringat(s, 'farm' + e, np.linalg.norm(s.sk.T['farm' + e] - s.sk.H['farm' + e]) - .010, n=40); frill(s, ring, ['farm' + e, 'hand' + e], height=h + .004, gather=1.16, axis_=d, lean=.03, h=.0038, name='cuff', col=col, seed=s.seed + ord(e))
def undersleeve(s, col, tint=0, fab='wool'):
    """close sleeve of the doublet, seen inside a wide one"""
    Q = SK.faces()[0]; w = WB[:, [BI['farmL'], BI['farmR'], BI['uarmL'], BI['uarmR']]].sum(1); F = np.full(13380, -.1)
    for d in 'LR': A, B_ = s.sk.H['farm' + d], s.sk.T['farm' + d]; u = (B_ - A) / np.linalg.norm(B_ - A); v = (s.VB - A) @ u; side = np.sign(s.VB[:, 0]) == (1 if d == 'L' else -1); F = np.where(side & (w > .5), np.minimum(np.linalg.norm(B_ - A) - .012 - v, v + .10), F)
    n = noise(s.VB * [1, 1, 1], 38, 2, seed=s.seed); return s.region(F[Q].max(1) > 0, .0045 + .0016 * n, 'doublet', MAT['cloth'], smooth=5, F=F, fab=FAB[fab], tint=tint, col=col)
def gown(s, hem, belt=None, gap=.0085, fab='wool', tint=1, col=1., purse=True, strap=True, **k):
    f = s.fit; g = tunic(f, hem, **{**dict(ease=1.45, flare=.14, neck=(.056, .050, .008), sleeve=dict(len=.985, top=.20, elbow=.160, cuff=.082), h=.0125, bendy=.8, name='gown', seed=s.seed), **k}); b = band(g, belt) if belt else None; s.wear(g, belt=b, fab=fab, tint=tint, col=col, gap=gap); s.gown_, s.band_ = g, b; return g
def after(s, r, purse=None, strap=(.055, .030, .016), cord=False):
    if s.band_ is not None: beltpart(s, s.gown_, s.band_, (.34, .30, .22) if cord else strap, w=.010 if cord else .017, th=.006 if cord else .003, mat='cloth' if cord else 'leather', fab='coarse' if cord else 'leather')
    if purse: purse_at(s, r, s.gown_, purse[0], purse[1], (.10, .055, .028))
def front_apron(s, g, yb, low, wd, col=(.41, .37, .29), fab='linen', tint=0): ff = [i for i, p_ in enumerate(g.panels) if p_.name == 'f'][0]; s.overlay(g, lambda uv, pid: np.where(pid == ff, np.minimum.reduce([yb - uv[:, 1], wd + .010 * np.sin(uv[:, 1] * 9) - np.abs(uv[:, 0] + .01), uv[:, 1] - low - .010 * np.sin(uv[:, 0] * 11)]), -1.), 'apron', fab, tint, col, off=.0045)
def hairhat(s, *a, hat=None, face=50, **k): hair(s, s.spec['hair'], *a, **k); hat(); drop_under_hat(s, face=face)

@person_('piero', dict(sex=1, age=23, muscle=.55, weight=.36, tall=1.76, t={'nose/nose-scale-vert-incr': .3, 'nose/nose-hump-decr': .3, 'chin/chin-prominent-incr': .3, 'head/head-oval': .5, 'cheek/@-cheek-bones-incr': .25, 'mouth/mouth-upperlip-volume-incr': .3, 'asym/asym-nose-2-r': .4, 'asym/asym-mouth-2-l': .4}), dict(tan=.30, ruddy=.55, stubble=.22, work=.1, brow=.9), ['green kermes black', 'woad black kermes', 'murrey black green'], hair=(.078, .041, .019), iris=(.09, .10, .07))
def f(s, q):
    """young man of good family: short belted jacket, tight hose, hair to the shoulders, small red cap"""
    s.body(); s.hose((1, 1, 1), high=.93, tint=2); s.shoes((.035, .022, .015)); edges(s); hairhat(s, .255, cards=1050, width=.0095, puff=.020, wave=.022, hat=lambda: berretta(s, (1, 1, 1), tint=3, tilt=16, soft=.5, crown=.050, brim=.032, side=-.10)); y = s.fit.waist - .015; gown(s, s.sk.H['thighL'][1] - .20, belt=y, flare=.12, ease=1.36, sleeve=dict(len=.985, top=.21, elbow=.150, cuff=.076)); r = clips(s, q, W_(s, 1.34, seed=21, lean=2, swing=1.1, toe_out=10), L__(s, 22, arms='hip'), N_(s, 24)); after(s, r[0][1], purse=(y, -40)); return r
@person_('bono', dict(sex=1, age=59, muscle=.40, weight=.66, tall=1.67, t={'nose/nose-hump-incr': .7, 'nose/nose-scale-horiz-incr': .4, 'cheek/@-cheek-volume-decr': .4, 'chin/chin-triangle': .3, 'eyes/@-eye-bag-incr': .7, 'neck/neck-double-incr': .5, 'mouth/mouth-lowerlip-volume-decr': .4, 'asym/asym-jaw-1-r': .5, 'asym/asym-nose-1-l': .4}), dict(tan=.34, ruddy=.7, stubble=.45, work=.05, brow=1.1), ['kermes black black', 'blackw black black', 'kermes black kermes', 'blackb black black'], hair=(.16, .15, .135), iris=(.07, .06, .04))
def f(s, q):
    """citizen in office: the lucco, long to the ankle, wide sleeves, black cap"""
    s.body(); s.hose((.05, .03, .03), high=.60); s.shoes((.028, .020, .016)); edges(s); undersleeve(s, (.028, .024, .026)); hairhat(s, .16, cards=800, width=.0105, puff=.012, grey=.7, hat=lambda: berretta(s, (1, 1, 1), tint=2, tilt=10, soft=.4, crown=.085, brim=.050)); gown(s, .125, ease=1.66, flare=.44, sleeve=dict(len=.95, top=.235, elbow=.225, cuff=.205, cap=.10), h=.0148, bendy=1.5); s.band_ = None; return clips(s, q, W_(s, .98, seed=31, lean=1, swing=.55, toe_out=13), T_(s, 33, left=1.), R_(s, 34, 'one'))
@person_('lorenzo', dict(sex=1, age=42, muscle=.50, weight=.86, tall=1.72, t={'nose/nose-scale-depth-incr': .3, 'head/head-square': .4, 'cheek/@-cheek-volume-incr': .5, 'neck/neck-double-incr': .6, 'chin/chin-width-incr': .4, 'mouth/mouth-scale-horiz-incr': .4, 'asym/asym-eye-1-l': .4, 'asym/asym-mouth-1-l': .5}), dict(tan=.32, ruddy=.85, stubble=.6, work=.05, brow=1.2), ['black black murrey', 'murrey black black', 'blackb kermes black', 'woad black black'], hair=(.030, .020, .014), iris=(.05, .03, .018))
def f(s, q):
    """merchant, heavy: long dark gown with belt, cloth cap"""
    s.body(); s.hose((.045, .035, .035), high=.60); s.shoes((.030, .020, .015)); edges(s); hairhat(s, .20, cards=900, puff=.016, hat=lambda: berretta(s, (1, 1, 1), tint=2, tilt=9, soft=.6, crown=.070, brim=.044, side=.1)); y = s.fit.waist - .02; gown(s, .15, belt=y, ease=1.36, flare=.20, sleeve=dict(len=.99, top=.225, elbow=.20, cuff=.115), h=.0142, bendy=1.3); r = clips(s, q, W_(s, 1.06, seed=41, lean=0, swing=.7, toe_out=15, sway=1.3), T_(s, 44), L__(s, 45, arms='belt'), R_(s, 46, 'one'), C_(s, 47)); after(s, r[0][1], purse=(y, 35)); return r
@person_('nanni', dict(sex=1, age=21, muscle=.42, weight=.30, tall=1.68, t={'nose/nose-point-up': .4, 'ears/@-ear-scale-incr': .5, 'head/head-triangular': .3, 'chin/chin-prominent-decr': .3, 'mouth/mouth-lowerlip-volume-incr': .4, 'asym/asym-nose-1-r': .5, 'asym/asym-ear-1-l': .5}), dict(tan=.42, ruddy=.7, stubble=.08, work=.6, freckles=.9, dirt=.3), ['tan walnut madder', 'olive walnut tan', 'woad2 greyw walnut'], hair=(.085, .038, .017), iris=(.08, .10, .11))
def f(s, q):
    """apprentice: short tunic, bare head, linen apron"""
    s.body(); s.hose((1, 1, 1), high=.90, tint=2); s.shoes((.09, .055, .032)); edges(s, cuffs=False); hair(s, s.spec['hair'], .17, cards=1150, width=.0095, puff=.020, wave=.020, fringe=.022); y = s.fit.waist - .02; g = gown(s, s.sk.H['thighL'][1] - .26, belt=y, ease=1.38, flare=.10, sleeve=dict(len=.70, top=.20, elbow=.155, cuff=.115)); front_apron(s, g, y - .012, s.sk.H['thighL'][1] - .22, .20); plank(s); r = clips(s, q, ('walk', lambda t: carry(s.sk, t, 'plank', speed=1.30, seed=51, lean=4, swing=.9, bounce=.8), dur(1.30, s.sk.tall), 1.30), ('listen', lambda t: plankload(s.sk, listen(s.sk, t, seed=52, arms='none')), 8.6, 0.)); after(s, r[0][1]); return r
@person_('matteo', dict(sex=1, age=35, muscle=.86, weight=.50, tall=1.74, t={'nose/nose-hump-incr': .4, 'nose/nose-width1-incr': .5, 'chin/chin-width-incr': .6, 'chin/chin-cleft-incr': .5, 'head/head-square': .3, 'forehead/forehead-scale-vert-decr': .4, 'neck/neck-scale-horiz-incr': .5, 'asym/asym-nose-2-l': .7, 'asym/asym-jaw-1-l': .5}), dict(tan=.72, ruddy=.7, stubble=.9, work=1., dirt=.5, stain=(.030, .050, .105)), ['white woad walnut', 'undyed walnut walnut', 'white russet tan'], hair=(.020, .014, .010), iris=(.05, .028, .015))
def f(s, q):
    """dyer: shirt with the sleeves rolled up, arms blue from the woad vat, coarse apron, hose let down"""
    s.body(); s.hose((1, 1, 1), high=.88, tint=2); s.shoes((.11, .07, .042)); hair(s, s.spec['hair'], .075, style='crop', cards=900, width=.010, puff=.014); y = s.fit.waist - .03; g = gown(s, s.sk.H['thighL'][1] - .18, belt=y, fab='linen', ease=1.42, flare=.12, neck=(.070, .105, .012), bow=.0, sleeve=dict(len=.50, top=.205, elbow=.170, cuff=.135), bendy=.4, h=.012); front_apron(s, g, y - .012, s.sk.H['thighL'][1] - .15, .24, col=1., fab='coarse', tint=3); r = clips(s, q, W_(s, 1.30, seed=61, lean=4, swing=1., stoop=.2), T_(s, 62, left=1.), R_(s, 64, 'cross'), S_(s, 65), ('bend', lambda t: bend(s.sk, t, seed=63), 7.2, 0.)); after(s, r[0][1], cord=True); return r
@person_('beppe', dict(sex=1, age=30, muscle=.92, weight=.56, tall=1.70, t={'nose/nose-width2-incr': .5, 'nose/nose-scale-vert-decr': .2, 'head/head-round': .5, 'mouth/mouth-upperlip-volume-decr': .3, 'neck/neck-scale-horiz-incr': .6, 'cheek/@-cheek-bones-incr': .4, 'asym/asym-mouth-2-r': .6}), dict(tan=.78, ruddy=.8, stubble=.7, work=1., dirt=.7), ['undyed walnut greyw', 'greyw walnut undyed', 'tan greybrown walnut'], hair=(.030, .018, .011), iris=(.06, .035, .018))
def f(s, q):
    """porter under a sack of corn, a pad of cloth on neck and shoulder"""
    s.body(); s.hose((1, 1, 1), high=.86, tint=2); s.shoes((.10, .065, .04)); hair(s, s.spec['hair'], .06, style='crop', cards=850, width=.010, puff=.010); y = s.fit.waist - .02; g = gown(s, s.sk.H['thighL'][1] - .24, belt=y, fab='coarse', ease=1.36, flare=.10, neck=(.062, .075, .012), sleeve=dict(len=.66, top=.20, elbow=.16, cuff=.125)); sh = s.sk.H['uarmR']; H = s.sk.H; a = np.radians(-14); R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]) @ np.array([[np.cos(.18), 0, np.sin(.18)], [0, 1, 0], [-np.sin(.18), 0, np.cos(.18)]]); bn = dict(spine3=.7, clavR=.3); blob(s, sh + [-.005, .078, -.03], (.20, .05, .30), bn, (.30, .24, .16), 'pad', seed=2, rough=.12); sack(s, sh + [-.058, .215, -.07], (.29, .25, .74), bn, (.30, .245, .16), R); r = clips(s, q, ('walk', lambda t: carry(s.sk, t, 'shoulder', speed=1.12, seed=71, lean=7, swing=.6, stoop=.35, bounce=.8), dur(1.12, s.sk.tall), 1.12)); after(s, r[0][1], cord=True); return r
@person_('ciuto', dict(sex=1, age=44, muscle=.98, weight=.62, tall=1.71, t={'nose/nose-width2-incr': .6, 'nose/nose-hump-incr': .3, 'chin/chin-width-incr': .5, 'chin/chin-jaw-drop-incr': .4, 'head/head-square': .5, 'neck/neck-scale-horiz-incr': .7, 'cheek/@-cheek-volume-incr': .3, 'eyes/@-eye-bag-incr': .4, 'ears/@-ear-scale-incr': .3, 'asym/asym-nose-1-l': .7, 'asym/asym-eye-1-r': .4, 'asym/asym-mouth-1-l': .4}), dict(tan=.60, ruddy=.95, stubble=1., work=1., dirt=.95, lines=1.2), ['greybrown black walnut', 'walnut black greybrown', 'undyed black black'], hair=(.035, .022, .015), iris=(.05, .030, .016))
def f(s, q):
    """smith: sleeves rolled, black with soot, leather apron to below the knee"""
    s.body(); s.hose((1, 1, 1), high=.88, tint=2); s.shoes((.05, .032, .022)); hair(s, s.spec['hair'], .050, style='crop', cards=850, width=.010, puff=.010, grey=.12); y = s.fit.waist - .03; g = gown(s, s.sk.H['thighL'][1] - .20, belt=y, fab='coarse', ease=1.42, flare=.12, neck=(.066, .100, .012), bow=.0, sleeve=dict(len=.52, top=.215, elbow=.180, cuff=.145), bendy=.6, h=.012); front_apron(s, g, y - .012, s.sk.H['thighL'][1] - .17, .25, col=(.105, .062, .034), fab='leather', tint=0); r = clips(s, q, L__(s, 171, arms='hip'), W_(s, 1.12, seed=172, sway=1.3, toe_out=14, lean=3), T_(s, 173), R_(s, 174, 'cross'), C_(s, 175)); after(s, r[0][1]); return r
@person_('bartolo', dict(sex=1, age=73, muscle=.28, weight=.40, tall=1.62, t={'nose/nose-hump-incr': .6, 'nose/nose-scale-depth-incr': .5, 'cheek/@-cheek-volume-decr': .9, 'cheek/@-cheek-bones-incr': .6, 'eyes/@-eye-bag-incr': .9, 'ears/@-ear-scale-incr': .6, 'mouth/mouth-lowerlip-volume-decr': .6, 'mouth/mouth-upperlip-volume-decr': .6, 'asym/asym-eye-1-r': .6, 'asym/asym-jaw-1-r': .5}), dict(tan=.50, ruddy=.6, stubble=.8, work=.8, brow=1.3, lines=1.35), ['walnut black greyw', 'greyw walnut black', 'blackb black black', 'murrey walnut black'], hair=(.42, .40, .36), iris=(.10, .12, .13))
def f(s, q):
    """old man in a worn long gown and a soft cap"""
    s.body(); s.hose((.13, .11, .09), high=.60); s.shoes((.07, .045, .03)); edges(s); hairhat(s, .15, cards=700, puff=.010, hat=lambda: berretta(s, (1, 1, 1), tint=2, tilt=12, soft=.9, crown=.060, brim=.045, side=.18)); y = s.fit.waist - .03; gown(s, .17, belt=y, ease=1.50, flare=.17, h=.0138, bendy=1.); r = clips(s, q, W_(s, .72, seed=81, lean=8, swing=.45, stoop=1., stiff=.4), L__(s, 82, arms='back', stoop=1.), S_(s, 83)); after(s, r[0][1], purse=(y, 40)); return r
def tonsure(s, L_=.05): hair(s, s.spec['hair'], L_, style='crop', cards=1900, width=.0085, puff=.008); p_ = s.parts[-1]; r0 = p_.bind[::30]; H = s.VB[scalp_mask()]; c = H[np.argmax(H[:, 1])] + [0, -.004, -.012]; d = np.linalg.norm(r0 - c, axis=1) + .006 * np.sin(r0[:, 0] * 70); keep_idx(p_, np.repeat((d > .068) & (d < .122), 30))
@person_('domenico', dict(sex=1, age=46, muscle=.42, weight=.46, tall=1.75, t={'nose/nose-scale-vert-incr': .5, 'nose/nose-hump-incr': .3, 'cheek/@-cheek-volume-decr': .7, 'head/head-rectangular': .5, 'chin/chin-prominent-incr': .4, 'eyes/@-eye-bag-incr': .4, 'asym/asym-nose-1-r': .5, 'asym/asym-mouth-1-r': .4}), dict(tan=.30, ruddy=.4, stubble=.7, work=.1), ['white blackb black', 'white blackb blackb'], hair=(.05, .035, .024), iris=(.06, .045, .03))
def f(s, q):
    """Dominican: white habit and scapular, black mantle and hood"""
    s.body(); s.hose((.40, .37, .31), high=.55); s.shoes((.045, .032, .024)); tonsure(s); y = s.fit.waist - .02; g = gown(s, .115, belt=y, ease=1.48, flare=.24, neck=(.062, .055, .012), sleeve=dict(len=.99, top=.235, elbow=.215, cuff=.185, cap=.10), h=.0145, bendy=1.2); pf = [i for i, p_ in enumerate(g.panels) if p_.name == 'f'][0]; pb = 1 - pf if pf < 2 else 1
    s.overlay(g, lambda uv, pid: np.where(pid == pf, np.minimum(.165 + .008 * np.sin(uv[:, 1] * 6) - np.abs(uv[:, 0]), uv[:, 1] - .15), -1.), 'scapular', 'wool', 1, 1., off=.0040); s.overlay(g, lambda uv, pid: np.where(np.isin(pid, [i for i, p_ in enumerate(g.panels) if p_.name == 'b']), uv[:, 1] - .10, np.where(pid == pf, np.minimum(np.abs(uv[:, 0]) - .20 - .05 * sm(1.3, .2, uv[:, 1]) + .010 * np.sin(uv[:, 1] * 7), uv[:, 1] - .10), -1.)), 'cappa', 'wool', 2, 1., off=.0095); s.over[-1]['back'] = True
    collar(s, float(s.fit.ridge(.07)[0]) - .17, 1., tint=2); cowl(s, 1., tint=2, back=.048, front=.014, rr=.006); r = clips(s, q, W_(s, 1.10, seed=91, lean=3, swing=.4), L__(s, 92, arms='fold')); after(s, r[0][1]); return r
@person_('antonio', dict(sex=1, age=61, muscle=.35, weight=.52, tall=1.64, t={'nose/nose-width2-incr': .6, 'nose/nose-point-down': .4, 'head/head-round': .4, 'cheek/@-cheek-bones-incr': .5, 'mouth/mouth-scale-horiz-incr': .3, 'eyes/@-eye-bag-incr': .6, 'asym/asym-eye-1-l': .5, 'asym/asym-nose-2-r': .4}), dict(tan=.52, ruddy=.75, stubble=1., work=.5, dirt=.2, lines=1.15), ['greybrown greybrown walnut', 'greyw greyw walnut', 'walnut walnut walnut'], hair=(.30, .28, .25), iris=(.06, .05, .03))
def f(s, q):
    """Franciscan: grey-brown habit, knotted cord, hood; bare feet in old shoes"""
    s.body(); s.shoes((.10, .068, .044), top=-.012); tonsure(s); y = s.fit.waist - .03; gown(s, .13, belt=y, fab='coarse', ease=1.45, flare=.20, neck=(.062, .055, .012), sleeve=dict(len=.98, top=.22, elbow=.19, cuff=.150), h=.0142, bendy=1.2); collar(s, float(s.fit.ridge(.07)[0]) - .15, 1., tint=1, fab='coarse'); cowl(s, 1., tint=1, fab='coarse', rr=.004); r = clips(s, q, W_(s, 1.02, seed=101, lean=4, swing=.6), T_(s, 102)); after(s, r[0][1], cord=True); return r
@person_('cecco', dict(sex=1, age=39, muscle=.72, weight=.44, tall=1.66, t={'nose/nose-scale-horiz-incr': .3, 'nose/nose-hump-decr': .4, 'chin/chin-jaw-drop-incr': .5, 'head/head-rectangular': .4, 'ears/@-ear-scale-incr': .3, 'cheek/@-cheek-volume-decr': .5, 'asym/asym-jaw-1-l': .6, 'asym/asym-mouth-1-l': .4}), dict(tan=.75, ruddy=.7, stubble=.85, work=1., dirt=.6, lines=1.3), ['undyed greyw walnut', 'tan walnut undyed', 'greyw undyed walnut'], hair=(.05, .03, .018), iris=(.08, .06, .035))
def f(s, q):
    """mason: linen coif, short undyed tunic, dusty from lime"""
    s.body(); s.hose((1, 1, 1), high=.86, tint=2); s.shoes((.14, .10, .07)); cuffia(s, (.44, .39, .30)); y = s.fit.waist - .02; gown(s, s.sk.H['thighL'][1] - .24, belt=y, fab='coarse', ease=1.40, flare=.12, neck=(.062, .080, .012), sleeve=dict(len=.72, top=.20, elbow=.158, cuff=.120)); r = clips(s, q, W_(s, 1.26, seed=111, lean=4), U_(s, 112, point=True), N_(s, 114), ('bend', lambda t: bend(s.sk, t, seed=113), 7.6, 0.)); after(s, r[0][1], cord=True); return r
@person_('gio', dict(sex=1, age=53, muscle=.55, weight=.80, tall=1.68, t={'nose/nose-scale-horiz-incr': .7, 'nose/nose-width3-incr': .4, 'head/head-round': .6, 'cheek/@-cheek-volume-incr': .6, 'neck/neck-double-incr': .8, 'forehead/forehead-scale-vert-incr': .5, 'mouth/mouth-lowerlip-volume-incr': .4, 'asym/asym-nose-1-l': .5, 'asym/asym-eye-1-r': .5}), dict(tan=.48, ruddy=1., stubble=.6, work=.6, dirt=.2), ['russet black walnut', 'olive black tan', 'tan walnut black', 'woad2 black walnut'], hair=(.10, .085, .07), iris=(.06, .04, .02))
def f(s, q):
    """stallholder: knee gown, big linen apron, cap pushed back"""
    s.body(); s.hose((.10, .075, .06), high=.80); s.shoes((.07, .045, .03)); edges(s, cuffs=False); hairhat(s, .13, cards=750, puff=.012, hat=lambda: berretta(s, (1, 1, 1), tint=2, tilt=24, lift=.012, soft=.6, crown=.055, brim=.034)); y = s.fit.waist - .02; g = gown(s, .44, belt=y, ease=1.30, flare=.14, sleeve=dict(len=.70, top=.21, elbow=.17, cuff=.13)); front_apron(s, g, y - .012, .50, .30); r = clips(s, q, T_(s, 121, left=1.), L__(s, 122, arms='hip'), W_(s, 1.1, seed=123, sway=1.3, toe_out=14), N_(s, 125), C_(s, 126), S_(s, 127), ('shave', lambda t: shave(s.sk, t, seed=128), 9.8, 0.)); after(s, r[0][1]); return r
@person_('vanni', dict(sex=1, age=27, muscle=.60, weight=.42, tall=1.73, t={'nose/nose-hump-incr': .5, 'nose/nose-scale-vert-incr': .2, 'chin/chin-triangle': .4, 'cheek/@-cheek-bones-incr': .5, 'eyebrows/eyebrows-trans-down': .3, 'mouth/mouth-scale-horiz-decr': .2, 'asym/asym-nose-1-l': .7, 'asym/asym-mouth-2-r': .4}), dict(tan=.45, ruddy=.5, stubble=.5, work=.4), ['woad walnut madder', 'olive black madder', 'madder2 woad black', 'greyw walnut black'], hair=(.055, .030, .016), iris=(.07, .045, .022))
def f(s, q):
    """journeyman: belted tunic above the knee, hose, felt cap"""
    s.body(); s.hose((1, 1, 1), high=.86, tint=2); s.shoes((.06, .038, .024)); edges(s); hairhat(s, .20, cards=950, puff=.018, wave=.016, hat=lambda: berretta(s, (1, 1, 1), tint=3, tilt=15, soft=.7, crown=.058, brim=.036, side=.16)); y = s.fit.waist - .015; gown(s, .56, belt=y, ease=1.42, flare=.13); r = clips(s, q, W_(s, 1.36, seed=131), T_(s, 132), U_(s, 133), R_(s, 134, 'hip'), N_(s, 137, arms='one')); after(s, r[0][1], purse=(y, -35)); return r
@person_('nello', dict(sex=1, age=56, muscle=.62, weight=.46, tall=1.65, t={'nose/nose-hump-incr': .4, 'nose/nose-scale-depth-incr': .3, 'cheek/@-cheek-volume-decr': .6, 'chin/chin-prominent-incr': .5, 'eyes/@-eye-bag-incr': .5, 'mouth/mouth-upperlip-volume-decr': .5, 'asym/asym-jaw-1-r': .7, 'asym/asym-nose-2-l': .5}), dict(tan=.85, ruddy=.8, stubble=1., work=1., dirt=.5, lines=1.5), ['undyed greybrown walnut', 'russet greyw walnut', 'olive undyed walnut'], hair=(.14, .12, .10), iris=(.07, .05, .03))
def f(s, q):
    """countryman come to market: straw hat, short tunic, loose hose"""
    s.body(); s.hose((1, 1, 1), high=.86, tint=2, off=.003); s.shoes((.12, .08, .05)); hairhat(s, .11, cards=750, puff=.012, hat=lambda: strawhat(s)); y = s.fit.waist - .02; gown(s, .58, belt=y, fab='coarse', ease=1.42, flare=.12, neck=(.062, .080, .012), sleeve=dict(len=.90, top=.20, elbow=.16, cuff=.11)); broom(s, broomlen(s.sk)); r = clips(s, q, ('walk', lambda t: broomwalk(s.sk, t, speed=1.14, seed=141, lean=5, stoop=.5), dur(1.14, s.sk.tall), 1.14), ('listen', lambda t: broomstand(s.sk, t, seed=142, stoop=.4), 9.0, 0.), ('sweep', lambda t: sweep(s.sk, t, seed=144), 7.4, 0.)); after(s, r[0][1], cord=True); return r
@person_('duccio', dict(sex=1, age=64, muscle=.40, weight=.62, tall=1.66, t={'nose/nose-width2-incr': .4, 'nose/nose-scale-vert-incr': .4, 'head/head-oval': .3, 'cheek/@-cheek-volume-decr': .3, 'eyes/@-eye-bag-incr': .8, 'neck/neck-double-incr': .4, 'asym/asym-eye-1-l': .5, 'asym/asym-mouth-1-r': .6}), dict(tan=.55, ruddy=.7, stubble=.7, work=.7, lines=1.2), ['walnut black walnut', 'woad black walnut', 'olive walnut black'], hair=(.34, .32, .28), iris=(.08, .07, .05))
def f(s, q):
    """sits on a stool before the shop, hands at work"""
    s.body(); s.hose((.12, .09, .07), high=.86); s.shoes((.06, .04, .027)); edges(s); hairhat(s, .15, cards=750, hat=lambda: berretta(s, (1, 1, 1), tint=2, tilt=12, soft=.8)); y = s.fit.waist - .02; gown(s, .42, belt=y, ease=1.42, flare=.15); stool(s, .43, (0, 0, -.36)); r = clips(s, q, ('sit', lambda t: sit(s.sk, t, seed=151), 9.2, 0.)); after(s, r[0][1]); return r

@person_('lucrezia', dict(sex=0, age=45, muscle=.38, weight=.60, tall=1.61, t={'nose/nose-scale-vert-incr': .5, 'nose/nose-hump-incr': .3, 'cheek/@-cheek-volume-incr': .2, 'chin/chin-width-incr': .2, 'eyes/@-eye-bag-incr': .4, 'head/head-oval': .5, 'forehead/forehead-scale-vert-incr': .5, 'asym/asym-nose-1-l': .4, 'asym/asym-mouth-1-r': .4}), dict(tan=.12, ruddy=.45, work=.05, brow=.45), ['madder black white', 'murrey kermes white', 'woad murrey white', 'green black white'], hair=(.062, .033, .017), iris=(.06, .045, .028))
def f(s, q):
    """wife of a citizen: open sleeveless overgown on the dress, fine white veil"""
    f = s.fit; s.body(); s.hose((.42, .38, .31), high=.48); s.shoes((.03, .02, .02), top=.0); hair(s, s.spec['hair'], .15, style='back', cards=620, width=.012, puff=.003, grey=.12); cx = coil(s, s.spec['hair']); veil(s, col=(.60, .575, .51), w=.52, l=.60, front=.035, forehead=8.02, trans=.4, extra=(cx,), h=.0115, seed=5); g = woman_dress(s, hem=.035, full=2.7, seed=162); ff = [i for i, p_ in enumerate(g.panels) if p_.name in ('kf', 'f')]; bb = [i for i, p_ in enumerate(g.panels) if p_.name in ('kb', 'b')]; kf = [i for i, p_ in enumerate(g.panels) if p_.name == 'kf'][0]; wl = f.waist + .045 * f.k
    s.overlay(g, lambda uv, pid: np.where(np.isin(pid, bb), .1, np.where(pid == kf, np.abs(uv[:, 0]) - .27 - .10 * sm(wl, .1, uv[:, 1]), np.where(np.isin(pid, ff), np.abs(uv[:, 0]) - .055 - .03 * sm(wl + .2, wl, uv[:, 1]), -1.))), 'overgown', 'wool', 2, 1., off=.0060); return clips(s, q, W_(s, .92, seed=161, lean=1, swing=.45, step_w=.055), T_(s, 163), L__(s, 164), R_(s, 165, 'skirt'))
@person_('caterina', dict(sex=0, age=22, muscle=.40, weight=.42, tall=1.63, t={'nose/nose-point-up': .3, 'head/head-oval': .6, 'mouth/mouth-upperlip-volume-incr': .4, 'mouth/mouth-lowerlip-volume-incr': .3, 'cheek/@-cheek-bones-incr': .2, 'forehead/forehead-scale-vert-incr': .4, 'asym/asym-mouth-2-l': .4, 'asym/asym-eye-1-r': .3}), dict(tan=.16, ruddy=.6, work=.15, brow=.5, freckles=.2), ['green kermes white', 'rose green white', 'weld woad white', 'woad2 madder white'], hair=(.115, .056, .021), iris=(.09, .11, .10))
def f(s, q):
    """young woman, not married: hair uncovered, plait wound at the back"""
    s.body(); s.hose((.42, .38, .31), high=.48); s.shoes((.06, .03, .025), top=.0); cuffia(s, (.50, .47, .41), out=.006, bag=.042, show=0.3); woman_dress(s, hem=.06, full=2.4, seed=172, stint=2); return clips(s, q, W_(s, 1.16, seed=171, lean=2, swing=.8, step_w=.06), L__(s, 173), U_(s, 174), R_(s, 175, 'hip'))
@person_('tessa', dict(sex=0, age=67, muscle=.25, weight=.50, tall=1.52, t={'nose/nose-hump-incr': .5, 'nose/nose-scale-depth-incr': .3, 'cheek/@-cheek-volume-decr': .7, 'cheek/@-cheek-bones-incr': .5, 'eyes/@-eye-bag-incr': .8, 'mouth/mouth-upperlip-volume-decr': .7, 'chin/chin-prominent-incr': .4, 'asym/asym-jaw-1-l': .5, 'asym/asym-eye-1-l': .5}), dict(tan=.34, ruddy=.5, work=.5, brow=.4, lines=1.3), ['black black white', 'blackb black white', 'walnut black white'], hair=(.40, .38, .34), iris=(.08, .08, .07))
def f(s, q):
    """widow: black dress, linen under the chin, large veil"""
    s.body(); s.hose((.05, .045, .045), high=.48); s.shoes((.03, .022, .02), top=.0); wimple(s, (.55, .52, .45)); cuffia(s, (.55, .52, .45), out=.006, bag=.004); veil(s, col=1., tint=2, w=.80, l=.86, front=.0, forehead=7.90, trans=.05, h=.0125, fab='wool', seed=8, lift=.0145); woman_dress(s, hem=.045, full=2.4, seed=182, sleeves='plain', neck=(.080, .060, .030)); return clips(s, q, W_(s, .68, seed=181, lean=7, swing=.35, stoop=.9, stiff=.3, step_w=.07), L__(s, 183, stoop=.8), S_(s, 184))
@person_('nannina', dict(sex=0, age=51, muscle=.50, weight=.84, tall=1.58, t={'nose/nose-scale-horiz-incr': .6, 'nose/nose-point-up': .2, 'head/head-round': .6, 'cheek/@-cheek-volume-incr': .6, 'neck/neck-double-incr': .7, 'chin/chin-width-incr': .4, 'mouth/mouth-scale-horiz-incr': .4, 'asym/asym-nose-1-r': .5, 'asym/asym-mouth-1-l': .6}), dict(tan=.50, ruddy=.95, work=.8, brow=.8, dirt=.15), ['russet walnut white', 'walnut black white', 'olive walnut white', 'woad2 walnut white'], hair=(.09, .06, .04), iris=(.055, .035, .02))
def f(s, q):
    """market woman: linen cap, sleeves pushed up, big apron"""
    s.body(); s.hose((.30, .26, .20), high=.48); s.shoes((.09, .06, .04), top=.0); cuffia(s, (.50, .45, .36), bag=.045, show=0.24); woman_dress(s, hem=.09, full=2.3, apron_=.52, seed=192, sleeves='rolled', wl=s.fit.waist + .02); return clips(s, q, T_(s, 191, left=1.), L__(s, 193, arms='hip'), C_(s, 196), W_(s, 1.0, seed=194, sway=1.3, step_w=.08), ('bend', lambda t: bend(s.sk, t, seed=195), 7.0, 0.))
@person_('lapa', dict(sex=0, age=28, muscle=.58, weight=.46, tall=1.62, t={'nose/nose-width1-incr': .4, 'nose/nose-hump-decr': .3, 'cheek/@-cheek-bones-incr': .5, 'chin/chin-triangle': .3, 'head/head-triangular': .3, 'mouth/mouth-lowerlip-volume-incr': .3, 'asym/asym-nose-2-l': .5, 'asym/asym-eye-1-l': .3}), dict(tan=.56, ruddy=.65, work=.8, brow=.8), ['madder2 walnut white', 'greyw walnut white', 'tan walnut white', 'woad walnut white'], hair=(.04, .024, .014), iris=(.05, .03, .016))
def f(s, q):
    """carries a basket on the head, on a ring of cloth"""
    s.body(); s.hose((.32, .28, .22), high=.48); s.shoes((.10, .065, .045), top=.0); cuffia(s, (.46, .41, .32), bag=.02, show=0.2); hp = s.VB[WB[:, BI['head']] > .5]; tp = hp[np.argmax(hp[:, 1])]; at = np.array([0, tp[1] + .004, tp[2] - .005]); blob(s, at + [0, .004, 0], (.17, .040, .17), 'head', (.36, .28, .18), 'ring', seed=3, rough=.08); basket(s, at + [0, .019, 0], 'head', r=.215, h=.15, fill='fruit'); woman_dress(s, hem=.10, full=2.2, apron_=.38, seed=202, sleeves='rolled'); return clips(s, q, ('walk', lambda t: carry(s.sk, t, 'head', speed=1.02, seed=201, lean=0, swing=.6, bounce=.6, sway=1.2, step_w=.06), dur(1.02, s.sk.tall), 1.02))
@person_('mea', dict(sex=0, age=25, muscle=.45, weight=.38, tall=1.56, t={'nose/nose-scale-vert-decr': .2, 'nose/nose-width2-incr': .3, 'head/head-diamond': .3, 'chin/chin-prominent-decr': .3, 'ears/@-ear-scale-incr': .2, 'eyebrows/eyebrows-trans-down': .2, 'asym/asym-mouth-1-r': .5, 'asym/asym-nose-1-r': .4}), dict(tan=.40, ruddy=.7, work=.6, brow=.9, freckles=.6), ['greyw walnut white', 'woad2 walnut white', 'undyed walnut white', 'russet walnut white'], hair=(.06, .035, .02), iris=(.07, .07, .05))
def f(s, q):
    """maid with a basket on the arm"""
    s.body(); s.hose((.32, .28, .22), high=.48); s.shoes((.09, .06, .04), top=.0); cuffia(s, (.52, .48, .40), out=.005, bag=.035, show=0.28); woman_dress(s, hem=.08, full=2.2, apron_=.42, seed=212, sleeves='plain'); return clips(s, q, W_(s, 1.22, seed=211, lean=3, swing=.8, step_w=.06), T_(s, 213), U_(s, 214), R_(s, 215, 'cross'), C_(s, 216))
@person_('sandra', dict(sex=0, age=37, muscle=.42, weight=.62, tall=1.64, t={'nose/nose-hump-incr': .2, 'nose/nose-scale-depth-incr': .3, 'head/head-rectangular': .3, 'cheek/@-cheek-volume-incr': .3, 'mouth/mouth-scale-horiz-incr': .3, 'chin/chin-cleft-incr': .2, 'forehead/forehead-scale-vert-incr': .3, 'asym/asym-eye-1-r': .5, 'asym/asym-jaw-1-r': .4}), dict(tan=.24, ruddy=.55, work=.3, brow=.6), ['weld russet white', 'madder woad white', 'russet green white', 'woad madder2 white'], hair=(.070, .037, .019), iris=(.08, .06, .035))
def f(s, q):
    """wife of a shopkeeper: contrasting sleeves, veil set far back"""
    s.body(); s.hose((.42, .38, .31), high=.48); s.shoes((.05, .032, .024), top=.0); hair(s, s.spec['hair'], .15, style='back', cards=760, width=.0115, puff=.004); cx = coil(s, s.spec['hair']); veil(s, col=(.56, .53, .46), w=.46, l=.44, front=.075, forehead=8.05, trans=.3, extra=(cx,), h=.0115, seed=12); woman_dress(s, hem=.05, full=2.5, seed=222, stint=2); return clips(s, q, W_(s, 1.04, seed=221, swing=.6, step_w=.055), U_(s, 223), T_(s, 224), R_(s, 225, 'hip'))
@person_('monna', dict(sex=0, age=57, muscle=.40, weight=.70, tall=1.55, t={'nose/nose-scale-vert-incr': .3, 'nose/nose-width2-incr': .4, 'cheek/@-cheek-volume-incr': .3, 'eyes/@-eye-bag-incr': .6, 'neck/neck-double-incr': .5, 'head/head-square': .2, 'mouth/mouth-upperlip-volume-decr': .4, 'asym/asym-nose-1-l': .5, 'asym/asym-mouth-2-l': .5}), dict(tan=.32, ruddy=.75, work=.4, brow=.6), ['murrey walnut white', 'blackb walnut white', 'green walnut white', 'walnut black white'], hair=(.20, .17, .14), iris=(.07, .055, .035))
def f(s, q):
    """neighbour: dress with whole sleeves, linen at the neck, veil"""
    s.body(); s.hose((.32, .28, .22), high=.48); s.shoes((.05, .035, .025), top=.0); cuffia(s, (.55, .51, .44), out=.006, bag=.006, show=0.16); veil(s, col=(.56, .53, .46), w=.58, l=.50, front=.015, forehead=7.93, trans=.2, h=.012, seed=14, lift=.0135); woman_dress(s, hem=.07, full=2.3, seed=232, sleeves='plain', neck=(.095, .090, .045), apron_=.34); hx = s.fit.ridge(.07)[0] * 0 + max(p[0] for p in s.VB[:13380] if abs(p[1] - s.sk.H['pelvis'][1] - .02) < .02 and abs(p[0]) < .30); basket(s, np.array([hx + .155, s.sk.H['pelvis'][1] - .035, .055]), 'pelvis', r=.150, h=.135, fill='cloth')
    return clips(s, q, T_(s, 231, load=True), ('walk', lambda t: carry(s.sk, t, 'hip', speed=.90, seed=233, sway=1.2, step_w=.075, swing=.7), dur(.90, s.sk.tall), .90), L__(s, 234, arms='one', load=True))
@person_('nora', dict(sex=0, age=49, muscle=.42, weight=.52, tall=1.57, t={'nose/nose-hump-incr': .4, 'nose/nose-point-down': .3, 'cheek/@-cheek-volume-decr': .4, 'head/head-oval': .3, 'chin/chin-prominent-incr': .3, 'eyes/@-eye-bag-incr': .5, 'asym/asym-jaw-1-l': .4, 'asym/asym-nose-2-r': .5}), dict(tan=.46, ruddy=.6, work=.8, brow=.7, lines=1.2), ['woad walnut white', 'russet walnut white', 'greyw black white'], hair=(.10, .08, .06), iris=(.05, .035, .02))
def f(s, q):
    """sits at her door and works wool"""
    s.body(); s.hose((.32, .28, .22), high=.48); s.shoes((.08, .055, .04), top=.0); cuffia(s, (.50, .45, .36), bag=.03, show=0.18); woman_dress(s, hem=.10, full=2.2, apron_=.42, seed=242, sleeves='plain'); stool(s, .42, (0, 0, -.35)); blob(s, np.array([0, 0, 0.]) + s.sk.H['spine1'] + [.02, .02, .20], (.16, .10, .12), 'pelvis', (.52, .47, .36), 'wool', seed=6, rough=.35); return clips(s, q, ('sit', lambda t: sit(s.sk, t, seed=241, seat=.42), 8.6, 0.))

def drop_under_hat(s, face=50, low=.008):
    """hair pressed under the hat goes, and none hangs before the face"""
    p_ = [q for q in s.parts if q.name == 'hair'][-1]; n = len(p_.bind) // 30; X = p_.bind.reshape(n, 30, 3); c, up, R, fw = s.hat; h = (X - c) @ up; f = np.degrees(np.arctan2(np.abs(X[:, :, 0]), (X - c) @ fw)); keep = (h[:, 9:] < low + .02).all(1) & (h[:, 15:].min(1) < -.01) & ~((f < face) & (h < .02)).any(1); keep_idx(p_, np.repeat(keep, 30))
def keep_idx(p_, k):
    ix = np.cumsum(k) - 1; p_.T = ix[p_.T[k[p_.T].all(1)]]
    for a in ('uv', 'col', 'dirt', 'seam', 'hem', 'W', 'bind', 'N'): setattr(p_, a, getattr(p_, a)[k])
    p_.n = int(k.sum())
def purse_at(s, r, g, y, deg, col, size=(.105, .12, .05), bone='pelvis', **k):
    X = r['X'][0][:g.n]; m = np.abs(g.uvp[:, 1] - (y - .09)) < .02; P = X[m]; c = P.mean(0); a = np.radians(deg); d = np.array([np.sin(a), 0, np.cos(a)]); q = P[np.argmax((P - c) @ d)]; return lump(s, r, q + d * size[2] * .30 + [0, 0.005, 0], bone, size, col, seed=s.seed, **k)

def make(name, quick=False):
    t = time.time(); c = CAST[name]; seed = 1 + sum(ord(x) * (i + 3) for i, x in enumerate(name)) % 997; s = Person(c['spec'], seed); s.name = name; s.sex_ = c['spec']['body']['sex'] > .5; runs = c['f'](s, quick); cull(s, [r for _, r in runs]); return s, runs, seed
def full(name, quick=False):
    t = time.time(); s, runs, seed = make(name, quick); from PIL import Image
    for (a, b), k in ((SK.head_maps(s.spec['skin'], seed), 'h'), (SK.hand_maps(s.spec['skin'], seed), 'f')):
        SK.save(a, OUT + name + f'_{k}.webp', True); SK.save(b, OUT + name + f'_{k}n.webp', False, 86)
        for q, n, sr in ((a, k, True), (b, k + 'n', False)): h, w = q.shape[:2]; q = np.clip(q, 0, 1)[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4, 3).mean((1, 3)); SK.save(q, OUT + name + f'_{n}_l.webp', sr, 82)
    build(s, runs, name); ready(); print(name, f'{time.time() - t:.0f} s', flush=True); return s, runs
def ready():
    """the list the page goes by: everybody whose files are whole and in the present format"""
    import glob, gzip, json; from os.path import basename, exists; o = []
    for p_ in sorted(glob.glob(OUT + '*_l.bin')):
        n = basename(p_)[:-6]; b = gzip.open(p_).read(200)
        if b'"v":2' in b and exists(OUT + n + '.bin') and all(exists(OUT + f'{n}_{k}{e}.webp') for k in ('h', 'hn', 'f', 'fn') for e in ('', '_l')): o.append(n)
    json.dump(o, open(OUT + 'ready.tmp', 'w')); os.replace(OUT + 'ready.tmp', OUT + 'ready.json'); return o
def sheet(s, runs, path, views=((0, 0), (0, 50), (.3, 180), (.6, 90))):
    from PIL import Image; r = runs[0][1]; im = []; PAL = {1: (.24, .055, .035), 2: (.022, .022, .026), 3: (.35, .26, .12)}
    def ps(f): return [(P[0], p_.T, p_.col * (np.array(PAL.get(p_.tint, (1, 1, 1))) if p_.tint else 1), N[0]) for p_, (P, N) in zip(s.parts, posed(s, r, [f]))]
    for t, y in views: im.append(look(ps(int(t * r['frames'])), yaw=y, size=(460, 980), ss=3))
    q = ps(0); h = s.sk.solve(np.array(0) if False else None) if False else None; hd = r['M'][0][BI['head']] @ np.r_[s.sk.H['head'], 1]
    for y in (15, 75): yy = np.radians(y); c = hd @ np.array([np.cos(yy), 0, -np.sin(yy)]); im.append(look(q, yaw=y, size=(620, 980), box=(c - .19, hd[1] - .26, c + .19, hd[1] + .34), ss=4))
    Image.fromarray(np.concatenate(im, 1)).save(path)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x[0] != '-']; q = '--quick' in sys.argv
    if '--list' in sys.argv:
        import glob, json; from os.path import basename; d = json.load(open(OUT + 'cast.json')) if os.path.exists(OUT + 'cast.json') else {}          # who is not built yet keeps the plan
        for p_ in sorted(x for x in glob.glob(OUT + '*.bin') if x[-6:] != '_l.bin'): import gzip, json; b = gzip.open(p_).read(); n = int.from_bytes(b[:4], 'little'); H_ = json.loads(b[4:4 + n]); d[basename(p_)[:-4]] = dict(clips=[c['name'] for c in H_['clips']], speed=next((c['speed'] for c in H_['clips'] if c['speed']), 0))
        json.dump(d, open(OUT + 'cast.json', 'w')); ready(); print(d); a = []; CAST.clear()
    for n in a or CAST:
        s, r = make(n, q)[:2] if '--look' in sys.argv else full(n, q)
        if '--look' in sys.argv: sheet(s, r, '/tmp/claude-0/s/681497673704/scratchpad/people/look_' + n + '.png')
