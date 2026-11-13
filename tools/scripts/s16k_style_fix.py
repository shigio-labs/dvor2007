# -*- coding: utf-8 -*-
"""Recover: unhide Street/window/leaf-card actors wrongly matched by 'tree' in Street;
keep only real trees hidden; restore warm sodium + fog; rebuild facade bushes."""
import unreal as U, os, sys, json, re, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
rnd=random.Random(87)
res={"log":[],"unhidden":[],"kept_hidden":[],"bushes":[],"lamps":[],"fog":False}
def L(s): res["log"].append(s); U.log("DVOR_S16KFIX "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007","/Engine/BasicShapes")

TREE_RE=re.compile(r"(S16G_AutumnTree|Birch|Maple|OakTree|_Tree_|Tree_|Foliage|Canopy|LeafCards)", re.I)
# NOT Street

# clear prior S16K bushes/trunks (rebuild)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16K_Bush_") or lb.startswith("S16K_BareTree_") or lb.startswith("S16K_Trunk_"):
        S.EAS.destroy_actor(a)

# unhide wrongly hidden; keep real leafy trees hidden
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    in_yard=(-4500<=t.x<=4500 and -5000<=t.y<=800)
    is_real_tree=bool(TREE_RE.search(lb)) and "Street" not in lb
    # detect currently hidden
    hidden=False
    try:
        hidden=bool(a.is_hidden_ed()) or bool(a.b_hidden)
    except Exception:
        pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                if c.is_visible() is False: hidden=True
            except Exception: pass
    except Exception: pass

    if is_real_tree and in_yard:
        try:
            a.set_actor_hidden_in_game(True)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_visibility(False, True)
                except Exception: pass
                try: c.set_hidden_in_game(True, True)
                except Exception: pass
            res["kept_hidden"].append(lb)
        except Exception as ex:
            L("keep "+lb+" "+str(ex))
        continue

    # unhide anything that looks like window / street / building / leaf-card false positive
    if re.search(r"WIN_|Window|Street|Block_|S12_|S13_|S9_|Glass|Curtain|Entrance", lb, re.I) or (hidden and not is_real_tree):
        try:
            a.set_actor_hidden_in_game(False)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_visibility(True, True)
                except Exception: pass
                try: c.set_hidden_in_game(False, True)
                except Exception: pass
            res["unhidden"].append(lb)
        except Exception as ex:
            L("unhide "+lb+" "+str(ex))

L("unhidden=%d kept_hidden=%d"%(len(res["unhidden"]),len(res["kept_hidden"])))

# spawn thin trunks at autumn tree positions
cyl=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder")
cone=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cone")
dry_mat=None
for k,v in S._IDX.items():
    if any(x in k for x in ("MI_Dirt","MI_Bark","MI_Wood","M_Wood","MI_Concrete")):
        try: dry_mat=U.load_asset(v); break
        except Exception: pass

trunk_locs=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"S16G_AutumnTree|S15_LeafCards", lb): continue
    t=a.get_actor_location()
    trunk_locs.append((t.x,t.y,t.z,lb))

