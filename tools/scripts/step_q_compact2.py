# Stage 6: compact courtyard v2 (Grok Bot, 2026-11-08). Keeps Block_A + flat + opening untouched.
# Regenerates Block_B/C shorter and closer, pulls Far blocks in, removes traffic, replaces yard decor
# with selected SovietWorldMegaPack assets (/Game/PostSovietWorld, textures downsized on D before migration).
import unreal, json, os, math, random, sys
OUT = os.environ.get("DVOR_OUT", "D:/dvor2007_work/auto")
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
ok_lvl = LES.set_current_level_by_name("L_Courtyard")
from dvor import config as C, core as K, materials as M, props as PR, panel_blocks as PB
res = {"log": [], "deleted": {}, "spawned": {}, "warn": []}
def log(s): res["log"].append(s); unreal.log("DVOR_Q " + s)
def warn(s): res["warn"].append(s); unreal.log_warning("DVOR_Q " + s)
log("current level set %s" % ok_lvl)
MARK = "DVOR_COMPACT2_MARK"
def cy_acts():
    return [a for a in EAS.get_all_level_actors() if a.get_level() and a.get_level().get_outer().get_name() == "L_Courtyard"]
acts = cy_acts()
if any(a.get_actor_label() == MARK for a in acts):
    log("already applied"); json.dump(res, open(os.path.join(OUT, "q.json"), "w"), indent=1); unreal.SystemLibrary.quit_editor(); raise SystemExit
s = K.Scene("Courtyard", seed=2026)
r = random.Random(20261108)
def cnt(d, k, n=1): d[k] = d.get(k, 0) + n
def fold(a): return str(a.get_folder_path() or "")
# ---------------------------------------------------------------- 1. delete B/C, traffic, yard decor
B_OLD = ("Block_B_North", "Block_C_East")
YARD_FOLDERS = ("Benches", "Cars", "Decals", "Instanced", "LampPosts", "People", "Playground", "Puddles", "SmartObjects", "Trees", "Curbs", "Traffic")
peds = {}
for a in acts:
    f = fold(a); lab = a.get_actor_label()
    if "/Opening" in f: continue
    sub = f.split("Dvor2007/Courtyard/")[-1] if "Dvor2007/Courtyard/" in f else ""
    if sub.startswith("Buildings/"):
        if sub.split("/")[1] in B_OLD: EAS.destroy_actor(a); cnt(res["deleted"], "buildingBC")
        continue
    if lab.startswith(tuple(b + "_" for b in B_OLD)): EAS.destroy_actor(a); cnt(res["deleted"], "BC_extra"); continue
    if sub == "Traffic": EAS.destroy_actor(a); cnt(res["deleted"], "traffic"); continue
    if a.get_class().get_name() == "DvorPedestrian": peds[lab] = a; continue
    if sub in YARD_FOLDERS:
        if sub == "Curbs" and not lab.startswith("Curb_PG"): continue
        if sub == "Cars": continue                       # moved below
        if sub == "LampPosts" and lab.startswith("Block_A_West_"): continue
        o, e = a.get_actor_bounds(False)
        if o.x < -6000 and sub not in ("Playground", "SmartObjects"): continue    # street / shop side stays
        EAS.destroy_actor(a); cnt(res["deleted"], sub)
    elif sub == "Ground" and lab == "Playground_Ground":
        EAS.destroy_actor(a); cnt(res["deleted"], "Ground")
acts = cy_acts()
# ---------------------------------------------------------------- 2. regenerate B / C, pull Far blocks in
B_NEW = dict(name="Block_B_North", series="1-515/9", cx=5000.0, cy=-2000.0, length=4000.0, axis="Y", tex="T_Facade_Panel_B", floors=9, entrances=[-1100, 1000])
C_NEW = dict(name="Block_C_East", series="1-464", cx=1000.0, cy=600.0, length=9200.0, axis="X", tex="T_Facade_Panel_C", floors=9, entrances=[-3000, 1000])
mats = PB._mats()
for b in (B_NEW, C_NEW):
    n0 = s.count; PB.build_block(s, b, mats); log("built %s: %d actors" % (b["name"], s.count - n0))
def bounds_of(name):
    g = [a for a in cy_acts() if fold(a).endswith("Buildings/" + name)]
    mn = [1e9, 1e9]; mx = [-1e9, -1e9]
    for a in g:
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            o, e, _ = unreal.SystemLibrary.get_component_bounds(c)
            if e.x < 1 and e.y < 1: continue
            mn = [min(mn[0], o.x - e.x), min(mn[1], o.y - e.y)]; mx = [max(mx[0], o.x + e.x), max(mx[1], o.y + e.y)]
    return g, mn, mx
