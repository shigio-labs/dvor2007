# -*- coding: utf-8 -*-
"""s16k8_fixf inventory: every colliding primitive/ISM instance overlapping the door walk slot."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hits": [], "ism": [], "named": []}

def L(s):
    res["log"].append(s)
    U.log("DVOR_S16K8F " + s)

def alive(a):
    try:
        a.get_actor_location(); return True
    except Exception:
        return False

def lab(a):
    try:
        return a.get_actor_label() or ""
    except Exception:
        return "?"

# Walk-slot box around stuck point and door plane
# x 470-580, y -4530 to -4488, z 10-200
SX0, SX1 = 470.0, 580.0
SY0, SY1 = -4530.0, -4488.0
SZ0, SZ1 = 10.0, 200.0

def aabb_overlap(amin, amax, bmin, bmax):
    return (amin[0] <= bmax[0] and amax[0] >= bmin[0] and
            amin[1] <= bmax[1] and amax[1] >= bmin[1] and
            amin[2] <= bmax[2] and amax[2] >= bmin[2])

try:
    S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
except Exception as ex:
    L("load P %s" % ex)

actors = [a for a in S.EAS.get_all_level_actors() if alive(a)]
L("actors %d" % len(actors))

# dump named door-related current collision
for want in ("Door_Entrance","Door_Entrance_Skin_CCBY",
             "S16G_Door_podyezd_steel_intercom_0","S16G_Door_podyezd_steel_intercom_1",
             "Op_Lobby_Front_A","Op_Lobby_Front_B","Op_EntranceFrame_L","Op_EntranceFrame_R",
             "Op_EntranceFrame_T","Op_Entrance_Pad","S16K_PodProp_Mailbox"):
    for a in actors:
        if lab(a) != want:
            continue
        rec = {"name": want, "cls": a.get_class().get_name(), "loc": None, "hidden_game": None, "comps": []}
        try:
            v=a.get_actor_location(); rec["loc"]=[round(v.x,2),round(v.y,2),round(v.z,2)]
        except Exception:
            pass
        try:
            rec["hidden_game"] = bool(a.is_actor_hidden_in_game())
        except Exception:
            pass
        try:
            rec["hidden_ed"] = bool(a.is_hidden_ed())
        except Exception:
            pass
        for c in a.get_components_by_class(U.PrimitiveComponent):
            try:
                o,e = c.get_world_location(), c.bounds.box_extent if hasattr(c, "bounds") else None
                # origin/extent via get_actor or component
            except Exception:
                o=None
            col=None
            try: col=str(c.get_collision_enabled())
            except Exception: pass
            typ=None; prof=None
            try: typ=str(c.get_collision_object_type())
            except Exception: pass
            try: prof=str(c.get_collision_profile_name())
            except Exception: pass
            rec["comps"].append({"cn": c.get_name(), "cls": c.get_class().get_name(), "col": col, "type": typ, "prof": prof})
        res["named"].append(rec)
        L("NAMED %s" % rec)

slot_min = [SX0,SY0,SZ0]; slot_max=[SX1,SY1,SZ1]

for a in actors:
    n = lab(a)
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try:
            en = c.get_collision_enabled()
            if int(en) == 0:  # NO_COLLISION
                continue
        except Exception:
            continue
        # ISM instances
        is_ism = False
        try:
            if isinstance(c, U.InstancedStaticMeshComponent) or c.get_class().get_name() in ("InstancedStaticMeshComponent","HierarchicalInstancedStaticMeshComponent"):
                is_ism = True
        except Exception:
            pass
        if is_ism:
            try:
                cnt = int(c.get_instance_count())
            except Exception:
                cnt = 0
            mesh = None
            try:
                sm = c.get_editor_property("static_mesh")
                mesh = sm.get_name() if sm else None
            except Exception:
                pass
            # mesh local bounds
            lmin=lmax=None
            try:
                sm = c.get_editor_property("static_mesh")
                if sm:
                    b = sm.get_bounding_box()
                    lmin = [b.min.x,b.min.y,b.min.z]; lmax=[b.max.x,b.max.y,b.max.z]
            except Exception:
                pass
            for i in range(cnt):
                try:
                    t = c.get_instance_transform(i, True)
                    loc = t.translation
                    # approximate world AABB from mesh bounds * transform (ignore rotation tightness)
                    if lmin and lmax:
                        # transform 8 corners
                        xs=[]; ys=[]; zs=[]
                        for dx in (lmin[0], lmax[0]):
                            for dy in (lmin[1], lmax[1]):
                                for dz in (lmin[2], lmax[2]):
                                    p = t.transform_position(U.Vector(dx,dy,dz))
                                    xs.append(p.x); ys.append(p.y); zs.append(p.z)
                        amin=[min(xs),min(ys),min(zs)]; amax=[max(xs),max(ys),max(zs)]
                    else:
                        amin=[loc.x-50,loc.y-50,loc.z-50]; amax=[loc.x+50,loc.y+50,loc.z+50]
                    if aabb_overlap(amin,amax,slot_min,slot_max):
                        rec={"actor":n,"i":i,"mesh":mesh,"amin":[round(v,1) for v in amin],"amax":[round(v,1) for v in amax],
                             "loc":[round(loc.x,1),round(loc.y,1),round(loc.z,1)], "col":str(en)}
                        res["ism"].append(rec)
                        L("ISMHIT %s" % rec)
                except Exception as ex:
                    if i==0:
                        L("ism fail %s %s" % (n, ex))
            continue
        # regular primitive bounds
        try:
            o = a.get_actor_location() if False else None
            origin = c.bounds.origin
            ext = c.bounds.box_extent
            amin=[origin.x-ext.x, origin.y-ext.y, origin.z-ext.z]
            amax=[origin.x+ext.x, origin.y+ext.y, origin.z+ext.z]
        except Exception:
            try:
                v=a.get_actor_location(); e=a.get_actor_bounds(False)[1] if False else None
            except Exception:
                continue
            # fallback get_actor_bounds
            try:
                origin, ext = a.get_actor_bounds(False)
                amin=[origin.x-ext.x, origin.y-ext.y, origin.z-ext.z]
                amax=[origin.x+ext.x, origin.y+ext.y, origin.z+ext.z]
            except Exception:
                continue
        if aabb_overlap(amin,amax,slot_min,slot_max):
            rec={"actor":n,"cls":a.get_class().get_name(),"comp":c.get_name(),"ccls":c.get_class().get_name(),
                 "amin":[round(v,1) for v in amin],"amax":[round(v,1) for v in amax],
                 "col":str(en)}
            try:
                rec["type"]=str(c.get_collision_object_type())
                rec["prof"]=str(c.get_collision_profile_name())
            except Exception:
                pass
            # skip enormous world-spanning if extent > 2000 in both xy? still report but mark
            dx=amax[0]-amin[0]; dy=amax[1]-amin[1]; dz=amax[2]-amin[2]
            rec["size"]=[round(dx,1),round(dy,1),round(dz,1)]
            res["hits"].append(rec)
            if dx>4000 and dy>4000:
                L("HUGHIT %s %s" % (n, rec["size"]))
            else:
                L("HIT %s" % rec)

L("DONE named=%d hits=%d ism=%d" % (len(res["named"]), len(res["hits"]), len(res["ism"])))
path=os.path.join(OUT,"s16k8_fixf.json")
with open(path,"w",encoding="utf-8") as f:
    json.dump(res,f,ensure_ascii=False,indent=0,default=str)
L("wrote %s" % path)
