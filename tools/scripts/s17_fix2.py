# -*- coding: utf-8 -*-
"""s17_fix2: new PBR mats from existing Image_0/normal for Room+Podyezd Material_0 meshes; assign to SM."""
import unreal as U, os, sys, json
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "mats": [], "assigned": [], "saved": []}
EAL = U.EditorAssetLibrary
AT = U.AssetToolsHelpers.get_asset_tools()
MEL = U.MaterialEditingLibrary
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"

def L(s):
    res["log"].append(s)
    U.log("DVOR_S17F2 " + s)

def ensure_dir(p):
    try: EAL.make_directory(p)
    except Exception: pass

def make_pbr(name, bc, nrm=None, rough=None):
    path = MAT_DEST + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    ensure_dir(MAT_DEST)
    try:
        mat = AT.create_asset(name, MAT_DEST, U.Material, U.MaterialFactoryNew())
    except Exception as ex:
        L("create %s %s" % (name, ex)); return None
    try:
        ts = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 0)
        ts.texture = bc
        MEL.connect_material_property(ts, "RGB", U.MaterialProperty.MP_BASE_COLOR)
        if nrm:
            tn = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 220)
            tn.texture = nrm
            try: tn.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            except Exception: pass
            MEL.connect_material_property(tn, "RGB", U.MaterialProperty.MP_NORMAL)
        if rough:
            tr = MEL.create_material_expression(mat, U.MaterialExpressionTextureSample, -350, 440)
            tr.texture = rough
            try: tr.set_editor_property("sampler_type", U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            except Exception: pass
            MEL.connect_material_property(tr, "R", U.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_asset(path)
        res["mats"].append(name)
        L("pbr %s" % name)
        return mat
    except Exception as ex:
        L("wire %s %s" % (name, ex)); return mat

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load %s" % ex)

for root in ("/Game/Dvor2007/ThirdParty/Meshy/Room", "/Game/Dvor2007/ThirdParty/Meshy/Podyezd"):
    try:
        assets = EAL.list_assets(root, True, False) or []
    except Exception as ex:
        L("list %s %s" % (root, ex)); continue
    # group by the asset's top package folder under root (two or three levels)
    groups = {}
    for p in assets:
        rel = p[len(root):].strip("/")
        parts = rel.split("/")
        key = parts[0] if parts else p
        groups.setdefault(key, []).append(p)
    for key, paths in sorted(groups.items()):
        sm = bc = nrm = rough = None
        for p in paths:
            n = p.rsplit("/", 1)[-1]
            try:
                a = EAL.load_asset(p)
            except Exception:
                continue
            if a is None: continue
            if isinstance(a, U.StaticMesh):
                sm = a
            ln = n.lower()
            if "Image_0" in n or ln.endswith("_base_color"):
                bc = a
            elif n == "normal" or ln.endswith("_normal"):
                nrm = a
            elif "Image_1" in n or "rough" in ln:
                if rough is None: rough = a
        if not sm:
            L("no SM in %s/%s" % (root, key)); continue
        # already has a non-Material_0?
        try:
            cur = sm.get_material(0)
            cn = cur.get_name() if cur else ""
            if cn and "Material_0" not in cn and cn not in ("WorldGridMaterial", "BasicShapeMaterial"):
                L("skip %s already %s" % (sm.get_name(), cn))
                continue
        except Exception:
            pass
        if not bc:
            L("no Image_0 for %s" % key); continue
        mat = make_pbr("M_%s" % key, bc, nrm, rough)
        if not mat:
            continue
        try:
            sm.modify()
            sm.set_material(0, mat)
            EAL.save_asset(sm.get_path_name().rsplit(".", 1)[0])
            res["assigned"].append([sm.get_name(), mat.get_name()])
            L("assigned %s -> %s" % (sm.get_name(), mat.get_name()))
        except Exception as ex:
            L("assign fail %s %s" % (sm.get_name(), ex))

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L("saved dirty")
except Exception as ex:
    L("save_dirty %s" % ex)
for p in ("/Game/Dvor2007/Maps/L_Flat", "/Game/Dvor2007/Maps/L_Courtyard", "/Game/Dvor2007/Maps/L_Dvor2007_P"):
    try:
        ok = EAL.save_asset(p)
        res["saved"].append([p, bool(ok)])
        L("save %s %s" % (p, ok))
    except Exception as ex:
        L("save %s %s" % (p, ex))
try:
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
except Exception:
    pass
L("DONE mats=%d assigned=%d" % (len(res["mats"]), len(res["assigned"])))
path = os.path.join(OUT, "s17_fix2.json")
json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=str)
L("wrote %s" % path)
