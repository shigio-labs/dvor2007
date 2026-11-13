# -*- coding: utf-8 -*-
"""s16k3 targeted QA fix. No bulk deletes. Inventory prior destroy/hide; restore only
original content that was hidden (not S16K placeholders). Destroyed 108 were our own
S16K_PodProp duplicates on L_Flat -- not restored from stage16h_pre."""
import unreal as U, os, sys, json, re, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
TAG = "DVOR_STAGE16K"
res = {
    "log": [],
    "destroyed_108_inventory": [],
    "destroyed_were_original": False,
    "unhidden_original": [],
    "matiz_before": None,
    "matiz_after": None,
    "traces": {},
    "huge": [],
    "lcd": [],
    "polus_hidden": [],
    "door_overlaps": [],
    "curtain_overlaps": [],
    "nocol": [],
    "blobs_hidden": [],
    "debug_hidden": [],
    "fog": [],
    "volga": [],
    "tps": {},
}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K3 " + s)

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
        return ""

def cls(a):
    try:
        return a.get_class().get_name()
    except Exception:
        return ""

def levname(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return "?"

def loc_xyz(a):
    t = a.get_actor_location()
    return [round(t.x, 1), round(t.y, 1), round(t.z, 1)]

def rot_yp(a):
    r = a.get_actor_rotation()
    return [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)]

