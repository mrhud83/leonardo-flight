# Path traced frames of the city from the files of export.mjs.
# blender -b --factory-startup -P tools/film/scene.py -- <scene dir> <out.exr> --root <repo> [--hour golden|noon|morning] [--width 1920] [--spp 256] [--tex 4096]
#   [--cam 0] [--border x0,y0,x1,y1] [--fstop 4] [--focus metres] [--check] [--blend file.blend]
#   [--shot <dir of machine.mjs> --frames 0:96]: the flying machine and the moving camera; <out.exr> is then a folder for 0000.exr, 0001.exr ... (finished frames are kept)
# Runs under Blender 5.x or the bpy module, on OPTIX, CUDA, HIP, ONEAPI or METAL, whichever is there, else on the processor.
import bpy, sys, os, json, math, gzip, time, argparse, numpy as np
from mathutils import Vector
A = argparse.ArgumentParser(); A.add_argument('scene'); A.add_argument('out'); A.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); A.add_argument('--hour', default='golden'); A.add_argument('--width', type=int, default=1920); A.add_argument('--spp', type=int, default=256); A.add_argument('--noise', type=float, default=.012); A.add_argument('--tex', type=int, default=4096); A.add_argument('--cam', type=int, default=0)
A.add_argument('--bake', type=int, default=-1, help='lay tiles down as fixed meshes: 1 yes, 0 no, default for moving shots'); A.add_argument('--near', type=float, default=26, help='metres within which a laid tile keeps its full shape'); A.add_argument('--clouds', type=float, default=1, help='thin high cloud and low banks over the hills; 0 none'); A.add_argument('--woods', type=float, default=700, help='metres beyond which the trees of a moving shot are laid as one mesh'); A.add_argument('--noblur', action='store_true'); A.add_argument('--nodenoise', action='store_true'); A.add_argument('--seed', type=int, default=0, help='another draw of the same picture, to measure flicker'); A.add_argument('--border'); A.add_argument('--fstop', type=float, default=4.0); A.add_argument('--focus', type=float, default=60); A.add_argument('--check', action='store_true'); A.add_argument('--blend'); A.add_argument('--cache'); A.add_argument('--shot'); A.add_argument('--frames', default='0:9999'); A.add_argument('--trees', type=float, default=12000)
o = A.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]); T0 = time.time(); SRC = json.load(open(os.path.join(o.scene, 'scene.json'))); SRC['cams'] = [[float(v) for v in c] for c in SRC['cams']]; CACHE = o.cache or os.path.join(os.path.dirname(os.path.abspath(o.out)), 'tex_%d_2' % o.tex); os.makedirs(CACHE, exist_ok=True)
def log(*a): print('%.1fs' % (time.time() - T0), *a, flush=True)
def zup(p): return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
for b in list(bpy.data.objects): bpy.data.objects.remove(b)
SC = bpy.context.scene; COL = SC.collection
HOURS = {'golden': dict(el=8.0, az=277, mie=1.0), 'noon': dict(el=58.5, az=188, mie=1.0), 'morning': dict(el=26, az=98, mie=1.4)}      # 24 April of today's calendar at 43.77 N; the same heights as src/render/sky.js
HR = HOURS[o.hour]

# ---- textures: colour as it is, data as one picture (normal x, normal y, roughness, height)
import OpenImageIO as oiio
CITY = os.path.join(o.root, 'tex', 'city'); META = {}
def load(p):
    i = oiio.ImageInput.open(p)
    if i is None: raise RuntimeError(p + ' ' + oiio.geterror())
    a = i.read_image('uint8'); i.close(); return a
def save(p, a):
    s = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], 'uint8'); s.attribute('png:compressionLevel', 1); s.attribute('oiio:UnassociatedAlpha', 1);      # the alpha holds heights: the writer must not divide the other three by it
    w = oiio.ImageOutput.create(p); w.open(p, s); w.write_image(np.ascontiguousarray(a)); w.close()
def lin(c): c = c / 255.0; return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def shrink(a, n):
    while a.shape[0] > n: a = ((a[0::2, 0::2].astype(np.uint16) + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2] + 2) // 4).astype(np.uint8)
    return a
def texture(name):
    if name in META: return META[name]
    c, d, m = (os.path.join(CACHE, name + e) for e in ('_c.png', '_d.png', '.json'))
    if not os.path.exists(m):
        d0 = 'cine' if os.path.exists(os.path.join(CITY, 'cine', name + '.webp')) else 't2048'; a = shrink(load(os.path.join(CITY, d0, name + '.webp'))[..., :3], o.tex); q = load(os.path.join(CITY, d0, name + '_d.webp'))[..., 0]; h, w = q.shape[0] // 2, q.shape[1] // 2; q = shrink(np.stack([q[:h, :w], q[:h, w:2 * w], q[h:2 * h, :w], q[h:2 * h, w:2 * w]], -1), o.tex)
        save(c, a); save(d, q); s = max(1, a.shape[0] // q.shape[0]); L = lin(a[::s, ::s].astype(np.float32)); hi = q[..., 3] > 200; L = L[:hi.shape[0], :hi.shape[1]]; json.dump(dict(mean=[float(v) for v in L.reshape(-1, 3).mean(0)], top=[float(v) for v in (L[hi] if hi.sum() > 1000 else L.reshape(-1, 3)).mean(0)], share=float(hi.mean()), rough=float(q[..., 2].mean() / 255), height=float(q[..., 3].mean() / 255)), open(m, 'w'))
    META[name] = dict(json.load(open(m)), c=c, d=d); return META[name]
IMG = {}
def image(p, srgb):
    k = (p, srgb)
    if k not in IMG: i = bpy.data.images.load(p); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'; IMG[k] = i
    return IMG[k]

# ---- a little language for shader graphs: X wraps a socket, arithmetic makes nodes
class X:
    def __init__(s, g, k, v): s.g, s.k, s.v = g, k, v
    def _b(s, op, b, rev=False):
        a, b = (b, s) if rev else (s, b); vec = any(isinstance(q, X) and q.k == 'v' or isinstance(q, (tuple, list)) for q in (a, b)); return s.g.vm(op, a, b) if vec else s.g.m(op, a, b)
    def __add__(s, b): return s._b('ADD', b)
    __radd__ = __add__
    def __sub__(s, b): return s._b('SUBTRACT', b)
    def __rsub__(s, b): return s._b('SUBTRACT', b, True)
    def __mul__(s, b): return s._b('MULTIPLY', b)
    __rmul__ = __mul__
    def __truediv__(s, b): return s._b('DIVIDE', b)
    def __rtruediv__(s, b): return s._b('DIVIDE', b, True)
    def __pow__(s, b): return s.g.m('POWER', s, b)
    def __getattr__(s, c):
        if c in 'xyz': return s.g.sep(s)['xyz'.index(c)]
        raise AttributeError(c)
class G:
    def __init__(s, tree): s.t = tree; s.N = tree.nodes; s.L = tree.links; s.memo = {}
    def n(s, type, **p):
        q = s.N.new(type)
        for k, v in p.items(): setattr(q, k, v)
        return q
    def put(s, sock, v):
        if isinstance(v, X): s.L.new(v.v, sock)
        elif isinstance(v, (tuple, list)):
            n = len(sock.default_value); sock.default_value = (list(v) + [1.0] * n)[:n]
        elif hasattr(sock.default_value, '__len__'): n = len(sock.default_value); sock.default_value = ([v] * 3 + [1.0])[:n]
        else: sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(q.inputs[i], v)
        return X(s, 'f', q.outputs[0])
    def vm(s, op, a, b=None, c=None):
        q = s.n('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(q.inputs[i], v)
        return X(s, 'f', q.outputs['Value']) if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else X(s, 'v', q.outputs[0])
    def sep(s, v):
        k = v.v.as_pointer()
        if k not in s.memo: q = s.n('ShaderNodeSeparateXYZ'); s.L.new(v.v, q.inputs[0]); s.memo[k] = [X(s, 'f', e) for e in q.outputs]
        return s.memo[k]
    def xyz(s, a, b, c=0.0):
        q = s.n('ShaderNodeCombineXYZ')
        for i, v in enumerate((a, b, c)): s.put(q.inputs[i], v)
        return X(s, 'v', q.outputs[0])
    def mix(s, a, b, t):
        vec = any(isinstance(q, X) and q.k == 'v' or isinstance(q, (tuple, list)) for q in (a, b)); q = s.n('ShaderNodeMix', data_type='VECTOR' if vec else 'FLOAT', clamp_factor=True); I = [e for e in q.inputs if e.enabled]
        s.put(I[0], t); s.put(I[1], a); s.put(I[2], b); return X(s, 'v' if vec else 'f', [e for e in q.outputs if e.enabled][0])
    def smooth(s, a, b, x):
        q = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.put(q.inputs[0], x); s.put(q.inputs[1], a); s.put(q.inputs[2], b); return X(s, 'f', q.outputs[0])
    def noise(s, p, scale, detail=3.0, rough=.55, seed=0.0, colour=False):
        q = s.n('ShaderNodeTexNoise', noise_dimensions='4D' if isinstance(seed, X) or seed else '3D'); s.put(q.inputs['Vector'], p); s.put(q.inputs['Scale'], scale); s.put(q.inputs['Detail'], detail); s.put(q.inputs['Roughness'], rough)
        if isinstance(seed, X) or seed: s.put(q.inputs['W'], seed)
        return X(s, 'v', q.outputs['Color']) if colour else X(s, 'f', q.outputs[0])
    def white(s, p, colour=False): q = s.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); s.put(q.inputs['Vector'], p); return X(s, 'v', q.outputs['Color']) if colour else X(s, 'f', q.outputs['Value'])
    def attr(s, name, inst=False, vec=True, alpha=False):
        q = s.n('ShaderNodeAttribute', attribute_type='INSTANCER' if inst else 'GEOMETRY', attribute_name=name); return X(s, 'v' if vec else 'f', q.outputs['Vector' if vec else 'Alpha' if alpha else 'Fac'])
    def rgba(s, name): q = s.n('ShaderNodeAttribute', attribute_name=name); return X(s, 'v', q.outputs['Color']), X(s, 'f', q.outputs['Alpha'])
    def pic(s, path, uv, srgb, ext='REPEAT', interp='Linear'):
        q = s.n('ShaderNodeTexImage', extension=ext, interpolation=interp); q.image = image(path, srgb); s.put(q.inputs[0], uv); return X(s, 'v', q.outputs[0]), X(s, 'f', q.outputs[1])
    def photo(s, name, uv, turn=0.0):      # uv already in widths of the photograph -> colour, (nx, ny, rough), height, about the photograph
        t = texture(name)
        if turn: c, k = math.cos(turn), math.sin(turn); e = s.sep(uv); uv = s.xyz(e[0] * c - e[1] * k, e[0] * k + e[1] * c)
        c, _ = s.pic(t['c'], uv, True); d, h = s.pic(t['d'], uv, False); return c, d, h, t
    def geo(s, k): q = s.memo.get('geo') or s.memo.setdefault('geo', s.n('ShaderNodeNewGeometry')); return X(s, 'v', q.outputs[k])
    def lay(s, nrm, flat=False, flip=1.0, k=1.0):      # a photographed normal on a wall (u to the right seen from outside) or on the ground
        N = s.geo('Normal')
        if flat: T, B = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
        else: T = s.vm('NORMALIZE', s.vm('CROSS_PRODUCT', (0.0, 0.0, 1.0), N) + (1e-5, 0.0, 0.0)); B = s.vm('CROSS_PRODUCT', N, T)
        e = s.sep(nrm); return s.vm('NORMALIZE', N + s.vm('SCALE_', T, None) if False else N + s.scale(T, (e[0] * 2 - 1) * flip * k) + s.scale(B, (e[1] * 2 - 1) * k))
    def scale(s, v, f): q = s.n('ShaderNodeVectorMath', operation='SCALE'); s.put(q.inputs[0], v); s.put(q.inputs['Scale'], f); return X(s, 'v', q.outputs[0])
    def bump(s, h, dist, nrm=None, k=1.0):
        q = s.n('ShaderNodeBump'); s.put(q.inputs['Strength'], k); s.put(q.inputs['Distance'], dist); s.put(q.inputs['Height'], h)
        if nrm is not None: s.put(q.inputs['Normal'], nrm)
        return X(s, 'v', q.outputs[0])

# ---- air: what a kilometre of it takes away, and the light it adds, taken from the sky just over the horizon behind the thing seen
AIR = (.0058 + .026, .0135 + .027, .0331 + .028); CAMZ = SRC['cams'][min(o.cam, len(SRC['cams']) - 1)][1]
def sky_node(g, disc):
    q = g.n('ShaderNodeTexSky'); q.sky_type = 'MULTIPLE_SCATTERING'; q.sun_disc = disc; q.sun_elevation = math.radians(HR['el']); q.sun_rotation = math.radians(HR['az']); q.sun_size = math.radians(.545); q.altitude = 60
    for k in ('aerosol_density', 'dust_density'):
        if hasattr(q, k): setattr(q, k, HR['mie'])
    return q
def air_group():
    t = bpy.data.node_groups.new('air', 'ShaderNodeTree'); t.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); t.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); g = G(t); i = g.n('NodeGroupInput'); e = g.n('NodeGroupOutput')
    geo = g.n('ShaderNodeNewGeometry'); lp = g.n('ShaderNodeLightPath'); d = X(g, 'f', g.n('ShaderNodeCameraData').outputs['View Distance']); z = X(g, 'v', geo.outputs['Position']).z; I = X(g, 'v', geo.outputs['Incoming']); rho = g.m('EXPONENT', (g.m('MAXIMUM', z, 0.0) + CAMZ - 100.0) * (-.5 / 1100)); km = d * rho * .001
    T = [g.m('EXPONENT', km * -s) for s in AIR]; h = 1.0 - T[1]; q = sky_node(g, False); q2 = g.vm('NORMALIZE', g.xyz(I.x * -1.0, I.y * -1.0, .045)); g.put(q.inputs[0], q2); c = X(g, 'v', q.outputs[0]) * g.xyz(*[(1.0 - k) / (h + 1e-6) for k in T]); em = g.n('ShaderNodeEmission'); g.put(em.inputs[0], c)
    mx = g.n('ShaderNodeMixShader'); g.put(mx.inputs[0], h * X(g, 'f', lp.outputs['Is Camera Ray'])); t.links.new(i.outputs[0], mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], e.inputs[0]); return t
AIRG = air_group()
def material(name, f):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); sh = f(g); a = g.n('ShaderNodeGroup'); a.node_tree = AIRG; g.L.new(sh, a.inputs[0]); e = g.n('ShaderNodeOutputMaterial'); g.L.new(a.outputs[0], e.inputs[0]); m.cycles.use_bump_map_correction = True; m.cycles.emission_sampling = 'NONE'; return m      # the glow of the air is no lamp: else every triangle of the city is sorted as one, in every frame
def solid(g, c, rough, nrm=None, spec=.35, metal=0.0, trans=None):
    b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], rough); g.put(b.inputs['Specular IOR Level'], spec); g.put(b.inputs['Metallic'], metal)
    if nrm is not None: g.put(b.inputs['Normal'], nrm)
    if trans is None: return b.outputs[0]
    t = g.n('ShaderNodeBsdfTranslucent'); g.put(t.inputs[0], trans); a = g.n('ShaderNodeAddShader'); g.L.new(b.outputs[0], a.inputs[0]); g.L.new(t.outputs[0], a.inputs[1]); return a.outputs[0]
