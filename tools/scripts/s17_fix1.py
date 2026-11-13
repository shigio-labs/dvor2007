# -*- coding: utf-8 -*-
"""s17_fix1: wire existing Meshy Material_0; import car/door textures; first flat placement fixes."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "wired": [], "imported": [], "mats": [], "moved": [], "hidden": [], "assigned": [], "saved": []}
EAL = U.EditorAssetLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
MEL = U.MaterialEditingLibrary
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17F1 " + s)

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
        a.get_actor_location(); return True
    except Exception:
        return False

def dirty(a):
    try: a.modify()
    except Exception: pass
    try:
        pkg = a.get_outermost()
        if pkg:
            try: pkg.mark_package_dirty()
            except Exception:
                try: pkg.set_dirty_flag(True)
                except Exception: pass
    except Exception:
        pass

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
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        dirty(a)
        res["hidden"].append([lab(a), reason])
        L("hide %s (%s)" % (lab(a), reason))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def import_tex(src, dest, name, srgb=True, normal=False):
    path = dest + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not os.path.isfile(src):
        L("tex missing %s" % src); return None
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
        L("tex imp %s %s" % (name, ex)); return None
    tex = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if tex:
        try: tex.set_editor_property("srgb", bool(srgb) and not normal)
        except Exception: pass
        if normal:
            try: tex.set_editor_property("compression_settings", U.TextureCompressionSettings.TC_NORMALMAP)
            except Exception: pass
        try: EAL.save_asset(path)
        except Exception: pass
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
        L("mat_create %s %s" % (name, ex)); return None
    try:
        ts = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture = bc
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        if nrm:
            tn = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 220)
            tn.texture = nrm
            try: tn.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            except Exception: pass
            MEL.connect_material_property(tn, "RGB", U.MaterialProperty.MP_NORMAL)
        if rough:
            tr = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 440)
            tr.texture = rough
            try: tr.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception: pass
            MEL.connect_material_property(tr, "R", U.MaterialProperty.MP_ROUGHNESS)
        if metal:
            tm = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 660)
            tm.texture = metal
            try: tm.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception: pass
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

def wire_mat0_with_images(folder):
    """If folder has Material_0 + Image_0 (and optional normal/Image_1), connect them."""
    mat_path = None
    bc = nrm = rough = None
    try:
        assets = EAL.list_assets(folder, True, False) or []
    except Exception:
        return
    for p in assets:
        n = p.rsplit("/", 1)[-1]
        low = n.lower()
        try:
            a = EAL.load_asset(p)
        except Exception:
            continue
        if a is None:
            continue
        if n == "Material_0" or n.endswith("Material_0"):
            mat_path = p
            mat = a
        if "Image_0" in n or low.endswith("_base_color") or low.endswith("tex_base_color"):
            bc = a
        if n == "normal" or low.endswith("_normal") or "Image_2" in n:
            nrm = a
        if "Image_1" in n or "rough" in low:
            # Image_1 is often packed rough/metal or ORM; use as roughness
            if rough is None:
                rough = a
    if not mat_path or not bc:
        return
    mat = EAL.load_asset(mat_path)
    # skip if already has a texture sample with texture set
    try:
        exprs = MEL.get_material_expressions(mat) or []
        already = False
        for e in exprs:
            try:
                if getattr(e, "texture", None):
                    already = True
                    break
            except Exception:
                pass
        if already:
            L("mat0 already wired %s" % mat_path)
            return
    except Exception:
        pass
    try:
        mat.modify()
        ts = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture = bc
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        if nrm:
            tn = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 220)
            tn.texture = nrm
            try: tn.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            except Exception: pass
            MEL.connect_material_property(tn, "RGB", U.MaterialProperty.MP_NORMAL)
        if rough:
            tr = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 440)
            tr.texture = rough
            try: tr.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception: pass
            MEL.connect_material_property(tr, "R", U.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_asset(mat_path)
        res["wired"].append(mat_path)
        L("wired %s bc=%s nrm=%s rough=%s" % (mat_path, bool(bc), bool(nrm), bool(rough)))
    except Exception as ex:
        L("wire fail %s %s" % (mat_path, ex))

# ---------- load level ----------
try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

# 1) Wire existing Room + Podyezd Material_0 that already have Image_0
for root in (
    "/Game/Dvor2007/ThirdParty/Meshy/Room",
    "/Game/Dvor2007/ThirdParty/Meshy/Podyezd",
):
    try:
        # iterate subfolders by listing assets and grouping
        assets = EAL.list_assets(root, True, False) or []
    except Exception as ex:
        L("list %s %s" % (root, ex)); continue
    folders = set()
    for p in assets:
        if "Material_0" in p:
            folders.add(p.rsplit("/", 1)[0])
            # also parent if Materials/Material_0
            if p.rsplit("/", 2)[-2] == "Materials":
                folders.add(p.rsplit("/", 2)[0])
    for f in sorted(folders):
        wire_mat0_with_images(f)

# 2) Import textures + PBR for cars and doors, assign to SM
CARS = ["gaz24_volga","gaz3110_volga","izh2715_kabluk","moskvich2141","niva2121",
        "passat_b3style","sedan_w124style","vaz2109","zaz968"]
DOORS = ["apt_cheap_steel","apt_dermantin","apt_wood_painted","podyezd_steel_intercom"]

def do_set(kind, names, src_root, dest_root):
    for name in names:
        src = os.path.join(src_root, name)
        dest = dest_root + "/" + name
        bc = import_tex(os.path.join(src, "tex_base_color.png"), dest, "T_%s_BC" % name, True, False)
        nrm = import_tex(os.path.join(src, "tex_normal.png"), dest, "T_%s_N" % name, False, True)
        rg = import_tex(os.path.join(src, "tex_roughness.png"), dest, "T_%s_R" % name, False, False)
        mt = import_tex(os.path.join(src, "tex_metallic.png"), dest, "T_%s_M" % name, False, False)
        if not bc:
            L("no BC for %s" % name); continue
        mat = make_pbr("M_%s" % name, bc, nrm, rg, mt)
        # find SM
        sm = None
        for cand in (dest + "/SM_" + name, dest_root + "/" + name + "/SM_" + name):
            if EAL.does_asset_exist(cand):
                sm = EAL.load_asset(cand); break
        if sm is None:
            # search
            try:
                for p in (EAL.list_assets(dest_root + "/" + name, True, False) or []):
                    a = EAL.load_asset(p)
                    if isinstance(a, U.StaticMesh) and name in a.get_name():
                        sm = a; break
            except Exception:
                pass
        if sm and mat:
            set_mesh_mat(sm, mat)
        else:
            L("no SM or mat for %s sm=%s mat=%s" % (name, bool(sm), bool(mat)))

do_set("car", CARS, r"D:\asset\meshy\cars", "/Game/Dvor2007/ThirdParty/Meshy/Cars")
do_set("door", DOORS, r"D:\asset\meshy\doors", "/Game/Dvor2007/ThirdParty/Meshy/Doors")

# interior doors too (imported?)
INT_DOORS = ["bathroom_narrow","frame_painted","glass_panel","veneer_80s","white_solid_brass"]
# only if dest exists or we just make mats for later
for name in INT_DOORS:
    src = os.path.join(r"D:\asset\meshy\doors_interior", name)
    dest = "/Game/Dvor2007/ThirdParty/Meshy/DoorsInterior/" + name
    # skip full import of meshes this pass; only if SM already exists
    exists = False
    try:
        exists = bool(EAL.does_directory_exist(dest) or EAL.list_assets("/Game/Dvor2007/ThirdParty/Meshy/DoorsInterior", True, False))
    except Exception:
        pass
    if not exists:
        L("interior door not imported yet: " + name)
        continue

# 3) Placement fixes in the flat
actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in actors:
    by.setdefault(lab(a), []).append(a)

def first(name):
    return (by.get(name) or [None])[0]

# hide floating WorldGrid fairy cubes
for i in range(16):
    n = "S16H_Desk_FairyBulb_%02d" % i
    for a in by.get(n, []):
        hide_named(a, "worldgrid_fairy_cube")

# hang garland on the north (window) wall, not mid-air over the desk
g = first("S16K_Mesh_Garland")
if g:
    dirty(g)
    # wall near y=-4535 (cornice line), z under cornice
    g.set_actor_location(U.Vector(720.0, -4536.0, 980.0), False, True)
    g.set_actor_rotation(U.Rotator(0.0, 0.0, 0.0), False)
    dirty(g)
    res["moved"].append(["S16K_Mesh_Garland", [720.0, -4536.0, 980.0]])
    L("moved garland to window wall")

# hide leftover proxy desk chair (S16K_Mesh_Chair already sits on floor)
cd = first("Chair_Desk")
if cd:
    hide_named(cd, "replaced_by_S16K_Mesh_Chair")

# floating leftover chair leg
cl = first("S16K_Mesh_ChairLeg")
if cl:
    hide_named(cl, "stray_chair_leg")

# cube coat proxies next to ironing board — replace with generated rack on that wall
for n in ("Hall_CoatRail", "Hall_Coat"):
    for a in by.get(n, []):
        hide_named(a, "replaced_by_meshy_coatrack")

rack = first("S16K_Mesh_CoatRack")
if rack:
    dirty(rack)
    # hall wall next to ironing board (x=403 wall), jackets hanging, not over the bed
    rack.set_actor_location(U.Vector(404.0, -5008.0, 780.0), False, True)
    rack.set_actor_rotation(U.Rotator(0.0, 0.0, 0.0), False)
    dirty(rack)
    res["moved"].append(["S16K_Mesh_CoatRack", [404.0, -5008.0, 780.0]])
    L("moved coat rack to hall wall by ironing board")

# sneakers already at 462,-5080 (under that wall) — hide old F8 sneakers if they stack
for n in ("F8_Hall_Sneakers_A", "F8_Hall_Sneakers_B"):
    for a in by.get(n, []):
        hide_named(a, "replaced_by_meshy_sneakers")

# move media off the kitchen sideboard onto the desk
desk_targets = {
    "S16K_Mesh_CDs": (700.0, -4548.0, 759.0),
    "S16K_Mesh_Books": (690.0, -4558.0, 759.5),
    "S16K_Mesh_Jewels": (735.0, -4546.0, 759.0),
}
for n, loc in desk_targets.items():
    a = first(n)
    if not a:
        continue
    dirty(a)
    a.set_actor_location(U.Vector(*loc), False, True)
    dirty(a)
    res["moved"].append([n, list(loc)])
    L("moved %s to desk %s" % (n, loc))

# fridge door: replace PanelCore with enamel + existing door skin
fd = first("S10_Fridge_Door")
if fd:
    dirty(fd)
    enamel = EAL.load_asset("/Game/Dvor2007/Materials/Instances/MI_Col_MI_S10_FridgeEnamel") if EAL.does_asset_exist("/Game/Dvor2007/Materials/Instances/MI_Col_MI_S10_FridgeEnamel") else None
    if enamel:
        for c in fd.get_components_by_class(U.StaticMeshComponent):
            try:
                n = int(c.get_num_materials())
            except Exception:
                n = 1
            for i in range(max(n, 1)):
                try:
                    c.set_material(i, enamel)
                except Exception:
                    pass
        L("fridge door set to enamel")
        res["assigned"].append(["S10_Fridge_Door", "MI_Col_MI_S10_FridgeEnamel"])
    dirty(fd)

# if fridge is a DvorDoor-like, try to flip open angle so it opens outward
# S10_Fridge_Door is likely a child of a DvorDoor named S10_Fridge_Door / or the leaf itself
for a in actors:
    n = lab(a)
    if n == "S10_Fridge_Door" or n == "S10_Fridge":
        try:
            if hasattr(a, "open_angle") or True:
                # UPROPERTY OpenAngle
                try:
                    ang = a.get_editor_property("open_angle")
                    L("fridge OpenAngle was %s" % ang)
                    # if positive inward, flip
                    a.set_editor_property("open_angle", -abs(float(ang)) if ang else -90.0)
                    # hinged left: check actor yaw / hinge
                    dirty(a)
                    res["moved"].append(["fridge_open_angle", [ang, a.get_editor_property("open_angle")]])
                except Exception as ex:
                    L("fridge angle %s %s" % (n, ex))
        except Exception:
            pass

# sit fridge body to floor if zmin is 680 (22cm above 658) — leave for a dedicated fridge pass
# (body is a multi-actor assembly; moving only the door would break it)

# save
eal = EAL
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try: asset.modify()
            except Exception: pass
    except Exception as ex:
        L("load %s %s" % (p, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        ok = eal.save_asset(p)
        res["saved"].append([p, bool(ok)])
        L("save_asset %s ok=%s" % (p, ok))
    except Exception as ex:
        L("save fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE wired=%d imported=%d mats=%d moved=%d hidden=%d assigned=%d" % (
    len(res["wired"]), len(res["imported"]), len(res["mats"]), len(res["moved"]), len(res["hidden"]), len(res["assigned"])))
path = os.path.join(OUT, "s17_fix1.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
