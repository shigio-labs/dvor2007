# -*- coding: utf-8 -*-
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res={"log":[],"hidden":[],"matiz":None}
def L(s):
    res["log"].append(s); U.log("DVOR_S16K3C "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
matiz=None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if a.get_class().get_name()=="DvorDrivableCar" or lb=="S14_DrivableCar_Matiz":
        matiz=a
        t=a.get_actor_location(); r=a.get_actor_rotation()
        L("matiz %s loc=%.1f,%.1f,%.1f yaw=%.1f"%(lb,t.x,t.y,t.z,r.yaw))
        res["matiz"]=[lb,round(t.x,1),round(t.y,1),round(t.z,1),round(r.yaw,1)]
    if lb.startswith("S16K_Bush_") or lb.startswith("S16K_Trunk_"):
        try:
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            try: a.set_is_temporarily_hidden_in_editor(True)
            except Exception: pass
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["hidden"].append(lb)
        except Exception as ex:
            L("hide fail "+lb+" "+str(ex))
L("hidden bushes/trunks %d"%len(res["hidden"]))
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.LES.save_current_level()
U.EditorAssetLibrary.save_asset("/Game/Dvor2007/Maps/L_Courtyard", False)
U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
open(os.path.join(OUT,"s16k3_fixc.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
