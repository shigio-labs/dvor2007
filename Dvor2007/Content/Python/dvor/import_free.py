# -*- coding: utf-8 -*-
"""Step 'import' (kit v2): bring FREE third-party meshes into the project and map them automatically.
Sources (both optional, missing folders are skipped):
  SourceArt/CC0Models/<polyhaven_id>/...      downloaded by Tools/fetch_cc0.py (Poly Haven, CC0, no login)
  SourceArt/ThirdPartyRaw/<folder>/...        what the user downloaded by hand (Sketchfab CC-BY/CC0 glTF/FBX,
                                              OpenGameArt CC0, Fab free packs exported as FBX ...)
<folder> is either a logical name from assets_map.json (e.g. 'car.vaz2107') or a Sketchfab uid listed in
that entry's "uid" field. Poly Haven ids are mapped via Tools/cc0_manifest.json 'polyhaven_models[].logical'.
Result: /Game/Dvor2007/ThirdParty/<folder>/..., and data/assets_map.auto.json {logical: {path, src}}.
Explicit non-empty "path" in assets_map.json always wins over the auto map (core.asset_map merges)."""
import json
import os
import unreal
from . import config as C
from . import core as K

EXTS = (".fbx", ".glb", ".gltf", ".obj")
DEST_ROOT = C.ROOT + "/ThirdParty"
AUTO_FILE = os.path.join(K.DATA_DIR, "assets_map.auto.json")
PIPE_PATH = C.ROOT + "/ThirdParty/_Pipeline/PL_Dvor_CombineMeshes"

def _safe(name):
    return "".join(ch if ch.isalnum() else "_" for ch in name)[:60]

def _pick_file(folder):
    found = []
    for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith(EXTS):
                found.append(os.path.join(root, f))
    if not found:
        return None
    order = {".gltf": 0, ".glb": 1, ".fbx": 2, ".obj": 3}
    found.sort(key=lambda p: (order[os.path.splitext(p)[1].lower()], len(p)))
    return found[0]

def _combine_pipeline():
    """Duplicate of the engine Interchange assets pipeline with 'combine static meshes' on (one mesh per file)."""
    try:
        if K.EAL.does_asset_exist(PIPE_PATH):
            return unreal.SoftObjectPath(PIPE_PATH + "." + PIPE_PATH.split("/")[-1])
        src = "/Interchange/Pipelines/DefaultAssetsPipeline"
        dup = K.EAL.duplicate_asset(src, PIPE_PATH)
        mp = dup.get_editor_property("mesh_pipeline")
        try:   # v3: UE 5.8 replaced bCombineStaticMeshes by CombineStaticMeshesBehavior (enum)
            cur = mp.get_editor_property("combine_static_meshes_behavior")
            et = type(cur)
            names = [n for n in dir(et) if n.isupper()]
            K.log("CombineStaticMeshesBehavior members: %s (current %s)" % (names, cur))
            pick = [n for n in names if ("ALL" in n or n.startswith("COMBINE")) and "NONE" not in n and "NOT" not in n and "DONT" not in n]
            if not pick:
                raise RuntimeError("no 'combine' member in %s" % names)
            mp.set_editor_property("combine_static_meshes_behavior", getattr(et, pick[0]))
            K.log("combine behavior -> %s" % pick[0])
        except Exception as e2:
            K.warn("combine behavior not set (%s) - parts will be grouped at spawn" % e2)
        K.EAL.save_loaded_asset(dup)
        return unreal.SoftObjectPath(PIPE_PATH + "." + PIPE_PATH.split("/")[-1])
    except Exception as e:
        K.warn("interchange combine pipeline unavailable (%s) - default import" % e)
        return None

def _import(file_path, dest):
    pipe = _combine_pipeline()
    if pipe is not None:
        try:
            params = unreal.ImportAssetParameters()
            params.is_automated = True
            params.override_pipelines.append(pipe)
            src = unreal.InterchangeManager.create_source_data(file_path)
            unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(dest, src, params)
            return True
        except Exception as e:
            K.warn("interchange import failed for %s (%s) - AssetImportTask fallback" % (file_path, e))
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", file_path); t.set_editor_property("destination_path", dest)
    t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", True)
    K.asset_tools().import_asset_tasks([t])
    return True

