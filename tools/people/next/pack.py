"""Person + movements -> data/florence/people/<name>.bin (gzip): one mesh in three weights, bone turns per frame, and correction shapes (what the bones alone get wrong, mostly cloth) as a few shapes per movement."""
import gzip, json, subprocess, os, numpy as np
from person import *
def posed(s, run, frames=None):
    """points and normals of every part in every frame"""
    F_ = range(run['frames']) if frames is None else frames; out = []; k = 0; at = {}
    for w in s.garments: at[id(w['g'])] = k; k += w['g'].n
    R = run['M']; GN = run.setdefault('gn', {})
    def solved(g, f):
        b = getattr(g, 'base', g); a = at[id(b)]; X = run['X'][f][a:a + b.n]; key = (id(g), int(f)); X = X if g is b else g.up(X)
        if key not in GN: GN[key] = normals(X, g.TP)
        return X, GN[key]
    for p_ in s.parts:
        P = np.zeros((len(F_), p_.n, 3), np.float32); N = np.zeros_like(P)
        for i, f in enumerate(F_):
            if callable(p_.sim): P[i], N[i] = p_.sim(s, run, f, solved)
            elif p_.sim is not None: X, n = solved(p_.g, f); P[i] = X[p_.ref]; N[i] = n[p_.ref]
            else: B = np.einsum('nb,bij->nij', p_.W, R[f]); P[i] = np.einsum('nij,nj->ni', B[:, :, :3], p_.bind) + B[:, :, 3]; n = np.einsum('nij,nj->ni', B[:, :, :3], p_.N if p_.N is not None else normals(p_.bind, p_.T)); N[i] = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
            if getattr(p_, 'inn', None) is not None: P[i] -= N[i] * p_.inn[:, None]
        out.append((P, N))
    return out
def attach(s, run):
    """weights of the simulated clothes, from the body in the first frame"""
    k = 0; B0 = skin(s.VB, WB, run['M'][0]); s.run0 = run
    for w in s.garments:
        g = w['g']; X = run['X'][0][k:k + g.n]; k += g.n
        if not w['draw']: continue
        pid = np.zeros(g.n, int); pid[g.pt] = g.pid; W = np.zeros((g.n, len(ALL))); A = adjacency(g.n, g.TP); VB = s.VB; s.VB = B0
        for q, pa in enumerate(g.panels):
            m = pid == q; nm = pa.name; bones = w['bones'].get(nm[0]) if isinstance(w['bones'], dict) else w['bones']; bones = bones or ([b + nm[-1] for b in ('uarm', 'farm')] + ['clav' + nm[-1], 'spine3'] if nm[0] == 's' and nm[-1] in 'LR' else ['pelvis', 'spine1', 'spine2', 'spine3', 'clavL', 'clavR', 'neck', 'thighL', 'thighR', 'calfL', 'calfR']); W[m] = s.wnear(X[m], bones)
        s.VB = VB; D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; y = X[:, 1] < s.sk.H['thighL'][1]
        for _ in range(10): W = .5 * W + .5 * (D @ W)
        for _ in range(40): W[y] = (.4 * W + .6 * (D @ W))[y]
        s.finish(g, w['name'], w['fab'], w['tint'], w['col'], W, X, 'cloth', w['trans'], sim=True); g0, g = g, getattr(g, 'fine', g); W = W if g is g0 else (W[g.ci] * g.cb[:, :, None]).sum(1)
        for o in getattr(s, 'over', []):
            if o['g'] is not g0: continue
            F_ = o['inside'](g.uv, g.pid); TT, (r1, r2, mx) = cutindex(g.T, F_); mix_ = lambda a: a[r1] * (1 - mx) + a[r2] * mx; fv = mix_(F_[:, None])[:, 0]; p_ = Part(o['name'], np.array(TT), mix_(g.uv) + 3.7, MAT['cloth'], fab=FAB[o['fab']], tint=o['tint'], col=o['col'], W=mix_(W[g.pt]), trans=o['trans']); p_.hem = np.clip(fv / .03, .25, 1); p_.g = g; p_.pidv = g.pid[r1]; p_.inn = np.full(len(r1), -o['off']); q1, q2 = g.pt[r1], g.pt[r2]
            def sim(s_, run_, f, solved, q1=q1, q2=q2, mx=mx, g=g): X_, n_ = solved(g, f); N_ = n_[q1] * (1 - mx) + n_[q2] * mx; return X_[q1] * (1 - mx) + X_[q2] * mx, N_ / (np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9)
            p_.sim = sim; s.parts.append(p_); under = [x for x in s.parts if x.g is g and x is not p_ and getattr(x, 'ref', None) is not None][0]; nT = under.T; low = (nT < len(g.uv)).all(1); hid = np.zeros(len(nT), bool); hid[low] = (F_[nT[low]] > .014).all(1); under.T = nT[~hid]      # nothing under it can come through
