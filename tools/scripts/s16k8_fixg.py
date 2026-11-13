# -*- coding: utf-8 -*-
"""s16k8_fixg: capsule/line/box overlap probe through Door_Entrance; nocol named hits if safe."""
import unreal as U, os, sys, json, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "traces": [], "overlaps": [], "nocol": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8G " + s)

def lab(a):
    try:
        return a.get_actor_label() or "?"
    except Exception:
        return "?"

def loc_xyz(a):
    try:
        v = a.get_actor_location()
        return [round(float(v.x), 2), round(float(v.y), 2), round(float(v.z), 2)]
    except Exception:
        return None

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

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

W = U.EditorLevelLibrary.get_editor_world()
E = U.get_editor_subsystem(U.EditorActorSubsystem)
acts = list(E.get_all_level_actors())
V = U.Vector
OBJ = [U.ObjectTypeQuery.OBJECT_TYPE_QUERY1, U.ObjectTypeQuery.OBJECT_TYPE_QUERY2,
       U.ObjectTypeQuery.OBJECT_TYPE_QUERY3, U.ObjectTypeQuery.OBJECT_TYPE_QUERY4]

def hitinfo(h):
    if not h:
        return None
    try:
        t = h.to_tuple() if hasattr(h, "to_tuple") else None
    except Exception:
        t = None
    d = {}
    # HitResult API varies; try attributes and tuple
    for attr in ("blocking_hit", "location", "impact_point", "actor", "component", "bone_name", "distance", "item"):
        try:
            val = getattr(h, attr)
            if callable(val):
                val = val()
            d[attr] = val
        except Exception:
            pass
    if t:
        d["tuple"] = [str(x)[:200] for x in t]
    try:
        if d.get("actor"):
            d["actor_name"] = lab(d["actor"])
            d["actor_loc"] = loc_xyz(d["actor"])
            d["actor_cls"] = d["actor"].get_class().get_name()
    except Exception:
        pass
    try:
        if d.get("component"):
            d["comp_name"] = d["component"].get_name()
            d["comp_cls"] = d["component"].get_class().get_name()
            try:
                d["comp_col"] = str(d["component"].get_collision_enabled())
                d["comp_prof"] = str(d["component"].get_collision_profile_name())
                d["comp_type"] = str(d["component"].get_collision_object_type())
            except Exception:
                pass
    except Exception:
        pass
    try:
        p = d.get("impact_point") or d.get("location")
        if p is not None and hasattr(p, "x"):
            d["hit_xyz"] = [round(p.x, 2), round(p.y, 2), round(p.z, 2)]
    except Exception:
        pass
    # strip objects for json
    out = {k: (v if isinstance(v, (str, int, float, bool, list, dict, type(None))) else str(v)[:200])
           for k, v in d.items()}
    return out

def do_line(name, start, end, query=U.TraceTypeQuery.TRACE_TYPE_QUERY1):
    h = U.SystemLibrary.line_trace_single(W, V(*start), V(*end), query, True, [], U.DrawDebugTrace.NONE, True)
    info = hitinfo(h)
    rec = {"name": name, "start": start, "end": end, "query": str(query), "hit": info}
    res["traces"].append(rec)
    L("LINE %s hit=%s" % (name, info))
    return info

def do_line_obj(name, start, end):
    try:
        h = U.SystemLibrary.line_trace_single_for_objects(W, V(*start), V(*end), OBJ, True, [], U.DrawDebugTrace.NONE, True)
        info = hitinfo(h)
    except Exception as ex:
        # maybe signature different
        try:
            h = U.SystemLibrary.line_trace_single_for_objects(W, V(*start), V(*end), OBJ, True, [], U.DrawDebugTrace.NONE, True, U.LinearColor(), U.LinearColor(), 0.0)
            info = hitinfo(h)
        except Exception as ex2:
            L("LINEOBJ fail %s %s / %s" % (name, ex, ex2))
            return None
    rec = {"name": name, "start": start, "end": end, "kind": "objects", "hit": info}
    res["traces"].append(rec)
    L("LINEOBJ %s hit=%s" % (name, info))
    return info

