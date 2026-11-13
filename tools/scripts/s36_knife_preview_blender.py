# Stage 36: quick Cycles preview of the knife FBX (shape check).  blender -b -P s36_knife_preview_blender.py -- in.fbx out.png
import bpy, sys, math
from mathutils import Vector
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
cols = {'Steel': ((0.62, 0.63, 0.65, 1), 1.0, 0.25), 'Wood': ((0.22, 0.10, 0.045, 1), 0.0, 0.55), 'Brass': ((0.80, 0.56, 0.22, 1), 1.0, 0.3)}
for m in ob.data.materials:
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    c, met, r = cols.get(m.name.split('.')[0], ((0.5, 0.5, 0.5, 1), 0, 0.5))
    b.inputs['Base Color'].default_value = c; b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = r
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
sc.render.resolution_x = 1100; sc.render.resolution_y = 520
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.56, 0.6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
for loc, e in (((0.3, -0.5, 0.5), 60), ((-0.3, -0.3, 0.2), 20)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = 0.4
    lo = bpy.data.objects.new('l', l); lo.location = loc; sc.collection.objects.link(lo)
    lo.rotation_euler = (Vector((0.05, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('c'); cam.lens = 70
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0.06, -0.62, 0.16)
co.rotation_euler = (Vector((0.045, 0, -0.005)) - Vector(co.location)).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('S36KNIFE preview', out)
