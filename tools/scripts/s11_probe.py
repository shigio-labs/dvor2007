import unreal as U, json, os, sys, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
res={"actors":[],"lights":[],"tex":[],"mats":[],"packs":[]}
def mats(c):
    r=[]
    for i in range(c.get_num_materials()):
        m=c.get_material(i); r.append(m.get_path_name() if m else None)
    return r
for a in S.EAS.get_all_level_actors():
    try:
        lv=a.get_level().get_outer().get_name()
        if lv not in ("L_Courtyard","L_Dvor2007_P"): continue
        l=a.get_actor_label()
        if a.is_hidden_ed() or a.get_editor_property("hidden"): continue
        o=a.get_actor_location()
        for lc in a.get_components_by_class(U.LightComponent):
            res["lights"].append([l,lc.get_class().get_name(),round(lc.intensity,1),[round(o.x),round(o.y),round(o.z)]])
        cs=a.get_components_by_class(U.StaticMeshComponent)
        if not cs: continue
        o,e=a.get_actor_bounds(False)
        mn=cs[0].static_mesh.get_path_name() if cs[0].static_mesh else ""
        big = e.x*e.y>40000 or e.z>400
        car = re.search(r"car|vaz|lada|moskv|volga|zhig|vehic|uaz|gaz2|niva",l+mn,re.I)
        road= re.search(r"road|asph|ground|drive|walk|curb|puddle",l,re.I)
        if not(big or car or road): continue
        res["actors"].append({"l":l,"lv":lv,"k":"car" if car else ("road" if road else "big"),"b":[round(o.x-e.x),round(o.x+e.x),round(o.y-e.y),round(o.y+e.y),round(o.z-e.z),round(o.z+e.z)],
          "c":[[c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None,mats(c)] for c in cs[:5]],"n":len(cs)})
    except Exception as ex:
        U.log_warning("DVOR_S11P_ERR %s"%ex)
allA=S.AR.get_assets_by_path("/Game",True)
for a in allA:
    cl=str(a.asset_class_path.asset_name); p=str(a.package_name)
    if cl=="Texture2D" and re.search(r"concrete|panel|facade|plaster|wall|brick|stain|grime|leak|dirt|window|glass|balcon|car|vaz|paint|rust|asph|road|leaf|leaves|paper",p,re.I): res["tex"].append(p)
    if cl in("Material","MaterialInstanceConstant") and re.search(r"concrete|panel|facade|plaster|wall|window|glass|balcon|car|vaz|paint|body|asph|road|wet",p,re.I): res["mats"].append(p)
res["packs"]=sorted(set("/".join(str(a.package_name).split("/")[:4]) for a in allA))
json.dump(res,open(os.path.join(OUT,"s11probe.json"),"w"),indent=0,ensure_ascii=False)
U.log("DVOR_S11P a=%d l=%d t=%d m=%d"%(len(res["actors"]),len(res["lights"]),len(res["tex"]),len(res["mats"])))
U.SystemLibrary.quit_editor()
