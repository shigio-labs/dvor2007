# Stage 37b (Blender 4.2, background): skeletons for the yard animals (own work on top of the stage 37 Meshy models).
#   cat_sit   - spine, neck, head, ears (the tabby that sits on the bonnet / on the tyre)
#   cat_walk  - spine, neck, head, ears, tail and four three-bone legs (the black-and-white one walks)
#   dog       - spine, neck, head, ears, tail (the chained dog lies with its head up)
# Weights: gaussian of the distance to each bone segment (per-bone radius and an optional region mask), smoothed over
# the mesh edges, four influences. The game animates the bones procedurally (DvorAnimal.cpp) from the reference pose,
# so the bone axes do not matter - only where the joints are.
# Usage: blender -b -P s37b_blender_rig.py -- <name> <out_dir> [test]
#   test: also render a few posed frames to <out_dir>/pose_<name>_<i>.png
import bpy, sys, math, os
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
NAME, OUT = argv[0], argv[1]
TEST = len(argv) > 2 and argv[2] == 'test'
RIG = 'D:/dvor2007_work/gen/s37b_rig'

# bone: (name, parent, head, tail, radius, mask)   mask(x, y, z) -> bool array, None = everywhere
def cfg_cat_sit():
    c = -0.015
    return 'D:/asset/meshy/s37/vc/SM_S37_cat_sit.glb', [
        ('root', None, (0, 0, 0), (0, 0, 0.04), 0.0, None),
        ('pelvis', 'root', (c, 0.09, 0.06), (c, 0.05, 0.19), 0.12, None),
        ('legs', 'root', (c - 0.015, -0.09, 0.01), (c - 0.015, -0.08, 0.2), 0.05, lambda x, y, z: (z < 0.235) & (y < -0.035)),
        ('spine', 'pelvis', (c, 0.05, 0.19), (c, -0.02, 0.28), 0.09, lambda x, y, z: z > 0.1),
        ('chest', 'spine', (c, -0.02, 0.28), (c, -0.065, 0.325), 0.07, lambda x, y, z: z > 0.2),
        ('neck', 'chest', (c, -0.065, 0.325), (c, -0.1, 0.37), 0.05, lambda x, y, z: z > 0.29),
        ('head', 'neck', (c, -0.1, 0.37), (c, -0.15, 0.385), 0.065, lambda x, y, z: z > 0.325),
        ('earL', 'head', (0.03, -0.105, 0.418), (0.043, -0.118, 0.467), 0.02, lambda x, y, z: (z > 0.418) & (x > -0.012)),
        ('earR', 'head', (-0.055, -0.105, 0.418), (-0.069, -0.118, 0.467), 0.02, lambda x, y, z: (z > 0.418) & (x < -0.012)),
        ('nose', 'head', (c, -0.158, 0.363), (c, -0.17, 0.363), 0.0, None),      # a marker: where the face points
    ]

