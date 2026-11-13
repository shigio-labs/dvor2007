# -*- coding: utf-8 -*-
"""s16h: stairwell/podyezd dressing — two-tone oil paint, peeling, graffiti decals,
mailboxes/panels when Meshy ready. List+review before any destroy. No bulk delete."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16H"
rnd=random.Random(77)
res={"log":[],"walls":[],"decals":[],"props":[],"replaced":[],"reviewed":[],"meshy":{},"materials":{}}
def L(s): res["log"].append(s); U.log("DVOR_S16H "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
# stairwell often on Flat or Courtyard entrance — try both
for lev in ["L_Courtyard","L_Flat"]:
    try: U.EditorLevelLibrary.set_current_level_by_name(lev)
    except Exception: pass

S.index("/Game/PostSovietWorld/Meshes","/Game/PostSovietWorld/Material","/Game/Dvor2007",
        "/Game/Dvor2007/ThirdParty/Meshy")

# discover two-tone / paint materials
paint_bot=[]; paint_top=[]; graffiti=[]; peel=[]
for name, bucket in [
    ("MI_WallOilBlue", paint_bot), ("MI_WallOilGreen", paint_bot), ("MI_PaintBlue", paint_bot),
    ("MI_WallGreen", paint_bot), ("MI_Col_Panel", paint_bot), ("MI_WallOutside01", paint_bot),
    ("MI_Whitewash", paint_top), ("MI_WallWhite", paint_top), ("MI_PlasterWhite", paint_top),
    ("MI_WallInside01", paint_top), ("MI_InteriorWall", paint_top),
    ("MI_Graffiti", graffiti), ("MI_FenceGraffiti", graffiti), ("MI_DecalGraffiti", graffiti),
    ("MI_PeelingPaint", peel), ("MI_PaintPeel", peel),
]:
    if name in S._IDX:
        bucket.append((name, U.load_asset(S._IDX[name])))
# fuzzy scan index
for k,v in list(S._IDX.items()):
    kl=k.lower()
    if "graffiti" in kl or "inscription" in kl or "decal_text" in kl:
        if not any(k==x[0] for x in graffiti):
            try: graffiti.append((k, U.load_asset(v)))
            except Exception: pass
    if "peel" in kl or "chip" in kl:
        if not any(k==x[0] for x in peel):
            try: peel.append((k, U.load_asset(v)))
            except Exception: pass
    if re.search(r"oil|paint.*blue|paint.*green|wall.*blue|wall.*green", kl) and "outside" not in kl:
        if not any(k==x[0] for x in paint_bot):
            try: paint_bot.append((k, U.load_asset(v)))
            except Exception: pass

res["materials"]={"bot":[x[0] for x in paint_bot[:8]],"top":[x[0] for x in paint_top[:8]],
                  "graffiti":[x[0] for x in graffiti[:12]],"peel":[x[0] for x in peel[:8]]}
L("mats bot=%d top=%d graf=%d peel=%d"%(len(paint_bot),len(paint_top),len(graffiti),len(peel)))

# Meshy podyezd props / decals on disk -> import if present
meshy_dir=r"D:\asset\meshy\podyezd_props"
decal_dir=r"D:\asset\decals\podyezd"
imported_props=[]; imported_decals=[]
def import_fbx_folder(folder, dest_path, kind):
    out=[]
    if not os.path.isdir(folder):
        L("missing "+folder); return out
    for root,_,files in os.walk(folder):
        for f in files:
            if not f.lower().endswith((".fbx",".obj",".png",".jpg",".tga")): continue
            src=os.path.join(root,f)
            base=os.path.splitext(f)[0]
            dest=dest_path.rstrip("/")+"/"+base
            try:
                if f.lower().endswith((".png",".jpg",".tga")):
                    task=U.AssetImportTask(); task.filename=src; task.destination_path=dest_path
                    task.destination_name=base; task.replace_existing=True; task.automated=True; task.save=True
                    U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                    out.append(base)
                else:
                    # mesh
                    task=U.AssetImportTask(); task.filename=src; task.destination_path=dest_path
                    task.destination_name="SM_"+base; task.replace_existing=True; task.automated=True; task.save=True
                    opts=U.FbxImportUI(); opts.import_mesh=True; opts.import_as_skeletal=False
                    opts.static_mesh_import_data.combine_meshes=True
                    opts.static_mesh_import_data.auto_generate_collision=True
                    opts.static_mesh_import_data.import_uniform_scale=1.0
                    task.options=opts
                    U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                    out.append("SM_"+base)
            except Exception as ex:
                L("import_fail %s %s"%(f,ex))
    return out

imported_props=import_fbx_folder(meshy_dir, "/Game/Dvor2007/ThirdParty/Meshy/Podyezd", "prop")
imported_decals=import_fbx_folder(decal_dir, "/Game/Dvor2007/Decals/Podyezd", "decal")
res["meshy"]={"props":imported_props,"decals":imported_decals}
L("meshy props=%d decals=%d"%(len(imported_props),len(imported_decals)))
S.index("/Game/Dvor2007/ThirdParty/Meshy","/Game/Dvor2007/Decals")

# List stairwell / entrance / podyezd wall actors for review
stair_re=re.compile(r"Stair|Podyezd|Entrance|Landing|Podjezd|Подъезд|Hall_Stairs|Staircase|WallPlain.*Inside|InteriorWall|S10_|LiftLobby|Подъез", re.I)
walls=[]
mailboxes=[]
panels=[]
radiators=[]
rails=[]
for a in S.EAS.get_all_level_actors():
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    mesh_names=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: mesh_names.append(c.static_mesh.get_name())
        except Exception: pass
    joined=lb+" "+" ".join(mesh_names)
    if re.search(r"Mailbox|Postbox|Ящик|MailBox", joined, re.I):
        mailboxes.append((a,lb,t,mesh_names)); res["reviewed"].append(["mailbox",lb,round(t.x),round(t.y),mesh_names[:2]])
    if re.search(r"Electric|Panel|Щит|ShieldBox|Fuse|Switchboard", joined, re.I):
        panels.append((a,lb,t,mesh_names)); res["reviewed"].append(["panel",lb,round(t.x),round(t.y),mesh_names[:2]])
    if re.search(r"Radiator|Battery|Отопи", joined, re.I):
        radiators.append((a,lb,t,mesh_names))
    if re.search(r"Handrail|Railing|Perila|StairRail", joined, re.I):
        rails.append((a,lb,t,mesh_names))
    if stair_re.search(joined) or (re.search(r"Wall|Stair", lb) and -500<=t.x<=1200 and -5200<=t.y<=-4200):
        walls.append((a,lb,t,mesh_names))

L("walls=%d mail=%d panels=%d rad=%d rails=%d"%(len(walls),len(mailboxes),len(panels),len(radiators),len(rails)))

# Apply two-tone: lower materials -> blue/green oil, upper -> whitewash when multi-slot
bot_mat=paint_bot[0][1] if paint_bot else None
top_mat=paint_top[0][1] if paint_top else None
for a,lb,t,mn in walls:
    comps=a.get_components_by_class(U.StaticMeshComponent)
    for c in comps:
        n=c.get_num_materials()
        for i in range(n):
            try:
                if n>=2:
                    if i==0 and bot_mat: c.set_material(i, bot_mat); res["walls"].append([lb,i,"bot"])
                    elif i>=1 and top_mat: c.set_material(i, top_mat); res["walls"].append([lb,i,"top"])
                else:
                    # single slot: alternate by actor hash
                    if bot_mat and (hash(lb)%3!=0):
                        c.set_material(0, bot_mat); res["walls"].append([lb,0,"bot_single"])
                    elif top_mat:
                        c.set_material(0, top_mat); res["walls"].append([lb,0,"top_single"])
            except Exception: pass
        # peeling: swap one slot occasionally
        if peel and (hash(lb)%5==0):
            try:
                c.set_material(min(1, n-1), peel[0][1]); res["walls"].append([lb,"peel"])
            except Exception: pass

# Place decals densely near entrance/landings — use DecalActor if graffiti MIs exist
# Floor numbers on each landing
plane=U.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
graf_mat=graffiti[0][1] if graffiti else (peel[0][1] if peel else None)

def place_decal_plane(name, loc, yaw, scale=(0.6,0.01,0.4)):
    if not plane or not graf_mat: return None
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(0,yaw,0))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path("Yard/Stage16H/PodyezdDecals")
    a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(scale[0],scale[1],scale[2]))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(plane); c.set_material(0, graf_mat)
            c.set_cast_shadow(False); c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    return a

# clear prior S16H decals only
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16H_PodDecal_") or lb.startswith("S16H_FloorNum_"):
        S.EAS.destroy_actor(a)

# entrance cluster + landings (approx Flat/stair coords from prior tp)
# Flat hallway around 560,-4790,770; stair/podyezd near entrance 470,-4508
spots=[]
# near entrance
for i in range(12):
    spots.append((470+rnd.uniform(-80,80), -4508+rnd.uniform(-40,40), 120+rnd.uniform(40,220), "ent"))
# landings every ~280z
for floor in range(1,6):
    z=100+floor*280
    spots.append((500, -4600, z+80, "land"))
    spots.append((540, -4550, z+40, "land"))
    # floor number
    fn=place_decal_plane("S16H_FloorNum_%d"%floor, (510, -4580, z+100), 90, (0.35,0.01,0.35))
    if fn: res["decals"].append(["floor",floor])
    for j in range(4):
        spots.append((480+rnd.uniform(-60,100), -4620+rnd.uniform(-50,50), z+rnd.uniform(20,180), "graf"))

for i,(x,y,z,kind) in enumerate(spots):
    d=place_decal_plane("S16H_PodDecal_%02d"%i, (x,y,z), 0 if kind!="ent" else 90)
    if d: res["decals"].append([kind, round(x), round(y), round(z)])

# Replace mailboxes/panels with Meshy if imported
def find_mesh(prefix_list):
    for k,v in S._IDX.items():
        for p in prefix_list:
            if p.lower() in k.lower() and k.startswith("SM_"):
                try: return U.load_asset(v)
                except Exception: pass
    return None

mbox_mesh=find_mesh(["mailbox","postbox","ящик"])
panel_mesh=find_mesh(["electrical","panel","щит","switchboard","fuse"])
for a,lb,t,mn in mailboxes:
    if not mbox_mesh: break
    # REVIEW then replace mesh in place — do not destroy functional without replacement
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            old=c.static_mesh.get_name() if c.static_mesh else "NONE"
            c.set_static_mesh(mbox_mesh)
            res["replaced"].append([lb,"mailbox",old,mbox_mesh.get_name()])
        except Exception as ex:
            L("mbox_fail "+str(ex))
for a,lb,t,mn in panels:
    if not panel_mesh: break
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            old=c.static_mesh.get_name() if c.static_mesh else "NONE"
            c.set_static_mesh(panel_mesh)
            res["replaced"].append([lb,"panel",old,panel_mesh.get_name()])
        except Exception as ex:
            L("panel_fail "+str(ex))

# If no mailboxes found but we have meshy meshes, spawn a row near entrance
if not mailboxes and mbox_mesh:
    for i in range(6):
        a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(430+i*35, -4490, 140), U.Rotator(0,90,0))
        if not a: continue
        a.set_actor_label("S16H_Mailbox_%02d"%i); a.set_folder_path("Yard/Stage16H/Podyezd")
        a.tags=[U.Name(TAG)]
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_static_mesh(mbox_mesh)
            except Exception: pass
        res["props"].append(["mailbox",i])
if not panels and panel_mesh:
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(400, -4480, 160), U.Rotator(0,90,0))
    if a:
        a.set_actor_label("S16H_ElecPanel_00"); a.set_folder_path("Yard/Stage16H/Podyezd")
        for c in a.get_components_by_class(U.StaticMeshComponent):
            try: c.set_static_mesh(panel_mesh)
            except Exception: pass
        res["props"].append(["panel",0])

L("walls_painted=%d decals=%d replaced=%d props=%d"%(len(res["walls"]),len(res["decals"]),len(res["replaced"]),len(res["props"])))
S.save()
open(os.path.join(OUT,"s16h_podyezd.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
L("DONE")
print("OK")
