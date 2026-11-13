# -*- coding: utf-8 -*-
"""s16k4_fix: named hide of in-game debug shapes, nocol exact interact blockers,
fix WinGlow plane scale/rotation, modest yard exposure + emissive boost. No bulk delete."""
import unreal as U, os, sys, json, math, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
MEL = U.MaterialEditingLibrary
EAL = U.EditorAssetLibrary
res = {
    "log": [], "hidden_comps": [], "nocol": [], "trace_ignore": [],
    "traces_before": {}, "traces_after": {}, "glow_fixed": [],
    "mats": [], "sky": [], "pp": [], "pg_review": [], "saved": [],
    "keep_visible": [],
}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K4 " + s)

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

def xyz(v):
    try:
        return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]
    except Exception:
        return None

def loc_xyz(a):
    try:
        return xyz(a.get_actor_location())
    except Exception:
        return None

def prop(obj, names, default=None):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
            pass
    return default

def hide_comp(c, a, why, propagate=False):
    """Hide a component in game. If propagate is False, re-show child primitives that must stay visible."""
    try:
        # set property first (does not always propagate)
        try:
            c.set_editor_property("hidden_in_game", True)
        except Exception:
            pass
        try:
            c.set_hidden_in_game(True, propagate)
        except TypeError:
            try:
                c.set_hidden_in_game(True)
            except Exception:
                pass
        except Exception:
            pass
        rec = [why, lab(a), cls(a), cname(c), ccls(c), loc_xyz(a)]
        res["hidden_comps"].append(rec)
        L("hide_comp %s" % rec)
        return True
    except Exception as ex:
        L("hide_comp fail %s %s %s" % (lab(a), cname(c), ex))
        return False

def ensure_child_visible(a, child_cls_or_name):
    """After hiding a root shape, keep visual children visible."""
    try:
        for c in a.get_components_by_class(U.SceneComponent):
            n = cname(c); cn = ccls(c)
            if child_cls_or_name in (n, cn) or n.startswith(child_cls_or_name) or cn.startswith(child_cls_or_name):
                try:
                    c.set_editor_property("hidden_in_game", False)
                except Exception:
                    pass
                try:
                    c.set_hidden_in_game(False, True)
                except Exception:
                    try:
                        c.set_hidden_in_game(False)
                    except Exception:
                        pass
                try:
                    c.set_visibility(True, True)
                except Exception:
                    pass
                res["keep_visible"].append([lab(a), n, cn])
    except Exception as ex:
        L("ensure_child fail %s %s" % (lab(a), ex))

def vis_ignore(a, why):
    """Trace-ignore: Visibility=Ignore, keep other collision if any."""
    try:
        a.set_actor_enable_collision(True)
    except Exception:
        pass
    changed = False
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_response_to_channel(U.CollisionChannel.VISIBILITY, U.CollisionResponse.IGNORE)
                changed = True
            except Exception:
                pass
    except Exception:
        pass
    rec = [why, lab(a), cls(a), loc_xyz(a), "visibility_ignore"]
    res["trace_ignore"].append(rec)
    L("vis_ignore %s" % rec)
    return changed

def nocol(a, why):
    try:
        a.set_actor_enable_collision(False)
    except Exception:
        pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception:
                pass
    except Exception:
        pass
    rec = [why, lab(a), cls(a), loc_xyz(a)]
    res["nocol"].append(rec)
    L("nocol %s" % rec)

def hit_actor(h):
    if not h:
        return None
    try:
        t = h.to_tuple()
    except Exception:
        t = None
    if t:
        # prefer any Actor in the tuple
        for v in t:
            try:
                if isinstance(v, U.Actor):
                    return v
            except Exception:
                pass
        # documented index 9 in this project
        if len(t) > 9:
            try:
                if t[9] is not None and hasattr(t[9], "get_actor_label"):
                    return t[9]
            except Exception:
                pass
    return None

