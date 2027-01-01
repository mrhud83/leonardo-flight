"""The full-detail people for Unreal: one glb per person, made from the same simulation as the .bin files (pack.py), without their savings.
python3 unreal.py <folder> name [name ...] [--heads N]
  <name>.glb       two skinned meshes on one skeleton: 'body' (cloth movement as shapes sim_00 ..) and 'head' (face shapes). All clips, each with its curves. Skeleton named like the Unreal mannequin, with fingers, and eye_l / eye_r
  <name>_hK.glb    another head for the same body: mesh 'head' on the same skeleton, no clips
  <name>.json      clips (length, loop, speed), dyes, materials, heads
  <name>_hK_*.jpg, <name>_hand_*.jpg   skin; fab_*, hair_*, skin_body_*, coat_* are shared (unreal_tex.py)
Metres, y up, facing +z, the person's left is +x."""
import sys, os, json, copy, time; import cast as CA; from cast import *; import pack; from body import shape, target, skeleton, PAR
from scipy.spatial.transform import Rotation as Ro; from scipy.interpolate import CubicSpline; from unreal_tex import TILE, GAIN, enc
UE = {b: a for a, b in skeleton(base()['V'])[2].items()} | dict(eyeL='eye_l', eyeR='eye_r'); JN = ALL + ['eyeL', 'eyeR']; PJ = {**PAR, 'eyeL': 'head', 'eyeR': 'head'}
HEADS = {'head', 'eyeL', 'eyeR', 'lashl', 'lashr', 'hair', 'coil', 'hat', 'cap', 'caphair', 'wimple', 'mouth', 'teeth'}
# ---- the face: shapes that any clip may use, names as in face capture
FACE = dict(eyeBlinkLeft={'eye-left-closure': 1.}, eyeBlinkRight={'eye-right-closure': 1.}, eyeWide={'eye-left-opened-up': 1., 'eye-right-opened-up': 1.}, eyeSquint={'eye-left-slit': 1., 'eye-right-slit': 1.}, browUp={'eyebrows-left-up': 1., 'eyebrows-right-up': 1.}, browInnerUp={'eyebrows-left-inner-up': 1., 'eyebrows-right-inner-up': 1.}, browDown={'eyebrows-left-down': 1., 'eyebrows-right-down': 1.},
            jawOpen={'mouth-open': 1.}, mouthPart={'mouth-part-later': 1.}, mouthSmile={'mouth-corner-puller': 1., 'mouth-elevation': .25}, mouthPucker={'mouth-pursing': 1.}, mouthFrown={'mouth-depression': 1.}, mouthWide={'mouth-retraction': 1.}, noseSneer={'nose-left-elevation': 1., 'nose-right-elevation': 1.})
def smooth(x, a, b): return sm(a, b, x)
def face(clip, t, dur, loop, rng):
    """weights of the face shapes and where the eyes look (degrees: right-left, up-down) at the times t"""
    w = {k: np.zeros(len(t)) for k in FACE}; gz = np.zeros((len(t), 2)); d = lambda c: np.minimum(np.abs(t - c), dur - np.abs(t - c)) * np.where((np.abs(t - c) <= dur / 2) | (not loop), np.sign(t - c), -np.sign(t - c)) if loop else t - c
    if dur > 3:          # blinks: quick to close, slower to open, never in time; a walk of one second has none, or he would blink at every step
        c = rng.uniform(.5, 2.)
        while c < dur - .4:
            q = d(c); k = np.where(q < 0, smooth(q, -.10, 0), 1 - smooth(q, .03, .24)); w['eyeBlinkLeft'] = np.maximum(w['eyeBlinkLeft'], k); w['eyeBlinkRight'] = np.maximum(w['eyeBlinkRight'], k * .97); c += rng.uniform(1.6, 5.) if rng.random() > .12 else .38
        c = 0.; a = np.zeros(2); x = np.zeros((len(t), 2))          # glances
        while c < dur: n = rng.normal(0, 1, 2) * [7, 3] * (rng.random() < .75); e = min(c + rng.uniform(.5, 2.6), dur); m = t >= c; x[m] = (x[m] * 0 + a + (n - a) * smooth(t[m], c, c + .05)[:, None]); a = n; c = e
        if loop: k = smooth(t, dur - .12, dur - .04)[:, None]; x = x * (1 - k) + k * x[0]
        gz = x
    if clip in ('talk', 'sell', 'argue', 'call', 'greet', 'beg', 'strokes'):
        k = np.zeros(len(t)); c = .3
        while c < dur - 1.: e = min(c + rng.uniform(.9, 2.4), dur - .3); k = np.maximum(k, smooth(t, c, c + .15) * (1 - smooth(t, e - .15, e))); c = e + rng.uniform(.3, 1.3)
        f = lambda n, p: np.clip(sum(np.sin(2 * np.pi * np.round(n * dur * r_) / dur * t + rng.uniform(0, 6.28)) * q_ for r_, q_ in ((1, .5), (1.37, .35), (.61, .35))) + p, 0, 1); w['jawOpen'] = k * f(4.1, .25) * .24; w['mouthPart'] = k * f(5.3, .45) * .5; w['mouthPucker'] = k * f(2.3, -.1) * .45; w['mouthWide'] = k * f(2.9, -.1) * .35; w['browUp'] = k * f(.7, -.3) * .5
    if clip == 'laugh': k = smooth(t, .25, .75) * (1 - smooth(t, dur - 1., dur - .1)); w['mouthSmile'] += k * .9; w['eyeSquint'] += k * .45; w['jawOpen'] += k * .22 * (.6 + .4 * np.sin(t * 26)); w['mouthPart'] += k * .4
    if clip in ('look_up', 'point', 'birds'): k = smooth(t, .3, .9) * (1 - smooth(t, dur - .7, dur - .1)) if not loop else .7; w['browUp'] += .7 * k; w['eyeWide'] += .45 * k; w['mouthPart'] += .5 * k; gz[:, 1] += 9 * k
    if clip == 'shade': k = smooth(t, .3, .9) * (1 - smooth(t, dur - .7, dur - .1)); w['eyeSquint'] += .7 * k; w['browDown'] += .4 * k
    if clip in ('duck', 'stumble', 'run'): k = smooth(t, .05, .25) * (1 - smooth(t, dur - .6, dur)) if not loop else .6; w['eyeWide'] += .8 * k; w['jawOpen'] += .3 * k; w['browUp'] += .6 * k
    return {k: np.clip(v, 0, 1) for k, v in w.items()}, gz
