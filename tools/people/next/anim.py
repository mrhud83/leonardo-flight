"""How the people move. Every clip is a loop: clip(skel, t) with t = 0..1 gives a pose. Feet and hands are placed first, knees and elbows follow (two-bone reach).
The walk follows the usual measured human figures (written from general knowledge): 62 % of the cycle on the ground, hips 4 to 5 cm up and down and side to side, heel first, roll over the ball, toes leave last."""
import numpy as np
from body import *
relax = (.30, .26, .34, .42, .50)
def nrm(a): a = np.asarray(a, float); return a / (np.linalg.norm(a) + 1e-12)
def frame(d, n): x = nrm(d); z = nrm(np.asarray(n, float) - x * np.dot(n, x)); return np.stack([x, np.cross(z, x), z], 1)
def turn(v, ax, deg): return rot(ax, deg) @ np.asarray(v, float)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
class Skel:
    def __init__(s, V):
        s.V = V; s.H, s.T, _ = skeleton(V); H = s.H; s.W = weights(); s.leg = {}; s.arm = {}; s.hf = {}
        for d in 'LR':
            s.leg[d] = (np.linalg.norm(H['calf' + d] - H['thigh' + d]), np.linalg.norm(H['foot' + d] - H['calf' + d])); s.arm[d] = (np.linalg.norm(H['farm' + d] - H['uarm' + d]), np.linalg.norm(H['hand' + d] - H['farm' + d]))
            a, b, c = H['hand' + d], H['index1' + d], H['pinky1' + d]; n = np.cross(b - a, c - a) * (-1 if d == 'L' else 1); s.hf[d] = (nrm(H['middle1' + d] - a), nrm(n))      # hand: way of the fingers, and out of the palm
        s.sole = {}; bi = np.argmax(s.W, 1)
        for d in 'LR':
            m = np.where((bi == BI['foot' + d]) | (bi == BI['ball' + d]))[0]; m = m[m < 13380]; P = V[m]; an = H['foot' + d]; f = nrm((H['ball' + d] - an) * [1, 0, 1]); u = (P - an) @ f; low = P[:, 1] < .02; s.sole[d] = dict(f=f, heel=(u[low].min() + .018, an[1]), ball=((H['ball' + d] - an) @ f, an[1]), toe=u.max())
        s.legl = sum(s.leg['L']); s.hip = (H['thighL'] + H['thighR']) / 2; s.tall = V[:13380, 1].max()
    def solve(s, q):
        """q: root (offset of the pelvis), pel, sp (3 turns), nk, hd as (x, y, z) degrees; foot: {side: (ankle position, matrix of the foot, knee pole)}; hand: {side: dict(pos | dirs, pole, fing, palm)}; curl; clav"""
        H = s.H; g = {}; at = {}; E = lambda k: eul(*q.get(k, (0, 0, 0))); g['pelvis'] = E('pel'); at['pelvis'] = H['pelvis'] + q.get('root', np.zeros(3))
        for b, k in (('spine1', 'sp1'), ('spine2', 'sp2'), ('spine3', 'sp3'), ('neck', 'nk'), ('head', 'hd')): pa = PAR[b]; g[b] = g[pa] @ E(k); at[b] = at[pa] + g[pa] @ (H[b] - H[pa])
        for d in 'LR':
            e = 1 if d == 'L' else -1; c = 'clav' + d; up = q.get('clav' + d, (0, 0)); at[c] = at['spine3'] + g['spine3'] @ (H[c] - H['spine3']); g[c] = g['spine3'] @ rot((0, 0, 1), e * up[0]) @ rot((0, 1, 0), -e * up[1])
            u = 'uarm' + d; f = 'farm' + d; h = 'hand' + d; at[u] = at[c] + g[c] @ (H[u] - H[c]); a = q['hand' + d]; l1, l2 = s.arm[d]; C = g['spine3']
            if 'pos' in a: t = np.asarray(a['pos'], float); t = at[u] + (C @ (t - (H[u] + 0)) if a.get('chest') else t - at[u])
            else: t = at[u] + C @ (nrm(a['up']) * l1 + nrm(a['fore']) * l2)
            pole = C @ nrm(a['pole']) if 'pole' in a else None; v = t - at[u]; L_ = np.linalg.norm(v); m = (l1 + l2) * .995
            if L_ > m: v *= m / L_; L_ = m; t = at[u] + v
            if 'pos' in a: x = (l1 * l1 - l2 * l2 + L_ * L_) / (2 * L_); y = np.sqrt(max(l1 * l1 - x * x, 1e-8)); w = nrm(v); pp = nrm(pole - w * np.dot(pole, w)); el = at[u] + w * x + pp * y
            else: el = at[u] + C @ (nrm(a['up']) * l1)
            n1 = np.cross(el - at[u], t - el); n1 = nrm(n1) if np.linalg.norm(n1) > 2e-3 else nrm(np.cross(nrm(el - at[u]), C @ np.array([0, 0, 1.]))); n0 = nrm(np.cross(H[f] - H[u], H[h] - H[f])); g[u] = frame(el - at[u], n1) @ frame(H[f] - H[u], n0).T; at[f] = el; F1 = frame(t - el, n1) @ frame(H[h] - H[f], n0).T
            # hand: fingers point along fing, palm faces palm (chest frame); the forearm takes half of the roll
            hd, hp = s.hf[d]
            if 'fing' in a: tg = frame(C @ nrm(a['fing']), C @ nrm(a['palm'])) @ frame(hd, hp).T
            else: r = a.get('roll', 0); tg = rot(t - el, e * r) @ F1 @ (rot(np.cross(hd, hp), a.get('bend', 0)))
            rel = F1.T @ tg; ax = nrm(H[h] - H[f]); tw = 2 * np.arctan2(np.dot(np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]), ax) / 2, 1 + np.trace(rel)) if np.trace(rel) > -.99 else 0; tw = (tw + np.pi) % (2 * np.pi) - np.pi; g[f] = F1 @ rot(ax, np.degrees(tw) * .5); at[h] = t; g[h] = tg
            cl = a.get('curl', .35); cl = cl if isinstance(cl, (list, tuple)) else [cl] * 5; side = np.cross(hd, hp); spread = a.get('spread', 0)
            for i, fn in enumerate(('thumb', 'index', 'middle', 'ring', 'pinky')):
                for k in (1, 2, 3):
                    b = f'{fn}{k}{d}'; pa = PAR[b]; dr = nrm(s.T[b] - H[b])
                    if i: axs = nrm(np.cross(dr, hp)); R = rot(axs, cl[i] * (46, 62, 40)[k - 1]) @ (rot(hp, (i - 2) * spread * (1 if d == 'L' else -1)) if k == 1 else np.eye(3))
                    else: axs = nrm(np.cross(dr, nrm(hp * .55 + side * (.9 if np.dot(side, H['pinky1' + d] - H['index1' + d]) > 0 else -.9)))); R = rot(axs, cl[0] * (22, 38, 48)[k - 1])
                    g[b] = g[pa] @ R; at[b] = at[pa] + g[pa] @ (H[b] - H[pa])
            # leg
            th, ca, fo, ba = 'thigh' + d, 'calf' + d, 'foot' + d, 'ball' + d; at[th] = at['pelvis'] + g['pelvis'] @ (H[th] - H['pelvis']); t, Rf, pole = q['foot' + d][:3]; toe = q['foot' + d][3] if len(q['foot' + d]) > 3 else 0; l1, l2 = s.leg[d]; v = t - at[th]; L_ = np.linalg.norm(v); m = (l1 + l2) * .9985
            if L_ > m: v *= m / L_; L_ = m; t = at[th] + v
            x = (l1 * l1 - l2 * l2 + L_ * L_) / (2 * L_); y = np.sqrt(max(l1 * l1 - x * x, 1e-8)); w = nrm(v); pp = nrm(pole - w * np.dot(pole, w)); kn = at[th] + w * x + pp * y; n1 = np.cross(kn - at[th], t - kn); n1 = nrm(np.cross(w, pp)) * -1 if False else nrm(np.cross(pp, w)); n0f = np.array([0, 0, 1.]); n0 = nrm(np.cross(n0f - nrm(H[fo] - H[th]) * np.dot(n0f, nrm(H[fo] - H[th])), nrm(H[fo] - H[th])))
            g[th] = frame(kn - at[th], n1) @ frame(H[ca] - H[th], n0).T; at[ca] = kn; g[ca] = frame(t - kn, n1) @ frame(H[fo] - H[ca], n0).T; at[fo] = t; g[fo] = Rf; g[ba] = Rf @ rot((1, 0, 0), -toe); at[ba] = at[fo] + g[fo] @ (H[ba] - H[fo])
        M = np.zeros((len(ALL), 3, 4))
        for b in ALL: M[BI[b], :, :3] = g[b]; M[BI[b], :, 3] = at[b] - g[b] @ H[b]
        s.at = at; s.g = g; return M
def wave(t, seed, harm=(1, 2, 3, 4), fall=1.2):
    """slow wandering that closes on itself, about -1..1"""
    r = np.random.default_rng(int(seed)); return sum(r.normal() / k ** fall * np.sin(2 * np.pi * (k * t + r.random())) for k in harm) * .62
