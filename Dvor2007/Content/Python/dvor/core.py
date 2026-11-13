# -*- coding: utf-8 -*-
"""Shared helpers for the Dvor 2007 builders. Target: Unreal Engine 5.8 editor Python.

Design rules
* Every spawned actor gets tag 'DVOR_GEN' + 'DVOR_<SCENE>' and a World Outliner folder,
  so re-running a builder first deletes its previous output (idempotent).
* Logical asset names are resolved through data/assets_map.json. If a mapped asset path
  exists in the project it is used; otherwise an engine BasicShapes placeholder is built.
* Only documented API is used (EditorActorSubsystem, LevelEditorSubsystem, EditorAssetLibrary,
  AssetTools, MaterialEditingLibrary, SubobjectDataSubsystem). Anything optional is in try/except.
"""
import json, math, os, random
import unreal

from . import config as C

LOG_PREFIX = "[Dvor2007] "

def log(msg):
    unreal.log(LOG_PREFIX + str(msg))

def warn(msg):
    unreal.log_warning(LOG_PREFIX + "WARN " + str(msg))

def err(msg):
    unreal.log_error(LOG_PREFIX + "ERROR " + str(msg))

# ------------------------------------------------------------------ subsystems
def actor_sub():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def level_sub():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

def ue_sub():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

def asset_tools():
    return unreal.AssetToolsHelpers.get_asset_tools()

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary

def editor_world():
    return ue_sub().get_editor_world()

# ------------------------------------------------------------------ paths / data
PKG_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PKG_DIR, "data")

def project_dir():
    return os.path.abspath(unreal.Paths.project_dir())

def source_art_dir():
    # kit copies SourceArt next to the .uproject
    return os.path.join(project_dir(), "SourceArt")

def load_json(name):
    with open(os.path.join(DATA_DIR, name), "r", encoding="utf-8") as f:
        return json.load(f)

_ASSET_MAP = None

def asset_map():
    """assets_map.json, merged with data/assets_map.auto.json (kit v2 import step):
    an auto path is used only where the hand-written entry has no path."""
    global _ASSET_MAP
    if _ASSET_MAP is None:
        try:
            _ASSET_MAP = load_json("assets_map.json")
        except Exception as e:
            warn("assets_map.json not readable (%s) - placeholders only" % e)
            _ASSET_MAP = {}
        try:
            auto = load_json("assets_map.auto.json") if os.path.exists(os.path.join(DATA_DIR, "assets_map.auto.json")) else {}
        except Exception as e:
            warn("assets_map.auto.json not readable (%s)" % e); auto = {}
        for k, v in auto.items():
            cur = _ASSET_MAP.get(k)
            if isinstance(cur, dict):
                if not cur.get("path"):
                    cur["path"] = v.get("path", ""); cur["_auto_src"] = v.get("src", "")
                    if v.get("parts"): cur["parts"] = v["parts"]
            elif not cur:
                _ASSET_MAP[k] = dict(v)
    return _ASSET_MAP

def reset_asset_map():
    global _ASSET_MAP
    _ASSET_MAP = None

def resolve(logical):
    """Return a loaded asset (StaticMesh / Blueprint class / SkeletalMesh / Material) or None."""
    entry = asset_map().get(logical)
    if not entry:
        return None
    path = entry.get("path") if isinstance(entry, dict) else entry
    if not path:
        return None
    if not EAL.does_asset_exist(path.split(".")[0]):
        return None
    obj = EAL.load_asset(path)
    if obj is None:
        return None
    if isinstance(obj, unreal.Blueprint):
        try:
            return EAL.load_blueprint_class(path)
        except Exception:
            return obj
    return obj

def path_of(obj):
    try:
        return obj.get_path_name().split(".")[0]
    except Exception:
        return ""

def map_entry(logical):
    e = asset_map().get(logical)
    return e if isinstance(e, dict) else {}

# ------------------------------------------------------------------ math helpers
def V(x=0.0, y=0.0, z=0.0):
    return unreal.Vector(float(x), float(y), float(z))

