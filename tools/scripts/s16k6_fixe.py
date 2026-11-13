# -*- coding: utf-8 -*-
"""s16k6_fixe: re-apply fixc/fixd transforms with actor.modify() so L_Flat / L_Courtyard actually save.
Also probe Door_Entrance components and hide stray gaz24 duplicates."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "hidden": [], "saved": [], "door": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K6E " + s)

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
    try:
        a.modify()
    except Exception as ex:
        L("modify fail %s %s" % (lab(a), ex))
    try:
        pkg = a.get_outermost()
        if pkg:
            try:
                pkg.mark_package_dirty()
            except Exception:
                try:
                    pkg.set_dirty_flag(True)
                except Exception:
                    pass
    except Exception:
        pass
    try:
        # also dirty the owning level
        lv = a.get_level() if hasattr(a, "get_level") else None
        if lv:
            lv.modify()
    except Exception:
        pass

def place(a, loc, pitch=0, yaw=0, roll=0, why=""):
    dirty(a)
    old, oldr = loc_xyz(a), rot_pyr(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll), False, True)
    dirty(a)
    L("place %s %s/%s -> %s/%s ext=%s zmin=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], why))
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

# ----- Sideboard standing, SW corner, left of Door_Room (744.5,-4928) -----
sb = by.get("S16K_Mesh_Sideboard")
if sb:
    place(sb, [500.0, -4855.0, 718.0], pitch=90, yaw=0, roll=0, why="sideboard_left_of_room_door")
    sit_zmin(sb, FLOOR_Z, "sideboard_on_floor")
    o, e, zmin, zmax = bounds3(sb)
    sb_top = zmax if zmax else FLOOR_Z + 120
    sloc = loc_xyz(sb)
    L("sideboard after %s %s ext=%s zmin=%s zmax=%s" % (sloc, rot_pyr(sb), e, zmin, zmax))
    tv = by.get("TV_OnDresser")
    if tv and sloc:
        place(tv, [sloc[0], sloc[1] + 4, sb_top + 30], pitch=0, yaw=90, roll=0, why="tv_base_on_sideboard")
        sit_zmin(tv, sb_top, "tv_on_sideboard_top")
    for i, n in enumerate(("S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels")):
        a = by.get(n)
        if not a or not sloc: continue
        dx = (-18, 0, 18)[i]
        dirty(a)
        a.set_actor_location(U.Vector(sloc[0] + dx, sloc[1] + 6, sb_top + 20), False, True)
        sit_zmin(a, sb_top, "stack_on_sideboard")

# ----- Hall mirror: thin in X on the west wall, eye height -----
mir = by.get("S16K_Mesh_HallMirror")
if mir:
    place(mir, [404.0, -4980.0, 770.0], pitch=0, yaw=90, roll=0, why="mirror_on_hall_wall")
    L("mirror after %s %s %s" % (loc_xyz(mir), rot_pyr(mir), bounds3(mir)[1:]))

# ----- Upright all flipped S16G cars; park passat -----
for a in actors:
    n = lab(a)
    if not n.startswith("S16G_Car_"):
        continue
    rot = rot_pyr(a) or [0, 0, 0]
    loc = loc_xyz(a) or [0, 0, 0]
    o, e, zmin, zmax = bounds3(a)
    L("car before %s loc=%s rot=%s ext=%s zmin=%s" % (n, loc, rot, e, zmin))
    if abs(rot[0]) > 20 or abs(rot[2]) > 20:
        yaw = rot[1]
        # if currently pitched ±90, yaw may be meaningless; keep 0 unless it was a roll-180 (yaw 180)
        if abs(rot[0]) > 60:
            yaw = 0 if abs(rot[1]) < 20 else rot[1]
        place(a, [loc[0], loc[1], 80.0], pitch=0, yaw=yaw, roll=0, why="upright_s16g_car")
        sit_zmin(a, 5.0, "car_on_ground")

passat = by.get("S16G_Car_passat_b3style")
if passat:
    place(passat, [1400.0, -2000.0, 80.0], pitch=0, yaw=90, roll=0, why="passat_out_of_matiz_lane")
    sit_zmin(passat, 5.0, "passat_ground")

# Hide S16G gaz24 volga duplicates that sit on top of S15_Car_Gaz24; sit S15 (it was floating zmin=120)
for a in dups.get("S16G_Car_gaz24_volga", []):
    hide_actor(a, "duplicate_of_S15_Car_Gaz24")
s15 = by.get("S15_Car_Gaz24")
if s15:
    L("S15_Car_Gaz24 before %s %s zmin=%s" % (loc_xyz(s15), rot_pyr(s15), bounds3(s15)[2]))
    sit_zmin(s15, 5.0, "S15_Gaz24_on_ground")
    L("S15_Car_Gaz24 after %s %s zmin=%s" % (loc_xyz(s15), rot_pyr(s15), bounds3(s15)[2]))

# ----- Door_Entrance probe -----
ent = by.get("Door_Entrance")
if ent:
    L("Door_Entrance actor loc=%s rot=%s ext=%s zmin=%s zmax=%s hidden=%s col=%s" % (
        loc_xyz(ent), rot_pyr(ent), bounds3(ent)[1], bounds3(ent)[2], bounds3(ent)[3],
        ent.is_hidden(), getattr(ent, "get_actor_enable_collision", lambda: "?")()))
    try:
        for c in ent.get_components_by_class(U.SceneComponent):
            cn = c.get_name()
            try:
                wl = xyz(c.get_world_location())
            except Exception:
                wl = None
            try:
                wr = c.get_world_rotation()
                wrv = [round(wr.pitch,1), round(wr.yaw,1), round(wr.roll,1)]
            except Exception:
                wrv = None
            zb = None
            col = None
            hid = None
            try:
                if isinstance(c, U.PrimitiveComponent) or c.get_class().get_name().endswith("Component"):
                    try:
                        origin, ext = c.get_local_bounds() if hasattr(c, "get_local_bounds") else (None, None)
                    except Exception:
                        origin, ext = None, None
                    try:
                        box = c.bounds
                        # FBoxSphereBounds
                        o, e = box.origin, box.box_extent
                        zb = [xyz(o), xyz(e), round(o.z-e.z,1), round(o.z+e.z,1)]
                    except Exception as ex:
                        zb = str(ex)[:80]
                    try:
                        col = str(c.get_collision_enabled())
                    except Exception:
                        pass
                    try:
                        hid = c.is_visible() if hasattr(c, "is_visible") else None
                    except Exception:
                        pass
            except Exception:
                pass
            line = "  comp %s world=%s rot=%s bounds=%s col=%s vis=%s" % (cn, wl, wrv, zb, col, hid)
            L(line)
            res["door"].append(line)
    except Exception as ex:
        L("door probe %s" % ex)
    # Re-assert Leaf collision in case P save is fine but we want to log it
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        cn = c.get_name()
        if re.search(r"Leaf|Hit", cn, re.I):
            dirty(ent)
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                L("reassert %s col=%s" % (cn, c.get_collision_enabled()))
            except Exception as ex:
                L("reassert fail %s %s" % (cn, ex))

for n in ("S16G_Door_podyezd_steel_intercom_0", "S16G_Door_podyezd_steel_intercom_1",
          "Door_Entrance_Skin_CCBY"):
    a = by.get(n)
    if not a: continue
    L("skin %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
        n, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3]))
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            L("  skincomp %s col=%s" % (c.get_name(), c.get_collision_enabled()))
    except Exception as ex:
        L("skin probe %s %s" % (n, ex))

# ----- final verify -----
for a in actors:
    n = lab(a)
    if n.startswith("S16G_Car_"):
        rot = rot_pyr(a) or [0, 0, 0]
        zmin = bounds3(a)[2]
        flag = ""
        if abs(rot[0]) > 20 or abs(rot[2]) > 20:
            flag += " STILL_FLIPPED"
        if zmin is not None and (zmin < -20 or zmin > 80):
            flag += " ZMIN_BAD"
        L("car after %s loc=%s rot=%s ext=%s zmin=%s%s" % (
            n, loc_xyz(a), rot, bounds3(a)[1], zmin, flag))

for n in ("S16K_Mesh_Sideboard", "TV_OnDresser", "S16K_Mesh_HallMirror",
          "S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels",
          "S15_Car_Gaz24", "Door_Room"):
    a = by.get(n)
    if a:
        L("final %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (
            n, loc_xyz(a), rot_pyr(a), bounds3(a)[1], bounds3(a)[2], bounds3(a)[3]))

# mark map assets dirty explicitly
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try:
                asset.modify()
            except Exception as ex:
                L("asset.modify %s %s" % (p, ex))
    except Exception as ex:
        L("load_asset %s %s" % (p, ex))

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
try:
    U.EditorAssetLibrary.save_directory("/Game/Dvor2007/Maps")
    L("save_directory Maps")
except Exception as ex:
    L("save_directory %s" % ex)

L("DONE moved=%d hidden=%d" % (len(res["moved"]), len(res["hidden"])))
path = os.path.join(OUT, "s16k6_fixe.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
