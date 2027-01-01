"""The mule in full detail, for close views in Unreal: bone, muscle, tendon and skin modelled one by one, then a coat of real strands (fur.py). Measures of a pack mule of 1.35 m at the withers; built at the size of beast.horse and brought to scale at the end, so that skeleton, gaits, saddle and load of beast.py fit.
Own work from general knowledge of anatomy; no model and no scan of anybody else."""
import numpy as np; import beast as B; from beast import Clay, largest, nz, sm, spl, vnoise
from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter, map_coordinates
SC = .913; EAR = (.050, 1.765, .990)
def skin(c, rad, keep=.14):
    """the hide: spans the hollows between muscles and tendons that are narrower than about two rad, and lets a little of them show. rad: a number for each cell, in metres"""
    from scipy.ndimage import distance_transform_edt as edt; h = c.h; F = np.concatenate([c.F[:0:-1], c.F], 0); R = np.concatenate([rad[:0:-1], rad], 0) if np.ndim(rad) else rad
    ins = F < 0; d = (edt(~ins) - .5 * ~ins) * h; d = np.where(np.abs(F) < 1.5 * h, F, np.where(ins, -1, d)); big = d < R; q = (edt(big) - .5 * big) * h; G = R - np.where(big, np.maximum(q, 0), 0); near = np.abs(d - R) < 1.5 * h; G = np.where(d < R + 3 * h, G, c.F.max()).astype(np.float32); G = np.minimum(gaussian_filter(G, 1.)[c.n[0] - 1:], .3); m = np.minimum(c.F, G); c.F = np.where(c.F > 0, (1 - keep) * m + keep * c.F, c.F).astype(np.float32)
