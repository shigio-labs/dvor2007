# Stage10 read-only probe (map actors/meshes only; no save).
import unreal as U, json, os, sys, math
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT=os.environ["DVOR_OUT"]; res={}
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
W=U.EditorLevelLibrary.get_editor_world()
acts=list(S.EAS.get_all_level_actors())
def info(a):
    o,e=a.get_actor_bounds(False); m=None
    c=a.get_component_by_class(U.StaticMeshComponent)
    if c and c.static_mesh: m=c.static_mesh.get_name()
    l=a.get_actor_location(); r=a.get_actor_rotation(); s=a.get_actor_scale3d()
    return {"l":a.get_actor_label(),"cls":a.get_class().get_name(),"lvl":a.get_level().get_outer().get_name(),"mesh":m,
     "loc":[round(l.x,1),round(l.y,1),round(l.z,1)],"rot":[round(r.pitch,1),round(r.yaw,1),round(r.roll,1)],"sc":[round(s.x,3),round(s.y,3),round(s.z,3)],
     "b":[round(o.x-e.x,1),round(o.x+e.x,1),round(o.y-e.y,1),round(o.y+e.y,1),round(o.z-e.z,1),round(o.z+e.z,1)],"hid":a.is_hidden_ed() or a.get_editor_property("hidden")}
import re
pat=re.compile(r"Fridge|Refrig|Curtain|Cornis|Cornice|Switch|Tub|Bath_|Window|Win|Magnit",re.I)
res["named"]=[info(a) for a in acts if pat.search(a.get_actor_label())]
# stair region actors
st=[]
for a in acts:
    o,e=a.get_actor_bounds(False)
    if 380<o.x<820 and -5640<o.y<-4950 and e.x<260 and e.y<300 and a.get_component_by_class(U.StaticMeshComponent):
        st.append(info(a))
res["stair"]=st
# mesh vertex distributions
PML=U.ProceduralMeshLibrary
S.index("/Game/PostSovietWorld/Meshes")
def verts(path):
    m=U.load_asset(path); out=[]
    for i in range(m.get_num_sections(0)):
        r=PML.get_section_from_static_mesh(m,0,i); out+= [(p.x,p.y,p.z) for p in r[0]]
    return m,out
vm={}
for n,p in [("SM_Bathtub01",S._IDX.get("SM_Bathtub01")),("Refrigerator01","/Game/SovietKitchen/Meshes/Objects/Refrigerator01"),("Switcher01","/Game/SovietKitchen/Meshes/Objects/Switcher01"),
            ("Curtain01_left","/Game/SovietKitchen/Meshes/Objects/Curtain01_left"),("Curtain01_right","/Game/SovietKitchen/Meshes/Objects/Curtain01_right"),("SM_Door02_Enterance_Doorway",S._IDX.get("SM_Door02_Enterance_Doorway")),("SM_Door02_Enterance",S._IDX.get("SM_Door02_Enterance")),("SM_Namber_01",S._IDX.get("SM_Namber_01"))]:
    try:
        m,v=verts(p); bb=m.get_bounding_box()
        d={"bb":[round(bb.min.x,1),round(bb.max.x,1),round(bb.min.y,1),round(bb.max.y,1),round(bb.min.z,1),round(bb.max.z,1)],"n":len(v),"sections":m.get_num_sections(0),
           "mats":[str(sm.material_slot_name) for sm in m.static_materials]}
        if n=="SM_Bathtub01":
            hi=[q for q in v if q[2]>95]; 
            if hi: d["hi"]=[round(min(q[0] for q in hi),1),round(max(q[0] for q in hi),1),round(min(q[1] for q in hi),1),round(max(q[1] for q in hi),1),round(min(q[2] for q in hi),1),round(max(q[2] for q in hi),1),len(hi)]
            # histogram of z bands with xy extents
            bands={}
            for q in v:
                k=int(q[2]//20)*20; b=bands.setdefault(k,[1e9,-1e9,1e9,-1e9,0]); b[0]=min(b[0],q[0]);b[1]=max(b[1],q[0]);b[2]=min(b[2],q[1]);b[3]=max(b[3],q[1]);b[4]+=1
            d["bands"]={k:[round(x,1) for x in b] for k,b in sorted(bands.items())}
        if n=="Refrigerator01":
            xs=sorted(set(round(q[0]) for q in v)); d["xvals"]=xs[:10]+xs[-10:]
            hx={}
            for q in v: hx[round(q[0])]=hx.get(round(q[0]),0)+1
            d["xhist"]=sorted(hx.items())
        vm[n]=d
    except Exception as ex: vm[n]={"err":str(ex)}
res["mesh"]=vm
# traces
def tr(a,b):
    h=U.SystemLibrary.line_trace_single(W,U.Vector(*a),U.Vector(*b),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],U.DrawDebugTrace.NONE,True)
    if not h: return None
    t=h.to_tuple(); act=next((v for v in t if isinstance(v,U.Actor)),None); loc=next((v for v in t if isinstance(v,U.Vector)),None)
    nrm=[v for v in t if isinstance(v,U.Vector)]
    return {"actor":act.get_actor_label() if act else None,"pts":[[round(p.x,1),round(p.y,1),round(p.z,1)] for p in nrm[:4]]}
T={}
for z in (120,400,680):
    T["N%d_W"%z]=tr((600,-5176,z+120),(300,-5176,z+120)); T["N%d_E"%z]=tr((600,-5176,z+120),(900,-5176,z+120)); T["N%d_N"%z]=tr((600,-5176,z+120),(600,-5000,z+120))
    T["N%d_Wlow"%z]=tr((600,-5146,z+40),(300,-5146,z+40)); T["N%d_Elow"%z]=tr((600,-5146,z+40),(900,-5146,z+40))
for nm,p in [("room",(600,-4850,820)),("hall",(820,-5000,820)),("bath",(992,-5000,820)),("desk",(725,-4600,780))]:
    T["sw_"+nm+"_negY"]=tr(p,(p[0],p[1]-200,p[2])); T["sw_"+nm+"_posY"]=tr(p,(p[0],p[1]+200,p[2])); T["sw_"+nm+"_negX"]=tr(p,(p[0]-200,p[1],p[2])); T["sw_"+nm+"_posX"]=tr(p,(p[0]+200,p[1],p[2]))
T["entr_wall"]=tr((640,-4300,150),(640,-4700,150))
res["traces"]=T
json.dump(res,open(os.path.join(OUT,"probe10.json"),"w"),indent=1,ensure_ascii=False,default=str)
U.log("DVOR_PROBE10_DONE named=%d stair=%d"%(len(res["named"]),len(st)))
U.SystemLibrary.quit_editor()
