import unreal as U, json, os
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W=U.EditorLevelLibrary.get_editor_world()
OT=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2]  # WorldStatic, WorldDynamic
remove=set(["Car_Parked_03","Car_Parked_03_part01","Car_Parked_06","Car_Parked_07","Car_Parked_08","Car_Parked_09","Car_Parked_09_part01","Car_Shop_Beige"])
ign=[a for a in U.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label() in remove]
def free(x,y,along_x,L=250,Wd=105):
    ext=U.Vector(L,Wd,65) if along_x else U.Vector(Wd,L,65)
    hits=U.SystemLibrary.box_overlap_actors(W,U.Vector(x,y,95),ext,OT,None,ign)
    hits=[h for h in (hits or []) if "Landscape" not in h.get_class().get_name()]
    return [h.get_actor_label() for h in hits]
R={"slots":{},"rows":{}}
old={"Car_Parked_02":(-1375,-3421),"Car_Parked_03":(1700,-3420),"Car_Parked_06":(-1775,-1290),"Car_Parked_07":(875,-1291),"Car_Parked_08":(3290,-2625),"Car_Parked_09":(3290,-1900),"Car_Shop_Beige":(-8900,2600)}
for a in U.EditorLevelLibrary.get_all_level_actors():
    lb=a.get_actor_label()
    if lb in old and isinstance(a,U.StaticMeshActor):
        sm=a.static_mesh_component.static_mesh; b=sm.get_bounding_box(); s=a.get_actor_scale3d()
        lx=(b.max.x-b.min.x)*s.x; ly=(b.max.y-b.min.y)*s.y
        yaw=a.get_actor_rotation().yaw
        head=yaw if lx>=ly else yaw+90
        x,y=old[lb]
        along=abs(((head+360)%180)-90)>45
        R["slots"][lb]=[x,y,round(yaw,1),round(lx),round(ly),round(head,1),along,free(x,y,along)]
rows={"y-3420_perp":[(x,-3420,False) for x in range(-2600,3500,100)],"y-3420_par":[(x,-3420,True) for x in range(-2600,3500,100)],"y-1290_perp":[(x,-1290,False) for x in range(-3200,3800,100)],"x3290_par":[(3290,y,False) for y in range(-3100,-800,100)]}
for k,v in rows.items():
    R["rows"][k]=[[x,y] for x,y,ax in v if not free(x,y,ax)]
json.dump(R,open(os.path.join(OUT,"slots.json"),"w"),indent=0)
