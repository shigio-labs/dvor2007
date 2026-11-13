# -*- coding: utf-8 -*-
"""QA fix2: hide leftover mid-yard cone/sphere bushes and default BasicShapes in the yard.
Do not touch flat props. Hide-only, no mesh swaps."""
import unreal as U, os, sys, json, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]
res={"log":[],"hidden":[]}
def L(s):
    res["log"].append(s); U.log("DVOR_S16KQ2 "+s)
def alive(a):
    try:
        if a is None: return False
        a.get_actor_location(); return True
    except Exception:
        return False

S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")

def hide(a, reason):
    lb=a.get_actor_label() or ""; t=a.get_actor_location()
    try:
        a.set_actor_hidden_in_game(True)
        try: a.set_actor_enable_collision(False)
        except Exception: pass
        try: a.set_is_temporarily_hidden_in_editor(True)
        except Exception: pass
        res["hidden"].append([reason, lb, round(t.x), round(t.y), round(t.z)])
    except Exception as ex:
        L("hide "+lb+" "+str(ex))

for a in list(S.EAS.get_all_level_actors()):
    if not alive(a): continue
    lb=a.get_actor_label() or ""
    t=a.get_actor_location()
    in_yard = (-4500<=t.x<=4500 and -5000<=t.y<=800 and t.z<600)
    if not in_yard: continue
    # our placeholder bushes/trunks
    if lb.startswith("S16K_Bush_") or lb.startswith("S16K_Trunk_"):
        hide(a, "yard_placeholder_bush"); continue
    meshes=[]
    mats=[]
    for c in a.get_components_by_class(U.StaticMeshComponent):
        try:
            if c.static_mesh: meshes.append(c.static_mesh.get_name())
            for i in range(c.get_num_materials()):
                m=c.get_material(i); mats.append(m.get_name() if m else "NONE")
        except Exception: pass
    joined=" ".join(meshes)
    # engine basic shapes sitting in the yard (black blobs)
    if re.search(r"^(Cone|Sphere|Cylinder|Cube)$", joined) or re.search(r"/Engine/BasicShapes/(Cone|Sphere|Cylinder)", joined):
        if not re.search(r"Light|Lamp|Puddle|Bench|Bin|Car|Door|Window|Street", lb, re.I):
            hide(a, "yard_basicshape"); continue
    # default/untextured large placeholders
    if any(m in ("NONE","WorldGridMaterial","DefaultMaterial") for m in mats) and re.search(r"Cone|Sphere|Cube|Placeholder|TEMP|Proxy|Wire", joined+" "+lb, re.I):
        hide(a, "yard_untextured_shape")

L("hidden=%d"%len(res["hidden"]))
S.save()
open(os.path.join(OUT,"s16k_qa_fix2.json"),"w",encoding="utf-8").write(json.dumps(res,ensure_ascii=False,indent=2))
print("OK")
