import unreal as U, os, sys, json, math, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE11"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W=U.EditorLevelLibrary.get_editor_world(); U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"cars":[],"lights":[],"props":[],"skipped":[]}
def L(s): res["log"].append(s); U.log("DVOR_S11 "+s)
removed=S.clear(TAG); L("cleared %d"%removed)
D="/Game/Dvor2007/Materials/S11/"
def mi(n): 
    m=U.load_asset(D+n)
    if m is None: L("MISSING_MI "+n)
    return m
V7=["MI_S11_CarInterior","MI_S11_CarBottom","MI_S11_CarGlass","MI_S11_CarDetails",None,"MI_S11_CarLens"]
paint={"Car_Parked_00":"White","Car_Parked_02":"Cherry","Car_Parked_06":"PaleBlue","Car_Parked_07":"Beige","Car_Parked_08":"DarkGreen","Car_Shop_Beige":"Beige","Car_Parked_03":"Black","Car_Parked_09":"DarkGreen"}
acts={a.get_actor_label():a for a in S.EAS.get_all_level_actors()}
for lab,col in paint.items():
    a=acts.get(lab)
    if not a: L("no car "+lab); continue
    c=a.get_component_by_class(U.StaticMeshComponent); sm=c.static_mesh; a.modify(); c.modify()
    slots=[str(s.material_slot_name) for s in sm.static_materials]
    if sm.get_name()=="Car":
        for i,n in enumerate(V7):
            c.set_material(i, mi(n if n else "MI_S11_Paint_"+col))
    else:
        for i in range(len(slots)): c.set_material(i, mi("MI_S11_Paint_"+col))
    res["cars"].append([lab,sm.get_name(),slots,[c.get_material(i).get_name() for i in range(len(slots))]])
a=acts.get("Car_Parked_05")
if a:
    c=a.get_component_by_class(U.StaticMeshComponent); a.modify(); c.set_material(0,mi("MI_S11_Vaz2104_Body")); res["cars"].append(["Car_Parked_05",c.static_mesh.get_name(),["Body"],[c.get_material(0).get_name()]])
for lab in ["Car_Parked_05_part01","Car_Parked_05_part06"]:
    a=acts.get(lab)
    if a:
        c=a.get_component_by_class(U.StaticMeshComponent); a.modify(); c.set_material(0,mi("MI_S11_CarGlass" if lab.endswith("01") else "MI_S11_CarLens")); res["cars"].append([lab,c.static_mesh.get_name(),["Glass"],[c.get_material(0).get_name()]])
for lab,a in acts.items():
    if re.search(r"EntranceLamp\d_LGT$",lab):
        lc=a.get_component_by_class(U.SpotLightComponent)
        if not lc: continue
        a.modify(); lc.modify(); old=lc.intensity
        lc.set_editor_property("intensity",230.0); lc.set_editor_property("use_temperature",True); lc.set_editor_property("temperature",3100.0)
        try: lc.set_editor_property("source_radius",6.0)
        except Exception: pass
        res["lights"].append([lab,old,lc.intensity])
ign=[a for a in S.EAS.get_all_level_actors() if not re.match(r"(Block_|S9_Block_)",a.get_actor_label())]
def trace(s,e,ignore):
    h=U.SystemLibrary.line_trace_single(W,U.Vector(*s),U.Vector(*e),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ignore,U.DrawDebugTrace.NONE,True)
    if h is None: return None
    t=h.to_tuple()
    if not t[0]: return None
    return t
def wall(s,e):
    t=trace(s,e,ign)
    if not t: return None
    p=t[5]; n=t[7]; act=t[9]
    return (p.x,p.y,p.z),(n.x,n.y,n.z),(act.get_actor_label() if act else "?")
groundign=[a for a in S.EAS.get_all_level_actors() if a.get_actor_label().startswith(("Rain","S7_Rain","PPV","Sky"))]
def ground(x,y,z0=300):
    t=trace((x,y,z0),(x,y,-200),groundign)
    if not t: return None,None
    return t[5].z,(t[9].get_actor_label() if t[9] else "?")
