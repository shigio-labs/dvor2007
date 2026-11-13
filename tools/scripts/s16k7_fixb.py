# -*- coding: utf-8 -*-
"""s16k7_fixb: find leftover magenta cubes (desk front + radiator floor);
strip lime-goal debug emissive; align entrance skin; hide S16H WorldGrid desk leftovers."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "moved": [], "yard": [], "mats": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K7B " + s)

def alive(a):
    try:
        a.get_actor_location(); return True
    except Exception:
        return False

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return "?"

def cls(a):
    try:
        return a.get_class().get_name()
    except Exception:
        return "?"

def xyz(v, n=2):
    try:
        return [round(float(v.x), n), round(float(v.y), n), round(float(v.z), n)]
    except Exception:
        return None

def loc_xyz(a):
    try:
        return xyz(a.get_actor_location())
    except Exception:
        return None

def rot_pyr(a):
    try:
        r = a.get_actor_rotation()
        return [round(float(r.pitch), 2), round(float(r.yaw), 2), round(float(r.roll), 2)]
    except Exception:
        return None

def bounds3(a):
    try:
        o, e = a.get_actor_bounds(False)
        return [round(o.x,1), round(o.y,1), round(o.z,1)], [round(e.x,1), round(e.y,1), round(e.z,1)], round(o.z-e.z,1), round(o.z+e.z,1)
    except Exception:
        return None, None, None, None

def dirty(a):
    try: a.modify()
    except Exception: pass
    try:
        pkg = a.get_outermost()
        if pkg:
            try: pkg.mark_package_dirty()
            except Exception:
                try: pkg.set_dirty_flag(True)
                except Exception: pass
    except Exception:
        pass
    try:
        lv = a.get_level() if hasattr(a, "get_level") else None
        if lv: lv.modify()
    except Exception:
        pass

def hide_actor(a, why):
    dirty(a)
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception:
                    pass
        except Exception:
            pass
        dirty(a)
        res["hidden"].append([why, lab(a), loc_xyz(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def R(pitch=0, yaw=0, roll=0):
    return U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll))

def place(a, loc, pitch=0, yaw=0, roll=0, why=""):
    dirty(a)
    old, oldr = loc_xyz(a), rot_pyr(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll), False, True)
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    L("place %s %s/%s -> %s/%s ext=%s zmin=%s zmax=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), e, zmin, zmax, why))
    res["moved"].append([why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a)])

def sit_zmin(a, floor_z, why):
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    if zmin is None: return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5: return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, True)
    dirty(a)
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds3(a)[2], why))

def overlaps(o, e, xmin, xmax, ymin, ymax, zmin, zmax):
    if not o or not e: return False
    return (o[0]-e[0] <= xmax and o[0]+e[0] >= xmin and
            o[1]-e[1] <= ymax and o[1]+e[1] >= ymin and
            o[2]-e[2] <= zmax and o[2]+e[2] >= zmin)

def comps(a):
    out = []
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            rec = {"cn": c.get_name(), "cls": c.get_class().get_name()}
            try:
                sm = c.get_editor_property("static_mesh")
                rec["mesh"] = sm.get_name() if sm else None
            except Exception:
                rec["mesh"] = None
            try:
                rec["world"] = xyz(c.get_world_location())
            except Exception:
                rec["world"] = None
            mats = []
            try:
                n = int(c.get_num_materials() or 0)
            except Exception:
                n = 0
            for i in range(n):
                try:
                    m = c.get_material(i)
                    mats.append(m.get_name() if m else "NONE")
                except Exception:
                    mats.append("ERR")
            rec["mat"] = mats
            out.append(rec)
    except Exception as ex:
        out.append({"err": str(ex)})
    return out

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in actors:
    n = lab(a)
    if n and n not in by:
        by[n] = a
L("actors %d" % len(actors))

# ---- brute floor + desk-front, NO max-ext filter ----
L("==== FLOOR ALL overlap ====")
for a in actors:
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, 620, 760, -4932, -4870, 650, 720):
        continue
    n = lab(a)
    L("FLOOR %s cls=%s loc=%s rot=%s ext=%s zmin=%s comps=%s" % (
        n, cls(a), loc_xyz(a), rot_pyr(a), e, zmin, comps(a)))

L("==== DESK FRONT-RIGHT ALL ====")
for a in actors:
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, 740, 830, -4600, -4555, 650, 790):
        continue
    n = lab(a)
    L("DESKFR %s cls=%s loc=%s rot=%s ext=%s zmin=%s comps=%s" % (
        n, cls(a), loc_xyz(a), rot_pyr(a), e, zmin, comps(a)))

# inspect likely parents
for n in ("F8_Room_Heater", "Desk_Top", "Desk_Pedestal", "Books_Left_0", "S16K_Mesh_DeskBooks_L"):
    a = by.get(n)
    if a:
        L("INSPECT %s comps=%s" % (n, comps(a)))

# any actor whose name looks like eraser / pink / debug cube in the flat
L("==== NAME SEARCH eraser/pink/debug cube ====")
for a in actors:
    n = lab(a)
    if re.search(r"Eraser|Rubber|PinkCube|Pink_Box|DebugCube|SM_Cube|BasicShape.*Cube", n, re.I):
        L("NAMEHIT %s cls=%s loc=%s ext=%s comps=%s" % (n, cls(a), loc_xyz(a), bounds3(a)[1], comps(a)))

# tiny cubes (max ext <= 12) in the bedroom, any z
L("==== TINY cubes in bedroom ====")
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    if not (400 <= loc[0] <= 900 and -4980 <= loc[1] <= -4480 and 600 <= loc[2] <= 900):
        continue
    o, e, zmin, zmax = bounds3(a)
    if not e or max(e) > 12:
        continue
    cs = comps(a)
    mats = []
    for c in cs:
        mats += c.get("mat") or []
    L("TINY %s loc=%s ext=%s zmin=%s mat=%s mesh=%s" % (
        lab(a), loc, e, zmin, mats, [c.get("mesh") for c in cs]))

# ---- yard: mid playground goal-like (relax thin filter) ----
L("==== YARD mid actors (goal hunt) ====")
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    # playground / mid-yard in front of shot 11 (cam 400,-3400 looking +Y)
    if not (-200 <= loc[0] <= 1600 and -3600 <= loc[1] <= -1600 and -30 <= loc[2] <= 400):
        continue
    o, e, zmin, zmax = bounds3(a)
    if not e:
        continue
    n = lab(a)
    # skip tiny debris / puddles / leaves
    if max(e) < 30:
        continue
    cs = comps(a)
    mats = []
    meshes = []
    for c in cs:
        mats += c.get("mat") or []
        if c.get("mesh"):
            meshes.append(c.get("mesh"))
    blob = " ".join([n, cls(a)] + mats + meshes)
    namehit = bool(re.search(r"Goal|Vorota|Football|Soccer|Pitch|Gate|Frame|Lime|Emissive|Unlit|Debug", blob, re.I))
    # goal silhouette: reasonably tall (zmax>=150) and fairly wide
    shape = (zmax is not None and zmax >= 140 and zmax <= 320 and max(e) >= 80)
    if namehit or shape:
        rec = {"lb": n, "cls": cls(a), "loc": loc, "rot": rot_pyr(a), "ext": e, "zmin": zmin, "zmax": zmax, "mesh": meshes, "mat": mats, "why": "name" if namehit else "shape"}
        res["yard"].append(rec)
        L("YARD %s why=%s loc=%s rot=%s ext=%s z=%s..%s mesh=%s mat=%s" % (
            n, rec["why"], loc, rot_pyr(a), e, zmin, zmax, meshes, mats))

# ---- hides: leftover S16H WorldGrid desk primitives + old CRT plane ----
HIDE = [
    "S16H_Desk_Keyboard", "S16H_Desk_Mouse", "S16H_Desk_Speaker_L", "S16H_Desk_Speaker_R",
    "S16H_Desk_PowerStrip", "S16H_Desk_ScreenPanel",
    "S16H_Desk_FairyBulb_00", "S16H_Desk_FairyBulb_01", "S16H_Desk_FairyBulb_02",
    "S16H_Desk_FairyBulb_03", "S16H_Desk_FairyBulb_04", "S16H_Desk_FairyBulb_05",
    "CRT_Monitor_OLDPLANE",
    "S16H_Room_Disc_00", "S16H_Room_Disc_01", "S16H_Room_Disc_02", "S16H_Room_Disc_03",
    "S16H_Room_Disc_04", "S16H_Room_Disc_05",
    "S16H_Room_Mess_00", "S16H_Room_Mess_01", "S16H_Room_Mess_02",
]
for n in HIDE:
    a = by.get(n)
    if a:
        hide_actor(a, "worldgrid_leftover")
    else:
        L("missing %s" % n)

# ---- align entrance skin to the flipped leaf (center ~520, pivot offset +16) ----
skin = by.get("Door_Entrance_Skin_CCBY")
if skin:
    L("skin before %s %s %s" % (loc_xyz(skin), rot_pyr(skin), bounds3(skin)))
    place(skin, [536.0, -4508.0, -1.7], pitch=0, yaw=-90, roll=0, why="skin_align_leaf_east")
    sit_zmin(skin, 0.0, "skin_on_ground")
    dirty(skin)
    try:
        for c in skin.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    except Exception:
        pass
    dirty(skin)
    L("skin after %s %s origin/ext/zmin/zmax=%s" % (loc_xyz(skin), rot_pyr(skin), bounds3(skin)))

# ---- if we already logged a clearly leftover pink cube, hide it by name after the inventory ----
# (manual names filled below if TINY/FLOOR/DESKFR printed a magenta primitive)
# also hide any actor literally named Cube in the two regions with engine/default/worldgrid mat
for a in actors:
    n = lab(a)
    o, e, zmin, zmax = bounds3(a)
    in_floor = overlaps(o, e, 620, 760, -4932, -4870, 650, 720)
    in_deskfr = overlaps(o, e, 740, 830, -4600, -4555, 752, 780)
    if not (in_floor or in_deskfr):
        continue
    if e and max(e) > 20:
        continue
    cs = comps(a)
    mats, meshes = [], []
    for c in cs:
        mats += c.get("mat") or []
        if c.get("mesh"):
            meshes.append(c.get("mesh"))
    blob = " ".join([n] + mats + meshes)
    if re.search(r"WorldGrid|DefaultMaterial|BasicShapeMaterial|M_M_Cube|NONE|Engine", blob, re.I):
        if re.search(r"Heater|Radiator|Skirting|Trim|Door|Nightstand|Desk_Top|Desk_Pedestal|Chair|Book|Keyboard|MousePad|Speaker|Lamp|Mug|Ashtray|Phone|Paper|HDD|CRT_Monitor$|LCD|Tower|PowerStrip|Curtain|Jug|Pencil|Cig|Money|Beer|Soda|Floppy|Phone", n, re.I):
            continue
        hide_actor(a, "magenta_or_default_cube_%s" % ("floor" if in_floor else "deskfr"))

# ---- strip unlit/emissive on a real goal if we can name it ----
# after YARD dump: if an actor looks like a goal and has Unlit/Emissive/WorldGrid/Default/BasicShape, retarget mat
def find_mat(path):
    try:
        return U.EditorAssetLibrary.load_asset(path)
    except Exception:
        return None

metal_cands = [
    "/Game/Dvor2007/Materials/MI_Fence_03",
    "/Game/Dvor2007/Material/MI_Fence_03",
    "/Game/Dvor2007/Mats/MI_Fence_03",
]
# try to locate any existing dull metal MI
metal = None
for p in metal_cands:
    metal = find_mat(p)
    if metal:
        break
if metal is None:
    # search loaded assets loosely
    try:
        for a in actors:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try:
                    m = c.get_material(0)
                    if m and re.search(r"Fence_03|Col_Metal|Steel|Iron", m.get_name(), re.I):
                        metal = m
                        break
                except Exception:
                    pass
            if metal:
                break
    except Exception:
        pass
L("metal mat %s" % (metal.get_path_name() if metal else None))

# we'll retarget after seeing logs? do it now for name-hit unlit/emissive goal-like
for rec in res["yard"]:
    n = rec["lb"]
    mats = rec.get("mat") or []
    blob = " ".join([n] + mats + (rec.get("mesh") or []))
    is_goalish = bool(re.search(r"Goal|Vorota|Football|Soccer", blob, re.I)) or (
        rec.get("why") == "shape" and rec.get("zmax", 0) >= 180 and rec.get("zmin", 99) <= 20
        and rec.get("ext") and max(rec["ext"]) >= 120)
    unlitish = bool(re.search(r"Unlit|Emissive|WorldGrid|DefaultMaterial|BasicShape|Lime|M_Unlit|MI_Col_Emissive", blob, re.I))
    if not (is_goalish or unlitish):
        continue
    # skip obvious fences / lights / cars / buildings
    if re.search(r"Fence|Lamp|Light|Car_|Block_|Puddle|Building|Facade|WinGlow|Window", n, re.I):
        continue
    a = by.get(n)
    if not a:
        continue
    L("goal-candidate %s unlitish=%s is_goalish=%s" % (n, unlitish, is_goalish))
    if unlitish and metal is not None:
        dirty(a)
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                nmat = int(c.get_num_materials() or 0)
                for i in range(max(1, nmat)):
                    try:
                        c.set_material(i, metal)
                    except Exception as ex:
                        L("set_mat %s %s" % (n, ex))
        except Exception as ex:
            L("retarget %s %s" % (n, ex))
        dirty(a)
        res["mats"].append(["retarget_unlit", n, metal.get_name() if metal else None])
        L("retarget %s -> %s" % (n, metal.get_name() if metal else None))

# save
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try: asset.modify()
            except Exception:
                pass
    except Exception as ex:
        L("load %s %s" % (p, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        ok = eal.save_asset(p)
        res["saved"].append([p, bool(ok)])
        L("save_asset %s ok=%s" % (p, ok))
    except Exception as ex:
        L("save fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE hidden=%d moved=%d yard=%d" % (len(res["hidden"]), len(res["moved"]), len(res["yard"])))
path = os.path.join(OUT, "s16k7_fixb.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
