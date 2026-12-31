# Path traced frames of the city from the files of export.mjs.
# blender -b --factory-startup -P tools/film/scene.py -- <scene dir> <out.exr> --root <repo> [--hour golden|noon|morning] [--width 1920] [--spp 256] [--tex 4096]
#   [--cam 0] [--border x0,y0,x1,y1] [--fstop 4] [--focus metres] [--check] [--blend file.blend]
# Runs under Blender 5.x or the bpy module, on OPTIX, CUDA, HIP, ONEAPI or METAL, whichever is there, else on the processor.
import bpy, sys, os, json, math, gzip, time, argparse, numpy as np
from mathutils import Vector
A = argparse.ArgumentParser(); A.add_argument('scene'); A.add_argument('out'); A.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); A.add_argument('--hour', default='golden'); A.add_argument('--width', type=int, default=1920); A.add_argument('--spp', type=int, default=256); A.add_argument('--noise', type=float, default=.012); A.add_argument('--tex', type=int, default=4096); A.add_argument('--cam', type=int, default=0)
A.add_argument('--border'); A.add_argument('--fstop', type=float, default=4.0); A.add_argument('--focus', type=float, default=60); A.add_argument('--check', action='store_true'); A.add_argument('--blend'); A.add_argument('--cache'); A.add_argument('--trees', type=float, default=12000)
o = A.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]); T0 = time.time(); SRC = json.load(open(os.path.join(o.scene, 'scene.json'))); CACHE = o.cache or os.path.join(os.path.dirname(os.path.abspath(o.out)), 'tex_%d' % o.tex); os.makedirs(CACHE, exist_ok=True)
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
    s = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], 'uint8'); s.attribute('png:compressionLevel', 1); w = oiio.ImageOutput.create(p); w.open(p, s); w.write_image(np.ascontiguousarray(a)); w.close()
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
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); sh = f(g); a = g.n('ShaderNodeGroup'); a.node_tree = AIRG; g.L.new(sh, a.inputs[0]); e = g.n('ShaderNodeOutputMaterial'); g.L.new(a.outputs[0], e.inputs[0]); m.cycles.use_bump_map_correction = True; return m
def solid(g, c, rough, nrm=None, spec=.35, metal=0.0, trans=None):
    b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], rough); g.put(b.inputs['Specular IOR Level'], spec); g.put(b.inputs['Metallic'], metal)
    if nrm is not None: g.put(b.inputs['Normal'], nrm)
    if trans is None: return b.outputs[0]
    t = g.n('ShaderNodeBsdfTranslucent'); g.put(t.inputs[0], trans); a = g.n('ShaderNodeAddShader'); g.L.new(b.outputs[0], a.inputs[0]); g.L.new(t.outputs[0], a.inputs[1]); return a.outputs[0]
def soil(g, c, k, w=(.105, .088, .064)): return g.mix(c, w, k)      # dirt settling on a surface

