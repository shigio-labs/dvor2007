# -*- coding: utf-8 -*-
"""s16i: emissive-only window glow (20-30%); remove Picture_OverBed*; bathroom door dup;
bench blockers; white untextured; x=700 probe; NO extra real lights; no bulk delete."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16I"
rnd=random.Random(161)
MEL=U.MaterialEditingLibrary; EAL=U.EditorAssetLibrary
res={"log":[],"glow":[],"hidden":[],"moved":[],"reviewed":[],"x700":[],"bath":[],"bench":[],"white":[],"culled_lights":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16I "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007","/Engine/BasicShapes")

# ---------- (a) remove Picture_OverBed* (hide then destroy only these named) ----------
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("Picture_OverBed","Picture_OverBed_part01"):
        res["hidden"].append(["destroy", lb, round(a.get_actor_location().x), round(a.get_actor_location().y)])
        S.EAS.destroy_actor(a)
        L("removed "+lb)

# ---------- strip ALL our prior real WinLights / BalBulbs / Fairy (emissive-only rule) ----------
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.match(r"S16[GH]_WinLight_|S16[GH]_BalBulb_|S16H_Desk_Fairy_|S16H_Room_CeilLight", lb):
        res["culled_lights"].append(lb); S.EAS.destroy_actor(a)
    # also destroy prior WinEmi without good mats — we'll respawn
    if lb.startswith("S16H_WinEmi_") or lb.startswith("S16I_WinGlow_") or lb.startswith("S16I_BalGlow_") or lb.startswith("S16I_Curtain_"):
        S.EAS.destroy_actor(a)

# ---------- build / load warm emissive MIs ----------
def find_asset(*names):
    for n in names:
        if n in S._IDX:
            try: return U.load_asset(S._IDX[n])
            except Exception: pass
    for k,v in S._IDX.items():
        for n in names:
            if n.lower()==k.lower() or n.lower() in k.lower():
                try: return U.load_asset(v)
                except Exception: pass
    return None

# Prefer existing glow materials
glow_parents=[]
# hard paths (indexed after S.index may miss some)
for path in [
    "/Game/Dvor2007/Materials/S13/M_S13_WindowGlow",
    "/Game/PostSovietWorld/Material/MI_Glow",
    "/Game/Dvor2007/Materials/Instances/MI_Col_BulbGlow",
    "/Game/LevelPrototyping/Interactable/JumpPad/Assets/Materials/M_SimpleGlow",
]:
    try:
        a=U.load_asset(path)
        if a: glow_parents.append((path.split("/")[-1], a)); L("glow_path="+path)
    except Exception: pass
for n in ["M_S13_WindowGlow","M_SimpleGlow","M_Glow_Base","MI_Glow","MI_Glow_02","MI_Col_BulbGlow","MI_GlowNT"]:
    a=find_asset(n)
    if a: glow_parents.append((n,a)); L("glow_src="+n)

plane=EAL.load_asset("/Engine/BasicShapes/Plane")
# Create warm MIDs from glow parent
DEST="/Game/Dvor2007/Materials/Instances/Stage16I"
try: EAL.make_directory(DEST)
except Exception: pass

def make_glow_mi(name, rgb, strength=8.0):
    AT=U.AssetToolsHelpers.get_asset_tools()
    parent=glow_parents[0][1] if glow_parents else None
    path=DEST+"/"+name
    if EAL.does_asset_exist(path):
        mi=U.load_asset(path)
    else:
        if parent is None:
            L("no_glow_parent"); return None
        try:
            mi=AT.create_asset(name, DEST, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, parent)
        except Exception as ex:
            L("mid_create "+str(ex)); return None
    if mi is None: return None
    col=U.LinearColor(rgb[0], rgb[1], rgb[2], 1)
    emis=U.LinearColor(rgb[0]*strength, rgb[1]*strength, rgb[2]*strength, 1)
    for vec_name, val in (("EmissiveColor",emis),("Color",col),("BaseColor",col),("GlowColor",emis),("Tint",col),("Emissive",emis)):
        try: MEL.set_material_instance_vector_parameter_value(mi, vec_name, val)
        except Exception: pass
    for sc_name,val in (("EmissiveStrength",strength),("EmissiveMask",1.0),("Intensity",strength),("Glow",strength),("Brightness",strength*0.5),("EmissiveIntensity",strength)):
        try: MEL.set_material_instance_scalar_parameter_value(mi, sc_name, float(val))
        except Exception: pass
    try: MEL.update_material_instance(mi)
    except Exception: pass
    try: EAL.save_loaded_asset(mi)
    except Exception: pass
    return mi

# 2700-3500K warm + cool + TV blue
warm_rgbs=[
    (1.0, 0.72, 0.38),  # ~2700K
    (1.0, 0.78, 0.48),  # ~3000K
    (1.0, 0.82, 0.55),  # ~3200K
    (1.0, 0.85, 0.62),  # ~3500K
    (0.95, 0.70, 0.42),
]
cool_rgb=(0.75, 0.85, 1.0)
tv_rgb=(0.45, 0.65, 1.0)
mi_warm=[make_glow_mi("MI_S16I_WinWarm_%d"%i, rgb, 12.0) for i,rgb in enumerate(warm_rgbs)]
mi_cool=make_glow_mi("MI_S16I_WinCool", cool_rgb, 9.0)
mi_tv=make_glow_mi("MI_S16I_WinTV", tv_rgb, 10.0)
mi_bal=make_glow_mi("MI_S16I_BalBulb", (1.0, 0.88, 0.55), 6.0)
mi_curtain=find_asset("MI_Curtain","MI_Tulle","MI_Cloth","MI_WallInside02","MI_WallInside01")
L("mi_warm=%d cool=%s tv=%s"%(sum(1 for m in mi_warm if m), bool(mi_cool), bool(mi_tv)))

def spawn_plane(name, loc, scale, yaw, folder, mat):
    if not plane: return None
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(0,yaw,0))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG), U.Name("DVOR_WIN_GLOW")]
    a.set_actor_scale3d(U.Vector(scale[0],scale[1],scale[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(plane)
            c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if mat: c.set_material(0, mat)
        except Exception: pass
    return a

def toward_yard(x,y,dist=40.0):
    cx,cy=0.0,-2500.0
    dx,dy=cx-x, cy-y
    d=math.sqrt(dx*dx+dy*dy)+1e-3
    return x+dx/d*dist, y+dy/d*dist

# Collect window slots from glass meshes + WallWindow actors + synthetic grid on Block walls facing yard
slots=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not (-5500<=t.x<=5500 and -5500<=t.y<=800): continue
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    joined=lb+" "+" ".join(meshes)
    if re.search(r"WindowWide|WindowNarrow|WallWindow|BalconyDoorWindow|Window01_Glass|Glass01", joined, re.I):
        if e.z<40 and "Glass" in joined:
            # glass pane — use its center
            slots.append({"x":t.x,"y":t.y,"z":t.z,"kind":"glass","lb":lb,"e":(e.x,e.y,e.z)})
        elif re.search(r"WallWindow|WindowWide|WindowNarrow", lb, re.I):
            slots.append({"x":t.x,"y":t.y,"z":t.z,"kind":"window","lb":lb,"e":(e.x,e.y,e.z)})
    if re.search(r"WallBalcony|Balcony01|Balcony02", lb, re.I) and e.z>60:
        slots.append({"x":t.x,"y":t.y,"z":t.z+40,"kind":"balcony","lb":lb,"e":(e.x,e.y,e.z)})
    # synthetic floors on large panel walls (Block_*_P_W* and WallPlain facing courtyard)
    if re.search(r"Block_.*_P_W|WallPlain|S12_Block_.*Wall", lb) and e.z>250:
        floors=max(2, min(9, int(e.z/280)+1))
        for zi in range(1, floors):
            z=t.z - e.z + zi*280 + 140
            if 200<=z<=2800:
                # several windows across width
                across=max(1, min(4, int(max(e.x,e.y)/350)+1))
                for ai in range(across):
                    # offset along longer horizontal axis
                    if e.x>=e.y:
                        ox=(ai+0.5)/across*2*e.x - e.x
                        slots.append({"x":t.x+ox,"y":t.y,"z":z,"kind":"synth","lb":lb,"e":(90,30,70)})
                    else:
                        oy=(ai+0.5)/across*2*e.y - e.y
                        slots.append({"x":t.x,"y":t.y+oy,"z":z,"kind":"synth","lb":lb,"e":(30,90,70)})

# dedupe by grid cell
seen=set(); uniq=[]
for s in slots:
    key=(int(s["x"]/80), int(s["y"]/80), int(s["z"]/100))
    if key in seen: continue
    seen.add(key); uniq.append(s)
slots=uniq
win_slots=[s for s in slots if s["kind"]!="balcony"]
bal_slots=[s for s in slots if s["kind"]=="balcony"]
rnd.shuffle(win_slots); rnd.shuffle(bal_slots)
n_lit=max(24, min(70, int(len(win_slots)*0.28)))
lit=win_slots[:n_lit]
res["reviewed"].append({"win_slots":len(win_slots),"bal_slots":len(bal_slots),"n_lit":n_lit})
L("slots win=%d bal=%d lit=%d"%(len(win_slots),len(bal_slots),n_lit))

for i,s in enumerate(lit):
    x,y,z=s["x"],s["y"],s["z"]
    ix,iy=toward_yard(x,y, 35.0)
    yaw=math.degrees(math.atan2(iy-y, ix-x))+90
    if i%8==0 and mi_tv: mat=mi_tv
    elif i%6==0 and mi_cool: mat=mi_cool
    else: mat=mi_warm[i%len(mi_warm)] if mi_warm[0] else mi_cool
    # scale from extent
    sx=max(0.55, min(1.2, (s["e"][0]+s["e"][1])*0.004+0.5))
    sz=max(0.45, min(0.9, s["e"][2]*0.004+0.45))
    a=spawn_plane("S16I_WinGlow_%03d"%i, (ix,iy,z), (sx, 0.008, sz), yaw, "Yard/Stage16I/WinGlow", mat)
    if a: res["glow"].append([i, round(x), round(y), round(z), s["kind"]])
    # curtain silhouette just in front of glow (toward yard a bit less)
    if i%10 < 6 and mi_curtain:
        cx,cy=toward_yard(x,y, 28.0)
        spawn_plane("S16I_Curtain_%03d"%i, (cx,cy,z), (sx*0.9, 0.006, sz*0.85), yaw, "Yard/Stage16I/Curtains", mi_curtain)

# 3-5 lit balcony bulbs (emissive spheres/planes only)
for i,s in enumerate(bal_slots[:5]):
    x,y,z=s["x"],s["y"],s["z"]
    ix,iy=toward_yard(x,y, 15.0)
    yaw=math.degrees(math.atan2(iy-y, ix-x))+90
    a=spawn_plane("S16I_BalGlow_%02d"%i, (ix,iy,z+50), (0.15, 0.008, 0.15), yaw, "Yard/Stage16I/BalGlow", mi_bal)
    if a: res["glow"].append(["bal", i, round(x), round(y)])

L("glow_placed=%d"%len(res["glow"]))

# ---------- (b) bathroom door: list overlaps, hide/move ONLY duplicates ----------
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
bath_doors=[]; bath_area=(900,1050,-5250,-5050,600,900)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    meshes=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
        except Exception: pass
    near = bath_area[0]<=t.x<=bath_area[1] and bath_area[2]<=t.y<=bath_area[3]
    is_door = re.search(r"Bath.*Door|Door.*Bath|K_BathDoor|S9_Door_Bathroom|S9_Bath_Door|S16G_Door.*Bath|apt_", lb+" "+" ".join(meshes), re.I)
    if near or is_door and 800<=t.x<=1200 and -5400<=t.y<=-4900:
        entry=[lb, round(t.x), round(t.y), round(t.z), meshes[:3]]
        res["bath"].append(entry); bath_doors.append((a,lb,t,meshes))
L("bath_cands=%d"%len(bath_doors))
# Keep S9_Door_Bathroom + S9_Bath_DoorSkin; hide S16G_Door overlays / duplicate frames that block
keep_bath={"S9_Door_Bathroom","S9_Bath_DoorSkin","K_BathDoor_Handle"}
for a,lb,t,meshes in bath_doors:
    if lb in keep_bath: continue
    if re.search(r"S16G_Door|Door_Entrance|Frame|Jamb|Duplicate|apt_dermantin|apt_cheap|apt_wood", lb, re.I) or (lb.startswith("S16G_Door") and "Bath" in lb):
        # hide duplicate
        a.set_actor_hidden_in_game(True)
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_visibility(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["hidden"].append(["bath_dup", lb, round(t.x), round(t.y)])
    elif re.search(r"S16G_Door", lb) and abs(t.x-978)<80 and abs(t.y+5120)<80:
        a.set_actor_hidden_in_game(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION); c.set_visibility(False)
            except Exception: pass
        res["hidden"].append(["bath_s16g_overlap", lb, round(t.x), round(t.y)])

# ensure S9 bathroom door collision on, switch reachable
for a,lb,t,meshes in bath_doors:
    if lb=="S9_Door_Bathroom":
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
            except Exception: pass
        res["bath"].append(["kept_functional", lb])

# bathroom switch
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S9_Switch_Bath","S9_Switch_Bathroom"):
        t=a.get_actor_location()
        # clear blockers within 40cm
        for b in list(S.EAS.get_all_level_actors()):
            if not alive(b) or b==a: continue
            bl=b.get_actor_label() or ""; bt=b.get_actor_location()
            if abs(bt.x-t.x)<40 and abs(bt.y-t.y)<40 and abs(bt.z-t.z)<50:
                if bl.startswith("S16G_") or re.search(r"Frame|Trim|Jamb|Plane_", bl):
                    for c in b.get_components_by_class(U.PrimitiveComponent):
                        try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                        except Exception: pass
                    res["moved"].append(["switch_clear", bl])

# ---------- (c) bench island blockers ----------
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
bench=None
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    if (a.get_actor_label() or "")=="S9_Seat_BenchIsland":
        bench=a; break
if bench:
    bt=bench.get_actor_location()
    res["bench"].append(["seat", round(bt.x), round(bt.y), round(bt.z)])
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a) or a==bench: continue
        lb=a.get_actor_label() or ""; t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        if abs(t.x-bt.x)<180 and abs(t.y-bt.y)<180 and abs(t.z-bt.z)<120:
            if re.search(r"S16_PG_Fence|VaultFence|Curb|Barrel|Parkour|Wire|Branch|S16_Leaf|Hockey", lb) or (e.z>30 and min(e.x,e.y)<80 and re.search(r"Fence|Barrier", lb)):
                for c in a.get_components_by_class(U.PrimitiveComponent):
                    try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    except Exception: pass
                a.set_actor_location(U.Vector(t.x+250, t.y-150, t.z), False, False)
                res["bench"].append(["cleared", lb, round(t.x), round(t.y)])

# ---------- (d) white untextured near PG + white car — list then hide/fix mat ----------
white_cand=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    # playground region and left parking
    in_pg = -500<=t.x<=1500 and -3200<=t.y<=-1500
    in_left = -500<=t.x<=800 and -3800<=t.y<=-3000
    if not (in_pg or in_left): continue
    mats=[]; meshes=[]; bad=False
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
            for i in range(c.get_num_materials()):
                m=c.get_material(i); mn=m.get_name() if m else "NONE"
                mats.append(mn)
                if mn in ("NONE","WorldGridMaterial","DefaultMaterial","Asphalt01") or m is None:
                    bad=True
        except Exception: pass
    if bad or (re.search(r"S16G_Car|Car_|Cube|Plane_", lb) and any(m in ("NONE","WorldGridMaterial") or m is None for m in [None])):
        # also flag large default-looking cars
        pass
    if bad or (lb.startswith("S16G_Car") and in_left):
        white_cand.append((a,lb,t,meshes,mats))
        res["white"].append([lb, round(t.x), round(t.y), meshes[:2], mats[:3]])

# Fix: assign outside panel / car mat if available; else hide ONLY if clearly broken placeholder
panel=find_asset("MI_WallOutside02","MI_WallOutside01","MI_Col_Panel")
car_mat=find_asset("MI_CarPaint","MI_Metal_01","MI_PaintBlue")
for a,lb,t,meshes,mats in white_cand:
    fixed=False
    for c in a.get_components_by_class(U.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            m=c.get_material(i); mn=m.get_name() if m else "NONE"
            if mn in ("NONE","WorldGridMaterial","DefaultMaterial") or m is None:
                try:
                    c.set_material(i, car_mat if "Car" in lb else panel)
                    fixed=True
                except Exception: pass
    if fixed:
        res["white"].append(["textured", lb])
    elif re.search(r"^Cube|^Plane_|Placeholder|TEMP", lb) or (meshes and meshes[0] in ("Cube","Plane") and "Block_" not in lb):
        a.set_actor_hidden_in_game(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_visibility(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["hidden"].append(["white_hide", lb, round(t.x), round(t.y)])

# ---------- (e) route stuck before 520,-4410 (stopped 520,-4551) ----------
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    # corridor near 520, between -4600 and -4400
    if abs(t.x-520)<120 and -4600<=t.y<=-4400:
        if re.search(r"Fence|Vault|Wire|Branch|Barrel|Parkour|Curb|Hockey|S16_PG|Door|Canopy", lb) or (min(e.x,e.y)<60 and e.z>40):
            res["reviewed"].append(["route520", lb, round(t.x), round(t.y), round(e.x), round(e.y)])
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["moved"].append(["route520_nocollide", lb])

# ---------- x=700 collider probe (list only + open thin barriers at waypoints) ----------
WAYPTS=[(700,-3670),(700,-3000),(700,-2300),(700,-1550),(1945,-3804)]
for wx,wy in WAYPTS:
    hits=[]
    for a in S.EAS.get_all_level_actors():
        if not alive(a): continue
        lb=a.get_actor_label() or ""; t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
        if re.search(r"Ground|Lawn|Road|Asph|StreetLight|Sky|PostProcess|PlayerStart|Car|Tree|Puddle|Rain_|Leaves_ISM|NavMesh|Block_.*_P_|WinGlow|Curtain", lb, re.I):
            continue
        near=(abs(t.x-wx)<160 and abs(t.y-wy)<160) or ((o.x-e.x)<=wx<=(o.x+e.x) and (o.y-e.y)<=wy<=(o.y+e.y) and e.z>40)
        if not near: continue
        hits.append([lb, round(t.x), round(t.y), round(e.x), round(e.y), round(e.z)])
        # open only thin barriers
        if min(e.x,e.y)<100 and e.z>40 and re.search(r"Fence|Vault|Wire|Barrier|Hockey|Curb|Branch|Parkour", lb, re.I):
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            hits[-1].append("opened")
    res["x700"].append({"wp":[wx,wy],"hits":hits[:30]})
L("x700_waypoints=%d"%len(WAYPTS))

S.save()
open(os.path.join(OUT,"s16i_fix_glow.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE glow=%d hidden=%d"%(len(res["glow"]),len(res["hidden"])))
print("OK")
