# -*- coding: utf-8 -*-
"""Stage16E: perf cull, route/bench clear, benches ground, carousel fix, overview prep."""
import unreal as U, os, sys, json, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index(
 "/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
 "/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty"
)
res={"log":[],"removed":[],"bench_fixed":[],"carousel":None,"perf":{},"corridor_cleared":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16E "+s)

LANES=[(-8000,3900,-4100,-3480),(3380,3860,-4100,-500),(-3600,3860,-1180,-540)]
# east car exit MUST stay clear: widen around 3550,-3700 and south 700,-3900
CLEAR_ZONES=[
 (3200,3900,-4100,-3200),   # east exit corridor
 (400,1200,-4100,-3300),    # south approach 700,-3900
 (-900,-200,-3200,-2700),   # BenchIsland old spot
 (-900,-300,-3300,-2900),   # BenchIsland new approach -700,-3100
 (2200,2800,-3700,-3150),   # Matiz parking ~2500,-3420 door+exit (~2.5m=250uu + margin)
 (2000,3600,-3900,-3300),   # south-east road toward exit (stuck 2430,-3800)
]
def in_clear(x,y):
    return any(x0<=x<=x1 and y0<=y<=y1 for x0,x1,y0,y1 in CLEAR_ZONES)
def in_lane(x,y,m=40):
    return any(x0+m<x<x1-m and y0+m<y<y1-m for x0,x1,y0,y1 in LANES)

# ---------- 1) DESTROY Stage16 blockers in clear zones / lanes ----------
keep=("S16_Wire_","S16_Leaf","S16_Track")
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    if any(lb.startswith(p) for p in keep): continue
    t=a.get_actor_location()
    o,e=a.get_actor_bounds(False)
    hit=in_clear(t.x,t.y) or in_lane(t.x,t.y,20)
    if not hit:
        for zx0,zx1,zy0,zy1 in CLEAR_ZONES:
            if o.x+e.x<zx0 or o.x-e.x>zx1 or o.y+e.y<zy0 or o.y-e.y>zy1: continue
            hit=True; break
    if not hit: continue
    # remove parkour/garage/fence/knock/tires in these corridors; also any Stage16 with collision in east exit
    if (lb.startswith("S16_Parkour") or lb.startswith("S16_Vault") or lb.startswith("S16_Garage")
        or lb.startswith("S16_PG_Fence") or lb.startswith("S16_Barrel") or lb.startswith("S16_Pallet")
        or lb.startswith("S16_Cardboard") or lb.startswith("S16_Branch") or lb.startswith("S16_PG_Tire")
        or lb.startswith("S16_Container") or "Parkour" in lb or "Garage" in lb
        or in_clear(t.x,t.y)):
        # don't destroy core playground pieces unless in clear zone center
        core=("S16_PG_Sandbox","S16_PG_Buratino","S16_PG_Swing","S16_PG_Carousel","S16_PG_Slide",
              "S16_PG_Rainbow","S16_PG_Bars","S16_PG_Rocket","S16_PG_Turtle","S16_PG_Teeter",
              "S16_PG_Monkey","S16_Hockey","S16_Bench","S16_Domino","S16_Laundry","S16_Graffiti")
        if any(lb.startswith(c) for c in core) and not (3200<=t.x<=3900 and -4100<=t.y<=-3200):
            # still clear if squarely in east exit
            if not in_clear(t.x,t.y):
                continue
        res["removed"].append([lb, round(t.x), round(t.y)])
        S.EAS.destroy_actor(a)

L("removed_blockers=%d"%len(res["removed"]))

# ---------- 2) PERF: shadows off small props/wires; cull distances; thin decals; fog ----------
shadow_off_n=0; cull_n=0; decal_culled=0
for a in S.EAS.get_all_level_actors():
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    # wires / leaf decals / small knockables: no shadows
    no_shadow = (lb.startswith("S16_Wire_") or lb.startswith("S16_Leaf") or lb.startswith("S16_Track")
                 or lb.startswith("S16_Barrel") or lb.startswith("S16_Pallet") or lb.startswith("S16_Cardboard")
                 or lb.startswith("S16_Branch") or lb.startswith("S16_PG_Tire") or lb.startswith("S16_DominoChair"))
    for c in a.get_components_by_class(U.PrimitiveComponent):
        if no_shadow:
            try:
                c.set_cast_shadow(False); shadow_off_n+=1
            except Exception: pass
        # cull distances: small clutter closer, fences mid
        try:
            if lb.startswith("S16_Wire_") or lb.startswith("S16_Leaf") or lb.startswith("S16_Track"):
                c.set_editor_property("ld_max_draw_distance", 3500.0); cull_n+=1
            elif lb.startswith("S16_Barrel") or lb.startswith("S16_Pallet") or lb.startswith("S16_Cardboard") or lb.startswith("S16_Branch") or lb.startswith("S16_PG_Tire"):
                c.set_editor_property("ld_max_draw_distance", 6000.0); cull_n+=1
            elif lb.startswith("S16_PG_Fence") or lb.startswith("S16_Hockey") or lb.startswith("S16_Laundry"):
                c.set_editor_property("ld_max_draw_distance", 9000.0); cull_n+=1
            elif lb.startswith("S16_Bench") or lb.startswith("S16_Domino"):
                c.set_editor_property("ld_max_draw_distance", 8000.0); cull_n+=1
        except Exception: pass
    # destroy excess leaf decals (keep first 28)
    if lb.startswith("S16_Leaf") or lb.startswith("S16_Track"):
        # count later
        pass

# thin leaf decals: keep at most 28 Leaf + 5 Track
leaf_acts=[]; track_acts=[]
for a in S.EAS.get_all_level_actors():
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16_Leaf"): leaf_acts.append(a)
    elif lb.startswith("S16_Track"): track_acts.append(a)
leaf_acts.sort(key=lambda a: a.get_actor_label())
for a in leaf_acts[28:]:
    S.EAS.destroy_actor(a); decal_culled+=1
for a in track_acts[5:]:
    S.EAS.destroy_actor(a); decal_culled+=1

# fog density down a bit for perf
for a in S.EAS.get_all_level_actors():
    fog=a.get_component_by_class(U.ExponentialHeightFogComponent)
    if fog:
        try:
            fog.set_editor_property("fog_density", 0.018)
            fog.set_editor_property("fog_max_opacity", 0.85)
        except Exception: pass
    # dim / disable cast shadows on extra street light boosts we made — leave intensity but no volumetric if possible
    lb=a.get_actor_label() or ""
    if "StreetLight" in lb and "_LGT" in lb:
        for c in a.get_components_by_class(U.LightComponent):
            try:
                # slightly reduce intensity from prior 1.35x boost
                intens=float(c.get_editor_property("intensity"))
                if intens>6000:
                    c.set_editor_property("intensity", intens*0.75)
                c.set_editor_property("cast_shadows", True)  # keep one quality but
                # disable contact shadows / cheaper
                try: c.set_editor_property("contact_shadow_length", 0.0)
                except Exception: pass
            except Exception: pass

res["perf"]={"shadow_off":shadow_off_n,"cull_set":cull_n,"decals_removed":decal_culled}
L("perf shadow_off=%d cull=%d decals_rm=%d"%(shadow_off_n,cull_n,decal_culled))


# destroy ANY Stage16 in Matiz door bubble (stricter)
MATIZ=(2500,-3420); R=280
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    dx=t.x-MATIZ[0]; dy=t.y-MATIZ[1]
    if dx*dx+dy*dy <= R*R:
        res["removed"].append(["MATIZ_"+lb, round(t.x), round(t.y)])
        S.EAS.destroy_actor(a)
L("matiz_bubble_pass done")

# ---------- 3) BENCHES: fix rotation (yaw only, pitch/roll=0) and ground to Z~0..6 ----------
for a in S.EAS.get_all_level_actors():
    lb=a.get_actor_label() or ""
    if not (lb.startswith("S16_Bench") or lb.startswith("BenchSet_Island") or lb=="S9_Seat_BenchIsland"):
        # also fix Stage16 benches only + existing island benches that look tilted
        if not lb.startswith("S16_Bench"):
            continue
    t=a.get_actor_location()
    r=a.get_actor_rotation()
    # snap pitch/roll to 0; keep yaw
    new_yaw=r.yaw
    # if nearly sideways relative to path (abs pitch/roll large), zero them
    a.set_actor_rotation(U.Rotator(pitch=0, yaw=new_yaw, roll=0), False)
    # ground: place feet near Z=0 (island ground ~3)
    z=3.0
    a.set_actor_location(U.Vector(t.x, t.y, z), False, True)
    res["bench_fixed"].append([lb, round(t.x), round(t.y), round(new_yaw)])
L("benches_fixed=%d"%len(res["bench_fixed"]))

# ---------- 4) CAROUSEL: destroy glitchy Karusel_02; spawn SM_Karusel_03_01 or Teeterboard + SM_Playground_Basket as roundabout proxy ----------
for a in list(S.EAS.get_all_level_actors()):
    lb=a.get_actor_label() or ""
    if lb.startswith("S16_PG_Carousel"):
        S.EAS.destroy_actor(a)
        res["log"].append("destroyed "+lb)

def spawn_m(name, mesh, loc, yaw=0.0, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=None):
    if isinstance(scale,(int,float)): scale=(scale,scale,scale)
    if mesh not in S._IDX:
        L("MISS "+mesh); return None
    m=U.load_asset(S._IDX[mesh])
    a=S.EAS.spawn_actor_from_object(m, U.Vector(*loc), U.Rotator(yaw=yaw))
    if not a: L("FAIL "+name); return None
    a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    if mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                for i in range(max(1,c.get_num_materials())): c.set_material(i, mat)
            except Exception:
                try: c.set_material(0, mat)
                except Exception: pass
    for c in a.get_components_by_class(U.StaticMeshComponent):
        c.set_collision_profile_name("BlockAll" if col else "NoCollision")
        try: c.set_editor_property("ld_max_draw_distance", 10000.0)
        except Exception: pass
    return a

MI_KAR=U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_03") or U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_03_01")
MI_PG=U.load_asset("/Game/PostSovietWorld/Material/Furniture/MI_PlaygroundStuff")
# prefer smaller karusel parts
car=None
if "SM_Karusel_03_01" in S._IDX:
    car=spawn_m("S16_PG_Carousel","SM_Karusel_03_01",(1700,-2650,0), yaw=20, scale=0.55, mat=MI_KAR)