# ---- walls of houses
def m_wall(name):
    plaster = name <= 'wall_07'
    def f(g):
        uv = g.attr('uv'); u, v = uv.x, uv.y; P = g.geo('Position'); s = g.attr('s'); s1, s2, H = s.x, s.y, s.z * 64.0; tint, wear = g.rgba('c'); op, oh = g.rgba('o'); ox, oy, ow = op.x * 64.0, op.y * 64.0, op.z * 64.0
        flip = g.m('GREATER_THAN', s2, .5) * 2.0 - 1.0; v1 = g.mix(v, 4.0 + g.m('PINGPONG', v - 4.0, 4.0), g.m('GREATER_THAN', v, 4.0)); c, d, h, t = g.photo(name, g.xyz((u * flip + s1 * 61.0) / 8.0, v1 / 8.0)); big = g.noise(P, .22, 3.0); mid = g.noise(P, 1.1, 4.0); fine = g.noise(P, 7.0, 3.0)
        if plaster:
            k = g.smooth(.74, .93, h); base = g.mix(c, c / tuple(t['top']) * tint, k); base = base * g.mix(1.0, .80, g.smooth(.50, .60, big + (fine - .5) * .06) * .55); rough = d.z * .25 + .72
            c2, d2, h2, t2 = g.photo('plaster_a', g.xyz(u / 1.37 + s2 * 7.0, v / 1.37)); base = base * g.mix((1.0, 1.0, 1.0), c2 / tuple(t2['mean']), .55)
        else: base = c * g.mix((.88, .90, .92), (1.16, 1.10, 1.02), s1) * g.mix(.86, 1.12, big); rough = d.z * .3 + .62
        drop = H - v; streak = g.noise(g.xyz(u * 5.5 + s1 * 90, v * .22, s2 * 30), 1.0, 4.0, .65); top = g.smooth(.42, .72, streak) * g.m('EXPONENT', g.m('MAXIMUM', drop, 0.0) * -.55) * .62                      # rain from the eaves
        below = oy - v; side = g.smooth(.62, .40, g.m('ABSOLUTE', u - ox) / (ow + .02)); run = side * g.smooth(-.02, .10, below) * g.m('EXPONENT', g.m('MAXIMUM', below, 0.0) * -.85) * g.smooth(.34, .66, g.noise(g.xyz(u * 9 + s2 * 50, v * .35, s1 * 20), 1.0, 3.0)) * g.m('GREATER_THAN', ow, .05) * .55      # and from the sills
        foot = g.m('EXPONENT', g.m('MAXIMUM', v, 0.0) * -1.15) * g.smooth(.25, .75, mid * .6 + streak * .4) * .85; splash = g.m('EXPONENT', g.m('MAXIMUM', v, 0.0) * -4.5) * .5
        base = soil(g, base, g.m('ADD', top, run, clamp=True), (.085, .073, .056)); base = soil(g, base, g.m('ADD', foot, splash, clamp=True) * .75); base = base * g.mix(.90, 1.08, mid)
        N = g.lay(d, flip=flip, k=1.15); N = g.bump(mid * .7 + fine * .10, .035 if plaster else .01, N, .8); return solid(g, base, rough, N, .25)
    return f
def m_roof(g):      # far roofs and the bed under real tiles: rows of tiles from numbers, the same clay as the real ones
    uv = g.attr('uv'); s = g.attr('s'); lumps, _ = g.rgba('c'); u, v = uv.x + s.x * 97, uv.y; P = g.geo('Position'); wob = (g.noise(g.xyz(u * .7, v * .4, s.x * 9), 1.0, 2.0) - .5) * .09; a = (u + wob) / .30; i = g.m('FLOOR', a); q = v / .355 + g.white(g.xyz(i, s.x * 77, 1.0)) * .35; j = g.m('FLOOR', q); x = a - i - .5; y = q - j
    r = g.white(g.xyz(i, j, s.x * 31), True); patch = (g.noise(g.xyz(u, v, s.x * 50), .30, 3.0) - .5) * 1.9 + (g.noise(g.xyz(u, v * .6, s.x * 70), .75, 2.0) - .5) * 1.1; k = r.x * .95 + .10 - patch * .42; ramp = g.n('ShaderNodeValToRGB'); g.put(ramp.inputs[0], k); E = ramp.color_ramp.elements
    for p, c in ((0, (.117, .086, .055)), (.3, (.197, .113, .078)), (.55, (.231, .148, .099)), (.75, (.309, .170, .106)), (1, (.390, .205, .122))):
        e = E[0] if p == 0 else E[1] if p == 1 else E.new(p); e.color = (*c, 1)
    c = X(g, 'v', ramp.outputs[0]) * g.mix(.84, 1.16, r.y) * g.mix(.86, 1.14, lumps.x); ax = g.m('ABSOLUTE', x); cop = g.smooth(.345, .315, ax); hgt = g.m('SQRT', g.m('MAXIMUM', 1.0 - (ax / .33) * (ax / .33), 0.0)) * cop; pan = (.199 * .7, .134 * .7, .094 * .7); c = g.mix(pan, c, cop) * g.mix(.42, 1.0, g.smooth(.5, .36, ax) * 1.0) * g.mix(.55, 1.0, g.smooth(0.0, .10, y)) * g.mix(.45, 1.0, g.smooth(.0, .5, hgt + (1 - cop)))
    lich = g.smooth(.56, .72, g.noise(P, 2.6, 5.0, .7)); c = g.mix(c, (.30, .27, .20), lich * .35 * s.y); under = g.m('GREATER_THAN', s.z, .3); c = g.mix(c, (.10, .072, .05), under); N = g.bump(hgt * (1.0 - under) + (1.0 - y) * .15, .07); return solid(g, c, .88, N, .2)
