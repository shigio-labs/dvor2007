# -*- coding: utf-8 -*-
"""s16k7_fixc: restore BasicShapeMaterial on trunk/bushes wrongly retargeted to kitchen iron."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "restored": [], "saved": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K7C " + s)

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return "?"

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

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

basic = None
for p in (
    "/Engine/EngineMaterials/BasicShapeMaterial",
    "/Engine/BasicShapes/BasicShapeMaterial",
    "/Engine/EngineResources/BasicShapeMaterial",
):
    try:
        basic = U.EditorAssetLibrary.load_asset(p)
        if basic:
            L("loaded %s" % p)
            break
    except Exception as ex:
        L("try %s %s" % (p, ex))
if basic is None:
    L("FAIL no BasicShapeMaterial")
else:
    names = ["S16K_Trunk_04", "S16K_Bush_005", "S16K_Bush_006", "S16K_Bush_036", "S16K_Bush_039", "S16K_Bush_040"]
    actors = list(S.EAS.get_all_level_actors())
    by = {}
    for a in actors:
        n = lab(a)
        if n and n not in by:
            by[n] = a
    for n in names:
        a = by.get(n)
        if not a:
            L("missing %s" % n)
            continue
        dirty(a)
        try:
            for c in a.get_components_by_class(U.StaticMeshComponent):
                nmat = int(c.get_num_materials() or 0)
                for i in range(max(1, nmat)):
                    old = None
                    try:
                        m = c.get_material(i)
                        old = m.get_name() if m else None
                    except Exception:
                        pass
                    c.set_material(i, basic)
                    L("restore %s slot %d %s -> BasicShapeMaterial" % (n, i, old))
                    res["restored"].append([n, i, old])
        except Exception as ex:
            L("restore fail %s %s" % (n, ex))
        dirty(a)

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

L("DONE restored=%d" % len(res["restored"]))
path = os.path.join(OUT, "s16k7_fixc.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
