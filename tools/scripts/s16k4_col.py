import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ.get("DVOR_OUT")
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
res={}
names=["S9_Switch_Desk","S9_Switch_Room","S9_Switch_Hall","S10_Curtain_Room","S10_Curtain_Kitchen","S10_Fridge_Door","S9_Door_Bathroom","S16K_Mesh_DeskLamp","WinFrame_Mid","WinWall_Left"]
for a in S.EAS.get_all_level_actors():
    try: lb=a.get_actor_label()
    except Exception: continue
    if lb not in names: continue
    r={"actor_col": None, "comps": []}
    try: r["actor_col"]=a.get_actor_enable_collision()
    except Exception as ex: r["actor_col"]=str(ex)
    for c in a.get_components_by_class(U.PrimitiveComponent):
        cr={"name":c.get_name(),"cls":c.get_class().get_name()}
        try: cr["enabled"]=str(c.get_collision_enabled())
        except Exception as ex: cr["enabled"]=str(ex)
        try: cr["vis"]=str(c.get_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY))
        except Exception as ex: cr["vis"]=str(ex)
        try: cr["profile"]=str(c.get_collision_profile_name())
        except Exception as ex: cr["profile"]=str(ex)
        try:
            o,e=c.bounds.origin,c.bounds.box_extent
            cr["bounds"]=[round(o.x),round(o.y),round(o.z),round(e.x),round(e.y),round(e.z)]
        except Exception: pass
        r["comps"].append(cr)
    res[lb]=r
open(os.path.join(OUT,"col.json"),"w").write(json.dumps(res,indent=1))
U.log("DVOR_COL "+json.dumps(res))
