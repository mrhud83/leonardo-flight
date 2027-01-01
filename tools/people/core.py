"""Bindings for core.c, and the files every script uses. Raw data (never shipped): /home/user/data/people."""
import ctypes as C, hashlib, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(HERE + '/../..'); DATA = '/home/user/data/people/'; CACHE = DATA + 'cache/'; OUT = os.environ.get('PEOPLE_OUT', ROOT + '/data/florence/people/')
os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
_src = open(HERE + '/core.c', 'rb').read(); _so = CACHE + 'core_' + hashlib.md5(_src).hexdigest()[:8] + '.so'
if not os.path.exists(_so): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', HERE + '/core.c', '-lm', '-o', _so])
L = C.CDLL(_so); F = np.float32; I = np.int32
p = lambda a: a.ctypes.data_as(C.c_void_p); f3 = lambda a: np.ascontiguousarray(a, F); i3 = lambda a: np.ascontiguousarray(a, I)
L.tree_new.restype = C.c_void_p
class Tree:
    """triangles that can be asked for the nearest point, or hit by rays"""
    def __init__(s, P, T): s.P = f3(P); s.T = i3(T); s.h = C.c_void_p(L.tree_new(len(s.T), p(s.T), p(s.P)))
    def refit(s, P): s.P = f3(P); L.tree_refit(s.h, p(s.P))
    def near(s, Q, r=1.):
        Q = f3(Q); n = len(Q); t = np.zeros(n, I); uv = np.zeros((n, 2), F); d = np.zeros(n, F); L.tree_nearest(s.h, n, p(Q), C.c_float(r), p(t), p(uv), p(d)); return t, uv, d
    def signed(s, Q, N, r=1.):
        """distance (minus inside), nearest point, normal there; N: normals of the points of the tree's mesh"""
        t, uv, d = s.near(Q, r); T = s.T[t]; b = np.c_[1 - uv.sum(1), uv][:, :, None]; c = (s.P[T] * b).sum(1); n = (N[T] * b).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; g = ((Q - c) * n).sum(1); return np.where(g < 0, -d, d) * (t >= 0) + (t < 0) * r, c, n
    def sky(s, P, N, rays=48, reach=1.2): P = f3(P); N = f3(N); o = np.zeros(len(P), F); L.sky_vis(s.h, len(P), p(P), p(N), rays, C.c_float(reach), C.c_float(0), p(o)); return o
    def ray(s, P, D, far): P = f3(P); D = f3(D); o = np.zeros(len(P), I); L.rays_hit(s.h, len(P), p(P), p(D), C.c_float(far), p(o)); return o > 0
    def __del__(s):
        try: L.tree_free(s.h)
        except Exception: pass
def normals(P, T): P = f3(P); T = i3(T); o = np.zeros_like(P); L.normals(len(P), len(T), p(T), p(P), p(o)); return o
def look(parts, path=None, size=(480, 900), yaw=0, pitch=0, box=None, persp=None, sun=(-.6, .75, .55), sunc=(3.4, 3.0, 2.4), sky=(.75, .9, 1.15), ss=4, ao=3, bg=(.62, .62, .6)):
    """parts: [(P, T, colour (3,) or (n,3) linear, normals or None)]. Orthographic: box = (x0, y0, x1, y1) in the turned view. Returns 8 bit picture."""
    P, T, Cc, N, k = [], [], [], [], 0
    for q in parts: a, t, c = q[:3]; P.append(f3(a)); T.append(i3(t) + k); Cc.append(np.broadcast_to(np.asarray(c, F), (len(a), 3))); N.append(f3(q[3]) if len(q) > 3 and q[3] is not None else normals(a, t)); k += len(a)
    P, T, Cc, N = map(np.concatenate, (P, T, Cc, N)); tr = Tree(P, T); y, x = np.radians(yaw), np.radians(pitch); f = -np.array([np.sin(y) * np.cos(x), np.sin(x), np.cos(y) * np.cos(x)]); r = np.array([np.cos(y), 0, -np.sin(y)]); u = np.cross(r, f); u /= np.linalg.norm(u)
    if box is None: a = P @ r; b = P @ u; m = .02; h = (b.max() - b.min()) / 2 + m; w = h * size[0] / size[1]; cx, cy = (a.max() + a.min()) / 2, (b.max() + b.min()) / 2
    else: cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2; w = (box[2] - box[0]) / 2; h = w * size[1] / size[0]
    if persp: eye = r * cx + u * cy - f * persp; cam = np.stack([eye, r * w / persp, u * h / persp, f, [1, 0, 0]])
    else: cam = np.stack([r * cx + u * cy - f * 10, r * w, u * h, f, [0, 0, 0]])
    s = np.asarray(sun, float); s /= np.linalg.norm(s); s = f3(r * s[0] + np.array([0, 1, 0]) * s[1] - f * s[2]); out = np.zeros((size[1], size[0], 4), F); cam = f3(cam); a1, a2 = f3(sunc), f3(sky); N = f3(N); Cc = f3(Cc)
    L.look(tr.h, p(N), p(Cc), size[0], size[1], p(cam), p(s), p(a1), p(a2), ss, ao, p(out)); rgb = out[..., :3] * .30; rgb = rgb * (2.51 * rgb + .03) / (rgb * (2.43 * rgb + .59) + .14); rgb = np.clip(rgb, 0, 1) ** (1 / 2.2); rgb = rgb + np.asarray(bg) * (1 - out[..., 3:]); im = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    if path: from PIL import Image; Image.fromarray(im).save(path)
    return im
def uvmap(T, px, W, H): T = i3(T); px = f3(px); t = np.zeros(W * H, I); b = np.zeros((W * H, 2), F); L.uvmap(len(T), p(T), p(px), W, H, p(t), p(b)); return t.reshape(H, W), b.reshape(H, W, 2)
def noise(P, f, oct=1, gain=.5, seed=1): P = f3(P); o = np.zeros(len(P), F); L.noise(len(P), p(P), C.c_float(f), oct, C.c_float(gain), C.c_uint32(seed), p(o)); return o
def cells(P, f, jit=1., seed=1): P = f3(P); o = np.zeros((len(P), 3), F); L.cells(len(P), p(P), C.c_float(f), C.c_float(jit), C.c_uint32(seed), p(o)); return o