def pieces(c):
    T, E = c.tube, c.ell
    # trunk: deep chest, straight back, belly drawn up a little to the flank
    T([(0, 1.215, -.745, .050, .07, .11), (0, 1.195, -.67, .125, .175, .18), (0, 1.175, -.52, .186, .255, .225), (0, 1.145, -.32, .200, .272, .250), (0, 1.110, -.10, .228, .288, .305), (0, 1.095, .12, .236, .305, .325), (0, 1.100, .30, .212, .318, .322), (0, 1.110, .46, .172, .285, .285), (0, 1.105, .60, .118, .200, .200), (0, 1.100, .67, .05, .1, .1)], .04, p=2.2)
    T([(0, 1.400, .16, .020, .030), (0, 1.428, .29, .026, .044), (0, 1.422, .42, .028, .048), (0, 1.395, .55, .032, .05)], .07)          # withers, low in a mule
    T([(0, 1.412, -.56, .035, .03), (0, 1.408, -.40, .040, .03), (0, 1.392, -.20, .034, .022), (0, 1.386, .05, .030, .02)], .06); T([(.055, 1.392, -.34, .046, .036), (.060, 1.380, -.10, .046, .032), (.058, 1.375, .12, .040, .03)], .05)          # spine, and the long muscle beside it
    # neck
    T([(0, 1.13, .46, .134, .28, .26), (0, 1.240, .60, .118, .225, .245), (0, 1.380, .720, .098, .190, .210), (0, 1.520, .825, .082, .155, .176), (0, 1.645, .905, .070, .120, .146), (0, 1.730, .970, .058, .078, .11)], .05, p=2.)
    T([(.030, 1.36, .50, .040), (.040, 1.50, .665, .034), (.036, 1.63, .80, .028), (.030, 1.735, .915, .022)], .035)          # splenius under the crest
    T([(.100, 1.06, .655, .050), (.092, 1.20, .735, .046), (.070, 1.36, .825, .036), (.060, 1.50, .905, .029), (.055, 1.62, .975, .022)], .045)          # arm-head muscle, from shoulder to jaw
    T([(.030, 1.04, .700, .030), (.032, 1.24, .835, .025), (.030, 1.42, .940, .022), (.032, 1.56, 1.015, .02)], .045); T([(0, 1.06, .720, .030), (0, 1.25, .855, .028), (0, 1.44, .960, .026), (0, 1.585, 1.03, .024)], .045)          # breast-head muscle, windpipe
        # shoulder
    T([(.060, 1.395, .345, .030, .022), (.098, 1.27, .440, .044, .030), (.130, 1.14, .548, .044, .034), (.122, 1.060, .580, .040, .034)], .045, side=(0, .5, .8)); T([(.070, 1.375, .250, .040, .020), (.112, 1.25, .340, .050, .028), (.136, 1.12, .465, .040, .030)], .040, side=(0, .5, .8))          # the two muscles on the blade with its spine between them
    T([(.108, 1.235, .225, .034), (.146, 1.10, .300, .060), (.155, .985, .355, .050), (.143, .910, .376, .034)], .040); T([(.138, 1.085, .490, .030), (.152, 1.010, .440, .042), (.150, .930, .400, .032)], .040)          # long and side head of the triceps
    E((.108, 1.050, .575), (.058, .085, .060), .075); E((.056, 1.025, .610), (.062, .105, .062), .075); E((.075, .940, .545), (.060, .085, .075), .075); FUR1 = ([(0, 1.12, .745, .006), (0, 1.02, .722, .009), (0, .93, .668, .008)], .03)          # point of the shoulder, breast muscles and the furrow between them
    E((.138, .905, .366), (.024, .034, .028), .030)          # elbow
    # foreleg: bone, the muscle in front, the one outside and the flexors, then tendons
    X = .131
    T([(.118, 1.03, .470, .060, .075, .080), (.126, .965, .440, .056, .068, .072), (X, .900, .425, .050, .060, .062), (X, .780, .430, .038, .044, .046), (X, .640, .440, .029, .032, .034), (X, .545, .448, .029, .030, .030)], .035)
    T([(X + .010, .885, .462, .026), (X + .010, .800, .476, .031), (X + .004, .700, .472, .022), (X, .600, .472, .011), (X, .520, .480, .009)], .012); T([(X + .038, .880, .425, .020), (X + .036, .790, .432, .024), (X + .025, .690, .440, .016), (X + .022, .580, .445, .008)], .010); T([(X + .026, .890, .372, .026), (X + .022, .790, .384, .029), (X + .010, .690, .402, .021), (X + .006, .590, .412, .010)], .012); T([(X - .030, .880, .400, .030), (X - .024, .780, .410, .028), (X - .010, .660, .422, .018)], .016)
    E((X, .492, .456), (.036, .046, .034), .014); E((X, .458, .458), (.033, .020, .032), .010); E((X + .018, .508, .470), (.016, .016, .014), .010); E((X - .018, .508, .468), (.016, .016, .014), .010); T([(X + .006, .545, .414, .010), (X + .008, .505, .404, .014), (X + .004, .470, .412, .009)], .012)          # knee: two rows of bones, and the pea bone behind
    T([(X, .440, .458, .0255, .024), (X, .380, .456, .0205, .020), (X, .280, .455, .0200, .0195), (X, .205, .455, .0240, .021)], .008); T([(X, .450, .418, .012, .015), (X, .380, .413, .0105, .013), (X, .290, .411, .0105, .013), (X, .215, .409, .013, .015)], .007); [T([(X + e * .014, .430, .438, .007), (X + e * .013, .330, .434, .0045), (X + e * .012, .235, .430, .006)], .006) for e in (1, -1)]          # cannon, tendons, suspensory and splint bones
    # hind quarters
    E((.110, 1.245, -.430), (.090, .125, .190), .05, ax=(0, 1, .25)); T([(.150, 1.318, -.300, .024), (.172, 1.300, -.318, .022)], .035); T([(.168, 1.285, -.320, .030), (.172, 1.130, -.350, .038), (.155, .985, -.375, .036), (.140, .915, -.385, .028)], .030)          # croup, hip bone, the band from hip to stifle
    T([(.085, 1.290, -.600, .040), (.140, 1.170, -.590, .068), (.158, 1.030, -.545, .070), (.150, .910, -.500, .050), (.140, .830, -.500, .030)], .045); T([(.060, 1.265, -.700, .030), (.096, 1.120, -.715, .046), (.112, .970, -.690, .046), (.120, .840, -.640, .030), (.124, .760, -.610, .016)], .035); T([(.035, 1.20, -.735, .032), (.055, 1.06, -.720, .048), (.066, .93, -.680, .044), (.085, .83, -.610, .026)], .035); E((.120, 1.010, -.430), (.075, .190, .115), .04, ax=(0, 1, -.35))          # biceps of the thigh, the two hams and the furrows between them, the big muscle in front
    E((.138, .895, -.368), (.032, .040, .030), .022); E((.226, 1.190, -.235), (.030, .080, .050), .07, cut=True)          # knee cap, hollow of the flank
    Y = .124
    T([(Y + .006, .860, -.430, .046, .054, .060), (Y + .003, .760, -.505, .034, .036, .040), (Y, .665, -.585, .026, .028, .028), (Y, .610, -.635, .025, .026, .026)], .018); T([(Y + .020, .875, -.395, .026), (Y + .022, .780, -.455, .029), (Y + .012, .690, -.540, .018), (Y + .004, .620, -.610, .010)], .012); T([(Y + .014, .870, -.500, .034), (Y + .010, .800, -.555, .032), (Y + .004, .735, -.612, .018)], .018); T([(Y + .002, .800, -.580, .016), (Y, .720, -.650, .0095), (Y, .650, -.704, .010), (Y, .622, -.716, .013)], .010); T([(Y, .790, -.555, .014, .034), (Y, .730, -.610, .011, .036), (Y, .670, -.660, .010, .036)], .014)          # gaskin: skin between bone and great tendon; shin bone, muscle in front, calf, the great tendon
    T([(Y, .628, -.712, .015, .016), (Y, .590, -.700, .017, .020), (Y, .540, -.688, .016, .018)], .010); E((Y, .588, -.655), (.033, .045, .034), .014); E((Y + .004, .545, -.655), (.031, .030, .030), .012); E((Y - .020, .565, -.645), (.016, .028, .020), .012)          # hock
    T([(Y, .520, -.650, .0265, .026), (Y, .440, -.650, .0215, .0215), (Y, .320, -.650, .0210, .021), (Y, .215, -.651, .0250, .022)], .008); T([(Y, .530, -.690, .012, .014), (Y, .440, -.694, .0105, .013), (Y, .320, -.694, .0105, .0135), (Y, .225, -.694, .013, .015)], .007); [T([(Y + e * .014, .500, -.668, .007), (Y + e * .013, .380, -.671, .0045), (Y + e * .012, .255, -.673, .006)], .006) for e in (1, -1)]
    # fetlock, pastern, hoof: steep and narrow, the hoof of a mule
    for x, z, b, hx in ((X, .452, .405, .53), (Y, -.652, -.700, -.572)):
        E((x, .178, z + .004), (.029, .030, .027), .012); E((x + .012, .172, b + .022), (.013, .020, .015), .010); E((x - .012, .172, b + .022), (.013, .020, .015), .010); E((x, .158, b + .012), (.012, .016, .010), .010)
        T([(x, .160, z + .008, .024, .022, .024), (x, .128, z + .030, .0215, .020, .024), (x, .100, z + .050, .026, .024, .028)], .010); [E((x + e * .017, .078, z + .012), (.016, .022, .016), .008) for e in (1, -1)]
        T([(x, .092, z + .050, .0300, .030, .034), (x, .084, z + .053, .0325, .033, .036), (x, .045, z + .062, .0365, .040, .042), (x, .004, z + .072, .0410, .047, .047)], .005, p=2.25); T([(x, .0935, z + .050, .0315, .0315, .035), (x, .088, z + .052, .0330, .0335, .037)], .004, p=2.2)
    # dock of the tail, lying close
    T([(0, 1.375, -.540, .050, .030), (0, 1.362, -.640, .036, .030), (0, 1.318, -.712, .027, .026), (0, 1.22, -.752, .021, .020), (0, 1.11, -.768, .016, .015), (0, 1.03, -.772, .009, .009)], .045)
    # head: long, straight, heavy in the jaw
    T([(0, 1.772, .985, .046, .040, .070), (0, 1.740, 1.030, .072, .052, .095), (0, 1.680, 1.080, .080, .054, .125), (0, 1.600, 1.135, .069, .054, .125), (0, 1.510, 1.187, .050, .050, .092), (0, 1.425, 1.235, .042, .046, .066), (0, 1.350, 1.277, .043, .044, .054), (0, 1.292, 1.308, .042, .038, .048), (0, 1.262, 1.322, .028, .028, .032)], .022, p=2.5)
    E((.046, 1.612, 1.035), (.030, .092, .084), .040, ax=(0, 1, -.42)); T([(.050, 1.690, .985, .018), (.052, 1.610, .965, .016), (.044, 1.540, 1.000, .015), (.034, 1.460, 1.095, .013), (.024, 1.370, 1.190, .012)], .035)          # chewing muscle, edge of the jaw
    T([(.056, 1.690, 1.045, .012), (.067, 1.655, 1.080, .013), (.066, 1.620, 1.110, .013), (.055, 1.565, 1.130, .012), (.040, 1.500, 1.160, .010), (.028, 1.450, 1.190, .008)], .050)          # cheek arch running out as a ridge
    T([(.056, 1.708, 1.092, .014), (.072, 1.692, 1.108, .015), (.078, 1.668, 1.124, .012)], .034); E((.082, 1.726, 1.060), (.018, .024, .020), .024, cut=True); T([(.026, 1.66, 1.110, .012), (.024, 1.60, 1.150, .012), (.022, 1.50, 1.205, .012), (.020, 1.42, 1.248, .011), (.016, 1.345, 1.295, .009)], .018)          # brow, hollow above the eye, edge of the nose bone
    E((.060, 1.490, 1.180), (.012, .060, .022), .050, ax=(0, 1, -.5), cut=True)          # hollow of the cheek before the teeth
    E((.046, 1.772, .992), (.030, .030, .034), .020)          # root of the ear
    return FUR1
