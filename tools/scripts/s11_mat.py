import unreal as U, os, json
OUT=os.environ.get("DVOR_OUT",r"D:\dvor2007_work\s11")
MEL=U.MaterialEditingLibrary; AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary
DIR="/Game/Dvor2007/Materials/S11"
log=[]
def L(s): log.append(s); U.log("DVOR_S11M "+s)
def tex(p): 
    t=U.load_asset(p); 
    if t is None: L("MISSING_TEX "+p)
    return t
def new_mat(name):
    p=DIR+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m=AT.create_asset(name,DIR,U.Material,U.MaterialFactoryNew()); return m
def E(m,cls,x,y): return MEL.create_material_expression(m,cls,x,y)
def sp(m,name,v,x,y):
    e=E(m,U.MaterialExpressionScalarParameter,x,y); e.set_editor_property("parameter_name",name); e.set_editor_property("default_value",v); return e
def vp(m,name,c,x,y):
    e=E(m,U.MaterialExpressionVectorParameter,x,y); e.set_editor_property("parameter_name",name); e.set_editor_property("default_value",U.LinearColor(*c)); return e
def tp(m,name,t,st,x,y):
    e=E(m,U.MaterialExpressionTextureObjectParameter,x,y); e.set_editor_property("parameter_name",name); e.set_editor_property("texture",t); e.set_editor_property("sampler_type",st); return e
def custom(m,code,ins,outtype,extra,x,y,desc):
    c=E(m,U.MaterialExpressionCustom,x,y)
    c.set_editor_property("code",code); c.set_editor_property("output_type",outtype); c.set_editor_property("description",desc)
    arr=[]
    for n in ins:
        ci=U.CustomInput(); ci.set_editor_property("input_name",n); arr.append(ci)
    c.set_editor_property("inputs",arr)
    outs=[]
    for n,t in extra:
        co=U.CustomOutput(); co.set_editor_property("output_name",n); co.set_editor_property("output_type",t); outs.append(co)
    c.set_editor_property("additional_outputs",outs)
    return c
def con(a,ao,b,bi):
    ok=MEL.connect_material_expressions(a,ao,b,bi)
    if not ok: L("CONNECT_FAIL %s.%s -> %s.%s"%(a.get_name(),ao,b.get_name(),bi))
    return ok
def prop(a,ao,p):
    ok=MEL.connect_material_property(a,ao,p)
    if not ok: L("PROP_FAIL %s %s"%(ao,p))
