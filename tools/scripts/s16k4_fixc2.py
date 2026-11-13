import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ.get("DVOR_OUT")
res={"log":[],"restored":[],"reverted":[],"saved":[],"scan":[]}
def L(s):
    res["log"].append(s); U.log("DVOR_S16K4C2 "+s)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
by={}
for a in S.EAS.get_all_level_actors():
    try: by[a.get_actor_label()]=a
    except Exception: pass
# revert fixb location moves (fixc crashed before save, so these are still at moved coords)
for n,(x,y,z) in {
    "S9_Switch_Desk":(745.0,-4503.0,830.0),
    "S9_Switch_Desk_Plate":(745.0,-4500.1,830.0),
    "S10_Curtain_Room":(540.0,-4533.0,850.0)
}.items():
    a=by.get(n)
    if a:
        before=[round(a.get_actor_location().x,1),round(a.get_actor_location().y,1),round(a.get_actor_location().z,1)]
        a.set_actor_location(U.Vector(x,y,z),False,False)
        after=[round(a.get_actor_location().x,1),round(a.get_actor_location().y,1),round(a.get_actor_location().z,1)]
        res["reverted"].append([n,before,after]); L("revert %s %s -> %s"%(n,before,after))

HITNAMES={"Hit","CurtainHit"}
for lb,a in by.items():
    try: cn=a.get_class().get_name()
    except Exception: continue
    if cn not in ("DvorSwitch","DvorCurtain","DvorSeat"): continue
    for c in a.get_components_by_class(U.PrimitiveComponent):
        nm=c.get_name()
        en=str(c.get_collision_enabled())
        res["scan"].append([lb,cn,nm,en])
        if nm in HITNAMES and "NO_COLLISION" in en:
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                try: c.set_collision_response_to_all_channels(U.CollisionResponse.IGNORE)
                except Exception as ex: L("ignore-all fail %s %s"%(lb,ex))
                try: c.set_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY, U.CollisionResponse.BLOCK)
                except Exception as ex: L("vis-block fail %s %s"%(lb,ex))
                res["restored"].append([lb,nm,str(c.get_collision_enabled()),
                                        str(c.get_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY))])
                L("restored %s.%s -> %s"%(lb,nm,c.get_collision_enabled()))
            except Exception as ex:
                L("restore fail %s.%s %s"%(lb,nm,ex))

# also nocol the desk lamp properly so it cannot eat the desk-switch visibility trace
lamp=by.get("S16K_Mesh_DeskLamp")
if lamp:
    try:
        lamp.set_actor_enable_collision(False)
        for c in lamp.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        res["restored"].append(["nocol","S16K_Mesh_DeskLamp"])
        L("nocol S16K_Mesh_DeskLamp")
    except Exception as ex:
        L("lamp nocol fail %s"%ex)

for name,path in (("L_Flat","/Game/Dvor2007/Maps/L_Flat"),
                  ("L_Courtyard","/Game/Dvor2007/Maps/L_Courtyard"),
                  ("L_Dvor2007_P","/Game/Dvor2007/Maps/L_Dvor2007_P")):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
        ok=S.LES.save_current_level(); ok2=U.EditorAssetLibrary.save_asset(path,False)
        res["saved"].append([name,str(ok),str(ok2)]); L("saved %s %s %s"%(name,ok,ok2))
    except Exception as ex:
        L("save %s %s"%(name,ex))
try: U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
except Exception: pass
open(os.path.join(OUT,"s16k4_fixc2.json"),"w").write(json.dumps(res,indent=1,default=str))
L("DONE restored=%s saved=%s"%(res["restored"],res["saved"]))
print("OK")
