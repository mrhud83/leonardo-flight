"""What years have done to clothes: uneven dye, sun on the shoulders, sweat, grease, earth, mends. Gives each point of the cloth a factor for its colour; it is kept in the .bin in the colour of the points, so every engine shows it. Places are found from the bones that carry a point, so it fits every cut.
python3 worn.py [names]: puts it on people that are built already (each .bin is taken from work/people/plain, copied there the first time), without a new build."""
import numpy as np, sys, os, gzip, json
from core import noise
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
RICH = dict(bono=.45, lorenzo=.45, lucrezia=.45, ginevra=.5, tommaso=.55, piero=.55, neri=.55, bartolo=.6, sandra=.7, caterina=.75, antonio=.9, domenico=.85, monna=.7, duccio=.75, tessa=.7)          # how worn: 1 = works with the hands in it every day
def factor(name, P, N, W, bones, mat, fab, tint, hem, uv):
    """P, N: points and normals of the body at rest; W: (n, bones) weights -> (n, 3) factors"""
    name = name.rstrip('2'); k = RICH.get(name, 1.); seed = sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 9973; r = np.random.default_rng(seed); I = {b: i for i, b in enumerate(bones)}; w = lambda *q: sum((W[:, I[b]] for b in q if b in I), np.zeros(len(P))); lr = lambda *q: w(*[b + d for b in q for d in 'LR'])
    cl = (mat == 4) | ((mat == 5) & (P[:, 1] > .15)); o = np.ones((len(P), 3)); garment = (tint.astype(int) * 7 + fab.astype(int) * 3); big, mid, fine = (noise(P * [1, .55, 1], f, 3, seed=seed + i) for i, f in enumerate((3.2, 9., 34.))); hue = noise(P * [1, .6, 1], 2.4, 2, seed=seed + 7)
    nz = lambda a: np.clip(a * 1.6, -1, 1); big, mid, fine, hue = map(nz, (big, mid, fine, hue)); e = 1 - np.clip(hem, 0, 1)
    up = np.clip(N[:, 1], 0, 1); arm, fore, torso, pel, leg = lr('uarm'), lr('farm', 'hand'), w('spine1', 'spine2', 'spine3', 'clavL', 'clavR'), w('pelvis'), lr('thigh', 'calf', 'foot', 'ball')
    tone = (.17 * big + .13 * mid + .075 * fine) * (.6 + .4 * k)          # the vat never took evenly, and water has run down in streaks
    sun = np.clip((torso + arm + lr('clav') * .0) * sm(.15, .75, up) * (1 + .5 * mid) + .35 * w('head') * sm(.1, .7, up) + .22 * sm(.2, .9, up), 0, 1.2) * (.5 + .5 * k)
    pit = np.clip(4 * arm * (1 - arm) * sm(-.05, -.55, N[:, 1]) * 1.6 * (torso > .05), 0, 1); back = torso * sm(-.2, -.8, N[:, 2]) * sm(.2, .8, big * .5 + .5) * .5; neck = w('neck', 'spine3', 'clavL', 'clavR') * e * .9; cuff = fore * (.9 * e + .25) * (1 + .4 * mid); seat = np.clip(pel * 1.4, 0, 1) * sm(-.25, -.8, N[:, 2]) * (.65 + .35 * mid); belly = np.clip(pel + w('spine1'), 0, 1) * sm(.3, .85, N[:, 2]) * sm(-.1, .7, mid + .4 * big) * .8; elbow = np.clip(4 * arm * fore, 0, 1) * sm(0., -.6, N[:, 2]); knee = lr('thigh') * lr('calf') * 4 * sm(.1, .7, N[:, 2]); low = sm(.42, .03, P[:, 1] + .09 * big + .05 * mid) * (mat == 4)
    grease = np.clip(.75 * pit + .45 * back + .8 * neck + .85 * cuff + .6 * seat + .75 * belly * k + .5 * knee, 0, 1.25) * (.35 + .65 * k); earth = np.clip(low * (.8 + .5 * mid) + .5 * knee * k, 0, 1) * (.4 + .6 * k)
    v = 1 + tone; c = v[:, None] * (1 + hue[:, None] * np.array([.11, .0, -.14]) + mid[:, None] * np.array([.0, .05, .075])); c *= 1 + sun[:, None] * np.array([.34, .46, .44]); c *= 1 - .58 * grease[:, None] * np.array([.90, 1., 1.12]); c *= 1 - elbow[:, None] * np.array([-.12, -.14, -.13]) * k
    c = c * (1 - .85 * earth[:, None]) + .85 * earth[:, None] * np.array([.34, .27, .205]) * (1 + .3 * fine[:, None])
    # drops, splashes, a wine or oil mark: a few round spots with a darker rim
    f = np.where(cl)[0]
    if len(f):
        for _ in range(int(3 + 7 * k)):
            q = P[f[r.integers(len(f))]]; R = r.uniform(.012, .045); d = np.linalg.norm((P - q) * [1, r.uniform(.45, 1), 1], axis=1) / R + .25 * fine; m = sm(1.1, .8, d) * (.16 + .16 * r.random()) + .16 * np.exp(-((d - .95) / .12) ** 2); c *= 1 - m[:, None] * np.array([.8, 1, 1.15])
        # mends: pieces of another lot of the same cloth, cut by hand, turned a little, with the line of the stitches
        for _ in range(r.poisson(3.2 * k)):
            b = r.choice(['elbow', 'knee', 'low', 'any']); p_ = dict(elbow=elbow, knee=knee, low=low * (P[:, 1] > .05), any=cl * 1.)[b][f]
            if p_.sum() < 1e-3: continue
            q = P[f[r.choice(len(f), p=p_ / p_.sum())]]; n = N[np.argmin(((P - q) ** 2).sum(1))]; a = np.cross(n, [0, 1., .1]); a /= np.linalg.norm(a) + 1e-9; b_ = np.cross(n, a); t = r.normal(0, .35); a, b_ = a * np.cos(t) + b_ * np.sin(t), b_ * np.cos(t) - a * np.sin(t); D = P - q; x, y, z = np.abs(D @ a + .004 * fine) / r.uniform(.022, .05), np.abs(D @ b_ + .004 * mid) / r.uniform(.028, .065), np.abs(D @ n); u = np.maximum(x, y) + .12 * np.minimum(x, y); m = sm(1.03, .95, u) * (z < .05) * (N @ n > .2); rim = np.exp(-((u - 1.) / .07) ** 2) * (z < .05) * (N @ n > .2); s = r.uniform(.72, 1.30) * (1 + np.array([.05, 0, -.045]) * abs(r.normal())); c *= (1 - m[:, None]) + m[:, None] * s / np.clip(1 + tone[:, None], .8, 1.2); c *= 1 - .30 * rim[:, None]
    o[cl] = np.clip(c, .28, 1.75)[cl]; lin = cl & (tint == 0) & (fab == 2); o[lin] = 1 - (1 - o[lin]) * np.where(P[lin, 1:2] < 1.15, 1.25, .7); return np.clip(o, .2, 1.75)
