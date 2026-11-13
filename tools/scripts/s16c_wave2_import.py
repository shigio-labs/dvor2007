# -*- coding: utf-8 -*-
"""Stage16 courtyard: import Poly Haven + ambientCG wave2 textures/materials/gltf (CC0)."""
import unreal as U, os, json, glob, re
OUT=os.environ.get("DVOR_OUT","D:/dvor2007_work/auto")
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
ROOT="/Game/Dvor2007/ThirdParty/Wave2"
SRC="D:/dvor2007_work/leaves/wave2/"
log={"tex":{},"mi":[],"gltf":[],"hdr":None,"err":[],"licence":"CC0 Poly Haven + ambientCG"}

def L(p):
    return EAL.load_asset(p)

def ensure_dir(p):
    if not EAL.does_directory_exist(p):
        EAL.make_directory(p)

ensure_dir(ROOT)

# ---- texture import helper ----
CH_MAP=[
    (r"(?i)(Diffuse|BaseColor|Color|diff|albedo)(\.|_|$)", "BaseColor"),
    (r"(?i)(NormalGL|nor_gl|Normal(?!DX)|nrm)(\.|_|$)", "Normal"),
    (r"(?i)(Roughness|Rough|rough)(\.|_|$)", "Roughness"),
    (r"(?i)(AO|AmbientOcclusion|ao)(\.|_|$)", "AO"),
    (r"(?i)(Displacement|Disp|height)(\.|_|$)", "Displacement"),
    (r"(?i)(arm|ORM)(\.|_|$)", "ARM"),
]

def classify(path):
    b=os.path.basename(path)
    for pat,ch in CH_MAP:
        if re.search(pat,b): return ch
    return None

def import_set(name, folder_glob, dest_sub):
    dest=ROOT+"/"+dest_sub
    ensure_dir(dest)
    files=[]
    for g in folder_glob:
        files += glob.glob(g)
    files=sorted(set(files))
    if not files:
        log["err"].append("no files "+name); return {}
    tasks=[]; TEX={}
    for f in files:
        ch=classify(f)
        if ch is None: continue
        # skip DX normals if GL present
        if "NormalDX" in os.path.basename(f): continue
        t=U.AssetImportTask(); t.filename=f.replace("\\","/"); t.destination_path=dest
        t.automated=True; t.save=False; t.replace_existing=True; tasks.append((t,ch))
    todo=[t for t,_ in tasks if not EAL.does_asset_exist(t.destination_path+"/"+os.path.splitext(os.path.basename(t.filename))[0])]
    if todo: AT.import_asset_tasks(todo)
    for t,ch in tasks:
        paths=list(t.imported_object_paths) or [t.destination_path+"/"+os.path.splitext(os.path.basename(t.filename))[0]]
        for p in paths:
            a=L(p)
            if a is None: continue
            a.set_editor_property("lod_group", U.TextureGroup.TEXTUREGROUP_WORLD)
            if ch=="Normal":
                a.set_editor_property("compression_settings", U.TextureCompressionSettings.TC_NORMALMAP)
                a.set_editor_property("srgb", False)
            elif ch!="BaseColor":
                a.set_editor_property("compression_settings", U.TextureCompressionSettings.TC_MASKS)
                a.set_editor_property("srgb", False)
            TEX[ch]=a
    log["tex"][name]=sorted(TEX.keys())
    return TEX

def master_opaque(path):
    if EAL.does_asset_exist(path): return L(path)
    d,n=path.rsplit("/",1)
    return AT.create_asset(n,d,U.Material,U.MaterialFactoryNew())

def E(m,cls,x,y,**kw):
    e=MEL.create_material_expression(m,cls,x,y)
    for k,v in kw.items(): e.set_editor_property(k,v)
    return e

def C(a,ao,b,bi): MEL.connect_material_expressions(a,ao,b,bi)

