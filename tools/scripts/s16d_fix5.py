# -*- coding: utf-8 -*-
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
n=0
for a in list(S.EAS.get_all_level_actors()):
    lb=a.get_actor_label() or ""
    if lb in ("S16_PG_Fence_018","S16_PG_Fence_021","S16_PG_FencePillar_018","S16_PG_FencePillar_021"):
        S.EAS.destroy_actor(a); n+=1
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"fix5.json"),"w").write(json.dumps({"removed":n}))
U.log("DVOR_S16D5 removed=%d"%n)
