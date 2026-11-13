# -*- coding: utf-8 -*-
"""s16k place-only: meshes/textures already imported. Create MIs, place per t83u. No heavy reimport."""
import unreal as U, os, sys, json, re, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
res={"log":[],"placed":[],"hidden":[],"mats":[],"lcd":[],"glass":[],"scale":{}}
def L(s):
    res["log"].append(s); U.log("DVOR_S16KP "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False
def hide_named(a, reason):
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        res["hidden"].append([reason, lb, round(t.x), round(t.y), round(t.z)])
    except Exception as ex:
        L("hide "+lb+" "+str(ex))

ROOM_DEST="/Game/Dvor2007/ThirdParty/Meshy/Room"
POD_DEST="/Game/Dvor2007/ThirdParty/Meshy/Podyezd"
TEX_DEST="/Game/Dvor2007/Textures/Room"
POSTER_DEST="/Game/Dvor2007/Decals/Posters"
PODDEC_DEST="/Game/Dvor2007/Decals/Podyezd"
MAT_DEST="/Game/Dvor2007/Materials/Room"

def ensure_dir(p):
    if not EAL.does_directory_exist(p):
        EAL.make_directory(p)

def list_sm(dest, needle=None):
    out=[]
    if not EAL.does_directory_exist(dest):
        return out
    nl=(needle or "").lower()
    for p in EAL.list_assets(dest, True, False):
        a=EAL.load_asset(p)
        if isinstance(a, U.StaticMesh) and (not nl or nl in p.lower()):
            out.append(a)
    return out

def mesh_extent(m):
    try:
        b=m.get_bounding_box(); e=b.max-b.min
        return max(abs(e.x), abs(e.y), abs(e.z))
    except Exception:
        return 0.0

def scale_flag(m):
    ext=mesh_extent(m)
    need=100.0 if 0 < ext < 8.0 else 1.0
    res["scale"][m.get_name()]=[round(ext,3), need]
    return need

def pick(meshes, prefer=None):
    if not meshes: return None
    if prefer:
        for m in meshes:
            if prefer.lower() in m.get_name().lower():
                return m
    return sorted(meshes, key=lambda m: -mesh_extent(m))[0]

def make_pbr(name, bc, nrm=None, rough=None):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not bc: return None
    ensure_dir(MAT_DEST)
    try:
        mat=AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
        ts=MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture=bc
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        if nrm:
            tn=MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 220)
            tn.texture=nrm
            try: tn.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            except Exception: pass
            MEL.connect_material_property(tn, "RGB", U.MaterialProperty.MP_NORMAL)
        if rough:
            tr=MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 440)
            tr.texture=rough
            try: tr.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception: pass
            MEL.connect_material_property(tr, "R", U.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat); EAL.save_asset(path); res["mats"].append(name)
        return mat
    except Exception as ex:
        L("pbr "+name+" "+str(ex)); return None

