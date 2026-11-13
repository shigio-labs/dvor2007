# -*- coding: utf-8 -*-
"""s16k3_fixb: undo collateral, fix Matiz collision box, force-save all maps."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "restored": [], "kept_nocol": [], "matiz": {}, "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K3B " + s)

def alive(a):
    try:
        if a is None:
            return False
        a.get_actor_location()
        return True
    except Exception:
        return False

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return ""

RESTORE_EXACT = {
    "COL_Bed", "DvorWakeCam", "Bed_Frame", "S9_Bed_Frame", "S10_Bath_JambR",
    "S7_Wire_Switch_up", "S16H_Desk_ScreenPanel",  # screen panel: we HIDE it below, listed so we find it
}
RESTORE_PREFIX = (
    "ERRAND_", "SO_Queue", "SO_Bench", "BUS_Stop", "S16G_ParkSlot",
    "DVOR_COMPACT", "S10_Apt", "S10_FloorSign", "S10_Mailbox_",
    "Block_A_West_", "S12_Block_", "S16_Wire_",
)
KEEP_NOCOL = {
    "S9_Bath_DoorSkin", "K_BathDoor", "K_BathDoor_Handle", "S16G_Door_apt_dermantin_2",
    "S16K_Mesh_ChairLeg",
}
HIDE = {"S16H_Desk_ScreenPanel"}

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")

def restore_vis_col(a, why):
    lb = lab(a)
    try:
        if lb not in HIDE:
            a.set_actor_hidden_in_game(False)
            try:
                a.set_is_temporarily_hidden_in_editor(False)
            except Exception:
                pass
        a.set_actor_enable_collision(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
            except Exception:
                try:
                    c.set_collision_profile_name("BlockAll")
                except Exception:
                    pass
        t = a.get_actor_location()
        res["restored"].append([why, lb, [round(t.x), round(t.y), round(t.z)]])
        L("restore %s (%s)" % (lb, why))
    except Exception as ex:
        L("restore-fail %s %s" % (lb, ex))

for lev in ("L_Courtyard", "L_Flat", "L_Dvor2007_P"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        lb = lab(a)
        if lb in KEEP_NOCOL:
            try:
                a.set_actor_enable_collision(False)
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                res["kept_nocol"].append([lev, lb])
            except Exception:
                pass
            continue
        if lb in HIDE:
            try:
                a.set_actor_hidden_in_game(True)
                a.set_actor_enable_collision(False)
                L("hide %s" % lb)
            except Exception:
                pass
            continue
        want = lb in RESTORE_EXACT or any(lb.startswith(p) for p in RESTORE_PREFIX)
        # also restore any TargetPoint / TextRender we hid
        cn = a.get_class().get_name()
        if cn in ("TargetPoint", "TextRenderActor"):
            want = True
        if want:
            restore_vis_col(a, "undo_collateral")

# Matiz: sane collision box + stage16e transform, force on courtyard
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
matiz = None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    if lab(a) == "S14_DrivableCar_Matiz" or a.get_class().get_name() == "DvorDrivableCar":
        matiz = a
        if lab(a) == "S14_DrivableCar_Matiz":
            break

if matiz:
    before = list(matiz.get_actor_location().to_tuple()) if hasattr(matiz.get_actor_location(), "to_tuple") else [
        matiz.get_actor_location().x, matiz.get_actor_location().y, matiz.get_actor_location().z]
    L("matiz loc before %s" % before)
    # CollisionExtent default zero means "derive from mesh" which produced a 10m cube
    try:
        old = matiz.get_editor_property("collision_extent")
        L("collision_extent was %s" % old)
    except Exception as ex:
        L("get collision_extent %s" % ex)
        old = None
    try:
        matiz.set_editor_property("collision_extent", U.Vector(200.0, 85.0, 55.0))
        L("set collision_extent 200,85,55")
    except Exception as ex:
        L("set collision_extent fail %s" % ex)
        try:
            matiz.set_editor_property("CollisionExtent", U.Vector(200.0, 85.0, 55.0))
            L("set CollisionExtent 200,85,55")
        except Exception as ex2:
            L("set CollisionExtent fail %s" % ex2)
    # stage16e parked pose: 2500, -3420, 135, yaw 0
    try:
        matiz.set_actor_hidden_in_game(False)
        matiz.set_actor_enable_collision(True)
        matiz.set_is_temporarily_hidden_in_editor(False)
    except Exception:
        pass
    matiz.set_actor_location_and_rotation(
        U.Vector(2500.0, -3420.0, 135.0),
        U.Rotator(pitch=0, yaw=0, roll=0), False, True)
    t = matiz.get_actor_location()
    r = matiz.get_actor_rotation()
    try:
        o, e = matiz.get_actor_bounds(False)
        ext = [round(e.x), round(e.y), round(e.z)]
    except Exception:
        ext = None
    res["matiz"] = {
        "loc": [round(t.x, 1), round(t.y, 1), round(t.z, 1)],
        "yaw": round(r.yaw, 1),
        "extent": ext,
    }
    L("matiz after %s" % res["matiz"])
else:
    L("MATIZ MISSING")

# Re-apply fog on courtyard/persistent in case previous courtyard save dropped
fog_color = U.LinearColor(1.0, 0.55, 0.22, 1.0)
for lev in ("L_Courtyard", "L_Dvor2007_P"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        try:
            comps = list(a.get_components_by_class(U.ExponentialHeightFogComponent))
        except Exception:
            comps = []
        for c in comps:
            try:
                c.set_editor_property("fog_inscattering_luminance", fog_color)
                L("fog set on %s / %s" % (lab(a), lev))
            except Exception as ex:
                L("fog fail %s" % ex)

# Force-save every relevant map
paths = [
    ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
    ("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
    ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P"),
]
for name, path in paths:
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
    except Exception as ex:
        L("set level %s %s" % (name, ex))
    try:
        ok = S.LES.save_current_level()
        L("save_current %s ok=%s" % (name, ok))
        res["saved"].append(["save_current", name, str(ok)])
    except Exception as ex:
        L("save_current %s %s" % (name, ex))
    try:
        ok2 = U.EditorAssetLibrary.save_asset(path, False)
        L("save_asset %s ok=%s" % (path, ok2))
        res["saved"].append(["save_asset", path, str(ok2)])
    except Exception as ex:
        L("save_asset %s %s" % (path, ex))

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("save_dirty done")
except Exception as ex:
    L("save_dirty %s" % ex)

outp = os.path.join(OUT, "s16k3_fixb.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")
