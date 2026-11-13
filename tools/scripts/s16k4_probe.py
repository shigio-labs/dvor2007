# -*- coding: utf-8 -*-
"""s16k4_probe: inventory only. No hides, no nocol, no save."""
import unreal as U, os, sys, json, math, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {
    "log": [], "shapes": [], "volumes": [], "playerstarts": [],
    "thin": [], "wires": [], "win_glow": [], "lights": [],
    "sky": [], "pp": [], "fog": [], "traces": {}, "nearby": {},
    "interact_actors": [], "new_props": [],
}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4P " + s)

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


def is_hid(a):
    try:
        return is_hid(a)
    except Exception:
        try:
            return bool(a.get_editor_property('hidden'))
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

def cname(c):
    try:
        return c.get_name()
    except Exception:
        return "?"

def ccls(c):
    try:
        return c.get_class().get_name()
    except Exception:
        return "?"

def prop(obj, names, default=None):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
            pass
    return default

def meshes_mats(a):
    ms, mts = [], []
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
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

# Load persistent (streaming courtyard + flat)
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W = U.EditorLevelLibrary.get_editor_world()

SHAPE_CLASSES = (
    U.ShapeComponent, U.BoxComponent, U.CapsuleComponent, U.SphereComponent,
    U.BillboardComponent, U.ArrowComponent,
)
# also TextRender, DrawFrustum if present
extra_comp = []
for cn in ("TextRenderComponent", "DrawFrustumComponent", "SplineComponent"):
    try:
        extra_comp.append(getattr(U, cn))
    except Exception:
        pass

all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors=%d" % len(all_actors))

# ---- 1) visible/hidden shape & debug components
for a in all_actors:
    lb = lab(a)
    t = loc_xyz(a)
    cn = cls(a)
    if "PlayerStart" in cn or "PlayerStart" in lb:
        res["playerstarts"].append({"lb": lb, "cls": cn, "loc": t, "hidden": bool(prop(a, ["hidden", "b_hidden"], False)),
                                    "hidden_in_game": is_hid(a)})
    if "Volume" in cn or "Trigger" in cn or "ExposureZone" in cn or "NavMesh" in cn or "NavModifier" in cn:
        res["volumes"].append({"lb": lb, "cls": cn, "loc": t, "hidden_in_game": is_hid(a)})

    comps = []
    try:
        comps.extend(list(a.get_components_by_class(U.ShapeComponent)))
    except Exception:
        pass
    try:
        comps.extend(list(a.get_components_by_class(U.BillboardComponent)))
    except Exception:
        pass
    try:
        comps.extend(list(a.get_components_by_class(U.ArrowComponent)))
    except Exception:
        pass
    # de-dup by name
    seen = set()
    uniq = []
    for c in comps:
        k = id(c)
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    for c in uniq:
        hid_game = bool(prop(c, ["hidden_in_game", "b_hidden_in_game"], None))
        vis = prop(c, ["visible", "b_visible"], None)
        # also is_visible if present
        try:
            iv = c.is_visible()
        except Exception:
            iv = None
        color = None
        try:
            sc = prop(c, ["shape_color", "ShapeColor"])
            if sc is not None:
                color = [round(getattr(sc, "r", 0), 3), round(getattr(sc, "g", 0), 3),
                         round(getattr(sc, "b", 0), 3)]
        except Exception:
            pass
        extent = None
        try:
            if hasattr(c, "get_scaled_box_extent"):
                extent = xyz(c.get_scaled_box_extent())
            elif hasattr(c, "box_extent"):
                extent = xyz(c.box_extent)
        except Exception:
            pass
        cap = None
        try:
            if hasattr(c, "get_scaled_capsule_radius"):
                cap = [round(c.get_scaled_capsule_radius(), 1),
                       round(c.get_scaled_capsule_half_height(), 1)]
        except Exception:
            pass
        rec = {
            "actor": lb, "acls": cn, "comp": cname(c), "ccls": ccls(c),
            "loc": t, "hidden_in_game": hid_game, "visible": vis, "is_visible": iv,
            "color": color, "extent": extent, "capsule": cap,
            "actor_hidden": is_hid(a),
        }
        # keep all; later we filter visibly-interesting
        res["shapes"].append(rec)