# ---- finer skin: one step of Loop's subdivision, as a matrix, so that weights, shapes and light go the same way
def loop_(T, weld, n):
    """T: triangles over n points; weld: points with the same number are one place. Returns (S, T2, pairs): new values = S @ old; pairs: for each new point the two old ones between which it lies"""
    W_ = weld[T]; E = np.sort(np.concatenate([W_[:, [0, 1]], W_[:, [1, 2]], W_[:, [2, 0]]]), 1); op = np.r_[T[:, 2], T[:, 0], T[:, 1]]; key = E[:, 0] * (int(weld.max()) + 1) + E[:, 1]; u, iv, ct = np.unique(key, return_inverse=True, return_counts=True); A = np.zeros((len(u), 2), int); B = np.zeros((len(u), 2), int); rep = np.zeros(int(weld.max()) + 1, int); rep[weld] = np.arange(n); A[iv] = rep[E]; o = np.argsort(iv, kind='stable'); st = np.r_[0, np.cumsum(ct)[:-1]]; B[:, 0] = op[o][st]; B[:, 1] = op[o][np.minimum(st + 1, st + ct - 1)]; inner = ct == 2
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); pu, pi = np.unique(e, axis=0, return_inverse=True); pi = pi.ravel(); m = len(T); q = np.zeros(len(pu), int); q[pi] = iv; a, b = A[q].T; c, d = B[q].T; ins = inner[q]; r = np.arange(len(pu)) + n
    bd = np.unique(A[~inner]); nb = [[] for _ in range(0)]; I, J, X = [], [], []
    def put(i, j, x): I.append(np.broadcast_to(i, np.shape(j)).ravel()); J.append(np.ravel(j)); X.append(np.broadcast_to(x, np.shape(j)).ravel().astype(float))
    put(r, a, np.where(ins, .375, .5)); put(r, b, np.where(ins, .375, .5)); put(r[ins], c[ins], .125); put(r[ins], d[ins], .125)
    wn = weld[A]; nw = int(weld.max()) + 1; M = sp.coo_matrix((np.ones(2 * len(A)), (np.r_[wn[:, 0], wn[:, 1]], np.r_[wn[:, 1], wn[:, 0]])), (nw, nw)).tocsr(); onb = np.zeros(nw, bool); onb[wn[~inner].ravel()] = True; eb = wn[~inner]; MB = sp.coo_matrix((np.ones(2 * len(eb)), (np.r_[eb[:, 0], eb[:, 1]], np.r_[eb[:, 1], eb[:, 0]])), (nw, nw)).tocsr(); v = np.maximum(np.asarray(M.sum(1)).ravel(), 1); be = (5 / 8 - (3 / 8 + np.cos(2 * np.pi / v) / 4) ** 2) / v; vb = np.asarray(MB.sum(1)).ravel()
    al = np.where(onb, np.where(vb == 2, .75, 1.), 1 - v * be); D = sp.diags(al) + sp.diags(np.where(onb, 0, be)) @ M + sp.diags(np.where(onb & (vb == 2), .125, 0)) @ MB; R = sp.coo_matrix((np.ones(nw), (np.arange(nw), rep)), (nw, n)).tocsr(); low = sp.coo_matrix(D @ R); G_ = sp.coo_matrix((np.ones(n), (np.arange(n), weld)), (n, nw)).tocsr(); up = (G_ @ low.tocsr()).tocoo()
    S = sp.coo_matrix((np.concatenate([up.data] + X), (np.concatenate([up.row] + I), np.concatenate([up.col] + J))), (n + len(pu), n)).tocsr(); e0, e1, e2 = pi[:m] + n, pi[m:2 * m] + n, pi[2 * m:] + n; T2 = np.concatenate([np.stack(x, 1) for x in ((T[:, 0], e0, e2), (e0, T[:, 1], e1), (e2, e1, T[:, 2]), (e0, e1, e2))]); return S, T2, np.r_[np.c_[np.arange(n), np.arange(n)], pu]
# ---- one mesh out of parts
MATN = {0: 'head', 1: 'hand', 2: 'skin_body', 3: 'eye', 5: 'fab_leather', 6: 'fab_metal', 7: 'fab_coarse', 8: 'hair_cards', 9: 'lash', 20: 'mouth', 21: 'teeth'}; FABN = ['wool', 'felt', 'linen', 'coarse', 'leather', 'knit']
def macro(uv, seed, hem, seam):
    """what the small cloth pictures cannot hold: uneven dye, wear at the edges"""
    P = np.c_[uv, np.zeros(len(uv))]; b = noise(P, 3.1, 4, seed=seed) * .5 + .5; m = noise(P, 17., 3, seed=seed + 5) * .5 + .5; return (.80 + .34 * b + .12 * (m - .5)) * (1 - .30 * (1 - seam) ** 3)
