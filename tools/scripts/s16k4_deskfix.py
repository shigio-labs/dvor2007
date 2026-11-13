# -*- coding: utf-8 -*-
"""s16k4_deskfix: mug off the keyboard; restore Novax LCD body + Matrix screen in the bezel;
assign Meshy/PBR mats to desk + all weak S16G/H/K flat props; snap/fix window glow cards;
hide leftover visible debug shapes. Named ops only. No bulk delete."""
import unreal as U, os, sys, json, math, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
MEL = U.MaterialEditingLibrary
res = {
    "log": [], "audit": [], "mats_assigned": [], "moved": [], "hidden": [],
    "spawned": [], "lcd": [], "glow": [], "debug": [], "desk": [], "saved": [],
}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4D " + s)

def alive(a):
    try:
        if a is None:
            return False
        a.get_actor_location()
        return True
    except Exception:
        return False

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return "?"

def cls(a):
    try:
        return a.get_class().get_name()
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

def rot_yp(a):
    try:
        r = a.get_actor_rotation()
        return [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)]
    except Exception:
        return None

def meshes_mats(a):
    ms, mts, slots = [], [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
            try:
                n = c.get_num_materials()
                for i in range(n):
                    m = c.get_material(i)
                    mts.append(m.get_name() if m else "NONE")
                    try:
                        slots.append(c.get_material_slot_names()[i] if hasattr(c, "get_material_slot_names") else i)
                    except Exception:
                        slots.append(i)
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

WEAK = re.compile(r"^(NONE|WorldGridMaterial|DefaultMaterial|Material_0|Material)$", re.I)

def is_weak_mat(name):
    return (not name) or WEAK.match(str(name)) or str(name) in ("WorldGridMaterial", "DefaultMaterial")

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        res["hidden"].append([why, lab(a), cls(a), loc_xyz(a)])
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

def load_mesh(path):
    try:
        if EAL.does_asset_exist(path):
            return U.load_asset(path)
    except Exception:
        pass
    return None

def list_folder_mats(folder):
    out = []
    try:
        for p in EAL.list_assets(folder, True, False) or []:
            # skip textures
            if re.search(r"_diff|_nor|_rough|_spec|_ao|_orm|_n\b|_d\b|Texture|T_", p.split("/")[-1], re.I) and not re.search(r"/M_|/MI_", p):
                # still allow if class is material
                pass
            try:
                a = EAL.load_asset(p)
            except Exception:
                continue
            if a is None:
                continue
            cn = a.get_class().get_name() if hasattr(a, "get_class") else ""
            if "Material" in cn:
                out.append(a)
    except Exception:
        pass
    return out

def mats_for_mesh(sm):
    if not sm:
        return []
    try:
        path = sm.get_path_name().split(".")[0]
        folder = path.rsplit("/", 1)[0]
        return list_folder_mats(folder)
    except Exception:
        return []

def assign_from_folder(a, why):
    changed = []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            cands = mats_for_mesh(sm)
            if not cands:
                continue
            n = c.get_num_materials()
            # prefer matching names to slot / mesh
            for i in range(n):
                cur = c.get_material(i)
                curname = cur.get_name() if cur else "NONE"
                if not is_weak_mat(curname) and "WorldGrid" not in curname:
                    continue
                pick = None
                # slot name?
                slot = ""
                try:
                    names = list(c.get_material_slot_names())
                    slot = str(names[i]) if i < len(names) else ""
                except Exception:
                    pass
                for m in cands:
                    mn = m.get_name()
                    if slot and (slot.lower() in mn.lower() or mn.lower() in slot.lower()):
                        pick = m
                        break
                if pick is None:
                    # skip M_Screen for body unless slot is screen
                    body_cands = [m for m in cands if not re.search(r"M_Screen|preview_matrix|lcd_screen", m.get_name(), re.I)]
                    pick = (body_cands or cands)[min(i, len(body_cands or cands) - 1)]
                if pick:
                    c.set_material(i, pick)
                    changed.append([lab(a), i, curname, pick.get_name()])
    except Exception as ex:
        L("assign_folder fail %s %s" % (lab(a), ex))
    if changed:
        res["mats_assigned"].extend([[why] + x for x in changed])
        L("mats %s %s" % (why, changed))
    return changed

def assign_named(a, mat, why, slot_re=None):
    if not mat or not a:
        return 0
    nset = 0
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            n = max(1, c.get_num_materials())
            for i in range(n):
                if slot_re:
                    slot = ""
                    try:
                        names = list(c.get_material_slot_names())
                        slot = str(names[i]) if i < len(names) else ""
                    except Exception:
                        pass
                    m = c.get_material(i)
                    mn = m.get_name() if m else ""
                    if not re.search(slot_re, slot + " " + mn, re.I):
                        # if no slot names, assign all weak
                        if slot or mn:
                            if not is_weak_mat(mn):
                                continue
                try:
                    old = c.get_material(i)
                    c.set_material(i, mat)
                    nset += 1
                    res["mats_assigned"].append([why, lab(a), i, old.get_name() if old else "NONE", mat.get_name()])
                except Exception:
                    pass
    except Exception as ex:
        L("assign_named fail %s %s" % (lab(a), ex))
    if nset:
        L("assign_named %s %s x%d" % (lab(a), why, nset))
    return nset

# ---------------------------------------------------------------------------
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W = U.EditorLevelLibrary.get_editor_world()
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in all_actors:
    by[lab(a)] = a
L("actors=%d" % len(all_actors))

# ---- audit every S16G/H/K in the flat (and desk-like originals)
desk_area = []
for a in all_actors:
    n = lab(a)
    t = a.get_actor_location()
    in_flat = (300 <= t.x <= 1200 and -5300 <= t.y <= -4300 and 600 <= t.z <= 1200) or n.startswith(("S16K_", "S16H_", "S16G_"))
    if not (n.startswith(("S16K_", "S16H_", "S16G_")) or re.search(r"Desk|Table_Room|S9_Table|S10_Desk|K_Desk", n, re.I)):
        if not (in_flat and re.search(r"Desk|Table|Book|Mug|Cup|Eraser|Laptop|HDD|Pad", n, re.I)):
            continue
    ms, mts = meshes_mats(a)
    hidden = None
    try:
        hidden = a.is_hidden()
    except Exception:
        try:
            hidden = a.get_editor_property("hidden")
        except Exception:
            pass
    rec = {"lb": n, "cls": cls(a), "loc": loc_xyz(a), "rot": rot_yp(a), "mesh": ms, "mat": mts,
           "hidden": hidden, "weak": any(is_weak_mat(m) for m in mts) or not mts}
    res["audit"].append(rec)
    if re.search(r"Desk|Table", n, re.I) or (ms and any(re.search(r"desk|table", m, re.I) for m in ms)):
        desk_area.append(rec)
        res["desk"].append(rec)

L("audit n=%d desk-like=%d weak=%d" % (len(res["audit"]), len(desk_area), sum(1 for r in res["audit"] if r["weak"])))

# ===========================================================================
# (b) LCD body + screen in bezel
# ===========================================================================
body = by.get("S16K_Mesh_LCD")
screen_actor = None
crt = by.get("CRT_Monitor")
# find lcd_screen mesh actors
for a in all_actors:
    n = lab(a)
    ms, mts = meshes_mats(a)
    if "lcd_screen" in ms or n in ("S16K_Mesh_LCDScreen", "S16K_LCD_Screen"):
        screen_actor = a
        L("found screen actor %s mesh=%s loc=%s hidden=%s" % (n, ms, loc_xyz(a), a))

body_mesh = load_mesh("/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/lcd_monitor_body")
screen_mesh = load_mesh("/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/lcd_screen")
L("body_mesh=%s screen_mesh=%s" % (body_mesh.get_name() if body_mesh else None, screen_mesh.get_name() if screen_mesh else None))

# target pose: sitting on the desk, facing the room (yaw 180 as originally placed)
BODY_LOC = U.Vector(720.0, -4569.0, 759.0)
BODY_ROT = U.Rotator(0, 180, 0)

if body:
    show_actor(body, "restore_novax_body")
    # keep current loc if already on the desk, else snap
    t = body.get_actor_location()
    if abs(t.z - 759) > 40 or t.y > -4500 or t.y < -4650:
        body.set_actor_location_and_rotation(BODY_LOC, BODY_ROT, False, False)
        res["moved"].append(["S16K_Mesh_LCD", loc_xyz(body)])
    else:
        # still face the room
        try:
            body.set_actor_rotation(BODY_ROT, False)
        except Exception:
            pass
    assign_from_folder(body, "lcd_body")
    # body must NOT steal the CRT_Monitor label (PlaceOn would use the whole case bounds)
    if lab(body) == "CRT_Monitor":
        body.set_actor_label("S16K_Mesh_LCD")
        L("relabeled body back to S16K_Mesh_LCD")
    res["lcd"].append(["body", loc_xyz(body), rot_yp(body), meshes_mats(body)])
else:
    if body_mesh:
        a = S.EAS.spawn_actor_from_class(U.StaticMeshActor, BODY_LOC, BODY_ROT)
        a.set_actor_label("S16K_Mesh_LCD")
        a.set_folder_path("Flat/Stage16K/Desk")
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_editor_property("static_mesh", body_mesh)
            except Exception:
                pass
        show_actor(a, "spawn_novax_body")
        assign_from_folder(a, "lcd_body")
        body = a
        by["S16K_Mesh_LCD"] = a
        res["spawned"].append(["S16K_Mesh_LCD", loc_xyz(a)])
        L("spawned S16K_Mesh_LCD")

# screen mesh: same transform as body (shared origin)
if screen_actor is None or (screen_actor and lab(screen_actor) == "CRT_Monitor" and "lcd_screen" not in meshes_mats(screen_actor)[0]):
    # existing CRT_Monitor may be a BasicShapes Plane — hide it after we spawn the real screen
    old_plane = crt
    if screen_mesh and body:
        loc = body.get_actor_location()
        rot = body.get_actor_rotation()
        a = S.EAS.spawn_actor_from_class(U.StaticMeshActor, loc, rot)
        a.set_actor_label("CRT_Monitor")
        a.set_folder_path("Flat/Stage16K/Desk")
        a.tags = [U.Name("DvorMatrixScreen"), U.Name("DVOR_STAGE16K")]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_editor_property("static_mesh", screen_mesh)
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                c.set_cast_shadow(False)
            except Exception:
                pass
        # try assign M_Screen / preview as a placeholder; runtime overlays M_DvorScreen
        preview = load_mesh("/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/M_Screen")
        if preview is None:
            try:
                preview = U.load_asset("/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/M_Screen")
            except Exception:
                preview = None
        if preview is None:
            try:
                preview = U.load_asset("/Game/Dvor2007/FX/Screen/M_DvorScreen")
            except Exception:
                preview = None
        if preview:
            assign_named(a, preview, "lcd_screen_mscreen")
        show_actor(a, "novax_screen_in_bezel")
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        screen_actor = a
        res["spawned"].append(["CRT_Monitor lcd_screen", loc_xyz(a)])
        L("spawned CRT_Monitor as novax lcd_screen at body transform")
        if old_plane and old_plane is not a and alive(old_plane):
            # hide the floating plane / old CRT
            if lab(old_plane) == "CRT_Monitor":
                old_plane.set_actor_label("CRT_Monitor_OLDPLANE")
            hide_actor(old_plane, "old_floating_screen_plane")
    elif screen_actor:
        L("using existing screen_actor")
else:
    # existing lcd_screen actor: snap to body, label CRT_Monitor
    if body and screen_actor:
        screen_actor.set_actor_location_and_rotation(body.get_actor_location(), body.get_actor_rotation(), False, False)
        screen_actor.set_actor_label("CRT_Monitor")
        tags = list(screen_actor.tags) if screen_actor.tags else []
        if "DvorMatrixScreen" not in [str(t) for t in tags]:
            tags.append(U.Name("DvorMatrixScreen"))
            screen_actor.tags = tags
        show_actor(screen_actor, "existing_lcd_screen")
        try:
            screen_actor.set_actor_enable_collision(False)
        except Exception:
            pass
        res["moved"].append(["CRT_Monitor/lcd_screen snapped to body", loc_xyz(screen_actor)])
        L("snapped existing lcd_screen to body and labeled CRT_Monitor")

# hide leftover old CRTs / white screen panel
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    n = lab(a)
    if n.startswith("CRT_Monitor_OLD") or n in ("S16H_Desk_ScreenPanel", "S16H_Desk_CRT"):
        hide_actor(a, "old_crt_or_white_panel")
    # if another actor is still labeled CRT_Monitor besides our screen, relabel
    if n == "CRT_Monitor" and a is not screen_actor and screen_actor:
        ms, _ = meshes_mats(a)
        if "lcd_screen" not in ms:
            a.set_actor_label("CRT_Monitor_DUP")
            hide_actor(a, "duplicate_crt_label")

if screen_actor:
    res["lcd"].append(["screen", lab(screen_actor), loc_xyz(screen_actor), rot_yp(screen_actor), meshes_mats(screen_actor)])
if body:
    res["lcd"].append(["body_final", loc_xyz(body), rot_yp(body), meshes_mats(body)])

# ===========================================================================
# (a) mug off the keyboard, onto the desk beside it
# ===========================================================================
kb = by.get("S16K_Mesh_Keyboard")
mug = by.get("S16K_Mesh_Mug")
# desk top Z: prefer a desk actor bounds, else 759
desk_z = 759.0
desk_actor = None
for cand in ("S9_Desk", "S10_Desk", "K_Desk", "Desk", "S16K_Mesh_Desk", "S16H_Desk", "Table_Room", "S9_Table", "S13_Desk"):
    if cand in by:
        desk_actor = by[cand]
        break
if desk_actor is None:
    for a in all_actors:
        n = lab(a)
        ms, _ = meshes_mats(a)
        if re.search(r"^(S9_|S10_|K_)?(Desk|Table)(_|$)", n) or any(re.search(r"desk|writing.?table|komp_stol", m, re.I) for m in ms):
            t = a.get_actor_location()
            if 500 <= t.x <= 900 and -4700 <= t.y <= -4400:
                desk_actor = a
                break
if desk_actor:
    try:
        o, e = desk_actor.get_actor_bounds(False)
        desk_z = o.z + e.z  # top
        res["desk"].append(["found", lab(desk_actor), loc_xyz(desk_actor), meshes_mats(desk_actor), "topZ", round(desk_z, 1)])
        L("desk actor %s topZ=%.1f" % (lab(desk_actor), desk_z))
        # (c) wood material if weak
        ms, mts = meshes_mats(desk_actor)
        if any(is_weak_mat(m) for m in mts) or not mts or any(re.search(r"pink|flat|WorldGrid|Default|Material_0", m, re.I) for m in mts):
            wood = None
            for p in (
                "/Game/Dvor2007/Materials/Instances/MI_Col_DeskWood",
                "/Game/Dvor2007/Materials/Instances/MI_Col_S13_ShelfWood",
                "/Game/Dvor2007/Materials/Instances/MI_Col_S13_Lacquer",
                "/Game/Dvor2007/Materials/Instances/MI_Col_S7_TableLaminate",
            ):
                if EAL.does_asset_exist(p):
                    wood = U.load_asset(p)
                    break
            if wood:
                assign_named(desk_actor, wood, "desk_wood")
    except Exception as ex:
        L("desk bounds %s" % ex)

if mug and kb:
    kt = kb.get_actor_location()
    mt = mug.get_actor_location()
    # place mug to the left of the keyboard (smaller X), same desk depth as keyboard, sat on the desk top
    # keyboard is ~40-45cm wide; leave a few cm gap
    new = U.Vector(kt.x - 32.0, kt.y + 4.0, max(desk_z, kt.z) + 0.5)
    mug.set_actor_location(new, False, False)
    res["moved"].append(["S16K_Mesh_Mug", xyz(mt), loc_xyz(mug)])
    L("moved mug %s -> %s (beside keyboard)" % (xyz(mt), loc_xyz(mug)))
elif mug:
    mt = mug.get_actor_location()
    mug.set_actor_location(U.Vector(678.0, -4545.0, desk_z + 0.5), False, False)
    res["moved"].append(["S16K_Mesh_Mug_fallback", xyz(mt), loc_xyz(mug)])

# ===========================================================================
# (c) + audit: materials for all S16G/H/K flat props; hide leftover cube proxies;
#     sit floating small props onto the desk/floor
# ===========================================================================
# hide leftover S16H cube proxies that were replaced by Meshy meshes (named)
PROXY_PREFIXES = (
    "S16H_Desk_Keyboard", "S16H_Desk_Mouse", "S16H_Desk_Speaker", "S16H_Desk_PowerStrip",
    "S16H_Desk_Cable", "S16H_Desk_EmptyBeer", "S16H_Desk_Soda", "S16H_Desk_ScreenPanel",
    "S16H_Desk_CRT", "S16H_Room_Disc_", "S16H_Room_Mess_", "S16H_Desk_FairyBulb",
    "S16H_Room_Book_", "S16H_Room_CeilLamp",  # cubes replaced by meshy books/chandelier
)
for a in all_actors:
    n = lab(a)
    if any(n.startswith(p) for p in PROXY_PREFIXES):
        ms, mts = meshes_mats(a)
        # only hide if it's still a Cube/Plane proxy
        if (not ms) or any(m in ("Cube", "Plane", "Sphere", "Cylinder") for m in ms):
            hide_actor(a, "replaced_cube_proxy")

FALLBACK_MI = {
    r"Book|books_stack|jewel": "/Game/Dvor2007/Materials/Instances/MI_Col_Book0",
    r"Papers|crumpled|newspaper": "/Game/Dvor2007/Materials/Instances/MI_Col_S13_Notebook",
    r"Phone|candybar": "/Game/Dvor2007/Materials/Instances/MI_Col_S13_PhoneBlack",
    r"Mug|Cup": "/Game/Dvor2007/Materials/Instances/MI_Col_CupGrey",
    r"MousePad|mouse_pad": "/Game/Dvor2007/Materials/Instances/MI_Col_MousePad",
    r"Speaker|Tower|Keyboard|Mouse|PowerStrip|HDD|hdd_|floppy|console": "/Game/Dvor2007/Materials/Instances/MI_Col_PlasticDark",
    r"Chair": "/Game/Dvor2007/Materials/Instances/MI_Col_S13_Lacquer",
    r"Sideboard": "/Game/Dvor2007/Materials/Instances/MI_Col_S13_LacquerDark",
    r"Ashtray": "/Game/Dvor2007/Materials/Instances/MI_Col_S12_JarLid",
    r"Skirting|Cornice": "/Game/Dvor2007/Materials/Instances/MI_Col_S13_ShelfWood",
}

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    n = lab(a)
    if not n.startswith(("S16K_", "S16H_", "S16G_")):
        continue
    # skip hidden proxies
    try:
        if a.is_hidden():
            continue
    except Exception:
        pass
    ms, mts = meshes_mats(a)
    weak = (not mts) or any(is_weak_mat(m) for m in mts)
    if weak:
        nset = assign_from_folder(a, "meshy_folder")
        if not nset:
            for pat, path in FALLBACK_MI.items():
                if re.search(pat, n + " " + " ".join(ms), re.I) and EAL.does_asset_exist(path):
                    assign_named(a, U.load_asset(path), "fallback_"+pat)
                    break

# sit obviously floating small desk clutter onto the desk (named, only clutter on the desk XY)
if kb:
    kloc = kb.get_actor_location()
    clutter_names = [n for n in by if re.search(r"S16K_Mesh_(Mug|Ashtray|Phone|Papers|Beer|Soda|Mouse|Keyboard|MousePad|Speaker|PowerStrip|CDs|Books|Jewels|Floppy|Hdd|Console|Eraser|Laptop|Pad|Notebook)", n)]
    for n in clutter_names:
        a = by[n]
        t = a.get_actor_location()
        # only if in desk footprint
        if abs(t.x - 720) < 180 and abs(t.y + 4555) < 120:
            if t.z > desk_z + 12 or t.z < desk_z - 8:
                newz = desk_z + 0.5
                a.set_actor_location(U.Vector(t.x, t.y, newz), False, False)
                res["moved"].append(["ground_clutter", n, xyz(t), loc_xyz(a)])
                L("ground %s z %.1f -> %.1f" % (n, t.z, newz))

# ===========================================================================
# Window glow regression: blown-white mid-air cards. Reset MIs to warm, modest strength;
# orient with make_rot_from_z facing the yard; snap to facade or hide named misses.
# ===========================================================================
warm = [
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_0", (1.0, 0.72, 0.38), 14.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_1", (1.0, 0.78, 0.48), 14.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_2", (1.0, 0.82, 0.55), 14.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_3", (1.0, 0.85, 0.62), 14.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_4", (0.95, 0.70, 0.42), 14.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinCool", (0.75, 0.85, 1.0), 11.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinTV", (0.45, 0.65, 1.0), 12.0),
    ("/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_BalBulb", (1.0, 0.88, 0.55), 8.0),
]
for path, rgb, strength in warm:
    if not EAL.does_asset_exist(path):
        continue
    mi = U.load_asset(path)
    emis = U.LinearColor(rgb[0] * strength, rgb[1] * strength, rgb[2] * strength, 1)
    col = U.LinearColor(rgb[0], rgb[1], rgb[2], 1)
    for vn, val in (("EmissiveColor", emis), ("Emissive", emis), ("GlowColor", emis), ("Color", col)):
        try:
            MEL.set_material_instance_vector_parameter_value(mi, vn, val)
        except Exception:
            pass
    for sn, val in (("EmissiveStrength", strength), ("EmissiveMask", 1.0), ("Intensity", strength), ("Glow", strength)):
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, sn, float(val))
        except Exception:
            pass
    try:
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
    except Exception:
        pass
    L("reset glow MI %s str=%.1f" % (path.split("/")[-1], strength))

