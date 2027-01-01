#!/usr/bin/env python3
"""Sculpts the wooden pilot of the Nibbio. Every part is an original shape written here as a signed distance field
(smooth-blended solids, carved flats, leather as a real shell of the wood below it), meshed, reduced, and packed.
usage: sculpt.py <joints.json> <outdir> [level ...]      joints.json comes from export_pilot.mjs
Output: pilot-<level>.bin, gzipped  (header JSON, then per part: positions u16x3, normals i8x3, colour u8x4, indices)"""
import sys, json, gzip, struct, os
import numpy as np
from numba import njit, prange, carray, types
from numba.extending import intrinsic
from numba.core.typing import signature
import fast_simplification

J = json.load(open(sys.argv[1])); OUT = sys.argv[2]; ONLY = [a[5:] for a in sys.argv[3:] if a.startswith('part=')]; LEVELS = [a for a in sys.argv[3:] if not a.startswith('part=')] or ['low', 'medium', 'high', 'ultra']          # part=hand rebuilds one part inside the files that are there
A = lambda k: np.array(J[k], float)
SH, EL, WR, HIP, KN, AN = (A(k) for k in ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'))
HC, NK, HD, BAR, RB = A('headCentre'), A('neck'), A('head'), A('bar'), float(J['barRadius'])
WRITE_LEATHER = 3; WOOD = 1

# ------------------------------------------------------------------ tools
@njit(cache=True)
def h3(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 16777215.0
@njit(cache=True)
def nz(x, y, z):
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); u = x - i; v = y - j; w = z - k
    u = u*u*u*(u*(u*6-15)+10); v = v*v*v*(v*(v*6-15)+10); w = w*w*w*(w*(w*6-15)+10); r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r += (u if a else 1-u) * (v if b else 1-v) * (w if c else 1-w) * h3(i+a, j+b, k+c)
    return r * 2 - 1
@njit(cache=True)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * .25
@njit(cache=True)
def smax(a, b, k): return -smin(-a, -b, k)
@njit(cache=True)
def ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
@njit(cache=True)
def tab(T, t):
    n = len(T); f = min(max(t, 0.0), 1.0) * (n - 1); i = min(int(f), n - 2); u = f - i
    a = T[max(i-1, 0)]; b = T[i]; c = T[i+1]; d = T[min(i+2, n-1)]
    return .5 * (2*b + (c-a)*u + (2*a-5*b+4*c-d)*u*u + (3*b-a-3*c+d)*u*u*u)
@njit(cache=True)
def cone(px, py, pz, ax, ay, az, bx, by, bz, r0, r1):          # capsule with a changing radius
    dx = bx-ax; dy = by-ay; dz = bz-az; qx = px-ax; qy = py-ay; qz = pz-az
    t = min(max((qx*dx+qy*dy+qz*dz) / (dx*dx+dy*dy+dz*dz), 0.0), 1.0)
    return np.sqrt((qx-dx*t)**2 + (qy-dy*t)**2 + (qz-dz*t)**2) - (r0 + (r1-r0)*t)
@njit(cache=True)
def ell(x, y, z, a, b, c):
    k0 = np.sqrt((x/a)**2 + (y/b)**2 + (z/c)**2); k1 = np.sqrt((x/a/a)**2 + (y/b/b)**2 + (z/c/c)**2)
    return k0 * (k0 - 1) / max(k1, 1e-9)
@njit(cache=True)
def rbox(x, y, z, a, b, c, r):
    qx = abs(x)-a+r; qy = abs(y)-b+r; qz = abs(z)-c+r
    return np.sqrt(max(qx,0)**2 + max(qy,0)**2 + max(qz,0)**2) + min(max(qx, max(qy, qz)), 0.0) - r
@njit(cache=True)
def carve(x, y, z, s, sd):                                      # the knife: broad shallow facets, a few dents, slight raised grain along z
    a = nz(x*38+sd, y*38, z*13) * .00085 + nz(x*95, y*95+sd, z*30) * .00030
    n = nz(x*55+sd*3, y*55, z*40+sd); a -= .0016 * ss(.62, .95, n)
    return a * s
def frame(a, c, up=(0, 1, 0)):
    T = (c - a) / np.linalg.norm(c - a); Y = np.array(up, float); Y = Y - T * (Y @ T); Y /= np.linalg.norm(Y); return np.array([np.cross(Y, T), Y, T])

# ------------------------------------------------------------------ limbs: local x, y, z with z from joint to joint
@njit(cache=True)
def limb(x, y, z, L, R, fl, z0, z1, sd, bow):
    zc = min(max(z, z0), z1); t = zc / L; r = tab(R, t); y = y - bow * np.sin(np.pi * min(max(t, 0), 1)); k = 2.35
    q = (abs(x / fl)**k + abs(y)**k) ** (1/k); d = np.sqrt(q*q + (z - zc)**2) - r
    return d + carve(x, y, z, 1.0, sd)
@njit(cache=True)
def strap(x, y, z, zc, hw, sd):                                 # region of a band round the limb, edges cut by hand
    return abs(z - zc + .0016 * nz(np.arctan2(y, x) * 2.2, sd, 3.0)) - hw
@njit(cache=True)
def tabr(x, y, z, z0, z1, hw, ang, sd):                         # region of a tab that runs along the limb at one side
    c = np.cos(ang); s = np.sin(ang); u = x*c + y*s; v = -x*s + y*c
    if u < 0: return 1.0
    a = abs(v) - hw - .0012 * nz(z * 40, sd, 1.0); b = abs(z - (z0+z1)/2) - (z1-z0)/2 - .0012 * nz(v * 90, sd, 7.0)
    return smax(a, b, .006)
@njit(cache=True)
def rivet(x, y, z, cx, cy, cz, r):                              # small domed head
    return ell(x-cx, y-cy, z-cz, r, r, r) + r * .25
@njit(cache=True)
def leather(dw, region, x, y, z, th, sd):
    w = .0011 * nz(x*60+sd, y*60, z*60) + .0006 * nz(x*150, y*150+sd, z*150)
    return smax(dw - th + w, region, .0028)

@njit(cache=True)
def hide(dw, region, x, y, z, th, sd):                          # the big pieces at neck and shoulder: creased where they bend, a clean cut edge that stands up a little
    a = nz(x*26+sd, y*26, z*26) + .35 * nz(x*70, y*70+sd, z*70); b = nz(x*44, y*44+sd*2, z*44) + .30 * nz(x*120+sd, y*120, z*120)
    w = .0012 * np.exp(-(a/.085)**2) + .0007 * np.exp(-(b/.10)**2) - .0009 * nz(x*18, y*18+sd, z*18) + .0003 * nz(x*150, y*150+sd, z*150) - .0007 * np.exp(-((region + .0030)/.0016)**2)
    return smax(dw - th + w, region, .0016)

LUA = np.linalg.norm(EL - SH); LFA = np.linalg.norm(WR - EL); LTH = np.linalg.norm(KN - HIP); LSH = np.linalg.norm(AN - KN)
R_UA = np.array([.046, .053, .0555, .0535, .049, .0445, .041]); R_FA = np.array([.0440, .0475, .0470, .0425, .0365, .0315, .0275])
R_TH = np.array([.066, .076, .0795, .0765, .069, .060, .052]); R_SH = np.array([.043, .051, .0545, .0505, .0425, .0355, .0315])

@njit(cache=True)
def p_upperarm(x, y, z):
    L = LUA; w = limb(x, y, z, L, R_UA, .97, .004, L - .030, 1.7, .004); w = smax(w, -(np.sqrt(x*x+y*y+(z-L)**2) - .0480), .003); w = smax(w, .030 - .085 * ss(-.030, .034, x*.80 + y*.60) - z, .004)
    ball = ell(x, y, z - .004, .0480, .0480, .0500) + .0022 * nz(x*38, y*38, z*38) + .0010 * nz(x*80, y*80, z*50) + .0004 * nz(x*160, y*160, z*160)                          # soft leather joint, creased
    sh = min(ball, leather(w, tabr(x, y, z, -.030, .150, .0150, .75, 4.0), x, y, z, .0022, 4.0)); sh = min(sh, leather(w, abs(z - .042 + .085 * ss(-.030, .034, x*.80 + y*.60)*.9) - .0080 - .0015*nz(x*40, y*40, 6.0), x, y, z, .0020, 3.0))
    return w, sh
@njit(cache=True)
def p_forearm(x, y, z):
    L = LFA; w = limb(x, y, z, L, R_FA, .92, .0, L - .012, 5.3, -.003); r0 = np.sqrt(x*x + y*y + z*z); w = smin(w, r0 - .0452, .010)
    ys = y + .012; seam = smax(abs(ys) - .0012, .012 - x, .001); w = smax(w, -seam, .0008)                                                     # joint of the two halves, below the light side
    sh = leather(w, tabr(x, y, z, -.012, .098, .0150, .75, 8.0), x, y, z, .0020, 6.0); sh = min(sh, leather(w, smax(abs(ys) - .0050, .004 - x, .002), x, y, z, .0012, 5.0))
    t = -z*.80 + x*.0; sh = min(sh, leather(w, abs(t - .021 - .002*nz(x*40, y*40, 8.0)) - .0075, x, y, z, .0014, 9.0))
    return w, sh
@njit(cache=True)
def p_thigh(x, y, z):
    L = LTH; w = limb(x, y, z, L, R_TH, .96, .050, L - .050, 11.1, .010); w = smax(w, -(np.sqrt(x*x+y*y+(z-L)**2) - .0535), .004)
    ball = np.sqrt(x*x + y*y + z*z) - .0640
    sh = min(ball, leather(w, tabr(x, y, z, .020, .148, .0150, .35, 12.0), x, y, z, .0024, 9.0)); sh = min(sh, leather(w, strap(x, y, z, L - .052, .0120, 13.0), x, y, z, .0024, 11.0))
    return w, sh
@njit(cache=True)
def p_shin(x, y, z):
    L = LSH; w = limb(x, y, z, L, R_SH, .94, .026, L - .030, 17.9, .012)
    ball = np.sqrt(x*x + y*y + z*z) - .0525 + .0007 * nz(x*70, y*70, z*70)
    sh = min(ball, leather(w, strap(x, y, z, .018, .018, 14.0), x, y, z, .0026, 12.0)); sh = min(sh, leather(w, tabr(x, y, z, .010, .142, .0150, .10, 15.0), x, y, z, .0024, 13.0)); sh = min(sh, leather(w, strap(x, y, z, L - .026, .0085, 16.0), x, y, z, .0030, 14.0))
    return w, sh

# ------------------------------------------------------------------ trunk, body coordinates
W_CH = np.array([.112, .164, .192, .203, .203, .194, .177, .154, .122]); T_CH = np.array([.072, .102, .122, .131, .132, .127, .116, .101, .080]); B_CH = np.array([.062, .086, .100, .108, .111, .110, .104, .094, .078])
@njit(cache=True)
def p_chest(x, y, z):
    z0, z1 = -.236, .104; r = .040; zc = min(max(z, z0 + r), z1 - r); t = (zc - z0) / (z1 - z0); cy = -.024 + .010 * (1-t); w = tab(W_CH, t); h = tab(T_CH, t) if y > cy else tab(B_CH, t); k = 2.45
    f = (abs(x/w)**k + abs((y-cy)/h)**k) ** (1/k); q = (f - 1) * min(w, tab(B_CH, t) + (tab(T_CH, t) - tab(B_CH, t)) * ss(-.045, .045, y - cy)); d = np.sqrt(max(q + r, 0)**2 + (z - zc)**2) - r if abs(z-zc) > 1e-6 else q          # upper and lower half blend, or a step runs across the front
    d += carve(x, y, z, 1.35, 21.3); d += .0045 * np.exp(-(x/.022)**2) * ss(.10, .30, y - cy + .06) * ss(-.22, -.12, z)                    # hollow of the spine
    d = smin(d, ell(abs(x) - .092, y + .066, z + .115, .080, .070, .095) + .004, .035)                                                      # carved breast
    ys = cy + h * .50 + .010 * np.sin(z * 14)                                                                                                # the back is a separate lid: open joint all round
    if y > cy: d = smax(d, -max(abs(y - ys) - .0032 - .0006*nz(x*40, z*40, 9.0) + .0075*(1 - ss(z0 + .030, z0 + .075, z)), -d - .0085), .0022)
    ax = abs(x); so = np.sqrt((ax - SH[0])**2 + (y - SH[1])**2 + (z - SH[2])**2); d = smax(d, -(so - .0560), .007); d = smax(d, -(cone(ax, y, z, SH[0], SH[1], SH[2], EL[0], EL[1] - .02, EL[2] + .03, .0575, .0700)), .007)                            # shoulder socket
    nk = np.sqrt(x*x + (y - NK[1])**2 + (z - NK[2])**2); d = smax(d, -(nk - .0700), .004)
    wa = np.sqrt((x/1.18)**2 + (y + .030)**2 + (z - .118)**2); d = smax(d, -(wa - .0800), .004)
    # leather: cup in the shoulder socket that runs out over the chest; collar lobe round the neck; black band at the waist end
    pu = (y - SH[1] - .024)*.80 + (z - SH[2] - .010)*.60; pv = -(y - SH[1] - .024)*.60 + (z - SH[2] - .010)*.80; e1 = abs(pu) - .040 - .0020*nz(pv*60, pu*9, 5.0); e2 = abs(pv) - .034 - .0020*nz(pu*60, pv*9, 6.0); rim = smax(smax(e1, e2, .008), .125 - ax, .004)      # patch of leather nailed over the top of the socket
    cup = smax(abs(so - .0535) - .0026, d - .002, .003); s = min(cup, hide(d, rim, x, y, z, .0026, 22.0))
    an = np.arctan2(y - NK[1], x); pt = abs(((an / np.pi * 2.5 + .25) % 1.0) - .5) * 2; lobe = smax(np.sqrt(x*x + ((y - NK[1])*1.08)**2) - .080 - .024 * (1 - pt) - .0025 * nz(an*7, z*30, 2.0), z + .165, .004)                        # collar cut into five points
    s = min(s, hide(d, lobe, x, y, z, .0032, 23.0))
    s = min(s, smax(abs(nk - .0675) - .0022, d - .008, .003))
    s = min(s, leather(d, -(z - .079 - .003 * nz(x*25, y*25, 9.0)), x, y, z, .0036, 24.0))
    # pegs either side of the joint
    for q in range(4):
        pz = -.165 + q * .068
        for u in (-1.0, 1.0):
            t2 = (pz - z0) / (z1 - z0); c2 = -.024 + .010*(1-t2); h2 = tab(T_CH, t2); w2 = tab(W_CH, t2); py = c2 + h2*.5 + u*.021; px = w2 * (1 - abs((py-c2)/h2)**k) ** (1/k)
            g = np.sqrt((ax-px)**2 + (y-py)**2 + (z-pz)**2); d = min(d, max(g - .0068, d - .0030))
    return d, s
@njit(cache=True)
def p_waist(x, y, z):
    dz = z - .118; r = np.sqrt((x/1.18)**2 + (y+.030)**2); f = .0775 - .0125 * np.exp(-((z - .165)/.030)**2)
    a = np.sqrt((x/1.18)**2 + (y+.030)**2 + dz*dz) - .0770; b = np.sqrt((x/1.26)**2 + (y+.040)**2 + (z - .222)**2) - .0800; d = smin(a, b, .050)
    ang = np.arctan2(y + .03, x); d += .0024 * nz(ang*2.2, z*42, 5.0) + .0015 * np.sin(z*190 + 2.7*np.sin(ang*2) + 5.0*nz(ang*1.5, z*20, 1.0)) * np.exp(-((z-.168)/.034)**2) + .0012 * nz(x*45, y*45, z*45) + .0005 * nz(x*140, y*140, z*140)
    return 1.0, d
W_PE = np.array([.096, .128, .142, .141, .126, .090]); H_PE = np.array([.074, .092, .099, .097, .085, .062])
@njit(cache=True)
def p_pelvis(x, y, z):
    z0, z1 = .186, .372; r = .036; zc = min(max(z, z0+r), z1-r); t = (zc-z0)/(z1-z0); w = tab(W_PE, t); h = tab(H_PE, t); cy = -.040 - .020*t; k = 2.4
    f = (abs(x/w)**k + abs((y-cy)/h)**k)**(1/k); q = (f-1)*min(w, h); d = np.sqrt(max(q+r, 0)**2 + (z-zc)**2) - r if abs(z-zc) > 1e-6 else q
    d = smin(d, ell(abs(x) - .062, y + .020, z - .318, .066, .072, .062), .030); d += carve(x, y, z, 1.2, 31.7) + .0060 * np.exp(-(x/.010)**2) * ss(.25, .32, z) * ss(-.02, .03, y)
    ax = abs(x); hp = np.sqrt((ax-HIP[0])**2 + (y-HIP[1])**2 + (z-HIP[2])**2); d = smax(d, -(hp - .0690), .005); ws = np.sqrt((x/1.26)**2 + (y+.040)**2 + (z-.222)**2); d = smax(d, -(ws - .0820), .004)
    s = leather(d, z - .222 - .004 * nz(x*22, y*22, 4.0), x, y, z, .0040, 32.0); s = min(s, leather(d, hp - .0800, x, y, z, .0036, 33.0)); s = min(s, smax(abs(hp - .0665) - .0022, d - .006, .003))
    return d, s
@njit(cache=True)
def p_neck(x, y, z):                                            # gaiter: ball in the collar, tube into the skull
    a = np.sqrt((x)**2 + (y-NK[1])**2 + (z-NK[2])**2) - .0655; hx = HD[0]; hy = HD[1] - .004; hz = HD[2] - .012
    b = cone(x, y, z, NK[0], NK[1] + .004, NK[2] - .010, hx, hy, hz, .0625, .0520); d = smin(a, b, .02); t = (NK[2] - z) / (NK[2] - HD[2])
    d += .0015 * np.sin(t * 13 + 5.0 * nz(x*13, y*13, 3.0)) * ss(-.1, .35, t) * (.5 + .5*nz(x*11+4, y*11, z*11)) + .0016 * nz(x*30, y*30, z*30) + .0016 * np.exp(-((nz(x*13, y*13, z*34) + .3*nz(x*50, y*50, z*80))/.10)**2) + .0004 * nz(x*150, y*150, z*150)
    return 1.0, d

# ------------------------------------------------------------------ head: v from chin (0) to crown (1)
W_HD = np.array([.0560, .0570, .0580, .0600, .0630, .0668, .0708, .0742, .0758, .0745, .0720]); F_HD = np.array([.0840, .0845, .0845, .0850, .0865, .0890, .0920, .0945, .0950, .0925, .0885]); B_HD = np.array([.062, .0600, .0600, .0590, .0590, .0600, .0620, .0650, .0675, .0700, .0700])
NOSE = np.array([.0, .0024, .0050, .0100, .0155, .0128, .0078, .0028, .0, .0, .0]); NOSEW = np.array([.022, .0200, .0180, .0158, .0142, .0120, .0110, .0118, .014, .014, .014])      # height and half width of the ridge, chin to crown
HH = .252
@njit(cache=True)
def headbase(x, h, f):                                          # egg: the tables give the half widths once the round of an ellipse is taken out
    v = min(max(h / HH + .5, -.05), 1.05); a = tab(W_HD, v); b = tab(F_HD, v) if f > 0 else tab(B_HD, v); s = h / HH * 2; k = 2.15
    if f < 0: a *= 1 + f * 1.1; b = 1.0; f = 0.0                    # behind the face the block keeps the outline of the egg, only a little smaller
    r = (abs(x/a)**k + abs(f/b)**k) ** (2/k); return (np.sqrt(r + s*s) - 1) * min(a, b)
@njit(cache=True)
def p_head(x, y, z):
    c = np.cos(.10); s = np.sin(.10); yy = y - HC[1]; zz = z - HC[2]; h = yy*c - zz*s; f = -(zz*c + yy*s); ax = abs(x)                         # f forward, h up
    d = headbase(x, h, f)
    if f > 0:                                                                                                                                # one shallow hollow for each eye, one planed ridge for the nose that runs out towards the chin
        v = min(max(h / HH + .5, 0.0), 1.0); g = ss(.0, .035, f)
        d += g * .0064 * np.exp(-((ax - .0300)/.0150)**2 - ((h + .0130 - .10*(ax - .0315))/.0200)**2)
        w = tab(NOSEW, v); q = ax / w; d -= g * tab(NOSE, v) * np.exp(-q*q*.9)
    d = smax(d, -f - .0480, .010)                                                                                                            # the back of the head is sawn nearly flat
    d += carve(x, f, h, .42, 41.9)
    g = f + .0060 + .0006 * nz(h*20, x*20, 1.0); d = smax(d, -max(abs(g) - .0013, -d - .009), .0010)                                         # saw cut between face and back of the head
    if f < -.0060: d += .0014
    return d, 1.0

# ------------------------------------------------------------------ hand: a real hand closed round the bar, as a bare wooden one: free fingers, dark hide in the joints and round the wrist. Its two distance fields come from tools/craft/hand (CC0 MakeHuman body; wood.py)
_Z = np.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'hand_sdf.npz')); GLOVE = np.ascontiguousarray(_Z['D'], np.float32); GLO = _Z['lo'].astype(float); GH = float(_Z['h']); GN = GLOVE.shape; GAT = GLOVE.ctypes.data; GSKIN = np.ascontiguousarray(_Z['S'], np.float32); GST = GSKIN.ctypes.data
@intrinsic
def _ptr(typingctx, a):
    def codegen(ctx, b, sig, args): return b.inttoptr(args[0], ctx.get_value_type(sig.return_type))
    return signature(types.CPointer(types.float32), a), codegen
