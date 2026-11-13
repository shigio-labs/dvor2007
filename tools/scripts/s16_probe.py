import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"island":[],"pg_like":[],"mesh_idx":{},"tags_knock":0,"leaves_s15":0,"cars":[]}
for a in S.EAS.get_all_level_actors():
    if a.get_level().get_outer().get_name()!="L_Courtyard": continue
    l=a.get_actor_label(); o,e=a.get_actor_bounds(False)
    tags=[str(t) for t in a.tags]
    if "Knockable" in tags: res["tags_knock"]+=1
    if any(t.startswith("DVOR_STAGE15_LEAVES") or t=="DVOR_STAGE15_LEAVES" for t in tags) or l.startswith("S15_Leaf"): res["leaves_s15"]+=1
    if l.startswith(("S15_Car_","Car_","S14_DrivableCar","S15_Matiz","Matiz")) and "_part" not in l and "_Wheel" not in l and "_wheels" not in l:
        res["cars"].append([l,round(o.x),round(o.y),round(e.x),round(e.y)])
    # island AABB
    if -3000<o.x<3400 and -3450<o.y<-1250:
        c=a.get_component_by_class(U.StaticMeshComponent)
        m=c.static_mesh.get_name() if c and c.static_mesh else a.get_class().get_name()
        res["island"].append([l,a.get_class().get_name(),[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],m,str(a.get_folder_path()),tags[:6]])
    if re.search(r"Play|Swing|Slide|Sand|Carousel|Rocket|Climb|Monkey|Horiz|Hockey|Football|Cage|Garage|Tire|Tyre|Domino|Laundry|Seesaw|Teeter|Turtle|Vault|Bar_|Bars|PipeF|Container|Dumpster|Bin_|Bucket|Cone|Pallet|Barrel|Mushroom|Canopy_PG|PG_", l, re.I):
        c=a.get_component_by_class(U.StaticMeshComponent)
        m=c.static_mesh.get_name() if c and c.static_mesh else ""
        res["pg_like"].append([l,[round(o.x),round(o.y),round(o.z)],m,tags[:4]])
# index useful meshes
S.index("/Game/PostSovietWorld/Meshes","/Game/SovietMisc/Meshes","/Game/Dvor2007/Meshes","/Game/Dvor2007/ThirdParty")
for k in sorted(S._IDX):
    if re.search(r"Play|Swing|Slide|Sand|Rocket|Teeter|Turtle|Tire|Fence|Bench|Trash|Dump|Barrel|Pallet|Container|Bottle|Grass|Tree|Bush|Pipe|Gaz_Ball|Vertical_Stair|Kiosk|Box|Bucket|Cone|Chair|Table|Pole|Laundry|Cardboard|Crate|Manhole|Canistre|Flowerbed", k, re.I):
        res["mesh_idx"][k]=S._IDX[k]
json.dump(res,open(os.path.join(OUT,"probe_s16.json"),"w"),indent=0,ensure_ascii=False)
U.log("DVOR_S16_PROBE island=%d pg=%d meshes=%d knock=%d leaves=%d cars=%d"%(len(res["island"]),len(res["pg_like"]),len(res["mesh_idx"]),res["tags_knock"],res["leaves_s15"],len(res["cars"])))
U.SystemLibrary.quit_editor()
