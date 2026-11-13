# -*- coding: utf-8 -*-
"""s16k6_fixc: finish rotations that fixb got wrong (UE 5.8 Rotator positional is roll,pitch,yaw).
Always use keyword Rotator(pitch=,yaw=,roll=) and teleport=True.
"""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "fixed": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6C " + s)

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

def place(a, loc, pitch=0, yaw=0, roll=0, why=""):
    old, oldr = loc_xyz(a), rot_pyr(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll),
        False, True)  # no sweep, teleport
    res["moved"].append([why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a)])
    o, e, zmin, zmax = bounds3(a)
    L("place %s %s/%s -> %s/%s ext=%s zmin=%s zmax=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), e, zmin, zmax, why))

def sit_zmin(a, floor_z, why):
    o, e, zmin, zmax = bounds3(a)
    if zmin is None: return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5: return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, True)
    res["moved"].append([why, lab(a), xyz(loc), loc_xyz(a)])
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds3(a)[2], why))

def try_rots(a, loc, cands, score_fn, why):
    """Try (pitch,yaw,roll) candidates at loc; keep the best by score_fn(ext,zmin,zmax)->float."""
    best, bests, bestpr = None, -1e18, None
    for pr in cands:
        a.set_actor_location_and_rotation(
            U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            R(pr[0], pr[1], pr[2]), False, True)
        o, e, zmin, zmax = bounds3(a)
        if not e: continue
        s = score_fn(e, zmin, zmax)
        L("  try %s %s ext=%s zmin=%s zmax=%s score=%.1f" % (lab(a), pr, e, zmin, zmax, s))
        if s > bests:
            best, bests, bestpr = pr, s, pr
    if bestpr is None:
        L("  no cand for %s" % lab(a)); return None
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(bestpr[0], bestpr[1], bestpr[2]), False, True)
    L("  chose %s for %s score=%.1f now %s" % (bestpr, lab(a), bests, rot_pyr(a)))
    return bestpr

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

# ----- Sideboard: restore standing height (~120), against south wall -----
# fixb zeroed a pitch-90 mesh and laid it down (height ~84).
sb = by.get("S16K_Mesh_Sideboard")
if sb:
    L("sideboard before %s %s %s" % (loc_xyz(sb), rot_pyr(sb), bounds3(sb)[1:]))
    cands = [
        (90, 0, 0), (-90, 0, 0), (90, 90, 0), (-90, 90, 0),
        (90, 180, 0), (-90, 180, 0), (0, 0, 0), (0, 90, 0),
        (0, 0, 90), (0, 180, 90), (180, 0, 0),
    ]
    # prefer tallest (zmax-zmin close to 120), not extremely wide into the room
    def sb_score(e, zmin, zmax):
        h = (zmax - zmin) if (zmax is not None and zmin is not None) else 0
        # depth along Y should stay modest (against the south wall)
        return h * 10 - min(e[1], e[0])  # height wins, prefer not a huge footprint
    try_rots(sb, [600.0, -4870.0, 750.0], cands, sb_score, "sideboard_stand")
    sit_zmin(sb, FLOOR_Z, "sideboard_on_floor")
    o, e, zmin, zmax = bounds3(sb)
    L("sideboard after %s %s ext=%s zmin=%s zmax=%s h=%.1f" % (
        loc_xyz(sb), rot_pyr(sb), e, zmin, zmax, (zmax-zmin) if zmax and zmin else -1))
    sb_top = zmax if zmax else FLOOR_Z + 120
    sloc = loc_xyz(sb)

    tv = by.get("TV_OnDresser")
    if tv and sloc:
        # TV on top, try yaw so it's a wide short box sitting flat
        def tv_score(e, zmin, zmax):
            h = (zmax - zmin) if (zmax is not None and zmin is not None) else 99
            # prefer low height (CRT on its base, not on its side/face)
            return -h * 5 + max(e[0], e[1])
        try_rots(tv, [sloc[0], sloc[1] + 4, sb_top + 20],
                 [(0, 0, 0), (0, 90, 0), (0, 180, 0), (0, -90, 0),
                  (90, 0, 0), (-90, 0, 0), (0, 90, 90)],
                 tv_score, "tv_on_sideboard")
        sit_zmin(tv, sb_top, "tv_on_sideboard_top")

    for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
        a = by.get(n)
        if not a or not sloc: continue
        dx = (-18, 0, 18)[i]
        # keep current rotation (already sensible), just sit on top
        loc = a.get_actor_location()
        a.set_actor_location(U.Vector(sloc[0] + dx, sloc[1] + 6, sb_top + 20), False, True)
        sit_zmin(a, sb_top, "stack_on_sideboard")

