import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
X0, X1, Y0, Y1, Z0, Z1 = [float(v) for v in os.environ.get("DVOR_BOX", "380,1170,-5140,-4480,670,960").split(",")]
L = []
for a in EAS.get_all_level_actors():
    o, e = a.get_actor_bounds(False)
    if not (X0 <= o.x <= X1 and Y0 <= o.y <= Y1 and Z0 <= o.z <= Z1): continue
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    mesh = c.static_mesh.get_name() if c and c.static_mesh else a.get_class().get_name()
    if os.environ.get("DVOR_SKIPCUBE") and mesh in ("Cube", "Plane", "Cylinder") and max(e.x, e.y, e.z) < 40: continue
    L.append([a.get_actor_label(), a.get_level().get_outer().get_name(), mesh, [round(o.x - e.x), round(o.x + e.x), round(o.y - e.y), round(o.y + e.y), round(o.z - e.z), round(o.z + e.z)], c.get_collision_profile_name() if c else ""])
json.dump(L, open(os.path.join(OUT, "area.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
