import unreal as U, os, sys, json, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE15_LEAVES"
random.seed(2007_15)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"decals":[],"cards":0}
def L(s): res["log"].append(s); U.log("DVOR_S15L "+s)
L("cleared %d"%S.clear(TAG))
R="/Game/Dvor2007/ThirdParty/Megascans/Autumn/"
MI={n:U.load_asset(R+n) for n in ("MI_LeafDecal_Poplar","MI_LeafDecal_DryLitter","MI_LeafDecal_Scatter","MI_LeafBlend_Moist","MI_LeafBlend_Fallen","MI_LeafBlend_Birch","MI_LeafBlend_Mulch","MI_LeafBlend_WetSoil","MI_LeafCard_Maple","MI_LeafCard_Birch")}
for k,v in MI.items():
    if v is None: L("MISSING "+k)
acts={a.get_actor_label():a for a in S.EAS.get_all_level_actors()}
# drive lanes (keep readable): south lane, east corridor, north lane
LANES=[(-8000,3900,-4100,-3480),(3380,3860,-4100,-500),(-3600,3860,-1180,-540)]
def in_lane(x,y,m=0.0):
    return any(x0+m<x<x1-m and y0+m<y<y1-m for x0,x1,y0,y1 in LANES)
lane_cnt=[0]
def decal(kind,mi,x,y,hy,hz,yaw,order,depth=40.0,z=5.0):
    if in_lane(x,y,140): lane_cnt[0]+=1
    d=S.EAS.spawn_actor_from_class(U.DecalActor,U.Vector(x,y,z),U.Rotator(roll=0,pitch=-90,yaw=yaw))
    n=len(res["decals"]); d.set_actor_label("S15_Leaf_%s_%03d"%(kind,n)); d.set_folder_path("Yard/Stage15_Leaves")
    d.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
    dc=d.get_component_by_class(U.DecalComponent); dc.set_decal_material(MI[mi])
    dc.set_editor_property("decal_size",U.Vector(depth,hy,hz)); dc.set_editor_property("sort_order",order)
    dc.set_editor_property("fade_screen_size",0.0025)
    res["decals"].append([d.get_actor_label(),mi,round(x),round(y),round(hy),round(hz),round(yaw)])
J=lambda a: random.uniform(-a,a)
# ---------- A) leaf-litter blends on lawns / edges near entrances, under trees, around island benches
blend=["MI_LeafBlend_Birch","MI_LeafBlend_Fallen"]
for i,ex in enumerate((-2500,520,3500,6500)):          # Block A (lawn y -4450..-4150)
    decal("Blend",blend[i%2],ex-240+J(30),-4300+J(40),150+J(30),190+J(40),J(180),0)
    decal("Blend",blend[(i+1)%2],ex+250+J(30),-4290+J(40),140+J(30),180+J(40),J(180),0)
    decal("Blend","MI_LeafBlend_Moist",ex+(-1 if i%2 else 1)*95,-4175+J(10),70,95,J(180),1)
for i,ex in enumerate((-2000,2000)):                    # Block C (lawn y -510..0)
    decal("Blend",blend[i%2],ex-230+J(30),-250+J(30),140,180,J(180),0)
    decal("Blend",blend[(i+1)%2],ex+230+J(30),-260+J(30),140,180,J(180),0)
    decal("Blend","MI_LeafBlend_Moist",ex+J(40),-540+J(8),60,90,90+J(10),1)
for i,ey in enumerate((-3100,-1000)):                   # Block B (lawn x 3890..4400)
    decal("Blend",blend[i%2],4150+J(30),ey-230,170,140,J(180),0)
    decal("Blend",blend[(i+1)%2],4150+J(30),ey+230,170,140,J(180),0)
for ey in (-850,-2950):                                  # Block D west entrances
    decal("Blend","MI_LeafBlend_Mulch",-3480+J(30),ey-200,150,170,J(180),0)
    decal("Blend","MI_LeafBlend_WetSoil",-3480+J(30),ey+190,120,150,J(180),0)
trees={"Tree_Maple_00":"Fallen","Tree_Birch_01":"Birch","Tree_Birch_02":"Birch","Tree_Maple_03":"Fallen","Tree_Birch_04":"Birch","Tree_Maple_05":"Fallen","Tree_Birch_06":"Birch","Tree_Maple_07":"Fallen"}
for t,k in trees.items():
    a=acts.get(t)
    if not a: L("no tree "+t); continue
    p=a.get_actor_location()
    if in_lane(p.x,p.y,0): L("tree in lane skip "+t); continue
    decal("Blend","MI_LeafBlend_"+k,p.x+J(40),p.y+J(40),240+J(40),280+J(40),J(180),0)
