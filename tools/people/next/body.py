"""Bodies from the MakeHuman base mesh and its shape targets (CC0, read from the data/mpfb2 folder of the anny package). Metres, y up, facing +z, the person's left is +x."""
import gzip, json, re, functools, numpy as np
from core import *
MH = DATA + 'anny/anny/data/mpfb2/'
@functools.lru_cache(None)
def base():
    f = CACHE + 'base.npz'
    try: z = np.load(f, allow_pickle=True); return {k: z[k] if z[k].shape else z[k].item() for k in z.files}
    except FileNotFoundError: pass
    V, UV, Q, QT, G, g = [], [], [], [], {}, None
    for l in open(MH + '3dobjs/base.obj'):
        w = l.split()
        if not w: continue
        if w[0] == 'v': V.append([float(x) for x in w[1:4]])
        elif w[0] == 'vt': UV.append([float(x) for x in w[1:3]])
        elif w[0] == 'g': g = w[1]; G.setdefault(g, [])
        elif w[0] == 'f': a = [x.split('/') for x in w[1:]]; G[g].append(len(Q)); Q.append([int(x[0]) - 1 for x in a] + [-1] * (4 - len(a))); QT.append([int(x[1]) - 1 for x in a] + [-1] * (4 - len(a)))
    d = dict(V=np.array(V), UV=np.array(UV), Q=np.array(Q), QT=np.array(QT), G={k: np.array(v) for k, v in G.items()}); np.savez(f, **{k: np.array(v, dtype=object) if isinstance(v, dict) else v for k, v in d.items()}); return d
@functools.lru_cache(None)
def target(name):
    i, d = [], []
    for l in gzip.open(MH + 'targets/' + name + '.target.gz', 'rt'):
        w = l.split()
        if len(w) == 4 and w[0][0] != '#': i.append(int(w[0])); d.append([float(x) for x in w[1:]])
    return np.array(i, int), np.array(d).reshape(-1, 3)
def tri(q): a = q[:, [0, 1, 2]]; b = q[q[:, 3] >= 0][:, [0, 2, 3]]; return np.concatenate([a, b])
JOINT = dict(pelvis='pelvis', spine1='spine-3', spine2='spine-2', spine3='spine-1', neck='neck', head='head', head2='head-2', jaw='jaw')
def macro(sex, age, muscle, weight, height, prop=.5):
    """age in years (20-90); muscle, weight, height: 0..1, .5 = average"""
    o = np.clip((age - 25) / 65, 0, 1); A = dict(young=1 - o, old=o); S = {'female': 1 - sex, 'male': sex}; tern = lambda v, n: {'min' + n: max(0, 1 - 2 * v), 'average' + n: 1 - abs(2 * v - 1), 'max' + n: max(0, 2 * v - 1)}; M, W, H = tern(muscle, 'muscle'), tern(weight, 'weight'), tern(height, 'height'); r = {}
    for s, a in S.items():
        for g, b in A.items():
            if a * b <= 0: continue
            r[f'macrodetails/caucasian-{s}-{g}'] = a * b
            for m, c in M.items():
                for w, d in W.items():
                    k = a * b * c * d
                    if k <= 0: continue
                    r[f'macrodetails/universal-{s}-{g}-{m}-{w}'] = k
                    for h, e in H.items():
                        if h[:3] != 'ave' and e > 0: r[f'macrodetails/height/{s}-{g}-{m}-{w}-{h}'] = k * e
                    for pn, e in (('idealproportions', max(0, 2 * prop - 1)), ('uncommonproportions', max(0, 1 - 2 * prop))):
                        if e > 0: r[f'macrodetails/proportions/{s}-{g}-{m}-{w}-{pn}'] = k * e
                    if s == 'female': r[f'breast/{s}-{g}-{m}-{w}-averagecup-averagefirmness'] = k
    return r
def shape(spec):
    """spec: sex 0..1, age, muscle, weight, tall (metres, exact), prop, t: {target: amount}. 'x/@-name' stands for both sides."""
    B = base(); V = B['V'].copy(); r = macro(spec.get('sex', 1), spec['age'], spec.get('muscle', .5), spec.get('weight', .5), spec.get('h', .5), spec.get('prop', .5))
    for k, a in spec.get('t', {}).items():
        for n in ([k.replace('@', 'l'), k.replace('@', 'r')] if '@' in k else [k]): r[n] = r.get(n, 0) + a
    miss = []
    for k, a in r.items():
        try: i, d = target(k); V[i] += d * a
        except FileNotFoundError: miss.append(k)
    if [m for m in miss if 'averagecup' not in m]: raise KeyError(miss)
    V *= .1; bd = V[:13380]; V[:, 1] -= bd[:, 1].min(); V *= spec['tall'] / V[:13380, 1].max(); return V
