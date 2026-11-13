# -*- coding: utf-8 -*-
"""Stage16 courtyard dress: dense playground (ref City Core), autumn wave1+wave2, knockables, wires, booth, poles no laundry."""
import unreal as U, os, sys, json, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
random.seed(2007_16)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index(
 "/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
 "/Game/SovietMisc/Meshes","/Game/Dvor2007/Meshes","/Game/Dvor2007/ThirdParty",
 "/Game/Dvor2007/ThirdParty/Wave2","/Game/Dvor2007/ThirdParty/Megascans/Autumn"
)
res={"log":[],"spawned":[],"knockable":[],"decals":0,"hidden":[],"fog":None,"wires":0,"counts":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16C "+s)
L("cleared %d"%S.clear(TAG))

acts={a.get_actor_label():a for a in S.EAS.get_all_level_actors() if a.get_level().get_outer().get_name()=="L_Courtyard"}
# drive lanes keep clear (same as s15 + exit gap y~-3700)
LANES=[(-8000,3900,-4100,-3480),(3380,3860,-4100,-500),(-3600,3860,-1180,-540)]
def in_lane(x,y,m=0.0):
    return any(x0+m<x<x1-m and y0+m<y<y1-m for x0,x1,y0,y1 in LANES)
def J(a=30): return random.uniform(-a,a)

# ---------- helpers ----------
CUBE=U.load_asset("/Engine/BasicShapes/Cube.Cube")
CYL=U.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
SPH=U.load_asset("/Engine/BasicShapes/Sphere.Sphere")
PLANE=U.load_asset("/Engine/BasicShapes/Plane.Plane")

def mesh_ok(n):
    return n in S._IDX

def spawn_m(name, mesh, loc, yaw=0.0, scale=1.0, col=True, folder="Yard/Stage16", knock=False, mass=20.0, pitch=0.0, roll=0.0):
    if isinstance(scale,(int,float)): scale=(scale,scale,scale)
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
    for c in a.get_components_by_class(U.StaticMeshComponent):
        if col:
            c.set_collision_profile_name("BlockAll")
            if knock:
                try:
                    c.set_simulate_physics(False)  # code worker enables on hit
                    c.set_editor_property("body_instance", c.body_instance)
                    bi=c.get_editor_property("body_instance")
                    # mass override via set_mass_override
                    try: c.set_mass_override_in_kg(U.Name("None"), mass, True)
                    except Exception:
                        try: c.set_editor_property("mass_in_kg_override", mass)
                        except Exception: pass
                except Exception as ex:
                    res["log"].append("knock setup "+name+" "+str(ex)[:80])
        else:
            c.set_collision_profile_name("NoCollision")
        if not knock and not col:
            c.set_cast_shadow(False)
    res["spawned"].append([name, mesh, [round(v) for v in loc], knock])
    if knock: res["knockable"].append([name, mass])
    return a

def spawn_prim(name, prim, loc, yaw=0.0, scale=(1,1,1), col=True, folder="Yard/Stage16", mat=None, knock=False, mass=15.0):
    a=S.EAS.spawn_actor_from_object(prim, U.Vector(*loc), U.Rotator(yaw=yaw))
    a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label(name); a.set_folder_path(folder)
    tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    if knock: tags.append(U.Name("Knockable"))
    a.tags=tags
    for c in a.get_components_by_class(U.StaticMeshComponent):
        if mat: c.set_material(0, mat)
        if col: c.set_collision_profile_name("BlockAll")
        else: c.set_collision_profile_name("NoCollision"); c.set_cast_shadow(False)
        if knock:
            try: c.set_mass_override_in_kg(U.Name("None"), mass, True)
            except Exception: pass
    res["spawned"].append([name, prim.get_name(), [round(v) for v in loc], knock])
    if knock: res["knockable"].append([name, mass])
    return a

def decal(mi_path, x, y, hy, hz, yaw, order=2, depth=35.0, z=6.0, kind="W2"):
    if in_lane(x,y,120): return None
    mi=U.load_asset(mi_path) if isinstance(mi_path,str) else mi_path
    if mi is None: return None
    d=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(x,y,z), U.Rotator(roll=0,pitch=-90,yaw=yaw))
    n=res["decals"]; d.set_actor_label("S16_%s_%03d"%(kind,n)); d.set_folder_path("Yard/Stage16_Leaves")
    d.tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    dc=d.get_component_by_class(U.DecalComponent); dc.set_decal_material(mi)
    dc.set_editor_property("decal_size", U.Vector(depth,hy,hz))
    dc.set_editor_property("sort_order", order)
    dc.set_editor_property("fade_screen_size", 0.002)
    # no collision on decals by nature
    res["decals"]+=1
    return d

