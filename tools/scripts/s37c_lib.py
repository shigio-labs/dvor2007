# -*- coding: utf-8 -*-
# Stage 37c helper library for the scripts run inside the live editor (through the MCP python toolset):
# asset import (textures, static meshes), small materials, material instances, and a cable laid from short cylinders.
import math, os
import unreal
import s37_lib
from s37_lib import *

EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
BASE = '/Game/Dvor2007/Environment/S37C'
TAG = 'S37COwned'
LOG = {'errors': [], 'made': []}

def tex_import(path, dest, name=None, normal=False, srgb=True):
    name = name or os.path.splitext(os.path.basename(path))[0]
    t = unreal.AssetImportTask()
    t.filename = path; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t])
    a = EA.load_asset(dest + '/' + name)
    if not a:
        LOG['errors'].append('texture ' + name); return None
    if normal:
        a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property('srgb', False)
    else:
        a.set_editor_property('srgb', bool(srgb))
    EA.save_loaded_asset(a, False)
    return a

def fresh(name, base=BASE):
    path = base + '/' + name
    if EA.does_asset_exist(path):
        m = EA.load_asset(path); MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(name, base, unreal.Material, unreal.MaterialFactoryNew())
    return m

def finish(m):
    MEL.recompile_material(m); EA.save_loaded_asset(m, False); LOG['made'].append(m.get_name()); return m

def expr(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e

def link(a, out, b, inp): MEL.connect_material_expressions(a, out, b, inp)
def to_prop(a, out, prop): MEL.connect_material_property(a, out, prop)
MP = unreal.MaterialProperty

def sample(m, texture, x, y, normal=False, param=None):
    cls = unreal.MaterialExpressionTextureSampleParameter2D if param else unreal.MaterialExpressionTextureSample
    ts = MEL.create_material_expression(m, cls, x, y)
    if param: ts.set_editor_property('parameter_name', param)
    ts.set_editor_property('texture', texture)
    ts.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    return ts

def const(m, v, x, y):
    return expr(m, unreal.MaterialExpressionConstant, x, y, r=float(v))

def const3(m, rgb, x, y):
    return expr(m, unreal.MaterialExpressionConstant3Vector, x, y, constant=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))

def flat_mat(name, colour, rough, metal=0.0, emissive=None):
    m = fresh(name)
    to_prop(const3(m, colour, -500, 0), '', MP.MP_BASE_COLOR)
    to_prop(const(m, rough, -500, 200), '', MP.MP_ROUGHNESS)
    if metal > 0: to_prop(const(m, metal, -500, 320), '', MP.MP_METALLIC)
    if emissive: to_prop(const3(m, emissive, -500, 440), '', MP.MP_EMISSIVE_COLOR)
    return finish(m)

def tex_mat(name, bc, normal=None, rough=0.7, rough_from_alpha=False, tint=None):
    m = fresh(name)
    ts = sample(m, bc, -700, 0)
    if tint:
        mul = expr(m, unreal.MaterialExpressionMultiply, -400, 0)
        link(ts, 'RGB', mul, 'A'); link(const3(m, tint, -700, -200), '', mul, 'B'); to_prop(mul, '', MP.MP_BASE_COLOR)
    else:
        to_prop(ts, 'RGB', MP.MP_BASE_COLOR)
    if rough_from_alpha: to_prop(ts, 'A', MP.MP_ROUGHNESS)
    else: to_prop(const(m, rough, -700, 250), '', MP.MP_ROUGHNESS)
    if normal:
        to_prop(sample(m, normal, -700, 400, True), 'RGB', MP.MP_NORMAL)
    return finish(m)

def mi_make(name, parent, base=BASE, textures=None, scalars=None, vectors=None):
    """A material instance of parent (created or reused), with the given parameter overrides."""
    path = base + '/' + name
    mi = EA.load_asset(path) if EA.does_asset_exist(path) else AT.create_asset(name, base, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    par = EA.load_asset(parent) if isinstance(parent, str) else parent
    MEL.set_material_instance_parent(mi, par)
    for k, v in (textures or {}).items(): MEL.set_material_instance_texture_parameter_value(mi, k, EA.load_asset(v) if isinstance(v, str) else v)
    for k, v in (scalars or {}).items(): MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (vectors or {}).items(): MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*[float(c) for c in v]))
    MEL.update_material_instance(mi)
    EA.save_loaded_asset(mi, False)
    LOG['made'].append(name)
    return mi

