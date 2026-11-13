import unreal as U
U.log("DVOR_CP chaosveh=%s"%hasattr(U,"ChaosWheeledVehicleMovementComponent"))
names=[n for n in dir(U) if n.startswith(("Dvor","ADvor","BP_Dvor"))]
U.log("DVOR_CP dvorclasses=%s"%names)
for n in names:
    c=getattr(U,n)
    try: U.log("DVOR_CP %s funcs=%s"%(n,[f for f in dir(c) if not f.startswith("_")][:0]))
    except Exception as e: pass
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS=U.get_editor_subsystem(U.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    l=a.get_actor_label()
    if l.startswith("Car_Parked_0") or l.startswith("Car_Shop"):
        cs=a.get_components_by_class(U.StaticMeshComponent)
        o,e=a.get_actor_bounds(False)
        U.log("DVOR_CP %s cls=%s o=%s e=%s yaw=%d comps=%s"%(l,a.get_class().get_name(),[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],a.get_actor_rotation().yaw,[(c.get_name(),c.static_mesh.get_name() if c.static_mesh else None) for c in cs][:8]))
U.SystemLibrary.quit_editor()