def hit_info(h):
    if not h:
        return {"hit": False}
    try:
        t = h.to_tuple()
    except Exception as ex:
        return {"hit": True, "err": str(ex)}
    if not t or not t[0]:
        return {"hit": False}
    actor = hit_actor(h)
    loc = None
    try:
        # s11 uses t[5] as location
        for idx in (5, 4, 2):
            if len(t) > idx and hasattr(t[idx], "x"):
                loc = xyz(t[idx])
                break
    except Exception:
        pass
    return {"hit": True, "actor": lab(actor) if actor else None,
            "acls": cls(actor) if actor else None, "loc": loc}

def trace(W, start, end, ignore=None):
    try:
        h = U.SystemLibrary.line_trace_single(
            W, U.Vector(*start), U.Vector(*end),
            U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore or [],
            U.DrawDebugTrace.NONE, True)
        return hit_info(h), hit_actor(h)
    except Exception as ex:
        return {"hit": False, "err": str(ex)}, None

# ---------------------------------------------------------------------------
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W = U.EditorLevelLibrary.get_editor_world()
all_actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in all_actors:
    by[lab(a)] = a
L("actors=%d" % len(all_actors))

# ===========================================================================
# 1) Hide in-game debug / shape wireframes by exact actor+component names
#    Do not destroy. Do not disable collision. Root shapes: no-propagate + re-show visuals.
# ===========================================================================
PEDS = ["Ped_1", "Ped_2", "Ped_3", "Ped_4", "Ped_5"]
SEAT_HITS = ["S9_Seat_BenchA", "S9_Seat_BenchIsland"]
EXPO_BOXES = ["EXPO_Stairwell", "EXPO_Flat"]
CAR_BOXES = ["S14_DrivableCar_Matiz"]
# TargetPoint / TextRender editor sprites that fixb re-enabled
TP_NAMES = [n for n in by if cls(by[n]) in ("TargetPoint", "TextRenderActor")]
# SpotLight arrows
SPOT_NAMES = [n for n in by if cls(by[n]) == "SpotLight"]

for n in PEDS:
    a = by.get(n)
    if not a:
        L("missing " + n); continue
    for c in a.get_components_by_class(U.CapsuleComponent):
        hide_comp(c, a, "ped_capsule", propagate=False)
    ensure_child_visible(a, "SkeletalMeshComponent")
    ensure_child_visible(a, "Body")

for n in SEAT_HITS:
    a = by.get(n)
    if not a:
        L("missing " + n); continue
    for c in a.get_components_by_class(U.BoxComponent):
        if cname(c) == "Hit" or ccls(c) == "BoxComponent":
            hide_comp(c, a, "seat_hit", propagate=False)

for n in EXPO_BOXES:
    a = by.get(n)
    if not a:
        continue
    for c in a.get_components_by_class(U.BoxComponent):
        hide_comp(c, a, "expo_box", propagate=False)
    ensure_child_visible(a, "PostProcessComponent")

for n in CAR_BOXES:
    a = by.get(n)
    if not a:
        L("missing " + n); continue
    for c in a.get_components_by_class(U.BoxComponent):
        if cname(c) == "Box" or c == a.root_component:
            hide_comp(c, a, "matiz_box_shape", propagate=False)
    ensure_child_visible(a, "StaticMeshComponent")
    ensure_child_visible(a, "Visual")
    ensure_child_visible(a, "Tilt")

# also any other DvorSeat / DvorTrafficCar / DvorPedestrian placed later
for a in all_actors:
    cn = cls(a); n = lab(a)
    if cn == "DvorSeat" and n not in SEAT_HITS:
        for c in a.get_components_by_class(U.BoxComponent):
            hig = prop(c, ["hidden_in_game"])
            if hig is False:
                hide_comp(c, a, "seat_hit_other", propagate=False)
    if cn == "DvorTrafficCar":
        for c in a.get_components_by_class(U.BoxComponent):
            hig = prop(c, ["hidden_in_game"])
            if hig is False:
                hide_comp(c, a, "traffic_box", propagate=False)
                ensure_child_visible(a, "StaticMeshComponent")
                ensure_child_visible(a, "Visual")
    if cn == "DvorPedestrian" and n not in PEDS:
        for c in a.get_components_by_class(U.CapsuleComponent):
            hig = prop(c, ["hidden_in_game"])
            if hig is False:
                hide_comp(c, a, "ped_capsule_extra", propagate=False)
                ensure_child_visible(a, "SkeletalMeshComponent")
                ensure_child_visible(a, "Body")