def joints(V):
    G = base()['G']; Q = base()['Q']; J = {}
    for g, f in G.items():
        if g.startswith('joint-'): J[g[6:]] = V[np.unique(Q[f])].mean(0)
    return J
BONES = ['pelvis', 'spine1', 'spine2', 'spine3', 'neck', 'head'] + [b + s for s in 'LR' for b in ('clav', 'uarm', 'farm', 'hand', 'thigh', 'calf', 'foot', 'ball')]
FING = [f'{f}{k}{s}' for s in 'LR' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for k in (1, 2, 3)]; ALL = BONES + FING; BI = {b: i for i, b in enumerate(ALL)}
PAR = {b: None for b in ['pelvis']} | dict(spine1='pelvis', spine2='spine1', spine3='spine2', neck='spine3', head='neck')
for s in 'LR':
    PAR |= {'clav' + s: 'spine3', 'uarm' + s: 'clav' + s, 'farm' + s: 'uarm' + s, 'hand' + s: 'farm' + s, 'thigh' + s: 'pelvis', 'calf' + s: 'thigh' + s, 'foot' + s: 'calf' + s, 'ball' + s: 'foot' + s}
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'): PAR |= {f + '1' + s: 'hand' + s, f + '2' + s: f + '1' + s, f + '3' + s: f + '2' + s}
def skeleton(V):
    """bone heads and tails in the rest pose"""
    rg = json.load(open(MH + 'rigs/standard/rig.game_engine.json')); rg = rg.get('bones', rg); J = joints(V); H, T = {}, {}
    nm = {'pelvis': 'pelvis', 'spine_01': 'spine1', 'spine_02': 'spine2', 'spine_03': 'spine3', 'neck_01': 'neck', 'head': 'head'}
    for a, b in (('clavicle', 'clav'), ('upperarm', 'uarm'), ('lowerarm', 'farm'), ('hand', 'hand'), ('thigh', 'thigh'), ('calf', 'calf'), ('foot', 'foot'), ('ball', 'ball')):
        for s in 'lr': nm[f'{a}_{s}'] = b + s.upper()
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        for k in '123':
            for s in 'lr': nm[f'{f}_0{k}_{s}'] = f + k + s.upper()
    def at(e):
        if e['strategy'] == 'CUBE': return J[e['cube_name'][6:]]
        if e['strategy'] == 'VERTEX': return V[e['vertex_index']]
        return V[e['vertex_indices']].mean(0)
    for a, b in nm.items(): H[b] = at(rg[a]['head']); T[b] = at(rg[a]['tail'])
    return H, T, nm
@functools.lru_cache(None)
def weights():
    """skin weights of all 19158 points of the base mesh (n, bones)"""
    w = json.load(open(MH + 'rigs/standard/weights.game_engine.json')); w = w.get('weights', w); _, _, nm = skeleton(base()['V']); W = np.zeros((19158, len(ALL)))
    for a, b in nm.items():
        for i, x in w.get(a, []): W[int(i), BI[b]] += x
    s = W.sum(1, keepdims=True); W[s[:, 0] < 1e-6, BI['pelvis']] = 1; return W / np.where(s < 1e-6, 1, s)
def rot(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); x, y, z = np.asarray(ax, float) / np.linalg.norm(ax); return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
def eul(x=0, y=0, z=0): return rot((0, 1, 0), y) @ rot((1, 0, 0), x) @ rot((0, 0, 1), z)
def pose(H, R, root=(0, 0, 0)):
    """R: {bone: 3x3 turn in the parent's frame, all frames being parallel to the world at rest}. Returns (bones, 3, 4) that take rest points to posed points."""
    M = np.zeros((len(ALL), 3, 4)); g = {}; at = {}
    for b in ALL:
        pa = PAR[b]; r = R.get(b, np.eye(3)); 
        if pa is None: g[b] = r; at[b] = H[b] + np.asarray(root)
        else: g[b] = g[pa] @ r; at[b] = at[pa] + g[pa] @ (H[b] - H[pa])
        M[BI[b], :, :3] = g[b]; M[BI[b], :, 3] = at[b] - g[b] @ H[b]
    return M
def skin(V, W, M):
    """dual-quaternion like: matrices are blended, then made into a turn again, so that wrists and knees keep their volume"""
    B = np.einsum('nb,bij->nij', W, M); A = B[:, :, :3]; c = np.einsum('nb,nj->nj', W, V) if False else V
    lin = np.einsum('nij,nj->ni', A, V) + B[:, :, 3]; return lin
