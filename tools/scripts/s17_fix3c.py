# -*- coding: utf-8 -*-
"""s17_fix3c: unhide carousel, UAZ khaki properly, 2104 wheels, park izh, zero rail emissive."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "unhidden": [], "moved": [], "uaz": [], "wheels": [], "cars": [], "stair": []}
EAL = U.EditorAssetLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
MEL = U.MaterialEditingLibrary
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17F3C " + s)

def lab(a):
    try:
        return a.get_actor_label() or "?"
    except Exception:
        return "?"

def alive(a):
    try:
        a.get_actor_location(); return True
    except Exception:
        return False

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

def setloc(a, x, y, z):
    dirty(a)
    a.set_actor_location(U.Vector(float(x), float(y), float(z)), False, True)
    dirty(a)

def setrot(a, pitch=0.0, yaw=0.0, roll=0.0):
    dirty(a)
    a.set_actor_rotation(U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll)), True)
    dirty(a)

def bnds(a):
    return S.bounds(a)

def zmin(a):
    return bnds(a)[4]

def sit_zmin(a, target_z):
    loc = a.get_actor_location()
    dz = float(target_z) - zmin(a)
    if abs(dz) < 0.25:
        return 0.0
    setloc(a, loc.x, loc.y, loc.z + dz)
    L("sit %s dz=%.2f -> zmin=%.1f" % (lab(a), dz, zmin(a)))
    return dz

def actors():
    return [a for a in (EAS.get_all_level_actors() or []) if alive(a)]

def first(name):
    for a in actors():
        if lab(a) == name:
            return a
    return None

def all_named(pred):
    return [a for a in actors() if pred(lab(a))]

def rel_scale(c):
    try:
        return c.get_editor_property("relative_scale3d")
    except Exception:
        try:
            return c.relative_scale3d
        except Exception:
            return U.Vector(1, 1, 1)

def set_rel_scale(c, v):
    try:
        c.set_editor_property("relative_scale3d", v)
        return True
    except Exception:
        try:
            c.relative_scale3d = v
            return True
        except Exception as ex:
            L("set scale fail %s %s" % (c.get_name(), ex))
            return False

def unhide(a, reason, col=True):
    dirty(a)
    a.set_actor_hidden_in_game(False)
    a.set_actor_enable_collision(bool(col))
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_hidden_in_game(False, False)
            c.set_visibility(True, False)
            if col:
                try:
                    if str(c.get_collision_enabled()) == "CollisionEnabled.NO_COLLISION":
                        c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                except Exception:
                    pass
            else:
                c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception:
            pass
    try:
        a.set_is_temporarily_hidden_in_editor(False)
    except Exception:
        pass
    dirty(a)
    res["unhidden"].append([lab(a), reason])
    L("unhide %s (%s)" % (lab(a), reason))

def ensure_dir(p):
    try: EAL.make_directory(p)
    except Exception: pass

def make_color_mat(name, color, metal=0.0, rough=0.7):
    path = MAT_DEST + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    mat = AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    vc = MEL.create_material_expression(mat, U.MaterialExpressionConstant3Vector, -350, 0)
    try:
        vc.set_editor_property("constant", U.LinearColor(color[0], color[1], color[2], 1))
    except Exception:
        vc.constant = U.LinearColor(color[0], color[1], color[2], 1)
    MEL.connect_material_property(vc, "", U.MaterialProperty.MP_BASE_COLOR)
    rm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 200)
    try: rm.set_editor_property("r", rough)
    except Exception: pass
    MEL.connect_material_property(rm, "", U.MaterialProperty.MP_ROUGHNESS)
    mm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 300)
    try: mm.set_editor_property("r", metal)
    except Exception: pass
    MEL.connect_material_property(mm, "", U.MaterialProperty.MP_METALLIC)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    L("color mat %s" % name)
    return mat

L("=== START s17_fix3c ===")

# 1. unhide carousel (false-positive 'Car' in Carousel)
car = first("S16_PG_Carousel")
if car:
    unhide(car, "playground carousel was hidden by Car-regex")
    L("carousel loc=%s hidden_in_game=%s" % (car.get_actor_location(), car.is_hidden_ed() if False else "ok"))

# 2. zero stair emissive (was accidentally set to paint color)
for path, label in (
    ("/Game/Dvor2007/Materials/Instances/MI_Col_StairRailMetal", "Rail"),
    ("/Game/Dvor2007/Materials/Instances/MI_Col_StairHandrailWood", "Wood"),
):
    if not EAL.does_asset_exist(path):
        continue
    mi = EAL.load_asset(path)
    try:
        MEL.set_material_instance_vector_parameter_value(mi, "EmissiveColor", U.LinearColor(0, 0, 0, 1))
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", 0.0)
        except Exception:
            pass
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, "Emissive", 0.0)
        except Exception:
            pass
        mi.modify()
        EAL.save_asset(path)
        L("zeroed emissive on %s" % label)
        res["stair"].append(["zero_emissive", label])
    except Exception as ex:
        L("emissive %s %s" % (label, ex))

# 3. UAZ khaki — assign a khaki material to body slots only
uaz = first("S15_Car_Uaz469")
if uaz:
    mk = make_color_mat("M_UAZ_Khaki", (0.25, 0.27, 0.14), metal=0.15, rough=0.7)
    painted = 0
    for c in uaz.get_components_by_class(U.StaticMeshComponent):
        try:
            nslots = int(c.get_num_materials() or 0)
        except Exception:
            nslots = 24
        for i in range(nslots):
            try:
                m = c.get_material(i)
                mn = m.get_name() if m else ""
            except Exception:
                continue
            if not mn:
                continue
            if re.search(r"Glass|Tire|Rubber|Chrome|Light|Lamp|Window|Wheel|Rim|Head|Mirror|Interior_plastic", mn, re.I):
                continue
            if re.search(r"Paint|Body|Hull|Cabin|Bump|Metal|Wing|Door|Hood|Roof", mn, re.I) or mn.startswith("MI_") is False:
                # only replace obvious paint / unknown body; skip if clearly not paint
                if re.search(r"Number|Plate|Grill|Grille|Interior|Seat|Wood|Leather", mn, re.I):
                    continue
                if re.search(r"Paint|Body|Bump|Hull|Cabin", mn, re.I):
                    try:
                        dirty(uaz)
                        c.set_material(i, mk)
                        painted += 1
                        res["uaz"].append([c.get_name(), i, mn, "-> M_UAZ_Khaki"])
                        L("uaz slot %s:%d %s -> khaki" % (c.get_name(), i, mn))
                    except Exception as ex:
                        L("uaz set %s %s" % (mn, ex))
    L("uaz khaki slots=%d" % painted)

# 4. VAZ2104 wheels
v4 = first("S15_Car_VAZ2104")
if v4:
    comps = list(v4.get_components_by_class(U.StaticMeshComponent))
    # also child actors
    children = []
    try:
        children = list(v4.get_attached_actors()) or []
    except Exception:
        pass
    L("2104 comps=%d children=%d bounds=%s" % (len(comps), len(children), bnds(v4)))
    for c in comps:
        sc = rel_scale(c)
        try:
            mesh = c.static_mesh.get_name() if c.static_mesh else None
        except Exception:
            mesh = None
        L("2104 comp %s mesh=%s scale=%s" % (c.get_name(), mesh, [round(sc.x,3), round(sc.y,3), round(sc.z,3)]))
        is_wheel = bool(re.search(r"Wheel|Tire|Disk|Rim", c.get_name() + " " + str(mesh or ""), re.I))
        mx = max(abs(sc.x), abs(sc.y), abs(sc.z))
        if is_wheel and mx > 1.15:
            set_rel_scale(c, U.Vector(1, 1, 1))
            dirty(v4)
            L("2104 reset wheel scale %s %.2f -> 1" % (c.get_name(), mx))
            res["wheels"].append(["reset", c.get_name(), mx])
        elif is_wheel:
            res["wheels"].append(["wheel_scale_ok", c.get_name(), mx, mesh])
    for ch in children:
        L("2104 child %s bounds=%s scale=%s" % (lab(ch), bnds(ch), ch.get_actor_scale3d()))
        n = lab(ch)
        if re.search(r"Wheel|Tire", n, re.I):
            sc = ch.get_actor_scale3d()
            mx = max(abs(sc.x), abs(sc.y), abs(sc.z))
            if mx > 1.15:
                ch.set_actor_scale3d(U.Vector(1, 1, 1))
                dirty(ch)
                L("2104 child scale reset %s" % n)
    dirty(v4)
    sit_zmin(v4, 0.0)
    b = bnds(v4)
    h = b[5] - b[4]
    L("2104 height after=%.1f bounds=%s" % (h, b))
    # if still cartoonishly tall, shrink only wheel-named comps by ratio to ~140cm body
    if h > 190:
        # find 4 largest-Z or wheel comps and shrink
        ratio = 140.0 / h
        L("2104 still tall, shrink actor *%.2f is too aggressive; inspect wheel world size" % ratio)
        # shrink components whose mesh name looks like a wheel OR whose local z extent is large
        for c in comps:
            try:
                mesh = c.static_mesh.get_name() if c.static_mesh else ""
            except Exception:
                mesh = ""
            if re.search(r"Wheel|Tire|Disk|Rim", mesh + " " + c.get_name(), re.I):
                sc = rel_scale(c)
                set_rel_scale(c, U.Vector(sc.x * 0.55, sc.y * 0.55, sc.z * 0.55))
                L("2104 shrink wheel comp %s *0.55" % c.get_name())
                res["wheels"].append(["shrink055", c.get_name(), mesh])
        dirty(v4)
        sit_zmin(v4, 0.0)
        L("2104 height after shrink=%.1f" % (bnds(v4)[5] - bnds(v4)[4]))

# 5. park missing izh2715 if we can find it
izh = first("S16G_Car_izh2715")
if not izh:
    for a in actors():
        n = lab(a).lower()
        if "izh" in n or "2715" in n:
            L("izh candidate %s at %s hidden=%s" % (lab(a), a.get_actor_location(), a.is_hidden_ed() if hasattr(a, "is_hidden_ed") else "?"))
            if izh is None:
                izh = a
if izh:
    unhide(izh, "park izh along curb", col=True)
    setrot(izh, pitch=0, yaw=0, roll=0)
    setloc(izh, -2000.0, -3280.0, izh.get_actor_location().z)
    sit_zmin(izh, 0.0)
    res["cars"].append([lab(izh), -2000, -3280, zmin(izh)])
    L("parked izh %s at -2000,-3280 zmin=%.1f" % (lab(izh), zmin(izh)))
else:
    L("izh2715 still not found")

# 6. confirm matiz
matiz = first("S15_Car_Matiz") or first("Matiz")
if matiz:
    loc = matiz.get_actor_location()
    L("matiz at [%.1f, %.1f, %.1f] zmin=%.1f hidden=%s" % (loc.x, loc.y, loc.z, zmin(matiz), matiz.is_actor_hidden_in_game() if hasattr(matiz, "is_actor_hidden_in_game") else "?"))
    if abs(loc.y + 3420) > 400 or abs(loc.x - 2500) > 800:
        setloc(matiz, 2500.0, -3420.0, loc.z)
        sit_zmin(matiz, 0.0)
        L("matiz reset to lane")
    else:
        sit_zmin(matiz, 0.0)

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    S.save()
    L("saved")
except Exception as ex:
    L("save %s" % ex)

path = os.path.join(OUT, "s17_fix3c.json")
json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
L("wrote %s" % path)
L("=== END s17_fix3c ===")