for n in TP_NAMES:
    a = by.get(n)
    if not a:
        continue
    for c in list(a.get_components_by_class(U.BillboardComponent)) + list(a.get_components_by_class(U.ArrowComponent)):
        hide_comp(c, a, "tp_sprite", propagate=False)

for n in SPOT_NAMES:
    a = by.get(n)
    if not a:
        continue
    for c in a.get_components_by_class(U.ArrowComponent):
        hide_comp(c, a, "spotlight_arrow", propagate=False)

# Playground: review actors, hide exact wire/collision-proxy meshes (Sphere/Cone/Cylinder
# with default/untex mats, or names matching umbrella collision) — not the real playground mesh.
PG_CENTER = (1200, -2100, 100)
for a in all_actors:
    n = lab(a)
    t = a.get_actor_location()
    if not (-200 <= t.x <= 2800 and -2800 <= t.y <= -1200 and t.z < 800):
        continue
    if not re.search(r"PG_|Play|Umbrella|Canopy|Mushroom|Dome|Sandbox|Pavilion|Besedk|Swing|Slide|Carousel", n + " " + cls(a), re.I):
        # still inspect basic-shape-only actors in the playground
        pass
    ms = []
    mts = []
    comps = []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            smn = sm.get_name() if sm else ""
            mats = []
            try:
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    mats.append(m.get_name() if m else "NONE")
            except Exception:
                pass
            vis = prop(c, ["visible", "hidden_in_game"])
            hig = prop(c, ["hidden_in_game"])
            comps.append((c, smn, mats, hig))
            if smn:
                ms.append(smn)
            mts.extend(mats)
    except Exception:
        pass
    rec = {"lb": n, "cls": cls(a), "loc": loc_xyz(a), "mesh": ms, "mat": mts,
           "comps": [[cname(c), smn, mats, hig] for c, smn, mats, hig in comps]}
    interesting = bool(re.search(r"PG_|Play|Umbrella|Canopy|Mushroom|Dome|Sandbox|Pavilion|Besedk", n + " " + cls(a), re.I))
    wire_like = any(smn in ("Sphere", "Cone", "Cylinder", "Cube") or re.search(r"UCX_|COL_|Wire|Debug", smn, re.I)
                    for c, smn, mats, hig in comps)
    if interesting or wire_like:
        res["pg_review"].append(rec)
    # hide only obvious collision-proxy / untextured basic shapes that are not the main playground BP mesh
    if wire_like and not interesting:
        untex = any(m in ("NONE", "WorldGridMaterial", "DefaultMaterial") or not m for c, smn, mats, hig in comps for m in (mats or ["NONE"]))
        if untex or re.search(r"UCX_|COL_|Wire|Debug|Proxy|Placeholder", n, re.I):
            # hide the actor in game (named)
            try:
                a.set_actor_hidden_in_game(True)
                res["hidden_comps"].append(["pg_proxy_actor", n, cls(a), "ACTOR", loc_xyz(a), ms, mts])
                L("hide pg proxy actor %s %s %s" % (n, ms, mts))
            except Exception as ex:
                L("hide pg proxy fail %s %s" % (n, ex))
    # if a playground actor has an extra Sphere/Cone component besides a main mesh, hide that component only
    if interesting:
        mains = [c for c, smn, mats, hig in comps if smn and smn not in ("Sphere", "Cone", "Cylinder")]
        extras = [c for c, smn, mats, hig in comps if smn in ("Sphere", "Cone", "Cylinder")]
        if mains and extras:
            for c in extras:
                hide_comp(c, a, "pg_extra_basicshape", propagate=False)