F1=U.CustomMaterialOutputType.CMOT_FLOAT1; F2=U.CustomMaterialOutputType.CMOT_FLOAT2; F3=U.CustomMaterialOutputType.CMOT_FLOAT3
ST=U.MaterialSamplerType
T_PANEL=tex("/Game/Dvor2007/Textures/Generated/T_Panel_515_W1_0")
T_CA=tex("/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Albedo")
T_CN=tex("/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Normal")
T_CR=tex("/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/PH_precast_concrete_wall_Rough")
T_DIRT=tex("/Game/PostSovietWorld/Textures/T_Dirt_02")
CODE_A='''float2 uv = UV0;
if (Swap > 0.5) uv = uv.yx;
if (Flip.x > 0.5) uv.x = 1.0 - uv.x;
if (Flip.y > 0.5) uv.y = 1.0 - uv.y;
uv = uv * Til.xy + Off.xy;
float L = dot(Texture2DSampleBias(BaseTex, BaseTexSampler, uv, 1.0).rgb, float3(0.3,0.59,0.11));
H = smoothstep(0.12, 0.22, L);
return uv;'''
CODE_B='''float3 W = float3(0.3,0.59,0.11);
float3 bt = Texture2DSample(BaseTex,BaseTexSampler,UV).rgb;
float L = dot(bt,W);
float2 f = frac(UV);
float e = min(min(f.x,1.0-f.x),min(f.y,1.0-f.y));
float r1 = frac(PIR*13.37+0.123);
float r2 = frac(PIR*71.93+0.517);
float r3 = frac(PIR*5.71+0.29);
float seamZ = 1.0 - smoothstep(0.010, 0.020, e);
float glass = (1.0 - smoothstep(0.14, 0.22, L)) * (1.0 - seamZ);
float gB = 1.0 - smoothstep(0.22, 0.34, dot(Texture2DSampleBias(BaseTex,BaseTexSampler,UV,4.0).rgb,W));
float frame = smoothstep(0.50,0.55,L) * saturate(gB*4.0) * (1.0-glass);
float3 btP = Texture2DSample(BaseTex,BaseTexSampler,UVP).rgb;
float LP = dot(btP,W);
float glassP = 1.0 - smoothstep(0.14,0.22,LP);
float reveal = saturate(glass - glassP);
float pane = glass*(1.0-reveal);
float along = WP.x + WP.y;
float2 wuv = float2(along, -WP.z) / 300.0;
float3 cA = Texture2DSample(ConcA,ConcASampler,wuv).rgb;
float3 cAb = Texture2DSampleBias(ConcA,ConcASampler,wuv,7.0).rgb;
float hp = dot(cA/(cAb+0.03), float3(0.333,0.333,0.334));
float detail = lerp(1.0, clamp(hp,0.6,1.4), 0.35);
float big = Texture2DSampleBias(Dirt,DirtSampler, WP.xy/12000.0, 2.0).r;
float2 nn = normalize(N.xy + float2(0.0001,0.0001));
float side = dot(nn, float2(0.6,0.8));
float3 cool = float3(0.30,0.31,0.315);
float3 warm = float3(0.37,0.345,0.305);
float3 ochre = float3(0.39,0.335,0.285);
float3 base = lerp(cool, warm, saturate((big-0.3)*2.0));
base = lerp(base, ochre, saturate(side)*0.35*SideVar);
base = lerp(base, cool*0.92, saturate(-side)*0.4*SideVar);
base *= Tint.rgb;
float tone = clamp(L/0.42, 0.75, 1.15);
float3 col = base * lerp(1.0, tone, 0.5) * detail * (0.95 + 0.10*r1);
float s = Texture2DSample(Dirt,DirtSampler,float2(along/160.0, WP.z/2600.0)).r;
float streak = saturate((s-0.40)*2.2);
float u1 = 1.0 - smoothstep(0.22,0.34,dot(Texture2DSampleBias(BaseTex,BaseTexSampler,UV-float2(0,0.10),3.0).rgb,W));
float u2 = 1.0 - smoothstep(0.22,0.34,dot(Texture2DSampleBias(BaseTex,BaseTexSampler,UV-float2(0,0.20),3.0).rgb,W));
float sill = saturate(max(u1*0.9, u2*0.5)) * (1.0-gB);
float dirt = saturate(streak*0.30 + sill*(0.25+streak*0.9)) * Age;
col = lerp(col, col*float3(0.58,0.56,0.53), dirt);
float ground = 1.0 - smoothstep(15.0, 150.0, WP.z);
col = lerp(col, col*float3(0.62,0.57,0.50), ground*0.55*Age);
float fresh = step(0.70, r2);
float sw = 1.0 - smoothstep(0.003+0.005*fresh, 0.009+0.008*fresh, e);
float3 mastic = lerp(float3(0.10,0.10,0.098), float3(0.26,0.255,0.24), fresh);
col = lerp(col, mastic, sw*0.85);
float3 fc = float3(0.40,0.385,0.35);
if (r3 > 0.55) fc = float3(0.60,0.60,0.58);
if (r3 > 0.88) fc = float3(0.26,0.19,0.13);
col = lerp(col, fc, frame);
float curtain = saturate((LP-0.06)*12.0);
float3 cc = lerp(float3(0.28,0.26,0.22), float3(0.14,0.11,0.085), frac(r1*3.7));
float3 gcol = lerp(float3(0.010,0.011,0.013), cc*0.45, curtain);
col = lerp(col, gcol, pane);
col = lerp(col, base*0.5, reveal);
float cr = Texture2DSample(ConcR,ConcRSampler,wuv).r;
Rough = lerp(lerp(0.85, cr, 0.5), 0.55, frame);
Rough = lerp(Rough, 0.07, pane);
float2 ns = Texture2DSample(ConcN,ConcNSampler,wuv).rg*2.0-1.0;
ns *= 0.6*(1.0-glass)*(1.0-frame);
Nrm = float3(ns, sqrt(saturate(1.0-dot(ns,ns))));
Spec = lerp(0.35, 0.5, pane);
Emis = pane * EC.rgb * ES * EM * (0.5 + curtain);
return col;'''
def build_facade():
    m=new_mat("M_Dvor_Facade")
    m.set_editor_property("used_with_instanced_static_meshes",True)
    tc=E(m,U.MaterialExpressionTextureCoordinate,-1600,0)
    bt=tp(m,"BaseTex",T_PANEL,ST.SAMPLERTYPE_COLOR,-1600,150)
    til=vp(m,"Tiling",(1,1,0,0),-1600,300); off=vp(m,"UVOffset",(0,0,0,0),-1600,450); fl=vp(m,"FlipUV",(0,0,0,0),-1600,600); sw=sp(m,"UVSwap",0,-1600,750)
    A=custom(m,CODE_A,["UV0","Til","Off","Flip","Swap","BaseTex"],F2,[("H",F1)],-1200,200,"DvorFacadeUV")
    for s,n in [(tc,"UV0"),(til,"Til"),(off,"Off"),(fl,"Flip"),(sw,"Swap"),(bt,"BaseTex")]: con(s,"",A,n)
    bo=E(m,U.MaterialExpressionBumpOffset,-900,200); bo.set_editor_property("reference_plane",1.0)
    dr=sp(m,"DepthRatio",0.025,-1200,450)
    con(A,"",bo,"Coordinate"); con(A,"H",bo,"Height"); con(dr,"",bo,"HeightRatioInput")
    ca=tp(m,"ConcA",T_CA,ST.SAMPLERTYPE_COLOR,-900,500); cn=tp(m,"ConcN",T_CN,ST.SAMPLERTYPE_NORMAL,-900,650); cr=tp(m,"ConcR",T_CR,ST.SAMPLERTYPE_MASKS,-900,800); di=tp(m,"Dirt",T_DIRT,ST.SAMPLERTYPE_COLOR,-900,950)
    wp=E(m,U.MaterialExpressionWorldPosition,-900,1100); nw=E(m,U.MaterialExpressionVertexNormalWS,-900,1200); pir=E(m,U.MaterialExpressionPerInstanceRandom,-900,1300)
    em=sp(m,"EmissiveMask",0,-900,1400); es=sp(m,"EmissiveStrength",7,-900,1500); ec=vp(m,"EmissiveColor",(0.95,0.85,0.7,1),-900,1600)
    age=sp(m,"Age",1.0,-900,1700); tint=vp(m,"Tint",(1,1,1,1),-900,1800); sv=sp(m,"SideVar",1.0,-900,1900)
    B=custom(m,CODE_B,["BaseTex","ConcA","ConcN","ConcR","Dirt","UV","UVP","WP","N","PIR","EM","ES","EC","Age","Tint","SideVar"],F3,[("Rough",F1),("Nrm",F3),("Spec",F1),("Emis",F3)],-400,400,"DvorFacadeMain")
    for s,o,n in [(bt,"","BaseTex"),(ca,"","ConcA"),(cn,"","ConcN"),(cr,"","ConcR"),(di,"","Dirt"),(A,"","UV"),(bo,"","UVP"),(wp,"","WP"),(nw,"","N"),(pir,"","PIR"),(em,"","EM"),(es,"","ES"),(ec,"","EC"),(age,"","Age"),(tint,"","Tint"),(sv,"","SideVar")]: con(s,o,B,n)
    P=U.MaterialProperty
    prop(B,"",P.MP_BASE_COLOR); prop(B,"Rough",P.MP_ROUGHNESS); prop(B,"Nrm",P.MP_NORMAL); prop(B,"Spec",P.MP_SPECULAR); prop(B,"Emis",P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); L("facade built nexpr=%d"%MEL.get_num_material_expressions(m)); return m
