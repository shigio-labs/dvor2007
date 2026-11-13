# -*- coding: utf-8 -*-
"""s16k5_probe: identify the pink desk cube (front-right near books) and the
mid-yard lime rectangle, by bounds overlap, not just origin-in-AABB."""
import unreal as U, os, sys, json, re

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "pink_overlap": [], "yard_overlap": [], "flat_small": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K5P " + s)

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

def cls(a):
    try:
        return a.get_class().get_name()
    except Exception:
        return "?"

def meshes_mats(a):
    ms, mts = [], []
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            sm = getattr(c, "static_mesh", None) if hasattr(c, "static_mesh") else None
            if sm:
                ms.append(sm.get_name())
            try:
                if hasattr(c, "get_num_materials"):
                    for i in range(c.get_num_materials()):
                        m = c.get_material(i)
                        mts.append(m.get_name() if m else "NONE")
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

def hig_flags(a):
    actor_h = None
    try:
        actor_h = bool(a.actor_hidden_in_game) if hasattr(a, "actor_hidden_in_game") else None
    except Exception:
        pass
    try:
        # bHidden
        actor_h = bool(a.get_editor_property("hidden"))
    except Exception:
        pass
    comps = []
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                comps.append([c.get_name(), c.get_class().get_name(),
                              bool(c.get_editor_property("hidden_in_game"))])
            except Exception:
                pass
    except Exception:
        pass
    return actor_h, comps

SE = U.get_editor_subsystem(U.EditorActorSubsystem)

# pink cube box (viewed): left of right-hand books (758,-4575), on the desk, small
# estimated overlap: x 730-775, y -4595..-4565, z 752-765
PINK = (730, 775, -4595, -4565, 752, 765)
# lime rect from shot 20, camera (400,-3400) looking +Y: mid-frame, low, ~goal sized
YARD = (100, 800, -3200, -2200, -10, 250)

for a in SE.get_all_level_actors():
    if not alive(a):
        continue
    loc = loc_xyz(a)
    if not loc:
        continue
    try:
        o, e = a.get_actor_bounds(False)
        origin, ext = xyz(o), xyz(e)
    except Exception:
        origin, ext = loc, [0, 0, 0]
    if not origin or not ext:
        continue
    xmin, xmax = origin[0] - ext[0], origin[0] + ext[0]
    ymin, ymax = origin[1] - ext[1], origin[1] + ext[1]
    zmin, zmax = origin[2] - ext[2], origin[2] + ext[2]

    def overlaps(b):
        return not (xmax < b[0] or xmin > b[1] or ymax < b[2] or ymin > b[3] or zmax < b[4] or zmin > b[5])

    n = lab(a)
    cn = cls(a)
    ms, mts = meshes_mats(a)
    ah, comps = hig_flags(a)
    rec = {"lb": n, "name": a.get_name(), "cls": cn, "loc": loc, "origin": origin, "ext": ext,
           "mesh": ms, "mat": mts, "actor_hidden": ah, "comps": comps}

    if overlaps(PINK):
        res["pink_overlap"].append(rec)
        L("PINK %s cls=%s loc=%s orig=%s ext=%s mesh=%s mat=%s hid=%s" % (
            n, cn, loc, origin, ext, ms, mts, ah))

    if overlaps(YARD):
        # skip huge ground / buildings
        if ext and max(ext) < 800:
            res["yard_overlap"].append(rec)
            interesting = bool(re.search(
                r"Goal|Wire|Debug|Box|Trigger|Expo|Park|Frame|Rect|Cube|Plane|Volume|Target|Billboard",
                n + " " + cn + " " + " ".join(ms) + " " + " ".join(mts), re.I))
            if interesting or (ext and min(ext) <= 8 and max(ext) >= 40):
                L("YARD %s cls=%s loc=%s orig=%s ext=%s mesh=%s mat=%s hid=%s" % (
                    n, cn, loc, origin, ext, ms, mts, ah))

    # any small cube in the whole flat near the desk (wider net)
    if 500 <= loc[0] <= 900 and -4800 <= loc[1] <= -4400 and 740 <= loc[2] <= 800:
        if ext and max(ext) <= 20 and any(re.search(r"Cube|Plane|Eraser|Pink|Box", m or "", re.I) for m in (ms + [n])):
            res["flat_small"].append(rec)
            L("SMALL %s cls=%s loc=%s ext=%s mesh=%s mat=%s hid=%s" % (
                n, cn, loc, ext, ms, mts, ah))

L("DONE pink=%d yard=%d small=%d" % (len(res["pink_overlap"]), len(res["yard_overlap"]), len(res["flat_small"])))
path = os.path.join(OUT, "s16k5_probe.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0)
L("wrote %s" % path)