def make_translucent(name, color, opacity, parent=None):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    if parent:
        try:
            inst=AT.create_asset(name, MAT_DEST, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(inst, parent)
            for pn in ("Color","BaseColor","Tint"):
                try: MEL.set_material_instance_vector_parameter_value(inst, pn, color)
                except Exception: pass
            EAL.save_asset(path); res["mats"].append(name); return inst
        except Exception as ex:
            L("mi_glass "+str(ex))
    try:
        mat=AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
        mat.set_editor_property("blend_mode", U.BlendMode.BLEND_TRANSLUCENT)
        try: mat.set_editor_property("two_sided", True)
        except Exception: pass
        col=MEL.create_material_expression(mat, U.MaterialExpressionConstant3Vector, -250, 0)
        col.constant=U.LinearColor(color.r, color.g, color.b, 1)
        MEL.connect_material_property(col, "", U.MaterialProperty.MP_BASE_COLOR)
        op=MEL.create_material_expression(mat, U.MaterialExpressionConstant, -250, 180)
        try: op.set_editor_property("r", float(opacity))
        except Exception: pass
        MEL.connect_material_property(op, "", U.MaterialProperty.MP_OPACITY)
        MEL.recompile_material(mat); EAL.save_asset(path); res["mats"].append(name)
        return mat
    except Exception as ex:
        L("tr "+name+" "+str(ex)); return None

def make_decal_mat(name, tex):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not tex: return None
    ensure_dir(MAT_DEST)
    try:
        mat=AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
        try: mat.set_editor_property("material_domain", U.MaterialDomain.MD_DEFERRED_DECAL)
        except Exception:
            try: mat.set_editor_property("material_domain", U.MaterialDomain.DEFERRED_DECAL)
            except Exception: pass
        try: mat.set_editor_property("blend_mode", U.BlendMode.BLEND_TRANSLUCENT)
        except Exception: pass
        ts=MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture=tex
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(ts, "A", U.MaterialProperty.MP_OPACITY)
        MEL.recompile_material(mat); EAL.save_asset(path); res["mats"].append(name)
        return mat
    except Exception as ex:
        L("decal_mat "+name+" "+str(ex)); return None

def load_tex(dest, name):
    p=dest+"/"+name
    return EAL.load_asset(p) if EAL.does_asset_exist(p) else None

def spawn_sm(level, name, mesh, loc, rot=(0,0,0), scale=None, folder="Flat/Stage16K/Room", collide=False):
    if not mesh: return None
    try: U.EditorLevelLibrary.set_current_level_by_name(level)
    except Exception: pass
    sc=scale if scale is not None else (scale_flag(mesh),)*3
    a=S.EAS.spawn_actor_from_object(mesh, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(rot[0],rot[1],rot[2]))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path(folder); a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(sc[0],sc[1],sc[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_cast_shadow(True)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY if collide else U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["placed"].append([name, round(loc[0]), round(loc[1]), round(loc[2]), mesh.get_name()])
    return a

def assign_slot(actor, substr, material):
    if not actor or not material: return 0
    n=0
    for c in actor.get_components_by_class(U.StaticMeshComponent):
        try:
            sm=c.static_mesh
            nslots=c.get_num_materials()
            names=[]
            try: names=list(sm.get_material_slot_names() or []) if sm else []
            except Exception: names=[]
            for i in range(nslots):
                slot=str(names[i]) if i<len(names) else ""
                m=c.get_material(i); mn=m.get_name() if m else ""
                hay=slot+" "+mn+" "+(sm.get_name() if sm else "")
                if re.search(substr, hay, re.I):
                    c.set_material(i, material); n+=1
        except Exception: pass
    return n

# -------- load --------
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
S.index("/Game/Dvor2007/ThirdParty/Meshy","/Game/Dvor2007/Textures/Room","/Game/Dvor2007/Decals",
        "/Game/Dvor2007/Materials","/Game/PostSovietWorld/Material")

def gm(name, sub=None):
    return pick(list_sm(ROOM_DEST+"/"+name, name) or list_sm(ROOM_DEST, name), sub)

def gp(name):
    return pick(list_sm(POD_DEST+"/"+name, name) or list_sm(POD_DEST, name))

# materials from already-imported textures
def trio(setname):
    return (load_tex(TEX_DEST, setname+"_basecolor"),
            load_tex(TEX_DEST, setname+"_normal_dx"),
            load_tex(TEX_DEST, setname+"_roughness"))
wp_beige=make_pbr("M_S16K_WpBeige", *trio("wp_beige_vinyl_geo"))
wp_green=make_pbr("M_S16K_WpGreen", *trio("wp_green_stripes"))
wp_blue=make_pbr("M_S16K_WpBlueFloral", *trio("wp_blue_floral"))
ceil_tile=make_pbr("M_S16K_CeilTiles", *trio("ceiling_polystyrene_tiles"))
ceil_wash=make_pbr("M_S16K_CeilWhitewash", *trio("ceiling_whitewash_cracks"))

glass_parent=None
for n in ["M_Dvor_Glass","MI_Glass_BottleNeck","MI_Glass_FridgeGlass"]:
    if n in S._IDX:
        try: glass_parent=U.load_asset(S._IDX[n]); break
        except Exception: pass
mi_beer=make_translucent("MI_S16K_BeerGlass", U.LinearColor(0.22,0.10,0.04,1), 0.22, glass_parent)
mi_pet=make_translucent("MI_S16K_PET", U.LinearColor(0.85,0.92,0.9,1), 0.12, glass_parent)
yell_tex=load_tex(TEX_DEST, "decal_ceiling_lamp_yellowing")
yell_mat=make_decal_mat("MI_S16K_CeilYellowing", yell_tex)

poster_mis=[]
for fn in ["poster_11_game6","poster_12_game7","poster_13_char3","poster_14_rap3","poster_15_band4"]:
    t=load_tex(POSTER_DEST, fn)
    if not t: continue
    # opaque paper (plane), not only decal domain
    mi=make_pbr("M_S16K_"+fn, t, None, None)
    if mi: poster_mis.append(mi)

matrix=None
for n in ["MI_MatrixScreen","M_MatrixScreen","MI_PC_Screen","MI_MonitorScreen","MI_Matrix","M_Matrix"]:
    if n in S._IDX:
        try: matrix=U.load_asset(S._IDX[n]); L("matrix="+n); break
        except Exception: pass
if matrix is None:
    for k,v in S._IDX.items():
        if re.search(r"Matrix", k, re.I) and (k.startswith("MI_") or k.startswith("M_") or k.startswith("T_")):
            try:
                matrix=U.load_asset(v); L("matrix_fuzzy="+k); break
            except Exception: pass
L("mats=%d matrix=%s"%(len(res["mats"]), matrix.get_name() if matrix else None))

# clear prior S16K place actors
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16K_Mesh_") or lb.startswith("S16K_Poster_") or lb.startswith("S16K_PodProp_") or lb.startswith("S16K_PodDecal_") or lb.startswith("S16K_Cornice_") or lb.startswith("S16K_Skirting_"):
        S.EAS.destroy_actor(a)

desk=(720.0,-4555.0,758.0)
chair_pos=(700.0,-4620.0,750.0)

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S16H_Desk_CRT","S16H_Desk_ScreenPanel") or re.search(r"CRT_Monitor|DeskCRT", lb):
        hide_named(a, "replaced_by_lcd")

lcd_body=gm("lcd_monitor_17_novax","body") or gm("lcd_monitor_17_novax")
lcd_scr=gm("lcd_monitor_17_novax","screen")
a_lcd=spawn_sm("L_Flat","S16K_Mesh_LCD", lcd_body, (desk[0], desk[1]-14, desk[2]+1), (0,180,0), collide=True)
if a_lcd and matrix:
    n=assign_slot(a_lcd, r"M_Screen|Screen|lcd_screen", matrix)
    res["lcd"].append(["matrix_on_body", n])
    if n==0 and lcd_scr and lcd_scr is not lcd_body:
        a_s=spawn_sm("L_Flat","S16K_Mesh_LCDScreen", lcd_scr, (desk[0], desk[1]-14, desk[2]+1), (0,180,0))
        if a_s:
            assign_slot(a_s, r".", matrix)
            res["lcd"].append(["matrix_on_screenmesh"])
elif a_lcd:
    # still try later if a screen panel mat exists
    L("lcd_no_matrix")

spawn_sm("L_Flat","S16K_Mesh_PCTower", gm("pc_tower_atx_black_silver"), (desk[0]-90, desk[1]+10, 750), (0,90,0), collide=True)

lamp=gm("desk_lamp_soviet_green")
swapped=False
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"DeskLamp$|S16H_Desk_Lamp|Lamp_Desk", lb) and "LGT" not in lb and lamp:
        t=a.get_actor_location(); r=a.get_actor_rotation()
        hide_named(a, "replaced_desklamp")
        spawn_sm("L_Flat","S16K_Mesh_DeskLamp", lamp, (t.x,t.y,t.z), (r.pitch,r.yaw,r.roll), collide=True)
        swapped=True; break
if lamp and not swapped:
    spawn_sm("L_Flat","S16K_Mesh_DeskLamp", lamp, (desk[0]+50, desk[1]-20, desk[2]+1), (0,200,0), collide=True)

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_Desk_Keyboard") or lb.startswith("S16H_Desk_Mouse") or lb.startswith("S16H_Desk_Speaker") or lb.startswith("S16H_Desk_PowerStrip") or lb.startswith("S16H_Desk_Cable"):
        hide_named(a, "replaced_desk_proxy")
spawn_sm("L_Flat","S16K_Mesh_Keyboard", gm("keyboard_ps2_black"), (desk[0]-10, desk[1]+8, desk[2]+1), (0,8,0))
spawn_sm("L_Flat","S16K_Mesh_MousePad", gm("ball_mouse_pad"), (desk[0]+40, desk[1]+10, desk[2]+1), (0,10,0))
spawn_sm("L_Flat","S16K_Mesh_Mouse", gm("mouse_optical_black_silver"), (desk[0]+42, desk[1]+12, desk[2]+3), (0,20,0))
spk=gm("speakers_black_silver") or gm("pc_speakers_beige")
spawn_sm("L_Flat","S16K_Mesh_SpeakerL", spk, (desk[0]-58, desk[1]-8, desk[2]+1), (0,180,0))
spawn_sm("L_Flat","S16K_Mesh_SpeakerR", spk, (desk[0]+58, desk[1]-8, desk[2]+1), (0,180,0))
spawn_sm("L_Flat","S16K_Mesh_PowerStrip", gm("power_strip_tangled"), (desk[0]+40, desk[1]+28, desk[2]-1), (0,90,0))

beer=gm("beer_bottle_empty","glass") or gm("beer_bottle_empty")
beer2=gm("beer_bottle_empty_nolabel") or beer
beer_l=gm("beer_bottle_lying") or beer
soda=gm("soda_bottle_1l_zvezdochka","pet") or gm("soda_bottle_1l_zvezdochka")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_Desk_EmptyBeer") or lb.startswith("S16H_Desk_Soda") or re.search(r"Tangerine|Mandarin", lb, re.I):
        hide_named(a, "replaced_beer_or_tangerines")
for act,pat,mat in (
    (spawn_sm("L_Flat","S16K_Mesh_Beer0", beer, (desk[0]-40, desk[1]+18, desk[2]+1), (0,30,0)), r"beer_glass|glass", mi_beer),
    (spawn_sm("L_Flat","S16K_Mesh_Beer1", beer2, (desk[0]-25, desk[1]+20, desk[2]+1), (0,80,0)), r"beer_glass|glass", mi_beer),
    (spawn_sm("L_Flat","S16K_Mesh_Beer2", beer_l, (desk[0]+52, desk[1]+16, desk[2]+1), (0,120,0)), r"beer_glass|glass", mi_beer),
    (spawn_sm("L_Flat","S16K_Mesh_Soda", soda, (desk[0]+22, desk[1]+22, desk[2]+1), (0,40,0)), r"pet_clear|pet|soda_pet", mi_pet),
):
    if act and mat:
        res["glass"].append([act.get_actor_label(), assign_slot(act, pat, mat)])

ch_body=gm("chair_wooden_breakable","body") or gm("chair_wooden_breakable")
ch_leg=gm("chair_wooden_breakable","leg") or gm("weapon_chair_leg")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if re.search(r"Chair|S16H_Room_Chair", lb, re.I) and 450<=t.x<=850 and -4800<=t.y<=-4500 and not lb.startswith("S16K_"):
        hide_named(a, "replaced_chair")
spawn_sm("L_Flat","S16K_Mesh_Chair", ch_body, chair_pos, (0,180,0), collide=True)
if ch_leg:
    spawn_sm("L_Flat","S16K_Mesh_ChairLeg", ch_leg, (chair_pos[0]+48, chair_pos[1]-28, chair_pos[2]+10), (0,20,0), collide=True)

chand=gm("chandelier_5arm_white")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if (lb=="S16H_Room_CeilLamp" or re.search(r"CeilLamp|CeilingLamp|Chandelier", lb, re.I)) and "Light" not in lb and "LGT" not in lb and not lb.startswith("S16K_"):
        hide_named(a, "replaced_chandelier")
spawn_sm("L_Flat","S16K_Mesh_Chandelier", chand, (620,-4700,1088), (0,0,0))
if yell_mat:
    try:
        dec=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(620,-4700,1086), U.Rotator(-90,0,0))
        if dec:
            dec.set_actor_label("S16K_Mesh_CeilYellow"); dec.set_folder_path("Flat/Stage16K/Room"); dec.tags=[U.Name(TAG)]
            comps=dec.get_components_by_class(U.DecalComponent)
            if comps:
                comps[0].set_decal_material(yell_mat)
                try: comps[0].set_editor_property("decal_size", U.Vector(8,70,70))
                except Exception: pass
            res["placed"].append(["ceil_yellowing"])
    except Exception as ex:
        L("yell "+str(ex))

sb=gm("sideboard_walnut_soviet")
dresser=None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (350<=t.x<=950 and -5200<=t.y<=-4400 and 700<=t.z<=950): continue
    if re.search(r"Dresser|Комод|Komod|Sideboard|Буфет|F8_.*Dresser|Stenka|Пенал|Cupboard", lb, re.I):
        dresser=a; hide_named(a, "replaced_dresser"); break
if sb:
    if dresser:
        t=dresser.get_actor_location(); r=dresser.get_actor_rotation()
        spawn_sm("L_Flat","S16K_Mesh_Sideboard", sb, (t.x,t.y,t.z), (0,r.yaw,0), collide=True)
    else:
        spawn_sm("L_Flat","S16K_Mesh_Sideboard", sb, (820,-4870,750), (0,0,0), collide=True)

rack=gm("coat_rack_jackets_cap")
mirror=gm("hallway_mirror","frame") or gm("hallway_mirror")
clock_body=gm("wall_clock_mayak","body") or gm("wall_clock_mayak")
clock_h=gm("wall_clock_mayak","hour")
clock_m=gm("wall_clock_mayak","minute")
clock_s=gm("wall_clock_mayak","second")
hall_clock_loc=None; boot_loc=None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if lb=="S16J_Hall_Clock" or re.search(r"Hall_Clock", lb, re.I):
        hall_clock_loc=(t.x,t.y,t.z); hide_named(a, "replaced_clock")
    if re.search(r"Boot|RubberBoot|Сапог|F8_Hall.*Boot", lb, re.I):
        boot_loc=(t.x,t.y,t.z); hide_named(a, "replaced_boots")
spawn_sm("L_Flat","S16K_Mesh_CoatRack", rack, (480,-4780,750), (0,90,0), collide=True)
spawn_sm("L_Flat","S16K_Mesh_HallMirror", mirror, (640,-4780,790), (0,-90,0))
clkp=hall_clock_loc or (560,-4770,900)
spawn_sm("L_Flat","S16K_Mesh_ClockBody", clock_body, clkp, (0,0,0))
if clock_h: spawn_sm("L_Flat","S16K_Mesh_ClockHour", clock_h, clkp, (0,-60,0))
if clock_m: spawn_sm("L_Flat","S16K_Mesh_ClockMin", clock_m, clkp, (0,50,0))
if clock_s: spawn_sm("L_Flat","S16K_Mesh_ClockSec", clock_s, clkp, (0,180,0))
bp=boot_loc or (520,-4760,750)
spawn_sm("L_Flat","S16K_Mesh_Sneaker1", gm("sneakers_black_canvas"), (bp[0], bp[1], 750), (0,20,0))
spawn_sm("L_Flat","S16K_Mesh_Sneaker2", gm("sneakers_grey_red_running"), (bp[0]+28, bp[1]+8, 750), (0,40,0))
spawn_sm("L_Flat","S16K_Mesh_Sneaker3", gm("sneakers_white_grey"), (bp[0]+14, bp[1]-16, 750), (0,-15,0))

corn=gm("cornice_polystyrene_2m"); skirt=gm("skirting_wood_2m")
runs=[(450,-4880,1080,0),(650,-4880,1080,0),(450,-4535,1080,0),(650,-4535,1080,0),
      (400,-4680,1080,90),(400,-4880,1080,90),(900,-4680,1080,90),(900,-4880,1080,90)]
for i,r in enumerate(runs):
    spawn_sm("L_Flat","S16K_Cornice_%d"%i, corn, (r[0],r[1],r[2]), (0,r[3],0), folder="Flat/Stage16K/Trim")
    spawn_sm("L_Flat","S16K_Skirting_%d"%i, skirt, (r[0],r[1],750), (0,r[3],0), folder="Flat/Stage16K/Trim")

# wallpaper / ceiling
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (300<=t.x<=1000 and -5250<=t.y<=-4400 and 680<=t.z<=1200): continue
    is_ceil=bool(re.search(r"Ceiling|Ceil", lb, re.I))
    is_wall=bool(re.search(r"Wall|Plain|RoomWall|F8_.*Wall", lb, re.I)) and not re.search(r"Window|Glass|Door|Floor|Curtain|Trim|Skirting|Cornice", lb, re.I)
    is_hall=bool(re.search(r"Hall", lb, re.I))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if is_ceil and ceil_tile:
                c.set_material(0, ceil_tile); res["placed"].append(["ceil_mat", lb])
            elif is_wall and is_hall and wp_green:
                c.set_material(0, wp_green); res["placed"].append(["wp_hall", lb])
            elif is_wall and wp_beige:
                c.set_material(0, wp_beige); res["placed"].append(["wp_room", lb])
        except Exception: pass

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"Polus|ПОЛЮС|Poster_Polus|S16H_Poster", lb, re.I):
        hide_named(a, "replaced_polus")