def soil(g, c, k, w=(.105, .088, .064)): return g.mix(c, w, k)      # dirt settling on a surface

# ---- walls of houses
def washed(g, c, h, body): lum = g.vm('DOT_PRODUCT', c, (.2126, .7152, .0722)); brick = body[1] < .2; c = c if brick else g.mix(g.xyz(lum * 1.04, lum, lum * .88), c, .5); return g.mix(c, g.scale(tuple(v * .76 for v in body), h * .55 + .6), (1.0 - g.smooth(.05, .17, lum)) * g.smooth(.30, .62, h) * (.72 if brick else .66))
def pieces(g, name, uv, seed, size=8.0, L=3.7):
    wob = (g.noise(uv + (seed * 3.1, 7.0, 0.0), .9, 4.0, .6, 0.0, True) - (.5, .5, .5)) * 1.5; look = []
    for k, (ox, oy, z) in enumerate(((0.0, 0.0, 1.0), (.5, .5, .81))):
        q = (uv + wob) / (L, L, 1.0) + (ox + seed * .37, oy + seed * .21, 0.0); i = g.vm('FLOOR', q); r = g.white(i + (seed, k * 17.0 + .5, .5), True); p = (uv * z - g.scale(i - (ox + seed * .37, oy + seed * .21, 0.0), L * z)); m = .35; at = p + g.scale(r, size - L * z * 1.0 - 2 * m - 1.0) + (m + .5, m + .5, 0.0); look.append((q - i, g.photo(name, g.xyz(at.x / size, at.y / size, 0.0))))
    e, (c0, d0, h0, t) = look[0]; c1, d1, h1, _ = look[1][1]; b = g.m('MINIMUM', g.m('MINIMUM', e.x, 1.0 - e.x), g.m('MINIMUM', e.y, 1.0 - e.y)); w = g.smooth(.10, .20, b + (h0 - h1) * .10); return g.mix(c1, c0, w), g.mix(d1, d0, w), g.mix(h1, h0, w), t
def m_rubble(kind):      # quays, garden walls, towers: rubble as it came, stretches rebuilt in squared stone, holes closed with brick; or brick alone
    def f(g):      # kind 5: squared blocks
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); a = lambda n, o: pieces(g, n, uv, o); c3, d3, h3, t3 = a('wall_12', 1.7); col = washed(g, c3, h3, (.27, .155, .10)); hgt, rg = h3, d3.z
        if kind == 1:
            c1, d1, h1, t1 = a('wall_11', 0.0); c2, d2, h2, t2 = a('wall_10', 3.1); zn = g.noise(uv * (.115, .30, 1.0), 1.0, 5.0, .5, 3.0); zb = g.noise(uv * (.52, .76, 1.0), 1.0, 4.0, .5, 8.0); sq, br = g.smooth(.575, .585, zn), g.smooth(.665, .675, zb); body = (.285, .235, .17); col = g.mix(g.mix(washed(g, c1, h1, body), washed(g, c2, h2, body), sq), col, br * (1.0 - sq)); hgt = g.mix(g.mix(h1, h2, sq), h3, br * (1.0 - sq)); rg = d1.z
            z = g.noise(uv, .36, 6.0, .58, 5.0); p3, pd, ph, pt = g.photo('plaster_a', uv / 1.9); col = g.mix(col, p3 / tuple(pt['mean']) * (.36, .32, .25), g.smooth(.575, .595, z) * .9)
        if kind == 5:
            c1, d1, h1, t1 = a('wall_13', 0.0); c2, d2, h2, t2 = a('wall_10', 3.1); c5, d5, h5, t5 = a('wall_09', 5.3); z1 = g.smooth(.52, .56, g.noise(uv * (.10, .28, 1.0), 1.0, 5.0, .55, 3.0) + (h2 - h1) * .05); z2 = g.smooth(.60, .63, g.noise(uv * (.16, .30, 1.0), 1.0, 5.0, .55, 9.0) + (h5 - h1) * .05); body = (.285, .235, .17); pick = lambda p, q, r: g.mix(g.mix(p, q, z1), r, z2); col = pick(washed(g, c1, h1, body), washed(g, c2, h2, body), washed(g, c5, h5, body)) * (.86, .88, .90); hgt, rg = pick(h1, h2, h5), d1.z
            z = g.noise(uv, .31, 7.0, .62, 5.0); p3, pd, ph, pt = g.photo('plaster_a', uv / 1.9); col = g.mix(col, p3 / tuple(pt['mean']) * (.34, .30, .235), g.smooth(.60, .63, z) * .85)
        if kind == 12:
            l = g.vm('DOT_PRODUCT', col, (.2126, .7152, .0722)); col = g.mix(g.xyz(l * 1.25, l, l * .78), col, .42); p3, pd, ph, pt = g.photo('plaster_a', uv / 2.3); coat = g.noise(uv * (.8, 1.0, 1.0), .55, 7.0, .62, 11.0); salt = g.noise(uv, 1.9, 6.0, .7); col = g.mix(col, p3 / tuple(pt['mean']) * (.34, .295, .225), g.smooth(.50, .56, coat) * .85); col = g.mix(col, (.36, .33, .28), g.smooth(.55, .75, salt) * .35)
        big, mid = g.noise(P, .22, 4.0), g.noise(P, 1.3, 4.0); col = col * (c4 * .7 + (.65, .65, .65)) * g.mix(.80, 1.14, big); run = g.smooth(.46, .70, g.noise(P * (2.8, 2.8, .16), 1.0, 5.0, .65)); col = g.mix(col, col * (.50, .47, .40), run * .6); col = g.mix(col, (.085, .08, .045), g.smooth(.52, .68, mid) * g.smooth(.8, .3, ao) * .6)
        wet = g.smooth(42.9, 41.9, P.z + (mid - .5) * 1.1); col = g.mix(col, col * (.45, .47, .36), wet); return solid(g, col, rg * .3 + .62, g.bump(hgt, .03), .25)
    return f
sys.path.insert(0, os.path.join(o.root, 'tools', 'art')); import wall_nodes as walls      # limewash, repairs, rain and damp: docs/SURFACES.md section M3
def m_wall(name):
    plaster = name <= 'wall_07'
    def f(g):
        uv = g.attr('uv'); u, v = uv.x, uv.y; P = g.geo('Position'); s = g.attr('s'); s1, s2, H = s.x, s.y, s.z * 64.0; tint, wear = g.rgba('c'); op, oh = g.rgba('o'); ox, oy, ow = op.x * 64.0, op.y * 64.0, op.z * 64.0
        flip = g.m('GREATER_THAN', s2, .5) * 2.0 - 1.0; v1 = g.mix(v, 4.0 + g.m('PINGPONG', v - 4.0, 4.0), g.m('GREATER_THAN', v, 4.0)); c, d, h, t = g.photo(name, g.xyz((u * flip + s1 * 61.0) / 8.0, v1 / 8.0))
        if not plaster: v2 = 4.0 + g.m('PINGPONG', v + 1.9, 4.0); ca, da, ha, _ = g.photo(name, g.xyz((u * flip + s1 * 61.0 + 3.3) / 8.0, v2 / 8.0)); w2 = g.smooth(.46, .54, g.noise(g.xyz(u, v, s2 * 30), .55, 5.0, .6) + (ha - h) * .12) * g.smooth(3.2, 4.4, v); c, d, h = g.mix(c, ca, w2), g.mix(d, da, w2), g.mix(h, ha, w2)
        big = g.noise(P, .22, 3.0); mid = g.noise(P, 1.1, 4.0); fine = g.noise(P, 7.0, 3.0)
        if plaster:
            k = g.smooth(.74, .93, h); base = g.mix(c, c / tuple(t['top']) * tint, k); base = base * g.mix(1.0, .80, g.smooth(.50, .60, big + (fine - .5) * .06) * .55); rough = d.z * .25 + .72
            c2, d2, h2, t2 = g.photo('plaster_a', g.xyz(u / 1.37 + s2 * 7.0, v / 1.37)); base = base * g.mix((1.0, 1.0, 1.0), c2 / tuple(t2['mean']), .55); base = walls.limewash(g, base, u, v, H, s1, s2, P)
        elif name == 'wall_12': l = g.vm('DOT_PRODUCT', c, (.2126, .7152, .0722)); c = g.mix(g.xyz(l * 1.30, l, l * .80), c, .52); lime = g.smooth(.52, .66, g.noise(g.xyz(u, v, s1 * 50), .5, 7.0, .66)) * g.smooth(.45, .85, h); c = g.mix(c, (.36, .315, .245), lime * .55); base = washed(g, c, h, (.27, .155, .10)) * g.mix((1.0, 1.0, 1.0), tint / (.27, .155, .10), .8) * g.mix((.88, .90, .92), (1.16, 1.10, 1.02), s1) * g.mix(.86, 1.12, big); rough = d.z * .3 + .62
        else:
            base = washed(g, c, h, (.30, .238, .16)) * g.mix((1.0, 1.0, 1.0), tint / (.30, .238, .16), .8) * g.mix((.94, .95, .96), (1.08, 1.05, 1.0), s1) * g.mix(.84, 1.10, big); l = g.vm('DOT_PRODUCT', base, (.2126, .7152, .0722)); base = base * g.m('MINIMUM', (l * .12 + .245) / (l + .001), 1.0); rough = d.z * .3 + .62
            if name in ('wall_09', 'wall_10', 'wall_11'): q = g.xyz(u, v, s1 * 40); z = g.noise(q, .42, 6.0, .58, 3.0) + s2 * .07 - .04; on = g.smooth(.555, .575, z) * g.m('GREATER_THAN', s.x * 7.3 - g.m('FLOOR', s.x * 7.3), .30); p3, pd, ph, pt = g.photo('plaster_a', g.xyz(u / 1.9, v / 1.9)); base = g.mix(base, p3 / tuple(pt['mean']) * (.385, .345, .27) * g.mix(.82, 1.08, mid), on * .95)
        drop = H - v; streak = g.noise(g.xyz(u * 5.5 + s1 * 90, v * .22, s2 * 30), 1.0, 4.0, .65); top = g.smooth(.42, .72, streak) * g.m('EXPONENT', g.m('MAXIMUM', drop, 0.0) * -.55) * .62                      # rain from the eaves
        below = oy - v; side = g.smooth(.62, .40, g.m('ABSOLUTE', u - ox) / (ow + .02)); run = side * g.smooth(-.02, .10, below) * g.m('EXPONENT', g.m('MAXIMUM', below, 0.0) * -.85) * g.smooth(.34, .66, g.noise(g.xyz(u * 9 + s2 * 50, v * .35, s1 * 20), 1.0, 3.0)) * g.m('GREATER_THAN', ow, .05) * .55      # and from the sills
        foot = g.m('EXPONENT', g.m('MAXIMUM', v, 0.0) * -1.15) * g.smooth(.25, .75, mid * .6 + streak * .4) * .85; splash = g.m('EXPONENT', g.m('MAXIMUM', v, 0.0) * -4.5) * .5
        base = soil(g, base, g.m('ADD', top, run, clamp=True), (.085, .073, .056)); base = soil(g, base, g.m('ADD', foot, splash, clamp=True) * .75); base = base * g.mix(.90, 1.08, mid)
        N = g.lay(d, flip=flip, k=1.15); N = g.bump(mid * .7 + fine * .10, .035 if plaster else .01, N, .8); return solid(g, base, rough, N, .25)
    return f
def m_roof(g):      # far roofs and the bed under real tiles: rows of tiles from numbers, the same clay as the real ones
    uv = g.attr('uv'); s = g.attr('s'); lumps, terrace = g.rgba('c'); u, v = uv.x + s.x * 97, uv.y; P = g.geo('Position'); wob = (g.noise(g.xyz(u * .7, v * .4, s.x * 9), 1.0, 2.0) - .5) * .09; a = (u + wob) / .30; i = g.m('FLOOR', a); q = v / .355 + g.white(g.xyz(i, s.x * 77, 1.0)) * .35; j = g.m('FLOOR', q); x = a - i - .5; y = q - j
    r = g.white(g.xyz(i, j, s.x * 31), True); patch = (g.noise(g.xyz(u, v, s.x * 50), .30, 3.0) - .5) * 1.9 + (g.noise(g.xyz(u, v * .6, s.x * 70), .75, 2.0) - .5) * 1.1; k = r.x * .95 + .10 - patch * .42; ramp = g.n('ShaderNodeValToRGB'); g.put(ramp.inputs[0], k); E = ramp.color_ramp.elements
    for p, c in ((0, (.117, .086, .055)), (.3, (.197, .113, .078)), (.55, (.231, .148, .099)), (.75, (.309, .170, .106)), (1, (.390, .205, .122))):
        e = E[0] if p == 0 else E[len(E) - 1] if p == 1 else E.new(p); e.color = (*c, 1)
    c = X(g, 'v', ramp.outputs[0]) * g.mix(.84, 1.16, r.y) * g.mix(.86, 1.14, lumps.x); ax = g.m('ABSOLUTE', x); cop = g.smooth(.345, .315, ax); hgt = g.m('SQRT', g.m('MAXIMUM', 1.0 - (ax / .33) * (ax / .33), 0.0)) * cop; pan = (.199 * .7, .134 * .7, .094 * .7); c = g.mix(pan, c, cop) * g.mix(.42, 1.0, g.smooth(.5, .36, ax) * 1.0) * g.mix(.55, 1.0, g.smooth(0.0, .10, y)) * g.mix(.45, 1.0, g.smooth(.0, .5, hgt + (1 - cop)))
    lich = g.smooth(.56, .72, g.noise(P, 2.6, 5.0, .7)); c = g.mix(c, (.30, .27, .20), lich * .35 * s.y); under = g.m('GREATER_THAN', s.z, .3); c = g.mix(c, (.10, .072, .05), under); bq, bd, bh, bt = g.photo('paving_brick', g.xyz(uv.x / 1.8, uv.y / 1.8)); c = g.mix(c, bq * g.mix(.55, 1.15, g.noise(P, .8, 4.0)), terrace); N = g.bump(g.mix(hgt * (1.0 - under) + (1.0 - y) * .15, bh * .12, terrace), .07); return solid(g, c, .9, N, .15)
def m_plain_tile(flat):      # tiles of landmarks that are modelled one by one (dome) or stand far off: each its own piece of clay
    def f(g):
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); isl = X(g, 'f', g.n('ShaderNodeNewGeometry').outputs['Random Per Island']); lone = g.white(g.xyz(isl * 977.0, 1.0, 2.0) if flat else g.xyz(g.m('FLOOR', uv.x / .30), g.m('FLOOR', uv.y / .355), 0.0), True); k = lone.x * .8 + (g.noise(P, .16, 4.0) - .5) * 1.1 + .1; ramp = g.n('ShaderNodeValToRGB'); g.put(ramp.inputs[0], k); E = ramp.color_ramp.elements
        for p, c in ((0, (.150, .098, .066)), (.35, (.218, .127, .086)), (.7, (.300, .165, .104)), (1, (.375, .200, .122))): e = E[0] if p == 0 else E[len(E) - 1] if p == 1 else E.new(p); e.color = (*c, 1)
        q, d, h, t = g.photo('plaster_c', uv / 1.1 + g.xyz(lone.y * 9, lone.z * 9)); base = X(g, 'v', ramp.outputs[0]) * (q / tuple(t['mean'])) * g.mix(.80, 1.18, lone.z); st = g.noise(P * (2.2, 2.2, .18), 1.0, 5.0, .65); base = g.mix(base, (.085, .070, .052), g.smooth(.48, .74, st) * .55); base = g.mix(base, (.30, .27, .20), g.smooth(.57, .70, g.noise(P, 2.1, 5.0, .7)) * .16); return solid(g, base, .86, g.bump(h, .008), .22)
    return f
