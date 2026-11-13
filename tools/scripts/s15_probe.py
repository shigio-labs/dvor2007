import unreal as U, json, os
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
EAL=U.EditorAssetLibrary
R={"meshes":{}}
for n in ["Matiz_Body","Wheel_FL","Wheel_FR","Wheel_RL","Wheel_RR"]:
    m=EAL.load_asset("/Game/Dvor2007/ThirdParty/Cars/Matiz/Matiz/StaticMeshes/"+n)
    b=m.get_bounding_box()
    R["meshes"][n]=[[round(b.min.x,1),round(b.min.y,1),round(b.min.z,1)],[round(b.max.x,1),round(b.max.y,1),round(b.max.z,1)],m.get_num_triangles(0),m.get_num_lods(),m.get_editor_property("nanite_settings").enabled]
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
cars=[]
for a in U.EditorLevelLibrary.get_all_level_actors():
    lvl=a.get_outer().get_outer().get_name()
    cls=a.get_class().get_name()
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.static_mesh
        if sm: meshes.append(sm.get_path_name())
    key=" ".join(meshes).lower()+" "+a.get_name().lower()+" "+cls.lower()
    if any(k in key for k in ["car_","vaz","luaz","volga","paz","bus","traffic","drivable","gaz24","/cars/"]):
        l=a.get_actor_location(); r=a.get_actor_rotation()
        cars.append([a.get_name(),a.get_actor_label(),cls,lvl,[round(l.x),round(l.y),round(l.z)],round(r.yaw,1),sorted(set(m.split("/")[-1] for m in meshes))[:6],len(meshes)])
R["cars"]=cars
json.dump(R,open(os.path.join(OUT,"probe_cars.json"),"w"),indent=0)
