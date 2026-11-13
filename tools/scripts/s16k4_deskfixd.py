# -*- coding: utf-8 -*-
"""s16k4_deskfixd: fit Matrix overlay into the Novax bezel.
lcd_screen bounds are offset, so PlaceOn landed at 676,-4561,796.
Hide the loose lcd_screen label, spawn a tight dummy plane at the body
front face (sized so SizeFrac 0.62 yields a 17-inch 4:3 panel),
move LGT_CRT_Glow in front of that face, QueryOnly collision so the
line trace in PlaceOn can hit the glass."""
import unreal as U, os, sys, json, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
res = {"log": [], "bounds": [], "moved": [], "spawned": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4D2 " + s)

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

def dump_bounds(a, tag):
    rec = {"tag": tag, "lb": lab(a), "loc": loc_xyz(a),
           "rot": [round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1), round(a.get_actor_rotation().roll,1)],
           "scale": xyz(a.get_actor_scale3d())}
    try:
        o, e = a.get_actor_bounds(False)
        rec["origin"] = xyz(o); rec["extent"] = xyz(e)
    except Exception as ex:
        rec["bounds_err"] = str(ex)
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            rec["mesh"] = sm.get_name() if sm else None
            rec["col"] = str(c.get_collision_enabled())
            try:
                b = c.bounds
                rec["comp_origin"] = xyz(b.origin)
                rec["comp_box_e"] = xyz(b.box_extent)
            except Exception:
                pass
    except Exception:
        pass
    res["bounds"].append(rec)
    L("bounds %s %s" % (tag, rec))
    return rec

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {lab(a): a for a in all_actors}

body = by.get("S16K_Mesh_LCD")
scr = by.get("CRT_Monitor")
glow = by.get("LGT_CRT_Glow")
if body:
    dump_bounds(body, "body")
if scr:
    dump_bounds(scr, "crt_monitor")
if glow:
    L("glow loc=%s cls=%s" % (loc_xyz(glow), glow.get_class().get_name()))

if not body:
    L("NO BODY")
    open(os.path.join(OUT, "s16k4_deskfixd.json"), "w", encoding="utf-8").write(json.dumps(res, indent=2, default=str))
    raise SystemExit(0)

# body world bounds
o, e = body.get_actor_bounds(False)
# player/chair is at more-negative Y; monitor faces the player => front is -Y
front = U.Vector(0, -1, 0)
# 17" 4:3 glass ~34.5 x 25.9 cm. PlaceOn uses W=HalfW*2*0.62, Hh=W*0.75.
# Dummy plane (engine 100x100, normal +Z) should be ~55.6 cm wide so 0.62*55.6=34.5.
BEZEL_W = 34.5
BEZEL_H = 25.9
SF = 0.62
DUMMY_W = BEZEL_W / SF   # 55.65
DUMMY_H = DUMMY_W * 0.75  # will match PlaceOn height formula
# screen center: horizontally at body origin X, vertically a bit above bounds centre (PlaceOn uses +0.12*extZ)
# sit just in front of the body's min-Y face (player side)
screen_z = o.z + e.z * 0.12
# the glass is in the upper half of a 17" LCD with stand — also clamp above the desk
screen_z = max(screen_z, o.z + 8.0)
face_y = o.y - e.y  # min Y face
# inset 0 so the dummy sits on the face; PlaceOn adds Front*0.6
dummy_loc = U.Vector(o.x, face_y - 1.0, screen_z)
# Plane normal +Z; PlaceOn uses MakeFromZY(Front, -Up) on the OVERLAY, not this dummy.
# For the dummy itself, make its bounds a thin slab facing -Y: rotate so plane +Z = -Y.
# Rotator from make_rot_from_z(front)
try:
    dummy_rot = U.MathLibrary.make_rot_from_z(front)
except Exception:
    dummy_rot = U.Rotator(pitch=90.0, yaw=-90.0, roll=0.0)
# scale: after rot, local XY should map to world width (X) and height (Z)
# make_rot_from_z(-Y): local Z -> -Y, local X/Y span the face plane (X and Z world)
dummy_scale = U.Vector(DUMMY_W / 100.0, DUMMY_H / 100.0, 0.02)

