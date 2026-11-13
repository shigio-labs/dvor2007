# -*- coding: utf-8 -*-
"""s16k7_probe: name brown wall panels, pink cubes, yard lime/goal, lights, door."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "south": [], "desk": [], "pinkish": [], "yard": [], "lights": [], "door": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K7P " + s)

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

def rot_pyr(a):
    try:
        r = a.get_actor_rotation()
        return [round(float(r.pitch), 2), round(float(r.yaw), 2), round(float(r.roll), 2)]
    except Exception:
        return None

def bounds3(a):
    try:
        o, e = a.get_actor_bounds(False)
        return [round(o.x,1), round(o.y,1), round(o.z,1)], [round(e.x,1), round(e.y,1), round(e.z,1)], round(o.z-e.z,1), round(o.z+e.z,1)
    except Exception:
        return None, None, None, None

def cls(a):
    try:
        return a.get_class().get_name()
    except Exception:
        return "?"

def meshes_mats(a):
    ms, mts = [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                m = c.get_editor_property("static_mesh")
                if m:
                    ms.append(m.get_name())
            except Exception:
                pass
            try:
                for i in range(int(c.get_num_materials() or 0)):
                    mat = c.get_material(i)
                    if mat:
                        mts.append(mat.get_name())
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

def hidden(a):
    try:
        return bool(a.is_hidden_ed()) if hasattr(a, "is_hidden_ed") else None
    except Exception:
        return None

def in_game_hidden(a):
    try:
        return bool(a.is_actor_hidden_in_game()) if hasattr(a, "is_actor_hidden_in_game") else None
    except Exception:
        try:
            return bool(a.get_editor_property("hidden"))
        except Exception:
            return None

def rec(a):
    o, e, zmin, zmax = bounds3(a)
    ms, mts = meshes_mats(a)
    return {
        "lb": lab(a), "cls": cls(a), "loc": loc_xyz(a), "rot": rot_pyr(a),
        "origin": o, "ext": e, "zmin": zmin, "zmax": zmax,
        "mesh": ms, "mat": mts, "hid_game": in_game_hidden(a),
    }

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors=%d" % len(actors))

# --- south wall / radiator / bed corner (04b) ---
# camera was 620,-4700 looking south at 500,-4855. Radiator right of nightstand.
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    o, e, zmin, zmax = bounds3(a)
    if not e:
        continue
    # skip huge volumes
    if max(e) > 600:
        continue
    # south-wall room slice (include floor pink box)
    if 400 <= loc[0] <= 950 and -4980 <= loc[1] <= -4700 and 640 <= loc[2] <= 1100:
        r = rec(a)
        res["south"].append(r)
        L("SOUTH %s cls=%s loc=%s rot=%s ext=%s zmin=%s zmax=%s mesh=%s mat=%s hid=%s" % (
            r["lb"], r["cls"], r["loc"], r["rot"], r["ext"], r["zmin"], r["zmax"], r["mesh"], r["mat"], r["hid_game"]))

# --- desk + floor in front of desk ---
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    o, e, zmin, zmax = bounds3(a)
    if not e or max(e) > 250:
        continue
    if 580 <= loc[0] <= 860 and -4680 <= loc[1] <= -4480 and 650 <= loc[2] <= 850:
        r = rec(a)
        res["desk"].append(r)
        L("DESK %s cls=%s loc=%s rot=%s ext=%s zmin=%s mesh=%s mat=%s hid=%s" % (
            r["lb"], r["cls"], r["loc"], r["rot"], r["ext"], r["zmin"], r["mesh"], r["mat"], r["hid_game"]))

# --- any visible actor with pink/default/worldgrid mat, or eraser/cube name, in the flat ---
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    if not (350 <= loc[0] <= 1100 and -5200 <= loc[1] <= -4400 and 640 <= loc[2] <= 1100):
        continue
    n = lab(a)
    ms, mts = meshes_mats(a)
    blob = " ".join(ms + mts + [n])
    if re.search(r"Eraser|Pink|WorldGrid|DefaultMaterial|Engine.*Cube|M_M_Cube|Material_0$|BasicShape", blob, re.I) or (
        any(m == "Cube" or m == "Sphere" for m in ms) and re.search(r"Eraser|Pink|Box|Debug|Proxy|Cube", n, re.I)
    ):
        r = rec(a)
        res["pinkish"].append(r)
        L("PINKISH %s cls=%s loc=%s ext=%s zmin=%s mesh=%s mat=%s hid=%s" % (
            r["lb"], r["cls"], r["loc"], r["ext"], r["zmin"], r["mesh"], r["mat"], r["hid_game"]))

# --- mid-yard lime / goal ---
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    o, e, zmin, zmax = bounds3(a)
    if not e or max(e) > 800:
        continue
    if not (0 <= loc[0] <= 1200 and -3800 <= loc[1] <= -2000 and -20 <= loc[2] <= 400):
        continue
    n = lab(a)
    ms, mts = meshes_mats(a)
    blob = " ".join([n, cls(a)] + ms + mts)
    interesting = bool(re.search(
        r"Goal|Wire|Debug|Box|Trigger|Expo|Park|Frame|Rect|Cube|Plane|Volume|Target|Billboard|Unlit|Emissive",
        blob, re.I))
    thin_long = (min(e) <= 10 and max(e) >= 40)
    if interesting or thin_long:
        r = rec(a)
        res["yard"].append(r)
        L("YARD %s cls=%s loc=%s ext=%s zmin=%s zmax=%s mesh=%s mat=%s hid=%s" % (
            r["lb"], r["cls"], r["loc"], r["ext"], r["zmin"], r["zmax"], r["mesh"], r["mat"], r["hid_game"]))

# --- lights / sky / PP ---
def prop(obj, names):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
            pass
    return None

for a in actors:
    n = lab(a)
    cn = cls(a)
    loc = loc_xyz(a) or [0, 0, 0]
    is_light = "Light" in cn or re.search(r"SkyLight|PostProcess|PPV|Lamp|Sodium|StreetLight|LGT_", n, re.I)
    if not is_light:
        continue
    info = {"lb": n, "cls": cn, "loc": loc, "comps": []}
    try:
        for c in a.get_components_by_class(U.ActorComponent):
            ccn = c.get_class().get_name()
            if not re.search(r"Light|PostProcess|SkyLight", ccn, re.I):
                continue
            ci = {
                "cn": ccn, "name": c.get_name(),
                "intensity": prop(c, ["intensity", "Intensity"]),
                "atten": prop(c, ["attenuation_radius", "AttenuationRadius"]),
                "color": str(prop(c, ["light_color", "LightColor", "color"]))[:80],
            }
            # PP settings
            if "PostProcess" in ccn:
                try:
                    st = c.get_editor_property("settings")
                    ci["bias"] = prop(st, ["auto_exposure_bias", "AutoExposureBias"])
                    ci["minb"] = prop(st, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])
                    ci["maxb"] = prop(st, ["auto_exposure_max_brightness", "AutoExposureMaxBrightness"])
                except Exception as ex:
                    ci["pp_err"] = str(ex)[:80]
            info["comps"].append(ci)
    except Exception as ex:
        info["err"] = str(ex)[:80]
    # also actor-level intensity for Light actors
    try:
        if hasattr(a, "get_components_by_class"):
            pass
    except Exception:
        pass
    res["lights"].append(info)
    if re.search(r"SkyLight|PostProcess|PPV|Sodium|Street|Yard|Lamp|LGT_", n, re.I) or "SkyLight" in cn or "PostProcess" in cn:
        L("LIGHT %s cls=%s loc=%s comps=%s" % (n, cn, loc, info["comps"]))

# --- Door_Entrance ---
for want in ("Door_Entrance", "Door_Entrance_Skin_CCBY"):
    a = None
    for x in actors:
        if lab(x) == want:
            a = x; break
    if not a:
        L("MISSING %s" % want); continue
    r = rec(a)
    res["door"].append(r)
    L("DOOR %s loc=%s rot=%s ext=%s zmin=%s zmax=%s" % (want, r["loc"], r["rot"], r["ext"], r["zmin"], r["zmax"]))
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                wl = xyz(c.get_world_location())
            except Exception:
                wl = None
            try:
                col = str(c.get_collision_enabled())
            except Exception:
                col = "?"
            L("  comp %s world=%s col=%s" % (c.get_name(), wl, col))
    except Exception as ex:
        L("door comps %s" % ex)

path = os.path.join(OUT, "s16k7_probe.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s south=%d desk=%d pinkish=%d yard=%d lights=%d" % (
    path, len(res["south"]), len(res["desk"]), len(res["pinkish"]), len(res["yard"]), len(res["lights"])))
