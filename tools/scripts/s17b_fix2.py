# -*- coding: utf-8 -*-
"""s17b_fix2: fridge door fit, desk intersections, courtyard parking/matiz/lime (unsaved after watchdog)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "unhidden": [], "moved": [], "desk": [], "fridge": [], "cars": [], "lime": [], "lane": [], "matiz": [], "intersect": [], "notes": [], "saved": []}
EAL = U.EditorAssetLibrary
MEL = U.MaterialEditingLibrary
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
AT = U.AssetToolsHelpers.get_asset_tools()
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"
FLOOR_Z = 658.0
DESK_TOP = 754.0

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17B2 " + s)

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
    except Exception: pass

def setloc(a, x, y, z):
    dirty(a); a.set_actor_location(U.Vector(float(x), float(y), float(z)), False, True); dirty(a)

def setrot(a, pitch=0.0, yaw=0.0, roll=0.0):
    dirty(a); a.set_actor_rotation(U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll)), True); dirty(a)

def bnds(a):
    return S.bounds(a)

def zmin(a):
    return bnds(a)[4]

def dump(a):
    loc = a.get_actor_location(); rot = a.get_actor_rotation(); b = bnds(a)
    hid = False
    try: hid = a.is_actor_hidden_in_game()
    except Exception: pass
    return {"name": lab(a), "loc": [round(loc.x,2), round(loc.y,2), round(loc.z,2)],
            "rot": [round(rot.pitch,2), round(rot.yaw,2), round(rot.roll,2)],
            "aabb": [round(v,2) for v in b], "hidden": hid}

def hide_named(a, reason):
    try:
        dirty(a); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_hidden_in_game(True, False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        dirty(a); res["hidden"].append([lab(a), reason]); L("hide %s (%s)" % (lab(a), reason))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def unhide_named(a, reason, col=False):
    try:
        dirty(a); a.set_actor_hidden_in_game(False); a.set_actor_enable_collision(bool(col))
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                c.set_hidden_in_game(False, False); c.set_visibility(True, False)
                if col:
                    c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                else:
                    c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        try: a.set_is_temporarily_hidden_in_editor(False)
        except Exception: pass
        dirty(a); res["unhidden"].append([lab(a), reason]); L("unhide %s (%s)" % (lab(a), reason))
    except Exception as ex:
        L("unhide fail %s %s" % (lab(a), ex))

def sit_zmin(a, target_z):
    loc = a.get_actor_location()
    dz = float(target_z) - zmin(a)
    if abs(dz) < 0.25: return 0.0
    setloc(a, loc.x, loc.y, loc.z + dz)
    res["moved"].append([lab(a), round(loc.z,2), round(a.get_actor_location().z,2), "sit->%.1f" % target_z])
    L("sit %s dz=%.2f -> zmin=%.1f" % (lab(a), dz, zmin(a))); return dz

def actors():
    return [a for a in (EAS.get_all_level_actors() or []) if alive(a)]

def first(name):
    for a in actors():
        if lab(a) == name: return a
    return None

def all_named(pred):
    return [a for a in actors() if pred(lab(a))]

def nocol(a):
    try:
        a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try: c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            except Exception: pass
        dirty(a)
    except Exception: pass

def mid_save(tag):
    try:
        U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
        S.save()
        res["saved"].append(tag); L("saved %s" % tag)
    except Exception as ex:
        L("save fail %s %s" % (tag, ex))

def aabb_overlap(b1, b2, eps=1.0):
    return (b1[0] < b2[1] - eps and b1[1] > b2[0] + eps and
            b1[2] < b2[3] - eps and b1[3] > b2[2] + eps and
            b1[4] < b2[5] - eps and b1[5] > b2[4] + eps)

def find_hinge(door):
    for c in door.get_components_by_class(U.SceneComponent):
        n = c.get_name()
        if re.search(r"Hinge", n, re.I) and "Handle" not in n:
            return c
    return door.get_root_component()

def make_color_mat(name, color, metal=0.0, rough=0.55):
    path = MAT_DEST + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    try:
        EAL.make_directory(MAT_DEST)
    except Exception: pass
    try:
        mat = AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    except Exception as ex:
        L("colormat create %s %s" % (name, ex)); return None
    try:
        vc = MEL.create_material_expression(mat, U.MaterialExpressionConstant3Vector, -350, 0)
        try: vc.set_editor_property("constant", U.LinearColor(color[0], color[1], color[2], 1))
        except Exception:
            try: vc.constant = U.LinearColor(color[0], color[1], color[2], 1)
            except Exception: pass
        MEL.connect_material_property(vc, "", U.MaterialProperty.MP_BASE_COLOR)
        rm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 200)
        try: rm.set_editor_property("r", rough)
        except Exception: pass
        MEL.connect_material_property(rm, "", U.MaterialProperty.MP_ROUGHNESS)
        mm = MEL.create_material_expression(mat, U.MaterialExpressionConstant, -350, 300)
        try: mm.set_editor_property("r", metal)
        except Exception: pass
        MEL.connect_material_property(mm, "", U.MaterialProperty.MP_METALLIC)
        MEL.recompile_material(mat); EAL.save_asset(path)
        L("color mat %s" % name)
    except Exception as ex:
        L("color mat wire %s %s" % (name, ex))
    return mat

L("=== START s17b_fix2 ===")

# ----- desk intersections -----
try:
    L("--- desk ---")
    bks = first("S16K_Mesh_Books")
    if bks:
        hide_named(bks, "duplicate of left DeskBooks_R stack")
    # nudges: books L further into back-right; jewels front-right; floppies window-back;
    # papers away from HDDs; CDs away from cigarettes; ashtray left of LCD; sneakers already ok
    places = {
        "S16K_Mesh_DeskBooks_L": (782.0, -4536.0),
        "S16K_Mesh_Jewels": (782.0, -4580.0),
        "S16K_Mesh_Floppies": (765.0, -4528.0),
        "S16K_Mesh_Papers": (670.0, -4560.0),
        "S16K_Mesh_CDs": (615.0, -4550.0),
        "S16K_Mesh_Ashtray": (685.0, -4548.0),
        "INT_Money": (575.0, -4568.0),
        "INT_Cigarettes": (625.0, -4575.0),
    }
    for n, (x, y) in places.items():
        a = first(n)
        if not a: continue
        loc = a.get_actor_location()
        setloc(a, x, y, loc.z)
        sit_zmin(a, DESK_TOP + 0.5)
        L("desk nudge %s" % dump(a))
        res["desk"].append(dump(a))
    names = ["S16K_Mesh_Keyboard","S16K_Mesh_MousePad","S16K_Mesh_Mouse","S16K_Mesh_Mug",
             "S16K_Mesh_DeskBooks_L","S16K_Mesh_DeskBooks_R","S16K_Mesh_Papers","S16K_Mesh_CDs",
             "S16K_Mesh_Jewels","S16K_Mesh_Floppies","S16K_Mesh_Phone","S16K_Mesh_Ashtray",
             "S16K_Mesh_LCD","S16K_Mesh_HDDClosed","S16K_Mesh_HDDOpen","INT_Cigarettes","INT_Money","PencilCup"]
    allow = {frozenset(("S16K_Mesh_Mouse","S16K_Mesh_MousePad"))}
    items = []
    for n in names:
        a = first(n)
        if not a: continue
        try:
            if a.is_actor_hidden_in_game(): continue
        except Exception: pass
        items.append((n, a))
    hits = []
    for i in range(len(items)):
        for j in range(i+1, len(items)):
            n1,a1 = items[i]; n2,a2 = items[j]
            if frozenset((n1,n2)) in allow: continue
            if aabb_overlap(bnds(a1), bnds(a2), 1.0):
                hits.append([n1,n2]); L("INTERSECT %s vs %s" % (n1,n2))
    res["intersect"] = hits
    L("desk intersects=%d" % len(hits))
    mid_save("desk2")
except Exception as ex:
    L("SECTION desk FAIL %s" % ex)

# ----- fridge door re-fit -----
try:
    L("--- fridge door ---")
    door_actor = first("S10_Fridge_Door")
    skin = first("S17B_Fridge_DoorSkin")
    body = first("S17B_Fridge_Body")
    if not (door_actor and skin and body):
        L("missing door/skin/body d=%s s=%s b=%s" % (bool(door_actor), bool(skin), bool(body)))
    else:
        L("body %s" % dump(body))
        L("skin before %s" % dump(skin))
        L("door actor %s" % dump(door_actor))
        try:
            door_actor.set_editor_property("OpenAngle", -100.0)
            door_actor.set_editor_property("bStartOpen", False)
        except Exception as ex:
            L("openangle %s" % ex)
        dirty(door_actor)
        # detach if attached so we can freely rotate
        try:
            skin.detach_from_actor(U.DetachmentRule.KEEP_WORLD, U.DetachmentRule.KEEP_WORLD, U.DetachmentRule.KEEP_WORLD)
        except Exception:
            try: skin.detach_from_actor()
            except Exception as ex: L("detach %s" % ex)
        hinge = find_hinge(door_actor)
        hloc = hinge.get_world_location() if hinge else door_actor.get_actor_location()
        L("hinge %s" % hloc)
        bb = bnds(body)
        # target closed door: just in front of body, covering body Y, hinge at left (ymin ~= body ymin)
        tx = (bb[1] - 1.0, bb[1] + 8.0)
        ty = (bb[2] - 1.0, bb[3] + 1.0)
        tz = (bb[4] + 6.0, bb[5] + 1.0)
        def score(b):
            err = 0.0
            err += abs(((b[0]+b[1])/2) - ((tx[0]+tx[1])/2)) * 1.5
            err += abs(((b[2]+b[3])/2) - ((ty[0]+ty[1])/2)) * 1.5
            err += abs(b[4] - tz[0]) * 0.4
            err += abs((b[3]-b[2]) - (ty[1]-ty[0])) * 1.2
            err += abs((b[1]-b[0]) - (tx[1]-tx[0])) * 1.2
            err += max(0.0, bb[1] + 20.0 - b[0]) * 0.0
            err += max(0.0, b[0] - (bb[1] + 20.0)) * 3.0  # too far in front
            err += max(0.0, (bb[0]+20.0) - b[1]) * 3.0     # too far back / inside
            return err
        best = None
        orients = []
        for yaw in (0.0, 90.0, 180.0, -90.0):
            for pitch in (0.0, 90.0, -90.0, 180.0):
                for roll in (0.0, 90.0, -90.0, 180.0):
                    orients.append((pitch, yaw, roll))
        for pitch, yaw, roll in orients:
            setrot(skin, pitch=pitch, yaw=yaw, roll=roll)
            setloc(skin, hloc.x, hloc.y, hloc.z)
            b0 = bnds(skin)
            # two snaps: put ymin or ymax on the hinge Y, and xmin or xmax on body front
            candidates = [
                (bb[1] - b0[0], (hloc.y) - b0[2], "xmin-front ymin-hinge"),
                (bb[1] - b0[0], (hloc.y) - b0[3], "xmin-front ymax-hinge"),
                (bb[1] - b0[1], (hloc.y) - b0[2], "xmax-front ymin-hinge"),
                (bb[1] - b0[1], (hloc.y) - b0[3], "xmax-front ymax-hinge"),
            ]
            loc = skin.get_actor_location()
            for dx, dy, tag in candidates:
                setloc(skin, loc.x + dx, loc.y + dy, loc.z)
                sc = score(bnds(skin))
                if best is None or sc < best[0]:
                    best = (sc, pitch, yaw, roll, dx, dy, tag, [round(v,1) for v in bnds(skin)])
                # reset to pre-snap for next candidate
                setloc(skin, loc.x, loc.y, loc.z)
        L("best door %s" % (best,))
        sc, pitch, yaw, roll, dx, dy, tag, aabb = best
        setrot(skin, pitch=pitch, yaw=yaw, roll=roll)
        setloc(skin, hloc.x, hloc.y, hloc.z)
        loc = skin.get_actor_location()
        setloc(skin, loc.x + dx, loc.y + dy, loc.z)
        # attach KEEP_WORLD
        try:
            dirty(skin)
            skin.attach_to_component(hinge, "", U.AttachmentRule.KEEP_WORLD, U.AttachmentRule.KEEP_WORLD, U.AttachmentRule.KEEP_WORLD, False)
            dirty(skin); dirty(door_actor)
            L("reattached skin")
        except Exception as ex:
            L("attach fail %s" % ex)
        nocol(skin)
        L("skin final %s tag=%s score=%.1f" % (dump(skin), tag, sc))
        res["fridge"].append({"skin": dump(skin), "tag": tag, "score": sc, "orient": [pitch,yaw,roll]})
        mid_save("fridge2")
except Exception as ex:
    L("SECTION fridge FAIL %s" % ex)

# ----- parking (courtyard was not saved) -----
try:
    L("--- parking ---")
    g3102 = first("S15_Car_Gaz3102")
    if g3102:
        hide_named(g3102, "S15 leftover on playground, would block x=700 gap")
    order = [
        ("S16G_Car_izh2715_kabluk", -2200.0, 0.0),
        ("S16G_Car_gaz3110_volga", -1750.0, 180.0),
        ("S16G_Car_sedan_w124style", -1300.0, 0.0),
        ("S16G_Car_gaz24_volga", -850.0, 0.0),
        ("S16G_Car_moskvich2141", -400.0, 0.0),
        ("S16G_Car_passat_b3style", 150.0, 180.0),
        ("S16G_Car_vaz2109", 1150.0, 0.0),
        ("S16G_Car_zaz968", 1550.0, 0.0),
        ("S16G_Car_niva2121", 2000.0, 0.0),
        ("S15_Car_Uaz469", 2450.0, 0.0),
        ("S15_Car_VAZ2104", 2900.0, 90.0),  # mesh long axis is Y; yaw 90 aligns it with the curb
    ]
    Y = -3280.0
    for n, x, yaw in order:
        a = first(n)
        if not a:
            L("car missing %s" % n); continue
        unhide_named(a, "park along curb with route gaps", col=True)
        setrot(a, pitch=0.0, yaw=yaw, roll=0.0)
        loc = a.get_actor_location()
        setloc(a, x, Y, loc.z)
        sit_zmin(a, 0.0)
        b = bnds(a)
        L("park %s" % dump(a))
        # if still huge in Y (on playground or in lane), try the other yaw
        if (b[3] > -3180) or (b[2] < -3450):
            L("2104-like bad span, trying yaw swap for %s" % n)
            alt = 0.0 if abs(yaw) > 1 else 90.0
            setrot(a, pitch=0.0, yaw=alt, roll=0.0)
            loc = a.get_actor_location()
            setloc(a, x, Y, loc.z)
            sit_zmin(a, 0.0)
            L("park retry %s" % dump(a))
        res["cars"].append(dump(a))
    # gap checks
    for a in actors():
        n = lab(a)
        if not re.search(r"S16G_Car_|S15_Car_", n): continue
        if "Matiz" in n: continue
        try:
            if a.is_actor_hidden_in_game(): continue
        except Exception: pass
        b = bnds(a)
        for gx in (700.0, 3550.0):
            gy0, gy1 = (-3800.0, -800.0)
            if b[0] < gx + 80 and b[1] > gx - 80 and b[2] < gy1 and b[3] > gy0:
                L("WARN still blocks gap x=%.0f %s" % (gx, dump(a)))
        if b[3] > -3180 and b[1] > -80 and b[0] < 2920 and b[5] > -10:
            L("WARN still on playground %s" % dump(a))
except Exception as ex:
    L("SECTION parking FAIL %s" % ex)

# ----- lime / basket -----
try:
    L("--- lime ---")
    dull = make_color_mat("M_S17B_Backboard", (0.42, 0.40, 0.36), metal=0.05, rough=0.7)
    for path, label in (
        ("/Game/Dvor2007/Materials/Instances/MI_Basket", "MI_Basket"),
        ("/Game/Dvor2007/Materials/Instances/MI_PlaygroundStuff", "MI_PlaygroundStuff"),
    ):
        if not EAL.does_asset_exist(path):
            # search
            L("mi path missing %s, searching" % path)
            continue
        mi = EAL.load_asset(path)
        L("inspect %s class=%s" % (label, mi.get_class().get_name() if mi else None))
        for pname in ("EmissiveColor", "Emissive", "BaseColor", "Color", "Tint", "DiffuseColor"):
            try:
                v = MEL.get_material_instance_vector_parameter_value(mi, pname)
                L("  vec %s=%s" % (pname, v))
            except Exception: pass
            try:
                v = MEL.get_material_instance_scalar_parameter_value(mi, pname)
                L("  scl %s=%s" % (pname, v))
            except Exception: pass
        try:
            MEL.set_material_instance_vector_parameter_value(mi, "EmissiveColor", U.LinearColor(0,0,0,1))
        except Exception: pass
        for sp in ("Emissive", "EmissiveStrength", "EmissiveIntensity", "Glow"):
            try: MEL.set_material_instance_scalar_parameter_value(mi, sp, 0.0)
            except Exception: pass
        try:
            mi.modify(); EAL.save_asset(path); L("zeroed %s" % label)
        except Exception as ex:
            L("save mi %s %s" % (label, ex))
    # If MI_Basket still looks unlit lime, replace slots on the two actors with dull painted board
    for n in ("PG_Basket", "S16_PG_Bars"):
        a = first(n)
        if not a: continue
        L("target %s %s" % (n, dump(a)))
        for c in a.get_components_by_class(U.MeshComponent):
            try:
                nslots = 4
                try: nslots = int(c.get_num_materials() or 4)
                except Exception: pass
                for i in range(max(nslots, 1)):
                    try:
                        m = c.get_material(i)
                        mn = m.get_name() if m else ""
                        L("  slot %d %s" % (i, mn))
                        # if material name suggests unlit / default / or we still need a non-glow board
                        if m and re.search(r"Unlit|Emissive|WorldGrid|BasicShape|Lime", mn, re.I):
                            c.set_material(i, dull); dirty(a)
                            L("  replaced %s[%d]" % (n, i))
                    except Exception as ex:
                        L("  slot fail %s" % ex)
            except Exception as ex:
                L("mesh fail %s %s" % (n, ex))
        res["lime"].append(dump(a))
    # search mid-yard for remaining bright unlit planes
    for a in actors():
        n = lab(a)
        loc = a.get_actor_location()
        if not (0 < loc.x < 3200 and -3200 < loc.y < -1400 and loc.z < 80):
            continue
        if re.search(r"Plane|Rect|Debug|Unlit|Goal|Board|Backboard", n, re.I):
            L("midyard named %s %s" % (n, dump(a)))
except Exception as ex:
    L("SECTION lime FAIL %s" % ex)

# ----- matiz + lane -----
try:
    L("--- matiz lane ---")
    lane_y = -3550.0
    lane_half = 120.0
    for a in actors():
        n = lab(a)
        try:
            if a.is_actor_hidden_in_game(): continue
        except Exception: pass
        loc = a.get_actor_location()
        if loc.x < -8000: continue
        b = bnds(a)
        if b[1] < -2500 or b[0] > 2700: continue
        if b[3] < lane_y - lane_half or b[2] > lane_y + lane_half: continue
        if b[5] < 0 or b[4] > 220: continue
        if re.search(r"Landscape|Ground|Asphalt|Road_Mesh|Floor|Volume|PostProcess|Sky|Fog|Exponential|Brush|NavM|LGT_|EXPO_|Capture|PlayerStart|Audio", n, re.I):
            continue
        if re.search(r"S16_Track", n, re.I):
            nocol(a); L("nocol track %s %s" % (n, dump(a))); continue
        L("LANE %s" % dump(a))
        res["lane"].append(dump(a))
        if re.search(r"Fence|Bench|Trash|Dumpster|Barrel|Cone|Sign|Kiosk|Prop", n, re.I) and not re.search(r"Block_|Building|Tower|Entrance", n, re.I):
            midy = (b[2]+b[3])/2
            loc = a.get_actor_location()
            if midy > lane_y:
                dy = (-3430.0) - b[2]
                if dy < 0: dy = 0
            else:
                dy = (-3680.0) - b[3]
                if dy > 0: dy = 0
            if abs(dy) > 1:
                setloc(a, loc.x, loc.y + dy, loc.z)
                L("lane clear %s dy=%.1f -> %s" % (n, dy, dump(a)))
    for a in actors():
        n = lab(a)
        if not re.search(r"Fence", n, re.I): continue
        loc = a.get_actor_location()
        if -4000 < loc.x < -800 and -4300 < loc.y < -3000:
            L("WEST fence %s" % dump(a))
    matiz = first("S15_Car_Matiz") or first("Matiz")
    if not matiz:
        for a in actors():
            if re.search(r"Matiz|matiz", lab(a)):
                matiz = a; break
    if matiz:
        L("matiz before %s" % dump(matiz))
        try:
            if matiz.is_actor_hidden_in_game():
                unhide_named(matiz, "matiz drive west", col=True)
        except Exception: pass
        loc = matiz.get_actor_location()
        setrot(matiz, pitch=0.0, yaw=180.0, roll=0.0)
        mx = loc.x if 1500 <= loc.x <= 3200 else 2500.0
        setloc(matiz, mx, -3550.0, loc.z)
        sit_zmin(matiz, 0.0)
        try:
            matiz.set_actor_enable_collision(True)
            for c in matiz.get_components_by_class(U.PrimitiveComponent):
                try: c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
                except Exception: pass
        except Exception: pass
        dirty(matiz)
        L("matiz after %s" % dump(matiz))
        res["matiz"].append(dump(matiz))
    else:
        L("MATIZ NOT FOUND")
except Exception as ex:
    L("SECTION matiz FAIL %s" % ex)

# sneakers slightly through wall
try:
    for n in ("S16K_Mesh_Sneaker1","F8_Hall_Sneakers_A"):
        a = first(n)
        if not a: continue
        b = bnds(a)
        if b[0] < 402:
            loc = a.get_actor_location()
            setloc(a, loc.x + (402.0 - b[0]), loc.y, loc.z)
            sit_zmin(a, FLOOR_Z)
            L("sneaker wall snap %s" % dump(a))
except Exception as ex:
    L("sneaker snap %s" % ex)

mid_save("final")
path = os.path.join(OUT, "s17b_fix2.json")
try:
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
except Exception as ex:
    L("json fail %s" % ex)
L("=== END s17b_fix2 hidden=%d moved=%d ===" % (len(res["hidden"]), len(res["moved"])))