# relabel existing lcd_screen so PlaceOn does not use its offset bounds
if scr:
    ms = []
    try:
        for c in scr.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
    except Exception:
        pass
    if "lcd_screen" in ms or lab(scr) == "CRT_Monitor":
        scr.set_actor_label("S16K_Mesh_LCDScreen")
        # hide the offset glass mesh — the overlay will be the visible screen
        scr.set_actor_hidden_in_game(True)
        try:
            scr.set_actor_enable_collision(False)
        except Exception:
            pass
        L("relabeled/hid old CRT_Monitor lcd_screen %s" % ms)

# also strip DvorMatrixScreen tag from any non-dummy actor
for a in all_actors:
    n = lab(a)
    if n in ("S16K_Mesh_LCDScreen", "S16K_Mesh_LCD", "CRT_Monitor_OLD", "CRT_Monitor_OLDPLANE", "CRT_Monitor_DUP"):
        try:
            tags = [t for t in (a.tags or []) if str(t) not in ("DvorMatrixScreen", "DvorMatrixScreen")]
            a.tags = tags
        except Exception:
            pass

plane = U.load_asset("/Engine/BasicShapes/Plane")
# spawn or reuse dummy
dummy = by.get("CRT_Monitor_BezelProxy")
if dummy is None:
    # after relabel, CRT_Monitor name is free
    dummy = S.EAS.spawn_actor_from_class(U.StaticMeshActor, dummy_loc, dummy_rot)
    dummy.set_actor_label("CRT_Monitor")
    dummy.set_folder_path("Flat/Stage16K/Desk")
    dummy.tags = [U.Name("DvorMatrixScreen"), U.Name("DVOR_STAGE16K")]
    for c in dummy.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_editor_property("static_mesh", plane)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
            c.set_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY, U.CollisionResponse.BLOCK)
            c.set_cast_shadow(False)
            # unlit black so if the overlay is late it still looks like a screen, not a white plane
            blk = U.load_asset("/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/M_Screen") or U.load_asset("/Engine/EngineMaterials/DefaultMaterial")
            if blk:
                c.set_material(0, blk)
        except Exception as ex:
            L("dummy mesh %s" % ex)
    L("spawned CRT_Monitor dummy")
else:
    dummy.set_actor_label("CRT_Monitor")
    dummy.tags = [U.Name("DvorMatrixScreen"), U.Name("DVOR_STAGE16K")]

dummy.set_actor_location_and_rotation(dummy_loc, dummy_rot, False, False)
dummy.set_actor_scale3d(dummy_scale)
dummy.set_actor_hidden_in_game(False)
try:
    dummy.set_actor_enable_collision(True)
except Exception:
    pass
for c in dummy.get_components_by_class(U.PrimitiveComponent):
    try:
        c.set_editor_property("hidden_in_game", False)
        c.set_visibility(True, False)
        c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
    except Exception:
        pass
dump_bounds(dummy, "dummy")
res["spawned"].append(["CRT_Monitor", loc_xyz(dummy), xyz(dummy.get_actor_scale3d())])
L("dummy at %s rot=%s scale=%s" % (loc_xyz(dummy), [dummy.get_actor_rotation().pitch, dummy.get_actor_rotation().yaw, dummy.get_actor_rotation().roll], xyz(dummy.get_actor_scale3d())))

# move CRT glow light in front of the bezel (PlaceOn uses it as Toward)
if glow:
    glow_loc = U.Vector(dummy_loc.x, dummy_loc.y + front.y * 20.0, dummy_loc.z)
    try:
        glow.set_actor_location(glow_loc, False, False)
        res["moved"].append(["LGT_CRT_Glow", loc_xyz(glow)])
        L("moved LGT_CRT_Glow -> %s" % loc_xyz(glow))
    except Exception as ex:
        L("glow move %s" % ex)

# keep body visible
body.set_actor_hidden_in_game(False)
for c in body.get_components_by_class(U.PrimitiveComponent):
    try:
        c.set_editor_property("hidden_in_game", False)
        c.set_visibility(True, False)
    except Exception:
        pass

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

outp = os.path.join(OUT, "s16k4_deskfixd.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")