for b in ("BenchSet_Island0","BenchSet_Island1"):
    a=acts.get(b)
    if a: p=a.get_actor_location(); decal("Blend","MI_LeafBlend_Mulch",p.x+J(60),p.y+J(60),160,190,J(180),0)
# ---------- B) dry leaves litter strips at curbs (road side, hugging the kerb)
cars=[]
for lab,a in acts.items():
    if lab.startswith(("S15_Car_","Car_","S14_DrivableCar")) and "_part" not in lab and "_wheels" not in lab and "_Wheel" not in lab:
        o,e=a.get_actor_bounds(False)
        if e.x<400 and e.y<400: cars.append((o.x,o.y,e.x,e.y))
def under_car(x,y,pad=60):
    return any(abs(x-cx)<ex+pad and abs(y-cy)<ey+pad for cx,cy,ex,ey in cars)
curbs=[("x",-4140,-4900,6900,+1),("x",-3300,-2440,430,-1),("x",-3300,720,3200,-1),("x",-1400,-2800,-1050,+1),("x",-1400,-800,3200,+1),
       ("y",-2800,-3214,-1400,-1),("y",3200,-3300,-1400,+1),("y",3890,-4140,-510,-1),("x",-510,-3600,4140,-1)]
ns=0
for ax,c,a0,a1,sg in curbs:
    t=a0+random.uniform(60,260)
    while t<a1-100:
        if random.random()<0.6:
            off=c+sg*(27+random.uniform(0,10))
            x,y=(t,off) if ax=="x" else (off,t)
            if not under_car(x,y):
                yaw=(0 if ax=="x" else 90)+J(5)+(180 if random.random()<0.5 else 0)
                decal("Strip","MI_LeafDecal_DryLitter",x,y,24+J(3),95+J(15),yaw,2,depth=30.0); ns+=1
        t+=random.uniform(280,620)
L("strips=%d"%ns)
# ---------- C) poplar leaf patches on asphalt: entrance aprons, car gaps, yard corners (edges of lanes only)
patches=[(ex+J(80),-4040+J(20)) for ex in (-2500,520,3500,6500)]+[(ex+J(80),-640+J(20)) for ex in (-2000,2000)]+[(3780+J(20),ey+J(80)) for ey in (-3100,-1000)]
patches+=[(-1800,-3400),(-110,-3395),(5200,-3950),(6100,-3600),(-3250,-3700),(-3100,-1950),(2500,-4060),(-1200,-4050)]
for x,y in patches:
    if under_car(x,y,20): L("patch under car skip %d,%d"%(x,y)); continue
    s=random.uniform(75,120); decal("Patch","MI_LeafDecal_Poplar",x,y,s,s*random.uniform(0.85,1.15),J(180),3)
# ---------- D) sparse scatter (single blown leaves) incl. a few on the lanes
sc=[(-500,-3800),(1800,-3650),(4800,-3800),(3620,-2300),(3600,-1600),(-1000,-850),(1200,-800),(2900,-900),(-2200,-4000),(5600,-4080),(-3300,-2300),(300,-2000)]
for x,y in sc: decal("Scatter","MI_LeafDecal_Scatter",x+J(60),y+J(60),70+J(15),70+J(15),J(180),4)
# ---------- E) wet leaves at yard puddle rims
nm=0
for lab,a in sorted(acts.items()):
    if not lab.startswith("Puddle_") or lab.startswith("Puddle_Hero"): continue
    o,e=a.get_actor_bounds(False)
    if not (-4500<o.x<7500 and -4600<o.y<200): continue
    ang=random.uniform(0,2*math.pi); r=0.85
    x=o.x+math.cos(ang)*e.x*r; y=o.y+math.sin(ang)*e.y*r
    if in_lane(x,y,150): continue
    decal("PuddleRim","MI_LeafBlend_Moist",x,y,55+J(15),80+J(20),math.degrees(ang)+90,1); nm+=1
