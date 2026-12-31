import sys, numpy as np; from grip import *; from PIL import Image
def subdiv(P, Q, n=2):                       # Catmull-Clark on quads (triangles kept as quads with a doubled corner are split first)
    for _ in range(n):
        F = Q; fc = np.stack([P[f[f >= 0]].mean(0) for f in F]) if (F < 0).any() else P[F].mean(1); k = (F >= 0).sum(1); E = []; Fi = []
        for a in range(4):
            i = F[:, a]; jn = np.where(a + 1 < k, F[np.arange(len(F)), np.minimum(a + 1, 3)], F[:, 0]); ok = i >= 0; E.append(np.stack([i, jn], 1)[ok]); Fi.append(np.where(ok)[0])
        E = np.concatenate(E); Fi = np.concatenate(Fi); ES = np.sort(E, 1); u, inv, cnt = np.unique(ES, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); mid = (P[u[:, 0]] + P[u[:, 1]]) / 2; fs = np.zeros((len(u), 3)); np.add.at(fs, inv, fc[Fi]); bd = cnt < 2; ep = np.where(bd[:, None], mid, (P[u[:, 0]] + P[u[:, 1]] + fs) / 4)
        nv = len(P); val = np.zeros(nv); np.add.at(val, u.ravel(), 1); R = np.zeros((nv, 3)); np.add.at(R, u[:, 0], mid); np.add.at(R, u[:, 1], mid); R /= np.maximum(val, 1)[:, None]; Fs = np.zeros((nv, 3)); fn = np.zeros(nv); np.add.at(Fs, E[:, 0], fc[Fi]); np.add.at(fn, E[:, 0], 1); Fs /= np.maximum(fn, 1)[:, None]; nP = (Fs + 2 * R + (val - 3)[:, None] * P) / np.maximum(val, 1)[:, None]
        bv = np.zeros(nv, bool); bv[u[bd].ravel()] = True; bs = np.zeros((nv, 3)); np.add.at(bs, u[bd][:, 0], mid[bd]); np.add.at(bs, u[bd][:, 1], mid[bd]); nP[bv] = P[bv] * .5 + bs[bv] * .25; m = len(E); prev = np.zeros(m, int); key = {(int(f), int(a)): i for i, (f, a) in enumerate(zip(Fi, E[:, 1]))}; prev = np.array([key[(int(f), int(a))] for f, a in zip(Fi, E[:, 0])])
        Q = np.stack([E[:, 0], nv + inv, nv + len(u) + Fi, nv + inv[prev]], 1); P = np.concatenate([nP, ep, fc])
    return P, Q
def shot(P, Q, e, at, fov=34, W=560, HH=460, sun=(-.55, .75, -.3), extra=True):
    Tt = B.tri(Q); N = normals(P, Tt); tr = Tree(P, Tt); e = np.array(e, float); at = np.array(at, float); F = unit(at - e); up = np.array([0, 1., 0]) if abs(F[1]) < .95 else np.array([0, 0, -1.]); R = unit(np.cross(F, up)); U = np.cross(R, F); f = .5 / np.tan(np.radians(fov / 2)); jj, ii = np.mgrid[0:HH, 0:W]
    D = F * f + R * ((ii.ravel()[:, None] - W / 2) / W) + U * ((HH / 2 - jj.ravel()[:, None]) / W); D /= np.linalg.norm(D, axis=1, keepdims=True); t = np.full(len(D), .02); hit = np.zeros(len(D), int); live = np.arange(len(D))
    for k in range(70):
        X = e + D[live] * t[live][:, None]; _, _, dm = tr.near(X, 2.); dc = np.where(abs(X[:, 0] - BAR[0]) < .16, np.hypot(X[:, 1] - BAR[1], X[:, 2] - BAR[2]) - RB, 1.); dd = np.minimum(dm, dc); h = dd < .0003; hit[live[h]] = np.where(dm[h] <= dc[h], 1, 2); t[live] += dd * np.where(h, 0, .95); live = live[~h & (t[live] < 1.2)]
        if not len(live): break
    C = np.tile([.30, .33, .36], (len(D), 1)); X = e + D * t[:, None]; s = unit(np.array(sun)); i = np.where(hit == 1)[0]; tt, uv, _ = tr.near(X[i], 1.); b = np.c_[1 - uv.sum(1), uv][:, :, None]; n1 = (N[Tt[tt]] * b).sum(1); n1 /= np.linalg.norm(n1, axis=1, keepdims=True); i2 = np.where(hit == 2)[0]; n2 = np.stack([0 * i2, X[i2, 1] - BAR[1], X[i2, 2] - BAR[2]], 1) / RB
    for ix, nn, base in ((i, n1, (.80, .60, .40)), (i2, n2, (.42, .33, .22))): sh = ~tr.ray(X[ix] + nn * .0015, np.tile(s, (len(ix), 1)), .3); C[ix] = np.array(base) * (.30 + .2 * nn[:, 1:2] + .75 * np.maximum(nn @ s, 0)[:, None] * sh[:, None])
    return Image.fromarray((np.clip(C, 0, 1) ** (1 / 1.6) * 255).astype('u1').reshape(HH, W, 3))
def sheet(P, Q, out):
    b = BAR + [0, .01, 0]; hc = A('headCentre'); V = [shot(P, Q, (0, hc[1], hc[2]), b), shot(P, Q, b + [-.22, .30, .12], b), shot(P, Q, b + [-.05, .03, -.42], b), shot(P, Q, b + [-.30, -.16, .22], b)]; S = Image.new('RGB', (1120, 920)); [S.paste(v, ((k % 2) * 560, (k // 2) * 460)) for k, v in enumerate(V)]; S.save(out)
if __name__ == '__main__': z = np.load(sys.argv[1]); P, Q = subdiv(z['P'], z['q'], 2); sheet(P, Q, sys.argv[2]); print(P.shape)
