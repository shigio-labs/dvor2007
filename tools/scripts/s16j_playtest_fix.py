# -*- coding: utf-8 -*-
"""s16j playtest: podyezd exit, car mats+ground, dim stair light, floating props,
desk switch, fridge hinge flip, hallway wardrobe/clock/broom, white PG object.
Hide/move named only. No bulk delete. Meshy optional if present."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16J"
MEL=U.MaterialEditingLibrary; EAL=U.EditorAssetLibrary; AT=U.AssetToolsHelpers.get_asset_tools()
rnd=random.Random(84)
res={"log":[],"hidden":[],"moved":[],"fixed":[],"cars":[],"podyezd":[],"fridge":[],"hall":[],"reviewed":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16J "+s)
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
            if n.lower() in k.lower():
                try: return U.load_asset(v)
                except Exception: pass
    return None

def hide_named(a, reason):
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    a.set_actor_hidden_in_game(True)
    try: a.set_is_temporarily_hidden_in_editor(True)
    except Exception: pass
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_visibility(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["hidden"].append([reason, lb, round(t.x), round(t.y), round(t.z)])

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007",
        "/Game/SovietFlat","/Game/SovietKitchen","/Engine/BasicShapes")

# ========== COURTYARD ==========
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

# --- P1: cars — texture + ground ---
car_mats=[]
for n in ["MI_CarPaint","MI_Metal_01","MI_PaintBlue","MI_Col_Metal","MI_WallOutside01","MI_Glass_BottleNeck"]:
    m=find(n)
    if m: car_mats.append(m)
glass=find("MI_Glass_BottleNeck","Window01_Glass01","M_Window01Glass01")
L("car_mats=%d"%len(car_mats))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not (lb.startswith("S16G_Car_") or re.search(r"S15_Car|Matiz|Volga|W124|Gaz24", lb, re.I)):
        continue
    t=a.get_actor_location()
    # assign materials if missing/default
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            n=max(1, c.get_num_materials())
            for i in range(n):
                m=c.get_material(i); mn=m.get_name() if m else "NONE"
                if m is None or mn in ("NONE","WorldGridMaterial","DefaultMaterial","Asphalt01"):
                    if car_mats:
                        c.set_material(i, car_mats[i%len(car_mats)])
                        res["cars"].append(["mat", lb, i, mn])
            c.set_cast_shadow(True)
        except Exception as ex:
            L("car_mat_fail %s %s"%(lb,ex))
    # ground: drop Z to ground via line trace-ish — use known yard Z~90
    # if floating (z>120) or buried (z<40) for car roots
    if t.z>130 or t.z<50:
        nz=92.0
        a.set_actor_location(U.Vector(t.x, t.y, nz), False, False)
        res["cars"].append(["ground", lb, round(t.z), nz])
    else:
        # fine-tune: snap bottom of bounds to ~90
        o,e=a.get_actor_bounds(False)
        bottom=o.z-e.z
        if bottom>95 or bottom<70:
            dz=90.0-bottom
            a.set_actor_location(U.Vector(t.x, t.y, t.z+dz), False, False)
            res["cars"].append(["ground_bounds", lb, round(bottom), round(t.z+dz)])

# --- white untextured tall PG object ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if not (-500<=t.x<=2000 and -3200<=t.y<=-1400): continue
    meshes=[]; bad=False
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
            for i in range(c.get_num_materials()):
                m=c.get_material(i); mn=m.get_name() if m else "NONE"
                if m is None or mn in ("NONE","WorldGridMaterial","DefaultMaterial"):
                    bad=True
        except Exception: pass
    # large tall white placeholder
    if bad and e.z>150 and (meshes[:1]==["Cube"] or re.search(r"Rocket|Kiosk|Placeholder|TEMP|S16_PG_Rocket", lb) or (e.z>200 and min(e.x,e.y)>40)):
        panel=find("MI_WallOutside02","MI_WallOutside01","MI_Col_Panel","MI_PaintBlue")
        fixed=False
        if panel:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                for i in range(max(1,c.get_num_materials())):
                    try: c.set_material(i, panel); fixed=True
                    except Exception: pass
        if fixed:
            res["fixed"].append(["white_tex", lb, round(t.x), round(t.y)])
        else:
            hide_named(a, "white_pg_hide")

# --- Picture_OverBed again ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("Picture_OverBed","Picture_OverBed_part01"):
        hide_named(a, "picture_overbed"); 
        try: S.EAS.destroy_actor(a)
        except Exception: pass

# --- bench island clear ---
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    if (a.get_actor_label() or "")!="S9_Seat_BenchIsland": continue
    bt=a.get_actor_location()
    for b in list(S.EAS.get_all_level_actors()):
        if not alive(b) or b is a: continue
        lb=b.get_actor_label() or ""; t=b.get_actor_location()
        if abs(t.x-bt.x)<200 and abs(t.y-bt.y)<200 and abs(t.z-bt.z)<150:
            if re.search(r"Fence|Vault|Curb|Barrel|Wire|Branch|Hockey|Parkour|S16_Leaf", lb):
                for c in b.get_components_by_class(U.PrimitiveComponent):
                    try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    except Exception: pass
                b.set_actor_location(U.Vector(t.x+220, t.y-120, t.z), False, False)
                res["moved"].append(["bench_clear", lb])

# --- route 520,-4551 -> -4410 ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location(); o,e=a.get_actor_bounds(False)
    if abs(t.x-520)<150 and -4600<=t.y<=-4380:
        if re.search(r"Fence|Vault|Wire|Branch|Barrel|Parkour|Curb|Hockey|Door|Canopy|S16_PG", lb) or (min(e.x,e.y)<80 and e.z>40 and not re.search(r"Ground|Lawn|Road|Light|Car|Tree", lb)):
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["moved"].append(["route520", lb, round(t.x), round(t.y)])

# ========== FLAT / PODYEZD ==========
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")

# --- P1: podyezd exit door — pass-through / open ---
# Entrance doors around 470,-4508 and Block doors
exit_labels=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    # stairwell exit to yard: Door_Entrance, Block_*_Door near porch, S16G_Door_podyezd*
    is_exit = re.search(r"Door_Entrance|Block_A_West_Door|Block_.*_Door|S16G_Door_podyezd|S9_Block_.*Door|Podyezd.*Door|ExitDoor", lb, re.I)
    near_porch = (400<=t.x<=700 and -4600<=t.y<=-4400) or (abs(t.x)<100 and abs(t.y)<100 and "Door" in lb)
    if is_exit or near_porch:
        exit_labels.append([lb, round(t.x), round(t.y), round(t.z)])
        # Prefer: open yaw if DvorDoor; else disable collision on mesh so player can walk out
        try:
            # if has open angle property
            if hasattr(a, "set_editor_property"):
                for prop in ("open_angle","OpenAngle","target_yaw","TargetRelativeRotation"):
                    try: a.set_editor_property(prop, -100.0 if "angle" in prop.lower() else U.Rotator(0,-100,0))
                    except Exception: pass
        except Exception: pass
        # force pass-through on blocking static overlays (keep functional S9 door interactable but ensure gap)
        if lb.startswith("S16G_Door") or re.search(r"Door_Entrance_Skin|HoleFill|Frame", lb):
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception: pass
            res["podyezd"].append(["nocollide_overlay", lb])
        elif re.search(r"Door_Entrance$|Block_A_West_Door|S9_Block", lb):
            # ensure can open: set yaw open slightly + query collision only on leaf
            r=a.get_actor_rotation()
            # leave actor but clear nearby blockers
            res["podyezd"].append(["keep_door", lb, round(r.yaw)])
res["reviewed"].append({"exit_doors":exit_labels[:20]})

# Also spawn invisible pass volume? Instead: disable collision on canopy holefill blocking exit
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if re.search(r"HoleFill|ExitBlock|DoorBlock|Block_A_West_HoleFill", lb) and 400<=t.x<=700:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["podyezd"].append(["holefill_open", lb])

# Force Door_Entrance open by rotating if stuck closed
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("Door_Entrance","S9_Door_Entrance","Block_A_West_Door"):
        t=a.get_actor_location(); r=a.get_actor_rotation()
        # open ~100 deg
        a.set_actor_rotation(U.Rotator(r.pitch, r.yaw-100, r.roll), False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        res["podyezd"].append(["forced_open", lb, round(r.yaw), round(r.yaw-100)])

# --- P1: dim stairwell light to 40-60W warm ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    is_stair_light = re.search(r"Stair.*Light|Light.*Stair|Podyezd.*Light|S9_Light|S10_Light|CeilLight|Entrance.*Light|Lamp_I", lb, re.I)
    # lights in stair/hall Z volume
    in_stair = (400<=t.x<=800 and -5200<=t.y<=-4400) or (500<=t.x<=700 and t.z>200 and t.z<2000 and -5200<=t.y<=-4400)
    if not (is_stair_light or (in_stair and a.get_component_by_class(U.LightComponent))):
        # also any PointLight/Spot in stair volume
        lights=a.get_components_by_class(U.LightComponent)
        if not (in_stair and lights): continue
    for c in a.get_components_by_class(U.LightComponent):
        try:
            # ~50W equivalent: intensity ~200-400 in UE units for point
            c.set_intensity(280.0)
            c.set_light_color(U.LinearColor(1.0, 0.78, 0.48, 1))  # ~3000K
            try: c.set_editor_property("attenuation_radius", 450.0)
            except Exception: pass
            c.set_cast_shadows(True)
            res["fixed"].append(["stair_dim", lb, round(t.x), round(t.y), round(t.z)])
        except Exception as ex:
            L("light_dim "+str(ex))

# --- P2: floating S16H props ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if lb.startswith("S16H_Room_") or lb.startswith("S16H_Desk_") or lb.startswith("S16H_Poster_"):
        # floating: z unreasonable or cubes in air near desk
        if t.z>900 or (lb.startswith("S16H_Room_Book") or lb.startswith("S16H_Room_Mess") or lb.startswith("S16H_Room_Disc") or lb.startswith("S16H_Desk_")):
            # ground desk props to desk height ~760 or hide cubes
            if "Cube" in str([c.static_mesh.get_name() if c.static_mesh else "" for c in a.get_components_by_class(U.StaticMeshComponent)]) or lb.startswith("S16H_Room_Mess") or lb.startswith("S16H_Desk_Cable") or lb.startswith("S16H_Desk_Fairy"):
                hide_named(a, "float_proxy")
            elif t.z>850:
                a.set_actor_location(U.Vector(t.x, t.y, 760), False, False)
                res["moved"].append(["ground_prop", lb, round(t.z)])

# Remove CRT proxies / keep Matrix screen actor if separate
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S16H_Desk_CRT","S16H_Desk_ScreenPanel") or re.search(r"CRT_Monitor|DeskCRT", lb):
        # hide CRT shell but try keep any Matrix screen component labeled Matrix
        if "Screen" in lb and "Matrix" not in lb:
            # keep screen panel until LCD arrives — hide CRT only
            pass
        if "CRT" in lb:
            hide_named(a, "crt_remove")

# Desk wall switch near desk lamp — remove; keep S9_Switch_Room by door
desk_sw_kill=[]
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if lb=="S9_Switch_Desk" or (re.search(r"Switch", lb) and 680<=t.x<=780 and -4600<=t.y<=-4500 and 740<=t.z<=850):
        if lb!="S9_Switch_Room":
            hide_named(a, "desk_switch")
            # also plate
    if lb=="S9_Switch_Desk_Plate":
        hide_named(a, "desk_switch_plate")

# ПОЛЮС poster — hide
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"Polus|ПОЛЮС|Poster_Polus|S16H_Poster", lb, re.I):
        hide_named(a, "polus_poster")

# Bathroom door dups (again)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if lb.startswith("S16G_Door") and 850<=t.x<=1100 and -5250<=t.y<=-5000:
        hide_named(a, "bath_dup_door")
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass

# --- Fridge door: hinge left, handle right — mirror ---
fridge_door=None
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S10_Fridge_Door","Fridge_Door"):
        fridge_door=a; break
if fridge_door:
    t=fridge_door.get_actor_location(); r=fridge_door.get_actor_rotation(); s=fridge_door.get_actor_scale3d()
    # mirror X scale and flip yaw 180 relative hinge
    fridge_door.set_actor_scale3d(U.Vector(-abs(s.x), s.y, s.z))
    # adjust location so hinge stays on left (west)
    # previous hinge was east; nudge
    fridge_door.set_actor_location(U.Vector(t.x-8, t.y, t.z), False, False)
    res["fridge"].append(["mirrored", round(t.x), round(t.y), round(r.yaw)])
    L("fridge_mirrored")

# --- Hallway: wardrobe rotate, remove broom, fix clock, sneakers ---
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if re.search(r"Wardrobe|Шкаф|Hall_Wardrobe|F8_Hall.*Ward|Stenka", lb, re.I) and -5200<=t.y<=-4700:
        r=a.get_actor_rotation()
        a.set_actor_rotation(U.Rotator(r.pitch, r.yaw+180, r.roll), False)
        res["hall"].append(["wardrobe_yaw+180", lb, round(r.yaw)])
    if re.search(r"Broom|Метл|Brush_Hall|F8_Hall_Broom", lb, re.I):
        hide_named(a, "broom")
    if re.search(r"Clock|Часы|Hall_Clock|F8_.*Clock", lb, re.I) and -5200<=t.y<=-4700:
        # hide broken flat clock; spawn cube placeholder clock if no mesh
        hide_named(a, "broken_clock")
        clock_mesh=find("SM_Clock","SM_WallClock","Clock01")
        plane=EAL.load_asset("/Engine/BasicShapes/Cylinder")
        m=clock_mesh or plane
        if m:
            na=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(t.x, t.y+5, t.z), U.Rotator(0,0,90))
            if na:
                na.set_actor_label("S16J_Hall_Clock"); na.set_folder_path("Flat/Stage16J")
                na.set_actor_scale3d(U.Vector(0.25,0.08,0.25) if not clock_mesh else U.Vector(1,1,1))
                for c in na.get_components_by_class(U.StaticMeshComponent):
                    try:
                        c.set_static_mesh(m); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    except Exception: pass
                res["hall"].append(["clock_replaced", lb])
    if re.search(r"Boot|RubberBoot|Сапог|F8_Hall.*Boot", lb, re.I):
        hide_named(a, "rubber_boots")

# hallway alcove grey untextured panel
panel_mat=find("MI_WallOutside01","MI_WallInside01","MI_Col_Panel","MI_Wallpaper")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (500<=t.x<=1000 and -5100<=t.y<=-4700): continue
    for c in a.get_components_by_class(U.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            m=c.get_material(i); mn=m.get_name() if m else "NONE"
            if (m is None or mn in ("NONE","WorldGridMaterial","DefaultMaterial")) and panel_mat:
                try:
                    c.set_material(i, panel_mat)
                    res["hall"].append(["alcove_mat", lb, mn])
                except Exception: pass

# --- optional Meshy import if present ---
room_dir=r"D:\asset\meshy\room_props"
if os.path.isdir(room_dir):
    L("meshy_room_props_present")
    # import fbx briefly
    for root,_,files in os.walk(room_dir):
        for f in files:
            if not f.lower().endswith(".fbx"): continue
            src=os.path.join(root,f); base=os.path.splitext(f)[0]
            try:
                task=U.AssetImportTask(); task.filename=src
                task.destination_path="/Game/Dvor2007/ThirdParty/Meshy/Room"
                task.destination_name="SM_"+base; task.replace_existing=True; task.automated=True; task.save=True
                opts=U.FbxImportUI(); opts.import_mesh=True; opts.import_as_skeletal=False
                opts.static_mesh_import_data.combine_meshes=True
                opts.static_mesh_import_data.import_uniform_scale=1.0
                task.options=opts
                AT.import_asset_tasks([task])
                res["fixed"].append(["imported", base])
            except Exception as ex:
                L("imp "+str(ex))
    S.index("/Game/Dvor2007/ThirdParty/Meshy/Room")
    lcd=find("SM_lcd","SM_monitor_lcd","SM_LCD","monitor_2007","lcd_2007")
    tower=find("SM_tower","SM_pc_tower","tower_2007")
    # place at desk if found
    if lcd:
        a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(720,-4555,780), U.Rotator(0,180,0))
        if a:
            a.set_actor_label("S16J_LCD_Monitor"); a.set_folder_path("Flat/Stage16J")
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try: c.set_static_mesh(lcd)
                except Exception: pass
            res["fixed"].append(["lcd_placed"])
else:
    L("meshy_room_props_missing")

# wallpaper textures if present
tex_dir=r"D:\asset\textures\room"
if os.path.isdir(tex_dir):
    L("textures_room_present")
else:
    L("textures_room_missing")

S.save()
open(os.path.join(OUT,"s16j_playtest_fix.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE hidden=%d moved=%d cars=%d podyezd=%d"%(len(res["hidden"]),len(res["moved"]),len(res["cars"]),len(res["podyezd"])))
print("OK")
