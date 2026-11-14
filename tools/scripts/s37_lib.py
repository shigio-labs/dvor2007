# -*- coding: utf-8 -*-
# Stage 37 helper library, exec'd inside the live editor (through the MCP python toolset). Read/write helpers for level work.
import json, math, os, re
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
S37_TAG = 'S37Owned'

def W(): return UES.get_editor_world()
def V(x, y, z): return unreal.Vector(float(x), float(y), float(z))
def R(pitch=0.0, yaw=0.0, roll=0.0): return unreal.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll))
def lvl_of(a):
    try: return a.get_outer().get_outer().get_name()
    except Exception: return '?'
def actors(level=None):
    acts = EAS.get_all_level_actors()
    return [a for a in acts if lvl_of(a) == level] if level else acts
_BY = {}
def reindex():
    _BY.clear()
    for a in EAS.get_all_level_actors(): _BY.setdefault(a.get_actor_label(), a)
def one(label):
    a = _BY.get(label)
    if a is None or not unreal.SystemLibrary.is_valid(a):
        reindex(); a = _BY.get(label)
    return a
def set_level(name): LES.set_current_level_by_name(name)
def tags(a, *ts):
    cur = list(a.tags)
    for t in ts:
        if unreal.Name(t) not in cur: cur.append(unreal.Name(t))
    a.tags = cur
def smc(a): return a.get_component_by_class(unreal.StaticMeshComponent)
def mats_of(label):
    a = one(label)
    if not a: return None
    c = smc(a)
    return [c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())] if c else []
def load(path):
    a = unreal.load_asset(path)
    if not a: raise RuntimeError('asset not found: ' + path)
    return a
CUBE = '/Engine/BasicShapes/Cube'; CYL = '/Engine/BasicShapes/Cylinder'; SPH = '/Engine/BasicShapes/Sphere'; PLANE = '/Engine/BasicShapes/Plane'

def destroy_owned(level, prefix='S37_', keep=None):
    """Remove what an earlier run of the same script created in this level (labels S37_* with the stage tag)."""
    n = 0
    for a in actors(level):
        lb = a.get_actor_label()
        if lb.startswith(prefix) and unreal.Name(S37_TAG) in list(a.tags) and not (keep and keep(lb)):
            EAS.destroy_actor(a); n += 1
    reindex()
    return n

def mesh(label, path, loc, rot=None, scale=(1, 1, 1), tagl=(), folder='Stage37', collide=True, mat=None, movable=False, shadow=True, hidden_game=False):
    m = load(path) if isinstance(path, str) else path
    a = EAS.spawn_actor_from_object(m, V(*loc), rot or R())
    if a is None: raise RuntimeError('cannot spawn %s from %s' % (label, path))
    a.set_actor_label(label); a.set_actor_scale3d(V(*scale)); a.set_folder_path(folder)
    tags(a, S37_TAG, *tagl)
    c = smc(a)
    if c:
        if movable: c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collide else unreal.CollisionEnabled.NO_COLLISION)
        if not collide: c.set_editor_property('generate_overlap_events', False)
        c.set_cast_shadow(bool(shadow))
        if mat is not None:
            ms = mat if isinstance(mat, (list, tuple)) else [mat]
            for i, mm in enumerate(ms):
                if mm: c.set_material(i, load(mm) if isinstance(mm, str) else mm)
    if hidden_game: a.set_actor_hidden_in_game(True)
    _BY[label] = a
    return a

def box(label, lo, hi, mat=None, **kw):
    """Axis-aligned cube from two corners (world cm)."""
    c = [(lo[i] + hi[i]) * 0.5 for i in range(3)]; s = [abs(hi[i] - lo[i]) / 100.0 for i in range(3)]
    return mesh(label, CUBE, c, None, s, mat=mat, **kw)

def point(label, loc, tagl, yaw=0.0, folder='Stage37/Points'):
    a = EAS.spawn_actor_from_class(unreal.TargetPoint, V(*loc), R(yaw=yaw))
    a.set_actor_label(label); a.set_folder_path(folder); tags(a, S37_TAG, *tagl)
    _BY[label] = a
    return a

def light(label, loc, intensity, color=(1, 0.8, 0.6), radius=600.0, shadows=False, tagl=(), folder='Stage37/Lights', cls=None, rot=None, units=None):
    a = EAS.spawn_actor_from_class(cls or unreal.PointLight, V(*loc), rot or R())
    a.set_actor_label(label); a.set_folder_path(folder); tags(a, S37_TAG, *tagl)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    if units is not None: c.set_editor_property('intensity_units', units)
    c.set_intensity(float(intensity)); c.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    c.set_editor_property('attenuation_radius', float(radius)); c.set_cast_shadows(bool(shadows))
    _BY[label] = a
    return a

def decal(label, mat, loc, rot, size, tagl=(), folder='Stage37/Decals'):
    a = EAS.spawn_actor_from_class(unreal.DecalActor, V(*loc), rot)
    a.set_actor_label(label); a.set_folder_path(folder); tags(a, S37_TAG, *tagl)
    d = a.decal
    d.set_decal_material(load(mat) if isinstance(mat, str) else mat)
    d.set_editor_property('decal_size', V(*size))
    _BY[label] = a
    return a

def move(label, loc=None, rot=None, scale=None):
    a = one(label)
    if not a: raise RuntimeError('no actor ' + label)
    if loc is not None: a.set_actor_location(V(*loc), False, False)
    if rot is not None: a.set_actor_rotation(rot, False)
    if scale is not None: a.set_actor_scale3d(V(*scale))
    return a

def cube_fit(label, lo, hi):
    """Re-shape an existing axis-aligned engine-cube actor to span lo..hi (keeps its material and tags)."""
    a = one(label)
    if not a: raise RuntimeError('no actor ' + label)
    a.set_actor_location(V(*[(lo[i] + hi[i]) * 0.5 for i in range(3)]), False, False)
    a.set_actor_rotation(R(), False)
    a.set_actor_scale3d(V(*[abs(hi[i] - lo[i]) / 100.0 for i in range(3)]))
    return a

def trace(a, b, ignore=()):
    hit = unreal.SystemLibrary.line_trace_single(W(), V(*a), V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ignore), unreal.DrawDebugTrace.NONE, True)
    if not hit: return None
    t = hit.to_tuple()
    return {'p': [round(t[4].x, 1), round(t[4].y, 1), round(t[4].z, 1)], 'actor': t[9].get_actor_label() if t[9] else None, 'dist': round(t[3], 1)}

def ground(x, y, z_from=400.0, ignore=()):
    h = trace((x, y, z_from), (x, y, z_from - 900.0), ignore)
    return h['p'][2] if h else 0.0

def bounds(label):
    a = one(label)
    o, e = a.get_actor_bounds(False)
    return [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)], [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)]

def save_levels():
    return LES.save_all_dirty_levels()

reindex()
print('s37_lib loaded; actors=%d world=%s' % (len(_BY), W().get_name()))