def openings(c, FUR1):
    """what the hide does not span: furrow of the breast, groove of the vein, nostrils, mouth, sockets"""
    T, E = c.tube, c.ell; T(*FUR1, cut=True); T([(.088, 1.14, .740, .012), (.078, 1.32, .842, .011), (.066, 1.50, .942, .009)], .050, cut=True)
    # muzzle: broad and soft; the nostril a slanting drop with a thin wing, the upper lip longer than the lower, a full chin
    E((0, 1.276, 1.326), (.041, .034, .028), .030); E((.024, 1.322, 1.312), (.024, .040, .030), .030); E((0, 1.240, 1.296), (.031, .017, .028), .014); E((0, 1.252, 1.270), (.024, .017, .022), .034)
    T([(.0385, 1.352, 1.318, .0060), (.0470, 1.334, 1.322, .0068), (.0490, 1.312, 1.326, .0062), (.0425, 1.296, 1.333, .0052)], .016); T([(.0265, 1.350, 1.334, .0050), (.0250, 1.328, 1.346, .0058), (.0285, 1.304, 1.350, .0050)], .016)          # outer and inner wing
    T([(.0330, 1.346, 1.336, .0045), (.0365, 1.330, 1.343, .0085), (.0375, 1.314, 1.347, .0078), (.0370, 1.303, 1.349, .0040)], .005, cut=True); T([(.0365, 1.326, 1.338, .0085), (.030, 1.334, 1.312, .0080), (.022, 1.348, 1.280, .006)], .005, cut=True)          # opening, and the way in
    T([(.054, 1.300, 1.240, .0022), (.0465, 1.274, 1.272, .0030), (.036, 1.256, 1.306, .0030), (.018, 1.248, 1.328, .0030), (0, 1.246, 1.334, .0030)], .005, cut=True)          # the mouth
    E((.0865, 1.6645, 1.1115), (.022, .0190, .0250), .006, ax=(0, 1, -.35), cut=True)          # socket; the lids are a mesh of their own