def m_plain_tile(flat):      # tiles of landmarks that are modelled one by one (dome) or stand far off: each its own piece of clay
    def f(g):
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); lone = g.white(c4 * 977.0 + g.xyz(g.m('FLOOR', uv.x / .37), g.m('FLOOR', uv.y / .43), 0.0) * (0.0 if flat else 1.0), True); k = lone.x * .8 + (g.noise(P, .16, 4.0) - .5) * 1.1 + .1; ramp = g.n('ShaderNodeValToRGB'); g.put(ramp.inputs[0], k); E = ramp.color_ramp.elements
        for p, c in ((0, (.150, .098, .066)), (.35, (.218, .127, .086)), (.7, (.300, .165, .104)), (1, (.375, .200, .122))): e = E[0] if p == 0 else E[1] if p == 1 else E.new(p); e.color = (*c, 1)
        q, d, h, t = g.photo('plaster_c', uv / 1.1 + g.xyz(lone.y * 9, lone.z * 9)); base = X(g, 'v', ramp.outputs[0]) * (q / tuple(t['mean'])) * g.mix(.80, 1.18, lone.z); st = g.noise(P * (2.2, 2.2, .18), 1.0, 5.0, .65); base = g.mix(base, (.085, .070, .052), g.smooth(.48, .74, st) * .55); base = g.mix(base, (.30, .27, .20), g.smooth(.57, .70, g.noise(P, 2.1, 5.0, .7)) * .30); return solid(g, base, .86, g.bump(h, .008), .22)
    return f
def m_tile(g):
    cell = g.attr('cell', True, False) + g.attr('cell', False, False); mir = g.attr('mir', True, False) + g.attr('mir', False, False); tone = g.attr('tone', True) + g.attr('tone'); old = g.attr('old', True, False) + g.attr('old', False, False); uv = g.attr('uv'); w = g.attr('w').x * 2.0; P = g.geo('Position'); bed = g.m('GREATER_THAN', cell, 99.0)
    row = g.m('FLOOR', cell / 8.0); cc = cell - row * 8.0; q = g.xyz((cc + .5 + g.m('MINIMUM', g.m('MAXIMUM', uv.x, -1.0), 1.0) * mir * .47) / 8.0, (5.0 - row + g.m('MINIMUM', g.m('MAXIMUM', uv.y, .02), .98)) / 6.0); t = texture('coppi'); c, _ = g.pic(t['c'], q, True, 'EXTEND'); d, h = g.pic(t['d'], q, False, 'EXTEND'); base = c * tone
    p1 = g.noise(P, 3.1, 5.0, .7); p2 = g.noise(P, .9, 3.0); gr, gd, gh, gt = g.photo('stone_fine', g.xyz(P.x * .9 + P.z, P.y * .9 + P.z * .7)); base = base * g.mix(.72, 1.28, gh)
    lich = g.smooth(.55, .66, p1 * .62 + p2 * .30 + old * .16) * .55; base = g.mix(base, g.mix((.36, .33, .25), (.30, .25, .12), g.smooth(.45, .6, p2)), lich); moss = g.smooth(.60, .70, p1 * .35 + p2 * .55 + old * .15 + (.5 - h) * .12) * .7; base = g.mix(base, (.060, .055, .026), moss); base = base * g.mix(1.0, .62, g.smooth(.03, .0, uv.y))
    ins = g.m('GREATER_THAN', w, 1.5); cut = g.m('GREATER_THAN', w, .5) * (1.0 - ins); base = g.mix(base, (.17, .105, .07), ins); base = g.mix(base, g.xyz(.24, .135, .085) * g.mix(.7, 1.3, p1), cut * .7); m, md, mh, mt = g.photo('plaster_b', g.xyz(P.x * .55 + P.z * .3, P.y * .55 + P.z * .4)); base = g.mix(base, m / tuple(mt['mean']) * (.40, .345, .27) * g.mix(.6, 1.12, p2 * .5 + mh * .5), bed)
    N = g.bump(h * (1.0 - bed) * .5 + gh * .5 + mh * bed * 2.0, .012); return solid(g, base, .86, N, .25)
