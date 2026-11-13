import unreal, json, os, shutil, hashlib, time
L = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
OUT = os.environ.get("DVOR_OUT", r"E:\dvor2007\fix\opening")
BK = r"E:\dvor2007\backups\flat_start_20261108_043949\material_usage"
os.makedirs(BK, exist_ok=True)
proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
rep = {"parents": {}, "errors": [], "saved": []}
need = {}
_names = [n for n in dir(unreal.MaterialUsage) if n.isupper()]
unreal.log("DVOR_ENUM " + ",".join(_names))
def _pick(*cands):
    for c in cands:
        if hasattr(unreal.MaterialUsage, c): return getattr(unreal.MaterialUsage, c)
    raise RuntimeError("no enum " + str(cands))
USAGE = {"Nanite": _pick("MATUSAGE_NANITE"), "InstancedStaticMeshes": _pick("MATUSAGE_INSTANCED_STATIC_MESHES","MATL_INSTANCED_STATIC_MESHES","MATL_INSTANCEDSTATICMESHES","MATL_INSTANCED_STATIC_MESH")}
for line in open(r"E:\dvor2007\fix\opening\usage_missing.txt", encoding="utf-8-sig"):
    line = line.strip()
    if not line: continue
    path, flag = line.split("|")
    obj = L.load_asset(path.split(".")[0])
    if obj is None:
        rep["errors"].append("load " + path); continue
    base = obj.get_base_material() if isinstance(obj, unreal.MaterialInterface) else None
    if base is None:
        rep["errors"].append("nobase " + path); continue
    bp = base.get_path_name().split(".")[0]
    need.setdefault(bp, set()).add(flag)
def fpath(p):
    return os.path.join(proj, p[len("/Game/"):].replace("/", os.sep) + ".uasset")
for bp, flags in need.items():
    f = fpath(bp)
    if os.path.exists(f):
        dst = os.path.join(BK, bp[len("/Game/"):].replace("/", "__") + ".uasset")
        shutil.copy2(f, dst)
        rep["parents"][bp] = {"flags": sorted(flags), "sha_before": hashlib.sha256(open(f, "rb").read()).hexdigest()}
    else:
        rep["errors"].append("nofile " + f); continue
    mat = L.load_asset(bp)
    for fl in flags:
        u = USAGE[fl]
        try:
            MEL.set_material_usage(mat, u)
        except Exception as e:
            rep["errors"].append("usage %s %s %s" % (bp, fl, e))
    if L.save_asset(bp, only_if_is_dirty=False):
        rep["saved"].append(bp)
        rep["parents"][bp]["sha_after"] = hashlib.sha256(open(f, "rb").read()).hexdigest()
    else:
        rep["errors"].append("save " + bp)
json.dump(rep, open(os.path.join(OUT, "usage_fix_report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
unreal.log("DVOR_USAGE done parents=%d saved=%d errors=%d" % (len(rep["parents"]), len(rep["saved"]), len(rep["errors"])))
unreal.SystemLibrary.quit_editor()



