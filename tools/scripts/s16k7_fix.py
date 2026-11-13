# -*- coding: utf-8 -*-
"""s16k7_fix: hide 04b brown panel fragments + pink leftovers; modest yard exposure;
identify lime goal; flip Door_Entrance so leaf covers route x=520."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "moved": [], "lights": [], "pp": [], "door": [], "yard": [], "pink_found": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K7 " + s)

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

def cls(a):
    try:
        return a.get_class().get_name()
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

def meshes_mats(a):
    ms, mts = [], []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                sm = c.get_editor_property("static_mesh")
                if sm: ms.append(sm.get_name())
            except Exception:
                pass
            try:
                n = int(c.get_num_materials())
            except Exception:
                n = 0
            for i in range(n):
                try:
                    m = c.get_material(i)
                    if m: mts.append(m.get_name())
                except Exception:
                    pass
    except Exception:
        pass
    return ms, mts

def prop(obj, names):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
            try:
                return getattr(obj, n)
            except Exception:
                continue
    return None

def R(pitch=0, yaw=0, roll=0):
    return U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll))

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
        lv = a.get_level() if hasattr(a, "get_level") else None
        if lv: lv.modify()
    except Exception:
        pass

def hide_actor(a, why):
    dirty(a)
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
                except Exception:
                    pass
        except Exception:
            pass
        dirty(a)
        res["hidden"].append([why, lab(a), loc_xyz(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def place(a, loc, pitch=0, yaw=0, roll=0, why=""):
    dirty(a)
    old, oldr = loc_xyz(a), rot_pyr(a)
    a.set_actor_location_and_rotation(
        U.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
        R(pitch, yaw, roll), False, True)
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    L("place %s %s/%s -> %s/%s ext=%s zmin=%s zmax=%s (%s)" % (
        lab(a), old, oldr, loc_xyz(a), rot_pyr(a), e, zmin, zmax, why))
    res["moved"].append([why, lab(a), old, loc_xyz(a), oldr, rot_pyr(a), e, zmin, zmax])

def sit_zmin(a, floor_z, why):
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    if zmin is None: return
    loc = a.get_actor_location()
    dz = float(floor_z) - zmin
    if abs(dz) < 0.5: return
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, True)
    dirty(a)
    L("sit %s zmin %.1f -> %.1f (%s)" % (lab(a), zmin, bounds3(a)[2], why))

def overlaps(o, e, xmin, xmax, ymin, ymax, zmin, zmax):
    if not o or not e: return False
    return (o[0]-e[0] <= xmax and o[0]+e[0] >= xmin and
            o[1]-e[1] <= ymax and o[1]+e[1] >= ymin and
            o[2]-e[2] <= zmax and o[2]+e[2] >= zmin)

def mat_basecolor(mat):
    # try to read a vector parameter that looks like base color
    if mat is None: return None
    try:
        mid = U.MaterialEditingLibrary
    except Exception:
        mid = None
    names = ["BaseColor", "base_color", "Color", "Tint", "Albedo"]
    if mid:
        for n in names:
            try:
                v = mid.get_material_instance_vector_parameter_value(mat, n)
                if v is not None:
                    return [round(float(v.r), 3), round(float(v.g), 3), round(float(v.b), 3), round(float(v.a), 3)]
            except Exception:
                pass
    return None

def is_magenta(rgb):
    if not rgb or len(rgb) < 3: return False
    r, g, b = rgb[0], rgb[1], rgb[2]
    return r >= 0.7 and b >= 0.7 and g <= 0.35

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
by = {}
for a in actors:
    n = lab(a)
    if n and n not in by:
        by[n] = a
L("actors %d unique_labels %d" % (len(actors), len(by)))

# ---------- inventory: floor pink near radiator, desk-front pink, lime/goal ----------
L("==== FLOOR BOX near radiator (bounds overlap) ====")
for a in actors:
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, 620, 760, -4930, -4860, 650, 740):
        continue
    if e and max(e) > 80:
        continue
    n = lab(a)
    ms, mts = meshes_mats(a)
    rec = {"lb": n, "cls": cls(a), "loc": loc_xyz(a), "rot": rot_pyr(a),
           "ext": e, "zmin": zmin, "mesh": ms, "mat": mts}
    res["pink_found"].append(["floor", rec])
    L("FLOOR_CAND %s cls=%s loc=%s ext=%s zmin=%s mesh=%s mat=%s" % (
        n, cls(a), loc_xyz(a), e, zmin, ms, mts))

L("==== DESK FRONT small ====")
for a in actors:
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, 680, 800, -4595, -4520, 740, 780):
        continue
    if e and max(e) > 30:
        continue
    n = lab(a)
    ms, mts = meshes_mats(a)
    rec = {"lb": n, "cls": cls(a), "loc": loc_xyz(a), "rot": rot_pyr(a),
           "ext": e, "zmin": zmin, "mesh": ms, "mat": mts}
    res["pink_found"].append(["desk", rec])
    L("DESK_CAND %s cls=%s loc=%s ext=%s zmin=%s mesh=%s mat=%s" % (
        n, cls(a), loc_xyz(a), e, zmin, ms, mts))

L("==== YARD lime / goal (wide) ====")
for a in actors:
    loc = loc_xyz(a) or [0, 0, 0]
    if not (-5000 <= loc[0] <= 6000 and -6000 <= loc[1] <= 2000 and -50 <= loc[2] <= 500):
        continue
    n = lab(a)
    ms, mts = meshes_mats(a)
    blob = " ".join([n, cls(a)] + ms + mts)
    o, e, zmin, zmax = bounds3(a)
    interesting = bool(re.search(
        r"Goal|Vorota|Football|Soccer|Pitch|GateFrame|S16.*Goal|Lime|Emissive|Unlit",
        blob, re.I))
    # mid-yard thin-tall rectangle (goal-like)
    mid = (0 <= loc[0] <= 1500 and -3600 <= loc[1] <= -1800)
    goallike = False
    if mid and e:
        # a frame: thin in one axis, tens-to-hundreds in others, height 80-250
        if min(e) <= 12 and max(e) >= 50 and (zmax or 0) >= 80 and (zmax or 0) <= 280:
            goallike = True
    if interesting or goallike:
        rec = {"lb": n, "cls": cls(a), "loc": loc, "ext": e, "zmin": zmin, "zmax": zmax, "mesh": ms, "mat": mts, "why": "name" if interesting else "shape"}
        res["yard"].append(rec)
        L("YARD %s why=%s loc=%s ext=%s z=%s..%s mesh=%s mat=%s" % (
            n, rec["why"], loc, e, zmin, zmax, ms, mts))
        # inspect emissive
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                try:
                    ul = c.get_editor_property("unlit")
                except Exception:
                    ul = None
                try:
                    em = None
                    for i in range(int(c.get_num_materials() or 0)):
                        m = c.get_material(i)
                        if not m: continue
                        # blend / shading
                        try:
                            sh = m.get_editor_property("shading_model")
                        except Exception:
                            sh = None
                        L("  mat %s shading=%s unlit_comp=%s" % (m.get_name(), sh, ul))
                except Exception as ex:
                    L("  mat inspect %s" % ex)
        except Exception:
            pass

# ---------- hides: brown panels / posters / books ----------
HIDE_BROWN = [
    "S16H_Room_Book_00", "S16H_Room_Book_01", "S16H_Room_Book_02", "S16H_Room_Book_03",
    "S16H_Room_Book_04", "S16H_Room_Book_05", "S16H_Room_Book_06",
    "S16H_Poster_00", "S16H_Poster_01", "S16H_Poster_02", "S16H_Poster_03", "S16H_Poster_04",
    "S16K_Poster_00", "S16K_Poster_01", "S16K_Poster_02", "S16K_Poster_03", "S16K_Poster_04",
]
for n in HIDE_BROWN:
    a = by.get(n)
    if a:
        hide_actor(a, "04b_brown_panel_fragment")
    else:
        L("missing %s" % n)

# pink: hide only clearly leftover primitives / untextured cubes in the two regions
# never hide heater, skirting, trim, doors, nightstand, or real desk props with proper names
KEEP_PINK = re.compile(
    r"Heater|Radiator|Skirting|Trim|Door|Nightstand|Bed|Wall|Desk_Top|Desk_Pedestal|"
    r"Chair|Book|Keyboard|Mouse|Speaker|Lamp|Mug|Ashtray|Phone|Paper|HDD|CRT|LCD|"
    r"Tower|Power|Curtain|Socket|Switch|Jug|Pencil|Cig|Money|Monitor|PC", re.I)

def maybe_hide_pink(a, why):
    n = lab(a)
    if KEEP_PINK.search(n):
        L("pink keep %s" % n)
        return
    ms, mts = meshes_mats(a)
    blob = " ".join(ms + mts + [n])
    leftover = bool(re.search(
        r"Eraser|Rubber|Pink|WorldGrid|DefaultMaterial|BasicShape|M_M_Cube|Engine_Cube",
        blob, re.I))
    # unnamed / S16H leftover cube
    if re.match(r"S16H_(Desk|Room)_(Disc|Mess|Cable|Mouse|Keyboard|Speaker|Power|Screen|Fairy)", n):
        leftover = True
    if leftover:
        hide_actor(a, why)
    else:
        L("pink skip (not leftover) %s mesh=%s mat=%s" % (n, ms, mts))

# apply after listing (lists already logged)
for kind, rec in list(res["pink_found"]):
    a = by.get(rec["lb"])
    if a:
        maybe_hide_pink(a, "pink_%s" % kind)

# ---------- lighting: modest yard readability, podyezd unchanged ----------
# SkyLight 0.20 -> 0.30
sky = by.get("LGT_SkyLight")
if sky:
    for c in sky.get_components_by_class(U.SkyLightComponent):
        old = prop(c, ["intensity", "Intensity"])
        try:
            dirty(sky)
            c.set_editor_property("intensity", 0.30)
            dirty(sky)
            nw = prop(c, ["intensity", "Intensity"])
            rec = {"lb": "LGT_SkyLight", "old": old, "new": nw}
            res["lights"].append(rec)
            L("sky %s" % rec)
        except Exception as ex:
            L("sky fail %s" % ex)

# StreetLight_00-05_LGT only (yard sodium). Do NOT touch EntranceLamp / Block_* / LampPost / shop / sun.
for i in range(6):
    n = "StreetLight_%02d_LGT" % i
    a = by.get(n)
    if not a:
        L("missing %s" % n)
        continue
    for c in a.get_components_by_class(U.LightComponent):
        old_i = prop(c, ["intensity", "Intensity"])
        old_a = prop(c, ["attenuation_radius", "AttenuationRadius"])
        try:
            dirty(a)
            c.set_editor_property("intensity", 480.0)
            c.set_editor_property("attenuation_radius", 1400.0)
            dirty(a)
            rec = {"lb": n, "old_i": old_i, "old_a": old_a,
                   "new_i": prop(c, ["intensity", "Intensity"]),
                   "new_a": prop(c, ["attenuation_radius", "AttenuationRadius"])}
            res["lights"].append(rec)
            L("sodium %s" % rec)
        except Exception as ex:
            L("sodium fail %s %s" % (n, ex))

# PPV_Global modest exposure bump
pp = by.get("PPV_Global")
if pp:
    settings = prop(pp, ["settings", "Settings"])
    if settings is None:
        try:
            for c in pp.get_components_by_class(U.PostProcessComponent):
                settings = prop(c, ["settings", "Settings"])
                if settings:
                    break
        except Exception:
            pass
    rec = {"lb": "PPV_Global"}
    if settings is not None:
        old_bias = prop(settings, ["auto_exposure_bias", "AutoExposureBias"])
        old_min = prop(settings, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])
        rec["old"] = {"bias": old_bias, "min": old_min}
        try:
            dirty(pp)
            settings.set_editor_property("auto_exposure_bias", float(old_bias or 0.0) + 0.35)
            settings.set_editor_property("b_override_auto_exposure_bias", True)
        except Exception as ex:
            L("pp bias fail %s" % ex)
        try:
            if old_min is not None:
                settings.set_editor_property("auto_exposure_min_brightness", float(old_min) + 0.20)
                settings.set_editor_property("b_override_auto_exposure_min_brightness", True)
        except Exception as ex:
            L("pp min fail %s" % ex)
        try:
            pp.set_editor_property("settings", settings)
        except Exception:
            pass
        dirty(pp)
        rec["new"] = {"bias": prop(settings, ["auto_exposure_bias", "AutoExposureBias"]),
                      "min": prop(settings, ["auto_exposure_min_brightness", "AutoExposureMinBrightness"])}
    res["pp"].append(rec)
    L("pp %s" % rec)
else:
    L("PPV_Global missing")

# ---------- Door_Entrance: leaf currently extends WEST of hinge 470.5 (span ~371-470),
# route faces/walks x=520. Flip yaw 90 -> -90 so leaf extends EAST, covering ~470.5-569.5. ----------
def dump_door(a, tag):
    o, e, zmin, zmax = bounds3(a)
    rec = {"tag": tag, "lb": lab(a), "loc": loc_xyz(a), "rot": rot_pyr(a),
           "origin": o, "ext": e, "zmin": zmin, "zmax": zmax}
    try:
        rec["leaf_size"] = xyz(prop(a, ["leaf_size", "LeafSize"]))
        rec["open_angle"] = prop(a, ["open_angle", "OpenAngle"])
    except Exception:
        pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            cn = c.get_name()
            if re.search(r"Leaf|Hit|Cube", cn, re.I) or True:
                wl = xyz(c.get_world_location())
                try:
                    o2, e2 = c.get_editor_property("static_mesh") , None
                except Exception:
                    o2 = None
                rec.setdefault("comps", []).append({
                    "cn": cn, "world": wl,
                    "col": str(c.get_collision_enabled()) if hasattr(c, "get_collision_enabled") else None
                })
                if re.search(r"Leaf", cn, re.I):
                    rec["leaf_world"] = wl
    except Exception as ex:
        rec["comp_err"] = str(ex)
    L("DOOR %s %s" % (tag, rec))
    res["door"].append(rec)
    return rec

ent = by.get("Door_Entrance")
skin = by.get("Door_Entrance_Skin_CCBY")
if ent:
    dump_door(ent, "before")
    # keep current loc (hinge at west jamb 470.5, ground)
    loc = loc_xyz(ent) or [470.5, -4508.0, 0.0]
    place(ent, [loc[0], loc[1], loc[2] if loc[2] is not None else 0.0],
          pitch=0, yaw=-90, roll=0, why="entrance_leaf_east_cover_520")
    sit_zmin(ent, 0.0, "entrance_on_ground")
    dirty(ent)
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        if re.search(r"Leaf|Hit", c.get_name(), re.I):
            try:
                c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                L("Leaf col=%s world=%s" % (c.get_collision_enabled(), xyz(c.get_world_location())))
            except Exception as ex:
                L("Leaf %s" % ex)
    dirty(ent)
    after = dump_door(ent, "after")
    # if leaf still does not cover x=520, widen LeafSize.Y a bit or nudge
    o, e, zmin, zmax = bounds3(ent)
    xmin = (o[0]-e[0]) if o and e else None
    xmax = (o[0]+e[0]) if o and e else None
    L("leaf span x=%.1f..%.1f covers520=%s" % (xmin or -1, xmax or -1, (xmin is not None and xmin <= 510 and xmax >= 530)))
    if xmax is not None and xmax < 530:
        # widen leaf width (local Y)
        try:
            ls = prop(ent, ["leaf_size", "LeafSize"])
            if ls:
                dirty(ent)
                new_y = float(ls.y) + 2.0 * (530.0 - xmax)  # add margin in cm
                ent.set_editor_property("leaf_size", U.Vector(float(ls.x), new_y, float(ls.z)))
                # re-run construction layout if possible
                try:
                    ent.on_construction(ent.get_actor_transform())
                except Exception:
                    pass
                dirty(ent)
                L("widened LeafSize Y -> %s span now %s" % (xyz(prop(ent, ["leaf_size", "LeafSize"])), bounds3(ent)))
        except Exception as ex:
            L("widen fail %s" % ex)
        dump_door(ent, "after_widen")

if skin:
    dump_door(skin, "skin_before")
    sloc = loc_xyz(skin) or [470.5, -4508.0, 0.0]
    place(skin, [sloc[0], -4508.0, sloc[2] if sloc[2] is not None else 0.0],
          pitch=0, yaw=-90, roll=0, why="skin_match_leaf_east")
    sit_zmin(skin, 0.0, "skin_on_ground")
    dirty(skin)
    try:
        for c in skin.get_components_by_class(U.PrimitiveComponent):
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    except Exception:
        pass
    dirty(skin)
    dump_door(skin, "skin_after")

# steel intercom skins must stay hidden+nocol (no change unless they reappeared)
for n in ("S16G_Door_podyezd_steel_intercom_0", "S16G_Door_podyezd_steel_intercom_1"):
    a = by.get(n)
    if not a:
        continue
    L("steel skin still present %s loc=%s" % (n, loc_xyz(a)))

# ---------- save ----------
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try: asset.modify()
            except Exception as ex:
                L("asset.modify %s %s" % (p, ex))
    except Exception as ex:
        L("load %s %s" % (p, ex))
try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
except Exception as ex:
    L("save_dirty %s" % ex)
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        ok = eal.save_asset(p)
        res["saved"].append([p, bool(ok)])
        L("save_asset %s ok=%s" % (p, ok))
    except Exception as ex:
        L("save fail %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save_current %s" % ex)

L("DONE hidden=%d moved=%d lights=%d" % (len(res["hidden"]), len(res["moved"]), len(res["lights"])))
path = os.path.join(OUT, "s16k7_fix.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
