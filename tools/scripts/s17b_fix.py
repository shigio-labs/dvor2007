# -*- coding: utf-8 -*-
"""s17b: desk relayout, blender fridge, coat rack, parking gaps, matiz west lane,
garland on window wall, lime glow fix."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {
    "log": [], "imported": [], "mats": [], "assigned": [], "hidden": [], "unhidden": [],
    "moved": [], "spawned": [], "desk": [], "fridge": [], "coat": [], "garland": [],
    "cars": [], "lime": [], "lane": [], "matiz": [], "intersect": [], "notes": [], "saved": [],
}
EAL = U.EditorAssetLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
MEL = U.MaterialEditingLibrary
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"
FRIDGE_DEST = "/Game/Dvor2007/ThirdParty/Meshy/Room/FridgeS17b"
FLOOR_Z = 658.0
DESK_TOP = 754.0

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17B " + s)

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

def dump(a):
    loc = a.get_actor_location()
    rot = a.get_actor_rotation()
    b = bnds(a)
    hid = False
    try:
        hid = a.is_actor_hidden_in_game()
    except Exception:
        pass
    return {
        "name": lab(a),
        "loc": [round(loc.x, 2), round(loc.y, 2), round(loc.z, 2)],
        "rot": [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
        "aabb": [round(v, 2) for v in b],
        "hidden": hid,
    }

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
                if col:
                    try:
                        c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                    except Exception:
                        pass
                else:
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

def mid_save(tag):
    try:
        U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
        S.save()
        res["saved"].append(tag)
        L("saved %s" % tag)
    except Exception as ex:
        L("save fail %s %s" % (tag, ex))

def aabb_overlap(b1, b2, eps=0.8):
    return (b1[0] < b2[1] - eps and b1[1] > b2[0] + eps and
            b1[2] < b2[3] - eps and b1[3] > b2[2] + eps and
            b1[4] < b2[5] - eps and b1[5] > b2[4] + eps)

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
        vc = MEL.create_material_expression(mat, U.MaterialExpressionConstant3Vector, -350, 0)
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

def import_fbx(src, dest, name, combine=False, scale=100.0):
    path = dest + "/SM_" + name
    if EAL.does_asset_exist(path):
        L("fbx already %s" % path)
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
        o.import_materials = True
        o.import_textures = False
        o.import_animations = False
        o.mesh_type_to_import = U.FBXImportType.FBXIT_STATIC_MESH
        try:
            o.static_mesh_import_data.combine_meshes = bool(combine)
            o.static_mesh_import_data.auto_generate_collision = True
            o.static_mesh_import_data.import_uniform_scale = float(scale)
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

def assign_fridge_mats(mesh, mats):
    if not mesh:
        return
    try:
        n = int(mesh.get_num_sections(0)) if hasattr(mesh, "get_num_sections") else 8
    except Exception:
        n = 8
    try:
        n = max(n, mesh.get_static_materials() and len(mesh.get_static_materials()) or 0)
    except Exception:
        pass
    for i in range(0, max(n, 8)):
        try:
            cur = mesh.get_material(i)
        except Exception:
            break
        cname = cur.get_name() if cur else ""
        pick = mats.get("enamel")
        low = cname.lower()
        if "chrome" in low:
            pick = mats.get("chrome")
        elif "rubber" in low or "feet" in low:
            pick = mats.get("rubber")
        elif "wire" in low:
            pick = mats.get("wire")
        elif "interior" in low or "plastic" in low:
            pick = mats.get("interior")
        elif "dirt" in low or "foot" in low or "compress" in low:
            pick = mats.get("feet")
        if pick:
            try:
                mesh.modify()
                mesh.set_material(i, pick)
            except Exception as ex:
                L("set slot %s %s %s" % (mesh.get_name(), i, ex))
    try:
        EAL.save_asset(mesh.get_path_name().rsplit(".", 1)[0])
        res["assigned"].append([mesh.get_name(), "fridge_slots"])
    except Exception:
        pass

def find_hinge(door):
    for c in door.get_components_by_class(U.SceneComponent):
        n = c.get_name()
        if re.search(r"Hinge", n, re.I) and "Handle" not in n:
            return c
    return door.get_root_component()

def hide_leaf_visual(door):
    for c in door.get_components_by_class(U.StaticMeshComponent):
        n = c.get_name()
        if re.search(r"Leaf|Handle", n, re.I):
            try:
                c.set_hidden_in_game(True, False)
                c.set_visibility(False, False)
            except Exception:
                pass
            dirty(door)
            L("hide leaf/handle visual on %s (%s)" % (lab(door), n))

def spawn_sm(sm, name, loc, rot, folder="Stage17b"):
    a = EAS.spawn_actor_from_object(sm, loc, rot)
    if a is None:
        L("spawn fail %s" % name)
        return None
    a.set_actor_label(name)
    try:
        a.set_folder_path(folder)
    except Exception:
        pass
    dirty(a)
    res["spawned"].append(name)
    L("spawned %s at %s" % (name, [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]))
    return a

def score_body(b):
    # want aabb close to x 808-863, y -4893--4831, z 658-803
    tx = (808.0, 863.0)
    ty = (-4893.0, -4831.0)
    tz = (658.0, 803.0)
    def span_err(got, want):
        return abs((got[1] - got[0]) - (want[1] - want[0])) + abs(((got[0]+got[1])/2) - ((want[0]+want[1])/2))
    return span_err((b[0], b[1]), tx) + span_err((b[2], b[3]), ty) + span_err((b[4], b[5]), tz)

def place_xy_sit(a, x, y, zsit):
    loc = a.get_actor_location()
    setloc(a, x, y, loc.z)
    sit_zmin(a, zsit)

# ---------------------------------------------------------------------------
L("=== START s17b_fix ===")

# ======================== DESK ========================
def do_desk():
    L("--- desk ---")
    # hide leftover cube / glare proxies if still visible
    for n, reason in (
        ("S16H_Desk_ScreenPanel", "glare panel"),
        ("CRT_Monitor_OLDPLANE", "old crt plane"),
        ("S16H_Desk_Keyboard", "cube keyboard"),
        ("S16H_Desk_Mouse", "cube mouse"),
        ("S16H_Desk_FairyBulb_00", "fairy cube"),
        ("S16H_Desk_FairyBulb_01", "fairy cube"),
        ("S16H_Desk_FairyBulb_02", "fairy cube"),
        ("S16H_Desk_FairyBulb_03", "fairy cube"),
        ("S16H_Desk_FairyBulb_04", "fairy cube"),
        ("S16H_Desk_FairyBulb_05", "fairy cube"),
    ):
        a = first(n)
        if a:
            hide_named(a, reason)
    # hide primitive book stacks if meshy stacks exist (avoid double stacks)
    meshy_l = first("S16K_Mesh_DeskBooks_L")
    meshy_r = first("S16K_Mesh_DeskBooks_R")
    if meshy_l or meshy_r:
        for a in all_named(lambda n: re.match(r"Books_Left_\d+$", n) or re.match(r"Books_Stack_\d+$", n)):
            hide_named(a, "primitive stack, using meshy DeskBooks")

    # Layout (desk X 570-788, Y -4585..-4505, top 754):
    # keyboard clear in front of LCD, mouse right, mug on surface beside keyboard,
    # book stacks only at far left/right ends.
    layout = {
        "S16K_Mesh_Keyboard": (720.0, -4572.0, DESK_TOP + 0.5),
        "S16K_Mesh_MousePad": (762.0, -4570.0, DESK_TOP + 0.5),
        "S16K_Mesh_Mouse": (762.0, -4569.0, DESK_TOP + 0.5),
        "S16K_Mesh_Mug": (688.0, -4570.0, DESK_TOP + 0.5),
        # far LEFT end
        "S16K_Mesh_DeskBooks_R": (590.0, -4555.0, DESK_TOP + 0.5),
        "S16K_Mesh_Books": (605.0, -4568.0, DESK_TOP + 0.5),  # if present, still at left, in front of left stack
        # far RIGHT end (over pedestal, back)
        "S16K_Mesh_DeskBooks_L": (775.0, -4550.0, DESK_TOP + 0.5),
        # papers mid-left, not on keyboard
        "S16K_Mesh_Papers": (655.0, -4540.0, DESK_TOP + 0.5),
        "S16K_Mesh_CDs": (640.0, -4568.0, DESK_TOP + 0.5),
        "S16K_Mesh_Jewels": (780.0, -4568.0, DESK_TOP + 0.5),
        "S16K_Mesh_Floppies": (780.0, -4538.0, DESK_TOP + 0.5),
        "S16K_Mesh_Phone": (745.0, -4548.0, DESK_TOP + 0.5),
        "S16K_Mesh_Ashtray": (700.0, -4546.0, DESK_TOP + 0.5),
    }
    # If Books would overlap left stack, keep only DeskBooks at ends and park Books further left-front only if space
    for n, (x, y, zsit) in layout.items():
        a = first(n)
        if not a:
            L("desk missing %s" % n)
            continue
        # unhide if hidden
        try:
            if a.is_actor_hidden_in_game():
                unhide_named(a, "desk relayout", col=False)
        except Exception:
            pass
        loc = a.get_actor_location()
        setloc(a, x, y, loc.z)
        sit_zmin(a, zsit)
        res["desk"].append(dump(a))
        L("desk place %s" % dump(a))

    # verify intersections among visible desk props (not the desk itself, not lamps high up)
    names = [
        "S16K_Mesh_Keyboard", "S16K_Mesh_MousePad", "S16K_Mesh_Mouse", "S16K_Mesh_Mug",
        "S16K_Mesh_DeskBooks_L", "S16K_Mesh_DeskBooks_R", "S16K_Mesh_Books",
        "S16K_Mesh_Papers", "S16K_Mesh_CDs", "S16K_Mesh_Jewels", "S16K_Mesh_Floppies",
        "S16K_Mesh_Phone", "S16K_Mesh_Ashtray", "S16K_Mesh_LCD", "S16K_Mesh_HDDClosed",
        "S16K_Mesh_HDDOpen", "INT_Cigarettes", "INT_Money", "PencilCup",
    ]
    items = []
    for n in names:
        a = first(n)
        if not a:
            continue
        try:
            if a.is_actor_hidden_in_game():
                continue
        except Exception:
            pass
        items.append((n, a, bnds(a)))
    # mouse may sit on pad — allow overlap between mouse and pad
    allow = {frozenset(("S16K_Mesh_Mouse", "S16K_Mesh_MousePad"))}
    hits = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            n1, a1, b1 = items[i]
            n2, a2, b2 = items[j]
            if frozenset((n1, n2)) in allow:
                continue
            if aabb_overlap(b1, b2, eps=1.0):
                hits.append([n1, n2, [round(v, 1) for v in b1], [round(v, 1) for v in b2]])
                L("INTERSECT %s vs %s" % (n1, n2))
    # nudge books/CDs if they still intersect keyboard or mug
    def nudge_off(mover_name, other_name, dx, dy):
        a = first(mover_name)
        b = first(other_name)
        if not a or not b:
            return
        for _ in range(6):
            if not aabb_overlap(bnds(a), bnds(b), eps=1.0):
                return
            loc = a.get_actor_location()
            setloc(a, loc.x + dx, loc.y + dy, loc.z)
            sit_zmin(a, DESK_TOP + 0.5)
            L("nudge %s off %s -> %s" % (mover_name, other_name, dump(a)))
    for n1, n2, _, _ in list(hits):
        if "Keyboard" in n1 or "Keyboard" in n2:
            k = n1 if "Keyboard" in n1 else n2
            o = n2 if k == n1 else n1
            if "Book" in o:
                nudge_off(o, k, -25.0 if "DeskBooks_R" in o or o.endswith("Books") else 25.0, 15.0)
            elif "Mug" in o:
                nudge_off(o, k, -18.0, 0.0)
            else:
                nudge_off(o, k, 0.0, 16.0)
        elif "Mug" in n1 or "Mug" in n2:
            m = n1 if "Mug" in n1 else n2
            o = n2 if m == n1 else n1
            if "Book" in o:
                nudge_off(o, m, -20.0, 12.0)
    # recheck
    hits2 = []
    items2 = [(n, first(n), bnds(first(n))) for n, _, _ in items if first(n)]
    for i in range(len(items2)):
        for j in range(i + 1, len(items2)):
            n1, a1, b1 = items2[i]
            n2, a2, b2 = items2[j]
            if not a1 or not a2:
                continue
            if frozenset((n1, n2)) in allow:
                continue
            b1, b2 = bnds(a1), bnds(a2)
            if aabb_overlap(b1, b2, eps=1.0):
                hits2.append([n1, n2])
                L("INTERSECT still %s vs %s" % (n1, n2))
    res["intersect"] = {"first": hits, "after": hits2}
    L("desk intersects first=%d after=%d" % (len(hits), len(hits2)))

# ======================== GARLAND ========================
def do_garland():
    L("--- garland ---")
    g = first("S16K_Mesh_Garland")
    if not g:
        L("garland missing")
        return
    try:
        if g.is_actor_hidden_in_game():
            unhide_named(g, "show garland on window wall", col=False)
    except Exception:
        pass
    # window wall y=-4496, window center x=540, cornice z=1080, window top ~915
    # mesh is a long thin strip (~130 x 1 x 9). Hang just below cornice, 8-10cm into the room.
    L("garland before %s" % dump(g))
    setrot(g, pitch=0.0, yaw=0.0, roll=0.0)
    setloc(g, 540.0, -4506.0, 1040.0)
    # if z extent is tiny or it's rotated wrong, try to keep it as a horizontal string
    b = bnds(g)
    L("garland after rot0 %s w=%.1f d=%.1f h=%.1f" % (dump(g), b[1]-b[0], b[3]-b[2], b[5]-b[4]))
    # if the long axis is not along X, try yaw 0 already; if height is the long axis, it's standing — rotate
    w, d, h = b[1]-b[0], b[3]-b[2], b[5]-b[4]
    if h > 40 and w < 40:
        setrot(g, pitch=0.0, yaw=0.0, roll=90.0)
        setloc(g, 540.0, -4506.0, 1040.0)
        L("garland rolled 90 %s" % dump(g))
    res["garland"].append(dump(g))

# ======================== COAT RACK ========================
def do_coat():
    L("--- coat rack ---")
    rack = first("S16K_Mesh_CoatRack")
    if not rack:
        L("coat rack missing")
        return
    try:
        if rack.is_actor_hidden_in_game():
            unhide_named(rack, "show coat rack", col=False)
    except Exception:
        pass
    L("rack before %s scale=%s" % (dump(rack), rack.get_actor_scale3d()))
    # wall at x=400, hall runs along Y. Want rack flush to wall, jackets hanging into +X, mid-hall near previous  y=-5008
    # try orientations and pick best: xmin near 400, xmax 420-520, y mid ~-5008, zmin either ~658 (standing) or ~760 (wall rail)
    best = None
    trials = []
    for yaw in (0.0, 90.0, 180.0, -90.0):
        for pitch, roll in ((0.0, 0.0), (0.0, 90.0), (90.0, 0.0)):
            setrot(rack, pitch=pitch, yaw=yaw, roll=roll)
            setloc(rack, 412.0, -5008.0, 800.0)
            b = bnds(rack)
            w, d, h = b[1]-b[0], b[3]-b[2], b[5]-b[4]
            # score: height should be significant (jackets), thin in X (not poking 1m into room), long-ish in Y
            score = 0.0
            score += abs((b[0]+b[1])/2 - 420.0) * 0.3
            score += abs((b[2]+b[3])/2 + 5008.0) * 0.3
            score += 80.0 if h < 40 else 0.0
            score += max(0.0, w - 70.0) * 2.0  # penalize deep into room
            score += max(0.0, 400.0 - b[0]) * 3.0  # penalize through the wall (xmin < 400)
            score += max(0.0, b[0] - 430.0) * 2.0  # floating off the wall
            trials.append(((pitch, yaw, roll), score, dump(rack)))
            if best is None or score < best[0]:
                best = (score, pitch, yaw, roll, b)
    pitch, yaw, roll = best[1], best[2], best[3]
    setrot(rack, pitch=pitch, yaw=yaw, roll=roll)
    # snap xmin to ~402 (almost flush), y center -5008
    b = bnds(rack)
    loc = rack.get_actor_location()
    dx = 402.0 - b[0]
    dy = -5008.0 - (b[2]+b[3])/2
    # if standing (zmin near a mid value), sit on floor; if wall rail, keep hanging
    setloc(rack, loc.x + dx, loc.y + dy, loc.z)
    b = bnds(rack)
    if b[4] < 720:
        sit_zmin(rack, FLOOR_Z)
    L("rack chosen pitch=%.0f yaw=%.0f roll=%.0f %s (score %.1f)" % (pitch, yaw, roll, dump(rack), best[0]))
    res["coat"].append({"rack": dump(rack), "trials": [(t[0], t[1]) for t in trials]})

    # sneakers on the floor beneath the rack
    b = bnds(rack)
    cx = min(max((b[0]+b[1])/2, 415.0), 450.0)
    cy = (b[2]+b[3])/2
    sneaker_spots = [
        ("S16K_Mesh_Sneaker1", cx - 16.0, cy - 8.0),
        ("S16K_Mesh_Sneaker2", cx + 8.0, cy + 6.0),
        ("S16K_Mesh_Sneaker3", cx - 4.0, cy + 18.0),
        ("F8_Hall_Sneakers_A", cx - 18.0, cy - 22.0),
        ("F8_Hall_Sneakers_B", cx + 14.0, cy - 20.0),
    ]
    for n, x, y in sneaker_spots:
        a = first(n)
        if not a:
            continue
        try:
            if a.is_actor_hidden_in_game() and n.startswith("S16K"):
                unhide_named(a, "sneakers under rack", col=False)
            elif n.startswith("F8"):
                # keep F8 as extras if meshy sneakers exist; still place them neatly
                unhide_named(a, "sneakers under rack", col=False)
        except Exception:
            pass
        loc = a.get_actor_location()
        setrot(a, pitch=0.0, yaw=90.0 if "F8" in n else 0.0, roll=0.0)
        setloc(a, x, y, loc.z)
        sit_zmin(a, FLOOR_Z)
        L("sneaker %s" % dump(a))
        res["coat"].append(dump(a))

# ======================== FRIDGE ========================
def do_fridge():
    L("--- fridge ---")
    mats = {
        "enamel": make_color_mat("M_S17B_FridgeEnamel", (0.86, 0.87, 0.84), metal=0.08, rough=0.38),
        "interior": make_color_mat("M_S17B_FridgeInterior", (0.92, 0.93, 0.91), metal=0.0, rough=0.55),
        "chrome": make_color_mat("M_S17B_FridgeChrome", (0.78, 0.79, 0.80), metal=1.0, rough=0.12),
        "rubber": make_color_mat("M_S17B_FridgeRubber", (0.07, 0.07, 0.07), metal=0.0, rough=0.75),
        "wire": make_color_mat("M_S17B_FridgeWire", (0.55, 0.56, 0.58), metal=0.85, rough=0.35),
        "feet": make_color_mat("M_S17B_FridgeFeet", (0.12, 0.12, 0.12), metal=0.3, rough=0.7),
    }
    body_sm = import_fbx(r"D:\dvor2007_work\assets\fridge_s17b\SM_Fridge_Body.fbx", FRIDGE_DEST, "Fridge_Body", combine=False, scale=100.0)
    door_sm = import_fbx(r"D:\dvor2007_work\assets\fridge_s17b\SM_Fridge_Door.fbx", FRIDGE_DEST, "Fridge_Door", combine=False, scale=100.0)
    assign_fridge_mats(body_sm, mats)
    assign_fridge_mats(door_sm, mats)
    if not body_sm or not door_sm:
        L("fridge import failed body=%s door=%s" % (bool(body_sm), bool(door_sm)))
        res["notes"].append("fridge import failed")
        return

    # hide old cube assembly by exact names (keep S10_Fridge_Door actor)
    hide_list = [
        "S10_Fridge_Back", "S10_Fridge_SideL", "S10_Fridge_SideR", "S10_Fridge_Top",
        "S10_Fridge_Base", "S10_Fridge_Liner", "S10_Fridge_Freezer", "S10_Fridge_FreezerFlap",
        "S10_Fridge_Shelf1", "S10_Fridge_Shelf2", "S10_Fridge_Crisper",
        "S10_Fridge_DoorSkin", "S10_Fridge_DoorLiner",
        "S10_Fridge_DoorRack0", "S10_Fridge_DoorRackLip0",
        "S10_Fridge_DoorRack1", "S10_Fridge_DoorRackLip1",
        "S10_Fridge_Pot", "S10_Fridge_PotLid", "S10_Fridge_Bowl",
        "S10_Fridge_FoodBox", "S10_Fridge_Box2", "S10_Fridge_Coffee", "S10_Fridge_Vinegar",
    ]
    # also any unexpected S10_Fridge_* except the door actor
    for a in all_named(lambda n: n.startswith("S10_Fridge_") and n != "S10_Fridge_Door"):
        if lab(a) not in hide_list:
            hide_list.append(lab(a))
    for n in hide_list:
        a = first(n)
        if a:
            hide_named(a, "old cube fridge assembly")

    # hide previous spawned fridge if re-running
    for n in ("S17B_Fridge_Body", "S17B_Fridge_DoorSkin"):
        a = first(n)
        if a:
            hide_named(a, "replace previous s17b spawn")

    door_actor = first("S10_Fridge_Door")
    if door_actor:
        L("door actor before %s" % dump(door_actor))
        try:
            L("door OpenAngle=%s LeafSize=%s startOpen=%s" % (
                door_actor.get_editor_property("OpenAngle"),
                door_actor.get_editor_property("LeafSize"),
                door_actor.get_editor_property("bStartOpen"),
            ))
        except Exception as ex:
            L("door props %s" % ex)

    # spawn body, try orientations, snap to target aabb
    body = spawn_sm(body_sm, "S17B_Fridge_Body", U.Vector(835.0, -4862.0, FLOOR_Z), U.Rotator(pitch=0, yaw=90, roll=0), "Stage17b/Fridge")
    if body:
        best = None
        for yaw in (0.0, 90.0, 180.0, -90.0):
            setrot(body, pitch=0.0, yaw=yaw, roll=0.0)
            setloc(body, 835.0, -4862.0, FLOOR_Z)
            sit_zmin(body, FLOOR_Z)
            # translate so center y=-4862 and back (xmin) ~808
            b = bnds(body)
            loc = body.get_actor_location()
            dy = -4862.0 - (b[2] + b[3]) / 2.0
            dx = 808.0 - b[0]
            setloc(body, loc.x + dx, loc.y + dy, loc.z)
            sit_zmin(body, FLOOR_Z)
            sc = score_body(bnds(body))
            L("body yaw=%s aabb=%s score=%.1f" % (yaw, [round(v, 1) for v in bnds(body)], sc))
            if best is None or sc < best[0]:
                best = (sc, yaw, [round(v, 1) for v in bnds(body)])
        setrot(body, pitch=0.0, yaw=best[1], roll=0.0)
        setloc(body, 835.0, -4862.0, FLOOR_Z)
        sit_zmin(body, FLOOR_Z)
        b = bnds(body)
        loc = body.get_actor_location()
        setloc(body, loc.x + (808.0 - b[0]), loc.y + (-4862.0 - (b[2]+b[3])/2.0), loc.z)
        sit_zmin(body, FLOOR_Z)
        # collision on body (static)
        try:
            body.set_actor_enable_collision(True)
            for c in body.get_components_by_class(U.PrimitiveComponent):
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
        except Exception:
            pass
        dirty(body)
        L("body final yaw=%s %s" % (best[1], dump(body)))
        res["fridge"].append({"body": dump(body), "yaw": best[1], "score": best[0]})

    # wire new door to S10_Fridge_Door hinge, closed, OpenAngle -100
    if door_actor and door_sm:
        try:
            door_actor.set_editor_property("OpenAngle", -100.0)
        except Exception:
            try:
                door_actor.set_editor_property("open_angle", -100.0)
            except Exception as ex:
                L("set OpenAngle fail %s" % ex)
        try:
            door_actor.set_editor_property("bStartOpen", False)
        except Exception:
            try:
                door_actor.set_editor_property("start_open", False)
            except Exception:
                pass
        # resize leaf collision to ~ door size (X thick 6, Y width 60, Z height 137)
        try:
            door_actor.set_editor_property("LeafSize", U.Vector(6.0, 60.0, 137.0))
        except Exception as ex:
            L("LeafSize fail %s" % ex)
        dirty(door_actor)
        hide_leaf_visual(door_actor)

        hinge = find_hinge(door_actor)
        hloc = hinge.get_world_location() if hinge else door_actor.get_actor_location()
        hrot = hinge.get_world_rotation() if hinge else door_actor.get_actor_rotation()
        L("hinge world loc=%s rot=%s" % (hloc, hrot))

        skin = spawn_sm(door_sm, "S17B_Fridge_DoorSkin", hloc, U.Rotator(pitch=0, yaw=hrot.yaw, roll=0), "Stage17b/Fridge")
        if skin:
            # try relative yaws so the closed door covers the cabinet front
            body_b = bnds(body) if body else [808, 863, -4893, -4831, FLOOR_Z, 803]
            bests = None
            for add_yaw in (0.0, 90.0, 180.0, -90.0):
                # detach-less: just set world yaw = hinge yaw + add
                setrot(skin, pitch=0.0, yaw=hrot.yaw + add_yaw, roll=0.0)
                setloc(skin, hloc.x, hloc.y, hloc.z)
                # sit so door zmin matches body zmin or body zmin+feet
                # do not sit independently if origin is hinge at floor+feet; just log
                sb = bnds(skin)
                # score: door should sit just in front of body (xmin near body xmax),
                # cover body Y, z overlap body, not huge, handle on +Y (right)
                err = 0.0
                err += abs(sb[0] - body_b[1]) * 2.0  # front flush
                err += abs(((sb[2]+sb[3])/2) - ((body_b[2]+body_b[3])/2)) * 1.5
                err += abs(sb[4] - body_b[4]) * 0.5
                err += max(0.0, 40.0 - (sb[3]-sb[2])) * 3.0  # width too small
                err += max(0.0, (sb[1]-sb[0]) - 20.0) * 2.0  # too deep
                L("door yawadd=%s aabb=%s err=%.1f" % (add_yaw, [round(v, 1) for v in sb], err))
                if bests is None or err < bests[0]:
                    bests = (err, add_yaw, [round(v, 1) for v in sb])
            setrot(skin, pitch=0.0, yaw=hrot.yaw + bests[1], roll=0.0)
            setloc(skin, hloc.x, hloc.y, hloc.z)
            # attach to hinge, keep world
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
                dirty(door_actor)
                L("attached door skin to hinge add_yaw=%s" % bests[1])
            except Exception as ex:
                L("attach fail %s" % ex)
            nocol(skin)
            L("door skin final %s" % dump(skin))
            res["fridge"].append({"skin": dump(skin), "add_yaw": bests[1], "err": bests[0]})
        res["fridge"].append({"door_actor": dump(door_actor), "open_angle": -100})

# ======================== PARKING ========================
def do_parking():
    L("--- parking ---")
    # leave gaps at x~700 and x~3550; row along playground south curb y=-3280; none on playground
    order = [
        ("S16G_Car_izh2715_kabluk", -2200.0, 0.0),
        ("S16G_Car_gaz3110_volga", -1750.0, 180.0),
        ("S16G_Car_sedan_w124style", -1300.0, 0.0),
        ("S16G_Car_gaz24_volga", -850.0, 0.0),
        ("S16G_Car_moskvich2141", -400.0, 0.0),
        ("S16G_Car_passat_b3style", 150.0, 180.0),
        # gap around x=700
        ("S16G_Car_vaz2109", 1150.0, 0.0),
        ("S16G_Car_zaz968", 1550.0, 0.0),
        ("S16G_Car_niva2121", 2000.0, 0.0),
        ("S15_Car_Uaz469", 2450.0, 0.0),
        ("S15_Car_VAZ2104", 2900.0, 0.0),
    ]
    Y = -3280.0
    for n, x, yaw in order:
        a = first(n)
        if not a:
            # izh alias
            if "izh" in n:
                a = first("S16G_Car_izh2715") or first("S16G_Car_izh2715_kabluk")
        if not a:
            L("car missing %s" % n)
            continue
        unhide_named(a, "park along curb with route gaps", col=True)
        setrot(a, pitch=0.0, yaw=yaw, roll=0.0)
        loc = a.get_actor_location()
        setloc(a, x, Y, loc.z)
        sit_zmin(a, 0.0)
        L("park %s" % dump(a))
        res["cars"].append(dump(a))

    # verify gaps and no cars on playground (y > -3180 and x in playground)
    for a in actors():
        n = lab(a)
        if not re.search(r"S16G_Car_|S15_Car_|S16K_Car_|Matiz", n):
            continue
        if "Matiz" in n:
            continue
        try:
            if a.is_actor_hidden_in_game():
                continue
        except Exception:
            pass
        b = bnds(a)
        loc = a.get_actor_location()
        # on playground?
        if b[3] > -3180 and b[1] > -80 and b[0] < 2920 and b[5] > -10 and loc.z < 200:
            L("WARN car on playground? %s" % dump(a))
            # push south so ymax <= -3185
            dy = -3185.0 - b[3]
            setloc(a, loc.x, loc.y + dy, loc.z)
            sit_zmin(a, 0.0)
            L("pushed off playground %s" % dump(a))
        # blocks gap?
        for gx, gy0, gy1 in ((700.0, -3800.0, -3200.0), (3550.0, -4200.0, -800.0)):
            if b[0] < gx + 80 and b[1] > gx - 80 and b[2] < gy1 and b[3] > gy0:
                L("WARN car blocks gap x=%.0f %s" % (gx, dump(a)))

# ======================== LIME GLOW ========================
def do_lime():
    L("--- lime glow ---")
    suspects = []
    for a in actors():
        n = lab(a)
        loc = a.get_actor_location()
        # mid-yard / playground
        if not (-200 < loc.x < 3500 and -4000 < loc.y < -1000 and loc.z < 400):
            if not re.search(r"Basket|Goal|PG_Bar|Playground_Basket", n, re.I):
                continue
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                mats = []
                try:
                    nslots = c.get_num_materials()
                except Exception:
                    nslots = 4
                for i in range(max(int(nslots or 0), 1)):
                    try:
                        m = c.get_material(i)
                    except Exception:
                        m = None
                    if not m:
                        continue
                    mn = m.get_name()
                    info = {"actor": n, "comp": c.get_name(), "mat": mn, "slot": i,
                            "loc": [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]}
                    # inspect MI / material emissive
                    em = None
                    try:
                        em = MEL.get_material_instance_vector_parameter_value(m, "EmissiveColor")
                    except Exception:
                        pass
                    try:
                        ev = MEL.get_material_instance_scalar_parameter_value(m, "Emissive")
                        info["emissive_s"] = ev
                    except Exception:
                        pass
                    try:
                        ev = MEL.get_material_instance_scalar_parameter_value(m, "EmissiveStrength")
                        info["emissive_str"] = ev
                    except Exception:
                        pass
                    if em is not None:
                        info["emissive"] = [em.r, em.g, em.b, em.a]
                    # unlit / emissive / lime-ish name
                    if re.search(r"Emissive|Unlit|Lime|Neon|Glow|Goal|Basket", mn, re.I) or em is not None:
                        suspects.append(info)
                    # also flag bright-green default colors if we can
                if re.search(r"Basket|Goal|PG_Bar|Debug|Unlit|Emissive|Rect", n, re.I):
                    suspects.append({"actor": n, "comp": c.get_name(), "mat": "?", "loc": [round(loc.x,1),round(loc.y,1),round(loc.z,1)], "flag": "name"})
            except Exception as ex:
                L("lime insp fail %s %s" % (n, ex))
    L("lime suspects %d" % len(suspects))
    for s in suspects:
        L("  suspect %s" % s)
    res["lime"].append({"suspects": suspects})

    # Fix PG_Basket / S16_PG_Bars and any mid-yard actor with emissive
    dull = make_color_mat("M_S17B_PlaygroundMetal", (0.25, 0.26, 0.24), metal=0.4, rough=0.65)
    wood = make_color_mat("M_S17B_Backboard", (0.35, 0.28, 0.18), metal=0.0, rough=0.7)
    fixed = set()
    for a in all_named(lambda n: re.search(r"PG_Basket|S16_PG_Bars|Playground_Basket|Goal", n, re.I)):
        L("lime target %s %s" % (lab(a), dump(a)))
        for c in a.get_components_by_class(U.MeshComponent):
            try:
                nslots = 0
                try:
                    nslots = int(c.get_num_materials() or 0)
                except Exception:
                    nslots = 4
                for i in range(max(nslots, 1)):
                    try:
                        m = c.get_material(i)
                        mn = m.get_name() if m else ""
                        # if MI, zero emissive
                        try:
                            MEL.set_material_instance_vector_parameter_value(m, "EmissiveColor", U.LinearColor(0, 0, 0, 1))
                            m.modify()
                            L("zeroed emissive on %s slot %d %s" % (lab(a), i, mn))
                        except Exception:
                            pass
                        # replace obviously unlit / worldgrid / lime / default
                        if (not m) or re.search(r"Unlit|Emissive|WorldGrid|BasicShape|Lime|DefaultMaterial|Material_0", mn, re.I):
                            pick = wood if (i == 0 or "board" in mn.lower()) else dull
                            try:
                                c.set_material(i, pick)
                                dirty(a)
                                L("replaced mat %s[%d] %s -> %s" % (lab(a), i, mn, pick.get_name() if pick else "?"))
                            except Exception as ex:
                                L("mat replace fail %s %s" % (lab(a), ex))
                    except Exception:
                        pass
            except Exception as ex:
                L("lime mesh fail %s %s" % (lab(a), ex))
        fixed.add(lab(a))
    # also any mid-yard primitive whose material is unlit/emissive
    for s in suspects:
        n = s.get("actor")
        if n in fixed:
            continue
        a = first(n)
        if not a:
            continue
        mn = str(s.get("mat", ""))
        if re.search(r"Unlit|Emissive|Lime|WorldGrid|BasicShape", mn, re.I) or s.get("emissive"):
            for c in a.get_components_by_class(U.MeshComponent):
                try:
                    # zero MI emissive
                    for i in range(4):
                        try:
                            m = c.get_material(i)
                            if not m:
                                continue
                            MEL.set_material_instance_vector_parameter_value(m, "EmissiveColor", U.LinearColor(0, 0, 0, 1))
                        except Exception:
                            pass
                    if re.search(r"Unlit|Emissive|Lime|WorldGrid|BasicShape", mn, re.I):
                        c.set_material(0, dull)
                        dirty(a)
                        L("fixed mid-yard glow %s mat %s" % (n, mn))
                except Exception:
                    pass
    res["lime"].append({"fixed": list(fixed)})

# ======================== MATIZ + LANE ========================
def do_matiz_lane():
    L("--- matiz + west lane ---")
    # inspect tracks / benches / fences in the drive lane
    lane_x0, lane_x1 = -2500.0, 2700.0
    lane_y = -3550.0
    lane_half = 120.0
    blockers = []
    for a in actors():
        n = lab(a)
        try:
            if a.is_actor_hidden_in_game():
                continue
        except Exception:
            pass
        loc = a.get_actor_location()
        if loc.x < -8000:
            continue
        b = bnds(a)
        if b[1] < lane_x0 or b[0] > lane_x1:
            continue
        if b[3] < lane_y - lane_half or b[2] > lane_y + lane_half:
            continue
        if b[5] < 0 or b[4] > 220:
            continue
        # skip ground / landscape / roads / the matiz itself / hidden volumes
        if re.search(r"Landscape|Ground|Asphalt|Road_Mesh|Floor|Volume|PostProcess|Sky|Fog|Exponential|Brush|NavM|LGT_|EXPO_|Capture|PlayerStart|Audio|S16_Track", n, re.I):
            # still log tracks
            if re.search(r"S16_Track", n, re.I):
                col_on = False
                try:
                    col_on = a.actor_enable_collision
                except Exception:
                    pass
                L("TRACK in lane %s col=%s %s" % (n, col_on, dump(a)))
                # disable collision on tracks if they block (they have huge bounds)
                try:
                    nocol(a)
                    L("nocol track %s" % n)
                except Exception:
                    pass
            continue
        blockers.append((n, dump(a)))
        L("LANE actor %s" % dump(a))
    res["lane"].append({"before": blockers})

    # move leftover fences / benches / trash that sit in the lane (exact names)
    move_south = []
    for n, d in blockers:
        if re.search(r"Fence|Bench|Trash|Dumpster|Barrel|Cone|Sign|Kiosk|Prop|Mailbox|Panel", n, re.I) and not re.search(r"Block_|Building|Tower|Entrance", n, re.I):
            move_south.append(n)
    for n in move_south:
        a = first(n)
        if not a:
            continue
        loc = a.get_actor_location()
        b = bnds(a)
        # push so ymax is south of the lane (y <= -3550-130 = -3680) OR north of it (ymin >= -3430)
        # prefer south toward building sidewalk if currently closer to south, else north toward parking
        midy = (b[2]+b[3])/2
        if midy > lane_y:
            # push north toward parking / curb
            dy = (-3430.0) - b[2]
            if dy < 0:
                dy = 0
        else:
            dy = (-3680.0) - b[3]
            if dy > 0:
                dy = 0
        if abs(dy) > 1:
            setloc(a, loc.x, loc.y + dy, loc.z)
            L("lane clear %s dy=%.1f -> %s" % (n, dy, dump(a)))
            res["lane"].append({"moved": dump(a), "dy": dy})

    # inspect west-end fences for an exit opening
    for a in actors():
        n = lab(a)
        if not re.search(r"Fence", n, re.I):
            continue
        loc = a.get_actor_location()
        if loc.x > -800 or loc.x < -4000:
            continue
        if not (-4300 < loc.y < -3000):
            continue
        L("WEST fence %s" % dump(a))

    matiz = first("S15_Car_Matiz") or first("Matiz")
    if not matiz:
        for a in actors():
            if re.search(r"Matiz|matiz", lab(a)):
                matiz = a
                break
    if not matiz:
        L("MATIZ NOT FOUND")
        return
    L("matiz before %s" % dump(matiz))
    try:
        if matiz.is_actor_hidden_in_game():
            unhide_named(matiz, "matiz drive west", col=True)
    except Exception:
        pass
    # face WEST (yaw 180), sit in the cleared lane, keep a mid-yard X so a west drive reaches the exit
    # do not use a runtime teleport in the playtest; this is a placement edit
    loc = matiz.get_actor_location()
    setrot(matiz, pitch=0.0, yaw=180.0, roll=0.0)
    # keep roughly current x if it's already in the east-mid yard, else 2500
    mx = loc.x if 1500 <= loc.x <= 3200 else 2500.0
    setloc(matiz, mx, -3550.0, loc.z)
    sit_zmin(matiz, 0.0)
    try:
        matiz.set_actor_enable_collision(True)
        for c in matiz.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
            except Exception:
                pass
    except Exception:
        pass
    dirty(matiz)
    L("matiz after %s" % dump(matiz))
    res["matiz"].append(dump(matiz))

# ---------------------------------------------------------------------------
try:
    do_desk()
    mid_save("desk")
except Exception as ex:
    L("SECTION desk FAIL %s" % ex)
try:
    do_garland()
except Exception as ex:
    L("SECTION garland FAIL %s" % ex)
try:
    do_coat()
    mid_save("interior")
except Exception as ex:
    L("SECTION coat FAIL %s" % ex)
try:
    do_fridge()
    mid_save("fridge")
except Exception as ex:
    L("SECTION fridge FAIL %s" % ex)
try:
    do_parking()
except Exception as ex:
    L("SECTION parking FAIL %s" % ex)
try:
    do_lime()
except Exception as ex:
    L("SECTION lime FAIL %s" % ex)
try:
    do_matiz_lane()
except Exception as ex:
    L("SECTION matiz FAIL %s" % ex)

mid_save("final")
path = os.path.join(OUT, "s17b_fix.json")
try:
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
except Exception as ex:
    L("json fail %s" % ex)
L("=== END s17b_fix hidden=%d moved=%d spawned=%d ===" % (len(res["hidden"]), len(res["moved"]), len(res["spawned"])))