@njit                                                                                       # not cached: it holds the address of the field
def p_hand(x, y, z):
    D = carray(_ptr(GAT), GN); E = carray(_ptr(GST), GN); a = (x-GLO[0])/GH; b = (y-GLO[1])/GH; c = (z-GLO[2])/GH; a2 = min(max(a, 0.0), GN[0]-1.001); b2 = min(max(b, 0.0), GN[1]-1.001); c2 = min(max(c, 0.0), GN[2]-1.001)
    i = int(a2); j = int(b2); k = int(c2); u = a2-i; v = b2-j; w = c2-k; r = GH * np.sqrt((a-a2)**2 + (b-b2)**2 + (c-c2)**2); e = r
    for p in range(2):
        for q in range(2):
            for m in range(2): t = (u if p else 1-u) * (v if q else 1-v) * (w if m else 1-w); r += t * D[i+p, j+q, k+m]; e += t * E[i+p, j+q, k+m]
    r += .00060*nz(x*62, y*62, z*40) + .00018*nz(x*210, y*210, z*120); e += .00030*nz(x*260, y*260, z*260) + .00020*nz(x*600, y*600, z*600); bar = np.sqrt((y-BAR[1])**2 + (z-BAR[2])**2) - RB - .0002
    return smax(r, -bar, .0008), smax(e, -bar, .0008)