def bump(t, a, b, c, d): return sm(a, b, t) * (1 - sm(c, d, t))
def walk(s, t, speed=1.25, stride=None, step_w=.085, bounce=1., sway=1., swing=1., lean=3., head=0., toe_out=7., stiff=0., seed=1, strides=2, arms=None, stoop=0., turnout=0., clear=1., slack=0.):
    """t 0..1 covers `strides` double steps. Returns the pose with the person walking on the spot (the ground runs back at `speed`)."""
    S = stride or .80 * s.tall * (speed / 1.35) ** .42; T = S / speed; ph = t * strides; c = ph % 1; W = 2 * np.pi; q = {}; e_ = lambda k, a: a * wave(t, seed * 31 + k)
    yp = -.021 * bounce * np.cos(2 * W * (c - .055)) * (S / 1.36) ** 1.4; drop = -.012 - .030 * (S / 1.4) ** 2 - .02 * stiff - slack
    xp = .019 * sway * np.sin(W * (c - .02)) * 1.; zp = .012 * np.sin(2 * W * (c + .18)); q['root'] = np.array([xp + e_(1, .004), yp + drop + e_(2, .002), zp])
    ryaw = -5.5 * (S / 1.4) * np.cos(W * (c - .02)); rlist = 3.2 * sway * np.sin(W * (c + .02)) + 1.0 * np.sin(2 * W * c); q['pel'] = (lean * .35 + 1.2 * np.sin(2 * W * (c + .1)) + stoop * .15, ryaw, -rlist)
    sh = 9.5 * swing * np.cos(W * (c - .05)) * (S / 1.4); q['sp1'] = (lean * .25 + stoop * .28, sh * .35 - ryaw * .3, rlist * .5); q['sp2'] = (lean * .2 + stoop * .3 + 1. * np.sin(2 * W * (c + .2)), sh * .4 - ryaw * .4, rlist * .45); q['sp3'] = (stoop * .32 + e_(3, .7), sh * .25 - ryaw * .3, rlist * .2 + e_(4, .6))
    q['nk'] = (-stoop * .35 - lean * .3 + 2, -sh * .5 + e_(5, 1.6), -rlist * .1); q['hd'] = (head - stoop * .55 - lean * .4 - 1.3 * np.sin(2 * W * (c + .2)), -sh * .45 + e_(6, 3.), -rlist * .08 + e_(7, 1.2)); 
    for d, off in (('L', 0.), ('R', .5)):
        e = 1 if d == 'L' else -1; p = (c - off) % 1; so = s.sole[d]; h = so['heel'][1]; yaw = e * (toe_out + turnout) + e_(8 + off * 2, 1.); hx = s.H['thigh' + d][0] * .0 + e * step_w * .5 + e_(10 + off * 2, .004); st = .62; fwd = lambda a, b=0: np.array([hx, 0, .29 * S - speed * T * a + b])       # the place of the heel strike runs back with the ground
        Fy = rot((0, 1, 0), yaw - np.degrees(np.arctan2(so['f'][0], so['f'][2]))); f = Fy @ so['f']; hl, bl = so['heel'][0], so['ball'][0]; toe = 0.
        def foot(pitch, piv, a):      # ankle when the foot is turned by pitch (toes up +) about a point of its sole, piv metres in front of the ankle
            R = rot(np.cross(f, [0, 1, 0]), pitch) @ Fy; base_ = fwd(a) + np.array([0, h, 0]); return base_ + f * piv + np.array([0, -h, 0]) + (rot(np.cross(f, [0, 1, 0]), pitch) @ (-f * piv + np.array([0, h, 0]))), R
        lift = 24 * (1 - stiff * .6) * min(1, S / 1.3); push = 46 * min(1, S / 1.35) * (1 - stiff * .4)
        if p < st:
            a = lift * (1 - sm(0, .115, p)); b = push * (max(0, p - .36) / (st - .36)) ** 1.7
            if b > 0: A, R = foot(-b, bl, p); toe = b * .82
            else: A, R = foot(a, hl, p)
        else:
            u = (p - st) / (1 - st); b = push; A0, _ = foot(-b, bl, st); A0m, _ = foot(-push * (max(0, st - .004 - .36) / (st - .36)) ** 1.7, bl, st - .004); A1, _ = foot(lift, hl, 1.); A1 = A1 + np.array([0, 0, S]) ; v0 = (A0 - A0m) / .004 * (1 - st); v1 = np.array([0, -.10, -speed * T * .55 * (1 - st)])
            u2, u3 = u * u, u ** 3; A = A0 * (2 * u3 - 3 * u2 + 1) + v0 * (u3 - 2 * u2 + u) + A1 * (3 * u2 - 2 * u3) + v1 * (u3 - u2); A[1] += .028 * clear * np.sin(np.pi * u) ** 1.5; pit = -b + (b + lift) * sm(-.10, .80, u) if u < 1 else lift; R = rot(np.cross(f, [0, 1, 0]), pit) @ Fy; toe = b * .82 * (1 - sm(0, .35, u))
        kn = nrm(rot((0, 1, 0), yaw * .55) @ np.array([0, 0, 1.])); q['foot' + d] = (A, R, kn, toe)
        # arm: against the leg of the same side
        w = np.cos(W * (p - .08)); w2 = np.cos(W * (p - .17)); up = -4 - 19 * swing * w * (S / 1.4) + e_(12 + off * 2, 1.5) - lean * .5 + stoop * .5; el = 17 + 13 * swing * (1 - w2) * .5 * 1.5 + e_(14 + off * 2, 2.5); ab = 9 + 2 * w; a = turn(turn((0, -1, 0), (1, 0, 0), -up if False else up * -1 * -1), (0, 0, 1), e * ab)
        fo = turn(turn((0, -1, 0), (1, 0, 0), up - el), (0, 0, 1), e * (ab - 7)); hd = turn(turn((0, -1, 0), (1, 0, 0), up - el * .8 + 5 * w2), (0, 0, 1), e * (ab - 13)); q['hand' + d] = dict(up=a, fore=fo, fing=hd, palm=(-e, 0, -.45), curl=relax, spread=-7); q['clav' + d] = (0, 2.5 * w)
    if arms: arms(s, q, t, c)
    return q
def locals_(M):
    """turns of each bone in its parent's frame, and the way of the pelvis"""
    g = M[:, :, :3]; return {b: (g[BI[PAR[b]]].T if PAR[b] else np.eye(3)) @ g[BI[b]] for b in ALL}
def easein(sk, M, a):
    """from the rest pose (a = 0) to pose M (a = 1)"""
    from scipy.spatial.transform import Rotation as Ro
    R = {b: Ro.from_rotvec(Ro.from_matrix(r).as_rotvec() * a).as_matrix() for b, r in locals_(M).items()}; H = sk.H['pelvis']; root = (M[BI['pelvis']] @ np.r_[H, 1] - H) * a; return pose(sk.H, R, root)
def stand_feet(s, q, seed, width=.17, open_=14, ahead=.07, shift=0.):
    """feet that stay where they are"""
    r = np.random.default_rng(int(seed) * 13 + 5); side = 1 if r.random() < .5 else -1
    for d in 'LR':
        e = 1 if d == 'L' else -1; so = s.sole[d]; yaw = e * (open_ + r.normal(0, 4) + 9 * (e == side)); Fy = rot((0, 1, 0), yaw - np.degrees(np.arctan2(so['f'][0], so['f'][2]))); q['foot' + d] = (np.array([e * width / 2, so['heel'][1], ahead * (.5 if e == side else -.5)]), Fy, nrm(rot((0, 1, 0), yaw * .7) @ np.array([0, 0, 1.])))
    return side
def stand(s, t, seed=1, width=.17, turn_=0., stoop=0., lively=1., look=0., open_=14, ahead=.07):
    """weight wanders from one leg to the other, chest breathes, head follows its own thoughts"""
    q = {}; stand_feet(s, q, seed, width, open_, ahead); w = lambda k, a: a * wave(t, seed * 37 + k, (1, 2, 3)); lean = np.tanh(1.6 * wave(t, seed * 37 + 90, (1, 2), 1.) + (.7 if seed % 2 else -.7)); br = np.sin(2 * np.pi * t * 3); x = lean * width * .40; ar = np.random.default_rng(int(seed) * 19 + 4); el_ = ar.permutation([ar.uniform(6, 14), ar.uniform(20, 34)]); up_ = ar.uniform(-2, 7, 2)
    q['root'] = np.array([x, -.012 - .010 * abs(lean) + .001 * br, w(1, .010)]); q['pel'] = (1 + stoop * .2 + w(2, 1.), turn_ * .3 + w(3, 3.), -5.6 * lean); q['sp1'] = (1 + stoop * .25 + w(4, 1.), turn_ * .25 + w(5, 1.5), 3.5 * lean); q['sp2'] = (-1 + stoop * .3 + .5 * br, turn_ * .25 + w(6, 1.5), 2.9 * lean + w(7, .7)); q['sp3'] = (stoop * .3 - .6 * br, turn_ * .2 + w(8, 1.5), 1.0 * lean); q['nk'] = (2 - stoop * .3 + w(9, 2.) * lively, w(10, 6) * lively, w(11, 1.8)); q['hd'] = (look - stoop * .5 + w(12, 3.) * lively, w(13, 9) * lively, w(14, 3.) * lively)
    for d in 'LR': e = 1 if d == 'L' else -1; k = 20 + 10 * (d == 'R'); u = up_[int(d == 'R')] + w(k, 2.5); q['hand' + d] = hang(e, u, el_[int(d == 'R')] + w(k + 1, 4), 5.5 + w(k + 2, 1.5)); q['clav' + d] = (w(k + 3, 1.2) + .5 * br, 0)
    return q
def hang(e, up, el, ab):
    a = turn(turn((0, -1, 0), (1, 0, 0), up), (0, 0, 1), e * ab); f = turn(turn((0, -1, 0), (1, 0, 0), up - el), (0, 0, 1), e * (ab - 6)); h = turn(turn((0, -1, 0), (1, 0, 0), up - el * .8), (0, 0, 1), e * (ab - 12)); return dict(up=a, fore=f, fing=h, palm=(-e, 0, -.45), curl=relax, spread=-7)
def reach(s, d, pos, pole, fing, palm, curl=relax, spread=-6):
    """hand at a place in the frame of the chest, metres from the shoulder: right/left, up, forward (scaled to the body)"""
    k = s.tall / 1.7; e = 1 if d == 'L' else -1; return dict(pos=s.H['uarm' + d] + np.array([pos[0] * e, pos[1], pos[2]]) * k, chest=True, pole=(pole[0] * e, pole[1], pole[2]), fing=(fing[0] * e, fing[1], fing[2]), palm=(palm[0] * e, palm[1], palm[2]), curl=curl, spread=spread)
def mixarm(s, a, b, w):
    """between two ways of holding an arm: both turned into places first"""
    if w <= 0: return a
    if w >= 1: return b
    def pl(x, d):
        if 'pos' in x: return np.asarray(x['pos'])
        l1, l2 = s.arm[d]; return s.H['uarm' + d] + nrm(x['up']) * l1 + nrm(x['fore']) * l2
    raise NotImplementedError
