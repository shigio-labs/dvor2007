# -*- coding: utf-8 -*-
"""s16k4_deskfixe: body/lcd_screen had roll=180 so the Novax mesh hung UNDER the desk
and the glass faced the window. Set roll=0 (keep yaw 180), snap glass to the body,
dump bounds, place the CRT_Monitor dummy on the player-facing bezel, move the glow."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
res = {"log": [], "bounds": [], "moved": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4E " + s)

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

def xyz(v, n=3):
    try:
        return [round(float(v.x), n), round(float(v.y), n), round(float(v.z), n)]
    except Exception:
        return None

def dump(a, tag):
    rec = {"tag": tag, "lb": lab(a), "loc": xyz(a.get_actor_location()),
           "rot": [round(a.get_actor_rotation().pitch,2), round(a.get_actor_rotation().yaw,2), round(a.get_actor_rotation().roll,2)],
           "scale": xyz(a.get_actor_scale3d(), 4)}
    try:
        o, e = a.get_actor_bounds(False)
        rec["origin"] = xyz(o); rec["extent"] = xyz(e)
        rec["zmin"] = round(o.z - e.z, 2); rec["zmax"] = round(o.z + e.z, 2)
        rec["ymin"] = round(o.y - e.y, 2); rec["ymax"] = round(o.y + e.y, 2)
    except Exception as ex:
        rec["err"] = str(ex)
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            rec["mesh"] = sm.get_name() if sm else None
            rec["col"] = str(c.get_collision_enabled())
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
# lcd_screen was relabeled S16K_Mesh_LCDScreen
glass = by.get("S16K_Mesh_LCDScreen") or by.get("CRT_Monitor")
dummy = by.get("CRT_Monitor")
# if dummy took the name, glass is LCDScreen
if dummy is glass:
    dummy = None
    # maybe the dummy is the Plane one
    for a in all_actors:
        if lab(a) == "CRT_Monitor":
            for c in a.get_components_by_class(U.StaticMeshComponent):
                sm = getattr(c, "static_mesh", None)
                if sm and sm.get_name() == "Plane":
                    dummy = a
                elif sm and sm.get_name() == "lcd_screen":
                    glass = a

L("body=%s glass=%s dummy=%s" % (lab(body) if body else None, lab(glass) if glass else None, lab(dummy) if dummy else None))
if body:
    dump(body, "body_before")

# sit on the desk, roll 0 so the mesh stands UP from the pivot, yaw 180 as authored
BODY_LOC = U.Vector(720.0, -4569.0, 759.0)
BODY_ROT = U.Rotator(pitch=0.0, yaw=180.0, roll=0.0)
if body:
    body.set_actor_location_and_rotation(BODY_LOC, BODY_ROT, False, False)
    body.set_actor_hidden_in_game(False)
    for c in body.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_visibility(True, False)
        except Exception:
            pass
    dump(body, "body_after")

if glass:
    glass.set_actor_location_and_rotation(BODY_LOC, BODY_ROT, False, False)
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
    # do NOT label glass CRT_Monitor yet; check bounds first
    if lab(glass) == "CRT_Monitor" and dummy is not glass:
        pass
    dump(glass, "glass_after")

# after rotation, decide dummy placement from body + glass bounds
bo = body.get_actor_bounds(False) if body else (None, None)
go = glass.get_actor_bounds(False) if glass else (None, None)

# Place the CRT_Monitor proxy at the glass bounds if they look like a bezel panel
# (thin in Y, size ~17"), else at the player-facing face of the body.
use_glass = False
if go[0] is not None:
    go_o, go_e = go
    # thin-screen if one horizontal extent is very small
    if min(go_e.x, go_e.y) < 2.0 and max(go_e.x, go_e.z) > 8.0:
        use_glass = True
        L("glass looks like a screen panel, will label it CRT_Monitor")

if use_glass and glass:
    # hide the plane dummy if present
    if dummy and dummy is not glass:
        dummy.set_actor_label("CRT_Monitor_PlaneDummy")
        dummy.set_actor_hidden_in_game(True)
        try:
            dummy.set_actor_enable_collision(False)
        except Exception:
            pass
        L("hid plane dummy")
    glass.set_actor_label("CRT_Monitor")
    tags = list(glass.tags) if glass.tags else []
    if "DvorMatrixScreen" not in [str(t) for t in tags]:
        tags.append(U.Name("DvorMatrixScreen"))
        glass.tags = tags
    L("labeled glass CRT_Monitor loc=%s bounds o=%s e=%s" % (xyz(glass.get_actor_location()), xyz(go[0]), xyz(go[1])))
    target = glass
else:
    # position dummy on player-facing face of the body (min or max Y, whichever is toward the chair)
    o, e = body.get_actor_bounds(False)
    chair = by.get("S16K_Mesh_Chair") or by.get("Chair_Desk")
    chair_y = chair.get_actor_location().y if chair else -4620.0
    # face closer to the chair
    y_min, y_max = o.y - e.y, o.y + e.y
    face_y = y_min if abs(y_min - chair_y) < abs(y_max - chair_y) else y_max
    front_sign = -1.0 if face_y < o.y else 1.0
    # glass slightly above centre
    loc = U.Vector(o.x, face_y + front_sign * 1.0, o.z + e.z * 0.12)
    front = U.Vector(0.0, float(front_sign), 0.0)
    try:
        rot = U.MathLibrary.make_rot_from_z(front)
    except Exception:
        rot = U.Rotator(pitch=90.0, yaw=0.0, roll=0.0)
    # size dummy so 0.62 * width ~= glass width or 34.5
    bezel_w = 34.5
    if go[0] is not None:
        bezel_w = max(go[1].x, go[1].z) * 2.0
    dummy_w = bezel_w / 0.62
    dummy_h = dummy_w * 0.75
    sc = U.Vector(dummy_w / 100.0, dummy_h / 100.0, 0.02)
    if dummy is None:
        plane = U.load_asset("/Engine/BasicShapes/Plane")
        dummy = S.EAS.spawn_actor_from_class(U.StaticMeshActor, loc, rot)
        dummy.set_folder_path("Flat/Stage16K/Desk")
        for c in dummy.get_components_by_class(U.StaticMeshComponent):
            try:
                c.set_editor_property("static_mesh", plane)
            except Exception:
                pass
        L("spawned dummy")
    dummy.set_actor_label("CRT_Monitor")
    dummy.tags = [U.Name("DvorMatrixScreen")]
    dummy.set_actor_location_and_rotation(loc, rot, False, False)
    dummy.set_actor_scale3d(sc)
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
    L("dummy at %s scale=%s" % (xyz(dummy.get_actor_location()), xyz(dummy.get_actor_scale3d(), 4)))
    if glass and lab(glass) == "CRT_Monitor":
        glass.set_actor_label("S16K_Mesh_LCDScreen")
    target = dummy
    dump(dummy, "dummy")

# move glow in front of the target toward the chair
glow = by.get("LGT_CRT_Glow")
if glow and target:
    o, e = target.get_actor_bounds(False)
    chair_y = -4620.0
    y = o.y - 18.0 if o.y > chair_y else o.y + 18.0
    # actually: glow should be on the player side of the glass
    if o.y > -4600:
        # glass is around -4566; player is -4620, glow at more negative Y
        y = (o.y - e.y) - 18.0
    glow.set_actor_location(U.Vector(o.x, y, o.z), False, False)
    res["moved"].append(["LGT_CRT_Glow", xyz(glow.get_actor_location())])
    L("glow -> %s" % xyz(glow.get_actor_location()))

dump(body, "body_final")
if glass:
    dump(glass, "glass_final")
if target:
    dump(target, "target_final")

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

outp = os.path.join(OUT, "s16k4_deskfixe.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")