def m_trim(g):
    uv = g.attr('uv'); c0, wear = g.rgba('c'); s = g.attr('s'); P = g.geo('Position'); c, d, h, t = g.photo('stone_fine', g.xyz(uv.x / 1.3 + s.x * 9, uv.y / 1.3)); n = g.noise(P, 1.7, 4.0); base = c / tuple(t['mean']) * c0 * g.mix(.70, 1.20, n); base = soil(g, base, g.smooth(.5, .75, g.noise(P, .8, 4.0)) * .45); return solid(g, base, .85, g.bump(h * .6 + n * .4, .02), .25)
def m_boards(g):
    uv = g.attr('uv'); c0, _ = g.rgba('c'); s = g.attr('s'); wd = .15; a = uv.x / wd; i = g.m('FLOOR', a); r = g.white(g.xyz(i, s.x * 50, 3.0)); x = g.m('ABSOLUTE', a - i - .5); c, d, h, t = g.photo('wood_grey', g.xyz(uv.x / .9 + r, uv.y / 1.3 + r * 3.0)); n = g.noise(g.xyz(uv.x * 2, uv.y * .7, s.x * 40), 1.6, 4.0); gap = g.smooth(.465, .490, x); bat = g.smooth(.07, .055, g.m('ABSOLUTE', g.m('PINGPONG', uv.y + .35, .62) - .31))
    base = c / tuple(t['mean']) * c0 * g.mix(.62, 1.35, r) * g.mix(.7, 1.3, n) * (1.0 - gap * .85); foot = g.m('EXPONENT', uv.y * -2.4); base = soil(g, base, foot * .5); return solid(g, base, .82, g.bump(h * .35 - gap * 1.6 + bat * 1.2, .012), .3)
def m_dark(g): c, _ = g.rgba('c'); return solid(g, c * g.mix(.4, 1.4, g.noise(g.geo('Position'), 1.2, 3.0)), .95, None, .1)
def m_cloth_window(g):
    uv = g.attr('uv'); c0, _ = g.rgba('c'); op, _ = g.rgba('o'); s = g.attr('s'); w = op.z * 64.0; n = g.noise(g.xyz(uv.x, uv.y, s.x * 60), 3.0, 4.0); x = g.m('ABSOLUTE', uv.x - op.x * 64.0) / (op.x * 64.0); fr = g.m('ADD', g.smooth(.90, .92, x), g.smooth(.055, .035, x), clamp=True); bars = g.smooth(.045, .03, g.m('ABSOLUTE', g.m('PINGPONG', uv.y, .55) - .275)); fr = g.m('MAXIMUM', fr, bars); c = c0 * g.mix(.55, 1.25, n); weave = g.noise(g.xyz(uv.x * 40, uv.y * 40, 0), 1.0, 2.0); c = g.mix(c, (.10, .075, .05), fr); return solid(g, c, .6, g.bump(n * .5 + fr * .8 + weave * .02, .03), .35)
def m_glass(g):
    uv = g.attr('uv'); s = g.attr('s'); k = .105; row = g.m('FLOOR', uv.y / (k * .87)); x = uv.x / k + g.m('MODULO', row, 2.0) * .5; i = g.m('FLOOR', x); dx = x - i - .5; dy = (uv.y / (k * .87) - row - .5) * .87; rr = g.m('SQRT', dx * dx + dy * dy); lead = g.smooth(.43, .47, rr); r = g.white(g.xyz(i, row, s.x * 80), True); c = g.mix(g.xyz(.030, .036, .030) * g.mix(.5, 1.6, r.x), (.10, .10, .095), lead); return solid(g, c, g.mix(.10, .6, lead), g.bump(rr * g.mix(.3, 1.0, r.y) + g.noise(uv, 9.0, 2.0) * .5 + lead * .5, .012), .6)
