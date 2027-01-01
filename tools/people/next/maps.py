"""Only the skin pictures of people who are built already (the bodies stay): python3 maps.py [names]"""
import sys, time; from cast import *
def maps(name):
    spec = CAST[name]['spec']; seed = 1 + sum(ord(x) * (i + 3) for i, x in enumerate(name)) % 997
    for (a, b), k in ((SK.head_maps(spec['skin'], seed), 'h'), (SK.hand_maps(spec['skin'], seed), 'f')): write_maps(name, k, a, b)
if __name__ == '__main__':
    for n in sys.argv[1:] or CAST: t = time.time(); maps(n); print(n, round(time.time() - t), 's', flush=True)
