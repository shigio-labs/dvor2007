# -*- coding: utf-8 -*-
"""Fix oversized Karusel/Cupola; use playground-scale meshes."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16C"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Blueprint","/Game/PostSovietWorld/Material","/Game/Dvor2007/ThirdParty")
res={"log":[],"removed":[],"spawned":[],"bounds":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16D3 "+s)
# remove bad oversized
kill_labels=("S16_PG_Carousel","S16_PG_CarouselPodium","S16_GraffitiBooth")
for a in list(S.EAS.get_all_level_actors()):
    lb=a.get_actor_label() or ""
    if lb in kill_labels or (U.Name(TAG) in a.tags and ("Carousel" in lb or lb=="S16_GraffitiBooth")):
        res["removed"].append(lb); S.EAS.destroy_actor(a)
MI_KAR=U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_02") or U.load_asset("/Game/PostSovietWorld/Material/Karuseli/MI_Karusel_03")
MI_CUP=U.load_asset("/Game/PostSovietWorld/Material/Park/MI_Cupola_Blue") or U.load_asset("/Game/PostSovietWorld/Material/Park/MI_Cupola_Green")
def spawn(name, mesh, loc, yaw=0, scale=1.0, col=True, folder="Yard/Stage16/Playground", mat=None, knock=False):
    if isinstance(scale,(int,float)): scale=(scale,scale,scale)
    if mesh not in S._IDX:
        L("MISS "+mesh); return None
    m=U.load_asset(S._IDX[mesh])
    a=S.EAS.spawn_actor_from_object(m, U.Vector(*loc), U.Rotator(yaw=yaw))
    if not a: L("FAIL "+name); return None
    a.set_actor_scale3d(U.Vector(*scale)); a.set_actor_label(name); a.set_folder_path(folder)
    tags=[U.Name(TAG), U.Name("DVOR_GEN")]
    if knock: tags.append(U.Name("Knockable"))
    a.tags=tags
    if mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                for i in range(max(1,c.get_num_materials())): c.set_material(i, mat)
            except Exception: c.set_material(0, mat)
    for c in a.get_components_by_class(U.StaticMeshComponent):
        c.set_collision_profile_name("BlockAll" if col else "NoCollision")
    o,e=a.get_actor_bounds(False)
    res["bounds"][name]=[round(e.x*2),round(e.y*2),round(e.z*2)]
    res["spawned"].append([name,mesh,list(loc),scale])
    L("%s bounds XYZsize=%s"%(name,res["bounds"][name]))
    return a
# small playground carousel
kar="SM_Karusel_02" if "SM_Karusel_02" in S._IDX else ("SM_Karusel_03_01" if "SM_Karusel_03_01" in S._IDX else None)
if kar:
    spawn("S16_PG_Carousel", kar, (1700,-2650,0), yaw=20, scale=1.0, mat=MI_KAR)
# booth: prefer small cupola K or container
if "SM_Cupola_K" in S._IDX:
    spawn("S16_GraffitiBooth","SM_Cupola_K",(-2550,-3000,0), yaw=15, scale=1.0, folder="Yard/Stage16/Booth", mat=MI_CUP)
elif "SM_Container_01" in S._IDX:
    spawn("S16_GraffitiBooth","SM_Container_01",(-2550,-3000,0), yaw=15, scale=0.55, folder="Yard/Stage16/Booth")
# log rocket/turtle bounds for sanity
for lb in ("S16_PG_Rocket","S16_PG_Turtle","S16_PG_RainbowArch","S16_PG_Slide","S16_PG_Buratino"):
    for a in S.EAS.get_all_level_actors():
        if a.get_actor_label()==lb:
            o,e=a.get_actor_bounds(False)
            res["bounds"][lb]=[round(o.x),round(o.y),round(e.x*2),round(e.y*2),round(e.z*2)]
            L("%s center=(%d,%d) size=%s"%(lb,round(o.x),round(o.y),res["bounds"][lb][2:]))
# destroy any remaining white BasicShapes (non-wire)
white=0
for a in list(S.EAS.get_all_level_actors()):
    if U.Name(TAG) not in a.tags: continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        sm=c.get_editor_property("static_mesh")
        if not sm: continue
        path=str(sm.get_path_name())
        if "/Engine/BasicShapes/" not in path: continue
        lb=a.get_actor_label() or ""
        if lb.startswith("S16_Wire_") and c.get_material(0): continue
        S.EAS.destroy_actor(a); white+=1; break
res["white_destroyed"]=white
S.save()
try: U.EditorLevelLibrary.save_current_level()
except Exception: pass
open(os.path.join(OUT,"fix3.json"),"w",encoding="utf-8").write(json.dumps(res,indent=2))
L("DONE removed=%d spawned=%d white=%d"%(len(res["removed"]),len(res["spawned"]),white))
