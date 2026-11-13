# Stage13: rebuild far blocks + tower facades with PostSovietWorld modules (same method as Stage12 near blocks).
import unreal as U, json, os, re, math, random, collections
OUT=os.environ['DVOR_OUT']; R={'faces':{},'removed_old':0,'kept_old':0,'new':collections.Counter(),'cores':[],'warn':[]}
def W(s): R['warn'].append(s); U.log('DVOR_S13F WARN '+s)
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem); LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
LES.set_current_level_by_name('L_Courtyard')
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
from dvor import materials as M
AR=U.AssetRegistryHelpers.get_asset_registry()
PIDX={str(d.asset_name):str(d.package_name) for d in AR.get_assets_by_path('/Game/PostSovietWorld',True)}
def PM(n): return U.load_asset(PIDX[n])
acts=list(E.get_all_level_actors()); by={a.get_actor_label():a for a in acts}
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube'); TAG=U.Name('DVOR_STAGE13')
def V(*p): return U.Vector(*p)
def bounds(a):
    o,e=a.get_actor_bounds(False); return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
pref=set()
for a in acts:
    m=re.match(r'^(.+?)_P_(W1|W2|BD|BL|PL|ST)_\d+_(D|L\d)$',a.get_actor_label())
    if m and m.group(1).startswith(('Block_Far','Tower_')): pref.add(m.group(1))
R['blocks']=sorted(pref)
allcores=collections.defaultdict(list)
for a in acts:
    l=a.get_actor_label(); mm=re.match(r'^(.+?)_Core',l)
    if mm and isinstance(a,U.StaticMeshActor) and not l.endswith('_S12Attic') and not l.startswith('S9_Bath'): allcores[mm.group(1)].append(a)
cores={p:allcores[p] for p in pref}
core_boxes={p:[bounds(c) for c in cs] for p,cs in allcores.items()}
def inside_other(p,x,y,z):
    for q,bs in core_boxes.items():
        if q==p: continue
        for b in bs:
            if b[0]<x<b[1] and b[2]<y<b[3] and b[4]<z<b[5]: return True
    return False
def plane_rects(actor):
    out=[]
    for c in actor.get_components_by_class(U.InstancedStaticMeshComponent):
        m=c.get_editor_property('static_mesh')
        if not m or m.get_name()!='Plane': continue
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True); n=t.rotation.rotate_vector(V(0,0,1)); ax=t.rotation.rotate_vector(V(1,0,0))
            s=t.scale3d; loc=t.translation; nk=(round(n.x),round(n.y),round(n.z))
            if nk[2]!=0: continue
            wx=abs(s.x)*100; wy=abs(s.y)*100
            h,w=(wx,wy) if abs(ax.z)>0.9 else (wy,wx)
            u=loc.y if nk[0]!=0 else loc.x; pc=loc.x if nk[0]!=0 else loc.y
            out.append({'c':c,'i':i,'n':nk,'pc':pc,'u':u,'w':w,'z':loc.z,'h':h})
    return out
doors=[]
for p in pref:
    a=by.get(p+'_Door')
    if a:
        for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
            for i in range(c.get_instance_count()): doors.append((p,c.get_instance_transform(i,True).translation))
VAR={}
for p in pref: VAR[p]='01' if ('Far_1' in p or 'Far_3' in p) else '02'
MESH={}
for n in ['SM_WallWindowWide01','SM_WallWindowWide02','SM_WallWindowNarrow01','SM_WallWindowNarrow02','SM_WallBalcony01','SM_WallBalcony02','SM_WallPlain01','SM_WallPlain02',
          'SM_WallPlainHalf01','SM_WallPlainHalf02','SM_WindowWide01_Glass','SM_WindowNarrow01_Glass','SM_BalconyDoorWindow01_Glass']+['SM_Balcony01_Var0%d'%i for i in range(1,8)]+['SM_Balcony02_Var0%d'%i for i in range(1,7)]:
    MESH[n]=PM(n)
