import sys, json, numpy as np; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '../../people'))
from core import *; import body as B
from scipy.optimize import minimize
J = json.load(open('/home/user/data/craft/pilot/joints.json')); A = lambda k: np.array(J[k], float); EL, WR, BAR = A('elbow'), A('wrist'), A('bar'); RB = J['barRadius']
def unit(v): return v / np.linalg.norm(v)
def make(press=.0012, verbose=True):
    V = B.shape(dict(sex=1, age=45, muscle=.72, weight=.42, tall=1.76)); H, T, _ = B.skeleton(V); W = B.weights()[:, :]; ids = [B.BI[b] for b in B.ALL]
    s = 'R'; names = ['hand' + s] + [f'{f}{k}{s}' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for k in (1, 2, 3)]; col = [B.BI[n] for n in names]; far = B.BI['farm' + s]
    keep = (W[:, col].sum(1) + W[:, far] > .5); keep[13380:] = False; rest = V[keep]; w = W[keep][:, [far] + col]; w /= w.sum(1, keepdims=True); names = ['farm' + s] + names; lab = w.argmax(1)
    q = B.base()['Q'][B.base()['G']['body']] if 'body' in B.base()['G'] else B.base()['Q'][:13378]; mp = -np.ones(len(V), int); mp[keep] = np.arange(keep.sum()); q = q[(mp[q] >= 0).all(1)]; q = mp[q]
    # frame of the resting hand -> frame on the bar
    wr = H['hand' + s]; d = unit(H['middle1' + s] - wr); l = H['index1' + s] - H['pinky1' + s]; l = unit(l - d * (l @ d)); n = np.cross(d, l); F0 = np.stack([d, l, n])
    back = rest[lab == names.index('hand' + s)]; cen = (back - wr) @ n
    fdir = unit(WR - EL)
    def place(pitch, yaw, rollv=0.):
        D = np.array([np.sin(yaw) * -np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)]); Lx = np.array([-1., 0, 0]); Lx = unit(Lx - D * (Lx @ D)); N = np.cross(D, Lx); return np.stack([D, Lx, N]).T @ F0
    cyl = lambda P: np.hypot(P[:, 1] - BAR[1], P[:, 2] - BAR[2]) - RB
    # signs: palm must look down
    R0 = place(0, .1); assert np.linalg.det(R0) > 0
    up = R0 @ n
    if verbose: print('hand normal after placing', up.round(2), 'hand length', np.linalg.norm(T['middle3' + s] - wr).round(3), 'verts', keep.sum(), 'det', round(np.linalg.det(R0), 3))
    hv = np.isin(lab, [names.index('hand' + s)])
    return dict(V=rest, w=w, lab=lab, names=names, q=q, H=H, T=T, wr=wr, place=place, cyl=cyl, hv=hv, d=d, l=l, n=n, s=s, press=press)
if __name__ == '__main__':
    g = make(); print({k: round(float(np.linalg.norm(g['T'][k + 'R'] - g['H'][k + 'R'])), 4) for k in ('thumb1', 'thumb2', 'thumb3', 'index1', 'index2', 'index3', 'middle1')})
    print('wrist->mcp', np.linalg.norm(g['H']['middle1R'] - g['wr']).round(4)); P = (g['V'] - g['wr']); print('hand thickness along n', (P[g['hv']] @ g['n']).min().round(4), (P[g['hv']] @ g['n']).max().round(4)); print('thumb tip along n', ((g['T']['thumb3R'] - g['wr']) @ g['n']).round(4), 'fingers curl', ((g['T']['middle3R'] - g['wr']) @ g['n']).round(4)); print('dist wrist to bar axis', np.linalg.norm(WR - BAR).round(4), 'RB', RB)
