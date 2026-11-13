import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
for _m in ("M_DvorLeafDecal","M_DvorLeafCard","MI_LeafDecal_Poplar","MI_LeafBlend_Moist","MI_LeafCard_Maple"): U.log("DVOR_PROBE mat %s %s"%(_m, U.EditorAssetLibrary.load_asset("/Game/Dvor2007/ThirdParty/Megascans/Autumn/"+_m)))
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
res={"acts":[]}
pat=re.compile(r"Leaf|Leaves|Lawn|Grass|Puddle|Bench|Curb|Kerb|Entr|Podezd|Canopy|Step|Stair|Porch|Road|Asphalt|Ground|Sidewalk|Drive|Pad|Decal|Tree|Bush|Poplar|Birch|Sandbox|Playground|Fence|Car_|DrivableCar|Matiz|Shop", re.I)
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if not pat.search(l): continue
    o,e=a.get_actor_bounds(False)
    m=""
    try:
        c=a.get_component_by_class(U.StaticMeshComponent)
        if c and c.static_mesh: m=c.static_mesh.get_name()+"|"+(c.get_material(0).get_name() if c.get_material(0) else "")
        d=a.get_component_by_class(U.DecalComponent)
        if d: m="DECAL|"+(d.get_decal_material().get_name() if d.get_decal_material() else "")+"|"+str(d.decal_size)
    except Exception as ex: m="err"
    res["acts"].append([l,a.get_class().get_name(),[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],m,str(a.get_level().get_outer().get_name()) if a.get_level() else "",str(a.get_folder_path())])
json.dump(res,open(os.path.join(OUT,"probe.json"),"w"),indent=0)
U.log("DVOR_PROBE n=%d"%len(res["acts"]))