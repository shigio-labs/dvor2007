# -*- coding: utf-8 -*-
"""s16k5_fixd: undo accidental hide of real playground PG_LadderFrame and S16_Wire_17."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "unhidden": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K5D " + s)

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

RESTORE = ("PG_LadderFrame", "S16_Wire_17")
SE = U.get_editor_subsystem(U.EditorActorSubsystem)
for a in SE.get_all_level_actors():
    if not alive(a):
        continue
    n = lab(a)
    if n in RESTORE:
        try:
            a.set_actor_hidden_in_game(False)
            try:
                a.set_actor_enable_collision(True)
            except Exception:
                pass
            for c in a.get_components_by_class(U.PrimitiveComponent):
                # do not unhide shape-only debug comps if any; unhide mesh
                try:
                    cn = c.get_class().get_name()
                except Exception:
                    cn = ""
                if "Shape" in cn or "BoxComponent" in cn or "Capsule" in cn or "SphereComponent" in cn:
                    continue
                try:
                    c.set_editor_property("hidden_in_game", False)
                    c.set_hidden_in_game(False, False)
                except Exception:
                    pass
            res["unhidden"].append(n)
            L("RESTORE %s" % n)
        except Exception as ex:
            L("restore fail %s %s" % (n, ex))

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    eal = U.EditorAssetLibrary
    for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
        eal.save_asset(p)
        res["saved"].append(p)
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("saved")
except Exception as ex:
    L("save fail %s" % ex)

L("DONE restored=%s" % res["unhidden"])
path = os.path.join(OUT, "s16k5_fixd.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0)