def unseam(s):
    """round things: the pattern must not run backwards across the last strip"""
    for p_ in s.parts:
        if p_.bind is None or p_.mat not in (MAT['cloth'], MAT['leather'], MAT['straw']) or getattr(p_, 'ref', None) is not None or p_.name in ('hose', 'shift', 'cap', 'wimple', 'doublet'): continue
        u = p_.uv[:, 0]; per = (u.max() - u.min()); f = u[p_.T]; bad = (f.max(1) - f.min(1)) > per * .6
        if not bad.any(): continue
        d = np.median(np.diff(np.unique(np.round(u, 6)))); lo = f < u.min() + per * .4; idx = np.unique(p_.T[bad][lo[bad]]); mp = np.full(p_.n, -1); mp[idx] = np.arange(len(idx)) + p_.n; T = p_.T.copy(); sub = T[bad]; l = lo[bad]; sub[l] = mp[sub[l]]; T[bad] = sub; p_.T = T
        for a in ('uv', 'col', 'dirt', 'seam', 'hem', 'W', 'bind', 'N'): setattr(p_, a, np.concatenate([getattr(p_, a), getattr(p_, a)[idx]]))
        p_.uv[p_.n:, 0] += per + d; p_.n = len(p_.uv)
def cull(s, runs):
    unseam(s)
    """body and hose that lie under cloth in every movement are left out, so that they can never come through"""
    low = [p_ for p_ in s.parts if p_.name in ('skin', 'hose', 'head', 'hand', 'shift', 'shirt') or (p_.name == 'gown' and any(getattr(w_['g'], 'over_', False) for w_ in s.garments))]; cov = {id(p_): np.zeros(p_.n) for p_ in low}; tot = 0
    for r in runs:
        fr = np.unique(np.linspace(0, r['frames'] - 1, 6).astype(int)); po = posed(s, r, fr)
        for i in range(len(fr)):
            tot += 1
            for p_, (P, N) in zip(s.parts, po):
                if id(p_) not in cov: continue
                up = [(q, a) for q, (a, _) in zip(s.parts, po) if (q.g is not None or q.name[:4] == 'shoe' or (q.name in ('cap', 'wimple', 'shift', 'doublet', 'hat') and p_.name in ('head', 'skin')) or (q.name == 'hose' and p_.name == 'skin')) and q is not p_] if True else 0
                k = np.cumsum([0] + [q.n for q, _ in up]); Tr = Tree(np.concatenate([a[i] for _, a in up]), np.concatenate([q.T + o for (q, _), o in zip(up, k)])); far = .05 if p_.name != 'hose' else .02; far = .035 if p_.name == 'head' else far; deep = .030 if p_.name in ('skin', 'hose', 'shirt') else .012; hit = Tr.ray(P[i] - N[i] * deep, N[i], far + deep)
                if p_.name in ('skin', 'hose'): loose = np.asarray(p_.W)[:, [BI[b] for b in ('pelvis', 'spine1', 'spine2', 'spine3')]].sum(1) > .6; hit = np.where(loose, np.maximum(hit, Tr.ray(P[i] - N[i] * deep, N[i], .16 + deep)), hit)          # a wide gown stands off the hips
                cov[id(p_)] += hit          # looked at from a little inside, so that what pokes through still counts as covered
    for p_ in low:
        part_ = np.clip(cov[id(p_)] / tot, 0, 1); lim = np.full(p_.n, dict(skin=.80, hose=.88, shirt=.60, shift=.85, gown=.80).get(p_.name, .999))
        if p_.name == 'skin': lim[np.asarray(p_.W)[:, [BI[b] for b in ('pelvis', 'spine1', 'spine2', 'thighL', 'thighR')]].sum(1) > .6] = .25          # always dressed there: an open moment is cloth that sank in
        cov[id(p_)] = cov[id(p_)] >= tot * lim; m = ~cov[id(p_)]; A = adjacency(p_.n, p_.T)
        for _ in range(4 if p_.name == 'shirt' else 6 if p_.name == 'shift' else 2): m = m | (A @ m > 0)
        if p_.name in ('head', 'hand') and m.mean() > .97: continue
        keep = m[p_.T].any(1)
        if p_.g is not None:
            if p_.name == 'shirt' and hasattr(p_.g, 'off') and getattr(p_, 'ref', None) is not None: o = np.zeros(p_.g.n); np.maximum.at(o, np.asarray(p_.ref), part_); p_.g.off[:, 0] -= .0055 * np.clip(o * 1.3 - .3, 0, 1)          # where a sleeve or a gown lies over it, it is pressed flat
            p_.T = p_.T[keep]; p_.dead = not len(p_.T); continue
        u, inv = np.unique(p_.T[keep], return_inverse=True)
        if not len(u): p_.dead = True; continue
        edge = cov[id(p_)] [u]; p_.T = inv.reshape(-1, 3)
        for a in ('uv', 'col', 'dirt', 'seam', 'hem', 'W', 'bind', 'N', 'src', 'trans_v'):
            if getattr(p_, a, None) is not None: setattr(p_, a, getattr(p_, a)[u])
        p_.bind = p_.bind - p_.N * (.004 * edge if p_.name != 'shift' else .0034 * part_[u])[:, None]; p_.n = len(u)
    s.parts = [p_ for p_ in s.parts if not getattr(p_, 'dead', False)]
