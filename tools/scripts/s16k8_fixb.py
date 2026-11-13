# -*- coding: utf-8 -*-
"""s16k8_fixb: fix Pawn-ignore API, sit floating parked cars, nocol leftover door planes."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "channels": [], "pawn_ignore": [], "nocol": [], "sat": [], "cars": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8B " + s)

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

def hid(a):
    try:
        if a.is_hidden_ed():
            return True
    except Exception:
        pass
    try:
        if a.is_actor_hidden_in_game():
            return True
    except Exception:
        pass
    return False

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

# ---- discover collision / trace enums ----
ch_names = [x for x in dir(U.CollisionChannel) if x[0] != "_" and x[:2] != "__"]
L("CollisionChannel: %s" % ch_names)
res["channels"] = ch_names
try:
    tq = [x for x in dir(U.TraceTypeQuery) if x[0] != "_"]
    L("TraceTypeQuery: %s" % tq)
except Exception as ex:
    L("TraceTypeQuery %s" % ex)

def find_channel(*cands):
    names = {x.lower(): x for x in ch_names}
    for c in cands:
        if c.lower() in names:
            return getattr(U.CollisionChannel, names[c.lower()])
        # loose
        for k, v in names.items():
            if c.lower() in k:
                return getattr(U.CollisionChannel, v)
    return None

ch_pawn = find_channel("PAWN", "ECC_PAWN", "Pawn")
ch_vis = find_channel("VISIBILITY", "ECC_VISIBILITY", "Visibility")
ch_cam = find_channel("CAMERA", "ECC_CAMERA", "Camera")
L("ch_pawn=%s ch_vis=%s ch_cam=%s" % (ch_pawn, ch_vis, ch_cam))

def pawn_ignore_keep_vis(c, why, owner):
    dirty(owner)
    rec = {"owner": lab(owner), "comp": c.get_name(), "why": why}
    try:
        c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
    except Exception as ex:
        rec["enable_err"] = str(ex)
    ok = False
    if ch_pawn is not None:
        try:
            c.set_collision_response_to_channel(ch_pawn, U.CollisionResponse.IGNORE)
            ok = True
        except Exception as ex:
            rec["pawn_err"] = str(ex)
    if ch_vis is not None:
        try:
            c.set_collision_response_to_channel(ch_vis, U.CollisionResponse.BLOCK)
        except Exception as ex:
            rec["vis_err"] = str(ex)
    if ch_cam is not None:
        try:
            c.set_collision_response_to_channel(ch_cam, U.CollisionResponse.IGNORE)
        except Exception:
            pass
    if not ok:
        # last resort: ignore all, then re-block visibility
        try:
            c.set_collision_response_to_all_channels(U.CollisionResponse.IGNORE)
            if ch_vis is not None:
                c.set_collision_response_to_channel(ch_vis, U.CollisionResponse.BLOCK)
            ok = True
            rec["via"] = "all_ignore_then_vis_block"
        except Exception as ex:
            rec["all_err"] = str(ex)
    rec["ok"] = ok
    try:
        rec["col"] = str(c.get_collision_enabled())
    except Exception:
        pass
    dirty(owner)
    res["pawn_ignore"].append(rec)
    L("pawn_ignore %s.%s ok=%s %s" % (lab(owner), c.get_name(), ok, rec))

def nocol_actor(a, why):
    dirty(a)
    try:
        a.set_actor_enable_collision(False)
    except Exception:
        pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                if ch_pawn is not None:
                    c.set_collision_response_to_channel(ch_pawn, U.CollisionResponse.IGNORE)
            except Exception:
                pass
    except Exception as ex:
        L("nocol fail %s %s" % (lab(a), ex))
    dirty(a)
    res["nocol"].append([why, lab(a), loc_xyz(a)])
    L("nocol %s (%s)" % (lab(a), why))

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors %d" % len(actors))

# Door leaf
for a in actors:
    if lab(a) != "Door_Entrance":
        continue
    L("Door_Entrance loc=%s rot=%s" % (loc_xyz(a), rot_pyr(a)))
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if re.search(r"Leaf|Hit", c.get_name(), re.I):
            pawn_ignore_keep_vis(c, "entrance_leaf_pawn_ignore", a)

# leftover thin decal planes with physics in the doorway
for a in actors:
    n = lab(a)
    if re.match(r"S16H_PodDecal_", n):
        nocol_actor(a, "pod_decal_plane_physics")

# ---------------- sit floating parked cars ----------------
# Yard asphalt under the parking rows is ~z=0..6 (already-sat S16G bodies have zmin=5).
YARD_ZMIN = 5.0
car_re = re.compile(
    r"^(S15_Car_|S16G_Car_|S14_DrivableCar_|Car_Parked_|Car_LuAZ)", re.I)
# skip graffiti / shop-kit / wheels-only handled specially
skip_re = re.compile(r"Graf_|_Lamp|_Plate|_Bumper|_Cabin|_Glass|_Wheel|Shop_Brown", re.I)

# group VAZ2104 parts with the body
for a in actors:
    n = lab(a)
    if not car_re.search(n):
        continue
    if skip_re.search(n) and not re.search(r"_wheels$", n):
        continue
    loc = loc_xyz(a) or [0, 0, 0]
    if loc[2] > 400:
        continue
    o, e, zmin, zmax = bounds3(a)
    rec = {"lb": n, "cls": cls(a), "loc": loc, "rot": rot_pyr(a), "ext": e,
           "zmin": zmin, "zmax": zmax, "hidden": hid(a)}
    # Matiz: bounds are bogus (ext 1010, zmin -820). Leave it; loc z=135 is the body origin.
    if "Matiz" in n or (e and max(e) > 400):
        rec["note"] = "skip_bad_bounds"
        res["cars"].append(rec)
        L("CAR skip bounds %s loc=%s zmin=%s ext=%s hid=%s" % (n, loc, zmin, e, rec["hidden"]))
        continue
    # already on ground
    if zmin is None:
        continue
    rec["gap_vs_5"] = round(zmin - YARD_ZMIN, 2)
    res["cars"].append(rec)
    L("CAR %s loc=%s zmin=%s gap_vs_5=%s hid=%s rot=%s" % (
        n, loc, zmin, rec["gap_vs_5"], rec["hidden"], rec["rot"]))

    if rec["hidden"]:
        continue
    # sit if floating 3cm+ above the 5cm yard reference
    if zmin >= YARD_ZMIN + 3.0:
        dz = YARD_ZMIN - zmin
        dirty(a)
        p = a.get_actor_location()
        a.set_actor_location(U.Vector(p.x, p.y, p.z + dz), False, True)
        dirty(a)
        nz = bounds3(a)[2]
        L("sit %s zmin %.1f -> %.1f dz=%.1f loc=%s" % (n, zmin, nz, dz, loc_xyz(a)))
        res["sat"].append({"lb": n, "old_zmin": zmin, "new_zmin": nz, "dz": dz, "new_loc": loc_xyz(a)})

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

L("DONE pawn=%d nocol=%d sat=%d" % (len(res["pawn_ignore"]), len(res["nocol"]), len(res["sat"])))
path = os.path.join(OUT, "s16k8_fixb.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