# switch to courtyard for glow card transforms
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
yard_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
for a in yard_actors:
    n = lab(a)
    if not (n.startswith("S16K_WinGlow_") or n.startswith("S16K_BalGlow_")):
        continue
    t = a.get_actor_location()
    cx, cy = 0.0, -2500.0
    dx, dy = cx - t.x, cy - t.y
    d = math.sqrt(dx * dx + dy * dy) + 1e-3
    front = U.Vector(dx / d, dy / d, 0.0)
    try:
        rot = U.MathLibrary.make_rot_from_z(front)
    except Exception:
        yaw = math.degrees(math.atan2(front.y, front.x))
        rot = U.Rotator(pitch=90.0, yaw=yaw, roll=0.0)
    # 72 x 55 cm window card (engine plane is 100x100 in XY, normal +Z)
    is_bal = n.startswith("S16K_BalGlow_")
    if is_bal:
        a.set_actor_scale3d(U.Vector(0.20, 0.20, 1.0))
    else:
        a.set_actor_scale3d(U.Vector(0.72, 0.55, 1.0))
    a.set_actor_rotation(rot, False)
    # snap onto a wall: trace backward (away from yard) and forward
    start = U.Vector(t.x, t.y, t.z)
    back = U.Vector(t.x - front.x * 250.0, t.y - front.y * 250.0, t.z)
    hit_loc = None
    try:
        h = U.SystemLibrary.line_trace_single(
            W, start, back, U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [a],
            U.DrawDebugTrace.NONE, True)
        if h:
            tu = h.to_tuple()
            if tu and tu[0]:
                for idx in (5, 4, 2):
                    if len(tu) > idx and hasattr(tu[idx], "x"):
                        hit_loc = tu[idx]
                        break
    except Exception:
        pass
    if hit_loc is not None:
        # sit 8 cm toward the yard from the wall hit
        a.set_actor_location(U.Vector(hit_loc.x + front.x * 8.0, hit_loc.y + front.y * 8.0, t.z), False, False)
        res["glow"].append(["snapped", n, xyz(t), loc_xyz(a)])
    else:
        # no wall behind — this card is mid-air; hide it by name
        hide_actor(a, "winglow_midair")
        res["glow"].append(["hidden_midair", n, xyz(t)])
    try:
        a.set_actor_hidden_in_game(False) if hit_loc is not None else None
        for c in a.get_components_by_class(U.StaticMeshComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            c.set_cast_shadow(False)
    except Exception:
        pass

# leftover visible debug shapes (named)
for a in yard_actors:
    cn = cls(a)
    n = lab(a)
    try:
        comps = list(a.get_components_by_class(U.ShapeComponent))
    except Exception:
        comps = []
    for c in comps:
        try:
            hig = c.get_editor_property("hidden_in_game")
        except Exception:
            hig = None
        if hig is False:
            # don't hide root in a way that hides visuals: property only, no propagate
            try:
                c.set_editor_property("hidden_in_game", True)
                res["debug"].append([n, cn, c.get_name(), c.get_class().get_name(), loc_xyz(a)])
                L("hide shape %s.%s" % (n, c.get_name()))
            except Exception:
                pass
            # re-show visual children for peds/cars
            if cn in ("DvorPedestrian", "DvorDrivableCar", "DvorTrafficCar"):
                for vc in a.get_components_by_class(U.MeshComponent):
                    try:
                        vc.set_editor_property("hidden_in_game", False)
                        vc.set_visibility(True, False)
                    except Exception:
                        pass

# ===========================================================================
# Save all maps
# ===========================================================================
paths = [
    ("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
    ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
    ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P"),
]
for name, path in paths:
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
    except Exception as ex:
        L("set %s %s" % (name, ex))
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

outp = os.path.join(OUT, "s16k4_deskfix.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE moved=%d hidden=%d mats=%d spawned=%d glow=%d" % (
    len(res["moved"]), len(res["hidden"]), len(res["mats_assigned"]), len(res["spawned"]), len(res["glow"])))
print("OK")