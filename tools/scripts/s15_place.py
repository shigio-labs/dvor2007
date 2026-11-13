import unreal as U, json, os, math
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
EAL=U.EditorAssetLibrary; ELL=U.EditorLevelLibrary
ELL.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
LES=U.get_editor_subsystem(U.LevelEditorSubsystem); LES.set_current_level_by_name("L_Courtyard")
W=ELL.get_editor_world()
log={"deleted":[],"placed":[],"warn":[]}
B="/Game/Dvor2007/ThirdParty/Cars/"
acts=ELL.get_all_level_actors()
def lvl(a): return a.get_outer().get_outer().get_name()
# 0) remove anything left from a previous run of this script
for a in acts:
    if a.get_actor_label().startswith("S15_"): log["deleted"].append(a.get_actor_label()); a.destroy_actor()
acts=ELL.get_all_level_actors()
# 1) duplicates
for a in acts:
    lb=a.get_actor_label()
    if lb in ("Car_Parked_03","Car_Parked_03_part01","Car_Parked_06","Car_Parked_07","Car_Parked_08","Car_Parked_09","Car_Parked_09_part01","Car_Shop_Beige"):
        log["deleted"].append(lb); a.destroy_actor()
car=[a for a in ELL.get_all_level_actors() if a.get_class().get_name()=="DvorDrivableCar"][0]
def ground(x,y,z0=300):
    h=U.SystemLibrary.line_trace_single(W,U.Vector(x,y,z0),U.Vector(x,y,-300),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[car],U.DrawDebugTrace.NONE,True)
    t=h.to_tuple() if h else None
    return t[4].z if t and t[0] else 0.0
# 2) capture VAZ-2104 visual parts (relative to the car root)
CT=car.get_actor_transform()
parts=[]
for c in car.get_components_by_class(U.StaticMeshComponent):
    sm=c.static_mesh
    if sm and "car_vaz2104" in sm.get_path_name():
        rel=c.get_world_transform().make_relative(CT) if hasattr(c.get_world_transform(),"make_relative") else None
        parts.append([sm,c.get_world_transform(),[c.get_material(i) for i in range(c.get_num_materials())]])
log["vaz_parts"]=len(parts)
root_z_off=CT.translation.z-ground(CT.translation.x,CT.translation.y)
def place_vaz(x,y,yaw):
    gz=ground(x,y)
    NT=U.Transform(U.Vector(x,y,gz+root_z_off),U.Rotator(0,0,yaw) if False else U.Rotator(roll=0,pitch=0,yaw=yaw),U.Vector(1,1,1))
    inv=CT.inverse()
    made=[]
    for i,(sm,wt,mats) in enumerate(parts):
        rel=U.MathLibrary.compose_transforms(wt,inv)
        nw=U.MathLibrary.compose_transforms(rel,NT)
        a=ELL.spawn_actor_from_class(U.StaticMeshActor,nw.translation,nw.rotation.rotator())
        a.set_actor_scale3d(nw.scale3d)
        smc=a.static_mesh_component; smc.set_static_mesh(sm)
        for k,m in enumerate(mats):
            if m: smc.set_material(k,m)
        a.set_actor_label("S15_Car_VAZ2104" + ("" if i==0 else "_part%02d"%i))
        made.append(a)
    return made
# 3) Matiz on the drivable actor
def L(p): return EAL.load_asset(p)
M=B+"Matiz/Matiz/StaticMeshes/"
car.set_editor_property("body_meshes",[L(M+"Matiz_Body")])
car.set_editor_property("wheel_meshes",[L(M+"Wheel_FL"),L(M+"Wheel_FR"),L(M+"Wheel_RL"),L(M+"Wheel_RR")])
car.set_editor_property("cap_meshes",[])
props={"b_wheels_in_body_space":True,"visual_yaw":0.0,"visual_scale":1.0,"visual_offset":U.Vector(0,0,0),"collision_extent":U.Vector(0,0,0),"ground_clearance":14.0,
"max_speed":1450.0,"max_reverse_speed":420.0,"engine_accel":430.0,"reverse_accel":280.0,"brake_decel":1150.0,"handbrake_decel":480.0,"coast_decel":120.0,"max_steer_angle":35.0,"high_speed_steer":0.38,"steer_rate":3.4,
"grip":8.5,"handbrake_grip":0.6,"pitch_per_accel":0.0022,"roll_per_lat_accel":0.0027,"max_tilt":5.0,"spring_stiffness":58.0,"spring_damping":8.0,
"arm_length":470.0,"arm_pivot_height":55.0,"cam_pitch":-10.0,"base_fov":82.0,"max_speed_fov":93.0,"enter_reach":160.0}
for k,v in props.items():
    try: car.set_editor_property(k,v)
    except Exception as e: log["warn"].append("prop %s: %s"%(k,e))