def build_opaque(m, TEX, wet=0.35, desat=0.25, tint=(0.55,0.5,0.42,1)):
    # clear old exprs
    try:
        for e in list(MEL.get_material_expressions(m)): MEL.delete_material_expression(m,e)
    except Exception: pass
    tc=E(m,U.MaterialExpressionTextureCoordinate,-1400,0)
    til=E(m,U.MaterialExpressionScalarParameter,-1400,120,parameter_name="Tiling",default_value=1.0)
    uv=E(m,U.MaterialExpressionMultiply,-1200,40); C(tc,"",uv,"A"); C(til,"",uv,"B")
    bc=E(m,U.MaterialExpressionTextureSampleParameter2D,-950,-350,parameter_name="BaseColorTex",texture=TEX.get("BaseColor"))
    C(uv,"",bc,"UVs")
    ds=E(m,U.MaterialExpressionDesaturation,-700,-350); C(bc,"RGB",ds,"")
    dsp=E(m,U.MaterialExpressionScalarParameter,-950,-200,parameter_name="Desat",default_value=desat); C(dsp,"",ds,"Fraction")
    tintv=E(m,U.MaterialExpressionVectorParameter,-700,-200,parameter_name="Tint",default_value=U.LinearColor(*tint))
    wetp=E(m,U.MaterialExpressionScalarParameter,-700,-80,parameter_name="Wet",default_value=wet)
    dk=E(m,U.MaterialExpressionLinearInterpolate,-500,-120); dk.set_editor_property("const_a",1.0); dk.set_editor_property("const_b",0.55); C(wetp,"",dk,"Alpha")
    m1=E(m,U.MaterialExpressionMultiply,-480,-350); C(ds,"",m1,"A"); C(tintv,"",m1,"B")
    m2=E(m,U.MaterialExpressionMultiply,-300,-330); C(m1,"",m2,"A"); C(dk,"",m2,"B")
    MEL.connect_material_property(m2,"",U.MaterialProperty.MP_BASE_COLOR)
    nt=E(m,U.MaterialExpressionTextureSampleParameter2D,-950,-50,parameter_name="NormalTex",texture=TEX.get("Normal") or L("/Engine/EngineMaterials/FlatNormal.FlatNormal"))
    try: nt.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    except Exception: pass
    C(uv,"",nt,"UVs"); MEL.connect_material_property(nt,"RGB",U.MaterialProperty.MP_NORMAL)
    # roughness from Rough or ARM.G
    if "Roughness" in TEX:
        rt=E(m,U.MaterialExpressionTextureSampleParameter2D,-950,180,parameter_name="RoughTex",texture=TEX["Roughness"])
        try: rt.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_MASKS)
        except Exception: pass
        C(uv,"",rt,"UVs"); rchan="R"
    elif "ARM" in TEX:
        rt=E(m,U.MaterialExpressionTextureSampleParameter2D,-950,180,parameter_name="ARMTex",texture=TEX["ARM"])
        try: rt.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_MASKS)
        except Exception: pass
        C(uv,"",rt,"UVs"); rchan="G"
    else:
        rt=E(m,U.MaterialExpressionConstant,-950,180); rt.set_editor_property("r",0.7); rchan=""
    wr=E(m,U.MaterialExpressionScalarParameter,-700,280,parameter_name="WetRough",default_value=0.28)
    if rchan:
        rl=E(m,U.MaterialExpressionLinearInterpolate,-500,180); C(rt,rchan,rl,"A"); C(wr,"",rl,"B"); C(wetp,"",rl,"Alpha")
        MEL.connect_material_property(rl,"",U.MaterialProperty.MP_ROUGHNESS)
    else:
        MEL.connect_material_property(wr,"",U.MaterialProperty.MP_ROUGHNESS)
    sp=E(m,U.MaterialExpressionScalarParameter,-500,320,parameter_name="Specular",default_value=0.5)
    MEL.connect_material_property(sp,"",U.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    return m

def mi(name, parent, TEX, sca, vec):
    p=ROOT+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    a=AT.create_asset(name,ROOT,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(a, parent)
    for pn,ch in (("BaseColorTex","BaseColor"),("NormalTex","Normal"),("RoughTex","Roughness"),("ARMTex","ARM"),("AOTex","AO")):
        if ch in TEX: MEL.set_material_instance_texture_parameter_value(a,pn,TEX[ch])
    for n,v in sca.items(): MEL.set_material_instance_scalar_parameter_value(a,n,v)
    for n,v in vec.items(): MEL.set_material_instance_vector_parameter_value(a,n,U.LinearColor(*v))
    log["mi"].append(p)
    return a

# Import key surface sets
SETS={
 "WitheredGrass":([SRC+"withered_grass/*.jpg"],"PH/WitheredGrass",0.25,0.35,(0.50,0.45,0.32,1),1.5),
 "BrownMudLeaves":([SRC+"brown_mud_leaves_01/*.jpg"],"PH/BrownMudLeaves",0.55,0.30,(0.58,0.50,0.40,1),1.2),
 "DryDecayLeaves":([SRC+"dry_decay_leaves/*.jpg"],"PH/DryDecayLeaves",0.45,0.35,(0.55,0.48,0.38,1),1.3),
 "WinterLeaves":([SRC+"winter_leaves/*.jpg"],"PH/WinterLeaves",0.50,0.40,(0.52,0.48,0.42,1),1.2),
 "LeavesForest":([SRC+"leaves_forest_ground/*.jpg"],"PH/LeavesForest",0.45,0.30,(0.56,0.48,0.36,1),1.2),
 "MuddyTracks":([SRC+"muddy_tracks/*.jpg"],"PH/MuddyTracks",0.65,0.20,(0.48,0.42,0.36,1),1.0),
 "BrownMud02":([SRC+"brown_mud_02/*.jpg"],"PH/BrownMud02",0.60,0.20,(0.50,0.44,0.38,1),1.0),
 "BrownMud03":([SRC+"brown_mud_03/*.jpg"],"PH/BrownMud03",0.55,0.20,(0.48,0.42,0.36,1),1.0),
 "Asphalt03":([SRC+"asphalt_03/*.jpg"],"PH/Asphalt03",0.70,0.15,(0.42,0.42,0.44,1),0.6),
 "Asphalt04":([SRC+"asphalt_04/*.jpg"],"PH/Asphalt04",0.65,0.15,(0.40,0.40,0.42,1),0.6),
 "BarkDebris":([SRC+"bark_debris_01/*.jpg"],"PH/BarkDebris",0.30,0.25,(0.50,0.45,0.38,1),1.5),
 "ForestLeaves03":([SRC+"forest_leaves_03/*.jpg"],"PH/ForestLeaves03",0.45,0.30,(0.55,0.48,0.36,1),1.2),
 "ACG_Asphalt004":([SRC+"Asphalt004/*Color*.jpg",SRC+"Asphalt004/*NormalGL*.jpg",SRC+"Asphalt004/*Roughness*.jpg",SRC+"Asphalt004/*Ambient*.jpg"],"ACG/Asphalt004",0.70,0.10,(0.40,0.40,0.42,1),0.7),
 "ACG_Ground048":([SRC+"Ground048/*Color*.jpg",SRC+"Ground048/*NormalGL*.jpg",SRC+"Ground048/*Roughness*.jpg",SRC+"Ground048/*Ambient*.jpg"],"ACG/Ground048",0.50,0.25,(0.52,0.46,0.38,1),1.0),
 "ACG_Moss001":([SRC+"Moss001/*Color*.jpg",SRC+"Moss001/*NormalGL*.jpg",SRC+"Moss001/*Roughness*.jpg",SRC+"Moss001/*Ambient*.jpg"],"ACG/Moss001",0.35,0.20,(0.45,0.48,0.36,1),2.0),
 "ACG_Ground037":([SRC+"Ground037/*Color*.jpg",SRC+"Ground037/*NormalGL*.jpg",SRC+"Ground037/*Roughness*.jpg",SRC+"Ground037/*Ambient*.jpg"],"ACG/Ground037",0.55,0.20,(0.50,0.44,0.36,1),1.0),
}

M_SURF=master_opaque(ROOT+"/M_Wave2_Surface")
# build once with placeholder then instances override textures
first=None
for name,(globs,dest,wet,desat,tint,tiling) in SETS.items():
    TEX=import_set(name, globs, dest)
    if not TEX.get("BaseColor"):
        log["err"].append("no BC "+name); continue
    if first is None:
        build_opaque(M_SURF, TEX, wet=wet, desat=desat, tint=tint)
        first=name
    mi("MI_W2_"+name, M_SURF, TEX, {"Tiling":tiling,"Wet":wet,"Desat":desat,"WetRough":0.25,"Specular":0.45 if "Asphalt" in name else 0.4}, {"Tint":tint})

# Also create soft decal MIs reusing Megascans leaf decal master if present
MD=L("/Game/Dvor2007/ThirdParty/Megascans/Autumn/M_DvorLeafDecal")
if MD:
    for name in ("BrownMudLeaves","DryDecayLeaves","WinterLeaves","LeavesForest","BarkDebris","WitheredGrass","MuddyTracks"):
        TEX_path=ROOT+"/PH/"+name if name in ("WitheredGrass","BrownMudLeaves","DryDecayLeaves","WinterLeaves","LeavesForest","MuddyTracks","BarkDebris") else None
        # load from log tex by re-import set already done — pull from MI
        pass
    # make decal MIs pointing at PH textures already imported
    def load_tex(sub, ch_keys):
        d=ROOT+"/"+sub
        out={}
        if not EAL.does_directory_exist(d): return out
        for p in EAL.list_assets(d, False, True):
            ch=classify(p)
            if ch: out[ch]=L(p)
        return out
    for name,sub,sca,vec in [
        ("MI_W2Decal_BrownMudLeaves","PH/BrownMudLeaves",{"Tiling":1.2,"Desat":0.3,"Wet":0.55,"UseOpacityTex":0,"OpacityMul":0.92,"EdgeFalloff":1.2},{"Tint":(0.58,0.50,0.40,1)}),
        ("MI_W2Decal_DryDecay","PH/DryDecayLeaves",{"Tiling":1.3,"Desat":0.35,"Wet":0.45,"UseOpacityTex":0,"OpacityMul":0.9,"EdgeFalloff":1.25},{"Tint":(0.55,0.48,0.38,1)}),
        ("MI_W2Decal_WinterLeaves","PH/WinterLeaves",{"Tiling":1.2,"Desat":0.4,"Wet":0.5,"UseOpacityTex":0,"OpacityMul":0.88,"EdgeFalloff":1.3},{"Tint":(0.52,0.48,0.42,1)}),
        ("MI_W2Decal_MuddyTracks","PH/MuddyTracks",{"Tiling":1.0,"Desat":0.2,"Wet":0.7,"UseOpacityTex":0,"OpacityMul":0.85,"EdgeFalloff":1.4},{"Tint":(0.48,0.42,0.36,1)}),
        ("MI_W2Decal_WitheredGrass","PH/WitheredGrass",{"Tiling":1.8,"Desat":0.35,"Wet":0.3,"UseOpacityTex":0,"OpacityMul":0.8,"EdgeFalloff":1.35},{"Tint":(0.50,0.45,0.32,1)}),
        ("MI_W2Decal_BarkDebris","PH/BarkDebris",{"Tiling":1.5,"Desat":0.25,"Wet":0.35,"UseOpacityTex":0,"OpacityMul":0.85,"EdgeFalloff":1.3},{"Tint":(0.50,0.45,0.38,1)}),
    ]:
        TEX=load_tex(sub, None)
        if not TEX.get("BaseColor"): log["err"].append("decal miss "+name); continue
        p=ROOT+"/"+name
        if EAL.does_asset_exist(p): EAL.delete_asset(p)
        a=AT.create_asset(name,ROOT,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(a, MD)
        for pn,ch in (("BaseColorTex","BaseColor"),("NormalTex","Normal"),("RoughTex","Roughness"),("AOTex","AO"),("OpacityTex","Opacity")):
            if ch in TEX: MEL.set_material_instance_texture_parameter_value(a,pn,TEX[ch])
        for n,v in sca.items(): MEL.set_material_instance_scalar_parameter_value(a,n,v)
        for n,v in vec.items(): MEL.set_material_instance_vector_parameter_value(a,n,U.LinearColor(*v))
        log["mi"].append(p)

# Import glTF props
for label,gltf in [
    ("CardboardBox", SRC+"cardboard_box_01/gltf_1k/cardboard_box_01_1k.gltf"),
    ("DryBranches", SRC+"dry_branches_medium_01/gltf_1k/dry_branches_medium_01_1k.gltf"),
    ("DeadBranch", SRC+"dead_quiver_branch_01/gltf_1k/dead_quiver_branch_01_1k.gltf"),
    ("MossClump", SRC+"moss_01/gltf_1k/moss_01_1k.gltf"),
]:
    if not os.path.exists(gltf):
        log["err"].append("missing gltf "+gltf); continue
    dest=ROOT+"/Props/"+label
    ensure_dir(dest)
    t=U.AssetImportTask(); t.filename=gltf.replace("\\","/"); t.destination_path=dest
    t.automated=True; t.save=True; t.replace_existing=True
    try:
        t.options=U.InterchangeGenericAssetsPipeline() if False else None
    except Exception: pass
    AT.import_asset_tasks([t])
    log["gltf"].append([label, list(t.imported_object_paths) if t.imported_object_paths else []])

# HDRI
hdr=SRC+"misty_dawn/misty_dawn_1k.hdr"
if os.path.exists(hdr):
    dest=ROOT+"/HDRI"
    ensure_dir(dest)
    t=U.AssetImportTask(); t.filename=hdr.replace("\\","/"); t.destination_path=dest
    t.automated=True; t.save=True; t.replace_existing=True
    AT.import_asset_tasks([t])
    paths=list(t.imported_object_paths) or []
    log["hdr"]=paths[0] if paths else dest+"/misty_dawn_1k"
    # try make sky material / cubemap usage later in fill

EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
json.dump(log, open(os.path.join(OUT,"wave2_import.json"),"w"), indent=0, default=str)
U.log("DVOR_S16C_W2 mi=%d gltf=%d err=%d hdr=%s"%(len(log["mi"]),len(log["gltf"]),len(log["err"]),str(log["hdr"])))
U.SystemLibrary.quit_editor()