def R(pitch=0.0, yaw=0.0, roll=0.0):
    # NB: unreal.Rotator positional order is (roll, pitch, yaw) -> always use keywords
    return unreal.Rotator(roll=float(roll), pitch=float(pitch), yaw=float(yaw))

def look_at(src, dst):
    return unreal.MathLibrary.find_look_at_rotation(V(*src), V(*dst))

def rotate2d(x, y, yaw_deg):
    a = math.radians(yaw_deg)
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))

def lc(r, g, b, a=1.0):
    return unreal.LinearColor(float(r), float(g), float(b), float(a))

# ------------------------------------------------------------------ scene bookkeeping
class Scene:
    """Context for one builder: tag, folder, random generator."""
    def __init__(self, name, seed=C.SEED):
        self.name = name
        self.tag = "DVOR_" + name.upper()
        self.rng = random.Random(seed)
        self.count = 0

    def clear(self):
        n = 0
        for a in actor_sub().get_all_level_actors():
            try:
                if unreal.Name(self.tag) in a.tags:
                    actor_sub().destroy_actor(a); n += 1
            except Exception:
                pass
        log("%s: removed %d old actors" % (self.name, n))

    def finish_actor(self, actor, label, folder):
        if actor is None:
            return None
        try:
            actor.set_actor_label(label)
        except Exception:
            pass
        try:
            actor.set_folder_path("Dvor2007/%s/%s" % (self.name, folder))
        except Exception:
            pass
        tags = list(actor.tags)
        tags += [unreal.Name("DVOR_GEN"), unreal.Name(self.tag)]
        actor.tags = tags
        self.count += 1
        return actor

# ------------------------------------------------------------------ spawning
_mesh_cache = {}

def mesh(path):
    if path not in _mesh_cache:
        _mesh_cache[path] = EAL.load_asset(path)
    return _mesh_cache[path]

def spawn_mesh(scene, label, mesh_obj, loc, rot=None, scale=(1, 1, 1), mat=None, folder="Misc",
               cast_shadow=True, collision=True):
    rot = rot or R()
    a = actor_sub().spawn_actor_from_class(unreal.StaticMeshActor, V(*loc), rot)
    if a is None:
        err("spawn failed: " + label); return None
    comp = a.static_mesh_component
    comp.set_static_mesh(mesh_obj)
    a.set_actor_scale3d(V(*scale))
    if mat is not None:
        mats = mat if isinstance(mat, (list, tuple)) else [mat]
        for i, m in enumerate(mats):
            if m is not None:
                comp.set_material(i, m)
    if not cast_shadow:
        comp.set_editor_property("cast_shadow", False)
    if not collision:
        try:
            comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            comp.set_collision_profile_name("NoCollision")  # stage7: persisted (set_collision_enabled alone is not saved)
        except Exception:
            pass
    return scene.finish_actor(a, label, folder)

def box(scene, label, center, size, mat=None, rot=None, folder="Geo", **kw):
    """Axis box: center (x,y,z) cm, size (sx,sy,sz) cm, using the 100cm engine cube."""
    return spawn_mesh(scene, label, mesh(C.CUBE), center, rot, (size[0] / 100.0, size[1] / 100.0, size[2] / 100.0), mat, folder, **kw)

def cyl(scene, label, center, diameter, height, mat=None, rot=None, folder="Geo", **kw):
    return spawn_mesh(scene, label, mesh(C.CYL), center, rot, (diameter / 100.0, diameter / 100.0, height / 100.0), mat, folder, **kw)

def sphere(scene, label, center, size, mat=None, rot=None, folder="Geo", **kw):
    s = size if isinstance(size, (list, tuple)) else (size, size, size)
    return spawn_mesh(scene, label, mesh(C.SPHERE), center, rot, (s[0] / 100.0, s[1] / 100.0, s[2] / 100.0), mat, folder, **kw)

def cone(scene, label, center, diameter, height, mat=None, rot=None, folder="Geo", **kw):
    return spawn_mesh(scene, label, mesh(C.CONE), center, rot, (diameter / 100.0, diameter / 100.0, height / 100.0), mat, folder, **kw)