# ------------------------------------------------------------------ foot, relative to the ankle: toes down, sole aft
@njit(cache=True)
def p_foot(x, y, z):
    X = x - AN[0]; Y = y - AN[1]; Z = z - AN[2]
    d = cone(X, Y, Z, 0, .004, .004, 0, -.030, .018, .0310, .0300); d = smin(d, ell(X, Y - .004, Z - .040, .0300, .0330, .0300), .022)        # ankle, heel
    d = smin(d, cone(X/1.12, Y, Z*1.15, 0, -.030, .020*1.15, -.002, -.105, .0215*1.15, .0290, .0265), .020); d = smin(d, ell(X + .002, Y + .118, Z - .0240, .0420, .0340, .0210), .024)        # instep, ball
    d = smin(d, ell(X - .003, Y + .152, Z - .0245, .0350, .0290, .0135), .020)                                                                 # toe piece
    d = smax(d, -ell(X + .040, Y + .062, Z - .0560, .0330, .0400, .0215), .020)                                                                # arch, on the inner side of the sole
    d = smax(d, Z - .0560 + .16*(Y + .02)*(-1)*ss(.03, -.17, Y)*1.0, .012); d = smax(d, (Z*.35 + (-Y)*.94) - .1870, .010)                       # sole and toe are planed
    d += carve(X, Z, Y, .85, 61.7); toe = max(abs(Y + .128 + .010*X) - .0014, -d - .006); d = smax(d, -toe, .0010)         # saw line of the toe piece
    r = np.sqrt(X*X + Y*Y + Z*Z); ball = r - .0325; s = min(ball, leather(d, abs(Y*.6 - Z*.8 + .006) - .0070, X, Y, Z, .0028, 62.0))
    return d, s

