import unreal as U, os, sys, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); W=U.EditorLevelLibrary.get_editor_world(); U.EditorLevelLibrary.set_current_level_by_name("L_Courtyard")
T=U.Name("DVOR_STAGE11")
acts={a.get_actor_label():a for a in S.EAS.get_all_level_actors()}
for l in []:
    if l in acts: S.EAS.destroy_actor(acts[l])
others=[]
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if a.get_level().get_outer().get_name()!="L_Courtyard" or T in a.tags: continue
    if re.match(r"(Block_|S9_Block_|Tower_|Ground|Lawn|Rain|S7_Rain|Puddle|Leaf|Curb|EXPO|PPV|Sky|Fog|Street_)",l) or a.get_editor_property("hidden"): continue
    if isinstance(a,(U.Volume,U.DecalActor,U.Light)) or not a.get_components_by_class(U.StaticMeshComponent): continue
    o,e=a.get_actor_bounds(False)
    if e.x>3000 or e.y>3000: continue
    others.append((l,o,e))
def free(c,ext,m=30):
    for l,o,e in others:
        if abs(c[0]-o.x)<ext[0]+e.x+m and abs(c[1]-o.y)<ext[1]+e.y+m and abs(c[2]-o.z)<ext[2]+e.z: return l
    return None
# relocate
moved=[]
cands=[x for x in range(-3300,3700,70) if all(abs(x-en)>300 for en in (-2000,2000))]
want=["4","10"]
gi=[a for a in S.EAS.get_all_level_actors() if a.get_actor_label().startswith(("Rain","S7_Rain","PPV","Sky"))]+[a for a in S.EAS.get_all_level_actors() if T in a.tags]
def ground(x,y):
    t=U.SystemLibrary.line_trace_single(W,U.Vector(x,y,300),U.Vector(x,y,-200),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,gi,U.DrawDebugTrace.NONE,True).to_tuple()
    return (t[5].z,t[9].get_actor_label()) if t[0] else (None,None)
for i in range(len(cands)-1):
    x0,x1=cands[i],cands[i]+140
    ok=True; gzs=[]
    for x,y in ((x0,-300),(x1,-270)):
        gz,gl=ground(x,y)
        if gz is None or not gl.startswith("Lawn") or free((x,y,gz+10),(33,33,12),40): ok=False; break
        gzs.append(gz)
    if ok:
        for k,(x,y) in enumerate(((x0,-300),(x1,-270))):
            for pre in ("S11_TyrePlanter_","S11_TyreSoil_"):
                a=acts[pre+want[k]]; p=a.get_actor_location(); a.set_actor_location(U.Vector(x,y,p.z),False,False)
        moved=[x0,x1]; break
U.log("DVOR_S11F2 tyres moved to %s"%moved)
a=acts.get("S11_TyrePlanter_11"); o,e=a.get_actor_bounds(False); U.log("DVOR_S11F2 t11 free=%s"%free((o.x,o.y,o.z),(e.x,e.y,e.z),5))
S.save(); U.SystemLibrary.quit_editor()

