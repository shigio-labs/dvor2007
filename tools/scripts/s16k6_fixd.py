# -*- coding: utf-8 -*-
"""s16k6_fixd: keep the south-wall sideboard off the Door_Room path (waypoint 680,-4870),
restore TV base rotation, lower the hall mirror, sit the floating gaz24."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "hidden": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6D " + s)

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

def place(a, loc, pitch=None, yaw=None, roll=None, why=""):
    old, oldr = loc_xyz(a), rot_pyr(a)
    if pitch is None:
        r = oldr or [0, 0, 0]
        pitch, yaw, roll = r[0], r[1], r[2]
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll), False, True)
    L("place %s %s/%s -> %s/%s %s zmin=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], why))
    res["moved"].append([why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a)])

def sit_zmin(a, floor_z, why):
    o, e, zmin, zmax = bounds3(a)
    if zmin is None: return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5: return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, True)
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds3(a)[2], why))

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        res["hidden"].append([why, lab(a), loc_xyz(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
dups = {}
for a in actors:
    n = lab(a)
    by[n] = a
    dups.setdefault(n, []).append(a)
L("actors=%d" % len(actors))
FLOOR_Z = 658.0
ch = by.get("S16K_Mesh_Chair")
if ch:
    zmin = bounds3(ch)[2]
    if zmin is not None:
        FLOOR_Z = float(zmin)
L("FLOOR_Z=%.1f" % FLOOR_Z)

# Sideboard off the Door_Room path (route waypoint 680,-4870). SW corner, left of the door.
# Wall at y~-4880, ext.y=25 -> loc.y=-4855 puts the back on the wall.
# Width ext.x=42 -> at x=500 occupies 458-542, door at ~680 stays clear.
sb = by.get("S16K_Mesh_Sideboard")
if sb:
    L("sideboard before %s %s %s" % (loc_xyz(sb), rot_pyr(sb), bounds3(sb)[1:]))
    place(sb, [500.0, -4855.0, 718.0], pitch=90, yaw=0, roll=0, why="sideboard_left_of_room_door")
    sit_zmin(sb, FLOOR_Z, "sideboard_on_floor")
    o, e, zmin, zmax = bounds3(sb)
    sb_top = zmax if zmax else FLOOR_Z + 120
    sloc = loc_xyz(sb)
    L("sideboard after %s %s ext=%s zmin=%s zmax=%s" % (sloc, rot_pyr(sb), e, zmin, zmax))

    tv = by.get("TV_OnDresser")
    if tv and sloc:
        # original sitting-on-base rotation (0,90,0), facing +Y into the room
        place(tv, [sloc[0], sloc[1] + 4, sb_top + 30], pitch=0, yaw=90, roll=0, why="tv_base_on_sideboard")
        sit_zmin(tv, sb_top, "tv_on_sideboard_top")
        L("tv after %s %s %s" % (loc_xyz(tv), rot_pyr(tv), bounds3(tv)[1:]))

    for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
        a = by.get(n)
        if not a or not sloc: continue
        dx = (-18, 0, 18)[i]
        loc = a.get_actor_location()
        a.set_actor_location(U.Vector(sloc[0] + dx, sloc[1] + 6, sb_top + 20), False, True)
        sit_zmin(a, sb_top, "stack_on_sideboard")

# Lower hall mirror so its center is around eye height (~160cm => z~818)
mir = by.get("S16K_Mesh_HallMirror")
if mir:
    L("mirror before %s %s %s" % (loc_xyz(mir), rot_pyr(mir), bounds3(mir)[1:]))
    # pivot is at the bottom (zmin=loc.z). Target zmin=770 (center ~814).
    r = rot_pyr(mir) or [0, 90, 0]
    place(mir, [404.0, -4980.0, 770.0], pitch=r[0], yaw=r[1], roll=r[2], why="mirror_eye_height")
    L("mirror after %s %s %s" % (loc_xyz(mir), rot_pyr(mir), bounds3(mir)[1:]))

# Floating S16G_Car_gaz24_volga (zmin=92). Sit to ground. Hide exact duplicates.
gaz_list = dups.get("S16G_Car_gaz24_volga", [])
L("gaz24 count=%d" % len(gaz_list))
seen = set()
for i, a in enumerate(gaz_list):
    loc = tuple(loc_xyz(a) or [])
    rot = tuple(rot_pyr(a) or [])
    L("gaz24[%d] %s %s zmin=%s" % (i, loc, rot, bounds3(a)[2]))
    key = (loc, rot)
    if key in seen:
        hide_actor(a, "duplicate_gaz24_volga")
        continue
    seen.add(key)
    sit_zmin(a, 5.0, "gaz24_on_ground")
    L("gaz24 sat %s %s zmin=%s" % (loc_xyz(a), rot_pyr(a), bounds3(a)[2]))

s15 = by.get("S15_Car_Gaz24")
if s15:
    L("S15_Car_Gaz24 left alone loc=%s rot=%s zmin=%s" % (loc_xyz(s15), rot_pyr(s15), bounds3(s15)[2]))

# log finals
for n in ("S16K_Mesh_Sideboard", "TV_OnDresser", "S16K_Mesh_HallMirror",
          "S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels",
          "S16G_Car_gaz24_volga", "S16G_Car_sedan_w124style", "S16G_Car_passat_b3style",
          "Door_Entrance", "Door_Room"):
    a = by.get(n)
    if a:
        L("final %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
            n, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3]))

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        eal.save_asset(p); res["saved"].append(p); L("save_asset %s" % p)
    except Exception as ex:
        L("save_asset fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE moved=%d hidden=%d" % (len(res["moved"]), len(res["hidden"])))
path = os.path.join(OUT, "s16k6_fixd.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