def field(lo, hi, h):
    c = Clay(lo, hi, h); g = pieces(c); y = np.arange(c.n[1]) * h + c.lo[1]; z = np.arange(c.n[2]) * h + c.lo[2]; Y, Z = np.meshgrid(y, z, indexing='ij'); hd = sm(-.03, .03, Z - (1.02 + (1.62 - Y) * .30)) * sm(1.15, 1.25, Y); R = np.interp(Y, [0, .11, .16, .50, .80, .95], [.002, .005, .018, .022, .036, .060]) * (1 - hd) + .020 * hd; skin(c, np.broadcast_to(R[None], tuple(c.n)).astype(np.float32)); c.F = c.F * (1 - hd[None]) + gaussian_filter(c.F, 1.1) * hd[None]; openings(c, g); c.F = np.maximum(c.F, (-(np.arange(c.n[1]) * h + c.lo[1]))[None, :, None].astype(np.float32)); return c
def finer(V, T, N, c, w):
    """the points of a region are doubled and laid on a field with a smaller grid. w: 0..1 for a point, how much the fine field counts"""
    f = (w(V)[T] > 0).any(1); A = T[f]; E = np.sort(np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]]), 1); u, iv = np.unique(E, axis=0, return_inverse=True); m = len(A); iv = iv.ravel() + len(V); a, b, d = iv[:m], iv[m:2 * m], iv[2 * m:]; new = np.concatenate([np.stack(q, 1) for q in ((A[:, 0], a, d), (a, A[:, 1], b), (d, b, A[:, 2]), (a, b, d))]); rest = T[~f]; id_ = dict(zip(map(tuple, u.tolist()), range(len(V), len(V) + len(u)))); ex = []          # the neighbours outside are cut in two where an edge was halved
    for t in rest:
        h_ = [id_.get((min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3]))) for i in range(3)]; k = sum(x is not None for x in h_)
        if not k: ex.append(t); continue
        p = []; [p.extend([t[i]] + ([h_[i]] if h_[i] is not None else [])) for i in range(3)]; s = next(i for i in range(len(p)) if p[i] not in t) if k else 0; p = p[s:] + p[:s]; ex += [[p[0], p[i], p[i + 1]] for i in range(1, len(p) - 1)]
    V = np.r_[V, V[u].mean(1)]; N = np.r_[N, nz(N[u].mean(1))]; T = np.r_[new, np.array(ex)]; g = np.stack(np.gradient(c.F, c.h), -1); sg = np.where(V[:, 0] < 0, -1, 1); k = w(V); i = np.where(k > 0)[0]; P = V[i] * np.c_[sg[i], np.ones((len(i), 2))]; Q = P.copy(); at = lambda P, H: map_coordinates(H, ((P - c.lo) / c.h).T, order=1, mode='nearest')
    for _ in range(6): n = np.stack([at(Q, g[..., q]) for q in range(3)], 1); st = n * (at(Q, c.F) / np.maximum((n * n).sum(1), .25))[:, None]; Q = Q - st * np.minimum(1, .006 / (np.linalg.norm(st, axis=1, keepdims=True) + 1e-9)) * .8; Q[:, 0] = np.maximum(Q[:, 0], 0)
    far = np.linalg.norm(Q - P, axis=1) > .025; Q[far] = P[far]; n = nz(np.stack([at(Q, g[..., q]) for q in range(3)], 1)); V[i] += (Q - P) * k[i, None] * np.c_[sg[i], np.ones((len(i), 2))]; return V, T, N
