import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
SMS=U.get_editor_subsystem(U.StaticMeshEditorSubsystem)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
res=[]; meshinfo={}
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    try: o,e=a.get_actor_bounds(False)
    except Exception: continue
    lvl=a.get_level().get_outer().get_name() if a.get_level() else ""
    comps=[]
    for c in a.get_components_by_class(U.PrimitiveComponent):
        d={"n":c.get_name(),"cls":c.get_class().get_name(),"col":str(c.get_collision_enabled()).split('.')[-1],"prof":str(c.get_collision_profile_name()),"vis":c.is_visible(),"hid":c.get_editor_property("hidden_in_game")}
        try: d["mob"]=str(c.get_editor_property("mobility")).split('.')[-1]
        except Exception: pass
        if isinstance(c,U.StaticMeshComponent) and c.static_mesh:
            m=c.static_mesh; p=m.get_path_name(); d["m"]=p
            if isinstance(c,U.InstancedStaticMeshComponent): d["inst"]=c.get_instance_count()
            if p not in meshinfo:
                try:
                    bb=m.get_bounding_box()
                    meshinfo[p]=[SMS.get_simple_collision_count(m),str(SMS.get_collision_complexity(m)).split('.')[-1],[round(bb.max.x-bb.min.x),round(bb.max.y-bb.min.y),round(bb.max.z-bb.min.z)]]
                except Exception as ex: meshinfo[p]=[-1,str(ex)[:40]]
        comps.append(d)
    res.append({"l":l,"c":a.get_class().get_name(),"o":[round(o.x),round(o.y),round(o.z)],"e":[round(e.x),round(e.y),round(e.z)],"lv":lvl,"hg":a.get_editor_property("hidden"),"tags":[str(t) for t in a.tags],"comps":comps})
json.dump({"acts":res,"mesh":meshinfo},open(os.path.join(OUT,"all.json"),"w"),indent=0)
U.log("DVOR_PROBE n=%d meshes=%d"%(len(res),len(meshinfo)))
