import unreal, json, os, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ["DVOR_OUT"]
S.index("/Game/PostSovietWorld/Meshes")
PML = unreal.ProceduralMeshLibrary
res = {}
for n in ("SM_Door02_Enterance", "SM_Door01_Bathroom"):
    m = unreal.load_asset(S._IDX[n]); r = PML.get_section_from_static_mesh(m, 0, 0); v, tri, nor = r[0], r[1], r[2]
    ax = "y" if n == "SM_Door02_Enterance" else "x"
    g = (lambda p: p.y) if ax == "y" else (lambda p: p.x)
    hist = {}
    for p in v:
        b = int(round(g(p))); hist[b] = hist.get(b, 0) + 1
    # outermost features per side: verts beyond the slab faces, grouped by (x,z) coarse cells
    lo, hi = min(g(p) for p in v), max(g(p) for p in v)
    def feats(sel):
        cells = {}
        for p in v:
            if sel(g(p)):
                k = (int(p.x // 10) * 10, int(p.y // 10) * 10, int(p.z // 10) * 10); cells[str(k)] = cells.get(str(k), 0) + 1
        return sorted(cells.items(), key=lambda t: -t[1])[:25]
    res[n] = {"hist": sorted(hist.items()), "lo": lo, "hi": hi, "neg_feats": feats(lambda y: y < lo + 0.35 * (hi - lo)), "pos_feats": feats(lambda y: y > hi - 0.35 * (hi - lo))}
json.dump(res, open(os.path.join(OUT, "probe3.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()