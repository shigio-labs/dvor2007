# Stage 37c (Blender 4.2, background): the yard animals again - real fur instead of colour in the vertices.
#   The stage 37b skeletal models were made from the "colour in the vertices" copies of the generated animals: every
#   triangle corner was its own vertex, so the surface looked like shards and cracked when the bones moved. Here:
#     - the same geometry (so the stage 37b bone tables still fit) is welded back into one skin;
#     - a new unwrap: six-sided projection by SMOOTHED normals (a few dozen large islands instead of thousands), and the
#       generator's colour and normal maps are baked into it; every empty texel of the atlas is filled from its
#       neighbours, so the lower mips have nothing foreign to bleed in (the reason for the vertex colours in stage 37);
#     - the stage 37b skeleton and weights (computed on the welded skin: no cracks), plus marker bones pet0..pet4 on the
#       fur along the head and the back (and pet0n..pet4n 3 cm outside them): the path of a stroking hand.
# Usage: blender -b -P s37c_blender_rig.py -- <cat_sit|cat_walk|dog> <out_dir> [test]
import bpy, bmesh, sys, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_src = open('D:/dvor2007_work/scripts/s37b_blender_rig.py', encoding='utf-8').read()
exec(_src[:_src.index('bpy.ops.wm.read_factory_settings')])      # NAME, OUT, TEST, the bone tables (SRC, BONES)
os.makedirs(OUT, exist_ok=True)
MESHY = 'D:/asset/meshy/s37'
TEXSRC = {'cat_sit': 'cat_sit', 'cat_walk': 'cat_loaf', 'dog': 'dog_lying'}[NAME]
c_ = -0.015
PETS = {
    'cat_sit': [('head', (c_, -0.118, 0.39), (0, -0.15, 1)), ('neck', (c_, -0.085, 0.355), (0, 0.75, 0.66)), ('chest', (c_, -0.04, 0.30), (0, 0.93, 0.37)),
                ('spine', (c_, 0.015, 0.235), (0, 0.98, 0.2)), ('pelvis', (c_, 0.07, 0.15), (0, 1, 0.05))],
    'cat_walk': [('head', (0.01, -0.25, 0.27), (0, -0.1, 1)), ('neck', (0.005, -0.195, 0.26), (0, 0.15, 1)), ('chest', (0, -0.12, 0.25), (0, 0, 1)),
                 ('spine', (0, -0.02, 0.245), (0, 0, 1)), ('pelvis', (0, 0.09, 0.235), (0, 0.05, 1))],
    'dog': [('head', (-0.115, -0.41, 0.375), (0, 0, 1)), ('neck', (-0.04, -0.30, 0.34), (0.1, 0.2, 1)), ('chest', (-0.02, -0.20, 0.28), (0, 0.1, 1)),
            ('spine', (0, -0.05, 0.23), (0, 0, 1)), ('pelvis', (0, 0.14, 0.2), (0, 0, 1))],
}[NAME]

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
n_before = len(me.vertices)
if not me.uv_layers: raise RuntimeError('the source has no UV layer: ' + SRC)
me.uv_layers[0].name = 'orig'

# ---- one skin
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(me); bm.free()
while me.color_attributes: me.color_attributes.remove(me.color_attributes[0])
for p in me.polygons: p.use_smooth = True
me.update()
print('S37C_RIG %s verts %d -> %d faces %d' % (NAME, n_before, len(me.vertices), len(me.polygons)))

# ---- the new unwrap: projection along the axis the smoothed normal looks at
nf = len(me.polygons)
N = np.array([p.normal[:] for p in me.polygons], dtype=np.float64)
A = np.array([p.area for p in me.polygons], dtype=np.float64)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
pairs = []
for e in bm.edges:
    lf = e.link_faces
    if len(lf) == 2: pairs.append((lf[0].index, lf[1].index))
pairs = np.array(pairs, dtype=np.int64)
S = N * A[:, None]
for _ in range(10):
    acc = S.copy()
    np.add.at(acc, pairs[:, 0], S[pairs[:, 1]]); np.add.at(acc, pairs[:, 1], S[pairs[:, 0]])
    S = acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12) * A[:, None]
