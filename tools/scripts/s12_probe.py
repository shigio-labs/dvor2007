import unreal as U, json, os
OUT=os.environ.get("DVOR_OUT")
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS=U.get_editor_subsystem(U.EditorActorSubsystem)
W=U.EditorLevelLibrary.get_editor_world()
res={"levels":[],"actors":[]}
for a in EAS.get_all_level_actors():
    l=a.get_actor_label(); lv=a.get_level().get_outermost().get_name().split("/")[-1]
    o,e=a.get_actor_bounds(False)
    smc=a.get_components_by_class(U.StaticMeshComponent)
    meshes={}
    for c in smc:
        m=c.static_mesh.get_name() if c.static_mesh else None
        n=c.get_instance_count() if isinstance(c,U.InstancedStaticMeshComponent) else 1
        mats=[ (mm.get_name() if mm else None) for mm in c.get_materials()]
        k="%s|%s"%(m,",".join([x or "-" for x in mats][:4]))
        meshes[k]=meshes.get(k,0)+n
    d={"l":l,"lv":lv,"cls":a.get_class().get_name(),"o":[round(o.x),round(o.y),round(o.z)],"e":[round(e.x),round(e.y),round(e.z)],"r":round(a.get_actor_rotation().yaw),"s":[round(v,2) for v in (a.get_actor_scale3d().x,a.get_actor_scale3d().y,a.get_actor_scale3d().z)],"m":meshes}
    if a.get_class().get_name().startswith("Dvor"):
        props={}
        for p in dir(a):
            if p.startswith("_"): continue
            try:
                v=a.get_editor_property(p)
                if isinstance(v,(int,float,bool,str)) or type(v).__name__ in ("Vector","Rotator","Name","Text"): props[p]=str(v)
            except Exception: pass
        d["props"]=props
    res["actors"].append(d)
json.dump(res,open(os.path.join(OUT,"probe12.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=0)
U.log("DVOR_P12 n=%d"%len(res["actors"]))
U.SystemLibrary.quit_editor()
