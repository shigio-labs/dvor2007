# -*- coding: utf-8 -*-
"""s16k6_fixh: upright the chair, move sideboard off the bed onto the east wall,
reorient Door_Entrance so it faces the lobby (thin in Y, wide in X)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6H " + s)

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

def try_rots(a, loc, cands, score_fn, why):
    bests, bestpr = -1e18, None
    for pr in cands:
        dirty(a)
        a.set_actor_location_and_rotation(
            U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            R(pr[0], pr[1], pr[2]), False, True)
        o, e, zmin, zmax = bounds3(a)
        if not e: continue
        s = score_fn(e, zmin, zmax)
        L("  try %s %s ext=%s zmin=%s zmax=%s score=%.1f" % (lab(a), pr, e, zmin, zmax, s))
        if s > bests:
            bests, bestpr = s, pr
    if bestpr is None:
        return None
    dirty(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(bestpr[0], bestpr[1], bestpr[2]), False, True)
    dirty(a)
    L("  chose %s for %s score=%.1f now %s" % (bestpr, lab(a), bests, rot_pyr(a)))
    return bestpr

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in actors}
FLOOR_Z = 658.0
ch = by.get("S16K_Mesh_Chair")
if ch:
    zmin = bounds3(ch)[2]
    # don't trust current zmin if the chair is flipped; keep 658 as the known floor
L("FLOOR_Z=%.1f actors=%d" % (FLOOR_Z, len(actors)))

# ----- Chair: currently [0,180,180] visually upside-down. Face the desk (+Y). -----
if ch:
    L("chair before %s %s %s" % (loc_xyz(ch), rot_pyr(ch), bounds3(ch)[1:]))
    # keep XY, zero pitch/roll, yaw 90 faces +Y (desk is north of the chair)
    place(ch, [700.0, -4620.0, 750.0], pitch=0, yaw=90, roll=0, why="chair_upright_face_desk")
    sit_zmin(ch, FLOOR_Z, "chair_on_floor")
    L("chair after %s %s %s" % (loc_xyz(ch), rot_pyr(ch), bounds3(ch)[1:]))

# ----- Sideboard off the bed, onto the east wall, facing into the room -----
sb = by.get("S16K_Mesh_Sideboard")
if sb:
    L("sideboard before %s %s %s" % (loc_xyz(sb), rot_pyr(sb), bounds3(sb)[1:]))
    # east wall x=900, depth along X (yaw 90): ext becomes [25,42,60], back at 900-25=875
    place(sb, [875.0, -4760.0, 718.0], pitch=90, yaw=90, roll=0, why="sideboard_east_wall")
    sit_zmin(sb, FLOOR_Z, "sideboard_on_floor")
    o, e, zmin, zmax = bounds3(sb)
    sb_top = zmax if zmax else FLOOR_Z + 120
    sloc = loc_xyz(sb)
    L("sideboard after %s %s ext=%s zmin=%s zmax=%s" % (sloc, rot_pyr(sb), e, zmin, zmax))
    tv = by.get("TV_OnDresser")
    if tv and sloc:
        # face into the room (west, -X): yaw 180 or 0. Keep base rotation (0, 90?); try yaw 180
        place(tv, [sloc[0] - 8, sloc[1], sb_top + 30], pitch=0, yaw=180, roll=0, why="tv_on_sideboard")
        sit_zmin(tv, sb_top, "tv_on_sideboard_top")
    for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
        a = by.get(n)
        if not a or not sloc: continue
        dy = (-18, 0, 18)[i]
        dirty(a)
        a.set_actor_location(U.Vector(sloc[0] - 8, sloc[1] + dy, sb_top + 20), False, True)
        sit_zmin(a, sb_top, "stack_on_sideboard")

# ----- Door_Entrance: face the lobby. Players walk +Y out; door must be thin in Y, wide in X. -----
ent = by.get("Door_Entrance")
if ent:
    loc = loc_xyz(ent) or [470.5, -4508.0, 0.0]
    L("Door_Entrance before %s %s %s" % (loc, rot_pyr(ent), bounds3(ent)[1:]))
    cands = [
        (0, 90, 0), (0, -90, 0), (0, 0, 90), (0, 180, 90),
        (0, 0, 0), (0, 180, 0), (90, 0, 0), (-90, 0, 0),
        (0, 90, 90), (0, -90, 90),
    ]
    def door_score(e, zmin, zmax):
        h = (zmax - zmin) if (zmax is not None and zmin is not None) else 0
        # want wide X, thin Y, tall Z
        return h * 2 + e[0] * 8 - e[1] * 12
    try_rots(ent, [470.5, -4508.0, 80.0], cands, door_score, "entrance_face_lobby")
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
if skin and ent:
    # match the door's rotation; keep the skin in the same opening
    r = rot_pyr(ent) or [0, 90, 0]
    sl = loc_xyz(skin) or [470.5, -4508.0, 0.0]
    # place at the same XY as the door (the previous offset may have been from the old orientation)
    place(skin, [470.5, -4508.0, 80.0], pitch=r[0], yaw=r[1], roll=r[2], why="skin_match_door")
    sit_zmin(skin, 0.0, "skin_on_ground")
    dirty(skin)
    try:
        for c in skin.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    except Exception:
        pass
    dirty(skin)
    L("Skin after %s %s %s" % (loc_xyz(skin), rot_pyr(skin), bounds3(skin)[1:]))

# tiny probe: mid-yard actors near the lime rect (400,-3400 looking +Y)
L("yard probe near 400,-3400:")
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    n = lab(a)
    if (200 <= loc[0] <= 800) and (-3600 <= loc[1] <= -3000) and loc[2] < 400:
        if re.search(r"Goal|Wire|Debug|Box|Cube|Trigger|Billboard|Rect|Volume|Shape|Plane|Frame|Park|Expo", n, re.I):
            L("  CAND %s loc=%s rot=%s ext=%s zmin=%s cls=%s" % (
                n, loc, rot_pyr(a), bounds3(a)[1], bounds3(a)[2], a.get_class().get_name()))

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

L("DONE moved=%d" % len(res["moved"]))
path = os.path.join(OUT, "s16k6_fixh.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
