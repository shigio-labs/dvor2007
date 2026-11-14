# Stage 37 (Blender 4.2, background): clean up the Meshy animals for the game.
#   The generator's texture atlas is hundreds of tiny patches; in the lower mips they bleed into each other and a small
#   prop turns into "crystals" a few metres away. A clean unwrap is not possible either (the surface is too noisy: the
#   unwrap makes thousands of islands). So the colour is baked into the vertices (12k triangles on a 0.5 m animal is
#   a sample every centimetre) and the game draws it with a vertex-colour material: no textures, nothing to bleed.
#   Also: welded surface, smooth normals, real size, the pivot on the ground under the middle of the model.
# Usage: blender -b -P s37_rebake_blender.py -- <src_dir> <out_dir>
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
# name -> (which bounding-box dimension to fit: 'z' height / 'max' the longest side, size in metres)
JOBS = {'cat_sit': ('z', 0.47), 'cat_loaf': ('max', 0.60), 'crow': ('max', 0.47), 'dog_lying': ('max', 1.10), 'doghouse': ('z', 0.98)}

for name, (fit, size) in JOBS.items():
    glb = os.path.join(SRC, name, name + '.glb')
    if not os.path.exists(glb):
        print('S37_REBAKE missing', glb); continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = obj.data
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    dim = hi - lo
    k = size / (dim.z if fit == 'z' else max(dim.x, dim.y, dim.z))
    for v in me.vertices:
        v.co = Vector(((v.co.x - (lo.x + hi.x) * 0.5) * k, (v.co.y - (lo.y + hi.y) * 0.5) * k, (v.co.z - lo.z) * k))
    me.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.00002)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons: p.use_smooth = True
    # colour into the vertices
    col = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    me.color_attributes.active_color = col
    me.color_attributes.render_color_index = me.color_attributes.find('Col')
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    # a plain vertex-colour material (the game replaces it with its own)
    m2 = bpy.data.materials.new('M_S37_' + name); m2.use_nodes = True
    n2 = m2.node_tree; bsdf = n2.nodes['Principled BSDF']
    vc = n2.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    n2.links.new(vc.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.85
    me.materials.clear(); me.materials.append(m2)
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    obj.name = 'SM_S37_' + name; me.name = obj.name
    out = os.path.join(OUT, 'SM_S37_' + name + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_apply=True, export_yup=True, export_vertex_color='ACTIVE',
                              export_all_vertex_colors=False, export_materials='EXPORT')
    cols = [c.color for c in col.data]
    avg = [sum(c[i] for c in cols) / len(cols) for i in range(3)]
    print('S37_REBAKE %s verts=%d tris=%d dims=%.2f %.2f %.2f avg_col=%.2f %.2f %.2f -> %s' % (name, len(me.vertices), len(me.polygons), dim.x * k, dim.y * k, dim.z * k, avg[0], avg[1], avg[2], out))
print('S37_REBAKE done')