def m_flat(field):      # the great dome and the tribunes: flat fired tiles 0.37 m wide, 0.43 m seen, in courses; each is its own piece, or drawn from numbers on the far models
    def f(g):
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); W, H = (.37, .43) if field else (.74, .86); i, j = g.m('FLOOR', uv.x / W), g.m('FLOOR', uv.y / H); r = g.white(g.xyz(i, j, 8.0 + (g.m('FLOOR', g.geo('Normal').x * 3.0) * 7.0 if field else 0.0)), True); x = (uv.x - i * W) / .37; y = (uv.y - j * H - (0.0 if field else .02)) / .43; n = g.white(g.xyz(j, i, 3.0), True)
        cell = g.m('FLOOR', r.x * 21.99) + 16.0; row = g.m('FLOOR', cell / 8.0); col = cell - row * 8.0; q = g.xyz((col + .5 + (g.m('MINIMUM', g.m('MAXIMUM', x, 0.0), 1.0) - .5) * .86 * (g.m('GREATER_THAN', r.y, .5) * 2.0 - 1.0)) / 8.0, (5.0 - row + g.m('MINIMUM', g.m('MAXIMUM', y * .9 + .05, .03), .97)) / 6.0); t = texture('coppi'); c, _ = g.pic(t['c'], q, True, 'EXTEND'); d, h = g.pic(t['d'], q, False, 'EXTEND'); lum = g.vm('DOT_PRODUCT', c, (.2126, .7152, .0722))
        a = n.x; tone = g.mix((.92, .84, .84), (1.10, 1.03, .98), g.m('LESS_THAN', a, .66)); tone = g.mix(tone, (1.14, 1.16, 1.10), g.m('GREATER_THAN', a, .84)); tone = g.mix(tone, (.66, .66, .70), g.m('GREATER_THAN', a, .965)); tone = g.mix((1.02, .97, .93), tone, .62); base = g.mix((.335, .158, .084), c, .55) * g.mix(1.0, .19 / (lum + .03), .7) * tone * g.mix(.90, 1.10, n.y) * c4 * 2.0
        gr, gd, gh, gt = g.photo('stone_fine', g.xyz(uv.x / 1.1 + r.z * 9, uv.y / 1.1)); base = base * g.mix(.74, 1.26, gh); wide = g.noise(P, .10, 5.0, .6); mid = g.noise(P, .55, 5.0, .65); run = g.noise(g.xyz(uv.x * 1.5, uv.y * .10, P.z * .02), 1.0, 5.0, .65); north = g.smooth(-.2, .9, g.geo('Normal').y)
        base = base * g.mix(1.0, .58, g.smooth(.47, .72, wide * .6 + run * .4)) * g.mix(1.0, .72, g.smooth(.5, .7, run) * g.smooth(.4, .6, mid)); base = g.mix(base, (.33, .29, .215), g.smooth(.57, .70, g.noise(P, 1.7, 6.0, .72) + north * .035) * .42); low = g.smooth(.20, .0, y); base = base * g.mix(1.0, .74, low); joint = 0.0
        if field: joint = g.m('MAXIMUM', g.smooth(.018, .008, g.m('MINIMUM', x, 1.0 - x) * .37), g.smooth(.030, .012, y * .43)); base = base * g.mix(1.0, .35, joint)
        return solid(g, base, .84, g.bump(h * .4 + gh * .6 - (joint * 2.0 if field else 0.0), .011), .22)
    return f
def m_tile(g):
    cell = g.attr('cell', True, False) + g.attr('cell', False, False); mir = g.attr('mir', True, False) + g.attr('mir', False, False); tone = g.attr('tone', True) + g.attr('tone'); old = g.attr('old', True, False) + g.attr('old', False, False); uv = g.attr('uv'); w = g.attr('w').x * 2.0; P = g.geo('Position'); bed = g.m('GREATER_THAN', cell, 99.0)
    row = g.m('FLOOR', cell / 8.0); cc = cell - row * 8.0; q = g.xyz((cc + .5 + g.m('MINIMUM', g.m('MAXIMUM', uv.x, -1.0), 1.0) * mir * .47) / 8.0, (5.0 - row + g.m('MINIMUM', g.m('MAXIMUM', uv.y, .02), .98)) / 6.0); t = texture('coppi'); c, _ = g.pic(t['c'], q, True, 'EXTEND'); d, h = g.pic(t['d'], q, False, 'EXTEND'); base = c * tone * 1.22
    p1 = g.noise(P, 3.1, 5.0, .7); p2 = g.noise(P, .9, 3.0); gr, gd, gh, gt = g.photo('stone_fine', g.xyz(P.x * .9 + P.z, P.y * .9 + P.z * .7)); base = base * g.mix(.72, 1.28, gh)
    lich = g.smooth(.55, .66, p1 * .62 + p2 * .30 + old * .16) * .55; base = g.mix(base, g.mix((.36, .33, .25), (.30, .25, .12), g.smooth(.45, .6, p2)), lich); moss = g.smooth(.60, .70, p1 * .35 + p2 * .55 + old * .15 + (.5 - h) * .12) * .7; base = g.mix(base, (.060, .055, .026), moss); base = base * g.mix(1.0, .62, g.smooth(.03, .0, uv.y))
    ins = g.m('GREATER_THAN', w, 1.5); cut = g.m('GREATER_THAN', w, .5) * (1.0 - ins); base = g.mix(base, (.17, .105, .07), ins); base = g.mix(base, g.xyz(.24, .135, .085) * g.mix(.7, 1.3, p1), cut * .7); m, md, mh, mt = g.photo('plaster_b', g.xyz(P.x * .55 + P.z * .3, P.y * .55 + P.z * .4)); base = g.mix(base, m / tuple(mt['mean']) * (.50, .44, .35) * g.mix(.6, 1.12, p2 * .5 + mh * .5), bed)
    N = g.bump(h * (1.0 - bed) * .5 + gh * .5 + mh * bed * 2.0, .012); return solid(g, base, .86, N, .25)
def m_trim(g):
    uv = g.attr('uv'); c0, wear = g.rgba('c'); s = g.attr('s'); P = g.geo('Position'); c, d, h, t = g.photo('stone_fine', g.xyz(uv.x / 1.3 + s.x * 9, uv.y / 1.3)); n = g.noise(P, 1.7, 4.0); base = c / tuple(t['mean']) * c0 * g.mix(.70, 1.20, n); base = soil(g, base, g.smooth(.5, .75, g.noise(P, .8, 4.0)) * .45); return solid(g, base, .85, g.bump(h * .6 + n * .4, .02), .25)
def m_boards(g):
    uv = g.attr('uv'); c0, _ = g.rgba('c'); s = g.attr('s'); wd = .15; a = uv.x / wd; i = g.m('FLOOR', a); r = g.white(g.xyz(i, s.x * 50, 3.0)); x = g.m('ABSOLUTE', a - i - .5); c, d, h, t = g.photo('wood_grey', g.xyz(uv.x / .9 + r, uv.y / 1.3 + r * 3.0)); n = g.noise(g.xyz(uv.x * 2, uv.y * .7, s.x * 40), 1.6, 4.0); gap = g.smooth(.465, .490, x); bat = g.smooth(.07, .055, g.m('ABSOLUTE', g.m('PINGPONG', uv.y + .35, .62) - .31))
    age = g.white(g.xyz(s.x * 313.0, 5.0, 2.0), True); lum = g.vm('DOT_PRODUCT', c0, (.2126, .7152, .0722)); c0 = g.mix(c0, (.215, .200, .170), g.smooth(.30, .95, age.x) * .85); c0 = g.mix(c0, (.155, .090, .050), g.m('GREATER_THAN', age.y, .80) * .8) * g.mix(.72, 1.30, age.z); base = c / tuple(t['mean']) * c0 * g.mix(.62, 1.35, r) * g.mix(.7, 1.3, n) * (1.0 - gap * .85); base = g.mix(base, base * (.62, .56, .48), g.smooth(.5, .7, g.noise(g.xyz(uv.x * 7.0, uv.y * .5, s.x * 70), 1.0, 4.0)) * .7); foot = g.m('EXPONENT', uv.y * -2.4); base = soil(g, base, foot * .5); return solid(g, base, .82, g.bump(h * .35 - gap * 1.6 + bat * 1.2, .012), .3)
def m_dark(g): c, _ = g.rgba('c'); return solid(g, c * g.mix(.4, 1.4, g.noise(g.geo('Position'), 1.2, 3.0)), .95, None, .1)
def m_cloth_window(g):
    uv = g.attr('uv'); c0, _ = g.rgba('c'); op, _ = g.rgba('o'); s = g.attr('s'); w = op.z * 64.0; n = g.noise(g.xyz(uv.x, uv.y, s.x * 60), 3.0, 4.0); x = g.m('ABSOLUTE', uv.x - op.x * 64.0) / (op.x * 64.0); fr = g.m('ADD', g.smooth(.90, .92, x), g.smooth(.055, .035, x), clamp=True); bars = g.smooth(.045, .03, g.m('ABSOLUTE', g.m('PINGPONG', uv.y, .55) - .275)); fr = g.m('MAXIMUM', fr, bars); c = c0 * g.mix(.55, 1.25, n); weave = g.noise(g.xyz(uv.x * 40, uv.y * 40, 0), 1.0, 2.0); c = g.mix(c, (.10, .075, .05), fr); return solid(g, c, .6, g.bump(n * .5 + fr * .8 + weave * .02, .03), .35)
def m_glass(g):
    uv = g.attr('uv'); s = g.attr('s'); k = .105; row = g.m('FLOOR', uv.y / (k * .87)); x = uv.x / k + g.m('MODULO', row, 2.0) * .5; i = g.m('FLOOR', x); dx = x - i - .5; dy = (uv.y / (k * .87) - row - .5) * .87; rr = g.m('SQRT', dx * dx + dy * dy); lead = g.smooth(.43, .47, rr); r = g.white(g.xyz(i, row, s.x * 80), True); c = g.mix(g.xyz(.030, .036, .030) * g.mix(.5, 1.6, r.x), (.10, .10, .095), lead); return solid(g, c, g.mix(.10, .6, lead), g.bump(rr * g.mix(.3, 1.0, r.y) + g.noise(uv, 9.0, 2.0) * .5 + lead * .5, .012), .6)
SPOTS = None      # wet places and dirt of the street list near the camera, painted into one picture: red water, green straw and dung, blue refuse, alpha chips and dust
def spots():
    l = [q for L in SRC.get('lists', []) for q in L.get('puddles', [])]; c = SRC['cams'][o.cam]; n, half = 4096, 90.0; px = 2 * half / n; a = np.zeros((n, n, 4), np.float32)
    if not l: return None
    for x, z, r, k in l:
        u, v = (x - c[0] + half) / px, (z - c[2] + half) / px; R = r * 1.25 / px; i0, i1, j0, j1 = int(max(0, v - R)), int(min(n, v + R + 1)), int(max(0, u - R)), int(min(n, u + R + 1))
        if i0 >= i1 or j0 >= j1: continue
        d = np.hypot(np.arange(i0, i1)[:, None] + .5 - v, np.arange(j0, j1)[None] + .5 - u) / R; w = a[i0:i1, j0:j1, int(k)]; np.maximum(w, np.clip(1 - d, 0, 1), out=w)
    p = os.path.join(os.path.dirname(os.path.abspath(o.out)), '%s_%d_spots.png' % (SRC['view'], o.cam)); save(p, (np.concatenate([a[..., :3], 1 - a[..., 3:] * .5], -1) * 255 + .5).astype(np.uint8)); return p, (c[0] - half, c[2] - half, 2 * half)
def spotted(g, P, base, rough, high, h, f):      # edges broken by noise; water fills the low places first and lies flat
    pic, (x0, z0, wide) = SPOTS; m, chips = g.pic(pic, g.xyz((P.x - x0) / wide, 1.0 - (P.y * -1.0 - z0) / wide), False, 'EXTEND'); rag = (g.noise(P, 1.7, 5.0, .62, 21.0) - .5) * 1.1 + (f - .5) * .35; straw = g.noise(g.xyz(P.x * 9.0, P.y * 9.0, 0), 1.0, 3.0, .7)
    wet = g.smooth(.20, .52, m.x + rag * g.smooth(.0, .15, m.x)); pool = g.smooth(.42, .58, m.x + rag * g.smooth(.0, .15, m.x) * .8 - (h - .5) * .5); dung = g.smooth(.22, .60, m.y + rag * g.smooth(.0, .15, m.y)); junk = g.smooth(.28, .62, m.z + rag * g.smooth(.0, .15, m.z)); chip = g.smooth(.25, .65, (1.0 - chips) * 2.0 + rag * g.smooth(.0, .15, (1.0 - chips) * 2.0))
    base = g.mix(base, g.mix((.060, .042, .026), (.215, .160, .075), straw), dung * .85); base = g.mix(base, g.mix((.050, .044, .030), (.140, .120, .070), straw), junk * .70); base = g.mix(base, (.300, .235, .150), chip * .6); base = base * g.mix(1.0, .46, wet); rough = g.mix(g.mix(rough, .90, dung), .30, wet); rough = g.mix(rough, .035, pool); high = g.mix(high + dung * straw * .5, .5, pool)
    return base, rough, high
sys.path.insert(0, os.path.join(o.root, 'tools', 'art')); import street_nodes as street
def dirt_maps(): d = SRC.get('dirt'); return d and (os.path.join(o.scene, d['a']), os.path.join(o.scene, d['b']), d['box'])
def m_slab(g):      # clean stone first; dirt, wear and the tone of each slab: tools/art/street_nodes.py, docs/SURFACES.md section O
    uv = g.attr('uv'); q, edge = g.rgba('c'); P = g.geo('Position'); c, d, h, t = g.photo('stone_fine', g.xyz(uv.x / 1.7, uv.y / 1.7)); c2, d2, h2, t2 = g.photo('stone_hewn', g.xyz(uv.y / 1.9, uv.x / 1.9)); f = g.noise(P, 5.0, 4.0, .65); st = g.mix(c / tuple(t['mean']), c2 / tuple(t2['mean']), g.smooth(.4, .7, q.y) * .6)
    base = g.vm('POWER', st, (.85, .85, .85)) * (.275, .256, .222); rough = .66 + (h - .5) * .2; high = h * .5 + h2 * .5 + f * .3
    base, rough, high = street.slab(g, base, rough, high, P, q, edge * .4, dirt_maps(), os.path.join(CITY, 'street', 'grime.webp'))
    if SPOTS: base, rough, high = spotted(g, P, base, rough, high, h, f)
    return solid(g, base, rough, g.bump(high, .010), .4)

