# -*- coding: utf-8 -*-
"""Cull S16H extras for FPS: keep <=8 fairy, <=12 WinEmi, <=8 bal bulbs; cars no shadow."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; res={"log":[],"rm":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16H "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

def cull_prefix(pref, keep):
    acts=[a for a in S.EAS.get_all_level_actors() if alive(a) and (a.get_actor_label() or "").startswith(pref)]
    acts.sort(key=lambda a:(a.get_actor_label() or ""))
    for a in acts[keep:]:
        res["rm"].append(a.get_actor_label()); S.EAS.destroy_actor(a)

cull_prefix("S16H_Desk_Fairy_", 6)
cull_prefix("S16H_Desk_FairyBulb_", 6)
cull_prefix("S16H_WinEmi_", 12)
cull_prefix("S16H_WinLight_", 8)
cull_prefix("S16H_BalBulb_", 6)
cull_prefix("S16H_BalLaundry_", 10)
cull_prefix("S16H_Curtain_", 8)
cull_prefix("S16H_Sill_", 4)
cull_prefix("S16H_PodDecal_", 20)

# car shadows off
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16G_Car_") or lb.startswith("S16H_"):
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_cast_shadow(False)
            except Exception: pass

L("removed=%d"%len(res["rm"]))
S.save()
open(os.path.join(OUT,"s16h_perf_cull.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