CODE_IV='''float r = frac(PIR*17.13+0.37);
float3 c = Tint.rgb;
if (r < PB) c = ColB.rgb; else if (r < PB+PC) c = ColC.rgb; else if (r < PB+PC+PD) c = ColD.rgb;
c *= 0.92 + 0.16*frac(PIR*91.7+0.11);
float s = Texture2DSample(Dirt,DirtSampler,float2((WP.x+WP.y)/120.0, WP.z/1800.0)).r;
float d = saturate((s-0.45)*2.0)*Age;
c = lerp(c, c*float3(0.6,0.58,0.55), d*0.6);
Rough = saturate(RoughMin + 0.1*d);
return c;'''
def build_instvar():
    m=new_mat("M_Dvor_InstVar"); m.set_editor_property("used_with_instanced_static_meshes",True)
    pir=E(m,U.MaterialExpressionPerInstanceRandom,-900,0); wp=E(m,U.MaterialExpressionWorldPosition,-900,100)
    t=vp(m,"Tint",(0.5,0.5,0.5,1),-900,200); b=vp(m,"ColB",(0.33,0.42,0.46,1),-900,300); c=vp(m,"ColC",(0.36,0.44,0.34,1),-900,400); d=vp(m,"ColD",(0.55,0.47,0.32,1),-900,500)
    pb=sp(m,"PB",0.0,-900,600); pc=sp(m,"PC",0.0,-900,700); pd=sp(m,"PD",0.0,-900,800); age=sp(m,"Age",1.0,-900,900); rm=sp(m,"RoughMin",0.8,-900,1000)
    di=tp(m,"Dirt",T_DIRT,ST.SAMPLERTYPE_COLOR,-900,1100); met=sp(m,"Metallic",0.0,-400,600)
    C=custom(m,CODE_IV,["PIR","WP","Tint","ColB","ColC","ColD","PB","PC","PD","Age","RoughMin","Dirt"],F3,[("Rough",F1)],-400,300,"DvorInstVar")
    for s,n in [(pir,"PIR"),(wp,"WP"),(t,"Tint"),(b,"ColB"),(c,"ColC"),(d,"ColD"),(pb,"PB"),(pc,"PC"),(pd,"PD"),(age,"Age"),(rm,"RoughMin"),(di,"Dirt")]: con(s,"",C,n)
    P=U.MaterialProperty; prop(C,"",P.MP_BASE_COLOR); prop(C,"Rough",P.MP_ROUGHNESS); prop(met,"",P.MP_METALLIC)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); L("instvar built"); return m
