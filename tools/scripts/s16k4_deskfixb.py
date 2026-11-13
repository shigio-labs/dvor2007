# -*- coding: utf-8 -*-
"""s16k4_deskfixb: revert flat-color fallbacks to Meshy Material_0;
textured wood on Desk_Top/Pedestal/LegL; replace cube book stacks with SM_books_stack;
spawn missing HDD/floppies; unhide WinGlow cards (keep orientation/MI reset);
inventory every actor on the desk; hide leftover untextured cube clutter once replaced."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
MEL = U.MaterialEditingLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
res = {"log": [], "inv": [], "mats": [], "moved": [], "hidden": [], "spawned": [], "glow": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4B " + s)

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
        return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]
    except Exception:
        return None

def loc_xyz(a):
    try:
        return xyz(a.get_actor_location())
    except Exception:
        return None

def meshes_mats(a):
    ms, mts = [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
            try:
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    mts.append(m.get_name() if m else "NONE")
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

def load(p):
    try:
        if EAL.does_asset_exist(p):
            return U.load_asset(p)
    except Exception:
        pass
    return None

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        res["hidden"].append([why, lab(a), loc_xyz(a), meshes_mats(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def show_actor(a, why):
    try:
        a.set_actor_hidden_in_game(False)
        try:
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception:
            pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_editor_property("hidden_in_game", False)
                c.set_visibility(True, False)
            except Exception:
                pass
        L("show %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("show fail %s %s" % (lab(a), ex))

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
        L("mat %s %s x%d" % (lab(a), why, nset))
    return nset

def spawn_sm(label, mesh, loc, rot, folder="Flat/Stage16K/Desk"):
    a = S.EAS.spawn_actor_from_class(U.StaticMeshActor, loc, rot)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_editor_property("static_mesh", mesh)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            c.set_cast_shadow(True)
        except Exception as ex:
            L("set mesh %s %s" % (label, ex))
    show_actor(a, "spawn")
    res["spawned"].append([label, loc_xyz(a), mesh.get_name() if mesh else None])
    L("spawned %s at %s" % (label, loc_xyz(a)))
    return a

# ---------------------------------------------------------------------------
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in all_actors}
L("actors=%d" % len(all_actors))

# ---- inventory everything on / around the desk
DESK_X = (520, 900)
DESK_Y = (-4620, -4480)
DESK_Z = (680, 900)
for a in all_actors:
    t = a.get_actor_location()
    if not (DESK_X[0] <= t.x <= DESK_X[1] and DESK_Y[0] <= t.y <= DESK_Y[1] and DESK_Z[0] <= t.z <= DESK_Z[1]):
        continue
    hid = False
    try:
        hid = bool(a.is_hidden())
    except Exception:
        pass
    sc = None
    try:
        sc = xyz(a.get_actor_scale3d())
    except Exception:
        pass
    rec = {"lb": lab(a), "cls": a.get_class().get_name(), "loc": loc_xyz(a),
           "rot": [round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1), round(a.get_actor_rotation().roll,1)],
           "scale": sc, "mesh": meshes_mats(a)[0], "mat": meshes_mats(a)[1], "hidden": hid}
    res["inv"].append(rec)

L("desk inventory n=%d" % len(res["inv"]))

# ===========================================================================
# Textured desk wood (do not mutate shared MI_Col_DeskWood)
# ===========================================================================
parent = load("/Game/Dvor2007/Materials/M_Dvor_Surface")
tex = (load("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_wood_basecolor")
       or load("/Game/Dvor2007/ThirdParty/painted_wooden_cabinet/painted_wooden_cabinet_diff"))
nor = load("/Game/Dvor2007/ThirdParty/painted_wooden_cabinet/painted_wooden_cabinet_nor_gl")
# roughness if a dedicated texture exists
rough = load("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_wood_roughness")
mi_path = "/Game/Dvor2007/Materials/Instances/MI_S16K_DeskWoodTex"
if parent and tex:
    if EAL.does_asset_exist(mi_path):
        mi = U.load_asset(mi_path)
    else:
        mi = AT.create_asset("MI_S16K_DeskWoodTex", "/Game/Dvor2007/Materials/Instances",
                             U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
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
    L("created/updated %s parent=%s tex=%s" % (mi.get_name(), parent.get_name(), tex.get_name()))
    for n in ("Desk_Top", "Desk_Pedestal", "Desk_LegL"):
        if n in by:
            assign_mat(by[n], mi, "desk_wood_tex")
else:
    L("WARN missing parent/tex parent=%s tex=%s" % (parent, tex))

# ===========================================================================
# Restore Meshy Material_0 on props overwritten by flat-color fallbacks
# ===========================================================================
RESTORE = {
    "S16K_Mesh_Mug": "/Game/Dvor2007/ThirdParty/Meshy/Room/mug_enamel_flowers/Material_0",
    "S16K_Mesh_MousePad": "/Game/Dvor2007/ThirdParty/Meshy/Room/ball_mouse_pad/Material_0",
    "S16K_Mesh_Mouse": "/Game/Dvor2007/ThirdParty/Meshy/Room/mouse_optical_black_silver/Material_0",
    "S16K_Mesh_SpeakerL": "/Game/Dvor2007/ThirdParty/Meshy/Room/speakers_black_silver/Material_0",
    "S16K_Mesh_SpeakerR": "/Game/Dvor2007/ThirdParty/Meshy/Room/speakers_black_silver/Material_0",
    "S16K_Mesh_PowerStrip": "/Game/Dvor2007/ThirdParty/Meshy/Room/power_strip_tangled/Material_0",
    "S16K_Mesh_PCTower": "/Game/Dvor2007/ThirdParty/Meshy/Room/pc_tower_atx_black_silver/Material_0",
    "S16K_Mesh_Ashtray": "/Game/Dvor2007/ThirdParty/Meshy/Room/ashtray_glass_butts/Material_0",
    "S16K_Mesh_Phone": "/Game/Dvor2007/ThirdParty/Meshy/Room/phone_candybar/Material_0",
    "S16K_Mesh_Papers": "/Game/Dvor2007/ThirdParty/Meshy/Room/crumpled_papers/Material_0",
    "S16K_Mesh_Sideboard": "/Game/Dvor2007/ThirdParty/Meshy/Room/sideboard_walnut_soviet/Material_0",
    "S16K_Mesh_DeskLamp": "/Game/Dvor2007/ThirdParty/Meshy/Room/desk_lamp_soviet_green/Material_0",
    "S16K_Mesh_Chandelier": "/Game/Dvor2007/ThirdParty/Meshy/Room/chandelier_5arm_white/Material_0",
    "S16K_Mesh_CoatRack": "/Game/Dvor2007/ThirdParty/Meshy/Room/coat_rack_jackets_cap/Material_0",
    "S16K_Mesh_Sneaker1": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_black_canvas/Material_0",
    "S16K_Mesh_Sneaker2": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_grey_red_running/Material_0",
    "S16K_Mesh_Sneaker3": "/Game/Dvor2007/ThirdParty/Meshy/Room/sneakers_white_grey/Material_0",
    "S16K_Mesh_CDs": "/Game/Dvor2007/ThirdParty/Meshy/Room/cdplayer_cassettes/Material_0",
}
for n, p in RESTORE.items():
    if n in by:
        m = load(p)
        if m:
            assign_mat(by[n], m, "restore_meshy_pbr")
        else:
            L("missing mat %s" % p)

# ===========================================================================
# Replace untextured cube book stacks on the desk with Meshy books_stack
# ===========================================================================
book_mesh = load("/Game/Dvor2007/ThirdParty/Meshy/Room/books_stack/SM_books_stack")
# collect cube book actors and their cluster centers
cube_books = []
for a in all_actors:
    n = lab(a)
    if n.startswith("Books_Stack_") or n.startswith("Books_Left_"):
        cube_books.append(a)
        t = a.get_actor_location()
        L("cube book %s %s mats=%s scale=%s" % (n, loc_xyz(a), meshes_mats(a)[1], xyz(a.get_actor_scale3d())))

# left cluster (Books_Left_*) and right/stack cluster (Books_Stack_*)
def cluster_center(prefix):
    pts = [a.get_actor_location() for a in cube_books if lab(a).startswith(prefix)]
    if not pts:
        return None
    return U.Vector(sum(p.x for p in pts)/len(pts),
                    sum(p.y for p in pts)/len(pts),
                    max(p.z for p in pts))

# sit on desk top Z ~ 759
desk_z = 759.0
if "Desk_Top" in by:
    try:
        o, e = by["Desk_Top"].get_actor_bounds(False)
        desk_z = o.z + e.z
    except Exception:
        pass

if book_mesh:
    for prefix, yaw, tag in (("Books_Left_", 10.0, "L"), ("Books_Stack_", -15.0, "R")):
        c = cluster_center(prefix)
        if c is None:
            continue
        loc = U.Vector(c.x, c.y, desk_z + 0.5)
        name = "S16K_Mesh_DeskBooks_" + tag
        if name in by and alive(by[name]):
            by[name].set_actor_location_and_rotation(loc, U.Rotator(0, yaw, 0), False, False)
            show_actor(by[name], "reposition_desk_books")
        else:
            spawn_sm(name, book_mesh, loc, U.Rotator(0, yaw, 0))
        # materials already on the mesh slots (book_081 etc.)
    for a in cube_books:
        hide_actor(a, "replaced_cube_books")

# hide other leftover untextured primitive clutter on the desk (named, cubes only)
# keep PencilCup / INT_* gameplay if present; hide obvious proxy boxes
for rec in res["inv"]:
    n = rec["lb"]
    if rec["hidden"]:
        continue
    if n.startswith(("Books_Stack_", "Books_Left_", "S16H_", "S16K_")):
        continue
    if rec["mesh"] == ["Cube"] or rec["mesh"] == ["Cylinder"] or rec["mesh"] == ["Plane"]:
        # don't hide the desk itself or light fixtures / switches
        if n in ("Desk_Top", "Desk_Pedestal", "Desk_LegL", "PencilCup"):
            continue
        if n.startswith(("LGT_", "S9_Switch", "S10_")):
            continue
        # likely HDD/laptop/eraser/notebook cube proxies
        if n.startswith(("INT_",)):  # keep interactables
            continue
        hide_actor(by[n], "untextured_desk_primitive") if n in by else None
        L("candidate untextured primitive %s mesh=%s mat=%s loc=%s" % (n, rec["mesh"], rec["mat"], rec["loc"]))

# ===========================================================================
# Spawn missing Meshy HDD / floppies on the desk (if not already present)
# Place on the right-front of the desk, clear of keyboard/mug/monitor
# ===========================================================================
def has_mesh_name(substr):
    for a in all_actors:
        ms, _ = meshes_mats(a)
        if any(substr.lower() in m.lower() for m in ms):
            hid = False
            try:
                hid = bool(a.is_hidden())
            except Exception:
                pass
            if not hid:
                return a
    return None

hdd_c = load("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_closed/SM_hdd_ide_closed")
hdd_o = load("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_open/SM_hdd_ide_open")
flop = load("/Game/Dvor2007/ThirdParty/Meshy/Room/floppy_disks_set/SM_floppy_disks_set")

# right side of desk, in front of the lamp / right book area, on the surface
# desk center ~720,-4555; keyboard at ~710,-4547; mug now 678,-4543
if hdd_c and not has_mesh_name("hdd_ide_closed"):
    a = spawn_sm("S16K_Mesh_HDDClosed", hdd_c, U.Vector(645.0, -4536.0, desk_z + 0.5), U.Rotator(0, 20, 0))
    m = load("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_closed/Material_0")
    if m:
        assign_mat(a, m, "hdd_pbr")
if hdd_o and not has_mesh_name("hdd_ide_open"):
    a = spawn_sm("S16K_Mesh_HDDOpen", hdd_o, U.Vector(658.0, -4534.0, desk_z + 0.5), U.Rotator(0, -10, 0))
    m = load("/Game/Dvor2007/ThirdParty/Meshy/Room/hdd_ide_open/Material_0")
    if m:
        assign_mat(a, m, "hdd_pbr")
if flop and not has_mesh_name("floppy_disks"):
    a = spawn_sm("S16K_Mesh_Floppies", flop, U.Vector(790.0, -4538.0, desk_z + 0.5), U.Rotator(0, 70, 0))
    # floppy has named materials already on the mesh

# confirm LCD still visible
if "S16K_Mesh_LCD" in by:
    show_actor(by["S16K_Mesh_LCD"], "confirm_lcd_body")
if "CRT_Monitor" in by:
    show_actor(by["CRT_Monitor"], "confirm_lcd_screen")
    L("CRT_Monitor loc=%s mesh/mat=%s" % (loc_xyz(by["CRT_Monitor"]), meshes_mats(by["CRT_Monitor"])))

# mug still beside keyboard?
if "S16K_Mesh_Mug" in by and "S16K_Mesh_Keyboard" in by:
    L("mug=%s kb=%s" % (loc_xyz(by["S16K_Mesh_Mug"]), loc_xyz(by["S16K_Mesh_Keyboard"])))

# ===========================================================================
# Unhide window glow cards (trace snap failed; keep rot/scale/MI from deskfix)
# ===========================================================================
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
n_show = 0
for a in S.EAS.get_all_level_actors():
    if not alive(a):
        continue
    n = lab(a)
    if n.startswith("S16K_WinGlow_") or n.startswith("S16K_BalGlow_"):
        show_actor(a, "unhide_winglow")
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        n_show += 1
        res["glow"].append([n, loc_xyz(a), xyz(a.get_actor_scale3d())])
L("unhid glow cards %d" % n_show)

# ===========================================================================
# Save
# ===========================================================================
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

outp = os.path.join(OUT, "s16k4_deskfixb.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE inv=%d mats=%d hidden=%d spawned=%d glow=%d" % (
    len(res["inv"]), len(res["mats"]), len(res["hidden"]), len(res["spawned"]), len(res["glow"])))
print("OK")