# -*- coding: utf-8 -*-
"""s16k8_fixd: Leaf profile IgnoreOnlyPawn; sit VAZ2104 on its wheels (loc z=7)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "leaf": None, "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8D " + s)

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

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]

for a in actors:
    if lab(a) != "Door_Entrance":
        continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if not re.search(r"Leaf|Hit", c.get_name(), re.I):
            continue
        dirty(a)
        old = None
        try:
            old = str(c.get_collision_profile_name())
        except Exception:
            pass
        try:
            c.set_collision_profile_name("IgnoreOnlyPawn")
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception as ex:
            L("profile fail %s" % ex)
        dirty(a)
        rec = {
            "old_profile": old,
            "new_profile": None,
            "col": None,
        }
        try:
            rec["new_profile"] = str(c.get_collision_profile_name())
            rec["col"] = str(c.get_collision_enabled())
        except Exception:
            pass
        res["leaf"] = rec
        L("Leaf profile %s" % rec)

# VAZ2104: wheels originally zmin=90 at loc z=92; sit wheels to zmin=5 => loc z=7
for a in actors:
    n = lab(a)
    if not n.startswith("S15_Car_VAZ2104"):
        continue
    dirty(a)
    old = loc_xyz(a)
    a.set_actor_location(U.Vector(3290.0, -2627.04, 7.0), False, True)
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    L("vaz2104 wheelsit %s %s -> %s zmin=%s zmax=%s" % (n, old, loc_xyz(a), zmin, zmax))
    res["moved"].append([n, old, loc_xyz(a), zmin, zmax])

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

L("DONE leaf=%s moved=%d" % (res["leaf"], len(res["moved"])))
path = os.path.join(OUT, "s16k8_fixd.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
