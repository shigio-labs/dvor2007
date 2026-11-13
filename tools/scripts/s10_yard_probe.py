import unreal as U, json, os, sys, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
S.index("/Game/PostSovietWorld/Meshes")
pat=re.compile(r"Trash|Dump|Urn|Bin|Pipe|Gas|Interc|Hatch|Manhole|Curb|Bike|Bicy|Door_Entr|Entrance|Bench|Canopy|Kozyr|Sign|Barrel|Box|Lawn|Ped_|Route|Sledge|Fence",re.I)
out=[]
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if a.get_level().get_outer().get_name()!="L_Courtyard" or not pat.search(l): continue
    o,e=a.get_actor_bounds(False)
    if not(-4000<o.x<4200 and -4600<o.y<0): continue
    c=a.get_component_by_class(U.StaticMeshComponent); m=c.static_mesh.get_name() if c and c.static_mesh else a.get_class().get_name()
    out.append([l,m,round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z),round(o.z+e.z),bool(a.get_editor_property("hidden"))])
names=sorted(k for k in S._IDX if re.search(r"Pipe|Box|Electr|Gas|Trash|Dump|Bin|Hatch|Sign|Barrel|Leaf|Curb|Border|Bollard|Cabinet|Shield|Counter|Meter|Garbage|Bag|Tire|Wheel|Crate|Pallet|Bucket|Board|Plank|Brick|Stone|Debris|Bottle|Can",k,re.I))
json.dump({"yard":out,"meshes":names},open(os.path.join(OUT,"yard.json"),"w"),indent=0,ensure_ascii=False)
U.log("DVOR_YARD %d %d"%(len(out),len(names))); U.SystemLibrary.quit_editor()