def gather(parts, s, ao, seed, fine=True):
    """-> list of blocks: one per part, all arrays by point, after the finer skin"""
    out = []; k = 0; skins = [p_ for p_ in parts if getattr(p_, 'src', None) is not None and p_.name in ('head', 'hand', 'skin')]
    for p_ in parts:
        a = ao[id(p_)]; N = p_.N if p_.N is not None else (None if p_.bind is None else normals(p_.bind, p_.T)); X = p_.bind; W = np.zeros((p_.n, len(JN))); W[:, :len(ALL)] = p_.W
        if p_.name[:3] == 'eye': W[:] = 0; W[:, JN.index(p_.name)] = 1
        if X is not None and getattr(p_, 'inn', None) is not None: X = X - N * p_.inn[:, None]
        out.append(dict(p=p_, name=p_.name, X=X, N=N, W=W, uv=np.asarray(p_.uv, float), col=p_.col, ao=a, T=p_.T, mat=np.asarray(getattr(p_, 'matv', np.full(p_.n, p_.mat))), tint=np.asarray(getattr(p_, 'tinv', np.full(p_.n, p_.tint))), fab=p_.fab, d=np.stack([p_.dirt, p_.hem, p_.seam, getattr(p_, 'trans_v', np.full(p_.n, p_.trans))], 1), src=getattr(p_, 'src', None), D={}))
    if fine and skins:
        b = [o for o in out if o['p'] in skins]; cut = np.cumsum([0] + [len(o['X']) for o in b]); T = np.concatenate([o['T'] + c for o, c in zip(b, cut)]); src = np.concatenate([o['src'] for o in b]); _, weld = np.unique(src, return_inverse=True); S, T2, pr = loop_(T, weld.ravel(), cut[-1]); ow = np.searchsorted(cut, pr[:, 0], 'right') - 1; tw = np.searchsorted(cut, T[:, 0], 'right') - 1; tw = np.tile(tw, 4)
        for i, o in enumerate(b):
            m = np.where(ow == i)[0]; ix = np.full(len(pr), -1); ix[m] = np.arange(len(m)); mid = (sp.coo_matrix((np.full(2 * len(m), .5), (np.tile(np.arange(len(m)), 2), np.r_[pr[m, 0], pr[m, 1]])), (len(m), cut[-1])).tocsr())[:, cut[i]:cut[i + 1]]; o['S'] = S[m]; o['cut'] = cut; o['all'] = b; o['mid'] = mid; o['T2'] = ix[T2[tw == i]]
        old = [(o['X'], o['N'], o['W']) for o in b]; f = lambda o, q: o['S'] @ np.concatenate([x[q] for x in old])
        for o in b: n = f(o, 1); o['X'], o['N'], o['W'] = f(o, 0), n / np.linalg.norm(n, axis=1, keepdims=True), np.maximum(f(o, 2), 0); [o.__setitem__(q, o['mid'] @ o[q]) for q in ('uv', 'col', 'd')]; o['ao'] = o['mid'] @ o['ao']; o['T'] = o['T2']; n = len(o['X']); o['mat'] = np.full(n, o['p'].mat); o['tint'] = np.zeros(n, int)
    for o in out: o['seed'] = seed
    return out
def prims(blocks, dyes, who=''):
    """blocks with the same stuff and dye become one primitive; cloth gets its years of wear (worn.py) into the colour of the points"""
    from worn import factor; cl = [o for o in blocks if np.isin(o['mat'], (4, 5)).any()]
    if cl and who:
        c_ = lambda f: np.concatenate([f(o) for o in cl]); n_ = [len(o['X']) for o in cl]; k = factor(who, c_(lambda o: o['X']), c_(lambda o: o['N']), c_(lambda o: o['W']), JN, c_(lambda o: o['mat']), np.repeat([o['fab'] for o in cl], n_), c_(lambda o: o['tint']), c_(lambda o: o['d'][:, 1]), None)
        for o, a in zip(cl, np.split(k, np.cumsum(n_)[:-1])): o['col'] = np.broadcast_to(np.asarray(o['col'], float), (len(o['X']), 3)) * a
    g = {}
    for o in blocks:
        for mt in np.unique(o['mat']):
            for ti in np.unique(o['tint'][o['mat'] == mt]):
                f = ((o['mat'] == mt) & (o['tint'] == ti))[o['T']]; f = f.all(1) if len(np.unique(o['tint'])) == 1 else f.sum(1) >= 2; T = o['T'][f]
                if not len(T): continue
                u, iv = np.unique(T, return_inverse=True); nm = f"fab_{FABN[o['fab']]}" if mt == 4 else MATN[int(mt)]; g.setdefault((nm, int(ti) if mt in (4, 5) else 0), []).append((o, u, iv.reshape(-1, 3)))
    out = []
    for (nm, ti), l in g.items():
        cat = lambda f: np.concatenate([f(o)[u] for o, u, _ in l]); k = np.cumsum([0] + [len(u) for _, u, _ in l]); T = np.concatenate([t + c for (_, _, t), c in zip(l, k)]); col = cat(lambda o: o['col']).astype(float); ao = cat(lambda o: o['ao']); uv = cat(lambda o: o['uv']); d = cat(lambda o: o['d']); q = dict(name=nm + ('' if not ti else '_dye%d' % ti), stuff=nm, dye=ti, T=T, l=l)
        if nm in ('head', 'hand'): col[:] = 1; uv = np.c_[uv[:, 0], 1 - uv[:, 1]]
        elif nm == 'eye': col[:] = 1; uv = np.c_[uv[:, 0] / 3.9 + .5, .5 - uv[:, 1] / 3.9]
        elif nm in ('hair_cards', 'lash'): pass
        elif nm in ('mouth', 'teeth'): uv = uv * 0 + .5
        else: col *= macro(uv, l[0][0]['seed'] + ti * 7, d[:, 1], d[:, 2])[:, None] if nm[:3] == 'fab' else 1.; uv = np.c_[uv[:, 0], -uv[:, 1]] / TILE
        top = np.ones(3) if nm in ('head', 'hand', 'eye') else np.maximum(col.max(0), 1e-4); dy = np.array(dyes[0][ti - 1]) if ti else np.ones(3); q.update(factor=top * dy * (GAIN if nm in ('hair_cards', 'skin_body') or nm[:3] == 'fab' else 2. if nm == 'lash' else 1.), C=np.c_[col / top, ao], uv=uv, d=d, X=cat(lambda o: o['X']), N=cat(lambda o: o['N']), W=cat(lambda o: o['W']), shapes=lambda nm_, l=l: [np.concatenate([o['D'][nm_][j][u] if nm_ in o['D'] else np.zeros((len(u), 3)) for o, u, _ in l]) for j in (0, 1)]); out.append(q)
    return out
