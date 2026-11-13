# -*- coding: utf-8 -*-
"""s17b_fix3: restore Matiz Z (do not sit by huge AABB), un-rotate W124, hide Gaz3102 off-map, desk nudges, lime MI."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S

OUT = os.environ.get("DVOR_OUT", r"D:\dvor2007_work\auto")
res = {"log": [], "hidden": [], "moved": [], "lime": [], "saved": []}
EAL = U.EditorAssetLibrary
MEL = U.MaterialEditingLibrary
EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
AT = U.AssetToolsHelpers.get_asset_tools()
MAT_DEST = "/Game/Dvor2007/Materials/Meshy"
DESK_TOP = 754.0

def L(s):
    res["log"].append(s); U.log("DVOR_S17B3 " + s)

def lab(a):
    try: return a.get_actor_label() or "?"
    except Exception: return "?"

def alive(a):
    try: a.get_actor_location(); return True
    except Exception: return False

def dirty(a):
    try: a.modify()
    except Exception: pass
    try:
        pkg = a.get_outermost()
        if pkg:
            try: pkg.mark_package_dirty()
            except Exception:
                try: pkg.set_dirty_flag(True)
                except Exception: pass
    except Exception: pass

def setloc(a, x, y, z):
    dirty(a); a.set_actor_location(U.Vector(float(x), float(y), float(z)), False, True); dirty(a)

def setrot(a, pitch=0.0, yaw=0.0, roll=0.0):
    dirty(a); a.set_actor_rotation(U.Rotator(pitch=float(pitch), yaw=float(yaw), roll=float(roll)), True); dirty(a)

def bnds(a):
    return S.bounds(a)

def dump(a):
    loc=a.get_actor_location(); rot=a.get_actor_rotation(); b=bnds(a)
    hid=False
    try: hid=a.is_actor_hidden_in_game()
    except Exception: pass
    return {"name":lab(a),"loc":[round(loc.x,2),round(loc.y,2),round(loc.z,2)],
            "rot":[round(rot.pitch,2),round(rot.yaw,2),round(rot.roll,2)],
            "aabb":[round(v,2) for v in b],"hidden":hid}

def actors():
    return [a for a in (EAS.get_all_level_actors() or []) if alive(a)]

def first(name):
    for a in actors():
        if lab(a)==name: return a
    return None

def hide_far(a, reason, farx=-90000.0):
    dirty(a)
    a.set_actor_hidden_in_game(True)
    a.set_actor_enable_collision(False)
    for c in a.get_components_by_class(U.PrimitiveComponent):
        try:
            c.set_hidden_in_game(True, False)
            c.set_visibility(False, False)
            c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
        except Exception: pass
    try: a.set_is_temporarily_hidden_in_editor(True)
    except Exception: pass
    loc=a.get_actor_location()
    setloc(a, farx, loc.y, loc.z)
    dirty(a)
    res["hidden"].append([lab(a), reason])
    L("hide_far %s %s" % (reason, dump(a)))

def sit_mesh_z(a, target_z=0.0):
    """Sit using StaticMeshComponent bounds only (ignore camera/springarm)."""
    zmin=None; zmax=None
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            origin, ext = c.get_local_bounds() if hasattr(c, "get_local_bounds") else (None, None)
        except Exception:
            origin, ext = None, None
        try:
            mn, mx = c.get_component_bounds()
            # get_component_bounds may return origin, extent
        except Exception:
            mn=None
        try:
            box = c.bounds
            # FBoxSphereBounds origin + box_extent
            o=box.origin; e=box.box_extent
            lo=o.z-e.z; hi=o.z+e.z
            zmin = lo if zmin is None else min(zmin, lo)
            zmax = hi if zmax is None else max(zmax, hi)
        except Exception as ex:
            L("comp bounds %s %s" % (c.get_name(), ex))
    L("mesh-only zmin=%s zmax=%s actor=%s" % (zmin, zmax, dump(a)))
    if zmin is None:
        return
    # ignore insane extents (> 400 cm height or zmin < -200)
    if zmax is not None and (zmax-zmin) > 400:
        L("skip insane mesh aabb height %.1f" % (zmax-zmin)); return
    loc=a.get_actor_location()
    dz=float(target_z)-float(zmin)
    if abs(dz)>0.5:
        setloc(a, loc.x, loc.y, loc.z+dz)
        L("sit mesh %s dz=%.2f -> %s" % (lab(a), dz, dump(a)))

L("=== START s17b_fix3 ===")

# Matiz: restore Z=135 (pre-bad-sit), keep west heading and lane Y
matiz = first("S14_DrivableCar_Matiz") or first("S15_Car_Matiz")
if matiz:
    L("matiz before %s" % dump(matiz))
    setrot(matiz, pitch=0.0, yaw=180.0, roll=0.0)
    setloc(matiz, 2500.0, -3550.0, 135.0)
    sit_mesh_z(matiz, 0.0)
    L("matiz after %s" % dump(matiz))
    res["moved"].append(dump(matiz))
else:
    L("MATIZ NOT FOUND")

# W124: revert bad yaw-90 retry (it went onto the playground / lane)
w124 = first("S16G_Car_sedan_w124style")
if w124:
    L("w124 before %s" % dump(w124))
    setrot(w124, pitch=0.0, yaw=0.0, roll=0.0)
    loc=w124.get_actor_location()
    setloc(w124, -1300.0, -3280.0, loc.z)
    sit_mesh_z(w124, 0.0)
    # if mesh sit skipped, keep z from first good park (0)
    b=bnds(w124)
    if b[2] < -3450 or b[3] > -3170:
        # still bad, force z and yaw 0 without sit
        setrot(w124, pitch=0.0, yaw=0.0, roll=0.0)
        setloc(w124, -1300.0, -3280.0, 0.0)
    L("w124 after %s" % dump(w124))
    res["moved"].append(dump(w124))

# Gaz3102: hide and move far away (hide in fix2 did not stick)
for a in actors():
    n=lab(a)
    if n == "S15_Car_Gaz3102" or (re.search(r"Gaz3102|GAZ3102", n) and "S15" in n):
        hide_far(a, "S15 leftover was on playground / x=700 gap")

# desk micro-nudges
nudges = {
    "S16K_Mesh_Jewels": (788.0, -4588.0),
    "S16K_Mesh_Floppies": (748.0, -4524.0),
    "S16K_Mesh_CDs": (632.0, -4536.0),
}
for n,(x,y) in nudges.items():
    a=first(n)
    if not a: continue
    loc=a.get_actor_location()
    setloc(a, x, y, loc.z)
    # sit on desk using actor bounds (these are small props, AABB is fine)
    b=bnds(a); dz=DESK_TOP+0.5-b[4]
    if abs(dz)>0.3:
        loc=a.get_actor_location(); setloc(a, loc.x, loc.y, loc.z+dz)
    L("desk %s" % dump(a))
    res["moved"].append(dump(a))

# lime: find MI_Basket / any lime-ish MI and zero / dull the two goal meshes + hockey boards if unlit
def list_mi(substr):
    hits=[]
    try:
        for root in ("/Game/Dvor2007", "/Game"):
            try:
                for p in (EAL.list_assets(root, True, False) or []):
                    if substr.lower() in p.lower() and ("MI_" in p or "M_" in p or "Material" in p):
                        hits.append(p)
            except Exception: pass
    except Exception as ex:
        L("list_mi %s" % ex)
    return hits[:30]

for sub in ("MI_Basket", "Basket", "PlaygroundStuff", "Hockey"):
    hs=list_mi(sub)
    L("search %s -> %s" % (sub, hs[:12]))

dull = None
try:
    path=MAT_DEST+"/M_S17B_Backboard"
    if EAL.does_asset_exist(path):
        dull=EAL.load_asset(path)
except Exception: pass

for n in ("PG_Basket","S16_PG_Bars","S16_Hockey_Board_0","S16_Hockey_Board_1","S16_Hockey_Board_2"):
    a=first(n)
    if not a: continue
    L("lime actor %s" % dump(a))
    for c in a.get_components_by_class(U.MeshComponent):
        try:
            nslots=4
            try: nslots=int(c.get_num_materials() or 4)
            except Exception: pass
            for i in range(max(nslots,1)):
                try:
                    m=c.get_material(i)
                    if not m: continue
                    mn=m.get_name(); path=m.get_path_name()
                    L("  %s[%d] %s path=%s" % (n,i,mn,path))
                    # inspect vectors
                    for pname in ("EmissiveColor","BaseColor","Color","Tint","Base_Color"):
                        try:
                            v=MEL.get_material_instance_vector_parameter_value(m, pname)
                            L("    %s=%s" % (pname, v))
                            # if this looks lime/yellow-green and bright, zero emissive / darken
                            if pname=="EmissiveColor" or (hasattr(v,"g") and v.g>0.6 and v.r>0.4 and v.b<0.4):
                                try:
                                    MEL.set_material_instance_vector_parameter_value(m, pname, U.LinearColor(0.35,0.32,0.28,1) if pname!="EmissiveColor" else U.LinearColor(0,0,0,1))
                                    m.modify()
                                    try: EAL.save_asset(path.rsplit(".",1)[0])
                                    except Exception: pass
                                    L("    fixed %s on %s" % (pname, mn))
                                except Exception as ex:
                                    L("    set fail %s" % ex)
                        except Exception: pass
                    for sp in ("Emissive","EmissiveStrength","EmissiveIntensity"):
                        try:
                            val=MEL.get_material_instance_scalar_parameter_value(m, sp)
                            L("    scl %s=%s" % (sp,val))
                            if val and float(val)>0:
                                MEL.set_material_instance_scalar_parameter_value(m, sp, 0.0)
                                m.modify()
                                L("    zeroed %s" % sp)
                        except Exception: pass
                    # unlit / worldgrid / lime name -> replace
                    if dull and re.search(r"Unlit|Emissive|WorldGrid|BasicShape|Lime|DefaultMaterial", mn, re.I):
                        c.set_material(i, dull); dirty(a)
                        L("    replaced %s" % mn)
                except Exception as ex:
                    L("  slot fail %s" % ex)
        except Exception as ex:
            L("  mesh fail %s" % ex)

# confirm gaps / matiz / w124
for n in ("S16G_Car_sedan_w124style","S15_Car_VAZ2104","S15_Car_Gaz3102","S14_DrivableCar_Matiz","S15_Car_Uaz469"):
    a=first(n)
    if a: L("final %s" % dump(a))
    else: L("final missing %s" % n)

try:
    U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level()
    S.save()
    res["saved"].append("final")
    L("saved final")
except Exception as ex:
    L("save fail %s" % ex)
json.dump(res, open(os.path.join(OUT,"s17b_fix3.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
L("=== END s17b_fix3 ===")
