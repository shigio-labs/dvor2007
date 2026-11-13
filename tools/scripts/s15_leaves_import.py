import unreal as U, json, os, glob, re
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
R="/Game/Dvor2007/ThirdParty/Megascans/Autumn"
SRC="D:/dvor2007_work/leaves/src/"
SETS={"Scatter":"autumn_leaves_scatter_sj2n22l_8k","BirchSurf":"birch_autumn_leaves_tigpdd0aw_8k","BirchAtlas":"birch_rhrjktp2_4k","DryLitter":"dry_leaves_litter_sg3mgln_8k",
"Fallen":"fallen_autumn_leaves_udroceikw_8k","Mulch":"forest_mulch_tjmnaerdy_8k","Maple":"maple_leaf_qkgmi2_4k","Moist":"moist_fallen_leaves_rmqlw0p0_4k","Poplar":"poplar_leaf_patches_shdiqqh_8k","WetSoil":"wet_soil_ground_shqnchva_8k"}
log={"tex":{},"err":[]}
def L(p): return EAL.load_asset(p)
TEX={}
for k,d in SETS.items():
    files=sorted(glob.glob(SRC+d+"/*.jpg"))
    ts=[]
    for f in files:
        t=U.AssetImportTask(); t.filename=f.replace("\\","/"); t.destination_path=R+"/"+k; t.automated=True; t.save=False; t.replace_existing=True; ts.append(t)
    todo=[t for t in ts if not EAL.does_asset_exist(t.destination_path+"/"+os.path.splitext(os.path.basename(t.filename))[0])]
    if todo: AT.import_asset_tasks(todo)
    TEX[k]={}
    for t in ts:
        for p in (list(t.imported_object_paths) or [t.destination_path+"/"+os.path.splitext(os.path.basename(t.filename))[0]]):
            m=re.search(r"_(BaseColor|Normal|Roughness|AO|Opacity|Translucency)(\.|$)",p)
            if not m: continue
            ch=m.group(1); a=L(p); TEX[k][ch]=a
            a.set_editor_property("lod_group",U.TextureGroup.TEXTUREGROUP_WORLD)
            if ch=="Normal":
                a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property("srgb",False)
            elif ch!="BaseColor":
                a.set_editor_property("compression_settings",U.TextureCompressionSettings.TC_MASKS); a.set_editor_property("srgb",False)
    log["tex"][k]=sorted(TEX[k].keys())
WHITE=L("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"); FLAT=L("/Engine/EngineMaterials/FlatNormal.FlatNormal")
def master(path):
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    d,n=path.rsplit("/",1); return AT.create_asset(n,d,U.Material,U.MaterialFactoryNew())
def E(m,cls,x,y,**kw):
    e=MEL.create_material_expression(m,cls,x,y)
    for k,v in kw.items(): e.set_editor_property(k,v)
    return e
