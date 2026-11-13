# -*- coding: utf-8 -*-
"""Stage16G careful apply: NO bulk heuristic deletes.
Restore already done on disk for Flat/P/Courtyard.
This script: verify restore, mood lighting, meshy cars/doors, open exit, fence gaps, autumn trees.
"""
import unreal as U, os, sys, json, math, random, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16G"
rnd=random.Random(2007)
res={"log":[],"verified":{},"imported_cars":[],"imported_doors":[],"placed_cars":[],
     "placed_doors":[],"lights":{},"exit":[],"fence_gaps":[],"trees":[],"porch":[],
     "reviewed_for_delete":[],"destroyed":[],"hidden_old":[],"spawned":[]}
def L(s):
    res["log"].append(s); U.log("DVOR_S16G "+s)

def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

def destroy_reviewed(a, reason):
    """Only call after appending to reviewed_for_delete with explicit reason."""
    lb=a.get_actor_label() or a.get_name()
    t=a.get_actor_location()
    res["reviewed_for_delete"].append([lb, round(t.x), round(t.y), reason])
    res["destroyed"].append([lb, round(t.x), round(t.y), reason])
    S.EAS.destroy_actor(a)

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
# verify across sublevels
for lvl in ["L_Flat","L_Courtyard"]:
    try: U.EditorLevelLibrary.set_current_level_by_name(lvl)
    except Exception: pass

S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint",
        "/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty","/Game/Dvor2007")

# ---------- verify restored actors ----------
need=["S10_Curtain_Room","S10_Curtain_Kitchen","Rain_Runtime","KWin_Blocker","COL_K_Buffet",
      "Leaves_ISM_0","Block_A_West_Door","Block_A_West_Canopy","PG_Slide","S16_PG_Slide"]
found={k:False for k in need}
labels_sample=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    for k in need:
        if lb==k or lb.startswith(k): found[k]=True
    if re.search(r"Curtain|Rain_Runtime|Blocker|Leaves_ISM|Canopy|Container|StreetLight", lb):
        t=a.get_actor_location()
        labels_sample.append([lb, round(t.x), round(t.y), round(t.z)])
res["verified"]=found
L("verify "+json.dumps(found))
# unhide anything wrongly hidden that is functional
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"Curtain|Rain_Runtime|Blocker|COL_|Leaves_ISM|Canopy|Door", lb) and not re.search(r"S15_Car_|W124|Gaz24", lb):
        try:
            a.set_actor_hidden_in_game(False)
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(True)
            except Exception: pass

U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

# ---------- lighting mood (ref: dark sky, few cool streetlamps, warm windows 15-25%, readable) ----------
# Restore ALL interior lights first (Flat + any with intensity 0 that aren't intentionally off)
interior_restored=0; street_set=0; win_added=0
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    comps=a.get_components_by_class(U.LightComponent)
    if not comps: continue
    # interior: flat kitchen/room/stair labels or deep negative Y apartment zone / high Z indoor
    is_interior=bool(re.search(r"Flat|Kitchen|Room|Hall|Stair|Apt|Interior|S7_|S8_|S9_Light|S10_Light|Ceiling|Lamp_I", lb, re.I))
    is_street=bool(re.search(r"StreetLight|_LGT$", lb))
    is_podyezd=bool(re.search(r"Podyezd|Entrance.*LGT|DoorLight|Canopy.*Light", lb, re.I))
    for c in comps:
        try: old=float(c.intensity)
        except Exception: continue
        if is_interior:
            try:
                c.set_visibility(True)
                # restore to healthy interior levels
                new=max(old, 2500.0) if old<100 else old
                if old<1: new=3500.0
                c.set_intensity(new)
                c.set_light_color(U.LinearColor(1.0, 0.92, 0.75, 1.0))
                interior_restored+=1
            except Exception: pass
        elif is_podyezd:
            try:
                c.set_visibility(True)
                c.set_intensity(max(old, 1800.0) if old<50 else min(max(old,1200), 2800))
                c.set_light_color(U.LinearColor(1.0, 0.85, 0.55, 1.0))
            except Exception: pass
        elif is_street:
            street_set+=1
            # few cool-white sodium/LED pools — moderate, not blown
            try:
                c.set_visibility(True)
                # keep only ~5-6 strong; dim extras more
                if street_set <= 6:
                    c.set_intensity(1800.0)
                    c.set_light_color(U.LinearColor(0.85, 0.92, 1.0, 1.0))  # cool white
                    try: c.set_editor_property("attenuation_radius", 2400.0)
                    except Exception: pass
                    try: c.set_editor_property("bloom_scale", 0.08)
                    except Exception: pass
                else:
                    c.set_intensity(400.0)  # weak fill only
                    c.set_light_color(U.LinearColor(0.8, 0.85, 0.95, 1.0))
            except Exception: pass