def surface(V, T): g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, q], g) for q in range(3)]; return nz(N)
def body(h=.005, hf=.0026):
    """-> points, triangles, normals, skeleton"""
    V, T, N = largest(*field((0, -.02, -1.0), (.36, 1.95, 1.48), h).mesh(.7)); X, Y = .131, .124
    for lo, hi, w in (((0, 1.14, .90), (.16, 1.86, 1.44), lambda P: sm(0, .05, P[:, 2] - (1.00 + (1.62 - P[:, 1]) * .42)) * sm(1.18, 1.21, P[:, 1])), ((.03, -.02, .30), (.24, .92, .68), lambda P: sm(.86, .78, P[:, 1]) * (P[:, 2] > 0)), ((.03, -.02, -.82), (.24, .86, -.42), lambda P: sm(.78, .68, P[:, 1]) * (P[:, 2] < 0) * (np.abs(P[:, 0]) > .05))): V, T, N = finer(V, T, N, field(lo, hi, hf), w)
    return V, T, surface(V, T), B.horse_bones(X, Y)
def details(V, N, seed=5):
    """what skin and breath add: ribs, veins, wrinkles; moves the points along their normals"""
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; d = vnoise(V, 5, seed) * .0030 + vnoise(V, 17, seed + 1) * .0010
    u = z + (1.2 - y) * .30; rib = sm(-.34, -.20, z) * sm(.24, .10, z) * sm(.86, .96, y) * sm(1.34, 1.22, y); d += rib * .0013 * np.sin(u * 2 * np.pi / .058 + .8 * np.sin(z * 9)) * (.6 + .4 * vnoise(V, 3, 9))
    for P, r, a in (([(.060, 1.50, 1.185), (.066, 1.43, 1.20), (.045, 1.39, 1.25)], .0035, .0022), ([(.058, 1.55, 1.15), (.060, 1.47, 1.14), (.050, 1.40, 1.19)], .003, .0016), ([(.20, 1.00, .10), (.185, .93, .22), (.15, .905, .32)], .005, .0024), ([(.155, .86, .42), (.100, .74, .425), (.105, .62, .43)], .0035, .0018), ([(.090, .80, -.44), (.095, .69, -.56), (.100, .60, -.62)], .0035, .0018)):
        q = spl(P, 60) + vnoise(spl(P, 60), 30, 3)[:, None] * .004; r_ = cKDTree(q).query(np.c_[x, y, z])[0]; d += a * np.exp(-(r_ / r) ** 2)
    w = np.exp(-(((y - 1.63) / .09) ** 2 + ((z - .955) / .05) ** 2)); d += w * .0006 * np.sin((y * .8 + z * .6 + .016 * vnoise(V, 7, 12)) * 2 * np.pi / .027) * (.5 + .9 * vnoise(V, 9, 13))          # folds of the throat
    w = np.exp(-(((y - .915) / .05) ** 2 + ((z - .44) / .06) ** 2)) * sm(.07, .11, x); d += w * .0007 * np.sin((y - z * .4 + .014 * vnoise(V, 8, 14)) * 2 * np.pi / .021) * (.5 + .9 * vnoise(V, 11, 15)); w = sm(1.33, 1.29, y) * (z > 1.2); d += w * .0007 * vnoise(V, 90, 4); d += np.exp(-((y - 1.70) / .014) ** 2) * (z > 1.06) * (x > .05) * .0012 * np.sin(y * 2 * np.pi / .006)
    d *= sm(.085, .10, y); return V + N * d[:, None]