class Glb:
    def __init__(s): s.b, s.n, s.j = [], 0, dict(asset=dict(version='2.0', generator='tools/people/unreal.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], skins=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[], animations=[]); s.seen = {}; s.zero = None
    def acc(s, a, ty, tgt=None, norm=False, mm=False):
        a = np.ascontiguousarray(a); ct = {'float32': 5126, 'uint16': 5123, 'uint8': 5121, 'uint32': 5125}[a.dtype.name]; d = dict(bufferView=len(s.j['bufferViews']), componentType=ct, count=len(a), type=ty)
        if norm: d['normalized'] = True
        if mm: d['min'], d['max'] = [np.atleast_1d(f(a, 0)).tolist() for f in (np.min, np.max)]
        b = a.tobytes(); pad = -len(b) % 4; s.j['bufferViews'].append(dict(buffer=0, byteOffset=s.n, byteLength=len(b), **({} if tgt is None else dict(target=tgt)))); s.b.append(b + b'\0' * pad); s.n += len(b) + pad; s.j['accessors'].append(d); return len(s.j['accessors']) - 1
    def nothing(s, n):
        """a shape that leaves this primitive alone: all of them read the same zeros"""
        if s.zero is None or s.zero[1] < n: s.zero = (s.acc(np.zeros((n, 3), np.float32), 'VEC3', 34962), n)
        if s.zero[1] == n: a = s.j['accessors'][s.zero[0]]; a['min'] = a['max'] = [0, 0, 0]; return s.zero[0]
        v = s.j['accessors'][s.zero[0]]['bufferView']; s.j['accessors'].append(dict(bufferView=v, componentType=5126, count=n, type='VEC3', min=[0, 0, 0], max=[0, 0, 0])); return len(s.j['accessors']) - 1
    def tex(s, uri):
        if uri not in s.seen: s.j['images'].append(dict(uri=uri)); s.j['textures'].append(dict(sampler=0, source=len(s.j['images']) - 1)); s.seen[uri] = len(s.j['textures']) - 1
        return dict(index=s.seen[uri])
    def write(s, path):
        b = b''.join(s.b); s.j['buffers'] = [dict(byteLength=len(b))]; j = {k: v for k, v in s.j.items() if v != []}; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); u = lambda x: int(x).to_bytes(4, 'little'); open(path + '.part', 'wb').write(b'glTF' + u(2) + u(28 + len(t) + len(b)) + u(len(t)) + b'JSON' + t + u(len(b)) + b'BIN\0' + b); os.replace(path + '.part', path); return os.path.getsize(path)
def axes(H):
    """turns the bones as in the Unreal mannequin: x runs along the limb (spine, neck, head, left arm, right leg towards the next joint; right arm and left leg away from it), y as near to the front as it can be"""
    A = {}; kid = {}
    for b in JN:
        if PJ[b] and b[:3] != 'eye': kid.setdefault(PJ[b], b)
    kid.update({b: k for b, k in (('pelvis', 'spine1'), ('spine3', 'neck'), ('handL', 'middle1L'), ('handR', 'middle1R')) if k in JN and b in JN}); un = lambda v: v / (np.linalg.norm(v) + 1e-12)
    for b in JN:
        u = UE[b]
        if b[:3] == 'eye': x = np.array([0, 0, 1.])
        elif u == 'head': x = np.array([0, 1., 0])
        elif b in kid and np.linalg.norm(H[kid[b]] - H[b]) > 1e-5: x = un(H[kid[b]] - H[b])
        else: x = None
        if u[:4] == 'foot': x = un(H[b] - H[PJ[b]])
        if u[:4] == 'ball': x = np.array([0, 0, 1.])
        if x is None: x = un(H[b] - H[PJ[b]])
        if b[:3] != 'eye' and (u.startswith(('thigh', 'calf', 'foot', 'ball')) and u[-2:] == '_l' or not u.startswith(('thigh', 'calf', 'foot', 'ball')) and u[-2:] == '_r'): x = -x
        f = np.array([0, 0, 1.]) if abs(x[2]) < .9 else np.array([0, 1., 0]); y = un(f - x * (x @ f)); A[b] = np.stack([x, y, np.cross(x, y)], 1)
    return A
def skeleton_(G, H):
    A = axes(H); I3 = np.eye(3)
    n0 = len(G.j['nodes']); G.j['nodes'].append(dict(name='root', children=[n0 + 1]))
    for b in JN: p = PJ[b]; G.j['nodes'].append(dict(name=UE[b], translation=[float(x) for x in (A[p] if p else I3).T @ (H[b] - (H[p] if p else 0))], rotation=[float(x) for x in Ro.from_matrix((A[p] if p else I3).T @ A[b]).as_quat()], **({'children': [n0 + 1 + JN.index(c) for c in JN if PJ[c] == b]} if b in PJ.values() else {})))
    I = np.tile(np.eye(4, dtype=np.float32), (len(JN) + 1, 1, 1)); I[1:, :3, :3] = np.stack([A[b] for b in JN]); I[1:, 3, :3] = -np.stack([A[b].T @ H[b] for b in JN]); G.j['skins'].append(dict(joints=list(range(n0, n0 + len(JN) + 1)), skeleton=n0, inverseBindMatrices=G.acc(I.reshape(-1, 16), 'MAT4'))); G.j['scenes'][0]['nodes'].append(n0); return n0
def mesh(G, name, P, shapes, tex):
    """P: primitives; shapes: names; tex: names of the pictures of this head"""
    pr = []
    for q in P:
        nm = q['stuff']; W = np.c_[np.zeros(len(q['X'])), q['W']]; ix = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, ix, 1); w = np.where(w < .002, 0, w); w /= w.sum(1, keepdims=True); ix = np.where(w > 0, ix, 0); at = dict(POSITION=G.acc(q['X'].astype(np.float32), 'VEC3', 34962, mm=True), NORMAL=G.acc((q['N'] / np.linalg.norm(q['N'], axis=1, keepdims=True)).astype(np.float32), 'VEC3', 34962), TEXCOORD_0=G.acc(q['uv'].astype(np.float32), 'VEC2', 34962), TEXCOORD_1=G.acc(q['d'][:, :2].astype(np.float32), 'VEC2', 34962), TEXCOORD_2=G.acc(q['d'][:, 2:].astype(np.float32), 'VEC2', 34962), COLOR_0=G.acc(np.round(np.clip(q['C'], 0, 1) * 65535).astype(np.uint16), 'VEC4', 34962, norm=True), JOINTS_0=G.acc(ix[:, :4].astype(np.uint8), 'VEC4', 34962), WEIGHTS_0=G.acc(w[:, :4].astype(np.float32), 'VEC4', 34962))
        if (w[:, 4:] > 0).any(): at.update(JOINTS_1=G.acc(ix[:, 4:].astype(np.uint8), 'VEC4', 34962), WEIGHTS_1=G.acc(w[:, 4:].astype(np.float32), 'VEC4', 34962))
        tg = []
        for sh in shapes: dP, dN = q['shapes'](sh); tg.append(dict(POSITION=G.acc(dP.astype(np.float32), 'VEC3', 34962, mm=True), NORMAL=G.acc(dN.astype(np.float32), 'VEC3', 34962)) if np.abs(dP).max() > 2e-5 else dict(POSITION=G.nothing(len(dP)), NORMAL=G.nothing(len(dP))))
        f = tex.get(nm, nm); m = dict(name=q['name'] if nm not in tex else tex[nm], doubleSided=nm[:3] == 'fab' or nm in ('hair_cards', 'lash'), pbrMetallicRoughness=dict(baseColorFactor=[float(min(1, x)) for x in q['factor']] + [1.], metallicFactor=0., roughnessFactor=.5), extras=dict(stuff=nm, dye=q['dye']))
        if nm not in ('mouth', 'teeth'): m['pbrMetallicRoughness']['baseColorTexture'] = G.tex(f + ('_color.png' if nm in ('hair_cards', 'lash') else '_color.jpg'))
        if nm in ('hair_cards', 'lash'): m.update(alphaMode='MASK', alphaCutoff=.33)
        if nm == 'hair_cards': m['normalTexture'] = G.tex(f + '_normal.png')
        elif nm not in ('mouth', 'teeth', 'eye', 'lash'): m['normalTexture'] = G.tex(f + ('_normal.jpg' if nm in tex else '_normal.png')); m['pbrMetallicRoughness'].update(metallicRoughnessTexture=G.tex(f + '_orm.jpg'), roughnessFactor=1., metallicFactor=1.); m['occlusionTexture'] = G.tex(f + '_orm.jpg')
        if nm == 'eye': m['pbrMetallicRoughness']['roughnessFactor'] = .08
        G.j['materials'].append(m); pr.append(dict(attributes=at, indices=G.acc(q['T'].ravel().astype(np.uint32), 'SCALAR', 34963), material=len(G.j['materials']) - 1, **(dict(targets=tg) if tg else {})))
    G.j['meshes'].append(dict(name=name, primitives=pr, **(dict(weights=[0.] * len(shapes), extras=dict(targetNames=list(shapes))) if shapes else {}))); G.j['nodes'].append(dict(name=name, mesh=len(G.j['meshes']) - 1, skin=0)); G.j['scenes'][0]['nodes'].append(len(G.j['nodes']) - 1); return len(G.j['nodes']) - 1
