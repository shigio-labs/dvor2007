import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ.get("DVOR_OUT")
res={"restored":[],"reverted":[],"saved":[],"scan":[]}
def L(s): U.log("DVOR_S16K4C "+s)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
by={}
for a in S.EAS.get_all_level_actors():
    try: by[a.get_actor_label()]=a
    except Exception: pass
# revert fixb moves to stage16e positions
for n,(x,y,z) in {"S9_Switch_Desk":(745.0,-4503.0,830.0),"S9_Switch_Desk_Plate":(745.0,-4500.1,830.0),"S10_Curtain_Room":(540.0,-4533.0,850.0)}.items():
    a=by.get(n)
    if a:
        a.set_actor_location(U.Vector(x,y,z),False,False); res["reverted"].append([n,[x,y,z]]); L("revert "+n)
# scan Dvor interactables; restore QUERY_ONLY on hit components that were nocol'd
HITNAMES={"Hit","CurtainHit"}
for lb,a in by.items():
    try: cn=a.get_class().get_name()
    except Exception: continue
    if cn not in ("DvorSwitch","DvorCurtain","DvorSeat","DvorDoor"): continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        nm=c.get_name()
        en=str(c.get_collision_enabled())
        res["scan"].append([lb,cn,nm,en])
        if nm in HITNAMES and "NO_COLLISION" in en:
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            c.set_collision_response_to_all_channels(U.CollisionResponse.ECR_IGNORE) if hasattr(U.CollisionResponse,"ECR_IGNORE") else None
            c.set_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY, U.CollisionResponse.ECR_BLOCK)
            res["restored"].append([lb,nm,str(c.get_collision_enabled()),str(c.get_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY))])
            L("restored %s.%s"%(lb,nm))
        if cn=="DvorDoor" and nm=="Leaf" and "NO_COLLISION" in en and not lb.startswith("S10_Curtain"):
            c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
            res["restored"].append([lb,nm,"QUERY_AND_PHYSICS"]); L("restored leaf "+lb)
# desk lamp: block visibility left as is (trace clears it); nothing else
for name,path in (("L_Flat","/Game/Dvor2007/Maps/L_Flat"),("L_Courtyard","/Game/Dvor2007/Maps/L_Courtyard"),("L_Dvor2007_P","/Game/Dvor2007/Maps/L_Dvor2007_P")):
    U.EditorLevelLibrary.set_current_level_by_name(name)
    res["saved"].append([name,str(S.LES.save_current_level()),str(U.EditorAssetLibrary.save_asset(path,False))])
open(os.path.join(OUT,"s16k4_fixc.json"),"w").write(json.dumps(res,indent=1))
L("DONE "+json.dumps({"restored":res["restored"],"saved":res["saved"]}))
