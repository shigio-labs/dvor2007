# -*- coding: utf-8 -*-
"""Facade unify: take mat from healthy WallPlain02 neighbors, never clock/inside."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
res={"log":[],"donors":[],"fixed":[],"mats_seen":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16F "+s)

def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

def get_mats(a):
    out=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            m=c.get_material(i)
            out.append((c,i, m.get_name() if m else "NONE", m))
    return out

# collect donor materials from WallPlain02 that look like outside panel
donors=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if "WallPlain02" not in lb and "WallBalcony02" not in lb and "WallWindow" not in lb:
        continue
    for c,i,mn,m in get_mats(a):
        res["mats_seen"][mn]=res["mats_seen"].get(mn,0)+1
        if m and re.search(r"Outside|Panel|Concrete|Plaster|Facade|Plain02", mn, re.I) and not re.search(r"clock|inside|glass|window", mn, re.I):
            donors.append((mn,m,lb))

# pick most common donor mat name
from collections import Counter
cnt=Counter(d[0] for d in donors)
L("donor_kinds=%s"%cnt.most_common(8))
panel=None; panel_name=None
if cnt:
    panel_name=cnt.most_common(1)[0][0]
    for mn,m,lb in donors:
        if mn==panel_name:
            panel=m; break
L("panel=%s"%panel_name)

# also search asset registry hard
if panel is None or (panel_name and "Inside" in panel_name):
    ar=U.AssetRegistryHelpers.get_asset_registry()
    for path in ["/Game/PostSovietWorld","/Game/Dvor2007"]:
        for aasset in ar.get_assets_by_path(path, True):
            n=str(aasset.asset_name)
            if re.search(r"WallPlain02.*Outside|MI_WallPlain02_WallOutside", n, re.I):
                panel=U.load_asset(str(aasset.package_name))
                panel_name=n; L("registry_hit="+n); break
        if panel and panel_name and "Outside" in panel_name: break

bad_re=re.compile(r"clock|WallInside|CanopyConcrete|FauxStone|NONE|Plain01_WallOutside", re.I)
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if not re.search(r"WallPlain|Block_.*P_|Entrance|Facade|WallPanel", lb): continue
    t=a.get_actor_location()
    for c,i,mn,m in get_mats(a):
        if panel and bad_re.search(mn):
            try:
                c.set_material(i, panel)
                res["fixed"].append([lb, mn, panel_name, round(t.x), round(t.y)])
            except Exception as ex:
                L("fail %s %s"%(lb,ex))

S.save()
open(os.path.join(OUT,"s16f_facade2.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE fixed=%d panel=%s"%(len(res["fixed"]), panel_name))
print("OK")