# SkyLight modest (dark night, not black crush)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if "SkyLight" in a.get_class().get_name() or "SkyLight" in (a.get_actor_label() or ""):
        for c in a.get_components_by_class(U.SkyLightComponent):
            try:
                c.set_intensity(0.35)
                c.set_light_color(U.LinearColor(0.15, 0.18, 0.28, 1.0))
            except Exception:
                try: c.set_intensity(0.4)
                except Exception: pass
            res["lights"]["skylight"]=0.35

# PP exposure sane (not crushed, not overexposed)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if a.get_class().get_name()!="PostProcessVolume": continue
    try:
        s=a.settings
        s.auto_exposure_min_brightness=0.25
        s.auto_exposure_max_brightness=1.2
        s.auto_exposure_bias=0.15
        s.override_auto_exposure_min_brightness=True
        s.override_auto_exposure_max_brightness=True
        s.override_auto_exposure_bias=True
        a.settings=s
        res["lights"]["pp"]=True
    except Exception as ex:
        L("pp "+str(ex))

# Window lights 15-25% warm
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16G_WinLight_"):
        S.EAS.destroy_actor(a)  # only our prior tags

wins=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if re.search(r"WallWindow|WindowWide|WindowNarrow", lb) and -7000<=t.x<=7000:
        wins.append((t.x,t.y,t.z))
if len(wins)<40:
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if not re.search(r"WallPlain|WallBalcony|Block_.*_P_", lb): continue
        t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        if e.z<180: continue
        for zi in range(1, int(e.z/280)+3):
            z=t.z-e.z+zi*280+140
            if 200<=z<=3000:
                wins.append((t.x, t.y, z))
rnd.shuffle(wins)
n_lit=min(110, max(30, int(len(wins)*0.20)))
tints=[(1.0,0.7,0.38),(1.0,0.85,0.5),(0.95,0.62,0.32),(1.0,0.55,0.25),(0.9,0.75,0.45),(0.7,0.85,1.0)]
for i,(x,y,z) in enumerate(wins[:n_lit]):
    cx,cy=0.0,-2500.0
    dx,dy=cx-x,cy-y; dist=math.sqrt(dx*dx+dy*dy)+1e-3
    pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(x+dx/dist*28,y+dy/dist*28,z), U.Rotator())
    if not pl: continue
    name="S16G_WinLight_%02d"%i
    pl.set_actor_label(name); pl.set_folder_path("Yard/Stage16G/Windows")
    pl.tags=[U.Name(TAG), U.Name("DVOR_WINLIGHT")]
    tint=tints[i%len(tints)]
    if i%7==0: tint=(0.65,0.82,1.0)
    for c in pl.get_components_by_class(U.LightComponent):
        try:
            c.set_intensity(380+(i%5)*40)
            c.set_light_color(U.LinearColor(tint[0],tint[1],tint[2],1))
            c.set_editor_property("attenuation_radius", 300.0)
            c.set_cast_shadows(False)
        except Exception:
            try: c.set_intensity(400)
            except Exception: pass
    win_added+=1
res["lights"].update({"interior_restored":interior_restored,"street_set":street_set,"windows":win_added,"wins_cand":len(wins)})
L("lights int=%d street=%d wins=%d"%(interior_restored,street_set,win_added))

# ---------- reflective puddles: fix remaining Puddle mats, don't mass-delete ----------
# try assign a better material; only destroy if NONE material and label Puddle and reviewed
good=None
for name in ["MI_Puddle_2","MI_Puddle_1","MI_Puddle_01"]:
    if name in S._IDX:
        good=U.load_asset(S._IDX[name]); break
puddle_fixed=0
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("Puddle"): continue
    t=a.get_actor_location()
    if not (-5000<=t.x<=5000 and -5000<=t.y<=500): continue
    if good:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_material(0, good); c.set_cast_shadow(False)
                puddle_fixed+=1
            except Exception: pass
res["lights"]["puddles_fixed"]=puddle_fixed