CUBE=U.load_asset("/Engine/BasicShapes/Cube"); CYL=U.load_asset("/Engine/BasicShapes/Cylinder")
def spawn(name,mesh,loc,rot=(0,0,0),scale=(1,1,1),mat=None,folder="Yard/Stage11",col=False):
    a=S.EAS.spawn_actor_from_object(mesh,U.Vector(*loc),U.Rotator(roll=rot[0],pitch=rot[1],yaw=rot[2]))
    a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label(name); a.set_folder_path(folder); a.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        if not col: c.set_collision_profile_name("NoCollision")
        if mat:
            for i in range(c.get_num_materials()): c.set_material(i,mat)
    res["props"].append([name,mesh.get_name(),S.bounds(a)]); return a
facades={
 "A":dict(dirv=(0,-1),start=lambda u:(u,-3800),vents=[-2200,-1600,-1000,1400,2000,2700],ent=[-2500,520,3500]),
 "C":dict(dirv=(0,1),start=lambda u:(u,-1500),vents=[-2900,-1300,-700,700,1300,2900],ent=[-2000,2000]),
 "D":dict(dirv=(-1,0),start=lambda u:(-2200,u),vents=[-3700,-2300,-1700,-1300,-400],ent=[-850,-2950]),
 "B":dict(dirv=(1,0),start=lambda u:(3000,u),vents=[-3700,-2500,-1800,-500],ent=[-3100,-1000]),
}
VD=mi("MI_S11_VentDark"); BG=mi("MI_S11_BoardGreen"); PA=mi("MI_S11_Paper"); PO=mi("MI_S11_PaperOld")
nv=nb=0
for k,f in facades.items():
    dx,dy=f["dirv"]
    for u in f["vents"]:
        sx,sy=f["start"](u); w=wall((sx,sy,40),(sx+dx*2500,sy+dy*2500,40))
        if not w: res["skipped"].append(["vent",k,u,"nohit"]); continue
        p,n,lab=w
        if not lab.startswith(("Block","S9_Block")): res["skipped"].append(["vent",k,u,lab]); continue
        yaw=math.degrees(math.atan2(n[1],n[0]))
        spawn("S11_Vent_%s_%d"%(k,nv),CUBE,(p[0]+n[0]*3.5,p[1]+n[1]*3.5,38),(0,0,yaw),(0.04,0.42,0.22),VD); nv+=1
    for j,u in enumerate(f["ent"]):
        off=150
        along=(-dy,dx)
        sx,sy=f["start"](u); sx+=along[0]*off; sy+=along[1]*off
        w=wall((sx,sy,155),(sx+dx*2500,sy+dy*2500,155))
        if not w: res["skipped"].append(["board",k,u,"nohit"]); continue
        p,n,lab=w
        if not lab.startswith(("Block","S9_Block")): res["skipped"].append(["board",k,u,lab]); continue
        yaw=math.degrees(math.atan2(n[1],n[0]))
        bx,by=p[0]+n[0]*4.5,p[1]+n[1]*4.5
        spawn("S11_NoticeBoard_%s%d"%(k,j),CUBE,(bx,by,155),(0,0,yaw),(0.025,0.70,0.50),BG); nb+=1
        tx=[(-22,6,-2.5,PA),(3,8,3.0,PO),(24,-6,-4.0,PA),(-8,-14,1.5,PO)][: (3 if j%2 else 4)]
        for q,(a_,z_,r_,m_) in enumerate(tx):
            px=bx+n[0]*1.5+along[0]*a_; py=by+n[1]*1.5+along[1]*a_
            spawn("S11_NoticePaper_%s%d_%d"%(k,j,q),CUBE,(px,py,155+z_),(r_,0,yaw),(0.004,0.21,0.297),m_)