# ----- Hall mirror: thin panel on the west hall wall, facing +X into the hall -----
mir = by.get("S16K_Mesh_HallMirror")
if mir:
    L("mirror before %s %s %s" % (loc_xyz(mir), rot_pyr(mir), bounds3(mir)[1:]))
    cands = [
        (0, 90, 0), (0, -90, 0), (-90, 90, 0), (90, 90, 0),
        (-90, 0, 0), (90, 0, 0), (0, 0, 90), (0, 0, -90),
        (-90, 180, 0), (0, 180, 0), (0, 0, 0),
    ]
    def mir_score(e, zmin, zmax):
        # thin in X (mounted on west wall), reasonably wide in Y, hanging (has height)
        h = (zmax - zmin) if (zmax is not None and zmin is not None) else 0
        thin_x = 80 - e[0] * 4  # strongly prefer small ext.x
        return thin_x + h + e[1]
    try_rots(mir, [404.0, -4980.0, 820.0], cands, mir_score, "mirror_on_hall_wall")
    # hang at a sensible height: center around 820, don't sit on floor
    o, e, zmin, zmax = bounds3(mir)
    if zmin is not None and zmin < 720:
        loc = mir.get_actor_location()
        mir.set_actor_location(U.Vector(loc.x, loc.y, loc.z + (780 - zmin)), False, True)
        L("raise mirror zmin -> %s" % (bounds3(mir)[2],))
    L("mirror after %s %s %s" % (loc_xyz(mir), rot_pyr(mir), bounds3(mir)[1:]))

# ----- Flipped S16G cars: force pitch=0 roll=0, sit on ground. Move passat. -----
# Do not touch shop cars / wheels / graffiti.
for a in actors:
    n = lab(a)
    if not n.startswith("S16G_Car_"):
        continue
    rot = rot_pyr(a) or [0, 0, 0]
    loc = loc_xyz(a) or [0, 0, 0]
    o, e, zmin, zmax = bounds3(a)
    L("car before %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (n, loc, rot, e, zmin, zmax))
    yaw = rot[1]
    # if the car is pitched ±90 the recorded yaw may be meaningless; keep xy and zero pitch/roll
    if abs(rot[0]) > 30 or abs(rot[2]) > 30:
        # for a pitch-90 leftover (passat after fixb), don't keep a bogus yaw of 0 if we want 90
        place(a, [loc[0], loc[1], 80.0], pitch=0, yaw=yaw, roll=0, why="upright_s16g_car")
        sit_zmin(a, 5.0, "car_on_ground")
        res["fixed"].append(["upright", n, loc, rot, loc_xyz(a), rot_pyr(a)])

passat = by.get("S16G_Car_passat_b3style")
if passat:
    loc = loc_xyz(passat)
    L("passat mid loc=%s rot=%s zmin=%s" % (loc, rot_pyr(passat), bounds3(passat)[2]))
    # park at 1400,-2000, yaw 90, well clear of Matiz (~2500,-3420) and the 2000-3600 lane
    place(passat, [1400.0, -2000.0, 80.0], pitch=0, yaw=90, roll=0, why="passat_out_of_matiz_lane")
    sit_zmin(passat, 5.0, "passat_ground")
    res["fixed"].append(["passat_parked", loc_xyz(passat), rot_pyr(passat), bounds3(passat)[2:]])

# verify every S16G_Car
for a in actors:
    n = lab(a)
    if not n.startswith("S16G_Car_"):
        continue
    rot = rot_pyr(a)
    o, e, zmin, zmax = bounds3(a)
    flag = ""
    if rot and (abs(rot[0]) > 20 or abs(rot[2]) > 20):
        flag += " STILL_FLIPPED"
    if zmin is not None and (zmin < -20 or zmin > 80):
        flag += " ZMIN_BAD"
    L("car after %s loc=%s rot=%s ext=%s zmin=%s zmax=%s%s" % (
        n, loc_xyz(a), rot, e, zmin, zmax, flag))

# also log sideboard/tv/mirror/skirting final
for n in ("S16K_Mesh_Sideboard", "TV_OnDresser", "S16K_Mesh_HallMirror",
          "S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels",
          "S16K_Mesh_Chair", "S16K_Skirting_0", "S16K_Skirting_4", "S16K_Cornice_4"):
    a = by.get(n)
    if a:
        L("final %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
            n, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3]))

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

L("DONE moved=%d fixed=%d" % (len(res["moved"]), len(res["fixed"])))
path = os.path.join(OUT, "s16k6_fixc.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