def meshes_mats(a):
    ms, mts = [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                sm = c.static_mesh
                if sm:
                    ms.append(sm.get_name())
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    mts.append(m.get_name() if m else "NONE")
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

def bounds_of(a):
    try:
        o, e = a.get_actor_bounds(False)
        return [round(o.x - e.x), round(o.x + e.x),
                round(o.y - e.y), round(o.y + e.y),
                round(o.z - e.z), round(o.z + e.z)], [round(e.x), round(e.y), round(e.z)]
    except Exception:
        return None, None

def contains_pt(b, x, y, z, pad=0):
    if not b:
        return False
    return (b[0] - pad <= x <= b[1] + pad and
            b[2] - pad <= y <= b[3] + pad and
            b[4] - pad <= z <= b[5] + pad)

def hide_actor(a, reason, bucket):
    lb = lab(a)
    t = loc_xyz(a)
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        try:
            a.set_is_temporarily_hidden_in_editor(True)
        except Exception:
            pass
        bucket.append([reason, lb, t, cls(a)])
        L("hide %s (%s)" % (lb, reason))
        return True
    except Exception as ex:
        L("hide-fail %s %s" % (lb, ex))
        return False

def unhide_actor(a, reason):
    lb = lab(a)
    try:
        a.set_actor_hidden_in_game(False)
        try:
            a.set_actor_enable_collision(True)
        except Exception:
            pass
        try:
            a.set_is_temporarily_hidden_in_editor(False)
        except Exception:
            pass
        res["unhidden_original"].append([reason, lb, loc_xyz(a), levname(a)])
        L("unhide %s (%s)" % (lb, reason))
        return True
    except Exception as ex:
        L("unhide-fail %s %s" % (lb, ex))
        return False

def nocol_actor(a, reason):
    lb = lab(a)
    try:
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                try:
                    c.set_collision_profile_name("NoCollision")
                except Exception:
                    pass
        res["nocol"].append([reason, lb, loc_xyz(a), cls(a)])
        L("nocol %s (%s)" % (lb, reason))
    except Exception as ex:
        L("nocol-fail %s %s" % (lb, ex))

def is_hidden(a):
    try:
        if a.is_hidden_ed():
            return True
    except Exception:
        pass
    try:
        return bool(a.get_editor_property("hidden"))
    except Exception:
        pass
    try:
        return a.get_actor_hidden_in_game() if hasattr(a, "get_actor_hidden_in_game") else False
    except Exception:
        return False

# ---------------------------------------------------------------------------
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W = U.EditorLevelLibrary.get_editor_world()

# Inventory of the 108 destroyed PodProps (from qa_fix1 log) -- all our S16K_ dups
fix1p = r"D:\dvor2007_work\auto\ed_s16k_qafix1_20261110_060943\s16k_qa_fix1.json"
try:
    d1 = json.load(open(fix1p, encoding="utf-8"))
    res["destroyed_108_inventory"] = d1.get("destroyed") or []
    origish = [x for x in res["destroyed_108_inventory"] if not str(x[1]).startswith("S16K_")]
    res["destroyed_were_original"] = len(origish) > 0
    L("destroyed_108 count=%d original=%s prefixes=S16K_PodProp on L_Flat only" % (
        len(res["destroyed_108_inventory"]), res["destroyed_were_original"]))
except Exception as ex:
    L("fix1 json " + str(ex))

# Unhide original content wrongly hidden by qa_fix2 (565). Keep S16K_Bush_/Trunk_ hidden.
# qa_fix2 may not have saved (map mtime 06:10 vs fix2 06:14); still unhide if hidden.
fix2p = r"D:\dvor2007_work\auto\ed_s16k_qafix2_20261110_061414\s16k_qa_fix2.json"
hide_labels = {}
try:
    d2 = json.load(open(fix2p, encoding="utf-8"))
    for item in d2.get("hidden") or []:
        # [reason, label, x, y, z]
        if len(item) >= 2:
            hide_labels.setdefault(item[1], item[0])
    L("fix2 hidden labels unique=%d" % len(hide_labels))
except Exception as ex:
    L("fix2 json " + str(ex))

for lev in ("L_Courtyard", "L_Flat"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        lb = lab(a)
        if lb.startswith("S16K_Bush_") or lb.startswith("S16K_Trunk_"):
            continue
        if lb in hide_labels:
            # unhide original / non-placeholder (includes Rain_Runtime, laundry, windows, mailboxes...)
            try:
                hidden = False
                try:
                    hidden = a.is_temporarily_hidden_in_editor() or a.get_editor_property("actor_hidden_in_game")
                except Exception:
                    try:
                        hidden = a.get_editor_property("hidden")
                    except Exception:
                        hidden = False
                # always re-enable visibility/collision for these labels; they are original content
                unhide_actor(a, "restore_fix2_false_positive:" + str(hide_labels[lb]))
            except Exception as ex:
                L("unhide loop " + lb + " " + str(ex))

# ---------------------------------------------------------------------------
# Probe helpers
def all_actors():
    out = []
    for lev in ("L_Courtyard", "L_Flat"):
        try:
            U.EditorLevelLibrary.set_current_level_by_name(lev)
        except Exception:
            continue
        for a in list(S.EAS.get_all_level_actors()):
            if alive(a):
                out.append(a)
    return out

def trace_down(x, y, z0=5000, z1=-200, ignore=None):
    ign = ignore or []
    try:
        h = U.SystemLibrary.line_trace_single(
            W, U.Vector(x, y, z0), U.Vector(x, y, z1),
            U.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ign, U.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        if not t or not t[0]:
            return {"hit": False, "from": z0}
        # (blocking, time, loc? depending on version)
        # to_tuple typically: blocking, impact_point is index... UE Python HitResult.to_tuple
        # s15 used t[4].z as impact Z
        impact = t[4] if len(t) > 4 else None
        actor = None
        comp = None
        try:
            actor = t[5] if len(t) > 5 else None
        except Exception:
            pass
        # also try named
        iz = impact.z if impact is not None else None
        al = lab(actor) if actor else "?"
        cn = ""
        try:
            cn = actor.get_class().get_name() if actor else ""
        except Exception:
            pass
        try:
            if hasattr(h, "to_tuple"):
                pass
        except Exception:
            pass
        return {"hit": True, "z": round(iz, 1) if iz is not None else None,
                "actor": al, "cls": cn, "from": z0}
    except Exception as ex:
        return {"hit": False, "err": str(ex), "from": z0}

# ---------------------------------------------------------------------------
# 1) MATIZ
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
matiz = None
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    if lab(a) == "S14_DrivableCar_Matiz" or cls(a) == "DvorDrivableCar":
        matiz = a
        if lab(a) == "S14_DrivableCar_Matiz":
            break

if matiz:
    b, e = bounds_of(matiz)
    sc = matiz.get_actor_scale3d()
    rh = None
    try:
        rh = matiz.get_editor_property("root_height")
    except Exception:
        try:
            rh = matiz.get_editor_property("RootHeight")
        except Exception:
            rh = None
    res["matiz_before"] = {
        "loc": loc_xyz(matiz), "rot": rot_yp(matiz),
        "scale": [round(sc.x, 4), round(sc.y, 4), round(sc.z, 4)],
        "bounds": b, "extent": e, "root_height": rh, "cls": cls(matiz),
        "hidden": bool(is_hidden(matiz)),
    }
    L("matiz before %s" % res["matiz_before"])
else:
    L("MATIZ NOT FOUND")

# traces at parking and phys place spots, from high and from 300
for name, xy in (("park2500", (2500, -3420)), ("park2030", (2030, -3420)),
                 ("place2600", (2600, -3700)), ("place2200", (2200, -3880)),
                 ("place3000", (3000, -3700)), ("place3350", (3350, -3830))):
    res["traces"][name + "_from5000"] = trace_down(xy[0], xy[1], 5000, -200, [matiz] if matiz else [])
    res["traces"][name + "_from300"] = trace_down(xy[0], xy[1], 300, -200, [matiz] if matiz else [])

# huge colliders over the yard road
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    b, e = bounds_of(a)
    if not e:
        continue
    t = a.get_actor_location()
    # yard road band
    if not (-5000 <= t.y <= 500 and -500 <= t.x <= 5000):
        # still catch huge volumes covering the road even if pivot is elsewhere
        if b and contains_pt(b, 2600, -3700, 200, pad=0):
            pass
        else:
            if max(e) < 400:
                continue
    if e and (e[0] > 800 or e[1] > 800 or e[2] > 400):
        ms, mts = meshes_mats(a)
        rec = [lab(a), cls(a), loc_xyz(a), e, ms[:4], mts[:4], levname(a)]
        res["huge"].append(rec)

# Disable collision on OUR oversized S16K meshes that cover the road at high Z (not original buildings)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    lb = lab(a)
    b, e = bounds_of(a)
    if not b or not e:
        continue
    covers = any(contains_pt(b, x, y, z) for (x, y, z) in (
        (2500, -3420, 200), (2600, -3700, 200), (3000, -3700, 200),
        (2500, -3420, 800), (2600, -3700, 800), (3000, -3700, 1200)))
    if not covers:
        continue
    if lb.startswith("S16K_") and not lb.startswith("S16K_Bush") and not "Lamp" in lb:
        nocol_actor(a, "covers_road_s16k")
        # if clearly a bad giant mesh, also hide
        if e and max(e) > 600:
            hide_actor(a, "giant_s16k_over_road", res.setdefault("giants_hidden", []))

# Place Matiz at stage16e parking: (2500, -3420) yaw 0, Z = ground(~80) + RootHeight(73) ≈ 135
# Historical probe also had origin 2030,-3420,135; s15_place and car_near used 2500,-3420.
if matiz:
    ign = [matiz]
    g300 = res["traces"].get("park2500_from300") or {}
    gz = g300.get("z")
    if gz is None or (isinstance(gz, (int, float)) and gz > 400):
        g2 = res["traces"].get("park2500_from5000") or {}
        # prefer a low hit; if only high hits, force 80
        if g2.get("z") is not None and g2["z"] < 400:
            gz = g2["z"]
        else:
            gz = 80.0
            L("ground fallback 80 at 2500,-3420 (trace was %s)" % g300)
    rh_use = rh if isinstance(rh, (int, float)) and 20 < rh < 200 else 73.0
    newz = float(gz) + float(rh_use)
    # keep scale sane
    sc = matiz.get_actor_scale3d()
    if max(abs(sc.x), abs(sc.y), abs(sc.z)) > 3 or max(abs(sc.x), abs(sc.y), abs(sc.z)) < 0.2:
        matiz.set_actor_scale3d(U.Vector(1, 1, 1))
        L("matiz scale reset to 1")
    try:
        matiz.set_actor_hidden_in_game(False)
        matiz.set_actor_enable_collision(True)
        matiz.set_is_temporarily_hidden_in_editor(False)
    except Exception:
        pass
    ok = matiz.set_actor_location_and_rotation(
        U.Vector(2500.0, -3420.0, newz),
        U.Rotator(0.0, 0.0, 0.0), False, True)
    # also try yaw property
    try:
        matiz.set_actor_rotation(U.Rotator(pitch=0, yaw=0, roll=0), False)
    except Exception:
        pass
    L("matiz moved ok=%s to 2500,-3420,%.1f (gz=%.1f rh=%.1f)" % (ok, newz, float(gz), float(rh_use)))
    res["matiz_after"] = {"loc": loc_xyz(matiz), "rot": rot_yp(matiz), "ok": bool(ok)}

    # clear door zone of OUR clutter only (nudge/nocol, no destroy of originals)
    # Matiz door ~ driver side (right, -Y when yaw=0? yaw 0 forward +X, right +Y).
    # Historical clear box: (2200,2800,-3700,-3150)
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a) or a is matiz:
            continue
        lb = lab(a)
        t = a.get_actor_location()
        if not (2200 <= t.x <= 2800 and -3700 <= t.y <= -3150):
            continue
        if re.search(r"Ground|Lawn|Road|Asph|Curb|StreetLight|Sky|PostProcess|Landscape|Matiz|S14_Drivable", lb, re.I):
            continue
        if lb.startswith("S16K_") or lb.startswith("S16G_") or lb.startswith("S16_Wire"):
            nocol_actor(a, "matiz_door_clear")
            # nudge our clutter out of the bubble rather than destroy
            try:
                a.set_actor_location(U.Vector(t.x, -3100 if t.y > -3420 else -3750, t.z), False, True)
                L("nudge %s out of matiz door" % lb)
            except Exception:
                pass

# ---------------------------------------------------------------------------
# 2) LCD / Matrix: WorldSetup attaches ADvorMatrixScreen to label CRT_Monitor
#    or mesh Monitor_002 or tag DvorMatrixScreen, using the ROOT SMC.
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
lcd_body = None
lcd_screen_actor = None
old_crts = []
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    lb = lab(a)
    ms, mts = meshes_mats(a)
    joined = " ".join(ms + mts + [lb])
    t = a.get_actor_location()
    rec = [lb, loc_xyz(a), ms, mts, cls(a)]
    if re.search(r"CRT_Monitor|S16K_Mesh_LCD|lcd_monitor|lcd_screen|Desk_Screen|Monitor_002", joined, re.I):
        res["lcd"].append(rec)
        L("lcd-ish %s" % rec)
    if lb.startswith("CRT_Monitor"):
        old_crts.append(a)
    if lb == "S16K_Mesh_LCD" or ("lcd_monitor_body" in ms):
        lcd_body = a
    if "lcd_screen" in ms or lb in ("S16K_Mesh_LCDScreen", "S16K_LCD_Screen"):
        lcd_screen_actor = a

# rename old CRT so WorldSetup does not attach to the hidden off-desk CRT
for a in old_crts:
    lb = lab(a)
    if lb == "CRT_Monitor" or re.match(r"CRT_Monitor(_part\d+)?$", lb):
        new = lb.replace("CRT_Monitor", "CRT_Monitor_OLD", 1)
        try:
            a.set_actor_label(new)
            # strip DvorMatrixScreen tag if present
            try:
                tags = [t for t in (a.tags or []) if "DvorMatrixScreen" not in str(t)]
                a.tags = tags
            except Exception:
                pass
            # keep hidden
            hide_actor(a, "old_crt_renamed:" + new, res["lcd"])
            L("renamed %s -> %s" % (lb, new))
        except Exception as ex:
            L("rename crt " + str(ex))

# spawn or label lcd_screen as CRT_Monitor
screen_mesh = None
for path in (
    "/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/lcd_screen",
    "/Game/Dvor2007/ThirdParty/Meshy/Room/lcd_monitor_17_novax/lcd_screen.lcd_screen",
):
    try:
        if U.EditorAssetLibrary.does_asset_exist(path):
            screen_mesh = U.EditorAssetLibrary.load_asset(path)
            if screen_mesh:
                break
    except Exception:
        pass

body_loc = U.Vector(720, -4569, 783)
body_rot = U.Rotator(0, 180, 0)
body_scale = U.Vector(1, 1, 1)
if lcd_body:
    body_loc = lcd_body.get_actor_location()
    body_rot = lcd_body.get_actor_rotation()
    body_scale = lcd_body.get_actor_scale3d()
    # nudge slightly toward the chair (-Y) so the plane sits on the glass
    # do not move the body itself

if lcd_screen_actor is None and screen_mesh is not None:
    try:
        U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
        a = S.EAS.spawn_actor_from_object(screen_mesh, body_loc, body_rot)
        if a:
            a.set_actor_scale3d(body_scale)
            a.set_actor_label("CRT_Monitor")
            a.set_folder_path("Flat/Stage16K/Desk")
            a.tags = [U.Name(TAG), U.Name("DvorMatrixScreen")]
            try:
                a.set_actor_enable_collision(False)
            except Exception:
                pass
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try:
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                    c.set_cast_shadow(False)
                    # leave M_Screen / preview; runtime ADvorMatrixScreen overlays a plane
                except Exception:
                    pass
            lcd_screen_actor = a
            res["lcd"].append(["spawned_CRT_Monitor", loc_xyz(a), "lcd_screen"])
            L("spawned CRT_Monitor lcd_screen at %s" % loc_xyz(a))
    except Exception as ex:
        L("spawn lcd_screen " + str(ex))

if lcd_screen_actor is not None:
    try:
        lcd_screen_actor.set_actor_label("CRT_Monitor")
        tags = list(lcd_screen_actor.tags) if lcd_screen_actor.tags else []
        names = [str(t) for t in tags]
        if "DvorMatrixScreen" not in names:
            tags.append(U.Name("DvorMatrixScreen"))
            lcd_screen_actor.tags = tags
        L("labeled lcd screen CRT_Monitor + tag")
    except Exception as ex:
        L("label screen " + str(ex))
elif lcd_body is not None:
    # fallback: label the body so PlaceOn uses its bounds
    try:
        lcd_body.set_actor_label("CRT_Monitor")
        tags = list(lcd_body.tags) if lcd_body.tags else []
        tags.append(U.Name("DvorMatrixScreen"))
        lcd_body.tags = tags
        L("fallback: labeled LCD body as CRT_Monitor")
        res["lcd"].append(["fallback_body_labeled"])
    except Exception as ex:
        L("label body " + str(ex))

# ---------------------------------------------------------------------------
# 3) ПОЛЮС / Polyus poster: hide by material/texture name
polyus_re = re.compile(r"Polyus|Polus|POLUS|Полюс|полюс|Band_Polyus", re.I)
for lev in ("L_Flat", "L_Courtyard"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        lb = lab(a)
        ms, mts = meshes_mats(a)
        blob = " ".join([lb] + ms + mts)
        # also scan material path names
        paths = []
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    if m:
                        paths.append(m.get_path_name())
                        try:
                            # texture refs via mat editor if possible
                            pass
                        except Exception:
                            pass
        except Exception:
            pass
        blob2 = blob + " " + " ".join(paths)
        if polyus_re.search(blob2):
            hide_actor(a, "polus_poster", res["polus_hidden"])

# ---------------------------------------------------------------------------
# 4) Bathroom door / switch / room curtain: find overlapping colliders
# Official TPs: bath 940,-5038,z=900 (pawn z~770); desk 765,-4640,z=900; curtain after 540,-4700,771
interact_pts = {
    "bath_door": (940, -5038, 770),
    "bath_door2": (978, -5120, 770),
    "bath_switch": (992, -5000, 770),
    "curtain": (540, -4700, 771),
    "desk_switch": (765, -4640, 770),
    "fridge": (985, -4862, 770),
}

KEEP_COL = re.compile(
    r"S9_Door_Bathroom|S9_Switch_Bath|S9_Switch_Desk|S10_Curtain_Room|S10_Fridge|DvorDoor|DvorCurtain|DvorSwitch|Wall_|Floor|Ceiling|Hall_Wall|RoomWall|WinWall|Landscape|PlayerStart",
    re.I)

U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
# record interact actors
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    lb = lab(a)
    if re.search(r"S9_Door_Bathroom|S9_Switch_Bath|S9_Switch_Desk|S10_Curtain_Room|S10_Fridge_Door", lb):
        b, e = bounds_of(a)
        res["door_overlaps"].append(["SELF", lb, loc_xyz(a), b, e, cls(a)])
        L("interact actor %s loc=%s bounds=%s cls=%s" % (lb, loc_xyz(a), b, cls(a)))

for key, (px, py, pz) in interact_pts.items():
    hits = []
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        b, e = bounds_of(a)
        if not contains_pt(b, px, py, pz, pad=40):
            continue
        lb = lab(a)
        ms, mts = meshes_mats(a)
        hits.append([lb, loc_xyz(a), b, e, cls(a), ms[:3]])
        # disable collision on overlapping props that are not the interactable / structure
        if KEEP_COL.search(lb):
            continue
        if re.search(r"Door|Frame|Jamb|Nalichnik|Dermantin|Mesh_Door|PodProp|EPanel|Mailbox|Cornice|Skirting|Sideboard|Mirror|CoatRack|Sneaker", lb, re.I) or lb.startswith("S16K_"):
            nocol_actor(a, "overlap_" + key)
    res["tps"][key] = {"pt": [px, py, pz], "overlaps": hits}

# also nocol leftover S16K_PodProp anywhere in the flat (duplicates should already be gone)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a):
        continue
    lb = lab(a)
    if lb.startswith("S16K_PodProp_"):
        t = a.get_actor_location()
        # keep the two intended courtyard props near the exit (470,-4490 and 400,-4490)
        if abs(t.x - 470) < 80 and abs(t.y + 4490) < 80 and t.z < 250:
            continue
        if abs(t.x - 400) < 80 and abs(t.y + 4490) < 80 and t.z < 250:
            continue
        # leftover panels that sat on the bath/desk
        nocol_actor(a, "leftover_podprop")
        if t.z > 600 or (700 <= t.x <= 1000 and -5200 <= t.y <= -4500):
            hide_actor(a, "leftover_podprop_in_flat", res["door_overlaps"])

# ---------------------------------------------------------------------------
# 5) Black cone/sphere blobs + pink/yellow debug wireframes
# Conservative: only hide (a) our leftover placeholders, (b) engine BasicShapes
# whose *only* mesh is Cone/Sphere/Cylinder/Cube AND label looks like a placeholder
# or has default/untextured mats, AND is not a known structural/window/light/laundry
# name. Plus hide-in-game all Billboard/Arrow debug components in the yard.
STRUCT = re.compile(
    r"Light|Lamp|Puddle|Bench|Bin|Car|Door|Window|Street|WIN_|Laundry|Dado|Vent|Notice|Mailbox|Curb|Hatch|Gas|HeatPipe|BalClad|Lobby|Rain_|Ground|Lawn|Road|Asph|Wall|Floor|Ceiling|Fence|Tree|Bush_T|Glow|Fog|PostProcess|PlayerStart|Camera|Sky|Landscape|Block_|Tower|Shop",
    re.I)

for lev in ("L_Courtyard", "L_Flat"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        lb = lab(a)
        t = a.get_actor_location()
        # debug components: always hide in game (does not hide the parent mesh)
        try:
            for c in a.get_components_by_class(U.BillboardComponent):
                try:
                    c.set_hidden_in_game(True)
                    res["debug_hidden"].append(["billboard", lb, loc_xyz(a)])
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for c in a.get_components_by_class(U.ArrowComponent):
                try:
                    c.set_hidden_in_game(True)
                    c.set_editor_property("hidden_in_game", True)
                    res["debug_hidden"].append(["arrow", lb, loc_xyz(a)])
                except Exception:
                    pass
        except Exception:
            pass
        # visible shape/debug wire components
        try:
            for c in a.get_components_by_class(U.ShapeComponent):
                try:
                    vis = True
                    try:
                        vis = c.get_editor_property("visible")
                    except Exception:
                        pass
                    # don't hide collision on doors; just hide the shape drawing if it's a standalone debug actor
                    if cls(a) in ("Box", "Sphere", "Capsule", "TriggerBox", "TriggerSphere", "TriggerCapsule",
                                  "Note", "TargetPoint", "TextRenderActor", "NavigationData"):
                        hide_actor(a, "debug_volume", res["debug_hidden"])
                except Exception:
                    pass
        except Exception:
            pass
        if cls(a) in ("Note", "TargetPoint", "TextRenderActor"):
            hide_actor(a, "debug_actor", res["debug_hidden"])
            continue

        ms, mts = meshes_mats(a)
        if not ms:
            continue
        # only exact single basic shapes
        if not (len(set(ms)) == 1 and ms[0] in ("Cone", "Sphere", "Cylinder", "Cube")):
            # also catch mesh path BasicShapes if the name is exactly that
            continue
        if STRUCT.search(lb):
            continue
        in_yard = (-4500 <= t.x <= 4500 and -5000 <= t.y <= 800 and t.z < 800)
        in_pg_or_facade = ((-200 <= t.x <= 1600 and -2800 <= t.y <= -1200) or
                           (400 <= t.x <= 1600 and -2000 <= t.y <= -800))
        placeholder = bool(re.search(r"S16K_Bush_|S16K_Trunk_|Placeholder|TEMP|Proxy|Wire|Blob|Debug|BasicShape", lb, re.I))
        untex = any(m in ("NONE", "WorldGridMaterial", "DefaultMaterial", "WorldGridMaterial") for m in mts)
        # playground / facade black blobs: basic shape + (placeholder label OR untextured) 
        if (in_yard or in_pg_or_facade) and (placeholder or untex or lb.startswith("S16K_")):
            hide_actor(a, "basicshape_blob", res["blobs_hidden"])

# material-named wire/debug
for lev in ("L_Courtyard",):
    U.EditorLevelLibrary.set_current_level_by_name(lev)
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        ms, mts = meshes_mats(a)
        if any(re.search(r"Wireframe|DebugDraw|M_Wire|SelectionOverride|EditorGizmo", m, re.I) for m in mts):
            if not STRUCT.search(lab(a)):
                hide_actor(a, "wireframe_mat", res["debug_hidden"])

# ---------------------------------------------------------------------------
# 6) Fog colour (UE 5.8: FogInscatteringLuminance)
fog_color = U.LinearColor(1.0, 0.55, 0.22, 1.0)
for lev in ("L_Courtyard", "L_Dvor2007_P", "L_Flat"):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception:
        continue
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        if "HeightFog" not in cls(a) and "HeightFog" not in lab(a) and "Exponential" not in cls(a):
            # still try components
            pass
        comps = []
        try:
            comps = list(a.get_components_by_class(U.ExponentialHeightFogComponent))
        except Exception:
            comps = []
        if not comps and ("Fog" in cls(a) or "Fog" in lab(a)):
            try:
                comps = list(a.get_components_by_class(U.ActorComponent))
            except Exception:
                comps = []
        for c in comps:
            cn = c.get_class().get_name() if c else ""
            if "Fog" not in cn and "HeightFog" not in cn:
                continue
            tried = []
            okname = None
            for pname in (
                "fog_inscattering_luminance", "FogInscatteringLuminance",
                "fog_inscattering_color", "FogInscatteringColor",
                "inscattering_color_luminance", "directional_inscattering_color",
                "DirectionalInscatteringColor",
            ):
                try:
                    old = c.get_editor_property(pname)
                    tried.append(["get", pname, str(old)[:80]])
                    c.set_editor_property(pname, fog_color)
                    okname = pname
                    tried.append(["set", pname, "ok"])
                    break
                except Exception as ex:
                    tried.append(["fail", pname, str(ex)[:80]])
            # also density slightly if present
            for pname in ("fog_density", "FogDensity"):
                try:
                    c.set_editor_property(pname, 0.028)
                    tried.append(["set", pname, "0.028"])
                except Exception:
                    pass
            res["fog"].append([lab(a), cn, okname, tried])
            L("fog %s prop=%s" % (lab(a), okname))

# ---------------------------------------------------------------------------
# 7) Volga texture: assign Gaz24 / meshy materials to white/untextured volga cars
volga_mat = None
for p in (
    "/Game/Dvor2007/ThirdParty/Cars/Gaz24/MI_Gaz24_gaz24",
    "/Game/Dvor2007/ThirdParty/Meshy/Cars/gaz24_volga/MI_gaz24_volga",
    "/Game/Dvor2007/ThirdParty/Meshy/Cars/gaz24_volga/M_gaz24_volga",
):
    try:
        if U.EditorAssetLibrary.does_asset_exist(p):
            volga_mat = U.EditorAssetLibrary.load_asset(p)
            if volga_mat:
                L("volga mat " + p)
                break
    except Exception:
        pass

# index meshy car materials
try:
    S.index("/Game/Dvor2007/ThirdParty/Meshy/Cars", "/Game/Dvor2007/ThirdParty/Cars/Gaz24")
except Exception:
    pass
if volga_mat is None:
    for n in ("MI_Gaz24_gaz24", "MI_gaz24_volga", "M_gaz24_volga", "MI_Gaz24"):
        if n in getattr(S, "_IDX", {}):
            try:
                volga_mat = U.load_asset(S._IDX[n])
                L("volga mat idx " + n)
                break
            except Exception:
                pass

for lev in ("L_Courtyard",):
    U.EditorLevelLibrary.set_current_level_by_name(lev)
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a):
            continue
        lb = lab(a)
        ms, mts = meshes_mats(a)
        blob = " ".join([lb] + ms + mts)
        if not re.search(r"volga|gaz24|gaz.?24|gaz3110", blob, re.I):
            continue
        weak = (not mts) or any(m in ("NONE", "WorldGridMaterial", "DefaultMaterial") for m in mts) or \
            any(re.search(r"WorldGrid|Default|Unlit|VertexColor", m, re.I) for m in mts)
        rec = [lb, loc_xyz(a), ms, mts, "weak" if weak else "ok"]
        res["volga"].append(rec)
        L("volga %s" % rec)
        if volga_mat is None:
            continue
        if not weak and not re.search(r"volga|gaz24", " ".join(mts), re.I):
            # textured with something else? still assign if clearly a volga mesh that's pale
            pass
        # assign when weak OR material name doesn't look like gaz/volga paint
        if weak or not re.search(r"gaz24|volga|Car_Paint|MI_Gaz", " ".join(mts), re.I):
            try:
                for c in a.get_components_by_class(U.StaticMeshComponent):
                    sm = c.static_mesh
                    smn = sm.get_name() if sm else ""
                    if re.search(r"wheel", smn + " " + lb, re.I):
                        continue
                    n = c.get_num_materials()
                    for i in range(max(1, n)):
                        try:
                            c.set_material(i, volga_mat)
                        except Exception:
                            pass
                res["volga"].append(["assigned", lb, volga_mat.get_name()])
                L("volga assigned %s" % lb)
            except Exception as ex:
                L("volga assign fail %s %s" % (lb, ex))

# ---------------------------------------------------------------------------
S.save()
res["matiz_after"] = res.get("matiz_after")
if matiz and alive(matiz):
    res["matiz_after"] = {"loc": loc_xyz(matiz), "rot": rot_yp(matiz)}

outp = os.path.join(OUT, "s16k3_fix.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE unhidden=%d polus=%d nocol=%d blobs=%d debug=%d" % (
    len(res["unhidden_original"]), len(res["polus_hidden"]),
    len(res["nocol"]), len(res["blobs_hidden"]), len(res["debug_hidden"])))
print("OK")