THK={n:MESH[n].get_bounding_box().max.y for n in MESH if n.startswith('SM_Wall')}
SIDES=PM('MI_WallOutsidePoundedAsphalt')
ROOM0=M.color_mi('MI_S12_RoomDark',(0.018,0.018,0.02),0.9,wet=0)
SDS=U.get_engine_subsystem(U.SubobjectDataSubsystem)
def ism(label,mesh,xf,mat=None,col=False,shadow=True,slot_over=None):
    if not xf: return None
    host=E.spawn_actor_from_class(U.Actor,V(0,0,0),U.Rotator())
    hs=SDS.k2_gather_subobject_data_for_instance(host)
    nh,fail=SDS.add_new_subobject(U.AddNewSubobjectParams(parent_handle=hs[0],new_class=U.InstancedStaticMeshComponent,blueprint_context=None))
    c=U.SubobjectDataBlueprintFunctionLibrary.get_associated_object(U.SubobjectDataBlueprintFunctionLibrary.get_data(nh))
    c.set_static_mesh(mesh)
    if mat: c.set_material(0,mat)
    if slot_over:
        for si,mt in slot_over: c.set_material(si,mt)
    c.set_collision_profile_name('BlockAll' if col else 'NoCollision'); c.set_cast_shadow(shadow)
    c.add_instances(xf,False,True)
    host.set_actor_label(label); host.set_folder_path('Stage13/FarFacades'); host.tags=[TAG]
    R['new'][mesh.get_name()]+=len(xf)
    return host
YAW={(0,1):0.0,(0,-1):180.0,(1,0):-90.0,(-1,0):90.0}
def xf(o,yaw,s): return U.Transform(V(*o),U.Rotator(roll=0,pitch=0,yaw=yaw),V(*s))
rng=random.Random(1307)
removals=collections.defaultdict(list)
build=collections.defaultdict(lambda:collections.defaultdict(list))
rebuilt_faces=collections.defaultdict(list)
colstate={}
for p in sorted(pref):
    for a in [a for a in acts if a.get_actor_label().startswith(p+'_P_')]:
        typ=a.get_actor_label()[len(p)+3:].split('_')[0]
        for r in plane_rects(a):
            n=r['n'];N=(n[0],n[1]);u0=r['u']-r['w']/2;u1=r['u']+r['w']/2;z0=r['z']-r['h']/2
            px,py=(r['pc'],r['u']) if n[0]!=0 else (r['u'],r['pc'])
            if z0<330 and any(q==p and abs((d.x-px) if n[0]!=0 else (d.y-py))<160 and abs((d.y if n[0]!=0 else d.x)-r['u'])<r['w']/2+70 for q,d in doors):
                R['kept_old']+=1; continue
            if inside_other(p,px+n[0]*10,py+n[1]*10,r['z']): removals[r['c']].append(r['i']); continue
            removals[r['c']].append(r['i'])
            rebuilt_faces[p].append((n,r['pc'],u0,u1,z0,z0+r['h']))
            v=VAR[p]; yaw=YAW[N]; sx=r['w']/300.0
            def wall(name,sz):
                th=THK[name]; o=(px-N[0]*th,py-N[1]*th,z0); build[p][name].append(xf(o,yaw,(sx,1,sz))); return o
            if typ=='PL': wall('SM_WallPlainHalf'+v,r['h']/140.0)
            elif typ=='BL': wall('SM_WallPlain'+v,r['h']/280.0)
            else:
                sz=r['h']/280.0
                if typ=='BD' and z0>=380: wn='SM_WallBalcony'+v; ins='SM_BalconyDoorWindow01_Glass'; bw,bz0,bz1=180,0,240
                elif typ=='ST': wn='SM_WallWindowNarrow'+v; ins='SM_WindowNarrow01_Glass'; bw,bz0,bz1=140,100,240
                else: wn='SM_WallWindowWide'+v; ins='SM_WindowWide01_Glass'; bw,bz0,bz1=180,100,240
                o=wall(wn,sz); th=THK[wn]
                zi=0 if ins.startswith('SM_Balcony') else 100*sz
                dt=th-32.0
                build[p][ins].append(xf((o[0]+N[0]*dt,o[1]+N[1]*dt,z0+zi),yaw,(sx,1,sz)))
                cz=z0+(bz0+bz1)/2*sz
                build[p]['ROOM0'].append(xf((o[0]-N[0]*5,o[1]-N[1]*5,cz),yaw,(bw*sx/100,0.01,(bz1-bz0)*sz/100)))
                if typ=='BD' and z0>=380:
                    ck=(p,n,round(r['u']))
                    if ck not in colstate: colstate[ck]=rng.random()
                    glazed = rng.random() < (0.25+0.5*colstate[ck])
                    bn=('SM_Balcony02_Var0%d'%rng.randint(1,6)) if glazed else ('SM_Balcony01_Var0%d'%rng.randint(2,7))
                    build[p][bn].append(xf((px,py,z0),yaw,(sx,1,1)))