# ------------------------------------------------------------------ meshing: dual grid, vertices drawn onto the surface
def used(fn, amount=1.0):
    @njit(cache=False)
    def f(x, y, z):
        w, s = fn(x, y, z)
        if w > .02 or w < -.02: return w, s
        n = nz(x*62 + 7.3, y*62, z*47); k = .0006 * ss(.62, .92, n); n = nz(x*150, y*150 + 3.1, z*95); k += .0003 * ss(.62, .90, n); w += k * amount
        if s < .025:
            w -= .0011 * np.exp(-((s - .0065) / .0040)**2); c = smax(w, .0006 - s, .0012); w = min(c, w + .0030)
        return w, s
    return f
def mesher(fn, amount=1.0):
    fn = used(fn, amount)
    @njit(parallel=True, cache=False)
    def field(o, n, h, F, R, which):
        nx, ny, n_z = n; V = np.empty((nx, ny, n_z), np.float32)
        for i in prange(nx):
            for j in range(ny):
                for k in range(n_z):
                    a, b, c = o[0]+i*h, o[1]+j*h, o[2]+k*h; q = fn(F[0,0]*a+F[0,1]*b+F[0,2]*c, F[1,0]*a+F[1,1]*b+F[1,2]*c, F[2,0]*a+F[2,1]*b+F[2,2]*c); V[i,j,k] = q[which]
        return V
    @njit(parallel=True, cache=False)
    def project(P, e, F, which, steps):
        N = np.empty_like(P); D = np.empty(len(P))
        for m in prange(len(P)):
            a, b, c = P[m]; g = np.zeros(3); v = 0.0
            for it in range(steps + 1):
                v = fn(a, b, c)[which]; g[0] = fn(a+e, b, c)[which] - fn(a-e, b, c)[which]; g[1] = fn(a, b+e, c)[which] - fn(a, b-e, c)[which]; g[2] = fn(a, b, c+e)[which] - fn(a, b, c-e)[which]
                l = np.sqrt(g[0]**2 + g[1]**2 + g[2]**2) / (2*e)
                if l < 1e-6: break
                if it < steps:
                    st = max(min(v / l, .004), -.004) * .9 / (l*2*e); a -= g[0]*st; b -= g[1]*st; c -= g[2]*st
            l = max(np.sqrt(g[0]**2 + g[1]**2 + g[2]**2), 1e-12); P[m] = (a, b, c); N[m] = g / l; D[m] = v
        return N, D
    @njit(parallel=True, cache=False)
    def value(P, which):
        D = np.empty(len(P))
        for m in prange(len(P)): D[m] = fn(P[m,0], P[m,1], P[m,2])[which]
        return D
    return field, project, value
