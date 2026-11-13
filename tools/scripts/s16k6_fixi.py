# -*- coding: utf-8 -*-
"""s16k6_fixi: Door_Entrance must be tall (~2.2m), wide in X, thin in Y. fixh picked a 1m-tall sideways door."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6I " + s)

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

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in actors}

# (0, 90, 0): ext [49.5, 5.3, 109.5] = 99cm wide in X, 11cm thin in Y, 219cm tall. Correct.
ent = by.get("Door_Entrance")
if ent:
    L("before %s %s %s" % (loc_xyz(ent), rot_pyr(ent), bounds3(ent)[1:]))
    place(ent, [470.5, -4508.0, 80.0], pitch=0, yaw=90, roll=0, why="entrance_tall_face_lobby")
    sit_zmin(ent, 0.0, "entrance_on_ground")
    dirty(ent)
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        if re.search(r"Leaf|Hit", c.get_name(), re.I):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                L("Leaf col=%s world=%s" % (c.get_collision_enabled(), xyz(c.get_world_location())))
            except Exception as ex:
                L("Leaf %s" % ex)
    dirty(ent)
    L("Door_Entrance after %s %s %s" % (loc_xyz(ent), rot_pyr(ent), bounds3(ent)[1:]))

skin = by.get("Door_Entrance_Skin_CCBY")
if skin:
    place(skin, [470.5, -4508.0, 80.0], pitch=0, yaw=90, roll=0, why="skin_match_tall_door")
    sit_zmin(skin, 0.0, "skin_on_ground")
    dirty(skin)
    try:
        for c in skin.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    except Exception:
        pass
    dirty(skin)
    L("Skin after %s %s %s" % (loc_xyz(skin), rot_pyr(skin), bounds3(skin)[1:]))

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
        L("save fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE")
path = os.path.join(OUT, "s16k6_fixi.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
