# Model audit, part 3 (read-only): every visible mesh piece of the levels with its label, place and size - to see which
# things are assembled from engine cubes, cylinders and planes.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\mdl_inventory3.py -Mark MDL3_
#   -> D:\dvor2007_work\auto\mdl_inventory_actors.json : [[level, label, class, mesh, [x,y,z], [sx,sy,sz], material], ...]
import json
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in EAS.get_all_level_actors():
    try:
        lv = a.get_outer().get_outer().get_name()
    except Exception:
        lv = '?'
    try:
        if a.get_editor_property('hidden'):
            continue
    except Exception:
        pass
    label = a.get_actor_label()
    cls = a.get_class().get_name()
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        try:
            if not c.get_editor_property('visible'):
                continue
            m = c.get_editor_property('static_mesh')
        except Exception:
            continue
        if m is None:
            continue
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        inst = 1
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            try:
                inst = max(1, c.get_instance_count())
            except Exception:
                inst = 1
        mat = ''
        try:
            mi = c.get_material(0)
            mat = mi.get_name() if mi else ''
        except Exception:
            pass
        rows.append([lv, label, cls, m.get_path_name().split('.')[0], [round(o.x), round(o.y), round(o.z)], [round(e.x * 2), round(e.y * 2), round(e.z * 2)], mat, inst])
json.dump(rows, open(r'D:\dvor2007_work\auto\mdl_inventory_actors.json', 'w', encoding='utf-8'), ensure_ascii=False)
unreal.log('MDL3_ pieces %d' % len(rows))