# ---- ground: the classes of the map as colours, the photographs give the grain
ALBEDO = [[.12, .13, .05], [.208, .186, .156], [.225, .195, .155], [.21, .185, .15], [.21, .13, .087], [.27, .22, .155], [.150, .112, .075], [.082, .100, .042], [.118, .108, .058], [.105, .112, .052], [.30, .25, .175], [.27, .23, .18], [.23, .19, .14], [.088, .084, .044], [.155, .138, .070], [.100, .102, .050]]; GREEN = [1, 0, 0, 0, 0, 0, 0, 1, .7, .9, 0, 0, 0, .7, .8, 1]
def ground_maps():
    raw = np.fromfile(os.path.join(o.scene, 'maps.u8'), np.uint8); out = []; enc = lambda x: np.where(np.asarray(x) < .0031308, np.asarray(x) * 12.92, 1.055 * np.maximum(np.asarray(x), 1e-6) ** (1 / 2.4) - .055)
    lut = np.concatenate([enc(np.array(ALBEDO)), np.array(GREEN)[:, None]], 1); lut = np.vstack([lut, np.repeat(lut[:1], 240, 0)]); lut = (np.clip(lut, 0, 1) * 255 + .5).astype(np.uint8)
    for k in ('class_core', 'class_mid', 'class_far'):
        m = SRC['maps'][k]; p = os.path.join(os.path.dirname(os.path.abspath(o.out)), SRC['view'] + '_' + k + '.png'); a = raw[m['at']:m['at'] + m['w'] * m['h']].reshape(m['h'], m['w']); save(p, lut[a]); out.append((p, m['box']))
    return out
def m_ground(g):
    P = g.geo('Position'); x, y = P.x, P.y; jx = (g.noise(P, .35, 4.0, .6, 0, True) - (.5, .5, .5)); c = gr = None
    for p, b in reversed(MAPS):      # row 0 of a map is its north edge: z = b[1]
        jit = 3.0 if b[2] < 5000 else 14.0 if b[2] < 20000 else 60.0; q = g.xyz((x + jx.x * jit - b[0]) / b[2], 1.0 - (y * -1.0 + jx.y * jit - b[1]) / b[3]); a, al = g.pic(p, q, True, 'EXTEND')
        if c is None: c, gr = a, al; continue
        e = g.m('MAXIMUM', g.m('ABSOLUTE', q.x - .5), g.m('ABSOLUTE', q.y - .5)); k = g.smooth(.497, .485, e); c = g.mix(c, a, k); gr = g.mix(gr, al, k)
    far, fd, fh, ft = g.photo('grass_far', g.xyz(x / 15.0, y / 15.0)); near, nd, nh, nt = g.photo('grass_near', g.xyz(x / 2.0, y / 2.0)); dry, dd, dh, dt = g.photo('grass_dry', g.xyz(x / 2.0, y / 2.0), 1.0); road, rd, rh, rt = g.photo('road', g.xyz(x / 3.0, y / 3.0)); so, sd, sh, st = g.photo('soil', g.xyz(x / 2.0, y / 2.0)); big = g.noise(P, .010, 5.0, .6); mid = g.noise(P, .12, 4.0)
    grass = g.mix(near / tuple(nt['mean']), dry / tuple(dt['mean']) * (1.35, 1.12, .95), g.smooth(.45, .70, mid * .6 + big * .4) * .6) * g.mix((1.0, 1.0, 1.0), far / tuple(ft['mean']), .5); earth = g.mix(road / tuple(rt['mean']), so / tuple(st['mean']), g.smooth(.5, .65, mid) * .7); patchy = g.noise(P, .035, 6.0, .62, 4.0); c = c * g.mix(earth, grass, gr) * g.mix(.78, 1.20, big) * g.mix(.88, 1.12, mid) * g.mix(g.mix((.80, .88, .72), (1.22, 1.06, .96), g.smooth(.38, .62, patchy)), (1.0, 1.0, 1.0), g.smooth(.5, .2, gr)); far_road = g.smooth(1500.0, 2300.0, g.vm('LENGTH', g.xyz(x, y))) * g.smooth(.3, .1, gr); c = g.mix(c, c * (.72, .74, .74), far_road)
    high = g.smooth(180.0, 420.0, P.z + (big - .5) * 160.0); c = g.mix(c, g.mix((.060, .075, .034), (.125, .118, .066), g.smooth(.42, .62, g.noise(P, .0021, 6.0, .6))), high * .85)      # April woods and rough grazing above the fields
    rough, rise = .95, g.mix(rh, nh, gr) + mid * 2.0
    if dirt_maps(): c, rough, rise = street.earth(g, c, rough, rise, P, dirt_maps(), os.path.join(CITY, 'street', 'grime.webp'))
    if SPOTS: c, rough, rise = spotted(g, P, c, rough, rise, g.mix(rh, nh, gr), g.noise(P, 5.0, 4.0, .65))
    return solid(g, c, rough, g.bump(rise, .03), .15)
def m_water(g):      # two sets of ripples travel through each other
    P = g.geo('Position'); t = g.n('ShaderNodeValue'); t.name = 'hour'; t.outputs[0].default_value = 0.0; t = X(g, 'f', t.outputs[0]); n = g.noise(g.xyz(P.x * .8 - t * .55, P.y * 1.2 + t * .20, t * .22), 1.1, 4.0, .55) * .55 + g.noise(g.xyz(P.x * .9 + t * .35, P.y * .8 + t * .42, t * .25 + 40.0), 1.6, 4.0, .55) * .45; big = g.noise(P, .05, 3.0); return solid(g, g.mix((.040, .045, .026), (.065, .062, .036), big), .045, g.bump(n * g.mix(.3, 1.0, big), .035), .5)
def m_leaf(g):
    c, _ = g.rgba('c'); r = g.attr('rnd', True, False) + g.attr('rnd', False, False); c = c * g.mix((.62, .70, .70), (1.10, .98, .82), r); b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .3; t = g.n('ShaderNodeBsdfTranslucent'); g.put(t.inputs[0], c * (1.5, 1.6, .7)); m = g.n('ShaderNodeMixShader'); m.inputs[0].default_value = .36; g.L.new(b.outputs[0], m.inputs[1]); g.L.new(t.outputs[0], m.inputs[2]); return m.outputs[0]
def m_bark(g): uv = g.attr('uv'); c, d, h, t = g.photo('bark_grey', uv); return solid(g, c * .85, .9, g.bump(h, .02), .15)

# ---- the named materials of landmarks, joinery and quays (src/world/materials/stone.js)
sys.path.insert(0, os.path.join(o.root, 'tools', 'art'))
try: from cloth_nodes import cloth as woven      # threads, uneven dye and stains of every cloth in the open (docs/SURFACES.md section N)
except ImportError: woven = None
def m_cloth(name):
    def f(g):
        uv = g.attr('uv'); c4, _ = g.rgba('c'); c, h = woven(g, name, c4 * 2.0, uv, g.geo('Position'), os.path.join(CITY, 'cloth')); return solid(g, c, .88, g.bump(h, .0006), .25, 0.0, c * .28)
    return f
def m_named(name):
    if woven and name in ('cloth_awning', 'cloth_dyed', 'cloth_canvas', 'cloth_banner'): return m_cloth(name)
    if name in ('ware_skin', 'ware_leaf'):
        def f(g): c4, ao = g.rgba('c'); uv = g.attr('uv'); c, r, n, thru = street.ware(g, name, c4, ao, uv, g.geo('Position'), os.path.join(CITY, 'wares')); return solid(g, c, r, n, .35, 0.0, thru and thru * .45)
        return f
    s = SRC['named'].get(name) or SRC['named'].get('stone_serena'); two = s.get('two'); T = SRC['table']
    def f(g):
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); tint = c4 * 2.0; sz = T[s['l']]['size']; k = s.get('k', 1.0); m1 = g.noise(P, .45, 4.0); m2 = g.noise(P, 1.9, 4.0); j = s.get('j'); q = uv; tone = 1.0; joint = None
        if j and name not in ('stone_pietraforte',):
            b = g.n('ShaderNodeTexBrick', offset=.5); g.put(b.inputs['Vector'], uv + (jit3(name)) + (g.noise(P, .7, 1.0, .5, 0, True) - (.5, .5, .5)) * .02); g.put(b.inputs['Color1'], (0.0, 0, 0)); g.put(b.inputs['Color2'], (1.0, 1, 1)); g.put(b.inputs['Mortar'], (.5, .5, .5)); g.put(b.inputs['Scale'], 1.0); g.put(b.inputs['Mortar Size'], j[2] * .5); g.put(b.inputs['Mortar Smooth'], .3); g.put(b.inputs['Brick Width'], j[0]); g.put(b.inputs['Row Height'], j[1]); r = X(g, 'v', b.outputs['Color']).x; joint = X(g, 'f', b.outputs['Fac']); tone = 1.0 + (r - .5) * 2.0 * s.get('tone', .1); q = uv + g.xyz(r * 5.0, r * 3.0)
        c, d, h, t = g.photo(s['l'], q / sz); pat = g.vm('POWER', c / tuple(t['mean']), (k, k, k)); base = pat * tuple(s['c']) * tone; rough = d.z * s['r'][1] + s['r'][0]
        if two and two[0] != s['l']: c2, d2, h2, t2 = g.photo(two[0], (q * .83 + (3.0, 3.0, 0.0)) / T[two[0]]['size']); w = g.smooth(.44, .62, m2 * .6 + m1 * .4) * two[1]; base = g.mix(base, c2 / tuple(t2['mean']) * tuple(v * .92 for v in s['c']), w); h = g.mix(h, h2, w)
        if name in ('stone_pietraforte', 'stone_serena', 'stone_rubble'): base = base * g.mix(.72, 1.26, X(g, 'f', g.n('ShaderNodeNewGeometry').outputs['Random Per Island']))
        base = base * tint * g.mix(.84, 1.14, m1) * g.mix(.93, 1.07, m2)
        if joint is not None: base = base * g.mix(1.0, .42, joint)
        wear = s.get('w', 0)
        if wear: N = g.geo('Normal'); up = g.smooth(.3, .9, N.z); st = g.noise(P * (3.2, 3.2, .16), 1.0, 5.0, .65); wide = g.noise(P * (.5, .5, .12), 1.0, 4.0); grime = g.m('ADD', g.smooth(.44, .72, st * .7 + wide * .3) * .85, up * .55, clamp=True) * wear * .85; base = g.mix(base, base * (.34, .30, .24), grime); shade = g.smooth(.55, .15, ao); base = g.mix(base, base * (.62, .57, .50), shade * .6)      # soot and moss keep where rain does not wash
        if s['l'].startswith('marble') and wear:
            own = g.white(g.xyz(X(g, 'f', g.n('ShaderNodeNewGeometry').outputs['Random Per Island']) * 911.0, 2.0, 5.0), True); base = base * g.mix((.86, .87, .90), (1.10, 1.06, .98), own.x); base = g.mix(base, base * (1.0, .90, .72), g.smooth(.62, 1.0, own.y) * .6); side = g.smooth(.5, .1, g.m('ABSOLUTE', N.z)); run = g.noise(P * (5.5, 5.5, .11), 1.0, 5.0, .7); reach = g.noise(P * (.35, .35, .22), 1.0, 4.0); drip = g.smooth(.50, .66, run * .62 + reach * .38) * side; base = g.mix(base, base * (.50, .47, .41), drip * .75); crust = g.smooth(.80, .30, ao) * g.smooth(.38, .60, g.noise(P, 1.3, 6.0, .72)) * (1.0 - up); base = g.mix(base, (.050, .047, .042), crust * .72); rust = g.smooth(.60, .72, g.noise(P * (1.7, 1.7, .5), 1.0, 5.0, .6)) * side; base = g.mix(base, base * (1.0, .84, .62), rust * .45)
        depth = max(.004, s.get('relief', .012 if s['l'] in ('stone_fine', 'stone_hewn', 'rubble', 'wood_grey', 'wood_brown') else .004)); H = h if joint is None else h - joint * 1.2; N2 = g.bump(H, depth); tr = s.get('trans'); return solid(g, base, rough, N2, .5 if s['l'].startswith('marble') else .3, float(s.get('metal', 0)), None if not tr else tint * tuple(v * (s['c'][i] if s.get('transMul') else 1.0) for i, v in enumerate(tr)))
    return f
def jit3(n): return (len(n) * .37 % 1, len(n) * .61 % 1, 0.0)

def m_net(g):      # knotted twine, mesh of a thumb's breadth
    uv = g.attr('uv'); a, b = (uv.x + uv.y) / .045, (uv.x - uv.y) / .045; d = lambda q: g.m('ABSOLUTE', g.m('PINGPONG', q, .5)); w = g.m('MAXIMUM', g.smooth(.055, .035, d(a)), g.smooth(.055, .035, d(b))); c, _ = g.rgba('c'); b_ = g.n('ShaderNodeBsdfDiffuse'); g.put(b_.inputs[0], c * .75); t = g.n('ShaderNodeBsdfTransparent'); m = g.n('ShaderNodeMixShader'); g.put(m.inputs[0], w); g.L.new(t.outputs[0], m.inputs[1]); g.L.new(b_.outputs[0], m.inputs[2]); return m.outputs[0]
def m_smoke(g):      # a thin veil torn apart as it goes. uv: share of the way, side to side; s: metres along, own number
    uv = g.attr('uv'); s = g.attr('s'); t = g.n('ShaderNodeValue'); t.name = 'hour'; t = X(g, 'f', t.outputs[0]); a = uv.x; q = g.xyz(s.x * .30 - t * .28, uv.y * (a * 1.5 + .7) + s.y * 7.0, s.y * 3.0 + t * .05); n = g.noise(q, 1.0, 6.0, .58); tear = g.mix(.28, .58, g.m('SQRT', a)); body = g.smooth(tear - .12, tear + .20, n); edge = g.smooth(1.0, .2, g.m('ABSOLUTE', uv.y) + (n - .5) * .7); k = body * edge * g.smooth(0.0, .03, a) * g.m('POWER', g.m('MAXIMUM', 1.0 - a, 0.0), 1.5) * s.z * .30
    b = g.n('ShaderNodeBsdfDiffuse'); g.put(b.inputs[0], (.34, .38, .45)); l = g.n('ShaderNodeBsdfTranslucent'); g.put(l.inputs[0], (.40, .42, .46)); m = g.n('ShaderNodeMixShader'); m.inputs[0].default_value = .6; g.L.new(b.outputs[0], m.inputs[1]); g.L.new(l.outputs[0], m.inputs[2]); tr = g.n('ShaderNodeBsdfTransparent'); z = g.n('ShaderNodeMixShader'); g.put(z.inputs[0], k); g.L.new(tr.outputs[0], z.inputs[1]); g.L.new(m.outputs[0], z.inputs[2]); return z.outputs[0]
WIND = (.95, .30)      # towards the east, as the machine's own air has it, city x and z
def smoke():
    if not SRC.get('smoke'): return
    cam = np.mean([c[:3] for c in SRC['cams']], 0, dtype=float); P, I, U_, S_ = [], [], [], []; d = np.array(WIND) / np.hypot(*WIND); side = np.array([-d[1], d[0]])
    def way(p, k, s, L): a = s / L; q = p[0] * .7 + p[2] * .3; c = np.array(p, float); c[1] += 1.15 * s ** .62 + math.sin(s * .33 + q) * .9 * a; r = d * s + side * (math.sin(s * .21 + q) * 2.6 + math.sin(s * .57 + q * 1.7) * .8) * a; c[0] += r[0]; c[2] += r[1]; return c
    for j, (x, y, z, k) in enumerate(SRC['smoke']):
        L = 26 + 34 * k; N_ = 40; o0 = len(P)
        for i in range(N_ + 1):
            a = (i / N_) ** 1.6; s = a * L; c = way((x, y, z), k, s, L); t = way((x, y, z), k, s + .4, L) - c; v = cam - c; e = np.cross(t / np.linalg.norm(t), v / np.linalg.norm(v)); e /= max(np.linalg.norm(e), .25); r = .34 + .085 * s * (.8 + .5 * k)
            for h in (-1, 1): P.append(c + e * h * r); U_.append((a, h)); S_.append((s, j * .37 + k, .6 + .4 * k))
            if i < N_: q = o0 + i * 2; I += [(q, q + 1, q + 2), (q + 2, q + 1, q + 3)]
    ob = mesh('smoke', zup(np.array(P, np.float32)), np.array(I), dict(uv=np.array(U_, np.float32), s=np.array(S_, np.float32)), material('smoke', m_smoke)); ob.visible_shadow = False; ob.visible_glossy = False; log('smoke', len(SRC['smoke']))
