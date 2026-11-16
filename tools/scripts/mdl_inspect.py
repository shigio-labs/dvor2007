# Stage 43: prints the object tree of model files (to decide how to split packs into single things).
#   blender -b --python mdl_inspect.py -- <out.json> <file.glb> [<file.glb> ...]
import bpy, sys, json, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, FILES = argv[0], argv[1:]
res = {}
for f in FILES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    dg = bpy.context.evaluated_depsgraph_get()

    def bounds(objs):
        lo = Vector((1e18,) * 3)
        hi = Vector((-1e18,) * 3)
        n = 0
        for o in objs:
            if o.type != 'MESH':
                continue
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
                hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
            n += 1
        return (lo, hi, n)

    def tris(objs):
        t = 0
        for o in objs:
            if o.type == 'MESH':
                t += sum(len(p.vertices) - 2 for p in o.data.polygons)
        return t

    def desc(o):
        return [o] + [d for c in o.children for d in desc(c)]

    rows = []

    def walk(o, depth):
        ds = desc(o)
        lo, hi, n = bounds(ds)
        if n:
            s = hi - lo
            c = (hi + lo) * 0.5
            rows.append({'d': depth, 'name': o.name, 'type': o.type, 'meshes': n, 'tris': tris(ds), 'size': [round(s.x, 3), round(s.y, 3), round(s.z, 3)], 'c': [round(c.x, 3), round(c.y, 3), round(c.z, 3)],
                         'mats': sorted({sl.material.name for d in ds if d.type == 'MESH' for sl in d.material_slots if sl.material})[:6]})
        if depth < 3:
            for ch in o.children:
                walk(ch, depth + 1)

    for o in bpy.context.scene.objects:
        if o.parent is None:
            walk(o, 0)
    res[os.path.basename(f)] = rows
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('INSPECT ok', len(res))