def ears(h=1.):
    """long ears: a cartilage rolled to a tube at the root, a leaf above, the edge turned in, the tip a little inward; the opening looks out and ahead. [(points, triangles, normals, (height 0..1, inside))]"""
    o = []
    for e, tilt, turn in ((1, .20, .15), (-1, .26, -.12)):
        b = np.array([e * EAR[0], EAR[1], EAR[2]]); L = .285; n, m = 44, 29; u = np.linspace(0, 1, n); ax = np.stack([e * (tilt * u * L - .055 * L * u ** 3), L * u * 1.07 - .022, (-.10 - .05 * u) * L * u + .004 * (1 - u)], 1) + b; A = nz(np.gradient(ax, axis=0)); op = nz(np.array([e * (.55 + turn), .0, .85])); O = nz(op - A * (A @ op)[:, None]); S = np.cross(A, O); wd = np.interp(u, [0, .08, .2, .35, .5, .65, .8, .92, 1], [.0215, .0225, .030, .0385, .0410, .0385, .0300, .0165, .0025]); half = np.interp(u, [0, .1, .25, .5, .8, 1], [2.9, 2.6, 2.05, 1.60, 1.30, 1.1]); X = []
        for i in range(n):
            a = np.linspace(-1, 1, m); an = a * half[i]; r = wd[i] / np.sin(min(half[i], np.pi / 2)); edge = np.abs(a) ** 8 * .10 * wd[i]; X.append(ax[i] + np.outer(np.sin(an) * r * (1 - .03 * np.abs(a) ** 6), S[i]) + np.outer(-np.cos(an) * r + (r * .55 if half[i] > 1.9 else r * np.interp(half[i], [1.1, 1.9], [.85, .55])) + edge, O[i]))
        X = np.concatenate(X); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = (i * m + j).ravel(); T = np.concatenate([np.stack([k, k + 1, k + m], 1), np.stack([k + 1, k + m + 1, k + m], 1)]); g = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); Nn = np.zeros_like(X); [np.add.at(Nn, T[:, q], g) for q in range(3)]; Nn = nz(Nn); back = -(Nn * np.repeat(O, m, 0)).sum(1).mean(); Nn, T = (Nn, T) if back > 0 else (-Nn, T[:, ::-1]); th = .0020 + .0012 * (1 - np.repeat(u, m)); q = m * n
        rim = np.r_[np.arange(n) * m, (n - 1) * m + np.arange(1, m), (np.arange(n - 1)[::-1] + 1) * m - 1 + 0]; R = np.concatenate([np.stack([rim[:-1], rim[1:], rim[:-1] + q], 1), np.stack([rim[1:], rim[1:] + q, rim[:-1] + q], 1)]); V = np.r_[X + Nn * th[:, None], X - Nn * th[:, None]]; F = np.r_[T, T[:, ::-1] + q, R]; V = V + np.r_[Nn, Nn] * (vnoise(V, 40, 6 + e)[:, None] * .0008); o.append((V, F, np.r_[Nn, -Nn], np.c_[np.tile(np.repeat(u, m), 2), np.r_[np.zeros(q), np.ones(q)], np.tile(np.tile(np.abs(np.linspace(-1, 1, m)), n), 2)]))
    return o