def talk(s, t, seed=1, right=1., left=.0, load=False, **k):
    """speaks with the hands: the right goes up, opens, beats, and comes down again; the left holds the belt or joins in"""
    q = stand(s, t, seed, **k); r = np.random.default_rng(int(seed) * 7 + 2); a0 = r.uniform(.05, .12)
    act = bump(t, a0, a0 + .09, .52, .64) ; act2 = bump(t, .72, .80, .88, .97) * .7; g = max(act, act2); bt = np.sin(2 * np.pi * (t * 11)) * act * .022 + np.sin(2 * np.pi * (t * 7)) * .014 * act2; L_ = lambda a, b: np.asarray(a, float) * (1 - g) + np.asarray(b, float) * g; sw = wave(t, seed + 5, (3, 5, 7), .4)
    q['handR'] = reach(s, 'R', L_((.07, -.50, .10), (-.05 + .05 * sw, -.20 + bt, .34 + .03 * sw)), L_((.6, -.2, -1), (.8, -.7, -.3)), L_((-.1, -1, .25), (-.15 + .25 * sw, .35 + bt * 6, 1.)), L_((-1, 0, -.4), (-.75, .75, .05)), curl=[.25, *(np.array([.30, .38, .46, .52]) * (1 - .55 * g))], spread=-6 + 5 * g); q['clavR'] = (3 * g, 3 * g)
    j = left * bump(t, .30, .38, .55, .66); K = lambda a, b: np.asarray(a, float) * (1 - j) + np.asarray(b, float) * j; q['handL'] = reach(s, 'L', K((-.045, -.33, .155), (-.05, -.24, .33)), K((1, -.35, -.35), (.8, -.7, -.3)), K((-.95, -.15, .35), (-.2, .3, 1)), K((-.1, .25, -1), (-.8, .7, 0)), curl=[.3, .45, .55, .62, .66]); q['hd'] = (q['hd'][0] + 3.5 * np.sin(2 * np.pi * t * 5) * g, q['hd'][1], q['hd'][2] + 3 * g); hipload(s, q) if load else None; return q
def plankload(s, q):
    """left hand up, steadying what lies on the left shoulder"""
    q['handL'] = reach(s, 'L', (.020, .030, .265), (.95, -.8, .2), (-.30, .85, .10), (-.35, .10, -1), curl=[.35, .5, .6, .65, .7]); q['clavL'] = (5, 4); q['nk'] = (q['nk'][0], q['nk'][1], q['nk'][2] - 4); q['hd'] = (q['hd'][0], q['hd'][1] * .6, q['hd'][2] - 5); return q
def hipload(s, q):
    """a basket held against the left hip, the body leaning a little away from it"""
    q['handL'] = reach(s, 'L', (.175, -.335, .135), (1, .1, -.6), (-.15, -.35, .92), (-.90, -.35, -.1), curl=[.3, .5, .6, .6, .6]); q['clavL'] = (2, 0); q['sp1'] = (q['sp1'][0], q['sp1'][1], q['sp1'][2] - 3); q['sp2'] = (q['sp2'][0], q['sp2'][1], q['sp2'][2] - 3); return q
GRIP = [.5, .75, .8, .85, .9]
def chestof(q): E = lambda k: eul(*q.get(k, (0, 0, 0))); return E('pel') @ E('sp1') @ E('sp2') @ E('sp3')
def grasp(s, q, d, G, T, f, pole):
    """the hand d holds a stick at the place G (world); T: way of the stick towards the thumb, f: roughly where the fingers point"""
    T = nrm(T); f = np.asarray(f, float); f = nrm(f - T * np.dot(f, T)); p = np.cross(T, f) if d == 'R' else np.cross(f, T); C = chestof(q); q['hand' + d] = dict(pos=np.asarray(G) - f * .085 - p * .025, pole=pole, fing=C.T @ f, palm=C.T @ p, curl=GRIP, spread=-8)
def broomlen(s): return .66 * s.tall          # from the hand to the tips of the twigs
def broomstand(s, t, seed=1, **k):
    """the broom stands on the ground beside him, one hand round the stick"""
    q = listen(s, t, seed, arms='one', **k); L = broomlen(s); w = wave(t, seed + 3, (1, 2)); T = nrm([.05 + .010 * w, 1., -.10]); B = np.array([-.33, .02, .20]); grasp(s, q, 'R', B + T * L, T, (.35, 0, 1), (-1, -.5, -.6)); return q
def broomwalk(s, t, **k):
    """carried in the hand like a staff, its twigs behind and just off the ground"""
    q = walk(s, t, **k); L = broomlen(s); T = nrm([.06, 1., .52 + .05 * np.sin(4 * np.pi * t)]); G = np.array([-.285, L * .88 + .10 + .012 * np.sin(8 * np.pi * t), .16 + .06 * np.sin(4 * np.pi * t + 2)]) + np.asarray(q['root'], float) * [1, 0, 1]; grasp(s, q, 'R', G, T, (.25, 0, 1), (-1, -.4, -.8)); return q
def sweep(s, t, seed=1, n=5, **k):
    """short strokes from right to left, each a little different; now and then he knocks the twigs on the ground"""
    q = stand(s, t, seed, width=.24, ahead=.16, lively=.4, **k); u = t * n; i = int(u) % n; f = u - int(u); r = np.random.default_rng(int(seed) * 11 + i); r2 = np.random.default_rng(int(seed) * 11 + (i + 1) % n); a = float(sm(.02, .46, f)); b = float(sm(.52, .98, f)); x0, x1, x2 = -.34 + r.uniform(-.05, .05), .26 + r.uniform(-.06, .08), -.34 + r2.uniform(-.05, .05) if False else -.34 + np.random.default_rng(int(seed) * 11 + (i + 1) % n).uniform(-.05, .05)
    x = x0 + (x1 - x0) * a + (x2 - x1) * b; z = .74 + .07 * np.sin(np.pi * a) * (1 - b) + .02 * np.sin(2 * np.pi * t); y = .040 + .085 * np.sin(np.pi * b) * (b < 1); m = (x + .04) / .3; L = broomlen(s); T = nrm([-.20 * m - .10, .90, -.46]); G = np.array([x, y, z]) + T * L
    q['root'] = np.asarray(q['root'], float) + np.array([.030 * m, -.035, .015]); addq(q, 'pel', (6, 3 * m, 0)); addq(q, 'sp1', (6, 4 * m, 0)); addq(q, 'sp2', (6, 5 * m, 0)); addq(q, 'sp3', (4, 5 * m, 0)); addq(q, 'nk', (6, -4 * m, 0)); addq(q, 'hd', (6, -2 * m, 0)); grasp(s, q, 'R', G, T, (.55, 0, .85), (-1, -.5, -.5)); grasp(s, q, 'L', G + T * .24, T, (-.75, .0, .65), (1, -.75, -.1)); return q
def counter(s, t, seed=1, top=.90, how='both', **k):
    """at a counter or sill. both: the weight on both hands; one: one hand on the board, the other in the belt; goods: the hands set small things straight; lean: on the forearms"""
    q = stand(s, t, seed, lively=.9, ahead=.02, **k); w = lambda n, a: a * wave(t, seed * 47 + n, (1, 2)); g = .5 + .5 * np.tanh(2 * wave(t, seed * 47 + 9, (1, 2), .8)); b = dict(both=(5, 4, 3), one=(3, 2, 2), goods=(7, 6, 6), lean=(17, 9, 8))[how]
    q['root'] = np.asarray(q['root'], float) + np.array([0, -.006 - .030 * (how == 'lean'), .030 + .025 * g - .095 * (how == 'lean')]); addq(q, 'pel', (b[0] + 3 * g, 0, 0)); addq(q, 'sp1', (b[1] + 2 * g, 0, 0)); addq(q, 'sp2', (b[2] + 3 * g, 0, 0)); dn = bump(t, .12, .2, .38, .46) + bump(t, .66, .72, .80, .88); dn = .35 + .65 * dn if how == 'goods' else dn; addq(q, 'nk', (8 * dn - 8 * (how == 'lean'), 0, 0)); addq(q, 'hd', (14 * dn - 4 - 9 * (how == 'lean'), 0, 0)); C = chestof(q)
    if how == 'lean':          # one hand lies over the other wrist
        for d in 'LR': e = 1 if d == 'L' else -1; q['hand' + d] = dict(pos=np.array([e * .085 + w(1, .006), top + (.050 if d == 'L' else .088), .400 + (.02 if d == 'R' else 0)]), pole=(e, -.9, -.5), fing=C.T @ nrm([-.90 * e, -.06, .45]), palm=C.T @ np.array([0, -1., -.05]), curl=[.2, .3, .36, .42, .48], spread=-5)
        return q
    for d in 'LR':
        e = 1 if d == 'L' else -1; free_ = how == 'one' and d == ('R' if seed % 2 else 'L')
        if free_: q['hand' + d] = reach(s, d, (-.03, -.36, .16), (1, -.2, -.5), (-.85, -.35, .25), (-.2, .1, -1), curl=[.1, .55, .65, .7, .75]); continue
        mv = np.array([.030 * np.sin(2 * np.pi * (2 * t + .3 * (e > 0))), .018 * max(0, np.sin(2 * np.pi * (4 * t + .25 * (e > 0)))), .035 * np.sin(2 * np.pi * (3 * t + .4 * (e > 0)))]) * (how == 'goods'); c = [.12, .10, .14, .18, .24] if how != 'goods' else [.35, .38, .42, .50, .58]
        q['hand' + d] = dict(pos=np.array([e * ((.10 if how == 'goods' else .17) + (.05 if d == 'L' else .0)) + w(1, .004), top + .045, .335 + (.03 if d == 'R' else 0)]) + mv, pole=(e * .55, -.5, -.8), fing=C.T @ nrm([-.45 * e, -.10, .9]), palm=C.T @ np.array([0, -1., -.1]), curl=c, spread=6 if how != 'goods' else -3)
    return q
