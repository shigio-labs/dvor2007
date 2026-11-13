# -*- coding: utf-8 -*-
"""s16k style v2: hide leafy trees, warm sodium all lamps, stronger orange fog,
dry brown bushes (ISM), fewer lane-blocking cones. No kiosks."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
rnd=random.Random(86)
res={"log":[],"trees":[],"bushes":[],"lamps":[],"fog":False,"hidden":[],"ism":0,"mats":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16K2 "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False
def find(*names):
    for n in names:
        if n in S._IDX:
            try: return U.load_asset(S._IDX[n])
            except Exception: pass
    for k,v in S._IDX.items():
        kl=k.lower()
        for n in names:
            if n.lower() in kl and (k.startswith("SM_") or "Tree" in k or "Bush" in k or "Branch" in k):
                try: return U.load_asset(v)
                except Exception: pass
    return None

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007","/Engine/BasicShapes","/Game/StarterContent")

# clear prior S16K props
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16K_Bush_") or lb.startswith("S16K_BareTree_") or lb.startswith("S16K_Fog") or lb.startswith("S16K_Trunk_"):
        S.EAS.destroy_actor(a)

# dry brown MID for cone/cylinder bushes
dry_mid=None
try:
    parent=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
    if parent:
        dry_mid=U.MaterialEditingLibrary.create_dynamic_material_instance(None, parent)
        # fallback: just use parent; color via mesh vertex not available — spawn MID asset
except Exception as ex:
    L("dry_mid "+str(ex))
# create a simple brown MI in /Game/Dvor2007 if possible
try:
    mi_path="/Game/Dvor2007/Materials/MI_S16K_DryBush"
    if not U.EditorAssetLibrary.does_asset_exist(mi_path):
        # use existing dark/dirt mat if any
        pass
    dry_mat=find("MI_Dirt","MI_Ground_Dirt","MI_Bark","MI_Tree_Bark","M_Wood","MI_Wood","MI_Concrete_Dirty")
    if dry_mat:
        res["mats"].append(dry_mat.get_name())
except Exception:
    dry_mat=None
dry_mat=find("MI_Dirt","MI_Ground_Dirt","MI_Bark","MI_Tree_Bark","M_Wood","MI_Wood","MI_Concrete_Dirty","M_Basic_Wall")

# --- ALL yard lights → dim warm sodium (incl entrance) ---
SOD=U.LinearColor(1.0, 0.55, 0.18, 1)  # ~2300K
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    in_yard=(-4500<=t.x<=4500 and -5000<=t.y<=800)
    lights=[]
    try: lights=list(a.get_components_by_class(U.LightComponent) or [])
    except Exception: lights=[]
    if not lights: continue
    is_named=bool(re.search(r"StreetLight|Street_Lamp|Lamp|Lantern|EntranceLamp|Porch|Фонар|Light", lb, re.I))
    if not (is_named and in_yard):
        if not (in_yard and re.search(r"Light|Lamp", lb, re.I)):
            continue
    for c in lights:
        try:
            # entrance porch slightly brighter but still warm/dim; street dimmer
            if re.search(r"Entrance|Porch", lb, re.I):
                c.set_intensity(280.0)
            elif re.search(r"SkyLight|Sky_Light", lb, re.I):
                c.set_intensity(0.18)
            else:
                c.set_intensity(320.0)
            try: c.set_light_color(SOD)
            except Exception: pass
            try: c.set_editor_property("attenuation_radius", 1100.0)
            except Exception: pass
            try: c.set_editor_property("volumetric_scattering_intensity", 1.2)
            except Exception: pass
            try: c.set_cast_shadows(True)
            except Exception: pass
            # Temperature if available
            try: c.set_editor_property("use_temperature", True); c.set_editor_property("temperature", 2300.0)
            except Exception: pass
            res["lamps"].append(lb)
        except Exception as ex:
            L("lamp "+lb+" "+str(ex))
L("lamps=%d"%len(res["lamps"]))

# --- orange height fog stronger ---
fog_set=False
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    try: comps=list(a.get_components_by_class(U.ExponentialHeightFogComponent) or [])
    except Exception: comps=[]
    if not comps: continue
    for c in comps:
        try:
            c.set_editor_property("fog_density", 0.045)
            c.set_editor_property("fog_height_falloff", 0.18)
            try: c.set_editor_property("fog_inscattering_color", U.LinearColor(0.62, 0.34, 0.10, 1))
            except Exception: pass
            try: c.set_editor_property("directional_inscattering_color", U.LinearColor(0.75, 0.42, 0.12, 1))
            except Exception: pass
            try: c.set_editor_property("volumetric_fog", True)
            except Exception: pass
            try: c.set_editor_property("volumetric_fog_scattering_distribution", 0.3)
            except Exception: pass
            fog_set=True
        except Exception as ex:
            L("fog "+str(ex))
if not fog_set:
    try:
        fog=S.EAS.spawn_actor_from_class(U.ExponentialHeightFog, U.Vector(0,-2500,0), U.Rotator())
        if fog:
            fog.set_actor_label("S16K_Fog"); fog.set_folder_path("Yard/Stage16K")
            fog.tags=[U.Name(TAG)]
            for c in fog.get_components_by_class(U.ExponentialHeightFogComponent):
                try:
                    c.set_editor_property("fog_density", 0.045)
                    c.set_editor_property("fog_height_falloff", 0.18)
                    c.set_editor_property("fog_inscattering_color", U.LinearColor(0.62, 0.34, 0.10, 1))
                    try: c.set_editor_property("volumetric_fog", True)
                    except Exception: pass
                except Exception: pass
            fog_set=True; L("spawned_fog")
    except Exception as ex:
        L("fog_spawn "+str(ex))
res["fog"]=fog_set

# --- HIDE leafy trees / strip foliage; spawn thin trunks ---
bare_mesh=find("SM_Tree_Bare","SM_DeadTree","SM_TreeWinter","SM_Birch_Bare","SM_Tree_NoLeaves",
               "SM_Tree_Dead","SM_Pine_Dead","SM_Aspen_Winter","SM_TreeBare","SM_Dead_Tree")
bush_mesh=find("SM_Bush_Dry","SM_Bush_Dead","SM_Shrub_Dead","SM_Bush01","SM_Bush","SM_Plant_Bush","SM_Shrub")
branch_mesh=find("SM_Branch","SM_DeadBranch","SM_Twig","SM_Stick")
cyl=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder")
cone=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cone")
L("bare=%s bush=%s branch=%s"%(
    bare_mesh.get_name() if bare_mesh else None,
    bush_mesh.get_name() if bush_mesh else None,
    branch_mesh.get_name() if branch_mesh else None))

hidden_tree_locs=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"Tree|S16G_AutumnTree|Birch|Maple|Oak|Foliage|Canopy", lb, re.I): continue
    t=a.get_actor_location()
    if not (-4000<=t.x<=4000 and -4500<=t.y<=500): continue
    if bare_mesh:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(bare_mesh); c.set_cast_shadow(True)
                res["trees"].append(["swap_bare", lb])
            except Exception: pass
        continue
    # no bare mesh: hide leafy actor, remember location for trunk
    try:
        a.set_actor_hidden_in_game(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(False, True)
            except Exception: pass
            try: c.set_hidden_in_game(True, True)
            except Exception: pass
        res["hidden"].append(lb)
        hidden_tree_locs.append((t.x, t.y, t.z, lb))
        res["trees"].append(["hide_leafy", lb])
    except Exception as ex:
        L("hide "+lb+" "+str(ex))

# spawn thin brown trunks + branch cones at hidden tree spots
trunk_mesh=bare_mesh or cyl
for i,(x,y,z,lb) in enumerate(hidden_tree_locs[:24]):
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,z), U.Rotator(0,rnd.uniform(0,360),0))
    if not a: continue
    a.set_actor_label("S16K_Trunk_%02d"%i); a.set_folder_path("Yard/Stage16K/Trees")
    a.tags=[U.Name(TAG)]
    if bare_mesh:
        a.set_actor_scale3d(U.Vector(1.0,1.0,1.15))
    else:
        a.set_actor_scale3d(U.Vector(0.35,0.35,4.5))  # thin trunk
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(trunk_mesh); c.set_cast_shadow(True)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if dry_mat:
                try: c.set_material(0, dry_mat)
                except Exception: pass
        except Exception: pass
    # 2-3 dry branch cones around trunk
    for j in range(3):
        bx=x+rnd.uniform(-80,80); by=y+rnd.uniform(-80,80)
        b=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(bx,by,z+rnd.uniform(40,180)), U.Rotator(rnd.uniform(-20,20),rnd.uniform(0,360),rnd.uniform(-15,15)))
        if not b: continue
        b.set_actor_label("S16K_Bush_T%02d_%d"%(i,j)); b.set_folder_path("Yard/Stage16K/Bushes")
        b.tags=[U.Name(TAG)]
        sc=rnd.uniform(0.5,1.1)
        b.set_actor_scale3d(U.Vector(sc,sc,sc*rnd.uniform(0.8,1.4)))
        for c in b.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(branch_mesh or bush_mesh or cone)
                c.set_cast_shadow(False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                if dry_mat:
                    try: c.set_material(0, dry_mat)
                    except Exception: pass
            except Exception: pass
        res["bushes"].append(["tree_branch", i, j])

# --- dry bushes along facades / edges, AVOID lane center (x 200..900, y -4200..-2000 camera corridor) ---
spots=[]
for x in range(-2400, 3000, 160):
    for y in (-3650, -3400, -3000, -2600, -2200, -1800, -1500):
        # keep lane walkable/visible: skip central corridor strip
        if 150<=x<=950 and -4200<=y<=-2000: continue
        if rnd.random()<0.5:
            spots.append((x+rnd.uniform(-30,30), y+rnd.uniform(-25,25), 88+rnd.uniform(0,18)))
for y in range(-3600, -1400, 110):
    spots.append((-2850+rnd.uniform(-15,15), y, 92))
    spots.append((2950+rnd.uniform(-15,15), y, 92))
    if rnd.random()<0.4 and not (150<=700<=950):
        spots.append((50+rnd.uniform(-40,40), y, 90))   # west of lane
        spots.append((1100+rnd.uniform(-40,40), y, 90)) # east of lane — enclose without blocking view

rnd.shuffle(spots)
spots=spots[:70]
mesh=bush_mesh or branch_mesh or cone
# Prefer InstancedStaticMeshActor-style: one ISM actor with many instances
ism_ok=False
try:
    ism_actor=S.EAS.spawn_actor_from_class(U.Actor, U.Vector(0,-2500,90), U.Rotator())
    if ism_actor:
        ism_actor.set_actor_label("S16K_Bush_ISM"); ism_actor.set_folder_path("Yard/Stage16K/Bushes")
        ism_actor.tags=[U.Name(TAG)]
        ism=ism_actor.add_component_by_class(U.InstancedStaticMeshComponent, False, U.Transform(), False)
        if ism:
            ism.set_static_mesh(mesh)
            ism.set_cast_shadow(False)
            ism.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if dry_mat:
                try: ism.set_material(0, dry_mat)
                except Exception: pass
            for i,(x,y,z) in enumerate(spots):
                sc=rnd.uniform(0.7,1.5)
                xf=U.Transform(
                    U.Rotator(0, rnd.uniform(0,360), 0),
                    U.Vector(x,y,z),
                    U.Vector(sc, sc, sc*rnd.uniform(0.65,1.25)))
                ism.add_instance(xf)
                res["bushes"].append([i, round(x), round(y)])
            res["ism"]=len(spots)
            ism_ok=True
            L("ISM_bushes=%d"%len(spots))
except Exception as ex:
    L("ism_fail "+str(ex)); ism_ok=False

if not ism_ok:
    for i,(x,y,z) in enumerate(spots):
        a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,z), U.Rotator(0, rnd.uniform(0,360), 0))
        if not a: continue
        a.set_actor_label("S16K_Bush_%03d"%i); a.set_folder_path("Yard/Stage16K/Bushes")
        a.tags=[U.Name(TAG)]
        sc=rnd.uniform(0.7,1.5)
        a.set_actor_scale3d(U.Vector(sc, sc, sc*rnd.uniform(0.65,1.25)))
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(mesh)
                c.set_cast_shadow(False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                if dry_mat:
                    try: c.set_material(0, dry_mat)
                    except Exception: pass
            except Exception: pass
        res["bushes"].append([i, round(x), round(y)])
    L("static_bushes=%d"%len(res["bushes"]))

# puddles visible
puddle_mat=find("MI_Puddle_2","MI_Puddle_1","MI_Puddle_01")
np=0
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("Puddle"): continue
    t=a.get_actor_location()
    if not (-4000<=t.x<=4000 and -4500<=t.y<=0): continue
    try: a.set_actor_hidden_in_game(False)
    except Exception: pass
    if puddle_mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_material(0, puddle_mat); c.set_cast_shadow(False)
            except Exception: pass
    np+=1
res["puddles"]=np

# dim skylight again
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"SkyLight|Sky_Light", lb, re.I):
        for c in a.get_components_by_class(U.SkyLightComponent):
            try: c.set_intensity(0.2)
            except Exception: pass

S.save()
open(os.path.join(OUT,"s16k_style_yard2.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE bushes=%d trees=%d lamps=%d fog=%s hidden=%d ism=%d"%(len(res["bushes"]),len(res["trees"]),len(res["lamps"]),res["fog"],len(res["hidden"]),res["ism"]))
print("OK")