FAR = {"Block_Far_1": (9000.0, None), "Block_Far_2": (None, 4000.0), "Block_Far_3": (9000.0, 4200.0)}
res["far"] = {}
for name, (tx, ty) in FAR.items():
    g, mn, mx = bounds_of(name)
    dx = (tx - mn[0]) if tx is not None else 0.0; dy = (ty - mn[1]) if ty is not None else 0.0
    for a in g:
        if a.get_attach_parent_actor() is not None: continue
        l = a.get_actor_location(); a.modify(); a.set_actor_location(unreal.Vector(l.x + dx, l.y + dy, l.z), False, False)
    for a in [x for x in cy_acts() if x.get_actor_label().startswith(name + "_") and not fold(x).endswith("Buildings/" + name)]:
        l = a.get_actor_location(); a.modify(); a.set_actor_location(unreal.Vector(l.x + dx, l.y + dy, l.z), False, False)
    res["far"][name] = {"n": len(g), "d": [round(dx), round(dy)], "old_min": [round(v) for v in mn], "old_max": [round(v) for v in mx]}
log("far %s" % res["far"])
# ---------------------------------------------------------------- 3. ground: lawns, island, curbs
curb = M.surf_mi("curb_concrete", 1000, 30)
mud = lambda sx, sy: M.surf_mi("ground_mud", sx, sy)
def rect(lab, x0, x1, y0, y1, z0, z1, mat, folder="Ground"):
    return K.box(s, lab, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat, folder=folder)
rect("Lawn_BlockB", 3890, 4400, -4140, -510, 0, 6, mud(510, 3630))
rect("Lawn_BlockC", -3600, 4400, -510, 0, 0, 6, mud(8000, 510))
rect("Curb_BlockB", 3882, 3897, -4140, -510, 0, 14, curb, "Curbs")
rect("Curb_BlockC", -3600, 3897, -517, -503, 0, 14, curb, "Curbs")
IX0, IX1, IY0, IY1 = -2800.0, 3200.0, -3300.0, -1400.0
rect("Island_Ground", IX0, IX1, IY0, IY1, 0, 6, mud(IX1 - IX0, IY1 - IY0))
for lab, x0, x1, y0, y1 in [("Curb_Island_S1", IX0, 430, IY0 - 8, IY0 + 8), ("Curb_Island_S2", 720, IX1, IY0 - 8, IY0 + 8),
                            ("Curb_Island_N1", IX0, -1050, IY1 - 8, IY1 + 8), ("Curb_Island_N2", -800, IX1, IY1 - 8, IY1 + 8),
                            ("Curb_Island_W", IX0 - 8, IX0 + 8, IY0, IY1), ("Curb_Island_E", IX1 - 8, IX1 + 8, IY0, IY1)]:
    rect(lab, x0, x1, y0, y1, 0, 14, curb, "Curbs")
# ---------------------------------------------------------------- 4. pack assets
P = "/Game/PostSovietWorld/Meshes/"
def sm(path): 
    m = EAL.load_asset(P + path)
    if m is None: warn("missing mesh " + path)
    return m
