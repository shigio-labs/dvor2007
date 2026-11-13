# Stage 7 checks: kitchen reachability (capsule sweeps), furniture AABB intersections, placement bounds.
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
w = unreal.EditorLevelLibrary.get_editor_world()
r = {"sweeps": [], "overlaps": [], "out_of_room": []}
IGN = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() in ("DvorExposureZone", "PostProcessVolume", "TriggerBox", "TriggerVolume")]  # query-only volumes are not walls
OT = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2]   # WorldStatic, WorldDynamic
path = [(600, -4973), (775, -4973), (860, -4973), (1078, -4975), (1078, -4875), (1010, -4760), (920, -4740), (1050, -4740)]  # stage8: kitchen interior changed (FK run x>=1108, taburets)
path2 = [(560, -4790), (702, -4860), (702, -4985), (560, -4990), (560, -5045)]  # straight through the 85 cm room door, around the hall bench
for (x0, y0), (x1, y1) in zip(path, path[1:]):
    h = unreal.SystemLibrary.capsule_trace_single_for_objects(w, unreal.Vector(x0, y0, 772), unreal.Vector(x1, y1, 772), 34.0, 88.0, OT, False, IGN, unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    r["sweeps"].append([(x0, y0), (x1, y1), "BLOCKED by %s at %.0f%%" % (t[9].get_actor_label() if t[9] else "?", t[3] * 100) if t and t[0] else "clear"])
for (x0, y0), (x1, y1) in zip(path2, path2[1:]):
    h = unreal.SystemLibrary.capsule_trace_single_for_objects(w, unreal.Vector(x0, y0, 772), unreal.Vector(x1, y1, 772), 34.0, 88.0, OT, False, IGN, unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    r["sweeps"].append([(x0, y0), (x1, y1), "BLOCKED by %s at %.0f%%" % (t[9].get_actor_label() if t[9] else "?", t[3] * 100) if t and t[0] else "clear"])
def bb(a):
    o, e = a.get_actor_bounds(False, True); return [o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z]
groups = {}
for a in EAS.get_all_level_actors():
    l = a.get_actor_label(); lv = a.get_level().get_outer().get_name()
    if lv != "L_Flat" or a.get_attach_parent_actor() is not None: continue
    key = None
    for pre in ("K_Buffet_CCBY", "K8_FK01", "K8_FK02", "K8_FK03", "K8_Stove01", "K8_Refrigerator01", "K8_Table01", "K8_Taburet_A", "K8_Taburet_B", "K8_Radiator01", "F8_RoomRadiator", "F8_Room_Heater", "F8_Room_Plant_A", "F8_Hall_Vacuum", "F8_Hall_IroningBoard", "K_Chair_A", "K_Kettle", "PH_",
                "CRT_Monitor", "Desk_Top", "DeskLamp", "Chair_Desk", "Bookshelf", "Bed_Frame", "Dresser", "Nightstand", "Books_Stack", "INT_Cigarettes", "INT_Money", "PencilCup"):
        if l.startswith(pre): key = pre
    if key is None: continue
    b = bb(a); g = groups.setdefault(key, b[:])
    groups[key] = [min(g[0], b[0]), max(g[1], b[1]), min(g[2], b[2]), max(g[3], b[3]), min(g[4], b[4]), max(g[5], b[5])]
ALLOW = {("CRT_Monitor", "Desk_Top"), ("Desk_Top", "DeskLamp"), ("Books_Stack", "Desk_Top"), ("Desk_Top", "INT_Cigarettes"), ("Desk_Top", "INT_Money"), ("Desk_Top", "PencilCup"), ("K8_Table01", "K_Kettle"), ("K8_Stove01", "K8_FK02"), ("K8_Stove01", "K8_FK03"), ("Desk_Top", "F8_RoomRadiator")}
ks = sorted(groups)
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        a, b = groups[ks[i]], groups[ks[j]]
        ov = [min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2]), min(a[5], b[5]) - max(a[4], b[4])]
        if min(ov) > 1.5 and (ks[i], ks[j]) not in ALLOW: r["overlaps"].append([ks[i], ks[j], [round(v, 1) for v in ov]])
for k, b in groups.items():
    room = (805, 1165, -4906, -4498) if k.startswith(("K_", "K8_", "PH_")) else ((399, 801, -5117, -4919) if k.startswith("F8_Hall") else (409, 791, -4921, -4499))
    if b[0] < room[0] - 0.5 or b[1] > room[1] + 0.5 or b[2] < room[2] - 0.5 or b[3] > room[3] + 0.5 or b[4] < 678: r["out_of_room"].append([k, [round(v) for v in b]])
r["groups"] = {k: [round(v) for v in b] for k, b in groups.items()}
# every stage-8 actor inside its room box (incl. wall items: 1 cm tolerance)
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if not l.startswith(("K8_", "F8_")): continue
    b = bb(a)
    room = (805, 1165, -4906, -4498) if (l.startswith("K8_") or l.startswith("F8_KSill")) else ((399, 801, -5117, -4919) if l.startswith("F8_Hall") else (409, 791, -4921, -4495))
    if b[0] < room[0] - 1 or b[1] > room[1] + 1 or b[2] < room[2] - 1 or b[3] > room[3] + 1 or b[4] < 678 or b[5] > 952: r["out_of_room"].append([l, [round(v) for v in b]])
r["ph_left"] = sorted(a.get_actor_label() for a in EAS.get_all_level_actors() if a.get_actor_label().startswith("PH_") and a.get_level().get_outer().get_name() == "L_Flat")
json.dump(r, open(os.path.join(OUT, "chk.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()