@njit
def nets(V, o, h):
    nx, ny, n_z = V.shape; idx = -np.ones((nx-1, ny-1, n_z-1), np.int32); P = []; T = []
    for i in range(nx-1):
        for j in range(ny-1):
            for k in range(n_z-1):
                s = 0; m = 0
                for q in range(8):
                    if V[i+(q&1), j+((q>>1)&1), k+(q>>2)] < 0: m |= 1 << q
                if m == 0 or m == 255: continue
                c0 = c1 = c2 = 0.0; n = 0
                for q in range(8):
                    for ax in (1, 2, 4):
                        if q & ax: continue
                        r = q | ax; a = (m >> q) & 1; b = (m >> r) & 1
                        if a == b: continue
                        va = V[i+(q&1), j+((q>>1)&1), k+(q>>2)]; vb = V[i+(r&1), j+((r>>1)&1), k+(r>>2)]; t = va / (va - vb)
                        c0 += (q&1) + (t if ax == 1 else 0); c1 += ((q>>1)&1) + (t if ax == 2 else 0); c2 += (q>>2) + (t if ax == 4 else 0); n += 1
                idx[i,j,k] = len(P); P.append((o[0]+(i+c0/n)*h, o[1]+(j+c1/n)*h, o[2]+(k+c2/n)*h))
    for i in range(1, nx-1):
        for j in range(1, ny-1):
            for k in range(1, n_z-1):
                a = V[i,j,k] < 0
                if (V[i+1,j,k] < 0) != a:
                    q0, q1, q2, q3 = idx[i,j-1,k-1], idx[i,j,k-1], idx[i,j,k], idx[i,j-1,k]
                    if not a: q1, q3 = q3, q1
                    T.append((q0,q1,q2)); T.append((q0,q2,q3))
                if (V[i,j+1,k] < 0) != a:
                    q0, q1, q2, q3 = idx[i-1,j,k-1], idx[i-1,j,k], idx[i,j,k], idx[i,j,k-1]
                    if not a: q1, q3 = q3, q1
                    T.append((q0,q1,q2)); T.append((q0,q2,q3))
                if (V[i,j,k+1] < 0) != a:
                    q0, q1, q2, q3 = idx[i-1,j-1,k], idx[i,j-1,k], idx[i,j,k], idx[i-1,j,k]
                    if not a: q1, q3 = q3, q1
                    T.append((q0,q1,q2)); T.append((q0,q2,q3))
    return P, T

