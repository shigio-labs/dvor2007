# -*- coding: utf-8 -*-
"""Stage16D: remove white BasicShapes, zoned Soviet playground, textured meshes only."""
import unreal as U, os, sys, json, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
random.seed(2007_16)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index(
 "/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
 "/Game/PostSovietWorld/Material","/Game/SovietMisc/Meshes",
 "/Game/Dvor2007/Meshes","/Game/Dvor2007/ThirdParty",
 "/Game/Dvor2007/ThirdParty/Wave2","/Game/Dvor2007/ThirdParty/Megascans/Autumn",
 "/Game/Dvor2007/Materials"
)
res={"log":[],"spawned":[],"knockable":[],"decals":0,"hidden":[],"wires":0,"counts":{},"mats_applied":[],"cleared":0}
def L(s): res["log"].append(s); U.log("DVOR_S16D "+s)
res["cleared"]=S.clear(TAG); L("cleared %d"%res["cleared"])

LANES=[(-8000,3900,-4100,-3480),(3380,3860,-4100,-500),(-3600,3860,-1180,-540)]
CORRIDORS=[
 (350,1100,-3350,-1450),
 (-900,3200,-2450,-2150),
]
def in_lane(x,y,m=0.0):
    return any(x0+m<x<x1-m and y0+m<y<y1-m for x0,x1,y0,y1 in LANES)
def in_corridor(x,y,m=40.0):
    return any(x0+m<x<x1-m and y0+m<y<y1-m for x0,x1,y0,y1 in CORRIDORS)
def blocked(x,y,m=40.0):
    return in_lane(x,y,m) or in_corridor(x,y,m)
def J(a=30): return random.uniform(-a,a)
def mesh_ok(n): return n in S._IDX

def apply_mat(a, mi):
    if a is None or mi is None: return
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            n=c.get_num_materials()
            for i in range(max(1,n)):
                c.set_material(i, mi)
        except Exception:
            try: c.set_material(0, mi)
            except Exception: pass
    res["mats_applied"].append(a.get_actor_label())

def spawn_m(name, mesh, loc, yaw=0.0, scale=1.0, col=True, folder="Yard/Stage16", knock=False, mass=20.0, pitch=0.0, roll=0.0, mat=None):
    if isinstance(scale,(int,float)): scale=(scale,scale,scale)
    if blocked(loc[0], loc[1], 30) and col:
        L("SKIP corridor/lane %s @%s"%(name,[round(v) for v in loc])); return None
    if mesh.startswith("BP_"):
        if mesh not in S._IDX:
            res["log"].append("MISS BP "+mesh); return None
        bp=U.load_asset(S._IDX[mesh])
        if bp is None:
            res["log"].append("MISS BP asset "+mesh); return None
        a=S.EAS.spawn_actor_from_object(bp, U.Vector(*loc), U.Rotator(roll=roll,pitch=pitch,yaw=yaw))
    else:
        if mesh not in S._IDX:
            res["log"].append("MISS "+mesh); return None
        m=U.load_asset(S._IDX[mesh])
        a=S.EAS.spawn_actor_from_object(m, U.Vector(*loc), U.Rotator(roll=roll,pitch=pitch,yaw=yaw))
    if a is None:
        res["log"].append("FAIL "+name); return None
    a.set_actor_scale3d(U.Vector(*scale))
    a.set_actor_label(name); a.set_folder_path(folder)
    tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    if knock: tags.append(U.Name("Knockable"))
    a.tags=tags
    if mat: apply_mat(a, mat)
    for c in a.get_components_by_class(U.StaticMeshComponent):
        if col:
            c.set_collision_profile_name("BlockAll")
            if knock:
                try: c.set_mass_override_in_kg(U.Name("None"), mass, True)
                except Exception: pass
        else:
            c.set_collision_profile_name("NoCollision"); c.set_cast_shadow(False)
    res["spawned"].append([name, mesh, [round(v) for v in loc], knock])
    if knock: res["knockable"].append([name, mass])
    return a

