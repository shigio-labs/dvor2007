# -*- coding: utf-8 -*-
"""s16k4_fixb: move desk switch out of the wall, move curtain hit in front of the window frame,
revert vis-ignore on original S9_Bath_Front_R. Force-save L_Flat."""
import unreal as U, os, sys, json, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "moved": [], "reverted": [], "traces": {}, "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4B " + s)

def alive(a):
    try:
        return a is not None and a.get_actor_location() is not None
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

def hit_actor(h):
    if not h:
        return None
    try:
        t = h.to_tuple()
    except Exception:
        return None
    for v in t or []:
        try:
            if isinstance(v, U.Actor):
                return v
        except Exception:
            pass
    return None

def info(h):
    if not h:
        return {"hit": False}
    try:
        t = h.to_tuple()
    except Exception as ex:
        return {"err": str(ex)}
    if not t or not t[0]:
        return {"hit": False}
    a = hit_actor(h)
    loc = None
    for idx in (5, 4, 2):
        if len(t) > idx and hasattr(t[idx], "x"):
            loc = xyz(t[idx]); break
    return {"hit": True, "actor": lab(a) if a else None, "acls": cls(a) if a else None, "loc": loc}

def tr(W, s, e):
    h = U.SystemLibrary.line_trace_single(
        W, U.Vector(*s), U.Vector(*e),
        U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], U.DrawDebugTrace.NONE, True)
    return info(h)

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W = U.EditorLevelLibrary.get_editor_world()
by = {}
for a in S.EAS.get_all_level_actors():
    if alive(a):
        by[lab(a)] = a

# Revert S9_Bath_Front_R вЂ” original Stage9 fixture, vis-ignore was a mistake
a = by.get("S9_Bath_Front_R")
if a:
    try:
        a.set_actor_enable_collision(True)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                c.set_collision_response_to_channel(U.CollisionChannel.VISIBILITY, U.CollisionResponse.BLOCK)
            except Exception:
                pass
        res["reverted"].append(["S9_Bath_Front_R", xyz(a.get_actor_location())])
        L("reverted S9_Bath_Front_R")
    except Exception as ex:
        L("revert fail %s" % ex)

# Desk switch + plate: currently at Y=-4503, inside WinWall_Left at Y=-4500.
# Official s10 placement used Y=-4528 (into the room, toward the player at Y=-4640).
for n, y_new in (("S9_Switch_Desk", -4520.0), ("S9_Switch_Desk_Plate", -4518.0)):
    a = by.get(n)
    if not a:
        L("missing " + n); continue
    t = a.get_actor_location()
    before = xyz(t)
    a.set_actor_location(U.Vector(t.x, y_new, t.z), False, False)
    after = xyz(a.get_actor_location())
    res["moved"].append([n, before, after])
    L("moved %s %s -> %s" % (n, before, after))

# Curtain: actor at Y=-4533 but 230cm look hits WinFrame_Mid at Y=-4502 first,
# meaning the CurtainHit volume does not intersect the look line.
# Move the curtain 20cm into the room (Y more negative) so the hit box sits clearly
# in front of the frame. Also vis-ignore WinFrame_Mid so a slightly high/low aim
# still reaches the curtain (frame keeps world collision).
cur = by.get("S10_Curtain_Room")
if cur:
    t = cur.get_actor_location()
    before = xyz(t)
    cur.set_actor_location(U.Vector(t.x, t.y - 20.0, t.z), False, False)
    after = xyz(cur.get_actor_location())
    res["moved"].append(["S10_Curtain_Room", before, after])
    L("moved S10_Curtain_Room %s -> %s" % (before, after))

frm = by.get("WinFrame_Mid")
if frm:
    try:
        for c in frm.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_response_to_channel(U.CollisionChannel.VISIBILITY, U.CollisionResponse.IGNORE)
        res["moved"].append(["WinFrame_Mid", "visibility_ignore_keep_world_col", xyz(frm.get_actor_location())])
        L("vis-ignore WinFrame_Mid (keep world collision)")
    except Exception as ex:
        L("WinFrame_Mid fail %s" % ex)

# traces after moves
def yaw_end(eye, yaw, dist=230):
    r = math.radians(yaw)
    return (eye[0] + math.cos(r)*dist, eye[1] + math.sin(r)*dist, eye[2])

checks = {
    "desk": ((765, -4640, 860), "S9_Switch_Desk", 90),
    "curtain": ((540, -4700, 860), "S10_Curtain_Room", 90),
    "fridge": ((985, -4862, 860), "S10_Fridge_Door", 180),
    "bath_hall": ((940, -5038, 860), "S9_Door_Bathroom", -90),
}
for key, (eye, name, yaw) in checks.items():
    a = by.get(name)
    rec = {"eye": list(eye)}
    if a:
        tl = a.get_actor_location()
        rec["to_actor"] = tr(W, eye, (tl.x, tl.y, tl.z))
        rec["target"] = xyz(tl)
    rec["yaw230"] = tr(W, eye, yaw_end(eye, yaw))
    res["traces"][key] = rec
    L("%s %s" % (key, rec))

# save L_Flat (and persistent just in case)
for name, path in (("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
                   ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
                   ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P")):
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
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

outp = os.path.join(OUT, "s16k4_fixb.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
print("OK")
