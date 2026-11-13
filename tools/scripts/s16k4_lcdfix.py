# -*- coding: utf-8 -*-
"""s16k4_lcdfix: WorldSetup still PlaceOn's StaticMeshActor_31 at the old
floating-rectangle pose. Find every CRT_Monitor / DvorMatrixScreen / Monitor_002
candidate, keep only the novax lcd_screen sitting in the upright body bezel,
strip labels/tags from the rest, hide leftover planes."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
EAL = U.EditorAssetLibrary
res = {"log": [], "cands": [], "kept": None, "stripped": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4LCD " + s)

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

def aname(a):
    try:
        return a.get_name()
    except Exception:
        return "?"

def xyz(v, n=2):
    try:
        return [round(float(v.x), n), round(float(v.y), n), round(float(v.z), n)]
    except Exception:
        return None

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Flat")
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors=%d" % len(all_actors))

body = None
cands = []
for a in all_actors:
    n = lab(a)
    nm = aname(a)
    tags = [str(t) for t in (a.tags or [])]
    ms, col, origin, extent = [], None, None, None
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
            try:
                col = str(c.get_collision_enabled())
            except Exception:
                pass
    except Exception:
        pass
    try:
        o, e = a.get_actor_bounds(False)
        origin, extent = xyz(o), xyz(e)
    except Exception:
        pass
    hit = False
    why = []
    if n == "CRT_Monitor" or n.startswith("CRT_Monitor"):
        hit = True; why.append("label:"+n)
    if nm == "StaticMeshActor_31" or nm.endswith("StaticMeshActor_31"):
        hit = True; why.append("name:"+nm)
    if any("DvorMatrixScreen" in t for t in tags):
        hit = True; why.append("tag")
    if any(m.startswith("Monitor_002") or m in ("lcd_screen", "Plane") and "CRT" in n for m in ms):
        hit = True; why.append("mesh:"+str(ms))
    if n == "S16K_Mesh_LCD" or (ms and "lcd_monitor_body" in ms):
        body = a
        L("body %s name=%s loc=%s bounds=%s %s rot=%s scale=%s" % (
            n, nm, xyz(a.get_actor_location()), origin, extent,
            [round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1), round(a.get_actor_rotation().roll,1)],
            xyz(a.get_actor_scale3d(), 4)))
    if hit:
        rec = {"lb": n, "name": nm, "why": why, "loc": xyz(a.get_actor_location()),
               "rot": [round(a.get_actor_rotation().pitch,1), round(a.get_actor_rotation().yaw,1), round(a.get_actor_rotation().roll,1)],
               "scale": xyz(a.get_actor_scale3d(), 4), "mesh": ms, "col": col,
               "origin": origin, "extent": extent, "tags": tags,
               "hidden_in_game": None}
        try:
            rec["hidden_in_game"] = bool(a.get_editor_property("hidden"))
        except Exception:
            pass
        try:
            rec["actor_hidden"] = a.is_actor_hidden_in_game() if hasattr(a, "is_actor_hidden_in_game") else None
        except Exception:
            pass
        cands.append((a, rec))
        res["cands"].append(rec)
        L("CAND %s" % rec)

# keep the lcd_screen whose bounds sit inside the upright body bezel
keep = None
if body:
    bo, be = body.get_actor_bounds(False)
    for a, rec in cands:
        if rec["mesh"] and "lcd_screen" in rec["mesh"] and rec["origin"]:
            o = a.get_actor_bounds(False)[0]
            # inside / very near body AABB
            if abs(o.x - bo.x) < be.x + 5 and abs(o.y - bo.y) < be.y + 8 and bo.z - 5 <= o.z <= bo.z + be.z + 5:
                keep = a
                L("KEEP glass in bezel %s" % rec["name"])
                break
if keep is None:
    for a, rec in cands:
        if rec["mesh"] and "lcd_screen" in rec["mesh"]:
            keep = a
            L("KEEP fallback lcd_screen %s" % rec["name"])
            break

# strip everyone else
for a, rec in cands:
    if a is keep:
        continue
    old_lb, old_nm = rec["lb"], rec["name"]
    # strip tag
    try:
        new_tags = [t for t in (a.tags or []) if "DvorMatrixScreen" not in str(t)]
        a.tags = new_tags
    except Exception as ex:
        L("tag strip fail %s %s" % (old_lb, ex))
    if rec["lb"] == "CRT_Monitor" or rec["lb"].startswith("CRT_Monitor") and rec["lb"] != "CRT_Monitor_OLD":
        # unique label so WorldSetup won't pick it
        if rec["mesh"] and rec["mesh"] == ["Plane"]:
            a.set_actor_label("CRT_Monitor_OLDPLANE")
        elif not rec["lb"].startswith("CRT_Monitor_OLD"):
            a.set_actor_label("CRT_Monitor_UNUSED_" + rec["name"])
    # hide leftover planes / old CRTs (not the body)
    if rec["mesh"] and ("Plane" in rec["mesh"] or rec["lb"].startswith("CRT_Monitor_OLD") or rec["lb"] in ("S16H_Desk_ScreenPanel", "S16H_Desk_CRT")):
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
    res["stripped"].append([old_lb, old_nm, lab(a)])
    L("STRIP %s (%s) -> %s" % (old_lb, old_nm, lab(a)))

if keep:
    keep.set_actor_label("CRT_Monitor")
    tags = list(keep.tags) if keep.tags else []
    if not any("DvorMatrixScreen" in str(t) for t in tags):
        tags.append(U.Name("DvorMatrixScreen"))
        keep.tags = tags
    keep.set_actor_hidden_in_game(False)
    try:
        keep.set_actor_enable_collision(True)
    except Exception:
        pass
    for c in keep.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_visibility(True, False)
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception:
            pass
    o, e = keep.get_actor_bounds(False)
    res["kept"] = {"lb": lab(keep), "name": aname(keep), "loc": xyz(keep.get_actor_location()),
                   "origin": xyz(o), "extent": xyz(e), "mesh": [c.static_mesh.get_name() for c in keep.get_components_by_class(U.StaticMeshComponent) if getattr(c, "static_mesh", None)]}
    L("KEPT %s" % res["kept"])

# body visible, roll 0, on desk
if body:
    r = body.get_actor_rotation()
    if abs(r.roll) > 10 or abs(r.pitch) > 10:
        body.set_actor_rotation(U.Rotator(pitch=0.0, yaw=180.0, roll=0.0), False)
        if keep:
            keep.set_actor_location_and_rotation(body.get_actor_location(), body.get_actor_rotation(), False, False)
        L("re-uprighted body roll was %s" % r.roll)
    body.set_actor_hidden_in_game(False)
    for c in body.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_editor_property("hidden_in_game", False)
            c.set_visibility(True, False)
        except Exception:
            pass
    o, e = body.get_actor_bounds(False)
    L("body final zmin=%.1f zmax=%.1f y=%.1f..%.1f" % (o.z-e.z, o.z+e.z, o.y-e.y, o.y+e.y))

# glow in front of kept glass, toward the chair
glow = None
for a in all_actors:
    if lab(a) == "LGT_CRT_Glow":
        glow = a
        break
if glow and keep:
    o, e = keep.get_actor_bounds(False)
    glow.set_actor_location(U.Vector(o.x, o.y - 18.0, o.z), False, False)
    L("glow -> %s" % xyz(glow.get_actor_location()))

# mug / keyboard sanity
by = {lab(a): a for a in all_actors}
if "S16K_Mesh_Mug" in by and "S16K_Mesh_Keyboard" in by:
    L("mug=%s kb=%s" % (xyz(by["S16K_Mesh_Mug"].get_actor_location()), xyz(by["S16K_Mesh_Keyboard"].get_actor_location())))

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

outp = os.path.join(OUT, "s16k4_lcdfix.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")