def cfg_cat_walk():
    def leg(pre, pts, front):
        # pts: joint1 (shoulder / hip), joint2, joint3, paw
        split = -0.018 if front else 0.0      # the left fore paw stands almost on the middle line
        side = (lambda x, y, z: x > split) if pts[0][0] > 0 else (lambda x, y, z: x < split)
        half = (lambda x, y, z: y < -0.03) if front else (lambda x, y, z: (y > -0.02) & (y < 0.19))
        low = lambda x, y, z: (z < 0.165) & side(x, y, z) & half(x, y, z)
        return [(pre + '1', 'chest' if front else 'pelvis', pts[0], pts[1], 0.036, low),
                (pre + '2', pre + '1', pts[1], pts[2], 0.03, lambda x, y, z: (z < 0.115) & side(x, y, z) & half(x, y, z)),
                (pre + '3', pre + '2', pts[2], pts[3], 0.028, lambda x, y, z: (z < 0.06) & side(x, y, z) & half(x, y, z))]
    b = [
        ('root', None, (0, 0, 0), (0, 0, 0.04), 0.0, None),
        ('pelvis', 'root', (0, 0.15, 0.215), (0, 0.05, 0.24), 0.08, lambda x, y, z: z > 0.1),
        ('spine', 'pelvis', (0, 0.05, 0.24), (0, -0.06, 0.245), 0.08, lambda x, y, z: z > 0.09),
        ('chest', 'spine', (0, -0.06, 0.245), (0, -0.15, 0.25), 0.075, lambda x, y, z: z > 0.1),
        ('neck', 'chest', (0, -0.15, 0.25), (0.005, -0.215, 0.275), 0.05, lambda x, y, z: (z > 0.17) & (y < -0.13)),
        ('head', 'neck', (0.005, -0.215, 0.275), (0.015, -0.285, 0.265), 0.06, lambda x, y, z: (y < -0.195) & (z > 0.19)),
        ('earL', 'head', (0.058, -0.245, 0.312), (0.068, -0.245, 0.352), 0.018, lambda x, y, z: (z > 0.312) & (x > 0.02) & (y < -0.2)),
        ('earR', 'head', (-0.018, -0.25, 0.312), (-0.025, -0.25, 0.352), 0.018, lambda x, y, z: (z > 0.312) & (x < 0.02) & (y < -0.2)),
        ('tail1', 'pelvis', (0.012, 0.195, 0.215), (0.012, 0.192, 0.14), 0.028, lambda x, y, z: y > 0.172),
        ('tail2', 'tail1', (0.012, 0.192, 0.14), (0.012, 0.215, 0.06), 0.026, lambda x, y, z: y > 0.176),
        ('tail3', 'tail2', (0.012, 0.215, 0.06), (0.02, 0.27, 0.022), 0.024, lambda x, y, z: (y > 0.185) & (z < 0.1)),
        ('tail4', 'tail3', (0.02, 0.27, 0.022), (0.023, 0.335, 0.018), 0.022, lambda x, y, z: (y > 0.245) & (z < 0.07)),
        ('nose', 'head', (0.02, -0.3, 0.25), (0.02, -0.315, 0.25), 0.0, None),
    ]
    b += leg('fl', [(0.045, -0.125, 0.185), (0.035, -0.132, 0.1), (0.015, -0.154, 0.04), (0.026, -0.19, 0.008)], True)
    b += leg('fr', [(-0.075, -0.115, 0.185), (-0.078, -0.117, 0.1), (-0.06, -0.145, 0.04), (-0.059, -0.18, 0.008)], True)
    b += leg('hl', [(0.052, 0.135, 0.195), (0.058, 0.063, 0.105), (0.038, 0.112, 0.048), (0.05, 0.04, 0.008)], False)
    b += leg('hr', [(-0.058, 0.14, 0.195), (-0.06, 0.06, 0.105), (-0.032, 0.128, 0.048), (-0.053, 0.06, 0.008)], False)
    return RIG + '/aligned_cat_loaf.glb', b

def cfg_dog():
    return RIG + '/aligned_dog_lying.glb', [
        ('root', None, (0, 0, 0), (0, 0, 0.06), 0.0, None),
        ('pelvis', 'root', (0, 0.42, 0.13), (0, 0.2, 0.2), 0.2, None),
        ('spine', 'pelvis', (0, 0.2, 0.2), (0, -0.08, 0.24), 0.17, lambda x, y, z: z > 0.07),
        ('legs', 'root', (0, -0.3, 0.03), (0, -0.6, 0.03), 0.07, lambda x, y, z: (z < 0.12) & (y < -0.2)),
        ('chest', 'spine', (0, -0.08, 0.24), (-0.02, -0.25, 0.29), 0.15, lambda x, y, z: z > 0.1),
        ('neck', 'chest', (-0.02, -0.25, 0.29), (-0.06, -0.35, 0.39), 0.1, lambda x, y, z: (z > 0.2) & (y < -0.2)),
        ('head', 'neck', (-0.06, -0.35, 0.39), (-0.17, -0.47, 0.36), 0.1, lambda x, y, z: (z > 0.27) & (y < -0.27)),
        ('earA', 'head', (-0.1, -0.31, 0.49), (-0.1, -0.3, 0.585), 0.035, lambda x, y, z: (z > 0.485) & (y > -0.37)),
        ('earB', 'head', (0.01, -0.43, 0.47), (0.03, -0.49, 0.47), 0.035, lambda x, y, z: (z > 0.44) & (y < -0.4) & (x > -0.04)),
        ('tail1', 'pelvis', (0.015, 0.545, 0.075), (-0.04, 0.6, 0.07), 0.05, lambda x, y, z: (y > 0.535) & (z < 0.19)),
        ('tail2', 'tail1', (-0.04, 0.6, 0.07), (-0.1, 0.63, 0.06), 0.045, lambda x, y, z: (y > 0.56) & (x < 0.0) & (z < 0.17)),
        ('tail3', 'tail2', (-0.1, 0.63, 0.06), (-0.17, 0.635, 0.05), 0.04, lambda x, y, z: (y > 0.57) & (x < -0.06) & (z < 0.16)),
        ('nose', 'head', (-0.19, -0.5, 0.34), (-0.2, -0.515, 0.34), 0.0, None),
    ]

