"""What of the finished landmarks stands in a walker's way: every model is cut between knee and head height over the ground, the cut is drawn in squares of 15 cm, and what nobody can walk to from the street counts as inside. Writes data/florence/people/walls.pkl for crowd.py: {name: (shapely shape of walls and insides, box of the model)}.
python3 -I -B walls.py <out.pkl> [names]"""
import sys, os, json, subprocess, pickle, numpy as np, shapely; from shapely.geometry import box; from shapely.ops import unary_union; from scipy.ndimage import distance_transform_edt as edt, label, map_coordinates
ROOT = os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); LM = ROOT + '/data/florence/landmarks/'; S = .15; DOOR = 1.05
T = np.load('/home/user/data/geo/work/florence_terrain.npz'); T = {k: T[k] for k in T.files}; SKIP = ('ponte_', 'pescaia', 'costa_san', 'porticciuola', 'bridgehead')
def ground(X, Z):
    o = np.zeros(len(X)); todo = np.ones(len(X), bool)
    for n in ('core', 'ceceri', 'mid'):
        gx, gz, h, s = (T[f'{n}_{k}'] for k in 'xzhs'); m = todo & (X >= gx[0]) & (X <= gx[-1]) & (Z >= gz[0]) & (Z <= gz[-1]); o[m] = map_coordinates(h, [(Z[m] - gz[0]) / s, (X[m] - gx[0]) / s], order=1); todo &= ~m
    return o
def tris(name, e):
    t = f'/tmp/walls_{os.getpid()}'; subprocess.check_call(['node', ROOT + '/tools/florence/glb_dump.mjs', LM + e['files']['near'], t]); M = json.load(open(t + '.json')); b = open(t + '.bin', 'rb').read(); [os.remove(t + x) for x in ('.json', '.bin')]; return M, b
def one(name, e, show=False):
    M, b = tris(name, e); O = np.array(e['origin'], float); x0, z0 = np.array(e['box'][0])[[0, 2]] + O[[0, 2]] - 5; x1, z1 = np.array(e['box'][1])[[0, 2]] + O[[0, 2]] + 5; W, H = int((x1 - x0) / S) + 1, int((z1 - z0) / S) + 1; hit = np.zeros((H, W), bool); rng = np.random.default_rng(1)
    for m in M:
        P = np.frombuffer(b, np.float32, m['p'][1], m['p'][0]).astype(float).reshape(-1, 3) + O; I = np.frombuffer(b, np.uint32, m['i'][1], m['i'][0]); A = P[I.reshape(-1, 3)]; g = ground(A[:, :, 0].mean(1), A[:, :, 2].mean(1)); lo, hi = A[:, :, 1].min(1) - g, A[:, :, 1].max(1) - g; k = (hi > .5) & (lo < 1.75); A, g = A[k], g[k]; ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2; ln = np.maximum(np.linalg.norm(A[:, 1] - A[:, 0], axis=1), np.linalg.norm(A[:, 2] - A[:, 0], axis=1))
        n = np.minimum(np.ceil(ar * 160 + ln * 12).astype(int) + 2, 60000); c = np.cumsum(n)
        for a in range(0, len(A), 200000):
            q = np.repeat(np.arange(a, min(a + 200000, len(A))), n[a:a + 200000]); r = rng.random((len(q), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; X = A[q, 0] + (A[q, 1] - A[q, 0]) * r[:, :1] + (A[q, 2] - A[q, 0]) * r[:, 1:]; h = X[:, 1] - g[q]; X = X[(h > .5) & (h < 1.75)]; hit[((X[:, 2] - z0) / S).astype(int), ((X[:, 0] - x0) / S).astype(int)] = True
    d = edt(~hit) * S; L, _ = label(d > DOOR); edge = np.unique(np.r_[L[0], L[-1], L[:, 0], L[:, -1]]); out = np.isin(L, edge[edge > 0]); near = edt(~out) * S <= DOOR; solid = hit | ~near          # a disc as wide as a door rolls round the house; what it does not touch is inside
    r0 = []          # rows of squares to shapes
    for j in range(H):
        s = np.diff(np.r_[0, solid[j].astype(int), 0]); r0 += [(x0 + a * S, z0 + j * S, x0 + b * S, z0 + (j + 1) * S) for a, b in zip(np.where(s == 1)[0], np.where(s == -1)[0])]
    r0 = np.array(r0); G = shapely.union_all(shapely.box(*r0.T)).simplify(.12) if len(r0) else shapely.Polygon(); print(f'{name}: walls {hit.sum() * S * S:.0f} m2, with insides {solid.sum() * S * S:.0f} of {W * H * S * S:.0f} m2, {shapely.get_num_geometries(G)} shapes', flush=True); return G, (x0, z0, x1, z1), solid
if __name__ == '__main__':
    import warnings; warnings.filterwarnings('ignore'); M = json.load(open(LM + 'index.json')); o = {}; names = sys.argv[2:] or [k for k in M if not k.startswith(SKIP)]
    for k in names: G, b, s = one(k, M[k]); o[k] = (G, b)
    pickle.dump(o, open(sys.argv[1], 'wb'))