PLAIN = 'work/people/plain/'
def repaint(name, out=None):
    OUT = os.path.dirname(os.path.abspath(__file__)) + '/../../data/florence/people/'; os.makedirs(PLAIN, exist_ok=True)
    for suf in ('', '_l'):
        f = OUT + name + suf + '.bin'; g = PLAIN + name + suf + '.bin'; raw = gzip.open(f).read(); k = int.from_bytes(raw[:4], 'little'); h = json.loads(raw[4:4 + k])
        if h.get('beast'): return
        if not h.get('worn'): open(g, 'wb').write(open(f, 'rb').read())
        raw = gzip.open(g).read(); k = int.from_bytes(raw[:4], 'little'); h = json.loads(raw[4:4 + k]); b = bytearray(raw[4 + k:]); G = lambda q: np.frombuffer(b, q[1], q[2], q[0]); L = []; cm = h['cm']
        for l in h['lods']:
            n = l['n']; P = (h['lo'] + G(l['pos']).reshape(3, n) / 65535. * (h['hi'] - h['lo'])).T; N = G(l['nor']).reshape(3, n).T / 127.; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6); W = np.zeros((n, len(h['bones']))); np.add.at(W, (np.arange(n)[:, None], G(l['joint']).reshape(n, 4)), G(l['weight']).reshape(n, 4) / 255.); kd = G(l['kind']).reshape(n, 4); mo = G(l['more']).reshape(n, 4) / 255.; col = G(l['col']).reshape(n, 4); c = (col[:, :3] / 255.) ** 2 * cm * factor(name, P, N, W, h['bones'], kd[:, 0], kd[:, 1], kd[:, 2], mo[:, 3], None); L.append((l, c, col[:, 3]))
        h['cm'] = float(max(c.max() for _, c, _ in L)); h['worn'] = 1
        for l, c, a in L: q = np.c_[np.round(np.sqrt(np.clip(c / h['cm'], 0, 1)) * 255), a].astype(np.uint8).tobytes(); b[l['col'][0]:l['col'][0] + len(q)] = q
        from dyes import ROWS; h['dyes'] = ROWS.get(name, h.get('dyes')); j = json.dumps(h, separators=(',', ':'), allow_nan=False).encode(); j += b' ' * (-(len(j) + 4) % 4); z = gzip.compress(len(j).to_bytes(4, 'little') + j + bytes(b), 9, mtime=0); f = (out or OUT) + name + suf + '.bin'; open(f + '.tmp', 'wb').write(z); os.replace(f + '.tmp', f)
    print(name, 'worn, factor up to', round(h['cm'], 2), flush=True)
if __name__ == '__main__':
    for n in sys.argv[1:]: repaint(n)