def shave(s, t, seed=1, **k):
    """barber: bent over somebody who sits before him, one hand steadies the head, the other draws the blade down in short strokes and wipes it"""
    q = stand(s, t, seed, lively=.4, width=.22, ahead=.10, **k); n = 6; u = t * n; f = u - int(u); st = float(sm(.15, .7, f) * (1 - sm(.78, .98, f))); wp = bump(t, .44, .50, .54, .60); addq(q, 'pel', (7, 0, 0)); addq(q, 'sp1', (7, 0, 0)); addq(q, 'sp2', (7, -3, 0)); addq(q, 'sp3', (5, 0, 0)); addq(q, 'nk', (10 - 3 * wp, 3, 0)); addq(q, 'hd', (12 - 5 * wp, 4, 5)); q['root'] = np.asarray(q['root'], float) + np.array([0, -.02, -.03]); C = chestof(q); A = np.array([-.09 + .012 * np.sin(6.283 * t * 2), 1.20 - .075 * st, .50]); B = np.array([.02, 1.02, .34]); A = A * (1 - wp) + B * wp
    q['handR'] = dict(pos=A, pole=(-1, -.3, -.5), fing=C.T @ nrm([.55, .10 - .5 * st, .80]), palm=C.T @ nrm([.7, -.45, -.5]), curl=[.35, .30, .42, .6, .7], spread=-4); q['handL'] = dict(pos=np.array([.115, 1.315 - .2 * wp, .47 - .06 * wp]), pole=(1, -.2, -.5), fing=C.T @ nrm([-.45, .25, .85]), palm=C.T @ nrm([-.55, -.75, .1]), curl=[.15, .18, .22, .28, .35], spread=4); return q
def play(s, t, seed=1, seat=.45, **k):
    """dice at a table .72 high whose near edge stands .02 m behind his toes: shakes them in the closed hand, throws, looks, pushes a coin over, leans back"""
    q = sit(s, t, seed, seat=seat, **k); w = lambda n, a: a * wave(t, seed * 47 + n, (1, 2, 3)); sh = bump(t, .05, .09, .24, .27); th = bump(t, .25, .30, .36, .44); co = bump(t, .52, .60, .68, .76); bk = bump(t, .78, .84, .93, .99); addq(q, 'sp1', (4 - 5 * bk + 3 * th, 0, 0)); addq(q, 'sp2', (4 - 4 * bk + 3 * th, w(1, 2), 0)); addq(q, 'nk', (9 - 9 * bk, 0, 0)); addq(q, 'hd', (11 - 14 * bk + 3 * np.sin(6.283 * t * 9) * bk, w(2, 7), w(3, 3))); C = chestof(q); rt = q['root']
    j = .016 * np.sin(6.283 * t * 46) * sh; R0, R1, R2, R3 = np.array([-.17, .775, .07]), np.array([-.13, .90, .10]), np.array([-.05, .785, .33]), np.array([.02, .768, .30]); R = R0 * (1 - sh) + R1 * sh + np.array([j * .5, j, 0]); R = R * (1 - th) + R2 * th; R = R * (1 - co) + R3 * co + np.array([0, .03, 0]) * np.sin(np.pi * np.clip((t - .52) / .08, 0, 1)); cl = .62 * sh * (1 - th) - .20 * th
    q['handR'] = dict(pos=R, pole=(-.6, -1., -.25), fing=C.T @ nrm([.35, .05 - .25 * th, .9]), palm=C.T @ nrm([.45 * sh, -1, -.05 + .2 * sh]), curl=[.25 + cl * .4, .30 + cl, .36 + cl, .42 + cl, .48 + cl], spread=-5 + 6 * th); q['handL'] = dict(pos=np.array([.165 + w(4, .006), .772, .045 + w(5, .01)]), pole=(.6, -1., -.25), fing=C.T @ nrm([-.72, .0, .62]), palm=C.T @ nrm([0, -1, .05]), curl=[.22, .30, .34, .40, .48], spread=-3); return q
def chess(s, t, seed=1, seat=.45, **k):
    """the same table, but thinking: the chin on the right hand, then a piece is moved, then he waits with folded arms on the board's edge"""
    q = sit(s, t, seed, seat=seat, **k); w = lambda n, a: a * wave(t, seed * 53 + n, (1, 2, 3)); mv = bump(t, .44, .52, .62, .70); g = 1 - bump(t, .40, .48, .86, .96); addq(q, 'sp1', (9 + 2 * g, 0, 0)); addq(q, 'sp2', (8 + 2 * g, w(1, 1.5), -2 * g)); addq(q, 'sp3', (4, 0, 0)); addq(q, 'nk', (7 - 3 * g, 0, 0)); addq(q, 'hd', (9 - 3 * g + w(2, 2), w(3, 5), 3 * g + w(4, 2))); C = chestof(q); s.solve(q); ch = s.at['head'] + s.g['head'] @ np.array([-.030, .022, .078]) * s.tall / 1.7
    R1, R2 = np.array([.02, .790 + .05 * np.sin(np.pi * np.clip((t - .52) / .10, 0, 1)), .30 + .07 * float(sm(.52, .62, t))]), np.array([-.10, .770, .07]); l = lambda a, b, c: np.asarray(a, float) * g + (np.asarray(b, float) * mv + np.asarray(c, float) * (1 - mv)) * (1 - g); cu = l([.35, .55, .62, .70, .76], [.45, .42, .62, .72, .78], [.22, .30, .34, .40, .48])
    q['handR'] = dict(pos=l(ch - [.010, .075, .012], R1, R2), pole=(-.75, -1., -.1), fing=C.T @ nrm(l((.30, .90, .05), (.25, -.45, .85), (.85, 0, .5))), palm=C.T @ nrm(l((.25, .15, -1), (.2, -.85, -.45), (0, -1, .05))), curl=list(cu), spread=-5); q['handL'] = dict(pos=np.array([.12 + w(5, .005), .772, .050 + w(6, .006)]), pole=(.7, -1., -.2), fing=C.T @ nrm([-.90, .0, .40]), palm=C.T @ nrm([0, -1, .05]), curl=[.22, .30, .34, .40, .48], spread=-4); return q
def swing(el): return np.array([0, np.sin(np.radians(el)), np.cos(np.radians(el))]), np.array([0, -np.cos(np.radians(el)), np.sin(np.radians(el))])          # a tool that points forward and up by el degrees, and the way its edge looks
def blow(u):
    """one stroke, u 0..1 -> how high the tool is: slow up, fast down, a small bounce, rest"""
    up = float(sm(.06, .52, u)); dn = float(np.clip((u - .56) / .13, 0, 1)) ** 2.1; bo = .10 * np.sin(np.pi * np.clip((u - .69) / .16, 0, 1)); return up * (1 - dn) + bo
def strokes(t, parts):
    """parts: (from, to, number, height). Returns height 0..1 and how busy"""
    for a, b, n, h in parts:
        if a <= t < b: u = (t - a) / (b - a) * n; i = int(u); return h * (.86 + .14 * np.sin(i * 2.3 + 1)) * blow(u - i), 1.
    return 0., 0.
def toolstand(s, t, seed=1, both=False, **k):
    """the tool hangs from the right hand, pointing forward"""
    q = listen(s, t, seed, arms='one', **k); w = wave(t, seed + 4, (1, 2)); T, f = swing(8 + 5 * w); grasp(s, q, 'R', np.array([-.285 + .004 * w, .445 * s.tall, .075 + .010 * w]), T + [.10, 0, 0], f, (-1, -.2, -.7)); grasp(s, q, 'L', np.array([.285, .440 * s.tall, .05 + .008 * w]), (.10, -.42, .90), (0, -.90, -.42), (1, -.2, -.7)) if both else None; return q
def chop(s, t, seed=1, top=.82, **k):
    """butcher at the block: four blows, turns the piece, three blows, wipes the board with the side of the hand. The cleaver goes up to the chest, not over the head (our guess), so that the sleeve can follow"""
    q = stand(s, t, seed, width=.25, ahead=.10, lively=.5, **k); h, on = strokes(t, ((.03, .33, 4, .58), (.52, .74, 3, .68))); w = lambda n, a: a * wave(t, seed * 43 + n, (1, 2, 3)); tu = bump(t, .36, .40, .46, .50); wi = bump(t, .78, .82, .92, .97); el = 16 + 112 * h; T, f = swing(el); G = np.array([-.10 - .05 * h - .05 * (tu + wi), top + .058 + .46 * h + .03 * (tu + wi), .32 - .03 * h - .05 * (tu + wi)])
    addq(q, 'pel', (6 - 3 * h, 0, 0)); addq(q, 'sp1', (7 - 5 * h, -5 * h, 0)); addq(q, 'sp2', (7 - 5 * h, -6 * h, 0)); addq(q, 'sp3', (4 - 2 * h, -4 * h, 0)); addq(q, 'nk', (9, 5 * h, 0)); addq(q, 'hd', (12 + 2 * h, 7 * h + w(1, 2), 0)); q['root'] = np.asarray(q['root'], float) + [0, -.012, -.01]; grasp(s, q, 'R', G, T + [.10, 0, 0], f, (-1, -.35 - .5 * h, -.5)); C = chestof(q); L = np.array([.150 + w(2, .004) - .07 * tu + .05 * wi * np.sin(6.283 * t * 12), top + .078 + .03 * tu - .030 * wi, .40 + .035 * np.sin(6.283 * t * 6) * tu]); q['handL'] = dict(pos=L, pole=(1, -.5, -.6), fing=C.T @ nrm([-.55, -.15, .8]), palm=C.T @ nrm([-.1, -1, .05]), curl=[.3, .32, .36, .42, .5], spread=2); return q
def hammer(s, t, seed=1, top=.62, **k):
    """smith at the anvil: a hard blow and a light one, turns the iron, looks at it"""
    q = stand(s, t, seed, width=.30, ahead=.14, lively=.5, **k); h, on = strokes(t, ((.02, .22, 3, 1.), (.22, .30, 2, .25), (.40, .66, 4, .95), (.66, .74, 2, .22))); w = lambda n, a: a * wave(t, seed * 41 + n, (1, 2, 3)); lo = bump(t, .78, .84, .93, .99); el = 14 + 118 * h - 30 * lo; T, f = swing(el); G = np.array([-.10 - .06 * h - .16 * lo, top + .025 + .52 * h + .09 * lo, .26 - .05 * h - .10 * lo])
    addq(q, 'pel', (9 - 4 * h - 5 * lo, 0, 0)); addq(q, 'sp1', (9 - 6 * h - 5 * lo, -6 * h, 0)); addq(q, 'sp2', (9 - 6 * h - 5 * lo, -7 * h, 0)); addq(q, 'sp3', (5 - 3 * h, -5 * h, 0)); addq(q, 'nk', (4, 6 * h, 0)); addq(q, 'hd', (6 + 4 * h + 8 * lo, 9 * h + w(1, 2), 0)); q['root'] = np.asarray(q['root'], float) + [0, -.030, -.03]; grasp(s, q, 'R', G, T + [.12, 0, 0], f, (-1, -.35 - .5 * h, -.5)); r = .25 * np.sin(6.283 * t * 3); A = np.array([.02, top + .012, .55]); B = np.array([.175 + w(2, .004), top + .135 + .20 * lo, .215]); Tl = nrm(A + [0, .30 * lo, 0] - B); grasp(s, q, 'L', B, Tl, (-.25 + r, -.9, .2), (1, -.3, -.6)); return q
