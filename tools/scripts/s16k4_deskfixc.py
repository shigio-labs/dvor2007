# -*- coding: utf-8 -*-
"""s16k4_deskfixc: unhide window/radiator actors hidden by mistake;
textured desk wood via M_Dvor_Surface (correct Master path);
restore Meshy Material_0 via list_assets; spawn HDDs; hide leftover S16H beer proxies."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
MEL = U.MaterialEditingLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
res = {"log": [], "mats": [], "hidden": [], "shown": [], "spawned": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4C " + s)

def alive(a):
    try:
        a.get_actor_location(); return True
    except Exception:
        return False

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return "?"

def xyz(v):
    try:
        return [round(float(v.x),1), round(float(v.y),1), round(float(v.z),1)]
    except Exception:
        return None

def loc_xyz(a):
    try:
        return xyz(a.get_actor_location())
    except Exception:
        return None

def load_any(folder, name_re):
    """list_assets in folder (recursive) and load first match."""
    try:
        for p in EAL.list_assets(folder, True, False) or []:
            if re.search(name_re, p.split(".")[-1] if "." in p else p.split("/")[-1], re.I):
                a = EAL.load_asset(p)
                if a:
                    L("loaded %s" % p)
                    return a
    except Exception as ex:
        L("list %s %s" % (folder, ex))
    return None

def first_mat_in(folder):
    try:
        for p in EAL.list_assets(folder, True, False) or []:
            a = EAL.load_asset(p)
            if a and "Material" in a.get_class().get_name():
                # skip preview if others exist; prefer Material_0 or named
                if re.search(r"preview|texture", a.get_name(), re.I):
                    continue
                L("mat %s (%s)" % (p, a.get_class().get_name()))
                return a
    except Exception as ex:
        L("first_mat %s %s" % (folder, ex))
    return None

def assign_mat(a, mat, why):
    if not a or not mat:
        return 0
    nset = 0
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            n = max(1, c.get_num_materials())
            for i in range(n):
                old = c.get_material(i)
                c.set_material(i, mat)
                nset += 1
                res["mats"].append([why, lab(a), i, old.get_name() if old else "NONE", mat.get_name()])
    except Exception as ex:
        L("assign fail %s %s" % (lab(a), ex))
    if nset:
        L("mat %s -> %s x%d" % (lab(a), mat.get_name(), nset))
    return nset

def show_actor(a, why):
    try:
        a.set_actor_hidden_in_game(False)
        try:
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception:
            pass
        try:
            # restore collision for walls/frames (was disabled by hide_actor)
            if not lab(a).startswith("S16K_WinGlow") and not lab(a).startswith("S16K_BalGlow"):
                a.set_actor_enable_collision(True)
        except Exception:
            pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_editor_property("hidden_in_game", False)
                c.set_visibility(True, False)
            except Exception:
                pass
        res["shown"].append([why, lab(a), loc_xyz(a)])
        L("show %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("show fail %s %s" % (lab(a), ex))

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        res["hidden"].append([why, lab(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in all_actors}
L("actors=%d" % len(all_actors))

# 1) UNHIDE window / radiator / facade accidentally hidden
UNHIDE = [
    "S7_KFacadeFill_L", "WinWall_Left", "WinWall_Below",
    "WinFrame_Bottom", "WinFrame_L", "WinFrame_Mid", "WinHandle", "WindowSill",
    "Radiator_Fin_05", "Radiator_Fin_06", "Radiator_Fin_07", "Radiator_Fin_08",
    "Radiator_Fin_09", "Radiator_Fin_10", "Radiator_Fin_11",
    "K_WinWall_L",
]
for n in UNHIDE:
    if n in by:
        show_actor(by[n], "restore_mistaken_hide")
    else:
        L("WARN missing %s" % n)

# 2) textured desk wood
parent = load_any("/Game/Dvor2007/Materials/Master", r"^M_Dvor_Surface$")
tex = load_any("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable", r"chair_wood_basecolor")
nor = load_any("/Game/Dvor2007/ThirdParty/painted_wooden_cabinet", r"painted_wooden_cabinet_nor")
rough = load_any("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable", r"chair_wood_roughness")
mi_dir = "/Game/Dvor2007/Materials/Instances"
mi_path = mi_dir + "/MI_S16K_DeskWoodTex"
if parent and tex:
    if EAL.does_asset_exist(mi_path):
        mi = U.load_asset(mi_path)
    else:
        mi = AT.create_asset("MI_S16K_DeskWoodTex", mi_dir, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    MEL.set_material_instance_texture_parameter_value(mi, "BaseTex", tex)
    if nor:
        try:
            MEL.set_material_instance_texture_parameter_value(mi, "NormalTex", nor)
        except Exception:
            pass
    if rough:
        try:
            MEL.set_material_instance_texture_parameter_value(mi, "RoughTex", rough)
        except Exception:
            pass
    for sn, val in (("RoughMin", 0.35), ("RoughMax", 0.7), ("WetResponse", 0.0), ("Metallic", 0.0)):
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, sn, float(val))
        except Exception:
            pass
    try:
        MEL.set_material_instance_vector_parameter_value(mi, "Tiling", U.LinearColor(2.2, 3.4, 0, 0))
    except Exception:
        pass
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    L("desk MI parent=%s tex=%s" % (parent.get_name(), tex.get_name()))
    for n in ("Desk_Top", "Desk_Pedestal", "Desk_LegL"):
        if n in by:
            assign_mat(by[n], mi, "desk_wood_tex")
else:
    # last resort: assign chair_wood material (textured) directly
    cw = load_any("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable", r"^chair_wood$")
    cab = load_any("/Game/Dvor2007/ThirdParty/painted_wooden_cabinet", r"^painted_wooden_cabinet$")
    pick = cab or cw
    L("fallback desk mat parent=%s tex=%s pick=%s" % (parent, tex, pick.get_name() if pick else None))
    if pick:
        for n in ("Desk_Top", "Desk_Pedestal", "Desk_LegL"):
            if n in by:
                assign_mat(by[n], pick, "desk_wood_fallback")

# 3) restore Meshy PBR Material_0
RESTORE_FOLDERS = {
    "S16K_Mesh_Mug": "/Game/Dvor2007/ThirdParty/Meshy/Room/mug_enamel_flowers",
    "S16K_Mesh_MousePad": "/Game/Dvor2007/ThirdParty/Meshy/Room/ball_mouse_pad",
    "S16K_Mesh_Mouse": "/Game/Dvor2007/ThirdParty/Meshy/Room/mouse_optical_black_silver",
    "S16K_Mesh_SpeakerL": "/Game/Dvor2007/ThirdParty/Meshy/Room/speakers_black_silver",
    "S16K_Mesh_SpeakerR": "/Game/Dvor2007/ThirdParty/Meshy/Room/speakers_black_silver",
    "S16K_Mesh_PowerStrip": "/Game/Dvor2007/ThirdParty/Meshy/Room/power_strip_tangled",
    "S16K_Mesh_PCTower": "/Game/Dvor2007/ThirdParty/Meshy/Room/pc_tower_atx_black_silver",
    "S16K_Mesh_Ashtray": "/Game/Dvor2007/ThirdParty/Meshy/Room/ashtray_glass_butts",
    "S16K_Mesh_Phone": "/Game/Dvor2007/ThirdParty/Meshy/Room/phone_candybar",
    "S16K_Mesh_Papers": "/Game/Dvor2007/ThirdParty/Meshy/Room/crumpled_papers",
    "S16K_Mesh_Sideboard": "/Game/Dvor2007/ThirdParty/Meshy/Room/sideboard_walnut_soviet",
    "S16K_Mesh_DeskLamp": "/Game/Dvor2007/ThirdParty/Meshy/Room/desk_lamp_soviet_green",
    "S16K_Mesh_Chandelier": "/Game/Dvor2007/ThirdParty/Meshy/Room/chandelier_5arm_white",
    "S16K_Mesh_CoatRack": "/Game/Dvor2007/ThirdParty/Meshy/Room/coat_rack_jackets_cap",
    "S16K_Mesh_Sneaker1": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_black_canvas",
    "S16K_Mesh_Sneaker2": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_grey_red_running",
    "S16K_Mesh_Sneaker3": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_white_grey",
    "S16K_Mesh_CDs": "/Game/Dvor2007/ThirdParty/Meshy/Room/cdplayer_cassettes",
}
for n, folder in RESTORE_FOLDERS.items():
    if n not in by:
        continue
    m = first_mat_in(folder)
    if m:
        assign_mat(by[n], m, "restore_meshy_pbr")
    else:
        L("no mat in %s" % folder)

# 4) hide leftover S16H beer/soda proxies sitting on the meshy bottles
for n in ("S16H_Desk_EmptyBeer_0", "S16H_Desk_EmptyBeer_1", "S16H_Desk_EmptyBeer_2", "S16H_Desk_Soda"):
    if n in by:
        hide_actor(by[n], "replaced_beer_proxy")

# 5) spawn HDDs if still missing
desk_z = 759.0
if "Desk_Top" in by:
    try:
        o, e = by["Desk_Top"].get_actor_bounds(False)
        desk_z = o.z + e.z
    except Exception:
        pass

def already(mesh_re):
    for a in all_actors:
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                sm = getattr(c, "static_mesh", None)
                if sm and re.search(mesh_re, sm.get_name(), re.I):
                    return True
        except Exception:
            pass
    return False

def spawn_sm(label, mesh, loc, rot):
    a = S.EAS.spawn_actor_from_class(U.StaticMeshActor, loc, rot)
    a.set_actor_label(label)
    a.set_folder_path("Flat/Stage16K/Desk")
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_editor_property("static_mesh", mesh)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception as ex:
            L("set mesh %s %s" % (label, ex))
    show_actor(a, "spawn")
    res["spawned"].append([label, loc_xyz(a)])
    L("spawned %s %s" % (label, loc_xyz(a)))
    return a

if not already(r"hdd_ide_closed"):
    mesh = load_any("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_closed", r"SM_hdd_ide_closed")
    if mesh:
        a = spawn_sm("S16K_Mesh_HDDClosed", mesh, U.Vector(645.0, -4536.0, desk_z + 0.5), U.Rotator(0, 20, 0))
        m = first_mat_in("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_closed")
        if m:
            assign_mat(a, m, "hdd_pbr")
    else:
        L("no hdd_closed mesh")
if not already(r"hdd_ide_open"):
    mesh = load_any("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_open", r"SM_hdd_ide_open")
    if mesh:
        a = spawn_sm("S16K_Mesh_HDDOpen", mesh, U.Vector(658.0, -4534.0, desk_z + 0.5), U.Rotator(0, -10, 0))
        m = first_mat_in("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_open")
        if m:
            assign_mat(a, m, "hdd_pbr")
    else:
        L("no hdd_open mesh")

# keep LCD visible
for n in ("S16K_Mesh_LCD", "CRT_Monitor"):
    if n in by:
        show_actor(by[n], "confirm_lcd")

# save
for name, path in (
    ("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
    ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
    ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P"),
):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
    except Exception:
        pass
    try:
        ok = S.LES.save_current_level()
        ok2 = EAL.save_asset(path, False)
        res["saved"].append([name, str(ok), str(ok2)])
        L("saved %s %s %s" % (name, ok, ok2))
    except Exception as ex:
        L("save %s %s" % (name, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception:
    pass

outp = os.path.join(OUT, "s16k4_deskfixc.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE shown=%d hidden=%d mats=%d spawned=%d" % (len(res["shown"]), len(res["hidden"]), len(res["mats"]), len(res["spawned"])))
print("OK")