def plane(scene, label, center, size_xy, mat=None, rot=None, folder="Geo", **kw):
    return spawn_mesh(scene, label, mesh(C.PLANE), center, rot, (size_xy[0] / 100.0, size_xy[1] / 100.0, 1.0), mat, folder, **kw)

def sign(scene, label, center, width, height, facing_yaw, mat, folder="Signs", thickness=3.0, backing=None):
    """Vertical textured sign. Plane normal (+Z) is turned to face 'facing_yaw' (pitch -90 -> +X).
    Texture orientation on the plane is corrected in the material (UVSwap/FlipU/FlipV from
    assets_map.json '_sign_uv_fix') - check CAM_Debug_UV after the first render."""
    rot = R(pitch=-90.0, yaw=facing_yaw)
    # plane local X/Y -> after pitch -90 the local X axis points down, so pass (height, width)
    p = plane(scene, label, center, (height, width), mat, rot, folder, cast_shadow=False, collision=False)
    if backing is not None:
        dx, dy = rotate2d(-thickness / 2.0 - 0.5, 0.0, facing_yaw)
        box(scene, label + "_Back", (center[0] + dx, center[1] + dy, center[2]),
            (thickness, width + 4, height + 4), backing, R(yaw=facing_yaw), folder)
    return p

def spawn_logical(scene, logical, label, loc, yaw=0.0, folder="Props", scale=None):
    """Spawn a mapped real asset if available. Returns actor or None (caller builds placeholder)."""
    obj = resolve(logical)
    if obj is None:
        return None
    e = map_entry(logical)
    yaw = yaw + float(e.get("yaw_offset", 0.0))
    z_off = float(e.get("z_offset", 0.0))
    s = scale or e.get("scale", [1, 1, 1])
    if isinstance(s, (int, float)):
        s = [s, s, s]
    loc = (loc[0], loc[1], loc[2] + z_off)
    if isinstance(obj, unreal.StaticMesh):
        root = spawn_mesh(scene, label, obj, loc, R(yaw=yaw), s, None, folder)
        # v3: multi-part imports (Interchange in 5.8 no longer combines by default): spawn the other parts
        # at the same transform (meshes are baked in model space) and attach them to the root part
        own = path_of(obj)
        for i, pp in enumerate(e.get("parts") or []):
            if pp.split(".")[0] == own or not EAL.does_asset_exist(pp.split(".")[0]):
                continue
            part = EAL.load_asset(pp)
            if not isinstance(part, unreal.StaticMesh):
                continue
            a = spawn_mesh(scene, "%s_part%02d" % (label, i), part, loc, R(yaw=yaw), s, None, folder)
            if a is not None and root is not None:
                try:
                    a.attach_to_actor(root, unreal.Name(""), unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
                except Exception:
                    pass
        return root
    try:
        a = actor_sub().spawn_actor_from_object(obj, V(*loc), R(yaw=yaw))
    except Exception:
        a = actor_sub().spawn_actor_from_class(obj, V(*loc), R(yaw=yaw))
    if a is None:
        return None
    a.set_actor_scale3d(V(*s))
    return scene.finish_actor(a, label, folder)

# ------------------------------------------------------------------ instanced meshes
def ism_actor(scene, label, mesh_obj, transforms, mat=None, folder="Instanced", max_fallback=400,
              cast_shadow=True):
    """One actor holding an InstancedStaticMeshComponent (via SubobjectDataSubsystem).
    Fallback: individual StaticMeshActors (capped)."""
    host = actor_sub().spawn_actor_from_class(unreal.Actor, V(0, 0, 0), R())
    ok = False
    if host is not None:
        try:
            sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
            handles = sds.k2_gather_subobject_data_for_instance(host)
            params = unreal.AddNewSubobjectParams(parent_handle=handles[0],
                                                  new_class=unreal.InstancedStaticMeshComponent,
                                                  blueprint_context=None)
            new_handle, fail = sds.add_new_subobject(params)
            data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(new_handle)
            comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(data)
            if comp is None:
                raise RuntimeError("no component (%s)" % fail)
            comp.set_static_mesh(mesh_obj)
            if mat is not None:
                comp.set_material(0, mat)
            if not cast_shadow:
                comp.set_editor_property("cast_shadow", False)
            comp.add_instances(transforms, False, True)
            ok = True
            scene.finish_actor(host, label, folder)
            log("ISM %s: %d instances" % (label, len(transforms)))
        except Exception as e:
            warn("ISM path failed for %s (%s) - falling back to single actors" % (label, e))
            try:
                actor_sub().destroy_actor(host)
            except Exception:
                pass
    if not ok:
        for i, t in enumerate(transforms[:max_fallback]):
            loc = t.translation; rot = t.rotation.rotator(); s = t.scale3d
            spawn_mesh(scene, "%s_%04d" % (label, i), mesh_obj, (loc.x, loc.y, loc.z), rot, (s.x, s.y, s.z), mat, folder,
                       cast_shadow=cast_shadow, collision=False)
    return ok

def xform(loc, rot=None, scale=(1, 1, 1)):
    return unreal.Transform(V(*loc), rot or R(), V(*scale))

# ------------------------------------------------------------------ decals & lights
def decal(scene, label, loc, size, mat, yaw=0.0, folder="Decals"):
    """Ground decal: projects along local X -> pitch -90 points it down. size=(depth, sx, sy)."""
    a = actor_sub().spawn_actor_from_class(unreal.DecalActor, V(*loc), R(pitch=-90.0, yaw=yaw))
    if a is None:
        return None
    a.set_decal_material(mat)
    try:
        a.decal.set_editor_property("decal_size", V(*size))
    except Exception:
        a.set_actor_scale3d(V(size[0] / 256.0, size[1] / 256.0, size[2] / 256.0))
    return scene.finish_actor(a, label, folder)

def comp_of(actor, cls):
    try:
        return actor.get_component_by_class(cls)
    except Exception:
        return None

def light(scene, label, cls, loc, rot=None, intensity=None, color=None, temperature=None,
          attenuation=None, folder="Lights", cast_shadows=True, source_radius=None, inner=None, outer=None,
          volumetric=None):
    a = actor_sub().spawn_actor_from_class(cls, V(*loc), rot or R())
    if a is None:
        return None
    lc_ = comp_of(a, unreal.LightComponent)
    if lc_ is not None:
        try:
            lc_.set_mobility(unreal.ComponentMobility.MOVABLE)
        except Exception:
            pass
        if intensity is not None:
            lc_.set_intensity(float(intensity))
        if color is not None:
            lc_.set_light_color(lc(*color))
        if temperature is not None:
            lc_.set_use_temperature(True); lc_.set_temperature(float(temperature))
        if attenuation is not None:
            try:
                lc_.set_attenuation_radius(float(attenuation))
            except Exception:
                pass
        if source_radius is not None:
            try:
                lc_.set_source_radius(float(source_radius))
            except Exception:
                pass
        if inner is not None:
            try:
                lc_.set_inner_cone_angle(float(inner)); lc_.set_outer_cone_angle(float(outer))
            except Exception:
                pass
        if volumetric is not None:
            try:
                lc_.set_volumetric_scattering_intensity(float(volumetric))
            except Exception:
                pass
        lc_.set_editor_property("cast_shadows", bool(cast_shadows))
    return scene.finish_actor(a, label, folder)

# ------------------------------------------------------------------ levels
def ensure_dirs():
    for d in C.DIRS:
        p = C.ROOT + "/" + d
        if not EAL.does_directory_exist(p):
            EAL.make_directory(p)

def open_or_create_level(path):
    ls = level_sub()
    if EAL.does_asset_exist(path):
        ok = ls.load_level(path)
    else:
        ok = ls.new_level(path, False)
    log("level %s -> %s" % (path, ok))
    return ok

def save_level():
    try:
        level_sub().save_current_level()
    except Exception as e:
        warn("save_current_level failed: %s" % e)
    try:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    except Exception as e:
        warn("save_dirty_packages failed: %s" % e)