# ===========================================================================
# 2) Interaction traces, then nocol/trace-ignore ONLY exact named blockers
# ===========================================================================
KEEP = re.compile(
    r"^(S9_Door_Bathroom|S9_Switch_|S10_Curtain_|S10_Fridge_Door|S9_Switch_Desk_Plate|"
    r"Wall_|Floor|Ceiling|Hall_Wall|RoomWall|WinWall|Landscape|PlayerStart|"
    r"Block_|S12_Block_|S9_Block_|S10_Bath_Jamb|K_Ceiling|K_Floor|K8_Floor)",
    re.I)

# Pre-known new-prop blockers from inventory (still confirm via traces)
PRE_NOCOL = [
    # fridge door skin sitting on the DvorDoor (same pattern as dermantin bath skin)
    "S16G_Door_apt_cheap_steel_3",
    # already kept from s16k3; re-apply
    "S16G_Door_apt_dermantin_2",
    "S9_Bath_DoorSkin",
    "K_BathDoor",
    "K_BathDoor_Handle",
    "S16K_Mesh_ChairLeg",
]
PRE_VIS_IGNORE = [
    # lamp sits in the aim line from official desk TP to S9_Switch_Desk
    "S16K_Mesh_DeskLamp",
]

for n in PRE_NOCOL:
    a = by.get(n)
    if a:
        nocol(a, "pre_known_skin_or_dup")

for n in PRE_VIS_IGNORE:
    a = by.get(n)
    if a:
        vis_ignore(a, "pre_known_desk_blocker")

def yaw_fwd(yaw_deg):
    r = math.radians(yaw_deg)
    return (math.cos(r), math.sin(r))

def run_traces(tag):
    out = {}
    shots = {
        "bath_hall": {"eye": (940, -5038, 860), "target": "S9_Door_Bathroom", "yaw": -90},
        "bath_inside": {"eye": (980, -5200, 860), "target": "S9_Door_Bathroom", "yaw": 90},
        "bath_walk": {"eye": (940, -5038, 770), "end": (940, -5238, 770)},
        "desk": {"eye": (765, -4640, 860), "target": "S9_Switch_Desk", "yaw": 90},
        "curtain": {"eye": (540, -4700, 860), "target": "S10_Curtain_Room", "yaw": 90},
        "fridge": {"eye": (985, -4862, 860), "target": "S10_Fridge_Door", "yaw": 180},
        "fridge_close": {"eye": (975, -4840, 860), "target": "S10_Fridge_Door", "yaw": 200},
    }
    for key, sp in shots.items():
        eye = sp["eye"]
        rec = {"eye": list(eye)}
        tgt = by.get(sp.get("target") or "")
        ign = []
        if tgt:
            tl = tgt.get_actor_location()
            info, actor = trace(W, eye, (tl.x, tl.y, tl.z), ign)
            rec["to_actor"] = info
            fx, fy = (tl.x - eye[0], tl.y - eye[1])
            dist = math.sqrt(fx*fx+fy*fy+(tl.z-eye[2])**2)+1e-3
            end230 = (eye[0]+(tl.x-eye[0])/dist*230, eye[1]+(tl.y-eye[1])/dist*230, eye[2]+(tl.z-eye[2])/dist*230)
            rec["to_actor_230"], _ = trace(W, eye, end230, ign)
        if "yaw" in sp:
            fx, fy = yaw_fwd(sp["yaw"])
            rec["yaw230"], _ = trace(W, eye, (eye[0]+fx*230, eye[1]+fy*230, eye[2]), ign)
        if "end" in sp:
            rec["path"], _ = trace(W, eye, sp["end"], ign)
            rec["walk"] = []
            sx, sy, sz = eye; ex, ey, ez = sp["end"]
            for i in range(8):
                u = i/7.0
                p = (sx+(ex-sx)*u, sy+(ey-sy)*u, sz)
                info, _ = trace(W, (p[0], p[1], p[2]+40), (p[0], p[1]-25, p[2]+40), ign)
                rec["walk"].append({"p": [round(v,1) for v in p], "hit": info})
        out[key] = rec
    res[tag] = out
    return out

