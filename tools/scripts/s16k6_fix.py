# -*- coding: utf-8 -*-
"""s16k6_fix: inventory + named fixes for flat breakage, Door_Entrance,
passat in Matiz lane, upside-down playground car."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {
    "log": [], "flat": [], "cars": [], "doors": [], "flags": [],
    "fixed": [], "hidden": [], "moved": [], "scaled": [], "saved": []
}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6 " + s)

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

def sc_xyz(a):
    try:
        return xyz(a.get_actor_scale3d(), 4)
    except Exception:
        return None

def bounds_of(a):
    try:
        o, e = a.get_actor_bounds(False)
        return xyz(o), xyz(e), round(o.z - e.z, 1), round(o.z + e.z, 1)
    except Exception:
        return None, None, None, None

def meshes_mats(a):
    ms, mts, cols = [], [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
            try:
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    mts.append(m.get_name() if m else "NONE")
            except Exception:
                pass
            try:
                cols.append([c.get_name(), str(c.get_collision_enabled())])
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts, cols

def rec_of(a):
    o, e, zmin, zmax = bounds_of(a)
    ms, mts, cols = meshes_mats(a)
    return {
        "lb": lab(a), "name": a.get_name(), "cls": cls(a),
        "loc": loc_xyz(a), "rot": rot_pyr(a), "scale": sc_xyz(a),
        "origin": o, "ext": e, "zmin": zmin, "zmax": zmax,
        "mesh": ms, "mat": mts[:6], "col": cols
    }

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
                except Exception:
                    pass
        except Exception:
            pass
        res["hidden"].append([why, lab(a), loc_xyz(a), rec_of(a).get("mesh")])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def set_scale(a, sc, why):
    old = sc_xyz(a)
    a.set_actor_scale3d(U.Vector(float(sc), float(sc), float(sc)))
    res["scaled"].append([why, lab(a), old, sc_xyz(a)])
    L("scale %s %s -> %s (%s)" % (lab(a), old, sc_xyz(a), why))

def move_to(a, loc, rot=None, why=""):
    old = loc_xyz(a)
    oldr = rot_pyr(a)
    if rot is not None:
        a.set_actor_location_and_rotation(
            U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            U.Rotator(float(rot[0]), float(rot[1]), float(rot[2])),
            False, False)
    else:
        a.set_actor_location(U.Vector(float(loc[0]), float(loc[1]), float(loc[2])), False, False)
    rec = [why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a)]
    res["moved"].append(rec)
    L("move %s %s -> %s rot %s -> %s (%s)" % (lab(a), old, loc_xyz(a), oldr, rot_pyr(a), why))

def sit_zmin(a, floor_z, why):
    o, e, zmin, zmax = bounds_of(a)
    if zmin is None:
        return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5:
        return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, False)
    res["moved"].append([why, lab(a), xyz(loc), loc_xyz(a)])
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds_of(a)[2], why))

def by_label(actors):
    d = {}
    for a in actors:
        d[lab(a)] = a
    return d

# ---------------- load persistent + sublevels ----------------
try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors=%d" % len(all_actors))

# detect flat floor from the chair or a floor mesh
FLOOR_Z = 658.0
YARD_Z = 5.0
for a in all_actors:
    n = lab(a)
    if n == "S16K_Mesh_Chair":
        zmin = bounds_of(a)[2]
        if zmin is not None:
            FLOOR_Z = float(zmin)
            L("FLOOR_Z from chair zmin=%.1f" % FLOOR_Z)
    if re.search(r"^Floor|^F8_.*Floor|RoomFloor", n, re.I):
        zmax = bounds_of(a)[3]
        if zmax is not None and 600 < zmax < 750:
            L("floor mesh %s zmax=%.1f" % (n, zmax))

# ---------------- inventory flat S16* + suspicious large ----------------
FLAT_BOX = (300, 1200, -5300, -4400, 600, 1300)
for a in all_actors:
    loc = loc_xyz(a) or [0, 0, 0]
    n = lab(a)
    in_flat = (FLAT_BOX[0] <= loc[0] <= FLAT_BOX[1] and FLAT_BOX[2] <= loc[1] <= FLAT_BOX[3] and FLAT_BOX[4] <= loc[2] <= FLAT_BOX[5])
    is_s16 = bool(re.match(r"S16[GHK]_", n))
    if in_flat and (is_s16 or re.search(r"Shelf|Stenka|Wardrobe|Sideboard|Coat|Mirror|Cornice|Skirting|Chair|Books|Dresser|Cupboard", n, re.I)):
        r = rec_of(a)
        res["flat"].append(r)
        # flag problems
        ext = r["ext"] or [0, 0, 0]
        mx = max(ext)
        sc = r["scale"] or [1, 1, 1]
        issues = []
        if mx >= 300:
            issues.append("huge_ext_%.0f" % mx)
        if r["zmin"] is not None and r["zmin"] > FLOOR_Z + 40 and mx >= 8 and not re.search(r"Cornice|Clock|Poster|Garland|Chandelier|Switch|Lamp|Ceil", n, re.I):
            issues.append("float_zmin_%.0f" % r["zmin"])
        if r["rot"] and (abs(r["rot"][0]) > 60 or abs(r["rot"][2]) > 60) and not re.search(r"Poster|Decal|Beer2", n, re.I):
            issues.append("tilted")
        if issues:
            res["flags"].append([n, issues, r["loc"], r["scale"], ext])
            L("FLAG %s %s loc=%s sc=%s ext=%s zmin=%s" % (n, issues, r["loc"], r["scale"], ext, r["zmin"]))

# ---------------- inventory cars ----------------
for a in all_actors:
    n = lab(a)
    cn = cls(a)
    if re.search(r"Car|Matiz|passat|Volga|Gaz|VAZ|Niva|Moskvich|Zaz|Izh|Drivable", n + " " + cn, re.I):
        r = rec_of(a)
        res["cars"].append(r)
        rot = r["rot"] or [0, 0, 0]
        flipped = abs(rot[0]) > 60 or abs(rot[2]) > 60
        loc = r["loc"] or [0, 0, 0]
        in_pg = (-200 <= loc[0] <= 1600 and -3600 <= loc[1] <= -1800)
        if flipped or (in_pg and r["zmin"] is not None and r["zmin"] > 120):
            res["flags"].append([n, ["flipped_or_air"], loc, rot, r["zmin"]])
            L("CAR_FLAG %s loc=%s rot=%s zmin=%s ext=%s" % (n, loc, rot, r["zmin"], r["ext"]))

# ---------------- inventory doors ----------------
for a in all_actors:
    n = lab(a)
    cn = cls(a)
    if re.search(r"Door_Entrance|Door_Room|S9_Door|S10_Fridge|S16G_Door|Block_A_West_Door|Podyezd.*Door", n, re.I):
        r = rec_of(a)
        # extra component dump
        comps = []
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    hig = c.get_editor_property("hidden_in_game")
                except Exception:
                    hig = None
                try:
                    col = str(c.get_collision_enabled())
                except Exception:
                    col = "?"
                comps.append([c.get_name(), c.get_class().get_name(), col, hig])
        except Exception:
            pass
        r["comps"] = comps
        try:
            r["tags"] = [str(t) for t in list(a.tags)]
        except Exception:
            r["tags"] = []
        res["doors"].append(r)
        L("DOOR %s cls=%s loc=%s comps=%s tags=%s" % (n, cn, r["loc"], comps, r["tags"]))

by = by_label(all_actors)

# =====================================================================
# FIXES
# =====================================================================

# (A) Scale: if world extent is gigantic because scale is ~1 on a 100x/mm mesh, set 0.01
# Skip actors already at ~0.01, and skip naturally large yard/building meshes.
SCALE_001 = re.compile(
    r"^(S16K_Skirting_\d+|S16K_Cornice_\d+|S16K_Mesh_HallMirror|S16K_Mesh_Clock(Body|Hour|Min|Sec)|"
    r"S16K_Mesh_ChairLeg|S16K_Mesh_Books|S16K_Mesh_CDs|S16K_Mesh_Jewels|S16K_Mesh_Garland|"
    r"S16K_Mesh_Chandelier)$"
)
for a in all_actors:
    n = lab(a)
    if not SCALE_001.match(n):
        continue
    o, e, zmin, zmax = bounds_of(a)
    sc = a.get_actor_scale3d()
    mx = max(e.x, e.y, e.z) if e else 0
    if mx >= 250 and sc.x >= 0.2:
        set_scale(a, 0.01, "mm_or_100x_mesh")
        res["fixed"].append(["scale_0.01", n, "was_ext", [round(e.x,1), round(e.y,1), round(e.z,1)]])

# re-sit skirting on floor; cornice stays near ceiling (z ~1080)
for i in range(0, 12):
    a = by.get("S16K_Skirting_%d" % i)
    if a and alive(a):
        sit_zmin(a, FLOOR_Z, "skirting_on_floor")
# cornice: after scale, if z is wildly off, put back to authored z
for i in range(0, 12):
    a = by.get("S16K_Cornice_%d" % i)
    if a and alive(a):
        loc = a.get_actor_location()
        # authored z was 1080
        if abs(loc.z - 1080) > 80:
            move_to(a, [loc.x, loc.y, 1080], why="cornice_ceiling")

# clock hands follow body scale (already in SCALE_001) and stay at body loc
clk = by.get("S16K_Mesh_ClockBody")
if clk and alive(clk):
    cl = loc_xyz(clk)
    for hn in ("S16K_Mesh_ClockHour", "S16K_Mesh_ClockMin", "S16K_Mesh_ClockSec"):
        h = by.get(hn)
        if h and alive(h):
            move_to(h, cl, why="clock_hand_follow")

# (B) ChairLeg: hide the detached vertical leg (named)
leg = by.get("S16K_Mesh_ChairLeg")
if leg and alive(leg):
    hide_actor(leg, "detached_vertical_chair_leg")

# (C) CoatRack: off the bed, into the hall/boot area against the west wall
rack = by.get("S16K_Mesh_CoatRack")
if rack and alive(rack):
    # hall/entry near sneakers (462,-5080) / west wall x~400
    # face into the hall (+X), sit on floor
    move_to(rack, [420.0, -5060.0, 750.0], rot=(0, 90, 0), why="coatrack_off_bed_to_hall")
    sit_zmin(rack, FLOOR_Z, "coatrack_floor")

# (D) HallMirror: scale already applied if huge; place on hall wall, not in doorway/bedroom
mir = by.get("S16K_Mesh_HallMirror")
if mir and alive(mir):
    # west hall wall, hanging, facing +X (into hall)
    move_to(mir, [402.0, -4980.0, 820.0], rot=(0, 0, 0), why="mirror_onto_hall_wall")
    # if still huge after scale miss, force 0.01
    o, e, zmin, zmax = bounds_of(mir)
    if e and max(e.x, e.y, e.z) >= 200:
        set_scale(mir, 0.01, "mirror_still_huge")
        move_to(mir, [402.0, -4980.0, 820.0], rot=(0, 0, 0), why="mirror_replace_after_scale")

# (E) Sideboard: out of the bedroom passage, against the south wall, left of the room door
sb = by.get("S16K_Mesh_Sideboard")
if sb and alive(sb):
    # south wall ~Y=-4880, door at 744,-4928; place left of door along the wall
    move_to(sb, [600.0, -4870.0, 750.0], rot=(0, 0, 0), why="sideboard_against_south_wall")
    sit_zmin(sb, FLOOR_Z, "sideboard_floor")

# (F) Floating mid-air clutter (books/CDs/jewels at z~820): sit on the sideboard top
sb_top = FLOOR_Z + 80
if sb and alive(sb):
    zmax = bounds_of(sb)[3]
    if zmax:
        sb_top = zmax
    sloc = loc_xyz(sb)
else:
    sloc = [600.0, -4870.0, 750.0]
for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
    a = by.get(n)
    if not a or not alive(a):
        continue
    o, e, zmin, zmax = bounds_of(a)
    mx = max(e.x, e.y, e.z) if e else 0
    if mx >= 200:
        set_scale(a, 0.01, "floating_stack_scale")
    dx = (-18, 0, 18)[i]
    move_to(a, [sloc[0] + dx, sloc[1] + 4, sb_top + 2], why="stack_on_sideboard")
    # sit bottom on sideboard top
    o, e, zmin, zmax = bounds_of(a)
    if zmin is not None:
        loc = a.get_actor_location()
        a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + (sb_top - zmin)), False, False)
        L("sit %s on sideboard top %.1f" % (n, sb_top))

# (G) Any other S16K in the flat still huge
for a in all_actors:
    n = lab(a)
    if not n.startswith("S16K_"):
        continue
    loc = loc_xyz(a) or [0, 0, 0]
    if not (FLAT_BOX[0] <= loc[0] <= FLAT_BOX[1] and FLAT_BOX[2] <= loc[1] <= FLAT_BOX[3]):
        continue
    o, e, zmin, zmax = bounds_of(a)
    sc = a.get_actor_scale3d()
    if not e:
        continue
    mx = max(e.x, e.y, e.z)
    # skip already handled names
    if mx >= 400 and sc.x >= 0.2 and not re.search(r"WinGlow|BalGlow|PodProp", n):
        set_scale(a, 0.01, "leftover_huge_s16k")
        if zmin is not None and zmin < 900 and not re.search(r"Cornice|Clock|Poster|Chandelier|Garland", n):
            sit_zmin(a, FLOOR_Z, "leftover_huge_sit")

# (H) Door_Entrance focus/collision
# Use a working DvorDoor (Door_Room or first S9 door) as reference for Leaf collision
ref_door = None
for name in ("Door_Room", "S9_Door_Room", "S9_Door_Kitchen", "S9_Door_Bathroom"):
    if name in by:
        ref_door = by[name]
        break

def dump_dvor_props(a, tag):
    try:
        for p in ("open_angle", "open_speed_deg", "leaf_size"):
            try:
                L("%s prop %s=%s" % (tag, p, a.get_editor_property(p)))
            except Exception:
                pass
    except Exception:
        pass

ent = by.get("Door_Entrance")
if ent and alive(ent):
    dump_dvor_props(ent, "Entrance_before")
    if ref_door:
        dump_dvor_props(ref_door, "ref_%s" % lab(ref_door))
    # unhide, enable collision
    try:
        ent.set_actor_hidden_in_game(False)
        ent.set_actor_enable_collision(True)
    except Exception as ex:
        L("entrance unhide %s" % ex)
    # Leaf must be query-hittable (Block or QueryOnly). Skin stays NoCollision.
    try:
        for c in ent.get_components_by_class(U.PrimitiveComponent):
            cn = c.get_name()
            try:
                c.set_editor_property("hidden_in_game", False)
                c.set_hidden_in_game(False, False)
            except Exception:
                pass
            if re.search(r"Leaf|Hit|Box", cn, re.I) or c.get_class().get_name() in ("BoxComponent",):
                try:
                    # QueryAndPhysics if available, else QueryOnly
                    try:
                        c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                    except Exception:
                        c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                    L("entrance comp %s col=%s" % (cn, c.get_collision_enabled()))
                except Exception as ex:
                    L("entrance col %s %s" % (cn, ex))
    except Exception as ex:
        L("entrance comps %s" % ex)
    # skin in front must not eat traces
    skin = by.get("Door_Entrance_Skin_CCBY")
    if skin and alive(skin):
        try:
            for c in skin.get_components_by_class(U.PrimitiveComponent):
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            L("skin nocol Door_Entrance_Skin_CCBY")
        except Exception as ex:
            L("skin nocol %s" % ex)
    res["fixed"].append(["door_entrance_focus", loc_xyz(ent), cls(ent)])
    L("fixed Door_Entrance focus/collision")
else:
    L("MISSING Door_Entrance")

# Any S16G door mesh blocking the entrance opening: nocol if it's not a DvorDoor
ent_loc = loc_xyz(ent) if ent and alive(ent) else [520, -4505, 110]
for a in all_actors:
    n = lab(a)
    loc = loc_xyz(a) or [0, 0, 0]
    if cls(a) == "DvorDoor":
        continue
    if re.search(r"S16G_Door|Door_Entrance_.*Skin|S16K_PodProp.*Door", n):
        if abs(loc[0] - ent_loc[0]) < 200 and abs(loc[1] - ent_loc[1]) < 200 and abs(loc[2] - ent_loc[2]) < 250:
            try:
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                L("nocol blocking door skin %s at %s" % (n, loc))
                res["fixed"].append(["nocol_door_skin", n, loc])
            except Exception as ex:
                L("nocol skin fail %s %s" % (n, ex))

# (I) Fridge / bath quick: restore Hit QUERY_ONLY on fridge and bathroom door if missing
for dn in ("S10_Fridge_Door", "S9_Door_Bathroom", "S9_Door_Room"):
    a = by.get(dn)
    if not a or not alive(a):
        continue
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            cn = c.get_name()
            if re.search(r"Hit|Leaf|Handle", cn, re.I) or (cls(a) == "DvorDoor" and "Leaf" in cn):
                try:
                    c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                    L("query_only %s.%s" % (dn, cn))
                    res["fixed"].append(["query_only", dn, cn])
                except Exception as ex:
                    L("query_only fail %s.%s %s" % (dn, cn, ex))
        a.set_actor_enable_collision(True)
    except Exception as ex:
        L("door quick %s %s" % (dn, ex))

# (J) Move passat out of Matiz test lane
passat = None
for a in all_actors:
    if lab(a) == "S16G_Car_passat_b3style" or re.search(r"passat_b3", lab(a), re.I):
        passat = a
        break
if passat and alive(passat):
    loc = loc_xyz(passat)
    rot = rot_pyr(passat)
    L("passat now loc=%s rot=%s zmin=%s" % (loc, rot, bounds_of(passat)[2]))
    # Matiz test lane roughly x 2000-3600, y -4000..-3200
    if loc and 2000 <= loc[0] <= 3600 and -4000 <= loc[1] <= -3200:
        # park along the north-east yard edge, away from playground and Matiz
        move_to(passat, [1600.0, -1850.0, 69.0], rot=(0, 90, 0), why="passat_out_of_matiz_lane")
        sit_zmin(passat, 5.0, "passat_ground")
    else:
        L("passat already outside Matiz lane")
        res["fixed"].append(["passat_already_clear", loc, rot])
else:
    L("passat not found")

# (K) Upside-down / flipped cars, especially on the playground
for a in all_actors:
    n = lab(a)
    cn = cls(a)
    if not re.search(r"Car|Matiz|passat|Volga|Gaz|VAZ|Niva|Moskvich|Zaz|Izh|Drivable", n + " " + cn, re.I):
        continue
    rot = rot_pyr(a) or [0, 0, 0]
    loc = loc_xyz(a) or [0, 0, 0]
    zmin = bounds_of(a)[2]
    flipped = abs(rot[0]) > 60 or abs(rot[2]) > 60
    in_pg = (-400 <= loc[0] <= 1800 and -3600 <= loc[1] <= -1800)
    if flipped:
        # restore upright, keep yaw, sit on ground
        new_yaw = rot[1]
        # ground z ~ 5-90; use current z if reasonable else 69
        new_z = loc[2] if loc[2] < 200 else 69.0
        move_to(a, [loc[0], loc[1], new_z], rot=(0, new_yaw, 0), why="upright_flipped_car")
        sit_zmin(a, 5.0, "flipped_car_ground")
        res["fixed"].append(["upright", n, loc, rot])
    elif in_pg and zmin is not None and zmin > 150:
        sit_zmin(a, 5.0, "airborne_pg_car")
        res["fixed"].append(["pg_car_ground", n, loc, zmin])

# ---------------- save ----------------
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
try:
    eal = U.EditorAssetLibrary
    for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
        try:
            eal.save_asset(p)
            res["saved"].append(p)
            L("save_asset %s" % p)
        except Exception as ex:
            L("save_asset fail %s %s" % (p, ex))
except Exception as ex:
    L("eal %s" % ex)
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE fixed=%d hidden=%d moved=%d scaled=%d flags=%d cars=%d doors=%d" % (
    len(res["fixed"]), len(res["hidden"]), len(res["moved"]), len(res["scaled"]),
    len(res["flags"]), len(res["cars"]), len(res["doors"])))
path = os.path.join(OUT, "s16k6_fix.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