# ---- 2) thin meshes / wires (possible stray lines)
for a in all_actors:
    lb = lab(a)
    t = loc_xyz(a)
    sc = None
    try:
        s = a.get_actor_scale3d()
        sc = [round(s.x, 3), round(s.y, 3), round(s.z, 3)]
    except Exception:
        pass
    ms, mts = meshes_mats(a)
    # thin if any scale axis very small, or name looks like wire/line/cable, or mesh is Cylinder/Plane with tiny scale
    thin_scale = sc and any(abs(v) < 0.05 for v in sc) and max(abs(v) for v in sc) > 0.2
    name_wire = bool(re.search(r"Wire|Cable|PowerLine|Line_|Spline|Cord|Rope", lb, re.I))
    mesh_wire = any(re.search(r"Wire|Cable|Line|Spline", m, re.I) for m in ms + mts)
    if name_wire or mesh_wire:
        res["wires"].append({"lb": lb, "cls": cls(a), "loc": t, "scale": sc, "mesh": ms[:3], "mat": mts[:3],
                             "hidden": is_hid(a)})
    elif thin_scale and not lb.startswith("S16K_WinGlow") and not lb.startswith("S16I_WinGlow") and not lb.startswith("S16K_BalGlow") and not lb.startswith("S16H_"):
        res["thin"].append({"lb": lb, "cls": cls(a), "loc": t, "scale": sc, "mesh": ms[:3], "mat": mts[:3],
                            "rot": rot_yp(a), "hidden": is_hid(a)})

# ---- 3) window glow cards + lights + sky / PP
glow_re = re.compile(r"WinGlow|WinEmi|BalGlow|WinLight|BalBulb", re.I)
podyezd_re = re.compile(r"podyezd|podezd|entrance.?light|lobby.?light|S16H_Pod|S16G_Pod|Entr(ance)?Light|Lamp_Entrance", re.I)
for a in all_actors:
    lb = lab(a)
    t = loc_xyz(a)
    cn = cls(a)
    if glow_re.search(lb):
        ms, mts = meshes_mats(a)
        hid = is_hid(a)
        sc = None
        try:
            s = a.get_actor_scale3d()
            sc = [round(s.x, 3), round(s.y, 3), round(s.z, 3)]
        except Exception:
            pass
        res["win_glow"].append({"lb": lb, "loc": t, "rot": rot_yp(a), "scale": sc, "mesh": ms, "mat": mts, "hidden": hid, "cls": cn})
    # lights
    try:
        lcs = list(a.get_components_by_class(U.LightComponent))
    except Exception:
        lcs = []
    for c in lcs:
        inten = prop(c, ["intensity", "Intensity"])
        color = prop(c, ["light_color", "LightColor"])
        col = None
        if color is not None:
            try:
                col = [round(color.r, 3), round(color.g, 3), round(color.b, 3)]
            except Exception:
                col = str(color)[:80]
        kind = "podyezd" if podyezd_re.search(lb) or podyezd_re.search(cls(a)) else "light"
        # also catch sky
        is_sky = "Sky" in ccls(c) or "Sky" in cn or "Sky" in lb
        rec = {"lb": lb, "cls": cn, "ccls": ccls(c), "loc": t, "intensity": inten, "color": col,
               "hidden": is_hid(a), "kind": "sky" if is_sky else kind,
               "cast_shadows": prop(c, ["cast_shadows", "b_cast_shadows"])}
        if is_sky:
            rec["indirect"] = prop(c, ["indirect_lighting_intensity", "IndirectLightingIntensity"])
            rec["sky_intensity"] = prop(c, ["intensity"])
            res["sky"].append(rec)
        else:
            res["lights"].append(rec)
    # post process / exposure
    try:
        pps = list(a.get_components_by_class(U.PostProcessComponent))
    except Exception:
        pps = []
    for c in pps:
        s = prop(c, ["settings", "Settings"])
        rec = {"lb": lb, "cls": cn, "loc": t, "unbound": prop(c, ["unbound", "b_unbound"]),
               "priority": prop(c, ["priority", "Priority"]),
               "blend_weight": prop(c, ["blend_weight", "BlendWeight"])}
        if s is not None:
            rec["exp_bias"] = prop(s, ["auto_exposure_bias", "AutoExposureBias"])
            rec["exp_min"] = prop(s, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])
            rec["exp_max"] = prop(s, ["auto_exposure_max_brightness", "AutoExposureMaxBrightness"])
            rec["ov_bias"] = prop(s, ["override_auto_exposure_bias", "b_override_auto_exposure_bias"])
        res["pp"].append(rec)
    try:
        fogs = list(a.get_components_by_class(U.ExponentialHeightFogComponent))
    except Exception:
        fogs = []
    for c in fogs:
        res["fog"].append({"lb": lb, "density": prop(c, ["fog_density", "FogDensity"]),
                           "lum": str(prop(c, ["fog_inscattering_luminance", "FogInscatteringLuminance"]))[:120]})