# ---- pictures of one head, the hands, the eyes
def pictures(out, tag, skin_, seed, iris=None, hands=False):
    a, b = (SK.hand_maps if hands else SK.head_maps)(skin_, seed); save = lambda p_, q, sr=False: Image.fromarray((np.clip(enc(q) if sr else q, 0, 1) * 255 + .5).astype(np.uint8)).save(p_, quality=95, subsampling=0); from PIL import Image
    xy = (b[:, :, :2] - .5) * 2; save(f'{out}/{tag}_color.jpg', a, True); save(f'{out}/{tag}_normal.jpg', np.dstack([xy, np.sqrt(np.clip(1 - (xy ** 2).sum(2), 0, 1))]) * .5 + .5); save(f'{out}/{tag}_orm.jpg', np.dstack([np.ones_like(b[:, :, 0]), np.maximum(b[:, :, 2], .3), 0 * b[:, :, 0]]))
    if iris is not None:
        from unreal_tex import grid, vn; x, y = grid(1024, 1024); X, Y = (x - .5) * 3.9, (.5 - y) * 3.9; r, t = np.hypot(X, Y), np.arctan2(Y, X) / (2 * np.pi) + .5; fib = vn(t, r / 4, 88, 36, seed) * .6 + vn(t, r / 4, 214, 56, seed + 1) * .4; ss = lambda a_, b_, v: sm(a_, b_, v); ir = np.asarray(iris)[None, None] * ((.38 + 1.2 * fib) * (1.35 - .55 * ss(.2, .42, r)) * (1 - .75 * ss(.42, .53, r)))[..., None]; v = vn(t, r / 4, 56, 9, seed + 2, (vn(x, y, 35, 35, seed + 3) * 2, 0 * x)); scl = np.array([.50, .44, .39]) * (.92 + .12 * vn(x, y, 27, 27, seed + 4))[..., None]; k = (ss(.55, .85, v) * ss(.6, 1.3, r) * .8 + ss(.9, 1.35, r) * .45)[..., None]; scl = scl * (1 - k * np.array([0, .30, .38])); i_ = (1 - ss(.50, .545, r))[..., None]; save(f'{out}/{tag}_eye_color.jpg', (scl * (1 - i_) + ir * i_) * (1 - .985 * (1 - ss(.155, .185, r)))[..., None], True)
