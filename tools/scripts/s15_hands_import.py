import unreal as U, json, os
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
H="/Game/Dvor2007/ThirdParty/Hands/MH_Male"; S="/Game/Dvor2007/ThirdParty/Smoke"
log={}
def imp(files,dest,opts=None):
    ts=[]
    for f in files:
        t=U.AssetImportTask(); t.filename=f; t.destination_path=dest; t.automated=True; t.save=False; t.replace_existing=True
        if opts: t.options=opts
        ts.append(t)
    AT.import_asset_tasks(ts)
    return [p for t in ts for p in t.imported_object_paths]
if EAL.does_directory_exist(H): EAL.delete_directory(H)
# skeletal mesh
log["sk"]=imp(["D:/dvor2007_work/hands/SKM_MH_Male.fbx"],H)
T="D:/tools/blender42_user/extensions/.user/user_default/mpfb/data/"
tex=imp([T+"skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png",T+"clothes/male_casualsuit02/male_casualsuit02_diffuse.png",T+"clothes/male_casualsuit02/male_casualsuit02_normal.png"],H+"/Textures")
log["tex"]=tex
def L(p): return EAL.load_asset(p)
for p in tex:
    a=L(p)
    if "normal" in p.lower(): a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property("srgb",False)
# master material (opaque, skin/cloth)
def master(path,translucent=False):
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    d,n=path.rsplit("/",1)
    return AT.create_asset(n,d,U.Material,U.MaterialFactoryNew())