def m_slab(g):
    uv = g.attr('uv'); q, r4 = g.rgba('c'); P = g.geo('Position'); c, d, h, t = g.photo('stone_fine', g.xyz(uv.x / 1.7, uv.y / 1.7)); c2, d2, h2, t2 = g.photo('stone_hewn', g.xyz(uv.y / 1.9, uv.x / 1.9)); n = g.noise(P, .55, 4.0); f = g.noise(P, 5.0, 4.0, .65); st = g.mix(c / tuple(t['mean']), c2 / tuple(t2['mean']), g.smooth(.4, .7, q.y) * .6)
    tone = g.mix((.255, .238, .205), (.340, .322, .285), q.x) * g.mix((1.05, 1.0, .92), (.95, 1.0, 1.05), q.z) * g.mix(.86, 1.10, r4); base = g.vm('POWER', st, (.75, .75, .75)) * tone; dust = g.smooth(.40, .72, n * .65 + f * .35); base = g.mix(base, (.33, .285, .215), dust * .42); stain = g.smooth(.60, .74, g.noise(P, .9, 5.0, .7, 3.3)); base = base * g.mix(1.0, .55, stain * .7)
    return solid(g, base, g.mix(.50, .88, dust) + (h - .5) * .2, g.bump(h * .5 + h2 * .5 + f * .3, .009), .4)

# ---- ground: the classes of the map as colours, the photographs give the grain
ALBEDO = [[.12, .13, .05], [.25, .20, .135], [.225, .195, .155], [.21, .185, .15], [.21, .13, .087], [.27, .22, .155], [.17, .12, .078], [.085, .10, .042], [.15, .125, .068], [.15, .14, .068], [.30, .25, .175], [.27, .23, .18], [.23, .19, .14], [.14, .10, .055], [.23, .185, .10], [.105, .105, .05]]; GREEN = [1, 0, 0, 0, 0, 0, 0, 1, .7, .8, 0, 0, 0, .5, .6, 1]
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
    grass = g.mix(near / tuple(nt['mean']), dry / tuple(dt['mean']) * (1.35, 1.12, .95), g.smooth(.45, .70, mid * .6 + big * .4) * .6) * g.mix((1.0, 1.0, 1.0), far / tuple(ft['mean']), .5); earth = g.mix(road / tuple(rt['mean']), so / tuple(st['mean']), g.smooth(.5, .65, mid) * .7); c = c * g.mix(earth, grass, gr) * g.mix(.78, 1.20, big) * g.mix(.88, 1.12, mid)
    high = g.smooth(180.0, 420.0, P.z + (big - .5) * 160.0); c = g.mix(c, g.mix((.060, .075, .034), (.125, .118, .066), g.smooth(.42, .62, g.noise(P, .0021, 6.0, .6))), high * .85)      # April woods and rough grazing above the fields
    return solid(g, c, .95, g.bump(g.mix(rh, nh, gr) + mid * 2.0, .03), .15)
def m_water(g):
    P = g.geo('Position'); n = g.noise(g.xyz(P.x * .8, P.y * 1.2, 0), 1.1, 4.0, .55); big = g.noise(P, .05, 3.0); return solid(g, g.mix((.040, .045, .026), (.065, .062, .036), big), .045, g.bump(n * g.mix(.3, 1.0, big), .035), .5)
def m_leaf(g):
    c, _ = g.rgba('c'); r = g.attr('rnd', True, False); c = c * g.mix((.62, .70, .70), (1.10, .98, .82), r); b = g.n('ShaderNodeBsdfPrincipled'); g.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .3; t = g.n('ShaderNodeBsdfTranslucent'); g.put(t.inputs[0], c * (1.5, 1.6, .7)); m = g.n('ShaderNodeMixShader'); m.inputs[0].default_value = .36; g.L.new(b.outputs[0], m.inputs[1]); g.L.new(t.outputs[0], m.inputs[2]); return m.outputs[0]
def m_bark(g): uv = g.attr('uv'); c, d, h, t = g.photo('bark_grey', uv); return solid(g, c * .85, .9, g.bump(h, .02), .15)

