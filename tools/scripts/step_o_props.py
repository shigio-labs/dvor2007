import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
res = {"mi": {}, "users": []}
for n in ["MI_Col_CigPack", "MI_Col_CigPaper", "MI_Glass_BottleNeck", "MI_Sign_Groc_Beer", "MI_Col_CarGlass", "MI_Col_Chrome", "MI_Col_TailLamp"]:
    m = EAL.load_asset("/Game/Dvor2007/Materials/Instances/" + n)
    if not m: res["mi"][n] = None; continue
    p = m.get_editor_property("parent")
    res["mi"][n] = {"parent": p.get_path_name() if p else None, "vec": {str(x): str(MEL.get_material_instance_vector_parameter_value(m, x)) for x in MEL.get_vector_parameter_names(m)}, "sc": {str(x): MEL.get_material_instance_scalar_parameter_value(m, x) for x in MEL.get_scalar_parameter_names(m)}, "blend": str(m.get_blend_mode()) if hasattr(m, "get_blend_mode") else None}
wanted = set(res["mi"].keys())
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mats = [c.get_material(i).get_name() if c.get_material(i) else "" for i in range(c.get_num_materials())]
        if any(m in wanted and m not in ("MI_Col_CarGlass", "MI_Col_Chrome", "MI_Col_TailLamp") for m in mats):
            l = c.get_world_location(); s = c.get_world_scale()
            res["users"].append([a.get_actor_label(), c.static_mesh.get_name() if c.static_mesh else None, mats, [round(l.x), round(l.y), round(l.z)], [round(s.x, 4), round(s.y, 4), round(s.z, 4)], str(c.get_world_rotation())])
anim = EAL.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")
try: res["tracks"] = [str(x) for x in unreal.AnimationLibrary.get_animation_track_names(anim)]
except Exception as e: res["tracks"] = str(e)
for p in ["/Game/Dvor2007/Materials", "/Game/Dvor2007/Materials/Master"]:
    res.setdefault("masters", []).extend([x for x in EAL.list_assets(p, recursive=False)])
json.dump(res, open(os.path.join(OUT, "props.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()
