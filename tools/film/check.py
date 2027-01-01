# Looks at a package of handover.mjs with no more than the package itself: plain colours from materials.json, every list laid out, one picture.
# usage: blender -b --factory-startup -P tools/film/check.py -- <package dir> <out.png> x y z aimx aimy aimz [mm] [reach] [samples] [sun height] [sun azimuth]
import bpy, sys, os, json, math, numpy as np
from mathutils import Matrix, Quaternion, Vector
a = sys.argv[sys.argv.index('--') + 1:]; D, OUT = a[0], a[1]; E = list(map(float, a[2:8])); mm, reach, spp, hi, az = [float(v) for v in (a[8:] + ['24', '90', '48', '59', '187'][len(a) - 8:])][:5]
J = json.load(open(os.path.join(D, 'package.json'))); M = json.load(open(os.path.join(D, 'materials.json')))['materials']; bpy.ops.wm.read_factory_settings(use_empty=True)
HUE = dict(roof=(.25, .14, .09), roof_tile=(.26, .15, .095), tile_mortar=(.3, .25, .18), ground=(.2, .16, .11), paving_slab=(.24, .21, .165), straw=(.35, .28, .14), leaf=(.06, .09, .03), bark=(.1, .08, .06), water=(.05, .06, .05), dark=(.01, .01, .01), boards=(.13, .11, .08), cloth_window=(.35, .25, .12), trim=(.28, .24, .19)); MATS = {}
def mat(n):
    n = n.split('.0')[0]
    if n in MATS: return MATS[n]
    q = M.get(n, {}); c = HUE.get(n) or q.get('colour') or ((.40, .35, .26) if n in ('wall_%02d' % i for i in range(8)) else (.25, .20, .135)); m = MATS[n] = bpy.data.materials.new('p_' + n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; v = t.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Color'; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
    if n.startswith('wall_') or n in ('roof', 'ground', 'paving_slab', 'dark', 'room', 'interior') or n.startswith('cloth_window'): b.inputs['Base Color'].default_value = (*c, 1)      # their vertex numbers are no plain tint
    else: x.inputs[6].default_value = tuple(min(1, 2 * k) for k in c) + (1,); t.links.new(v.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    return m
def load(f):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(D, f), merge_vertices=False); new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        for s in o.material_slots: s.material = mat(s.material.name)
    return new
near = lambda f: max(f['lo'][0] - E[0], 0, E[0] - f['hi'][0]) ** 2 + max(f['lo'][2] - E[2], 0, E[2] - f['hi'][2]) ** 2 < reach ** 2
n = 0
for f in J['files']:
    k = f['file'].split('/')
    if 'parts' in k or k[0] == 'plants' or not near(f) or k[1].startswith('land_far'): continue
    load(f['file']); n += 1
S = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); parts = {}; laid = 0; col = bpy.data.collections.new('parts')
for L in J['lists']:
    R = np.fromfile(os.path.join(D, L['file']), '<f4').reshape(-1, 16); assert len(R) == L['count']; R = R[np.hypot(R[:, 1] - E[0], R[:, 3] - E[2]) < (reach * .6 if L['file'].startswith('tiles') else reach)]
    for k in np.unique(R[:, 0]).astype(int):
        p = L['parts'][k]
        if p not in parts:
            parts[p] = [(o.data, o.matrix_world.copy()) for o in load(p) if o.type == 'MESH']
            for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.data in [d for d, _ in parts[p]]]: bpy.data.objects.remove(o)
        Q = R[R[:, 0] == k]
        if L['file'].startswith('tiles') and len(Q) > 9000: Q = Q[np.argsort(np.hypot(Q[:, 1] - E[0], Q[:, 3] - E[2]))[:9000]]
        for r in Q:
            W = S @ Matrix.LocRotScale(Vector(r[1:4]), Quaternion((r[7], r[4], r[5], r[6])), Vector(r[8:11])) @ S.inverted()
            for d, w in parts[p]: o = bpy.data.objects.new('i', d); o.matrix_world = W @ w; bpy.context.scene.collection.objects.link(o)
            laid += 1
print('files', n, 'placed', laid, 'kinds', len(parts), flush=True)
sc = bpy.context.scene; z = lambda p: Vector((p[0], -p[2], p[1])); cam = bpy.data.cameras.new('c'); cam.lens = mm; co = bpy.data.objects.new('c', cam); co.location = z(E[:3]); co.rotation_euler = (z(E[3:]) - z(E[:3])).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 5000
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 5; sun.angle = .0093; sun.color = (1, .93, .82); so = bpy.data.objects.new('s', sun); h, t = math.radians(hi), math.radians(az); so.rotation_euler = Vector((math.cos(h) * math.sin(t), math.cos(h) * math.cos(t), math.sin(h))).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .62, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8; sc.world = w
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1400, 788; sc.render.filepath = OUT; sc.view_settings.exposure = .3
try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL' if sys.platform == 'darwin' else 'OPTIX'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'
except Exception as e: print('no graphics card:', e)
bpy.ops.render.render(write_still=True)
