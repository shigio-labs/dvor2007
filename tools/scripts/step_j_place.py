import unreal, json, os, math
OUT = os.environ["DVOR_OUT"]
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
res = {"log": []}
def log(s): res["log"].append(s); unreal.log("DVOR_J " + s)
def sweep(pts, half, z, closed):
    hits = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a = pts[i]; b = pts[(i + 1) % n]
        yaw = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        hs = unreal.SystemLibrary.box_trace_multi(world, unreal.Vector(a[0], a[1], z), unreal.Vector(b[0], b[1], z), unreal.Vector(*half), unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True) or []
        for h in hs:
            t = h.to_tuple(); act = next((v for v in t if isinstance(v, unreal.Actor)), None)
            lab = act.get_actor_label() if act else "?"
            if lab.startswith(("Traffic_Car", "Ped_")): continue
            hits.append([i, lab, [round(t[4].x), round(t[4].y)]])
    return hits
def chamfer(x0, y0, x1, y1, c):
    return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]
# 0. remove previous own actors (idempotent)
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith(("Traffic_Car_", "Ped_")):
        log("destroy old " + a.get_actor_label()); EAS.destroy_actor(a)
# 1. choose loop
loop = None
for wx in (-2200, -2000, -1800, -1600):
    for c in (500, 700):
        pts = chamfer(wx, -3500, 6200, 3800, c)
        hi = sweep(pts, (215, 100, 45), 90, True)
        lo = sweep(pts, (215, 100, 14), 30, True)
        log("loop wx=%d c=%d high=%s low=%s" % (wx, c, hi, lo))
        if not hi and loop is None: loop = pts; res["loop"] = {"wx": wx, "c": c, "pts": pts, "low_hits": lo}
    if loop: break
if loop is None:
    log("ERROR no clear loop"); json.dump(res, open(os.path.join(OUT, "place.json"), "w"), indent=1); unreal.SystemLibrary.quit_editor()
LES.set_current_level_by_name("L_Courtyard")
def length(pts):
    return sum(math.hypot(pts[(i+1)%len(pts)][0]-pts[i][0], pts[(i+1)%len(pts)][1]-pts[i][1]) for i in range(len(pts)))
L = length(loop); res["loop_len"] = L
def point_at(pts, s):
    s %= L; acc = 0
    for i in range(len(pts)):
        a = pts[i]; b = pts[(i+1)%len(pts)]; d = math.hypot(b[0]-a[0], b[1]-a[1])
        if acc + d >= s: u = (s-acc)/d; return (a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u)
        acc += d
    return pts[0]
def setp(obj, names, v):
    for n in names:
        try: obj.set_editor_property(n, v); return n
        except Exception: pass
    log("WARN could not set %s" % names)
cars = []
for i, (lab, s0) in enumerate([("Traffic_Car_A", 0.0), ("Traffic_Car_B", L * 0.5)]):
    p = point_at(loop, s0)
    a = EAS.spawn_actor_from_class(unreal.DvorTrafficCar, unreal.Vector(p[0], p[1], 0), unreal.Rotator(0, 0, 0))
    a.set_actor_label(lab); a.set_folder_path("Dvor2007/Courtyard/Traffic")
    setp(a, ["path_points"], [unreal.Vector(x, y, 0) for x, y in loop])
    setp(a, ["start_s"], s0)
    setp(a, ["start_delay"], 1.0 + i * 0.5)
    cars.append(lab); log("spawned %s at %s level=%s" % (lab, p, a.get_level().get_outer().get_name()))
res["cars"] = cars
quinn = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")
manny = EAL.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
PEDS = [
    ("Ped_1", [(-1500,-3150),(3800,-3150)], False, manny, (0.05,0.05,0.055), (0.02,0.02,0.02), 150, 1),
    ("Ped_2", [(2500,-2500),(4500,-2500),(4500,2500),(2700,2500)], False, quinn, (0.09,0.06,0.04), (0.03,0.025,0.02), 135, 2),
    ("Ped_3", [(5600,-3000),(5600,3300)], False, manny, (0.03,0.035,0.06), (0.02,0.02,0.025), 155, 3),
    ("Ped_4", [(-1800,3300),(4000,3300)], False, quinn, (0.07,0.07,0.07), (0.03,0.03,0.03), 140, 4),
    ("Ped_5", [(-800,-3150),(-800,-1500)], False, manny, (0.06,0.05,0.04), (0.025,0.02,0.02), 110, 5),
]
res["peds"] = {}
for lab, pts, lp, mesh, t1, t2, spd, seed in PEDS:
    hits = sweep(pts, (40, 40, 30), 70, lp)
    a = EAS.spawn_actor_from_class(unreal.DvorPedestrian, unreal.Vector(pts[0][0], pts[0][1], 92), unreal.Rotator(0, 0, 0))
    a.set_actor_label(lab); a.set_folder_path("Dvor2007/Courtyard/People")
    setp(a, ["patrol_points"], [unreal.Vector(x, y, 0) for x, y in pts])
    setp(a, ["loop", "b_loop"], lp)
    setp(a, ["walk_speed"], float(spd)); setp(a, ["seed"], seed)
    setp(a, ["body_mesh"], mesh)
    setp(a, ["tint"], unreal.LinearColor(*t1, 1)); setp(a, ["tint2"], unreal.LinearColor(*t2, 1))
    sk = a.get_component_by_class(unreal.SkeletalMeshComponent)
    try: sk.set_skeletal_mesh_asset(mesh)
    except Exception as e: log("WARN mesh set %s" % e)
    res["peds"][lab] = {"pts": pts, "sweep_hits": hits}
    log("spawned %s hits=%s" % (lab, hits))
# 2. hide static primitive walker dummies (reversible: tag + hidden)
hidden = []
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.startswith("Walker_"):
        a.modify(); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
        if "DVOR_HIDDEN_DUMMY" not in [str(t) for t in a.tags]: a.tags = list(a.tags) + [unreal.Name("DVOR_HIDDEN_DUMMY")]
        hidden.append(lab)
res["hidden_dummies"] = len(hidden); log("hidden walker parts %d" % len(hidden))
# 3. Car_Parked_05 (VAZ-2104 mesh is ~0.68 scale) -> scale 1.45 like the traffic cars
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "Car_Parked_05":
        before = str(a.get_actor_scale3d())
        a.modify()
        for ch in a.get_attached_actors(): ch.modify()
        a.set_actor_scale3d(unreal.Vector(1.45, 1.45, 1.45))
        res["car05"] = {"before": before, "after": str(a.get_actor_scale3d()), "child_scales": [str(ch.get_actor_scale3d()) for ch in a.get_attached_actors()][:3]}
        log("car05 scaled %s" % res["car05"])
ok = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
res["saved"] = ok; log("saved %s" % ok)
json.dump(res, open(os.path.join(OUT, "place.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()

