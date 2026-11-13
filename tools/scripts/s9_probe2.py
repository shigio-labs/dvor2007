# Stage 9 probe 2: mesh section normals/materials (door face side, poster UV axes), wake anchor. Read-only.
import unreal, json, os, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
S.index("/Game/PostSovietWorld/Meshes")
res = {}
PML = unreal.ProceduralMeshLibrary
def sect(path):
    m = unreal.load_asset(path); out = []
    if not m: return "missing " + path
    n = m.get_num_sections(0)
    for i in range(n):
        try:
            r = PML.get_section_from_static_mesh(m, 0, i)
            v, tri, nor, uv, tan = r[0], r[1], r[2], r[3], r[4]
        except Exception as e:
            out.append({"i": i, "err": str(e)}); continue
        k = max(1, len(nor)); ax = [sum(q.x for q in nor) / k, sum(q.y for q in nor) / k, sum(q.z for q in nor) / k]
        # dominant faces: count normals by axis sign
        cnt = {}
        for q in nor:
            a = max((abs(q.x), "x+" if q.x > 0 else "x-"), (abs(q.y), "y+" if q.y > 0 else "y-"), (abs(q.z), "z+" if q.z > 0 else "z-"))[1]
            cnt[a] = cnt.get(a, 0) + 1
        # UV gradient: correlate u,v with x,y,z
        def corr(get):
            import math
            if len(v) < 3: return None
            xs = [get(p) for p in v]; mx = sum(xs) / len(xs)
            res_ = {}
            for nm, uu in (("u", [t.x for t in uv]), ("v", [t.y for t in uv])):
                mu = sum(uu) / len(uu); sxy = sum((a - mx) * (b - mu) for a, b in zip(xs, uu)); sxx = sum((a - mx) ** 2 for a in xs) or 1e-9
                res_[nm] = round(sxy / sxx, 5)
            return res_
        mat = m.get_material(m.get_material_index(unreal.Name("")) if False else i)
        out.append({"i": i, "mat": str(mat.get_name()) if mat else None, "verts": len(v), "avg_n": [round(c, 3) for c in ax], "faces": cnt,
                    "xr": [round(min(p.x for p in v), 1), round(max(p.x for p in v), 1)] if v else None,
                    "yr": [round(min(p.y for p in v), 1), round(max(p.y for p in v), 1)] if v else None,
                    "zr": [round(min(p.z for p in v), 1), round(max(p.z for p in v), 1)] if v else None,
                    "uv_dx": corr(lambda p: p.x), "uv_dy": corr(lambda p: p.y)})
    return out
for n in ("SM_Door02_Enterance", "SM_Door01_Bathroom", "SM_Door01_Doorway_Bathroom", "SM_Bed_Base", "SM_Blanket01"):
    res[n] = sect(S._IDX[n]) if n in S._IDX else "not indexed"
res["Plane"] = sect("/Engine/BasicShapes/Plane.Plane")
# actors of interest
want = ("DvorWakeCam",)
acts = []
for a in S.EAS.get_all_level_actors():
    l = a.get_actor_label(); tg = [str(t) for t in a.tags]
    if "DvorWakeCam" in tg or l.startswith(("Calendar", "Poster", "S7_Notice", "Sign_", "BusStop_", "StreetSign", "WallSign", "Price", "Debug_UV", "S8_N400", "S8_AptDoor", "AptDoorTrim", "Door_", "K_BathDoor", "Trim_Bath")):
        mats = []
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            mats.append([c.get_name(), str(c.static_mesh.get_name()) if c.static_mesh else None] + [str(x.get_name()) if x else None for x in c.get_materials()])
        r = a.get_actor_rotation(); s = a.get_actor_scale3d(); p = a.get_actor_location()
        acts.append({"l": l, "lv": a.get_level().get_outer().get_name(), "cls": a.get_class().get_name(), "loc": [round(p.x, 1), round(p.y, 1), round(p.z, 1)],
                     "rot": [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)], "sc": [round(s.x, 3), round(s.y, 3), round(s.z, 3)], "tags": tg, "mats": mats,
                     "parent": a.get_attach_parent_actor().get_actor_label() if a.get_attach_parent_actor() else None, "hid": a.is_hidden_ed() if hasattr(a, "is_hidden_ed") else None,
                     "hig": a.get_editor_property("hidden") if True else None})
res["actors"] = acts
json.dump(res, open(os.path.join(OUT, "probe2.json"), "w"), indent=1, default=str)
unreal.SystemLibrary.quit_editor()