def fbx_static(path, dest, collision=False, combine=False):
    opt = unreal.FbxImportUI()
    opt.import_mesh = True; opt.import_as_skeletal = False; opt.import_materials = False; opt.import_textures = False; opt.import_animations = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sm = opt.static_mesh_import_data
    sm.combine_meshes = bool(combine); sm.auto_generate_collision = bool(collision); sm.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    sm.build_nanite = False
    t = unreal.AssetImportTask()
    t.filename = path; t.destination_path = dest
    t.automated = True; t.replace_existing = True; t.save = True; t.options = opt
    AT.import_asset_tasks([t])
    return [str(p) for p in t.imported_object_paths]

def set_slots(mesh, mats):
    """mats: {slot name fragment: material}; '*' for every other slot."""
    for i, slot in enumerate(mesh.static_materials):
        nm = str(slot.material_slot_name)
        pick = None
        for k, v in mats.items():
            if k != '*' and k.lower() in nm.lower(): pick = v
        if pick is None: pick = mats.get('*')
        if pick is not None: mesh.set_material(i, pick)
    EA.save_loaded_asset(mesh, False)

def owned(level, prefix):
    return [a for a in actors(level) if a.get_actor_label().startswith(prefix) and unreal.Name(TAG) in list(a.tags)]

def wipe(level, prefix):
    n = 0
    for a in owned(level, prefix):
        EAS.destroy_actor(a); n += 1
    reindex()
    return n

def put_mesh(label, mesh, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None, collide=False, shadow=True, tagl=(), folder='Stage37c'):
    m = EA.load_asset(mesh) if isinstance(mesh, str) else mesh
    a = EAS.spawn_actor_from_object(m, V(*loc), R(*rot))
    a.set_actor_label(label); a.set_actor_scale3d(V(*scale)); a.set_folder_path(folder)
    tags(a, TAG, *tagl)
    c = smc(a)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collide else unreal.CollisionEnabled.NO_COLLISION)
    c.set_cast_shadow(bool(shadow))
    if mat is not None:
        ms = mat if isinstance(mat, (list, tuple)) else [mat]
        for i, mm in enumerate(ms):
            if mm: c.set_material(i, EA.load_asset(mm) if isinstance(mm, str) else mm)
    return a

def catmull(pts, step):
    """Points every ~step cm along a Catmull-Rom curve through pts (3-tuples)."""
    out = [tuple(pts[0])]
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        seg = math.dist(p1, p2)
        n = max(1, int(round(seg / step)))
        for k in range(1, n + 1):
            t = k / float(n)
            q = []
            for d in range(3):
                q.append(0.5 * ((2 * p1[d]) + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t * t * t))
            out.append(tuple(q))
    return out

def cable(prefix, pts, radius, mat, level_tag=(), overlap=0.25):
    """Short cylinders from point to point (a thin wire). Returns the number of pieces."""
    n = 0
    cyl = EA.load_asset(CYL)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = [b[k] - a[k] for k in range(3)]
        L = math.sqrt(sum(x * x for x in d))
        if L < 0.05: continue
        mid = [(a[k] + b[k]) * 0.5 for k in range(3)]
        yaw = math.degrees(math.atan2(d[1], d[0])); pitch = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
        # the engine cylinder stands along Z: pitch it down onto the direction
        act = EAS.spawn_actor_from_object(cyl, V(*mid), unreal.Rotator(pitch=pitch - 90.0, yaw=yaw, roll=0.0))
        act.set_actor_label('%s_%02d' % (prefix, n)); act.set_folder_path('Stage37c')
        act.set_actor_scale3d(V(radius * 2 / 100.0, radius * 2 / 100.0, (L + overlap) / 100.0))
        tags(act, TAG, *level_tag)
        c = smc(act)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_cast_shadow(False)
        c.set_material(0, EA.load_asset(mat) if isinstance(mat, str) else mat)
        n += 1
    return n

def bounds(a):
    o, e = a.get_actor_bounds(False)
    return (o.x - e.x, o.y - e.y, o.z - e.z), (o.x + e.x, o.y + e.y, o.z + e.z)

def move_by(a, dx=0.0, dy=0.0, dz=0.0):
    l = a.get_actor_location()
    a.set_actor_location(V(l.x + dx, l.y + dy, l.z + dz), False, False)

def rest_on(a, z, margin=0.0):
    """Lower or raise the actor so that the bottom of its bounds stands on height z."""
    lo, hi = bounds(a)
    move_by(a, dz=z + margin - lo[2])

def hide(a):
    a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
    try: a.set_editor_property('hidden', True)
    except Exception: pass
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    tags(a, 'S37CHidden')

print('s37c_lib loaded')
