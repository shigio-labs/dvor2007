# -*- coding: utf-8 -*-
"""s16h t78u: hero room lived-in props; curtain clip fix (hide/move only); beer bottle mesh swap keep B.
No bulk delete. List+review first."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16H"
rnd=random.Random(78)
res={"log":[],"reviewed_clip":[],"clip_fix":[],"props":[],"posters":[],"beer":[],"imported":[],"shelves":[],"ceil":[],"story_layout":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16H "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007",
        "/Game/SovietKitchen","/Engine/BasicShapes")

# --- import Meshy room_props / posters if present ---
def import_folder(folder, dest):
    out=[]
    if not os.path.isdir(folder):
        L("no "+folder); return out
    for root,_,files in os.walk(folder):
        for f in files:
            ext=f.lower().rsplit(".",1)[-1]
            if ext not in ("fbx","obj","png","jpg","tga","jpeg"): continue
            src=os.path.join(root,f); base=os.path.splitext(f)[0]
            try:
                task=U.AssetImportTask(); task.filename=src; task.destination_path=dest
                task.replace_existing=True; task.automated=True; task.save=True
                if ext in ("png","jpg","tga","jpeg"):
                    task.destination_name=base
                else:
                    task.destination_name="SM_"+base
                    opts=U.FbxImportUI(); opts.import_mesh=True; opts.import_as_skeletal=False
                    opts.static_mesh_import_data.combine_meshes=True
                    opts.static_mesh_import_data.auto_generate_collision=True
                    opts.static_mesh_import_data.import_uniform_scale=1.0
                    task.options=opts
                U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                out.append(task.destination_name)
            except Exception as ex:
                L("imp_fail %s %s"%(f,ex))
    return out

imp_p=import_folder(r"D:\asset\meshy\room_props","/Game/Dvor2007/ThirdParty/Meshy/Room")
imp_d=import_folder(r"D:\asset\decals\posters","/Game/Dvor2007/Decals/Posters")
res["imported"]=imp_p+imp_d
S.index("/Game/Dvor2007/ThirdParty/Meshy","/Game/Dvor2007/Decals","/Game/PostSovietWorld")

# --- curtain clip: list actors near S10_Curtain_Room / F8 curtains ---
curtain=None; cloc=U.Vector(540,-4533,850)
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb=="S10_Curtain_Room":
        curtain=a; cloc=a.get_actor_location(); break
L("curtain_at=%s"%([round(cloc.x),round(cloc.y),round(cloc.z)]))

# room window strip AABB
WX0,WX1=480,620; WY0,WY1=-4580,-4480; WZ0,WZ1=780,980
clip_cands=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S10_Curtain_Room","S10_Curtain_Kitchen"): continue
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    # intersects curtain volume
    if not (o.x-e.x<=WX1 and o.x+e.x>=WX0 and o.y-e.y<=WY1 and o.y+e.y>=WY0 and o.z-e.z<=WZ1 and o.z+e.z>=WZ0):
        continue
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    entry=[lb, round(t.x), round(t.y), round(t.z), round(e.x), round(e.y), round(e.z), meshes[:4]]
    clip_cands.append((a,entry,lb,t,meshes))
    res["reviewed_clip"].append(entry)
L("clip_cands=%d"%len(clip_cands))

# Heuristic: hide/move ONLY likely clippers — outside wall/window mesh sitting INSIDE room past curtain,
# duplicate curtain panels, or large panes with Outside/WindowGlass behind curtain plane (y > -4533 toward room)
# Curtain at y~-4533; room interior is y more negative (desk ~-4880). Outside is y > -4533 (toward courtyard ~-4500+).
# "Shows through behind curtains" from inside room looking out => something between camera and outside OR
# a mesh in front of curtain from inside. Typically an outside facade piece with wrong depth, or F8 duplicate.
functional_keep=re.compile(r"S10_Curtain|Rain_|KWin_Blocker|COL_|PlayerStart|PostProcess|Sky|Light|Switch|DeskLamp|S9_", re.I)
clip_pat=re.compile(r"Curtain|Window|WinGlass|Glass|Outside|WallWindow|WallPlain|Frame|Cornis|Cornice|F8_RoomCurtain|Plane_", re.I)

fixed=0
for a,entry,lb,t,meshes in clip_cands:
    if functional_keep.search(lb) and "Curtain" not in lb: continue
    joined=lb+" "+" ".join(meshes)
    # duplicate static curtain panels still visible (F8_RoomCurtain_*) — hide visuals but keep if referenced?
    # S10 curtain uses them as panels — DO NOT hide F8_RoomCurtain_L/R
    if lb in ("F8_RoomCurtain_L","F8_RoomCurtain_R"): continue
    # extra curtain copies
    if re.search(r"Curtain", lb, re.I) and lb not in ("S10_Curtain_Room","S10_Curtain_Kitchen"):
        a.set_actor_hidden_in_game(True)
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(False); c.set_hidden_in_game(True)
            except Exception: pass
        res["clip_fix"].append(["hide_dup_curtain", lb, entry[1], entry[2], entry[3]])
        fixed+=1; continue
    # outside/window mesh whose center is on the room side of curtain (y < -4535) OR deeply overlapping
    if clip_pat.search(joined):
        # if labeled Outside / WallWindow and overlaps curtain volume deeply, nudge outward (toward yard +Y)
        if re.search(r"Outside|WallWindow|WinGlass|WindowWide|WindowNarrow|WallPlain", joined, re.I):
            nt=U.Vector(t.x, t.y+25.0, t.z)  # push slightly outside
            a.set_actor_location(nt, False, False)
            res["clip_fix"].append(["nudge_out", lb, round(t.x), round(t.y), round(t.y+25)])
            fixed+=1; continue
        # orphan Plane / Frame sitting in curtain volume
        if re.search(r"^Plane_|Frame|GlassPane|WinPane", lb, re.I) or any(re.search(r"Plane_|Glass", m) for m in meshes):
            if abs(t.y+4533)<80 and 500<=t.x<=600:
                a.set_actor_hidden_in_game(True)
                try: a.set_is_temporarily_hidden_in_editor(True)
                except Exception: pass
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    try: c.set_visibility(False)
                    except Exception: pass
                res["clip_fix"].append(["hide_orphan_pane", lb, entry[1], entry[2], entry[3]])
                fixed+=1
L("clip_fixed=%d"%fixed)

# --- beer bottle: find crooked world bottle; swap mesh; never break Hands B (code socket) ---
beer_new=None
for k,v in S._IDX.items():
    if re.search(r"beer|пив| Baltika|zhigul|bottle_beer|BeerBottle", k, re.I) and k.startswith("SM_"):
        try: beer_new=U.load_asset(v); L("beer_mesh="+k); break
        except Exception: pass
if beer_new is None:
    for k,v in S._IDX.items():
        if re.search(r"BottleOfVodka|Bottle_01|SM_Bottle", k, re.I) and k.startswith("SM_"):
            try: beer_new=U.load_asset(v); L("beer_fallback="+k); break
            except Exception: pass

beer_actors=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    # hero room approx
    if not (400<=t.x<=900 and -5200<=t.y<=-4400 and 700<=t.z<=1000): continue
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    if re.search(r"Beer|Bottle|пив", lb+" "+" ".join(meshes), re.I):
        beer_actors.append((a,lb,t,meshes))
        res["beer"].append(["found", lb, round(t.x), round(t.y), round(t.z), meshes[:3]])

for a,lb,t,meshes in beer_actors:
    # straighten crooked: zero roll/pitch if heavily tilted; swap mesh if new
    r=a.get_actor_rotation()
    if abs(r.roll)>15 or abs(r.pitch)>15:
        a.set_actor_rotation(U.Rotator(0, r.yaw, 0), False)
        res["beer"].append(["straighten", lb, round(r.pitch), round(r.roll)])
    if beer_new:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                old=c.static_mesh.get_name() if c.static_mesh else "NONE"
                c.set_static_mesh(beer_new)
                res["beer"].append(["swap", lb, old, beer_new.get_name()])
            except Exception as ex:
                L("beer_swap_fail "+str(ex))
L("beer_actors=%d (Hands B is code socket — mesh swap is world prop only)"%len(beer_actors))

# --- lived-in props: books, discs, desk mess, posters ---
# clear prior S16H room props only
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_Room_") or lb.startswith("S16H_Poster_"):
        S.EAS.destroy_actor(a)

def load_sm(*names):
    for n in names:
        if n in S._IDX:
            try: return U.load_asset(S._IDX[n])
            except Exception: pass
    for k,v in S._IDX.items():
        for n in names:
            if n.lower() in k.lower() and k.startswith("SM_"):
                try: return U.load_asset(v)
                except Exception: pass
    return None

book=load_sm("SM_Book01","Book01","SM_Book")
# discs: use thin cubes/planes if no CD mesh
cd=load_sm("SM_CD","SM_DVD","SM_Disc","SM_Cassette")
cube=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
plane=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
poster_mat=None
for n in ["MI_Poster","MI_Paper","MI_Sign_Groc_Beer","MI_WallInside01"]:
    if n in S._IDX:
        try: poster_mat=U.load_asset(S._IDX[n]); break
        except Exception: pass
# any poster textures imported
for k,v in S._IDX.items():
    if "poster" in k.lower() and (k.startswith("MI_") or k.startswith("T_")):
        try:
            poster_mat=U.load_asset(v); break
        except Exception: pass

def spawn_sm(name, mesh, loc, rot=(0,0,0), scale=(1,1,1), folder="Flat/Stage16H/Room"):
    if not mesh: return None
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(rot[0],rot[1],rot[2]))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(scale[0],scale[1],scale[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(mesh)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            c.set_cast_shadow(True)
        except Exception: pass
    return a

# shelves / desk approx from prior coords: desk near switch 725,-4528; room shelf along walls
# books on shelf
shelf_spots=[
    (620,-4860,820),(635,-4860,820),(650,-4860,820),(665,-4860,820),
    (620,-4860,860),(640,-4860,860),(660,-4860,860),
]
for i,sp in enumerate(shelf_spots):
    m=book or cube
    sc=(0.15,0.2,0.25) if m is cube else (1,1,1)
    yaw=90+rnd.uniform(-8,8)
    a=spawn_sm("S16H_Room_Book_%02d"%i, m, sp, (0,yaw,0), sc)
    if a: res["props"].append(["book",i]); res["shelves"].append(sp)

# game discs/boxes on shelf + desk
desk_spots=[
    (700,-4555,760),(715,-4550,760),(730,-4560,761),(745,-4548,760),
    (710,-4570,760),(690,-4565,762),
]
for i,sp in enumerate(desk_spots):
    m=cd or cube
    sc=(0.12,0.12,0.02) if m is cube else (1,1,1)
    a=spawn_sm("S16H_Room_Disc_%02d"%i, m, sp, (0,rnd.uniform(0,180),rnd.uniform(-5,5)), sc)
    if a: res["props"].append(["disc",i])

# small desk mess: extra cubes as papers/cables
for i,sp in enumerate([(720,-4558,759),(735,-4552,759),(708,-4568,759)]):
    a=spawn_sm("S16H_Room_Mess_%02d"%i, cube, sp, (0,rnd.uniform(0,90),0), (0.08,0.12,0.005))
    if a: res["props"].append(["mess",i])

# posters on walls (room walls ~ y=-4880 south, x=600 area)
poster_spots=[
    (580,-4875,880,0), (640,-4875,900,0), (700,-4875,860,0),
    (780,-4700,900,-90), (500,-4700,920,90),
]
for i,(x,y,z,yaw) in enumerate(poster_spots):
    a=spawn_sm("S16H_Poster_%02d"%i, plane, (x,y,z), (0,yaw,0), (0.7,0.01,1.0), "Flat/Stage16H/Posters")
    if a and poster_mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_material(0, poster_mat); c.set_cast_shadow(False)
            except Exception: pass
        res["posters"].append(i)


# --- t79/t80 desk: CRT + beige KB/mouse, speakers, power strip, CDs, empty beer bottles, fairy lights ---
# NO tangerines. Chair clearance for tied-start + leg weapon. Vault space noted in log.
desk_origin=(720.0,-4555.0,758.0)
res["story_layout"]={
  "chair_clear_radius_cm": 120,
  "chair_approx": [700,-4620,750],
  "vault_stair_railing_target": [520,-4600,200],
  "vault_landing_below": [520,-4580,50],
  "note": "keep free space around chair; clear vault over stair railing onto guard below"
}

# hide/move clutter too close to chair spot (<120cm) — only our prior S16H props or labeled clutter
chair_xy=(700.0,-4620.0)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (400<=t.x<=900 and -5200<=t.y<=-4400 and 700<=t.z<=950): continue
    d=((t.x-chair_xy[0])**2+(t.y-chair_xy[1])**2)**0.5
    if d<120 and (lb.startswith("S16H_Room_") or re.search(r"Clutter|Trash|Box_Small|S11_Bottle", lb)):
        a.set_actor_location(U.Vector(t.x+150, t.y-80, t.z), False, False)
        res["props"].append(["clear_chair", lb, round(d)])

# Meshy wooden chair + separate leg when available
chair_mesh=load_sm("SM_wooden_chair","SM_WoodChair","SM_Chair_Wood","wooden_chair","chair_wood")
leg_mesh=load_sm("SM_chair_leg","SM_WoodenChair_Leg","chair_leg","leg_wood")
old_chairs=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if not (450<=t.x<=850 and -4800<=t.y<=-4500 and 700<=t.z<=900): continue
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    if re.search(r"Chair|Stool", lb+" "+" ".join(meshes), re.I):
        old_chairs.append((a,lb,t,meshes))
        res["reviewed_clip"].append(["chair",lb,round(t.x),round(t.y),meshes[:2]])
if chair_mesh and old_chairs:
    a,lb,t,meshes=old_chairs[0]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            old=c.static_mesh.get_name() if c.static_mesh else "NONE"
            c.set_static_mesh(chair_mesh)
            res["props"].append(["chair_swap",lb,old,chair_mesh.get_name()])
        except Exception as ex: L("chair_fail "+str(ex))
    if leg_mesh:
        la=spawn_sm("S16H_Room_ChairLeg_00", leg_mesh, (t.x+45,t.y-30,t.z+10), (0,20,0), (1,1,1))
        if la: res["props"].append(["chair_leg_placed"])
elif chair_mesh:
    a=spawn_sm("S16H_Room_Chair_00", chair_mesh, (700,-4620,750), (0,180,0), (1,1,1))
    if a: res["props"].append(["chair_spawned"])
    if leg_mesh:
        spawn_sm("S16H_Room_ChairLeg_00", leg_mesh, (745,-4650,760), (0,15,0), (1,1,1))

# CRT / monitor — keep Matrix screen: find existing monitor/screen panel
matrix_screen=None; monitor_actor=None
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    if not (500<=t.x<=850 and -4700<=t.y<=-4480 and 720<=t.z<=950): continue
    if re.search(r"Monitor|CRT|Screen|Matrix|PC_Screen|DeskPC|Computer", lb, re.I):
        monitor_actor=a; res["props"].append(["monitor_found",lb,round(t.x),round(t.y),round(t.z)])
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            mn=c.static_mesh.get_name() if c.static_mesh else ""
            matn=c.get_material(0).get_name() if c.get_material(0) else ""
            if re.search(r"Matrix|Screen|Monitor|CRT", lb+" "+mn+" "+matn, re.I):
                matrix_screen=a
        except Exception: pass
# spawn CRT shell if none; align screen plane
crt_mesh=load_sm("SM_CRT","SM_Monitor_CRT","SM_Monitor","CRT_Monitor","monitor_crt")
if crt_mesh:
    # place at desk; if old monitor exists, swap mesh keeping transform of screen child if any
    if monitor_actor:
        for c in monitor_actor.get_components_by_class(U.StaticMeshComponent):
            try:
                # only swap chassis-like component (first)
                c.set_static_mesh(crt_mesh)
                res["props"].append(["crt_swap", monitor_actor.get_actor_label()])
                break
            except Exception: pass
    else:
        spawn_sm("S16H_Desk_CRT", crt_mesh, (desk_origin[0], desk_origin[1]-15, desk_origin[2]+25), (0,180,0), (1,1,1))
# ensure a visible screen panel in front of CRT for Matrix (emissive plane)
screen_mat=None
for n in ["MI_MatrixScreen","MI_PC_Screen","MI_MonitorScreen","MI_Emissive_Warm","MI_WallInside01"]:
    if n in S._IDX:
        try: screen_mat=U.load_asset(S._IDX[n]); break
        except Exception: pass
sa=spawn_sm("S16H_Desk_ScreenPanel", plane, (desk_origin[0], desk_origin[1]-12, desk_origin[2]+28), (0,180,0), (0.45,0.01,0.35))
if sa and screen_mat:
    for c in sa.get_components_by_class(U.StaticMeshComponent):
        try: c.set_material(0, screen_mat); c.set_cast_shadow(False)
        except Exception: pass
    res["props"].append(["screen_panel_aligned"])

# beige keyboard + mouse
kb=load_sm("SM_Keyboard","SM_Keyboard_Beige","keyboard")
mouse=load_sm("SM_Mouse","SM_Mouse_Beige","mouse")
spawn_sm("S16H_Desk_Keyboard", kb or cube, (desk_origin[0]-10, desk_origin[1]+5, desk_origin[2]+1), (0,5,0), (0.4,0.15,0.03) if kb is None else (1,1,1))
spawn_sm("S16H_Desk_Mouse", mouse or cube, (desk_origin[0]+35, desk_origin[1]+8, desk_origin[2]+1), (0,20,0), (0.08,0.12,0.03) if mouse is None else (1,1,1))
# speakers L/R
spk=load_sm("SM_Speaker","SM_PC_Speaker","speaker")
spawn_sm("S16H_Desk_Speaker_L", spk or cube, (desk_origin[0]-55, desk_origin[1]-10, desk_origin[2]+5), (0,180,0), (0.12,0.12,0.2) if spk is None else (1,1,1))
spawn_sm("S16H_Desk_Speaker_R", spk or cube, (desk_origin[0]+55, desk_origin[1]-10, desk_origin[2]+5), (0,180,0), (0.12,0.12,0.2) if spk is None else (1,1,1))
# power strip + cable proxies
ps=load_sm("SM_PowerStrip","SM_Extension","power_strip")
spawn_sm("S16H_Desk_PowerStrip", ps or cube, (desk_origin[0]+40, desk_origin[1]+25, desk_origin[2]-2), (0,90,0), (0.25,0.06,0.03) if ps is None else (1,1,1))
for i in range(3):
    spawn_sm("S16H_Desk_Cable_%d"%i, cube, (desk_origin[0]+30+i*8, desk_origin[1]+20, desk_origin[2]-1), (0,rnd.uniform(0,90),0), (0.15,0.01,0.01))
# empty beer bottles on desk (NOT tangerines) — prefer Meshy beer
for i,ox in enumerate([-40,-25,50]):
    m=beer_new or load_sm("SM_BottleOfVodka01","SM_Bottle_01","SM_Bottle") or cube
    sc=(0.08,0.08,0.22) if m is cube else (1,1,1)
    spawn_sm("S16H_Desk_EmptyBeer_%d"%i, m, (desk_origin[0]+ox, desk_origin[1]+18, desk_origin[2]+1), (0,rnd.uniform(0,360),rnd.uniform(-5,5)), sc)
    res["props"].append(["empty_beer",i])
# soda bottle
soda=load_sm("SM_Soda","SM_Bottle_Soda","SM_Cola") or beer_new or cube
spawn_sm("S16H_Desk_Soda", soda, (desk_origin[0]+20, desk_origin[1]+22, desk_origin[2]+1), (0,40,0), (0.08,0.08,0.25) if soda is cube else (1,1,1))

# warm multicolour fairy lights: string of dim point lights + small emissive spheres
fairy_cols=[(1.0,0.55,0.35),(1.0,0.75,0.4),(0.9,0.4,0.5),(0.7,0.85,1.0),(0.95,0.9,0.5),(0.6,1.0,0.7)]
for i in range(10):
    fx=desk_origin[0]-50+i*12
    fy=desk_origin[1]-20
    fz=desk_origin[2]+55+((i%3)*4)
    col=fairy_cols[i%len(fairy_cols)]
    pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(fx,fy,fz), U.Rotator())
    if pl:
        pl.set_actor_label("S16H_Desk_Fairy_%02d"%i)
        pl.set_folder_path("Flat/Stage16H/Fairy")
        pl.tags=[U.Name(TAG)]
        for c in pl.get_components_by_class(U.LightComponent):
            try:
                c.set_intensity(40+i%3*10)
                c.set_light_color(U.LinearColor(col[0],col[1],col[2],1))
                c.set_editor_property("attenuation_radius", 80.0)
                c.set_cast_shadows(False)
            except Exception: pass
    eb=spawn_sm("S16H_Desk_FairyBulb_%02d"%i, cube, (fx,fy,fz), (0,0,0), (0.03,0.03,0.03))
    # fairy bulb placeholder (emissive mat optional)
    if eb:
        res["props"].append(["fairy_bulb"])
res["props"].append(["fairy_lights",10])

# --- ceiling: whitewash/cracks or polystyrene tiles + cornice + Soviet lamp ---
ceil_mat=None; wall_mat=None
# import textures from D:\asset\textures\room\ if present
tex_dir=r"D:\\asset\\textures\\room"
if os.path.isdir(tex_dir):
    for f in os.listdir(tex_dir):
        if f.lower().endswith((".png",".jpg",".tga",".jpeg")):
            try:
                task=U.AssetImportTask(); task.filename=os.path.join(tex_dir,f)
                task.destination_path="/Game/Dvor2007/Textures/Room"; task.destination_name=os.path.splitext(f)[0]
                task.replace_existing=True; task.automated=True; task.save=True
                U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                res["imported"].append(task.destination_name)
            except Exception as ex: L("tex_imp "+str(ex))
    S.index("/Game/Dvor2007/Textures/Room","/Game/PostSovietWorld/Material")

for n in ["MI_CeilingWhitewash","MI_CeilingTile","MI_Polystyrene","MI_Ceiling_01","MI_Whitewash","MI_WallInside01"]:
    if n in S._IDX:
        try: ceil_mat=U.load_asset(S._IDX[n]); break
        except Exception: pass
for n in ["MI_Wallpaper_Room","MI_Wallpaper","MI_WallPaper01","MI_WallInside02","MI_InteriorWall"]:
    if n in S._IDX:
        try: wall_mat=U.load_asset(S._IDX[n]); break
        except Exception: pass
# fuzzy wallpaper from new textures
for k,v in list(S._IDX.items()):
    kl=k.lower()
    if "wallpaper" in kl or ("room" in kl and "wall" in kl):
        if k.startswith("MI_") or k.startswith("T_"):
            try:
                asset=U.load_asset(v)
                if k.startswith("MI_"): wall_mat=asset
            except Exception: pass
    if "ceiling" in kl or "whitewash" in kl or "polystyrene" in kl:
        if k.startswith("MI_"):
            try: ceil_mat=U.load_asset(v)
            except Exception: pass

room_wall_re=re.compile(r"Wall|Ceiling|Cornice|Plinth|Room|F8_|Plain", re.I)
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (350<=t.x<=950 and -5200<=t.y<=-4400 and 700<=t.z<=1200): continue
    if not room_wall_re.search(lb): continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if "ceil" in lb.lower() or t.z>1000:
                if ceil_mat: c.set_material(0, ceil_mat); res["props"].append(["ceil_mat",lb])
            elif wall_mat and re.search(r"Wall|Plain", lb, re.I):
                c.set_material(0, wall_mat); res["props"].append(["wall_mat",lb])
        except Exception: pass

# cornice planes along ceiling edges
for i,sp in enumerate([(550,-4700,1080),(700,-4700,1080),(600,-4550,1080),(600,-4900,1080)]):
    spawn_sm("S16H_Room_Cornice_%d"%i, cube, sp, (0,90 if i<2 else 0,0), (1.5,0.05,0.08))
# Soviet ceiling lamp
lamp_mesh=load_sm("SM_CeilingLamp","SM_Lamp_Soviet","SM_Pendant","SM_Light_Ceiling")
la=spawn_sm("S16H_Room_CeilLamp", lamp_mesh or cube, (620,-4700,1050), (0,0,0), (0.3,0.3,0.2) if lamp_mesh is None else (1,1,1))
pl=S.EAS.spawn_actor_from_class(U.PointLight, U.Vector(620,-4700,1020), U.Rotator())
if pl:
    pl.set_actor_label("S16H_Room_CeilLight"); pl.set_folder_path("Flat/Stage16H/Lights"); pl.tags=[U.Name(TAG)]
    for c in pl.get_components_by_class(U.LightComponent):
        try:
            c.set_intensity(800); c.set_light_color(U.LinearColor(1.0,0.92,0.75,1))
            c.set_editor_property("attenuation_radius", 600.0); c.set_cast_shadows(True)
        except Exception: pass
res["props"].append(["ceiling_dressed"])


L("props=%d posters=%d clip=%d beer=%d"%(len(res["props"]),len(res["posters"]),len(res["clip_fix"]),len(res["beer"])))
S.save()
open(os.path.join(OUT,"s16h_room.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