def mouthparts(s):
    """what an open mouth shows: its inside, teeth and tongue"""
    B = base(); Q, QT, hd, ha, im = SK.faces(); c = B['UV'][QT].mean(1); z = s.VB[Q].mean(1)[:, 2]; keep = im & (WB[:, BI['head']][Q].min(1) > .5); w1 = lambda n: np.eye(len(ALL))[np.full(n, BI['head'])]
    src, uv, T = part(Q, QT, B['UV'], keep); s.parts.append(Part('mouth', T, uv, 20, col=(.16, .045, .035), W=WB[src], bind=s.VB[src], N=s.NB[src])); s.parts[-1].vs = src
    for g, col, nm in (('upper-teeth', (.34, .29, .21), 21), ('lower-teeth', (.32, .27, .19), 21), ('tongue', (.24, .075, .06), 20)): f = B['G']['helper-' + g]; src, uv, T = part(B['Q'][f], B['QT'][f], B['UV'], np.ones(len(f), bool)); s.parts.append(Part('teeth' if nm == 21 else 'mouth', T, uv, nm, col=col, W=w1(len(src)), bind=s.V[src])); s.parts[-1].vs = src
def faceshapes(s, blocks):
    """the changes of the face at every point of the head, from the shape targets of the base mesh"""
    body = {**s.spec['body']}; V0 = shape(body); out = {}; tr = cKDTree(s.V)
    for nm, tg in FACE.items():
        V1 = shape({**body, 't': {**body.get('t', {}), **{'expression/units/caucasian/' + k: a for k, a in tg.items()}}}); dV = V1 - V0; dN = normals(s.VB + dV[:13380], TB) - s.NB
        for o in blocks:
            if 'S' in o: a = [np.concatenate([q[x['src']] for x in o['all']]) for q in (dV, dN)]; o['D'][nm] = (o['S'] @ a[0], o['S'] @ a[1]); continue
            if o['name'] in ('lashl', 'lashr'): o['D'][nm] = (dV[tr.query(o['X'])[1]], np.zeros_like(o['X']))
            elif getattr(o['p'], 'vs', None) is not None: o['D'][nm] = (dV[o['p'].vs], np.zeros_like(o['X']))
    return list(FACE)
def split(s): h = [p_ for p_ in s.parts if p_.name in HEADS and p_.sim is None]; return [p_ for p_ in s.parts if p_ not in h], h
def resample(a, dur, loop, n):
    """frames -> n + 1 values from 0 to dur; a loop ends where it began"""
    f = len(a); a = np.concatenate([a, a[:1]]) if loop else a; return CubicSpline(np.linspace(0, dur, len(a)), a, axis=0, bc_type='periodic' if loop else 'not-a-knot')(np.linspace(0, dur, n + 1))
def clips_(G, name, n0, nb, nh, cl, co, AX, HH, H, fs, rep, rng, info):
    for cn, r, a in cl:
        loop = not r.get('once'); dur = float(r['dur']); f = r['frames']; N_ = f if f / dur >= 24 else int(round(dur * 30)); t = np.linspace(0, dur, N_ + 1); M = r['M']; R = M[:, :, :3, :3]; pos = np.einsum('fbij,bj->fbi', R, HH[:len(ALL)]) + M[:, :, :3, 3]; chs, sams = [], []; ti = G.acc(t.astype(np.float32), 'SCALAR', mm=True); fw_, gz = face(cn, t, dur, loop, rng)
        def ch(node, path, v, ty): sams.append(dict(input=ti, output=G.acc(v.astype(np.float32), ty), interpolation='LINEAR')); chs.append(dict(sampler=len(sams) - 1, target=dict(node=node, path=path)))
        for i, b in enumerate(ALL):
            p = PAR[b]; L = R[:, i] if p is None else np.einsum('fji,fjk->fik', R[:, BI[p]], R[:, i]); q = Ro.from_matrix((AX[p] if p else np.eye(3)).T @ L @ AX[b]).as_quat(); q = q * np.cumprod(np.r_[1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)])[:, None]; qe = np.concatenate([q, q[:1] * np.sign((q[:1] * q[-1:]).sum())]) if loop else q; q2 = CubicSpline(np.linspace(0, dur, len(qe)), qe, axis=0)(t); q2 /= np.linalg.norm(q2, axis=1, keepdims=True); ch(n0 + 1 + i, 'rotation', q2, 'VEC4'); tr = pos[:, i] if p is None else np.einsum('fji,fj->fi', R[:, BI[p]], pos[:, i] - pos[:, BI[p]])
            if p is None or np.abs(tr - (H[b] - H[p])).max() > 1e-4: ch(n0 + 1 + i, 'translation', resample(tr @ (AX[p] if p else np.eye(3)), dur, loop, N_), 'VEC3')
        for j, d in enumerate('LR'): ch(n0 + 1 + len(ALL) + j, 'rotation', Ro.from_matrix(AX['head'].T @ (Ro.from_euler('y', gz[:, :1], degrees=True) * Ro.from_euler('x', -gz[:, 1:], degrees=True)).as_matrix() @ AX['eye' + d]).as_quat(), 'VEC4')
        for k_ in nb: ch(k_, 'weights', resample(co[a:a + f], dur, loop, N_).reshape(-1), 'SCALAR')
        if nh is not None: ch(nh, 'weights', np.stack([fw_[k] for k in fs], 1).reshape(-1), 'SCALAR')
        G.j['animations'].append(dict(name=cn, channels=chs, samplers=sams)); info.append(dict(name=cn, seconds=round(dur, 4), frames=N_ + 1, loop=loop, speed=round(float(r['speed']), 4), cloth_miss_mm=rep[cn], **(dict(way=[round(float(x), 3) for x in np.interp(np.linspace(0, 1, 21), np.linspace(0, 1, f), [r['way'][i] for i in range(f)] if not callable(r['way']) else [r['way'](x) for x in np.linspace(0, 1, f)])]) if r.get('way') is not None else {})))
