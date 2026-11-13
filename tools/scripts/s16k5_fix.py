# -*- coding: utf-8 -*-
"""s16k5_fix: rearrange desk (LCD at back/wall, screen to chair, keyboard in front,
mouse right, mug beside kb); hide pink cube on desk by name; hide all S16K_WinGlow_
and S16K_BalGlow_ by prefix; hide leftover in-game debug shape (yellow box)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "desk_inv": [], "moved": [], "hidden": [], "glow_hidden": [],
       "shapes": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K5 " + s)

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

def xyz(v, n=2):
    try:
        return [round(float(v.x), n), round(float(v.y), n), round(float(v.z), n)]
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

def bounds(a):
    o, e = a.get_actor_bounds(False)
    return o, e

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        res["hidden"].append([why, lab(a), a.get_name(), loc_xyz(a), meshes_mats(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def move_to(a, loc, rot=None, why=""):
    old = loc_xyz(a)
    if rot is not None:
        a.set_actor_location_and_rotation(loc, rot, False, False)
    else:
        a.set_actor_location(loc, False, False)
    rec = [why, lab(a), old, loc_xyz(a)]
    res["moved"].append(rec)
    L("move %s %s -> %s (%s)" % (lab(a), old, loc_xyz(a), why))

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in all_actors}
L("flat actors=%d" % len(all_actors))

# ---------------------------------------------------------------------------
# Inventory everything on the desk
# ---------------------------------------------------------------------------
desk = by.get("Desk_Top")
if not desk:
    L("NO Desk_Top")
else:
    o, e = bounds(desk)
    L("Desk_Top loc=%s origin=%s extent=%s xmin=%.1f xmax=%.1f ymin=%.1f ymax=%.1f ztop=%.1f" % (
        loc_xyz(desk), xyz(o), xyz(e), o.x-e.x, o.x+e.x, o.y-e.y, o.y+e.y, o.z+e.z))

desk_z = 759.0
if desk:
    o, e = bounds(desk)
    desk_z = o.z + e.z

for a in all_actors:
    t = a.get_actor_location()
    if not (520 <= t.x <= 900 and -4620 <= t.y <= -4480 and 680 <= t.z <= 900):
        continue
    hid = False
    try:
        # hidden_in_game on actor
        hid = bool(a.is_hidden())
    except Exception:
        pass
    try:
        hig = a.get_editor_property("hidden")
    except Exception:
        hig = None
    o, e = bounds(a)
    ms, mts = meshes_mats(a)
    rec = {"lb": lab(a), "name": a.get_name(), "loc": loc_xyz(a),
           "rot": [round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1), round(a.get_actor_rotation().roll,1)],
           "scale": xyz(a.get_actor_scale3d(), 4),
           "origin": xyz(o), "extent": xyz(e),
           "mesh": ms, "mat": mts, "editor_hidden": hid}
    res["desk_inv"].append(rec)
    L("DESK %s mesh=%s mat=%s loc=%s ext=%s hid=%s" % (lab(a), ms, mts, rec["loc"], rec["extent"], hid))

# ---------------------------------------------------------------------------
# (2) pink cube on the desk — identify and hide by name
# ---------------------------------------------------------------------------
PINK_MAT = re.compile(r"WorldGrid|DefaultMaterial|BasicShape|Material_0$|Eraser|Pink|Banknote|CigPack|Col_Book|Col_Desk|NONE", re.I)
# don't hide the desk itself or already-replaced hidden proxies we may re-touch
skip_hide = {"Desk_Top", "Desk_Pedestal", "Desk_LegL", "PencilCup"}
pink_found = []
for rec in res["desk_inv"]:
    n = rec["lb"]
    if n in skip_hide or n.startswith("S16K_Mesh_") or n.startswith("S9_") or n.startswith("S10_") or n.startswith("LGT_"):
        # still consider small Cube with solid/pink mat if it's an old INT or eraser
        pass
    is_cube = rec["mesh"] == ["Cube"] or rec["mesh"] == ["Cylinder"]
    mats = " ".join(rec["mat"] or [])
    # small box on the desk surface
    ext = rec["extent"] or [0,0,0]
    small = max(ext) < 15 and max(ext) > 0.05
    if is_cube and small and n not in skip_hide and not n.startswith("S16K_Mesh_"):
        # likely leftover primitive clutter (INT cubes, eraser, old books if not already hidden)
        pink_found.append(rec)
        L("CAND_PINK %s mat=%s ext=%s loc=%s" % (n, rec["mat"], ext, rec["loc"]))

# Prefer explicit eraser / pink / INT cube names; also any small Cube with Col_ or WorldGrid on the desk
for rec in pink_found:
    n = rec["lb"]
    mats = " ".join(rec["mat"] or [])
    look = n + " " + mats
    if re.search(r"Eraser|Rubber|Pink|INT_Money|INT_Cig|Banknote|CigPack", look, re.I) or \
       (rec["mesh"] == ["Cube"] and re.search(r"WorldGrid|BasicShape|DefaultMaterial|Col_Banknote|Col_Cig", mats, re.I)):
        if n in by:
            hide_actor(by[n], "pink_desk_cube")

# If nothing matched but we have a small pink-looking cube (solid color MI, cube, on desk, not furniture)
if not any(h[1] for h in res["hidden"] if h[0]=="pink_desk_cube"):
    for rec in pink_found:
        n = rec["lb"]
        if n.startswith(("Win", "Radiator", "S7_", "K_Win", "F8_", "Curtain", "Window")):
            continue
        if rec["mesh"] == ["Cube"] and n in by:
            hide_actor(by[n], "pink_desk_cube")
            L("fallback hide cube %s" % n)

# ---------------------------------------------------------------------------
# (1) Rearrange desk like a real workstation
# Wall / window is +Y (less negative, ~-4500). Chair / player is -Y (~-4620).
# LCD at the BACK (near wall), screen facing the chair (-Y).
# Keyboard in front of the screen (more -Y). Mouse to the right (+X). Mug beside kb.
# ---------------------------------------------------------------------------
do, de = bounds(desk) if desk else (U.Vector(679, -4545, 754), U.Vector(110, 40, 2))
desk_xmin, desk_xmax = do.x - de.x + 8.0, do.x + de.x - 8.0
desk_ymin, desk_ymax = do.y - de.y, do.y + de.y  # ymin = chair side, ymax = wall side
# keep off the window sill (sill ~-4514) and wall (~-4492)
wall_clear = -4522.0
back_y = min(desk_ymax - 4.0, wall_clear)
front_y = desk_ymin + 6.0
L("desk XY x=%.1f..%.1f y=%.1f..%.1f back_y=%.1f front_y=%.1f ztop=%.1f" % (
    desk_xmin, desk_xmax, desk_ymin, desk_ymax, back_y, front_y, desk_z))

body = by.get("S16K_Mesh_LCD")
glass = by.get("CRT_Monitor")
kb = by.get("S16K_Mesh_Keyboard")
mouse = by.get("S16K_Mesh_Mouse")
pad = by.get("S16K_Mesh_MousePad")
mug = by.get("S16K_Mesh_Mug")
spkL = by.get("S16K_Mesh_SpeakerL")
spkR = by.get("S16K_Mesh_SpeakerR")
lamp = by.get("S16K_Mesh_DeskLamp")
glow = by.get("LGT_CRT_Glow")

# Monitor: sit near the back edge, centered on the desk X (use current 720 if on desk)
mon_x = 720.0
if mon_x < desk_xmin or mon_x > desk_xmax:
    mon_x = (desk_xmin + desk_xmax) * 0.5
BODY_ROT = U.Rotator(pitch=0.0, yaw=180.0, roll=0.0)
# body depth ~19cm (extent Y 9.5); place so the BACK of the body is at back_y
# after yaw 180, body origin is mid-depth; back face is +Y (ymax)
# we want ymax ≈ back_y, so actor Y = back_y - extent_y
body_ext_y = 9.5
if body:
    _, be = bounds(body)
    body_ext_y = be.y
mon_y = back_y - body_ext_y - 1.0
mon_z = desk_z + 0.2
if body:
    # keep existing scale (0.01)
    move_to(body, U.Vector(mon_x, mon_y, mon_z), BODY_ROT, "lcd_back_of_desk")
    body.set_actor_hidden_in_game(False)
    for c in body.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_visibility(True, False)
        except Exception:
            pass
    bo, be = bounds(body)
    L("body after origin=%s ext=%s ymin=%.1f ymax=%.1f zmin=%.1f zmax=%.1f" % (
        xyz(bo), xyz(be), bo.y-be.y, bo.y+be.y, bo.z-be.z, bo.z+be.z))
    # if the stand isn't on the desk (zmin not near desk_z), nudge Z
    zmin = bo.z - be.z
    if abs(zmin - desk_z) > 3.0:
        dz = desk_z - zmin
        loc = body.get_actor_location()
        move_to(body, U.Vector(loc.x, loc.y, loc.z + dz), BODY_ROT, "lcd_sit_on_desk")
        bo, be = bounds(body)
        L("body resit zmin=%.1f zmax=%.1f" % (bo.z-be.z, bo.z+be.z))

if glass and body:
    move_to(glass, body.get_actor_location(), body.get_actor_rotation(), "lcd_screen_follow")
    glass.set_actor_hidden_in_game(False)
    try:
        glass.set_actor_enable_collision(True)
    except Exception:
        pass
    for c in glass.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_visibility(True, False)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception:
            pass
    go, ge = bounds(glass)
    L("glass origin=%s ext=%s" % (xyz(go), xyz(ge)))

# keyboard in front of the monitor (toward the chair, -Y)
# monitor front face = ymin of body
if body:
    bo, be = bounds(body)
    mon_front = bo.y - be.y  # more negative Y
else:
    mon_front = mon_y - 12.0
kb_x = mon_x
kb_half_y = 8.0
if kb:
    _, ke = bounds(kb)
    kb_half_y = max(ke.y, 6.0)
kb_y = mon_front - kb_half_y - 8.0
# keep on the desk
kb_y = max(front_y + 4.0, min(kb_y, mon_front - 6.0))
kb_z = desk_z + 0.5
# keyboard yaw: keys facing the player, so the front of the kb faces -Y / player.
# original spawn was (0, 8, 0) — almost yaw 0. Keep nearly aligned with desk, slight angle ok.
KB_ROT = U.Rotator(pitch=0.0, yaw=0.0, roll=0.0)
if kb:
    move_to(kb, U.Vector(kb_x, kb_y, kb_z), KB_ROT, "kb_in_front_of_lcd")
    _, ke = bounds(kb)
    L("kb after origin=%s ext=%s" % (xyz(kb.get_actor_bounds(False)[0]), xyz(ke)))

# mouse pad + mouse to the RIGHT of the keyboard (+X)
pad_x = kb_x + 42.0
pad_y = kb_y + 2.0
if pad_x > desk_xmax - 8:
    pad_x = desk_xmax - 10.0
if pad:
    move_to(pad, U.Vector(pad_x, pad_y, desk_z + 0.3), U.Rotator(0, 10, 0), "pad_right_of_kb")
if mouse:
    move_to(mouse, U.Vector(pad_x + 2.0, pad_y + 2.0, desk_z + 2.0), U.Rotator(0, 20, 0), "mouse_on_pad")

# mug beside the keyboard, on the LEFT (-X), on the desk
mug_x = kb_x - 32.0
mug_y = kb_y + 2.0
if mug_x < desk_xmin + 8:
    mug_x = desk_xmin + 10.0
if mug:
    move_to(mug, U.Vector(mug_x, mug_y, desk_z + 0.5), None, "mug_beside_kb")

# speakers at the back corners (beside the monitor, against the wall)
if spkL and body:
    move_to(spkL, U.Vector(mon_x - 48.0, mon_y + 4.0, desk_z + 0.5), U.Rotator(0, 180, 0), "spkL_back")
if spkR and body:
    move_to(spkR, U.Vector(min(mon_x + 48.0, desk_xmax - 6.0), mon_y + 4.0, desk_z + 0.5), U.Rotator(0, 180, 0), "spkR_back")

# CRT glow in front of the glass, toward the chair
if glow and glass:
    go, ge = bounds(glass)
    glow.set_actor_location(U.Vector(go.x, go.y - 18.0, go.z), False, False)
    res["moved"].append(["LGT_CRT_Glow", loc_xyz(glow)])
    L("glow -> %s" % loc_xyz(glow))

# leave lamp near the back-right if it's currently mid-desk; only nudge if it's intersecting the new kb
if lamp:
    lt = lamp.get_actor_location()
    if kb and abs(lt.x - kb_x) < 20 and abs(lt.y - kb_y) < 20:
        move_to(lamp, U.Vector(min(desk_xmax - 10.0, mon_x + 40.0), mon_y + 2.0, desk_z + 0.2), None, "lamp_clear_kb")

# ---------------------------------------------------------------------------
# (3) Hide all S16K_WinGlow_* and S16K_BalGlow_* (synthetic unfitted white squares)
# ---------------------------------------------------------------------------
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
yard = [a for a in S.EAS.get_all_level_actors() if alive(a)]
n_glow = 0
for a in yard:
    n = lab(a)
    if n.startswith("S16K_WinGlow_") or n.startswith("S16K_BalGlow_"):
        hide_actor(a, "winglow_unfitted")
        n_glow += 1
        res["glow_hidden"].append(n)
L("hidden glow cards %d" % n_glow)

# ---------------------------------------------------------------------------
# (4) Find and hide the yellow-green in-game wireframe mid-yard
# ---------------------------------------------------------------------------
# list remaining ShapeComponents with hidden_in_game=False
for a in yard:
    n = lab(a)
    cn = a.get_class().get_name()
    try:
        shapes = list(a.get_components_by_class(U.ShapeComponent))
    except Exception:
        shapes = []
    for c in shapes:
        try:
            hig = c.get_editor_property("hidden_in_game")
        except Exception:
            hig = None
        if hig is False:
            loc = None
            try:
                loc = xyz(c.get_world_location())
            except Exception:
                loc = loc_xyz(a)
            rec = {"actor": n, "cls": cn, "comp": c.get_name(), "ccls": c.get_class().get_name(),
                   "loc": loc, "hidden_in_game": hig}
            res["shapes"].append(rec)
            L("SHAPE vis %s.%s (%s) loc=%s" % (n, c.get_name(), rec["ccls"], loc))
            # hide the shape only, no propagate; re-show mesh children for peds/cars
            try:
                c.set_editor_property("hidden_in_game", True)
                res["hidden"].append(["debug_shape", n, c.get_name(), rec["ccls"], loc])
                L("hide shape %s.%s" % (n, c.get_name()))
            except Exception as ex:
                L("shape hide fail %s %s" % (n, ex))
            if cn in ("DvorPedestrian", "DvorDrivableCar", "DvorTrafficCar") or "Car" in cn or "Ped" in cn:
                for vc in a.get_components_by_class(U.MeshComponent):
                    try:
                        vc.set_editor_property("hidden_in_game", False)
                        vc.set_visibility(True, False)
                    except Exception:
                        pass

# also look for mid-yard actors with a lime/yellow unlit or debug material, or a visible Box/Cube wire
for a in yard:
    n = lab(a)
    t = a.get_actor_location()
    # mid-yard-ish (shot 20 was looking from 400,-3400 toward +Y)
    if not (-2000 <= t.x <= 2000 and -4200 <= t.y <= -2000):
        continue
    ms, mts = meshes_mats(a)
    if any(re.search(r"WorldGrid|BasicShape|Debug|Wire", m or "", re.I) for m in mts) and ms:
        if n.startswith("S16K_WinGlow") or n.startswith("S16K_BalGlow"):
            continue
        L("YARD_MAT %s mesh=%s mat=%s loc=%s" % (n, ms, mts, loc_xyz(a)))

# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------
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
        ok2 = U.EditorAssetLibrary.save_asset(path, False)
        res["saved"].append([name, str(ok), str(ok2)])
        L("saved %s %s %s" % (name, ok, ok2))
    except Exception as ex:
        L("save %s %s" % (name, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception:
    pass

outp = os.path.join(OUT, "s16k5_fix.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE moved=%d hidden=%d glow=%d shapes=%d" % (
    len(res["moved"]), len(res["hidden"]), len(res["glow_hidden"]), len(res["shapes"])))
print("OK")