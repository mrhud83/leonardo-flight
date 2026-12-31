"""Runs the solver: cloth on a moving body."""
import ctypes as C, numpy as np
from core import *
class CL(C.Structure): _fields_ = [(k, C.c_int) for k in ('n', 'ne', 'nb', 'nt')] + [(k, C.c_void_p) for k in ('e', 'b', 't', 'el', 'bl', 'ec', 'bc', 'w', 'thick', 'belt', 'mu')] + [(k, C.c_float) for k in ('self', 'dt', 'damp', 'drag', 'grav', 'floor_y', 'squash')] + [('nself', C.c_int), ('skip', C.c_void_p), ('wind', C.c_float * 3), ('floorv', C.c_float * 3)]
class Sim:
    def __init__(s, g, bt, bp, dt=1 / 60, steps=12, self_=.009, damp=.985, drag=1.2, floor=.004):
        """g: Garment or merge(); bt: triangles of the body; bp: its points at the start"""
        s.g = g; s.bt = i3(bt); s.p0 = f3(bp); s.n0 = normals(s.p0, s.bt); s.tree = Tree(s.p0, s.bt); s.x = f3(g.X).copy(); s.v = np.zeros_like(s.x); s.hint = np.full(g.n, -1, I); s.dt, s.steps, s.self_, s.damp, s.drag, s.floor = dt, steps, self_, damp, drag, floor
        s.A = {k: (i3 if k in ('e', 'b', 'TP', 'lay') else f3)(getattr(g, k)) for k in ('e', 'b', 'TP', 'el', 'bl', 'ec', 'bc', 'w', 'thick', 'belt', 'mu', 'rest', 'lay')}
    def clear(s, gap=.006, it=8):
        for _ in range(it):
            d, c, n = s.tree.signed(s.x, s.n0, .5); m = d < gap
            if not m.any(): break
            s.x[m] = f3(c + n * gap)[m]
    def step(s, bp=None, grav=9.8, wind=(0, 0, 0), floorv=(0, 0, 0), damp=None, drag=None, belt=None, steps=None, self_=None):
        A = s.A; p1 = s.p0 if bp is None else f3(bp); n1 = s.n0 if bp is None else normals(p1, s.bt); g = s.g; be = A['belt'] if belt is None else f3(belt); k = CL(g.n, len(A['e']), len(A['b']), len(A['TP']), *[C.cast(p(a), C.c_void_p) for a in (A['e'], A['b'], A['TP'], A['el'], A['bl'], A['ec'], A['bc'], A['w'], A['thick'], be, A['mu'])], s.self_ if self_ is None else self_, s.dt, damp or s.damp, s.drag if drag is None else drag, grav, s.floor, g.squash, 0, None, (C.c_float * 3)(*wind), (C.c_float * 3)(*floorv))
        L.cloth_step(C.byref(k), s.tree.h, p(s.p0), p(p1), p(s.n0), p(n1), steps or s.steps, p(s.x), p(s.v), p(s.hint), p(A['rest']), p(A['lay'])); s.p0, s.n0 = p1, n1; s.tree.P = p1
        if not np.isfinite(s.x).all(): raise FloatingPointError('cloth blew up')