car.set_actor_label("S14_DrivableCar_Matiz")
car.set_actor_location(car.get_actor_location(),False,True)
box=[c for c in car.get_components_by_class(U.BoxComponent)][0]
ext=box.get_scaled_box_extent()
gz=ground(2500,-3420)
car.set_actor_location_and_rotation(U.Vector(2500,-3420,gz+ext.z+14.0),U.Rotator(roll=0,pitch=0,yaw=0),False,True)
log["matiz"]={"ext":[round(ext.x,1),round(ext.y,1),round(ext.z,1)],"loc":str(car.get_actor_location()),"comps":len(car.get_components_by_class(U.StaticMeshComponent))}
# 4) parked cars
def place(name,mesh,x,y,yaw,scale=(1,1,1),yaw_off=0.0):
    sm=L(mesh); gz=ground(x,y)
    a=ELL.spawn_actor_from_class(U.StaticMeshActor,U.Vector(x,y,gz),U.Rotator(roll=0,pitch=0,yaw=yaw+yaw_off))
    a.static_mesh_component.set_static_mesh(sm); a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label("S15_Car_"+name)
    a.static_mesh_component.set_editor_property("mobility",U.ComponentMobility.STATIC)
    return [a]
plan=[("Vaz2106",B+"Vaz2106/Vaz2106/StaticMeshes/Vaz2106",-2250,-3420,0,(1,1,1),0),
      ("Lada2110",B+"Lada2110/Lada2110/StaticMeshes/Lada2110",-550,-3420,180,(1,1,1),0),
      ("W124",B+"W124/W124/StaticMeshes/W124",350,-3420,0,(1,0.85,1),0),
      ("Gaz24",B+"Gaz24/gaz24_low",1150,-3420,180,(1,1,1),90),
      ("Uaz469",B+"Uaz469/Uaz469/StaticMeshes/Uaz469",3290,-1900,270,(1,1,1),0),
      ("CoveredCar",B+"CoveredCar/CoveredCar/StaticMeshes/CoveredCar",-1775,-1290,0,(1,1,1),0),
      ("Gaz3102",B+"Gaz3102/Gaz3102/StaticMeshes/Gaz3102",875,-1290,180,(1,1,1),0)]
groups={}
for n,m,x,y,yaw,s,yo in plan:
    if not EAL.does_asset_exist(m.split(".")[0]): log["warn"].append("missing "+m); continue
    g=place(n,m,x,y,yaw,s,yo)
    if n=="Gaz24":
        w=ELL.spawn_actor_from_class(U.StaticMeshActor,g[0].get_actor_location(),g[0].get_actor_rotation())
        w.static_mesh_component.set_static_mesh(L(B+"Gaz24/wheel_01")); w.set_actor_label("S15_Car_Gaz24_wheels"); g.append(w)
    groups[n]=g
groups["VAZ2104"]=place_vaz(3290,-2625,90)
# 5) verify: overlap of each car's bounds against the world, and ground under the corners
OT=[U.ObjectTypeQuery.OBJECT_TYPE_QUERY1,U.ObjectTypeQuery.OBJECT_TYPE_QUERY2]
allcars=[a for g in groups.values() for a in g]
for n,g in groups.items():
    o,e=g[0].get_actor_bounds(False)
    if n=="VAZ2104":
        lo=[1e9]*3; hi=[-1e9]*3
        for a in g:
            oo,ee=a.get_actor_bounds(False)
            for i,(c,d) in enumerate(((oo.x,ee.x),(oo.y,ee.y),(oo.z,ee.z))): lo[i]=min(lo[i],c-d); hi[i]=max(hi[i],c+d)
        o=U.Vector((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2); e=U.Vector((hi[0]-lo[0])/2,(hi[1]-lo[1])/2,(hi[2]-lo[2])/2)
    test_c=U.Vector(o.x,o.y,o.z+12); test_e=U.Vector(max(1,e.x-8),max(1,e.y-8),max(1,e.z-14))
    hits=U.SystemLibrary.box_overlap_actors(W,test_c,test_e,OT,None,allcars+[car]) or []
    hits=[h.get_actor_label() for h in hits if "Landscape" not in h.get_class().get_name()]
    gzs=[round(ground(o.x+sx*(e.x-30),o.y+sy*(e.y-20)),1) for sx in (-1,1) for sy in (-1,1)]
    log["placed"].append([n,[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],hits,gzs,len(g)])
# 6) drive lane along y=-3700 from the car to the west exit
lane=[]
for x0 in range(3300,-9000,-400):
    hs=U.SystemLibrary.box_overlap_actors(W,U.Vector(x0-200,-3700,80),U.Vector(210,95,55),OT,None,[car]) or []
    hs=[h.get_actor_label() for h in hs if "Landscape" not in h.get_class().get_name()]
    if hs: lane.append([x0,hs])
log["lane_blocked"]=lane
LES.save_current_level()
json.dump(log,open(os.path.join(OUT,"place.json"),"w"),indent=0,ensure_ascii=False,default=str)