def shade(s, run, rays=64):
    """how open each point is. The ground does not count as a cover: its light is already in the engine's sky map (counted twice it made clothes black)"""
    fr = np.linspace(0, run['frames'] - 1, 5).astype(int)[:4]; po = posed(s, run, fr); k = np.cumsum([0] + [p_.n for p_ in s.parts]); ao = np.zeros(k[-1]); T = np.concatenate([p_.T + o for p_, o in zip(s.parts, k)])
    for i in range(len(fr)):
        P = np.concatenate([a[i] for a, _ in po]); N = np.concatenate([n[i] for _, n in po]); Tr = Tree(P, T); ao += Tr.sky(P + N * .002, N, rays, 1.0)
    return ao / len(fr)
SMILE = .1          # the targets are in decimetres
def quant(a, bits): m = np.abs(a).max() + 1e-12; q = 2 ** (bits - 1) - 1; return np.round(a / m * q).astype({8: np.int8, 16: np.int16}[bits]), float(m)
def build(s, runs, name, lods=((19500, .004, 5500, 10), (5000, .012, 1000, 7), (1250, .06, 250, 1), (500, .1, 80, 1), (200, .3, 40, 1)), light=(0, 4, 1, 1, 1), extra=None):
    """runs: [(clip name, run)]. All movements of a person share one middle shape and one set of corrections, so that any movement can flow into any other"""
    assert not getattr(s, 'refused', None), (name, 'a sleeve is off its arm', s.refused)
    K = max(l[3] for l in lods); k = np.cumsum([0] + [p_.n for p_ in s.parts]); n = int(k[-1]); T = np.concatenate([p_.T + o for p_, o in zip(s.parts, k)]); cat = lambda f: np.concatenate([f(p_) for p_ in s.parts]); W = cat(lambda p_: p_.W) @ FOLD; ix = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, ix, 1); w /= w.sum(1, keepdims=True); wq = np.round(w * 255); wq[:, 0] += 255 - wq.sum(1); w = wq / 255; hairT = np.isin(cat(lambda p_: np.full(p_.n, p_.mat)), (MAT['hair'], MAT['lash']))
    order = np.argsort(hairT[T[:, 0]], kind='stable'); T = T[order]; ntO = int((~hairT[T[:, 0]]).sum()); F_ = sum(r['frames'] for _, r in runs); D = np.empty((F_, n, 6), np.float32); at_ = 0; clips = []
    for cn, r in runs:
        r.pop('gn', None); Mr = r['M'][:, [BI[b] for b in RUN]]; X0 = None
        for f in range(r['frames']):
            q = posed(s, r, [f]); X = np.concatenate([a[0] for a, _ in q]); N = np.concatenate([b[0] for _, b in q]); r['gn'].clear(); B = np.einsum('nk,nkij->nij', w, Mr[f][ix]); iA = np.linalg.inv(B[:, :, :3] + np.eye(3) * 1e-6); D[at_ + f, :, :3] = np.einsum('nij,nj->ni', iA, X - B[:, :, 3]); q = np.einsum('nij,nj->ni', iA, N); assert np.isfinite(X).all() and np.isfinite(B).all(), (name, cn, f, 'not a number'); D[at_ + f, :, 3:] = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
            if X0 is None: X0, N0 = X, N
        clips.append(dict(name=cn, run=r, frames=r['frames'], at=at_, X0=X0, N0=N0, M=Mr)); at_ += r['frames']
    fw = np.concatenate([np.full(c['frames'], (.45 if c['name'] in ('run', 'stumble') else .75 if c['run'].get('once') else 1.7 if c['name'] == 'walk' else 1.) / np.sqrt(c['frames'] / 60)) for c in clips]).astype(np.float32); mean = (D * (fw ** 2)[:, None, None]).sum(0) / (fw ** 2).sum(); D -= mean; D[:, :, 3:] *= .03; D = D.reshape(F_, -1); D *= fw[:, None]; G = np.zeros((F_, F_))
    for i in range(0, D.shape[1], 200000): G += D[:, i:i + 200000].astype(np.float64) @ D[:, i:i + 200000].T.astype(np.float64)
    # with a smile: the least of the shapes makes room for it in the fifth place
    e, U = np.linalg.eigh(G); big = np.argsort(-e)[:K]; big = np.r_[big[:4], big[-1:], big[4:-1]] if any(c['name'] == 'laugh' for c in clips) else big; U = U[:, big].astype(np.float32); c_ = U.T @ D; D /= fw[:, None]; co = U / fw[:, None]; sc = np.abs(co).max(0) + 1e-9; co = co / sc; c_ = (c_ * sc[:, None]).reshape(K, n, 6)
    if any(c['name'] == 'laugh' for c in clips):          # the smile is a shape of its own, in the fifth place, so that it is not lost among the folds
        from body import target; from scipy.spatial import cKDTree; dV = np.zeros_like(s.VB)
        for tn, am in (('mouth-corner-puller', .95), ('mouth-elevation', .25), ('mouth-part-later', .20), ('eye-left-slit', .45), ('eye-right-slit', .45), ('eyebrows-left-up', .25), ('eyebrows-right-up', .30)): i_, d_ = target('expression/units/caucasian/' + tn); ok = i_ < len(dV); dV[i_[ok]] += d_[ok] * am * SMILE
        t_ = cKDTree(s.VB); c_[4] = 0; co[:, 4] = 0; far_ = 0.
        for j, p_ in enumerate(s.parts):
            if p_.bind is None or p_.mat not in (MAT['head'], MAT['skin'], MAT['lash']): continue
            dd, near = t_.query(p_.bind); mv = dV[near] * (dd < .02)[:, None]; N0_ = normals(p_.bind, p_.T); N1_ = normals(p_.bind + mv, p_.T); c_[4, k[j]:k[j + 1], :3] = mv; c_[4, k[j]:k[j + 1], 3:] = (N1_ - N0_) * .03; far_ = max(far_, float(np.linalg.norm(mv, axis=1).max()))
        print('  smile, largest move', round(far_ * 1000, 1), 'mm')
        for c in clips:
            if c['name'] == 'laugh': t_ = np.linspace(0, c['run']['dur'], c['frames']); w_ = np.clip((t_ - .25) / .5, 0, 1) * np.clip((c['run']['dur'] - .1 - t_) / .9, 0, 1); co[c['at']:c['at'] + c['frames'], 4] = w_ * w_ * (3 - 2 * w_)
    for c in clips:
        i = slice(c['at'], c['at'] + c['frames']); er = np.linalg.norm((D[i] - co[i] @ c_.reshape(K, -1)).reshape(-1, n, 6)[:, :, :3], axis=2); print(f"  {c['name']}: {c['frames']} frames, shapes miss {er.mean() * 1000:.1f} mm on average, {np.quantile(er[:, ::7], .99) * 1000:.0f} mm at worst 1 %", flush=True)
    del D; c_[:, :, 3:] /= .03; mean[:, 3:] /= np.linalg.norm(mean[:, 3:], axis=1, keepdims=True) + 1e-9
    uv = cat(lambda p_: p_.uv); C_ = cat(lambda p_: p_.col); mat = cat(lambda p_: getattr(p_, 'matv', np.full(p_.n, p_.mat))); fab = cat(lambda p_: np.full(p_.n, p_.fab)); tin = cat(lambda p_: getattr(p_, 'tinv', np.full(p_.n, p_.tint))); D_ = np.stack([cat(lambda p_: p_.dirt), cat(lambda p_: getattr(p_, 'trans_v', np.full(p_.n, p_.trans))), cat(lambda p_: p_.seam), cat(lambda p_: p_.hem)], 1); ao = np.mean([shade(s, r) for _, r in runs[:2]], 0)
    under = cat(lambda p_: np.full(p_.n, dict(skin=18, hose=18, shirt=12, shift=10, doublet=8, caphair=16).get(p_.name, 0)))          # millimetres by which a layer gives way to the one over it (materials/people.js)
    # lighter meshes: made from the first pose
    f = CACHE + name
    H_ = s.sk.H['head'] ; wh = np.asarray(W)[:, RUN.index('head')].clip(0, 1) * np.isin(mat, [MAT['head'], MAT['skin'], MAT['eye'], MAT['lash'], 10, 11]); wn = np.isin(mat, [MAT['hand']]) + 1.6 * cat(lambda p_: np.full(p_.n, p_.name in ('cuff', 'frill'))); XL = clips[0]['X0'].astype(np.float64).copy(); hp_ = XL[mat == MAT['head']]; c_h = hp_.mean(0) if len(hp_) else H_; XL = c_h + (XL - c_h) * (1 + 1.9 * wh + 1.3 * (np.asarray(W)[:, RUN.index('head')] > .9) * np.isin(mat, [MAT['cloth'], MAT['straw']]) + .5 * wn + .9 * (mat < 9.5) * (not (extra or {}).get('beast')) * (1 - wh) * (1 - wn) * np.clip((clips[0]['X0'][:, 1] - s.sk.H['neck'][1] + .22) / .10, 0, 1) * np.clip(1.6 - np.abs(clips[0]['X0'][:, 0]) / .11, 0, 1))[:, None]          # a face is looked at more closely than a skirt: the simplifier sees it larger
    def lod(TT, tg, suf):
        h = json.dumps(dict(n=n, m=len(TT) * 3, targets=[[min(a, len(TT)), b] for a, b in tg])).encode() + b'\n'
        with open(f + suf + '.in', 'wb') as o: o.write(h); o.write(XL.astype(np.float32).tobytes()); o.write(np.c_[clips[0]['N0'], uv * .3].astype(np.float32).tobytes()); o.write(TT.astype(np.uint32).tobytes())
        subprocess.check_call(['node', HERE + '/lod.mjs', f + suf + '.in', f + suf + '.out'], stdout=subprocess.DEVNULL); b = open(f + suf + '.out', 'rb').read(); e = b.index(b'\n'); hd = json.loads(b[:e]); o = e + 1; r = []
        for q in hd: a = np.frombuffer(b, np.uint32, q['u'], o); o += 4 * q['u']; i = np.frombuffer(b, np.uint32, q['m'], o); o += 4 * q['m']; r.append((a, i))
        os.remove(f + suf + '.in'); os.remove(f + suf + '.out'); return r
    # a light mesh has one point where the full one has fifty: it takes the light of what one sees there, not that of the bottom of a fold
    if not (extra or {}).get('beast'): from worn import factor; C_ = C_ * factor(name, mean[:, :3], mean[:, 3:], W, RUN, mat, fab, tin, D_[:, 3], uv)          # years of sun, sweat and earth
    from scipy.spatial import cKDTree; X0_ = clips[0]['X0']; key_ = mat * 1000 + tin * 10; aos = {}
    for li, r_ in ((2, .022), (3, .04), (4, .08)):
        a_ = ao.copy()
        for q in np.unique(key_):
            m = np.where(key_ == q)[0]; t_ = cKDTree(X0_[m]); src = m[::max(1, len(m) // 40000)]; ts = cKDTree(X0_[src]); _, nb = ts.query(X0_[m], k=min(24, len(src)), distance_upper_bound=r_); nb = nb.reshape(len(m), -1); ok = nb < len(src); v_ = np.where(ok, ao[src][np.minimum(nb, len(src) - 1)], 0); w_ = v_ ** 1.5 + 1e-4 * ok; a_[m] = np.where(ok.any(1), (v_ * w_).sum(1) / np.maximum(w_.sum(1), 1e-9), ao[m])
        aos[li] = a_
    cl_ = mat == MAT['cloth']; print(f'  sky light on cloth {ao[cl_].mean():.2f}, on the far meshes {aos[3][cl_].mean():.2f}', flush=True)
    fold_ = cat(lambda p_: (np.asarray(getattr(p_, 'inn', None)) > 0) if getattr(p_, 'inn', None) is not None else np.zeros(p_.n, bool)); To = T[:ntO]; plain = ~fold_[To].any(1)          # the edge folded in is 2 mm deep: only the full mesh can keep it, in a lighter one it breaks through the cloth
    light_ = any(getattr(getattr(getattr(p_, 'g', None), 'base', None), 'heavy', False) for p_ in s.parts); LO = lod(To[plain] if light_ else To, [(lods[0][0], lods[0][1])], '_o') + lod(To[plain], [(l[0], l[1]) for l in lods[1:]], '_p'); LH = lod(T[ntO:], [(l[2], l[1] * 2) for l in lods], '_h') if ntO < len(T) else [(np.zeros(0, np.uint32),) * 2] * len(lods); blob = []; at = [0]
    uv2, pic = None, None; heavy_ = any(getattr(getattr(getattr(p_, 'g', None), 'base', None), 'heavy', False) for p_ in s.parts)
    if heavy_:
        import light as LI; uv2, pic, px = LI.atlas(s, s.parts, k, [(c['X0'], c['N0']) for c in clips] + [LI.moment(s, c['run'], int(c['frames'] * .45)) for c in clips], LO[0][0][LO[0][1]].reshape(-1, 3).astype(int), name); print(f'  picture of the folds: {1000 / px:.2f} mm a pixel', flush=True)
    elif any(hasattr(getattr(p_, 'g', None), 'base') for p_ in s.parts):
        from fine import atlas; uv2, pic, px = atlas(s, s.parts, k, clips[0]['X0'], clips[0]['N0'], LO[0][0][LO[0][1]].reshape(-1, 3).astype(int)); print(f'  picture of the folds: {1000 / px:.2f} mm a pixel', flush=True); import skin as SK_; SK_.save(pic, OUT + name + '_c.part.webp', False, 92); os.replace(OUT + name + '_c.part.webp', OUT + name + '_c.webp')
        from PIL import Image; so = np.round(np.dstack([np.clip(s.soil_[..., :3], 0, 1) ** (1 / 2.2), np.clip(s.soil_[..., 3], 0, 1)]) * 255).astype(np.uint8); Image.fromarray(so, 'RGBA').save(OUT + name + '_d.part.webp', quality=86, alpha_quality=82, method=4); os.replace(OUT + name + '_d.part.webp', OUT + name + '_d.webp'); SK_.save(s.vat_, OUT + name + '_v.part.webp', False, 90); os.replace(OUT + name + '_v.part.webp', OUT + name + '_v.webp'); Image.fromarray(so, 'RGBA').resize((512, 512), Image.BOX).save(OUT + name + '_d_l.webp', quality=82, alpha_quality=70, method=4)
        q_ = pic.reshape(512, 4, 512, 4, 3).mean((1, 3)); SK_.save(q_, OUT + name + '_c_l.webp', False, 86)
    def put(a): a = np.ascontiguousarray(a); b = a.tobytes(); pad = -len(b) % 4; blob.append(b + b'\0' * pad); r = [at[0], a.dtype.name, int(a.size)]; at[0] += len(b) + pad; return r
    uvq, uvm = quant(uv, 16); cm = float(C_.max()); lo = mean[:, :3].min(); hi = mean[:, :3].max(); note = []; delta = lambda a: np.diff(a, axis=0, prepend=np.zeros((1, a.shape[1]), a.dtype)).T.copy()          # each number as its change from frame to frame: small, so it packs well
    for suf, l0 in (('', 0), ('_l', 1)):
        head = dict(v=2, worn=1, name=name, K=K, bones=RUN, clips=[], lods=[], **({'folds': 1024 if heavy_ else 2048} if pic is not None else {}), **(extra or {})); blob.clear(); at[0] = 0
        for li, ((a, i), (ha, hi_)) in enumerate(zip(LO, LH)):
            if li < l0: continue
            Kl = light[li] if suf else lods[li][3]; v = np.r_[a, ha].astype(int); I_ = np.r_[i, hi_ + len(a)]; P = np.round((mean[v, :3] - lo) / (hi - lo) * 65535).astype(np.uint16); Nn = np.round(mean[v, 3:] * 127).astype(np.int8); sp_, sn = [], []
            for q in range(Kl): a_, m_ = quant(c_[q][v, :3], 8); b_, n_ = quant(c_[q][v, 3:], 8); sp_.append((a_, m_)); sn.append((b_, n_))
            head['lods'].append(dict(level=li, K=Kl, n=len(v), index=put(I_.astype(np.uint16 if len(v) < 65536 else np.uint32)), uv=put(uvq[v]), **({'uv2': put(np.round(np.clip(uv2[v], 0, 1) * 65535).astype(np.uint16))} if pic is not None else {}), col=put(np.c_[np.round(np.sqrt(np.clip(C_[v] / cm, 0, 1)) * 255), np.round(aos.get(li, ao)[v] * 255)].astype(np.uint8)), kind=put(np.stack([mat[v], fab[v], tin[v], under[v]], 1).astype(np.uint8)), more=put(np.round(np.clip(D_[v], 0, 1) * 255).astype(np.uint8)), joint=put(ix[v].astype(np.uint8)), weight=put(wq[v].astype(np.uint8)), pos=put(P.T.copy()), nor=put(Nn.T.copy()), shape=put(np.stack([a.T for a, _ in sp_], 0)), shapeN=put(np.stack([a.T for a, _ in sn], 0)), sm=[round(m, 7) for _, m in sp_], nm=[round(m, 7) for _, m in sn]))
        for c in clips:
            r = c['run']; once = bool(r.get('once')); m_ = c['M'].reshape(c['frames'], -1); q = np.arange(c['frames']); q = q if not suf else q[::2] if once and c['frames'] % 2 else np.arange(0, c['frames'], 2) if c['frames'] % 2 == 0 else q; sc_ = np.tile([32767 / 1.01] * 3 + [32767 / 4.], len(RUN) * 3)
            head['clips'].append(dict(name=c['name'], dur=round(r['dur'], 4), speed=r['speed'], frames=len(q), once=once, way=[r['way'][j] for j in q] if r.get('way') else None, co=put(delta(np.round(co[c['at'] + q] * 32767).astype(np.int16))), mat=put(delta(np.round(np.clip(m_[q] * sc_, -32767, 32767)).astype(np.int16)))))
        head.update(tall=float(s.sk.tall), dyes=s.spec.get('dyes'), sex=s.spec['body']['sex'], neck=[float(x) for x in s.sk.H['neck']], age=s.spec['skin']['age'], uvm=uvm, cm=cm, lo=float(lo), hi=float(hi)); j = json.dumps(head, separators=(',', ':'), allow_nan=False).encode(); j += b' ' * (-(len(j) + 4) % 4); raw = len(j).to_bytes(4, 'little') + j + b''.join(blob); z = gzip.compress(raw, 9, mtime=0); open(OUT + name + suf + '.tmp', 'wb').write(z); os.replace(OUT + name + suf + '.tmp', OUT + name + suf + '.bin'); note.append(f'{len(raw) / 1e6:.1f} -> {len(z) / 1e6:.2f} MB')
    print(f'{name}: triangles', [len(a[1]) // 3 + len(b[1]) // 3 for a, b in zip(LO, LH)], 'points', [len(a[0]) + len(b[0]) for a, b in zip(LO, LH)], *note, flush=True)