SRC, BONES = {'cat_sit': cfg_cat_sit, 'cat_walk': cfg_cat_walk, 'dog': cfg_dog}[NAME]()

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o is not obj: bpy.data.objects.remove(o, do_unlink=True)
me = obj.data
obj.name = 'SK_S37_' + NAME; me.name = obj.name
for p in me.polygons: p.use_smooth = True
co = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
nv = len(co)
print('S37B_RIG %s verts=%d bounds %s %s' % (NAME, nv, np.round(co.min(axis=0), 3), np.round(co.max(axis=0), 3)))

# ---- weights
def seg_dist(p, a, b):
    a, b = np.array(a), np.array(b)
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)

names = [b[0] for b in BONES]
W = np.zeros((nv, len(BONES)))
masks = []
x, y, z = co[:, 0], co[:, 1], co[:, 2]
for i, (n, par, h, t, r, mask) in enumerate(BONES):
    m = np.ones(nv, dtype=bool) if mask is None else mask(x, y, z)
    masks.append(m)
    if r > 0:
        W[:, i] = np.exp(-(seg_dist(co, h, t) / r) ** 2) * m
# a vertex nobody claims goes to the nearest trunk bone
orphan = W.sum(axis=1) < 1e-6
if orphan.any():
    trunk = [i for i, b in enumerate(BONES) if b[4] > 0 and b[5] is None] or [1]
    d = np.stack([seg_dist(co[orphan], BONES[i][2], BONES[i][3]) for i in trunk], axis=1)
    W[np.nonzero(orphan)[0], np.array(trunk)[d.argmin(axis=1)]] = 1.0
W /= W.sum(axis=1, keepdims=True)
# smooth along the edges, keep the masks
edges = np.array([e.vertices[:] for e in me.edges])
deg = np.bincount(edges.ravel(), minlength=nv).astype(np.float64)
for _ in range(10):
    acc = np.zeros_like(W)
    np.add.at(acc, edges[:, 0], W[edges[:, 1]])
    np.add.at(acc, edges[:, 1], W[edges[:, 0]])
    W = 0.5 * W + 0.5 * acc / np.maximum(deg, 1.0)[:, None]
    for i, m in enumerate(masks): W[~m, i] = 0.0
    s = W.sum(axis=1, keepdims=True)
    bad = s[:, 0] < 1e-9
    W[~bad] /= s[~bad]
# sharper: the dominant bone takes more (a skull must not bend with the neck)
W = W ** 2.2
W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-12)
# four influences
order = np.argsort(-W, axis=1)
keep = np.zeros_like(W, dtype=bool)
np.put_along_axis(keep, order[:, :4], True, axis=1)
W[~keep] = 0.0
W[W < 0.02] = 0.0
bad = W.sum(axis=1) < 1e-9
W[bad, 1] = 1.0
W /= W.sum(axis=1, keepdims=True)
for i, n in enumerate(names):
    print('  %-7s verts %5d  full %5d' % (n, int((W[:, i] > 0.02).sum()), int((W[:, i] > 0.9).sum())))

