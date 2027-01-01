"""The two pictures of a person, 1024 each, for clothes solved with their weight (heavy.py). <name>_c.webp: red and green = what the light mesh leaves out of the folds and seams (mean of several moments, so only what stays), blue = age: 0 deep and protected, .5 as dyed, 1 faded. <name>_d.webp: soil, patches and the shade of seams, colour (sRGB) and cover."""
import numpy as np; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
from fine import Fine, pack, uvmap, normals, noise, cKDTree, sm
import lived, colour
def moment(s, run, f):
    from pack import posed; q = posed(s, run, [f]); return np.concatenate([a[0] for a, _ in q]), np.concatenate([b[0] for _, b in q])
def atlas(s, parts, at0, moments, T0, name, S=1024):
    X0, N0 = moments[0]; ch = []; uv2 = np.full((len(X0), 2), 8.5 / S); uv2[:, 1] = 1 - 8.5 / S
    for k, q in enumerate(parts):
        f = q.g if isinstance(getattr(q, 'g', None), Fine) else None
        if f is None or q.mat != 4: continue
        over = getattr(q, 'ref', None) is None; d = 3.7 if over else 0.; pid = np.array(q.pidv if over else np.r_[f.pid, np.zeros(q.n - len(f.uv), int) - 1]); m = pid < 0
        if m.any(): i = np.where(~m)[0]; r = q.ref; first = {}; [first.setdefault(int(r[j]), j) for j in i]; pid[m] = [pid[first.get(int(r[j]), i[0])] for j in np.where(m)[0]]
        for c in np.unique(pid[pid < 90]): j = np.where(pid == c)[0]; u = q.uv[j]; ch.append(dict(k=k, f=f, pid=c, j=j + at0[k], uv=u, d=d, lo=u.min(0), hi=u.max(0), low=float(X0[j + at0[k], 1].min())))
    px, pos = pack([c['hi'] - c['lo'] for c in ch], S, 3); own = np.full(len(X0), -1)
    for i, (c, (x, y)) in enumerate(zip(ch, pos)): q = (c['uv'] - c['lo']) * px; uv2[c['j'], 0] = (x + q[:, 0]) / S; uv2[c['j'], 1] = 1 - (y + (c['hi'] - c['lo'])[1] * px - q[:, 1]) / S; own[c['j']] = i
    # the light mesh in the picture
    fold = np.zeros(len(X0), bool)
    for k, q in enumerate(parts):
        if getattr(q, 'inn', None) is not None and getattr(q, 'ref', None) is not None: fold[at0[k]:at0[k] + q.n] = q.inn > 0
    To = T0[(own[T0] >= 0).all(1) & (own[T0] == own[T0][:, :1]).all(1)]; To = To[~fold[To].any(1)]; tl, bl = uvmap(To, np.c_[uv2[:, 0] * S, (1 - uv2[:, 1]) * S], S, S); ml = tl >= 0; gi = np.zeros((S, S, 3), np.int32); gb = np.zeros((S, S, 3), np.float32); mh = np.zeros((S, S), bool); F = np.zeros((S, S, 2), np.float32); UV = np.zeros((S, S, 2), np.float32); AG = np.full((S, S), .5, np.float32); SO = np.zeros((S, S, 4), np.float32); MH = np.zeros((S, S), np.float32); LIN = np.zeros((S, S), bool); PX = np.zeros((S, S, 3), np.float32); cache = {}
    def near(f):
        if id(f) in cache: return cache[id(f)]
        g = f.two[0]; bo = np.isin(g.pt, np.unique([i for e in g.border for i in e])); se = np.isin(g.pt, np.unique([g.pt[a] for a, _ in g.sewn])) & ~bo; r = np.full((len(g.uv), 2), .5)
        for c in np.unique(g.pid):
            m = np.where(g.pid == c)[0]
            for k_, z in enumerate((se, bo)):
                if z[m].any(): r[m, k_] = cKDTree(g.uv[m[z[m]]]).query(g.uv[m])[0]
        from person import adjacency, sp; x = f.two[1].astype(float); N = normals(x, g.TP); A = adjacency(g.n, g.TP); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; cv = 0
        for it in (4, 12, 30):
            y = x
            for _ in range(it): y = D @ y
            cv = cv + np.clip(((x - y) * N).sum(1) / (.0006 * it ** .8), -1, 1) / 3
        cache[id(f)] = (g, x, N, r, cv); return cache[id(f)]
    for c, (x, y) in zip(ch, pos):
        g, xx, N, r, cv = near(c['f']); tt = g.T[g.pid[g.T[:, 0]] == c['pid']]; q = (g.uv + c['d'] - c['lo']) * px; h, w = (c['hi'] - c['lo'])[1] * px, (c['hi'] - c['lo'])[0] * px; x0, y0, x1, y1 = max(x - 3, 0), max(y - 3, 0), min(int(x + w) + 4, S), min(int(y + h) + 4, S); ta, ba = uvmap(tt, np.c_[x + q[:, 0] - x0, y + h - q[:, 1] - y0], x1 - x0, y1 - y0); m = ta >= 0; i = tt[ta[m]]; bb = np.c_[1 - ba[m].sum(1), ba[m]]; sl = (slice(y0, y1), slice(x0, x1)); mix = lambda a: (a[i] * (bb if a.ndim == 1 else bb[:, :, None])).sum(1); P = lambda a: (a[g.pt[i]] * (bb if a.ndim == 1 else bb[:, :, None])).sum(1)
        over = c['d'] > 0; nm = g.panels[c['pid']].name; arm = nm[0] == 's' and nm[-1] in 'LR'; gar = next((w_ for w_ in s.garments if w_['g'] is g.base), {}); bp = gar.get('belt'); yb = None if bp is None or not bp.any() else float(s.run0['X'][0][s.base_at(g.base):][:g.base.n][bp][:, 1].mean()); u, X, NN, cc, dd = mix(g.uv), P(xx), P(N), P(cv), mix(r); cuff = (c['hi'][1] - c['d'] - u[:, 1]) if arm else np.full(len(u), -1.); work = lived.look(s.who)['work']
        # which triangle of the full mesh: its own points in the whole mesh (the part's points start with those of the pattern)
        def put(A, v): z = A[sl]; z[m] = v
        if not over: put(gi, i + at0[c['k']]); put(gb, bb); mh[sl] |= m
        put(F, dd); put(UV, u); v = colour.vat(s, u, c['pid'], X, NN, cc, dd[:, 1], dd[:, 0], cuff, yb, s.seed, work, c['k']); put(AG, v[:, 0]); so, al = lived.soil(s, u, c['pid'], X, NN, None, None, cuff, over, yb, parts[c['k']].fab, px, s.seed + 31 * c['pid'] + 7 * c['k']); f_, mh_, pa, pc = lived.mends(s, c, u, px, s.seed + 91 * c['pid'] + 13 * c['k']); pa = pa * (1 - al[:, None]); a2 = al[:, None] + pa; so = (so * al[:, None] + pc * pa) / np.maximum(a2, 1e-4)
        # shade of seams, stitches and the turned hem
        st = .55 * np.exp(-(dd[:, 0] / .0028) ** 2) + .30 * np.exp(-((dd[:, 1] - .012) / .0022) ** 2); k_ = (st * (1 - a2[:, 0]))[:, None]; a3 = a2 + k_; so = (so * a2 + np.array([.03, .024, .018]) * k_) / np.maximum(a3, 1e-4); put(SO, np.c_[so, a3]); put(MH, mh_); put(LIN, parts[c['k']].fab in (2, 3))
    lived.spots(s, SO, ch, pos, px, S); have = ml & mh; acc = np.zeros((S, S, 2), np.float32); cnt = 0; t = To[tl[have]]; B = np.c_[1 - bl[have].sum(1), bl[have]][:, :, None]; I, Bf = gi[have], gb[have][:, :, None]; a1, a2 = uv2[t[:, 1]] - uv2[t[:, 0]], uv2[t[:, 2]] - uv2[t[:, 0]]; D = np.sign(a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0])[:, None]; nz = lambda a: a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)
    for X, N in moments:
        Nl = nz((N[t] * B).sum(1)); d1, d2 = X[t[:, 1]] - X[t[:, 0]], X[t[:, 2]] - X[t[:, 0]]; U = (d1 * a2[:, 1:] - d2 * a1[:, 1:]) * D; U = nz(U - Nl * (U * Nl).sum(1, keepdims=True)); V = (d2 * a1[:, :1] - d1 * a2[:, :1]) * D; W = np.cross(Nl, U); W *= np.where((W * V).sum(1, keepdims=True) < 0, -1, 1); n = nz((N[I] * Bf).sum(1)); z = np.maximum((n * Nl).sum(1), .35); acc[have] += np.c_[(n * U).sum(1) / z, (n * W).sum(1) / z]; cnt += 1
    e = np.clip(acc / cnt, -1.2, 1.2); ds, dh = F[..., 0], F[..., 1]; u = UV[have]; P3 = np.c_[u, np.full(len(u), s.seed * .37)]; H = np.zeros((S, S), np.float32); r1 = np.abs(noise(P3, 30, 2, seed=5)); H[have] = -.0011 * np.exp(-(ds[have] / .0024) ** 2) + .0011 * sm(.0160, .0115, dh[have]) - .0009 * np.exp(-(r1 / .09) ** 2) * np.clip(1.6 * noise(P3, 5, 2, seed=7), 0, 1) * (.35 + .65 * LIN[have]) + MH[have]; any_ = mh; ix = edt(~any_, return_distances=False, return_indices=True); rim = edt(~any_) < 10; H = gf(H[ix[0], ix[1]], .6); e[..., 0] -= (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * px / 2; e[..., 1] -= -(np.roll(H, -1, 0) - np.roll(H, 1, 0)) * px / 2; e[~any_] = 0
    # the picture also fills the gap round each piece
    l = np.sqrt((e ** 2).sum(-1) + 1); im = np.dstack([e[..., 0] / l * .5 + .5, e[..., 1] / l * .5 + .5, AG]); im = np.where(rim[..., None], im[ix[0], ix[1]], .5); im[:14, :14] = .5; SO = SO[ix[0], ix[1]] * rim[..., None]; SO[:14, :14] = 0
    from PIL import Image; from core import OUT; import os
    def save(a, f, q, **k): Image.fromarray(a).save(OUT + f + '.part.webp', quality=q, method=6, **k); os.replace(OUT + f + '.part.webp', OUT + f + '.webp')
    i8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); so = np.dstack([i8(np.clip(SO[..., :3], 0, 1) ** (1 / 2.2)), i8(np.clip(SO[..., 3], 0, 1))]); save(i8(im), name + '_c', 88); save(so, name + '_d', 80, alpha_quality=80); save(np.asarray(Image.fromarray(i8(im)).resize((256, 256), Image.BOX)), name + '_c_l', 82); save(np.asarray(Image.fromarray(so).resize((256, 256), Image.BOX)), name + '_d_l', 78, alpha_quality=70); return uv2, im, px
