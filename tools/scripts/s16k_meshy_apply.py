# -*- coding: utf-8 -*-
"""s16k: import Meshy/Blender room+podyezd props, textures, posters, decals; place per t83u.
Hide/replace named only. Translucent MIs for glass/PET. LCD M_Screen gets Matrix if found.
Units: source metres -> UE cm (x100 if import stays in metres)."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
AT=U.AssetToolsHelpers.get_asset_tools(); EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
rnd=random.Random(83)
res={"log":[],"imported":[],"placed":[],"hidden":[],"mats":[],"skipped":[],"glass":[],"lcd":[],"scale":{}}
def L(s):
    res["log"].append(s); U.log("DVOR_S16KM "+s)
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
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_visibility(False); c.set_hidden_in_game(True, True)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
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
MULTI=set("lcd_monitor_17_novax wall_clock_mayak hallway_mirror chair_wooden_breakable chair_broken_no_leg beer_bottle_empty beer_bottle_empty_nolabel beer_bottle_full beer_bottle_lying beer_bottle_lying_butt soda_bottle_1l_zvezdochka".split())

def ensure_dir(p):
    if not EAL.does_directory_exist(p):
        EAL.make_directory(p)

def find_imported_meshes(dest, needle):
    out=[]
    if not EAL.does_directory_exist(dest):
        return out
    nl=needle.lower()
    for p in EAL.list_assets(dest, True, False):
        a=EAL.load_asset(p)
        if isinstance(a, U.StaticMesh) and nl in p.lower():
            out.append(a)
    return out

def mesh_extent(m):
    try:
        b=m.get_bounding_box(); e=b.max-b.min
        return max(abs(e.x), abs(e.y), abs(e.z))
    except Exception:
        try:
            o,e=m.get_bounds()
            return max(abs(e.x), abs(e.y), abs(e.z))*2
        except Exception:
            return 0.0

def import_scale_flag(m):
    ext=mesh_extent(m)
    # metre-scale imports have extents of ~0.1-2; cm-scale 10-200
    need=100.0 if 0 < ext < 8.0 else 1.0
    res["scale"][m.get_name()]=[round(ext,3), need]
    return need

def import_file(src, dest, name, combine=True):
    """Import glb/fbx. Return list of StaticMesh."""
    existing=find_imported_meshes(dest, name)
    if existing:
        res["skipped"].append(name)
        return existing
    if not os.path.isfile(src):
        L("MISSING "+src); return []
    ensure_dir(dest)
    t=U.AssetImportTask()
    t.filename=src.replace("\\","/")
    t.destination_path=dest
    t.destination_name="SM_"+name
    t.automated=True
    t.replace_existing=True
    t.save=True
    ext=src.lower().rsplit(".",1)[-1]
    if ext=="fbx":
        try:
            o=U.FbxImportUI()
            o.import_mesh=True; o.import_as_skeletal=False
            o.import_materials=True; o.import_textures=True
            o.import_animations=False
            o.mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH
            try:
                o.static_mesh_import_data.combine_meshes=bool(combine)
                o.static_mesh_import_data.auto_generate_collision=True
                o.static_mesh_import_data.import_uniform_scale=100.0
                o.static_mesh_import_data.convert_scene=True
                o.static_mesh_import_data.convert_scene_unit=True
            except Exception as ex:
                L("fbx_opts "+str(ex))
            t.options=o
        except Exception as ex:
            L("fbx_ui "+str(ex))
    else:
        # glb / gltf via Interchange if available
        try:
            pipe=U.InterchangeGenericAssetsPipeline()
            try:
                pipe.set_editor_property("use_source_name_for_asset", True)
            except Exception: pass
            try:
                mp=pipe.get_editor_property("mesh_pipeline")
                if mp:
                    try: mp.set_editor_property("combine_static_meshes", bool(combine))
                    except Exception: pass
                    try: mp.set_editor_property("import_uniform_scale", 100.0)
                    except Exception: pass
            except Exception: pass
            try:
                cp=pipe.get_editor_property("common_meshes_properties")
                if cp:
                    try: cp.set_editor_property("import_uniform_scale", 100.0)
                    except Exception: pass
            except Exception: pass
            t.options=pipe
        except Exception as ex:
            L("ix_pipe "+name+" "+str(ex))
    try:
        AT.import_asset_tasks([t])
    except Exception as ex:
        L("imp_ex %s %s"%(name,ex)); return []
    meshes=find_imported_meshes(dest, name)
    # also check imported_object_paths
    try:
        for p in list(t.imported_object_paths or []):
            a=EAL.load_asset(p)
            if isinstance(a, U.StaticMesh) and a not in meshes:
                meshes.append(a)
    except Exception:
        pass
    if meshes:
        res["imported"].append([name, [m.get_name() for m in meshes]])
        L("imported %s n=%d"%(name,len(meshes)))
    else:
        L("IMPORT_FAIL "+name+" from "+src)
    return meshes

def import_tex(src, dest, name, srgb=True, normal=False):
    path=dest+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not os.path.isfile(src):
        return None
    ensure_dir(dest)
    t=U.AssetImportTask(); t.filename=src.replace("\\","/")
    t.destination_path=dest; t.destination_name=name
    t.automated=True; t.replace_existing=True; t.save=True
    try:
        AT.import_asset_tasks([t])
    except Exception as ex:
        L("tex "+name+" "+str(ex)); return None
    tex=EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if tex:
        try: tex.set_editor_property("srgb", bool(srgb) and not normal)
        except Exception: pass
        if normal:
            try: tex.set_editor_property("compression_settings", U.TextureCompressionSettings.TC_NORMALMAP)
            except Exception: pass
        try: EAL.save_asset(path)
        except Exception: pass
        res["imported"].append(["tex", name])
    return tex

def make_pbr(name, bc, nrm=None, rough=None):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    try:
        mat=AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    except Exception as ex:
        L("mat_create "+name+" "+str(ex)); return None
    try:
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
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
    except Exception as ex:
        L("mat_wire "+name+" "+str(ex))
    return mat

def make_translucent(name, color, opacity, parent=None):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    if parent:
        try:
            inst=AT.create_asset(name, MAT_DEST, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(inst, parent)
            try: MEL.set_material_instance_vector_parameter_value(inst, "Color", color)
            except Exception: pass
            try: MEL.set_material_instance_vector_parameter_value(inst, "BaseColor", color)
            except Exception: pass
            EAL.save_asset(path)
            res["mats"].append(name)
            return inst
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
        except Exception:
            try: op.r=float(opacity)
            except Exception: pass
        MEL.connect_material_property(op, "", U.MaterialProperty.MP_OPACITY)
        # slight roughness
        rg=MEL.create_material_expression(mat, U.MaterialExpressionConstant, -250, 280)
        try: rg.set_editor_property("r", 0.12)
        except Exception: pass
        MEL.connect_material_property(rg, "", U.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
        return mat
    except Exception as ex:
        L("tr_mat "+name+" "+str(ex)); return None

def make_decal_mat(name, tex):
    path=MAT_DEST+"/"+name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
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
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
        return mat
    except Exception as ex:
        L("decal_mat "+name+" "+str(ex)); return None

def pick_mesh(meshes, prefer_sub=None):
    if not meshes: return None
    if prefer_sub:
        for m in meshes:
            if prefer_sub.lower() in m.get_name().lower():
                return m
    # prefer combined / body over tiny parts
    meshes=sorted(meshes, key=lambda m: -mesh_extent(m))
    return meshes[0]

def spawn_sm(level, name, mesh, loc, rot=(0,0,0), scale=None, folder="Flat/Stage16K/Room", collide=False):
    if not mesh: return None
    try:
        U.EditorLevelLibrary.set_current_level_by_name(level)
    except Exception: pass
    sc=scale
    if sc is None:
        f=import_scale_flag(mesh)
        sc=(f,f,f)
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(rot[0],rot[1],rot[2]))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path(folder)
    a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(sc[0],sc[1],sc[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(mesh)
            c.set_cast_shadow(True)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY if collide else U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    res["placed"].append([name, round(loc[0]), round(loc[1]), round(loc[2]), mesh.get_name()])
    return a

def assign_slot_by_name(actor, substr, material):
    if not actor or not material: return 0
    n=0
    for c in actor.get_components_by_class(U.StaticMeshComponent):
        try:
            sm=c.static_mesh
            nslots=c.get_num_materials()
            for i in range(nslots):
                slot=""
                try:
                    # UE5.8
                    names=sm.get_material_slot_names() if sm else []
                    if names and i<len(names): slot=str(names[i])
                except Exception:
                    pass
                m=c.get_material(i); mn=m.get_name() if m else ""
                if re.search(substr, slot+" "+mn, re.I) or (substr.lower() in (sm.get_name() if sm else "").lower() and nslots==1):
                    c.set_material(i, material); n+=1
        except Exception: pass
    return n

# ===================== LOAD =====================
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
try: U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
except Exception: pass
S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007",
        "/Game/Dvor2007/ThirdParty/Meshy","/Game/SovietKitchen","/Engine/BasicShapes")

# ---------- import Meshy room glb (no previews) ----------
room_root=r"D:\asset\meshy\room_props"
meshes={}  # name -> [StaticMesh]
if os.path.isdir(room_root):
    for name in os.listdir(room_root):
        d=os.path.join(room_root, name)
        if not os.path.isdir(d) or name.startswith("_"): continue
        glb=os.path.join(d, name+".glb")
        if os.path.isfile(glb):
            meshes[name]=import_file(glb, ROOM_DEST+"/"+name, name, combine=True)

# blender: prefer fbx if exists else glb; no combine for multi-part
blend=os.path.join(room_root, "_blender")
if os.path.isdir(blend):
    for name in os.listdir(blend):
        d=os.path.join(blend, name)
        if not os.path.isdir(d) or name.startswith("_"): continue
        src=os.path.join(d, name+".fbx")
        if not os.path.isfile(src):
            src=os.path.join(d, name+".glb")
        if os.path.isfile(src):
            meshes[name]=import_file(src, ROOM_DEST+"/"+name, name, combine=(name not in MULTI))

# podyezd meshy glb
pod_root=r"D:\asset\meshy\podyezd_props"
pod_meshes={}
if os.path.isdir(pod_root):
    for name in os.listdir(pod_root):
        d=os.path.join(pod_root, name)
        if not os.path.isdir(d): continue
        glb=os.path.join(d, name+".glb")
        if os.path.isfile(glb):
            pod_meshes[name]=import_file(glb, POD_DEST+"/"+name, name, combine=True)

# textures (maps only)
tex={}
tex_root=r"D:\asset\textures\room"
sets=[
    ("wp_beige_vinyl_geo", True),
    ("wp_green_stripes", True),
    ("wp_blue_floral", True),
    ("ceiling_whitewash_cracks", True),
    ("ceiling_polystyrene_tiles", True),
]
if os.path.isdir(tex_root):
    for setname,_ in sets:
        sd=os.path.join(tex_root, setname)
        if not os.path.isdir(sd): continue
        bc=import_tex(os.path.join(sd, setname+"_basecolor.png"), TEX_DEST, setname+"_basecolor", srgb=True)
        nrm=import_tex(os.path.join(sd, setname+"_normal_dx.png"), TEX_DEST, setname+"_normal_dx", srgb=False, normal=True)
        rg=import_tex(os.path.join(sd, setname+"_roughness.png"), TEX_DEST, setname+"_roughness", srgb=False)
        tex[setname]=(bc,nrm,rg)
    ysrc=os.path.join(tex_root, "decals", "decal_ceiling_lamp_yellowing.png")
    tex["yellowing"]=import_tex(ysrc, TEX_DEST, "decal_ceiling_lamp_yellowing", srgb=True)

# posters 11-15
poster_tex=[]
pdir=r"D:\asset\decals\posters"
for fn in ["poster_11_game6.png","poster_12_game7.png","poster_13_char3.png","poster_14_rap3.png","poster_15_band4.png"]:
    t=import_tex(os.path.join(pdir, fn), POSTER_DEST, os.path.splitext(fn)[0], srgb=True)
    if t: poster_tex.append((fn,t))

# podyezd decals (skip normals first, sheet, generator)
pod_decals=[]
ddir=r"D:\asset\decals\podyezd"
if os.path.isdir(ddir):
    for fn in os.listdir(ddir):
        low=fn.lower()
        if not low.endswith(".png"): continue
        if "sheet" in low or "normal" in low: continue
        t=import_tex(os.path.join(ddir, fn), PODDEC_DEST, os.path.splitext(fn)[0], srgb=True)
        if t: pod_decals.append((os.path.splitext(fn)[0], t))

S.index("/Game/Dvor2007/ThirdParty/Meshy","/Game/Dvor2007/Textures/Room","/Game/Dvor2007/Decals",
        "/Game/Dvor2007/Materials","/Game/PostSovietWorld/Material")

# ---------- materials ----------
wp_beige=make_pbr("M_S16K_WpBeige", *(tex.get("wp_beige_vinyl_geo") or (None,None,None))) if tex.get("wp_beige_vinyl_geo") else None
wp_green=make_pbr("M_S16K_WpGreen", *(tex.get("wp_green_stripes") or (None,None,None))) if tex.get("wp_green_stripes") else None
wp_blue=make_pbr("M_S16K_WpBlueFloral", *(tex.get("wp_blue_floral") or (None,None,None))) if tex.get("wp_blue_floral") else None
ceil_wash=make_pbr("M_S16K_CeilWhitewash", *(tex.get("ceiling_whitewash_cracks") or (None,None,None))) if tex.get("ceiling_whitewash_cracks") else None
ceil_tile=make_pbr("M_S16K_CeilTiles", *(tex.get("ceiling_polystyrene_tiles") or (None,None,None))) if tex.get("ceiling_polystyrene_tiles") else None

glass_parent=None
for n in ["M_Dvor_Glass","MI_Glass_BottleNeck","MI_Glass_FridgeGlass"]:
    if n in S._IDX:
        try: glass_parent=U.load_asset(S._IDX[n]); break
        except Exception: pass
mi_beer=make_translucent("MI_S16K_BeerGlass", U.LinearColor(0.22,0.10,0.04,1), 0.22, glass_parent)
mi_pet=make_translucent("MI_S16K_PET", U.LinearColor(0.85,0.92,0.9,1), 0.12, glass_parent)
mi_mirror=None
# poster MIs
poster_mis=[]
for fn,t in poster_tex:
    mi=make_decal_mat("MI_S16K_"+os.path.splitext(fn)[0], t)
    # also a regular opaque for plane posters
    if mi: poster_mis.append(mi)
    else:
        pbr=make_pbr("M_S16K_"+os.path.splitext(fn)[0], t, None, None)
        if pbr: poster_mis.append(pbr)
yell_mat=None
if tex.get("yellowing"):
    yell_mat=make_decal_mat("MI_S16K_CeilYellowing", tex["yellowing"])

# Matrix screen material
matrix=None
for n in ["MI_MatrixScreen","M_MatrixScreen","MI_PC_Screen","MI_MonitorScreen","MI_Matrix","M_Matrix"]:
    if n in S._IDX:
        try: matrix=U.load_asset(S._IDX[n]); L("matrix="+n); break
        except Exception: pass
if matrix is None:
    for k,v in S._IDX.items():
        if re.search(r"Matrix", k, re.I) and (k.startswith("MI_") or k.startswith("M_")):
            try: matrix=U.load_asset(v); L("matrix_fuzzy="+k); break
            except Exception: pass

L("import_done meshes=%d pod=%d posters=%d poddec=%d mats=%d"%(
    sum(1 for v in meshes.values() if v), sum(1 for v in pod_meshes.values() if v),
    len(poster_tex), len(pod_decals), len(res["mats"])))

# ===================== PLACE: L_Flat =====================
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")

# clear prior s16k meshy placed actors only
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16K_Mesh_") or lb.startswith("S16K_Poster_") or lb.startswith("S16K_PodProp_") or lb.startswith("S16K_PodDecal_") or lb.startswith("S16K_Cornice_") or lb.startswith("S16K_Skirting_"):
        S.EAS.destroy_actor(a)

desk=(720.0,-4555.0,758.0)
chair_pos=(700.0,-4620.0,750.0)

def get_meshes(name):
    return meshes.get(name) or find_imported_meshes(ROOM_DEST, name)

# hide CRT / old screen plane (keep plane if no matrix transferred — hide after LCD placed)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S16H_Desk_CRT","S16H_Desk_ScreenPanel") or re.search(r"CRT_Monitor|DeskCRT", lb):
        hide_named(a, "replaced_by_lcd")

# LCD + Matrix
lcd_all=get_meshes("lcd_monitor_17_novax")
lcd_body=pick_mesh(lcd_all, "body") or pick_mesh(lcd_all, "lcd_monitor") or pick_mesh(lcd_all)
lcd_scr=pick_mesh(lcd_all, "screen")
# if only combined mesh, body==largest
a_lcd=spawn_sm("L_Flat", "S16K_Mesh_LCD", lcd_body, (desk[0], desk[1]-14, desk[2]+1), (0,180,0), collide=True)
if a_lcd and matrix:
    n=assign_slot_by_name(a_lcd, r"M_Screen|Screen|lcd_screen", matrix)
    res["lcd"].append(["matrix_slots", n])
    if n==0 and lcd_scr and lcd_scr is not lcd_body:
        a_s=spawn_sm("L_Flat", "S16K_Mesh_LCDScreen", lcd_scr, (desk[0], desk[1]-14, desk[2]+1), (0,180,0))
        if a_s:
            assign_slot_by_name(a_s, r"M_Screen|Screen|.", matrix)
            res["lcd"].append(["screen_mesh"])
    L("lcd_matrix_slots=%s"%res["lcd"])
elif a_lcd:
    L("lcd_placed_no_matrix")

# PC tower on floor left of desk
tw=pick_mesh(get_meshes("pc_tower_atx_black_silver"))
spawn_sm("L_Flat", "S16K_Mesh_PCTower", tw, (desk[0]-90, desk[1]+10, 750), (0,90,0), collide=True)

# desk lamp — swap existing or spawn
lamp=pick_mesh(get_meshes("desk_lamp_soviet_green"))
lamp_actors=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"DeskLamp$|S16H_Desk_Lamp|Lamp_Desk", lb) and "LGT" not in lb:
        lamp_actors.append(a)
if lamp and lamp_actors:
    a=lamp_actors[0]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try: c.set_static_mesh(lamp); c.set_visibility(True); c.set_hidden_in_game(False, True)
        except Exception: pass
    try: a.set_actor_hidden_in_game(False)
    except Exception: pass
    res["placed"].append(["swap_desklamp", a.get_actor_label()])
elif lamp:
    spawn_sm("L_Flat", "S16K_Mesh_DeskLamp", lamp, (desk[0]+50, desk[1]-20, desk[2]+1), (0,200,0), collide=True)

# keyboard, mouse, speakers, pad, power strip — unhide/replace proxies
kb=pick_mesh(get_meshes("keyboard_ps2_black"))
ms=pick_mesh(get_meshes("mouse_optical_black_silver"))
spk=pick_mesh(get_meshes("speakers_black_silver")) or pick_mesh(get_meshes("pc_speakers_beige"))
pad=pick_mesh(get_meshes("ball_mouse_pad"))
pst=pick_mesh(get_meshes("power_strip_tangled"))
# hide cube proxies
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_Desk_Keyboard") or lb.startswith("S16H_Desk_Mouse") or lb.startswith("S16H_Desk_Speaker") or lb.startswith("S16H_Desk_PowerStrip") or lb.startswith("S16H_Desk_Cable"):
        hide_named(a, "replaced_desk_proxy")
spawn_sm("L_Flat", "S16K_Mesh_Keyboard", kb, (desk[0]-10, desk[1]+8, desk[2]+1), (0,8,0))
if pad:
    spawn_sm("L_Flat", "S16K_Mesh_MousePad", pad, (desk[0]+40, desk[1]+10, desk[2]+1), (0,10,0))
spawn_sm("L_Flat", "S16K_Mesh_Mouse", ms, (desk[0]+42, desk[1]+12, desk[2]+3), (0,20,0))
spawn_sm("L_Flat", "S16K_Mesh_SpeakerL", spk, (desk[0]-58, desk[1]-8, desk[2]+1), (0,180,0))
spawn_sm("L_Flat", "S16K_Mesh_SpeakerR", spk, (desk[0]+58, desk[1]-8, desk[2]+1), (0,180,0))
spawn_sm("L_Flat", "S16K_Mesh_PowerStrip", pst, (desk[0]+40, desk[1]+28, desk[2]-1), (0,90,0))

# empty beers (not tangerines) + soda
beer=pick_mesh(get_meshes("beer_bottle_empty"), "glass") or pick_mesh(get_meshes("beer_bottle_empty"))
beer2=pick_mesh(get_meshes("beer_bottle_empty_nolabel")) or beer
beer_lying=pick_mesh(get_meshes("beer_bottle_lying")) or beer
soda=pick_mesh(get_meshes("soda_bottle_1l_zvezdochka"))
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_Desk_EmptyBeer") or lb.startswith("S16H_Desk_Soda") or re.search(r"Tangerine|Mandarin", lb, re.I):
        hide_named(a, "replaced_beer_or_tangerines")
ba=spawn_sm("L_Flat", "S16K_Mesh_Beer0", beer, (desk[0]-40, desk[1]+18, desk[2]+1), (0,30,0))
bb=spawn_sm("L_Flat", "S16K_Mesh_Beer1", beer2, (desk[0]-25, desk[1]+20, desk[2]+1), (0,80,0))
bc=spawn_sm("L_Flat", "S16K_Mesh_Beer2", beer_lying, (desk[0]+52, desk[1]+16, desk[2]+1), (0,120,0))
sd=spawn_sm("L_Flat", "S16K_Mesh_Soda", soda, (desk[0]+22, desk[1]+22, desk[2]+1), (0,40,0))
for act, pat, mat in ((ba, r"beer_glass|glass", mi_beer),(bb, r"beer_glass|glass", mi_beer),(bc, r"beer_glass|glass", mi_beer),(sd, r"pet_clear|pet|soda_pet", mi_pet)):
    if act and mat:
        n=assign_slot_by_name(act, pat, mat)
        res["glass"].append([act.get_actor_label(), n])

# chair + separate leg (keep clearance)
ch_body=pick_mesh(get_meshes("chair_wooden_breakable"), "body") or pick_mesh(get_meshes("chair_wooden_breakable"))
ch_leg=pick_mesh(get_meshes("chair_wooden_breakable"), "leg") or pick_mesh(get_meshes("weapon_chair_leg"))
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if re.search(r"Chair|S16H_Room_Chair", lb, re.I) and 450<=t.x<=850 and -4800<=t.y<=-4500:
        if not lb.startswith("S16K_"):
            hide_named(a, "replaced_chair")
spawn_sm("L_Flat", "S16K_Mesh_Chair", ch_body, chair_pos, (0,180,0), collide=True)
if ch_leg:
    spawn_sm("L_Flat", "S16K_Mesh_ChairLeg", ch_leg, (chair_pos[0]+48, chair_pos[1]-28, chair_pos[2]+10), (0,20,0), collide=True)

# chandelier 5-arm, TOP pivot at ceiling
chand=pick_mesh(get_meshes("chandelier_5arm_white"))
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb in ("S16H_Room_CeilLamp",) or re.search(r"CeilLamp|CeilingLamp|Chandelier", lb, re.I):
        if not lb.startswith("S16K_") and "Light" not in lb and "LGT" not in lb:
            hide_named(a, "replaced_chandelier")
# ceiling ~1088; top pivot
spawn_sm("L_Flat", "S16K_Mesh_Chandelier", chand, (620, -4700, 1088), (0,0,0), collide=False)
# yellowing decal under lamp
if yell_mat:
    try:
        dec=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(620, -4700, 1086), U.Rotator(-90,0,0))
        if dec:
            dec.set_actor_label("S16K_Mesh_CeilYellow"); dec.set_folder_path("Flat/Stage16K/Room")
            dec.tags=[U.Name(TAG)]
            try:
                dc=dec.get_decal() if hasattr(dec,"get_decal") else None
                if dc is None:
                    comps=dec.get_components_by_class(U.DecalComponent)
                    dc=comps[0] if comps else None
                if dc:
                    dc.set_decal_material(yell_mat)
                    try: dc.set_editor_property("decal_size", U.Vector(8, 70, 70))
                    except Exception:
                        try: dc.decal_size=U.Vector(8,70,70)
                        except Exception: pass
            except Exception as ex:
                L("yell_decal "+str(ex))
            res["placed"].append(["ceil_yellowing"])
    except Exception as ex:
        L("yell "+str(ex))

# sideboard replaces peeling dresser
sb=pick_mesh(get_meshes("sideboard_walnut_soviet"))
dresser=None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (350<=t.x<=950 and -5200<=t.y<=-4400 and 700<=t.z<=950): continue
    if re.search(r"Dresser|Комод|Komod|Sideboard|Буфет|PechkaDresser|F8_.*Dresser|Stenka|Пенал|Cupboard", lb, re.I):
        dresser=a
        hide_named(a, "replaced_dresser")
        break
if sb:
    if dresser:
        t=dresser.get_actor_location(); r=dresser.get_actor_rotation()
        # wall-back pivot: keep location, yaw so -Y (asset front) faces into room
        spawn_sm("L_Flat", "S16K_Mesh_Sideboard", sb, (t.x,t.y,t.z), (0,r.yaw,0), collide=True)
    else:
        # south wall fallback
        spawn_sm("L_Flat", "S16K_Mesh_Sideboard", sb, (820, -4870, 750), (0,0,0), collide=True)

# coat rack + hallway mirror + clock + sneakers in hall
rack=pick_mesh(get_meshes("coat_rack_jackets_cap"))
mirror=pick_mesh(get_meshes("hallway_mirror"), "frame") or pick_mesh(get_meshes("hallway_mirror"))
mirror_g=pick_mesh(get_meshes("hallway_mirror"), "glass")
clock_body=pick_mesh(get_meshes("wall_clock_mayak"), "body") or pick_mesh(get_meshes("wall_clock_mayak"))
clock_h=pick_mesh(get_meshes("wall_clock_mayak"), "hour")
clock_m=pick_mesh(get_meshes("wall_clock_mayak"), "minute")
clock_s=pick_mesh(get_meshes("wall_clock_mayak"), "second")
sn1=pick_mesh(get_meshes("sneakers_black_canvas"))
sn2=pick_mesh(get_meshes("sneakers_grey_red_running"))
sn3=pick_mesh(get_meshes("sneakers_white_grey"))

hall_clock_loc=None; boot_loc=None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if lb=="S16J_Hall_Clock" or re.search(r"Hall_Clock|broken_clock", lb, re.I):
        hall_clock_loc=(t.x,t.y,t.z); hide_named(a, "replaced_clock")
    if re.search(r"Boot|RubberBoot|Сапог|F8_Hall.*Boot", lb, re.I):
        boot_loc=(t.x,t.y,t.z); hide_named(a, "replaced_boots")

# hallway approx 560,-4790,770 — put rack on a wall, mirror opposite, clock above
spawn_sm("L_Flat", "S16K_Mesh_CoatRack", rack, (480, -4780, 750), (0,90,0), collide=True)
spawn_sm("L_Flat", "S16K_Mesh_HallMirror", mirror, (640, -4780, 790), (0,-90,0), collide=False)
clkp=hall_clock_loc or (560, -4770, 900)
spawn_sm("L_Flat", "S16K_Mesh_ClockBody", clock_body, clkp, (0,0,0))
# hands share pivot at dial centre; slight 10:10
if clock_h: spawn_sm("L_Flat", "S16K_Mesh_ClockHour", clock_h, clkp, (0, -60, 0))  # Blender Y = UE? try roll/yaw
if clock_m: spawn_sm("L_Flat", "S16K_Mesh_ClockMin", clock_m, clkp, (0, 50, 0))
if clock_s: spawn_sm("L_Flat", "S16K_Mesh_ClockSec", clock_s, clkp, (0, 180, 0))
bp=boot_loc or (520, -4760, 750)
spawn_sm("L_Flat", "S16K_Mesh_Sneaker1", sn1, (bp[0], bp[1], 750), (0,20,0))
spawn_sm("L_Flat", "S16K_Mesh_Sneaker2", sn2, (bp[0]+28, bp[1]+8, 750), (0,40,0))
spawn_sm("L_Flat", "S16K_Mesh_Sneaker3", sn3, (bp[0]+14, bp[1]-16, 750), (0,-15,0))

# cornice / skirting 2m runs along room edges. origin at corner, +X.
corn=pick_mesh(get_meshes("cornice_polystyrene_2m"))
skirt=pick_mesh(get_meshes("skirting_wood_2m"))
# rough room rectangle
# along Y=-4880 (south) and Y=-4520 (north/window), X=400..900; and sides
runs=[
    # (x,y,z,yaw) yaw 0 = +X
    (450, -4880, 1080, 0),(650, -4880, 1080, 0),
    (450, -4535, 1080, 0),(650, -4535, 1080, 0),
    (400, -4680, 1080, 90),(400, -4880, 1080, 90),
    (900, -4680, 1080, 90),(900, -4880, 1080, 90),
]
for i,r in enumerate(runs):
    spawn_sm("L_Flat", "S16K_Cornice_%d"%i, corn, (r[0],r[1],r[2]), (0,r[3],0), folder="Flat/Stage16K/Trim")
runs_s=[
    (450, -4880, 750, 0),(650, -4880, 750, 0),
    (450, -4535, 750, 0),(650, -4535, 750, 0),
    (400, -4680, 750, 90),(400, -4880, 750, 90),
    (900, -4680, 750, 90),(900, -4880, 750, 90),
]
for i,r in enumerate(runs_s):
    spawn_sm("L_Flat", "S16K_Skirting_%d"%i, skirt, (r[0],r[1],r[2]), (0,r[3],0), folder="Flat/Stage16K/Trim")

# wallpaper / ceiling
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    if not (300<=t.x<=1000 and -5250<=t.y<=-4400 and 680<=t.z<=1200): continue
    is_ceil=bool(re.search(r"Ceiling|Ceil", lb, re.I) or t.z>1040 and re.search(r"Wall|Plane|Room", lb, re.I))
    is_wall=bool(re.search(r"Wall|Plain|RoomWall|F8_.*Wall", lb, re.I)) and not re.search(r"Window|Glass|Door|Floor|Curtain|Trim|Skirting|Cornice", lb, re.I)
    is_hall=bool(re.search(r"Hall", lb, re.I)) or (t.y>-4750 and t.y<-4700)
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if is_ceil and ceil_tile:
                c.set_material(0, ceil_tile); res["placed"].append(["ceil_mat", lb])
            elif is_wall and is_hall and wp_green:
                c.set_material(0, wp_green); res["placed"].append(["wp_hall", lb])
            elif is_wall and wp_beige:
                c.set_material(0, wp_beige); res["placed"].append(["wp_room", lb])
        except Exception: pass
# if no ceiling actor matched, still ok

# posters 11-15 replace ПОЛЮС
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.search(r"Polus|ПОЛЮС|Poster_Polus|S16H_Poster", lb, re.I):
        hide_named(a, "replaced_polus")
plane=EAL.load_asset("/Engine/BasicShapes/Plane")
poster_spots=[
    (580,-4874,880,0),(640,-4874,900,0),(700,-4874,860,0),
    (780,-4700,900,-90),(500,-4700,920,90),
]
for i,sp in enumerate(poster_spots):
    mat=poster_mis[i] if i<len(poster_mis) else (poster_mis[-1] if poster_mis else None)
    a=spawn_sm("L_Flat", "S16K_Poster_%02d"%i, plane, (sp[0],sp[1],sp[2]), (0,sp[3],90), scale=(0.01,1.02,0.76), folder="Flat/Stage16K/Posters")
    # plane default 100x100; scale Y/Z for 3:4  ~76x102 cm
    if a and mat:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_material(0, mat); c.set_cast_shadow(False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass

# extra small desk clutter if meshes exist
for key, lab, loc, yaw in [
    ("ashtray_glass_butts","Ashtray",(desk[0]+8,desk[1]+16,desk[2]+1),10),
    ("mug_enamel_flowers","Mug",(desk[0]-8,desk[1]+20,desk[2]+1),40),
    ("phone_candybar","Phone",(desk[0]+18,desk[1]+8,desk[2]+1),-20),
    ("crumpled_papers","Papers",(desk[0]-50,desk[1]+12,desk[2]+1),70),
    ("cdplayer_cassettes","CDs",(620,-4860,820),0),
    ("books_stack","Books",(640,-4860,820),10),
    ("jewel_case_stack","Jewels",(660,-4860,820),0),
]:
    m=pick_mesh(get_meshes(key))
    if m: spawn_sm("L_Flat", "S16K_Mesh_"+lab, m, loc, (0,yaw,0))

# fairy lights mesh if present
fg=pick_mesh(get_meshes("fairy_lights_garland"))
if fg:
    spawn_sm("L_Flat", "S16K_Mesh_Garland", fg, (desk[0], desk[1]-18, desk[2]+50), (0,0,0))

# ===================== PODYEZD (Flat + Courtyard entrance) =====================
def place_podyezd(level):
    try: U.EditorLevelLibrary.set_current_level_by_name(level)
    except Exception: return
    mbox=pick_mesh(pod_meshes.get("mailbox_grey_3x4") or find_imported_meshes(POD_DEST,"mailbox_grey_3x4"))
    mbox2=pick_mesh(pod_meshes.get("mailbox_blue_5x2") or find_imported_meshes(POD_DEST,"mailbox_blue_5x2"))
    pan1=pick_mesh(pod_meshes.get("epanel_grey_conduits") or find_imported_meshes(POD_DEST,"epanel_grey_conduits"))
    pan2=pick_mesh(pod_meshes.get("epanel_olive_2door") or find_imported_meshes(POD_DEST,"epanel_olive_2door"))
    meter=pick_mesh(pod_meshes.get("meterbox_window") or find_imported_meshes(POD_DEST,"meterbox_window"))
    found_m=False; found_p=False
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""; t=a.get_actor_location()
        meshes=[]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                if c.static_mesh: meshes.append(c.static_mesh.get_name())
            except Exception: pass
        joined=lb+" "+" ".join(meshes)
        if mbox and re.search(r"Mailbox|Postbox|Ящик|MailBox|S16H_Mailbox", joined, re.I):
            sc=import_scale_flag(mbox)
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try: c.set_static_mesh(mbox)
                except Exception: pass
            a.set_actor_scale3d(U.Vector(sc,sc,sc))
            res["placed"].append(["swap_mailbox", level, lb]); found_m=True
        if (pan1 or pan2) and re.search(r"Electric|Panel|Щит|ShieldBox|Fuse|Switchboard|S16H_ElecPanel|Meter", joined, re.I):
            mesh=pan1 or pan2
            sc=import_scale_flag(mesh)
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try: c.set_static_mesh(mesh)
                except Exception: pass
            a.set_actor_scale3d(U.Vector(sc,sc,sc))
            res["placed"].append(["swap_panel", level, lb]); found_p=True
    if not found_m and mbox:
        # wall-back pivot, front -Y into stairwell. entrance ~470,-4508, z~140
        spawn_sm(level, "S16K_PodProp_Mailbox", mbox, (470, -4490, 110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")
    if not found_p and pan1:
        spawn_sm(level, "S16K_PodProp_EPanel", pan1, (400, -4490, 110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")
    if meter:
        spawn_sm(level, "S16K_PodProp_Meter", meter, (430, -4490, 110), (0,180,0), collide=True, folder="Yard/Stage16K/Podyezd")

    # a few stairwell decals near entrance (don't spam)
    if level=="L_Courtyard" or level=="L_Flat":
        # pick a subset
        picks=[]
        for key in ["marker_ne_kurit","marker_elektrik_tel","leak_streaks_water","peel_paint_olive",
                    "scratch_tsoi_zhiv","tag_cluster_01_KRAZ","chalk_zdes_byl_vasya","grime_hand_smudges"]:
            for n,t in pod_decals:
                if n==key: picks.append((n,t)); break
        spots=[
            (470,-4498,160,90),(500,-4498,200,90),(440,-4498,140,90),
            (510,-4580,200,0),(480,-4580,260,0),
        ]
        for i,sp in enumerate(spots):
            if i>=len(picks): break
            n,t=picks[i]
            mat=make_decal_mat("MI_S16K_Pod_"+n, t)
            if not mat: continue
            try:
                dec=S.EAS.spawn_actor_from_class(U.DecalActor, U.Vector(sp[0],sp[1],sp[2]), U.Rotator(0,sp[3],0))
                if not dec: continue
                dec.set_actor_label("S16K_PodDecal_%s"%n); dec.set_folder_path("Yard/Stage16K/PodyezdDecals")
                dec.tags=[U.Name(TAG)]
                comps=dec.get_components_by_class(U.DecalComponent)
                dc=comps[0] if comps else None
                if dc:
                    dc.set_decal_material(mat)
                    try: dc.set_editor_property("decal_size", U.Vector(6, 50, 50))
                    except Exception: pass
                res["placed"].append(["pod_decal", n, level])
            except Exception as ex:
                L("poddec "+n+" "+str(ex))

place_podyezd("L_Flat")
place_podyezd("L_Courtyard")

# floor number atlas — skip complex SubUV this pass if time; one stencil decal on landing
S.save()
open(os.path.join(OUT,"s16k_meshy_apply.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE imported=%d placed=%d hidden=%d glass=%d"%(len(res["imported"]),len(res["placed"]),len(res["hidden"]),len(res["glass"])))
print("OK")
