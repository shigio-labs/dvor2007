# Stage 8 shared helpers (Grok Bot 2026-11-08)
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
AR = unreal.AssetRegistryHelpers.get_asset_registry()
_IDX = {}
def index(*roots):
    for r in roots:
        for a in AR.get_assets_by_path(r, True):
            n = str(a.asset_name); _IDX.setdefault(n, str(a.package_name))
            if n.startswith("SM_"): _IDX.setdefault(n[3:], str(a.package_name))
def bounds(a):
    o, e = a.get_actor_bounds(False)
    return [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)]
def clear(tag):
    t = unreal.Name(tag); n = 0
    for a in EAS.get_all_level_actors():
        if t in a.tags: EAS.destroy_actor(a); n += 1
    return n
def spawn(res, tag, name, mesh, loc, yaw=0.0, scale=1.0, pitch=0.0, roll=0.0, col=False, folder="Stage8", cast_shadow=True):
    if mesh.startswith("BP_"):
        cls = unreal.load_class(None, "%s.%s_C" % (_IDX[mesh], mesh))
        a = EAS.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    else:
        m = unreal.load_asset(_IDX[mesh])
        a = EAS.spawn_actor_from_object(m, unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    if a is None:
        res["log"].append("FAIL " + name); return None
    a.set_actor_scale3d(unreal.Vector(*scale) if isinstance(scale, tuple) else unreal.Vector(scale, scale, scale))
    a.set_actor_label(name); a.set_folder_path(folder); a.tags = [unreal.Name(tag), unreal.Name("DVOR_GEN")]
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if not col: c.set_collision_profile_name("NoCollision")
        if not cast_shadow: c.set_cast_shadow(False)
    res["spawned"].append([name, mesh, bounds(a)])
    return a
def find(label, level=None):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label and (level is None or a.get_level().get_outer().get_name() == level): return a
    return None
def save():
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

