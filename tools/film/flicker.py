# How much would a moving shot flicker? Two draws of the same frame (scene.py --seed 0 and 1), graded alike and without grain, then compared by size of blotch.
# blender -b --factory-startup -P tools/film/flicker.py -- <a.png> <b.png>      both from grade.py --grain 0
import sys, numpy as np, OpenImageIO as oiio
def load(p): i = oiio.ImageInput.open(p); a = np.asarray(i.read_image('float'), np.float32)[..., :3] * 255; i.close(); return a @ np.array([.2126, .7152, .0722], np.float32)
a, b = (load(p) for p in sys.argv[sys.argv.index('--') + 1:][:2]); d = (a - b) / 2 ** .5; H, W = d.shape; fy, fx = np.fft.fftfreq(H)[:, None], np.fft.rfftfreq(W)[None]; F = np.fft.rfft2(d); last = None
for s in (0, 2, 4, 8, 16, 32, 64):      # what is left after a blur of s pixels: the eye sees wide blotches pulse long before it sees fine noise
    q = np.fft.irfft2(F * np.exp(-2 * np.pi ** 2 * s * s * (fx * fx + fy * fy)), (H, W)); print('blur %2d px  sd %.3f of 255   worst 1 in 100 %.2f   worst 1 in 1000 %.2f' % (s, q.std(), np.percentile(np.abs(q), 99), np.percentile(np.abs(q), 99.9)))