# ---------- open exit: remove blue steel CONTAINER at road end only (reviewed) ----------
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
containers=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if re.search(r"Container|Kontainer|Shipping", lb, re.I) or (re.search(r"container", lb, re.I)):
        containers.append((a,lb,t,e))
# also mesh-name based near east/south road end
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    # end of road ~ east exit / south-east where route stuck 1945,-3804
    if not (1500<=t.x<=3600 and -4100<=t.y<=-3000): continue
    mats=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: mats.append(c.static_mesh.get_name())
        except Exception: pass
    if any(re.search(r"Container|Cargo|Shipping", m, re.I) for m in mats) or re.search(r"Container|S16_Container", lb):
        if not any(a is x[0] for x in containers):
            containers.append((a,lb,t,e))

L("containers_found=%d"%len(containers))
for a,lb,t,e in containers:
    # ONLY destroy if clearly a container blocking exit corridor
    if (e.x>80 or e.y>80) and (t.y<-3200 or t.x>2000):
        destroy_reviewed(a, "blue_container_blocks_exit_road")
        res["exit"].append(["removed", lb, round(t.x), round(t.y)])

# ensure clear exit lane markers / nudge props out of east exit + matiz
EXIT_ZONES=[(3200,3900,-4100,-3200),(2200,2800,-3700,-3150),(1800,2200,-3900,-3600)]
def in_exit(x,y):
    return any(x0<=x<=x1 and y0<=y<=y1 for x0,x1,y0,y1 in EXIT_ZONES)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if not in_exit(t.x,t.y): continue
    if re.search(r"Fence|Barrel|Pallet|Tire|Cardboard|Parkour|Vault|Garage", lb) and lb.startswith("S16"):
        # nudge west out of lane, do not delete
        a.set_actor_location(U.Vector(t.x-600, t.y, t.z), False, False)
        res["exit"].append(["nudged", lb, round(t.x), round(t.y)])

# ---------- fence gaps along corridor x=700 (y -3670..-1550) ----------
# Open walk gaps: disable collision / move alternate fence segments crossing the corridor strip
CORR_X=(620,780)
CORR_Y=(-3700,-1500)
gap_n=0
fence_in_corr=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "fence" not in lb.lower() and "Fence" not in lb: continue
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    # intersects corridor strip
    if o.x-e.x<=CORR_X[1] and o.x+e.x>=CORR_X[0] and o.y-e.y<=CORR_Y[1] and o.y+e.y>=CORR_Y[0]:
        fence_in_corr.append((a,lb,t))