def _best_mesh(dest):
    meshes = []
    for p in K.EAL.list_assets(dest, recursive=True, include_folder=False):
        a = K.EAL.find_asset_data(p)
        cls = str(a.asset_class_path.asset_name) if hasattr(a, "asset_class_path") else str(a.asset_class)
        if cls in ("StaticMesh", "SkeletalMesh", "Blueprint"):
            meshes.append((cls, p))
    if not meshes:
        return None, 0
    def size(p):
        try:
            o = K.EAL.load_asset(p)
            b = o.get_bounding_box() if hasattr(o, "get_bounding_box") else o.get_bounds().box_extent
            mn, mx = (b.min, b.max) if hasattr(b, "min") else (b * -1, b)
            return (mx.x - mn.x) * (mx.y - mn.y) * (mx.z - mn.z)
        except Exception:
            return 0
    rank = {"Blueprint": 0, "SkeletalMesh": 1, "StaticMesh": 2}
    meshes.sort(key=lambda cp: (rank[cp[0]], -size(cp[1])))
    norm = lambda p: p.split(".")[0] + "." + p.split("/")[-1].split(".")[0]
    _best_mesh.parts = [norm(p) for c, p in meshes if c == "StaticMesh"]   # v3: all parts (baked in model space)
    return norm(meshes[0][1]), len(meshes)

def _jobs():
    jobs = []
    sa = K.source_art_dir()
    # Poly Haven CC0 models
    man = {}
    try:
        man = json.load(open(os.path.join(K.project_dir(), "Kit", "Tools", "cc0_manifest.json"), encoding="utf-8"))
    except Exception:
        try:
            man = json.load(open(os.path.join(sa, "..", "Kit", "Tools", "cc0_manifest.json"), encoding="utf-8"))
        except Exception as e:
            K.warn("cc0_manifest.json not found (%s)" % e)
    ph_logical = {m["id"]: m.get("logical") for m in man.get("polyhaven_models", [])}
    d = os.path.join(sa, "CC0Models")
    if os.path.isdir(d):
        for pid in sorted(os.listdir(d)):
            if os.path.isdir(os.path.join(d, pid)):
                jobs.append((os.path.join(d, pid), pid, ph_logical.get(pid), "Poly Haven CC0"))
    # user downloads
    amap = K.asset_map()
    uid2log = {}
    for k, v in amap.items():
        if isinstance(v, dict):
            for u in ([v.get("uid")] if isinstance(v.get("uid"), str) else (v.get("uid") or [])):
                uid2log[u] = k
    d = os.path.join(sa, "ThirdPartyRaw")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if os.path.isdir(os.path.join(d, f)):
                logical = f if f in amap else uid2log.get(f)
                jobs.append((os.path.join(d, f), f, logical, "ThirdPartyRaw"))
    return jobs

def run():
    auto = {}
    if os.path.exists(AUTO_FILE):
        try:
            auto = json.load(open(AUTO_FILE, encoding="utf-8"))
        except Exception:
            auto = {}
    n_new = 0
    for folder, name, logical, origin in _jobs():
        dest = DEST_ROOT + "/" + _safe(name)
        if not K.EAL.does_directory_exist(dest) or not K.EAL.list_assets(dest, recursive=True, include_folder=False):
            f = _pick_file(folder)
            if f is None:
                K.warn("import: no %s in %s" % ("/".join(EXTS), folder)); continue
            K.log("import %s -> %s" % (f, dest))
            try:
                _import(f, dest); n_new += 1
            except Exception as e:
                K.err("import failed %s: %s" % (f, e)); continue
        path, n = _best_mesh(dest)
        if path is None:
            K.warn("import: no mesh found under %s" % dest); continue
        if n > 1 and origin != "ThirdPartyRaw":
            K.warn("import: %s produced %d meshes, mapped the biggest (%s) - check, or set 'path' by hand" % (name, n, path))
        rec = {"path": path, "src": "%s:%s" % (origin, name)}
        parts = getattr(_best_mesh, "parts", [])
        if n > 1 and len(parts) > 1 and origin == "ThirdPartyRaw":
            rec["parts"] = parts    # v3: multi-mesh FBX -> spawn every part at the same transform
        auto[logical or ("unmapped." + name)] = rec
    with open(AUTO_FILE, "w", encoding="utf-8") as fh:
        json.dump(auto, fh, ensure_ascii=False, indent=1)
    K.reset_asset_map()
    K.log("import: %d new imports, %d auto-mapped (%s)" % (n_new, len(auto), AUTO_FILE))
