# -*- coding: utf-8 -*-
"""Clear corridor ~700,-2500 and keep Matiz door clear after PG relayout."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"moved":[],"removed":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16F "+s)

def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

# corridor keep-clear strip (historical stuck ~700,-2900 and new ~700,-2500)
CORRS=[(500,900,-3000,-2300),(2200,2800,-3700,-3150),(3200,3900,-4100,-3200)]
# safer PG parking west of corridor
SAFE={
 "S16_PG_Swing": (-200,-2100),
 "S16_PG_Slide": (200,-2550),
 "S16_PG_Rainbow": (-400,-2550),
 "S16_PG_Bars": (1100,-2700),
 "S16_PG_Monkey": (1600,-2650),
 "S16_PG_Basket": (1300,-2800),
 "S16_PG_Carousel": (1400,-2200),
 "S16_PG_Sandbox": (-600,-2100),
 "S16_PG_Buratino": (-300,-2000),
 "S16_PG_Rocket": (1900,-2100),
 "S16_PG_Turtle": (-700,-2400),
 "S16_PG_Teeter": (1700,-2350),
}

def in_corr(x,y):
    return any(x0<=x<=x1 and y0<=y<=y1 for x0,x1,y0,y1 in CORRS)

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    # force known PG to safe coords
    for pref,pos in SAFE.items():
        if lb==pref or lb.startswith(pref+"_"):
            if in_corr(pos[0],pos[1]): continue
            old=a.get_actor_location()
            a.set_actor_location(U.Vector(pos[0],pos[1],old.z), False, False)
            r=a.get_actor_rotation(); a.set_actor_rotation(U.Rotator(0,r.yaw,0), False)
            res["moved"].append([lb, round(old.x), round(old.y), pos[0], pos[1]])
            break
    else:
        # any other Stage16 / PG in corridor -> nudge west
        if in_corr(t.x,t.y) and (lb.startswith("S16_") or "PG_" in lb or "Slide" in lb or "Fence" in lb and "S16" in lb):
            if "StreetLight" in lb or "Matiz" in lb: continue
            nx=t.x-400 if t.x>0 else t.x
            # if still in corr, push further
            if in_corr(nx,t.y): nx=-200
            a.set_actor_location(U.Vector(nx,t.y,t.z), False, False)
            res["moved"].append([lb, round(t.x), round(t.y), round(nx), round(t.y), "nudge"])

S.save()
open(os.path.join(OUT,"s16f_corridor.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE moved=%d"%len(res["moved"]))
print("OK")