for c,idx in removals.items():
    idx=sorted(set(idx),reverse=True); c.modify()
    for i in idx: c.remove_instance(i)
    R['removed_old']+=len(idx)
BALK=('_BalClad','_BalFrame','_BalGlass','_BalMull','_BalParapet','_BalRail','_BalRoof','_BalSlab','_Laundry')
nb=0
for p in pref:
    for a in [a for a in acts if a.get_actor_label().startswith(p+'_') and '_P_' not in a.get_actor_label()]:
        if not any(a.get_actor_label().startswith(p+k) for k in BALK): continue
        for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
            rm=[]
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True).translation
                for (n,pc,u0,u1,z0,z1) in rebuilt_faces[p]:
                    d=((t.x-pc)*n[0] if n[0]!=0 else (t.y-pc)*n[1]); u=t.y if n[0]!=0 else t.x
                    if -60<d<260 and u0-5<=u<=u1+5 and z0-150<=t.z<=z1+150: rm.append(i); break
            if rm:
                c.modify()
                for i in sorted(set(rm),reverse=True): c.remove_instance(i)
                nb+=len(rm)
R['old_balcony_items_removed']=nb
for p,d in build.items():
    for k,xfs in d.items():
        if k.startswith('ROOM'): ism('S12_%s_%s'%(p,k),CUBE,xfs,ROOM0,False,False)
        else:
            m=MESH[k]; wall=k.startswith('SM_Wall'); so=None
            if wall and k.endswith('01'): so=[(i,SIDES) for i,s in enumerate(m.static_materials) if str(s.material_slot_name)=='PanelSides']
            ism('S12_%s_%s'%(p,k),m,xfs,None,False,not k.endswith('_Glass'),so)
    R['faces'][p]=len(rebuilt_faces[p])
def set_box(a,b):
    a.modify(); a.set_actor_location(V((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2),False,False)
    r=a.get_actor_rotation(); yaw=round(r.yaw)%180
    sx,sy=(b[1]-b[0])/100,(b[3]-b[2])/100
    if yaw==90: sx,sy=sy,sx
    a.set_actor_scale3d(V(sx,sy,(b[5]-b[4])/100))
INS=40.0
for p,cs in cores.items():
    for c in cs:
        b=bounds(c); ob=b[:]; sides=[]; zmax=0
        for (n,pc,u0,u1,z0,z1) in rebuilt_faces[p]:
            hit=None
            if n==(1,0,0) and abs(pc-b[1])<8 and u1>b[2]+20 and u0<b[3]-20: hit='x1'
            if n==(-1,0,0) and abs(pc-b[0])<8 and u1>b[2]+20 and u0<b[3]-20: hit='x0'
            if n==(0,1,0) and abs(pc-b[3])<8 and u1>b[0]+20 and u0<b[1]-20: hit='y1'
            if n==(0,-1,0) and abs(pc-b[2])<8 and u1>b[0]+20 and u0<b[1]-20: hit='y0'
            if hit: sides.append(hit); zmax=max(zmax,z1)
        sides=sorted(set(sides))
        if not sides: R['cores'].append((c.get_actor_label(),'unchanged')); continue
        if 'x1' in sides: b[1]-=INS
        if 'x0' in sides: b[0]+=INS
        if 'y1' in sides: b[3]-=INS
        if 'y0' in sides: b[2]+=INS
        top=ob[5]
        if top>zmax+10:
            att=E.spawn_actor_from_object(CUBE,V(0,0,0)); att.set_actor_label(c.get_actor_label()+'_S13Attic'); att.set_folder_path('Stage13/FarFacades'); att.tags=[TAG]
            att.get_component_by_class(U.StaticMeshComponent).set_material(0,c.get_component_by_class(U.StaticMeshComponent).get_material(0))
            set_box(att,[ob[0],ob[1],ob[2],ob[3],zmax,top]); b[5]=zmax
        set_box(c,b); R['cores'].append((c.get_actor_label(),sides,[round(v) for v in b],round(zmax),round(top)))
lvl=by['Block_Far_1_Core0'].get_level().get_outermost()
R['saved']=U.EditorLoadingAndSavingUtils.save_packages([lvl],False); R['new']=dict(R['new'])
json.dump(R,open(os.path.join(OUT,'s13_far.json'),'w'),indent=1,default=str)
U.log('DVOR_S13F DONE saved=%s faces=%s removed=%d kept=%d'%(R['saved'],R['faces'],R['removed_old'],R['kept_old']))
U.SystemLibrary.quit_editor()
