import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
res = {"log": [], "before": {}, "after": {}, "checks": {}}
def log(s): res["log"].append(s); unreal.log("DVOR_M " + s)
acts = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
def top_cars():
    out = {}
    for lab, a in {x.get_actor_label(): x for x in EAS.get_all_level_actors()}.items():
        if lab.startswith(("Car_", "Traffic_Car")) and a.get_attach_parent_actor() is None and not any(s in lab for s in ("_Cabin", "_Glass", "_Wheel", "_Bumper", "_Lamp", "_Plate")):
            l = a.get_actor_location(); out[lab] = [round(l.x), round(l.y), round(l.z), round(a.get_actor_rotation().yaw)]
    return out
res["before"] = top_cars()
loop = [(p.x, p.y) for p in acts["Traffic_Car_A"].get_editor_property("path_points")]
peds = {l: [(p.x, p.y) for p in a.get_editor_property("patrol_points")] for l, a in acts.items() if l.startswith("Ped_")}
ROUTE = [(560,-4150),(1200,-3000),(1200,0),(1200,3600),(4200,4000),(6400,3000),(6400,-2000),(3000,-3200),(560,-4150)]
DOORS_A = [-2650, 520, 3350, 6350]; DOORS_C = [-250, 1259, 3250]
def family(a): return [a] + list(a.get_attached_actors())
def aabb(a):
    mn = [1e9]*3; mx = [-1e9]*3
    for x in family(a):
        o, e = x.get_actor_bounds(False)
        for i, (c, h) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            mn[i] = min(mn[i], c - h); mx[i] = max(mx[i], c + h)
    return mn, mx
def poly_dist(mn, mx, pts, closed):
    best = 1e9; n = len(pts)
    for i in range(n if closed else n - 1):
        a = pts[i]; b = pts[(i + 1) % n]; L = math.hypot(b[0]-a[0], b[1]-a[1]); k = max(1, int(L / 25))
        for j in range(k + 1):
            px = a[0] + (b[0]-a[0]) * j / k; py = a[1] + (b[1]-a[1]) * j / k
            dx = max(mn[0] - px, 0, px - mx[0]); dy = max(mn[1] - py, 0, py - mx[1])
            best = min(best, math.hypot(dx, dy))
    return best
def ground(x, y, ignore):
    hs = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, 300), unreal.Vector(x, y, -300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignore, unreal.DrawDebugTrace.NONE, True) or []
    for h in hs:
        t = h.to_tuple(); return t[4].z if hasattr(t[4], "z") else 0.0
    return None
def overlap(a):
    mn, mx = aabb(a); c = [(mn[0]+mx[0])/2, (mn[1]+mx[1])/2]
    half = unreal.Vector((mx[0]-mn[0])/2 + 15, (mx[1]-mn[1])/2 + 15, 55)
    ign = family(a)
    hs = unreal.SystemLibrary.box_trace_multi(world, unreal.Vector(c[0], c[1], 85), unreal.Vector(c[0] + 1, c[1], 85), half, unreal.Rotator(0, 0, 0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ign, unreal.DrawDebugTrace.NONE, True) or []
    out = []
    for h in hs:
        t = h.to_tuple(); act = next((v for v in t if isinstance(v, unreal.Actor)), None)
        lab = act.get_actor_label() if act else "?"
        if not lab.startswith(("Traffic_Car", "Ped_", "Ground", "Puddle", "Lawn", "Rain")): out.append(lab)
    return out
def check(lab, a):
    mn, mx = aabb(a)
    r = {"aabb": [[round(v) for v in mn], [round(v) for v in mx]]}
    r["lane_gap"] = round(poly_dist(mn, mx, loop, True) - 87)
    r["ped_gap"] = round(min(poly_dist(mn, mx, p, False) for p in peds.values()) - 34)
    r["route_gap"] = round(poly_dist(mn, mx, ROUTE, False) - 34)
    doors = DOORS_A if mx[1] < -3000 else (DOORS_C if mn[1] > 4000 else [])
    r["door_gap"] = round(min([max(mn[0] - d, d - mx[0]) for d in doors] or [9999]))
    r["overlap"] = overlap(a)
    g = ground((mn[0]+mx[0])/2, (mn[1]+mx[1])/2, family(a) + [x for l, x in acts.items() if l.startswith(("Traffic_Car", "Ped_"))])
    r["ground_z"] = g; r["bottom_minus_ground"] = None if g is None else round(mn[2] - g, 1)
    r["ok"] = r["lane_gap"] >= 60 and r["ped_gap"] >= 50 and r["route_gap"] >= 60 and r["door_gap"] >= 250 and not r["overlap"]
    res["checks"][lab] = r
    log("%s %s" % (lab, r))
    return r["ok"]
def place(a, x, y, yaw):
    a.modify()
    for c in a.get_attached_actors(): c.modify()
    a.set_actor_location_and_rotation(unreal.Vector(x, y, 0), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, False)
LES.set_current_level_by_name("L_Courtyard")
car07 = EAL.load_asset("/Game/Dvor2007/ThirdParty/car_vaz2107/Car")
volga = EAL.load_asset("/Game/Dvor2007/ThirdParty/car_volga24/gaz24_low"); volw = EAL.load_asset("/Game/Dvor2007/ThirdParty/car_volga24/wheel_01")
ref = acts["Car_Parked_00"]; refc = ref.get_component_by_class(unreal.StaticMeshComponent)
folder = ref.get_folder_path()
def mk(lab, mesh, x, y, yaw, wheels=None):
    a = EAS.spawn_actor_from_object(mesh, unreal.Vector(x, y, 0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(lab); a.set_folder_path(folder)
    c = a.get_component_by_class(unreal.StaticMeshComponent); c.set_collision_profile_name(refc.get_collision_profile_name()); c.set_mobility(unreal.ComponentMobility.STATIC)
    if wheels:
        w = EAS.spawn_actor_from_object(wheels, unreal.Vector(x, y, 0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        w.set_actor_label(lab + "_part01"); w.set_folder_path(folder)
        wc = w.get_component_by_class(unreal.StaticMeshComponent); wc.set_collision_profile_name(refc.get_collision_profile_name()); wc.set_mobility(unreal.ComponentMobility.STATIC)
        w.attach_to_actor(a, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return a
placed = []
for lab, mesh, wh, yaw in (("Car_Parked_08", car07, None, 90), ("Car_Parked_09", volga, volw, -90)):
    a = mk(lab, mesh, 0, 0, yaw, wh)
    found = None
    for y in (4400, 4300, 4200):
        for x in range(-1200, 5300, 100):
            if any(abs(x - px) < 1500 and abs(y - py) < 600 for px, py in placed): continue
            place(a, x, y, yaw)
            mn, mx = aabb(a)
            if poly_dist(mn, mx, loop, True) - 87 < 150: continue
            if check(lab, a): found = (x, y); break
        if found: break
    if found: placed.append(found); log("PLACED %s at %s" % (lab, found))
    else:
        log("NO SPOT " + lab)
        for x_ in family(a): EAS.destroy_actor(x_)
res["checks"] = {k: v for k, v in res["checks"].items() if v.get("ok")}
res["after"] = top_cars()
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("saved %s" % res["saved"])
json.dump(res, open(os.path.join(OUT, "cars_north.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()
