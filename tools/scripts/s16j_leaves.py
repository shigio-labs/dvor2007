# -*- coding: utf-8 -*-
"""Cheap autumn leaves: ensure Rain/Leaves visible; add few tumbling leaf meshes with no collision.
Full Niagara gust deferred if no system asset — tag for runtime."""
import unreal as U, os, sys, json, re, random, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16J"
rnd=random.Random(2007)
res={"log":[],"leaves":[],"niagara":None}
def L(s): res["log"].append(s); U.log("DVOR_S16J "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld","/Game/Dvor2007","/Engine/BasicShapes")

# unhide Leaves_ISM
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("Leaves_ISM") or lb.startswith("S16_Leaf") or lb=="Rain_Runtime":
        try:
            a.set_actor_hidden_in_game(False)
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(True); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["leaves"].append(["ensure_visible", lb])

# find leaf mesh
leaf=None
for k,v in S._IDX.items():
    if re.search(r"Leaf|Leaves", k, re.I) and k.startswith("SM_"):
        try: leaf=U.load_asset(v); L("leaf_mesh="+k); break
        except Exception: pass
plane=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
mesh=leaf or plane

# clear prior S16J falling leaves
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    if (a.get_actor_label() or "").startswith("S16J_FallLeaf_"):
        S.EAS.destroy_actor(a)

# sparse static falling-leaf poses (animated gust needs runtime BP/Niagara — place 20 sparse leaves aloft)
for i in range(20):
    x=rnd.uniform(-2000,2500); y=rnd.uniform(-3600,-1600); z=rnd.uniform(180,520)
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x,y,z), U.Rotator(rnd.uniform(0,80), rnd.uniform(0,360), rnd.uniform(0,40)))
    if not a: continue
    a.set_actor_label("S16J_FallLeaf_%02d"%i); a.set_folder_path("Yard/Stage16J/Leaves")
    a.tags=[U.Name(TAG), U.Name("DVOR_FALL_LEAF")]
    a.set_actor_scale3d(U.Vector(0.15,0.15,0.02) if mesh is plane else U.Vector(1,1,1))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(mesh); c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["leaves"].append([i, round(x), round(y), round(z)])

# try locate Niagara system
niag=None
for path in ["/Game/Dvor2007/FX/NS_Leaves","/Game/Dvor2007/VFX/NS_FallingLeaves","/Game/PostSovietWorld/FX/NS_Leaves"]:
    if U.EditorAssetLibrary.does_asset_exist(path):
        niag=path; break
res["niagara"]=niag
L("leaves=%d niagara=%s"%(len(res["leaves"]), niag))
S.save()
open(os.path.join(OUT,"s16j_leaves.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
