# -*- coding: utf-8 -*-
"""s16k yard style: bare trees, dry bushes (ISM), dim sodium lamps 2000-2700K,
orange height fog, narrower feel via facade bush walls, wet puddles. No kiosks.
Prefer ISM. No bulk delete — hide leafy meshes / retarget."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
rnd=random.Random(85)
res={"log":[],"trees":[],"bushes":[],"lamps":[],"fog":False,"hidden":[],"puddles":0}
def L(s): res["log"].append(s); U.log("DVOR_S16K "+s)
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
        for n in names:
            if n.lower() in k.lower() and (k.startswith("SM_") or k.startswith("MI_")):
                try: return U.load_asset(v)
                except Exception: pass
    return None

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007","/Engine/BasicShapes")

# --- clear prior S16K bushes ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16K_Bush_") or lb.startswith("S16K_BareTree_") or lb.startswith("S16K_Fog"):
        S.EAS.destroy_actor(a)

# --- lamps: dim warm sodium ---
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    lights=a.get_components_by_class(U.LightComponent)
    if not lights: continue
    if not re.search(r"StreetLight|Street_Lamp|Lamp_Street|S16.*Light|Lantern|Фонар", lb, re.I):
        # also any light in yard with high intensity
        t=a.get_actor_location()
        if not (-4000<=t.x<=4000 and -4500<=t.y<=0): continue
        if not re.search(r"Light|Lamp", lb, re.I): continue
    for c in lights:
        try:
            c.set_intensity(450.0)  # dim
            c.set_light_color(U.LinearColor(1.0, 0.62, 0.28, 1))  # ~2200K sodium
            try: c.set_editor_property("attenuation_radius", 1200.0)
            except Exception: pass
            try: c.set_editor_property("volumetric_scattering_intensity", 0.85)
            except Exception: pass
            c.set_cast_shadows(True)
            res["lamps"].append(lb)
        except Exception as ex:
            L("lamp "+str(ex))
L("lamps_dimmed=%d"%len(res["lamps"]))

# --- height fog orange tint ---
fog_set=False
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    # ExponentialHeightFog
    try:
        comps=a.get_components_by_class(U.ExponentialHeightFogComponent)
    except Exception:
        comps=[]
    if not comps and "Fog" not in lb and "HeightFog" not in lb:
        continue
    for c in (comps or [None]):
        try:
            target=c if c else a
            # set via component
            if c:
                c.set_editor_property("fog_density", 0.028)
                c.set_editor_property("fog_height_falloff", 0.12)
                try: c.set_editor_property("fog_inscattering_color", U.LinearColor(0.55, 0.32, 0.12, 1))
                except Exception: pass
                try: c.set_editor_property("directional_inscattering_color", U.LinearColor(0.7, 0.4, 0.15, 1))
                except Exception: pass
                fog_set=True
        except Exception as ex:
            L("fog_comp "+str(ex))
if not fog_set:
    # spawn height fog
    try:
        fog=S.EAS.spawn_actor_from_class(U.ExponentialHeightFog, U.Vector(0,-2500,0), U.Rotator())
        if fog:
            fog.set_actor_label("S16K_Fog"); fog.set_folder_path("Yard/Stage16K")
            fog.tags=[U.Name(TAG)]
            for c in fog.get_components_by_class(U.ExponentialHeightFogComponent):
                try:
                    c.set_editor_property("fog_density", 0.03)
                    c.set_editor_property("fog_height_falloff", 0.15)
                    c.set_editor_property("fog_inscattering_color", U.LinearColor(0.55, 0.32, 0.12, 1))
                except Exception: pass
            fog_set=True; res["fog"]=True
            L("spawned_height_fog")
    except Exception as ex:
        L("fog_spawn "+str(ex))
res["fog"]=fog_set

# --- convert leafy trees to bare / hide canopy ---
bare_mesh=find("SM_Tree_Bare","SM_DeadTree","SM_TreeWinter","SM_Birch_Bare","SM_Tree_NoLeaves","SM_Tree01")
bush_mesh=find("SM_Bush_Dry","SM_Bush_Dead","SM_Shrub","SM_Bush01","SM_Bush","SM_Plant_Bush")
branch_mesh=find("SM_Branch","SM_DeadBranch","SM_Twig")
L("bare=%s bush=%s"%(bare_mesh.get_name() if bare_mesh else None, bush_mesh.get_name() if bush_mesh else None))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"Tree|S16G_AutumnTree|Birch|Maple|Oak", lb, re.I): continue
    t=a.get_actor_location()
    if not (-4000<=t.x<=4000 and -4500<=t.y<=500): continue
    if bare_mesh:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(bare_mesh)
                c.set_cast_shadow(True)
                res["trees"].append(["swap_bare", lb])
            except Exception: pass
    else:
        # strip leafy look: scale thin + hide if autumn leaf tree we spawned
        if lb.startswith("S16G_AutumnTree") or lb.startswith("S16G_Bush"):
            # keep trunk feel: scale Y thinner, or hide and replace with thin cylinder
            a.set_actor_scale3d(U.Vector(0.6,0.6,1.1))
            res["trees"].append(["scale_bareish", lb])

# --- dense dry bushes along facades (ISM-like: many static, no collision, no shadow) ---
# place along building edges: y~-3800..-1400 at x near ± building lines
# Approximate facade lines: west x~-500..0 and east/north blocks
spots=[]
# along north building (y near 0 to -800) — skip
# along road/lane edges and facades
for x in range(-2200, 2800, 180):
    for y in (-3650, -3400, -3000, -2600, -2200, -1800, -1500):
        if rnd.random()<0.55:
            spots.append((x+rnd.uniform(-40,40), y+rnd.uniform(-30,30), 90+rnd.uniform(0,20)))
# denser near facades x=± sides
for y in range(-3600, -1400, 120):
    spots.append((-2800+rnd.uniform(-20,20), y, 95))
    spots.append((2900+rnd.uniform(-20,20), y, 95))
    if rnd.random()<0.5:
        spots.append((700+rnd.uniform(-80,80), y, 92))  # corridor edge shrubs — narrow feel

# limit for perf
rnd.shuffle(spots)
spots=spots[:90]
mesh=bush_mesh or branch_mesh or U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cone")
for i,(x,y,z) in enumerate(spots):
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,z), U.Rotator(0, rnd.uniform(0,360), 0))
    if not a: continue
    a.set_actor_label("S16K_Bush_%03d"%i); a.set_folder_path("Yard/Stage16K/Bushes")
    a.tags=[U.Name(TAG)]
    sc=rnd.uniform(0.8,1.6)
    a.set_actor_scale3d(U.Vector(sc, sc, sc*rnd.uniform(0.7,1.3)))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(mesh)
            c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            try: c.set_editor_property("b_evaluate_world_position_offset", False)
            except Exception: pass
        except Exception: pass
    res["bushes"].append([i, round(x), round(y)])
L("bushes=%d"%len(res["bushes"]))

# a few bare tree extras for density
if bare_mesh:
    for i,pos in enumerate([(-900,-2800), (1200,-2500), (-1500,-2000), (2000,-3000), (400,-1700), (-400,-3200)]):
        a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(pos[0],pos[1],90), U.Rotator(0,rnd.uniform(0,360),0))
        if not a: continue
        a.set_actor_label("S16K_BareTree_%02d"%i); a.set_folder_path("Yard/Stage16K/Trees")
        a.tags=[U.Name(TAG)]
        a.set_actor_scale3d(U.Vector(1.2,1.2,1.3))
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(bare_mesh); c.set_cast_shadow(True)
                c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            except Exception: pass
        res["trees"].append(["extra_bare", i, pos[0], pos[1]])

# --- wet puddles: ensure existing puddles visible + assign wet mat ---
puddle_mat=find("MI_Puddle_2","MI_Puddle_1","MI_Puddle_01")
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
            res["puddles"]+=1

# --- skylight / pp dim ---
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"SkyLight|Sky_Light", lb, re.I):
        for c in a.get_components_by_class(U.SkyLightComponent):
            try: c.set_intensity(0.25)
            except Exception: pass
            res["lamps"].append("skylight_dim")

S.save()
open(os.path.join(OUT,"s16k_style_yard.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE bushes=%d trees=%d lamps=%d fog=%s"%(len(res["bushes"]),len(res["trees"]),len(res["lamps"]),res["fog"]))
print("OK")
