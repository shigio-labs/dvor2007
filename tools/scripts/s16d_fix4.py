# -*- coding: utf-8 -*-
"""Scale down oversized playground meshes; keep NS corridor clear."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"scaled":[],"moved":[],"bounds":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16D4 "+s)
def find(lb):
    for a in S.EAS.get_all_level_actors():
        if a.get_actor_label()==lb: return a
    return None
def report(a,name):
    o,e=a.get_actor_bounds(False)
    b=[round(o.x),round(o.y),round(e.x*2),round(e.y*2),round(e.z*2)]
    res["bounds"][name]=b; L("%s center=(%d,%d) size=%s"%(name,b[0],b[1],b[2:])); return b
# Rainbow: scale 0.35 and move further west so max X < 350
a=find("S16_PG_RainbowArch")
if a:
    a.set_actor_location(U.Vector(-900,-2900,0), False, True)
    a.set_actor_scale3d(U.Vector(0.35,0.35,0.35))
    res["scaled"].append("RainbowArch"); report(a,"S16_PG_RainbowArch")
# Carousel scale 0.45
a=find("S16_PG_Carousel")
if a:
    a.set_actor_location(U.Vector(1750,-2700,0), False, True)
    a.set_actor_scale3d(U.Vector(0.45,0.45,0.45))
    res["scaled"].append("Carousel"); report(a,"S16_PG_Carousel")
# Booth scale 0.22
a=find("S16_GraffitiBooth")
if a:
    a.set_actor_location(U.Vector(-2550,-3050,0), False, True)
    a.set_actor_scale3d(U.Vector(0.22,0.22,0.22))
    res["scaled"].append("Booth"); report(a,"S16_GraffitiBooth")
# Bars if oversized
a=find("S16_PG_Bars")
if a:
    report(a,"S16_PG_Bars")
# destroy any Stage16 BasicShape non-wire again
white=0
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.get_editor_property("static_mesh")
        if not sm: continue
        if "/Engine/BasicShapes/" not in str(sm.get_path_name()): continue
        lb=a.get_actor_label() or ""
        if lb.startswith("S16_Wire_") and c.get_material(0): continue
        S.EAS.destroy_actor(a); white+=1; break
res["white"]=white
# corridor occupancy check: any Stage16 colliding actor whose bounds overlap x350-1100, y-3350--1450
blocked=[]
for a in S.EAS.get_all_level_actors():
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16_Wire_") or "Leaf" in lb or "Track" in lb or "Decal" in lb: continue
    o,e=a.get_actor_bounds(False)
    x0,x1=o.x-e.x,o.x+e.x; y0,y1=o.y-e.y,o.y+e.y
    if x1<350 or x0>1100 or y1<-3350 or y0>-1450: continue
    # collision?
    col=False
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try:
            if str(c.get_collision_enabled())!="NoCollision" and "NoCollision" not in str(c.get_collision_profile_name()):
                col=True; break
        except Exception: pass
    if col:
        blocked.append([lb,round(o.x),round(o.y),round(e.x*2),round(e.y*2)])
res["corridor_blockers"]=blocked
L("corridor_blockers=%d"%len(blocked))
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"fix4.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2))
L("DONE scaled=%s white=%d"%(res["scaled"],white))
