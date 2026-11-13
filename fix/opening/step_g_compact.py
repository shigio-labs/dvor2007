import unreal, json, os, sys
sys.path.insert(0, r"E:\dvor2007\Dvor2007\Content\Python")
import importlib, dvor.compact_courtyard as CC
importlib.reload(CC)
OUT = os.environ.get("DVOR_OUT")
mode = os.environ.get("DVOR_MODE", "dry")
rep = {"before_overlaps": CC.overlaps()}
rep["run"] = CC.run(dry=(mode != "apply"))
if mode == "apply":
    rep["after_overlaps"] = CC.overlaps()
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    rep["saved"] = ok
json.dump(rep, open(os.path.join(OUT, "compact.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
unreal.log("DVOR_COMPACT done mode=%s" % mode)
unreal.SystemLibrary.quit_editor()