EYE = [(np.array([e * .0650, 1.6645, 1.1080]), .0215, nz(np.array([e * 1., .06, .34]))) for e in (1, -1)]
def lids(V, N, e, n=72, m=15):
    """eyelids round one eye: from the wet edge over the ball out into the skin of the head. (points, triangles, normals, (0 edge .. 1 skin, angle))"""
    c, r, f = EYE[e]; sg = 1 if e == 0 else -1; up = nz(np.array([0, 1., -.30]) - f * (np.array([0, 1., -.30]) @ f)); s = np.cross(up, f); s = s * np.sign(s[2]); a = np.linspace(0, 2 * np.pi, n, endpoint=False); tr = cKDTree(V); rows = []
    ux = np.cos(a) * .0205; uy = np.where(np.sin(a) > 0, np.sin(a) * .0135 * (1 + .18 * np.cos(a)), np.sin(a) * .0098 * (1 - .15 * np.cos(a))); uy = uy - .0035 * np.cos(a) * np.abs(np.cos(a)) ; ux = ux + np.where(np.cos(a) > .9, .0028 * (np.cos(a) - .9) / .1, 0)          # almond, the inner corner lower and drawn out
    def onball(x, y, k): d = np.sqrt(np.maximum((r * k) ** 2 - x ** 2 - y ** 2, (r * .25) ** 2)); return c + x[:, None] * s + y[:, None] * up + d[:, None] * f
    ed = onball(ux * .97, uy * .95, 1.00); rim = onball(ux, uy, 1.075); q = onball(ux * 1.75, uy * 2.3, 1.05); _, i = tr.query(q + f * .004); hh = (V[i] - q) @ f; hh = np.real(np.fft.ifft(np.fft.fft(hh) * (np.abs(np.fft.fftfreq(n, 1 / n)) < 4))); out = q + f * (hh - .0012)[:, None]          # down to the head, its edge smooth and just under the skin
    for j in range(m):
        t = j / (m - 1)
        if j == 0: rows.append(ed); continue
        if j == 1: rows.append(rim); continue
        x = (j - 1) / (m - 2); g = rim * (1 - x) + out * x; fold = np.where(np.sin(a) > 0, .0016, .0008) * (np.sin(np.pi * np.clip(x * 1.5, 0, 1)) - .9 * np.exp(-((x - .55) / .09) ** 2)); d = g - c; rows.append(g + nz(d) * (np.maximum(r * 1.06 - np.linalg.norm(d, axis=1), 0) + fold + .0022 * np.sin(np.pi * x) ** 2)[:, None])
    X = np.concatenate(rows); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); k0, k1 = i * n + j, i * n + (j + 1) % n; T = np.concatenate([np.stack([k0, k1, k0 + n], -1).reshape(-1, 3), np.stack([k1, k1 + n, k0 + n], -1).reshape(-1, 3)]); Nn = surface(X, T); k = np.sign((Nn @ f).mean()); T = T if k > 0 else T[:, ::-1]; return X, T, Nn * k, np.c_[np.repeat(np.linspace(0, 1, m), n), np.tile(a, m)]