# ---- the named materials of landmarks, joinery and quays (src/world/materials/stone.js)
def m_named(name):
    s = SRC['named'].get(name) or SRC['named'].get('stone_serena'); two = s.get('two'); T = SRC['table']
    def f(g):
        uv = g.attr('uv'); c4, ao = g.rgba('c'); P = g.geo('Position'); tint = c4 * 2.0; sz = T[s['l']]['size']; k = s.get('k', 1.0); m1 = g.noise(P, .45, 4.0); m2 = g.noise(P, 1.9, 4.0); j = s.get('j'); q = uv; tone = 1.0; joint = None
        if j and name not in ('stone_pietraforte',):
            b = g.n('ShaderNodeTexBrick', offset=.5); g.put(b.inputs['Vector'], uv + (jit3(name)) + (g.noise(P, .7, 1.0, .5, 0, True) - (.5, .5, .5)) * .02); g.put(b.inputs['Color1'], (0.0, 0, 0)); g.put(b.inputs['Color2'], (1.0, 1, 1)); g.put(b.inputs['Mortar'], (.5, .5, .5)); g.put(b.inputs['Scale'], 1.0); g.put(b.inputs['Mortar Size'], j[2] * .5); g.put(b.inputs['Mortar Smooth'], .3); g.put(b.inputs['Brick Width'], j[0]); g.put(b.inputs['Row Height'], j[1]); r = X(g, 'v', b.outputs['Color']).x; joint = X(g, 'f', b.outputs['Fac']); tone = 1.0 + (r - .5) * 2.0 * s.get('tone', .1); q = uv + g.xyz(r * 5.0, r * 3.0)
        c, d, h, t = g.photo(s['l'], q / sz); pat = g.vm('POWER', c / tuple(t['mean']), (k, k, k)); base = pat * tuple(s['c']) * tone; rough = d.z * s['r'][1] + s['r'][0]
        if two and two[0] != s['l']: c2, d2, h2, t2 = g.photo(two[0], (q * .83 + (3.0, 3.0, 0.0)) / T[two[0]]['size']); w = g.smooth(.44, .62, m2 * .6 + m1 * .4) * two[1]; base = g.mix(base, c2 / tuple(t2['mean']) * tuple(v * .92 for v in s['c']), w); h = g.mix(h, h2, w)
        base = base * tint * g.mix(.84, 1.14, m1) * g.mix(.93, 1.07, m2)
        if joint is not None: base = base * g.mix(1.0, .42, joint)
        wear = s.get('w', 0)
        if wear: N = g.geo('Normal'); up = g.smooth(.3, .9, N.z); st = g.noise(P * (3.2, 3.2, .16), 1.0, 5.0, .65); grime = g.m('ADD', g.smooth(.50, .74, st) * .55, up * .45, clamp=True) * wear * .62; base = g.mix(base, base * (.40, .36, .30), grime); shade = g.smooth(.55, .15, ao); base = g.mix(base, base * (.62, .57, .50), shade * .6)      # soot and moss keep where rain does not wash
        depth = max(.004, s.get('relief', .012 if s['l'] in ('stone_fine', 'stone_hewn', 'rubble', 'wood_grey', 'wood_brown') else .004)); H = h if joint is None else h - joint * 1.2; N2 = g.bump(H, depth); tr = s.get('trans'); return solid(g, base, rough, N2, .5 if s['l'].startswith('marble') else .3, float(s.get('metal', 0)), None if not tr else tint * tuple(v * (s['c'][i] if s.get('transMul') else 1.0) for i, v in enumerate(tr)))
    return f
def jit3(n): return (len(n) * .37 % 1, len(n) * .61 % 1, 0.0)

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
    for f in ('shore', 'joinery', 'landmarks'):
        for n, a, i in glb(f + '.glb'): mesh(f + ' ' + n, zup(a['POSITION']), i, dict(uv=a['TEXCOORD_0'], c=a['COLOR_0']), named(n), zup(a['NORMAL']))
        log(f)
    for n, a, i in glb('ground.glb'): mesh(n, zup(a['POSITION']), i, {}, material(n, m_ground))
    for n, a, i in glb('water.glb'): mesh(n, zup(a['POSITION']), i, {}, material(n, m_water))
    if os.path.exists(os.path.join(o.scene, 'paving.glb')):
        for n, a, i in glb('paving.glb'): mesh(n, zup(a['POSITION']), i, dict(uv=a['TEXCOORD_0'], c=a['COLOR_0']), material(n, m_slab))
    log('ground, water, paving')
