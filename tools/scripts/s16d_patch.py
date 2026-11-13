# -*- coding: utf-8 -*-
"""Place bars/monkey/garages missed by corridor skip; verify no white BasicShapes."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint","/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty")
res={"log":[],"spawned":[],"white":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16D2 "+s)
MI_PG=U.load_asset("/Game/PostSovietWorld/Material/Furniture/MI_PlaygroundStuff")
def spawn_m(name, mesh, loc, yaw=0.0, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=None):
    if isinstance(scale,(int,float)): scale=(scale,scale,scale)
    if mesh not in S._IDX:
        L("MISS "+mesh); return None
    m=U.load_asset(S._IDX[mesh])
    a=S.EAS.spawn_actor_from_object(m, U.Vector(*loc), U.Rotator(yaw=yaw))
    if a is None: L("FAIL "+name); return None
    a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    if mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                for i in range(max(1,c.get_num_materials())): c.set_material(i, mat)
            except Exception:
                c.set_material(0, mat)
    for c in a.get_components_by_class(U.StaticMeshComponent):
        c.set_collision_profile_name("BlockAll" if col else "NoCollision")
    res["spawned"].append([name, mesh, list(loc)])
    return a
# north of EW band (y > -2150): bars near slide
if "SM_Playground_Basket" in S._IDX:
    spawn_m("S16_PG_Bars","SM_Playground_Basket",(2400,-2000,0), yaw=90, scale=1.0, mat=MI_PG)
if "SM_Vertical_Stair" in S._IDX:
    spawn_m("S16_PG_Monkey","SM_Vertical_Stair",(2550,-2050,0), yaw=90, scale=(1.15,1.0,1.1))
# garages west of east lane (x < 3380)
if "SM_Container_02" in S._IDX:
    for i in range(3):
        spawn_m("S16_Garage_%d"%i, "SM_Container_02", (3250,-3300+i*300,0), yaw=90, scale=1.0, folder="Yard/Stage16/Garages")
# audit whites
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.get_editor_property("static_mesh")
        if sm is None: continue
        path=str(sm.get_path_name())
        if "/Engine/BasicShapes/" not in path: continue
        lb=a.get_actor_label() or ""
        mat0=c.get_material(0)
        if lb.startswith("S16_Wire_") and mat0 is not None: continue
        res["white"].append([lb, path])
        S.EAS.destroy_actor(a)
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"patch.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2))
L("DONE spawned=%d white_left_destroyed=%d"%(len(res["spawned"]),len(res["white"])))
