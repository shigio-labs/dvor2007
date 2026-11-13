import unreal as U, json, os, re
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary; AT=U.AssetToolsHelpers.get_asset_tools()
log=[]
SH="/Game/Dvor2007/ThirdParty/Cars/_Shared"
def master():
    p=SH+"/M_DvorCarPBR"
    if EAL.does_asset_exist(p): return EAL.load_asset(p)
    m=AT.create_asset("M_DvorCarPBR",SH,U.Material,U.MaterialFactoryNew())
    def tex(name,x,y,st=None):
        n=MEL.create_material_expression(m,U.MaterialExpressionTextureSampleParameter2D,x,y)
        n.set_editor_property("parameter_name",name)
        if st is not None: n.set_editor_property("sampler_type",st)
        return n
    bc=tex("BaseColorTex",-800,-300)
    tint=MEL.create_material_expression(m,U.MaterialExpressionVectorParameter,-800,-100); tint.set_editor_property("parameter_name","Tint"); tint.set_editor_property("default_value",U.LinearColor(1,1,1,1))
    mul=MEL.create_material_expression(m,U.MaterialExpressionMultiply,-500,-250)
    MEL.connect_material_expressions(bc,"RGB",mul,"A"); MEL.connect_material_expressions(tint,"",mul,"B")
    MEL.connect_material_property(mul,"",U.MaterialProperty.MP_BASE_COLOR)
    nt=tex("NormalTex",-800,100,U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    nt.set_editor_property("texture",EAL.load_asset("/Engine/EngineMaterials/FlatNormal"))
    MEL.connect_material_property(nt,"RGB",U.MaterialProperty.MP_NORMAL)
    for nm,prop,y in [("RoughTex",U.MaterialProperty.MP_ROUGHNESS,350),("MetalTex",U.MaterialProperty.MP_METALLIC,600),("AOTex",U.MaterialProperty.MP_AMBIENT_OCCLUSION,850)]:
        t=tex(nm,-800,y,U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        MEL.connect_material_property(t,"R",prop)
    for n in [bc]:
        n.set_editor_property("texture",EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    for n in m.get_editor_property("expressions") if hasattr(m,"expressions") else []: pass
    MEL.recompile_material(m); EAL.save_asset(p)
    return m
def imptex(f,dest,normal=False,linear=False):
    t=U.AssetImportTask(); t.filename=f; t.destination_path=dest; t.automated=True; t.replace_existing=True; t.save=False
    AT.import_asset_tasks([t]); a=EAL.load_asset(t.imported_object_paths[0])
    if normal: a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property("srgb",False)
    if linear: a.set_editor_property("srgb",False); a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_MASKS)
    a.set_editor_property("max_texture_size",2048)
    return a
M=master()
# --- GAZ-24 PBR
G="/Game/Dvor2007/ThirdParty/Cars/Gaz24"; TD="D:/asset/car/gaz-24 (1)/textures/"
def mi(name,dest,texs):
    p=dest+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m=AT.create_asset(name,dest,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew()); m.set_editor_property("parent",M)
    for k,v in texs.items(): MEL.set_material_instance_texture_parameter_value(m,k,v)
    MEL.update_material_instance(m); return m
for pre,mesh in [("gaz24","gaz24_low"),("wheels","wheel_01")]:
    t={"BaseColorTex":imptex(TD+pre+"_albedo."+("jpeg" if pre=="gaz24" else "jpg"),G+"/Textures"),
       "NormalTex":imptex(TD+pre+"_normal.png",G+"/Textures",normal=True),
       "RoughTex":imptex(TD+pre+"_roughness."+("jpeg" if pre=="gaz24" else "jpg"),G+"/Textures",linear=True),
       "MetalTex":imptex(TD+pre+"_metallic."+("jpeg" if pre=="gaz24" else "jpg"),G+"/Textures",linear=True)}
    if pre=="gaz24": t["AOTex"]=imptex(TD+"gaz24_AO.jpeg",G+"/Textures",linear=True)
    m=mi("MI_Gaz24_"+pre,G,t)
    sm=EAL.load_asset(G+"/"+mesh); sm.set_material(0,m)
    ns=sm.get_editor_property("nanite_settings"); ns.enabled=False; sm.set_editor_property("nanite_settings",ns)
    log.append(["gaz24",mesh,m.get_name()])
# --- colour fixes on Interchange glTF MIs
def setcol(path,c,metal=None,rough=None):
    m=EAL.load_asset(path)
    MEL.set_material_instance_vector_parameter_value(m,"BaseColorFactor",U.LinearColor(c[0],c[1],c[2],1))
    if metal is not None: MEL.set_material_instance_scalar_parameter_value(m,"MetallicFactor",metal)
    if rough is not None: MEL.set_material_instance_scalar_parameter_value(m,"RoughnessFactor",rough)
    MEL.update_material_instance(m); log.append(["col",path.split("/")[-1],c])
base="/Game/Dvor2007/ThirdParty/Cars/"
setcol(base+"Matiz/Matiz/Materials/Car_Paint.Car_Paint",(0.42,0.02,0.02),0.6,0.3)
setcol(base+"Matiz/Matiz/Materials/rear_brake_light.rear_brake_light",(0.5,0.0,0.0))
setcol(base+"Lada2110/Lada2110/Materials/remapelegybody128__sec_env_2_spec.remapelegybody128__sec_env_2_spec",(0.06,0.02,0.12),0.5,0.35)
vz=base+"Vaz2106/Vaz2106/Materials/"
for p in EAL.list_assets(vz,recursive=False):
    a=EAL.load_asset(p)
    if not isinstance(a,U.MaterialInstanceConstant): continue
    if len(a.texture_parameter_values)>0 or any(str(v.parameter_info.name)=="BaseColorFactor" for v in a.vector_parameter_values): continue
    n=a.get_name(); h=re.search(r"FF([0-9A-Fa-f]{6})",n)
    if h:
        r,g,b=[int(h.group(1)[i:i+2],16)/255.0 for i in (0,2,4)]; c=[x**2.2 for x in (r,g,b)]
    elif "стоп" in n.lower(): c=(0.5,0.0,0.0)
    elif "поворот" in n.lower(): c=(0.8,0.3,0.0)
    elif "glow" in n.lower(): c=(0.9,0.8,0.6)
    else: c=(0.55,0.55,0.55)
    setcol(a.get_path_name(),c)
# final check: every MI/material on the car meshes has a texture or a colour
bad=[]
for d in ["Matiz","Gaz3102","Lada2110","Vaz2106","Uaz469","CoveredCar","W124","Gaz24"]:
    for p in EAL.list_assets(base+d,recursive=True):
        a=EAL.load_asset(p)
        if isinstance(a,U.MaterialInstanceConstant):
            if a.parent and "FBXLegacy" in a.parent.get_path_name(): continue
            if len(a.texture_parameter_values)==0 and not any(str(v.parameter_info.name) in ("BaseColorFactor","Tint") for v in a.vector_parameter_values): bad.append(d+"/"+a.get_name())
    EAL.save_directory(base+d,only_if_is_dirty=False,recursive=True)
EAL.save_directory(SH,only_if_is_dirty=False,recursive=True)
json.dump({"log":log,"still_default":bad},open(os.path.join(OUT,"mat_fix.json"),"w"),indent=0,ensure_ascii=False)
