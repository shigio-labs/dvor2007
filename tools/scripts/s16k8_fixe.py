# -*- coding: utf-8 -*-
"""s16k8_fixe: leaf object type Visibility; inspect/clear Block_A_West_Door instance in this opening."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "leaf": None, "door_ism": [], "removed": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8E " + s)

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

# Leaf: object type Visibility so the capsule (WorldStatic query) will not hit it;
# visibility traces for E still hit.
for a in actors:
    if lab(a) != "Door_Entrance":
        continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if not re.search(r"Leaf|Hit", c.get_name(), re.I):
            continue
        dirty(a)
        rec = {}
        try:
            rec["old_type"] = str(c.get_collision_object_type())
        except Exception:
            pass
        try:
            rec["old_prof"] = str(c.get_collision_profile_name())
        except Exception:
            pass
        try:
            c.set_collision_profile_name("IgnoreOnlyPawn")
        except Exception as ex:
            rec["prof_err"] = str(ex)
        try:
            c.set_collision_object_type(U.CollisionChannel.ECC_VISIBILITY)
        except Exception as ex:
            rec["type_err"] = str(ex)
        try:
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception as ex:
            rec["en_err"] = str(ex)
        try:
            rec["new_type"] = str(c.get_collision_object_type())
            rec["new_prof"] = str(c.get_collision_profile_name())
            rec["col"] = str(c.get_collision_enabled())
        except Exception:
            pass
        dirty(a)
        res["leaf"] = rec
        L("Leaf %s" % rec)

# Block_A_West_Door instances
for a in actors:
    if lab(a) != "Block_A_West_Door":
        continue
    L("Block_A_West_Door loc=%s rot=%s" % (loc_xyz(a), None))
    for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
        try:
            n = int(c.get_instance_count())
        except Exception as ex:
            L("count fail %s" % ex)
            continue
        L("ISM count=%d mesh=%s" % (n, c.get_editor_property("static_mesh").get_name() if c.get_editor_property("static_mesh") else None))
        # inspect instances near our doorway (x 400-620, y -4560--4440, z -50-250)
        to_remove = []
        for i in range(n):
            try:
                t = c.get_instance_transform(i, True)
                loc = t.translation
                rec = {"i": i, "loc": [round(float(loc.x),1), round(float(loc.y),1), round(float(loc.z),1)],
                       "rot": [round(float(t.rotation.euler().x),1) if hasattr(t.rotation, "euler") else None,
                               round(float(t.rotator().pitch),1) if hasattr(t, "rotator") else None,
                               round(float(t.rotator().yaw),1) if hasattr(t, "rotator") else None]}
            except Exception as ex:
                L("inst %d %s" % (i, ex))
                continue
            x, y, z = rec["loc"]
            in_our = (400 <= x <= 620 and -4560 <= y <= -4440 and -50 <= z <= 280)
            rec["in_our_door"] = in_our
            res["door_ism"].append(rec)
            if in_our:
                L("ISM inst %d IN DOORWAY %s" % (i, rec))
                to_remove.append(i)
            elif i < 8 or (abs(y + 4508) < 200):
                L("ISM inst %d %s" % (i, rec))
        # remove from high index down so indices stay valid
        if to_remove:
            dirty(a)
            for i in sorted(to_remove, reverse=True):
                try:
                    ok = c.remove_instance(i)
                    res["removed"].append(["Block_A_West_Door", i, ok])
                    L("removed instance %d ok=%s" % (i, ok))
                except Exception as ex:
                    L("remove %d %s" % (i, ex))
            dirty(a)

# nocol lamp arrow that had physics
for a in actors:
    if lab(a) != "Block_A_West_EntranceLamp1_LGT":
        continue
    dirty(a)
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if "Arrow" in c.get_name():
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                L("nocol arrow on %s" % lab(a))
            except Exception as ex:
                L("arrow %s" % ex)
    dirty(a)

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

L("DONE leaf=%s removed=%s ism=%d" % (res["leaf"], res["removed"], len(res["door_ism"])))
path = os.path.join(OUT, "s16k8_fixe.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
