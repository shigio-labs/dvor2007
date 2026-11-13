# Step C: build the opening into the existing maps (Content/Python/dvor/build_opening.py) and save.
import json, os, sys, traceback, importlib
import unreal
sys.path.insert(0, os.path.join(unreal.Paths.project_content_dir(), "Python"))
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening\out")
R = {}
try:
    from dvor import core as K, config as C, build_opening as BO
    ok = K.level_sub().load_level(C.MAP_PERSISTENT); R["load"] = ok
    R.update(BO.run())
    pk = set()
    for a in K.actor_sub().get_all_level_actors():
        try: pk.add(a.get_outer().get_outermost())
        except Exception: pass
    r = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    R["save_dirty"] = r
    dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()] if hasattr(unreal.EditorLoadingAndSavingUtils, "get_dirty_map_packages") else "n/a"
    R["still_dirty_maps"] = dirty
except Exception:
    R["fatal"] = traceback.format_exc()
json.dump(R, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
unreal.SystemLibrary.quit_editor()