FLOCK = []
def birds():      # swifts and pigeons over the water ahead: each on its own round, banked into it; the shot moves them
    n = int(SRC.get('life', 0))
    if not n or not os.path.exists(os.path.join(o.scene, 'bird.glb')): return
    c = np.array(SRC['cams'][0], float); f = c[3:6] - c[:3]; f[1] = 0; f /= np.linalg.norm(f); r = np.array([-f[2], 0.0, f[0]]); rnd = np.random.default_rng(1505); me = next(mesh('bird', zup(a['POSITION']), ix, {}, material('bird', lambda g: solid(g, (.026, .021, .017), .6, None, .3)), link=False).data for _, a, ix in glb('bird.glb'))
    for i in range(n): d = rnd.uniform(28, 170); mid = c[:3] + f * d + r * rnd.uniform(-.55, .55) * d; mid[1] = c[1] - rnd.uniform(.05, .42) * d; mid[1] = max(mid[1], 47.0); ob = bpy.data.objects.new('bird %d' % i, me); COL.objects.link(ob); ob.rotation_mode = 'QUATERNION'; FLOCK.append((ob, mid, rnd.uniform(9, 26), rnd.uniform(9.5, 15) * rnd.choice((-1, 1)), rnd.uniform(0, 6.28), rnd.uniform(.4, 1.6)))
    fly(0.0, 0); log('birds', n)
def fly(t, frame, key=False):
    from mathutils import Matrix, Vector
    for ob, mid, R_, v, ph, up in FLOCK:
        a = ph + v / R_ * t; w = 1 if v > 0 else -1; x = mid + np.array([math.cos(a) * R_, math.sin(a * 1.7) * up, math.sin(a) * R_]); d = Vector((-math.sin(a) * w, -math.cos(a) * w, math.cos(a * 1.7) * up * .04)).normalized(); inn = Vector((-math.cos(a), math.sin(a), 0)); u = (Vector((0, 0, 1)) + inn * (v * v / R_ / 9.81) * .6).normalized(); y = u.cross(-d).normalized(); u = (-d).cross(y).normalized(); M = Matrix((y, -d, u)).transposed(); ob.location = (x[0], -x[2], x[1]); q = M.to_quaternion(); ob.rotation_quaternion = q
        if key: ob.keyframe_insert('location', frame=frame); ob.keyframe_insert('rotation_quaternion', frame=frame)
    for h in bpy.data.materials:
        if h.node_tree and 'hour' in h.node_tree.nodes: h.node_tree.nodes['hour'].outputs[0].default_value = t

# ---- people and litter
def m_person(n):
    def pic(name): p = os.path.join(o.root, 'data', 'florence', 'people', name + '.webp'); return p if os.path.exists(p) else p.replace('.webp', '_l.webp')
    def f(g):
        uv = g.attr('uv'); c, ao = g.rgba('c'); P = g.geo('Position')
        if n == 'straw': return solid(g, c * c, .6, None, .3, 0.0, c * c * .3)
        if n.startswith(('person_head_', 'person_hand_')) or n == 'person_flesh':
            if n != 'person_flesh': c, _ = g.pic(pic(n[12:] + ('_h' if 'head' in n else '_f')), uv, True)
            b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .52; b.inputs['Specular IOR Level'].default_value = .4; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (1.0, .35, .18); b.inputs['Subsurface Scale'].default_value = .006; return b.outputs[0]
        if n == 'person_eye': r = g.vm('LENGTH', uv); return solid(g, g.mix(g.mix((.01, .01, .01), c, g.smooth(.155, .185, r)), (.50, .44, .39), g.smooth(.50, .545, r)), .08, None, .5)
        if n == 'person_lash': b = solid(g, c, .6, None, .2); t = g.n('ShaderNodeBsdfTransparent'); m = g.n('ShaderNodeMixShader'); g.put(m.inputs[0], g.smooth(.45, .80, g.noise(g.xyz(uv.x * 150.0, 0, 0), 1.0, 1.0) - uv.y * .45) * .5); g.L.new(t.outputs[0], m.inputs[1]); g.L.new(b, m.inputs[2]); return m.outputs[0]
        if n == 'person_hair':
            s = g.noise(g.xyz(uv.x * 104.0, uv.y * 1.5, 0), 1.0, 2.0); b = solid(g, c * g.mix(.6, 1.4, s), .5, None, .4); t = g.n('ShaderNodeBsdfTransparent'); m = g.n('ShaderNodeMixShader'); g.put(m.inputs[0], g.smooth(.36, .50, s + .22 * (1.0 - uv.y))); g.L.new(t.outputs[0], m.inputs[1]); g.L.new(b, m.inputs[2]); return m.outputs[0]
        if n == 'person_coat':      # short hair of an animal: clumps, old stains, a gloss where it lies flat
            cl = g.noise(P, 26.0, 4.0); fine = g.noise(P, 210.0, 2.0); b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c * g.mix(.70, 1.18, g.noise(P, 5.0, 4.0)) * g.mix(.82, 1.14, cl) * g.mix(.78, 1.15, fine)); b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .3; b.inputs['Sheen Weight'].default_value = .18; b.inputs['Sheen Roughness'].default_value = .4; g.put(b.inputs['Normal'], g.bump(cl * .6 + fine * .4, .004)); return b.outputs[0]
        if n == 'person_horn': return solid(g, c * g.mix(.75, 1.2, g.noise(P, 40.0, 3.0)), .42, g.bump(g.noise(P, 90.0, 3.0), .0008), .5)
        if n == 'person_leather': return solid(g, c * g.mix(.7, 1.25, g.noise(P, 14.0, 4.0)), .55, g.bump(g.noise(P, 60.0, 3.0), .001), .4)
        big = g.noise(uv, 3.1, 4.0); mid = g.noise(uv, 17.0, 3.0); w = g.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL'); g.put(w.inputs['Vector'], uv); g.put(w.inputs['Scale'], 260.0); th = X(g, 'f', w.outputs[1]); col = c * g.mix(.72, 1.18, big) * g.mix(.88, 1.10, mid) * g.mix(.88, 1.08, th); b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], col); b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .15; b.inputs['Sheen Weight'].default_value = .25; b.inputs['Sheen Roughness'].default_value = .5; g.put(b.inputs['Normal'], g.bump(mid * .6 + g.noise(uv, 95.0, 2.0) * .3 + th * .1, .003)); return b.outputs[0]
    return f

# ---- meshes
def glb(name):
    p = os.path.join(o.scene, name); b = np.memmap(p, np.uint8, 'r'); n = int(b[12:16].view('<u4')[0]); j = json.loads(bytes(b[20:20 + n])); base = 28 + n; W = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4); D = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5122: 'i2', 5121: 'u1'}
    def arr(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(D[a['componentType']]); w = W[a['type']]; st = v.get('byteStride', t.itemsize * w); q = b[base + v['byteOffset']:base + v['byteOffset'] + v['byteLength']].view(t).reshape(-1, st // t.itemsize)[:, :w]; return q
    for m in j['meshes']: p = m['primitives'][0]; yield m['name'], {k: arr(i) for k, i in p['attributes'].items()}, arr(p['indices']).reshape(-1, 3)
TYPES = {2: ('FLOAT2', 'vector'), 3: ('FLOAT_VECTOR', 'vector'), 4: ('FLOAT_COLOR', 'color'), 1: ('FLOAT', 'value')}; TOTAL = [0, 0]
def mesh(name, pos, idx, attrs, mat, normals=None, link=True):
    me = bpy.data.meshes.new(name); nv, nt = len(pos), len(idx); me.vertices.add(nv); me.vertices.foreach_set('co', np.ascontiguousarray(pos, np.float32).ravel()); me.loops.add(nt * 3); me.loops.foreach_set('vertex_index', np.ascontiguousarray(idx, np.int32).ravel()); me.polygons.add(nt); me.polygons.foreach_set('loop_start', np.arange(0, nt * 3, 3, np.int32)); me.update(calc_edges=False)
    for k, a in attrs.items():
        a = np.ascontiguousarray(a); w = 1 if a.ndim == 1 else a.shape[1]; ty, f = TYPES[w]
        if a.dtype == np.uint8 and w == 4: q = me.attributes.new(k, 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', (a.astype(np.float32) / 255).ravel()); continue
        q = me.attributes.new(k, ty, 'POINT'); q.data.foreach_set(f, a.astype(np.float32).ravel())
    if normals is not None: q = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.ascontiguousarray(normals, np.float32).ravel())
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); TOTAL[0] += nt; TOTAL[1] += nv
    if link: COL.objects.link(ob)
    return ob
U = lambda a: a.astype(np.float32) / 65535
def add_all():
    for f in ('walls', 'roofs', 'openings'):
        for n, a, i in glb(f + '.glb'):
            fn = m_wall(n) if n.startswith('wall_') else dict(roof=m_roof, trim=m_trim, boards=m_boards, dark=m_dark, cloth_window=m_cloth_window, glass=m_glass)[n]; at = dict(uv=a['TEXCOORD_0'], c=U(a['COLOR_0']), s=np.column_stack([U(a['TEXCOORD_1']), U(a['TEXCOORD_2'])[:, :1]]).astype(np.float32))
            if n.startswith('wall_') or n == 'cloth_window': at['o'] = np.column_stack([U(a['TEXCOORD_3']), U(a['TEXCOORD_4'])])
            mesh(n, zup(a['POSITION']), i, at, material(n, fn))
    log('houses')
    for f in ('shore', 'joinery', 'landmarks', 'people', 'litter'):
        if not os.path.exists(os.path.join(o.scene, f + '.glb')): continue
        for n, a, i in glb(f + '.glb'): mesh(f + ' ' + n, zup(a['POSITION']), i, dict(uv=a['TEXCOORD_0'], c=a['COLOR_0']), named('shore:' + n if f == 'shore' and n == 'stone_pietraforte' else n), zup(a['NORMAL']))
        log(f)
    for n, a, i in glb('ground.glb'): mesh(n, zup(a['POSITION']), i, {}, material(n, m_ground))
    for n, a, i in glb('water.glb'): mesh(n, zup(a['POSITION']), i, {}, material(n, m_water))
    if os.path.exists(os.path.join(o.scene, 'paving.glb')):
        for n, a, i in glb('paving.glb'): mesh(n, zup(a['POSITION']), i, dict(uv=a['TEXCOORD_0'], c=a['COLOR_0']), material(n, m_slab), zup(a['NORMAL']) if 'NORMAL' in a else None)
    log('ground, water, paving')
NM = {}
def named(n):
    if n not in NM and (n.startswith('person') or n == 'straw'): NM[n] = material('n_' + n, m_person(n))
    if n not in NM: NM[n] = material('n_' + n, m_net if n == 'net' else m_rubble(5) if n == 'shore:stone_pietraforte' else m_flat(n.endswith('field')) if n.startswith('tile_flat') else m_rubble(SRC['named'][n]['mixed']) if SRC['named'].get(n, {}).get('mixed') in (1, 12) else m_plain_tile(n == 'roof_embrice') if n.startswith('roof_') and n != 'roof_lead' else m_named(n))
    return NM[n]

# ---- lists of things that stand more than once, as in the package (docs/HANDOVER.md): parts with their own origin, 16 numbers a thing
def nodes_of(name):
    b = np.memmap(os.path.join(o.scene, name), np.uint8, 'r'); n = int(b[12:16].view('<u4')[0]); j = json.loads(bytes(b[20:20 + n])); base = 28 + n; W = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4); D = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5122: 'i2', 5121: 'u1'}
    def arr(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(D[a['componentType']]); w = W[a['type']]; st = v.get('byteStride', t.itemsize * w); return b[base + v['byteOffset']:base + v['byteOffset'] + v['byteLength']].view(t).reshape(-1, st // t.itemsize)[:, :w]
    for d in j['nodes']:
        for p in j['meshes'][d['mesh']]['primitives']: yield j['materials'][p['material']]['name'], np.array(d.get('translation', (0, 0, 0)), np.float32), {k: arr(i) for k, i in p['attributes'].items()}, arr(p['indices']).reshape(-1, 3)
def m_runoff(rim):      # waste water of the dyers on the ground: dark, glossy, with gaps and ragged edges; rim is the soaked earth beside it
    def f(g):
        P = g.geo('Position'); c, _ = g.rgba('c'); n = g.noise(P, 7.0, 5.0, .65); fine = g.noise(P, 38.0, 3.0, .6); k = n * .7 + fine * .3; thin = (c + (.050, .036, .024)) * .5; water = solid(g, (.060, .044, .032) if rim else g.mix((.046, .036, .027), g.mix(thin, (.046, .036, .027), .55), g.smooth(.50, .72, n)), g.mix(.28, .62, fine) if rim else g.mix(.03, .16, g.smooth(.45, .65, n)), g.bump(k, .006 if rim else .0012), .45)
        t = g.n('ShaderNodeBsdfTransparent'); m = g.n('ShaderNodeMixShader'); g.put(m.inputs[0], g.smooth(.40, .56, k) if rim else g.smooth(.30, .44, k)); g.L.new(t.outputs[0], m.inputs[1]); g.L.new(water, m.inputs[2]); return m.outputs[0]
    return f
def placed():
    from mathutils import Matrix, Quaternion
    S = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); B = S.inverted()
    for L in SRC.get('lists', []):
        R = np.fromfile(os.path.join(o.scene, L['file']), '<f4').reshape(-1, 16); assert len(R) == L['count']
        for k in np.unique(R[:, 0]).astype(int):
            kinds = {}
            for n, at, a, i in nodes_of(L['parts'][k]): kinds.setdefault(n, []).append((a['POSITION'] + at, a, i))
            for n, l in kinds.items():
                P = zup(np.concatenate([q[0] for q in l])); N_ = zup(np.concatenate([q[1]['NORMAL'] for q in l])); uv = np.concatenate([q[1]['TEXCOORD_0'] for q in l]); c = np.concatenate([q[1]['COLOR_0'] for q in l]); base = np.cumsum([0] + [len(q[0]) for q in l]); ix = np.concatenate([q[2].astype(np.int64) + base[m] for m, q in enumerate(l)]); dyed = n in ('cloth_awning', 'cloth_dyed'); made = {}
                for r in R[R[:, 0] == k]:
                    key = tuple(np.round(r[11:14], 3)) if dyed else 0
                    if key not in made: made[key] = mesh('thing ' + n, P, ix, dict(uv=uv, c=np.column_stack([c[:, :3] / 255.0 * r[11:14], c[:, 3] / 255.0]).astype(np.float32) if dyed else c), material('runoff_' + n, m_runoff(n == 'earth')) if os.path.basename(L['parts'][k]).startswith('l_dye') else named(n), N_, False).data
                    ob = bpy.data.objects.new('thing', made[key]); ob.matrix_world = S @ Matrix.LocRotScale(Vector(r[1:4].tolist()), Quaternion((r[7], r[4], r[5], r[6])), Vector(r[8:11].tolist())) @ B; COL.objects.link(ob)
        log('list', L['file'], len(R), 'things')

# ---- instances: one point a thing, geometry nodes put the thing there
def scatter(name, pts, attrs, protos, matrix=True):
    c = bpy.data.collections.new(name + ' things')
    for p in protos: c.objects.link(p)
    ob = mesh(name, pts, np.zeros((0, 3), np.int32), attrs, None); t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = t.nodes, t.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs[0].default_value = c; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; mp = N.new('GeometryNodeMeshToPoints'); L.new(gi.outputs[0], mp.inputs[0]); it = N.new('GeometryNodeInstanceOnPoints'); L.new(mp.outputs[0], it.inputs['Points']); L.new(ci.outputs[0], it.inputs['Instance']); it.inputs['Pick Instance'].default_value = True
    def attr(k, ty='FLOAT_VECTOR'): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs[0].default_value = k; return [e for e in q.outputs if e.enabled][0]
    L.new(attr('which', 'INT'), it.inputs['Instance Index']); cm = N.new('FunctionNodeCombineMatrix')
    for k, col in zip(('ax', 'ay', 'az', 'position'), range(4)):
        s = N.new('ShaderNodeSeparateXYZ')
        if k == 'position': L.new(N.new('GeometryNodeInputPosition').outputs[0], s.inputs[0])
        else: L.new(attr(k), s.inputs[0])
        for r in range(3): L.new(s.outputs[r], cm.inputs[col * 4 + r])
    st = N.new('GeometryNodeSetInstanceTransform'); L.new(it.outputs[0], st.inputs[0]); L.new(cm.outputs[0], st.inputs['Transform']); L.new(st.outputs[0], go.inputs[0]); m = ob.modifiers.new('put', 'NODES'); m.node_group = t; return ob
def lighter(name, P, ix, ratio):      # a tile for the distance: fewer triangles, every corner one of the old corners so that its map and wear stay true
    ob = mesh(name + ' light', P, ix, {}, None); m = ob.modifiers.new('less', 'DECIMATE'); m.ratio = ratio; g = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(g); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); e.to_mesh_clear(); v = v.reshape(-1, 3); TOTAL[0] -= len(ix); TOTAL[1] -= len(P); bpy.data.objects.remove(ob); near = np.array([np.argmin(((P - q) ** 2).sum(1)) for q in v]); t = near[t].reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; u, back = np.unique(t, return_inverse=True); return u, back.reshape(-1, 3)
