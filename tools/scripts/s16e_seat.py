# -*- coding: utf-8 -*-
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"seat":None,"benchset":None}
seat=None; bench=None
for a in S.EAS.get_all_level_actors():
    lb=a.get_actor_label() or ""
    if lb=="S9_Seat_BenchIsland": seat=a
    if lb=="BenchSet_Island0": bench=a
    if lb=="S16_Bench_0": res["s16_bench0"]=list(a.get_actor_location().to_tuple()) if hasattr(a.get_actor_location(),'to_tuple') else [a.get_actor_location().x,a.get_actor_location().y,a.get_actor_location().z]
if bench:
    t=bench.get_actor_location(); r=bench.get_actor_rotation()
    bench.set_actor_rotation(U.Rotator(0, r.yaw, 0), False)
    bench.set_actor_location(U.Vector(t.x, t.y, 3), False, True)
    res["benchset"]=[round(t.x),round(t.y),round(r.yaw)]
if seat:
    # place just in front of BenchSet_Island0 for sitting
    if bench:
        t=bench.get_actor_location(); r=bench.get_actor_rotation()
        # offset forward ~60uu in yaw direction
        import math
        rad=math.radians(r.yaw)
        sx=t.x + math.cos(rad)*80; sy=t.y + math.sin(rad)*80
        seat.set_actor_location(U.Vector(sx, sy, 6), False, True)
        seat.set_actor_rotation(U.Rotator(0, r.yaw+180, 0), False)
        res["seat"]=[round(sx),round(sy)]
    else:
        seat.set_actor_location(U.Vector(-1800,-3010,6), False, True)
        seat.set_actor_rotation(U.Rotator(0,10,0), False)
        res["seat"]=[-1800,-3010]
    # ensure seat has collision query for interact
    for c in seat.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_collision_profile_name("OverlapAllDynamic")
        except Exception:
            try: c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            except Exception: pass
# update s13 will be done outside with seat coords
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"seat.json"),"w").write(json.dumps(res,indent=2))
U.log("DVOR_S16E3 seat=%s"%res.get("seat"))