Sn = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
AX = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=np.float64)
label = np.argmax(Sn @ AX.T, axis=1)
adj = [[] for _ in range(nf)]
for a, b in pairs: adj[a].append(b); adj[b].append(a)
def components(lab):
    comp = -np.ones(nf, dtype=np.int64); n = 0
    for s in range(nf):
        if comp[s] >= 0: continue
        stack = [s]; comp[s] = n
        while stack:
            f = stack.pop()
            for g in adj[f]:
                if comp[g] < 0 and lab[g] == lab[f]: comp[g] = n; stack.append(g)
        n += 1
    return comp, n
MINF = 90
for it in range(60):
    comp, n = components(label)
    size = np.bincount(comp, minlength=n)
    if (size >= MINF).all(): break
    # a small island joins the neighbour it shares the longest border with
    votes = {}
    for fa, fb in pairs:
        ca, cb = comp[fa], comp[fb]
        if ca == cb: continue
        if size[ca] < MINF: d = votes.setdefault(int(ca), {}); d[int(label[fb])] = d.get(int(label[fb]), 0) + 1
        if size[cb] < MINF: d = votes.setdefault(int(cb), {}); d[int(label[fa])] = d.get(int(label[fa]), 0) + 1
    if not votes: break
    newlab = label.copy()
    best = np.full(n, -1, dtype=np.int64)
    for c, v in votes.items(): best[c] = max(v.items(), key=lambda kv: kv[1])[0]
    pick = best[comp]
    newlab[pick >= 0] = pick[pick >= 0]
    label = newlab