m=master(H+"/M_DvorSkinCloth")
bc=MEL.create_material_expression(m,U.MaterialExpressionTextureSampleParameter2D,-700,-200); bc.set_editor_property("parameter_name","BaseColorTex")
tint=MEL.create_material_expression(m,U.MaterialExpressionVectorParameter,-700,0); tint.set_editor_property("parameter_name","Tint"); tint.set_editor_property("default_value",U.LinearColor(1,1,1,1))
mul=MEL.create_material_expression(m,U.MaterialExpressionMultiply,-350,-150)
MEL.connect_material_expressions(bc,"RGB",mul,"A"); MEL.connect_material_expressions(tint,"",mul,"B"); MEL.connect_material_property(mul,"",U.MaterialProperty.MP_BASE_COLOR)
nt=MEL.create_material_expression(m,U.MaterialExpressionTextureSampleParameter2D,-700,250); nt.set_editor_property("parameter_name","NormalTex"); nt.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
nt.set_editor_property("texture",L("/Engine/EngineMaterials/FlatNormal.FlatNormal") or None)
MEL.connect_material_property(nt,"RGB",U.MaterialProperty.MP_NORMAL)
r=MEL.create_material_expression(m,U.MaterialExpressionScalarParameter,-350,400); r.set_editor_property("parameter_name","Roughness"); r.set_editor_property("default_value",0.6); MEL.connect_material_property(r,"",U.MaterialProperty.MP_ROUGHNESS)
sp=MEL.create_material_expression(m,U.MaterialExpressionScalarParameter,-350,500); sp.set_editor_property("parameter_name","Specular"); sp.set_editor_property("default_value",0.35); MEL.connect_material_property(sp,"",U.MaterialProperty.MP_SPECULAR)
m.set_editor_property("used_with_skeletal_mesh",True)
MEL.recompile_material(m)
def mi(name,parent,texs,vec=None,sca=None):
    p=H+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    a=AT.create_asset(name,H,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(a,parent)
    for k,v in texs.items(): MEL.set_material_instance_texture_parameter_value(a,k,L(v))
    for k,v in (vec or {}).items(): MEL.set_material_instance_vector_parameter_value(a,k,v)
    for k,v in (sca or {}).items(): MEL.set_material_instance_scalar_parameter_value(a,k,v)
    return a
tp={os.path.basename(p).split(".")[0]:p for p in tex}
skin=mi("MI_MH_Skin",m,{"BaseColorTex":tp.get("middleage_lightskinned_male_diffuse")},{"Tint":U.LinearColor(1.0,0.93,0.88,1)},{"Roughness":0.55,"Specular":0.4})
cloth=mi("MI_MH_Sweater",m,{"BaseColorTex":tp.get("male_casualsuit02_diffuse"),"NormalTex":tp.get("male_casualsuit02_normal")},None,{"Roughness":0.85,"Specular":0.25})
sk=[p for p in log["sk"] if EAL.find_asset_data(p).asset_class_path.asset_name=="SkeletalMesh"]
log["sk_mesh"]=sk
if sk:
    s=L(sk[0]); mats=s.get_editor_property("materials"); out=[]
    for i,sm in enumerate(mats):
        nm=str(sm.material_slot_name)
        sm.set_editor_property("material_interface", cloth if "casualsuit" in nm.lower() else skin); out.append(nm)
    s.set_editor_property("materials",mats); log["slots"]=out
    sk_=s.get_editor_property("skeleton"); rs=s.get_editor_property("ref_skeleton") if False else None
    log["bones"]=[str(s.get_bone_name(i)) if hasattr(s,"get_bone_name") else "" for i in range(0)]
    b=s.get_bounds(); log["bounds"]=[round(b.box_extent.x),round(b.box_extent.y),round(b.box_extent.z)]
# smoke sprites (Kenney CC0)
K="D:/asset/smoking/kenney_smoke/PNG/White puff/"
st=imp([K+"whitePuff%02d.png"%i for i in (0,6,12,18)],S+"/Textures")
for p in st:
    a=L(p); a.set_editor_property("lod_group",U.TextureGroup.TEXTUREGROUP_EFFECTS)
sm=master(S+"/M_DvorSmokePuff")
sm.set_editor_property("blend_mode",U.BlendMode.BLEND_TRANSLUCENT); sm.set_editor_property("two_sided",True)
sm.set_editor_property("translucency_lighting_mode",U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
tx=MEL.create_material_expression(sm,U.MaterialExpressionTextureSampleParameter2D,-800,-100); tx.set_editor_property("parameter_name","Tex"); tx.set_editor_property("texture",L(st[0]))
tn=MEL.create_material_expression(sm,U.MaterialExpressionVectorParameter,-800,150); tn.set_editor_property("parameter_name","Tint"); tn.set_editor_property("default_value",U.LinearColor(0.6,0.6,0.62,1))
mc=MEL.create_material_expression(sm,U.MaterialExpressionMultiply,-450,-50); MEL.connect_material_expressions(tx,"RGB",mc,"A"); MEL.connect_material_expressions(tn,"",mc,"B"); MEL.connect_material_property(mc,"",U.MaterialProperty.MP_BASE_COLOR)
eb=MEL.create_material_expression(sm,U.MaterialExpressionScalarParameter,-800,300); eb.set_editor_property("parameter_name","Glow"); eb.set_editor_property("default_value",0.04)
me=MEL.create_material_expression(sm,U.MaterialExpressionMultiply,-300,150); MEL.connect_material_expressions(mc,"",me,"A"); MEL.connect_material_expressions(eb,"",me,"B"); MEL.connect_material_property(me,"",U.MaterialProperty.MP_EMISSIVE_COLOR)
op=MEL.create_material_expression(sm,U.MaterialExpressionScalarParameter,-800,450); op.set_editor_property("parameter_name","Opacity"); op.set_editor_property("default_value",0.3)
mo=MEL.create_material_expression(sm,U.MaterialExpressionMultiply,-450,400); MEL.connect_material_expressions(tx,"A",mo,"A"); MEL.connect_material_expressions(op,"",mo,"B")
df=MEL.create_material_expression(sm,U.MaterialExpressionDepthFade,-250,450); df.set_editor_property("fade_distance_default",12.0)
MEL.connect_material_expressions(mo,"",df,"Opacity")
MEL.connect_material_property(df,"",U.MaterialProperty.MP_OPACITY)
MEL.recompile_material(sm)
log["smoke_tex"]=st
for d in (H,S): EAL.save_directory(d,only_if_is_dirty=False,recursive=True)
json.dump(log,open(os.path.join(OUT,"hands_import.json"),"w"),indent=0,default=str)