elif "SM_Karusel_02_Dn" in S._IDX:
    car=spawn_m("S16_PG_Carousel","SM_Karusel_02_Dn",(1700,-2650,0), yaw=20, scale=0.7, mat=MI_KAR)
elif "SM_Teeterboard" in S._IDX:
    car=spawn_m("S16_PG_Carousel","SM_Teeterboard",(1700,-2650,0), yaw=20, scale=1.0, mat=MI_PG)
res["carousel"]="ok" if car else "FAIL"
L("carousel=%s"%res["carousel"])

# ensure east exit empty of Stage16 after carousel spawn (carousel is west of east lane - OK at 1700)

# ---------- 5) move BenchIsland seat actor if present, or clear space and note ----------
# find S9_Seat_BenchIsland and move slightly north if blocked
for a in S.EAS.get_all_level_actors():
    if a.get_actor_label()=="S9_Seat_BenchIsland":
        t=a.get_actor_location()
        # move to clear spot near island south edge but not in fence
        a.set_actor_location(U.Vector(-700, -3080, 6), False, True)
        a.set_actor_rotation(U.Rotator(pitch=0, yaw=10, roll=0), False)
        res["bench_island_moved"]=[round(t.x),round(t.y),"->",-700,-3080]
        L("moved BenchIsland seat")
        break

# destroy any remaining Stage16 BasicShapes that aren't dark wires
white=0
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.get_editor_property("static_mesh")
        if not sm: continue
        if "/Engine/BasicShapes/" not in str(sm.get_path_name()): continue
        lb=a.get_actor_label() or ""
        if lb.startswith("S16_Wire_") and c.get_material(0): continue
        S.EAS.destroy_actor(a); white+=1; break
res["white_destroyed"]=white

S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"finish.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2,ensure_ascii=False))
U.log("DVOR_S16E DONE removed=%d benches=%d carousel=%s white=%d"%(len(res["removed"]),len(res["bench_fixed"]),res["carousel"],white))