NM = {}
def named(n):
    if n not in NM: NM[n] = material('n_' + n, m_plain_tile(n == 'roof_embrice') if n.startswith('roof_') and n != 'roof_lead' else m_named(n))
    return NM[n]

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
def tiles():
    M = SRC['tiles']; R = np.fromfile(os.path.join(o.scene, M['file']), np.float32).reshape(-1, M['width'])
    if not len(R): return
    mat = material('tile', m_tile); shp = {n: (zup(a['POSITION']), a, i) for n, a, i in glb('tile_shapes.glb')}; names = [n for n in M['shapes'] if n in shp]; order = {M['shapes'].index(n): k for k, n in enumerate(sorted(names))}; protos = [mesh(n, shp[n][0], shp[n][2], dict(uv=shp[n][1]['TEXCOORD_0'], w=shp[n][1]['TEXCOORD_1'].astype(np.float32) / 65534), mat, None, False) for n in sorted(names)]
    kind = R[:, 0].astype(int); pos = zup(R[:, 4:7]); ax, ay, az = (zup(R[:, a:a + 3]) for a in (7, 10, 13)); lo = np.zeros((7, 3)); hi = np.zeros((7, 3))
    for k in order: q = np.asarray(shp[M['shapes'][k]][1]['POSITION']); lo[k], hi[k] = q.min(0), q.max(0)
    pl = R[:, 16:20]; n3 = zup(pl[:, :3]); d = np.full((len(R), 8), 0., np.float32)      # how the eight corners stand to the cutting plane
    for c in range(8): p = np.where([[c & 1, c & 2, c & 4]], hi[kind], lo[kind]); w = pos + ax * p[:, :1] + ay * p[:, 1:2] + az * p[:, 2:3]; d[:, c] = (w * n3).sum(1) + pl[:, 3]
    whole = d.max(1) <= 0; cutm = (d.min(1) < 0) & ~whole; dist = np.min([np.linalg.norm(R[:, 4:7] - np.array(c[:3]), axis=1) for c in SRC['cams']], 0); afar = cutm & (dist > 160); whole |= afar & (d.mean(1) < 0); cutm &= ~afar      # far off a tile stays whole or goes
    cell = np.where(kind == 6, 100, R[:, 2]); at = lambda s: dict(cell=cell[s].astype(np.float32), mir=R[s, 3], tone=R[s, 20:23], old=R[s, 23])
    # prototypes hold z-up corners; a tile's own axes X, Y, Z go to x, y, z of the shape before that turn: shape z-up (x, -z, y) -> x*X + y'*(-Z) + z'*Y
    e = at(whole); e.update(which=0, ax=ax[whole], ay=-az[whole], az=ay[whole]); e.pop('which'); ob = scatter('tiles', pos[whole], e, protos); q = ob.data.attributes.new('which', 'INT', 'POINT'); q.data.foreach_set('value', np.array([order.get(k, 0) for k in kind[whole]], np.int32)); V, I, B = [], [], {k: [] for k in ('uv', 'w', 'cell', 'mir', 'tone', 'old')}; nv = 0
    for k in order:
        s = np.where(cutm & (kind == k))[0]
        if not len(s): continue
        P = np.asarray(shp[M['shapes'][k]][1]['POSITION']); w = pos[s][:, None] + ax[s][:, None] * P[None, :, :1] + ay[s][:, None] * P[None, :, 1:2] + az[s][:, None] * P[None, :, 2:3]; dd = np.maximum((w * n3[s][:, None]).sum(2) + pl[s, 3:4], 0); y = ay[s] / np.linalg.norm(ay[s], axis=1, keepdims=True); ny = (n3[s] * y).sum(1); along = np.abs(ny) > .3; step = np.where(along[:, None], y / np.where(along, ny, 1)[:, None], n3[s]); w -= dd[..., None] * step[:, None]; m = P.shape[0]; ix = np.asarray(shp[M['shapes'][k]][2]).astype(np.int64)
        V.append(w.reshape(-1, 3)); I.append((ix[None] + (np.arange(len(s)) * m)[:, None, None] + nv).reshape(-1, 3)); nv += m * len(s); a = shp[M['shapes'][k]][1]; B['uv'].append(np.tile(a['TEXCOORD_0'], (len(s), 1))); B['w'].append(np.tile(a['TEXCOORD_1'].astype(np.float32) / 65534, (len(s), 1)))
        for key, val in at(s).items(): B[key].append(np.repeat(val, m, 0))
    if V: mesh('tiles cut', np.concatenate(V), np.concatenate(I), {k: np.concatenate(v) for k, v in B.items()}, mat)
    log('tiles', int(whole.sum()), 'whole', int(cutm.sum()), 'cut')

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
    M = SRC['trees']; R = np.fromfile(os.path.join(o.scene, M['file']), np.float32).reshape(-1, M['width']).astype(np.float64); keep = np.zeros(len(R), bool); dist = np.full(len(R), 1e9)
    for c in SRC['cams']: c = np.array(c); d = R[:, :3] - c[:3]; D = np.linalg.norm(d, axis=1); aim = c[3:6] - c[:3]; aim /= np.linalg.norm(aim); half = math.atan(math.hypot(18, 9.6) / c[6]) + .05; keep |= (D < o.trees) & ((D < 120) | (np.arccos(np.clip((d @ aim) / np.maximum(D, 1), -1, 1)) < half + np.arctan(40 / np.maximum(D, 1)))); dist = np.minimum(dist, D)
    R, dist = R[keep], dist[keep]; h = lambda n: np.modf(np.abs(np.sin(n * 12.9898) * 43758.5453))[0]; r = R[:, 6]; sx = np.where(R[:, 5] == 7, 1, .72 + .52 * h(r * 17 + 1)) * R[:, 3]; sy = np.where(R[:, 5] == 7, 1, .76 + .46 * (h(r * 17 + 1) * .55 + h(r * 31 + 2) * .45)) * R[:, 3]; sp = R[:, 5].astype(int); shp_ = np.minimum((np.modf(np.modf(r * 977.13)[0] * 613.7)[0] * 3).astype(int), 2); lod = np.digitize(dist, reach); idx = {n: k for k, n in enumerate(sorted(p.name for p in protos))}; which = np.array([idx[slot[(a, b, c)]] for a, b, c in zip(sp, shp_, lod)], np.int32)
    c, s = np.cos(R[:, 4]), np.sin(R[:, 4]); z = np.zeros_like(c); ob = scatter('trees', zup(R[:, :3]), dict(rnd=r, ax=np.column_stack([c * sx, -s * sx, z]), ay=np.column_stack([s * sx, c * sx, z]), az=np.column_stack([z, z, sy])), protos); q = ob.data.attributes.new('which', 'INT', 'POINT'); q.data.foreach_set('value', which); log('trees', len(R), 'of which near', int((lod == 0).sum()))

