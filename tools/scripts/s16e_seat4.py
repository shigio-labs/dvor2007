# -*- coding: utf-8 -*-
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
# copy collision from a working seat if any
donor=None; seat=None
for a in S.EAS.get_all_level_actors():
    lb=a.get_actor_label() or ""
    if lb=="S9_Seat_BenchIsland": seat=a
    if lb.startswith("S9_Seat_") and lb!="S9_Seat_BenchIsland" and donor is None:
        donor=a
res={"seat":None,"donor":None}
if seat:
    # place at -560,-3000 facing south toward approach from -450,-2950
    seat.set_actor_location(U.Vector(-560,-3000,40), False, True)
    seat.set_actor_rotation(U.Rotator(0,90,0), False)
    for c in seat.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_collision_profile_name("BlockAllDynamic")
            c.set_generate_overlap_events(True)
        except Exception as ex:
            res["err"]=str(ex)[:80]
    res["seat"]=[-560,-3000,40]
if donor:
    res["donor"]=donor.get_actor_label()
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"seat4.json"),"w").write(json.dumps(res,indent=2))
U.log("DVOR_S16E4 seat=%s"%res.get("seat"))
