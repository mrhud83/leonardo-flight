import sys; from view import *; import json, time
from scipy.ndimage import gaussian_filter
t0 = time.time(); z = np.load('/home/user/data/craft/pilot/hand_posed.npz', allow_pickle=True); P, Q = subdiv(z['P'], z['q'], 2); T = B.tri(Q); N = normals(P, T); tr = Tree(P, T)
H = .0006; ax = unit(EL - WR); lo = np.array([BAR[0] - .100, BAR[1] - .062, BAR[2] - .068]); hi = np.array([BAR[0] + .080, WR[1] + .062, WR[2] + .062]); n = np.ceil((hi - lo) / H).astype(int) + 1; print('grid', n, n.prod() / 1e6, 'M')
C = 4; nc = n // C + 2; g = np.stack(np.meshgrid(*[lo[i] + np.arange(nc[i]) * H * C for i in range(3)], indexing='ij'), -1).reshape(-1, 3); dc, _, _ = tr.signed(g, N, 1.); dc = dc.reshape(nc)      # coarse everywhere, fine near the skin
from scipy.ndimage import zoom, map_coordinates
G = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), 0).astype(np.float32); D = map_coordinates(dc, G / C, order=1, mode='nearest').astype(np.float32); near = np.abs(D) < .0065; X = (lo + np.stack([G[i][near] for i in range(3)], 1) * H); d, _, _ = tr.signed(X, N, 1.); D[near] = d; del G, X
print('field', round(time.time() - t0), 's', D.min(), D.max()); np.savez('/home/user/data/craft/pilot/hand_field.npz', D=D, lo=lo, H=H)