def stir(s, t, seed=1, **k):
    """dyer at the vat: turns the cloth under with a long pole, two hands; stops, lets it run off"""
    q = stand(s, t, seed, width=.27, ahead=.13, lively=.6, **k); g = 1 - bump(t, .70, .76, .90, .97); p = 6.283 * (t * 5 + .02 * np.sin(6.283 * t * 2)); c, n = np.cos(p), np.sin(p); w = lambda m, a: a * wave(t, seed * 37 + m, (1, 2)); B = np.array([.02 + .15 * c * g, .52 + .30 * (1 - g), .66 + .12 * n * g]); L = np.array([.060 + .075 * c * g, 1.03 + .07 * (1 - g) + .012 * n, .33 + .070 * n * g]); T = nrm(L - B); R = L + T * .34
    addq(q, 'pel', (5 + 2 * n * g, 3 * c * g, 0)); addq(q, 'sp1', (5 + 2 * n * g, 2 * c * g, 1.5 * c * g)); addq(q, 'sp2', (5 + 2 * n * g, 2 * c * g, 1.5 * c * g)); addq(q, 'nk', (8, 0, 0)); addq(q, 'hd', (12, -5 * c * g + w(1, 3), 0)); q['root'] = np.asarray(q['root'], float) + [.014 * c * g, -.016, .016 * n * g]; grasp(s, q, 'R', R, T, (.75, .1, .6), (-1, -.5, -.2)); grasp(s, q, 'L', L, T, (-.6, -.1, .8), (1, -.7, -.3)); return q
def polestand(s, t, seed=1, **k): q = listen(s, t, seed, arms='one', **k); w = wave(t, seed + 3, (1, 2)); T = nrm([.04 + .010 * w, 1., -.08]); grasp(s, q, 'R', np.array([-.33, .02, .20]) + T * 1.06, T, (.35, 0, 1), (-1, -.5, -.6)); return q
def measure(s, t, seed=1, top=.90, **k):
    """cloth merchant: lays the rod on the cloth, holds the place with the left hand, draws the cloth along, lays it again; then looks up at the buyer"""
    q = stand(s, t, seed, lively=.6, ahead=.02, **k); w = lambda n, a: a * wave(t, seed * 39 + n, (1, 2, 3)); lo = bump(t, .78, .83, .93, .98); n = 4; u = np.clip(t / .76, 0, .9999) * n; i = int(u); v = u - i if t < .76 else 0.; dr = float(sm(.34, .62, v)) * (1 - float(sm(.70, .96, v))); up = np.sin(np.pi * np.clip((v - .62) / .36, 0, 1)); j = .012 * np.sin(i * 2.1)
    addq(q, 'pel', (7 - 3 * lo, 0, 0)); addq(q, 'sp1', (6 - 4 * lo, -3 * dr, 0)); addq(q, 'sp2', (6 - 4 * lo, -3 * dr, 0)); addq(q, 'nk', (8 - 8 * lo, 0, 0)); addq(q, 'hd', (14 - 17 * lo, 6 * (1 - lo) - 10 * dr + w(1, 3), 0)); q['root'] = np.asarray(q['root'], float) + [-.02 * dr, -.008, .030]; G = np.array([-.25 - .10 * dr + j, top + .045 + .055 * up + .02 * lo, .365 + w(2, .006)]); grasp(s, q, 'R', G, (1, .03 * up, .02 * np.sin(i * 1.7)), (.0, -.15, 1), (-1, -.6, -.5)); C = chestof(q); q['handL'] = dict(pos=np.array([.285 - .42 * dr * (1 - .35) + j, top + .050 + .020 * np.sin(np.pi * v), .355]), pole=(.8, -.7, -.6), fing=C.T @ nrm([-.45, -.12, .9]), palm=C.T @ nrm([-.1, -1, -.1]), curl=[.35, .25 + .2 * dr, .30 + .2 * dr, .36 + .2 * dr, .42 + .2 * dr], spread=1); return q
def rodstand(s, t, seed=1, **k): q = listen(s, t, seed, arms='one', **k); w = wave(t, seed + 3, (1, 2)); grasp(s, q, 'R', np.array([-.215, .595 * s.tall, .235 + .006 * w]), (.10 + .03 * w, 1, -.22), (.5, 0, .9), (-1, -.8, -.4)); return q
def beg(s, t, seed=1, **k):
    """old beggar at the church door: weight on the stick, the left hand held out, a small bow now and then"""
    q = listen(s, t, seed, arms='one', stoop=1., **k); w = lambda n, a: a * wave(t, seed * 35 + n, (1, 2, 3)); b = bump(t, .20, .27, .34, .44) + .8 * bump(t, .66, .72, .78, .88); T = nrm([.10 + .010 * w(1, 1), 1., -.16]); addq(q, 'pel', (3, 0, -2)); addq(q, 'sp2', (5 + 5 * b, 0, 0)); addq(q, 'sp3', (4 + 5 * b, 0, 0)); addq(q, 'nk', (4 * b, 0, 0)); addq(q, 'hd', (-3 + 9 * b, w(2, 9), 4 + w(3, 3))); grasp(s, q, 'R', np.array([-.31, .02, .26]) + T * (.56 * s.tall), T, (.35, 0, 1), (-1, -.6, -.5)); C = chestof(q); q['handL'] = dict(pos=np.array([.13 + w(4, .012), .625 * s.tall + w(5, .010) - .02 * b, .385 + .03 * b]), pole=(1, -1.2, -.4), fing=C.T @ nrm([-.10, .06, 1]), palm=C.T @ nrm([-.22, 1, -.05]), curl=[.25, .24, .27, .32, .38], spread=0); return q
def cagewalk(s, t, **k):
    """a bird cage hangs from the left hand, the arm a little away from the body"""
    q = walk(s, t, **k); b = np.sin(4 * np.pi * t + 1.); grasp(s, q, 'L', np.array([.365, .455 * s.tall + .006 * b, .03 + .018 * np.sin(2 * np.pi * t * 2)]), (.10, .05, 1), (-.04, -1, .05), (1, .1, -.6)); addq(q, 'sp1', (0, 0, -2)); return q
def cagestand(s, t, seed=1, **k): q = listen(s, t, seed, arms='one', **k); grasp(s, q, 'L', np.array([.365, .455 * s.tall, .04]), (.10 + .03 * wave(t, seed + 3, (1, 2)), .03, 1), (-.04, -1, .05), (1, .1, -.6)); return q
def birds(s, t, seed=1, **k):
    """lifts the cage, opens its little door, lets one out and looks after it, the hand still open in the air"""
    q = cagestand(s, t, seed, **k); g = bump(t, .04, .14, .80, .93); d = bump(t, .17, .24, .36, .42); u = bump(t, .38, .46, .66, .76); w = lambda n, a: a * wave(t, seed * 51 + n, (2, 3)); A, B = np.array([.365, .455 * s.tall, .04]), np.array([.13, .765 * s.tall, .36]); grasp(s, q, 'L', A * (1 - g) + B * g + [w(1, .004), w(2, .006), 0], (.10 + .25 * g, .03, 1), (-.04, -1, .05), (1, .1 - 1.3 * g, -.6 + .3 * g)); addq(q, 'nk', (8 * d - 13 * u, 4 * g, 0)); addq(q, 'hd', (10 * d - 19 * u, 7 * g * (1 - u) - 9 * u, 4 * u)); addq(q, 'sp3', (-4 * u, 0, 0)); C = chestof(q); L_ = lambda a, b, c, e: (np.asarray(a, float) * (1 - g) + np.asarray(b, float) * g) * (1 - u) + np.asarray(c, float) * u
    f0 = s.fk_hand(q, 'R') if hasattr(s, 'fk_hand') else np.array([-.20, .50 * s.tall, .16]); pull = .07 * float(sm(.26, .34, t)) * d; q['handR'] = dict(pos=L_(f0, (-.02 - pull, .625 * s.tall + w(3, .006), .40 - pull * .5), (-.19, .93 * s.tall, .42), 0), pole=nrm(L_((-1, -.3, -.6), (-1, -.5, -.3), (-.9, -.6, -.2), 0)), fing=C.T @ nrm(L_((-.1, -1, .25), (.85, .05, .5), (-.25, .75, .6), 0)), palm=C.T @ nrm(L_((1, 0, -.4), (-.2, -.5, -.8), (.55, .2, .75), 0)), curl=[.25, .30 + .15 * d, .38 + .25 * d, .46 + .2 * d, .52 + .1 * d] if u < .01 else [.2, .22, .26, .32, .38], spread=3 * u); return q
def leanon(s, t, seed=1, arms='cross', up=True, **k):
    """back against a wall that stands .30 m behind the middle of the person, one foot up against it"""
    q = listen(s, t, seed, arms=arms, look=5., **k); w = lambda n, a: a * wave(t, seed * 43 + n, (1, 2)); rt = q['root']; e = -1 if seed % 2 else 1; d = 'L' if e > 0 else 'R'; o = 'R' if e > 0 else 'L'; hip = s.H['thighL'][1]
    q['root'] = np.array([-e * .045 + w(1, .006), -.030 + w(2, .002), -.115]); q['pel'] = (-5 + w(3, .4), w(4, 1.), 1.5 * e); q['sp1'] = (-2, w(5, .8), -1. * e); q['sp2'] = (0, w(6, .8), -.5 * e); q['sp3'] = (4, w(7, 1.), 0); x, Rf, pole = q['foot' + o][:3]; q['foot' + o] = (np.array([-e * .055, x[1], .10]), Rf, pole)
    if up: so = s.sole[d]; F = rot((0, 1, 0), e * 9 - np.degrees(np.arctan2(so['f'][0], so['f'][2]))); q['foot' + d] = (np.array([e * .10, .285 * hip / .85, -.150]), rot((1, 0, 0), 52) @ F, nrm([e * .16, 0, 1.]))
    return q
