"""The light people for far away, for Unreal: from every finished .bin one <name>_far.glb with two meshes, 'far1' (about 1,000 triangles) and 'far2' (about 225), on one skeleton of 16 joints, without cloth shapes and without pictures: the colour is in the points (COLOR_0 linear and not yet dyed, alpha = openness to the sky), TEXCOORD_0.x = which dye colours the point (0 none, 1, 2, 3), TEXCOORD_0.y = dirt. The dye sets stand in far.json. All movements, at the frames of the .bin.
python3 far.py <folder with .bin> <out folder> [names]"""
import sys, os, json, glob, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import gzip; from scipy.spatial.transform import Rotation as Ro; from PIL import Image
from unreal import Glb
KEEP = dict(spine1='pelvis', spine2='spine3', clavL='spine3', clavR='spine3', ballL='footL', ballR='footR', neck='head')          # these joints go into another one; fingers go into the hand
def one(path, out):
    b = gzip.open(path).read(); k = int.from_bytes(b[:4], 'little'); M = json.loads(b[4:4 + k]); G = lambda q: np.frombuffer(b, q[1], q[2], 4 + k + q[0]); name = M['name']; B = M['bones']; to = []
    for x in B:
        y = KEEP.get(x, x)
        if x[:-1] and x[:-1].rstrip('123') in ('thumb', 'index', 'middle', 'ring', 'pinky'): y = 'hand' + x[-1]
        to.append(y if y in B else x)
    J = [x for x in B if x in to]; to = np.array([J.index(y) for y in to]); g = Glb(); far = []; lv = {L['level']: L for L in M['lods']}; maps = {}
    for q, f in ((0, 'h'), (1, 'f')):
        p = path[:-4] + f'_{f}_l.webp'; maps[q] = np.asarray(Image.open(p).convert('RGB')) / 255. if os.path.exists(p) else None
    geo = []
    for li in (3, 4):
        L = lv[li]; n = L['n']; P = (M['lo'] + G(L['pos']).reshape(3, n) / 65535. * (M['hi'] - M['lo'])).T; N = G(L['nor']).reshape(3, n).T / 127.; kd = G(L['kind']).reshape(n, 4); c = G(L['col']).reshape(n, 4) / 255.; col = c[:, :3] ** 2 * M['cm']; uv = G(L['uv']).reshape(n, 2) / 32767. * M['uvm']; W = np.zeros((n, len(J))); jt = G(L['joint']).reshape(n, 4); wt = G(L['weight']).reshape(n, 4) / 255.; [np.add.at(W, (np.arange(n), to[jt[:, i]]), wt[:, i]) for i in range(4)]
        for q, im in maps.items():
            m = kd[:, 0] == q
            if im is not None and m.any(): h, w = im.shape[:2]; col[m] = im[np.clip(((1 - uv[m, 1]) * h).astype(int), 0, h - 1), np.clip((uv[m, 0] * w).astype(int), 0, w - 1)] ** 2.2
        geo.append((P, N, np.c_[col, c[:, 3]], np.c_[kd[:, 2], G(L['more']).reshape(n, 4)[:, 0] / 255.], W, G(L['index']).reshape(-1, 3).astype(np.uint16), L))
    P, W = geo[0][0], geo[0][4]; piv = (W[:, :, None] * P[:, None]).sum(0) / np.maximum(W.sum(0), 1e-6)[:, None]; n0 = 0; g.j['nodes'].append(dict(name='root', children=list(range(1, len(J) + 1)))); g.j['nodes'] += [dict(name=x, translation=[float(v) for v in piv[i]]) for i, x in enumerate(J)]; I = np.tile(np.eye(4, dtype=np.float32), (len(J) + 1, 1, 1)); I[1:, 3, :3] = -piv; g.j['skins'].append(dict(joints=list(range(len(J) + 1)), skeleton=0, inverseBindMatrices=g.acc(I.reshape(-1, 16), 'MAT4'))); g.j['scenes'][0]['nodes'].append(0)
    g.j['materials'].append(dict(name='person_far', pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.9)))
    for nm, (P, N, C, U, W, T, L) in zip(('far1', 'far2'), geo):
        ix = np.argsort(-W, 1)[:, :2]; w = np.take_along_axis(W, ix, 1); w /= w.sum(1, keepdims=True); j4 = np.c_[ix + 1, np.zeros_like(ix)].astype(np.uint8); w4 = np.c_[w, np.zeros_like(w)].astype(np.float32); j4[w4 == 0] = 0; at = dict(POSITION=g.acc(P.astype(np.float32), 'VEC3', 34962, mm=True), NORMAL=g.acc((N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)).astype(np.float32), 'VEC3', 34962), TEXCOORD_0=g.acc(U.astype(np.float32), 'VEC2', 34962), COLOR_0=g.acc(np.round(np.clip(C, 0, 1) * 65535).astype(np.uint16), 'VEC4', 34962, norm=True), JOINTS_0=g.acc(j4, 'VEC4', 34962), WEIGHTS_0=g.acc(w4, 'VEC4', 34962))
        g.j['meshes'].append(dict(name=nm, primitives=[dict(attributes=at, indices=g.acc(T.ravel(), 'SCALAR', 34963), material=0)])); g.j['nodes'].append(dict(name=nm, mesh=len(g.j['meshes']) - 1, skin=0)); g.j['scenes'][0]['nodes'].append(len(g.j['nodes']) - 1); far.append([len(T), len(P)])
    for c in M['clips']:
        F = c['frames']; dur = c.get('dur') or c.get('time') or F / 15.; m = np.cumsum(G(c['mat']).reshape(-1, F).astype(np.int64), 1).astype(np.int16) / 32767.; m = (m.reshape(len(B), 12, F) * np.array([4 if q % 4 == 3 else 1.01 for q in range(12)])[:, None]).transpose(2, 0, 1).reshape(F, len(B), 3, 4); loop = not c.get('once'); i = np.r_[np.arange(F), 0] if loop else np.arange(F); t = g.acc(np.linspace(0, dur, len(i)).astype(np.float32), 'SCALAR', mm=True); ch, sa = [], []
        for a, x in enumerate(J):
            A = m[i, B.index(x)]; R = Ro.from_matrix(A[:, :, :3]).as_quat(); s_ = np.sign((R[1:] * R[:-1]).sum(1)); R[1:] *= np.cumprod(np.where(s_ == 0, 1, s_))[:, None]; p = np.einsum('fij,j->fi', A[:, :, :3], piv[a]) + A[:, :, 3]
            for v, ty, pa in ((R, 'VEC4', 'rotation'), (p, 'VEC3', 'translation')): sa.append(dict(input=t, output=g.acc(v.astype(np.float32), ty), interpolation='LINEAR')); ch.append(dict(sampler=len(sa) - 1, target=dict(node=a + 1, path=pa)))
        g.j['animations'].append(dict(name=c['name'], channels=ch, samplers=sa))
    size = g.write(f'{out}/{name}_far.glb'); return name, dict(joints=len(J) + 1, far1=far[0], far2=far[1], bytes=size, dyes=M.get('dyes'), clips={c['name']: dict(frames=c['frames'], speed=c.get('speed', 0)) for c in M['clips']}), M
def table(M, out=None):
    """triangles, points, joints, shapes and bytes on the card of each level of a .bin"""
    return [[L['level'], L['index'][2] // 3, L['n'], len(M['bones']), L['K']] for L in M['lods']]
if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); names = sys.argv[3:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(src + '/*.bin') if p[-6:] != '_l.bin'); D = {}
    for n in names: k, d, M = one(f'{src}/{n}.bin', out); d['levels'] = table(M); D[k] = d; print(k, d['joints'], d['far1'], d['far2'], round(d['bytes'] / 1e3), 'KB', flush=True)
    f = out + '/far.json'; old = json.load(open(f)) if os.path.exists(f) and sys.argv[3:] else {}; old.update(D); json.dump(old, open(f, 'w'), separators=(',', ':'))
