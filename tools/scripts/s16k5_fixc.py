# -*- coding: utf-8 -*-
"""s16k5_fixc: re-hide S16H WorldGrid proxies at component+actor level;
hide leftover S16K_Trunk_/S16K_Bush_ playground primitives still visible;
hunt the mid-yard lime rectangle by thin-box / name."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "yard_thin": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K5C " + s)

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

HIDE_RE = re.compile(
    r"^(S16H_Desk_(Mouse|Speaker_L|Speaker_R|PowerStrip|Cable_\d+|FairyBulb_\d+|EmptyBeer_\d+|Soda|Keyboard|ScreenPanel)$"
    r"|S16H_Room_Disc_\d+|S16H_Room_Mess_\d+"
    r"|S16K_Trunk_\d+|S16K_Bush_(T\d+_\d+|\d+))"
)

SE = U.get_editor_subsystem(U.EditorActorSubsystem)
actors = list(SE.get_all_level_actors())

for a in actors:
    if not alive(a):
        continue
    n = lab(a)
    if HIDE_RE.match(n):
        hide_actor(a, "s16h_or_proxy_rehide")

# hunt thin / frame-like meshes in mid-yard (shot 20)
for a in actors:
    if not alive(a):
        continue
    loc = loc_xyz(a)
    if not loc:
        continue
    x, y, z = loc
    if not (-1500 <= x <= 1800 and -3800 <= y <= -1800 and -30 <= z <= 400):
        continue
    n = lab(a)
    if re.match(r"S16K_(WinGlow|BalGlow)_", n):
        continue
    ms, mts = meshes_mats(a)
    try:
        o, e = a.get_actor_bounds(False)
        ext = xyz(e)
    except Exception:
        ext = None
    name_hit = bool(re.search(
        r"Goal|Vorota|Gate|Pitch|Frame|Wire|Debug|ParkSlot|Expo_|Football|Soccer|Kalitka|Ramka|Rect",
        n + " " + cls(a), re.I))
    thin = False
    if ext and max(ext) >= 40:
        xs = sorted(ext)
        if xs[0] <= 8 and xs[1] >= 30:
            thin = True
    if name_hit or thin:
        rec = {"lb": n, "cls": cls(a), "loc": loc, "ext": ext, "mesh": ms, "mat": mts,
               "name_hit": name_hit, "thin": thin}
        res["yard_thin"].append(rec)
        L("YARD_THIN %s cls=%s loc=%s ext=%s mesh=%s mat=%s name=%s thin=%s" % (
            n, cls(a), loc, ext, ms, mts, name_hit, thin))
        # hide only if clearly debug / unfitted primitive, not a named real prop
        if name_hit or (thin and any(re.search(r"WorldGrid|BasicShape|DefaultMaterial|NONE", m or "", re.I) for m in (mts or [""]))):
            if not re.search(r"WinFrame|WinWall|Window|Door|Fence_Real|Radiator|Desk_", n):
                hide_actor(a, "yard_thin_or_named_debug")

# also hide WorldGrid fall-leaf planes by exact names already logged
for a in actors:
    if not alive(a):
        continue
    n = lab(a)
    if re.match(r"S16J_FallLeaf_\d+$", n):
        ms, mts = meshes_mats(a)
        if any(re.search(r"WorldGrid", m or "", re.I) for m in mts):
            hide_actor(a, "untextured_fallleaf")

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty packages")
    eal = U.EditorAssetLibrary
    for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
        try:
            eal.save_asset(p)
            res["saved"].append(p)
            L("save_asset %s" % p)
        except Exception as ex:
            L("save_asset fail %s %s" % (p, ex))
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    L("save_current_level")
except Exception as ex:
    L("save fail %s" % ex)

L("DONE hidden=%d yard_thin=%d" % (len(res["hidden"]), len(res["yard_thin"])))
path = os.path.join(OUT, "s16k5_fixc.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0)
L("wrote %s" % path)
