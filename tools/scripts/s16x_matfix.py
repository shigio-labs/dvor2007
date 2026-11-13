import unreal as U, os, sys, json
OUT=os.environ["DVOR_OUT"]
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary; AR=U.AssetRegistryHelpers.get_asset_registry()
log={"err":[],"reparent":[]}
def E(m,cls,x,y,**kw):
    e=MEL.create_material_expression(m,cls,x,y)
    for k,v in kw.items(): e.set_editor_property(k,v)
    return e
def C(a,ao,b,bi): MEL.connect_material_expressions(a,ao,b,bi)
def P(m,n,x,y,v): return E(m,U.MaterialExpressionScalarParameter,x,y,parameter_name=n,default_value=v)
def master(path):
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    d,n=path.rsplit("/",1); return AT.create_asset(n,d,U.Material,U.MaterialFactoryNew())
SH="/Game/Dvor2007/ThirdParty/Cars/_Shared"
MK={}
for n in ("White","Black"):
    p=SH+"/T_Dvor%sMask"%n
    if not EAL.does_asset_exist(p):
        t=U.AssetImportTask(); t.filename="D:/dvor2007_work/s16x/T_Dvor%sMask.png"%n; t.destination_path=SH; t.automated=True; t.save=False; t.replace_existing=True; AT.import_asset_tasks([t])
    a=EAL.load_asset(p); a.set_editor_property("srgb",False); a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_MASKS); MK[n]=a; EAL.save_asset(p)