# ---- 4) interact actors + traces
targets = {
    "bath_door": {"actor": "S9_Door_Bathroom", "eye": (940, -5038, 860), "yaw": -90},
    "bath_inside": {"actor": "S9_Door_Bathroom", "eye": (978, -5200, 860), "yaw": 90},  # approx inside after walk
    "bath_walk": {"actor": None, "eye": (940, -5038, 770), "end": (940, -5038 - 200, 770)},
    "desk_switch": {"actor": "S9_Switch_Desk", "eye": (765, -4640, 860), "yaw": 90},
    "desk_switch_b": {"actor": "S9_Switch_Desk", "eye": (640, -4650, 860), "yaw": 50},
    "curtain": {"actor": "S10_Curtain_Room", "eye": (540, -4700, 860), "yaw": 90},
    "fridge": {"actor": "S10_Fridge_Door", "eye": (985, -4862, 860), "yaw": 180},
    "fridge_close": {"actor": "S10_Fridge_Door", "eye": (975, -4840, 860), "yaw": 200},
}

# record interact actors
want_names = {"S9_Door_Bathroom", "S9_Switch_Bath", "S9_Switch_Desk", "S10_Curtain_Room",
              "S10_Curtain_Kitchen", "S10_Fridge_Door", "S9_Switch_Desk_Plate"}
by = {}
for a in all_actors:
    lb = lab(a)
    if lb in want_names or re.search(r"S9_Door_Bathroom|S9_Switch_Desk|S10_Curtain_Room|S10_Fridge_Door|S10_Bath_Jamb|K_BathDoor|S9_Bath_|S16G_Door_apt|S16K_Mesh_|S16H_Desk_|S16H_Room_|S16K_Poster|wallpaper|cornice|skirting|sideboard", lb, re.I):
        ms, mts = meshes_mats(a)
        col_on = None
        try:
            col_on = a.actor_enable_collision
        except Exception:
            try:
                col_on = a.get_editor_property("actor_enable_collision")
            except Exception:
                pass
        rec = {"lb": lb, "cls": cls(a), "loc": loc_xyz(a), "rot": rot_yp(a), "mesh": ms[:4], "mat": mts[:4],
               "hidden": is_hid(a), "col": col_on}
        if lb in want_names:
            res["interact_actors"].append(rec)
        if re.search(r"^S16[GHK]_", lb):
            res["new_props"].append(rec)
        by[lb] = a