L("vents=%d boards=%d"%(nv,nb))
S.index("/Game/PostSovietWorld/Meshes","/Game/SovietMisc","/Game/SovietKitchen")
wheel=U.load_asset(S._IDX.get("SM_Luaz_01_Wheel","")) if "SM_Luaz_01_Wheel" in S._IDX else None
nt=0
if wheel:
    bb=wheel.get_bounding_box(); ext=[bb.max.x-bb.min.x,bb.max.y-bb.min.y,bb.max.z-bb.min.z]
    ax=ext.index(min(ext)); diam=max(ext); sc=66.0/diam; th=min(ext)*sc
    rot={0:(0,90,0),1:(90,0,0),2:(0,0,0)}[ax]
    cols=["MI_S11_TyrePaint_White","MI_S11_TyrePaint_Blue","MI_S11_TyrePaint_Ochre"]
    spots=[(820,-4300),(960,-4330),(1100,-4290),(-1700,-300),(-1560,-270),(4150,-1300),(4150,-1450)]
    for i,(x,y) in enumerate(spots):
        gz,glab=ground(x,y)
        if gz is None or not glab.startswith(("Lawn","Ground")): res["skipped"].append(["tyre",x,y,glab]); continue
        a=spawn("S11_TyrePlanter_%d"%i,wheel,(x,y,gz+th*0.40),rot,(sc,sc,sc),mi(cols[i%3]))
        spawn("S11_TyreSoil_%d"%i,CYL,(x,y,gz+th*0.55),(0,0,0),(0.46*66/100,0.46*66/100,0.03),mi("MI_S11_Soil"))
        nt+=1
    L("tyres=%d ext=%s ax=%d"%(nt,[round(e) for e in ext],ax))
else: L("no wheel mesh")
AR=U.AssetRegistryHelpers.get_asset_registry(); dec=None
for a in AR.get_assets_by_path("/Game/Dvor2007",True):
    nm=str(a.asset_name); cl=str(a.asset_class_path.asset_name)
    if cl in("Material","MaterialInstanceConstant") and re.search(r"leaf",nm,re.I) and re.search(r"decal",nm,re.I): dec=U.load_asset(str(a.package_name)); break
nd=0
if dec:
    spots=[]
    for k,f in facades.items():
        dx,dy=f["dirv"]
        for u in f["ent"]:
            sx,sy=f["start"](u); w=wall((sx,sy,40),(sx+dx*2500,sy+dy*2500,40))
            if not w: continue
            p,n,lab=w
            for side in (-1,1):
                spots.append((p[0]+n[0]*260+(-dy)*side*170, p[1]+n[1]*260+dx*side*170, (side*37)%360))
    for i,(x,y,yaw) in enumerate(spots):
        gz,glab=ground(x,y)
        if gz is None: continue
        d=S.EAS.spawn_actor_from_class(U.DecalActor,U.Vector(x,y,gz+5),U.Rotator(roll=0,pitch=-90,yaw=yaw))
        d.set_actor_label("S11_LeafDecal_%d"%i); d.set_folder_path("Yard/Stage11"); d.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
        dc=d.get_component_by_class(U.DecalComponent); dc.set_decal_material(dec); dc.set_editor_property("decal_size",U.Vector(20,70+10*(i%3),50+8*(i%4)))
        res["props"].append([d.get_actor_label(),dec.get_name(),[round(x),round(y),round(gz)]]); nd+=1
    L("leafdecals=%d mat=%s"%(nd,dec.get_name()))
else: L("no leaf decal material")
bot=[k for k in S._IDX if re.search(r"bottle",k,re.I) and k.startswith("SM_")]
L("bottle meshes %s"%bot[:6])
b=acts.get("Bench_A1"); nbot=0
if b and bot:
    o=b.get_actor_location()
    for i,(ox,oy,lie) in enumerate([(70,-55,False),(-60,-60,True)]):
        m=U.load_asset(S._IDX[bot[i%len(bot)]]); gz,glab=ground(o.x+ox,o.y+oy)
        if gz is None or not glab.startswith(("Ground","Lawn","Op_","Path","Asph")): res["skipped"].append(["bottle",glab]); continue
        bb=m.get_bounding_box(); r=(bb.max.x-bb.min.x)/2
        if lie: a=spawn("S11_Bottle_%d"%i,m,(o.x+ox,o.y+oy,gz+r),(0,90,25),(1,1,1))
        else: a=spawn("S11_Bottle_%d"%i,m,(o.x+ox,o.y+oy,gz-bb.min.z),(0,0,0),(1,1,1))
        nbot+=1
L("bottles=%d"%nbot)
S.save()
json.dump(res,open(os.path.join(OUT,"s11map.json"),"w"),indent=0,ensure_ascii=False)
L("done props=%d"%len(res["props"]))
U.SystemLibrary.quit_editor()
