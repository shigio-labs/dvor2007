# -*- coding: utf-8 -*-
"""Force visible warm window glow cards on courtyard facades (synthetic grid). Emissive only."""
import unreal as U, os, sys, json, re, math, random
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; TAG="DVOR_STAGE16K"
MEL=U.MaterialEditingLibrary; EAL=U.EditorAssetLibrary; AT=U.AssetToolsHelpers.get_asset_tools()
rnd=random.Random(86)
res={"log":[],"glow":[]}
def L(s): res["log"].append(s); U.log("DVOR_S16K "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception: return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
S.index("/Game/Dvor2007","/Game/PostSovietWorld","/Engine/BasicShapes")

# remove prior glow cards
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if lb.startswith("S16I_WinGlow_") or lb.startswith("S16K_WinGlow_") or lb.startswith("S16I_Curtain_") or lb.startswith("S16I_BalGlow_"):
        S.EAS.destroy_actor(a)
# strip real win lights again
for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    if re.match(r"S16[GHI]_WinLight_|S16[GHI]_BalBulb_", lb):
        S.EAS.destroy_actor(a)

# load MIs
DEST="/Game/Dvor2007/Materials/Instances/Stage16I"
mi_warm=[]; mi_cool=None; mi_tv=None
for i in range(5):
    p=DEST+"/MI_S16I_WinWarm_%d"%i
    if EAL.does_asset_exist(p):
        mi_warm.append(U.load_asset(p))
if EAL.does_asset_exist(DEST+"/MI_S16I_WinCool"): mi_cool=U.load_asset(DEST+"/MI_S16I_WinCool")
if EAL.does_asset_exist(DEST+"/MI_S16I_WinTV"): mi_tv=U.load_asset(DEST+"/MI_S16I_WinTV")
if not mi_warm:
    parent=U.load_asset("/Game/Dvor2007/Materials/S13/M_S13_WindowGlow")
    for i,rgb in enumerate([(1,0.72,0.38),(1,0.78,0.48),(1,0.82,0.55),(1,0.85,0.62),(0.95,0.7,0.42)]):
        name="MI_S16I_WinWarm_%d"%i
        path=DEST+"/"+name
        if EAL.does_asset_exist(path):
            mi=U.load_asset(path)
        else:
            mi=AT.create_asset(name, DEST, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, parent)
        for vn in ("EmissiveColor","Color","Emissive"):
            try: MEL.set_material_instance_vector_parameter_value(mi, vn, U.LinearColor(rgb[0]*10,rgb[1]*10,rgb[2]*10,1))
            except Exception: pass
        for sn,val in (("EmissiveStrength",14.0),("EmissiveMask",1.0)):
            try: MEL.set_material_instance_scalar_parameter_value(mi, sn, val)
            except Exception: pass
        try: EAL.save_loaded_asset(mi)
        except Exception: pass
        mi_warm.append(mi)
L("mi=%d"%len(mi_warm))
plane=EAL.load_asset("/Engine/BasicShapes/Plane")

def spawn(name, loc, yaw, sx, sz, mat):
    a=S.EAS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(loc[0],loc[1],loc[2]), U.Rotator(0,yaw,0))
    if not a: return None
    a.set_actor_label(name); a.set_folder_path("Yard/Stage16K/WinGlow"); a.tags=[U.Name(TAG)]
    a.set_actor_scale3d(U.Vector(sx, 0.01, sz))
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            c.set_static_mesh(plane); c.set_cast_shadow(False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
            if mat: c.set_material(0, mat)
        except Exception: pass
    return a

# Fixed facade planes facing courtyard — opposite building roughly at y~-900..0 or blocks at known positions
# From shots: buildings surround yard; place grids on 4 sides
facades=[
    # (cx, cy, yaw_face_yard, width, floors, x_or_y_axis)
    # south-ish building facing +Y into yard (towards -2500 from more negative? yard center ~0,-2500)
    # Building behind playground often at y around -1000 with windows facing south (-Y or +Y)
    {"x0":-1800,"x1":2200,"y":-900,"z0":350,"floors":7,"dx":320,"yaw":180,"side":"N"},
    {"x0":-1800,"x1":2200,"y":-3900,"z0":350,"floors":7,"dx":320,"yaw":0,"side":"S"},
    {"x":-2800,"y0":-3600,"y1":-1400,"z0":350,"floors":7,"dy":300,"yaw":90,"side":"W"},
    {"x":2900,"y0":-3600,"y1":-1400,"z0":350,"floors":7,"dy":300,"yaw":-90,"side":"E"},
]

slots=[]
for f in facades:
    for fi in range(f["floors"]):
        z=f["z0"]+fi*280
        if "x0" in f:
            x=f["x0"]
            while x<=f["x1"]:
                slots.append((x, f["y"], z, f["yaw"]))
                x+=f["dx"]
        else:
            y=f["y0"]
            while y<=f["y1"]:
                slots.append((f["x"], y, z, f["yaw"]))
                y+=f["dy"]

rnd.shuffle(slots)
n=max(28, int(len(slots)*0.26))
lit=slots[:n]
L("slots=%d lit=%d"%(len(slots),n))

for i,(x,y,z,yaw) in enumerate(lit):
    # push slightly toward yard center
    cx,cy=0.0,-2500.0
    dx,dy=cx-x,cy-y; d=math.sqrt(dx*dx+dy*dy)+1e-3
    ix,iy=x+dx/d*25, y+dy/d*25
    if i%8==0 and mi_tv: mat=mi_tv
    elif i%6==0 and mi_cool: mat=mi_cool
    else: mat=mi_warm[i%len(mi_warm)]
    if spawn("S16K_WinGlow_%03d"%i, (ix,iy,z), yaw, 0.85, 0.65, mat):
        res["glow"].append([i,round(x),round(y),round(z)])

# 4 balcony glows
mi_bal=mi_warm[0]
for i,pos in enumerate([(-800,-1200,600),(1500,-1200,880),(-1200,-3600,600),(1800,-3600,880)]):
    spawn("S16K_BalGlow_%02d"%i, pos, 180 if pos[1]>-2000 else 0, 0.2, 0.2, mi_bal)

L("glow=%d"%len(res["glow"]))
S.save()
open(os.path.join(OUT,"s16k_glow_force.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