def bare(s, name, out, H, sizes):
    """the closed skin from head to foot in the rest pose, and the head with its neck cut off and closed; with eyes. Plain surface for fitting another body to, never to be shown"""
    Q, QT, hd, ha, im = SK.faces(); B = base(); W = np.c_[WB, np.zeros((len(WB), 2))]; tex = dict(head=f'{name}_h0', eye=f'{name}_h0_eye'); eyes = [p_ for p_ in s.parts if p_.name in ('eyeL', 'eyeR')]
    def block(nm, V, N, T, uv, W_, stuff): n = len(V); return dict(name=nm, stuff=stuff, dye=0, T=T, factor=np.ones(3), C=np.ones((n, 4)), uv=uv, d=np.zeros((n, 4)), X=V, N=N, W=W_)
    def eye(p_): w = np.zeros((p_.n, len(JN))); w[:, JN.index(p_.name)] = 1; N = p_.N if p_.N is not None else normals(p_.bind, p_.T); return block('eye', p_.bind, N, p_.T, np.c_[p_.uv[:, 0] / 3.9 + .5, .5 - p_.uv[:, 1] / 3.9], w, 'eye')
    def save(nm, V, T, W_, uv=None):
        S, T2, _ = loop_(T, np.arange(len(V)), len(V)); X = S @ V; w = np.maximum(S @ W_, 0); G = Glb(); skeleton_(G, H); mesh(G, nm, [block('skin', X, normals(X, T2), T2, np.zeros((len(X), 2)), w, 'mouth')] + [eye(p_) for p_ in eyes], [], tex); G.j['materials'][0]['pbrMetallicRoughness']['baseColorFactor'] = [.55, .36, .27, 1.]; sizes[f'{name}_{nm}.glb'] = G.write(f'{out}/{name}_{nm}.glb')
        with open(f'{out}/{name}_{nm}.obj', 'w') as f: f.write('# metres, y up, faces +z; closed skin\n' + ''.join('v %.5f %.5f %.5f\n' % tuple(x) for x in X) + ''.join('f %d %d %d\n' % tuple(x) for x in T2 + 1))
        sizes[f'{name}_{nm}.obj'] = os.path.getsize(f'{out}/{name}_{nm}.obj')
    save('bare_body', s.VB, TB, W); y0 = H['neck'][1] - .012; keep = s.VB[TB][:, :, 1].min(1) > y0; keep &= np.abs(s.VB[TB][:, :, 0]).max(1) < .16
    # only the piece that holds the nose
    import scipy.sparse.csgraph as cg; T = TB[keep]; n_, l = cg.connected_components(sp.coo_matrix((np.ones(len(T) * 3), (T.ravel(), np.roll(T, 1, 1).ravel())), (len(s.VB),) * 2)); T = T[l[T[:, 0]] == l[int(np.argmax(np.where(WB[:, BI['head']] > .9, s.VB[:, 2], -9)))]]; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); have = {tuple(e) for e in E}; rim_ = [e for e in have if (e[1], e[0]) not in have]; c = s.VB[sorted({a for e in rim_ for a in e})].mean(0); V = np.r_[s.VB, [c]]; T = np.r_[T, [(e[1], e[0], len(s.VB)) for e in rim_]]; u, iv = np.unique(T, return_inverse=True); W2 = np.r_[W, [W[rim_[0][0]]]]
    save('bare_head', V[u], iv.reshape(-1, 3), W2[u])
