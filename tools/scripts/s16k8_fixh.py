# -*- coding: utf-8 -*-
"""s16k8_fixh: move S16K_PodProp_Mailbox out of the doorway (east edge was 510, capsule r=34 stuck on its corner)."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8H " + s)

def lab(a):
    try:
        return a.get_actor_label() or "?"
    except Exception:
        return "?"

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

def bounds3(a):
    o, e = a.get_actor_bounds(False)
    return [round(o.x-e.x,1), round(o.y-e.y,1), round(o.z-e.z,1)], [round(o.x+e.x,1), round(o.y+e.y,1), round(o.z+e.z,1)]

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

E = U.get_editor_subsystem(U.EditorActorSubsystem)
mb = None
for a in E.get_all_level_actors():
    if lab(a) == "S16K_PodProp_Mailbox":
        mb = a
        break
if not mb:
    L("MAILBOX NOT FOUND")
else:
    old = mb.get_actor_location()
    old_rot = mb.get_actor_rotation()
    amin, amax = bounds3(mb)
    L("mailbox before loc=[%.2f,%.2f,%.2f] rot=%s amin=%s amax=%s" % (old.x, old.y, old.z, [old_rot.pitch, old_rot.yaw, old_rot.roll], amin, amax))
    # east edge is 510 with loc x=470 (half-width 40). Want east edge at 460 (10cm west of jamb 470)
    # so loc x = 470 - 50 = 420. east=460, west=380. EPanel is 365-435 at same y; slight visual overlap on the panel's east side is ok.
    new = U.Vector(420.0, old.y, old.z)
    dirty(mb)
    mb.set_actor_location(new, False, True)
    # ensure modify after
    dirty(mb)
    nloc = mb.get_actor_location()
    nmin, nmax = bounds3(mb)
    rec = {"name": "S16K_PodProp_Mailbox",
           "old_loc": [round(old.x,2), round(old.y,2), round(old.z,2)],
           "new_loc": [round(nloc.x,2), round(nloc.y,2), round(nloc.z,2)],
           "old_aabb": [amin, amax], "new_aabb": [nmin, nmax]}
    res["moved"].append(rec)
    L("mailbox after %s" % rec)

# capsule sweep ignore EXPO, confirm doorway clear
W = U.EditorLevelLibrary.get_editor_world()
ign = [a for a in E.get_all_level_actors() if lab(a).startswith("EXPO_")]
try:
    h = U.SystemLibrary.capsule_trace_single_for_objects(
        W, U.Vector(520, -4640, 100), U.Vector(520, -4410, 100),
        34.0, 88.0,
        [U.ObjectTypeQuery.OBJECT_TYPE_QUERY1, U.ObjectTypeQuery.OBJECT_TYPE_QUERY2],
        True, ign, U.DrawDebugTrace.NONE, True)
    tup = h.to_tuple() if h and hasattr(h, "to_tuple") else str(h)
    L("CAP after move (ignore EXPO) %s" % ([str(x)[:240] for x in tup] if isinstance(tup, (list,tuple)) else tup))
except Exception as ex:
    L("cap fail %s" % ex)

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

L("DONE moved=%s" % res["moved"])
path = os.path.join(OUT, "s16k8_fixh.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
