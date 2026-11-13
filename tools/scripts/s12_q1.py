import unreal as U
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
EAS=U.get_editor_subsystem(U.EditorActorSubsystem)
acts={a.get_actor_label():a for a in EAS.get_all_level_actors()}
for n in ["S10_Fridge_Door","Door_Apartment","S9_Seat_Chair","S9_Seat_StoolA","S9_Seat_StoolB"]:
    a=acts[n]; U.log("DVOR_Q %s loc=%s rot=%s scale=%s"%(n,a.get_actor_location(),a.get_actor_rotation(),a.get_actor_scale3d()))
    for c in a.get_components_by_class(U.SceneComponent):
        p=c.get_attach_parent()
        U.log("DVOR_Q   comp %s cls=%s parent=%s relloc=%s relrot=%s relscale=%s"%(c.get_name(),c.get_class().get_name(),p.get_name() if p else None,c.get_editor_property("relative_location"),c.get_editor_property("relative_rotation"),c.get_editor_property("relative_scale3d")))
for n,a in acts.items():
    if n.startswith("S10_Fridge") or n.startswith("K8_Refrig"):
        p=a.get_attach_parent_actor()
        U.log("DVOR_Q child %s parent=%s loc=%s rot=%s"%(n,p.get_actor_label() if p else None,a.get_actor_location(),a.get_actor_rotation()))
U.SystemLibrary.quit_editor()
