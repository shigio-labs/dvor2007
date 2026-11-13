#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download CC0 PBR sets (Poly Haven + ambientCG) and HDRIs into SourceArt/CC0/<Set>/<Set>_{Albedo,Normal,Rough,AO}.jpg
Standard library only -> runs with UE's embedded python:
  "<UE>\\Engine\\Binaries\\ThirdParty\\Python3\\Win64\\python.exe" Tools\\fetch_cc0.py --res 2k
Normals: DirectX convention (UE). Idempotent (skips existing files). ~25-35 MB per 2K set.
kit v2: also Poly Haven CC0 MODELS (manifest 'polyhaven_models', glTF 1k) -> SourceArt/CC0Models/<id>/ (~5-20 MB each)."""
import argparse, io, json, os, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Dvor2007-kit/0.1 (CC0 fetch)"}

def get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def save(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)

def polyhaven(item, out, res):
    s, pid = item["set"], item["id"]
    files = json.loads(get("https://api.polyhaven.com/files/" + pid))
    for kind, key in (("Albedo", "Diffuse"), ("Normal", "nor_dx"), ("Rough", "Rough"), ("AO", "AO")):
        dst = os.path.join(out, s, "%s_%s.jpg" % (s, kind))
        if os.path.exists(dst):
            continue
        try:
            url = files[key][res]["jpg"]["url"]
        except KeyError:
            print("  [skip] %s %s not available at %s" % (pid, key, res)); continue
        save(get(url), dst); print("  ", dst)

ACG_MAP = {"Color": "Albedo", "NormalDX": "Normal", "Roughness": "Rough", "AmbientOcclusion": "AO"}

def ambientcg(item, out, res):
    s, aid = item["set"], item["id"]
    if os.path.exists(os.path.join(out, s, "%s_Albedo.jpg" % s)):
        return
    z = zipfile.ZipFile(io.BytesIO(get("https://ambientcg.com/get?file=%s_%s-JPG.zip" % (aid, res.upper()), timeout=600)))
    for n in z.namelist():
        stem = os.path.splitext(os.path.basename(n))[0]
        suffix = stem.split("_")[-1]
        if suffix in ACG_MAP:
            dst = os.path.join(out, s, "%s_%s.jpg" % (s, ACG_MAP[suffix]))
            save(z.read(n), dst); print("  ", dst)
        elif suffix == "Opacity":
            save(z.read(n), os.path.join(out, s, "%s_Opacity.jpg" % s))

def polyhaven_model(item, out_models, res):
    """CC0 mesh: glTF + its texture includes -> <out_models>/<id>/ (keeps the relative 'textures/' layout)."""
    pid = item["id"]
    files = json.loads(get("https://api.polyhaven.com/files/" + pid))
    r = res if res in files.get("gltf", {}) else sorted(files.get("gltf", {}).keys())[0]
    g = files["gltf"][r]["gltf"]
    base = os.path.join(out_models, pid)
    dst = os.path.join(base, os.path.basename(g["url"]))
    if not os.path.exists(dst):
        save(get(g["url"], 600), dst); print("  ", dst)
    for rel, inc in g.get("include", {}).items():
        p = os.path.join(base, *rel.split("/"))
        if not os.path.exists(p):
            save(get(inc["url"], 600), p); print("  ", p)

def hdri(item, out_hdri):
    url = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/%s/%s_%s.hdr" % (item["res"], item["id"], item["res"])
    dst = os.path.join(out_hdri, os.path.basename(url))
    if not os.path.exists(dst):
        save(get(url, 600), dst); print("  ", dst)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=os.path.join(HERE, "cc0_manifest.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "SourceArt", "CC0"))
    ap.add_argument("--res", default="2k", choices=["1k", "2k", "4k"])
    ap.add_argument("--no-hdri", action="store_true")
    ap.add_argument("--no-models", action="store_true", help="skip Poly Haven CC0 meshes (kit v2)")
    ap.add_argument("--model-res", default="1k", choices=["1k", "2k", "4k"])
    a = ap.parse_args()
    man = json.load(open(a.manifest, encoding="utf-8"))
    out = os.path.abspath(a.out); errors = 0
    for item in man.get("polyhaven", []):
        print("[polyhaven]", item["id"])
        try: polyhaven(item, out, a.res)
        except Exception as e: errors += 1; print("  ERROR", e)
    for item in man.get("ambientcg", []):
        print("[ambientcg]", item["id"])
        try: ambientcg(item, out, a.res)
        except Exception as e: errors += 1; print("  ERROR", e)
    if not a.no_models:
        for item in man.get("polyhaven_models", []):
            print("[polyhaven model]", item["id"])
            try: polyhaven_model(item, os.path.join(out, "..", "CC0Models"), a.model_res)
            except Exception as e: errors += 1; print("  ERROR", e)
    if not a.no_hdri:
        for item in man.get("hdri", []):
            print("[hdri]", item["id"])
            try: hdri(item, os.path.join(out, "..", "HDRI"))
            except Exception as e: errors += 1; print("  ERROR", e)
    print("done, errors:", errors)
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