# ---- armature
arm_data = bpy.data.armatures.new('Armature')
arm = bpy.data.objects.new('Armature', arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = {}
for n, par, h, t, r, mask in BONES:
    b = arm_data.edit_bones.new(n)
    b.head = Vector(h); b.tail = Vector(t)
    if par: b.parent = eb[par]
    eb[n] = b
bpy.ops.object.mode_set(mode='OBJECT')
for i, n in enumerate(names):
    vg = obj.vertex_groups.new(name=n)
    idx = np.nonzero(W[:, i] > 0)[0]
    for k in idx: vg.add([int(k)], float(W[k, i]), 'REPLACE')
mod = obj.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
obj.parent = arm

if TEST:
    # posed frames through the same rule the game uses: a turn about a model-space axis through the bone's own joint
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'VERTEX'
    sc.render.resolution_x = 900; sc.render.resolution_y = 700
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.25, 0.25, 0.27)
    lo, hi = co.min(axis=0), co.max(axis=0)
    size = float(max(hi - lo))
    def cam(loc, rot):
        cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = size * 1.3
        c = bpy.data.objects.new('c', cd); sc.collection.objects.link(c); c.location = loc; c.rotation_euler = rot; sc.camera = c
        return c
    def turn(pose):
        # pose: {bone: (axis, deg)}; parents first (BONES order)
        for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        for n in names:
            if n not in pose: continue
            axis, deg = pose[n]
            pb = arm.pose.bones[n]
            head = pb.matrix.to_translation()
            rot = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-head)
            pb.matrix = rot @ pb.matrix
            bpy.context.view_layer.update()
    X = (1, 0, 0); Z = (0, 0, 1); Y = (0, 1, 0)
    poses = []
    if NAME == 'cat_walk':
        # about +X a bone hanging down swings its tip towards -Y (forward) for a negative angle
        f = -1.0
        def gait(u0):
            p = {}
            for pre, off, front in (('hl', 0.0, False), ('fl', 0.25, True), ('hr', 0.5, False), ('fr', 0.75, True)):
                u = (u0 + off) % 1.0
                if u < 0.6: sw = 1 - 2 * u / 0.6; lift = 0.0
                else: sw = -1 + 2 * (u - 0.6) / 0.4; lift = math.sin(math.pi * (u - 0.6) / 0.4)
                A = 20.0
                p[pre + '1'] = (X, f * A * sw)
                p[pre + '2'] = (X, f * (32.0 if front else -34.0) * lift)
                p[pre + '3'] = (X, f * (-30.0 if front else 34.0) * lift)
            p['spine'] = (Z, 3.0 * math.sin(2 * math.pi * u0)); p['tail1'] = (Y, 8 * math.sin(2 * math.pi * u0))
            return p
        poses = [gait(0.0), gait(0.2), gait(0.4), gait(0.7), {'neck': (X, 18), 'head': (Z, 30), 'tail1': (X, -50), 'tail2': (X, -30)}]
    elif NAME == 'cat_sit':
        poses = [{'neck': (Z, 25), 'head': (Z, 30)}, {'neck': (X, -12), 'head': (X, -15), 'earL': (Y, 25), 'earR': (Y, -25)}, {'spine': (X, 6), 'chest': (X, 5), 'head': (Y, 18)}]
    else:
        poses = [{'neck': (Z, 25), 'head': (Z, 25)}, {'neck': (X, -16), 'head': (X, -12), 'tail1': (Z, 25), 'tail2': (Z, 20), 'tail3': (Z, 15)}, {'chest': (X, -5), 'head': (X, 14), 'earA': (X, 20), 'tail1': (Z, -25)}]
    c1 = cam((5, 0, float(hi[2]) * 0.5), (math.radians(90), 0, math.radians(90)))
    for i, p in enumerate(poses):
        turn(p)
        sc.render.filepath = '%s/pose_%s_%d.png' % (OUT, NAME, i)
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(c1, do_unlink=True)
    c2 = cam((3.5, -3.5, float(hi[2]) * 0.5 + 2.0), (math.radians(68), 0, math.radians(45)))
    for i, p in enumerate(poses[:2] + poses[-1:]):
        turn(p)
        sc.render.filepath = '%s/pose_%s_q%d.png' % (OUT, NAME, i)
        bpy.ops.render.render(write_still=True)
    for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    bpy.data.objects.remove(c2, do_unlink=True)

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); obj.select_set(True)
bpy.context.view_layer.objects.active = arm
out = '%s/SK_S37_%s.fbx' % (OUT, NAME)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False,
                         mesh_smooth_type='FACE', colors_type='SRGB', axis_forward='-Y', axis_up='Z', apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X')
bpy.ops.wm.save_as_mainfile(filepath='%s/rig_%s.blend' % (OUT, NAME))
print('S37B_RIG saved', out, os.path.getsize(out))
