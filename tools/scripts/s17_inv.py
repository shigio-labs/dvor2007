# -*- coding: utf-8 -*-
"""s17_inv: room-by-room actor + material inventory (read-only, no save)."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "rooms": {}, "assets": [], "yard_cars": [], "yard_other": [], "stairs": [], "lobby": []}
FLOOR_Z = 658.0

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17INV " + s)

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

def bounds3(a):
    try:
        o, e = a.get_actor_bounds(False)
        return [round(o.x,1), round(o.y,1), round(o.z,1)], [round(e.x,1), round(e.y,1), round(e.z,1)], round(o.z-e.z,1), round(o.z+e.z,1)
    except Exception:
        return None, None, None, None

def mats_of(a):
    out = []
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try:
                n = int(c.get_num_materials())
            except Exception:
                n = 1
            sm = None
            try:
                m = c.get_editor_property("static_mesh")
                sm = m.get_name() if m else None
            except Exception:
                pass
            slots = []
            for i in range(max(n, 1)):
                try:
                    mat = c.get_material(i)
                    mn = mat.get_name() if mat else "None"
                except Exception:
                    mn = "?"
                slots.append(mn)
            out.append({"comp": c.get_name(), "sm": sm, "mats": slots})
    except Exception:
        pass
    return out

def rec_actor(a):
    loc = a.get_actor_location()
    rot = a.get_actor_rotation()
    o, e, zmin, zmax = bounds3(a)
    hid = None
    try:
        hid = bool(a.is_actor_hidden_in_game())
    except Exception:
        pass
    r = {
        "name": lab(a),
        "cls": a.get_class().get_name(),
        "loc": [round(loc.x,1), round(loc.y,1), round(loc.z,1)],
        "rot": [round(rot.pitch,1), round(rot.yaw,1), round(rot.roll,1)],
        "zmin": zmin, "zmax": zmax,
        "gap_floor": (None if zmin is None else round(zmin - FLOOR_Z, 1)),
        "hidden": hid,
        "mats": mats_of(a),
    }
    if e:
        r["ext"] = e
    flags = []
    names = " ".join([m for slot in r["mats"] for m in slot.get("mats", [])] + [slot.get("sm") or "" for slot in r["mats"]])
    if re.search(r"WorldGrid|BasicShape|DefaultMaterial|Material_0|Engine_Material", names, re.I):
        flags.append("BADMAT")
    if zmin is not None and zmin < FLOOR_Z - 2 and loc.z > 400:
        flags.append("SUNK")
    if zmin is not None and zmin > FLOOR_Z + 15 and loc.z > 400 and not re.search(r"Wall|Ceil|Lamp|Clock|Curtain|Window|Switch|Garland|Cornice|Picture|Poster|Frame|Mirror|Rack|Light|Wire|Decal", lab(a), re.I):
        # possible float (props that should sit)
        if re.search(r"Chair|Stool|Sneaker|Boot|Paper|Book|Bottle|Can|Box|Fridge|Desk|Table|Ward|Trash|Barrel", lab(a), re.I):
            flags.append("FLOAT")
    r["flags"] = flags
    return r

# rooms (flat z around 658-1100)
ROOMS = {
    "bedroom": dict(x=(300, 1100), y=(-5250, -4780), z=(600, 1200)),  # will refine
    "hall":    dict(x=(350, 900), y=(-4850, -4680), z=(600, 1200)),
    "kitchen": dict(x=(700, 1300), y=(-5250, -4500), z=(600, 1200)),
    "bath":    dict(x=(850, 1200), y=(-5300, -5000), z=(600, 1200)),
}

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors %d" % len(actors))

# classify
buckets = {k: [] for k in list(ROOMS) + ["flat_other", "stairs", "lobby", "yard_cars", "yard_play", "yard_other"]}

def inbb(loc, bb):
    return (bb["x"][0] <= loc.x <= bb["x"][1] and bb["y"][0] <= loc.y <= bb["y"][1] and bb["z"][0] <= loc.z <= bb["z"][1])

for a in actors:
    loc = a.get_actor_location()
    n = lab(a)
    # car?
    is_car = bool(re.search(r"Car_|_Car|VAZ|Uaz|UAZ|Matiz|W124|Volga|Gaz24|Gaz31|Niva|Moskvich|Passat|Zaz|Izh|LuAZ|CoveredCar|Parked", n, re.I)) and loc.z < 400
    if is_car:
        buckets["yard_cars"].append(rec_actor(a)); continue
    # stairs / lobby / yard by z and y
    if loc.z >= 400 and loc.z < 2000 and loc.y < -5000:
        # stairwell roughly
        if re.search(r"Rail|Stair|Landing|Flight|Handrail|Bath|Kitchen|Hall|Room|Flat|Desk|Bed|Fridge|Door_|S9_|S10_|S16", n, re.I) or loc.z >= 600:
            pass
    # flat interior
    if loc.z >= 600:
        placed = False
        # name-based first
        if re.search(r"Bath|S9_Bath|S10_Bath", n, re.I) or (900 <= loc.x <= 1200 and -5300 <= loc.y <= -5000 and loc.z >= 600):
            buckets["bath"].append(rec_actor(a)); placed = True
        elif re.search(r"Kitchen|S9_Switch_Kitchen|S10_Fridge|S10_Curtain_Kitchen|K_", n, re.I) or (re.search(r"Fridge|Sideboard|Buffet", n, re.I) and loc.z >= 600):
            buckets["kitchen"].append(rec_actor(a)); placed = True
        elif re.search(r"Hall|Corridor|CoatRack|Sneaker|Ironing|HallMirror|Hall_Clock", n, re.I):
            buckets["hall"].append(rec_actor(a)); placed = True
        elif re.search(r"Stair|Landing|Rail_F|Handrail|N680|N400|N120|Flight", n, re.I):
            buckets["stairs"].append(rec_actor(a)); placed = True
        elif re.search(r"Lobby|Entrance|Podyezd|Mailbox|EPanel|Notice|Dado|Op_", n, re.I) and loc.z < 500:
            buckets["lobby"].append(rec_actor(a)); placed = True
        elif 300 <= loc.x <= 1100 and -5250 <= loc.y <= -4400:
            # split bedroom vs hall vs kitchen by x/y roughly:
            # desk is 720,-4555; bed often more south (more negative y)
            if loc.y > -4780:
                # north part of flat: may be near window/desk - bedroom sitting area
                buckets["bedroom"].append(rec_actor(a)); placed = True
            elif loc.y <= -4780 and loc.y >= -4950 and loc.x < 750:
                buckets["hall"].append(rec_actor(a)); placed = True
            elif loc.x > 850 and loc.y < -4950:
                buckets["kitchen"].append(rec_actor(a)); placed = True
            else:
                buckets["bedroom"].append(rec_actor(a)); placed = True
        if not placed and loc.z >= 600:
            buckets["flat_other"].append(rec_actor(a))
        continue
    # lobby / stair low
    if loc.z >= 0 and loc.z < 600 and loc.y < -4400:
        if re.search(r"Stair|Rail|Landing|Flight|Handrail", n, re.I):
            buckets["stairs"].append(rec_actor(a))
        elif re.search(r"Lobby|Entrance|Mailbox|EPanel|Notice|Dado|Op_|Podyezd|Door_Entrance|Intercom", n, re.I) or (350 <= loc.x <= 850 and -5200 <= loc.y <= -4400):
            buckets["lobby"].append(rec_actor(a))
        else:
            buckets["stairs"].append(rec_actor(a))
        continue
    # yard
    if loc.z < 400:
        if re.search(r"Play|Barrel|Bench|Junk|Chair|Fence|Goal|Swing|Sandbox|Slide|Tire|Kacheli|Besedka|Trash|Dumpster", n, re.I) or (200 <= loc.x <= 2500 and -2500 <= loc.y <= -800):
            buckets["yard_play"].append(rec_actor(a))
        else:
            buckets["yard_other"].append(rec_actor(a))

for k, lst in buckets.items():
    flags = sum(1 for x in lst if x.get("flags"))
    bad = sum(1 for x in lst if "BADMAT" in x.get("flags", []))
    L("ROOM %s n=%d flagged=%d badmat=%d" % (k, len(lst), flags, bad))
    res["rooms"][k] = lst

# Meshy asset material status
EAL = U.EditorAssetLibrary
asset_roots = [
    "/Game/Dvor2007/ThirdParty/Meshy/Cars",
    "/Game/Dvor2007/ThirdParty/Meshy/Doors",
    "/Game/Dvor2007/ThirdParty/Meshy/Podyezd",
    "/Game/Dvor2007/ThirdParty/Meshy/Room",
    "/Game/Dvor2007/ThirdParty/Cars",
]
for root in asset_roots:
    try:
        assets = EAL.list_assets(root, True, False) or []
    except Exception as ex:
        L("list %s %s" % (root, ex)); continue
    for p in assets:
        try:
            a = EAL.load_asset(p)
        except Exception:
            continue
        if a is None:
            continue
        rec = {"path": p, "cls": a.get_class().get_name(), "name": a.get_name()}
        if isinstance(a, U.StaticMesh):
            try:
                n = a.get_num_sections(0) if hasattr(a, "get_num_sections") else 0
            except Exception:
                n = 0
            mats = []
            try:
                slots = a.static_materials if hasattr(a, "static_materials") else []
                # fallback
            except Exception:
                slots = []
            try:
                # get materials via get_editor_property
                smats = a.get_editor_property("static_materials")
                for s in (smats or []):
                    try:
                        mi = s.get_editor_property("material_interface") if hasattr(s, "get_editor_property") else None
                        mats.append(mi.get_name() if mi else "None")
                    except Exception:
                        try:
                            mats.append(str(s)[:80])
                        except Exception:
                            pass
            except Exception as ex:
                rec["mat_err"] = str(ex)
            rec["mesh_mats"] = mats
            if any(re.search(r"Material_0|WorldGrid|BasicShape", m or "", re.I) for m in mats):
                rec["flag"] = "BADMAT"
        if isinstance(a, U.Material) or "Material" in rec["cls"]:
            # try to see if it has texture params
            rec["is_mat"] = True
        res["assets"].append(rec)

# compact asset flags
bad_assets = [x for x in res["assets"] if x.get("flag") == "BADMAT" or ("Material_0" in (x.get("name") or ""))]
L("assets listed=%d badmat_meshes=%d" % (len(res["assets"]), len([x for x in res["assets"] if x.get("flag")])))

# highlight interesting names
for k, lst in buckets.items():
    for r in lst:
        if r["flags"] or re.search(r"Garland|Chair|Desk|Fridge|Coat|Sneaker|EPanel|Mailbox|Rail|Fence|Barrel|W124|UAZ|Uaz|VAZ2104|Matiz|Iron|Pink|Paper|Floppy|Cassette", r["name"], re.I):
            L("INT %s %s flags=%s loc=%s zmin=%s gap=%s mats=%s" % (
                k, r["name"], r["flags"], r["loc"], r["zmin"], r["gap_floor"],
                [m["mats"] for m in r["mats"]][:3]))

path = os.path.join(OUT, "s17_inv.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s rooms=%s" % (path, {k: len(v) for k, v in buckets.items()}))
