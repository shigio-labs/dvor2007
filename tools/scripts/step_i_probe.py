import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary
res = {}
def T(t): return [round(t.translation.x,2), round(t.translation.y,2), round(t.translation.z,2)]
an = {}
for p in ["/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd", "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle", "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd"]:
    a = EAL.load_asset(p); d = {"loaded": a is not None}
    if a:
        L = a.get_play_length(); d["len"] = L
        try: d["root_motion"] = a.get_editor_property("enable_root_motion")
        except Exception as e: d["root_motion"] = str(e)
        for b in ["root", "pelvis"]:
            try: d[b] = [T(unreal.AnimationLibrary.get_bone_pose_for_time(a, b, t, False)) for t in (0.0, L*0.5, L)]
            except Exception as e: d[b] = str(e)
        try: d["skel"] = a.get_editor_property("skeleton").get_path_name()
        except Exception as e: d["skel"] = str(e)
    an[p.split("/")[-1]] = d
res["anims"] = an
bs = EAL.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run")
if bs:
    try: res["bs"] = [[s.get_editor_property("animation").get_name() if s.get_editor_property("animation") else None, str(s.get_editor_property("sample_value"))] for s in bs.get_editor_property("sample_data")]
    except Exception as e: res["bs"] = str(e)
mp = {}
for p in ["MI_Manny_01_New", "MI_Manny_02_New", "MI_Quinn_01", "MI_Quinn_02", "M_Mannequin"]:
    m = EAL.load_asset("/Game/Characters/Mannequins/Materials/" + p)
    if not m: mp[p] = None; continue
    MEL = unreal.MaterialEditingLibrary
    try:
        if isinstance(m, unreal.MaterialInstance):
            mp[p] = {"vec": {str(n): str(MEL.get_material_instance_vector_parameter_value(m, n)) for n in MEL.get_vector_parameter_names(m)}, "sc": [str(n) for n in MEL.get_scalar_parameter_names(m)]}
        else:
            mp[p] = {"vec": [str(n) for n in MEL.get_vector_parameter_names(m)], "sc": [str(n) for n in MEL.get_scalar_parameter_names(m)]}
    except Exception as e: mp[p] = str(e)
res["mats"] = mp
for p in ["SKM_Manny_Simple", "SKM_Quinn_Simple"]:
    m = EAL.load_asset("/Game/Characters/Mannequins/Meshes/" + p)
    res[p] = {"skel": m.get_editor_property("skeleton").get_path_name(), "mats": [x.material_interface.get_path_name() if x.material_interface else None for x in m.materials], "bounds": str(m.get_bounds().box_extent)} if m else None
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
acts = EAS.get_all_level_actors()
c5 = {}
for a in acts:
    lab = a.get_actor_label()
    if lab.startswith("Car_Parked_05"):
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            c5[lab + ":" + (c.static_mesh.get_name() if c.static_mesh else "-")] = [c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
res["car05_mats"] = c5
peds = {}
for a in acts:
    lab = a.get_actor_label()
    if lab.startswith(("Walker", "Babushka")):
        peds[lab] = [str(a.get_actor_location()), a.get_folder_path().__str__(), a.get_class().get_name()]
res["dummies"] = peds
def sweep(pts, half, z, closed, tag):
    out = []
    n = len(pts)
    segs = n if closed else n - 1
    for i in range(segs):
        a = pts[i]; b = pts[(i + 1) % n]
        yaw = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        hits = unreal.SystemLibrary.box_trace_multi(world, unreal.Vector(a[0], a[1], z), unreal.Vector(b[0], b[1], z), unreal.Vector(*half), unreal.Rotator(0, 0, yaw) if False else unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True) or []
        hs = []
        for h in hits:
            t = h.to_tuple()
            act = None
            for v in t:
                if isinstance(v, unreal.Actor): act = v; break
            loc = None
            hs.append((act.get_actor_label() if act else "?", [round(x) for x in [t[4].x, t[4].y]] if hasattr(t[4], "x") else None))
        out.append({"seg": [a, b], "hits": hs[:12], "n": len(hs)})
    res.setdefault("sweeps", {})[tag] = out
CAR = (215, 100, 45); PED = (40, 40, 30)
sweep([(-2600,-3600),(6500,-3600),(6500,4000),(-2600,4000)], CAR, 90, True, "carA")
sweep([(-2600,-3500),(6200,-3500),(6200,3800),(-2600,3800)], CAR, 90, True, "carB")
sweep([(-1500,-3300),(3800,-3300)], PED, 70, False, "p1")
sweep([(2500,-2500),(2500,2500),(4500,2500),(4500,-2500)], PED, 70, True, "p2")
sweep([(5800,-3000),(5800,3500)], PED, 70, False, "p3")
sweep([(-2000,3300),(4000,3300)], PED, 70, False, "p4")
sweep([(-800,-3300),(-800,-1500)], PED, 70, False, "p5")
json.dump(res, open(os.path.join(OUT, "probe.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()