def tiles():
    M = SRC['tiles']; R = np.fromfile(os.path.join(o.scene, M['file']), np.float32).reshape(-1, M['width'])
    if not len(R): return
    mat = material('tile', m_tile); shp = {n: (zup(a['POSITION']), a, i) for n, a, i in glb('tile_shapes.glb')}; names = [n for n in M['shapes'] if n in shp]; order = {M['shapes'].index(n): k for k, n in enumerate(sorted(names))}; protos = [mesh(n, shp[n][0], shp[n][2], dict(uv=shp[n][1]['TEXCOORD_0'], w=shp[n][1]['TEXCOORD_1'].astype(np.float32) / 65534), mat, None, False) for n in sorted(names)]
    kind = R[:, 0].astype(int); pos = zup(R[:, 4:7]); ax, ay, az = (zup(R[:, a:a + 3]) for a in (7, 10, 13)); lo = np.zeros((7, 3)); hi = np.zeros((7, 3))
    for k in order: q = np.asarray(shp[M['shapes'][k]][1]['POSITION']); lo[k], hi[k] = q.min(0), q.max(0)
    pl = R[:, 16:20]; n3 = zup(pl[:, :3]); d = np.full((len(R), 8), 0., np.float32)      # how the eight corners stand to the cutting plane
    for c in range(8): p = np.where([[c & 1, c & 2, c & 4]], hi[kind], lo[kind]); w = pos + ax * p[:, :1] + ay * p[:, 1:2] + az * p[:, 2:3]; d[:, c] = (w * n3).sum(1) + pl[:, 3]
    whole = d.max(1) <= 0; cutm = (d.min(1) < 0) & ~whole; dist = np.min([np.linalg.norm(R[:, 4:7] - np.array(c[:3]), axis=1) for c in SRC['cams']], 0); afar = cutm & (dist > 160); whole |= afar & (d.mean(1) < 0); cutm &= ~afar      # far off a tile stays whole or goes
    bake = o.bake == 1 or (o.bake < 0 and o.shot); nearby = np.ones(len(R), bool)
    if bake: cutm |= whole; whole = np.zeros(len(R), bool); nearby = dist < o.near
    cell = np.where(kind == 6, 100, R[:, 2]); at = lambda s: dict(cell=cell[s].astype(np.float32), mir=R[s, 3], tone=R[s, 20:23], old=R[s, 23])
    # prototypes hold z-up corners; a tile's own axes X, Y, Z go to x, y, z of the shape before that turn: shape z-up (x, -z, y) -> x*X + y'*(-Z) + z'*Y
    e = at(whole); e.update(which=0, ax=ax[whole], ay=-az[whole], az=ay[whole]); e.pop('which'); ob = scatter('tiles', pos[whole], e, protos); q = ob.data.attributes.new('which', 'INT', 'POINT'); q.data.foreach_set('value', np.array([order.get(k, 0) for k in kind[whole]], np.int32)); V, I, B = [], [], {k: [] for k in ('uv', 'w', 'cell', 'mir', 'tone', 'old')}; nv = 0
    for k, close in [(k, c) for k in order for c in (True, False)]:
        s = np.where(cutm & (kind == k) & (nearby == close))[0]
        if not len(s): continue
        pick, ix = slice(None), np.asarray(shp[M['shapes'][k]][2]).astype(np.int64)
        if not close and len(ix) > 60: pick, ix = lighter(M['shapes'][k], np.asarray(shp[M['shapes'][k]][1]['POSITION']), ix, .12)
        P = np.asarray(shp[M['shapes'][k]][1]['POSITION'])[pick]; w = pos[s][:, None] + ax[s][:, None] * P[None, :, :1] + ay[s][:, None] * P[None, :, 1:2] + az[s][:, None] * P[None, :, 2:3]; dd = np.maximum((w * n3[s][:, None]).sum(2) + pl[s, 3:4], 0); y = ay[s] / np.linalg.norm(ay[s], axis=1, keepdims=True); ny = (n3[s] * y).sum(1); along = np.abs(ny) > .3; step = np.where(along[:, None], y / np.where(along, ny, 1)[:, None], n3[s]); w -= dd[..., None] * step[:, None]; m = P.shape[0]
        V.append(w.reshape(-1, 3)); I.append((ix[None] + (np.arange(len(s)) * m)[:, None, None] + nv).reshape(-1, 3)); nv += m * len(s); a = shp[M['shapes'][k]][1]; B['uv'].append(np.tile(a['TEXCOORD_0'][pick], (len(s), 1))); B['w'].append(np.tile(a['TEXCOORD_1'][pick].astype(np.float32) / 65534, (len(s), 1)))
        for key, val in at(s).items(): B[key].append(np.repeat(val, m, 0))
    if V: mesh('tiles cut', np.concatenate(V), np.concatenate(I), {k: np.concatenate(v) for k, v in B.items()}, mat)
    log('tiles', int(whole.sum()), 'whole', int(cutm.sum()), 'cut or laid')

