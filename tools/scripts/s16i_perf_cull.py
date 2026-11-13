# -*- coding: utf-8 -*-
"""Cull remaining real lights + excess glow cards for yard >=85. Emissive cards only kept moderately."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; res={"log":[],"rm":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16I "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

def cull_pref(pref, keep):
    acts=sorted([a for a in S.EAS.get_all_level_actors() if alive(a) and (a.get_actor_label() or "").startswith(pref)],
                key=lambda a:(a.get_actor_label() or ""))
    for a in acts[keep:]:
        res["rm"].append(a.get_actor_label()); S.EAS.destroy_actor(a)

# hard remove any leftover point lights we spawned
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.match(r"S16[GHI]_WinLight_|S16[GHI]_BalBulb_|S16H_Desk_Fairy_|S16H_Room_CeilLight", lb):
        res["rm"].append(lb); S.EAS.destroy_actor(a)

# keep glow moderate for FPS: ~40 window cards, 5 bal, 20 curtains
cull_pref("S16I_WinGlow_", 42)
cull_pref("S16H_WinEmi_", 0)  # remove old
cull_pref("S16I_Curtain_", 24)
cull_pref("S16H_Curtain_", 0)
cull_pref("S16H_Sill_", 0)
cull_pref("S16H_BalLaundry_", 8)
cull_pref("S16I_BalGlow_", 5)
cull_pref("S16G_WinLight_", 0)
cull_pref("S16H_WinLight_", 0)
cull_pref("S16H_PodDecal_", 18)
cull_pref("S16G_AutumnTree_", 10)

# car / glow no shadows
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith(("S16G_Car_","S16I_","S16H_Win","S16H_Bal","S16G_Autumn")):
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_cast_shadow(False)
            except Exception: pass

L("removed=%d"%len(res["rm"]))
S.save()
open(os.path.join(OUT,"s16i_perf_cull.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
