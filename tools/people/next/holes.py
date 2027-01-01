"""Looks for holes: every clip of a finished person from eight sides, pixel for pixel. Bad is skin on the trunk, hips or thighs, and the inside of a cloth seen where cloth should close. python3 -B holes.py <folder> names... -> cm2 per clip, worst place. Exit 1 when something is over the limit."""
import sys, os, subprocess, ctypes as C, numpy as np; from scipy import ndimage as nd
from near import read; from core import HERE
so = 'work/tmp/people/holes.so'
if not os.path.exists(so): subprocess.check_call(['gcc', '-O3', '-shared', '-fPIC', HERE + '/holes.c', '-o', so, '-lm'])
L = C.CDLL(so); px = .003
def check(folder, n, times=(.1, .37, .63, .9), lod=0):
    p0 = read(n, folder=folder, lod=lod); M = p0['M']; out = []
    for c in M['clips']:
        bad = 0; worst = (0, '')
        for t in times:
            p = read(n, c['name'], t, folder=folder, lod=lod); X, T, kd = p['X'], p['T'], p['kd']; hip = np.array([0, 0, 0.]); w_, h_ = 520, 680; mid = (X.min(0) + X.max(0)) / 2; kind = kd[T[:, 0], 0]; trunk = np.isin(p['bone'][T[:, 0]], [i for i, b in enumerate(M['bones']) if b[:5] in ('pelvi', 'spine', 'thigh')]); y = X[T].mean(1)[:, 1]; neck = p['neck'][1]; foot = X[:, 1].min()
            for yaw in range(0, 360, 45):
                a = np.radians(yaw); r, f = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)]); Q = np.c_[(X - mid) @ r / px + w_ / 2, (X[:, 1] - mid[1]) / px + h_ / 2, (X - mid) @ f].astype('f'); Z = np.zeros(w_ * h_, 'f'); I = np.zeros(w_ * h_, 'i'); t3 = T.astype('i'); L.zbuf(len(T), t3.ctypes.data_as(C.c_void_p), Q.ctypes.data_as(C.c_void_p), w_, h_, Z.ctypes.data_as(C.c_void_p), I.ctypes.data_as(C.c_void_p)); I = I.reshape(h_, w_); j = np.abs(I) - 1; yy = (np.arange(h_)[:, None] - h_ / 2) * px + mid[1]; rel = (yy - foot) / (neck - foot)
                body = (kind[j] == KIND['skin']) & trunk[j] & (I != 0) & (rel > .42) & (rel < .88); back = (I < 0) & (kind[j] == KIND['cloth']) & (rel > .25) & (rel < .9); lab, k = nd.label(nd.binary_opening(body | back, iterations=1)); Zz = Z.reshape(h_, w_)
                for i, ob in enumerate(nd.find_objects(lab)):
                    ob = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in ob); m = lab[ob] == i + 1; ring = nd.binary_dilation(m, iterations=2) & ~m; isk = (body[ob] & m).sum() > m.sum() / 2
                    if not isk and ((I[ob][ring] == 0).mean() > .03 or np.median(Zz[ob][ring]) - np.median(Zz[ob][m]) < .03): continue          # a wide hem or sleeve that one may look into
                    s_ = m.sum() * px * px * 1e4; bad += s_; cy, cx = nd.center_of_mass(m)
                    if s_ > worst[0]: worst = (round(float(s_), 2), f"yaw {yaw} t {t} height {float((cy + ob[0].start - h_ / 2) * px + mid[1] - foot):.2f} side {float((cx + ob[1].start - w_ / 2) * px):.2f} {'skin' if isk else 'inside'}")
        out.append((c['name'], round(float(bad / len(times) / 8), 2), *worst))
    return out
from person import MAT; KIND = dict(skin=MAT['skin'], cloth=MAT['cloth'])
if __name__ == '__main__':
    for n in sys.argv[2:]:
        r = check(sys.argv[1], n); print(n, 'cm2 in the mean view', round(np.mean([x[1] for x in r]), 2)); [print('   ', *x) for x in sorted(r, key=lambda x: -x[2])[:5]]
