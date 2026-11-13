# -*- coding: utf-8 -*-
"""QA fix1: unhide over-matched mailboxes/panels; keep 1-2 podyezd props;
scale down double-imported Blender meshes (extent>200 -> *0.01). No component mesh swaps."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
res={"log":[],"unhidden":[],"destroyed":[],"scaled":[],"spawned":[]}
def L(s):
    res["log"].append(s); U.log("DVOR_S16KQ1 "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")

# load hide list from last place
hidden_labels={"replaced_mailbox":[],"replaced_panel":[]}
jp=r"D:\dvor2007_work\auto\ed_s16k_place2_20261110_060719\s16k_meshy_place.json"
try:
    data=json.load(open(jp,encoding="utf-8"))
    for h in data.get("hidden") or []:
        if isinstance(h,list) and len(h)>=2 and h[0] in hidden_labels:
            hidden_labels[h[0]].append(h[1])
except Exception as ex:
    L("json "+str(ex))
L("to_unhide mbox=%d pan=%d"%(len(hidden_labels["replaced_mailbox"]),len(hidden_labels["replaced_panel"])))

# process both levels
def extent_of(a):
    try:
        for c in a.get_components_by_class(U.StaticMeshComponent):
            sm=c.static_mesh
            if not sm: continue
            b=sm.get_bounding_box(); e=b.max-b.min
            return max(abs(e.x),abs(e.y),abs(e.z)), sm.get_name()
    except Exception:
        pass
    return 0.0, ""

for lev in ("L_Flat","L_Courtyard"):
    try: U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception: continue
    # unhide over-matched
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if lb in hidden_labels["replaced_mailbox"] or lb in hidden_labels["replaced_panel"]:
            try:
                a.set_actor_hidden_in_game(False)
                try: a.set_actor_enable_collision(True)
                except Exception: pass
                try: a.set_is_temporarily_hidden_in_editor(False)
                except Exception: pass
                res["unhidden"].append([lev,lb])
            except Exception as ex:
                L("unhide "+lb+" "+str(ex))
    # destroy mass pod props we spawned
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if lb.startswith("S16K_PodProp_Mailbox") or lb.startswith("S16K_PodProp_EPanel") or lb.startswith("S16K_PodProp_Meter"):
            try:
                S.EAS.destroy_actor(a); res["destroyed"].append([lev,lb])
            except Exception as ex:
                L("dest "+lb+" "+str(ex))
    # scale down oversized S16K meshes (double-cm FBX)
    for a in list(S.EAS.get_all_level_actors()):
        if not alive(a): continue
        lb=a.get_actor_label() or ""
        if not (lb.startswith("S16K_Mesh_") or lb.startswith("S16K_Cornice_") or lb.startswith("S16K_Skirting_") or lb.startswith("S16K_Poster_")):
            continue
        ext,mn=extent_of(a)
        if ext>200:
            s=a.get_actor_scale3d()
            # if already tiny, skip
            if max(abs(s.x),abs(s.y),abs(s.z))<=0.05:
                continue
            f=0.01
            a.set_actor_scale3d(U.Vector(s.x*f, s.y*f, s.z*f))
            res["scaled"].append([lev,lb,mn,round(ext,1),f])

L("unhidden=%d destroyed=%d scaled=%d"%(len(res["unhidden"]),len(res["destroyed"]),len(res["scaled"])))

# spawn ONLY two podyezd props at entrance (courtyard + flat if needed)
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
def load_sm(dest, needle):
    EAL=U.EditorAssetLibrary
    if not EAL.does_directory_exist(dest):
        return None
    best=None; best_e=0
    for p in EAL.list_assets(dest, True, False):
        if needle.lower() not in p.lower(): continue
        a=EAL.load_asset(p)
        if isinstance(a, U.StaticMesh):
            try:
                b=a.get_bounding_box(); e=b.max-b.min
                ext=max(abs(e.x),abs(e.y),abs(e.z))
            except Exception:
                ext=1
            if ext>best_e:
                best,best_e=a,ext
    return best, best_e if best else (None,0)

mbox,me=load_sm("/Game/Dvor2007/ThirdParty/Meshy/Podyezd","mailbox_grey_3x4")
pan,pe=load_sm("/Game/Dvor2007/ThirdParty/Meshy/Podyezd","epanel_grey_conduits")
# these are meshy glb, should be ~cm already (extent ~80)
def spawn(level, name, mesh, loc, yaw, ext):
    if not mesh: return
    try: U.EditorLevelLibrary.set_current_level_by_name(level)
    except Exception: return
    sc=0.01 if ext>200 else 1.0
    a=S.EAS.spawn_actor_from_object(mesh, U.Vector(*loc), U.Rotator(0,yaw,0))
    if not a: return
    a.set_actor_label(name); a.set_folder_path("Yard/Stage16K/Podyezd"); a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(sc,sc,sc))
    res["spawned"].append([name,loc,sc,round(ext,1)])

# hide the ORIGINAL mailbox bank if we can find a clearly named one, then place meshy on that wall
# Do not hide-all. Place meshy next to known entrance without replacing everything.
spawn("L_Courtyard","S16K_PodProp_Mailbox", mbox, (470,-4490,110), 180, me or 0)
spawn("L_Courtyard","S16K_PodProp_EPanel", pan, (400,-4490,110), 180, pe or 0)

S.save()
open(os.path.join(OUT,"s16k_qa_fix1.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE unhidden=%d dest=%d scaled=%d spawned=%d"%(len(res["unhidden"]),len(res["destroyed"]),len(res["scaled"]),len(res["spawned"])))
print("OK")
