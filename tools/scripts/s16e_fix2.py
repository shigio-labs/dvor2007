# -*- coding: utf-8 -*-
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"near_bench":[],"near_east":[],"removed":[],"seat":None}
def L(s): res.setdefault("log",[]).append(s); U.log("DVOR_S16E2 "+s)
# list actors near bench target and east approach
for a in S.EAS.get_all_level_actors():
    t=a.get_actor_location(); lb=a.get_actor_label() or ""
    if abs(t.x+700)<400 and abs(t.y+3100)<400:
        o,e=a.get_actor_bounds(False)
        res["near_bench"].append([lb,round(t.x),round(t.y),round(e.x*2),round(e.y*2),str(a.get_class().get_name())])
    if 3000<=t.x<=3800 and -3800<=t.y<=-2400:
        res["near_east"].append([lb,round(t.x),round(t.y)])

# destroy ALL Stage16 in bench bubble and east strip (broader)
def kill_zone(x0,x1,y0,y1, prefix_only=None):
    n=0
    for a in list(S.EAS.get_all_level_actors()):
        if U.Name(TAG) not in a.tags: continue
        lb=a.get_actor_label() or ""
        if lb.startswith("S16_Wire_") or lb.startswith("S16_Leaf") or lb.startswith("S16_Track"): continue
        t=a.get_actor_location()
        if not (x0<=t.x<=x1 and y0<=t.y<=y1): continue
        if prefix_only and not any(lb.startswith(p) for p in prefix_only): continue
        res["removed"].append([lb,round(t.x),round(t.y)]); S.EAS.destroy_actor(a); n+=1
    return n

# also destroy non-Stage16? NO - only Stage16. But bench block may be Island fence from Stage16 or rainbow bounds.
n1=kill_zone(-1100,-300,-3400,-2800)  # broad bench area
# east approach vertical corridor to exit
n2=kill_zone(3100,3900,-3900,-2300)
L("killed bench_zone=%d east_zone=%d"%(n1,n2))

# move BenchIsland seat to known clear west bench row
seat=None
for a in S.EAS.get_all_level_actors():
    if a.get_actor_label()=="S9_Seat_BenchIsland":
        seat=a; break
if seat:
    seat.set_actor_location(U.Vector(-1800,-3000,6), False, True)
    seat.set_actor_rotation(U.Rotator(0,10,0), False)
    res["seat"]=[-1800,-3000]
    L("seat -> -1800,-3000")

# also fix any S16_Bench still tilted
for a in S.EAS.get_all_level_actors():
    lb=a.get_actor_label() or ""
    if not lb.startswith("S16_Bench"): continue
    t=a.get_actor_location(); r=a.get_actor_rotation()
    a.set_actor_rotation(U.Rotator(0,r.yaw,0), False)
    a.set_actor_location(U.Vector(t.x,t.y,3), False, True)

S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"fix2.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2,ensure_ascii=False))
U.log("DVOR_S16E2 DONE removed=%d"%len(res["removed"]))