def C(a,ao,b,bi): MEL.connect_material_expressions(a,ao,b,bi)
def P(m,n,x,y,v): return E(m,U.MaterialExpressionScalarParameter,x,y,parameter_name=n,default_value=v)
def TP(m,n,x,y,tex,normal=False):
    e=E(m,U.MaterialExpressionTextureSampleParameter2D,x,y,parameter_name=n,texture=tex)
    if normal: e.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    elif tex is not None and n!="BaseColorTex": e.set_editor_property("sampler_type",U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    return e
def graph(m,decal):
    tc=E(m,U.MaterialExpressionTextureCoordinate,-1600,0)
    til=P(m,"Tiling",-1600,120,1.0); uv=E(m,U.MaterialExpressionMultiply,-1400,40); C(tc,"",uv,"A"); C(til,"",uv,"B")
    bc=TP(m,"BaseColorTex",-1150,-400,TEX["Poplar"]["BaseColor"]); C(uv,"",bc,"UVs")
    ds=E(m,U.MaterialExpressionDesaturation,-850,-400); C(bc,"RGB",ds,""); dsp=P(m,"Desat",-1100,-250,0.3); C(dsp,"",ds,"Fraction")
    tint=E(m,U.MaterialExpressionVectorParameter,-850,-250,parameter_name="Tint",default_value=U.LinearColor(0.62,0.52,0.40,1))
    wet=P(m,"Wet",-850,-120,0.4)
    dk=E(m,U.MaterialExpressionLinearInterpolate,-650,-160); dk.set_editor_property("const_a",1.0); dk.set_editor_property("const_b",0.62); C(wet,"",dk,"Alpha")
    m1=E(m,U.MaterialExpressionMultiply,-600,-400); C(ds,"",m1,"A"); C(tint,"",m1,"B")
    m2=E(m,U.MaterialExpressionMultiply,-420,-380); C(m1,"",m2,"A"); C(dk,"",m2,"B")
    MEL.connect_material_property(m2,"",U.MaterialProperty.MP_BASE_COLOR)
    nt=TP(m,"NormalTex",-1150,-60,TEX["Poplar"]["Normal"],True); C(uv,"",nt,"UVs"); MEL.connect_material_property(nt,"RGB",U.MaterialProperty.MP_NORMAL)
    rt=TP(m,"RoughTex",-1150,160,TEX["Poplar"]["Roughness"]); C(uv,"",rt,"UVs")
    wr=P(m,"WetRough",-850,260,0.32)
    rl=E(m,U.MaterialExpressionLinearInterpolate,-600,180); C(rt,"R",rl,"A"); C(wr,"",rl,"B"); C(wet,"",rl,"Alpha")
    MEL.connect_material_property(rl,"",U.MaterialProperty.MP_ROUGHNESS)
    sp=P(m,"Specular",-600,320,0.45); MEL.connect_material_property(sp,"",U.MaterialProperty.MP_SPECULAR)
    ot=TP(m,"OpacityTex",-1150,420,TEX["Poplar"]["Opacity"]); C(uv,"",ot,"UVs")
    if decal:
        at=TP(m,"AOTex",-1150,640,TEX["Poplar"]["AO"]); C(uv,"",at,"UVs")
        cen=E(m,U.MaterialExpressionConstant2Vector,-1600,800,r=0.5,g=0.5)
        sb=E(m,U.MaterialExpressionSubtract,-1400,760); C(tc,"",sb,"A"); C(cen,"",sb,"B")
        ln=E(m,U.MaterialExpressionLength,-1250,760); C(sb,"",ln,"")
        x2=E(m,U.MaterialExpressionMultiply,-1100,760); x2.set_editor_property("const_b",2.0); C(ln,"",x2,"A")
        om=E(m,U.MaterialExpressionOneMinus,-950,760); C(x2,"",om,"")
        sat=E(m,U.MaterialExpressionSaturate,-820,760); C(om,"",sat,"")
        fo=P(m,"EdgeFalloff",-950,900,1.3); pw=E(m,U.MaterialExpressionPower,-700,760); C(sat,"",pw,"Base"); C(fo,"",pw,"Exponent")
        # breakup by AO: mask = sat((radial*1.6 - (1-ao)) * 3)
        r16=E(m,U.MaterialExpressionMultiply,-560,760); r16.set_editor_property("const_b",1.6); C(pw,"",r16,"A")
        oao=E(m,U.MaterialExpressionOneMinus,-820,640); C(at,"R",oao,"")
        sb2=E(m,U.MaterialExpressionSubtract,-430,700); C(r16,"",sb2,"A"); C(oao,"",sb2,"B")
        x3=E(m,U.MaterialExpressionMultiply,-300,700); x3.set_editor_property("const_b",3.0); C(sb2,"",x3,"A")
        s3=E(m,U.MaterialExpressionSaturate,-180,700); C(x3,"",s3,"")
        # opacity-texture branch also gets a soft edge (sqrt radial) to hide decal box borders
        sq=E(m,U.MaterialExpressionSquareRoot,-560,560); C(sat,"",sq,"")
        ob=E(m,U.MaterialExpressionMultiply,-430,500); C(ot,"R",ob,"A"); C(sq,"",ob,"B")
        uo=P(m,"UseOpacityTex",-430,420,1.0)
        lp=E(m,U.MaterialExpressionLinearInterpolate,-60,560); C(s3,"",lp,"A"); C(ob,"",lp,"B"); C(uo,"",lp,"Alpha")
        om2=P(m,"OpacityMul",-60,700,0.9); fin=E(m,U.MaterialExpressionMultiply,100,560); C(lp,"",fin,"A"); C(om2,"",fin,"B")
        MEL.connect_material_property(fin,"",U.MaterialProperty.MP_OPACITY)
    else:
        MEL.connect_material_property(ot,"R",U.MaterialProperty.MP_OPACITY_MASK)
md=master(R+"/M_DvorLeafDecal")
md.set_editor_property("material_domain",U.MaterialDomain.MD_DEFERRED_DECAL)
md.set_editor_property("blend_mode",U.BlendMode.BLEND_TRANSLUCENT)
try: md.set_editor_property("decal_blend_mode",U.DecalBlendMode.DBM_TRANSLUCENT)
except Exception as ex: log["err"].append("dbm "+str(ex))
graph(md,True); MEL.recompile_material(md)
mc=master(R+"/M_DvorLeafCard")
mc.set_editor_property("blend_mode",U.BlendMode.BLEND_MASKED); mc.set_editor_property("two_sided",True); mc.set_editor_property("opacity_mask_clip_value",0.4)
graph(mc,False); MEL.recompile_material(mc)
def mi(name,parent,k,sca,vec,extra_tex=None):
    p=R+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    a=AT.create_asset(name,R,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(a,parent)
    t=TEX[k]
    for pn,ch in (("BaseColorTex","BaseColor"),("NormalTex","Normal"),("RoughTex","Roughness"),("OpacityTex","Opacity"),("AOTex","AO")):
        if ch in t: MEL.set_material_instance_texture_parameter_value(a,pn,t[ch])
    for n,v in sca.items(): MEL.set_material_instance_scalar_parameter_value(a,n,v)
    for n,v in vec.items(): MEL.set_material_instance_vector_parameter_value(a,n,U.LinearColor(*v))
    return a.get_path_name()
C_=U.LinearColor
made=[]
# decals with opacity map (patches / strips / scatter)
made.append(mi("MI_LeafDecal_Poplar",md,"Poplar",{"Desat":0.35,"Wet":0.5,"UseOpacityTex":1,"OpacityMul":0.95},{"Tint":(0.60,0.50,0.36,1)}))
made.append(mi("MI_LeafDecal_DryLitter",md,"DryLitter",{"Desat":0.30,"Wet":0.30,"UseOpacityTex":1,"OpacityMul":1.0},{"Tint":(0.55,0.47,0.36,1)}))
made.append(mi("MI_LeafDecal_Scatter",md,"Scatter",{"Desat":0.55,"Wet":0.5,"UseOpacityTex":1,"OpacityMul":0.85},{"Tint":(0.62,0.48,0.34,1)}))
# soft blends from surface scans (radial + AO breakup)
made.append(mi("MI_LeafBlend_Moist",md,"Moist",{"Tiling":5.0,"Desat":0.20,"Wet":0.7,"UseOpacityTex":0,"OpacityMul":0.95,"EdgeFalloff":1.1},{"Tint":(0.70,0.62,0.52,1)}))
made.append(mi("MI_LeafBlend_Fallen",md,"Fallen",{"Tiling":1.5,"Desat":0.35,"Wet":0.45,"UseOpacityTex":0,"OpacityMul":0.95,"EdgeFalloff":1.2},{"Tint":(0.58,0.50,0.40,1)}))
made.append(mi("MI_LeafBlend_Birch",md,"BirchSurf",{"Tiling":1.5,"Desat":0.25,"Wet":0.45,"UseOpacityTex":0,"OpacityMul":0.95,"EdgeFalloff":1.2},{"Tint":(0.62,0.55,0.42,1)}))
made.append(mi("MI_LeafBlend_Mulch",md,"Mulch",{"Tiling":1.5,"Desat":0.30,"Wet":0.55,"UseOpacityTex":0,"OpacityMul":0.9,"EdgeFalloff":1.3},{"Tint":(0.60,0.56,0.50,1)}))
made.append(mi("MI_LeafBlend_WetSoil",md,"WetSoil",{"Tiling":1.5,"Desat":0.25,"Wet":0.75,"UseOpacityTex":0,"OpacityMul":0.85,"EdgeFalloff":1.4},{"Tint":(0.62,0.58,0.52,1)}))
# 3D leaf cards
made.append(mi("MI_LeafCard_Maple",mc,"Maple",{"Desat":0.40,"Wet":0.45},{"Tint":(0.62,0.50,0.34,1)}))
made.append(mi("MI_LeafCard_Birch",mc,"BirchAtlas",{"Desat":0.30,"Wet":0.45},{"Tint":(0.60,0.52,0.38,1)}))
log["mis"]=made
EAL.save_directory(R,only_if_is_dirty=False,recursive=True)
json.dump(log,open(os.path.join(OUT,"leaves_import.json"),"w"),indent=0,default=str)
U.log("DVOR_LEAVES import done mis=%d err=%d"%(len(made),len(log["err"])))