# materials
MI_LEAF_POP=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_Poplar")
MI_LEAF_DRY=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafDecal_DryLitter")
MI_LEAF_MOIST=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafBlend_Moist")
MI_LEAF_FALL=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafBlend_Fallen")
MI_LEAF_BIRCH=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafBlend_Birch")
MI_LEAF_MULCH=U.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/MI_LeafBlend_Mulch")
W2={
 "mudleaves":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_BrownMudLeaves"),
 "drydecay":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_DryDecay"),
 "winter":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_WinterLeaves"),
 "tracks":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_MuddyTracks"),
 "withered":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_WitheredGrass"),
 "bark":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2Decal_BarkDebris"),
 "mud":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2_BrownMud02"),
 "grass":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2_WitheredGrass"),
 "asphalt":U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/MI_W2_Asphalt03"),
}
for k,v in W2.items():
    if v is None: L("W2 miss "+k)

# simple colored mats for rainbow / rust pipes
def make_color_mi(name, rgb, rough=0.55):
    p="/Game/Dvor2007/Materials/Instances/"+name
    if U.EditorAssetLibrary.does_asset_exist(p): return U.load_asset(p)
    # use engine basic colored
    return None

# ---------- 1) PLAYGROUND DENSE FILL (island x -2600..3000, y -3200..-1500) ----------
# Keep existing PG_* ; add missing pieces around them.
# Rainbow climbing arch: SM_Playground_A (or procedural arcs)
if mesh_ok("SM_Playground_A"):
    spawn_m("S16_PG_RainbowArch","SM_Playground_A",(900,-2300,0), yaw=25, scale=1.0, col=True, folder="Yard/Stage16/Playground")
elif mesh_ok("Playground_A"):
    spawn_m("S16_PG_RainbowArch","Playground_A",(900,-2300,0), yaw=25, scale=1.0, col=True, folder="Yard/Stage16/Playground")
else:
    # procedural rainbow: 5 bent pipe arches from cylinders
    for i,col in enumerate([(0.9,0.2,0.2),(0.9,0.55,0.1),(0.9,0.85,0.15),(0.2,0.7,0.3),(0.2,0.4,0.9)]):
        a=spawn_prim("S16_PG_RainbowPipe_%d"%i, CYL, (850+i*35,-2280,40+i*25), yaw=90, scale=(0.18,0.18,3.2+i*0.15), col=True, folder="Yard/Stage16/Playground")
        if a:
            a.set_actor_rotation(U.Rotator(pitch=0, yaw=90, roll=65-i*10), False)

# Swings via BP
for i,bp in enumerate(("BP_Playgruond_01","BP_Playgruond_02","BP_Playground_A")):
    if mesh_ok(bp) or bp in S._IDX:
        spawn_m("S16_PG_Swing_%d"%i, bp, (1400+i*280,-2550+i*40,0), yaw=-15+i*10, scale=1.0, col=True, folder="Yard/Stage16/Playground")

# Carousel / roundabout: use Teeterboard stand + procedural ring, or second basket
if mesh_ok("SM_Teeterboard"):
    spawn_m("S16_PG_CarouselBase","SM_Teeterboard",(400,-2550,0), yaw=40, scale=(1.1,1.1,1.0), col=True, folder="Yard/Stage16/Playground")
# procedural carousel platform
spawn_prim("S16_PG_CarouselRing", CYL, (400,-2550,18), scale=(2.4,2.4,0.12), col=True, folder="Yard/Stage16/Playground")
for i in range(6):
    ang=i*60
    x=400+math.cos(math.radians(ang))*160; y=-2550+math.sin(math.radians(ang))*160
    spawn_prim("S16_PG_CarouselSeat_%d"%i, CUBE, (x,y,55), yaw=ang, scale=(0.55,0.25,0.45), col=True, folder="Yard/Stage16/Playground")

# Rocket
if mesh_ok("SM_Rocket_01"):
    spawn_m("S16_PG_Rocket","SM_Rocket_01",(1900,-1850,0), yaw=-40, scale=1.05, col=True, folder="Yard/Stage16/Playground")

# Turtle near sandbox
if mesh_ok("SM_Turtle"):
    spawn_m("S16_PG_Turtle","SM_Turtle",(650,-1950,0), yaw=120, scale=1.2, col=True, folder="Yard/Stage16/Playground")

