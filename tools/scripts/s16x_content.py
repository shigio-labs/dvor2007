import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
R="/Game/Dvor2007/FX/Blood"; RS="/Game/Dvor2007/FX/Screen"
log={"err":[]}
def E(m,cls,x,y,**kw):
    e=MEL.create_material_expression(m,cls,x,y)
    for k,v in kw.items(): e.set_editor_property(k,v)
    return e
def C(a,ao,b,bi): MEL.connect_material_expressions(a,ao,b,bi)
def P(m,n,x,y,v): return E(m,U.MaterialExpressionScalarParameter,x,y,parameter_name=n,default_value=v)
def master(path):
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    d,n=path.rsplit("/",1); return AT.create_asset(n,d,U.Material,U.MaterialFactoryNew())
TX=[]
for i in range(4):
    f="D:/dvor2007_work/s16x/blood/T_Blood_Splat%d.png"%i; p=R+"/T_Blood_Splat%d"%i
    if not EAL.does_asset_exist(p):
        t=U.AssetImportTask(); t.filename=f; t.destination_path=R; t.automated=True; t.save=False; t.replace_existing=True; AT.import_asset_tasks([t])
    a=EAL.load_asset(p); a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_MASKS); a.set_editor_property("srgb",False)
    a.set_editor_property("lod_group",U.TextureGroup.TEXTUREGROUP_WORLD); TX.append(a)
# decal
md=master(R+"/M_DvorBloodDecal")
md.set_editor_property("material_domain",U.MaterialDomain.MD_DEFERRED_DECAL); md.set_editor_property("blend_mode",U.BlendMode.BLEND_TRANSLUCENT)
tx=E(md,U.MaterialExpressionTextureSampleParameter2D,-900,0,parameter_name="Mask",texture=TX[0]); tx.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_MASKS)
dk=E(md,U.MaterialExpressionVectorParameter,-900,-300,parameter_name="Dark",default_value=U.LinearColor(0.045,0.0,0.0,1))
lt=E(md,U.MaterialExpressionVectorParameter,-900,-180,parameter_name="Fresh",default_value=U.LinearColor(0.20,0.004,0.004,1))
bl=E(md,U.MaterialExpressionLinearInterpolate,-500,-250); C(dk,"",bl,"A"); C(lt,"",bl,"B"); C(tx,"R",bl,"Alpha")
MEL.connect_material_property(bl,"",U.MaterialProperty.MP_BASE_COLOR)
rg=E(md,U.MaterialExpressionLinearInterpolate,-500,0); rg.set_editor_property("const_a",0.35); rg.set_editor_property("const_b",0.07); C(tx,"R",rg,"Alpha")
MEL.connect_material_property(rg,"",U.MaterialProperty.MP_ROUGHNESS)
sp=P(md,"Specular",-500,120,0.5); MEL.connect_material_property(sp,"",U.MaterialProperty.MP_SPECULAR)
cov=P(md,"Coverage",-900,250,1.0); om=E(md,U.MaterialExpressionOneMinus,-700,250); C(cov,"",om,"")
sb=E(md,U.MaterialExpressionSubtract,-500,220); C(tx,"R",sb,"A"); C(om,"",sb,"B")
x4=E(md,U.MaterialExpressionMultiply,-350,220); x4.set_editor_property("const_b",4.0); C(sb,"",x4,"A")
st=E(md,U.MaterialExpressionSaturate,-220,220); C(x4,"",st,"")
omul=P(md,"OpacityMul",-350,360,0.95); m1=E(md,U.MaterialExpressionMultiply,-80,260); C(st,"",m1,"A"); C(omul,"",m1,"B")
try:
    lo=E(md,U.MaterialExpressionDecalLifetimeOpacity,-350,480); m2=E(md,U.MaterialExpressionMultiply,60,300); C(m1,"",m2,"A"); C(lo,"",m2,"B"); fin=m2
except Exception as ex: log["err"].append("lifetime "+str(ex)); fin=m1
MEL.connect_material_property(fin,"",U.MaterialProperty.MP_OPACITY)
MEL.recompile_material(md)
mis=[]
for i in range(4):
    n="MI_Blood_Splat%d"%i; p=R+"/"+n
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    a=AT.create_asset(n,R,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(a,md)
    MEL.set_material_instance_texture_parameter_value(a,"Mask",TX[i]); mis.append(a.get_path_name())
# droplet
mdp=master(R+"/M_DvorBloodDrop")
c=E(mdp,U.MaterialExpressionVectorParameter,-400,0,parameter_name="Color",default_value=U.LinearColor(0.13,0.0,0.0,1)); MEL.connect_material_property(c,"",U.MaterialProperty.MP_BASE_COLOR)
r=P(mdp,"Roughness",-400,150,0.12); MEL.connect_material_property(r,"",U.MaterialProperty.MP_ROUGHNESS)
s=P(mdp,"Specular",-400,250,0.6); MEL.connect_material_property(s,"",U.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(mdp)
# CRT screen (render target fed at runtime)
ms=master(RS+"/M_DvorScreen")
ms.set_editor_property("shading_model",U.MaterialShadingModel.MSM_UNLIT)
st2=E(ms,U.MaterialExpressionTextureSampleParameter2D,-600,0,parameter_name="Tex",texture=EAL.load_asset("/Engine/EngineResources/DefaultTexture.DefaultTexture"))
bo=P(ms,"Boost",-600,200,2.2); mm=E(ms,U.MaterialExpressionMultiply,-300,50); C(st2,"RGB",mm,"A"); C(bo,"",mm,"B")
MEL.connect_material_property(mm,"",U.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(ms)
EAL.save_directory(R,only_if_is_dirty=False,recursive=True); EAL.save_directory(RS,only_if_is_dirty=False,recursive=True)
log["mis"]=mis
# bedroom: remove the oval picture/mirror hanging on the wall carpet (L_Flat only)
S.LES.load_level("/Game/Dvor2007/Maps/L_Flat")
gone=[]
for a in S.EAS.get_all_level_actors():
    if a.get_actor_label() in ("Picture_OverBed","Picture_OverBed_part01"):
        gone.append(a.get_actor_label()); S.EAS.destroy_actor(a)
log["removed"]=gone
if gone: log["saved"]=S.LES.save_current_level()
json.dump(log,open(os.path.join(OUT,"content.json"),"w"),indent=0,default=str)
U.log("DVOR_S16X content mis=%d removed=%s err=%s"%(len(mis),gone,log["err"]))