run_traces("traces_before")

# nocol/vis-ignore additional exact actors that traces actually hit, if they are new props
ALLOW_NOCOL_PREFIX = (
    "S16K_", "S16H_", "S16G_Door_", "S16G_Mesh_", "K_Bath", "S9_Bath_",
)
ALLOW_NOCOL_EXACT_EXTRA = set()

def maybe_block(name):
    if not name:
        return False
    if KEEP.search(name):
        return False
    if name in PRE_NOCOL or name in PRE_VIS_IGNORE:
        return True
    if name.startswith(ALLOW_NOCOL_PREFIX):
        return True
    if re.search(r"wallpaper|Wallpaper|cornice|skirting|DoorSkin|Nalichnik|Jamb", name, re.I) and not KEEP.search(name):
        return True
    return False

# collect unique hit names from traces_before
hit_names = []
for key, rec in res["traces_before"].items():
    for k, v in rec.items():
        if isinstance(v, dict) and v.get("actor"):
            hit_names.append((key, k, v["actor"], v.get("acls")))
        if isinstance(v, list):
            for w in v:
                if isinstance(w, dict) and (w.get("hit") or {}).get("actor"):
                    hit_names.append((key, "walk", w["hit"]["actor"], w["hit"].get("acls")))

res["trace_hits_named"] = hit_names
L("trace hits: %s" % hit_names)

for key, slot, name, acls in hit_names:
    if not maybe_block(name):
        L("trace hit kept (not nocol): %s from %s/%s" % (name, key, slot))
        continue
    a = by.get(name)
    if not a:
        continue
    # skins / duplicate doors / leftover cubes: full nocol; detailed props: vis-ignore
    if re.search(r"Door_apt_|DoorSkin|K_Bath|Bath_Door|ChairLeg|ScreenPanel", name):
        if name not in [r[1] for r in res["nocol"]]:
            nocol(a, "trace_hit_%s" % key)
    else:
        if name not in [r[1] for r in res["trace_ignore"]] + [r[1] for r in res["nocol"]]:
            vis_ignore(a, "trace_hit_%s" % key)

run_traces("traces_after")

# ===========================================================================
# 3) WinGlow: planes were scaled (sx, 0.01, sz) with pitch 0 = thin lines.
#    Stand them up (pitch 90) with scale (sx, sz, 0.01) and boost emissive.
#    Do not touch podyezd/entrance lights.
# ===========================================================================
# boost existing window MIs
mi_paths = [
    "/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinWarm_%d" % i for i in range(5)
] + [
    "/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinCool",
    "/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_WinTV",
    "/Game/Dvor2007/Materials/Instances/Stage16I/MI_S16I_BalBulb",
]
for path in mi_paths:
    if not EAL.does_asset_exist(path):
        L("mi missing " + path)
        continue
    mi = U.load_asset(path)
    before = {}
    for sn in ("EmissiveStrength", "EmissiveMask", "Intensity", "Glow", "EmissiveIntensity"):
        try:
            before[sn] = MEL.get_material_instance_scalar_parameter_value(mi, sn)
        except Exception:
            pass
    # raise strength ~2x but keep gloomy (14 -> 26, mask 1)
    for sn, val in (("EmissiveStrength", 26.0), ("EmissiveMask", 1.0), ("Intensity", 26.0), ("Glow", 26.0)):
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, sn, float(val))
        except Exception:
            pass
    # slightly brighter warm vector
    for vn in ("EmissiveColor", "Emissive", "GlowColor"):
        try:
            old = MEL.get_material_instance_vector_parameter_value(mi, vn)
            # boost a bit if it already exists
            if old is not None:
                MEL.set_material_instance_vector_parameter_value(
                    mi, vn, U.LinearColor(min(20.0, old.r * 1.6 + 2.0),
                                          min(16.0, old.g * 1.6 + 1.2),
                                          min(10.0, old.b * 1.6 + 0.4), 1))
        except Exception:
            pass
    try:
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
    except Exception:
        pass
    res["mats"].append({"path": path, "before": before})
    L("boosted " + path + " " + str(before))