def listen(s, t, seed=2, arms='fold', load=False, **k):
    """stands and hears: hands joined at the waist, or thumbs in the belt, a nod now and then"""
    q = stand(s, t, seed, lively=.8, **k); w = lambda n, a: a * wave(t, seed * 31 + n, (1, 2)); nod = sum(np.sin(np.pi * np.clip((t - a) / .035, 0, 1)) ** 2 for a in (.22, .27, .71)); q['hd'] = (q['hd'][0] + 5 * nod, q['hd'][1], q['hd'][2])
    if arms == 'fold': 
        q['handR'] = reach(s, 'R', (-.150, -.315 + w(1, .006), .245), (1, -.35, -.25), (-.95, -.12, .12), (-.10, .35, -1), curl=[.35, .5, .55, .6, .6]); q['handL'] = reach(s, 'L', (-.115, -.33 + w(1, .006), .210), (1, -.35, -.25), (-.95, -.10, .20), (-.05, .35, -1), curl=[.3, .45, .5, .5, .5])
    elif arms == 'belt':
        for d in 'LR': q['hand' + d] = reach(s, d, (-.03, -.36, .16), (1, -.2, -.5), (-.85, -.35, .25), (-.2, .1, -1), curl=[.1, .55, .65, .7, .75])
    elif arms == 'cross': 
        q['handR'] = reach(s, 'R', (-.300, -.215 + w(1, .005), .205), (1, -.45, -.10), (-.95, .22, -.15), (-.15, .15, -1), curl=[.3, .35, .40, .45, .5]); q['handL'] = reach(s, 'L', (-.225, -.262 + w(1, .005), .165), (1, -.45, -.10), (-.96, .10, -.20), (-.1, .1, -1), curl=[.3, .5, .55, .6, .6]); q['clavL'] = (1.5, 5); q['clavR'] = (1.5, 6)
    elif arms == 'back':
        q['handR'] = reach(s, 'R', (-.140, -.44 + w(1, .006), -.205), (1, .05, -.55), (-.80, -.55, .10), (-.05, .15, -1), curl=[.3, .5, .55, .6, .65]); q['handL'] = reach(s, 'L', (-.150, -.40 + w(1, .006), -.235), (1, .05, -.55), (-.85, -.40, .10), (.1, .1, 1), curl=[.3, .5, .6, .65, .7]); q['clavL'] = (0, -6); q['clavR'] = (0, -7)
    elif arms == 'one': q['handL'] = reach(s, 'L', (-.01, -.295, .165), (1, -.2, -.5), (-.85, -.35, .25), (-.2, .1, -1), curl=[.1, .55, .65, .7, .75])
    elif arms == 'skirt':          # one hand has picked up a fold of the skirt, the other lies under the breast
        q['handL'] = reach(s, 'L', (.03, -.515 + w(1, .006), .115), (.8, -.1, -.8), (-.10, -1, .15), (-.65, 0, -.7), curl=[.45, .75, .8, .85, .85]); q['handR'] = reach(s, 'R', (-.135, -.275 + w(1, .006), .225), (1, -.5, -.2), (-.95, .10, .05), (-.05, .25, -1), curl=[.3, .35, .42, .48, .5])
    if load: hipload(s, q)
    elif arms == 'hip': q['handL'] = reach(s, 'L', (.030, -.325, .035), (1, -.1, -.45), (-.55, -.35, .75), (-.8, .1, -.5), curl=[.2, .5, .6, .65, .7])
    return q
def lookup(s, t, seed=3, point=False, **k):
    """head back, a hand over the eyes, or an arm stretched towards the sky"""
    q = stand(s, t, seed, lively=.5, **k); g = bump(t, .10, .16, .80, .90); q['nk'] = (-12, q['nk'][1], 0); q['hd'] = (-20, q['hd'][1], q['hd'][2]); q['sp3'] = (-4, 0, 0); L_ = lambda a, b: np.asarray(a, float) * (1 - g) + np.asarray(b, float) * g; w = wave(t, seed, (2, 3), .4)
    if point: q['handR'] = reach(s, 'R', L_((.07, -.50, .08), (.10 + .02 * w, .30 + .02 * w, .42)), L_((.6, -.2, -1), (.7, -.8, -.1)), L_((-.1, -1, .25), (.1, .62, .8)), L_((-1, 0, -.4), (-.5, -.75, .4)), curl=[.3, .30 - .25 * g, .4 + .35 * g, .46 + .35 * g, .52 + .3 * g])
    else: q['handR'] = reach(s, 'R', L_((.07, -.50, .08), (-.085, .235, .215)), L_((.6, -.2, -1), (1, -.4, .1)), L_((-.1, -1, .25), (-.96, .22, .15)), L_((-1, 0, -.4), (.05, -.85, -.35)), curl=[.2, *(np.array([.30, .38, .46, .52]) * (1 - .6 * g))]); q['clavR'] = (4 * g, 8 * g)
    return q
def carry(s, t, how='shoulder', **k):
    """walking under a load: sack over the shoulder, basket on the head, basket on the hip"""
    q = walk(s, t, **k)
    if how == 'shoulder': q['handR'] = reach(s, 'R', (-.02, .13, .17), (.9, -.7, .4), (-.1, .75, -.65), (.0, -.6, -.8), curl=[.4, .6, .65, .7, .7]); q['clavR'] = (4, 6); q['hd'] = (q['hd'][0], q['hd'][1] + 6, q['hd'][2] - 7); q['nk'] = (6, 0, -5)
    elif how == 'head': q['handR'] = reach(s, 'R', (-.03, .46, .05), (1, .1, .1), (-.35, .85, -.1), (-.9, -.2, .1), curl=[.2, .35, .4, .45, .5]); q['clavR'] = (6, 12); q['hd'] = (-2, 0, 0); q['nk'] = (0, 0, 0)
    elif how == 'plank': plankload(s, q)
    elif how == 'hip': hipload(s, q)
    return q
def sit(s, t, seed=1, seat=.44, hands='lap', **k):
    """on a low stool: leans forward, elbows near the knees, looks up now and then"""
    q = stand(s, t, seed, width=.30, ahead=.02, open_=20, **k); w = lambda n, a: a * wave(t, seed * 41 + n, (1, 2, 3)); hip = s.H['thighL'][1]; q['root'] = np.array([w(1, .006), -(hip - seat - .085), -.33 - .10 * (hip - .82)]); lean = 9 + w(2, 3); q['pel'] = (4 + w(3, 1), w(4, 2), w(5, 1)); q['sp1'] = (lean * .6, w(6, 1), 0); q['sp2'] = (lean * .7, w(7, 1.5), w(8, 1)); q['sp3'] = (lean * .4, w(9, 2), 0); q['nk'] = (4 + w(10, 3), w(11, 6), w(12, 2)); q['hd'] = (-6 + w(13, 5), w(14, 9), w(15, 3)); a = np.sin(2 * np.pi * 9 * t) * .012 * (.5 + .5 * np.sin(2 * np.pi * t * 2))
    q['handR'] = reach(s, 'R', (-.10, -.34 + a, .30 + a * .5), (1, -.35, -.3), (-.75, -.35, .6), (-.3, -.85, -.2), curl=[.35, .5, .55, .6, .65]); q['handL'] = reach(s, 'L', (-.08, -.35 - a * .5, .27), (1, -.35, -.3), (-.85, -.25, .45), (-.2, .3, -.9), curl=[.3, .5, .55, .55, .6]); return q
def bend(s, t, seed=1, **k):
    """bends over a tub or basket, works with both hands, and straightens up"""
    q = stand(s, t, seed, width=.26, lively=.6, **k); g = bump(t, .04, .16, .72, .86); w = lambda n, a: a * wave(t, seed * 43 + n, (2, 3, 5)); r = np.sin(2 * np.pi * 8 * t) * g; q['root'] = q['root'] + [0, -.055 * g, -.13 * g]; q['pel'] = (26 * g, 0, 0); q['sp1'] = (15 * g, w(1, 2), 0); q['sp2'] = (13 * g, w(2, 2) + 3 * r, 0); q['sp3'] = (8 * g, 2 * r, 0); q['nk'] = (4 - 4 * g, w(3, 4), 0); q['hd'] = (-4 * g + w(4, 4), w(5, 7), 0); L_ = lambda a, b: np.asarray(a, float) * (1 - g) + np.asarray(b, float) * g
    for d, e in (('R', 1), ('L', -1)): q['hand' + d] = reach(s, d, L_((.05, -.50, .08), (-.06, -.45 + .015 * r * e, .30 + .05 * r * e)), L_((.6, -.2, -1), (1, .1, -.4)), L_((-.1, -1, .25), (-.35, -.85, .3)), L_((-1, 0, -.4), (-.6, .2, -.75)), curl=[.25, .35, .42, .5, .55])
    return q

# ---- one-time movements: people who notice the flying machine. t = 0..1 over D seconds, out of the person's own standing loop and back into it
def arm_(s, d, a):
    """any way of holding an arm, as a place in the frame of the chest"""
    e = 1 if d == 'L' else -1; c = a.get('curl', relax); c = list(c) if isinstance(c, (list, tuple, np.ndarray)) else [c] * 5
    if 'pos' in a: return dict(a, curl=c)
    l1, l2 = s.arm[d]; u, f = nrm(a['up']) * l1, nrm(a['fore']) * l2; h = u + f; p = u - h * (np.dot(u, h) / np.dot(h, h)); p = p if np.linalg.norm(p) > .012 else np.array([e * .3, -.1, -1.]); return dict(pos=s.H['uarm' + d] + h, chest=True, pole=nrm(p), fing=a['fing'], palm=a['palm'], curl=c, spread=a.get('spread', 0))
def mixarm(s, d, a, b, w):
    a, b = arm_(s, d, a), arm_(s, d, b); L_ = lambda x, y: np.asarray(x, float) * (1 - w) + np.asarray(y, float) * w; return dict(pos=L_(a['pos'], b['pos']) + np.array([0, 0, .05]) * np.sin(np.pi * w), chest=True, pole=nrm(L_(nrm(a['pole']), nrm(b['pole'])) + 1e-4), fing=nrm(L_(nrm(a['fing']), nrm(b['fing'])) + 1e-4), palm=nrm(L_(nrm(a['palm']), nrm(b['palm'])) + 1e-4), curl=list(L_(a['curl'], b['curl'])), spread=float(L_(a['spread'], b['spread'])))