inv = EAL.load_asset("/Game/Dvor2007/Materials/M_Dvor_Invisible")
if inv is None:
    MEL = unreal.MaterialEditingLibrary
    inv = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Dvor_Invisible", "/Game/Dvor2007/Materials", unreal.Material, unreal.MaterialFactoryNew())
    inv.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    c0 = MEL.create_material_expression(inv, unreal.MaterialExpressionConstant, -300, 0); c0.set_editor_property("r", 0.0)
    MEL.connect_material_property(c0, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(inv); EAL.save_loaded_asset(inv, False)
def place(lab, path, x, y, z=0.0, yaw=0.0, scale=1.0, folder="PackDecor", bare_slot=None, collision=True):
    m = sm(path)
    if m is None: return None
    a = K.spawn_mesh(s, lab, m, (x, y, z), K.R(yaw=yaw), (scale, scale, scale), None, folder, collision=collision)
    if a is not None and bare_slot is not None and inv is not None:
        a.static_mesh_component.set_material(bare_slot, inv)
    cnt(res["spawned"], folder); return a
def place_bp(lab, bp, x, y, z=0.0, yaw=0.0, folder="PackDecor"):
    cls = EAL.load_blueprint_class("/Game/PostSovietWorld/Blueprint/" + bp)
    if cls is None: warn("missing bp " + bp); return None
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    cnt(res["spawned"], folder); return s.finish_actor(a, lab, folder)
# playground (pack): metal ladder frame, basket, slide, sandbox, teeter
place_bp("PG_LadderFrame", "BP_Playgruond_01", 1250, -2300, 6, 0, "Playground")
place_bp("PG_Teeter", "BP_Playgruond_02", 2150, -2050, 52, 90, "Playground")
place("PG_Basket", "Furniture/SM_Playground_Basket", 2500, -1750, 6, 0, folder="Playground")
place("PG_Slide", "Furniture/SM_Playground_Slide", 2900, -2950, 6, 0, folder="Playground")
place("PG_Sandbox", "Furniture/SM_Sandbox", 450, -1800, 26, 0, folder="Playground")
place("Flowerbed_Island", "Furniture/SM_Flowerbed_01", -1500, -2350, 6)
# benches: pack park benches at entrances + bench sets on the island; 2 old benches with babushkas kept as characters
DOORS_A = [-2650, 520, 3350]; DOORS_B = [-3100, -1000]; DOORS_C = [-2000, 2000]
spots = [("Bench_A3", 3050, -4290, 0), ("Bench_A1", 900, -4290, 0), ("Bench_B0", 4150, -3450, 90), ("Bench_B1", 4150, -1350, 90), ("Bench_C0", -1650, -320, 0)]
for lab, x, y, yaw in spots:
    place(lab, "Park/SM_Bench_02", x, y, 6, yaw, folder="Benches")
    tx, ty = K.rotate2d(170, 0, yaw); place(lab + "_Trash", "Park/SM_Trashcan_01", x + tx, y + ty, 6, yaw, folder="Benches")
place_bp("BenchSet_Island0", "Environment/BP_Bench", -600, -3050, 6, 0, "Benches")
place_bp("BenchSet_Island1", "Environment/BP_Bench", -600, -1650, 6, 180, "Benches")
for i, (x, y, yaw) in enumerate([(-2250, -4250, 0), (2350, -330, 180)]):
    PR.bench(s, "Bench_%02d" % i, x, y, yaw)
    sp = EAS.spawn_actor_from_class(unreal.TargetPoint, K.V(x, y, 45), K.R(yaw=yaw))
    if sp is not None:
        sp.tags = [unreal.Name("SO_BENCH")]; s.finish_actor(sp, "SO_Bench_%02d" % i, "SmartObjects")
    fx, fy = K.rotate2d(-5, 0, yaw)
    for k, dy in enumerate((-45, 40)):
        ox, oy = K.rotate2d(0, dy, yaw)
        PR.person(s, "Babushka_%d_%d" % (i, k), x + fx + ox, y + fy + oy, yaw, "npc.babushka", sitting=True)
# low front-garden fences along the lawns (gaps at doors)
def fence_run(lab, ax, ay, bx, by):
    L = math.hypot(bx - ax, by - ay); yaw = math.degrees(math.atan2(by - ay, bx - ax)); n = max(1, int(L // 198))
    for k in range(n):
        t = k * 198.0 / L
        place("%s_%02d" % (lab, k), "Furniture/SM_Fence_02", ax + (bx - ax) * t, ay + (by - ay) * t, 6, yaw, folder="Fences")
    place(lab + "_PillarEnd", "Furniture/SM_Fence_02_Pillar", ax + (bx - ax) * (n * 198.0 / L), ay + (by - ay) * (n * 198.0 / L), 6, yaw, folder="Fences")
fence_run("FenceA0", -1300, -4160, 250, -4160); fence_run("FenceA1", 800, -4160, 3150, -4160)
fence_run("FenceC0", -3400, -495, -2250, -495); fence_run("FenceC1", -1750, -495, 1750, -495); fence_run("FenceC2", 2250, -495, 3800, -495)
fence_run("FenceB0", 3905, -3950, 3905, -3350); fence_run("FenceB1", 3905, -2850, 3905, -1250)
# bushes along facades (pack maple shrub, autumn leaves) and trees (maple with leaves, birch bare)
bushes = [(x, -4300) for x in (-4300, -1100, -300, 1250, 1900, 2600, 3800)] + [(4130, y) for y in (-3700, -2500, -1900, -650)] + \
         [(x, -300) for x in (-3300, -1300, -600, 300, 1000, 1500, 2700, 3300)]
for i, (x, y) in enumerate(bushes):
    place("Bush_%02d" % i, "Trees/SM_Maple_06", x + r.uniform(-60, 60), y + r.uniform(-30, 30), 0, r.uniform(0, 360), r.uniform(0.55, 0.75), folder="Trees",
          bare_slot=(1 if i % 3 == 0 else None))
trees = [(-2400, -2950, "M"), (-1300, -1750, "B"), (-400, -2400, "B"), (-2450, -1750, "M"), (3000, -1650, "B"), (-3450, -2600, "M"), (-3500, -1100, "B"), (1900, -3000, "M")]
for i, (x, y, k) in enumerate(trees):
    if k == "M": place("Tree_Maple_%02d" % i, "Trees/SM_Maple_04", x, y, 6, r.uniform(0, 360), r.uniform(0.8, 1.0), folder="Trees")
    else: place("Tree_Birch_%02d" % i, "Trees/SM_Birch_02", x, y, 6, r.uniform(0, 360), r.uniform(0.8, 1.0), folder="Trees", bare_slot=1)
# misc yard props
place("GasBallone_C", "Furniture/SM_Gaz_Ballone_02", -3350, -380, 6, 0)
place("Canistre_B", "Furniture/SM_Canistre", 3950, -2300, 6, 30)
# cold streetlights (pack pillar lamp + own spot, ~6000K) - few; warm 2200K lamps stay at the entrances
plm = sm("Embankment/SM_Pillar_Light_01")
bb = plm.get_bounding_box() if plm else None
hl = (0.0, (bb.max.y if abs(bb.max.y) >= abs(bb.min.y) else bb.min.y) * 0.92, bb.max.z - 25) if bb else (0, 160, 780)
for i, (x, y, dx, dy) in enumerate([(-2700, -3250, 0, -1), (1300, -3250, 0, -1), (3150, -2300, 1, 0), (1800, -1450, 0, 1), (-1600, -1450, 0, 1), (-3300, -2300, -1, 0)]):
    yaw = math.degrees(math.atan2(dy, dx)) - math.degrees(math.atan2(hl[1], hl[0]))
    a = place("StreetLight_%02d" % i, "Embankment/SM_Pillar_Light_01", x, y, 6, yaw, folder="LampPosts")
    hx, hy = K.rotate2d(hl[0], hl[1], yaw)
    L = K.light(s, "StreetLight_%02d_LGT" % i, unreal.SpotLight, (x + hx, y + hy, hl[2] - 15), K.R(pitch=-90), intensity=4500, temperature=6200,
                attenuation=2300, inner=40, outer=78, volumetric=1.0, folder="LampPosts")
    if L is not None: L.tags = list(L.tags) + [unreal.Name("STREETLIGHT_COLD")]
# ---------------------------------------------------------------- 5. parked cars: move existing Soviet car models + LuAZ from the pack
fam = {}
for a in cy_acts():
    if fold(a) != "Dvor2007/Courtyard/Cars": continue
    lab = a.get_actor_label()
    key = "_".join(lab.split("_")[:3])
    fam.setdefault(key, []).append(a)
res["car_families"] = {k: len(v) for k, v in fam.items()}
fam = {k: v for k, v in fam.items() if k.startswith("Car_Parked_") and sum(a.get_actor_bounds(False)[0].x for a in v) / len(v) > -6000}
res["car_families_yard"] = {k: len(v) for k, v in fam.items()}
prim = [k for k, v in fam.items() if any(x.get_actor_label().endswith("_Cabin") for x in v)]
slots = [(-2150, -3420, 0), (-1350, -3420, 180), (1700, -3420, 0), (2500, -3420, 0), (-1800, -1290, 180), (900, -1290, 0), (3290, -2600, 90), (3290, -1900, 270)]
keys = [k for k in sorted(fam) if k not in prim]
for k in prim:
    for a in fam[k]: EAS.destroy_actor(a)
    cnt(res["deleted"], "car_primitive")
res["cars"] = {}
for k, slot in zip(keys, slots):
    g = fam[k]; mn = [1e9] * 2; mx = [-1e9] * 2
    for a in g:
        o, e = a.get_actor_bounds(False); mn = [min(mn[0], o.x - e.x), min(mn[1], o.y - e.y)]; mx = [max(mx[0], o.x + e.x), max(mx[1], o.y + e.y)]
    cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2; along_x = (mx[0] - mn[0]) >= (mx[1] - mn[1])
    want_x = slot[2] in (0, 180)
    dyaw = (0.0 if along_x == want_x else 90.0) + (180.0 if slot[2] in (180, 270) else 0.0)
    for a in g:
        if a.get_attach_parent_actor() is not None: continue
        l = a.get_actor_location(); rx, ry = K.rotate2d(l.x - cx, l.y - cy, dyaw)
        rot = a.get_actor_rotation(); a.modify()
        a.set_actor_location_and_rotation(unreal.Vector(slot[0] + rx, slot[1] + ry, l.z), unreal.Rotator(rot.roll, rot.pitch, rot.yaw + dyaw), False, False)
    res["cars"][k] = [slot[0], slot[1], dyaw]
for k in keys[len(slots):]:
    for a in fam[k]: EAS.destroy_actor(a)
    cnt(res["deleted"], "car_extra")
place_bp("Car_LuAZ_01", "BP_Luaz", 2650, -1290, 0, 180, "Cars")
# ---------------------------------------------------------------- 6. puddles + leaf decals in the new yard
zones = [(-3500, 3800, -4130, -3310, 0.6, 0.35), (-3500, 3800, -1390, -520, 0.6, 0.3), (3210, 3880, -4130, -520, 0.6, 0.15), (IX0 + 50, IX1 - 50, IY0 + 50, IY1 - 50, 6.6, 0.2)]
i = 0
for (x0, x1, y0, y1, z, share) in zones:
    for _ in range(int(30 * share)):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if 900 < x < 2800 and -2900 < y < -1500: continue
        sz = r.uniform(160, 520)
        K.plane(s, "Puddle_%03d" % i, (x, y, z), (sz, sz * r.uniform(0.5, 1.0)), M.puddle_mi(i), K.R(yaw=r.uniform(0, 360)), folder="Puddles", cast_shadow=False, collision=False)
        i += 1
K.plane(s, "Puddle_Hero_Courtyard", (640, -3760, 0.7), (1000, 620), M.puddle_mi(1), K.R(yaw=6), folder="Puddles", cast_shadow=False, collision=False)
for j in range(70):
    x, y = r.uniform(-3600, 4300), r.uniform(-4140, -100)
    K.decal(s, "LeafDecal_%03d" % j, (x, y, 8), (40, r.uniform(150, 380), r.uniform(150, 380)), M.leaf_decal_mi(j), r.uniform(0, 360))
# ---------------------------------------------------------------- 7. pedestrians re-pathed inside the compact yard; errands moved
PATHS = {"Ped_1": [(-2400, -3800), (3000, -3800)], "Ped_2": [(-2650, -4000), (-2650, -3700), (-3300, -2200), (-3300, -700)],
         "Ped_3": [(3600, -3700), (3600, -800), (2000, -900)], "Ped_4": [(-2000, -850), (2600, -850)], "Ped_5": [(-2500, -2250), (300, -2250)]}
for lab, a in peds.items():
    pts = PATHS.get(lab)
    if not pts: continue
    a.modify(); a.set_editor_property("patrol_points", [unreal.Vector(x, y, 92) for x, y in pts])
    a.set_actor_location(unreal.Vector(pts[0][0], pts[0][1], 92), False, False)
ERR = {"ERRAND_EntranceA1": (-2650, -4250), "ERRAND_EntranceA3": (3350, -4250), "ERRAND_EntranceB2": (4250, -1000), "ERRAND_EntranceC1": (2000, -350), "ERRAND_Playground": (1500, -2000)}
for a in cy_acts():
    p = ERR.get(a.get_actor_label())
    if p: a.modify(); a.set_actor_location(unreal.Vector(p[0], p[1], 10), False, False)
# ---------------------------------------------------------------- 8. sanity: nothing loose inside the new building footprints
FOOT = [("B", 4400, 5600, -4000, 0), ("C", -3600, 5600, 0, 1200)]
bad = []
for a in cy_acts():
    f = fold(a)
    if "/Buildings" in f or "/Ground" in f or "/Leaves" in f or "/Volumes" in f or "/Opening" in f or "/Street" in f: continue
    o, e = a.get_actor_bounds(False)
    if e.x > 3000 or e.y > 3000: continue
    for nm, x0, x1, y0, y1 in FOOT:
        if x0 + 60 < o.x < x1 - 60 and y0 + 60 < o.y < y1 - 60:
            bad.append([a.get_actor_label(), f, round(o.x), round(o.y)]); break
for lab, f, x, y in bad:
    if any(f.endswith(z) for z in ("/Laundry", "/Decals", "/Errands", "/Misc", "/Geo", "/Entrances", "/Antennas")):
        for a in cy_acts():
            if a.get_actor_label() == lab: EAS.destroy_actor(a); cnt(res["deleted"], "in_footprint")
res["in_footprint"] = bad
tp = EAS.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(0, -2000, 50), unreal.Rotator())
tp.set_actor_label(MARK); tp.set_folder_path("Dvor2007/Courtyard/Volumes")
res["counts"] = {}
for a in cy_acts(): cnt(res["counts"], fold(a).replace("Dvor2007/Courtyard/", ""))
res["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("saved %s spawned=%d" % (res["saved"], s.count))
json.dump(res, open(os.path.join(OUT, "q.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()