I3 = np.eye(3)
FU, FF, FT, FS = frame(SH, EL), frame(EL, WR), frame(HIP, KN), frame(KN, AN)
# name, bone key, function, local frame (rows X Y T) and origin, box in local coordinates, share of triangles, finest voxel, grain axis (X, Y, T in body space), sides
PARTS = [
    ('chest', p_chest, I3, np.zeros(3), (-.225, .225, -.16, .13, -.27, .125), .150, .0016, I3, 0), ('waist', p_waist, I3, np.zeros(3), (-.12, .12, -.14, .08, .03, .32), .035, .0022, I3, 0),
    ('pelvis', p_pelvis, I3, np.zeros(3), (-.20, .20, -.17, .10, .165, .40), .070, .0022, I3, 0), ('neck', p_neck, I3, np.zeros(3), (-.09, .09, -.09, .13, -.40, -.13), .030, .0018, I3, 0),
    ('head', p_head, I3, np.zeros(3), (-.11, .11, -.15, .17, -.52, -.26), .115, .0013, np.array([[1, 0, 0], [0, -.0998, -.995], [0, .995, -.0998]]), 0),
    ('upperArm', p_upperarm, FU, SH, (-.08, .08, -.08, .08, -.08, LUA + .03), .050, .0018, FU, 1), ('foreArm', p_forearm, FF, EL, (-.07, .07, -.07, .07, -.06, LFA + .03), .050, .0017, FF, 1),
    ('hand', p_hand, I3, np.zeros(3), (BAR[0]-.099, BAR[0]+.079, BAR[1]-.060, WR[1]+.060, BAR[2]-.066, WR[2]+.060), .110, .00060, I3, 1),
    ('thigh', p_thigh, FT, HIP, (-.10, .10, -.10, .115, -.08, LTH + .02), .050, .0022, FT, 1), ('shin', p_shin, FS, KN, (-.075, .075, -.075, .09, -.07, LSH + .03), .045, .0019, FS, 1),
    ('foot', p_foot, I3, np.zeros(3), (AN[0]-.06, AN[0]+.06, AN[1]-.20, AN[1]+.055, AN[2]-.055, AN[2]+.085), .035, .0014, np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), 1)]
