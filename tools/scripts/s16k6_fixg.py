# -*- coding: utf-8 -*-
"""s16k6_fixg: upright Door_Entrance + Skin_CCBY (they hang underground), nocol+hide steel skins that steal E."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "hidden": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6G " + s)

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

def R(pitch=0, yaw=0, roll=0):
    return U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll))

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

def place(a, loc, pitch=0, yaw=0, roll=0, why=""):
    dirty(a)
    old, oldr = loc_xyz(a), rot_pyr(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll), False, True)
    dirty(a)
    L("place %s %s/%s -> %s/%s ext=%s zmin=%s zmax=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3], why))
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

def nocol(a, why, hide=False):
    dirty(a)
    if hide:
        try: a.set_actor_hidden_in_game(True)
        except Exception: pass
    try: a.set_actor_enable_collision(False if hide else a.get_actor_enable_collision())
    except Exception: pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                if hide:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
            except Exception:
                pass
    except Exception as ex:
        L("nocol comps %s %s" % (lab(a), ex))
    dirty(a)
    if hide:
        res["hidden"].append([why, lab(a), loc_xyz(a)])
        L("hide+nocol %s (%s)" % (lab(a), why))
    else:
        L("nocol %s (%s)" % (lab(a), why))

def leaf_info(a):
    for c in a.get_components_by_class(U.PrimitiveComponent):
        cn = c.get_name()
        try: wl = xyz(c.get_world_location())
        except Exception: wl = None
        try: col = str(c.get_collision_enabled())
        except Exception: col = "?"
        L("  %s.%s world=%s col=%s" % (lab(a), cn, wl, col))

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in actors}

ent = by.get("Door_Entrance")
if ent:
    L("Door_Entrance before loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        loc_xyz(ent), rot_pyr(ent), bounds3(ent)[1], bounds3(ent)[2], bounds3(ent)[3]))
    leaf_info(ent)
    loc = loc_xyz(ent) or [470.5, -4508.0, 0.0]
    # keep yaw 180 (facing), drop the roll-180 flip and the 10deg pitch
    place(ent, [loc[0], loc[1], 80.0], pitch=0, yaw=180, roll=0, why="entrance_upright")
    sit_zmin(ent, 0.0, "entrance_on_ground")
    # reassert Leaf collision
    dirty(ent)
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        if re.search(r"Leaf|Hit", c.get_name(), re.I):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                L("Leaf col=%s" % c.get_collision_enabled())
            except Exception as ex:
                L("Leaf col fail %s" % ex)
    dirty(ent)
    L("Door_Entrance after loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        loc_xyz(ent), rot_pyr(ent), bounds3(ent)[1], bounds3(ent)[2], bounds3(ent)[3]))
    leaf_info(ent)
else:
    L("MISSING Door_Entrance")

skin = by.get("Door_Entrance_Skin_CCBY")
if skin:
    L("Skin_CCBY before loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        loc_xyz(skin), rot_pyr(skin), bounds3(skin)[1], bounds3(skin)[2], bounds3(skin)[3]))
    loc = loc_xyz(skin) or [470.8, -4442.45, 1.72]
    place(skin, [loc[0], loc[1], 80.0], pitch=0, yaw=180, roll=0, why="entrance_skin_upright")
    sit_zmin(skin, 0.0, "entrance_skin_on_ground")
    nocol(skin, "visual_skin_must_not_steal_trace", hide=False)
    L("Skin_CCBY after loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        loc_xyz(skin), rot_pyr(skin), bounds3(skin)[1], bounds3(skin)[2], bounds3(skin)[3]))

for n in ("S16G_Door_podyezd_steel_intercom_0", "S16G_Door_podyezd_steel_intercom_1"):
    a = by.get(n)
    if not a: continue
    L("steel before %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        n, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3]))
    nocol(a, "steel_skin_steals_entrance_E", hide=True)

eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try: asset.modify()
            except Exception: pass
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
        L("save_asset fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE moved=%d hidden=%d" % (len(res["moved"]), len(res["hidden"])))
path = os.path.join(OUT, "s16k6_fixg.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
