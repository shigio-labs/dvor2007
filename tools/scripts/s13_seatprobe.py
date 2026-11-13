import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R=[]
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
acts=list(E.get_all_level_actors())
seats=[a for a in acts if a.get_class().get_name()=='DvorSeat']
for s in seats:
    p=s.get_actor_location(); r=s.get_actor_rotation()
    near=[]
    for a in acts:
        if not isinstance(a,U.StaticMeshActor): continue
        o,e=a.get_actor_bounds(False)
        if abs(o.x-p.x)<e.x+40 and abs(o.y-p.y)<e.y+40 and o.z-e.z<p.z+80 and o.z+e.z>p.z-60 and max(e.x,e.y)<400:
            m=a.static_mesh_component.static_mesh
            near.append([a.get_actor_label(),m.get_name() if m else '',[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],round(a.get_actor_rotation().yaw,1)])
    R.append({'seat':s.get_actor_label(),'loc':[round(p.x),round(p.y),round(p.z)],'rot':[round(r.pitch,1),round(r.yaw,1),round(r.roll,1)],'kind':s.get_editor_property('seat_kind'),'yr':s.get_editor_property('yaw_range'),'eye':s.get_editor_property('eye_height'),'back':s.get_editor_property('back_offset'),'near':near[:8]})
json.dump(R,open(os.path.join(OUT,'seats.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
