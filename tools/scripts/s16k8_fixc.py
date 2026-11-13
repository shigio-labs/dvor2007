# -*- coding: utf-8 -*-
"""s16k8_fixc: CollisionResponse enum for leaf Pawn-ignore;
reassemble VAZ2104 parts; hide S15 duplicates stacked on S16G cars."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "pawn_ignore": [], "hidden": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8C " + s)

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

def loc_xyz(a):
    try:
        v = a.get_actor_location()
        return [round(float(v.x), 2), round(float(v.y), 2), round(float(v.z), 2)]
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

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

cr_names = [x for x in dir(U.CollisionResponse) if x[0] != "_"]
L("CollisionResponse: %s" % cr_names)

def find_enum(enum, *cands):
    names = {x.lower(): x for x in dir(enum) if x[0] != "_"}
    for c in cands:
        for k, v in names.items():
            if c.lower() == k or c.lower() in k:
                return getattr(enum, v)
    return None

ch_pawn = U.CollisionChannel.ECC_PAWN
ch_vis = U.CollisionChannel.ECC_VISIBILITY
ch_cam = U.CollisionChannel.ECC_CAMERA
rsp_ign = find_enum(U.CollisionResponse, "ECR_IGNORE", "IGNORE", "Ignore")
rsp_blk = find_enum(U.CollisionResponse, "ECR_BLOCK", "BLOCK", "Block")
L("rsp_ign=%s rsp_blk=%s" % (rsp_ign, rsp_blk))

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]

# leaf pawn ignore
for a in actors:
    if lab(a) != "Door_Entrance":
        continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if not re.search(r"Leaf|Hit", c.get_name(), re.I):
            continue
        dirty(a)
        rec = {"comp": c.get_name()}
        try:
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception as ex:
            rec["en_err"] = str(ex)
        try:
            if rsp_ign is not None:
                c.set_collision_response_to_channel(ch_pawn, rsp_ign)
                rec["pawn"] = "ignore"
            if rsp_blk is not None:
                c.set_collision_response_to_channel(ch_vis, rsp_blk)
                rec["vis"] = "block"
            if rsp_ign is not None:
                c.set_collision_response_to_channel(ch_cam, rsp_ign)
            rec["ok"] = True
        except Exception as ex:
            rec["ok"] = False
            rec["err"] = str(ex)
        try:
            rec["col"] = str(c.get_collision_enabled())
        except Exception:
            pass
        dirty(a)
        res["pawn_ignore"].append(rec)
        L("pawn_ignore Leaf %s" % rec)

# VAZ2104 reassemble: body loc z should stay -12.9 (zmin=5). All parts share that actor loc z.
# Original parts loc was [3290, -2627.04, 92]; apply same dz -104.9 -> z=-12.9
BODY_Z = -12.9
for a in actors:
    n = lab(a)
    if not n.startswith("S15_Car_VAZ2104"):
        continue
    dirty(a)
    loc = a.get_actor_location()
    old = loc_xyz(a)
    a.set_actor_location(U.Vector(3290.0, -2627.04, BODY_Z), False, True)
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    L("vaz2104 align %s %s -> %s zmin=%s zmax=%s" % (n, old, loc_xyz(a), zmin, zmax))
    res["moved"].append([n, old, loc_xyz(a), zmin, zmax])

# Hide S15 leftovers that stack on S16G replacements at the same parking slot
HIDE = [
    "S15_Car_W124",           # under/on S16G_Car_sedan_w124style at 350,-3420
    "S15_Car_Gaz24",          # body already sat; S16G volga is the intended mesh
    "S15_Car_Gaz24_wheels",
]
# if two S16G volgas exist at same slot, hide the second after first is kept
volgas = [a for a in actors if lab(a) == "S16G_Car_gaz24_volga"]
L("volga count %d" % len(volgas))
if len(volgas) > 1:
    # hide all but the first
    for a in volgas[1:]:
        HIDE.append(id(a))  # can't append label only
        # mark uniquely via object
        a.set_actor_label  # no, just hide now
        dirty(a)
        try:
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_hidden_in_game(True, False)
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception:
                    pass
        except Exception as ex:
            L("hide dup volga fail %s" % ex)
        dirty(a)
        res["hidden"].append(["dup_S16G_Car_gaz24_volga", loc_xyz(a)])
        L("hide dup S16G_Car_gaz24_volga loc=%s" % loc_xyz(a))

for a in actors:
    n = lab(a)
    if n not in ("S15_Car_W124", "S15_Car_Gaz24", "S15_Car_Gaz24_wheels"):
        continue
    dirty(a)
    try:
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_hidden_in_game(True, False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                pass
        dirty(a)
        res["hidden"].append([n, loc_xyz(a)])
        L("hide %s loc=%s" % (n, loc_xyz(a)))
    except Exception as ex:
        L("hide fail %s %s" % (n, ex))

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

L("DONE pawn=%s hidden=%d moved=%d" % (res["pawn_ignore"], len(res["hidden"]), len(res["moved"])))
path = os.path.join(OUT, "s16k8_fixc.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
