# -*- coding: utf-8 -*-
"""s16k6_fixb: apply named fixes from the s16k6 inventory (no crashy e.x on lists)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "fixed": [], "hidden": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6B " + s)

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

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
                except Exception:
                    pass
        except Exception:
            pass
        res["hidden"].append([why, lab(a), loc_xyz(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def move_to(a, loc, rot=None, why=""):
    old, oldr = loc_xyz(a), rot_pyr(a)
    if rot is not None:
        a.set_actor_location_and_rotation(
            U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            U.Rotator(float(rot[0]), float(rot[1]), float(rot[2])),
            False, False)
    else:
        a.set_actor_location(U.Vector(float(loc[0]), float(loc[1]), float(loc[2])), False, False)
    res["moved"].append([why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a)])
    L("move %s %s/%s -> %s/%s (%s)" % (lab(a), old, oldr, loc_xyz(a), rot_pyr(a), why))

def sit_zmin(a, floor_z, why):
    o, e, zmin, zmax = bounds3(a)
    if zmin is None: return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5: return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, False)
    res["moved"].append([why, lab(a), xyz(loc), loc_xyz(a)])
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds3(a)[2], why))

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in actors:
    by[lab(a)] = a
L("actors=%d" % len(actors))

FLOOR_Z = 658.0
ch = by.get("S16K_Mesh_Chair")
if ch:
    zmin = bounds3(ch)[2]
    if zmin is not None:
        FLOOR_Z = float(zmin)
L("FLOOR_Z=%.1f" % FLOOR_Z)

# ----- 1. Hide detached vertical chair leg -----
if by.get("S16K_Mesh_ChairLeg"):
    hide_actor(by["S16K_Mesh_ChairLeg"], "detached_vertical_chair_leg")

# ----- 2. Hide coat rack on the bed (hall already has Hall_Coat / Hall_CoatRail) -----
if by.get("S16K_Mesh_CoatRack"):
    hide_actor(by["S16K_Mesh_CoatRack"], "coatrack_on_bed_hall_already_has_coats")

# ----- 3. Hall mirror: off the bedroom doorway, onto the west hall wall -----
mir = by.get("S16K_Mesh_HallMirror")
if mir:
    # west wall x~400, hall y~-4980, hanging, face +X into the hall
    move_to(mir, [404.0, -4980.0, 820.0], rot=(0, 0, 0), why="mirror_onto_hall_wall")

# ----- 4. Sideboard out of the passage, against the south wall; TV follows -----
sb = by.get("S16K_Mesh_Sideboard")
tv = by.get("TV_OnDresser")
if sb:
    move_to(sb, [600.0, -4870.0, 750.0], rot=(0, 0, 0), why="sideboard_against_south_wall")
    sit_zmin(sb, FLOOR_Z, "sideboard_on_floor")
    o, e, zmin, zmax = bounds3(sb)
    sb_top = zmax if zmax else FLOOR_Z + 120
    sloc = loc_xyz(sb)
    if tv:
        # sit TV on the sideboard top
        move_to(tv, [sloc[0], sloc[1], sb_top + 2], rot=(0, 0, 0), why="tv_follow_sideboard")
        o2, e2, tz, _ = bounds3(tv)
        if tz is not None:
            loc = tv.get_actor_location()
            tv.set_actor_location(U.Vector(loc.x, loc.y, loc.z + (sb_top - tz)), False, False)
            L("sit TV_OnDresser on sideboard top %.1f" % sb_top)
    # floating wall stacks onto the sideboard
    for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
        a = by.get(n)
        if not a: continue
        dx = (-18, 0, 18)[i]
        move_to(a, [sloc[0] + dx, sloc[1] + 6, sb_top + 2], why="stack_on_sideboard")
        o2, e2, tz, _ = bounds3(a)
        if tz is not None:
            loc = a.get_actor_location()
            a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + (sb_top - tz)), False, False)
            L("sit %s on sideboard top %.1f" % (n, sb_top))

# ----- 5. Floating bookshelf fragments (Books_Shelf* parts piled at one point) -----
for a in actors:
    n = lab(a)
    if re.match(r"Books_Shelf", n):
        hide_actor(a, "floating_bookshelf_fragments")

# ----- 6. Skirting: sit 0-3 on the floor; rotate 4-7 from vertical poles to wall-horizontal -----
def long_axis(a):
    o, e, zmin, zmax = bounds3(a)
    if not e: return "?"
    names = ["X", "Y", "Z"]
    return names[max(range(3), key=lambda i: e[i])] + " ext=" + str(e) + " zmin=" + str(zmin)

# log current
for i in range(8):
    a = by.get("S16K_Skirting_%d" % i)
    if a:
        L("skirting_%d rot=%s %s" % (i, rot_pyr(a), long_axis(a)))
    a = by.get("S16K_Cornice_%d" % i)
    if a:
        L("cornice_%d rot=%s %s" % (i, rot_pyr(a), long_axis(a)))

# yaw-90 skirtings were authored (0,90,0) but ended up long-Z (vertical poles).
# Try candidate rotations and keep the one whose long AABB axis is Y (along the east/west walls).
def make_long_in_Y(a, keep_z=None):
    loc = a.get_actor_location()
    cands = [(0, 90, 0), (0, 0, 90), (90, 90, 0), (0, 90, 90), (90, 0, 90), (-90, 90, 0), (0, -90, 90)]
    best = None
    for pr in cands:
        a.set_actor_rotation(U.Rotator(pr[0], pr[1], pr[2]), False)
        o, e, zmin, zmax = bounds3(a)
        if not e: continue
        L("  try rot %s -> ext=%s zmin=%s" % (pr, e, zmin))
        if e[1] >= max(e[0], e[2]) and e[1] >= 40:
            best = pr
            break
    if best is None:
        # fallback: at least not vertical
        best = (0, 90, 90)
        a.set_actor_rotation(U.Rotator(*best), False)
    L("  chose %s for %s long=%s" % (best, lab(a), long_axis(a)))
    if keep_z is not None:
        loc = a.get_actor_location()
        a.set_actor_location(U.Vector(loc.x, loc.y, float(keep_z)), False, False)

for i in (4, 5, 6, 7):
    a = by.get("S16K_Skirting_%d" % i)
    if a:
        make_long_in_Y(a)
        sit_zmin(a, FLOOR_Z, "skirting_pole_to_wall_floor")
        res["fixed"].append(["skirting_reorient", "S16K_Skirting_%d" % i, rot_pyr(a), long_axis(a)])
    a = by.get("S16K_Cornice_%d" % i)
    if a:
        make_long_in_Y(a, keep_z=1080)
        res["fixed"].append(["cornice_reorient", "S16K_Cornice_%d" % i, rot_pyr(a), long_axis(a)])

# sit horizontal skirting 0-3 (already long-X) down onto the floor
for i in (0, 1, 2, 3):
    a = by.get("S16K_Skirting_%d" % i)
    if a:
        sit_zmin(a, FLOOR_Z, "skirting_on_floor")

# sit sneakers on the hall floor (they were at zmin~745)
for n in ("S16K_Mesh_Sneaker1", "S16K_Mesh_Sneaker2", "S16K_Mesh_Sneaker3"):
    a = by.get(n)
    if a:
        sit_zmin(a, FLOOR_Z, "sneakers_on_floor")

# ----- 7. Floating dermantin door in the bath doorway -----
derm = by.get("S16G_Door_apt_dermantin_2")
if derm:
    hide_actor(derm, "floating_door_in_bath_doorway")

# ----- 8. Door_Entrance: Leaf is NO_COLLISION (no E prompt). Restore Leaf collision.
# S16G podyezd steel skins at the same loc have QUERY_AND_PHYSICS and steal the trace.
ent = by.get("Door_Entrance")
if ent:
    try:
        ent.set_actor_hidden_in_game(False)
        ent.set_actor_enable_collision(True)
    except Exception as ex:
        L("ent unhide %s" % ex)
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        cn = c.get_name()
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_hidden_in_game(False, False)
        except Exception:
            pass
        if re.search(r"Leaf|Hit", cn, re.I):
            try:
                try:
                    c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                except Exception:
                    c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                L("Door_Entrance.%s col=%s" % (cn, c.get_collision_enabled()))
                res["fixed"].append(["entrance_leaf_col", cn, str(c.get_collision_enabled())])
            except Exception as ex:
                L("leaf col fail %s" % ex)
    L("Door_Entrance loc=%s" % loc_xyz(ent))
else:
    L("MISSING Door_Entrance")

# nocol the meshy podyezd skins that sit on the entrance (keep visible)
for n in ("S16G_Door_podyezd_steel_intercom_0", "S16G_Door_podyezd_steel_intercom_1",
          "Door_Entrance_Skin_CCBY"):
    a = by.get(n)
    if not a: continue
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        L("nocol entrance skin %s loc=%s" % (n, loc_xyz(a)))
        res["fixed"].append(["nocol_entrance_skin", n, loc_xyz(a)])
    except Exception as ex:
        L("nocol %s %s" % (n, ex))

# fridge/bath Hit query-only if present
for dn in ("S10_Fridge_Door", "S9_Door_Bathroom"):
    a = by.get(dn)
    if not a: continue
    try:
        a.set_actor_enable_collision(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            if re.search(r"Hit|Leaf", c.get_name(), re.I):
                try:
                    c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                    L("query_only %s.%s" % (dn, c.get_name()))
                    res["fixed"].append(["query_only", dn, c.get_name()])
                except Exception as ex:
                    L("qo fail %s %s" % (dn, ex))
    except Exception as ex:
        L("door quick %s %s" % (dn, ex))

# ----- 9. Upright flipped S16G cars; move passat out of the Matiz lane -----
# Do NOT touch wheels, shop cars, graffiti, or already-upright S15 cars.
for a in actors:
    n = lab(a)
    if not n.startswith("S16G_Car_"):
        continue
    rot = rot_pyr(a) or [0, 0, 0]
    loc = loc_xyz(a) or [0, 0, 0]
    if abs(rot[0]) <= 60 and abs(rot[2]) <= 60:
        continue
    new_yaw = rot[1]
    # if pitch was ±90 the 'yaw' may be meaningless; keep it anyway
    move_to(a, [loc[0], loc[1], 69.0], rot=(0, new_yaw, 0), why="upright_flipped_s16g_car")
    sit_zmin(a, 5.0, "car_on_ground")
    res["fixed"].append(["upright", n, loc, rot])

passat = by.get("S16G_Car_passat_b3style")
if passat:
    loc = loc_xyz(passat)
    L("passat after upright loc=%s rot=%s zmin=%s" % (loc, rot_pyr(passat), bounds3(passat)[2]))
    # keep it well clear of Matiz (~2500,-3420) and the test lane (2000-3600, -4000..-3200)
    if loc and (loc[0] >= 1600 and -4000 <= loc[1] <= -3000):
        move_to(passat, [1400.0, -2000.0, 69.0], rot=(0, 90, 0), why="passat_out_of_matiz_lane")
        sit_zmin(passat, 5.0, "passat_ground")

# ----- save -----
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        eal.save_asset(p)
        res["saved"].append(p)
        L("save_asset %s" % p)
    except Exception as ex:
        L("save_asset fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE hidden=%d moved=%d fixed=%d" % (len(res["hidden"]), len(res["moved"]), len(res["fixed"])))
path = os.path.join(OUT, "s16k6_fixb.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