CODE_CP='''float h = WP.z - Ground;
float mud = (1.0 - smoothstep(8.0, 42.0, h)) * Age;
float s = Texture2DSample(Dirt,DirtSampler,float2((WP.x+WP.y)/90.0, WP.z/60.0)).r;
float dust = saturate((s-0.35)*1.5)*0.25*Age;
float3 c = lerp(Paint.rgb, float3(0.17,0.15,0.12), saturate(mud*0.85 + dust*0.3));
Rough = lerp(PRough, 0.9, saturate(mud + dust));
CC = 0.35 + 0.25*(1.0 - saturate(mud + dust*2.0)) * CCAmt;
return c;'''
def build_carpaint():
    m=new_mat("M_Dvor_CarPaint"); pass
    wp=E(m,U.MaterialExpressionWorldPosition,-900,0); paint=vp(m,"Paint",(0.5,0.5,0.5,1),-900,100); pr=sp(m,"PRough",0.45,-900,200); age=sp(m,"Age",1.0,-900,300)
    g=sp(m,"Ground",0.0,-900,400); cca=sp(m,"CCAmt",0.5,-900,500); di=tp(m,"Dirt",T_DIRT,ST.SAMPLERTYPE_COLOR,-900,600); ccr=sp(m,"CCRough",0.25,-400,700); met=sp(m,"Metallic",0.0,-400,800)
    C=custom(m,CODE_CP,["WP","Paint","PRough","Age","Ground","CCAmt","Dirt"],F3,[("Rough",F1),("CC",F1)],-400,200,"DvorCarPaint")
    for s,n in [(wp,"WP"),(paint,"Paint"),(pr,"PRough"),(age,"Age"),(g,"Ground"),(cca,"CCAmt"),(di,"Dirt")]: con(s,"",C,n)
    P=U.MaterialProperty; prop(C,"",P.MP_BASE_COLOR); prop(C,"Rough",P.MP_ROUGHNESS); prop(C,"CC",P.MP_SPECULAR); prop(met,"",P.MP_METALLIC)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); L("carpaint built"); return m