TARGET = {'low': 14000, 'medium': 36000, 'high': 104000, 'ultra': 113000, 'cine': 640000}

def fbm(P, s, sd=0):
    return _fb(P, s, sd)
@njit(parallel=True)
def _fb(P, s, sd):
    R = np.empty(len(P))
    for i in prange(len(P)): R[i] = nz(P[i,0]*s+sd, P[i,1]*s, P[i,2]*s)*.6 + nz(P[i,0]*s*2.1, P[i,1]*s*2.1+sd, P[i,2]*s*2.1)*.3 + nz(P[i,0]*s*4.3, P[i,1]*s*4.3, P[i,2]*s*4.3+sd)*.15
    return R
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))

def merge(lv, new):          # keep the other parts of the file as they are, byte for byte
    raw = gzip.decompress(open(f'{OUT}/pilot-{lv}.bin', 'rb').read()); n = struct.unpack('<I', raw[:4])[0]; old = json.loads(raw[4:4+n]); at = 4 + n; H, B = [], []
    for h in old:
        parts = []
        for size in (h['nv']*6, h['nv']*3, h['nv']*4, h['nt']*(12 if h['wide'] else 6)): parts.append(raw[at:at+size]); at += size + (-size % 4)
        if h['part'] not in ONLY: H.append(h); B.append(parts)
    assert at == len(raw); new[0][:0] = H; new[1][:0] = B
