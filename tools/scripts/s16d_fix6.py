# -*- coding: utf-8 -*-
"""Clear BenchIsland tp blockers + east/south road parkour choking route."""
import unreal as U, os, sys, json, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"removed":[],"log":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16D6 "+s)
# zones to clear collision Stage16 props
ZONES=[
 # BenchIsland seat approach
 (-900,-300,-3200,-2700),
 # east approach to 3550,-3700 and south road y~-3800 x 2000..3600
 (2000,3800,-3600,-3300),
 (3000,3700,-3800,-2500),
]
def in_z(x,y):
    return any(x0<=x<=x1 and y0<=y<=y1 for x0,x1,y0,y1 in ZONES)
keep_prefix=("S16_Wire_","S16_Leaf","S16_Track")
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    if any(lb.startswith(p) for p in keep_prefix): continue
    t=a.get_actor_location()
    o,e=a.get_actor_bounds(False)
    # if center or bounds overlap zones
    hit=in_z(t.x,t.y)
    if not hit:
        # bounds overlap
        for zx0,zx1,zy0,zy1 in ZONES:
            if o.x+e.x<zx0 or o.x-e.x>zx1 or o.y+e.y<zy0 or o.y-e.y>zy1: continue
            hit=True; break
    if not hit: continue
    # only remove parkour/fence/knock near road OR anything near bench island zone
    if (-900<=t.x<=-300 and -3200<=t.y<=-2700) or lb.startswith("S16_Parkour") or lb.startswith("S16_Vault") or lb.startswith("S16_Garage") or lb.startswith("S16_PG_Fence") or lb.startswith("S16_Barrel") or lb.startswith("S16_Pallet") or lb.startswith("S16_Container") or lb.startswith("S16_PG_TireLoose"):
        res["removed"].append([lb, round(t.x), round(t.y)])
        S.EAS.destroy_actor(a)
# also disable collision on remaining parkour south of curb that still overlaps road lane y<-3480
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if t.y > -3400: continue
    if not (lb.startswith("S16_Parkour") or lb.startswith("S16_Vault") or lb.startswith("S16_Garage")): continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try: c.set_collision_profile_name("NoCollision")
        except Exception: pass
    res["log"].append("nocollide "+lb)
L("removed=%d"%len(res["removed"]))
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"fix6.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2))
U.log("DVOR_S16D6 DONE removed=%d"%len(res["removed"]))
