# Stage 9 probe: dump every actor (all sublevels) for offline analysis.
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
rows = []
for a in EAS.get_all_level_actors():
    try:
        o, e = a.get_actor_bounds(False, True)
        l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
        meshes = []
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.static_mesh
            meshes.append([str(c.get_name()), str(m.get_path_name()) if m else None, bool(c.is_visible()), str(c.get_collision_profile_name())])
        lights = [[str(c.get_name()), c.get_class().get_name(), float(c.intensity), bool(c.is_visible())] for c in a.get_components_by_class(unreal.LightComponent)]
        par = a.get_attach_parent_actor()
        rows.append(dict(label=str(a.get_actor_label()), name=str(a.get_name()), cls=a.get_class().get_name(), lvl=str(a.get_level().get_outer().get_name()),
            loc=[round(l.x,1), round(l.y,1), round(l.z,1)], rot=[round(r.pitch,1), round(r.yaw,1), round(r.roll,1)], scl=[round(s.x,3), round(s.y,3), round(s.z,3)],
            b=[round(o.x-e.x), round(o.x+e.x), round(o.y-e.y), round(o.y+e.y), round(o.z-e.z), round(o.z+e.z)], hid=bool(a.is_hidden_ed()) or bool(a.get_editor_property("hidden")),
            tags=[str(t) for t in a.tags], folder=str(a.get_folder_path()), meshes=meshes, lights=lights, parent=str(par.get_actor_label()) if par else None))
    except Exception as ex:
        rows.append(dict(label=str(a.get_actor_label()), err=str(ex)))
json.dump(rows, open(os.path.join(OUT, "actors.json"), "w"), indent=0, default=str)
unreal.log("DVOR_PROBE actors=%d" % len(rows))
unreal.SystemLibrary.quit_editor()