for i,(x,y,z,lb) in enumerate(trunk_locs[:20]):
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,max(z,90)), U.Rotator(0,rnd.uniform(0,360),0))
    if not a: continue
    a.set_actor_label("S16K_Trunk_%02d"%i); a.set_folder_path("Yard/Stage16K/Trees")
    a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(0.32,0.32,4.2))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(cyl); c.set_cast_shadow(True)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if dry_mat:
                try: c.set_material(0, dry_mat)
                except Exception: pass
        except Exception: pass
    for j in range(2):
        b=S.EAS.spawn_actor_from_class(U.StaticMeshActor,
            U.Vector(x+rnd.uniform(-70,70), y+rnd.uniform(-70,70), max(z,90)+rnd.uniform(30,140)),
            U.Rotator(rnd.uniform(-25,25), rnd.uniform(0,360), rnd.uniform(-15,15)))
        if not b: continue
        b.set_actor_label("S16K_Bush_T%02d_%d"%(i,j)); b.set_folder_path("Yard/Stage16K/Bushes")
        b.tags=[U.Name(TAG)]
        sc=rnd.uniform(0.55,1.05)
        b.set_actor_scale3d(U.Vector(sc,sc,sc*1.1))
        for c in b.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_static_mesh(cone); c.set_cast_shadow(False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                if dry_mat:
                    try: c.set_material(0, dry_mat)
                    except Exception: pass
            except Exception: pass

# facade/edge bushes — skip lane corridor
spots=[]
for x in range(-2400, 3000, 170):
    for y in (-3650, -3400, -3000, -2600, -2200, -1800, -1500):
        if 150<=x<=950 and -4200<=y<=-2000: continue
        if rnd.random()<0.48:
            spots.append((x+rnd.uniform(-25,25), y+rnd.uniform(-20,20), 88))
for y in range(-3600, -1400, 120):
    spots.append((-2850, y, 92)); spots.append((2950, y, 92))
    if rnd.random()<0.45:
        spots.append((40+rnd.uniform(-30,30), y, 90))
        spots.append((1120+rnd.uniform(-30,30), y, 90))
rnd.shuffle(spots); spots=spots[:65]
for i,(x,y,z) in enumerate(spots):
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,z), U.Rotator(0,rnd.uniform(0,360),0))
    if not a: continue
    a.set_actor_label("S16K_Bush_%03d"%i); a.set_folder_path("Yard/Stage16K/Bushes")
    a.tags=[U.Name(TAG)]
    sc=rnd.uniform(0.7,1.45)
    a.set_actor_scale3d(U.Vector(sc,sc,sc*rnd.uniform(0.7,1.2)))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(cone); c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if dry_mat:
                try: c.set_material(0, dry_mat)
                except Exception: pass
        except Exception: pass
    res["bushes"].append([i,round(x),round(y)])
L("bushes=%d"%len(res["bushes"]))

# re-assert sodium lamps
SOD=U.LinearColor(1.0, 0.55, 0.18, 1)
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if not (-4500<=t.x<=4500 and -5000<=t.y<=800): continue
    if not re.search(r"StreetLight|EntranceLamp|Lantern|Lobby_Light|Lamp_Street", lb, re.I): continue
    # skip desk lamps
    if re.search(r"DeskLamp", lb, re.I): continue
    for c in a.get_components_by_class(U.LightComponent):
        try:
            if re.search(r"Entrance|Lobby", lb, re.I):
                c.set_intensity(300.0)
            else:
                c.set_intensity(340.0)
            c.set_light_color(SOD)
            try: c.set_editor_property("volumetric_scattering_intensity", 1.15)
            except Exception: pass
            try: c.set_editor_property("use_temperature", True); c.set_editor_property("temperature", 2300.0)
            except Exception: pass
            res["lamps"].append(lb)
        except Exception: pass
L("lamps=%d"%len(res["lamps"]))

# fog
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    try: comps=list(a.get_components_by_class(U.ExponentialHeightFogComponent) or [])
    except Exception: comps=[]
    for c in comps:
        try:
            c.set_editor_property("fog_density", 0.042)
            c.set_editor_property("fog_height_falloff", 0.16)
            c.set_editor_property("fog_inscattering_color", U.LinearColor(0.62, 0.34, 0.10, 1))
            try: c.set_editor_property("volumetric_fog", True)
            except Exception: pass
            res["fog"]=True
        except Exception: pass

# ensure glow cards still visible (S16K_WinGlow*)
glow=0
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not lb.startswith("S16K_WinGlow"): continue
    try:
        a.set_actor_hidden_in_game(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(True, True); c.set_hidden_in_game(False, True)
            except Exception: pass
        glow+=1
    except Exception: pass
L("glow_visible=%d"%glow)


# restore desk lamps (style2 accidentally retinted them)
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"DeskLamp", lb, re.I): continue
    for c in a.get_components_by_class(U.LightComponent):
        try:
            c.set_intensity(600.0)
            c.set_light_color(U.LinearColor(1.0, 0.85, 0.62, 1))
        except Exception: pass
    L("restored_desklamp "+lb)

S.save()
open(os.path.join(OUT,"s16k_style_fix.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE unhidden=%d kept=%d bushes=%d"% (len(res["unhidden"]),len(res["kept_hidden"]),len(res["bushes"])))
print("OK")