def main():
    os.makedirs(OUT, exist_ok=True); out = {l: ([], []) for l in LEVELS}; cineH = 'cine' in LEVELS; tot = {l: 0 for l in LEVELS}
    handAt = mesher(p_hand)[2]
    for name, fn, F, org, box, share, hf, G, sides in PARTS:
        if ONLY and name not in ONLY: continue
        field, project, value = mesher(fn, .35 if name == 'head' else .6 if name == 'chest' else 1.0); h = hf if cineH else hf * 1.5; b = np.array(box, float); lo, hi = b[::2], b[1::2]; n = tuple(int(x) for x in np.ceil((hi-lo)/h) + 1); meshes = []
        for which, layer in ((0, WOOD), (1, WRITE_LEATHER)):
            V = field(lo, n, h, I3, np.zeros(3), which)
            if not (V < 0).any(): continue
            P, T = nets(V, lo, h); P = np.array(P); T = np.array(T, np.int32); del V
            keep = np.ones(len(P), bool)
            meshes.append((which, layer, P, T))
        areas = [np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]], P[T[:,2]]-P[T[:,0]]), axis=1).sum()/2 for _, _, P, T in meshes]
        for lv in LEVELS:
            for (which, layer, P0, T0), ar in zip(meshes, areas):
                # drop what the other material hides: leather inside wood, wood under leather
                other = value(P0, 1 - which); thr = -.0030 if which == 0 else -.0012; vis = other > thr; T = T0[vis[T0].any(1)]; used = np.unique(T); mp = -np.ones(len(P0), np.int64); mp[used] = np.arange(len(used)); P = P0[used].copy(); T = mp[T]
                area = np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]], P[T[:,2]]-P[T[:,0]]), axis=1).sum()/2; w = area * (1.0 if which == 0 else .75)
                want = int(TARGET[lv] * share * w / sum(a * (1.0 if m[0] == 0 else .75) for m, a in zip(meshes, areas)) * 1.25)
                project(P, h*.35, I3, which, 3)
                if len(T) > want * 1.05: P, T = fast_simplification.simplify(P.astype(np.float32), T.astype(np.int32), target_count=want, agg=3.0); P = P.astype(float)
                e = {'low': .0022, 'medium': .0016, 'high': .0011, 'ultra': .0008, 'cine': .0004}[lv]; Nn, D = project(P, e, I3, which, 2)
                fnm = np.cross(P[T[:,1]]-P[T[:,0]], P[T[:,2]]-P[T[:,0]]); flip = (fnm * Nn[T].mean(1)).sum(1) < 0; 
                if flip.mean() > .5: T = T[:, ::-1]
                T = T[np.linalg.norm(fnm, axis=1) > 1e-12]
                # shade: hollows hold dirt, edges are rubbed pale, wood is dirty where leather touches it
                ao = np.ones(len(P)); q = P.copy()
                for s_, k_ in ((.004, .30), (.010, .28), (.024, .24), (.050, .14)): dd = np.minimum(value(P + Nn*s_, 0), value(P + Nn*s_, 1)); ao -= k_ * np.clip(1 - dd/s_, 0, 1)
                ao = np.clip(ao, .22, 1); dO = value(P, 1 - which); cur = np.clip((value(P + Nn*.003, which) + value(P - Nn*.003, which)) / .003, -1, 1); big = fbm(P, 14, share*100); fine = fbm(P, 60, share*300)
                if which == 0:
                    dirt = 1 - .38 * (1 - sm(.0, .017, dO + .004*fine)) if dO.min() < .5 else np.ones(len(P)); tone = (1 + .07*big + .045*fine) * dirt * (1 - .20*sm(.55, 1.1, 1 - ao + .25*fine)); hand = fbm(P, 22, share*700); tone = tone * (1 + .30*sm(.20, .70, -cur + .20*fine)) * (1 - .30*sm(.18, .55, hand)) * (1 - .35*sm(.25, .8, cur)); c = np.stack([tone, tone*(1 - .010*big), tone*(1 - .030*big)], 1)
                    if name == 'head': c *= np.where((-(P[:,2]-HC[2])*np.cos(.1) - (P[:,1]-HC[1])*np.sin(.1)) < -.0062, .55, 1.0)[:, None]
                    if name == 'foreArm': dh = handAt(P @ F + org, 1); c *= (1 - .45*sm(.0050, .0005, dh + .0015*fine) - .14*sm(.045, .004, dh + .012*fine + .010*big))[:, None]          # dirt and a dark line where the band sits
                    if name == 'hand': near = np.hypot(P[:,1]-BAR[1], P[:,2]-BAR[2]) - RB; c *= (1 - .34*sm(.011, .001, near + .005*fine + .003*big))[:, None]          # grip
                    if name == 'foot': c *= (1 - .35*sm(-.12, -.18, P[:,1]-AN[1] + .02*fine))[:, None]
                else:
                    rub = sm(.10, .55, -cur + .25*fine); tone = (.86 + .20*big + .12*fine) + .80*rub*rub; c = np.stack([tone*1.0, tone*.985, tone*.96], 1)
                for s in ((1, -1) if sides else (1,)):
                    Q = P @ F if F is not I3 else P.copy(); Q = Q + org; Mn = Nn @ F if F is not I3 else Nn.copy(); fr = G.copy(); o = org if name in ('upperArm', 'foreArm', 'thigh', 'shin') else (HC if name == 'head' else AN if name == 'foot' else WR if name == 'hand' else np.zeros(3)); o = o.copy(); t = T
                    cs = c
                    if sides:                                    # each side gets its own wobble, knocks and dirt
                        q0 = 311.0 if s > 0 else 733.0; amp = (.0011 if name != 'hand' else .0006) * (1.0 if which == 0 else .6); wob = lambda X: _fb(X, 26, q0) + .5*_fb(X, 71, q0 + 9); g0 = wob(P); hh = .0015; gr = np.stack([(wob(P + np.eye(3)[a]*hh) - g0) / hh for a in range(3)], 1) * amp; gt = gr - Nn * (gr*Nn).sum(1, keepdims=True); m2 = Nn - gt; m2 /= np.linalg.norm(m2, axis=1, keepdims=True)
                        P2 = P + Nn * (g0 * amp)[:, None]; Q = (P2 @ F if F is not I3 else P2.copy()) + org; Mn = m2 @ F if F is not I3 else m2.copy(); g1 = _fb(P, 9, q0 + 40); cs = c * (1 + .16*g1 - .22*sm(.15, .5, _fb(P, 19, q0 + 80)))[:, None]
                    if s < 0: Q[:,0] *= -1; Mn[:,0] *= -1; fr = fr * np.array([-1, 1, 1]); o[0] *= -1; t = T[:, ::-1]
                    lo_, hi_ = Q.min(0), Q.max(0); q16 = np.round((Q - lo_) / np.maximum(hi_ - lo_, 1e-9) * 65535).astype('<u2'); col = np.clip(np.concatenate([cs * .5, ao[:, None]], 1) * 255, 0, 255).astype('u1'); it = '<u2' if len(Q) < 65536 else '<u4'
                    hd = dict(part=name, side=0 if s > 0 else 1, layer=layer, nv=len(Q), nt=len(t), lo=lo_.tolist(), hi=hi_.tolist(), frame=fr.tolist(), origin=o.tolist(), wide=int(it == '<u4'), seed=round(share*37 + s*.31, 3))
                    # triangles in strip-like order help the zip: sort by lowest index
                    t = np.array(t); r = np.argmin(t, 1); t = np.stack([t[np.arange(len(t)), (r+k) % 3] for k in range(3)], 1); t = t[np.lexsort((t[:,1], t[:,0]))]
                    out[lv][0].append(hd); out[lv][1].append([q16.T.tobytes(), np.round(Mn*127).astype('i1').T.tobytes(), col.T.tobytes(), t.T.astype(it).tobytes()]); tot[lv] += len(t)
        print(name, 'voxel %.2f mm' % (h*1000), [len(m[3]) for m in meshes], tot, flush=True)
    for lv in LEVELS:
        if ONLY: merge(lv, out[lv])
        hd = json.dumps(out[lv][0], separators=(',', ':')).encode(); hd += b' ' * (-len(hd) % 4); body = b''
        for x in out[lv][1]:
            for y in x: body += y + b'\0' * (-len(y) % 4)
        raw = struct.pack('<I', len(hd)) + hd + body; f = f'{OUT}/pilot-{lv}.bin'; open(f + '.part', 'wb').write(gzip.compress(raw, 9, mtime=0)); os.replace(f + '.part', f); print(lv, tot[lv], 'triangles', os.path.getsize(f)//1024, 'KB')
main()