def decal(mi, x, y, hy, hz, yaw, order=2, depth=35.0, z=6.0, kind="W2"):
    if in_lane(x,y,120): return None
    if isinstance(mi,str): mi=U.load_asset(mi)
    if mi is None: return None
    d=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(x,y,z), U.Rotator(roll=0,pitch=-90,yaw=yaw))
    n=res["decals"]; d.set_actor_label("S16_%s_%03d"%(kind,n)); d.set_folder_path("Yard/Stage16_Leaves")
    d.tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    dc=d.get_component_by_class(U.DecalComponent); dc.set_decal_material(mi)
    dc.set_editor_property("decal_size", U.Vector(depth,hy,hz))
    dc.set_editor_property("sort_order", order)
    dc.set_editor_property("fade_screen_size", 0.002)
    res["decals"]+=1
    return d

MI_ROCKET=U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Rocket_01")
MI_BURATINO=U.load_asset("/Game/PostSovietWorld/Material/Cupola/MI_Buratino")
MI_PG=U.load_asset("/Game/PostSovietWorld/Material/Furniture/MI_PlaygroundStuff")
MI_SANDBOX=U.load_asset("/Game/PostSovietWorld/Material/Furniture/MI_Sandbox")
MI_KAR=U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_02") or U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_01")
MI_CUPOLA=U.load_asset("/Game/PostSovietWorld/Material/Park/MI_Cupola_P") or U.load_asset("/Game/PostSovietWorld/Material/Park/MI_Cupola_Blue")
MI_WIRE=U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2_Asphalt03")

W2={
 "mudleaves":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_BrownMudLeaves"),
 "drydecay":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_DryDecay"),
 "winter":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_WinterLeaves"),
 "tracks":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_MuddyTracks"),
 "grass":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_WitheredGrass"),
}
MI_LEAF_POP=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_Poplar")
MI_LEAF_DRY=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter")

# --- ZONED PLAYGROUND (no white Engine BasicShapes for props) ---
# 1 Sandbox + Buratino west-north
if mesh_ok("SM_Sandbox"):
    spawn_m("S16_PG_Sandbox2","SM_Sandbox",(-900,-1750,0), yaw=15, scale=1.05, col=True, folder="Yard/Stage16/Playground", mat=MI_SANDBOX)
if mesh_ok("SM_Buratino"):
    spawn_m("S16_PG_Buratino","SM_Buratino",(-900,-1750,0), yaw=40, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_BURATINO)

# 2 Swings west
for i,bp in enumerate(("BP_Playgruond_01","BP_Playgruond_02")):
    if mesh_ok(bp) or bp in S._IDX:
        spawn_m("S16_PG_Swing_%d"%i, bp, (-1600+i*220,-2550,0), yaw=-10+i*8, scale=1.0, col=True, folder="Yard/Stage16/Playground")

# 3 Carousel east of corridor
kar = "SM_Karusel" if mesh_ok("SM_Karusel") else ("SM_Karusel_02" if mesh_ok("SM_Karusel_02") else None)
if kar:
    spawn_m("S16_PG_Carousel", kar, (1700,-2650,0), yaw=20, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_KAR)
elif mesh_ok("BP_Karusel_02"):
    spawn_m("S16_PG_Carousel","BP_Karusel_02",(1700,-2650,0), yaw=20, scale=1.0, col=True, folder="Yard/Stage16/Playground")
if mesh_ok("SM_Karusel_Podium_01"):
    spawn_m("S16_PG_CarouselPodium","SM_Karusel_Podium_01",(1700,-2650,0), yaw=20, scale=1.0, col=False, folder="Yard/Stage16/Playground")

# 4 Slide
if mesh_ok("SM_Playground_Slide"):
    spawn_m("S16_PG_Slide","SM_Playground_Slide",(2100,-1950,0), yaw=200, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_PG)

# 5 Rainbow arch SW of corridor (NOT in path)
if mesh_ok("SM_Playground_A"):
    spawn_m("S16_PG_RainbowArch","SM_Playground_A",(-200,-2800,0), yaw=15, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_PG)
elif mesh_ok("BP_Playground_A"):
    spawn_m("S16_PG_RainbowArch","BP_Playground_A",(-200,-2800,0), yaw=15, scale=1.0, col=True, folder="Yard/Stage16/Playground")