def mic(name,parent,sc={},vec={},tx={}):
    p=DIR+"/"+name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    mi=AT.create_asset(name,DIR,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent",parent)
    for k,v in sc.items(): MEL.set_material_instance_scalar_parameter_value(mi,k,v)
    for k,v in vec.items(): MEL.set_material_instance_vector_parameter_value(mi,k,U.LinearColor(*v))
    for k,v in tx.items(): MEL.set_material_instance_texture_parameter_value(mi,k,U.load_asset(v))
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); return mi
fac=build_facade(); iv=build_instvar(); cp=build_carpaint()
AR=U.AssetRegistryHelpers.get_asset_registry()
n=0; uvs=set(); skipped=[]
for a in AR.get_assets_by_path("/Game/Dvor2007/Materials/Instances",False):
    nm=str(a.asset_name)
    if not nm.startswith("MI_Panel_"): continue
    mi=U.load_asset(str(a.package_name))
    if not isinstance(mi,U.MaterialInstanceConstant): continue
    bt=None
    for tv in mi.texture_parameter_values:
        if str(tv.parameter_info.name)=="BaseTex": bt=tv.parameter_value
    if bt is None or not bt.get_name().startswith("T_Panel_"): skipped.append(nm); continue
    for sv in mi.scalar_parameter_values:
        if str(sv.parameter_info.name)=="UVSwap": uvs.add(("swap",sv.parameter_value))
    for vv in mi.vector_parameter_values:
        if str(vv.parameter_info.name) in("Tiling","FlipUV","UVOffset"): uvs.add((str(vv.parameter_info.name),round(vv.parameter_value.r,3),round(vv.parameter_value.g,3)))
    mi.set_editor_property("parent",fac)
    ser=nm.split("_")[2]
    if ser=="464": MEL.set_material_instance_vector_parameter_value(mi,"Tint",U.LinearColor(1.04,1.0,0.94,1)); MEL.set_material_instance_scalar_parameter_value(mi,"DepthRatio",0.03)
    elif ser=="P44": MEL.set_material_instance_vector_parameter_value(mi,"Tint",U.LinearColor(1.08,1.06,1.03,1)); MEL.set_material_instance_scalar_parameter_value(mi,"Age",0.7); MEL.set_material_instance_scalar_parameter_value(mi,"DepthRatio",0.02)
    else: MEL.set_material_instance_scalar_parameter_value(mi,"DepthRatio",0.025)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); n+=1
L("panels reparented=%d skipped=%s uvs=%s"%(n,skipped,sorted(uvs,key=str)))
I="/Game/Dvor2007/Materials/Instances/"
bal={"MI_Col_BalconyParapet":dict(ColB=(0.30,0.38,0.42,1),ColC=(0.33,0.40,0.31,1),ColD=(0.52,0.45,0.31,1),PB=0.10,PC=0.07,PD=0.07,RoughMin=0.8),
     "MI_Col_BalconyCladSheet":dict(ColB=(0.30,0.36,0.40,1),ColC=(0.24,0.15,0.10,1),ColD=(0.46,0.46,0.44,1),PB=0.15,PC=0.15,PD=0.2,RoughMin=0.6),
     "MI_Col_BalconyCladSheetBrown":dict(ColB=(0.20,0.13,0.08,1),ColC=(0.35,0.30,0.22,1),ColD=(0.30,0.33,0.30,1),PB=0.25,PC=0.2,PD=0.15,RoughMin=0.6),
     "MI_Col_BalconySlab":dict(ColB=(0.44,0.43,0.41,1),ColC=(0.36,0.35,0.33,1),ColD=(0.40,0.38,0.35,1),PB=0.3,PC=0.3,PD=0.2,RoughMin=0.85),
     "MI_Col_GlazingFrameWood":dict(ColB=(0.55,0.54,0.50,1),ColC=(0.30,0.22,0.14,1),ColD=(0.42,0.40,0.36,1),PB=0.25,PC=0.25,PD=0.2,RoughMin=0.6)}
for k,v in bal.items():
    mi=U.load_asset(I+k)
    if mi is None: L("MISSING "+k); continue
    mi.set_editor_property("parent",iv)
    for pk,pv in v.items():
        if isinstance(pv,tuple): MEL.set_material_instance_vector_parameter_value(mi,pk,U.LinearColor(*pv))
        else: MEL.set_material_instance_scalar_parameter_value(mi,pk,pv)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); L("balcony "+k)
