"""Smooth subdivision as a sparse matrix, so that it serves every body made from the base mesh."""
import numpy as np, scipy.sparse as sp
def subdivide(Q, QT, UV, n):
    """Catmull-Clark once. Q quads (last = -1 for triangles), QT texture corners. Returns S (new points from old), Q2, QT2, UV2"""
    e = {}; fp = []; ef = {}
    for q in Q:
        c = [i for i in q if i >= 0]; fp.append(c)
        for k in range(len(c)): a, b = c[k], c[(k + 1) % len(c)]; key = (min(a, b), max(a, b)); e.setdefault(key, len(e)); ef.setdefault(key, []).append(len(fp) - 1)
    nf, ne = len(fp), len(e); R, C, D = [], [], []; add = lambda r, c, d: (R.append(r), C.append(c), D.append(d)); vf = [[] for _ in range(n)]; ve = [[] for _ in range(n)]
    for i, c in enumerate(fp):
        for v in c: add(n + ne + i, v, 1 / len(c)); vf[v].append(i)
    for (a, b), k in e.items():
        ve[a].append((a, b)); ve[b].append((a, b)); f = ef[(a, b)]
        if len(f) == 2:
            add(n + k, a, .25); add(n + k, b, .25)
            for i in f:
                for v in fp[i]: add(n + k, v, .25 / len(fp[i]))
        else: add(n + k, a, .5); add(n + k, b, .5)
    for v in range(n):
        if not ve[v]: add(v, v, 1.); continue
        bd = [k for k in ve[v] if len(ef[k]) == 1]
        if bd: add(v, v, .75); [add(v, a if b == v else b, .125) for a, b in bd[:2]]; continue
        m = len(ve[v]); add(v, v, (m - 3) / m + 1 / m)
        for a, b in ve[v]: add(v, a if b == v else b, 1 / m / m)
        for i in vf[v]:
            for w in fp[i]: add(v, w, 1 / m / len(vf[v]) / len(fp[i]))
    S = sp.csr_matrix((D, (R, C)), (n + ne + nf, n)); Q2, T2, U2, ek, uk = [], [], [list(u) for u in UV], {}, {}
    for i, (q, t) in enumerate(zip(Q, QT)):
        c = fp[i]; t = [x for x in t if x >= 0]; m = len(c); fu = len(U2); U2.append(list(np.mean([UV[x] for x in t], 0))); em = []
        for k in range(m):
            a, b = t[k], t[(k + 1) % m]; key = (min(a, b), max(a, b))
            if key not in uk: uk[key] = len(U2); U2.append(list((UV[a] + UV[b]) / 2))
            em.append(uk[key])
        for k in range(m): Q2.append([c[k], n + e[(min(c[k], c[(k + 1) % m]), max(c[k], c[(k + 1) % m]))], n + ne + i, n + e[(min(c[k], c[k - 1]), max(c[k], c[k - 1]))]]); T2.append([t[k], em[k], fu, em[k - 1]])
    return S, np.array(Q2), np.array(T2), np.array(U2)
def part(Q, QT, UV, keep):
    """own points for one piece: returns src (point of the big mesh for each vertex), uv, triangles"""
    q, t = Q[keep], QT[keep]; c = np.stack([q.ravel(), t.ravel()], 1); ok = c[:, 0] >= 0; u, inv = np.unique(c[ok], axis=0, return_inverse=True); ix = np.full(len(c), -1); ix[ok] = inv; ix = ix.reshape(-1, 4); T = np.concatenate([ix[:, [0, 1, 2]], ix[ix[:, 3] >= 0][:, [0, 2, 3]]]); return u[:, 0], UV[u[:, 1]], T