# ---- sky, camera, render
def setup():
    w = bpy.data.worlds.new('sky'); SC.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); g = G(w.node_tree); q = sky_node(g, True); b = g.n('ShaderNodeBackground'); g.L.new(q.outputs[0], b.inputs[0]); e = g.n('ShaderNodeOutputWorld'); g.L.new(b.outputs[0], e.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 2048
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
    mesh('floor', np.array([[-50, -50, 0], [50, -50, 0], [50, 50, 0], [-50, 50, 0], [-.2, -.2, 0], [.2, -.2, 0], [0, .2, 0], [0, 0, 2]], np.float32), np.array([[0, 1, 2], [0, 2, 3], [4, 5, 7], [5, 6, 7], [6, 4, 7]]), {}, g); c = SC.camera; c.data.type = 'ORTHO'; c.data.ortho_scale = 40; c.location = (0, 0, 30); c.rotation_euler = (0, 0, 0); c.data.dof.use_dof = False
else:
    MAPS = ground_maps(); add_all(); tiles(); trees(); setup(); log('triangles %.1fM corners %.1fM' % (TOTAL[0] / 1e6, TOTAL[1] / 1e6))
if o.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o.blend))
t1 = time.time(); bpy.ops.render.render(write_still=True); log('render %.1fs' % (time.time() - t1))