# 1) car PBR master v2 (Masks samplers with linear defaults) + reparent the instances of the broken v1
m=master(SH+"/M_DvorCarPBR2")
bc=E(m,U.MaterialExpressionTextureSampleParameter2D,-800,-300,parameter_name="BaseColorTex",texture=EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
tint=E(m,U.MaterialExpressionVectorParameter,-800,-100,parameter_name="Tint",default_value=U.LinearColor(1,1,1,1))
mul=E(m,U.MaterialExpressionMultiply,-500,-250); C(bc,"RGB",mul,"A"); C(tint,"",mul,"B"); MEL.connect_material_property(mul,"",U.MaterialProperty.MP_BASE_COLOR)
nt=E(m,U.MaterialExpressionTextureSampleParameter2D,-800,100,parameter_name="NormalTex",texture=EAL.load_asset("/Engine/EngineMaterials/FlatNormal")); nt.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
MEL.connect_material_property(nt,"RGB",U.MaterialProperty.MP_NORMAL)
for nm,prop,y,d in [("RoughTex",U.MaterialProperty.MP_ROUGHNESS,350,"White"),("MetalTex",U.MaterialProperty.MP_METALLIC,600,"Black"),("AOTex",U.MaterialProperty.MP_AMBIENT_OCCLUSION,850,"White")]:
    t=E(m,U.MaterialExpressionTextureSampleParameter2D,-800,y,parameter_name=nm,texture=MK[d]); t.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    MEL.connect_material_property(t,"R",prop)
MEL.recompile_material(m); EAL.save_asset(SH+"/M_DvorCarPBR2")
old=EAL.load_asset(SH+"/M_DvorCarPBR")
for ad in AR.get_assets_by_path("/Game/Dvor2007/ThirdParty/Cars",recursive=True):
    if str(ad.asset_class_path.asset_name)!="MaterialInstanceConstant": continue
    mi=ad.get_asset()
    if mi.get_editor_property("parent")==old:
        MEL.set_material_instance_parent(mi,m); MEL.update_material_instance(mi); EAL.save_asset(mi.get_path_name()); log["reparent"].append(mi.get_name())
# 2) blood decal: explicit decal blend mode
md=EAL.load_asset("/Game/Dvor2007/FX/Blood/M_DvorBloodDecal")
md.set_editor_property("material_domain",U.MaterialDomain.MD_DEFERRED_DECAL); md.set_editor_property("blend_mode",U.BlendMode.BLEND_TRANSLUCENT)
try: md.set_editor_property("decal_blend_mode",U.DecalBlendMode.DBM_TRANSLUCENT)
except Exception as ex: log["err"].append("dbm "+str(ex))
MEL.recompile_material(md); EAL.save_asset(md.get_path_name())
# 3) screen material: UV swap/flip params, CRT vignette, flicker
RS="/Game/Dvor2007/FX/Screen"
ms=master(RS+"/M_DvorScreen")
ms.set_editor_property("shading_model",U.MaterialShadingModel.MSM_UNLIT)
tc=E(ms,U.MaterialExpressionTextureCoordinate,-1500,0)
mr=E(ms,U.MaterialExpressionComponentMask,-1300,-80,r=True,g=False,b=False,a=False); C(tc,"",mr,"")
mg=E(ms,U.MaterialExpressionComponentMask,-1300,40,r=False,g=True,b=False,a=False); C(tc,"",mg,"")
sw=E(ms,U.MaterialExpressionAppendVector,-1150,0); C(mg,"",sw,"A"); C(mr,"",sw,"B")
swp=P(ms,"SwapUV",-1150,140,0.0); uvs=E(ms,U.MaterialExpressionLinearInterpolate,-1000,0); C(tc,"",uvs,"A"); C(sw,"",uvs,"B"); C(swp,"",uvs,"Alpha")
fu=P(ms,"FlipU",-1000,160,0.0); fv=P(ms,"FlipV",-1000,240,0.0); fl=E(ms,U.MaterialExpressionAppendVector,-850,180); C(fu,"",fl,"A"); C(fv,"",fl,"B")
om=E(ms,U.MaterialExpressionOneMinus,-850,60); C(uvs,"",om,"")
uv=E(ms,U.MaterialExpressionLinearInterpolate,-700,0); C(uvs,"",uv,"A"); C(om,"",uv,"B"); C(fl,"",uv,"Alpha")
tx=E(ms,U.MaterialExpressionTextureSampleParameter2D,-500,0,parameter_name="Tex",texture=MK["Black"]); tx.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_MASKS)
C(uv,"",tx,"UVs")
cen=E(ms,U.MaterialExpressionConstant2Vector,-700,300,r=0.5,g=0.5); sb=E(ms,U.MaterialExpressionSubtract,-550,300); C(uv,"",sb,"A"); C(cen,"",sb,"B")
ln=E(ms,U.MaterialExpressionLength,-420,300); C(sb,"",ln,"")
vk=P(ms,"Vignette",-420,420,1.15); vm=E(ms,U.MaterialExpressionMultiply,-300,300); C(ln,"",vm,"A"); C(vk,"",vm,"B")
vo=E(ms,U.MaterialExpressionOneMinus,-180,300); C(vm,"",vo,""); vs=E(ms,U.MaterialExpressionSaturate,-60,300); C(vo,"",vs,"")
bo=P(ms,"Boost",-300,150,2.2); fk=P(ms,"Flicker",-300,220,1.0)
m1=E(ms,U.MaterialExpressionMultiply,-150,0); C(tx,"RGB",m1,"A"); C(bo,"",m1,"B")
m2=E(ms,U.MaterialExpressionMultiply,0,0); C(m1,"",m2,"A"); C(vs,"",m2,"B")
m3=E(ms,U.MaterialExpressionMultiply,150,0); C(m2,"",m3,"A"); C(fk,"",m3,"B")
glass=E(ms,U.MaterialExpressionVectorParameter,0,150,parameter_name="GlassTint",default_value=U.LinearColor(0.004,0.008,0.005,1))
ad=E(ms,U.MaterialExpressionAdd,300,40); C(m3,"",ad,"A"); C(glass,"",ad,"B")
MEL.connect_material_property(ad,"",U.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(ms); EAL.save_asset(RS+"/M_DvorScreen")
json.dump(log,open(os.path.join(OUT,"matfix.json"),"w"),indent=0,default=str)
U.log("DVOR_S16X matfix reparent=%s err=%s"%(log["reparent"],log["err"]))
