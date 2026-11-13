# Stage 30b: skin-only copy of the first-person arms for the Meshy retexture (clothes use a separate UV layout).
# blender -b -P s30_arms_skin_glb.py -- in.fbx out.glb
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
kept = 0
for o in meshes:
    names = [m.name.lower() if m else '' for m in o.data.materials]
    bpy.context.view_layer.objects.active = o
    bm = bmesh.new(); bm.from_mesh(o.data)
    drop = [f for f in bm.faces if 'casualsuit' in (names[f.material_index] if f.material_index < len(names) else '')]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.to_mesh(o.data); bm.free()
    kept += len(o.data.polygons)
# remove armature modifiers / armatures: Meshy needs a static, textured surface with the original UVs
for o in list(bpy.context.scene.objects):
    if o.type == 'MESH':
        for md in list(o.modifiers): o.modifiers.remove(md)
        o.parent = None
    elif o.type == 'ARMATURE':
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_texcoords=True, export_normals=True,
                          export_materials='PLACEHOLDER', export_skins=False, export_animations=False)
print('SKIN_GLB faces', kept, out)