# Extra slide / teeter / monkey bars
if mesh_ok("SM_Playground_Slide"):
    spawn_m("S16_PG_Slide2","SM_Playground_Slide",(2200,-2800,0), yaw=200, scale=1.0, col=True, folder="Yard/Stage16/Playground")
if mesh_ok("SM_Teeterboard_B"):
    spawn_m("S16_PG_Teeter2","SM_Teeterboard_B",(1100,-2800,0), yaw=70, scale=1.0, col=True, folder="Yard/Stage16/Playground")
if mesh_ok("SM_Vertical_Stair"):
    spawn_m("S16_PG_MonkeyBars","SM_Vertical_Stair",(1600,-2100,0), yaw=90, scale=(1.2,1.0,1.15), col=True, folder="Yard/Stage16/Playground")
    spawn_m("S16_PG_MonkeyBars2","SM_Vertical_Stair",(1680,-2100,0), yaw=90, scale=(1.2,1.0,1.15), col=True, folder="Yard/Stage16/Playground")
    # top bar
    spawn_prim("S16_PG_MonkeyTop", CYL, (1640,-2100,210), yaw=0, scale=(0.12,0.12,1.6), col=True, folder="Yard/Stage16/Playground")

# Second sandbox with mushroom canopy (procedural)
spawn_prim("S16_PG_Sandbox2_Border", CYL, (-200,-2000,12), scale=(2.0,2.0,0.25), col=True, folder="Yard/Stage16/Playground")
spawn_prim("S16_PG_MushroomStem", CYL, (-200,-2000,90), scale=(0.25,0.25,1.5), col=True, folder="Yard/Stage16/Playground")
spawn_prim("S16_PG_MushroomCap", SPH, (-200,-2000,175), scale=(2.2,2.2,0.7), col=True, folder="Yard/Stage16/Playground")

# Tire half-buried border around main sandbox + scattered
tire_mesh="SM_Tire_01" if mesh_ok("SM_Tire_01") else ("SM_Luaz_01_Wheel" if mesh_ok("SM_Luaz_01_Wheel") else None)
if tire_mesh:
    for i,ang in enumerate(range(0,360,40)):
        x=450+math.cos(math.radians(ang))*210; y=-1800+math.sin(math.radians(ang))*210
        spawn_m("S16_PG_TireBorder_%02d"%i, tire_mesh, (x,y,8), yaw=ang, scale=1.0, col=True, folder="Yard/Stage16/Playground", knock=False)
    for i,(x,y) in enumerate([(-800,-2400),(200,-2900),(2500,-2100),(1000,-1600),(2800,-3000),(-1500,-2100)]):
        spawn_m("S16_PG_TireLoose_%d"%i, tire_mesh, (x,y,12), yaw=J(180), scale=1.0, col=True, folder="Yard/Stage16/Playground", knock=True, mass=18.0)
        if mesh_ok("SM_Tire_02") and i%2==0:
            spawn_m("S16_PG_TireStack_%d"%i, "SM_Tire_02", (x+60,y+40,35), yaw=J(180), scale=1.0, col=True, folder="Yard/Stage16/Playground", knock=True, mass=22.0)