comp, ncomp = components(label)
print('  islands', ncomp, 'smallest', int(np.bincount(comp).min()), 'largest', int(np.bincount(comp).max()))
uvl = bm.loops.layers.uv.new('clean')
for f in bm.faces:
    k = int(label[f.index])
    for loop in f.loops:
        co = loop.vert.co
        if k < 2: uv = (co.y if k == 0 else -co.y, co.z)
        elif k < 4: uv = (-co.x if k == 2 else co.x, co.z)
        else: uv = (co.x, co.y if k == 4 else -co.y)
        loop[uvl].uv = (uv[0] + 3.0 * (comp[f.index] % 37), uv[1] + 3.0 * (comp[f.index] // 37))      # islands apart before packing
for e in bm.edges:
    lf = e.link_faces
    e.seam = bool(len(lf) == 2 and comp[lf[0].index] != comp[lf[1].index])
bm.to_mesh(me); bm.free()
me.uv_layers.active = me.uv_layers['clean']
me.uv_layers['clean'].active_render = True
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, margin=0.006)
bpy.ops.object.mode_set(mode='OBJECT')

# ---- bake the generator's maps into the new unwrap
RES = 2048
def img_load(path, noncolor=False):
    im = bpy.data.images.load(path)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im
src_bc = img_load('%s/%s/%s_base_color.png' % (MESHY, TEXSRC, TEXSRC))
src_n = img_load('%s/%s/%s_normal.png' % (MESHY, TEXSRC, TEXSRC), True)
mat = bpy.data.materials.new('M_bake'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'orig'
tbc = nt.nodes.new('ShaderNodeTexImage'); tbc.image = src_bc; nt.links.new(uvn.outputs['UV'], tbc.inputs['Vector'])
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = src_n; nt.links.new(uvn.outputs['UV'], tn.inputs['Vector'])
emit = nt.nodes.new('ShaderNodeEmission'); nt.links.new(tbc.outputs['Color'], emit.inputs['Color'])
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.uv_map = 'orig'; nt.links.new(tn.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
target = nt.nodes.new('ShaderNodeTexImage')
me.materials.clear(); me.materials.append(mat)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
sc.render.bake.margin = 24; sc.render.bake.margin_type = 'EXTEND'
sc.render.bake.use_selected_to_active = False
sc.render.bake.use_clear = False          # the image starts with alpha 0: what the bake does not touch is a hole to fill

def bake(kind, name, noncolor):
    im = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    px0 = np.zeros((RES, RES, 4), dtype=np.float32); im.pixels.foreach_set(px0.ravel())
    target.image = im
    for n in nt.nodes: n.select = False
    target.select = True; nt.nodes.active = target
    if kind == 'EMIT':
        nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
        bpy.ops.object.bake(type='EMIT')
    else:
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
    px = np.empty(RES * RES * 4, dtype=np.float32); im.pixels.foreach_get(px)
    return px.reshape(RES, RES, 4)

def fill_holes(px):
    """Every texel without colour takes it from the nearest filled ones (a pyramid: pull the known up, push it back down)."""
    col = px[..., :3].copy(); w = (px[..., 3] > 0.5).astype(np.float32)
    col *= w[..., None]
    levels = [(col, w)]
    while levels[-1][0].shape[0] > 1:
        c, ww = levels[-1]
        h = c.shape[0] // 2
        c2 = c.reshape(h, 2, h, 2, 3).sum(axis=(1, 3)); w2 = ww.reshape(h, 2, h, 2).sum(axis=(1, 3))
        nz = w2 > 0
        c2[nz] /= w2[nz][:, None]; w2 = nz.astype(np.float32)
        c2 *= w2[..., None]
        levels.append((c2, w2))
    up = levels[-1][0]
    for c, ww in reversed(levels[:-1]):
        big = np.repeat(np.repeat(up, 2, axis=0), 2, axis=1)
        up = np.where(ww[..., None] > 0, c, big)
    return up

def save_png(arr, path, noncolor):
    """arr: (RES, RES, 3) values as they must stand in the file, rows from the bottom (Blender's order)."""
    im = bpy.data.images.new('save_' + os.path.basename(path), RES, RES, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    rgba = np.concatenate([np.clip(arr, 0.0, 1.0), np.ones((RES, RES, 1), dtype=np.float32)], axis=2).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
bc = fill_holes(bake('EMIT', 'bake_bc', False))
# the bake is linear: to sRGB for the file
srgb = np.where(bc <= 0.0031308, bc * 12.92, 1.055 * np.power(np.clip(bc, 0, None), 1 / 2.4) - 0.055)
save_png(srgb, '%s/T_S37C_%s_BC.png' % (OUT, NAME), False)
nm = fill_holes(bake('NORMAL', 'bake_n', True))
nm[..., 1] = 1.0 - nm[..., 1]                       # the engine reads the green channel the other way round
save_png(nm, '%s/T_S37C_%s_N.png' % (OUT, NAME), True)
print('  baked', '%s/T_S37C_%s_BC.png' % (OUT, NAME))
# the look in the scene: the baked colour through the new unwrap
fin = bpy.data.materials.new('fur'); fin.use_nodes = True
ft = fin.node_tree; fb = ft.nodes['Principled BSDF']
fi = ft.nodes.new('ShaderNodeTexImage'); fi.image = bpy.data.images.load('%s/T_S37C_%s_BC.png' % (OUT, NAME))
ft.links.new(fi.outputs['Color'], fb.inputs['Base Color']); fb.inputs['Roughness'].default_value = 0.85
ft.nodes.active = fi
me.materials.clear(); me.materials.append(fin)
me.uv_layers.remove(me.uv_layers['orig'])
me.uv_layers['clean'].name = 'UVMap'

# ---- weights (the stage 37b rule on the welded skin)
co = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
nv = len(co)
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
    if r > 0: W[:, i] = np.exp(-(seg_dist(co, h, t) / r) ** 2) * m
orphan = W.sum(axis=1) < 1e-6
if orphan.any():
    trunk = [i for i, b in enumerate(BONES) if b[4] > 0 and b[5] is None] or [1]
    d = np.stack([seg_dist(co[orphan], BONES[i][2], BONES[i][3]) for i in trunk], axis=1)
    W[np.nonzero(orphan)[0], np.array(trunk)[d.argmin(axis=1)]] = 1.0
W /= W.sum(axis=1, keepdims=True)
edges = np.array([e.vertices[:] for e in me.edges])
deg = np.bincount(edges.ravel(), minlength=nv).astype(np.float64)
for _ in range(10):
    acc = np.zeros_like(W)
    np.add.at(acc, edges[:, 0], W[edges[:, 1]]); np.add.at(acc, edges[:, 1], W[edges[:, 0]])
    W = 0.5 * W + 0.5 * acc / np.maximum(deg, 1.0)[:, None]
    for i, m in enumerate(masks): W[~m, i] = 0.0
    s = W.sum(axis=1, keepdims=True)
    bad = s[:, 0] < 1e-9
    W[~bad] /= s[~bad]
W = W ** 2.2
W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-12)
order = np.argsort(-W, axis=1)
keep = np.zeros_like(W, dtype=bool)
np.put_along_axis(keep, order[:, :4], True, axis=1)
W[~keep] = 0.0
W[W < 0.02] = 0.0
bad = W.sum(axis=1) < 1e-9
W[bad, 1] = 1.0
W /= W.sum(axis=1, keepdims=True)

# ---- where a hand strokes: points on the fur over the head, the nape and along the back
bmq = bmesh.new(); bmq.from_mesh(me)
tree = BVHTree.FromBMesh(bmq)
pets = []
for i, (parent, inside, outward) in enumerate(PETS):
    d = Vector(outward).normalized(); p = Vector(inside)
    hit = tree.ray_cast(p + d * 1.0, -d)
    at = hit[0] if hit[0] is not None else p + d * 0.05
    pets.append((i, parent, at, d))
    print('  pet%d on %-6s at %s' % (i, parent, tuple(round(v, 3) for v in at)))
bmq.free()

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
for i, parent, at, d in pets:
    b = arm_data.edit_bones.new('pet%d' % i); b.head = at; b.tail = at + d * 0.02; b.parent = eb[parent]
    b2 = arm_data.edit_bones.new('pet%dn' % i); b2.head = at + d * 0.03; b2.tail = at + d * 0.05; b2.parent = eb[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for i, n in enumerate(names):
    vg = obj.vertex_groups.new(name=n)
    idx = np.nonzero(W[:, i] > 0)[0]
    for k in idx: vg.add([int(k)], float(W[k, i]), 'REPLACE')
mod = obj.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
obj.parent = arm

if TEST:
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x = 900; sc.render.resolution_y = 700
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.25, 0.25, 0.27)
    lo, hi = co.min(axis=0), co.max(axis=0)
    size = float(max(hi - lo))
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = size * 1.35
    cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    def aim(az, el):
        cen = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
        a = math.radians(az); e = math.radians(el)
        cam.location = cen + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * 4.0
        cam.rotation_euler = (cen - cam.location).to_track_quat('-Z', 'Y').to_euler()
    def turn(pose):
        for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        for n in names:
            if n not in pose: continue
            axis, deg = pose[n]
            pb = arm.pose.bones[n]
            head = pb.matrix.to_translation()
            pb.matrix = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-head) @ pb.matrix
            bpy.context.view_layer.update()
    X = (1, 0, 0); Z = (0, 0, 1); Y = (0, 1, 0)
    if NAME == 'cat_walk':
        f = -1.0
        def gait(u0):
            p = {}
            for pre, off, front in (('hl', 0.0, False), ('fl', 0.25, True), ('hr', 0.5, False), ('fr', 0.75, True)):
                u = (u0 + off) % 1.0
                if u < 0.6: sw = 1 - 2 * u / 0.6; lift = 0.0
                else: sw = -1 + 2 * (u - 0.6) / 0.4; lift = math.sin(math.pi * (u - 0.6) / 0.4)
                p[pre + '1'] = (X, f * 20.0 * sw); p[pre + '2'] = (X, f * (32.0 if front else -34.0) * lift); p[pre + '3'] = (X, f * (-30.0 if front else 34.0) * lift)
            p['spine'] = (Z, 3.0 * math.sin(2 * math.pi * u0)); p['tail1'] = (Y, 8 * math.sin(2 * math.pi * u0))
            return p
        poses = [{}, gait(0.2), {'neck': (X, 18), 'head': (Z, 30), 'tail1': (X, -50), 'tail2': (X, -30)}]
    elif NAME == 'cat_sit':
        poses = [{}, {'neck': (Z, 25), 'head': (Z, 30)}, {'neck': (X, -12), 'head': (X, -15), 'earL': (Y, 25), 'earR': (Y, -25)}]
    else:
        poses = [{}, {'neck': (Z, 25), 'head': (Z, 25)}, {'neck': (X, -16), 'head': (X, -12), 'tail1': (Z, 25), 'tail2': (Z, 20), 'tail3': (Z, 15)}]
    for i, p in enumerate(poses):
        turn(p)
        for j, (az, el) in enumerate(((-60, 18), (205, 30))):
            aim(az, el)
            sc.render.filepath = '%s/pose_%s_%d%d.png' % (OUT, NAME, i, j)
            bpy.ops.render.render(write_still=True)
    for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    bpy.data.objects.remove(cam, do_unlink=True)

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); obj.select_set(True)
bpy.context.view_layer.objects.active = arm
outp = '%s/SK_S37_%s.fbx' % (OUT, NAME)
bpy.ops.export_scene.fbx(filepath=outp, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False,
                         mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z', apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', use_armature_deform_only=False, primary_bone_axis='Y', secondary_bone_axis='X')
bpy.ops.wm.save_as_mainfile(filepath='%s/rig_%s.blend' % (OUT, NAME))
print('S37C_RIG saved', outp, os.path.getsize(outp))
