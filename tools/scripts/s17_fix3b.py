# -*- coding: utf-8 -*-
"""s17_fix3: interior doors, live door skins, fridge, bath slab, stair MIs,
desk strip/paper, yard cars/fence/junk, UAZ khaki, 2104 wheels, asset table."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {
    "log": [], "imported": [], "mats": [], "assigned": [], "hidden": [], "unhidden": [],
    "moved": [], "spawned": [], "skinned": [], "stair": [], "cars": [], "fence": [],
    "junk": [], "uaz": [], "wheels": [], "fridge": [], "desk": [], "asset_table": [],
    "saved": [], "notes": [],
}
EAL = U.EditorAssetLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
MEL = U.MaterialEditingLibrary
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"
DOOR_DEST = "/Game/Dvor2007/ThirdParty/Meshy/DoorsInterior"
FLOOR_Z = 658.0
DESK_TOP = 754.0

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17F3B " + s)

def ensure_dir(p):
    try:
        EAL.make_directory(p)
    except Exception:
        pass

def lab(a):
    try:
        return a.get_actor_label() or "?"
    except Exception:
        return "?"

def alive(a):
    try:
        a.get_actor_location()
        return True
    except Exception:
        return False

def dirty(a):
    try:
        a.modify()
    except Exception:
        pass
    try:
        pkg = a.get_outermost()
        if pkg:
            try:
                pkg.mark_package_dirty()
            except Exception:
                try:
                    pkg.set_dirty_flag(True)
                except Exception:
                    pass
    except Exception:
        pass

def setloc(a, x, y, z):
    dirty(a)
    a.set_actor_location(U.Vector(float(x), float(y), float(z)), False, True)
    dirty(a)

def setrot(a, pitch=0.0, yaw=0.0, roll=0.0):
    dirty(a)
    a.set_actor_rotation(U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll)), True)
    dirty(a)

def bnds(a):
    return S.bounds(a)

def zmin(a):
    return bnds(a)[4]

def hide_named(a, reason):
    try:
        dirty(a)
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_hidden_in_game(True, False)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                pass
        try:
            a.set_is_temporarily_hidden_in_editor(True)
        except Exception:
            pass
        dirty(a)
        res["hidden"].append([lab(a), reason])
        L("hide %s (%s)" % (lab(a), reason))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def unhide_named(a, reason, col=False):
    try:
        dirty(a)
        a.set_actor_hidden_in_game(False)
        a.set_actor_enable_collision(bool(col))
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_hidden_in_game(False, False)
                c.set_visibility(True, False)
                if not col:
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                pass
        try:
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception:
            pass
        dirty(a)
        res["unhidden"].append([lab(a), reason])
        L("unhide %s (%s)" % (lab(a), reason))
    except Exception as ex:
        L("unhide fail %s %s" % (lab(a), ex))

def sit_zmin(a, target_z):
    loc = a.get_actor_location()
    dz = float(target_z) - zmin(a)
    if abs(dz) < 0.25:
        return 0.0
    setloc(a, loc.x, loc.y, loc.z + dz)
    rec = [lab(a), round(loc.z, 2), round(a.get_actor_location().z, 2), "sit->%.1f" % target_z]
    res["moved"].append(rec)
    L("sit %s dz=%.2f -> zmin=%.1f" % (lab(a), dz, zmin(a)))
    return dz

def actors():
    return [a for a in (EAS.get_all_level_actors() or []) if alive(a)]

def first(name):
    for a in actors():
        if lab(a) == name:
            return a
    return None

def all_named(pred):
    return [a for a in actors() if pred(lab(a))]

def nocol(a):
    try:
        a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                pass
        dirty(a)
    except Exception:
        pass

def import_tex(src, dest, name, srgb=True, normal=False):
    path = dest + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not os.path.isfile(src):
        L("tex missing %s" % src)
        return None
    ensure_dir(dest)
    t = U.AssetImportTask()
    t.filename = src.replace("\\", "/")
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    try:
        AT.import_asset_tasks([t])
    except Exception as ex:
        L("tex imp %s %s" % (name, ex))
        return None
    tex = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if tex:
        try:
            tex.set_editor_property("srgb", bool(srgb) and not normal)
        except Exception:
            pass
        if normal:
            try:
                tex.set_editor_property("compression_settings", U.TextureCompressionSettings.TC_NORMALMAP)
            except Exception:
                pass
        try:
            EAL.save_asset(path)
        except Exception:
            pass
        res["imported"].append(["tex", name])
        L("tex ok %s" % path)
    return tex

def make_pbr(name, bc, nrm=None, rough=None, metal=None):
    path = MAT_DEST + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    try:
        mat = AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    except Exception as ex:
        L("mat_create %s %s" % (name, ex))
        return None
    try:
        ts = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture = bc
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        if nrm:
            tn = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 220)
            tn.texture = nrm
            try:
                tn.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            except Exception:
                pass
            MEL.connect_material_property(tn, "RGB", U.MaterialProperty.MP_NORMAL)
        if rough:
            tr = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 440)
            tr.texture = rough
            try:
                tr.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception:
                pass
            MEL.connect_material_property(tr, "R", U.MaterialProperty.MP_ROUGHNESS)
        if metal:
            tm = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 660)
            tm.texture = metal
            try:
                tm.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception:
                pass
            MEL.connect_material_property(tm, "R", U.MaterialProperty.MP_METALLIC)
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
        L("pbr %s" % name)
    except Exception as ex:
        L("mat_wire %s %s" % (name, ex))
    return mat

def set_mesh_mat(mesh, mat):
    if not mesh or not mat:
        return False
    try:
        mesh.modify()
        mesh.set_material(0, mat)
        EAL.save_asset(mesh.get_path_name().rsplit(".", 1)[0])
        res["assigned"].append([mesh.get_name(), mat.get_name()])
        return True
    except Exception as ex:
        L("set_mesh_mat %s %s" % (mesh.get_name(), ex))
        return False

def import_fbx(src, dest, name):
    path = dest + "/SM_" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not os.path.isfile(src):
        L("fbx missing %s" % src)
        return None
    ensure_dir(dest)
    t = U.AssetImportTask()
    t.filename = src.replace("\\", "/")
    t.destination_path = dest
    t.destination_name = "SM_" + name
    t.automated = True
    t.replace_existing = True
    t.save = True
    try:
        o = U.FbxImportUI()
        o.import_mesh = True
        o.import_as_skeletal = False
        o.import_materials = False
        o.import_textures = False
        o.import_animations = False
        o.mesh_type_to_import = U.FBXImportType.FBXIT_STATIC_MESH
        try:
            o.static_mesh_import_data.combine_meshes = True
            o.static_mesh_import_data.auto_generate_collision = True
            o.static_mesh_import_data.import_uniform_scale = 100.0
            o.static_mesh_import_data.convert_scene = True
            o.static_mesh_import_data.convert_scene_unit = True
        except Exception as ex:
            L("fbx_opts %s" % ex)
        t.options = o
    except Exception as ex:
        L("fbx_ui %s" % ex)
    try:
        AT.import_asset_tasks([t])
    except Exception as ex:
        L("fbx imp %s %s" % (name, ex))
        return None
    mesh = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if mesh is None:
        try:
            for pth in EAL.list_assets(dest, True, False) or []:
                a = EAL.load_asset(pth)
                if isinstance(a, U.StaticMesh) and name.lower() in pth.lower():
                    mesh = a
                    break
        except Exception:
            pass
    if mesh:
        res["imported"].append(["fbx", mesh.get_name()])
        L("fbx ok %s" % mesh.get_path_name())
    else:
        L("fbx not found after import %s" % name)
    return mesh

def find_sm_named(substr):
    roots = [
        "/Game/Dvor2007/ThirdParty/Meshy/Doors",
        "/Game/Dvor2007/ThirdParty/Meshy/DoorsInterior",
        "/Game/Dvor2007/ThirdParty/Meshy/Podyezd",
        "/Game/Dvor2007/ThirdParty/Meshy/Room",
    ]
    substr = substr.lower()
    for root in roots:
        try:
            for pth in EAL.list_assets(root, True, False) or []:
                if substr in pth.lower() and EAL.does_asset_exist(pth):
                    a = EAL.load_asset(pth)
                    if isinstance(a, U.StaticMesh):
                        return a
        except Exception:
            pass
    return None

def find_hinge(door):
    for c in door.get_components_by_class(U.SceneComponent):
        n = c.get_name()
        if re.search(r"Hinge", n, re.I) and "Handle" not in n:
            return c
    return door.get_root_component()

def hide_leaf_visual(door):
    for c in door.get_components_by_class(U.StaticMeshComponent):
        n = c.get_name()
        if re.search(r"Leaf", n, re.I):
            try:
                c.set_hidden_in_game(True, False)
                c.set_visibility(False, False)
            except Exception:
                pass
            dirty(door)
            L("hide leaf visual on %s (%s)" % (lab(door), n))

def spawn_skin(sm, name, loc, rot):
    a = EAS.spawn_actor_from_object(sm, loc, rot)
    if a is None:
        L("spawn fail %s" % name)
        return None
    a.set_actor_label(name)
    try:
        a.set_folder_path("Stage17/DoorSkins")
    except Exception:
        pass
    nocol(a)
    dirty(a)
    res["spawned"].append(name)
    L("spawned %s at %s" % (name, [round(loc.x,1), round(loc.y,1), round(loc.z,1)]))
    return a

def fit_and_attach(skin, door, target_h=215.0):
    if not skin or not door:
        return
    db = bnds(door)
    sb = bnds(skin)
    h = max(1.0, sb[5] - sb[4])
    if h < 80 or h > 360:
        s = target_h / h
        sc = skin.get_actor_scale3d()
        skin.set_actor_scale3d(U.Vector(sc.x * s, sc.y * s, sc.z * s))
        dirty(skin)
        L("scale %s *%.3f (h was %.1f)" % (lab(skin), s, h))
    sit_zmin(skin, db[4])
    hinge = find_hinge(door)
    try:
        dirty(skin)
        skin.attach_to_component(
            hinge, "",
            U.AttachmentRule.KEEP_WORLD,
            U.AttachmentRule.KEEP_WORLD,
            U.AttachmentRule.KEEP_WORLD,
            False,
        )
        dirty(skin)
        dirty(door)
        L("attached %s -> %s.%s" % (lab(skin), lab(door), hinge.get_name() if hinge else "?"))
    except Exception as ex:
        L("attach fail %s %s" % (lab(skin), ex))
    nocol(skin)
    hide_leaf_visual(door)
    res["skinned"].append([lab(door), lab(skin)])

def make_color_mat(name, color, metal=0.0, rough=0.55):
    path = MAT_DEST + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    try:
        mat = AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    except Exception as ex:
        L("colormat create %s %s" % (name, ex))
        return None
    try:
        vc = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample if False else U.MaterialExpressionConstant3Vector, -350, 0)
        try:
            vc.set_editor_property("constant", U.LinearColor(color[0], color[1], color[2], 1))
        except Exception:
            try:
                vc.constant = U.LinearColor(color[0], color[1], color[2], 1)
            except Exception:
                pass
        MEL.connect_material_property(vc, "", U.MaterialProperty.MP_BASE_COLOR)
        rm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 200)
        try:
            rm.set_editor_property("r", rough)
        except Exception:
            pass
        MEL.connect_material_property(rm, "", U.MaterialProperty.MP_ROUGHNESS)
        mm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 300)
        try:
            mm.set_editor_property("r", metal)
        except Exception:
            pass
        MEL.connect_material_property(mm, "", U.MaterialProperty.MP_METALLIC)
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
        L("color mat %s" % name)
    except Exception as ex:
        L("color mat wire %s %s" % (name, ex))
    return mat


def mid_save(tag):
    try:
        U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        L("mid_save packages %s" % tag)
    except Exception as ex:
        L("mid_save pkg %s %s" % (tag, ex))
    try:
        U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
        L("mid_save level %s" % tag)
    except Exception as ex:
        L("mid_save level %s %s" % (tag, ex))

def section(name, fn):
    try:
        L("--- section %s ---" % name)
        fn()
        mid_save(name)
    except Exception as ex:
        import traceback
        L("SECTION FAIL %s %s" % (name, ex))
        L(traceback.format_exc())

L("=== START s17_fix3b ===")

def do_doors():
    sm_bath = find_sm_named("bathroom_narrow")
    sm_veneer = find_sm_named("veneer_80s")
    sm_white = find_sm_named("white_solid_brass")
    sm_derm = find_sm_named("apt_dermantin")
    sm_steel = find_sm_named("apt_cheap_steel")
    sm_intercom = find_sm_named("podyezd_steel_intercom")
    L("sms bath=%s veneer=%s white=%s derm=%s steel=%s intercom=%s" % (
        sm_bath.get_name() if sm_bath else None,
        sm_veneer.get_name() if sm_veneer else None,
        sm_white.get_name() if sm_white else None,
        sm_derm.get_name() if sm_derm else None,
        sm_steel.get_name() if sm_steel else None,
        sm_intercom.get_name() if sm_intercom else None,
    ))

    def skin_door(door_name, sm, skin_label, reuse_labels=None):
        door = first(door_name)
        if not door:
            L("NO DOOR %s" % door_name)
            return
        loc = door.get_actor_location()
        rot = door.get_actor_rotation()
        skin = first(skin_label)
        if skin is None:
            for nm in (reuse_labels or []):
                cand = first(nm)
                if cand:
                    skin = cand
                    break
        if skin is None and sm is not None:
            skin = spawn_skin(sm, skin_label, loc, rot)
        if skin is None:
            L("no skin for %s" % door_name)
            return
        unhide_named(skin, "skin for %s" % door_name, col=False)
        setrot(skin, pitch=rot.pitch, yaw=rot.yaw, roll=rot.roll)
        setloc(skin, loc.x, loc.y, loc.z)
        nocol(skin)
        fit_and_attach(skin, door)

    # prefer generated meshy skins, not old CCBY / Door01 / Door02
    for nm, reason in [
        ("S8_AptDoor_Skin_Door02", "old apt skin, using meshy dermantin"),
        ("S9_Bath_DoorSkin", "old bath skin, using meshy bathroom_narrow"),
        ("K_BathDoor", "cube bath door proxy"),
        ("K_BathDoor_Handle", "cube handle"),
        ("S16G_Door_apt_dermantin_2", "misplaced in bath doorway"),
        ("S16G_Door_apt_cheap_steel_3", "misplaced at fridge"),
        ("Door_Entrance_Skin_CCBY", "old CCBY skin"),
        ("S16G_Door_podyezd_steel_intercom_1", "duplicate in walkway x=536"),
        ("S16G_Door_podyezd_steel_intercom_4", "stray origin"),
        ("S16G_Door_podyezd_steel_intercom_5", "stray"),
        ("S16G_Door_podyezd_steel_intercom_6", "stray origin"),
        ("S16G_Door_podyezd_steel_intercom_7", "stray in the road"),
    ]:
        a = first(nm)
        if a:
            hide_named(a, reason)

    skin_door("Door_Apartment", sm_derm or sm_steel, "S17_DoorSkin_Apartment")
    skin_door("Door_Room", sm_veneer or sm_white, "S17_DoorSkin_Room")
    skin_door("S9_Door_Bathroom", sm_bath or sm_derm, "S17_DoorSkin_Bathroom")
    skin_door("Door_Entrance", sm_intercom, "S17_DoorSkin_Entrance",
              reuse_labels=["S16G_Door_podyezd_steel_intercom_0"])

    for a in all_named(lambda n: n.startswith("S16G_Door_podyezd_steel_intercom")):
        if lab(a) in ("S16G_Door_podyezd_steel_intercom_0", "S17_DoorSkin_Entrance"):
            continue
        loc = a.get_actor_location()
        if (abs(loc.x) < 50 and abs(loc.y) < 50) or (-4100 < loc.y < -3250 and loc.z < 250):
            hide_named(a, "stray intercom")

def do_fridge_bath():
    fridge_parts = all_named(lambda n: n.startswith("S10_Fridge"))
    if fridge_parts:
        body = first("S10_Fridge_Body") or first("S10_Fridge") or fridge_parts[0]
        cur = zmin(body)
        L("fridge body zmin=%.2f loc=%s" % (cur, body.get_actor_location()))
        if cur > FLOOR_Z + 5:
            dz = FLOOR_Z - cur
            for a in fridge_parts:
                loc = a.get_actor_location()
                setloc(a, loc.x, loc.y, loc.z + dz)
                res["fridge"].append([lab(a), "dz", round(dz, 2), "new_zmin", zmin(a)])
                L("fridge shift %s dz=%.2f zmin=%.1f" % (lab(a), dz, zmin(a)))
        # DoorSkin ended slightly below floor last time; sit door assembly consistently
        dskin = first("S10_Fridge_DoorSkin")
        if dskin and zmin(dskin) < FLOOR_Z - 5:
            sit_zmin(dskin, FLOOR_Z)
    door = first("S10_Fridge_Door")
    if door:
        try:
            ang = door.get_editor_property("OpenAngle")
            L("fridge OpenAngle=%s" % ang)
            if ang is not None and float(ang) > 0:
                door.set_editor_property("OpenAngle", -abs(float(ang)))
                dirty(door)
            try:
                door.set_editor_property("StartOpen", False)
            except Exception:
                pass
            dirty(door)
        except Exception as ex:
            L("fridge door prop %s" % ex)
    for nm in ("S10_Bath_TileFrontL", "S10_Bath_TileFrontR", "S10_Bath_TileFrontT"):
        a = first(nm)
        if a:
            hide_named(a, "extra plaster slab inside bathroom doorway")

def do_stairs():
    def inspect_mi(path):
        rec = {"path": path}
        if not EAL.does_asset_exist(path):
            rec["missing"] = True
            return rec, None
        mi = EAL.load_asset(path)
        rec["class"] = mi.get_class().get_name() if mi else None
        rec["tex"] = {}
        rec["vec"] = {}
        rec["scalar"] = {}
        try:
            parent = mi.get_editor_property("parent")
            rec["parent"] = parent.get_path_name() if parent else None
        except Exception:
            pass
        try:
            names = list(MEL.get_texture_parameter_names(mi) or [])
            rec["tex_names"] = [str(n) for n in names]
            for n in names:
                try:
                    t = MEL.get_material_instance_texture_parameter_value(mi, n)
                    rec["tex"][str(n)] = t.get_name() if t else None
                except Exception as ex:
                    rec["tex"][str(n)] = "err %s" % ex
        except Exception as ex:
            rec["tex_err"] = str(ex)
        try:
            names = list(MEL.get_vector_parameter_names(mi) or [])
            rec["vec_names"] = [str(n) for n in names]
            for n in names:
                try:
                    v = MEL.get_material_instance_vector_parameter_value(mi, n)
                    rec["vec"][str(n)] = [round(v.r, 3), round(v.g, 3), round(v.b, 3), round(v.a, 3)]
                except Exception:
                    pass
        except Exception as ex:
            rec["vec_err"] = str(ex)
        try:
            names = list(MEL.get_scalar_parameter_names(mi) or [])
            rec["scalar_names"] = [str(n) for n in names]
            for n in names:
                try:
                    rec["scalar"][str(n)] = MEL.get_material_instance_scalar_parameter_value(mi, n)
                except Exception:
                    pass
        except Exception:
            pass
        return rec, mi

    def tex_looks_bad(name):
        if not name:
            return False
        return bool(re.search(r"checker|worldgrid|tile|basicshape|debug|defaulttext|T_Default", name, re.I))

    def fix_mi_color(mi, info, color, metal=None, rough=None, label=""):
        if mi is None:
            return False
        changed = False
        for n, tn in (info.get("tex") or {}).items():
            if tex_looks_bad(tn):
                try:
                    MEL.set_material_instance_texture_parameter_value(mi, n, None)
                    changed = True
                    L("cleared bad tex %s.%s (%s)" % (label, n, tn))
                except Exception as ex:
                    L("clear tex %s %s" % (n, ex))
        vec_names = info.get("vec_names") or list((info.get("vec") or {}).keys())
        for n in vec_names:
            if re.search(r"Color|Tint|Albedo|Paint|Base", n, re.I) or n in ("BaseColor", "Color"):
                try:
                    MEL.set_material_instance_vector_parameter_value(
                        mi, n, U.LinearColor(color[0], color[1], color[2], 1)
                    )
                    changed = True
                    L("set %s.%s = %s" % (label, n, color))
                except Exception as ex:
                    L("set vec %s %s" % (n, ex))
        if changed:
            try:
                mi.modify()
                EAL.save_asset(mi.get_path_name().rsplit(".", 1)[0])
            except Exception:
                pass
        return changed

    rail_info, rail_mi = inspect_mi("/Game/Dvor2007/Materials/Instances/MI_Col_StairRailMetal")
    wood_info, wood_mi = inspect_mi("/Game/Dvor2007/Materials/Instances/MI_Col_StairHandrailWood")
    res["stair"].append(rail_info)
    res["stair"].append(wood_info)
    L("STAIR RAIL MI %s" % json.dumps(rail_info, default=str)[:800])
    L("STAIR WOOD MI %s" % json.dumps(wood_info, default=str)[:800])
    fix_mi_color(rail_mi, rail_info, (0.18, 0.19, 0.17), metal=0.55, rough=0.45, label="RailMetal")
    fix_mi_color(wood_mi, wood_info, (0.32, 0.20, 0.10), metal=0.0, rough=0.65, label="HandrailWood")
    m_rail = make_color_mat("M_StairRailPaintedMetal", (0.18, 0.19, 0.17), metal=0.6, rough=0.4)
    m_wood = make_color_mat("M_StairHandrailWood", (0.32, 0.20, 0.10), metal=0.0, rough=0.65)
    n_r = n_w = 0
    for a in actors():
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                m = c.get_material(0)
                mn = m.get_name() if m else ""
            except Exception:
                continue
            if m_rail and "StairRailMetal" in mn:
                try:
                    dirty(a)
                    c.set_material(0, m_rail)
                    n_r += 1
                except Exception:
                    pass
            if m_wood and "StairHandrailWood" in mn:
                try:
                    dirty(a)
                    c.set_material(0, m_wood)
                    n_w += 1
                except Exception:
                    pass
    L("assigned fallback rail mats to %d rail / %d wood comps" % (n_r, n_w))
    res["stair"].append({"assigned_rail_comps": n_r, "assigned_wood_comps": n_w})

section("doors", do_doors)
section("fridge_bath", do_fridge_bath)
section("stairs", do_stairs)

def do_desk_hall():
    for nm, reason in [
        ("S16H_Desk_ScreenPanel", "dark glare plane under/at keyboard"),
        ("CRT_Monitor_OLDPLANE", "WorldGrid plane behind CRT"),
        ("S16H_Desk_Keyboard", "worldgrid keyboard cube"),
        ("S16H_Desk_Mouse", "worldgrid mouse cube"),
        ("S16H_Desk_Speaker_L", "worldgrid speaker"),
        ("S16H_Desk_Speaker_R", "worldgrid speaker"),
        ("S16H_Desk_PowerStrip", "worldgrid cube"),
        ("S16H_Desk_Cable_0", "worldgrid cable"),
        ("S16H_Desk_Cable_1", "worldgrid cable"),
        ("S16H_Desk_Cable_2", "worldgrid cable"),
        ("S16H_Poster_00", "brown PanelCore plane"),
        ("S16H_Poster_01", "brown PanelCore plane"),
        ("S16H_Poster_02", "brown PanelCore plane"),
    ]:
        a = first(nm)
        if a:
            hide_named(a, reason)
            res["desk"].append(["hide", nm])
    for nm in (
        "S16K_Mesh_Papers", "S16K_Mesh_Books", "S16K_Mesh_CDs", "S16K_Mesh_Jewels",
        "S16K_Mesh_Keyboard", "S16K_Mesh_Mouse", "S16J_Desk_Papers", "Papers_Desk",
    ):
        a = first(nm)
        if a:
            sit_zmin(a, DESK_TOP + 0.5)
            res["desk"].append(["sit", nm, zmin(a)])
    for a in all_named(lambda n: re.search(r"Paper|Crumple|Floppy|Cassette|Notebook", n, re.I) and n.startswith(("S16", "F8", "S9"))):
        loc = a.get_actor_location()
        if 550 < loc.x < 820 and -4620 < loc.y < -4480 and 740 < loc.z < 900:
            sit_zmin(a, DESK_TOP + 0.5)
    ch = first("S16K_Mesh_Chair")
    if ch:
        sit_zmin(ch, FLOOR_Z)
        res["desk"].append(["chair_sit", zmin(ch)])
    w = first("S12_Hall_Wardrobe")
    if w:
        b = bnds(w)
        L("wardrobe bounds %s loc=%s scale=%s" % (b, w.get_actor_location(), w.get_actor_scale3d()))
        if b[4] < FLOOR_Z - 40:
            hide_named(w, "sunk/scaled wardrobe looking like a brown wall panel")
            for nm in ("S12_Hall_Box1", "S12_Hall_Box2"):
                a = first(nm)
                if a:
                    hide_named(a, "boxes were on broken wardrobe")
    rack = first("S16K_Mesh_CoatRack")
    rx, ry = 404.0, -5008.0
    if rack:
        rl = rack.get_actor_location()
        rx, ry = rl.x, rl.y
        L("coat rack at %s zmin=%s" % (rl, zmin(rack)))
    for i, nm in enumerate(("F8_Hall_Sneakers_A", "F8_Hall_Sneakers_B")):
        a = first(nm)
        if not a:
            continue
        unhide_named(a, "shoes under coat rack", col=False)
        setloc(a, rx + 10 + i * 22, ry + 18, FLOOR_Z + 20)
        sit_zmin(a, FLOOR_Z)

def do_yard():
    for a in all_named(lambda n: re.match(r"S16_Barrel_\d+", n) or re.match(r"S16_DominoChair_\d+", n) or re.match(r"S16_PG_TireLoose_\d+", n)):
        hide_named(a, "playground junk cleanup")
        res["junk"].append(lab(a))
    road_fences = []
    for a in all_named(lambda n: re.search(r"Fence|Zabor", n, re.I)):
        loc = a.get_actor_location()
        n = lab(a)
        if loc.x < -8000:
            continue
        if -4100 < loc.y < -3220:
            road_fences.append([n, [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]])
            if re.match(r"FenceB0_", n):
                continue
            L("ROAD FENCE %s at %s" % (n, loc))
            setloc(a, loc.x, -3180.0, loc.z)
            res["fence"].append(["moved_to_pg_edge", n, loc.y, -3180])
    for nm, new_y in (("FenceB0_02", -3154.0), ("FenceB0_PillarEnd", -2956.0)):
        a = first(nm)
        if a:
            loc = a.get_actor_location()
            setloc(a, loc.x, new_y, loc.z)
            res["fence"].append(["exit_gap", nm, loc.y, new_y])
            L("moved %s y %.1f -> %.1f (open east exit)" % (nm, loc.y, new_y))
    res["fence"].append(["road_fences_found", road_fences])
    b0 = first("Bench_B0")
    if b0:
        loc = b0.get_actor_location()
        if -3600 < loc.y < -3250:
            setloc(b0, loc.x, -4000.0, loc.z)
            res["fence"].append(["bench_off_road", "Bench_B0", loc.y, -4000])
            L("moved Bench_B0 off drive lane")
    bt = first("Bench_B0_Trash")
    if bt:
        loc = bt.get_actor_location()
        if -3600 < loc.y < -3250:
            setloc(bt, loc.x, -3930.0, loc.z)
            L("moved Bench_B0_Trash off drive lane")
    for nm in (
        "S15_Car_W124", "S15_Car_Gaz24", "S15_Car_Vaz2106", "S15_Car_Lada2110",
        "S15_Car_CoveredCar", "S15_Car_Gaz3102",
    ):
        a = first(nm)
        if a:
            hide_named(a, "untextured S15 duplicate, replaced by meshy")
    park_order = [
        "S16G_Car_izh2715", "S16G_Car_gaz3110_volga", "S16G_Car_sedan_w124style",
        "S16G_Car_gaz24_volga", "S16G_Car_moskvich2141", "S16G_Car_passat_b3style",
        "S16G_Car_vaz2109", "S16G_Car_zaz968", "S16G_Car_niva2121",
        "S15_Car_Uaz469", "S15_Car_VAZ2104",
    ]
    xs = [-2000, -1500, -1000, -500, 0, 500, 1000, 1500, 2000, 3100, 3550]
    PARK_Y = -3280.0

    def long_axis_yaw(a):
        rot = a.get_actor_rotation()
        setrot(a, pitch=0, yaw=rot.yaw, roll=0)
        b1 = bnds(a)
        w1 = b1[1] - b1[0]
        setrot(a, pitch=0, yaw=rot.yaw + 90, roll=0)
        b2 = bnds(a)
        w2 = b2[1] - b2[0]
        if w2 >= w1:
            return rot.yaw + 90
        setrot(a, pitch=0, yaw=rot.yaw, roll=0)
        return rot.yaw

    for i, nm in enumerate(park_order):
        a = first(nm)
        if not a:
            L("park missing %s" % nm)
            continue
        unhide_named(a, "park along PG curb", col=True)
        try:
            a.set_actor_enable_collision(True)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    if "NoCollision" not in str(c.get_collision_profile_name()):
                        c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                except Exception:
                    pass
        except Exception:
            pass
        yaw = long_axis_yaw(a)
        setrot(a, pitch=0, yaw=yaw, roll=0)
        x = xs[i] if i < len(xs) else (2000 + (i - 8) * 450)
        setloc(a, x, PARK_Y, a.get_actor_location().z)
        sit_zmin(a, 0.0)
        res["cars"].append([nm, x, PARK_Y, zmin(a), yaw])
        L("parked %s at %.0f,%.0f zmin=%.1f yaw=%.1f" % (nm, x, PARK_Y, zmin(a), yaw))
    matiz = first("S15_Car_Matiz") or first("Matiz") or first("S16_Car_Matiz")
    if matiz:
        loc = matiz.get_actor_location()
        if abs(loc.y + 3420) > 400 or abs(loc.x - 2500) > 800:
            setloc(matiz, 2500.0, -3420.0, loc.z)
        sit_zmin(matiz, 0.0)
        ml = matiz.get_actor_location()
        res["cars"].append(["Matiz", "keep_lane", [round(ml.x,1), round(ml.y,1), round(ml.z,1)], zmin(matiz)])
        L("matiz at %s zmin=%s" % (ml, zmin(matiz)))
    PG = dict(x0=-2480, x1=2920, y0=-3180, y1=-1580)
    keep = set(park_order + ["S15_Car_Matiz"])
    for a in actors():
        n = lab(a)
        if not re.search(r"Car_|_Car|VAZ|Uaz|Matiz|Volga|Moskvich|Niva|Passat|Zaz|Izh|Gaz", n, re.I):
            continue
        loc = a.get_actor_location()
        if loc.x < -8000:
            continue
        if n in keep or n.startswith("S16G_Car_"):
            if n != "S15_Car_Matiz" and PG["x0"] <= loc.x <= PG["x1"] and PG["y0"] <= loc.y <= PG["y1"]:
                L("WARNING still on playground after park: %s %s" % (n, loc))
            continue
        if PG["x0"] <= loc.x <= PG["x1"] and PG["y0"] <= loc.y <= PG["y1"]:
            hide_named(a, "car on playground")
            res["cars"].append(["hid_on_pg", n])

def do_uaz_wheels():
    uaz = first("S15_Car_Uaz469")
    if uaz:
        khaki = U.LinearColor(0.25, 0.27, 0.14, 1.0)
        painted = 0
        for c in uaz.get_components_by_class(U.StaticMeshComponent):
            try:
                nslots = c.get_num_materials()
            except Exception:
                nslots = 8
            for i in range(int(nslots or 0)):
                try:
                    m = c.get_material(i)
                except Exception:
                    continue
                if not m:
                    continue
                mn = m.get_name()
                if re.search(r"Paint_body|Pain_bump|Body|Paint|Hull|Cabin", mn, re.I) and not re.search(r"Glass|Tire|Rubber|Chrome|Light|Lamp|Window", mn, re.I):
                    rec = {"comp": c.get_name(), "mat": mn, "slot": i}
                    try:
                        try:
                            names = list(MEL.get_vector_parameter_names(m) or [])
                        except Exception:
                            names = ["BaseColor", "Color", "PaintColor", "Tint"]
                        for pn in names:
                            if re.search(r"Color|Tint|Albedo|Paint|Base", str(pn), re.I) or str(pn) in ("BaseColor", "Color"):
                                try:
                                    MEL.set_material_instance_vector_parameter_value(m, pn, khaki)
                                    rec["set"] = str(pn)
                                    painted += 1
                                except Exception as ex:
                                    rec["err"] = str(ex)
                        if "set" in rec:
                            try:
                                m.modify()
                                EAL.save_asset(m.get_path_name().rsplit(".", 1)[0])
                            except Exception:
                                pass
                    except Exception as ex:
                        rec["ex"] = str(ex)
                    res["uaz"].append(rec)
                    L("uaz mat %s" % rec)
        if painted == 0:
            mk = make_color_mat("M_UAZ_Khaki", (0.25, 0.27, 0.14), metal=0.15, rough=0.7)
            if mk:
                for c in uaz.get_components_by_class(U.StaticMeshComponent):
                    try:
                        nslots = c.get_num_materials()
                    except Exception:
                        nslots = 4
                    for i in range(int(nslots or 0)):
                        try:
                            m = c.get_material(i)
                            mn = m.get_name() if m else ""
                        except Exception:
                            continue
                        if re.search(r"Glass|Tire|Rubber|Chrome|Light|Lamp|Window|Wheel|Rim", mn, re.I):
                            continue
                        try:
                            dirty(uaz)
                            c.set_material(i, mk)
                            painted += 1
                        except Exception:
                            pass
                L("uaz fallback khaki slots=%d" % painted)
                res["uaz"].append({"fallback_slots": painted})
    v4 = first("S15_Car_VAZ2104")
    if v4:
        wheels = []
        for c in v4.get_components_by_class(U.StaticMeshComponent):
            n = c.get_name()
            sc = c.get_relative_scale3d()
            rec = {"comp": n, "rel_scale": [round(sc.x, 3), round(sc.y, 3), round(sc.z, 3)]}
            try:
                rec["mesh"] = c.static_mesh.get_name() if c.static_mesh else None
            except Exception:
                rec["mesh"] = None
            is_wheel = bool(re.search(r"Wheel|Tire|Disk|part0[3579]|part_0[3579]|_0[3579]$", n, re.I))
            rec["is_wheel"] = is_wheel
            if is_wheel or (abs(sc.x) > 1.4 or abs(sc.y) > 1.4 or abs(sc.z) > 1.4):
                wheels.append(c)
                rec["candidate"] = True
            res["wheels"].append(rec)
            L("2104 part %s" % rec)
        if len(wheels) < 4:
            for c in v4.get_components_by_class(U.StaticMeshComponent):
                L("2104 ALL comp %s scale=%s mesh=%s" % (
                    c.get_name(), c.get_relative_scale3d(),
                    c.static_mesh.get_name() if c.static_mesh else None,
                ))
        for c in wheels:
            sc = c.get_relative_scale3d()
            mx = max(abs(sc.x), abs(sc.y), abs(sc.z))
            dirty(v4)
            if mx > 1.15:
                c.set_relative_scale3d(U.Vector(1.0, 1.0, 1.0))
                L("2104 reset scale %s %.2f -> 1" % (c.get_name(), mx))
                res["wheels"].append(["reset", c.get_name(), mx])
        dirty(v4)
        sit_zmin(v4, 0.0)
        b = bnds(v4)
        h = b[5] - b[4]
        L("2104 after wheel fix height=%.1f bounds=%s" % (h, b))
        if h > 200:
            L("2104 still tall (%.1f)" % h)
            for a in all_named(lambda n: "2104" in n and re.search(r"Wheel|Tire", n, re.I)):
                sc = a.get_actor_scale3d()
                a.set_actor_scale3d(U.Vector(sc.x * 0.55, sc.y * 0.55, sc.z * 0.55))
                dirty(a)
                L("shrunk actor %s" % lab(a))
            sit_zmin(v4, 0.0)

section("desk_hall", do_desk_hall)
section("yard", do_yard)
section("uaz_wheels", do_uaz_wheels)

def do_asset_table():
    def list_disk_assets():
        roots = {
            "room_props": r"D:\asset\meshy\room_props",
            "room_props_blender": r"D:\asset\meshy\room_props\_blender",
            "podyezd_props": r"D:\asset\meshy\podyezd_props",
            "doors": r"D:\asset\meshy\doors",
            "doors_interior": r"D:\asset\meshy\doors_interior",
            "cars": r"D:\asset\meshy\cars",
            "textures_room": r"D:\asset\textures\room",
            "decals_podyezd": r"D:\asset\decals\podyezd",
            "decals_posters": r"D:\asset\decals\posters",
        }
        items = []
        for kind, root in roots.items():
            if not os.path.isdir(root):
                items.append({"kind": kind, "name": "(missing root)", "status": "root missing", "disk": root})
                continue
            sub = [d for d in sorted(os.listdir(root)) if not d.startswith(".")]
            if kind.startswith("textures") or kind.startswith("decals") or kind.endswith("blender"):
                for fn in sub:
                    items.append({"kind": kind, "name": fn, "disk": os.path.join(root, fn)})
            else:
                for fn in sub:
                    fp = os.path.join(root, fn)
                    if os.path.isdir(fp):
                        items.append({"kind": kind, "name": fn, "disk": fp})
                    elif fn.lower().endswith((".fbx", ".glb", ".png", ".jpg")):
                        items.append({"kind": kind, "name": fn, "disk": fp})
        return items
    content_names = set()
    for root in (
        "/Game/Dvor2007/ThirdParty/Meshy",
        "/Game/Dvor2007/Materials/Meshy",
        "/Game/Dvor2007/Textures",
        "/Game/Dvor2007",
    ):
        try:
            for pth in EAL.list_assets(root, True, False) or []:
                content_names.add(pth.rsplit("/", 1)[-1].lower())
        except Exception:
            pass
    placed = {}
    for a in actors():
        n = lab(a)
        meshes = []
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                if c.static_mesh:
                    meshes.append(c.static_mesh.get_name())
            except Exception:
                pass
        placed[n] = meshes
    for it in list_disk_assets():
        key = it["name"]
        key_l = re.sub(r"[^a-z0-9]+", "", key.lower())
        imported = False
        matched_content = []
        for cn in content_names:
            cn_l = re.sub(r"[^a-z0-9]+", "", cn.split("/")[-1].lower())
            if key_l and (key_l in cn_l or cn_l in key_l):
                imported = True
                matched_content.append(cn)
                if len(matched_content) >= 3:
                    break
        placed_where = []
        for an, meshes in placed.items():
            blob = (an + " " + " ".join(meshes)).lower()
            blob_l = re.sub(r"[^a-z0-9]+", "", blob)
            if key_l and key_l in blob_l:
                loca = None
                try:
                    aa = first(an)
                    if aa:
                        l = aa.get_actor_location()
                        loca = [round(l.x, 0), round(l.y, 0), round(l.z, 0)]
                except Exception:
                    pass
                placed_where.append({"actor": an, "loc": loca})
                if len(placed_where) >= 5:
                    break
        if placed_where:
            status = "placed"
        elif imported:
            status = "imported_not_placed"
        else:
            status = "not_imported"
        reason = ""
        if status == "imported_not_placed":
            if it["kind"] in ("textures_room", "decals_podyezd", "decals_posters"):
                reason = "texture/decal source; used via materials if an MI references it, otherwise unused"
            elif it["kind"] == "doors_interior" and "frame_painted" in key:
                reason = "frame mesh kept as spare trim; leaves use veneer/bathroom/white"
            elif it["kind"] == "room_props_blender":
                reason = "blender work file / source, runtime uses room_props meshes"
            else:
                reason = "imported but no matching actor in maps (not needed in this scene or pending placement)"
        elif status == "not_imported":
            if key.lower() in ("concept.jpg", "sheet.png", "readme.md", "_blender"):
                reason = "reference/sheet, not a runtime mesh"
            elif it["kind"] in ("textures_room", "decals_podyezd", "decals_posters"):
                reason = "source file; import only if a placed material needs it"
            else:
                reason = "not imported yet"
        it["status"] = status
        it["reason"] = reason
        it["content"] = matched_content[:3]
        it["placed"] = placed_where[:5]
        res["asset_table"].append(it)

section("asset_table", do_asset_table)
mid_save("final")
S.save()
L("SUMMARY hidden=%d unhidden=%d moved=%d spawned=%d skinned=%d cars=%d junk=%d imported=%d mats=%d" % (
    len(res["hidden"]), len(res["unhidden"]), len(res["moved"]), len(res["spawned"]),
    len(res["skinned"]), len(res["cars"]), len(res["junk"]), len(res["imported"]), len(res["mats"]),
))
path = os.path.join(OUT, "s17_fix3b.json")
try:
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
    L("wrote %s" % path)
except Exception as ex:
    L("json dump fail %s" % ex)
    try:
        slim = {k: res[k] for k in res if k != "log"}
        json.dump(slim, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
    except Exception as ex2:
        L("json dump2 %s" % ex2)
L("=== END s17_fix3b ===")
