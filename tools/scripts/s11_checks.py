import unreal as U, os, sys, re, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); W=U.EditorLevelLibrary.get_editor_world()
P=[];F=[]
def ck(ok,msg): (P if ok else F).append(msg); U.log("DVOR_S11C %s %s"%("PASS" if ok else "FAIL",msg))
AR=U.AssetRegistryHelpers.get_asset_registry()
fac=U.load_asset("/Game/Dvor2007/Materials/S11/M_Dvor_Facade")
ck(fac is not None and fac.get_editor_property("used_with_instanced_static_meshes"),"facade master exists + ISM usage")
np=0; bad=[]
for a in AR.get_assets_by_path("/Game/Dvor2007/Materials/Instances",False):
    if str(a.asset_name).startswith("MI_Panel_"):
        mi=U.load_asset(str(a.package_name)); np+=1
        if mi.parent!=fac: bad.append(str(a.asset_name))
        bt=[t.parameter_value for t in mi.texture_parameter_values if str(t.parameter_info.name)=="BaseTex"]
        if not bt or bt[0] is None: bad.append("notex:"+str(a.asset_name))
ck(np>=160 and not bad,"panel MIs on facade master %d bad=%s"%(np,bad[:5]))
tx={"PH_precast_concrete_wall_Albedo":(True,"TC_DEFAULT"),"PH_precast_concrete_wall_Normal":(False,"TC_NORMALMAP"),"PH_precast_concrete_wall_Rough":(False,"TC_MASKS")}
for n,(srgb,comp) in tx.items():
    t=U.load_asset("/Game/Dvor2007/Textures/CC0/PH_precast_concrete_wall/"+n)
    ck(t is not None and bool(t.srgb)==srgb and comp in str(t.compression_settings),"texture %s srgb=%s comp=%s size=%dx%d"%(n,t.srgb,t.compression_settings,t.blueprint_get_size_x(),t.blueprint_get_size_y()))
t=U.load_asset("/Game/PostSovietWorld/Textures/T_Dirt_02"); ck(t is not None,"dirt texture loaded")
iv=U.load_asset("/Game/Dvor2007/Materials/S11/M_Dvor_InstVar")
for k in ["MI_Col_BalconyParapet","MI_Col_BalconyCladSheet","MI_Col_BalconyCladSheetBrown","MI_Col_BalconySlab","MI_Col_GlazingFrameWood"]:
    ck(U.load_asset("/Game/Dvor2007/Materials/Instances/"+k).parent==iv,"balcony variety "+k)
# ISM check + per-side coverage
sides={}; ism=0; comps=0
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    m=re.match(r"(Block_\w+?|S9_Block_D_West|Tower_BehindShop)_P_",l)
    if not m: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        comps+=1
        if isinstance(c,U.InstancedStaticMeshComponent): ism+=1
        mt=c.get_material(0)
        if mt and mt.get_class().get_name()=="MaterialInstanceConstant" and mt.parent==fac: sides[m.group(1)]=sides.get(m.group(1),0)+(c.get_instance_count() if isinstance(c,U.InstancedStaticMeshComponent) else 1)
ck(len(sides)>=8,"blocks with facade material: %s"%sides)
ck(ism==comps and comps>0,"panel comps ISM %d/%d (PerInstanceRandom valid)"%(ism,comps))
# cars
acts={a.get_actor_label():a for a in S.EAS.get_all_level_actors()}
cars=0
for lab in ["Car_Parked_00","Car_Parked_02","Car_Parked_03","Car_Parked_05","Car_Parked_06","Car_Parked_07","Car_Parked_08","Car_Parked_09","Car_Shop_Beige"]:
    c=acts[lab].get_component_by_class(U.StaticMeshComponent); n=c.get_num_materials()
    ms=[c.get_material(i) for i in range(n)]
    ok=all(m is not None and "FBXLegacy" not in (m.get_base_material().get_name()) for m in ms)
    ck(ok,"car %s slots=%d mats=%s"%(lab,n,[m.get_name() for m in ms])); cars+=ok
# lights
for lab,a in acts.items():
    if re.search(r"EntranceLamp\d_LGT$",lab):
        lc=a.get_component_by_class(U.SpotLightComponent); ck(lc.intensity<=300,"light %s %.0f temp=%s"%(lab,lc.intensity,lc.use_temperature))
for k in ["MI_Surf_asphalt_wet_94x82","MI_Surf_asphalt_wet_5p5x160"]:
    mi=U.load_asset("/Game/Dvor2007/Materials/Instances/"+k); v=[x.parameter_value for x in mi.scalar_parameter_values if str(x.parameter_info.name)=="WetRoughness"]
    ck(v and v[0]>=0.2,"road %s WetRoughness=%s"%(k,v))
# props: grounded/overlap
s11=[a for a in S.EAS.get_all_level_actors() if U.Name("DVOR_STAGE11") in a.tags]
cnt={}
for a in s11:
    k=re.sub(r"_[A-Z]?\d+(_\d+)?$","",a.get_actor_label()); cnt[k]=cnt.get(k,0)+1
ck(len(s11)>0,"stage11 props %s"%cnt)
others=[]
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if a.get_level().get_outer().get_name()!="L_Courtyard" or U.Name("DVOR_STAGE11") in a.tags: continue
    if re.match(r"(Block_|S9_Block_|Tower_|Ground|Lawn|Rain|S7_Rain|Puddle|Leaf|Curb|EXPO|PPV|Sky|Fog|Street_|Op_Rain)",l) or a.get_editor_property("hidden"): continue
    if isinstance(a,(U.Volume,U.DecalActor,U.Light)) : continue
    if not a.get_components_by_class(U.StaticMeshComponent): continue
    o,e=a.get_actor_bounds(False)
    if e.x>3000 or e.y>3000: continue
    others.append((l,o,e))
ov=[]
for a in s11:
    if isinstance(a,U.DecalActor): continue
    o,e=a.get_actor_bounds(False)
    for l,o2,e2 in others:
        if abs(o.x-o2.x)<e.x+e2.x-0.5 and abs(o.y-o2.y)<e.y+e2.y-0.5 and abs(o.z-o2.z)<e.z+e2.z-0.5: ov.append((a.get_actor_label(),l))
ck(not ov,"no overlaps with existing props %s"%ov[:10])
gi=[a for a in S.EAS.get_all_level_actors() if a.get_actor_label().startswith(("Rain","S7_Rain","PPV","Sky"))]+s11
ng=[]
for a in s11:
    l=a.get_actor_label()
    if not l.startswith("S11_TyrePlanter"): continue
    o,e=a.get_actor_bounds(False)
    h=U.SystemLibrary.line_trace_single(W,U.Vector(o.x,o.y,o.z+200),U.Vector(o.x,o.y,-200),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,gi,U.DrawDebugTrace.NONE,True).to_tuple()
    gz=h[5].z; bot=o.z-e.z
    if not(-8<=bot-gz<=1): ng.append((l,round(bot-gz,1)))
ck(not ng,"tyres grounded (sunk 0..8cm) %s"%ng)
json.dump({"pass":P,"fail":F},open(os.path.join(OUT,"s11checks.json"),"w"),indent=0,ensure_ascii=False)
U.log("DVOR_S11C SUMMARY pass=%d fail=%d"%(len(P),len(F))); U.SystemLibrary.quit_editor()