L("puddle rims=%d"%nm)
# ---------- old placeholder leaf patches -> hidden (reversible)
nh=0
for lab,a in acts.items():
    if lab.startswith(("LeafDecal_","S11_LeafDecal_")):
        a.set_editor_property("hidden",True); a.set_folder_path("Yard/OldPlaceholderLeaves_hidden_s15"); nh+=1
L("old placeholder decals hidden=%d"%nh)
# ---------- cars should not receive leaf decals
nc=0
for lab,a in acts.items():
    if lab.startswith(("S15_Car_","Car_","S14_DrivableCar")):
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_editor_property("receives_decals",False); nc+=1
            except Exception: pass
L("car comps no-decal=%d"%nc)
# ---------- F) 3D leaf cards: swap old ISM leaves to Megascans cards, thin them on the lanes, add sparse clusters
isms=[a for lab,a in sorted(acts.items()) if lab.startswith("Leaves_ISM_")]
sc_s=[]; tot=0; rem=0
for i,a in enumerate(isms):
    c=a.get_component_by_class(U.InstancedStaticMeshComponent)
    if not c: L("no ism comp "+a.get_actor_label()); continue
    c.set_material(0,MI["MI_LeafCard_Maple" if i%2==0 else "MI_LeafCard_Birch"])
    c.set_editor_property("cast_shadow",False)
    n=c.get_instance_count(); tot+=n
    for k in range(min(n,40)):
        t=c.get_instance_transform(k,True); sc_s.append(t.scale3d.x)
    if U.Name("S15_THINNED") not in a.tags:
        kill=[]
        for k in range(n):
            t=c.get_instance_transform(k,True)
            if in_lane(t.translation.x,t.translation.y,120) and random.random()<0.75: kill.append(k)
        for k in reversed(kill): c.remove_instance(k)
        rem+=len(kill); a.tags=list(a.tags)+[U.Name("S15_THINNED")]
L("ism leaves total=%d removed_on_lanes=%d"%(tot,rem))
sc_s.sort(); base=sc_s[len(sc_s)//2] if sc_s else 0.15
L("ism median scale=%.3f"%base)
spots=[]
for lab,a in acts.items():
    if lab.startswith(("Bench_A","Bench_B","Bench_C","BenchSet_Island","SO_Bench")) and "Trash" not in lab:
        p=a.get_actor_location(); spots.append((p.x,p.y,150,7))
    if lab.startswith("Puddle_") and not lab.startswith("Puddle_Hero"):
        o,e=a.get_actor_bounds(False)
        if -4500<o.x<7500 and -4600<o.y<200: spots.append((o.x,o.y,max(e.x,e.y)*1.05,6))
for ex in (-2500,520,3500,6500): spots.append((ex,-4400,140,9))     # entrance pads / steps
for ex in (-2000,2000): spots.append((ex,-120,130,8))
for ey in (-3100,-1000): spots.append((5000,ey,130,8))
if isms:
    for j,mname in enumerate(("Maple","Birch")):
        src=isms[0]; d=S.EAS.duplicate_actor(src)
        d.set_actor_label("S15_LeafCards_"+mname); d.set_folder_path("Yard/Stage15_Leaves"); d.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
        c=d.get_component_by_class(U.InstancedStaticMeshComponent); c.clear_instances(); c.set_material(0,MI["MI_LeafCard_"+mname]); c.set_editor_property("cast_shadow",False)
        n=0
        for (x,y,r,k) in spots:
            for q in range(k//2 + (k%2 if j==0 else 0)):
                ang=random.uniform(0,2*math.pi); rr=r*math.sqrt(random.uniform(0.15,1.0))
                px=x+math.cos(ang)*rr; py=y+math.sin(ang)*rr
                if in_lane(px,py,140): continue
                s=base*random.uniform(0.8,1.25)*(1.0 if mname=="Maple" else 1.15)
                zz=7.5 if (-4450<py<-4150 or -510<py<0 or 3890<px<4400 or (-2800<px<3200 and -3300<py<-1400)) else 1.2
                t=U.Transform(U.Vector(px,py,zz),U.Rotator(roll=J(12),pitch=J(12),yaw=random.uniform(0,360)),U.Vector(s,s,s))
                c.add_instance(t,True); n+=1
        res["cards"]+=n; L("cards %s=%d"%(mname,n))
L("decals=%d in_lane_interior=%d"%(len(res["decals"]),lane_cnt[0]))
S.save()
json.dump(res,open(os.path.join(OUT,"leaves_apply.json"),"w"),indent=0)
L("done")