def first_hit(start, end, ignore=None):
    ign = ignore or []
    try:
        h = U.SystemLibrary.line_trace_single(
            W, U.Vector(*start), U.Vector(*end),
            U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign, U.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return {"err": str(ex)}
    if not h:
        return {"hit": False}
    try:
        ok = bool(h)
        # HitResult in some bindings is a struct
        actor = None
        comp = None
        loc = None
        try:
            actor = h.get_actor() if hasattr(h, "get_actor") else getattr(h, "actor", None)
        except Exception:
            actor = getattr(h, "actor", None)
        try:
            comp = getattr(h, "component", None) or (h.get_component() if hasattr(h, "get_component") else None)
        except Exception:
            pass
        try:
            loc = xyz(getattr(h, "impact_point", None) or getattr(h, "location", None))
        except Exception:
            pass
        # tuple form?
        if isinstance(h, (tuple, list)) and len(h) >= 2:
            # (bool, hitresult) sometimes
            pass
        return {
            "hit": True,
            "actor": lab(actor) if actor else None,
            "acls": cls(actor) if actor else None,
            "comp": cname(comp) if comp else None,
            "ccls": ccls(comp) if comp else None,
            "loc": loc,
        }
    except Exception as ex:
        return {"hit": True, "parse_err": str(ex), "raw": str(h)[:200]}

def yaw_fwd(yaw_deg):
    r = math.radians(yaw_deg)
    return (math.cos(r), math.sin(r), 0.0)

for key, spec in targets.items():
    eye = spec["eye"]
    rec = {"eye": list(eye)}
    tgt = by.get(spec.get("actor")) if spec.get("actor") else None
    if tgt:
        rec["target"] = {"lb": lab(tgt), "loc": loc_xyz(tgt), "cls": cls(tgt)}
        tl = tgt.get_actor_location()
        rec["trace_to_actor"] = first_hit(eye, (tl.x, tl.y, tl.z), [])
        # also slightly towards actor from eye (230 cm interact)
        dx, dy, dz = tl.x - eye[0], tl.y - eye[1], tl.z - eye[2]
        dist = math.sqrt(dx*dx+dy*dy+dz*dz) + 1e-3
        end = (eye[0] + dx/dist*230, eye[1] + dy/dist*230, eye[2] + dz/dist*230)
        rec["trace_230_to_actor"] = first_hit(eye, end, [])
    if "yaw" in spec:
        fx, fy, fz = yaw_fwd(spec["yaw"])
        end = (eye[0] + fx*230, eye[1] + fy*230, eye[2] + 0)
        rec["trace_yaw230"] = first_hit(eye, end, [])
        # slightly up/down
        rec["trace_yaw230_up"] = first_hit((eye[0], eye[1], eye[2]-20), (end[0], end[1], eye[2]+20), [])
    if "end" in spec:
        rec["trace_path"] = first_hit(eye, spec["end"], [])
        # capsule-like samples along walk
        rec["walk_hits"] = []
        sx, sy, sz = eye
        ex, ey, ez = spec["end"]
        for i in range(8):
            u = i / 7.0
            p = (sx+(ex-sx)*u, sy+(ey-sy)*u, sz)
            rec["walk_hits"].append({"p": [round(v,1) for v in p], "down": first_hit((p[0],p[1],p[2]+80), (p[0],p[1],p[2]-80), []),
                                     "fwd": first_hit(p, (p[0], p[1]-30, p[2]), [])})
    res["traces"][key] = rec

    # nearby new props (S16G/H/K) within 250 cm of eye or target
    near = []
    pts = [eye]
    if tgt:
        tl = tgt.get_actor_location()
        pts.append((tl.x, tl.y, tl.z))
    for a in all_actors:
        lb = lab(a)
        if not re.search(r"^S16[GHK]_|S9_Bath_|K_Bath|Door_apt|wallpaper|Cornice|Skirting|Sideboard|Jamb|Nalichnik|DoorSkin", lb, re.I):
            # still include anything close with collision if name looks blocking
            if not re.search(r"Door|Frame|Jamb|Mesh_|Plane|WallPaper|Poster|Lamp|LCD|Monitor|Chair|Desk|Fridge", lb, re.I):
                continue
        try:
            p = a.get_actor_location()
        except Exception:
            continue
        ok = False
        for q in pts:
            if (p.x-q[0])**2 + (p.y-q[1])**2 + (p.z-q[2])**2 <= 280**2:
                ok = True
                break
        if not ok:
            continue
        ms, mts = meshes_mats(a)
        col = []
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    col.append([ccls(c), cname(c), str(prop(c, ["collision_enabled", "CollisionEnabled"]))])
                except Exception:
                    pass
        except Exception:
            pass
        near.append({"lb": lb, "cls": cls(a), "loc": loc_xyz(a), "mesh": ms[:3], "mat": mts[:3],
                     "hidden": is_hid(a), "col": col[:4]})
    res["nearby"][key] = near

# summarize shape visibility
vis_shapes = [s for s in res["shapes"] if s.get("hidden_in_game") is False or s.get("is_visible") is True]
res["shapes_visible_count"] = len(vis_shapes)
res["shapes_total"] = len(res["shapes"])
# group visible by class
from collections import Counter
res["shapes_visible_classes"] = Counter((s["acls"], s["ccls"]) for s in vis_shapes).most_common(40)
res["shapes_visible_sample"] = vis_shapes[:80]
# keep only visible + interesting in the big list to cap size? keep all but we can write both
# actually dump visible separately and drop huge hidden list except counts
hidden_n = sum(1 for s in res["shapes"] if s.get("hidden_in_game") is True)
res["shapes_hidden_count"] = hidden_n
# keep all visible and any with color or PlayerStart/ped/seat/car/exposure
keep_shapes = []
for s in res["shapes"]:
    interesting = (s.get("hidden_in_game") is False) or (s.get("is_visible") is True) or (
        re.search(r"PlayerStart|Pedestrian|Seat|Switch|Curtain|Exposure|Trigger|Car|Umbrella|Bench|Capsule|Nav", str(s), re.I))
    if interesting:
        keep_shapes.append(s)
res["shapes"] = keep_shapes

outp = os.path.join(OUT, "s16k4_probe.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("shapes_total=%s visible=%s win_glow=%d lights=%d wires=%d thin=%d" % (
    res["shapes_total"], res["shapes_visible_count"], len(res["win_glow"]),
    len(res["lights"]), len(res["wires"]), len(res["thin"])))
print("OK")