# 6 Bars / basket
if mesh_ok("SM_Playground_Basket"):
    spawn_m("S16_PG_Bars","SM_Playground_Basket",(2400,-2400,0), yaw=90, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_PG)
if mesh_ok("SM_Vertical_Stair"):
    spawn_m("S16_PG_Monkey","SM_Vertical_Stair",(2500,-2300,0), yaw=90, scale=(1.15,1.0,1.1), col=True, folder="Yard/Stage16/Playground")

# 7 Rocket
if mesh_ok("SM_Rocket_01"):
    spawn_m("S16_PG_Rocket","SM_Rocket_01",(2900,-2850,0), yaw=-35, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_ROCKET)

# 8 Turtle
if mesh_ok("SM_Turtle"):
    a=spawn_m("S16_PG_Turtle","SM_Turtle",(-1100,-1950,0), yaw=110, scale=1.15, col=True, folder="Yard/Stage16/Playground")
    if a and MI_PG: apply_mat(a, MI_PG)

# 9 Teeter
teeter="SM_Teeterboard" if mesh_ok("SM_Teeterboard") else ("SM_teeterboard_01" if mesh_ok("SM_teeterboard_01") else None)
if teeter:
    spawn_m("S16_PG_Teeter", teeter, (-1400,-2100,0), yaw=55, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=MI_PG)
elif mesh_ok("BP_Teeter"):
    spawn_m("S16_PG_Teeter","BP_Teeter",(-1400,-2100,0), yaw=55, scale=1.0, col=True, folder="Yard/Stage16/Playground")

# 10 Tires
tire="SM_Tire_01" if mesh_ok("SM_Tire_01") else None
if tire:
    for i,ang in enumerate(range(0,360,45)):
        x=-900+math.cos(math.radians(ang))*200; y=-1750+math.sin(math.radians(ang))*200
        if blocked(x,y,20): continue
        spawn_m("S16_PG_TireBorder_%02d"%i, tire, (x,y,8), yaw=ang, scale=1.0, col=True, folder="Yard/Stage16/Playground")
    for i,(x,y) in enumerate([(-2000,-2500),(-500,-3000),(2000,-3000),(2600,-2100),(-2200,-2100),(1500,-1800)]):
        if blocked(x,y,20): continue
        spawn_m("S16_PG_TireLoose_%d"%i, tire, (x,y,12), yaw=J(180), scale=1.0, col=True, folder="Yard/Stage16/Playground", knock=True, mass=18.0)

