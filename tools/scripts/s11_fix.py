import unreal as U, os, sys, re, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); W=U.EditorLevelLibrary.get_editor_world(); U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
TAG="DVOR_STAGE11"; rm=[]
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if not (U.Name(TAG) in a.tags): continue
    loc=a.get_actor_location()
    if re.match(r"S11_Notice(Board|Paper)_[BD]",l) or re.match(r"S11_Tyre(Planter|Soil)_[56]$",l) or (l.startswith("S11_LeafDecal") and (abs(loc.x+2187)<6 or abs(loc.x-3637)<6)):
        rm.append(l); S.EAS.destroy_actor(a)
U.log("DVOR_S11F removed %d %s"%(len(rm),rm))
groundign=[a for a in S.EAS.get_all_level_actors() if a.get_actor_label().startswith(("Rain","S7_Rain","PPV","Sky"))]
def ground(x,y):
    h=U.SystemLibrary.line_trace_single(W,U.Vector(x,y,300),U.Vector(x,y,-200),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,groundign,U.DrawDebugTrace.NONE,True)
    t=h.to_tuple() if h else None
    if not t or not t[0]: return None,None
    return t[5].z,(t[9].get_actor_label() if t[9] else "?")
S.index("/Game/PostSovietWorld/Meshes")
wheel=U.load_asset(S._IDX["SM_Luaz_01_Wheel"]); CYL=U.load_asset("/Engine/BasicShapes/Cylinder")
bb=wheel.get_bounding_box(); sc=66.0/63.0; th=19*sc
D="/Game/Dvor2007/Materials/S11/"
cols=["MI_S11_TyrePaint_Ochre","MI_S11_TyrePaint_White","MI_S11_TyrePaint_Blue"]
n=0
for i,(x,y) in enumerate([(1700,-300),(1840,-265),(3200,-4300)]):
    gz,glab=ground(x,y)
    if gz is None or not glab.startswith("Lawn"): U.log("DVOR_S11F skip tyre %s %s"%((x,y),glab)); continue
    for nm,mesh,loc,rot,scl,mat in [("S11_TyrePlanter_%d"%(10+i),wheel,(x,y,gz+th*0.40),(90,0,0),(sc,sc,sc),cols[i%3]),("S11_TyreSoil_%d"%(10+i),CYL,(x,y,gz+th*0.55),(0,0,0),(0.3036,0.3036,0.03),"MI_S11_Soil")]:
        a=S.EAS.spawn_actor_from_object(mesh,U.Vector(*loc),U.Rotator(roll=rot[0],pitch=rot[1],yaw=rot[2])); a.set_actor_scale3d(U.Vector(*scl)); a.set_actor_label(nm); a.set_folder_path("Yard/Stage11"); a.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
        c=a.get_component_by_class(U.StaticMeshComponent); c.set_collision_profile_name("NoCollision")
        for k in range(c.get_num_materials()): c.set_material(k,U.load_asset(D+mat))
    n+=1
U.log("DVOR_S11F tyres added %d"%n)
S.save(); U.SystemLibrary.quit_editor()
