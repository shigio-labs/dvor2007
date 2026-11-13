import unreal as U, json, os, sys, re
OUT=os.environ["DVOR_OUT"]
MEL=U.MaterialEditingLibrary
AR=U.AssetRegistryHelpers.get_asset_registry()
r={}
def matinfo(p):
    m=U.load_asset(p)
    if m is None: return {"missing":p}
    d={"cls":m.get_class().get_name()}
    if isinstance(m,U.MaterialInstanceConstant):
        d["parent"]=m.parent.get_path_name() if m.parent else None
        d["sc"]={str(x.parameter_info.name):round(x.parameter_value,3) for x in m.scalar_parameter_values}
        d["vec"]={str(x.parameter_info.name):[round(x.parameter_value.r,3),round(x.parameter_value.g,3),round(x.parameter_value.b,3)] for x in m.vector_parameter_values}
        d["tex"]={str(x.parameter_info.name):(x.parameter_value.get_path_name() if x.parameter_value else None) for x in m.texture_parameter_values}
        base=m.get_base_material()
    else: base=m
    try: d["used_tex"]=[t.get_path_name() for t in MEL.get_used_textures(m)]
    except Exception as e: d["used_tex"]=str(e)
    d["base"]=base.get_path_name()
    try:
        d["base_sc"]=[str(x) for x in MEL.get_scalar_parameter_names(base)]
        d["base_vec"]=[str(x) for x in MEL.get_vector_parameter_names(base)]
        d["base_tex"]=[str(x) for x in MEL.get_texture_parameter_names(base)]
        d["nexpr"]=MEL.get_num_material_expressions(base)
        d["blend"]=str(base.get_editor_property("blend_mode")); d["shading"]=str(base.get_editor_property("shading_model"))
    except Exception as e: d["err"]=str(e)
    return d
pats=["/Game/Dvor2007/Materials/Instances/MI_Panel_515_W1_0_D","/Game/Dvor2007/Materials/Instances/MI_Panel_515_W1_0_L2","/Game/Dvor2007/Materials/Instances/MI_Col_PanelCore","/Game/Dvor2007/Materials/Instances/MI_Glass_BalconyGlass","/Game/Dvor2007/Materials/Instances/MI_Col_BalconyParapet"]
for p in pats: r[p]=matinfo(p)
# car meshes
for mp in ["Car","gaz24_low","Plane"]:
    pass
L=U.EditorLevelLibrary
import sys; sys.path.append(r"D:\dvor2007_work\scripts"); import s8_lib as S
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
cars={}; roads=[]
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if l in("Car_Parked_00","Car_Parked_03","Car_Parked_05","Car_LuAZ_01","Car_Parked_02","Car_Parked_06","Car_Parked_07","Car_Parked_08"):
        c=a.get_component_by_class(U.StaticMeshComponent); sm=c.static_mesh
        e={"mesh":sm.get_path_name(),"ovr":[ (m.get_path_name() if m else None) for m in c.get_editor_property("override_materials")],"slots":[]}
        for i,sl in enumerate(sm.static_materials):
            mi=c.get_material(i); e["slots"].append([str(sl.material_slot_name), mi.get_path_name() if mi else None])
        try: e["uvch"]=sm.get_num_uv_channels(0)
        except Exception as ex: e["uvch"]=str(ex)
        cars[l]=e
        for s in e["slots"]:
            if s[1] and s[1] not in r: r[s[1].split(".")[0]]=matinfo(s[1].split(".")[0])
    if a.get_level().get_outer().get_name()=="L_Courtyard" and re.search(r"road|asph|drive|puddle|wet|ground",l,re.I):
        c=a.get_component_by_class(U.StaticMeshComponent)
        if c and c.static_mesh:
            mm=c.get_material(0); roads.append([l,c.static_mesh.get_name(),mm.get_path_name() if mm else None])
            if mm and mm.get_path_name().split(".")[0] not in r: r[mm.get_path_name().split(".")[0]]=matinfo(mm.get_path_name().split(".")[0])
tx={}
for p in ["/Game/Dvor2007/Textures/Generated/T_Panel_515_W1_0","/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Albedo","/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Normal","/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Rough","/Game/Dvor2007/Textures/Generated/T_Facade_Panel_A","/Game/PostSovietWorld/Textures/T_Balcony01Var01_BC","/Game/PostSovietWorld/Textures/T_Dirt_02","/Game/Dvor2007/ThirdParty/car_vaz2104/vaz2104-BODY_Body_BaseColor"]:
    t=U.load_asset(p)
    if t: tx[p]=[t.blueprint_get_size_x(),t.blueprint_get_size_y(),bool(t.srgb),str(t.compression_settings)]
    else: tx[p]="missing"
r["_cars"]=cars; r["_roads"]=roads; r["_tex"]=tx
json.dump(r,open(os.path.join(OUT,"p2.json"),"w"),indent=1,ensure_ascii=False)
U.log("DVOR_S11P2 ok %d"%len(r)); U.SystemLibrary.quit_editor()