SURF=U.load_asset("/Game/Dvor2007/Materials/M_Dvor_Surface") or U.load_asset(U.load_asset(I+"MI_Col_PanelCore").parent.get_path_name())
GL=U.load_asset(U.load_asset(I+"MI_Glass_BalconyGlass").parent.get_path_name())
paints={"White":(0.60,0.60,0.56),"Cherry":(0.17,0.025,0.03),"PaleBlue":(0.24,0.34,0.40),"Beige":(0.52,0.44,0.31),"DarkGreen":(0.05,0.12,0.08),"Black":(0.025,0.025,0.027)}
for k,c in paints.items(): mic("MI_S11_Paint_"+k,cp,sc={"PRough":0.42 if k!="Black" else 0.35,"Age":0.8},vec={"Paint":c+(1,)})
mic("MI_S11_CarInterior",SURF,sc={"RoughMin":0.85,"RoughMax":0.9,"Metallic":0},vec={"Tint":(0.06,0.055,0.05,1)})
mic("MI_S11_CarBottom",SURF,sc={"RoughMin":0.9,"RoughMax":0.95,"Metallic":0},vec={"Tint":(0.03,0.03,0.03,1)})
mic("MI_S11_CarDetails",SURF,sc={"RoughMin":0.32,"RoughMax":0.4,"Metallic":0.7},vec={"Tint":(0.28,0.28,0.29,1)})
mic("MI_S11_CarGlass",GL,sc={"Opacity":0.5,"Roughness":0.06,"Specular":0.6},vec={"Tint":(0.12,0.14,0.15,1)})
mic("MI_S11_CarLens",GL,sc={"Opacity":0.4,"Roughness":0.1,"Specular":0.5},vec={"Tint":(0.7,0.66,0.58,1)})
V="/Game/Dvor2007/ThirdParty/car_vaz2104/"
mic("MI_S11_Vaz2104_Body",SURF,sc={"RoughMin":0.3,"RoughMax":0.75,"Metallic":0},tx={"BaseTex":V+"vaz2104-BODY_Body_BaseColor","NormalTex":V+"vaz2104-BODY_Body_Normal","RoughTex":V+"vaz2104-BODY_Body_Roughness"})
mic("MI_S11_TyrePaint_White",SURF,sc={"RoughMin":0.8,"RoughMax":0.9,"Metallic":0},vec={"Tint":(0.55,0.55,0.52,1)})
mic("MI_S11_TyrePaint_Blue",SURF,sc={"RoughMin":0.8,"RoughMax":0.9,"Metallic":0},vec={"Tint":(0.22,0.33,0.42,1)})
mic("MI_S11_TyrePaint_Ochre",SURF,sc={"RoughMin":0.8,"RoughMax":0.9,"Metallic":0},vec={"Tint":(0.50,0.40,0.20,1)})
mic("MI_S11_Soil",SURF,sc={"RoughMin":0.95,"RoughMax":1.0,"Metallic":0},vec={"Tint":(0.07,0.055,0.04,1)})
mic("MI_S11_VentDark",SURF,sc={"RoughMin":0.9,"RoughMax":0.95,"Metallic":0},vec={"Tint":(0.015,0.015,0.015,1)})
mic("MI_S11_BoardGreen",SURF,sc={"RoughMin":0.7,"RoughMax":0.8,"Metallic":0},vec={"Tint":(0.12,0.20,0.14,1)})
mic("MI_S11_Paper",SURF,sc={"RoughMin":0.9,"RoughMax":0.95,"Metallic":0},vec={"Tint":(0.62,0.60,0.54,1)})
mic("MI_S11_PaperOld",SURF,sc={"RoughMin":0.9,"RoughMax":0.95,"Metallic":0},vec={"Tint":(0.50,0.45,0.34,1)})
for k,v in {"MI_Surf_asphalt_wet_94x82":{"WetRoughness":0.22,"RoughMin":0.5,"WetResponse":0.7},"MI_Surf_asphalt_wet_5p5x160":{"WetRoughness":0.22,"RoughMin":0.5,"WetResponse":0.7},"MI_Surf_asphalt_old_33p5x133p5":{"WetRoughness":0.22,"RoughMin":0.5}}.items():
    mi=U.load_asset(I+k)
    for pk,pv in v.items(): MEL.set_material_instance_scalar_parameter_value(mi,pk,pv)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); L("road "+k)
np_=0
for a in AR.get_assets_by_path("/Game/Dvor2007/Materials/Instances",False):
    if str(a.asset_name).startswith("MI_Puddle_"):
        mi=U.load_asset(str(a.package_name)); MEL.set_material_instance_scalar_parameter_value(mi,"Roughness",0.12); MEL.set_material_instance_scalar_parameter_value(mi,"Specular",0.35); MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); np_+=1
L("puddles %d"%np_)
json.dump(log,open(os.path.join(OUT,"s11mat.json"),"w"),indent=0)
U.SystemLibrary.quit_editor()