# 11 Fence with NS corridor gaps
fence="SM_Black_Fence_01" if mesh_ok("SM_Black_Fence_01") else ("SM_Fence_01" if mesh_ok("SM_Fence_01") else None)
pillar="SM_Black_Fence_Pillar" if mesh_ok("SM_Black_Fence_Pillar") else None
if fence:
    segs=[]
    for x in range(-2400,2800,300):
        if not (350 < x < 1100):
            segs.append((x,-3180,0)); segs.append((x,-1580,180))
    for y in range(-3100,-1650,300):
        segs.append((-2480,y,90)); segs.append((2920,y,-90))
    for i,(x,y,yaw) in enumerate(segs):
        if in_lane(x,y,80): continue
        spawn_m("S16_PG_Fence_%03d"%i, fence, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Fence")
        if pillar and i%3==0:
            spawn_m("S16_PG_FencePillar_%03d"%i, pillar, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Fence")

# 12 Hockey NE separated
hfence = "SM_BlackFence_03A" if mesh_ok("SM_BlackFence_03A") else fence
hx,hy=2800,-1600
if hfence:
    for i,dx in enumerate((-200,-100,0,100,200)):
        spawn_m("S16_Hockey_S_%d"%i, hfence, (hx+dx,hy-200,0), yaw=0, scale=1.0, col=True, folder="Yard/Stage16/Hockey")
        spawn_m("S16_Hockey_N_%d"%i, hfence, (hx+dx,hy+200,0), yaw=0, scale=1.0, col=True, folder="Yard/Stage16/Hockey")
    for i,dy in enumerate((-100,0,100)):
        spawn_m("S16_Hockey_W_%d"%i, hfence, (hx-220,hy+dy,0), yaw=90, scale=1.0, col=True, folder="Yard/Stage16/Hockey")
        spawn_m("S16_Hockey_E_%d"%i, hfence, (hx+220,hy+dy,0), yaw=90, scale=1.0, col=True, folder="Yard/Stage16/Hockey")
    for i,dx in enumerate((-150,0,150)):
        spawn_m("S16_Hockey_Board_%d"%i, hfence, (hx+dx,hy-210,0), yaw=0, scale=(1.0,1.0,1.2), col=True, folder="Yard/Stage16/Hockey")

# 13 Benches
bench="SM_Bench_01" if mesh_ok("SM_Bench_01") else ("SM_Bench_02" if mesh_ok("SM_Bench_02") else None)
if bench:
    for i,(x,y,yaw) in enumerate([
        (-1800,-3000,10),(-1200,-3050,5),(1500,-3050,-5),(2200,-3000,0),
        (-1800,-1650,175),(-400,-1600,180),(1500,-1600,185),(2200,-1650,170),
        (-2400,-2300,90),(3000,-2500,-90),
    ]):
        if blocked(x,y,20): continue
        spawn_m("S16_Bench_%d"%i, bench, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Benches")

# 14 Domino
if mesh_ok("BP_RW_Depo_Table"):
    spawn_m("S16_DominoTable","BP_RW_Depo_Table",(-2000,-2850,0), yaw=25, scale=1.0, col=True, folder="Yard/Stage16/Clutter")
elif mesh_ok("SM_RW_Table_02"):
    spawn_m("S16_DominoTable","SM_RW_Table_02",(-2000,-2850,0), yaw=25, scale=1.0, col=True, folder="Yard/Stage16/Clutter")
elif mesh_ok("Table01"):
    spawn_m("S16_DominoTable","Table01",(-2000,-2850,0), yaw=25, scale=1.0, col=True, folder="Yard/Stage16/Clutter")
chair="SM_Wood_Chair_01" if mesh_ok("SM_Wood_Chair_01") else bench
if chair:
    for i,ang in enumerate((0,90,180,270)):
        x=-2000+math.cos(math.radians(ang+25))*120
        y=-2850+math.sin(math.radians(ang+25))*120
        spawn_m("S16_DominoChair_%d"%i, chair, (x,y,0), yaw=ang+25, scale=1.0, col=True, folder="Yard/Stage16/Clutter", knock=True, mass=12.0)

# 15 Laundry poles no cloth
pole_mesh="SM_Black_Fence_Pillar" if mesh_ok("SM_Black_Fence_Pillar") else ("SM_Fence_02_Pillar" if mesh_ok("SM_Fence_02_Pillar") else None)
if pole_mesh:
    for i,(x,y) in enumerate([(-2550,-2700),(-2550,-2500),(-2550,-2300),(-2550,-2100),(-2550,-1900),(-2550,-1700)]):
        spawn_m("S16_LaundryPole_%d"%i, pole_mesh, (x,y,0), yaw=0, scale=(1.0,1.0,1.6), col=True, folder="Yard/Stage16/Laundry")

# 16 Booth Cupola
booth="SM_Cupola_P" if mesh_ok("SM_Cupola_P") else ("SM_Cupola_P_02" if mesh_ok("SM_Cupola_P_02") else ("SM_Cupola_A" if mesh_ok("SM_Cupola_A") else None))
if booth:
    spawn_m("S16_GraffitiBooth", booth, (-2550,-3000,0), yaw=15, scale=1.0, col=True, folder="Yard/Stage16/Booth", mat=MI_CUPOLA)
elif mesh_ok("BP_Atraction_Cupola"):
    spawn_m("S16_GraffitiBooth","BP_Atraction_Cupola",(-2550,-3000,0), yaw=15, scale=0.35, col=True, folder="Yard/Stage16/Booth")

# 17 Parkour containers / vault fences — gap at corridor
for i,x in enumerate([-2000,-1400,1600,2300,3000]):
    if 350 < x < 1100: continue
    cmesh="SM_Container_01" if mesh_ok("SM_Container_01") else ("SM_Container_02" if mesh_ok("SM_Container_02") else None)
    if cmesh:
        spawn_m("S16_ParkourContainer_%d"%i, cmesh, (x,-3450,0), yaw=90 if i%2==0 else 0, scale=0.85, col=True, folder="Yard/Stage16/Parkour")
if fence:
    for i,x in enumerate([-1800,-1200,1500,2100,2700]):
        if 350 < x < 1100: continue
        spawn_m("S16_VaultFence_%d"%i, fence, (x,-3380,0), yaw=0, scale=1.0, col=True, folder="Yard/Stage16/Parkour")
if mesh_ok("SM_Container_02"):
    for i in range(3):
        spawn_m("S16_Garage_%d"%i, "SM_Container_02", (3600,-3200+i*320,0), yaw=90, scale=1.0, col=True, folder="Yard/Stage16/Garages")

# 18 Knockables
def kn(name, mesh, loc, yaw=0, scale=1.0, mass=10.0):
    return spawn_m(name, mesh, loc, yaw=yaw, scale=scale, col=True, folder="Yard/Stage16/Knock", knock=True, mass=mass)
for i,(x,y) in enumerate([(-2400,-3000),(-2300,-2950),(2700,-3100),(-500,-1600),(2000,-1600),(-2600,-1800)]):
    if mesh_ok("SM_Barrel_01"): kn("S16_Barrel_%d"%i,"SM_Barrel_01",(x,y,40), yaw=J(180), mass=25.0)
for i,(x,y) in enumerate([(-1000,-2900),(1800,-2900),(-2200,-2600)]):
    if mesh_ok("SM_Pallet1"): kn("S16_Pallet_%d"%i,"SM_Pallet1",(x,y,15), yaw=J(40), mass=15.0)
if mesh_ok("cardboard_box_01_1k"):
    for i,(x,y) in enumerate([(3100,-2500),(-2700,-2500),(3200,-2800)]):
        kn("S16_Cardboard_%d"%i,"cardboard_box_01_1k",(x,y,20), yaw=J(180), scale=1.5, mass=4.0)
if mesh_ok("dry_branches_medium_01_a"):
    for i,(x,y) in enumerate([(-600,-2900),(2100,-1750)]):
        kn("S16_Branch_%d"%i,"dry_branches_medium_01_a",(x,y,10), yaw=J(180), scale=2.0, mass=3.0)

# 19 Leaf decals
leaf_pts=[]
for _ in range(40):
    x=random.uniform(-2400,3000); y=random.uniform(-3100,-1550)
    if in_lane(x,y,100): continue
    leaf_pts.append((x,y))
for i,(x,y) in enumerate(leaf_pts):
    mi=random.choice([W2["mudleaves"],W2["drydecay"],W2["winter"],W2["grass"],MI_LEAF_POP,MI_LEAF_DRY])
    if mi is None: continue
    decal(mi, x, y, random.uniform(80,160), random.uniform(80,160), J(180), kind="Leaf")
for i,(x,y) in enumerate([(-2700,-3400),(0,-3400),(2000,-3400),(3200,-3000),(-2700,-1300),(500,-1300),(2500,-1300)]):
    if W2["tracks"]:
        decal(W2["tracks"], x, y, 140, 90, J(20), kind="Track")

# 20 Wires — dark-mat cylinders only (not white)
CYL=U.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
poles=[]
for a in S.EAS.get_all_level_actors():
    if a.get_level().get_outer().get_name()!="L_Courtyard": continue
    lb=a.get_actor_label() or ""
    if "StreetLight" in lb or "Pole" in lb or "Pillar_Light" in lb:
        t=a.get_actor_location(); poles.append((t.x,t.y,t.z))
wires=0
if MI_WIRE and CYL and len(poles)>=2:
    used=set()
    for i,p1 in enumerate(poles):
        best=None; bd=1e18
        for j,p2 in enumerate(poles):
            if i>=j: continue
            d=(p1[0]-p2[0])**2+(p1[1]-p2[1])**2
            if 400**2 < d < 7000**2 and d<bd:
                bd=d; best=j
        if best is None: continue
        key=(min(i,best),max(i,best))
        if key in used: continue
        used.add(key)
        p2=poles[best]
        mx=(p1[0]+p2[0])*0.5; my=(p1[1]+p2[1])*0.5
        mz=max(p1[2],p2[2])+280
        dx=p2[0]-p1[0]; dy=p2[1]-p1[1]
        dist=math.sqrt(dx*dx+dy*dy)
        yaw=math.degrees(math.atan2(dy,dx))
        a=S.EAS.spawn_actor_from_object(CYL, U.Vector(mx,my,mz), U.Rotator(pitch=90,yaw=yaw,roll=0))
        if a is None: continue
        a.set_actor_scale3d(U.Vector(0.04, 0.04, dist/100.0))
        a.set_actor_label("S16_Wire_%02d"%wires); a.set_folder_path("Yard/Stage16/Wires")
        a.tags=[U.Name(TAG), U.Name("DVOR_GEN"), U.Name("DvorNoCollide")]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            c.set_material(0, MI_WIRE)
            c.set_collision_profile_name("NoCollision")
            c.set_cast_shadow(False)
        wires+=1
        if wires>=20: break
res["wires"]=wires

# 21 HDRI / fog
hdr=U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/HDRI/misty_dawn_1k")
for a in S.EAS.get_all_level_actors():
    sk=a.get_component_by_class(U.SkyLightComponent)
    if sk and hdr:
        try:
            sk.set_editor_property("source_type", U.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
            sk.set_editor_property("cubemap", hdr)
            res["fog"]="hdr_ok"
        except Exception as ex:
            res["fog"]=str(ex)[:120]
    fog=a.get_component_by_class(U.ExponentialHeightFogComponent)
    if fog:
        try: fog.set_editor_property("fog_density", 0.028)
        except Exception: pass

# 22 Boost street lights for readable shots
for a in S.EAS.get_all_level_actors():
    lb=a.get_actor_label() or ""
    if "StreetLight" in lb and "_LGT" in lb:
        for c in a.get_components_by_class(U.LightComponent):
            try:
                intens=c.get_editor_property("intensity")
                c.set_editor_property("intensity", max(float(intens)*1.35, 8000.0))
            except Exception: pass

# 23 Destroy any Stage16 BasicShape that is NOT a dark wire
white=0
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.get_editor_property("static_mesh")
        if sm is None: continue
        path=str(sm.get_path_name())
        if "/Engine/BasicShapes/" not in path: continue
        lb=a.get_actor_label() or ""
        mat0=c.get_material(0)
        if lb.startswith("S16_Wire_") and mat0 is not None:
            continue
        L("DESTROY white/prim %s %s"%(lb, path))
        S.EAS.destroy_actor(a); white+=1
        break
res["white_destroyed"]=white

c={"playground":0,"hockey":0,"benches":0,"laundry_poles":0,"parkour":0,"knockable_tags":len(res["knockable"]),"decals":res["decals"],"wires":wires,"booth":0,"other":0}
for name,_,_,_ in res["spawned"]:
    if name.startswith("S16_PG_"): c["playground"]+=1
    elif name.startswith("S16_Hockey"): c["hockey"]+=1
    elif name.startswith("S16_Bench"): c["benches"]+=1
    elif name.startswith("S16_Laundry"): c["laundry_poles"]+=1
    elif name.startswith("S16_Parkour") or name.startswith("S16_Vault") or name.startswith("S16_Garage"): c["parkour"]+=1
    elif name.startswith("S16_Graffiti"): c["booth"]+=1
    else: c["other"]+=1
res["counts"]=c
L("spawned=%d counts=%s mats=%d white_destroyed=%d"%(len(res["spawned"]),c,len(res["mats_applied"]),white))

S.save()
try:
    U.EditorLevelLibrary.save_current_level()
except Exception:
    pass
open(os.path.join(OUT,"relayout.json"),"w",encoding="utf-8").write(json.dumps(res, indent=2, ensure_ascii=False))
U.log("DVOR_S16D DONE spawned=%d white_destroyed=%d"%(len(res["spawned"]),white))