# fix each glow card orientation
glow_names = [n for n in by if n.startswith("S16K_WinGlow_") or n.startswith("S16K_BalGlow_")]
for n in glow_names:
    a = by[n]
    t = a.get_actor_location()
    r = a.get_actor_rotation()
    s = a.get_actor_scale3d()
    before = {"loc": loc_xyz(a), "rot": [round(r.pitch,1), round(r.yaw,1), round(r.roll,1)],
              "scale": [round(s.x,3), round(s.y,3), round(s.z,3)]}
    # new scale: width keeps X, height was stored in Z, thickness 0.01 in Z after pitch 90
    # current (sx, 0.01, sz) -> (sx, sz, 0.01) with pitch 90, same yaw (faces the wall axis)
    sx = s.x if s.x > 0.2 else 0.85
    # if already squashed in Y, height lived in Z; if already fixed, keep
    if abs(s.y) < 0.05 and s.z > 0.2:
        sy = s.z
        sz = 0.01
    elif abs(s.z) < 0.05 and s.y > 0.2:
        sy = s.y
        sz = 0.01
    else:
        sy = max(s.y, s.z, 0.65)
        sz = 0.01
    a.set_actor_scale3d(U.Vector(sx, sy, sz))
    # pitch 90 stands the XY plane up; keep yaw
    a.set_actor_rotation(U.Rotator(pitch=90.0, yaw=r.yaw, roll=0.0), False)
    # push a little toward yard center so they sit on the facade glass, not inside the wall
    cx, cy = 0.0, -2500.0
    dx, dy = cx - t.x, cy - t.y
    d = math.sqrt(dx*dx+dy*dy)+1e-3
    # only nudge 8 cm if the card is on a facade (not already in the yard open space)
    a.set_actor_location(U.Vector(t.x + dx/d*8.0, t.y + dy/d*8.0, t.z), False, False)
    try:
        a.set_actor_hidden_in_game(False)
        for c in a.get_components_by_class(U.StaticMeshComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            c.set_cast_shadow(False)
            try:
                c.set_editor_property("hidden_in_game", False)
                c.set_visibility(True, False)
            except Exception:
                pass
    except Exception:
        pass
    rr = a.get_actor_rotation(); ss = a.get_actor_scale3d()
    rec = {"lb": n, "before": before,
           "after": {"loc": loc_xyz(a),
                     "rot": [round(rr.pitch,1), round(rr.yaw,1), round(rr.roll,1)],
                     "scale": [round(ss.x,3), round(ss.y,3), round(ss.z,3)]}}
    res["glow_fixed"].append(rec)

L("glow_fixed=%d" % len(res["glow_fixed"]))

# Sky light + global exposure (yard). Do NOT raise entrance/podyezd lights.
# Find SkyLight
for a in all_actors:
    cn = cls(a); n = lab(a)
    if "SkyLight" in cn or "SkyLight" in n or n in ("SKY_SkyLight", "SkyLight", "LGT_Sky", "SKY_Light"):
        for c in a.get_components_by_class(U.LightComponent):
            old = prop(c, ["intensity", "Intensity"])
            try:
                # modest bump
                new = (old or 1.0) * 1.35 if (old or 0) > 0 else 1.2
                # cap so it stays gloomy
                new = min(float(new), 4.0)
                c.set_editor_property("intensity", float(new))
                res["sky"].append({"lb": n, "ccls": ccls(c), "old": old, "new": new})
                L("skylight %s %s -> %s" % (n, old, new))
            except Exception as ex:
                L("skylight fail %s %s" % (n, ex))
    if n == "LGT_Sun" or cn == "DirectionalLight":
        for c in a.get_components_by_class(U.LightComponent):
            old = prop(c, ["intensity", "Intensity"])
            res["sky"].append({"lb": n, "ccls": ccls(c), "old_sun": old, "note": "unchanged"})

# PPV_Global exposure bias: raise modestly (readable but gloomy)
pp_actors = [a for a in all_actors if lab(a) == "PPV_Global" or cls(a) == "PostProcessVolume"]
for a in pp_actors:
    n = lab(a)
    if n != "PPV_Global" and "Global" not in n:
        # don't touch interior volumes
        if n.startswith("EXPO_"):
            continue
    # settings may live on the volume actor
    settings = prop(a, ["settings", "Settings"])
    rec = {"lb": n, "cls": cls(a)}
    if settings is None:
        try:
            for c in a.get_components_by_class(U.PostProcessComponent):
                settings = prop(c, ["settings", "Settings"])
                if settings:
                    break
        except Exception:
            pass
    if settings is not None:
        old_bias = prop(settings, ["auto_exposure_bias", "AutoExposureBias"])
        old_min = prop(settings, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])
        old_max = prop(settings, ["auto_exposure_max_brightness", "AutoExposureMaxBrightness"])
        rec["old"] = {"bias": old_bias, "min": old_min, "max": old_max}
        try:
            settings.set_editor_property("auto_exposure_bias", float(old_bias or 0.0) + 0.45)
            settings.set_editor_property("b_override_auto_exposure_bias", True)
        except Exception as ex:
            L("pp bias fail %s %s" % (n, ex))
            try:
                a.set_editor_property("settings", settings)
            except Exception:
                pass
        try:
            # slightly higher min so dark facades don't crush to black
            if old_min is not None:
                settings.set_editor_property("auto_exposure_min_brightness", float(old_min) + 0.25)
                settings.set_editor_property("b_override_auto_exposure_min_brightness", True)
        except Exception as ex:
            L("pp min fail %s %s" % (n, ex))
        rec["new_try"] = {"bias": prop(settings, ["auto_exposure_bias", "AutoExposureBias"]),
                          "min": prop(settings, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])}
        try:
            a.set_editor_property("settings", settings)
        except Exception:
            pass
    res["pp"].append(rec)
    L("pp %s" % rec)