def tip(s, d, at, pole, fing, palm, curl=(.25, .18, .2, .24, .3), hand=.165): f = nrm(fing); return reach(s, d, np.asarray(at, float) - f * hand, pole, fing, palm, curl=list(curl), spread=-7)
REACT = dict(look_up=3.4, shade=3.6, point=3.8, cross=3.8, kneel=4.0, run=3.6, stumble=3.8, hold=3.4, duck=2.6, aside=3.2, laugh=3.3)
def addq(q, k, v): q[k] = tuple(np.asarray(q.get(k, (0, 0, 0)), float) + v)
def travel(kind, D, V=2.9):
    """way covered up to time T, for the two runs and the step aside (that one to the person's left)"""
    if kind == 'aside': T = np.linspace(0, D, 721); S = .40 * sm(.45, 1.15, T) + .40 * sm(1.30, 2.02, T); return T, S, np.gradient(S, T)
    T = np.linspace(0, D, 721); v = V * sm(.20, 1.05, T) * (1 - sm(D - 1.30, D - .30, T)); 
    if kind == 'stumble': v = v * (1 - .22 * sm(1.6, 1.8, T) * (1 - sm(2.0, 2.4, T)))
    return T, np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(T))], v / V
def react(s, t, kind, base, bd, seed=1, bow=False, grip='cap', D=None, V=2.9):
    D = D or REACT[kind]; T = t * D; q = base((T / bd) % 1); r = np.random.default_rng(int(seed) * 19 + len(kind)); j = r.uniform(-.05, .07, 6); B = lambda a, b, c, d: bump(T, a, b, c, d); side = 1 if r.random() < .5 else -1; k = r.uniform(.88, 1.1); arm = lambda d, a, w: q.__setitem__('hand' + d, mixarm(s, d, q['hand' + d], a, w))
    w = B(.02, .40, D - .75, D - .04); q['root'] = np.asarray(q['root'], float) + np.array([side * .016, -.005, .010]) * w; addq(q, 'pel', (0, 0, -1.6 * side * w))
    def up(h, c, a=1.):           # head goes back; neck, chest and loins follow later
        addq(q, 'nk', (-13 * h * a * k, 0, 0)); addq(q, 'hd', (-19 * h * a * k, 0, 2.5 * side * h)); addq(q, 'sp3', (-5 * c * a, 0, 0)); addq(q, 'sp2', (-4.5 * c * a, 0, 0)); addq(q, 'sp1', (-3 * c * a, 0, 0)); q['root'] = q['root'] + np.array([0, 0, .016]) * c * a
    h = B(.20 + j[0], .62 + j[0], D - 1.0 + j[1], D - .32); c = B(.42 + j[2], 1.0 + j[2], D - 1.05, D - .25)
    if kind == 'look_up': up(h, c); 
    elif kind == 'shade': g = B(.55 + j[3], 1.10 + j[3], D - 1.15 + j[4], D - .42); up(h, c, .9); arm('R', reach(s, 'R', (-.085, .235, .215), (1, -.4, .1), (-.96, .22, .15), (.05, -.85, -.35), curl=[.15, .1, .1, .14, .2]), g); q['clavR'] = (4 * g, 8 * g)
    elif kind == 'point':
        n = B(1.55 + j[5], 1.92 + j[5], 2.35 + j[5], 2.72 + j[5]); up(h * (1 - .75 * n), c, .95); addq(q, 'hd', (3 * n, 34 * n, 0)); addq(q, 'nk', (0, 14 * n, 0)); g = B(.48 + j[3], 1.02 + j[3], D - 1.30, D - .38); b = .012 * np.sin(T * 9) * g; arm('R', reach(s, 'R', (.10, .30 + b, .43), (.7, -.8, -.1), (.1, .62, .8), (-.5, -.75, .4), curl=[.3, .04, .75, .82, .84]), g); q['clavR'] = (5 * g, 9 * g); addq(q, 'sp3', (0, -6 * g, 0))
    elif kind == 'cross':
        f, ff = (-.62, .74, -.25), (-.92, .30, -.25); K = [(.34, None), (.86, tip(s, 'R', (-.160, .275, .150), (.9, -.8, .1), f, (.1, -.1, -1))), (1.02, tip(s, 'R', (-.160, .272, .148), (.9, -.8, .1), f, (.1, -.1, -1))), (1.42, tip(s, 'R', (-.160, -.150, .165), (.9, -.7, .0), ff, (.05, .1, -1))), (1.52, tip(s, 'R', (-.160, -.152, .162), (.9, -.7, .0), ff, (.05, .1, -1))), (1.90, tip(s, 'R', (-.330, -.045, .130), (.7, -.8, .3), (-.95, .22, -.25), (.0, -.1, -1))), (2.00, tip(s, 'R', (-.330, -.045, .127), (.7, -.8, .3), (-.95, .22, -.25), (.0, -.1, -1))), (2.36, tip(s, 'R', (.005, -.035, .120), (.8, -.9, .1), (-.25, .90, -.45), (-.2, -.4, -1))), (2.50, tip(s, 'R', (.005, -.037, .118), (.8, -.9, .1), (-.25, .90, -.45), (-.2, -.4, -1))), (3.35, None)]
        K = [(a + (j[3] if 0 < i < len(K) - 1 else 0), b) for i, (a, b) in enumerate(K)]; b0 = q['handR']
        for (a, x), (b, y) in zip(K, K[1:]):
            if a <= T < b: q['handR'] = mixarm(s, 'R', x or b0, y or b0, float(sm(a, b, T)))
        g = B(.5, .9, 2.5, 3.2); q['clavR'] = (3 * g, 6 * g)
        if bow: a = B(.10, .75, D - 1.0, D - .20); addq(q, 'hd', (21 * a, 0, 0)); addq(q, 'nk', (10 * a, 0, 0)); addq(q, 'sp3', (6 * a, 0, 0)); addq(q, 'sp2', (4 * a, 0, 0))
        else: a = B(.10 + j[0], .5, .75, 1.2); b = B(2.3, 2.8, D - .8, D - .2); addq(q, 'hd', (9 * a - 17 * b, 0, 0)); addq(q, 'nk', (5 * a - 10 * b, 0, 0))
    elif kind == 'kneel':
        d = float(sm(.30, 1.45, T) * (1 - sm(D - 1.35, D - .15, T))); st = float(sm(.12, .70, T) * (1 - sm(D - .62, D - .06, T))); hip = s.H['thighL'][1]; l1, l2 = s.leg['R']; low = hip - l1 - .062; rt = np.asarray(q['root'], float); q['root'] = np.array([rt[0] * (1 - d) - .01 * d, rt[1] * (1 - d) - low * d, rt[2] * (1 - d) + .02 * d + .05 * np.sin(np.pi * d)]); lean = 17 * np.sin(np.pi * min(1, d)) ** 1.2 + 4 * d
        A, R, kn = q['footL'][:3]; A2 = np.array([A[0] + .015, A[1], .33]); q['footL'] = (A * (1 - st) + A2 * st + [0, .035 * np.sin(np.pi * st), 0], R, kn)
        A, R, kn = q['footR'][:3]; so = s.sole['R']; pz = -.30; p = 62 * d; f = R @ so['f']; R2 = rot(np.cross(f, [0, 1, 0]), -p) @ R; toe = np.array([A[0] - .01, 0, pz + so['ball'][0] - .02]); toe0 = A + f * so['ball'][0]; tb = toe0 * (1 - st) + toe * st; h0 = so['heel'][1]; q['footR'] = (tb * [1, 0, 1] - (R2 @ (so['f'] * so['ball'][0] + np.array([0, -h0, 0]))) + [0, .03 * np.sin(np.pi * st), 0], R2, nrm(kn + np.array([0, -.9 * d, .15])), p * .9)
        addq(q, 'pel', (lean * .5, 0, 0)); addq(q, 'sp1', (lean * .3, 0, 0)); addq(q, 'sp2', (lean * .3, 0, 0)); n = B(1.30, 1.95, D - 1.5, D - .7); addq(q, 'hd', (-15 * n, 0, 0)); addq(q, 'nk', (-8 * n, 0, 0)); g = B(1.05 + j[3], 1.75, D - 1.55, D - .55); H_ = lambda e, z: (-.140, -.16, .235 + z)
        arm('R', reach(s, 'R', H_(1, 0), (.8, -1, -.1), (-.05, .95, .28), (-1, .05, .05), curl=[.05, .06, .06, .08, .1]), g); arm('L', reach(s, 'L', H_(1, .004), (.8, -1, -.1), (-.05, .95, .28), (-1, .05, .05), curl=[.05, .06, .06, .08, .1]), g)
    elif kind == 'aside':          # weight to the far leg, then two steps sideways: the near foot out, the other after it; the eyes stay up
        S = .40 * sm(.45, 1.15, T) + .40 * sm(1.30, 2.02, T); up(h, c, .85); rt = np.asarray(q['root'], float); q['root'] = rt + np.array([S - .045 * B(.08, .36, .46, .80) + .012 * np.sin(np.pi * S / .4), -.018 * B(.2, .6, 1.8, 2.4) - .010 * np.sin(np.pi * S / .4) ** 2, -.025 * B(.3, .9, 1.8, 2.6)])
        for d, st in (('L', ((.42, .80), (1.28, 1.64))), ('R', ((.84, 1.20), (1.66, 2.04)))):
            f0 = q['foot' + d]; A, R = f0[0], f0[1]; so = s.sole[d]; f = R @ so['f']; x = l = pit = 0.
            for m, (a, b) in enumerate(st): w1 = (.42, .38)[m] if d == 'L' else .40; x += w1 * float(sm(a, b, T)); u = np.clip((T - a) / (b - a), 0, 1); l += (.052 + .02 * j[3]) * np.sin(np.pi * u); pit -= 13 * np.sin(np.pi * u) * (1 - u) * 1.6
            q['foot' + d] = (A + np.array([x, l, 0]), rot(np.cross(f, [0, 1, 0]), pit) @ R, *f0[2:])
        addq(q, 'pel', (0, 0, -3.5 * B(.42, .62, .75, 1.0) + 2.5 * B(.84, 1.0, 1.1, 1.3) - 3 * B(1.28, 1.45, 1.6, 1.8) + 2 * B(1.66, 1.8, 1.95, 2.2))); addq(q, 'sp2', (0, 0, 3 * B(.42, .7, 1.7, 2.3))); g = B(.36, .85, D - 1.4, D - .5) * .75; arm('R', reach(s, 'R', (-.04, -.19, .33), (.8, -.8, -.2), (-.35, .55, .75), (-.3, -.75, .6), curl=[.15, .18, .24, .3, .35]), g)
    elif kind == 'laugh':
        a = B(.30, .75, D - 1.2, D - .35); sh = np.sin(2 * np.pi * (4.3 + .5 * j[1]) * T + 3 * j[0]) * B(.55, .85, 1.25, 1.75) + .6 * np.sin(2 * np.pi * 3.7 * T) * B(1.60, 1.85, 2.0, 2.6); up(h, c, .62); f = B(1.15, 1.6, 1.9, 2.6); addq(q, 'hd', (13 * f + 1.6 * sh, 7 * side * f, -4 * side * a)); addq(q, 'nk', (6 * f, 4 * side * f, 0)); addq(q, 'sp3', (3 * f + 1.3 * sh, 0, 0)); addq(q, 'sp2', (4 * f + .9 * sh, 0, 0)); addq(q, 'sp1', (3 * f, 0, 0)); q['root'] = q['root'] + np.array([0, .004 * sh - .012 * f, -.012 * f]); q['clavL'], q['clavR'] = (4 * a + 2.2 * sh, 0), (4 * a + 2.2 * sh, 2 * a)
        g = B(.45 + j[3], 1.0, D - 1.25, D - .4); arm('R', reach(s, 'R', (-.13, -.235, .205 + .004 * sh), (.9, -.8, -.1), (-.9, .22, .12), (-.1, -.1, -1), curl=[.3, .3, .34, .4, .45]), g)
    elif kind in ('run', 'stumble'):
        TT, SS, VV = travel(kind, D, V); S = lambda x: float(np.interp(x, TT, SS)); v = float(np.interp(T, TT, VV)); End = SS[-1]; dt = .36; so = s.sole; lead = 'R' if side > 0 else 'L'; ot = dict(L='R', R='L'); land = [.62 + dt * i for i in range(int((D - .40 - .62) / dt) + 1)]; q0, q1 = base(0.), base((D / bd) % 1); x = float(sm(0, 1, t))
        if kind == 'stumble': land = [a + (.10 if abs(a - 1.70) < .01 else 0) for a in land]
        for d in 'LR':
            mine = [i for i in range(len(land)) if (lead if i % 2 == 0 else ot[lead]) == d]; A0, R0, kn = q0['foot' + d][:3]; A1 = q1['foot' + d][0]; P = [(-1., land[mine[0]] - .42, A0[2], A0[0])]
            for i in mine: last = i >= len(land) - 2; e = 1 if d == 'L' else -1; vl = float(np.interp(land[i], TT, VV)); P.append((land[i], (land[i] + (.23 + .20 * (1 - vl)) if not last else 9.), A1[2] + End if last else S(land[i]) + .20 * vl + .02, A1[0] if last else e * .042))
            pit, lift = 0., 0.
            for (a0, a1, z, xx), nx in zip(P, P[1:] + [None]):
                if a0 <= T <= a1:
                    zz, X_ = z, xx; push = float(sm(a1 - .13, a1, T)) if nx else 0.; vv = float(np.interp(a1, TT, VV)) if nx else 0; pit = -42 * push * max(vv, .35); break
                if nx and a1 < T < nx[0]:
                    u = (T - a1) / (nx[0] - a1); vv = max(float(np.interp((a1 + nx[0]) / 2, TT, VV)), .25); uu = float(sm(-.05, 1, u)); uu = (uu - float(sm(-.05, 1, 0))) / (1 - float(sm(-.05, 1, 0))); zz, X_ = z * (1 - uu) + nx[2] * uu, xx * (1 - uu) + nx[3] * uu; trip = kind == 'stumble' and nx[0] > 1.7 and a1 < 1.7; lift = (.27 * np.sin(np.pi * min(1, u * 1.12)) ** 1.1 * vv + .035 * np.sin(np.pi * u)) * (.30 if trip else 1); pit = -42 * max(vv, .35) * (1 - float(sm(.25, .85, u))) - 24 * vv * np.sin(np.pi * min(1, u * 1.5)) * (0 if trip else 1) + 9 * vv * float(sm(.7, 1, u)); break
            f = R0 @ so[d]['f']; bl = so[d]['ball'][0]; h0 = so[d]['heel'][1]; R2 = rot(np.cross(f, [0, 1, 0]), pit) @ R0; piv = bl if pit < 0 else so[d]['heel'][0]; A = np.array([X_, h0 + lift, zz - 0.]) + f * piv + [0, -h0, 0] + rot(np.cross(f, [0, 1, 0]), pit) @ (-f * piv + np.array([0, h0, 0])); q['foot' + d] = (A, R2, kn, max(0, -pit) * .7 if lift < .01 else 0)
        ph = (T - .62) / dt; y = np.sin(2 * np.pi * (ph - .12)); q['root'] = np.array([q['root'][0] * (1 - v) + .012 * v * np.sin(np.pi * ph), q['root'][1] - .052 * v + .026 * v * y, S(T) + .01 + .05 * (sm(.05, .45, T) * (1 - sm(.6, 1.1, T)))]); sw = np.cos(np.pi * ph) * (1 if lead == 'R' else -1); pre = B(.05, .40, .7, 1.2) * 5; ln = 8 * v + pre - 5 * B(D - 1.2, D - .8, D - .6, D - .1); fall = B(1.72, 1.98, 2.10, 2.70) if kind == 'stumble' else 0.
        addq(q, 'pel', (ln * .5 + 13 * fall, -7 * sw * v, 0)); addq(q, 'sp1', (ln * .25 + 8 * fall, 6 * sw * v, 0)); addq(q, 'sp2', (ln * .25 + 8 * fall, 6 * sw * v, 0)); q['root'] = q['root'] + np.array([0, -.075, .05]) * fall; o = B(.95 + j[0], 1.35 + j[0], 1.60 if fall or kind == 'stumble' else D - 1.45, 1.80 if kind == 'stumble' else D - .85) ; o2 = B(D - .95, D - .60, D - .40, D - .05) if kind == 'stumble' else 0
        addq(q, 'sp3', (0, 11 * o, 0)); addq(q, 'nk', (-7 * o - 5 * o2, 22 * o, 0)); addq(q, 'hd', (-15 * o - 10 * o2 - 14 * fall, 36 * o, 4 * o)); m = float(np.clip(v * 1.25, 0, 1))
        for d in 'LR': e = 1 if d == 'L' else -1; z = sw * e; arm(d, reach(s, d, (.045 - .06 * max(z, 0), -.275 + .10 * z, .13 + .20 * z), (.55, -.35, -1), (-.28, .25 + .35 * z, 1), (-.95, -.15, .05), curl=[.45, .6, .68, .72, .75]), m); arm(d, reach(s, d, (.10, -.20 + .05 * e, .42), (.9, -.5, -.3), (.05, .45, .9), (-.1, -.8, .5), curl=[.05, .12, .1, .14, .2]), fall)
    elif kind == 'hold':
        y = B(.18, .75, D - .95, D - .12); addq(q, 'sp1', (3 * y, 8 * y, 0)); addq(q, 'sp2', (3 * y, 10 * y, 0)); addq(q, 'sp3', (1 * y, 12 * y, 0)); q['root'] = q['root'] + np.array([.035, -.012, 0]) * y; n = B(.12 + j[0], .5, 1.05, 1.5); addq(q, 'nk', (3 * n, 12 * n, 0)); addq(q, 'hd', (4 * n, 22 * n, 0)); h = B(1.15 + j[1], 1.65, D - .95, D - .3); addq(q, 'nk', (-14 * h, -6 * h, 0)); addq(q, 'hd', (-20 * h, -8 * h, 0)); g = B(.40, .90, D - .95, D - .30); g2 = B(.55, 1.08, D - 1.05, D - .35)
        arm('L', reach(s, 'L', (.120, -.165, .175), (.8, -.8, -.3), (.55, .10, .55), (.25, -.35, -.9), curl=[.3, .32, .38, .44, .5]), g); arm('R', reach(s, 'R', (-.235, -.235, .345), (.7, -1, .0), (-.75, .15, .62), (-.35, -.55, -.75), curl=[.3, .32, .38, .44, .5]), g2)
    elif kind == 'duck':
        y = bump(T, .10, .46, 1.05, 2.15); y2 = bump(T, .16, .55, 1.10, 2.05); q['root'] = q['root'] + np.array([side * .01, -.185, -.075]) * y; addq(q, 'pel', (20 * y, 0, 0)); addq(q, 'sp1', (10 * y, 3 * side * y, 0)); addq(q, 'sp2', (12 * y, 4 * side * y, 0)); addq(q, 'sp3', (8 * y2, 0, 0)); addq(q, 'nk', (12 * y2, 0, 4 * side * y2)); addq(q, 'hd', (10 * y2, 6 * side * y2, 5 * side * y2)); q['clavL'], q['clavR'] = (9 * y, 3 * y), (9 * y, 3 * y); g = bump(T, .12, .48, 1.55, 2.25); h = B(1.35, 1.75, 2.0, 2.45); addq(q, 'hd', (-22 * h, 0, 0)); addq(q, 'nk', (-14 * h, 0, 0))
        if grip == 'cap': arm('R', reach(s, 'R', (-.075, .315, .085), (1, -.1, .35), (-.72, .45, -.45), (-.35, -.85, .05), curl=[.3, .3, .34, .38, .42]), g); arm('L', reach(s, 'L', (-.02, -.10, .26), (.9, -.7, .1), (-.5, .75, .2), (-.3, .1, -1), curl=[.3, .4, .45, .5, .5]), g * .9)
        else:
            for d in 'LR': arm(d, reach(s, d, (-.055, .075 + .02 * (d == 'L'), .165), (.8, -.9, .1), (-.42, .85, -.1), (-.75, .0, -.5), curl=[.45, .7, .75, .8, .8]), g)
    return q