# Low rusted metal fence around playground island (parkour-friendly ~90-110cm)
fence="SM_Black_Fence_01" if mesh_ok("SM_Black_Fence_01") else ("SM_Fence_01" if mesh_ok("SM_Fence_01") else None)
pillar="SM_Black_Fence_Pillar" if mesh_ok("SM_Black_Fence_Pillar") else ("SM_Fence_02_Pillar" if mesh_ok("SM_Fence_02_Pillar") else None)
# fence segments along island inner offset (not into road)
if fence:
    # south edge (toward road y=-3200), north y=-1550, west x=-2500, east x=2900
    segs=[]
    for x in range(-2400,2800,280):
        segs.append((x,-3180,0))
        segs.append((x,-1580,180))
    for y in range(-3100,-1650,280):
        segs.append((-2480,y,90))
        segs.append((2920,y,-90))
    for i,(x,y,yaw) in enumerate(segs):
        if in_lane(x,y,80): continue
        spawn_m("S16_PG_Fence_%03d"%i, fence, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Fence")
        if pillar and i%3==0:
            spawn_m("S16_PG_FencePillar_%03d"%i, pillar, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Fence")

# Hockey / football cage (corner NE of island)
if fence:
    hx,hy=2400,-1700
    for i,dx in enumerate((-220,-110,0,110,220)):
        spawn_m("S16_Hockey_S_%d"%i, fence, (hx+dx,hy-180,0), yaw=0, scale=1.05, col=True, folder="Yard/Stage16/Hockey")
        spawn_m("S16_Hockey_N_%d"%i, fence, (hx+dx,hy+180,0), yaw=0, scale=1.05, col=True, folder="Yard/Stage16/Hockey")
    for i,dy in enumerate((-120,0,120)):
        spawn_m("S16_Hockey_W_%d"%i, fence, (hx-250,hy+dy,0), yaw=90, scale=1.05, col=True, folder="Yard/Stage16/Hockey")
        spawn_m("S16_Hockey_E_%d"%i, fence, (hx+250,hy+dy,0), yaw=90, scale=1.05, col=True, folder="Yard/Stage16/Hockey")
    # backboard / net proxy
    spawn_prim("S16_Hockey_Board", CUBE, (hx,hy-170,120), scale=(4.5,0.15,1.8), col=True, folder="Yard/Stage16/Hockey")

# Extra benches (painted metal/wood)
bench="SM_Bench_01" if mesh_ok("SM_Bench_01") else ("SM_Bench_02" if mesh_ok("SM_Bench_02") else None)
if bench:
    for i,(x,y,yaw) in enumerate([
        (-1800,-3000,10),(-1200,-3000,5),(800,-3000,-5),(1600,-3000,0),
        (-1800,-1650,175),(-900,-1650,180),(600,-1650,185),(1800,-1650,170),
        (-2300,-2300,90),(2700,-2400,-90),
    ]):
        spawn_m("S16_Bench_%02d"%i, bench, (x,y,0), yaw=yaw, scale=1.0, col=True, folder="Yard/Stage16/Benches")

# Domino table + chairs
table="WoodenTable_01" if mesh_ok("WoodenTable_01") else None
chair="painted_wooden_chair_01" if mesh_ok("painted_wooden_chair_01") else ("SM_Wood_Chair_01" if mesh_ok("SM_Wood_Chair_01") else None)
if table:
    spawn_m("S16_DominoTable", table, (-900,-2300,0), yaw=30, scale=1.0, col=True, folder="Yard/Stage16/Clutter", knock=False)
if chair:
    for i,ang in enumerate((0,90,180,270)):
        x=-900+math.cos(math.radians(ang+30))*90; y=-2300+math.sin(math.radians(ang+30))*90
        spawn_m("S16_DominoChair_%d"%i, chair, (x,y,0), yaw=ang+30, scale=1.0, col=True, folder="Yard/Stage16/Clutter", knock=True, mass=12.0)

# Laundry poles T-shape NO cloth (hide existing Laundry_Cloth_*)
for lab,a in list(acts.items()):
    if lab.startswith("Laundry_Cloth_"):
        a.set_editor_property("hidden", True)
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        res["hidden"].append(lab)
# add T racks on lawn edges (not island road)
for i,(x,y) in enumerate([(-3200,-2800),(-3200,-2000),(3100,-2800),(3100,-2000),(-2000,-4200),(2500,-200)]):
    spawn_prim("S16_LaundryPole_V_%d"%i, CYL, (x,y,120), scale=(0.12,0.12,2.4), col=True, folder="Yard/Stage16/Laundry")
    spawn_prim("S16_LaundryPole_H_%d"%i, CYL, (x,y,230), yaw=90, scale=(0.1,0.1,2.0), col=True, folder="Yard/Stage16/Laundry")

# Graffiti utility booth
booth_mat=U.load_asset("/Game/Dvor2007/Materials/Instances/MI_FenceGraffiti") if U.EditorAssetLibrary.does_asset_exist("/Game/Dvor2007/Materials/Instances/MI_FenceGraffiti") else None
spawn_prim("S16_GraffitiBooth", CUBE, (-2600,-2900,110), yaw=15, scale=(2.2,1.6,2.2), col=True, folder="Yard/Stage16/Booth", mat=booth_mat)
spawn_prim("S16_GraffitiBoothRoof", CUBE, (-2600,-2900,230), yaw=15, scale=(2.4,1.8,0.15), col=True, folder="Yard/Stage16/Booth")

# Parkour containers / low walls near island edge (not blocking exit y~-3700)
if mesh_ok("SM_Container_01"):
    spawn_m("S16_ParkourContainer_0","SM_Container_01",(3000,-2300,0), yaw=90, scale=0.85, col=True, folder="Yard/Stage16/Parkour")
if mesh_ok("SM_Container_02"):
    spawn_m("S16_ParkourContainer_1","SM_Container_02",(3000,-2050,0), yaw=95, scale=0.85, col=True, folder="Yard/Stage16/Parkour")
# low vault rails / pipe fences (~80cm)
for i,x in enumerate(range(-2000,2500,450)):
    spawn_prim("S16_VaultRail_%d"%i, CYL, (x,-3350,70), yaw=0, scale=(0.1,0.1,3.5), col=True, folder="Yard/Stage16/Parkour")
    spawn_prim("S16_VaultPostL_%d"%i, CYL, (x-170,-3350,40), scale=(0.12,0.12,0.8), col=True, folder="Yard/Stage16/Parkour")
    spawn_prim("S16_VaultPostR_%d"%i, CYL, (x+170,-3350,40), scale=(0.12,0.12,0.8), col=True, folder="Yard/Stage16/Parkour")

# Garages row (compact, far east edge near cars but not in exit)
for i in range(4):
    spawn_prim("S16_Garage_%d"%i, CUBE, (3600,-3200+i*280,110), yaw=90, scale=(2.4,3.0,2.2), col=True, folder="Yard/Stage16/Garages")
    spawn_prim("S16_GarageDoor_%d"%i, CUBE, (3460,-3200+i*280,95), yaw=90, scale=(0.12,2.6,1.9), col=True, folder="Yard/Stage16/Garages")

# ---------- 2) KNOCKABLE CLUTTER ----------
def kn(name, mesh, loc, yaw=0, scale=1.0, mass=10.0):
    return spawn_m(name, mesh, loc, yaw=yaw, scale=scale, col=True, folder="Yard/Stage16/Knockable", knock=True, mass=mass)

# trash bags
for i,(x,y) in enumerate([(-2400,-3000),(-2300,-2950),(2700,-3100),(1000,-3200),(-500,-1600),(2000,-1600),(-2600,-1800)]):
    if mesh_ok("SM_Trashbag01"):
        kn("S16_Trashbag_%d"%i, "SM_Trashbag01" if i%2==0 else ("SM_Trashbag02" if mesh_ok("SM_Trashbag02") else "SM_Trashbag01"), (x,y,20), yaw=J(180), mass=8.0)
    elif mesh_ok("trashbag"):
        kn("S16_Trashbag_%d"%i, "trashbag", (x,y,20), yaw=J(180), mass=8.0)

# bottles
if mesh_ok("SM_BottleOfVodka01"):
    for i,(x,y) in enumerate([(-1000,-2400),(-950,-2380),(500,-2700),(1800,-2500),(-2000,-2800)]):
        kn("S16_Bottle_%d"%i, "SM_BottleOfVodka01", (x,y,15), yaw=J(180), scale=1.0, mass=1.2)

# barrels / cans / crates / buckets
if mesh_ok("SM_Barrel_01"):
    for i,(x,y) in enumerate([(3100,-2500),(3150,-2650),(-2700,-2500)]):
        kn("S16_Barrel_%d"%i, "SM_Barrel_01" if i%2==0 else ("SM_Barrel_02" if mesh_ok("SM_Barrel_02") else "SM_Barrel_01"), (x,y,0), yaw=J(40), mass=45.0)
if mesh_ok("SM_Pallet1"):
    kn("S16_Pallet_0","SM_Pallet1",(3050,-2400,10), yaw=20, mass=25.0)
if mesh_ok("SM_Canistre"):
    for i,(x,y) in enumerate([(3200,-2800),(-2550,-2700)]):
        kn("S16_Canistre_%d"%i,"SM_Canistre",(x,y,20), yaw=J(90), mass=14.0)
if mesh_ok("plastic_crate_01"):
    for i,(x,y) in enumerate([(800,-2100),(-600,-2700),(2100,-2300)]):
        kn("S16_Crate_%d"%i,"plastic_crate_01",(x,y,20), yaw=J(90), mass=9.0)
if mesh_ok("SM_Gaz_Ballone_02"):
    kn("S16_GasBottle_0","SM_Gaz_Ballone_02",(-2650,-2750,0), yaw=10, mass=30.0)
if mesh_ok("SM_Trashcan_01"):
    for i,(x,y) in enumerate([(1200,-3150),(-1500,-1600),(2500,-1600)]):
        spawn_m("S16_Trashcan_%d"%i,"SM_Trashcan_01",(x,y,0), yaw=J(30), col=True, folder="Yard/Stage16/Clutter", knock=True, mass=28.0)

# cardboard from wave2 gltf if imported
card_paths=[]
for root in ("/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox",):
    if U.EditorAssetLibrary.does_directory_exist(root):
        for p in U.EditorAssetLibrary.list_assets(root, True, False):
            ad=U.EditorAssetLibrary.find_asset_data(p)
            cls=str(ad.asset_class_path.asset_name) if hasattr(ad,"asset_class_path") else str(ad.asset_class)
            if cls=="StaticMesh": card_paths.append(p)
for i,p in enumerate(card_paths[:4]):
    m=U.load_asset(p)
    a=S.EAS.spawn_actor_from_object(m, U.Vector(-2200+i*80,-2850,25), U.Rotator(yaw=J(180)))
    if a:
        a.set_actor_label("S16_Cardboard_%d"%i); a.set_folder_path("Yard/Stage16/Knockable")
        a.tags=[U.Name(TAG),U.Name("DVOR_GEN"),U.Name("Knockable")]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            c.set_collision_profile_name("BlockAll")
            try: c.set_mass_override_in_kg(U.Name("None"), 6.0, True)
            except Exception: pass
        res["knockable"].append(["S16_Cardboard_%d"%i,6.0]); res["spawned"].append(["S16_Cardboard_%d"%i,p,[ -2200+i*80,-2850,25],True])

# dry branches
br_paths=[]
for root in ("/Game/Dvor2007/ThirdParty/Wave2/Props/DryBranches","/Game/Dvor2007/ThirdParty/Wave2/Props/DeadBranch"):
    if U.EditorAssetLibrary.does_directory_exist(root):
        for p in U.EditorAssetLibrary.list_assets(root, True, False):
            ad=U.EditorAssetLibrary.find_asset_data(p)
            cls=str(ad.asset_class_path.asset_name) if hasattr(ad,"asset_class_path") else str(ad.asset_class)
            if cls=="StaticMesh": br_paths.append(p)
for i,p in enumerate(br_paths[:6]):
    m=U.load_asset(p)
    x=random.uniform(-2200,2600); y=random.uniform(-3000,-1700)
    if in_lane(x,y,100): continue
    a=S.EAS.spawn_actor_from_object(m, U.Vector(x,y,5), U.Rotator(yaw=J(180), pitch=J(20)))
    if a:
        a.set_actor_scale3d(U.Vector(1.2,1.2,1.2))
        a.set_actor_label("S16_Branch_%d"%i); a.set_folder_path("Yard/Stage16/Autumn")
        a.tags=[U.Name(TAG),U.Name("DVOR_GEN"),U.Name("Knockable")]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            c.set_collision_profile_name("BlockAll")
            try: c.set_mass_override_in_kg(U.Name("None"), 5.0, True)
            except Exception: pass
        res["knockable"].append(["S16_Branch_%d"%i,5.0])

# Tag existing small yard props as Knockable if not already
for lab,a in acts.items():
    if any(lab.startswith(p) for p in ("Bench_A","Bench_B","Bench_C")) and "Trash" in lab:
        if U.Name("Knockable") not in a.tags:
            a.tags=list(a.tags)+[U.Name("Knockable")]
            res["knockable"].append([lab,25.0])
    if lab.startswith("S11_TyrePlanter_") or lab.startswith("S10_Yard_Bag") or lab.startswith("S10_Yard_Canister"):
        if U.Name("Knockable") not in a.tags:
            a.tags=list(a.tags)+[U.Name("Knockable")]
            res["knockable"].append([lab,20.0])

# ---------- 3) AUTUMN ATMOSPHERE: more leaves on playground, mud, withered grass, puddles ----------
# dense leaf blends on island mud
for i in range(28):
    x=random.uniform(-2400,2800); y=random.uniform(-3100,-1600)
    mi=random.choice([MI_LEAF_FALL, MI_LEAF_BIRCH, MI_LEAF_MULCH, MI_LEAF_MOIST, W2.get("mudleaves"), W2.get("drydecay"), W2.get("winter")])
    if mi is None: continue
    decal(mi, x, y, 140+J(40), 160+J(50), J(180), order=0, kind="IsleBlend")
# withered grass patches
for i in range(18):
    x=random.uniform(-2400,2800); y=random.uniform(-3100,-1600)
    mi=W2.get("withered") or MI_LEAF_MULCH
    if mi: decal(mi, x, y, 100+J(30), 120+J(40), J(180), order=1, kind="Wither")
# muddy tracks near curb / vault rails
for x in range(-2000,2500,420):
    mi=W2.get("tracks") or MI_LEAF_MOIST
    if mi: decal(mi, x+J(40), -3320+J(20), 80, 160, 90+J(8), order=2, kind="Tracks")
# bark debris / dry leaves near trees on island
for tlab in ("Tree_Maple_00","Tree_Birch_01","Tree_Birch_02","Tree_Maple_03","Tree_Birch_04","Tree_Maple_07"):
    a=acts.get(tlab)
    if not a: continue
    p=a.get_actor_location()
    for k in range(3):
        mi=W2.get("bark") or W2.get("drydecay") or MI_LEAF_FALL
        if mi: decal(mi, p.x+J(120), p.y+J(120), 90+J(20), 100+J(25), J(180), order=1, kind="TreeLitter")
# more poplar patches on asphalt edges of island (not deep in lanes)
for i, (x,y) in enumerate([(-2700,-3400),(0,-3400),(2000,-3400),(3200,-3000),(-2700,-1300),(500,-1300),(2500,-1300)]):
    if MI_LEAF_POP: decal(MI_LEAF_POP, x+J(60), y+J(40), 90+J(20), 100+J(20), J(180), order=3, kind="AsphaltPatch")
# extra puddles on island
puddle_mi=U.load_asset("/Game/Dvor2007/Materials/Instances/MI_Puddle_2")
for i,(x,y,sx,sy) in enumerate([
    (0,-2500,2.5,1.8),(1200,-2700,2.0,1.5),(-1200,-2200,1.8,2.2),(2000,-2000,2.2,1.6),
    (-500,-2900,1.6,1.4),(800,-1800,1.5,1.5),(-2000,-2600,2.0,1.7)
]):
    if puddle_mi is None: break
    a=spawn_prim("S16_Puddle_%d"%i, PLANE, (x,y,2), yaw=J(180), scale=(sx,sy,1), col=False, folder="Yard/Stage16/Puddles", mat=puddle_mi)
    if a:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_profile_name("NoCollision")
# apply withered/mud material overlay planes on island ground corners (no collision)
if W2.get("grass"):
    for i,(x,y,sx,sy) in enumerate([(-1500,-2800,8,5),(1500,-2800,8,5),(-1500,-1900,7,5),(1500,-1900,7,5),(0,-2350,10,6)]):
        spawn_prim("S16_WitheredPatch_%d"%i, PLANE, (x,y,4), yaw=J(20), scale=(sx,sy,1), col=False, folder="Yard/Stage16/Autumn", mat=W2["grass"])
if W2.get("mud"):
    for i,(x,y,sx,sy) in enumerate([(400,-2100,5,4),(-800,-2500,4,3),(2200,-2500,4,3)]):
        spawn_prim("S16_MudPatch_%d"%i, PLANE, (x,y,3), yaw=J(30), scale=(sx,sy,1), col=False, folder="Yard/Stage16/Autumn", mat=W2["mud"])

# ensure leaf cards/decals have no collision (already) + disable collision on any S15 leaf cards
for lab,a in acts.items():
    if lab.startswith(("S15_Leaf","Leaves_ISM_","S16_")) or "LeafCard" in lab:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_profile_name("NoCollision")

# ---------- 4) OVERHEAD WIRES + FOG ----------
# wires between street lights / poles
poles=[]
for lab,a in acts.items():
    if lab.startswith("StreetLight_") and not lab.endswith("_LGT"):
        poles.append(a.get_actor_location())
# also laundry poles and entrance lamps
for lab,a in acts.items():
    if "EntranceLamp" in lab and lab.endswith("_Pole"):
        poles.append(a.get_actor_location())
# add a few utility poles
for i,(x,y) in enumerate([(-3000,-3500),(3300,-3500),(-3000,-1200),(3300,-1200),(0,-3500)]):
    spawn_prim("S16_UtilPole_%d"%i, CYL, (x,y,400), scale=(0.2,0.2,8.0), col=True, folder="Yard/Stage16/Wires")
    poles.append(U.Vector(x,y,750))
# connect nearest poles with thin cylinders as cables
used=set()
for i,p in enumerate(poles):
    # find 2 nearest
    dists=sorted((( (p.x-q.x)**2+(p.y-q.y)**2 , j,q) for j,q in enumerate(poles) if j!=i))
    for _,j,q in dists[:2]:
        key=tuple(sorted((i,j)))
        if key in used: continue
        used.add(key)
        mx=(p.x+q.x)*0.5; my=(p.y+q.y)*0.5
        mz=max(p.z,q.z)+80
        dx=q.x-p.x; dy=q.y-p.y; dist=math.hypot(dx,dy)
        if dist<400 or dist>7000: continue
        yaw=math.degrees(math.atan2(dy,dx))
        # sag approximated by lower mid z
        a=spawn_prim("S16_Wire_%d_%d"%(i,j), CYL, (mx,my,mz-40), yaw=yaw, scale=(0.03,0.03,dist/100.0), col=False, folder="Yard/Stage16/Wires")
        if a:
            # rotate cylinder along XY: default cyl is Z-up, we need X-aligned -> pitch 90
            a.set_actor_rotation(U.Rotator(pitch=90, yaw=yaw, roll=0), False)
            res["wires"]+=1

# Exponential height fog
fog=None
for a in S.EAS.get_all_level_actors():
    if a.get_class().get_name()=="ExponentialHeightFog":
        fog=a; break
if fog is None:
    fog=S.EAS.spawn_actor_from_class(U.ExponentialHeightFog, U.Vector(0,-2000,0), U.Rotator())
    fog.set_actor_label("S16_HeightFog"); fog.set_folder_path("Yard/Stage16/Atmosphere")
    fog.tags=[U.Name(TAG),U.Name("DVOR_GEN")]
try:
    fc=fog.get_component_by_class(U.ExponentialHeightFogComponent)
    fc.set_editor_property("fog_density", 0.028)
    fc.set_editor_property("fog_height_falloff", 0.18)
    fc.set_editor_property("fog_inscattering_color", U.LinearColor(0.45,0.48,0.55,1))
    try: fc.set_editor_property("volumetric_fog", True)
    except Exception: pass
    res["fog"]="tuned"
except Exception as ex:
    res["fog"]="err "+str(ex)[:100]
    L("fog "+str(ex)[:120])

# optional: apply misty dawn as skylight cubemap if imported
hdr=U.load_asset("/Game/Dvor2007/ThirdParty/Wave2/HDRI/misty_dawn_1k")
if hdr:
    for a in S.EAS.get_all_level_actors():
        if a.get_class().get_name()=="SkyLight":
            try:
                c=a.get_component_by_class(U.SkyLightComponent)
                c.set_editor_property("source_type", U.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
                # HDRI may be TextureCube after import
                c.set_editor_property("cubemap", hdr)
                res["fog"]=str(res["fog"])+";hdri"
            except Exception as ex:
                L("hdri sky "+str(ex)[:100])
            break

# ---------- 5) disable collision on all new leaf/grass overlay planes ----------
for item in res["spawned"]:
    name=item[0]
    if any(name.startswith(p) for p in ("S16_Withered","S16_MudPatch","S16_Puddle","S16_Wire_")):
        a=None
        for x in S.EAS.get_all_level_actors():
            if x.get_actor_label()==name: a=x; break
        if a:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                c.set_collision_profile_name("NoCollision")

# counts
from collections import Counter
c=Counter()
for n,_,_,_k in ((x[0],x[1],x[2],x[3]) for x in res["spawned"]):
    key=n.split("_")[1] if n.startswith("S16_") else "other"
    # better buckets
    if n.startswith("S16_PG_"): c["playground"]+=1
    elif n.startswith("S16_Hockey"): c["hockey"]+=1
    elif n.startswith("S16_PG_Fence") or n.startswith("S16_PG_FencePillar") or n.startswith("S16_Fence"): c["fence"]+=1
    elif n.startswith("S16_Bench"): c["benches"]+=1
    elif n.startswith("S16_Parkour") or n.startswith("S16_Vault") or n.startswith("S16_Garage"): c["parkour"]+=1
    elif n.startswith("S16_Wire") or n.startswith("S16_UtilPole"): c["wires"]+=1
    elif n.startswith("S16_Laundry"): c["laundry_poles"]+=1
    elif "Knockable" in str(n) or n.startswith(("S16_Trash","S16_Bottle","S16_Barrel","S16_Pallet","S16_Canistre","S16_Crate","S16_Gas","S16_Cardboard","S16_Branch","S16_TireLoose","S16_TireStack")): c["knock_spawned"]+=1
    elif n.startswith("S16_"): c["other_s16"]+=1
res["counts"]=dict(c)
res["counts"]["decals"]=res["decals"]
res["counts"]["knockable_tags"]=len(res["knockable"])
res["counts"]["hidden_laundry_cloth"]=len(res["hidden"])
res["counts"]["wires_segs"]=res["wires"]

S.save()
json.dump(res, open(os.path.join(OUT,"fill.json"),"w"), indent=0, default=str)
L("done spawned=%d decals=%d knock=%d wires=%d"%(len(res["spawned"]),res["decals"],len(res["knockable"]),res["wires"]))
U.SystemLibrary.quit_editor()