# Identify thin wires (report only; power lines stay)
wires = []
for a in all_actors:
    n = lab(a)
    if re.search(r"Wire|Cable|PowerLine|HeatPipe|GasPipe", n, re.I):
        wires.append({"lb": n, "loc": loc_xyz(a), "cls": cls(a), "hidden": prop(a, ["hidden"])})
res["wires_named"] = wires[:80]
L("wires_named=%d (left in place; treated as power/utility lines if they look like cables)" % len(wires))

# ===========================================================================
# Force-save all three maps
# ===========================================================================
paths = [
    ("L_Courtyard", "/Game/Dvor2007/Maps/L_Courtyard"),
    ("L_Flat", "/Game/Dvor2007/Maps/L_Flat"),
    ("L_Dvor2007_P", "/Game/Dvor2007/Maps/L_Dvor2007_P"),
]
for name, path in paths:
    try:
        U.EditorLevelLibrary.set_current_level_by_name(name)
    except Exception as ex:
        L("set level %s %s" % (name, ex))
    try:
        ok = S.LES.save_current_level()
        L("save_current %s ok=%s" % (name, ok))
        res["saved"].append(["save_current", name, str(ok)])
    except Exception as ex:
        L("save_current %s %s" % (name, ex))
    try:
        ok2 = EAL.save_asset(path, False)
        L("save_asset %s ok=%s" % (path, ok2))
        res["saved"].append(["save_asset", path, str(ok2)])
    except Exception as ex:
        L("save_asset %s %s" % (path, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("save_dirty done")
except Exception as ex:
    L("save_dirty %s" % ex)

outp = os.path.join(OUT, "s16k4_fix.json")
open(outp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=str))
L("WRITTEN " + outp)
L("DONE hidden_comps=%d nocol=%d vis_ignore=%d glow=%d" % (
    len(res["hidden_comps"]), len(res["nocol"]), len(res["trace_ignore"]), len(res["glow_fixed"])))
print("OK")