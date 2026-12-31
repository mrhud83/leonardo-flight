# From light to a photograph: lens glare, bloom, halation, falling off to the corners, film curve, grain. Reads what scene.py wrote.
# blender -b --factory-startup -P tools/film/grade.py -- <in.exr> <out.png> [--hour golden] [--ev 0] [--frame 0] [--measure x0,y0,x1,y1 ...]
import sys, json, argparse, numpy as np, OpenImageIO as oiio
A = argparse.ArgumentParser(); A.add_argument('src'); A.add_argument('out'); A.add_argument('--hour', default='golden'); A.add_argument('--ev', type=float, default=0.0); A.add_argument('--frame', type=int, default=0); A.add_argument('--grain', type=float, default=1.0); A.add_argument('--bloom', type=float, default=1.0); A.add_argument('--measure', nargs='*', default=[]); A.add_argument('--plain', action='store_true')
o = A.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
# exposure and white balance of the camera, the same for every frame of an hour
LOOK = {'golden': dict(ev=-3.6, wb=(.78, 1.0, 1.40)), 'noon': dict(ev=-4.1, wb=(1.0, 1.0, 1.0)), 'morning': dict(ev=-4.6, wb=(.95, 1.0, 1.08))}[o.hour]
i = oiio.ImageInput.open(o.src); I = np.asarray(i.read_image('float'), np.float32)[..., :3]; i.close(); I = np.nan_to_num(I, nan=0, posinf=1e4); H, W = I.shape[:2]
for m in o.measure: x0, y0, x1, y1 = (float(v) for v in m.split(',')); q = I[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3); l = q @ (.2126, .7152, .0722); print('light', m, 'mean', [round(float(v), 4) for v in q.mean(0)], 'R:G:B', [round(float(v), 2) for v in q.mean(0) / q.mean(0)[1]], 'sd/mean %.2f' % (l.std() / l.mean()), 'p1 p50 p99', [round(float(v), 4) for v in np.percentile(l, (1, 50, 99))])
I = I * np.array(LOOK['wb'], np.float32) * 2.0 ** (LOOK['ev'] + o.ev)
l = I @ (.2126, .7152, .0722); print('exposed p1 p10 p50 p90 p99', [round(float(v), 4) for v in np.percentile(l, (1, 10, 50, 90, 99))])
if not o.plain:
    # light spreads in glass and film: a narrow core, a wide faint veil (falls off about with the square of the distance), a little red round the brightest places
    ph, pw = H + H // 2, W + W // 2; fy = np.fft.fftfreq(ph)[:, None]; fx = np.fft.rfftfreq(pw)[None]; f2 = fx * fx + fy * fy; blur = lambda s: np.exp(-2 * np.pi ** 2 * (s * W) ** 2 * f2); K = [.018 * blur(.0012) + .013 * blur(.005) + .010 * blur(.022) + .008 * blur(.08) + c * blur(.0024) for c in (.010, .003, .0008)]; J = np.minimum(I, 60)
    for c in range(3): p = np.pad(J[..., c], ((H // 4, ph - H - H // 4), (W // 4, pw - W - W // 4)), 'edge'); b = np.fft.irfft2(np.fft.rfft2(p) * K[c], (ph, pw))[H // 4:H // 4 + H, W // 4:W // 4 + W]; I[..., c] = I[..., c] * (1 - .049 * o.bloom - (.010, .003, .0008)[c] * o.bloom) + b * o.bloom
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / (W / 2) ** 2; I *= (1 / (1 + .16 * r2) ** 2)[..., None]
def curve(x, mid=.18, out=.18, k=1.32, white=1.0):      # a straight middle with a soft shoulder and an open toe, on scene light
    x = np.maximum(x, 0); n = x ** k; s = mid ** k * (1 / out - 1); return n / (n + s)
Y = np.maximum(I @ np.array([.2126, .7152, .0722], np.float32), 1e-6)[..., None]; per = curve(I); tone = curve(Y); keep = I / Y * tone; D = per * .72 + np.clip(keep, 0, 1.2) * .28; D = .004 + D * .996; D = np.clip(D, 0, 1)
S = np.where(D < .0031308, D * 12.92, 1.055 * D ** (1 / 2.4) - .055)
if o.grain and not o.plain:      # grain of the size of silver, stronger in the middle greys, new in every frame
    r = np.random.default_rng(1000 + o.frame); s = max(1.0, W / 1920); hh, ww = int(H / s) + 2, int(W / s) + 2; fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None]; soft = np.exp(-2 * np.pi ** 2 * (.42 * s) ** 2 * (fx * fx + fy * fy)); g = [np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (H, W))) * soft, (H, W)) for _ in range(4)]; g = np.stack([(g[0] * .8 + g[c + 1] * .45) / g[0].std() for c in range(3)], -1); L = S.mean(2, keepdims=True); S = S + g * .0065 * o.grain * (.35 + 2.6 * L * (1 - L))
r = np.random.default_rng(77 + o.frame).random(S.shape) - .5; B = np.clip(S * 255 + r, 0, 255).round().astype(np.uint8); w = oiio.ImageOutput.create(o.out); w.open(o.out, oiio.ImageSpec(W, H, 3, 'uint8')); w.write_image(np.ascontiguousarray(B)); w.close(); print('wrote', o.out, W, H)