plane=EAL.load_asset("/Engine/BasicShapes/Plane")
spots=[(580,-4874,880,0),(640,-4874,900,0),(700,-4874,860,0),(780,-4700,900,-90),(500,-4700,920,90)]
for i,sp in enumerate(spots):
    mat=poster_mis[i] if i<len(poster_mis) else (poster_mis[-1] if poster_mis else None)
    a=spawn_sm("L_Flat","S16K_Poster_%02d"%i, plane, (sp[0],sp[1],sp[2]), (0,sp[3],90), scale=(0.01,1.02,0.76), folder="Flat/Stage16K/Posters")
    if a and mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_material(0, mat); c.set_cast_shadow(False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass

# extra clutter
for key, lab, loc, yaw in [
    ("ashtray_glass_butts","Ashtray",(desk[0]+8,desk[1]+16,desk[2]+1),10),
    ("mug_enamel_flowers","Mug",(desk[0]-8,desk[1]+20,desk[2]+1),40),
    ("phone_candybar","Phone",(desk[0]+18,desk[1]+8,desk[2]+1),-20),
    ("crumpled_papers","Papers",(desk[0]-50,desk[1]+12,desk[2]+1),70),
    ("cdplayer_cassettes","CDs",(620,-4860,820),0),
    ("books_stack","Books",(640,-4860,820),10),
    ("jewel_case_stack","Jewels",(660,-4860,820),0),
    ("fairy_lights_garland","Garland",(desk[0], desk[1]-18, desk[2]+50),0),
]:
    m=gm(key)
    if m: spawn_sm("L_Flat","S16K_Mesh_"+lab, m, loc, (0,yaw,0))

# podyezd replace / spawn
def place_pod(level):
    try: U.EditorLevelLibrary.set_current_level_by_name(level)
    except Exception: return
    mbox=gp("mailbox_grey_3x4"); pan=gp("epanel_grey_conduits"); meter=gp("meterbox_window")
    found_m=found_p=False
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""; t=a.get_actor_location()
        names=[]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                if c.static_mesh: names.append(c.static_mesh.get_name())
            except Exception: pass
        joined=lb+" "+" ".join(names)
        if mbox and re.search(r"Mailbox|Postbox|Ящик|MailBox|S16H_Mailbox", joined, re.I):
            t=a.get_actor_location(); r=a.get_actor_rotation()
            hide_named(a, "replaced_mailbox")
            spawn_sm(level,"S16K_PodProp_Mailbox", mbox, (t.x,t.y,t.z), (r.pitch,r.yaw,r.roll), collide=True, folder="Yard/Stage16K/Podyezd")
            found_m=True
        if pan and re.search(r"Electric|Panel|Щит|ShieldBox|Fuse|Switchboard|S16H_ElecPanel|Meter", joined, re.I):
            t=a.get_actor_location(); r=a.get_actor_rotation()
            hide_named(a, "replaced_panel")
            spawn_sm(level,"S16K_PodProp_EPanel", pan, (t.x,t.y,t.z), (r.pitch,r.yaw,r.roll), collide=True, folder="Yard/Stage16K/Podyezd")
            found_p=True
    if not found_m and mbox:
        spawn_sm(level,"S16K_PodProp_Mailbox", mbox, (470,-4490,110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")
    if not found_p and pan:
        spawn_sm(level,"S16K_PodProp_EPanel", pan, (400,-4490,110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")
    if meter:
        spawn_sm(level,"S16K_PodProp_Meter", meter, (430,-4490,110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")

place_pod("L_Flat")
place_pod("L_Courtyard")

# a few already-imported podyezd decals
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
for i,(n,loc,yaw) in enumerate([
    ("marker_elektrik_tel",(470,-4498,160),90),
    ("leak_streaks_water",(500,-4498,200),90),
    ("chalk_zdes_byl_vasya",(440,-4498,140),90),
    ("grime_hand_smudges",(510,-4580,200),0),
]):
    t=load_tex(PODDEC_DEST, n)
    mat=make_decal_mat("MI_S16K_Pod_"+n, t)
    if not mat: continue
    try:
        dec=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(*loc), U.Rotator(0,yaw,0))
        if not dec: continue
        dec.set_actor_label("S16K_PodDecal_"+n); dec.set_folder_path("Yard/Stage16K/PodyezdDecals"); dec.tags=[U.Name(TAG)]
        comps=dec.get_components_by_class(U.DecalComponent)
        if comps:
            comps[0].set_decal_material(mat)
            try: comps[0].set_editor_property("decal_size", U.Vector(6,50,50))
            except Exception: pass
        res["placed"].append(["pod_decal", n])
    except Exception as ex:
        L("poddec "+n+" "+str(ex))

S.save()
open(os.path.join(OUT,"s16k_meshy_place.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE placed=%d hidden=%d glass=%s lcd=%s"%(len(res["placed"]),len(res["hidden"]),res["glass"],res["lcd"]))
print("OK")
