# -*- coding: utf-8 -*-
"""Destroy the hidden leftover CRT_Monitor_OLD (mesh Monitor_002_007).
WorldSetup picks any mesh whose name starts with Monitor_002, so the hidden
old PC-set monitor stole PlaceOn and put the Matrix overlay at 676,-4561,796."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
res = {"log": [], "destroyed": [], "remaining": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4LCD2 " + s)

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

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in list(S.EAS.get_all_level_actors()) if alive(a)]

# destroy only the named leftover whose MESH would steal PlaceOn
for a in all_actors:
    n = lab(a)
    ms = []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
    except Exception:
        pass
    steal = any(m.startswith("Monitor_002") for m in ms)
    if n == "CRT_Monitor_OLD" or (steal and n.startswith("CRT_Monitor_OLD")):
        loc = a.get_actor_location()
        rec = [n, a.get_name(), ms, [round(loc.x,1), round(loc.y,1), round(loc.z,1)]]
        try:
            a.set_actor_label("CRT_Monitor_OLD_DESTROY")
            ok = S.EAS.destroy_actor(a)
            res["destroyed"].append(rec + [str(ok)])
            L("destroyed %s ok=%s" % (rec, ok))
        except Exception as ex:
            L("destroy fail %s %s" % (rec, ex))

# re-scan remaining PlaceOn candidates
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
for a in all_actors:
    n = lab(a)
    ms, tags = [], [str(t) for t in (a.tags or [])]
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
    except Exception:
        pass
    if n == "CRT_Monitor" or "DvorMatrixScreen" in tags or any(m.startswith("Monitor_002") for m in ms):
        o, e = a.get_actor_bounds(False)
        rec = {"lb": n, "name": a.get_name(), "mesh": ms, "tags": tags,
               "origin": [round(o.x,1), round(o.y,1), round(o.z,1)],
               "extent": [round(e.x,1), round(e.y,1), round(e.z,1)]}
        res["remaining"].append(rec)
        L("REMAIN %s" % rec)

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
        ok2 = EAL.save_asset(path, False)
        res["saved"].append([name, str(ok), str(ok2)])
        L("saved %s %s %s" % (name, ok, ok2))
    except Exception as ex:
        L("save %s %s" % (name, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception:
    pass

outp = os.path.join(OUT, "s16k4_lcdfix2.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")