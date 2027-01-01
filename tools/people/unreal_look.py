"""Reads a glb of unreal.py back the way any program would (nodes, skin, shapes, curves, pictures) and draws it on the processor: a check that does not use our own data.
python3 unreal_look.py file.glb out.png clip:time:turn[:face] ..."""
import sys, json, os, numpy as np; from scipy.spatial.transform import Rotation as Ro; from PIL import Image; from core import look
CT = {5126: 'f4', 5123: 'u2', 5121: 'u1', 5125: 'u4'}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
class Read:
    def __init__(s, path): b = open(path, 'rb').read(); n = int.from_bytes(b[12:16], 'little'); s.j = json.loads(b[20:20 + n]); s.b = memoryview(b)[28 + n:]; s.dir = os.path.dirname(path); s.im = {}
    def a(s, i): d = s.j['accessors'][i]; v = s.j['bufferViews'][d['bufferView']]; x = np.frombuffer(s.b, CT[d['componentType']], d['count'] * NC[d['type']], v.get('byteOffset', 0) + d.get('byteOffset', 0)).reshape(d['count'], -1); return x / np.iinfo(x.dtype).max if d.get('normalized') else x
    def pic(s, t): u = s.j['images'][s.j['textures'][t['index']]['source']]['uri']; s.im.setdefault(u, None); s.im[u] = s.im[u] if s.im[u] is not None else np.asarray(Image.open(s.dir + '/' + u)).astype(np.float32) / 255; return s.im[u]
    def pose(s, clip, t):
        """joint matrices and shape weights at time t"""
        N = [dict(t=np.array(n.get('translation', [0, 0, 0]), float), r=np.array(n.get('rotation', [0, 0, 0, 1.]))) for n in s.j['nodes']]; w = {}
        for c in next((a for a in s.j.get('animations', []) if a['name'] == clip), dict(channels=[]))['channels']:
            sa = next(a for a in s.j['animations'] if a['name'] == clip)['samplers'][c['sampler']]; T = s.a(sa['input'])[:, 0]; V = s.a(sa['output']); V = V.reshape(len(T), -1); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); f = (t - T[i]) / (T[i + 1] - T[i]); v = V[i] * (1 - f) + V[i + 1] * f; n = c['target']['node']
            if c['target']['path'] == 'weights': w[n] = v
            elif c['target']['path'] == 'rotation': N[n]['r'] = v / np.linalg.norm(v)
            else: N[n]['t'] = v
        G = {}
        def go(i, P): M = np.eye(4); M[:3, :3] = Ro.from_quat(N[i]['r']).as_matrix(); M[:3, 3] = N[i]['t']; G[i] = P @ M; [go(c, G[i]) for c in s.j['nodes'][i].get('children', [])]
        for r in s.j['scenes'][0]['nodes']: go(r, np.eye(4))
        sk = s.j['skins'][0]; I = s.a(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); return np.stack([G[j] @ I[k] for k, j in enumerate(sk['joints'])]), w
    def draw(s, clip, t, only=None):
        J, w = s.pose(clip, t); out = []
        for ni, n in enumerate(s.j['nodes']):
            if 'mesh' not in n or only and n['name'] not in only: continue
            for p in s.j['meshes'][n['mesh']]['primitives']:
                at = p['attributes']; X = s.a(at['POSITION']).astype(float); N = s.a(at['NORMAL']).astype(float)
                for k, tg in zip(w.get(ni, []), p.get('targets', [])):
                    if abs(k) > 1e-4: X = X + k * s.a(tg['POSITION']); N = N + k * s.a(tg['NORMAL'])
                B = 0
                for q in '01':
                    if 'JOINTS_' + q in at: B = B + np.einsum('nk,nkij->nij', s.a(at['WEIGHTS_' + q]).astype(float), J[s.a(at['JOINTS_' + q])])
                X = np.einsum('nij,nj->ni', B[:, :3, :3], X) + B[:, :3, 3]; N = np.einsum('nij,nj->ni', B[:, :3, :3], N); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; m = s.j['materials'][p['material']]; pb = m['pbrMetallicRoughness']; c = s.a(at['COLOR_0'])[:, :3] * np.array(pb['baseColorFactor'][:3]); T = s.a(p['indices']).reshape(-1, 3).astype(int); uv = s.a(at['TEXCOORD_0'])
                if 'baseColorTexture' in pb and m['extras']['stuff'] != 'lash':
                    im = s.pic(pb['baseColorTexture']); h, W_ = im.shape[:2]; st = max(1, min(h, W_) // 512) if m['extras']['stuff'] not in ('head', 'hand', 'eye') else 1
                    if m['extras']['stuff'] in ('head', 'hand', 'eye', 'hair_cards'):          # draw finer than the mesh, or the picture would be seen only at its points
                        for _ in range(2 if m['extras']['stuff'] != 'hair_cards' else 1): n_ = len(X); E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, iv = np.unique(E, axis=0, return_inverse=True); iv = iv.ravel() + n_; k = len(T); X, N, c, uv = [np.concatenate([z, z[u].mean(1)]) for z in (X, N, c, uv)]; a, b, d = iv[:k], iv[k:2 * k], iv[2 * k:]; T = np.concatenate([np.stack(z, 1) for z in ((T[:, 0], a, d), (a, T[:, 1], b), (d, b, T[:, 2]), (a, b, d))])
                    q = im[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * W_).astype(int), 0, W_ - 1)]; l = np.where(q[:, :3] <= .04045, q[:, :3] / 12.92, ((q[:, :3] + .055) / 1.055) ** 2.4); l = l if m['extras']['stuff'][:3] not in ('fab',) else l * 0 + 1 / 1.6; c = c * l
                    if m.get('alphaMode') == 'MASK': T = T[q[:, 3][T].mean(1) > .3]
                if m['extras']['stuff'] == 'lash': continue
                out.append((X, T, c, N))
        return out
if __name__ == '__main__':
    r = Read(sys.argv[1]); ims = []
    for v in sys.argv[3:]:
        v = v.split(':'); q = r.draw(v[0], float(v[1])); y = float(v[2]); J, _ = r.pose(v[0], float(v[1])); nm = [r.j['nodes'][j]['name'] for j in r.j['skins'][0]['joints']]; i = nm.index('head'); hd = (J[i] @ np.linalg.inv(r.a(r.j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)[i]))[:3, 3]; yy = np.radians(y); cx = hd @ np.array([np.cos(yy), 0, -np.sin(yy)]); ims.append(look(q, yaw=y, size=(560, 760), ss=3, **(dict(box=(cx - .15, hd[1] - .12, cx + .15, hd[1] + .287)) if len(v) > 3 else {})))
    Image.fromarray(np.concatenate(ims, 1)).save(sys.argv[2])