def do_capsule(name, start, end, radius=42.0, hh=88.0):
    info = None
    try:
        h = U.SystemLibrary.capsule_trace_single_for_objects(W, V(*start), V(*end), radius, hh, OBJ, True, [], U.DrawDebugTrace.NONE, True)
        info = hitinfo(h)
    except Exception as ex:
        try:
            h = U.SystemLibrary.capsule_trace_single(W, V(*start), V(*end), radius, hh, U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], U.DrawDebugTrace.NONE, True)
            info = hitinfo(h)
        except Exception as ex2:
            L("CAP fail %s %s / %s" % (name, ex, ex2))
            return None
    rec = {"name": name, "start": start, "end": end, "r": radius, "hh": hh, "hit": info}
    res["traces"].append(rec)
    L("CAP %s r=%s hit=%s" % (name, radius, info))
    return info

# traces through the doorway at chest/capsule height
# lobby 520,-4640,100 -> yard 520,-4410,100
do_line("vis_center", (520, -4640, 100), (520, -4410, 100), U.TraceTypeQuery.TRACE_TYPE_QUERY1)
do_line_obj("obj_center", (520, -4640, 100), (520, -4410, 100))
do_line_obj("obj_stuckline", (536, -4524, 100), (536, -4490, 100))
do_line_obj("obj_doorplane", (520, -4520, 100), (520, -4490, 100))
# several x and z
for x in (490, 500, 510, 520, 530, 536, 540, 550):
    for z in (50, 100, 150):
        do_line_obj("obj_x%s_z%s" % (x, z), (x, -4640, z), (x, -4410, z))

for r, hh in ((34, 88), (42, 96), (30, 88)):
    do_capsule("cap_r%s" % int(r), (520, -4640, 100), (520, -4410, 100), r, hh)
    do_capsule("cap_stuck_r%s" % int(r), (536, -4524, 100), (536, -4410, 100), r, hh)

# box overlap around stuck and around opening
for name, c, ext in (
    ("slot", (520, -4508, 100), (50, 25, 90)),
    ("stuck", (536, -4512, 100), (40, 20, 90)),
    ("opening", (520, -4508, 110), (45, 12, 100)),
):
    try:
        ov = U.SystemLibrary.box_overlap_actors(W, V(*c), V(*ext), OBJ, None, []) or []
    except Exception as ex:
        L("box fail %s %s" % (name, ex))
        ov = []
    names = []
    for a in ov:
        rec = {"box": name, "actor": lab(a), "cls": a.get_class().get_name(), "loc": loc_xyz(a)}
        try:
            o, e = a.get_actor_bounds(False)
            rec["amin"] = [round(o.x-e.x,1), round(o.y-e.y,1), round(o.z-e.z,1)]
            rec["amax"] = [round(o.x+e.x,1), round(o.y+e.y,1), round(o.z+e.z,1)]
        except Exception:
            pass
        names.append(rec)
        res["overlaps"].append(rec)
    L("BOX %s n=%d %s" % (name, len(names), [x["actor"] for x in names][:30]))

# sphere samples along x=520 and x=536
for x in (520, 536):
    for y in range(-4540, -4479, 8):
        try:
            ov = U.SystemLibrary.sphere_overlap_actors(W, V(x, y, 100), 20.0, OBJ, None, []) or []
        except Exception as ex:
            L("sph fail %s" % ex)
            ov = []
        labs = [lab(a) for a in ov]
        if labs:
            L("SPH %s,%s n=%d %s" % (x, y, len(labs), labs[:20]))
            res["overlaps"].append({"sph": [x,y,100], "actors": labs})

L("DONE traces=%d overlaps=%d" % (len(res["traces"]), len(res["overlaps"])))
path = os.path.join(OUT, "s16k8_fixg.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
