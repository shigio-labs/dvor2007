# -*- coding: utf-8 -*-
"""Find what blocks PlayerStart at 560,-4790,772 and check scale of newly spawned Meshy props."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "near": [], "newprops": [], "fixed": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4SP " + s)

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
        return [round(float(v.x),n), round(float(v.y),n), round(float(v.z),n)]
    except Exception:
        return None

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
spawn = U.Vector(560, -4790, 772)

# actors whose bounds overlap a 50cm-radius capsule around spawn (capsule ~40 r, 90 halfheight)
for a in all_actors:
    try:
        o, e = a.get_actor_bounds(False)
    except Exception:
        continue
    # expand test
    if (abs(o.x - spawn.x) <= e.x + 50 and
        abs(o.y - spawn.y) <= e.y + 50 and
        abs(o.z - spawn.z) <= e.z + 100):
        ms = []
        col = None
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                sm = getattr(c, "static_mesh", None)
                if sm: ms.append(sm.get_name())
                try: col = str(c.get_collision_enabled())
                except Exception: pass
        except Exception:
            pass
        rec = {"lb": lab(a), "name": a.get_name(), "cls": a.get_class().get_name(),
               "loc": xyz(a.get_actor_location()), "scale": xyz(a.get_actor_scale3d(), 4),
               "origin": xyz(o), "extent": xyz(e), "mesh": ms, "col": col}
        res["near"].append(rec)
        L("NEAR %s" % rec)

# new meshy props we spawned this round
for n in ("S16K_Mesh_DeskBooks_L", "S16K_Mesh_DeskBooks_R", "S16K_Mesh_HDDClosed",
          "S16K_Mesh_HDDOpen", "S16K_Mesh_Floppies", "S16K_Mesh_LCD", "CRT_Monitor",
          "S16K_Mesh_Mug", "S16K_Mesh_Books", "S16K_Mesh_CoatRack", "S16K_Mesh_Sideboard",
          "S16K_Mesh_Chair"):
    a = next((x for x in all_actors if lab(x)==n), None)
    if not a:
        L("missing %s" % n); continue
    o, e = a.get_actor_bounds(False)
    rec = {"lb": n, "loc": xyz(a.get_actor_location()), "scale": xyz(a.get_actor_scale3d(), 4),
           "origin": xyz(o), "extent": xyz(e),
           "zmin": round(o.z-e.z,1), "zmax": round(o.z+e.z,1)}
    res["newprops"].append(rec)
    L("PROP %s" % rec)

# Fix: if a newly spawned desk prop has extent > 80cm, it's at the wrong scale (Meshy is 0.01)
# sit them back on the desk after scaling
desk_z = 759.0
for n, target_ext in (("S16K_Mesh_DeskBooks_L", 20.0), ("S16K_Mesh_DeskBooks_R", 20.0),
                      ("S16K_Mesh_HDDClosed", 15.0), ("S16K_Mesh_HDDOpen", 15.0),
                      ("S16K_Mesh_Floppies", 12.0)):
    a = next((x for x in all_actors if lab(x)==n), None)
    if not a: continue
    o, e = a.get_actor_bounds(False)
    maxe = max(e.x, e.y, e.z)
    sc = a.get_actor_scale3d()
    if maxe > 80 and sc.x >= 0.5:
        # typical meshy room scale is 0.01
        newsc = 0.01
        a.set_actor_scale3d(U.Vector(newsc, newsc, newsc))
        # re-sit on desk: bottom at desk_z
        o2, e2 = a.get_actor_bounds(False)
        loc = a.get_actor_location()
        dz = desk_z + 0.5 - (o2.z - e2.z)
        a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, False)
        o3, e3 = a.get_actor_bounds(False)
        rec = ["scale_fix", n, xyz(sc,4), newsc, "zmin", round(o3.z-e3.z,1), "extent", xyz(e3)]
        res["fixed"].append(rec)
        L("FIX %s" % rec)
    elif maxe > 80:
        L("HUGE but scale already small %s maxe=%.1f sc=%s" % (n, maxe, xyz(sc,4)))

# also nocol any remaining overlapping blocker that is a new S16K mesh at spawn (not walls/floor)
# report only here; only nocol after we see the list

for name, path in (
    ("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
    ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
    ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P"),
):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
    except Exception:
        pass
    try:
        ok = S.LES.save_current_level()
        ok2 = U.EditorAssetLibrary.save_asset(path, False)
        res["saved"].append([name, str(ok), str(ok2)])
        L("saved %s %s %s" % (name, ok, ok2))
    except Exception as ex:
        L("save %s %s" % (name, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception:
    pass

outp = os.path.join(OUT, "s16k4_spawnblock.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")