# ---- trees: leaves as small polygons drawn from the photographed twigs, so that no ray has to ask a picture
def trees():
    base = os.path.join(o.root, 'data', 'plants'); base = base if os.path.exists(os.path.join(base, 'plants.bin')) else os.path.join(o.root, 'data', 'common', 'trees'); fn = 'plants' if 'plants' in os.path.basename(base) else 'trees_mesh'; J = json.load(open(os.path.join(base, fn + '.json'))); raw = open(os.path.join(base, fn + '.bin'), 'rb').read(); raw = gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw; tw = load(os.path.join(base, 'twigs_c.webp')); th, twd = tw.shape[:2]; Rn = np.random.default_rng(5)
    def part(p, leaf):
        a, nv, nt = p; P = np.frombuffer(raw, '<i2', nv * 3, a).reshape(-1, 3) / 500; a += nv * 9; a += a % 2; uv = np.frombuffer(raw, '<i2', nv * 2, a).reshape(-1, 2) / 4096; a += nv * 4; ix = np.frombuffer(raw, '<u2', nt * 3, a).reshape(-1, 3); a += nt * 6; return P, uv, ix, (np.frombuffer(raw, np.uint8, nv * 3, a).reshape(-1, 3) / 42 if leaf else None)
    CALM = {0: (1.04, 1, .70), 1: (.90, 1, .62), 8: (.90, 1, .62), 11: (.90, 1, .62)}
    def leaves(m, sp, most, size):
        P, uv, ix, tint = part(m['leaf'], True); a, b, c = P[ix[:, 0]], P[ix[:, 1]], P[ix[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; n = most * 4; t = Rn.choice(len(ix), n, p=area / area.sum()); r = Rn.random((n, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; w = np.column_stack([1 - r.sum(1), r]); q = (uv[ix[t]] * w[..., None]).sum(1); px = tw[np.clip((q[:, 1] % 1 * th).astype(int), 0, th - 1), np.clip((q[:, 0] % 1 * twd).astype(int), 0, twd - 1)]; ok = px[:, 3] > 110; share = ok.mean(); t, w, px = t[ok][:most], w[ok][:most], px[ok][:most]; n = len(t); full = area.sum() * share; k = max(size, math.sqrt(full / n / .55))      # as much leaf as the photographed cards hold
        p = (P[ix[t]] * w[..., None]).sum(1); N = np.cross(b - a, c - a)[t]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; N += Rn.normal(0, .45, N.shape); N /= np.linalg.norm(N, axis=1, keepdims=True); d = np.cross(N, Rn.normal(0, 1, N.shape)); d /= np.linalg.norm(d, axis=1, keepdims=True); e = np.cross(N, d); L = (k * Rn.uniform(.7, 1.3, n))[:, None]; V = np.stack([p - d * L * .5, p + e * L * .26, p + d * L * .5 + N * L * .08, p - e * L * .26], 1).reshape(-1, 3); I = (np.array([[0, 1, 2], [0, 2, 3]])[None] + (np.arange(n) * 4)[:, None, None]).reshape(-1, 3)
        col = lin(px[:, :3].astype(np.float32)) * (tint[ix[t]] * w[..., None]).sum(1); lum = (col * (.21, .72, .07)).sum(1, keepdims=True); col = col * .58 + lum * np.array(CALM.get(sp, (1.04, 1, .50))) * .42; col *= Rn.uniform(.75, 1.2, (n, 1)); return zup(V), I, np.repeat(np.column_stack([col, np.ones(n)]), 4, 0)
    LOD = ((14000, .07), (3200, .12), (420, .30)); reach = (260, 1300); ML, MB = material('leaf', m_leaf), material('bark', m_bark); protos = []; slot = {}
    for sp, name in enumerate(J['order']):
        for sh in range(3):
            m = J['meshes'][sp * 3 + sh]
            if not m.get('leaf') or name == 'clump': continue
            for l, (most, size) in enumerate(LOD):
                V, I, C = leaves(m, sp, most, size); ob = mesh('%02d_%d_%d %s' % (sp, sh, l, name), V, I, dict(c=C.astype(np.float32)), ML, None, False)
                if l < 2 and m.get('bark'): P, uv, ix, _ = part(m['bark'], False); n = len(V); me = mesh('x', np.vstack([V, zup(P)]), np.vstack([I, ix + n]), dict(c=np.vstack([C, np.ones((len(P), 4))]).astype(np.float32), uv=np.vstack([np.zeros((n, 2)), uv]).astype(np.float32)), ML, None, False); me.data.materials.append(MB); me.data.polygons.foreach_set('material_index', np.r_[np.zeros(len(I), np.int32), np.ones(len(ix), np.int32)]); nm = ob.name; bpy.data.objects.remove(ob); me.name = nm; ob = me
                slot[(sp, sh, l)] = ob.name; protos.append(ob)
    if 'clump' in J['order']:      # a wood far off: a few oaks grown together
        ci = J['order'].index('clump')
        for sh in range(3):
            half = J['meshes'][ci * 3 + sh]['half']; H = J['meshes'][ci * 3 + sh]['h']; oak = J['order'].index('oak'); VV, II, CC = [], [], []; nv = 0
            for k in range(7): V, I, C = leaves(J['meshes'][oak * 3 + k % 3], oak, 420, .3); s = H / J['meshes'][oak * 3 + k % 3]['h'] * Rn.uniform(.7, 1.05); a = k * .9 + Rn.random(); rr = 0 if k == 0 else half * .62; V = V * (s * half / 7 / max(s, 1) if False else s) + np.array([math.cos(a) * rr, math.sin(a) * rr, 0]); C = C * np.array([*(np.ones(3) * Rn.uniform(.75, 1.15)), 1]); VV.append(V); II.append(I + nv); CC.append(C); nv += len(V)
            ob = mesh('%02d_%d_2 clump' % (ci, sh), np.vstack(VV), np.vstack(II), dict(c=np.vstack(CC).astype(np.float32)), ML, None, False); protos.append(ob)
            for l in range(3): slot[(ci, sh, l)] = ob.name
    if 'trees' not in SRC: return
    M = SRC['trees']; R = np.fromfile(os.path.join(o.scene, M['file']), np.float32).reshape(-1, M['width']).astype(np.float64); keep = np.zeros(len(R), bool); dist = np.full(len(R), 1e9)
    for c in SRC['cams']: c = np.array(c); d = R[:, :3] - c[:3]; D = np.linalg.norm(d, axis=1); aim = c[3:6] - c[:3]; aim /= np.linalg.norm(aim); half = math.atan(math.hypot(18, 9.6) / c[6]) + .05; keep |= (D < o.trees) & ((D < 120) | (np.arccos(np.clip((d @ aim) / np.maximum(D, 1), -1, 1)) < half + np.arctan(40 / np.maximum(D, 1)))); dist = np.minimum(dist, D)
    R, dist = R[keep], dist[keep]; h = lambda n: np.modf(np.abs(np.sin(n * 12.9898) * 43758.5453))[0]; r = R[:, 6]; sx = np.where(R[:, 5] == 7, 1, .72 + .52 * h(r * 17 + 1)) * R[:, 3]; sy = np.where(R[:, 5] == 7, 1, .76 + .46 * (h(r * 17 + 1) * .55 + h(r * 31 + 2) * .45)) * R[:, 3]; sp = R[:, 5].astype(int); shp_ = np.minimum((np.modf(np.modf(r * 977.13)[0] * 613.7)[0] * 3).astype(int), 2); lod = np.digitize(dist, reach); idx = {n: k for k, n in enumerate(sorted(p.name for p in protos))}; which = np.array([idx[slot[(a, b, c)]] for a, b, c in zip(sp, shp_, lod)], np.int32)
    if o.bake == 1 or (o.bake < 0 and o.shot):      # thousands of far trees as one fixed mesh of few, large leaves: a moving shot then has no list of them to walk in every frame
        far = dist > o.woods; V, I, C, W, nv = [], [], [], [], 0; c, s = np.cos(R[:, 4]), np.sin(R[:, 4]); ring = np.digitize(dist, (o.woods, 2600))
        for a in np.unique(sp[far]):
            for b in range(3):
                for l, (most, size) in ((1, (40, .6)), (2, (12, 1.0))):
                    k = np.where(far & (sp == a) & (shp_ == b) & (ring == l))[0]
                    if not len(k): continue
                    src = bpy.data.objects[slot[(a, b, 2)]].data; n = len(src.vertices) // 4; co = np.empty(len(src.vertices) * 3, np.float32); src.vertices.foreach_get('co', co); co = co.reshape(-1, 4, 3); col = np.empty(len(src.vertices) * 4, np.float32); src.attributes['c'].data.foreach_get(TYPES[4][1], col); col = col.reshape(-1, 4, 4); pick = Rn.choice(n, min(most, n), replace=False); q = co[pick]; mid = q.mean(1, keepdims=True); q = mid + (q - mid) * math.sqrt(n / len(pick)) * .92; P = q.reshape(-1, 3); m = len(P); x, y = P[:, 0], P[:, 1]
                    w = np.stack([R[k, 0:1] + (c[k, None] * x + s[k, None] * y) * sx[k, None], -R[k, 2:3] + (-s[k, None] * x + c[k, None] * y) * sx[k, None], R[k, 1:2] + P[:, 2] * sy[k, None]], -1); t = (np.array([[0, 1, 2], [0, 2, 3]])[None] + (np.arange(len(pick)) * 4)[:, None, None]).reshape(-1, 3); V.append(w.reshape(-1, 3)); I.append((t[None] + (np.arange(len(k)) * m)[:, None, None] + nv).reshape(-1, 3)); nv += m * len(k); C.append(np.tile(col[pick].reshape(-1, 4), (len(k), 1))); W.append(np.repeat(r[k], m))
        if V: mesh('woods', np.concatenate(V), np.concatenate(I), dict(c=np.concatenate(C).astype(np.float32), rnd=np.concatenate(W)), ML)
        log('woods', int(far.sum()), 'trees laid', nv // 2, 'triangles'); near = ~far; R, r, sx, sy, which, lod = R[near], r[near], sx[near], sy[near], which[near], lod[near]
    c, s = np.cos(R[:, 4]), np.sin(R[:, 4]); z = np.zeros_like(c); ob = scatter('trees', zup(R[:, :3]), dict(rnd=r, ax=np.column_stack([c * sx, -s * sx, z]), ay=np.column_stack([s * sx, c * sx, z]), az=np.column_stack([z, z, sy])), protos); q = ob.data.attributes.new('which', 'INT', 'POINT'); q.data.foreach_set('value', which); log('trees', len(R), 'of which near', int((lod == 0).sum()))

# ---- the flying machine: photographs of the craft folder, laid as in src/craft/shader.js
CRAFT = os.path.join(o.root, 'tex', 'craft'); KM = {}
def craft_tex(name):      # colour, (normal x, normal y, roughness, cavity), and what the alpha of the colour holds
    if name in KM: return KM[name]
    p = [os.path.join(CACHE, 'craft_' + name + e) for e in ('_c.png', '_d.png', '_h.png', '.json')]
    if not os.path.exists(p[3]):
        d = next(d for d in ('cine', '2048', '1024') if os.path.exists(os.path.join(CRAFT, d, name + '_a.webp'))); a, n = shrink(raw_rgba(os.path.join(CRAFT, d, name + '_a.webp')), o.tex), shrink(raw_rgba(os.path.join(CRAFT, d, name + '_n.webp')), o.tex); save(p[0], a[..., :3]); save(p[1], n); save(p[2], np.repeat(a[..., 3:], 3, -1)); s = max(1, a.shape[0] // 512); json.dump([float(v) for v in lin(a[::s, ::s, :3].astype(np.float32)).reshape(-1, 3).mean(0)], open(p[3], 'w'))
    KM[name] = (*p[:3], json.load(open(p[3]))); return KM[name]
def raw_rgba(p):      # the alpha carries data: read it apart from the colour
    k = oiio.ImageSpec(); k.attribute('oiio:UnassociatedAlpha', 1); i = oiio.ImageInput.open(p, k); a = i.read_image('uint8'); i.close(); return a if a.shape[2] == 4 else np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
def even_tint(name):      # the tint of a sheet without its broad clouds: seams, threads, creases and small stains stay
    p = os.path.join(CACHE, 'craft_' + name + '_even.png')
    if not os.path.exists(p):
        a = oiio.ImageBuf(craft_tex(name)[0]).get_pixels(oiio.FLOAT)[..., :3]; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); r = max(2, int(a.shape[1] * 75 / 3072)); b = a.copy()
        for ax in (0, 1):
            for _ in range(3): q = np.concatenate([np.repeat(b.take([0], ax), r + 1, ax), b, np.repeat(b.take([-1], ax), r, ax)], ax).cumsum(ax, dtype=np.float64); n = a.shape[ax]; b = ((q.take(range(2 * r + 1, 2 * r + 1 + n), ax) if q.shape[ax] >= 2 * r + 1 + n else None) - q.take(range(0, n), ax)) / (2 * r + 1)
        e = np.clip(a / (b / b.mean((0, 1))) ** .72, 0, 1); e = np.where(e <= .0031308, e * 12.92, 1.055 * e ** (1 / 2.4) - .055); save(p, (e * 255 + .5).astype(np.uint8))
    return p
def shot_uv(g, uv): e = g.sep(uv); return g.xyz(e[0], 1.0 - e[1])
def craft_pic(g, name, uv): t = craft_tex(name); q = shot_uv(g, uv); c, _ = g.pic(t[0], q, True); d, cav = g.pic(t[1], q, False); return c, d, cav
GREY = (.3, .5, .2)
def craft_normal(g, qx, qy, tan, k=1.0):      # q in the frame of the grain
    N = g.geo('Normal'); B = g.vm('NORMALIZE', tan - g.scale(N, g.vm('DOT_PRODUCT', tan, N))); T = g.vm('CROSS_PRODUCT', B, N); return g.vm('NORMALIZE', N + g.scale(T, qx * k) + g.scale(B, qy * k))
def dusty(g, c, rough, ny, cav, open_, k): d = g.smooth(.35, .95, ny) * (cav * .5 + .5) * g.smooth(.2, .7, open_) * k; return g.mix(c, (.30, .262, .205), d), g.mix(rough, .95, d * 2.0)
def m_craft(L):
    name = ('timber', 'pilot', 'iron', 'leather', 'rope', 'linen')[L]
    def f(g):
        uv = g.attr('uv'); u, v = uv.x, uv.y; vc, ao = g.rgba('c'); tan = g.attr('tan'); mean = craft_tex(name)[3]; ml = sum(a * b for a, b in zip(mean, GREY))
        if L < 2:      # every stretch of a pole takes its grain from another place in the picture
            q = v * 3.1 + g.m('SINE', u * 9.0 + v * 4.0) * .55; k = g.m('FLOOR', q); jump = lambda k: g.xyz(k * .754877 + g.m('SINE', k * 1.7) * .13, k * .569840 + g.m('SINE', k * 1.7) * .13); j0, j1 = jump(k), jump(k + 1.0); A0, M0, C0 = craft_pic(g, name, uv + j0); A1, M1, C1 = craft_pic(g, name, uv + j1); w = g.smooth(0.0, 1.0, g.smooth(.70, 1.0, q - k) * 1.6 - .3 + (C1 - C0) * .6); c, d, cav = g.mix(A0, A1, w), g.mix(M0, M1, w), g.mix(C0, C1, w); shift = j0 * 1.7
        else: c, d, cav = craft_pic(g, name, uv); shift = (0.0, 0.0, 0.0)
        c = c * {0: (1.12, 1.08, 1.25), 4: (.84, .90, 1.18)}.get(L, (1.0, 1.0, 1.0))
        if L == 3: c = g.mix(g.xyz(*[g.vm('DOT_PRODUCT', c, (.3, .55, .15))] * 3), c, .55) * .92
        e = g.sep(d); k = {2: .90, 1: .7}.get(L, 1.0); qx, qy, rough = (e[0] * 2 - 1) * k, (e[1] * 2 - 1) * k, e[2]
        if L < 4:      # a second, finer look at the same photograph
            uk = (3.0, 5.0, 1.0) if L < 2 else (3.7, 3.7, 1.0); A2, M2, C2 = craft_pic(g, name, uv * uk + (.37, .37, 0.0) + shift); r = g.vm('DOT_PRODUCT', A2, GREY) / ml; r = g.m('MINIMUM', g.m('MAXIMUM', r, .35), 1.8); c = c * g.mix(1.0, r, .22 if L == 1 else .42); e2 = g.sep(M2); k = {2: .25, 1: .22}.get(L, .55); qx, qy = qx + (e2[0] * 2 - 1) * k, qy + (e2[1] * 2 - 1) * k; cav = cav * g.mix(1.0, C2, .6); rough = rough + (e2[2] - .6) * .35
        if L == 1: rough = rough * .85 + .12
        if L == 4: a = u * (math.pi * 3); s_, c_ = g.m('SINE', a), g.m('COSINE', a); r = g.m('SQRT', g.m('ABSOLUTE', c_)); qx = qx + s_ * g.m('SIGN', c_) * .75 * (r * .65 + .35); c = c * g.mix(1.0, r * .54 + .46, .75)
        c = c * vc * 2.0 * g.mix(1.0, cav, .35) * g.mix(.72, 1.0, ao); N = craft_normal(g, qx, qy, tan); rough = g.m('MINIMUM', g.m('MAXIMUM', rough, .2), 1.0); metal, spec = 0.0, {1: .5, 2: .55, 3: .44}.get(L, .31)
        if L == 0: l = g.vm('DOT_PRODUCT', c, (.2126, .7152, .0722)); am = g.smooth(.72, .50, vc.z / g.m('MAXIMUM', vc.x, .001)); c = g.mix(c, g.mix((1.267, .945, .756), (1.48, .905, .52), am) * l, .80) * 2.15
        if L == 4: c = c * 1.9
        if L == 2: t = craft_tex(name); al, _ = g.pic(t[2], shot_uv(g, uv), False); al = al.x; bare = g.smooth(.45, 1.05, g.smooth(.62, 1.0, vc.z) * .80 + (al - .5) * .55); c = g.mix(c, g.xyz(.165, .150, .135) * (al * .6 + .7), bare * .75); metal = bare * .55; rough = g.mix(g.m('MAXIMUM', rough, .55), .48, bare)
        if L == 3: rough = g.m('MAXIMUM', rough, .5)
        c, rough = dusty(g, c, rough, N.z, cav, ao, .06 if L in (1, 4) else .13); return solid(g, c, rough, N, spec, metal)
    return f
def m_figure(L):      # the wooden pilot: three projections in the space of each part
    name = ('timber', 'pilot', 'iron', 'leather')[L]; wood = L < 2
    def f(g):
        uv = g.attr('uv'); u, v = uv.x, uv.y; vc, ao = g.rgba('c'); tan = g.attr('tan'); ex, nx = g.rgba('e'); depth = ex.z; N0 = g.geo('Normal'); nt = g.vm('DOT_PRODUCT', N0, tan); k = (2.0, 1.0) if wood else (2.5, 2.5); a, b = nx * nx, nt * nt; w = [g.m('MAXIMUM', 1.0 - a - b, 0.0), a, b * (.85 if wood else 1.0)]; w = [q * q * (q * .6 + .4) for q in w]; t = w[0] + w[1] + w[2] + 1e-5; w = [q / t for q in w]
        ua = g.xyz(u * k[0], v * k[1]); ub = g.xyz(depth * k[0] + .23, (v + .31) * k[1] + .23); uc = g.xyz(u * k[0] + .61, depth * k[1] + .61)
        if wood: p, q = g.m('FRACT', u) + .35, g.m('FRACT', depth) + .30; uc = g.xyz(g.m('SQRT', p * p + q * q) * 2.6 + .61, g.m('ARCTAN2', q, p) * .42 + .61)      # end grain: rings
        P3 = [craft_pic(g, name, e) for e in (ua, ub, uc)]; add = lambda i, P: P[0][i] * w[0] + P[1][i] * w[1] + P[2][i] * w[2]; c, d, cav = add(0, P3), add(1, P3), add(2, P3); fk = (3.0, 4.0, 1.0) if wood else (3.3, 3.3, 1.0); F = [craft_pic(g, name, e * fk + (.37, .37, 0.0)) for e in (ua, ub, uc)]; ml = sum(p * q for p, q in zip(craft_tex(name)[3], GREY)); r = g.m('MINIMUM', g.m('MAXIMUM', g.vm('DOT_PRODUCT', add(0, F), GREY) / ml, .35), 1.8); c = c * g.mix(1.0, r, .70 if wood else .62)
        sg = lambda x: g.m('SIGN', x + 1e-6); sy = g.m('GREATER_THAN', ex.x, .1) * 2.0 - 1.0; fd = .45 if wood else .55; q = lambda i, j: (g.sep(P3[i][1])[j] * 2 - 1 + (g.sep(F[i][1])[j] * 2 - 1) * fd) * w[i]; qx, qy = q(0, 0) * sy - q(1, 0) * sg(nx), q(0, 1) + q(1, 1); N = craft_normal(g, qx, qy, tan + (1e-4, 2e-4, 1e-4), 1.0 if wood else .75)
        if wood: c = c * (.90, .915, .985)
        else: l = g.vm('DOT_PRODUCT', c, (.3, .55, .15)); rub = g.smooth(.42, .85, vc.x); c = g.mix(g.xyz(l, l, l), c, rub * .12 + .34) * g.mix((.62, .59, .51), (.88, .80, .67), rub)
        c = c * vc * 2.0 * g.mix(1.0, cav, .45) * g.mix(.62, 1.0, ao); rough = g.sep(d)[2] * (.55 if wood else .45) + .44; return solid(g, c, g.m('MINIMUM', rough, 1.0), N, .45)
    return f
def m_sheet(k):      # the linen: seen from both sides, the sun comes through it
    def f(g):
        uv = g.attr('uv'); e, _ = g.rgba('e'); tan = g.attr('tan'); t = craft_tex('cloth' + 'RLT'[k]); A_, _ = g.pic(t[0], shot_uv(g, uv), True, 'EXTEND'); M, Mz = g.pic(t[1], shot_uv(g, uv), False, 'EXTEND'); thick, _ = g.pic(t[2], shot_uv(g, uv), False, 'EXTEND'); thick = g.m('MAXIMUM', thick.x * 4.0, 1.0); W0, Q0, V0 = craft_pic(g, 'linen', e); W1, Q1, V1 = craft_pic(g, 'linen', g.xyz(e.y * .93 + .31, e.x * .93 + .77)); P = g.xyz(e.x, e.y); s = g.smooth(.42, .58, g.noise(P, 1.3, 2.0)); W, Q = g.mix(W0, W1, s), g.mix(Q0, Q1, s); al = [g.pic(craft_tex('linen')[2], shot_uv(g, q), False)[0].x for q in (e, g.xyz(e.y * .93 + .31, e.x * .93 + .77))]; wa = g.mix(al[0], al[1], s)
        even, _ = g.pic(even_tint('cloth' + 'RLT'[k]), shot_uv(g, uv), True, 'EXTEND'); even = even * 2.0; tint = g.mix(even, A_ * 2.0, .45); l = g.vm('DOT_PRODUCT', tint, (.35, .5, .15)); tint = g.mix(g.xyz(l, l, l), tint, .80); le = g.vm('DOT_PRODUCT', even, (.35, .5, .15)); even = g.mix(g.xyz(le, le, le), even, .75)
        mt = uv * (2.87, 1.79, 1.0); brush = g.noise(mt * (2.2, 38.0, 1.0), 1.0, 4.0, .6) * .6 + g.noise(mt * (31.0, 1.7, 1.0), 1.0, 4.0, .6) * .4; size_ = g.mix(.86, 1.12, g.smooth(.30, .70, brush)); mend = 0.0; hem = 0.0
        for px, py, w_, h_, turn in ((.92, .74, .085, .065, .21), (1.93, 1.12, .060, .080, -.13), (1.42, .36, .045, .050, .4)): dx, dy = mt.x - px, mt.y - py; X_ = g.m('ABSOLUTE', dx * math.cos(turn) + dy * math.sin(turn)) + (brush - .5) * .006; Y_ = g.m('ABSOLUTE', dy * math.cos(turn) - dx * math.sin(turn)) + (brush - .5) * .006; d_ = g.m('MAXIMUM', X_ - w_, Y_ - h_); mend = mend + g.smooth(.0012, -.0012, d_); hem = hem + g.smooth(.0012, -.0012, d_) * g.smooth(-.012, -.009, d_)
        thick = thick + mend * .40 + hem * .55; tint = tint * g.mix(.95, 1.04, brush) * (1.0 - mend * .04) * (1.05, 1.0, .91); under = X(g, 'f', g.s_geo().outputs['Backfacing']); col = W * g.mix(tint, tint * (.93, .90, .84), under); lc_ = g.vm('DOT_PRODUCT', col, (.2126, .7152, .0722)); col = g.mix(g.xyz(lc_ * 1.06, lc_, lc_ * .88), col, .55) * .90
        face = 1.0 - under * 2.0; N = g.geo('Normal'); T = tan; B = g.scale(g.vm('CROSS_PRODUCT', N, T), face * (1.0 if k == 1 else -1.0)); m, q = g.sep(M), g.sep(Q); bx, by = (m[0] * 2 - 1) * 1.4, (m[1] * 2 - 1) * 1.4; fx, fy = (q[0] * 2 - 1) * .55, (q[1] * 2 - 1) * .55; a, b = (bx + fx, by + fy) if k < 2 else (by + fx, bx + fy); up = g.scale(N, face); Nn = g.scale(g.vm('NORMALIZE', up + g.scale(T, a) + g.scale(B, b)), face)
        tr = g.mix((1.0, 1.0, 1.0), W / (.440, .352, .212), .6) * (1.18, .84, .43) * even * size_ * (g.mix(.75, 1.35, 1.0 - wa) * .60 / g.m('POWER', thick, .95)); return solid(g, col, .92, Nn, .16, 0.0, tr)
    return f
G.s_geo = lambda s: s.memo.get('geo') or s.memo.setdefault('geo', s.n('ShaderNodeNewGeometry'))
def walkers():      # the people of a moving shot take their next step
    J = SRC.get('walk')
    if not J: return None
    obs = [bpy.data.objects['people ' + n] for n, _ in J['parts']]; raw = np.memmap(os.path.join(o.scene, J['file']), np.uint8, 'r'); size = sum(v * 18 for _, v in J['parts'])
    def step(i):
        at = min(i, J['frames'] - 1) * size
        for ob, (n, v) in zip(obs, J['parts']):
            P = np.array(raw[at:at + v * 12]).view('<f4').reshape(-1, 3); N = np.array(raw[at + v * 12:at + v * 18]).view('<i2').reshape(-1, 3) / 32000.0; at += v * 18; ob.data.vertices.foreach_set('co', np.ascontiguousarray(zup(P), np.float32).ravel()); ob.data.attributes['custom_normal'].data.foreach_set('vector', np.ascontiguousarray(zup(N), np.float32).ravel()); ob.data.update()
    return step
class Craft:
    def __init__(s):
        s.J = json.load(open(os.path.join(o.shot, 'shot.json'))); raw = np.memmap(os.path.join(o.shot, 'machine.bin'), np.uint8, 'r'); s.parts = []; at = 0
        for p in s.J['parts']:
            n, nt = p['verts'], p['tris']; get = lambda k, t, w, m: np.array(raw[p[k]:p[k] + np.dtype(t).itemsize * w * m].view(t)).reshape(m, w); uv, c, e, ix, lay = get('uv', '<f4', 2, n), get('colour', '<f4', 4, n), get('extra', '<f4', 4, n), get('index', '<u4', 3, nt), get('layer', 'u1', 1, n)[:, 0]
            for L in np.unique(lay):
                tri = ix[lay[ix[:, 0]] == L]; v = np.unique(tri); tri = np.searchsorted(v, tri)
                kind = 'sheet' if p['cloth'] else 'figure' if p['figure'] else 'craft'; k = 'RLT'.index(p['name'][-1]) if p['cloth'] else int(L); fn = dict(sheet=m_sheet, figure=m_figure, craft=m_craft)[kind](k); z = np.zeros((len(v), 3), np.float32); ob = mesh('%s %d' % (p['name'], L), z, tri, dict(uv=uv[v], c=c[v], e=e[v], tan=z, velocity=z), material('%s %d' % (kind, k), fn), np.tile(np.array([0, 0, 1], np.float32), (len(v), 1))); h = None
                if p['cloth']: t = raw_rgba(os.path.join(CRAFT, 'cine', 'cloth%s_n.webp' % 'RLT'[k]))[..., 3].astype(np.float32) / 255; H, W = t.shape; x, y = np.clip(uv[v, 0] * W - .5, 0, W - 1.001), np.clip(uv[v, 1] * H - .5, 0, H - 1.001); i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; h = ((t[j, i] * (1 - a) + t[j, i + 1] * a) * (1 - b) + (t[j + 1, i] * (1 - a) + t[j + 1, i + 1] * a) * b - .5) * .016 * e[v, 3]      # seams and folds stand up
                s.parts.append((ob, v + at, h))
            at += n
        s.n = at; log('machine', at)
    def set(s, i):
        d = np.fromfile(os.path.join(o.shot, 'f_%04d.bin' % i), np.float32).reshape(4, s.n, 3); at = s.J['craft'][i]
        for ob, v, h in s.parts:
            P, N, T, V = (zup(a[v]).astype(np.float32) for a in d)
            if h is not None: P = P + N * h[:, None].astype(np.float32)
            me = ob.data; me.vertices.foreach_set('co', P.ravel())
            for k, a in (('custom_normal', N), ('tan', T), ('velocity', V)): me.attributes[k].data.foreach_set('vector', a.ravel())
            ob.location = (at[0], -at[2], at[1]); me.update()
    def camera(s):
        from mathutils import Matrix
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; ob = SC.camera; ob.rotation_mode = 'QUATERNION'; last = None
        for i, c in enumerate(s.J['cams']):
            f = i - 1; R = Matrix(((c['right'][0], c['up'][0], c['back'][0]), (-c['right'][2], -c['up'][2], -c['back'][2]), (c['right'][1], c['up'][1], c['back'][1]))); q = R.to_quaternion()
            if last is not None and last.dot(q) < 0: q.negate()
            last = q; ob.location = (c['at'][0], -c['at'][2], c['at'][1]); ob.rotation_quaternion = q; ob.data.lens = c['mm']; ob.data.dof.focus_distance = c['focus']; ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_quaternion', frame=f); ob.data.keyframe_insert('lens', frame=f); ob.data.dof.keyframe_insert('focus_distance', frame=f)
        ob.data.dof.use_dof = True; ob.data.dof.aperture_fstop = s.J['fstop']; R = SC.render; R.fps = s.J['fps']; R.use_motion_blur = not s.J.get('still'); R.motion_blur_shutter = .5; R.motion_blur_position = 'CENTER'

# ---- sky, camera, render
def clouds(g, sky):      # a fine April sky: drawn out high veils and soft low banks over the hills. They hide no sun and light nothing
    D = X(g, 'v', g.n('ShaderNodeTexCoord').outputs['Generated']); z = g.m('MAXIMUM', D.z, 0.0); q = sky_node(g, False); g.put(q.inputs[0], g.vm('NORMALIZE', g.xyz(D.x, D.y, .22))); near = X(g, 'v', q.outputs[0]); l = g.vm('DOT_PRODUCT', near, (.2126, .7152, .0722)); az, el = math.radians(HR['az']), math.radians(HR['el']); S = (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)); warm = o.hour != 'noon'; lit = (1.34, 1.02, .78) if o.hour == 'golden' else (1.16, 1.02, .90) if warm else (1.02, 1.0, .98)
    p = g.xyz(D.x / (z + .07), D.y / (z + .07)); turn = g.xyz(p.x * .93 + p.y * .37, p.y * .93 - p.x * .37); w = g.noise(turn, .16, 3.0, .5, 2.0, True) - (.5, .5, .5); veil = g.noise((turn + g.scale(w, 2.6)) * (.13, .52, 1.0), 1.0, 9.0, .62, 4.0); wide = g.noise(turn, .09, 2.0, .5, 7.0); hi = g.smooth(.47, .80, veil) * g.smooth(.40, .62, wide) * g.smooth(.03, .16, z)
    k = D * (5.5, 5.5, 15.0); body = lambda e: g.noise(e, 1.0, 8.0, .56, 11.0); n = body(k); rim = g.noise(D * (1.6, 1.6, 0.0), 1.0, 2.0, .5, 15.0); cover = n + (rim - .5) * .55 - g.m('ABSOLUTE', z - .085) * 1.7; lo = g.smooth(.50, .62, cover); side = g.smooth(-.05, .09, n - body(k + tuple(v * .22 for v in S))); foot = g.smooth(.03, .12, z)
    c = g.mix(sky, g.scale(lit, l * 1.9), hi * .50 * o.clouds); bank = g.mix(g.scale((.86, .93, 1.04), l * 1.15), g.scale(lit, l * 2.3), side * .75 + foot * .25); return g.mix(c, g.mix(near, bank, .8), lo * .62 * o.clouds)
def setup():
    w = bpy.data.worlds.new('sky'); SC.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); g = G(w.node_tree); q = sky_node(g, True); b = g.n('ShaderNodeBackground'); g.put(b.inputs[0], clouds(g, X(g, 'v', q.outputs[0])) if o.clouds > 0 else X(g, 'v', q.outputs[0])); e = g.n('ShaderNodeOutputWorld'); g.L.new(b.outputs[0], e.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 2048
    c = SRC['cams'][min(o.cam, len(SRC['cams']) - 1)]; cam = bpy.data.cameras.new('lens'); cam.sensor_width = 36; cam.lens = c[6]; cam.clip_start = .05; cam.clip_end = 1e5; ob = bpy.data.objects.new('lens', cam); COL.objects.link(ob); SC.camera = ob; p, a = Vector((c[0], -c[2], c[1])), Vector((c[3], -c[5], c[4])); ob.location = p; ob.rotation_euler = (a - p).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = o.fstop > 0; cam.dof.focus_distance = o.focus; cam.dof.aperture_fstop = o.fstop or 8
    R = SC.render; R.engine = 'CYCLES'; C = SC.cycles; prefs = bpy.context.preferences.addons['cycles'].preferences; found = None
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try: prefs.compute_device_type = t; prefs.get_devices()
        except Exception: continue
        if [d for d in prefs.devices if d.type == t]: found = t; break
    for d in prefs.devices: d.use = d.type == found
    C.device = 'GPU' if found else 'CPU'; log('device', found or 'CPU', [d.name for d in prefs.devices if d.use]); C.samples = o.spp; C.use_adaptive_sampling = True; C.adaptive_threshold = o.noise; C.adaptive_min_samples = min(48, o.spp); C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'ACCURATE'; C.max_bounces = 10; C.diffuse_bounces = 6; C.glossy_bounces = 3; C.transmission_bounces = 4; C.transparent_max_bounces = 8; C.sample_clamp_indirect = 40; C.caustics_reflective = False; C.caustics_refractive = False; C.blur_glossy = 1; C.use_light_tree = True; C.seed = 7; C.tile_size = 4096
    if hasattr(C, 'denoising_use_gpu'): C.denoising_use_gpu = True
    R.resolution_x = o.width; R.resolution_y = round(o.width * 2024 / 3840); R.use_persistent_data = True; I = R.image_settings; I.file_format = 'OPEN_EXR'; I.color_mode = 'RGB'; I.color_depth = '16'; I.exr_codec = 'ZIP'; R.filepath = os.path.abspath(o.out); R.use_file_extension = False; C.pixel_filter_type = 'BLACKMAN_HARRIS'; C.filter_width = 1.4
    if o.border: x0, y0, x1, y1 = map(float, o.border.split(',')); R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0, x1, 1 - y1, 1 - y0
if o.check:      # the sky alone over a white ground with a post: does the sun stand where it should, how strong is it against the sky
    setup(); g = material('white', lambda g: solid(g, (.8, .8, .8), 1.0, None, 0.0)); g.node_tree.nodes.clear(); d = g.node_tree.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.8, .8, .8, 1); e = g.node_tree.nodes.new('ShaderNodeOutputMaterial'); g.node_tree.links.new(d.outputs[0], e.inputs[0])
    E = 4000 if o.shot else 50; mesh('floor', np.array([[-E, -E, 0], [E, -E, 0], [E, E, 0], [-E, E, 0], [-.2, -.2, 0], [.2, -.2, 0], [0, .2, 0], [0, 0, 2]], np.float32), np.array([[0, 1, 2], [0, 2, 3], [4, 5, 7], [5, 6, 7], [6, 4, 7]]), {}, g); c = SC.camera; c.data.type = 'PERSP' if o.shot else 'ORTHO'; c.data.ortho_scale = 40; c.location = (0, 0, 30); c.rotation_euler = (0, 0, 0); c.data.dof.use_dof = False
else:
    MAPS = ground_maps(); SPOTS = spots(); add_all(); placed(); tiles(); trees(); smoke(); birds(); setup(); log('triangles %.1fM corners %.1fM' % (TOTAL[0] / 1e6, TOTAL[1] / 1e6))
if o.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o.blend))
if o.shot:
    c = Craft(); c.camera(); a, b = (int(v) for v in o.frames.split(':')); os.makedirs(o.out, exist_ok=True)
    steps = walkers(); moving = {q[0].name for q in c.parts} | {q[0].name for q in FLOCK}
    for ob in bpy.data.objects:      # what stands still says so: else every frame looks at all of the city again for its movement
        if ob.type == 'MESH' and ob.name not in moving: ob.cycles.use_motion_blur = False; ob.cycles.use_deform_motion = False
    if o.noblur: SC.render.use_motion_blur = False
    if o.nodenoise: SC.cycles.use_denoising = False
    for i in range(a, min(b, len(c.J['craft']))):
        p = os.path.join(os.path.abspath(o.out), '%04d.exr' % i)
        if os.path.exists(p): continue
        t1 = time.time(); c.set(i)
        if steps: steps(i)
        fly(i / c.J['fps'], i);
        for e in (-1, 0, 1): fly((i + e) / c.J['fps'], i + e, True)
        fly(i / c.J['fps'], i); SC.frame_set(i); SC.cycles.seed = i + 1 + 1000 * o.seed; SC.render.filepath = p + '.part'; bpy.ops.render.render(write_still=True); os.replace(p + '.part', p); log('frame %d %.1fs' % (i, time.time() - t1))
else: t1 = time.time(); bpy.ops.render.render(write_still=True); log('render %.1fs' % (time.time() - t1))