# every other fence: open a gap by shifting aside + no collision on a 2.5m segment
fence_in_corr.sort(key=lambda x: x[2].y)
for i,(a,lb,t) in enumerate(fence_in_corr):
    # create gaps every ~400 uu along Y
    if int((t.y - CORR_Y[0])/400) % 2 == 0:
        # shift west and disable collision to open walk
        a.set_actor_location(U.Vector(t.x-180, t.y, t.z), False, False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        # keep NoKnock tag
        tags=list(a.tags)
        if "NoKnock" not in set(str(x) for x in tags):
            tags.append(U.Name("NoKnock")); a.tags=tags
        gap_n+=1
        res["fence_gaps"].append([lb, round(t.x), round(t.y)])
    else:
        tags=list(a.tags)
        if "NoKnock" not in set(str(x) for x in tags):
            tags.append(U.Name("NoKnock")); a.tags=tags
L("fence_gaps=%d candidates=%d"%(gap_n,len(fence_in_corr)))

# also tag all fences NoKnock without deleting
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "fence" not in lb.lower() and "Fence" not in lb: continue
    tags=list(a.tags); names=set(str(x) for x in tags)
    if "NoKnock" not in names:
        tags.append(U.Name("NoKnock"))
        tags=[t for t in tags if str(t)!="Knockable"]
        a.tags=tags

# ---------- Meshy cars import + place ----------
CAR_ROOT=r"D:\asset\meshy\cars"
DOOR_ROOT=r"D:\asset\meshy\doors"
CAR_DEST="/Game/Dvor2007/ThirdParty/Meshy/Cars"
DOOR_DEST="/Game/Dvor2007/ThirdParty/Meshy/Doors"
CARS=["sedan_w124style","gaz24_volga","gaz3110_volga","moskvich2141","vaz2109","niva2121","zaz968","passat_b3style","izh2715_kabluk"]

def import_fbx(src, dest_path, asset_name):
    dest_asset=dest_path+"/"+asset_name
    if U.EditorAssetLibrary.does_asset_exist(dest_asset):
        m=U.load_asset(dest_asset)
        if isinstance(m, U.StaticMesh):
            L("exists "+dest_asset); return m
    if not os.path.isfile(src):
        L("MISSING "+src); return None
    if not U.EditorAssetLibrary.does_directory_exist(dest_path):
        U.EditorAssetLibrary.make_directory(dest_path)
    t=U.AssetImportTask(); t.filename=src; t.destination_path=dest_path
    t.destination_name=asset_name; t.automated=True; t.save=True; t.replace_existing=True
    o=U.FbxImportUI(); o.import_mesh=True; o.import_as_skeletal=False
    o.import_materials=True; o.import_textures=True; o.import_animations=False
    o.mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH
    try:
        o.static_mesh_import_data.combine_meshes=True
        o.static_mesh_import_data.auto_generate_collision=True
        o.static_mesh_import_data.generate_lightmap_u_vs=False
        o.static_mesh_import_data.import_uniform_scale=1.0
    except Exception: pass
    t.options=o
    U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    mesh=None
    if U.EditorAssetLibrary.does_asset_exist(dest_asset):
        mesh=U.load_asset(dest_asset)
    if mesh is None:
        for p in U.EditorAssetLibrary.list_assets(dest_path, True, False):
            a=U.load_asset(p)
            if isinstance(a, U.StaticMesh) and asset_name.lower() in p.lower():
                mesh=a; break
    if mesh and isinstance(mesh, U.StaticMesh):
        try:
            ns=mesh.get_editor_property("nanite_settings"); ns.enabled=True
            mesh.set_editor_property("nanite_settings", ns)
        except Exception:
            try: U.EditorStaticMeshLibrary.set_nanite_settings(mesh, True)
            except Exception: pass
        try:
            U.EditorStaticMeshLibrary.add_simple_collisions(mesh, U.ScriptingCollisionShapeType.BOX)
        except Exception:
            try: U.EditorStaticMeshLibrary.add_simple_collisions(mesh, 1)
            except Exception as ex: L("col "+str(ex))
        try: U.EditorAssetLibrary.save_asset(mesh.get_path_name())
        except Exception: pass
        return mesh
    return None

car_meshes={}
for name in CARS:
    m=import_fbx(os.path.join(CAR_ROOT,name,name+".fbx"), CAR_DEST+"/"+name, "SM_"+name)
    if m:
        car_meshes[name]=m; res["imported_cars"].append(name)
L("cars_imported=%d"%len(car_meshes))

door_meshes={}
doors_spec=[
 ("podyezd_steel_intercom", os.path.join(DOOR_ROOT,"podyezd_steel_intercom","podyezd_steel_intercom.fbx")),
 ("apt_dermantin", os.path.join(DOOR_ROOT,"apt_dermantin","apt_dermantin.fbx")),
 ("apt_cheap_steel", os.path.join(DOOR_ROOT,"apt_cheap_steel","apt_cheap_steel.fbx")),
 ("apt_wood_painted", os.path.join(DOOR_ROOT,"apt_wood_painted","alt_v2","apt_wood_painted.fbx")),
]
for name,src in doors_spec:
    m=import_fbx(src, DOOR_DEST+"/"+name, "SM_"+name)
    if m:
        door_meshes[name]=m; res["imported_doors"].append(name)
L("doors_imported=%d"%len(door_meshes))

# place cars: replace W124/Gaz24, fill slots, NoKnock, clear matiz/exit
MATIZ=(2200,2800,-3700,-3150); EAST=(3200,3900,-4100,-3200)
def blocked(x,y):
    return (MATIZ[0]<=x<=MATIZ[1] and MATIZ[2]<=y<=MATIZ[3]) or (EAST[0]<=x<=EAST[1] and EAST[2]<=y<=EAST[3])

occupied=[]
replace={"S15_Car_W124":"sedan_w124style","S15_Car_Gaz24":"gaz24_volga"}
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if "matiz" in lb.lower():
        occupied.append((t.x,t.y)); continue
    for old,new in replace.items():
        if lb==old or lb.startswith(old+"_"):
            if new in car_meshes:
                yaw=a.get_actor_rotation().yaw+90.0  # Blender -X front
                sp=S.EAS.spawn_actor_from_object(car_meshes[new], U.Vector(t.x,t.y,t.z), U.Rotator(0,yaw,0))
                if sp:
                    n="S16G_Car_"+new
                    sp.set_actor_label(n); sp.set_folder_path("Yard/Stage16G/Cars")
                    sp.tags=[U.Name(TAG),U.Name("DVOR_CAR"),U.Name("NoKnock")]
                    for c in sp.get_components_by_class(U.PrimitiveComponent):
                        try: c.set_collision_profile_name("BlockAll")
                        except Exception: pass
                    res["placed_cars"].append([n,round(t.x),round(t.y),new,"replace"])
                    occupied.append((t.x,t.y))
            a.set_actor_hidden_in_game(True)
            try: a.set_is_temporarily_hidden_in_editor(True)
            except Exception: pass
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_visibility(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["hidden_old"].append(lb)

# hide Gaz24_wheels companion
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "Gaz24_wheels" in lb or lb=="S15_Car_Gaz24_wheels":
        a.set_actor_hidden_in_game(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass

slots=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16F_ParkSlot_") or lb.startswith("S16G_ParkSlot_"):
        t=a.get_actor_location(); slots.append((t.x,t.y,t.z,a.get_actor_rotation().yaw))
extra=[(500,-3650,90),(-800,-3650,90),(1000,-1850,180),(-2800,-1850,180),
       (2900,-2400,0),(2600,-2800,0),(1800,-3650,90),(-1600,-3650,90),(2000,-1800,180)]
# recreate slots if none
if not slots:
    for i,(x,y,yaw) in enumerate(extra[:6]):
        if blocked(x,y): continue
        tp=S.EAS.spawn_actor_from_class(U.TargetPoint, U.Vector(x,y,5), U.Rotator(0,yaw,0))
        if tp:
            tp.set_actor_label("S16G_ParkSlot_%02d"%i); tp.set_folder_path("Yard/Stage16G/Parking")
            tp.tags=[U.Name(TAG),U.Name("DVOR_PARKSLOT")]
            slots.append((x,y,5,yaw))

used=set(p[3] for p in res["placed_cars"] if len(p)>3)
remain=[c for c in CARS if c in car_meshes and c not in used]
def too_close(x,y,pts,d=500):
    for px,py in pts:
        if (x-px)**2+(y-py)**2<d*d: return True
    return False
place_pts=list(slots)+[(x,y,5,yaw) for x,y,yaw in extra]
for name in remain:
    for x,y,z,yaw in place_pts:
        if blocked(x,y) or too_close(x,y,occupied,500): continue
        sp=S.EAS.spawn_actor_from_object(car_meshes[name], U.Vector(x,y,z), U.Rotator(0,yaw+90,0))
        if not sp: continue
        n="S16G_Car_"+name
        sp.set_actor_label(n); sp.set_folder_path("Yard/Stage16G/Cars")
        sp.tags=[U.Name(TAG),U.Name("DVOR_CAR"),U.Name("NoKnock")]
        for c in sp.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_profile_name("BlockAll")
            except Exception: pass
        res["placed_cars"].append([n,round(x),round(y),name,"slot"])
        occupied.append((x,y)); break
L("cars_placed=%d"%len(res["placed_cars"]))

# ---------- doors: replace tagged / entrance / stairwell, keep hero ----------
HERO=re.compile(r"Hero|Player|OwnFlat|S7_Door|FlatDoor_Hero|Apartment_Hero", re.I)
podyezd=door_meshes.get("podyezd_steel_intercom")
apt=["apt_dermantin","apt_cheap_steel","apt_wood_painted"]; ai=0
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if HERO.search(lb): continue
    tags=[str(x) for x in a.tags]
    is_door=("DVOR_MESHY_DOOR" in tags) or re.search(r"EntranceDoor|StairDoor|Door_Entrance|Podyezd|Block_.*_Door$", lb) or (lb.endswith("Door") and "Window" not in lb and "Car" not in lb)
    if not is_door: continue
    t=a.get_actor_location(); r=a.get_actor_rotation()
    is_ent=bool(re.search(r"Entrance|Podyezd|Block_.*_Door$", lb, re.I))
    if is_ent and podyezd:
        mesh=podyezd; kind="podyezd_steel_intercom"
    else:
        kind=apt[ai%len(apt)]; ai+=1; mesh=door_meshes.get(kind)
    if not mesh: continue
    sp=S.EAS.spawn_actor_from_object(mesh, U.Vector(t.x,t.y,t.z), U.Rotator(0,r.yaw,0))
    if not sp: continue
    n="S16G_Door_%s_%d"%(kind,len(res["placed_doors"]))
    sp.set_actor_label(n); sp.set_folder_path("Yard/Stage16G/Doors")
    sp.tags=[U.Name(TAG),U.Name("DVOR_DOOR"),U.Name("NoKnock")]
    a.set_actor_hidden_in_game(True)
    try: a.set_is_temporarily_hidden_in_editor(True)
    except Exception: pass
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try: c.set_visibility(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["placed_doors"].append([n,lb,kind,round(t.x),round(t.y)])
L("doors_placed=%d"%len(res["placed_doors"]))

# ---------- porch darken ----------
dark=None
for cand in ["MI_WallOutsidePoundedAsphalt","MI_WallOutside01","MI_WallOutside02"]:
    if cand in S._IDX:
        dark=U.load_asset(S._IDX[cand]); break
if dark:
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""; t=a.get_actor_location()
        if not re.search(r"Entrance|Door|WallPlain|Podyezd|Canopy|Plain", lb, re.I): continue
        for c in a.get_components_by_class(U.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                m=c.get_material(i); mn=m.get_name() if m else "NONE"
                if re.search(r"Outside02|Plain01|CanopyConcrete|FauxStone|Bright|NONE", mn, re.I):
                    try:
                        c.set_material(i, dark)
                        res["porch"].append([lb,mn,dark.get_name()])
                    except Exception: pass
L("porch=%d"%len(res["porch"]))

# ---------- autumn trees (duplicate existing birch/maple with autumn feel near lamps) ----------
tree_srcs=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"Tree_Birch|Tree_Maple|SM_Birch|SM_Maple", lb):
        for c in a.get_components_by_class(U.StaticMeshComponent):
            if c.static_mesh:
                tree_srcs.append((c.static_mesh, a.get_actor_scale3d()))
                break
# unique meshes
uniq=[]; seen=set()
for m,sc in tree_srcs:
    n=m.get_name()
    if n in seen: continue
    seen.add(n); uniq.append((m,sc))
L("tree_meshes=%d"%len(uniq))
spots=[(-2200,-3000),(-1800,-1700),(1600,-3000),(2400,-2000),(-900,-2500),(900,-1700),
       (-2500,-2200),(2800,-2800),(-400,-3200),(400,-1400),(2000,-1400),(-2000,-3600)]
for i,(x,y) in enumerate(spots):
    if not uniq: break
    if blocked(x,y): continue
    m,sc=uniq[i%len(uniq)]
    sp=S.EAS.spawn_actor_from_object(m, U.Vector(x,y,0), U.Rotator(0, rnd.uniform(0,360), 0))
    if not sp: continue
    s=0.85+rnd.random()*0.35
    sp.set_actor_scale3d(U.Vector(sc.x*s, sc.y*s, sc.z*s))
    n="S16G_AutumnTree_%02d"%i
    sp.set_actor_label(n); sp.set_folder_path("Yard/Stage16G/Trees")
    sp.tags=[U.Name(TAG)]
    for c in sp.get_components_by_class(U.PrimitiveComponent):
        try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["trees"].append([n,x,y])
# a few bushes from small trees scaled down
for i,(x,y) in enumerate([(-1500,-2800),(1500,-2600),(-600,-1800),(700,-3000)]):
    if not uniq: break
    m,sc=uniq[i%len(uniq)]
    sp=S.EAS.spawn_actor_from_object(m, U.Vector(x,y,0), U.Rotator(0,rnd.uniform(0,360),0))
    if not sp: continue
    sp.set_actor_scale3d(U.Vector(0.25,0.25,0.2))
    n="S16G_Bush_%02d"%i
    sp.set_actor_label(n); sp.set_folder_path("Yard/Stage16G/Trees")
    sp.tags=[U.Name(TAG)]
    for c in sp.get_components_by_class(U.PrimitiveComponent):
        try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["trees"].append([n,x,y,"bush"])
L("trees=%d"%len(res["trees"]))

S.save()
path=os.path.join(OUT,"s16g_apply.json")
with open(path,"w",encoding="utf-8") as f:
    json.dump(res,f,ensure_ascii=False,indent=2)
L("DONE cars=%d doors=%d wins=%d gaps=%d destroyed=%d"%(
    len(res["placed_cars"]),len(res["placed_doors"]),win_added,gap_n,len(res["destroyed"])))
print("OK", path)
