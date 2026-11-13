# -*- coding: utf-8 -*-
"""s16k5_fixb: leftover named hides (replaced book cubes, old LCD plane, INT unhide),
wider desk search for the right-front pink cube, mid-yard lime wireframe by name."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "unhidden": [], "desk_extra": [], "yard_cand": [],
       "shapes_all": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K5B " + s)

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
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm = getattr(c, "static_mesh", None)
            if sm:
                ms.append(sm.get_name())
            try:
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    mts.append(m.get_name() if m else "NONE")
            except Exception:
                pass
    except Exception:
        pass
    return ms, mts

def actor_hig(a):
    # component-level hidden_in_game if present, else actor
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                return bool(c.get_editor_property("hidden_in_game"))
            except Exception:
                pass
    except Exception:
        pass
    try:
        return bool(a.is_hidden_ed())
    except Exception:
        return None

def hide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(True)
        try:
            a.set_actor_enable_collision(False)
        except Exception:
            pass
        try:
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_editor_property("hidden_in_game", True)
                    c.set_hidden_in_game(True, False)
                except Exception:
                    pass
        except Exception:
            pass
        res["hidden"].append([why, lab(a), a.get_name(), cls(a), loc_xyz(a), meshes_mats(a)])
        L("hide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("hide fail %s %s" % (lab(a), ex))

def unhide_actor(a, why):
    try:
        a.set_actor_hidden_in_game(False)
        try:
            a.set_actor_enable_collision(True)
        except Exception:
            pass
        res["unhidden"].append([why, lab(a), a.get_name(), loc_xyz(a)])
        L("unhide %s (%s)" % (lab(a), why))
    except Exception as ex:
        L("unhide fail %s %s" % (lab(a), ex))

SE = U.get_editor_subsystem(U.EditorActorSubsystem)
actors = list(SE.get_all_level_actors())

# --- leftover named desk hides ---
NAMED_HIDE = re.compile(
    r"^(Books_Left_\d+|Books_Stack_\d+|CRT_Monitor_OLDPLANE|S16H_Desk_ScreenPanel|S16H_Desk_Keyboard)$"
)
# INT_ were hidden last pass but sit on the LEFT and are likely pickups, not the right-front pink cube
NAMED_UNHIDE = ("INT_Cigarettes", "INT_Money")

for a in actors:
    if not alive(a):
        continue
    n = lab(a)
    if NAMED_HIDE.match(n):
        hide_actor(a, "leftover_desk_placeholder")
    elif n in NAMED_UNHIDE:
        unhide_actor(a, "gameplay_int_not_right_pink")

# --- wider desk search for the right-front pink cube (viewed in s16k4_03 near books at 758,-4575) ---
for a in actors:
    if not alive(a):
        continue
    loc = loc_xyz(a)
    if not loc:
        continue
    x, y, z = loc
    if not (540 <= x <= 860 and -4680 <= y <= -4470 and 740 <= z <= 840):
        continue
    ms, mts = meshes_mats(a)
    try:
        o, e = a.get_actor_bounds(False)
        ext = xyz(e)
        origin = xyz(o)
    except Exception:
        ext, origin = None, None
    hig = actor_hig(a)
    rec = {"lb": lab(a), "name": a.get_name(), "cls": cls(a), "loc": loc,
           "origin": origin, "extent": ext, "mesh": ms, "mat": mts, "hig": hig}
    res["desk_extra"].append(rec)
    # candidate: small cube / plane on the desk surface, front-right, not furniture / already handled
    if hig:
        continue
    if not ext:
        continue
    # front-right desk surface, small-ish
    if x >= 720 and y <= -4555 and z <= 800:
        is_cube = any(re.search(r"^(Cube|Plane|Cylinder|Sphere)$", m or "") for m in ms)
        looks_default = any(re.search(r"WorldGrid|BasicShape|DefaultMaterial|NONE|Pink|Eraser|Col_Book|Col_Cig|Col_Bank", m or "", re.I) for m in mts)
        if is_cube and looks_default and not re.search(r"Desk_|WinFrame|WinWall|WindowSill|Radiator|Curtain|Pedestal|LegL|S9_|S10_|S7_|K_Win", lab(a)):
            if lab(a) not in NAMED_UNHIDE and not NAMED_HIDE.match(lab(a)):
                L("PINK_CAND %s loc=%s ext=%s mesh=%s mat=%s hig=%s" % (lab(a), loc, ext, ms, mts, hig))

# log SM_books_stack material slots (pink may be a missing slot, not a separate actor)
for a in actors:
    if not alive(a):
        continue
    if lab(a) in ("S16K_Mesh_DeskBooks_L", "S16K_Mesh_DeskBooks_R"):
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                nslots = c.get_num_materials()
                slots = []
                for i in range(nslots):
                    m = c.get_material(i)
                    slots.append(m.get_name() if m else "NONE")
                L("BOOK_MAT %s slots=%s" % (lab(a), slots))
        except Exception as ex:
            L("BOOK_MAT fail %s %s" % (lab(a), ex))

# --- mid-yard lime wireframe (s16k4_20 from 400,-3400 yaw 90 / +Y) ---
# log ALL shape comps in courtyard-ish, and actor candidates
for a in actors:
    if not alive(a):
        continue
    loc = loc_xyz(a) or [0, 0, 0]
    x, y, z = loc
    in_yard = (-2500 <= x <= 2500 and -4500 <= y <= -500 and -50 <= z <= 600)
    if not in_yard:
        continue
    # all shape components
    try:
        shapes = list(a.get_components_by_class(U.ShapeComponent))
    except Exception:
        shapes = []
    for c in shapes:
        try:
            hig = bool(c.get_editor_property("hidden_in_game"))
        except Exception:
            hig = None
        try:
            cloc = xyz(c.get_world_location())
        except Exception:
            cloc = loc
        rec = {"actor": lab(a), "aname": a.get_name(), "acls": cls(a),
               "comp": c.get_name(), "ccls": c.get_class().get_name(),
               "loc": cloc, "hig": hig}
        res["shapes_all"].append(rec)
        if hig is False:
            L("SHAPE_VIS %s.%s (%s) loc=%s" % (lab(a), c.get_name(), rec["ccls"], cloc))
            try:
                c.set_editor_property("hidden_in_game", True)
                c.set_hidden_in_game(True, False)
                res["hidden"].append(["debug_shape", lab(a), c.get_name(), rec["ccls"], cloc])
                L("hide shape %s.%s" % (lab(a), c.get_name()))
            except Exception as ex:
                L("shape hide fail %s %s" % (lab(a), ex))
            # re-show visual mesh children on peds/cars
            try:
                for vc in a.get_components_by_class(U.StaticMeshComponent) + a.get_components_by_class(U.SkeletalMeshComponent):
                    try:
                        vc.set_editor_property("hidden_in_game", False)
                        vc.set_hidden_in_game(False, False)
                    except Exception:
                        pass
            except Exception:
                pass

    n = lab(a)
    cn = cls(a)
    ms, mts = meshes_mats(a)
    name_hit = bool(re.search(
        r"ParkSlot|Expo_|Trigger|Debug|Wire|Goal|Vorota|GateFrame|Pitch|NavMesh|BlockingVolume|CameraActor|TargetPoint",
        n + " " + cn, re.I))
    mat_hit = any(re.search(r"WorldGrid|BasicShape|Debug|Wire|Unlit|Emissive", m or "", re.I) for m in mts)
    mesh_prim = any(re.search(r"^(Cube|Plane|Cylinder|Sphere|1M_Cube|Shape_)", m or "") for m in ms)
    # tight mid-view band of shot 20 (umbrella + lime rect are mid-frame)
    in_shot20 = (-400 <= x <= 1200 and -3600 <= y <= -2000 and -20 <= z <= 400)
    if in_shot20 and (name_hit or (mat_hit and mesh_prim) or cn in (
            "TriggerBox", "TriggerSphere", "TriggerCapsule", "Box", "CullDistanceVolume",
            "BlockingVolume", "CameraBlockingVolume", "NavModifierVolume", "TargetPoint")):
        try:
            o, e = a.get_actor_bounds(False)
            ext = xyz(e)
        except Exception:
            ext = None
        rec = {"lb": n, "name": a.get_name(), "cls": cn, "loc": loc, "extent": ext,
               "mesh": ms, "mat": mts, "hig": actor_hig(a), "name_hit": name_hit, "mat_hit": mat_hit}
        res["yard_cand"].append(rec)
        L("YARD_CAND %s cls=%s loc=%s ext=%s mesh=%s mat=%s hig=%s" % (n, cn, loc, ext, ms, mts, rec["hig"]))

# hide obvious leftover debug in the mid-yard band (named, not real playground meshes)
for rec in list(res["yard_cand"]):
    n = rec["lb"]
    if rec.get("hig"):
        continue
    if re.search(r"^(S16G_ParkSlot_|S16F_ParkSlot_|EXPO_|S16_Debug|S16K_Debug)", n) or rec["cls"] in (
            "TriggerBox", "TriggerSphere", "TriggerCapsule", "TargetPoint"):
        # find actor
        for a in actors:
            if alive(a) and lab(a) == n:
                hide_actor(a, "yard_debug_named")
                break

# save
try:
    les = U.get_editor_subsystem(U.LevelEditorSubsystem)
    for m in ("L_Flat", "L_Courtyard", "L_Dvor2007_P"):
        try:
            ok = les.save_current_level() if False else None
        except Exception:
            pass
    # save all dirty
    try:
        U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        res["saved"].append("save_dirty_packages")
        L("saved dirty packages")
    except Exception as ex:
        L("save_dirty fail %s" % ex)
    try:
        eal = U.EditorAssetLibrary
        for p in (
            "/Game/Dvor2007/Maps/L_Flat",
            "/Game/Dvor2007/Maps/L_Courtyard",
            "/Game/Dvor2007/Maps/L_Dvor2007_P",
        ):
            try:
                eal.save_asset(p)
                res["saved"].append(p)
                L("save_asset %s" % p)
            except Exception as ex:
                L("save_asset fail %s %s" % (p, ex))
    except Exception as ex:
        L("eal fail %s" % ex)
    try:
        les.save_current_level()
        L("save_current_level")
    except Exception as ex:
        L("save_current fail %s" % ex)
except Exception as ex:
    L("save block fail %s" % ex)

L("DONE hidden=%d unhidden=%d desk_extra=%d yard_cand=%d shapes_all=%d vis_shapes=%d" % (
    len(res["hidden"]), len(res["unhidden"]), len(res["desk_extra"]),
    len(res["yard_cand"]), len(res["shapes_all"]),
    sum(1 for s in res["shapes_all"] if s.get("hig") is False)))

path = os.path.join(OUT, "s16k5_fixb.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0)
L("wrote %s" % path)
