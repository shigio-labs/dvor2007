import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
res = {"cands": []}
def sweep(pts):
    hits = []
    for i in range(len(pts) - 1):
        a = pts[i]; b = pts[i + 1]
        yaw = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        hs = unreal.SystemLibrary.box_trace_multi(world, unreal.Vector(a[0], a[1], 70), unreal.Vector(b[0], b[1], 70), unreal.Vector(40, 40, 30), unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True) or []
        for h in hs:
            t = h.to_tuple(); act = next((v for v in t if isinstance(v, unreal.Actor)), None)
            lab = act.get_actor_label() if act else "?"
            if not lab.startswith(("Traffic_Car", "Ped_")): hits.append([i, lab, round(t[4].x), round(t[4].y)])
    return hits
cands = [[(x, -3000), (x, 3300)] for x in (5300, 5450, 5750, 5900)]
cands += [[(5600, -3000), (5600, -1400), (5850, -1100), (5850, -400), (5600, -100), (5600, 3300)], [(5600, -3000), (5600, -1400), (5300, -1100), (5300, -400), (5600, -100), (5600, 3300)]]
chosen = None
for c in cands:
    h = sweep(c); res["cands"].append([c, h])
    if not h and chosen is None: chosen = c
res["chosen"] = chosen
if chosen:
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == "Ped_3":
            a.modify(); a.set_editor_property("patrol_points", [unreal.Vector(x, y, 0) for x, y in chosen]); a.set_actor_location(unreal.Vector(chosen[0][0], chosen[0][1], 92), False, False)
    res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "ped3.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()
