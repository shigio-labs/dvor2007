# -*- coding: utf-8 -*-
"""s16k8_fix: Door_Entrance Pawn-ignore + nocol blockers at 536,-4524;
sit floating parked cars to ground under them."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "door": [], "nocol": [], "pawn_ignore": [], "cars": [], "sat": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8 " + s)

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

def overlaps(o, e, xmin, xmax, ymin, ymax, zmin, zmax):
    if not o or not e: return False
    return (o[0]-e[0] <= xmax and o[0]+e[0] >= xmin and
            o[1]-e[1] <= ymax and o[1]+e[1] >= ymin and
            o[2]-e[2] <= zmax and o[2]+e[2] >= zmin)

def col_name(c):
    try:
        return str(c.get_collision_enabled())
    except Exception:
        return "?"

def pawn_ignore_keep_vis(c, why, owner):
    dirty(owner)
    rec = {"owner": lab(owner), "comp": c.get_name(), "why": why, "old": col_name(c)}
    try:
        # keep traces for E prompt; stop blocking the capsule
        c.set_collision_response_to_channel(U.CollisionChannel.PAWN, U.CollisionResponse.IGNORE)
        c.set_collision_response_to_channel(U.CollisionChannel.VISIBILITY, U.CollisionResponse.BLOCK)
        c.set_collision_response_to_channel(U.CollisionChannel.CAMERA, U.CollisionResponse.IGNORE)
        # Query only is enough for visibility traces; also avoids physics push
        try:
            c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
        except Exception:
            pass
        rec["new"] = col_name(c)
        rec["ok"] = True
        L("pawn_ignore %s.%s (%s) col=%s" % (lab(owner), c.get_name(), why, rec["new"]))
    except Exception as ex:
        rec["ok"] = False
        rec["err"] = str(ex)
        L("pawn_ignore fail %s.%s %s" % (lab(owner), c.get_name(), ex))
    dirty(owner)
    res["pawn_ignore"].append(rec)

def nocol_comp(c, why, owner):
    dirty(owner)
    try:
        c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        try:
            c.set_collision_response_to_channel(U.CollisionChannel.PAWN, U.CollisionResponse.IGNORE)
        except Exception:
            pass
        dirty(owner)
        res["nocol"].append([why, lab(owner), c.get_name()])
        L("nocol %s.%s (%s)" % (lab(owner), c.get_name(), why))
    except Exception as ex:
        L("nocol fail %s.%s %s" % (lab(owner), c.get_name(), ex))

def nocol_actor(a, why):
    dirty(a)
    try:
        a.set_actor_enable_collision(False)
    except Exception:
        pass
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            nocol_comp(c, why, a)
    except Exception as ex:
        L("nocol actor fail %s %s" % (lab(a), ex))
    dirty(a)

def ground_z_at(x, y, z_hint):
    """Downward visibility trace. Returns impact z or None."""
    world = None
    try:
        world = U.EditorLevelLibrary.get_editor_world()
    except Exception:
        pass
    if world is None:
        try:
            world = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
        except Exception:
            pass
    start = U.Vector(float(x), float(y), float(z_hint) + 250.0)
    end = U.Vector(float(x), float(y), float(z_hint) - 800.0)
    # Try SystemLibrary first
    try:
        typ = U.TraceTypeQuery.TRACE_TYPE_QUERY_1  # visibility often
    except Exception:
        typ = None
    try:
        hit = U.SystemLibrary.line_trace_single(
            world, start, end,
            U.TraceTypeQuery.TRACE_TYPE_QUERY_1,
            True, [], U.DrawDebugTrace.NONE, U.LinearColor(), U.LinearColor(), 0.0)
        # in some bindings this returns (bHit, hit)
        if isinstance(hit, (tuple, list)):
            b, h = hit[0], hit[1]
            if b and h:
                loc = getattr(h, "impact_point", None) or getattr(h, "location", None)
                if loc: return float(loc.z)
        elif hit:
            loc = getattr(hit, "impact_point", None) or getattr(hit, "location", None)
            if loc: return float(loc.z)
    except Exception as ex:
        L("sys trace %s" % ex)
    # World.line_trace_single_by_channel
    try:
        hr = U.HitResult()
        q = U.TraceChannelQueryParams() if False else None
        ok = world.line_trace_single_by_channel(hr, start, end, U.CollisionChannel.VISIBILITY)
        if ok:
            loc = hr.impact_point if hasattr(hr, "impact_point") else None
            if loc: return float(loc.z)
    except Exception as ex:
        L("world trace %s" % ex)
    # Editor filter / object type
    try:
        hits = U.SystemLibrary.line_trace_multi(
            world, start, end, U.TraceTypeQuery.TRACE_TYPE_QUERY_1,
            True, [], U.DrawDebugTrace.NONE, U.LinearColor(), U.LinearColor(), 0.0)
        if hits:
            h = hits[0]
            loc = getattr(h, "impact_point", None) or getattr(h, "location", None)
            if loc: return float(loc.z)
    except Exception as ex:
        L("multi trace %s" % ex)
    return None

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
L("actors %d" % len(actors))

# ---------------- doorway blockers around 520/-4508 and stuck 536,-4524 ----------------
# wide enough to catch jamb, trim, intercom, skin, leaf
DOOR_BOX = (400, 620, -4580, -4440, -20, 250)
L("==== DOORWAY OVERLAP ====")
doorway = []
for a in actors:
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, *DOOR_BOX):
        continue
    n = lab(a)
    # skip huge building ISMs unless a component is small and near the door
    if e and max(e) > 800:
        # still log the name, inspect only if name looks door-related
        if not re.search(r"Door|Entrance|Jamb|Trim|Frame|Intercom|Podyezd|Podjezd|Skin|Leaf", n, re.I):
            continue
    rec = {"lb": n, "cls": cls(a), "loc": loc_xyz(a), "rot": rot_pyr(a),
           "ext": e, "zmin": zmin, "zmax": zmax, "comps": []}
    try:
        for c in a.get_components_by_class(U.PrimitiveComponent):
            crec = {"cn": c.get_name(), "cls": c.get_class().get_name(), "col": col_name(c)}
            try:
                crec["world"] = xyz(c.get_world_location())
            except Exception:
                pass
            rec["comps"].append(crec)
    except Exception as ex:
        rec["cerr"] = str(ex)
    doorway.append(rec)
    L("DOORWAY %s cls=%s loc=%s rot=%s ext=%s z=%s..%s comps=%s" % (
        n, rec["cls"], rec["loc"], rec["rot"], e, zmin, zmax, rec["comps"]))

# 1) Leaf / Hit on Door_Entrance: Pawn ignore, Visibility block (permanent)
ent = by.get("Door_Entrance")
if ent:
    L("Door_Entrance loc=%s rot=%s bounds=%s" % (loc_xyz(ent), rot_pyr(ent), bounds3(ent)))
    for c in ent.get_components_by_class(U.PrimitiveComponent):
        cn = c.get_name()
        if re.search(r"Leaf|Hit|Cube", cn, re.I) or cn == "Leaf":
            pawn_ignore_keep_vis(c, "entrance_leaf_pawn_ignore", ent)
        elif re.search(r"Handle", cn, re.I):
            nocol_comp(c, "handle_already_cosmetic", ent)
    dirty(ent)
else:
    L("MISSING Door_Entrance")

# 2) Skin: stay nocol (visual only)
skin = by.get("Door_Entrance_Skin_CCBY")
if skin:
    nocol_actor(skin, "entrance_skin_nocol")

# 3) Named intercom duplicates and any other door-ish blockers in the opening
NAMED_NOCOL = [
    "S16G_Door_podyezd_steel_intercom_0",
    "S16G_Door_podyezd_steel_intercom_1",
]
for n in NAMED_NOCOL:
    a = by.get(n)
    if a:
        nocol_actor(a, "intercom_duplicate_at_door")
        # also keep hidden
        try:
            dirty(a)
            a.set_actor_hidden_in_game(True)
            for c in a.get_components_by_class(U.PrimitiveComponent):
                try:
                    c.set_hidden_in_game(True, False)
                except Exception:
                    pass
            dirty(a)
            L("hide+nocol %s loc=%s" % (n, loc_xyz(a)))
        except Exception as ex:
            L("hide %s %s" % (n, ex))
    else:
        L("missing %s" % n)

# Any other relatively small collider overlapping the walk slot (x 500-560, y -4530--4485, z 0-160)
# that is trim/jamb/frame/intercom/debug — nocol by exact name after logging
WALK_SLOT = (500, 560, -4535, -4480, 0, 180)
KEEP_GEO = re.compile(
    r"Floor|Stair|Lobby|Wall_A|Wall_B|Ceiling|Canopy|Step|Landing|Pavement|Asphalt|RoomWall|"
    r"Block_A_West_(Wall|Facade|Panel|Brick|Plaster|Window|Bal)", re.I)
for a in actors:
    n = lab(a)
    if n in ("Door_Entrance", "Door_Entrance_Skin_CCBY") or n in NAMED_NOCOL:
        continue
    o, e, zmin, zmax = bounds3(a)
    if not overlaps(o, e, *WALK_SLOT):
        continue
    if e and max(e) > 400:
        continue
    if KEEP_GEO.search(n):
        L("walkslot keep geo %s loc=%s ext=%s z=%s..%s" % (n, loc_xyz(a), e, zmin, zmax))
        continue
    # name looks like trim / jamb / frame / intercom / steel / duplicate door
    if re.search(r"Trim|Jamb|Frame|Intercom|Steel|Skin|Podyezd|Podjezd|Door_|CCBY|Duplicate|Collider|Blocker|HitBox", n, re.I):
        nocol_actor(a, "walkslot_trim_or_duplicate")
        L("walkslot nocol %s loc=%s ext=%s z=%s..%s" % (n, loc_xyz(a), e, zmin, zmax))
    else:
        L("walkslot other %s cls=%s loc=%s ext=%s z=%s..%s col_comps=%s" % (
            n, cls(a), loc_xyz(a), e, zmin, zmax,
            [c.get_name()+":"+col_name(c) for c in a.get_components_by_class(U.PrimitiveComponent)]))

# ---------------- parked cars: zmin vs ground ----------------
L("==== PARKED CARS ====")
car_name = re.compile(
    r"Car_|Matiz|Wagon|Volga|Gaz24|Gaz_24|Passat|Moskvich|Izh|Zhiguli|Zaporozhec|Niva|Oka|"
    r"W124|sedan|Universal|Kombi|Drivable", re.I)
cars = []
for a in actors:
    n = lab(a)
    cn = cls(a)
    loc = loc_xyz(a) or [0, 0, 0]
    # courtyard-ish, not the flat
    if loc[2] > 400:
        continue
    is_car = bool(car_name.search(n) or "DrivableCar" in cn or cn in ("DvorDrivableCar", "DvorTrafficCar"))
    if not is_car:
        continue
    # skip obvious wheels-only if name says wheels and there's a parent body
    o, e, zmin, zmax = bounds3(a)
    rec = {"lb": n, "cls": cn, "loc": loc, "rot": rot_pyr(a), "ext": e, "zmin": zmin, "zmax": zmax}
    gz = ground_z_at(loc[0], loc[1], loc[2] if loc[2] is not None else 50)
    rec["ground"] = gz
    if zmin is not None and gz is not None:
        rec["gap"] = round(zmin - gz, 2)
    cars.append(rec)
    res["cars"].append(rec)
    L("CAR %s cls=%s loc=%s rot=%s ext=%s zmin=%s ground=%s gap=%s" % (
        n, cn, loc, rec["rot"], e, zmin, gz, rec.get("gap")))

# sit if clearly floating (zmin 3cm+ above ground). Do not sink cars (negative gap more than 15cm might be into a curb — sit only if gap>3)
SIT_MIN_GAP = 3.0
for rec in cars:
    gap = rec.get("gap")
    if gap is None or gap < SIT_MIN_GAP:
        continue
    n = rec["lb"]
    # skip loose wheel actors (sit the body, not a lone wheel set unless it's the only piece)
    if re.search(r"_wheels$", n, re.I) and gap < 40:
        L("car skip wheels %s gap=%s" % (n, gap))
        continue
    a = by.get(n)
    if not a:
        continue
    loc = a.get_actor_location()
    dz = rec["ground"] - rec["zmin"]
    dirty(a)
    a.set_actor_location(U.Vector(loc.x, loc.y, loc.z + dz), False, True)
    dirty(a)
    o, e, zmin, zmax = bounds3(a)
    L("sit %s gap was %.2f -> zmin %.1f (ground %.1f) locz %.1f" % (
        n, gap, zmin, rec["ground"], loc_xyz(a)[2] if loc_xyz(a) else -1))
    res["sat"].append({"lb": n, "old_zmin": rec["zmin"], "ground": rec["ground"], "old_gap": gap,
                       "new_zmin": zmin, "new_loc": loc_xyz(a)})

# save
eal = U.EditorAssetLibrary
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        asset = eal.load_asset(p)
        if asset:
            try: asset.modify()
            except Exception:
                pass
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

L("DONE pawn_ignore=%d nocol=%d sat=%d cars=%d" % (
    len(res["pawn_ignore"]), len(res["nocol"]), len(res["sat"]), len(res["cars"])))
path = os.path.join(OUT, "s16k8_fix.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