def person(name, out, kmax=40, apart=False):
    t0 = time.time(); s, runs, seed = make(name); mouthparts(s); H = {**s.sk.H}; B = base(); rng = np.random.default_rng(seed)
    for d in 'LR': P = s.V[np.unique(B['Q'][B['G'][f'helper-{d.lower()}-eye']])]; H['eye' + d] = (P.max(0) + P.min(0)) / 2
    bp, hp = split(s); ao = np.mean([pack.shade(s, r) for _, r in runs[:2]], 0); k = np.cumsum([0] + [p_.n for p_ in s.parts]); aod = {id(p_): ao[a:b] for p_, a, b in zip(s.parts, k, k[1:])}; bb, hb = gather(bp, s, aod, seed), gather(hp, s, aod, seed)
    # cloth: what the bones leave over, as few shapes as will do
    sim = [o for o in bb if o['p'].sim is not None]; s2 = copy.copy(s); s2.parts = [o['p'] for o in sim]; n = sum(o['p'].n for o in sim); W = np.concatenate([o['W'][:, :len(ALL)] for o in sim]); ix = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, ix, 1); w = np.where(w < .002, 0, w); w /= w.sum(1, keepdims=True); F_ = sum(r['frames'] for _, r in runs); D = np.empty((F_, n, 6), np.float32); at = 0; cl = []
    for cn, r in runs:
        r.pop('gn', None)
        for f in range(r['frames']): q = posed(s2, r, [f]); X = np.concatenate([a[0] for a, _ in q]); N = np.concatenate([b[0] for _, b in q]); r['gn'].clear(); M = np.einsum('nk,nkij->nij', w, r['M'][f][ix]); iA = np.linalg.inv(M[:, :, :3]); D[at + f, :, :3] = np.einsum('nij,nj->ni', iA, X - M[:, :, 3]); q = np.einsum('nij,nj->ni', iA, N); D[at + f, :, 3:] = q / np.linalg.norm(q, axis=1, keepdims=True)
        cl.append((cn, r, at)); at += r['frames']
    fw = np.concatenate([np.full(r['frames'], (.7 if cn in ('run', 'stumble') else 1.5 if cn == 'walk' else 1.) / np.sqrt(r['frames'] / 60)) for cn, r, _ in cl]).astype(np.float32); mean = (D * (fw ** 2)[:, None, None]).sum(0) / (fw ** 2).sum(); D -= mean; D[:, :, 3:] *= .03; D = D.reshape(F_, -1); D *= fw[:, None]; G_ = np.zeros((F_, F_))
    for i in range(0, D.shape[1], 200000): G_ += D[:, i:i + 200000].astype(float) @ D[:, i:i + 200000].T.astype(float)
    e, U = np.linalg.eigh(G_); o_ = np.argsort(-e); miss = np.sqrt(np.maximum(1 - np.cumsum(e[o_]) / e.sum(), 0)); K = int(min(kmax, np.searchsorted(-miss, -.02) + 1)); U = U[:, o_[:K]].astype(np.float32); c_ = U.T @ D; D /= fw[:, None]; co = U / fw[:, None]; sc = np.abs(co).max(0) + 1e-9; co = co / sc; c_ = (c_ * sc[:, None]).reshape(K, n, 6); rep = {}
    for cn, r, a in cl: i = slice(a, a + r['frames']); er = np.linalg.norm((D[i] - co[i] @ c_.reshape(K, -1)).reshape(-1, n, 6)[:, :, :3], axis=2); rep[cn] = (round(float(er.mean()) * 1e3, 2), round(float(np.quantile(er[:, ::7], .99)) * 1e3, 1))
    del D; c_[:, :, 3:] /= .03; nn = mean[:, 3:]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; sims = [f'sim_{i:02d}' for i in range(K)]; a = 0
    for o in sim: m = o['p'].n; o['X'], o['N'] = mean[a:a + m, :3].astype(float), nn[a:a + m].astype(float); o['D'] = {q: (c_[i, a:a + m, :3], c_[i, a:a + m, 3:]) for i, q in enumerate(sims)}; a += m
    fs = faceshapes(s, hb); dy = s.spec['dyes'] if not isinstance(s.spec['dyes'][0], str) else None; from dyes import ROWS; dy = ROWS.get(name, dy); AX = axes(H); P1, P2 = prims(bb, dy, name), prims(hb, dy, name); tex = dict(head=f'{name}_h0', hand=f'{name}_hand', eye=f'{name}_h0_eye'); HH = np.stack([H[b] for b in JN]); info = []; frng = rng.bit_generator.state
    sizes = {}; G = Glb(); n0 = skeleton_(G, H); nb = [mesh(G, 'body', P1, sims, tex)]; nh = mesh(G, 'head', P2, fs, tex); clips_(G, name, n0, nb, nh, cl, co, AX, HH, H, fs, rep, rng, info); size = G.write(f'{out}/{name}.glb')
    if apart:          # the clothes alone, a mesh for each piece, and the bare body, for somebody else's head and skin
        rng.bit_generator.state = frng; G = Glb(); n0 = skeleton_(G, H); nb = []; seen = {}
        for o in bb + hb:
            nm = o['name']
            if nm in ('head', 'hand', 'skin', 'eyeL', 'eyeR', 'lashl', 'lashr', 'mouth', 'teeth', 'hair', 'coil', 'caphair'): continue
            seen[nm] = seen.get(nm, 0) + 1; k_ = mesh(G, nm + ('' if seen[nm] < 2 else str(seen[nm])), prims([o], dy), sims if o['p'].sim is not None else [], tex); nb += [k_] if o['p'].sim is not None else []
        clips_(G, name, n0, nb, None, cl, co, AX, HH, H, fs, rep, rng, []); sizes[f'{name}_clothes.glb'] = G.write(f'{out}/{name}_clothes.glb'); bare(s, name, out, H, sizes)
    tri_ = {nm: int(sum(len(q['T']) for q in P)) for nm, P in (('body', P1), ('head', P2))}; pts = {nm: int(sum(len(q['X']) for q in P)) for nm, P in (('body', P1), ('head', P2))}
    pictures(out, f'{name}_h0', s.spec['skin'], seed, s.spec.get('iris', (.10, .055, .025))); pictures(out, f'{name}_hand', s.spec['skin'], seed, hands=True)
    J = dict(name=name, who=(CA.CAST[name]['f'].__doc__ or '').strip(), sex='man' if s.sex_ else 'woman', age=s.spec['body']['age'], tall=round(float(s.sk.tall), 3), glb=f'{name}.glb', bytes=size, apart=sizes, triangles=tri_, points=pts, cloth_shapes=K, face_shapes=fs, clips=info, dyes=dy, dye_gain=GAIN, materials={q['name']: dict(stuff=q['stuff'], dye=q['dye'], factor=[round(float(x), 4) for x in q['factor']]) for q in P1 + P2}, heads=[dict(glb=f'{name}.glb', mesh='head')]); json.dump(J, open(f'{out}/{name}.json', 'w'), indent=1, default=float); print(name, 'glb', round(size / 1e6, 1), 'MB, triangles', tri_, 'cloth shapes', K, 'miss', rep, round(time.time() - t0), 's', flush=True); return J
if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]; hn = int(a[a.index('--heads') + 1]) if '--heads' in a else 0; names = [x for i, x in enumerate(a[1:], 1) if x[:2] != '--' and a[i - 1] != '--heads']; os.makedirs(out, exist_ok=True)
    for n in names:
        person(n, out, apart='--apart' in a)
        if hn: import unreal_heads; unreal_heads.heads(n, out, hn)
